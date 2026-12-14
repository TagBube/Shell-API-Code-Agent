"""GitHub access for the agent (Projektauftrag 3.3b).

The token lives in the Windows Credential Manager like the API keys and is handed to the agent
only for one session (GH_TOKEN via WSLENV), only while the GitHub switch is on. It can come
from the GitHub CLI on Windows (`gh auth token`) or be entered by hand (a fine-grained token
limited to selected repositories is recommended).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .i18n import tr
from .keystore import SERVICE

ACCOUNT = "github-token"
TOKEN_RE = re.compile(r"^(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})$")
FINE_GRAINED_URL = "https://github.com/settings/personal-access-tokens/new"
CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_CONSOLE = 0x00000010


class GithubError(Exception):
    pass


def is_valid_token(token: str) -> bool:
    return bool(TOKEN_RE.match(token.strip()))


def _backend():
    import keyring

    return keyring


def save_token(token: str, backend=None) -> None:
    token = token.strip()
    if not is_valid_token(token):
        raise GithubError(
            tr(
                "That is not a valid GitHub token (expected: github_pat_… or ghp_…/gho_…).",
                "Das ist kein gültiges GitHub-Token (erwartet: github_pat_… oder ghp_…/gho_…).",
            )
        )
    try:
        (backend or _backend()).set_password(SERVICE, ACCOUNT, token)
    except Exception as exc:
        raise GithubError(
            tr(
                "The Windows Credential Manager is not available.",
                "Der Windows-Anmeldeinformationsspeicher ist nicht verfügbar.",
            )
        ) from exc


def get_token(backend=None) -> str | None:
    try:
        return (backend or _backend()).get_password(SERVICE, ACCOUNT)
    except Exception:
        return None


def delete_token(backend=None) -> None:
    try:
        (backend or _backend()).delete_password(SERVICE, ACCOUNT)
    except Exception:
        pass  # already gone


# ---------------------------------------------------------------- GitHub CLI on Windows
def find_gh(which: Callable[[str], str | None] = shutil.which) -> str | None:
    found = which("gh")
    if found:
        return found
    for base in (os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if not base:
            continue
        for candidate in (
            Path(base) / "GitHub CLI" / "gh.exe",
            Path(base) / "Programs" / "GitHub CLI" / "gh.exe",
        ):
            if candidate.is_file():
                return str(candidate)
    return None


def token_from_cli(gh: str, run=subprocess.run) -> str | None:
    """Token of the GitHub CLI login, or None if the CLI is not logged in."""
    try:
        proc = run(
            [gh, "auth", "token", "--hostname", "github.com"],
            capture_output=True,
            text=True,
            timeout=20,
            creationflags=CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    token = (proc.stdout or "").strip()
    return token if proc.returncode == 0 and is_valid_token(token) else None


def open_cli_login(gh: str, popen=subprocess.Popen) -> Any:
    """Open a console window with the browser login of the GitHub CLI; returns the process."""
    return popen(
        [gh, "auth", "login", "--hostname", "github.com", "--web", "--git-protocol", "https"],
        creationflags=CREATE_NEW_CONSOLE,
    )


# ---------------------------------------------------------------- token check
def whoami(token: str, opener=urllib.request.urlopen) -> str:
    """Login name for a token. Raises GithubError (without the token) if it does not work."""
    return user_info(token, opener)["login"]


def noreply_email(login: str, user_id: int | None) -> str:
    """GitHub's private commit address for an account."""
    prefix = f"{user_id}+" if user_id else ""
    return f"{prefix}{login}@users.noreply.github.com"


def user_info(token: str, opener=urllib.request.urlopen) -> dict[str, Any]:
    """{"login", "id"} for a token. Raises GithubError (without the token) on failure."""
    request = urllib.request.Request(
        "https://api.github.com/user",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "saca-launcher",
        },
    )
    try:
        with opener(request, timeout=15) as response:
            data: Any = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise GithubError(
                tr(
                    "GitHub rejects the token (invalid or expired).",
                    "GitHub lehnt das Token ab (ungültig oder abgelaufen).",
                )
            ) from None
        raise GithubError(
            tr(
                f"GitHub responded with error {exc.code}.",
                f"GitHub antwortet mit Fehler {exc.code}.",
            )
        ) from None
    except (urllib.error.URLError, OSError, ValueError):
        raise GithubError(tr("GitHub is not reachable.", "GitHub ist nicht erreichbar.")) from None
    login = data.get("login") if isinstance(data, dict) else None
    if not login:
        raise GithubError(tr("Unexpected response from GitHub.", "Unerwartete Antwort von GitHub."))
    user_id = data.get("id")
    return {"login": str(login), "id": user_id if isinstance(user_id, int) else None}
