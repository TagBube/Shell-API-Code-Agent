"""Language of the terminal interface: English by default, German with SACA_LANG=de.

Only texts shown to the user are translated. Text that is meant for the model (the hint
appended to the system prompt, reasons of denied tool calls) is always English.
"""

from __future__ import annotations

import os

LANGUAGES = ("en", "de")
ENV_VAR = "SACA_LANG"


def current_lang() -> str:
    value = os.environ.get(ENV_VAR, "").strip().lower()[:2]
    return value if value in LANGUAGES else "en"


def tr(en: str, de: str) -> str:
    """Return the text in the current language (English first: it is the default)."""
    return de if current_lang() == "de" else en
