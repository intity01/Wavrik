"""Wavi, the app's mascot: one drawing for each thing the app can be doing, in `theme/wavi`."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QPainter
from PyQt6.QtSvg import QSvgRenderer

POSES = ("idle", "loading", "processing", "done", "failed", "update")
LOOPS = {"loading": 1200, "processing": 1500}  # Milliseconds for one round.
FRAMES = 12

_FOLDER = Path(__file__).parent / "wavi"
_PATH = re.compile(r' d="([^"]+)"')


@lru_cache(maxsize=len(POSES))
def frames(pose: str) -> tuple[tuple[str, ...], ...]:
    """The ink shape and the ribbon shape of each frame. The resting pose has no ribbon."""
    paths = _PATH.findall((_FOLDER / f"{pose}.svg").read_text("utf-8"))
    each = len(paths) // FRAMES if pose in LOOPS else len(paths)
    return tuple(tuple(paths[i : i + each]) for i in range(0, len(paths), each))


@lru_cache(maxsize=128)
def _drawing(pose: str, frame: int, ink: str, ribbon: str) -> QSvgRenderer:
    shapes = zip(frames(pose)[frame], (ink, ribbon), strict=False)
    paths = "".join(f'<path fill="{color}" fill-rule="evenodd" d="{data}"/>' for data, color in shapes)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000"><g id="w">{paths}</g></svg>'
    return QSvgRenderer(QByteArray(svg.encode()))


@lru_cache(maxsize=len(POSES))
def _extent(pose: str) -> QRectF:
    """The room a pose takes on its grid; a loop has one box for all frames, so it does not jump."""
    box = QRectF()
    for frame in range(len(frames(pose))):
        box = box.united(_drawing(pose, frame, "#000", "#000").boundsOnElement("w"))
    return box


def draw_pose(painter: QPainter, pose: str, frame: int, rect: QRectF, shades: tuple[str, str]) -> None:
    """As large as `rect` allows, in the middle of it. `shades` are the ink and the ribbon."""
    extent = _extent(pose)
    size = extent.size().scaled(rect.size(), Qt.AspectRatioMode.KeepAspectRatio)
    scale = size.width() / extent.width()
    corner = rect.center() - QRectF(0, 0, size.width(), size.height()).center()
    place = QRectF(corner.x() - extent.x() * scale, corner.y() - extent.y() * scale, 1000 * scale, 1000 * scale)
    _drawing(pose, frame, *shades).render(painter, place)
