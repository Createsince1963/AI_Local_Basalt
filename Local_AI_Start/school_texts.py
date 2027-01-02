"""Text types, help actions, prompts and stored drafts of the writing workshop. No Qt imports here.

Used by the PC window (school_writing.py) and by the school page of the phone app (app_school.py).
"""
import json
import re
from pathlib import Path

import school_ai as ai

LANGUAGES = ("Deutsch", "Englisch", "Französisch")

# text type -> what belongs to it (part of every prompt)
KINDS = {
    "Aufsatz / Erörterung": "Einleitung, Hauptteil mit Argumenten und Beispielen, Schluss mit eigener Meinung",
    "Erzählung": "Einleitung, Spannungsbogen mit Höhepunkt, Schluss; anschaulich, wörtliche Rede",
    "Bericht / Report": "sachlich, W-Fragen, zeitliche Reihenfolge, keine Meinung",
    "Protokoll": "Kopf (Anlass, Datum, Ort, Teilnehmende), Tagesordnung, Ergebnisse, sachlich im Präsens",
    "Zeitungsartikel": "Überschrift, Vorspann mit den W-Fragen, Haupttext vom Wichtigsten zum Unwichtigen",
    "Präsentation": "Titel, Gliederung, pro Folie eine Überschrift mit wenigen Stichpunkten, Schlussfolie",
    "Aufstellung / Liste": "klare Überschrift, einheitlich formulierte Punkte, sinnvoll geordnet",
    "Beschreibung": "vom Gesamteindruck zum Detail, genaue Adjektive, Präsens",
    "Inhaltsangabe": "Einleitungssatz mit Titel, Autor und Thema, Hauptteil knapp im Präsens, keine wörtliche Rede",
    "Brief / E-Mail": "Anrede, Anliegen, Gruß; Ton passend zum Empfänger",
    "Gedicht": "Verse und Strophen, Rhythmus, Reim nur wenn gewollt, sprachliche Bilder",
    "Liedtext": "Strophen und Refrain, gleichmäßiger Rhythmus, Reime",
    "Freier Text": "keine Vorgaben",
}

# action -> (button, what the model has to do, needs own text)
ACTIONS = {
    "grammar": ("✔  Grammatik prüfen",
                "Prüfe Grammatik, Rechtschreibung und Zeichensetzung. Nenne jeden Fehler so: falsch → richtig, "
                "dazu in einem kurzen Satz die Regel. Schreibe den Text nicht neu. Gibt es keine Fehler, sage das.",
                True),
    "order": ("↔  Satzstellung",
              "Prüfe nur die Satzstellung. Zeige jeden Satz, der besser gebaut werden kann, mit dem Vorschlag "
              "und der Regel dahinter. Ist alles richtig, sage das.", True),
    "style": ("🎨  Ausdruck verbessern",
              "Gib höchstens sechs Vorschläge zu Ausdruck und Stil: Wortwiederholungen, schwache Wörter, "
              "Satzanfänge, Übergänge. Jeweils Stelle → Vorschlag → warum. Schreibe den Text nicht neu.", True),
    "tip": ("💡  Wie geht es weiter?",
            "Hilf weiter, ohne den Text zu schreiben: zwei Leitfragen, zwei Ideen in Stichworten und drei "
            "passende Satzanfänge in der Sprache des Textes.", False),
    "continue": ("➡  Satz weiterschreiben",
                 "Schreibe den Text an seinem Ende um ein bis zwei Sätze weiter (bei Gedicht oder Lied: ein bis "
                 "zwei Verse), im gleichen Stil. Antworte nur mit der Fortsetzung, ohne Erklärung und ohne "
                 "Anführungszeichen.", True),
    "outline": ("🧭  Aufbau-Hilfe",
                "Erkläre kurz, wie diese Textsorte zu diesem Thema aufgebaut wird: eine Gliederung in "
                "Stichpunkten und zu jedem Teil ein Satzanfang in der Sprache des Textes. Schreibe den Text "
                "nicht selbst.", False),
    "words": ("🔗  Passende Wörter",
              "Nenne passende Wörter zum markierten Wort oder, ohne Markierung, zum Thema: Synonyme, Verben, "
              "Adjektive und Wendungen, gruppiert, jeweils mit deutscher Bedeutung.", False),
}
CONTEXT = 8000                                 # characters of the own text that go to the model


def coach(language):
    return (ai.SYSTEM + f" Du hilfst beim Schreiben eines Textes auf {language}. Erklärungen gibst du auf "
            "Deutsch in einfachen, kurzen Sätzen, Beispiele und Vorschläge in der Sprache des Textes. Der "
            "Schüler schreibt selbst: Liefere nie den ganzen Text.")


def request(language, kind, title, level, task, text):
    """Messages for one question about the current text."""
    described = f"Textsorte: {kind} ({KINDS[kind]})\nSprache: {language}\nNiveau: {level}"
    if title:
        described += f"\nThema/Titel: {title}"
    body = f"\n\nText des Schülers:\n\"\"\"\n{text}\n\"\"\"" if text.strip() else "\n\nEs gibt noch keinen Text."
    return [{"role": "system", "content": coach(language)},
            {"role": "user", "content": f"{described}{body}\n\nAufgabe: {task}"}]


def word_task(language, wanted):
    source = "Deutsch" if language != "Deutsch" else "einer Umschreibung"
    return (f"Dem Schüler fällt ein Wort nicht ein. Gesucht (in {source}): „{wanted}“. Nenne das passendste Wort "
            f"auf {language} (bei Nomen mit Artikel), bis zu drei Alternativen mit dem Unterschied und je einen "
            "kurzen Beispielsatz passend zum Text.")


class Drafts:
    """The saved texts of the profiles."""

    def __init__(self, folder):
        self.root = Path(folder) / "quiz_data" / "texte"

    def _folder(self, profile):
        return self.root / (re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", profile).strip(". ") or "Profil")

    def names(self, profile):
        """[(file name, title)] of a profile, the newest first."""
        found = []
        for path in self._folder(profile).glob("*.json"):
            draft = self.load(profile, path.name)
            if draft:
                title = draft.get("title") or " ".join(draft.get("text", "").split()[:6]) or "ohne Titel"
                found.append((draft.get("changed", ""), path.name, f"{title}  ·  {draft.get('kind', '')}"))
        return [(name, label) for _, name, label in sorted(found, reverse=True)]

    def load(self, profile, name):
        try:
            return json.loads((self._folder(profile) / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def save(self, profile, name, draft):
        folder = self._folder(profile)
        folder.mkdir(parents=True, exist_ok=True)
        temporary = folder / (name + ".tmp")
        temporary.write_text(json.dumps(draft, ensure_ascii=False, indent=1), encoding="utf-8")
        temporary.replace(folder / name)       # never leaves a half written text behind
