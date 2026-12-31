"""Read the key and tempo of sound files, one file at a time."""

from __future__ import annotations

from PyQt6.QtCore import QObject, QThreadPool, pyqtSignal

from src.ui.workers.audio_worker import AnalyzeAudioWorker, AudioToolSignals

from .items import FileItem, short_key


class KeyReader(QObject):
    """`done` carries the row and whether a key was found."""

    done = pyqtSignal(object, bool)

    def __init__(self, history, parent=None):
        super().__init__(parent)
        self._history = history
        self._running: dict[str, tuple[FileItem, AnalyzeAudioWorker, AudioToolSignals]] = {}
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)

    def read(self, item: FileItem, first: bool = False) -> None:
        if not item.path or not item.sound or item.key or item.path in self._running:
            return
        signals = AudioToolSignals(self)
        signals.analyzed.connect(lambda result, p=item.path: self._read(p, result))
        signals.error.connect(lambda _message, p=item.path: self._read(p, {}))
        worker = AnalyzeAudioWorker(item.path, signals)
        self._running[item.path] = (item, worker, signals)
        self._pool.start(worker, 1 if first else 0)

    def _read(self, path: str, result: dict) -> None:
        item, _worker, signals = self._running.pop(path)
        signals.deleteLater()
        found = bool(result.get("key")) and result.get("status") != "unavailable"
        if found:
            item.key, item.bpm = short_key(str(result["key"])), float(result.get("bpm") or 0)
            item.duration = item.duration or float(result.get("duration_sec") or 0)
            self._history.updateAnalysis(path, result, add=False)  # It may have left the list meanwhile.
        self.done.emit(item, found)

    def reading(self, item: FileItem) -> bool:
        return item.path in self._running

    def cleanup(self) -> None:
        for _item, worker, _signals in self._running.values():
            worker.cancel()
        self._pool.clear()
        self._pool.waitForDone(2000)
