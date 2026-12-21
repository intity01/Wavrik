"""The list and the panel side by side, with a handle between them."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QSplitter, QSplitterHandle, QWidget

from src.ui.theme.paint import colors

from .side_panel import MAX_WIDTH, MIN_WIDTH, WIDTH, SidePanel

_GRID, _KEY_STEP = 8, 16


class _Handle(QSplitterHandle):
    """Drag, or focus it and use the arrow keys."""

    def __init__(self, orientation, parent):
        super().__init__(orientation, parent)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self.hasFocus() or self.underMouse():  # The style sheet cannot tell when a handle has the focus.
            QPainter(self).fillRect(self.rect(), QColor(colors()["accent"]))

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
        panel.retranslate()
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
