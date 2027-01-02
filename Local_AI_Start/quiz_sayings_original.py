"""Sayings of "Redensarten" in their original language and script, with the country flag.

The originals are written by Claude and not checked by native speakers. A saying without a reliably
known original wording is simply not listed; only the flag is shown for it.
One line per saying: German saying as in quiz_sayings_data|original wording.
"""
from __future__ import annotations

import quiz_sayings_more as more
from quiz_sayings import entries

ORIGINALS = """
Schau ma mal, dann seh ma schon.|Schau ma mal, dann seh ma scho.
Das geht sich nicht aus.|Des geht si ned aus.
Passt schon.|Passt scho.
Das ist mir powidl.|Des is ma powidl.
Er ist ein Adabei.|Er is a Adabei.
Den Schmäh führen.|An Schmäh führen.
Den Fünfer und das Weggli haben wollen.|De Föifer und s Weggli wele ha.
Das ist Hans was Heiri.|Das isch Hans was Heiri.
Es hat, solange es hat.|Es hät, solangs hät.
Den Rank finden.|De Rank finde.
Die Faust im Sack machen.|D Fuuscht im Sack mache.
Ich habe die Kakerlake.|J'ai le cafard.
Die Karotten sind gekocht.|Les carottes sont cuites.
Den Pfirsich haben.|Avoir la pêche.
Kommen wir auf unsere Schafe zurück.|Revenons à nos moutons.
Jemandem ein Kaninchen setzen.|Poser un lapin à quelqu'un.
Eine Katze im Hals haben.|Avoir un chat dans la gorge.
Wenn die Hühner Zähne haben.|Quand les poules auront des dents.
In die Äpfel fallen.|Tomber dans les pommes.
Das kostet die Haut vom Hintern.|Ça coûte la peau des fesses.
Andere Katzen zu peitschen haben.|Avoir d'autres chats à fouetter.
Ein Haar in der Hand haben.|Avoir un poil dans la main.
In den Mund des Wolfes!|In bocca al lupo!
Nicht jeder Krapfen wird mit Loch.|Non tutte le ciambelle riescono col buco.
Schinken über den Augen haben.|Avere il prosciutto sugli occhi.
Wer langsam geht, geht gesund und kommt weit.|Chi va piano va sano e va lontano.
Mir springt die Fliege an die Nase.|Mi salta la mosca al naso.
Alles endet bei Kringeln und Wein.|Tutto finisce a tarallucci e vino.
Wie die Petersilie sein.|Essere come il prezzemolo.
Wie der Käse auf den Makkaroni.|Come il cacio sui maccheroni.
Du hast das warme Wasser entdeckt.|Hai scoperto l'acqua calda.
Die Scheune zumachen, wenn die Ochsen weg sind.|Chiudere la stalla quando i buoi sono scappati.
Zwei Tauben mit einer Saubohne fangen.|Prendere due piccioni con una fava.
Keine Haare auf der Zunge haben.|No tener pelos en la lengua.
Brot mit Brot ist das Essen der Dummen.|Pan con pan, comida de tontos.
Jemandem das Haar nehmen.|Tomarle el pelo a alguien.
Die Milch sein.|Ser la leche.
Im Truthahnalter sein.|Estar en la edad del pavo.
Verlorener als ein Krake in einer Garage.|Estar más perdido que un pulpo en un garaje.
In Babia sein.|Estar en Babia.
Jedem Schwein kommt sein Sankt Martin.|A cada cerdo le llega su San Martín.
Jemandem Kürbisse geben.|Dar calabazas a alguien.
Sein August machen.|Hacer su agosto.
Ein Brot unter dem Arm mitbringen.|Venir con un pan debajo del brazo.
Ein Auge aus dem Gesicht kosten.|Costar un ojo de la cara.
Der Ananas sein.|Ser la piña.
Zwischen Schwert und Wand stehen.|Estar entre la espada y la pared.
Äffchen auf dem Dachboden haben.|Ter macaquinhos no sótão.
Das gibt Wasser bis zum Bart.|Dar água pela barba.
Mit den Ölen sein.|Estar com os azeites.
Zum Steak gemacht sein.|Estar feito ao bife.
Hol dein Pferdchen aus dem Regen.|Tira o cavalinho da chuva.
Viele Jahre Hähnchen gewendet haben.|Muitos anos a virar frangos.
Viel Blech haben.|Ter muita lata.
Frösche schlucken.|Engolir sapos.
Jetzt kommt der Affe aus dem Ärmel.|Nu komt de aap uit de mouw.
Als ob ein Engel auf deine Zunge pinkelt.|Alsof er een engeltje over je tong piest.
Für Speck und Bohnen mitmachen.|Voor spek en bonen meedoen.
Jetzt bricht mir der Holzschuh.|Nu breekt mijn klomp.
Mit den Händen im Haar sitzen.|Met de handen in het haar zitten.
Die Katze aus dem Baum schauen.|De kat uit de boom kijken.
Mit der Tür ins Haus fallen.|Met de deur in huis vallen.
Ein Äpfelchen für den Durst aufheben.|Een appeltje voor de dorst bewaren.
Erdnussbutter!|Helaas, pindakaas!
Es regnet Katzen und Hunde.|It's raining cats and dogs.
Bob ist dein Onkel.|Bob's your uncle.
Das ist nicht meine Tasse Tee.|That's not my cup of tea.
Kohlen nach Newcastle tragen.|To carry coals to Newcastle.
Einen Penny ausgeben gehen.|To spend a penny.
Über dem Mond sein.|To be over the moon.
Die Bohnen verschütten.|To spill the beans.
Einen Schraubenschlüssel ins Getriebe werfen.|To throw a spanner in the works.
Um den Busch herum schlagen.|To beat about the bush.
So richtig wie Regen sein.|To be as right as rain.
Voll von Bohnen sein.|To be full of beans.
Ein Stück Kuchen.|A piece of cake.
Einmal in einem blauen Mond.|Once in a blue moon.
Möge die Straße sich erheben, um dir zu begegnen.|May the road rise up to meet you.
Was ist die Geschichte?|What's the story?
Es gibt keine Fremden, nur Freunde, die du noch nicht kennst.|There are no strangers here, only friends you haven't yet met.
Er würde einem Topf die Ohren abreden.|He'd talk the ears off a pot.
Der Craic war gewaltig.|The craic was mighty.
Es ist keine Kuh auf dem Eis.|Det är ingen ko på isen.
Keine Kuh auf dem Eis.|Ingen ko på isen.
Auf einem Krabbenbrot hereingleiten.|Glida in på en räkmacka.
In ein Krabbenbrot hineingleiten.|Glida in på en räkmacka.
Jetzt hast du in den blauen Schrank geschissen.|Nu har du skitit i det blå skåpet.
Wie die Katze um den heißen Brei gehen.|Gå som katten kring het gröt.
Eulen im Moor ahnen.|Ana ugglor i mossen.
Das ist ganz Texas.|Det er helt Texas.
In den Spinat getreten sein.|Å ha tråkket i spinaten.
Mitten in die Butterdose treffen.|Å treffe midt i smørøyet.
Mitten im Butterauge sein.|Å være midt i smørøyet.
Es gibt kein schlechtes Wetter, nur schlechte Kleidung.|Det finnes ikke dårlig vær, bare dårlige klær.
Eulen im Moos.|Ugler i mosen.
Es bläst ein halber Pelikan.|Det blæser en halv pelikan.
Keine Kuh auf dem Eis, solange der Hintern an Land ist.|Der er ingen ko på isen, så længe rumpen er i land.
Mit dem Bart im Briefkasten stecken.|At stå med skægget i postkassen.
Da ist eine Eule im Moos.|Der er ugler i mosen.
Da ist eine Eule im Moor.|Der er ugler i mosen.
Aus der Fliege einen Stier machen.|Tehdä kärpäsestä härkänen.
Mit dem Finger im Mund sein.|Olla sormi suussa.
Eigenes Land Erdbeere, fremdes Land Blaubeere.|Oma maa mansikka, muu maa mustikka.
Das lief nicht wie in Strömsö.|Ei mennyt niin kuin Strömsössä.
Wer alte Dinge erinnert, den soll man mit einem Stock stechen.|Joka vanhoja muistaa, sitä tikulla silmään.
Die Katze auf den Tisch heben.|Nostaa kissa pöydälle.
Ich komme ganz vom Berg.|Ég kem alveg af fjöllum.
Die Rosine am Ende des Hotdogs.|Rúsínan í pylsuendanum.
Das wird sich schon regeln.|Þetta reddast.
Nicht mein Zirkus, nicht meine Affen.|Nie mój cyrk, nie moje małpy.
Ein Film ist mir gerissen.|Urwał mi się film.
Mit der Hacke in die Sonne gehen.|Porywać się z motyką na słońce.
Fliegen in der Nase haben.|Mieć muchy w nosie.
Jemandem Makkaroni auf die Ohren wickeln.|Nawijać komuś makaron na uszy.
Ein Brötchen mit Butter.|Bułka z masłem.
Vom Regen unter die Dachrinne.|Z deszczu pod rynnę.
Der Elefant hat ihm aufs Ohr getreten.|Słoń mu nadepnął na ucho.
Schlangen in der Tasche haben.|Mieć węża w kieszeni.
Ruf den Wolf nicht aus dem Wald.|Nie wywołuj wilka z lasu.
Das ist für mich ein spanisches Dorf.|To je pro mě španělská vesnice.
Mach keine Kuh aus dir.|Nedělej ze sebe vola.
Ich habe das auf der Salami.|Mám to na salámu.
Er hat Butter auf dem Kopf.|Má máslo na hlavě.
Ohne Arbeit gibt es keine Kuchen.|Bez práce nejsou koláče.
Gebratene Tauben fliegen dir nicht in den Mund.|Pečení holubi nelítají do huby.
Jemandem kleine Ochsen an die Nase hängen.|Věšet někomu bulíky na nos.
Mantel nach dem Regen.|Eső után köpönyeg.
Wer früh aufsteht, findet Gold.|Ki korán kel, aranyat lel.
Das ist nicht mein Tisch.|Ez nem az én asztalom.
Viele Gänse besiegen das Schwein.|Sok lúd disznót győz.
Wer Kleines nicht schätzt, verdient das Große nicht.|Aki a kicsit nem becsüli, a nagyot nem érdemli.
Du reibst die Minze.|Freci menta.
Jemanden mit dem Zucker nehmen.|A lua pe cineva cu zăhărelul.
Verkaufe dem Gärtner keine Gurken.|Nu vinde castraveți grădinarului.
Wie die Gans durch das Wasser.|Ca gâsca prin apă.
Aus dem Brunnen in den See fallen.|A cădea din lac în puț.
Er hat Spatzen im Kopf.|Are păsărele la cap.
Grüne Pferde an den Wänden.|Cai verzi pe pereți.
Tropfen für Tropfen wird ein See.|Капка по капка – вир става.
Er macht aus dem Floh einen Büffel.|Прави от бълхата бивол.
Er schlägt Wasser im Mörser.|Κοπανάει νερό στο γουδί.
Er isst Holz.|Τρώει ξύλο.
Du hast es zu Meer gemacht.|Τα έκανες θάλασσα.
Hunde sind angebunden mit Würsten.|Εκεί δένουν τα σκυλιά με τα λουκάνικα.
Lieber fünf in der Hand als zehn und warten.|Κάλλιο πέντε και στο χέρι, παρά δέκα και καρτέρει.
Jemandem in den Ohren Flöhe setzen.|Βάζω ψύλλους στ' αυτιά.
Die Kamele sehen den eigenen Höcker nicht.|Η καμήλα δεν βλέπει την καμπούρα της.
Die Zunge hat keine Knochen.|Dilin kemiği yok.
Eine Tasse Kaffee wird vierzig Jahre nicht vergessen.|Bir fincan kahvenin kırk yıl hatırı vardır.
Gesundheit deiner Hand!|Eline sağlık!
Lass es leicht sein.|Kolay gelsin.
Er ist vom Regen geflohen und in den Hagel geraten.|Yağmurdan kaçarken doluya tutuldu.
Im eigenen Fett braten.|Kendi yağıyla kavrulmak.
Der Esel stirbt, sein Sattel bleibt.|Eşek ölür, kalır semeri.
Bügle meinen Kopf nicht.|Kafamı ütüleme.
Die Trauben schwärzen sich, indem sie einander ansehen.|Üzüm üzüme baka baka kararır.
Ich hänge dir keine Nudeln an die Ohren.|Я тебе лапшу на уши не вешаю.
Nudeln an die Ohren hängen.|Вешать лапшу на уши.
Wenn der Krebs auf dem Berg pfeift.|Когда рак на горе свистнет.
Ohne Flaum, ohne Feder!|Ни пуха ни пера!
Die erste Plinse wird ein Klumpen.|Первый блин комом.
Die Arbeit ist kein Wolf, sie läuft nicht in den Wald.|Работа не волк – в лес не убежит.
Sich in die Galosche setzen.|Сесть в калошу.
Aus der Fliege einen Elefanten blasen.|Делать из мухи слона.
Er ist nicht in seinem Teller.|Он не в своей тарелке.
Ich zeige dir, wo die Krebse überwintern.|Я тебе покажу, где раки зимуют.
Hundert Freunde sind besser als hundert Rubel.|Не имей сто рублей, а имей сто друзей.
Die Seele ist in die Fersen gerutscht.|Душа ушла в пятки.
Mein Haus steht am Rand.|Моя хата скраю.
In meinem Garten Holunder, in Kiew ein Onkel.|В огороді бузина, а в Києві дядько.
Wozu braucht die Ziege ein Akkordeon.|Навіщо козі баян?
Bis die Sonne aufgeht, frisst der Tau die Augen.|Поки сонце зійде, роса очі виїсть.
Er ist vom Mars gefallen.|Пао с Марса.
Wo es am dünnsten ist, da reißt es.|Где је танко, ту се и кида.
Nebel verkaufen.|Продавати маглу.
Ohne Hacke gibt es kein Brot.|Bez motike nema kruha.
Sogar Affen fallen von Bäumen.|猿も木から落ちる
Siebenmal hinfallen, achtmal aufstehen.|七転び八起き
Eine Katze für Münzen ist wertlos.|猫に小判
Sogar die Katzenpfote würde man leihen.|猫の手も借りたい
Der Frosch im Brunnen kennt das große Meer nicht.|井の中の蛙大海を知らず
Drei Jahre auf einem Stein.|石の上にも三年
Lieber Klöße als Blüten.|花より団子
Ein Nagel, der herausragt, wird eingeschlagen.|出る杭は打たれる
Selbst beim Klopfen auf eine Steinbrücke.|石橋を叩いて渡る
Zu dritt hat man die Weisheit eines Monju.|三人寄れば文殊の知恵
Ein Mochi vom Regal.|棚からぼた餅
Die Katze aufsetzen.|猫をかぶる
Der Schlange Füße malen.|画蛇添足
Beim Ochsen Laute spielen.|对牛弹琴
Pferd, Pferd, Tiger, Tiger.|马马虎虎
Der alte Mann verlor sein Pferd, wer weiß, ob das nicht Glück ist.|塞翁失马，焉知非福
Auf dem Tiger reitend kann man schwer absteigen.|骑虎难下
Einen Baumstumpf bewachen und auf Hasen warten.|守株待兔
Am Brunnen sitzend den Himmel betrachten.|坐井观天
Die Ohren zuhalten und die Glocke stehlen.|掩耳盗铃
Essig essen.|吃醋
Eine Reise von tausend Meilen beginnt mit einem Schritt.|千里之行，始于足下
Setzlinge hochziehen, damit sie wachsen.|揠苗助长
Selbst ein Tiger kommt, wenn man von ihm spricht.|호랑이도 제 말 하면 온다
Als der Tiger noch Pfeife rauchte.|호랑이 담배 피우던 시절
Reiskuchen im Bild.|그림의 떡
Kimchisuppe zuerst trinken.|김칫국부터 마신다
Das Dach des Hauses anschauen wie ein Hund nach der Hühnerjagd.|닭 쫓던 개 지붕 쳐다보듯
Kuh verloren, dann den Stall reparieren.|소 잃고 외양간 고친다
Selbst ein Blatt Papier trägt sich zu zweit leichter.|백지장도 맞들면 낫다
Wo man Bohnen sät, wachsen Bohnen.|콩 심은 데 콩 난다
Was weiß der Affe vom Geschmack des Ingwers.|बंदर क्या जाने अदरक का स्वाद
Wer den Stock hat, dem gehört der Büffel.|जिसकी लाठी उसकी भैंस
Ein Kreuzkümmelkorn im Maul eines Kamels.|ऊँट के मुँह में जीरा
Der Wäscherhund gehört weder zum Haus noch zum Ufer.|धोबी का कुत्ता, न घर का न घाट का
Nicht tanzen können und den Hof schief nennen.|नाच न जाने आँगन टेढ़ा
Aus dem Himmel gefallen, in der Dattelpalme hängen geblieben.|आसमान से गिरा, खजूर में अटका
Die Milch wird Milch, das Wasser wird Wasser.|दूध का दूध, पानी का पानी
Auf den Elefanten reiten, um Heuschrecken zu fangen.|ขี่ช้างจับตั๊กแตน
Dem Krokodil das Schwimmen beibringen.|สอนจระเข้ให้ว่ายน้ำ
Einen toten Elefanten deckt kein Lotusblatt zu.|ช้างตายทั้งตัว เอาใบบัวปิดไม่มิด
Wenn das Wasser steigt, fressen Fische Ameisen.|น้ำขึ้นปลากินมด น้ำลดมดกินปลา
Der Frosch sitzt auf dem Brunnengrund.|Ếch ngồi đáy giếng
Wer die Frucht isst, denke an den, der den Baum pflanzte.|Ăn quả nhớ kẻ trồng cây
Ein Tag Reisen bringt einen Korb voll Klugheit.|Đi một ngày đàng, học một sàng khôn
Eisen lange schleifen ergibt eine Nadel.|Có công mài sắt, có ngày nên kim
Wie ein Frosch unter einer Kokosschale.|Seperti katak di bawah tempurung
Es gibt Zucker, also gibt es Ameisen.|Ada gula, ada semut
Nach und nach wird es ein Hügel.|Sedikit demi sedikit, lama-lama menjadi bukit
Wo die Erde betreten wird, wird der Himmel geehrt.|Di mana bumi dipijak, di situ langit dijunjung
Wer nicht zurückblickt, woher er kam, kommt nicht an.|Ang hindi marunong lumingon sa pinanggalingan ay hindi makararating sa paroroonan
Was nützt Gras, wenn das Pferd schon tot ist.|Aanhin pa ang damo kung patay na ang kabayo
Dein Platz war leer.|جای شما خالی بود
Möge deine Hand nicht schmerzen.|دستت درد نکنه
Ich möchte deine Leber essen.|جیگرتو بخورم
Dein Schritt auf meinen Augen.|قدمت روی چشم
Das Kamel sah man, sah man nicht.|شتر دیدی، ندیدی
Iss mir nicht den Kopf.|אל תאכל לי את הראש
Er lebt in einem Film.|הוא חי בסרט
Auf dem Gesicht.|על הפנים
Das Ende des Weges!|סוף הדרך!
Morgen, so Gott will, nach der Aprikosenzeit.|بكرة في المشمش
Morgen kommt die Aprikose.|بكرة في المشمش
Der Affe ist in den Augen seiner Mutter eine Gazelle.|القرد في عين أمه غزال
Wer vom Nilwasser trinkt, kommt zurück.|اللي يشرب من مية النيل لازم يرجع لها
Du begräbst mich.|تقبرني
Ein Tag Honig, ein Tag Zwiebel.|يوم عسل ويوم بصل
Wer Honig will, muss die Bienenstiche ertragen.|اللي بغا العسل يصبر لقريص النحل
Wenn Spinnweben sich vereinen, fesseln sie einen Löwen.|ድር ቢያብር አንበሳ ያስር
Ei für Ei lernt das Huhn zu gehen.|ቀስ በቀስ እንቁላል በእግሩ ይሄዳል
Regen schlägt nicht nur auf ein Dach.|Rain no dey fall for one roof
Der Affe arbeitet, der Pavian isst.|Monkey dey work, baboon dey chop
Brich ein Bein!|Break a leg!
Das ist ein Slam Dunk.|That's a slam dunk.
Aus dem linken Feld.|Out of left field.
Montagmorgen-Quarterback sein.|To be a Monday morning quarterback.
Drei Fehlschläge und du bist raus.|Three strikes and you're out.
Den ganzen Weg neun Yards.|The whole nine yards.
Den Eimer treten.|To kick the bucket.
Die Kugel beißen.|To bite the bullet.
Auf den Heuwagen aufspringen.|To jump on the bandwagon.
Im Ballpark liegen.|To be in the ballpark.
Mir fällt der Zwanziger.|Me cae el veinte.
Was für ein Vater!|¡Qué padre!
Mehr ist die Brühe als die Fleischbällchen.|Sale más caro el caldo que las albóndigas.
Setz dir die Batterien ein.|¡Ponte las pilas!
Wässer!|¡Aguas!
Es kostet ein Auge vom Gesicht.|Cuesta un ojo de la cara.
Die Rohe hat mich erwischt.|Me pegó la cruda.
Es ist mir eine Gurke wert.|Me vale un pepino.
Die Ananas schälen.|Descascar o abacaxi.
Den Fuß in die Jaca setzen.|Enfiar o pé na jaca.
Die Ente bezahlen.|Pagar o pato.
Würste füllen.|Encher linguiça.
Die Kuh ging in den Sumpf.|A vaca foi para o brejo.
Wo Judas seine Stiefel verlor.|Onde Judas perdeu as botas.
Auf den Ball treten.|Pisar na bola.
Mit dem Messer und dem Käse in der Hand.|Com a faca e o queijo na mão.
In der Mayonnaise reisen.|Viajar na maionese.
Werfe Butter an die Decke.|Tirar manteca al techo.
Ich bin im Ofen.|Estoy en el horno.
Was für ein Quilombo!|¡Qué quilombo!
Ich bin eine Ente.|Estoy pato.
Jedes Tier, das läuft, landet auf dem Grill.|Todo bicho que camina va a parar al asador.
Gib Papaya nicht.|No dar papaya.
Keine Sorgen.|No worries.
Kängurus auf der oberen Koppel haben.|To have kangaroos loose in the top paddock.
Ein paar Kängurus lose auf der Weide haben.|To have a few kangaroos loose in the top paddock.
Flach wie eine Eidechse beim Trinken.|Flat out like a lizard drinking.
Garnelen auf den Grill werfen.|To throw another shrimp on the barbie.
Krieg keinen Knoten in die Unterhose.|Don't get your knickers in a knot.
Ein Sandwich kurz vor einem Picknick.|A few sandwiches short of a picnic.
Jetzt, jetzt.|Now now.
Ag, Schande!|Ag, shame!
Der Roboter ist rot.|The robot is red.
"""

# sayings of these countries are already written in the original wording in the quiz data
AS_WRITTEN = ("Deutschland",)
EXTRA_AS_WRITTEN = ("Da fährt die Eisenbahn drüber.", "Geh bitte!", "Das fällt aus Abschied und Traktanden.")

# country -> (language tag for fonts and reading direction, flag)
COUNTRIES = {
    "Deutschland": ("de", "🇩🇪"), "Österreich": ("de-AT", "🇦🇹"), "Schweiz": ("gsw", "🇨🇭"), "Frankreich": ("fr", "🇫🇷"),
    "Italien": ("it", "🇮🇹"), "Spanien": ("es", "🇪🇸"), "Portugal": ("pt", "🇵🇹"), "Niederlande": ("nl", "🇳🇱"),
    "England": ("en-GB", "🏴\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F"),
    "Irland": ("en-IE", "🇮🇪"), "Schweden": ("sv", "🇸🇪"), "Norwegen": ("nb", "🇳🇴"), "Dänemark": ("da", "🇩🇰"),
    "Finnland": ("fi", "🇫🇮"), "Island": ("is", "🇮🇸"), "Polen": ("pl", "🇵🇱"), "Tschechien": ("cs", "🇨🇿"),
    "Ungarn": ("hu", "🇭🇺"), "Rumänien": ("ro", "🇷🇴"), "Bulgarien": ("bg", "🇧🇬"), "Griechenland": ("el", "🇬🇷"),
    "Türkei": ("tr", "🇹🇷"), "Russland": ("ru", "🇷🇺"), "Ukraine": ("uk", "🇺🇦"), "Serbien": ("sr", "🇷🇸"),
    "Kroatien": ("hr", "🇭🇷"), "Japan": ("ja", "🇯🇵"), "China": ("zh-CN", "🇨🇳"), "Südkorea": ("ko", "🇰🇷"),
    "Indien": ("hi", "🇮🇳"), "Thailand": ("th", "🇹🇭"), "Vietnam": ("vi", "🇻🇳"), "Indonesien": ("id", "🇮🇩"),
    "Philippinen": ("fil", "🇵🇭"), "Iran": ("fa", "🇮🇷"), "Israel": ("he", "🇮🇱"), "Ägypten": ("ar-EG", "🇪🇬"),
    "Libanon": ("ar-LB", "🇱🇧"), "Marokko": ("ar-MA", "🇲🇦"), "Äthiopien": ("am", "🇪🇹"), "Nigeria": ("pcm", "🇳🇬"),
    "USA": ("en-US", "🇺🇸"), "Mexiko": ("es-MX", "🇲🇽"), "Brasilien": ("pt-BR", "🇧🇷"), "Argentinien": ("es-AR", "🇦🇷"),
    "Vereinigtes Königreich": ("en-GB", "🇬🇧"), "Belgien": ("fr-BE", "🇧🇪"), "Chile": ("es-CL", "🇨🇱"),
    "Estland": ("et", "🇪🇪"), "Lettland": ("lv", "🇱🇻"), "Litauen": ("lt", "🇱🇹"), "Slowakei": ("sk", "🇸🇰"),
    "Slowenien": ("sl", "🇸🇮"), "Georgien": ("ka", "🇬🇪"), "Saudi-Arabien": ("ar-SA", "🇸🇦"),
    "Pakistan": ("ur", "🇵🇰"), "Malaysia": ("ms", "🇲🇾"), "Kenia": ("sw", "🇰🇪"), "Kolumbien": ("es-CO", "🇨🇴"), "Australien": ("en-AU", "🇦🇺"), "Südafrika": ("en-ZA", "🇿🇦"),
}


def originals():
    found = dict(line.split("|", 1) for line in ORIGINALS.strip().splitlines())
    for line in more.DATA.strip().splitlines():
        _country, saying, _meaning, original = line.split("|")
        found[saying] = original
    return found


def _table():
    """Question text (German and English) -> {"text", "code", "flag"}; text is "" if none is known."""
    known, table = originals(), {}
    for country, _en, _group, saying_de, saying_en, _md, _me in entries():
        code, flag = COUNTRIES.get(country, ("", ""))
        text = known.get(saying_de, saying_de if country in AS_WRITTEN or saying_de in EXTRA_AS_WRITTEN else "")
        item = {"text": text, "code": code, "flag": flag}
        table[f"In welchem Land sagt man: „{saying_de}“?"] = item
        if saying_en:
            table[f"In which country do people say “{saying_en}”?"] = item
    return table


TABLE = _table()


def lookup(question):
    """The entry of a sayings question, None for every other question."""
    return TABLE.get(question)
