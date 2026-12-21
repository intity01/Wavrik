"""Keyboard shortcuts that work anywhere in the window."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtGui import QGuiApplication, QKeySequence, QShortcut

_STANDARD = QKeySequence.StandardKey


def install(window) -> None:
    def paste() -> None:
        if not window.intake.take_files(QGuiApplication.clipboard().mimeData()):
            window.links.paste(QGuiApplication.clipboard().text())

    def find() -> None:
        if window.flow.link:
            window.links.clear()
        window.bar.input.setFocus(Qt.FocusReason.ShortcutFocusReason)
        window.bar.input.selectAll()

    actions = (
        (QKeySequence(_STANDARD.Paste), paste), (QKeySequence(_STANDARD.Find), find),
        (QKeySequence("Ctrl+,"), window.control.toggle_settings),
        (QKeySequence(_STANDARD.Undo), window.actions.undo), (QKeySequence("Ctrl+Y"), window.actions.redo),
        (QKeySequence("Ctrl+Shift+Z"), window.actions.redo),
    )
    for sequence, action in actions:
        QShortcut(sequence, window).activated.connect(action)
    window.installEventFilter(_PlainKeys(window))


class _PlainKeys(QObject):
    """Keys that buttons and text fields may use first; only what they leave arrives here."""

    def __init__(self, window):
        super().__init__(window)
        self._window = window

    def eventFilter(self, _watched, event) -> bool:
        if event.type() != QEvent.Type.KeyPress:
            return False
        if event.key() == Qt.Key.Key_Escape:
            self._escape()
        elif event.key() == Qt.Key.Key_Space and self._window.control.view == "file" and self._window.control.item.sound:
            self._window.control.player.toggle()
        elif event.key() == Qt.Key.Key_Delete:
            self._delete(bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier))
        else:
            return False
        return True

    def _delete(self, to_bin: bool) -> None:
        w = self._window
        item = w.files.current_item() if w.files.hasFocus() else w.control.item if w.control.view == "file" else None
        if item:
            row = w.model.shown.index(item) if item in w.model.shown else 0
            (w.actions.trash if to_bin else w.actions.remove)(item)
            if w.model.shown:
                w.files.focus_item(w.model.shown[min(row, len(w.model.shown) - 1)])

    def _escape(self) -> None:
        """One step back at a time."""
        w = self._window
        typed = bool(w.flow.link or w.flow.text)
        if typed and (w.bar.isAncestorOf(w.focusWidget() or w) or not w.control.view):
            w.links.clear()
        elif w.control.view in {"tool", "tags"}:
            w.control.back()
        elif w.control.view:
            w.control.close()
            if w.model.shown:
                w.files.focus_item()
