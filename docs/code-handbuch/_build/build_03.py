"""Erzeugt Kapitel 03 aus Originalquellen und geprüften Zeilenkommentaren.

Keine Firmwaredatei wird geschrieben. Jede Nichtstrukturzeile braucht einen
expliziten Kommentar; fehlende Kommentare brechen die Erzeugung ab.
"""
from pathlib import Path
import hashlib
import html
import json

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/code-handbuch/03-tastatur-wlan-pferd.md"
ANNOTATIONS = {}
SECTIONS = {}


def notes(path, text):
    values = {}
    for row in text.strip().splitlines():
        number, explanation = row.split(" ", 1)
        number = int(number)
        if number in values:
            raise ValueError(f"Doppelte Erklärung: {path}:{number}")
        values[number] = explanation
    ANNOTATIONS[path] = values


notes("include/chat_keyboard.h", r"""
1 Verhindert mehrfaches Einbinden der Tastaturschnittstelle innerhalb einer Übersetzungseinheit.
3 Bündelt Tasten, Ereignistyp und die zwei öffentlichen Funktionen im Namensraum chat_keyboard.
5 Definiert einen streng typisierten Tastencode; Character transportiert Text, andere Werte benennen Bedienaktionen.
7 Markiert ein Zeichenereignis; das konkrete Zeichen steht zusätzlich in Event.character.
8 Benennt die Pfeiltaste nach oben, die beispielsweise den Chat nach oben scrollt.
9 Benennt die Pfeiltaste nach unten für Listen- und Chatnavigation.
10 Benennt die linke Pfeiltaste zum Verschieben des Eingabecursors.
11 Benennt die rechte Pfeiltaste zum Verschieben des Eingabecursors.
12 Benennt Enter: Die Oberfläche entscheidet je Seite zwischen Bestätigen, Verbinden und Senden.
13 Benennt Escape zum Zurückgehen oder Abbrechen der jeweils aktuellen Eingabe.
14 Benennt Backspace zum Löschen des Zeichens vor dem Cursor.
15 Benennt Tab; im Chat fordert die Oberfläche damit einen API-Wiederholungsversuch an.
16 Benennt die erste Funktionstaste für die erste Spielseite.
17 Benennt die zweite Funktionstaste für die zweite Spielseite.
18 Benennt die dritte Funktionstaste für die dritte Spielseite.
19 Benennt die vierte Funktionstaste für die vierte Spielseite.
20 Benennt die fünfte Funktionstaste für die fünfte Spielseite.
21 Benennt die sechste Funktionstaste; die Oberfläche öffnet damit das Pferdespiel.
22 Dokumentiert frische physische Tasten ohne zugeordnete UI-Aktion, etwa Shift oder Fn.
23 Meldet solche Tasten als Aktivität, damit auch sie den Ruhemodus beenden beziehungsweise verzögern.
26 Fasst die transportierten Daten eines Tastaturereignisses in einer kopierbaren Struktur zusammen.
28 Speichert, welche Taste beziehungsweise Bedienaktion ausgelöst wurde.
29 Speichert ein einzelnes Zeichen; für reine Bedienaktionen bleibt es null.
30 Kennzeichnet automatische Wiederholungen; Aufwecken und Pferdefütterung können diese gesondert behandeln.
31 Deklariert den constexpr-Konstruktor mit Standardwerten Zeichenereignis, Nullzeichen und frischer Druck.
32 Initialisiert alle drei Felder aus den Argumenten; der leere Konstruktorrumpf braucht keine weiteren Zuweisungen.
35 Begründet den separaten I²C-Task: Ein E-Paper-Transfer soll die Tastaturabfrage nicht anhalten.
36 Deklariert die Initialisierung; false meldet einen Fehler bei Bus, Queue oder Taskanlage.
37 Legt den Aufrufvertrag fest: Ereignisse ohne Warten und ausschließlich aus dem UI-Task lesen.
38 Deklariert das Entnehmen eines Ereignisses in die übergebene Referenz; true bedeutet tatsächlich ein Ereignis.
""")
SECTIONS["include/chat_keyboard.h"] = [(1, "Schnittstelle und Ereignismodell"), (26, "Event und öffentliche Funktionen")]

notes("include/chat_wifi.h", r"""
1 Verhindert mehrfaches Einbinden der WLAN-Schnittstelle in derselben Übersetzungseinheit.
3 Liefert Arduino-Typen wie String sowie die hier verwendeten Ganzzahl- und Größenangaben.
5 Bündelt den WLAN-Ablauf und seine abfragbaren Daten unter chat_wifi.
7 Definiert Suche, Auswahl, Verbindungsaufbau, Verbindung und Fehler als getrennte Modulzustände.
9 Definiert einen Eintrag der auf dem Display angebotenen Netzwerkliste.
11 Speichert die unveränderte SSID; die Darstellung darf den echten Netzwerknamen nicht verändern.
12 Speichert die Signalstärke als vorzeichenbehafteten RSSI-Wert; größere Werte bedeuten hier besseren Empfang.
13 Kennzeichnet ein offenes Netz, für das kein WLAN-Passwort eingegeben werden soll.
14 Kennzeichnet einen Sicherheitstyp, den das aktuelle Verbindungsmodul unterstützt.
17 Schreibt vor, dass alle öffentlichen Aufrufe im UI-Task erfolgen; asynchrone Funkoperationen werden in update ausgewertet.
18 Deklariert den Start mit gespeicherten Zugangsdaten oder einer neuen Netzwerksuche.
19 Deklariert die regelmäßige Auswertung von Scan, Verbindung, Fristen und Verbindungsabbruch.
20 Deklariert eine erneute asynchrone Netzwerksuche ohne zusätzlichen Hinweistext.
21 Deklariert einen manuellen Verbindungsauftrag; true bestätigt dessen Annahme, noch keine erfolgreiche Anmeldung.
22 Deklariert die Abfrage des aktuellen WLAN-Modulzustands.
23 Liefert den aktuellen Meldungstext als konstante Referenz; die Oberfläche soll ihn nur lesen.
24 Liefert die Anzahl gültiger Einträge in der begrenzten Netzwerkliste.
25 Liefert einen Eintrag per Index als konstante Referenz; die Umsetzung bietet für ungültige Indizes einen leeren Ersatz.
26 Liefert den verbundenen oder gerade versuchten Netzwerknamen als eigene String-Kopie.
""")
SECTIONS["include/chat_wifi.h"] = [(1, "Zustände und Netzwerkdaten"), (17, "Öffentlicher Aufrufvertrag")]

notes("include/horse_game.h", r"""
1 Verhindert mehrfaches Einbinden der Pferdespielschnittstelle.
3 Liefert die Ganzzahltypen mit festgelegter Bitbreite für Speicherformat und Animation.
5 Gruppiert die Pferdelogik im Namensraum horse_game.
7 Definiert die vier Animationszustände Aufwachen, ruhiges Warten, Fressen und Freude.
9 Beschreibt für jeden Zustand die Bildanzahl sowie die Mindestanzeigezeit eines Bildes.
11 Speichert die Anzahl Aufwachbilder.
12 Speichert die Anzahl Bilder der wiederholten Ruheanimation.
13 Speichert die Anzahl Fressbilder.
14 Speichert die Anzahl Freudenbilder.
15 Speichert die Mindestdauer eines bereits übertragenen Bildes in Millisekunden.
16 Beginnt den constexpr-Konstruktor; Aufwachen und Idle erhalten standardmäßig je ein Bild.
17 Setzt auch Fressen und Freude standardmäßig auf ein Bild; so funktioniert ein statischer Fallback.
18 Setzt die Standardanzeigezeit auf 500 ms und beginnt die Feldinitialisierung.
19 Übernimmt die vier übergebenen Bildzahlen in die Zustandskonfiguration.
20 Übernimmt die Zeitvorgabe; der leere Rumpf lässt alle Arbeit in der Initialisierungsliste.
23 Fordert Aufrufe aus dem UI-Task und erklärt, dass ein gespeicherter Vorrat den Startwert ersetzt.
24 Verspricht den Schutz eines vorhandenen unlesbaren Vorrats: Er wird erhalten und Änderungen bleiben gesperrt.
25 Deklariert Laden oder erstmaliges Anlegen des Vorrats; eine Standard-Clips-Konfiguration ist optional.
26 Deklariert das Öffnen mit Zeitstempel und Neustart der Aufwachanimation.
27 Deklariert das Schließen der Spielseite ohne Löschen des Karottenstands.
28 Dokumentiert das Einfrieren der aktuellen Pose bei Ruhemodus und erneute Anforderung derselben Pose beim Fortsetzen.
29 Erklärt den Zeitbezug: Die normale Bilddauer beginnt erst nach Bestätigung durch das Display.
30 Deklariert das Pausieren eines aktiven Spiels.
31 Deklariert das Fortsetzen eines zuvor pausierten Spiels.
32 Deklariert den regelmäßigen Animationsschritt anhand eines Millisekundenzeitstempels.
34 Definiert true als genau eine dauerhaft abgebuchte Karotte, nicht bloß eine angefragte Animation.
35 Überträgt die Filterung gehaltener Tasten an die Oberfläche: Nur frische Leertastendrücke übergeben.
36 Deklariert die Fütterungsaktion; die Umsetzung prüft Zustand und Speicherung selbst.
37 Dokumentiert die zukünftige Belohnungsschnittstelle und das Sättigen bei UINT32_MAX statt Zahlenüberlauf.
38 Deklariert die dauerhafte Vergabe zusätzlicher Karotten.
40 Fordert für jedes neue Bild die volle Anzeigedauer nach Ende des tatsächlichen Displaytransfers.
41 Hält fest, dass doppelte Bestätigungen desselben Bildes dessen Anzeigezeit nicht verlängern.
42 Deklariert die Bestätigung eines fertig angezeigten Frames durch die Oberfläche.
43 Liefert den aktuell ausgewählten Animationszustand.
44 Liefert den nullbasierten Bildindex innerhalb dieses Zustands.
45 Liefert den aktuellen, erfolgreich gespeicherten Karottenstand im RAM.
46 Liefert einen Änderungszähler, mit dem die Oberfläche unnötige Neuzeichnungen vermeidet.
47 Meldet, ob die Spielseite aktuell aktiv ist; Pausieren und Aktivsein sind getrennte Eigenschaften.
48 Meldet, ob ein gültiger Vorrat geladen wurde und der letzte Speicherstatus erfolgreich ist.
""")
SECTIONS["include/horse_game.h"] = [(1, "Zustände und Animationskonfiguration"), (23, "Spiel- und Speicherfunktionen")]

notes("include/horse_assets.h", r"""
1 Verhindert mehrfaches Einbinden der Schnittstelle für Pferdebilddaten.
3 Liefert size_t für Puffergrößen und Kapazitätsangaben.
4 Liefert uint8_t und uint16_t für Bitmapbytes, Bildmaße und Indizes.
5 Bindet den Zustandsdatentyp horse_game::State ein, den die Bildauswahl verwendet.
7 Bündelt Konstanten und Decoder-Schnittstelle unter horse_assets.
9 Legt die Bitmapbreite auf 400 Pixel fest, passend zum LuBo-Display.
10 Legt die Bitmaphöhe auf 300 Pixel fest.
11 Reserviert 15000 Bytes für ein Vollbild: 400 mal 300 Pixel geteilt durch acht Bits pro Byte.
12 Legt die exportierte Bildanzahl je Animationsclip auf vier fest.
14 Deklariert die Abfrage der Bildanzahl für einen Pferdezustand; die Umsetzung liegt in src/horse_assets.cpp.
15 Dokumentiert das Ausgabeformat: höchstwertiges Bit zuerst, eins schwarz, null weiß, mindestens 15000 Zielbytes.
16 Dokumentiert false als Decoderfehler bei unzulässigem Zustand, Bildindex, Puffer oder beschädigten Kodierungsgrenzen.
17 Deklariert das Entpacken eines Zustandsbildes in den Zielpuffer; capacity verhindert eine zu kleine Ausgabeallokation.
""")
SECTIONS["include/horse_assets.h"] = [(1, "Bildmaße, Speicherformat und Decodervertrag")]

notes("src/chat_keyboard.cpp", r"""
1 Dokumentiert die Herkunft der Matrixzuordnung: originale Solder-Party-Tastenbelegung des KeebDeck Basic.
2 Bindet Key, Event und die Deklarationen der öffentlichen Tastaturfunktionen ein.
4 Liefert Arduino-Zeitfunktionen und Basistypen für Hardware und Zeitsteuerung.
5 Bindet Wire ein, damit der ESP über I²C auf die Tastaturregister zugreifen kann.
6 Liefert FreeRTOS-Konstanten und die Umrechnung von Millisekunden in Scheduler-Ticks.
7 Liefert die Queue-Funktionen zum threadsicheren Transport der Tastaturereignisse.
8 Liefert Taskanlage und Taskpausen für die unabhängige Tastaturabfrage.
9 Liefert memset, mit dem die komplette Matrix der gehaltenen Tasten zurückgesetzt wird.
11 Beginnt den anonymen Namensraum; darin bleiben Hilfsfunktionen und Zustand auf diese Datei beschränkt.
13 Macht den Ereignistyp im privaten Code ohne wiederholtes chat_keyboard-Präfix verwendbar.
14 Macht entsprechend den Tastencode Key direkt verfügbar.
16 Setzt die erwartete I²C-Geräteadresse auf 0x1F; ein anderes Keyboard benötigt hier eine passende Adresse.
17 Wählt GPIO21 als I²C-Datenleitung SDA gemäß bestätigter Verkabelung.
18 Wählt GPIO22 als I²C-Taktleitung SCL.
19 Lässt einen frischen Tastendruck 500 ms unverändert, bevor automatische Wiederholungen beginnen.
20 Legt den Abstand nachfolgender Wiederholungen auf 90 ms fest.
21 Hält das Queue-Handle; nullptr kennzeichnet die noch nicht angelegte Ereigniswarteschlange.
22 Hält das Handle des Hintergrundtasks; begin übergibt die Adresse an xTaskCreate.
23 Speichert für 6 mal 12 Matrixkontakte gedrückt oder frei; die leere Initialisierung setzt alle auf false.
24 Merkt einen Shift-Tipp für das nächste geeignete Zeichen, unabhängig davon, ob Shift noch gehalten wird.
25 Speichert die Matrixzeile der wiederholten Taste; minus eins deaktiviert die Wiederholung.
26 Speichert die zugehörige Matrixspalte; auch sie beginnt mit dem inaktiven Wert minus eins.
27 Speichert die nächste fällige Wiederholungszeit als millis-Zeitstempel.
28 Ordnet sechs Arrayindizes den Funktionsereignissen F1 bis F6 zu; translate nutzt die Tabelle für zwei Tastenkombinationen.
30 Warnt davor, die physische Matrix mit der optischen Anordnung der Buchstabenzeilen gleichzusetzen.
31 Beginnt die unverschobene Zeichenmatrix; null markiert Positionen ohne direktes Textzeichen.
32 Belegt Matrixzeile null mit Minus und linker eckiger Klammer; Bedien- und Funktionstasten werden separat übersetzt.
33 Belegt die Ziffernreihe einschließlich Gravis und Gleichheitszeichen gemäß US-Tastenbeschriftung.
34 Ordnet die obere Buchstabenreihe ihrer tatsächlichen Matrix zu; die Nullposition gehört zur gesondert behandelten Tabtaste.
35 Ordnet die mittlere Buchstabenreihe einschließlich Semikolon und Apostroph zu; Fn an Spalte null liefert kein Zeichen.
36 Ordnet die untere Buchstabenreihe mit Komma, Punkt und Schrägstrich zu; Shift und Pfeiltaste bleiben null.
37 Belegt Backslash und alle drei Leertastenkontakte, schließt die sechste Zeile und die vollständige Normalzeichentabelle.
38 Beginnt dieselbe Matrix für ein durch Shift verändertes Zeichen.
39 Wandelt Minus und eckige Klammer in Unterstrich und geschweifte Klammer um.
40 Ordnet Zifferntasten ihre US-Sonderzeichen und Gravis die Tilde zu.
41 Ordnet den oberen Buchstaben Großbuchstaben und der rechten eckigen Klammer die geschweifte Klammer zu.
42 Ordnet den mittleren Buchstaben Großbuchstaben sowie Semikolon und Apostroph Doppelpunkt und Anführungszeichen zu.
43 Ordnet den unteren Buchstaben Großbuchstaben und den Satzzeichen kleiner, größer und Fragezeichen zu.
44 Wandelt Backslash in den senkrechten Strich um; Leertaste bleibt Leerzeichen und schließt die Shifttabelle.
46 Deklariert die Prüfung, ob eine Matrixposition zu einem der drei Kontakte der Leertaste gehört.
48 Akzeptiert ausschließlich Zeile fünf und Spalten vier bis sechs; alle drei Kontakte sollen eine logische Taste ergeben.
51 Deklariert die Abfrage, ob irgendein Leertastenkontakt aktuell gehalten ist.
53 Verknüpft die drei Zustandsbits mit logischem Oder; ein einziger gedrückter Kontakt reicht für true.
56 Deklariert das Zurücksetzen des Eingabezustands, etwa nach einem I²C-Abbruch.
58 Löscht alle held-Bytes, damit nach einem Verbindungsfehler keine scheinbar dauerhaft gehaltene Taste bleibt.
59 Verwirft eine vorher vorgemerkte Shift-Umschaltung, weil der tatsächliche Tastenzustand nach dem Reset unbekannt ist.
60 Deaktiviert zugleich Zeile und Spalte der Tastenwiederholung.
63 Deklariert den nicht wartenden Transport eines Ereignisses in die UI-Queue; das Ereignis selbst wird kopiert.
65 Versucht die Queueübergabe mit null Wartezeit und prüft auf volle Queue beziehungsweise Fehlschlag.
67 Begründet die Überlaufstrategie: Eine abgebrochene Eingabe ist erkennbarer als ein still ausgelassenes Passwortzeichen.
68 Leert die bisherigen Ereignisse, damit wieder Platz für ein definiertes Abbruchereignis besteht.
69 Erzeugt ein Escape-Ereignis ohne Textzeichen und mit standardmäßig frischem Tastendruck.
70 Stellt den Abbruch in die frisch geleerte Queue; die Oberfläche wird ihn wie Escape behandeln.
71 Löscht den Shift-Merker, damit der abgebrochene Text keine unerwartete Umschaltung auf die nächste Eingabe vererbt.
72 Stoppt die Wiederholung der zuletzt gehaltenen Taste nach dem Queuefehler.
73 Meldet dem Aufrufer den fehlgeschlagenen ursprünglichen Transport, damit keine weiteren Eingabeschritte folgen.
75 Meldet die erfolgreiche Übernahme des ursprünglichen Ereignisses in die Queue.
78 Übersetzt eine gültige Matrixposition in ein UI-Ereignis; usePendingShift erlaubt Wiederholungen ohne Shift-Merker.
80 Löscht das Textfeld vor der Übersetzung; Bedienereignisse sollen kein vorheriges Zeichen mitschicken.
81 Ordnet den Matrixkontakt null/null der Escapetaste zu.
82 Erklärt die reservierte Matrixposition zwischen F1 und F2, die keine lückenlose Spaltenzählung erlaubt.
83 Ordnet Zeile null, Spalte eins direkt F1 zu.
84 Ordnet Spalten drei bis sieben den Tabellenindizes eins bis fünf zu, also F2 bis F6; die reservierte Spalte wird übersprungen.
85 Erkennt gehaltenes Fn an Position drei/null und übersetzt Ziffern eins bis sechs ebenfalls in F1 bis F6.
86 Übersetzt Matrixposition null/elf als Enter.
87 Übersetzt Matrixposition zwei/drei als Tab.
88 Beginnt die Sonderbehandlung des Backspacekontakts an null/acht.
90 Erklärt, dass Fn plus Backspace laut QMK Delete bedeutet und daher keine Rückwärtslöschung auslösen darf.
91 Verwirft die nicht unterstützte Deletekombination, sobald Fn gehalten ist.
92 Erzeugt für Backspace ohne Fn das erwartete Rückwärtslöschereignis.
94 Übersetzt die Position vier/elf als Pfeil nach oben.
95 Übersetzt die Position fünf/acht als Pfeil nach links.
96 Übersetzt die Position fünf/neun als Pfeil nach unten.
97 Übersetzt die Position fünf/zehn als Pfeil nach rechts.
98 Leitet alle bislang nicht erkannten Positionen an die Zeichenübersetzung weiter.
100 Erklärt, weshalb nicht unterstützte Fn-Ziffern und die Hardwarelichtkombination Fn plus Leertaste keinen Text schreiben sollen.
101 Prüft bei gehaltenem Fn die Ziffernreihe und Leertastenkontakte auf Kombinationen, die kein Textzeichen liefern sollen.
102 Ergänzt Fn plus Minus als zu unterdrückende Kombination und beendet in diesen Fällen die Übersetzung mit false.
103 Unterdrückt Text bei gehaltenen Kontakten weiterer Modifikatortasten an fünf/null, eins, zwei und sieben.
104 Aktiviert die Shifttabelle nur, wenn der Aufrufer Shift erlaubt und ein Shift-Tipp vorgemerkt ist.
105 Liest je nach Umschaltung das Zeichen aus derselben Zeilen-/Spaltenposition der Shift- oder Normaltabelle.
106 Verwirft einen Nulltabelleneintrag; die Matrixposition besitzt keine unterstützte Textaktion.
107 Kennzeichnet die erfolgreiche Tabellenübersetzung als normales Zeichenereignis.
108 Übernimmt das gefundene einzelne Zeichen in das Ausgabeevent.
110 Bestätigt die erfolgreiche Übersetzung einer Bedientaste oder eines Textzeichens.
113 Deklariert, für welche Tastencodes automatische Wiederholung erlaubt ist.
115 Erlaubt Wiederholung für Textzeichen und Backspace, damit längeres Halten schreiben beziehungsweise löschen kann.
116 Erlaubt zusätzlich alle Pfeiltasten; Enter, Escape, Tab und Funktionstasten werden nicht wiederholt.
119 Verarbeitet ein Byte aus dem Tastatur-FIFO zusammen mit der aktuellen Zeit für Zustandswechsel und Wiederholungsfristen.
121 Extrahiert Matrixzeile aus den Bits vier bis sechs; das Druckbit sieben wird durch die Maske sieben entfernt.
122 Extrahiert die Matrixspalte aus den unteren vier Bits.
123 Verwirft Zeilen ab sechs oder Spalten ab zwölf, bevor ein Arrayzugriff außerhalb der Matrix möglich wäre.
124 Liest Bit sieben als Druck-/Loslassinformation des Matrixereignisses.
125 Ignoriert identische Wiederholungen desselben Zustands, damit nur echte Zustandswechsel weiterverarbeitet werden.
126 Merkt den bisherigen logischen Leertastenzustand vor der Änderung dieses einzelnen Kontakts.
127 Übernimmt den neuen Druckzustand in die gehaltene Matrix.
129 Trennt Loslassereignisse von neu gedrückten Tasten.
131 Prüft, ob die gerade losgelassene Position die aktuell wiederholte Taste ist.
133 Erkennt das Loslassen eines Leertastenkontakts, während ein anderer Kontakt derselben physischen Taste weiter gedrückt ist.
135 Sucht unter den drei Leertastenkontakten eine noch gehaltene Position.
136 Übernimmt den verbleibenden Kontakt als Wiederholungsspalte und beendet die Suche; die Zeile bleibt fünf.
138 Beendet die Wiederholung, falls keine Fortsetzung über einen anderen Leertastenkontakt möglich ist.
140 Beendet jedes Loslassereignis ohne UI-Aktion; nur der gehaltene Zustand und die Wiederholung mussten angepasst werden.
142 Erkennt beide Shiftkontakte, unabhängig davon, welche Shifttaste verwendet wurde.
144 Dokumentiert die einmalige Shiftwirkung auch nach dem Loslassen der Shifttaste.
145 Merkt die Umschaltung bis zum nächsten nicht leeren Textzeichen.
146 Meldet den frischen Shiftdruck als Activity, damit der Ruhemodus auch dadurch reagiert.
147 Beendet die Verarbeitung von Shift ohne ein Textzeichen oder eine Wiederholung zu erzeugen.
149 Unterdrückt den zweiten oder dritten Leertastenkontakt, wenn die logische Leertaste bereits gehalten war.
151 Erstellt ein vollständig initialisiertes Zielereignis für die Übersetzung.
152 Prüft, ob die frisch gedrückte Position eine unterstützte Aktion oder ein Zeichen ergibt.
154 Meldet auch eine nicht übersetzbare Taste als physische Aktivität, beispielsweise Fn ohne eigene UI-Aktion.
155 Beendet die Verarbeitung ohne Text, weil translate für diese Kombination false geliefert hat.
157 Stoppt bei Queueüberlauf sofort; die Fehlerbehandlung hat bereits Escape und Zustandsreset ausgelöst.
158 Prüft, ob ein nicht leeres Textzeichen erfolgreich an die Oberfläche übergeben wurde.
159 Verbraucht nur dann den Shift-Merker; Leerzeichen und Bedienaktionen lassen ihn bestehen.
160 Prüft, ob für das neue erfolgreiche Ereignis Tastenwiederholung vorgesehen ist.
162 Merkt die wiederholbare Taste mit ihrer Matrixzeile.
163 Ergänzt die Matrixspalte, um die Taste später erneut unter Berücksichtigung der Modifikatoren zu übersetzen.
164 Plant die erste Wiederholung 500 ms nach dem frischen Druck.
166 Deaktiviert eine vorherige Wiederholung, wenn die neue Taste selbst nicht wiederholt werden darf.
169 Prüft und erzeugt bei Bedarf die nächste automatische Wiederholung.
171 Kehrt bei inaktiver Wiederholung oder noch nicht erreichter Frist zurück; die vorzeichenbehaftete Differenz verträgt millis-Überlauf bei kurzen Fristen.
172 Initialisiert ein neues Ereignis für den Wiederholungsversuch.
173 Dokumentiert, dass Wiederholungen einen neu vorgemerkten Shift-Tipp weder benutzen noch verbrauchen.
174 Übersetzt die gemerkte Position mit ausgeschalteter Shiftvormerkung und prüft erneut, ob sie noch wiederholbar ist.
176 Markiert das Ereignis ausdrücklich als Wiederholung, damit die Oberfläche es beim Aufwecken oder Füttern abweisen kann.
177 Übergibt das Wiederholungsereignis an die Queue; enqueue übernimmt bei Überlauf die Abbruchbehandlung.
179 Deaktiviert Wiederholung, wenn beispielsweise ein inzwischen gehaltener Modifikator die Übersetzung ungültig macht.
180 Plant die folgende Wiederholung 90 ms nach diesem Versuch; es werden keine verpassten Ereignisse aufgestaut.
183 Liest genau ein Byte eines Keyboardregisters; reg ist Eingabe und value wird nur nach erfolgreichem Lesen geschrieben.
185 Beginnt die I²C-Schreibphase an der Tastaturadresse, um das gewünschte Register auszuwählen.
186 Schreibt die Registernummer in die laufende Übertragung.
187 Beendet die Schreibphase ohne STOP für den anschließenden Repeated Start und meldet jeden I²C-Fehler als false.
188 Fordert genau ein Byte an und beendet mit STOP; null oder eine andere Byteanzahl gilt als Lesefehler.
189 Übernimmt das gelesene Byte in die Referenz und normalisiert den Rückgabewert auf acht Bits.
190 Meldet, dass Registerauswahl und Einbyte-Lesen erfolgreich waren.
193 Definiert den FreeRTOS-Task; der hier unbenutzte void-Zeiger erfüllt die Taskfunktionssignatur.
195 Beginnt ohne bestätigte Tastaturverbindung, damit zuerst die Gerätekennung geprüft wird.
196 Startet die dauerhafte Taskschleife; sie endet regulär nicht.
198 Prüft, ob vor dem nächsten FIFO-Zugriff eine Geräteerkennung nötig ist.
200 Legt ein Nullbyte als Ziel für das ID-Register an.
201 Erkennt das erwartete Gerät nur, wenn Register null lesbar ist und die Kennung 0x6B enthält.
202 Löscht alte gehaltene Tasten nach jedem Erkennungsversuch, weil nach einer Unterbrechung Loslassereignisse fehlen können.
203 Prüft auf fehlgeschlagene Erkennung oder falsche Gerätekennung.
205 Gibt dem Scheduler für eine Sekunde den Task frei, bevor erneut nach dem Gerät gesucht wird.
206 Springt zum nächsten Erkennungsversuch und verhindert FIFO-Lesen ohne bestätigtes Gerät.
210 Initialisiert das Ziel für die Anzahl wartender FIFO-Ereignisse.
211 Liest Register eins und verwirft nicht lesbare oder unplausible Ereigniszahlen über 31.
213 Markiert die Verbindung nach dem Zählerfehler als unbestätigt.
214 Löscht gehaltene Tasten, Shift und Wiederholung nach dem Zählerfehler.
215 Startet die nächste Schleifenrunde mit erneuter Geräteerkennung.
218 Erklärt, warum die Anzahl und nicht ein Nullbyte das Ende bestimmt: null ist ein gültiges Escape-Loslassereignis.
219 Entnimmt exakt die zuvor gemeldete Ereignisanzahl aus dem FIFO.
221 Initialisiert das Zielbyte für das nächste Matrixereignis.
222 Versucht das nächste Ereignis aus Register zwei zu lesen.
224 Markiert nach Lesefehler die Verbindung für eine erneute Geräteerkennung als getrennt.
225 Verhindert hängende Tastenzustände und Wiederholungen nach dem FIFO-Lesefehler.
226 Bricht die restliche Ereignisleseschleife ab; die äußere Taskschleife läuft weiter.
228 Verarbeitet das erfolgreich gelesene Matrixbyte mit einem frischen millis-Zeitstempel.
230 Führt automatische Wiederholung nur aus, wenn während des FIFO-Lesens kein Verbindungsfehler auftrat.
231 Pausiert den Task fünf Millisekunden zwischen den Abfragezyklen, um andere Aufgaben laufen zu lassen.
236 Implementiert die öffentliche Initialisierung von I²C, Ereignisqueue und Tastaturtask.
238 Behandelt einen bereits vorhandenen Queuezustand als erfolgreiche Initialisierung und verhindert einen zweiten Task.
239 Startet Wire mit den zwei bestätigten Pins bei 100 kHz und beendet begin bei Businitialisierungsfehler.
240 Begrenzt einen einzelnen Wire-Zugriff auf 20 ms, damit ein defekter Bus nicht beliebig lange blockiert.
241 Legt Platz für 128 Kopien des kleinen Event-Datentyps an; dieser Puffer überbrückt langsame Displaytransfers.
242 Prüft, ob die Speicherallokation der Ereignisqueue gescheitert ist.
244 Gibt den bereits gestarteten I²C-Bus bei Queuefehler wieder frei.
245 Meldet fehlgeschlagene Initialisierung ohne Taskanlage.
247 Beginnt die Taskanlage mit Taskfunktion, Anzeigename, 4096 Byte Stack, keinem Argument und Priorität zwei.
248 Speichert das Taskhandle und vergleicht das Ergebnis der Anlage mit pdPASS.
250 Gibt die zuvor angelegte Queue bei Taskanlagefehler frei.
251 Setzt das Handle auf nullptr zurück, damit spätere Aufrufe nicht irrtümlich Erfolg melden und read nichts liest.
252 Beendet auch Wire nach dem Taskanlagefehler.
253 Meldet den fehlgeschlagenen Start an den Aufrufer.
255 Bestätigt eine vorhandene Queue und einen erfolgreich gestarteten Task.
258 Implementiert das nicht wartende Lesen eines Ereignisses durch den UI-Task.
260 Liefert nur true, wenn die Queue existiert und sofort ein Ereignis entnommen wurde; bei leerer Queue wartet read nicht.
""")
SECTIONS["src/chat_keyboard.cpp"] = [(1, "Abhängigkeiten, Zustand und Tastenmatrizen"), (46, "isSpace und spaceHeld: drei Kontakte als eine Taste"), (56, "resetHeld: Eingabe nach Fehler zurücksetzen"), (63, "enqueue: Ereignistransport und Überlauf"), (78, "translate: Matrixkontakt in UI-Aktion übersetzen"), (113, "repeatable: erlaubte Wiederholungstasten"), (119, "handleMatrixEvent: Drücken, Loslassen, Shift und Wiederholung"), (169, "repeatKey: fällige Wiederholungen"), (183, "readRegister: I²C-Einbytezugriff"), (193, "keyboardTask: Erkennung und FIFO-Abfrage"), (236, "begin: Ressourcen anlegen und Fehler aufräumen"), (258, "read: Ereignis ohne Warten entnehmen")]

notes("src/chat_wifi.cpp", r"""
1 Bindet State, Network und die Deklarationen der öffentlichen WLAN-Funktionen ein.
3 Liefert Preferences zum Laden und Speichern eines gemeinsamen NVS-Zugangsdatenblobs.
4 Liefert die Arduino-WLAN-Schnittstelle für Station, Scan, Status und Anmeldung.
5 Liefert den direkten Treiberaufruf esp_wifi_scan_stop zum Abbruch einer überlangen Suche.
6 Liefert die Heapdiagnose des größten freien Blocks, um Scanfehler mit Speicherknappheit untersuchen zu können.
7 Liefert atomare Variablen für den Datenaustausch zwischen WLAN-Ereigniscallback und UI-Task.
8 Liefert strlen und memchr für Stringlängen- und Abschlusszeichenprüfung geladener Zugangsdaten.
10 Beginnt den privaten Namensraum für Modulzustand und Hilfsfunktionen.
12 Begrenzt die im RAM und auf der Auswahlliste behaltenen Netze auf zwanzig.
13 Setzt die maximale logische Dauer einer Suche oder Anmeldung auf 20000 ms; geprüft wird sie in update.
14 Markiert das erwartete Format des Credentials-Blobs mit einer festen Kennzahl.
15 Legt den NVS-Namensraum für WLAN-Zugangsdaten auf chat-wifi fest.
16 Legt darin den gemeinsamen Schlüssel credentials für SSID und Passwort fest.
18 Erklärt, warum beide Zugangsdaten in einem Blob liegen: Ein unterbrochener Schreibvorgang soll sie nicht getrennt aktualisieren.
19 Definiert das feste Speicherformat dieses Zugangsdatenblobs.
21 Speichert die Formatkennung, damit zufällige oder anders aufgebaute Daten nicht als Zugangsdaten gelten.
22 Reserviert 32 Nutzbytes SSID und ein zusätzliches Nullabschlussbyte.
23 Reserviert bis zu 64 Passwortbytes und ein zusätzliches Nullabschlussbyte.
26 Beginnt im Fehlerzustand; begin ersetzt ihn nach erfolgreicher Hardwareinitialisierung durch Suche oder Verbindungsaufbau.
27 Hält die aktuelle lesbare Meldung, die die Oberfläche zusätzlich zum Zustand abfragen kann.
28 Merkt einen besonderen Hinweis für die spätere Auswahlansicht, etwa den fehlgeschlagenen automatischen Verbindungsversuch.
29 Reserviert das feste Array für höchstens zwanzig gesammelte Netzwerke.
30 Legt einen leeren, nicht unterstützten Ersatzdatensatz an, den network bei ungültigem Index zurückgibt.
31 Speichert, wie viele Arraypositionen tatsächlich gültige Netzwerke enthalten.
32 Merkt den Beginn der laufenden Funkoperation als Grundlage für deren Zeitgrenze.
33 Hält die letzte erfolgreich verwendete SSID für spätere automatische Wiederverbindungen.
34 Hält das dazugehörige Passwort im RAM; dieser String wird weder ins Display noch in die Diagnose geschrieben.
35 Hält die SSID des gerade angefragten Verbindungsversuchs.
36 Hält dessen Passwort bis zur erfolgreichen Anmeldung oder bis zum Abbruch.
37 Unterscheidet automatisches Wiederverbinden von einer ausdrücklichen Netzwerkauswahl, um Fehler unterschiedlich zu behandeln.
38 Merkt, ob die aktuell als gespeichert betrachteten RAM-Zugangsdaten auch dauerhaft gesichert sind; vermeidet unnötige Schreibvorgänge.
39 Hält atomar den echten Scanabschlussstatus; minus eins bedeutet noch kein veröffentlichter Abschluss, null Erfolg.
40 Hält atomar die vom Treiberevent gemeldete Anzahl Access Points für eine Plausibilitätskontrolle.
41 Verhindert, dass der vorzeitige Core-Softtimeout in jeder update-Runde erneut protokolliert wird.
43 Prüft, ob ein String als vollständige, nicht leere SSID verarbeitet werden kann.
45 Erlaubt nur SSIDs mit einem bis 32 Bytes; es werden Bytes und keine Unicode-Zeichen gezählt.
46 Verlangt, dass die C-Stringlänge der Stringlänge entspricht; eingebettete Nullbytes würden sonst die spätere Anmeldung abschneiden.
49 Prüft das unterstützte Passwortformat, unabhängig davon, ob das Zielnetz offen oder geschützt ist.
51 Erläutert den Sonderfall leeres Passwort; die Beziehung zu einem offenen Netz prüft connect anschließend.
52 Erkennt den leeren Passwortstring als besonderen zulässigen Formfall.
53 Bestätigt diesen Formfall, damit offene Netze ohne Passwort verbunden werden können.
54 Verwirft nicht leere Passwörter unter acht oder über 64 Bytes.
55 Meldet die unzulässige Passwortlänge an den aufrufenden Lade- oder Verbindungspfad.
56 Prüft jedes Byte, nachdem die Grundlänge akzeptiert wurde.
58 Wandelt das Byte in einen vorzeichenlosen Wert um, damit Zeichenbereichsvergleiche bei Bytes über 127 eindeutig sind.
59 Unterscheidet den 64-Byte-Sonderfall einer hexadezimal dargestellten PSK von einer kürzeren Passphrase.
61 Erlaubt in einer 64-stelligen PSK zunächst Ziffern sowie kleine Hexbuchstaben a bis f.
62 Ergänzt große Hexbuchstaben A bis F und schließt die Negation der zulässigen Zeichengruppen.
63 Verwirft eine 64-Byte-Eingabe mit irgendeinem Nichthexzeichen.
65 Prüft kürzere Passphrasen auf druckbares ASCII von Leerzeichen bis Tilde.
66 Verwirft Steuerbytes oder Nicht-ASCII-Bytes in solchen Passphrasen.
68 Bestätigt das Passwortformat, nachdem jedes Byte zulässig war.
71 Lädt ausschließlich einen vollständig plausiblen dauerhaften Zugangsdatenstand in die RAM-Variablen.
73 Beginnt ohne gespeicherte SSID, damit ein Lesefehler nicht einen alten Wert weiterverwendet.
74 Löscht entsprechend das gespeicherte RAM-Passwort vor dem Laden.
75 Markiert den Speicherstand zunächst als nicht vorhanden beziehungsweise noch nicht geprüft.
76 Erzeugt ein lokales Preferences-Objekt für diesen Lesezugriff.
77 Öffnet chat-wifi ausschließlich lesend; true verlangt hier keinen Schreibzugriff.
78 Verlässt das Laden bei nicht verfügbarem Namensraum; begin wird anschließend eine Netzwerksuche wählen.
79 Initialisiert den gesamten Zielblob auf null, bevor Rohbytes geladen werden.
80 Verlangt zuerst die exakte Blobgröße des aktuellen Credentials-Formats.
81 Liest nur bei passender Größe und verlangt die vollständige Rückgabe aller Bytes; das logische Und verhindert den falschen Lesezugriff.
82 Schließt den NVS-Zugriff nach dem Einleseversuch unabhängig von dessen Ergebnis.
83 Verwirft unvollständiges Laden oder eine unbekannte Formatkennung.
84 Prüft zusätzlich, dass im fest begrenzten SSID-Feld überhaupt ein Nullabschluss vorhanden ist.
85 Prüft denselben Nullabschluss im Passwortfeld; so können spätere C-Stringaufrufe den Blob nicht überlesen.
86 Verlässt die Funktion ohne Zugangsdatenübernahme, sobald eine dieser Sicherheitsprüfungen fehlschlägt.
87 Lässt die geladenen, jetzt sicher abgeschlossenen Strings noch durch die normale SSID- und Passwortformatprüfung laufen.
89 Übernimmt nur nach vollständiger Prüfung die SSID in den wiederverwendbaren RAM-Stand.
90 Übernimmt das zugehörige Passwort desselben Blobs.
91 Markiert diesen gemeinsamen RAM-Stand als bereits dauerhaft gespeichert.
95 Speichert die gerade erfolgreich erprobten pending-Zugangsdaten oder erkennt eine unveränderte vorhandene Sicherung.
97 Prüft, ob der NVS-Stand bereits genau dieselbe SSID und dasselbe Passwort enthält.
98 Bestätigt diesen unveränderten Stand ohne erneutes Flashschreiben.
99 Erstellt einen vollständig nullinitialisierten Blob, damit ungenutzte Zeichenfelder und eventuelle Restbytes definiert sind.
100 Schreibt die erwartete Formatkennung in den neuen Blob.
101 Kopiert die pending-SSID einschließlich sicherer Längenbegrenzung und Nullabschluss in das feste Feld.
102 Kopiert das pending-Passwort entsprechend in sein maximal 65 Byte großes Feld.
103 Legt den lokalen NVS-Zugriff für die Sicherung an.
104 Öffnet den Namensraum schreibbar; false bezeichnet hier den Read-only-Parameter und erlaubt Schreiben.
105 Meldet fehlgeschlagenes Öffnen, ohne den bisherigen NVS-Eintrag absichtlich zu löschen.
106 Schreibt beide Zugangsdaten zusammen und akzeptiert nur die exakte erwartete Anzahl geschriebener Bytes.
107 Schließt den Zugriff nach dem Schreibversuch.
108 Gibt das Speicherergebnis weiter; update entscheidet damit über Erfolgsmeldung oder Speicherwarnung.
111 Prüft einen vom Scan gemeldeten Sicherheitstyp auf Unterstützung durch diesen Client.
113 Erlaubt offene Netze und WPA-Personal.
114 Erlaubt außerdem WPA2-Personal und den WPA/WPA2-Mischtyp.
115 Erlaubt den WPA2/WPA3-Mischtyp; reines WPA3 und Enterprise werden durch diese Aufzählung nicht akzeptiert.
118 Übernimmt ein abgeschlossenes Scanergebnis in eine begrenzte, sortierte und nach SSID zusammengeführte Auswahlliste.
120 Leert die logische Netzwerkliste vor der Übernahme neuer Scanergebnisse.
121 Beginnt den Diagnosezähler für verborgene, leere oder anderweitig unzulässige SSIDs bei null.
122 Begründet die zusätzliche Grenze von 256 Scanpositionen mit den 8-Bit-Indizes der Arduino-Zugriffsfunktionen.
123 Durchläuft nur gemeldete Ergebnisse und höchstens Indizes null bis 255; so läuft der spätere uint8_t-Index nicht über.
125 Wandelt den zuvor begrenzten Index in den vom Arduino-API erwarteten 8-Bit-Typ um.
126 Liest die unveränderte SSID dieses Access Points.
127 Prüft die SSID vor Aufnahme und bevor sie später an WiFi.begin übergeben werden könnte.
129 Zählt einen unzulässigen Namen für die spätere Diagnose.
130 Überspringt dieses Scanergebnis, ohne einen Listenplatz zu verbrauchen.
132 Liest die RSSI-Signalstärke für Auswahl, Duplikatvergleich und spätere Sortierung.
133 Beginnt die Suche nach einer bereits bekannten identischen SSID am ersten Listeneintrag.
134 Durchläuft alle bisher belegten Listeneinträge, ohne die Variable index neu anzulegen.
135 Vergleicht die echte SSID des vorhandenen Eintrags mit der aktuellen SSID.
136 Beendet die Suche beim ersten Treffer; index zeigt dann auf den zu vergleichenden vorhandenen Datensatz.
137 Erkennt einen Treffer innerhalb des aktuell belegten Bereichs.
139 Prüft, ob der vorhandene Access Point dieser SSID mindestens genauso stark ist wie das neue Ergebnis.
140 Überspringt den schwächeren oder gleich starken Doppeleintrag; der vorhandene Datensatz bleibt erhalten.
142 Prüft bei einer neuen SSID, ob noch ein freier Platz im begrenzten Array vorhanden ist.
143 Vergrößert die logische Anzahl um eins; index steht nach der Suche bereits auf dem bisher ersten freien Platz.
144 Leitet den Fall einer neuen SSID bei vollständig gefüllter Liste an die Ersetzungssuche weiter.
146 Beginnt die Suche nach dem schwächsten vorhandenen Eintrag bei Position null.
147 Vergleicht alle weiteren belegten Positionen mit dem bisher schwächsten Kandidaten.
148 Erkennt einen noch kleineren RSSI-Wert und damit ein schwächeres Netz.
149 Merkt dessen Index als möglichen Ersetzungsplatz.
150 Prüft, ob selbst der schwächste gespeicherte Eintrag mindestens so gut wie das neue Ergebnis ist.
151 Verwirft in diesem Fall das neue Netz; die Liste soll die stärksten zwanzig unterschiedlichen SSIDs behalten.
153 Liest den Authentifizierungsmodus des Access Points, der neu aufgenommen oder als stärkerer Treffer ersetzt wird.
154 Erstellt den Eintrag mit echter SSID, Signalstärke und dem Flag für ein offenes Netz.
155 Ergänzt das Unterstützungsflag anhand der oben definierten Sicherheitstypen und übernimmt den vollständigen Datensatz ins Array.
157 Beginnt eine Einfügesortierung ab dem zweiten Listenelement; ein einzelnes erstes Element ist bereits sortiert.
158 Tauscht den aktuellen Eintrag nach links, solange sein RSSI größer als der des Vorgängers ist.
160 Bewahrt den linken Eintrag temporär auf, damit beim Tausch keine Netzwerkdaten verloren gehen.
161 Schiebt das stärkere rechte Netz eine Position nach links.
162 Stellt den vorher linken Eintrag an die rechte Position und vervollständigt den Tausch.
164 Beginnt eine Diagnosemeldung mit Rohanzahl, angebotener Anzahl, ungültigen Namen und vergangener Scanzeit.
165 Übergibt die drei Zähler mit den zu den Formatplatzhaltern passenden Ganzzahlkonvertierungen.
166 Ergänzt die seit dem Start verstrichenen Millisekunden; SSID und Passwort erscheinen in dieser Meldung nicht.
167 Gibt die vom WLAN-Core belegten Rohscanergebnisse frei, nachdem die eigene Liste vollständig aufgebaut wurde.
168 Wechselt nach erfolgreicher Verarbeitung in den Zustand Selecting.
169 Übernimmt einen besonderen scanNotice-Hinweis, falls die Suche nach einem anderen Problem gestartet wurde.
170 Wählt sonst je nach Listeninhalt zwischen Auswahlaufforderung und dem Hinweis, dass kein Netz gefunden wurde.
173 Beginnt eine neue asynchrone Suche und merkt einen optionalen Hinweis für die spätere Auswahlliste.
175 Prüft, ob schon eine Suche läuft, damit ein erneuter Aufruf sie nicht ungewollt neu startet.
176 Ignoriert einen solchen doppelten Suchauftrag.
177 Deaktiviert die automatische Wiederverbindung des Arduino-Cores, weil die eigene Zustandsmaschine die Funkabläufe steuert.
178 Trennt eine vorhandene Verbindung, ohne das WLAN auszuschalten oder gespeicherte Core-Zugangsdaten zu löschen.
179 Gibt Ergebnisse einer älteren Suche frei, bevor eine neue Suche beginnt.
180 Löscht den Namen eines vorherigen Verbindungsversuchs, der für diese Suche nicht mehr gilt.
181 Verwirft dessen temporäres Passwort.
182 Markiert die neue Suche als eigenständige Operation, nicht mehr als laufende automatische Anmeldung.
183 Setzt die sichtbare Netzwerkanzahl auf null, bis neue Ergebnisse vorliegen.
184 Merkt den übergebenen Hinweis für collectNetworks.
185 Aktiviert den WLAN-Stationmodus und prüft, ob der Core dies akzeptiert.
187 Meldet den Modulzustand Error, falls der Stationmodus nicht gestartet werden kann.
188 Setzt dazu eine für die Oberfläche lesbare Startfehlermeldung.
189 Bricht den Suchstart ohne WiFi.scanNetworks ab.
191 Markiert den angenommenen Suchauftrag als Scanning.
192 Startet die 20-Sekunden-Zeitmessung für diesen Scan.
193 Setzt den vorübergehenden Meldungstext während der laufenden Suche.
194 Löscht die atomare Access-Point-Anzahl des letzten Treiberereignisses.
195 Veröffentlicht minus eins als noch nicht abgeschlossen; release ordnet vorherige Schreibvorgänge vor einer späteren acquire-Auswertung an.
196 Erlaubt für diesen neuen Scan wieder genau eine Diagnose eines Core-Softtimeouts.
197 Startet den Scan asynchron; true fordert asynchron an, false blendet verborgene Netze ohne SSID aus.
198 Beginnt eine Diagnose über den unmittelbaren Rückgabewert des Scanstarts.
199 Übergibt Rückgabewert, aktuellen WLAN-Modus und freien Heap, ohne Zugangsdaten zu protokollieren.
200 Prüft, ob ausnahmsweise bereits eine nicht negative Ergebnisanzahl unmittelbar verfügbar ist.
201 Verarbeitet sofort verfügbare Ergebnisse ohne auf einen späteren update-Aufruf zu warten.
202 Unterscheidet den erwarteten Noch-läuft-Status von einem echten unmittelbaren Scanstartfehler.
204 Setzt den Fehlerzustand, wenn weder Ergebnisse noch ein laufender Scan gemeldet wurden.
205 Fordert die Oberfläche mit passender Meldung zu einem erneuten Suchversuch auf.
209 Beendet einen fehlgeschlagenen Verbindungsversuch und wählt abhängig von dessen Herkunft den nächsten Schritt.
211 Trennt den erfolglosen Funkversuch, ohne die eigene gespeicherte Zugangsdatenkopie zu löschen.
212 Verwirft das nur für diesen Versuch vorgemerkte Passwort.
213 Unterscheidet ein automatisches Wiederverbinden von einer vom Nutzer begonnenen Anmeldung.
214 Beginnt nach automatischem Fehler eine neue Suche mit erklärendem Hinweis; ein unerreichbares gespeichertes Netz soll nicht endlos blockieren.
215 Leitet einen manuellen Verbindungsfehler an die Fehleransicht zur Korrektur der Eingabe weiter.
217 Setzt den Modulzustand bei manuellem Fehlschlag auf Error.
218 Übernimmt den vom Aufrufer angegebenen Fehlertext.
222 Bereitet nach erfolgter Eingabeprüfung einen asynchronen Verbindungsversuch für name und password vor.
224 Schaltet die Core-Autoreconnectlogik ab, damit sie dem ausdrücklich neuen Auftrag nicht dazwischenfunkt.
225 Trennt den vorherigen Funkversuch vor Anmeldung am neuen Zielnetz.
226 Löscht verbliebene Scanergebnisse, die für den Verbindungsaufbau nicht mehr gebraucht werden.
227 Merkt den Zielnamen als pending-SSID für spätere Erfolgsprüfung und dauerhafte Sicherung.
228 Merkt das zu diesem Versuch gehörende Passwort zunächst nur im RAM.
229 Speichert die Herkunft des Auftrags, um bei Fehlschlag entweder erneut zu suchen oder Eingabekorrektur zu erlauben.
230 Beginnt die Zeitmessung des neuen Anmeldeversuchs.
231 Veröffentlicht Connecting vor dem eigentlichen WiFi.begin-Aufruf.
232 Wählt die passende Meldung für automatische beziehungsweise ausdrücklich gestartete Anmeldung.
233 Dokumentiert, weshalb die normalerweise strengere Mindestsicherheit des Cores ausdrücklich angepasst wird.
234 Erlaubt offene Netze als Mindeststufe; die eigene Netzwerkliste filtert unterstützte Authentifizierungstypen.
235 Erklärt, dass der direkte Rückgabestatus von WiFi.begin noch zum vorherigen asynchronen Versuch gehören kann.
236 Nennt WL_CONNECT_FAILED als konkreten veralteten Status nach einem zuvor erfolglosen Versuch.
237 Begründet, warum die neue Anmeldung erst in update und nicht anhand dieses unmittelbaren Rückgabewerts bewertet wird.
238 Startet die Anmeldung mit SSID und bei offenem Netz nullptr statt Passwort; bei Passwort wird dessen C-String übergeben.
239 Bestätigt das Starten des Auftrags, ohne einen erfolgreichen WLAN-Verbindungsabschluss zu behaupten.
243 Implementiert die öffentliche Initialisierung von Ereignisdiagnose, gespeichertem Stand und Startoperation.
245 Behält über Funktionsaufrufe hinweg, ob das globale WLAN-Callback bereits registriert wurde.
246 Verhindert die mehrfache Registrierung desselben Scanabschluss-Callbacks.
248 Registriert eine Lambda-Funktion; der Ereignistyp ist unbenutzt, die Ereignisdaten enthalten Status und Anzahl.
250 Beginnt die Diagnosemeldung des echten Treiberabschlusses mit Status, Access Points, Scan-ID und Speichergrößen.
251 Übergibt den tatsächlichen Treiberstatus mit passendem unsigned-long-Typ.
252 Übergibt die Zahl der vom Treiber gemeldeten Access Points.
253 Ergänzt Scan-ID und aktuell freien Heap für die Fehlersuche.
254 Ergänzt den größten zusammenhängenden 8-Bit-Heapblock; genug Gesamt-Heap bedeutet nicht automatisch genug zusammenhängenden Platz.
255 Dokumentiert die Reihenfolge im Core: Dessen DONE-Bit kann vor diesem Callback bereits gesetzt sein.
256 Leitet daraus ab, Ergebnisse erst nach Veröffentlichung des tatsächlichen Abschlussstatus zu übernehmen.
257 Schreibt zuerst die Access-Point-Anzahl atomar; die anschließende release-Veröffentlichung synchronisiert ihre Auswertung.
258 Veröffentlicht den Treiberabschlussstatus mit release; update liest ihn mit acquire und sieht dazugehörige vorgelagerte Werte.
259 Schließt die Callback-Lambda und beschränkt ihre Registrierung auf ARDUINO_EVENT_WIFI_SCAN_DONE.
260 Merkt die abgeschlossene Registrierung, damit ein späteres begin keinen zweiten Callback hinzufügt.
262 Deaktiviert die automatische Persistenz der WiFi-Bibliothek; dieses Modul speichert selbst erst nach Erfolg im eigenen Blob.
263 Lädt gegebenenfalls zuvor erfolgreich verwendete und geprüfte Zugangsdaten.
264 Versucht den Stationmodus zu aktivieren, bevor eine automatische Anmeldung oder Suche beginnt.
266 Markiert den fehlgeschlagenen Stationstart als Error.
267 Setzt die passende sichtbare Fehlermeldung.
268 Verlässt die Initialisierung ohne eine weitere Funkoperation.
270 Prüft, ob loadCredentials einen gültigen gespeicherten Netzwerknamen geliefert hat.
271 Startet damit einen automatischen Verbindungsversuch; das letzte Argument true kennzeichnet die automatische Herkunft.
272 Behandelt den Fall ohne gültigen gespeicherten Netzwerknamen.
273 Öffnet dann eine neue Netzwerksuche zur Auswahl am Gerät.
276 Implementiert die regelmäßig aus dem UI-Task aufzurufende Zustandsmaschine; hier werden die asynchronen Ergebnisse bewertet.
278 Behandelt zuerst den Zustand einer laufenden Netzwerksuche.
280 Liest den aktuellen Ergebnisstand der Arduino-Scanfunktion, ohne eine neue Suche zu starten.
281 Liest den vom Callback veröffentlichten Treiberstatus mit acquire für die zuvor beschriebenen Sichtbarkeitsregeln.
282 Verlangt sowohl erfolgreichen echten Treiberabschluss als auch eine lesbare nicht negative Arduino-Ergebniszahl.
284 Erkennt den Widerspruch, dass Arduino null Ergebnisse meldet, obwohl das Treiberevent Access Points gezählt hat.
286 Gibt die widersprüchlichen Rohdaten frei.
287 Kennzeichnet diesen Fall als Fehler, statt ihn fälschlich als leere Umgebung darzustellen.
288 Zeigt ausdrücklich, dass Netze erkannt, ihre Ergebnisse aber nicht ausgelesen werden konnten.
290 Übergibt konsistente Ergebnisse an Sammlung, Zusammenführung und Sortierung.
292 Erkennt einen positiven und damit fehlerhaften Abschlussstatus des echten Treibers.
294 Gibt die Rohscanergebnisse nach einem gemeldeten Treiberfehler frei.
295 Wechselt zum Fehlerzustand für eine erneute Suche.
296 Setzt die Meldung für einen fehlgeschlagenen Scan.
298 Prüft unabhängig vom vorläufigen Core-Status die eigene 20-Sekunden-Grenze.
300 Beginnt eine Diagnosemeldung über Ergebnisstand und tatsächlich vergangene Zeit beim Timeout.
301 Übergibt die Zeitdifferenz als unsigned long passend zum Platzhalter.
302 Fordert den Funk-Treiber direkt auf, die überlange Suche zu stoppen.
303 Gibt zugehörige Scanergebnisse beziehungsweise deren Puffer frei.
304 Veröffentlicht Error nach Ablauf der eigenen Suchfrist.
305 Stellt für die Oberfläche die Aufforderung zum erneuten Suchen bereit.
307 Erkennt den vorzeitigen Arduino-Fehlerstatus nur einmal pro Suche, sofern die echte 20-Sekunden-Frist noch nicht abgelaufen ist.
309 Dokumentiert den im Projekt beobachteten Core-Softtimeout: Arduino 2.0.17 kann nach sechs Sekunden minus zwei melden.
310 Beschreibt die gewählte Behandlung: auf echten SCAN_DONE-Abschluss oder die eigene Frist warten.
311 Merkt, dass diese Diagnose bereits ausgegeben wurde, damit die Schleife das Protokoll nicht flutet.
312 Protokolliert das Weiterwarten, ohne den Zustand Scanning vorzeitig zu verlassen.
315 Behandelt den Zustand eines laufenden Verbindungsversuchs, wenn keine Suche läuft.
317 Liest den aktuellen Stationstatus in eine lokale Variable, damit dieser Prüfdurchlauf auf demselben Statuswert arbeitet.
318 Akzeptiert Erfolg nur bei WL_CONNECTED und passender SSID; eine alte Verbindung zum falschen Netz reicht nicht aus.
320 Versucht erst jetzt, die zuvor nur vorgemerkten funktionierenden Zugangsdaten dauerhaft zu sichern.
321 Übernimmt das Speicherergebnis in den Merker für unveränderte spätere Sicherungen.
322 Dokumentiert, dass die erfolgreiche Verbindung auch bei NVS-Schreibfehler für diese laufende Sitzung verwendbar bleibt.
323 Erklärt, dass der vorherige dauerhafte Eintrag bei einem gescheiterten neuen Sicherungsversuch nicht absichtlich ersetzt wird.
324 Merkt die tatsächlich erfolgreiche SSID im RAM für spätere Wiederverbindungsversuche.
325 Merkt das erfolgreiche Passwort dafür ebenfalls, auch wenn der NVS-Zugriff fehlgeschlagen ist.
326 Löscht die temporäre Versuchskopie des Passworts; die erfolgreiche RAM-Kopie bleibt für Reconnects erhalten.
327 Wechselt bei erfolgreicher WLAN-Anmeldung unabhängig vom Speicherergebnis auf Connected.
328 Zeigt bei erfolgreicher Sicherung die normale Meldung, ansonsten eine Warnung über die fehlende dauerhafte Sicherung.
330 Erkennt einen expliziten Anmeldefehler erst nach mindestens 500 ms, damit ein alter Status nicht sofort den neuen Versuch beendet.
331 Lässt alternativ die gesamte Anmeldung nach 20 Sekunden scheitern, auch wenn kein expliziter Fehlerstatus eintrifft.
332 Übergibt beide Fehlschläge an failConnection mit einem Hinweis auf Passwort und Erreichbarkeit.
334 Erkennt einen Verbindungsverlust, nachdem der eigene Zustand bereits Connected war.
336 Prüft, ob für die automatische Wiederverbindung eine erfolgreiche SSID im RAM vorliegt.
337 Startet damit einen automatischen Wiederverbindungsversuch, der bei Fehlschlag in die Suche übergeht.
338 Behandelt den ungewöhnlichen Fall eines Verbindungsverlusts ohne gespeicherte erfolgreiche SSID.
339 Beginnt dann direkt eine neue Netzwerksuche.
343 Implementiert die öffentliche Anforderung einer erneuten Netzwerksuche.
345 Ruft den internen Suchstart ohne besonderen Ergebnis-Hinweistext auf.
348 Implementiert den geprüften manuellen Verbindungsauftrag; das Ergebnis bedeutet Annahme oder Ablehnung des Starts.
350 Prüft, ob noch gescannt wird; Suche und expliziter Verbindungsstart sollen hier nicht überlappen.
352 Meldet, dass zunächst die laufende Netzwerksuche beendet werden muss.
353 Lehnt den Verbindungsauftrag ohne Änderung des laufenden Scans ab.
355 Prüft Zielnamen auf ein bis 32 Bytes und auf fehlende eingebettete Nullbytes.
357 Setzt die Meldung für einen unzulässigen Netzwerknamen.
358 Lehnt den Auftrag bereits vor jedem WiFi.begin-Aufruf ab.
360 Prüft das Passwort auf den unterstützten Leer-, Passphrase- oder Hex-PSK-Fall.
362 Erklärt das erwartete Eingabeformat für ein nicht leeres Passwort.
363 Verhindert den Start mit einem formal ungültigen Passwort.
365 Durchläuft die aktuell angebotenen Netze, um für einen bekannten Zielnamen auch Sicherheitstyp und Offenheit zu prüfen.
366 Vergleicht den eingegebenen Namen mit der unveränderten SSID eines Listeneintrags.
368 Prüft beim gefundenen Netz, ob dessen gemeldeter Authentifizierungstyp unterstützt ist.
370 Setzt die verständliche Ablehnung eines nicht unterstützten Sicherheitstyps.
371 Verhindert dessen Verbindungsversuch über diese Schnittstelle.
373 Erkennt ein geschütztes bekanntes Netz, für das überhaupt kein Passwort angegeben wurde.
375 Fordert für diesen Fall eine Passworteingabe an.
376 Verhindert den vorhersehbar erfolglosen Start ohne Passwort.
378 Erkennt das Gegenstück: Für ein bekanntes offenes Netz wurde unnötig ein Passwort eingegeben.
380 Meldet, dass dieses offene Netz keine Passworteingabe benötigt.
381 Lehnt den widersprüchlichen Auftrag vor dem Start ab.
383 Beendet nach dem gefundenen SSID-Eintrag die Listenprüfung; identische SSIDs wurden bereits zusammengeführt.
385 Startet den validierten Auftrag als manuell; für einen nicht in der Liste stehenden Namen wurden nur die Formatprüfungen durchgeführt.
388 Liefert den aktuellen Modulzustand unverändert an die Oberfläche.
389 Liefert den Meldungsstring ohne Kopie als konstante Referenz; Aufrufer dürfen ihn nicht verändern.
390 Liefert die aktuell gültige Anzahl von Netzwerkeinträgen, nicht die Arraykapazität zwanzig.
391 Implementiert die abgrenzte Abfrage eines Netzwerkeintrags per Index.
393 Liefert bei gültigem Index das entsprechende Netz und andernfalls den konstanten leeren Ersatz, statt das Array zu überlesen.
395 Implementiert die Abfrage des verbundenen beziehungsweise gerade versuchten Netzwerknamens.
397 Liest bei Connected die tatsächlich gemeldete SSID des Cores, in allen anderen Zuständen den pending-Zielnamen.
""")
SECTIONS["src/chat_wifi.cpp"] = [(1, "Abhängigkeiten, Speicherformat und Modulzustand"), (43, "validSsid: unveränderte vollständige Namen"), (49, "validPassword: unterstützte Passwortformate"), (71, "loadCredentials: gespeicherten Stand prüfen"), (95, "saveCredentials: erst bewährte Zugangsdaten sichern"), (111, "supportedAuthentication: unterstützte Netztypen"), (118, "collectNetworks: auswählen, zusammenführen und sortieren"), (173, "startScan: asynchron suchen"), (209, "failConnection: Fehler passend behandeln"), (222, "startConnection: Anmeldung beginnen"), (243, "begin: Callback, gespeichertes Netz und Startentscheidung"), (276, "update: laufende Funkoperationen auswerten"), (343, "scan: öffentlicher Suchauftrag"), (348, "connect: manuellen Auftrag prüfen"), (388, "Zustands- und Listenabfragen")]

notes("src/horse_game.cpp", r"""
1 Bindet Zustände, Clips-Konfiguration und den öffentlichen Vertrag des Pferdespiels ein.
3 Liefert Preferences zum Laden und dauerhaften Sichern des Karottenvorrats im ESP-NVS.
4 Ermöglicht die Initialisierungsliste der drei Prüfsummenwerte in der range-for-Schleife.
5 Liefert numeric_limits für die größte darstellbare Karottenzahl ohne Überlauf.
7 Beginnt den privaten Namensraum für Speicherformat und internen Animationszustand.
9 Legt lubo-horse als NVS-Namensraum dieses Spielmoduls fest.
10 Legt wallet als Schlüssel für den einzigen gemeinsamen Vorratsdatensatz fest.
11 Markiert das erwartete Speicherformat mit einer festen Kennzahl, um fremde oder beschädigte Blobs abzuweisen.
12 Setzt die aktuell unterstützte Version des Wallet-Formats auf eins.
14 Definiert die vier dauerhaft gespeicherten 32-Bit-Werte des Vorratsdatensatzes.
16 Speichert die oben definierte Formatkennung im Blob.
17 Speichert die Formatversion für spätere kontrollierte Änderungen am Speicheraufbau.
18 Speichert die verfügbare Zahl Karotten als vorzeichenlose 32-Bit-Zahl.
19 Speichert eine Prüfsumme über Kennung, Version und Karottenzahl; sie erkennt Datenfehler, ist aber keine kryptografische Signatur.
21 Prüft schon beim Kompilieren, dass die vier Felder exakt 16 Byte ohne zusätzliche Paddingbytes belegen.
23 Hält die Bildanzahlen und Mindestbilddauer für die aktuell konfigurierte Animation im RAM.
24 Beginnt mit dem Aufwachzustand; angezeigt und fortgeschaltet wird er erst nach open.
25 Speichert den nullbasierten Bildindex innerhalb des aktuellen Zustands.
26 Hält den erfolgreich geladenen beziehungsweise zuletzt erfolgreich gesicherten Karottenstand.
27 Hält einen Änderungszähler, mit dem der UI-Controller neue Bilder oder geänderten Speicherstatus erkennt.
28 Merkt den Zeitpunkt, zu dem der aktuelle Frame tatsächlich fertig angezeigt wurde.
29 Merkt, ob die Spielseite geöffnet und damit grundsätzlich aktiv ist.
30 Trennt die vorübergehende Ruhepause vom vollständigen Schließen der Spielseite.
31 Markiert einen angeforderten Frame, dessen Displaytransfer noch nicht bestätigt wurde.
32 Merkt, ob ein gültiger bestehender oder neu angelegter Vorrat geladen wurde; ohne ihn sind Änderungen gesperrt.
33 Hält den letzten bekannten Erfolg des Speicherzugriffs für die UI-Anzeige.
35 Berechnet die Prüfsumme eines Wallets ohne dessen eigenes checksum-Feld einzubeziehen.
37 Beginnt den 32-Bit-FNV-1a-artigen Hash mit dessen festem Startwert.
38 Durchläuft nacheinander Formatkennung, Version und Karottenzahl; die Prüfsumme selbst würde einen Zirkelschluss erzeugen.
39 Zerlegt jeden 32-Bit-Wert in vier Bytes in festgelegter Reihenfolge vom niederwertigsten zum höchstwertigen Byte.
41 Mischt das ausgewählte Byte per XOR in den laufenden Hash; die Maske beschränkt den Beitrag auf acht Bits.
42 Multipliziert im 32-Bit-Typ mit dem FNV-Faktor; der definierte unsigned-Überlauf gehört hier zum Hashverfahren.
44 Gibt den aus allen zwölf Eingabebytes gebildeten Prüfwert zurück.
47 Erzeugt einen vollständigen, prüfbaren Vorratsdatensatz für einen gewünschten Stand.
49 Initialisiert Kennung, Version und Stand; die Prüfsumme beginnt vorübergehend mit null.
50 Berechnet und übernimmt die passende Prüfsumme über die drei Nutzfelder.
51 Gibt die fertige Wallet-Struktur als Wert an den Speichercode zurück.
54 Aktualisiert das sichtbare Speicherstatusflag und zählt nur einen tatsächlichen Statuswechsel als Änderung.
56 Setzt bei verändertem Speicherstatus das Flag und erhöht zugleich changes, damit die Oberfläche die Änderung bemerkt.
59 Versucht einen gewünschten Vorrat vollständig zu speichern, bevor der RAM-Stand entsprechend verändert wird.
61 Erzeugt den lokalen Preferences-Zugriff für die neue Sicherung.
62 Öffnet den Spielnamensraum schreibbar und prüft auf fehlgeschlagenen NVS-Zugriff.
64 Markiert die Speicherung bei Öffnungsfehler als nicht verfügbar; das kann über changes eine UI-Aktualisierung auslösen.
65 Bricht ab, ohne balance auf den noch nicht gesicherten Zielwert zu setzen.
67 Erzeugt für den Zielstand einen vollständigen Blob mit aktueller Kennung, Version und Prüfsumme.
68 Dokumentiert die gemeinsame Speicherung des gesamten Datensatzes statt getrennter Felder bei einer Stromunterbrechung.
69 Schreibt den Wallet-Blob und akzeptiert nur die vollständige Rückgabe seiner 16 Byte.
70 Schließt den NVS-Zugriff nach dem Schreibversuch.
71 Übernimmt das Ergebnis auch in das über storageAvailable abfragbare Speicherstatusflag.
72 Meldet fehlgeschlagenes Schreiben, bevor sich der bisher bestätigte RAM-Karottenstand ändert.
73 Übernimmt erst nach erfolgreichem Schreiben den Zielstand als aktuellen balance-Wert.
74 Erhöht den Änderungszähler für den neuen bestätigten Vorrat, zusätzlich zu einem eventuellen Speicherstatuswechsel.
75 Meldet die vollständig gesicherte Vorratsänderung.
78 Liefert die zur Zustandsauswahl passende konfigurierte Bildanzahl.
80 Macht den Zustandstyp lokal ohne wiederholtes Namensraumpräfix verfügbar.
81 Verzweigt nach dem gewünschten Animationszustand.
83 Gibt für Aufwachen die konfigurierte Anzahl Wake-Bilder zurück.
84 Gibt für Idle die konfigurierte Anzahl ruhiger Animationsbilder zurück.
85 Gibt für Fressen die konfigurierte Anzahl Eat-Bilder zurück.
86 Gibt für Freude die konfigurierte Anzahl Happy-Bilder zurück.
88 Liefert für einen außerhalb der Aufzählung liegenden Wert vorsichtshalber ein Bild statt null.
91 Startet einen neuen Animationszustand mit dessen erstem Frame und einem offenen Anzeigeauftrag.
93 Übernimmt den gewünschten Zustand als aktuelle Animationsphase.
94 Setzt dessen Bildindex immer auf den ersten Frame zurück.
95 Wartet auf echte Displaybestätigung, bevor die Laufzeit des neuen Bildes verstreichen darf.
96 Erhöht die Revision, damit die Oberfläche diesen neu angeforderten Frame zeichnet.
100 Beginnt die Implementierung der im Header veröffentlichten horse_game-Funktionen.
102 Initialisiert Konfiguration und Zustand und lädt einen vorhandenen Vorrat oder legt ihn einmalig mit initialCarrots an.
104 Kopiert die übergebenen Clipanzahlen und die gewünschte Bilddauer in den internen Modulzustand.
105 Korrigiert null Aufwachbilder auf ein statisches Fallbackbild.
106 Korrigiert null Idle-Bilder auf mindestens ein Bild.
107 Korrigiert null Fressbilder auf mindestens ein Bild.
108 Korrigiert null Freudenbilder auf mindestens ein Bild.
109 Verhindert eine Bilddauer von null und setzt sie mindestens auf eine Millisekunde.
110 Setzt die vorbereitete Animationsphase auf Wake zurück.
111 Beginnt im ersten Frame der Phase.
112 Löscht den RAM-Vorrat, bis ein gültiger dauerhafter Datensatz übernommen oder neu angelegt wurde.
113 Setzt den bisherigen Anzeigezeitpunkt zurück; es gibt noch keinen bestätigten aktiven Frame.
114 Beginnt mit geschlossener Spielseite; open aktiviert sie später.
115 Löscht einen eventuell alten Pausenstatus.
116 Markiert noch keinen Anzeigeauftrag, weil die Seite nach begin nicht automatisch geöffnet ist.
117 Sperrt zunächst Vorratsänderungen, bis ein gültiges Laden oder Neuanlegen gelungen ist.
118 Setzt den Speicherstatus zunächst auf nicht bestätigt.
119 Markiert die Initialisierung als Änderung für den Beobachter in der Oberfläche.
121 Erzeugt den NVS-Zugriff für Lesen oder erstmaliges Anlegen.
122 Bricht bei nicht öffnungsfähigem Speicher mit false ab; ohne bestätigten Vorrat bleibt walletLoaded false.
123 Unterscheidet einen vorhandenen Vorratsdatensatz vom erstmaligen Anlegen.
125 Legt einen vollständig nullinitialisierten Zielblob für den bestehenden Vorrat an.
126 Verlangt die exakte Größe des aktuell unterstützten Wallet-Formats.
127 Liest nur bei passender Größe und verlangt alle Walletbytes; Teilinhalte gelten nicht als gültiger Stand.
128 Schließt den NVS-Zugriff bereits vor der anschließenden Format- und Prüfsummenbewertung.
129 Prüft vollständiges Laden, erwartete Formatkennung und unterstützte Version.
130 Prüft zusätzlich die gespeicherte Prüfsumme und bricht bei Fehler ab; der vorhandene unlesbare Blob wird nicht mit dem Startwert überschrieben.
131 Übernimmt die bestätigte gespeicherte Karottenzahl; initialCarrots hat in diesem Zweig keine Wirkung.
132 Gibt Vorratsänderungen frei, weil ein gültiger Stand geladen wurde.
133 Markiert die dauerhafte Speicherung als verfügbar.
134 Meldet die erfolgreiche Wiederherstellung und beendet begin, ohne den Startvorrat neu zu vergeben.
136 Erzeugt ausschließlich beim fehlenden wallet-Schlüssel einen Datensatz mit initialCarrots.
137 Speichert diesen vollständigen Startdatensatz und prüft die exakt geschriebene Byteanzahl.
138 Schließt den erstmaligen Schreibzugriff.
139 Meldet einen gescheiterten Erstschreibvorgang, ohne walletLoaded freizugeben.
140 Übernimmt den erfolgreich erstmalig gespeicherten Startvorrat auch in den RAM.
141 Gibt danach Änderungen an diesem gültigen Vorrat frei.
142 Veröffentlicht den erfolgreichen Speicherstatus für die Oberfläche.
143 Bestätigt die erfolgreiche Erstanlage.
146 Öffnet das Spiel unter Verwendung des vom UI-Task gelieferten Zeitstempels.
148 Aktiviert die Animationslogik, die während geschlossener Seite nichts fortschaltet.
149 Öffnen beginnt ohne Pausenstatus, auch wenn zuvor ein anderes Spielbild pausiert war.
150 Merkt den Öffnungszeitpunkt; die spätere Displaybestätigung setzt den maßgeblichen Bildzeitpunkt erneut.
151 Fordert das erste Aufwachbild an und erhöht dabei durch start die Revision.
154 Schließt die Spielseite ohne Karottenverlust oder Zurücksetzen des gespeicherten Vorrats.
156 Entfernt auch beim Schließen einen eventuellen Ruhepausenstatus.
157 Kehrt bei schon geschlossenem Spiel zurück, um keine unnötige Revision zu erzeugen.
158 Deaktiviert die Animationsfortschaltung.
159 Verwirft einen noch nicht bestätigten Frameauftrag der nicht mehr sichtbaren Seite.
160 Markiert das Schließen als Zustandsänderung.
163 Pausiert eine geöffnete Spielseite, ohne Zustand, Bildindex oder Vorrat zu verändern.
165 Ignoriert Pausieren bei geschlossenem oder bereits pausiertem Spiel.
166 Friert die Fortschaltung über das Pausenflag ein; die UI zeichnet das Ruhebild unabhängig von der Pferderevision.
169 Setzt eine pausierte und weiterhin geöffnete Spielseite fort.
171 Ignoriert Fortsetzen bei geschlossenem oder gar nicht pausiertem Spiel.
172 Gibt die grundsätzliche Animationsfortschaltung wieder frei.
173 Verlangt aber zuerst die erneute Anzeige derselben eingefrorenen Pose, bevor eine neue Bildfrist beginnen kann.
174 Erhöht die Revision, damit die Oberfläche diesen erneuten Anzeigeauftrag erkennt.
177 Führt einen möglichen Animationsschritt aus; der Aufrufer soll die Funktion regelmäßig mit millis aufrufen.
179 Wartet bei geschlossener Seite, Pause, offenem Displayauftrag oder noch nicht verstrichener Mindestbilddauer; die unsigned-Zeitdifferenz verträgt millis-Überlauf.
180 Ermittelt die Anzahl Frames der aktuellen Phase aus der validierten Konfiguration.
181 Prüft nach Hochstufung auf 32 Bits, ob noch ein weiterer Frame in dieser Phase vorhanden ist; die Addition soll nicht im 16-Bit-Typ überlaufen.
183 Wechselt auf den nächsten nullbasierten Frameindex.
184 Fordert dessen tatsächlichen Transfer an; weitere update-Aufrufe dürfen ihn vorher nicht überspringen.
185 Meldet den neuen Frame durch die Revision an die Oberfläche.
186 Beendet diesen Schritt, ohne bereits den Übergang in die nächste Phase auszuführen.
188 Wählt nach Ablauf des letzten Bildes der Phase den nächsten Zustand.
190 Wechselt nach dem letzten Aufwachbild in das erste Idle-Bild.
191 Wechselt nach der Fressanimation in die Freudenanimation.
192 Kehrt nach der Freudenanimation in den ruhigen Idle-Zustand zurück.
193 Behandelt den Abschluss eines Idle-Durchlaufs gesondert.
194 Beginnt Idle bei mehreren Bildern wieder mit Frame null; so entsteht die wiederkehrende Ruheanimation.
195 Aktualisiert bei nur einem Idle-Bild lediglich die Zeit, ohne immer wieder denselben statischen Frame ins E-Paper zu schreiben.
196 Beendet den Idle-Zweig des switch; der nächste Schritt folgt erst in einem späteren update.
200 Prüft und startet genau eine Fütterung; der Zeitparameter ist derzeit für eine einheitliche Aufrufschnittstelle vorhanden.
202 Kennzeichnet now ausdrücklich als unbenutzt, weil der maßgebliche Fressbildzeitpunkt erst durch onFrameDisplayed entsteht.
203 Verlangt aktive Seite, keine Ruhepause, Idle-Phase, gültigen geladenen Vorrat und mindestens eine verfügbare Karotte.
204 Lehnt andernfalls die Fütterung ohne Animation und ohne Abbuchung ab.
205 Sichert zuerst den um eins verringerten Stand; bei Speicherfehler wird nicht gefressen und der bestätigte RAM-Stand bleibt gleich.
206 Startet erst nach erfolgreicher Abbuchung die Fressanimation bei Frame null.
207 Bestätigt eine tatsächlich dauerhaft abgebuchte Karotte und angenommene Fütterung.
210 Vergibt eine Belohnung als Karottenzuwachs unabhängig davon, ob die Pferdeseite geöffnet ist.
212 Verhindert Belohnungen ohne vorher erfolgreich geladenen oder angelegten Vorrat.
213 Bestimmt die größte darstellbare 32-Bit-Karottenzahl.
214 Prüft den verfügbaren Abstand zur Obergrenze vor der Addition und sättigt bei zu großer Belohnung auf maximum.
215 Meldet bei unverändertem Stand Erfolg ohne Flashschreiben, etwa bei Belohnung null oder schon maximalem Vorrat.
216 Delegiert eine tatsächliche Änderung an persist; true bedeutet auch hier dauerhafte Sicherung vor RAM-Übernahme.
219 Übernimmt die Bestätigung der Oberfläche, dass ein angeforderter Frame tatsächlich fertig angezeigt ist.
221 Ignoriert Bestätigungen bei unsichtbarem, pausiertem oder bereits bestätigtem Frame; doppelte Bestätigung verlängert dessen Zeit nicht.
222 Beginnt jetzt die mindestens einzuhaltende sichtbare Bilddauer mit dem übergebenen Abschlusszeitpunkt.
223 Gibt nach dieser Bestätigung spätere zeitgesteuerte update-Schritte frei.
226 Liefert die aktuelle Animationsphase ohne deren Zustand zu verändern.
227 Liefert den aktuellen nullbasierten Frameindex für die Auswahl der Bilddaten.
228 Liefert den bestätigten Karottenstand für den Vorratszähler auf dem Display.
229 Liefert die Revision, mit der der UI-Controller Änderungen von Frame, Vorrat und Speicherstatus erkennt.
230 Liefert das Aktivflag; ein pausiertes, geöffnetes Spiel ist dabei weiterhin aktiv.
231 Verlangt sowohl einen gültigen geladenen Vorrat als auch einen erfolgreichen letzten Speicherstatus für die Verfügbarkeitsanzeige.
""")
SECTIONS["src/horse_game.cpp"] = [(1, "Abhängigkeiten, Walletformat und interner Zustand"), (35, "checksum und makeWallet: prüfbarer Vorratsdatensatz"), (54, "setStorageReady: Speicherstatus an die UI melden"), (59, "persist: dauerhafte Änderung vor RAM-Übernahme"), (78, "frameCount und start: Phase und Bildauftrag"), (100, "begin: Konfiguration, Wiederherstellung und Erstanlage"), (146, "open und close: Spielseite öffnen und schließen"), (163, "pause und resume: Pose im Ruhemodus erhalten"), (177, "update: bestätigte Bilder zeitgesteuert weiterschalten"), (200, "feed: genau eine Karotte abbuchen"), (210, "awardCarrots: Belohnung ohne Überlauf"), (219, "onFrameDisplayed: echte Sichtbarkeit bestätigen"), (226, "Öffentliche Zustandsabfragen")]

INTRO = """# Tastatur, WLAN und Pferdespiel – jede Quellzeile erklärt

Dieses Kapitel erklärt den lokalen Quellstand vom 13. Dezember 2026. Es umfasst sieben Dateien mit insgesamt **1024 Originalzeilen**, einschließlich Kommentaren, Klammern und Leerzeilen. Die Tabellen übernehmen die tatsächlichen Quellzeilen und erklären bei jeder Logikzeile ihre Aufgabe, Bedingungen, Daten und Fehlerfolgen. Die SHA-256-Angabe pro Datei bindet die Erklärung an den gelesenen Quellstand. Eine spätere Änderung am Programm kann Zeilennummern und Aussagen verschieben.

Die drei Module lassen sich einzeln verstehen: Die Tastatur liefert Ereignisse über eine Queue an die Oberfläche. Das WLAN-Modul verwaltet Suche und Anmeldung als Zustandsmaschine. Das Pferdespiel verwaltet Animation und gespeicherte Karotten lokal. Der Controller in `lubo_ui.cpp` und der Renderer in `lubo_renderer.cpp` nutzen diese Schnittstellen; `main.cpp` verbindet nur noch deren Start- und Aktualisierungsaufrufe. Die `horse_assets.h` erklärt zusätzlich den Vertrag des Bitmapdecoders; dessen Implementierung in `src/horse_assets.cpp` ist eine separate Datei.

Lies zuerst die vier Header als Verträge und anschließend die drei Implementierungen. `bool` steht für wahr oder falsch, `&` an einem Parameter für eine Referenz auf vorhandene Daten, `const` für lesenden Zugriff und `::` für die Zuordnung zu einem Namensraum. Bei `if` müssen Bedingungen erfüllt sein, `return` beendet die Funktion und `continue` beginnt die nächste Schleifenrunde. Ein Handle ist hier ein Verweis auf eine vom Betriebssystem verwaltete Queue oder einen Task.

Eine Zeile mit **Leerzeile** hat keine Laufzeitwirkung und trennt Abschnitte. Reine öffnende und schließende Klammern werden mit ihrem konkreten Strukturbezug erklärt. `true` von einer Startfunktion bedeutet häufig nur „Auftrag angenommen“: Ob die Anmeldung wirklich gelingt, wird später geprüft. Bei den Pferdefunktionen `feed` und `awardCarrots` ist dagegen die dauerhafte Sicherung der Änderung entscheidend.

## Zusammenspiel und zeitliche Grenzen

```mermaid
flowchart LR
    K[KeebDeck über I²C] --> T[Tastaturtask]
    T --> Q[Ereignisqueue]
    Q --> U[Seitensteuerung: lubo_ui]
    U --> W[WLAN-Zustandsmaschine]
    U --> H[Pferde-Zustandsmaschine]
    H --> N[(NVS: Karotten)]
    W --> C[(NVS: WLAN-Daten)]
    U --> D[E-Paper-Transfer]
    D -->|onFrameDisplayed| H
```

Der Tastaturtask läuft unabhängig vom Displaytransfer. WLAN-`update` und Pferde-`update` werden dagegen von der UI-Schleife aufgerufen. Die Prüfungen reagieren erst beim nächsten Aufruf: Die 20 Sekunden WLAN-Frist sind keine Echtzeitgarantie, wenn die Oberfläche gerade länger im Displaytreiber wartet. Die Framezeit des Pferdes beginnt ausdrücklich **nach** dem Transfer und nicht nach dessen Anforderung.

## Belastbare Stärken

| Stärke | Wirkung und Fundstelle |
| --- | --- |
| Eingabe während E-Paper-Transfer | Separater Task und 128 Ereignisplätze verhindern, dass jede langsame Anzeige sofort Tastendrücke blockiert; [chat_keyboard.cpp:193](../../src/chat_keyboard.cpp#L193), [241](../../src/chat_keyboard.cpp#L241). |
| Überlauf ist definiert | `enqueue` leert bei voller Queue und sendet Escape. Eingabe kann verloren gehen, aber die Fortsetzung mit still fehlenden Passwortzeichen wird vermieden; [chat_keyboard.cpp:63](../../src/chat_keyboard.cpp#L63). |
| Mehrere Leertastenkontakte werden zusammengeführt | Drei Kontakte ergeben einen logischen Druck; eine gehaltene Taste ist als Wiederholung erkennbar. Die Oberfläche kann deshalb eine Karotte je frischem Druck abbuchen; [chat_keyboard.cpp:126](../../src/chat_keyboard.cpp#L126), [149](../../src/chat_keyboard.cpp#L149), [176](../../src/chat_keyboard.cpp#L176). |
| Zugangsdaten erst nach Erfolg | Neue Daten ersetzen den gespeicherten Stand erst nach tatsächlicher Anmeldung. Unveränderte Daten werden nicht wiederholt geschrieben; [chat_wifi.cpp:95](../../src/chat_wifi.cpp#L95), [318](../../src/chat_wifi.cpp#L318). |
| Fehlerarten sind unterscheidbar | Vorzeitiger Core-Scanstatus, echter Treiberfehler, widersprüchliche Ergebniszahl und eigene Frist haben getrennte Pfade; [chat_wifi.cpp:276](../../src/chat_wifi.cpp#L276). |
| Vorrat erst sichern, dann animieren | `persist` ändert den bestätigten RAM-Stand erst nach erfolgreichem Schreiben; `feed` beginnt erst danach mit Fressen. Ein Schreibfehler wird nicht als verbrauchte Karotte dargestellt; [horse_game.cpp:59](../../src/horse_game.cpp#L59), [200](../../src/horse_game.cpp#L200). |
| Beschädigter Vorrat wird erhalten | Ein vorhandener ungültiger Blob wird nicht durch Startkarotten überschrieben. Das verhindert eine unbeabsichtigte Neuvergabe bei Lesefehlern; [horse_game.cpp:123](../../src/horse_game.cpp#L123). |
| Animation folgt echter Sichtbarkeit | `awaitingDisplay` verhindert das Überspringen angeforderter Bilder; wiederholte Anzeigequittungen verlängern die Zeit nicht; [horse_game.cpp:177](../../src/horse_game.cpp#L177), [219](../../src/horse_game.cpp#L219). |
| Belohnung läuft nicht über | Vor der Addition wird der Abstand zu UINT32_MAX geprüft; der Stand sättigt statt auf null umzuschlagen; [horse_game.cpp:210](../../src/horse_game.cpp#L210). |

## Schwächen und Grenzen des vorhandenen Codes

Die folgenden Punkte unterscheiden belegte Grenzen von möglichen späteren Verbesserungen. Sie behaupten keine bereits implementierte Lösung.

| Grenze | Konkrete Folge und Fundstelle |
| --- | --- |
| Begrenzte Eingabequeue | 128 Ereignisse sind endlich; bei Überlauf wird die gesamte aktuelle Queue durch Escape ersetzt. Eine lange blockierte UI oder sehr schnelle Eingabe kann deshalb eine Eingabe abbrechen; [chat_keyboard.cpp:65](../../src/chat_keyboard.cpp#L65). Ein eigener Überlaufhinweis wäre für Nutzer eindeutiger als die heutige Escapeaktion. |
| US-ASCII-Zeicheneingabe | Die beiden Matrixtabellen und `Event.character` liefern einzelne Zeichen; eine deutsche Belegung und die Eingabe mehrbyteiger UTF-8-Zeichen sind damit nicht umgesetzt; [chat_keyboard.cpp:31](../../src/chat_keyboard.cpp#L31), [chat_keyboard.h:29](../../include/chat_keyboard.h#L29). |
| Ein gemeinsamer globaler Modulzustand | Tastatur, WLAN und Pferd sind keine unabhängig erzeugbaren Instanzen. Für ein Gerät ist das übersichtlich; mehrere Tastaturen oder mehrere getrennte Pferde bräuchten eine andere Zustandskapselung; jeweilige private Zustandsblöcke am Dateianfang. |
| Initialisierungsfehler der Tastatur kommen bisher nicht zur Anzeige | `chat_keyboard::begin` liefert zwar false und räumt seine Ressourcen auf; der Aufruf in [main.cpp::setup](../../src/main.cpp) wertet das Ergebnis jedoch nicht aus. Ein Bus- oder Taskfehler kann daher als ausbleibende Eingabe erscheinen. |
| WLAN-Zugangsdaten werden hier nicht eigens verschlüsselt | `Credentials` enthält SSID und Passwort als Zeichenfelder; `putBytes` schreibt sie direkt in NVS. Dieses Modul aktiviert weder Flash- noch NVS-Verschlüsselung; physischer Ausleseschutz muss bei Bedarf an anderer Stelle eingerichtet werden; [chat_wifi.cpp:19](../../src/chat_wifi.cpp#L19), [106](../../src/chat_wifi.cpp#L106). |
| Begrenzte Netz- und Passwortunterstützung | Reines WPA3, Enterprise, versteckte SSIDs in der Auswahl und nicht druckbare beziehungsweise Nicht-ASCII-Passphrasen werden durch den vorhandenen Ablauf nicht unterstützt; [chat_wifi.cpp:49](../../src/chat_wifi.cpp#L49), [111](../../src/chat_wifi.cpp#L111), [197](../../src/chat_wifi.cpp#L197). Ein Captive-Portal-Ablauf ist hier nicht vorhanden. |
| Zusammenführung nur nach SSID | Gleiche Namen werden auf den stärkeren Access Point reduziert, ohne BSSID oder Sicherheitstyp als eigene Auswahl zu erhalten. Unterschiedliche Netze mit gleichem Namen sind dadurch in der Liste nicht getrennt auswählbar; [chat_wifi.cpp:134](../../src/chat_wifi.cpp#L134). |
| Formatprüfung kann Netztyp nicht immer kennen | `connect` prüft Sicherheit und Offenheit nur für Namen aus der aktuellen Liste. Bei einem direkt übergebenen anderen Namen erfolgen SSID-/Passwortformatprüfung und dann Anmeldung; [chat_wifi.cpp:365](../../src/chat_wifi.cpp#L365). Die derzeitige UI wählt aus der Liste. |
| UI-getriebene Fristen | Die WLAN-Frist wird in `update` bewertet und kann während eines blockierenden Displayaufrufs erst später verarbeitet werden; [chat_wifi.cpp:298](../../src/chat_wifi.cpp#L298), Aufruf in `main.cpp::loop`. |
| Vorratsprüfsumme ist kein Manipulationsschutz | Feste Kennung, Version und FNV-artige Prüfsumme erkennen zufällige Fehler, enthalten aber kein Geheimnis. Wer den Blob verändern kann, kann auch die Prüfsumme nachbilden; [horse_game.cpp:35](../../src/horse_game.cpp#L35). |
| Vorratsformat hat noch keine Migration oder Reparaturoberfläche | Version ungleich eins oder unlesbare Daten sperren Änderungen. Der bisherige Stand wird erhalten, aber eine kontrollierte Reparatur beziehungsweise Migration ist nicht implementiert; [horse_game.cpp:129](../../src/horse_game.cpp#L129). |
| Dauerhafte Aktion und sichtbare Reaktion sind getrennt | Nach erfolgreicher Abbuchung kann ein Stromausfall vor der Animation auftreten. Der reduzierte Vorrat bleibt erhalten; ein offener Animationsauftrag wird nicht gespeichert; [horse_game.cpp:205](../../src/horse_game.cpp#L205). Das ist der Preis der derzeitigen Reihenfolge „erst sichern, dann fressen“. |
| Clipkonfiguration braucht passende Bilddaten | `begin` korrigiert nur null Bildzahlen und null Zeit. Es prüft nicht, ob die Anzahl mit dem Decoder oder dem tatsächlichen Assetpaket übereinstimmt; [horse_game.cpp:104](../../src/horse_game.cpp#L104), [horse_assets.h:14](../../include/horse_assets.h#L14). Die aktuelle UI ermittelt die Zahlen aus `horse_assets::frameCount`. |

## So lässt sich der Code weiterverwenden und erweitern

### Eine zusätzliche Taste oder ein anderes Layout

1. Bestimme anhand des tatsächlichen Keyboardprotokolls Zeile, Spalte und Druckbit. Die Matrixposition ist nicht automatisch die optische Tastaturposition.
2. Für ein ASCII-Zeichen ändere die passende Position in `kPlain` und `kShift` in [chat_keyboard.cpp:31](../../src/chat_keyboard.cpp#L31). Für eine neue Bedienaktion ergänze zuerst `Key` im Header und dann die Zuordnung in `translate`.
3. Lege in `repeatable` ausdrücklich fest, ob gehaltene Taste wiederholt werden darf. Aktionen wie Senden oder Karottenfüttern sollen nicht ungewollt mehrfach laufen.
4. Verarbeite die neue Aktion im passenden Controllerzweig von `lubo_ui.cpp::handleKey` beziehungsweise `handleChatKey`; das Tastaturmodul soll keine Nachrichten senden oder Spielzustände direkt verändern. Text- und Cursoroperationen gehören in den Editor, Pixeloperationen in den Renderer.
5. Ergänze einen realen Matrixdruck und ein Loslassen im [Decoder-Test](../../tests/chat_keyboard/decoder_test.cpp), inklusive Modifikatoren und Wiederholung. Starte danach aus dem Projektordner `./tests/chat_keyboard/run.ps1`.

Für UTF-8-Zeicheneingabe genügt ein anderer Tabellenbuchstabe nicht: `char` trägt nur ein Byte. Dazu müssten Ereignisformat, Queuekopie und die Cursorbearbeitung im UI gemeinsam auf mehrbyteige Zeichen vorbereitet werden.

### WLAN-Ablauf in einem anderen Gerät nutzen

1. Übernimm `chat_wifi.h` und `chat_wifi.cpp` in eine Arduino-ESP32-Anwendung mit `WiFi` und `Preferences`.
2. Rufe `chat_wifi::begin()` einmal und `chat_wifi::update()` fortlaufend aus demselben UI-Task auf. Das Modul braucht selbst keinen Displaytreiber.
3. Zeige Zustand, Meldung und `networkCount`/`network(index)` an. Übergib die unveränderte SSID an `connect`; verwende keine für die Anzeige gekürzte oder umgeschriebene Kopie.
4. Behandle `connect(...) == true` als gestarteten Versuch. Erst `state() == Connected` ist die erfolgreiche Anmeldung; die Meldung kann zusätzlich vor einem NVS-Speicherfehler warnen.
5. Soll ein weiterer Sicherheitstyp unterstützt werden, ergänze nicht nur `supportedAuthentication`: Prüfe auch die nötigen Anmeldedaten, Coreunterstützung und Eingabeoberfläche. Eine Enterprise-Anmeldung benötigt beispielsweise andere Daten als eine einzelne PSK-Passphrase.
6. Prüfe neue Pfade mit [wifi_test.cpp](../../tests/wifi-host/wifi_test.cpp) und `./tests/wifi-host/run.ps1`. Ein Hosttest simuliert den Funkstatus; Empfang und Routeranmeldung müssen zusätzlich am Gerät funktionieren.

### Ein Lernspiel mit Karottenbelohnung anbinden

1. Initialisiere `horse_game::begin(...)` nur beim Programmstart, nicht für jede gelöste Aufgabe. Sonst würdest du Animations- und Ladezustand unnötig zurücksetzen.
2. Rufe beim eindeutig bestätigten Abschluss einer Aufgabe beispielsweise `horse_game::awardCarrots(2)` auf. Nur true bestätigt die angenommene Belohnung; false muss als Speicherproblem behandelt werden.
3. Verhindere auf Spielseite, dass derselbe Abschluss bei jedem `loop` erneut belohnt wird. `awardCarrots` besitzt keine Aufgabenkennung und erkennt doppelte Belohnungsaufträge nicht.
4. Führe für F6 `open`, regelmäßiges `update` und erst nach erfolgreichem Transfer `onFrameDisplayed(millis())` aus. Bei Seitenwechsel `close`, bei Ruhe `pause` und beim Aufwecken `resume` verwenden.
5. Ändere einen später gewünschten Startvorrat in `lubo_ui.cpp::kHorseStartingCarrots`. Für diese Testphase bleibt der Wert 800. Ein vorhandenes Wallet wird absichtlich nicht neu aufgefüllt; ein Startwert ist keine nachträgliche Kontokorrektur.
6. Prüfe Fütterung, Belohnung, Überlauf, Stromneustart-Simulation und Speicherfehler mit [horse_test.cpp](../../tests/horse-host/horse_test.cpp) und `./tests/horse-host/run.ps1`.

### Neue Pferdezustände oder Grafiken

Ergänze einen neuen Zustand zuerst in `horse_game::State`. Passe dann Clipsdaten, `frameCount`, die Übergänge in `update` und die Zuordnung des Assetdecoders gemeinsam an. Der Decodervertrag in `horse_assets.h` fordert 400 × 300 Pixel, 15000 Zielbytes und höchstwertiges Bit zuerst mit eins für Schwarz. Ein größerer Frame benötigt eine koordinierte Anpassung von Konstanten, Zielpuffer und Displaydarstellung. Eine geänderte Bildanzahl muss mit den tatsächlich exportierten Bildern übereinstimmen.

## Offene Arbeit am Produkt

Die folgenden Punkte sind anhand des vorhandenen Codes offen; ihre Reihenfolge ist ein Vorschlag für die Weiterentwicklung, keine bereits erfolgte Änderung.

- **F1 bis F5 implementieren:** Die Seitensteuerung in `lubo_ui.cpp` bietet bisher die Spielseiten, aber keine Lernaufgaben oder Belohnungsregeln. Aufgabenlogik und eindeutige Vergabe müssen vor dem Aufruf von `awardCarrots` feststehen.
- **Testvorrat vor Fertigstellung umstellen:** Der vorhandene Startwert ist 800 in [lubo_ui.cpp](../../src/lubo_ui.cpp). Im Codekommentar ist die spätere Umstellung auf fünf für die fertige Version vorgesehen. Bestehende Vorräte bleiben dabei erhalten.
- **Fehler verständlich sichtbar machen:** Fehlgeschlagenen Tastaturstart, Queueüberlauf und einen unlesbaren Pferdevorrat gezielt auf dem Display erklären. Die Module liefern dafür bereits Ergebnisse oder Status; nicht jeder Fall wird im UI eigens dargestellt.
- **Speicherpflege festlegen:** Für ein beschädigtes Wallet und zukünftige Formatversionen braucht es einen bewussten Reparatur-/Migrationsweg. Automatisches Löschen würde den derzeitigen Schutz vor unbeabsichtigter Neuvergabe aufheben.
- **WLAN-Anforderungen entscheiden:** Deutsche beziehungsweise Unicode-Passphrasen, versteckte Netze, Captive Portal oder Enterprise benötigen jeweils gezielte Erweiterungen. Der aktuelle Ansatz deckt den dokumentierten einfachen Heimnetzablauf ab.
- **Grenzen am realen Gerät abnehmen:** Queueverhalten während langer Vollrefreshs, Tastaturabziehen/-wiederanstecken, Routerausfall, Speicherausfall und Aufwecken mitten in der Pferdeanimation gezielt beobachten. Die bestehenden Hosttests decken wichtige Logik ab, ersetzen diese Hardwarebeobachtung aber nicht.

Die nachfolgenden Tabellen bilden die vollständige Zeilenerklärung. Für diesen Dokumentationsauftrag wurden keine Firmware geändert, keine Zugangsdaten gelesen, keine Nachrichten versendet und keine Hardware geflasht. Die Kapitelgenerierung prüft Abdeckung und Quellstand; die genannten Software- und Gerätetests sind Anleitungen für die Weiterarbeit, keine hier behaupteten Testläufe.
"""


def escaped(value):
    return html.escape(value, quote=False).replace("|", "&#124;")


def build():
    document = [INTRO]
    report = {"chapter": OUT.relative_to(ROOT).as_posix(), "hashNormalization": "CRLF -> LF", "files": []}
    total = 0
    order = ["include/chat_keyboard.h", "include/chat_wifi.h", "include/horse_game.h", "include/horse_assets.h", "src/chat_keyboard.cpp", "src/chat_wifi.cpp", "src/horse_game.cpp"]
    for path in order:
        raw = (ROOT / path).read_bytes()
        lines = raw.decode("utf-8-sig").splitlines()
        digest = hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest()
        annotations = ANNOTATIONS[path]
        headings = dict(SECTIONS[path])
        stack = []
        previous = None
        current_heading = ""
        document += [f"\n## Datei: {path}\n", f"Quelle: [{path}](../../{path}) · **{len(lines)} Zeilen** · SHA-256 (LF-normalisiert): `{digest}`\n"]
        used = set()
        covered = []
        for number, line in enumerate(lines, 1):
            if number in headings:
                current_heading = headings[number]
                document += [f"\n### {current_heading}\n", "| Zeile | Code | Erklärung |\n| --- | --- | --- |"]
            stripped = line.strip()
            if not stripped:
                explanation = f"Leerzeile: trennt die Codeabschnitte innerhalb von „{current_heading}“; sie führt keine Anweisung aus."
                code = "<em>Leerzeile</em>"
            else:
                code = f"<code>{escaped(line)}</code>"
                if number in annotations:
                    explanation = annotations[number]
                    used.add(number)
                elif stripped == "{":
                    if previous is None:
                        raise ValueError(f"Klammer ohne Kontext: {path}:{number}")
                    context_number, context = previous
                    explanation = f"Öffnet den Block zur Deklaration/Bedingung aus Zeile {context_number}: <code>{escaped(context)}</code>."
                elif stripped in {"}", "};"}:
                    if not stack:
                        raise ValueError(f"Schließklammer ohne Kontext: {path}:{number}")
                    opened, context_number, context = stack[-1]
                    explanation = f"Schließt den in Zeile {opened} geöffneten Block zu <code>{escaped(context)}</code> (zugehörige Deklaration/Bedingung in Zeile {context_number})."
                    if stripped.endswith(";"):
                        explanation += " Das Semikolon beendet die Typdeklaration."
                else:
                    raise ValueError(f"FEHLENDE konkrete Zeilenerklärung: {path}:{number}: {line}")
                if stripped == "{":
                    stack.append((number, *previous))
                elif stripped in {"}", "};"} or stripped.startswith("},"):
                    if not stack:
                        raise ValueError(f"Klammerstapel leer: {path}:{number}")
                    stack.pop()
                previous = number, stripped
            document.append(f"| {number} | {code} | {explanation} |")
            covered.append(number)
        if stack:
            raise ValueError(f"Nicht geschlossene Klammern: {path}: {stack}")
        if used != set(annotations):
            raise ValueError(f"Unbenutzte Erklärung: {path}: {set(annotations) - used}")
        if covered != list(range(1, len(lines) + 1)):
            raise ValueError(f"Abdeckung nicht lückenlos: {path}")
        total += len(lines)
        report["files"].append({"path": path, "lines": len(lines), "covered": len(covered), "sha256": digest})
    report["totalLines"] = total
    if total != 1024:
        raise ValueError(f"Quellumfang hat sich geändert: erwartet 1024, erhalten {total}")
    document += [f"\n## Abdeckungsnachweis\n\nDieses Kapitel erklärt **{total} von {total} Originalzeilen** in sieben Dateien. Jede Datei besitzt genau eine Tabellenzeile für jede fortlaufende Originalzeilennummer. Die Generierung bricht bei fehlender konkreter Logikerklärung, doppelter Erklärung oder unstimmiger Struktur ab. Der Generator liegt in [_build/build_03.py](_build/build_03.py), die maschinenlesbare Quelldateiliste mit SHA-256-Werten in [_build/03-coverage.json](_build/03-coverage.json).\n"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(document) + "\n", encoding="utf-8")
    report_path = OUT.parent / "_build/03-coverage.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUT), "files": len(order), "coveredLines": total, "bytes": OUT.stat().st_size}, ensure_ascii=False))


if __name__ == "__main__":
    build()
