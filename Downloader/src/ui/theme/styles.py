"""Apply the global solid-surface theme."""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PyQt6.QtWidgets import QApplication

from . import key_colors, qss_base, qss_controls, qss_layout, qss_wavi
from .tokens import THEMES, palette

_FONT_LOADED = False


def applyTheme(window, config=None) -> None:
    theme = _theme_name(config)
    tokens = palette(theme)
    accent = tokens["accent"]
    app = QApplication.instance()
    _load_font()
    if app:
        app.setProperty("appTheme", theme)
        app.setProperty("accentColor", accent)
        app.setPalette(_with_accent(app.palette(), tokens))

    styles = (
        qss_base.build(tokens, accent)
        + qss_controls.build(tokens, accent)
        + qss_layout.build(tokens, accent)
        + key_colors.build_qss(theme)
        + qss_wavi.build(tokens)
    )

    window.setStyleSheet(styles)
    window.style().unpolish(window)
    window.style().polish(window)


def _with_accent(colors: QPalette, tokens: dict[str, str]) -> QPalette:
    """Check boxes and radio buttons use our colour, not the one chosen in Windows."""
    colors.setColor(QPalette.ColorRole.Accent, QColor(tokens["accent"]))
    colors.setColor(QPalette.ColorRole.Highlight, QColor(tokens["accent"]))
    colors.setColor(QPalette.ColorRole.HighlightedText, QColor(tokens["accent_text"]))
    return colors


def _theme_name(config) -> str:
    theme = config.get("theme", "light") if config is not None else "light"
    return theme if theme in THEMES else "light"


def getFont(size: int = 10, isBold: bool = False) -> QFont:
    _load_font()
    if "Inter" in QFontDatabase.families():
        family = "Inter"
    elif sys.platform == "win32":
        family = "Segoe UI"
    else:
        family = "Sans Serif"
    font = QFont(family, size)
    font.setBold(isBold)
    return font


def _load_font() -> None:
    global _FONT_LOADED
    if _FONT_LOADED:
        return
    font_path = Path(__file__).parent / "fonts" / "Inter.ttf"
    if font_path.exists():
        QFontDatabase.addApplicationFont(str(font_path))
    _FONT_LOADED = True
