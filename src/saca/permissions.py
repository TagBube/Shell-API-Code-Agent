"""Permission layer (README 3.3): can_use_tool, AskUserQuestion, git-push hook, trust prompt.

Real security boundary is the sandbox (shell commands) plus the path guard below (file tools).
The git-push hook is only a convenience guard.
"""

from __future__ import annotations

import re
import shlex
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Protocol

from .agent import summarize_tool_input

# Tools that only read; inside the project folder they run without asking.
READ_TOOLS = frozenset({"Read", "Glob", "Grep", "LS", "NotebookRead"})
# Tools whose arguments contain file paths we can check against the project folder.
PATH_KEYS = ("file_path", "path", "notebook_path")

Choice = Literal["once", "session", "deny"]


@dataclass(frozen=True)
class Decision:
    choice: Choice
    reason: str = ""


@dataclass(frozen=True)
class PermissionRequest:
    tool: str
    summary: str
    detail: str = ""
    outside_path: str | None = None  # set when a file tool targets a path outside the project
    offer_session: bool = True


class Prompter(Protocol):
    async def decide(self, request: PermissionRequest) -> Decision: ...

    async def answer(self, questions: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Answers for AskUserQuestion: {question text: label | [labels] | free text}."""
        ...


# ---------------------------------------------------------------- git push guard

_SPLIT_RE = re.compile(r"[;&|\n]+")
_GIT_PUSH_NESTED_RE = re.compile(r"\bgit\b.*\bpush\b")
_GIT_OPTS_WITH_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}


def _segment_is_git_push(tokens: list[str]) -> bool:
    if not tokens or tokens[0] != "git":
        return False
    i = 1
    while i < len(tokens) and tokens[i].startswith("-"):
        i += 2 if tokens[i] in _GIT_OPTS_WITH_ARG else 1
    return i < len(tokens) and tokens[i] == "push"


def is_git_push(command: str) -> bool:
    """True if a shell command line contains `git push` (also with global options, in chains,
    or nested in `sh -c "..."`). Best effort: a convenience guard, not a security boundary."""
    for segment in _SPLIT_RE.split(command):
        try:
            tokens = shlex.split(segment)
        except ValueError:
            if _GIT_PUSH_NESTED_RE.search(segment):
                return True
            continue
        if _segment_is_git_push(tokens):
            return True
        # nested command strings, e.g. bash -c "git push"
        if any(" " in t and _GIT_PUSH_NESTED_RE.search(t) for t in tokens[1:]):
            return True
    return False


async def pre_tool_use_hook(
    input_data: dict[str, Any], tool_use_id: str | None, context: Any
) -> dict[str, Any]:
    """PreToolUse hook: block `git push`. It is also registered for every tool because the
    Python SDK needs a PreToolUse hook to keep the stream open for can_use_tool."""
    if input_data.get("tool_name") == "Bash":
        command = str((input_data.get("tool_input") or {}).get("command", ""))
        if is_git_push(command):
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (
                        "git push ist in dieser Anwendung gesperrt. "
                        "Bitte den Push selbst im Terminal ausführen."
                    ),
                }
            }
    return {}


# ---------------------------------------------------------------- path guard


def _is_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (ValueError, OSError):
        return False


def outside_project_path(tool: str, tool_input: dict[str, Any], root: Path) -> str | None:
    """Return the first path argument that points outside the project folder, else None."""
    candidates: list[str] = []
    for key in PATH_KEYS:
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            candidates.append(value)
    pattern = tool_input.get("pattern")
    if (
        tool == "Glob"
        and isinstance(pattern, str)
        and (pattern.startswith(("/", "~")) or ".." in Path(pattern).parts)
    ):
        candidates.append(pattern)
    for raw in candidates:
        path = Path(raw).expanduser()
        if not path.is_absolute():
            path = root / path
        if not _is_inside(path, root):
            return raw
    return None


# ---------------------------------------------------------------- request description


def describe_request(tool: str, tool_input: dict[str, Any]) -> tuple[str, str]:
    summary = summarize_tool_input(tool_input)
    if tool == "Bash":
        return summary, str(tool_input.get("command", ""))
    if tool in ("Edit", "MultiEdit"):
        old = str(tool_input.get("old_string", ""))[:300]
        new = str(tool_input.get("new_string", ""))[:300]
        detail = "\n".join(
            [
                *(f"- {line}" for line in old.splitlines()[:6]),
                *(f"+ {line}" for line in new.splitlines()[:6]),
            ]
        )
        return summary, detail
    if tool == "Write":
        content = str(tool_input.get("content", ""))
        return summary, f"{len(content.splitlines())} Zeilen, {len(content)} Zeichen"
    return summary, ""


# ---------------------------------------------------------------- manager


@dataclass
class PermissionManager:
    """Decides every tool call that is not auto-approved. Plug into ClaudeAgentOptions."""

    root: Path
    prompter: Prompter
    _session_allowed: set[str] = field(default_factory=set)
    on_interrupt: Callable[[], Awaitable[None]] | None = None

    def clear_session(self) -> None:
        self._session_allowed.clear()

    @staticmethod
    def _key(tool: str, tool_input: dict[str, Any]) -> str:
        # Bash: remember the exact command only, never "all shell commands".
        if tool == "Bash":
            return f"Bash:{tool_input.get('command', '')}"
        return tool

    async def can_use_tool(self, tool: str, tool_input: dict[str, Any], context: Any) -> Any:
        from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny

        if tool == "AskUserQuestion":
            answers = await self.prompter.answer(list(tool_input.get("questions", [])))
            if answers is None:
                return PermissionResultDeny(message="Der Nutzer hat nicht geantwortet.")
            return PermissionResultAllow(
                updated_input={"questions": tool_input.get("questions", []), "answers": answers}
            )

        outside = outside_project_path(tool, tool_input, self.root)
        if tool in READ_TOOLS and outside is None:
            return PermissionResultAllow()

        key = self._key(tool, tool_input)
        # Outside the project: always ask, never remember.
        if outside is None and key in self._session_allowed:
            return PermissionResultAllow()

        summary, detail = describe_request(tool, tool_input)
        decision = await self.prompter.decide(
            PermissionRequest(tool, summary, detail, outside, offer_session=outside is None)
        )
        if decision.choice == "deny":
            reason = decision.reason or "Vom Nutzer abgelehnt."
            return PermissionResultDeny(message=f"Abgelehnt: {reason}")
        if decision.choice == "session" and outside is None:
            self._session_allowed.add(key)
        return PermissionResultAllow()

    def hooks(self) -> dict[str, list[Any]]:
        from claude_agent_sdk import HookMatcher

        return {"PreToolUse": [HookMatcher(matcher=None, hooks=[pre_tool_use_hook])]}


# ---------------------------------------------------------------- terminal prompter


class TerminalPrompter:
    """Asks in the terminal with prompt_toolkit (works while a turn is streaming)."""

    def __init__(self, ui: Any) -> None:
        from prompt_toolkit import PromptSession

        self._ui = ui
        self._session = PromptSession()

    async def _line(self, label: str) -> str | None:
        try:
            return (await self._session.prompt_async(label)).strip()
        except (EOFError, KeyboardInterrupt):
            return None

    async def decide(self, request: PermissionRequest) -> Decision:
        self._ui.permission_request(request)
        options = (
            "[j] einmal erlauben"
            + ("  [s] für diese Sitzung" if request.offer_session else "")
            + "  [n] ablehnen (optional mit Begründung: n zu riskant)"
        )
        self._ui.notice(options)
        while True:
            raw = await self._line("  ? ")
            if raw is None:
                return Decision("deny", "Abbruch durch den Nutzer.")
            head, _, rest = raw.partition(" ")
            head = head.lower()
            if head in ("j", "ja", "y", "yes"):
                return Decision("once")
            if head in ("s", "session") and request.offer_session:
                return Decision("session")
            if head in ("n", "nein", "no"):
                return Decision("deny", rest.strip())
            self._ui.notice("Bitte j, s oder n eingeben.")

    async def answer(self, questions: list[dict[str, Any]]) -> dict[str, Any] | None:
        answers: dict[str, Any] = {}
        for q in questions:
            text = str(q.get("question", ""))
            options = [o for o in q.get("options", []) if isinstance(o, dict)]
            multi = bool(q.get("multiSelect"))
            self._ui.question(str(q.get("header", "")), text, options, multi)
            raw = await self._line("  › ")
            if raw is None:
                return None
            labels = [str(o.get("label", "")) for o in options]
            picked: list[str] = []
            for part in re.split(r"[,\s]+", raw):
                if part.isdigit() and 1 <= int(part) <= len(labels):
                    picked.append(labels[int(part) - 1])
            if picked:
                answers[text] = picked if multi else picked[0]
            else:
                answers[text] = raw  # free text ("Other")
        return answers


# ---------------------------------------------------------------- trust


def project_files_of_interest(folder: Path) -> list[str]:
    """What opening this folder would load, for the trust prompt."""
    found: list[str] = []
    for rel in (
        "CLAUDE.md",
        ".claude/settings.json",
        ".claude/settings.local.json",
        ".claude/commands",
        ".claude/agents",
        ".mcp.json",
    ):
        if (folder / rel).exists():
            found.append(rel)
    return found
