"""Power draw of graphics card, mini PC and monitors, energy counter and electricity cost. Read-only towards the hardware.

GPU/eGPU: nvidia-smi (power of the card only, without enclosure or power supply losses).
CPU: LibreHardwareMonitor's web server (Options -> Remote Web Server -> Run), started as administrator.
Mini PC, eGPU supply and monitors cannot be measured from software and are estimated: the mini PC from the CPU load
between the review figures of the GMKtec without external card, plus dock and power supply losses of the eGPU,
plus each active monitor (watts in power_config.json).
Real measurement of the whole desk is planned through Home Assistant.
History: SQLite file power_log.db with the table "daily" and the views "monthly" and "yearly".
Energy is only counted while this program is running.
"""
import csv
import json
import re
import sqlite3
import subprocess
import threading
import time
import urllib.request
from contextlib import closing
from datetime import date
from pathlib import Path

import psutil

from system_stats import NO_WINDOW, number, short_name

LHM_URL = "http://127.0.0.1:8085/data.json"
BASE_DIR = Path(__file__).resolve().parent
MAX_GAP = 10.0            # seconds; longer pauses (standby, hang) are not counted
SAVE_EVERY = 30.0
MINI_IDLE = 10.1          # W at the wall, idle (GMKtec review, without external graphics card)
MINI_LOAD = 69.8          # W at the wall, average under load (same review)
EGPU_BASE = 10.0          # W, OCuLink dock and power supply fan (assumption)
EGPU_EFFICIENCY = 0.87    # eGPU power supply (assumption)
MONITORS = ("ASUS 1", "ASUS 2", "LG")
DEFAULT_CONFIG = {
    "price": 0.35,        # EUR per kWh
    "monitors": "auto",   # "auto" or a list out of MONITORS
    "asus_w": 38,         # XG32VQR, maker's figure "< 38 W" (more with HDR / full brightness)
    "lg_w": 30,           # assumption until the LG model is known
}

FIELDS = ("pc_kwh", "monitor_kwh", "cpu_kwh", "gpu_kwh", "cost_eur", "seconds")
SCHEMA = """
CREATE TABLE IF NOT EXISTS daily(
    day TEXT PRIMARY KEY, pc_kwh REAL NOT NULL, monitor_kwh REAL NOT NULL, cpu_kwh REAL NOT NULL,
    gpu_kwh REAL NOT NULL, cost_eur REAL NOT NULL, seconds REAL NOT NULL, note TEXT NOT NULL DEFAULT '');
CREATE VIEW IF NOT EXISTS monthly AS SELECT substr(day, 1, 7) AS month, SUM(pc_kwh) AS pc_kwh,
    SUM(monitor_kwh) AS monitor_kwh, SUM(pc_kwh + monitor_kwh) AS total_kwh, SUM(cost_eur) AS cost_eur,
    SUM(seconds) / 3600 AS hours FROM daily GROUP BY 1;
CREATE VIEW IF NOT EXISTS yearly AS SELECT substr(day, 1, 4) AS year, SUM(pc_kwh) AS pc_kwh,
    SUM(monitor_kwh) AS monitor_kwh, SUM(pc_kwh + monitor_kwh) AS total_kwh, SUM(cost_eur) AS cost_eur,
    SUM(seconds) / 3600 AS hours FROM daily GROUP BY 1;
"""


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


def mini_pc_power(load, cpu=None):
    """Estimated wall power of the mini PC for a CPU load of 0..100 percent, never below the measured CPU package."""
    share = min(max(load, 0), 100) / 100
    return max(MINI_IDLE + (MINI_LOAD - MINI_IDLE) * share, cpu or 0)


def match_monitors(names):
    """Maps the names of the connected screens to MONITORS (1 to 3 entries)."""
    found, asus = [], 0
    for name in names[:3]:
        upper = name.upper()
        if ("XG32" in upper or "ASUS" in upper or "AUS" in upper.split()) and asus < 2:
            asus += 1
            found.append(f"ASUS {asus}")
        elif "LG" not in found:         # LG reports names like "LG ULTRAGEAR" or only a model code
            found.append("LG")
        elif asus < 2:
            asus += 1
            found.append(f"ASUS {asus}")
    return found or ["ASUS 1"]


class PowerMeter:
    """Call sample() regularly. The other public methods may be called from the GUI thread."""

    def __init__(self, folder=BASE_DIR):
        self.folder = Path(folder)
        self.db_file = self.folder / "power_log.db"
        self.config_file = self.folder / "power_config.json"
        self.lock = threading.Lock()
        self.config = dict(DEFAULT_CONFIG)
        old = self._read_json(self.folder / "power_log.json")      # history of the first version
        if "price" in old:
            self.config["price"] = old["price"]
        saved = self._read_json(self.config_file)
        self.config.update({k: v for k, v in saved.items()
                            if k in DEFAULT_CONFIG and (k == "monitors" or isinstance(v, (int, float)))})
        self.screens = []
        self.days, self.dirty, self.loaded, self.db_error = {}, set(), False, ""
        self._load(old.get("days", {}))
        if not saved:
            self.save_config()
        self.last = None
        self.saved_at = time.monotonic()

    @staticmethod
    def _read_json(path):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    # ---------------------------------------------------------------- storage
    def _load(self, old_days):
        try:
            with closing(sqlite3.connect(self.db_file, timeout=2)) as db, db:
                db.executescript(SCHEMA)
                for day, kwh in old_days.items():       # only CPU + GPU were measured back then
                    db.execute("INSERT OR IGNORE INTO daily VALUES(?,?,0,0,0,?,0,?)",
                               (day, kwh, kwh * self.config["price"], "nur CPU+GPU gemessen"))
                for row in db.execute(f"SELECT day, {', '.join(FIELDS)}, note FROM daily"):
                    self.days[row[0]] = dict(zip(FIELDS + ("note",), row[1:]))
            self.loaded, self.db_error = True, ""
        except sqlite3.Error as error:
            self.db_error = str(error)

    def save(self):
        self.saved_at = time.monotonic()
        if not self.loaded:             # never overwrite a history that could not be read
            return
        with self.lock:
            rows = [(d, *(self.days[d][f] for f in FIELDS), self.days[d]["note"]) for d in self.dirty]
        try:
            with closing(sqlite3.connect(self.db_file, timeout=2)) as db, db:
                db.executemany("INSERT OR REPLACE INTO daily VALUES(?,?,?,?,?,?,?,?)", rows)
            with self.lock:
                self.dirty -= {r[0] for r in rows}
            self.db_error = ""
        except sqlite3.Error as error:
            self.db_error = str(error)

    def save_config(self):
        try:
            self.config_file.write_text(json.dumps(self.config, indent=1), encoding="utf-8")
        except OSError:
            pass

    # ---------------------------------------------------------------- settings
    def price_step(self, cents):
        self.config["price"] = round(max(0.01, self.config["price"] + cents / 100), 2)
        self.save_config()

    def monitor_step(self, kind, watts):
        key = "lg_w" if kind == "lg" else "asus_w"
        self.config[key] = min(max(self.config[key] + watts, 0), 200)
        self.save_config()

    def set_screens(self, names):
        self.screens = list(names)

    def active_monitors(self):
        chosen = self.config["monitors"]
        if isinstance(chosen, list):
            chosen = [m for m in MONITORS if m in chosen]
            if chosen:
                return chosen
        return match_monitors(self.screens)

    def toggle_monitor(self, name):
        """"auto" returns to detection; a monitor name switches it on or off (at least one stays on)."""
        if name == "auto":
            self.config["monitors"] = "auto"
        elif name in MONITORS:
            chosen = set(self.active_monitors()) ^ {name}
            if not chosen:
                return
            self.config["monitors"] = [m for m in MONITORS if m in chosen]
        self.save_config()

    def monitor_watts(self, name):
        return self.config["lg_w" if name == "LG" else "asus_w"]

    # ---------------------------------------------------------------- counting
    def add(self, pc, monitors, cpu, gpu, now, day=None):
        """Integrate the power (watts) since the previous call."""
        if self.last is not None and 0 < now - self.last <= MAX_GAP:
            seconds = now - self.last
            factor = seconds / 3_600_000
            with self.lock:
                key = day or date.today().isoformat()
                row = self.days.setdefault(key, {**dict.fromkeys(FIELDS, 0.0), "note": ""})
                row["pc_kwh"] += pc * factor
                row["monitor_kwh"] += monitors * factor
                row["cpu_kwh"] += cpu * factor
                row["gpu_kwh"] += gpu * factor
                row["cost_eur"] += (pc + monitors) * factor * self.config["price"]
                row["seconds"] += seconds
                self.dirty.add(key)
        self.last = now

    def periods(self, length):
        """Newest first: [(period, sums)]; length 10 = days, 7 = months, 4 = years."""
        result = {}
        with self.lock:
            for day, row in self.days.items():
                sums = result.setdefault(day[:length], dict.fromkeys(FIELDS, 0.0))
                for field in FIELDS:
                    sums[field] += row[field]
        return sorted(result.items(), reverse=True)

    def export_csv(self):
        """Writes days, months and years as CSV for Excel (German locale). Returns the folder."""
        target = self.folder / "Verbrauch"
        target.mkdir(exist_ok=True)
        for filename, title, length in (("verbrauch_tage.csv", "Tag", 10), ("verbrauch_monate.csv", "Monat", 7),
                                        ("verbrauch_jahre.csv", "Jahr", 4)):
            with open(target / filename, "w", newline="", encoding="utf-8-sig") as handle:
                out = csv.writer(handle, delimiter=";")
                out.writerow([title, "PC kWh", "Monitore kWh", "Gesamt kWh", "Kosten EUR", "Stunden"])
                for period, s in self.periods(length):
                    values = (s["pc_kwh"], s["monitor_kwh"], s["pc_kwh"] + s["monitor_kwh"], s["cost_eur"],
                              s["seconds"] / 3600)
                    out.writerow([period] + [f"{v:.3f}".replace(".", ",") for v in values])
        return target

    def sample(self):
        gpus, cpu = gpu_powers(), cpu_power()
        load = psutil.cpu_percent()
        mini = mini_pc_power(load, cpu)
        card = sum(w for _, w in gpus)
        pc = mini + ((card + EGPU_BASE) / EGPU_EFFICIENCY if gpus else 0)
        active = self.active_monitors()
        monitors = sum(self.monitor_watts(m) for m in active)
        self.add(pc, monitors, cpu or 0, card, time.monotonic())
        if time.monotonic() - self.saved_at >= SAVE_EVERY:
            self.save()
        return self.values(gpus, cpu, load, mini, pc, active, monitors)

    # ---------------------------------------------------------------- texts for dashboard.qml
    def values(self, gpus, cpu, load, mini, pc, active, monitors):
        def watts(value):
            return f"{number(value, 1)} W"

        def table(length, count):
            rows = []
            for period, s in self.periods(length)[:count]:
                if length == 10:
                    label = f"{period[8:10]}.{period[5:7]}.{period[:4]}"
                elif length == 7:
                    label = f"{period[5:7]}/{period[:4]}"
                else:
                    label = period
                if length == 10 and self.days[period]["note"]:
                    label += " *"               # older value: only CPU + GPU were measured
                rows.append([label, number(s["pc_kwh"], 2), number(s["monitor_kwh"], 2),
                             number(s["pc_kwh"] + s["monitor_kwh"], 2), f"{number(s['cost_eur'], 2)} €",
                             f"{number(s['seconds'] / 3600, 1)} h" if s["seconds"] else "–"])
            return rows

        today = date.today().isoformat()

        def current(length):
            s = dict(self.periods(length)).get(today[:length], dict.fromkeys(FIELDS, 0.0))
            kwh = s["pc_kwh"] + s["monitor_kwh"]
            return (f"{number(kwh, 2)} kWh  ·  {number(s['cost_eur'], 2)} €",
                    f"PC {number(s['pc_kwh'], 2)}  ·  Monitore {number(s['monitor_kwh'], 2)} kWh")

        gpu_total = sum(w for _, w in gpus)
        measured = f" · CPU {number(cpu)} W" if cpu is not None else ""
        manual = isinstance(self.config["monitors"], list)
        day, month, year = current(10), current(7), current(4)
        return {"gpu": watts(gpu_total) if gpus else "–",
                "gpuNote": " · ".join(f"{n} {number(w)} W" for n, w in gpus) if len(gpus) > 1
                           else (gpus[0][0] if gpus else "nvidia-smi liefert keinen Wert"),
                "mini": "ca. " + watts(mini), "miniNote": f"Last {number(load)} %{measured}",
                "pc": "ca. " + watts(pc), "pcNote": "Mini-PC + eGPU mit Netzteil" if gpus else "nur Mini-PC",
                "monitors": "ca. " + watts(monitors),
                "monitorNote": f"{len(active)} aktiv: {', '.join(active)}" + (" (manuell)" if manual else ""),
                "total": "ca. " + watts(pc + monitors), "totalNote": "PC + Monitore, hochgerechnet",
                "today": day[0], "todayNote": day[1], "month": month[0], "monthNote": month[1],
                "year": year[0], "yearNote": year[1],
                "asusWatts": f"{self.config['asus_w']} W", "lgWatts": f"{self.config['lg_w']} W",
                "monitorAuto": not manual,
                "monitorList": [{"key": m, "on": m in active} for m in MONITORS],
                "price": f"{number(self.config['price'], 2)} €/kWh",
                "days": table(10, 7), "months": table(7, 12), "years": table(4, 5),
                "dbError": self.db_error}
