import pytest


@pytest.fixture(autouse=True)
def _english_by_default(monkeypatch):
    """Tests expect the English interface regardless of the developer's environment."""
    monkeypatch.delenv("SACA_LANG", raising=False)
