"""One downloaded yt-dlp package. It is only ever loaded while its maker's signature still fits."""

from __future__ import annotations

import hashlib
import re
import zipfile
from pathlib import Path

from .pgp import YT_DLP_KEY, PublicKey, is_signed

PACKAGE = "yt-dlp"
SUMS = "SHA2-256SUMS"
SIGNATURE = "SHA2-256SUMS.sig"
_VERSION = re.compile(r"\d{4}(\.\d{1,6}){2,3}")
_VERSION_LINE = re.compile(r"^__version__ = '([^']+)'", re.MULTILINE)


def is_version(text: str) -> bool:
    return bool(_VERSION.fullmatch(text))


def version_number(text: str) -> tuple[int, ...]:
    numbers = [int(part) for part in re.findall(r"\d+", text)]
    return tuple((numbers + [0, 0, 0, 0])[:4])


class EnginePackage:
    """The package and its signed checksum list, side by side in the app's own folder."""

    key: PublicKey = YT_DLP_KEY

    def __init__(self, folder: Path, version: str):
        if not is_version(version):
            raise ValueError("not a yt-dlp version")
        self.version = version
        self.path = Path(folder) / f"yt-dlp-{version}.zip"
        self.sums = self.path.with_suffix(".sums")
        self.signature = self.path.with_suffix(".sig")

    def is_genuine(self) -> bool:
        """The list is signed by yt-dlp, the package is on the list, and it is the version it claims to be."""
        try:
            listed = self.listed_hash(self.sums.read_bytes(), self.signature.read_bytes())
            return bool(listed) and _sha256(self.path) == listed and _version_inside(self.path) == self.version
        except (OSError, zipfile.BadZipFile, KeyError, UnicodeDecodeError):
            return False

    @classmethod
    def listed_hash(cls, sums: bytes, signature: bytes) -> str:
        """SHA-256 of the package according to a signed list, or "" when the list is not genuine."""
        if not is_signed(sums, signature, cls.key):
            return ""
        rows = (line.split() for line in sums.decode("ascii", "replace").splitlines())
        return next((row[0].lower() for row in rows if len(row) == 2 and row[1].lstrip("*") == PACKAGE), "")

    def delete(self) -> None:
        for path in (self.path, self.sums, self.signature):
            try:
                path.unlink(missing_ok=True)
            except OSError:  # Another running copy of the app still uses it. The next start tries again.
                continue


def _sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _version_inside(path: Path) -> str:
    with zipfile.ZipFile(path) as package:
        found = _VERSION_LINE.search(package.read("yt_dlp/version.py").decode("utf-8"))
    return found.group(1) if found else ""
