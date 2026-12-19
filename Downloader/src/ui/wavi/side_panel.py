"""The panel on the right: a title, a way out, and one view below them."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QScrollArea,
    QSplitter,
    QSplitterHandle,
    QVBoxLayout,
    QWidget,
)

from .widgets import icon_button, label, set_icon
from .words import t

MIN_WIDTH, MAX_WIDTH, WIDTH = 280, 440, 320
_GRID, _KEY_STEP = 8, 16


class SidePanel(QFrame):
    closed = pyqtSignal()
    went_back = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SidePanel")
        self.setMinimumWidth(MIN_WIDTH)
        self.setMaximumWidth(MAX_WIDTH)
        self.back = icon_button("back", t("back"), self.went_back.emit)
        self.title = label("", "head", wrap=True)
        self.sub = label("", "small", wrap=True)
        self.close_button = icon_button("x", t("close"), self.closed.emit)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 16, 0, 0)
        column.setSpacing(8)
        column.addLayout(self._head())
        column.addWidget(self.scroll, 1)

    def _head(self) -> QHBoxLayout:
        titles = QVBoxLayout()
        titles.setContentsMargins(0, 6, 0, 0)
        titles.setSpacing(0)
        titles.addWidget(self.title)
        titles.addWidget(self.sub)
        head = QHBoxLayout()
        head.setContentsMargins(24, 0, 16, 0)
        head.setSpacing(8)
        head.addWidget(self.back, 0, Qt.AlignmentFlag.AlignTop)
        head.addLayout(titles, 1)
        head.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignTop)
        return head

    def retranslate(self) -> None:
        set_icon(self.back, "back", t("back"))
        set_icon(self.close_button, "x", t("close"))

    def show_view(self, view: QWidget, title: str, sub: str = "", back: bool = False) -> None:
        """Views are built fresh, so they always show the current state, language and colours."""
        body = QWidget()
        body.setObjectName("PanelBody")
        column = QVBoxLayout(body)
        column.setContentsMargins(24, 8, 24, 24)
        column.addWidget(view)
        column.addStretch(1)
        if old := self.scroll.takeWidget():
            old.hide()
            old.deleteLater()  # A button in the old view may be what asked for the new one.
        self.scroll.setWidget(body)
        self.title.setText(title)
        self.sub.setText(sub)
        self.sub.setVisible(bool(sub))
        self.back.setVisible(back)
        self.close_button.setVisible(not back)
        self.layout().itemAt(0).layout().setContentsMargins(16 if back else 24, 0, 16, 0)


class _Handle(QSplitterHandle):
    """Drag, or focus it and use the arrow keys."""

    def __init__(self, orientation, parent):
        super().__init__(orientation, parent)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def keyPressEvent(self, event) -> None:
        step = {Qt.Key.Key_Left: _KEY_STEP, Qt.Key.Key_Right: -_KEY_STEP}.get(event.key())
        if step is None:
            super().keyPressEvent(event)
        else:
            self.splitter().set_panel_width(self.splitter().panel_width() + step)


class WorkArea(QSplitter):
    """The list, and the panel beside it."""

    resized = pyqtSignal(int)

    def __init__(self, left: QWidget, panel: SidePanel):
        super().__init__(Qt.Orientation.Horizontal)
        self.setObjectName("WorkArea")
        self.setHandleWidth(_GRID)
        self.setChildrenCollapsible(False)
        self.addWidget(left)
        self.addWidget(panel)
        self.setStretchFactor(0, 1)
        self.setStretchFactor(1, 0)
        self._width = WIDTH
        self.splitterMoved.connect(lambda _pos, _index: self._keep(self.widget(1).width()))

    def createHandle(self) -> QSplitterHandle:
        return _Handle(self.orientation(), self)

    def panel_width(self) -> int:
        return self._width

    def set_panel_width(self, width: int) -> None:
        self._keep(width)
        self.setSizes([max(0, self.width() - self._width - _GRID), self._width])

    def _keep(self, width: int) -> None:
        self._width = max(MIN_WIDTH, min(MAX_WIDTH, round(width / _GRID) * _GRID))
        self.resized.emit(self._width)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.widget(1).isVisible():
            self.setSizes([max(0, self.width() - self._width - _GRID), self._width])
