"""One running download and the row it belongs to."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QObject

from src.domain.models import DownloadJobConfig
from src.domain.presets import getPreset
from src.ui.workers.download_worker import DownloadWorker
from src.ui.workers.signals import WorkerSignals

from .items import FileItem


class Job(QObject):
    """Listens to one worker for `owner`, the Downloads object."""

    def __init__(self, owner, item: FileItem, folder: Path):
        super().__init__(owner)
        self._owner, self.item, self._error = owner, item, ""
        signals = WorkerSignals(self)
        signals.progress.connect(self._progress)
        signals.status.connect(self._status)
        signals.error.connect(self._failed)
        signals.finished.connect(self._finished)
        self.worker = DownloadWorker(DownloadJobConfig(
            url=item.url, downloader=owner.downloader, preset=getPreset(item.preset), output_dir=folder,
            signals=signals, history=owner.history, title=item.title, engine=owner.config.get("downloadEngine", "auto"),
        ))

    def _progress(self, _url: str, percent: float, _speed: str, eta: str) -> None:
        self.item.percent, self.item.seconds_left = percent, _seconds(eta)
        self._owner.changed.emit(self.item)

    def _status(self, _url: str, state: str, _message: str) -> None:
        if state in {"downloading", "processing"} and self.item.busy:
            self.item.state, self.item.converting = "load", state == "processing"
            self._owner.changed.emit(self.item)

    def _failed(self, _url: str, message: str) -> None:
        self._error = message

    def _finished(self, _url: str, result) -> None:
        self._owner.settle(self, result, result.error or self._error)


def _seconds(eta: str) -> int:
    total = 0
    for part in eta.split(":"):
        if not part.strip().isdigit():
            return 0
        total = total * 60 + int(part)
    return total
