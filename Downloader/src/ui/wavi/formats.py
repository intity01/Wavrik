"""The file types on the first menu, and short names for all of them."""

from __future__ import annotations

from pathlib import Path

from src.domain.models import DownloadPreset, MediaType
from src.domain.presets import PRESETS, getPreset

from .words import t

MAIN = ("audio_mp3_320", "audio_wav_lossless", "video_mp4_1080", "video_mp4_720")
DEFAULT = MAIN[0]
SOUND_EXTS = frozenset({".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".opus", ".mka", ".alac"})
CLIP_EXTS = frozenset({".mp4", ".webm", ".mkv", ".avi", ".mov", ".m4v"})
_NAMES = {"vorbis": "OGG"}


def is_sound(key: str) -> bool:
    return getPreset(key).media_type == MediaType.AUDIO


def short_name(key: str) -> str:
    """The name on the format button and in a row."""
    preset = getPreset(key)
    if preset.media_type != MediaType.AUDIO:
        return t("format.clip", name=_clip_name(preset))
    special = {"best": "format.original", "all": "format.batch"}.get(preset.container)
    return t("format.audio", name=t(special)) if special else _NAMES.get(preset.container, preset.container.upper())


def menu_name(key: str) -> str:
    if key == "audio_wav_lossless":
        return t("format.wav")
    preset = getPreset(key)
    if preset.media_type != MediaType.AUDIO or preset.container in {"best", "all"}:
        return short_name(key)
    rate = f" {preset.audio_bitrate} kbps" if key not in MAIN and preset.audio_bitrate not in (None, "0") else ""
    return t("format.audio", name=short_name(key) + rate)


def other_keys() -> list[str]:
    return [preset.key for preset in PRESETS if preset.key not in MAIN]


def _clip_name(preset: DownloadPreset) -> str:
    size = f"{preset.video_height}p" if preset.video_height else t("format.best")
    return size if preset.container == "mp4" else f"{preset.container.upper()} {size}"


def file_name(path: str, height: int = 0) -> str:
    """What a finished file is, read from the file itself."""
    suffix = Path(path).suffix.lower()
    if suffix in CLIP_EXTS:
        return t("format.clip", name=f"{height}p") if height else t("card.clip.plain")
    return suffix.lstrip(".").upper()


def saved_key(config) -> str:
    """The last type used here, or one that was set in an earlier version."""
    known = {preset.key for preset in PRESETS}
    old = config.get("defaultPreset", "")
    for key in (config.get("fileType", ""), old if old != "audio_best" else ""):
        if key in known:
            return key
    return DEFAULT


def key_from_label(label: str) -> str:
    """Find the type of an earlier job from the text in its history record."""
    return next((preset.key for preset in PRESETS if label.startswith(preset.label)), DEFAULT)
