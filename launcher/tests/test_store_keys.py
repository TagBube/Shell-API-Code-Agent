import json

import pytest

from saca_launcher import keystore
from saca_launcher.paths import bundled_wheel, wheel_version
from saca_launcher.store import Store, StoreError

KEY = "sk-ant-api03-" + "z" * 30


class FakeKeyring:
    def __init__(self):
        self.data = {}

    def set_password(self, service, user, password):
        self.data[(service, user)] = password

    def get_password(self, service, user):
        return self.data.get((service, user))

    def delete_password(self, service, user):
        self.data.pop((service, user), None)


# ---- store
def test_projects_roundtrip_dedupe_and_sorting_fields(tmp_path):
    store = Store(tmp_path / "cfg")
    folder = tmp_path / "meinprojekt"
    folder.mkdir()
    first = store.add_project(folder)
    assert store.add_project(folder)["id"] == first["id"]  # no duplicates
    assert first["name"] == "meinprojekt"
    store.rename_project(first["id"], "  Schönes   Projekt ")
    store.pin_project(first["id"], True)
    store.touch_project(first["id"])
    [project] = store.projects()
    assert project["name"] == "Schönes Projekt" and project["pinned"] and project["last_opened"]
    store.remove_project(first["id"])
    assert store.projects() == []


def test_project_errors(tmp_path):
    store = Store(tmp_path / "cfg")
    with pytest.raises(StoreError):
        store.add_project(tmp_path / "missing")
    with pytest.raises(StoreError):
        store.rename_project("nope", "x")
    with pytest.raises(StoreError):
        store.remove_project("nope")


def test_settings_validation(tmp_path):
    store = Store(tmp_path / "cfg")
    assert store.update_settings({"model": "claude-opus-5-5"})["model"] == "claude-opus-5-5"
    assert store.update_settings({"budget": "3,5"})["budget"] == 3.5
    assert store.update_settings({"font_size": 99})["font_size"] == 24
    for bad in ({"model": "gpt"}, {"budget": "abc"}, {"budget": 0}):
        with pytest.raises(StoreError):
            store.update_settings(bad)
    # unknown keys (e.g. attempts to write keys/active_key) are ignored
    store.update_settings({"keys": [{"id": "x"}], "active_key": "x"})
    assert store.settings()["keys"] == [] and store.settings()["active_key"] is None


def test_corrupt_files_fall_back_to_defaults(tmp_path):
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    (cfg / "settings.json").write_text("{kaputt", encoding="utf-8")
    (cfg / "projects.json").write_text("{}", encoding="utf-8")
    store = Store(cfg)
    assert store.settings()["model"] == "claude-sonnet-5-5" and store.projects() == []


# ---- keys
def test_key_profile_never_stores_key_in_files(tmp_path):
    ring = FakeKeyring()
    profile = keystore.create_profile("Privat", f"  {KEY}  ", backend=ring)
    assert profile["last4"] == KEY[-4:] and "key" not in profile
    assert keystore.get_key(profile["id"], backend=ring) == KEY
    store = Store(tmp_path / "cfg")
    store.save_keys([profile], profile["id"])
    assert KEY not in (tmp_path / "cfg" / "settings.json").read_text(encoding="utf-8")
    keystore.delete_key(profile["id"], backend=ring)
    assert keystore.get_key(profile["id"], backend=ring) is None


@pytest.mark.parametrize("bad", ["", "abc", "sk-ant-kurz"])
def test_invalid_keys_rejected_without_echo(bad):
    with pytest.raises(keystore.KeyError_) as info:
        keystore.create_profile("x", bad, backend=FakeKeyring())
    assert not bad or bad not in str(info.value)


def test_backend_failure_gives_friendly_error():
    class Broken:
        def set_password(self, *a):
            raise RuntimeError("secret " + KEY)

    with pytest.raises(keystore.KeyError_) as info:
        keystore.create_profile("x", KEY, backend=Broken())
    assert KEY not in str(info.value)


# ---- paths
def test_wheel_version_parsing(tmp_path):
    wheel = tmp_path / "saca-0.1.0-py3-none-any.whl"
    assert wheel_version(wheel) == "0.1.0" and wheel_version(None) is None
    assert bundled_wheel() is None or bundled_wheel().name.startswith("saca-")


def test_settings_file_is_valid_json(tmp_path):
    store = Store(tmp_path / "cfg")
    store.update_settings({"model": "claude-haiku-5-5"})
    assert json.loads((tmp_path / "cfg" / "settings.json").read_text(encoding="utf-8"))


def test_ui_and_icon_resolve_in_source_checkout():
    from saca_launcher.paths import icon_path, ui_index

    assert ui_index().exists()
    assert icon_path() is not None
