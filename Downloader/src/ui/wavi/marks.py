"""Check boxes and radio buttons drawn in our own colours, so that they stay readable."""

from __future__ import annotations

from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QCheckBox, QRadioButton, QStyle, QStyleOptionButton

from src.ui.theme.paint import centered, colors, draw_icon

_SIZE = 18


def _paint(button, part: QStyle.SubElement, label: QStyle.ControlElement, radius: float) -> None:
    option = QStyleOptionButton()
    button.initStyleOption(option)
    c, on = colors(), button.isChecked()
    box = centered(QRectF(button.style().subElementRect(part, option, button)), _SIZE).adjusted(1, 1, -1, -1)
    painter = QPainter(button)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    border = c["text"] if button.hasFocus() else c["accent"] if on else c["border_strong"]
    painter.setPen(QPen(QColor(border), 2 if button.hasFocus() else 1.5))
    painter.setBrush(QColor(c["accent"] if on else c["surface"]))
    painter.drawRoundedRect(box, radius, radius)
    if on:
        _mark(painter, box, c["accent_text"], radius)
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
    def paintEvent(self, _event) -> None:
        _paint(self, QStyle.SubElement.SE_CheckBoxIndicator, QStyle.ControlElement.CE_CheckBoxLabel, 4)


class Radio(QRadioButton):
    def paintEvent(self, _event) -> None:
        _paint(self, QStyle.SubElement.SE_RadioButtonIndicator, QStyle.ControlElement.CE_RadioButtonLabel, _SIZE / 2 - 1)
