"""Wavi comes up from the lower edge of the app icon. At rest the picture is exactly the icon."""

from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter

from src.ui.theme.tokens import BRAND

from .shape import EYES, INK, TILE, Point, outline, points

INTRO = 0.9  # Seconds until everything has come to rest.
_START, _DEPTH = 0.08, 600.0  # When Wavi starts to move, and how far below its place.
_BLINK, _BLINK_HALF = 0.70, 0.07
_LOOP = 1.3  # One wave through the crest, while loading goes on.

_INK, _TILE = points(INK), outline(points(TILE))
_REST = outline(_INK)


def _spring(t: float) -> float:
    """0 to 1 with one soft overshoot."""
    if t <= 0:
        return 0.0
    return 1 - math.exp(-9.5 * t) * (math.cos(14 * t) + 0.68 * math.sin(14 * t))


def _below(t: float) -> float:
    return _DEPTH * (1 - _spring(t - _START))


def _moved(point: Point, t: float, sway: float) -> Point:
    """The higher a point is in the crest, the later it follows the body, so each strand bends on its own."""
    x, y = point
    height = min(1.0, max(0.0, (680 - y) / 590))
    side = (x - 500) / 400
    down, body = _below(t - height * (0.05 + 0.02 * abs(side))), _below(t)
    turn, wave = 2 * math.pi * t / _LOOP, sway * height * height
    x += side * height * 0.35 * (down - body) + wave * 28 * math.sin(turn - side * 1.2)
    return x, y + down + wave * 44 * math.sin(turn + side * 2.4)


def _closed(t: float, sway: float) -> float:
    """How far the eyes are shut: once after arriving, then now and then while loading goes on."""
    first = max(0.0, 1 - abs(t - _BLINK) / _BLINK_HALF)
    later = max(0.0, 1 - abs((t - _BLINK) % 2.7 - 1.35) / _BLINK_HALF) if t > INTRO else 0.0
    return max(first, later * sway)


def _eyes(painter: QPainter, t: float, sway: float) -> None:
    down, open_ = _below(t), 1 - 0.92 * _closed(t, sway)
    glance = sway * 15 * math.sin(2 * math.pi * t / 3.1)
    for (x, y, rx, ry), (px, py, prx, pry) in EYES:
        painter.setBrush(QColor(BRAND["eye"]))
        painter.drawEllipse(QPointF(x, y + down), rx, ry * open_)
        painter.setBrush(QColor(BRAND["ink"]))
        painter.drawEllipse(QPointF(px + glance, y + down + (py - y) * open_), prx, pry * open_)


def paint(painter: QPainter, rect: QRectF, t: float = math.inf, sway: float = 0.0) -> None:
    """`t` is seconds since the start, `sway` (0 to 1) how much the crest moves while waiting."""
    still = t >= INTRO and sway <= 0
    if still:
        t = 1e3  # Every spring has ended; infinity has no sine.
    grow = 1.0 if still else 1 - 0.08 * (1 - min(1.0, t / 0.24)) ** 3
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.translate(rect.center())
    painter.scale(rect.width() / 1000 * grow, rect.height() / 1000 * grow)
    painter.translate(-500, -500)
    painter.setClipPath(_TILE)
    painter.fillPath(_TILE, QColor(BRAND["tile"]))
    painter.fillPath(_REST if still else outline([_moved(p, t, sway) for p in _INK]), QColor(BRAND["ink"]))
    if not still:  # The spring lifts Wavi above the edge for a moment.
        painter.fillRect(QRectF(103, 985 + _below(t), 794, 200), QColor(BRAND["ink"]))
    _eyes(painter, t, sway)
    painter.restore()
