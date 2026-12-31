"""Decides when a download may begin."""

from __future__ import annotations

from PyQt6.QtCore import QThreadPool

from .download_job import Job


class Turns:
    """Two tries at one link as one file type share an unfinished file, so they run one after the other."""

    def __init__(self, pool: QThreadPool):
        self._pool = pool
        self._begun: list[Job] = []
        self._waiting: list[Job] = []

    def add(self, job: Job) -> None:
        if any(_share_a_file(job, other) for other in self._begun):
            self._waiting.append(job)
        else:
            self._begun.append(job)
            self._pool.start(job.worker)

    def take_back(self, job: Job) -> bool:
        """True when the job had not begun, so nobody else will run it."""
        if job in self._waiting:
            self._waiting.remove(job)
            return True
        return self._pool.tryTake(job.worker)

    def done(self, job: Job) -> None:
        if job not in self._begun:
            return
        self._begun.remove(job)
        waiting, self._waiting = self._waiting, []
        for each in waiting:  # Those that still have to wait go back in the same order.
            self.add(each)

    def clear(self) -> None:
        self._waiting.clear()
        self._pool.clear()


def _share_a_file(one: Job, other: Job) -> bool:
    (url, kind), (other_url, other_kind) = one.key, other.key
    if url != other_url:
        return False
    every_sound = "audio_all" in (kind, other_kind) and kind.startswith("audio") and other_kind.startswith("audio")
    return kind == other_kind or every_sound
