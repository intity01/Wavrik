"""Ask the bundled programs for their versions away from the window's thread."""

from __future__ import annotations

from PyQt6.QtCore import QObject, QRunnable, pyqtSignal

from src.services.tool_versions import tool_versions


class ToolVersionsSignals(QObject):
    found = pyqtSignal(tuple)


class ToolVersionsWorker(QRunnable):
    """Holds `signals` until it is done, so they must not belong to a view that can close."""

    def __init__(self, signals: ToolVersionsSignals):
        super().__init__()
        self._signals = signals

    def run(self) -> None:
        self._signals.found.emit(tool_versions())
