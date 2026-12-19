"""What is known about the text in the field, and the words that go with it."""

from __future__ import annotations

from dataclasses import dataclass

from src.domain.link_check import clean_link, describe_link, is_partial_link, short_link

from .inspector import LinkMeta
from .items import FileItem
from .words import t


@dataclass
class Link:
    """`state` is chk, ok or no."""

    url: str
    site: str
    state: str = "chk"
    meta: LinkMeta | None = None
    error: str = ""
    problem: str = ""
    duplicate: FileItem | None = None

    def parts(self) -> tuple[str, str, str]:
        return self.url, self.site, short_link(self.url)


def is_linkish(text: str) -> bool:
    """True for a link and for the start of one; other text is a search."""
    return bool(clean_link(text)) or is_partial_link(text)


def typed_note(text: str) -> tuple[str, str, bool]:
    """Message, its role, and whether to offer the list of sites."""
    url = clean_link(text)
    if not url:
        return t("link.partial"), "bad", False
    info = describe_link(url)
    if info.locked:
        return t("link.locked", site=info.site), "bad", True
    return t("link.known", site=info.site) if info.known else t("link.unknown"), "small", False


def go_words(link: Link | None, text: str) -> tuple[str, bool]:
    """Words for the main button, and whether it is the filled one."""
    if link and link.state == "no":
        return t("go.clear"), False
    if link:
        many = link.meta and link.meta.count
        return t("go.again" if link.duplicate else "go.all" if many else "go.load"), True
    if not text.strip():
        return t("go.paste"), True
    return (t("go.check"), True) if is_linkish(text) else (t("go.clear"), False)
