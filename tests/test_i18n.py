import pytest

from saca import i18n
from saca.agent import agent_hint
from saca.commands import dispatch

from .test_commands import make


def test_default_is_english(monkeypatch):
    monkeypatch.delenv("SACA_LANG", raising=False)
    assert i18n.current_lang() == "en"
    assert i18n.tr("Hello", "Hallo") == "Hello"


@pytest.mark.parametrize(
    "value,expected", [("de", "de"), ("DE", "de"), ("de_DE.UTF-8", "de"), ("fr", "en"), ("", "en")]
)
def test_language_from_environment(monkeypatch, value, expected):
    monkeypatch.setenv("SACA_LANG", value)
    assert i18n.current_lang() == expected


def test_model_facing_hint_is_always_english(monkeypatch):
    for lang in ("en", "de"):
        monkeypatch.setenv("SACA_LANG", lang)
        hint = agent_hint(
            model="claude-sonnet-5-5",
            remaining_usd=1.0,
            autonomous=False,
            github=False,
            allowed_domains=["pypi.org"],
        )
        assert (
            "Sandbox for shell commands" in hint
            and "Answer in the language the user writes in" in hint
        )


async def test_german_interface(tmp_path, monkeypatch):
    monkeypatch.setenv("SACA_LANG", "de")
    ctx, buf = _ctx(tmp_path)
    await dispatch("/status", ctx)
    assert "Ordner" in buf.getvalue() and "Nachfragen" in buf.getvalue()
    await dispatch("/gibtsnicht", ctx)
    assert "Unbekannter Befehl" in buf.getvalue()


async def test_autonom_alias_and_german_arguments(tmp_path, monkeypatch):
    monkeypatch.delenv("SACA_LANG", raising=False)
    ctx, _ = _ctx(tmp_path)
    await dispatch("/autonom an", ctx)
    assert ctx.permissions.autonomous is True
    await dispatch("/autonomous off", ctx)
    assert ctx.permissions.autonomous is False


def _ctx(tmp_path):
    from saca.permissions import PermissionManager

    ctx, _, buf = make(tmp_path)
    ctx.permissions = PermissionManager(tmp_path, object())
    return ctx, buf
