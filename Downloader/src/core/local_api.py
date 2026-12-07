"""Jobs, validation and watch folder for the opt-in local API.

The server binds to 127.0.0.1 only and every request must carry the token stored in
``<appData>/local_api_token.txt``. It never runs downloads itself: it records a job and
hands the URLs to a callback, which the UI uses to add cards to the normal queue.
"""

from __future__ import annotations

import threading
import time
import uuid
from pathlib import Path
from typing import Callable

from src.core.parser import normalizeUrl
from src.domain.presets import _BY_KEY

MAX_URLS_PER_JOB = 100
MAX_BODY_BYTES = 64 * 1024
MAX_JOBS_KEPT = 500
DEFAULT_PORT = 47821
DEFAULT_PRESET = "audio_mp3_320"
TERMINAL_STATES = {"completed", "failed", "cancelled", "rejected", "removed"}

EnqueueCallback = Callable[[str, list[str], str], None]


def parse_urls(raw: list) -> tuple[list[str], list[dict]]:
    """Split raw input into normalized unique URLs and rejected entries."""
    accepted: list[str] = []
    rejected: list[dict] = []
    for item in raw:
        url = normalizeUrl(item) if isinstance(item, str) else ""
        if not url:
            rejected.append({"url": str(item)[:300], "reason": "invalid_url"})
        elif url in accepted:
            rejected.append({"url": url, "reason": "duplicate_in_request"})
        else:
            accepted.append(url)
    return accepted, rejected


class JobRegistry:
    """Thread-safe record of API jobs and the state of each URL in them."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, dict] = {}
        self._url_job: dict[str, str] = {}

    def create(self, urls: list[str], preset: str, source: str) -> str:
        job_id = uuid.uuid4().hex[:12]
        now = time.time()
        with self._lock:
            self._jobs[job_id] = {
                "job_id": job_id, "preset": preset, "source": source, "created_at": now,
                "items": {u: {"url": u, "state": "queued", "message": "", "file_path": ""} for u in urls},
            }
            for url in urls:
                self._url_job[url] = job_id
            self._prune()
        return job_id

    def update(self, url: str, state: str, message: str = "", file_path: str = "") -> None:
        with self._lock:
            job = self._jobs.get(self._url_job.get(url, ""))
            if not job or url not in job["items"]:
                return
            item = job["items"][url]
            item["state"], item["message"] = state, message
            if file_path:
                item["file_path"] = file_path
            # Keep the url -> job link after a terminal state: the worker can report
            # "completed" before the result with the file path arrives. A newer job for
            # the same URL replaces the link in create().

    def get(self, job_id: str) -> dict | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            items = [dict(i) for i in job["items"].values()]
        done = all(i["state"] in TERMINAL_STATES for i in items)
        return {
            "job_id": job["job_id"], "preset": job["preset"], "source": job["source"],
            "created_at": job["created_at"], "done": done, "items": items,
        }

    def _prune(self) -> None:
        if len(self._jobs) <= MAX_JOBS_KEPT:
            return
        for job_id in sorted(self._jobs, key=lambda j: self._jobs[j]["created_at"])[: len(self._jobs) - MAX_JOBS_KEPT]:
            for url in self._jobs.pop(job_id)["items"]:
                if self._url_job.get(url) == job_id:
                    self._url_job.pop(url, None)


def submit(registry: JobRegistry, on_enqueue: EnqueueCallback, raw_urls: list, preset: str | None, source: str) -> tuple[int, dict]:
    """Validate a request, record the job and hand it to the queue. Returns (HTTP status, body)."""
    if not isinstance(raw_urls, list) or not raw_urls:
        return 400, {"error": "urls must be a non-empty list"}
    if len(raw_urls) > MAX_URLS_PER_JOB:
        return 400, {"error": f"at most {MAX_URLS_PER_JOB} urls per job"}
    preset = preset or DEFAULT_PRESET
    if preset not in _BY_KEY:
        return 400, {"error": "unknown preset", "presets": sorted(_BY_KEY)}
    urls, rejected = parse_urls(raw_urls)
    if not urls:
        return 400, {"error": "no valid urls", "rejected": rejected}
    job_id = registry.create(urls, preset, source)
    on_enqueue(job_id, urls, preset)
    return 202, {"job_id": job_id, "accepted": urls, "rejected": rejected}


def scan_inbox(inbox: Path, registry: JobRegistry, on_enqueue: EnqueueCallback) -> list[str]:
    """Turn each ``*.urls.txt`` in ``inbox`` into a job, then rename it so it runs once.

    An optional line ``# preset: <key>`` picks the preset; other ``#`` lines are comments.
    """
    job_ids: list[str] = []
    for path in sorted(inbox.glob("*.urls.txt")):
        claimed = path.with_name(f"{path.name}.claimed")
        try:
            path.rename(claimed)  # claim first so a file never becomes two jobs
            text = claimed.read_text(encoding="utf-8-sig")
        except OSError:
            continue  # still being written or locked; try next scan
        preset = None
        urls = []
        for line in text.splitlines():
            line = line.strip()
            if line.lower().startswith("# preset:"):
                preset = line.split(":", 1)[1].strip()
            elif line and not line.startswith("#"):
                urls.append(line)
        status, payload = submit(registry, on_enqueue, urls[:MAX_URLS_PER_JOB], preset, "inbox")
        suffix = payload["job_id"] if status == 202 else "error"
        try:
            claimed.rename(path.with_name(f"{path.name}.{suffix}.done"))
        except OSError:
            pass
        if status == 202:
            job_ids.append(payload["job_id"])
    return job_ids
