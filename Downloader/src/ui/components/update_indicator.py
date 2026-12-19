"""Top-right update status: what is available, what is downloading, and how far along it is."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from src.core.update_models import UpdatePhase, UpdateState
from src.ui.i18n import tr

from .controls import ElidedLabel, ProgressBar, PushButton, ToolButton
from .update_text import amount, confirm_download, headline

_MAX_WIDTH = 660


class UpdateIndicator(QWidget):
    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self._controller = controller
        self._lang = "en"
        self._dismissed: tuple[str, str] | None = None
        outer = QHBoxLayout(self)
        outer.setContentsMargins(24, 10, 24, 6)
        panel = QFrame(objectName="UpdateIndicator")
        panel.setMaximumWidth(_MAX_WIDTH)
        outer.addStretch(1)
        outer.addWidget(panel, 1000)
        self._build(panel)
        controller.changed.connect(self._show_state)
        self._show_state(controller.state)

    def _build(self, panel: QFrame) -> None:
        column = QVBoxLayout(panel)
        column.setContentsMargins(12, 6, 6, 6)
        column.setSpacing(4)
        row = QHBoxLayout()
        row.setSpacing(10)
        self.titleLabel = ElidedLabel("")
        self.amountLabel = QLabel("", objectName="MonoValue")
        self.actionButton = PushButton("")
        self.dismissButton = ToolButton("")
        self.actionButton.clicked.connect(self._act)
        self.dismissButton.clicked.connect(self._dismiss)
        row.addWidget(self.titleLabel, 1)
        row.addWidget(self.amountLabel, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(self.actionButton)
        row.addWidget(self.dismissButton)
        self.progressBar = ProgressBar()
        self.progressBar.setTextVisible(False)
        column.addLayout(row)
        column.addWidget(self.progressBar)

    def setLanguage(self, lang: str) -> None:
        self._lang = lang
        self._show_state(self._controller.state)

    def _show_state(self, state: UpdateState) -> None:
        self.setVisible(bool(state.info) and self._key(state) != self._dismissed)
        if not state.info:
            return
        downloading = state.phase == UpdatePhase.DOWNLOADING
        self.titleLabel.setText(headline(state, self._lang))
        self.amountLabel.setText(amount(state))
        self.amountLabel.setVisible(bool(self.amountLabel.text()))
        self.actionButton.setText(tr(self._action_key(state), self._lang))
        self.dismissButton.setText(tr("banner.dismiss", self._lang))
        self.dismissButton.setVisible(not downloading)
        self.progressBar.setVisible(downloading)
        self.progressBar.setRange(0, 100 if state.total else 0)
        self.progressBar.setValue(state.percent)
        self.progressBar.setAccessibleName(f"{self.titleLabel.text()} {self.amountLabel.text()}")

    @staticmethod
    def _action_key(state: UpdateState) -> str:
        if state.phase == UpdatePhase.AVAILABLE:
            return "upd.update" if state.info.can_download_safely else "set.open_release"
        return {
            UpdatePhase.DOWNLOADING: "upd.cancel",
            UpdatePhase.READY: "upd.open_folder",
            UpdatePhase.FAILED: "upd.retry",
        }[state.phase]

    def _act(self) -> None:
        state = self._controller.state
        if state.phase == UpdatePhase.DOWNLOADING:
            self._controller.cancel()
        elif state.phase == UpdatePhase.READY:
            self._controller.open_folder()
        elif state.phase == UpdatePhase.FAILED:
            self._controller.download()
        elif state.info.can_download_safely:
            confirm_download(self._controller, self.window(), self._lang)
        else:
            self._controller.open_release()

    def _dismiss(self) -> None:
        self._dismissed = self._key(self._controller.state)
        self.hide()

    @staticmethod
    def _key(state: UpdateState) -> tuple[str, str]:
        return (state.phase.value, state.info.version if state.info else "")
