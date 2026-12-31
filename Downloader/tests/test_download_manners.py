"""How downloads treat sites, the log and the reader: pauses, private links and clear causes."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.core.logger import Logger
from src.core.private_text import hide_links
from src.domain import site_pace
from src.domain.presets import getPreset
from src.domain.utils import friendly_error
from src.domain.yt_options import YtDownloadSettings, buildOptions
from src.ui.wavi.words import problem_name


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(site_pace, "_starts", {})


def test_a_few_clips_start_at_once_and_a_long_row_is_spread_out():
    busy = [site_pace.is_busy(f"https://www.youtube.com/watch?v={n}", now=n) for n in range(5)]
    assert busy == [False, False, False, True, True]
    assert not site_pace.is_busy("https://vimeo.com/1", now=5), "another site has its own count"
    assert not site_pace.is_busy("https://m.youtube.com/watch?v=9", now=500)


def test_one_clip_in_every_file_type_counts_once():
    assert not any(site_pace.is_busy("https://www.youtube.com/watch?v=1", now=n) for n in range(8))


@pytest.mark.parametrize("spread_out", [True, False])
def test_pauses_only_when_downloads_are_spread_out(tmp_path: Path, spread_out: bool):
    settings = YtDownloadSettings(spread_out=spread_out)
    options = buildOptions(tmp_path, getPreset("audio_best"), lambda _d: None, settings)
    assert ("sleep_interval" in options) is spread_out
    assert ("sleep_interval_requests" in options) is spread_out


def test_a_picture_is_converted_and_the_sound_is_still_made(tmp_path: Path):
    settings = YtDownloadSettings(download_thumbnail=True, thumbnail_format="jpg")
    options = buildOptions(tmp_path, getPreset("audio_wav_lossless"), lambda _d: None, settings)
    assert [one["key"] for one in options["postprocessors"]] == ["FFmpegExtractAudio", "FFmpegThumbnailsConvertor"]
    assert not (tmp_path / "thumbnails").exists()


def test_the_log_never_holds_a_link(tmp_path: Path):
    logger = Logger(tmp_path / "logs")
    try:
        raise ValueError("Unsupported URL: https://me:pw@example.com/private/page?token=SECRET#part")
    except ValueError:
        logger.error("ERROR: [generic] page?token=SECRET: HTTP Error 404: Not Found", exc_info=True)
    text = logger.logFile.read_text(encoding="utf-8")
    assert "SECRET" not in text and "private" not in text and "me:pw" not in text
    assert "https://example.com/" in text and "[generic]" in text and "HTTP Error 404" in text


@pytest.mark.parametrize("text", [
    "https://site.com/watch(1)/SECRET", "https://site.com/x?a=(1)&token=SECRET", "https://user:p@SECRET@site.com/clip",
    "HTTPSConnectionPool(host='site.com', port=443): Max retries exceeded with url: /reel/SECRET/ (Caused by x)",
    "WARNING: [youtube] SECRET: slow", "ERROR: [generic] https://site.com/SECRET: msg",
])
def test_no_form_of_a_link_gets_through(text: str):
    hidden = hide_links(text)
    assert "SECRET" not in hidden and ("site.com" in hidden or "youtube" in hidden)


def test_a_missing_tool_is_not_told_as_a_missing_clip():
    assert "FFmpeg" in friendly_error("ffmpeg is not available")


def test_text_without_a_link_stays_as_it_is():
    text = 'File "C:\\app\\main.py", line 3, in run\nValueError: what is this? x = 1'
    assert hide_links(text) == text


@pytest.mark.parametrize(("message", "cause"), [
    ("[youtube] abc: This video is unavailable", "gone"),
    ("Video unavailable. This video has been removed by the uploader", "gone"),
    ("Unable to download webpage: HTTP Error 404: Not Found", "gone"),
    ("The uploader has not made this video available in your country", "region"),
    ("This live event will begin in 3 hours", "later"),
    ("Premieres in 2 hours", "later"),
    ("Unable to download webpage: [Errno 11001] getaddrinfo failed", "reach"),
    ("Video unavailable. This video is private", "login"),
    ("This video is age restricted", "login"),
    ("[WinError 112] There is not enough space on the disk", "disk"),
    ("[WinError 112] : 'C:\\\\Private\\\\login 403.mp4'", "disk"),
    ("This video is not available", "gone"),
    ("There is no video in this post; please report this issue on https://github.com/yt-dlp", "none"),
    ("[WinError 32] The process cannot access the file because it is being used by another process", "in.use"),
    ("No video could be found in this tweet", "none"),
    ("Requested format is not available", "format"),
    ("This video is unavailable. Error code: 152 - 18", "changed"),
])
def test_the_reader_is_told_the_real_cause(message: str, cause: str):
    assert problem_name(friendly_error("ERROR: " + message)) == cause
    assert problem_name("Could not read this URL. " + friendly_error("ERROR: " + message)) == cause
