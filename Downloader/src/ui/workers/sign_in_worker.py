"""Read sign-ins from Firefox or a file away from the window's thread."""

from __future__ import annotations

from PyQt6.QtCore import QObject, QRunnable, pyqtSignal

from src.core.sign_in import SignIns
from src.services.browser_sign_in import from_firefox


class SignInSignals(QObject):
    done = pyqtSignal(list)
    failed = pyqtSignal(str)


class SignInWorker(QRunnable):
    """Without `path` the sign-ins come from Firefox."""

    def __init__(self, store: SignIns, signals: SignInSignals, path: str = ""):
        super().__init__()
        self._store, self._signals, self._path = store, signals, path

    def run(self) -> None:
        try:
            sites = self._store.add_file(self._path) if self._path else self._store.add(from_firefox())
        except FileNotFoundError:
            self._signals.failed.emit("sign.failed" if self._path else "sign.no.firefox")
        except Exception:  # noqa: BLE001 - the text of the error could hold cookie values, so it is not passed on.
            self._signals.failed.emit("sign.failed")
        else:
            self._signals.done.emit(sites)
