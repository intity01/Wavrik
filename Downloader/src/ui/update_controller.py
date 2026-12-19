"""One owner for update checks and downloads, shared by every view that shows them."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from threading import Event

from PyQt6.QtCore import QObject, QThreadPool, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices

from src.core.update_models import UpdatePhase, UpdateState
from src.services.platform_actions import open_parent
from src.ui.workers.update_worker import CheckUpdateWorker, DownloadUpdateWorker, UpdateSignals

_RECHECK_MS = 24 * 60 * 60 * 1000


class UpdateController(QObject):
    changed = pyqtSignal(object)

    def __init__(self, manager, config, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.config = config
        self.state = UpdateState()
        self._before_check = self.state
        self._check_signals: UpdateSignals | None = None
        self._download_signals: UpdateSignals | None = None
        self._cancelled = Event()
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(1)
        self._timer = QTimer(self)
        self._timer.setInterval(_RECHECK_MS)
        self._timer.timeout.connect(self._automatic_check)

    def start(self) -> None:
        """Check now and once a day, for people who leave the app open."""
        self._timer.start()
        self._automatic_check()

    def check(self, silent: bool = False) -> None:
        """A silent check only speaks up when it finds something."""
        if self.state.phase in (UpdatePhase.CHECKING, UpdatePhase.DOWNLOADING):
            return
        self._before_check = self.state
        if not silent:
            self._set(UpdateState(UpdatePhase.CHECKING))
        if self._check_signals:
            return
        self._check_signals = signals = UpdateSignals()
        signals.checked.connect(self._checked)
        signals.error.connect(self._check_failed)
        self._pool.start(CheckUpdateWorker(self.manager, signals))

    def download(self) -> None:
        info = self.state.info
        if self.state.phase == UpdatePhase.DOWNLOADING or not (info and info.can_download_safely):
            return
        self._cancelled = Event()
        self._download_signals = signals = UpdateSignals()
        signals.progress.connect(self._progressed)
        signals.downloaded.connect(self._downloaded)
        signals.error.connect(self._download_failed)
        self._set(UpdateState(UpdatePhase.DOWNLOADING, info, total=info.asset.size))
        folder = Path(self.config.get("downloadPath")) / "Updates"
        self._pool.start(DownloadUpdateWorker(self.manager, info, folder, signals, self._cancelled))

    def cancel(self) -> None:
        if self.state.phase == UpdatePhase.DOWNLOADING:
            self._cancelled.set()
            self._download_signals = None
            self._set(UpdateState(UpdatePhase.AVAILABLE, self.state.info))

    def forget(self) -> None:
        """Stop offering what was found, for example after going back to an earlier version."""
        self.cancel()
        self._set(UpdateState())

    def open_release(self) -> None:
        if self.state.info:
            QDesktopServices.openUrl(QUrl(self.state.info.release_url))

    def open_folder(self) -> None:
        if self.state.path:
            open_parent(self.state.path)

    def cleanup(self) -> None:
        self._timer.stop()
        self._cancelled.set()
        self._pool.clear()
        self._pool.waitForDone(2000)

    def _automatic_check(self) -> None:
        if self.manager.isConfigured and self.config.get("autoCheckUpdates", True):
            self.check(silent=True)

    def _set(self, state: UpdateState) -> None:
        self.state = state
        self.changed.emit(state)

    def _checked(self, info) -> None:
        self._check_signals = None
        if self.state.phase == UpdatePhase.DOWNLOADING:
            return
        known = self._before_check
        if info and known.phase == UpdatePhase.READY and known.info.version == info.version:
            self._set(known)
        else:
            self._set(UpdateState(UpdatePhase.AVAILABLE if info else UpdatePhase.LATEST, info))

    def _check_failed(self, message: str) -> None:
        self._check_signals = None
        if self.state.phase == UpdatePhase.CHECKING:
            self._set(UpdateState(UpdatePhase.FAILED, error=message))

    def _progressed(self, written: int, total: int) -> None:
        if self._is_current_download():
            self._set(replace(self.state, written=written, total=total))

    def _downloaded(self, path: str) -> None:
        if self._is_current_download():
            self._set(replace(self.state, phase=UpdatePhase.READY, path=Path(path)))

    def _download_failed(self, message: str) -> None:
        if self._is_current_download():
            self._set(replace(self.state, phase=UpdatePhase.FAILED, error=message))

    def _is_current_download(self) -> bool:
        """Signals from a cancelled download can still arrive after a new one began."""
        return self._download_signals is not None and self.sender() is self._download_signals
