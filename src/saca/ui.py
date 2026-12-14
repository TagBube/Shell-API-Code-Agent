"""Terminal presentation (rich). Calm, few colours, one accent."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console
from rich.markup import escape
from rich.text import Text
from rich.theme import Theme

from .i18n import tr

ACCENT = "#5fb3a1"
THEME = Theme(
    {
        "accent": ACCENT,
        "muted": "grey58",
        "tool": "grey70",
        "warn": "#d9a441",
        "err": "#d96b6b",
    }
)


def short_path(path: Path | str) -> str:
    p = Path(path)
    try:
        return "~/" + p.relative_to(Path.home()).as_posix()
    except ValueError:
        return str(p)


def short_model(model: str) -> str:
    return model.removeprefix("claude-") if model else "?"


class Ui:
    def __init__(self, console: Console | None = None) -> None:
        self.console = console or Console(theme=THEME, highlight=False)

    def banner(
        self, folder: Path, model: str, key_source: str, trusted: bool, demo: bool = False
    ) -> None:
        c = self.console
        c.print()
        c.print(Text.assemble(("  saca", "bold accent"), ("  ·  Shell API Code Agent", "muted")))
        c.print(f"  [muted]{short_path(folder)}  ·  {short_model(model)}  ·  Key: {key_source}[/]")
        if demo:
            c.print(
                tr(
                    "  [warn]Demo mode: script instead of a model, no API calls.[/]",
                    "  [warn]Demo-Modus: Skript statt Modell, keine API-Aufrufe.[/]",
                )
            )
            c.print(
                tr(
                    '  [muted]Try: any sentence · "question" · "outside" · "push"[/]',
                    '  [muted]Probiere: irgendeinen Satz · "frage" · "außerhalb" · "push"[/]',
                )
            )
        if not trusted:
            c.print(
                tr(
                    "  [warn]Folder not trusted: project settings and CLAUDE.md are off.[/]",
                    "  [warn]Ordner nicht vertraut: Projekteinstellungen und CLAUDE.md "
                    "sind aus.[/]",
                )
            )
        c.print(
            tr(
                "  [muted]/help for commands · Ctrl+C cancels the answer · /exit quits[/]",
                "  [muted]/help für Befehle · Ctrl+C bricht die Antwort ab · /exit beendet[/]",
            )
        )
        c.print()

    def stream(self, text: str) -> None:
        self.console.out(text, end="", highlight=False)

    def end_stream(self) -> None:
        self.console.print()

    def tool_line(self, name: str, summary: str) -> None:
        line = Text("\n  ● ", style="accent")
        line.append(name, style="tool")
        if summary:
            line.append(f"  {summary}", style="muted")
        self.console.print(line)

    def notice(self, text: str) -> None:
        self.console.print(f"  [muted]{escape(text)}[/]")

    def error(self, text: str) -> None:
        self.console.print(f"  [err]{escape(text)}[/]")

    def footer(self, model: str, folder: Path, cost_usd: float) -> None:
        self.console.print(
            f"\n  [muted]{short_model(model)}  ·  {short_path(folder)}  ·  ${cost_usd:.4f}[/]\n"
        )

    def permission_request(self, request) -> None:
        c = self.console
        c.print()
        if request.outside_path:
            c.print(
                "  [warn]▲ "
                + tr(
                    f"{request.tool} outside the project folder",
                    f"{request.tool} außerhalb des Projektordners",
                )
                + "[/]"
            )
            c.print(f"  [muted]{request.outside_path}[/]")
        else:
            c.print(f"  [accent]?[/] {request.tool}  [muted]{request.summary}[/]")
        for line in request.detail.splitlines():
            style = (
                "err" if line.startswith("- ") else "accent" if line.startswith("+ ") else "tool"
            )
            c.print(f"    [{style}]{line}[/]", markup=True, highlight=False)

    def question(self, header: str, text: str, options: list[dict], multi: bool) -> None:
        c = self.console
        c.print()
        if header:
            c.print(f"  [muted]{header}[/]")
        c.print(f"  {text}")
        for index, option in enumerate(options, 1):
            c.print(
                f"  [accent]{index}[/] {option.get('label', '')}  "
                f"[muted]{option.get('description', '')}[/]"
            )
        hint = (
            tr(
                "Numbers separated by commas, or your own text",
                "Nummern mit Komma, oder eigener Text",
            )
            if multi
            else tr("Number or your own text", "Nummer oder eigener Text")
        )
        c.print(f"  [muted]{hint}[/]")

    def table(self, rows: list[tuple[str, str]]) -> None:
        width = max((len(a) for a, _ in rows), default=0)
        self.console.print()
        for key, value in rows:
            self.console.print(
                f"  [accent]{escape(key.ljust(width))}[/]  [tool]{escape(value)}[/]",
                highlight=False,
            )
        self.console.print()


def bar(fraction: float, width: int = 10) -> str:
    """Thin progress bar: filled part ━, rest ─ (at least one segment once something is spent)."""
    fraction = min(max(fraction, 0.0), 1.0)
    filled = round(fraction * width)
    if fraction > 0:
        filled = max(filled, 1)
    return "━" * filled + "─" * (width - filled)


def toolbar_parts(
    model: str,
    folder: Path,
    spent: str,
    limit: str,
    fraction: float,
    state: str,
    flags: tuple[str, ...] = (),
):
    """Segments for the persistent bottom line: (style class, text)."""
    prefix = [("class:tb.ok", f"  {' · '.join(flags)}")] if flags else []
    return prefix + [
        ("class:tb", f"  {short_model(model)}  ·  {short_path(folder)}  ·  "),
        (f"class:tb.{state}", bar(fraction)),
        ("class:tb", f"  {int(fraction * 100)} %  ·  {spent} / {limit}"),
    ]
