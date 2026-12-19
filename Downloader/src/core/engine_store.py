"""Which yt-dlp the app uses: the one it was built with, or a newer package it downloaded."""

from __future__ import annotations

from pathlib import Path

from .engine_package import EnginePackage, is_version, version_number
from .json_store import JsonStore

BUNDLED = ""
_EMPTY = {"active": BUNDLED, "previous": BUNDLED, "refused": ""}


class EngineStore:
    """`active` is used from the next start on. `refused` is a version the user went back from."""

    def __init__(self, app_data: Path):
        self.folder = Path(app_data) / "engines"
        self._file = JsonStore(Path(app_data) / "engine.json")

    def state(self) -> dict[str, str]:
        saved = self._file.read({})
        saved = saved if isinstance(saved, dict) else {}
        return {name: text if is_version(text := str(saved.get(name, ""))) else "" for name in _EMPTY}

    def usable(self, bundled: str) -> EnginePackage | None:
        """The package to load now. None means the built-in version."""
        state = self.state()
        for version in filter(None, (state["active"], state["previous"])):
            package = EnginePackage(self.folder, version)
            if version_number(version) > version_number(bundled) and package.is_genuine():
                return package
        return None

    def activate(self, version: str) -> None:
        before = self.state()["active"]
        self._save(active=version, previous=before if before != version else self.state()["previous"], refused="")

    def go_back(self) -> None:
        state = self.state()
        self._save(active=state["previous"], previous=BUNDLED, refused=state["active"])

    def refuse(self, version: str) -> None:
        """Do not offer a version that does not work in this app."""
        self._save(refused=version)

    def tidy(self) -> None:
        """Delete packages that are neither in use nor the one to go back to."""
        state = self.state()
        kept = {state["active"], state["previous"]}
        for path in self.folder.glob("yt-dlp-*"):
            version = path.stem.removeprefix("yt-dlp-")
            if is_version(version) and version not in kept:
                EnginePackage(self.folder, version).delete()

    def _save(self, **changes: str) -> None:
        self._file.write(self.state() | changes)
