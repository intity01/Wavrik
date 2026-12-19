"""Updating yt-dlp by itself: signed, tried, kept apart from the app, and easy to go back from."""

from __future__ import annotations

import hashlib
import io
import random
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from src.core import app_process, engine_updater
from src.core.engine_package import EnginePackage, version_number
from src.core.engine_store import EngineStore
from src.core.engine_updater import EngineUpdater, UpdateError
from src.core.pgp import YT_DLP_KEY, PublicKey, is_signed

_NEW, _NEWER, _OLD = "2027.01.02", "2027.02.03", "2026.12.12"
_ROOT = Path(__file__).parents[1]


def _prime(rng: random.Random) -> int:
    while True:
        number = rng.getrandbits(512) | (3 << 510) | 1
        if number % 65537 != 1 and all(pow(base, number - 1, number) == 1 for base in (2, 3, 5, 7)):
            return number


_RNG = random.Random(7)
_P, _Q = _prime(_RNG), _prime(_RNG)
_KEY = PublicKey(_P * _Q)
_SECRET = pow(65537, -1, (_P - 1) * (_Q - 1))


def _sign(data: bytes) -> bytes:
    head = bytes((4, 0, 1, 10, 0, 0))
    digest = hashlib.sha512(data + head + b"\x04\xff" + len(head).to_bytes(4, "big")).digest()
    tail = b"\x00" + bytes.fromhex("3051300d060960864801650304020305000440") + digest
    block = b"\x00\x01" + b"\xff" * (126 - len(tail)) + tail
    value = pow(int.from_bytes(block, "big"), _SECRET, _KEY.modulus)
    number = value.bit_length().to_bytes(2, "big") + value.to_bytes((value.bit_length() + 7) // 8, "big")
    body = head + b"\x00\x00" + digest[:2] + number
    return b"\x89" + len(body).to_bytes(2, "big") + body


def _zip(version: str) -> bytes:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as package:
        package.writestr("yt_dlp/__init__.py", "")
        package.writestr("yt_dlp/version.py", f"__version__ = '{version}'\n")
        package.writestr("yt_dlp_ejs/__init__.py", "")
    return b"#!/usr/bin/env python3\n" + data.getvalue()


class _Reply:
    status_code = 200

    def __init__(self, data):
        self._data, self.headers = data, {}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def raise_for_status(self):
        return None

    def json(self):
        return self._data

    def iter_content(self, size):
        return (self._data[at:at + size] for at in range(0, len(self._data), size))


class _GitHub:
    def __init__(self, version: str, package: bytes | None = None, sums: bytes | None = None):
        package = package or _zip(version)
        sums = sums or f"{hashlib.sha256(package).hexdigest()}  yt-dlp\n".encode()
        self.files = {"yt-dlp": package, "SHA2-256SUMS": sums, "SHA2-256SUMS.sig": _sign(sums)}
        self.version, self.asked = version, []

    def get(self, url, **_):
        self.asked.append(url)
        if "api.github.com" not in url:
            return _Reply(self.files[url.rpartition("/")[2]])
        link = f"https://github.com/yt-dlp/yt-dlp/releases/download/{self.version}/yt-dlp"
        asset = {"name": "yt-dlp", "state": "uploaded", "size": len(self.files["yt-dlp"]), "browser_download_url": link}
        return _Reply({"tag_name": self.version, "assets": [{"name": "yt-dlp.exe"}, asset]})


@pytest.fixture(autouse=True)
def _own_key(monkeypatch):
    monkeypatch.setattr(EnginePackage, "key", _KEY)


def _get(config, github, works=lambda _version: True, running: str = _OLD) -> EngineUpdater:
    updater = EngineUpdater(config, running, github, works)
    updater.downloadVerified(updater.checkForUpdates(), Path())
    return updater


def test_only_the_makers_signature_is_accepted():
    data = b"list"
    assert is_signed(data, _sign(data), _KEY)
    assert not is_signed(data + b"!", _sign(data), _KEY)
    assert not is_signed(data, _sign(data), YT_DLP_KEY)
    assert not is_signed(data, b"", _KEY)
    assert not is_signed(data, _sign(data) + b"\x00", _KEY)


def test_a_new_version_is_used_from_the_next_start(config):
    store = _get(config, _GitHub(_NEW)).store
    assert store.usable(_OLD).version == _NEW
    assert store.usable("2027.06.01") is None


def test_the_same_or_an_older_version_is_not_offered(config):
    assert EngineUpdater(config, _NEW, _GitHub(_NEW)).checkForUpdates() is None
    assert EngineUpdater(config, _NEWER, _GitHub(_NEW)).checkForUpdates() is None
    assert version_number("2026.12.12.230001") > version_number("2026.12.12")


def test_the_nightly_channel_has_its_own_address(config):
    github = _GitHub(_NEW)
    config.update(engineChannel="nightly")
    EngineUpdater(config, _OLD, github).checkForUpdates()
    assert "yt-dlp-nightly-builds" in github.asked[0]


@pytest.mark.parametrize("broken", ["package", "list", "name"])
def test_a_changed_download_is_thrown_away(config, broken):
    github = _GitHub(_NEW, package=_zip(_OLD)) if broken == "name" else _GitHub(_NEW)
    if broken != "name":
        github.files["yt-dlp" if broken == "package" else "SHA2-256SUMS"] += b" "
    with pytest.raises(UpdateError, match="not signed"):
        _get(config, github)
    store = EngineStore(config.appDataDir)
    assert store.usable(_OLD) is None
    assert not list(store.folder.glob("*.zip*"))


def test_a_version_that_does_not_run_here_is_not_offered_again(config):
    github = _GitHub(_NEW)
    with pytest.raises(UpdateError, match="newer version of the app"):
        _get(config, github, works=lambda _version: False)
    updater = EngineUpdater(config, _OLD, github)
    assert updater.checkForUpdates().declined
    assert updater.store.usable(_OLD) is None
    github.version = _NEWER
    found = updater.checkForUpdates()
    assert found.version == _NEWER and not found.declined


def test_going_back_uses_the_version_before_and_skips_the_bad_one(config):
    _get(config, _GitHub(_NEW))
    github = _GitHub(_NEWER)
    store = _get(config, github, running=_NEW).store
    store.tidy()
    store.go_back()
    assert store.usable(_OLD).version == _NEW
    assert EngineUpdater(config, _NEW, github).checkForUpdates().declined
    store.tidy()
    assert [path.name for path in store.folder.glob("*.zip")] == [f"yt-dlp-{_NEW}.zip"]


def test_a_package_changed_on_disk_is_never_loaded(config):
    _get(config, _GitHub(_NEW))
    store = _get(config, _GitHub(_NEWER), running=_NEW).store
    with store.usable(_OLD).path.open("ab") as file:
        file.write(b"x")
    assert store.usable(_OLD).version == _NEW


def test_cancelling_during_the_trial_keeps_the_version_in_use(config):
    updater, tried = EngineUpdater(config, _OLD, _GitHub(_NEW), lambda _v: tried.append(1) or True), []

    def progress(*_):
        if tried:
            raise UpdateError("cancelled")

    with pytest.raises(UpdateError, match="cancelled"):
        updater.downloadVerified(updater.checkForUpdates(), Path(), progress)
    assert updater.store.usable(_OLD) is None


def test_the_chosen_package_is_what_gets_imported(config):
    store = _get(config, _GitHub(_NEW)).store
    code = (
        "import sys; from pathlib import Path; from src.core import engine_loader as e\n"
        "from src.core.engine_package import EnginePackage as P; from src.core.pgp import PublicKey\n"
        f"P.key = PublicKey({_KEY.modulus})\n"
        "print(e.begin([], Path(sys.argv[1])), e.current_version())\n"
        "import yt_dlp.version, yt_dlp_ejs; print(yt_dlp.version.__version__, '.zip' in yt_dlp_ejs.__file__)\n"
        "print(e.check(Path(sys.argv[1]), '../../x'))"
    )
    done = subprocess.run([sys.executable, "-c", code, str(store.folder.parent)], cwd=_ROOT, capture_output=True, text=True, timeout=60, check=False)
    assert done.stdout.split() == ["None", _NEW, _NEW, "True", "1"], done.stderr


def test_a_trial_that_hangs_counts_as_not_working(monkeypatch):
    def hang(*_, **__):
        raise subprocess.TimeoutExpired("app", 1)

    monkeypatch.setattr(app_process.subprocess, "run", hang)
    assert not engine_updater.works_in_app(_NEW)
