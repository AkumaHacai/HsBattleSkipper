# -*- coding: utf-8 -*-
"""
Hearthstone-style overlay "Skip Battle" button (PySide6).
Всё отрисовано кодом (QPainter) — без файлов-ассетов.

Запуск:  pip install PySide6  ->  python overlay_button.py
Настройка: см. CONFIG ниже.
"""
import sys
import math

from PySide6.QtCore import Qt, QPoint, QPointF, QRectF, Signal, QTimer
from PySide6.QtGui import (QPainter, QColor, QRadialGradient, QLinearGradient,
                           QConicalGradient, QFont, QPainterPath, QPen,
                           QPolygonF, QFontMetrics)
from PySide6.QtWidgets import QApplication, QWidget

CONFIG = {
    "size": 160,                 # диаметр кнопки, px (масштабируется всё)
    "glow": "#45d5ff",           # цвет магического свечения
    "tooltip": ("Автоматически пропускает анимацию следующего боя "
                "и переходит к Фазе Вербовки."),
    "loading_seconds": 2.5,     # демо: сколько крутится спиннер до "галочки"
    "start_pos": (300, 300),     # стартовая позиция на экране
}

RUNES = "ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈ"


def _c(hex_str, alpha=255):
    c = QColor(hex_str)
    c.setAlpha(alpha)
    return c


class ParchmentTooltip(QWidget):
    """Пергаментный тултип: отдельное окно, прозрачное для мыши."""

    # нормированный контур свитка (х, у в долях ширины/высоты)
    EDGE = [(.01, .04), (.09, 0), (.32, .02), (.56, 0), (.79, .03), (.97, .01),
            (1.0, .13), (.98, .36), (1.0, .61), (.97, .87), (.99, .97),
            (.84, 1.0), (.59, .98), (.34, 1.0), (.11, .97), (0, .99),
            (.02, .74), (0, .44), (.03, .17)]

    def __init__(self, text, scale=1.0):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool |
                         Qt.WindowStaysOnTopHint | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._text = text
        self._scale = scale
        self._font = QFont("Georgia", max(8, round(10 * scale)))
        self._pad = round(20 * scale)
        w = round(270 * scale)
        fm = QFontMetrics(self._font)
        rect = fm.boundingRect(0, 0, w - 2 * self._pad, 10000,
                               Qt.TextWordWrap, text)
        self.resize(w, rect.height() + 2 * self._pad)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width() - 6, self.height() - 8
        poly = QPolygonF([QPointF(3 + x * w, 2 + y * h) for x, y in self.EDGE])
        path = QPainterPath()
        path.addPolygon(poly)
        path.closeSubpath()
        # тень
        p.fillPath(path.translated(0, 4), _c("#000000", 110))
        # пергамент
        g = QLinearGradient(0, 0, w, h)
        g.setColorAt(0.0, QColor("#f2e4bd"))
        g.setColorAt(0.55, QColor("#e6d3a2"))
        g.setColorAt(1.0, QColor("#d5bf87"))
        p.fillPath(path, g)
        p.setPen(QPen(_c("#a08650", 160), 1))
        p.drawPath(path)
        # текст
        p.setPen(QColor("#3c2a14"))
        p.setFont(self._font)
        p.drawText(QRectF(self._pad, self._pad,
                          self.width() - 2 * self._pad,
                          self.height() - 2 * self._pad),
                   self._text, Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap)


class SkipButton(QWidget):
    """Круглая деревянная кнопка с бронзовой окантовкой и рунами."""
    clicked = Signal()

    def __init__(self, size=160, glow="#45d5ff", tooltip=""):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool |
                         Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)

        self._size = size
        self._glow = QColor(glow)
        self._margin = round(size * 0.18)          # поле под свечение
        self.tooltip_enabled = True                # выключается в настройках
        self._hovered = False
        self._pressed = False
        self._mode = "idle"          # idle | loading | done
        self._spin_angle = 0
        self._spin_timer = QTimer(self)
        self._spin_timer.setInterval(16)
        self._spin_timer.timeout.connect(self._spin_tick)
        self._drag_origin = None
        self._win_origin = None
        self._moved = False

        total = size + 2 * self._margin
        self.resize(total, total)
        self._tip = ParchmentTooltip(tooltip, scale=size / 160.0)

    def set_tooltip(self, text):
        """Заменить текст пергаментной подсказки (напр. при смене языка)."""
        self._tip = ParchmentTooltip(text, scale=self._size / 160.0)

    # ---------- геометрия ----------
    def _center(self):
        return QPointF(self.width() / 2.0, self.height() / 2.0)

    def _inside_circle(self, pos):
        d = pos - self._center()
        return math.hypot(d.x(), d.y()) <= self._size / 2.0

    # ---------- мышь ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self._inside_circle(e.position()):
            self._pressed = True
            self._moved = False
            self._drag_origin = e.globalPosition().toPoint()
            self._win_origin = self.pos()
            self.update()

    def mouseMoveEvent(self, e):
        hov = self._inside_circle(e.position())
        if hov != self._hovered:
            self._hovered = hov
            self._show_tip(hov)
            self.update()
        if self._pressed:
            delta = e.globalPosition().toPoint() - self._drag_origin
            if delta.manhattanLength() > 4:
                self._moved = True
            self.move(self._win_origin + delta)
            self._place_tip()

    def mouseReleaseEvent(self, e):
        if self._pressed:
            self._pressed = False
            self.update()
            if not self._moved:
                self.clicked.emit()

    def leaveEvent(self, _):
        self._hovered = False
        self._pressed = False
        self._show_tip(False)
        self.update()

    def _show_tip(self, show):
        if show and self.tooltip_enabled:
            self._place_tip()
            self._tip.show()
        else:
            self._tip.hide()

    def _place_tip(self):
        g = self.geometry()
        self._tip.move(g.right() + 8,
                       g.center().y() - self._tip.height() // 2)

    # ---------- отрисовка ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = self._size
        c = self._center()
        glow = self._glow

        # аура при наведении
        if self._hovered:
            g = QRadialGradient(c, s * 0.75)
            g.setColorAt(0.0, _c(glow.name(), 70))
            g.setColorAt(0.45, _c(glow.name(), 34))
            g.setColorAt(1.0, _c(glow.name(), 0))
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawEllipse(c, s * 0.75, s * 0.75)

        # "вдавливание"
        press_dy = s * 0.02 if self._pressed else 0.0
        p.save()
        p.translate(0, press_dy)

        # тень под кнопкой
        sh = QRadialGradient(QPointF(c.x(), c.y() + s * 0.06), s * 0.55)
        sh.setColorAt(0, _c("#000000", 150 if not self._pressed else 90))
        sh.setColorAt(1, _c("#000000", 0))
        p.setPen(Qt.NoPen)
        p.setBrush(sh)
        p.drawEllipse(QPointF(c.x(), c.y() + s * 0.05), s * 0.55, s * 0.52)

        # бронзовое кольцо
        ring = QConicalGradient(c, 210)
        for pos, col in [(0.0, "#7c5c28"), (0.13, "#c9a052"), (0.25, "#8a6830"),
                         (0.38, "#e2c070"), (0.5, "#7c5c28"), (0.63, "#a8823e"),
                         (0.75, "#6b4e20"), (0.88, "#d4ab5c"), (1.0, "#7c5c28")]:
            ring.setColorAt(pos, QColor(col))
        p.setBrush(ring)
        p.drawEllipse(c, s / 2.0, s / 2.0)
        # фаска кольца
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(_c("#ffebb4", 130), max(1.0, s * 0.012)))
        p.drawEllipse(c, s / 2.0 - s * 0.012, s / 2.0 - s * 0.012)
        p.setPen(QPen(_c("#281604", 190), max(1.0, s * 0.015)))
        p.drawEllipse(c, s / 2.0, s / 2.0)

        # руны по кольцу
        rune_r = s * 0.43
        f = QFont("Segoe UI Historic", max(6, round(s * 0.075)))
        f.setBold(True)
        p.setFont(f)
        if self._hovered:
            p.setPen(QPen(glow))
        else:
            p.setPen(QPen(QColor("#4e3a16")))
        n = len(RUNES)
        for i, ch in enumerate(RUNES):
            ang = (360.0 / n) * i
            p.save()
            p.translate(c)
            p.rotate(ang)
            p.translate(0, -rune_r)
            if self._hovered:  # лёгкое "свечение" — подложка
                p.save()
                p.setPen(QPen(_c(glow.name(), 90)))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    p.drawText(QRectF(-12 + dx, -12 + dy, 24, 24),
                               Qt.AlignCenter, ch)
                p.restore()
            p.drawText(QRectF(-12, -12, 24, 24), Qt.AlignCenter, ch)
            p.restore()

        # деревянный диск
        wood_r = s / 2.0 - s * 0.13
        wg = QRadialGradient(QPointF(c.x() - s * 0.09, c.y() - s * 0.13), wood_r * 1.6)
        wg.setColorAt(0.0, QColor("#7a5530"))
        wg.setColorAt(0.45, QColor("#5d3f20"))
        wg.setColorAt(0.78, QColor("#452c12"))
        wg.setColorAt(1.0, QColor("#33200c"))
        p.setPen(QPen(_c("#3a2810"), max(1.0, s * 0.012)))
        p.setBrush(wg)
        p.drawEllipse(c, wood_r, wood_r)
        # годовые кольца
        p.setPen(QPen(_c("#1e1004", 70), max(1.0, s * 0.008)))
        p.setBrush(Qt.NoBrush)
        gc = QPointF(c.x() - s * 0.05, c.y() - s * 0.07)
        p.save()
        p.setClipPath(self._circle_path(c, wood_r))
        r = s * 0.05
        while r < wood_r * 1.5:
            p.drawEllipse(gc, r, r * 0.96)
            r += s * 0.055
        p.restore()

        # затемнение при нажатии
        if self._pressed:
            p.setPen(Qt.NoPen)
            p.setBrush(_c("#000000", 60))
            p.drawEllipse(c, s / 2.0, s / 2.0)

        # иконка: >> / спиннер / галочка
        if self._mode == "loading":
            self._draw_spinner(p, c, s, glow)
        elif self._mode == "done":
            self._draw_check(p, c, s, glow)
        else:
            self._draw_chevrons(p, c, s, glow)
        p.restore()

    @staticmethod
    def _circle_path(center, radius):
        path = QPainterPath()
        path.addEllipse(center, radius, radius)
        return path

    def _draw_chevrons(self, p, c, s, glow):
        w, h = s * 0.19, s * 0.275
        gap = s * 0.115

        def chevron(cx):
            return QPolygonF([
                QPointF(cx - w / 2, c.y() - h / 2),
                QPointF(cx - w / 2 + w * 0.42, c.y() - h / 2),
                QPointF(cx + w / 2, c.y()),
                QPointF(cx - w / 2 + w * 0.42, c.y() + h / 2),
                QPointF(cx - w / 2, c.y() + h / 2),
                QPointF(cx - w / 2 + w * 0.58, c.y()),
            ])

        polys = [chevron(c.x() - gap / 2 - w * 0.12), chevron(c.x() + gap / 2 + w * 0.30)]
        path = QPainterPath()
        for poly in polys:
            path.addPolygon(poly)
            path.closeSubpath()

        # свечение вокруг иконки
        alpha = 120 if self._hovered else 70
        for width, a in ((s * 0.09, alpha // 3), (s * 0.05, alpha // 2), (s * 0.02, alpha)):
            p.setPen(QPen(_c(glow.name(), a), width,
                          Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

        lg = QLinearGradient(0, c.y() - h / 2, 0, c.y() + h / 2)
        lg.setColorAt(0.0, QColor("#d8f6ff"))
        lg.setColorAt(0.45, QColor("#64d9ff"))
        lg.setColorAt(1.0, QColor("#1a8cc9"))
        p.setPen(Qt.NoPen)
        p.setBrush(lg)
        p.drawPath(path)

    # ---- анимация клика: >> -> спиннер -> галочка -> >> ----
    def start_loading(self, auto_finish_ms=None):
        """Клик: иконка превращается в две крутящиеся дуги.
        В плагине вызывайте finish() когда соединение восстановлено;
        auto_finish_ms — только для демо."""
        if self._mode != "idle":
            return
        self._mode = "loading"
        self._spin_angle = 0
        self._spin_timer.start()
        if auto_finish_ms is not None:
            QTimer.singleShot(auto_finish_ms, self.finish)
        self.update()

    def finish(self):
        """Соединение восстановлено: галочка, затем обратно >>."""
        if self._mode != "loading":
            return
        self._mode = "done"
        self._spin_timer.stop()
        QTimer.singleShot(1100, self._back_to_idle)
        self.update()

    def _back_to_idle(self):
        self._mode = "idle"
        self.update()

    def _spin_tick(self):
        self._spin_angle = (self._spin_angle + 7) % 360
        self.update()

    def _draw_spinner(self, p, c, s, glow):
        r = s * 0.24
        rect = QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r)
        start = -self._spin_angle           # минус = вращение по часовой
        arcs = [(start + 130, 100), (start + 310, 100)]
        alpha = 120 if self._hovered else 80
        for width, a in ((s * 0.085, alpha // 3), (s * 0.055, alpha // 2),
                         (s * 0.032, 255)):
            color = _c(glow.name(), a) if a < 255 else QColor("#64d9ff")
            p.setPen(QPen(color, width, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            for a0, span in arcs:
                p.drawArc(rect, int(a0 * 16), int(span * 16))

    def _draw_check(self, p, c, s, glow):
        w, h = s * 0.35, s * 0.275
        x0, y0 = c.x() - w / 2, c.y() - h / 2
        pts = [(.14, .48), (0, .64), (.36, 1), (1, .18), (.85, .04), (.36, .70)]
        poly = QPolygonF([QPointF(x0 + fx * w, y0 + fy * h) for fx, fy in pts])
        path = QPainterPath()
        path.addPolygon(poly)
        path.closeSubpath()
        alpha = 120 if self._hovered else 70
        for width, a in ((s * 0.09, alpha // 3), (s * 0.05, alpha // 2),
                         (s * 0.02, alpha)):
            p.setPen(QPen(_c(glow.name(), a), width,
                          Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        lg = QLinearGradient(0, y0, 0, y0 + h)
        lg.setColorAt(0.0, QColor("#d8f6ff"))
        lg.setColorAt(0.45, QColor("#64d9ff"))
        lg.setColorAt(1.0, QColor("#1a8cc9"))
        p.setPen(Qt.NoPen)
        p.setBrush(lg)
        p.drawPath(path)


def main():
    app = QApplication(sys.argv)
    btn = SkipButton(size=CONFIG["size"], glow=CONFIG["glow"],
                     tooltip=CONFIG["tooltip"])
    def on_click():
        print("SKIP BATTLE clicked")
        # демо: спиннер, затем "соединение восстановлено" -> галочка -> >>
        btn.start_loading(auto_finish_ms=int(CONFIG["loading_seconds"] * 1000))

    btn.clicked.connect(on_click)
    btn.move(*CONFIG["start_pos"])
    btn.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
