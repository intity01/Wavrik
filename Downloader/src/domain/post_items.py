"""One post can hold several clips behind one link. A mark on the link says which one a row stands for."""

from __future__ import annotations

import re
from collections import Counter

_MARK = re.compile(r"#wavi-item=(\d+)$")


def mark_shared_links(entries: list[dict]) -> None:
    """Number the entries whose link is also another entry's link."""
    shared = Counter(entry["url"] for entry in entries)
    for number, entry in enumerate(entries, 1):
        if entry["url"] and shared[entry["url"]] > 1:
            entry["url"] = f"{entry['url'].split('#')[0]}#wavi-item={number}"


def split_item(url: str) -> tuple[str, dict]:
    """Return the site's own link and the engine option that picks the marked clip."""
    found = _MARK.search(url)
    return (url[:found.start()], {"playlist_items": found.group(1)}) if found else (url, {})
