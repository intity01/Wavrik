"""Resolve output artifacts and normalize extracted media metadata."""

from __future__ import annotations

import re
from pathlib import Path

from .clip_names import clip_title
from .models import DownloadPreset
from .post_items import mark_shared_links

_SOUND_EXTS = frozenset({"mp3", "m4a", "aac", "ogg", "opus", "wav", "flac", "alac", "mka"})


def metadata(info: dict) -> dict:
    return {
        "title": clip_title(info) or "Unknown title",
        "duration": int(info.get("duration") or 0),
        "thumbnail": info.get("thumbnail", ""),
        "uploader": info.get("uploader", "Unknown creator"),
        **_shape(info),
    }


def _shape(info: dict) -> dict:
    """Tell sound-only items from clips, and how sharp the best clip is."""
    formats = [f for f in info.get("formats") or [info] if isinstance(f, dict)]
    clips = [f for f in formats if f.get("vcodec") != "none" and f.get("ext") not in _SOUND_EXTS]
    height = max((_sharpness(f) for f in clips), default=0)
    return {"kind": "video" if clips else "audio", "height": height}


def _sharpness(clip: dict) -> int:
    """The shorter side, so an upright 1080x1920 clip is 1080p like a wide one."""
    return min((int(clip[side]) for side in ("height", "width") if clip.get(side)), default=0)


def map_entries(entries: list[dict]) -> list[dict]:
    results = []
    for item in entries:
        url = item.get("webpage_url") or item.get("url", "")
        if url and not url.startswith(("http://", "https://")):
            url = f"https://www.youtube.com/watch?v={url}"
        thumbnails = [t.get("url") for t in item.get("thumbnails") or [] if t.get("url")]
        results.append({
            "title": clip_title(item) or "Untitled", "url": url,
            "duration": int(item.get("duration") or 0),
            "thumbnail": item.get("thumbnail") or (thumbnails[-1] if thumbnails else ""),
        })
    mark_shared_links(results)
    return results


_LONG_NAME = 100
_IGNORE_EXTS = frozenset({".part", ".ytdl", ".tmp", ".temp"})
_PICTURE_EXTS = frozenset({".jpg", ".jpeg", ".png", ".webp"})  # The saved picture has the name of its clip.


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
    entries = [entry for entry in info.get("entries") or [] if entry]
    requested = [item for each in entries or [info] for item in each.get("requested_downloads") or []]
    candidates = [Path(item["filepath"]) for item in requested if item.get("filepath")]
    candidates.extend(Path(info[key]) for key in ("filepath", "_filename") if info.get(key))
    if preset.media_type == "audio":
        candidates.extend(path.with_suffix(f".{preset.container}") for path in candidates[:])
    for path in candidates:
        if _is_valid_output(path):
            return path
    if "entries" in info and not entries:
        return None  # An empty list saved nothing, so a new file here belongs to another job.
    recent = [
        (mtime, path) for path in folder.glob("*")
        if path.suffix.lower() not in _PICTURE_EXTS and _is_valid_output(path) and (mtime := _safe_mtime(path)) >= started - 2
    ]
    recent = _title_matches(recent, str(info.get("title") or ""))
    return max(recent, key=lambda item: item[0])[1] if recent else None


def _squash(text: str) -> str:
    return "".join(ch for ch in text.casefold() if ch.isalnum())


def _title_matches(recent: list[tuple[float, Path]], title: str) -> list[tuple[float, Path]]:
    """Other jobs and programs save here too, so with a title only files that carry it can be the result."""
    needle = _squash(title)
    if not needle:  # Without a title every new file fits; a title of signs only has to be there as it is.
        return [item for item in recent if title.strip() in item[1].stem]
    return [item for item in recent if needle in _squash(item[1].stem) or _is_cut(item[1].stem, needle)]


def _is_cut(stem: str, needle: str) -> bool:
    """Long titles are cut in file names. A short name that starts the same is another clip."""
    plain = re.sub(r" \(\d+\)$", "", stem)
    return len(plain) >= _LONG_NAME and needle.startswith(_squash(plain))


def saved_picture(info: dict) -> Path | None:
    """The picture that was saved next to this clip, or to the first clip of a post."""
    clips = [entry for entry in info.get("entries") or [] if entry] or [info]
    paths = [Path(p["filepath"]) for clip in clips for p in clip.get("thumbnails") or [] if p.get("filepath")]
    return next((path for path in paths if _is_valid_output(path)), None)
