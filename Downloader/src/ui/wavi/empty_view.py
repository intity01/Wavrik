"""What the list area says when there is nothing to list."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from .motion import Mascot
from .widgets import button, label
from .words import t

_ART = (200, 112)


class EmptyView(QWidget):
    sites_asked = pyqtSignal()
    all_asked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._searching = False
        self.art = Mascot("idle", *_ART)
        self.title = label("", "head")
        self.text = label("")
        self.action = button("", "link", self._run)
        words = QVBoxLayout()
        words.setSpacing(4)
        words.addStretch(1)
        words.addWidget(self.title)
        words.addWidget(self.text)
        words.addWidget(self.action, 0, Qt.AlignmentFlag.AlignLeft)
        words.addStretch(1)
        row = QHBoxLayout(self)
        row.setContentsMargins(24, 24, 24, 24)
        row.setSpacing(24)
        row.addStretch(1)
        row.addWidget(self.art)
        row.addLayout(words)
        row.addStretch(1)
        self.show_reason(False)

    def show_reason(self, searching: bool) -> None:
        """Either there are no files yet, or none match the search."""
        self._searching = searching
        self.art.setVisible(not searching)
        self.text.setVisible(not searching)
        self.title.setText(t("none.title" if searching else "empty.title"))
        self.text.setText(t("empty.text"))
        self.action.setText(t("none.all" if searching else "sites.see"))

    def _run(self) -> None:
        (self.all_asked if self._searching else self.sites_asked).emit()
