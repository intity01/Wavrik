"""Finds out which finished files were moved or deleted outside the app."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QObject, QRunnable, Qt, QThreadPool, pyqtSignal
from PyQt6.QtGui import QGuiApplication


class _Look(QRunnable):
    """A disk that sleeps or sits on a network can be slow, so this never runs in the window's thread."""

    def __init__(self, paths: list[str], found):
        super().__init__()
        self._paths, self._found = paths, found

    def run(self) -> None:
        gone = {path for path in self._paths if not _is_there(path)}
        try:
            self._found.emit(gone)
        except RuntimeError:
            return  # The window closed while the disk was being read.


class Missing(QObject):
    """Looks when the app opens and each time the user comes back to it."""

    found = pyqtSignal(object)

    def __init__(self, model, parent=None):
        super().__init__(parent)
        self._model, self._busy, self._again = model, False, False
        self._seen: dict[int, object] = {}  # Which record each row had when the look began.
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)
        self.found.connect(self._mark)
        QGuiApplication.instance().applicationStateChanged.connect(self._returned)

    def look(self) -> None:
        paths = [item.path for item in self._model.items if item.state == "ok" and item.path]
        self._again = self._busy
        if paths and not self._busy:
            self._busy = True
            self._seen = {id(item): item.entry for item in self._model.items}
            self._pool.start(_Look(paths, self.found))

    def _returned(self, state: Qt.ApplicationState) -> None:
        if state == Qt.ApplicationState.ApplicationActive:
            self.look()

    def _mark(self, gone: set[str]) -> None:
        self._busy = False
        for item in self._model.items:
            if self._seen.get(id(item)) is not item.entry:
                continue  # Downloaded again meanwhile.
            is_gone = item.state == "ok" and item.path in gone
            if item.gone != is_gone:
                item.gone, item.is_new = is_gone, item.is_new and not is_gone  # New files are shown in green.
                self._model.changed(item)
        if self._again:
            self.look()

    def cleanup(self) -> None:
        self._pool.clear()
        self._pool.waitForDone(500)


def _is_there(path: str) -> bool:
    try:
        return Path(path).is_file()
    except OSError:
        return False
