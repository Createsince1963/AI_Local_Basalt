"""Small web server that lets a tablet in the home network play "Quiz Laura". No Qt imports here.

Only devices with a private network address are served, and only after entering the PIN shown on the PC.
The connection is plain HTTP, so it is meant for the home network and not for the internet.
"""
import ipaddress
import json
import os
import re
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import quiz_mobile
import quiz_sound
import quiz_voice
from quiz_page import PAGE

MAX_BODY = 4096
TRIES, LOCK_SECONDS = 5, 60


def addresses():
    """IPv4 addresses of this PC in the home network, the one used for the default route first."""
    found = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("10.255.255.255", 1))             # nothing is sent, this only picks the interface
            found.append(probe.getsockname()[0])
    except OSError:
        pass
    try:
        found += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    return [a for a in dict.fromkeys(found) if not a.startswith(("127.", "169.254."))]


SOUND_ROUTES = {f"/sounds/wwm/{name}.mp3": name for name in quiz_sound.NAMES}


class Access:
    """PIN check with a pause after repeated wrong entries."""

    def __init__(self, pin=""):
        self.pin = pin or self.new_pin()             # "pin": a fixed one chosen in the program window
        self.tokens = set()
        self.failures, self.locked_until = 0, 0.0
        self.lock = threading.Lock()

    @staticmethod
    def new_pin():
        return f"{secrets.randbelow(10**6):06d}"

    def login(self, pin):
        """A token for the right PIN, else the reason why not."""
        with self.lock:
            if time.monotonic() < self.locked_until:
                return None, "Zu viele Fehlversuche. Bitte eine Minute warten."
            if not secrets.compare_digest(str(pin).encode(), self.pin.encode()):
                self.failures += 1
                if self.failures >= TRIES:                   # counted over all devices
                    self.failures, self.locked_until = 0, time.monotonic() + LOCK_SECONDS
                return None, "Falsche PIN."
            self.failures = 0
            token = secrets.token_urlsafe(24)
            self.tokens.add(token)
            return token, ""


def browser_page(page):
    """The plain browser access has no duel and school, so their tabs are left out."""
    return re.sub(r'<a href="/(duell|schule)".*?</a>', "", page, flags=re.S).encode()


def local_client(address):
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback


class Handler(BaseHTTPRequestHandler):
    timeout = 20

    def log_message(self, *args):
        pass

    def send(self, status, body, kind="application/json; charset=utf-8"):
        payload = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(payload)

    def allowed(self):
        if local_client(self.client_address[0]):
            return True
        self.send(403, {"error": "Nur im Heimnetz."})
        return False

    def authorised(self):
        if self.headers.get("X-Token", "") in self.server.access.tokens:
            return True
        self.send(401, {"error": "Bitte PIN eingeben."})
        return False

    def send_sound(self):
        "Answer a request for a recorded sound; False if the path is something else."
        name = SOUND_ROUTES.get(self.path.split("?")[0])
        if name is None:
            return False
        file = quiz_sound.RECORDED / f"{name}.mp3"
        if file.is_file():
            self.send(200, file.read_bytes(), "audio/mpeg")
        else:
            self.send(404, {"error": "Nicht gefunden."})
        return True

    def do_GET(self):
        if not self.allowed() or self.send_sound():
            return
        if self.path == "/favicon.ico":                  # browsers ask for it on their own
            self.send(204, b"", "image/x-icon")
        elif self.path == "/":
            self.send(200, browser_page(PAGE), "text/html; charset=utf-8")
        elif self.path in quiz_mobile.PAGES:
            self.send(200, browser_page(quiz_mobile.PAGES[self.path]), "text/html; charset=utf-8")
        elif self.path.split("?")[0] in ("/api/estimate", "/api/travel", "/api/places"):
            if self.authorised():
                self.send(200, quiz_mobile.api(self.path))
        elif self.path == "/api/state":
            if self.authorised():
                self.server.game.expire()
                self.send(200, self.server.game.view())
        else:
            self.send(404, {"error": "Nicht gefunden."})

    def do_POST(self):
        if not self.allowed():
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            # other web sites cannot send this content type without permission of this server
            if not 0 < length <= MAX_BODY or self.headers.get_content_type() != "application/json":
                raise ValueError
            request = json.loads(self.rfile.read(length))
            if not isinstance(request, dict):
                raise ValueError
        except (ValueError, RecursionError):
            self.send(400, {"error": "Ungültige Anfrage."})
            return
        if self.path == "/api/login":
            token, problem = self.server.access.login(request.get("pin", ""))
            self.send(200 if token else 403, {"token": token} if token else {"error": problem})
            return
        if not self.authorised():
            return
        game = self.server.game
        game.expire()
        if self.path == "/api/voice":
            language = (game.game or {}).get("bank_language", "Deutsch")
            status, body, kind = quiz_voice.answer(request, game.view(), language, hold=game.hold)
            self.send(status, body, *([kind] if kind else []))
            return
        actions = {"/api/start": lambda: game.start(request),
                   "/api/answer": lambda: game.answer(request.get("number"), request.get("choice"),
                                                       request.get("estimate"), request.get("bc")),
                   "/api/next": lambda: game.next(request.get("number")),
                   "/api/joker": lambda: game.joker(request.get("number"), request.get("kind")),
                   "/api/quit": game.quit}
        if self.path not in actions:
            self.send(404, {"error": "Nicht gefunden."})
            return
        actions[self.path]()
        self.send(200, game.view())


class Server:
    """Start and stop the web server in a background thread."""

    def __init__(self, game, port, host="0.0.0.0"):
        self.httpd = ThreadingHTTPServer((host, port), Handler, bind_and_activate=False)
        # On Windows "reuse" would let two programs share the port; elsewhere it only skips the wait after a stop.
        self.httpd.allow_reuse_address = os.name != "nt"
        try:
            self.httpd.server_bind()
            self.httpd.server_activate()
        except OSError:
            self.httpd.server_close()
            raise
        self.httpd.daemon_threads = True
        self.httpd.game, self.httpd.access = game, Access()
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    @property
    def pin(self):
        return self.httpd.access.pin

    @property
    def port(self):
        return self.httpd.server_address[1]

    def stop(self):
        self.httpd.game.reset()
        self.httpd.shutdown()
        self.httpd.server_close()
