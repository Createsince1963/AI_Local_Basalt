"""Areas of the tabs "Scherzfragen" and "Sprachen der Welt", for the PC window and the tablet page. No Qt."""
import sqlite3

import quiz_data as data
from quiz_content import SUB

RIDDLE, LANGUAGE = f"Scherzfragen {SUB} ", f"Sprachen {SUB} "
WORLD = "Sprachen der Welt"

# (heading, [(area, icon, button text)]); an area without stored questions gets no button
RIDDLES = [
    ("Scherzfragen & Rätsel", [
        (RIDDLE + "Alle", "🎲", "Alle Unterkategorien"), (RIDDLE + "Klassiker", "😄", "Klassiker"),
        (RIDDLE + "Fangfragen", "🪤", "Fangfragen"), (RIDDLE + "Wortspiele", "🔤", "Wortspiele"),
        (RIDDLE + "Logik & Denkfallen", "🧠", "Logik & Denkfallen"),
        (RIDDLE + "Tier-Scherzfragen", "🐘", "Tier-Scherzfragen"),
        (RIDDLE + "Knifflige Alltagsfragen", "🏠", "Knifflige Alltagsfragen")]),
    ("Weitere Rätsel", [
        ("Scherzfragen", "🃏", "Gemischte Scherzfragen"), ("Rätsel", "❓", "Rätsel"),
        ("Kinderrätsel", "🧸", "Kinderrätsel"), ("Logikrätsel", "🧩", "Logikrätsel"),
        ("Matherätsel", "🔢", "Matherätsel"), ("Teekesselchen", "🫖", "Teekesselchen")]),
]
LANGUAGES = [
    ("Sprachen & Länder", [
        (LANGUAGE + "Alle", "🌍", "Alle Sprachfragen"), (LANGUAGE + "Europa", "🏰", "Europa"),
        (LANGUAGE + "Asien", "🏯", "Asien"), (LANGUAGE + "Afrika", "🦒", "Afrika"),
        (LANGUAGE + "Amerika & Ozeanien", "🌎", "Amerika & Ozeanien"),
        (LANGUAGE + "Sprecherzahlen", "👥", "Sprecherzahlen"),
        (LANGUAGE + "Amtssprachen", "🏛", "Amtssprachen"), (LANGUAGE + "Schriften", "✍", "Schriften")]),
    ("Weitere Sprachquizze", [
        (WORLD, "🗺", "Sprachen der Welt"), ("Sprachen erraten", "👂", "Sprachen erraten")]),
]
OWN = {area for _, entries in [*RIDDLES, *LANGUAGES] for area, _, _ in entries} - {"Sprachen erraten"}

MIX, SEP = "Auswahl: ", " | "          # several areas chosen for one round, stored as one area text


def mix(areas):
    """One area text for the chosen areas."""
    return areas[0] if len(areas) == 1 else MIX + SEP.join(areas) if areas else ""


def parts(area):
    """The areas of a mixed choice, [] for a single area."""
    area = str(area or "")
    return area[len(MIX):].split(SEP) if area.startswith(MIX) else []


def title(area):
    """Short name for result lists."""
    chosen = parts(area)
    return f"Eigene Auswahl ({len(chosen)})" if chosen else area


def own(area):
    """True for an area that is chosen on one of these tabs; the AI never writes questions for it."""
    chosen = parts(area)
    return all(a in OWN for a in chosen) if chosen else area in OWN


def stock(bank, areas):
    """{area: stored German questions}."""
    found = {}
    try:
        with bank.connect() as db:
            for area in areas:
                query, values = bank._filter(area, data.LEVELS[0], False)
                if query.startswith("level = ?"):          # all stages together
                    query, values = query.replace("level = ?", "1", 1), values[1:]
                found[area] = db.execute(f"SELECT COUNT(*) FROM questions WHERE language='Deutsch' AND {query}",
                                         values).fetchone()[0]
    except sqlite3.Error:
        pass
    return found
