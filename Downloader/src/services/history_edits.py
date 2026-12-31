"""Small edits to single history records, used by the list and its undo."""

from __future__ import annotations

from typing import Any


def newest(history, limit: int) -> list[dict[str, Any]]:
    """The records themselves, not copies, so that a row of the list can change or remove its own."""
    with history._lock:
        return history.history[:limit]


def add_detail(history, job: tuple[str, str, str], values: dict[str, Any]) -> dict[str, Any] | None:
    """Store extra facts on the newest record of a job (address, file type, path) and return that record."""
    url, kind, path = job
    with history._lock:
        entry = next((
            e for e in history.history if e.get("url") == url and str(e.get("filePath") or "") == path
            and str(e.get("format") or "").startswith(kind)
        ), None)
        if entry is not None and values:
            entry.update(values)
            history._save()
    return entry


def add_all(history, entries: list[dict[str, Any]]) -> None:
    """Put records on top in the order given, with one write for all of them."""
    if not entries:
        return
    with history._lock:
        history.history = [*entries, *history.history][:1000]
        history._save()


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


def drop_others(history, limit: int, kept: list[dict[str, Any] | None]) -> None:
    """Of the newest records, forget those the list does not show, so they do not turn up when a newer one goes."""
    shown = {id(entry) for entry in kept}
    with history._lock:
        head = [entry for entry in history.history[:limit] if id(entry) in shown]
        if len(head) != len(history.history[:limit]):
            history.history = head + history.history[limit:]
            history._save()


def update(history, entry: dict[str, Any] | None, values: dict[str, Any]) -> None:
    """Change facts of one record, such as its title after the name inside the file was edited."""
    if entry is None or not values:
        return
    with history._lock:
        entry.update(values)
        history._save()
