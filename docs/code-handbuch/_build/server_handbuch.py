"""Erzeugt das Serverkapitel aus geprüften Einzelzeilen-Erklärungen, ohne Secrets."""
from pathlib import Path
import hashlib
import html

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/code-handbuch/04-server-und-konfiguration.md"
FILES = {}

def add(path, sections, notes):
    lines = (ROOT / path).read_text(encoding="utf-8-sig").splitlines()
    mapped = {}
    for raw in notes.strip().splitlines():
        number, explanation = raw.split(" ", 1)
        mapped[int(number)] = explanation
    missing = [i for i, line in enumerate(lines, 1) if line.strip() and i not in mapped]
    extra = [i for i in mapped if i < 1 or i > len(lines)]
    if missing or extra:
        raise ValueError(f"{path}: missing={missing}, extra={extra}")
    FILES[path] = (lines, sections, mapped)

add("server/src/app.ts", [
    (1, "Importe: HTTP, Sicherheit und Speichervertrag"),
    (16, "Schemas für Serverkonfiguration und Tokens"),
    (38, "Token-Digest und Optionen für Tests"),
    (44, "createApp(): Konfiguration und Speicher auswählen"),
    (68, "Gemeinsame Antwortheader und CORS"),
    (84, "Zugangskontrolle: Token ergibt Absender"),
    (120, "GET: Parameter, Pagination und Fehler"),
    (177, "POST: Größe, Inhaltstyp und Paket prüfen"),
    (238, "POST: Speichern und Wiederholungen beantworten"),
    (272, "Unbekannte Routen, unerwartete Fehler und Export"),
], r"""
1 Importiert SHA-256 und den zeitkonstanten Vergleich für API-Tokens aus Nodes Kryptomodul.
2 Importiert Hono; daraus wird die HTTP-Anwendung mit GET- und POST-Routen erzeugt.
3 Importiert die Middleware, die den POST-Body vor dem JSON-Verarbeiten begrenzt.
4 Importiert CORS-Unterstützung für browserseitige Anfragen der lokalen Papa-Seite.
5 Importiert Middleware für zusätzliche Sicherheitsheader in HTTP-Antworten.
6 Importiert Zod zum Prüfen unbekannter Eingaben und Umgebungsvariablen.
7 Öffnet den mehrzeiligen Import der gemeinsamen Nachrichtendefinitionen.
8 Holt das Schema für erlaubte verschlüsselte POST-Pakete.
9 Holt die Fehlerklasse, die eine wiederverwendete Kennung mit anderem Paket kennzeichnet.
10 Importiert nur den TypeScript-Typ des austauschbaren Nachrichtenspeichers; zur Laufzeit entsteht daraus kein Importwert.
11 Holt das Schema für GET-Parameter after und limit.
12 Importiert den Typ der beiden zugelassenen Absender zur Typprüfung des Anfragekontexts.
13 Beendet den Import aus messages; die .js-Endung passt zur Node-ES-Modulauflösung auch bei TypeScript-Quellen.
14 Importiert den dauerhaft in MongoDB speichernden Adapter für den normalen Betrieb.
16 Beginnt das wiederverwendbare Zod-Schema für beide API-Tokens.
17 Verlangt einen String statt beispielsweise Zahl oder fehlendem Wert.
18 Verlangt mindestens 32 Tokenzeichen.
19 Begrenzt ein Token auf höchstens 256 Zeichen.
20 Erlaubt nur ASCII-Buchstaben, Ziffern, Unterstrich und Bindestrich; beendet das Tokenschema.
21 Beginnt das Schema der gesamten Serverkonfiguration.
22 Öffnet ein Objekt mit den vier erwarteten Konfigurationswerten.
23 Prüft das Gerätetoken mit dem zuvor definierten Tokenschema.
24 Prüft Papas separates Token mit denselben Formatrestriktionen.
25 Beginnt die Prüfung der MongoDB-Verbindungsadresse.
26 Verlangt für die MongoDB-URI einen String.
27 Verhindert eine leere Verbindungsadresse.
28 Begrenzt die URI auf 4096 Zeichen; Verbindungsdaten werden hier nicht ausgegeben.
29 Verlangt den Präfix mongodb:// oder mongodb+srv://; prüft hier noch keine Erreichbarkeit.
30 Beginnt die Prüfung des Datenbanknamens.
31 Verlangt den Datenbanknamen als String.
32 Verbietet einen leeren Datenbanknamen.
33 Begrenzt den Namen auf 63 Zeichen.
34 Beschränkt den Namen auf Buchstaben, Ziffern, Unterstrich und Bindestrich.
35 Schließt die Objektfelder der Konfigurationsprüfung.
36 Verwirft gleiche Geräte- und Papa-Tokens, damit die Absenderzuordnung eindeutig bleibt.
38 Definiert die Hilfsfunktion, die einen Tokenstring in einen Vergleichswert fester Länge umwandelt.
39 Berechnet SHA-256 und gibt die 32 Digestbytes zurück; die Klartexttokens werden dadurch nicht Teil der Antwort.
40 Beendet die Digestfunktion.
42 Definiert optionale Abhängigkeiten: eine eigene Umgebung und einen MessageStore, vor allem für Tests.
44 Exportiert die Fabrik für getrennte Appinstanzen; ohne Argument gelten leere Optionen.
45 Nimmt die eingespritzte Umgebung oder andernfalls die realen Prozessvariablen.
46 Prüft die folgenden Konfigurationswerte ohne bei ungültigen Daten eine Ausnahme auszulösen.
47 Liest das Gerätetoken aus DEVICE_API_TOKEN.
48 Liest Papas Token aus PAPA_API_TOKEN.
49 Liest die MongoDB-Verbindungsadresse aus MONGODB_URI.
50 Verwendet MONGODB_DB oder bei fehlendem Wert den Standardnamen lubo; ein leerer String bleibt ungültig.
51 Beendet die Konfigurationsprüfung; success entscheidet über den weiteren Betrieb.
52 Beginnt die Auswahl des für diese App verwendeten Speichers.
53 Ein explizit eingespritzter Speicher hat Vorrang, etwa der Testspeicher.
54 Nur bei erfolgreicher Konfigurationsprüfung darf der normale MongoDB-Adapter entstehen.
55 Erzeugt den MongoMessageStore; die tatsächliche Verbindung wird erst beim ersten Zugriff aufgebaut.
56 Übergibt die geprüfte MongoDB-URI an den Adapter.
57 Übergibt den geprüften Datenbanknamen.
58 Schließt den Aufruf des MongoDB-Konstruktors.
59 Lässt den Speicher bei ungültiger Konfiguration undefiniert; die Middleware antwortet dann mit 503.
60 Beginnt die Vorberechnung des erwarteten Gerätetoken-Digests.
61 Hasht das konfigurierte Gerätetoken oder bei ungültiger Konfiguration den leeren Ersatzstring.
62 Schließt die Berechnung des Gerätedigestwerts.
63 Beginnt die Vorberechnung des erwarteten Papa-Digests.
64 Hasht Papas Token oder bei ungültiger Konfiguration den leeren Ersatzstring.
65 Schließt die Papa-Digestberechnung.
66 Erzeugt Hono mit einem typisierten senderId-Wert pro Anfragekontext.
68 Aktiviert Sicherheitsheader für alle Routen einschließlich Fehlerantworten.
69 Registriert eine asynchrone Middleware für jeden Pfad; next steht für die nächsten Verarbeitungsschritte.
70 Fordert mit no-store, dass Antworten nicht zwischengespeichert werden.
71 Wartet auf den restlichen Anfrageablauf, nachdem der Cacheheader gesetzt wurde.
72 Schließt die allgemeine Cache-Middleware.
74 Beginnt die Registrierung der CORS-Middleware.
75 Beschränkt diese CORS-Regeln auf den Nachrichtenpfad.
76 Erzeugt die CORS-Middleware mit den folgenden Freigaben.
77 Erlaubt Browser-Origin null, wie es bei einer lokal geöffneten HTML-Datei auftreten kann; das ersetzt keinen API-Token.
78 Erlaubt dem Browser GET und POST für diesen Pfad.
79 Erlaubt Authorization und Content-Type in der CORS-Vorabfrage.
80 Erlaubt das Zwischenspeichern der CORS-Vorabfrage für 600 Sekunden; das betrifft keine Nachrichtenantworten.
81 Schließt die CORS-Konfiguration.
82 Beendet die Registrierung von CORS vor der folgenden Tokenprüfung.
84 Registriert die Konfigurations- und Zugangskontrolle für den Nachrichtenpfad.
85 Erkennt ungültige Servereinstellungen oder einen fehlenden Speicheradapter.
86 Bricht in diesem Fall mit einer JSON-Fehlerantwort ab; die eigentliche Route wird nicht aufgerufen.
87 Öffnet das Antwortobjekt für fehlende Serverkonfiguration.
88 Öffnet dessen standardisiertes error-Objekt.
89 Setzt den maschinenlesbaren Fehlercode SERVER_NOT_CONFIGURED.
90 Gibt eine allgemeine Fehlermeldung ohne Umgebungsvariablen oder Zugangsdaten zurück.
91 Schließt die Fehlerdetails für die fehlende Konfiguration.
92 Schließt den Antwortinhalt für diesen Konfigurationsfehler.
93 Setzt HTTP 503 für den nicht betriebsbereiten Server.
94 Beendet die JSON-Fehlerantwort.
95 Schließt den Zweig für fehlende Konfiguration.
97 Beginnt das Auslesen des Bearer-Tokens aus der Anfrage.
98 Liest den Authorization-Header; ohne Header ist das Ergebnis undefiniert.
99 Akzeptiert Bearer plus genau einen passenden Tokenwert; die optionale Verkettung verhindert Fehler bei fehlendem Header.
100 Hasht den gelieferten Token oder einen leeren Ersatzwert; alle Vergleichsbuffer sind dadurch gleich lang.
101 Vergleicht den gelieferten Digest zeitkonstant mit dem Gerätedigest.
102 Vergleicht ihn zusätzlich mit Papas Digest, unabhängig vom ersten Vergleichsergebnis.
103 Verwirft einen fehlenden Token oder einen Token, der keiner der beiden Rollen entspricht.
104 Kennzeichnet die erwartete Authentifizierung in der Fehlerantwort als Bearer.
105 Beginnt die vorzeitige Antwort für einen nicht autorisierten Zugriff.
106 Öffnet das Antwortobjekt der Zugangssperre.
107 Öffnet die error-Details zur Zugangssperre.
108 Setzt den maschinenlesbaren Code UNAUTHORIZED.
109 Beschreibt, dass ein gültiger API-Zugang fehlt; verrät keinen erwarteten Token.
110 Schließt die error-Details der Zugangssperre.
111 Schließt deren Antwortobjekt.
112 Setzt HTTP 401 für die fehlgeschlagene Tokenprüfung.
113 Beendet die 401-JSON-Antwort.
114 Schließt den Zweig für abgewiesene Tokens.
116 Speichert die aus dem Token abgeleitete Rolle luisa oder papa im Kontext; das Paket bestimmt diesen Wert nicht.
117 Gibt eine autorisierte Anfrage an die passende Route weiter.
118 Schließt die Zugangsmiddleware.
120 Registriert den asynchronen GET-Handler für neue Nachrichten.
121 Liest Queryparameter als Wertelisten; dadurch bleiben mehrfach angegebene Parameter erkennbar.
122 Legt ein Wörterbuch mit genau einem Stringwert je später geprüftem Parameter an.
123 Durchläuft jeden Parameternamen samt seiner Liste gelieferter Werte.
124 Verwirft einen Parameter, wenn seine Werteliste nicht genau einen Eintrag enthält.
125 Beginnt die Fehlerantwort für mehrfache Queryparameter.
126 Öffnet den JSON-Inhalt dieser Parameterfehlermeldung.
127 Öffnet die error-Details für mehrfache Parameter.
128 Kennzeichnet die Antwort als INVALID_QUERY.
129 Erläutert die Regel, dass jeder Parameter nur einmal vorkommen darf.
130 Schließt die error-Details des Mehrfachparameters.
131 Schließt das zugehörige Antwortobjekt.
132 Setzt HTTP 400, weil der Client ungültige Parameter geliefert hat.
133 Beendet die Antwort und damit diesen GET-Aufruf.
134 Schließt den Zweig für mehrfach gelieferte Werte.
135 Greift auf den einzigen Wert zu; die strenge TypeScript-Konfiguration berücksichtigt dabei undefined.
136 Übernimmt nur einen tatsächlich vorhandenen String in das flache Parameterobjekt.
137 Beendet die Schleife über die Queryparameter.
138 Prüft erlaubte Namen, Zahlenformat, Wertebereiche und Standardwerte anhand des Queryschemas.
139 Erkennt eine fehlgeschlagene Schemavalidierung.
140 Beginnt die Fehlerantwort für ungültige Namen oder Zahlenwerte.
141 Öffnet deren JSON-Antwortobjekt.
142 Öffnet die Details des Queryfehlers.
143 Setzt auch für diesen Parameterfehler INVALID_QUERY.
144 Beginnt die mehrzeilige Beschreibung des erlaubten Parameterformats.
145 Beschreibt die Anforderungen an after und limit; die exakten Regeln stehen im Queryschema.
146 Schließt die Details der Queryvalidierung.
147 Schließt deren Antwortobjekt.
148 Setzt HTTP 400 für fehlerhafte Querydaten.
149 Beendet die Validierungsfehlerantwort.
150 Schließt den Zweig der fehlgeschlagenen Queryprüfung.
152 Beginnt den abgefangenen Speicherzugriff für einen gültigen GET.
153 Sichert den Speichertyp auch im Handler ab; bei fehlendem Adapter landet der Fehler im folgenden 503-Zweig.
154 Entnimmt die jetzt geprüften Zahlen after und limit aus dem Schemaergebnis.
155 Fragt den Speicher nach Nachrichten hinter after ab; der Vertrag liefert bis zu limit plus einen Eintrag.
156 Nimmt nur die tatsächlich für diese Seite bestimmten ersten limit Nachrichten.
157 Beginnt die erfolgreiche GET-JSON-Antwort.
158 Kennzeichnet, ob diese konkrete Seite mindestens eine Nachricht enthält.
159 Fügt die begrenzte Nachrichtenliste in die Antwort ein.
160 Setzt den Cursor auf die letzte ausgelieferte Sequenz; bei leerer Seite bleibt after erhalten.
161 Erkennt am zusätzlichen Datensatz, ob noch eine Folgeseite vorhanden ist.
162 Schließt und sendet die erfolgreiche Antwort; ohne expliziten Status gilt 200.
163 Fängt Verbindungs- und Speicherfehler aus dem GET-Block ab.
164 Beginnt die allgemeine Antwort für einen nicht erreichbaren Speicher.
165 Öffnet deren JSON-Inhalt.
166 Öffnet die standardisierten Speicherfehlerdetails.
167 Setzt STORAGE_UNAVAILABLE statt eines internen MongoDB-Fehlers.
168 Beginnt die mehrzeilige lesbare Speicherfehlermeldung.
169 Beschreibt eine vorübergehend nicht erreichbare Nachrichtenspeicherung.
170 Schließt die GET-Speicherfehlerdetails.
171 Schließt deren Antwortobjekt.
172 Setzt HTTP 503 für diesen Server- beziehungsweise Datenbankfehler.
173 Beendet die GET-Speicherfehlerantwort.
174 Schließt den Fehlerzweig des GET-Speicherzugriffs.
175 Beendet und registriert den GET-Handler.
177 Beginnt die POST-Registrierung mit einer vorgeschalteten Größenprüfung.
178 Wählt denselben Nachrichtenpfad wie beim GET, jetzt für Senden.
179 Erzeugt die Middleware, die den Anfragerumpf begrenzt.
180 Setzt die maximale Bodygröße auf 8192 Bytes einschließlich JSON-Struktur.
181 Definiert die Antwortfunktion für eine Überschreitung der Bodygrenze.
182 Beginnt die JSON-Antwort dieser Größenprüfung.
183 Öffnet den Fehlerinhalt für einen zu großen Request.
184 Öffnet dessen error-Details.
185 Setzt den maschinenlesbaren Code REQUEST_TOO_LARGE.
186 Nennt das zulässige Größenlimit von 8192 Bytes.
187 Schließt die Größenfehlerdetails.
188 Schließt das JSON-Antwortobjekt der Größenprüfung.
189 Setzt HTTP 413 für einen zu großen Anfragerumpf.
190 Beendet die vom Größenlimit verwendete JSON-Antwort.
191 Schließt die Middlewarekonfiguration; erst bei akzeptabler Größe folgt der Handler.
192 Beginnt die eigentliche asynchrone Verarbeitung des POST-Pakets.
193 Öffnet die Bedingung für einen unpassenden Inhaltstyp.
194 Prüft auf application/json, optional gefolgt von Parametern wie charset; Groß-/Kleinschreibung ist unerheblich.
195 Liefert den Content-Type-Header oder einen leeren String für die Prüfung.
196 Schließt den regulären Ausdruckstest des Inhaltstyps.
197 Öffnet den Fehlerzweig, wenn der Inhaltstyp die JSON-Prüfung nicht besteht.
198 Beginnt die Antwort auf einen falschen oder fehlenden Inhaltstyp.
199 Öffnet den JSON-Fehlerinhalt zum Inhaltstyp.
200 Öffnet dessen error-Details.
201 Kennzeichnet den Inhaltstypfehler als INVALID_MESSAGE.
202 Beginnt die dazugehörige mehrzeilige Fehlermeldung.
203 Fordert ein verschlüsseltes JSON-Nachrichtenpaket statt eines anderen Anfragerumpfs.
204 Schließt die Inhaltstyp-Fehlerdetails.
205 Schließt das zugehörige Antwortobjekt.
206 Setzt HTTP 400 für den unpassenden Inhaltstyp.
207 Beendet die Antwort des Inhaltstypfehlers.
208 Schließt den Inhaltstyp-Fehlerzweig.
210 Reserviert die unbekannte JSON-Eingabe ohne ihr vorab einen vertrauenswürdigen Typ zu geben.
211 Beginnt das gesonderte Abfangen ungültiger JSON-Syntax.
212 Liest und parst den Anfragerumpf als JSON.
213 Fängt Parserfehler ab, etwa ein fehlendes schließendes Anführungszeichen.
214 Beginnt die Antwort für nicht parsebares JSON.
215 Öffnet den zugehörigen JSON-Fehlerinhalt.
216 Öffnet die Details des Syntaxfehlers.
217 Setzt INVALID_JSON, um Syntaxfehler von falschen Paketfeldern zu unterscheiden.
218 Beschreibt ungültige JSON-Syntax ohne den gesendeten Inhalt zu spiegeln.
219 Schließt die Syntaxfehlerdetails.
220 Schließt deren Antwortobjekt.
221 Setzt HTTP 400 für ungültige JSON-Syntax.
222 Beendet die Syntaxfehlerantwort.
223 Schließt den Parserfehlerzweig.
224 Prüft die unbekannte Eingabe gegen das strenge Schema des verschlüsselten Pakets.
225 Erkennt fehlende, zusätzliche oder falsch formatierte Paketfelder.
226 Beginnt die Antwort auf eine ungültige Paketstruktur.
227 Öffnet deren JSON-Fehlerinhalt.
228 Öffnet die Paketvalidierungsdetails.
229 Kennzeichnet diesen Fehler als INVALID_MESSAGE.
230 Beginnt die lesbare Meldung zur Paketvalidierung.
231 Beschreibt eine ungültige Struktur des verschlüsselten Pakets; es findet keine Entschlüsselung statt.
232 Schließt die Paketvalidierungsdetails.
233 Schließt das zugehörige Antwortobjekt.
234 Setzt HTTP 400 für den Schemafehler.
235 Beendet die Paketvalidierungsantwort.
236 Schließt den Zweig für nicht akzeptierte Paketfelder.
238 Beginnt den abgefangenen Speicherschritt eines vollständig geprüften POST.
239 Sichert erneut ab, dass ein Speicheradapter vorhanden ist.
240 Speichert das geprüfte Paket unter der serverseitig bestimmten Rolle; wartet auf das Speicherergebnis.
241 Beginnt die erfolgreiche POST-Antwort.
242 Liefert die gespeicherte Nachricht samt Servermetadaten unter message zurück.
243 Wählt 201 bei neuem Datensatz oder 200 bei identischer Wiederholung.
244 Beendet die Erfolgsantwort des POST.
245 Fängt Konflikte und technische Speicherfehler getrennt vom Validierungsablauf ab.
246 Erkennt den fachlichen Konflikt: dieselbe Absender-Kennung mit anderem Paket.
247 Beginnt die Antwort auf diesen Nachrichtenkonflikt.
248 Öffnet den JSON-Inhalt der Konfliktantwort.
249 Öffnet die Fehlerdetails des Konflikts.
250 Setzt den Code MESSAGE_CONFLICT.
251 Beginnt die lesbare Konfliktbeschreibung.
252 Erläutert, dass die Nachrichtenkennung bereits für anderen Inhalt vergeben wurde.
253 Schließt die Konfliktfehlerdetails.
254 Schließt deren Antwortobjekt.
255 Setzt HTTP 409 für die widersprüchliche Wiederholung.
256 Beendet die Konfliktantwort.
257 Schließt den speziellen Konfliktzweig; andere Ausnahmen folgen darunter.
258 Beginnt die Antwort für alle übrigen Fehler beim Speichern.
259 Öffnet den technischen Speicherfehlerinhalt.
260 Öffnet dessen error-Details.
261 Setzt STORAGE_UNAVAILABLE für einen allgemeinen Speicherfehler.
262 Beginnt die lesbare Beschreibung dieses Speicherfehlers.
263 Gibt eine allgemeine Verfügbarkeitsmeldung ohne Verbindungsdaten zurück.
264 Schließt die POST-Speicherfehlerdetails.
265 Schließt deren Antwortobjekt.
266 Setzt HTTP 503 für diesen technischen Fehler.
267 Beendet die Speicherfehlerantwort.
268 Schließt die Fehlerbehandlung des POST-Speicherns.
269 Beendet die asynchrone POST-Handlerfunktion.
270 Schließt die POST-Registrierung einschließlich Größenmiddleware.
272 Registriert die Behandlung aller nicht gefundenen Pfade.
273 Beginnt deren JSON-Antwort statt einer HTML-Fehlerseite.
274 Öffnet das Antwortobjekt für einen unbekannten Endpunkt.
275 Öffnet dessen error-Details.
276 Setzt den Code NOT_FOUND.
277 Beschreibt, dass die angefragte Route nicht existiert.
278 Schließt die Not-found-Fehlerdetails.
279 Schließt deren Antwortobjekt.
280 Setzt HTTP 404 für unbekannte Routen einschließlich des Wurzelpfads.
281 Beendet die JSON-Antwort des unbekannten Pfads.
282 Schließt die Registrierung des Not-found-Handlers.
283 Registriert den Auffanghandler für nicht zuvor behandelte Ausnahmen; der Fehlerinhalt wird bewusst nicht ausgegeben.
284 Beginnt die allgemeine JSON-Antwort für einen internen Fehler.
285 Öffnet deren Antwortobjekt.
286 Öffnet die Details des internen Fehlers.
287 Setzt den Code INTERNAL_ERROR.
288 Gibt eine allgemeine Beschreibung ohne internen Stacktrace zurück.
289 Schließt die internen Fehlerdetails.
290 Schließt deren Antwortobjekt.
291 Setzt HTTP 500 für unerwartete interne Fehler.
292 Beendet die allgemeine Fehlerantwort.
293 Schließt die Registrierung des Auffanghandlers.
294 Gibt die vollständig konfigurierte Hono-Anwendung an Aufrufer oder Tests zurück.
295 Beendet createApp; die registrierten Handler arbeiten später pro Anfrage.
297 Dokumentiert, weshalb diese Datei direkt eine fertige Hono-App exportiert.
298 Erzeugt und exportiert die reguläre Anwendung mit process.env; createApp bleibt separat für Tests aufrufbar.
""")

add("server/src/messages.ts", [
    (1, "Zod importieren"), (3, "base64Bytes(): Bytezahl und kanonische Darstellung"),
    (18, "encryptedMessageSchema: ausschließlich verschlüsselte Felder"),
    (35, "messageQuerySchema: sichere Zahlen und Seitenlimits"),
    (50, "Typen und Vertrag des Nachrichtenspeichers"),
    (68, "Konfliktfehler und identische Pakete"),
], r"""
1 Importiert Zod, das hier zugleich Laufzeitprüfungen und daraus abgeleitete TypeScript-Typen liefert.
3 Definiert eine Schemafabrik für Base64-Strings mit vorgegebenem minimalem und maximalem Byteumfang.
4 Gibt ein neu zusammengestelltes Zod-Schema an den Aufrufer zurück.
5 Verlangt zunächst einen String als JSON-Feldwert.
6 Verlangt mindestens vier Zeichen, also mindestens eine vollständige Base64-Gruppe.
7 Berechnet aus der maximalen Bytezahl die maximal mögliche Base64-Zeichenlänge.
8 Ergänzt eine Prüfung, die nach der Stringprüfung die tatsächlichen Bytes kontrolliert.
9 Decodiert den gelieferten String mit Nodes Buffer in Bytes; allein dieser tolerante Decoder wäre noch keine strenge Base64-Prüfung.
10 Beginnt die gemeinsame Wahrheitsbedingung aller Byte- und Formatregeln.
11 Prüft, dass die decodierte Länge mindestens minimum erreicht.
12 Prüft zusätzlich, dass die Bytezahl maximum nicht überschreitet.
13 Codiert die Bytes erneut und verlangt exakte Gleichheit; verwirft so unübliche Zeichen, Leerraum und nichtkanonisches Padding.
14 Beendet die kombinierte Base64-Gültigkeitsbedingung.
15 Schließt die zusätzliche Prüfung und legt ihre lesbare Fehlermeldung fest.
16 Beendet die Schemafabrik base64Bytes.
18 Dokumentiert die Servergrenze: Die folgenden Felder enthalten weder Klartext noch geheimen Nachrichtenschlüssel.
19 Exportiert das Paketprüfschema, das die POST-Route und die TypeScript-Typableitung gemeinsam verwenden.
20 Beginnt das Objekt der erlaubten Paketfelder.
21 Akzeptiert ausschließlich den Zahlenwert 1 als Verschlüsselungsversion.
22 Erläutert, weshalb die Kennung unverändert bleiben soll; die aktuellen ESP-/Papa-Clients verwenden allerdings keine AAD.
23 Verlangt eine gültige UUID und lehnt Großbuchstaben ab, statt die Kennung still umzuschreiben.
24 Beginnt die Prüfung der öffentlichen Schlüsselkennung, die kein geheimer Schlüssel ist.
25 Verlangt keyId als String.
26 Verbietet eine leere Schlüsselkennung.
27 Begrenzt keyId auf 64 Zeichen.
28 Erlaubt nur Buchstaben, Ziffern, Punkt, Unterstrich und Bindestrich in keyId.
29 Verlangt kanonisches Base64, das genau zwölf Noncebytes ergibt.
30 Verlangt zwischen einem und 4096 verschlüsselten Bytes; die Base64-Darstellung ist entsprechend länger.
31 Verlangt kanonisches Base64 für genau 16 GCM-Tagbytes.
32 Schließt die Liste der sechs Paketfelder.
33 Lehnt zusätzliche Felder ab, etwa text, key oder frei gewähltes senderId.
35 Erlaubt ausschließlich 0 oder eine Dezimalzahl ohne Vorzeichen, Leerraum, Dezimalpunkt und führende Nullen.
37 Exportiert das Schema für die GET-Abfrageparameter.
38 Beginnt das Objekt mit den erlaubten Querynamen.
39 Prüft after zunächst als die oben definierte Dezimalzeichenfolge.
40 Verwendet bei fehlendem after den String 0.
41 Wandelt den geprüften Dezimalstring in eine JavaScript-Zahl um.
42 Verlangt danach eine nichtnegative Ganzzahl im exakt darstellbaren JavaScript-Bereich bis MAX_SAFE_INTEGER.
43 Prüft limit ebenfalls zunächst als strenge Dezimalzeichenfolge.
44 Verwendet bei fehlendem limit den Standardstring 20.
45 Wandelt den Limitstring in eine Zahl um.
46 Beschränkt die Zahl anschließend auf ganze Werte zwischen 1 und 50.
47 Schließt die GET-Parameterfelder.
48 Verwirft unbekannte Querynamen; eine Schreibabweichung wird dadurch nicht still ignoriert.
50 Erlaubt im Servertyp genau die Absender luisa und papa; das ist kein beliebiger Nutzername.
51 Leitet den TypeScript-Typ des verschlüsselten Pakets direkt aus dem Laufzeitschema ab.
52 Beginnt den Typ einer gespeicherten Nachricht: Paketfelder plus die folgenden Servermetadaten.
53 Definiert die öffentliche Datenbank-ID als String.
54 Definiert den durch die Authentifizierung bestimmten Absender.
55 Definiert die gemeinsame Reihenfolgenummer als Zahl.
56 Definiert den als JSON ausgegebenen Zeitstempel als String.
57 Schließt die Erweiterung des verschlüsselten Nachrichtentyps.
59 Beginnt den Vertrag, den MongoDB-Adapter und Testspeicher erfüllen müssen.
60 Beginnt die Signatur zum Anfügen einer Nachricht.
61 Übergibt den serverseitig bestimmten Absender unabhängig vom Paket.
62 Übergibt das bereits validierte verschlüsselte Nachrichtenobjekt.
63 Verspricht asynchron die gespeicherte Nachricht plus created; dieses Flag bestimmt HTTP 201 oder 200.
64 Dokumentiert den zusätzlichen internen Datensatz zur Erkennung einer Folgeseite.
65 Definiert das asynchrone Lesen hinter einem Cursor; Implementierungen liefern bis zu limit plus einen Eintrag.
66 Schließt den Speichervertrag; er enthält noch keine konkrete Datenbanklogik.
68 Definiert eine unterscheidbare Fehlerklasse für widersprüchliche Wiederholungen ohne zusätzliche eigene Felder.
70 Exportiert den feldweisen Vergleich zweier verschlüsselter Pakete.
71 Nimmt das bereits gespeicherte Paket als ersten Vergleichspartner entgegen.
72 Nimmt das jetzt eingegangene Paket als zweiten Vergleichspartner entgegen.
73 Beginnt den Körper des Paketvergleichs.
74 Beginnt die UND-Verknüpfung aller sechs Paketfelder.
75 Vergleicht die Verschlüsselungsversion ohne Typumwandlung.
76 Vergleicht die ursprüngliche Clientkennung.
77 Vergleicht die öffentliche Schlüsselkennung.
78 Vergleicht den Base64-Noncestring exakt.
79 Vergleicht den Base64-Ciphertext exakt, nicht nur dessen Länge.
80 Vergleicht zuletzt den Base64-Prüftag.
81 Beendet die Gesamtabfrage; nur sechs Übereinstimmungen ergeben true.
82 Beendet hasSamePayload; Servermetadaten gehören absichtlich nicht zum Wiederholungsvergleich.
""")

add("server/src/mongodb.ts", [
    (1, "Treiber, Datentypen und gemeinsame Definitionen"),
    (16, "Datenbankdokumente und Verbindungsobjekt"),
    (32, "toMessage(): Datenbanktypen in JSON-Typen umwandeln"),
    (47, "repeatedMessage(): Wiederholung oder Konflikt"),
    (55, "MongoMessageStore: verzögerten Verbindungsaufbau teilen"),
    (72, "initialize(): Pool, Indizes und Sequenzzähler"),
    (114, "append(): Duplikaterkennung und atomare Reihenfolge"),
    (178, "listAfter(): geordnete Seite plus Vorschau lesen"),
], r"""
1 Öffnet den mehrzeiligen Import aus dem offiziellen MongoDB-Treiber.
2 Importiert den Collection-Typ zur statischen Prüfung der beiden Collections.
3 Importiert MongoClient zum Aufbau und zur Wiederverwendung des Verbindungspools.
4 Importiert die Serverfehlerklasse, um später Fehlercode 11000 für eindeutige Indizes zu erkennen.
5 Importiert ObjectId für die neue Datenbankkennung einer Nachricht.
6 Schließt den MongoDB-Treiberimport.
7 Öffnet den Import des gemeinsamen Nachrichtenvertrags.
8 Holt den TypeScript-Typ des verschlüsselten Eingabepakets.
9 Holt den exakten Vergleich für wiederholte Pakete.
10 Holt die fachliche Fehlerklasse für veränderte Wiederholungen.
11 Holt den Speichervertrag, den diese Klasse implementiert.
12 Holt den auf luisa und papa beschränkten Absendertyp.
13 Holt den nach außen ausgegebenen Nachrichtentyp mit Stringmetadaten.
14 Beendet den Import aus messages.
16 Definiert ein internes MongoDB-Dokument aus Paketfeldern und Datenbankmetadaten.
17 Speichert die MongoDB-Kennung intern als ObjectId statt als JSON-String.
18 Speichert die authentifizierte Absenderrolle im Dokument.
19 Speichert die gemeinsame fortlaufende Sequenznummer.
20 Speichert den Erstellungszeitpunkt intern als Date.
21 Schließt den internen Nachrichtendokumenttyp.
23 Definiert das Zählerdokument mit Chatkennung und aktueller Sequenz.
24 Beginnt das typisierte Ergebnis des Verbindungsaufbaus.
25 Behält den MongoClient für Sessions und Transaktionen.
26 Behält die typisierte messages-Collection.
27 Behält die typisierte counters-Collection.
28 Schließt den Connection-Typ.
30 Legt einen einzigen Zähler für den gemeinsamen Luisa-Papa-Chat fest; mehrere Chats sind hier noch nicht vorgesehen.
32 Definiert die Umwandlung eines internen MongoDB-Dokuments in das öffentliche Antwortformat.
33 Beginnt das neue Antwortobjekt; gibt keine unverlangten Datenbankfelder weiter.
34 Wandelt die ObjectId in die 24-stellige hexadezimale JSON-ID um.
35 Übernimmt die gespeicherte Absenderrolle.
36 Übernimmt die gespeicherte Sequenznummer unverändert.
37 Formatiert den Date-Wert als UTC-ISO-Zeitstempel für JSON.
38 Übernimmt die Verschlüsselungsversion.
39 Übernimmt die vom Client erzeugte Nachrichtenkennung.
40 Übernimmt die öffentliche Schlüsselkennung.
41 Übernimmt die Base64-Nonce ohne Umkodierung.
42 Übernimmt den Base64-Ciphertext ohne Entschlüsselung.
43 Übernimmt den Base64-GCM-Tag.
44 Schließt und liefert das öffentliche Nachrichtenobjekt.
45 Beendet die Typumwandlung toMessage.
47 Beginnt die gemeinsame Behandlung eines bereits existierenden Datensatzes.
48 Nimmt das gefundene Datenbankdokument entgegen.
49 Nimmt das erneut gesendete Paket zum Vergleich entgegen.
50 Öffnet den Körper der Wiederholungsbehandlung.
51 Wirft bei irgendeinem abweichenden Paketfeld MessageConflictError, den die HTTP-Schicht als 409 beantwortet.
52 Liefert bei gleichem Paket die ursprüngliche Nachricht und created:false; es wird nichts neu gespeichert.
53 Beendet repeatedMessage.
55 Exportiert den MongoDB-Adapter und verpflichtet ihn auf den MessageStore-Vertrag.
56 Merkt sich ein gemeinsames Promise für fertigen oder noch laufenden Verbindungsaufbau; undefined bedeutet noch kein Aufbau.
58 Beginnt den Konstruktor zur Übernahme der Konfiguration.
59 Speichert die Verbindungs-URI als private, nicht neu zuweisbare Instanzeigenschaft.
60 Speichert den Datenbanknamen ebenso auf der Instanz.
61 Beendet den absichtlich leeren Konstruktorkörper; hier entsteht noch keine Netzwerkverbindung.
63 Beginnt die private Methode zum gemeinsamen, verzögerten Verbindungsaufbau.
64 Erläutert, dass gleichzeitige Anfragen derselben Appinstanz denselben Aufbau teilen.
65 Startet initialize nur bei fehlendem Promise und hängt sofort eine Fehlerbehandlung an den gemeinsamen Aufbau.
66 Löscht nach einem fehlgeschlagenen Aufbau den Merker, damit eine spätere Anfrage erneut verbinden kann.
67 Reicht den Verbindungsfehler an die aktuelle Anfrage weiter.
68 Schließt die Fehlerbehandlung des Verbindungs-Promises.
69 Liefert das bereits laufende oder fertige gemeinsame Promise zurück.
70 Beendet connect.
72 Beginnt den Aufbau von Pool, Collections, Indizes und Startzähler.
73 Erzeugt den MongoClient mit der privaten URI und den folgenden Betriebsgrenzen.
74 Begrenzt den Pool auf fünf Nutzverbindungen pro laufender API-Instanz; zusätzliche Treiberüberwachung ist davon getrennt.
75 Reserviert keine ständig offenen Mindestverbindungen.
76 Erlaubt das Schließen seit 60 Sekunden unbenutzter Poolverbindungen.
77 Begrenzt die Auswahl eines geeigneten Datenbankservers auf fünf Sekunden.
78 Begrenzt den Aufbau einer einzelnen Netzwerkverbindung auf fünf Sekunden.
79 Begrenzt das Warten auf eine freie Poolverbindung auf fünf Sekunden.
80 Begrenzt Socket-Inaktivität auf zehn Sekunden; dies ist kein Gesamttimeout einer HTTP-Anfrage.
81 Richtet Lesezugriffe an den Primary des Replica-Sets.
82 Verlangt für normale Lesezugriffe den Mehrheits-Lesestand.
83 Verlangt Schreibbestätigung einer Mehrheit mit fünf Sekunden wtimeoutMS.
84 Schließt die MongoClient-Optionen.
86 Beginnt den Aufbauabschnitt mit gemeinsamem Aufräumpfad bei Fehlern.
87 Wartet auf den tatsächlichen Verbindungsaufbau.
88 Wählt die konfigurierte Datenbank auf dem verbundenen Client.
89 Holt das typisierte Handle der messages-Collection.
90 Holt das typisierte Handle der counters-Collection.
91 Beginnt die Einrichtung der erforderlichen eindeutigen Nachrichtenindizes.
92 Öffnet die Liste der beiden Indexdefinitionen.
93 Öffnet die Definition des zusammengesetzten Wiederholungsindex.
94 Indexiert die Kombination aus Absender und Clientkennung aufsteigend.
95 Macht diese Kombination eindeutig, sodass parallele Erstversuche nicht zwei Datensätze anlegen können.
96 Vergibt einen festen Namen für diesen eindeutigen Index.
97 Schließt die Definition des Absender-Kennungsindex.
98 Erstellt außerdem einen eindeutigen Sequenzindex; er unterstützt die Reihenfolge und geordnete GET-Abfragen.
99 Schließt die Liste der zwei Indizes.
100 Begrenzt den serverseitigen Indexaufbau auf zehn Sekunden.
101 Beendet den erwarteten Indexaufbau, bevor normale Operationen starten.
102 Beginnt das Anlegen des gemeinsamen Chat-Zählerdokuments.
103 Wählt den Zähler anhand der festen Chatkennung.
104 Setzt sequence nur bei neuem Zähler auf 0; ein bestehender Zähler wird nicht zurückgesetzt.
105 Legt den Zähler bei Bedarf an und begrenzt diese Operation auf fünf Sekunden.
106 Beendet die Zählerinitialisierung.
107 Liefert den Client und beide Collectionhandles als wiederverwendbare Verbindung zurück.
108 Fängt alle Fehler während Verbindung, Indexaufbau oder Zählerinitialisierung ab.
109 Schließt den begonnenen Client; ein zusätzlicher Schließfehler ersetzt den ursprünglichen Fehler nicht.
110 Gibt den ursprünglichen Aufbaufehler an connect und den HTTP-Aufrufer weiter.
111 Schließt den Aufräumzweig der Initialisierung.
112 Beendet initialize.
114 Beginnt das Speichern eines validierten Pakets für einen authentifizierten Absender.
115 Wartet auf die geteilte Verbindung und entnimmt Client sowie beide Collections.
116 Bildet die Wiederholungskennung aus Absender und clientMessageId; beide Rollen haben getrennte Kennungsräume.
117 Sucht zunächst außerhalb einer Transaktion nach einer vorhandenen Nachricht; begrenzt den Zugriff auf fünf Sekunden.
118 Beantwortet häufige Wiederholungen sofort über repeatedMessage, ohne neue Sequenz oder Transaktion.
120 Beginnt den abgefangenen Erstversuch mit Transaktion.
121 Erzeugt eine vom Treiber verwaltete Session und wartet auf ihr Ergebnis; der Treiber kümmert sich um das Sessionende.
122 Startet die Transaktion innerhalb dieser Session; der Treiber kann geeignete vorübergehende Transaktionsfehler wiederholen.
123 Öffnet die innerhalb der Transaktion auszuführende asynchrone Funktion.
124 Prüft die Wiederholungskennung nochmals im Transaktionskontext, weil seit der äußeren Suche ein anderer Aufruf gespeichert haben könnte.
125 Bindet diese Suche an dieselbe Session wie die folgenden Schreibzugriffe.
126 Begrenzt auch die innere Duplikatsuche auf fünf Sekunden.
127 Schließt den inneren findOne-Aufruf.
128 Liefert einen inzwischen gefundenen Datensatz als Wiederholung oder wirft bei Abweichung einen Konflikt.
130 Begründet die Kopplung von Sequenzzähler und Insert in einer Transaktion.
131 Erläutert das vermiedene Cursorproblem: Eine spätere Nummer darf nicht vor einer noch unsichtbaren früheren Nachricht erscheinen.
132 Beginnt das atomare Erhöhen und Zurücklesen des gemeinsamen Zählers innerhalb der Transaktion.
133 Öffnet den Filter für den geeigneten Zählerdatensatz.
134 Wählt den Zähler dieses einzelnen Chats.
135 Verlangt einen noch nicht ausgeschöpften sicher darstellbaren Zahlenbereich vor dem Erhöhen.
136 Schließt den Zählerfilter.
137 Erhöht sequence genau um eins für die neue Nachricht.
138 Öffnet die Optionen des atomaren Zählerupdates.
139 Verknüpft die Zähleränderung mit der Nachrichtentransaktion.
140 Verlangt den Zählerstand nach der Erhöhung, also die zu vergebende Sequenz.
141 Verlangt direkt das Dokument statt eines umschließenden Ergebnisobjekts.
142 Begrenzt die serverseitige Zähleroperation auf fünf Sekunden.
143 Schließt die Zählerupdateoptionen.
144 Beendet und erwartet findOneAndUpdate.
145 Verwirft einen fehlenden Zähler oder eine nicht sicher darstellbare neue Sequenz.
146 Wirft einen technischen Fehler; die Transaktion wird abgebrochen, statt mit kaputter Reihenfolge zu speichern.
147 Schließt die Gültigkeitsprüfung des Zählerergebnisses.
149 Beginnt das interne Nachrichtendokument mit den serverseitigen Metadaten.
150 Erzeugt eine neue MongoDB-ObjectId.
151 Kopiert die zuvor streng geprüften verschlüsselten Paketfelder.
152 Setzt danach den authentifizierten Absender; er stammt nicht aus der Nutzereingabe.
153 Verwendet die soeben in derselben Transaktion reservierte Sequenz.
154 Setzt die serverseitige aktuelle Zeit; ein Transaktionswiederholungsversuch kann sie erneut bestimmen.
155 Schließt das einzufügende Nachrichtendokument.
156 Schreibt die Nachricht innerhalb derselben Session mit fünf Sekunden serverseitigem Operationslimit.
157 Liefert das öffentliche Nachrichtenformat mit created:true; die äußere Transaktion muss vor dem HTTP-Erfolg noch committen.
158 Beendet den Transaktionskörper.
159 Öffnet die Optionen der gesamten Transaktion.
160 Verwendet einen konsistenten Snapshot für Lesezugriffe innerhalb der Transaktion.
161 Verlangt beim Commit Mehrheitsbestätigung und begrenzt deren Wartezeit.
162 Bindet die Transaktion an den Primary.
163 Begrenzt den einzelnen Commitvorgang auf fünf Sekunden; Transaktionswiederholungen können die Gesamtdauer verlängern.
164 Schließt die Transaktionsoptionen.
165 Schließt session.withTransaction und gibt dessen Promise aus der Sessionfunktion zurück.
166 Beendet den gesamten verwalteten Sessionaufruf.
167 Fängt Fehler des Transaktionsversuchs nach dessen Abbruch ab.
168 Erläutert, dass bei konkurrierenden Erstversuchen letztlich der eindeutige Index schützt.
169 Beschreibt das anschließende Lesen des bereits erfolgreich gespeicherten Gewinnerdatensatzes.
170 Erkennt ausschließlich den MongoDB-Duplicate-Key-Fehlercode 11000 als Fall für diese Nachprüfung.
171 Sucht den Gewinner nach derselben Absender-Kennung mit fünf Sekunden Limit.
172 Liefert ihn bei gleichem Paket als Wiederholung; ein abweichendes Paket wird weiterhin zum Konflikt.
173 Schließt die spezielle Behandlung eines Duplicate-Key-Fehlers.
174 Reicht alle anderen Fehler oder einen nicht auffindbaren Gewinner an die HTTP-Schicht weiter.
175 Schließt die Fehlerbehandlung der Transaktion.
176 Beendet append.
178 Beginnt die Abfrage einer Seite hinter der zuletzt verarbeiteten Sequenz.
179 Wartet auf die geteilte Verbindung und nutzt nur die messages-Collection.
180 Beginnt den Aufbau des MongoDB-Abfragecursors.
181 Filtert ausschließlich Sequenzen größer als after und setzt fünf Sekunden serverseitiges Abfragelimit.
182 Sortiert aufsteigend nach sequence; Clients erhalten die gemeinsame Reihenfolge.
183 Fordert einen Eintrag mehr als die gewünschte Seite an, damit die HTTP-Schicht hasMore bestimmen kann.
184 Führt die Abfrage aus und materialisiert die begrenzte Trefferliste als Array.
185 Wandelt alle internen Dokumente mit toMessage ins öffentliche JSON-fähige Format um.
186 Beendet listAfter.
187 Schließt die Klasse MongoMessageStore.
""")

add("server/package.json", [
    (1, "Paketkennung, Laufzeit und Paketmanager"), (10, "Entwicklungsbefehle"),
    (16, "Laufzeitabhängigkeiten"), (21, "Werkzeuge für Entwicklung und Bereitstellung"),
], r"""
1 Öffnet das JSON-Objekt mit der Serverpaket-Konfiguration; diese Datei enthält keine Anwendungsgeheimnisse.
2 Gibt dem Paket den internen Namen @lubo/api.
3 Kennzeichnet den Paketstand als Version 0.1.0; das ist nicht die Version des verschlüsselten Nachrichtenformats.
4 Verhindert versehentliches Veröffentlichen dieses Pakets in einer Paketregistrierung; beeinflusst nicht die Erreichbarkeit der HTTP-API.
5 Behandelt JavaScript-Dateien dieses Pakets als ES-Module, passend zu import und export.
6 Legt pnpm 11.25.0 als verwendeten Paketmanager fest; das Lockfile hält die konkrete Abhängigkeitsauflösung fest.
7 Öffnet die Anforderung an die ausführende Node-Laufzeit.
8 Verlangt Node.js aus der Hauptversionsreihe 22.
9 Schließt die Laufzeitanforderungen.
10 Öffnet die über pnpm aufrufbaren Skripte.
11 pnpm build prüft die TypeScript-Typen ohne JavaScript-Dateien zu erzeugen; Vercel paketiert später den Anwendungseinstieg.
12 pnpm check prüft das Paket mit Biome auf dessen Format- und Codequalitätsregeln.
13 pnpm format lässt Biome erlaubte Korrekturen tatsächlich in die Dateien schreiben.
14 pnpm test führt TypeScript-Testdateien über tsx mit Nodes Testläufer aus.
15 Schließt die Skriptdefinitionen.
16 Öffnet die direkt für den Serverbetrieb benötigten Bibliotheken.
17 Pinnt Hono als HTTP-Router und Middlewarebasis auf die im Projekt gewählte Version.
18 Pinnt den offiziellen MongoDB-Treiber für Pool, Abfragen und Transaktionen.
19 Pinnt Zod für Konfigurations-, Query- und Paketvalidierung.
20 Schließt die Laufzeitabhängigkeiten.
21 Öffnet die beim Entwickeln, Prüfen und Bereitstellen verwendeten Werkzeuge.
22 Pinnt Biome als Formatierungs- und Prüfwerkzeug.
23 Stellt TypeScript die Typen der verwendeten Node-22-APIs zur Verfügung; dies sind keine Runtime-Implementierungen.
24 Pinnt tsx zum direkten Ausführen der TypeScript-Tests.
25 Pinnt den TypeScript-Compiler, der unter anderem den build-Befehl ausführt.
26 Pinnt die Vercel-CLI für den lokalen Serverbetrieb und die Bereitstellungswerkzeuge.
27 Schließt die Entwicklungsabhängigkeiten.
28 Schließt die Paketkonfiguration.
""")

add("server/tsconfig.json", [(1, "TypeScript-Prüfung für Server und Tests")], r"""
1 Öffnet die JSON-Konfiguration des TypeScript-Compilers.
2 Öffnet die eigentlichen Compileroptionen.
3 Richtet Sprachannahmen und gegebenenfalls Zielsyntax auf ECMAScript 2022 aus; im Projekt ist die Ausgabe abgeschaltet.
4 Verwendet die NodeNext-Modulregeln, passend zu ES-Modulen und .js-Imports in den TypeScript-Quellen.
5 Löst Modulimporte nach den NodeNext-Regeln auf, einschließlich Paketgrenzen und passenden Dateiendungen.
6 Aktiviert die strengen TypeScript-Prüfungen, unter anderem gegen unbemerkte null-/undefined-Nutzung.
7 Behandelt Indexzugriffe etwa values[0] als möglicherweise undefined; deshalb prüft die GET-Route diesen Wert.
8 Unterscheidet eine fehlende optionale Eigenschaft von einer ausdrücklich auf undefined gesetzten Eigenschaft.
9 Erhält explizite Modulsyntax und unterscheidet type-Importe von zur Laufzeit benötigten Importen.
10 Überspringt die inhaltliche Typprüfung fremder Deklarationsdateien; die eigenen Anwendungsdateien werden weiter geprüft.
11 Unterbindet das Schreiben kompilierter JavaScript-Dateien; der Compiler dient hier der Prüfung.
12 Bindet die Node-Typumgebung für Buffer, process und NodeJS.ProcessEnv ein.
13 Sucht Typdeklarationen ausdrücklich im projektlokalen @types-Ordner; das hilft auch beim separaten Vercel-TypeScript-Schritt.
14 Schließt die Compileroptionen.
15 Bezieht sowohl Serverquellen als auch Testquellen in denselben Typprüflauf ein.
16 Schließt die TypeScript-Konfiguration.
""")

add("scripts/configure-chat-api.py", [
    (1, "Aufruf, Standardbibliothek und feste Formate"),
    (18, "Eigener Fehler und Gerätetoken aus .env lesen"),
    (52, "load_settings(): vorhandene Einstellungen erhalten"),
    (75, "render_header(): private C++-Makros erzeugen"),
    (88, "configure(): Zustand prüfen und Dateien exklusiv anlegen"),
    (140, "main(): Argumente, Projektpfad und Fehlerausgabe"),
], r"""
1 Shebang für einen direkten Python-3-Aufruf auf passenden Systemen; unter Windows kann python den Skriptpfad erhalten.
2 Dokumentiert das Ziel, private Clientkonfiguration anzulegen und Zugangsdaten nicht auszudrucken.
4 Importiert die Standardbibliothek für das optionale Kommandozeilenargument --key.
5 Importiert JSON-Lesen und -Schreiben sowie korrektes Stringescaping für den späteren Header.
6 Importiert Path für vom aktuellen Arbeitsverzeichnis unabhängige Projektpfade.
7 Importiert reguläre Ausdrücke für Token-, Schlüssel- und .env-Zeilenprüfung.
8 Importiert kryptografisch geeignete Zufallswerte zur einmaligen Schlüsselgenerierung.
9 Importiert sys zur Fehlerausgabe auf stderr und zum Beenden mit Exitcode.
12 Legt die in diesem Skript akzeptierte und ausgegebene Produktions-API-Adresse fest; dies ist keine frei wählbare Option.
13 Legt die öffentliche Schlüsselkennung des gemeinsamen AES-GCM-Paketformats fest.
14 Kompiliert die vollständige Tokenprüfung mit 32 bis 256 Zeichen aus Buchstaben, Ziffern, Unterstrich und Bindestrich.
15 Kompiliert die vollständige Prüfung auf genau 64 Hexzeichen für einen 32-Byte-Nachrichtenschlüssel.
18 Definiert eine eigene Ausnahme für verständlich erklärbare Konfigurationsfehler.
19 Lässt die Fehlerklasse ohne zusätzliche Methoden oder Felder vom normalen Exception-Verhalten erben.
22 Beginnt das gezielte Lesen des Gerätetokens aus einer angegebenen .env-Datei.
23 Öffnet die Fehlerbehandlung für den Dateizugriff.
24 Liest UTF-8 mit möglicher BOM und teilt den Inhalt in Zeilen; gibt die Inhalte nicht aus.
25 Erkennt Betriebssystemfehler wie eine fehlende oder nicht lesbare Datei.
26 Ersetzt den internen Dateifehler durch eine allgemeine Konfigurationsmeldung; from None blendet die interne Ausnahmekette aus.
28 Legt eine Liste für alle gefundenen gültig geschriebenen DEVICE_API_TOKEN-Zuweisungen an.
29 Untersucht jede eingelesene .env-Zeile einzeln.
30 Beginnt den vollständigen Regexvergleich für eine Gerätetoken-Zuweisung.
31 Erlaubt Leerraum und optional export vor DEVICE_API_TOKEN=; erfasst den rechten Wert zur anschließenden Prüfung.
32 Beendet den vollständigen Vergleich der aktuellen Zeile.
33 Erkennt Zeilen ohne passende Gerätetoken-Zuweisung.
34 Überspringt solche Zeilen, etwa MongoDB- oder Papa-Einstellungen.
35 Entnimmt den erfassten rechten Wert der gefundenen Zuweisung.
36 Prüft eine in passenden einfachen oder doppelten Anführungszeichen stehende Tokenform mit optionalem Kommentar.
37 Prüft alternativ einen unzitierten Token; ein Kommentar muss hier mit Leerraum getrennt sein.
38 Wählt den erfolgreich erkannten zitierten Fall.
39 Übernimmt dessen Tokeninhalt aus Gruppe 2, ohne Anführungszeichen oder Kommentar.
40 Wählt andernfalls den erfolgreich erkannten unzitierten Fall.
41 Übernimmt dessen eigentlichen Token aus Gruppe 1.
42 Öffnet den Fehlerfall einer erkannten Zuweisung mit ungültiger Wertschreibweise.
43 Bricht ab, statt eine missverständliche oder kaputte Tokenzuweisung zu übernehmen.
45 Verlangt genau einen Treffer und ein gültiges Tokenformat; Kurzschlussauswertung verhindert den Indexzugriff bei leerer Liste.
46 Beginnt die Ausnahme für fehlende, doppelte, zu kurze oder anderweitig ungültige Gerätetokens.
47 Erklärt, dass .env genau einen gültigen DEVICE_API_TOKEN enthalten muss.
48 Schließt diese verständliche Konfigurationsausnahme.
49 Liefert den einzigen geprüften Token an die aufrufende Konfigurationserstellung zurück.
52 Beginnt die Prüfung einer bereits vorhandenen lokalen JSON-Konfiguration.
53 Öffnet das Abfangen von Datei-, Unicode- und JSON-Lesefehlern.
54 Liest und parst die gesamte vorhandene Einstellungsdatei mit möglicher UTF-8-BOM.
55 Erkennt fehlende Lesbarkeit, kaputte Zeichenkodierung oder ungültiges JSON.
56 Beginnt die verständliche Ausnahme für eine unlesbare bestehende Konfiguration.
57 Beschreibt ausdrücklich, dass vorhandene Einstellungen nicht ersetzt werden.
58 Unterdrückt interne Ausnahmedetails, damit keine privaten Dateiinhalte in der Standardfehlermeldung erscheinen.
59 Verlangt ein JSON-Objekt statt einer Liste, Zahl oder Zeichenfolge.
60 Bricht bei einem falschen JSON-Grundtyp ab.
61 Beginnt die gemeinsame Ungültigkeitsbedingung der vorhandenen Einstellungsfelder.
62 Verwirft eine API-Adresse, die nicht exakt der festgelegten Produktionsadresse entspricht.
63 Verwirft eine abweichende oder fehlende Schlüsselkennung.
64 Prüft zuerst, dass deviceToken überhaupt ein String ist.
65 Prüft dessen komplettes Format; durch den vorherigen Typcheck wird fullmatch nicht mit einem falschen Typ aufgerufen.
66 Prüft zuerst den Stringtyp des gespeicherten Nachrichtenschlüssels.
67 Verlangt anschließend dessen 64 Hexzeichen; der Schlüssel wird weder ausgegeben noch neu erzeugt.
68 Öffnet den Fehlerzweig, sobald eine der vorherigen Bedingungen zutrifft.
69 Beginnt die Ausnahme für inhaltlich ungültige bestehende Einstellungen.
70 Meldet den Fehler ohne private Werte und kündigt keinen automatischen Austausch an.
71 Schließt die Ausnahme der Einstellungsvalidierung.
72 Liefert bei gültiger Konfiguration genau die vorhandenen Einstellungen zurück.
75 Beginnt die Erzeugung des privaten C++-Headertextes aus geprüften Einstellungen.
76 Definiert eine lokale Hilfsfunktion zum sicheren Zitieren eines Einstellungsstrings.
77 Verwendet JSON-Stringescaping samt ASCII-Ausgabe, sodass die geprüften Werte als zitierte C++-Makrostrings passen.
79 Beginnt den durch aneinandergrenzende Stringliterale zusammengesetzten Headertext.
80 Fügt den Headerguard pragma once und eine trennende Leerzeile ein.
81 Fügt den Hinweis ein, dass der erzeugte Header private Zugangsdaten enthält.
82 Erzeugt das Makro LUBO_API_URL aus der geprüften API-Adresse.
83 Erzeugt das Makro LUBO_DEVICE_API_TOKEN aus dem privaten Gerätetoken.
84 Erzeugt das Makro LUBO_MESSAGE_KEY_HEX aus dem gemeinsamen Nachrichtenschlüssel.
85 Beendet die Rückgabe des vollständigen Headertexts.
88 Beginnt die eigentliche Erstellung oder Prüfung der beiden lokalen Konfigurationsdateien.
89 Bestimmt den Zielpfad data/chat-api.json relativ zur Projektwurzel.
90 Bestimmt den Zielpfad include/chat_api_local.h für den Firmware-Build.
91 Prüft einen explizit mit --key verlangten Schlüssel schon vor jeder Dateiveränderung.
92 Bricht bei falscher Schlüsselform mit einer klaren Formatmeldung ab.
94 Merkt, ob die JSON-Konfiguration bereits existiert.
95 Öffnet den Wiederverwendungszweig für vorhandene Einstellungen.
96 Lädt und validiert die vorhandene Konfiguration, statt neue Werte zu erfinden.
97 Beginnt die Prüfung, ob --key dem vorhandenen Schlüssel widerspricht.
98 Berücksichtigt den Vergleich nur, wenn der Nutzer tatsächlich --key angegeben hat.
99 Vergleicht die Hexstrings ohne Unterschied der Groß-/Kleinschreibung; ein anderer Schlüssel wird nicht überschrieben.
100 Öffnet den Fehlerzweig bei einem abweichenden ausdrücklich angeforderten Schlüssel.
101 Beginnt die entsprechende Konfigurationsausnahme.
102 Erläutert im ersten Stringteil, dass der vorhandene Nachrichtenschlüssel erhalten bleibt.
103 Ergänzt die Ursache: --key stimmt nicht mit ihm überein; benachbarte Strings werden zusammengefügt.
104 Schließt die Ausnahme des Schlüsselkonflikts.
105 Öffnet den Zweig der erstmaligen Einrichtung ohne vorhandene JSON-Datei.
106 Beginnt das neue Einstellungsobjekt.
107 Trägt die festgelegte Produktionsadresse ein.
108 Liest ausschließlich bei Erstkonfiguration das Gerätetoken aus server/.env.
109 Beginnt die Auswahl des gemeinsamen Nachrichtenschlüssels.
110 Übernimmt den geprüften Wunschschlüssel in Kleinbuchstaben oder erzeugt 32 Zufallsbytes als 64 Hexzeichen.
111 Schließt die bedingte Schlüsselauswahl.
112 Trägt die öffentliche Schlüsselkennung ein.
113 Schließt das neue Einstellungsobjekt.
115 Erzeugt den erwarteten Headertext aus neuen oder wiederverwendeten Einstellungen.
116 Prüft, ob der private Build-Header bereits existiert.
117 Liest einen vorhandenen Header als ASCII und vergleicht ihn exakt mit dem erwarteten Inhalt.
118 Beginnt die Ausnahme für einen widersprüchlichen vorhandenen Header.
119 Beschreibt die Abweichung ohne den Inhalt zu drucken und ohne den Header zu ersetzen.
120 Schließt die Header-Konfliktausnahme.
121 Öffnet den Fall eines noch fehlenden Headers.
122 Dokumentiert den später verwendeten exklusiven Dateimodus als Schutz vor konkurrierendem Überschreiben.
123 Dokumentiert, weshalb die JSON-Datei zuerst erhalten bleibt: Nach Teilfehlern verwendet ein erneuter Lauf denselben Schlüssel.
124 Legt den include-Elternordner bei Bedarf an; vorhandene Ordner sind erlaubt.
126 Öffnet die Dateierstellung nur für eine tatsächlich neue JSON-Konfiguration.
127 Legt den data-Elternordner bei Bedarf an.
128 Öffnet die JSON-Datei exklusiv mit x; existiert sie inzwischen, schlägt der Zugriff fehl statt zu überschreiben.
129 Schreibt alle Einstellungen mit ASCII-escaping und lesbarer Zweier-Einrückung in die private Datei.
130 Fügt der JSON-Datei einen abschließenden Zeilenumbruch hinzu.
131 Prüft erneut, ob der private Header noch fehlt.
132 Öffnet den Header ebenfalls exklusiv mit ASCII-Kodierung und LF-Zeilenumbrüchen.
133 Schreibt den zuvor erzeugten Headertext; der with-Block schließt die Datei auch bei Fehlern.
135 Gibt nur die erfolgreiche Einrichtung bekannt, keine Zugangswerte.
136 Gibt den Pfad der lokalen JSON-Konfiguration aus.
137 Gibt den Pfad des privaten Build-Headers aus.
140 Beginnt den Kommandozeileneinstieg mit einem späteren numerischen Exitcode.
141 Erzeugt den Argumentparser mit dem Modul-Docstring als Hilfebeschreibung.
142 Beginnt die Definition des optionalen Schlüsselarguments.
143 Bietet --key zur einmaligen Übernahme eines bestehenden gemeinsamen Nachrichtenschlüssels an.
144 Schließt diese Argumentdefinition.
145 Verarbeitet die tatsächlich übergebenen Kommandozeilenargumente.
146 Beginnt das Abfangen verständlicher Konfigurations- und Dateifehler.
147 Ermittelt die Projektwurzel aus dem Skriptpfad und ruft configure mit dem optionalen Schlüssel auf.
148 Fängt selbst definierte Konfigurationsfehler ab.
149 Gibt deren kontrollierte Fehlermeldung auf stderr aus; Werte wie Tokens sind nicht Bestandteil dieser Meldungen.
150 Beendet diesen Fehlerfall mit Exitcode 1.
151 Fängt zusätzlich Dateisystem- und Unicodefehler ab, die nicht in ConfigurationError übersetzt wurden.
152 Beginnt die allgemeine, keine internen Details enthaltende Fehlermeldung.
153 Beschreibt den gescheiterten Lese- oder Schreibzugriff auf lokale Einstellungen.
154 Lenkt auch diese Meldung auf stderr statt auf normale Erfolgs-Ausgabe.
155 Schließt die allgemeine Fehlerausgabe.
156 Liefert für diesen Dateifehler ebenfalls Exitcode 1.
157 Liefert bei komplett erfolgreichem Ablauf Exitcode 0.
160 Startet das Programm nur bei direktem Skriptaufruf; ein Import führt main nicht automatisch aus.
161 Führt main aus und übergibt dessen Rückgabewert als Prozess-Exitcode.
""")

INTRO = """# Server und Konfiguration: jede Zeile erklärt

Dieses Kapitel führt durch die Nachrichten-API und das lokale Einrichtungsskript. Die API arbeitet mit verschlüsselten Paketen: Sie prüft deren Form, bestimmt den Absender aus dem API-Token, speichert sie in MongoDB und liefert sie nach Sequenznummer aus. Das Python-Skript verbindet den lokal vorhandenen Gerätezugang mit einem gemeinsamen Nachrichtenschlüssel für die Firmware.

Ein API-Token erlaubt den Zugriff und bestimmt die Rolle. Der gemeinsame Nachrichtenschlüssel entschlüsselt Texte und bleibt auf den Clients. Die Serverkonfiguration enthält diesen Nachrichtenschlüssel nicht. Alle Codezellen unten stammen aus den öffentlichen Quelldateien; private `.env`-, JSON- und Headerinhalte wurden nicht eingelesen.

Eine Tabellenzeile entspricht genau einer Originalzeile einschließlich Kommentaren, Klammern und Leerzeilen. Die Nummer ist die Originalzeilennummer. Die Unterabschnitte folgen zusammenhängenden Aufgaben beziehungsweise Funktionen. Die Quellhashes verwenden SHA-256 (LF-normalisiert): CRLF wird vor der Hashberechnung zu LF. So bleibt der Nachweis bei Windows-Checkout und frischem Clone gleich.

Zum Lesen: Eine Middleware prüft oder ergänzt eine Anfrage vor der eigentlichen Route. `await` wartet auf ein asynchrones Ergebnis. Ein Schema prüft unbekannte Daten zur Laufzeit. Eine TypeScript-Schnittstelle beschreibt dagegen nur den beim Entwickeln geprüften Vertrag. Ein `Promise` steht für ein später verfügbares Ergebnis; eine Transaktion macht mehrere Datenbankänderungen gemeinsam sichtbar oder verwirft sie gemeinsam.

Die sinnvolle Lesereihenfolge ist `messages.ts` für das Format, `app.ts` für HTTP, `mongodb.ts` für die Speicherung und danach das Einrichtungsskript. Die Dateien stehen im Kapitel nach ihrem Ort im Requestablauf; jeder Teil kann direkt über seine Überschrift gelesen werden.

"""

TAIL = """## Stärken mit konkreten Fundstellen

| Stärke | Beleg im Code | Nutzen und Grenze |
| --- | --- | --- |
| Strenge Eingabeprüfung vor Speicherung | `messages.ts`, Zeilen 3–48; `app.ts`, Zeilen 121–150 und 179–236 | Kanonisches Base64, exakte Feldnamen und begrenzte Größen verhindern uneinheitliche Pakete. Die Prüfung ersetzt keinen kryptografischen Tagcheck auf dem empfangenden Client. |
| Absender wird aus dem Token bestimmt | `app.ts`, Zeilen 97–117 und 240 | Ein Paket kann keine frei erfundene senderId einschmuggeln. Die zwei statischen Tokens sind zugleich die gesamte Rollenverwaltung. |
| Wiederholbarer Versand mit Konflikterkennung | `mongodb.ts`, Zeilen 47–53 und 114–176; `messages.ts`, Zeilen 70–82 | Ein verlorener HTTP-Erfolg kann mit demselben Paket abgefragt werden, ohne eine zweite Nachricht zu erzeugen. Das gilt pro Absender und Clientkennung. |
| Cursor und Commitreihenfolge passen zusammen | `mongodb.ts`, Zeilen 130–164 und 178–185; `app.ts`, Zeilen 155–161 | Der gemeinsame transaktionale Zähler verhindert, dass ein Client an einer noch nicht sichtbaren früheren Sequenz vorbeispringt. Das setzt ein geeignetes Replica-Set voraus. |
| Geteilter, erneut aufbaubarer Pool | `mongodb.ts`, Zeilen 63–84 und 108–110 | Gleichzeitig eintreffende Anfragen derselben Instanz teilen den Verbindungsaufbau. Nach einem Aufbaufehler kann die nächste Anfrage erneut verbinden. Weitere laufende Serverinstanzen haben jeweils eigene Pools. |
| Gut austauschbare Speichergrenze | `messages.ts`, Zeilen 59–66; `app.ts`, Zeilen 42–59 | HTTP-Tests können einen ausdrücklich übergebenen Testspeicher verwenden. Ein Produktionsersatz für MongoDB wird bei einem Ausfall nicht still aktiviert. |
| Einrichtung erhält bestehende Identität | `configure-chat-api.py`, Zeilen 94–133 | Derselbe Schlüssel bleibt bei Wiederholungen erhalten; vorhandene widersprüchliche Header werden nicht überschrieben. Teilfehler führen zu einem sichtbaren Fehler statt einem unbemerkten Schlüsselwechsel. |

## Schwächen und Grenzen des vorhandenen Codes

Die folgenden Punkte beschreiben den Quellstand, keine vorgenommenen Änderungen.

| Grenze | Fundstelle | Praktische Auswirkung |
| --- | --- | --- |
| Ein fest eingebauter privater Chat | `messages.ts`, Zeile 50; `mongodb.ts`, Zeile 30; `app.ts`, Zeile 116 | Es gibt nur Luisa und Papa sowie einen globalen Zähler. Mehrere Familien oder Räume benötigen eine zusätzliche Chatkennung in Authentifizierung, Filtern und Indizes. |
| Dauerhafte statische Zugangstokens | `app.ts`, Zeilen 16–36 und 97–117 | Es fehlen Ablaufzeit, einzelne Gerätezertifikate, Widerrufsliste und Tokenrotation. Ein bekannter Token gewährt dieser Rolle weiterhin Zugriff, bis die Serverkonfiguration geändert wird. |
| Keine anwendungsseitige Mengenbegrenzung pro Teilnehmer | `app.ts`, Zeilen 68–118 und 177–191 | Die API begrenzt die Paketgröße, aber nicht die Zahl gültiger Anfragen oder gespeicherter Nachrichten. Im untersuchten Code gibt es keinen Rate-Limiter und keine Aufbewahrungsregel; externe Plattformregeln sind damit nicht beurteilt. |
| Server kann verschlüsselte Falschpakete nicht erkennen | `messages.ts`, Zeilen 21–33 | Wer einen gültigen API-Token besitzt, kann formal gültige Bytes senden, die die Clients nicht entschlüsseln können. Der Server hat absichtlich keinen Nachrichtenschlüssel für den GCM-Tagcheck. |
| Metadaten bleiben sichtbar | `mongodb.ts`, Zeilen 16–20 und 149–154 | Absender, Zeit, Reihenfolge, Schlüsselkennung und Paketgröße sind nicht geheim. Die aktuellen Clients binden Servermetadaten außerdem nicht per AAD an den GCM-Text; das muss bei einer Protokollerweiterung gemeinsam gelöst werden. |
| Kein hartes Gesamttimeout pro HTTP-Aufruf | `mongodb.ts`, Zeilen 74–83, 122 und 160–163 | Einzelne Netzwerk- und Datenbankphasen haben Limits; Wartezeiten und Treiberwiederholungen können sich summieren. Daraus folgt kein pauschales Fünf- oder Zehn-Sekunden-Limit der kompletten Anfrage. |
| Geringe interne Fehlerbeobachtung | `app.ts`, Zeilen 163–174, 245–268 und 283–293 | Die öffentlichen Fehler sind bewusst allgemein. In diesen Handlern fehlen aber eigene interne strukturierte Logs, Korrelationskennungen und Fehlerzähler; Produktionsursachen sind dadurch schwerer zuzuordnen. |
| CORS ist auf Origin null zugeschnitten | `app.ts`, Zeilen 74–82 | Für einen auf einer normalen HTTPS-Domain gehosteten Papa-Client müsste eine konkrete Originfreigabe ergänzt werden. Origin null ist kein Identitätsnachweis; geschützt wird der Chat durch die Tokens. |
| Konfigurationsskript ist bewusst starr | `configure-chat-api.py`, Zeilen 12–15, 62–67 und 108 | Andere API-Adressen werden nicht akzeptiert. Nachträgliche Änderungen an server/.env aktualisieren eine vorhandene JSON-Konfiguration nicht automatisch. Es fehlt ein ausdrücklicher Migrations- oder Rotationsablauf. |
| Lokale Geheimnisse stehen in privaten Dateien und später in der Firmware | `configure-chat-api.py`, Zeilen 82–84 und 128–133 | Das Skript verschlüsselt die Dateien nicht und setzt keine eigenen Dateiberechtigungen. Git-Ausschluss schützt vor versehentlichem Commit, ersetzt aber keinen Schutz des Rechners oder des Firmwareabbilds. |
| Zwei Konfigurationsdateien sind keine gemeinsame Dateisystemtransaktion | `configure-chat-api.py`, Zeilen 126–133 | Exklusives Anlegen verhindert Überschreiben, aber ein Absturz kann eine teilweise geschriebene JSON-Datei hinterlassen. Ein weiterer Lauf meldet den Defekt; eine automatische Reparatur gibt es nicht. |

## Was offen ist und wie der Code weitergenutzt werden kann

Die API implementiert ausschließlich Senden und Abrufen. In diesen Dateien gibt es keine Nachrichtenbearbeitung, Löschung, Lesebestätigung, Push-Zustellung, Nutzerverwaltung oder automatische Schlüsselrotation. Das ist zunächst ein begrenzter Funktionsumfang und kein Beleg dafür, dass solche Funktionen an anderer Stelle bereits geplant sind.

Ein eigener Client kann den bestehenden Vertrag unmittelbar verwenden: zuerst mit demselben gemeinsamen Schlüssel kompatibel AES-256-GCM ohne AAD verschlüsseln, dann exakt die sechs Paketfelder senden: encryptionVersion, clientMessageId, keyId, nonce, ciphertext und tag. Für einen Retry müssen Kennung, Nonce, Ciphertext und Tag unverändert bleiben. Empfangen wird ab `after=0`; erst nach eigener Verarbeitung wird der Cursor der letzten ausgelieferten Nachricht übernommen. Die zusätzliche interne Datenbankzeile für `hasMore` darf nie als verarbeiteter Cursor gelten.

| Konkrete Erweiterung | Einstieg und nötige zusammenhängende Änderungen | Sinnvolle Prüfung |
| --- | --- | --- |
| Zweiten Oberflächenclient bauen | `MessageStore`-Vertrag und HTTP-Antworten wiederverwenden; im Client AES-GCM-Parameter, Base64 und Retrypaket kompatibel halten. Für eine gehostete Browserseite CORS in `app.ts` ergänzen. | Einen Text auf jedem Client senden, auf dem jeweils anderen entschlüsseln und einen verlorenen POST-Erfolg mit demselben Paket wiederholen. |
| API-Zugänge drehen | In `app.ts` einen begrenzten Übergang mit altem und neuem Token vorsehen; neue Clientkonfiguration bewusst erzeugen statt vorhandene Dateien still zu überschreiben. | Alte und neue Rolle während des Übergangs prüfen; nach Ablauf den alten Token mit 401 abweisen. |
| Mehrere Chats unterstützen | Chat-ID in den authentifizierten Kontext aufnehmen; `MessageStore`-Methoden, Nachrichtendokumente, Zähler-ID und Indizes auf den Chat begrenzen. | Gleiche Clientkennung in zwei Räumen zulassen, aber gegenseitigen Zugriff und gemischte Cursor verhindern. |
| Metadaten kryptografisch binden | Eine neue Protokollversion mit exakt definiertem AAD-Byteformat auf beiden Clients einführen. Servervalidierung darf authentifizierte Felder nicht umschreiben. Serverseitig erst erzeugte Werte brauchen eine eigene Authentizitätslösung. | Gleiche Testvektoren auf ESP und Browser ausführen; veränderte gebundene Metadaten müssen die Entschlüsselung ablehnen. |
| Rate-Limit und Aufbewahrung ergänzen | Nach der Tokenprüfung ein pro Rolle beziehungsweise Chat definiertes Limit einsetzen; eine bewusste Aufbewahrungsregel für messages wählen. Löschungen und dauerhaft alte Cursor gemeinsam betrachten. | Grenzwerte, gerechte Erholung nach Limit und Cursorverhalten nach Datenbereinigung testen. |
| Echten Datenbankbetrieb absichern | Neben HTTP-Tests mit Testspeicher einen getrennten Replica-Set-Integrationstest für `MongoMessageStore` vorsehen. Keine Produktionsnachrichten als Testmaterial verwenden. | Gleichzeitige gleiche und unterschiedliche Pakete, Transaktionsabbruch, Poolausfall und geordnetes Paging prüfen. |
| Diagnose ergänzen | In den abgefangenen Serverfehlern strukturierte interne Logs mit Requestkennung und Fehlerklasse ergänzen; URI, Tokens, Klartext und Schlüssel ausschließen. | Prüfen, dass ein simulierter Speicherfehler intern zuordenbar bleibt und die öffentliche 503-Antwort keine privaten Details enthält. |
| Konfigurationsänderungen wartbar machen | Dem Python-Skript einen getrennten ausdrücklichen Prüf-/Migrationsmodus geben; vor Änderung Backup und Konsistenz zwischen JSON und Header sicherstellen. | Bestehende Werte erhalten, abweichenden Header melden und einen abgebrochenen Schreibvorgang erkennbar behandeln. |

Die bestehenden Befehle in `server/package.json` trennen Formatprüfung (`pnpm check`), HTTP-Tests (`pnpm test`) und TypeScript-Prüfung (`pnpm build`). Diese erklären unterschiedliche Eigenschaften: Ein bestandener Typcheck belegt weder funktionierende MongoDB-Transaktionen noch die Erreichbarkeit der bereitgestellten API. Für die reine Dokumentation dieses Kapitels wurde kein Server gestartet, keine `.env` verarbeitet und keine Konfiguration erzeugt.
"""

parts = [INTRO]
count = 0
for path, (lines, sections, notes) in FILES.items():
    digest = hashlib.sha256((ROOT / path).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
    parts.append(f"## Datei: {path}\n\nQuelle: [{path}](../../{path}) · {len(lines)} Originalzeilen · SHA-256 (LF-normalisiert): `{digest}`\n\n")
    starts = dict(sections)
    current_section = ""
    for number, line in enumerate(lines, 1):
        if number in starts:
            current_section = starts[number]
            parts.append(f"### {current_section}\n\n| Zeile | Code | Erklärung |\n| --- | --- | --- |\n")
        code = "<code>" + html.escape(line).replace("|", "&#124;") + "</code>" if line else "—"
        explanation = notes.get(number, f"Leerzeile; gliedert den Abschnitt „{current_section}“ optisch und führt keinen Schritt aus.")
        parts.append(f"| {number} | {code} | {explanation.replace('|', '&#124;')} |\n")
        count += 1
    parts.append("\n")
parts.append(TAIL)
OUT.write_text("".join(parts), encoding="utf-8", newline="\n")
print(f"{OUT}: {count} vollständig erklärte Originalzeilen aus {len(FILES)} Dateien")
