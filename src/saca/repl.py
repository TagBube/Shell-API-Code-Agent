"""REPL loop: prompt_toolkit input with a persistent status line, streamed output,
slash commands. Ctrl+C interrupts the running answer."""

from __future__ import annotations

import asyncio
import contextlib
import signal

from prompt_toolkit import PromptSession
from prompt_toolkit.completion import WordCompleter
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.history import InMemoryHistory  # in memory: prompts are not written to disk
from prompt_toolkit.styles import Style

from .agent import ErrorEvent, Notice, Session, TextDelta, ToolCall, TurnEnd
from .auth import AuthError
from .commands import REGISTRY, CommandContext, dispatch
from .costs import format_usd
from .i18n import tr
from .keyboard import InterruptKeys
from .ui import Ui, toolbar_parts

PROMPT_STYLE = Style.from_dict(
    {
        "bottom-toolbar": "noreverse fg:#808080 bg:default",
        "tb": "noreverse fg:#808080",
        "tb.ok": "noreverse fg:#5fb3a1",
        "tb.warn": "noreverse fg:#d9a441",
        "tb.stop": "noreverse fg:#d96b6b",
        "prompt": "fg:#5fb3a1 bold",
    }
)


def error_text(subtype: str, detail: str) -> str:
    if subtype == "error_max_budget_usd":
        return tr(
            "Budget limit for this request reached. Raise it with /budget <usd>.",
            "Budgetgrenze für diese Anfrage erreicht. Mit /budget <usd> erhöhen.",
        )
    if subtype == "error_max_turns":
        return tr("Maximum number of turns reached.", "Maximale Rundenzahl erreicht.")
    return tr(f"Error: {detail}", f"Fehler: {detail}")


async def run_turn(
    session: Session, ui: Ui, prompt: str, keys: InterruptKeys | None = None
) -> None:
    """Send one prompt and render the events. Raises AuthError if the auth guard trips."""
    loop = asyncio.get_running_loop()
    interrupted = False

    def on_sigint() -> None:
        nonlocal interrupted
        if interrupted:
            return
        interrupted = True
        asyncio.ensure_future(session.interrupt())

    with contextlib.suppress(NotImplementedError, RuntimeError):  # not on every platform
        loop.add_signal_handler(signal.SIGINT, on_sigint)
    # Ctrl+C as a key, so the terminal does not send SIGINT to the agent process as well.
    if keys is not None:
        keys.start(on_sigint)
    streaming = False
    try:
        async for event in session.send(prompt):
            if isinstance(event, TextDelta):
                streaming = True
                ui.stream(event.text)
                continue
            if streaming:
                ui.end_stream()
                streaming = False
            if isinstance(event, ToolCall):
                ui.tool_line(event.name, event.summary)
            elif isinstance(event, Notice):
                ui.notice(event.text)
            elif isinstance(event, ErrorEvent):
                ui.error(event.text)
            elif isinstance(event, TurnEnd):
                if event.aborted or interrupted:
                    ui.notice(tr("Answer cancelled.", "Antwort abgebrochen."))
                elif event.is_error:
                    detail = "; ".join(event.errors) or event.subtype
                    ui.error(error_text(event.subtype, detail))
    finally:
        if keys is not None:
            keys.stop()
        with contextlib.suppress(NotImplementedError, RuntimeError):
            loop.remove_signal_handler(signal.SIGINT)
        if streaming:
            ui.end_stream()
    ui.console.print()


def _flags(ctx: CommandContext) -> tuple[str, ...]:
    perms = ctx.permissions
    if perms is None:
        return ()
    return tuple(
        name
        for name, on in (
            (tr("autonomous", "autonom"), perms.autonomous),
            ("github", perms.github),
        )
        if on
    )


def make_toolbar(session: Session, ctx: CommandContext):
    def toolbar() -> FormattedText:
        c = session.costs
        return FormattedText(
            toolbar_parts(
                session.model,
                ctx.folder,
                format_usd(c.spent),
                format_usd(c.limit_usd),
                c.fraction,
                c.state,
                _flags(ctx),
            )
        )

    return toolbar


async def run_repl(ctx: CommandContext) -> int:
    session, ui = ctx.session, ctx.ui

    async def run_prompt(text: str) -> None:
        await run_turn(session, ui, text, ctx.keys)

    ctx.run_prompt = run_prompt
    completer = WordCompleter([f"/{name}" for name in REGISTRY], WORD=True, ignore_case=True)
    prompt = PromptSession(
        history=InMemoryHistory(),
        completer=completer,
        complete_while_typing=False,
        bottom_toolbar=make_toolbar(session, ctx),
        style=PROMPT_STYLE,
    )
    message = FormattedText([("class:prompt", "  › ")])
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
            if text.startswith("/"):
                try:
                    if await dispatch(text, ctx):
                        break
                except AuthError as exc:
                    ui.error(str(exc))
                    return 2
                continue
            try:
                await run_turn(session, ui, text, ctx.keys)
            except AuthError as exc:
                ui.error(str(exc))
                return 2
    finally:
        await session.close()
    return 0
