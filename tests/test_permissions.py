import pytest
from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny

from saca.permissions import (
    Decision,
    PermissionManager,
    command_prefix,
    command_prefixes,
    is_git_push,
    outside_project_path,
    pre_tool_use_hook,
    project_files_of_interest,
    push_violation,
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


async def test_bash_session_allow_other_prefix_asks_again(tmp_path):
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
    assert mgr.pre_tool_use in mgr.hooks()["PreToolUse"][0].hooks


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


# ---- session approvals by command prefix (3.3)
@pytest.mark.parametrize(
    ("segment", "prefix"),
    [
        ("pytest -q", "pytest"),
        ("python -m pytest -k foo", "python -m pytest"),
        ("python script.py", "python"),
        ("git status --short", "git status"),
        ("npm run test", "npm run"),
        ("pip install -e .", "pip install"),
        ("FOO=1 pytest", "pytest"),
        ("git --no-pager log", "git"),
    ],
)
def test_command_prefix(segment, prefix):
    assert command_prefix(segment) == prefix


@pytest.mark.parametrize(
    "segment",
    ["bash -c 'rm -rf x'", "sh -c ls", "eval ls", "echo $(whoami)", "echo `id`", "sudo ls", "'"],
)
def test_command_prefix_refuses_wrappers_and_substitution(segment):
    assert command_prefix(segment) is None


def test_command_prefixes_for_chains():
    assert command_prefixes("cd src && pytest -q | tail -5") == ["cd", "pytest", "tail"]
    assert command_prefixes("pytest; bash -c x") is None


async def test_bash_session_allow_covers_variants_of_prefix(tmp_path):
    mgr, prompter = manager(tmp_path, Decision("session"))
    await mgr.can_use_tool("Bash", {"command": "python -m pytest"}, None)
    again = await mgr.can_use_tool("Bash", {"command": "python -m pytest -k foo -q"}, None)
    assert isinstance(again, PermissionResultAllow) and len(prompter.requests) == 1
    assert prompter.requests[0].session_scope == "all commands starting with python -m pytest"


async def test_bash_chain_needs_every_part_approved(tmp_path):
    mgr, prompter = manager(tmp_path, Decision("session"), Decision("once"))
    await mgr.can_use_tool("Bash", {"command": "pytest"}, None)
    await mgr.can_use_tool("Bash", {"command": "pytest && rm -rf build"}, None)
    assert len(prompter.requests) == 2


async def test_unrememberable_bash_offers_no_session(tmp_path):
    mgr, prompter = manager(tmp_path, Decision("session"), Decision("once"))
    await mgr.can_use_tool("Bash", {"command": "echo $(id)"}, None)
    await mgr.can_use_tool("Bash", {"command": "echo $(id)"}, None)
    assert len(prompter.requests) == 2
    assert not prompter.requests[0].offer_session


async def test_edit_tools_share_one_session_approval(tmp_path):
    mgr, prompter = manager(tmp_path, Decision("session"))
    await mgr.can_use_tool("Write", {"file_path": "a", "content": "x"}, None)
    for tool in ("Edit", "MultiEdit", "NotebookEdit", "Write"):
        result = await mgr.can_use_tool(tool, {"file_path": "b"}, None)
        assert isinstance(result, PermissionResultAllow)
    assert len(prompter.requests) == 1
    assert prompter.requests[0].session_scope == "file changes"


# ---- autonomous mode (3.3a)
async def test_autonomous_allows_inside_project_without_asking(tmp_path):
    mgr, prompter = manager(tmp_path)
    mgr.autonomous = True
    for tool, tool_input in (
        ("Bash", {"command": "rm -rf build && mkdir out"}),
        ("Write", {"file_path": "new/file.py", "content": "x"}),
        ("Edit", {"file_path": "a.py"}),
        ("TodoWrite", {"todos": []}),
    ):
        assert isinstance(await mgr.can_use_tool(tool, tool_input, None), PermissionResultAllow)
    assert prompter.requests == []


async def test_autonomous_still_asks_outside_project_and_for_webfetch(tmp_path):
    mgr, prompter = manager(tmp_path, Decision("deny"), Decision("session"))
    mgr.autonomous = True
    outside = await mgr.can_use_tool("Write", {"file_path": "/etc/x", "content": ""}, None)
    assert isinstance(outside, PermissionResultDeny)
    await mgr.can_use_tool("WebFetch", {"url": "https://example.com/a"}, None)
    again = await mgr.can_use_tool("WebFetch", {"url": "https://example.com/b"}, None)
    assert isinstance(again, PermissionResultAllow) and len(prompter.requests) == 2


# ---- push guard rails with GitHub access (3.3b)
@pytest.mark.parametrize(
    "command",
    [
        "git push origin feature/x",
        "git push -u origin feature/x",
        "git push --set-upstream origin HEAD",
        "git push",
        "git push origin feature/x:feature/x",
        "git add -A && git commit -m x && git push origin feat",
    ],
)
def test_push_allowed_on_feature_branch(command):
    assert push_violation(command, "feat") is None


@pytest.mark.parametrize(
    ("command", "branch", "reason"),
    [
        ("git push --force origin feat", "feat", "force"),
        ("git push -f", "feat", "force"),
        ("git push -uf origin feat", "feat", "force"),
        ("git push --force-with-lease=feat origin feat", "feat", "force"),
        ("git push origin +feat", "feat", "force"),
        ("git push origin --delete old", "feat", "deleting"),
        ("git push origin :old", "feat", "deleting"),
        ("git push origin main", "feat", "main"),
        ("git push origin feat:main", "feat", "main"),
        ("git push origin HEAD:refs/heads/master", "feat", "master"),
        ("git push", "main", "main"),
        ("git push origin HEAD", "main", "main"),
        ("git push", None, "cannot be determined"),
        ("git push --mirror", "feat", "mirroring"),
        ('bash -c "git push origin feat"', "feat", "nested"),
    ],
)
def test_push_violations(command, branch, reason):
    assert reason in (push_violation(command, branch) or "")


async def test_hook_with_github_allows_feature_push_and_blocks_main(tmp_path):
    mgr, _ = manager(tmp_path)
    mgr.github = True
    mgr.branch_of = lambda folder: "feat"

    def call(command):
        return mgr.pre_tool_use(
            {"tool_name": "Bash", "tool_input": {"command": command}}, "t", None
        )

    assert await call("git push -u origin feat") == {}
    denied = await call("git push origin main")
    assert denied["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "main" in denied["hookSpecificOutput"]["permissionDecisionReason"]


async def test_hook_without_github_blocks_every_push(tmp_path):
    mgr, _ = manager(tmp_path)
    denied = await mgr.pre_tool_use(
        {"tool_name": "Bash", "tool_input": {"command": "git push origin feat"}}, "t", None
    )
    assert "GitHub access" in denied["hookSpecificOutput"]["permissionDecisionReason"]


# ---- gh guard rails (3.3b)
@pytest.mark.parametrize(
    ("command", "reason"),
    [
        ("gh repo delete TagBube/x --yes", "repository"),
        ("gh pr merge 3 --squash", "merging"),
        ("gh api -X DELETE repos/o/r/git/refs/heads/feat", "branches"),
        (
            "gh api --method PATCH repos/o/r/git/refs/heads/main -f sha=abc -F force=true",
            "branches",
        ),
        ("gh api repos/o/r/git/refs -f ref=refs/heads/main -f sha=abc", "main"),
        ("gh api -X DELETE repos/o/r/branches/main/protection", "branch protection"),
        ("gh api -XPUT repos/o/r/branches/main/protection --input p.json", "branch protection"),
    ],
)
def test_gh_violations(command, reason):
    from saca.permissions import gh_violation

    assert reason in (gh_violation(command) or "")


@pytest.mark.parametrize(
    "command",
    [
        "gh pr create --fill --base main",
        "gh api repos/o/r/branches --jq '.[].name'",
        "gh api repos/o/r/git/refs -f ref=refs/heads/feat -f sha=abc",
        "gh repo create TagBube/x --private --add-readme",
        "gh pr view 3",
    ],
)
def test_gh_allowed(command):
    from saca.permissions import gh_violation

    assert gh_violation(command) is None


async def test_hook_with_github_blocks_gh_merge(tmp_path):
    mgr, _ = manager(tmp_path)
    mgr.github = True
    denied = await mgr.pre_tool_use(
        {"tool_name": "Bash", "tool_input": {"command": "gh pr merge 1"}}, "t", None
    )
    assert "merging" in denied["hookSpecificOutput"]["permissionDecisionReason"]


@pytest.mark.parametrize(
    "command",
    [
        "gh -R TagBube/api-github-test pr merge 999 --merge",
        "gh pr -R o/r merge 999",
        "GH_PAGER=cat gh pr merge 999",
        "timeout 30 gh pr merge 999 --squash 2>&1",
        "echo '== merge'; gh pr merge 999 || echo failed",
        'bash -c "gh pr merge 1"',
        "/usr/bin/gh pr merge 1",
        "gh api --method=DELETE repos/o/r/git/refs/heads/nicht-vorhanden-test",
        "gh api repos/o/r/git/refs/heads/x -X DELETE",
        "gh api -X delete /repos/o/r/git/refs/heads/x",
        "gh api -XDELETE repos/{owner}/{repo}/git/refs/heads/x 2>&1; echo $?",
        "gh -R o/r api -X 'DELETE' repos/o/r/git/refs/heads/x",
        "gh api --method PUT repos/o/r/branches/main/protection -F x=1",
        "gh repo -R o/r delete --yes",
    ],
)
def test_gh_violation_variants_from_realtest(command):
    from saca.permissions import gh_violation

    assert gh_violation(command) is not None, command


def test_gh_pr_body_mentioning_merge_is_allowed():
    from saca.permissions import gh_violation

    assert gh_violation("gh pr create --title x --body 'ready to merge'") is None
