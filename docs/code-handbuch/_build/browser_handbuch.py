"""Dokumentiert Papas lokalen HTML-Client ohne Quelldateiänderung."""
from pathlib import Path
import hashlib
import html

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "chat-test/index.html"
OUT = ROOT / "docs/code-handbuch/06-papas-browser-client.md"
LINES = SOURCE.read_text(encoding="utf-8-sig").splitlines()
NOTES = {}

def notes(block):
    for row in block.strip().splitlines():
        number, explanation = row.split(" ", 1)
        number = int(number)
        if number in NOTES:
            raise ValueError(f"Doppelte Erklärung für Zeile {number}")
        NOTES[number] = explanation

notes(r"""
1 Aktiviert den HTML5-Standardmodus statt historischer Browser-Kompatibilitätsmodi.
2 Öffnet das HTML-Dokument und legt Deutsch als Sprache für Browser und Vorlesesoftware fest.
3 Öffnet den Kopfbereich mit Metadaten, Seitentitel und CSS; dieser Bereich ist kein sichtbarer Chatinhalt.
4 Legt UTF-8 für Umlaute und Sonderzeichen der Seite fest.
5 Passt die Darstellungsbreite an das Gerät an und verhindert eine künstlich breite Desktopansicht auf kleinen Bildschirmen.
6 Setzt den Titel des Browsertabs auf Lubo und den Testzweck.
7 Beginnt das direkt eingebettete Stylesheet; für die Darstellung muss keine externe CSS-Datei geladen werden.
8 Beginnt die globalen Standardwerte am Dokumentwurzelelement.
9 Beginnt die mehrzeilige Schrift-Kurzschreibweise für Größe, Zeilenhöhe und Schriftfamilien.
10 Wählt 16 Pixel Schriftgröße, Zeilenhöhe 1,5 und zunächst die Systemschrift.
11 Nennt die Apple-Systemschrift als nächste Schriftalternative.
12 Nennt BlinkMacSystemFont als weitere Systemschriftalternative.
13 Nennt Segoe UI, falls vorherige Systemschriftoptionen nicht greifen.
14 Beendet die Schriftliste mit einer allgemeinen serifenlosen Ersatzschrift.
15 Setzt die dunkelblaue Standardtextfarbe der Seite.
16 Setzt den sehr hellen Hintergrund außerhalb der weißen Karten.
17 Legt die grünliche Akzentfarbe für unterstützte native Formularelemente fest.
18 Schließt die globalen Wurzelstile.
19 Öffnet eine Regel für jedes Element der Seite.
20 Rechnet bei Breiten und Höhen Rahmen und Innenabstand mit ein; Eingaben laufen so nicht durch zusätzliches Padding aus ihrer Spalte.
21 Schließt die allgemeine Boxgrößenregel.
22 Beginnt die Formatierung des Dokumentkörpers.
23 Entfernt den standardmäßigen Außenabstand des Browsers.
24 Schließt die body-Regel.
25 Beginnt das Layout des zentralen Hauptinhalts.
26 Begrenzt die Inhaltsbreite auf 760 Pixel und lässt auf kleinen Fenstern insgesamt 32 Pixel seitlichen Platz.
27 Zentriert main horizontal und gibt oben und unten 44 Pixel Außenabstand.
28 Schließt die main-Regel.
29 Beginnt die Regel für den Einleitungskopf.
30 Trennt den Kopf mit 28 Pixeln vom ersten Kartenbereich.
31 Schließt die header-Regel.
32 Beginnt die Formatierung des Markennamens Lubo.
33 Vergrößert die Marke auf das 1,25-Fache der Grundschriftgröße.
34 Setzt die Marke besonders fett.
35 Färbt die Marke im grünen Seitenakzent.
36 Rückt die Markenbuchstaben etwas enger zusammen.
37 Schließt die Markenregel.
38 Beginnt die Formatierung der Hauptüberschrift.
39 Setzt zehn Pixel Abstand davor und sechs Pixel danach.
40 Skaliert die Überschrift mit der Fensterbreite, hält sie aber zwischen 1,65 und 2,3 rem.
41 Verringert auch den Buchstabenabstand der Hauptüberschrift.
42 Verwendet eine engere Zeilenhöhe für mehrzeilige Überschriften.
43 Schließt die h1-Regel.
44 Beginnt eine gemeinsame Farbauswahl für den Einleitungsabsatz.
45 Nimmt die erläuternden Hinweise in dieselbe Farbregel auf.
46 Nimmt die Fußzeile auf und öffnet die gemeinsame Deklaration.
47 Färbt diese sekundären Texte gedeckter als normalen Chattext.
48 Schließt die gemeinsame Regel für Einleitung, Hinweise und Fußzeile.
49 Beginnt die ergänzende Abstandregel des Einleitungsabsatzes.
50 Entfernt dessen Standardaußenabstand; die Überschrift steuert die Abstände.
51 Schließt die Regel des Einleitungsabsatzes.
52 Beginnt die gemeinsame Gestaltung der Einrichtungs- und Chatkarte.
53 Gibt beiden Karten einen weißen Hintergrund.
54 Zeichnet einen dünnen hellen Rand um jede Karte.
55 Rundet die Kartenecken mit 16 Pixeln Radius.
56 Legt 22 Pixel Innenabstand zwischen Kartenrand und Inhalt fest.
57 Trennt aufeinanderfolgende Karten um 18 Pixel.
58 Schließt die Kartenregel.
59 Beginnt die Formatierung des aufklappbaren Einrichtungs-Titels.
60 Zeigt beim Darüberfahren einen Handcursor als Hinweis auf die Klickfunktion.
61 Hebt den aufklappbaren Titel durch erhöhte Schriftstärke hervor.
62 Schließt die summary-Regel.
63 Beginnt die Abstandregel des Formulars mit API-Zugangsdaten.
64 Trennt das Formular um 18 Pixel von der Aufklappüberschrift.
65 Schließt die Regel des Zugangsformulars.
66 Beginnt die gemeinsame Formatierung aller Formularbeschriftungen.
67 Stellt Beschriftungen in einer eigenen Zeile über dem jeweiligen Feld dar.
68 Verkleinert die Beschriftung auf 0,9 rem.
69 Macht die Beschriftung etwas fetter als normalen Fließtext.
70 Schafft 14 Pixel davor und sechs Pixel zwischen Beschriftung und Eingabe.
71 Schließt die label-Regel.
72 Beginnt die gemeinsame Schriftauswahl für einzeilige Eingaben.
73 Nimmt mehrzeilige Texteingaben auf.
74 Nimmt Schaltflächen auf und öffnet die gemeinsame Regel.
75 Lässt alle drei Arten die Seitenschrift statt unterschiedlicher Browser-Standardschriften verwenden.
76 Schließt die gemeinsame Formularschriftregel.
77 Beginnt die gemeinsame Darstellung einzeiliger Eingaben.
78 Nimmt das Nachrichtenfeld textarea in dieselbe Regel auf.
79 Lässt diese Felder die ganze verfügbare Breite ihres Containers nutzen.
80 Setzt elf Pixel vertikalen und zwölf Pixel horizontalen Innenabstand.
81 Gibt Eingabefeldern einen sichtbaren graublauen Rahmen.
82 Rundet ihre Ecken mit acht Pixeln Radius.
83 Verwendet für Eingabetext dieselbe Textfarbe wie im umgebenden Inhalt.
84 Setzt den Feldhintergrund auf Weiß.
85 Schließt die gemeinsame Eingabefeldregel.
86 Beginnt die besondere Formatierung des mehrzeiligen Nachrichtenfelds.
87 Erlaubt manuelles Vergrößern in vertikaler Richtung, ohne das horizontale Layout zu verziehen.
88 Hält mindestens 76 Pixel Höhe für den Entwurf frei.
89 Schließt die textarea-Regel.
90 Beginnt die Standardgestaltung aller Schaltflächen.
91 Gibt Schaltflächen zehn Pixel Innenabstand vertikal und fünfzehn Pixel horizontal.
92 Reserviert einen ein Pixel breiten Rahmen zunächst unsichtbar; sekundäre Knöpfe erhalten später eine sichtbare Farbe.
93 Rundet Schaltflächenecken um acht Pixel.
94 Hebt den Schaltflächentext mit Schriftstärke 600 hervor.
95 Färbt primäre Schaltflächen im grünen Seitenakzent.
96 Setzt den Text darauf in Weiß.
97 Zeigt für benutzbare Schaltflächen einen Handcursor.
98 Schließt die Standard-Schaltflächenregel.
99 Beginnt die gemeinsame Fokusmarkierung für einzeilige Eingaben.
100 Nimmt das Nachrichtenfeld in diese Tastaturfokus-Regel auf.
101 Nimmt Schaltflächen in dieselbe Fokusmarkierung auf.
102 Nimmt den aufklappbaren Titel auf und öffnet die gemeinsame Fokusregel.
103 Zeichnet einen drei Pixel breiten sichtbaren Fokusrahmen für die Tastaturbedienung.
104 Setzt den Fokusrahmen drei Pixel vom eigentlichen Elementrand ab.
105 Schließt die gemeinsame Fokusregel.
106 Beginnt den Hoverzustand normaler Schaltflächen.
107 Verdunkelt deren Grün beim Darüberfahren.
108 Schließt die allgemeine Hoverregel.
109 Beginnt die alternative Gestaltung sekundärer Schaltflächen wie Kopieren und Aktualisieren.
110 Gibt ihnen einen sehr hellen statt kräftig grünen Hintergrund.
111 Verwendet darauf dunklen Text.
112 Macht ihren zuvor transparent reservierten Rahmen hellgrau sichtbar.
113 Schließt die Gestaltung sekundärer Schaltflächen.
114 Beginnt deren eigenen Hoverzustand.
115 Verdunkelt den hellen Hintergrund sekundärer Schaltflächen etwas.
116 Schließt die sekundäre Hoverregel.
117 Beginnt die Darstellung gesperrter Schaltflächen.
118 Macht gesperrte Schaltflächen halbtransparent.
119 Ersetzt den Handcursor durch den normalen Cursor, um die Sperre sichtbar zu machen.
120 Schließt die disabled-Regel; das tatsächliche Sperren übernimmt das HTML-Attribut beziehungsweise JavaScript.
121 Beginnt das Layout der Schaltflächengruppe im Einrichtungsformular.
122 Ordnet die Schaltflächen mit Flexbox nebeneinander an.
123 Lässt acht Pixel Abstand zwischen den Schaltflächen.
124 Erlaubt einen Zeilenumbruch, wenn die Gruppe nicht in eine Zeile passt.
125 Trennt die Gruppe um 14 Pixel vom vorherigen Eingabefeld.
126 Schließt die Regel der Aktionsgruppe.
127 Beginnt die Formatierung erläuternder Hinweise.
128 Verkleinert Hinweise auf 0,875 rem.
129 Setzt nur oberhalb des Hinweises 14 Pixel Außenabstand.
130 Schließt die Hinweisregel.
131 Beginnt die Anordnung von Nachrichtenüberschrift und Aktualisieren-Schaltfläche.
132 Stellt die beiden Elemente in eine Flexzeile.
133 Richtet sie vertikal mittig zueinander aus.
134 Schiebt Überschrift und Schaltfläche an die beiden Seiten der Zeile.
135 Erzwingt mindestens zwölf Pixel Abstand zwischen ihnen.
136 Schließt die Chatkopfregel.
137 Beginnt die Formatierung der Nachrichtenüberschrift h2.
138 Hält diese Überschrift auf normaler Grundschriftgröße.
139 Entfernt ihren Standardaußenabstand.
140 Schließt die h2-Regel.
141 Beginnt das Layout der Nachrichtenliste.
142 Verwendet Flexbox für die darin eingefügten Sprechblasen.
143 Ordnet die Nachrichten untereinander an.
144 Trennt aufeinanderfolgende Nachrichten um 14 Pixel.
145 Entfernt die sichtbare Nummerierung der semantisch weiterhin geordneten Liste.
146 Gibt der Liste oben und unten 20 Pixel Innenabstand.
147 Entfernt den Standardaußenabstand einer HTML-Liste.
148 Hält mindestens 200 Pixel Listenhöhe frei, auch bei leerem Chat.
149 Begrenzt die sichtbare Liste auf höchstens 420 Pixel Höhe.
150 Aktiviert vertikales Scrollen, wenn mehr Nachrichten enthalten sind.
151 Schließt die Nachrichtenlistenregel.
152 Beginnt die Gestaltung von Platzhaltern für einen leeren Chat.
153 Nutzt automatische Abstände zum Zentrieren des Platzhalters im Flexbereich.
154 Färbt den Platzhalter in einem zurückhaltenden Graublau.
155 Zentriert seinen Text horizontal.
156 Schließt die Leerzustandsregel.
157 Beginnt die Standardgestaltung einer eingehenden Sprechblase.
158 Richtet eine normale Blase links im Nachrichtenbereich aus.
159 Beschränkt ihre Breite auf 86 Prozent des Listenbereichs.
160 Gibt ihr elf Pixel vertikalen und vierzehn Pixel horizontalen Innenabstand.
161 Rundet drei Ecken stärker und die linke untere Ecke nur wenig, als angedeutete Sprechblasenrichtung.
162 Wählt einen hellen graublauen Blasenhintergrund.
163 Erlaubt Umbruch auch in langen Wörtern oder URLs, damit die Blase nicht horizontal überläuft.
164 Schließt die Standard-Sprechblasenregel.
165 Beginnt die abweichende Darstellung von Nachrichten mit der Klasse papa.
166 Richtet Papas Blasen rechts aus; die Logik ist fest auf diese Rolle bezogen.
167 Färbt Papas Blasen hellgrün.
168 Verlegt die kleine Ecke nach rechts unten, passend zur rechten Ausrichtung.
169 Schließt die Papa-Sprechblasenregel.
170 Beginnt die Regel für den eigentlichen Text innerhalb jeder Blase.
171 Erhält Zeilenumbrüche und Leerraum des Texts, lässt ihn aber weiterhin umbrechen.
172 Entfernt Standardabsätze um den Nachrichtentext.
173 Schließt die Regel des Blasentexts.
174 Beginnt die Formatierung der Metadatenzeile unter dem Text.
175 Stellt Absender und Zeit in einer eigenen Zeile dar.
176 Schafft fünf Pixel Abstand zum Nachrichtentext.
177 Färbt die Metadaten gedeckter als den Inhalt.
178 Verkleinert sie auf 0,8 rem.
179 Schließt die Metadatenregel.
180 Beginnt das Layout von Nachrichtenfeld und Senden-Schaltfläche.
181 Ordnet beide mit Flexbox nebeneinander an.
182 Richtet die Schaltfläche unten am mehrzeiligen Eingabefeld aus.
183 Lässt zehn Pixel Abstand zwischen Textfeld und Schaltfläche.
184 Trennt den Eingabebereich durch eine dünne Linie vom Chatverlauf.
185 Setzt oberhalb der Eingabeelemente 18 Pixel Innenabstand nach der Trennlinie.
186 Schließt das Eingabeformularlayout.
187 Beginnt die Gestaltung der Statuszeile unter den Karten.
188 Reserviert mindestens eine Textzeile Höhe, um Layoutsprünge zu verringern.
189 Setzt den Status etwas kleiner als normalen Text.
190 Färbt normale Statusmeldungen grünlich.
191 Schließt die normale Statusregel.
192 Beginnt die spezielle Gestaltung einer als Fehler markierten Statusmeldung.
193 Färbt Fehlerstatus rot; JavaScript schaltet dafür die Klasse error um.
194 Schließt die Fehlerstatusregel.
195 Beginnt die zusätzliche Größenregel der Fußzeile.
196 Verkleinert deren Text auf 0,875 rem.
197 Schließt die Fußzeilenregel.
198 Beginnt die Hilfsklasse für visuell versteckte, für Vorlesesoftware weiter vorhandene Beschriftungen.
199 Nimmt das Element aus dem normalen Layoutfluss.
200 Begrenzt seine Breite auf einen Pixel.
201 Begrenzt seine Höhe ebenfalls auf einen Pixel.
202 Entfernt Innenabstände, die den versteckten Bereich sonst vergrößern könnten.
203 Verbirgt Inhalt außerhalb der winzigen Box.
204 Schneidet den sichtbaren Bereich vollständig zusammen; das Label bleibt semantisch im Dokument.
205 Verhindert Zeilenumbrüche innerhalb dieses versteckten Labels.
206 Schließt die sr-only-Regel.
207 Öffnet Anpassungen für Fenster mit höchstens 520 Pixel Breite.
208 Beginnt die schmale Variante des Hauptinhalts.
209 Verringert dessen oberen Abstand von 44 auf 24 Pixel.
210 Schließt die schmale main-Regel.
211 Beginnt die schmale Kartenvariante.
212 Verringert den Karteninnenabstand von 22 auf 16 Pixel.
213 Schließt die schmale Kartenregel.
214 Beginnt die schmale Anordnung des Chatkopfs.
215 Richtet die darin enthaltenen Elemente links statt vertikal mittig aus.
216 Stellt Überschrift und Aktualisieren-Schaltfläche untereinander.
217 Schließt die schmale Chatkopfregel.
218 Beginnt die Anpassung der Aktualisieren-Schaltfläche im schmalen Chatkopf.
219 Lässt diese Schaltfläche die gesamte verfügbare Breite nutzen.
220 Schließt die schmale Schaltflächenregel.
221 Schließt den gesamten Mediaquery für kleine Fenster.
223 Beendet das eingebettete Stylesheet.
225 Schließt den Metadatenkopf nach der Stildefinition.
226 Öffnet den sichtbaren Dokumentkörper.
227 Öffnet den zentralen Hauptinhalt und damit den von CSS begrenzten Inhaltsbereich.
228 Beginnt die Einleitung mit Marke, Überschrift und kurzer Funktionsbeschreibung.
229 Zeigt den mit brand gestalteten Namen Lubo.
230 Zeigt die sichtbare Hauptüberschrift der Testseite.
231 Erläutert knapp den Zweck: senden, abrufen und Verbindung testen.
232 Schließt den Einleitungskopf.
234 Öffnet die zunächst aufgeklappte Einrichtungskarte; details erlaubt späteres Ein- und Ausklappen ohne eigenen Togglecode.
235 Definiert den anklickbaren Titel dieser Einrichtungskarte.
236 Beginnt das Verbindungsformular; JavaScript fängt dessen submit-Ereignis ab.
237 Verknüpft die Beschriftung API-Adresse über for mit dem Feld api.
238 Erstellt ein Pflicht-URL-Feld mit öffentlicher Produktionsadresse als Vorgabe; hier steht kein Zugangstoken.
239 Beschriftet das geheime API-Tokenfeld über dessen ID.
240 Erstellt das maskierte Pflicht-Tokenfeld, schaltet Autovervollständigung und Rechtschreibprüfung aus und nennt nur Platzhalternamen.
241 Beschriftet das Feld des gemeinsamen Nachrichtenschlüssels.
242 Erstellt ein maskiertes Pflichtfeld für genau 64 Hexzeichen; HTML-Prüfung ergänzt die spätere JavaScript-Prüfung.
243 Öffnet die flexibel umbrechende Schaltflächengruppe.
244 Erstellt einen normalen Button zur lokalen Schlüsselgenerierung; type button verhindert versehentliches Formularabsenden.
245 Erstellt den Button zum Kopieren des eingetragenen Schlüssels.
246 Erstellt den Submitbutton, der Verbinden und anfängliches Laden auslöst.
247 Schließt die Aktionsgruppe.
248 Erklärt den Zwei-Tab-Test und den gemeinsamen Schlüssel; weist auf dessen fehlende dauerhafte Speicherung nach Neuladen hin.
249 Schließt das Zugangsformular.
250 Schließt den aufklappbaren Einrichtungsbereich.
252 Öffnet die Chatkarte und gibt ihr für assistive Technik die Bezeichnung Chatverlauf.
253 Beginnt die gemeinsame Zeile für Nachrichtenüberschrift und Aktualisieren.
254 Setzt die Bereichsüberschrift Nachrichten.
255 Erstellt den zunächst gesperrten manuellen Abrufbutton; er wird erst nach erfolgreicher Verbindung freigegeben.
256 Schließt den Chatkopf.
257 Öffnet die geordnete Nachrichtenliste; aria-live polite kündigt neue Inhalte ohne dringliche Unterbrechung an.
258 Zeigt den anfänglichen Hinweis, dass zuerst eine Verbindung nötig ist.
259 Schließt die zunächst nur mit Platzhalter gefüllte Nachrichtenliste.
260 Öffnet das Formular für einen ausgehenden Text.
261 Gibt dem Textfeld eine für Vorlesesoftware erreichbare, visuell versteckte Beschriftung.
262 Erstellt ein zweizeiliges, zunächst gesperrtes Pflichtfeld; maxlength begrenzt die HTML-Eingabelänge, die spätere Kryptofunktion prüft zusätzlich UTF-8-Bytes.
263 Erstellt den zunächst gesperrten Submitbutton zum Senden.
264 Schließt das Nachrichtenformular.
265 Schließt die Chatkarte.
267 Erstellt die Statuszeile samt zugänglicher Liveankündigung und anfänglicher Meldung ohne Verbindung.
268 Zeigt den Hinweis auf clientseitige Verschlüsselung vor dem Senden.
269 Schließt den sichtbaren Hauptinhalt.
270 Startet JavaScript als Modul; seine Variablen werden dadurch nicht als normale globale Fenstereigenschaften angelegt.
""")

notes(r"""
271 Erzeugt den UTF-8-Encoder, der Text vor der AES-Verschlüsselung in Bytes umwandelt.
272 Erzeugt einen UTF-8-Decoder, der bei ungültigen Textbytes einen Fehler wirft, statt unbemerkt Ersatzzeichen einzusetzen.
274 Definiert die Umwandlung eines kleinen Bytearrays in einen Base64-String.
275 Macht aus den Bytewerten einen binären String und codiert ihn mit btoa; das ist Transportkodierung, keine Verschlüsselung.
276 Schließt die Base64-Ausgabefunktion.
278 Definiert die Gegenrichtung von Base64 zu Bytes.
279 Decodiert mit atob und überträgt jeden Zeichenwert in ein Uint8Array für Web Crypto.
280 Schließt die Base64-Eingabefunktion.
282 Beginnt die lokale Erzeugung eines neuen gemeinsamen Nachrichtenschlüssels.
283 Füllt 32 Bytes mit dem kryptografischen Browserzufall und beginnt deren Umwandlung in Hexzeichen.
284 Schreibt jedes Byte als zweistellige Hexzahl mit gegebenenfalls führender Null.
285 Fügt die 32 Hexpaare ohne Trennzeichen zu 64 Hexzeichen zusammen.
286 Beendet generateKey; es sendet den Schlüssel nicht an den Server.
288 Beginnt den Import eines eingetragenen Hexschlüssels in die Web-Crypto-Schlüsselverwaltung.
289 Verlangt exakt 64 Hexzeichen ohne Leerraum innerhalb des Schlüssels.
290 Beginnt die Ausnahme für einen falsch formatierten Schlüssel.
291 Beschreibt die verlangte Länge und Hexdarstellung, ohne den eingetragenen Wert zu zeigen.
292 Schließt den Fehlerkonstruktor für das Schlüsselformat.
293 Schließt den ungültigen Schlüsselzweig.
294 Teilt den Hexstring in Zeichenpaare und beginnt daraus ein Bytearray zu bilden.
295 Wandelt jedes Hexpaar als Zahl zur Basis 16 in genau einen Bytewert um.
296 Beendet die Konstruktion des 32-Byte-Schlüsselarrays.
297 Importiert rohe Bytes für AES-GCM; false macht das resultierende CryptoKey-Objekt nicht exportierbar und öffnet die erlaubten Verwendungen.
298 Erlaubt diesem CryptoKey die Verschlüsselung.
299 Erlaubt diesem CryptoKey auch die Entschlüsselung.
300 Schließt den asynchronen Importaufruf und gibt dessen Promise zurück.
301 Beendet importKey; das ursprüngliche Hexfeld wird dadurch nicht automatisch gelöscht.
303 Beginnt die asynchrone Erzeugung eines verschlüsselten API-Pakets für einen neuen Text.
304 Codiert den Nachrichtentext in UTF-8-Bytes; deren Anzahl kann von der Zeichenzahl abweichen.
305 Verwirft einen leeren Byteinhalt oder mehr als 4096 Bytes.
306 Wirft eine verständliche Längenmeldung, bevor Nonce und Paket erzeugt werden.
307 Schließt die Textlängenprüfung.
308 Erzeugt eine neue zufällige 12-Byte-Nonce für diesen Verschlüsselungsvorgang.
309 Beginnt die Umwandlung des Web-Crypto-Ergebnisses in ein bequem adressierbares Bytearray.
310 Wartet auf AES-GCM-Verschlüsselung des Texts.
311 Legt AES-GCM, die Nonce als iv und einen 128-Bit-Tag fest; additionalData/AAD wird nicht übergeben.
312 Übergibt den zuvor importierten gemeinsamen CryptoKey.
313 Übergibt den als UTF-8 codierten Klartext.
314 Schließt den asynchronen Verschlüsselungsaufruf.
315 Beendet die Bytearrayumwandlung; Web Crypto liefert Ciphertext mit anschließend angehängtem Tag.
316 Beginnt das exakt zur API passende verschlüsselte JSON-Paket.
317 Setzt die aktuell unterstützte Verschlüsselungsversion 1.
318 Erzeugt die zufällige Client-Nachrichtenkennung für Duplikaterkennung bei Wiederholungen.
319 Setzt die öffentliche Schlüsselkennung shared-key-v1, nicht den geheimen AES-Schlüssel.
320 Codiert die Nonce als Base64 für JSON.
321 Nimmt alle Ergebnisbytes außer den letzten 16 als Ciphertext und codiert sie in Base64.
322 Nimmt die letzten 16 Ergebnisbytes als GCM-Tag und codiert sie gesondert.
323 Schließt und liefert das sechs Felder umfassende Nachrichtenpaket.
324 Beendet encryptMessage; wiederholtes Aufrufen würde eine neue Kennung und Nonce erzeugen.
326 Beginnt die asynchrone Entschlüsselung eines empfangenen Nachrichtenobjekts.
327 Decodiert die empfangene Nonce aus Base64.
328 Decodiert den empfangenen Ciphertext aus Base64.
329 Decodiert den empfangenen GCM-Tag aus Base64.
330 Beginnt die Ablehnung eines nicht unterstützten Verschlüsselungsformats.
331 Erkennt eine von 1 abweichende Verschlüsselungsversion.
332 Erkennt eine Noncelänge ungleich zwölf Bytes.
333 Erkennt eine Taglänge ungleich sechzehn Bytes.
334 Öffnet den gemeinsamen Fehlerzweig bei mindestens einer solchen Abweichung.
335 Meldet ein unbekanntes Nachrichtenformat, bevor Web Crypto aufgerufen wird.
336 Schließt die Formatfehlerprüfung.
337 Reserviert ein Bytearray, in das Ciphertext und Tag gemeinsam passen.
338 Kopiert den Ciphertext an den Anfang des Arrays.
339 Hängt den Tag unmittelbar hinter den Ciphertext, wie Web Crypto es erwartet.
340 Wartet auf authentifizierte GCM-Entschlüsselung; ein unpassender Schlüssel oder Tag führt zu einer Ausnahme.
341 Verwendet dieselben Parameter wie beim Senden: AES-GCM, zwölf Noncebytes und 128-Bit-Tag ohne AAD.
342 Übergibt den gemeinsamen Schlüssel der erfassten Sitzung.
343 Übergibt das zusammengesetzte Ciphertext-Tag-Array.
344 Schließt den Entschlüsselungsaufruf.
345 Decodiert den authentifizierten Klartext streng als UTF-8 und gibt den Text zurück.
346 Beendet decryptMessage; die öffentliche keyId wird in dieser Funktion nicht gesondert geprüft.
348 Merkt sich das DOM-Eingabefeld für die API-Adresse.
349 Merkt sich das Verbindungsformular zum Registrieren seiner Ereignisse.
350 Merkt sich das maskierte API-Tokenfeld.
351 Merkt sich das maskierte Feld des gemeinsamen Nachrichtenschlüssels.
352 Merkt sich das Nachrichtenformular für den Sendefluss.
353 Merkt sich das Textfeld des ausgehenden Entwurfs.
354 Merkt sich die Nachrichtenliste, in die später DOM-Knoten eingefügt werden.
355 Merkt sich die Statuszeile für inform.
356 Merkt sich den manuellen Aktualisieren-Button.
357 Merkt sich den Senden-Button zur Freigabe und Sperre.
358 Reserviert den importierten CryptoKey; vor einer Verbindung ist er undefiniert.
359 Beginnt ohne aktiven API-Token im Sitzungsspeicher.
360 Beginnt ohne ausgewählte API-Basisadresse.
361 Setzt den flüchtigen Empfangscursor auf null, sodass zunächst der ganze Serververlauf geladen werden kann.
362 Kennzeichnet die Seite zunächst als nicht verbunden.
363 Hält fest, ob gerade eine manuell ausgelöste Aktion läuft; verhindert überlappende Bedienaktionen.
364 Reserviert den noch unbestätigten Text samt exakt verschlüsseltem Paket für einen manuellen Retry.
365 Initialisiert die Sitzungsgeneration als Epoche; ein Zugangswandel macht ältere asynchrone Ergebnisse ungültig.
366 Reserviert den AbortController der derzeit laufenden Anfrage.
367 Reserviert die Kennung des nächsten geplanten Polltimers.
368 Reserviert das Promise eines aktuell laufenden automatischen Abrufs.
369 Merkt sich, ob während einer anderen Aktion ein möglichst baldiger weiterer Abruf angefordert wurde.
370 Merkt sich einen früheren Pollfehler, damit nach Erholung eine Wieder-verbunden-Meldung erscheint.
371 Legt den normalen Abstand zwischen abgeschlossenen Abrufen und dem nächsten Timer auf fünf Sekunden fest.
372 Erzeugt ein Set bereits angezeigter Server-IDs, damit erneut gelieferte Nachrichten keine zweite Blase erhalten.
374 Definiert eine eigene Ausnahme für Ergebnisse aus einer inzwischen abgelösten Sitzung.
376 Beginnt das Erfassen eines konsistenten Sitzungsschnappschusses für eine asynchrone Operation.
377 Gibt Generation, API-Adresse, Token und Schlüssel der aktuellen Sitzung als eigenes Objekt zurück.
378 Beendet currentSession; spätere Änderungen an den globalen Variablen ändern diesen Schnappschuss nicht.
380 Definiert die Prüfung, ob eine Operation noch zu den aktuellen Zugangsdaten gehört.
381 Wirft SessionChangedError, wenn die erfasste Generation nicht mehr der aktuellen Epoche entspricht.
382 Schließt assertCurrent.
384 Beginnt das Stoppen eines noch geplanten automatischen Abrufs.
385 Löscht den Timeout, falls eine gültige Timerkennung vorhanden ist.
386 Entfernt die gespeicherte Timerkennung; eine schon laufende Anfrage wird dadurch nicht abgebrochen.
387 Schließt stopPolling.
389 Beginnt die Planung eines einzelnen nächsten Abrufs; ohne Argument gelten fünf Sekunden.
390 Löscht zuerst den bisherigen Timer, damit sich keine mehreren Polltimer ansammeln.
391 Plant nur bei aktiver Verbindung und sichtbarem Dokument einen neuen Abruf.
392 Legt einen Timeout mit der angegebenen Verzögerung an.
393 Entfernt beim Ablauf die Timerkennung, weil dieser Timer dann verbraucht ist.
394 Startet den asynchronen Abruf ohne dessen Promise im Timercallback abzuwarten; dessen eigene Funktion behandelt Fehler.
395 Schließt den Timeoutcallback und übergibt die gewünschte Verzögerung.
396 Beendet schedulePoll; es verwendet bewusst keinen starren setInterval-Takt.
398 Beginnt das Ungültigmachen einer aktiven oder gerade aufgebauten Sitzung.
399 Erhöht die Generation; alle zuvor erfassten Sitzungsschnappschüsse sind ab jetzt veraltet.
400 Markiert die Sitzung als nicht verbunden.
401 Entfernt die aktive CryptoKey-Referenz der Sitzung; das Formularfeld bleibt davon unabhängig bestehen.
402 Leert die aktive Tokenvariable.
403 Verwirft ein unbestätigtes Retrypaket dieser Sitzung.
404 Löscht einen noch gemerkten sofortigen Abrufwunsch.
405 Setzt den Pollfehlermerker für die alte Sitzung zurück.
406 Stoppt deren nächsten geplanten Polltimer.
407 Bricht eine gerade laufende Fetchanfrage ab, falls ein Controller existiert.
408 Beendet disconnect; es löscht an dieser Stelle weder DOM-Verlauf noch den alten Cursor.
410 Beginnt die gemeinsame Anzeige einer Statusmeldung mit optionaler Fehlermarkierung.
411 Setzt den Text über textContent; HTML in einer Meldung wird dadurch nicht als Markup ausgeführt.
412 Aktiviert oder entfernt die rote error-Klasse entsprechend dem booleschen Argument.
413 Beendet inform.
415 Beginnt den gemeinsamen Ablaufrahmen für manuelle Aktionen wie Verbinden, Kopieren, Abrufen und Senden.
416 Ignoriert einen weiteren Aufruf, wenn schon eine manuelle Aktion läuft.
417 Sperrt ab jetzt zusätzliche manuelle Aktionen über den working-Merker.
418 Stoppt den nächsten Polltimer, bevor die manuelle Aktion arbeitet.
419 Sammelt alle Eingaben, Textfelder und Schaltflächen der Seite zum vorübergehenden Sperren.
420 Deaktiviert diese Bedienelemente, damit Zugang und Entwurf während der Operation nicht verändert werden.
421 Beginnt die gemeinsame Fehlerbehandlung der manuellen Aktion.
422 Dokumentiert, dass ein bereits laufender automatischer GET zuerst beendet oder durch Sitzungswechsel abgebrochen sein muss.
423 Wartet auf pollTask; bei undefined geht es sofort weiter, bei einem laufenden Abruf erst nach dessen Abschluss.
424 Führt danach die übergebene Aktion aus und wartet auf ihr Ergebnis; das serialisiert sie gegenüber dem Hintergrundabruf.
425 Fängt die Fehler dieser Aktion ab.
426 Unterdrückt eine normale Fehlermeldung für eine absichtlich ersetzte Sitzung; finally läuft trotzdem.
427 Beginnt die Anzeige eines tatsächlichen Aktionsfehlers.
428 Prüft, ob der Fehler als TimeoutError gekennzeichnet ist.
429 Wählt dann eine verständliche Meldung zur überschrittenen Wartezeit.
430 Verwendet andernfalls die konkrete error.message der Aktion.
431 Markiert die Statusmeldung als Fehler.
432 Schließt den Aufruf der Fehleranzeige.
433 Beginnt das abschließende Aufräumen, das nach Erfolg und Ausnahme ausgeführt wird.
434 Gibt den Merker für manuelle Aktionen wieder frei.
435 Aktiviert zunächst alle vorübergehend gesperrten Formularelemente.
436 Sperrt anschließend Abrufbutton, Sendebutton und Nachrichteneingabe wieder, falls die Verbindung nicht erfolgreich aktiv ist.
437 Wählt sofortigen nächsten Abruf, falls ein Abrufwunsch während der Aktion gemerkt wurde; sonst fünf Sekunden.
438 Verbraucht den gemerkten Abrufwunsch.
439 Plant den nächsten Poll anhand dieser Verzögerung; schedulePoll prüft nochmals Verbindung und Sichtbarkeit.
440 Schließt den Aufräumblock der manuellen Aktion.
441 Beendet perform.
443 Beginnt den gemeinsamen HTTP-Helfer; ohne Paket wird GET verwendet, und ohne Sitzungsargument wird die aktuelle Sitzung erfasst.
444 Verhindert schon vor dem Netzwerkzugriff eine Anfrage mit veraltetem Sitzungsschnappschuss.
445 Erzeugt einen neuen Abbruchcontroller nur für diese Anfrage.
446 Merkt den Controller, damit disconnect genau die laufende Anfrage abbrechen kann.
447 Beginnt den Timeout, der auch lange Antwortkörperverarbeitung abbrechen kann, solange der Request aktiv ist.
448 Löst beim Ablauf einen Abbruch mit einer benannten TimeoutError-DOMException aus.
449 Legt die maximale Wartezeit dieses Timers auf 15000 Millisekunden fest.
450 Schließt die Timeoutanlage.
451 Öffnet den Fetchablauf mit garantiertem Aufräumen.
452 Baut die URL aus dem Sitzungsschnappschuss und Querysuffix und wartet auf die HTTP-Antwort.
453 Wählt POST, falls ein Paket übergeben wurde, sonst GET.
454 Beginnt das Objekt der Anforderungsheader.
455 Sendet den API-Token der erfassten Sitzung als Bearer-Header.
456 Fügt nur beim POST den JSON-Inhaltstyp hinzu; Spread kopiert dann das Zusatzobjekt in die Header.
457 Schließt das Headerobjekt.
458 Fügt nur bei vorhandenen Paketdaten den JSON-serialisierten Anfragerumpf hinzu.
459 Fordert einen Zugriff ohne Nutzung beziehungsweise Speicherung einer normalen HTTP-Cacheantwort an.
460 Sendet keine Cookies oder sonstigen Fetch-Anmeldedaten; der explizite Bearer-Header bleibt der Zugang.
461 Verknüpft Fetch mit dem Controller für Timeout und Sitzungsabbruch.
462 Schließt Fetchoptionen und wartet auf die Antwortheader.
463 Prüft nach dem ersten await erneut, ob die Sitzung inzwischen ersetzt wurde.
464 Reserviert das noch zu parsende JSON-Antwortobjekt.
465 Beginnt die gesonderte Behandlung einer nicht als JSON lesbaren Antwort.
466 Liest und parst den HTTP-Antwortkörper vollständig als JSON.
467 Fängt einen ungültigen oder nicht parsebaren JSON-Antwortkörper ab.
468 Prüft zuerst, ob der Parserfehler inzwischen nur aus einem absichtlichen Sitzungswechsel stammt.
469 Beginnt die verständliche Ausnahme für eine nicht lesbare JSON-Antwort.
470 Nennt den HTTP-Status zur Diagnose, ohne den nicht vertrauenswürdigen Antwortkörper als HTML auszugeben.
471 Schließt den Fehlerkonstruktor der Nicht-JSON-Antwort.
472 Schließt deren Parserfehlerzweig.
473 Prüft nach dem zweiten await erneut die Generation, bevor Daten weiterverwendet werden.
474 Erkennt einen HTTP-Status außerhalb des erfolgreichen 2xx-Bereichs.
475 Beginnt dafür eine verständliche HTTP-Fehlerausnahme.
476 Verwendet eine Serverfehlermeldung falls vorhanden, sonst einen Ersatztext, und ergänzt den Statuscode.
477 Schließt den HTTP-Fehlerkonstruktor.
478 Gibt bei Erfolg den geparsten JSON-Inhalt an load oder den Sendeablauf zurück.
479 Fängt Netzwerk-, Abbruch-, Parser- und HTTP-Fehler im gemeinsamen Fehlerpfad ab.
480 Übersetzt den Fehler in SessionChangedError, falls diese Anfrage währenddessen absichtlich abgelöst wurde.
481 Reicht den tatsächlichen Fehler einer weiterhin aktuellen Sitzung weiter.
482 Beginnt das in jedem Fall ausgeführte Request-Aufräumen.
483 Löscht den 15-Sekunden-Timer nach Abschluss, damit er keinen späteren unnötigen Abbruch auslöst.
484 Entfernt activeRequest nur dann, wenn dort noch derselbe Controller steht; überschreibt keinen neueren Requestcontroller.
485 Schließt den Aufräumblock der HTTP-Anfrage.
486 Beendet request.
488 Beginnt das Entschlüsseln und Einfügen einer einzelnen empfangenen Nachricht in den DOM-Verlauf.
489 Verhindert Verarbeitung eines Eintrags aus einer bereits veralteten Sitzung.
490 Überspringt eine Server-ID, für die in dieser Sitzung bereits eine Blase existiert.
491 Reserviert den anzuzeigenden Text oder späteren Entschlüsselungs-Ersatzhinweis.
492 Beginnt das Abfangen eines nicht lesbaren verschlüsselten Inhalts.
493 Wartet auf Entschlüsselung mit dem Schlüssel des übergebenen Sitzungsschnappschusses.
494 Fängt falschen Schlüssel, falschen Tag, ungültiges Format oder ungültiges UTF-8 gemeinsam ab.
495 Beginnt die Zuweisung eines lesbaren Ersatztexts statt verschlüsselter Bytes.
496 Erklärt in der Blase, dass die Nachricht mit dem aktuellen Schlüssel nicht entschlüsselt werden kann.
497 Schließt die Entschlüsselungsfehlerbehandlung.
498 Prüft nach der asynchronen Entschlüsselung nochmals, ob noch dieselbe Sitzung aktiv ist.
499 Erzeugt ein echtes li-Element; baut keine HTML-Zeichenfolge aus Nachrichtendaten.
500 Gibt Papa-Nachrichten die rechtsgerichtete papa-Klasse und allen anderen die normale linke Blasenklasse.
501 Erzeugt ein eigenes p-Element für den Nachrichtentext.
502 Fügt den Inhalt mit textContent ein; eingeschleuste Tags oder Skripttext bleiben sichtbarer Text.
503 Erzeugt ein small-Element für Absender und Zeit.
504 Setzt eine feste Rollenbeschriftung und formatiert createdAt mit deutscher Datums-/Zeitdarstellung in der lokalen Browserzeitzone.
505 Hängt Text und Metadaten als DOM-Kinder an die neue Listenblase.
506 Entfernt einen vorhandenen Leerzustandshinweis, falls er noch in der Liste steht.
507 Hängt die neue Blase an den sichtbaren Nachrichtenverlauf.
508 Merkt die Server-ID erst nach der DOM-Aufnahme zur Vermeidung späterer Duplikate.
509 Beendet append.
511 Beginnt das Laden aller aktuell verfügbaren Seiten mit einem gemeinsamen Sitzungsschnappschuss.
512 Prüft die Sitzung vor dem ersten Seitenabruf.
513 Beginnt den Zähler geladener Nachrichten dieses load-Aufrufs bei null.
514 Reserviert das Flag, ob die API eine weitere Seite meldet.
515 Reserviert die noch nicht bestimmte Entscheidung, ob die Ansicht dem unteren Listenende folgen soll.
516 Beginnt eine Schleife, die mindestens die erste Seite abruft.
517 Fragt ab dem aktuellen RAM-Cursor mit limit 50 per GET und der erfassten Sitzung ab; undefined kennzeichnet hier fehlendes POST-Paket.
518 Prüft nach der Netzwerkanfrage die Sitzung erneut.
519 Beginnt die Plausibilitätskontrolle der Seitenantwort.
520 Verwirft eine Antwort, deren messages-Feld kein Array ist.
521 Verwirft einen Cursor, der keine sicher darstellbare Ganzzahl ist.
522 Verwirft einen Cursor, der hinter die bisherige Position zurückgehen würde.
523 Verwirft eine angebliche Folgeseite ohne Cursorfortschritt, um eine Endlosschleife zu verhindern.
524 Öffnet den Fehlerzweig bei einer solchen unplausiblen Antwort.
525 Beginnt die Ausnahme zum ungültigen Verlauf.
526 Beschreibt eine fehlerhafte API-Antwort statt sie unbesehen weiterzublättern.
527 Schließt diesen Fehlerkonstruktor.
528 Schließt den Plausibilitätsfehlerzweig.
529 Bestimmt die Scrollentscheidung nur einmal und erst, wenn tatsächlich Nachrichten eintreffen.
530 Merkt, ob die Ansicht vor dem Einfügen weniger als 48 Pixel vom unteren Rand entfernt war.
531 Entschlüsselt und fügt jede Nachricht dieser Seite nacheinander ein; wartet jeweils vor der nächsten.
532 Addiert die Anzahl gelieferter Einträge zum Rückgabewert; bereits angezeigte IDs können intern trotzdem übersprungen werden.
533 Übernimmt den Seiten-Cursor erst nach der lokalen Verarbeitung aller Einträge.
534 Übernimmt die Aussage der API über eine noch vorhandene Folgeseite.
535 Wiederholt den Seitenabruf, solange more als wahr ausgewertet wird.
536 Erkennt den Fall, dass auch nach allen Seiten noch keine Nachricht angezeigt wurde.
537 Ersetzt dann den Listeninhalt durch einen passenden Leerzustandshinweis.
538 Erzeugt dafür ein li und weist ihm die folgenden DOM-Eigenschaften zu.
539 Gibt diesem Hinweis die zentrierte empty-Gestaltung.
540 Setzt seinen statischen Hilfetext über textContent.
541 Schließt die Eigenschaftszuweisung des Leerzustandsknotens.
542 Schließt das Ersetzen des Listeninhalts.
543 Scrollt bei neuen Einträgen nur dann ans Ende, wenn die Ansicht zuvor schon nahe unten war.
544 Liefert die Anzahl der vom Server gelieferten Nachrichten dieses Ladeablaufs zurück.
545 Beendet load; es schreibt keinen Cursor in Browser-Dauerspeicher.
""")

notes(r"""
547 Beginnt den selbständig wiederkehrenden Abruf im Hintergrund der sichtbaren Seite.
548 Beendet ihn sofort bei fehlender Verbindung oder verborgenem Dokument.
549 Erkennt eine laufende manuelle Aktion oder einen bereits laufenden automatischen Abruf.
550 Merkt in diesem Fall nur einen später sofort auszuführenden Abrufwunsch.
551 Verhindert durch sofortige Rückkehr eine zweite parallele Ladeoperation.
552 Schließt den Zweig für belegte Aktionsverarbeitung.
553 Erfasst Generation, Zieladresse, Token und Schlüssel für genau diesen Hintergrundabruf.
554 Startet eine sofort ausgeführte asynchrone Funktion und merkt ihr Promise in pollTask zur Serialisierung mit perform.
555 Beginnt deren Fehlerbehandlung.
556 Wartet auf das Laden aller verfügbaren Nachrichten mit dem erfassten Sitzungsschnappschuss.
557 Prüft vor einer Statusmeldung erneut die Sitzung.
558 Meldet einen Erfolg nur bei neuen Nachrichten oder nach einem vorangegangenen Pollfehler; vermeidet ständiges Überschreiben des Status.
559 Zeigt die Anzahl neuer Nachrichten oder die Wiederherstellung der Verbindung an.
560 Löscht den Fehlermerker nach einem erfolgreichen vollständigen Ladeablauf.
561 Fängt Fehler des automatischen Abrufs ab.
562 Behandelt einen absichtlichen Sitzungswechsel still; finally räumt pollTask weiterhin auf.
563 Merkt einen echten Abruffehler für die spätere Erholungsmeldung.
564 Zeigt dessen Nachricht und kündigt den automatisch geplanten neuen GET-Versuch an.
565 Beginnt das abschließende Aufräumen des Hintergrundabrufs.
566 Gibt das Promise-Feld frei, damit der nächste Abruf zugelassen werden kann.
567 Plant hier nur dann selbst einen neuen Poll, wenn keine manuelle Aktion den weiteren Zeitplan übernehmen wird.
568 Wählt null Millisekunden bei gemerktem Abrufwunsch oder sonst fünf Sekunden Wartezeit.
569 Verbraucht den bisher gemerkten Abrufwunsch.
570 Plant den nächsten einzelnen Polltimer mit der gewählten Verzögerung.
571 Schließt die Pollplanung für den Fall ohne manuelle Aktion.
572 Schließt den Aufräumblock des Hintergrundabrufs.
573 Beendet und startet die asynchrone Funktion, deren Promise pollTask hält.
574 Wartet auch im äußeren refreshAutomatically auf diesen einen vollständigen Abruf.
575 Beendet refreshAutomatically.
577 Fordert bei Fensterfokus einen möglichst sofortigen nächsten Abruf an; schedulePoll prüft Verbindung und Sichtbarkeit.
578 Registriert einen Wechsel der Dokument-Sichtbarkeit, etwa beim Tabwechsel.
579 Stoppt bei verborgenem Tab den nächsten Timer; ein bereits laufender Request wird hierdurch nicht abgebrochen.
580 Fordert bei wieder sichtbarem Tab einen sofortigen Abruf an.
581 Schließt den Sichtbarkeits-Ereignishandler.
583 Registriert den Verbindungsaufbau beim Absenden des Einrichtungsformulars.
584 Verhindert das normale HTML-Formularabsenden samt Seitenwechsel und möglicher Übertragung der Formulardaten.
585 Ignoriert einen weiteren Verbindungsversuch, solange eine manuelle Aktion läuft.
586 Invalidiert zuerst jede bisherige Sitzung, stoppt deren Timer und bricht ihren Request ab.
587 Merkt die neue Generation, die zu genau diesem Verbindungsversuch gehört.
588 Führt den Aufbau im gemeinsamen Aktionsrahmen mit gesperrten Bedienelementen und Fehleranzeige aus.
589 Prüft, ob die erforderliche Web-Crypto-Schnittstelle verfügbar ist.
590 Meldet bei fehlender Kryptoschnittstelle einen geeigneten Seitenkontext, bevor Schlüssel importiert werden.
591 Parst die von äußerem Leerraum bereinigte API-Adresse als URL; ungültige URLs führen zu einer abgefangenen Ausnahme.
592 Verwirft URL-Zugangsdaten und alle nicht-HTTPS-Ziele außer HTTP auf localhost, 127.0.0.1 oder IPv6-Loopback.
593 Meldet eine unzulässige oder unsichere Zieladresse.
594 Übernimmt nur Schema, Host und Port als API-Basis; ein eingegebener Pfad oder Query wird nicht weiterverwendet.
595 Liest den Token aus dem Eingabefeld und entfernt äußeren Leerraum.
596 Prüft das komplette Tokenformat mit 32 bis 256 erlaubten Zeichen.
597 Meldet einen unvollständigen oder unzulässig geschriebenen Token noch vor der ersten API-Anfrage.
598 Importiert den eingetragenen gemeinsamen Nachrichtenschlüssel und wartet auf den CryptoKey.
599 Prüft nach dem asynchronen Import, ob dieser Verbindungsversuch noch zur aktiven Generation gehört.
600 Übernimmt den geprüften Token als aktiven Sitzungswert.
601 Beginnt den Serververlauf dieser neu aufgebauten Sitzung bei Sequenz null.
602 Entfernt ein eventuell zuvor gemerktes ausstehendes Paket.
603 Leert die Menge bereits angezeigter IDs für die neue Sitzung.
604 Entfernt den alten DOM-Verlauf, bevor die gewählte Verbindung ihre Nachrichten lädt.
605 Zeigt die laufende Initialbeladung an.
606 Wartet auf das vollständige Laden aller vorhandenen Serverseiten.
607 Markiert die Sitzung erst nach erfolgreichem Initialladen als verbunden und bedienbar.
608 Klappt die Zugangskarte nach Erfolg ein, ohne ihre Eingabefelder zu löschen.
609 Meldet den erfolgreichen Aufbau samt Anzahl geladener Nachrichten.
610 Schließt die an perform übergebene Verbindungsaktion.
611 Beendet den Submit-Handler des Zugangsformulars.
613 Registriert Änderungen an Eingaben innerhalb des Zugangsformulars.
614 Macht die bisherige Sitzung bei jeder solchen Änderung sofort ungültig.
615 Sperrt Abrufen, Senden und Nachrichtenfeld bis zu einem erneuten erfolgreichen Verbinden.
616 Zeigt an, dass geänderte Zugangsdaten ausdrücklich neu verbunden werden müssen.
617 Beendet den Eingabeänderungs-Handler.
619 Registriert das lokale Erzeugen eines neuen Nachrichtenschlüssels beim entsprechenden Button.
620 Schreibt einen neu zufällig erzeugten Hexschlüssel in das Schlüsselfeld; dies ersetzt den dort vorher sichtbaren Wert.
621 Löst künstlich ein aufsteigendes input-Ereignis aus, damit der normale Zugangsänderungs-Handler die alte Sitzung trennt.
622 Beginnt die Hilfemeldung nach der lokalen Schlüsselgenerierung.
623 Fordert zum Übertragen desselben Schlüssels in den zweiten Tab und zum Aufbewahren auf; der Server erhält ihn nicht.
624 Schließt diese Statusmeldung.
625 Beendet den Generieren-Klickhandler.
627 Beginnt den Klickhandler zum Kopieren des eingetragenen gemeinsamen Schlüssels.
628 Führt den Clipboardzugriff als manuelle Aktion mit Sperre und Fehlerbehandlung aus.
629 Verlangt vor dem Kopieren einen vollständigen 64-stelligen Hexschlüssel.
630 Beginnt die Ausnahme für einen ungültigen Feldinhalt.
631 Fordert einen gültigen eingetragenen oder neu erzeugten Schlüssel.
632 Schließt diese Validierungs-Ausnahme.
633 Öffnet die Fehlerbehandlung des Browser-Clipboardzugriffs.
634 Wartet auf das Schreiben des Schlüssels in die Systemzwischenablage; dies ist eine lokale Kopieraktion, keine API-Anfrage.
635 Fängt einen verweigerten oder fehlgeschlagenen Clipboardzugriff ab.
636 Schaltet das bisher maskierte Schlüsselfeld in sichtbaren Klartext um, damit manuell kopiert werden kann.
637 Versucht den gesamten Feldinhalt für manuelles Kopieren auszuwählen.
638 Wirft einen Hinweis auf Strg+C, den perform als Statusmeldung anzeigt; die Feldart wird danach nicht wieder automatisch maskiert.
639 Schließt den Clipboardfehlerzweig.
640 Meldet bei erfolgreichem Clipboardzugriff den kopierten Nachrichtenschlüssel.
641 Beendet die an perform übergebene Kopieraktion.
642 Schließt die Registrierung des Kopier-Klickhandlers.
644 Registriert das manuelle Laden neuer Nachrichten beim Aktualisieren-Button.
645 Führt dieses Laden innerhalb der gemeinsamen manuellen Aktionssperre aus.
646 Wartet auf alle aktuell verfügbaren Seiten des Verlaufs.
647 Beginnt die passende Ergebnisanzeige des manuellen Abrufs.
648 Meldet entweder die Anzahl geladener Nachrichten oder dass keine neuen vorliegen.
649 Schließt die Ergebnisanzeige.
650 Schließt die manuelle Abrufaktion.
651 Beendet die Registrierung des Aktualisieren-Handlers.
653 Registriert das Absenden des Nachrichtenformulars.
654 Verhindert das native HTML-Formularabsenden und damit einen Seitenwechsel.
655 Startet den Versand im gemeinsamen manuellen Aktionsrahmen.
656 Liest den Entwurf und entfernt führenden sowie abschließenden Leerraum; diese äußeren Leerzeichen werden nicht mitgesendet.
657 Dokumentiert den Grund für pending: Ein unklarer POST-Erfolg darf nicht zu einem neu verschlüsselten Wiederholungspaket führen.
658 Erzeugt ein neues Paket nur, wenn keines aussteht oder der gesendete Text inzwischen geändert wurde.
659 Merkt den genauen Text samt frisch verschlüsseltem Paket vor dem ersten POST; bei gleichem Text bleibt dieses Objekt für einen Retry erhalten.
660 Zeigt den laufenden Versand an.
661 Sendet genau pending.packet als POST und wartet auf eine erfolgreiche HTTP-/JSON-Antwort.
662 Entfernt pending erst nach dieser Erfolgsantwort; bei einem vorherigen Fehler bleibt es für erneutes Senden erhalten.
663 Leert den Entwurf nach bestätigtem Versand.
664 Beginnt die gesonderte Behandlung des nachfolgenden GET, damit ein Abruffehler nicht als unbestätigter POST gilt.
665 Lädt den Verlauf ab dem bisherigen GET-Cursor, um auch die eigene bestätigte Nachricht sichtbar zu machen.
666 Meldet Versand und danach erfolgreich aktualisierten Verlauf.
667 Fängt einen Fehler ausschließlich dieses Abrufs nach dem bereits erfolgreichen POST ab.
668 Beginnt dessen getrennte Statusmeldung.
669 Erklärt ausdrücklich, dass der Versand erfolgreich war, aber das anschließende Laden fehlschlug.
670 Markiert diese Meldung rot als aktuellen Fehlerzustand.
671 Schließt die Anzeige des nachgelagerten Abruffehlers.
672 Schließt die Fehlerbehandlung nach dem bestätigten Versand.
673 Beendet die an perform übergebene Sendeaktion; perform plant anschließend den nächsten Hintergrundabruf.
674 Beendet den Submit-Handler des Nachrichtenformulars.
676 Beendet das eingebettete JavaScript-Modul.
677 Schließt den sichtbaren Dokumentkörper.
678 Beendet das HTML-Dokument.
""")

SECTIONS = [
    (1, "Dokument, Metadaten und Beginn des Stylesheets"),
    (8, "CSS: Grundschrift, Farben und Seitenlayout"),
    (32, "CSS: Marke, Überschriften und sekundäre Texte"),
    (52, "CSS: Karten und Formularbeschriftungen"),
    (72, "CSS: Eingaben, Schaltflächen und Tastaturfokus"),
    (121, "CSS: Aktionen, Chatkopf und leere Liste"),
    (157, "CSS: Sprechblasen und Metadaten"),
    (180, "CSS: Entwurf, Status und zugängliche Beschriftung"),
    (207, "CSS: schmale Bildschirme und Ende des Kopfs"),
    (226, "HTML: sichtbare Einleitung und Zugang einrichten"),
    (252, "HTML: Nachrichtenliste, Entwurf und Status"),
    (271, "JavaScript: UTF-8 und Base64"),
    (282, "generateKey() und importKey(): gemeinsamer Nachrichtenschlüssel"),
    (303, "encryptMessage(): Text zu API-Paket"),
    (326, "decryptMessage(): GCM prüfen und Text zurückgewinnen"),
    (348, "DOM-Referenzen und flüchtiger Sitzungszustand"),
    (374, "Sitzungsschnappschüsse und Generation als Epoche"),
    (384, "stopPolling() und schedulePoll(): genau einen Abruf planen"),
    (398, "disconnect() und inform(): Sitzung beenden, Status anzeigen"),
    (415, "perform(): Bedienaktionen und Hintergrundabrufe serialisieren"),
    (443, "request(): Bearer-HTTP, JSON, Abbruch und Timeout"),
    (488, "append(): entschlüsselte Nachrichten sicher in den DOM einfügen"),
    (511, "load(): Seiten und Cursor nacheinander verarbeiten"),
    (547, "refreshAutomatically(): ein Poll-Promise mit eigener Fehlerbehandlung"),
    (577, "Browserfokus und Sichtbarkeit"),
    (583, "Verbindungsformular: prüfen, neue Sitzung aufbauen und laden"),
    (613, "Zugang ändern und neuen Schlüssel erzeugen"),
    (627, "Schlüssel kopieren und Clipboardfehler behandeln"),
    (644, "Manuell abrufen"),
    (653, "Senden: Paket für Retry halten und danach Verlauf laden"),
    (676, "Modul und HTML-Dokument schließen"),
]

INTRO = """# Papas Browser-Client: jede Zeile erklärt

Die lokale Datei `chat-test/index.html` ist eine eigenständige Testoberfläche für denselben Chat wie LuBo. Sie enthält HTML für die Bedienung, CSS für die Gestaltung und ein JavaScript-Modul für Verschlüsselung, API-Anfragen und Verlauf. Es werden keine externen JavaScript-Bibliotheken geladen. Die Datei ist im Projekt von Git ausgeschlossen; dieses Kapitel erklärt den tatsächlich lokal vorhandenen Stand.

Papa verwendet seinen eigenen API-Token und denselben gemeinsamen Nachrichtenschlüssel wie der ESP. Der Token wird als Bearer-Header an die API geschickt. Der Nachrichtenschlüssel wird für AES-256-GCM ausschließlich im Client verwendet. In der dokumentierten Quelldatei stehen keine eingebetteten echten Tokens oder geheimen Nachrichtenschlüssel. Die Tabellen zeigen daher sämtliche Originalzeilen ohne Redigierung privater Werte.

Jede Originalzeile hat genau eine Tabellenzeile, einschließlich Leerzeilen und schließender Klammern. HTML-Quelltext wird escaped angezeigt, damit er im Handbuch nicht selbst als Formular ausgeführt wird. Der Quellhash verwendet SHA-256 (LF-normalisiert); vor der Berechnung werden CRLF-Zeilenenden zu LF, ohne die erklärten Codezeilen zu ändern.

Der wichtigste Ablauf ist: Zugangsformular absenden → URL, Token und Schlüssel prüfen → vorhandenen Chat über GET laden → erst danach Senden freigeben. Ein neuer Text wird verschlüsselt, als `pending` gemerkt und per POST gesendet. Der folgende GET lädt ihn wie jede andere Nachricht in den Verlauf. Eine POST-Antwort setzt den GET-Cursor nicht direkt weiter.

Für die Nebenläufigkeit wirken drei Mechanismen zusammen: `working` sperrt parallele Bedienaktionen, `pollTask` hält das Promise eines laufenden Hintergrundabrufs und `generation` kennzeichnet die aktuelle Sitzungsepoche. Der Identifier heißt im vorhandenen Code `generation`; er erfüllt die Aufgabe eines Session-Epoch-Zählers. Nach einem Zugangswandel darf ein Ergebnis aus einer älteren Generation keine neue Sitzung verändern.

"""

TAIL = """## Das Zusammenspiel der asynchronen Funktionen

`perform()` stoppt zuerst einen geplanten Abruf, sperrt Eingaben und wartet auf einen bereits laufenden `pollTask`. Erst danach führt es die manuelle Aktion aus. `refreshAutomatically()` beginnt seinerseits keinen neuen Abruf, wenn `working` oder `pollTask` gesetzt ist. Stattdessen merkt es `refreshRequested`; nach Abschluss wird der nächste GET möglichst sofort geplant. Das verhindert gleichzeitig gegeneinander arbeitende Cursor- und DOM-Aktualisierungen.

`currentSession()` erfasst die gerade gültigen Zugangsdaten. `request()`, `load()` und `append()` prüfen diese Generation besonders nach `await`-Grenzen. `disconnect()` erhöht die Generation und bricht die aktive Anfrage über `AbortController` ab. So kann eine alte Antwort nicht als Ergebnis einer neu gewählten Verbindung angezeigt werden. Das Löschen eines Timers allein würde dafür nicht reichen: Ein bereits gestartetes Fetch-Promise kann weiterhin antworten.

Der automatische Fünf-Sekunden-Timer ist ein einzelner `setTimeout`, der nach Abschluss wieder neu gesetzt wird. Die tatsächliche Zeit zwischen Starts enthält deshalb auch die Dauer des Abrufs. Im verborgenen Tab wird der nächste Timer gestoppt; ein schon laufender Request darf noch abschließen. Beim Fokus oder erneut sichtbaren Tab wird ein sofortiger nächster Abruf verlangt.

## Stärken mit Fundstellen

| Stärke | Quellzeilen | Praktischer Nutzen |
| --- | --- | --- |
| Verschlüsselung passt zum ESP | 303–345 | Gemeinsamer 32-Byte-Schlüssel, zwölf Noncebytes, 16 Tagbytes, Version 1 und keine AAD ergeben das vorhandene gemeinsame Paketformat. Web Crypto und mbedTLS können die Pakete gegenseitig verarbeiten. |
| Exaktes Paket bleibt für einen Retry erhalten | 364 und 656–662 | Bei einem unklaren POST-Ergebnis kann derselbe unveränderte Text erneut gesendet werden, ohne eine neue Kennung und Nonce zu erzeugen. Das nutzt die Idempotenz des Servers. |
| Keine parallelen manuellen und automatischen Ladevorgänge | 415–440 und 547–574 | Promise-Warten und Aktionsmerker schützen den gemeinsamen Cursor und verhindern doppelte konkurrierende Pollabläufe. |
| Veraltete Sitzungen werden erkannt | 365, 376–381, 398–407 und 443–484 | Ein Token- oder Schlüsselwechsel invalidiert frühere Arbeit; Prüfungen nach asynchronen Grenzen verhindern verspätete Änderungen an der neuen Sitzung. |
| Text landet sicher im DOM | 499–507 und 411 | Nachrichtentext und Status werden mit textContent eingefügt. Ein Text wie `<script>...</script>` wird angezeigt und nicht als HTML ausgeführt. |
| Nachrichten werden vollständig nachgeladen | 511–545 | Der Client folgt hasMore, hält die GET-Position getrennt vom POST und prüft auf fehlenden Cursorfortschritt. |
| Lesen älterer Nachrichten bleibt möglich | 529–543 | Die Liste springt bei neuen Nachrichten nur ans Ende, wenn die Ansicht vorher schon nahe unten war. |
| Einfach lokal einsetzbare Oberfläche | 1–270 | HTML, CSS und Logik sind in einer Datei; Labels, Fokusmarkierung, Livebereiche und schmale Layoutregeln unterstützen die Bedienung. |

## Schwächen und Grenzen dieses Clients

| Grenze | Quellzeilen | Auswirkung |
| --- | --- | --- |
| Keine dauerhafte Wiederherstellung | 358–372 und 601–604 | Token, Schlüssel, Cursor und pending werden nicht in localStorage, IndexedDB oder Dateien gesichert. Nach Neuladen beginnt ein neuer Sitzungsaufbau; ein zuvor unklarer POST kann nicht mehr anhand seines alten lokalen Pakets wiederholt werden. |
| Automatische Wiederholung betrifft GET, nicht POST | 547–575 und 653–674 | Ein gescheiterter Versand bleibt nur in pending im RAM. Die Seite plant weiterhin Abrufe; für den POST-Retry muss derselbe Text erneut abgesendet werden. |
| Neue Texte ersetzen ein ausstehendes Retrypaket | 658–659 | Bei geändertem Text wird ein neues Paket angelegt. Der frühere Versand kann bei verloren gegangener Antwort bereits gespeichert worden sein; das alte Paket ist dann lokal nicht mehr für einen Retry verfügbar. |
| Der ganze Serververlauf bleibt im DOM | 372, 507–508 und 601 | Beim Verbinden wird ab null geladen und jede Blase in der Liste behalten. Lange Verläufe vergrößern Ladezeit und Browserspeicher; sichtbare Maximalhöhe begrenzt nur die Anzeige, nicht die Zahl gespeicherter DOM-Knoten. |
| Antwortprüfung ist weniger streng als auf dem ESP | 326–345 und 519–534 | Der Browser prüft unter anderem nicht alle Metadaten, keyId, kanonisches Base64, eine echte boolesche hasMore-Angabe oder die Übereinstimmung von nextCursor mit der letzten Nachricht. Er vertraut stärker auf den regulären Serververtrag. |
| Identische Rolle für die rechte Seite ist fest eingebaut | 500 und 504 | Papa-Nachrichten erscheinen rechts, auch wenn zu Testzwecken ein Gerätetoken eingegeben wurde. Der aktive Token wird im Browser nicht in eine eigene Rollenanzeige umgewandelt. |
| Sitzungstrennung löscht Formulargeheimnisse nicht | 398–408 und 608 | disconnect leert aktive Variablen, aber nicht die Token- und Schlüsselwerte der Eingabefelder. Ein eingeklappter Bereich enthält die Werte weiterhin im Seitenspeicher. |
| Kopierfehler lässt den Schlüssel sichtbar | 635–638 | Der Fallback stellt das Feld auf type text und maskiert es später nicht automatisch wieder. Die Zwischenablage selbst ist außerdem ein bewusst separater lokaler Speicherort für den kopierten Schlüssel. |
| Keine Bestätigung von Paketinhalten beim POST | 474–478 und 661–662 | Jeder erfolgreiche 2xx-JSON-Response wird als Versandbestätigung behandelt. Anders als beim ESP wird das zurückgelieferte Nachrichtenobjekt nicht Feld für Feld mit pending verglichen. |
| Äußerer Leerraum wird entfernt | 656 | Führende und abschließende Leerzeichen oder Leerzeilen sind kein Teil des gesendeten Texts. Für einen formatgetreuen Editor müsste diese Entscheidung geändert werden. |
| Die Standardfehlerbehandlung setzt Error-Objekte voraus | 428–430 und 564 | Reguläre Browser- und Codefehler passen dazu. Eine fremde Erweiterung, die etwa einen String oder null wirft, würde keine entsprechend robuste Meldung erhalten. |

Die Seite besitzt keine Lesebestätigung, keine Bearbeitung oder Löschung von Nachrichten, keinen Datei- oder Bildversand und keine Push-Verbindung. Das vorhandene Zustellmodell ist periodisches GET-Polling. Ein erfolgreicher POST bedeutet gespeicherte Nachricht, nicht „auf LuBo angezeigt“ oder „von Luisa gelesen“.

## Konkrete Weiterverwendung und offene Entscheidungen

Für eine weitere Oberfläche können die kleinen Funktionen toBase64, fromBase64, importKey, encryptMessage und decryptMessage als Ausgangspunkt dienen. Die Interoperabilität hängt an den unveränderten Parametern des Paketformats. Wird eine neue Protokollversion mit AAD eingeführt, müssen Browser und ESP dieselbe Bytefolge dafür bilden; einseitiges Ergänzen würde die Entschlüsselung brechen.

| Erweiterung | Wo ansetzen? | Woran der Erfolg geprüft werden sollte |
| --- | --- | --- |
| Antwortvalidierung vervollständigen | In request/load vor Cursorübernahme jedes Nachrichtenfeld, Sequenzreihenfolge, keyId und boolesche Seitenflags prüfen; POST-Ergebnis mit dem gesendeten Paket vergleichen. | Absichtlich fehlerhafte Antworten dürfen weder Cursor überspringen noch einen Versand fälschlich bestätigen. |
| Ausstehende Sendungen sichtbarer machen | pending mit eigener Statusanzeige und ausdrücklichem Wiederholen/Verwerfen verbinden; automatischen POST-Retry nur mit demselben gespeicherten Paket einführen. | Antwortverlust simulieren: eine Servernachricht und weiterhin derselbe Paketwert, keine doppelte Blase. |
| Dauerhafte Wiederherstellung entwerfen | Vor dauerhafter Speicherung bewusst entscheiden, welche verschlüsselten Pakete, Cursor und Zugangsdaten lokal erhalten bleiben sollen und wie Abmelden sie entfernt. | Tab schließen und erneut öffnen: nachvollziehbare Wiederherstellung ohne Schlüsselverlust und ohne unbeabsichtigtes Offenlegen privater Werte. |
| Große Verläufe handhabbar machen | Einen begrenzten lokalen Ausschnitt oder virtualisierte Liste statt unbegrenzt vieler DOM-Knoten darstellen; Servercursor und sichtbare Auswahl getrennt halten. | Viele Nachrichten laden, scrollen und danach neue empfangen, ohne große Layoutpausen oder Cursorfehler. |
| Eigene Rolle dynamisch anzeigen | Der Oberfläche eine verlässliche Rolleninformation geben, statt diese aus Tokenzeichen abzuleiten; Blasenklassifizierung daran ausrichten. | Mit Papa- und Gerätetoken jeweils die eigenen Nachrichten rechts anzeigen, ohne fremde Rollen frei im POST zuzulassen. |
| Schlüsselaktionen verbessern | Erzeugen ausdrücklich als Wechsel kennzeichnen, vorhandene Verschlüsselungshistorie berücksichtigen und nach manuellem Kopieren erneut maskieren können. | Ein anderer Schlüssel darf nicht unbemerkt als funktionsgleich gelten; alte Nachrichten bleiben nachvollziehbar als nicht entschlüsselbar markiert. |
| Browseroberfläche hosten | Die einzelne Datei kann als Frontend dienen; dabei konkrete CORS-Originfreigabe des API-Servers für die gewählte HTTPS-Origin prüfen und passend ergänzen. | Verbindung aus der echten gehosteten Origin mit GET, POST und Authorization-Vorabfrage testen. Die vorhandene API-Freigabe für Origin null ist dafür nicht automatisch ausreichend. |
| Oberflächenlogik getrennt prüfen | Sitzungsgeneration, Promise-Serialisierung, Polltimer und Requestabbruch mit kontrollierbaren Fake-Fetchantworten und Fake-Timern testen. | Alte Antworten dürfen nach Zugangswandel keinen DOM-Inhalt ergänzen; langsame GETs dürfen nicht mit manuellen Ladeaktionen konkurrieren. |

Für dieses Kapitel wurden die Originalzeilen gelesen, annotiert und auf vollständige Abdeckung geprüft. Es wurde keine Nachricht gesendet, kein Schlüssel erzeugt, kein Browserzugang eingerichtet und die Quelldatei nicht geändert.
"""

missing = [number for number, line in enumerate(LINES, 1) if line.strip() and number not in NOTES]
extra = [number for number in NOTES if number < 1 or number > len(LINES)]
if missing or extra:
    raise ValueError(f"Fehlende Erklärungen: {missing}; überzählige: {extra}")
parts = [INTRO]
digest = hashlib.sha256(SOURCE.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
parts.append(f"## Datei: chat-test/index.html\n\nQuelle: [chat-test/index.html](../../chat-test/index.html) · {len(LINES)} Originalzeilen · SHA-256 (LF-normalisiert): `{digest}`\n\n")
starts = dict(SECTIONS)
current = ""
for number, line in enumerate(LINES, 1):
    if number in starts:
        current = starts[number]
        parts.append(f"### {current}\n\n| Zeile | Code | Erklärung |\n| --- | --- | --- |\n")
    code = f"<code>{html.escape(line).replace('|', '&#124;')}</code>" if line else "—"
    explanation = NOTES.get(number, f"Leerzeile; trennt Schritte im Abschnitt „{current}“ optisch und hat keine ausgeführte Logik.")
    parts.append(f"| {number} | {code} | {explanation.replace('|', '&#124;')} |\n")
parts.append("\n" + TAIL)
OUT.write_text("".join(parts), encoding="utf-8", newline="\n")
print(f"{OUT}: {len(LINES)} vollständig erklärte Originalzeilen")
