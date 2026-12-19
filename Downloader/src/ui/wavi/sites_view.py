"""Panel view: which sites work, which do not, and what files come out."""

from __future__ import annotations

from PyQt6.QtCore import QRectF, QSize, Qt
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from src.domain.link_check import clean_link, describe_link
from src.domain.site_names import KNOWN_SITES, LOCKED_SITES, LOGIN_SITES, search_sites
from src.ui.theme.paint import colors, draw_icon

from .widgets import button, label
from .words import t

_FIRST = 8


class SiteIcon(QWidget):
    def __init__(self, site: str):
        super().__init__()
        self._site = site
        self.setFixedSize(QSize(16, 16))

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        draw_icon(painter, self._site, QRectF(self.rect()), colors()["text"])


class SitesView(QWidget):
    def __init__(self):
        super().__init__()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(8)
        self.find = QLineEdit()
        self.find.setPlaceholderText(t("sites.example"))
        self.find.textChanged.connect(self._search)
        name = label(t("sites.find"))
        name.setBuddy(self.find)
        self.answer = label("", "small", wrap=True)
        self.answer.hide()
        for widget in (name, self.find, self.answer):
            column.addWidget(widget)
        open_sites = [site for site, _ in KNOWN_SITES if site not in LOGIN_SITES]
        self.more = _site_grid(open_sites[_FIRST:])
        self.more.hide()
        self.more_button = button(t("sites.more"), "link", self._show_more)
        _heading(column, "sites.ok")
        column.addWidget(_site_grid(open_sites[:_FIRST]))
        column.addWidget(self.more_button, 0, Qt.AlignmentFlag.AlignLeft)
        column.addWidget(self.more)
        column.addWidget(label(t("sites.others"), "small", wrap=True))
        _heading(column, "sites.login")
        column.addWidget(_site_grid(list(LOGIN_SITES)))
        _heading(column, "sites.no")
        column.addWidget(label(t("sites.no.text"), wrap=True))
        _heading(column, "sites.files")
        for title, text in (
            ("sites.sound", "MP3, M4A, WAV, FLAC, OGG, OPUS"), ("sites.clip", t("sites.clip.text")),
            ("sites.set", t("sites.set.text")), ("sites.not", t("sites.not.text")),
        ):
            column.addWidget(label(t(title), "small"))
            column.addWidget(label(text, wrap=True))

    def _show_more(self) -> None:
        self.more.show()
        self.more_button.hide()

    def _search(self, text: str) -> None:
        self.answer.setText(find_site(text))
        self.answer.setVisible(bool(self.answer.text()))


def find_site(text: str) -> str:
    """The answer to "does this site work?" for a name or a link."""
    if not text.strip():
        return ""
    if url := clean_link(text):
        info = describe_link(url)
        if info.locked or info.known:
            return t("sites.locked" if info.locked else "sites.works", site=info.site)
        return t("sites.unknown")
    if site := search_sites(text, LOCKED_SITES):
        return t("sites.locked", site=site)
    site = search_sites(text, KNOWN_SITES)
    return t("sites.works", site=site) if site else t("sites.unknown")


def _heading(column: QVBoxLayout, key: str) -> None:
    column.addSpacing(8)
    column.addWidget(label(t(key), "strong", wrap=True))


def _site_grid(sites: list[str]) -> QWidget:
    """Two columns, read down the page."""
    holder = QWidget()
    grid = QGridLayout(holder)
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setSpacing(8)
    for number, site in enumerate(sites):
        cell = QHBoxLayout()
        cell.setSpacing(8)
        cell.addWidget(SiteIcon(site))
        name: QLabel = label(site)
        cell.addWidget(name, 1)
        grid.addLayout(cell, number // 2, number % 2)
    grid.setColumnStretch(0, 1)
    grid.setColumnStretch(1, 1)
    return holder
