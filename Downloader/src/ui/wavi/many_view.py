"""Panel view of several chosen files: what was chosen, and the sound tools that can work on all of them."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from .items import FileItem
from .sound_tools import TOOLS
from .widgets import button, label
from .words import t


class ManyView(QWidget):
    tool_asked = pyqtSignal(str)
    cleared = pyqtSignal()

    def __init__(self, items: list[FileItem]):
        super().__init__()
        sounds = [item for item in items if item.sound]
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(8)
        column.addWidget(label(t("many.names", name=items[0].title, n=len(items) - 1), wrap=True))
        column.addWidget(label(t("many.how"), "small", wrap=True))
        column.addSpacing(8)
        if len(sounds) < len(items):
            column.addWidget(label(t("many.sound", n=len(sounds)) if sounds else t("many.nosound"), "small", wrap=True))
        if sounds:
            column.addWidget(label(t("tools"), "strong"))
            for tool in TOOLS:
                column.addWidget(button(t(f"tool.{tool}"), "flat", lambda name=tool: self.tool_asked.emit(name)))
        column.addSpacing(8)
        self.clear = button(t("many.clear"), "secondary", self.cleared.emit)
        column.addWidget(self.clear)
