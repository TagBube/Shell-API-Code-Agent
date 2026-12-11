import hashlib
import io

import pytest

from saca_launcher import updater

BASE = updater.DOWNLOAD_PREFIX + "v0.2.0/"


def rel(version, *, draft=False, pre=False, digest=None, url=None):
    name = f"saca-setup-{version}.exe"
    asset = {"name": name, "browser_download_url": url or BASE + name, "size": 5}
    if digest:
        asset["digest"] = "sha256:" + digest
    return {"draft": draft, "prerelease": pre, "assets": [asset], "body": "x", "html_url": "u"}


def test_version_compare():
    assert updater.is_newer("0.10.0", "0.9.9") and updater.is_newer("v1.0", "0.9.9")
    assert not updater.is_newer("0.1.0", "0.1.0") and not updater.is_newer("kaputt", "0.1.0")


def test_pick_release_skips_drafts_old_and_foreign_urls():
    picked = updater.pick_release(
        [
            rel("0.3.0", draft=True),
            rel("0.2.0"),
            rel("0.9.0", url="https://evil.example/x.exe"),
            rel("0.1.0"),
        ],
        "0.1.0",
    )
    assert picked["version"] == "0.2.0"
    assert updater.pick_release([rel("0.1.0")], "0.1.0") is None


def test_pick_release_takes_digest_and_prerelease():
    picked = updater.pick_release([rel("0.2.0", pre=True, digest="ab" * 32)], "0.1.0")
    assert picked["sha256"] == "ab" * 32 and picked["prerelease"]


class Resp(io.BytesIO):
    headers = {"Content-Length": "5"}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_download_verifies_checksum(tmp_path):
    data = b"hello"
    ok = hashlib.sha256(data).hexdigest()
    dest = updater.download(
        BASE + "a.exe", tmp_path / "a.exe", ok, opener=lambda *a, **k: Resp(data)
    )
    assert dest.read_bytes() == data
    with pytest.raises(updater.UpdateError):
        updater.download(
            BASE + "b.exe", tmp_path / "b.exe", "00" * 32, opener=lambda *a, **k: Resp(data)
        )
    assert not (tmp_path / "b.exe").exists() and not (tmp_path / "b.part").exists()


def test_download_rejects_foreign_host(tmp_path):
    with pytest.raises(updater.UpdateError):
        updater.download("https://evil.example/a.exe", tmp_path / "a.exe", None)


def test_check_maps_errors():
    import urllib.error

    def boom(*a, **k):
        raise urllib.error.HTTPError("u", 404, "nf", {}, None)

    with pytest.raises(updater.UpdateError):
        updater.check("0.1.0", opener=boom)
