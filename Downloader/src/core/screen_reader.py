"""Let Narrator and other screen readers speak a message that only appears on the screen.

Qt can do this, but PyQt does not pass that part on, so Windows is asked directly. The message has to come from an
object of our own: sent from the one Windows makes for every window, it is accepted and then never heard.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import POINTER, c_int, c_ulong, c_void_p, c_wchar_p
from uuid import UUID

_OTHER, _MOST_RECENT = 4, 3  # A newer message replaces one that is still waiting to be read.
_SERVER_SIDE = 2
_EMPTY_VARIANT = 24  # Bytes.
_NO_INTERFACE = -2147467262
_KNOWN = {UUID(name).bytes_le for name in (
    "00000000-0000-0000-c000-000000000046",  # IUnknown
    "d6dd68d1-86fd-4332-8666-9abedea2d24c",  # IRawElementProviderSimple
)}
_speakers: dict[int, _Speaker] = {}


def speak(window: int, text: str) -> bool:
    """`window` is the window's handle. False when nobody listens or Windows cannot do it."""
    if sys.platform != "win32" or not text:
        return False
    try:
        uia = ctypes.WinDLL("UIAutomationCore")
        if not uia.UiaClientsAreListening():
            return False
        if window not in _speakers:
            _speakers[window] = _Speaker(window, uia)
        return _speakers[window].say(text)
    except (AttributeError, OSError):
        return False


class _Speaker:
    """The smallest IRawElementProviderSimple: it says which window it belongs to and nothing else."""

    def __init__(self, window: int, uia):
        self._window, self._uia = window, uia
        self._strings = ctypes.WinDLL("oleaut32")
        self._strings.SysAllocString.restype, self._strings.SysAllocString.argtypes = c_void_p, [c_wchar_p]
        self._strings.SysFreeString.restype, self._strings.SysFreeString.argtypes = None, [c_void_p]
        uia.UiaHostProviderFromHwnd.argtypes = [c_void_p, c_void_p]
        uia.UiaRaiseNotificationEvent.argtypes = [c_void_p, c_int, c_int, c_void_p, c_void_p]
        call, out = ctypes.WINFUNCTYPE, POINTER(c_void_p)
        self._methods = (  # In the order of the interface. It lives as long as the app, so nothing is counted.
            call(c_int, c_void_p, c_void_p, out)(self._query),
            call(c_ulong, c_void_p)(lambda _this: 1),
            call(c_ulong, c_void_p)(lambda _this: 1),
            call(c_int, c_void_p, POINTER(c_int))(lambda _this, result: _give(result, _SERVER_SIDE)),
            call(c_int, c_void_p, c_int, out)(lambda _this, _pattern, result: _give(result, None)),
            call(c_int, c_void_p, c_int, c_void_p)(self._property),
            call(c_int, c_void_p, out)(lambda _this, result: self._uia.UiaHostProviderFromHwnd(self._window, result)),
        )
        self._table = (c_void_p * len(self._methods))(*(ctypes.cast(one, c_void_p).value for one in self._methods))
        self._object = c_void_p(ctypes.addressof(self._table))

    @staticmethod
    def _query(this, wanted, result) -> int:
        known = ctypes.string_at(wanted, 16) in _KNOWN
        return _give(result, this if known else None, 0 if known else _NO_INTERFACE)

    @staticmethod
    def _property(_this, _name, result) -> int:
        ctypes.memset(result, 0, _EMPTY_VARIANT)
        return 0

    def say(self, text: str) -> bool:
        words = [self._strings.SysAllocString(one) for one in (text, "Wavi")]
        try:
            me = ctypes.byref(self._object)
            return self._uia.UiaRaiseNotificationEvent(me, _OTHER, _MOST_RECENT, *words) == 0
        finally:
            for one in words:
                self._strings.SysFreeString(one)


def _give(result, value, answer: int = 0) -> int:
    result[0] = value
    return answer
