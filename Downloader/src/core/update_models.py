"""Typed update metadata shared across core and UI."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


@dataclass(frozen=True)
class ReleaseAsset:
    name: str
    url: str
    size: int
    sha256: str


@dataclass(frozen=True)
class UpdateInfo:
    version: str
    notes: str
    release_url: str
    immutable: bool
    asset: ReleaseAsset | None = None
    declined: bool = False  # Went back from it before: shown where updates live, never offered.

    @property
    def can_download_safely(self) -> bool:
        return bool(self.immutable and self.asset and self.asset.sha256)


class UpdatePhase(Enum):
    IDLE = "idle"
    CHECKING = "checking"
    LATEST = "latest"
    AVAILABLE = "available"
    DOWNLOADING = "downloading"
    READY = "ready"
    FAILED = "failed"


@dataclass(frozen=True)
class UpdateState:
    """Everything a view needs to describe the update right now."""

    phase: UpdatePhase = UpdatePhase.IDLE
    info: UpdateInfo | None = None
    written: int = 0
    total: int = 0
    path: Path | None = None
    error: str = ""

    @property
    def is_declined(self) -> bool:
        return self.phase == UpdatePhase.AVAILABLE and bool(self.info and self.info.declined)

    @property
    def package_size(self) -> int:
        return self.info.asset.size if self.info and self.info.asset else 0

    @property
    def file_name(self) -> str:
        if self.path:
            return self.path.name
        return self.info.asset.name if self.info and self.info.asset else ""

    @property
    def percent(self) -> int:
        return min(100, self.written * 100 // self.total) if self.total else 0
