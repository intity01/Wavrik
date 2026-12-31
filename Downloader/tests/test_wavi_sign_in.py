"""Signing in from the window: offered where it helps, and taken away on request. All cookies are made up."""

from __future__ import annotations

import sqlite3
import sys
import time
from pathlib import Path

import pytest

from src.core import cookie_text
from src.services.browser_sign_in import from_firefox
from src.ui.wavi import sign_in_actions
from src.ui.wavi.sign_in_view import SignInSection
from tests.test_wavi_window import _LINK, _load, _Private, make  # noqa: F401 - `make` is a fixture.

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="encrypted storage needs Windows")
_ROW = "\t".join((".youtube.com", "TRUE", "/", "TRUE", str(int(time.time()) + 86_400), "LOGIN_INFO", "made-up"))


def _export(folder: Path) -> Path:
    path = folder / "cookies.txt"
    path.write_text(cookie_text.HEADER + _ROW, encoding="utf-8")
    return path


def _choose(monkeypatch, path: Path) -> None:
    monkeypatch.setattr(sign_in_actions.QFileDialog, "getOpenFileName", lambda *_: (str(path), ""))


def test_a_private_clip_offers_the_sign_in_and_then_another_try(qtbot, make, monkeypatch, tmp_path):  # noqa: F811
    window = make(_Private())
    item = _load(qtbot, window)
    assert item.fix == "login"
    window.actions.act("retry", item, window.pos())
    assert window.control.view == "settings"
    assert window.control.widget.sign_in.head.isChecked()
    _choose(monkeypatch, _export(tmp_path))
    window.sign_in.from_file()
    qtbot.waitUntil(lambda: not window.sign_in.busy, timeout=5000)
    assert list(window.sign_in.store.sites()) == ["YouTube"]
    assert item.fix == ""
    assert "cookies.txt" in window.toast.text.text()
    window.actions.act("retry", item, window.pos())
    qtbot.waitUntil(lambda: not item.busy, timeout=5000)
    assert item.fix == "login"
    assert "ended or has no access" in item.detail()


def test_signing_out_asks_first(make, monkeypatch):  # noqa: F811
    window = make()
    window.sign_in.store.add(_ROW)
    monkeypatch.setattr(sign_in_actions, "ask", lambda *_: False)
    window.sign_in.remove("YouTube")
    assert window.sign_in.store.sites()
    monkeypatch.setattr(sign_in_actions, "ask", lambda *_: True)
    window.sign_in.remove("YouTube")
    assert not window.sign_in.store.sites()


def test_a_file_without_a_sign_in_changes_nothing(qtbot, make, monkeypatch, tmp_path):  # noqa: F811
    window = make()
    path = tmp_path / "cookies.txt"
    path.write_text("hello", encoding="utf-8")
    _choose(monkeypatch, path)
    window.sign_in.from_file()
    qtbot.waitUntil(lambda: not window.sign_in.busy, timeout=5000)
    assert window.sign_in.store.sites() == {}
    assert "No sign-in" in window.toast.text.text()


def test_the_old_cookie_file_setting_moves_into_the_store(qtbot, make, tmp_path):  # noqa: F811
    path = _export(tmp_path)
    window = make(cookieFile=str(path))
    qtbot.waitUntil(lambda: not window.sign_in.busy, timeout=5000)
    assert list(window.sign_in.store.sites()) == ["YouTube"]
    assert window.config.get("cookieFile") == ""
    assert path.is_file()


def test_the_panel_says_which_site_is_signed_in(make):  # noqa: F811
    from PyQt6.QtWidgets import QLabel

    window = make()
    window.sign_in.store.add(_ROW)
    texts = [one.text() for one in SignInSection(window.sign_in, True).findChildren(QLabel)]
    assert "YouTube" in texts
    assert any(text.startswith("Until ") for text in texts)


def test_firefox_sign_ins_are_read_from_a_profile(tmp_path):
    with sqlite3.connect(tmp_path / "cookies.sqlite") as base:
        base.execute("CREATE TABLE moz_cookies (host TEXT, name TEXT, value TEXT, path TEXT, expiry INTEGER, isSecure INTEGER, originAttributes TEXT)")
        base.executemany("INSERT INTO moz_cookies VALUES (?, ?, 'made-up', '/', 4000000000, 1, '')", [
            (".youtube.com", "LOGIN_INFO"), (".mybank.example", "session"),
        ])
        base.execute("PRAGMA user_version = 15")
    base.close()
    text = from_firefox(str(tmp_path))
    assert list(cookie_text.rows_by_site(text)) == ["YouTube"]
    assert "mybank" not in text


def test_the_old_cookie_file_is_tried_again_when_it_could_not_be_read(qtbot, make, tmp_path):  # noqa: F811
    window = make(cookieFile=str(tmp_path / "away.txt"))
    qtbot.waitUntil(lambda: not window.sign_in.busy, timeout=5000)
    assert window.config.get("cookieFile") != ""


def test_a_newer_sign_in_ends_the_wait_for_the_old_file(qtbot, make, monkeypatch, tmp_path):  # noqa: F811
    window = make(cookieFile=str(tmp_path / "away.txt"))
    qtbot.waitUntil(lambda: not window.sign_in.busy, timeout=5000)
    _choose(monkeypatch, _export(tmp_path))
    window.sign_in.from_file()
    qtbot.waitUntil(lambda: not window.sign_in.busy, timeout=5000)
    assert window.config.get("cookieFile") == ""
