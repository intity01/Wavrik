"""The list view: mouse, keyboard and the row that is open in the panel."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QPoint, Qt, pyqtSignal
from PyQt6.QtWidgets import QAbstractItemView, QListView, QToolTip

from .items import FileItem
from .list_model import ITEM, FileModel
from .motion import BoxMotion
from .row_delegate import RowDelegate
from .row_layout import RowLayout, retry_text
from .words import t

_SCROLL_STEP = 24


class FileList(QListView):
    picked = pyqtSignal(object)
    launched = pyqtSignal(object)
    acted = pyqtSignal(str, object, QPoint)
    left_top = pyqtSignal()

    def __init__(self, model: FileModel, parent=None):
        super().__init__(parent)
        self.setObjectName("FileList")
        self.open_item: FileItem | None = None
        self.hot = ""
        self.keyboard = False
        self.motion = BoxMotion(self.viewport())
        self.setModel(model)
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

    def set_open(self, item: FileItem | None) -> None:
        self.open_item = item
        self.viewport().update()

    def scrollContentsBy(self, dx: int, dy: int) -> None:
        super().scrollContentsBy(dx, dy)
        self.motion.scrolled(dx, dy)

    def current_item(self) -> FileItem | None:
        return self.currentIndex().data(ITEM) if self.currentIndex().isValid() else None

    def focus_item(self, item: FileItem | None = None) -> None:
        index = self.model().index_of(item) if item else self.currentIndex()
        self.keyboard = True
        self.setCurrentIndex(index if index.isValid() else self.model().index(0))
        self.setFocus(Qt.FocusReason.OtherFocusReason)

    def menu_point(self, item: FileItem) -> QPoint:
        """Under the row's menu button."""
        index = self.model().index_of(item)
        box = RowLayout(item, self.visualRect(index)).buttons.get("more")
        return self.viewport().mapToGlobal(box.bottomLeft() if box else self.visualRect(index).center())

    def _hit(self, point: QPoint) -> tuple[FileItem | None, str]:
        index = self.indexAt(point)
        item = index.data(ITEM) if index.isValid() else None
        return item, RowLayout(item, self.visualRect(index)).action_at(point) if item else ""

    def mouseMoveEvent(self, event) -> None:
        super().mouseMoveEvent(event)
        item, hot = self._hit(event.position().toPoint())
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor if item else Qt.CursorShape.ArrowCursor)
        if hot != self.hot:
            self.hot = hot
            self.viewport().update()

    def mousePressEvent(self, event) -> None:
        self.keyboard = False
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        item, action = self._hit(event.position().toPoint())
        if event.button() != Qt.MouseButton.LeftButton or item is None or item is not self.current_item():
            return
        if action:
            self.acted.emit(action, item, self.menu_point(item))
        else:
            self.picked.emit(item)

    def mouseDoubleClickEvent(self, event) -> None:
        item, action = self._hit(event.position().toPoint())
        if item and not action and event.button() == Qt.MouseButton.LeftButton:
            self.launched.emit(item)

    def contextMenuEvent(self, event) -> None:
        by_mouse = event.reason() == event.Reason.Mouse
        item = self._hit(event.pos())[0] if by_mouse else self.current_item()
        if item and not item.busy:
            self.acted.emit("more", item, event.globalPos() if by_mouse else self.menu_point(item))

    def keyPressEvent(self, event) -> None:
        self.keyboard = True
        key, item = event.key(), self.current_item()
        if key in (Qt.Key.Key_Space, Qt.Key.Key_Delete):
            event.ignore()  # The window plays, stops or removes the file.
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and item:
            self.picked.emit(item)
        elif key == Qt.Key.Key_Up and self.currentIndex().row() <= 0:
            self.left_top.emit()
        else:
            super().keyPressEvent(event)
            self.viewport().update()

    def keyboardSearch(self, _text: str) -> None:
        """Typing belongs to the field above; Space plays the open file."""

    def viewportEvent(self, event) -> bool:
        if event.type() == QEvent.Type.ToolTip:
            item, action = self._hit(event.pos())
            names = {"stop": t("row.stop"), "more": t("row.more"), "retry": retry_text(item) if item else ""}
            QToolTip.showText(event.globalPos(), names.get(action) or (item.title if item else ""), self)
            return True
        return super().viewportEvent(event)
