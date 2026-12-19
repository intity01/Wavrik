"""Split, shift and convert sound files, each as a row in the list."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QObject, QThreadPool, pyqtSignal

from src.services import history_edits
from src.services.audio_pitch import build_export_filename, unique_export_path
from src.services.audio_stems import is_separator_available
from src.services.history_records import local_audio_entry
from src.ui.workers.audio_worker import AudioToolSignals, PitchJob, RenderPitchWorker
from src.ui.workers.stem_worker import Stem4SeparationWorker, Stem4Signals, StemSeparationWorker, StemSignals

from .items import FileItem
from .words import t


@dataclass(frozen=True)
class Choice:
    """`text` and `note` are word keys."""

    key: str
    text: str
    note: str


TOOLS: dict[str, tuple[Choice, ...]] = {
    "split": (Choice("2", "tool.split.2", ""), Choice("4", "tool.split.4", "")),
    "pitch": (Choice("1", "tool.pitch.up", "tool.pitch.note"), Choice("-1", "tool.pitch.down", "tool.pitch.note")),
    "karaoke": (Choice("music", "tool.karaoke.1", "tool.karaoke.note"),),
    "convert": (Choice("mp3", "MP3", "tool.mp3.note"), Choice("wav", "WAV", "tool.wav.note")),
}


def choices(tool: str, path: str) -> tuple[Choice, ...]:
    """Converting to the type the file already has is left out."""
    return tuple(c for c in TOOLS[tool] if tool != "convert" or c.key != Path(path).suffix.lower().lstrip("."))


class _Job(QObject):
    def __init__(self, owner: SoundTools, item: FileItem):
        super().__init__(owner)
        self._owner, self.item = owner, item
        source, tool, choice = item.recipe
        path = Path(source.path)
        if tool in {"pitch", "convert"}:
            self._signals = AudioToolSignals(self)
            self._signals.rendered.connect(self._rendered)
            self.worker = RenderPitchWorker(_render_job(path, tool, choice), self._signals)
        elif choice == "4":
            self._signals = Stem4Signals(self)
            self._signals.separated.connect(self._four)
            mode = "htdemucs" if is_separator_available() else "dsp_4stem"
            self.worker = Stem4SeparationWorker(path, path.parent, mode, self._signals)
        else:
            self._signals = StemSignals(self)
            self._signals.separated.connect(self._two)
            mode = "roformer_ensemble" if is_separator_available() else "dsp_2stem"
            self.worker = StemSeparationWorker(path, path.parent, mode, self._signals)
        self._signals.error.connect(lambda message: self._owner.failed(self, message))

    def _rendered(self, path: str, _preview: bool) -> None:
        self._owner.made(self, [(path, self.item.title)])

    def _two(self, vocals: str, music: str, _mode: str) -> None:
        if self.item.recipe[1] == "karaoke":
            Path(vocals).unlink(missing_ok=True)  # Made by this job a moment ago; only the music was asked for.
            self._owner.made(self, [(music, self.item.title)])
        else:
            self._parts((vocals, "vocals"), (music, "music"))

    def _four(self, vocals: str, drums: str, bass: str, other: str, _mode: str) -> None:
        self._parts((vocals, "vocals"), (drums, "drums"), (bass, "bass"), (other, "other"))

    def _parts(self, *parts: tuple[str, str]) -> None:
        name = self.item.recipe[0].title
        self._owner.made(self, [(path, f"{name} ({t(f'part.{part}')})") for path, part in parts])


def _render_job(path: Path, tool: str, choice: str) -> PitchJob:
    if tool == "convert":
        return PitchJob(path, unique_export_path(path.parent, f"{path.stem}.{choice}"), 0, fmt=choice)
    fmt = "wav" if path.suffix.lower() in {".wav", ".flac"} else "mp3"
    target = unique_export_path(path.parent, build_export_filename(path, int(choice), fmt=fmt))
    return PitchJob(path, target, int(choice), fmt=fmt)


class SoundTools(QObject):
    changed = pyqtSignal(object)
    expanded = pyqtSignal(object, object)
    finished = pyqtSignal(object)

    def __init__(self, history, parent=None):
        super().__init__(parent)
        self._history = history
        self._jobs: dict[int, _Job] = {}
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)

    def create(self, source: FileItem, tool: str, choice: str) -> FileItem:
        option = next(c for c in TOOLS[tool] if c.key == choice)
        name = t(option.text) if tool == "pitch" else t(f"tool.{tool}")
        title = source.title if tool == "convert" else f"{source.title} ({name})"
        kind = choice.upper() if tool == "convert" else t("tool.files", n=choice) if tool == "split" else ""
        return FileItem(
            title=title, state="queue", tool=kind or tool, thumb=source.thumb, duration=source.duration,
            converting=True, recipe=(source, tool, choice),
        )

    def start(self, item: FileItem) -> None:
        job = self._jobs[id(item)] = _Job(self, item)
        item.state, item.error = "load", ""
        self._pool.start(job.worker)
        self.changed.emit(item)

    def stop(self, item: FileItem) -> None:
        if job := self._jobs.pop(id(item), None):
            job.worker.cancel()
            item.state = "stop"
            self.changed.emit(item)

    def failed(self, job: _Job, message: str) -> None:
        if self._jobs.pop(id(job.item), None) is job:
            job.item.state, job.item.error = "fail", message
            self.changed.emit(job.item)

    def made(self, job: _Job, files: list[tuple[str, str]]) -> None:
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
