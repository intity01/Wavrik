"""What a pasted link holds, shown before the download starts."""

from __future__ import annotations

from PyQt6.QtCore import QPoint, QSize, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from src.ui.theme.paint import colors, icon

from . import formats, voice
from .inspector import LinkMeta
from .widgets import LineLabel, Picture, icon_button, set_icon
from .words import clock, t

_NARROW = 680


class PreviewCard(QWidget):
    menu_asked = pyqtSignal(QPoint)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._said = ""
        frame = QFrame()
        frame.setObjectName("PreviewCard")
        self.picture = Picture(128, 72)
        self.title = LineLabel("strong")
        self.site_icon = QLabel()
        self.site = LineLabel("small")
        self.kind = LineLabel("small")
        self.more = icon_button("more", t("card.menu"), self._ask)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(24, 0, 16, 16)
        outer.addWidget(frame)
        row = QHBoxLayout(frame)
        row.setContentsMargins(12, 12, 12, 12)
        row.setSpacing(16)
        row.addWidget(self.picture)
        row.addLayout(self._texts(), 1)
        row.addWidget(self.more)

    def _texts(self) -> QVBoxLayout:
        source = QHBoxLayout()
        source.setSpacing(8)
        source.addWidget(self.site_icon)
        source.addWidget(self.site, 1)
        texts = QVBoxLayout()
        texts.setSpacing(4)
        texts.addStretch(1)
        texts.addWidget(self.title)
        texts.addLayout(source)
        texts.addWidget(self.kind)
        texts.addStretch(1)
        return texts

    def show_link(self, site: str, meta: LinkMeta | None, thumb: str, preset: str) -> None:
        self.site_icon.setPixmap(icon(site, colors()["text_muted"], 14).pixmap(QSize(14, 14), self.devicePixelRatioF()))
        self.title.setText(meta.title if meta else site)
        self.site.setText(" · ".join(part for part in ((site, meta.by) if meta else (site,)) if part))
        self.kind.setText(describe(meta, preset))
        self.more.setVisible(meta is not None)
        set_icon(self.more, "more", t("card.menu"))
        if not meta:
            self._said = ""
            self.picture.show_picture("", "", "")
            return
        words = f"{meta.title}, {self.kind.text()}"
        if words != self._said:  # The card is drawn again when its picture arrives.
            self._said = words
            voice.say(self, words)
        badge = t("card.items", n=meta.count) if meta.count else clock(meta.duration) if meta.duration else ""
        self.picture.show_picture(thumb, "stack" if meta.count else "note" if meta.sound else "film", badge)

    def _ask(self) -> None:
        self.menu_asked.emit(self.more.mapToGlobal(self.more.rect().bottomLeft()))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.picture.setFixedSize(*((96, 54) if self.width() < _NARROW else (128, 72)))


def describe(meta: LinkMeta | None, preset: str) -> str:
    """The last line of the card: what the download will give."""
    if meta is None:
        return t("card.wait")
    if meta.count:
        if len(meta.entries) < meta.count:
            return t("card.list.part", n=meta.count, part=len(meta.entries))
        return t("card.list", n=meta.count)
    if meta.sound:
        return t("card.sound") if formats.is_sound(preset) else t("card.sound.only")
    return t("card.clip", h=meta.height) if meta.height else t("card.clip.plain")
