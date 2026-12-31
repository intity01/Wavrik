"""What was removed, renamed or taken back stays so after the app is closed and opened again."""

from __future__ import annotations

import threading

import pytest

from src.domain.models import DownloadResult, JobState
from src.services.history_manager import HistoryManager
from src.ui.wavi.panel_tools import PanelTools
from tests.conftest import FakeDownloader
from tests.test_wavi_unfinished import _Slow, _next_run, _start
from tests.test_wavi_window import _load, make  # noqa: F401


@pytest.fixture
def opened(qtbot, make):  # noqa: F811
    """A window that finds one finished file in its history."""
    _load(qtbot, make())
    window = make()
    return window, window.model.items[0]


def test_a_row_from_last_time_can_be_removed_for_good(opened):
    window, row = opened
    window.actions.remove(row)
    assert _next_run(window) == []
    window.actions.undo()
    assert _next_run(window) == [(row.title, "ok")]


def test_a_new_name_of_a_row_from_last_time_is_kept(opened):
    window, row = opened
    window.control.item, window.control._saving = row, {row.path: row}
    PanelTools._tags_saved(window.control, row.path, type("Values", (), {"title": "New", "cover_path": ""}))
    assert _next_run(window) == [("New", "ok")]


def test_download_again_takes_the_place_of_the_lost_file(opened):
    window, row = opened
    row.gone = True
    window.downloads.config.update(downloadPath="Z:/not/here")
    window.actions.act("retry", row, window.pos())
    assert len(_next_run(window)) == 1


class _Stubborn(_Slow):
    """Takes longer to stop than the app waits when it closes."""

    let_go = threading.Event()

    def newSession(self):
        return _Stubborn()

    def download(self, url, output_dir, preset, progress_callback=None, engine="auto"):
        progress_callback({"status": "downloading", "percent": 5, "speed": "", "eta": ""})
        self.let_go.wait(8)
        return DownloadResult(False, JobState.CANCELLED)


@pytest.mark.parametrize("removed", [False, True])
def test_a_slow_stop_at_the_end_is_recorded_once_or_not_at_all(qtbot, make, monkeypatch, removed):  # noqa: F811
    _Stubborn.let_go.clear()
    window = make(_Stubborn())
    row = _start(window, "one")
    qtbot.waitUntil(lambda: row.state == "load", timeout=4000)
    if removed:
        window.actions.remove(row)
    pool = window.downloads._pool
    monkeypatch.setattr(pool, "waitForDone", lambda _ms: False)
    window.cleanup()
    monkeypatch.undo()
    _Stubborn.let_go.set()
    assert pool.waitForDone(4000)
    records = HistoryManager(window.config).getHistory(10)
    assert [entry["status"] for entry in records] == ([] if removed else ["cancelled"])


def test_a_row_removed_while_loading_is_kept_after_undo(qtbot, make):  # noqa: F811
    window = make(_Slow())
    row = _start(window, "one")
    qtbot.waitUntil(lambda: row.state == "load", timeout=4000)
    window.actions.remove(row)
    qtbot.waitUntil(lambda: not window.downloads._jobs, timeout=4000)
    window.actions.undo()
    assert _next_run(window) == [("one", "stop")]


def test_redo_stops_a_row_that_was_started_again(qtbot, make):  # noqa: F811
    window = make(_Slow())
    row = _start(window, "one")
    window.downloads.stop(row)
    window.actions.remove(row)
    window.actions.undo()
    window.downloads.start(row)
    window.actions.redo()
    assert row.state == "stop" and row not in window.model.items


def test_two_file_types_that_stop_together_keep_their_own_records(qtbot, make):  # noqa: F811
    window = make(_Slow(), maxConcurrentDownloads=2)
    rows = [_start(window, "one", kind) for kind in ("video_mp4_720", "audio_mp3_320")]
    qtbot.waitUntil(lambda: all(row.state == "load" for row in rows), timeout=4000)
    for row in rows:
        window.downloads.stop(row)
    window.downloads._pool.waitForDone(4000)  # Both have written their record before the window hears of either.
    qtbot.waitUntil(lambda: not window.downloads._jobs, timeout=4000)
    assert rows[0].entry is not rows[1].entry
    assert [row.entry["mediaType"] for row in rows] == ["video", "audio"]


class _FailsFirst(FakeDownloader):
    """The first read ends in an error, but only after the second one began."""

    calls, gate = 0, threading.Event()

    def newSession(self):
        return self

    def inspect(self, url: str) -> dict:
        _FailsFirst.calls += 1
        if _FailsFirst.calls == 1:
            self.gate.wait(4)
            raise OSError("old")
        self.gate.set()
        threading.Event().wait(0.4)
        return super().inspect(url)


def test_a_dropped_read_never_fails_the_next_one(qtbot, make):  # noqa: F811
    window, url = make(_FailsFirst()), "https://example.com/one"
    told = []
    window.inspector.failed.connect(lambda *_: told.append("failed"))
    window.inspector.ready.connect(lambda *_: told.append("ready"))
    window.inspector.read(url)
    qtbot.waitUntil(lambda: _FailsFirst.calls == 1, timeout=4000)
    window.inspector.cancel(url)
    window.inspector.read(url, hold=True)
    qtbot.waitUntil(lambda: bool(told), timeout=4000)
    assert told == ["ready"]


def test_a_late_look_at_the_disk_does_not_mark_a_new_file(opened):
    window, row = opened
    window.missing.look()
    window.missing._pool.waitForDone(2000)
    row.entry = dict(row.entry)  # The file was downloaded again before the answer came.
    window.missing._mark({row.path})
    assert not row.gone


def test_a_new_file_that_went_away_is_no_longer_shown_as_new(opened):
    window, row = opened
    row.is_new = True
    window.missing._seen = {id(row): row.entry}
    window.missing._mark({row.path})
    assert row.gone and not row.is_new


def test_a_look_asked_for_during_another_one_is_not_lost(opened, monkeypatch):
    window, _row = opened
    looks = []
    monkeypatch.setattr(window.missing._pool, "start", looks.append)
    window.missing._busy = False
    window.missing.look()
    window.missing.look()
    window.missing._mark(set())
    assert len(looks) == 2


def test_download_again_closes_the_panel_of_the_lost_file(opened):
    window, row = opened
    window.control.open_file(row)
    row.gone = True
    window.actions.act("retry", row, window.pos())
    assert window.control.view == ""




def test_resume_pressed_in_two_places_starts_one_download(qtbot, make):  # noqa: F811
    window = make(_Slow())
    row = _start(window, "one")
    window.downloads.stop(row)
    window.downloads.start(row)
    job = window.downloads._jobs[id(row)]
    window.downloads.start(row)
    assert window.downloads._jobs[id(row)] is job and not job.replaced
    unread = _start(window, "two", read=False)
    window.downloads.start(unread)
    assert len(window.downloads._reading[unread.url]) == 1


def test_stop_resume_and_remove_leave_nothing_behind(qtbot, make):  # noqa: F811
    _Stubborn.let_go.clear()
    window = make(_Stubborn())
    row = _start(window, "one")
    qtbot.waitUntil(lambda: row.state == "load", timeout=4000)
    window.downloads.stop(row)
    window.downloads.start(row)
    window.actions.remove(row)
    _Stubborn.let_go.set()
    qtbot.waitUntil(lambda: not window.downloads._turns._begun, timeout=4000)
    assert _next_run(window) == []


def test_a_folder_error_is_not_covered_by_the_try_before_it(qtbot, make, monkeypatch):  # noqa: F811
    _Stubborn.let_go.clear()
    window = make(_Stubborn())
    row = _start(window, "one")
    qtbot.waitUntil(lambda: row.state == "load", timeout=4000)
    window.downloads.stop(row)
    monkeypatch.setattr("src.ui.wavi.downloads.save_folder", lambda *_: None)
    window.downloads.start(row)
    _Stubborn.let_go.set()
    qtbot.waitUntil(lambda: not window.downloads._turns._begun, timeout=4000)
    assert row.state == "fail" and _next_run(window) == [("one", "fail")]


def test_taking_back_a_second_try_keeps_the_stopped_row(qtbot, make):  # noqa: F811
    window = make(_Slow())
    first = _start(window, "one")
    window.downloads.stop(first)
    qtbot.waitUntil(lambda: not window.downloads._jobs, timeout=4000)
    window.actions.remove(_start(window, "one"))
    qtbot.waitUntil(lambda: not window.downloads._jobs, timeout=4000)
    assert _next_run(window) == [("one", "stop")]


def test_older_tries_that_the_list_hides_do_not_appear_later(make):  # noqa: F811
    window = make()
    old = {"url": "https://example.com/one", "title": "one", "format": "Video · MP4 · Up to 720p", "status": "failed", "mediaType": "video"}
    window.downloads.history.history = [dict(old), dict(old)]
    window.downloads.history._save()
    window = make()
    window.actions.remove(window.model.items[0])
    assert _next_run(window) == []


def test_all_sound_types_and_one_of_them_take_turns(qtbot, make):  # noqa: F811
    window = make(_Slow(), maxConcurrentDownloads=3)
    rows = [_start(window, "one", kind) for kind in ("audio_all", "audio_mp3_320", "video_mp4_720")]
    qtbot.waitUntil(lambda: rows[2].state == "load", timeout=4000)
    assert [row.state for row in rows] == ["load", "queue", "load"]
