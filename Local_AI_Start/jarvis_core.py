"""Qt-free logic for running Jarvis (Project FreeJarvis) against the local model server.

Jarvis itself stays unmodified. It gets its own data folder (jarvis_data) in which the model
settings are written before every start.
"""
import hashlib
import hmac
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import psutil

DEFAULT_JARVIS_DIR = r"C:\Users\mail\AI_Coworker_Claude\Tools_Central\Jarvis (Peronal Assistant)"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def jarvis_dir():
    return Path(os.environ.get("LOCALAI_JARVIS", DEFAULT_JARVIS_DIR))


def check_pin(pin, pin_file):
    """True if the PIN matches the salted PBKDF2 hash in pin_file. Missing or broken file: False."""
    try:
        data = json.loads(Path(pin_file).read_text(encoding="utf-8"))
        digest = hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(data["salt"]), data["iterations"])
        return hmac.compare_digest(digest.hex(), data["hash"])
    except (OSError, ValueError, KeyError, TypeError):
        return False


def write_settings(data_dir, port, alias, uncensored, allow_online):
    """Point Jarvis at the local server. Other settings made in the Jarvis UI are kept."""
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / "einstellungen.json"
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        settings = {}
    settings.update({"anbieter": "openai", "openai_url": f"http://127.0.0.1:{port}/v1", "modell": alias,
                     "strikt_lokal": not allow_online})
    if uncensored:                       # an uncensored model never gets access to the PC
        # Jarvis 3.1 adds full PC access (shell, files, mouse): switch it off and drop "always allow" rules
        settings.update({"pc_an": False, "pc_voll": False, "pc_stufe": "vorsichtig", "pc_immer": []})
    path.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")


def free_port(first=5050, tries=10):
    for port in range(first, first + tries):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
            except OSError:
                continue
        return port
    raise OSError(f"Kein freier Port zwischen {first} und {first + tries - 1}.")


def start(data_dir, port, log):
    folder = jarvis_dir()
    if not (folder / "jarvis" / "__main__.py").is_file():
        raise OSError(f"Jarvis nicht gefunden: {folder}")
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    command = [sys.executable, "-m", "jarvis", "--port", str(port), "--daten", str(data_dir), "--kein-browser"]
    with open(log, "wb") as out:
        return subprocess.Popen(command, cwd=str(folder), env=env, stdin=subprocess.DEVNULL, stdout=out,
                                stderr=subprocess.STDOUT, creationflags=NO_WINDOW)


def stop(proc):
    """Jarvis runs as watchdog plus child process: end both."""
    if not proc or proc.poll() is not None:
        return
    try:
        root = psutil.Process(proc.pid)
        tree = [*root.children(recursive=True), root]
    except psutil.NoSuchProcess:
        return
    for p in tree:
        try:
            p.kill()
        except psutil.NoSuchProcess:
            pass
    psutil.wait_procs(tree, timeout=5)
