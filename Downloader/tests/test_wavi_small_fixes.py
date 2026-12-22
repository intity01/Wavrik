"""Small things on screen that said or covered the wrong thing."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QPoint, QRect
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QMenu

from src.ui.components import tray_icon
from src.ui.i18n_wavi_start import WORDS
from src.ui.theme.paint import colors
from src.ui.theme.styles import getFont
from src.ui.wavi.file_list import FileList
from src.ui.wavi.inspector import LinkMeta
from src.ui.wavi.items import FileItem
from src.ui.wavi.link_state import Link, go_words
from src.ui.wavi.list_model import FileModel
from src.ui.wavi.row_layout import RowLayout
from src.ui.wavi.words import set_language, t
from tests.test_wavi_window import make  # noqa: F401


@pytest.mark.parametrize(("state", "percent", "filled"), [("queue", 0, False), ("read", 0, False), ("load", 50, True)])
def test_only_a_file_that_is_loading_shows_progress(qtbot, state, percent, filled):
    model = FileModel()
    view = FileList(model)
    qtbot.addWidget(view)
    model.setParent(view)
    model.set_items([FileItem("One", state=state, percent=percent)])
    view.resize(600, 200)
    view.show()
    ribbon = RowLayout(model.items[0], view.visualRect(model.index(0))).ribbon
    image, accent = view.viewport().grab(ribbon).toImage(), QColor(colors()["accent"])
    found = any(image.pixelColor(x, y) == accent for x in range(image.width()) for y in range(image.height()))
    assert found is filled


@pytest.mark.parametrize(("count", "read", "words"), [
    (142, 100, "Download 100"), (12, 12, "Download all"), (12, 0, "Download all"), (0, 0, "Download"),
])
def test_the_button_tells_how_much_of_a_playlist_will_load(qapp, count, read, words):
    set_language("en")
    link = Link("https://example.com/list", "Example", "ok", LinkMeta("List", count=count, entries=[{}] * read))
    assert go_words(link, link.url) == (words, True)


def test_every_word_on_the_main_button_fits(make):  # noqa: F811
    """English only: the test screen has no Thai font to measure with."""
    getFont()  # Loads the font that comes with the app.
    window = make()
    window.show()
    for key in ("paste", "check", "clear", "load", "all", "part", "again"):
        window.bar.set_go(t(f"go.{key}", n=100), True)
        words = window.bar.go.fontMetrics().horizontalAdvance(window.bar.go.text())
        assert words + 16 <= window.bar.go.width(), key


def test_the_tray_menu_follows_the_language(qapp, monkeypatch):
    tray = MagicMock()
    tray.isSystemTrayAvailable.return_value = True
    monkeypatch.setattr(tray_icon, "QSystemTrayIcon", tray)
    set_language("en")
    icon = tray_icon.SystemTrayIcon()
    icon.start()
    menu: QMenu = tray.return_value.setContextMenu.call_args.args[0]
    assert [action.text() for action in menu.actions()] == ["Show window", "Quit"]
    set_language("th")
    menu.aboutToShow.emit()
    assert [action.text() for action in menu.actions()] == ["เปิดหน้าต่าง", "ปิดโปรแกรม"]
    set_language("en")


def test_the_product_name_is_the_same_in_thai():
    assert "Wavi" in WORDS["start.failed"][1]


def _box(window, widget) -> QRect:
    return QRect(widget.mapTo(window, QPoint(0, 0)), widget.size())


@pytest.mark.parametrize("with_panel", [False, True])
def test_a_notice_covers_neither_the_files_nor_the_panel(qtbot, make, with_panel):  # noqa: F811
    window = make()
    window.resize(760, 600)
    window.show()
    window.model.set_items([FileItem(f"File {n}", path=f"{n}.mp3") for n in range(20)])
    window.list.show_page()
    if with_panel:
        window.control.toggle_settings()
    qtbot.wait(20)
    before = window.files.height()
    window.toast.say("Removed from the list. The file is still in its folder", "Undo", lambda: None)
    qtbot.wait(20)
    notice = _box(window, window.toast)
    assert window.rect().contains(notice)
    assert not notice.intersects(_box(window, window.files))
    assert not with_panel or not notice.intersects(_box(window, window.panel))
    window.toast.hide()
    qtbot.wait(20)
    assert window.files.height() == before


def test_a_notice_does_not_hide_the_file_reached_by_keyboard(qtbot, make):  # noqa: F811
    window = make()
    window.show()
    window.model.set_items([FileItem(f"File {n}", path=f"{n}.mp3") for n in range(20)])
    window.list.show_page()
    qtbot.wait(20)
    window.files.focus_item(window.model.items[-1])
    qtbot.waitUntil(window.files.hasFocus)
    window.toast.say("Copied")
    qtbot.wait(20)
    row = window.files.visualRect(window.files.currentIndex())
    assert window.files.viewport().rect().contains(row)
