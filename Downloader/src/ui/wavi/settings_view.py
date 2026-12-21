"""Panel view of the settings. Every change is kept at once."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QGridLayout, QVBoxLayout, QWidget

from src.services.platform_actions import open_path
from src.ui.theme.paint import colors
from src.ui.theme.tokens import CONTRAST

from .controls import OptionRow, Section, SwitchRow, ValueMenu
from .sign_in_view import SignInSection
from .versions_view import VersionsSection
from .widgets import LineLabel, button, label
from .words import language, t

KEYS = (
    ("Ctrl+V", "keys.paste"), ("Enter", "keys.load"), ("Ctrl+F", "keys.find"), ("Space", "keys.play"),
    ("Ctrl+click, Ctrl+Space", "keys.choose"), ("Delete", "keys.remove"), ("Ctrl+Z, Ctrl+Y", "keys.undo"),
    ("Esc", "keys.close"),
)


class SettingsView(QWidget):
    """`changed` carries the name of the setting that was changed."""

    changed = pyqtSignal(str)

    def __init__(self, config, versions, sign_in, opened: dict[str, bool]):
        super().__init__()
        self._config = config
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(8)
        column.addWidget(self._folder())
        column.addWidget(self._menu("set.theme", "theme", [("light", t("set.light")), ("dark", t("set.dark"))]))
        if colors() is CONTRAST:
            column.addWidget(label(t("set.contrast"), "small", wrap=True))
        column.addWidget(self._menu("set.language", "language", [("th", "ไทย"), ("en", "English")], language()))
        if sign_in.store:
            self.sign_in = SignInSection(sign_in, opened["sign_in"])
            self.sign_in.toggled.connect(lambda on: opened.update(sign_in=on))
            column.addWidget(self.sign_in)
        self.advanced = Section(t("set.advanced"))
        self._fill_advanced()
        self.advanced.head.setChecked(opened["advanced"])
        self.advanced.toggled.connect(lambda on: opened.update(advanced=on))
        column.addWidget(self.advanced)
        self.versions = VersionsSection(versions, config, opened["versions"])
        self.versions.toggled.connect(lambda on: opened.update(versions=on))
        column.addWidget(self.versions)

    def _folder(self) -> OptionRow:
        change = button(t("set.change"), "secondary", self._choose_folder)
        change.setAccessibleName(f"{t('set.change')} {t('set.folder')}")
        row = OptionRow(t("set.folder"), change)
        self.folder = LineLabel("small")
        self.folder.setText(str(self._config.get("downloadPath")))
        names = QVBoxLayout()
        names.setSpacing(0)
        row.layout().removeWidget(row.name)
        names.addWidget(row.name)
        names.addWidget(self.folder)
        row.layout().insertLayout(0, names, 1)
        return row

    def _choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self.window(), t("set.folder"), str(self._config.get("downloadPath")))
        if folder:
            self._config.update(downloadPath=folder)
            self.folder.setText(folder)
            self.changed.emit("downloadPath")

    def _menu(self, name: str, key: str, values: list, current=None) -> OptionRow:
        control = ValueMenu(t(name), values, current if current is not None else self._config.get(key))
        control.picked.connect(lambda value: self._save(key, value))
        return OptionRow(t(name), control)

    def _switch(self, name: str, key: str, default: bool) -> SwitchRow:
        return SwitchRow(t(name), bool(self._config.get(key, default)), lambda on: self._save(key, on))

    def _save(self, key: str, value: object) -> None:
        self._config.update(**{key: value})
        self.changed.emit(key)

    def _fill_advanced(self) -> None:
        rows = self.advanced.rows
        limit = self._config.get("maxConcurrentDownloads", 2)
        rows.addWidget(self._menu("set.parallel", "maxConcurrentDownloads", [(n, str(n)) for n in range(1, 6)], limit))
        rows.addWidget(self._switch("set.fast", "turboDownloadEnabled", True))
        rows.addWidget(self._switch("set.paste", "pasteStarts", False))
        rows.addWidget(self._switch("set.clipboard", "clipboardMonitoring", True))
        rows.addWidget(self._switch("set.tray", "minimizeToTray", False))
        rows.addWidget(button(t("set.logs"), "flat", lambda: open_path(self._config.appDataDir / "logs")))
        rows.addWidget(label(t("set.keys"), "strong"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(1, 1)
        for number, (keys, name) in enumerate(KEYS):
            grid.addWidget(label(keys, "small"), number, 0)
            grid.addWidget(label(t(name), "small", wrap=True), number, 1)
        rows.addLayout(grid)
