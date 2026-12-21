"""Messages that appear away from the focus are also spoken by a screen reader, when one is on."""

from __future__ import annotations

from PyQt6.QtWidgets import QWidget

from src.core.screen_reader import speak


def say(source: QWidget, text: str) -> None:
    window = source.window()
    if text and window.isVisible():
        speak(int(window.winId()), text)
