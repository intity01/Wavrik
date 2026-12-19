"""Read cookies.txt and keep only what a supported site needs to know who is signed in."""

from __future__ import annotations

from urllib.parse import urlsplit

HEADER = "# Netscape HTTP Cookie File\n"
_HTTP_ONLY = "#HttpOnly_"
_FIELDS = 7

# Site: its own domains, and the cookies that exist only while somebody is signed in.
# google.com is left out on purpose: those cookies open the whole Google account.
SITES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "YouTube": (("youtube.com",), ("LOGIN_INFO", "SAPISID", "__Secure-3PAPISID")),
    "Facebook": (("facebook.com",), ("xs",)),
    "Instagram": (("instagram.com",), ("sessionid",)),
    "TikTok": (("tiktok.com",), ("sessionid", "sessionid_ss")),
    "X": (("x.com", "twitter.com"), ("auth_token",)),
    "Vimeo": (("vimeo.com",), ("vimeo",)),
    "Reddit": (("reddit.com",), ("reddit_session",)),
    "Twitch": (("twitch.tv",), ("auth-token",)),
    "SoundCloud": (("soundcloud.com",), ("oauth_token",)),
    "Bilibili": (("bilibili.com",), ("SESSDATA",)),
}


def _belongs(host: str, domains: tuple[str, ...]) -> bool:
    host = host.lower().lstrip(".")
    return any(host == domain or host.endswith("." + domain) for domain in domains)


def site_of(host: str) -> str:
    return next((site for site, (domains, _names) in SITES.items() if _belongs(host, domains)), "")


def site_of_url(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    return "YouTube" if host == "youtu.be" else "Facebook" if host == "fb.watch" else site_of(host)


def rows_by_site(text: str) -> dict[str, list[str]]:
    """Cookie lines of the sites that are signed in. Everything else in the file is dropped."""
    found: dict[str, list[str]] = {}
    signed_in = set()
    for line in text.lstrip("\ufeff\0").splitlines():
        cells = line.removeprefix(_HTTP_ONLY).split("\t")
        if len(cells) != _FIELDS or cells[0].startswith("#") or not cells[4].strip().isdigit():
            continue
        if not (site := site_of(cells[0])):
            continue
        found.setdefault(site, []).append(line)
        if cells[5] in SITES[site][1] and cells[6].strip():
            signed_in.add(site)
    return {site: rows for site, rows in found.items() if site in signed_in}


def expires(site: str, rows: list[str]) -> int:
    """When the sign-in ends, in seconds since 1970. 0 when the site does not say."""
    cells = [row.removeprefix(_HTTP_ONLY).split("\t") for row in rows]
    return max((int(one[4]) for one in cells if one[5] in SITES[site][1]), default=0)


def to_line(cookie) -> str:
    """One http.cookiejar cookie as a cookies.txt line."""
    flags = ("TRUE" if cookie.domain.startswith(".") else "FALSE", "TRUE" if cookie.secure else "FALSE")
    return "\t".join((cookie.domain, flags[0], cookie.path, flags[1], str(int(cookie.expires or 0)), cookie.name, cookie.value or ""))
