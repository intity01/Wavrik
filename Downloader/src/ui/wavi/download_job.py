"""One running download and the row it belongs to."""

from __future__ import annotations

import time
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
        self.key = (item.url, item.preset)
        self.replaced = False  # True once the row has a newer try, which the row then follows.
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
        if not self.replaced:
            self.item.percent, self.item.seconds_left = percent, _seconds(eta)
            self._owner.changed.emit(self.item)

    def _status(self, _url: str, state: str, _message: str) -> None:
        if state in {"downloading", "processing"} and self.item.busy and not self.replaced:
            self.item.state, self.item.converting = "load", state == "processing"
            self._owner.changed.emit(self.item)

    def _failed(self, _url: str, message: str) -> None:
        self._error = message

    def _finished(self, _url: str, result) -> None:
        self._owner.settle(self, result, result.error or self._error)


def save_folder(config, item: FileItem) -> Path | None:
    """The folder this row saves to, or None when nothing can be written there."""
    try:
        folder = Path(config.getDownloadPath(getPreset(item.preset).media_type))
        probe = folder / f".write_test_{time.monotonic_ns()}"
        probe.touch()
        probe.unlink()
    except OSError:
        return None
    return folder


def _seconds(eta: str) -> int:
    total = 0
    for part in eta.split(":"):
        if not part.strip().isdigit():
            return 0
        total = total * 60 + int(part)
    return total
