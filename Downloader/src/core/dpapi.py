"""Encrypt small secrets so that only this Windows account can read them."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

AVAILABLE = sys.platform == "win32"
_PURPOSE = b"Wavi site sign-in v1"  # Not a secret: it stops the data from being opened as something else.
_NO_WINDOWS_DIALOG = 0x1


class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]

    @classmethod
    def of(cls, data: bytes) -> _Blob:
        return cls(len(data), ctypes.cast(ctypes.create_string_buffer(data, len(data)), ctypes.POINTER(ctypes.c_char)))


def _call(name: str, data: bytes) -> bytes:
    if not AVAILABLE:
        raise OSError("Encrypted storage needs Windows.")
    source, purpose, result = _Blob.of(data), _Blob.of(_PURPOSE), _Blob()
    work = getattr(ctypes.WinDLL("crypt32", use_last_error=True), name)
    if not work(ctypes.byref(source), None, ctypes.byref(purpose), None, None, _NO_WINDOWS_DIALOG, ctypes.byref(result)):
        raise OSError(ctypes.get_last_error(), "Windows could not open the encrypted data.")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        free = ctypes.WinDLL("kernel32").LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(result.data)


def protect(data: bytes) -> bytes:
    return _call("CryptProtectData", data)


def unprotect(data: bytes) -> bytes:
    return _call("CryptUnprotectData", data)
