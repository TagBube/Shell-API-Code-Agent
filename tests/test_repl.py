import io

import pytest
from rich.console import Console

from saca.agent import Session, SessionStart, TextDelta, ToolCall, TurnEnd
from saca.auth import AuthError, Credentials
from saca.repl import run_turn
from saca.ui import THEME, Ui

from .fakes import FakeBackend

CREDS = Credentials("sk-ant-api03-" + "a" * 30, "env")


def make_ui():
    buf = io.StringIO()
    return Ui(Console(file=buf, theme=THEME, width=100, highlight=False)), buf


async def test_turn_renders_text_tool_and_footer(tmp_path):
    ui, buf = make_ui()
    start = SessionStart("ANTHROPIC_API_KEY", "claude-sonnet-5-5", "s")
    backend = FakeBackend(
        [
            [
                start,
                TextDelta("Hallo "),
                ToolCall("t1", "Read", "a.py"),
                TurnEnd(0.0123, False, "ok", "s"),
            ]
        ]
    )
    session = Session(backend, CREDS, "claude-sonnet-5-5")
    await run_turn(session, ui, tmp_path, "hi")
    out = buf.getvalue()
    assert "Hallo" in out and "Read" in out and "a.py" in out
    assert "$0.0123" in out and "sonnet-5-5" in out


async def test_turn_propagates_auth_guard(tmp_path):
    ui, buf = make_ui()
    backend = FakeBackend([[SessionStart("none", "m", "s"), TextDelta("secret")]])
    with pytest.raises(AuthError):
        await run_turn(Session(backend, CREDS, "m"), ui, tmp_path, "hi")
    assert "secret" not in buf.getvalue()
