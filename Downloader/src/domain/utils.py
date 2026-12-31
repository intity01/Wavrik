"""Helper functions for media downloader."""

from __future__ import annotations


def percent(data: dict) -> float:
    """Extract download percentage from yt-dlp data."""
    raw = str(data.get("_percent_str", "0")).replace("%", "").strip()
    try:
        return float(raw)
    except ValueError:
        total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
        return (float(data.get("downloaded_bytes", 0)) / total * 100) if total else 0.0


_PROVIDER_CHANGED = ("error code: 152", "needs to be reloaded", "unable to extract")
_CHANGED = "This website changed and this version could not read it. Open Settings, check for updates, then try again."

# Told by Windows and not by the site. They name a file or a page, whose own words must not decide the cause.
_COMPUTER_CAUSES = (
    (("no space left", "disk full", "not enough space", "winerror 112", "errno 28]"),
     "There is not enough free disk space in the download folder."),
    (("winerror 32]", "being used by another process"), "Another program is using the file. Close it, then try again."),
    (("getaddrinfo", "failed to resolve", "name or service not known", "name resolution"),
     "The website could not be reached. Check your internet connection and the address."),
)

# Looked for in this order, after the causes above them in friendly_error.
_OTHER_CAUSES = (
    (("in your country", "in your location", "from your location", "geo restrict", "geo-restrict", "in your region"),
     "This item is not open to your country."),
    (("live event will begin", "premieres in", "has not started", "not yet started", "is upcoming"),
     "This item has not started yet. Try again when it is out."),
    (("video unavailable", "video is unavailable", "has been removed", "been deleted", "no longer available",
      "video is not available", "content is not available", "post is not available", "page is not available", "account has been terminated", "http error 404", "http error 410"),
     "This item was removed or is no longer available."),
    (("no video could be found", "there is no video", "no media found"), "This page has no clip or sound. It is not supported."),
    (("please report this issue on",), _CHANGED),
)


def _cause(lower: str, causes: tuple) -> str:
    return next((words for terms, words in causes if any(term in lower for term in terms)), "")


def friendly_error(message: str) -> str:
    """Convert technical error messages to user-friendly ones."""
    lower = message.lower()
    if words := _cause(lower, _COMPUTER_CAUSES):
        return words
    if "drm" in lower or "protected content" in lower:
        return "This item is DRM-protected and cannot be downloaded."
    if "unsupported url" in lower:
        return "This website or URL is not supported."
    if "not a bot" in lower:  # Also says "sign in", but the item is public; YouTube is limiting the network.
        return "YouTube is limiting this network right now. Wait a few hours, then try again."
    if any(term in lower for term in ("private", "login", "log in", "sign in", "members-only", "join this channel", "age restricted", "age-restricted")):
        return "This item may require login or cookies."
    if "429" in lower or "too many requests" in lower or "rate limit" in lower:
        return "This website is limiting requests. Wait a few minutes, then try again."
    if "403" in lower or "access denied" in lower or "forbidden" in lower:
        return "This website denied access. Check that the item is public or add valid cookies."
    if any(term in lower for term in _PROVIDER_CHANGED):
        return _CHANGED
    if words := _cause(lower, _OTHER_CAUSES):
        return words
    if "requested format" in lower or "no video formats" in lower:
        return "The selected format is unavailable. Choose another quality and try again."
    if "permission denied" in lower or "access is denied" in lower:
        return "The download folder cannot be written to. Choose another folder."
    if "ffmpeg" in lower:
        return "FFmpeg is missing or could not process this file."
    if any(term in lower for term in ("timed out", "timeout", "connection reset", "network is unreachable")):
        return "The network connection was interrupted. The partial download can be resumed by trying again."
    return "Download failed. Check the URL and your internet connection."
