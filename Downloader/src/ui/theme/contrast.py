"""The colours of a Windows contrast theme. They win over the theme chosen in the app."""

from __future__ import annotations

from src.core.windows_shell import contrast_colors

from .tokens import CONTRAST, THEMES

_READABLE = 4.5


def active_theme(config) -> str:
    """contrast, light or dark. Reads Windows again, so call it when a window is dressed, not while painting."""
    if system := contrast_colors():
        CONTRAST.update(_tokens(system))
        return "contrast"
    theme = config.get("theme", "light") if config is not None else "light"
    return theme if theme in THEMES else "light"


def _tokens(system: dict[str, str]) -> dict[str, str]:
    back, text, quiet = system["window"], system["text"], system["gray"]
    marked, on_marked = system["highlight"], system["highlight_text"]
    if ratio(marked, back) < _READABLE or ratio(marked, on_marked) < _READABLE:
        marked, on_marked = text, back  # A theme made by hand may mark things in a colour that is hard to read.
    grounds = ("bg", "panel", "surface", "surface_hover", "soft", "accent_surface")
    words = ("text", "text_muted", "text_subtle", "border_strong", "success", "warning", "danger")
    return {
        **dict.fromkeys(grounds, back), **dict.fromkeys(words, text), "border": quiet,
        **dict.fromkeys(("accent", "accent_hover", "accent_border", "mascot"), marked), "accent_text": on_marked,
    }


def ratio(one: str, other: str) -> float:
    """WCAG contrast between two #RRGGBB colours."""
    low, high = sorted((_light(one), _light(other)))
    return (high + 0.05) / (low + 0.05)


def _light(color: str) -> float:
    parts = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def build_qss(t: dict[str, str]) -> str:
    """Where the app marks something with a soft ground, a contrast theme needs a line or the marked colours."""
    line, marked = f"1px solid {t['text']}", f"background: {t['accent']}; color: {t['accent_text']};"
    kinds = [f'QPushButton[wavi="{kind}"]' for kind in ("secondary", "link", "icon", "flat")]
    hover = ", ".join(f"{kind}:hover, QFrame#SidePanel {kind}:hover" for kind in kinds)
    return f"""
    QFrame#SidePanel {{ border: none; border-left: {line}; border-radius: 0; }}
    QFrame#Toast {{ border: {line}; }}
    {hover} {{ background: {t['bg']}; border: 2px dashed {t['text']}; }}
    QPushButton[wavi="secondary"]:hover {{ padding: 0 14px; }}
    QPushButton[wavi="primary"]:disabled {{ background: {t['bg']}; color: {t['border']}; border: 1px solid {t['border']}; }}
    QPushButton#ChipUrl, QFrame#PreviewCard {{ border: {line}; }}
    QMenu::item:selected, QMenu::item:selected:disabled {{ {marked} }}
    QMenu::item:disabled, QPushButton:disabled {{ color: {t['border']}; }}
    QPushButton#ToolButton:checked {{ {marked} }}
    """
