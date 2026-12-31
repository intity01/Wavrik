"""Where things sit inside a row. Painting and clicking read the same boxes."""

from __future__ import annotations

from PyQt6.QtCore import QPoint, QRect
from PyQt6.QtGui import QFontMetrics

from src.ui.theme.paint import font

from .items import FileItem
from .words import t

HEIGHT, BUSY_HEIGHT = 64, 80
_LEFT, _RIGHT, _GAP, _BUTTON = 16, 8, 12, 40
_THUMB_W, _THUMB_H = 64, 36


class RowLayout:
    """`buttons` maps an action name to its box; the rest of the row opens the file."""

    def __init__(self, item: FileItem, rect: QRect):
        top = QRect(rect.left(), rect.top(), rect.width(), HEIGHT)
        self.thumb = QRect(top.left() + _LEFT, top.top() + (HEIGHT - _THUMB_H) // 2, _THUMB_W, _THUMB_H)
        self.buttons: dict[str, QRect] = {}
        self.side = QRect()
        right = top.right() + 1 - _RIGHT
        right = self._busy(top, right) if item.busy else self._settled(item, top, right)
        left = self.thumb.right() + 1 + _GAP
        width = max(0, right - _GAP - left)
        self.title = QRect(left, top.top() + 9, width, 24)
        self.detail = QRect(left, top.top() + 34, width, 20)
        self.ribbon = QRect(top.left() + _LEFT, rect.bottom() - 11, top.width() - 2 * _LEFT, 8)

    def _busy(self, top: QRect, right: int) -> int:
        right = self._button("stop", top, right, _BUTTON)
        self.side = QRect(right - 48, top.top(), 48, HEIGHT)
        return right - 48

    def _settled(self, item: FileItem, top: QRect, right: int) -> int:
        right = self._button("more", top, right, _BUTTON)
        if item.state == "ok" and not item.lost:
            self.side = QRect(right - _GAP - _BUTTON, top.top(), _BUTTON, HEIGHT)
            return right - _GAP - _BUTTON
        width = QFontMetrics(font(15, True)).horizontalAdvance(retry_text(item)) + 16
        return self._button("retry", top, right, width)

    def _button(self, name: str, top: QRect, right: int, width: int) -> int:
        self.buttons[name] = QRect(right - width, top.top() + (HEIGHT - _BUTTON) // 2, width, _BUTTON)
        return right - width

    def action_at(self, point: QPoint) -> str:
        return next((name for name, box in self.buttons.items() if box.contains(point)), "")


def retry_text(item: FileItem) -> str:
    if item.lost:
        return t("row.again")
    return t({"login": "sign.in", "update": "up.fix"}[item.fix]) if item.fix else t("row.retry" if item.state == "fail" else "row.resume")
