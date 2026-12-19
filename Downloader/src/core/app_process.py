"""Start this app's own program again: to try a new package, or to restart."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def command() -> list[str]:
    """How this app is started, from source or installed."""
    return [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, str(Path(__file__).parents[2] / "main.py")]


def _environment() -> dict[str, str]:
    """Without the extra value, an installed copy started by this one would share its files."""
    return {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}


def succeeds(arguments: list[str], seconds: float) -> bool:
    """Run the app unseen with these arguments. True when it ends well and in time."""
    try:
        done = subprocess.run(
            [*command(), *arguments], timeout=seconds, capture_output=True, env=_environment(), check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return done.returncode == 0


def start_again() -> bool:
    """Open a new copy of the app. The caller closes this one."""
    try:
        subprocess.Popen(command(), env=_environment(), close_fds=True)
    except OSError:
        return False
    return True
