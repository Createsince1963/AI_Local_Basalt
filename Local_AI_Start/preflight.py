"""Steps 1 and 2 of every model start: measure RAM and VRAM and free memory, shown in the loading dialog."""
import json
import os
import subprocess
import urllib.request

import psutil
from PySide6.QtCore import QEventLoop, QTimer

# Estimated free memory in GB an engine needs to load without trouble; adjust if your models differ.
NEEDS = {"basalt": {"ram": 15.5, "vram": 9}, "strata": {"ram": 14, "vram": 9}}
COMFY_PORTS = (8188, 8190)
# Programs closed automatically when memory is short (asked to close, never forced). Edit to taste.
AUTO_CLOSE = ("chrome.exe",)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def nvidia(query):
    try:
        return subprocess.run(["nvidia-smi", query, "--format=csv,noheader,nounits"], capture_output=True,
                              text=True, timeout=5, creationflags=NO_WINDOW).stdout.strip().splitlines()
    except Exception:
        return []


def free_memory():
    """(free RAM, free VRAM) in GB; VRAM is None without nvidia-smi."""
    ram = psutil.virtual_memory().available / 2**30
    try:
        vram = float(nvidia("--query-gpu=memory.free")[0]) / 1024
    except (IndexError, ValueError):
        vram = None
    return ram, vram


def top_ram(count=6):
    """The programs using the most RAM, processes of the same name added up."""
    total = {}
    for proc in psutil.process_iter(["name", "memory_info"]):
        info = proc.info
        if info["memory_info"]:
            total[info["name"] or "?"] = total.get(info["name"] or "?", 0) + info["memory_info"].rss
    return [(name, size / 2**30) for name, size in sorted(total.items(), key=lambda x: -x[1])[:count]]


def gpu_programs():
    """Names of the programs on the GPU (Windows usually reports no memory per process)."""
    names = [os.path.basename(line.split(",", 1)[1].strip().replace("\\", "/"))
             for line in nvidia("--query-compute-apps=pid,process_name") if "," in line]
    return sorted({n for n in names if n and not n.startswith("[")})


def comfy_running(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/system_stats", timeout=1) as response:
            return "devices" in json.load(response)
    except Exception:
        return False


def comfy_unload(port):
    """Asks ComfyUI to unload its models; ComfyUI itself keeps running."""
    request = urllib.request.Request(f"http://127.0.0.1:{port}/free",
                                     data=b'{"unload_models":true,"free_memory":true}',
                                     headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=5):
        pass


def close_program(name):
    """Asks the program to close, as its close button would. Never forced, so it can still ask to save."""
    subprocess.run(["taskkill", "/IM", name], capture_output=True, timeout=10, creationflags=NO_WINDOW)


def wait_until_settled(min_s=3, max_s=30, tolerance=0.2, stop=lambda: False):
    """Waits until free RAM and VRAM stop changing: Windows releases them a moment after a server has ended.

    Returns after at least min_s seconds once three samples in a row differ by less than tolerance GB,
    and after max_s seconds at the latest. The window stays responsive.
    """
    samples = []
    for second in range(1, max_s + 1):
        loop = QEventLoop()
        QTimer.singleShot(1000, loop.quit)
        loop.exec()
        if stop():
            return
        ram, vram = free_memory()
        samples = (samples + [(ram, vram or 0)])[-3:]
        if second >= min_s and len(samples) == 3 and all(max(v) - min(v) < tolerance for v in zip(*samples)):
            return


def free_steps():
    """(description, action) pairs, the harmless ones first."""
    for port in COMFY_PORTS:
        if comfy_running(port):
            yield f"ComfyUI-Modelle entladen (Port {port})", lambda p=port: comfy_unload(p)
    running = {(p.info["name"] or "").lower() for p in psutil.process_iter(["name"])}
    for name in AUTO_CLOSE:
        if name.lower() in running:
            yield f"{name} schließen", lambda n=name: close_program(n)


def memory_values(need):
    """Current figures for the dialog and whether they are sufficient."""
    ram, vram = free_memory()
    values = {"free_ram": (ram, psutil.virtual_memory().total / 2**30, need["ram"])}
    try:
        total = float(nvidia("--query-gpu=memory.total")[0]) / 1024
    except (IndexError, ValueError):
        total = None
    if vram is not None and total:
        values["free_vram"] = (vram, total, need["vram"])
    return values, all(free >= needed for free, _, needed in values.values())


def check_before_start(card, key, title):
    """Runs steps 1 and 2 in the loading dialog; False only when the user cancels."""
    need, stop = NEEDS[key], lambda: card.cancelled
    card.begin_memory(title)
    wait_until_settled(stop=stop)
    values, enough = memory_values(need)
    done = []
    card.show_memory(0, "Speicher gemessen.", enough, values)
    if not enough:
        for text, action in free_steps():
            if stop():
                return False
            card.show_memory(1, "  ·  ".join(done + [text + " …"]), enough, values)
            try:
                action()
                done.append(text)
            except (OSError, subprocess.SubprocessError) as err:
                done.append(f"{text} fehlgeschlagen: {err}")
            wait_until_settled(stop=stop)
            values, enough = memory_values(need)
            if enough:
                break
    if stop():
        return False
    result = "Speicher reicht." if enough else "Mehr lässt sich nicht automatisch freimachen, es wird trotzdem geladen."
    card.show_memory(1, "  ·  ".join(done + [result]), enough, values)
    wait_until_settled(min_s=2, max_s=2, stop=stop)      # leave the result readable for a moment
    return not stop()
