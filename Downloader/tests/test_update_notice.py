"""A broken provider must lead the user to an update, and the update must be easy to see and follow."""

from __future__ import annotations

import threading
from types import SimpleNamespace

import pytest

from src.core.update_models import ReleaseAsset, UpdateInfo, UpdatePhase, UpdateState
from src.core.updater_download import UpdateError
from src.domain.utils import friendly_error
from src.ui.components import update_text
from src.ui.main_window import MediaDownloaderUI
from src.ui.window_setup import WindowDependencies

_FILE = "MediaDownloaderPRO-v9.9.9-Setup.exe"
_RELEASE = "https://github.com/intity01/Wavrik/releases"
_VERIFIED = UpdateInfo("9.9.9", "", _RELEASE, True, ReleaseAsset(_FILE, _RELEASE, 128_400_000, "a" * 64))
_UNVERIFIED = UpdateInfo("9.9.9", "", _RELEASE, False)


class _Updater:
    """Stops half way through the download until the test lets it go on."""

    isConfigured = True

    def __init__(self, found: UpdateInfo | None = _VERIFIED, fails: bool = False):
        self.found = found
        self.fails = fails
        self.checks = 0
        self.resume = threading.Event()

    def getCurrentVersion(self) -> str:
        return "1.0.0"

    def checkForUpdates(self) -> UpdateInfo | None:
        self.checks += 1
        if self.fails:
            raise UpdateError("offline")
        return self.found

    def downloadVerified(self, info, folder, progress):
        progress(54_100_000, info.asset.size)
        self.resume.wait(3)
        progress(info.asset.size, info.asset.size)
        if self.fails:
            raise UpdateError("disk full")
        return folder / info.asset.name


def _window(qtbot, deps, updater) -> MediaDownloaderUI:
    config, logger, downloader, history = deps
    window = MediaDownloaderUI(WindowDependencies(
        config=config, logger=logger, downloader=downloader,
        updater=updater, tray=None, history=history,
    ))
    qtbot.addWidget(window)
    return window


def _wait_for(qtbot, window, phase: UpdatePhase) -> None:
    qtbot.waitUntil(lambda: window.pageSettings.updates.state.phase == phase, timeout=3000)


@pytest.fixture
def deps(config, logger, fake_downloader, history):
    return config, logger, fake_downloader, history


@pytest.fixture
def confirmed(monkeypatch):
    monkeypatch.setattr(update_text, "MessageBox", lambda *_args: SimpleNamespace(exec=lambda: True))


def test_startup_check_shows_the_update_in_the_indicator(qtbot, deps):
    deps[0].update(autoCheckUpdates=True)
    updater = _Updater()
    window = _window(qtbot, deps, updater)
    _wait_for(qtbot, window, UpdatePhase.AVAILABLE)
    assert updater.checks == 1
    assert not window.updateIndicator.isHidden()
    assert "9.9.9" in window.updateIndicator.titleLabel.text()


def test_automatic_check_is_on_by_default_even_where_the_old_switch_was_saved_off(tmp_path):
    from src.core.config import Config

    (tmp_path / "settings.json").write_text('{"schemaVersion": 2, "checkUpdatesOnStartup": false}', encoding="utf-8")
    assert Config(tmp_path).get("autoCheckUpdates") is True


def test_startup_check_stays_off_when_the_user_disabled_it(qtbot, deps):
    updater = _Updater()
    window = _window(qtbot, deps, updater)
    qtbot.wait(100)
    assert updater.checks == 0
    assert window.updateIndicator.isHidden()


def test_a_silent_check_that_fails_says_nothing_but_a_manual_one_does(qtbot, deps):
    window = _window(qtbot, deps, updater := _Updater(fails=True))
    updates = window.pageSettings.updates
    updates.check(silent=True)
    qtbot.waitUntil(lambda: updater.checks == 1 and updates._check_signals is None, timeout=3000)
    assert updates.state.phase == UpdatePhase.IDLE
    updates.check()
    _wait_for(qtbot, window, UpdatePhase.FAILED)
    assert window.pageSettings.updateCard.statusLabel.text() == "offline"
    assert window.updateIndicator.isHidden()


def test_download_names_the_file_and_shows_percent_and_size(qtbot, deps, confirmed):
    window = _window(qtbot, deps, updater := _Updater())
    indicator, updates = window.updateIndicator, window.pageSettings.updates
    updates.check()
    _wait_for(qtbot, window, UpdatePhase.AVAILABLE)
    indicator.actionButton.click()
    qtbot.waitUntil(lambda: updates.state.written > 0, timeout=3000)
    assert _FILE in indicator.titleLabel.text()
    assert indicator.amountLabel.text() == "42%  54.1 / 128.4 MB"
    assert indicator.progressBar.value() == 42
    assert window.pageSettings.updateCard.amountLabel.text() == indicator.amountLabel.text()
    updater.resume.set()
    _wait_for(qtbot, window, UpdatePhase.READY)
    assert _FILE in indicator.titleLabel.text()
    assert updates.state.path.name == _FILE


def test_cancel_returns_to_available_and_ignores_the_old_download(qtbot, deps, confirmed):
    window = _window(qtbot, deps, updater := _Updater())
    updates = window.pageSettings.updates
    updates.check()
    _wait_for(qtbot, window, UpdatePhase.AVAILABLE)
    updates.download()
    qtbot.waitUntil(lambda: updates.state.written > 0, timeout=3000)
    window.updateIndicator.actionButton.click()
    updater.resume.set()
    updates._pool.waitForDone(3000)
    qtbot.wait(50)
    assert updates.state.phase == UpdatePhase.AVAILABLE


def test_failed_download_offers_a_retry(qtbot, deps, confirmed):
    window = _window(qtbot, deps, updater := _Updater())
    updates = window.pageSettings.updates
    updates.check()
    _wait_for(qtbot, window, UpdatePhase.AVAILABLE)
    updater.fails = True
    updater.resume.set()
    updates.download()
    _wait_for(qtbot, window, UpdatePhase.FAILED)
    assert window.updateIndicator.actionButton.text() == "Try again"
    updater.fails = False
    window.updateIndicator.actionButton.click()
    _wait_for(qtbot, window, UpdatePhase.READY)


def test_a_release_that_cannot_be_verified_opens_the_release_page(qtbot, deps, monkeypatch):
    window = _window(qtbot, deps, _Updater(_UNVERIFIED))
    updates = window.pageSettings.updates
    updates.check()
    _wait_for(qtbot, window, UpdatePhase.AVAILABLE)
    opened = []
    monkeypatch.setattr("src.ui.update_controller.QDesktopServices.openUrl", opened.append)
    window.updateIndicator.actionButton.click()
    assert [url.toString() for url in opened] == [_RELEASE]
    updates.download()
    assert updates.state.phase == UpdatePhase.AVAILABLE


def test_a_dismissed_version_stays_hidden_until_something_changes(qtbot, deps):
    window = _window(qtbot, deps, _Updater())
    updates = window.pageSettings.updates
    updates.check()
    _wait_for(qtbot, window, UpdatePhase.AVAILABLE)
    window.updateIndicator.dismissButton.click()
    updates.check()
    _wait_for(qtbot, window, UpdatePhase.AVAILABLE)
    assert window.updateIndicator.isHidden()


def test_unknown_size_shows_only_what_arrived():
    state = UpdateState(UpdatePhase.DOWNLOADING, _VERIFIED, written=3_000_000)
    assert update_text.amount(state) == "3.0 MB"
    assert state.percent == 0


def test_banner_can_return_after_being_dismissed(qtbot, deps):
    workspace = _window(qtbot, deps, _Updater()).pageWorkspace
    shows = {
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


def test_a_bot_check_is_not_reported_as_a_private_item():
    text = friendly_error(
        "ERROR: [youtube] abc: Sign in to confirm you\u2019re not a bot. Use --cookies-from-browser or --cookies"
    ).lower()
    assert "limiting this network" in text
    assert "login" not in text
    assert "login" in friendly_error("ERROR: [youtube] abc: Private video. Sign in if you've been granted access").lower()


def test_ordinary_failures_do_not_blame_the_version():
    for message in ("ERROR: [youtube] abc: Video unavailable", "Requested format is not available", "HTTP Error 403: Forbidden"):
        assert "update" not in friendly_error(message).lower()
