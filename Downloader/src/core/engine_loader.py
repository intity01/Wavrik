"""Choose the yt-dlp that this run of the app imports. Must happen before anything imports it."""

from __future__ import annotations

import importlib.util
import sys
from importlib.abc import MetaPathFinder
from importlib.machinery import PathFinder
from pathlib import Path

from .engine_package import EnginePackage
from .engine_store import EngineStore

_NAMES = ("yt_dlp", "yt_dlp_ejs")
CHECK_FLAG = "--engine-test"


class _PackageFinder(MetaPathFinder):
    """Finds yt-dlp and its scripts inside one package, ahead of the built-in copy."""

    def __init__(self, package: Path):
        self._root = [str(package)]

    def find_spec(self, name, path=None, target=None):
        return PathFinder.find_spec(name, path or self._root, target) if name.partition(".")[0] in _NAMES else None


def current_version() -> str:
    """Version of the yt-dlp that an import would give now, read without importing it."""
    parent = importlib.util.find_spec("yt_dlp")
    for finder in sys.meta_path:
        spec = finder.find_spec("yt_dlp.version", parent.submodule_search_locations) if parent else None
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return str(module.__version__)
    return ""


def use(package: EnginePackage) -> None:
    if any(name in sys.modules for name in _NAMES):
        raise RuntimeError("yt-dlp was imported too early")
    sys.meta_path.insert(0, _PackageFinder(package.path))


def start(app_data: Path) -> str:
    """Load the chosen package, or fall back to the built-in one. Returns the version in use."""
    store, bundled = EngineStore(app_data), current_version()
    package = store.usable(bundled)
    store.tidy()
    if package is None:
        return bundled
    use(package)
    return package.version


def begin(args: list[str], app_data: Path) -> int | None:
    """First step of every start. An exit code means this process was only asked to try a package."""
    if args[:1] == [CHECK_FLAG]:
        return check(app_data, args[1] if len(args) == 2 else "")
    try:
        start(app_data)
    except Exception:  # noqa: BLE001 - a bad package must never keep the app from opening.
        sys.meta_path[:] = [finder for finder in sys.meta_path if not isinstance(finder, _PackageFinder)]
    return None


def check(app_data: Path, version: str) -> int:
    """Run in a process of its own: 0 when this package really works inside this app."""
    try:
        package = EnginePackage(EngineStore(app_data).folder, version)
        if not package.is_genuine():
            return 2
        use(package)
        import yt_dlp
        import yt_dlp.version
        from yt_dlp.extractor import gen_extractor_classes
        from yt_dlp.networking.impersonate import ImpersonateTarget  # noqa: F401 - part of what downloads need.
        from yt_dlp_ejs.yt.solver import core, lib

        if yt_dlp.version.__version__ != version or not (core() and lib()):
            return 3
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as ydl:
            ready = ydl.get_info_extractor("Youtube").suitable("https://www.youtube.com/watch?v=jNQXAC9IVRw")
        return 0 if ready and len(gen_extractor_classes()) > 1000 else 4
    except Exception:  # noqa: BLE001 - whatever is missing, the answer is the same: do not use this package.
        return 1
