"""Site sign-ins stay encrypted, stay on their own site, and can be taken away. All cookies here are made up."""

from __future__ import annotations

import logging
import sys
import time

import pytest
import yt_dlp

from src.core import cookie_text
from src.core.sign_in import SignIns, cookie_options, sign_ins
from src.domain.utils import friendly_error
from src.domain.yt_download import download

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="encrypted storage needs Windows")

_LATER = int(time.time()) + 86_400
_SECRET = "made-up-value-1"


def _line(host: str, name: str, value: str = _SECRET, ends: int = _LATER, http_only: bool = False) -> str:
    return ("#HttpOnly_" if http_only else "") + "\t".join((host, "TRUE", "/", "TRUE", str(ends), name, value))


_YOUTUBE = "\n".join((_line(".youtube.com", "LOGIN_INFO", http_only=True), _line(".youtube.com", "PREF", "f1=5")))
_EXPORT = "\n".join((
    cookie_text.HEADER, _YOUTUBE, _line(".google.com", "SAPISID"), _line(".mybank.example", "session"),
    _line(".instagram.com", "csrftoken"), "a broken line", _line(".notyoutube.com", "LOGIN_INFO"),
))


@pytest.fixture
def store(tmp_path) -> SignIns:
    return SignIns(tmp_path)


def test_only_signed_in_supported_sites_are_kept(store):
    assert store.add(_EXPORT) == ["YouTube"]
    with store.options("https://www.youtube.com/watch?v=1") as options:
        text = options["cookiefile"].getvalue()
    assert "PREF" in text
    assert not any(other in text for other in ("google.com", "mybank", "instagram", "notyoutube"))


def test_the_file_on_disk_is_encrypted(store):
    store.add(_EXPORT)
    raw = store.path.read_bytes()
    assert _SECRET.encode() not in raw
    assert b"youtube" not in raw
    assert [path.name for path in store.path.parent.iterdir()] == ["sign_in.dat"]


@pytest.mark.parametrize("url", ["https://www.youtube.com/watch?v=1", "https://youtu.be/1", "https://music.youtube.com/watch?v=1"])
def test_cookies_reach_yt_dlp_for_their_own_site(store, url):
    store.add(_YOUTUBE)
    with store.options(url) as options, yt_dlp.YoutubeDL({"quiet": True, **options}) as ydl:
        assert {cookie.name for cookie in ydl.cookiejar} == {"LOGIN_INFO", "PREF"}


@pytest.mark.parametrize("url", ["https://example.com/x", "https://youtube.com.evil.example/x", "https://www.facebook.com/x"])
def test_other_sites_get_no_cookies(store, url):
    store.add(_YOUTUBE)
    with store.options(url) as options:
        assert options == {}


def test_cookies_the_site_renewed_are_kept(store):
    store.add(_YOUTUBE)
    with store.options("https://youtu.be/1") as options, yt_dlp.YoutubeDL({"quiet": True, **options}) as ydl:
        next(cookie for cookie in ydl.cookiejar if cookie.name == "LOGIN_INFO").value = "renewed"
    with store.options("https://youtu.be/1") as options:
        assert "renewed" in options["cookiefile"].getvalue()


def test_a_download_that_ends_after_signing_out_does_not_sign_in_again(store):
    store.add(_YOUTUBE)
    with store.options("https://youtu.be/1") as options, yt_dlp.YoutubeDL({"quiet": True, **options}) as ydl:
        next(iter(ydl.cookiejar)).value = "renewed"
        store.remove()
    assert store.sites() == {}
    assert not store.path.exists()


def test_signing_out_of_one_site_keeps_the_others(store):
    store.add(_YOUTUBE)
    store.add(_line(".instagram.com", "sessionid"))
    store.remove("YouTube")
    assert list(store.sites()) == ["Instagram"]


def test_an_ended_sign_in_is_noticed(store):
    store.add(_line(".youtube.com", "LOGIN_INFO", ends=1_600_000_000))
    assert store.expired("YouTube")
    store.add(_YOUTUBE)
    assert not store.expired("YouTube")


def test_damaged_data_means_signed_out(store):
    store.path.write_bytes(b"not encrypted by us")
    assert store.sites() == {}


def test_a_failed_download_never_logs_a_cookie(config, monkeypatch, tmp_path, caplog):
    import threading
    from types import SimpleNamespace

    from src.domain.presets import getPreset

    sign_ins(config).add(_YOUTUBE)

    def fail(ydl, *_args, **_kwargs):
        assert ydl.cookiejar.get_cookies_for_url("https://www.youtube.com/")
        raise yt_dlp.utils.DownloadError("Private video. Sign in if you've been granted access")

    monkeypatch.setattr(yt_dlp.YoutubeDL, "extract_info", fail)
    logger = logging.getLogger("sign-in-test")
    owner = SimpleNamespace(config=config, logger=logger, _cancel=threading.Event(), _progress_hook=lambda hook: hook)
    with caplog.at_level(logging.DEBUG):
        result = download(owner, "https://youtu.be/1", tmp_path / "out", getPreset("audio_mp3"), None)
    assert "login" in result.error
    assert caplog.text
    assert _SECRET not in caplog.text


def test_no_profile_means_no_cookies():
    with cookie_options(None, "https://youtu.be/1") as options:
        assert options == {}


def test_members_only_is_a_sign_in_problem():
    assert "login" in friendly_error("Join this channel to get access to members-only content like this video")


def _held(monkeypatch, name: str) -> None:
    """Another program holds the file, as a virus scanner does."""
    def refuse(*_args):
        raise PermissionError(13, "in use")

    monkeypatch.setattr("src.core.sign_in.time.sleep", lambda _seconds: None)
    monkeypatch.setattr(f"src.core.sign_in.{name}", refuse)


def test_a_held_file_never_costs_the_other_sign_ins(store, monkeypatch):
    store.add(_YOUTUBE)
    with monkeypatch.context() as patch:
        _held(patch, "Path.read_bytes")
        with pytest.raises(PermissionError):
            store.add(_line(".instagram.com", "sessionid"))
        with pytest.raises(PermissionError):
            store.remove("YouTube")
    assert list(store.sites()) == ["YouTube"]


def test_a_renewed_sign_in_that_cannot_be_saved_does_not_fail_the_work(store, monkeypatch):
    store.add(_YOUTUBE)
    with monkeypatch.context() as patch:
        _held(patch, "os.replace")
        with store.options("https://www.youtube.com/watch?v=a") as options:
            stream = options["cookiefile"]
            stream.seek(0)
            stream.truncate()
            stream.write(cookie_text.HEADER + _line(".youtube.com", "LOGIN_INFO", "made-up-value-2") + "\n")
    assert list(store.sites()) == ["YouTube"]
