from saca import cli


def test_add_list_remove(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SACA_CONFIG_DIR", str(tmp_path / "cfg"))
    proj = tmp_path / "proj"
    proj.mkdir()
    assert cli.main(["add", "myproj", str(proj)]) == 0
    assert cli.main(["list"]) == 0
    assert "myproj" in capsys.readouterr().out
    assert cli.main(["remove", "myproj"]) == 0
    assert cli.main(["remove", "myproj"]) == 1


def test_reserved_name_rejected(tmp_path, monkeypatch):
    monkeypatch.setenv("SACA_CONFIG_DIR", str(tmp_path / "cfg"))
    assert cli.main(["add", "list", str(tmp_path)]) == 1


def test_no_key_means_no_start(tmp_path, monkeypatch):
    monkeypatch.setenv("SACA_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("saca.auth.keyring_get", lambda: None)
    monkeypatch.setattr("saca.auth.ask_for_key", lambda: None)
    assert cli.main([str(tmp_path)]) == 1
