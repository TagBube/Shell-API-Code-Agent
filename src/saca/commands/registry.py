"""Slash command registry and dispatch."""

from __future__ import annotations

import difflib
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..agent import Session, SessionInfo, list_project_sessions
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
    summary: str
    handler: Handler
    usage: str = ""


REGISTRY: dict[str, Command] = {}


def command(name: str, summary: str, usage: str = "") -> Callable[[Handler], Handler]:
    def register(handler: Handler) -> Handler:
        REGISTRY[name] = Command(name, summary, handler, usage)
        return handler

    return register


async def dispatch(text: str, ctx: CommandContext) -> bool:
    """Run a slash command. Returns True if the program should exit."""
    name, _, args = text[1:].partition(" ")
    name = name.lower()
    if name in ("quit", "q"):
        name = "exit"
    cmd = REGISTRY.get(name)
    if cmd is None:
        hint = difflib.get_close_matches(name, REGISTRY, n=1)
        suffix = f" Meintest du /{hint[0]}?" if hint else " /help zeigt alle Befehle."
        ctx.ui.notice(f"Unbekannter Befehl: /{name}.{suffix}")
        return False
    return await cmd.handler(ctx, args.strip())
