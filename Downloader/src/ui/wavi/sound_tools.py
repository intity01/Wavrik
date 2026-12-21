"""Split, shift and convert sound files, each as a row in the list."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QObject, QThreadPool, pyqtSignal

from src.services import history_edits
from src.services.history_records import local_audio_entry

from .items import FileItem
from .sound_jobs import Job, pitch_choice
from .words import t


@dataclass(frozen=True)
class Choice:
    """`text` and `note` are word keys."""

    key: str
    text: str
    note: str


TOOLS: dict[str, tuple[Choice, ...]] = {
    "split": (Choice("2", "tool.split.2", ""), Choice("4", "tool.split.4", "")),
    "pitch": (),  # Its own view makes the choice: see `pitch_choice`.
    "karaoke": (Choice("music", "tool.karaoke.1", "tool.karaoke.note"),),
    "convert": (Choice("mp3", "MP3", "tool.mp3.note"), Choice("wav", "WAV", "tool.wav.note")),
}


def choices(tool: str, path: str) -> tuple[Choice, ...]:
    """Converting to the type the file already has is left out."""
    return tuple(c for c in TOOLS[tool] if tool != "convert" or c.key != Path(path).suffix.lower().lstrip("."))


class SoundTools(QObject):
    changed = pyqtSignal(object)
    expanded = pyqtSignal(object, object)
    finished = pyqtSignal(object)

    def __init__(self, history, parent=None):
        super().__init__(parent)
        self._history = history
        self._jobs: dict[int, Job] = {}
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)

    def create(self, source: FileItem, tool: str, choice: str) -> FileItem | None:
        """A queued row for the job, or None when a file is already of the type asked for."""
        if tool == "convert" and Path(source.path).suffix.lower() == f".{choice}":
            return None
        name = t(f"tool.{tool}")
        if tool == "pitch":
            semitones, speed, kind = pitch_choice(choice)
            name, kind = t("pitch.row", semis=f"{semitones:+d}", speed=round(speed * 100)), kind.upper()
        title = source.title if tool == "convert" else f"{source.title} ({name})"
        if tool != "pitch":
            kind = choice.upper() if tool == "convert" else t("tool.files", n=choice) if tool == "split" else ""
        return FileItem(
            title=title, state="queue", tool=kind or tool, thumb=source.thumb, duration=source.duration,
            converting=True, recipe=(source, tool, choice),
        )

    def start(self, item: FileItem) -> None:
        job = self._jobs[id(item)] = Job(self, item)
        item.state, item.error = "load", ""
        self._pool.start(job.worker)
        self.changed.emit(item)

    def stop(self, item: FileItem) -> None:
        if job := self._jobs.pop(id(item), None):
            job.worker.cancel()
            item.state = "stop"
            self.changed.emit(item)

    def failed(self, job: Job, message: str) -> None:
        if self._jobs.pop(id(job.item), None) is job:
            job.item.state, job.item.error = "fail", message
            self.changed.emit(job.item)

    def made(self, job: Job, files: list[tuple[str, str]]) -> None:
        item = job.item
        if self._jobs.pop(id(item), None) is not job:
            return
        rows = [self._row(item, path, title) for path, title in reversed(files)][::-1]
        self.expanded.emit(item, rows)
        self.finished.emit(rows[0])

    def _row(self, item: FileItem, path: str, title: str) -> FileItem:
        facts = {"title": title, "duration": item.duration, "thumbnailPath": item.thumb}
        entry = history_edits.add_file(self._history, {**local_audio_entry(path, {}), **facts})
        return FileItem(title=title, path=path, duration=item.duration, thumb=item.thumb, is_new=True, entry=entry)

    def cleanup(self) -> None:
        for job in self._jobs.values():
            job.worker.cancel()
        self._pool.clear()
        self._pool.waitForDone(3000)
