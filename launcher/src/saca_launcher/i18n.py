"""Language of the launcher's own messages (English is the default, German is available).

The web UI has its own dictionary (ui/i18n.js). This module covers the texts that originate
on the Python side: error messages, setup steps and dialogs. The language is a plain
setting ("de" or "en") in settings.json and contains nothing personal.
"""

from __future__ import annotations

LANGUAGES = ("en", "de")
DEFAULT = "en"

_lang = DEFAULT


def set_lang(lang: str | None) -> str:
    global _lang
    _lang = lang if lang in LANGUAGES else DEFAULT
    return _lang


def get_lang() -> str:
    return _lang


def tr(en: str, de: str) -> str:
    """Return the text in the current language (English first: it is the default)."""
    return de if _lang == "de" else en
