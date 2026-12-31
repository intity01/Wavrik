"""Name each clip after what it shows, and never let two clips share one file."""

from __future__ import annotations

import hashlib
import os
import re
import unicodedata
from pathlib import Path

from .native_paths import MAX_STEM_LENGTH, claim

MAX_CAPTION = 100
_LINK = re.compile(r"https?://\S+|www\.\S+")
_TAGS_AT_AN_END = re.compile(r"^(?:\s*#\S+)+\s*$|(?:\s+#\S+)+\s*$")
_INSTAGRAM_FILLER = re.compile(r"(?:Video|Post|Story) by \S+|Video \d+")


def clip_title(info: dict) -> str:
    """The site's own title. Without one: the caption's first line, then the channel and the post's id."""
    title = str(info.get("title") or "").strip()
    if title and not _is_filler(title, info):
        return title
    if caption := _caption(str(info.get("description") or "")):
        return caption
    channel = str(info.get("channel") or info.get("uploader") or "").strip()
    return f"{channel} {info['id']}" if channel and info.get("id") else title


def _is_filler(title: str, info: dict) -> bool:
    """True for the titles the engine makes up when the site has none."""
    if info.get("id") and title.endswith(f" video #{info['id']}"):
        return True
    site = str(info.get("extractor_key") or info.get("ie_key") or "")
    return site.startswith("Instagram") and bool(_INSTAGRAM_FILLER.fullmatch(title))


def _caption(text: str) -> str:
    for line in text.splitlines():
        words = _TAGS_AT_AN_END.sub("", _LINK.sub("", line)).replace("#", "")
        words = _shorten(" ".join(words.split()), MAX_CAPTION)
        if any(ch.isalnum() for ch in words):
            return words
    return ""


def _shorten(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text.rstrip(". ")
    end = limit
    while end and unicodedata.category(text[end]).startswith("M"):
        end -= 1  # Thai vowels and tone marks stay with their letter.
    space = text.rfind(" ", limit // 2, end + 1)
    return text[:space if space > 0 else end].rstrip(". ")


def add_naming(ydl, preset_key: str) -> None:
    """Load under a name only this clip has, then move the finished file to the first free plain name."""
    from yt_dlp.postprocessor.common import PostProcessor

    class NameClip(PostProcessor):
        def run(self, info):
            info["title"] = _shorten(clip_title(info), MAX_STEM_LENGTH) or info.get("title")
            info["clip_key"] = clip_key(info, preset_key)
            return [], info

    class SettleName(PostProcessor):
        def run(self, info):
            settle(info)
            return [], info

    ydl.add_post_processor(NameClip(), when="pre_process")
    ydl.add_post_processor(SettleName(), when="after_move")


def clip_key(info: dict, preset_key: str) -> str:
    facts = (info.get("extractor_key"), info.get("id"), info.get("webpage_url"), info.get("playlist_index"), preset_key)
    return hashlib.sha256("|".join(map(str, facts)).encode()).hexdigest()[:10]


def settle(info: dict) -> None:
    """Drop the key from the finished file's name, and from its picture's."""
    source, mark = Path(info.get("filepath") or ""), f".{info.get('clip_key')}"
    if mark not in source.name or not source.is_file():
        return
    target = _move_to_free_name(source, source.name.replace(mark, "", 1))
    info["filepath"] = str(target)
    for picture in info.get("thumbnails") or []:
        path = Path(picture.get("filepath") or "")
        if mark in path.name and path.is_file():
            picture["filepath"] = str(_move_to_free_name(path, target.stem + path.suffix))


def _move_to_free_name(source: Path, name: str) -> Path:
    """Rename without ever replacing another file. The working name stays if Windows refuses."""
    plain = source.with_name(name)
    for count in range(1, 10_000):
        target = plain if count == 1 else plain.with_name(f"{plain.stem} ({count}){plain.suffix}")
        try:
            if not claim(target, final=True):
                continue
        except OSError:
            break  # The name cannot be made here, for example because the path is too long.
        try:
            os.replace(source, target)
            return target
        except OSError:
            target.unlink(missing_ok=True)
            break
    return source
