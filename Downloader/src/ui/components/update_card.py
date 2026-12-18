"""Software update controls in Settings; a view of the shared update controller."""

from __future__ import annotations

from PyQt6.QtWidgets import QFrame

from src.core.update_models import UpdatePhase, UpdateState
from src.ui.i18n import tr

from . import update_card_view
from .update_text import amount, confirm_download, headline


class UpdateCard(QFrame):
    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self._controller = controller
        self._lang = "en"
        self.setObjectName("SettingsCard")
        update_card_view.build(self)
        controller.changed.connect(self._show_state)
        self._show_state(controller.state)

    def setLanguage(self, lang: str) -> None:
        self._lang = lang
        update_card_view.set_language(self, lang)
        self._show_state(self._controller.state)

    def _show_state(self, state: UpdateState) -> None:
        safe = bool(state.info and state.info.can_download_safely)
        downloading = state.phase == UpdatePhase.DOWNLOADING
        busy = downloading or state.phase == UpdatePhase.CHECKING
        self.statusLabel.setText(self._status(state))
        self.amountLabel.setText(amount(state) if downloading else "")
        self.amountLabel.setVisible(downloading)
        self.progressBar.setVisible(downloading)
        self.progressBar.setRange(0, 100 if state.total else 0)
        self.progressBar.setValue(state.percent)
        self.checkButton.setEnabled(self._controller.manager.isConfigured and not busy)
        self.releaseButton.setVisible(bool(state.info))
        self.downloadButton.setVisible(safe and state.phase in (UpdatePhase.AVAILABLE, UpdatePhase.FAILED))
        self.cancelButton.setVisible(downloading)
        self.folderButton.setVisible(state.phase == UpdatePhase.READY)

    def _status(self, state: UpdateState) -> str:
        if state.phase == UpdatePhase.IDLE:
            configured = self._controller.manager.isConfigured
            return tr("set.updates_configured" if configured else "set.updates_not_configured", self._lang)
        if state.phase == UpdatePhase.CHECKING:
            return tr("set.checking_updates", self._lang)
        if state.phase == UpdatePhase.LATEST:
            return tr("set.latest_version", self._lang)
        if state.phase == UpdatePhase.FAILED:
            return state.error
        if state.phase == UpdatePhase.READY:
            return tr("set.download_complete", self._lang).replace("{file}", state.file_name)
        if state.phase == UpdatePhase.AVAILABLE:
            kind = "safe" if state.info.can_download_safely else "generic"
            return tr(f"set.update_available_{kind}", self._lang).replace("{version}", state.info.version)
        return headline(state, self._lang)

    def _confirm_download(self) -> None:
        confirm_download(self._controller, self.window(), self._lang)

    def _save_automatic_check(self, enabled: bool) -> None:
        self._controller.config.update(autoCheckUpdates=enabled)
