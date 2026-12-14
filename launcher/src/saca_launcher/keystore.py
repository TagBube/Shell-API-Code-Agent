"""API key profiles. Keys live in the Windows Credential Manager, never in files or logs.

The UI only ever receives a masked hint (last four characters). A key is handed to the agent
as an environment variable for one session (see wsl.session_env) and is never written into WSL.
"""

from __future__ import annotations

import re
import time
import uuid
from typing import Any

from .i18n import tr

SERVICE = "saca-launcher"
_KEY_RE = re.compile(r"^sk-ant-[A-Za-z0-9_\-]{20,}$")


class KeyError_(Exception):  # noqa: N818  (not named KeyError to avoid shadowing the builtin)
    pass


def is_valid_key(key: str) -> bool:
    return bool(_KEY_RE.match(key))


def hint(key: str) -> str:
    return key[-4:] if len(key) >= 4 else ""


def _backend():
    import keyring

    return keyring


def create_profile(name: str, key: str, backend=None) -> dict[str, Any]:
    """Store the key and return the metadata record (without the key)."""
    key = key.strip()
    name = " ".join(name.split())[:40] or tr("Key", "Schlüssel")
    if not is_valid_key(key):
        raise KeyError_(
            tr(
                "That is not a valid key format (expected: sk-ant-…).",
                "Das ist kein gültiges Schlüsselformat (erwartet: sk-ant-…).",
            )
        )
    profile_id = uuid.uuid4().hex[:10]
    try:
        (backend or _backend()).set_password(SERVICE, profile_id, key)
    except Exception as exc:
        raise KeyError_(
            tr(
                "The Windows Credential Manager is not available.",
                "Der Windows-Anmeldeinformationsspeicher ist nicht verfügbar.",
            )
        ) from exc
    return {"id": profile_id, "name": name, "last4": hint(key), "created": int(time.time())}


def get_key(profile_id: str, backend=None) -> str | None:
    try:
        return (backend or _backend()).get_password(SERVICE, profile_id)
    except Exception:
        return None


def delete_key(profile_id: str, backend=None) -> None:
    try:
        (backend or _backend()).delete_password(SERVICE, profile_id)
    except Exception:
        pass  # already gone
