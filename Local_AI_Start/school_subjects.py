"""Default subjects, learning areas and topics for grade 9 (Gymnasium, Baden-Württemberg, G8).

These are suggestions, not the official curriculum text. Users add their own entries in the window.
"""

SUBJECTS = {
    "Deutsch": {"Erörterung": ["Lineare Erörterung", "Dialektische Erörterung"],
                "Literatur": ["Kurzgeschichte", "Gedichtanalyse", "Drama", "Roman"],
                "Sachtexte": ["Sachtextanalyse", "Rhetorische Mittel"],
                "Sprache": ["Grammatik", "Zeichensetzung", "Rechtschreibung"]},
    "Englisch": {"Grammar": ["If-clauses", "Passive voice", "Reported speech", "Tenses"],
                 "Vocabulary": ["School and work", "Media", "Environment"],
                 "Writing": ["Comment", "Summary", "Formal letter"],
                 "Cultural studies": ["USA", "United Kingdom"]},
    "Französisch": {"Grammaire": ["Subjonctif", "Passé composé et imparfait", "Les pronoms", "Le conditionnel"],
                    "Vocabulaire": ["L'école", "Les médias", "Les loisirs"],
                    "Rédaction": ["Lettre", "Résumé"],
                    "Civilisation": ["La France", "La francophonie"]},
    "Mathematik": {"Algebra": ["Potenzen und Wurzeln", "Quadratische Gleichungen", "Binomische Formeln"],
                   "Funktionen": ["Quadratische Funktionen", "Potenzfunktionen"],
                   "Geometrie": ["Satz des Pythagoras", "Strahlensätze und Ähnlichkeit", "Trigonometrie",
                                 "Körperberechnung"],
                   "Stochastik": ["Baumdiagramme", "Wahrscheinlichkeit"]},
    "Physik": {"Mechanik": ["Kräfte", "Bewegungen", "Druck"],
               "Energie": ["Energieformen und Erhaltung", "Wirkungsgrad und Leistung"],
               "Elektrizitätslehre": ["Stromstärke und Spannung", "Widerstand", "Schaltungen"],
               "Wärmelehre": ["Temperatur und Wärme"]},
    "Chemie": {"Atombau": ["Atommodelle", "Periodensystem"],
               "Bindungen": ["Ionenbindung", "Elektronenpaarbindung", "Metallbindung"],
               "Reaktionen": ["Redoxreaktionen", "Säuren und Basen", "Stoffmenge und Mol"]},
    "Biologie": {"Mensch": ["Immunsystem", "Hormone", "Nervensystem"],
                 "Genetik": ["Zellteilung", "Vererbung"],
                 "Ökologie": ["Ökosysteme", "Nachhaltigkeit"]},
    "NwT": {"Energie und Mobilität": ["Energiewandler", "Antriebe"],
            "Stoffe und Produkte": ["Werkstoffe", "Produktentwicklung"],
            "Informationsaufnahme und -verarbeitung": ["Sensoren", "Messen und Steuern", "Mikrocontroller"]},
    "IMP": {"Informatik": ["Daten und Codierung", "Algorithmen", "Rechnernetze", "Kryptologie"],
            "Mathematik": ["Logik", "Graphen"],
            "Physik": ["Optik", "Astronomie"]},
    "Geschichte": {"19. Jahrhundert": ["Industrialisierung", "Imperialismus"],
                   "20. Jahrhundert": ["Erster Weltkrieg", "Weimarer Republik", "Nationalsozialismus"]},
    "Geographie": {"Klima": ["Klimazonen", "Klimawandel"], "Wirtschaftsräume": ["Globalisierung", "Ressourcen"]},
    "Gemeinschaftskunde": {"Politik": ["Demokratie und Wahlen", "Europäische Union"],
                           "Recht": ["Rechtsstaat", "Jugendstrafrecht"]},
    "WBS": {"Wirtschaft": ["Verbraucher", "Unternehmen", "Markt und Preis"],
            "Berufsorientierung": ["Praktikum", "Bewerbung"]},
    "Religion/Ethik": {"Werte": ["Verantwortung", "Gerechtigkeit"], "Religionen": ["Weltreligionen"]},
    "Musik": {"Theorie": ["Notenlehre", "Intervalle und Akkorde"], "Geschichte": ["Epochen der Musik"]},
    "Kunst": {"Kunstgeschichte": ["Epochen", "Bildbeschreibung"], "Gestaltung": ["Perspektive", "Farbenlehre"]},
    "Sport": {"Theorie": ["Trainingslehre", "Regelkunde", "Gesundheit"]},
}

# Subjects whose questions are asked in the foreign language.
LANGUAGES = {"Englisch": "Englisch", "Französisch": "Französisch"}
