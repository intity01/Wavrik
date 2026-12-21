"""One sound tool at work on one file, in the background."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from PyQt6.QtCore import QObject

from src.services.audio_pitch import build_export_filename, unique_export_path
from src.services.audio_stems import is_separator_available
from src.ui.workers.audio_worker import AudioToolSignals, PitchJob, RenderPitchWorker
from src.ui.workers.stem_worker import Stem4SeparationWorker, Stem4Signals, StemSeparationWorker, StemSignals

from .items import FileItem
from .words import t

if TYPE_CHECKING:
    from .sound_tools import SoundTools


def pitch_choice(choice: str) -> tuple[int, float, str]:
    """"2|1.05|mp3" is two semitones up, 5% faster, as MP3. An empty type keeps the file's own."""
    semitones, speed, kind = choice.split("|")
    return int(semitones), float(speed), kind



class Job(QObject):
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
    semitones, speed, kind = pitch_choice(choice)
    fmt = kind or ("wav" if path.suffix.lower() in {".wav", ".flac"} else "mp3")
    target = unique_export_path(path.parent, build_export_filename(path, semitones, fmt, speed))
    return PitchJob(path, target, semitones, fmt=fmt, tempo_ratio=speed)
