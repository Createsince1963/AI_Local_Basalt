"""Open CAD Studio card: start the editor with a new drawing, confirm the MCP server, register it for Claude Code.

The check talks to the same bridge Claude Code uses (`<exe> --mcp`, JSON-RPC over stdin/stdout), so a green
status means a client can really reach the running editor. Everything works offline.
"""
import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path

import psutil
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

DEFAULT_EXE = Path.home() / "AI_Coworker_Claude" / "Open CAD Studio" / "P3D-CAD-Studio_2026.exe"
SERVER_NAME = "opencadstudio"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
MUTED, GREEN, AMBER, RED = "#8a97bd", "#22c55e", "#f59e0b", "#ef4444"


def editor_running(exe):
    """True if a GUI editor process exists (bridge and headless server processes do not count)."""
    for proc in psutil.process_iter(["name", "cmdline"]):
        if (proc.info["name"] or "").lower() != exe.name.lower():
            continue
        args = proc.info["cmdline"] or []
        if "--mcp" not in args and "--serve" not in args:
            return True
    return False


class Bridge:
    """Minimal MCP stdio client for one check."""

    def __init__(self, exe):
        self.proc = subprocess.Popen([str(exe), "--mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, encoding="utf-8", errors="replace",
                                     creationflags=NO_WINDOW)
        self.lines = queue.Queue()
        self.last_id = 0
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.proc.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def send(self, message):
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
        self.proc.stdin.flush()

    def request(self, method, params, timeout=20):
        self.last_id += 1
        self.send({"id": self.last_id, "method": method, "params": params})
        end = time.monotonic() + timeout
        while True:
            try:
                line = self.lines.get(timeout=max(0.1, end - time.monotonic()))
            except queue.Empty:
                raise RuntimeError(f"no answer to {method}") from None
            if line is None:
                raise RuntimeError("connection closed")
            try:
                reply = json.loads(line)
            except ValueError:
                continue
            if reply.get("id") == self.last_id:
                if "error" in reply:
                    raise RuntimeError(reply["error"].get("message", "MCP error"))
                return reply["result"]

    def tool(self, name, arguments):
        """Call a tool and return its decoded JSON payload."""
        result = self.request("tools/call", {"name": name, "arguments": arguments})
        text = "".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
        if result.get("isError"):
            raise RuntimeError(text or f"{name} failed")
        try:
            return json.loads(text)
        except ValueError:
            return result.get("structuredContent")

    def close(self):
        # Stops only the bridge started here; the editor keeps running.
        self.proc.kill()


class CadWorker(QThread):
    """Starts the editor if needed, waits for an MCP session and makes sure a drawing is open."""

    progress = Signal(str)
    result = Signal(bool, str)

    def __init__(self, exe):
        super().__init__()
        self.exe = exe

    def run(self):
        bridge = None
        try:
            if not editor_running(self.exe):
                self.progress.emit("Editor startet …")
                subprocess.Popen([str(self.exe)], cwd=str(self.exe.parent))
            bridge = Bridge(self.exe)
            bridge.request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                          "clientInfo": {"name": "local-ai-start", "version": "1.0"}})
            bridge.send({"method": "notifications/initialized"})
            self.progress.emit("Prüfe MCP-Server …")
            sessions = []
            for _ in range(30):
                sessions = bridge.tool("ocs_sessions", {"launch_if_none": False})
                if sessions:
                    break
                self.sleep(1)
            if not sessions:
                raise RuntimeError("Editor meldet keine Sitzung. Ist MCP im Editor (Knopf 'MCP') aktiv?")
            state = bridge.tool("ocs_inspect", {})
            documents = state.get("documents", []) if isinstance(state, dict) else []
            drawings = [d for d in documents if not d.get("start")]
            if not drawings:
                bridge.tool("ocs_new", {})
                title = "neue Zeichnung angelegt"
            else:
                title = "offene Zeichnung: " + ", ".join(d.get("title", "?") for d in drawings)
            self.result.emit(True, f"MCP-Server läuft  ·  {title}")
        except Exception as err:  # report every failure in the card instead of ending the thread silently
            self.result.emit(False, f"MCP-Server nicht erreichbar: {err}")
        finally:
            if bridge:
                bridge.close()


class CadCard(QWidget):
    summary = Signal(str, str)          # short state and colour for the closed list entry

    def __init__(self, settings):
        super().__init__()
        self.exe = Path(settings.value("cad_exe", str(DEFAULT_EXE)))
        self.worker = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        line = QHBoxLayout()
        self.button = QPushButton("Open CAD Studio öffnen")
        self.button.clicked.connect(self.open_editor)
        self.status = QLabel("○ nicht geprüft")
        self.status.setWordWrap(True)
        line.addWidget(self.button)
        line.addWidget(self.status, 1)
        layout.addLayout(line)

    def say(self, text, color):
        self.status.setStyleSheet(f"color:{color};font-weight:600")
        self.status.setText(text)
        word = {GREEN: "läuft", AMBER: "startet …", RED: "Fehler"}.get(color, "")
        self.summary.emit(f"{text[0]} {word}", color)

    def open_editor(self):
        if self.worker and self.worker.isRunning():
            return
        if not self.exe.is_file():
            self.say(f"Nicht gefunden: {self.exe}", RED)
            return
        self.button.setEnabled(False)
        self.say("◌ Starte …", AMBER)
        self.worker = CadWorker(self.exe)
        self.worker.progress.connect(lambda text: self.say(f"◌ {text}", AMBER))
        self.worker.result.connect(self.done)
        self.worker.start()

    def done(self, ok, text):
        self.button.setEnabled(True)
        self.say(("● " if ok else "✖ ") + text, GREEN if ok else RED)

    def register(self, folder):
        """Add the server to <folder>/.mcp.json so Claude Code (CLI) loads it. Returns an error text or None."""
        if not self.exe.is_file():
            return None                      # CAD is optional, Claude starts without it
        path = Path(folder) / ".mcp.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
            servers = data.setdefault("mcpServers", {})
            entry = {"command": str(self.exe), "args": ["--mcp"]}
            if servers.get(SERVER_NAME) == entry:
                return None
            servers[SERVER_NAME] = entry
            temp = path.with_name(".mcp.json.tmp")
            temp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            os.replace(temp, path)
        except (OSError, ValueError, AttributeError) as err:
            return f".mcp.json nicht aktualisiert: {err}"
        return None

    def wait(self):
        if self.worker:
            self.worker.wait(5000)
