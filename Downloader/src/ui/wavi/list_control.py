"""Keeps the list in step with downloads, sound tools and the side panel."""

from __future__ import annotations

from PyQt6.QtCore import QObject

from src.services import history_edits

from . import formats, voice
from .choosing import Choosing
from .items import FileItem, from_history
from .pictures import Pictures
from .take_back import TakeBack
from .words import t

_LIMIT = 1000


class ListControl(QObject):
    def __init__(self, window, history):
        super().__init__(window)
        self._window, self._history = window, history
        self.take_back = TakeBack(window.downloads, window.model, history)
        self._model, self._files = window.model, window.files
        window.downloads.is_listed = lambda item: item in self._model.items
        items = from_history(history_edits.newest(history, _LIMIT))
        history_edits.drop_others(history, _LIMIT, [item.entry for item in items])
        for item in items:
            item.thumb = window.thumbs.path(item.url) or item.thumb
        self._pictures = Pictures(self._files, window.thumbs, window.inspector)
        self._connect()
        self._model.set_items(items)

    def _connect(self) -> None:
        w = self._window
        self._model.modelReset.connect(self.show_page)
        w.flow.start_asked.connect(self._start)
        w.flow.show_asked.connect(self._go_to)
        w.flow.searched.connect(self._model.set_query)
        w.empty.sites_asked.connect(w.control.open_sites)
        w.empty.all_asked.connect(w.links.clear)
        w.files.picked.connect(w.control.toggle_file)
        w.files.launched.connect(w.actions.launch)
        w.files.acted.connect(w.actions.act)
        w.files.left_top.connect(lambda: w.bar.input.setFocus())
        w.bar.left_down.connect(lambda: self._files.focus_item() if self._model.shown else None)
        w.actions.opened.connect(w.control.open_file)
        w.actions.released.connect(w.control.release)
        w.control.changed.connect(self._mark_open)
        w.panel.closed.connect(self._leave_panel)
        w.control.told.connect(self._told)
        self.choosing = Choosing(w, self._model, self._add)
        w.thumbs.ready.connect(self._picture)
        w.reader.done.connect(lambda item, _found: self._model.changed(item))
        for source in (w.downloads, w.tools):
            source.changed.connect(self._model.changed)
            source.expanded.connect(self._expand)
            source.finished.connect(self._finished)

    def show_page(self) -> None:
        w, empty = self._window, not self._model.shown
        w.empty.show_reason(bool(self._model.items))
        w.pages.setCurrentWidget(w.empty if empty else w.files)

    def _mark_open(self) -> None:
        self._files.set_marked(self._window.control.marked())
        self._model.set_marked(self._files.marked)

    def _leave_panel(self) -> None:
        """The button that closed the panel is gone, so the focus needs a new place."""
        if self._model.shown:
            by_key = self._files.keyboard
            self._files.focus_item()
            self._files.keyboard = by_key
        else:
            self._window.bar.gear.setFocus()

    def _start(self, link) -> None:
        w = self._window
        rows = w.downloads.create((link.url, link.site, link.parts()[2]), link.meta, w.bar.format_key)
        self._add(rows)
        if link.meta:
            self._ask_pictures(link.meta)
        for row in rows:
            w.downloads.start(row)
        words = t("toast.many", n=len(rows)) if len(rows) > 1 else t("toast.start", format=formats.short_name(rows[0].preset))
        self.take_back.rows = rows
        w.toast.say(words, t("cancel"), self.take_back.run)

    def _add(self, rows: list[FileItem]) -> None:
        for row in rows:
            row.thumb = row.thumb or self._window.thumbs.path(row.url)
        self._model.add(rows)
        self._files.scrollToTop()

    def _ask_pictures(self, meta) -> None:
        for entry in meta.entries:
            self._window.thumbs.fetch(str(entry.get("url") or ""), str(entry.get("thumbnail") or ""))

    def _expand(self, item: FileItem, rows: list[FileItem]) -> None:
        if item not in self._model.items:
            return
        for row in rows:
            row.thumb = row.thumb or self._window.thumbs.path(row.url)
        self._model.replace(item, rows)
        self.take_back.replaced(item, rows)

    def _finished(self, item: FileItem) -> None:
        if item not in self._model.items:
            history_edits.remove(self._history, item.entry)  # It was taken off the list while it was stopping.
            return
        if item.state == "ok":
            self._pictures.after_download(item)
            self._window.reader.read(item)
            self._window.toast.say(t("toast.done", title=item.title), t("open"), lambda: self._go_to(item), done=True)
        elif item.state == "fail":
            voice.say(self._files, f"{item.title}, {item.detail()}")

    def _go_to(self, item: FileItem) -> None:
        self._window.flow.clear()
        self._files.focus_item(item)
        self._files.scrollTo(self._model.index_of(item))
        self._window.control.open_file(item)

    def _told(self, words: str, item: FileItem) -> None:
        """A file's name or picture changed in the panel."""
        self._model.changed(item)
        self._window.toast.say(words)

    def _picture(self, url: str) -> None:
        path = self._window.thumbs.path(url)
        for item in self._model.items:
            if item.url == url:
                item.thumb = path
                self._model.changed(item)
