"""A broken provider must lead the user to an update, and the update must be easy to see and follow."""

from __future__ import annotations

import threading

import pytest

from src.core.update_models import ReleaseAsset, UpdateInfo, UpdatePhase
from src.core.updater_download import UpdateError
from src.domain.utils import friendly_error
from src.ui.update_controller import UpdateController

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


@pytest.fixture
def make(config):
    made = []

    def build(updater) -> UpdateController:
        made.append(UpdateController(updater, config))
        return made[-1]

    yield build
    for updates in made:
        updates.manager.resume.set()
        updates.cleanup()


def _wait_for(qtbot, updates, phase: UpdatePhase) -> None:
    qtbot.waitUntil(lambda: updates.state.phase == phase, timeout=3000)


def test_startup_check_finds_the_update(qtbot, make, config):
    config.update(autoCheckUpdates=True)
    updates = make(updater := _Updater())
    updates.start()
    _wait_for(qtbot, updates, UpdatePhase.AVAILABLE)
    assert updater.checks == 1
    assert updates.state.info.version == "9.9.9"


def test_automatic_check_is_on_by_default_even_where_the_old_switch_was_saved_off(tmp_path):
    from src.core.config import Config

    (tmp_path / "settings.json").write_text('{"schemaVersion": 2, "checkUpdatesOnStartup": false}', encoding="utf-8")
    assert Config(tmp_path).get("autoCheckUpdates") is True


def test_startup_check_stays_off_when_the_user_disabled_it(qtbot, make):
    updates = make(updater := _Updater())
    updates.start()
    qtbot.wait(100)
    assert updater.checks == 0
    assert updates.state.phase == UpdatePhase.IDLE


def test_a_silent_check_that_fails_says_nothing_but_a_manual_one_does(qtbot, make):
    updates = make(updater := _Updater(fails=True))
    updates.check(silent=True)
    qtbot.waitUntil(lambda: updater.checks == 1 and updates._check_signals is None, timeout=3000)
    assert updates.state.phase == UpdatePhase.IDLE
    updates.check()
    _wait_for(qtbot, updates, UpdatePhase.FAILED)
    assert updates.state.error == "offline"


def test_download_reports_its_progress_and_the_finished_file(qtbot, make):
    updates = make(updater := _Updater())
    updates.check()
    _wait_for(qtbot, updates, UpdatePhase.AVAILABLE)
    updates.download()
    qtbot.waitUntil(lambda: updates.state.written > 0, timeout=3000)
    assert (updates.state.percent, updates.state.written, updates.state.total) == (42, 54_100_000, 128_400_000)
    updater.resume.set()
    _wait_for(qtbot, updates, UpdatePhase.READY)
    assert updates.state.path.name == _FILE


def test_cancel_returns_to_available_and_ignores_the_old_download(qtbot, make):
    updates = make(updater := _Updater())
    updates.check()
    _wait_for(qtbot, updates, UpdatePhase.AVAILABLE)
    updates.download()
    qtbot.waitUntil(lambda: updates.state.written > 0, timeout=3000)
    updates.cancel()
    updater.resume.set()
    updates._pool.waitForDone(3000)
    qtbot.wait(50)
    assert updates.state.phase == UpdatePhase.AVAILABLE


def test_a_failed_download_can_be_tried_again(qtbot, make):
    updates = make(updater := _Updater())
    updates.check()
    _wait_for(qtbot, updates, UpdatePhase.AVAILABLE)
    updater.fails = True
    updater.resume.set()
    updates.download()
    _wait_for(qtbot, updates, UpdatePhase.FAILED)
    assert updates.state.error == "disk full"
    updater.fails = False
    updates.download()
    _wait_for(qtbot, updates, UpdatePhase.READY)


def test_a_release_that_cannot_be_verified_is_never_downloaded(qtbot, make, monkeypatch):
    updates = make(_Updater(_UNVERIFIED))
    updates.check()
    _wait_for(qtbot, updates, UpdatePhase.AVAILABLE)
    opened = []
    monkeypatch.setattr("src.ui.update_controller.QDesktopServices.openUrl", opened.append)
    updates.open_release()
    assert [url.toString() for url in opened] == [_RELEASE]
    updates.download()
    assert updates.state.phase == UpdatePhase.AVAILABLE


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
