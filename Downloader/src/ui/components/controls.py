"""Small named Qt controls styled by global QSS."""

from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QFontMetrics, QPainter
from PyQt6.QtWidgets import QComboBox, QLabel, QLineEdit, QPushButton, QScrollArea, QSizePolicy

from src.ui.theme.paint import colors, draw_ring

_FILLED = {"primary": "accent_text", "PrimaryButton": "accent_text", "danger": "bg"}


class RingButton(QPushButton):
    """A filled button shows the focus as a ring inside it; the style sheet gives the others theirs."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        tone = _FILLED.get(str(self.property("wavi") or self.objectName()))
        if tone and self.hasFocus():
            draw_ring(QPainter(self), QRectF(self.rect()), colors()[tone], inset=4, radius=5)


class PushButton(QPushButton):
    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setObjectName("SecondaryButton")


class PrimaryPushButton(RingButton):
    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setObjectName("PrimaryButton")


class ToolButton(QPushButton):
    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setObjectName("ToolButton")


class LineEdit(QLineEdit):
    pass


class ComboBox(QComboBox):
    pass


class SmoothScrollArea(QScrollArea):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # It scrolls to the control that has the focus.


class ElidedLabel(QLabel):
    """Single-line label that elides long filenames without expanding parent layouts."""

    def __init__(
        self,
        text: str = "",
        parent=None,
        mode: Qt.TextElideMode = Qt.TextElideMode.ElideMiddle,
        **kwargs,
    ):
        super().__init__(text, parent, **kwargs)
        self._full_text = text
        self._mode = mode
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(60)
        self._update_elided()

    def text(self) -> str:
        return self._full_text

    def setText(self, text: str) -> None:
        self._full_text = text
        self.setToolTip(text if len(text) > 48 else "")
        self._update_elided()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_elided()

    def _update_elided(self) -> None:
        w = self.width()
        if w <= 20:
            super().setText(self._full_text)
            return
        metrics = QFontMetrics(self.font())
        super().setText(metrics.elidedText(self._full_text, self._mode, max(20, w - 4)))
