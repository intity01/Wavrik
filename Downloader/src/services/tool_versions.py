"""Versions of the small programs that come with the app."""

from __future__ import annotations

import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from src.core.runtime import find_deno, find_ffmpeg

_NUMBER = re.compile(r"(?:ffmpeg version|deno) (?:n|v)?(\d[\w.]*)")


@lru_cache(maxsize=1)
def tool_versions() -> tuple[tuple[str, str], ...]:
    """Name and version of each program that was found. Starts them, so call it off the window's thread."""
    folder = find_ffmpeg()
    name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
    programs = (("ffmpeg", str(Path(folder) / name) if folder else "", "-version"), ("deno", find_deno() or "", "--version"))
    return tuple((title, _ask(path, flag)) for title, path, flag in programs if path)


def _ask(path: str, flag: str) -> str:
    try:
        done = subprocess.run(
            [path, flag], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    found = _NUMBER.search(done.stdout)
    return found.group(1) if found else ""
