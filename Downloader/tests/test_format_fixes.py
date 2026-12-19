"""Formats that used to fail or give the wrong kind of file."""

import subprocess
import threading

import pytest

from src.domain.cobalt_security import cobalt_ready
from src.domain.download_files import metadata
from src.domain.models import DownloadResult, JobState
from src.domain.native_convert import fit_preset
from src.domain.native_downloader import _ffmpeg_executable
from src.domain.presets import getPreset
from src.domain.yt_format import apply_preset_options, format_selector

FFMPEG = _ffmpeg_executable()
needs_ffmpeg = pytest.mark.skipif(not FFMPEG, reason="FFmpeg is not installed")


def _make(path, *options):
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", *options, str(path)], check=True)
    return DownloadResult(True, JobState.COMPLETED, file_path=path, engine="native")


def test_webm_prefers_webm_parts_and_falls_back_to_mkv():
    options = {}
    apply_preset_options(options, getPreset("video_webm_1080"))
    assert options["merge_output_format"] == "webm/mkv"
    assert format_selector(getPreset("video_webm_1080")).startswith("bestvideo[ext=webm][height<=1080]+bestaudio[ext=webm]/")


@pytest.mark.parametrize("key, level", [("audio_vorbis_256", "2"), ("audio_vorbis_128", "6"), ("audio_opus_256", "256")])
def test_vorbis_uses_quality_levels_so_mono_sound_works(key, level):
    options = {}
    apply_preset_options(options, getPreset(key))
    assert options["postprocessors"][0]["preferredquality"] == level


@needs_ffmpeg
@pytest.mark.parametrize("key, suffix", [("audio_mp3_320", ".mp3"), ("audio_vorbis_256", ".ogg"), ("audio_best", ".mka")])
def test_a_direct_clip_link_gives_sound_when_sound_is_picked(tmp_path, key, suffix):
    clip = _make(tmp_path / "clip.mp4", "-f", "lavfi", "-i", "testsrc=s=64x64:d=1", "-f", "lavfi", "-i", "sine=d=1", "-ac", "1")
    result = fit_preset(clip, getPreset(key), FFMPEG, threading.Event())
    assert result.success and result.file_path.suffix == suffix
    assert not (tmp_path / "clip.mp4").exists()


@needs_ffmpeg
def test_a_silent_clip_is_reported_instead_of_saved(tmp_path):
    clip = _make(tmp_path / "clip.mp4", "-f", "lavfi", "-i", "testsrc=s=64x64:d=1")
    result = fit_preset(clip, getPreset("audio_mp3_320"), FFMPEG, threading.Event())
    assert result.state == JobState.FAILED and "no sound" in result.error
    assert not list(tmp_path.glob("*.mp3"))


def test_a_file_that_already_fits_is_left_alone(tmp_path):
    song = DownloadResult(True, JobState.COMPLETED, file_path=tmp_path / "song.mp3")
    assert fit_preset(song, getPreset("audio_mp3_320"), "ffmpeg", threading.Event()) is song
    assert fit_preset(song, getPreset("video_mp4_720"), "ffmpeg", threading.Event()) is song


@pytest.mark.parametrize("settings, ready", [
    ({}, False), ({"cobaltEnabled": True}, False), ({"cobaltEnabled": True, "cobaltApiKey": "k"}, True),
    ({"cobaltEnabled": True, "cobaltUrl": "https://my.server/"}, True), ({"cobaltUrl": "https://my.server/"}, False),
])
def test_cobalt_runs_only_when_it_can_answer(settings, ready):
    assert cobalt_ready(settings) is ready


def test_metadata_tells_sound_from_clips():
    assert metadata({"formats": [{"vcodec": "none", "ext": "mp3"}]})["kind"] == "audio"
    clip = metadata({"formats": [{"vcodec": "none"}, {"vcodec": "avc1", "height": 720}, {"vcodec": "vp9", "height": 1080}]})
    assert (clip["kind"], clip["height"]) == ("video", 1080)
