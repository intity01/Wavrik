"""The part of the settings with every version, each updated on its own."""

from __future__ import annotations

from PyQt6.QtCore import QThreadPool

from src.ui.workers.tool_versions_worker import ToolVersionsSignals, ToolVersionsWorker

from .controls import OptionRow, Section, SwitchRow, ValueMenu
from .update_line import UpdateLine
from .versions import Versions
from .widgets import button, label
from .words import t


class VersionsSection(Section):
    def __init__(self, versions: Versions, config, is_open: bool):
        super().__init__(t("up.versions"))
        self._versions, self._config = versions, config
        self.rows.setSpacing(8)
        self.lines = [UpdateLine(part) for part in versions.parts]
        self.rows.addWidget(self.lines[0])
        if versions.engine:
            self._add_engine()
        self.rows.addWidget(SwitchRow(t("up.auto"), bool(config.get("autoCheckUpdates", True)), self._set_auto))
        self.others = label("", "small", wrap=True)
        self.others.hide()
        self.rows.addWidget(self.others)
        self._signals = ToolVersionsSignals()  # No parent: the settings can close before the answer comes.
        self._signals.found.connect(self._show_others)
        self.toggled.connect(self._ask)
        self.head.setChecked(is_open)

    def _add_engine(self) -> None:
        self.rows.addSpacing(8)
        self.rows.addWidget(self.lines[1])
        self.back = button("", "flat", self._versions.go_back)
        self.rows.addWidget(self.back)
        self.rows.addWidget(label(t("up.about.engine"), "small", wrap=True))
        names = [(name, t(f"up.channel.{name}")) for name in ("stable", "nightly")]
        menu = ValueMenu(t("up.channel"), names, self._versions.manager.channel)
        menu.picked.connect(self._pick)
        self.rows.addWidget(OptionRow(t("up.channel"), menu))
        self._versions.engine.changed.connect(self._show_back)
        self._show_back()

    def _set_auto(self, on: bool) -> None:
        self._config.update(autoCheckUpdates=on)

    def _pick(self, channel: str) -> None:
        self._config.update(engineChannel=channel)
        self._versions.set_channel()

    def _show_back(self) -> None:
        before = self._versions.version_before()
        self.back.setText(t("up.back", v=before))
        self.back.setVisible(bool(before))

    def _ask(self, is_open: bool) -> None:
        if is_open:
            QThreadPool.globalInstance().start(ToolVersionsWorker(self._signals))

    def _show_others(self, found: tuple) -> None:
        self.others.setText(t("up.other", list=", ".join(f"{name} {version}".strip() for name, version in found)))
        self.others.setVisible(bool(found))
