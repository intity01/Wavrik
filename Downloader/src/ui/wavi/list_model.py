"""Files shown in the list, newest first, with a name filter."""

from __future__ import annotations

from PyQt6.QtCore import QAbstractListModel, QModelIndex, Qt

from .items import FileItem
from .words import t

ITEM = Qt.ItemDataRole.UserRole


class FileModel(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.items: list[FileItem] = []
        self.shown: list[FileItem] = []
        self.query = ""
        self.marked: list[FileItem] = []

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.shown)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or index.row() >= len(self.shown):
            return None
        item = self.shown[index.row()]
        if role == ITEM:
            return item
        if role == Qt.ItemDataRole.DisplayRole:
            return item.title
        if role == Qt.ItemDataRole.AccessibleTextRole:
            percent = f"{int(item.percent)}%" if item.state == "load" else ""
            key = t("row.key", key=item.key) if item.key else ""
            chosen = t("list.chosen") if len(self.marked) > 1 and any(one is item for one in self.marked) else ""
            return ", ".join(part for part in (item.title, chosen, item.detail(), percent, key) if part)
        return None

    def set_marked(self, items: list[FileItem]) -> None:
        self.marked = items

    def set_items(self, items: list[FileItem]) -> None:
        self.beginResetModel()
        self.items = list(items)
        self.shown = self._filtered()
        self.endResetModel()

    def add(self, items: list[FileItem], at: int = 0) -> None:
        self.set_items([*self.items[:at], *items, *self.items[at:]])

    def remove(self, items: list[FileItem]) -> None:
        gone = {id(item) for item in items}
        self.set_items([item for item in self.items if id(item) not in gone])

    def replace(self, item: FileItem, others: list[FileItem]) -> None:
        at = self.items.index(item) if item in self.items else 0
        self.items = [x for x in self.items if x is not item]
        self.add(others, at)

    def set_query(self, text: str) -> None:
        query = text.strip().casefold()
        if query != self.query:
            self.query = query
            self.set_items(self.items)

    def changed(self, item: FileItem) -> None:
        index = self.index_of(item)
        if index.isValid():
            self.dataChanged.emit(index, index)

    def index_of(self, item: FileItem | None) -> QModelIndex:
        row = next((i for i, other in enumerate(self.shown) if other is item), -1)
        return self.index(row) if row >= 0 else QModelIndex()

    def find_link(self, url: str) -> FileItem | None:
        return next((item for item in self.items if url and item.url == url), None)

    def _filtered(self) -> list[FileItem]:
        q = self.query
        return [x for x in self.items if not q or q in x.title.casefold() or q.replace("#", "♯") == x.key.casefold()]
