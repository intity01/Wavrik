"""The panel on the right: a title, a way out, one view below them, and its main button kept in sight."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from .widgets import icon_button, label, set_icon
from .words import t

MIN_WIDTH, MAX_WIDTH, WIDTH = 280, 440, 320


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
        self.foot = QVBoxLayout()
        self.foot.setContentsMargins(24, 0, 24, 16)
        column.addLayout(self.foot)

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
        self.parentWidget().handle(1).setAccessibleName(t("panel.width"))

    def show_view(self, view: QWidget, title: str, sub: str = "", back: bool = False) -> None:
        """Views are built fresh, so they always show the current state, language and colours.

        A view's `footer`, its main button, stays below the part that scrolls, so it is never out of sight.
        """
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
        while self.foot.count():
            gone = self.foot.takeAt(0).widget()
            gone.hide()
            gone.deleteLater()
        if footer := getattr(view, "footer", None):
            self.foot.addWidget(footer)
        self.title.setText(title)
        self.setAccessibleName(title)
        self.sub.setText(sub)
        self.sub.setVisible(bool(sub))
        self.back.setVisible(back)
        self.close_button.setVisible(not back)
        self.layout().itemAt(0).layout().setContentsMargins(16 if back else 24, 0, 16, 0)
