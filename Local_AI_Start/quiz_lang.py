"""Language of the Quiz Laura window: English (default) or German.

The program's texts are written in German; English is looked up here when a text is shown.
Stored values (game types, levels, areas in the databases) stay German.
"""
import re
from pathlib import Path

import quiz_countries

from PySide6.QtGui import QAction
from PySide6.QtWidgets import (QComboBox, QLabel, QLineEdit, QPushButton, QSpinBox, QDoubleSpinBox, QTabBar,
                               QTableWidget)

CHOICES = (("en", "English"), ("de", "Deutsch"))
_language, _file = "en", None

EN = {
    "Chemie": "Chemistry", "Pharma": "Pharma", "Recht": "Law", "Finanzen": "Finance", "Controlling": "Controlling",
    "Audit": "Audit", "Vertragsverhandlung": "Contract negotiation", "Technik": "Engineering", "Politik": "Politics",
    "HR": "HR", "CEO-Posten": "CEO role", "CFO-Posten": "CFO role",
    "Schulwortschatz": "School vocabulary",
    # tabs, captions, buttons
    "Wissensquiz": "Knowledge quiz", "Sprachquiz": "Language quiz", "Ergebnisse": "Results", "Tablet": "Tablet",
    "Sprache": "Language", "Bereich": "Topic", "Spielart": "Game type", "Stufe": "Level", "Fragen aus": "Questions from",
    "Anzahl Fragen": "Questions", "Zeitlimit": "Time limit", "Zeit pro Antwort": "Time per answer",
    "Alle Bereiche gemischt": "All topics mixed", "Alle Bereiche": "All topics", "ohne Limit": "no limit",
    "▶  Quiz starten": "▶  Start quiz", "↻  Fehler wiederholen": "↻  Repeat mistakes", "Abbrechen": "Cancel",
    "⬇  Alle englischen Fragen laden": "⬇  Load all English questions",
    "🌐  Ins Deutsche übersetzen": "🌐  Translate into German", "📤  Für AI exportieren": "📤  Export for AI",
    "📄  Fragen aus CSV importieren": "📄  Import questions from CSV",
    "↺  Fragenverlauf zurücksetzen": "↺  Reset question history",
    "Zuerst die laufende Runde beenden.": "Finish the current round first.",
    "Name eintippen, dann Enter": "Type a name, then Enter", "➕  Neuer Name": "➕  New name",
    "Endstand": "Final score", "Richtig je Stufe (alle Runden)": "Right answers per stage (all rounds)", "Schätzen": "Estimate", "Bestenliste": "Leaderboard",
    "Bestwerte aller Profile": "Best scores of all profiles", "▶  Neue Runde": "▶  New round",
    "Schließen": "Close", "neu": "new", "Diese Frage": "This question",
    "Wessen Fragenverlauf zurücksetzen?": "Reset whose question history?",
    "Monitor wählen": "Choose a monitor", "Hauptbildschirm": "Main screen",
    "Auf welchem Monitor soll das Quiz laufen?": "Which monitor should show the quiz?",
    "Weiter  ▶": "Next  ▶", "Ergebnis  ▶": "Result  ▶", "Aufhören und Punkte sichern": "Stop and keep the points",
    "Ich lerne": "I am learning", "Ich spreche": "I speak", "Wörter oder Sätze": "Words or sentences",
    "Übung": "Exercise", "Anzahl": "Count", "Wörter aus": "Words from", "▶  Sprachquiz starten": "▶  Start language quiz",
    "🔊  Anhören": "🔊  Listen", "🐢 langsam": "🐢 slow", "Deine Antwort, dann Enter": "Your answer, then Enter",
    "Beenden": "Finish", "Als CSV exportieren": "Export as CSV", "Spieler": "Player", "Zeit": "Time",
    "Richtig": "Correct", "Punkte / Gewinn": "Points / winnings", "Alle": "All",
    # values of the drop-downs
    "Punkte-Quiz": "Points quiz", "Quiz auf Zeit": "Timed quiz", "Wer wird Millionär": "Who Wants to Be a Millionaire",
    "Vorrat, Rest von der KI": "Stock, rest from AI", "Nur Vorrat": "Stock only", "Nur neu von der KI": "New from AI only",
    "Anfänger": "Beginner", "Normal": "Normal", "Spezialist": "Specialist", "Besserwisser": "Know-it-all",
    "Unmöglich": "Impossible",
    "Wörter": "Words", "Sätze": "Sentences", "Hören und Bedeutung wählen": "Listen and pick the meaning",
    "Hören und aufschreiben": "Listen and write", "Übersetzen": "Translate",
    "Deutsch": "German", "Englisch": "English", "Französisch": "French", "Spanisch": "Spanish",
    "Italienisch": "Italian", "Rumänisch": "Romanian", "Mandarin": "Mandarin",
    "✎  Andere Sprache …": "✎  Other language …", "✎  Eigener Bereich …": "✎  Own topic …",
    "Allgemeinwissen": "General knowledge", "Hauptstädte der Welt": "World capitals", "Geographie": "Geography",
    "Fußball-Bundesliga": "Bundesliga football", "Sport": "Sports", "Mathematik": "Mathematics",
    "Sprachen erraten": "Guess the language", "Schätzfragen": "Estimates", "Urlaubssätze": "Holiday phrases", "Geo-Quiz weltweit": "World geography data", "Natur und Tiere": "Nature and animals", "Geschichte": "History",
    "Wissenschaft und Technik": "Science and technology", "Weltall": "Space", "Musik": "Music",
    "Film und Bücher": "Films and books", "Kunst und Kultur": "Art and culture",
    "Biologie": "Biology", "Länder und Welt": "Countries and the world", "Mode": "Fashion",
    "Persönlichkeiten": "Famous people", "Wirtschaft": "Business and economy",
    "Religion und Mythen": "Religion and myths",
    "📥  Vokabeln importieren": "📥  Import vocabulary", "Vokabeln importieren": "Import vocabulary",
    "Vokabellisten (*.csv *.txt)": "Vocabulary lists (*.csv *.txt)",
    "Essen und Trinken": "Food and drink", "Büro": "Office", "Einkaufen": "Shopping", "Reisen": "Travel",
    "Schule": "School", "Familie und Freunde": "Family and friends", "Freizeit": "Free time", "Zu Hause": "At home",
    "Körper und Gesundheit": "Body and health", "Stadt und Verkehr": "City and traffic",
    "Wiederholung": "Repetition",
    "z. B. Vulkane, Harry Potter, Freiburg": "e.g. volcanoes, Harry Potter, Freiburg",
    "z. B. Polnisch, Türkisch, Latein": "e.g. Polish, Turkish, Latin",
    "z. B. Beim Arzt, Im Restaurant": "e.g. at the doctor's, in a restaurant",
    # status and messages
    "Die Fragen stammen von einer KI. Auch mit Gegencheck kann eine falsch sein.":
        "An AI writes questions too. Even after the cross-check one can be wrong.",
    "Wähle Sprache, Bereich und Spielart.": "Choose language, topic and game type.",
    "Wer spielt?": "Who is playing?", "Profil wählen oder neuen Namen eintippen:": "Pick a profile or type a new name:",
    "Fragen importieren": "Import questions", "CSV-Dateien (*.csv)": "CSV files (*.csv)",
    "Die KI arbeitet noch.": "The AI is still working.", "Breche ab …": "Cancelling …", "Abgebrochen.": "Cancelled.",
    "Zuerst den Server starten und warten, bis das Modell bereit ist.": "Start the server first and wait until the model is ready.",
    "Lade englische Fragen …": "Loading English questions …", "Die KI übersetzt …": "The AI is translating …",
    "Exportiere …": "Exporting …", "Die KI ergänzt falsche Antworten …": "The AI is adding wrong answers …",
    "Die KI bereitet dein Quiz vor …": "The AI is preparing your quiz …",
    "Die KI bereitet dein Sprachquiz vor …": "The AI is preparing your language quiz …",
    "Die KI stellt die Wörter zusammen …": "The AI is collecting the words …",
    "Los geht's!": "Here we go!", "✔ Richtig!": "✔ Correct!", "✘ Leider nein.": "✘ Sorry, no.",
    "✘ Noch nicht ganz.": "✘ Not quite.", "⏰ Zeit abgelaufen!": "⏰ Time is up!",
    " Achte auf die genaue Schreibweise (Akzente, Sonderzeichen, Schriftzeichen).": " Mind the exact spelling (accents, special characters).",
    " (Andere Übersetzungen können auch stimmen.)": " (Other translations may be right too.)",
    "Der AI-Joker überlegt …": "The AI joker is thinking …", "Das Publikum stimmt ab …": "The audience is voting …",
    "Der Joker kann sich irren.": "The joker can be wrong.", "Auch das Publikum kann sich irren.": "The audience can be wrong too.",
    "Fantastisch!": "Fantastic!", "Gut gemacht, weiter so!": "Well done, keep it up!", "Gut zuhören!": "Listen closely!",
    "👂 Hör gut zu …": "👂 Listen closely …",
    "Keine Frage beantwortet, nichts gespeichert.": "No question answered, nothing saved.",
    "Bitte Sprache und Bereich wählen oder eingeben.": "Please choose or enter a language and a topic.",
    "Bitte zwei verschiedene Sprachen und einen Bereich wählen oder eingeben.": "Please choose two different languages and a topic.",
    "Hier erscheinen die Ergebnisse.": "Results appear here.",
    # painted texts
    "Runden": "Rounds", "Bestwert": "Best", "Serie": "Streak", "Punkte": "Points", "PUNKTE": "POINTS",
    "EURO (SPIEL)": "EURO (PLAY)", "Fragen": "Questions", "Restzeit": "Time left", "Verlauf in %": "Trend in %",
    "Dein Bestwert": "Your best", "Ø Gewinn": "Ø winnings", "Ø Punkte": "Ø points", "Letzte Runde": "Last round",
    "Trefferquote": "Hit rate", "Gewinn gesamt": "Total winnings", "Beste Runde": "Best round",
    "Familienrekord": "Family record", "🔊  Ton": "🔊  Sound", "Punkte gesamt": "Total points", "richtige Antworten": "correct answers", "gespielt": "played",
    "FORTSCHRITT IN PROZENT": "PROGRESS IN PERCENT", "Noch keine Ergebnisse.": "No results yet.",
    "AI-Joker": "AI joker", "Publikum": "Audience", "Schätzfrage": "Estimate question", "Frage tauschen": "Swap question", "Tauschen": "Swap", "Hinweis": "Hint",
    "Wähle 3 Joker": "Pick 3 jokers", "Wähle 4 Joker": "Pick 4 jokers",
    "Spezialedition bis 1.500.000 € (4 Joker)": "Special edition up to 1,500,000 € (4 jokers)",
    "Sicherheitsstufen": "Safe amounts", "Spiel starten": "Start game",
    "Bitte zwei verschiedene Sicherheitsstufen wählen.": "Please pick two different safe amounts.", "Joker wählen": "Pick jokers", "PUBLIKUMSJOKER (simuliert)": "AUDIENCE JOKER (simulated)",
    # tablet tab
    "Wissensquiz und Wer wird Millionär auf dem Tablet spielen. PC und Tablet müssen im selben Heimnetz sein. Fragt Windows beim ersten Start nach der Firewall, nur „Private Netzwerke“ erlauben.":
        "Play the knowledge quiz and the million ladder on a tablet. PC and tablet must be in the same home network. If Windows asks about the firewall at the first start, allow “Private networks” only.",
    "Port": "Port", "📱  Tablet-Zugang starten": "📱  Start tablet access",
    "■  Tablet-Zugang beenden": "■  Stop tablet access", "Keine Netzwerkadresse gefunden.": "No network address found.",
    "Tablet-Zugang läuft, bis du ihn beendest oder das Programm schließt.": "Tablet access runs until you stop it or close the program.",
    "Tablet-Zugang beendet.": "Tablet access stopped.",
}
EN.update({"Scherzfragen": "Riddles", "Sprachen der Welt": "World languages", "Scherzfragen & Rätsel": "Riddles & jokes",
           "Weitere Rätsel": "More riddles", "Alle Unterkategorien": "All subcategories", "Klassiker": "Classics",
           "Fangfragen": "Trick questions", "Wortspiele": "Word play", "Logik & Denkfallen": "Logic traps",
           "Tier-Scherzfragen": "Animal riddles", "Knifflige Alltagsfragen": "Tricky everyday questions",
           "Gemischte Scherzfragen": "Mixed riddles", "Rätsel": "Riddles", "Kinderrätsel": "Children's riddles",
           "Logikrätsel": "Logic puzzles", "Matherätsel": "Maths puzzles", "Teekesselchen": "Homonyms",
           "Sprachen & Länder": "Languages & countries", "Weitere Sprachquizze": "More language quizzes",
           "Alle Sprachfragen": "All language questions", "Mehrere auswählen": "Select several", "Auswahl leeren": "Clear selection", "Bitte mindestens einen Bereich antippen.": "Please tap at least one area.", "Amtssprachen": "Official languages", "Schriften": "Writing systems", "Sprecherzahlen": "Speaker numbers",
           "Noch keine Fragen in diesem Bereich.": "No questions in this area yet."})
EN.update({'Reisen und Tourismus': 'Travel and tourism', 'Business English (High Skill)': 'Business English (high skill)', 'Portugiesisch': 'Portuguese', 'Niederländisch': 'Dutch', 'Polnisch': 'Polish', 'Türkisch': 'Turkish', 'Griechisch': 'Greek', 'Russisch': 'Russian', 'Schwedisch': 'Swedish', 'Norwegisch': 'Norwegian', 'Dänisch': 'Danish', 'Finnisch': 'Finnish', 'Tschechisch': 'Czech', 'Ungarisch': 'Hungarian', 'Kroatisch': 'Croatian', 'Japanisch': 'Japanese', 'Arabisch': 'Arabic'})
EN.update({'Finanzen und Geld': 'Finance and money', 'Pharma': 'Pharma', 'Chemie': 'Chemistry', 'Gesetze': 'Laws', 'EU-Recht': 'EU law', 'Berge': 'Mountains', 'Alpen': 'Alps', 'Schulbildung': 'School education', 'Straßenverkehr Deutschland': 'Road rules Germany', 'Straßenverkehr Frankreich': 'Road rules France', 'Straßenverkehr Italien': 'Road rules Italy', 'Straßenverkehr Schweiz': 'Road rules Switzerland'})
EN.update({"Pop-Songs": "Pop songs", "Klassik": "Classical music", "Gesundheit und Fitness": "Health and fitness",
           "Gesamtzeit (+5 %)": "Total time (+5 %)"})
EN.update({"Flaggen": "Flags", "Redensarten": "Idioms", "Berühmte Zitate": "Famous quotes", "Zitate: Wann?": "Quotes: when?",
           "Schätzfragen": "Estimates", "Antwortart": "Answer type", "4 Antworten": "4 answers",
           "Zahl eingeben": "Type a number", "🧩  Quiz aus JSON importieren": "🧩  Import quiz from JSON",
           "🏳  Flaggenübersicht": "🏳  Flag overview", "Flaggenübersicht": "Flag overview",
           "Land oder Erdteil suchen …": "Search country or continent …",
           "⬇  Alle Flaggen speichern …": "⬇  Save all flags …", "Schätzen  ✔": "Guess  ✔",
           "Deine Schätzung als Zahl": "Your estimate as a number"})
EN[quiz_countries.SPORT_MENU] = "Sports ▸ group ▸ sport"
EN.update(quiz_countries.ENGLISH_GROUPS)
EN.update({de: en for sports in quiz_countries.SPORTS.values() for de, (en, _) in sports.items()})
EN[quiz_countries.MENU] = "Countries ▸ continent ▸ country"
EN.update(quiz_countries.ENGLISH_CONTINENTS)
EN.update({de: en for countries in quiz_countries.CONTINENTS.values() for de, (en, _) in countries.items()})

# German sentences with variable parts: {} in the same order on both sides.
TEMPLATES = (
    ("📚  Vorrat: {} DE · {} EN", "📚  Stock: {} DE · {} EN"),
    ("{}  ·  bereit{}", "{}  ·  ready{}"), ("{}  ·  Server nicht bereit{}", "{}  ·  server not ready{}"),
    ("{}  ·  Frage {} von {}  ·  Stufe {}", "{}  ·  Question {} of {}  ·  Level {}"),
    ("{}  ·  Frage {} von {}", "{}  ·  Question {} of {}"),
    ("{}  ·  {} von {}  ·  Stufe {}", "{}  ·  {} of {}  ·  Level {}"),
    ("🏁 {}: {} von {} richtig!  ·  Stufe {}", "🏁 {}: {} of {} correct!  ·  Level {}"),
    ("🏁 {}  {}: {} von {} richtig  ·  {} Punkte", "🏁 {}  {}: {} of {} correct  ·  {} points"),
    ("{} neue englische Fragen gespeichert. Quellen: {}", "{} new English questions saved. Sources: {}"),
    ("Englische Fragen werden geladen: {} bisher …", "Loading English questions: {} so far …"),
    ("The Trivia API: {} Fragen empfangen, {} neu …", "The Trivia API: {} questions received, {} new …"),
    ("Übersetzung: {} von {} bearbeitet, {} gespeichert …", "Translation: {} of {} processed, {} saved …"),
    ("{} Fragen übersetzt. Noch offen: {}. Bitte stichprobenartig prüfen.", "{} questions translated. Still open: {}. Please spot-check."),
    ("{} Fragen exportiert nach {}", "{} questions exported to {}"),
    ("Datei nicht lesbar: {}", "File not readable: {}"),
    ("{} Vokabeln aus „{}“ importiert ({}).", "{} words imported from “{}” ({})."),
    ("{} Fragen importiert, {} Zeilen ohne Frage oder Antwort{}", "{} questions imported, {} lines without question or answer{}"),
    ("{} Fragen importiert{}", "{} questions imported{}"),
    ("{}, {} weitere von der KI ergänzt. Falsche Antworten bitte kurz prüfen.", "{}, {} more completed by the AI. Please check the wrong answers."),
    ("Die KI ergänzt falsche Antworten: {} von {} …", "The AI is adding wrong answers: {} of {} …"),
    ("Nur {} von {} noch nicht gestellten Fragen im Vorrat ({}, {}). Andere Auswahl treffen oder die KI ergänzen lassen.",
     "Only {} of {} questions not yet asked in stock ({}, {}). Change the selection or let the AI add some."),
    ("Nur {} von {} passenden Einträgen im Vorrat. Andere Auswahl treffen oder die KI ergänzen lassen.",
     "Only {} of {} matching entries in stock. Change the selection or let the AI add some."),
    ("Keine offenen Fehler für {}. Super!", "No open mistakes for {}. Great!"),
    ("Prüfe, ob die KI {} kann …", "Checking whether the AI knows {} …"),
    ("„{}“ wird abgelehnt: Das Modell „{}“ beherrscht diese Sprache nicht sicher genug.",
     "“{}” is refused: the model “{}” does not know this language well enough."),
    ("Keine Stimme für {} gefunden, der Text wird angezeigt. Windows: Einstellungen → Zeit und Sprache → Sprache, die Sprache mit Sprachausgabe hinzufügen.",
     "No voice for {} found, the text is shown. Windows: Settings → Time & language → Language, add the language with speech."),
    ("Fragen werden übersetzt: {} von {} fertig …", "Translating questions: {} of {} done …"),
    ("Fragen werden geschrieben: {} von {} fertig …", "Writing questions: {} of {} done …"),
    ("Gegencheck: {} von {} fertig …", "Cross-check: {} of {} done …"),
    ("Ergebnis nicht gespeichert: {}", "Result not saved: {}"),
    ("Export nicht möglich (Datei noch in Excel geöffnet?): {}", "Export failed (file still open in Excel?): {}"),
    ("Exportiert: {}", "Exported: {}"),
    ("Port {} ist nicht frei: {}", "Port {} is not free: {}"),
    ("Am Tablet im Browser öffnen:\n{}\n\nPIN: {}", "Open in the tablet's browser:\n{}\n\nPIN: {}"),
    ("Fehler: {}", "Error: {}"),
    # specific patterns before "{} von {} richtig"
    ("{}× gestellt, {} von {}× richtig", "asked {}×, correct {} of {}×"),
    ("{}× gestellt", "asked {}×"),
    ("Bisher: {} Runden, {} von {} richtig", "So far: {} rounds, {} of {} correct"),
    ("{} von {} richtig", "{} of {} correct"),
)
_PATTERNS = [(re.compile("^" + "(.*?)".join(re.escape(p) for p in german.split("{}")) + "$", re.S), english)
             for german, english in TEMPLATES]


def load(folder):
    """Read the chosen language; English when nothing was chosen yet."""
    global _language, _file
    _file = Path(folder) / "quiz_data" / "language.txt"
    try:
        _language = "de" if _file.read_text(encoding="utf-8").strip() == "de" else "en"
    except OSError:
        _language = "en"


def language():
    return _language


def choose(code):
    global _language
    _language = code
    if _file:
        _file.parent.mkdir(exist_ok=True)
        _file.write_text(code, encoding="utf-8")


def t(text):
    """The text in the chosen language; unknown texts stay as they are."""
    if _language == "de" or not text:
        return text
    if text in EN:
        return EN[text]
    for pattern, english in _PATTERNS:
        found = pattern.match(text)
        if found:
            return english.format(*(t(part) for part in found.groups()))
    return text


class Label(QLabel):
    """A label that shows its German text in the chosen language."""
    source = ""

    def setText(self, text):
        self.source = text
        super().setText(t(text))

    def clear(self):
        self.source = ""
        super().clear()


class Combo(QComboBox):
    """Shows translated entries; currentText() and friends keep the German value."""

    def addItem(self, text):
        super().addItem(t(text), text)

    def addItems(self, texts):
        for text in texts:
            self.addItem(text)

    def insertItem(self, index, text):
        super().insertItem(index, t(text), text)

    def currentText(self):
        value = self.currentData()
        return value if value is not None else super().currentText()

    def findText(self, text):
        return self.findData(text)

    def setCurrentText(self, text):
        index = self.findData(text)
        if index >= 0:
            self.setCurrentIndex(index)

    def retranslate(self):
        for i in range(self.count()):
            self.setItemText(i, t(self.itemData(i)))


def _again(widget, key, current, put):
    """Translate one fixed text of a widget, remembering the German original."""
    source = widget.property(key)
    if not source or current not in (source, EN.get(source)):
        if current not in EN:
            return
        source = current
        widget.setProperty(key, source)
    put(t(source))


def retranslate(root, skip=()):
    """Bring all fixed texts below `root` into the chosen language."""
    for combo in root.findChildren(QComboBox):
        if isinstance(combo, Combo):
            combo.retranslate()
    for item in root.findChildren(QLabel):
        if isinstance(item, Label):
            QLabel.setText(item, t(item.source))
        else:
            _again(item, "german", item.text(), item.setText)
    for item in root.findChildren(QPushButton):
        if not isinstance(item, skip):
            _again(item, "german", item.text(), item.setText)
    for item in root.findChildren(QAction):
        _again(item, "german", item.text(), item.setText)
    for item in root.findChildren(QLineEdit):
        _again(item, "germanHint", item.placeholderText(), item.setPlaceholderText)
    for item in [*root.findChildren(QSpinBox), *root.findChildren(QDoubleSpinBox)]:
        _again(item, "germanZero", item.specialValueText(), item.setSpecialValueText)
    for bar in root.findChildren(QTabBar):
        for i in range(bar.count()):
            key = f"german{i}"
            _again(bar, key, bar.tabText(i), lambda text, b=bar, n=i: b.setTabText(n, text))
    for grid in root.findChildren(QTableWidget):
        for i in range(grid.columnCount()):
            head = grid.horizontalHeaderItem(i)
            source = head.data(256) or head.text()
            head.setData(256, source)
            head.setText(t(source))
