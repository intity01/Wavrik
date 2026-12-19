"""Decide what a pasted text is before anything touches the network."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, unquote, urlsplit

from src.core.parser import normalizeUrl

from .native_downloader import native_kind
from .site_match import has_reader
from .site_names import KNOWN_SITES, LOCKED_SITES, match_site

_SCHEME = re.compile(r"^[a-z][\w+.-]*:", re.IGNORECASE)
_BARE = re.compile(r"^[\w-]+(\.[\w-]+)+/\S+$")
_LINKISH = re.compile(r"^(https?:|www\.|file:|javascript:|data:|ftp:|blob:)", re.IGNORECASE)
_REFUSED = re.compile(r"^(file|javascript|data|ftp|blob):", re.IGNORECASE)
_MAX_HOST, _MAX_TAIL = 24, 16


@dataclass(frozen=True)
class LinkInfo:
    """`site` is a display name, or the host when the site has no name here."""

    url: str
    site: str
    known: bool = False
    direct: bool = False
    locked: bool = False


def clean_link(text: str) -> str:
    """Return a full, safe web address, or an empty string."""
    value = text.strip()
    if not value or re.search(r"\s", value):
        return ""
    if not _SCHEME.match(value):
        value = f"https://{value}" if _BARE.match(value) else ""
    url = normalizeUrl(value) if value else ""
    if not url:
        return ""
    parts = urlsplit(url)
    if "." not in (parts.hostname or "") or (parts.path in {"", "/"} and not parts.query):
        return ""
    return url


def is_partial_link(text: str) -> bool:
    """True for text that was meant as a link but cannot be used yet."""
    return bool(_LINKISH.match(text.strip())) and not clean_link(text)


def is_refused_scheme(text: str) -> bool:
    return bool(_REFUSED.match(text.strip()))


def describe_link(url: str) -> LinkInfo:
    host = (urlsplit(url).hostname or "").lower()
    if locked := match_site(host, LOCKED_SITES):
        return LinkInfo(url, locked, known=True, locked=True)
    if native_kind(url):
        return LinkInfo(url, _plain_host(host), known=True, direct=True)
    if name := match_site(host, KNOWN_SITES):
        return LinkInfo(url, name, known=True)
    return LinkInfo(url, _plain_host(host), known=has_reader(url))


def short_link(url: str) -> str:
    """Shorten for display and keep the part that tells two links apart."""
    parts = urlsplit(url)
    host = _plain_host(parts.hostname or "")
    host = f"…{host[-(_MAX_HOST - 1):]}" if len(host) > _MAX_HOST else host
    steps = [step for step in parts.path.split("/") if step]
    query = parse_qs(parts.query)
    key = next((query[name][0] for name in ("v", "list") if query.get(name)), "")
    tail = unquote(key or (steps[-1] if steps else ""))
    if not tail:
        return host
    gap = "/…/" if key or len(steps) > 1 else "/"
    return host + gap + (f"{tail[:_MAX_TAIL - 5]}…{tail[-4:]}" if len(tail) > _MAX_TAIL else tail)


def _plain_host(host: str) -> str:
    return re.sub(r"^(www|m)\.", "", host.lower())
