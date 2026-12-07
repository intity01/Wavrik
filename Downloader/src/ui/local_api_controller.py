"""Connects the opt-in local API and watch folder to the download workspace."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from src.core.local_api import DEFAULT_PORT, JobRegistry, scan_inbox
from src.core.local_api_server import LocalApiServer, load_or_create_token

INBOX_SCAN_MS = 3000


class LocalApiController(QObject):
    # Emitted from the HTTP thread; Qt queues it onto the GUI thread for the workspace.
    _enqueueRequested = pyqtSignal(str, object, str)

    def __init__(self, workspace, config, logger, parent=None):
        super().__init__(parent)
        self._ws, self._cfg, self._log = workspace, config, logger
        self.registry = JobRegistry()
        self.server: LocalApiServer | None = None
        self.inbox = Path(config.appDataDir) / "inbox"
        self._timer = QTimer(self)
        self._timer.setInterval(INBOX_SCAN_MS)
        self._timer.timeout.connect(self._scanInbox)
        self._enqueueRequested.connect(self._enqueue)
        workspace.itemStateChanged.connect(self._onItemState)

    def start(self) -> bool:
        port = _port(self._cfg.get("localApiPort", DEFAULT_PORT))
        token = load_or_create_token(Path(self._cfg.appDataDir))
        try:
            self.server = LocalApiServer(port, token, self.registry, self._enqueueRequested.emit)
        except OSError as exc:
            self._log.error(f"Local API could not listen on 127.0.0.1:{port}: {exc}")
            return False
        self.server.start()
        self.inbox.mkdir(parents=True, exist_ok=True)
        self._timer.start()
        self._log.info(f"Local API listening on 127.0.0.1:{port}; inbox: {self.inbox}")
        return True

    def stop(self) -> None:
        self._timer.stop()
        if self.server:
            self.server.stop()
            self.server = None

    def _scanInbox(self) -> None:
        scan_inbox(self.inbox, self.registry, self._enqueue)

    def _enqueue(self, job_id: str, urls: list, preset: str) -> None:
        for url, reason in self._ws.addApiUrls(list(urls), preset):
            self.registry.update(url, "rejected", reason)

    def _onItemState(self, url: str, state: str, message: str, file_path: str) -> None:
        self.registry.update(url, state, message, file_path)


def _port(value) -> int:
    try:
        port = int(value)
    except (TypeError, ValueError):
        return DEFAULT_PORT
    return port if 1024 <= port <= 65535 else DEFAULT_PORT
