"""Readable texts in the school and quiz windows: adjustable font size and one sentence per line."""
import re
from pathlib import Path

from PySide6.QtWidgets import QApplication, QHBoxLayout, QPushButton, QSizePolicy, QWidget

SCALES = (0.9, 1.0, 1.15, 1.3, 1.5, 1.75, 2.0)
DEFAULT = 2                                   # 115 %: a little larger than the normal Windows text
_step, _file = DEFAULT, None

# the end of a sentence: not after short forms like "z. B.", "Dr." or "p. ex.", and not after numbers
SENTENCE = re.compile(r'((?:[^\W\d_]{4,}|[\)\»"…%²³])[.!?]["»”]?|[^\W\d_]{2,} ?[!?]["»”]?) +(?=[A-ZÄÖÜÉÈÀÇ«„"¿¡])')


def scale():
    return SCALES[_step]


def load(folder):
    """The size chosen last time, kept in quiz_data/textsize.txt."""
    global _step, _file
    _file = Path(folder) / "quiz_data" / "textsize.txt"
    try:
        _step = max(0, min(len(SCALES) - 1, int(_file.read_text(encoding="utf-8"))))
    except (OSError, ValueError):
        _step = DEFAULT


def lines(text):
    """Every sentence on its own line."""
    text = str(text)

    def split(match):
        before = text[:match.end(1)]
        return match.group(0) if before.count("(") > before.count(")") else match.group(1) + "\n"

    return SENTENCE.sub(split, text)


def paragraphs(markdown):
    """The same for Markdown from the model: a blank line between sentences; lists and tables stay."""
    result = []
    for line in str(markdown).split("\n"):
        keep = re.match(r"\s*([-*+#|>]|\d+[.)])", line)
        result.append(line if keep else SENTENCE.sub(r"\1\n\n", line))
    return "\n".join(result)


def _set(widget):
    base, css, column = widget.property("textsize")
    widget.setStyleSheet(f"font-size:{round(base * scale())}px;{css}")
    if column:                                # short lines are easier to read
        widget.setMaximumWidth(round(column * scale()))


def follow(widget, pixels, css="", column=0):
    """Give a widget a font size (and line width) that follows the chosen size."""
    widget.setProperty("textsize", [pixels, css, column])
    _set(widget)
    return widget


def change(by):
    global _step
    _step = max(0, min(len(SCALES) - 1, _step + by))
    if _file:
        try:
            _file.parent.mkdir(exist_ok=True)
            _file.write_text(str(_step), encoding="utf-8")
        except OSError:
            pass                              # the size still applies until the program ends
    for window in QApplication.topLevelWidgets():
        for widget in [window, *window.findChildren(QWidget)]:
            if widget.property("textsize"):
                _set(widget)
            if hasattr(widget, "fit"):
                widget.fit()
                widget.update()


class Buttons(QWidget):
    """A− and A+ for the window head."""

    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        for text, by, tip in (("A−", -1, "Schrift kleiner"), ("A+", 1, "Schrift größer")):
            button = QPushButton(text)
            button.setToolTip(tip)
            button.setFixedWidth(46)
            button.setStyleSheet("padding:6px 0; font-weight:700")
            button.clicked.connect(lambda _=False, n=by: change(n))
            row.addWidget(button)
