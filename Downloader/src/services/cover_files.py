"""Where a saved cover picture goes."""

from __future__ import annotations

import re
from pathlib import Path

_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
_MAX_NAME = 120


def cover_path(config, title: str) -> Path:
    """A free file name in the download folder, made from the title."""
    folder = Path(config.get("downloadPath"))
    folder.mkdir(parents=True, exist_ok=True)
    name = _UNSAFE.sub(" ", title).strip(" .")[:_MAX_NAME].strip(" .") or "cover"
    path, number = folder / f"{name}.jpg", 2
    while path.exists():
        path, number = folder / f"{name} ({number}).jpg", number + 1
    return path
