"""One line under the field: a hint, a problem, and at most one thing to do about it."""

from __future__ import annotations

from PyQt6.QtWidgets import QHBoxLayout, QWidget

from . import voice
from .widgets import button, label, set_kind

_HEIGHT, _EMPTY = 40, 16


class MessageLine(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.text = label("", "small")
        self.action = button("", "link", self._run)
        self._callback = None
        row = QHBoxLayout(self)
        row.setContentsMargins(24, 0, 24, 0)
        row.setSpacing(8)
        row.addWidget(self.text)
        row.addWidget(self.action)
        row.addStretch(1)
        self.say("")

    def say(self, text: str, role: str = "small", action: str = "", callback=None) -> None:
        if text != self.text.text():  # It is written again whenever the page changes.
            voice.say(self, text)
        self.text.setText(text)
        self.text.setAccessibleName(text)
        set_kind(self.text, role, "role")
        self.action.setText(action)
        self.action.setVisible(bool(action))
        self.text.setVisible(bool(text))
        self._callback = callback
        self.setFixedHeight(_HEIGHT if text else _EMPTY)

    def _run(self) -> None:
        if self._callback:
            self._callback()
