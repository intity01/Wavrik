"""Song facts read from a file name, for files that hold none of their own."""

from __future__ import annotations

import re
from pathlib import Path


def name_parts(path_or_name: str) -> dict[str, str]:
    """Title, artist, album and track guessed from a name such as "01 - Artist - Album - Title.mp3"."""
    stem = Path(path_or_name).stem
    cleaned = re.sub(r"\[[^\]]*\]|\((?:official|audio|video|lyrics|hd)[^\)]*\)", "", stem, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned.replace("_", " ")).strip()
    title, artist, album, track = cleaned, "", "", ""
    parts = [p.strip() for p in cleaned.split(" - ") if p.strip()]
    if len(parts) >= 4 and parts[2].isdigit():
        artist, album, track, title = parts[0], parts[1], parts[2], " - ".join(parts[3:])
    elif len(parts) >= 3:
        track, artist, album, title = (parts[0], parts[1], "", " - ".join(parts[2:])) if parts[0].isdigit() else ("", parts[0], parts[1], " - ".join(parts[2:]))
    elif len(parts) == 2:
        track, artist, title = (parts[0], "", parts[1]) if parts[0].isdigit() else ("", parts[0], parts[1])
    elif len(parts) == 1:
        m = re.match(r"^(\d+)[\.\s]+(.*)$", cleaned)
        if m:
            track, title = m.group(1), m.group(2).strip()
    return {"title": title, "artist": artist, "album": album, "date": "", "track": track, "genre": ""}
