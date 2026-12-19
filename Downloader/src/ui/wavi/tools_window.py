"""The full set of sound tools, in a window of its own."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from src.ui.pages.audio_tools_page import AudioToolsInterface
from src.ui.theme.styles import applyTheme

from .items import FileItem
from .words import language, t


class ToolsWindow(QWidget):
    def __init__(self, config, history, parent: QWidget):
        super().__init__(parent, Qt.WindowType.Window)
        self.setObjectName("AppShell")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self._config = config
        self.page = AudioToolsInterface(config, history)
        column = QVBoxLayout(self)
        column.setContentsMargins(24, 24, 24, 24)
        column.addWidget(self.page)
        self.resize(1040, 760)
        self.refresh()

    def refresh(self) -> None:
        self.setWindowTitle(t("tools.all"))
        applyTheme(self, self._config)
        self.page.setLanguage(language())

    def open(self, item: FileItem) -> None:
        self.page.loadFile(item.path, dict((item.entry or {}).get("analysis") or {}) or None)
        self.show()
        self.raise_()
        self.activateWindow()

    def cleanup(self) -> None:
        self.page.cleanup()
