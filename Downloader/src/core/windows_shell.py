"""What Windows needs to know about the app, and what the app needs to know about Windows."""

from __future__ import annotations

import sys

APP_ID = "Wavrik.Wavi"
_GET_CLIENT_AREA_ANIMATION = 0x1042
_GET_HIGH_CONTRAST, _HIGH_CONTRAST_ON = 0x42, 1
_SYSTEM_COLORS = {"window": 5, "text": 8, "highlight": 13, "highlight_text": 14, "gray": 17}


def name_process() -> None:
    """Run from source, the taskbar would show Python's icon and group the window with Python.

    The built app keeps the identity of its .exe: a name of its own would no longer match shortcuts that people
    have already pinned, and the taskbar would show a second button next to the pinned one.
    """
    if sys.platform != "win32" or getattr(sys, "frozen", False):
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except (AttributeError, OSError):
        pass


def motion_allowed() -> bool:
    """False when animation effects are turned off in the Windows accessibility settings."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes

        on = ctypes.c_int(1)
        known = ctypes.windll.user32.SystemParametersInfoW(_GET_CLIENT_AREA_ANIMATION, 0, ctypes.byref(on), 0)
        return bool(on.value) if known else True
    except (AttributeError, OSError):
        return True


def contrast_colors() -> dict[str, str]:
    """The colours of the Windows contrast theme as #RRGGBB, or nothing when no such theme is on."""
    if sys.platform != "win32":
        return {}
    try:
        import ctypes
        from ctypes import wintypes

        class HighContrast(ctypes.Structure):
            _fields_ = [("size", wintypes.UINT), ("flags", wintypes.DWORD), ("scheme", wintypes.LPWSTR)]

        user, state = ctypes.windll.user32, HighContrast(size=ctypes.sizeof(HighContrast))
        known = user.SystemParametersInfoW(_GET_HIGH_CONTRAST, state.size, ctypes.byref(state), 0)
        if not known or not state.flags & _HIGH_CONTRAST_ON:
            return {}
        return {name: _rgb(user.GetSysColor(number)) for name, number in _SYSTEM_COLORS.items()}
    except (AttributeError, OSError):
        return {}


def _rgb(color: int) -> str:
    """Windows keeps red in the lowest byte."""
    return f"#{color & 255:02X}{color >> 8 & 255:02X}{color >> 16 & 255:02X}"
