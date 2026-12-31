"""Words for the language in use."""

from __future__ import annotations

from PyQt6.QtWidgets import QApplication

from src.ui.i18n import tr

# English text from the download engines, matched by a part that is unlikely to change.
_PROBLEMS = (
    ("drm", "drm"), ("not supported", "none"), ("no sound", "sound"), ("limiting this network", "network"),
    ("login", "login"), ("sign in", "login"), ("private", "login"), ("limiting requests", "busy"),
    ("denied access", "denied"), ("website changed", "changed"), ("check for updates", "changed"),
    ("format is unavailable", "format"), ("disk space", "disk"), ("download folder", "folder"),
    ("save location", "folder"), ("ffmpeg", "ffmpeg"), ("interrupted", "offline"), ("stopped responding", "offline"),
    ("to your country", "region"), ("not started yet", "later"), ("could not be reached", "reach"),
    ("no longer available", "gone"), ("another program", "in.use"),
    ("could not read this url", "read"),
)


def language() -> str:
    app = QApplication.instance()
    return str(app.property("appLang") or "en") if app else "en"


def set_language(lang: str) -> None:
    if app := QApplication.instance():
        app.setProperty("appLang", lang)


def t(key: str, /, **values) -> str:
    text = tr(f"wavi.{key}", language())
    for name, value in values.items():
        text = text.replace("{" + name + "}", str(value))
    return text


def problem_name(message: str) -> str:
    lower = message.lower()
    return next((name for part, name in _PROBLEMS if part in lower), "any")


def problem(message: str) -> str:
    """Say what went wrong in the reader's language."""
    return t("fail." + problem_name(message))


def clock(seconds: float) -> str:
    total = max(0, int(seconds))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"
