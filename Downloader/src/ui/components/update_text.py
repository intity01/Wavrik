"""Words and numbers for an update state, shared by the indicator and the settings card."""

from __future__ import annotations

from src.core.update_models import UpdatePhase, UpdateState
from src.ui.i18n import tr

from .controls import MessageBox

_MB = 1_000_000


def megabytes(size: int) -> str:
    return f"{size / _MB:.1f} MB"


def amount(state: UpdateState) -> str:
    """Numbers only, so the caller can show them in the monospace style."""
    if state.phase == UpdatePhase.DOWNLOADING:
        if not state.total:
            return megabytes(state.written)
        return f"{state.percent}%  {state.written / _MB:.1f} / {megabytes(state.total)}"
    return megabytes(state.total or state.package_size) if state.total or state.package_size else ""


def headline(state: UpdateState, lang: str) -> str:
    key = {
        UpdatePhase.AVAILABLE: "upd.available",
        UpdatePhase.DOWNLOADING: "upd.downloading",
        UpdatePhase.READY: "upd.ready",
        UpdatePhase.FAILED: "upd.failed",
    }[state.phase]
    return tr(key, lang).replace("{version}", state.info.version).replace("{file}", state.file_name)


def confirm_download(controller, parent, lang: str) -> None:
    info = controller.state.info
    if not info or not info.can_download_safely:
        return
    message = tr("set.download_dialog_msg", lang).replace("{file}", info.asset.name)
    message = message.replace("{size}", megabytes(info.asset.size) if info.asset.size else "?")
    title, button = tr("set.download_dialog_title", lang), tr("set.download_dialog_btn", lang)
    if MessageBox(title, message, parent, button).exec():
        controller.download()
