"""The part of the settings where sites are signed in to."""

from __future__ import annotations

import time
from datetime import date

from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from .controls import Section
from .sign_in_actions import SignInActions
from .widgets import button, label
from .words import t


class SignInSection(Section):
    def __init__(self, actions: SignInActions, is_open: bool):
        super().__init__(t("sign"))
        self._actions = actions
        self.rows.setSpacing(8)
        self.rows.addWidget(label(t("sign.about"), "small", wrap=True))
        sites = actions.store.sites()
        for site, ends in sites.items():
            self.rows.addWidget(self._site(site, ends))
        self.firefox = button(t("sign.reading" if actions.busy else "sign.firefox"), "secondary", actions.from_firefox)
        self.file = button(t("sign.file"), "secondary", actions.from_file)
        for one in (self.firefox, self.file):
            one.setEnabled(not actions.busy)
            self.rows.addWidget(one)
        self.rows.addWidget(label(t("sign.chrome"), "small", wrap=True))
        if len(sites) > 1:
            self.rows.addWidget(button(t("sign.out.all"), "flat", actions.remove))
        self.head.setChecked(is_open)

    def _site(self, site: str, ends: int) -> QWidget:
        row = QWidget()
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(label(site))
        names.addWidget(label(_state(ends), "bad" if 0 < ends < time.time() else "small"))
        out = button(t("sign.out"), "secondary", lambda: self._actions.remove(site))
        out.setAccessibleName(f"{t('sign.out')} {site}")
        line.addLayout(names, 1)
        line.addWidget(out)
        return row


def _state(ends: int) -> str:
    if not ends:
        return t("sign.on")
    if ends < time.time():
        return t("sign.ended")
    return t("sign.until", date=date.fromtimestamp(min(ends, 4_000_000_000)).strftime("%d/%m/%Y"))
