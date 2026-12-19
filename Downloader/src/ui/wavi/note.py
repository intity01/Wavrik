"""The one line of text below the link box."""

from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal

from .words import t


class Note(QObject):
    """`message` holds the text, its role, the action text and what the action does."""

    sites_asked = pyqtSignal()
    redrawn = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.message: tuple = ()

    def _show(self, *message) -> None:
        self.message = message
        self.redrawn.emit()

    @property
    def _sites(self) -> tuple:
        return t("sites.see"), self.sites_asked.emit
