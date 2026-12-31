"""Signing in to sites and out of them, with the questions and messages that belong to it."""

from __future__ import annotations

from PyQt6.QtCore import QFile, QObject, QThreadPool, pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QWidget

from src.core.sign_in import SignIns, sign_ins
from src.ui.workers.sign_in_worker import SignInSignals, SignInWorker

from .toast import Toast, ask
from .words import t


class SignInActions(QObject):
    changed = pyqtSignal()

    def __init__(self, config, toast: Toast, window: QWidget):
        super().__init__(window)
        self.store: SignIns | None = sign_ins(config)
        self.busy, self._config = False, config
        self._toast, self._window, self._path = toast, window, ""
        self._signals = SignInSignals()  # No parent: the window can close before the answer comes.
        self._signals.done.connect(self._done)
        self._signals.failed.connect(self._failed)
        self._bring_over(config)

    def _bring_over(self, config) -> None:
        """Older versions remembered where a cookies.txt file was. Its sign-ins move into the encrypted store."""
        if self.store and (path := str(config.get("cookieFile", "") or "")):
            self._read(path, quiet=True)  # The setting goes once they are in, so a failed try is made again.

    def _read(self, path: str = "", quiet: bool = False) -> None:
        if self.busy or not self.store:
            return
        self.busy, self._path, self._quiet = True, path, quiet
        self.changed.emit()
        QThreadPool.globalInstance().start(SignInWorker(self.store, self._signals, path))

    def from_firefox(self) -> None:
        self._read()

    def from_file(self) -> None:
        if path := QFileDialog.getOpenFileName(self._window, t("sign.file"), "", "cookies.txt (*.txt)")[0]:
            self._read(path)

    def _done(self, sites: list[str]) -> None:
        self.busy = False
        self.changed.emit()
        if self._quiet or sites:  # A newer sign-in must not be replaced by the old file later.
            self._config.update(cookieFile="")
        if self._quiet:
            return
        if not sites:
            self._toast.say(t("sign.none"))
        elif self._path:
            path = self._path
            self._toast.say(t("sign.done.file", sites=", ".join(sites)), t("sign.bin"), lambda: self._bin(path))
        else:
            self._toast.say(t("sign.done", sites=", ".join(sites)))

    def _failed(self, words: str) -> None:
        self.busy = False
        self.changed.emit()
        if not self._quiet:
            self._toast.say(t(words))

    def _bin(self, path: str) -> None:
        moved = QFile.moveToTrash(path)
        self._toast.say(t("toast.trashed" if (moved[0] if isinstance(moved, tuple) else moved) else "toast.trash.failed"))

    def remove(self, site: str = "") -> None:
        title = t("sign.out.title", site=site) if site else t("sign.out.every")
        if self.store and ask(self._window, title, t("sign.out.text"), t("sign.out")):
            try:
                self.store.remove(site)
            except OSError:  # Another program holds the file, so nobody was signed out.
                return self._toast.say(t("sign.failed"))
            self.changed.emit()
            self._toast.say(t("sign.removed"))
