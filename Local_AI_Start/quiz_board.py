"""Question box and answer buttons in the look of the TV show, painted in the colours of the main window."""
from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QPushButton, QSizePolicy, QWidget

import textsize

INK, CYAN, AMBER = "#E8EFFB", "#22D3EE", "#F59E0B"
LINE, HOVER, OFF = "#3B5BA8", "#35D0FF", "#22305A"
FILLS = {"": ("#17264A", "#0B1330"), "right": ("#1F9D55", "#14532D"), "wrong": ("#C0392B", "#7F1D1D"),
         "picked": ("#C2650A", "#7C3A06")}
EDGES = {"right": "#22C55E", "wrong": "#EF4444", "picked": "#F59E0B"}
STUB = 18                                           # connecting line left and right of a hexagon


def hexagon(rect, tip=22):
    """Six-cornered bar with pointed ends."""
    tip = min(tip, rect.height() / 2)
    path = QPainterPath(QPointF(rect.left(), rect.center().y()))
    for x, y in ((rect.left() + tip, rect.top()), (rect.right() - tip, rect.top()),
                 (rect.right(), rect.center().y()), (rect.right() - tip, rect.bottom()),
                 (rect.left() + tip, rect.bottom())):
        path.lineTo(x, y)
    path.closeSubpath()
    return path


def font_of(widget, pixels, bold=False):
    font = QFont(widget.font())
    font.setPixelSize(round(pixels * textsize.scale()))
    font.setWeight(QFont.Bold if bold else QFont.Normal)
    return font


def text_height(font, text, width):
    return QFontMetrics(font).boundingRect(0, 0, max(1, int(width)), 2000, Qt.TextWordWrap, text).height()


def paint_bar(p, widget, edge, fill):
    """Hexagon with its connecting line across the whole width; returns the inner rectangle."""
    rect = QRectF(widget.rect()).adjusted(STUB, 2, -STUB, -2)
    p.setPen(QPen(QColor(edge), 2))
    middle = rect.center().y()
    p.drawLine(QPointF(0, middle), QPointF(rect.left(), middle))
    p.drawLine(QPointF(rect.right(), middle), QPointF(widget.width(), middle))
    shade = QLinearGradient(0, rect.top(), 0, rect.bottom())
    shade.setColorAt(0, QColor(fill[0]))
    shade.setColorAt(1, QColor(fill[1]))
    p.setBrush(shade)
    p.drawPath(hexagon(rect))
    return rect


class QuestionBox(QWidget):
    """The question, centred in a wide hexagon; hidden while there is no question."""

    def __init__(self):
        super().__init__()
        self.words = ""
        self.reading = 760          # widest text column in pixels at 100 %
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.setFixedHeight(88)
        self.hide()

    def text(self):
        return self.words

    def setText(self, words):
        self.words = words
        self.setVisible(bool(words))
        self.fit()
        self.update()

    def clear(self):
        self.setText("")

    def shown(self):
        return textsize.lines(self.words)

    def column(self):
        """Width of the text, limited so that lines stay readable."""
        return max(1, min(self.width() - 2 * STUB - 60, round(self.reading * textsize.scale())))

    def fit(self):
        needed = text_height(font_of(self, 21, True), self.shown(), self.column())
        self.setFixedHeight(max(88, needed + 34))

    def resizeEvent(self, _event):
        self.fit()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = paint_bar(p, self, CYAN, FILLS[""])
        font = font_of(self, 21, True)
        p.setFont(font)
        p.setPen(QColor(INK))
        words, column = self.shown(), self.column()
        block = QFontMetrics(font).boundingRect(0, 0, column, 4000, Qt.TextWordWrap, words)
        if block.height() < 2 * QFontMetrics(font).height():      # one line: centred
            p.drawText(rect, int(Qt.AlignCenter), words)
            return
        width = min(column, block.width() + 2)                    # several lines: a centred block, set left
        area = QRectF(rect.center().x() - width / 2, rect.top(), width, rect.height())
        p.drawText(area, int(Qt.AlignVCenter | Qt.AlignLeft) | int(Qt.TextWordWrap), words)


class AnswerButton(QPushButton):
    """One answer: hexagon with its letter. The property "result" colours it after answering."""

    def __init__(self, letter):
        super().__init__()
        self.letter, self.gone = letter, False
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover)
        self.setMinimumHeight(64)

    def sizeHint(self):
        return QSize(240, self.minimumHeight())

    def minimumSizeHint(self):           # the text wraps, so a long answer must not widen the window
        return QSize(160, self.minimumHeight())

    def answer_text(self):
        return textsize.lines(self.text().replace("&&", "&"))

    def fit(self):
        needed = text_height(font_of(self, 17), self.answer_text(), self.width() - 2 * STUB - 90)
        self.setMinimumHeight(max(64, needed + 26))

    def resizeEvent(self, _event):
        self.fit()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        result = self.property("result") or ""
        active = self.isEnabled() and (self.underMouse() or self.hasFocus())
        edge = OFF if self.gone else EDGES.get(result) or (HOVER if active else LINE)
        rect = paint_bar(p, self, edge, FILLS[result])
        if self.gone:                                # taken away by the 50:50 joker
            return
        badge = QRectF(rect.left() + 22, rect.center().y() - 13, 26, 26)
        p.setPen(QPen(QColor(CYAN), 1.5))
        p.setBrush(QColor("#0B1330"))
        p.drawEllipse(badge)
        p.setFont(font_of(self, 15, True))
        p.setPen(QColor(AMBER))
        p.drawText(badge, Qt.AlignCenter, self.letter)
        p.setFont(font_of(self, 17))
        p.setPen(QColor(INK))
        p.drawText(rect.adjusted(60, 0, -26, 0), int(Qt.AlignVCenter | Qt.AlignLeft) | int(Qt.TextWordWrap),
                   self.answer_text())


class TimeBar(QWidget):
    """Remaining time for one answer; turns amber and then red. Hidden without a time limit."""

    def __init__(self):
        super().__init__()
        self.left, self.total = 0, 0
        self.setFixedHeight(26)
        self.hide()

    def set_time(self, left, total):
        self.left, self.total = max(0, left), total
        self.setVisible(total > 0)
        self.update()

    def paintEvent(self, _event):
        if not self.total:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        share = self.left / self.total
        color = QColor(CYAN if share > 0.5 else AMBER if share > 0.2 else "#EF4444")
        track = QRectF(STUB, 9, self.width() - 2 * STUB - 80, 8)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(OFF))
        p.drawRoundedRect(track, 4, 4)
        p.setBrush(color)
        p.drawRoundedRect(QRectF(track.left(), track.top(), track.width() * share, track.height()), 4, 4)
        p.setFont(font_of(self, 16, True))
        p.setPen(color)
        minutes, seconds = divmod(int(self.left), 60)
        p.drawText(QRectF(self.width() - 80, 0, 80 - STUB, self.height()), Qt.AlignRight | Qt.AlignVCenter,
                   f"{minutes}:{seconds:02d}")


def arrange(grid, buttons, texts, longest=38):
    """Two answers per row; long answers get a row each, so that they need fewer line breaks."""
    single = max((len(text) for text in texts), default=0) > longest
    for i, button in enumerate(buttons):
        grid.removeWidget(button)
        grid.addWidget(button, i if single else i // 2, 0 if single else i % 2, 1, 2 if single else 1)
