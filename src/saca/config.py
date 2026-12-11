"""Settings: defaults, project shortcuts and the trust list (stored under ~/.config/saca)."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from pathlib import Path

DEFAULT_MODEL = "claude-sonnet-5-5"
MODELS = ("claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5")
DEFAULT_BUDGET_USD = 2.0
BUDGET_WARN_FRACTION = 0.8

RESERVED_NAMES = frozenset({"add", "list", "remove", "open", "help", "version", "demo"})
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


class ConfigError(Exception):
    pass


def config_dir(environ: Mapping[str, str] | None = None) -> Path:
    env = os.environ if environ is None else environ
    if env.get("SACA_CONFIG_DIR"):
        return Path(env["SACA_CONFIG_DIR"])
    base = Path(env["XDG_CONFIG_HOME"]) if env.get("XDG_CONFIG_HOME") else Path.home() / ".config"
    return base / "saca"


def start_model(environ: Mapping[str, str] | None = None) -> str:
    """Default model, optionally overridden by SACA_MODEL (short names like "opus" work)."""
    env = os.environ if environ is None else environ
    wanted = (env.get("SACA_MODEL") or "").strip().lower()
    if wanted in MODELS:
        return wanted
    matches = [m for m in MODELS if wanted and wanted in m]
    return matches[0] if len(matches) == 1 else DEFAULT_MODEL


def start_budget(environ: Mapping[str, str] | None = None) -> float:
    """Session budget in USD, optionally overridden by SACA_BUDGET_USD (invalid values ignored)."""
    env = os.environ if environ is None else environ
    try:
        value = float((env.get("SACA_BUDGET_USD") or "").replace(",", "."))
    except ValueError:
        return DEFAULT_BUDGET_USD
    return value if value > 0 else DEFAULT_BUDGET_USD


def _read(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _norm(path: str | Path) -> str:
    return str(Path(path).expanduser().resolve())


class Store:
    """Projects (name -> folder) and trusted folders."""

    def __init__(self, directory: Path | None = None) -> None:
        self.dir = directory or config_dir()

    @property
    def _projects_file(self) -> Path:
        return self.dir / "projects.json"

    @property
    def _trust_file(self) -> Path:
        return self.dir / "trust.json"

    # projects
    def projects(self) -> dict[str, str]:
        data = _read(self._projects_file, {})
        return data if isinstance(data, dict) else {}

    def add_project(self, name: str, path: str | Path) -> str:
        if not _NAME_RE.match(name) or name.lower() in RESERVED_NAMES:
            raise ConfigError(f"Ungültiger oder reservierter Projektname: {name!r}")
        folder = Path(path).expanduser().resolve()
        if not folder.is_dir():
            raise ConfigError(f"Ordner existiert nicht: {folder}")
        data = self.projects()
        data[name] = str(folder)
        _write(self._projects_file, data)
        return str(folder)

    def remove_project(self, name: str) -> None:
        data = self.projects()
        if name not in data:
            raise ConfigError(f"Unbekanntes Projekt: {name}")
        del data[name]
        _write(self._projects_file, data)

    def project_path(self, name: str) -> Path | None:
        found = self.projects().get(name)
        return Path(found) if found else None

    # trust
    def trusted(self) -> list[str]:
        data = _read(self._trust_file, [])
        return data if isinstance(data, list) else []

    def is_trusted(self, folder: str | Path) -> bool:
        return _norm(folder) in self.trusted()

    def trust(self, folder: str | Path) -> None:
        entries = self.trusted()
        norm = _norm(folder)
        if norm not in entries:
            entries.append(norm)
            _write(self._trust_file, entries)
