"""Work that happens behind the splash, away from the thread that draws it."""

from __future__ import annotations

import threading
from collections.abc import Callable

from PyQt6.QtCore import QByteArray
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer

from src.ui.theme.paint import FONT_FAMILIES


class Job(threading.Thread):
    """Runs one function. A daemon, so that work which never ends cannot keep the app alive."""

    def __init__(self, work: Callable[[], None]):
        super().__init__(daemon=True)
        self._work, self.error = work, None

    def run(self) -> None:
        try:
            self._work()
        except Exception as error:  # noqa: BLE001 - shown to the user by the splash.
            self.error = error


def warm_fonts() -> None:
    """Make Windows read its font list now, which takes about a second the first time text is measured.

    Drawing an SVG is the one way to do so that lets Python's other threads run meanwhile.
    """
    families = ",".join(f"'{name}'" for name in FONT_FAMILIES)
    texts = "".join(
        f'<text y="9" font-size="13" font-weight="{weight}" font-family="{families}">Aa ก 日</text>'
        for weight in (400, 600)
    )
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9">{texts}</svg>'
    image = QImage(8, 8, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(image)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
