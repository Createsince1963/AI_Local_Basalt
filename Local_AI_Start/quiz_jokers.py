"""Jokers of the million quiz: three of five before the game, four in the special edition. No Qt imports here."""
import random

import quiz_ai
import quiz_data as data

KINDS = {"half": "50:50", "audience": "Publikum", "swap": "Frage tauschen", "hint": "Hinweis",
         "estimate": "Schätzfrage"}
PICK, PICK_SPECIAL = 3, 4
DEFAULT = ("half", "audience", "swap")
DEFAULT_SPECIAL = (*DEFAULT, "estimate")
ESTIMATE_AREA = "Schätzen mit Zahl"
# tier of the estimate question: preferred levels, tolerance as a share of the number, tolerance in years
TIERS = {"leicht": (data.LEVELS[:2], 0.20, 50), "schwer": (data.LEVELS[2:4], 0.10, 15),
         "unmöglich": (data.LEVELS[4:], 0.03, 3)}
RIGHT_SHARE = (0.97, 0.92, 0.82, 0.70, 0.58)         # chance that the audience is right, per stage
LETTERS = "ABCD"


def pick_count(special=False):
    return PICK_SPECIAL if special else PICK


def valid(picked, special=False):
    """The picked kinds in display order; the default set for anything else."""
    found = [k for k in KINDS if isinstance(picked, (list, tuple)) and k in picked]
    return found if len(found) == pick_count(special) else list(DEFAULT_SPECIAL if special else DEFAULT)


def tier(amount):
    """Difficulty of the estimate question for the amount that is being played."""
    return "leicht" if amount <= 4000 else "schwer" if amount <= 125000 else "unmöglich"


def estimate(bank, language, player, questions, index, amount):
    """An estimate question (typed number) that replaces the current one, or None. German only.

    The tolerance gets smaller with the amount: this is what makes the question easy or nearly impossible.
    """
    if language != "Deutsch":
        return None
    name = tier(amount)
    levels, share, years = TIERS[name]
    used = {data.text_key(q["question"]) for q in questions}
    with bank.connect() as db:
        rows = db.execute("SELECT q.*, COALESCE(s.times, 0) AS times FROM questions q "
                          "LEFT JOIN seen_uid s ON s.uid = q.uid AND s.player = ? "
                          "WHERE q.language = ? AND q.area = ? ORDER BY times, RANDOM()",
                          (player, language, ESTIMATE_AREA)).fetchall()
    rows = [r for r in rows if data.text_key(r["question"]) not in used and '"number"' in (r["extra"] or "")]
    if not rows:
        return None
    rows = [r for r in rows if r["times"] == rows[0]["times"]]       # unseen first
    row = next((r for r in rows if r["level"] in levels), rows[0])
    found = bank.shape(row)
    extra = dict(found["extra"])
    number = extra["number"]
    if extra.get("year"):
        extra["tolerance"], shown = years, f"{years} Jahre"
    else:
        tolerance = abs(number) * share
        if float(number).is_integer():
            tolerance = int(tolerance)
        else:
            tolerance = round(tolerance, 2)
        extra["tolerance"], shown = tolerance, f"{tolerance:,}".translate(str.maketrans(",.", ".,"))
    extra["unit"] = " · ".join(part for part in (extra.get("unit", ""), f"{name}: Toleranz ±{shown}") if part)
    return dict(found, level=levels[-1], extra=extra, estimate=True)


def _stage(question):
    level = question.get("level")
    return data.LEVELS.index(level) if level in data.LEVELS else 1


def audience(question, open_options, step):
    """Percent per answer A-D, worked out from the rated stage of the question; needs no model."""
    favourite = question["correct"]
    if random.random() > RIGHT_SHARE[_stage(question)]:
        favourite = random.choice([i for i in open_options if i != favourite] or [favourite])
    return quiz_ai.poll_shares(open_options, favourite, step)


def hint(port, model, question, open_options, language, stopped=lambda: False):
    """A small clue from the local model that does not name the answer.

    Without a model (or if it gives the answer away) one wrong answer is named instead.
    """
    answer = question["options"][question["correct"]]
    prompt = (f"Quizfrage: {question['question']}\nRichtige Antwort: {answer}\n\n"
              f"Gib in der Sprache {language} einen kleinen Hinweis in höchstens 15 Wörtern, der beim Nachdenken "
              "hilft. Nenne weder die Antwort noch Teile davon noch Buchstaben.\n"
              'Antworte nur mit JSON: {"hint": "..."}')

    def build(found):
        text = str(found["hint"]).strip()
        words = [w for w in answer.casefold().replace("-", " ").split() if len(w) > 3] or [answer.casefold()]
        if not text or any(w in text.casefold() for w in words):
            raise ValueError("Der Hinweis verrät die Antwort")
        return text

    if port:
        try:
            return "💡 " + quiz_ai.ask(port, model, prompt, build, stopped, temperature=0.4)
        except Exception:
            pass                                       # the joker still helps, see below
    wrong = [i for i in open_options if i != question["correct"]]
    return f"💡 Sicher falsch ist Antwort {LETTERS[random.choice(wrong)]}."


def swap(bank, language, player, questions, index):
    """An unseen four-answer question of the same stage, or None."""
    old = questions[index]
    stage = _stage(old) + 1
    used = {data.text_key(q["question"]) for q in questions} | {data.text_key(q) for q in bank.asked(player, language)}
    base = ("SELECT q.* FROM questions q {join} WHERE q.language = ? AND {match} AND q.area <> ? "
            "AND q.source <> ? AND q.wrong LIKE '%,%' "
            "AND q.uid NOT IN (SELECT uid FROM topics WHERE topic = ?) "
            "AND q.uid NOT IN (SELECT uid FROM seen_uid WHERE player = ?) ORDER BY RANDOM() LIMIT 100")
    import quiz_content
    rest = [data.BUSINESS_AREA, quiz_content.SOURCE, "Videospiele", player]
    with bank.connect() as db:
        rows = db.execute(base.format(join="JOIN stages s ON s.uid = q.uid", match="s.stage = ?"),
                          [language, stage, *rest]).fetchall()
        if not rows:                                   # unrated language or stage: the stored level
            rows = db.execute(base.format(join="", match="q.level = ?"),
                              [language, data.LEVELS[stage - 1], *rest]).fetchall()
    for row in rows:
        if data.text_key(row["question"]) not in used:
            return dict(bank.shape(row), level=data.LEVELS[stage - 1])
    return None
