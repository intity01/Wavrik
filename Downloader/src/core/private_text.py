"""Takes links, and what identifies them, out of text before it is written to a log."""

from __future__ import annotations

import re

_LINK = re.compile(r"\b(https?|ftp|wss?)://(?:[^\s/'\"]*@)?([^\s/?#'\"<>)]+)[^\s'\"<>]*", re.IGNORECASE)
_ITEM = re.compile(r"((?:ERROR|WARNING):(?:\x1b\[0m)?\s+\[[^\]]+\]\s+)(?!\w+://|Postprocessing)\S+(?=:\s)")  # yt-dlp: "ERROR: [site] item: what happened"
_QUERY = re.compile(r"(?<=[\w/])\?[^\s=]+=[^\s'\"<>]*")
_PATH = re.compile(r"(with url: )\S+")  # How requests names a page it could not reach.


def hide_links(text: str) -> str:
    """Keep the site's name, which helps to find the cause, and drop the rest."""
    return _QUERY.sub("?…", _ITEM.sub(r"\1…", _LINK.sub(r"\1://\2/…", _PATH.sub(r"\1…", text))))
