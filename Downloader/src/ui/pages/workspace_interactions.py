"""Non-worker interactions for the workspace page."""

from __future__ import annotations

from src.core.parser import normalizeUrl, parseImportFile, parseImportText
from src.ui.components.banners import ClipboardBanner, PlaylistBanner, UpdateBanner
from src.ui.i18n import tr


class WorkspaceInteractionMixin:
    def _onPlaylistDetected(self, url: str, title: str, count: int, entries: list) -> None:
        self._removeCard(url)
        current = getattr(self, "_playlistBanner", None)
        if current:
            current.deleteLater()
        banner = PlaylistBanner(title, count)
        banner.setLanguage(getattr(self, "_lang", "en"))
        urls = [item.get("url", "") for item in entries]
        banner.addAllRequested.connect(lambda: self.addUrls(urls))
        banner.dismissed.connect(banner.deleteLater)
        self.bannerArea.addWidget(banner)
        self._playlistBanner = banner

    def showClipboardBanner(self, url: str) -> None:
        if normalizeUrl(url) in self._cards:
            return
        current = getattr(self, "_clipboardBanner", None)
        if current:
            current.deleteLater()
        banner = ClipboardBanner(url)
        banner.setLanguage(getattr(self, "_lang", "en"))
        banner.addRequested.connect(self.addUrl)
        banner.dismissed.connect(banner.deleteLater)
        self.bannerArea.addWidget(banner)
        self._clipboardBanner = banner

    def showUpdateBanner(self, info, view_callback) -> None:
        current = getattr(self, "_updateBanner", None)
        if current:
            current.deleteLater()
        banner = UpdateBanner(info)
        banner.setLanguage(getattr(self, "_lang", "en"))
        banner.viewRequested.connect(view_callback)
        banner.dismissed.connect(banner.deleteLater)
        self.bannerArea.addWidget(banner)
        self._updateBanner = banner

    def _onDownloadAll(self) -> None:
        self._downloadAllPending = True
        for card in list(self._cards.values()):
            if card.isDownloadable():
                card.beginDownload()

    def _applyPresetToQueued(self, preset_key: str) -> None:
        for card in self._cards.values():
            card.setPreset(preset_key)

    def _applyEngineToQueued(self, engine: str) -> None:
        for card in self._cards.values():
            card.setEngine(engine)

    def _updateEmptyState(self) -> None:
        has_items = bool(self._cards)
        self.queueContainer.setVisible(has_items)
        self.emptyState.setVisible(not has_items)
        lang = getattr(self, "_lang", "en")
        count = len(self._cards)
        tpl = tr("dl.queue_count_1" if count == 1 else "dl.queue_count", lang)
        self.queueCount.setText(tpl.replace("{count}", str(count)))
        can_download = any(card.canQueueDownload() for card in self._cards.values())
        self.downloadOptions.setQueueState(len(self._cards), can_download)

    def dragEnterEvent(self, event) -> None:
        mime = event.mimeData()
        if mime.hasUrls() or mime.hasText():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        mime = event.mimeData()
        if mime.hasUrls():
            for item in mime.urls():
                path = item.toLocalFile()
                if item.isLocalFile() and path.lower().endswith(".txt"):
                    self.addUrls(parseImportFile(path))
        elif mime.hasText():
            self.addUrls(parseImportText(mime.text()))

    def _cleanup(self) -> None:
        workers = [*self._metaWorkers.values(), *self._downloadWorkers.values()]
        for worker in workers:
            worker.cancel()
        self._metaPool.clear()
        self._downloadPool.clear()
        self._metaPool.waitForDone(2000)
        self._downloadPool.waitForDone(2000)

    def addApiUrls(self, urls: list[str], preset_key: str) -> list[tuple[str, str]]:
        """Queue local-API URLs to start once metadata is ready; return (url, reason) for skipped ones."""
        rejected: list[tuple[str, str]] = []
        for raw in urls:
            url = normalizeUrl(raw)
            if not url or url in self._cards:
                rejected.append((url or raw, "already_in_queue" if url else "invalid_url"))
                continue
            self._autoStartUrls.add(url)
            self._createCard(url, preset_key)
        self._updateEmptyState()
        return rejected

    def _onMetaReady(self, url: str, metadata: dict) -> None:
        card = self._cards.get(url)
        if card:
            card.setMeta(url, metadata)
        self._metaWorkers.pop(url, None)

    def _onThumbnailReady(self, url: str, pixmap) -> None:
        card = self._cards.get(url)
        if card:
            card.setThumbnail(pixmap)

    def _onProgress(self, url: str, percent: float, speed: str, eta: str) -> None:
        card = self._cards.get(url)
        if card:
            card.updateProgress(percent, speed, eta)
