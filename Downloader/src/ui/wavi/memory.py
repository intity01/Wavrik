"""Window size, place and panel width, kept between runs."""

from __future__ import annotations

from PyQt6.QtCore import QByteArray

from .side_panel import WIDTH

_MIN, _SIZE = (760, 600), (1120, 760)


def restore(window) -> None:
    window.setMinimumSize(*_MIN)
    window.resize(*_SIZE)
    saved = window.config.get("windowPlace", "")
    if isinstance(saved, str) and saved:
        window.restoreGeometry(QByteArray.fromBase64(saved.encode("ascii", "ignore")))  # Qt keeps it on a screen.
    width = window.config.get("panelWidth", WIDTH)
    window.area.set_panel_width(width if isinstance(width, int) else WIDTH)


def save(window) -> None:
    place = bytes(window.saveGeometry().toBase64()).decode("ascii")
    window.config.update(windowPlace=place, panelWidth=window.area.panel_width())
