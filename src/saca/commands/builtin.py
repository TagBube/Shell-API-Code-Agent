"""Built-in slash commands."""

from __future__ import annotations

import time

from ..config import MODELS
from ..costs import format_usd
from ..ui import short_model, short_path
from .registry import REGISTRY, CommandContext, command


@command("help", "Befehle anzeigen")
async def help_(ctx: CommandContext, args: str) -> bool:
    ctx.ui.table(
        [(f"/{c.name}" + (f" {c.usage}" if c.usage else ""), c.summary) for c in REGISTRY.values()]
    )
    ctx.ui.notice("Ctrl+C bricht die laufende Antwort ab.")
    return False


def resolve_model(arg: str) -> str | None:
    arg = arg.strip().lower()
    if arg in MODELS:
        return arg
    matches = [m for m in MODELS if arg and arg in m]
    return matches[0] if len(matches) == 1 else None


@command("model", "Modell anzeigen oder wechseln", "[sonnet|opus|haiku]")
async def model(ctx: CommandContext, args: str) -> bool:
    if not args:
        ctx.ui.notice(f"Aktuell: {ctx.session.model}")
        ctx.ui.notice("Wählbar: " + ", ".join(short_model(m) for m in MODELS))
        return False
    chosen = resolve_model(args)
    if chosen is None:
        ctx.ui.error(f"Unbekanntes Modell: {args}. Wählbar: " + ", ".join(MODELS))
        return False
    await ctx.session.set_model(chosen)
    ctx.ui.notice(f"Modell: {chosen}")
    return False


@command("clear", "Neue Unterhaltung beginnen")
async def clear(ctx: CommandContext, args: str) -> bool:
    await ctx.session.reset()
    if ctx.permissions is not None:
        ctx.permissions.clear_session()  # session-wide approvals do not survive /clear
    ctx.ui.notice("Neue Unterhaltung. Das Budget läuft weiter.")
    return False


@command("cost", "Verbrauch und Schätzung")
async def cost(ctx: CommandContext, args: str) -> bool:
    costs = ctx.session.costs
    rows = [
        (
            short_model(r.model),
            f"{r.input_tokens:,} ein · {r.output_tokens:,} aus · "
            f"{r.cache_read_tokens:,} Cache gelesen · {format_usd(r.cost_usd)}",
        )
        for r in costs.models()
    ]
    ctx.ui.table(rows or [("—", "Noch keine Anfrage gesendet.")])
    ctx.ui.notice(
        f"Gesamt {format_usd(costs.spent)} von {format_usd(costs.limit_usd)} "
        f"({int(costs.fraction * 100)} %)"
    )
    ctx.ui.notice(
        "Schätzung des Clients. Die verbindliche Grenze ist das Ausgabenlimit in der Console."
    )
    return False


@command("budget", "Budget anzeigen oder setzen", "[usd]")
async def budget(ctx: CommandContext, args: str) -> bool:
    costs = ctx.session.costs
    if args:
        try:
            value = float(args.replace(",", ".").lstrip("$"))
            await ctx.session.set_budget(value)
        except ValueError as exc:
            ctx.ui.error(str(exc) if "Budget" in str(exc) else f"Keine gültige Zahl: {args}")
            return False
    ctx.ui.notice(
        f"Budget {format_usd(costs.limit_usd)} · verbraucht {format_usd(costs.spent)} · "
        f"übrig {format_usd(costs.remaining)}"
    )
    return False


@command("status", "Ordner, Modell, Anmeldung, Budget")
async def status(ctx: CommandContext, args: str) -> bool:
    s, costs = ctx.session, ctx.session.costs
    verified = s.api_key_source == "ANTHROPIC_API_KEY"
    login = f"API-Key, Quelle: {ctx.key_source}" + (
        "" if verified else " (wird bei der ersten Anfrage geprüft)"
    )
    ctx.ui.table(
        [
            ("Ordner", short_path(ctx.folder)),
            (
                "Vertraut",
                "ja (CLAUDE.md und Projekteinstellungen geladen)" if ctx.trusted else "nein",
            ),
            ("Modell", s.model),
            ("Anmeldung", login),
            ("Sandbox", "an, strikt (failIfUnavailable)" if not ctx.demo else "Demo: aus"),
            ("Freigaben", _mode_text(ctx)),
            ("GitHub", _github_text(ctx)),
            ("Budget", f"{format_usd(costs.spent)} von {format_usd(costs.limit_usd)}"),
            ("Sitzung", s.session_id or "—"),
        ]
    )
    return False


def _mode_text(ctx: CommandContext) -> str:
    if ctx.permissions is not None and ctx.permissions.autonomous:
        return "Autonom (keine Rückfragen im Projektordner, Sandbox aktiv)"
    return "Nachfragen"


def _github_text(ctx: CommandContext) -> str:
    if ctx.permissions is not None and ctx.permissions.github:
        return "an (Push auf Feature-Branches, kein Force, nicht auf main)"
    return "aus (git push gesperrt)"


_ON = frozenset({"an", "ein", "on", "1", "ja"})
_OFF = frozenset({"aus", "off", "0", "nein"})


@command("autonom", "Ohne Rückfragen arbeiten (Sandbox bleibt aktiv)", "[an|aus]")
async def autonom(ctx: CommandContext, args: str) -> bool:
    if ctx.permissions is None:
        ctx.ui.error("/autonom ist hier nicht verfügbar.")
        return False
    wanted = args.strip().lower()
    if not wanted:
        ctx.ui.notice(f"Freigaben: {_mode_text(ctx)}. Umschalten mit /autonom an|aus.")
        return False
    if wanted not in _ON | _OFF:
        ctx.ui.error("Bitte /autonom an oder /autonom aus.")
        return False
    enabled = wanted in _ON
    ctx.permissions.autonomous = enabled
    await ctx.session.set_autonomous(enabled)
    if enabled:
        ctx.ui.notice(
            "Autonom: Shell-Befehle und Dateiänderungen im Projektordner laufen ohne Rückfrage. "
            "Pfade außerhalb und Webabrufe fragen weiter."
        )
    else:
        ctx.ui.notice("Nachfragen: Shell-Befehle und Dateiänderungen werden wieder bestätigt.")
    return False


@command("compact", "Kontext verdichten", "[Hinweise]")
async def compact(ctx: CommandContext, args: str) -> bool:
    if ctx.run_prompt is None:
        ctx.ui.error("/compact ist hier nicht verfügbar.")
        return False
    await ctx.run_prompt(f"/compact {args}".strip())
    return False


def _age(last_modified_ms: int) -> str:
    seconds = max(time.time() - last_modified_ms / 1000, 0)
    for limit, unit, div in ((3600, "Min.", 60), (86400, "Std.", 3600)):
        if seconds < limit:
            return f"vor {max(int(seconds // div), 1)} {unit}"
    return f"vor {int(seconds // 86400)} Tg."


@command("resume", "Frühere Sitzung fortsetzen", "[Nummer]")
async def resume(ctx: CommandContext, args: str) -> bool:
    try:
        sessions = ctx.list_sessions(ctx.folder)
    except Exception as exc:  # unreadable session store etc.
        ctx.ui.error(f"Sitzungen nicht lesbar: {type(exc).__name__}")
        return False
    if not sessions:
        ctx.ui.notice("Keine früheren Sitzungen in diesem Ordner.")
        return False
    if not args:
        ctx.ui.table(
            [
                (str(i), f"{_age(s.last_modified_ms)}  {s.summary[:70] or '(ohne Titel)'}")
                for i, s in enumerate(sessions, 1)
            ]
        )
        ctx.ui.notice(
            "Fortsetzen mit /resume <Nummer>. Es erscheinen alle Sitzungen dieses Ordners."
        )
        return False
    if not args.isdigit() or not 1 <= int(args) <= len(sessions):
        ctx.ui.error(f"Keine Sitzung mit Nummer {args}. /resume zeigt die Liste.")
        return False
    chosen = sessions[int(args) - 1]
    await ctx.session.resume(chosen.session_id)
    ctx.ui.notice(f"Sitzung fortgesetzt: {chosen.summary[:60] or chosen.session_id}")
    return False


@command("exit", "Beenden")
async def exit_(ctx: CommandContext, args: str) -> bool:
    return True
