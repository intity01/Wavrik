"""Paint one file row."""

from __future__ import annotations

from PyQt6.QtCore import QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFontMetrics, QPainter
from PyQt6.QtWidgets import QStyle, QStyledItemDelegate, QToolTip

from src.ui.theme.paint import centered, colors, draw_icon, draw_mascot, draw_plate, draw_ribbon, draw_ring, font, rounded

from .items import FileItem
from .list_model import ITEM
from .row_layout import BUSY_HEIGHT, HEIGHT, RowLayout, retry_text
from .thumbs import picture
from .words import t

_CENTER = Qt.AlignmentFlag.AlignCenter
_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
_RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter


class RowDelegate(QStyledItemDelegate):
    """The view holds what is open, hovered and reached by keyboard."""

    def sizeHint(self, option, index) -> QSize:
        item = index.data(ITEM)
        return QSize(200, BUSY_HEIGHT if item and item.busy else HEIGHT)

    def helpEvent(self, event, view, _option, index) -> bool:
        item, action = view.hit(event.pos())
        names = {"stop": t("row.stop"), "more": t("row.more"), "retry": retry_text(item) if item else ""}
        QToolTip.showText(event.globalPos(), names.get(action) or (item.title if item else ""), view)
        return True

    def paint(self, painter: QPainter, option, index) -> None:
        item = index.data(ITEM)
        if item is None:
            return
        view, c = self.parent(), colors()
        rect = QRect(option.rect)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        focused = view.keyboard and view.hasFocus() and index == view.currentIndex()
        is_open = any(one is item for one in view.marked)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if is_open or hovered:
            draw_plate(painter, QRectF(rect), "soft" if is_open else "surface_hover")
        layout = RowLayout(item, rect)
        self._thumb(painter, item, layout, c["bg"] if is_open else c["soft"])
        self._text(painter, item, layout)
        if item.busy:
            self._progress(painter, item, layout)
        self._buttons(painter, item, layout, (hovered or focused or is_open, view.hot if hovered else ""))
        if is_open and len(view.marked) > 1:  # Chosen for a group job, not only open: a bar marks it.
            painter.fillRect(rect.x(), rect.y() + 8, 4, rect.height() - 16, QColor(c["accent"]))
        if focused:
            draw_ring(painter, QRectF(rect), c["accent"])
        painter.restore()

    def _thumb(self, painter: QPainter, item: FileItem, layout: RowLayout, ground: str) -> None:
        c, box = colors(), QRectF(layout.thumb)
        painter.save()
        painter.setClipPath(rounded(box, 4))
        painter.fillRect(box, QColor(c["border"] if item.state == "read" else ground))
        image = None if item.state == "fail" else picture(item.thumb, layout.thumb.size(), painter.device().devicePixelRatioF())
        if pose := item.pose(bool(image)):
            draw_mascot(painter, pose, box.adjusted(7, 2, -7, -2), self.parent().motion.frame_in(layout.thumb, pose))
        elif image:
            painter.drawPixmap(layout.thumb.topLeft(), image)
        elif item.state != "read":
            draw_icon(painter, "note" if item.sound else "film", centered(box, 18), c["text_muted"])
        painter.restore()

    def _text(self, painter: QPainter, item: FileItem, layout: RowLayout) -> None:
        c = colors()
        _line(painter, layout.title, item.title, font(15, True), c["text"])
        tone = c["danger"] if item.state == "fail" else c["success"] if item.is_new and item.state == "ok" else c["text_muted"]
        _line(painter, layout.detail, item.detail(), font(13), tone)
        if item.state == "ok" and item.key:
            painter.setFont(font(15, True))
            painter.setPen(QColor(c["text"]))
            painter.drawText(layout.side, _LEFT, item.key)

    def _progress(self, painter: QPainter, item: FileItem, layout: RowLayout) -> None:
        c = colors()
        draw_ribbon(painter, QRectF(layout.ribbon), 1, c["border"])
        part = 0.06 if item.state != "load" else max(0.02, item.percent / 100)
        draw_ribbon(painter, QRectF(layout.ribbon), part, c["accent"])
        if item.state == "load" and not item.tool:
            painter.setFont(font(15))
            painter.setPen(QColor(c["text"]))
            painter.drawText(layout.side, _RIGHT, f"{int(item.percent)}%")

    def _buttons(self, painter: QPainter, item: FileItem, layout: RowLayout, state: tuple[bool, str]) -> None:
        c, (active, hot) = colors(), state
        for name, box in layout.buttons.items():
            if name == hot:
                draw_plate(painter, QRectF(box), "border")
            if name == "retry":
                painter.setFont(font(15, True))
                painter.setPen(QColor(c["accent"]))
                painter.drawText(box, _CENTER, retry_text(item))
            elif name == "stop" or active:
                draw_icon(painter, "x" if name == "stop" else "more", centered(QRectF(box), 18), c["text"])


def _line(painter: QPainter, box: QRect, text: str, used, color: str) -> None:
    painter.setFont(used)
    painter.setPen(QColor(color))
    painter.drawText(box, _LEFT, QFontMetrics(used).elidedText(text, Qt.TextElideMode.ElideRight, box.width()))
