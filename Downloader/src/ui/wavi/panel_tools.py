"""The panel's sound tool steps: choose a tool, hear a sample, start it; edit the name; work on several files."""

from __future__ import annotations

from src.services import history_edits

from .items import FileItem
from .words import t


class PanelTools:
    """Part of PanelControl. `items` holds the chosen files when there are two or more, else it is empty."""

    items: list[FileItem]
    _saving: dict[str, FileItem]

    def targets(self) -> list[FileItem]:
        return list(self.items) if self.items else [self.item] if self.item else []

    def marked(self) -> list[FileItem]:
        """The rows the list shows as open or chosen."""
        return list(self.items) if self.items else [self.item] if self.view in {"file", "tool", "tags"} else []

    def open_many(self, items: list[FileItem]) -> None:
        self.player.stop()
        self.items = list(items)
        self._show("many")

    def clear_many(self) -> None:
        self.items = []
        self._show("")

    def open_tool(self, tool: str) -> None:
        if not any(item.sound for item in self.targets()):
            return
        self.tool = tool
        self._show("tool")
        self.panel.back.setFocus()

    def start_tool(self, tool: str, choice: str) -> None:
        self.tool_started.emit(self.targets(), tool, choice)
        if self.items:
            self.clear_many()
        else:
            self._show("file")

    def back(self) -> None:
        if self.items:
            self._show("many")
            return
        came_from = self.view
        self._show("file")
        if came_from == "tool":
            self.widget.tools.head.setFocus()

    def open_tags(self) -> None:
        self._show("tags")
        self.panel.back.setFocus()

    def save_tags(self, values) -> None:
        self._saving[self.item.path] = self.item
        self.player.load(None)  # The file is written over, which Windows refuses while it is open.
        self.tag_file.write(values)

    def _tags_saved(self, path: str, values) -> None:
        item = self._saving[path]
        is_open = item is self.item  # Else another file was opened meanwhile, and it is already in the player.
        if is_open:
            self.player.load(path)
        facts = {"title": values.title} if values.title else {}
        if values.cover_path:
            item.thumb = facts["thumbnailPath"] = values.cover_path
        item.title = values.title or item.title
        history_edits.update(self._history, item.entry, facts)
        self.told.emit(t("tags.saved"), item)
        if is_open and self.view == "tags":
            self._show("file")

    def _tags_failed(self, path: str, operation: str) -> None:
        is_open = self.item is not None and self.item.path == path
        if operation == "load":
            if is_open and self.view == "tags":
                self.widget.show_tags(None)
            return
        item = self._saving[path]
        if is_open:
            self.player.load(path)
        if is_open and self.view == "tags":
            self.widget.show_failed()
        else:
            self.told.emit(t("tags.fail.save"), item)
