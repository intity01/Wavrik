"""Wavi shows what the app is doing: the right pose, in its place, moving only when it may."""

from __future__ import annotations

from pathlib import Path

import pytest
from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QColor, QImage, QPainter

from src.ui.theme import mascot
from src.ui.theme.paint import draw_mascot
from src.ui.wavi import motion
from src.ui.wavi.file_list import FileList
from src.ui.wavi.items import FileItem
from src.ui.wavi.list_model import FileModel
from src.ui.wavi.toast import Toast


def _painted(pose: str, frame: int = 0, width: int = 64, height: int = 36, inverse: bool = False) -> QImage:
    image = QImage(width + 20, height + 20, QImage.Format.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    draw_mascot(painter, pose, QRectF(10, 10, width, height), frame, inverse)
    painter.end()
    return image


def _inked(image: QImage) -> list[tuple[int, int]]:
    return [(x, y) for x in range(image.width()) for y in range(image.height()) if image.pixelColor(x, y).alpha() > 40]


@pytest.mark.parametrize("pose", mascot.POSES)
def test_every_frame_fills_its_box_and_stays_inside(qapp, pose):
    assert len(mascot.frames(pose)) == (mascot.FRAMES if pose in mascot.LOOPS else 1)
    for frame in range(len(mascot.frames(pose))):
        spots = _inked(_painted(pose, frame))
        xs, ys = [x for x, _ in spots], [y for _, y in spots]
        assert 9 <= min(xs) and max(xs) <= 74 and 9 <= min(ys) and max(ys) <= 46
        assert max(ys) - min(ys) >= 28 or max(xs) - min(xs) >= 56


def test_the_drawings_are_packed_into_the_app():
    spec = (Path(__file__).resolve().parents[2] / "Wavi.spec").read_text("utf-8")
    assert '"theme" / "wavi"), "src/ui/theme/wavi"' in spec


def test_on_the_dark_notice_the_ink_is_light(qapp):
    def lightness(image: QImage) -> int:
        tones = sorted(QColor(image.pixelColor(x, y)).lightness() for x, y in _inked(image) if image.pixelColor(x, y).alpha() == 255)
        return tones[len(tones) // 2]

    assert lightness(_painted("done")) < 60 < 200 < lightness(_painted("done", inverse=True))


@pytest.mark.parametrize(("facts", "has_picture", "pose"), [
    ({"state": "fail"}, True, "failed"),
    ({"state": "load", "recipe": ("source", "split", "2")}, True, "processing"),
    ({"state": "load", "converting": True}, False, "processing"),
    ({"state": "load"}, False, ""),
    ({"state": "read"}, False, ""),
    ({"state": "load"}, True, ""),
    ({"state": "queue"}, False, ""),
    ({"state": "ok"}, False, ""),
])
def test_a_row_keeps_its_picture_unless_wavi_has_something_to_say(facts, has_picture, pose):
    assert FileItem("a", **facts).pose(has_picture) == pose


def _list(qtbot, rows: int) -> FileList:
    model = FileModel()
    view = FileList(model)
    model.setParent(view)
    model.set_items([FileItem(f"file {n}", state="load", converting=True) for n in range(rows)])
    view.resize(500, 300)
    qtbot.addWidget(view)
    view.show()
    qtbot.waitExposed(view)
    return view


def test_a_loop_moves_while_it_is_seen_and_rests_when_it_is_not(qtbot, monkeypatch):
    monkeypatch.setattr(motion, "motion_allowed", lambda: True)
    view, ticks = _list(qtbot, 2), []
    view.motion.timeout.connect(lambda: ticks.append(1))
    qtbot.waitUntil(lambda: len(ticks) >= 3, timeout=3000)
    view.hide()
    qtbot.wait(250)
    ticks.clear()
    qtbot.wait(350)
    assert not ticks


def test_a_loop_goes_on_after_the_list_is_scrolled(qtbot, monkeypatch):
    monkeypatch.setattr(motion, "motion_allowed", lambda: True)
    view = _list(qtbot, 12)
    qtbot.waitUntil(lambda: not view.motion._boxes.isEmpty(), timeout=2000)
    top = view.motion._boxes.boundingRect().top()
    view.verticalScrollBar().setValue(30)
    assert view.motion._boxes.boundingRect().top() == top - 30


def test_nothing_moves_when_windows_has_animations_off(qtbot, monkeypatch):
    monkeypatch.setattr(motion, "motion_allowed", lambda: False)
    view = _list(qtbot, 2)
    qtbot.wait(150)
    assert not view.motion.isActive() and view.motion.frame("loading") == 0


def test_only_a_finished_file_brings_wavi_into_the_notice(qtbot):
    from PyQt6.QtWidgets import QWidget

    page = QWidget()
    page.resize(800, 600)
    qtbot.addWidget(page)
    toast = Toast(page)
    toast.say("Copied")
    assert toast.art.isHidden()
    toast.say("Done: a song", "Open", done=True)
    assert not toast.art.isHidden()
    assert toast.height() == 48
