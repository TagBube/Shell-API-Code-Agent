import io

import pytest
from rich.console import Console

from saca.agent import ErrorEvent, Notice, Session, SessionStart, TurnEnd
from saca.auth import Credentials
from saca.commands import REGISTRY, CommandContext, dispatch
from saca.costs import CostTracker, ModelUsageRow, usage_rows_from_sdk
from saca.ui import THEME, Ui, bar

from .fakes import FakeBackend

CREDS = Credentials("sk-ant-api03-" + "a" * 30, "env")
START = SessionStart("ANTHROPIC_API_KEY", "claude-sonnet-5-5", "sess-1")


def make(tmp_path, turns=(), limit=2.0):
    buf = io.StringIO()
    ui = Ui(Console(file=buf, theme=THEME, width=110, highlight=False))
    backend = FakeBackend(list(turns))
    session = Session(backend, CREDS, "claude-sonnet-5-5", CostTracker(limit))
    ctx = CommandContext(session, ui, tmp_path, "env", True)
    return ctx, backend, buf


async def run(session, prompt="hi"):
    return [e async for e in session.send(prompt)]


def turn(cost, rows=()):
    return [START, TurnEnd(cost, False, "success", "sess-1", models=tuple(rows))]


# ---- costs
def test_cost_tracker_takes_latest_cumulative_value():
    t = CostTracker(2.0)
    t.update(0.5)
    t.update(0.9)
    assert t.spent == 0.9


def test_cost_tracker_states_and_alerts_fire_once():
    t = CostTracker(2.0)
    t.update(1.0)
    assert t.state == "ok" and t.take_alert() is None
    t.update(1.7)
    assert t.state == "warn" and t.take_alert() == "warn" and t.take_alert() is None
    t.update(2.0)
    assert t.state == "stop" and not t.can_send()
    assert t.take_alert() == "stop" and t.take_alert() is None


def test_raising_the_limit_reopens_sending_and_alerts_again():
    t = CostTracker(2.0)
    t.update(2.1)
    t.take_alert()
    t.set_limit(10.0)
    assert t.can_send() and t.state == "ok"
    t.update(8.5)
    assert t.take_alert() == "warn"


def test_budget_carries_over_segments():
    t = CostTracker(2.0)
    t.update(0.6, [ModelUsageRow("m", 10, 5, 0, 0, 0.6)])
    t.new_segment()
    t.update(0.3, [ModelUsageRow("m", 4, 2, 0, 0, 0.3)])
    assert t.spent == pytest.approx(0.9)
    [row] = t.models()
    assert row.input_tokens == 14 and row.cost_usd == pytest.approx(0.9)


def test_invalid_limit_rejected():
    with pytest.raises(ValueError):
        CostTracker().set_limit(0)


def test_usage_rows_from_sdk_camel_case():
    rows = usage_rows_from_sdk(
        {"claude-sonnet-5-5": {"inputTokens": 3, "outputTokens": 4, "costUSD": 0.01}}
    )
    assert rows[0].input_tokens == 3 and rows[0].cost_usd == 0.01


def test_bar():
    assert bar(0) == "─" * 10
    assert bar(0.001).startswith("━") and bar(0.5) == "━" * 5 + "─" * 5
    assert bar(5) == "━" * 10


# ---- session budget
async def test_session_blocks_when_budget_reached(tmp_path):
    ctx, backend, _ = make(tmp_path, [turn(2.5)])
    events = await run(ctx.session)
    assert any(isinstance(e, Notice) and "reached" in e.text for e in events)
    blocked = await run(ctx.session, "again")
    assert len(blocked) == 1 and isinstance(blocked[0], ErrorEvent)
    assert backend.prompts == ["hi"]  # second prompt never reached the backend


async def test_session_warns_at_80_percent(tmp_path):
    ctx, _, _ = make(tmp_path, [turn(1.7)])
    events = await run(ctx.session)
    assert any(isinstance(e, Notice) and "85 %" in e.text for e in events)


async def test_reset_keeps_spending(tmp_path):
    ctx, backend, _ = make(tmp_path, [turn(0.5), turn(0.25)])
    await run(ctx.session)
    await ctx.session.reset()
    await run(ctx.session)
    assert backend.restarted == [None]
    assert ctx.session.costs.spent == pytest.approx(0.75)


async def test_set_budget_resumes_current_conversation(tmp_path):
    ctx, backend, _ = make(tmp_path, [turn(0.5)])
    await run(ctx.session)
    await ctx.session.set_budget(5.0)
    assert backend.restarted == ["sess-1"] and ctx.session.costs.limit_usd == 5.0


# ---- commands
async def test_help_lists_every_command(tmp_path):
    ctx, _, buf = make(tmp_path)
    await dispatch("/help", ctx)
    out = buf.getvalue()
    for name in ("help", "model", "clear", "cost", "status", "budget", "exit"):
        assert f"/{name}" in out and name in REGISTRY


async def test_exit_and_quit(tmp_path):
    ctx, _, _ = make(tmp_path)
    assert await dispatch("/exit", ctx) is True
    assert await dispatch("/quit", ctx) is True
    assert await dispatch("/help", ctx) is False


async def test_unknown_command_suggests(tmp_path):
    ctx, _, buf = make(tmp_path)
    await dispatch("/modle", ctx)
    assert "/model" in buf.getvalue()


async def test_model_switch(tmp_path):
    ctx, backend, buf = make(tmp_path)
    await dispatch("/model opus", ctx)
    assert backend.model == "claude-opus-5-5" and ctx.session.model == "claude-opus-5-5"
    await dispatch("/model gibtsnicht", ctx)
    assert "Unknown model" in buf.getvalue()
    assert backend.model == "claude-opus-5-5"


async def test_model_without_args_lists_options(tmp_path):
    ctx, _, buf = make(tmp_path)
    await dispatch("/model", ctx)
    assert "claude-sonnet-5-5" in buf.getvalue() and "haiku" in buf.getvalue()


async def test_clear_resets_and_clears_session_approvals(tmp_path):
    class Perms:
        cleared = False

        def clear_session(self):
            self.cleared = True

    ctx, backend, _ = make(tmp_path)
    ctx.permissions = Perms()
    await dispatch("/clear", ctx)
    assert backend.restarted == [None] and ctx.permissions.cleared


async def test_cost_shows_models_and_total(tmp_path):
    row = ModelUsageRow("claude-sonnet-5-5", 1000, 200, 50, 0, 0.0421)
    ctx, _, buf = make(tmp_path, [turn(0.0421, [row])])
    await run(ctx.session)
    await dispatch("/cost", ctx)
    out = buf.getvalue()
    assert "sonnet-5-5" in out and "$0.0421" in out and "estimate" in out


async def test_cost_without_requests(tmp_path):
    ctx, _, buf = make(tmp_path)
    await dispatch("/cost", ctx)
    assert "No request sent yet" in buf.getvalue()


async def test_budget_show_and_set(tmp_path):
    ctx, _, buf = make(tmp_path)
    await dispatch("/budget 5", ctx)
    assert ctx.session.costs.limit_usd == 5.0
    await dispatch("/budget abc", ctx)
    await dispatch("/budget -1", ctx)
    assert ctx.session.costs.limit_usd == 5.0
    assert "Not a valid number" in buf.getvalue() and "greater than 0" in buf.getvalue()


async def test_status_shows_login_and_budget(tmp_path):
    ctx, _, buf = make(tmp_path, [turn(0.1)])
    await run(ctx.session)
    await dispatch("/status", ctx)
    out = buf.getvalue()
    for expected in ("Folder", "Model", "API key", "source: env", "Budget", "sess-1"):
        assert expected in out
    assert "checked on the first request" not in out  # verified after the first request
    assert "sk-ant" not in out


async def test_status_before_first_request_says_unverified(tmp_path):
    ctx, _, buf = make(tmp_path)
    await dispatch("/status", ctx)
    assert "checked on the first request" in buf.getvalue()


# ---- /compact, /resume (milestone 5)
async def test_compact_forwards_to_the_model_as_a_normal_turn(tmp_path):
    ctx, _, _ = make(tmp_path)
    sent = []

    async def run_prompt(text):
        sent.append(text)

    ctx.run_prompt = run_prompt
    await dispatch("/compact nur Code behalten", ctx)
    await dispatch("/compact", ctx)
    assert sent == ["/compact nur Code behalten", "/compact"]


async def test_compact_without_runner_reports_error(tmp_path):
    ctx, _, buf = make(tmp_path)
    await dispatch("/compact", ctx)
    assert "not available" in buf.getvalue()


def sessions(_folder):
    from saca.agent import SessionInfo

    return [SessionInfo("id-1", "Erste Sitzung", 1_000), SessionInfo("id-2", "Zweite", 500)]


async def test_resume_lists_and_resumes(tmp_path):
    ctx, backend, buf = make(tmp_path, [turn(0.4)])
    ctx.list_sessions = sessions
    await run(ctx.session)
    await dispatch("/resume", ctx)
    assert "Erste Sitzung" in buf.getvalue()
    await dispatch("/resume 2", ctx)
    assert backend.restarted == ["id-2"] and ctx.session.session_id == "id-2"
    assert ctx.session.costs.spent == pytest.approx(0.4)  # spending is kept


@pytest.mark.parametrize("arg", ["0", "9", "abc"])
async def test_resume_rejects_bad_number(tmp_path, arg):
    ctx, backend, buf = make(tmp_path)
    ctx.list_sessions = sessions
    await dispatch(f"/resume {arg}", ctx)
    assert not getattr(backend, "restarted", []) and "No session" in buf.getvalue()


async def test_resume_without_sessions(tmp_path):
    ctx, _, buf = make(tmp_path)
    ctx.list_sessions = lambda _f: []
    await dispatch("/resume", ctx)
    assert "No earlier sessions" in buf.getvalue()


async def test_resume_survives_unreadable_store(tmp_path):
    ctx, _, buf = make(tmp_path)

    def broken(_f):
        raise OSError("kaputt")

    ctx.list_sessions = broken
    await dispatch("/resume", ctx)
    assert "not readable" in buf.getvalue()


# ---- /autonomous (alias /autonom) and status (3.3a, 3.3b)
async def test_autonom_command_toggles_mode(tmp_path):
    from saca.permissions import PermissionManager

    ctx, backend, buf = make(tmp_path)
    ctx.permissions = PermissionManager(tmp_path, object())
    await dispatch("/autonom", ctx)
    assert "Ask" in buf.getvalue()
    await dispatch("/autonomous on", ctx)
    assert ctx.permissions.autonomous is True
    assert backend.restarted == [None]
    await dispatch("/autonomous off", ctx)
    assert ctx.permissions.autonomous is False
    await dispatch("/autonom vielleicht", ctx)
    assert "Please use /autonomous on" in buf.getvalue()


async def test_status_shows_mode_and_github(tmp_path):
    from saca.permissions import PermissionManager

    ctx, _, buf = make(tmp_path)
    ctx.permissions = PermissionManager(tmp_path, object(), autonomous=True, github=True)
    await dispatch("/status", ctx)
    out = buf.getvalue()
    assert "Autonomous" in out and "feature branches" in out
