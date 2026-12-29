"""Icons for the engine buttons and the model tiles.

Own files win: icons/<alias>.svg or .png (engines: icons/basalt.*, icons/strata.*). Basalt brings its mark
in serve/web/mark.svg, Strata its app
icon in apps/desktop/src-tauri/icons. Everything else gets a simple drawn badge; no vendor logos are redrawn here.
"""
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF

# alias prefix -> (letters, colour) of the fallback badge
BADGES = {"qwen4std": ("Qs", "#3b82f6"), "qwen4": ("Q", "#8b5cf6"), "gemma": ("G", "#0ea5e9"),
          "inkling": ("In", "#14b8a6"), "glimmer": ("M", "#d97706"), "strata": ("Q", "#be4b8a")}


def _file(folders):
    for folder, name in folders:
        for suffix in (".svg", ".png", ".ico"):
            path = Path(folder) / (name + suffix)
            if path.exists():
                return path
    return None


def _canvas(size):
    pixmap = QPixmap(size * 2, size * 2)              # twice the size: sharp on scaled screens
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    return pixmap, painter


def _layers(size):
    """Strata: three stacked layers."""
    pixmap, p = _canvas(size)
    w, h = size, size * 0.34
    for i, color in enumerate(("#5b45b0", "#8266d9", "#a78bfa")):
        top = size * 0.62 - i * size * 0.26
        p.setPen(QPen(QColor("#1c1745"), 1))
        p.setBrush(QColor(color))
        p.drawPolygon(QPolygonF([QPointF(w / 2, top), QPointF(w, top + h / 2), QPointF(w / 2, top + h),
                                 QPointF(0, top + h / 2)]))
    p.end()
    return pixmap


def engine_icon(engine, here, base, tools, size=28):
    shipped = {"basalt": (Path(base) / "Basalt" / "serve" / "web", "mark"),
               "strata": (Path(tools) / "Strata" / "apps" / "desktop" / "src-tauri" / "icons", "icon")}
    path = _file([(Path(here) / "icons", engine), shipped[engine]])
    if path:
        return QIcon(str(path))
    return QIcon(_layers(size)) if engine == "strata" else QIcon()


def model_pixmap(alias, here, size=36):
    path = _file([(Path(here) / "icons", alias)])
    if path:
        return QIcon(str(path)).pixmap(size, size)
    letters, color = next((v for k, v in BADGES.items() if alias.startswith(k)), (alias[:1].upper(), "#64748b"))
    pixmap, p = _canvas(size)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(0, 0, size, size), 9, 9)
    font = QFont("Segoe UI")
    font.setPixelSize(int(size * 0.46))
    font.setBold(True)
    p.setFont(font)
    p.setPen(QColor("#ffffff"))
    p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, letters)
    p.end()
    return pixmap
