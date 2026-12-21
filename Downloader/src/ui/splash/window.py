"""A small card in the middle of the screen: Wavi, and a line of text only when there is something to say."""

from __future__ import annotations

import time
from pathlib import Path

from PyQt6.QtCore import QPropertyAnimation, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from src.ui.theme.contrast import active_theme
from src.ui.theme.tokens import palette

from . import mark

_ICON = Path(__file__).parents[2] / "core" / "app.ico"
_SIDE, _MARK, _TOP, _TOP_TROUBLE = 320, 160, 80, 24
_SWAY_IN, _SWAY_OUT = 0.6, 0.2  # Seconds for the waiting motion to start and to end.


class Splash(QWidget):
    closed = pyqtSignal()

    def __init__(self, config, still: bool = False):
        super().__init__(None, Qt.WindowType.SplashScreen | Qt.WindowType.FramelessWindowHint)
        self.setObjectName("Splash")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)  # For the round corners.
        self.setWindowTitle("Wavi")
        self.setWindowIcon(QIcon(str(_ICON)))
        self.setFixedSize(_SIDE, _SIDE)
        self._config, self.still, self._broken = config, still, False
        self._colors = palette(active_theme(config))
        self._started, self._resting, self._fade = 0.0, 0.0, None
        self._text: QLabel | None = None
        self._buttons: list[QPushButton] = []

    def open(self) -> None:
        self.move(self.screen().availableGeometry().center() - self.rect().center())
        self.setWindowOpacity(0)
        self._started = time.perf_counter()
        self.show()
        self.fade(1, 160)

    def age(self) -> float:
        return time.perf_counter() - self._started

    def settle(self) -> bool:
        """End the motion. True when the picture is at rest and the window may be built."""
        if self.still:
            return True
        self._resting = self._resting or max(mark.INTRO, self.age())
        return self.age() >= self._resting + (_SWAY_OUT if self._resting > mark.INTRO else 0)

    def _sway(self, age: float) -> float:
        if self._resting:
            start = self._amount(self._resting)
            return start * max(0.0, 1 - (age - self._resting) / _SWAY_OUT)
        return self._amount(age)

    def _amount(self, age: float) -> float:
        return min(1.0, max(0.0, (age - mark.INTRO) / _SWAY_IN))

    def fade(self, to: float, ms: int, done=None) -> None:
        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade.setDuration(ms)
        self._fade.setStartValue(self.windowOpacity())
        self._fade.setEndValue(to)
        if done:
            self._fade.finished.connect(done)
        self._fade.start()

    def say(self, text: str, buttons: tuple = ()) -> None:
        """Show a line under the picture. `buttons` are (text, action); without any, the line is only news."""
        if self._text is None:
            self._build_text()
        if self._text.text() == text:
            return
        self._text.setText(text)
        self._text.setVisible(bool(text))
        for button in self._buttons:
            button.deleteLater()
        self._buttons = [self._button(*given) for given in buttons]
        if self._buttons:
            self._buttons[0].setFocus()
        self.update()

    def _build_text(self) -> None:
        from src.ui.theme.styles import applyTheme

        applyTheme(self, self._config)
        self._text = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self._text.setWordWrap(True)
        self._row = QHBoxLayout()
        self._row.setSpacing(8)
        column = QVBoxLayout(self)
        column.setContentsMargins(24, 16, 24, 24)
        column.setSpacing(16)
        column.addStretch(1)
        column.addWidget(self._text)
        column.addLayout(self._row)

    def _button(self, text: str, action) -> QPushButton:
        from src.ui.components.controls import RingButton

        button = RingButton(text)
        button.setProperty("wavi", "secondary" if self._row.count() else "primary")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(action)
        self._row.addWidget(button)
        return button

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(self._colors["border"]), 1))
        painter.setBrush(QColor(self._colors["bg"]))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)
        place = QRectF((_SIDE - _MARK) / 2, _TOP_TROUBLE if self._buttons else _TOP, _MARK, _MARK)
        if not self._broken:
            try:
                if self.still or self._buttons:
                    mark.paint(painter, place)
                else:
                    mark.paint(painter, place, self.age(), self._sway(self.age()))
                return
            except Exception:  # noqa: BLE001 - a fault in the drawing must not keep the app from opening.
                self._broken = True
        painter.resetTransform()
        painter.setClipping(False)
        self.windowIcon().paint(painter, place.toRect())

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close()

    def closeEvent(self, event) -> None:
        self.closed.emit()
        event.accept()
