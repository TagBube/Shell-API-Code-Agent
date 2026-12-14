"""Settings: defaults, project shortcuts and the trust list (stored under ~/.config/saca)."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from pathlib import Path

from .i18n import tr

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


_TRUE = frozenset({"1", "true", "yes", "ja", "on", "an"})

# Package sources the sandbox may reach (Projektauftrag 3.3a). GitHub only with the switch (3.3b).
DEFAULT_ALLOWED_DOMAINS = ("pypi.org", "files.pythonhosted.org", "registry.npmjs.org")
GITHUB_DOMAINS = (
    "github.com",
    "api.github.com",
    "codeload.github.com",
    "objects.githubusercontent.com",
)
_DOMAIN_RE = re.compile(r"^(\*\.)?[A-Za-z0-9.-]+(:\d+)?$")


def _flag(env: Mapping[str, str], name: str) -> bool:
    return (env.get(name) or "").strip().lower() in _TRUE


def start_autonomous(environ: Mapping[str, str] | None = None) -> bool:
    """Autonomous mode (3.3a) at start, from SACA_AUTONOMOUS (1/true/ja/an)."""
    return _flag(os.environ if environ is None else environ, "SACA_AUTONOMOUS")


def github_token(environ: Mapping[str, str] | None = None) -> str | None:
    """GitHub token for the agent (3.3b): only if SACA_GITHUB is on and GH_TOKEN is set."""
    env = os.environ if environ is None else environ
    if not _flag(env, "SACA_GITHUB"):
        return None
    token = (env.get("GH_TOKEN") or env.get("GITHUB_TOKEN") or "").strip()
    return token or None


def git_identity(environ: Mapping[str, str] | None = None) -> tuple[str, str] | None:
    """Commit identity from the launcher (SACA_GIT_NAME/SACA_GIT_EMAIL), if both are set."""
    env = os.environ if environ is None else environ
    name = (env.get("SACA_GIT_NAME") or "").strip()
    email = (env.get("SACA_GIT_EMAIL") or "").strip()
    return (name, email) if name and email else None


def has_git_identity(run=None) -> bool:
    """True if git already has a user.email (global or system config)."""
    import subprocess

    try:
        out = (run or subprocess.run)(
            ["git", "config", "--get", "user.email"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return out.returncode == 0 and bool(out.stdout.strip())


def allowed_domains(environ: Mapping[str, str] | None = None, *, github: bool = False) -> list[str]:
    """Defaults plus SACA_ALLOWED_DOMAINS (comma separated, invalid entries ignored)."""
    env = os.environ if environ is None else environ
    domains = list(DEFAULT_ALLOWED_DOMAINS)
    if github:
        domains += GITHUB_DOMAINS
    for raw in (env.get("SACA_ALLOWED_DOMAINS") or "").split(","):
        entry = raw.strip().lower()
        if entry and _DOMAIN_RE.match(entry) and entry not in domains:
            domains.append(entry)
    return domains


def pip_cache_dir(environ: Mapping[str, str] | None = None) -> Path:
    """Writable pip cache for sandboxed commands (~/.cache/saca/pip)."""
    env = os.environ if environ is None else environ
    base = Path(env["XDG_CACHE_HOME"]) if env.get("XDG_CACHE_HOME") else Path.home() / ".cache"
    return base / "saca" / "pip"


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
            raise ConfigError(
                tr(
                    f"Invalid or reserved project name: {name!r}",
                    f"Ungültiger oder reservierter Projektname: {name!r}",
                )
            )
        folder = Path(path).expanduser().resolve()
        if not folder.is_dir():
            raise ConfigError(
                tr(f"Folder does not exist: {folder}", f"Ordner existiert nicht: {folder}")
            )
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
