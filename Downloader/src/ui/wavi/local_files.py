"""Files of this computer that are dropped or pasted into the list."""

from __future__ import annotations

from pathlib import Path

from src.services import history_edits
from src.services.history_records import local_audio_entry, normalise_path

from . import formats
from .items import FileItem, from_entry


def usable(paths: list[str]) -> list[str]:
    return [p for p in paths if Path(p).suffix.lower() in formats.SOUND_EXTS | formats.CLIP_EXTS and Path(p).is_file()]


def add(model, history, paths: list[str]) -> None:
    """Add the files that are not in the list yet."""
    if fresh := [path for path in paths if find(model, path) is None]:
        model.add([_row(history, path) for path in fresh])


def find(model, path: str) -> FileItem | None:
    """Windows and Qt write the same path in different ways."""
    wanted = normalise_path(path)
    return next((item for item in model.items if item.path and normalise_path(item.path) == wanted), None)


def _row(history, path: str) -> FileItem:
    entry = local_audio_entry(path, history.getCachedAnalysis(path) or {})
    if Path(path).suffix.lower() in formats.CLIP_EXTS:
        entry["mediaType"] = "video"
    return from_entry(history_edits.add_file(history, entry))
