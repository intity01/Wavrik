"""Turn a direct download into the sound format the user picked."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from .models import DownloadPreset, DownloadResult, JobState
from .native_paths import claim

_CLIP_EXTS = frozenset({".mp4", ".m4v", ".webm", ".mkv", ".mov"})
_QUALITY = {"256": "8", "192": "6", "128": "4"}
_POLL_SECONDS = 0.5


def fit_preset(result: DownloadResult, preset: DownloadPreset, ffmpeg: str | None, cancel) -> DownloadResult:
    """Keep the file as it came unless sound was asked for and the file is something else."""
    source = result.file_path
    plan = _plan(source, preset) if source else None
    if not plan or not ffmpeg:
        return result
    extension, codec = plan
    target = _reserve_name(source.with_name(f"{result.wanted_stem or source.stem}.{extension}"))
    command = [ffmpeg, "-y", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", str(source), "-vn", *codec, str(target)]
    done = _run(command, cancel)
    if cancel.is_set():
        _drop(target, source)
        return DownloadResult(False, JobState.CANCELLED, engine=result.engine)
    if not done or not target.is_file() or not target.stat().st_size:
        _drop(target, source)
        error = "This file has no sound that could be saved. Choose a clip format and try again."
        return DownloadResult(False, JobState.FAILED, error=error, engine=result.engine)
    _drop(source)
    return DownloadResult(True, JobState.COMPLETED, file_path=target, engine=result.engine)


def _plan(source: Path, preset: DownloadPreset) -> tuple[str, list[str]] | None:
    """Return (extension, codec options), or None when the file already fits."""
    if getattr(preset.media_type, "value", preset.media_type) != "audio":
        return None
    suffix = source.suffix.lower()
    rate = preset.audio_bitrate if preset.audio_bitrate not in (None, "0") else "256"
    plans = {
        "best": ("mka", ["-c:a", "copy"]), "mp3": ("mp3", ["-c:a", "libmp3lame", "-b:a", f"{rate}k"]),
        "m4a": ("m4a", ["-c:a", "aac", "-b:a", f"{rate}k"]), "aac": ("aac", ["-c:a", "aac", "-b:a", f"{rate}k"]),
        "vorbis": ("ogg", ["-c:a", "libvorbis", "-q:a", _QUALITY.get(rate, "8")]),
        "opus": ("opus", ["-c:a", "libopus", "-b:a", f"{rate}k"]), "flac": ("flac", ["-c:a", "flac"]),
        "wav": ("wav", ["-c:a", "pcm_s16le"]), "alac": ("m4a", ["-c:a", "alac"]),
    }
    plan = plans.get(preset.container)
    if not plan or (preset.container == "best" and suffix not in _CLIP_EXTS) or suffix == f".{plan[0]}":
        return None
    return plan


def _run(command: list[str], cancel) -> bool:
    flags = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if sys.platform == "win32" else {}
    try:
        process = subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **flags,
        )
    except OSError:
        return False
    while True:
        try:
            return process.wait(timeout=_POLL_SECONDS) == 0
        except subprocess.TimeoutExpired:
            if cancel.is_set():
                process.kill()
                process.wait()
                return False


def _reserve_name(path: Path) -> Path:
    """Hold the name with an empty file, so a job running at the same time cannot write over this one."""
    candidate, count = path, 2
    while not claim(candidate, final=True):
        candidate = path.with_stem(f"{path.stem} ({count})")
        count += 1
    return candidate


def _drop(*paths: Path) -> None:
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            continue
