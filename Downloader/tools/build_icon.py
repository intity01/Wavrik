"""Render assets/icon/wavrik*.svg into the multi-size Windows icon at src/core/app.ico.

16, 20 and 24 px have a drawing of their own, placed pixel by pixel: scaled down, the five strands of the crest
run together. 32 px is drawn on a 2 px grid, because the Windows taskbar takes that picture and halves it.
All other sizes come from wavrik.svg.

Run from the Downloader folder after changing an SVG:
    python tools/build_icon.py           write app.ico
    python tools/build_icon.py --check   list the pictures inside app.ico
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PyQt6.QtGui import QGuiApplication, QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ui.splash.shape import TILE, outline, points  # noqa: E402

ICONS = ROOT / "assets" / "icon"
TARGET = ROOT / "src" / "core" / "app.ico"
SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)
OWN_DRAWING = (16, 20, 24, 32)


def source(size: int) -> Path:
    return ICONS / (f"wavrik-{size}.svg" if size in OWN_DRAWING else "wavrik.svg")


def margin(size: int) -> int:
    """Empty pixels around the tile. The smallest sizes use every pixel for the drawing."""
    return 0 if size in OWN_DRAWING else max(1, size // 32)


def render(renderer: QSvgRenderer, size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    gap = margin(size)
    area = QRectF(gap, gap, size - 2 * gap, size - 2 * gap)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.translate(gap, gap)
    painter.scale(area.width() / 1000, area.height() / 1000)
    painter.setClipPath(outline(points(TILE)))  # QtSvg ignores <clipPath>, so the corners are cut here.
    renderer.render(painter, QRectF(0, 0, 1000, 1000))
    painter.end()
    return image.convertToFormat(QImage.Format.Format_ARGB32)


def png(image: QImage) -> bytes:
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(data.data())


def build_ico(pngs: list[tuple[int, bytes]]) -> bytes:
    header = struct.pack("<HHH", 0, 1, len(pngs))
    offset = 6 + 16 * len(pngs)
    entries, blobs = b"", b""
    for size, blob in pngs:
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset)
        blobs += blob
        offset += len(blob)
    return header + entries + blobs


def frames(data: bytes) -> list[tuple[int, int, QImage]]:
    """(size in the directory, bits per pixel, picture) of every picture in an .ico file."""
    found = []
    for i in range(struct.unpack("<HHH", data[:6])[2]):
        width, _, _, _, _, bits, length, offset = struct.unpack("<BBBBHHII", data[6 + 16 * i : 22 + 16 * i])
        found.append((width or 256, bits, QImage.fromData(data[offset : offset + length])))
    return found


def check() -> int:
    good = True
    for size, bits, image in frames(TARGET.read_bytes()):
        ok = (image.width(), image.height(), bits) == (size, size, 32) and image.hasAlphaChannel()
        good = good and ok
        corner = image.pixelColor(0, 0).alpha()
        sys.stdout.write(f"{size:>3} x {size:<3}  {bits} bit  corner alpha {corner:<3}  {'ok' if ok else 'WRONG'}\n")
    return 0 if good else 1


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    if "--check" in sys.argv:
        return check()
    pngs = []
    for size in SIZES:
        renderer = QSvgRenderer(str(source(size)))
        if not renderer.isValid():
            sys.stderr.write(f"Cannot read {source(size)}\n")
            return 1
        pngs.append((size, png(render(renderer, size))))
    TARGET.write_bytes(build_ico(pngs))
    sys.stdout.write(f"Wrote {TARGET} ({', '.join(map(str, SIZES))} px)\n")
    del app
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
