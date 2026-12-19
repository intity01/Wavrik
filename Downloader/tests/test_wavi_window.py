"""The main window: from a pasted link to a file in the list, and back out again."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QAbstractButton, QCheckBox

from src.core.updater import UpdateManager
from src.domain.models import DownloadResult, JobState
from src.ui.wavi.window import WaviWindow
from src.ui.window_setup import WindowDependencies
from tests.conftest import FakeDownloader

_LINK = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
_LIST = "https://www.youtube.com/playlist?list=PLx"


class _Private(FakeDownloader):
    def newSession(self):
        return _Private()

    def download(self, url, output_dir, preset, progress_callback=None, engine="auto"):
        return DownloadResult(False, JobState.FAILED, error="This video may require login or cookies.")


@pytest.fixture
def make(qtbot, config, logger):
    from src.services.history_manager import HistoryManager

    made = []

    def build(downloader=None, **settings):
        config.update(language="en", autoCheckUpdates=False, **settings)
        tray = SimpleNamespace(isAvailable=lambda: False, notify=lambda *_: None, stop=lambda: None)
        window = WaviWindow(WindowDependencies(
            config, logger, downloader or FakeDownloader(), UpdateManager("1.0.0", "o/r", logger), tray,
            HistoryManager(config, logger),
        ))
        qtbot.addWidget(window)
        window.show()
        made.append(window)
        return window

    yield build
    for window in made:
        window.cleanup()


def _load(qtbot, window, link: str = _LINK):
    window.links.take(link)
    qtbot.waitUntil(lambda: window.flow.link and window.flow.link.state == "ok", timeout=5000)
    window.bar.go.click()
    item = window.model.items[0]
    qtbot.waitUntil(lambda: not any(one.busy for one in window.model.items), timeout=5000)
    return item


def test_a_link_is_shown_before_it_is_downloaded(qtbot, make):
    window = make()
    window.links.take(_LINK)
    qtbot.waitUntil(lambda: window.flow.link.state == "ok", timeout=5000)
    assert window.card.isVisible()
    assert window.model.items == []
    assert window.bar.go.text() == "Download"


def test_the_file_lands_in_the_list_and_survives_a_restart(qtbot, make):
    window = make()
    item = _load(qtbot, window)
    assert (item.state, item.title) == ("ok", "Example media")
    assert not window.card.isVisible()
    assert [one.title for one in make().model.items] == ["Example media"]


def test_a_playlist_becomes_one_row_per_file(qtbot, make):
    window = make()
    _load(qtbot, window, _LIST)
    assert [one.title for one in window.model.items] == ["One", "Two"]


def test_a_failed_download_says_why_and_offers_another_try(qtbot, make):
    window = make(_Private())
    item = _load(qtbot, window)
    assert item.state == "fail"
    assert "sign-in" in item.detail()


def test_locked_services_are_refused_without_a_download(make):
    window = make()
    window.links.take("https://open.spotify.com/track/1")
    assert window.flow.link.state == "no"
    assert not window.card.isVisible()
    assert "DRM" in window.flow.message[0]


def test_removing_a_row_keeps_the_file_and_can_be_undone(qtbot, make):
    window = make()
    item = _load(qtbot, window)
    window.actions.remove(item)
    assert window.model.items == []
    assert Path(item.path).is_file()
    window.actions.undo()
    assert window.model.items == [item]


def test_ctrl_v_takes_a_link_wherever_the_focus_is(qtbot, make):
    window = make()
    window.activateWindow()
    qtbot.waitUntil(window.isActiveWindow)  # Shortcuts only reach the active window.
    QGuiApplication.clipboard().setText(_LINK)
    window.bar.gear.setFocus()
    qtbot.keyClick(window.bar.gear, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
    assert window.flow.link and window.flow.link.url == _LINK


def test_a_link_set_by_dictation_or_a_screen_reader_counts_as_typed(make):
    window = make()
    window.bar.input.setText(_LINK)
    assert window.flow.text == _LINK
    assert window.bar.go.text() == "Check link"


def test_escape_closes_the_panel(qtbot, make):
    window = make()
    window.control.toggle_settings()
    assert window.panel.isVisible()
    qtbot.keyClick(window.bar.input, Qt.Key.Key_Escape)
    assert not window.panel.isVisible()


def test_every_panel_view_survives_a_new_language_and_theme(qtbot, make):
    window = make()
    window.control.open_file(_load(qtbot, window))
    for show in (lambda: None, lambda: window.control.open_tool("pitch"), window.control.toggle_settings, window.control.open_sites):
        show()
        for language, theme in (("th", "dark"), ("en", "light")):
            window.config.update(language=language, theme=theme)
            window.refresh()
            assert window.panel.isVisible()


def test_the_file_is_let_go_of_before_it_leaves_the_list(qtbot, make):
    window = make()
    item = _load(qtbot, window)
    window.control.open_file(item)
    window.actions.remove(item)
    assert window.control.view == ""
    assert window.control.item is None


def test_every_button_with_only_an_icon_has_a_name(qtbot, make):
    from PyQt6.QtWidgets import QAbstractButton

    window = make()
    window.control.open_file(_load(qtbot, window))
    nameless = [b for b in window.findChildren(QAbstractButton) if b.isVisible() and not (b.text() or b.accessibleName())]
    assert nameless == []


def test_the_window_stays_usable_at_its_smallest_size(qtbot, make):
    window = make()
    item = _load(qtbot, window)
    window.resize(760, 600)
    window.control.open_file(item)
    qtbot.wait(20)
    assert (window.width(), window.height()) == (760, 600)
    assert window.panel.geometry().right() <= window.width()
    assert window.files.width() >= 300


def test_every_control_is_easy_to_hit(qtbot, make):
    window = make()
    window.control.open_settings("advanced")
    qtbot.wait(20)
    boxes = [box for box in window.findChildren(QCheckBox) if box.isVisible()]
    small = [one for one in window.findChildren(QAbstractButton) if one.isVisible() and one.height() < 38]
    assert boxes and not small
    box, before = boxes[0], boxes[0].isChecked()
    qtbot.mouseClick(box, Qt.MouseButton.LeftButton, pos=box.rect().topLeft() + QPoint(2, 2))
    assert box.isChecked() is not before
