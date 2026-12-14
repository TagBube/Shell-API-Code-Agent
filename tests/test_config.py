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


def test_start_autonomous_flag():
    from saca.config import start_autonomous

    assert start_autonomous({"SACA_AUTONOMOUS": "1"}) is True
    assert start_autonomous({"SACA_AUTONOMOUS": "ja"}) is True
    assert start_autonomous({"SACA_AUTONOMOUS": "0"}) is False
    assert start_autonomous({}) is False


def test_github_token_needs_switch_and_token():
    from saca.config import github_token

    assert github_token({"GH_TOKEN": "t"}) is None  # token alone is not enough
    assert github_token({"SACA_GITHUB": "1"}) is None
    assert github_token({"SACA_GITHUB": "1", "GH_TOKEN": " t "}) == "t"
    assert github_token({"SACA_GITHUB": "1", "GITHUB_TOKEN": "u"}) == "u"


def test_allowed_domains_defaults_github_and_extra():
    from saca.config import DEFAULT_ALLOWED_DOMAINS, allowed_domains

    assert allowed_domains({}) == list(DEFAULT_ALLOWED_DOMAINS)
    assert "github.com" in allowed_domains({}, github=True)
    extra = allowed_domains({"SACA_ALLOWED_DOMAINS": "Example.org, *.foo.dev,bad domain,pypi.org"})
    assert "example.org" in extra and "*.foo.dev" in extra
    assert "bad domain" not in extra and extra.count("pypi.org") == 1


def test_pip_cache_dir(tmp_path):
    from saca.config import pip_cache_dir

    assert pip_cache_dir({"XDG_CACHE_HOME": str(tmp_path)}) == tmp_path / "saca" / "pip"


def test_git_identity_and_check():
    from saca.config import git_identity, has_git_identity

    assert git_identity({"SACA_GIT_NAME": "octo", "SACA_GIT_EMAIL": "a@b"}) == ("octo", "a@b")
    assert git_identity({"SACA_GIT_NAME": "octo"}) is None

    class Out:
        def __init__(self, code, out):
            self.returncode, self.stdout = code, out

    assert has_git_identity(run=lambda *a, **k: Out(0, "me@x\n")) is True
    assert has_git_identity(run=lambda *a, **k: Out(1, "")) is False

    def missing(*a, **k):
        raise OSError("no git")

    assert has_git_identity(run=missing) is False
