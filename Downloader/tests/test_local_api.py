"""Local API: auth, validation, job tracking, watch folder and queue wiring."""

from __future__ import annotations

import http.client
import json

import pytest

from src.core.local_api import MAX_URLS_PER_JOB, JobRegistry, scan_inbox
from src.core.local_api_server import LocalApiServer, load_or_create_token

TOKEN = "t" * 43


@pytest.fixture
def api():
    calls = []
    registry = JobRegistry()
    server = LocalApiServer(0, TOKEN, registry, lambda *a: calls.append(a))
    server.start()
    yield server, registry, calls
    server.stop()


def _req(server, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=5)
    hdrs = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    hdrs.update(headers or {})
    data = json.dumps(body).encode() if body is not None else None
    conn.request(method, path, body=data, headers=hdrs)
    resp = conn.getresponse()
    payload = json.loads(resp.read() or b"{}")
    conn.close()
    return resp.status, payload


def test_binds_to_loopback_only(api):
    server, _, _ = api
    assert server.server_address[0] == "127.0.0.1"


@pytest.mark.parametrize("headers, status", [
    ({"Authorization": ""}, 401),
    ({"Authorization": "Bearer wrong"}, 401),
    ({"Host": "evil.example:47821"}, 403),
    ({"Origin": "https://evil.example"}, 403),
])
def test_rejects_unauthorized_requests(api, headers, status):
    server, _, calls = api
    code, _ = _req(server, "POST", "/jobs", {"urls": ["https://youtu.be/a"]}, headers)
    assert code == status
    assert calls == []


def test_post_job_queues_valid_urls_and_reports_rejects(api):
    server, registry, calls = api
    code, body = _req(server, "POST", "/jobs", {
        "urls": ["https://youtu.be/a", "not a url", "https://youtu.be/a", "file:///c:/x"],
        "preset": "audio_flac_lossless",
    })
    assert code == 202
    assert body["accepted"] == ["https://youtu.be/a"]
    assert [r["reason"] for r in body["rejected"]] == ["invalid_url", "duplicate_in_request", "invalid_url"]
    assert calls == [(body["job_id"], ["https://youtu.be/a"], "audio_flac_lossless")]


@pytest.mark.parametrize("body", [
    {"urls": []},
    {"urls": "https://youtu.be/a"},
    {"urls": ["https://youtu.be/a"], "preset": "nope"},
    {"urls": [f"https://youtu.be/{i}" for i in range(MAX_URLS_PER_JOB + 1)]},
    ["https://youtu.be/a"],
])
def test_post_job_validates_body(api, body):
    server, _, calls = api
    code, _ = _req(server, "POST", "/jobs", body)
    assert code == 400
    assert calls == []


def test_get_job_tracks_state_until_done(api):
    server, registry, _ = api
    _, body = _req(server, "POST", "/jobs", {"urls": ["https://youtu.be/a", "https://youtu.be/b"]})
    job_id = body["job_id"]
    registry.update("https://youtu.be/a", "downloading", "50%")
    registry.update("https://youtu.be/b", "rejected", "already_in_queue")
    code, job = _req(server, "GET", f"/jobs/{job_id}")
    assert code == 200 and job["done"] is False
    registry.update("https://youtu.be/a", "completed", "", "C:/out/a.mp3")
    _, job = _req(server, "GET", f"/jobs/{job_id}")
    assert job["done"] is True
    assert job["items"][0]["file_path"] == "C:/out/a.mp3"
    assert _req(server, "GET", "/jobs/unknown")[0] == 404


def test_token_is_created_once_and_reused(tmp_path):
    first = load_or_create_token(tmp_path)
    assert len(first) >= 32
    assert load_or_create_token(tmp_path) == first


def test_inbox_file_becomes_one_job(tmp_path):
    calls = []
    registry = JobRegistry()
    (tmp_path / "batch.urls.txt").write_text(
        "# preset: video_mp4_720\n# comment\nhttps://youtu.be/a\n\nhttps://youtu.be/b\n", encoding="utf-8",
    )
    (tmp_path / "bad.urls.txt").write_text("nothing here\n", encoding="utf-8")
    job_ids = scan_inbox(tmp_path, registry, lambda *a: calls.append(a))
    assert len(job_ids) == 1
    assert calls == [(job_ids[0], ["https://youtu.be/a", "https://youtu.be/b"], "video_mp4_720")]
    assert not list(tmp_path.glob("*.urls.txt"))
    assert (tmp_path / f"batch.urls.txt.{job_ids[0]}.done").exists()
    assert (tmp_path / "bad.urls.txt.error.done").exists()
    assert scan_inbox(tmp_path, registry, lambda *a: calls.append(a)) == []


def test_workspace_api_urls_autostart_and_report_state(qtbot_free_app, workspace):
    from src.ui.local_api_controller import LocalApiController

    controller = LocalApiController(workspace, workspace._cfg, _NullLog())
    job_id = controller.registry.create(["https://youtu.be/a", "https://youtu.be/b"], "audio_mp3_320", "api")
    workspace.addUrl("https://youtu.be/b")  # already queued by hand
    controller._enqueue(job_id, ["https://youtu.be/a", "https://youtu.be/b"], "audio_mp3_320")
    started = []
    workspace._startDownload = lambda url, preset, engine="auto": started.append((url, preset))
    workspace._cards["https://youtu.be/a"].downloadRequested.disconnect()
    workspace._cards["https://youtu.be/a"].downloadRequested.connect(workspace._startDownload)
    workspace._onStatus("https://youtu.be/a", "ready", "Ready")
    assert started == [("https://youtu.be/a", "audio_mp3_320")]
    states = {i["url"]: i["state"] for i in controller.registry.get(job_id)["items"]}
    assert states == {"https://youtu.be/a": "ready", "https://youtu.be/b": "rejected"}


class _NullLog:
    def info(self, *_):
        pass

    def error(self, *_):
        pass


@pytest.fixture
def qtbot_free_app():
    from PyQt6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


@pytest.fixture
def workspace(qtbot_free_app, tmp_path, monkeypatch):
    from src.core.config import Config
    from src.ui.pages import workspace_jobs
    from src.ui.pages.workspace_page import WorkspaceInterface

    monkeypatch.setattr(workspace_jobs, "startMetadata", lambda page, url: None)
    cfg = Config(app_data_dir=tmp_path)
    page = WorkspaceInterface(downloader=None, historyManager=None, config=cfg)
    yield page
    page.deleteLater()


def test_end_to_end_through_main_window(qtbot, config, logger, fake_downloader, history):
    """HTTP POST -> queue card -> automatic download -> job reported done with a file path."""
    from unittest.mock import MagicMock

    from src.core.updater import UpdateManager
    from src.ui.main_window import MediaDownloaderUI

    config.update(localApiEnabled=True, localApiPort=47999)
    tray = MagicMock()
    tray.isAvailable.return_value = False
    window = MediaDownloaderUI(config, logger, fake_downloader, UpdateManager("2.3.0", "o/r", logger), tray, history)
    qtbot.addWidget(window)
    api = window._localApi
    assert api is not None and api.server.server_address == ("127.0.0.1", 47999)
    token = (config.appDataDir / "local_api_token.txt").read_text(encoding="utf-8")

    conn = http.client.HTTPConnection("127.0.0.1", 47999, timeout=5)
    conn.request("POST", "/jobs", body=json.dumps({"urls": ["https://example.com/clip"], "preset": "audio_mp3_320"}),
                 headers={"Authorization": f"Bearer {token}"})
    resp = conn.getresponse()
    job_id = json.loads(resp.read())["job_id"]
    assert resp.status == 202

    qtbot.waitUntil(lambda: api.registry.get(job_id)["done"], timeout=10000)
    item = api.registry.get(job_id)["items"][0]
    assert item["state"] == "completed", item
    assert item["file_path"].endswith("example.mp3")
    assert "https://example.com/clip" in window.pageWorkspace._cards
    window.cleanup()
    assert window._localApi.server is None
