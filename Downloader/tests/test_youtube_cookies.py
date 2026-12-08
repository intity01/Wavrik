"""Optional sign-in cookies: browser profile or cookies.txt, off by default."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.domain.models import DownloadPreset, MediaType
from src.domain.utils import friendly_error
from src.domain.yt_cookies import cookie_source
from src.domain.yt_options import YtDownloadSettings, buildOptions, metadataOptions

PRESET = DownloadPreset("audio_mp3_128", "Audio", MediaType.AUDIO, "mp3", audio_bitrate="128")


def _opts(tmp_path: Path, **cfg) -> dict:
    settings = YtDownloadSettings.from_config(cfg)
    return buildOptions(tmp_path / "out", PRESET, lambda _d: None, settings)


@pytest.mark.parametrize("cfg, expected", [
    ({}, "off"),
    ({"cookieSource": ""}, "off"),
    ({"cookieSource": "", "cookieFile": "C:/c.txt"}, "file"),  # settings from before this option
    ({"cookieSource": "firefox", "cookieFile": "C:/c.txt"}, "firefox"),
    ({"cookieSource": "off", "cookieFile": "C:/c.txt"}, "off"),
    ({"cookieSource": "safari-evil"}, "off"),
])
def test_cookie_source_defaults_and_migration(cfg, expected):
    assert cookie_source(cfg) == expected


def test_default_uses_no_cookies(tmp_path):
    opts = _opts(tmp_path)
    assert "cookiesfrombrowser" not in opts and "cookiefile" not in opts


def test_browser_source_passes_browser_to_yt_dlp(tmp_path):
    cookie = tmp_path / "c.txt"
    cookie.write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")
    opts = _opts(tmp_path, cookieSource="firefox", cookieFile=str(cookie))
    assert opts["cookiesfrombrowser"] == ("firefox",)
    assert "cookiefile" not in opts


def test_file_source_uses_existing_file_only(tmp_path):
    cookie = tmp_path / "c.txt"
    cookie.write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")
    assert _opts(tmp_path, cookieSource="file", cookieFile=str(cookie))["cookiefile"] == str(cookie)
    assert "cookiefile" not in _opts(tmp_path, cookieSource="file", cookieFile=str(tmp_path / "missing.txt"))
    assert "cookiefile" not in _opts(tmp_path, cookieSource="off", cookieFile=str(cookie))


def test_metadata_lookup_uses_the_same_browser():
    assert metadataOptions("", cookie_browser="edge")["cookiesfrombrowser"] == ("edge",)
    assert "cookiesfrombrowser" not in metadataOptions("", cookie_browser="nope")


def test_cookie_read_failure_has_actionable_message():
    msg = friendly_error("ERROR: Could not copy Chrome cookie database. See https://...")
    assert "cookies.txt" in msg


def test_settings_card_saves_source_and_shows_file_row(qtbot, config):
    from unittest.mock import MagicMock

    from src.ui.pages.settings_page import SettingsInterface

    updater = MagicMock()
    updater.getCurrentVersion.return_value = "2.3.0"
    page = SettingsInterface(config, updater)
    qtbot.addWidget(page)
    assert page.cookieCombo.currentData() == "off"
    assert page.cookieFileBtn.isHidden()
    page.cookieCombo.setCurrentIndex(page.cookieCombo.findData("firefox"))
    assert config.get("cookieSource") == "firefox"
    page.cookieCombo.setCurrentIndex(page.cookieCombo.findData("file"))
    assert not page.cookieFileBtn.isHidden()
    page.setLanguage("th")
    assert page.cookieCombo.itemText(0) == "ปิด (ไม่ล็อกอิน)"
