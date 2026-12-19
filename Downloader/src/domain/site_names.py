"""Sites the app can name at a glance, and services whose files are locked."""

from __future__ import annotations

Site = tuple[str, tuple[str, ...]]

KNOWN_SITES: tuple[Site, ...] = (
    ("YouTube", ("youtube.com", "youtu.be")), ("Facebook", ("facebook.com", "fb.watch")),
    ("Instagram", ("instagram.com",)), ("TikTok", ("tiktok.com",)), ("X", ("x.com", "twitter.com")),
    ("SoundCloud", ("soundcloud.com",)), ("Bandcamp", ("bandcamp.com",)), ("Twitch", ("twitch.tv",)),
    ("Dailymotion", ("dailymotion.com",)), ("Bilibili", ("bilibili.com",)), ("Niconico", ("nicovideo.jp",)),
    ("Mixcloud", ("mixcloud.com",)), ("Pinterest", ("pinterest.com",)), ("Tumblr", ("tumblr.com",)),
    ("VK", ("vk.com",)), ("Google Drive", ("drive.google.com",)), ("Internet Archive", ("archive.org",)),
    ("Streamable", ("streamable.com",)), ("Vimeo", ("vimeo.com",)), ("Reddit", ("reddit.com",)),
)
# Public items work; many others ask for an account.
LOGIN_SITES = ("Vimeo", "Reddit")
LOCKED_SITES: tuple[Site, ...] = (
    ("Spotify", ("open.spotify.com",)), ("Disney+", ("disneyplus.com",)), ("Prime Video", ("primevideo.com",)),
    ("Apple TV", ("tv.apple.com",)), ("Crunchyroll", ("crunchyroll.com",)), ("Deezer", ("deezer.com",)),
)


def match_site(host: str, table: tuple[Site, ...]) -> str:
    host = host.lower()
    for name, domains in table:
        if any(host == domain or host.endswith(f".{domain}") for domain in domains):
            return name
    return ""


def search_sites(text: str, table: tuple[Site, ...]) -> str:
    """Find a site by part of its name or by its address."""
    needle = text.strip().lower()
    if not needle:
        return ""
    by_name = next((name for name, _ in table if needle in name.lower()), "")
    return by_name or match_site(needle, table)
