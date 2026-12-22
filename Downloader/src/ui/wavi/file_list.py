"""The list view: how it looks, the mouse and the row that is open in the panel."""

from __future__ import annotations

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtWidgets import QAbstractItemView, QListView

from .items import FileItem
from .list_keys import KeyList, _how
from .list_model import ITEM, FileModel
from .motion import BoxMotion
from .row_delegate import RowDelegate
from .row_layout import RowLayout
from .words import t

_SCROLL_STEP = 24


class FileList(KeyList):
    launched = pyqtSignal(object)

    def __init__(self, model: FileModel, parent=None):
        super().__init__(parent)
        self.setObjectName("FileList")
        self.marked: list[FileItem] = []  # Open in the panel, or chosen.
        self.hot = ""
        self.motion = BoxMotion(self.viewport())
        self.setModel(model)
        self.keep_place(model)
        self.setItemDelegate(RowDelegate(self))
        self.setMouseTracking(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.verticalScrollBar().setSingleStep(_SCROLL_STEP)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.retranslate()

    def retranslate(self) -> None:
        self.setAccessibleName(t("list.name"))
        self.viewport().update()

    def set_marked(self, items: list[FileItem]) -> None:
        self.marked = items
        self.viewport().update()

    def scrollContentsBy(self, dx: int, dy: int) -> None:
        super().scrollContentsBy(dx, dy)
        self.motion.scrolled(dx, dy)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.keyboard and self.hasFocus():
            self.scrollTo(self.currentIndex())  # A notice below makes the list shorter: keep the row in view.

    def hit(self, point: QPoint) -> tuple[FileItem | None, str]:
        index = self.indexAt(point)
        item = index.data(ITEM) if index.isValid() else None
        return item, RowLayout(item, self.visualRect(index)).action_at(point) if item else ""

    def mouseMoveEvent(self, event) -> None:
        super().mouseMoveEvent(event)
        item, hot = self.hit(event.position().toPoint())
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor if item else Qt.CursorShape.ArrowCursor)
        if hot != self.hot:
            self.hot = hot
            self.viewport().update()

    def mousePressEvent(self, event) -> None:
        self.keyboard = False
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        item, action = self.hit(event.position().toPoint())
        if event.button() != Qt.MouseButton.LeftButton or item is None or item is not self.current_item():
            return
        if action:
            self.acted.emit(action, item, self.menu_point(item))
        elif how := _how(event.modifiers()):
            self.chosen.emit(item, how)
        else:
            self.picked.emit(item)

    def mouseDoubleClickEvent(self, event) -> None:
        item, action = self.hit(event.position().toPoint())
        if item and not action and event.button() == Qt.MouseButton.LeftButton:
            self.launched.emit(item)

    def contextMenuEvent(self, event) -> None:
        by_mouse = event.reason() == event.Reason.Mouse
        item = self.hit(event.pos())[0] if by_mouse else self.current_item()
        if item:
            self.acted.emit("more", item, event.globalPos() if by_mouse else self.menu_point(item))
