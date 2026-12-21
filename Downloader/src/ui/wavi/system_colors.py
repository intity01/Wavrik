"""Dress the windows again when a Windows contrast theme is turned on, off or changed."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QObject, QTimer
from PyQt6.QtGui import QGuiApplication

from src.core.windows_shell import contrast_colors

_SETTLE_MS = 200  # Windows sends several notices for one change.
_NOTICES = frozenset({QEvent.Type.PaletteChange, QEvent.Type.ApplicationPaletteChange})


class SystemColors(QObject):
    def __init__(self, window):
        super().__init__(window)
        self._window, self._seen = window, contrast_colors()
        self._timer = QTimer(self, singleShot=True, interval=_SETTLE_MS)
        self._timer.timeout.connect(self._look)
        QGuiApplication.styleHints().accessibility().contrastPreferenceChanged.connect(lambda _now: self._timer.start())
        window.installEventFilter(self)

    def eventFilter(self, _watched, event) -> bool:
        if event.type() in _NOTICES:
            self._timer.start()
        return False

    def _look(self) -> None:
        """Our own change of colours ends here too, and finds nothing new."""
        if (now := contrast_colors()) != self._seen:
            self._seen = now
            self._window.refresh()
