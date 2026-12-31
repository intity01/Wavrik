"""Choosing rows (Ctrl+click or Ctrl+Space adds or takes out one, Shift picks every row up to it), and
starting a sound tool on them."""

from __future__ import annotations

from PyQt6.QtCore import QObject

from . import voice
from .items import FileItem
from .words import t


class Choosing(QObject):
    def __init__(self, window, model, add):
        super().__init__(window)
        self._window, self._model, self._add = window, model, add
        self._anchor: FileItem | None = None
        window.files.chosen.connect(self.choose)
        window.control.tool_started.connect(self.start_tool)

    def start_tool(self, sources: list[FileItem], tool: str, choice: str) -> None:
        rows = [self._window.tools.create(source, tool, choice) for source in sources if source.sound]
        rows = [row for row in rows if row]  # A file already of the type asked for is left out.
        self._add(rows)
        for row in rows:
            self._window.tools.start(row)
        self._window.toast.say(t("many.started", n=len(rows)) if len(rows) > 1 else t("tool.started"))

    def choose(self, item: FileItem, how: str) -> None:
        if item.state != "ok" or item.gone:
            return  # Only finished files can be worked on.
        now = self._window.control.marked()
        shown = self._model.shown
        if how == "range" and self._anchor in shown and item in shown:
            first, last = sorted((shown.index(self._anchor), shown.index(item)))
            self._apply([one for one in shown[first:last + 1] if one.state == "ok" and not one.gone])
            return
        self._anchor = item
        self._apply([one for one in now if one is not item] if item in now else [*now, item])

    def _apply(self, items: list[FileItem]) -> None:
        control = self._window.control
        if len(items) > 1:
            control.open_many(items)
            voice.say(self._window.files, t("many.title", n=len(items)))
        elif items:
            control.open_file(items[0])
        else:
            control.close()
