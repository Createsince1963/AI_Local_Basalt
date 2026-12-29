"""Power draw of CPU and NVIDIA GPU(s), energy counter and electricity cost. Read-only towards the hardware.

GPU/eGPU: nvidia-smi (power of the card only, without enclosure or power supply losses).
CPU: LibreHardwareMonitor's web server (Options -> Remote Web Server -> Run), started as administrator.
The whole PC is not measured here; that is planned through Home Assistant.
"""
import json
import re
import subprocess
import time
import urllib.request
from datetime import date
from pathlib import Path

from system_stats import NO_WINDOW, number, short_name

LHM_URL = "http://127.0.0.1:8085/data.json"
STORE = Path(__file__).resolve().parent / "power_log.json"
DEFAULT_PRICE = 0.35      # EUR per kWh, adjustable in the dashboard
MAX_GAP = 10.0            # seconds; longer pauses (standby, hang) are not counted
SAVE_EVERY = 30.0


def gpu_powers():
    """[(name, watts)] for every NVIDIA GPU that reports its power draw."""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,power.draw", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5, creationflags=NO_WINDOW).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    found = []
    for line in out.splitlines():
        name, _, watts = line.rpartition(",")
        try:
            found.append((short_name(name.strip()), float(watts)))
        except ValueError:      # "[N/A]" or an error message
            pass
    return found


def cpu_package_power(tree):
    """Watts of the CPU package(s) in a LibreHardwareMonitor data.json tree, or None."""
    total, found, stack = 0.0, False, [(tree, False)]
    while stack:
        node, in_cpu = stack.pop()
        sensor = str(node.get("SensorId", "")).lower()
        in_cpu = in_cpu or "cpu" in str(node.get("HardwareId", "")).lower() or "cpu" in str(node.get("ImageURL", "")).lower()
        text, value = str(node.get("Text", "")), str(node.get("Value", ""))
        is_cpu = "cpu/" in sensor or in_cpu
        if is_cpu and text in ("Package", "CPU Package") and value.strip().endswith("W"):
            match = re.search(r"\d+(?:[.,]\d+)?", value)
            if match:
                total, found = total + float(match.group().replace(",", ".")), True
        stack.extend((child, in_cpu) for child in node.get("Children") or [])
    return total if found else None


def cpu_power():
    try:
        with urllib.request.urlopen(LHM_URL, timeout=1) as response:
            return cpu_package_power(json.load(response))
    except (OSError, ValueError):
        return None


class PowerMeter:
    """Call sample() regularly; price_step() changes the price (thread-safe enough for single assignments)."""

    def __init__(self, store=STORE):
        self.store = store
        try:
            saved = json.loads(store.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        self.price = saved.get("price", DEFAULT_PRICE)
        self.days = saved.get("days", {})           # "YYYY-MM-DD" -> kWh
        self.session = 0.0
        self.last = None
        self.saved_at = time.monotonic()

    def price_step(self, cents):
        self.price = round(max(0.01, self.price + cents / 100), 2)

    def save(self):
        try:
            self.store.write_text(json.dumps({"price": self.price, "days": self.days}, indent=1), encoding="utf-8")
        except OSError:
            pass
        self.saved_at = time.monotonic()

    def add(self, watts, now):
        """Integrate the power since the previous call."""
        if self.last is not None and 0 < now - self.last <= MAX_GAP:
            kwh = watts * (now - self.last) / 3_600_000
            self.session += kwh
            today = date.today().isoformat()
            self.days[today] = self.days.get(today, 0.0) + kwh
        self.last = now

    def sample(self):
        gpus, cpu = gpu_powers(), cpu_power()
        total = sum(w for _, w in gpus) + (cpu or 0)
        self.add(total, time.monotonic())
        if time.monotonic() - self.saved_at >= SAVE_EVERY:
            self.save()
        return self.values(gpus, cpu, total)

    def values(self, gpus, cpu, total):
        """Ready-formatted texts for dashboard.qml."""
        def watts(value):
            return "–" if value is None else f"{number(value, 1)} W"

        def energy(kwh):
            return f"{number(kwh, 3)} kWh", f"{number(kwh * self.price, 2)} €"

        today = self.days.get(date.today().isoformat(), 0.0)
        parts = (["CPU"] if cpu is not None else []) + (["GPU"] if gpus else [])
        return {"gpu": watts(sum(w for _, w in gpus) if gpus else None),
                "gpuNote": " · ".join(f"{n} {number(w)} W" for n, w in gpus) if len(gpus) > 1
                           else (gpus[0][0] if gpus else "nvidia-smi liefert keinen Wert"),
                "cpu": watts(cpu),
                "cpuNote": "Package (LibreHardwareMonitor)" if cpu is not None
                           else "LHM nicht erreichbar",
                "total": watts(total if parts else None),
                "totalNote": f"nur {' + '.join(parts)}, nicht ganzer PC" if parts else "keine Messwerte",
                "today": energy(today)[0], "todayCost": energy(today)[1],
                "session": "seit Start: {}  ·  {}".format(*energy(self.session)),
                "price": f"{number(self.price, 2)} €/kWh"}
