"""One part of the app: its version, what is known about a newer one, and one button."""

from __future__ import annotations

from PyQt6.QtWidgets import QVBoxLayout, QWidget

from src.core.update_models import UpdatePhase

from .parts import Part
from .widgets import button, label
from .words import t


class UpdateLine(QWidget):
    def __init__(self, part: Part):
        super().__init__()
        self._part = part
        self.name = label(part.name())
        self.text = label("", "small", wrap=True)
        self.file = label("", "small", wrap=True)
        self.action = button("", "secondary", lambda: part.notice().run())
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(4)
        for widget in (self.name, self.text, self.file, self.action):
            column.addWidget(widget)
        part.changed.connect(self.show_state)
        self.show_state()

    def show_state(self) -> None:
        notice, state = self._part.notice(), self._part.state
        self.text.setText(notice.text)
        self.text.setVisible(bool(notice.text))
        self.file.setText(t("up.file", file=state.file_name))
        self.file.setVisible(state.phase == UpdatePhase.DOWNLOADING)
        self.action.setText(notice.action)
        self.action.setAccessibleName(f"{notice.action} {self._part.name()}")
        self.action.setEnabled(state.phase != UpdatePhase.CHECKING)
