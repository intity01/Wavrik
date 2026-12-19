"""Links and files that arrive by dragging, and links found in the clipboard."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtGui import QGuiApplication

from src.domain.link_check import clean_link, describe_link


class Intake(QObject):
    def __init__(self, window):
        super().__init__(window)
        self._window, self._offered = window, ""
        window.setAcceptDrops(True)
        window.bar.input.setAcceptDrops(False)  # The window takes every drop, so the result is always the same.
        window.installEventFilter(self)
        self._clipboard = QGuiApplication.clipboard()
        self._clipboard.dataChanged.connect(self._copied)

    def eventFilter(self, _watched, event) -> bool:
        kind = event.type()
        if kind == QEvent.Type.DragEnter and (event.mimeData().hasUrls() or event.mimeData().hasText()):
            self._window.overlay.open()
            event.acceptProposedAction()
            return True
        if kind == QEvent.Type.DragLeave:
            self._window.overlay.hide()
        elif kind == QEvent.Type.Drop:
            self._window.overlay.hide()
            event.acceptProposedAction()
            if not self.take_files(event.mimeData()):
                self._window.links.take(_text(event.mimeData()))
            return True
        return False

    def take_files(self, data) -> bool:
        """Add files from this computer. False when there are none."""
        paths = [url.toLocalFile() for url in data.urls() if url.isLocalFile()] if data.hasUrls() else []
        if paths:
            self._window.actions.add_files(paths)
        return bool(paths)

    def _copied(self) -> None:
        """Offer a link that was copied in another app. Nothing is read from the web before it is accepted."""
        w = self._window
        if not w.config.get("clipboardMonitoring", True) or self._clipboard.ownsClipboard() or w.flow.link or w.flow.text:
            return
        url = clean_link(self._clipboard.text())
        if url and url != self._offered and not describe_link(url).locked and not w.model.find_link(url):
            self._offered = url
            w.flow.offer(lambda: w.links.take(url))


def _text(data) -> str:
    return next((url.toString() for url in data.urls()), "") if data.hasUrls() else data.text()
