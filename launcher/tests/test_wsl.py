import pytest

from saca_launcher import wsl

DE_LIST = """  NAME                   ZUSTAND         VERSION
* Ubuntu-24.04           Running         2
  docker-desktop         Stopped         2
  Debian                 Stopped         1
"""


def test_decode_utf16_and_utf8():
    assert wsl.decode("Hallo".encode("utf-16-le")) == "Hallo"
    assert wsl.decode("Grüße".encode()) == "Grüße"


def test_parse_distro_list_localized_header():
    distros = wsl.parse_distro_list(DE_LIST)
    assert [d["name"] for d in distros] == ["Ubuntu-24.04", "docker-desktop", "Debian"]
    assert distros[0]["default"] and distros[0]["version"] == 2
    assert distros[2]["version"] == 1


def test_usable_distros_exclude_wsl1_and_helper_distros():
    usable = wsl.usable_distros(wsl.parse_distro_list(DE_LIST))
    assert [d["name"] for d in usable] == ["Ubuntu-24.04"]


def test_choose_distro_prefers_saved_then_default():
    distros = wsl.parse_distro_list(DE_LIST + "  Ubuntu-22.04   Stopped   2\n")
    assert wsl.choose_distro(distros, "Ubuntu-22.04") == "Ubuntu-22.04"
    assert wsl.choose_distro(distros, "gone") == "Ubuntu-24.04"
    assert wsl.choose_distro([], None) is None
    only_wsl1 = wsl.parse_distro_list("NAME STATE VERSION\n* Debian Stopped 1\n")
    assert wsl.choose_distro(only_wsl1, None) is None


@pytest.mark.parametrize(
    ("windows", "expected"),
    [
        (r"C:\Users\alex\code", (None, "/mnt/c/Users/alex/code")),
        (r"D:\projects\saca", (None, "/mnt/d/projects/saca")),
        ("d:\\", (None, "/mnt/d")),
        (r"\\wsl$\Ubuntu-24.04\home\leon\proj", ("Ubuntu-24.04", "/home/leon/proj")),
        (r"\\wsl.localhost\Ubuntu\home\x", ("Ubuntu", "/home/x")),
        (r"\\wsl$\Ubuntu", ("Ubuntu", "/")),
    ],
)
def test_windows_to_wsl_path(windows, expected):
    assert wsl.windows_to_wsl_path(windows) == expected


def test_network_share_is_rejected():
    with pytest.raises(wsl.WslError):
        wsl.windows_to_wsl_path(r"\\server\share\x")


def test_parse_report_and_python_ok():
    report = wsl.parse_report("python=3.12\nvenv=1\nnoise line\nsaca=0.1.0\nbwrap_ok=0\n")
    assert report["python"] == "3.12" and report["saca"] == "0.1.0" and report["bwrap_ok"] == "0"
    assert wsl.python_ok("3.10") and wsl.python_ok("3.12") and not wsl.python_ok("3.8")
    assert not wsl.python_ok("")


def test_session_env_forwards_only_what_is_set():
    base = {"PATH": "x", "ANTHROPIC_API_KEY": "old", "WSLENV": "FOO/p:SACA_MODEL"}
    env = wsl.session_env(base, "sk-ant-api03-" + "a" * 30, "claude-opus-5-5", 3.5)
    assert env["ANTHROPIC_API_KEY"].startswith("sk-ant-")
    assert env["SACA_MODEL"] == "claude-opus-5-5" and env["SACA_BUDGET_USD"] == "3.5"
    assert env["WSLENV"].split(":") == [
        "FOO/p",
        "ANTHROPIC_API_KEY",
        "SACA_MODEL",
        "SACA_BUDGET_USD",
    ]


def test_session_env_without_key_removes_inherited_key():
    env = wsl.session_env({"ANTHROPIC_API_KEY": "leaked"}, None, None, None)
    assert "ANTHROPIC_API_KEY" not in env and env["WSLENV"] == ""


def test_saca_argv_quotes_extra_args_and_sets_cwd():
    argv = wsl.saca_argv("Ubuntu-24.04", "/mnt/c/My Project", ("demo",))
    assert argv[1:5] == ["-d", "Ubuntu-24.04", "--cd", "/mnt/c/My Project"]
    assert argv[-3:-1] == ["bash", "-c"]
    assert argv[-1].endswith('saca" demo') and "TERM=xterm-256color" in argv[-1]


def test_install_script_quotes_the_wheel_path():
    script = wsl.install_saca_script("/mnt/c/Users/a b/saca-0.1.0-py3-none-any.whl")
    assert "'/mnt/c/Users/a b/saca-0.1.0-py3-none-any.whl'" in script


def test_first_user_script_sets_default_user():
    script = wsl.FIRST_USER_SCRIPT
    assert "useradd" in script and "default=saca" in script and "/etc/wsl.conf" in script
    assert "\\n" in script  # printf gets the escaped newline, bash must not see a real one inside


def test_setup_states_after_wsl_install(tmp_path, monkeypatch):
    from saca_launcher import api as api_mod
    from saca_launcher.store import Store

    store = Store(tmp_path / "cfg")
    api = api_mod.Api(store)
    monkeypatch.setattr(api_mod.wsl, "list_distros", lambda: [])
    monkeypatch.setattr(api_mod.wsl, "wsl_works", lambda: False)
    first = api.setup_check()
    assert first["items"][0]["action"] == "wsl_install" and len(first["items"]) == 1

    store.update_settings({"reboot_pending": "wsl"})
    pending = api.setup_check()
    assert pending["items"][0]["action"] == "reboot"

    monkeypatch.setattr(api_mod.wsl, "wsl_works", lambda: True)  # after the reboot
    after = api.setup_check()
    assert after["items"][0]["status"] == "ok"
    assert after["items"][1]["id"] == "distro" and after["items"][1]["action"] == "distro_install"
    assert store.settings()["reboot_pending"] is False


def test_distro_waits_for_reboot_when_default_user_not_active(tmp_path, monkeypatch):
    from saca_launcher import api as api_mod
    from saca_launcher.store import Store

    store = Store(tmp_path / "cfg")
    store.update_settings({"reboot_pending": "distro"})
    api = api_mod.Api(store)
    distro = [{"name": "Ubuntu", "state": "Stopped", "version": 2, "default": True}]
    monkeypatch.setattr(api_mod.wsl, "list_distros", lambda: distro)
    monkeypatch.setattr(api_mod.wsl, "wsl_works", lambda: True)
    monkeypatch.setattr(api_mod.wsl, "login_user", lambda d: "root")
    res = api.setup_check()
    assert [i["id"] for i in res["items"]] == ["wsl", "distro"]  # no steps as the wrong user
    assert res["items"][1]["action"] == "reboot"

    monkeypatch.setattr(api_mod.wsl, "login_user", lambda d: "saca")
    monkeypatch.setattr(
        api_mod.wsl,
        "check_environment",
        lambda d: {
            "python": "3.12",
            "python_ok": True,
            "venv": True,
            "bwrap": True,
            "bwrap_installed": True,
            "socat": True,
            "git": True,
            "apt": True,
            "saca": "0.1.2",
        },
    )
    res = api.setup_check()
    assert store.settings()["reboot_pending"] is False
    assert res["items"][1]["status"] == "ok" and len(res["items"]) == 5
    assert res["items"][3]["id"] == "tools" and res["items"][3]["optional"]


def test_session_requires_saca_in_distro(tmp_path, monkeypatch):
    from saca_launcher import api as api_mod
    from saca_launcher.store import Store

    api = api_mod.Api(Store(tmp_path / "cfg"))
    api._ready = True
    distro = [{"name": "Ubuntu", "state": "Running", "version": 2, "default": True}]
    monkeypatch.setattr(api_mod.wsl, "list_distros", lambda: distro)
    monkeypatch.setattr(api_mod.wsl, "saca_installed", lambda d: False)
    assert api.session_start(None, 24, 80, "demo") == {"ok": False, "error": "setup_required"}
    assert api._ready is False


def test_session_env_forwards_autonomous_github_and_domains():
    token = "github_pat_" + "q" * 30
    env = wsl.session_env(
        {"WSLENV": "FOO", "GH_TOKEN": "inherited"},
        None,
        None,
        None,
        autonomous=True,
        github_token=token,
        allowed_domains="example.org",
    )
    assert env["SACA_AUTONOMOUS"] == "1"
    assert env["SACA_GITHUB"] == "1" and env["GH_TOKEN"] == token
    assert env["SACA_ALLOWED_DOMAINS"] == "example.org"
    names = env["WSLENV"].split(":")
    assert {"FOO", "SACA_AUTONOMOUS", "SACA_GITHUB", "GH_TOKEN", "SACA_ALLOWED_DOMAINS"} <= set(
        names
    )


def test_session_env_never_forwards_inherited_github_token():
    env = wsl.session_env({"GH_TOKEN": "x", "WSLENV": "GH_TOKEN:FOO"}, None, None, None)
    assert "GH_TOKEN" not in env and "SACA_GITHUB" not in env
    assert env["WSLENV"] == "FOO"


def test_packages_script_installs_git():
    assert " git" in wsl.PACKAGES_SCRIPT and "python3-tk" in wsl.PACKAGES_SCRIPT


def test_missing_optional_tools_do_not_block_setup(tmp_path, monkeypatch):
    from saca_launcher import api as api_mod
    from saca_launcher.store import Store

    api = api_mod.Api(Store(tmp_path / "cfg"))
    distro = [{"name": "Debian", "state": "Stopped", "version": 2, "default": True}]
    monkeypatch.setattr(api_mod.wsl, "list_distros", lambda: distro)
    monkeypatch.setattr(api_mod.wsl, "wsl_works", lambda: True)
    monkeypatch.setattr(api_mod, "wheel_version", lambda w: None)
    monkeypatch.setattr(
        api_mod.wsl,
        "check_environment",
        lambda d: {
            "python": "3.13",
            "python_ok": True,
            "venv": True,
            "bwrap": True,
            "bwrap_installed": True,
            "socat": True,
            "git": True,
            "apt": True,
            "saca": "0.2.0",
            "tools_missing": ["gh", "curl"],
        },
    )
    res = api.setup_check()
    tools = next(i for i in res["items"] if i["id"] == "tools")
    assert tools["status"] == "todo" and tools["action"] == "packages" and tools["optional"]
    assert "gh" in tools["detail"]
    assert res["ready"] is True


def test_env_script_reports_optional_tools():
    assert "tools_missing=" in wsl.ENV_SCRIPT and "command -v gh" in wsl.ENV_SCRIPT
    assert "curl" in wsl.PACKAGES_SCRIPT and "install -y python3-tk curl" in wsl.PACKAGES_SCRIPT


def test_session_env_forwards_git_identity():
    env = wsl.session_env(
        {}, None, None, None, git_identity=("octo", "7+octo@users.noreply.github.com")
    )
    assert env["SACA_GIT_NAME"] == "octo"
    assert "SACA_GIT_EMAIL" in env["WSLENV"].split(":")


def test_noreply_email():
    from saca_launcher import github

    assert github.noreply_email("octo", 7) == "7+octo@users.noreply.github.com"
    assert github.noreply_email("octo", None) == "octo@users.noreply.github.com"


def test_session_env_forwards_language_only_when_valid():
    env = wsl.session_env({"SACA_LANG": "xx"}, None, None, None, lang="de")
    assert env["SACA_LANG"] == "de" and "SACA_LANG" in env["WSLENV"].split(":")
    env = wsl.session_env({"SACA_LANG": "xx"}, None, None, None, lang="fr")
    assert "SACA_LANG" not in env and "SACA_LANG" not in env.get("WSLENV", "")
