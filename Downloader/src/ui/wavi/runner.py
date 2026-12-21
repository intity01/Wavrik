"""Starts and stops a row of the list."""

from __future__ import annotations

from .items import FileItem


class Runner:
    """Starts and stops a row, whether it is a download or the result of a sound tool."""

    def __init__(self, downloads, tools):
        self._downloads, self._tools = downloads, tools

    def start(self, item: FileItem) -> None:
        (self._tools if item.recipe else self._downloads).start(item)

    def stop(self, item: FileItem) -> None:
        (self._tools if item.recipe else self._downloads).stop(item)
