"""What can be done with a file in the list."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QFile, QObject, QPoint, pyqtSignal
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QMenu, QWidget

from src.services import history_edits
from src.services.platform_actions import open_parent, open_path

from . import local_files, unfinished
from .downloads import Downloads
from .items import FileItem
from .list_model import FileModel
from .toast import Toast, ask
from .undo import UndoStack
from .words import t


class FileActions(QObject):
    opened = pyqtSignal(object)
    released = pyqtSignal(object)

    def __init__(self, parts: tuple[FileModel, Downloads, Toast], history, window: QWidget):
        super().__init__(window)
        self._model, self._downloads, self._toast = parts
        self._history, self._window = history, window
        self.steps = UndoStack()

    def menu(self, item: FileItem, point: QPoint) -> None:
        menu = QMenu(self._window)
        if item.lost:
            menu.addAction(t("row.again"), lambda: self._again(item))
        elif item.state == "ok" and not item.gone:
            menu.addAction(t("row.open") + "\tEnter", lambda: self.opened.emit(item))
            menu.addAction(t("row.player"), lambda: self.launch(item))
            menu.addAction(t("row.folder"), lambda: self.folder(item))
        elif item.busy:
            menu.addAction(t("row.stop"), lambda: self.act("stop", item, point))
        elif item.state != "ok":
            menu.addAction(t("row.retry" if item.state == "fail" else "row.resume"), lambda: self._downloads.start(item))
        if item.url:
            menu.addAction(t("copy"), lambda: self.copy(item.url))
        menu.addSeparator()
        menu.addAction(t("row.remove") + "\tDelete", lambda: self.remove(item))
        if item.state == "ok" and not item.gone:
            menu.addAction(t("row.trash") + "\tShift+Delete", lambda: self.trash(item))
        menu.exec(point)

    def act(self, action: str, item: FileItem, point: QPoint) -> None:
        if action == "more":
            self.menu(item, point)
        elif action == "retry":
            if not self._window.fixes.run(item):
                self._again(item)
        elif action == "stop":
            self._downloads.stop(item)
            self._toast.say(t("toast.stopped"), t("row.resume"), lambda: self._downloads.start(item))

    def _again(self, item: FileItem) -> None:
        if item.gone:
            self.released.emit(item)  # The panel still shows the file that went away.
        self._downloads.start(item)

    def copy(self, url: str) -> None:
        QGuiApplication.clipboard().setText(url)
        self._toast.say(t("copied"))

    def launch(self, item: FileItem) -> None:
        if item.state == "ok" and not (item.path and open_path(item.path)):
            self.say_gone()

    def folder(self, item: FileItem) -> None:
        self.show_in_folder(item.path)

    def show_in_folder(self, path: str) -> None:
        if not open_parent(path):
            self.say_gone()

    def say_gone(self) -> None:
        self._toast.say(t("toast.gone"))
        self._window.missing.look()  # The row then offers to download it again.

    def remove(self, item: FileItem) -> None:
        row = self._model.items.index(item)
        place = [-1]
        words = "toast.removed" if item.state == "ok" else "toast.removed.plain"

        def run() -> None:
            if item.busy:
                self._downloads.stop(item)
            self.released.emit(item)
            place[0] = history_edits.remove(self._history, item.entry)
            self._model.remove([item])

        def back() -> None:
            if item.entry is None:  # It was removed before it had come to a stop.
                unfinished.keep(self._history, [item], item.error)
            history_edits.restore(self._history, item.entry, max(place[0], 0))
            self._model.add([item], row)

        self.steps.do(run, back)
        self._toast.say(t(words), t("undo"), self.undo)

    def trash(self, item: FileItem) -> None:
        if item.state != "ok" or not item.path:
            return
        if not Path(item.path).is_file():
            self._toast.say(t("toast.gone"))
            return
        if not ask(self._window, t("trash.title"), t("trash.text", title=item.title), t("trash.ok")):
            return
        self.released.emit(item)
        moved = QFile.moveToTrash(item.path)
        if not (moved[0] if isinstance(moved, tuple) else moved):
            self._toast.say(t("toast.trash.failed"))
            return
        history_edits.remove(self._history, item.entry)
        self._model.remove([item])
        self._toast.say(t("toast.trashed"))

    def undo(self) -> None:
        self._toast.say(*((t("toast.undone"), t("redo"), self.redo) if self.steps.undo() else (t("toast.no.undo"),)))

    def redo(self) -> None:
        if self.steps.redo():
            self._toast.say(t("toast.removed.plain"), t("undo"), self.undo)
        else:
            self._toast.say(t("toast.no.redo"))

    def add_files(self, paths: list[str]) -> None:
        good = local_files.usable(paths)
        local_files.add(self._model, self._history, good)
        self._toast.say(t("toast.added", n=len(good)) if good else t("toast.wrong"))
        if len(good) == 1:
            self.opened.emit(local_files.find(self._model, good[0]))
