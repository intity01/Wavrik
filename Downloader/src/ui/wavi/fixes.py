"""When a row failed for a reason the user can do something about, offer that instead of another try."""

from __future__ import annotations

from PyQt6.QtCore import QObject

from src.core.cookie_text import site_of_url

from .items import FileItem
from .words import problem_name


class Fixes(QObject):
    """Sets `fix` on failed rows: "login", "update", or "" when trying again is the best next step."""

    def __init__(self, window):
        super().__init__(window)
        self._window, self._sign, self._versions = window, window.sign_in, window.versions
        self._look_all()
        window.downloads.changed.connect(self._failed)
        self._sign.changed.connect(self._signed)
        self._versions.engine_changed.connect(self._look_all)

    def _look_all(self) -> None:
        for item in self._window.model.items:
            self.look(item)

    def look(self, item: FileItem) -> None:
        problem = problem_name(item.error) if item.state == "fail" and not item.tool else ""
        fix = ""
        if problem == "login" and self._sign.store and (site := site_of_url(item.url)):
            fix = "login"
            item.had_sign_in = site in self._sign.store.sites()
        elif problem == "changed" and self._versions.engine_is_old():
            fix = "update"
        self._set(item, fix)

    def _failed(self, item: FileItem) -> None:
        self.look(item)
        engine = self._versions.engine
        if engine and item.state == "fail" and not item.fix and problem_name(item.error) == "changed":
            engine.updates.check(silent=True)  # The row gets its button when a newer yt-dlp turns up.

    def _set(self, item: FileItem, fix: str) -> None:
        if fix != item.fix:
            item.fix = fix
            self._window.model.changed(item)

    def _signed(self) -> None:
        """A new sign-in: the rows that were waiting for it can be tried again."""
        if self._sign.busy:
            return
        sites = self._sign.store.sites() if self._sign.store else {}
        for item in self._window.model.items:
            if item.fix == "login" and site_of_url(item.url) in sites:
                self._set(item, "")
        self._window.flow.signed_in(sites)

    def run(self, item: FileItem) -> bool:
        """Start what solves the problem. False when there is nothing special to do."""
        if item.fix == "login":
            self._window.control.open_settings("sign_in")
        elif item.fix == "update":
            self._versions.fix_engine()
        return bool(item.fix)
