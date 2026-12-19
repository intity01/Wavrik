"""Decides what the side panel shows."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QAbstractButton

from .file_actions import FileActions
from .items import FileItem
from .key_reader import KeyReader
from .panel_views import PanelViews
from .player import Player
from .side_panel import SidePanel


class PanelControl(QObject):
    """`view` is "", file, tool, settings or sites."""

    changed = pyqtSignal()
    setting_changed = pyqtSignal(str)
    tool_started = pyqtSignal(object, str, str)

    def __init__(self, panel: SidePanel, actions: FileActions, keys: KeyReader, services: tuple, parent=None):
        super().__init__(parent)
        self.panel, self.actions, self._keys = panel, actions, keys
        self.view, self.item, self.tool, self._before = "", None, "", ""
        self.widget = None
        self.views = PanelViews(self, services)
        self.player = Player(self)
        self.player.changed.connect(self._show_playing)
        panel.closed.connect(self.close)
        panel.went_back.connect(self.back)
        keys.done.connect(lambda item, _found: self._show_key() if item is self.item else None)

    def _show(self, view: str) -> None:
        self.view = view
        if view:
            self.views.build(view)
        else:
            self.widget = None
        self._show_key()
        self._show_playing()
        self.panel.setVisible(bool(view))
        self.changed.emit()

    def refresh(self) -> None:
        """Build the open view again, and keep the focus where it was."""
        buttons = self.panel.findChildren(QAbstractButton)
        place = next((i for i, one in enumerate(buttons) if one.hasFocus()), -1)
        if self.view:
            self._show(self.view)
        if place >= 0 and (buttons := self.panel.findChildren(QAbstractButton))[place:]:
            buttons[place].setFocus()
        self.views.refresh()

    def open_file(self, item: FileItem) -> None:
        if item.state != "ok":
            return
        if not Path(item.path).is_file():
            self.actions.say_gone()
            return
        if item is not self.item:
            self.player.load(item.path)
        self.item, item.is_new = item, False
        self._keys.read(item, first=True)
        self._show("file")

    def toggle_file(self, item: FileItem) -> None:
        self.close() if self.view == "file" and item is self.item else self.open_file(item)

    def toggle_settings(self) -> None:
        if self.view == "settings":
            self._show(self._before)
        else:
            self._before = "file" if self.view in {"file", "tool"} else ""
            self._show("settings")

    def open_settings(self, section: str) -> None:
        """Show one part of the settings, opened."""
        self.views.open_section(section)
        if self.view != "settings":
            self._before = "file" if self.view in {"file", "tool"} else ""
        self._show("settings")
        self.panel.setFocus()

    def open_sites(self) -> None:
        self._show("sites")
        self.widget.find.setFocus()

    def open_tool(self, tool: str) -> None:
        self.tool = tool
        self._show("tool")
        self.panel.back.setFocus()

    def start_tool(self, tool: str, choice: str) -> None:
        self._show("file")
        self.tool_started.emit(self.item, tool, choice)

    def back(self) -> None:
        self._show("file")
        self.widget.tools.head.setFocus()

    def close(self) -> None:
        self.player.stop()
        self._show("")

    def release(self, item: FileItem) -> None:
        """Let go of a file that is about to leave the list."""
        if item is not self.item:
            return
        self.player.load(None)
        self.item, self._before = None, ""
        if self.view in {"file", "tool"}:
            self._show("")

    def _show_key(self) -> None:
        if self.view == "file":
            self.widget.show_key(self._keys.reading(self.item))

    def _show_playing(self) -> None:
        if self.view == "file":
            self.widget.show_playing(self.player.playing)
            self.widget.show_position(self.player.seconds)

    def cleanup(self) -> None:
        self.player.load(None)
        self.views.cleanup()
