"""Independent cancellable download session per job."""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from src.core.parser import validateUrl
from src.core.sign_in import cookie_options

from .audio_batch import download_all
from .clip_names import clip_title
from .cobalt_client import CobaltClient
from .cobalt_downloader import CobaltDownloader
from .cobalt_security import cobalt_ready
from .download_files import map_entries, metadata, resolve_output, resolve_thumbnail
from .download_support import DownloadCancelled
from .models import DownloadPreset, DownloadResult, JobState
from .native_downloader import NativeDownloader, native_kind
from .post_items import split_item
from .turbo_settings import TurboSettings
from .utils import percent
from .yt_download import download as download_ytdlp
from .yt_options import YtDownloadSettings, metadataOptions


class MediaDownloader:
    def __init__(self, logger=None, config=None):
        self.logger = logger
        self.config = config
        self._cancel = threading.Event()
        self.lastDownloadedFile: Path | None = None
        self._native: NativeDownloader | None = None

    def newSession(self) -> MediaDownloader:
        return MediaDownloader(self.logger, self.config)

    def validateUrl(self, url: str) -> bool:
        return validateUrl(url)

    def _new_native(self) -> NativeDownloader:
        return NativeDownloader(self._cancel, self.logger, TurboSettings.from_config(self.config))

    def cancelDownload(self) -> None:
        self._cancel.set()
        if self._native:
            self._native.cancel()

    def inspect(self, url: str, cookie_file: str | None = None) -> dict:
        import yt_dlp

        settings = YtDownloadSettings.from_config(self.config)
        cookie = settings.cookie_file if cookie_file is None else cookie_file
        url, chosen = split_item(url)
        options = metadataOptions(cookie, socket_timeout=settings.socket_timeout) | chosen
        with cookie_options(self.config, url) as cookies, yt_dlp.YoutubeDL(cookies | options) as ydl:
            info = ydl.extract_info(url, download=False)
        entries = list(info.get("entries") or []) if info else []
        if entries:
            return {
                "type": "playlist", "title": clip_title(info) or "Playlist",
                "count": len(entries), "entries": map_entries(entries),
            }
        return {"type": "video", "metadata": metadata(info or {})}

    def getVideoInfo(self, url: str, cookieFile: str | None = None) -> dict | None:
        try:
            res = self.inspect(url, cookieFile)
            return res.get("metadata") if res.get("type") == "video" else None
        except Exception:  # noqa: BLE001 - provider failures become a safe UI result.
            return None

    def detectContentType(self, url: str) -> dict:
        try:
            res = self.inspect(url)
            return res if res["type"] == "playlist" else {"type": "video"}
        except Exception:  # noqa: BLE001 - provider failures become a safe UI result.
            return {"type": "video"}

    def download(
        self, url: str, output_dir: Path, preset: DownloadPreset,
        progress_callback: Callable | None = None, engine: str = "auto",
    ) -> DownloadResult:
        selected = engine if engine in {"auto", "cobalt", "native", "yt-dlp"} else "auto"
        is_audio = getattr(preset.media_type, "value", preset.media_type) == "audio"
        if is_audio and preset.container == "all":
            return self._download_all_audio_formats(url, output_dir, preset, progress_callback, selected)
        if selected == "native" or (selected == "auto" and native_kind(url)):
            self._native = self._new_native()
            res = self._native.download(url, output_dir, preset, progress_callback)
            if res.success:
                self.lastDownloadedFile = res.file_path
            if selected == "native" or res.success or res.state == JobState.CANCELLED:
                return res
        if selected == "cobalt" or (selected == "auto" and cobalt_ready(self.config)):
            res = self._cobalt_download(url, output_dir, preset, progress_callback)
            if res.success:
                self.lastDownloadedFile = res.file_path
                return res
            if selected == "cobalt" or res.state == JobState.CANCELLED:
                return res
        return self._download_ytdlp(url, output_dir, preset, progress_callback)

    def _cobalt_download(self, url: str, out_dir: Path, preset: DownloadPreset, cb: Callable | None) -> DownloadResult:
        cfg = self.config or {}
        client = CobaltClient(base_url=cfg.get("cobaltUrl", "https://api.cobalt.tools/"), api_key=cfg.get("cobaltApiKey", ""))
        return CobaltDownloader(self._cancel, client, self.logger).download(url, out_dir, preset, cb)

    def _download_ytdlp(self, url, output_dir, preset, progress_callback=None) -> DownloadResult:
        return download_ytdlp(self, url, output_dir, preset, progress_callback)

    def _download_all_audio_formats(self, url, out, preset, cb=None, engine="auto") -> DownloadResult:
        return download_all(self, url, out, cb, engine)

    def _progress_hook(self, callback: Callable | None) -> Callable:
        def hook(data: dict) -> None:
            if self._cancel.is_set():
                raise DownloadCancelled()
            if callback:
                self._report_progress(callback, data)

        return hook

    def _postprocessor_hook(self) -> Callable:
        def hook(_data: dict) -> None:
            if self._cancel.is_set():
                raise DownloadCancelled()

        return hook

    @staticmethod
    def _report_progress(callback: Callable, data: dict) -> None:
        status = data.get("status")
        if status == "downloading":
            callback({"status": "downloading", "percent": percent(data), "speed": data.get("_speed_str") or "—", "eta": data.get("_eta_str") or "—"})
        elif status == "finished":
            callback({"status": "processing", "percent": 100.0, "speed": "", "eta": ""})

    def _resolve_output(self, folder, info, preset, started):
        return resolve_output(folder, info, preset, started)

    def _resolve_thumbnail(self, folder, started):
        return resolve_thumbnail(folder, started)

    def _native_kind(self, url: str):
        return native_kind(url)
