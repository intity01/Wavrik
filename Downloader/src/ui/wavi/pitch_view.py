"""Panel view that changes the key and the speed of one file or of several, with a sample to hear first."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from src.domain.music_keys import shift_key

from .controls import OptionRow, ValueMenu
from .items import FileItem
from .stepper import Stepper
from .widgets import button, label
from .words import t

SPEED_STEP = 0.05  # One step of the speed is 5%, from half speed to twice the speed.


def ratio_of(step: int) -> float:
    return round(1 + step * SPEED_STEP, 2)


class PitchView(QWidget):
    """`started` carries the choice as "semitones|speed|type", the form the sound tools read."""

    started = pyqtSignal(str)
    listen_asked = pyqtSignal(int, float)
    listen_stopped = pyqtSignal()

    def __init__(self, items: list[FileItem]):
        super().__init__()
        self._one = items[0] if len(items) == 1 else None
        self._type = ""
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(12)
        if not self._one:  # Which files first, then what happens to them.
            column.addWidget(label(t("many.names", name=items[0].title, n=len(items) - 1), "small", wrap=True))
        column.addWidget(label(t("tool.new"), wrap=True))
        self.key, self.speed = Stepper(t("pitch.key"), -12, 12), Stepper(t("pitch.speed"), -10, 20)
        for stepper in (self.key, self.speed):
            stepper.changed.connect(self._changed)
            column.addWidget(stepper)
        self.reset = button(t("pitch.reset"), "link", self._reset)
        row = QHBoxLayout()  # The reset stays in place, only greyed, so nothing below it jumps.
        if self._one:
            self.listen = button(t("pitch.listen"), "secondary", self._listen)
            row.addWidget(self.listen, 1)
        row.addWidget(self.reset, 0, Qt.AlignmentFlag.AlignRight if self._one else Qt.AlignmentFlag.AlignLeft)
        column.addLayout(row)
        if self._one:
            self.listen_note = label(t("pitch.listen.note"), "small", wrap=True)
            column.addWidget(self.listen_note)
        values = [("", t("pitch.type.same")), ("mp3", "MP3"), ("wav", "WAV")]
        kind = ValueMenu(t("pitch.type"), values, "")
        kind.picked.connect(lambda value: setattr(self, "_type", value))
        column.addWidget(OptionRow(t("pitch.type"), kind))
        words = t("pitch.make.many", n=len(items)) if not self._one else t("pitch.make")
        self.footer = button(words, "primary", self._start)
        self._playing = False
        self._reset()

    def choice(self) -> str:
        return f"{self.key.value}|{ratio_of(self.speed.value)}|{self._type}"

    def _reset(self) -> None:
        self.key.set_value(0, quiet=True)
        self.speed.set_value(0, quiet=True)

    def _changed(self) -> None:
        semis, step = self.key.value, self.speed.value
        self.key.show_text(*self._key_words(semis))
        self.speed.show_text(*self._speed_words(step))
        moved = bool(semis or step)
        self.reset.setEnabled(moved)
        self.footer.setEnabled(moved)
        self.footer.setToolTip("" if moved else t("pitch.nothing"))
        if self._one:
            if self._playing:
                self.listen_stopped.emit()  # What is heard would no longer match the numbers.
            self.show_listening("")

    def _key_words(self, semis: int) -> tuple[str, str]:
        note = t("pitch.up", n=semis) if semis > 0 else t("pitch.down", n=-semis) if semis else t("pitch.same")
        key = self._one.key if self._one else ""
        if key and (after := shift_key(key, semis)):
            return (f"{key} → {after}" if semis else key), note
        return (f"{semis:+d}" if semis else "0"), note

    def _speed_words(self, step: int) -> tuple[str, str]:
        percent = round(ratio_of(step) * 100)
        bpm = self._one.bpm if self._one else 0
        if bpm:
            note = f"{round(bpm)} → {round(bpm * ratio_of(step))} BPM" if step else f"{round(bpm)} BPM"
        else:
            note = t("speed.up", n=percent - 100) if step > 0 else t("speed.down", n=100 - percent) if step else t("pitch.same")
        return f"{percent}%", note

    def _listen(self) -> None:
        if self._playing:
            self.listen_stopped.emit()
        else:
            self.listen_asked.emit(self.key.value, ratio_of(self.speed.value))

    def show_listening(self, state: str) -> None:
        """`state` is making, playing, fail or "" for ready."""
        self._playing = state == "playing"
        self.listen.setText(t({"making": "pitch.making", "playing": "pitch.stop"}.get(state, "pitch.listen")))
        self.listen.setEnabled(state != "making")
        self.listen_note.setText(t("pitch.listen.fail" if state == "fail" else "pitch.listen.note"))
        self.listen_note.setProperty("role", "bad" if state == "fail" else "small")
        self.listen_note.style().polish(self.listen_note)

    def _start(self) -> None:
        self.started.emit(self.choice())
