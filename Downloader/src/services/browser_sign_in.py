"""Read site sign-ins from Firefox. Chrome and Edge tie theirs to the browser, so other apps cannot read them."""

from __future__ import annotations

from src.core import cookie_text


def from_firefox(profile: str | None = None) -> str:
    """cookies.txt text with supported sites only. Raises FileNotFoundError without a Firefox profile."""
    from yt_dlp.cookies import extract_cookies_from_browser

    jar = extract_cookies_from_browser("firefox", profile)
    lines = [cookie_text.to_line(cookie) for cookie in jar if cookie_text.site_of(cookie.domain)]
    return cookie_text.HEADER + "\n".join(lines)
