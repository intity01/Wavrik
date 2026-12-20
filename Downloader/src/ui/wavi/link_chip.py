"""The pasted link as a chip: site, short address, and whether it works."""

from __future__ import annotations

from PyQt6.QtCore import QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QWidget

from src.core.windows_shell import motion_allowed
from src.domain.link_check import short_link
from src.ui.theme.paint import colors, icon

from .widgets import button, icon_button, label, set_icon, set_kind
from .words import t

_STEP_MS = 240


class Dots(QWidget):
    """Three dots that fill in turn while a link is being read."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(20, 14)
        self._step = 0
        self._timer = QTimer(self)
        self._timer.setInterval(_STEP_MS)
        self._timer.timeout.connect(self._next)

    def _next(self) -> None:
        self._step = (self._step + 1) % 3
        self.update()

    def showEvent(self, event) -> None:
        if motion_allowed():
            self._timer.start()
        super().showEvent(event)

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def paintEvent(self, _event) -> None:
        painter, c = QPainter(self), colors()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        for i in range(3):
            painter.setBrush(QColor(c["accent"] if i == self._step else c["border_strong"]))
            painter.drawEllipse(QRectF(1 + i * 7, 5, 4, 4))


class LinkChip(QWidget):
    asked = pyqtSignal()
    cleared = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.url = button("", "flat", self.asked.emit)
        self.url.setObjectName("ChipUrl")
        self.url.setIconSize(QSize(16, 16))
        self.url.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.dots = Dots()
        self.mark = QLabel()
        self.state = label("", "small")
        self.state.setObjectName("ChipState")
        self.clear = icon_button("x", t("chip.clear"), self.cleared.emit)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        row.addWidget(self.url)
        row.addStretch(1)
        for widget in (self.dots, self.mark, self.state, self.clear):
            row.addWidget(widget)

    def show_link(self, url: str, site: str, state: str) -> None:
        """`state` is chk, ok or no."""
        words = t(f"chip.{state}")
        self.url.setText(short_link(url))
        self.url.setIcon(icon(site, colors()["text"], 16))
        self.url.setToolTip(url)
        self.url.setAccessibleName(f"{site} {url} {words}")
        self.dots.setVisible(state == "chk")
        self.mark.setVisible(state != "chk")
        if state != "chk":
            name, tone = ("ok", "success") if state == "ok" else ("warn", "danger")
            self.mark.setPixmap(icon(name, colors()[tone], 14).pixmap(QSize(14, 14), self.devicePixelRatioF()))
        self.state.setText(words)
        set_kind(self.state, state, "state")
        set_icon(self.clear, "x", t("chip.clear"))

    def set_narrow(self, narrow: bool) -> None:
        self.state.setVisible(not narrow)
