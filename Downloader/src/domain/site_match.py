"""Ask yt-dlp which sites it can read, without using the network."""

from __future__ import annotations

import threading

_lock = threading.Lock()
_readers: list | None = None


def warm_up() -> None:
    """Load the site list. It takes about half a second, so call this off the UI thread."""
    global _readers
    with _lock:
        if _readers is not None:
            return
        from yt_dlp.extractor import gen_extractor_classes

        _readers = [reader for reader in gen_extractor_classes() if reader.IE_NAME != "generic"]


def has_reader(url: str) -> bool:
    """False also means "not sure yet": reading the page still decides."""
    readers = _readers
    if not readers:
        return False
    return any(_suits(reader, url) for reader in readers)


def _suits(reader, url: str) -> bool:
    try:
        return bool(reader.suitable(url))
    except Exception:  # noqa: BLE001 - one broken reader must not stop the check.
        return False
