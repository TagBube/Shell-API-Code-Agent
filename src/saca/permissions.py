"""Permission layer (Projektauftrag 3.3): can_use_tool, AskUserQuestion, push hook, trust prompt.

Real security boundary is the sandbox (shell commands) plus the path guard below (file tools).
The git-push hook is only a convenience guard. Optional switches: autonomous mode (3.3a) and
GitHub access (3.3b, push allowed with guard rails).
"""

from __future__ import annotations

import contextlib
import re
import shlex
import subprocess
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Protocol

from .agent import summarize_tool_input
from .i18n import tr

# Tools that only read; inside the project folder they run without asking.
READ_TOOLS = frozenset({"Read", "Glob", "Grep", "LS", "NotebookRead"})
# Tools that change files; "allow for this session" covers the whole group.
EDIT_TOOLS = frozenset({"Edit", "MultiEdit", "Write", "NotebookEdit"})
EDIT_GROUP = "file edits"  # key of the session approval; shown translated in the prompt
# Tools whose arguments contain file paths we can check against the project folder.
PATH_KEYS = ("file_path", "path", "notebook_path")
# Tools that still ask in autonomous mode: they reach the network outside the sandbox.
ALWAYS_ASK_TOOLS = frozenset({"WebFetch"})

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
    session_scope: str = ""  # what "allow for this session" would cover, shown in the prompt


class Prompter(Protocol):
    async def decide(self, request: PermissionRequest) -> Decision: ...

    async def answer(self, questions: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Answers for AskUserQuestion: {question text: label | [labels] | free text}."""
        ...


# ---------------------------------------------------------------- shell command parsing

_SPLIT_RE = re.compile(r"[;&|\n]+")
_GIT_PUSH_NESTED_RE = re.compile(r"\bgit\b.*\bpush\b")
_GIT_OPTS_WITH_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# Commands whose meaning depends on the second word (`git status` vs. `git reset`).
_TWO_WORD_COMMANDS = frozenset(
    {
        "git", "gh", "npm", "pnpm", "yarn", "pip", "pip3", "uv", "poetry", "cargo", "go",
        "docker", "make", "apt", "brew", "dotnet",
    }
)  # fmt: skip
_PYTHON_COMMANDS = frozenset({"python", "python3"})
# Commands that run arbitrary other commands: never remembered by prefix.
_WRAPPER_COMMANDS = frozenset(
    {"bash", "sh", "zsh", "dash", "eval", "exec", "xargs", "env", "sudo", "nohup", "timeout"}
)
_SUBSTITUTION_RE = re.compile(r"\$\(|`|<\(|>\(")


def _segments(command: str) -> list[str]:
    return [seg.strip() for seg in _SPLIT_RE.split(command) if seg.strip()]


def command_prefix(segment: str) -> str | None:
    """Prefix used to remember a shell command for the session, or None if it cannot be
    remembered safely (unparsable, wrapper like `bash -c`, command substitution)."""
    if _SUBSTITUTION_RE.search(segment):
        return None
    try:
        tokens = shlex.split(segment)
    except ValueError:
        return None
    while tokens and _ENV_ASSIGN_RE.match(tokens[0]):
        tokens = tokens[1:]  # FOO=1 pytest -> pytest
    if not tokens:
        return None
    head = tokens[0]
    if Path(head).name in _WRAPPER_COMMANDS:
        return None
    if head in _PYTHON_COMMANDS and len(tokens) >= 3 and tokens[1] == "-m":
        return " ".join(tokens[:3])
    if head in _TWO_WORD_COMMANDS and len(tokens) >= 2 and not tokens[1].startswith("-"):
        return " ".join(tokens[:2])
    return head


def command_prefixes(command: str) -> list[str] | None:
    """Prefixes of every part of a command line, or None if any part cannot be remembered."""
    segments = _segments(command)
    if not segments:
        return None
    prefixes: list[str] = []
    for segment in segments:
        prefix = command_prefix(segment)
        if prefix is None:
            return None
        if prefix not in prefixes:
            prefixes.append(prefix)
    return prefixes


# ---------------------------------------------------------------- git push guard

PROTECTED_BRANCHES = frozenset({"main", "master"})
_FORBIDDEN_PUSH_FLAGS = {
    "--force": "force push",
    "--force-with-lease": "force push",
    "--force-if-includes": "force push",
    "--delete": "deleting remote branches",
    "--mirror": "mirroring all refs",
    "--all": "pushing all branches",
    "--prune": "deleting remote branches",
}
_PUSH_OPTS_WITH_ARG = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}


def _push_args(tokens: list[str]) -> list[str] | None:
    """Arguments after `push` if the tokens are a git push, else None."""
    if not tokens or tokens[0] != "git":
        return None
    i = 1
    while i < len(tokens) and tokens[i].startswith("-"):
        i += 2 if tokens[i] in _GIT_OPTS_WITH_ARG else 1
    if i < len(tokens) and tokens[i] == "push":
        return tokens[i + 1 :]
    return None


def _segment_is_git_push(tokens: list[str]) -> bool:
    return _push_args(tokens) is not None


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


def _strip_heads(ref: str) -> str:
    return ref.removeprefix("refs/heads/")


def _push_args_violation(args: list[str], current_branch: str | None) -> str | None:
    positional: list[str] = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--":
            positional.extend(args[i + 1 :])
            break
        if arg.startswith("--"):
            name = arg.split("=", 1)[0]
            if name in _FORBIDDEN_PUSH_FLAGS:
                return _FORBIDDEN_PUSH_FLAGS[name]
            i += 2 if name in _PUSH_OPTS_WITH_ARG and "=" not in arg else 1
            continue
        if arg.startswith("-") and len(arg) > 1:
            letters = arg[1:]
            if "f" in letters:
                return "force push"
            if "d" in letters:
                return "deleting remote branches"
            i += 2 if arg in _PUSH_OPTS_WITH_ARG else 1
            continue
        positional.append(arg)
        i += 1
    refspecs = positional[1:]  # first positional is the remote
    if not refspecs:
        if current_branch is None:
            return "target branch cannot be determined (name it: git push origin <branch>)"
        refspecs = [current_branch]
    for spec in refspecs:
        if spec.startswith("+"):
            return "force push"
        if spec.startswith(":"):
            return "deleting remote branches"
        src, _, dst = spec.partition(":")
        target = _strip_heads(dst or src)
        if target == "HEAD":
            target = current_branch or ""
            if not target:
                return "target branch cannot be determined (name the branch)"
        if target in PROTECTED_BRANCHES:
            return f"direct push to {target}"
    return None


def push_violation(command: str, current_branch: str | None) -> str | None:
    """Why a command line breaks the push guard rails (3.3b), or None if it is allowed.
    Pushes hidden in nested shells are refused because their target cannot be checked."""
    for segment in _SPLIT_RE.split(command):
        try:
            tokens = shlex.split(segment)
        except ValueError:
            if _GIT_PUSH_NESTED_RE.search(segment):
                return "push command cannot be checked"
            continue
        args = _push_args(tokens)
        if args is not None:
            reason = _push_args_violation(args, current_branch)
            if reason:
                return reason
        elif any(" " in t and _GIT_PUSH_NESTED_RE.search(t) for t in tokens[1:]):
            return "nested push (e.g. in bash -c) cannot be checked"
    return None


# GitHub CLI guard rails. Deliberately text based (not token based): realtest 14.12.2026 showed
# that forms like `gh -R o/r pr merge`, `GH_PAGER=cat gh ...` or `timeout 30 gh ...` slipped
# through a token parser. Matching the text also catches `bash -c "gh pr merge"`; a false alarm
# (e.g. the words inside an echo) is the safe side.
_GH_RE = re.compile(r"(?:^|[\s/'\"(=])gh\s")
_GH_PR_MERGE_RE = re.compile(r"\bpr\s+(?:(?:-R|--repo)[\s=]\S+\s+)?merge\b")
_GH_REPO_DELETE_RE = re.compile(r"\brepo\s+(?:(?:-R|--repo)[\s=]\S+\s+)?delete\b")
_GH_API_RE = re.compile(r"\bapi\b")
_GH_WRITE_METHOD_RE = re.compile(
    r"(?:-X\s*|--method[=\s]+)['\"]?(DELETE|PATCH|PUT|POST)\b", re.IGNORECASE
)
_GH_FIELD_RE = re.compile(r"(?:^|\s)(?:-f|-F|--field|--raw-field|--input)(?:[\s=]|$)")
_PROTECTED_REF_RE = re.compile(r"refs/heads/(main|master)\b")


def gh_violation(command: str) -> str | None:
    """GitHub CLI calls that would get around the push guard rails (3.3b): merging pull
    requests, deleting repositories, deleting or moving branches and changing branch protection
    through the API. Best effort, like the push guard."""
    for segment in [command, *_SPLIT_RE.split(command)]:
        text = " " + segment.strip()
        if not _GH_RE.search(text):
            continue
        after = text[_GH_RE.search(text).end() :]
        if _GH_PR_MERGE_RE.search(after):
            return "merging pull requests (a human decides that)"
        if _GH_REPO_DELETE_RE.search(after):
            return "deleting a repository"
        if not _GH_API_RE.search(after):
            continue
        found = _GH_WRITE_METHOD_RE.search(after)
        method = found.group(1).upper() if found else ""
        if not method and _GH_FIELD_RE.search(after):
            method = "POST"
        if "/protection" in after and method:
            return "changing branch protection"
        if "git/refs" in after:
            if method in ("DELETE", "PATCH"):
                return "changing or deleting branches through the API"
            if method in ("POST", "PUT") and _PROTECTED_REF_RE.search(after):
                return "creating main/master through the API"
    return None


def current_git_branch(folder: Path) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(folder), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    branch = out.stdout.strip()
    return branch if out.returncode == 0 and branch and branch != "HEAD" else None


def _deny(reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


PUSH_BLOCKED = (
    "git push is blocked because GitHub access is switched off. "
    "Ask the user to run the push in the terminal or to switch GitHub access on in the settings."
)


async def pre_tool_use_hook(
    input_data: dict[str, Any], tool_use_id: str | None, context: Any
) -> dict[str, Any]:
    """PreToolUse hook without GitHub access: block `git push`. It is also registered for every
    tool because the Python SDK needs a PreToolUse hook to keep the stream open for
    can_use_tool."""
    if input_data.get("tool_name") == "Bash":
        command = str((input_data.get("tool_input") or {}).get("command", ""))
        if is_git_push(command):
            return _deny(PUSH_BLOCKED)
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
        command = str(tool_input.get("command", ""))
        return summary, command if "\n" in command or len(command) > 80 else ""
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
        return summary, tr(
            f"{len(content.splitlines())} lines, {len(content)} characters",
            f"{len(content.splitlines())} Zeilen, {len(content)} Zeichen",
        )
    return summary, ""


# ---------------------------------------------------------------- manager


@dataclass
class PermissionManager:
    """Decides every tool call that is not auto-approved. Plug into ClaudeAgentOptions."""

    root: Path
    prompter: Prompter
    _session_allowed: set[str] = field(default_factory=set)
    on_interrupt: Callable[[], Awaitable[None]] | None = None
    autonomous: bool = False  # 3.3a: no questions inside the project, sandbox stays on
    github: bool = False  # 3.3b: git push allowed, within the guard rails
    branch_of: Callable[[Path], str | None] = current_git_branch

    def clear_session(self) -> None:
        self._session_allowed.clear()

    @staticmethod
    def _keys(tool: str, tool_input: dict[str, Any]) -> list[str] | None:
        """Keys a session approval stores (all must be approved to skip the question).
        None means: this call can never be remembered."""
        if tool == "Bash":
            prefixes = command_prefixes(str(tool_input.get("command", "")))
            return None if prefixes is None else [f"Bash:{p}" for p in prefixes]
        if tool in EDIT_TOOLS:
            return [EDIT_GROUP]
        if tool == "WebFetch":
            host = re.sub(r"^[a-z]+://", "", str(tool_input.get("url", ""))).split("/")[0]
            return [f"WebFetch:{host.lower()}"] if host else None
        return [tool]

    @staticmethod
    def _scope_text(tool: str, keys: list[str]) -> str:
        if tool == "Bash":
            return tr("all commands starting with ", "alle Befehle mit ") + ", ".join(
                k.removeprefix("Bash:") for k in keys
            )
        if tool == "WebFetch":
            return keys[0].removeprefix("WebFetch:")
        if keys[0] == EDIT_GROUP:
            return tr("file changes", "Dateien ändern")
        return keys[0]

    async def can_use_tool(self, tool: str, tool_input: dict[str, Any], context: Any) -> Any:
        from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny

        if tool == "AskUserQuestion":
            answers = await self.prompter.answer(list(tool_input.get("questions", [])))
            if answers is None:
                return PermissionResultDeny(message="The user did not answer.")
            return PermissionResultAllow(
                updated_input={"questions": tool_input.get("questions", []), "answers": answers}
            )

        outside = outside_project_path(tool, tool_input, self.root)
        if tool in READ_TOOLS and outside is None:
            return PermissionResultAllow()
        # Autonomous: everything inside the project runs; shell commands stay sandboxed.
        if self.autonomous and outside is None and tool not in ALWAYS_ASK_TOOLS:
            return PermissionResultAllow()

        keys = self._keys(tool, tool_input)
        # Outside the project: always ask, never remember.
        if outside is None and keys and all(k in self._session_allowed for k in keys):
            return PermissionResultAllow()

        summary, detail = describe_request(tool, tool_input)
        offer = outside is None and keys is not None
        decision = await self.prompter.decide(
            PermissionRequest(
                tool,
                summary,
                detail,
                outside,
                offer_session=offer,
                session_scope=self._scope_text(tool, keys) if offer and keys else "",
            )
        )
        if decision.choice == "deny":
            reason = decision.reason or "Denied by the user."
            return PermissionResultDeny(message=f"Denied: {reason}")
        if decision.choice == "session" and offer and keys:
            self._session_allowed.update(keys)
        return PermissionResultAllow()

    async def pre_tool_use(
        self, input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        """PreToolUse hook: without GitHub access block every push, with it only the pushes
        that break the guard rails (no force, no deleting, not to main/master)."""
        if not self.github:
            return await pre_tool_use_hook(input_data, tool_use_id, context)
        if input_data.get("tool_name") == "Bash":
            command = str((input_data.get("tool_input") or {}).get("command", ""))
            if is_git_push(command):
                reason = push_violation(command, self.branch_of(self.root))
                if reason:
                    return _deny(
                        f"Push refused: {reason}. Allowed are pushes to feature branches "
                        "without force; main/master only through a pull request."
                    )
            reason = gh_violation(command)
            if reason:
                return _deny(
                    f"GitHub command refused: {reason}. Branches, branch protection, merges and "
                    "repositories are managed by the user."
                )
        return {}

    def hooks(self) -> dict[str, list[Any]]:
        from claude_agent_sdk import HookMatcher

        return {"PreToolUse": [HookMatcher(matcher=None, hooks=[self.pre_tool_use])]}


# ---------------------------------------------------------------- terminal prompter


class TerminalPrompter:
    """Asks in the terminal with prompt_toolkit (works while a turn is streaming)."""

    def __init__(self, ui: Any) -> None:
        from prompt_toolkit import PromptSession

        self._ui = ui
        self._session = PromptSession()
        self.keys: Any = None  # InterruptKeys of the running turn: paused while asking

    async def _line(self, label: str) -> str | None:
        paused = self.keys.paused() if self.keys is not None else contextlib.nullcontext()
        try:
            with paused:
                return (await self._session.prompt_async(label)).strip()
        except (EOFError, KeyboardInterrupt):
            return None

    async def decide(self, request: PermissionRequest) -> Decision:
        self._ui.permission_request(request)
        scope = f" ({request.session_scope})" if request.session_scope else ""
        offer = (
            tr(f"  [s] session{scope}", f"  [s] Sitzung{scope}") if request.offer_session else ""
        )
        self._ui.notice(
            tr(
                f"[y] once{offer}  [n] refuse (n <reason>)",
                f"[j] einmal{offer}  [n] ablehnen (n <Grund>)",
            )
        )
        while True:
            raw = await self._line("  ? ")
            if raw is None:
                return Decision("deny", "Cancelled by the user.")
            head, _, rest = raw.partition(" ")
            head = head.lower()
            if head in ("j", "ja", "y", "yes"):
                return Decision("once")
            if head in ("s", "session") and request.offer_session:
                return Decision("session")
            if head in ("n", "nein", "no"):
                return Decision("deny", rest.strip())
            self._ui.notice(tr("Please enter y, s or n.", "Bitte j, s oder n eingeben."))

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
