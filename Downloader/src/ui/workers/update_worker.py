"""Background workers for GitHub update checks and downloads."""

from __future__ import annotations

from pathlib import Path
from threading import Event

from PyQt6.QtCore import QObject, QRunnable, pyqtSignal

from src.core.updater import UpdateError


_GENERIC_ERROR = "The update could not be completed. Check your connection and disk space, then try again."


class UpdateSignals(QObject):
    checked = pyqtSignal(object)
    downloaded = pyqtSignal(str)
    progress = pyqtSignal(int, int)
    error = pyqtSignal(str)


class CheckUpdateWorker(QRunnable):
    def __init__(self, manager, signals: UpdateSignals):
        super().__init__()
        self._manager = manager
        self._signals = signals

    def run(self) -> None:
        try:
            self._signals.checked.emit(self._manager.checkForUpdates())
        except UpdateError as exc:
            self._signals.error.emit(str(exc))
        except Exception:
            self._signals.error.emit(_GENERIC_ERROR)


class DownloadUpdateWorker(QRunnable):
    def __init__(self, manager, info, output_dir: Path, signals: UpdateSignals, cancelled: Event | None = None):
        super().__init__()
        self._manager = manager
        self._info = info
        self._outputDir = output_dir
        self._signals = signals
        self._cancelled = cancelled or Event()

    def run(self) -> None:
        try:
            path = self._manager.downloadVerified(
                self._info,
                self._outputDir,
                self._progress,
            )
            self._signals.downloaded.emit(str(path))
        except UpdateError as exc:
            self._signals.error.emit(str(exc))
        except Exception:
            self._signals.error.emit(_GENERIC_ERROR)

    def _progress(self, written: int, total: int) -> None:
        """Runs between chunks, so raising here stops the transfer and removes the partial file."""
        if self._cancelled.is_set():
            raise UpdateError("The update download was cancelled.")
        self._signals.progress.emit(written, total)
