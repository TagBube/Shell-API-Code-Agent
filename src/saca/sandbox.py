"""Sandbox prerequisites. The SDK starts with failIfUnavailable, so we check first and explain."""

from __future__ import annotations

import shutil
import sys


def missing_sandbox_tools(platform: str | None = None, which=shutil.which) -> list[str]:
    """Linux needs bubblewrap and socat; macOS uses the built-in seatbelt."""
    if (platform or sys.platform) != "linux":
        return []
    return [
        tool for tool, binary in (("bubblewrap", "bwrap"), ("socat", "socat")) if not which(binary)
    ]
