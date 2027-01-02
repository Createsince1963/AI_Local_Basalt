"""Quiz questions, vocabulary and the AI joker through the running local server. No Qt imports here."""
import random
import unicodedata

import school_ai as ai
from quiz_data import (AREA_HINTS, LADDER, LEVEL_HINTS, MIXED, WORD_LEVEL_HINTS, mixed_areas, safe_points,
                       text_key)

SYSTEM = ("Du bist ein freundlicher, fröhlicher Quizmaster. Deine Fragen sind jugendfrei, eindeutig und "
          "sachlich richtig, und man lernt dabei etwas. Schreibe keine Fragen, deren Antwort sich laufend ändert. "
          "Keine Fragen zu Videospielen. Verwende innerhalb von Texten niemals das Zeichen \" , sondern ‚ und ‘.")

LETTERS = "ABCD"


def ask(port, model, prompt, build, stopped=lambda: False, temperature=0.7, tries=3, thinking=0):
    problem = None
    for _ in range(tries):
        text = ai.chat(port, model, [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
                       max_tokens=8000, temperature=temperature, stopped=stopped,
                       thinking=thinking)
        try:
            return build(ai.extract_json(text))
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as err:
            problem = err
    raise RuntimeError(f"Das Modell hat kein brauchbares Format geliefert ({problem}).")


def options_block(options):
    return "\n".join(f"{LETTERS[i]}) {o}" for i, o in enumerate(options))


def generate(port, model, areas, language, level, previous, stopped):
    """One question per entry of `areas`, all on the same stage."""
    count, names = len(areas), list(dict.fromkeys(areas))
    if len(names) == 1:
        topic = f"Themengebiet: {names[0]}\n"
    else:
        topic = ("Jede Frage aus einem anderen Themengebiet, in dieser Reihenfolge:\n"
                 + "".join(f"{i + 1}. {a}\n" for i, a in enumerate(areas)))
    hints = "".join(f"{AREA_HINTS[a]}\n" for a in names if a in AREA_HINTS)
    prompt = (f"Erstelle {count} verschiedene Quizfragen.\n{topic}"
              f"Schwierigkeit: {level}. {LEVEL_HINTS.get(level, '')}\n"
              f"Sprache von Frage, Antworten und Erklärung: {language}\n{hints}"
              "Jede Frage hat vier Antworten, die erste ist die richtige. Die Erklärung vermittelt in ein bis zwei "
              "Sätzen etwas Interessantes dazu.\n"
              + ("Nicht wiederholen:\n- " + "\n- ".join(previous[-30:]) + "\n" if previous else "")
              + 'Antworte nur mit JSON: {"questions": [{"question": "...", "options": ["richtig", "falsch", '
                '"falsch", "falsch"], "explanation": "..."}]}')

    def build(data):
        questions, used = [], {text_key(q) for q in previous}
        for number, item in enumerate(data["questions"]):
            options = [str(o).strip() for o in item["options"]]
            text = str(item["question"]).strip()
            if len(options) != 4 or len(set(options)) != 4 or not text or text_key(text) in used:
                continue
            used.add(text_key(text))
            right = options[0]
            random.shuffle(options)
            questions.append({"question": text, "options": options, "correct": options.index(right),
                              "explanation": str(item.get("explanation", "")).strip(), "level": level,
                              "area": areas[min(number, count - 1)]})
        if not questions:
            raise ValueError("keine gültige Frage")
        return questions[:count]

    return ask(port, model, prompt, build, stopped)


def verified(port, model, questions, stopped):
    """Let the model answer without seeing the key; keep only questions where both agree."""
    blocks = "\n\n".join(f"Frage {i + 1}: {q['question']}\n{options_block(q['options'])}"
                         for i, q in enumerate(questions))
    prompt = (f"Beantworte jede Frage. Ist eine Frage mehrdeutig oder keine Antwort richtig, schreibe X.\n\n{blocks}"
              f'\n\nAntworte nur mit JSON: {{"answers": ["A", ...]}} mit genau {len(questions)} Einträgen.')

    def build(data):
        answers = [str(a).strip().upper()[:1] for a in data["answers"]]
        if len(answers) != len(questions):
            raise ValueError("Anzahl der Antworten passt nicht")
        return [q for q, a in zip(questions, answers) if a == LETTERS[q["correct"]]]

    return ask(port, model, prompt, build, stopped, temperature=0, thinking=1500)


def duel_answers(port, model, questions, stopped=lambda: False):
    """The AI plays a round without seeing the key; one chosen index per question.

    The model answers everything in one batch at temperature 0. Afterwards a reliability curve
    makes the opponent beatable: the harder the stage of a question, the more often the AI slips.
    An index of -1 means the model refused the question; it counts as wrong.
    """
    blocks = "\n\n".join(f"Frage {i + 1}: {q['question']}\n{options_block(q['options'])}"
                         for i, q in enumerate(questions))
    prompt = (f"Beantworte jede Frage. Ist eine Frage mehrdeutig oder keine Antwort richtig, schreibe X.\n\n{blocks}"
              f'\n\nAntworte nur mit JSON: {{"answers": ["A", ...]}} mit genau {len(questions)} Einträgen.')

    def build(data):
        answers = [str(a).strip().upper()[:1] for a in data["answers"]]
        if len(answers) != len(questions):
            raise ValueError("Anzahl der Antworten passt nicht")
        return [LETTERS.index(a) if a and a in LETTERS else -1 for a in answers]      # "" is not an A

    chosen = ask(port, model, prompt, build, stopped, temperature=0, thinking=1500)
    order = list(LEVEL_HINTS)
    for i, (q, index) in enumerate(zip(questions, chosen)):
        if index < 0:
            continue
        level = order.index(q["level"]) if q.get("level") in order else 2
        if random.random() > max(0.6, 0.95 - 0.08 * level):
            index = random.choice([i for i in range(4) if i != q["correct"]])
        chosen[i] = index
    return chosen


def picture_only(questions):
    """A duel is pointless when every question needs its picture: the model only gets the text."""
    return bool(questions) and all(q.get("image") for q in questions)


def duel_score(questions, chosen, ladder):
    """(right answers, points) of the AI over the questions that were played.

    On the ladder the AI drops out at its first wrong answer and keeps the safe amount. An AI that
    never failed keeps the amount of its last step, like a player who stops the round.
    """
    right = 0
    for q, index in zip(questions, chosen):
        if index == q["correct"]:
            right += 1
        elif ladder:
            return right, safe_points(right)
    if not ladder:
        return right, right
    return right, LADDER[right - 1] if right else 0


def make_questions(port, model, area, language, levels, stopped=lambda: False, tell=lambda text: None,
                   avoid=(), checked=lambda questions: None):
    """One checked question per entry of `levels`, generated in small batches.

    With the area MIXED every question gets its own area.
    """
    areas = mixed_areas(len(levels)) if area == MIXED else [area] * len(levels)
    result = []
    for level in dict.fromkeys(levels):
        wanted = levels.count(level)
        found, rounds = [], 0
        while len(found) < wanted:
            if rounds > wanted // 5 + 5:             # hard stages fail the check more often
                raise RuntimeError("Zu wenige Fragen haben den Gegencheck bestanden. Anderes Gebiet oder Modell "
                                   "versuchen.")
            rounds += 1
            tell(f"Fragen werden geschrieben: {len(result) + len(found)} von {len(levels)} fertig …")
            known = [*avoid, *(q["question"] for q in result + found)]
            start = len(result) + len(found)
            try:
                batch = generate(port, model, areas[start:len(result) + min(wanted, len(found) + 5)], language, level,
                                 known, stopped)
                tell(f"Gegencheck: {len(result) + len(found)} von {len(levels)} fertig …")
                passed = verified(port, model, batch, stopped)
            except RuntimeError:                     # one unusable answer must not end the whole round
                if rounds > wanted // 5 + 2:
                    raise
                continue
            checked(passed)                      # kept even if the round is cancelled later
            found += passed
        result += found[:wanted]
    return result


def complete(port, model, item, stopped=lambda: False):
    """Three wrong answers and an explanation for a question that only has its right answer."""
    prompt = (f"Quizfrage: {item['question']}\nRichtige Antwort: {item['answer']}\nSprache: {item['language']}\n"
              "Erfinde drei falsche, aber plausible Antworten, die eindeutig nicht stimmen, und eine Erklärung "
              "in ein bis zwei Sätzen.\n"
              'Antworte nur mit JSON: {"wrong": ["...", "...", "..."], "explanation": "..."}')

    def build(data):
        wrong = [str(w).strip() for w in data["wrong"]]
        if len(wrong) != 3 or not all(wrong) or len({item["answer"], *wrong}) != 4:
            raise ValueError("drei verschiedene falsche Antworten nötig")
        explanation = item["explanation"] or str(data.get("explanation", "")).strip()
        return dict(item, options=[item["answer"], *wrong], correct=0, explanation=explanation)

    return ask(port, model, prompt, build, stopped)


def joker(port, model, question, open_options, step, language, stopped=lambda: False):
    """The AI answers without the key. It gets less reliable on higher steps, on purpose."""
    shown = "\n".join(f"{LETTERS[i]}) {question['options'][i]}" for i in open_options)
    prompt = (f"Du bist der Telefonjoker. Welche Antwort ist richtig?\n{question['question']}\n{shown}\n\n"
              f"Sprache: {language}. Antworte locker in ein bis zwei Sätzen und sage, wie sicher du bist.\n"
              'Antworte nur mit JSON: {"answer": "A", "comment": "..."}')

    def build(data):
        index = LETTERS.index(str(data["answer"]).strip().upper()[:1])
        if index not in open_options:
            raise ValueError("Antwort steht nicht zur Wahl")
        return index, str(data["comment"]).strip()

    index, comment = ask(port, model, prompt, build, stopped, temperature=1.0)
    reliability = max(0.55, 0.95 - 0.03 * step)          # 95 % on the first step, 55 % near the top
    if random.random() > reliability:
        index = random.choice([i for i in open_options if i != index] or [index])
        comment = "Puh, da bin ich mir wirklich nicht sicher. Ich rate einfach mal."
    return f"🤖 Ich tippe auf {LETTERS[index]}. {comment}"


def audience(port, model, question, open_options, step, language, stopped=lambda: False):
    """Simulated audience: percent per answer A-D. It leans to the AI's blind guess, less clearly higher up."""
    shown = "\n".join(f"{LETTERS[i]}) {question['options'][i]}" for i in open_options)
    prompt = (f"Welche Antwort ist richtig?\n{question['question']}\n{shown}\n\nSprache der Frage: {language}.\n"
              'Antworte nur mit JSON: {"answer": "A"}')

    def build(data):
        index = LETTERS.index(str(data["answer"]).strip().upper()[:1])
        if index not in open_options:
            raise ValueError("Antwort steht nicht zur Wahl")
        return index

    favourite = ask(port, model, prompt, build, stopped, temperature=0.7)
    if random.random() > max(0.6, 0.97 - 0.027 * step):          # sometimes the audience is wrong
        favourite = random.choice([i for i in open_options if i != favourite] or [favourite])
    return poll_shares(open_options, favourite, step)


def poll_shares(open_options, favourite, step):
    """Whole percent for A-D (0 for removed answers) that add up to 100, with the favourite in front."""
    others = [i for i in open_options if i != favourite]
    shares = [0, 0, 0, 0]
    top = random.randint(70, 88) - 2 * step if others else 100
    weights = [random.random() + 0.3 for _ in others]
    for i, weight in zip(others, weights):
        shares[i] = min(top - 1, int((100 - top) * weight / sum(weights)))
    shares[favourite] = 100 - sum(shares)
    return shares


PROBE = "Heute scheint die Sonne und wir gehen gemeinsam im Park spazieren."
CODE_ALIASES = {"cmn": "zh", "zho": "zh", "chi": "zh", "ron": "ro", "rum": "ro", "deu": "de", "ger": "de",
                "eng": "en", "fra": "fr", "fre": "fr", "spa": "es", "ita": "it"}


def language_code(value):
    code = str(value).strip().lower().replace("_", "-").split("-")[0]
    return CODE_ALIASES.get(code, code)


def check_language(port, model, name, stopped=lambda: False):
    """Can the model write this language? Returns {"name", "locale"} or None.

    Two steps: the model translates a sentence, then identifies the language of that sentence without being
    told. This catches made-up and unknown languages; it is no proof of good quality.
    """
    first = (f"Nutzerwunsch für eine Quizsprache: „{name}“.\nIst das eine echte Sprache, in der du sicher und "
             f"fehlerarm schreiben kannst? Wenn ja, übersetze diesen Satz hinein: „{PROBE}“\n"
             'Antworte nur mit JSON: {"supported": true, "language": "Name auf Deutsch", "code": "ISO-639-Code", '
             '"locale": "xx_XX", "sample": "Übersetzung"}. Wenn nein: {"supported": false}')

    def offer(data):
        if str(data["supported"]).strip().lower() != "true":
            return None
        return {"name": str(data["language"]).strip(), "code": language_code(data["code"]),
                "locale": str(data.get("locale") or data["code"]).strip(), "sample": str(data["sample"]).strip()}

    found = ask(port, model, first, offer, stopped, temperature=0)
    if not found or not found["sample"] or found["sample"] == PROBE:
        return None
    second = (f"In welcher Sprache ist dieser Satz geschrieben? „{found['sample']}“\n"
              'Antworte nur mit JSON: {"code": "ISO-639-1-Code, sonst ISO-639-3"}')
    code = ask(port, model, second, lambda data: language_code(data["code"]), stopped, temperature=0)
    if code != found["code"]:
        return None
    return {"name": found["name"] or name, "locale": found["locale"]}


def vocabulary(port, model, area, target, base, kind, count, stopped=lambda: False, level="Normal", avoid=()):
    """[{"term": in the target language, "meaning": in the base language, "reading": Latin transcription}, …]"""
    what = "Wörter (Nomen mit Artikel, falls die Sprache Artikel kennt)" if kind == "Wörter" else "Alltagssätze"
    prompt = (f"Erstelle {count} verschiedene {what} zum Bereich „{area}“.\nLernsprache: {target}\n"
              f"Übersetzung: {base}\n"
              f"Schwierigkeit: {level}. {WORD_LEVEL_HINTS.get(level, '')}\n"
              "Nutzt die Lernsprache keine lateinische Schrift, gib in reading die Umschrift in lateinischen "
              "Buchstaben an (bei Chinesisch Pinyin mit Tonzeichen), sonst lasse reading leer.\n"
              'Antworte nur mit JSON: {"items": [{"term": "in der Lernsprache", "meaning": "Übersetzung", '
              '"reading": ""}]}'
              + ("\nDiese nicht wiederholen: " + ", ".join(avoid) if avoid else ""))

    def build(data):
        items, seen = [], set()
        for item in data["items"]:
            term, meaning = str(item["term"]).strip(), str(item["meaning"]).strip()
            if term and meaning and term not in seen and meaning not in seen:
                seen.update((term, meaning))
                items.append({"term": term, "meaning": meaning, "reading": str(item.get("reading") or "").strip()})
        if len(items) < min(4, count):
            raise ValueError("zu wenige Einträge")
        return items[:count]

    return ask(port, model, prompt, build, stopped)


def _plain(text):
    """Lower case, no punctuation; combining marks stay because many scripts need them."""
    text = unicodedata.normalize("NFC", text.casefold()).replace("ş", "ș").replace("ţ", "ț")
    return " ".join("".join(c if c.isalnum() or unicodedata.category(c)[0] == "M" else " " for c in text).split())


def _unaccented(text):
    """Drop accents from Latin letters only (ă, é, pinyin tone marks); other scripts stay untouched."""
    result, latin = [], False
    for c in unicodedata.normalize("NFD", text):
        if unicodedata.combining(c):
            if latin:
                continue
        else:
            latin = "LATIN" in unicodedata.name(c, "")
        result.append(c)
    return unicodedata.normalize("NFC", "".join(result))


def check_answer(given, item):
    """Like _check, and the other accepted answers of a word list count as well."""
    results = [_check(given, item)]
    results += [_check(given, {"term": other}) for other in item.get("also", ())]
    return "exact" if "exact" in results else "close" if "close" in results else ""


def _check(given, item):
    """"exact", "close" (only accents or tone marks differ, or the transcription was typed) or "" (wrong)."""
    typed, term = _plain(given), _plain(item["term"])
    if not typed:
        return ""
    if typed == term or (item.get("reading") and typed.replace(" ", "") == term.replace(" ", "")):
        return "exact"
    if _unaccented(typed) == _unaccented(term):
        return "close"
    reading = _unaccented(_plain(item.get("reading", ""))).replace(" ", "")
    typed = _unaccented(typed).replace(" ", "")
    return "close" if reading and typed.rstrip("12345") == reading else ""
