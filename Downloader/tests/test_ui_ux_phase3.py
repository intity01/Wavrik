"""Shared look of the controls, the palettes and the sound tools page, per docs/DESIGN.md."""

from __future__ import annotations

import pytest

from src.ui.components.controls import PrimaryPushButton, PushButton, ToolButton
from src.ui.i18n import STRINGS_EN, STRINGS_TH
from src.ui.pages.audio_tools_page import AudioToolsInterface
from src.ui.theme import qss_base, qss_controls
from src.ui.theme.tokens import ACCENT, DARK, LIGHT, palette


@pytest.fixture
def page(qtbot, config, history):
    tools = AudioToolsInterface(config, history)
    qtbot.addWidget(tools)
    tools.show()
    return tools


def test_the_sound_tools_have_one_primary_button(page):
    primary = [b for b in page.findChildren(PrimaryPushButton) if b.isVisibleTo(page)]
    assert primary == [page.exportBtn]
    assert isinstance(page.batchBtn, PushButton)
    assert isinstance(page.previewShiftedBtn, PushButton)
    assert isinstance(page.openFolderBtn, ToolButton)


def test_shared_control_and_font_sizes():
    controls, base = qss_controls.build(LIGHT, LIGHT["accent"]), qss_base.build(LIGHT, LIGHT["accent"])
    assert "min-height: 38px" in controls and "min-height: 32px" in controls
    assert "font-size: 20pt" in base and "font-weight: 700" in base and "font-size: 11pt" in base


def test_light_is_the_default_palette(config):
    assert ACCENT == "#B3245A"
    assert DARK["bg"] == "#171315"
    assert (palette("light"), palette("dark")) == (LIGHT, DARK)
    assert LIGHT["danger"] == "#B42318" and DARK["danger"] == "#FF9C8F"
    assert config.get("theme") == "light"


def test_the_sound_tools_can_be_reached_with_tab(page):
    seen, widget = set(), page.chooseFileBtn
    while widget not in seen:
        seen.add(widget)
        widget = widget.nextInFocusChain()
    assert {page.chooseFileBtn, page.stemModeCombo} <= seen


def test_thai_translation_catalog_completeness():
    missing = set(STRINGS_EN.keys()) - set(STRINGS_TH.keys())
    assert not missing, f"Missing Thai translation keys: {missing}"
    for k, v in STRINGS_TH.items():
        assert v.strip(), f"Empty Thai translation for key {k}"


def test_the_sound_tools_change_language_at_once(page):
    page.setLanguage("th")
    assert page.titleLabel.text() == "สตูดิโอวิเคราะห์และปรับแต่งเสียง"
    assert page.exportBtn.text() == "ส่งออกไฟล์ผลลัพธ์"
    assert page.chooseFileBtn.text() == "เลือกไฟล์เสียง"
    assert page.outputPreviewLabel.text() == "ไฟล์ต้นฉบับจะไม่ถูกเขียนทับเด็ดขาด"
    assert page.statusLabel.text() == "เลือกไฟล์เสียงเพื่อเริ่มต้นใช้งาน"
    assert page.badgeLabel.text() == "ผลประมาณการ"
    page.setLanguage("en")
    assert page.titleLabel.text() == "Audio Tools"
    assert page.outputPreviewLabel.text() == "Original file is never overwritten."
