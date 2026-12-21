"""The main window: a link field on top, files below, one panel on the right."""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QStackedLayout, QVBoxLayout, QWidget

from src.ui.theme.styles import applyTheme

from . import formats, intake, keys, memory
from .downloads import Downloads
from .empty_view import EmptyView
from .file_actions import FileActions
from .file_list import FileList
from .fixes import Fixes
from .inspector import Inspector
from .key_reader import KeyReader
from .link_bar import LinkBar
from .link_flow import LinkFlow
from .link_view import LinkView
from .list_control import ListControl
from .list_model import FileModel
from .message_line import MessageLine
from .panel_control import PanelControl
from .preview_card import PreviewCard
from .runner import Runner
from .sign_in_actions import SignInActions
from .sound_tools import SoundTools
from .system_colors import SystemColors
from .thumbs import Thumbs
from .toast import DropOverlay, Toast
from .update_strip import UpdateStrip
from .versions import Versions
from .work_area import SidePanel, WorkArea
from .words import set_language, t

_ICON = Path(__file__).parents[2] / "core" / "app.ico"


class WaviWindow(QWidget):
    def __init__(self, deps):
        super().__init__()
        self.setObjectName("Wavi")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle("Wavi")
        self.setWindowIcon(QIcon(str(_ICON)))
        self.config, self._tray, self._told, self._clean = deps.config, deps.tray, False, False
        set_language(self.config.get("language", "en"))
        applyTheme(self, self.config)
        self._build_services(deps)
        self._build_layout()
        self._build_control(deps)
        self.flow.auto_start = bool(self.config.get("pasteStarts", False))
        self.flow.idle()
        keys.install(self)
        self.intake, self.system = intake.Intake(self), SystemColors(self)
        memory.restore(self)
        self.inspector.warm_up()
        self.versions.start()

    def _build_services(self, deps) -> None:
        self.thumbs = Thumbs(self.config.appDataDir / "thumbs", self)
        self.inspector = Inspector(deps.downloader, self.thumbs, self)
        self.downloads = Downloads((self.config, deps.downloader, deps.history), self.inspector, self)
        self.tools = SoundTools(deps.history, self)
        self.reader = KeyReader(deps.history, self)
        self.versions = Versions(deps, self)
        self.model = FileModel(self)
        self.flow = LinkFlow(self.inspector, self.model.find_link, self)

    def _build_layout(self) -> None:
        self.news, self.bar, self.message, self.card = UpdateStrip(), LinkBar(), MessageLine(), PreviewCard()
        self.bar.set_format(formats.saved_key(self.config))
        self.files, self.empty, self.panel = FileList(self.model), EmptyView(), SidePanel()
        self.pages = QStackedLayout(left := QWidget())
        left.setContentsMargins(8, 0, 0, 0)
        self.pages.addWidget(self.files)
        self.pages.addWidget(self.empty)
        self.area = WorkArea(left, self.panel)
        self.panel.hide()
        column = QVBoxLayout(self, spacing=0)
        column.setContentsMargins(0, 0, 0, 0)
        for widget in (self.news, self.bar, self.message, self.card):
            column.addWidget(widget)
        column.addWidget(self.area, 1)
        self.toast, self.overlay = Toast(self), DropOverlay(self)

    def _build_control(self, deps) -> None:
        parts = (self.model, Runner(self.downloads, self.tools), self.toast)
        self.actions = FileActions(parts, deps.history, self)
        self.sign_in = SignInActions(self.config, self.toast, self)
        services = (self.config, deps.history, self.versions, self.sign_in)
        self.control = PanelControl(self.panel, self.actions, self.reader, services, self)
        self.sign_in.changed.connect(lambda: self.control.refresh() if self.control.view == "settings" else None)
        self.control.setting_changed.connect(self._setting_changed)
        self.links = LinkView(self)
        self.list = ListControl(self, deps.history)
        self.fixes = Fixes(self)
        self.news.follow(self.versions.parts)
        self.flow.sign_in_asked.connect(lambda: self.control.open_settings("sign_in"))

    def _setting_changed(self, key: str) -> None:
        if key == "maxConcurrentDownloads":
            self.downloads.set_limit()
        elif key == "pasteStarts":
            self.flow.auto_start = bool(self.config.get(key))
        elif key in {"theme", "language"}:
            QTimer.singleShot(0, self.refresh)  # After the menu that changed it has closed.

    def refresh(self) -> None:
        """Show everything again in the current colours and language."""
        set_language(self.config.get("language", "en"))
        applyTheme(self, self.config)
        for part in (self.news, self.bar, self.panel, self.files):
            part.retranslate()
        self.list.show_page()
        self.control.refresh()
        self.flow.idle() if not (self.flow.text or self.flow.link) else self.links.redraw()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.toast.isVisible():
            self.toast.place()

    def closeEvent(self, event) -> None:
        memory.save(self)
        stays = sys.platform == "darwin" or self.config.get("minimizeToTray", False)
        if stays and self._tray.isAvailable():
            event.ignore()
            self.hide()
            if not self._told:
                self._tray.notify(t("tray.title"), t("tray.text"))
            self._told = True
            return
        self.cleanup()
        event.accept()
        QApplication.quit()

    def cleanup(self) -> None:
        if self._clean:
            return
        self._clean = True
        memory.save(self)
        for part in (self.control, self.downloads, self.tools, self.reader, self.inspector, self.thumbs, self.versions):
            part.cleanup()
        self._tray.stop()
