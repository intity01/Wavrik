"""Takes back the last start, also when its link turned out to be a whole list."""

from __future__ import annotations

from src.services import history_edits

from .items import FileItem


class TakeBack:
    def __init__(self, downloads, model, history):
        self._downloads, self._model, self._history = downloads, model, history
        self.rows: list[FileItem] = []

    def replaced(self, item: FileItem, rows: list[FileItem]) -> None:
        if item in self.rows:
            self.rows = [row for row in self.rows if row is not item] + rows

    def run(self) -> None:
        """Files that are already done stay."""
        gone = [row for row in self.rows if row.state != "ok"]
        for row in gone:
            self._downloads.stop(row)
            history_edits.remove(self._history, row.entry)
        self._model.remove(gone)
