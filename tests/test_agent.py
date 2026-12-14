import pytest
from claude_agent_sdk import ResultMessage, StreamEvent, SystemMessage

from saca.agent import (
    ErrorEvent,
    Session,
    SessionStart,
    TextDelta,
    TurnEnd,
    summarize_tool_input,
    translate,
)
from saca.auth import AuthError, Credentials
from saca.permissions import PermissionManager

from .fakes import FakeBackend

KEY = "sk-ant-api03-" + "a" * 30
CREDS = Credentials(KEY, "env")


async def collect(session, prompt="hi"):
    return [event async for event in session.send(prompt)]


def result(cost, **kw):
    base = dict(
        subtype="success",
        duration_ms=1,
        duration_api_ms=1,
        is_error=False,
        num_turns=1,
        session_id="s1",
        total_cost_usd=cost,
    )
    return ResultMessage(**{**base, **kw})


def test_translate_init_text_and_result():
    init = SystemMessage(
        subtype="init",
        data={
            "apiKeySource": "ANTHROPIC_API_KEY",
            "model": "claude-sonnet-5-5",
            "session_id": "s1",
        },
    )
    assert translate(init) == [SessionStart("ANTHROPIC_API_KEY", "claude-sonnet-5-5", "s1")]

    delta = StreamEvent(
        uuid="u",
        session_id="s1",
        event={"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hallo"}},
        parent_tool_use_id=None,
    )
    assert translate(delta) == [TextDelta("Hallo")]

    other = StreamEvent(uuid="u", session_id="s1", event={"type": "message_start"})
    assert translate(other) == []

    [end] = translate(result(0.5))
    assert isinstance(end, TurnEnd) and end.total_cost_usd == 0.5 and not end.aborted


def test_translate_aborted_result():
    [end] = translate(result(0.1, terminal_reason="aborted_streaming"))
    assert end.aborted


def test_summarize_tool_input():
    assert summarize_tool_input({"file_path": "/a/b.py"}) == "/a/b.py"
    assert summarize_tool_input({"x": "y" * 200}).endswith("…")
    assert summarize_tool_input({}) == ""


async def test_session_tracks_latest_cumulative_cost():
    start = SessionStart("ANTHROPIC_API_KEY", "claude-sonnet-5-5", "s1")
    turn = lambda c: [start, TextDelta("x"), TurnEnd(c, False, "success", "s1")]  # noqa: E731
    session = Session(FakeBackend([turn(0.10), turn(0.25)]), CREDS, "claude-sonnet-5-5")
    await collect(session)
    await collect(session)
    assert session.total_cost_usd == 0.25  # latest value, not 0.35


@pytest.mark.parametrize("source", ["none", "/login managed key"])
async def test_session_aborts_when_not_using_api_key(source):
    backend = FakeBackend([[SessionStart(source, "m", "s"), TextDelta("never shown")]])
    session = Session(backend, CREDS, "m")
    seen = []
    with pytest.raises(AuthError):
        async for event in session.send("hi"):
            seen.append(event)
    assert seen == [] and backend.interrupted == 1


async def test_session_errors_never_contain_key():
    start = SessionStart("ANTHROPIC_API_KEY", "m", "s")
    backend = FakeBackend([[start, RuntimeError(f"auth failed for {KEY}")]])
    events = await collect(Session(backend, CREDS, "m"))
    errors = [e for e in events if isinstance(e, ErrorEvent)]
    assert errors and KEY not in errors[0].text


def test_sdk_options_are_conservative(tmp_path):
    from saca.agent import SdkBackend

    manager = PermissionManager(tmp_path, object())
    for trusted in (True, False):
        options = SdkBackend(
            CREDS,
            tmp_path,
            "claude-sonnet-5-5",
            load_project_settings=trusted,
            permissions=manager,
        )
        opts = options.build_options()
        assert opts.permission_mode == "default"
        assert opts.setting_sources == (["project"] if trusted else [])
        assert opts.include_partial_messages is True
        assert opts.system_prompt["type"] == "preset"
        assert opts.system_prompt["preset"] == "claude_code"
        assert "Sandbox" in opts.system_prompt["append"]
        assert opts.env["GH_TOKEN"] == ""  # no GitHub access unless switched on
        assert opts.env["ANTHROPIC_API_KEY"] == KEY
        assert opts.env["CLAUDE_CODE_OAUTH_TOKEN"] == ""
        assert opts.allowed_tools == []  # nothing pre-approved
        assert opts.can_use_tool == manager.can_use_tool
        assert opts.hooks and "PreToolUse" in opts.hooks
        sandbox = opts.sandbox
        assert sandbox["enabled"] is True
        assert sandbox["failIfUnavailable"] is True
        assert sandbox["allowUnsandboxedCommands"] is False
        assert sandbox["autoAllowBashIfSandboxed"] is False
        assert {"name": "ANTHROPIC_API_KEY", "mode": "deny"} in sandbox["credentials"]["envVars"]


def test_autonomous_and_github_options(tmp_path):
    from saca.agent import SdkBackend

    manager = PermissionManager(tmp_path, object())
    token = "github_pat_" + "x" * 30
    backend = SdkBackend(
        CREDS,
        tmp_path,
        "claude-sonnet-5-5",
        load_project_settings=True,
        permissions=manager,
        autonomous=True,
        github_token=token,
        allowed_domains=["pypi.org", "github.com"],
        pip_cache=tmp_path / "cache" / "pip",
    )
    opts = backend.build_options()
    sandbox = opts.sandbox
    # autonomous only skips the question, the sandbox stays strict
    assert sandbox["autoAllowBashIfSandboxed"] is True
    assert sandbox["failIfUnavailable"] is True
    assert sandbox["allowUnsandboxedCommands"] is False
    assert {"name": "ANTHROPIC_API_KEY", "mode": "deny"} in sandbox["credentials"]["envVars"]
    assert {"name": "CLAUDE_CODE_MESSAGING_TOKEN", "mode": "deny"} in sandbox["credentials"][
        "envVars"
    ]
    assert sandbox["network"]["allowedDomains"] == ["pypi.org", "github.com"]
    assert sandbox["network"]["strictAllowlist"] is True
    assert sandbox["filesystem"]["allowWrite"] == [str(tmp_path / "cache" / "pip")]
    assert opts.permission_mode == "default"  # never bypassPermissions
    assert opts.env["GH_TOKEN"] == token
    assert opts.env["GITHUB_TOKEN"] == ""
    assert opts.env["GIT_CONFIG_KEY_0"] == "credential.https://github.com.helper"
    assert token not in opts.env["GIT_CONFIG_VALUE_0"]  # helper reads the env, no token copy
    assert opts.env["PIP_CACHE_DIR"] == str(tmp_path / "cache" / "pip")
    hint = opts.system_prompt["append"]
    assert "Autonomous" in hint and "feature branch" in hint and token not in hint

    backend.set_autonomous(False)
    assert backend.build_options().sandbox["autoAllowBashIfSandboxed"] is False


async def test_session_set_autonomous_restarts_with_resume():
    backend = FakeBackend([[SessionStart("ANTHROPIC_API_KEY", "m", "s-1")]])
    backend.set_autonomous = lambda enabled: setattr(backend, "autonomous", enabled)
    session = Session(backend, CREDS, "m")
    await collect(session)
    await session.set_autonomous(True)
    assert backend.autonomous is True and backend.restarted == ["s-1"]


async def test_backend_reconnects_when_agent_process_died(tmp_path, monkeypatch):
    import claude_agent_sdk
    from claude_agent_sdk import CLIConnectionError

    from saca.agent import Notice, SdkBackend

    created = []

    class FakeClient:
        def __init__(self, options):
            self.options = options
            self.dead = not created  # the first client's process is already gone
            created.append(self)

        async def connect(self):
            pass

        async def query(self, prompt):
            if self.dead:
                raise CLIConnectionError("Cannot write to terminated process (exit code: 0)")

        async def receive_response(self):
            if False:
                yield None

        async def disconnect(self):
            if self.dead:
                raise RuntimeError("already gone")

    monkeypatch.setattr(claude_agent_sdk, "ClaudeSDKClient", FakeClient)
    backend = SdkBackend(
        CREDS,
        tmp_path,
        "claude-sonnet-5-5",
        load_project_settings=False,
        permissions=PermissionManager(tmp_path, object()),
    )
    backend._last_session = "sess-9"
    events = [e async for e in backend.send("weiter")]
    assert len(created) == 2
    assert created[1].options.resume == "sess-9"  # conversation continues
    assert any(isinstance(e, Notice) and "reconnected" in e.text.lower() for e in events)
