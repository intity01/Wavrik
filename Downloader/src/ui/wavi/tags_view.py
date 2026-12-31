"""Panel view that changes the name, artist and cover picture kept inside a sound file."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

from src.services.audio_tagger import COVER_EXTS, AudioMetadata

from .controls import Section
from .items import FileItem
from .widgets import Picture, button, label
from .words import t

FIELDS = ("title", "artist", "album")
MORE = ("date", "track", "genre")


class TagsView(QWidget):
    save_asked = pyqtSignal(object)

    def __init__(self, item: FileItem):
        super().__init__()
        self._file, self._path, self._cover, self._comment = item.path, Path(item.path), "", ""
        self._read: AudioMetadata | None = None
        self.edits: dict[str, QLineEdit] = {}
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(6)
        column.addLayout(self._picture_row(item.thumb))
        for name in FIELDS:
            self._field(column, name)
        column.addSpacing(6)
        more = Section(t("tags.more"))
        for name in MORE:
            self._field(more.rows, name)
        column.addWidget(more)
        self.status = label(t("tags.reading"), "small", wrap=True)
        self.save = button(t("tags.save"), "primary", self._save)
        self.footer = QWidget()  # The message sits right above Save, where the eye is after a click.
        foot = QVBoxLayout(self.footer)
        foot.setContentsMargins(0, 0, 0, 0)
        foot.addWidget(self.status)
        foot.addWidget(self.save)

    def _picture_row(self, thumb: str) -> QHBoxLayout:
        self.picture = Picture(96, 96)
        self.picture.show_picture(thumb, "note", "")
        self.picture.setAccessibleName(t("tags.cover"))
        column = QVBoxLayout()
        if self._path.suffix.lower() in COVER_EXTS:
            column.addWidget(button(t("tags.change"), "secondary", self._choose_picture))
        else:  # A button that looks usable but is not would only puzzle; say why instead.
            column.addWidget(label(t("tags.nocover", kind=self._path.suffix.lstrip(".").upper()), "small", wrap=True))
        column.addStretch(1)
        row = QHBoxLayout()
        row.setSpacing(12)
        row.addWidget(self.picture)
        row.addLayout(column, 1)
        return row

    def _field(self, column, name: str) -> None:
        words = t(f"tags.{name}")
        edit = QLineEdit()
        edit.setAccessibleName(words)
        column.addWidget(label(words, "small"))
        column.addWidget(edit)
        self.edits[name] = edit

    def show_read(self, path: str, values: AudioMetadata) -> None:
        if path == self._file:
            self.show_tags(values)

    def show_tags(self, values: AudioMetadata | None) -> None:
        """What the file holds now; None when it could not be read. Nothing typed meanwhile is replaced."""
        self._read = values
        self._comment = values.comment if values else ""  # Not shown, but kept as it is.
        for name, edit in self.edits.items():
            if values and not edit.text():
                edit.setText(getattr(values, name))
        self.status.setText("" if values else t("tags.fail.load"))
        self.status.setVisible(not values)

    def show_failed(self) -> None:
        self.status.setText(t("tags.fail.save"))
        self.status.setProperty("role", "bad")
        self.status.style().polish(self.status)
        self.status.show()
        self.save.setEnabled(True)

    def _choose_picture(self) -> None:
        kinds = f"{t('tags.pictures')} (*.jpg *.jpeg *.png)"
        path = QFileDialog.getOpenFileName(self.window(), t("tags.pick"), str(self._path.parent), kinds)[0]
        if path:
            self._cover = path
            self.picture.show_picture(path, "note", "")

    def _save(self) -> None:
        self.save.setEnabled(False)
        self.status.setText(t("tags.saving"))
        self.status.show()
        values = {name: edit.text().strip() for name, edit in self.edits.items()}
        cleared = tuple(name for name, text in values.items() if self._read and getattr(self._read, name) and not text)
        self.save_asked.emit(AudioMetadata(**values, comment=self._comment, cover_path=self._cover, cleared=cleared))
