import pytest
from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny

from saca.permissions import (
    Decision,
    PermissionManager,
    is_git_push,
    outside_project_path,
    pre_tool_use_hook,
    project_files_of_interest,
)
from saca.sandbox import missing_sandbox_tools


class ScriptedPrompter:
    def __init__(self, decisions=(), answers=None):
        self.decisions = list(decisions)
        self.requests = []
        self._answers = answers

    async def decide(self, request):
        self.requests.append(request)
        return self.decisions.pop(0)

    async def answer(self, questions):
        return self._answers


def manager(tmp_path, *decisions, answers=None):
    prompter = ScriptedPrompter(decisions, answers)
    return PermissionManager(tmp_path, prompter), prompter


# ---- git push guard
@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git push origin main",
        "git -C /x push",
        "git -c user.name=a push --force",
        "ls && git push",
        "echo hi; git push origin x",
        'bash -c "git push"',
        "git  push",
    ],
)
def test_git_push_detected(command):
    assert is_git_push(command)


@pytest.mark.parametrize(
    "command",
    ["git status", "git commit -m 'fix push bug'", "echo git push", "git log --oneline", "ls"],
)
def test_git_push_not_flagged(command):
    assert not is_git_push(command)


async def test_hook_denies_push_and_allows_rest():
    deny = await pre_tool_use_hook(
        {"tool_name": "Bash", "tool_input": {"command": "git push origin main"}}, "t", None
    )
    assert deny["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert (
        await pre_tool_use_hook(
            {"tool_name": "Bash", "tool_input": {"command": "git status"}}, "t", None
        )
        == {}
    )
    assert await pre_tool_use_hook({"tool_name": "Read", "tool_input": {}}, "t", None) == {}


# ---- path guard
def test_outside_path_detection(tmp_path):
    assert outside_project_path("Read", {"file_path": "src/a.py"}, tmp_path) is None
    assert outside_project_path("Read", {"file_path": str(tmp_path / "a.py")}, tmp_path) is None
    assert outside_project_path("Read", {"file_path": "/etc/passwd"}, tmp_path) == "/etc/passwd"
    assert outside_project_path("Read", {"file_path": "../x"}, tmp_path) == "../x"
    assert outside_project_path("Read", {"file_path": "~/.ssh/id_rsa"}, tmp_path)
    assert outside_project_path("Glob", {"pattern": "/etc/*"}, tmp_path)
    assert outside_project_path("Glob", {"pattern": "**/*.py"}, tmp_path) is None
    assert outside_project_path("Grep", {"pattern": "x"}, tmp_path) is None


def test_symlink_escape_is_outside(tmp_path):
    outside = tmp_path.parent / (tmp_path.name + "_other")
    outside.mkdir()
    (tmp_path / "link").symlink_to(outside)
    assert outside_project_path("Read", {"file_path": "link/secret"}, tmp_path)


# ---- can_use_tool
async def test_read_inside_project_needs_no_question(tmp_path):
    mgr, prompter = manager(tmp_path)
    result = await mgr.can_use_tool("Read", {"file_path": "a.py"}, None)
    assert isinstance(result, PermissionResultAllow) and prompter.requests == []


async def test_write_asks_once_then_asks_again(tmp_path):
    mgr, prompter = manager(tmp_path, Decision("once"), Decision("once"))
    for _ in range(2):
        assert isinstance(
            await mgr.can_use_tool("Write", {"file_path": "a", "content": "x"}, None),
            PermissionResultAllow,
        )
    assert len(prompter.requests) == 2


async def test_session_allow_remembered_for_tool(tmp_path):
    mgr, prompter = manager(tmp_path, Decision("session"))
    await mgr.can_use_tool("Edit", {"file_path": "a"}, None)
    result = await mgr.can_use_tool("Edit", {"file_path": "b"}, None)
    assert isinstance(result, PermissionResultAllow) and len(prompter.requests) == 1
    mgr.clear_session()
    mgr.prompter.decisions.append(Decision("once"))
    await mgr.can_use_tool("Edit", {"file_path": "c"}, None)
    assert len(prompter.requests) == 2


async def test_bash_session_allow_is_per_exact_command(tmp_path):
    mgr, prompter = manager(tmp_path, Decision("session"), Decision("deny", "zu riskant"))
    await mgr.can_use_tool("Bash", {"command": "ls"}, None)
    assert isinstance(
        await mgr.can_use_tool("Bash", {"command": "ls"}, None), PermissionResultAllow
    )
    other = await mgr.can_use_tool("Bash", {"command": "rm -rf x"}, None)
    assert isinstance(other, PermissionResultDeny) and "zu riskant" in other.message
    assert len(prompter.requests) == 2


async def test_deny_carries_reason(tmp_path):
    mgr, _ = manager(tmp_path, Decision("deny", "nicht jetzt"))
    result = await mgr.can_use_tool("Write", {"file_path": "a"}, None)
    assert isinstance(result, PermissionResultDeny) and "nicht jetzt" in result.message


async def test_outside_read_always_asks_and_is_not_remembered(tmp_path):
    mgr, prompter = manager(tmp_path, Decision("session"), Decision("deny"))
    first = await mgr.can_use_tool("Read", {"file_path": "/etc/hosts"}, None)
    assert isinstance(first, PermissionResultAllow)
    second = await mgr.can_use_tool("Read", {"file_path": "/etc/hosts"}, None)
    assert isinstance(second, PermissionResultDeny)
    assert all(r.outside_path and not r.offer_session for r in prompter.requests)


async def test_ask_user_question_is_answered(tmp_path):
    questions = [{"question": "Welche?", "options": [{"label": "A"}, {"label": "B"}]}]
    mgr, _ = manager(tmp_path, answers={"Welche?": "A"})
    result = await mgr.can_use_tool("AskUserQuestion", {"questions": questions}, None)
    assert isinstance(result, PermissionResultAllow)
    assert result.updated_input == {"questions": questions, "answers": {"Welche?": "A"}}


async def test_unanswered_question_is_denied(tmp_path):
    mgr, _ = manager(tmp_path, answers=None)
    result = await mgr.can_use_tool("AskUserQuestion", {"questions": []}, None)
    assert isinstance(result, PermissionResultDeny)


def test_hooks_registered_for_pretooluse(tmp_path):
    mgr, _ = manager(tmp_path)
    assert pre_tool_use_hook in mgr.hooks()["PreToolUse"][0].hooks


# ---- trust / sandbox
def test_project_files_listed(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("x")
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text("{}")
    assert project_files_of_interest(tmp_path) == ["CLAUDE.md", ".claude/settings.json"]


def test_sandbox_prerequisites():
    assert missing_sandbox_tools("linux", which=lambda b: None) == ["bubblewrap", "socat"]
    assert missing_sandbox_tools("linux", which=lambda b: "/usr/bin/" + b) == []
    assert missing_sandbox_tools("darwin", which=lambda b: None) == []
