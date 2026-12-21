"""A value that goes up and down one step at a time, with what it means written under it."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from . import voice
from .widgets import button, label, set_icon
from .words import t


class Stepper(QWidget):
    changed = pyqtSignal(int)

    def __init__(self, name: str, low: int, high: int):
        super().__init__()
        self.value, self._low, self._high, self._name = 0, low, high, name
        self.lower = _step("minus", f"{t('step.lower')} {name}", lambda: self.set_value(self.value - 1))
        self.raise_ = _step("plus", f"{t('step.raise')} {name}", lambda: self.set_value(self.value + 1))
        self.shown, self.note = label("", "head"), label("", "small")
        middle = QVBoxLayout()
        middle.setSpacing(0)
        for text in (self.shown, self.note):
            text.setAlignment(Qt.AlignmentFlag.AlignCenter)
            middle.addWidget(text)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(self.lower)
        row.addLayout(middle, 1)
        row.addWidget(self.raise_)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(4)
        column.addWidget(label(name, "small"))
        column.addLayout(row)

    def set_value(self, value: int, quiet: bool = False) -> None:
        self.value = max(self._low, min(self._high, value))
        self.lower.setEnabled(self.value > self._low)
        self.raise_.setEnabled(self.value < self._high)
        self.changed.emit(self.value)
        if not quiet:
            voice.say(self, f"{self._name} {self.shown.text()}, {self.note.text()}")

    def show_text(self, shown: str, note: str) -> None:
        self.shown.setText(shown)
        self.note.setText(note)
        for step in (self.lower, self.raise_):
            step.setAccessibleDescription(f"{shown}, {note}")


def _step(name: str, words: str, on_click) -> QPushButton:
    widget = button("", "secondary", on_click)
    widget.setObjectName("Step")
    set_icon(widget, name, words)
    widget.setAutoRepeat(True)  # Held down, it keeps stepping.
    return widget
