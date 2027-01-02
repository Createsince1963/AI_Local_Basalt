"""Live dashboard (model, hardware, security): data collection in Python, drawing in dashboard.qml.

Follows the running engine (Basalt or Strata). Reads /status, /metrics and /slots (GET only) plus nvidia-smi and psutil. Missing values are shown as a dash.
"""
import json
import time
import urllib.request
from collections import deque
from pathlib import Path

from PySide6.QtCore import QThread, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QGuiApplication
from PySide6.QtQuickWidgets import QQuickWidget

from power_stats import PowerMeter
from strata_adapter import adapt
from system_stats import Hardware, gpu_stats, number, security_check, pcie_stats

QML_FILE = Path(__file__).resolve().parent / "dashboard.qml"


def fetch_json(port, path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=2) as response:
            return json.load(response)
    except Exception:  # server busy, stopped or answering with something else
        return None


def connect_power(root, meter):
    """Wires the energy controls of the dashboard to the meter and reports the connected screens."""
    app = QGuiApplication.instance()

    def screens(*_):
        meter.set_screens([f"{s.manufacturer()} {s.model()}".strip() or s.name() for s in app.screens()])

    def export():
        try:
            folder = meter.export_csv()
        except OSError:          # e.g. the CSV file is still open in Excel
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    screens()
    app.screenAdded.connect(screens)
    app.screenRemoved.connect(screens)
    if root is not None:
        root.priceStep.connect(meter.price_step)
        root.monitorStep.connect(meter.monitor_step)
        root.toggleMonitor.connect(meter.toggle_monitor)
        root.exportPower.connect(export)


class LivePoller(QThread):
    data = Signal(dict)

    def __init__(self, engine_ports, engines, drive):
        super().__init__()
        self.engine_ports = engine_ports
        self.engines = engines       # key -> (title, port)
        self.engine = "basalt"       # set by the window: the engine whose server is shown
        self.drive = drive
        self.server_up = False       # set by the window; a closed port is slow to probe on Windows
        self.running = True
        self.meter = PowerMeter()

    def run(self):
        hardware = Hardware(self.drive)
        security, api_key, cycle = None, None, 0
        shown = None
        while self.running:
            key = self.engine
            title, port = self.engines[key]
            if key != shown:                       # switched: do not keep the other engine's API key state
                shown, api_key, cycle = key, None, 0
            sample = {"server_up": self.server_up, "engine": key, "title": title}
            if self.server_up and key == "strata":
                sample.update(adapt(fetch_json(port, "/metrics"), fetch_json(port, "/slots")))
            elif self.server_up:
                sample.update({n: fetch_json(port, f"/{n}") for n in ("status", "metrics", "slots")})
            try:
                sample["gpu"] = gpu_stats()
                sample["link"] = pcie_stats()
                sample["hardware"] = hardware.sample(sample["gpu"])
                if cycle % 5 == 0:
                    health = fetch_json(port, "/health") if self.server_up else None
                    api_key = health.get("api_key") if health else None
                    security = security_check(self.engine_ports, api_key, title)
                sample["security"] = security
                sample["power"] = self.meter.sample()
            except Exception as error:  # keep the thread alive, show what failed
                sample["error"] = str(error)
            cycle += 1
            self.data.emit(sample)
            for _ in range(10):
                if not self.running:
                    return
                self.msleep(100)

    def stop(self):
        self.running = False
        self.wait(8000)
        self.meter.save()


def thousands(value):
    return "–" if value is None else number(value)


def slot_cards(slots, requests):
    """Per slot: the figures of its newest request (from /metrics) and its live state (from /slots)."""
    cards = []
    for slot in slots or []:
        last = next((r for r in requests if r.get("slot") == slot.get("id")), {})
        used, size = slot.get("ctx_used") or 0, slot.get("n_ctx") or 0
        offered, accepted = slot.get("drafts_offered") or 0, slot.get("drafts_accepted") or 0
        hit = slot.get("hit") or {}
        prompt, reused = last.get("prompt_tokens"), last.get("reused")
        speed = slot.get("tok_s") if slot.get("is_processing") else last.get("decode_tok_s")
        state = {"idle": "bereit", "generating": "erzeugt", "reading": "liest Prompt"}.get(slot.get("state"),
                                                                                        slot.get("state") or "")
        ms = last.get("prompt_ms")
        cards.append({
            # unformatted figures for the graphical slot views (SlotsPage.qml); 0 = not reported
            "raw": {"busy": bool(slot.get("is_processing")), "state": state, "speed": speed or 0,
                    "output": last.get("output_tokens") or 0, "prompt": prompt or 0, "reused": reused or 0,
                    "ttft": last.get("ttft_s") or 0, "duration": last.get("duration_s") or 0,
                    "read": (ms or 0) / 1000, "offered": offered, "accepted": accepted,
                    "used": used, "size": size, "vram": hit.get("vram") or 0},
            "title": f"Slot {(slot.get('id') or 0) + 1}  ·  {state}",
            "speed": number(speed, 1) if speed else "–",
            "last": [["Ausgabe", f"{thousands(last.get('output_tokens'))} tok"], ["Prompt", f"{thousands(prompt)} tok"],
                     ["Erstes Token", "–" if last.get("ttft_s") is None else f"{number(last['ttft_s'], 1)} s"],
                     ["Dauer", "–" if last.get("duration_s") is None else f"{number(last['duration_s'], 1)} s"]],
            "context": f"{thousands(used)} / {thousands(size)}  ·  {number(100 * used / size if size else 0)} %",
            "contextShare": used / size if size else 0,
            "cache": [["Cache-Treffer", f"{number(100 * reused / prompt)} %" if prompt and reused is not None else "–"],
                      ["Aus Cache", thousands(reused)],
                      ["Lesezeit", "–" if ms is None else f"{number(ms / 1000, 2)} s"]],
            "drafting": "ausgeschaltet" if slot.get("drafting_off") else
                        f"{number(100 * accepted / offered)} % angenommen  ({thousands(accepted)} / {thousands(offered)})"
                        if offered else "–",
            "accept": slot.get("accept_pos") or [],
            "experts": f"{number(100 * hit['vram'], 1)} % im VRAM" if hit.get("vram") is not None else "–",
            "vram": hit.get("vram") or 0,
            "lookups": slot["details"] if "details" in slot else [["Zugriffe", f"{thousands(hit.get('lookups_s'))} /s"],
                        ["Über PCIe", f"{thousands(hit.get('peer_s'))} /s"],
                        ["Aus dem RAM", f"{thousands(hit.get('ram_s'))} /s"]],
        })
    return cards


def expert_data(metrics):
    """The expert map and the tier shares of the newest request."""
    result = {}
    if metrics.get("capacity"):
        result["capacity"] = metrics["capacity"]
    emap = metrics.get("experts_map") or {}
    if emap.get("tier"):
        result["map"] = {"tier": emap["tier"], "routed": emap.get("routed") or [],
                         "per": round(emap.get("total", 0) / len(emap["tier"]))}
    last = (metrics.get("requests") or [{}])[0]
    if last.get("hit_rate") is not None:
        vram, pcie = last["hit_rate"], last.get("pcie_share") or 0
        result["share"] = {"vram": vram, "pcie": pcie, "cpu": max(0, 1 - vram - pcie)}
    return result


def dashboard_values(data):
    """Turn one poll result into the flat dictionary that dashboard.qml draws (without the GPU history)."""
    title = data.get("title", "Basalt")
    from system_stats import hardware_names
    d = {"engineTitle": title, "map": {}, "share": {}, "capacity": {}, "hardware": hardware_names()}
    status = data.get("status")
    if not data.get("server_up", True):
        d["state"], d["stateNote"] = "Aus", f"{title} ist nicht gestartet"
    elif status is None:
        d["state"] = "Keine Antwort"
    elif status.get("unloaded"):
        d["state"], d["stateNote"] = "Entladen", "Modell ist nicht geladen"
    elif not status.get("busy"):
        d["state"], d["stateNote"] = "Leerlauf", "wartet auf Anfragen"
    else:
        generated = status.get("generated") or 0
        if generated:
            d["state"], tokens = "Schreibt", generated
        else:
            d["state"] = "Liest Prompt" if status.get("phase") == "reading the prompt" else "Arbeitet"
            tokens = status.get("prompt_tokens") or 0
        d["stateNote"] = f"{number(tokens)} Token"

    requests = (data.get("metrics") or {}).get("requests") or []  # newest first
    if requests:
        last = requests[0]
        if last.get("decode_tok_s") is not None:
            d["speed"] = f"{number(last['decode_tok_s'])} tok/s"
        if last.get("ttft_s") is not None:
            d["ttft"] = f"erstes Token nach {number(last['ttft_s'], 1)} s"
        if last.get("prompt_tokens") and last.get("reused") is not None:
            d["cache"] = f"{last['reused'] / last['prompt_tokens']:.0%}".replace("%", " %")
        d["experts"] = last.get("hit_rate")
        total = data["metrics"].get("total_requests")
        d["count"] = str(len(requests) if total is None else total)
        d["countNote"] = "vom Server gemeldet" if total is None else "seit Serverstart"
        decode, prompt = [], []
        for r in reversed(requests[:30]):
            read = (r.get("prompt_tokens") or 0) - (r.get("reused") or 0)  # tokens that were not cached
            decode.append(r.get("decode_tok_s") or 0)
            prompt.append(read / r["prompt_ms"] * 1000 if r.get("prompt_ms") else 0)
        d["decode"], d["prompt"] = decode, prompt

    slots = []
    for slot in data.get("slots") or []:
        used, size = slot.get("ctx_used"), slot.get("n_ctx")
        if used is not None and size:
            slots.append({"name": f"Slot {slot.get('id', 0) + 1}", "share": min(used / size, 1.0),
                          "text": f"{number(used)} / {number(size)} Token"})
    d["slots"] = slots

    metrics = data.get("metrics") or {}
    d["slotCards"] = slot_cards(data.get("slots"), metrics.get("requests") or [])
    d.update(expert_data(metrics))
    for key in ("hardware", "security", "error", "link", "power"):
        if data.get(key):
            d[key] = data[key]
    return d


class LiveView(QQuickWidget):
    def __init__(self, port):
        super().__init__()
        self.set_port(port)
        self.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.setClearColor(QColor("#0C142F"))
        self.setSource(QUrl.fromLocalFile(str(QML_FILE)))
        self.setMinimumSize(600, 600)
        if self.rootObject() is not None:
            self.rootObject().openConsole.connect(lambda: QDesktopServices.openUrl(QUrl(self.url)))

    def use_settings(self, settings):
        """Keep button order and loop time of the view rows in the app's settings file."""
        root = self.rootObject()
        if root is None:
            return
        try:
            prefs = json.loads(settings.value("views", "{}"))
        except (TypeError, ValueError):
            prefs = {}
        root.setProperty("prefs", prefs)
        root.savePrefs.connect(lambda text: settings.setValue("views", text))

    def set_port(self, port):
        self.url = f"http://127.0.0.1:{port}/"

    def update_data(self, data):
        if self.rootObject() is not None:
            self.rootObject().setProperty("d", dashboard_values(data))
