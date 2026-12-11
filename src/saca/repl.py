"""REPL loop: prompt_toolkit input, streamed output, Ctrl+C interrupts the running answer."""

from __future__ import annotations

import asyncio
import contextlib
import signal
from pathlib import Path

from prompt_toolkit import PromptSession
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.history import InMemoryHistory  # in memory: prompts are not written to disk

from .agent import ErrorEvent, Notice, Session, SessionStart, TextDelta, ToolCall, TurnEnd
from .auth import AuthError
from .ui import Ui

HELP_TEXT = "Meilenstein 2: nur /help und /exit. Weitere Befehle folgen in Meilenstein 4."


async def run_turn(session: Session, ui: Ui, folder: Path, prompt: str) -> None:
    """Send one prompt and render the events. Raises AuthError if the auth guard trips."""
    loop = asyncio.get_running_loop()
    interrupted = False

    def on_sigint() -> None:
        nonlocal interrupted
        interrupted = True
        asyncio.ensure_future(session.interrupt())

    with contextlib.suppress(NotImplementedError, RuntimeError):  # not on every platform
        loop.add_signal_handler(signal.SIGINT, on_sigint)
    streaming = False
    try:
        async for event in session.send(prompt):
            if isinstance(event, TextDelta):
                streaming = True
                ui.stream(event.text)
            elif isinstance(event, ToolCall):
                if streaming:
                    ui.end_stream()
                    streaming = False
                ui.tool_line(event.name, event.summary)
            elif isinstance(event, Notice):
                ui.notice(event.text)
            elif isinstance(event, ErrorEvent):
                ui.error(event.text)
            elif isinstance(event, TurnEnd):
                if streaming:
                    ui.end_stream()
                    streaming = False
                if event.aborted or interrupted:
                    ui.notice("Antwort abgebrochen.")
                elif event.is_error:
                    detail = "; ".join(event.errors) or event.subtype
                    ui.error(f"Fehler: {detail}")
            elif isinstance(event, SessionStart):
                pass
    finally:
        with contextlib.suppress(NotImplementedError, RuntimeError):
            loop.remove_signal_handler(signal.SIGINT)
        if streaming:
            ui.end_stream()
    ui.footer(session.model, folder, session.total_cost_usd)


async def run_repl(session: Session, ui: Ui, folder: Path) -> int:
    prompt = PromptSession(history=InMemoryHistory())
    message = FormattedText([("ansicyan", "  › ")])
    try:
        while True:
            try:
                text = (await prompt.prompt_async(message)).strip()
            except KeyboardInterrupt:
                continue  # Ctrl+C at the prompt only clears the line
            except EOFError:
                break
            if not text:
                continue
            if text in ("/exit", "/quit"):
                break
            if text == "/help":
                ui.notice(HELP_TEXT)
                continue
            if text.startswith("/"):
                ui.notice(f"Unbekannter Befehl: {text.split()[0]} (siehe /help)")
                continue
            try:
                await run_turn(session, ui, folder, text)
            except AuthError as exc:
                ui.error(str(exc))
                return 2
    finally:
        await session.close()
    return 0
