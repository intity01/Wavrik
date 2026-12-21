"""Panel view of one sound tool: what it does, its choices, and a start button."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QButtonGroup, QVBoxLayout, QWidget

from .items import FileItem
from .marks import Radio
from .sound_tools import TOOLS, Choice, choices
from .widgets import button, label
from .words import t


class ToolView(QWidget):
    started = pyqtSignal(str, str)

    def __init__(self, tool: str, items: list[FileItem]):
        super().__init__()
        self._tool = tool
        self._choices = choices(tool, items[0].path) if len(items) == 1 else TOOLS[tool]
        self.group = QButtonGroup(self)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(8)
        column.addWidget(label(t("tool.new"), wrap=True))
        for number, choice in enumerate(self._choices):
            column.addWidget(self._radio(number, choice))
            column.addWidget(_indented(self._note(choice)))
        words = t("tool.start") if len(items) == 1 else t("many.start", n=len(items))
        self.footer = button(words, "primary", self._start)

    def _radio(self, number: int, choice: Choice) -> Radio:
        radio = Radio(t(choice.text) if "." in choice.text else choice.text)
        radio.setChecked(number == 0)
        radio.setAccessibleDescription(self._note(choice))
        self.group.addButton(radio, number)
        return radio

    def _note(self, choice: Choice) -> str:
        return t(choice.note) if choice.note else t("tool.files", n=choice.key)

    def _start(self) -> None:
        self.started.emit(self._tool, self._choices[self.group.checkedId()].key)


def _indented(text: str) -> QWidget:
    note = label(text, "small", wrap=True)
    note.setContentsMargins(34, 0, 0, 0)  # Under the words of the choice.
    return note
