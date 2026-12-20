"""The app icon file, and the picture shown while the app opens."""

from __future__ import annotations

import re
import sys
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtWidgets import QPushButton, QWidget

from src.core import windows_shell
from src.ui.splash import mark, start
from src.ui.splash.shape import INK
from src.ui.splash.window import Splash
from src.ui.theme.tokens import BRAND

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build_icon  # noqa: E402


@pytest.fixture
def app(qapp):
    return qapp


def _until(app, done, seconds=8.0) -> bool:
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        app.processEvents()
        if done():
            return True
        time.sleep(0.005)
    return False


def _picture(t: float, sway: float = 0.0) -> QImage:
    image = QImage(160, 160, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    mark.paint(painter, QRectF(0, 0, 160, 160), t, sway)
    painter.end()
    return image


def test_icon_holds_every_size_with_transparent_corners(app):
    found = build_icon.frames(build_icon.TARGET.read_bytes())
    assert {16, 24, 32, 48, 64, 128, 256} <= {size for size, _, _ in found}
    for size, bits, image in found:
        assert (image.width(), image.height(), bits) == (size, size, 32)
        assert all(image.pixelColor(x, y).alpha() < 16 for x in (0, size - 1) for y in (0, size - 1))
        assert image.pixelColor(size // 2, size - 1 - size // 8).name().upper() == BRAND["ink"]


def test_icon_stays_sharp_when_the_taskbar_halves_it(app):
    big = next(image for size, _, image in build_icon.frames(build_icon.TARGET.read_bytes()) if size == 32)
    half = big.scaled(16, 16, transformMode=Qt.TransformationMode.SmoothTransformation)
    for pupil in (4, 10):  # White, dark, dark, white: the eyes do not turn into one grey bar.
        shades = [half.pixelColor(x, 12).lightness() for x in range(pupil - 1, pupil + 3)]
        assert min(shades[0], shades[3]) > 200 and max(shades[1], shades[2]) < 60


def test_icon_file_is_made_from_the_drawings_in_the_repo(app):
    from PyQt6.QtSvg import QSvgRenderer

    for size, _, image in build_icon.frames(build_icon.TARGET.read_bytes()):
        fresh = build_icon.render(QSvgRenderer(str(build_icon.source(size))), size)
        for x in range(0, size, max(1, size // 16)):
            for y in range(0, size, max(1, size // 16)):
                assert abs(fresh.pixelColor(x, y).red() - image.pixelColor(x, y).red()) <= 8


def test_splash_ends_on_the_drawing_of_the_icon():
    svg = (ROOT / "assets" / "icon" / "wavrik.svg").read_text(encoding="utf-8")
    assert INK in svg
    assert set(re.findall(r"#[0-9A-F]{6}", svg)) == set(BRAND.values())


def test_motion_starts_moving_and_ends_at_rest(app):
    rest = _picture(float("inf"))
    assert _picture(mark.INTRO) == rest
    assert _picture(0.3) != rest
    assert _picture(2.0, 1.0) != rest


def _start(app, load, build=None, still=True):
    config = MagicMock()
    config.get = lambda key, default=None: default
    made = Splash(config, still=still)
    log = MagicMock()
    flow = start.Start(made, load, build or MagicMock(side_effect=AssertionError("must not build")), log)
    return flow, made, log


def test_window_opens_as_soon_as_loading_is_done(app):
    ready, window = threading.Event(), QWidget()
    build = MagicMock(return_value=window)
    flow, splash, _ = _start(app, lambda stage: ready.wait(5), build)
    flow.begin()
    assert not _until(app, lambda: build.called, 0.4)
    ready.set()
    assert _until(app, lambda: window.windowOpacity() == 1 and not splash.isVisible())
    assert window.isVisible() and build.call_count == 1
    window.close()


def test_failure_is_shown_and_logged(app):
    codes = []
    flow, splash, log = _start(app, MagicMock(side_effect=RuntimeError("no")))
    flow.finished.connect(codes.append)
    flow.begin()
    assert _until(app, lambda: len(splash.findChildren(QPushButton)) == 2)
    assert log.critical.called
    splash.close()
    assert codes == [1]


def test_window_that_cannot_be_built_is_shown_as_a_failure(app):
    flow, splash, log = _start(app, lambda stage: None, MagicMock(side_effect=RuntimeError("no")))
    flow.begin()
    assert _until(app, lambda: len(splash.findChildren(QPushButton)) == 2)
    assert log.critical.called
    splash.close()


def test_stall_asks_and_still_opens_when_loading_ends(app):
    ready, window = threading.Event(), QWidget()
    flow, splash, _ = _start(app, lambda stage: ready.wait(8), MagicMock(return_value=window))
    flow.limit = 0.1
    flow.begin()
    assert _until(app, lambda: len(splash.findChildren(QPushButton)) == 2)
    assert min(button.sizeHint().height() for button in splash.findChildren(QPushButton)) >= 38
    ready.set()
    assert _until(app, lambda: window.windowOpacity() == 1 and not splash.isVisible())
    window.close()


def test_closing_the_picture_while_loading_ends_the_app(app):
    ready, codes = threading.Event(), []
    flow, splash, _ = _start(app, lambda stage: ready.wait(8))
    flow.finished.connect(codes.append)
    flow.begin()
    splash.close()
    assert codes == [0] and flow.busy()
    ready.set()
    assert _until(app, lambda: not flow.busy())


def test_a_fault_in_the_drawing_falls_back_to_the_icon(app, monkeypatch):
    flow, splash, _ = _start(app, lambda stage: None)
    monkeypatch.setattr(mark, "paint", lambda *_: 1 / 0)  # A mock would keep the painter alive and crash Qt.
    middle = splash.grab().toImage()
    ratio = middle.devicePixelRatio()
    assert middle.pixelColor(int(160 * ratio), int(225 * ratio)).name().upper() == BRAND["ink"]


def test_source_run_gets_its_own_taskbar_name_but_the_exe_does_not(monkeypatch):
    shell = MagicMock()
    monkeypatch.setattr("ctypes.windll.shell32", shell, raising=False)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    windows_shell.name_process()
    assert not shell.SetCurrentProcessExplicitAppUserModelID.called
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    windows_shell.name_process()
    shell.SetCurrentProcessExplicitAppUserModelID.assert_called_once_with(windows_shell.APP_ID)


def test_tray_shows_the_app_icon(app, monkeypatch):
    from src.ui.components import tray_icon

    assert tray_icon._ICON.is_file()
    made = MagicMock()
    made.isSystemTrayAvailable.return_value = True
    monkeypatch.setattr(tray_icon, "QSystemTrayIcon", made)
    tray_icon.SystemTrayIcon().start()
    assert not made.call_args.args[0].isNull()
