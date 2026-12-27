"""Check of free RAM and VRAM before a model server starts. Nothing is closed or emptied without a click."""
import json
import os
import subprocess
import urllib.request

import psutil
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QMessageBox

# Estimated free memory in GB an engine needs to load without trouble; adjust if your models differ.
NEEDS = {"basalt": {"ram": 14, "vram": 9}, "strata": {"ram": 14, "vram": 9}}
COMFY_URL = "http://127.0.0.1:8188"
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


def comfy_running():
    try:
        with urllib.request.urlopen(f"{COMFY_URL}/system_stats", timeout=1) as response:
            return "devices" in json.load(response)
    except Exception:
        return False


def comfy_unload():
    """Asks ComfyUI to unload its models; ComfyUI itself keeps running."""
    request = urllib.request.Request(f"{COMFY_URL}/free", data=b'{"unload_models":true,"free_memory":true}',
                                     headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=5):
        pass


def shortage(key, ram, vram):
    need, lines = NEEDS[key], []
    if ram < need["ram"]:
        lines.append(f"RAM: {ram:.1f} GB frei, empfohlen {need['ram']} GB")
    if vram is not None and vram < need["vram"]:
        lines.append(f"VRAM: {vram:.1f} GB frei, empfohlen {need['vram']} GB")
    return lines


def ask(parent, title, lines, comfy, note):
    """Shows the dialog; returns 'start', 'unload' or 'cancel'."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Warning)
    box.setWindowTitle(f"{title}: Speicher ist knapp")
    text = "\n".join(lines) + "\n\nGrößte RAM-Verbraucher:\n"
    text += "\n".join(f"   {name}   {size:.1f} GB" for name, size in top_ram())
    programs = gpu_programs()
    if programs:
        text += "\n\nProgramme auf der GPU:\n   " + ", ".join(programs)
    box.setText(text + (f"\n\n{note}" if note else ""))
    start = box.addButton("Trotzdem starten", QMessageBox.AcceptRole)
    unload = box.addButton("ComfyUI-Modelle entladen", QMessageBox.ActionRole) if comfy else None
    cancel = box.addButton("Abbrechen", QMessageBox.RejectRole)
    box.setDefaultButton(cancel)
    box.setEscapeButton(cancel)
    box.exec()
    clicked = box.clickedButton()
    return "start" if clicked is start else "unload" if unload and clicked is unload else "cancel"


def check_before_start(parent, key, title):
    """True when the server may start: enough memory, or the user chose to start anyway."""
    note = ""
    while True:
        lines = shortage(key, *free_memory())
        if not lines:
            return True
        choice = ask(parent, title, lines, comfy_running(), note)
        if choice != "unload":
            return choice == "start"
        try:
            comfy_unload()
        except OSError as err:
            note = f"Entladen fehlgeschlagen: {err}"
            continue
        loop = QEventLoop()               # give ComfyUI a moment, the window stays responsive
        QTimer.singleShot(3000, loop.quit)
        loop.exec()
        note = "ComfyUI wurde zum Entladen aufgefordert. Läuft dort ein Auftrag, wird erst danach Speicher frei."
