"""Estimation questions, written by Claude. A line is: question German|question English|value|unit.

Unit "y" is a calendar year (scored by the difference in years), "" is a plain number.
Welche Ordnungszahl hat Bor?|What is the atomic number of boron?|5|
Welche Ordnungszahl hat Fluor?|What is the atomic number of fluorine?|9|
Welche Ordnungszahl hat Argon?|What is the atomic number of argon?|18|
Welche Ordnungszahl hat Chrom?|What is the atomic number of chromium?|24|
Welche Ordnungszahl hat Mangan?|What is the atomic number of manganese?|25|
Welche Ordnungszahl hat Nickel?|What is the atomic number of nickel?|28|
Welche Ordnungszahl hat Brom?|What is the atomic number of bromine?|35|
Welche Ordnungszahl hat Krypton?|What is the atomic number of krypton?|36|
Welche Ordnungszahl hat Wolfram?|What is the atomic number of tungsten?|74|
Welche Ordnungszahl hat Radium?|What is the atomic number of radium?|88|
Welche Ordnungszahl hat Neodym?|What is the atomic number of neodymium?|60|
Welche Ordnungszahl hat Xenon?|What is the atomic number of xenon?|54|
In welchem Jahr wurde Joseph Haydn geboren?|In which year was Joseph Haydn born?|1732|y
In welchem Jahr wurde Antonio Vivaldi geboren?|In which year was Antonio Vivaldi born?|1678|y
In welchem Jahr wurde Georg Friedrich Händel geboren?|In which year was George Frideric Handel born?|1685|y
In welchem Jahr wurde Johannes Brahms geboren?|In which year was Johannes Brahms born?|1833|y
In welchem Jahr wurde Max Planck geboren?|In which year was Max Planck born?|1858|y
In welchem Jahr wurde Johannes Kepler geboren?|In which year was Johannes Kepler born?|1571|y
In welchem Jahr wurde Nikolaus Kopernikus geboren?|In which year was Nicolaus Copernicus born?|1473|y
In welchem Jahr wurde Werner Heisenberg geboren?|In which year was Werner Heisenberg born?|1901|y
In welchem Jahr wurde Hermann Hesse geboren?|In which year was Hermann Hesse born?|1877|y
In welchem Jahr wurde Bertolt Brecht geboren?|In which year was Bertolt Brecht born?|1898|y
In welchem Jahr wurde Heinrich Heine geboren?|In which year was Heinrich Heine born?|1797|y
In welchem Jahr wurde Friedrich Nietzsche geboren?|In which year was Friedrich Nietzsche born?|1844|y
In welchem Jahr wurde Ernest Hemingway geboren?|In which year was Ernest Hemingway born?|1899|y
In welchem Jahr wurde Mark Twain geboren?|In which year was Mark Twain born?|1835|y
In welchem Jahr wurde Salvador Dalí geboren?|In which year was Salvador Dalí born?|1904|y
In welchem Jahr wurde Andy Warhol geboren?|In which year was Andy Warhol born?|1928|y
Wie viele Kilobyte sind ein Mebibyte (in KiB)?|How many KiB are in a MiB?|1024|
Wie viele Grad hat die Winkelsumme eines Vierecks?|What is the angle sum of a quadrilateral?|360|
Wie viele Flächen hat ein Dodekaeder?|How many faces does a dodecahedron have?|12|
Wie viele Ecken hat ein Würfel?|How many corners does a cube have?|8|
Was ist die Quadratwurzel aus 1764?|What is the square root of 1764?|42|
Was ergibt die Fakultät von 7?|What is 7 factorial?|5040|
Welche römische Zahl ist MCMLXXXIV in arabischen Ziffern?|What is MCMLXXXIV in Arabic numerals?|1984|
Wie viele Stück sind ein Gros?|How many items make a gross?|144|
Wie viele Jahre feiert man bei der goldenen Hochzeit?|How many years of marriage is a golden wedding?|50|
Wie viele Jahre feiert man bei der silbernen Hochzeit?|How many years of marriage is a silver wedding?|25|
Wie viele Tage hat der Februar in einem Gemeinjahr?|How many days has February in a common year?|28|Tage
Wie viele Wochen hat ein Jahr ungefähr (abgerundet)?|How many full weeks are in a year?|52|
Wie viele Felder in Rot und Schwarz plus Null hat ein europäisches Roulette?|How many pockets has a European roulette wheel?|37|
Wie viele Weiße Tasten hat ein normales Klavier?|How many white keys does a standard piano have?|52|
Wie viele Spieler hat eine Baseballmannschaft in der Verteidigung auf dem Feld?|How many fielders does a baseball team have on the field?|9|
Wie viele Spieler hat eine Feldhockeymannschaft auf dem Feld?|How many players per field hockey team are on the pitch?|11|
Wie viele Kegel stehen beim Bowling?|How many pins are used in ten-pin bowling?|10|
Wie viele Kegel stehen beim deutschen Kegeln?|How many pins are used in German skittles (Kegeln)?|9|
"""

DATA = """
In welchem Jahr fiel die Berliner Mauer?|In which year did the Berlin Wall fall?|1989|y
In welchem Jahr begann der Erste Weltkrieg?|In which year did the First World War begin?|1914|y
In welchem Jahr endete der Erste Weltkrieg?|In which year did the First World War end?|1918|y
In welchem Jahr begann der Zweite Weltkrieg?|In which year did the Second World War begin?|1939|y
In welchem Jahr endete der Zweite Weltkrieg?|In which year did the Second World War end?|1945|y
In welchem Jahr erreichte Kolumbus erstmals Amerika?|In which year did Columbus first reach America?|1492|y
In welchem Jahr begann die Französische Revolution?|In which year did the French Revolution begin?|1789|y
In welchem Jahr wurde die US-Unabhängigkeitserklärung verabschiedet?|In which year was the US Declaration of Independence adopted?|1776|y
In welchem Jahr betrat der erste Mensch den Mond?|In which year did a human first walk on the Moon?|1969|y
In welchem Jahr flog Juri Gagarin als erster Mensch ins All?|In which year did Yuri Gagarin become the first human in space?|1961|y
In welchem Jahr wurde Sputnik 1 gestartet?|In which year was Sputnik 1 launched?|1957|y
In welchem Jahr wurde Deutschland wiedervereinigt?|In which year was Germany reunified?|1990|y
In welchem Jahr wurde die Bundesrepublik Deutschland gegründet?|In which year was the Federal Republic of Germany founded?|1949|y
In welchem Jahr wurde das Deutsche Kaiserreich gegründet?|In which year was the German Empire founded?|1871|y
In welchem Jahr veröffentlichte Luther seine 95 Thesen?|In which year did Luther publish his 95 theses?|1517|y
In welchem Jahr fiel Konstantinopel an die Osmanen?|In which year did Constantinople fall to the Ottomans?|1453|y
In welchem Jahr wurde Karl der Große zum Kaiser gekrönt?|In which year was Charlemagne crowned emperor?|800|y
In welchem Jahr fand die Schlacht von Hastings statt?|In which year was the Battle of Hastings?|1066|y
In welchem Jahr wurde die Magna Carta besiegelt?|In which year was Magna Carta sealed?|1215|y
In welchem Jahr endete der Dreißigjährige Krieg?|In which year did the Thirty Years' War end?|1648|y
In welchem Jahr wurde Napoleon bei Waterloo geschlagen?|In which year was Napoleon defeated at Waterloo?|1815|y
In welchem Jahr begann der Amerikanische Bürgerkrieg?|In which year did the American Civil War begin?|1861|y
In welchem Jahr sank die Titanic?|In which year did the Titanic sink?|1912|y
In welchem Jahr geschah der Reaktorunfall von Tschernobyl?|In which year was the Chernobyl reactor accident?|1986|y
In welchem Jahr wurden die Vereinten Nationen gegründet?|In which year were the United Nations founded?|1945|y
In welchem Jahr wurden die Römischen Verträge unterzeichnet?|In which year were the Treaties of Rome signed?|1957|y
In welchem Jahr wurde das Euro-Bargeld eingeführt?|In which year were euro notes and coins introduced?|2002|y
In welchem Jahr erfand Gutenberg ungefähr den Buchdruck mit beweglichen Lettern?|Around which year did Gutenberg invent movable-type printing?|1450|y
In welchem Jahr ließ Carl Benz sein Motorwagen-Patent anmelden?|In which year did Carl Benz file the patent for his motor car?|1886|y
In welchem Jahr gelang den Brüdern Wright der erste Motorflug?|In which year did the Wright brothers make the first powered flight?|1903|y
In welchem Jahr erhielt Bell das Patent für das Telefon?|In which year was Bell granted the telephone patent?|1876|y
In welchem Jahr entdeckte Fleming das Penicillin?|In which year did Fleming discover penicillin?|1928|y
In welchem Jahr entdeckte Röntgen die nach ihm benannten Strahlen?|In which year did Röntgen discover X-rays?|1895|y
In welchem Jahr veröffentlichte Darwin „Über die Entstehung der Arten“?|In which year did Darwin publish "On the Origin of Species"?|1859|y
In welchem Jahr wurde der Eiffelturm fertiggestellt?|In which year was the Eiffel Tower completed?|1889|y
In welchem Jahr wurde der Suezkanal eröffnet?|In which year was the Suez Canal opened?|1869|y
In welchem Jahr wurde der Panamakanal eröffnet?|In which year was the Panama Canal opened?|1914|y
In welchem Jahr wurde der Kölner Dom vollendet?|In which year was Cologne Cathedral completed?|1880|y
In welchem Jahr wurde die Freiheitsstatue eingeweiht?|In which year was the Statue of Liberty dedicated?|1886|y
In welchem Jahr wurde der Kanaltunnel eröffnet?|In which year was the Channel Tunnel opened?|1994|y
In welchem Jahr fanden die ersten Olympischen Spiele der Neuzeit statt?|In which year were the first modern Olympic Games?|1896|y
In welchem Jahr fand die erste Fußball-Weltmeisterschaft statt?|In which year was the first football World Cup?|1930|y
In welchem Jahr wurde Deutschland erstmals Fußball-Weltmeister?|In which year did Germany first win the World Cup?|1954|y
In welchem Jahr startete die Fußball-Bundesliga?|In which year did the Bundesliga start?|1963|y
In welchem Jahr wurde das World Wide Web am CERN vorgeschlagen?|In which year was the World Wide Web proposed at CERN?|1989|y
In welchem Jahr kam das erste iPhone auf den Markt?|In which year did the first iPhone go on sale?|2007|y
In welchem Jahr wurde Microsoft gegründet?|In which year was Microsoft founded?|1975|y
In welchem Jahr wurde Apple gegründet?|In which year was Apple founded?|1976|y
In welchem Jahr ging Wikipedia online?|In which year did Wikipedia go online?|2001|y
In welchem Jahr wurde Google gegründet?|In which year was Google founded?|1998|y
In welchem Jahr wurde Mozart geboren?|In which year was Mozart born?|1756|y
In welchem Jahr wurde Beethoven geboren?|In which year was Beethoven born?|1770|y
In welchem Jahr wurde Johann Sebastian Bach geboren?|In which year was Johann Sebastian Bach born?|1685|y
In welchem Jahr wurde Goethe geboren?|In which year was Goethe born?|1749|y
In welchem Jahr starb Shakespeare?|In which year did Shakespeare die?|1616|y
In welchem Jahr wurde Albert Einstein geboren?|In which year was Albert Einstein born?|1879|y
In welchem Jahr wurde Leonardo da Vinci geboren?|In which year was Leonardo da Vinci born?|1452|y
In welchem Jahr brach der Vesuv aus und zerstörte Pompeji?|In which year did Vesuvius destroy Pompeii?|79|y
In welchem Jahr v. Chr. wurde Julius Caesar ermordet?|In which year BC was Julius Caesar assassinated?|44|
In welchem Jahr v. Chr. fanden laut Überlieferung die ersten antiken Olympischen Spiele statt?|In which year BC were the first ancient Olympic Games, by tradition?|776|
In welchem Jahr ging das Weströmische Reich unter?|In which year did the Western Roman Empire fall?|476|y
In welchem Jahr erreichte Amundsen als Erster den Südpol?|In which year did Amundsen first reach the South Pole?|1911|y
In welchem Jahr wurde der Mount Everest erstmals bestiegen?|In which year was Mount Everest first climbed?|1953|y
In welchem Jahr bestieg Reinhold Messner den Everest erstmals ohne Flaschensauerstoff?|In which year did Messner first climb Everest without bottled oxygen?|1978|y
In welchem Jahr wurde das Hubble-Teleskop gestartet?|In which year was the Hubble telescope launched?|1990|y
In welchem Jahr wurde die Berliner Mauer gebaut?|In which year was the Berlin Wall built?|1961|y
In welchem Jahr war die Kubakrise?|In which year was the Cuban Missile Crisis?|1962|y
In welchem Jahr wurde Nelson Mandela aus der Haft entlassen?|In which year was Nelson Mandela released from prison?|1990|y
In welchem Jahr erlangte Indien die Unabhängigkeit?|In which year did India become independent?|1947|y
In welchem Jahr fand die Oktoberrevolution in Russland statt?|In which year was Russia's October Revolution?|1917|y
In welchem Jahr begann der New Yorker Börsencrash der Weltwirtschaftskrise?|In which year was the Wall Street Crash?|1929|y
In welchem Jahr durften Frauen in Deutschland erstmals wählen?|In which year could women first vote in Germany?|1919|y
In welchem Jahr führte die Schweiz das Frauenstimmrecht auf Bundesebene ein?|In which year did Switzerland introduce women's suffrage federally?|1971|y
In welchem Jahr wurde das Bundesland Baden-Württemberg gegründet?|In which year was Baden-Württemberg founded?|1952|y
In welchem Jahr flog die erste Concorde?|In which year did Concorde first fly?|1969|y
In welchem Jahr kam die Audio-CD auf den Markt?|In which year did the audio CD go on sale?|1982|y
In welchem Jahr wurde das Schaf Dolly geboren?|In which year was Dolly the sheep born?|1996|y
In welchem Jahr wurde die DNA-Doppelhelix beschrieben?|In which year was the DNA double helix described?|1953|y
In welchem Jahr stellte Mendelejew sein Periodensystem vor?|In which year did Mendeleev present his periodic table?|1869|y
In welchem Jahr veröffentlichte Einstein die spezielle Relativitätstheorie?|In which year did Einstein publish special relativity?|1905|y
In welchem Jahr veröffentlichte Newton seine „Principia“?|In which year did Newton publish his "Principia"?|1687|y
In welchem Jahr begann die erste Weltumsegelung unter Magellan?|In which year did Magellan's circumnavigation set out?|1519|y
In welchem Jahr erreichte Vasco da Gama erstmals Indien?|In which year did Vasco da Gama first reach India?|1498|y
Wie hoch ist der Mount Everest?|How high is Mount Everest?|8849|m
Wie hoch ist der K2?|How high is K2?|8611|m
Wie hoch ist der Kangchendzönga?|How high is Kangchenjunga?|8586|m
Wie hoch ist die Zugspitze?|How high is the Zugspitze?|2962|m
Wie hoch ist der Mont Blanc ungefähr?|About how high is Mont Blanc?|4806|m
Wie hoch ist das Matterhorn?|How high is the Matterhorn?|4478|m
Wie hoch ist der Großglockner?|How high is the Grossglockner?|3798|m
Wie hoch ist der Kilimandscharo?|How high is Kilimanjaro?|5895|m
Wie hoch ist der Aconcagua?|How high is Aconcagua?|6961|m
Wie hoch ist der Denali in Alaska?|How high is Denali in Alaska?|6190|m
Wie hoch ist der Elbrus?|How high is Mount Elbrus?|5642|m
Wie hoch ist der Fuji?|How high is Mount Fuji?|3776|m
Wie hoch ist der Brocken im Harz?|How high is the Brocken in the Harz?|1141|m
Wie hoch ist der Feldberg im Schwarzwald?|How high is the Feldberg in the Black Forest?|1493|m
Wie hoch ist der Ätna ungefähr?|About how high is Mount Etna?|3350|m
Wie hoch ist der Olymp?|How high is Mount Olympus?|2917|m
Wie hoch ist der Teide auf Teneriffa?|How high is Teide on Tenerife?|3715|m
Wie hoch ist der Mount Kosciuszko in Australien?|How high is Mount Kosciuszko in Australia?|2228|m
Wie tief ist der Marianengraben an seiner tiefsten Stelle ungefähr?|About how deep is the deepest point of the Mariana Trench?|10935|m
Wie tief ist der Baikalsee?|How deep is Lake Baikal?|1642|m
Wie tief ist der Bodensee an der tiefsten Stelle?|How deep is Lake Constance at its deepest?|251|m
Wie hoch liegt der Titicacasee?|At what altitude does Lake Titicaca lie?|3812|m
Wie tief unter dem Meeresspiegel liegt das Ufer des Toten Meeres ungefähr?|About how far below sea level is the Dead Sea shore?|430|m
Wie hoch ist der Eiffelturm heute inklusive Antennen?|How tall is the Eiffel Tower today including antennas?|330|m
Wie hoch ist der Burj Khalifa?|How tall is the Burj Khalifa?|828|m
Wie hoch ist der Kölner Dom?|How tall is Cologne Cathedral?|157|m
Wie hoch ist das Ulmer Münster?|How tall is Ulm Minster?|161|m
Wie hoch ist der Berliner Fernsehturm?|How tall is the Berlin TV Tower?|368|m
Wie hoch ist die Freiheitsstatue ohne Sockel?|How tall is the Statue of Liberty without its pedestal?|46|m
Wie hoch war die Cheops-Pyramide ursprünglich ungefähr?|About how tall was the Great Pyramid originally?|147|m
Wie hoch ist das Empire State Building bis zum Dach?|How tall is the Empire State Building to its roof?|381|m
Wie hoch ist das Brandenburger Tor ungefähr mit Quadriga?|About how tall is the Brandenburg Gate with its quadriga?|26|m
Wie hoch ist der Schiefe Turm von Pisa ungefähr?|About how tall is the Leaning Tower of Pisa?|56|m
Wie lang ist die Golden Gate Bridge ungefähr?|About how long is the Golden Gate Bridge?|2737|m
Wie lang ist ein Fußballfeld im Standardmaß der FIFA-Empfehlung?|How long is a football pitch at the FIFA-recommended size?|105|m
Wie lang ist ein olympisches Schwimmbecken?|How long is an Olympic swimming pool?|50|m
Wie lang ist der Nil ungefähr?|About how long is the Nile?|6650|km
Wie lang ist der Amazonas ungefähr?|About how long is the Amazon?|6400|km
Wie lang ist der Jangtse ungefähr?|About how long is the Yangtze?|6300|km
Wie lang ist die Donau ungefähr?|About how long is the Danube?|2850|km
Wie lang ist der Rhein ungefähr?|About how long is the Rhine?|1230|km
Wie lang ist die Elbe ungefähr?|About how long is the Elbe?|1094|km
Wie lang ist die Wolga ungefähr?|About how long is the Volga?|3530|km
Wie lang ist die Themse ungefähr?|About how long is the Thames?|346|km
Wie lang ist die Loire ungefähr?|About how long is the Loire?|1006|km
Wie lang ist der Suezkanal ungefähr?|About how long is the Suez Canal?|193|km
Wie lang ist der Panamakanal ungefähr?|About how long is the Panama Canal?|82|km
Wie lang ist der Nord-Ostsee-Kanal ungefähr?|About how long is the Kiel Canal?|99|km
Wie lang ist der Gotthard-Basistunnel?|How long is the Gotthard Base Tunnel?|57|km
Wie lang ist der Kanaltunnel ungefähr?|About how long is the Channel Tunnel?|50|km
Wie lang ist die Marathonstrecke?|How long is a marathon?|42.195|km
Wie lang ist der Äquator ungefähr?|About how long is the equator?|40075|km
Wie groß ist der Durchmesser der Erde am Äquator ungefähr?|About what is Earth's diameter at the equator?|12756|km
Wie weit ist der Mond im Mittel von der Erde entfernt?|How far away is the Moon on average?|384400|km
Wie groß ist der Durchmesser des Mondes ungefähr?|About what is the Moon's diameter?|3474|km
Wie groß ist der Durchmesser der Sonne ungefähr?|About what is the Sun's diameter?|1392000|km
Wie groß ist der Durchmesser des Mars ungefähr?|About what is the diameter of Mars?|6779|km
Wie groß ist der Durchmesser des Jupiter am Äquator ungefähr?|About what is Jupiter's equatorial diameter?|142984|km
Wie weit ist die Sonne im Mittel von der Erde entfernt (in Millionen Kilometern)?|How far is the Sun from Earth on average (in millions of km)?|149.6|
In wie vielen Kilometern Höhe kreist die ISS ungefähr?|At about what altitude does the ISS orbit?|400|km
Wie viele Kilometer legt Licht in einer Sekunde zurück (gerundet)?|How many kilometres does light travel in one second (rounded)?|300000|km
Wie weit ist es ungefähr in Luftlinie von Berlin nach München?|About how far is it in a straight line from Berlin to Munich?|504|km
Wie weit ist es ungefähr in Luftlinie von London nach Paris?|About how far is it in a straight line from London to Paris?|344|km
Wie weit ist es ungefähr in Luftlinie von London nach New York?|About how far is it in a straight line from London to New York?|5570|km
Wie groß ist die Fläche Deutschlands?|What is the area of Germany?|357600|km²
Wie groß ist die Fläche Österreichs ungefähr?|About what is the area of Austria?|83900|km²
Wie groß ist die Fläche der Schweiz ungefähr?|About what is the area of Switzerland?|41300|km²
Wie groß ist die Fläche Frankreichs in Europa ungefähr?|About what is the area of metropolitan France?|551700|km²
Wie groß ist die Fläche Bayerns ungefähr?|About what is the area of Bavaria?|70550|km²
Wie groß ist die Fläche des Saarlands ungefähr?|About what is the area of Saarland?|2570|km²
Wie groß ist die Fläche Russlands ungefähr (in Millionen km²)?|About what is the area of Russia (millions of km²)?|17.1|
Wie groß ist die Fläche Australiens ungefähr (in Millionen km²)?|About what is the area of Australia (millions of km²)?|7.7|
Wie groß ist die Fläche Grönlands ungefähr (in Millionen km²)?|About what is the area of Greenland (millions of km²)?|2.17|
Wie groß ist die Fläche des Bodensees ungefähr?|About what is the area of Lake Constance?|536|km²
Wie viel Prozent der Erdoberfläche sind ungefähr mit Wasser bedeckt?|About what percentage of Earth's surface is water?|71|%
Wie viel Prozent der Luft sind Stickstoff?|What percentage of air is nitrogen?|78|%
Wie viel Prozent der Luft sind Sauerstoff?|What percentage of air is oxygen?|21|%
Wie viel Prozent des menschlichen Körpers eines Erwachsenen sind ungefähr Wasser?|About what percentage of an adult human body is water?|60|%
Bei wie viel Grad Celsius siedet Wasser bei Normaldruck?|At what temperature does water boil at normal pressure?|100|°C
Bei wie viel Grad Celsius liegt der absolute Nullpunkt?|What is absolute zero in degrees Celsius?|-273.15|°C
Bei wie viel Grad Celsius schmilzt Eisen ungefähr?|At about what temperature does iron melt?|1538|°C
Bei wie viel Grad Celsius schmilzt Gold?|At what temperature does gold melt?|1064|°C
Bei wie viel Grad Celsius zeigen Celsius und Fahrenheit dieselbe Zahl?|At which temperature do Celsius and Fahrenheit show the same number?|-40|°C
Wie heiß ist die Sonnenoberfläche ungefähr?|About how hot is the surface of the Sun?|5500|°C
Was ist die normale Körpertemperatur des Menschen ungefähr?|About what is normal human body temperature?|37|°C
Wie schnell ist der Schall in Luft bei 20 Grad ungefähr (Meter pro Sekunde)?|About how fast is sound in air at 20 degrees (metres per second)?|343|
Wie schnell dreht sich ein Punkt am Äquator ungefähr mit der Erde?|About how fast does a point on the equator move with Earth's rotation?|1670|km/h
Wie schnell kann ein Gepard ungefähr kurzzeitig laufen?|About how fast can a cheetah sprint?|110|km/h
Wie viele Knochen hat ein erwachsener Mensch üblicherweise?|How many bones does an adult human usually have?|206|
Wie viele Zähne hat ein vollständiges Erwachsenengebiss?|How many teeth does a full adult set have?|32|
Wie viele Milchzähne hat ein Kind?|How many baby teeth does a child have?|20|
Wie viele Chromosomen hat eine normale menschliche Körperzelle?|How many chromosomes are in a normal human body cell?|46|
Wie viele Wirbel hat die menschliche Halswirbelsäule?|How many vertebrae are in the human neck?|7|
Wie viele Rippen hat ein Mensch normalerweise?|How many ribs does a human usually have?|24|
Wie viele Herzkammern und Vorhöfe hat das menschliche Herz zusammen?|How many chambers does the human heart have?|4|
Wie viele Liter Blut hat ein Erwachsener ungefähr?|About how many litres of blood does an adult have?|5|
Wie viele Halswirbel hat eine Giraffe?|How many neck vertebrae does a giraffe have?|7|
Wie viele Beine hat eine Spinne?|How many legs does a spider have?|8|
Wie viele Beine hat ein Insekt?|How many legs does an insect have?|6|
Wie viele Herzen hat ein Oktopus?|How many hearts does an octopus have?|3|
Wie viele Mägen (Magenkammern) hat eine Kuh?|How many stomach compartments does a cow have?|4|
Wie viele Monate ist ein Elefant ungefähr trächtig?|About how many months is an elephant pregnant?|22|
Wie viele Planeten hat unser Sonnensystem?|How many planets does our solar system have?|8|
Wie viele Jahre braucht Jupiter ungefähr für einen Umlauf um die Sonne?|About how many years does Jupiter take to orbit the Sun?|11.9|
Wie viele Jahre braucht Saturn ungefähr für einen Umlauf um die Sonne?|About how many years does Saturn take to orbit the Sun?|29.5|
Wie viele Tage braucht Merkur für einen Umlauf um die Sonne?|How many days does Mercury take to orbit the Sun?|88|Tage
Wie viele Tage braucht der Mars für einen Umlauf um die Sonne?|How many days does Mars take to orbit the Sun?|687|Tage
Wie viele Tage braucht die Venus für einen Umlauf um die Sonne?|How many days does Venus take to orbit the Sun?|225|Tage
Wie viele Tage dauert ein Mondzyklus von Neumond zu Neumond ungefähr?|About how many days from new moon to new moon?|29.5|Tage
Wie viele Minuten braucht das Sonnenlicht ungefähr bis zur Erde?|About how many minutes does sunlight take to reach Earth?|8.3|
Wie viele Stunden dauert ein Tag auf dem Jupiter ungefähr?|About how many hours is a day on Jupiter?|10|
Wie alt ist die Erde ungefähr (in Milliarden Jahren)?|About how old is Earth (billions of years)?|4.5|
Wie alt ist das Universum ungefähr (in Milliarden Jahren)?|About how old is the universe (billions of years)?|13.8|
Vor wie vielen Millionen Jahren starben die Dinosaurier (außer Vögeln) aus?|How many millions of years ago did the non-avian dinosaurs die out?|66|
Wie viele Sekunden hat ein Tag?|How many seconds are in a day?|86400|
Wie viele Minuten hat eine Woche?|How many minutes are in a week?|10080|
Wie viele Stunden hat ein normales Jahr?|How many hours are in a common year?|8760|
Wie viele Tage hat ein Schaltjahr?|How many days are in a leap year?|366|
Wie viele Byte sind ein Kibibyte?|How many bytes are in a kibibyte?|1024|
Wie viele Quadratmeter hat ein Hektar?|How many square metres are in a hectare?|10000|
Wie viele Meter hat eine Seemeile?|How many metres are in a nautical mile?|1852|m
Wie viele Meter hat eine englische Meile ungefähr?|About how many metres are in a mile?|1609|m
Wie viele Zentimeter hat ein Zoll?|How many centimetres are in an inch?|2.54|cm
Wie viele Gramm wiegt eine Feinunze ungefähr?|About how many grams is a troy ounce?|31.1|g
Wie viel Gramm Gewicht hat eine 1-Euro-Münze?|How many grams does a 1 euro coin weigh?|7.5|g
Wie viele Tasten hat ein normales Klavier?|How many keys does a standard piano have?|88|
Wie viele Saiten hat eine normale Gitarre?|How many strings does a standard guitar have?|6|
Wie viele Saiten hat eine Violine?|How many strings does a violin have?|4|
Wie viele Pedale hat eine Konzertharfe?|How many pedals does a concert harp have?|7|
Wie viele Sinfonien hat Beethoven vollendet?|How many symphonies did Beethoven complete?|9|
Wie viele Spieler einer Fußballmannschaft stehen auf dem Platz?|How many players of a football team are on the pitch?|11|
Wie viele Spieler einer Handballmannschaft stehen auf dem Feld, mit Torwart?|How many handball players per team are on court, with keeper?|7|
Wie viele Spieler einer Basketballmannschaft stehen auf dem Feld?|How many basketball players per team are on court?|5|
Wie viele Spieler einer Volleyballmannschaft stehen auf dem Feld?|How many volleyball players per team are on court?|6|
Wie viele Spieler hat ein Rugby-Union-Team auf dem Feld?|How many players does a rugby union team field?|15|
Wie viele Felder hat ein Schachbrett?|How many squares does a chessboard have?|64|
Wie viele Figuren stehen beim Schach zu Beginn auf dem Brett?|How many pieces are on a chessboard at the start?|32|
Wie viele Karten hat ein Skatblatt?|How many cards are in a Skat deck?|32|
Wie viele Karten hat ein Pokerdeck ohne Joker?|How many cards are in a poker deck without jokers?|52|
Wie hoch ist die Summe aller Augen eines Würfels?|What is the sum of all pips on a die?|21|
Wie viele Punkte ist die höchste Zahl eines Dartwurfs mit drei Pfeilen?|What is the highest score with three darts?|180|
Was ist das höchste Break beim Snooker ohne Fouls des Gegners?|What is the maximum snooker break without a free ball?|147|
Wie viele Ringe hat das olympische Symbol?|How many rings are in the Olympic symbol?|5|
Wie viele Löcher hat eine volle Golfrunde?|How many holes are in a full round of golf?|18|
Wie viele Minuten dauert ein reguläres Fußballspiel?|How many minutes is a regular football match?|90|
Wie hoch hängt der Basketballkorb (in Metern)?|How high is a basketball rim (in metres)?|3.05|m
Wie weit ist der Elfmeterpunkt vom Tor entfernt?|How far is the penalty spot from the goal?|11|m
Wie breit ist ein Fußballtor?|How wide is a football goal?|7.32|m
Wie viele Mannschaften spielen in der 1. Fußball-Bundesliga?|How many teams play in the German Bundesliga?|18|
Wie viele Bundesländer hat Deutschland?|How many federal states does Germany have?|16|
Wie viele Bundesländer hat Österreich?|How many federal states does Austria have?|9|
Wie viele Kantone hat die Schweiz?|How many cantons does Switzerland have?|26|
Wie viele Bundesstaaten haben die USA?|How many states does the USA have?|50|
Wie viele Streifen hat die US-Flagge?|How many stripes does the US flag have?|13|
Wie viele Sterne zeigt die Europaflagge?|How many stars are on the flag of Europe?|12|
Wie viele Länder gehören zur Europäischen Union (Stand 2026)?|How many countries are in the European Union (as of 2026)?|27|
Wie viele Mitgliedstaaten haben die Vereinten Nationen?|How many member states do the United Nations have?|193|
Wie viele Länder grenzen an Deutschland?|How many countries border Germany?|9|
Wie viele Sitze hat das britische Unterhaus?|How many seats does the British House of Commons have?|650|
Wie viele Senatoren hat der US-Senat?|How many senators are in the US Senate?|100|
Wie viele Buchstaben hat das griechische Alphabet?|How many letters does the Greek alphabet have?|24|
Wie viele Buchstaben hat das russische Alphabet?|How many letters does the Russian alphabet have?|33|
Wie viele Buchstaben hat das lateinische Grundalphabet im Englischen?|How many letters does the English alphabet have?|26|
Wie viele Bände hat die Harry-Potter-Hauptreihe?|How many books are in the main Harry Potter series?|7|
Wie viele Zwerge begleiten Schneewittchen?|How many dwarfs are with Snow White?|7|
Wie viele Räuber hat Ali Baba im Märchen gegen sich?|How many thieves are in the Ali Baba tale?|40|
Wie viele Arbeiten musste Herkules verrichten?|How many labours did Hercules perform?|12|
Wie viele Grad hat die Winkelsumme eines Dreiecks?|What is the angle sum of a triangle?|180|
Wie viele Flächen hat ein Ikosaeder?|How many faces does an icosahedron have?|20|
Wie viele Kanten hat ein Würfel?|How many edges does a cube have?|12|
Wie groß ist die Zahl Pi auf zwei Nachkommastellen?|What is pi to two decimal places?|3.14|
Wie viele Primzahlen gibt es unter 100?|How many prime numbers are below 100?|25|
Was ist die Summe der Zahlen von 1 bis 100?|What is the sum of the numbers 1 to 100?|5050|
Was ist 2 hoch 16?|What is 2 to the power of 16?|65536|
Welche Ordnungszahl hat Wasserstoff?|What is the atomic number of hydrogen?|1|
Welche Ordnungszahl hat Helium?|What is the atomic number of helium?|2|
Welche Ordnungszahl hat Lithium?|What is the atomic number of lithium?|3|
Welche Ordnungszahl hat Kohlenstoff?|What is the atomic number of carbon?|6|
Welche Ordnungszahl hat Stickstoff?|What is the atomic number of nitrogen?|7|
Welche Ordnungszahl hat Sauerstoff?|What is the atomic number of oxygen?|8|
Welche Ordnungszahl hat Neon?|What is the atomic number of neon?|10|
Welche Ordnungszahl hat Natrium?|What is the atomic number of sodium?|11|
Welche Ordnungszahl hat Magnesium?|What is the atomic number of magnesium?|12|
Welche Ordnungszahl hat Aluminium?|What is the atomic number of aluminium?|13|
Welche Ordnungszahl hat Silizium?|What is the atomic number of silicon?|14|
Welche Ordnungszahl hat Phosphor?|What is the atomic number of phosphorus?|15|
Welche Ordnungszahl hat Schwefel?|What is the atomic number of sulfur?|16|
Welche Ordnungszahl hat Chlor?|What is the atomic number of chlorine?|17|
Welche Ordnungszahl hat Kalium?|What is the atomic number of potassium?|19|
Welche Ordnungszahl hat Calcium?|What is the atomic number of calcium?|20|
Welche Ordnungszahl hat Titan?|What is the atomic number of titanium?|22|
Welche Ordnungszahl hat Eisen?|What is the atomic number of iron?|26|
Welche Ordnungszahl hat Kupfer?|What is the atomic number of copper?|29|
Welche Ordnungszahl hat Zink?|What is the atomic number of zinc?|30|
Welche Ordnungszahl hat Silber?|What is the atomic number of silver?|47|
Welche Ordnungszahl hat Zinn?|What is the atomic number of tin?|50|
Welche Ordnungszahl hat Iod?|What is the atomic number of iodine?|53|
Welche Ordnungszahl hat Platin?|What is the atomic number of platinum?|78|
Welche Ordnungszahl hat Gold?|What is the atomic number of gold?|79|
Welche Ordnungszahl hat Quecksilber?|What is the atomic number of mercury?|80|
Welche Ordnungszahl hat Blei?|What is the atomic number of lead?|82|
Welche Ordnungszahl hat Uran?|What is the atomic number of uranium?|92|
Welche Ordnungszahl hat Plutonium?|What is the atomic number of plutonium?|94|
In welchem Jahr wurde Isaac Newton geboren?|In which year was Isaac Newton born?|1643|y
In welchem Jahr wurde Galileo Galilei geboren?|In which year was Galileo Galilei born?|1564|y
In welchem Jahr wurde Marie Curie geboren?|In which year was Marie Curie born?|1867|y
In welchem Jahr wurde Charles Darwin geboren?|In which year was Charles Darwin born?|1809|y
In welchem Jahr wurde Nikola Tesla geboren?|In which year was Nikola Tesla born?|1856|y
In welchem Jahr wurde Thomas Edison geboren?|In which year was Thomas Edison born?|1847|y
In welchem Jahr wurde Sigmund Freud geboren?|In which year was Sigmund Freud born?|1856|y
In welchem Jahr wurde Immanuel Kant geboren?|In which year was Immanuel Kant born?|1724|y
In welchem Jahr wurde Karl Marx geboren?|In which year was Karl Marx born?|1818|y
In welchem Jahr wurde Friedrich Schiller geboren?|In which year was Friedrich Schiller born?|1759|y
In welchem Jahr wurde Franz Kafka geboren?|In which year was Franz Kafka born?|1883|y
In welchem Jahr wurde Thomas Mann geboren?|In which year was Thomas Mann born?|1875|y
In welchem Jahr wurde William Shakespeare geboren?|In which year was William Shakespeare born?|1564|y
In welchem Jahr wurde Charles Dickens geboren?|In which year was Charles Dickens born?|1812|y
In welchem Jahr wurde Jane Austen geboren?|In which year was Jane Austen born?|1775|y
In welchem Jahr wurde Victor Hugo geboren?|In which year was Victor Hugo born?|1802|y
In welchem Jahr wurde Leo Tolstoi geboren?|In which year was Leo Tolstoy born?|1828|y
In welchem Jahr wurde Vincent van Gogh geboren?|In which year was Vincent van Gogh born?|1853|y
In welchem Jahr wurde Pablo Picasso geboren?|In which year was Pablo Picasso born?|1881|y
In welchem Jahr wurde Claude Monet geboren?|In which year was Claude Monet born?|1840|y
In welchem Jahr wurde Michelangelo geboren?|In which year was Michelangelo born?|1475|y
In welchem Jahr wurde Rembrandt geboren?|In which year was Rembrandt born?|1606|y
In welchem Jahr wurde Albrecht Dürer geboren?|In which year was Albrecht Dürer born?|1471|y
In welchem Jahr wurde Frédéric Chopin geboren?|In which year was Frédéric Chopin born?|1810|y
In welchem Jahr wurde Richard Wagner geboren?|In which year was Richard Wagner born?|1813|y
In welchem Jahr wurde Giuseppe Verdi geboren?|In which year was Giuseppe Verdi born?|1813|y
In welchem Jahr wurde Franz Schubert geboren?|In which year was Franz Schubert born?|1797|y
In welchem Jahr wurde Mahatma Gandhi geboren?|In which year was Mahatma Gandhi born?|1869|y
In welchem Jahr wurde Winston Churchill geboren?|In which year was Winston Churchill born?|1874|y
In welchem Jahr wurde Abraham Lincoln geboren?|In which year was Abraham Lincoln born?|1809|y
In welchem Jahr wurde George Washington geboren?|In which year was George Washington born?|1732|y
In welchem Jahr wurde Napoleon Bonaparte geboren?|In which year was Napoleon Bonaparte born?|1769|y
In welchem Jahr wurde Martin Luther geboren?|In which year was Martin Luther born?|1483|y
In welchem Jahr wurde Otto von Bismarck geboren?|In which year was Otto von Bismarck born?|1815|y
In welchem Jahr wurde Konrad Adenauer geboren?|In which year was Konrad Adenauer born?|1876|y
In welchem Jahr wurde Nelson Mandela geboren?|In which year was Nelson Mandela born?|1918|y
In welchem Jahr wurde Alan Turing geboren?|In which year was Alan Turing born?|1912|y
In welchem Jahr wurde Ada Lovelace geboren?|In which year was Ada Lovelace born?|1815|y
In welchem Jahr wurde Alexander von Humboldt geboren?|In which year was Alexander von Humboldt born?|1769|y
In welchem Jahr wurde Carl Friedrich Gauß geboren?|In which year was Carl Friedrich Gauss born?|1777|y
In welchem Jahr erschien Cervantes’ „Don Quijote“ (erster Teil)?|In which year was the first part of Cervantes' "Don Quixote" published?|1605|y
In welchem Jahr erschien Goethes „Die Leiden des jungen Werthers“?|In which year was Goethe's "The Sorrows of Young Werther" published?|1774|y
In welchem Jahr erschien Goethes „Faust, Teil 1“?|In which year was Goethe's "Faust, Part One" published?|1808|y
In welchem Jahr erschien der erste Band der Grimmschen Märchen?|In which year was the first volume of Grimms' Fairy Tales published?|1812|y
In welchem Jahr erschien Mary Shelleys „Frankenstein“?|In which year was Mary Shelley's "Frankenstein" published?|1818|y
In welchem Jahr erschien Melvilles „Moby-Dick“?|In which year was Melville's "Moby-Dick" published?|1851|y
In welchem Jahr erschien Orwells „1984“?|In which year was Orwell's "1984" published?|1949|y
In welchem Jahr erschien Orwells „Farm der Tiere“?|In which year was Orwell's "Animal Farm" published?|1945|y
In welchem Jahr erschien Saint-Exupérys „Der kleine Prinz“?|In which year was Saint-Exupéry's "The Little Prince" published?|1943|y
In welchem Jahr erschien Tolkiens „Der Hobbit“?|In which year was Tolkien's "The Hobbit" published?|1937|y
In welchem Jahr erschien der erste Harry-Potter-Band?|In which year was the first Harry Potter book published?|1997|y
In welchem Jahr erschien Carrolls „Alice im Wunderland“?|In which year was Carroll's "Alice in Wonderland" published?|1865|y
In welchem Jahr erschien Bram Stokers „Dracula“?|In which year was Bram Stoker's "Dracula" published?|1897|y
In welchem Jahr erschien Umberto Ecos „Der Name der Rose“?|In which year was Umberto Eco's "The Name of the Rose" published?|1980|y
In welchem Jahr erschien Süskinds „Das Parfum“?|In which year was Süskind's "Perfume" published?|1985|y
In welchem Jahr erschien Astrid Lindgrens „Pippi Langstrumpf“?|In which year was Astrid Lindgren's "Pippi Longstocking" published?|1945|y
In welchem Jahr erschien Thomas Manns „Buddenbrooks“?|In which year was Thomas Mann's "Buddenbrooks" published?|1901|y
In welchem Jahr erschien Jane Austens „Stolz und Vorurteil“?|In which year was Jane Austen's "Pride and Prejudice" published?|1813|y
Wann wurde das Kolosseum in Rom eingeweiht?|When was the Colosseum in Rome inaugurated?|80|y
Wann wurde die Hagia Sophia (der heutige Bau) eingeweiht?|When was the present Hagia Sophia consecrated?|537|y
Wann fand die Schlacht im Teutoburger Wald (n. Chr.) statt?|When was the Battle of the Teutoburg Forest (AD)?|9|y
Wann wurde die Universität Heidelberg gegründet?|When was Heidelberg University founded?|1386|y
Wann wurde die Universität Freiburg gegründet?|When was the University of Freiburg founded?|1457|y
Wann fand der Große Brand von London statt?|When was the Great Fire of London?|1666|y
Wann zerstörte ein Erdbeben Lissabon?|When did an earthquake destroy Lisbon?|1755|y
Wann endete der Wiener Kongress?|When did the Congress of Vienna end?|1815|y
Wann fuhr die erste Eisenbahn in Deutschland (Nürnberg–Fürth)?|When did the first German railway (Nuremberg–Fürth) open?|1835|y
Wann wurde die erste Briefmarke der Welt ausgegeben?|When was the world's first postage stamp issued?|1840|y
Wann wurde das Rote Kreuz gegründet?|When was the Red Cross founded?|1863|y
Wann eröffnete die erste U-Bahn der Welt in London?|When did the world's first underground railway open in London?|1863|y
Wann wurde der erste Nobelpreis verliehen?|When were the first Nobel Prizes awarded?|1901|y
Wann wurde die NATO gegründet?|When was NATO founded?|1949|y
Wann fand die erste Tour de France statt?|When was the first Tour de France?|1903|y
Wann wurde der Völkerbund gegründet?|When was the League of Nations founded?|1920|y
Wann wurde die Deutsche Mark eingeführt?|When was the Deutsche Mark introduced?|1948|y
Wann gab es die erste direkte Wahl zum Europäischen Parlament?|When was the first direct election to the European Parliament?|1979|y
Wann trat der Vertrag von Maastricht in Kraft?|When did the Maastricht Treaty take effect?|1993|y
Wann wurde Hongkong an China zurückgegeben?|When was Hong Kong returned to China?|1997|y
Wann löste sich die Sowjetunion auf?|When was the Soviet Union dissolved?|1991|y
Wann wurde die Volksrepublik China ausgerufen?|When was the People's Republic of China proclaimed?|1949|y
Wann wurde der Staat Israel gegründet?|When was the State of Israel founded?|1948|y
Wann fanden die Olympischen Sommerspiele in München statt?|When were the Munich Summer Olympics held?|1972|y
Wann fand die Fußball-WM mit dem deutschen „Sommermärchen“ statt?|When did Germany host its "summer fairytale" World Cup?|2006|y
Wann gewann Deutschland seinen vierten WM-Titel?|When did Germany win its fourth World Cup?|2014|y
Wann wurde die erste SMS verschickt?|When was the first text message sent?|1992|y
Wann ging YouTube online?|When did YouTube go online?|2005|y
Wann wurde Facebook gegründet?|When was Facebook founded?|2004|y
Wann kam Windows 95 auf den Markt?|When was Windows 95 released?|1995|y
Wann stellte IBM seinen ersten Personal Computer (IBM PC) vor?|When did IBM introduce the IBM PC?|1981|y
Wann stellte Konrad Zuse die Z3 fertig?|When did Konrad Zuse complete the Z3?|1941|y
Wann erschien die erste Version von Linux?|When was the first version of Linux released?|1991|y
Wann erschien die erste Version von AutoCAD?|When was the first version of AutoCAD released?|1982|y
Wann wurde die Voyager-1-Sonde gestartet?|When was Voyager 1 launched?|1977|y
Wann wurde das James-Webb-Teleskop gestartet?|When was the James Webb telescope launched?|2021|y
Wann wurde Pluto der Planetenstatus aberkannt?|When did Pluto lose its planet status?|2006|y
Wann wurde der Planet Uranus entdeckt?|When was the planet Uranus discovered?|1781|y
Wann wurde der Neptun entdeckt?|When was Neptune discovered?|1846|y
Wann erschien der erste „Star Wars“-Film im Kino?|When did the first "Star Wars" film reach cinemas?|1977|y
Wann gründeten sich die Beatles unter diesem Namen?|When did the Beatles take that name?|1960|y
Wann fand das Woodstock-Festival statt?|When was the Woodstock festival?|1969|y
Wann wurde Elisabeth II. Königin?|When did Elizabeth II become queen?|1952|y
Wann wurde die Sagrada Família in Barcelona begonnen?|When was construction of the Sagrada Família begun?|1882|y
Wann wurde Brasília als Hauptstadt eingeweiht?|When was Brasília inaugurated as capital?|1960|y
Wann wurde Schloss Neuschwanstein begonnen?|When was construction of Neuschwanstein Castle begun?|1869|y
Wie hoch ist der Triglav in Slowenien?|How high is Triglav in Slovenia?|2864|m
Wie hoch ist der Mount Cook (Aoraki) in Neuseeland ungefähr?|About how high is Aoraki/Mount Cook?|3724|m
Wie hoch ist der Watzmann?|How high is the Watzmann?|2713|m
Wie hoch ist der Eiger?|How high is the Eiger?|3967|m
Wie hoch ist die Dufourspitze?|How high is the Dufourspitze?|4634|m
Wie hoch ist der Vesuv ungefähr?|About how high is Mount Vesuvius?|1281|m
Wie hoch ist der Ararat ungefähr?|About how high is Mount Ararat?|5137|m
Wie hoch ist der Ben Nevis?|How high is Ben Nevis?|1345|m
Wie hoch ist der Arber im Bayerischen Wald?|How high is the Great Arber?|1456|m
Wie hoch ist der Schauinsland bei Freiburg?|How high is the Schauinsland near Freiburg?|1284|m
Wie hoch ist der Fichtelberg ungefähr?|About how high is the Fichtelberg?|1215|m
Wie hoch ist der Feldberg im Taunus ungefähr?|About how high is the Great Feldberg in the Taunus?|879|m
Wie tief ist der Grand Canyon an der tiefsten Stelle ungefähr?|About how deep is the Grand Canyon at its deepest?|1850|m
Wie hoch ist der Angel-Wasserfall in Venezuela ungefähr?|About how high is Angel Falls?|979|m
Wie hoch ist der Triumphbogen in Paris ungefähr?|About how tall is the Arc de Triomphe?|50|m
Wie hoch ist der Petersdom mit Kuppel und Kreuz ungefähr?|About how tall is St. Peter's Basilica?|137|m
Wie hoch ist die Christusstatue in Rio ohne Sockel?|How tall is Christ the Redeemer without the pedestal?|30|m
Wie hoch ist der CN Tower in Toronto ungefähr?|About how tall is the CN Tower?|553|m
Wie hoch ist der Stuttgarter Fernsehturm ungefähr?|About how tall is the Stuttgart TV Tower?|217|m
Wie hoch ist der Gateway Arch in St. Louis?|How tall is the Gateway Arch?|192|m
Wie lang ist die Mosel ungefähr?|About how long is the Moselle?|544|km
Wie lang ist der Main ungefähr?|About how long is the Main?|527|km
Wie lang ist der Neckar ungefähr?|About how long is the Neckar?|362|km
Wie lang ist die Seine ungefähr?|About how long is the Seine?|775|km
Wie lang ist der Ganges ungefähr?|About how long is the Ganges?|2525|km
Wie lang ist der Mekong ungefähr?|About how long is the Mekong?|4350|km
Wie lang ist die Oder ungefähr?|About how long is the Oder?|840|km
Wie lang ist die Weser ungefähr?|About how long is the Weser?|452|km
Wie lang ist der Po ungefähr?|About how long is the Po?|652|km
Wie lang ist die Ringstrecke Nürburgring-Nordschleife ungefähr?|About how long is the Nürburgring Nordschleife?|20.8|km
Wie viele Stufen führen ungefähr auf den Südturm des Kölner Doms?|About how many steps lead up the south tower of Cologne Cathedral?|533|
Wie viele Inseln bilden den Bundesstaat Hawaii als große Hauptinseln?|How many main islands make up Hawaii?|8|
Wie viele Zeitzonen-Stunden umfasst eine volle Erdumdrehung?|How many one-hour time zones make a full rotation?|24|
Wie viele Längengrade dreht sich die Erde in einer Stunde?|How many degrees of longitude does Earth turn in one hour?|15|
Auf wie viel Grad Breite liegt der nördliche Polarkreis ungefähr?|At about what latitude is the Arctic Circle?|66.5|
Um wie viel Grad ist die Erdachse ungefähr geneigt?|By about how many degrees is Earth's axis tilted?|23.4|
Wie hoch ist die Fluchtgeschwindigkeit der Erde ungefähr (km pro Sekunde)?|About what is Earth's escape velocity (km per second)?|11.2|
Wie groß ist die Fallbeschleunigung auf der Erde ungefähr (m/s²)?|About what is gravitational acceleration on Earth (m/s²)?|9.81|
Wie viel wiegt ein Liter Wasser ungefähr?|About what does a litre of water weigh?|1|kg
Wie viele Kilogramm wiegt ein Kubikmeter Wasser ungefähr?|About how many kilograms does a cubic metre of water weigh?|1000|kg
Welche Dichte hat Eisen ungefähr (g/cm³)?|About what is the density of iron (g/cm³)?|7.87|
Welche Dichte hat Gold ungefähr (g/cm³)?|About what is the density of gold (g/cm³)?|19.3|
Welchen pH-Wert hat reines Wasser bei 25 Grad?|What is the pH of pure water at 25 degrees?|7|
Wie viele Karat hat reines Gold?|How many carats is pure gold?|24|
Bei wie viel Grad hat Wasser seine größte Dichte?|At what temperature is water densest?|4|°C
Bei wie viel Grad Fahrenheit gefriert Wasser?|At what Fahrenheit temperature does water freeze?|32|
Wie viele Hertz hat der Kammerton a üblicherweise?|What is the usual frequency of concert pitch A in hertz?|440|
Wie viele Halbtöne hat eine Oktave?|How many semitones are in an octave?|12|
Wie viele Zeilen hat ein Notensystem?|How many lines does a musical staff have?|5|
Wie viele Musketiere gehen im Titel von Dumas’ Roman vor?|How many musketeers are in the title of Dumas' novel?|3|
In wie vielen Tagen reist Phileas Fogg bei Jules Verne um die Welt?|In how many days does Phileas Fogg travel around the world?|80|
Wie viele Meilen unter dem Meer führt Jules Vernes Titel (in Tausend)?|How many thousand leagues are in Jules Verne's undersea title?|20|
Wie viele Sonette Shakespeares wurden in der Ausgabe von 1609 gedruckt?|How many Shakespeare sonnets were printed in the 1609 edition?|154|
Wie viele Zeichen hat eine IBAN in Deutschland?|How many characters does a German IBAN have?|22|
Wie viele Bit hat eine IPv4-Adresse?|How many bits are in an IPv4 address?|32|
Wie viele Bit hat eine IPv6-Adresse?|How many bits are in an IPv6 address?|128|
Wie viele Zeichen umfasst der ursprüngliche ASCII-Code?|How many characters does original ASCII define?|128|
Welchen Standardport nutzt HTTPS?|Which default port does HTTPS use?|443|
Wie viele Spalten hat das Periodensystem in der üblichen Darstellung (Gruppen)?|How many groups does the periodic table have?|18|
Wie viele Perioden hat das Periodensystem?|How many periods does the periodic table have?|7|
Wie viele Elemente umfasst das Periodensystem (Stand 2026)?|How many elements are in the periodic table (as of 2026)?|118|
Wie viele Sternbilder unterscheidet die Internationale Astronomische Union?|How many constellations does the IAU recognise?|88|
Wie viele Tierkreiszeichen kennt die Astrologie?|How many signs does the western zodiac have?|12|
Wie viele Amtssprachen haben die Vereinten Nationen?|How many official languages does the UN have?|6|
Wie viele ständige Mitglieder hat der UN-Sicherheitsrat?|How many permanent members has the UN Security Council?|5|
Wie viele Länder der EU hatten 2002 das Euro-Bargeld eingeführt?|How many EU countries introduced euro cash in 2002?|12|
Wie viele verschiedene Euro-Münzen gibt es im regulären Satz?|How many different coins are in the standard euro set?|8|
Wie viele Artikel hat der Grundrechtskatalog des Grundgesetzes (Artikel 1 bis …)?|The German Basic Law's fundamental rights run from Article 1 to which article?|19|
Wie viele Felder hat ein Sudoku?|How many cells does a sudoku have?|81|
Wie viele Augen liegen auf gegenüberliegenden Würfelseiten zusammen?|What do opposite faces of a die add up to?|7|
Wie viele Steine hat ein klassisches Domino-Spiel bis Doppel-Sechs?|How many tiles are in a double-six domino set?|28|
Wie viele Felder hat ein Dame-Brett im internationalen Damespiel?|How many squares does an international draughts board have?|100|
Wie viele Buchstaben hat das Wort „Donaudampfschiff“?|How many letters does the German word "Donaudampfschiff" have?|16|
Wie viele Minuten dauert ein Handballspiel bei Erwachsenen?|How many minutes is an adult handball match?|60|
Wie viele Sätze braucht man beim Grand-Slam-Herrentennis zum Sieg?|How many sets win a men's Grand Slam tennis match?|3|
Bis zu wie vielen Punkten geht ein Satz im Tischtennis?|To how many points is a table tennis game played?|11|
Wie viele Disziplinen hat der Zehnkampf?|How many events are in a decathlon?|10|
Wie viele Disziplinen hat der Siebenkampf?|How many events are in a heptathlon?|7|
Wie viele Runden hat ein 10.000-Meter-Lauf auf der 400-Meter-Bahn?|How many laps of a 400 m track make 10,000 m?|25|
Wie hoch ist das Netz beim Herrenvolleyball (in Metern)?|How high is the net in men's volleyball (metres)?|2.43|m
Wie lang ist ein Tennisplatz?|How long is a tennis court?|23.77|m
Welche Ordnungszahl hat Bor?|What is the atomic number of boron?|5|
Welche Ordnungszahl hat Fluor?|What is the atomic number of fluorine?|9|
Welche Ordnungszahl hat Argon?|What is the atomic number of argon?|18|
Welche Ordnungszahl hat Chrom?|What is the atomic number of chromium?|24|
Welche Ordnungszahl hat Mangan?|What is the atomic number of manganese?|25|
Welche Ordnungszahl hat Nickel?|What is the atomic number of nickel?|28|
Welche Ordnungszahl hat Brom?|What is the atomic number of bromine?|35|
Welche Ordnungszahl hat Krypton?|What is the atomic number of krypton?|36|
Welche Ordnungszahl hat Wolfram?|What is the atomic number of tungsten?|74|
Welche Ordnungszahl hat Radium?|What is the atomic number of radium?|88|
Welche Ordnungszahl hat Neodym?|What is the atomic number of neodymium?|60|
Welche Ordnungszahl hat Xenon?|What is the atomic number of xenon?|54|
In welchem Jahr wurde Joseph Haydn geboren?|In which year was Joseph Haydn born?|1732|y
In welchem Jahr wurde Antonio Vivaldi geboren?|In which year was Antonio Vivaldi born?|1678|y
In welchem Jahr wurde Georg Friedrich Händel geboren?|In which year was George Frideric Handel born?|1685|y
In welchem Jahr wurde Johannes Brahms geboren?|In which year was Johannes Brahms born?|1833|y
In welchem Jahr wurde Max Planck geboren?|In which year was Max Planck born?|1858|y
In welchem Jahr wurde Johannes Kepler geboren?|In which year was Johannes Kepler born?|1571|y
In welchem Jahr wurde Nikolaus Kopernikus geboren?|In which year was Nicolaus Copernicus born?|1473|y
In welchem Jahr wurde Werner Heisenberg geboren?|In which year was Werner Heisenberg born?|1901|y
In welchem Jahr wurde Hermann Hesse geboren?|In which year was Hermann Hesse born?|1877|y
In welchem Jahr wurde Bertolt Brecht geboren?|In which year was Bertolt Brecht born?|1898|y
In welchem Jahr wurde Heinrich Heine geboren?|In which year was Heinrich Heine born?|1797|y
In welchem Jahr wurde Friedrich Nietzsche geboren?|In which year was Friedrich Nietzsche born?|1844|y
In welchem Jahr wurde Ernest Hemingway geboren?|In which year was Ernest Hemingway born?|1899|y
In welchem Jahr wurde Mark Twain geboren?|In which year was Mark Twain born?|1835|y
In welchem Jahr wurde Salvador Dalí geboren?|In which year was Salvador Dalí born?|1904|y
In welchem Jahr wurde Andy Warhol geboren?|In which year was Andy Warhol born?|1928|y
Wie viele Kilobyte sind ein Mebibyte (in KiB)?|How many KiB are in a MiB?|1024|
Wie viele Grad hat die Winkelsumme eines Vierecks?|What is the angle sum of a quadrilateral?|360|
Wie viele Flächen hat ein Dodekaeder?|How many faces does a dodecahedron have?|12|
Wie viele Ecken hat ein Würfel?|How many corners does a cube have?|8|
Was ist die Quadratwurzel aus 1764?|What is the square root of 1764?|42|
Was ergibt die Fakultät von 7?|What is 7 factorial?|5040|
Welche römische Zahl ist MCMLXXXIV in arabischen Ziffern?|What is MCMLXXXIV in Arabic numerals?|1984|
Wie viele Stück sind ein Gros?|How many items make a gross?|144|
Wie viele Jahre feiert man bei der goldenen Hochzeit?|How many years of marriage is a golden wedding?|50|
Wie viele Jahre feiert man bei der silbernen Hochzeit?|How many years of marriage is a silver wedding?|25|
Wie viele Tage hat der Februar in einem Gemeinjahr?|How many days has February in a common year?|28|Tage
Wie viele Wochen hat ein Jahr ungefähr (abgerundet)?|How many full weeks are in a year?|52|
Wie viele Felder in Rot und Schwarz plus Null hat ein europäisches Roulette?|How many pockets has a European roulette wheel?|37|
Wie viele Weiße Tasten hat ein normales Klavier?|How many white keys does a standard piano have?|52|
Wie viele Spieler hat eine Baseballmannschaft in der Verteidigung auf dem Feld?|How many fielders does a baseball team have on the field?|9|
Wie viele Spieler hat eine Feldhockeymannschaft auf dem Feld?|How many players per field hockey team are on the pitch?|11|
Wie viele Kegel stehen beim Bowling?|How many pins are used in ten-pin bowling?|10|
Wie viele Kegel stehen beim deutschen Kegeln?|How many pins are used in German skittles (Kegeln)?|9|
Wann wurde die Berliner Humboldt-Universität gegründet?|When was Humboldt University in Berlin founded?|1810|y
Wann wurde die Universität Wien gegründet?|When was the University of Vienna founded?|1365|y
Wann wurde die Universität Bologna der Überlieferung nach gegründet?|When was the University of Bologna traditionally founded?|1088|y
Wann wurde Rom der Sage nach gegründet (Jahr v. Chr.)?|In which year BC was Rome founded according to legend?|753|
Wann wurde die Schweizerische Eidgenossenschaft mit dem Bundesbrief begründet?|When was the Swiss Federal Charter signed?|1291|y
Wann erhielt Hamburg der Überlieferung nach den Freibrief für seinen Hafen?|When did Hamburg traditionally receive its harbour charter?|1189|y
Wann wurde der Westfälische Frieden geschlossen?|When was the Peace of Westphalia concluded?|1648|y
Wann fand der Prager Fenstersturz statt, der den Dreißigjährigen Krieg auslöste?|When was the Defenestration of Prague that started the Thirty Years' War?|1618|y
Wann wurde der Sturm auf die Bastille verübt?|When was the Storming of the Bastille?|1789|y
Wann fand die Völkerschlacht bei Leipzig statt?|When was the Battle of Leipzig?|1813|y
Wann fand das Hambacher Fest statt?|When did the Hambach Festival take place?|1832|y
Wann tagte erstmals die Frankfurter Nationalversammlung?|When did the Frankfurt Parliament first meet?|1848|y
Wann wurde die Sklaverei in den USA durch den 13. Verfassungszusatz abgeschafft?|When did the 13th Amendment abolish slavery in the US?|1865|y
Wann verkauften die Russen Alaska an die USA?|When did Russia sell Alaska to the US?|1867|y
Wann wurde die erste gesetzliche Krankenversicherung in Deutschland eingeführt?|When was statutory health insurance introduced in Germany?|1883|y
Wann wurde der Nord-Ostsee-Kanal eröffnet?|When was the Kiel Canal opened?|1895|y
Wann wurde die Wuppertaler Schwebebahn eröffnet?|When was the Wuppertal suspension railway opened?|1901|y
Wann wurde der ADAC unter seinem Vorläufernamen gegründet?|When was the German automobile club ADAC founded under its earlier name?|1903|y
Wann wurde das Grab des Tutanchamun entdeckt?|When was Tutankhamun's tomb discovered?|1922|y
Wann flog Charles Lindbergh allein nonstop über den Atlantik?|When did Charles Lindbergh fly solo nonstop across the Atlantic?|1927|y
Wann wurde die Golden Gate Bridge eröffnet?|When was the Golden Gate Bridge opened?|1937|y
Wann wurde die Währungsreform mit der D-Mark in den Westzonen durchgeführt?|When was the currency reform in western Germany?|1948|y
Wann trat das Grundgesetz in Kraft?|When did the German Basic Law take effect?|1949|y
Wann fand der Volksaufstand in der DDR am 17. Juni statt?|When was the East German uprising of 17 June?|1953|y
Wann wurde die Deutsche Bundeswehr gegründet?|When was the Bundeswehr established?|1955|y
Wann wurde John F. Kennedy ermordet?|When was John F. Kennedy assassinated?|1963|y
Wann wurde die erste Herztransplantation am Menschen durchgeführt?|When was the first human heart transplant?|1967|y
Wann wurde der Euro als Buchgeld eingeführt?|When was the euro introduced as book money?|1999|y
Wann wurde der Flughafen Berlin Brandenburg (BER) eröffnet?|When did Berlin Brandenburg Airport open?|2020|y
Wann wurde die Elbphilharmonie in Hamburg eröffnet?|When did the Elbphilharmonie in Hamburg open?|2017|y
Wann wurde die Mona Lisa aus dem Louvre gestohlen?|When was the Mona Lisa stolen from the Louvre?|1911|y
Wann wurde die Oper „Die Zauberflöte“ uraufgeführt?|When did The Magic Flute premiere?|1791|y
Wann wurde Beethovens 9. Sinfonie uraufgeführt?|When did Beethoven's Ninth Symphony premiere?|1824|y
Wann erfolgte die erste öffentliche Filmvorführung der Brüder Lumière in Paris?|When did the Lumière brothers hold their first public film screening in Paris?|1895|y
Wann wurde der erste Oscar verliehen?|When were the first Academy Awards presented?|1929|y
Wann erschien der Film „Metropolis“ von Fritz Lang?|When was Fritz Lang's Metropolis released?|1927|y
Wann wurde die erste „Tatort“-Folge gesendet?|When was the first episode of the German crime series Tatort broadcast?|1970|y
Wann wurde die „Tagesschau“ erstmals ausgestrahlt?|When was the German news show Tagesschau first broadcast?|1952|y
Wann wurde das Spiel „Tetris“ entwickelt?|When was the game Tetris developed?|1984|y
Wann wurde der Barcode erstmals an einer Supermarktkasse gescannt?|When was a barcode first scanned at a supermarket till?|1974|y
Wann wurde die erste E-Mail über das ARPANET verschickt?|When was the first email sent over ARPANET?|1971|y
Wann wurde Amazon gegründet?|When was Amazon founded?|1994|y
Wann wurde Twitter gestartet?|When was Twitter launched?|2006|y
Wann erschien die Programmiersprache Python in der ersten öffentlichen Version?|When was Python first publicly released?|1991|y
Wann wurde die Firma Autodesk gegründet?|When was Autodesk founded?|1982|y
Wann gründete Ferdinand Porsche sein Konstruktionsbüro in Stuttgart?|When did Ferdinand Porsche open his design office in Stuttgart?|1931|y
Wann wurde der VW Käfer in Deutschland zum letzten Mal gebaut?|When was the last VW Beetle built in Germany?|1978|y
Wie hoch ist der Lhotse?|How high is Lhotse?|8516|m
Wie hoch ist der Nanga Parbat?|How high is Nanga Parbat?|8126|m
Wie hoch ist die Annapurna I?|How high is Annapurna I?|8091|m
Wie hoch ist der Ortler?|How high is the Ortler?|3905|m
Wie hoch ist der Piz Bernina?|How high is Piz Bernina?|4049|m
Wie hoch ist der Dachstein (Hoher Dachstein)?|How high is the Hoher Dachstein?|2995|m
Wie hoch ist der Säntis?|How high is the Säntis?|2502|m
Wie hoch ist der Nebelhorn-Gipfel bei Oberstdorf ungefähr?|About how high is the Nebelhorn near Oberstdorf?|2224|m
Wie hoch ist der Belchen im Schwarzwald?|How high is the Belchen in the Black Forest?|1414|m
Wie hoch ist die Wasserkuppe in der Rhön?|How high is the Wasserkuppe in the Rhön?|950|m
Wie hoch ist der Kahle Asten im Sauerland ungefähr?|About how high is the Kahler Asten?|842|m
Wie hoch liegt das Stilfser Joch?|How high is the Stelvio Pass?|2757|m
Wie hoch liegt der Brennerpass?|How high is the Brenner Pass?|1370|m
Wie hoch liegt der Gotthardpass?|How high is the Gotthard Pass?|2106|m
Wie hoch liegt der Col de l'Iseran?|How high is the Col de l'Iseran?|2764|m
Wie hoch liegt der Timmelsjoch-Pass ungefähr?|About how high is the Timmelsjoch pass?|2474|m
Wie hoch ist der Shanghai Tower?|How tall is the Shanghai Tower?|632|m
Wie hoch ist der Messeturm in Frankfurt ungefähr?|About how tall is the Messeturm in Frankfurt?|257|m
Wie hoch ist der Commerzbank Tower in Frankfurt ohne Antenne ungefähr?|About how tall is the Commerzbank Tower without its antenna?|259|m
Wie hoch ist die Frauenkirche in Dresden ungefähr?|About how tall is the Frauenkirche in Dresden?|91|m
Wie hoch ist das Freiburger Münster (Turm)?|How tall is the tower of Freiburg Minster?|116|m
Wie hoch ist der Big-Ben-Turm (Elizabeth Tower) ungefähr?|About how tall is the Elizabeth Tower?|96|m
Wie lang ist der Mississippi ungefähr?|About how long is the Mississippi?|3770|km
Wie lang ist der Kongo ungefähr?|About how long is the Congo River?|4700|km
Wie lang ist die Isar ungefähr?|About how long is the Isar?|295|km
Wie lang ist der Inn ungefähr?|About how long is the Inn?|517|km
Wie lang ist die Ruhr ungefähr?|About how long is the Ruhr?|219|km
Wie lang ist der Tiber ungefähr?|About how long is the Tiber?|405|km
Wie lang ist die Rhône ungefähr?|About how long is the Rhône?|810|km
Wie lang ist die Chinesische Mauer mit allen Abschnitten laut offizieller Vermessung ungefähr?|About how long is the Great Wall with all its sections?|21196|km
Wie lang ist die Öresundbrücke ungefähr (Meter)?|About how long is the Øresund Bridge?|7845|m
Wie lang ist der Brenner-Basistunnel samt Umfahrung Innsbruck geplant (km)?|How long is the Brenner Base Tunnel planned to be including the Innsbruck bypass?|64|km
Wie weit ist es ungefähr in Luftlinie von Hamburg nach München?|About how far is it from Hamburg to Munich as the crow flies?|612|km
Wie weit ist es ungefähr in Luftlinie von Berlin nach Rom?|About how far is it from Berlin to Rome as the crow flies?|1184|km
Wie weit ist es ungefähr in Luftlinie von Berlin nach Moskau?|About how far is it from Berlin to Moscow as the crow flies?|1610|km
Wie weit ist es ungefähr in Luftlinie von Frankfurt nach New York?|About how far is it from Frankfurt to New York as the crow flies?|6200|km
Wie weit ist es ungefähr in Luftlinie von London nach Sydney?|About how far is it from London to Sydney as the crow flies?|16990|km
Wie groß ist die Fläche Baden-Württembergs ungefähr?|About how large is Baden-Württemberg?|35750|km²
Wie groß ist die Fläche Italiens ungefähr?|About how large is Italy?|301000|km²
Wie groß ist die Fläche Spaniens ungefähr?|About how large is Spain?|506000|km²
Wie groß ist die Fläche Polens ungefähr?|About how large is Poland?|313000|km²
Wie groß ist die Fläche der Niederlande ungefähr?|About how large are the Netherlands?|41500|km²
Wie groß ist die Fläche Islands ungefähr?|About how large is Iceland?|103000|km²
Wie groß ist die Fläche Japans ungefähr?|About how large is Japan?|378000|km²
Wie viele Stufen hat die Spanische Treppe in Rom ungefähr?|About how many steps do the Spanish Steps have?|135|
Wie viele Säulen hatte der Parthenon außen ringsum?|How many columns surrounded the outside of the Parthenon?|46|
Wie viele Tore hat das Brandenburger Tor (Durchfahrten)?|How many passageways does the Brandenburg Gate have?|5|
Wie viele Sterne hat die chinesische Nationalflagge?|How many stars are on the Chinese flag?|5|
Wie viele Provinzen hat Kanada?|How many provinces does Canada have?|10|
Wie viele Regierungsbezirke hat Baden-Württemberg?|How many administrative regions does Baden-Württemberg have?|4|
Wie viele Bezirke hat Berlin?|How many boroughs does Berlin have?|12|
Wie viele Bezirke hat Wien?|How many districts does Vienna have?|23|
Wie viele Arrondissements hat Paris?|How many arrondissements does Paris have?|20|
Wie viele Länder grenzen an Österreich?|How many countries border Austria?|8|
Wie viele Länder grenzen an die Schweiz?|How many countries border Switzerland?|5|
Wie viele Länder grenzen an Frankreich in Europa?|How many countries border France in Europe?|8|
Wie viele Knochen hat eine menschliche Hand einschließlich Handwurzel?|How many bones are in a human hand including the wrist?|27|
Wie viele Brustwirbel hat der Mensch normalerweise?|How many thoracic vertebrae does a human normally have?|12|
Wie viele Lendenwirbel hat der Mensch normalerweise?|How many lumbar vertebrae does a human normally have?|5|
Wie viele Paare Hirnnerven hat der Mensch?|How many pairs of cranial nerves do humans have?|12|
Wie viele Tentakel und Arme hat ein Kalmar zusammen?|How many arms and tentacles does a squid have in total?|10|
Wie viele Tage brütet ein Haushuhn ungefähr seine Eier aus?|About how many days does a hen incubate her eggs?|21|Tage
Wie viele Monde hat der Mars?|How many moons does Mars have?|2|
Wie viele Jahre braucht Uranus ungefähr für einen Umlauf um die Sonne?|About how many years does Uranus take to orbit the Sun?|84|
Wie viele Jahre liegen ungefähr zwischen zwei Erscheinungen des Halleyschen Kometen?|About how many years pass between appearances of Halley's Comet?|76|
Wie viele Jahre dauert ein Sonnenfleckenzyklus ungefähr?|About how many years does a sunspot cycle last?|11|
Wie viele Menschen haben bisher den Mond betreten?|How many people have walked on the Moon?|12|
Wie viele Liter fasst ein Barrel Öl ungefähr?|About how many litres are in a barrel of oil?|159|
Wie viele Gramm hat ein englisches Pfund (lb) ungefähr?|About how many grams are in a pound (lb)?|454|g
Wie viele Ar hat ein Hektar?|How many ares are in a hectare?|100|
Wie viele Milliliter hat ein US-Gallon ungefähr?|About how many millilitres are in a US gallon?|3785|
Wie viele Sekunden hat eine Stunde?|How many seconds are in an hour?|3600|
Wie viele Jahre sind ein Jahrtausend?|How many years are in a millennium?|1000|
Wie viele Felder hat ein Go-Brett an Schnittpunkten (Standardgröße)?|How many intersections does a standard Go board have?|361|
Wie viele Spielsteine hat jeder Spieler beim Backgammon?|How many checkers does each player have in backgammon?|15|
Wie viele Karten hat ein UNO-Spiel klassisch?|How many cards are in a classic UNO deck?|108|
Wie viele Felder hat das Spielfeld von Monopoly?|How many spaces are on a Monopoly board?|40|
Wie viele Kugeln liegen beim Poolbillard 8-Ball auf dem Tisch, mit der weißen?|How many balls are on the table in 8-ball pool, including the cue ball?|16|
Wie viele Etappen hat die Tour de France üblicherweise?|How many stages does the Tour de France usually have?|21|
Wie viele Spieler hat ein Eishockeyteam gleichzeitig auf dem Eis, mit Torwart?|How many players does an ice hockey team have on the ice, goalie included?|6|
Wie viele Spieler hat eine Wasserballmannschaft im Wasser?|How many players does a water polo team have in the water?|7|
Wie viele Meter lang ist der Hürdensprint der Frauen bei Olympia?|How many metres is the women's sprint hurdles at the Olympics?|100|m
Wie viele Kilometer wird beim Ironman Rad gefahren (ungefähr)?|About how many kilometres is the Ironman bike leg?|180|km
Wie viele Minuten dauert ein Eishockeyspiel in reiner Spielzeit?|How many minutes of playing time are in an ice hockey game?|60|
Wie breit ist ein Badmintonfeld im Doppel (Meter)?|How wide is a doubles badminton court in metres?|6.1|m
Wie viele Stacheln hat ein erwachsener Igel ungefähr?|About how many spines does an adult hedgehog have?|7000|
Wie viele Kilogramm wiegt ein ausgewachsener Afrikanischer Elefantenbulle ungefähr?|About how many kilograms does an adult male African elephant weigh?|6000|kg
Wie viele Meter lang kann ein Blauwal werden?|How many metres long can a blue whale grow?|33|m
Wie viele Zähne hat ein erwachsener Hund?|How many teeth does an adult dog have?|42|
Wie viele Zähne hat eine erwachsene Katze?|How many teeth does an adult cat have?|30|
Wie viele Gramm wiegt ein Straußenei ungefähr?|About how many grams does an ostrich egg weigh?|1500|g
Wie viele Kilometer pro Stunde erreicht ein Wanderfalke im Sturzflug?|How many km/h does a peregrine falcon reach in a dive?|320|km/h
Wie viele Stunden schläft ein Faultier in freier Natur pro Tag?|How many hours a day does a sloth sleep in the wild?|10|
Wie oft schlägt eine Honigbiene pro Sekunde mit den Flügeln?|How many times per second does a honeybee beat its wings?|230|
Wie alt kann ein Grönlandhai nach Schätzung von Forschern werden?|How old can a Greenland shark get according to researchers?|400|
Wie viele Augen hat eine Kreuzspinne?|How many eyes does a garden cross spider have?|8|
Wie viele Knochen hat ein Neugeborenes ungefähr?|About how many bones does a newborn have?|300|
Wie oft schlägt ein menschliches Herz pro Tag?|How many times does a human heart beat per day?|100000|
Wie viele Muskeln hat der Mensch ungefähr?|About how many muscles does a human have?|650|
Wie viele Haare darf man pro Tag verlieren, ohne dass es auffällig ist?|How many hairs may you lose per day without it being unusual?|100|
Wie viele Gramm wiegt ein Gehirn ungefähr?|About how many grams does a brain weigh?|1350|g
Wie oft blinzelt ein Mensch pro Minute?|How many times per minute does a person blink?|15|
Wie viele Kilometer lang ist der Rhein?|How many kilometres long is the Rhine?|1233|km
Wie viele Quadratkilometer groß ist der Bodensee?|How many square kilometres is Lake Constance?|536|km²
Wie viele Kilometer lang war die Berliner Mauer rund um West-Berlin?|How many kilometres long was the Berlin Wall around West Berlin?|155|km
Wie viele Jahre stand die Berliner Mauer?|For how many years did the Berlin Wall stand?|28|
Wie viele Minuten braucht das Licht von der Sonne zur Erde?|How many minutes does light take from the Sun to the Earth?|8|
Wie viele Kilometer fliegt die Raumstation ISS über der Erde?|How many kilometres above the Earth does the ISS fly?|400|km
Wie viele Minuten braucht die ISS für eine Runde um die Erde?|How many minutes does the ISS need for one orbit of the Earth?|92|
Wie viele Seen hat Finnland?|How many lakes does Finland have?|188000|
Wie viel Grad unter null zeigte die kälteste Wetterstation der Welt?|How many degrees below zero did the coldest weather station in the world measure?|89|
Aus wie vielen Millionen Steinblöcken besteht die Cheopspyramide?|Of how many million stone blocks does the Great Pyramid of Giza consist?|2.3|
Wie viele Meter lang war die Titanic?|How many metres long was the Titanic?|269|m
Wie viele Meter lang war das Luftschiff Hindenburg?|How many metres long was the airship Hindenburg?|245|m
Wie viele Kilometer lang ist der Eurotunnel?|How many kilometres long is the Channel Tunnel?|50|km
Wie schnell flog die Concorde im Reiseflug?|How fast did Concorde fly at cruising speed?|2180|km/h
Wie viele Meter Spannweite hat ein Airbus A380?|How many metres is the wingspan of an Airbus A380?|80|m
Wie schnell fuhr der ICE bei seiner Rekordfahrt 1988?|How fast was the ICE on its record run in 1988?|407|km/h
Wie viele Meter lang ist ein Marathon?|How many metres long is a marathon?|42195|m
Wie viele Buchstabensteine hat die deutsche Ausgabe von Scrabble?|How many letter tiles does the German edition of Scrabble have?|102|
Wie viele Stunden hat ein Jahr mit 365 Tagen?|How many hours does a year of 365 days have?|8760|
Wie viele Gramm wiegt ein Blatt Druckerpapier im Format A4?|How many grams does a sheet of A4 printer paper weigh?|5|g
Wie viele Zentimeter hoch hängt ein Basketballkorb?|How many centimetres high is a basketball hoop?|305|cm
Wie viele Liter Wasser passen in ein olympisches Schwimmbecken?|How many litres of water fit into an Olympic swimming pool?|2500000|l
Wie viele Zentimeter weit sprang Mike Powell bei seinem Weltrekord von 1991?|How many centimetres did Mike Powell jump for his 1991 world record?|895|cm
Wie viele Zentimeter hoch ist der Weltrekord im Hochsprung der Männer?|How many centimetres is the men's high jump world record?|245|cm
Wie viele Zentimeter groß war Robert Wadlow, der größte Mensch der Geschichte?|How many centimetres tall was Robert Wadlow, the tallest person in history?|272|cm
Wie viele Jahre alt wurde Jeanne Calment, der älteste Mensch der Geschichte?|How many years old did Jeanne Calment, the oldest person in history, become?|122|
Wie viele Möglichkeiten gibt es, sechs gleiche LEGO-Steine mit acht Noppen zu verbinden?|How many ways are there to combine six identical eight-stud LEGO bricks?|915103765|
"""
