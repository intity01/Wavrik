"""Wavi on a page, and the clock that moves the two looping poses."""

from __future__ import annotations

import time

from PyQt6.QtCore import QRect, QRectF, QTimer
from PyQt6.QtGui import QPainter, QRegion
from PyQt6.QtWidgets import QWidget

from src.core.windows_shell import motion_allowed
from src.ui.theme.mascot import FRAMES, LOOPS
from src.ui.theme.paint import draw_mascot


class Motion(QTimer):
    """Paints a widget again for the next frame. Only a painting asks for the next one, so it rests when nobody looks."""

    def __init__(self, widget: QWidget):
        super().__init__(widget, singleShot=True)
        self.timeout.connect(self._paint_again)

    def _paint_again(self) -> None:
        self.parent().update()

    def frame(self, pose: str) -> int:
        """The frame to paint now: always the first when Windows has animations turned off."""
        if pose not in LOOPS or not motion_allowed():
            return 0
        step = LOOPS[pose] // FRAMES
        now = int(time.monotonic() * 1000)
        wait = step - now % step
        if not self.isActive() or self.remainingTime() > wait:
            self.start(wait)
        return now // step % FRAMES


class BoxMotion(Motion):
    """For a list: paints only the boxes with a moving Wavi again."""

    def __init__(self, viewport: QWidget):
        super().__init__(viewport)
        self._boxes = QRegion()

    def frame_in(self, box: QRect, pose: str) -> int:
        self._boxes += box
        return self.frame(pose)

    def scrolled(self, dx: int, dy: int) -> None:
        """Qt moves the painted rows without painting them again."""
        self._boxes.translate(dx, dy)

    def _paint_again(self) -> None:
        boxes, self._boxes = self._boxes, QRegion()
        self.parent().update(boxes)


class Mascot(QWidget):
    """A picture only: the words beside it say the same thing."""

    def __init__(self, pose: str, width: int, height: int, on_dark: bool = False):
        super().__init__()
        self._pose, self._on_dark = pose, on_dark
        self._motion = Motion(self)
        self.setFixedSize(width, height)

    def set_pose(self, pose: str) -> None:
        self._pose = pose
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        draw_mascot(painter, self._pose, QRectF(self.rect()), self._motion.frame(self._pose), self._on_dark)
