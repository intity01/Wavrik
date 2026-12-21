"""A short sample of a key or speed change, made in a temporary folder and played in the panel's player."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from PyQt6.QtCore import QObject, QThreadPool, pyqtSignal

from src.ui.workers.audio_worker import AudioToolSignals, PitchJob, RenderPitchWorker

from .player import Player


_FOLDER = Path(tempfile.gettempdir()) / "wavi-samples"


class Listen(QObject):
    """`state` is making, playing, fail or "" when nothing is heard."""

    state = pyqtSignal(str)

    def __init__(self, player: Player, parent=None):
        super().__init__(parent)
        self._player, self._original, self._place = player, "", 0.0
        self._folder = ""
        self._worker: RenderPitchWorker | None = None
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)
        self._signals = AudioToolSignals(self)
        self._signals.rendered.connect(self._play)
        self._signals.error.connect(lambda _message: self._end("fail"))
        player.changed.connect(self._heard)

    def start(self, source: str, semitones: int, speed: float) -> None:
        self.leave()
        self._original, self._place = source, self._player.seconds
        if not self._folder:
            self._folder = str(_FOLDER)
            shutil.rmtree(_FOLDER, ignore_errors=True)  # What a closed app could not delete while it still played.
            _FOLDER.mkdir(exist_ok=True)
        target = Path(self._folder) / f"sample-{semitones}-{round(speed * 100)}.wav"
        job = PitchJob(Path(source), target, semitones, fmt="wav", is_preview=True, tempo_ratio=speed, start_sec=self._place)
        self._worker = RenderPitchWorker(job, self._signals)
        self._pool.start(self._worker)
        self.state.emit("making")

    def _play(self, path: str, _preview: bool) -> None:
        if self._worker is None:
            return  # Stopped while it was being made.
        self._player.load(path)  # While the worker is still set, the stop this causes is not taken as the end.
        self._player.toggle()
        self._worker = None
        self.state.emit("playing")

    def _heard(self) -> None:
        if self._original and self._worker is None and not self._player.playing:
            self._end("")

    def leave(self) -> None:
        """Stop the sample and put the file back in the player, at the place it had."""
        if self._worker:
            self._worker.cancel()
            self._worker = None
        if self._original:
            self._end("")

    def _end(self, state: str) -> None:
        original, self._original, self._worker = self._original, "", None
        if original:
            self._player.load(original)
            self._player.seek(self._place)
        self.state.emit(state)

    def cleanup(self) -> None:
        self.leave()
        self._player.load(None)
        self._pool.waitForDone(3000)
        if self._folder:
            shutil.rmtree(self._folder, ignore_errors=True)
