"""Build the software update settings card."""

from __future__ import annotations

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout

from src.ui.i18n import tr

from .controls import ProgressBar, PushButton, ToggleButton


def build(card) -> None:
    layout = QVBoxLayout(card)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(10)
    card.title = QLabel("Software updates", objectName="SectionTitle")
    card.current = QLabel(f"Installed version: {card._controller.manager.getCurrentVersion()}", objectName="MutedText")
    configured = card._controller.manager.isConfigured
    card.statusLabel = QLabel("", objectName="MutedText", wordWrap=True)
    card.startupCheck = ToggleButton("Check for updates automatically")
    card.startupCheck.setChecked(card._controller.config.get("autoCheckUpdates", True))
    card.startupCheck.toggled.connect(card._save_automatic_check)
    card.startupCheck.setEnabled(configured)
    card.progressBar = ProgressBar()
    card.progressBar.setTextVisible(False)
    card.amountLabel = QLabel("", objectName="MonoValue")
    layout.addWidget(card.title)
    layout.addWidget(card.current)
    layout.addWidget(card.statusLabel)
    pref_row, card.lblPref = _preference_row("Check for updates automatically", card.startupCheck)
    layout.addLayout(pref_row)
    layout.addWidget(card.amountLabel)
    layout.addWidget(card.progressBar)
    layout.addLayout(_buttons(card))


def _buttons(card) -> QVBoxLayout:
    rows = QVBoxLayout()
    primary = QHBoxLayout()
    secondary = QHBoxLayout()
    card.checkButton = PushButton("Check now")
    card.releaseButton = PushButton("Open release")
    card.downloadButton = PushButton("Download verified package")
    card.cancelButton = PushButton("Cancel")
    card.folderButton = PushButton("Open download folder")
    card.checkButton.clicked.connect(lambda: card._controller.check())
    card.releaseButton.clicked.connect(card._controller.open_release)
    card.downloadButton.clicked.connect(card._confirm_download)
    card.folderButton.clicked.connect(card._controller.open_folder)
    card.cancelButton.clicked.connect(card._controller.cancel)
    primary.addWidget(card.checkButton)
    primary.addWidget(card.releaseButton)
    primary.addStretch(1)
    secondary.addWidget(card.downloadButton)
    secondary.addWidget(card.cancelButton)
    secondary.addWidget(card.folderButton)
    secondary.addStretch(1)
    rows.addLayout(primary)
    rows.addLayout(secondary)
    return rows


def _preference_row(label: str, control) -> tuple[QHBoxLayout, QLabel]:
    row = QHBoxLayout()
    text = QLabel(label)
    row.addWidget(text, 1)
    row.addWidget(control)
    return row, text


def set_language(card, lang: str) -> None:
    card.title.setText(tr("set.software_updates", lang))
    card.current.setText(tr("set.installed_version", lang).replace("{version}", card._controller.manager.getCurrentVersion()))
    card.lblPref.setText(tr("set.startup_check", lang))
    card.checkButton.setText(tr("set.check_now", lang))
    card.releaseButton.setText(tr("set.open_release", lang))
    card.downloadButton.setText(tr("set.download_verified", lang))
    card.cancelButton.setText(tr("upd.cancel", lang))
    card.folderButton.setText(tr("set.open_download_folder", lang))
