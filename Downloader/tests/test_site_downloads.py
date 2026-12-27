"""Options that once stopped whole sites, checked with the real engine."""

from __future__ import annotations

import pytest
import yt_dlp
from yt_dlp.utils import RetryManager

from src.domain.presets import getPreset
from src.domain.yt_options import YtDownloadSettings, buildOptions


def _options(folder, key: str) -> dict:
    return buildOptions(folder, getPreset(key), lambda _d: None, YtDownloadSettings(sleep_interval=0))


def test_a_broken_connection_is_tried_again(tmp_path):
    """yt-dlp calls the waiting time by name. The wrong name turned every retry into a failure."""
    waits, tries = _options(tmp_path, "video_mp4_1080")["retry_sleep_functions"], []
    for kind in ("http", "fragment", "extractor", "file_access"):
        for retry in RetryManager(2, lambda e, n, r, k=kind: RetryManager.report_retry(
                e, n, r, sleep_func=waits[k], info=str, warn=str)):
            tries.append(kind)
            if len(tries) % 2:
                retry.error = OSError("reset")
    assert len(tries) == 8


def test_parts_are_asked_for_whole(tmp_path):
    """A chunk size of our own made Pinterest's clips fail with "Conflicting range"."""
    assert "http_chunk_size" not in _options(tmp_path, "video_mp4_1080")


UPRIGHT = [(360, 640), (486, 864), (720, 1280), (1080, 1920), (1440, 2560)]


@pytest.mark.parametrize(("key", "turned", "side"), [
    ("video_mp4_1080", False, 1080), ("video_mp4_1080", True, 1080), ("video_mp4_720", False, 720),
    ("video_mp4_480", True, 360), ("video_mp4_best", False, 1440), ("video_webm_1080", False, 1080),
])
def test_quality_is_the_shorter_side(tmp_path, key, turned, side):
    ext = getPreset(key).container
    sizes = [(h, w) if turned else (w, h) for w, h in UPRIGHT]
    clips = [{"format_id": f"v{w}", "url": "https://e.com/v", "ext": ext, "width": w, "height": h, "vcodec": "vp9", "acodec": "none"} for w, h in sizes]
    sound = {"format_id": "a", "url": "https://e.com/a", "ext": "webm" if ext == "webm" else "m4a", "vcodec": "none", "acodec": "opus"}
    with yt_dlp.YoutubeDL(_options(tmp_path, key)) as ydl:
        info = ydl.process_ie_result({"id": "1", "title": "t", "extractor": "x", "formats": [sound, *clips]}, download=False)
    assert min(info["width"], info["height"]) == side
    assert "+a" in info["format_id"]
