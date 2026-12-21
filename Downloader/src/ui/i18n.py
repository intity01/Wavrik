"""Bilingual (TH/EN) single-locale UI string catalog."""

from __future__ import annotations

from .i18n_en import STRINGS_EN
from .i18n_th import STRINGS_TH
from .i18n_wavi import WORDS as MAIN_WORDS
from .i18n_wavi_panel import WORDS as PANEL_WORDS
from .i18n_wavi_sign import WORDS as SIGN_WORDS
from .i18n_wavi_start import WORDS as START_WORDS
from .i18n_wavi_tools import WORDS as TOOL_WORDS
from .i18n_wavi_updates import WORDS as UPDATE_WORDS

_WAVI = {**MAIN_WORDS, **PANEL_WORDS, **SIGN_WORDS, **START_WORDS, **TOOL_WORDS, **UPDATE_WORDS}
_STRINGS: dict[str, dict[str, str]] = {
    "en": {**STRINGS_EN, **{f"wavi.{key}": words[0] for key, words in _WAVI.items()}},
    "th": {**STRINGS_TH, **{f"wavi.{key}": words[1] for key, words in _WAVI.items()}},
}


def tr(key: str, lang: str = "en") -> str:
    table = _STRINGS.get(lang if lang in _STRINGS else "en", _STRINGS["en"])
    return table.get(key, _STRINGS["en"].get(key, key))
