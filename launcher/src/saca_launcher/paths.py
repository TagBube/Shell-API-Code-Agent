"""Locations of settings, bundled resources and the bundled saca wheel."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path


def data_dir() -> Path:
    """Per-user settings folder (SACA_LAUNCHER_DIR overrides, used by tests)."""
    override = os.environ.get("SACA_LAUNCHER_DIR")
    if override:
        return Path(override)
    base = os.environ.get("APPDATA")
    return (Path(base) if base else Path.home() / "AppData" / "Roaming") / "saca-launcher"


def resource_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).parent


def ui_index() -> Path:
    # PyInstaller keeps the package layout, so the UI sits below saca_launcher/ when frozen.
    base = resource_dir() / "saca_launcher" if getattr(sys, "frozen", False) else resource_dir()
    return base / "ui" / "index.html"


def icon_path() -> Path | None:
    for candidate in (
        resource_dir() / "icon.ico",
        Path(__file__).parents[3] / "assets" / "icon.ico",  # source checkout
    ):
        if candidate.exists():
            return candidate
    return None


def _version_key(path: Path) -> tuple[int, ...]:
    match = re.search(r"saca-(\d+(?:\.\d+)*)-", path.name)
    return tuple(int(p) for p in match.group(1).split(".")) if match else (0,)


def bundled_wheel() -> Path | None:
    """The saca wheel that ships with the launcher (newest one wins)."""
    folders = [resource_dir() / "wheels", Path(__file__).parents[3] / "dist"]
    wheels = [w for f in folders if f.is_dir() for w in f.glob("saca-*-py3-none-any.whl")]
    return max(wheels, key=_version_key) if wheels else None


def wheel_version(wheel: Path | None) -> str | None:
    if wheel is None:
        return None
    match = re.search(r"saca-(\d+(?:\.\d+)*)-", wheel.name)
    return match.group(1) if match else None
