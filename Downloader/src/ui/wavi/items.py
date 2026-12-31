"""One row of the list, and how it maps to a history record."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.domain.link_check import clean_link, describe_link

from . import formats
from .words import clock, problem, t

BUSY = frozenset({"read", "queue", "load"})


def short_key(name: str) -> str:
    """"A# major" becomes A♯ and "F# minor" becomes F♯m."""
    note, _, mode = name.strip().partition(" ")
    return note.replace("#", "♯") + ("m" if mode.lower() == "minor" else "")


@dataclass(eq=False)
class FileItem:
    """`state` is read, queue, load, stop, fail or ok. `tool` names the file type of a sound tool's result."""

    title: str
    url: str = ""
    site: str = ""
    state: str = "ok"
    preset: str = formats.DEFAULT
    path: str = ""
    duration: float = 0
    height: int = 0
    percent: float = 0
    seconds_left: int = 0
    converting: bool = False
    key: str = ""
    bpm: float = 0
    thumb: str = ""
    error: str = ""
    is_new: bool = False
    unread: bool = False
    gone: bool = False
    fix: str = ""
    had_sign_in: bool = False
    tool: str = ""
    entry: dict | None = None
    recipe: tuple | None = None

    @property
    def busy(self) -> bool:
        return self.state in BUSY

    @property
    def lost(self) -> bool:
        """The file is gone, but its link can fetch it again."""
        return self.state == "ok" and self.gone and bool(self.url)

    @property
    def sound(self) -> bool:
        if self.path:
            return Path(self.path).suffix.lower() not in formats.CLIP_EXTS
        return bool(self.tool) or formats.is_sound(self.preset)

    def pose(self, has_picture: bool) -> str:
        """What Wavi does in the place of the row's picture, or "" for the picture itself."""
        if self.state == "fail":
            return "failed"
        working = self.state == "load" and (self.recipe or (self.converting and not has_picture))
        return "processing" if working else ""

    def file_type(self) -> str:
        if self.path:
            return formats.file_name(self.path, self.height)
        return self.tool or formats.short_name(self.preset)

    def detail(self) -> str:
        """The small line under the title."""
        if self.state == "fail":
            return t("fail.tool") if self.tool else t("sign.again") if self.fix == "login" and self.had_sign_in else problem(self.error)
        if self.state in {"read", "queue", "stop"}:
            return t({"read": "row.read", "queue": "row.queue", "stop": "row.stopped"}[self.state])
        if self.gone and self.state == "ok":
            return t("row.gone")
        if self.error and self.state == "ok":
            return t("row.partly")
        length = clock(self.duration) if self.duration else ""
        if self.state == "load":
            parts = (self.file_type(), self._time_left())
        elif self.is_new:
            parts = (t("row.done"), self.file_type(), length)
        else:
            parts = (self.site or t("row.local"), self.file_type(), length)
        return " · ".join(part for part in parts if part)

    def _time_left(self) -> str:
        if self.converting:
            return t("row.convert")
        if not self.seconds_left:
            return ""
        if self.seconds_left >= 90:
            return t("row.minutes", n=round(self.seconds_left / 60))
        return t("row.seconds", n=max(5, round(self.seconds_left / 5) * 5))


def site_of(url: str) -> str:
    clean = clean_link(url) if url else ""
    return describe_link(clean).site if clean else ""


def from_entry(entry: dict) -> FileItem:
    analysis = entry.get("analysis") or {}
    url = str(entry.get("url") or "")
    return FileItem(
        title=str(entry.get("title") or "Untitled"), url=url, site=site_of(url),
        state={"completed": "ok", "cancelled": "stop"}.get(str(entry.get("status")), "fail"),
        preset=formats.key_from_label(str(entry.get("format") or "")), path=str(entry.get("filePath") or ""),
        duration=float(entry.get("duration") or analysis.get("duration_sec") or 0), height=int(entry.get("height") or 0),
        key=short_key(str(analysis.get("key") or "")), bpm=float(analysis.get("bpm") or 0),
        thumb=str(entry.get("thumbnailPath") or ""), error=str(entry.get("error") or ""), entry=entry,
        unread=bool(entry.get("unread")),
    )


def from_history(entries: list[dict]) -> list[FileItem]:
    """Newest first. An older try at the same file, or at the same link and file type, is left out."""
    items, paths, links = [], set(), set()
    for entry in entries:
        path = str(entry.get("filePath") or "").lower()
        link = (str(entry.get("url") or ""), formats.key_from_label(str(entry.get("format") or "")))
        done = entry.get("status") == "completed"
        if (path and path in paths) or (not done and link in links) or (done and not path):
            continue
        paths.add(path)
        links.add(link)
        items.append(from_entry(entry))
    return items
