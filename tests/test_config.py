import pytest

from saca.config import ConfigError, Store


def test_projects_roundtrip(tmp_path):
    store = Store(tmp_path / "cfg")
    folder = tmp_path / "proj"
    folder.mkdir()
    store.add_project("myproj", folder)
    assert store.project_path("myproj") == folder.resolve()
    store.remove_project("myproj")
    assert store.projects() == {}


@pytest.mark.parametrize("name", ["add", "list", "../x", "", "a b"])
def test_bad_names_rejected(tmp_path, name):
    (tmp_path / "p").mkdir()
    with pytest.raises(ConfigError):
        Store(tmp_path / "cfg").add_project(name, tmp_path / "p")


def test_missing_folder_rejected(tmp_path):
    with pytest.raises(ConfigError):
        Store(tmp_path / "cfg").add_project("x", tmp_path / "nope")


def test_trust_is_per_folder(tmp_path):
    store = Store(tmp_path / "cfg")
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    assert not store.is_trusted(tmp_path / "a")
    store.trust(tmp_path / "a")
    assert store.is_trusted(tmp_path / "a")
    assert not store.is_trusted(tmp_path / "b")
