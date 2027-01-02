"""Further sayings of the quiz area "Redensarten", written by Claude, originals not checked by native speakers.

A line is: country|saying in German (literal)|meaning in German|original wording. They exist in German only.
"""

# countries that quiz_sayings_data does not have: German name -> (English name, group for wrong answers)
COUNTRIES = {
    "Belgien": [
        "Belgium",
        "benelux"
    ],
    "Chile": [
        "Chile",
        "latin"
    ],
    "Estland": [
        "Estonia",
        "baltic"
    ],
    "Lettland": [
        "Latvia",
        "baltic"
    ],
    "Litauen": [
        "Lithuania",
        "baltic"
    ],
    "Slowakei": [
        "Slovakia",
        "slavic-west"
    ],
    "Slowenien": [
        "Slovenia",
        "slavic-south"
    ],
    "Georgien": [
        "Georgia",
        "caucasus"
    ],
    "Saudi-Arabien": [
        "Saudi Arabia",
        "arab"
    ],
    "Pakistan": [
        "Pakistan",
        "south-asia"
    ],
    "Malaysia": [
        "Malaysia",
        "malay"
    ],
    "Kenia": [
        "Kenya",
        "africa-east"
    ]
}

DATA = """
Australien|Sie wird richtig sein.|Das wird schon schiefgehen.|She'll be right.
Irland|Zwei verkürzen den Weg.|Geteilter Weg ist halber Weg.|Giorraíonn beirt bóthar.
Frankreich|Die Kakerlake haben.|Trübsal blasen.|Avoir le cafard.
Belgien|Es drascht.|Es schüttet.|Il drache.
Spanien|In den Wolken sein.|Mit den Gedanken woanders sein.|Estar en las nubes.
Mexiko|Lust hineinwerfen.|Sich ins Zeug legen.|Echarle ganas.
Kolumbien|Papaya geben.|Sich zur Zielscheibe machen.|Dar papaya.
Chile|Fängst du es?|Kapiert?|¿Cachai?
Dänemark|Es ist keine Kuh auf dem Eis.|Alles im grünen Bereich.|Der er ingen ko på isen.
Norwegen|Mitten in der Zielscheibe sein.|Ins Schwarze treffen.|Å være midt i blinken.
Finnland|Niemand ist bei der Geburt Schmied.|Es ist noch kein Meister vom Himmel gefallen.|Ei kukaan ole seppä syntyessään.
Estland|Neunmal messen, einmal schneiden.|Erst wägen, dann wagen.|Üheksa korda mõõda, üks kord lõika.
Lettland|Entchen blasen.|Jemandem einen Bären aufbinden.|Pūst pīlītes.
Litauen|Nudeln an die Ohren hängen.|Jemandem einen Bären aufbinden.|Kabinti makaronus ant ausų.
Slowakei|Aus der Mücke einen Esel machen.|Aus einer Mücke einen Elefanten machen.|Robiť z komára somára.
Ungarn|Der Zaun ist nicht aus Wurst geflochten.|Anderswo wird auch nur mit Wasser gekocht.|Nincs kolbászból fonva a kerítés.
Slowenien|Versprechen macht Schuld.|Versprochen ist versprochen.|Obljuba dela dolg.
Kroatien|Katzenhusten.|Ein Kinderspiel.|Mačji kašalj.
Serbien|Ihm ist die Axt in den Honig gefallen.|Schwein haben.|Пала му секира у мед.
Rumänien|Die Minze reiben.|Däumchen drehen.|A freca menta.
Bulgarien|Er hat mich samt den Lumpen aufgefressen.|Jemanden zur Schnecke machen.|Изяде ме с парцалите.
Griechenland|Ich habe die Welt gegessen.|Ich habe Himmel und Hölle in Bewegung gesetzt.|Έφαγα τον κόσμο.
Türkei|Tropfen für Tropfen entsteht ein See.|Kleinvieh macht auch Mist.|Damlaya damlaya göl olur.
Georgien|Eine Schwalbe bringt den Frühling nicht.|Eine Schwalbe macht noch keinen Sommer.|ერთი მერცხალი გაზაფხულს ვერ მოიყვანს.
Israel|Schade um die Zeit.|Der absolute Wahnsinn!|חבל על הזמן
Ägypten|In der Aprikosenzeit.|Am Sankt-Nimmerleins-Tag.|في المشمش
Saudi-Arabien|Geduld ist der Schlüssel zur Erlösung.|Geduld bringt Rosen.|الصبر مفتاح الفرج
Marokko|Die sich beeilt haben, sind gestorben.|In der Ruhe liegt die Kraft.|اللي زربو ماتو
Pakistan|Ein Kreuzkümmelkorn im Maul des Kamels.|Ein Tropfen auf den heißen Stein.|اونٹ کے منہ میں زیرہ
Südkorea|Kalten Brei essen.|Ein Klacks.|식은 죽 먹기
Indonesien|Gummizeit.|Es mit der Pünktlichkeit nicht so genau nehmen.|Jam karet.
Malaysia|Wie ein Frosch unter der Kokosschale.|Nicht über den Tellerrand schauen.|Seperti katak di bawah tempurung.
Philippinen|Hau es in den Stein.|Darauf kannst du Gift nehmen.|Itaga mo sa bato.
Kenia|Eile, Eile hat keinen Segen.|Eile mit Weile.|Haraka haraka haina baraka.
Südafrika|Ein Bauer macht einen Plan.|Not macht erfinderisch.|'n Boer maak 'n plan.
"""
