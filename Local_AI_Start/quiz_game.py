"""One knowledge-quiz round played through the tablet page. No Qt imports here.

The correct answer stays on the PC until the player has answered. All methods are thread safe; the
model is asked outside the lock so that the page keeps responding.
"""
import random
import threading
import time

import quiz_ai as quiz
import quiz_catalog
import quiz_content
import quiz_jokers
import quiz_countries
import quiz_data as data
import quiz_extra
import quiz_sayings_original as sayings

MODES = ("Punkte-Quiz", "Quiz auf Zeit", "Wer wird Millionär")
JOKERS = (*quiz_jokers.KINDS, "original")
ORIGINAL_JOKERS = (3, 1)                # per round: points and time quiz, ladder
MAX_HOLD = 60                           # seconds: longest announcement that can stop the clock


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
        self.topic_cache = None
        self.reset()

    def reset(self, notice=""):
        with self.lock:
            self.ticket += 1
            self.game, self.phase, self.notice = None, "setup", notice

    def topics(self):
        """The button tiles of the topic tabs; counted at most once a minute, the page asks every second."""
        if not self.bank:
            return []
        if self.topic_cache is None or time.monotonic() - self.topic_cache[0] > 60:
            tabs = (("riddles", "Scherzfragen", quiz_catalog.RIDDLES, data.LEVELS[:4]),
                    ("world", "Sprachen der Welt", quiz_catalog.LANGUAGES, data.LEVELS))
            found = quiz_catalog.stock(self.bank, [a for *_, s, _ in tabs for _, e in s for a, _, _ in e])
            built = []
            for key, title, sections, levels in tabs:
                shown = [{"heading": heading, "entries": [{"area": a, "icon": i, "text": x, "count": found[a]}
                                                          for a, i, x in entries if found.get(a)]}
                         for heading, entries in sections]
                built.append({"key": key, "title": title, "levels": levels,
                              "sections": [s for s in shown if s["entries"]]})
            self.topic_cache = (time.monotonic(), built)
        return self.topic_cache[1]

    # ------------------------------------------------------------ start
    def start(self, request):
        with self.lock:
            if self.phase in ("preparing", "question", "answered"):
                return
            # pictures and the topic tabs are stored, they need no model
            fixed = ((request.get("area") in quiz_content.AREAS or quiz_catalog.own(request.get("area")))
                     and request.get("mode") != "Wer wird Millionär")
            if not fixed and not self.target.get("ready"):
                self.notice = "Am PC zuerst den Server starten und warten, bis das Modell bereit ist."
                return
            mode = request.get("mode") if request.get("mode") in MODES else MODES[0]
            duel = False                                   # the AI opponent was removed
            if duel and not self.target.get("ready"):
                self.notice = "Duell gegen KI braucht den Server am PC."
                return
            level = request.get("level") if request.get("level") in data.LEVELS else data.LEVELS[1]
            name = str(request.get("language") or "").strip()[:80] or "Deutsch"
            area = data.MIXED if mode == "Wer wird Millionär" else str(request.get("area") or "").strip()
            if not quiz_catalog.own(area):                 # a mix of tab areas is longer than a typed topic
                area = area[:80]
            if not area:
                self.notice = "Bitte einen Bereich wählen oder eingeben."
                return
            if fixed:
                name = "Deutsch"                              # they exist in German only
            special = mode == "Wer wird Millionär" and request.get("special") is True
            amounts = data.SPECIAL_LADDER if special else data.LADDER
            count = len(amounts) if mode == "Wer wird Millionär" else int(number(request.get("count"), 3, 30, 10))
            levels = [level] * count
            player = " ".join(str(request.get("player") or "").split())[:40] or data.PLAYERS[0]
            options = {"player": player, "level": level, "mode": mode, "area": area, "name": name, "levels": levels, "jokers": quiz_jokers.valid(request.get("jokers"), special),
                       "ladder": amounts, "safe": data.safe_steps(request.get("safe"), amounts), "special": special,
                       "target": dict(self.target), "duel": duel,
                       "typed": request.get("typed") is True and mode != "Wer wird Millionär",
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
            stored = bank.draw(name, options["area"], levels[0], len(levels), options["player"], options["mode"] == "Wer wird Millionär") if bank else []
            questions = stored
            if options["area"] in quiz_content.AREAS:       # never written by the AI
                if not stored:
                    raise RuntimeError("Keine Fragen vorhanden: die Datei quiz_inhalte.json.gz fehlt.")
            elif quiz_catalog.own(options["area"]) and len(stored) < len(levels):     # no invented riddles
                raise RuntimeError(f"Nur {len(stored)} von {len(levels)} noch nicht gestellten Fragen im Vorrat. "
                                   "Andere Stufe, Anzahl oder Bereich wählen.")
            elif len(stored) < len(levels):
                four = options["mode"] == "Wer wird Millionär"
                questions = (quiz_extra.fill(bank, target["port"], target["alias"], name, language, options["area"],
                                             levels, options["player"], four, stored, stopped, tell) if bank else
                             quiz.make_questions(target["port"], target["alias"], options["area"], language, levels,
                                                 stopped, tell))
        except Exception as err:          # shown on the tablet; the server must keep running
            with self.lock:
                if not stopped():
                    self.phase, self.notice = "setup", str(err)
            return
        problem = ""
        if options["duel"] and quiz.picture_only(questions):
            options["duel"] = False
            problem = "Kein Duell bei Bilderfragen: die KI kann das Bild nicht sehen."
        if options["duel"]:
            tell("Die KI spielt gegen dich …")
            try:
                options["ai_answers"] = quiz.duel_answers(target["port"], target["alias"], questions, stopped)
            except Exception:
                options["duel"] = False          # a failed duel must not sink the whole round
                problem = "Duell gegen KI ging nicht: die KI hat nicht geantwortet. Das Quiz läuft normal weiter."
        with self.lock:
            if not stopped():
                self.begin(questions, options, language)
                self.notice = problem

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
                     "ladder": options.get("ladder", data.LADDER), "safe": options.get("safe", data.SAFE_STEPS),
                     "special": options.get("special", False),
                     "index": 0, "right": 0, "points": 0, "streak": 0, "marks": [None] * len(questions),
                     "used": set(), "jokers": options.get("jokers") or list(quiz_jokers.DEFAULT), "originals": 0, "thinking": False, "started": time.monotonic(), "typed": options.get("typed", False),
                     "duel": options["duel"], "ai_answers": options.get("ai_answers", []), "ai": [None] * len(questions),
                     "ai_right": 0, "end": time.monotonic() + options["seconds"]}
        self.notice = ""
        self.show_question()

    def show_question(self):
        g = self.game
        if self.bank:
            question = g["questions"][g["index"]]["question"]
            g["history"] = data.history_text(*self.bank.history(g["player"], g["bank_language"], question))
            self.bank.seen(g["player"], g["bank_language"], question)
            g["usage"] = self.bank.usage_of(g["player"])
        g.update(shown=time.monotonic(), removed=set(), hint="", poll=None, chosen=None, verdict="", over=False, original=False,
                 read=False)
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

    def hold(self, question_number, seconds):
        """Give back the time the question is read aloud. Once per question, so replays add nothing."""
        with self.lock:
            if not self.current(question_number) or self.game["read"]:
                return
            seconds = number(seconds, 0, MAX_HOLD, 0)
            self.game["read"] = True
            self.game["shown"] += seconds
            self.game["end"] += seconds

    def current(self, question_number):
        """True when an action of the page belongs to the question that is shown now."""
        return (self.phase == "question" and not self.game["thinking"]
                and question_number == self.game["index"] + 1)

    def answer(self, question_number, choice, estimate=None, before_christ=False):
        with self.lock:
            if not self.current(question_number):
                return
            q = self.game["questions"][self.game["index"]]
            if self.typed(q):                                    # a number instead of one of the answers
                if estimate is not None and quiz_content.parse_number(str(estimate)[:30]) is not None:
                    right = quiz_content.hit(q["extra"], str(estimate)[:30], before_christ is True)
                    self.solve(q["correct"] if right else -2)
            elif choice in (0, 1, 2, 3) and choice not in self.game["removed"]:
                self.solve(choice)

    def typed(self, q):
        return bool(self.game["typed"] or q.get("estimate")) and "number" in q.get("extra", {})

    def solve(self, choice):
        g = self.game
        q = g["questions"][g["index"]]
        right, ladder = choice == q["correct"], g["mode"] == "Wer wird Millionär"
        now = time.monotonic()
        g["end"] -= max(0, g["shown"] - now)        # answered while Jarvis was still reading: no bonus time
        g["chosen"] = choice
        g["marks"][g["index"]] = right
        if g["duel"]:
            g["ai"][g["index"]] = g["ai_answers"][g["index"]]
            g["ai_right"] = quiz.duel_score(g["questions"][:g["index"] + 1], g["ai_answers"], ladder)[0]
        self.on_missed({**q, "player": g["player"]}, not right)
        if self.bank:
            self.bank.answered(g["player"], g["bank_language"], q["question"], right)
        if right:
            g["right"] += 1
            g["points"] = (g["ladder"][g["index"]] if ladder
                           else g["points"] + data.streak_points(max(0, now - g["shown"]), g["streak"]))
            g["streak"] += 1
        else:
            g["streak"] = 0
            if ladder:
                g["points"] = data.safe_points(g["right"], g["ladder"], g["safe"])
        g["verdict"] = "✔ Richtig!" if right else "⏰ Zeit abgelaufen!" if choice == -1 else "✘ Leider nein."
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
            if kind == "original":
                self.original_joker()
                return
            if g["mode"] != "Wer wird Millionär" or kind in g["used"] or kind not in g["jokers"] or g["thinking"]:
                return
            q, step = g["questions"][g["index"]], g["index"]
            if q.get("estimate"):
                self.notice = "Bei der Schätzfrage helfen keine weiteren Joker."
                return
            if kind == "half":
                g["removed"] = set(random.sample([i for i in range(4) if i != q["correct"]], 2))
                g["used"].add(kind)
                return
            options = [i for i in range(4) if i not in g["removed"]]
            if kind == "audience":
                g["poll"] = quiz_jokers.audience(q, options, step)
                g["used"].add(kind)
                return
            if kind in ("swap", "estimate"):
                new = None
                if self.bank and kind == "swap":
                    new = quiz_jokers.swap(self.bank, g["bank_language"], g["player"], g["questions"], step)
                elif self.bank:
                    new = quiz_jokers.estimate(self.bank, g["bank_language"], g["player"], g["questions"], step,
                                               g["ladder"][step])
                if not new:
                    self.notice = ("Schätzfragen gibt es nur auf Deutsch."
                                   if kind == "estimate" and g["bank_language"] != "Deutsch"
                                   else "Keine Ersatzfrage vorhanden.")
                    return
                g["questions"][step] = new
                g["used"].add(kind)
                self.show_question()
                return
            g["thinking"], ticket, began = True, self.ticket, time.monotonic()
        port = g["target"].get("port") if g["target"].get("ready") else None
        result, problem = None, ""
        try:
            result = quiz_jokers.hint(port, g["target"].get("alias"), q, options, g["language"],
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
                g["hint"] = result

    def originals_left(self):
        g = self.game
        return max(0, ORIGINAL_JOKERS[g["mode"] == "Wer wird Millionär"] - g["originals"])

    def original_joker(self):
        """Show the saying in its original language and script; only for sayings questions."""
        g = self.game
        entry = sayings.lookup(g["questions"][g["index"]]["question"])
        if not entry or g["original"] or not self.originals_left():
            return
        if not entry["text"]:               # the joker stays available
            self.notice = "Für diese Redensart ist kein gesichertes Original hinterlegt."
            return
        g["original"] = True
        g["originals"] += 1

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
        if g["duel"]:
            g["ai_result"] = quiz.duel_score(g["questions"][:asked], g["ai_answers"], g["mode"] == "Wer wird Millionär")
        self.on_result({"mode": g["mode"], "area": "Spezialedition 1,5 Mio" if g["special"] else quiz_catalog.title(g["area"]), "right": g["right"], "total": asked,
                        "points": g["points"], "seconds": round(time.monotonic() - g["started"]),
                        "model": g["target"].get("alias", ""),
                        "player": g["player"], "level": g["chosen_level"],
                        "duel": g["duel"], "ai_right": g.get("ai_result", (0, 0))[0],
                        "ai_points": g.get("ai_result", (0, 0))[1]})
        self.phase = "done"
        points = f"{g['points']:,}".replace(",", ".")
        unit = "€" if g["mode"] == "Wer wird Millionär" else "Punkte"
        self.notice = f"🏁 Endstand {g['player']}: {g['right']} von {asked} richtig  ·  {points} {unit}"
        if g["duel"]:
            ai_right, ai_points = g["ai_result"]
            mine, theirs = (g["points"], ai_points) if g["mode"] == "Wer wird Millionär" else (g["right"], ai_right)
            verdict = "du liegst vorn 🎉" if mine > theirs else "die KI liegt vorn 🤖" if mine < theirs else "unentschieden 🤝"
            self.notice += f"  ·  Duell gegen KI: {mine} : {theirs} — {verdict}"

    # ------------------------------------------------------------ what the page may see
    def view(self):
        with self.lock:
            state = {"phase": self.phase, "notice": self.notice, "model": self.target.get("title", ""),
                     "ready": bool(self.target.get("ready"))}
            if self.phase == "setup":
                state["setup"] = {
                    "usage": self.bank.usage() if self.bank else None, "topics": self.topics(),
                    "modes": MODES, "levels": data.LEVELS, "players": self.players(), "offline": quiz_content.AREAS,
                    "unleveled": [a for a in quiz_content.AREAS if a != "Flaggen"],
                    "areas": list(dict.fromkeys(data.AREAS + quiz_countries.areas()
                                                + (self.bank.areas() if self.bank else []) + self.own_areas())),
                    "languages": list(data.LANGUAGES) + [n for n in self.own_languages() if n not in data.LANGUAGES]}
            g = self.game
            if not g:
                return state
            q = g["questions"][g["index"]]
            now = time.monotonic() if self.phase == "question" else g.get("paused", time.monotonic())
            state.update(
                player=g["player"], usage=g.get("usage"), history=g.get("history", ""), mode=g["mode"], number=g["index"] + 1, total=len(g["questions"]), level=q.get("level", ""),
                question=q["question"], options=[None if i in g["removed"] else o for i, o in enumerate(q["options"])],
                right=g["right"], points=g["points"], streak=g["streak"], marks=g["marks"], limit=g["limit"],
                held=self.phase == "question" and g["shown"] > now,       # the clock stands while Jarvis reads
                remaining=max(0, g["shown"] + g["limit"] - max(now, g["shown"])) if g["limit"] else 0,
                clock=max(0, g["end"] - max(now, g["shown"])) if g["mode"] == "Quiz auf Zeit" else 0,
                used=sorted(g["used"]), jokers=g["jokers"], thinking=g["thinking"], hint=g["hint"], poll=g["poll"],
                ladder=g["ladder"], safe=list(g["safe"]), locked=bool(q.get("estimate")), image=q.get("image", ""),
                stages=data.stage_rows(self.bank.stage_stats(g["player"]))
                if self.phase == "done" and self.bank else None,
                estimate={"unit": q["extra"].get("unit", ""), "year": bool(q["extra"].get("year"))}
                if self.typed(q) else None)
            entry = sayings.lookup(q["question"])
            if entry:
                if self.phase == "question":
                    state.update(saying=True, original_left=self.originals_left(),
                                 original={"text": entry["text"], "code": entry["code"]} if g["original"] else None)
                else:                       # the solution: original wording and flag of the country
                    state.update(saying=True, original=dict(entry))
            if self.phase != "question":
                state.update(chosen=g["chosen"], correct=q["correct"], verdict=g["verdict"],
                             explanation=q["explanation"], over=g["over"])
            if g["duel"]:
                state["duel"] = True
                state["ai_right"] = g["ai_right"]
                if self.phase != "question":
                    state["ai_choice"] = g["ai"][g["index"]]
                if self.phase == "done":
                    state["ai_result"] = g.get("ai_result")
            return state
