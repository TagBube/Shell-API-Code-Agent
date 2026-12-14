"""Adapter around the Claude Agent SDK.

Everything SDK-specific lives here. The rest of the program only sees the small event types
below, so tests can replace the backend with a fake (no key, no network).
"""

from __future__ import annotations

import contextlib
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from .auth import AuthError, Credentials, agent_env, check_key_source, redact
from .costs import CostTracker, ModelUsageRow, format_usd, usage_rows_from_sdk
from .i18n import tr


def sandbox_settings(
    *,
    autonomous: bool = False,
    allowed_domains: list[str] | None = None,
    writable: list[str] | None = None,
) -> dict[str, Any]:
    """Sandbox options (Projektauftrag 3.3, 3.3a). Strict in every mode: no start without a
    sandbox, no escape. Autonomous mode only skips the question before sandboxed commands."""
    settings: dict[str, Any] = {
        "enabled": True,
        "failIfUnavailable": True,
        "allowUnsandboxedCommands": False,
        "autoAllowBashIfSandboxed": autonomous,
        # Sandboxed commands must not see the key (test: `env` in the agent).
        # The CLI's own messaging token is not needed by shell commands (realtest 14.12.).
        "credentials": {
            "envVars": [
                {"name": "ANTHROPIC_API_KEY", "mode": "deny"},
                {"name": "CLAUDE_CODE_MESSAGING_TOKEN", "mode": "deny"},
            ]
        },
    }
    if allowed_domains:
        # strictAllowlist: refuse every other host instead of handing it to the permission
        # flow (realtest 14.12.: example.com was reachable without it).
        settings["network"] = {"allowedDomains": list(allowed_domains), "strictAllowlist": True}
    if writable:
        settings["filesystem"] = {"allowWrite": list(writable)}
    return settings


SANDBOX_SETTINGS: dict[str, Any] = sandbox_settings()


def agent_hint(
    *,
    model: str,
    remaining_usd: float | None,
    autonomous: bool,
    github: bool,
    allowed_domains: list[str],
) -> str:
    """Short context for the model (appended to the system prompt): where it runs and what the
    sandbox allows, so it does not have to find out by failing."""
    budget = f"about {remaining_usd:.2f} USD" if remaining_usd is not None else "unknown"
    lines = [
        "Environment: saca, a terminal interface for the Claude Agent SDK.",
        f"Model at session start: {model}. Remaining session budget: {budget}. "
        "Work economically and split large tasks into steps.",
        "Approvals: "
        + (
            "Autonomous mode. Shell commands and file changes inside the project folder run "
            "without asking."
            if autonomous
            else "The user confirms shell commands and file changes one by one."
        ),
        "Sandbox for shell commands: writing only in the project folder and in $TMPDIR, no sudo, "
        "no system packages (apt). .claude/ and credentials (SSH, cloud) are blocked. "
        "Every command runs on its own; background processes and servers are not reliably "
        "reachable across several commands, so start server and test in the same command.",
        "Network in the sandbox only to: " + ", ".join(allowed_domains) + ".",
        "Install Python packages into a virtual environment inside the project "
        "(python3 -m venv .venv), not system-wide.",
        "Way of working: after changes run the tests and fix failures. Keep docs and "
        "CHANGELOG up to date when behaviour changes.",
        "Always limit commands that can hang (servers, GUI, network), e.g. with "
        "timeout 60, and end started background processes in the same command.",
        "GUI: there is no display in the sandbox, not even a virtual one (xvfb-run hangs "
        "because Unix sockets are blocked). Do not try. Test GUI logic without a window; "
        "the user takes care of screenshots and click tests. curl may be missing, then use "
        "Python (urllib).",
        "Git: if the folder is not a repository, create one with git init. Create a new "
        "repository on GitHub only after asking the user, then with gh repo create --private "
        "--add-readme so that main exists.",
        "Answer in the language the user writes in.",
    ]
    if github:
        lines.append(
            "GitHub: access is set up (git over HTTPS, GH_TOKEN). Commit and push on a feature "
            "branch, open pull requests with gh pr create against the default branch if gh is "
            "installed. Blocked: force push, deleting remote branches, pushing straight to "
            "main/master, gh pr merge, changing branch protection and branches via gh api."
        )
    else:
        lines.append("GitHub: no access, git push is blocked. Local commits are possible.")
    return "\n".join(lines)


@dataclass(frozen=True)
class SessionStart:
    api_key_source: str
    model: str
    session_id: str


@dataclass(frozen=True)
class TextDelta:
    text: str


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    summary: str


@dataclass(frozen=True)
class Notice:
    text: str


@dataclass(frozen=True)
class ErrorEvent:
    text: str


@dataclass(frozen=True)
class TurnEnd:
    total_cost_usd: float | None  # cumulative for the SDK session, not per turn
    is_error: bool
    subtype: str
    session_id: str
    aborted: bool = False
    errors: tuple[str, ...] = ()
    models: tuple[ModelUsageRow, ...] = ()


Event = SessionStart | TextDelta | ToolCall | Notice | ErrorEvent | TurnEnd


@dataclass(frozen=True)
class SessionInfo:
    session_id: str
    summary: str
    last_modified_ms: int


def list_project_sessions(folder: Path, limit: int = 10) -> list[SessionInfo]:
    """Recent SDK sessions of a project folder, newest first."""
    from claude_agent_sdk import list_sessions

    infos = list_sessions(directory=str(folder), limit=limit)
    return [
        SessionInfo(i.session_id, (i.summary or i.first_prompt or "").strip(), i.last_modified)
        for i in infos
    ]


class Backend(Protocol):
    def send(self, prompt: str) -> AsyncIterator[Event]: ...

    async def interrupt(self) -> None: ...

    async def set_model(self, model: str) -> None: ...

    def set_budget(self, remaining_usd: float | None) -> None: ...

    async def restart(self, *, resume: str | None = None) -> None: ...

    async def close(self) -> None: ...


def summarize_tool_input(tool_input: dict[str, Any], limit: int = 80) -> str:
    for key in ("file_path", "path", "pattern", "command", "url", "query"):
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            return _shorten(value, limit)
    for value in tool_input.values():
        if isinstance(value, str) and value:
            return _shorten(value, limit)
    return ""


def _shorten(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def translate(message: Any) -> list[Event]:
    """Convert one SDK message into our events (unknown messages yield nothing)."""
    from claude_agent_sdk import AssistantMessage, ResultMessage, StreamEvent, SystemMessage
    from claude_agent_sdk import ToolUseBlock as _ToolUseBlock

    events: list[Event] = []
    if isinstance(message, SystemMessage):
        if message.subtype == "init":
            data = message.data or {}
            events.append(
                SessionStart(
                    api_key_source=str(data.get("apiKeySource", "none")),
                    model=str(data.get("model", "")),
                    session_id=str(data.get("session_id", "")),
                )
            )
        elif message.subtype == "compact_boundary":
            events.append(Notice("Kontext wurde verdichtet."))
    elif isinstance(message, StreamEvent):
        event = message.event or {}
        delta = event.get("delta") or {}
        if event.get("type") == "content_block_delta" and delta.get("type") == "text_delta":
            text = delta.get("text", "")
            if text:
                events.append(TextDelta(text))
    elif isinstance(message, AssistantMessage):
        for block in message.content:
            if isinstance(block, _ToolUseBlock):
                events.append(ToolCall(block.id, block.name, summarize_tool_input(block.input)))
        if getattr(message, "error", None):
            events.append(
                ErrorEvent(tr(f"API error: {message.error}", f"API-Fehler: {message.error}"))
            )
    elif isinstance(message, ResultMessage):
        events.append(
            TurnEnd(
                total_cost_usd=message.total_cost_usd,
                is_error=message.is_error,
                subtype=message.subtype,
                session_id=message.session_id,
                aborted=str(message.terminal_reason or "").startswith("aborted"),
                errors=tuple(message.errors or ()),
                models=usage_rows_from_sdk(message.model_usage),
            )
        )
    return events


class SdkBackend:
    """Real backend on top of ClaudeSDKClient."""

    def __init__(
        self,
        credentials: Credentials,
        cwd: Path,
        model: str,
        *,
        load_project_settings: bool,
        permissions: Any,
        autonomous: bool = False,
        github_token: str | None = None,
        allowed_domains: list[str] | None = None,
        pip_cache: Path | None = None,
        git_identity: tuple[str, str] | None = None,
    ) -> None:
        self.autonomous = autonomous
        self._git_identity = git_identity
        self._github_token = github_token
        self._allowed_domains = list(allowed_domains or [])
        self._pip_cache = pip_cache
        self._credentials = credentials
        self._cwd = cwd
        self._model = model
        self._load_project_settings = load_project_settings
        self._permissions = permissions  # PermissionManager (can_use_tool + hooks)
        self._client: Any = None
        self._max_budget: float | None = None
        self._resume: str | None = None
        self._last_session: str | None = None  # to resume after the agent process died

    def set_budget(self, remaining_usd: float | None) -> None:
        """Takes effect when the SDK client (re)connects; also a client-side estimate only."""
        self._max_budget = remaining_usd

    async def restart(self, *, resume: str | None = None) -> None:
        await self.close()
        self._resume = resume

    def set_autonomous(self, enabled: bool) -> None:
        """Takes effect when the SDK client (re)connects."""
        self.autonomous = enabled

    def build_options(self) -> Any:
        from claude_agent_sdk import ClaudeAgentOptions

        hint = agent_hint(
            model=self._model,
            remaining_usd=self._max_budget,
            autonomous=self.autonomous,
            github=self._github_token is not None,
            allowed_domains=self._allowed_domains,
        )
        return ClaudeAgentOptions(
            system_prompt={"type": "preset", "preset": "claude_code", "append": hint},
            # CLAUDE.md, hooks and permissions of a folder are loaded only after trust.
            setting_sources=["project"] if self._load_project_settings else [],
            include_partial_messages=True,
            permission_mode="default",
            # Nothing is pre-approved: every tool goes through can_use_tool.
            allowed_tools=[],
            can_use_tool=self._permissions.can_use_tool,
            hooks=self._permissions.hooks(),
            sandbox=sandbox_settings(
                autonomous=self.autonomous,
                allowed_domains=self._allowed_domains,
                writable=[str(self._pip_cache)] if self._pip_cache else None,
            ),
            model=self._model,
            cwd=str(self._cwd),
            env=agent_env(
                self._credentials,
                github_token=self._github_token,
                pip_cache=str(self._pip_cache) if self._pip_cache else None,
                git_identity=self._git_identity,
            ),
            max_budget_usd=self._max_budget,
            resume=self._resume,
        )

    async def _ensure(self) -> Any:
        if self._client is None:
            from claude_agent_sdk import ClaudeSDKClient

            if self._pip_cache is not None:
                # allowWrite targets must exist on Linux, or writes fail (sandbox docs).
                self._pip_cache.mkdir(parents=True, exist_ok=True)
            client = ClaudeSDKClient(self.build_options())
            await client.connect()
            self._client = client
        return self._client

    async def _drop_dead_client(self) -> None:
        """Forget a client whose agent process has ended; the next connect resumes."""
        client, self._client = self._client, None
        self._resume = self._last_session or self._resume
        if client is not None:
            with contextlib.suppress(Exception):
                await client.disconnect()

    async def send(self, prompt: str) -> AsyncIterator[Event]:
        from claude_agent_sdk import CLIConnectionError, ProcessError

        client = await self._ensure()
        try:
            await client.query(prompt)
        except CLIConnectionError:
            # The agent process is gone (e.g. killed by a signal) before anything was sent:
            # reconnect once, resuming the conversation, and send the prompt again.
            await self._drop_dead_client()
            yield Notice(
                tr(
                    "The agent process had ended. Reconnected, conversation continued.",
                    "Der Agent-Prozess war beendet. Neu verbunden, Unterhaltung fortgesetzt.",
                )
            )
            client = await self._ensure()
            await client.query(prompt)
        try:
            async for message in client.receive_response():
                for event in translate(message):
                    if isinstance(event, (SessionStart, TurnEnd)) and event.session_id:
                        self._last_session = event.session_id
                    yield event
        except (CLIConnectionError, ProcessError):
            await self._drop_dead_client()
            raise

    async def interrupt(self) -> None:
        if self._client is not None:
            await self._client.interrupt()

    async def set_model(self, model: str) -> None:
        self._model = model
        if self._client is not None:
            await self._client.set_model(model)

    async def close(self) -> None:
        if self._client is not None:
            client, self._client = self._client, None
            await client.disconnect()


class Session:
    """Backend wrapper: auth guard, budget, errors free of the key."""

    def __init__(
        self,
        backend: Backend,
        credentials: Credentials,
        model: str,
        costs: CostTracker | None = None,
    ) -> None:
        self.backend = backend
        self._credentials = credentials
        self.model = model
        self.costs = costs or CostTracker()
        self.api_key_source: str | None = None
        self.session_id: str | None = None

    @property
    def total_cost_usd(self) -> float:
        return self.costs.spent

    async def send(self, prompt: str) -> AsyncIterator[Event]:
        if not self.costs.can_send():
            yield ErrorEvent(
                tr(
                    f"Budget of {format_usd(self.costs.limit_usd)} reached. "
                    "Raise it with /budget <usd>.",
                    f"Budget von {format_usd(self.costs.limit_usd)} erreicht. "
                    "Mit /budget <usd> erhöhen.",
                )
            )
            return
        self.backend.set_budget(self.costs.remaining)
        stream = self.backend.send(prompt)
        try:
            async for event in stream:
                if isinstance(event, SessionStart):
                    try:
                        check_key_source(event.api_key_source)
                    except AuthError:
                        await self.backend.interrupt()
                        raise
                    self.api_key_source = event.api_key_source
                    self.session_id = event.session_id or self.session_id
                    self.model = event.model or self.model
                elif isinstance(event, TurnEnd):
                    self.costs.update(event.total_cost_usd, event.models)
                    self.session_id = event.session_id or self.session_id
                yield event
                if isinstance(event, TurnEnd):
                    alert = self.costs.take_alert()
                    if alert == "warn":
                        pct, limit = (
                            int(self.costs.fraction * 100),
                            format_usd(self.costs.limit_usd),
                        )
                        yield Notice(
                            tr(
                                f"{pct} % of the budget ({limit}) used.",
                                f"{pct} % des Budgets ({limit}) verbraucht.",
                            )
                        )
                    elif alert == "stop":
                        limit = format_usd(self.costs.limit_usd)
                        yield Notice(
                            tr(
                                f"Budget of {limit} reached. Further requests are blocked "
                                "(/budget <usd> raises it).",
                                f"Budget von {limit} erreicht. "
                                "Weitere Anfragen sind gesperrt (/budget <usd> erhöht es).",
                            )
                        )
        except AuthError:
            raise
        except Exception as exc:  # SDK/transport errors: never show the key
            yield ErrorEvent(redact(f"{type(exc).__name__}: {exc}", self._credentials.key))
        finally:
            aclose = getattr(stream, "aclose", None)
            if aclose is not None:
                await aclose()

    async def interrupt(self) -> None:
        await self.backend.interrupt()

    async def set_model(self, model: str) -> None:
        await self.backend.set_model(model)
        self.model = model

    async def reset(self) -> None:
        """/clear: new SDK conversation. Spending so far still counts against the budget."""
        await self.backend.restart(resume=None)
        self.costs.new_segment()
        self.session_id = None

    async def resume(self, session_id: str) -> None:
        """/resume: continue an earlier conversation in a fresh SDK client."""
        await self.backend.restart(resume=session_id)
        self.costs.new_segment()
        self.session_id = session_id

    async def set_autonomous(self, enabled: bool) -> None:
        """/autonom: switch the mode. Restarts the SDK client (resuming the conversation)
        because the sandbox option applies only when connecting."""
        setter = getattr(self.backend, "set_autonomous", None)
        if setter is not None:
            setter(enabled)
        await self.backend.restart(resume=self.session_id)
        if self.session_id:
            self.costs.new_segment()

    async def set_budget(self, usd: float) -> None:
        """Change the limit. Restarts the SDK client (resuming the conversation) so the new
        client-side limit applies."""
        self.costs.set_limit(usd)
        if self.session_id:
            await self.backend.restart(resume=self.session_id)
            self.costs.new_segment()

    async def close(self) -> None:
        await self.backend.close()
