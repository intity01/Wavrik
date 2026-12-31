"""Start, stop and repeat downloads, and keep their rows up to date."""

from __future__ import annotations

from PyQt6.QtCore import QObject, QThreadPool, pyqtSignal

from src.domain.models import JobState
from src.domain.presets import getPreset
from src.services import history_edits

from . import formats, unfinished
from .download_job import Job, save_folder
from .inspector import Inspector, LinkMeta
from .items import FileItem
from .turns import Turns

_FOLDER_ERROR = "Cannot access save location. Choose another folder."


class Downloads(QObject):
    changed = pyqtSignal(object)
    finished = pyqtSignal(object)
    expanded = pyqtSignal(object, object)

    def __init__(self, services: tuple, inspector: Inspector, parent=None):
        super().__init__(parent)
        self.config, self.downloader, self.history = services
        self._inspector = inspector
        self._jobs: dict[int, Job] = {}
        self._reading: dict[str, list[FileItem]] = {}
        self._pool = QThreadPool(self)
        self._turns = Turns(self._pool)
        self.is_listed = lambda _item: True
        self.set_limit()
        inspector.ready.connect(self._read)
        inspector.failed.connect(self._unreadable)

    def set_limit(self) -> None:
        self._pool.setMaxThreadCount(int(self.config.get("maxConcurrentDownloads", 2)))

    def create(self, link: tuple[str, str, str], meta: LinkMeta | None, preset: str) -> list[FileItem]:
        """Make rows for (address, site, short name). Without `meta` the row waits until the link is read."""
        url, site, name = link
        if meta is None:
            return [FileItem(title=name, url=url, site=site, state="read", preset=preset, unread=True)]
        if meta.entries:
            return [FileItem(
                title=str(entry.get("title") or "Untitled"), url=entry["url"], site=site, state="queue", preset=preset,
                duration=float(entry.get("duration") or 0),
            ) for entry in meta.entries]
        item = FileItem(title=meta.title, url=url, site=site, state="queue", preset=preset)
        _fill(item, meta)
        return [item]

    def start(self, item: FileItem) -> None:
        before = self._jobs.get(id(item))
        if (before and not before.worker.cancelled) or item in self._reading.get(item.url, []):
            return  # Already under way: the row and the message below both offer to resume.
        if before:  # It was stopped, but may need a moment to let go of its file. The row now follows the new try.
            before.replaced = before.worker.recorded = True
            del self._jobs[id(item)]
        history_edits.remove(self.history, item.entry)  # This try takes the place of the one before it.
        if item.gone:
            item.gone, item.path = False, ""
        item.entry = None
        if item.unread:
            item.state = "read"
            self.changed.emit(item)
            self._reading.setdefault(item.url, []).append(item)
            return self._inspector.read(item.url, hold=True)
        item.state, item.percent, item.seconds_left, item.error = "queue", 0, 0, ""
        folder = save_folder(self.config, item)
        if folder is None:
            item.state, item.error = "fail", _FOLDER_ERROR
            unfinished.keep(self.history, [item], _FOLDER_ERROR)
            return self.changed.emit(item)
        job = self._jobs[id(item)] = Job(self, item, folder)
        self._turns.add(job)
        self.changed.emit(item)

    def stop(self, item: FileItem) -> None:
        waiting = self._reading.get(item.url, [])
        if item in waiting:
            waiting.remove(item)
            unfinished.keep(self.history, [item])
        if job := self._jobs.get(id(item)):
            job.worker.cancel()
            if self._turns.take_back(job):
                job.worker.run()  # A cancelled worker only records that it was stopped.
        if item.busy:
            item.state = "stop"
            self.changed.emit(item)

    def settle(self, job: Job, result, error: str) -> None:
        item = job.item
        job.deleteLater()
        if job.replaced:
            return self._turns.done(job)
        del self._jobs[id(item)]
        path = str(result.file_path or "")
        item.state = {JobState.COMPLETED: "ok", JobState.CANCELLED: "stop"}.get(result.state, "fail")
        item.path, item.error, item.converting = path if item.state == "ok" else "", error, False
        if item.height and (cap := getPreset(item.preset).video_height):
            item.height = min(item.height, cap)
        item.is_new = item.state == "ok"
        details = {"duration": item.duration, "height": item.height} if item.is_new else {}
        item.entry = history_edits.add_detail(self.history, (*_name(item), path), details)
        self._turns.done(job)
        self.changed.emit(item)
        self.finished.emit(item)

    def _read(self, url: str, meta: LinkMeta) -> None:
        for item in self._reading.pop(url, []):
            made = self.create((url, item.site, item.title), meta, item.preset)
            if meta.entries:
                self.expanded.emit(item, made)
            else:
                _fill(item, meta)
                item.title, item.unread, made = meta.title, False, [item]
            for each in made:
                self.start(each)

    def _unreadable(self, url: str, message: str) -> None:
        unfinished.keep(self.history, rows := self._reading.pop(url, []), message)
        for item in rows:
            item.state, item.error = "fail", message
            self.changed.emit(item)

    def cleanup(self) -> None:
        for job in list(self._jobs.values()):
            job.worker.cancel()
        self._turns.clear()
        self._pool.waitForDone(3000)
        unfinished.keep_open(self.history, list(self._jobs.values()), sum(self._reading.values(), []), self.is_listed)
        self._reading.clear()


def _name(item: FileItem) -> tuple[str, str]:
    """What the history calls this link and file type."""
    return item.url, getPreset(item.preset).label


def _fill(item: FileItem, meta: LinkMeta) -> None:
    item.duration, item.height = meta.duration, meta.height
    if meta.sound and not formats.is_sound(item.preset):
        item.preset = formats.DEFAULT
