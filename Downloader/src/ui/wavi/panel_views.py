"""Builds each view of the side panel and connects its buttons."""

from __future__ import annotations

from PyQt6.QtCore import QObject

from .file_view import FileView
from .many_view import ManyView
from .pitch_view import PitchView
from .settings_view import SettingsView
from .sites_view import SitesView
from .tags_view import TagsView
from .tool_view import ToolView
from .words import t


class PanelViews(QObject):
    def __init__(self, control, services: tuple):
        super().__init__(control)
        self._control = control
        self._config, self._history, self._versions, self._sign = services
        self._open = {"tools": False, "sign_in": False, "advanced": False, "versions": False}

    def build(self, view: str) -> None:
        views = {"file": self._file, "tool": self._tool, "tags": self._tags, "many": self._many}
        {**views, "settings": self._settings, "sites": self._sites}[view]()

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
        view.tags_asked.connect(control.open_tags)
        view.tools_toggled.connect(lambda on: self._open.update(tools=on))
        self._place(view, item.title, " · ".join(p for p in (item.site or t("row.local"), item.file_type()) if p))

    def _tool(self) -> None:
        control, items = self._control, [one for one in self._control.targets() if one.sound]
        if control.tool == "pitch":
            view = PitchView(items)
            view.started.connect(lambda choice: control.start_tool("pitch", choice))
            view.listen_asked.connect(lambda semis, speed: control.listen.start(items[0].path, semis, speed))
            view.listen_stopped.connect(control.listen.leave)
            control.listen.state.connect(view.show_listening)
        else:
            view = ToolView(control.tool, items)
            view.started.connect(control.start_tool)
        sub = items[0].title if len(items) == 1 else t("many.title", n=len(items))
        self._place(view, t(f"tool.{control.tool}"), sub, back=True)

    def _tags(self) -> None:
        control, item = self._control, self._control.item
        view = TagsView(item)
        view.save_asked.connect(control.save_tags)
        control.tag_file.loaded.connect(view.show_read)
        control.tag_file.read(item.path)
        self._place(view, t("tool.tags"), item.title, back=True)

    def _many(self) -> None:
        view = ManyView(self._control.items)
        view.tool_asked.connect(self._control.open_tool)
        view.cleared.connect(self._control.clear_many)
        self._place(view, t("many.title", n=len(self._control.items)))

    def _settings(self) -> None:
        view = SettingsView(self._config, self._versions, self._sign, self._open)
        view.changed.connect(self._control.setting_changed)
        self._place(view, t("settings"))

    def _sites(self) -> None:
        self._place(SitesView(), t("sites"))
