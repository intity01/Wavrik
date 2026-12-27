"""Format selectors and post-processing options."""

from __future__ import annotations

from .models import DownloadPreset

# libvorbis rejects a fixed 256 kbps for mono sound, so ask for the matching quality level instead.
_VORBIS_QUALITY = {"256": "2", "192": "4", "128": "6"}
_WEBM_SELECTOR = "bestvideo[ext=webm]+bestaudio[ext=webm]/best[ext=webm]/bestvideo+bestaudio/best"


def format_selector(preset: DownloadPreset) -> str:
    if preset.media_type == "audio":
        return _audio_selector(preset.container)
    if preset.container == "webm":
        return _WEBM_SELECTOR
    return "bestvideo+bestaudio/best"


def apply_preset_options(options: dict, preset: DownloadPreset) -> None:
    if preset.media_type == "audio" and preset.container not in {"best", "all"}:
        options["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": preset.container,
            "preferredquality": _quality(preset),
        }]
    elif preset.media_type != "audio":
        # WEBM cannot hold H.264 or AAC. When a site has nothing else, MKV keeps the clip playable.
        options["merge_output_format"] = "webm/mkv" if preset.container == "webm" else preset.container
        if preset.video_height:
            # "res" is the shorter side, so an upright 1080x1920 clip counts as 1080 like a wide one.
            options["format_sort"] = [f"res:{preset.video_height}"]


def _quality(preset: DownloadPreset) -> str:
    bitrate = preset.audio_bitrate or "0"
    return _VORBIS_QUALITY.get(bitrate, bitrate) if preset.container == "vorbis" else bitrate


def template(pattern: str) -> str:
    safe = pattern or "{title}"
    for key, value in {
        "{title}": "%(title)s",
        "{uploader}": "%(uploader)s",
        "{id}": "%(id)s",
    }.items():
        safe = safe.replace(key, value)
    return safe


def _audio_selector(container: str) -> str:
    selectors = {
        "best": "bestaudio/best",
        "all": "bestaudio",
        "mp3": "bestaudio[ext=mp3]/bestaudio/best",
        "m4a": "bestaudio[ext=m4a]/bestaudio[ext=aac]/bestaudio/best",
        "aac": "bestaudio[ext=aac]/bestaudio[ext=m4a]/bestaudio/best",
        "vorbis": "bestaudio[ext=ogg]/bestaudio/best",
        "opus": "bestaudio[ext=opus]/bestaudio/best",
        "flac": "bestaudio[ext=flac]/bestaudio/best",
        "wav": "bestaudio[ext=wav]/bestaudio/best",
        "alac": "bestaudio[ext=m4a]/bestaudio/best",
    }
    return selectors.get(container, "bestaudio/best")
