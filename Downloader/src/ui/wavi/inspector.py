"""Read names, lengths and pictures of links in the background."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal

from src.domain import site_match
from src.ui.workers.meta_worker import MetaWorker
from src.ui.workers.signals import WorkerSignals

from .formats import SOUND_EXTS
from .thumbs import Thumbs


@dataclass(frozen=True)
class LinkMeta:
    title: str
    by: str = ""
    duration: float = 0
    height: int = 0
    sound: bool = False
    image: str = ""
    count: int = 0
    entries: list[dict] = field(default_factory=list)


class _NoPool:
    """Pictures are fetched by Thumbs, so the metadata worker must not fetch them too."""

    def start(self, _worker) -> None:
        return


class _WarmUp(QRunnable):
    def run(self) -> None:
        site_match.warm_up()


class Inspector(QObject):
    ready = pyqtSignal(str, object)
    failed = pyqtSignal(str, str)
    sites_loaded = pyqtSignal()

    def __init__(self, downloader, thumbs: Thumbs, parent=None):
        super().__init__(parent)
        self._downloader, self._thumbs = downloader, thumbs
        self._running: dict[str, tuple[MetaWorker, WorkerSignals]] = {}
        self._known: dict[str, LinkMeta] = {}
        self._held: set[str] = set()
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(3)

    def warm_up(self) -> None:
        self._pool.start(_WarmUp())

    def get(self, url: str) -> LinkMeta | None:
        return self._known.get(url)

    def read(self, url: str, hold: bool = False) -> None:
        """With `hold` a row of the list waits for the answer, so clearing the link field does not stop it."""
        if hold:
            self._held.add(url)
        if url in self._running:
            return
        signals = WorkerSignals(self)
        signals.metaReady.connect(self._read)
        signals.playlistDetected.connect(self._read_list)
        signals.error.connect(self._failed)
        worker = MetaWorker(url, self._downloader, signals, _NoPool())
        self._running[url] = (worker, signals)
        self._pool.start(worker)

    def cancel(self, url: str) -> None:
        if url not in self._held and (job := self._running.pop(url, None)):
            job[0].cancel()
            job[1].blockSignals(True)  # Its answer could be taken for the one of a newer read.

    def _read(self, url: str, raw: dict) -> None:
        title = str(raw.get("title") or "Untitled")
        image = str(raw.get("thumbnail") or "")
        sound = raw.get("kind") == "audio" or ("kind" not in raw and Path(title).suffix.lower() in SOUND_EXTS)
        meta = LinkMeta(
            title=title, by=str(raw.get("uploader") or "").replace("Unknown creator", ""),
            duration=float(raw.get("duration") or 0), height=int(raw.get("height") or 0), sound=sound, image=image,
        )
        self._settle(url, meta)

    def _read_list(self, url: str, title: str, count: int, entries: list[dict]) -> None:
        image = next((str(e["thumbnail"]) for e in entries if e.get("thumbnail")), "")
        self._settle(url, LinkMeta(title=title, image=image, count=max(count or 0, len(entries)), entries=list(entries)))

    def _settle(self, url: str, meta: LinkMeta) -> None:
        if self._running.pop(url, None) is None:
            return
        self._held.discard(url)
        self._known[url] = meta
        self._thumbs.fetch(url, meta.image)
        self.ready.emit(url, meta)

    def _failed(self, url: str, message: str) -> None:
        self._held.discard(url)
        if self._running.pop(url, None) is not None:
            self.failed.emit(url, message)

    def cleanup(self) -> None:
        self._held.clear()
        for url in list(self._running):
            self.cancel(url)
        self._pool.clear()
        self._pool.waitForDone(2000)
