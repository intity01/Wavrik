"""Main window QSS: sizes 13 / 15 / 18 / 24 px, radius 8, a 4 / 8 px grid, one filled button."""

from __future__ import annotations

from .paint import FONT_FAMILIES
from .qss_wavi_panel import build as build_panel


def build(t: dict[str, str]) -> str:
    return _text(t) + _buttons(t) + _link(t) + _layers(t) + build_panel(t)


def _text(t: dict[str, str]) -> str:
    fonts = ", ".join(f'"{name}"' for name in FONT_FAMILIES)
    return f"""
    QWidget#Wavi {{ background: {t['bg']}; }}
    QWidget#Wavi, QWidget#Wavi QWidget, QWidget#Splash QWidget, QDialog#WaviDialog, QDialog#WaviDialog QWidget {{ font-family: {fonts}; }}
    QWidget#Wavi QLabel, QWidget#Splash QLabel, QDialog#WaviDialog QLabel, QWidget#Wavi QLineEdit {{ font-size: 15px; color: {t['text']}; background: transparent; }}
    QWidget#Wavi QLabel[role="small"] {{ font-size: 13px; color: {t['text_muted']}; }}
    QWidget#Wavi QLabel[role="bad"] {{ color: {t['danger']}; }}
    QWidget#Wavi QLabel[role="warn"] {{ color: {t['warning']}; }}
    QWidget#Wavi QLabel[role="strong"] {{ font-weight: 600; }}
    QWidget#Wavi QLabel[role="head"], QDialog#WaviDialog QLabel[role="head"] {{ font-size: 18px; font-weight: 600; }}
    QWidget#Wavi QLabel[role="big"] {{ font-size: 24px; font-weight: 600; }}
    QDialog#WaviDialog {{ background: {t['bg']}; }}
    QDialog#WaviDialog QLabel[role="small"] {{ font-size: 15px; color: {t['text_muted']}; }}
    """


def _buttons(t: dict[str, str]) -> str:
    b = 'QPushButton[wavi="{}"]'
    plain = ", ".join(b.format(k) for k in ("primary", "secondary", "danger", "link", "icon", "flat"))
    return f"""
    {plain} {{ min-height: 36px; padding: 0 14px; border: 2px solid transparent; border-radius: 8px; background: transparent; color: {t['text']}; font-size: 15px; font-weight: 400; }}
    {b.format('primary')} {{ background: {t['accent']}; color: {t['accent_text']}; font-weight: 600; }}
    {b.format('primary')}:hover, {b.format('primary')}:pressed {{ background: {t['accent_hover']}; }}
    {b.format('primary')}:disabled {{ background: {t['border']}; color: {t['text_muted']}; }}
    {b.format('secondary')} {{ background: {t['bg']}; border: 1px solid {t['border_strong']}; padding: 1px 15px; }}
    {b.format('secondary')}:hover, {b.format('flat')}:hover, {b.format('icon')}:hover, {b.format('link')}:hover {{ background: {t['surface_hover']}; }}
    {b.format('secondary')}:pressed, {b.format('flat')}:pressed, {b.format('icon')}:pressed, {b.format('link')}:pressed {{ background: {t['border']}; }}
    {b.format('danger')} {{ background: {t['danger']}; color: {t['bg']}; font-weight: 600; }}
    {b.format('link')} {{ color: {t['accent']}; font-weight: 600; padding: 0 6px; }}
    {b.format('link')}:disabled {{ color: {t['text_muted']}; font-weight: 400; }}
    {b.format('icon')} {{ min-width: 36px; max-width: 36px; padding: 0; }}
    {b.format('flat')} {{ text-align: left; }}
    {b.format('secondary')}:focus {{ border: 2px solid {t['accent']}; padding: 0 14px; }}
    {b.format('link')}:focus, {b.format('icon')}:focus, {b.format('flat')}:focus {{ border-color: {t['accent']}; }}
    """


def _link(t: dict[str, str]) -> str:
    return f"""
    QFrame#LinkField {{ background: {t['surface']}; border: 1px solid {t['border_strong']}; border-radius: 8px; }}
    QFrame#LinkField[focused="true"] {{ border: 2px solid {t['accent']}; }}
    QWidget#Wavi QFrame#LinkField QLineEdit {{ background: transparent; border: none; padding: 0; min-height: 40px; }}
    QPushButton#GoButton {{ min-height: 44px; max-height: 44px; min-width: 126px; max-width: 126px; padding: 0; }}
    QPushButton#GoButton[wavi="secondary"] {{ min-height: 46px; max-height: 46px; min-width: 128px; max-width: 128px; }}
    QPushButton#ChipUrl {{ background: {t['soft']}; font-weight: 600; padding: 0 12px; text-align: left; }}
    QPushButton#ChipUrl:hover {{ background: {t['border']}; }}
    QLabel#ChipState[state="ok"] {{ color: {t['success']}; }}
    QLabel#ChipState[state="no"] {{ color: {t['danger']}; }}
    QFrame#PreviewCard {{ background: transparent; border: 1px solid {t['border']}; border-radius: 8px; }}
    QListView#FileList {{ background: {t['bg']}; border: none; outline: 0; }}
    """


def _layers(t: dict[str, str]) -> str:
    return f"""
    QMenu {{ background: {t['bg']}; color: {t['text']}; border: 1px solid {t['border_strong']}; border-radius: 8px; padding: 4px; font-size: 15px; }}
    QMenu::item {{ padding: 6px 22px 6px 10px; min-height: 24px; border: 2px solid transparent; border-radius: 4px; }}
    QMenu::item:selected {{ background: {t['soft']}; border-color: {t['accent']}; }}
    QMenu::item:disabled {{ color: {t['text_muted']}; font-size: 13px; }}
    QMenu::separator {{ height: 1px; background: {t['border']}; margin: 4px 0; }}
    QFrame#Toast {{ background: {t['text']}; border-radius: 8px; }}
    QWidget#Wavi QFrame#Toast QLabel {{ color: {t['bg']}; }}
    QFrame#Toast QPushButton {{ min-height: 36px; color: {t['bg']}; background: transparent; border: 2px solid transparent; border-radius: 8px; font-size: 15px; font-weight: 600; text-decoration: underline; padding: 0 12px; }}
    QFrame#Toast QPushButton:hover, QFrame#Toast QPushButton:focus {{ border-color: {t['bg']}; }}
    QLabel#DropOverlay {{ background: {t['soft']}; border: 2px dashed {t['accent']}; }}
    QWidget#Wavi QLabel#DropOverlay {{ background: {t['soft']}; font-size: 24px; font-weight: 600; }}
    """
