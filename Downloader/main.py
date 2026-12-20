"""Application entry point."""

from __future__ import annotations

import sys
from importlib import import_module
from pathlib import Path

from src.core.config import Config
from src.core.logger import Logger
from src.core.runtime import application_root, find_deno, find_ffmpeg, resource_root

_LATER = {  # Imported on first use: they are slow, and the first picture should not wait for them.
    "TrayIcon": "src.core.tray",
    "UpdateManager": "src.core.updater",
    "MediaDownloader": "src.domain.media_downloader",
    "HistoryManager": "src.services.history_manager",
    "WindowDependencies": "src.ui.window_setup",
}


def __getattr__(name: str):
    if name in _LATER:
        return getattr(import_module(_LATER[name]), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _find_asset(rel_path: str) -> Path | None:
    bases = (resource_root(), application_root(), Path(__file__).resolve().parent)
    for base in bases:
        for candidate in (base / rel_path, base / "_internal" / rel_path):
            if candidate.is_file():
                return candidate
    return None


def _attach_console() -> None:
    if sys.stdout is None and sys.platform == "win32":
        try:
            import ctypes

            if ctypes.windll.kernel32.AttachConsole(-1):
                sys.stdout = open("CONOUT$", "w", encoding="utf-8")
                sys.stderr = open("CONOUT$", "w", encoding="utf-8")
        except Exception:
            pass


def _mod_attr(name: str):
    return getattr(sys.modules[__name__], name)


def _test_startup() -> int:
    config = Config()
    logger = Logger(logDir=config.appDataDir / "logs")
    try:
        tray = _mod_attr("TrayIcon")()
        downloader = _mod_attr("MediaDownloader")(logger, config)
        updater = _mod_attr("UpdateManager")(Config.VERSION, Config.GITHUB_REPO, logger)
        history = _mod_attr("HistoryManager")(config, logger)
        _mod_attr("WindowDependencies")(
            config=config, logger=logger, downloader=downloader,
            updater=updater, tray=tray, history=history,
        )
    except Exception as exc:
        logger.error(f"Component initialization failed: {exc}")
        return 1
    ffmpeg, deno = find_ffmpeg(), find_deno()
    icon = _find_asset("src/core/app.ico")
    font = _find_asset("src/ui/theme/fonts/Inter.ttf")
    ok = bool(ffmpeg and deno and icon and font)
    status = "passed" if ok else "failed"
    log_fn = logger.info if ok else logger.error
    log_fn(
        f"Startup verification {status}: ffmpeg={bool(ffmpeg)}, "
        f"deno={bool(deno)}, icon={bool(icon)}, font={bool(font)}"
    )
    return 0 if ok else 1


def _handle_cli(args: list[str]) -> int | None:
    if "--version" in args or "--test-startup" in args or "--help" in args or "-h" in args:
        _attach_console()
    if "--version" in args:
        if sys.stdout is not None:
            sys.stdout.write(f"{Config.VERSION}\n")
            sys.stdout.flush()
        return 0
    if "--help" in args or "-h" in args:
        if sys.stdout is not None:
            sys.stdout.write("usage: MediaDownloaderPRO [--version] [--test-startup] [--help]\n")
            sys.stdout.flush()
        return 0
    if "--test-startup" in args:
        return _test_startup()
    return None


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if (cli_code := _handle_cli(args)) is not None:
        return cli_code
    from src.launch import run

    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
