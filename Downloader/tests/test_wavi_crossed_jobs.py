"""Two things at once in the window never mix up their files, their rows or their history."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from src.domain.models import DownloadResult, JobState
from src.services.audio_tagger import AudioMetadata
from src.services.history_manager import HistoryManager
from src.ui.wavi import tag_file
from src.ui.wavi.controls import ValueMenu
from src.ui.wavi.items import FileItem, from_history
from tests.conftest import FakeDownloader
from tests.test_wavi_window import _load, make  # noqa: F401


def _song(folder: Path, name: str) -> str:
    (path := folder / name).write_bytes(b"x" * 100)
    return path.as_posix()  # Qt hands over dropped files with forward slashes.


def test_a_dropped_file_opens_and_is_not_added_twice(make, tmp_path):  # noqa: F811
    window, path = make(), _song(tmp_path, "one.mp3")
    window.actions.add_files([path])
    window.actions.add_files([path])
    assert [item.title for item in window.model.items] == ["one"]
    assert window.control.item is window.model.items[0]


@pytest.fixture
def two(make, tmp_path, monkeypatch):  # noqa: F811
    """Two songs, and tag jobs that only end when the test lets them."""
    window, gate = make(), threading.Event()
    window.actions.add_files([_song(tmp_path, "a.mp3"), _song(tmp_path, "b.mp3")])

    def read(path):
        gate.wait(5)
        return AudioMetadata(title=Path(path).stem.upper())

    monkeypatch.setattr(tag_file, "read_audio_metadata", read)
    monkeypatch.setattr(tag_file, "apply_audio_metadata", lambda *_args: gate.wait(5))
    rows = {item.title: item for item in window.model.items}
    yield window, gate, rows["a"], rows["b"]
    gate.set()


def test_tags_of_one_song_never_show_on_another(qtbot, two):
    window, gate, first, second = two
    for item in (first, second):
        window.control.open_file(item)
        window.control.open_tags()
    gate.set()
    qtbot.waitUntil(lambda: window.control.widget.edits["title"].text() != "", timeout=4000)
    assert window.control.widget.edits["title"].text() == "B"


def test_a_save_that_ends_later_changes_its_own_row(qtbot, two):
    window, gate, first, second = two
    window.control.open_file(first)
    window.control.open_tags()
    window.control.save_tags(AudioMetadata(title="New"))
    window.control.open_file(second)
    window.control.open_tags()
    gate.set()
    qtbot.waitUntil(lambda: first.title == "New", timeout=4000)
    assert second.title == "b" and window.control.view == "tags"
    assert {row.title for row in from_history(HistoryManager(window.config).getHistory(10))} == {"New", "b"}


def test_removing_a_chosen_file_updates_the_panel(make, tmp_path):  # noqa: F811
    window = make()
    window.actions.add_files([_song(tmp_path, name) for name in ("a.mp3", "b.mp4", "c.mp4")])
    window.control.open_many(list(window.model.items))
    before = window.control.widget
    window.actions.remove(next(item for item in window.model.items if item.sound))
    assert window.control.widget is not before
    window.control.open_tool("pitch")  # No sound file is left, so there is nothing to change.
    assert window.control.view == "many"


def test_a_removed_file_does_not_come_back_with_its_key(qtbot, make):  # noqa: F811
    window = make()
    row = _load(qtbot, window)
    qtbot.waitUntil(lambda: not window.reader._running, timeout=4000)
    window.reader._running[row.path] = (row, None, window.reader)
    window.reader.deleteLater = lambda: None
    window.actions.remove(row)
    window.reader._read(row.path, {"key": "A minor", "bpm": 120.0})
    assert from_history(HistoryManager(window.config).getHistory(10)) == []


def test_a_menu_shows_the_value_that_was_picked(qtbot):
    menu, seen = ValueMenu("Downloads at once", [(1, "One"), (2, "Two")], 1), []
    qtbot.addWidget(menu)
    menu.picked.connect(seen.append)
    menu._pick(2)
    assert menu.text() == "Two" and menu._current == 2 and seen == [2]
    assert menu.accessibleName() == "Downloads at once Two"


class _SlowToStop(FakeDownloader):
    """Needs a moment to stop, like yt-dlp. Counts how many run at the same time."""

    running, most = 0, 0

    def __init__(self):
        super().__init__()
        self._stop = threading.Event()

    def newSession(self):
        return _SlowToStop()

    def cancelDownload(self) -> None:
        self._stop.set()

    def download(self, url, output_dir, preset, progress_callback=None, engine="auto"):
        kind = _SlowToStop
        kind.running += 1
        kind.most = max(kind.most, kind.running)
        progress_callback({"status": "downloading", "percent": 5, "speed": "", "eta": ""})
        stopped = self._stop.wait(0.6)
        threading.Event().wait(0.3)
        kind.running -= 1
        if stopped:
            return DownloadResult(False, JobState.CANCELLED)
        (path := output_dir / "clip.mp4").write_bytes(b"x")
        return DownloadResult(True, JobState.COMPLETED, file_path=path)


@pytest.fixture
def slow(make):  # noqa: F811
    _SlowToStop.running = _SlowToStop.most = 0
    window = make(_SlowToStop(), maxConcurrentDownloads=2)

    def add() -> FileItem:
        row = FileItem(title="one", url="https://example.com/one", state="queue", preset="video_mp4_720")
        window.model.add([row])
        window.downloads.start(row)
        return row

    return window, add


def test_resume_waits_until_the_stopped_try_has_let_go(qtbot, slow):
    window, add = slow
    row = add()
    qtbot.waitUntil(lambda: row.state == "load", timeout=4000)
    window.downloads.stop(row)
    window.downloads.start(row)
    assert row.state == "queue"
    qtbot.waitUntil(lambda: row.state == "ok", timeout=6000)
    assert _SlowToStop.most == 1
    assert [item.state for item in from_history(window.downloads.history.getHistory(10))] == ["ok"]


def test_the_same_link_twice_runs_one_after_the_other(qtbot, slow):
    _window, add = slow
    rows = [add(), add()]
    qtbot.waitUntil(lambda: all(row.state == "ok" for row in rows), timeout=6000)
    assert _SlowToStop.most == 1


def test_a_link_that_waits_for_its_twin_can_be_stopped_and_kept(qtbot, slow):
    window, add = slow
    first, second = add(), add()
    window.downloads.stop(second)
    assert second.state == "stop" and second.entry["status"] == "cancelled"
    third = add()
    window.cleanup()
    assert third.entry["status"] == "cancelled" and first.state in {"queue", "load"}


def test_a_save_that_fails_for_another_file_is_still_told(qtbot, two, monkeypatch):
    window, gate, first, second = two

    def refuse(*_args):
        gate.wait(5)
        raise PermissionError

    monkeypatch.setattr(tag_file, "apply_audio_metadata", refuse)
    window.control.open_file(first)
    window.control.open_tags()
    window.control.save_tags(AudioMetadata(title="New"))
    window.control.open_file(second)
    gate.set()
    qtbot.waitUntil(lambda: "Could not save" in window.toast.text.text(), timeout=4000)
    assert (first.title, second.title, window.control.view) == ("a", "b", "file")


def test_a_removed_sound_is_let_go_after_listening(make, tmp_path):  # noqa: F811
    window = make()
    window.actions.add_files([_song(tmp_path, name) for name in ("a.mp3", "b.mp4", "c.mp4")])
    song = next(item for item in window.model.items if item.sound)
    control = window.control
    control.open_file(next(item for item in window.model.items if not item.sound))
    control.open_many(list(window.model.items))
    control.open_tool("pitch")
    control.player.load(song.path)  # What the end of a sample does.
    control.release(song)
    assert not control.player.holds(song.path)
