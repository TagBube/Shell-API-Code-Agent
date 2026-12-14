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


# ---- autonomous / GitHub settings (3.3a, 3.3b)
def test_new_switches_default_off_and_domains_are_cleaned(tmp_path):
    store = Store(tmp_path / "cfg")
    st = store.settings()
    assert st["autonomous"] is False and st["github"] is False
    store.update_settings({"autonomous": 1, "allowed_domains": " Example.org; *.foo.dev ,"})
    st = store.settings()
    assert st["autonomous"] is True
    assert st["allowed_domains"] == "example.org, *.foo.dev"
    with pytest.raises(StoreError):
        store.update_settings({"allowed_domains": "bad domain"})


def test_github_token_storage_and_validation():
    from saca_launcher import github

    ring = FakeKeyring()
    with pytest.raises(github.GithubError):
        github.save_token("nope", backend=ring)
    token = "github_pat_" + "w" * 30
    github.save_token(f" {token} ", backend=ring)
    assert github.get_token(backend=ring) == token
    github.delete_token(backend=ring)
    assert github.get_token(backend=ring) is None


def test_github_token_from_cli():
    from saca_launcher import github

    class Proc:
        def __init__(self, code, out):
            self.returncode, self.stdout = code, out

    token = "gho_" + "k" * 36
    assert github.token_from_cli("gh", run=lambda *a, **k: Proc(0, token + "\n")) == token
    assert github.token_from_cli("gh", run=lambda *a, **k: Proc(1, "")) is None


def test_github_whoami_hides_token_in_errors():
    import io
    import urllib.error

    from saca_launcher import github

    token = "ghp_" + "s" * 36

    def opener_401(request, timeout):
        assert request.get_header("Authorization") == f"Bearer {token}"
        raise urllib.error.HTTPError(request.full_url, 401, "no", {}, io.BytesIO())

    with pytest.raises(github.GithubError) as err:
        github.whoami(token, opener=opener_401)
    assert token not in str(err.value)

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    assert github.whoami(token, opener=lambda r, timeout: Resp(b'{"login": "octo"}')) == "octo"


def test_cli_login_takes_over_after_the_window_closes(tmp_path, monkeypatch):
    from saca_launcher import api as api_mod
    from saca_launcher import github

    token = "gho_" + "m" * 36
    calls = {"n": 0}

    def token_from_cli(gh):
        calls["n"] += 1
        return None if calls["n"] == 1 else token  # not logged in before, logged in after

    class Proc:
        def wait(self, timeout=None):
            return 0

    events = []
    monkeypatch.setattr(github, "find_gh", lambda: "gh")
    monkeypatch.setattr(github, "token_from_cli", token_from_cli)
    monkeypatch.setattr(github, "open_cli_login", lambda gh: Proc())
    monkeypatch.setattr(github, "whoami", lambda t: "octo")
    monkeypatch.setattr(github, "save_token", lambda t: None)
    monkeypatch.setattr(github, "get_token", lambda: token)
    api = api_mod.Api(Store(tmp_path / "cfg"))
    monkeypatch.setattr(api, "_emit", lambda name, payload: events.append((name, payload)))
    monkeypatch.setattr(
        api_mod.threading,
        "Thread",
        lambda target, args, daemon: type("T", (), {"start": lambda self: target(*args)})(),
    )
    res = api.github_cli_login()
    assert res == {"ok": True, "done": False}
    name, payload = events[-1]
    assert name == "github_done" and payload["ok"]
    assert payload["settings"]["github_login"] == "octo"


def test_cli_login_when_already_logged_in_connects_directly(tmp_path, monkeypatch):
    from saca_launcher import api as api_mod
    from saca_launcher import github

    monkeypatch.setattr(github, "find_gh", lambda: "gh")
    monkeypatch.setattr(github, "token_from_cli", lambda gh: "gho_" + "n" * 36)
    monkeypatch.setattr(github, "whoami", lambda t: "octo")
    monkeypatch.setattr(github, "save_token", lambda t: None)
    monkeypatch.setattr(github, "get_token", lambda: None)
    api = api_mod.Api(Store(tmp_path / "cfg"))
    res = api.github_cli_login()
    assert res["ok"] and res["done"] and res["settings"]["github_login"] == "octo"


def test_github_kind_marks_cli_tokens(tmp_path, monkeypatch):
    from saca_launcher import api as api_mod
    from saca_launcher import github

    monkeypatch.setattr(github, "whoami", lambda t: "octo")
    monkeypatch.setattr(github, "save_token", lambda t: None)
    api = api_mod.Api(Store(tmp_path / "cfg"))
    assert api.github_set_token("gho_" + "a" * 36)["settings"]["github_kind"] == "cli"
    assert api.github_set_token("github_pat_" + "b" * 30)["settings"]["github_kind"] == "token"
