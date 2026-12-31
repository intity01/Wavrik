"""Results are what they say: the right file, one picture in a stream, tags that can be emptied."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

from src.domain import clip_names
from src.domain.audio_batch import _cleanup_partials
from src.domain.cobalt_downloader import CobaltDownloader
from src.domain.cobalt_models import CobaltResponse, CobaltStatus
from src.domain.download_files import resolve_output
from src.domain.native_manifest import build_command
from src.domain.presets import getPreset
from src.services import audio_tag_probe
from src.services.audio_tagger import AudioMetadata, _ffmpeg_bin, apply_audio_metadata, read_audio_metadata
from src.ui.wavi.items import FileItem
from src.ui.wavi.tags_view import TagsView
from src.ui.wavi.words import t


@pytest.mark.parametrize("with_probe", [True, False], ids=["ffprobe", "as shipped"])
@pytest.mark.parametrize("kind", ["mp3", "m4a", "flac", "opus", "ogg", "wav"])
def test_an_emptied_tag_leaves_the_file_and_an_unread_one_stays(tmp_path: Path, monkeypatch, kind: str, with_probe: bool):
    if not with_probe:  # The app is delivered with ffmpeg only.
        monkeypatch.setattr(audio_tag_probe, "_bin", lambda name: _ffmpeg_bin() if name == "ffmpeg" else None)
    song = tmp_path / f"song.{kind}"
    subprocess.run([_ffmpeg_bin(), "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=1", str(song)], check=True)
    apply_audio_metadata(song, AudioMetadata(title="T", artist="A", album="B"))
    apply_audio_metadata(song, AudioMetadata(title="New", cleared=("artist",)))
    tags = read_audio_metadata(song)
    assert (tags.title, tags.artist, tags.album) == ("New", "", "B")


def test_only_a_field_the_reader_emptied_is_cleared(qtbot):
    view, asked = TagsView(FileItem(title="s", state="ok", path="C:/s.mp3")), []
    qtbot.addWidget(view)
    view.save_asked.connect(asked.append)
    view._save()
    assert asked[-1].cleared == (), "nothing was read yet, so nothing may be erased"
    view.show_tags(AudioMetadata(title="T", artist="A"))
    view.edits["artist"].clear()
    view._save()
    assert asked[-1].cleared == ("artist",) and asked[-1].title == "T"


def test_another_file_in_the_folder_is_never_the_result(tmp_path: Path):
    (tmp_path / "Somebody else.mp4").write_bytes(b"x")
    preset = getPreset("video_mp4_720")
    assert resolve_output(tmp_path, {"title": "My clip"}, preset, time.time()) is None
    (mine := tmp_path / "My clip.mp4").write_bytes(b"x")
    assert resolve_output(tmp_path, {"title": "My clip"}, preset, time.time()) == mine
    assert resolve_output(tmp_path, {"title": "My clip (Remix)"}, preset, time.time()) is None
    (long := tmp_path / f"{'a' * 140} (2).mp4").write_bytes(b"x")
    assert resolve_output(tmp_path, {"title": "a" * 160}, preset, time.time()) == long


def test_a_stream_keeps_one_picture_and_one_sound():
    clip, sound = (build_command("ffmpeg", "https://example.com/master.m3u8", Path(name)) for name in ("a.mp4", "a.m4a"))
    assert "-map" not in clip and "-vn" not in clip and "-sn" in clip
    assert "-vn" in sound


def test_a_stopped_download_can_be_resumed_after_an_all_formats_job(tmp_path: Path):
    stopped, old = tmp_path / "clip.m4a.part", tmp_path / "old.m4a.part"
    for path, age in ((stopped, 3600), (old, 30 * 24 * 3600)):
        path.write_bytes(b"x")
        os.utime(path, (time.time() - age,) * 2)
    _cleanup_partials(tmp_path, "m4a")
    assert stopped.exists() and not old.exists()


def test_a_name_windows_refuses_does_not_lose_the_download(tmp_path: Path, monkeypatch):
    (source := tmp_path / "clip.key.mp4").write_bytes(b"x")

    def refuse(*_args, **_kwargs):
        raise OSError("name too long")

    monkeypatch.setattr(clip_names, "claim", refuse)
    assert clip_names._move_to_free_name(source, "clip.mp4") == source and source.is_file()


def test_a_row_says_when_some_file_types_are_missing():
    assert FileItem(title="s", state="ok", path="a.mp3", error="Some formats failed: flac").detail() == t("row.partly")


def test_an_empty_list_or_a_title_of_signs_never_takes_another_file(tmp_path: Path):
    (tmp_path / "Somebody else.mp4").write_bytes(b"x")
    preset = getPreset("video_mp4_720")
    assert resolve_output(tmp_path, {"entries": []}, preset, time.time()) is None
    assert resolve_output(tmp_path, {"title": "★★"}, preset, time.time()) is None
    (mine := tmp_path / "★★.mp4").write_bytes(b"x")
    assert resolve_output(tmp_path, {"title": "★★"}, preset, time.time()) == mine


def test_two_cobalt_jobs_with_one_name_get_two_files(tmp_path: Path):
    answer = CobaltResponse(CobaltStatus.TUNNEL, url="https://example.com/a", filename="same.mp4")
    preset = getPreset("video_mp4_720")
    first, second = (CobaltDownloader._target(answer, None, tmp_path, preset) for _ in range(2))
    assert first != second
