"""What Windows needs to know about the app, and what the app needs to know about Windows."""

from __future__ import annotations

import sys

APP_ID = "Wavrik.Wavi"
_GET_CLIENT_AREA_ANIMATION = 0x1042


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
