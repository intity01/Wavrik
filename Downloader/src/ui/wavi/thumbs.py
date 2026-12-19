"""Pictures for the card and the rows: fetched once, kept small on disk."""

from __future__ import annotations

import hashlib
from pathlib import Path

from PyQt6.QtCore import QObject, QSize, Qt, QThreadPool, pyqtSignal
from PyQt6.QtGui import QImage, QImageReader, QPixmap, QPixmapCache

from src.ui.workers.signals import WorkerSignals
from src.ui.workers.thumbnail_worker import ThumbnailWorker

_WIDTH = 320


class Thumbs(QObject):
    ready = pyqtSignal(str)
    original = pyqtSignal(object)

    def __init__(self, folder: Path, parent=None):
        super().__init__(parent)
        self._folder = folder
        self._asked: dict[str, WorkerSignals] = {}
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(4)

    def path(self, url: str) -> str:
        """The saved picture of a link, or an empty string."""
        file = self._file(url)
        return str(file) if url and file.is_file() else ""

    def fetch(self, url: str, image_url: str) -> None:
        if image_url and url not in self._asked and not self.path(url):
            self._start(url, image_url, self._keep)

    def fetch_original(self, url: str, image_url: str) -> None:
        """Get the picture in full size; the answer comes as `original`."""
        self._start(url, image_url, lambda _url, image: self.original.emit(image))

    def _start(self, url: str, image_url: str, use) -> None:
        self._asked[url] = signals = WorkerSignals(self)
        signals.thumbnailReady.connect(use)
        self.pool.start(ThumbnailWorker(url, image_url, signals))

    def _keep(self, url: str, image: QImage) -> None:
        small = image.scaledToWidth(_WIDTH, Qt.TransformationMode.SmoothTransformation) if image.width() > _WIDTH else image
        try:
            self._folder.mkdir(parents=True, exist_ok=True)
        except OSError:
            return
        if small.convertToFormat(QImage.Format.Format_RGB32).save(str(self._file(url)), "JPG", 88):
            self.ready.emit(url)

    def _file(self, url: str) -> Path:
        return self._folder / f"{hashlib.sha256(url.encode()).hexdigest()[:24]}.jpg"

    def cleanup(self) -> None:
        self.pool.clear()
        self.pool.waitForDone(2000)


def picture(path: str, size: QSize, scale: float) -> QPixmap | None:
    """Fill `size` with the picture, cut to fit. Returns None when there is none."""
    if not path:
        return None
    box = QSize(round(size.width() * scale), round(size.height() * scale))
    name = f"wavi:{path}:{box.width()}x{box.height()}"
    pixmap = QPixmapCache.find(name)
    if pixmap is not None and not pixmap.isNull():
        return pixmap
    reader = QImageReader(path)
    full = reader.size()
    if not full.isValid():
        return None
    fit = full.scaled(box, Qt.AspectRatioMode.KeepAspectRatioByExpanding)
    reader.setScaledSize(fit)
    pixmap = QPixmap.fromImage(reader.read())
    if pixmap.isNull():
        return None
    left, top = (fit.width() - box.width()) // 2, (fit.height() - box.height()) // 2
    pixmap = pixmap.copy(left, top, box.width(), box.height())
    pixmap.setDevicePixelRatio(scale)
    QPixmapCache.insert(name, pixmap)
    return pixmap
