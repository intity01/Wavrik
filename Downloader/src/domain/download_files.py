"""Resolve output artifacts and normalize extracted media metadata."""

from __future__ import annotations

from pathlib import Path

from .models import DownloadPreset

_SOUND_EXTS = frozenset({"mp3", "m4a", "aac", "ogg", "opus", "wav", "flac", "alac", "mka"})


def metadata(info: dict) -> dict:
    return {
        "title": info.get("title", "Unknown title"),
        "duration": int(info.get("duration") or 0),
        "thumbnail": info.get("thumbnail", ""),
        "uploader": info.get("uploader", "Unknown creator"),
        **_shape(info),
    }


def _shape(info: dict) -> dict:
    """Tell sound-only items from clips, and how sharp the best clip is."""
    formats = [f for f in info.get("formats") or [info] if isinstance(f, dict)]
    clips = [f for f in formats if f.get("vcodec") != "none" and f.get("ext") not in _SOUND_EXTS]
    height = max((int(f.get("height") or 0) for f in clips), default=0)
    return {"kind": "video" if clips else "audio", "height": height}


def map_entries(entries: list[dict]) -> list[dict]:
    results = []
    for item in entries:
        url = item.get("webpage_url") or item.get("url", "")
        if url and not url.startswith(("http://", "https://")):
            url = f"https://www.youtube.com/watch?v={url}"
        thumbnails = [t.get("url") for t in item.get("thumbnails") or [] if t.get("url")]
        results.append({
            "title": item.get("title", "Untitled"), "url": url,
            "duration": int(item.get("duration") or 0),
            "thumbnail": item.get("thumbnail") or (thumbnails[-1] if thumbnails else ""),
        })
    return results


_IGNORE_EXTS = frozenset({".part", ".ytdl", ".tmp", ".temp"})


def _is_valid_output(path: Path) -> bool:
    try:
        name = path.name.lower()
        return path.is_file() and not any(name.endswith(ext) for ext in _IGNORE_EXTS)
    except OSError:
        return False


def _safe_mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return -1.0


def resolve_output(folder: Path, info: dict, preset: DownloadPreset, started: float) -> Path | None:
    requested = info.get("requested_downloads") or []
    candidates = [Path(item["filepath"]) for item in requested if item.get("filepath")]
    filename = info.get("_filename") or info.get("filepath")
    if filename:
        candidates.append(Path(filename))
    if preset.media_type == "audio":
        candidates.extend(path.with_suffix(f".{preset.container}") for path in candidates[:])
    for path in candidates:
        if _is_valid_output(path):
            return path
    recent = [
        (mtime, path) for path in folder.glob("*")
        if _is_valid_output(path) and (mtime := _safe_mtime(path)) >= started - 2
    ]
    recent = _prefer_title_matches(recent, str(info.get("title") or ""))
    return max(recent, key=lambda item: item[0])[1] if recent else None


def _squash(text: str) -> str:
    return "".join(ch for ch in text.casefold() if ch.isalnum())


def _prefer_title_matches(recent: list[tuple[float, Path]], title: str) -> list[tuple[float, Path]]:
    """Concurrent jobs share a folder, so favour files that carry this media's title."""
    needle = _squash(title)
    matches = [item for item in recent if needle and needle in _squash(item[1].stem)]
    return matches or recent


def _is_safe_file(path: Path) -> bool:
    try:
        return path.is_file()
    except OSError:
        return False


def resolve_thumbnail(folder: Path, started: float) -> Path | None:
    thumbnail_dir = folder / "thumbnails"
    if not thumbnail_dir.exists():
        return None
    recent = [
        (mtime, path) for path in thumbnail_dir.glob("*")
        if _is_safe_file(path) and (mtime := _safe_mtime(path)) >= started - 2
    ]
    return max(recent, key=lambda item: item[0])[1] if recent else None
