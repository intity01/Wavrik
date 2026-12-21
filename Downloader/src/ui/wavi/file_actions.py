"""What can be done with a file in the list."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QFile, QObject, QPoint, pyqtSignal
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QMenu, QWidget

from src.services import history_edits
from src.services.history_records import local_audio_entry
from src.services.platform_actions import open_parent, open_path

from . import formats
from .downloads import Downloads
from .items import FileItem, from_entry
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
        if item.state == "ok":
            menu.addAction(t("row.open") + "\tEnter", lambda: self.opened.emit(item))
            menu.addAction(t("row.player"), lambda: self.launch(item))
            menu.addAction(t("row.folder"), lambda: self.folder(item))
        elif item.busy:
            menu.addAction(t("row.stop"), lambda: self.act("stop", item, point))
        else:
            menu.addAction(t("row.retry" if item.state == "fail" else "row.resume"), lambda: self._downloads.start(item))
        if item.url:
            menu.addAction(t("copy"), lambda: self.copy(item.url))
        menu.addSeparator()
        menu.addAction(t("row.remove") + "\tDelete", lambda: self.remove(item))
        if item.state == "ok":
            menu.addAction(t("row.trash") + "\tShift+Delete", lambda: self.trash(item))
        menu.exec(point)

    def act(self, action: str, item: FileItem, point: QPoint) -> None:
        if action == "more":
            self.menu(item, point)
        elif action == "retry":
            if not self._window.fixes.run(item):
                self._downloads.start(item)
        elif action == "stop":
            self._downloads.stop(item)
            self._toast.say(t("toast.stopped"), t("row.resume"), lambda: self._downloads.start(item))

    def copy(self, url: str) -> None:
        QGuiApplication.clipboard().setText(url)
        self._toast.say(t("copied"))

    def launch(self, item: FileItem) -> None:
        if item.state == "ok" and not (item.path and open_path(item.path)):
            self._toast.say(t("toast.gone"))

    def folder(self, item: FileItem) -> None:
        self.show_in_folder(item.path)

    def show_in_folder(self, path: str) -> None:
        if not open_parent(path):
            self.say_gone()

    def say_gone(self) -> None:
        self._toast.say(t("toast.gone"))

    def remove(self, item: FileItem) -> None:
        if item.busy:
            self._downloads.stop(item)
        row = self._model.items.index(item)
        place = [-1]

        def run() -> None:
            self.released.emit(item)
            place[0] = history_edits.remove(self._history, item.entry)
            self._model.remove([item])

        def back() -> None:
            history_edits.restore(self._history, item.entry, place[0])
            self._model.add([item], row)

        self.steps.do(run, back)
        words = "toast.removed" if item.state == "ok" else "toast.removed.plain"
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
        good = [p for p in paths if Path(p).suffix.lower() in formats.SOUND_EXTS | formats.CLIP_EXTS and Path(p).is_file()]
        known = {item.path.lower() for item in self._model.items if item.path}
        fresh = [p for p in good if p.lower() not in known]
        if fresh:
            self._model.add([self._local(p) for p in fresh])
        self._toast.say(t("toast.added", n=len(good)) if good else t("toast.wrong"))
        if len(good) == 1:
            self.opened.emit(next(i for i in self._model.items if i.path.lower() == good[0].lower()))

    def _local(self, path: str) -> FileItem:
        entry = local_audio_entry(path, self._history.getCachedAnalysis(path) or {})
        if Path(path).suffix.lower() in formats.CLIP_EXTS:
            entry["mediaType"] = "video"
        return from_entry(history_edits.add_file(self._history, entry))
