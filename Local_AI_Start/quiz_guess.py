"""Built-in questions of the area "Sprachen erraten", so that it works without the local model."""
import json
import random
import re

import quiz_data as data
import quiz_guess_more as more

AREA = "Sprachen erraten"
SOURCE = "Eingebaut: Sprachen erraten"

# The same sentences in every language, in this order: eight here, the rest in quiz_guess_more.
MEANINGS = (
    ("Wo ist der Bahnhof?", "Where is the train station?"),
    ("Ich hätte gern einen Kaffee, bitte.", "I would like a coffee, please."),
    ("Das Wetter ist heute sehr schön.", "The weather is very nice today."),
    ("Mein Bruder hat einen kleinen Hund.", "My brother has a small dog."),
    ("Wir gehen morgen auf den Markt.", "We are going to the market tomorrow."),
    ("Wie viel kostet dieses Buch?", "How much does this book cost?"),
    ("Sie liest im Garten.", "She is reading in the garden."),
    ("Vielen Dank für deine Hilfe.", "Thank you very much for your help."),
)

# name: (English name, family, hint German, hint English, sentences)
LANGUAGES = {
    "Französisch": ("French", "west", "„ç“, „è“ und Wörter wie „le“, „est“", "“ç”, “è” and words like “le”, “est”", (
        "Où est la gare ?", "Je voudrais un café, s’il vous plaît.", "Il fait très beau aujourd’hui.",
        "Mon frère a un petit chien.", "Demain, nous allons au marché.", "Combien coûte ce livre ?",
        "Elle lit dans le jardin.", "Merci beaucoup pour ton aide.")),
    "Spanisch": ("Spanish", "west", "„¿“, „ñ“ und Wörter wie „el“, „muy“", "“¿”, “ñ” and words like “el”, “muy”", (
        "¿Dónde está la estación de tren?", "Quisiera un café, por favor.", "Hoy hace muy buen tiempo.",
        "Mi hermano tiene un perro pequeño.", "Mañana vamos al mercado.", "¿Cuánto cuesta este libro?",
        "Ella lee en el jardín.", "Muchas gracias por tu ayuda.")),
    "Italienisch": ("Italian", "west", "Wörter enden meist auf Vokal, „è“, „gli“",
                    "words mostly end in a vowel, “è”, “gli”", (
        "Dov’è la stazione?", "Vorrei un caffè, per favore.", "Oggi il tempo è molto bello.",
        "Mio fratello ha un cane piccolo.", "Domani andiamo al mercato.", "Quanto costa questo libro?",
        "Lei legge in giardino.", "Grazie mille per il tuo aiuto.")),
    "Portugiesisch": ("Portuguese", "west", "„ã“, „ão“ und „ç“", "“ã”, “ão” and “ç”", (
        "Onde fica a estação de comboios?", "Queria um café, por favor.", "Hoje o tempo está muito bom.",
        "O meu irmão tem um cão pequeno.", "Amanhã vamos ao mercado.", "Quanto custa este livro?",
        "Ela está a ler no jardim.", "Muito obrigado pela tua ajuda.")),
    "Rumänisch": ("Romanian", "west", "„ă“, „ș“ und „ț“", "“ă”, “ș” and “ț”", (
        "Unde este gara?", "Aș dori o cafea, vă rog.", "Vremea este foarte frumoasă astăzi.",
        "Fratele meu are un câine mic.", "Mâine mergem la piață.", "Cât costă această carte?",
        "Ea citește în grădină.", "Mulțumesc mult pentru ajutorul tău.")),
    "Niederländisch": ("Dutch", "north", "„ij“, „oe“ und doppelte Vokale", "“ij”, “oe” and double vowels", (
        "Waar is het station?", "Ik wil graag een kopje koffie, alstublieft.", "Het weer is vandaag erg mooi.",
        "Mijn broer heeft een kleine hond.", "Morgen gaan we naar de markt.", "Hoeveel kost dit boek?",
        "Zij leest in de tuin.", "Heel erg bedankt voor je hulp.")),
    "Schwedisch": ("Swedish", "north", "„ä“, „ö“, „å“ und „och“", "“ä”, “ö”, “å” and “och”", (
        "Var ligger järnvägsstationen?", "Jag skulle vilja ha en kaffe, tack.", "Vädret är jättefint i dag.",
        "Min bror har en liten hund.", "Vi ska gå till torget i morgon.", "Hur mycket kostar den här boken?",
        "Hon läser i trädgården.", "Tack så mycket för hjälpen.")),
    "Norwegisch": ("Norwegian", "north", "„ø“, „å“ und Formen wie „jeg“, „ikke“, „veldig“",
                   "“ø”, “å” and words like “jeg”, “veldig”", (
        "Hvor er jernbanestasjonen?", "Jeg vil gjerne ha en kaffe, takk.", "Været er veldig fint i dag.",
        "Broren min har en liten hund.", "Vi skal på markedet i morgen.", "Hvor mye koster denne boken?",
        "Hun leser i hagen.", "Tusen takk for hjelpen.")),
    "Dänisch": ("Danish", "north", "„ø“, „æ“ und weiche Formen wie „gerne“, „haven“",
                "“ø”, “æ” and soft forms like “gerne”, “haven”", (
        "Hvor ligger banegården?", "Jeg vil gerne have en kop kaffe, tak.", "Vejret er meget dejligt i dag.",
        "Min bror har en lille hund.", "Vi skal på torvet i morgen.", "Hvor meget koster den her bog?",
        "Hun læser i haven.", "Mange tak for hjælpen.")),
    "Finnisch": ("Finnish", "other", "lange Wörter mit doppelten Buchstaben und „ä“",
                 "long words with double letters and “ä”", (
        "Missä rautatieasema on?", "Haluaisin kahvin, kiitos.", "Tänään on todella kaunis sää.",
        "Veljelläni on pieni koira.", "Menemme huomenna torille.", "Paljonko tämä kirja maksaa?",
        "Hän lukee puutarhassa.", "Paljon kiitoksia avustasi.")),
    "Ungarisch": ("Hungarian", "other", "„ő“, „ű“, „sz“ und „gy“", "“ő”, “ű”, “sz” and “gy”", (
        "Hol van a vasútállomás?", "Kérek szépen egy kávét.", "Ma nagyon szép az idő.",
        "A bátyámnak van egy kis kutyája.", "Holnap a piacra megyünk.", "Mennyibe kerül ez a könyv?",
        "A kertben olvas.", "Nagyon köszönöm a segítségedet.")),
    "Polnisch": ("Polish", "slav", "„ł“, „ż“, „ą“ und „sz“", "“ł”, “ż”, “ą” and “sz”", (
        "Gdzie jest dworzec kolejowy?", "Poproszę kawę.", "Dzisiaj jest bardzo ładna pogoda.",
        "Mój brat ma małego psa.", "Jutro idziemy na targ.", "Ile kosztuje ta książka?",
        "Ona czyta w ogrodzie.", "Dziękuję bardzo za pomoc.")),
    "Tschechisch": ("Czech", "slav", "„ř“, „ě“ und „ů“", "“ř”, “ě” and “ů”", (
        "Kde je nádraží?", "Dal bych si kávu, prosím.", "Dnes je velmi hezké počasí.",
        "Můj bratr má malého psa.", "Zítra půjdeme na trh.", "Kolik stojí tato kniha?",
        "Ona čte na zahradě.", "Moc děkuji za tvou pomoc.")),
    "Kroatisch": ("Croatian", "slav", "„č“, „ć“, „đ“ und „je“", "“č”, “ć”, “đ” and “je”", (
        "Gdje je željeznički kolodvor?", "Htio bih kavu, molim.", "Vrijeme je danas vrlo lijepo.",
        "Moj brat ima malog psa.", "Sutra idemo na tržnicu.", "Koliko košta ova knjiga?",
        "Ona čita u vrtu.", "Hvala ti puno na pomoći.")),
    "Russisch": ("Russian", "script", "kyrillische Schrift mit „ы“ und „э“", "Cyrillic script with “ы” and “э”", (
        "Где находится вокзал?", "Мне, пожалуйста, кофе.", "Сегодня очень хорошая погода.",
        "У моего брата есть маленькая собака.", "Завтра мы идём на рынок.", "Сколько стоит эта книга?",
        "Она читает в саду.", "Большое спасибо за твою помощь.")),
    "Griechisch": ("Greek", "script", "griechisches Alphabet", "the Greek alphabet", (
        "Πού είναι ο σιδηροδρομικός σταθμός;", "Θα ήθελα έναν καφέ, παρακαλώ.", "Ο καιρός είναι πολύ ωραίος σήμερα.",
        "Ο αδερφός μου έχει ένα μικρό σκύλο.", "Αύριο πάμε στην αγορά.", "Πόσο κοστίζει αυτό το βιβλίο;",
        "Εκείνη διαβάζει στον κήπο.", "Ευχαριστώ πολύ για τη βοήθειά σου.")),
    "Türkisch": ("Turkish", "other", "„ğ“, „ş“ und das „ı“ ohne Punkt", "“ğ”, “ş” and the dotless “ı”", (
        "Tren istasyonu nerede?", "Bir kahve istiyorum, lütfen.", "Bugün hava çok güzel.",
        "Kardeşimin küçük bir köpeği var.", "Yarın pazara gidiyoruz.", "Bu kitap ne kadar?",
        "O bahçede kitap okuyor.", "Yardımın için çok teşekkür ederim.")),
    "Japanisch": ("Japanese", "script", "Silbenzeichen Hiragana zwischen chinesischen Zeichen",
                  "hiragana between Chinese characters", (
        "駅はどこですか。", "コーヒーをください。", "今日はとてもいい天気です。", "兄は小さい犬を飼っています。",
        "明日、市場へ行きます。", "この本はいくらですか。", "彼女は庭で本を読んでいます。", "手伝ってくれて本当にありがとう。")),
    "Mandarin": ("Mandarin Chinese", "script", "nur chinesische Zeichen, kein Hiragana",
                 "Chinese characters only, no hiragana", (
        "火车站在哪里？", "请给我一杯咖啡。", "今天天气很好。", "我哥哥有一只小狗。",
        "我们明天去市场。", "这本书多少钱？", "她在花园里看书。", "非常感谢你的帮助。")),
    "Arabisch": ("Arabic", "script", "arabische Schrift, von rechts nach links", "Arabic script, right to left", (
        "أين محطة القطار؟", "أريد قهوة من فضلك.", "الطقس جميل جدا اليوم.", "أخي عنده كلب صغير.",
        "سنذهب إلى السوق غدا.", "كم سعر هذا الكتاب؟", "هي تقرأ في الحديقة.", "شكرا جزيلا على مساعدتك.")),
}


# Extend the table to all meanings and add the further languages.
for _name, _block in more.LANGUAGES.items():
    _entry = LANGUAGES[_name]
    LANGUAGES[_name] = (*_entry[:4], (*_entry[4], *_block.split("\n")))
for _name, (*_info, _block) in more.NEW_LANGUAGES.items():
    LANGUAGES[_name] = (*_info, tuple(_block.split("\n")))
MEANINGS = (*MEANINGS, *more.MEANINGS)


def add(db):
    """Put the built-in questions into the bank, in German and English with the same number."""
    if db.execute("SELECT COUNT(*) FROM questions WHERE source = ?", (SOURCE,)).fetchone()[0] \
            >= 2 * len(LANGUAGES) * len(MEANINGS):
        return
    for name, (english, family, hint_de, hint_en, sentences) in LANGUAGES.items():
        for index, sentence in enumerate(sentences):
            pick = random.Random(f"{name}{index}")            # the same wrong answers on every computer
            near = [n for n, v in LANGUAGES.items() if n != name and v[1] == family]
            if name in ("Norwegisch", "Dänisch"):             # too close to offer one against the other
                near = [n for n in near if n not in ("Norwegisch", "Dänisch")]
            rest = [n for n in LANGUAGES if n != name and n not in near
                    and not {name, n} <= {"Norwegisch", "Dänisch"}]
            wrong = pick.sample(near, min(2, len(near)))
            wrong += pick.sample(rest, 3 - len(wrong))
            texts = (("Deutsch", f"Welche Sprache ist das? „{sentence}“", name, wrong,
                      f"Auf Deutsch: „{MEANINGS[index][0]}“ Erkennbar an: {hint_de}."),
                     ("Englisch", f"Which language is this? “{sentence}”", english, [LANGUAGES[w][0] for w in wrong],
                      f"In English: “{MEANINGS[index][1]}” Clue: {hint_en}."))
            uid = None
            for language, question, answer, others, explanation in texts:
                db.execute("INSERT OR IGNORE INTO questions (language,area,level,question,answer,wrong,explanation,"
                           "source,uid) VALUES (?,?,?,?,?,?,?,?,?)",
                           (language, AREA, data.LEVELS[1], question, answer,
                            json.dumps(others, ensure_ascii=False), explanation, SOURCE, uid))
                uid = db.execute("SELECT uid FROM questions WHERE language = ? AND question = ?",
                                 (language, question)).fetchone()[0]
