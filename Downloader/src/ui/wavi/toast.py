"""Layers above the page: a short notice, the drop target, and one question."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QTimer
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import voice
from .motion import Mascot
from .widgets import button, label
from .words import t

_WITH_ACTION_MS, _PLAIN_MS = 8000, 4000
_EDGE, _GAP, _ART = 24, 8, 40


class Toast(QFrame):
    """Sits at the bottom of its parent, which gives up that space while the notice shows."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.art = Mascot("done", _ART, _ART, on_dark=True)
        self.text = label()
        self.action = QPushButton()
        self.action.clicked.connect(self._run)
        self._callback = None
        row = QHBoxLayout(self)
        row.setContentsMargins(16, 4, 4, 4)
        row.setSpacing(8)
        row.addWidget(self.art)
        row.addWidget(self.text)
        row.addWidget(self.action)
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self._expire)
        parent.installEventFilter(self)
        self.hide()

    def say(self, text: str, action: str = "", callback=None, done: bool = False) -> None:
        """`done` adds a cheering Wavi, for a file that is ready."""
        self.art.setVisible(done)
        self.text.setText(text)
        self.text.setWordWrap(False)
        self.action.setText(action)
        self.action.setVisible(bool(action))
        self._callback = callback
        self.setAccessibleName(text)
        self.place()
        self.show()
        self.raise_()
        voice.say(self, text)
        self._timer.start(_WITH_ACTION_MS if action else _PLAIN_MS)

    def place(self) -> None:
        room = self.parentWidget().width() - 2 * _EDGE
        self.text.setWordWrap(self.text.fontMetrics().horizontalAdvance(self.text.text()) > room - 140)
        self.layout().activate()
        width = min(room, self.sizeHint().width())
        height = max(48, self.heightForWidth(width) if self.hasHeightForWidth() else self.sizeHint().height())
        self.setGeometry(_EDGE, self.parentWidget().height() - _EDGE - height, width, height)
        if self.isVisible():
            self._make_room(_GAP + height + _EDGE)

    def _make_room(self, space: int) -> None:
        margins = self.parentWidget().contentsMargins()
        margins.setBottom(space)
        self.parentWidget().setContentsMargins(margins)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._make_room(_GAP + self.height() + _EDGE)

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._make_room(0)

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Type.Resize and self.isVisible():
            self.place()
        return super().eventFilter(watched, event)

    def _expire(self) -> None:
        if self.underMouse() or self.action.hasFocus():
            self._timer.start(_PLAIN_MS)  # Do not take it away while it is being used.
        else:
            self.hide()

    def _run(self) -> None:
        self.hide()
        if self._callback:
            self._callback()


class DropOverlay(QLabel):
    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("DropOverlay")
        self.setAlignment(self.alignment().AlignCenter)
        self.hide()

    def open(self) -> None:
        self.setText(t("drop"))
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()


def ask(parent: QWidget, title: str, text: str, yes: str) -> bool:
    """A question where Enter and Esc both keep things as they are."""
    dialog = QDialog(parent)
    dialog.setObjectName("WaviDialog")
    dialog.setWindowTitle(title)
    dialog.setFixedWidth(440)
    column = QVBoxLayout(dialog)
    column.setContentsMargins(24, 24, 24, 24)
    column.setSpacing(8)
    column.addWidget(label(title, "head", wrap=True))
    column.addWidget(label(text, "small", wrap=True))
    column.addSpacing(16)
    cancel, confirm = button(t("cancel"), "secondary", dialog.reject), button(yes, "danger", dialog.accept)
    row = QHBoxLayout()
    row.setSpacing(8)
    row.addStretch(1)
    row.addWidget(cancel)
    row.addWidget(confirm)
    column.addLayout(row)
    cancel.setDefault(True)
    cancel.setFocus()
    return dialog.exec() == QDialog.DialogCode.Accepted
