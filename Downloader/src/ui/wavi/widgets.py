"""Small shared widgets: buttons with a name, one-line text, pictures."""

from __future__ import annotations

from PyQt6.QtCore import QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFontMetrics, QPainter
from PyQt6.QtWidgets import QLabel, QPushButton, QSizePolicy, QWidget

from src.ui.theme.paint import (
    centered,
    colors,
    draw_icon,
    draw_mascot,
    font,
    icon,
    rounded,
)
from src.ui.theme.tokens import BADGE_BACKGROUND, BADGE_TEXT

from .thumbs import picture


def button(text: str, kind: str = "flat", on_click=None) -> QPushButton:
    widget = QPushButton(text)
    widget.setProperty("wavi", kind)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.setAutoDefault(True)  # Enter presses the focused button, as Space does.
    if on_click:
        widget.clicked.connect(lambda _checked=False: on_click())
    return widget


def icon_button(name: str, label: str, on_click=None) -> QPushButton:
    """An icon alone always carries a name for the tooltip and for screen readers."""
    widget = button("", "icon", on_click)
    set_icon(widget, name, label)
    return widget


def set_icon(widget: QPushButton, name: str, label: str, color: str = "text") -> None:
    widget.setIcon(icon(name, colors()[color]))
    widget.setIconSize(QSize(18, 18))
    widget.setToolTip(label)
    widget.setAccessibleName(label)


def set_kind(widget: QWidget, value: str, name: str = "wavi") -> None:
    """Change a style property and let the style sheet see it."""
    if widget.property(name) != value:
        widget.setProperty(name, value)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()


def label(text: str = "", role: str = "", wrap: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(wrap)
    if role:
        widget.setProperty("role", role)
    return widget


class LineLabel(QLabel):
    """One line that ends in an ellipsis; the full text is in the tooltip when it is cut."""

    def __init__(self, role: str = ""):
        super().__init__()
        self.setProperty("role", role)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def minimumSizeHint(self) -> QSize:
        return QSize(0, super().minimumSizeHint().height())

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setPen(self.palette().color(self.foregroundRole()))
        text = QFontMetrics(self.font()).elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width())
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        self.setToolTip(self.text() if text != self.text() else "")


class Picture(QWidget):
    """The large picture of the card, with a time or item count in its corner."""

    def __init__(self, width: int, height: int):
        super().__init__()
        self.setFixedSize(width, height)
        self._path = self._icon = self._badge = ""

    def show_picture(self, path: str, icon_name: str, badge: str) -> None:
        """No path and no icon means "still loading"."""
        self._path, self._icon, self._badge = path, icon_name, badge
        self.update()

    def paintEvent(self, _event) -> None:
        painter, c, box = QPainter(self), colors(), QRectF(self.rect())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setClipPath(rounded(box, 8))
        painter.fillRect(box, QColor(c["soft"] if self._icon or self._path else c["border"]))
        image = picture(self._path, self.size(), self.devicePixelRatioF())
        if image:
            painter.drawPixmap(0, 0, image)
        elif self._icon:
            draw_icon(painter, self._icon, centered(box, 24), c["text_muted"])
        if self._badge:
            used = font(13)
            width = QFontMetrics(used).horizontalAdvance(self._badge) + 12
            place = QRectF(box.right() - width - 4, box.bottom() - 24, width, 20)
            painter.fillPath(rounded(place, 4), QColor(BADGE_BACKGROUND))
            painter.setFont(used)
            painter.setPen(QColor(BADGE_TEXT))
            painter.drawText(place, Qt.AlignmentFlag.AlignCenter, self._badge)


class Mascot(QWidget):
    def __init__(self, pose: str, size: int):
        super().__init__()
        self._pose = pose
        self.setFixedSize(size, size)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        draw_mascot(painter, self._pose, QRectF(self.rect()))
