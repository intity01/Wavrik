"""Check boxes and radio buttons drawn in our own colours, so that they stay readable."""

from __future__ import annotations

from PyQt6.QtCore import QPoint, QRectF
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QCheckBox, QRadioButton, QStyle, QStyleOptionButton

from src.ui.theme.paint import centered, colors, draw_icon, draw_ring

_SIZE = 18
_INSET = 8  # Room for the focus ring around a box with text.
_TARGET = 38  # Easy to hit: the whole row answers, not only the small box.


def _paint(button, part: QStyle.SubElement, label: QStyle.ControlElement, radius: float) -> None:
    option = QStyleOptionButton()
    button.initStyleOption(option)
    c, on = colors(), button.isChecked()
    place = QRectF(button.style().subElementRect(part, option, button)) if button.text() else QRectF(button.rect())
    place.translate(_INSET if button.text() else 0, 0)
    box = centered(place, _SIZE).adjusted(1, 1, -1, -1)
    painter = QPainter(button)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(c["accent"] if on else c["border_strong"]), 1.5))
    painter.setBrush(QColor(c["accent"] if on else c["surface"]))
    painter.drawRoundedRect(box, radius, radius)
    if on:
        _mark(painter, box, c["accent_text"], radius)
    if button.hasFocus():
        draw_ring(painter, QRectF(button.rect()), c["accent"])
    if button.text():
        option.rect = button.rect().adjusted(int(box.right()) + 8, 0, 0, 0)
        button.style().drawControl(label, option, painter, button)


def _mark(painter: QPainter, box: QRectF, color: str, radius: float) -> None:
    if radius < _SIZE / 4:
        draw_icon(painter, "ok", centered(box, 12), color)
        return
    painter.setPen(QColor(color))
    painter.setBrush(QColor(color))
    painter.drawEllipse(centered(box, 5))


class Check(QCheckBox):
    def __init__(self, text: str = ""):
        super().__init__(text)
        self.setMinimumSize(_TARGET, _TARGET)

    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, _event) -> None:
        _paint(self, QStyle.SubElement.SE_CheckBoxIndicator, QStyle.ControlElement.CE_CheckBoxLabel, 4)


class Radio(QRadioButton):
    def __init__(self, text: str = ""):
        super().__init__(text)
        self.setMinimumHeight(_TARGET)

    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, _event) -> None:
        _paint(self, QStyle.SubElement.SE_RadioButtonIndicator, QStyle.ControlElement.CE_RadioButtonLabel, _SIZE / 2 - 1)
