"""Desktop window with the expert and slot visualisations (frameless, movable, resizable).

Runs as its own process, so it can render on the integrated GPU or on the CPU while the dedicated
GPU is left to the model. Note: the drawings themselves are computed by the CPU (QML Canvas) in every mode;
the graphics setting decides which adapter composes them on screen.
"""
import json
import os
import subprocess
import sys
import threading
import uuid
from pathlib import Path

from PySide6.QtCore import QLockFile, QPoint, QSettings, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtQuick import QQuickView, QQuickWindow, QSGRendererInterface

from system_stats import cpu_name, hardware_names, main_gpu_label, short_name

QML_FILE = Path(__file__).resolve().parent / "widget.qml"
ENGINES = (("basalt", "Basalt", 8081), ("strata", "Strata", 8080))
MODES = ("igpu", "cpu", "main")
NVIDIA, MICROSOFT, SOFTWARE_FLAG = 0x10DE, 0x1414, 2


def dxgi_adapters():
    """[(index, name, vendor, flags)] in the order Qt's QT_D3D_ADAPTER_INDEX counts them (Windows only)."""
    if os.name != "nt":
        return []
    import ctypes as C
    from ctypes import wintypes as W

    class Desc(C.Structure):
        _fields_ = [("name", C.c_wchar * 128), ("vendor", W.UINT), ("device", W.UINT), ("subsys", W.UINT),
                    ("revision", W.UINT), ("video", C.c_size_t), ("system", C.c_size_t), ("shared", C.c_size_t),
                    ("luid_low", W.DWORD), ("luid_high", W.LONG), ("flags", W.UINT)]

    def method(obj, slot, *types):
        table = C.cast(obj, C.POINTER(C.POINTER(C.c_void_p))).contents
        return C.WINFUNCTYPE(C.c_long, C.c_void_p, *types)(table[slot])

    iid = C.create_string_buffer(uuid.UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le, 16)
    factory, result = C.c_void_p(), []
    try:
        if C.WinDLL("dxgi").CreateDXGIFactory1(iid, C.byref(factory)) != 0:
            return []
        for index in range(16):
            adapter = C.c_void_p()
            if method(factory, 12, W.UINT, C.POINTER(C.c_void_p))(factory, index, C.byref(adapter)) != 0:
                break                                                   # EnumAdapters1: no more adapters
            desc = Desc()
            if method(adapter, 10, C.POINTER(Desc))(adapter, C.byref(desc)) == 0:    # GetDesc1
                result.append((index, desc.name, desc.vendor, desc.flags))
            method(adapter, 2)(adapter)                                 # Release
        method(factory, 2)(factory)
    except OSError:
        return []
    return result


def integrated_adapter(adapters):
    """First hardware adapter that is neither the NVIDIA card nor Windows' software renderer."""
    for index, name, vendor, flags in adapters:
        if vendor not in (NVIDIA, MICROSOFT) and not flags & SOFTWARE_FLAG:
            return index, name
    return None


def main_adapter(adapters):
    """The dedicated NVIDIA card."""
    for index, name, vendor, flags in adapters:
        if vendor == NVIDIA and not flags & SOFTWARE_FLAG:
            return index, name
    return None


def use_adapter(index):
    os.environ["QSG_RHI_BACKEND"] = "d3d11"
    os.environ["QT_D3D_ADAPTER_INDEX"] = str(index)


def choose_graphics(mode):
    """Set up rendering before the application exists. Returns the short label for the window."""
    if mode == "main":
        found = main_adapter(dxgi_adapters())
        if found:                                       # pin the dedicated card, whatever drives the screen
            use_adapter(found[0])
        return "Haupt-GPU " + (main_gpu_label() or (short_name(found[1]) if found else "")).strip()
    if mode == "igpu":
        found = integrated_adapter(dxgi_adapters())
        if found:
            use_adapter(found[0])
            return "Intern " + short_name(found[1])
    QQuickWindow.setGraphicsApi(QSGRendererInterface.GraphicsApi.Software)
    label = "CPU " + short_name(cpu_name())
    return label if mode == "cpu" else label + " (keine interne GPU)"


class Poller(QThread):
    """Reads /metrics and /slots of whichever engine answers (GET only) and the PCIe link."""
    data = Signal(dict)

    def __init__(self):
        super().__init__()
        self.stop_event = threading.Event()

    def run(self):
        from live_view import dashboard_values, fetch_json
        from strata_adapter import adapt
        from system_stats import pcie_stats
        engine = None
        while not self.stop_event.is_set():
            sample = None
            for key, title, port in sorted(ENGINES, key=lambda e: e[0] != engine):
                if key == "strata":
                    got = adapt(fetch_json(port, "/metrics"), fetch_json(port, "/slots"))
                else:
                    got = {name: fetch_json(port, f"/{name}") for name in ("metrics", "slots")}
                if got.get("metrics") or got.get("slots"):
                    engine, sample = key, dict(got, title=title, server_up=True)
                    break
            self.data.emit(dashboard_values(dict(sample or {"title": "kein Server", "server_up": False},
                                                 link=pcie_stats())))
            self.stop_event.wait(1.0)

    def stop(self):
        self.stop_event.set()
        self.wait(8000)


def relaunch_command():
    if getattr(sys, "frozen", False):
        return [sys.executable, "--widget"]
    return [sys.executable, str(Path(__file__).resolve())]


def lock_for(folder):
    lock = QLockFile(str(Path(folder) / "widget.lock"))
    lock.setStaleLockTime(0)                            # only a dead process makes the lock stale
    return lock


def is_running(folder):
    lock = lock_for(folder)
    if lock.tryLock(0):
        lock.unlock()
        return False
    return True


def request_stop(folder):
    """Ask the open desktop window to close (it polls for this file)."""
    (Path(folder) / "widget.stop").touch()


def main(settings_dir=None):
    folder = Path(settings_dir or Path(__file__).resolve().parent)
    settings = QSettings(str(folder / "widget.ini"), QSettings.IniFormat)
    lock = lock_for(folder)
    if not lock.tryLock(1500):
        return 0                                            # already open
    stop_file = folder / "widget.stop"
    stop_file.unlink(missing_ok=True)                       # left over from an earlier request
    mode = settings.value("graphics", "igpu")
    mode = mode if mode in MODES else "igpu"
    label = choose_graphics(mode)

    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])

    view = QQuickView()
    view.setTitle("Local AI – Visualisierung")
    view.setFlags(Qt.Window | Qt.FramelessWindowHint)
    view.setColor(QColor(0, 0, 0, 0))
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.setMinimumWidth(460)
    view.setMinimumHeight(540)
    view.setSource(QUrl.fromLocalFile(str(QML_FILE)))
    root = view.rootObject()
    if root is None:
        lock.unlock()
        return 1
    try:
        state = json.loads(settings.value("state", "{}"))
    except (TypeError, ValueError):
        state = {}
    picked = [i for i in state.get("picked", []) if isinstance(i, int) and 0 <= i < 12][-4:]
    if picked:
        root.setProperty("picked", picked)
    root.setProperty("saving", bool(state.get("saving")))
    root.setProperty("graphics", label)
    root.setProperty("hardware", hardware_names()["line"])

    width, height = state.get("size", (940, 620))
    view.resize(int(width), int(height))
    pos = state.get("pos")
    if pos and QGuiApplication.screenAt(QPoint(int(pos[0]) + 40, int(pos[1]) + 20)):
        view.setPosition(int(pos[0]), int(pos[1]))

    def save():
        value = root.property("picked")
        value = value.toVariant() if hasattr(value, "toVariant") else value
        settings.setValue("state", json.dumps({
            "picked": [int(i) for i in value], "saving": bool(root.property("saving")),
            "layer": int(root.property("zmode")), "size": [view.width(), view.height()],
            "pos": [view.x(), view.y()]}))

    def set_layer(value):
        flags = Qt.Window | Qt.FramelessWindowHint
        flags |= {1: Qt.WindowStaysOnTopHint, 2: Qt.WindowStaysOnBottomHint}.get(value, Qt.WindowType(0))
        view.setFlags(flags)
        view.show()
        root.setProperty("zmode", value)
        save()

    def next_graphics():
        settings.setValue("graphics", MODES[(MODES.index(mode) + 1) % len(MODES)])
        settings.sync()
        save()
        lock.unlock()                                       # the new process needs a restart to switch adapters
        subprocess.Popen(relaunch_command(), env=clean_env())
        app.quit()

    root.closeRequested.connect(app.quit)
    root.moveRequested.connect(view.startSystemMove)
    root.resizeRequested.connect(lambda: view.startSystemResize(Qt.RightEdge | Qt.BottomEdge))
    root.layerRequested.connect(set_layer)
    root.graphicsRequested.connect(next_graphics)
    root.prefsChanged.connect(save)

    set_layer(int(state.get("layer", 0)))

    def check_stop():
        if stop_file.exists():
            stop_file.unlink(missing_ok=True)
            app.quit()

    stopper = QTimer()
    stopper.timeout.connect(check_stop)
    stopper.start(500)
    autosave = QTimer()
    autosave.timeout.connect(save)
    autosave.start(5000)
    poller = Poller()
    poller.data.connect(lambda d: root.setProperty("d", d))
    poller.start()
    code = app.exec()
    save()
    poller.stop()
    return code


def clean_env():
    """Environment without this process's adapter choice, for the restart."""
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    for name in ("QT_D3D_ADAPTER_INDEX", "QSG_RHI_BACKEND"):
        env.pop(name, None)
    return env


if __name__ == "__main__":
    sys.exit(main())
