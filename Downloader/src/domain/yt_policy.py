"""Retry, thumbnail, and rate-limit policy for yt-dlp."""

from __future__ import annotations

import sys
from collections.abc import Callable

_PICTURE_TYPES = frozenset({"jpg", "png", "webp"})


def apply_thumbnail_options(options: dict, settings) -> None:
    """The picture is saved next to the clip, under the same name."""
    if not settings.download_thumbnail:
        return
    options["writethumbnail"] = True
    if settings.thumbnail_format in _PICTURE_TYPES:
        convert = {"key": "FFmpegThumbnailsConvertor", "format": settings.thumbnail_format, "when": "before_dl"}
        options.setdefault("postprocessors", []).append(convert)


def apply_rate_limit_protection(options: dict, settings) -> None:
    """Pause only when many downloads from one site follow each other. YouTube clients stay on yt-dlp defaults, which upstream keeps working."""
    if not settings.rate_limit_protection:
        return
    if settings.spread_out:
        options.update({
            "sleep_interval": settings.sleep_interval,
            "max_sleep_interval": settings.max_sleep_interval,
            "sleep_interval_subtitles": settings.sleep_interval,
            "sleep_interval_requests": settings.sleep_interval,
        })
    options.update({
        "nocheckcertificate": False,
        "prefer_insecure": False,
        "geo_bypass": True,
        "geo_bypass_country": None,
        "geo_bypass_ip_block": None,
        "http_headers": _headers(),
    })


def retry_delays(sleep_interval: int = 1, max_sleep_interval: int = 10) -> dict[str, Callable[[int], int]]:
    return {  # yt-dlp passes the attempt by name, so it must be called n.
        kind: lambda n: min(sleep_interval * (2 ** n), max_sleep_interval)
        for kind in ("http", "fragment", "extractor", "file_access")
    }


def platform_user_agent() -> str:
    if sys.platform == "darwin":
        return "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    if sys.platform == "win32":
        return "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    return "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def _headers() -> dict[str, str]:
    return {
        "User-Agent": platform_user_agent(),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }
