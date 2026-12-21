"""A Windows contrast theme: its colours win, every pair can be read, and a change is followed at once."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import QEvent
from PyQt6.QtWidgets import QApplication, QLabel

from src.core import windows_shell
from src.ui.theme import contrast
from src.ui.theme.tokens import CONTRAST
from src.ui.wavi import system_colors
from src.ui.wavi.words import t
from tests.test_wavi_window import make  # noqa: F401

_NAMES = ("window", "text", "highlight", "highlight_text", "gray")
_WINDOWS = {  # The four themes that come with Windows 11.
    "aquatic": ("#202020", "#FFFFFF", "#8EE3F0", "#263B50", "#A6A6A6"),
    "desert": ("#FFFAEF", "#3D3D3D", "#903909", "#FFF5E3", "#676767"),
    "dusk": ("#2D3236", "#FFFFFF", "#A1BFDE", "#212D3B", "#A6A6A6"),
    "night": ("#000000", "#FFFFFF", "#D6B4FD", "#2B2B2B", "#A6A6A6"),
}


@pytest.fixture
def switch(monkeypatch):
    now: dict[str, str] = {}

    def to(name: str) -> None:
        now.clear()
        now.update(zip(_NAMES, _WINDOWS[name], strict=True) if name else ())

    for module in (contrast, system_colors):
        monkeypatch.setattr(module, "contrast_colors", lambda: dict(now))
    yield to
    to("")


@pytest.mark.parametrize("name", _WINDOWS)
def test_every_pair_can_be_read(switch, name):
    switch(name)
    assert contrast.active_theme({"theme": "dark"}) == "contrast"
    for word in ("text", "text_muted", "text_subtle", "accent", "success", "warning", "danger", "border_strong"):
        assert contrast.ratio(CONTRAST[word], CONTRAST["bg"]) >= 4.5
    assert contrast.ratio(CONTRAST["accent_text"], CONTRAST["accent"]) >= 4.5
    assert contrast.ratio(CONTRAST["border"], CONTRAST["bg"]) >= 3


def test_a_mark_that_is_hard_to_read_gives_way_to_the_text_colour():
    tokens = contrast._tokens(dict(zip(_NAMES, ("#000000", "#FFFFFF", "#000080", "#FFFFFF", "#00FF00"), strict=True)))
    assert (tokens["accent"], tokens["accent_text"]) == ("#FFFFFF", "#000000")


def test_without_a_contrast_theme_the_choice_in_the_app_counts(switch):
    switch("")
    assert contrast.active_theme({"theme": "dark"}) == "dark"
    assert contrast.active_theme({"theme": "pink"}) == "light"


def test_windows_colours_are_read_in_the_right_order():
    assert windows_shell._rgb(0x00332211) == "#112233"


def test_the_window_follows_windows_and_says_so(qtbot, make, switch):  # noqa: F811
    window = make()
    window.control.toggle_settings()

    def ground() -> str:
        return window.grab().toImage().pixelColor(4, window.height() - 4).name().upper()

    def notes() -> list[QLabel]:
        return [one for one in window.panel.findChildren(QLabel) if one.text() == t("set.contrast")]

    before = ground()
    assert not notes()
    switch("night")
    QApplication.sendEvent(window, QEvent(QEvent.Type.ApplicationPaletteChange))
    qtbot.waitUntil(lambda: ground() == "#000000", timeout=3000)
    assert len(notes()) == 1
    switch("")
    QApplication.sendEvent(window, QEvent(QEvent.Type.ApplicationPaletteChange))
    qtbot.waitUntil(lambda: ground() == before, timeout=3000)
