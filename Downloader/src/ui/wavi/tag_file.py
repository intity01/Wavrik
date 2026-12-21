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
        self.path, self._values = "", None
        self._signals = AudioTagSignals(self)
        self._signals.succeeded.connect(self._succeeded)
        self._signals.failed.connect(lambda operation, _message: self.failed.emit(self.path, operation))
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)  # A save waits for the read before it.

    def read(self, path: str) -> None:
        self.path = path
        self._pool.start(AudioTagWorker(OP_LOAD, partial(read_audio_metadata, path), self._signals))

    def write(self, values: AudioMetadata) -> None:
        self._values = values
        self._pool.start(AudioTagWorker(OP_APPLY, partial(apply_audio_metadata, self.path, values), self._signals))

    def _succeeded(self, operation: str, result) -> None:
        if operation == OP_LOAD:
            self.loaded.emit(self.path, result)
        else:
            self.saved.emit(self.path, self._values)

    def cleanup(self) -> None:
        self._pool.waitForDone(5000)
