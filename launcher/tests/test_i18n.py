import pytest

from saca_launcher import i18n
from saca_launcher.store import Store, StoreError


@pytest.fixture(autouse=True)
def _reset_lang():
    i18n.set_lang(None)
    yield
    i18n.set_lang(None)


def test_default_is_english():
    assert i18n.get_lang() == "en"
    assert i18n.tr("Hello", "Hallo") == "Hello"


def test_german_selectable_and_unknown_falls_back():
    i18n.set_lang("de")
    assert i18n.tr("Hello", "Hallo") == "Hallo"
    i18n.set_lang("fr")
    assert i18n.get_lang() == "en"


def test_language_setting_is_stored_and_validated(tmp_path):
    store = Store(tmp_path)
    assert store.settings()["lang"] is None  # not chosen yet: the UI asks on first start
    store.update_settings({"lang": "de"})
    assert store.settings()["lang"] == "de"
    with pytest.raises(StoreError):
        store.update_settings({"lang": "xx"})


def test_store_errors_follow_language(tmp_path):
    store = Store(tmp_path)
    with pytest.raises(StoreError, match="budget"):
        store.update_settings({"budget": "abc"})
    i18n.set_lang("de")
    with pytest.raises(StoreError, match="Budget"):
        store.update_settings({"budget": "abc"})


def test_ui_dictionaries_have_the_same_keys():
    import re
    from pathlib import Path

    js = (Path(i18n.__file__).parent / "ui" / "i18n.js").read_text(encoding="utf-8")
    en_part, de_part = js.split("  de: {", 1)
    keys = lambda text: set(re.findall(r'"([A-Za-z0-9_]+\.[A-Za-z0-9_.]+)":', text))  # noqa: E731
    assert keys(en_part) == keys(de_part)
    assert len(keys(en_part)) > 100


def test_every_data_i18n_key_exists():
    import re
    from pathlib import Path

    ui = Path(i18n.__file__).parent / "ui"
    js = (ui / "i18n.js").read_text(encoding="utf-8")
    html = (ui / "index.html").read_text(encoding="utf-8")
    app = (ui / "app.js").read_text(encoding="utf-8")
    defined = set(re.findall(r'"([A-Za-z0-9_]+\.[A-Za-z0-9_.]+)":', js))
    used = set(re.findall(r'data-i18n(?:-html|-ph|-title)?="([^"]+)"', html))
    used |= set(re.findall(r'\bt\("([^"]+)"', app))
    assert used - defined == set()
