"""The parts that update by themselves, and what to say about each one."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PyQt6.QtCore import QObject, pyqtSignal

from src.core.engine_updater import NEEDS_APP, NOT_GENUINE
from src.core.update_models import UpdatePhase, UpdateState

from .words import t

_MB = 1_000_000


@dataclass(frozen=True)
class Notice:
    text: str
    action: str
    run: Callable[[], None]


class Part(QObject):
    """`key` is "app" or "engine". `finish` is the last step once its update is saved."""

    changed = pyqtSignal()

    def __init__(self, key: str, version: str, updates, finish: tuple[str, str, Callable[[], None]]):
        super().__init__(updates)
        self.key, self.version, self.updates = key, version, updates
        self._finish = finish
        self._hidden: tuple | None = None
        updates.changed.connect(lambda _state: self.changed.emit())

    @property
    def state(self) -> UpdateState:
        return self.updates.state

    def name(self, version: str = "") -> str:
        return t(f"up.{self.key}", v=version or self.version)

    def is_news(self) -> bool:
        """True while there is something to say outside the settings."""
        news = {UpdatePhase.AVAILABLE, UpdatePhase.DOWNLOADING, UpdatePhase.READY, UpdatePhase.FAILED}
        if self.state.phase not in news or self.state.info is None or self.state.is_declined:
            return False
        return self._hidden != self._moment()

    def hide(self) -> None:
        self._hidden = self._moment()
        self.changed.emit()

    def _moment(self) -> tuple:
        return self.state.phase, self.state.info

    def notice(self) -> Notice:
        state, updates = self.state, self.updates
        name = self.name(state.info.version) if state.info else self.name()
        if state.phase == UpdatePhase.AVAILABLE:
            return Notice(t("up.new", name=name), *self._get())
        if state.phase == UpdatePhase.DOWNLOADING:
            return Notice(_progress(state, name), t("cancel"), updates.cancel)
        if state.phase == UpdatePhase.READY:
            words, action, run = self._finish
            return Notice(t(words, name=name), t(action), run)
        if state.phase == UpdatePhase.FAILED:
            again = self._get() if state.info and state.error not in (NEEDS_APP, NOT_GENUINE) else (t("up.check"), updates.check)
            return Notice(_failure(state, name), *again)
        words = {UpdatePhase.CHECKING: "up.checking", UpdatePhase.LATEST: "up.latest"}.get(state.phase)
        return Notice(t(words) if words else "", t("up.check"), updates.check)

    def _get(self) -> tuple[str, Callable[[], None]]:
        if self.state.info.can_download_safely:
            return t("up.get"), self.updates.download
        return t("up.page"), self.updates.open_release


def _progress(state: UpdateState, name: str) -> str:
    total = state.total or state.package_size
    if total and state.written >= total:
        return t("up.trying", name=name)
    done, whole = (f"{size / _MB:.1f}" for size in (state.written, total))
    return t("up.loading", name=name, n=state.percent, done=done, all=whole)


def _failure(state: UpdateState, name: str) -> str:
    if not state.info:
        return t("up.failed.check")
    return t({NEEDS_APP: "up.needs.app", NOT_GENUINE: "up.not.genuine"}.get(state.error, "up.failed"), name=name)
