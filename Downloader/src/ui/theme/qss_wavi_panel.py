"""Side panel QSS."""

from __future__ import annotations


def build(t: dict[str, str]) -> str:
    return f"""
    QFrame#SidePanel, QFrame#SidePanel QScrollArea, QFrame#SidePanel QWidget#PanelBody {{ background: {t['soft']}; border: none; }}
    QFrame#SidePanel {{ border-top-left-radius: 8px; }}
    QFrame#SidePanel QPushButton[wavi="icon"]:hover, QFrame#SidePanel QPushButton[wavi="flat"]:hover, QFrame#SidePanel QPushButton[wavi="link"]:hover {{ background: {t['border']}; }}
    QFrame#SidePanel QPushButton[wavi="flat"] {{ padding: 0 6px; }}
    QFrame#SidePanel QPushButton#SectionHead[wavi="flat"] {{ padding: 0; }}
    QSplitter#WorkArea::handle {{ background: {t['bg']}; width: 8px; }}
    QSplitter#WorkArea::handle:hover, QSplitter#WorkArea::handle:focus {{ background: {t['accent']}; }}
    QWidget#Wavi QFrame#SidePanel QLineEdit {{ min-height: 38px; padding: 0 12px; background: {t['surface']}; border: 1px solid {t['border_strong']}; border-radius: 8px; }}
    QWidget#Wavi QFrame#SidePanel QLineEdit:focus {{ border: 2px solid {t['accent']}; padding: 0 11px; min-height: 36px; }}
    QSlider::groove:horizontal {{ height: 4px; border-radius: 2px; background: {t['border_strong']}; }}
    QSlider::sub-page:horizontal {{ background: {t['accent']}; border-radius: 2px; }}
    QSlider::handle:horizontal {{ width: 16px; height: 16px; margin: -6px 0; border-radius: 8px; background: {t['accent']}; }}
    QSlider::handle:horizontal:focus {{ border: 2px solid {t['text']}; width: 12px; height: 12px; }}
    """
