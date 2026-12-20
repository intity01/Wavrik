"""The app and yt-dlp are shown, downloaded and finished apart from each other."""

from __future__ import annotations

from dataclasses import replace
from threading import Event
from types import SimpleNamespace

import pytest
from PyQt6 import sip
from PyQt6.QtCore import QThreadPool
from PyQt6.QtWidgets import QCheckBox

from src.core.engine_updater import NEEDS_APP, EngineUpdater, UpdateError
from src.core.update_models import ReleaseAsset, UpdateInfo, UpdatePhase, UpdateState
from src.core.updater import UpdateManager
from src.domain.models import DownloadResult, JobState
from src.launch import cleanup_before_quit
from src.services.history_manager import HistoryManager
from src.ui.wavi import versions as versions_module
from src.ui.wavi.window import WaviWindow
from src.ui.window_setup import WindowDependencies
from src.ui.workers import tool_versions_worker
from tests.test_wavi_window import FakeDownloader, _load

_APP = UpdateInfo("9.0.0", "", "", True, ReleaseAsset("Setup.exe", "https://github.com/a", 132_000_000, "a" * 64))
_ENGINE = UpdateInfo("2027.01.02", "", "", True, ReleaseAsset("yt-dlp", "https://github.com/b", 3_000_000, "signed"))


class _Changed(FakeDownloader):
    def newSession(self):
        return _Changed()

    def download(self, url, output_dir, preset, progress_callback=None, engine="auto"):
        return DownloadResult(False, JobState.FAILED, error="This website changed and this version could not read it.")


class _Engine(EngineUpdater):
    """Never goes online. `found` is what a check gives, `error` stops a download."""

    found: UpdateInfo | None = _ENGINE
    error = ""

    def checkForUpdates(self):
        return self.found

    def downloadVerified(self, info, outputDir, progress=None):
        progress(1_500_000, 3_000_000)
        if self.error:
            raise UpdateError(self.error)
        self.store.activate(info.version)
        return self.store.folder / "yt-dlp.zip"


@pytest.fixture
def make(qtbot, config, logger):
    made = []

    def build(downloader=None):
        config.update(language="en", autoCheckUpdates=False)
        tray = SimpleNamespace(isAvailable=lambda: False, notify=lambda *_: None, stop=lambda: None)
        window = WaviWindow(WindowDependencies(
            config, logger, downloader or FakeDownloader(), UpdateManager("1.0.0", "o/r", logger), tray,
            HistoryManager(config, logger), _Engine(config, "2026.12.12"),
        ))
        qtbot.addWidget(window)
        window.show()
        made.append(window)
        return window

    yield build
    for window in made:
        window.cleanup()


def _phase(qtbot, window, phase: UpdatePhase) -> None:
    qtbot.waitUntil(lambda: window.versions.engine.state.phase == phase, timeout=5000)


def test_each_part_has_its_own_line_and_progress(make):
    window = make()
    app, engine = window.versions.parts
    assert window.news.isHidden()
    app.updates._set(UpdateState(UpdatePhase.DOWNLOADING, _APP, 66_000_000, 132_000_000))
    engine.updates._set(UpdateState(UpdatePhase.AVAILABLE, _ENGINE))
    first, second = window.news.lines
    assert not first.art.isHidden() and second.art.isHidden()
    assert first.text.text() == "App v9.0.0, 50% (66.0 of 132.0 MB)"
    assert second.text.text() == "Library: yt-dlp 2027.01.02 is available"
    assert first.text.toolTip() == "Setup.exe"
    second.close_button.click()
    assert second.isHidden() and not first.isHidden()


def test_a_site_that_changed_offers_the_yt_dlp_update(qtbot, make, monkeypatch):
    window = make(_Changed())
    item = _load(qtbot, window)
    _phase(qtbot, window, UpdatePhase.AVAILABLE)
    assert item.fix == "update"
    assert window.versions.app.state.phase == UpdatePhase.IDLE
    window.actions.act("retry", item, window.pos())
    _phase(qtbot, window, UpdatePhase.READY)
    assert window.news.lines[1].action.text() == "Restart"
    started = []
    monkeypatch.setattr(versions_module.app_process, "start_again", lambda: started.append(1))
    monkeypatch.setattr(versions_module.QApplication, "quit", lambda: None)
    item.state = "load"
    window.versions.restart()
    assert not started and "Wait" in window.toast.text.text()
    item.state = "fail"
    window.versions.restart()
    assert started


def test_without_a_newer_yt_dlp_the_row_offers_another_try(qtbot, make):
    window = make(_Changed())
    window.versions.manager.found = None
    item = _load(qtbot, window)
    _phase(qtbot, window, UpdatePhase.LATEST)
    assert item.state == "fail" and item.fix == ""


def test_the_settings_can_close_while_the_tools_are_asked(qtbot, make, monkeypatch):
    asked, go_on = Event(), Event()

    def slow():
        asked.set()
        go_on.wait(5)
        return (("ffmpeg", "8.0"),)

    monkeypatch.setattr(tool_versions_worker, "tool_versions", slow)
    window = make()
    window.control.open_settings("versions")
    section = window.control.widget.versions
    assert asked.wait(5)
    window.control.close()
    sip.delete(section)
    go_on.set()
    assert QThreadPool.globalInstance().waitForDone(5000)
    qtbot.wait(20)


def test_a_version_you_went_back_from_waits_in_the_settings(qtbot, make):
    window = make(_Changed())
    window.versions.manager.found = replace(_ENGINE, declined=True)
    item = _load(qtbot, window)
    _phase(qtbot, window, UpdatePhase.AVAILABLE)
    assert item.fix == "" and window.news.isHidden()
    window.control.open_settings("versions")
    line = window.control.widget.versions.lines[1]
    assert "2027.01.02 is available" in line.text.text()
    line.action.click()
    _phase(qtbot, window, UpdatePhase.READY)
    assert not window.news.isHidden()


def test_a_failed_update_says_why_and_leaves_the_app_line_alone(qtbot, make):
    window = make()
    window.versions.manager.error = NEEDS_APP
    engine = window.versions.engine
    engine.updates._set(UpdateState(UpdatePhase.AVAILABLE, _ENGINE))
    engine.updates.download()
    _phase(qtbot, window, UpdatePhase.FAILED)
    assert "needs a newer app" in window.news.lines[1].text.text()
    assert window.news.lines[0].isHidden()


def test_settings_show_versions_and_the_way_back(qtbot, make):
    window = make()
    window.versions.manager.store.activate("2026.12.20")
    window.control.open_settings("versions")
    section = window.control.widget.versions
    assert [line.name.text().split()[0] for line in section.lines] == ["App", "Library:"]
    assert section.back.text() == "Go back to yt-dlp from the app"
    window.versions.engine.updates._set(UpdateState(UpdatePhase.READY, _ENGINE))
    section.back.click()
    assert window.news.isHidden()
    assert window.versions.manager.store.state() == {"active": "", "previous": "", "refused": "2026.12.20"}
    assert section.back.isHidden()
    section._pick("nightly")
    assert window.versions.manager.channel == "nightly"
    _phase(qtbot, window, UpdatePhase.AVAILABLE)


def test_the_daily_check_can_be_turned_off(qtbot, make, monkeypatch):
    window = make()
    asked = []
    updates = (window.versions.app.updates, window.versions.engine.updates)
    for one in updates:
        monkeypatch.setattr(one, "check", lambda silent=False: asked.append(silent))
        monkeypatch.setattr(type(one.manager), "isConfigured", True, raising=False)
    window.control.open_settings("versions")
    switch = next(box for box in window.findChildren(QCheckBox) if "every day" in box.accessibleName())
    switch.setChecked(True)
    updates[0]._automatic_check()
    updates[1]._automatic_check()
    assert asked == [True, True]
    switch.setChecked(False)
    updates[0]._automatic_check()
    updates[1]._automatic_check()
    assert asked == [True, True] and window.config.get("autoCheckUpdates") is False


def test_quitting_waits_for_a_job_that_is_still_asking(qtbot, make, monkeypatch):
    answered = Event()

    def slow():
        Event().wait(0.3)
        answered.set()
        return ()

    monkeypatch.setattr(tool_versions_worker, "tool_versions", slow)
    window = make()
    window.control.open_settings("versions")
    cleanup_before_quit(window, SimpleNamespace(stop=lambda: None))
    assert answered.is_set() and QThreadPool.globalInstance().activeThreadCount() == 0
