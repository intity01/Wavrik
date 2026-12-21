"""Shows the link flow in the field, the line under it and the card, and opens their menus."""

from __future__ import annotations

from PyQt6.QtCore import QObject, QPoint, QUrl
from PyQt6.QtGui import QDesktopServices, QImage
from PyQt6.QtWidgets import QMenu

from src.services.cover_files import cover_path

from .link_state import go_words, is_linkish
from .words import t


class LinkView(QObject):
    def __init__(self, window):
        super().__init__(window)
        self._window, self._cover_title = window, ""
        self.flow, self.bar, self.card = window.flow, window.bar, window.card
        self._connect()

    def _connect(self) -> None:
        flow, bar, control = self.flow, self.bar, self._window.control
        flow.redrawn.connect(self.redraw)
        flow.sites_asked.connect(control.open_sites)
        control.changed.connect(self.redraw)
        bar.typed.connect(flow.typed)
        bar.entered.connect(self._enter)
        bar.went.connect(self._go)
        bar.format_picked.connect(self._pick_format)
        bar.settings_asked.connect(control.toggle_settings)
        bar.chip.asked.connect(self._chip_menu)
        bar.chip.cleared.connect(self.clear)
        self.card.menu_asked.connect(self._card_menu)
        self._window.thumbs.ready.connect(self._picture)
        self._window.thumbs.original.connect(self._save_cover)

    def redraw(self) -> None:
        flow, link = self.flow, self.flow.link
        self._window.message.say(*(flow.message or ("",)))
        shown = bool(link) and link.state != "no"
        if link:
            self.bar.show_link(link.url, link.site, link.state)
        else:
            self.bar.show_text(flow.text)
        if shown:
            self.card.show_link(link.site, link.meta, self._window.thumbs.path(link.url), self.bar.format_key)
        self.card.setVisible(shown)
        words, main = go_words(link, flow.text)
        control = self._window.control
        has_own = bool(control.view and getattr(control.widget, "footer", None))  # One main button on screen.
        self.bar.set_go(words, main and not has_own)

    def take(self, text: str) -> None:
        """Use a pasted, dropped or suggested link."""
        self.flow.take(text)
        self._focus()

    def paste(self, text: str) -> None:
        """Ctrl+V: a link is checked at once, other text goes into the field."""
        if is_linkish(text):
            self.take(text)
        elif not self.flow.link:
            self.bar.input.setFocus()
            self.bar.input.insert(text.strip())
            self.flow.typed(self.bar.input.text())

    def clear(self) -> None:
        self.flow.clear()
        self.bar.input.setFocus()

    def _enter(self) -> None:
        if is_linkish(self.flow.text):
            self.take(self.flow.text)
        elif self.flow.text.strip() and self._window.model.shown:
            self._window.files.focus_item(self._window.model.shown[0])

    def _go(self) -> None:
        self.flow.go()
        self._focus()

    def _focus(self) -> None:
        (self.bar.go if self.flow.link else self.bar.input).setFocus()

    def _pick_format(self, key: str) -> None:
        self._window.config.update(fileType=key)
        self.bar.set_format(key)
        self.redraw()

    def _picture(self, url: str) -> None:
        if self.flow.link and self.flow.link.url == url:
            self.redraw()

    def _chip_menu(self) -> None:
        menu, url = QMenu(self._window), self.flow.link.url
        menu.addAction(url).setEnabled(False)
        menu.addAction(t("copy"), lambda: self._window.actions.copy(url))
        menu.addAction(t("edit"), self._edit)
        menu.exec(self.bar.chip.url.mapToGlobal(self.bar.chip.url.rect().bottomLeft()))

    def _edit(self) -> None:
        self.flow.edit()
        self.bar.input.setFocus()
        self.bar.input.selectAll()

    def _card_menu(self, point: QPoint) -> None:
        link = self.flow.link
        menu = QMenu(self._window)
        if link.meta and link.meta.image:
            menu.addAction(t("card.cover"), lambda: self._ask_cover(link))
        menu.addAction(t("card.browser"), lambda: QDesktopServices.openUrl(QUrl(link.url)))
        menu.addAction(t("copy"), lambda: self._window.actions.copy(link.url))
        menu.exec(point)

    def _ask_cover(self, link) -> None:
        self._cover_title = link.meta.title
        self._window.thumbs.fetch_original(link.url, link.meta.image)

    def _save_cover(self, image: QImage) -> None:
        try:
            path = cover_path(self._window.config, self._cover_title)
            saved = not image.isNull() and image.convertToFormat(QImage.Format.Format_RGB32).save(str(path), "JPG", 95)
        except (OSError, ValueError):
            saved = False
        if saved:
            self._window.toast.say(t("cover.saved"), t("row.folder"), lambda: self._window.actions.show_in_folder(str(path)))
        else:
            self._window.toast.say(t("cover.failed"))
