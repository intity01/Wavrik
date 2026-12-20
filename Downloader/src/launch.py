"""Open the app: a picture at once, the slow parts in the background, then the window."""

from __future__ import annotations

import os
import sys

from src.core.config import Config
from src.core.logger import Logger
from src.core.windows_shell import motion_allowed, name_process


def create_app():
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication

    name_process()
    app = QApplication(sys.argv)
    app.setApplicationName(Config.APP_NAME)
    app.setApplicationVersion(Config.VERSION)
    app.setOrganizationName("MediaDownloaderPRO")
    if sys.platform == "darwin":
        app.setAttribute(Qt.ApplicationAttribute.AA_DontShowIconsInMenus, True)
    return app


def load(config, stage) -> None:
    """Import everything the window needs. Runs in the background, so it must not make any Qt object."""
    stage("start.engine")
    from src.core import engine_loader

    engine_loader.begin([], config.appDataDir)  # Before anything imports yt-dlp.
    stage("start.parts")
    import src.core.engine_updater
    import src.core.tray
    import src.core.updater
    import src.domain.media_downloader
    import src.services.history_manager
    import src.ui.window_setup
    import src.ui.wavi.window  # noqa: F401

    stage("start.window")


def build(config, logger, app):
    """Make the window and everything behind it."""
    from src.core import engine_loader
    from src.core.engine_updater import EngineUpdater
    from src.core.tray import TrayIcon
    from src.core.updater import UpdateManager
    from src.domain.media_downloader import MediaDownloader
    from src.services.history_manager import HistoryManager
    from src.ui.wavi.window import WaviWindow
    from src.ui.window_setup import WindowDependencies

    tray = TrayIcon()
    tray.start()
    window = WaviWindow(WindowDependencies(
        config=config, logger=logger,
        downloader=MediaDownloader(logger, config),
        updater=UpdateManager(Config.VERSION, Config.GITHUB_REPO, logger),
        tray=tray, history=HistoryManager(config, logger),
        engine=EngineUpdater(config, engine_loader.current_version()),
    ))
    tray.setCallbacks(window.show, app.quit)
    app.aboutToQuit.connect(lambda: cleanup_before_quit(window, tray))
    return window


def cleanup_before_quit(window, tray) -> None:
    """Perform unified cleanup before application quits."""
    from PyQt6.QtCore import QThreadPool

    window.cleanup()
    QThreadPool.globalInstance().waitForDone(3000)  # A job that answers after Qt is gone raises an error.
    tray.stop()


def check_engine(args: list[str], config) -> int | None:
    """An exit code when this process was only asked to try a yt-dlp package."""
    if not args:
        return None
    from src.core import engine_loader

    return engine_loader.begin(args, config.appDataDir) if args[0] == engine_loader.CHECK_FLAG else None


def run(args: list[str]) -> int:
    config = Config()
    if (code := check_engine(args, config)) is not None:
        return code
    from src.core.crash_handler import install_crash_handler

    app = create_app()
    logger = Logger(logDir=config.appDataDir / "logs")
    install_crash_handler(logger)
    from src.ui.splash.start import Start
    from src.ui.splash.window import Splash
    from src.ui.wavi.words import set_language

    set_language(config.get("language", "en"))
    start = Start(
        Splash(config, still=not motion_allowed()),
        lambda stage: load(config, stage), lambda: build(config, logger, app), logger,
    )
    start.finished.connect(app.exit)
    start.begin()
    code = app.exec()
    if start.busy():  # Closed while still loading: Python cannot be taken down safely under a running thread.
        os._exit(code)
    return code
