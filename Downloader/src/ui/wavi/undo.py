"""Undo and redo for changes to the list."""

from __future__ import annotations

from collections.abc import Callable

_LIMIT = 50
Step = tuple[Callable[[], None], Callable[[], None]]


class UndoStack:
    def __init__(self):
        self._done: list[Step] = []
        self._undone: list[Step] = []

    def do(self, run: Callable[[], None], back: Callable[[], None]) -> None:
        run()
        self._done = [*self._done[-(_LIMIT - 1):], (run, back)]
        self._undone.clear()

    def undo(self) -> bool:
        if not self._done:
            return False
        step = self._done.pop()
        step[1]()
        self._undone.append(step)
        return True

    def redo(self) -> bool:
        if not self._undone:
            return False
        step = self._undone.pop()
        step[0]()
        self._done.append(step)
        return True
