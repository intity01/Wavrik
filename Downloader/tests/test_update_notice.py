"""A broken provider must lead the user to an update, and the update notice must really appear."""

from __future__ import annotations

import pytest

from src.core.update_models import UpdateInfo
from src.domain.utils import friendly_error
from src.ui.main_window import MediaDownloaderUI
from src.ui.window_setup import WindowDependencies


class _Updater:
    isConfigured = True

    def __init__(self):
        self.checks = 0

    def getCurrentVersion(self) -> str:
        return "1.0.0"

    def checkForUpdates(self) -> UpdateInfo:
        self.checks += 1
        return UpdateInfo("9.9.9", "", "https://github.com/intity01/Wavrik/releases", False)


def _window(qtbot, deps, updater) -> MediaDownloaderUI:
    config, logger, downloader, history = deps
    window = MediaDownloaderUI(WindowDependencies(
        config=config, logger=logger, downloader=downloader,
        updater=updater, tray=None, history=history,
    ))
    qtbot.addWidget(window)
    return window


@pytest.fixture
def deps(config, logger, fake_downloader, history):
    return config, logger, fake_downloader, history


def test_startup_check_shows_the_update_banner(qtbot, deps):
    deps[0].update(checkUpdatesOnStartup=True)
    updater = _Updater()
    window = _window(qtbot, deps, updater)
    qtbot.waitUntil(lambda: hasattr(window.pageWorkspace, "_updateBanner"), timeout=3000)
    assert updater.checks == 1


def test_startup_check_stays_off_when_the_user_disabled_it(qtbot, deps):
    updater = _Updater()
    _window(qtbot, deps, updater)
    qtbot.wait(100)
    assert updater.checks == 0


def test_banner_can_return_after_being_dismissed(qtbot, deps):
    workspace = _window(qtbot, deps, _Updater()).pageWorkspace
    info = _Updater().checkForUpdates()
    shows = {
        "_updateBanner": lambda: workspace.showUpdateBanner(info, lambda: None),
        "_clipboardBanner": lambda: workspace.showClipboardBanner("https://example.com/a"),
        "_playlistBanner": lambda: workspace._onPlaylistDetected("https://example.com/p", "P", 1, []),
    }
    for name, show in shows.items():
        show()
        banner = getattr(workspace, name)
        with qtbot.waitSignal(banner.destroyed, timeout=1000):
            banner.dismissed.emit()
        show()
        assert getattr(workspace, name) is not None


@pytest.mark.parametrize("message", [
    "ERROR: [youtube] abc: This video is unavailable. Error code: 152 - 18",
    "ERROR: [youtube] abc: The page needs to be reloaded.. Error code: 152 - 18",
    "ERROR: [youtube] abc: No video formats found!; please report this issue on https://github.com/yt-dlp",
    "ERROR: [youtube] abc: Unable to extract player response",
])
def test_provider_breakage_points_to_the_update_check(message):
    assert "check for updates" in friendly_error(message).lower()


def test_ordinary_failures_do_not_blame_the_version():
    for message in ("ERROR: [youtube] abc: Video unavailable", "Requested format is not available", "HTTP Error 403: Forbidden"):
        assert "update" not in friendly_error(message).lower()
