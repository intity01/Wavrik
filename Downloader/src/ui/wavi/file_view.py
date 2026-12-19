"""Panel view of one file: listen, see the key, open the folder, reach the sound tools."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from .controls import Section, SeekBar
from .items import FileItem
from .sound_tools import TOOLS
from .widgets import button, icon_button, label, set_icon
from .words import clock, t


class FileView(QWidget):
    play_asked = pyqtSignal()
    seek_asked = pyqtSignal(int)
    launch_asked = pyqtSignal()
    folder_asked = pyqtSignal()
    tool_asked = pyqtSignal(str)
    tags_asked = pyqtSignal()
    all_tools_asked = pyqtSignal()
    tools_toggled = pyqtSignal(bool)

    def __init__(self, item: FileItem, tools_open: bool):
        super().__init__()
        self.item = item
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(0, 0, 0, 0)
        self.column.setSpacing(16)
        if item.sound:
            self.column.addLayout(self._player())
            self.column.addLayout(self._facts())
        else:
            self.column.addWidget(button(t("row.player"), "secondary", self.launch_asked.emit))
        self.column.addWidget(button(t("row.folder"), "secondary", self.folder_asked.emit))
        self.tools = self._tools(tools_open) if item.sound else None

    def _player(self) -> QHBoxLayout:
        self.play = icon_button("play", t("play"), self.play_asked.emit)
        self.bar = SeekBar()
        self.bar.setAccessibleName(t("position"))
        self.bar.setMaximum(max(1, int(self.item.duration)))
        self.bar.sought.connect(self.seek_asked)
        self.time = label(clock(0), "small")
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        row.addWidget(self.play)
        row.addWidget(self.bar, 1)
        row.addWidget(self.time)
        return row

    def _facts(self) -> QVBoxLayout:
        self.key, self.bpm = label("", "big"), label("", "big")
        self.note = label("", "small", wrap=True)
        row = QHBoxLayout()
        row.setSpacing(32)
        self._pairs = []
        for name, value in (("key", self.key), ("bpm", self.bpm)):
            pair = QWidget()
            column = QVBoxLayout(pair)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(0)
            column.addWidget(label(t(name), "small"))
            column.addWidget(value)
            row.addWidget(pair)
            self._pairs.append(pair)
        row.addStretch(1)
        facts = QVBoxLayout()
        facts.setSpacing(0)
        facts.addLayout(row)
        facts.addWidget(self.note)
        return facts

    def show_key(self, reading: bool) -> None:
        if not self.item.sound:
            return
        for pair in self._pairs:
            pair.setVisible(bool(self.item.key))
        self._pairs[1].setVisible(bool(self.item.key and self.item.bpm))
        self.key.setText(self.item.key)
        self.bpm.setText(str(round(self.item.bpm)))
        self.note.setText("" if self.item.key else t("reading" if reading else "key.none"))
        self.note.setVisible(not self.item.key)
        self.bar.setMaximum(max(1, int(self.item.duration)))

    def _tools(self, is_open: bool) -> Section:
        section = Section(t("tools"))
        for tool in TOOLS:
            section.rows.addWidget(button(t(f"tool.{tool}"), "flat", lambda name=tool: self.tool_asked.emit(name)))
        section.rows.addWidget(button(t("tool.tags"), "flat", self.tags_asked.emit))
        section.rows.addWidget(button(t("tools.all"), "flat", self.all_tools_asked.emit))
        section.head.setChecked(is_open)
        section.toggled.connect(self.tools_toggled)
        self.column.addWidget(section)
        return section

    def show_playing(self, playing: bool) -> None:
        if self.item.sound:
            set_icon(self.play, "pause" if playing else "play", t("pause" if playing else "play"))

    def show_position(self, seconds: float) -> None:
        if self.item.sound:
            if not self.bar.isSliderDown():
                self.bar.setValue(int(seconds))
            self.time.setText(clock(seconds))
