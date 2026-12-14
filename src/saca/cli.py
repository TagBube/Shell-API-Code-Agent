"""Entry point: project shortcuts, startup checks, REPL start."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from . import __version__
from .agent import SdkBackend, Session
from .auth import AuthError, keyring_set, resolve_credentials
from .commands import CommandContext
from .config import (
    ConfigError,
    Store,
    allowed_domains,
    git_identity,
    github_token,
    has_git_identity,
    pip_cache_dir,
    start_autonomous,
    start_budget,
    start_model,
)
from .costs import CostTracker
from .demo import DEMO_CREDENTIALS, DemoBackend, demo_sessions
from .i18n import tr
from .keyboard import InterruptKeys
from .permissions import PermissionManager, TerminalPrompter, project_files_of_interest
from .repl import run_repl
from .sandbox import missing_sandbox_tools
from .ui import Ui, short_path

USAGE_EN = """\
saca – terminal interface for the Claude Agent SDK (unofficial).

  saca                      start in the current folder
  saca <name|path>          open a project (shortcut) or folder
  saca add <name> [path]    register a project (default: current folder)
  saca list                 show registered projects
  saca demo                 try the interface without an API key (script, no network)
  saca remove <name>        remove a project
  saca version              show the version

Language: SACA_LANG=de switches the interface to German.
"""

USAGE_DE = """\
saca – Terminal-Oberfläche für das Claude Agent SDK (inoffiziell).

  saca                      im aktuellen Ordner starten
  saca <name|pfad>          Projekt (Shortcut) oder Ordner öffnen
  saca add <name> [pfad]    Projekt registrieren (Standard: aktueller Ordner)
  saca list                 registrierte Projekte anzeigen
  saca demo                 Oberfläche ohne API-Key ausprobieren (Skript, kein Netz)
  saca remove <name>        Projekt entfernen
  saca version              Version anzeigen

Sprache: SACA_LANG=en schaltet die Oberfläche auf Englisch.
"""


def usage() -> str:
    return tr(USAGE_EN, USAGE_DE)


def _resolve_target(arg: str | None, store: Store) -> Path:
    if arg is None:
        return Path.cwd()
    known = store.project_path(arg)
    if known is not None:
        return known
    candidate = Path(arg).expanduser()
    if candidate.is_dir():
        return candidate.resolve()
    raise ConfigError(
        tr(f"Neither a project nor a folder: {arg}", f"Weder Projekt noch Ordner: {arg}")
    )


def _pick_project(store: Store) -> Path | None:
    """No argument and not inside a project: offer the registered projects."""
    projects = store.projects()
    if not projects or not sys.stdin.isatty():
        return None
    names = sorted(projects)
    print(tr("Projects (Enter = current folder):", "Projekte (Enter = aktueller Ordner):"))
    for index, name in enumerate(names, 1):
        print(f"  {index}. {name}  {short_path(projects[name])}")
    choice = input(tr("Number: ", "Nummer: ")).strip()
    if choice.isdigit() and 1 <= int(choice) <= len(names):
        return Path(projects[names[int(choice) - 1]])
    return None


def _ask_trust(folder: Path) -> bool:
    if not sys.stdin.isatty():
        return False  # no terminal: cannot ask, so do not trust
    print(tr(f"\nTrust the folder {folder}?", f"\nDem Ordner {folder} vertrauen?"))
    found = project_files_of_interest(folder)
    if found:
        print(tr("This would be loaded: ", "Folgendes würde geladen: ") + ", ".join(found))
    print(
        tr(
            "Project settings can contain hooks and approvals. Only trust folders you know.",
            "Projekteinstellungen können Hooks und Freigaben enthalten. "
            "Nur Ordnern vertrauen, die du kennst.",
        )
    )
    return input(tr("Trust [y/N]: ", "Vertrauen [j/N]: ")).strip().lower() in (
        "j",
        "ja",
        "y",
        "yes",
    )


def _run(target: str | None, store: Store) -> int:
    ui = Ui()
    try:
        folder = _resolve_target(target, store)
        if target is None and not (folder / "CLAUDE.md").exists():
            folder = _pick_project(store) or folder
        credentials = resolve_credentials(os.environ)
    except (ConfigError, AuthError) as exc:
        ui.error(str(exc))
        return 1

    if credentials.source == "prompt" and input(
        tr("Save the key in the keyring? [y/N]: ", "Key im Schlüsselbund speichern? [j/N]: ")
    ).strip().lower() in ("j", "ja", "y", "yes"):
        ui.notice(
            tr("Saved.", "Gespeichert.")
            if keyring_set(credentials.key)
            else tr("Keyring not available.", "Schlüsselbund nicht verfügbar.")
        )

    trusted = store.is_trusted(folder)
    if not trusted and _ask_trust(folder):
        store.trust(folder)
        trusted = True

    missing = missing_sandbox_tools()
    if missing:
        ui.error(
            tr("Sandbox not available, missing: ", "Sandbox nicht verfügbar, es fehlt: ")
            + ", ".join(missing)
        )
        ui.notice(
            tr(
                "Installation (Ubuntu/Debian): sudo apt-get install bubblewrap socat",
                "Installation (Ubuntu/Debian): sudo apt-get install bubblewrap socat",
            )
        )
        return 1

    token = github_token()
    autonomous = start_autonomous()
    keys = InterruptKeys()
    prompter = TerminalPrompter(ui)
    prompter.keys = keys
    permissions = PermissionManager(
        folder, prompter, autonomous=autonomous, github=token is not None
    )
    model = start_model()
    backend = SdkBackend(
        credentials,
        folder,
        model,
        load_project_settings=trusted,
        permissions=permissions,
        autonomous=autonomous,
        github_token=token,
        allowed_domains=allowed_domains(github=token is not None),
        pip_cache=pip_cache_dir(),
        # GitHub access without an own git identity: commit as the GitHub account (noreply).
        git_identity=git_identity() if token is not None and not has_git_identity() else None,
    )
    session = Session(backend, credentials, model, CostTracker(start_budget()))
    ctx = CommandContext(
        session, ui, folder, credentials.source, trusted, permissions=permissions, keys=keys
    )
    ui.banner(folder, model, credentials.source, trusted)
    if autonomous:
        ui.notice(
            tr(
                "Autonomous mode: no questions inside the project folder "
                "(/autonomous off switches it off).",
                "Modus Autonom: keine Rückfragen im Projektordner (/autonomous off schaltet ab).",
            )
        )
    if token is not None:
        ui.notice(
            tr(
                "GitHub access on: push to feature branches allowed, not to main.",
                "GitHub-Zugang an: Push auf Feature-Branches erlaubt, nicht auf main.",
            )
        )
    return asyncio.run(run_repl(ctx))


def _run_demo() -> int:
    """Scripted session: real interface and permission prompts, no API key, no network."""
    ui = Ui()
    folder = Path.cwd()
    keys = InterruptKeys()
    prompter = TerminalPrompter(ui)
    prompter.keys = keys
    permissions = PermissionManager(folder, prompter)
    model = start_model()
    backend = DemoBackend(permissions, model)
    session = Session(backend, DEMO_CREDENTIALS, model, CostTracker(start_budget()))
    ctx = CommandContext(
        session,
        ui,
        folder,
        "demo",
        True,
        permissions=permissions,
        demo=True,
        list_sessions=demo_sessions,
        keys=keys,
    )
    ui.banner(folder, model, "demo", True, demo=True)
    return asyncio.run(run_repl(ctx))


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if sys.platform == "win32":
        print(
            tr(
                "On Windows saca runs only through WSL2. Please start it there.",
                "saca läuft unter Windows nur über WSL2. Bitte dort starten.",
            ),
            file=sys.stderr,
        )
        return 1

    store = Store()
    command = args[0] if args else None
    try:
        if command in ("-h", "--help", "help"):
            print(usage())
            return 0
        if command == "demo":
            return _run_demo()
        if command in ("version", "--version"):
            print(__version__)
            return 0
        if command == "add":
            if len(args) < 2:
                print(usage())
                return 1
            folder = store.add_project(args[1], args[2] if len(args) > 2 else Path.cwd())
            print(tr(f"Project {args[1]} → {folder}", f"Projekt {args[1]} → {folder}"))
            return 0
        if command == "list":
            for name, path in sorted(store.projects().items()):
                print(f"{name}\t{path}")
            return 0
        if command == "remove":
            if len(args) < 2:
                print(usage())
                return 1
            store.remove_project(args[1])
            return 0
    except ConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    return _run(command, store)
