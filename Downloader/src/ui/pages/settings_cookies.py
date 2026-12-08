"""Settings card for optional sign-in cookies (browser profile or cookies.txt)."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import QFileDialog, QFrame, QLabel

from src.domain.yt_cookies import COOKIE_BROWSERS, cookie_source
from src.ui.components.controls import ComboBox, PushButton
from src.ui.i18n import tr

from .settings_view import settings_card, settings_row

_SOURCES = ("off", *COOKIE_BROWSERS, "file")


def build_cookie_card(page) -> QFrame:
    card, layout, page.cookieHeading = settings_card("Sign-in Cookies (optional)")
    page.cookieHint = QLabel(objectName="MutedText")
    page.cookieHint.setWordWrap(True)
    page.cookieCombo = ComboBox()
    page.cookieCombo.setMaximumWidth(240)
    for source in _SOURCES:
        page.cookieCombo.addItem(source, source)
    page.cookieCombo.setCurrentIndex(max(0, page.cookieCombo.findData(cookie_source(page._cfg))))
    page.cookieCombo.currentIndexChanged.connect(lambda: _save_source(page))
    page.cookieFileBtn = PushButton("Choose cookies.txt")
    page.cookieFileBtn.clicked.connect(lambda: _choose_file(page))
    page.cookieFileLabel = QLabel(objectName="MutedText")
    page.cookieFileLabel.setWordWrap(True)
    row_src, page.lblCookieSource = settings_row("Use cookies from", page.cookieCombo)
    row_file, page.lblCookieFile = settings_row("Cookie file", page.cookieFileBtn)
    layout.addWidget(page.cookieHint)
    layout.addLayout(row_src)
    layout.addLayout(row_file)
    layout.addWidget(page.cookieFileLabel)
    set_cookie_language(page, page._cfg.get("language", "th"))
    return card


def set_cookie_language(page, lang: str) -> None:
    page.cookieHeading.setText(tr("set.cookie_heading", lang))
    page.cookieHint.setText(tr("set.cookie_hint", lang))
    page.lblCookieSource.setText(tr("set.cookie_source", lang))
    page.lblCookieFile.setText(tr("set.cookie_file", lang))
    page.cookieFileBtn.setText(tr("set.cookie_choose", lang))
    for i in range(page.cookieCombo.count()):
        page.cookieCombo.setItemText(i, tr(f"set.cookie_src_{page.cookieCombo.itemData(i)}", lang))
    _refresh_file_row(page, lang)


def _save_source(page) -> None:
    page._save("cookieSource", str(page.cookieCombo.currentData() or "off"))
    _refresh_file_row(page, page._cfg.get("language", "th"))


def _choose_file(page) -> None:
    current = page._cfg.get("cookieFile", "") or str(Path.home())
    path, _ = QFileDialog.getOpenFileName(page, "cookies.txt", current, "Cookies (*.txt);;All files (*)")
    if path:
        page._save("cookieFile", path)
        _refresh_file_row(page, page._cfg.get("language", "th"))


def _refresh_file_row(page, lang: str) -> None:
    is_file = page.cookieCombo.currentData() == "file"
    page.cookieFileBtn.setVisible(is_file)
    page.lblCookieFile.setVisible(is_file)
    page.cookieFileLabel.setVisible(is_file)
    path = page._cfg.get("cookieFile", "")
    page.cookieFileLabel.setText(path if path else tr("set.cookie_no_file", lang))
