"""Decides when downloads from one site come so close together that they should be spread out."""

from __future__ import annotations

import threading
import time
from urllib.parse import urlsplit

_FREE, _WINDOW_SECONDS = 3, 60.0
_starts: dict[str, dict[str, float]] = {}
_lock = threading.Lock()


def is_busy(url: str, now: float | None = None) -> bool:
    """True once more than a few clips from this site started within a minute. One clip counts once."""
    moment, site = time.monotonic() if now is None else now, _site(url)
    with _lock:
        recent = {link: start for link, start in _starts.get(site, {}).items() if moment - start < _WINDOW_SECONDS}
        recent.setdefault(url, moment)
        _starts[site] = recent
        return list(recent).index(url) >= _FREE


def _site(url: str) -> str:
    return ".".join((urlsplit(url).hostname or "").lower().split(".")[-2:])
