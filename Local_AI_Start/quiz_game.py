"""One knowledge-quiz round played through the tablet page. No Qt imports here.

The correct answer stays on the PC until the player has answered. All methods are thread safe; the
model is asked outside the lock so that the page keeps responding.
"""
import random
import threading
import time

import quiz_ai as quiz
import quiz_countries
import quiz_data as data
import quiz_extra

MODES = ("Punkte-Quiz", "Quiz auf Zeit", "Millionenleiter")
JOKERS = ("half", "ai", "audience")


def number(value, low, high, default):
    """A number from the page, forced into its range."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return default
    return min(high, max(low, value)) if value == value else default


class TabletGame:
    def __init__(self, on_result, on_missed, own_areas=lambda: [], own_languages=lambda: [],
                 players=lambda: list(data.PLAYERS)):
        self.players = players
        self.on_result, self.on_missed = on_result, on_missed
        self.own_areas, self.own_languages = own_areas, own_languages
        self.target = {"ready": False, "title": "", "alias": "", "port": 0}      # set by the program window
        self.lock = threading.RLock()
        self.checked = {}
        self.ticket = 0                      # changes when a round is replaced, so that old threads stop
        self.bank = None                     # stored questions, set by the program window
        self.reset()

    def reset(self, notice=""):
        with self.lock:
            self.ticket += 1
            self.game, self.phase, self.notice = None, "setup", notice

    # ------------------------------------------------------------ start
    def start(self, request):
        with self.lock:
            if self.phase in ("preparing", "question", "answered"):
                return
            if not self.target.get("ready"):
                self.notice = "Am PC zuerst den Server starten und warten, bis das Modell bereit ist."
                return
            mode = request.get("mode") if request.get("mode") in MODES else MODES[0]
            level = request.get("level") if request.get("level") in data.LEVELS else data.LEVELS[1]
            name = str(request.get("language") or "").strip()[:80] or "Deutsch"
            area = data.MIXED if mode == "Millionenleiter" else str(request.get("area") or "").strip()[:80]
            if not area:
                self.notice = "Bitte einen Bereich wählen oder eingeben."
                return
            count = len(data.LADDER) if mode == "Millionenleiter" else int(number(request.get("count"), 3, 30, 10))
            levels = [level] * count
            player = " ".join(str(request.get("player") or "").split())[:40] or data.PLAYERS[0]
            options = {"player": player, "level": level, "mode": mode, "area": area, "name": name, "levels": levels, "target": dict(self.target),
                       "limit": round(number(request.get("limit"), 0, 60, 0) * 60)}
            if mode == "Quiz auf Zeit" and not options["limit"]:
                options["limit"] = 30               # the total time is worked out from the time per answer
            options["seconds"] = data.quiz_seconds(count, options["limit"])
            self.ticket += 1
            self.phase, self.notice = "preparing", "Die KI bereitet dein Quiz vor …"
            threading.Thread(target=self.prepare, args=(self.ticket, options), daemon=True).start()

    def prepare(self, ticket, options):
        target, name = options["target"], options["name"]

        def stopped():
            return ticket != self.ticket

        def tell(text):
            with self.lock:
                if not stopped():
                    self.notice = text

        try:
            language = self.language_name(target, name, stopped, tell)
            levels, bank = options["levels"], self.bank
            stored = bank.draw(name, options["area"], levels[0], len(levels), options["player"], options["mode"] == "Millionenleiter") if bank else []
            questions = stored
            if len(stored) < len(levels):
                four = options["mode"] == "Millionenleiter"
                questions = (quiz_extra.fill(bank, target["port"], target["alias"], name, language, options["area"],
                                             levels, options["player"], four, stored, stopped, tell) if bank else
                             quiz.make_questions(target["port"], target["alias"], options["area"], language, levels,
                                                 stopped, tell))
        except Exception as err:          # shown on the tablet; the server must keep running
            with self.lock:
                if not stopped():
                    self.phase, self.notice = "setup", str(err)
            return
        with self.lock:
            if not stopped():
                self.begin(questions, options, language)

    def language_name(self, target, name, stopped, tell):
        """Name of the language for the prompt; unknown languages are refused after a check."""
        if name in data.TRUSTED:
            return data.LANGUAGES[name][0]
        key = (target["alias"], name.casefold())
        if key not in self.checked:
            tell(f"Prüfe, ob die KI {name} kann …")
            found = quiz.check_language(target["port"], target["alias"], name, stopped)
            known = data.LANGUAGES.get(name)
            self.checked[key] = found and (known[0] if known else found["name"])
        if not self.checked[key]:
            raise RuntimeError(f"„{name}“ wird abgelehnt: Das Modell beherrscht diese Sprache nicht sicher genug.")
        return self.checked[key]

    def begin(self, questions, options, language):
        self.game = {"bank_language": options.get("name", "Deutsch"), "player": options["player"], "chosen_level": options["level"], "questions": questions, "mode": options["mode"], "area": options["area"], "language": language,
                     "target": options["target"], "limit": options["limit"], "seconds": options["seconds"],
                     "index": 0, "right": 0, "points": 0, "streak": 0, "marks": [None] * len(questions),
                     "used": set(), "thinking": False, "started": time.monotonic(),
                     "end": time.monotonic() + options["seconds"]}
        self.notice = ""
        self.show_question()

    def show_question(self):
        g = self.game
        if self.bank:
            question = g["questions"][g["index"]]["question"]
            g["history"] = data.history_text(*self.bank.history(g["player"], g["bank_language"], question))
            self.bank.seen(g["player"], g["bank_language"], question)
        g.update(shown=time.monotonic(), removed=set(), hint="", poll=None, chosen=None, verdict="", over=False)
        self.phase = "question"

    # ------------------------------------------------------------ play
    def expire(self):
        """Apply time limits; called before every request."""
        with self.lock:
            g = self.game
            if self.phase != "question" or g["thinking"]:
                return
            if g["mode"] == "Quiz auf Zeit" and time.monotonic() >= g["end"]:
                self.finish()
            elif g["limit"] and time.monotonic() >= g["shown"] + g["limit"]:
                self.solve(-1)

    def current(self, question_number):
        """True when an action of the page belongs to the question that is shown now."""
        return (self.phase == "question" and not self.game["thinking"]
                and question_number == self.game["index"] + 1)

    def answer(self, question_number, choice):
        with self.lock:
            if self.current(question_number) and choice in (0, 1, 2, 3) and choice not in self.game["removed"]:
                self.solve(choice)

    def solve(self, choice):
        g = self.game
        q = g["questions"][g["index"]]
        right, ladder = choice == q["correct"], g["mode"] == "Millionenleiter"
        g["chosen"] = choice
        g["marks"][g["index"]] = right
        self.on_missed({**q, "player": g["player"]}, not right)
        if self.bank:
            self.bank.answered(g["player"], g["bank_language"], q["question"], right)
        if right:
            g["right"] += 1
            g["points"] = (data.LADDER[g["index"]] if ladder
                           else g["points"] + data.streak_points(time.monotonic() - g["shown"], g["streak"]))
            g["streak"] += 1
        else:
            g["streak"] = 0
            if ladder:
                g["points"] = data.safe_points(g["right"])
        g["verdict"] = "✔ Richtig!" if right else "⏰ Zeit abgelaufen!" if choice < 0 else "✘ Leider nein."
        g["over"] = g["index"] + 1 >= len(g["questions"]) or (ladder and not right)
        g["paused"] = time.monotonic()
        self.phase = "answered"

    def next(self, question_number):
        with self.lock:
            g = self.game
            if self.phase != "answered" or question_number != g["index"] + 1:
                return
            if g["over"]:
                self.finish()
                return
            g["end"] += time.monotonic() - g["paused"]          # reading the explanation costs no time
            g["index"] += 1
            self.show_question()

    def joker(self, question_number, kind):
        with self.lock:
            if not self.current(question_number) or kind not in JOKERS:
                return
            g = self.game
            if g["mode"] != "Millionenleiter" or kind in g["used"]:
                return
            q, step = g["questions"][g["index"]], g["index"]
            if kind == "half":
                g["removed"] = set(random.sample([i for i in range(4) if i != q["correct"]], 2))
                g["used"].add(kind)
                return
            options = [i for i in range(4) if i not in g["removed"]]
            g["thinking"], ticket, began = True, self.ticket, time.monotonic()
        ask = quiz.joker if kind == "ai" else quiz.audience
        result, problem = None, ""
        try:
            result = ask(g["target"]["port"], g["target"]["alias"], q, options, step, g["language"],
                         lambda: ticket != self.ticket)
        except Exception as err:          # the joker stays available
            problem = f"Joker nicht möglich: {err}"
        with self.lock:
            if ticket != self.ticket:
                return
            waited = time.monotonic() - began                    # thinking time is not the player's time
            g["thinking"] = False
            g["shown"] += waited
            g["end"] += waited
            self.notice = problem
            if result is not None:
                g["used"].add(kind)
                g["hint" if kind == "ai" else "poll"] = result

    def quit(self):
        """Stop the round: keep the points, or cancel the preparation."""
        with self.lock:
            if self.phase == "preparing":
                self.reset("Abgebrochen.")
            elif self.phase in ("question", "answered"):
                if not self.game["thinking"]:
                    self.finish()
            elif self.phase == "done":
                self.reset()

    def finish(self):
        g = self.game
        asked = g["index"] + (1 if self.phase == "answered" else 0)
        if not asked:
            self.reset("Keine Frage beantwortet, nichts gespeichert.")
            return
        self.on_result({"mode": g["mode"], "area": g["area"], "right": g["right"], "total": asked,
                        "points": g["points"], "seconds": round(time.monotonic() - g["started"]),
                        "model": g["target"].get("alias", ""),
                        "player": g["player"], "level": g["chosen_level"]})
        self.phase = "done"
        points = f"{g['points']:,}".replace(",", ".")
        unit = "€" if g["mode"] == "Millionenleiter" else "Punkte"
        self.notice = f"🏁 Endstand {g['player']}: {g['right']} von {asked} richtig  ·  {points} {unit}"

    # ------------------------------------------------------------ what the page may see
    def view(self):
        with self.lock:
            state = {"phase": self.phase, "notice": self.notice, "model": self.target.get("title", ""),
                     "ready": bool(self.target.get("ready"))}
            if self.phase == "setup":
                state["setup"] = {
                    "modes": MODES, "levels": data.LEVELS, "players": self.players(),
                    "areas": data.AREAS + quiz_countries.areas() + [a for a in self.own_areas() if a not in data.AREAS],
                    "languages": list(data.LANGUAGES) + [n for n in self.own_languages() if n not in data.LANGUAGES]}
            g = self.game
            if not g:
                return state
            q = g["questions"][g["index"]]
            now = time.monotonic() if self.phase == "question" else g.get("paused", time.monotonic())
            state.update(
                player=g["player"], history=g.get("history", ""), mode=g["mode"], number=g["index"] + 1, total=len(g["questions"]), level=q.get("level", ""),
                question=q["question"], options=[None if i in g["removed"] else o for i, o in enumerate(q["options"])],
                right=g["right"], points=g["points"], streak=g["streak"], marks=g["marks"], limit=g["limit"],
                remaining=max(0, g["shown"] + g["limit"] - now) if g["limit"] else 0,
                clock=max(0, g["end"] - now) if g["mode"] == "Quiz auf Zeit" else 0,
                used=sorted(g["used"]), thinking=g["thinking"], hint=g["hint"], poll=g["poll"],
                ladder=data.LADDER, safe=list(data.SAFE_STEPS))
            if self.phase != "question":
                state.update(chosen=g["chosen"], correct=q["correct"], verdict=g["verdict"],
                             explanation=q["explanation"], over=g["over"])
            return state
