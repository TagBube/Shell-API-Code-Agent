import pytest

from saca import auth

KEY = "sk-ant-api03-" + "a" * 30


def resolve(env, stored=None, entered=None):
    return auth.resolve_credentials(env, get_stored=lambda: stored, ask=lambda: entered)


def test_env_key_wins():
    creds = resolve({"ANTHROPIC_API_KEY": KEY}, stored="sk-ant-" + "b" * 30, entered="x")
    assert creds.source == "env" and creds.key == KEY


def test_keyring_used_when_no_env():
    other = "sk-ant-" + "b" * 30
    assert resolve({}, stored=other).source == "keyring"


def test_prompt_used_last():
    assert resolve({}, entered=KEY).source == "prompt"


def test_no_key_raises():
    with pytest.raises(auth.AuthError):
        resolve({})


def test_invalid_env_key_raises_without_echoing_it():
    with pytest.raises(auth.AuthError) as info:
        resolve({"ANTHROPIC_API_KEY": "not-a-key-123"})
    assert "not-a-key-123" not in str(info.value)


def test_invalid_stored_key_is_ignored():
    assert resolve({}, stored="garbage", entered=KEY).source == "prompt"


def test_credentials_repr_hides_key():
    assert KEY not in repr(auth.Credentials(KEY, "env"))


def test_redact_removes_key_and_key_shaped_text():
    text = f"boom {KEY} and sk-ant-other-secret-value"
    cleaned = auth.redact(text, KEY)
    assert KEY not in cleaned and "other-secret" not in cleaned


def test_agent_env_sets_key_and_blanks_login_variables():
    env = auth.agent_env(auth.Credentials(KEY, "env"))
    assert env["ANTHROPIC_API_KEY"] == KEY
    for name in (
        "ANTHROPIC_AUTH_TOKEN",
        "CLAUDE_CODE_OAUTH_TOKEN",
        "CLAUDE_CODE_USE_BEDROCK",
        "CLAUDE_CODE_USE_VERTEX",
        "CLAUDE_CODE_USE_FOUNDRY",
    ):
        assert env[name] == ""


def test_key_source_guard():
    auth.check_key_source("ANTHROPIC_API_KEY")
    for bad in ("none", "/login managed key", "apiKeyHelper", ""):
        with pytest.raises(auth.AuthError):
            auth.check_key_source(bad)


def test_ask_for_key_without_terminal_does_not_prompt(monkeypatch):
    class NoTty:
        def isatty(self):
            return False

    monkeypatch.setattr("sys.stdin", NoTty())
    monkeypatch.setattr(
        "getpass.getpass", lambda *a, **k: pytest.fail("getpass must not be called without a tty")
    )
    assert auth.ask_for_key() is None


def test_agent_env_blanks_github_tokens_without_access():
    env = auth.agent_env(auth.Credentials(KEY, "env"))
    assert env["GH_TOKEN"] == "" and env["GITHUB_TOKEN"] == ""
    assert "GIT_CONFIG_COUNT" not in env


def test_agent_env_with_github_token_and_pip_cache():
    token = "ghp_" + "b" * 36
    env = auth.agent_env(auth.Credentials(KEY, "env"), github_token=token, pip_cache="/c/pip")
    assert env["GH_TOKEN"] == token
    assert env["GIT_CONFIG_COUNT"] == "1"
    assert env["GIT_TERMINAL_PROMPT"] == "0"
    assert env["PIP_CACHE_DIR"] == "/c/pip"


def test_redact_removes_github_tokens():
    for token in ("ghp_" + "c" * 36, "github_pat_" + "d" * 40, "gho_" + "e" * 36):
        assert token not in auth.redact(f"push failed: {token}")


def test_agent_env_sets_git_identity():
    env = auth.agent_env(
        auth.Credentials(KEY, "env"), git_identity=("octo", "7+octo@users.noreply.github.com")
    )
    assert env["GIT_AUTHOR_NAME"] == env["GIT_COMMITTER_NAME"] == "octo"
    assert env["GIT_AUTHOR_EMAIL"] == "7+octo@users.noreply.github.com"
    assert "GIT_AUTHOR_NAME" not in auth.agent_env(auth.Credentials(KEY, "env"))
