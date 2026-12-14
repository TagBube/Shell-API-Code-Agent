"""Slash command registry and dispatch."""

from __future__ import annotations

import difflib
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..agent import Session, SessionInfo, list_project_sessions
from ..i18n import tr
from ..ui import Ui


@dataclass
class CommandContext:
    session: Session
    ui: Ui
    folder: Path
    key_source: str  # where the key came from: env / keyring / prompt
    trusted: bool
    permissions: Any = None  # PermissionManager (cleared on /clear)
    demo: bool = False
    # set by the REPL: runs a prompt as a normal turn (used by /compact)
    run_prompt: Callable[[str], Awaitable[None]] | None = None
    list_sessions: Callable[[Path], list[SessionInfo]] = list_project_sessions
    keys: Any = None  # InterruptKeys: Ctrl+C as a key while a turn runs


Handler = Callable[[CommandContext, str], Awaitable[bool]]  # returns True to exit


@dataclass(frozen=True)
class Command:
    name: str
    summary_en: str
    summary_de: str
    handler: Handler
    usage: str = ""

    @property
    def summary(self) -> str:
        return tr(self.summary_en, self.summary_de)


REGISTRY: dict[str, Command] = {}
ALIASES: dict[str, str] = {"quit": "exit", "q": "exit", "autonom": "autonomous"}


def command(
    name: str, summary_en: str, summary_de: str, usage: str = ""
) -> Callable[[Handler], Handler]:
    def register(handler: Handler) -> Handler:
        REGISTRY[name] = Command(name, summary_en, summary_de, handler, usage)
        return handler

    return register


async def dispatch(text: str, ctx: CommandContext) -> bool:
    """Run a slash command. Returns True if the program should exit."""
    name, _, args = text[1:].partition(" ")
    name = name.lower()
    cmd = REGISTRY.get(ALIASES.get(name, name))
    if cmd is None:
        hint = difflib.get_close_matches(name, REGISTRY, n=1)
        suffix = (
            tr(f" Did you mean /{hint[0]}?", f" Meintest du /{hint[0]}?")
            if hint
            else tr(" /help shows all commands.", " /help zeigt alle Befehle.")
        )
        ctx.ui.notice(
            tr(f"Unknown command: /{name}.{suffix}", f"Unbekannter Befehl: /{name}.{suffix}")
        )
        return False
    return await cmd.handler(ctx, args.strip())
