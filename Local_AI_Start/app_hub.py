"""Server for the Android app "AI Local Hub": pairing, dynamic menu, quiz, duel and school. No Qt imports here.

Pairing: the app sends the PIN shown on the PC once and gets a random device token. Only its hash is stored,
together with name, IP and MAC address. Home network only, plain HTTP: never forward this port in a router.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import socket
import ssl
import subprocess
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import quiz_mobile
import model_info
import quiz_stats
import quiz_voice
import quiz_web
from app_duel import Duel
from app_pages import DUEL_PAGE
from app_school import School
from app_school_page import SCHOOL_PAGE
from app_stats_page import STATS_PAGE
from quiz_game import TabletGame
from quiz_page import PAGE

PORT, DISCOVERY_PORT = 8091, 8092
TEST_FLAG, TEST_SECONDS = "test_ohne_pin.flag", 3600      # no PIN for one hour, see Test_ohne_PIN.bat
DEFAULT_MENU = [
    {"id": "quiz", "title": "Quiz Laura", "icon": "🧠", "url": "/quiz"},
    {"id": "schaetzen", "title": "Schätzfragen", "icon": "🔢", "url": "/schaetzen"},
    {"id": "urlaub", "title": "Urlaubssätze", "icon": "🌍", "url": "/urlaub"},
    {"id": "entfernung", "title": "Entfernungen", "icon": "📍", "url": "/entfernung"},
    {"id": "duell", "title": "Quiz-Duell", "icon": "⚔️", "url": "/duell"},
    {"id": "schule", "title": "Schule", "icon": "🎓", "url": "/schule"},
    {"id": "jarvis", "title": "Jarvis", "icon": "🤖", "url": "jarvis"},
]
# moves the session of the app from the address into the page and removes it from the address bar
PRELUDE = ('<head><script>(function(){var m=location.hash.match(/s=([\\w-]+)/);if(m){'
           'try{sessionStorage.setItem("token",m[1])}catch(e){}'
           'history.replaceState(null,"",location.pathname)}})()</script>')


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def mac_of(ip):
    """MAC address of a device in the home network from the ARP table of the PC, else ''."""
    try:
        out = subprocess.run(["arp", "-a", ip], capture_output=True, text=True, errors="replace", timeout=5,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    found = re.search(r"\b(?:[0-9a-fA-F]{2}[-:]){5}[0-9a-fA-F]{2}\b", out)
    return found.group(0).replace("-", ":").lower() if found else ""


class Devices:
    """Paired devices in app_data/devices.json."""

    def __init__(self, folder):
        self.folder = Path(folder) / "app_data"
        self.folder.mkdir(exist_ok=True)
        ignore = self.folder / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n", encoding="utf-8")
        self.path = self.folder / "devices.json"
        self.lock = threading.Lock()
        try:
            self.items = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.items = {}

    def _write(self):
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.items, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.path)

    def add(self, name, ip):
        token, ident = secrets.token_urlsafe(32), secrets.token_hex(8)
        mac = mac_of(ip)
        with self.lock:
            self.items[ident] = {"name": name, "hash": digest(token), "ip": ip, "mac": mac,
                                 "seen": time.strftime("%d.%m.%Y %H:%M")}
            self._write()
        return ident, token

    def check(self, token, ip):
        """Id of the device that owns this token, else None."""
        wanted = digest(str(token))
        with self.lock:
            for ident, item in self.items.items():
                if hmac.compare_digest(item["hash"], wanted):
                    item.update(ip=ip, mac=mac_of(ip) or item["mac"], seen=time.strftime("%d.%m.%Y %H:%M"))
                    self._write()
                    return ident
        return None

    def proof(self, ident, nonce):
        """Shows a paired app that this is its PC, before the app sends its token to a new address."""
        item = self.items.get(ident)
        return hmac.new(bytes.fromhex(item["hash"]), nonce.encode(), "sha256").hexdigest() if item else ""

    def remove(self, ident):
        with self.lock:
            if self.items.pop(ident, None):
                self._write()

    def listing(self):
        with self.lock:
            return [(ident, dict(item)) for ident, item in self.items.items()]


class Hub:
    """Everything the request handlers share."""

    def __init__(self, here, bank, players, port=PORT, pin=""):
        self.here, self.bank, self.players, self.port = Path(here), bank, players, port
        self.devices = Devices(here)
        self.access = quiz_web.Access(pin)
        self.sessions = {}                   # session token of a paired device -> device id
        self.games = {}                      # one solo game per session
        self.duel = Duel(bank, players, self.save)
        self.school = School(here, bank)
        self.target = {"ready": False, "title": "", "alias": "", "port": 0}      # set by the program window
        self.speeds = model_info.Speeds()
        self.lock = threading.Lock()
        self.results = None
        self.test_tokens = set()             # browser sessions handed out without a PIN

    # -------------------------------------------------------- test mode
    def test_without_pin(self):
        """True for one hour after the flag file was written; afterwards its sessions are closed."""
        try:
            active = 0 <= time.time() - (self.here / "app_data" / TEST_FLAG).stat().st_mtime < TEST_SECONDS
        except OSError:
            active = False
        if not active and self.test_tokens:
            with self.lock:
                self.access.tokens.difference_update(self.test_tokens)
                self.test_tokens.clear()
        return active

    def test_page(self, page):
        """The page with a session already in place, so that it does not ask for the PIN."""
        token = secrets.token_urlsafe(24)
        with self.lock:
            self.test_tokens.add(token)
            self.access.tokens.add(token)
        script = f'<head><script>try{{sessionStorage.setItem("token","{token}")}}catch(e){{}}</script>'
        return page.replace("<head>", script, 1)

    # -------------------------------------------------------- results
    def database(self):
        if self.results is None:
            from results_db import ResultsDB
            self.results = ResultsDB(self.here)
        return self.results

    def save(self, mode, area, right, total, points, player, **values):
        self.database().add("quiz", profile=player, mode=mode, area=area, correct=right, total=total,
                         points=points, **values)

    def shown_target(self):
        """The loaded model as the pages show it: name, parameter count and current token rate."""
        target = dict(self.target)
        if target.get("title"):
            target["title"] = model_info.line(target, self.speeds)
        return target

    def player_key(self, token):
        """A paired app keeps its round when it reconnects with a new session: keyed by device, not session."""
        return self.sessions.get(token, token)

    def game(self, token):
        token = self.player_key(token)
        with self.lock:
            if token not in self.games:
                def done(result):
                    self.save(result.pop("mode"), result.pop("area"), result.pop("right"), result.pop("total"),
                              result.pop("points"), **result)
                game = TabletGame(done, lambda *_: None, players=self.players)
                game.bank = self.bank
                self.games[token] = game
            game = self.games[token]
        game.target = self.shown_target()
        return game

    # -------------------------------------------------------- devices and menu
    def open_session(self, ident):
        session = secrets.token_urlsafe(24)
        with self.lock:
            self.sessions[session] = ident
            self.access.tokens.add(session)
        return session

    def remove_device(self, ident):
        self.devices.remove(ident)
        with self.lock:
            for session in [s for s, owner in self.sessions.items() if owner == ident]:
                del self.sessions[session]
                self.access.tokens.discard(session)
            self.games.pop(ident, None)

    def menu(self, host):
        """Entries of app_menu.json, read anew each time: new entries show up in the app without an update."""
        path = self.here / "app_menu.json"
        if not path.exists():
            path.write_text(json.dumps(DEFAULT_MENU, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            entries = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            entries = DEFAULT_MENU
        result = []
        for e in entries:
            if not isinstance(e, dict) or not e.get("title") or not e.get("url"):
                continue
            item = {"id": str(e.get("id") or e["title"]), "title": str(e["title"]), "icon": str(e.get("icon", "")),
                    "url": str(e["url"]).replace("{host}", host), "note": ""}
            if item["url"] == "jarvis":
                item.update(self.jarvis(host))
            result.append(item)
        return result

    def jarvis(self, host):
        """Address of the home network access that Jarvis brings itself, and its certificate authority."""
        data = self.here / "jarvis_data"
        try:
            port = int(json.loads((data / "einstellungen.json").read_text(encoding="utf-8")).get("netz_port", 5443))
        except (OSError, ValueError, TypeError):
            port = 5443
        try:
            socket.create_connection((host, port), timeout=0.6).close()
            ca = (data / "tls" / "ca.crt").read_text(encoding="ascii")
            ssl.PEM_cert_to_DER_cert(ca)
        except (OSError, ValueError):
            return {"url": "", "note": "Jarvis am PC starten und unter Einstellungen → Netz „heimnetz“ wählen."}
        return {"url": f"https://{host}:{port}/", "ca": ca}


class Handler(quiz_web.Handler):
    """The quiz server of the tablet, extended by the routes of the app."""

    def do_GET(self):
        hub = self.server.hub
        if not self.allowed() or self.send_sound():
            return
        path = self.path.split("?")[0]
        pages = {"/": PAGE, "/quiz": PAGE, "/duell": DUEL_PAGE, "/schule": SCHOOL_PAGE, "/uebersicht": STATS_PAGE,
                 **quiz_mobile.PAGES}
        if path in pages:
            page = pages[path]
            if hub.test_without_pin():
                page = hub.test_page(page)
            self.send(200, page.replace("<head>", PRELUDE, 1).encode(), "text/html; charset=utf-8")
        elif path == "/favicon.ico":
            self.send(204, b"", "image/x-icon")
        elif path == "/api/hello":
            self.send(200, {"hub": "AI Local Hub", "name": socket.gethostname()})
        elif not self.authorised():
            return
        elif path in ("/api/estimate", "/api/travel", "/api/places"):
            self.send(200, quiz_mobile.api(self.path))
        elif path == "/api/players":
            self.send(200, {"players": list(hub.players())})
        elif path == "/api/stats":
            self.send(200, dict(quiz_stats.overview(hub.database().rows("quiz")), usage=hub.bank.usage() if hub.bank else None))
        elif path == "/api/menu":
            self.send(200, {"menu": hub.menu(self.own_address())})
        elif path == "/api/state":
            game = hub.game(self.token())
            game.expire()
            self.send(200, game.view())
        elif path == "/api/duel/state":
            self.send(200, hub.duel.view(hub.player_key(self.token())))
        else:
            self.send(404, {"error": "Nicht gefunden."})

    def do_POST(self):
        hub = self.server.hub
        if not self.allowed():
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= (300_000 if self.path.startswith("/api/school/") else 32_000) or self.headers.get_content_type() != "application/json":
                raise ValueError
            request = json.loads(self.rfile.read(length))
            if not isinstance(request, dict):
                raise ValueError
        except (ValueError, RecursionError):
            self.send(400, {"error": "Ungültige Anfrage."})
            return
        path, ip = self.path, self.client_address[0]
        if path in ("/api/login", "/api/pair"):
            token, problem = hub.access.login(request.get("pin", ""))
            if not token:
                self.send(403, {"error": problem})
            elif path == "/api/login":                       # a browser: lasts until the PC program closes
                self.send(200, {"token": token})
            else:
                hub.access.tokens.discard(token)
                name = " ".join(str(request.get("name") or "Handy").split())[:40]
                ident, device = hub.devices.add(name, ip)
                self.send(200, {"id": ident, "device": device})
        elif path == "/api/prove":
            self.send(200, {"proof": hub.devices.proof(str(request.get("id")), str(request.get("nonce"))[:64])})
        elif path == "/api/session":
            ident = hub.devices.check(request.get("device", ""), ip)
            if ident:
                self.send(200, {"session": hub.open_session(ident)})
            else:
                self.send(401, {"error": "Gerät nicht gekoppelt."})
        elif not self.authorised():
            return
        elif path == "/api/result":
            result = quiz_stats.valid_result(request)
            if result:
                hub.save(result.pop("mode"), result.pop("area"), result.pop("right"), result.pop("total"),
                         result.pop("points"), result.pop("player"))
                self.send(200, {"saved": True})
            else:
                self.send(400, {"error": "Ungültiges Ergebnis."})
        elif path == "/api/voice":                           # Jarvis reads the running question or solution
            if request.get("game") == "duel":
                status, body, kind = quiz_voice.answer(request, hub.duel.view(hub.player_key(self.token())), "Deutsch", duel=True)
            else:
                game = hub.game(self.token())
                game.expire()
                view, language = game.view(), (game.game or {}).get("bank_language", "Deutsch")
                status, body, kind = quiz_voice.answer(request, view, language, hold=game.hold)
            self.send(status, body, *([kind] if kind else []))
        elif path.startswith("/api/duel/"):
            self.send(200, hub.duel.act(hub.player_key(self.token()), path.rsplit("/", 1)[1], request))
        elif path.startswith("/api/school/"):
            self.send(200, hub.school.act(hub.player_key(self.token()), path.rsplit("/", 1)[1], request, hub.shown_target()))
        else:
            game = hub.game(self.token())
            game.expire()
            actions = {"/api/start": lambda: game.start(request),
                       "/api/answer": lambda: game.answer(request.get("number"), request.get("choice"),
                                                       request.get("estimate"), request.get("bc")),
                       "/api/next": lambda: game.next(request.get("number")),
                       "/api/joker": lambda: game.joker(request.get("number"), request.get("kind")),
                       "/api/quit": game.quit}
            if path not in actions:
                self.send(404, {"error": "Nicht gefunden."})
                return
            actions[path]()
            self.send(200, game.view())

    def token(self):
        return self.headers.get("X-Token", "")

    def authorised(self):
        self.server.hub.test_without_pin()                   # closes test sessions that ran out
        if self.token() in self.server.hub.access.tokens:
            return True
        self.send(401, {"error": "Bitte PIN eingeben."})
        return False

    def own_address(self):
        """Address of this PC as the device sees it (never taken from the request headers)."""
        return self.connection.getsockname()[0]


class Server:
    """Web server and network discovery in background threads."""

    def __init__(self, hub, host="0.0.0.0", discovery=DISCOVERY_PORT):
        self.hub = hub
        self.httpd = quiz_web.ThreadingHTTPServer((host, hub.port), Handler, bind_and_activate=False)
        self.httpd.allow_reuse_address = os.name != "nt"
        try:
            self.httpd.server_bind()
            self.httpd.server_activate()
        except OSError:
            self.httpd.server_close()
            raise
        self.httpd.daemon_threads = True
        self.httpd.hub = hub
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.udp.bind((host, discovery))
            threading.Thread(target=self.discover, daemon=True).start()
        except OSError:                      # the address can still be typed into the app
            self.udp.close()

    def discover(self):
        while True:
            try:
                data, sender = self.udp.recvfrom(64)
                if data == b"AIHUB?" and quiz_web.local_client(sender[0]):
                    self.udp.sendto(json.dumps({"hub": "AI Local Hub", "port": self.port}).encode(), sender)
            except ConnectionResetError:     # Windows reports a vanished receiver this way
                continue
            except OSError:
                return

    def stop(self):
        self.udp.close()
        self.httpd.shutdown()
        self.httpd.server_close()
