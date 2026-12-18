"""Non-worker interactions for the workspace page."""

from __future__ import annotations

from src.core.parser import normalizeUrl, parseImportFile, parseImportText
from src.ui.components.banners import ClipboardBanner, PlaylistBanner, UpdateBanner
from src.ui.i18n import tr


class WorkspaceInteractionMixin:
    def _onPlaylistDetected(self, url: str, title: str, count: int, entries: list) -> None:
        self._removeCard(url)
        banner = PlaylistBanner(title, count)
        urls = [item.get("url", "") for item in entries]
        banner.addAllRequested.connect(lambda: self.addUrls(urls))
        self._showBanner("_playlistBanner", banner)

    def showClipboardBanner(self, url: str) -> None:
        if normalizeUrl(url) in self._cards:
            return
        banner = ClipboardBanner(url)
        banner.addRequested.connect(self.addUrl)
        self._showBanner("_clipboardBanner", banner)

    def showUpdateBanner(self, info, view_callback) -> None:
        banner = UpdateBanner(info)
        banner.viewRequested.connect(view_callback)
        self._showBanner("_updateBanner", banner)

    def _showBanner(self, name: str, banner) -> None:
        self._closeBanner(name)
        banner.setLanguage(getattr(self, "_lang", "en"))
        banner.dismissed.connect(lambda: self._closeBanner(name))
        self.bannerArea.addWidget(banner)
        setattr(self, name, banner)

    def _closeBanner(self, name: str) -> None:
        """Forget the banner before deleting it, so later calls never touch a dead widget."""
        current = getattr(self, name, None)
        if current:
            setattr(self, name, None)
            current.deleteLater()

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
