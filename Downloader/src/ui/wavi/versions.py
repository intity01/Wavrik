"""Everything the window knows about versions: the app, yt-dlp, and the smaller programs they use."""

from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from src.core import app_process
from src.core.config import Config
from src.core.update_models import UpdatePhase
from src.ui.update_controller import UpdateController

from .parts import Part
from .words import t


class Versions(QObject):
    """`engine` is None when the window runs without its own yt-dlp updater."""

    engine_changed = pyqtSignal()

    def __init__(self, deps, window):
        super().__init__(window)
        self._window = window
        app = UpdateController(deps.updater, deps.config, self)
        self.app = Part("app", Config.VERSION, app, ("up.saved", "row.folder", app.open_folder))
        self.engine: Part | None = None
        self.manager = deps.engine
        if self.manager:
            updates = UpdateController(self.manager, deps.config, self)
            self.engine = Part("engine", self.manager.version, updates, ("up.restart", "up.restart.now", self.restart))
            self.engine.changed.connect(self.engine_changed)

    @property
    def parts(self) -> list[Part]:
        return [part for part in (self.app, self.engine) if part]

    def start(self) -> None:
        for part in self.parts:
            part.updates.start()

    def engine_is_old(self) -> bool:
        """True when a newer yt-dlp is known, so a site that changed may work again with it."""
        phases = {UpdatePhase.AVAILABLE, UpdatePhase.DOWNLOADING, UpdatePhase.READY}
        return bool(self.engine) and self.engine.state.phase in phases and not self.engine.state.is_declined

    def fix_engine(self) -> None:
        """The next step towards a newer yt-dlp, whichever one that is."""
        if self.engine.state.phase != UpdatePhase.DOWNLOADING:
            self.engine.notice().run()

    def set_channel(self) -> None:
        self.engine.updates.check()

    def version_before(self) -> str:
        """The yt-dlp to go back to: an earlier package, "built-in", or "" when there is none."""
        state = self.manager.store.state() if self.manager else {"active": "", "previous": ""}
        return (state["previous"] or t("up.built.in")) if state["active"] else ""

    def go_back(self) -> None:
        before = self.version_before()
        self.manager.store.go_back()
        self._window.toast.say(t("up.back.done", v=before), t("up.restart.now"), self.restart)
        self.engine.updates.forget()

    def restart(self) -> None:
        """Only when nothing is running, so no download is cut off."""
        if any(item.busy for item in self._window.model.items):
            self._window.toast.say(t("up.busy"))
            return
        self._window.cleanup()
        app_process.start_again()
        QApplication.quit()

    def cleanup(self) -> None:
        for part in self.parts:
            part.updates.cleanup()
