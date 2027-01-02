"""Fixed choices of "Quiz Laura": languages, areas, stages, point ladder. No Qt imports here."""
import random
import re

# name shown in the window -> (name used in the prompt, locale for speech output)
LANGUAGES = {
    "Deutsch": ("Deutsch", "de_DE"),
    "Englisch": ("Englisch", "en_GB"),
    "Französisch": ("Französisch", "fr_FR"),
    "Spanisch": ("Spanisch", "es_ES"),
    "Italienisch": ("Italienisch", "it_IT"),
    "Rumänisch": ("Rumänisch", "ro_RO"),
    "Mandarin": ("Mandarin-Chinesisch (vereinfachte Schriftzeichen)", "zh_CN"),
    "Portugiesisch": ("Portugiesisch", "pt_PT"),
    "Niederländisch": ("Niederländisch", "nl_NL"),
    "Polnisch": ("Polnisch", "pl_PL"),
    "Türkisch": ("Türkisch", "tr_TR"),
    "Griechisch": ("Griechisch", "el_GR"),
    "Russisch": ("Russisch", "ru_RU"),
    "Schwedisch": ("Schwedisch", "sv_SE"),
    "Norwegisch": ("Norwegisch", "nb_NO"),
    "Dänisch": ("Dänisch", "da_DK"),
    "Finnisch": ("Finnisch", "fi_FI"),
    "Tschechisch": ("Tschechisch", "cs_CZ"),
    "Ungarisch": ("Ungarisch", "hu_HU"),
    "Kroatisch": ("Kroatisch", "hr_HR"),
    "Japanisch": ("Japanisch", "ja_JP"),
    "Arabisch": ("Arabisch", "ar_SA"),
}
TRUSTED = ("Deutsch", "Englisch")          # every other language is checked with the model before use
CUSTOM_LANGUAGE = "✎  Andere Sprache …"
CUSTOM_AREA = "✎  Eigener Bereich …"

AREAS = ["Allgemeinwissen", "Flaggen", "Redensarten", "Berühmte Zitate", "Zitate: Wann?", "Schätzen mit Zahl",
         "Hauptstädte der Welt", "Geographie", "Fußball-Bundesliga", "Sport", "Mathematik",
         "Sprachen erraten", "Geo-Quiz weltweit", "Natur und Tiere", "Geschichte", "Wissenschaft und Technik", "Weltall", "Musik",
         "Film und Bücher", "Kunst und Kultur",
         "Politik", "Biologie", "Länder und Welt", "Reisen und Tourismus", "Mode", "Persönlichkeiten", "Essen und Trinken",
         "Wirtschaft", "Religion und Mythen", "Business English (High Skill)",
         "Finanzen und Geld", "Pharma", "Chemie", "Gesetze", "EU-Recht", "Berge", "Alpen", "Schulbildung",
         "Straßenverkehr Deutschland", "Straßenverkehr Frankreich", "Straßenverkehr Italien",
         "Straßenverkehr Schweiz", "Pop-Songs", "Klassik", "Gesundheit und Fitness"]
BUSINESS_AREA = "Business English (High Skill)"

# extra instructions for areas where the topic name alone is not enough
AREA_HINTS = {
    **{f"Straßenverkehr {c}": f"Verkehrsregeln in {c} für Autofahrer und Radfahrer. Nur grundlegende, seit Jahren "
                              "geltende Regeln." for c in ("Deutschland", "Frankreich", "Italien", "Schweiz")},
    "Gesetze": "Grundlegende, seit Jahren geltende Gesetze. Nenne in der Frage das Land.",
    "EU-Recht": "Rechte und Regeln in der Europäischen Union, nur seit Jahren geltende Grundlagen.",
    "Schulbildung": "Schulstoff aus Deutsch, Mathematik, Naturwissenschaften, Geschichte und Erdkunde.",
    "Politik": "Sachlich und neutral. Nur abgeschlossene, historische Fakten, keine aktuellen Amtsinhaber.",
    "Hauptstädte der Welt": "Frage nach Hauptstädten und den zugehörigen Ländern.",
    "Fußball-Bundesliga": "Nur abgeschlossene, historische Fakten zur deutschen Bundesliga (Vereine, Stadien, "
                          "Rekorde früherer Jahre), keine aktuelle Tabelle und keine aktuellen Kader.",
    "Mathematik": "Jede Aufgabe ist eindeutig lösbar. Rechne die richtige Antwort sorgfältig nach.",
    "Redensarten": "Jede Frage zitiert eine Redensart und fragt, in welchem Land man sie sagt. "
                            "Die vier Antworten sind Ländernamen. Die Erklärung nennt die Bedeutung. "
                            "Nur echte, belegte Redensarten.",
    "Sprachen erraten": "Jede Frage zitiert einen anderen kurzen Satz in einer Fremdsprache und fragt, welche "
                        "Sprache das ist. Die vier Antworten sind Sprachennamen. Die Erklärung übersetzt den Satz "
                        "und nennt ein Erkennungsmerkmal.",
}

WORD_AREAS = ["Essen und Trinken", "Büro", "Einkaufen", "Reisen", "Schule", "Familie und Freunde", "Freizeit",
              "Zu Hause", "Körper und Gesundheit", "Stadt und Verkehr"]

# stages from easiest to hardest, each with what it means for the model that writes the questions
LEVEL_HINTS = {
    "Anfänger": "Grundwissen, das fast jeder kennt, auch ein Kind ab zehn Jahren.",
    "Normal": "Solide Allgemeinbildung: man muss es gelernt haben, aber es ist kein Spezialwissen.",
    "Spezialist": "Fachwissen, das vor allem kennt, wer sich mit dem Gebiet beschäftigt.",
    "Besserwisser": "Knifflige Details, die auch Kenner überraschen. Alle vier Antworten wirken plausibel.",
    "Unmöglich": "So schwer wie möglich: entlegene Details, bei denen selbst Experten raten müssen. Strenge dich "
                 "an und vermeide bekannte Quizfragen. Trotzdem gibt es genau eine nachprüfbar richtige Antwort, "
                 "die du sicher weißt. Erfinde nichts.",
}
LEVELS = list(LEVEL_HINTS)
PLAYERS = ("Laura", "Thomas", "David")     # the first one is offered when a quiz starts

# the same stages for the language quiz, described as language difficulty
WORD_LEVEL_HINTS = {
    "Anfänger": "Die häufigsten Grundwörter und sehr kurze, einfache Sätze im Präsens (Niveau A1).",
    "Normal": "Gebräuchlicher Alltagswortschatz und einfache Sätze (Niveau A2 bis B1).",
    "Spezialist": "Genauerer Wortschatz des Bereichs und Sätze mit Nebensätzen oder Vergangenheit (Niveau B2).",
    "Besserwisser": "Selteneres Vokabular, Redewendungen und anspruchsvolle Grammatik (Niveau C1).",
    "Unmöglich": "Sehr seltene Wörter, idiomatische Wendungen und lange, verschachtelte Sätze (Niveau C2).",
}
MIXED = "Alle Bereiche"                     # the million quiz asks across all areas

# Fifteen steps of the ladder; reaching a safe step keeps its points after a wrong answer.
LADDER = [50, 100, 200, 300, 500, 1000, 2000, 4000, 8000, 16000, 32000, 64000, 125000, 500000, 1000000]
SAFE_STEPS = (5, 10)                        # default safe steps: 500 and 16.000
# Special edition: 21 steps up to 1,5 million, played with four jokers
SPECIAL_LADDER = LADDER[:14] + [750000, 1000000, 1100000, 1200000, 1300000, 1400000, 1500000]
LADDERS = {len(LADDER): LADDER, len(SPECIAL_LADDER): SPECIAL_LADDER}


def safe_steps(amounts, ladder=LADDER):
    """Step numbers of the two safe amounts the player chose; the default for anything else."""
    if isinstance(amounts, (list, tuple)):
        steps = sorted({ladder.index(a) + 1 for a in amounts if type(a) is int and a in ladder[:-1]})
        if len(steps) == 2:
            return tuple(steps)
    return SAFE_STEPS


def quiz_seconds(count, limit):
    """Total time of the timed quiz: questions times seconds per answer, plus 5 percent."""
    return round(count * limit * 105 / 100)


def text_key(text):
    """The same for texts that differ only in case, blanks or punctuation."""
    return re.sub(r"\W+", "", str(text).casefold()) or str(text).strip()


def history_text(times, answered, right):
    """One line about earlier rounds with a question; answers are only counted since this was introduced."""
    if not times:
        return ""
    text = f"{times}× gestellt"
    return text + (f", {right} von {answered}× richtig" if answered else "")


def stage_rows(counts):
    """{stage: (answered, right)} as one row per difficulty stage for the final score."""
    rows = []
    for number, level in enumerate(LEVELS, 1):
        answered, right = counts.get(number, (0, 0))
        rows.append({"stage": number, "level": level, "answered": answered, "right": right,
                     "share": round(100 * right / answered) if answered else 0})
    return rows


def safe_points(answered, ladder=LADDER, safe=SAFE_STEPS):
    """Points kept after a wrong answer when `answered` questions were right before."""
    reached = [s for s in safe if answered >= s]
    return ladder[reached[-1] - 1] if reached else 0


def mixed_areas(count):
    """One area per question; every area comes up once before any is repeated."""
    pool = [a for a in AREAS if a != "Allgemeinwissen"]
    result = []
    while len(result) < count:
        result += random.sample(pool, len(pool))
    return result[:count]


def streak_points(seconds_taken, streak):
    """Points quiz: 100 per right answer, up to 50 for speed, 25 per earlier right answer in a row (max 100)."""
    return 100 + max(0, 50 - int(seconds_taken) * 2) + min(streak, 4) * 25
