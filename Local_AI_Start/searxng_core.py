"""Qt-free logic for running the local SearXNG (web search for Jarvis)."""
import os
import socket
import subprocess
from pathlib import Path

DEFAULT_SEARXNG_DIR = r"C:\Users\mail\AI_Coworker_Claude\Tools_Central\SearXNG"
PORT = 8890
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def searxng_dir():
    return Path(os.environ.get("LOCALAI_SEARXNG", DEFAULT_SEARXNG_DIR))


def is_running(port=PORT):
    """True if something already listens on the search port."""
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def start(log):
    """Start SearXNG without a console window. Returns None if it is already running."""
    if is_running():
        return None
    folder = searxng_dir()
    python = folder / "venv" / "Scripts" / "python.exe"
    if not (folder / "venv" / ".installed").is_file() or not python.is_file():
        raise OSError(f"SearXNG ist nicht eingerichtet: einmal {folder}\\start_searxng.cmd ausführen.")
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    with open(log, "wb") as out:
        return subprocess.Popen([str(python), str(folder / "run_searxng.py")], cwd=str(folder), env=env,
                                stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                creationflags=NO_WINDOW)
