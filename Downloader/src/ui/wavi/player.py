"""Plays the file that is open in the side panel."""

from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal

from src.ui.components.audio_transport import AudioTransportController


class Player(QObject):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.seconds, self._path = 0.0, None
        self._sound = AudioTransportController(self)
        self._sound.stateChanged.connect(lambda *_: self.changed.emit())
        self._sound.positionChanged.connect(self._moved)

    @property
    def playing(self) -> bool:
        return self._sound.isPlaying()

    def load(self, path: str | None) -> None:
        """Change the file. None lets go of it, so that it can be moved or deleted."""
        self.stop()
        self._path = path
        self._sound.setSlotA(path)
        self.seconds = 0.0

    def holds(self, path: str) -> bool:
        return self._path == path

    def toggle(self) -> None:
        if self.playing:
            self.stop()
        else:
            self._sound.playSlot("A", self.seconds)

    def stop(self) -> None:
        """Stop the sound but remember the place."""
        place = self.seconds
        self._sound.stop()
        self.seconds = place
        self.changed.emit()

    def seek(self, seconds: float) -> None:
        self.seconds = float(seconds)
        if self.playing:
            self._sound.seek(self.seconds)
        self.changed.emit()

    def _moved(self, seconds: float) -> None:
        if self.playing:
            self.seconds = seconds
            self.changed.emit()
