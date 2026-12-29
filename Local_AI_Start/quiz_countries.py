"""Continents and countries of the knowledge quiz. No Qt imports here.

German name -> (English name, further English words that point to the country).
The area of a round is "Land: <country or continent>".
"""
PREFIX = "Land: "
MENU = "Länder ▸ Kontinent ▸ Land"
CONTINENTS = {
    "Europa": {
        "Albanien": ("Albania", ['Albanian', 'Tirana']),
        "Andorra": ("Andorra", ['Andorran']),
        "Belarus": ("Belarus", ['Belarusian', 'Minsk']),
        "Belgien": ("Belgium", ['Belgian', 'Brussels']),
        "Bosnien und Herzegowina": ("Bosnia and Herzegovina", ['Bosnia', 'Bosnian', 'Sarajevo']),
        "Bulgarien": ("Bulgaria", ['Bulgarian', 'Sofia is the capital']),
        "Dänemark": ("Denmark", ['Danish', 'Copenhagen']),
        "Deutschland": ("Germany", ['German', 'Berlin', 'Munich', 'Hamburg', 'Bavaria']),
        "Estland": ("Estonia", ['Estonian', 'Tallinn']),
        "Finnland": ("Finland", ['Finnish', 'Helsinki']),
        "Frankreich": ("France", ['French', 'Paris', 'Marseille']),
        "Griechenland": ("Greece", ['Greek', 'Athens']),
        "Irland": ("Ireland", ['Irish', 'Dublin']),
        "Island": ("Iceland", ['Icelandic', 'Reykjavik']),
        "Italien": ("Italy", ['Italian', 'Rome', 'Venice', 'Milan']),
        "Kosovo": ("Kosovo", ['Pristina']),
        "Kroatien": ("Croatia", ['Croatian', 'Zagreb']),
        "Lettland": ("Latvia", ['Latvian', 'Riga']),
        "Liechtenstein": ("Liechtenstein", ['Vaduz']),
        "Litauen": ("Lithuania", ['Lithuanian', 'Vilnius']),
        "Luxemburg": ("Luxembourg", []),
        "Malta": ("Malta", ['Maltese', 'Valletta']),
        "Moldau": ("Moldova", ['Moldovan', 'Chisinau']),
        "Monaco": ("Monaco", ['Monte Carlo']),
        "Montenegro": ("Montenegro", ['Podgorica']),
        "Niederlande": ("Netherlands", ['Dutch', 'Amsterdam', 'Holland']),
        "Nordmazedonien": ("North Macedonia", ['Macedonia', 'Skopje']),
        "Norwegen": ("Norway", ['Norwegian', 'Oslo']),
        "Österreich": ("Austria", ['Austrian', 'Vienna', 'Salzburg']),
        "Polen": ("Poland", ['Polish', 'Warsaw', 'Krakow']),
        "Portugal": ("Portugal", ['Portuguese', 'Lisbon']),
        "Rumänien": ("Romania", ['Romanian', 'Bucharest']),
        "Russland": ("Russia", ['Russian', 'Moscow']),
        "San Marino": ("San Marino", []),
        "Schweden": ("Sweden", ['Swedish', 'Stockholm']),
        "Schweiz": ("Switzerland", ['Swiss', 'Zurich', 'Geneva']),
        "Serbien": ("Serbia", ['Serbian', 'Belgrade']),
        "Slowakei": ("Slovakia", ['Slovak', 'Bratislava']),
        "Slowenien": ("Slovenia", ['Slovenian', 'Ljubljana']),
        "Spanien": ("Spain", ['Spanish', 'Madrid', 'Barcelona']),
        "Tschechien": ("Czech Republic", ['Czech', 'Czechia', 'Prague']),
        "Türkei": ("Turkey", ['Turkish', 'Istanbul', 'Ankara']),
        "Ukraine": ("Ukraine", ['Ukrainian', 'Kyiv', 'Kiev']),
        "Ungarn": ("Hungary", ['Hungarian', 'Budapest']),
        "Vatikanstadt": ("Vatican City", ['Vatican']),
        "Vereinigtes Königreich": ("United Kingdom", ['British', 'Britain', 'England', 'English city', 'London', 'Scotland', 'Scottish', 'Wales', 'Welsh']),
        "Zypern": ("Cyprus", ['Cypriot', 'Nicosia']),
    },
    "Nordamerika": {
        "USA": ("United States", ['U\\.S\\.', 'USA', 'American state', 'Washington D\\.C\\.', 'New York City']),
        "Kanada": ("Canada", ['Canadian', 'Ottawa', 'Toronto']),
        "Mexiko": ("Mexico", ['Mexican', 'Mexico City']),
    },
    "Südamerika": {
        "Brasilien": ("Brazil", ['Brazilian', 'Rio de Janeiro', 'Brasilia']),
        "Argentinien": ("Argentina", ['Argentine', 'Argentinian', 'Buenos Aires']),
    },
    "Asien": {
        "China": ("China", ['Chinese', 'Beijing', 'Shanghai']),
        "Japan": ("Japan", ['Japanese', 'Tokyo', 'Kyoto']),
        "Indien": ("India", ['Indian city', 'New Delhi', 'Mumbai']),
    },
    "Afrika": {
        "Ägypten": ("Egypt", ['Egyptian', 'Cairo']),
        "Südafrika": ("South Africa", ['South African', 'Cape Town', 'Johannesburg']),
    },
    "Ozeanien": {
        "Australien": ("Australia", ['Australian', 'Sydney', 'Canberra', 'Melbourne']),
    },
}
ENGLISH_CONTINENTS = {"Europa": "Europe", "Nordamerika": "North America", "Südamerika": "South America",
                      "Asien": "Asia", "Afrika": "Africa", "Ozeanien": "Oceania"}


def areas():
    """Every continent and country as an area name."""
    return [prefix + name for prefix, tree, _ in MENUS.values() for group, names in tree.items()
            for name in (group, *names)]


def patterns():
    """{area: regular expression over English questions}; a continent covers its countries."""
    found = {}
    for continent, countries in CONTINENTS.items():
        every = [ENGLISH_CONTINENTS[continent]]
        for name, (english, words) in countries.items():
            own = [english, *words]
            every += own
            found[PREFIX + name] = "|".join(own)
        found[PREFIX + continent] = "|".join(every)
    for group, sports in SPORTS.items():
        every = []
        for name, (english, words) in sports.items():
            own = [english, *words]
            every += own
            found[SPORT_PREFIX + name] = "|".join(own)
        found[SPORT_PREFIX + group] = "|".join(every)
    return found


SPORT_PREFIX = "Sport: "
SPORT_MENU = "Sportarten ▸ Gruppe ▸ Sportart"
# group -> {sport: (English name, words in English questions)}
SPORTS = {
    "Ballsport": {
        "Fußball": ("Soccer", ["soccer", "footballer", "FIFA", "Premier League"]),
        "Handball": ("Handball", []),
        "Basketball": ("Basketball", ["NBA"]),
        "Volleyball": ("Volleyball", []),
        "Tennis": ("Tennis", ["Wimbledon"]),
        "Tischtennis": ("Table tennis", ["ping[- ]pong"]),
        "Golf": ("Golf", ["golfer"]),
        "Baseball": ("Baseball", ["World Series"]),
        "American Football": ("American football", ["NFL", "Super Bowl", "quarterback"]),
        "Rugby": ("Rugby", []),
        "Cricket": ("Cricket", ["wicket"]),
    },
    "Wintersport": {
        "Ski": ("Skiing", ["skier", "ski jump\\w*"]),
        "Eishockey": ("Ice hockey", ["NHL", "Stanley Cup"]),
        "Eiskunstlauf": ("Figure skating", ["figure skater"]),
        "Snowboard": ("Snowboarding", ["snowboard\\w*"]),
    },
    "Wassersport": {
        "Schwimmen": ("Swimming", ["swimmer"]),
        "Segeln": ("Sailing", ["yacht race", "America's Cup"]),
        "Surfen": ("Surfing", ["surfer"]),
        "Rudern": ("Rowing", ["boat race"]),
    },
    "Motorsport": {
        "Formel 1": ("Formula One", ["Formula 1", "Grand Prix"]),
        "Motorradsport": ("Motorcycle racing", ["MotoGP"]),
        "Rallye und Langstrecke": ("Rallying and endurance racing", ["rally driver", "NASCAR", "Le Mans"]),
    },
    "Kampfsport": {
        "Boxen": ("Boxing", ["boxer", "heavyweight champion"]),
        "Judo": ("Judo", []),
        "Karate": ("Karate", []),
        "Ringen": ("Wrestling", ["wrestler"]),
    },
    "Athletik und Ausdauer": {
        "Leichtathletik": ("Athletics", ["sprinter", "marathon", "javelin", "high jump", "long jump"]),
        "Radsport": ("Cycling", ["cyclist", "Tour de France"]),
        "Turnen": ("Gymnastics", ["gymnast"]),
        "Reitsport": ("Equestrian sports", ["equestrian", "horse rac\\w+", "jockey", "show jumping"]),
        "Olympische Spiele": ("Olympic Games", ["Olympics?"]),
    },
}
ENGLISH_GROUPS = {"Ballsport": "Ball sports", "Wintersport": "Winter sports", "Wassersport": "Water sports",
                  "Motorsport": "Motor sports", "Kampfsport": "Combat sports",
                  "Athletik und Ausdauer": "Athletics and endurance"}
# menu entry -> (prefix of the area name, {group: names}, choice offered first)
MENUS = {MENU: (PREFIX, CONTINENTS, "Deutschland"), SPORT_MENU: (SPORT_PREFIX, SPORTS, "Fußball")}
