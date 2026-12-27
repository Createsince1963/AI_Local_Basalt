"""Startup screen and header logo in the style of the AI Hub (ui/startup_splash.py of AI_Launcher).

Own implementation, so this GUI does not depend on the AI Hub sources. Every row on the splash is a real check:
the caller passes (icon, name, function) and the function returns (state, detail).
"""
from PySide6.QtCore import QPointF, QRectF, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QApplication, QWidget

CYAN, BLUE, VIOLET = QColor("#22D3EE"), QColor("#3B82F6"), QColor("#8B5CF6")
TEXT, MUTED, DIM = QColor("#E8EFFB"), QColor("#8696B3"), QColor("#5C6C89")
OK, WARN = QColor("#34D399"), QColor("#FBBF24")
TRACK = QColor(255, 255, 255, 18)


def brand_gradient(x0, x1):
    gradient = QLinearGradient(x0, 0, x1, 0)
    for stop, color in ((0.0, CYAN), (0.55, BLUE), (1.0, VIOLET)):
        gradient.setColorAt(stop, color)
    return gradient


def draw_mark(p, x, y, height):
    """The 'AI' mark with orbit ring. The design space is 104 x 72 units."""
    p.save()
    p.translate(x, y)
    p.scale(height / 72.0, height / 72.0)
    letter_a = QPolygonF([QPointF(*xy) for xy in ((10, 68), (24, 68), (38, 33), (52, 68), (66, 68), (45, 2), (31, 2))])
    letter_i = QRectF(72, 2, 12, 66)
    for width, alpha in ((9.0, 18), (6.0, 30), (3.2, 50)):
        p.setPen(QPen(QColor(34, 211, 238, alpha), width))
        p.setBrush(Qt.NoBrush)
        p.drawPolygon(letter_a)
        p.drawRoundedRect(letter_i, 3, 3)
    p.setPen(Qt.NoPen)
    p.setBrush(brand_gradient(10, 84))
    p.drawPolygon(letter_a)
    p.drawRoundedRect(letter_i, 3, 3)
    p.translate(48, 40)
    p.rotate(-18)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(brand_gradient(-50, 50), 1.6))
    p.drawEllipse(QPointF(0, 0), 50, 17)
    p.restore()
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(CYAN)
    p.drawEllipse(QPointF(x + 92 * height / 72, y + 6 * height / 72), 3.2 * height / 72, 3.2 * height / 72)
    p.restore()


def draw_text(p, rect, text, pixels, color, spacing=0.0, align=Qt.AlignHCenter | Qt.AlignVCenter, light=False):
    font = QFont("Segoe UI")
    font.setPixelSize(pixels)
    font.setLetterSpacing(QFont.AbsoluteSpacing, spacing)
    if light:
        font.setWeight(QFont.Light)
    p.setFont(font)
    p.setPen(color)
    p.drawText(rect, int(align), text)


def draw_icon(p, kind, x, y):
    """22 px line icons: chip, sliders, terminal, box, folder, gauge, memory, server."""
    p.save()
    p.translate(x, y)
    p.setPen(QPen(CYAN, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)

    def line(x0, y0, x1, y1):
        p.drawLine(QPointF(x0, y0), QPointF(x1, y1))

    if kind == "chip":
        p.drawRoundedRect(QRectF(5, 5, 12, 12), 2, 2)
        for t in (8, 11, 14):
            line(t, 2, t, 5), line(t, 17, t, 20), line(2, t, 5, t), line(17, t, 20, t)
    elif kind == "sliders":
        for yy, xx in ((6, 8), (11, 14), (16, 7)):
            line(3, yy, 19, yy)
            p.drawEllipse(QPointF(xx, yy), 2, 2)
    elif kind == "terminal":
        p.drawRoundedRect(QRectF(2, 4, 18, 14), 2, 2)
        line(6, 8, 9, 11), line(9, 11, 6, 14), line(11, 14, 15, 14)
    elif kind == "box":
        p.drawPolygon(QPolygonF([QPointF(*xy) for xy in ((11, 2), (19, 6.5), (19, 15.5), (11, 20), (3, 15.5), (3, 6.5))]))
        line(3, 6.5, 11, 11), line(19, 6.5, 11, 11), line(11, 11, 11, 20)
    elif kind == "folder":
        path = QPainterPath(QPointF(3, 6))
        for xy in ((9, 6), (11, 8), (19, 8), (19, 17), (3, 17)):
            path.lineTo(*xy)
        path.closeSubpath()
        p.drawPath(path)
    elif kind == "gauge":
        p.drawArc(QRectF(3, 4, 16, 16), 0, 180 * 16)
        line(3, 12, 19, 12), line(11, 12, 15, 8)
    elif kind == "memory":
        p.drawRoundedRect(QRectF(2, 7, 18, 8), 1.5, 1.5)
        for t in (6, 11, 16):
            line(t, 15, t, 18)
    else:  # server
        for yy in (4, 12):
            p.drawRoundedRect(QRectF(3, yy, 16, 6), 1.5, 1.5)
            p.drawPoint(QPointF(7, yy + 3))
    p.restore()


class HeaderLogo(QWidget):
    """Compact header of the main window: mark, wordmark and subtitle."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(64)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        x = self.width() / 2 - 165
        draw_mark(p, x, 6, 50)
        left = Qt.AlignLeft | Qt.AlignVCenter
        draw_text(p, QRectF(x + 92, 4, 300, 36), "LOCAL AI", 30, QColor("#F4F8FF"), 6, left, light=True)
        draw_text(p, QRectF(x + 93, 40, 300, 18), "ENGINE  →  SERVER  →  CLAUDE", 11, MUTED, 2.5, left)


class CheckRunner(QThread):
    started_check = Signal(int)
    finished_check = Signal(int, str, str)

    def __init__(self, checks):
        super().__init__()
        self.checks = checks

    def run(self):
        for index, (_icon, _name, check) in enumerate(self.checks):
            self.started_check.emit(index)
            self.msleep(160)  # long enough to see which step is running
            try:
                state, detail = check()
            except Exception as error:  # a broken check must not block the start
                state, detail = "warn", str(error)
            self.finished_check.emit(index, state, detail)


class Splash(QWidget):
    done = Signal()

    ROW = 44

    def __init__(self, checks):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Window)
        self.setWindowTitle("Local AI Start")
        self.rows = [{"icon": icon, "name": name, "state": "pending", "detail": ""} for icon, name, _ in checks]
        self.angle = 0
        self.ready = False
        self._closed = False
        self.setFixedSize(660, 320 + self.ROW * len(checks))
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.center().x() - self.width() // 2, max(screen.top(), screen.center().y() - self.height() // 2))
        self.spinner = QTimer(self)
        self.spinner.timeout.connect(self.tick)
        self.spinner.start(30)
        self.runner = CheckRunner(checks)
        self.runner.started_check.connect(lambda i: self.set_row(i, "loading", ""))
        self.runner.finished_check.connect(self.set_row)
        self.runner.finished.connect(self.complete)
        self.runner.start()

    def tick(self):
        self.angle = (self.angle + 10) % 360
        self.update()

    def set_row(self, index, state, detail):
        self.rows[index].update(state=state, detail=detail)
        self.update()

    def complete(self):
        self.ready = True
        warnings = any(row["state"] == "warn" for row in self.rows)
        QTimer.singleShot(3500 if warnings else 900, self.finish)
        self.update()

    def finish(self):
        if self._closed:
            return
        self._closed = True
        self.spinner.stop()
        self.done.emit()
        self.close()

    def mousePressEvent(self, _event):
        if self.ready:
            self.finish()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and self.ready:
            self.finish()

    def closeEvent(self, event):
        if not self._closed:          # closed before the checks finished (Alt+F4): quit
            self._closed = True
            self.runner.wait(5000)
            QApplication.quit()
        super().closeEvent(event)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        background = QLinearGradient(0, 0, 0, h)
        background.setColorAt(0, QColor("#04080F"))
        background.setColorAt(1, QColor("#12214A"))
        p.fillRect(self.rect(), background)
        halo = QRadialGradient(QPointF(w / 2, 70), 170)
        halo.setColorAt(0, QColor(59, 130, 246, 55))
        halo.setColorAt(1, QColor(59, 130, 246, 0))
        p.fillRect(0, 0, w, 220, halo)

        draw_mark(p, w / 2 - 70, 18, 96)
        draw_text(p, QRectF(0, 118, w, 46), "LOCAL AI", 38, QColor("#F4F8FF"), 6, light=True)
        draw_text(p, QRectF(0, 164, w, 18), "ENGINE  →  SERVER  →  CLAUDE", 11, MUTED, 4)

        total = len(self.rows)
        finished = sum(row["state"] in ("ok", "warn") for row in self.rows)
        draw_text(p, QRectF(0, 196, w, 18), "BEREIT" if self.ready else "PRÜFUNG LÄUFT …", 12,
                  QColor("#9FB0D0"), 5)
        self.bar(p, 40, 220, w - 140, 14, finished / total)
        draw_text(p, QRectF(w - 90, 216, 60, 22), f"{100 * finished // total} %", 15, TEXT)

        y = 248
        for row in self.rows:
            state = row["state"]
            draw_icon(p, row["icon"], 44, y + 6)
            left = Qt.AlignLeft | Qt.AlignVCenter
            draw_text(p, QRectF(80, y + 4, 240, 18), row["name"], 14, MUTED if state == "pending" else TEXT, 0, left)
            draw_text(p, QRectF(80, y + 23, 330, 16), row["detail"], 11, WARN if state == "warn" else DIM, 0, left)
            self.bar(p, 420, y + 12, 110, 6, {"pending": 0, "loading": 0.5}.get(state, 1),
                     WARN if state == "warn" else None)
            self.indicator(p, QPointF(550, y + 15), state)
            label, color = {"pending": ("Wartet", DIM), "loading": ("Prüft …", TEXT),
                            "ok": ("OK", OK), "warn": ("Hinweis", WARN)}[state]
            draw_text(p, QRectF(568, y + 6, 70, 18), label, 13, color, 0, left)
            y += self.ROW

        warnings = sum(row["state"] == "warn" for row in self.rows)
        if self.ready:
            text = (f"{warnings} Hinweis(e) · Klick zum Fortfahren" if warnings
                    else "Alles geprüft – die Oberfläche wird geöffnet.")
            p.setPen(QPen(QColor(130, 160, 210, 50), 1))
            p.setBrush(QColor(14, 24, 46, 190))
            p.drawRoundedRect(QRectF(40, y + 12, w - 80, 44), 12, 12)
            draw_text(p, QRectF(40, y + 12, w - 80, 44), text, 14, WARN if warnings else OK, 1)

    @staticmethod
    def bar(p, x, y, width, height, share, tint=None):
        p.setPen(Qt.NoPen)
        p.setBrush(TRACK)
        p.drawRoundedRect(QRectF(x, y, width, height), height / 2, height / 2)
        if share > 0:
            p.setBrush(tint or brand_gradient(x, x + width))
            p.drawRoundedRect(QRectF(x, y, max(height, width * share), height), height / 2, height / 2)

    def indicator(self, p, center, state):
        p.setBrush(Qt.NoBrush)
        if state == "pending":
            p.setPen(QPen(DIM, 1.4))
            p.drawEllipse(center, 9, 9)
        elif state == "loading":
            p.setPen(QPen(CYAN, 2, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRectF(center.x() - 9, center.y() - 9, 18, 18), -self.angle * 16, 110 * 16)
        else:
            color = OK if state == "ok" else WARN
            p.setPen(QPen(color, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawEllipse(center, 9, 9)
            x, y = center.x(), center.y()
            if state == "ok":
                p.drawPolyline(QPolygonF([QPointF(x - 4, y), QPointF(x - 1, y + 3), QPointF(x + 4, y - 3)]))
            else:
                p.drawLine(QPointF(x, y - 4), QPointF(x, y + 1))
                p.drawPoint(QPointF(x, y + 4))
