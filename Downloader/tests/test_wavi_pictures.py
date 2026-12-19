"""Pictures for rows that never had one, and text in scripts the main font lacks."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from PyQt6.QtGui import QColor

from src.ui.theme.paint import FONT_FAMILIES, icon
from src.ui.wavi.file_list import FileList
from src.ui.wavi.items import FileItem
from src.ui.wavi.list_model import FileModel
from src.ui.wavi.pictures import Pictures, picture_address
from src.ui.wavi.thumbs import Thumbs

_PICTURE = "https://i.ytimg.com/vi/jNQXAC9IVRw/mqdefault.jpg"


@pytest.mark.parametrize("url, address", [
    ("https://www.youtube.com/watch?v=jNQXAC9IVRw&themeRefresh=1", _PICTURE),
    ("https://youtu.be/jNQXAC9IVRw?t=3", _PICTURE),
    ("https://www.youtube.com/shorts/jNQXAC9IVRw", _PICTURE),
    ("https://www.youtube.com/playlist?list=PLx", ""),
    ("https://www.youtube.com/watch?v=../../x", ""),
    ("https://youtube.com.example.com/watch?v=jNQXAC9IVRw", ""),
    ("https://www.facebook.com/reel/1", ""),
    ("", ""),
])
def test_only_a_real_youtube_link_gives_a_picture_address(url, address):
    assert picture_address(url) == address


def _list(qtbot, tmp_path, items):
    model = FileModel()
    files = FileList(model)
    qtbot.addWidget(files)
    files.resize(600, 300)
    read: list[str] = []
    inspector = SimpleNamespace(get=lambda _url: None, read=read.append)
    pictures = Pictures(files, Thumbs(tmp_path, files), inspector)
    files.show()
    model.set_items(items)
    return files, pictures, read


def _row(number: int, **facts) -> FileItem:
    return FileItem(**{"title": "x", "url": f"https://youtu.be/{number:011d}", "site": "YouTube", "state": "ok", **facts})


def test_rows_ask_for_a_picture_when_they_come_into_view(qtbot, tmp_path, asked_pictures):
    files, _pictures, _read = _list(qtbot, tmp_path, [_row(n) for n in range(60)])
    qtbot.waitUntil(lambda: bool(asked_pictures), timeout=3000)
    assert asked_pictures[0][0].endswith("00000000000") and len(asked_pictures) < 12
    files.verticalScrollBar().setValue(files.verticalScrollBar().maximum())
    qtbot.waitUntil(lambda: any(url.endswith("59") for url, _ in asked_pictures), timeout=3000)


def test_rows_that_failed_or_have_a_picture_are_left_alone(qtbot, tmp_path, asked_pictures):
    _list(qtbot, tmp_path, [_row(1, state="fail"), _row(2, thumb="a.jpg"), _row(3)])
    qtbot.waitUntil(lambda: bool(asked_pictures), timeout=3000)
    assert [url[-1] for url, _ in asked_pictures] == ["3"]


def test_a_repeated_download_from_another_site_is_read_for_its_picture(qtbot, tmp_path):
    _files, pictures, read = _list(qtbot, tmp_path, [])
    pictures.after_download(_row(1, url="https://www.facebook.com/reel/1"))
    pictures.after_download(_row(2, url="https://www.facebook.com/reel/2", thumb="a.jpg"))
    assert read == ["https://www.facebook.com/reel/1"]


def test_the_fonts_cover_japanese_chinese_and_korean():
    assert {"Yu Gothic UI", "Microsoft YaHei UI", "Malgun Gothic"} <= set(FONT_FAMILIES)


def test_an_icon_after_text_keeps_its_distance(qtbot):
    image = icon("down", "#000000", 10, gap=8).pixmap(18, 10).toImage()
    ink = [x for x in range(image.width()) for y in range(image.height()) if QColor(image.pixelColor(x, y)).alpha()]
    assert min(ink) >= image.width() * 8 / 18
