"""API-key resolution and environment hardening.

Rules (Projektauftrag 3.1): key from ANTHROPIC_API_KEY, else keyring, else prompt. Without a valid
key the program does not start. It never falls back to a claude.ai login. The key must never
appear in logs, error messages or session files.
"""

from __future__ import annotations

import getpass
import re
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from .i18n import tr

KEYRING_SERVICE = "saca"
KEYRING_ACCOUNT = "anthropic-api-key"

_KEY_RE = re.compile(r"^sk-ant-[A-Za-z0-9_\-]{20,}$")
_KEY_ANYWHERE_RE = re.compile(r"sk-ant-[A-Za-z0-9_\-]{8,}")
# GitHub tokens (classic, fine-grained, OAuth, app): never shown either (3.3b).
_GITHUB_TOKEN_RE = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")

# Variables that hand a GitHub token to tools. Blanked unless GitHub access is switched on.
GITHUB_TOKEN_ENV = ("GH_TOKEN", "GITHUB_TOKEN")
# git asks this helper for github.com credentials; it reads the token from the environment, so
# the token is never written to a file.
GIT_CREDENTIAL_HELPER = (
    '!f() { test "$1" = get && echo username=x-access-token && echo "password=$GH_TOKEN"; }; f'
)

# Variables that change how the agent process authenticates or where the key is sent.
# They are blanked for the agent process (Projektauftrag 3.1). ANTHROPIC_BASE_URL is an extra
# hardening: it could redirect the key to a third party (Projektauftrag 2.8).
NEUTRALIZED_ENV = (
    "ANTHROPIC_AUTH_TOKEN",
    "CLAUDE_CODE_OAUTH_TOKEN",
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
    "CLAUDE_CODE_USE_FOUNDRY",
    "CLAUDE_CODE_USE_ANTHROPIC_AWS",
    "ANTHROPIC_BASE_URL",
)

EXPECTED_KEY_SOURCE = "ANTHROPIC_API_KEY"


class AuthError(Exception):
    """Authentication problem. Messages never contain the key."""


@dataclass(frozen=True)
class Credentials:
    key: str = field(repr=False)
    source: str  # "env", "keyring" or "prompt"

    def __repr__(self) -> str:
        return f"Credentials(source={self.source!r}, key={mask(self.key)!r})"


def is_valid_key_format(key: str) -> bool:
    return bool(_KEY_RE.match(key))


def mask(key: str) -> str:
    return "sk-ant-…" if key else ""


def redact(text: str, key: str | None = None) -> str:
    """Remove the key (and anything key-shaped) from text before it is shown or stored."""
    if key:
        text = text.replace(key, mask(key))
    text = _KEY_ANYWHERE_RE.sub("sk-ant-…", text)
    return _GITHUB_TOKEN_RE.sub("gh…", text)


def keyring_get() -> str | None:
    try:
        import keyring

        return keyring.get_password(KEYRING_SERVICE, KEYRING_ACCOUNT)
    except Exception:  # no backend, locked, ... -> treat as "not stored"
        return None


def keyring_set(key: str) -> bool:
    try:
        import keyring

        keyring.set_password(KEYRING_SERVICE, KEYRING_ACCOUNT, key)
        return True
    except Exception:
        return False


def ask_for_key() -> str | None:
    # Without a terminal getpass can block or exit silently: do not ask, fail with a message.
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return None
    try:
        value = getpass.getpass(
            tr(
                "Anthropic API key (input stays hidden): ",
                "Anthropic API-Key (Eingabe bleibt unsichtbar): ",
            )
        )
    except (EOFError, KeyboardInterrupt):
        return None
    return value.strip() or None


def resolve_credentials(
    environ: Mapping[str, str],
    *,
    get_stored: Callable[[], str | None] | None = None,
    ask: Callable[[], str | None] | None = None,
) -> Credentials:
    """env -> keyring -> prompt. Raises AuthError if no valid key results."""
    env_key = (environ.get("ANTHROPIC_API_KEY") or "").strip()
    if env_key:
        if not is_valid_key_format(env_key):
            raise AuthError(
                tr(
                    "ANTHROPIC_API_KEY has no valid format (expected: sk-ant-…).",
                    "ANTHROPIC_API_KEY hat kein gültiges Format (erwartet: sk-ant-…).",
                )
            )
        return Credentials(env_key, "env")

    stored = ((get_stored or keyring_get)() or "").strip()
    if stored and is_valid_key_format(stored):
        return Credentials(stored, "keyring")

    entered = ((ask or ask_for_key)() or "").strip()
    if not entered:
        raise AuthError(
            tr(
                "No API key found. Set ANTHROPIC_API_KEY or enter a key at startup.",
                "Kein API-Key gefunden. Setze ANTHROPIC_API_KEY oder gib beim Start einen Key ein.",
            )
        )
    if not is_valid_key_format(entered):
        raise AuthError(
            tr(
                "The key you entered has no valid format (expected: sk-ant-…).",
                "Der eingegebene Key hat kein gültiges Format (erwartet: sk-ant-…).",
            )
        )
    return Credentials(entered, "prompt")


def agent_env(
    credentials: Credentials,
    *,
    github_token: str | None = None,
    pip_cache: str | None = None,
    git_identity: tuple[str, str] | None = None,
) -> dict[str, str]:
    """Environment overrides for the agent process: our key, login-changing variables blanked.
    A GitHub token is passed only when GitHub access is on (3.3b), otherwise blanked."""
    env = {name: "" for name in NEUTRALIZED_ENV}
    env["ANTHROPIC_API_KEY"] = credentials.key
    for name in GITHUB_TOKEN_ENV:
        env[name] = ""
    if github_token:
        env["GH_TOKEN"] = github_token
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["GIT_CONFIG_COUNT"] = "1"
        env["GIT_CONFIG_KEY_0"] = "credential.https://github.com.helper"
        env["GIT_CONFIG_VALUE_0"] = GIT_CREDENTIAL_HELPER
    if pip_cache:
        env["PIP_CACHE_DIR"] = pip_cache
    if git_identity:
        # .git/config is read-only in the sandbox, so the identity comes via the environment.
        name, email = git_identity
        env["GIT_AUTHOR_NAME"] = env["GIT_COMMITTER_NAME"] = name
        env["GIT_AUTHOR_EMAIL"] = env["GIT_COMMITTER_EMAIL"] = email
    return env


def check_key_source(api_key_source: str) -> None:
    """Abort if the agent process does not use the API key (e.g. a claude.ai login).

    `apiKeySource` comes from the SDK's init message. Anything but ANTHROPIC_API_KEY
    (including "none") means limits other than the user's key could be consumed.
    """
    if api_key_source != EXPECTED_KEY_SOURCE:
        raise AuthError(
            tr(
                f"The agent is not using the API key (source: {api_key_source!r}). "
                "Aborted so that no chat limits or other logins are used.",
                f"Der Agent verwendet nicht den API-Key (Quelle: {api_key_source!r}). "
                "Abbruch, damit keine Chat-Limits oder fremde Anmeldungen genutzt werden.",
            )
        )
