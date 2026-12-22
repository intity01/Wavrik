"""File names picked by direct downloads and conversions running at the same time."""

import threading
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.domain import native_convert
from src.domain.models import DownloadResult, JobState
from src.domain.native_convert import fit_preset
from src.domain.native_file import download_file
from src.domain.native_paths import reserve_target, target_path
from src.domain.presets import getPreset

MP3 = getPreset("audio_mp3_320")


def _source(path: Path) -> DownloadResult:
    path.write_bytes(b"clip")
    return DownloadResult(True, JobState.COMPLETED, file_path=path, engine="native")


def test_two_conversions_with_the_same_name_keep_both_songs(tmp_path, monkeypatch):
    both_running = threading.Barrier(2, timeout=10)

    def convert(command, _cancel):
        both_running.wait()  # Neither job has written its song when the other picks a name.
        Path(command[-1]).write_bytes(Path(command[command.index("-i") + 1]).name.encode())
        return True

    monkeypatch.setattr(native_convert, "_run", convert)
    results = {}
    jobs = [
        threading.Thread(target=lambda s=source: results.update({s.file_path.name: fit_preset(s, MP3, "ffmpeg", threading.Event())}))
        for source in (_source(tmp_path / "song.mp4"), _source(tmp_path / "song.mkv"))
    ]
    for job in jobs:
        job.start()
    for job in jobs:
        job.join(20)
    assert {name: result.file_path.read_bytes().decode() for name, result in results.items()} == {
        "song.mp4": "song.mp4", "song.mkv": "song.mkv",
    }
    assert sorted(path.name for path in tmp_path.iterdir()) == ["song (2).mp3", "song.mp3"]


def test_a_conversion_does_not_take_the_name_of_a_running_download(tmp_path, monkeypatch):
    downloading = reserve_target(tmp_path, "https://example.com/song.mp3", "", "mp3")
    monkeypatch.setattr(native_convert, "_run", lambda command, _cancel: bool(Path(command[-1]).write_bytes(b"song")))
    result = fit_preset(_source(tmp_path / "song.mp4"), MP3, "ffmpeg", threading.Event())
    assert downloading.name == "song.mp3" and result.file_path.name == "song (2).mp3"


def test_a_failed_conversion_leaves_no_empty_file(tmp_path, monkeypatch):
    monkeypatch.setattr(native_convert, "_run", lambda _command, _cancel: False)
    result = fit_preset(_source(tmp_path / "song.mp4"), MP3, "ffmpeg", threading.Event())
    assert result.state == JobState.FAILED and not list(tmp_path.iterdir())


@pytest.mark.parametrize("url, header", [
    ("https://example.com/live%22set.mp4", ""),
    ("https://example.com/file", "attachment; filename*=UTF-8''live%22set.mp4"),
])
def test_a_quote_in_the_name_is_replaced(tmp_path, url, header):
    assert target_path(tmp_path, url, header, "mp4").name == "live_set.mp4"
    assert reserve_target(tmp_path, url, header, "mp4").name == "live_set.mp4"


def _serve(url, **_kwargs):
    response = MagicMock(status_code=200, headers={"content-type": "video/mp4", "content-length": "4"})
    response.iter_content.return_value = [b"clip"]
    response.__enter__.return_value = response
    return response


def test_a_song_is_not_numbered_because_of_an_older_clip(tmp_path, monkeypatch):
    (tmp_path / "clip.mp4").write_bytes(b"old")
    monkeypatch.setattr(native_convert, "_run", lambda command, _cancel: bool(Path(command[-1]).write_bytes(b"song")))
    names = []
    for _ in range(2):
        result = download_file(threading.Event(), _serve, "https://example.com/clip.mp4", tmp_path, MP3, None)
        names.append(fit_preset(result, MP3, "ffmpeg", threading.Event()).file_path.name)
    assert names == ["clip.mp3", "clip (2).mp3"]
    assert (tmp_path / "clip.mp4").read_bytes() == b"old" and len(list(tmp_path.iterdir())) == 3
