"""From pasted text to a checked link that is ready to download."""

from __future__ import annotations

from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtGui import QGuiApplication

from src.core.cookie_text import site_of_url
from src.domain.link_check import clean_link, describe_link, is_refused_scheme

from .inspector import Inspector, LinkMeta
from .link_state import Link, is_linkish, typed_note
from .note import Note
from .words import problem, problem_name, t

_DELAY_MS = 250


class LinkFlow(Note):
    start_asked = pyqtSignal(object)
    show_asked = pyqtSignal(object)
    searched = pyqtSignal(str)
    sign_in_asked = pyqtSignal()

    def __init__(self, inspector: Inspector, find_file, parent=None):
        super().__init__(parent)
        self.text = ""
        self.link: Link | None = None
        self.auto_start = False
        self._inspector, self._find = inspector, find_file
        self._delay = QTimer(self, singleShot=True, interval=_DELAY_MS)
        self._delay.timeout.connect(self._describe_typed)
        inspector.ready.connect(self._ready)
        inspector.failed.connect(self._failed)

    def idle(self) -> None:
        self._show(*(() if self.text or self.link else (t("idle"), "small", *self._sites)))

    def typed(self, text: str) -> None:
        self.text = text
        self._delay.stop()
        self.searched.emit("" if is_linkish(text) else text)
        if is_linkish(text):
            self._show(t("link.checking"), "small")
            self._delay.start()
        else:
            self.idle()

    def offer(self, use) -> None:
        """Suggest a link that was copied in another app."""
        self._show(t("link.copied"), "small", t("link.use"), use)

    def _describe_typed(self) -> None:
        if not self.link:
            text, role, with_sites = typed_note(self.text)
            self._show(text, role, *(self._sites if with_sites else ()))

    def paste(self) -> None:
        text = QGuiApplication.clipboard().text()
        self.take(text) if is_linkish(text) else self._show(t("link.empty"), "small", *self._sites)

    def take(self, raw: str) -> None:
        """Turn a full link into a chip and start reading it."""
        self._delay.stop()
        self._drop_link()
        url = clean_link(raw)
        self.text = url or raw.strip()
        self.searched.emit("")
        if not url:
            self._show(t("link.scheme" if is_refused_scheme(raw) else "link.partial.paste"), "bad")
            return
        self._read(url, describe_link(url))

    def _read(self, url: str, info) -> None:
        self.link = link = Link(url, info.site, duplicate=self._find(url))
        if info.locked:
            link.state, link.error = "no", t("link.locked", site=info.site)
            self._show(link.error, "bad", *self._sites)
            return
        if known := self._inspector.get(url):
            link.state, link.meta = "ok", known
        else:
            self._inspector.read(url)
        if link.duplicate:
            self._show(t("link.duplicate"), "warn", t("link.show"), lambda: self.show_asked.emit(link.duplicate))
            return
        self._show()
        if self.auto_start and info.known:
            self.go()

    def go(self) -> None:
        """The main button."""
        link = self.link
        if link and link.state != "no":
            self.link, self.text = None, ""
            self.idle()
            self.start_asked.emit(link)
        elif link or (self.text.strip() and not is_linkish(self.text)):
            self.clear()
        elif self.text.strip():
            self.take(self.text)
        else:
            self.paste()

    def clear(self) -> None:
        self._delay.stop()
        self._drop_link()
        self.text = ""
        self.searched.emit("")
        self.idle()

    def edit(self) -> None:
        self.text = self.link.url if self.link else self.text
        self._drop_link()
        self._show()

    def _drop_link(self) -> None:
        if self.link and self.link.state == "chk":
            self._inspector.cancel(self.link.url)
        self.link = None

    def _ready(self, url: str, meta: LinkMeta) -> None:
        if self.link and self.link.url == url:
            self.link.state, self.link.meta = "ok", meta
            self.redrawn.emit()

    def _failed(self, url: str, message: str) -> None:
        if not self.link or self.link.url != url:
            return
        self.link.state, self.link.error, self.link.problem = "no", problem(message), problem_name(message)
        steps = {"none": self._sites, "login": (t("sign.in"), self.sign_in_asked.emit)}
        again = t("link.recheck"), lambda: self.take(url)
        self._show(self.link.error, "bad", *(steps.get(self.link.problem, again)))

    def signed_in(self, sites) -> None:
        """Read the link again when its site has just been signed in to."""
        if self.link and self.link.problem == "login" and site_of_url(self.link.url) in sites:
            self.take(self.link.url)
