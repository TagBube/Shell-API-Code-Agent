from saca.agent import ErrorEvent, Notice, Session, TextDelta, ToolCall, TurnEnd
from saca.costs import CostTracker
from saca.demo import DEMO_CREDENTIALS, DemoBackend
from saca.permissions import Decision, PermissionManager


class Prompter:
    def __init__(self, *decisions):
        self.decisions = list(decisions)
        self.requests = []

    async def decide(self, request):
        self.requests.append(request)
        return self.decisions.pop(0)

    async def answer(self, questions):
        return {questions[0]["question"]: questions[0]["options"][0]["label"]}


def make(tmp_path, *decisions):
    prompter = Prompter(*decisions)
    manager = PermissionManager(tmp_path, prompter)
    session = Session(
        DemoBackend(manager, "claude-sonnet-5-5", delay=0),
        DEMO_CREDENTIALS,
        "claude-sonnet-5-5",
        CostTracker(2.0),
    )
    return session, prompter


async def run(session, prompt):
    return [e async for e in session.send(prompt)]


def text(events):
    return "".join(e.text for e in events if isinstance(e, TextDelta))


async def test_default_scenario_asks_for_edit_and_bash(tmp_path):
    session, prompter = make(tmp_path, Decision("once"), Decision("once"))
    events = await run(session, "mach was")
    assert [r.tool for r in prompter.requests] == ["Edit", "Bash"]
    assert [e.name for e in events if isinstance(e, ToolCall)] == ["Read", "Edit", "Bash"]
    assert isinstance(events[-1], TurnEnd) and session.costs.spent > 0


async def test_denied_edit_skips_bash(tmp_path):
    session, prompter = make(tmp_path, Decision("deny", "nein"))
    events = await run(session, "mach was")
    assert [r.tool for r in prompter.requests] == ["Edit"]
    assert "unverändert" in text(events)


async def test_outside_scenario_marks_path(tmp_path):
    session, prompter = make(tmp_path, Decision("deny"))
    await run(session, "schau außerhalb")
    assert prompter.requests[0].outside_path == "/etc/hosts"


async def test_push_scenario_is_blocked_by_hook(tmp_path):
    session, prompter = make(tmp_path)
    events = await run(session, "bitte push")
    assert "Blockiert" in text(events) and prompter.requests == []


async def test_question_scenario(tmp_path):
    session, _ = make(tmp_path)
    events = await run(session, "stell eine frage")
    assert "Klein anfangen" in text(events)


async def test_budget_warning_and_stop_in_demo(tmp_path):
    session, _ = make(tmp_path, *[Decision("once")] * 20)
    notices = []
    for _ in range(5):
        for e in await run(session, "weiter"):
            if isinstance(e, Notice | ErrorEvent):
                notices.append(e.text)
    joined = " ".join(notices)
    assert "Budget" in joined and "erreicht" in joined


async def test_interrupt_ends_turn_aborted(tmp_path):
    session, _ = make(tmp_path, Decision("once"), Decision("once"))
    backend = session.backend
    events = []
    async for e in session.send("mach was"):
        events.append(e)
        if isinstance(e, TextDelta):
            await backend.interrupt()
    assert isinstance(events[-1], TurnEnd) and events[-1].aborted


async def test_demo_compact(tmp_path):
    session, _ = make(tmp_path)
    events = await run(session, "/compact")
    assert any(isinstance(e, Notice) and "verdichtet" in e.text for e in events)
