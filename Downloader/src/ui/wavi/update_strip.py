"""News about updates at the top right. The app and yt-dlp each have their own line."""

from __future__ import annotations

from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from src.core.update_models import UpdatePhase

from .parts import Part
from .widgets import button, icon_button, label
from .words import t

_HEIGHT = 36


class _Line(QWidget):
    def __init__(self, part: Part):
        super().__init__()
        self._part = part
        self.setFixedHeight(_HEIGHT)
        self.text = label("", "small")
        self.action = button("", "link", lambda: part.notice().run())
        self.close_button = icon_button("x", t("up.hide"), part.hide)
        row = QHBoxLayout(self)
        row.setContentsMargins(24, 0, 16, 0)
        row.setSpacing(8)
        row.addStretch(1)
        for widget in (self.text, self.action, self.close_button):
            row.addWidget(widget)

    def redraw(self) -> None:
        self.setVisible(self._part.is_news())
        if not self._part.is_news():
            return
        notice, state = self._part.notice(), self._part.state
        self.text.setText(notice.text)
        self.text.setToolTip(state.file_name)
        self.action.setText(notice.action)
        self.action.setAccessibleName(f"{notice.action} {self._part.name(state.info.version)}")
        self.close_button.setToolTip(t("up.hide"))
        self.close_button.setAccessibleName(t("up.hide"))
        self.close_button.setVisible(state.phase != UpdatePhase.DOWNLOADING)


class UpdateStrip(QWidget):
    def __init__(self):
        super().__init__()
        self.lines: list[_Line] = []
        self._column = QVBoxLayout(self)
        self._column.setContentsMargins(0, 0, 0, 0)
        self._column.setSpacing(0)
        self.hide()

    def follow(self, parts: list[Part]) -> None:
        for part in parts:
            line = _Line(part)
            self.lines.append(line)
            self._column.addWidget(line)
            part.changed.connect(self.redraw)
        self.redraw()

    def retranslate(self) -> None:
        self.redraw()

    def redraw(self) -> None:
        for line in self.lines:
            line.redraw()
        self.setVisible(any(not line.isHidden() for line in self.lines))
