"""What the main window does when a link, a folder, a file or a download is not as expected."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import QApplication, QCheckBox, QPushButton

from src.ui.wavi.words import t
from tests.conftest import FakeDownloader
from tests.test_wavi_window import _LINK, _load, make  # noqa: F401

_FILE_LINK = "https://example.com/video.mp4"


class _Broken(FakeDownloader):
    def newSession(self):
        return _Broken()

    def download(self, url, output_dir, preset, progress_callback=None, engine="auto"):
        raise RuntimeError("Test error")


class _OnlyFiles(FakeDownloader):
    def inspect(self, url: str) -> dict:
        raise AssertionError("a direct file must not be sent to yt-dlp")


def test_the_window_is_called_wavi(make):  # noqa: F811
    assert make().windowTitle() == "Wavi"


def test_an_unfinished_link_is_explained(make):  # noqa: F811
    window = make()
    window.links.take("https://")
    assert window.flow.link is None
    assert window.flow.message[:2] == (t("link.partial.paste"), "bad")


def test_a_link_that_is_already_in_the_list_points_to_its_row(qtbot, make):  # noqa: F811
    window = make()
    item = _load(qtbot, window)
    window.links.take(_LINK)
    assert window.flow.link.duplicate is item
    assert window.flow.message[0] == t("link.duplicate")


def test_a_row_keeps_the_file_type_it_started_with(qtbot, make):  # noqa: F811
    window = make()
    window.links._pick_format("video_mp4_720")
    item = _load(qtbot, window)
    window.links._pick_format("audio_wav_lossless")
    assert item.preset == "video_mp4_720"
    assert Path(item.path).suffix == ".mp4"
    assert window.config.get("fileType") == "audio_wav_lossless"


def test_a_direct_file_link_is_ready_without_yt_dlp(qtbot, make):  # noqa: F811
    window = make(_OnlyFiles())
    window.links.take(_FILE_LINK)
    qtbot.waitUntil(lambda: window.flow.link.state == "ok", timeout=5000)
    assert "video.mp4" in window.flow.link.meta.title


def test_a_folder_that_cannot_be_used_is_explained(qtbot, make, monkeypatch):  # noqa: F811
    window = make()

    def refuse(_kind):
        raise PermissionError("Access denied")

    monkeypatch.setattr(window.config, "getDownloadPath", refuse)
    item = _load(qtbot, window)
    assert item.state == "fail"
    assert "folder" in item.detail().lower()


def test_a_crash_inside_a_download_ends_as_a_failed_row(qtbot, make):  # noqa: F811
    window = make(_Broken())
    item = _load(qtbot, window)
    assert item.state == "fail"
    assert "download failed" in item.error.lower()
    assert item.detail()


def test_a_failed_row_from_last_time_can_be_tried_again(qtbot, make, history):  # noqa: F811
    history.addEntry("https://example.com/retry", "Retry", "video", "MP4", "", False, status="failed")
    window = make()
    item = window.model.items[0]
    assert item.state == "fail"
    window.downloads.start(item)
    qtbot.waitUntil(lambda: item.state == "ok", timeout=5000)
    assert Path(item.path).is_file()


def test_a_file_that_was_moved_is_reported(qtbot, make):  # noqa: F811
    window = make()
    item = _load(qtbot, window)
    Path(item.path).unlink()
    window.actions.launch(item)
    assert window.toast.text.text() == t("toast.gone")


def test_colours_and_language_change_from_the_settings(qtbot, make):  # noqa: F811
    window = make()
    window.control.toggle_settings()
    settings = window.panel.findChild(QPushButton).window().control
    for theme, language, words in (("dark", "th", "วางลิงก์"), ("light", "en", "Paste link")):
        window.config.update(theme=theme, language=language)
        settings.setting_changed.emit("theme")
        qtbot.waitUntil(lambda want=words: window.bar.go.text() == want, timeout=2000)
        assert QApplication.instance().property("appTheme") == theme


def test_the_settings_open_the_log_folder_and_switch_fast_downloads(qtbot, make, monkeypatch):  # noqa: F811
    window, opened = make(), []
    monkeypatch.setattr("src.ui.wavi.settings_view.open_path", opened.append)
    window.control.open_settings("advanced")
    next(b for b in window.panel.findChildren(QPushButton) if b.text() == t("set.logs")).click()
    assert opened == [window.config.appDataDir / "logs"]
    switch = next(b for b in window.panel.findChildren(QCheckBox) if t("set.fast") in (b.text(), b.accessibleName()))
    assert switch.isChecked()
    switch.click()
    assert window.config.get("turboDownloadEnabled") is False


def test_closing_twice_stops_the_tray_once(make, monkeypatch):  # noqa: F811
    window, stops = make(), []
    monkeypatch.setattr(window._tray, "stop", lambda: stops.append(True))
    window.cleanup()
    window.cleanup()
    assert stops == [True]
