"""Built-in slash commands."""

from __future__ import annotations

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
    login = s.api_key_source or "noch nicht geprüft (wird bei der ersten Anfrage verifiziert)"
    ctx.ui.table(
        [
            ("Ordner", short_path(ctx.folder)),
            (
                "Vertraut",
                "ja (CLAUDE.md und Projekteinstellungen geladen)" if ctx.trusted else "nein",
            ),
            ("Modell", s.model),
            ("Anmeldung", f"API-Key ({login}), Quelle: {ctx.key_source}"),
            ("Sandbox", "an, strikt (failIfUnavailable)" if not ctx.demo else "Demo: aus"),
            ("Budget", f"{format_usd(costs.spent)} von {format_usd(costs.limit_usd)}"),
            ("Sitzung", s.session_id or "—"),
        ]
    )
    return False


@command("exit", "Beenden")
async def exit_(ctx: CommandContext, args: str) -> bool:
    return True
