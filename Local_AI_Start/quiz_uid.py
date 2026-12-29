"""One number per question that all its languages share. No Qt imports here.

A new question gets its row id as number; a translation is stored with the number of its original.
"What has been asked" is kept per number (table seen_uid), so it counts in every language.
"""
import gzip
import json
import re
from pathlib import Path

import quiz_countries
import quiz_data as data

BAND = 80          # a translation is never further than this from its expected place


def upgrade(db):
    """Bring the database up to date; safe to run at every start."""
    if "uid" not in [c[1] for c in db.execute("PRAGMA table_info(questions)")]:
        db.execute("ALTER TABLE questions ADD COLUMN uid INTEGER")
    db.execute("CREATE TABLE IF NOT EXISTS topics (topic TEXT NOT NULL, uid INTEGER NOT NULL, "
               "PRIMARY KEY (topic, uid))")
    db.execute("CREATE INDEX IF NOT EXISTS questions_uid ON questions (uid, language)")
    db.execute("CREATE TRIGGER IF NOT EXISTS questions_number AFTER INSERT ON questions WHEN NEW.uid IS NULL "
               "BEGIN UPDATE questions SET uid = NEW.id WHERE id = NEW.id; END")
    db.execute("UPDATE questions SET uid = id WHERE uid IS NULL")
    _move_seen(db)
    if db.execute("PRAGMA user_version").fetchone()[0] < 1:
        _link_translations(db)
        _merge_copies(db)
        db.execute("PRAGMA user_version = 1")
    tag_topics(db)


# words in an English question that show its topic; the lists of the sources are in quiz_themen.json.gz
WORDS = {
    "Pop-Songs": r"songs?|singer|pop star|hit single|no\. 1 hit|billboard|album|boy ?band|eurovision",
    "Klassik": r"composer|symphony|operas?|concerto|sonata|classical music|mozart|beethoven|johann sebastian bach|"
               r"vivaldi|tchaikovsky|chopin|verdi|wagner|haydn|schubert|brahms",
    "Gesundheit und Fitness": r"health|healthy|fitness|exercise|workout|diet|vitamins?|nutrition|muscles?|yoga|pilates|calories?|"
               r"disease|illness|disorder|syndrome|infection|virus|cancer|diabetes|fever|symptoms?|phobia|"
                   r"epidemic|pandemic|deficiency",
    "Finanzen und Geld": r"money|currency|bank|banking|stock market|stock exchange|shares?|inflation|interest rate|"
                         r"investment|investor|tax|taxes|coins?|banknotes?|euro|dollar|accounting",
    "Pharma": r"pharma\w*|medicines?|medications?|drugs? used|antibiotics?|vaccines?|aspirin|penicillin|insulin|"
              r"painkillers?|prescription",
    "Chemie": r"chemical|chemistry|chemist|periodic table|atomic number|molecules?|compound|acid|chemical element|"
              r"element with the symbol",
    "Gesetze": r"laws?|legal|illegal|court|judge|constitution|amendment|lawsuit|statute",
    "EU-Recht": r"european union|european parliament|european commission|schengen|eurozone|maastricht|"
                r"treaty of lisbon|gdpr",
    "Berge": r"mountains?|mount [A-Z]\w+|volcano\w*|summit|himalayas?|andes|rocky mountains",
    "Alpen": r"alps|alpine|matterhorn|mont blanc|zugspitze|eiger|jungfrau|dolomites|grossglockner|brenner pass",
    "Schulbildung": r"school subject|in schools?|education|university|universities|grammar|pupils?",
    "Politik": r"president|prime minister|parliament|election|elected|political|politician|government|senator|"
               r"congress|chancellor|democrat|republican party|european union|united nations|referendum|monarchy",
    "Biologie": r"dna|chromosome|organism|photosynthesis|enzyme|protein|bacteri\w+|vitamin|hormone|human body|"
                r"organ in|bone in|mammal|reptile|amphibian|species|blood cells?|neuron",
    "Reisen und Tourismus": r"airport|airline|tourists?|tourism|landmark|cruise|hotel|passport|railway station|holiday resort|"
              r"backpack\w*|visitors? to",
    "Mode": r"fashion|designer label|fashion designer|clothing|garment|dress|skirt|jeans|shoes?|handbags?|fabric|"
            r"textile|couture|gucci|chanel|prada|versace|dior|armani|louis vuitton|zara|h&m|catwalk|supermodel",
    "Essen und Trinken": r"dish|cuisine|cheese|wine|beer|cocktail|fruit|vegetable|spice|recipe|dessert|bread|sauce",
    "Wirtschaft": r"company|ceo|stock exchange|stock market|currency|economy|economic|bank of|brand|retailer",
    "Videospiele": r"video ?games?|nintendo|playstation|xbox|minecraft|pokémon",
    "Religion und Mythen": r"god of|goddess|bible|biblical|mythology|church|pope|saint|quran|buddh\w+|hindu\w*",
}
SOURCE_LISTS = Path(__file__).resolve().parent / "quiz_themen.json.gz"


def tag_topics(db):
    """Give new English questions their extra topics; the number carries them into every language."""
    db.execute("CREATE TABLE IF NOT EXISTS topics_done (last INTEGER NOT NULL)")
    row = db.execute("SELECT MAX(last) FROM topics_done").fetchone()
    done = row[0] or 0
    rows = db.execute("SELECT id, uid, question FROM questions WHERE language = 'Englisch' AND id > ?",
                      (done,)).fetchall()
    if not rows:
        return
    try:
        with gzip.open(SOURCE_LISTS, "rt", encoding="utf-8") as file:
            listed = {topic: set(keys) for topic, keys in json.load(file).items()}
    except (OSError, ValueError):
        listed = {}
    if "Reisen" in listed:
        listed["Reisen und Tourismus"] = listed.pop("Reisen")
    patterns = {topic: re.compile(rf"\b(?:{words})\b", re.I) for topic, words in WORDS.items()}
    patterns.update({area: re.compile(rf"(?<!\w)(?:{words})(?!\w)",                      # sports are not proper names
                                      re.I if area.startswith(quiz_countries.SPORT_PREFIX) else 0)
                     for area, words in quiz_countries.patterns().items()})
    found = []
    for _, uid, question in rows:
        key = data.text_key(question)
        topics = {t for t, keys in listed.items() if key in keys}
        topics |= {t for t, pattern in patterns.items() if pattern.search(question)}
        found += [(t, uid) for t in topics]
    db.executemany("INSERT OR IGNORE INTO topics (topic, uid) VALUES (?,?)", found)
    db.execute("DELETE FROM topics_done")
    db.execute("INSERT INTO topics_done (last) VALUES (?)", (max(r[0] for r in rows),))


def add_business(db, folder):
    """The two highest stages of the Business English list as knowledge questions, in both languages."""
    import quiz_vocab
    try:
        rows = quiz_vocab._business_rows(folder)
    except (OSError, ValueError, KeyError):
        return
    first = lambda row, column: row[column].split(" / ")[0].strip()
    high = [r for r in rows if r["Stufe"] in ("Besserwisser", "Unmöglich")]
    texts = (("Deutsch", "Englisch", "Was heißt „{}“ auf Deutsch?"),
             ("Englisch", "Deutsch", "What is the English for “{}”?"))
    for row in high:
        near = [r for r in high if r is not row and r["Art"] == row["Art"] and r["Bereich"] == row["Bereich"]]
        uid = None
        for language, asked, question in texts:
            answer = first(row, language)
            wrong = list(dict.fromkeys(first(r, language) for r in near if first(r, language) != answer))
            wrong.sort(key=lambda w: (abs(len(w) - len(answer)), w))
            if len(wrong) < 3:
                continue
            text = question.format(first(row, asked))
            db.execute("INSERT OR IGNORE INTO questions (language,area,level,question,answer,wrong,explanation,"
                       "source,uid) VALUES (?,?,?,?,?,?,?,?,?)",
                       (language, data.BUSINESS_AREA, row["Stufe"], text, answer,
                        json.dumps(wrong[:3], ensure_ascii=False), f'{row["Englisch"]} = {row["Deutsch"]}',
                        "Business English", uid))
            uid = db.execute("SELECT uid FROM questions WHERE language = ? AND question = ?",
                             (language, text)).fetchone()[0]


def merge(db, keep, drop):
    """Two numbers turn out to be one question."""
    if keep == drop:
        return
    db.execute("UPDATE questions SET uid = ? WHERE uid = ?", (keep, drop))
    db.execute("UPDATE OR IGNORE topics SET uid = ? WHERE uid = ?", (keep, drop))
    db.execute("DELETE FROM topics WHERE uid = ?", (drop,))
    db.execute('INSERT INTO seen_uid (player, uid, times, answered, "right") '
               'SELECT player, ?, times, answered, "right" FROM seen_uid WHERE uid = ? '
               "ON CONFLICT (player, uid) DO UPDATE SET times = times + excluded.times, "
               'answered = answered + excluded.answered, "right" = "right" + excluded."right"', (keep, drop))
    db.execute("DELETE FROM seen_uid WHERE uid = ?", (drop,))


def _move_seen(db):
    """The old history was kept per language row; take it over by number."""
    db.execute('INSERT INTO seen_uid (player, uid, times, answered, "right") '
               'SELECT s.player, q.uid, SUM(s.times), SUM(s.answered), SUM(s."right") '
               "FROM seen s JOIN questions q ON q.id = s.question_id WHERE true GROUP BY s.player, q.uid "
               "ON CONFLICT (player, uid) DO UPDATE SET times = times + excluded.times, "
               'answered = answered + excluded.answered, "right" = "right" + excluded."right"')
    db.execute("DELETE FROM seen")


def _merge_copies(db):
    """The same question with the same answer from two sources is one question."""
    first = {}
    for number, language, question, answer in db.execute(
            "SELECT id, language, question, answer FROM questions ORDER BY id").fetchall():
        key = (language, data.text_key(question), data.text_key(answer))
        if key not in first:
            first[key] = number
            continue
        uids = dict(db.execute("SELECT id, uid FROM questions WHERE id IN (?,?)", (first[key], number)).fetchall())
        merge(db, uids[first[key]], uids[number])


def _marks(row):
    """What a translation usually keeps: numbers and names."""
    text = " ".join([row[3], row[4], *json.loads(row[5])])
    digits = {re.sub(r"\D", "", n) for n in re.findall(r"\d[\d.,]*", text)}
    return digits | {w.casefold() for w in re.findall(r"\b[A-ZÄÖÜ]\w{2,}", text)}


def _likeness(english, german):
    if english[1:3] != german[1:3] or len(json.loads(english[5])) != len(json.loads(german[5])):
        return None                                     # area, stage and number of answers are copied
    a, b = english[6], german[6]
    return 0.2 + len(a & b) / max(1, len(a | b))


def _align(english, german):
    """Pairs of the best order-keeping match; both lists are in the order of translation."""
    n, m = len(english), len(german)
    best, back = {(0, 0): 0.0}, {}
    for i in range(n + 1):
        for j in range(max(0, i - BAND), min(m, i + BAND) + 1):
            here = best.get((i, j))
            if here is None:
                continue
            steps = [(i + 1, j, 0.0), (i, j + 1, 0.0)]
            if i < n and j < m:
                score = _likeness(english[i], german[j])
                if score is not None:
                    steps.append((i + 1, j + 1, score))
            for a, b, score in steps:
                if a <= n and b <= m and here + score > best.get((a, b), -1.0):
                    best[a, b], back[a, b] = here + score, (i, j)
    pairs, at = [], max((k for k in best if k[1] == m), key=best.get)
    while at in back:
        i, j = back[at]
        if at == (i + 1, j + 1):
            pairs.append((english[i], german[j]))
        at = i, j
    return pairs[::-1]


def _link_translations(db):
    """Translations made before there were numbers: find the original of each."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'translated'").fetchone():
        return
    columns = "q.id, q.area, q.level, q.question, q.answer, q.wrong"
    bases = [r[0] for r in db.execute("SELECT DISTINCT source FROM questions WHERE language = 'Englisch'")]
    for base in bases:
        english = db.execute(f"SELECT {columns} FROM questions q JOIN translated t ON t.question_id = q.id "
                             "WHERE q.source = ? ORDER BY q.id", (base,)).fetchall()
        for suffix in (", übersetzt von Claude", ", übersetzt von der KI"):
            german = db.execute(f"SELECT {columns} FROM questions q WHERE q.language = 'Deutsch' AND q.source = ? "
                                "ORDER BY q.id", (base + suffix,)).fetchall()
            if english and german:
                found = _align([(*r, _marks(r)) for r in english], [(*r, _marks(r)) for r in german])
                for original, translation in found:
                    a, b = (db.execute("SELECT uid FROM questions WHERE id = ?", (x[0],)).fetchone()[0]
                            for x in (original, translation))
                    merge(db, a, b)
