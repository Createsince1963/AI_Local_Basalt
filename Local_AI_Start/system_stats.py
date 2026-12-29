"""Hardware and security figures for the dashboard. Read-only: nothing is stopped, blocked or changed."""
import functools
import ipaddress
import platform
import re
import subprocess
import time
from collections import deque
from pathlib import Path

import psutil

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
WINDOWS_SERVICES = {"system", "svchost.exe", "lsass.exe", "services.exe", "wininit.exe", "spoolsv.exe"}
AI_PROCESSES = {"basalt.exe", "claude.exe", "python.exe", "pythonw.exe"}
HISTORY = 60


def number(value, digits=0):
    """German number format."""
    return f"{value:,.{digits}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def gpu_stats():
    """Load, memory, temperature, power and clock of the first NVIDIA GPU, or None."""
    query = "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw,clocks.sm"
    try:
        out = subprocess.run(["nvidia-smi", query, "--format=csv,noheader,nounits"], capture_output=True,
                             text=True, timeout=5, creationflags=NO_WINDOW).stdout
        name, *values = [part.strip() for part in out.splitlines()[0].split(",")]
        load, used, total, temp, power, clock = (float(v) for v in values)
        return {"name": name, "load": load, "used": used / 1024, "total": total / 1024,
                "temp": temp, "power": power, "clock": clock}
    except Exception:
        return None


def short_name(name):
    """Drops vendor boilerplate: 'NVIDIA GeForce RTX 5070' -> 'RTX 5070'."""
    name = re.sub(r"\((R|TM)\)|NVIDIA|GeForce|\d+-Core Processor|\bProcessor\b|\bCPU\b|(with|w/) Radeon.*|@.*", "", name or "")
    return " ".join(name.split())


@functools.lru_cache(maxsize=1)
def cpu_name():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return " ".join(winreg.QueryValueEx(key, "ProcessorNameString")[0].split())
    except (ImportError, OSError):
        return platform.processor() or "CPU"


@functools.lru_cache(maxsize=1)
def main_gpu_label():
    """'RTX 5070 · 12 GB' as reported by nvidia-smi, '' without an NVIDIA card."""
    gpu = gpu_stats()
    return f"{short_name(gpu['name'])} · {round(gpu['total'])} GB" if gpu else ""


@functools.lru_cache(maxsize=1)
def hardware_names():
    """Graphics cards and processor of this PC, read once."""
    from desktop_widget import dxgi_adapters, integrated_adapter
    found = integrated_adapter(dxgi_adapters())
    gpu, cpu = main_gpu_label(), short_name(cpu_name())
    igpu = short_name(found[1]) if found else ""
    parts = [f"GPU {gpu}" if gpu else "", f"Intern {igpu}" if igpu else "", f"CPU {cpu}"]
    return {"gpu": gpu, "igpu": igpu, "cpu": cpu, "line": "   |   ".join(p for p in parts if p)}


# usable GB/s per lane and direction for each PCIe generation
PCIE_LANE_GBS = {1: 0.25, 2: 0.5, 3: 0.985, 4: 1.969, 5: 3.938}


def pcie_stats():
    """Link state and momentary throughput of the first NVIDIA GPU (eGPU over OCuLink included), or None.

    rx is what the GPU receives, tx what it sends back; both in MB/s, None if the driver does not report them.
    """
    def smi(*args):
        return subprocess.run(["nvidia-smi", *args], capture_output=True, text=True, timeout=5,
                              creationflags=NO_WINDOW).stdout

    try:
        line = smi("--query-gpu=pcie.link.gen.current,pcie.link.width.current",
                   "--format=csv,noheader,nounits").splitlines()[0]
        gen, width = (int(v) for v in line.split(","))
    except Exception:
        return None
    link = {"gen": gen, "width": width, "max": PCIE_LANE_GBS.get(gen, 0) * width * 1000, "rx": None, "tx": None}
    try:
        for row in smi("dmon", "-s", "t", "-c", "1").splitlines():
            parts = row.split()
            if len(parts) >= 3 and parts[0] == "0":
                link["rx"], link["tx"] = float(parts[1]), float(parts[2])
                break
    except Exception:
        pass                                  # the link state alone is still worth showing
    return link


class Hardware:
    def __init__(self, drive):
        self.drive = drive
        self.history = {key: deque(maxlen=HISTORY) for key in
                        ("cpu", "ram", "gpu", "vram", "temp", "disk", "down", "up")}
        self.last_io = None
        psutil.cpu_percent(percpu=True)  # the first call only sets the reference point

    def rates(self):
        """Disk, download and upload rate in MB/s since the previous call."""
        disk = psutil.disk_io_counters()
        nics = [c for n, c in psutil.net_io_counters(pernic=True).items() if "loopback" not in n.lower() and n != "lo"]
        now = (time.monotonic(), disk.read_bytes + disk.write_bytes if disk else 0,
               sum(c.bytes_recv for c in nics), sum(c.bytes_sent for c in nics))
        previous, self.last_io = self.last_io, now
        if not previous:
            return 0.0, 0.0, 0.0
        seconds = max(now[0] - previous[0], 0.1)
        return tuple(max(now[i] - previous[i], 0) / seconds / 2**20 for i in (1, 2, 3))

    def top_processes(self):
        cores = psutil.cpu_count() or 1
        found = []
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                load = proc.cpu_percent() / cores  # process_iter reuses the objects between calls
            except psutil.Error:
                continue
            if proc.info["pid"] != 0:
                found.append((load, proc.info["name"] or "?"))
        return [{"name": n, "value": f"{number(v, 1)} %", "share": min(v / 100, 1)}
                for v, n in sorted(found, reverse=True)[:5]]

    def sample(self, gpu):
        cores = psutil.cpu_percent(percpu=True)
        cpu = sum(cores) / len(cores)
        mem, swap = psutil.virtual_memory(), psutil.swap_memory()
        disk, down, up = self.rates()
        h = self.history
        for key, value in (("cpu", cpu), ("ram", mem.percent), ("disk", disk), ("down", down), ("up", up)):
            h[key].append(value)

        def tile(title, value, note, key, color):
            return {"title": title, "value": value, "note": note, "history": list(h[key]), "color": color}

        try:
            free = f"{number(psutil.disk_usage(self.drive).free / 2**30)} GB frei"
        except OSError:
            free = ""
        frequency = psutil.cpu_freq()
        tiles = [
            tile("CPU", f"{number(cpu)} %", f"{len(cores)} Threads"
                 + (f"  ·  {number(frequency.current / 1000, 1)} GHz" if frequency else ""), "cpu", "#22C55E"),
            tile("RAM", f"{number(mem.percent)} %",
                 f"{number((mem.total - mem.available) / 2**30, 1)} / {number(mem.total / 2**30, 1)} GB",
                 "ram", "#3B82F6"),
        ]
        bars = [{"name": "RAM", "share": mem.percent / 100, "color": "#3B82F6",
                 "value": f"{number((mem.total - mem.available) / 2**30, 1)} / {number(mem.total / 2**30, 1)} GB"},
                {"name": "Auslagerung", "share": swap.percent / 100, "color": "#14B8A6",
                 "value": f"{number(swap.used / 2**30, 1)} / {number(swap.total / 2**30, 1)} GB"}]
        name = "Keine NVIDIA-GPU gefunden"
        if gpu:
            share = 100 * gpu["used"] / gpu["total"]
            for key, value in (("gpu", gpu["load"]), ("vram", share), ("temp", gpu["temp"])):
                h[key].append(value)
            name = gpu["name"]
            tiles += [
                tile("GPU", f"{number(gpu['load'])} %",
                     f"{number(gpu['clock'])} MHz  ·  {number(gpu['power'])} W", "gpu", "#22C55E"),
                tile("VRAM", f"{number(gpu['used'], 1)} GB", f"von {number(gpu['total'], 1)} GB", "vram", "#8B5CF6"),
                tile("GPU-Temperatur", f"{number(gpu['temp'])} °C", "unter 80 °C unkritisch", "temp",
                     "#22C55E" if gpu["temp"] < 80 else "#EF4444"),
            ]
            bars.append({"name": "VRAM", "share": share / 100, "color": "#8B5CF6",
                         "value": f"{number(gpu['used'], 1)} / {number(gpu['total'], 1)} GB"})
        tiles += [tile(f"Laufwerk {self.drive}", f"{number(disk, 1)} MB/s", free, "disk", "#F59E0B"),
                  tile("Netzwerk", f"{number(down + up, 2)} MB/s",
                       f"↓ {number(down, 2)}  ·  ↑ {number(up, 2)} MB/s", "down", "#3B82F6")]
        return {"tiles": tiles, "cores": [c / 100 for c in cores], "bars": bars, "gpuName": name,
                "down": [v * 1024 for v in h["down"]], "up": [v * 1024 for v in h["up"]],
                "processes": self.top_processes()}


def is_external(address):
    try:
        ip = ipaddress.ip_address(address.split("%")[0])
    except ValueError:
        return False
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return ip.is_global


def security_check(engine_ports, api_key, engine="Basalt"):
    """engine_ports: {title: port}; api_key: True/False from /health, or None if unknown."""
    try:
        connections = psutil.net_connections(kind="inet")
    except (psutil.Error, OSError):
        return {"checks": [{"state": "warn", "title": "Verbindungen", "text": "Keine Berechtigung zum Lesen"}],
                "listeners": [], "external": []}
    names = {}

    def name_of(pid):
        if pid not in names:
            try:
                names[pid] = psutil.Process(pid).name() if pid else "?"
            except psutil.Error:
                names[pid] = "?"
        return names[pid]

    def is_open(address):
        return address in ("0.0.0.0", "::")

    listening = [c for c in connections if c.status == psutil.CONN_LISTEN and c.laddr]
    checks = []
    for title, port in engine_ports.items():
        hosts = {c.laddr.ip for c in listening if c.laddr.port == port}
        if not hosts:
            checks.append({"state": "off", "title": f"{title} · Port {port}", "text": "läuft nicht"})
        elif all(h.startswith("127.") or h == "::1" for h in hosts):
            checks.append({"state": "ok", "title": f"{title} · Port {port}", "text": "nur auf diesem PC erreichbar"})
        else:
            checks.append({"state": "bad", "title": f"{title} · Port {port}", "text": "im Netzwerk erreichbar"})
    exposed = checks and any(c["state"] == "bad" for c in checks)
    if api_key is not None:
        checks.append({"state": "ok" if api_key else ("bad" if exposed else "warn"), "title": f"{engine} API-Key",
                       "text": "aktiv" if api_key else "keiner (lokal unkritisch)" if not exposed else "keiner"})

    listeners = sorted({(c.laddr.port, name_of(c.pid)) for c in listening if is_open(c.laddr.ip)
                        and name_of(c.pid).lower() not in WINDOWS_SERVICES})
    external = sorted({(name_of(c.pid), f"{c.raddr.ip}:{c.raddr.port}") for c in connections
                       if c.status == psutil.CONN_ESTABLISHED and c.raddr and is_external(c.raddr.ip)
                       and name_of(c.pid).lower() in AI_PROCESSES})
    checks.append({"state": "warn" if listeners else "ok", "title": "Offene Ports im Netzwerk",
                   "text": f"{len(listeners)} Programm-Port(s), ohne Windows-Dienste"})
    checks.append({"state": "warn" if external else "ok", "title": "Internet-Verbindungen der KI-Prozesse",
                   "text": f"{len(external)} aktiv" if external else "keine"})
    return {"checks": checks,
            "listeners": [{"name": n, "value": f"Port {p}"} for p, n in listeners],
            "external": [{"name": n, "value": a} for n, a in external]}
