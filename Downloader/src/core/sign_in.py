"""Site sign-ins, kept encrypted on this computer and handed to yt-dlp in memory only."""

from __future__ import annotations

import io
import json
import logging
import os
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from . import cookie_text, dpapi

_FILE = "sign_in.dat"
_TOO_BIG = 10_000_000
_LOG = logging.getLogger(__name__)
_stores: dict[Path, SignIns] = {}
_stores_lock = threading.Lock()


class SignIns:
    """`stamp` changes with every sign-in or sign-out, so that a failed row knows if a retry makes sense."""

    def __init__(self, folder: Path):
        self.path = Path(folder) / _FILE
        self.stamp = 0
        self._lock = threading.RLock()

    def _read(self) -> dict[str, list[str]]:
        try:
            return self._stored()
        except OSError:
            return {}

    def _stored(self) -> dict[str, list[str]]:
        """Like _read, but a file that another program holds is an error: writing then would lose the others."""
        try:
            data = _patiently(self.path.read_bytes)
        except FileNotFoundError:
            return {}
        try:
            return json.loads(dpapi.unprotect(data))
        except (OSError, ValueError):  # Another Windows account, or damaged: nobody is signed in.
            return {}

    def _write(self, rows: dict[str, list[str]]) -> None:
        if not rows:
            _patiently(lambda: self.path.unlink(missing_ok=True))
            return
        temp = self.path.with_suffix(".tmp")
        with temp.open("wb") as file:
            file.write(dpapi.protect(json.dumps(rows).encode()))
            file.flush()
            os.fsync(file.fileno())
        _patiently(lambda: os.replace(temp, self.path))

    def sites(self) -> dict[str, int]:
        """Signed-in sites and when each sign-in ends (0 when unknown)."""
        with self._lock:
            return {site: cookie_text.expires(site, rows) for site, rows in self._read().items()}

    def expired(self, site: str) -> bool:
        return 0 < self.sites().get(site, 0) < time.time()

    def add(self, text: str) -> list[str]:
        """Keep the sign-ins found in cookies.txt text and return their sites."""
        found = cookie_text.rows_by_site(text)
        if found:
            with self._lock:
                self._write(self._stored() | found)
                self.stamp += 1
        return list(found)

    def add_file(self, path: str) -> list[str]:
        source = Path(path)
        if source.stat().st_size > _TOO_BIG:
            return []
        return self.add(source.read_text(encoding="utf-8", errors="replace"))

    def remove(self, site: str = "") -> None:
        """Sign out of one site, or of all of them."""
        with self._lock:
            self._write({name: rows for name, rows in self._stored().items() if name != site} if site else {})
            self.stamp += 1

    @contextmanager
    def options(self, url: str) -> Iterator[dict]:
        """yt-dlp options for `url`. Cookies of other sites are never included."""
        site = cookie_text.site_of_url(url)
        with self._lock:
            rows, stamp = self._read().get(site), self.stamp
        if not rows:
            yield {}
            return
        stream = io.StringIO(cookie_text.HEADER + "\n".join(rows) + "\n")
        yield {"cookiefile": stream}
        try:
            self._keep_renewed(site, stream.getvalue(), stamp)
        except OSError:  # The work itself is done. The sign-in from before stays.
            _LOG.warning("A renewed sign-in could not be saved")

    def _keep_renewed(self, site: str, text: str, stamp: int) -> None:
        """Sites replace cookies while they are used. Only reached when the work succeeded."""
        renewed = cookie_text.rows_by_site(text).get(site)
        with self._lock:
            if renewed and stamp == self.stamp and renewed != (rows := self._stored()).get(site):
                self._write(rows | {site: renewed})


def _patiently(work):
    """Virus scanners hold a file for a moment after it changes."""
    for wait in (0.05, 0.1, 0.15, 0.2):
        try:
            return work()
        except PermissionError:
            time.sleep(wait)
    return work()


def sign_ins(config) -> SignIns | None:
    """The one store of this profile."""
    folder = getattr(config, "appDataDir", None)
    if not folder or not dpapi.AVAILABLE:
        return None
    with _stores_lock:
        return _stores.setdefault(Path(folder), SignIns(folder))


@contextmanager
def cookie_options(config, url: str) -> Iterator[dict]:
    if store := sign_ins(config):
        with store.options(url) as options:
            yield options
    else:
        yield {}
