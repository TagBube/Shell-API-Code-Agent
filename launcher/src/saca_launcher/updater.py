"""Update check against the GitHub releases of the project (no login, public API only)."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .i18n import tr

REPO = "TagBube/Shell-API-Code-Agent"
RELEASES_API = f"https://api.github.com/repos/{REPO}/releases?per_page=10"
DOWNLOAD_PREFIX = f"https://github.com/{REPO}/releases/download/"
ASSET_RE = re.compile(r"^saca-setup-(\d+(?:\.\d+)*)\.exe$")
TIMEOUT = 15


class UpdateError(Exception):
    """Message is meant for the user (language follows the launcher setting)."""


def parse_version(text: str) -> tuple[int, ...]:
    match = re.match(r"^v?(\d+(?:\.\d+)*)", text.strip())
    return tuple(int(p) for p in match.group(1).split(".")) if match else ()


def is_newer(candidate: str, current: str) -> bool:
    a, b = parse_version(candidate), parse_version(current)
    return bool(a) and a > b


def pick_release(releases: list[dict[str, Any]], current: str) -> dict[str, Any] | None:
    """Newest non-draft release that carries an installer asset and is newer than `current`."""
    best: dict[str, Any] | None = None
    for rel in releases:
        if rel.get("draft"):
            continue
        for asset in rel.get("assets", []):
            match = ASSET_RE.match(str(asset.get("name", "")))
            url = str(asset.get("browser_download_url", ""))
            if not match or not url.startswith(DOWNLOAD_PREFIX):
                continue
            version = match.group(1)
            if is_newer(version, current) and (
                best is None or parse_version(version) > parse_version(best["version"])
            ):
                digest = str(asset.get("digest") or "")
                best = {
                    "version": version,
                    "name": asset["name"],
                    "url": url,
                    "size": int(asset.get("size") or 0),
                    "sha256": digest.removeprefix("sha256:")
                    if digest.startswith("sha256:")
                    else None,
                    "prerelease": bool(rel.get("prerelease")),
                    "notes": str(rel.get("body") or "")[:1500],
                    "page": str(rel.get("html_url") or ""),
                }
    return best


def check(current: str, opener: Callable[..., Any] = urllib.request.urlopen) -> dict[str, Any]:
    request = urllib.request.Request(
        RELEASES_API,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "saca-launcher"},
    )
    try:
        with opener(request, timeout=TIMEOUT) as response:
            releases = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 429):
            raise UpdateError(
                tr(
                    "GitHub rate-limited the request. Please try again later.",
                    "GitHub hat die Anfrage begrenzt. Bitte später erneut versuchen.",
                )
            ) from exc
        if exc.code == 404:
            raise UpdateError(
                tr(
                    "No public releases found yet.",
                    "Noch keine öffentlichen Veröffentlichungen gefunden.",
                )
            ) from exc
        raise UpdateError(
            tr(
                f"GitHub responded with error {exc.code}.",
                f"GitHub antwortete mit Fehler {exc.code}.",
            )
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise UpdateError(
            tr(
                "No connection to GitHub. Check your internet connection.",
                "Keine Verbindung zu GitHub. Prüfe deine Internetverbindung.",
            )
        ) from exc
    if not isinstance(releases, list):
        raise UpdateError(tr("Unexpected response from GitHub.", "Unerwartete Antwort von GitHub."))
    return {"current": current, "update": pick_release(releases, current)}


def download(
    url: str,
    dest: Path,
    expected_sha256: str | None,
    progress: Callable[[int, int], None] | None = None,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> Path:
    if not url.startswith(DOWNLOAD_PREFIX):
        raise UpdateError(
            tr(
                "The update address is not trusted.",
                "Die Adresse des Updates ist nicht vertrauenswürdig.",
            )
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(".part")
    digest = hashlib.sha256()
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "saca-launcher"})
        with opener(request, timeout=TIMEOUT) as response, part.open("wb") as out:
            total = int(response.headers.get("Content-Length") or 0)
            done = 0
            while chunk := response.read(256 * 1024):
                out.write(chunk)
                digest.update(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        part.unlink(missing_ok=True)
        raise UpdateError(
            tr(
                "The download failed. Please try again.",
                "Der Download ist fehlgeschlagen. Bitte erneut versuchen.",
            )
        ) from exc
    if expected_sha256 and digest.hexdigest().lower() != expected_sha256.lower():
        part.unlink(missing_ok=True)
        raise UpdateError(
            tr(
                "The file's checksum does not match. The update was discarded.",
                "Die Prüfsumme der Datei stimmt nicht. Das Update wurde verworfen.",
            )
        )
    part.replace(dest)
    return dest
