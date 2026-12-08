"""Sign-in cookies for yt-dlp: a cookies.txt file or a browser profile (opt-in)."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def _is_unc(path: Any) -> bool:
    return bool(path) and str(path).strip().startswith(("\\\\", "//"))


COOKIE_BROWSERS = ("firefox", "chrome", "edge", "brave")


def cookie_source(config) -> str:
    """off | file | a browser name. Older settings with only a cookie file keep using it."""
    source = str(config.get("cookieSource", "") or "")
    if source in ("off", "file", *COOKIE_BROWSERS):
        return source
    return "file" if config.get("cookieFile") else "off"


def apply_cookies(options: dict, cookie_file: str = "", cookie_browser: str = "") -> None:
    if cookie_browser in COOKIE_BROWSERS:
        options["cookiesfrombrowser"] = (cookie_browser,)
    elif cookie_file and not _is_unc(cookie_file) and Path(cookie_file).is_file():
        options["cookiefile"] = cookie_file
