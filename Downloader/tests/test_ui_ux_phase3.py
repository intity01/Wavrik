"""Shared look of the controls, the palettes and the sound tools page, per docs/DESIGN.md."""

from __future__ import annotations


from src.ui.i18n import STRINGS_EN, STRINGS_TH
from src.ui.theme import qss_base, qss_controls
from src.ui.theme.tokens import ACCENT, DARK, LIGHT, palette






def test_shared_control_and_font_sizes():
    controls, base = qss_controls.build(LIGHT, LIGHT["accent"]), qss_base.build(LIGHT, LIGHT["accent"])
    assert "min-height: 38px" in controls and "min-height: 32px" not in controls
    assert "font-size: 20pt" in base and "font-weight: 700" in base and "font-size: 11pt" in base


def test_light_is_the_default_palette(config):
    assert ACCENT == "#B3245A"
    assert DARK["bg"] == "#171315"
    assert (palette("light"), palette("dark")) == (LIGHT, DARK)
    assert LIGHT["danger"] == "#B42318" and DARK["danger"] == "#FF9C8F"
    assert config.get("theme") == "light"




def test_thai_translation_catalog_completeness():
    missing = set(STRINGS_EN.keys()) - set(STRINGS_TH.keys())
    assert not missing, f"Missing Thai translation keys: {missing}"
    for k, v in STRINGS_TH.items():
        assert v.strip(), f"Empty Thai translation for key {k}"


