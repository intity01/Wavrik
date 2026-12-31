"""Reads and writes the name and picture inside a sound file, in the background."""

from __future__ import annotations

from functools import partial

from PyQt6.QtCore import QObject, QThreadPool, pyqtSignal

from src.services.audio_tagger import AudioMetadata, apply_audio_metadata, read_audio_metadata
from src.ui.workers.audio_tag_worker import OP_APPLY, OP_LOAD, AudioTagSignals, AudioTagWorker


class TagFile(QObject):
    """Lives as long as the panel, so a save that ends after its view has closed is still seen."""

    loaded = pyqtSignal(str, object)
    saved = pyqtSignal(str, object)
    failed = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.path = ""  # The file that was read last, which is the one on screen.
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)  # A save waits for the read before it.

    def read(self, path: str) -> None:
        self.path = path
        self._start(OP_LOAD, partial(read_audio_metadata, path), lambda found: self.loaded.emit(path, found))

    def write(self, values: AudioMetadata) -> None:
        path = self.path
        self._start(OP_APPLY, partial(apply_audio_metadata, path, values), lambda _: self.saved.emit(path, values))

    def _start(self, operation: str, task, done) -> None:
        """Each job answers for its own file, as another one can be opened before it ends."""
        signals, path = AudioTagSignals(self), self.path
        signals.succeeded.connect(lambda _operation, result: (signals.deleteLater(), done(result)))
        signals.failed.connect(lambda *_: (signals.deleteLater(), self.failed.emit(path, operation)))
        self._pool.start(AudioTagWorker(operation, task, signals))

    def cleanup(self) -> None:
        self._pool.waitForDone(5000)
