"""Top bar: the link field, the file type, one main button, settings."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QSignalBlocker, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLineEdit, QMenu, QWidget

from src.ui.theme.paint import colors, icon

from . import formats
from .link_chip import LinkChip
from .widgets import button, icon_button, set_icon, set_kind
from .words import t

_NARROW = 680


class LinkBar(QWidget):
    typed = pyqtSignal(str)
    entered = pyqtSignal()
    went = pyqtSignal()
    format_picked = pyqtSignal(str)
    settings_asked = pyqtSignal()
    left_down = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.field = QFrame()
        self.field.setObjectName("LinkField")
        self.field.setFixedHeight(48)
        self.input = QLineEdit()
        self.input.setClearButtonEnabled(False)
        # Not textEdited: dictation and screen readers set the text without typing it.
        self.input.textChanged.connect(self.typed)
        self.input.installEventFilter(self)
        self.chip = LinkChip()
        self.chip.hide()
        self.format = button("", "flat", self._open_formats)
        self.format.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.format.setIconSize(QSize(10, 10))
        self.go = button("", "primary", self.went.emit)
        self.go.setObjectName("GoButton")
        self.gear = icon_button("gear", t("gear"), self.settings_asked.emit)
        self.format_key = formats.DEFAULT
        self._build()
        self.retranslate()

    def _build(self) -> None:
        inner = QHBoxLayout(self.field)
        inner.setContentsMargins(16, 0, 4, 0)
        inner.setSpacing(4)
        inner.addWidget(self.input, 1)
        inner.addWidget(self.chip, 1)
        inner.addWidget(self.format)
        row = QHBoxLayout(self)
        row.setContentsMargins(24, 8, 16, 0)
        row.setSpacing(8)
        row.addWidget(self.field, 1)
        row.addWidget(self.go)
        row.addWidget(self.gear)

    def retranslate(self) -> None:
        self.input.setPlaceholderText(t("field.hint"))
        self.input.setAccessibleName(t("field.name"))
        set_icon(self.gear, "gear", t("gear"))
        self.set_format(self.format_key)

    def set_format(self, key: str) -> None:
        self.format_key = key
        self.format.setText(formats.short_name(key))
        self.format.setIcon(icon("down", colors()["text"], 10))
        self.format.setAccessibleName(f"{t('format.name')} {formats.short_name(key)}")
        self.format.setToolTip(t("format.name"))

    def show_text(self, text: str) -> None:
        self.chip.hide()
        self.input.show()
        self.field.layout().setContentsMargins(16, 0, 4, 0)
        if self.input.text() != text:
            with QSignalBlocker(self.input):
                self.input.setText(text)

    def show_link(self, url: str, site: str, state: str) -> None:
        self.input.hide()
        self.field.layout().setContentsMargins(4, 0, 4, 0)
        self.chip.show_link(url, site, state)
        self.chip.show()
        self.chip.set_narrow(self.width() < _NARROW)

    def set_go(self, text: str, main: bool) -> None:
        self.go.setText(text)
        set_kind(self.go, "primary" if main else "secondary")

    def _open_formats(self) -> None:
        menu = QMenu(self)
        for key in formats.MAIN:
            menu.addAction(self._format_action(menu, key))
        more = menu.addMenu(t("format.more"))
        for key in formats.other_keys():
            more.addAction(self._format_action(more, key))
        menu.exec(self.format.mapToGlobal(self.format.rect().bottomLeft()))

    def _format_action(self, menu: QMenu, key: str) -> QAction:
        action = QAction(formats.menu_name(key), menu, checkable=True, checked=key == self.format_key)
        action.triggered.connect(lambda _checked=False: self.format_picked.emit(key))
        return action

    def eventFilter(self, watched, event) -> bool:
        kind = event.type()
        if kind in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            set_kind(self.field, "true" if kind == QEvent.Type.FocusIn else "false", "focused")
        elif kind == QEvent.Type.ShortcutOverride:
            return self._leaves_to_window(event)
        elif kind == QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.entered.emit()
            return True
        elif kind == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Down:
            self.left_down.emit()
            return True
        return super().eventFilter(watched, event)

    def _leaves_to_window(self, event) -> bool:
        """Paste always belongs to the window; undo does when nothing was typed here."""
        line, keys = self.input, QKeySequence.StandardKey
        undo = event.matches(keys.Undo) and not line.isUndoAvailable()
        redo = event.matches(keys.Redo) and not line.isRedoAvailable()
        if event.matches(keys.Paste) or undo or redo:
            event.ignore()
            return True
        return False

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.chip.set_narrow(self.width() < _NARROW)
