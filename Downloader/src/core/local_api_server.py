"""Loopback-only HTTP server for the opt-in local API.

Every request needs the token from ``<appData>/local_api_token.txt``; requests from
browsers (an ``Origin`` header) or for another host name are refused.
"""

from __future__ import annotations

import hmac
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from src.core.local_api import MAX_BODY_BYTES, EnqueueCallback, JobRegistry, submit
from src.domain.presets import _BY_KEY

_ALLOWED_HOSTS = {"127.0.0.1", "localhost"}


def load_or_create_token(app_data_dir: Path) -> str:
    path = Path(app_data_dir) / "local_api_token.txt"
    try:
        token = path.read_text(encoding="utf-8").strip()
        if len(token) >= 32:
            return token
    except OSError:
        pass
    token = secrets.token_urlsafe(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(token, encoding="utf-8")
    return token


class _Handler(BaseHTTPRequestHandler):
    server: "LocalApiServer"
    server_version = "WavrikLocalAPI/1"

    def log_message(self, fmt: str, *args) -> None:  # keep tokens and URLs out of stderr
        return

    def _send(self, status: int, body: dict) -> None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _authorized(self) -> bool:
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
        if host not in _ALLOWED_HOSTS:  # blocks DNS-rebinding from web pages
            self._send(403, {"error": "forbidden host"})
            return False
        if self.headers.get("Origin"):  # browsers send Origin; scripts and n8n do not need to
            self._send(403, {"error": "browser requests are not allowed"})
            return False
        auth = self.headers.get("Authorization", "")
        token = auth[7:] if auth.startswith("Bearer ") else ""
        if not hmac.compare_digest(token.encode(), self.server.token.encode()):
            self._send(401, {"error": "missing or wrong token"})
            return False
        return True

    def do_GET(self) -> None:
        if not self._authorized():
            return
        if self.path == "/health":
            self._send(200, {"ok": True, "presets": sorted(_BY_KEY)})
            return
        if self.path.startswith("/jobs/"):
            job = self.server.registry.get(self.path[len("/jobs/"):])
            self._send(200, job) if job else self._send(404, {"error": "job not found"})
            return
        self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        if not self._authorized():
            return
        if self.path != "/jobs":
            self._send(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send(413 if length > MAX_BODY_BYTES else 400, {"error": "bad body size"})
            return
        try:
            body = json.loads(self.rfile.read(length))
        except (ValueError, UnicodeDecodeError):
            self._send(400, {"error": "body must be JSON"})
            return
        if not isinstance(body, dict):
            self._send(400, {"error": "body must be a JSON object"})
            return
        status, payload = submit(self.server.registry, self.server.on_enqueue, body.get("urls"), body.get("preset"), "api")
        self._send(status, payload)


class LocalApiServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, token: str, registry: JobRegistry, on_enqueue: EnqueueCallback):
        super().__init__(("127.0.0.1", port), _Handler)
        self.token, self.registry, self.on_enqueue = token, registry, on_enqueue
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self.serve_forever, name="wavrik-local-api", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self.shutdown()
        self.server_close()
        if self._thread:
            self._thread.join(timeout=2)


