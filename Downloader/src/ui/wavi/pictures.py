"""Asks for the pictures of rows that have none, such as files from before this window."""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlsplit

from PyQt6.QtCore import QObject, QTimer

from .list_model import ITEM

_WAIT_MS = 200
_VIDEO = re.compile(r"[\w-]{11}")
_IN_PATH = {"shorts", "live", "embed"}


def picture_address(url: str) -> str:
    """YouTube's picture address follows from the link; other sites have to be read first."""
    parts = urlsplit(url)
    host, steps = (parts.hostname or "").removeprefix("www."), parts.path.strip("/").split("/")
    if host == "youtu.be":
        video = steps[0]
    elif host in {"youtube.com", "m.youtube.com", "music.youtube.com"}:
        video = steps[1] if len(steps) > 1 and steps[0] in _IN_PATH else parse_qs(parts.query).get("v", [""])[0]
    else:
        return ""
    return f"https://i.ytimg.com/vi/{video}/mqdefault.jpg" if _VIDEO.fullmatch(video) else ""


class Pictures(QObject):
    """Only rows on the screen are asked for, and each link once."""

    def __init__(self, files, thumbs, inspector):
        super().__init__(files)
        self._files, self._thumbs, self._inspector = files, thumbs, inspector
        self._wait = QTimer(self, singleShot=True, interval=_WAIT_MS)
        self._wait.timeout.connect(self._ask)
        bar = files.verticalScrollBar()
        for moved in (bar.valueChanged, bar.rangeChanged, files.model().modelReset):
            moved.connect(lambda *_: self._wait.start())

    def _ask(self) -> None:
        model, height = self._files.model(), self._files.viewport().height()
        first = max(0, self._files.indexAt(self._files.viewport().rect().topLeft()).row())
        for row in range(first, model.rowCount()):
            index = model.index(row)
            if self._files.visualRect(index).top() > height:
                return
            item = index.data(ITEM)
            if not item.thumb and item.state != "fail":
                self._thumbs.fetch(item.url, picture_address(item.url))

    def after_download(self, item) -> None:
        """A row from the history starts without reading its link, so its picture was never asked for."""
        if item.thumb or item.recipe or not item.url:
            return
        if address := picture_address(item.url):
            self._thumbs.fetch(item.url, address)
        elif not self._inspector.get(item.url):
            self._inspector.read(item.url)
