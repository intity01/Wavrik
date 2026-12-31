"""Keeps links that were not downloaded yet, so they are still in the list the next time the app opens."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from src.domain.presets import getPreset
from src.services import history_edits

from .items import FileItem


def keep(history, items: list[FileItem], error: str = "") -> None:
    """Record rows as stopped, or as failed when there is an `error`. The first row stays on top."""
    for item in items:
        item.entry = _entry(item, error)
    history_edits.add_all(history, [item.entry for item in items])


def keep_open(history, jobs: list, reading: list[FileItem], is_listed) -> None:
    """The app closes. A job that needs longer to stop must not add a second record, or one for a row that was removed."""
    left = [job for job in jobs if not job.worker.recorded]
    for job in left:
        job.worker.recorded = True
    keep(history, [item for item in [*(job.item for job in left), *reading] if is_listed(item)])


def _entry(item: FileItem, error: str) -> dict[str, Any]:
    preset = getPreset(item.preset)
    return {
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"), "url": item.url, "title": item.title,
        "mediaType": preset.media_type.value, "format": preset.label, "filePath": "", "success": False,
        "status": "failed" if error else "cancelled", "fileSize": 0, "error": error, "thumbnailPath": "",
        "analysis": {}, "duration": item.duration, "height": item.height, "unread": item.unread,
    }
