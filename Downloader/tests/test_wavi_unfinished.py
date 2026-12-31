"""Links that were not downloaded yet, and files that went away, are still told right after a restart."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from src.domain.models import DownloadResult, JobState
from src.services.history_manager import HistoryManager
from src.ui.wavi.inspector import LinkMeta
from src.ui.wavi.items import from_history
from src.ui.wavi.words import t
from tests.conftest import FakeDownloader
from tests.test_wavi_window import _load, make  # noqa: F401

_SITE = "https://example.com/"


class _Slow(FakeDownloader):
    """Runs until it is stopped."""

    def __init__(self):
        super().__init__()
        self._stop = threading.Event()

    def newSession(self):
        return _Slow()

    def cancelDownload(self) -> None:
        self._stop.set()

    def inspect(self, url: str) -> dict:
        self._stop.wait(1.5)
        return super().inspect(url)

    def download(self, url, output_dir, preset, progress_callback=None, engine="auto"):
        progress_callback({"status": "downloading", "percent": 5, "speed": "", "eta": ""})
        self._stop.wait(8)
        return DownloadResult(False, JobState.CANCELLED)


class _Offline(FakeDownloader):
    def newSession(self):
        return _Offline()

    def inspect(self, url: str) -> dict:
        raise OSError("[Errno 11001] getaddrinfo failed")


def _start(window, name: str, preset: str = "video_mp4_720", read: bool = True):
    meta = LinkMeta(title=name) if read else None
    row = window.downloads.create((_SITE + name, "example.com", name), meta, preset)[0]
    window.model.add([row])
    window.downloads.start(row)
    return row


def _next_run(window) -> list[tuple[str, str]]:
    return [(row.title, row.state) for row in from_history(HistoryManager(window.config).getHistory(1000))]


def test_links_in_the_queue_are_there_after_a_restart(qtbot, make):  # noqa: F811
    window = make(_Slow(), maxConcurrentDownloads=1)
    rows = [_start(window, name) for name in ("one", "two", "three")]
    unread = _start(window, "four", read=False)
    qtbot.waitUntil(lambda: rows[0].state == "load", timeout=4000)
    window.cleanup()
    assert sorted(_next_run(window)) == [("four", "stop"), ("one", "stop"), ("three", "stop"), ("two", "stop")]
    kept = {row.title: row for row in from_history(window.downloads.history.getHistory(1000))}
    assert kept["four"].unread and not kept["two"].unread, "an unread link must be read before it is downloaded"
    assert unread.preset == kept["four"].preset == "video_mp4_720"


def test_a_link_that_could_not_be_read_is_there_after_a_restart(qtbot, make):  # noqa: F811
    window = make(_Offline())
    row = _start(window, "one", read=False)
    qtbot.waitUntil(lambda: row.state == "fail", timeout=4000)
    assert row.detail() == t("fail.reach")
    assert _next_run(window) == [("one", "fail")]
    window.actions.remove(row)
    assert _next_run(window) == []
    window.actions.undo()
    assert _next_run(window) == [("one", "fail")]


def test_one_link_as_two_file_types_keeps_both_rows(qtbot, make):  # noqa: F811
    window = make(_Slow(), maxConcurrentDownloads=1)
    _start(window, "one", "video_mp4_720")
    _start(window, "one", "audio_wav_lossless")
    window.cleanup()
    assert len(_next_run(window)) == 2


def test_a_history_that_cannot_be_saved_does_not_stop_a_download(qtbot, make, monkeypatch):  # noqa: F811
    window, done = make(), []
    window.downloads.finished.connect(done.append)

    def refuse(_payload):
        raise PermissionError("locked")

    monkeypatch.setattr(window.downloads.history._store, "write", refuse)
    row = _start(window, "one")
    qtbot.waitUntil(lambda: done == [row], timeout=4000)
    assert row.state == "ok" and row.entry


@pytest.fixture
def lost(qtbot, make):  # noqa: F811
    window = make()
    row = _load(qtbot, window)
    Path(row.path).unlink()
    window.missing.look()
    qtbot.waitUntil(lambda: row.gone, timeout=4000)
    return window, row


def test_a_file_that_went_away_is_told_and_can_be_fetched_again(qtbot, lost):
    window, row = lost
    assert row.detail() == t("row.gone") and row.lost
    window.actions.act("retry", row, None)
    qtbot.waitUntil(lambda: row.state == "ok", timeout=4000)
    assert Path(row.path).is_file() and not row.gone
    assert _next_run(window) == [(row.title, "ok")]


def test_a_file_that_came_back_is_a_normal_row_again(qtbot, lost):
    window, row = lost
    Path(row.path).write_bytes(b"test")
    window.missing.look()
    qtbot.waitUntil(lambda: not row.gone, timeout=4000)
    assert row.detail() != t("row.gone")


def test_clearing_the_same_link_does_not_leave_its_row_stuck(qtbot, make):  # noqa: F811
    window = make(_Slow())
    row = _start(window, "one", read=False)
    window.flow.take(_SITE + "one")
    window.flow.clear()
    window.inspector._settle(_SITE + "one", LinkMeta(title="One"))
    assert row.title == "One" and row.state in {"queue", "load"}


def test_taking_back_a_list_stops_every_clip_in_it(qtbot, make):  # noqa: F811
    window = make(_Slow(), maxConcurrentDownloads=1)
    window.flow.take(_SITE + "list")
    window.flow.go()
    entries = [{"title": name, "url": _SITE + name, "duration": 1, "thumbnail": ""} for name in "abc"]
    window.inspector._settle(_SITE + "list", LinkMeta(title="List", count=3, entries=entries))
    assert len(window.model.items) == 3
    window.list.take_back.run()
    assert not window.model.items
    qtbot.waitUntil(lambda: not window.downloads._jobs, timeout=4000)
    assert _next_run(window) == []


def test_a_folder_that_cannot_be_used_is_told_after_a_restart(qtbot, make, monkeypatch):  # noqa: F811
    window = make()
    monkeypatch.setattr("src.ui.wavi.downloads.save_folder", lambda *_: None)
    row = _start(window, "one")
    assert row.state == "fail" and _next_run(window) == [("one", "fail")]
