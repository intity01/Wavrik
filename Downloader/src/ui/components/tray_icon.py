"""System tray integration and platform notifications."""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon

from src.ui.wavi.words import t

_ICON = Path(__file__).parents[2] / "core" / "app.ico"


def escape_applescript(text: str) -> str:
    """Escape text for safe inclusion in AppleScript string literals."""
    return str(text).replace("\\", "\\\\").replace('"', '\\"').replace("\r", " ").replace("\n", " ")


def run_applescript(script: str, timeout: float = 3.0) -> None:
    """Run an AppleScript command safely with a timeout."""
    try:
        subprocess.run(
            ["osascript", "-e", script],
            check=True,
            capture_output=True,
            timeout=timeout,
        )
    except (subprocess.TimeoutExpired, subprocess.SubprocessError, OSError):
        pass


class SystemTrayIcon:
    """System tray icon and notification manager."""

    def __init__(self, appName: str = "Wavi"):
        self.appName = appName
        self._tray: QSystemTrayIcon | None = None
        self._onShow: Callable | None = None
        self._onQuit: Callable | None = None

    def setCallbacks(self, onShow: Callable | None = None, onQuit: Callable | None = None) -> None:
        self._onShow = onShow
        self._onQuit = onQuit

    def start(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self._tray = QSystemTrayIcon(QIcon(str(_ICON)))
        self._tray.setToolTip(self.appName)
        menu = QMenu()
        actions = {"tray.show": menu.addAction(t("tray.show")), "tray.quit": menu.addAction(t("tray.quit"))}
        actions["tray.show"].triggered.connect(self._show)
        actions["tray.quit"].triggered.connect(self._quit)
        # The tray starts before the window, and the language can change later.
        menu.aboutToShow.connect(lambda: [action.setText(t(key)) for key, action in actions.items()])
        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._activated)
        self._tray.show()

    def stop(self) -> None:
        if self._tray:
            self._tray.hide()
            self._tray = None

    def notify(self, title: str, message: str) -> None:
        if not self._tray:
            return
        if sys.platform == "darwin":
            try:
                safe_title = escape_applescript(title)
                safe_msg = escape_applescript(message)
                run_applescript(
                    f'display notification "{safe_msg}" with title "{safe_title}"',
                    timeout=3.0,
                )
                return
            except (subprocess.TimeoutExpired, subprocess.SubprocessError, OSError):
                pass
        self._tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 4000)

    def isAvailable(self) -> bool:
        return self._tray is not None

    def _activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show()

    def _show(self) -> None:
        if self._onShow:
            self._onShow()

    def _quit(self) -> None:
        self.stop()
        if self._onQuit:
            self._onQuit()


TrayIcon = SystemTrayIcon

__all__ = ["SystemTrayIcon", "TrayIcon", "run_applescript", "escape_applescript"]
