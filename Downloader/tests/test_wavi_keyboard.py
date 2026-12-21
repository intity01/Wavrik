"""The app without a mouse: where the focus goes, what the keys do and what a screen reader is told."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QContextMenuEvent

from src.core import screen_reader
from src.domain.models import DownloadResult, JobState
from src.ui.components.controls import PrimaryPushButton
from src.ui.wavi.file_list import FileList
from src.ui.wavi.items import FileItem
from src.ui.wavi.list_model import FileModel
from tests.conftest import FakeDownloader
from tests.test_wavi_window import _LIST, _load, _Private, make  # noqa: F401


@pytest.fixture
def files(qtbot):
    model = FileModel()
    view = FileList(model)
    view.model_kept = model
    qtbot.addWidget(view)
    view.resize(600, 400)
    model.set_items([FileItem("Busy", state="load"), FileItem("Failed", state="fail"), FileItem("Stopped", state="stop"),
                     FileItem("Done", path="x.mp3")])
    view.show()
    return view


def test_tab_into_the_list_lands_on_the_first_file(files):
    files.clearFocus()
    files.setFocus(Qt.FocusReason.TabFocusReason)
    assert files.keyboard
    assert files.current_item().title == "Busy"


@pytest.mark.parametrize(("row", "action"), [(0, "more"), (1, "retry"), (2, "more")])
def test_enter_does_what_is_left_to_do_with_a_file(qtbot, files, row, action):
    asked = []
    files.acted.connect(lambda name, item, _point: asked.append((name, item.title)))
    files.focus_item(files.model_kept.items[row])
    qtbot.keyClick(files, Qt.Key.Key_Return)
    assert asked == [(action, files.model_kept.items[row].title)]


def test_enter_opens_a_finished_file(qtbot, files):
    files.focus_item(files.model_kept.items[3])
    with qtbot.waitSignal(files.picked) as opened:
        qtbot.keyClick(files, Qt.Key.Key_Return)
    assert opened.args[0].title == "Done"


def test_the_focus_stays_on_its_file_when_the_list_changes(files):
    model = files.model_kept
    files.focus_item(model.items[1])
    model.set_items([FileItem("New"), *model.items])
    assert files.current_item().title == "Failed"


def test_closing_the_panel_gives_the_focus_a_place(qtbot, make):  # noqa: F811
    window = make()
    window.control.toggle_settings()
    window.panel.closed.emit()
    assert window.focusWidget() is window.bar.gear


def test_a_filled_button_shows_the_focus_inside(qtbot):
    button = PrimaryPushButton("Download")
    qtbot.addWidget(button)
    button.show()
    button.clearFocus()
    before = button.grab().toImage()
    button.setFocus()
    qtbot.waitUntil(button.hasFocus)
    assert button.grab().toImage() != before






def test_messages_are_spoken_once(make, spoken):  # noqa: F811
    window = make()
    spoken.clear()
    window.toast.say("Removed")
    window.message.say("Not a link")
    window.message.say("Not a link")
    assert spoken == ["Removed", "Not a link"]


def test_a_read_link_and_a_failed_file_are_spoken(qtbot, make, spoken):  # noqa: F811
    item = _load(qtbot, make(_Private()))
    assert [line for line in spoken if line.startswith("Example media")] == [
        "Example media, Clip", f"{item.title}, {item.detail()}",
    ]


def test_a_playlist_goes_on_after_a_broken_clip(qtbot, make):  # noqa: F811
    class OneBroken(FakeDownloader):
        def newSession(self):
            return OneBroken()

        def download(self, url, *args, **kwargs):
            if url.endswith("/one"):
                return DownloadResult(False, JobState.FAILED, error="Video unavailable")
            return super().download(url, *args, **kwargs)

    window = make(OneBroken(), maxConcurrentDownloads=1)
    _load(qtbot, window, _LIST)
    assert [(one.title, one.state) for one in window.model.items] == [("One", "fail"), ("Two", "ok")]


def test_nothing_is_sent_when_no_screen_reader_listens(monkeypatch):
    class Quiet:
        @staticmethod
        def UiaClientsAreListening():
            return 0

    monkeypatch.setattr(screen_reader.ctypes, "WinDLL", lambda _name: Quiet, raising=False)
    assert not screen_reader.speak(1, "Done")
    assert not screen_reader._speakers


def test_a_busy_row_can_be_stopped_from_the_menu_key(qtbot, files):
    asked = []
    files.acted.connect(lambda name, item, point: asked.append((name, item.title, isinstance(point, QPoint))))
    files.focus_item(files.model_kept.items[0])
    files.contextMenuEvent(QContextMenuEvent(QContextMenuEvent.Reason.Keyboard, QPoint(0, 0)))
    assert asked == [("more", "Busy", True)]
