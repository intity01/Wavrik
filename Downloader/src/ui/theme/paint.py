"""Draw the app's vector shapes with the colours of the theme in use."""

from __future__ import annotations

import math
from functools import lru_cache

from PyQt6.QtCore import QByteArray, QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QImage,
    QPainter,
    QPainterPath,
    QPixmap,
    QPolygonF,
)
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QApplication

from .icon_paths import SITE_PATHS, UI_PATHS
from .mascot import draw_pose
from .tokens import palette

FONT_FAMILIES = (
    "Anuphan", "IBM Plex Sans Thai", "Inter", "Leelawadee UI", "Segoe UI",
    "Yu Gothic UI", "Microsoft YaHei UI", "Malgun Gothic",  # Without these Windows draws Japanese in a bitmap font.
)


def colors() -> dict[str, str]:
    app = QApplication.instance()
    return palette(str(app.property("appTheme") or "light") if app else "light")


@lru_cache(maxsize=256)
def _renderer(box: int, shapes: tuple[tuple[str, str], ...]) -> QSvgRenderer:
    paths = "".join(f'<path fill="{color}" fill-rule="evenodd" d="{data}"/>' for data, color in shapes if data)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {box} {box}">{paths}</svg>'
    return QSvgRenderer(QByteArray(svg.encode()))


def font(pixels: int, bold: bool = False) -> QFont:
    """The style sheet's font, for text that is painted by hand."""
    result = QFont()
    result.setFamilies(list(FONT_FAMILIES))
    result.setPixelSize(pixels)
    result.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    return result


def draw_icon(painter: QPainter, name: str, rect: QRectF, color: str) -> None:
    """`name` is a control icon, or a site; sites without a mark of their own get a globe."""
    box, path = (20, UI_PATHS[name]) if name in UI_PATHS else (24, SITE_PATHS.get(name, SITE_PATHS["web"]))
    _renderer(box, ((path, color),)).render(painter, QRectF(rect))


def draw_mascot(painter: QPainter, pose: str, rect: QRectF, frame: int = 0, inverse: bool = False) -> None:
    """`inverse` is for a ground in the text colour, such as the short notice."""
    c = colors()
    other = palette("light" if c == palette("dark") else "dark")
    shades = (c["bg"], other["mascot"]) if inverse else (c["text"], c["mascot"])
    draw_pose(painter, pose, frame, QRectF(rect), shades)


def centered(rect: QRectF, size: float) -> QRectF:
    """A square of `size` in the middle of `rect`."""
    r = QRectF(rect)
    return QRectF(r.center().x() - size / 2, r.center().y() - size / 2, size, size)


def icon(name: str, color: str, size: int = 18, gap: int = 0) -> QIcon:
    """`gap` is empty room on the left, for an icon that follows its text."""
    result = QIcon()
    for scale in (1, 2):
        image = QImage((size + gap) * scale, size * scale, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        draw_icon(painter, name, QRectF(gap * scale, 0, size * scale, size * scale), color)
        painter.end()
        pixmap = QPixmap.fromImage(image)
        pixmap.setDevicePixelRatio(scale)
        result.addPixmap(pixmap)
    return result


def draw_ribbon(painter: QPainter, rect: QRectF, part: float, color: str) -> None:
    """Wavi's tail as a progress line: a slow wave that thickens toward the end."""
    width = rect.width() * max(0.0, min(1.0, part))
    if width < 1:
        return
    steps = max(2, int(width / 4))
    top, bottom = [], []
    for i in range(steps + 1):
        x = width * i / steps
        middle = rect.center().y() + 1.6 * math.sin(x / 58)
        half = 1.1 + 1.3 * x / max(1.0, rect.width())
        top.append(QPointF(rect.left() + x, middle - half))
        bottom.append(QPointF(rect.left() + x, middle + half))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawPolygon(QPolygonF([*top, *reversed(bottom)]))


def rounded(rect: QRectF, radius: float) -> QPainterPath:
    path = QPainterPath()
    path.addRoundedRect(QRectF(rect), radius, radius)
    return path
