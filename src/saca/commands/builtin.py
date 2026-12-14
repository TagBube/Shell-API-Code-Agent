"""Built-in slash commands."""

from __future__ import annotations

import time

from ..config import MODELS
from ..costs import format_usd
from ..i18n import tr
from ..ui import short_model, short_path
from .registry import REGISTRY, CommandContext, command


@command("help", "Show commands", "Befehle anzeigen")
async def help_(ctx: CommandContext, args: str) -> bool:
    ctx.ui.table(
        [(f"/{c.name}" + (f" {c.usage}" if c.usage else ""), c.summary) for c in REGISTRY.values()]
    )
    ctx.ui.notice(
        tr("Ctrl+C cancels the running answer.", "Ctrl+C bricht die laufende Antwort ab.")
    )
    return False


def resolve_model(arg: str) -> str | None:
    arg = arg.strip().lower()
    if arg in MODELS:
        return arg
    matches = [m for m in MODELS if arg and arg in m]
    return matches[0] if len(matches) == 1 else None


@command(
    "model", "Show or switch the model", "Modell anzeigen oder wechseln", "[sonnet|opus|haiku]"
)
async def model(ctx: CommandContext, args: str) -> bool:
    if not args:
        ctx.ui.notice(tr(f"Current: {ctx.session.model}", f"Aktuell: {ctx.session.model}"))
        ctx.ui.notice(tr("Available: ", "Wählbar: ") + ", ".join(short_model(m) for m in MODELS))
        return False
    chosen = resolve_model(args)
    if chosen is None:
        ctx.ui.error(
            tr(f"Unknown model: {args}. Available: ", f"Unbekanntes Modell: {args}. Wählbar: ")
            + ", ".join(MODELS)
        )
        return False
    await ctx.session.set_model(chosen)
    ctx.ui.notice(tr(f"Model: {chosen}", f"Modell: {chosen}"))
    return False


@command("clear", "Start a new conversation", "Neue Unterhaltung beginnen")
async def clear(ctx: CommandContext, args: str) -> bool:
    await ctx.session.reset()
    if ctx.permissions is not None:
        ctx.permissions.clear_session()  # session-wide approvals do not survive /clear
    ctx.ui.notice(
        tr(
            "New conversation. The budget keeps running.",
            "Neue Unterhaltung. Das Budget läuft weiter.",
        )
    )
    return False


@command("cost", "Spend and estimate", "Verbrauch und Schätzung")
async def cost(ctx: CommandContext, args: str) -> bool:
    costs = ctx.session.costs
    rows = [
        (
            short_model(r.model),
            tr(
                f"{r.input_tokens:,} in · {r.output_tokens:,} out · "
                f"{r.cache_read_tokens:,} cache read · {format_usd(r.cost_usd)}",
                f"{r.input_tokens:,} ein · {r.output_tokens:,} aus · "
                f"{r.cache_read_tokens:,} Cache gelesen · {format_usd(r.cost_usd)}",
            ),
        )
        for r in costs.models()
    ]
    ctx.ui.table(rows or [("—", tr("No request sent yet.", "Noch keine Anfrage gesendet."))])
    pct = int(costs.fraction * 100)
    ctx.ui.notice(
        tr(
            f"Total {format_usd(costs.spent)} of {format_usd(costs.limit_usd)} ({pct} %)",
            f"Gesamt {format_usd(costs.spent)} von {format_usd(costs.limit_usd)} ({pct} %)",
        )
    )
    ctx.ui.notice(
        tr(
            "Client-side estimate. The binding limit is the spend limit in the Console.",
            "Schätzung des Clients. Die verbindliche Grenze ist das Ausgabenlimit in der Console.",
        )
    )
    return False


@command("budget", "Show or set the budget", "Budget anzeigen oder setzen", "[usd]")
async def budget(ctx: CommandContext, args: str) -> bool:
    costs = ctx.session.costs
    if args:
        try:
            value = float(args.replace(",", ".").lstrip("$"))
        except ValueError:
            ctx.ui.error(tr(f"Not a valid number: {args}", f"Keine gültige Zahl: {args}"))
            return False
        try:
            await ctx.session.set_budget(value)
        except ValueError as exc:  # e.g. not greater than 0
            ctx.ui.error(str(exc))
            return False
    ctx.ui.notice(
        tr(
            f"Budget {format_usd(costs.limit_usd)} · spent {format_usd(costs.spent)} · "
            f"left {format_usd(costs.remaining)}",
            f"Budget {format_usd(costs.limit_usd)} · verbraucht {format_usd(costs.spent)} · "
            f"übrig {format_usd(costs.remaining)}",
        )
    )
    return False


@command("status", "Folder, model, login, budget", "Ordner, Modell, Anmeldung, Budget")
async def status(ctx: CommandContext, args: str) -> bool:
    s, costs = ctx.session, ctx.session.costs
    verified = s.api_key_source == "ANTHROPIC_API_KEY"
    login = tr(f"API key, source: {ctx.key_source}", f"API-Key, Quelle: {ctx.key_source}") + (
        ""
        if verified
        else tr(" (checked on the first request)", " (wird bei der ersten Anfrage geprüft)")
    )
    ctx.ui.table(
        [
            (tr("Folder", "Ordner"), short_path(ctx.folder)),
            (
                tr("Trusted", "Vertraut"),
                tr(
                    "yes (CLAUDE.md and project settings loaded)",
                    "ja (CLAUDE.md und Projekteinstellungen geladen)",
                )
                if ctx.trusted
                else tr("no", "nein"),
            ),
            (tr("Model", "Modell"), s.model),
            (tr("Login", "Anmeldung"), login),
            (
                "Sandbox",
                tr("on, strict (failIfUnavailable)", "an, strikt (failIfUnavailable)")
                if not ctx.demo
                else tr("Demo: off", "Demo: aus"),
            ),
            (tr("Approvals", "Freigaben"), _mode_text(ctx)),
            ("GitHub", _github_text(ctx)),
            (
                "Budget",
                tr(
                    f"{format_usd(costs.spent)} of {format_usd(costs.limit_usd)}",
                    f"{format_usd(costs.spent)} von {format_usd(costs.limit_usd)}",
                ),
            ),
            (tr("Session", "Sitzung"), s.session_id or "—"),
        ]
    )
    return False


def _mode_text(ctx: CommandContext) -> str:
    if ctx.permissions is not None and ctx.permissions.autonomous:
        return tr(
            "Autonomous (no questions inside the project folder, sandbox on)",
            "Autonom (keine Rückfragen im Projektordner, Sandbox aktiv)",
        )
    return tr("Ask", "Nachfragen")


def _github_text(ctx: CommandContext) -> str:
    if ctx.permissions is not None and ctx.permissions.github:
        return tr(
            "on (push to feature branches, no force, not to main)",
            "an (Push auf Feature-Branches, kein Force, nicht auf main)",
        )
    return tr("off (git push blocked)", "aus (git push gesperrt)")


_ON = frozenset({"an", "ein", "on", "1", "ja", "yes"})
_OFF = frozenset({"aus", "off", "0", "nein", "no"})


@command(
    "autonomous",
    "Work without questions (sandbox stays on)",
    "Ohne Rückfragen arbeiten (Sandbox bleibt aktiv)",
    "[on|off]",
)
async def autonomous(ctx: CommandContext, args: str) -> bool:
    if ctx.permissions is None:
        ctx.ui.error(
            tr("/autonomous is not available here.", "/autonomous ist hier nicht verfügbar.")
        )
        return False
    wanted = args.strip().lower()
    if not wanted:
        ctx.ui.notice(
            tr(
                f"Approvals: {_mode_text(ctx)}. Switch with /autonomous on|off.",
                f"Freigaben: {_mode_text(ctx)}. Umschalten mit /autonomous on|off.",
            )
        )
        return False
    if wanted not in _ON | _OFF:
        ctx.ui.error(
            tr(
                "Please use /autonomous on or /autonomous off.",
                "Bitte /autonomous on oder /autonomous off.",
            )
        )
        return False
    enabled = wanted in _ON
    ctx.permissions.autonomous = enabled
    await ctx.session.set_autonomous(enabled)
    if enabled:
        ctx.ui.notice(
            tr(
                "Autonomous: shell commands and file changes inside the project folder run "
                "without asking. Paths outside and web requests still ask.",
                "Autonom: Shell-Befehle und Dateiänderungen im Projektordner laufen ohne "
                "Rückfrage. Pfade außerhalb und Webabrufe fragen weiter.",
            )
        )
    else:
        ctx.ui.notice(
            tr(
                "Ask: shell commands and file changes are confirmed again.",
                "Nachfragen: Shell-Befehle und Dateiänderungen werden wieder bestätigt.",
            )
        )
    return False


@command("compact", "Condense the context", "Kontext verdichten", "[hints]")
async def compact(ctx: CommandContext, args: str) -> bool:
    if ctx.run_prompt is None:
        ctx.ui.error(tr("/compact is not available here.", "/compact ist hier nicht verfügbar."))
        return False
    await ctx.run_prompt(f"/compact {args}".strip())
    return False


def _age(last_modified_ms: int) -> str:
    seconds = max(time.time() - last_modified_ms / 1000, 0)
    for limit, unit_en, unit_de, div in (
        (3600, "min", "Min.", 60),
        (86400, "h", "Std.", 3600),
    ):
        if seconds < limit:
            n = max(int(seconds // div), 1)
            return tr(f"{n} {unit_en} ago", f"vor {n} {unit_de}")
    days = int(seconds // 86400)
    return tr(f"{days} d ago", f"vor {days} Tg.")


@command("resume", "Continue an earlier session", "Frühere Sitzung fortsetzen", "[number]")
async def resume(ctx: CommandContext, args: str) -> bool:
    try:
        sessions = ctx.list_sessions(ctx.folder)
    except Exception as exc:  # unreadable session store etc.
        ctx.ui.error(
            tr(
                f"Sessions not readable: {type(exc).__name__}",
                f"Sitzungen nicht lesbar: {type(exc).__name__}",
            )
        )
        return False
    if not sessions:
        ctx.ui.notice(
            tr("No earlier sessions in this folder.", "Keine früheren Sitzungen in diesem Ordner.")
        )
        return False
    if not args:
        untitled = tr("(untitled)", "(ohne Titel)")
        ctx.ui.table(
            [
                (str(i), f"{_age(s.last_modified_ms)}  {s.summary[:70] or untitled}")
                for i, s in enumerate(sessions, 1)
            ]
        )
        ctx.ui.notice(
            tr(
                "Continue with /resume <number>. All sessions of this folder are listed.",
                "Fortsetzen mit /resume <Nummer>. Es erscheinen alle Sitzungen dieses Ordners.",
            )
        )
        return False
    if not args.isdigit() or not 1 <= int(args) <= len(sessions):
        ctx.ui.error(
            tr(
                f"No session with number {args}. /resume shows the list.",
                f"Keine Sitzung mit Nummer {args}. /resume zeigt die Liste.",
            )
        )
        return False
    chosen = sessions[int(args) - 1]
    await ctx.session.resume(chosen.session_id)
    name = chosen.summary[:60] or chosen.session_id
    ctx.ui.notice(tr(f"Session continued: {name}", f"Sitzung fortgesetzt: {name}"))
    return False


@command("exit", "Quit", "Beenden")
async def exit_(ctx: CommandContext, args: str) -> bool:
    return True
