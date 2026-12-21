"""The list without a mouse: the arrows, Enter, the menu key, and staying on the same file."""

from __future__ import annotations

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtWidgets import QListView

from .items import FileItem
from .list_model import ITEM
from .row_layout import RowLayout


class KeyList(QListView):
    picked = pyqtSignal(object)
    chosen = pyqtSignal(object, str)  # toggle or range
    acted = pyqtSignal(str, object, QPoint)
    left_top = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.keyboard = False  # The ring is drawn only for someone who uses the keys.
        self._place: FileItem | None = None

    def keep_place(self, model) -> None:
        model.modelAboutToBeReset.connect(self._remember)
        model.modelReset.connect(self._return)

    def current_item(self) -> FileItem | None:
        return self.currentIndex().data(ITEM) if self.currentIndex().isValid() else None

    def focus_item(self, item: FileItem | None = None) -> None:
        index = self.model().index_of(item) if item else self.currentIndex()
        self.keyboard = True
        self.setCurrentIndex(index if index.isValid() else self.model().index(0))
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def _remember(self) -> None:
        self._place = self.current_item()

    def _return(self) -> None:
        """Files come and go while someone is in the list: stay on the same one."""
        self.setCurrentIndex(self.model().index_of(self._place))

    def menu_point(self, item: FileItem) -> QPoint:
        """Under the row's menu button."""
        index = self.model().index_of(item)
        box = RowLayout(item, self.visualRect(index)).buttons.get("more")
        return self.viewport().mapToGlobal(box.bottomLeft() if box else self.visualRect(index).center())

    def keyPressEvent(self, event) -> None:
        self.keyboard = True
        key, item = event.key(), self.current_item()
        how = _how(event.modifiers())
        if key == Qt.Key.Key_Space and how and item:
            self.chosen.emit(item, how)
        elif key in (Qt.Key.Key_Space, Qt.Key.Key_Delete):
            event.ignore()  # The window plays, stops or removes the file.
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and item:
            self._enter(item)
        elif key == Qt.Key.Key_Up and self.currentIndex().row() <= 0:
            self.left_top.emit()
        else:
            super().keyPressEvent(event)
            self.viewport().update()

    def _enter(self, item: FileItem) -> None:
        """What a click on the row does, or the one thing that is left to do with it."""
        if item.state == "ok":
            self.picked.emit(item)
        else:
            self.acted.emit("retry" if item.state == "fail" else "more", item, self.menu_point(item))

    def focusInEvent(self, event) -> None:
        if event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason):
            self.keyboard = True
            if not self.currentIndex().isValid():
                self.setCurrentIndex(self.model().index(0))
        super().focusInEvent(event)

    def keyboardSearch(self, _text: str) -> None:
        """Typing belongs to the field above; Space plays the open file."""


def _how(modifiers) -> str:
    """What Ctrl or Shift held with a click or Space does to the choice of rows."""
    if modifiers & Qt.KeyboardModifier.ShiftModifier:
        return "range"
    return "toggle" if modifiers & Qt.KeyboardModifier.ControlModifier else ""
