"""Terminal presentation (rich). Calm, few colours, one accent. See docs/entscheidungen.md."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console
from rich.text import Text
from rich.theme import Theme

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

    def banner(self, folder: Path, model: str, key_source: str, trusted: bool) -> None:
        c = self.console
        c.print()
        c.print(Text.assemble(("  saca", "bold accent"), ("  ·  Powered by Claude", "muted")))
        c.print(f"  [muted]{short_path(folder)}  ·  {short_model(model)}  ·  Key: {key_source}[/]")
        if not trusted:
            c.print(
                "  [warn]Ordner nicht vertraut: Projekteinstellungen und CLAUDE.md sind aus.[/]"
            )
        c.print("  [muted]/help für Befehle · Ctrl+C bricht die Antwort ab · /exit beendet[/]")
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
        self.console.print(f"  [muted]{text}[/]")

    def error(self, text: str) -> None:
        self.console.print(f"  [err]{text}[/]")

    def footer(self, model: str, folder: Path, cost_usd: float) -> None:
        self.console.print(
            f"\n  [muted]{short_model(model)}  ·  {short_path(folder)}  ·  ${cost_usd:.4f}[/]\n"
        )
