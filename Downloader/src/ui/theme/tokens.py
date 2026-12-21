"""Semantic theme tokens (Wavi: warm paper light theme, warm near-black dark theme, one berry accent)."""

from __future__ import annotations

ACCENT = "#B3245A"

LIGHT = {
    "bg": "#FFFBFA",
    "panel": "#FFFBFA",
    "surface": "#FFFFFF",
    "surface_hover": "#F6EEEC",
    "soft": "#FBE4EB",
    "border": "#E2D6D5",
    "border_strong": "#8C7480",
    "text": "#231A1E",
    "text_muted": "#6B5560",
    "text_subtle": "#6B5560",
    "accent": ACCENT,
    "accent_hover": "#94194A",
    "accent_text": "#FFFFFF",
    "accent_surface": "#FBE4EB",
    "accent_border": ACCENT,
    "mascot": "#E0527F",
    "success": "#17703A",
    "warning": "#8A4B00",
    "danger": "#B42318",
}

DARK = {
    "bg": "#171315",
    "panel": "#171315",
    "surface": "#0F0C0D",
    "surface_hover": "#241D20",
    "soft": "#33242B",
    "border": "#4A3B42",
    "border_strong": "#8B7480",
    "text": "#F7EFF2",
    "text_muted": "#C3AFB8",
    "text_subtle": "#C3AFB8",
    "accent": "#F59BBB",
    "accent_hover": "#FFB9D0",
    "accent_text": "#171315",
    "accent_surface": "#33242B",
    "accent_border": "#F59BBB",
    "mascot": "#F59BBB",
    "success": "#7FD6A0",
    "warning": "#F3BF6B",
    "danger": "#FF9C8F",
}

CONTRAST = dict(DARK)

# The time badge sits on pictures, so it looks the same in both themes.
BADGE_BACKGROUND = "#171315"
BADGE_TEXT = "#FFFFFF"

# The app icon, the same in both themes: assets/icon/wavrik.svg.
BRAND = {"tile": "#D9497F", "ink": "#0E1116", "eye": "#FFFFFF"}

THEMES = ("light", "dark")


def palette(theme: str = "light") -> dict[str, str]:
    """`contrast` is filled from Windows when a contrast theme is on."""
    return {"dark": DARK, "contrast": CONTRAST}.get(theme, LIGHT)
