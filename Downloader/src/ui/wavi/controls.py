"""Panel controls: a value menu, an on/off row, a section that opens, a seek bar."""

from __future__ import annotations

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QMenu,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from src.ui.theme.paint import colors, icon

from .marks import Check
from .widgets import label


class ValueMenu(QPushButton):
    """A button that shows the current value and opens the others."""

    picked = pyqtSignal(object)

    def __init__(self, name: str, values: list[tuple[object, str]], current: object):
        super().__init__(next((text for value, text in values if value == current), ""))
        self.setProperty("wavi", "secondary")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setIcon(icon("down", colors()["text"], 10, gap=8))
        self.setIconSize(QSize(18, 10))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(f"{name} {self.text()}")
        self._name, self._values, self._current = name, values, current
        self.clicked.connect(self._open)

    def _open(self) -> None:
        menu = QMenu(self)
        for value, text in self._values:
            action = QAction(text, menu, checkable=True, checked=value == self._current)
            action.triggered.connect(lambda _checked=False, v=value: self._pick(v))
            menu.addAction(action)
        menu.exec(self.mapToGlobal(self.rect().bottomLeft()))

    def _pick(self, value: object) -> None:
        self._current = value
        self.setText(next(text for one, text in self._values if one == value))
        self.setAccessibleName(f"{self._name} {self.text()}")
        self.picked.emit(value)


class OptionRow(QWidget):
    """A name on the left and its control on the right."""

    def __init__(self, name: str, control: QWidget):
        super().__init__()
        self.name, self.control = label(name, wrap=True), control
        self.setMinimumHeight(40)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(16)
        row.addWidget(self.name, 1)
        row.addWidget(control)


class SwitchRow(OptionRow):
    """An on/off setting; a click anywhere on the row changes it."""

    def __init__(self, name: str, on: bool, changed):
        box = Check()
        box.setChecked(on)
        box.setAccessibleName(name)
        box.toggled.connect(changed)
        super().__init__(name, box)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.control.toggle()


class Section(QWidget):
    """A heading that opens and closes the widgets below it."""

    toggled = pyqtSignal(bool)

    def __init__(self, name: str):
        super().__init__()
        self.head = QPushButton(name, checkable=True)
        self.head.setObjectName("SectionHead")
        self.head.setProperty("wavi", "flat")
        self.head.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.head.setCursor(Qt.CursorShape.PointingHandCursor)
        self.head.setIconSize(QSize(12, 12))
        self.head.toggled.connect(self._toggle)
        self.body = QWidget()
        self.rows = QVBoxLayout(self.body)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.rows.setSpacing(4)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(4)
        column.addWidget(self.head)
        column.addWidget(self.body)
        self._toggle(False)

    def _toggle(self, is_open: bool) -> None:
        self.body.setVisible(is_open)
        self.head.setIcon(icon("up" if is_open else "down", colors()["text"], 12))
        self.head.setAccessibleDescription("")
        self.toggled.emit(is_open)


class SeekBar(QSlider):
    """A click jumps straight to that point."""

    sought = pyqtSignal(int)

    def __init__(self):
        super().__init__(Qt.Orientation.Horizontal)
        self.setMinimumHeight(40)
        self.setSingleStep(5)
        self.setPageStep(15)
        self.sliderMoved.connect(self.sought)
        self.actionTriggered.connect(lambda _action: self.sought.emit(self.sliderPosition()))

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.width() > 16:
            part = (event.position().x() - 8) / (self.width() - 16)
            self.setSliderPosition(round(part * self.maximum()))
            self.sought.emit(self.sliderPosition())
        super().mousePressEvent(event)
