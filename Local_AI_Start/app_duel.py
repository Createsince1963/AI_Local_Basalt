"""Quiz duel for 2 to 8 players on their own devices. No Qt imports here.

Answers stay secret until everyone has locked one in; then all answers and the right one are shown.
Questions come from the stored question bank, so no model is needed.
"""
import threading
import time

import quiz_data as data

MAX_PLAYERS = 8
GONE = 120                  # seconds without contact until a player is dropped


def number(value, low, high, default):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError, OverflowError):
        return default


class Duel:
    def __init__(self, bank, players, save, clock=time.monotonic):
        self.bank, self.names, self.save, self.clock = bank, players, save, clock
        self.lock = threading.RLock()
        self.reset()

    def reset(self, notice=""):
        self.players, self.phase, self.notice = {}, "lobby", notice      # players in the order they joined
        self.questions, self.index, self.options = [], 0, {}

    def _drop_gone(self):
        for key in [k for k, p in self.players.items() if self.clock() - p["seen"] > GONE]:
            self._leave(key)

    def _leave(self, key):
        if not self.players.pop(key, None):
            return
        if not self.players:
            self.reset()
        elif self.phase == "question":
            self._reveal_if_complete()

    def act(self, key, action, request):
        with self.lock:
            self._drop_gone()
            me = self.players.get(key)
            if me:
                me["seen"] = self.clock()
            if action == "join":
                self._join(key, request)
            elif not me:
                pass
            elif action == "leave":
                self._leave(key)
            elif action == "start" and self.phase in ("lobby", "done") and key == self._host():
                self._start(request)
            elif request.get("number") != self.index + 1:
                pass                                         # a tap on an outdated screen
            elif action == "answer" and self.phase == "question" and me["choice"] is None:
                choice = request.get("choice")
                if type(choice) is int and 0 <= choice < len(self.questions[self.index]["options"]):
                    me["choice"] = choice
                    self._reveal_if_complete()
            elif action == "reveal" and self.phase == "question" and key == self._host():
                self._reveal()
            elif action == "next" and self.phase == "reveal" and key == self._host():
                self._next()
            return self.view(key)

    def _join(self, key, request):
        name = " ".join(str(request.get("name") or "").split())[:40]
        if not name or key in self.players:
            return
        if len(self.players) >= MAX_PLAYERS:
            self.notice = f"Es sind schon {MAX_PLAYERS} Spieler dabei."
        elif self.phase not in ("lobby", "done"):
            self.notice = "Es läuft gerade eine Runde."
        elif name.casefold() in (p["name"].casefold() for p in self.players.values()):
            self.notice = f"„{name}“ ist schon dabei."
        else:
            self.notice = ""
            self.players[key] = {"name": name, "score": 0, "choice": None, "seen": self.clock()}

    def _host(self):
        return next(iter(self.players), None)

    def _start(self, request):
        if len(self.players) < 2:
            self.notice = "Es fehlt noch ein zweiter Spieler."
            return
        level = request.get("level") if request.get("level") in data.LEVELS else data.LEVELS[1]
        area = request.get("area") if request.get("area") in [*data.AREAS, *self.bank.areas()] else data.MIXED
        count = number(request.get("count"), 3, 30, 10)
        names = [p["name"] for p in self.players.values()]
        questions = self.bank.draw("Deutsch", area, level, count, names[0])
        if not questions:
            self.notice = "Für diese Auswahl gibt es keine gespeicherten Fragen mehr."
            return
        self.options = {"area": area, "level": level}
        self.questions, self.index, self.notice = questions, 0, ""
        for p in self.players.values():
            p.update(score=0, choice=None)
        self.phase = "question"
        self._mark_seen()

    def _mark_seen(self):
        for p in self.players.values():
            self.bank.seen(p["name"], "Deutsch", self.questions[self.index]["question"])

    def _reveal_if_complete(self):
        if len(self.players) and all(p["choice"] is not None for p in self.players.values()):
            self._reveal()

    def _reveal(self):
        q = self.questions[self.index]
        for p in self.players.values():
            right = p["choice"] == q["correct"]
            p["score"] += right
            if p["choice"] is not None:
                self.bank.answered(p["name"], "Deutsch", q["question"], right)
        self.phase = "reveal"

    def _next(self):
        if self.index + 1 < len(self.questions):
            self.index += 1
            for p in self.players.values():
                p["choice"] = None
            self.phase = "question"
            self._mark_seen()
            return
        self.phase = "done"
        for p in self.players.values():
            self.save("Duell", self.options["area"], p["score"], len(self.questions), p["score"], p["name"],
                      level=self.options["level"])

    def view(self, key):
        with self.lock:
            self._drop_gone()
            if key in self.players:
                self.players[key]["seen"] = self.clock()
            shown = self.phase in ("reveal", "done")
            state = {"phase": self.phase, "notice": self.notice, "joined": key in self.players,
                     "host": key == self._host(), "names": self.names(), "areas": [data.MIXED, *data.AREAS, *self.bank.areas()],
                     "levels": data.LEVELS,
                     "players": [{"name": p["name"], "me": k == key, "score": p["score"],
                                  "locked": p["choice"] is not None,
                                  "choice": p["choice"] if shown or k == key else None}
                                 for k, p in self.players.items()]}
            if self.phase != "lobby" and self.questions:
                q = self.questions[self.index]
                state.update(number=self.index + 1, total=len(self.questions), question=q["question"],
                             options=q["options"], image=q.get("image", ""))
                if shown:
                    state.update(correct=q["correct"], explanation=q["explanation"])
            return state
