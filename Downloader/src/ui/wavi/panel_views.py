"""Builds each view of the side panel and connects its buttons."""

from __future__ import annotations

from PyQt6.QtCore import QObject

from src.ui.components.audio_tag_dialog import AudioTagDialog

from .file_view import FileView
from .settings_view import SettingsView
from .sites_view import SitesView
from .tool_view import ToolView
from .tools_window import ToolsWindow
from .words import t


class PanelViews(QObject):
    def __init__(self, control, services: tuple):
        super().__init__(control)
        self._control = control
        self._config, self._history, self._versions, self._sign = services
        self._open = {"tools": False, "sign_in": False, "advanced": False, "versions": False}
        self._tools_window: ToolsWindow | None = None

    def build(self, view: str) -> None:
        {"file": self._file, "tool": self._tool, "settings": self._settings, "sites": self._sites}[view]()

    def open_section(self, name: str) -> None:
        self._open[name] = True

    def _place(self, view, title: str, sub: str = "", back: bool = False) -> None:
        self._control.widget = view
        self._control.panel.show_view(view, title, sub, back)

    def _file(self) -> None:
        control, item = self._control, self._control.item
        view = FileView(item, self._open["tools"])
        view.play_asked.connect(control.player.toggle)
        view.seek_asked.connect(control.player.seek)
        view.launch_asked.connect(lambda: control.actions.launch(item))
        view.folder_asked.connect(lambda: control.actions.folder(item))
        view.tool_asked.connect(control.open_tool)
        view.tags_asked.connect(lambda: self._tags(item))
        view.all_tools_asked.connect(self._all_tools)
        view.tools_toggled.connect(lambda on: self._open.update(tools=on))
        self._place(view, item.title, " · ".join(p for p in (item.site or t("row.local"), item.file_type()) if p))

    def _tool(self) -> None:
        view = ToolView(self._control.tool, self._control.item.path)
        view.started.connect(self._control.start_tool)
        self._place(view, t(f"tool.{self._control.tool}"), self._control.item.title, back=True)

    def _settings(self) -> None:
        view = SettingsView(self._config, self._versions, self._sign, self._open)
        view.changed.connect(self._control.setting_changed)
        self._place(view, t("settings"))

    def _sites(self) -> None:
        self._place(SitesView(), t("sites"))

    def _tags(self, item) -> None:
        self._control.player.load(None)  # The file cannot be written while it is being played.
        AudioTagDialog(item.path, self._control.panel.window()).exec()
        self._control.player.load(item.path)

    def _all_tools(self) -> None:
        self._control.player.stop()
        if self._tools_window is None:
            self._tools_window = ToolsWindow(self._config, self._history, self._control.panel.window())
        self._tools_window.open(self._control.item)

    def refresh(self) -> None:
        if self._tools_window:
            self._tools_window.refresh()

    def cleanup(self) -> None:
        if self._tools_window:
            self._tools_window.cleanup()
