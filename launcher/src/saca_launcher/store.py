"""Launcher settings and project list (JSON in the per-user folder, no secrets)."""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any

from .i18n import LANGUAGES, tr
from .paths import data_dir

MODELS = ("claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5")

DEFAULT_SETTINGS: dict[str, Any] = {
    "distro": None,
    "model": "claude-sonnet-5-5",
    "budget": 2.0,
    "font_size": 14,
    "active_key": None,  # id of the key profile used for new sessions
    "keys": [],  # [{id, name, last4, created}] - the keys themselves live in Credential Manager
    "setup_done": False,
    "reboot_pending": False,
    # Projektauftrag 3.3a/3.3b: both off by default. The GitHub token itself lives in the
    # Credential Manager; only the login name is stored here.
    "autonomous": False,
    "github": False,
    "github_login": None,
    "github_kind": None,  # "cli" (all repositories) or "token" (entered by hand)
    "github_id": None,  # numeric account id, for the noreply commit address
    "allowed_domains": "",  # extra domains for the sandbox, comma separated
    "lang": None,  # "en" or "de"; None until the user picked one at the first start
}

_DOMAIN_RE = re.compile(r"^(\*\.)?[A-Za-z0-9.-]+(:\d+)?$")


def clean_domains(value: str) -> str:
    """Comma separated domain list; raises StoreError on an invalid entry."""
    entries = [e.strip().lower() for e in str(value or "").replace(";", ",").split(",")]
    entries = [e for e in entries if e]
    bad = [e for e in entries if not _DOMAIN_RE.match(e)]
    if bad:
        raise StoreError(tr(f"Invalid domain: {bad[0]}", f"Ungültige Domain: {bad[0]}"))
    return ", ".join(dict.fromkeys(entries))


class StoreError(Exception):
    pass


def normalize_path(path: str | Path) -> str:
    return os.path.normcase(os.path.normpath(str(path)))


def _atomic_write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _read(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


class Store:
    def __init__(self, directory: Path | None = None) -> None:
        self.dir = directory or data_dir()

    # ---- settings
    def settings(self) -> dict[str, Any]:
        data = _read(self.dir / "settings.json", {})
        merged = {**DEFAULT_SETTINGS, **(data if isinstance(data, dict) else {})}
        merged["keys"] = list(merged.get("keys") or [])
        return merged

    def update_settings(self, changes: dict[str, Any]) -> dict[str, Any]:
        allowed = {
            "distro",
            "model",
            "budget",
            "font_size",
            "setup_done",
            "reboot_pending",
            "autonomous",
            "github",
            "github_login",
            "github_kind",
            "github_id",
            "allowed_domains",
            "lang",
        }
        current = self.settings()
        for key, value in changes.items():
            if key not in allowed:
                continue
            if key in ("autonomous", "github"):
                value = bool(value)
            if key == "allowed_domains":
                value = clean_domains(value)
            if key == "lang" and value not in LANGUAGES:
                raise StoreError(tr("Unknown language.", "Unbekannte Sprache."))
            if key == "model" and value not in MODELS:
                raise StoreError(tr("Unknown model.", "Unbekanntes Modell."))
            if key == "budget":
                try:
                    value = float(str(value).replace(",", "."))
                except ValueError as exc:
                    raise StoreError(
                        tr("The budget must be a number.", "Das Budget muss eine Zahl sein.")
                    ) from exc
                if value <= 0:
                    raise StoreError(
                        tr(
                            "The budget must be greater than 0.",
                            "Das Budget muss größer als 0 sein.",
                        )
                    )
            if key == "font_size":
                value = max(10, min(24, int(value)))
            current[key] = value
        _atomic_write(self.dir / "settings.json", current)
        return current

    def save_keys(self, keys: list[dict[str, Any]], active: str | None) -> None:
        current = self.settings()
        current["keys"] = keys
        current["active_key"] = active
        _atomic_write(self.dir / "settings.json", current)

    # ---- projects
    def projects(self) -> list[dict[str, Any]]:
        data = _read(self.dir / "projects.json", [])
        return data if isinstance(data, list) else []

    def _save_projects(self, projects: list[dict[str, Any]]) -> None:
        _atomic_write(self.dir / "projects.json", projects)

    def add_project(self, path: str | Path, name: str | None = None) -> dict[str, Any]:
        folder = Path(path)
        if not folder.is_dir():
            raise StoreError(
                tr(f"Folder does not exist: {folder}", f"Ordner existiert nicht: {folder}")
            )
        projects = self.projects()
        norm = normalize_path(folder)
        for existing in projects:
            if normalize_path(existing["path"]) == norm:
                return existing
        project = {
            "id": uuid.uuid4().hex[:10],
            "name": clean_name(name or folder.name or str(folder)),
            "path": str(folder),
            "last_opened": None,
            "pinned": False,
            "added": int(time.time()),
        }
        projects.append(project)
        self._save_projects(projects)
        return project

    def _modify(self, project_id: str, fn) -> dict[str, Any]:
        projects = self.projects()
        for project in projects:
            if project["id"] == project_id:
                fn(project)
                self._save_projects(projects)
                return project
        raise StoreError(tr("Project not found.", "Projekt nicht gefunden."))

    def rename_project(self, project_id: str, name: str) -> dict[str, Any]:
        cleaned = clean_name(name)
        if not cleaned:
            raise StoreError(tr("The name must not be empty.", "Der Name darf nicht leer sein."))
        return self._modify(project_id, lambda p: p.update(name=cleaned))

    def pin_project(self, project_id: str, pinned: bool) -> dict[str, Any]:
        return self._modify(project_id, lambda p: p.update(pinned=bool(pinned)))

    def touch_project(self, project_id: str) -> dict[str, Any]:
        return self._modify(project_id, lambda p: p.update(last_opened=int(time.time())))

    def remove_project(self, project_id: str) -> None:
        projects = self.projects()
        kept = [p for p in projects if p["id"] != project_id]
        if len(kept) == len(projects):
            raise StoreError(tr("Project not found.", "Projekt nicht gefunden."))
        self._save_projects(kept)

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        return next((p for p in self.projects() if p["id"] == project_id), None)


def clean_name(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip()[:60]
