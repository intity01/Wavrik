"""Finds, downloads, checks and tries a newer yt-dlp. The app itself stays as it is."""

from __future__ import annotations

import os
import uuid
from collections.abc import Callable
from pathlib import Path

import requests

from . import app_process
from .engine_loader import CHECK_FLAG
from .engine_package import (
    PACKAGE,
    SIGNATURE,
    SUMS,
    EnginePackage,
    is_version,
    version_number,
)
from .engine_store import EngineStore
from .update_models import ReleaseAsset, UpdateInfo
from .updater_download import (
    UpdateError,
    is_allowed_url,
    open_asset,
    parse_size,
    stream_asset,
)

REPOS = {"stable": "yt-dlp/yt-dlp", "nightly": "yt-dlp/yt-dlp-nightly-builds"}
NEEDS_APP = "This yt-dlp needs a newer version of the app."
NOT_GENUINE = "The yt-dlp package is not signed by its makers, so it was not used."
_SMALL, _LARGE, _TEST_SECONDS = 200_000, 40_000_000, 90


def works_in_app(version: str) -> bool:
    """Start the app's own program once, only to load the new package."""
    return app_process.succeeds([CHECK_FLAG, version], _TEST_SECONDS)


class EngineUpdater:
    """Has the same methods as the app's own UpdateManager, so one controller can run either."""

    isConfigured = True

    def __init__(self, config, version: str, session=None, works: Callable[[str], bool] = works_in_app):
        self._config, self._works = config, works
        self._session = session or requests.Session()
        self.version = version
        self.store = EngineStore(config.appDataDir)

    @property
    def channel(self) -> str:
        chosen = str(self._config.get("engineChannel", "stable"))
        return chosen if chosen in REPOS else "stable"

    def checkForUpdates(self) -> UpdateInfo | None:
        data = self._latest()
        version = str(data.get("tag_name", ""))
        if not is_version(version) or version_number(version) <= version_number(self.version):
            return None
        declined = version == self.store.state()["refused"]
        return UpdateInfo(version, "", str(data.get("html_url", "")), True, _package(data), declined)

    def downloadVerified(self, info: UpdateInfo, outputDir: Path, progress: Callable[[int, int], None] | None = None) -> Path:
        """Nothing is kept unless the signature, the hash and a trial start are all right."""
        if not info.asset or info.asset.size > _LARGE:
            raise UpdateError("This yt-dlp package cannot be used.")
        package = EnginePackage(self.store.folder, info.version)
        package.path.parent.mkdir(parents=True, exist_ok=True)
        base = info.asset.url.rpartition("/")[0]
        sums, signature = self._small(f"{base}/{SUMS}"), self._small(f"{base}/{SIGNATURE}")
        if not package.listed_hash(sums, signature):
            raise UpdateError(NOT_GENUINE)
        self._fetch(info.asset, package, progress)
        package.sums.write_bytes(sums)
        package.signature.write_bytes(signature)
        self._try(package)
        if progress:
            progress(info.asset.size, info.asset.size)  # A cancel during the trial still counts.
        self.store.activate(info.version)
        return package.path

    def _latest(self) -> dict:
        url = f"https://api.github.com/repos/{REPOS[self.channel]}/releases/latest"
        try:
            response = self._session.get(url, headers={"Accept": "application/vnd.github+json"}, timeout=(5, 15))
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise UpdateError("Could not check for a newer yt-dlp.") from exc
        return data if isinstance(data, dict) else {}

    def _small(self, url: str) -> bytes:
        try:
            with open_asset(self._session, url) as response:
                response.raise_for_status()
                data = b"".join(_up_to(_SMALL, response.iter_content(65_536)))
        except requests.RequestException as exc:
            raise UpdateError("The yt-dlp signature could not be downloaded.") from exc
        return data

    def _fetch(self, asset: ReleaseAsset, package: EnginePackage, progress) -> None:
        temporary = package.path.with_name(f"{package.path.name}.{uuid.uuid4().hex[:8]}.part")
        try:
            stream_asset(self._session, asset, temporary, _NoDigest(), progress)
            os.replace(temporary, package.path)
        except OSError as exc:
            raise UpdateError("The yt-dlp package could not be saved.") from exc
        finally:
            temporary.unlink(missing_ok=True)

    def _try(self, package: EnginePackage) -> None:
        if not package.is_genuine():
            package.delete()
            raise UpdateError(NOT_GENUINE)
        if not self._works(package.version):
            package.delete()
            self.store.refuse(package.version)
            raise UpdateError(NEEDS_APP)


class _NoDigest:
    """The package is hashed from disk afterwards, so it is not hashed on the way."""

    def update(self, _chunk: bytes) -> None:
        return


def _up_to(limit: int, chunks):
    size = 0
    for chunk in chunks:
        size += len(chunk)
        if size > limit:
            raise UpdateError("The yt-dlp signature is not what it should be.")
        yield chunk


def _package(release: dict) -> ReleaseAsset | None:
    for item in release.get("assets", []):
        url = str(item.get("browser_download_url", ""))
        if item.get("name") == PACKAGE and item.get("state") == "uploaded" and is_allowed_url(url):
            return ReleaseAsset(PACKAGE, url, parse_size(item.get("size"), "asset size"), "signed")
    return None
