"""Small edits to single history records, used by the list and its undo."""

from __future__ import annotations

from typing import Any


def add_detail(history, url: str, path: str, values: dict[str, Any]) -> dict[str, Any] | None:
    """Store extra facts on the newest record of a job and return that record."""
    with history._lock:
        entry = next((e for e in history.history if e.get("url") == url and str(e.get("filePath") or "") == path), None)
        if entry is not None and values:
            entry.update(values)
            history._save()
    return entry


def add_file(history, entry: dict[str, Any]) -> dict[str, Any]:
    with history._lock:
        history.history.insert(0, entry)
        history._save()
    return entry


def remove(history, entry: dict[str, Any] | None) -> int:
    """Forget a record. Returns where it was, or -1."""
    with history._lock:
        index = next((i for i, e in enumerate(history.history) if e is entry), -1)
        if index >= 0:
            del history.history[index]
            history._save()
    return index


def restore(history, entry: dict[str, Any] | None, index: int) -> None:
    if entry is None or index < 0:
        return
    with history._lock:
        if not any(e is entry for e in history.history):
            history.history.insert(min(index, len(history.history)), entry)
            history._save()


def forget_unfinished(history, url: str) -> None:
    """Drop failed and stopped tries at a link before a new one starts."""
    with history._lock:
        kept = [e for e in history.history if e.get("url") != url or e.get("status") == "completed"]
        if len(kept) != len(history.history):
            history.history = kept
            history._save()


def update(history, entry: dict[str, Any] | None, values: dict[str, Any]) -> None:
    """Change facts of one record, such as its title after the name inside the file was edited."""
    if entry is None or not values:
        return
    with history._lock:
        entry.update(values)
        history._save()
