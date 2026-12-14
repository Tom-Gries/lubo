# Server und Konfiguration: jede Zeile erklärt

Dieses Kapitel führt durch die Nachrichten-API und das lokale Einrichtungsskript. Die API arbeitet mit verschlüsselten Paketen: Sie prüft deren Form, bestimmt den Absender aus dem API-Token, speichert sie in MongoDB und liefert sie nach Sequenznummer aus. Das Python-Skript verbindet den lokal vorhandenen Gerätezugang mit einem gemeinsamen Nachrichtenschlüssel für die Firmware.

Ein API-Token erlaubt den Zugriff und bestimmt die Rolle. Der gemeinsame Nachrichtenschlüssel entschlüsselt Texte und bleibt auf den Clients. Die Serverkonfiguration enthält diesen Nachrichtenschlüssel nicht. Alle Codezellen unten stammen aus den öffentlichen Quelldateien; private `.env`-, JSON- und Headerinhalte wurden nicht eingelesen.

Eine Tabellenzeile entspricht genau einer Originalzeile einschließlich Kommentaren, Klammern und Leerzeilen. Die Nummer ist die Originalzeilennummer. Die Unterabschnitte folgen zusammenhängenden Aufgaben beziehungsweise Funktionen. Die Quellhashes verwenden SHA-256 (LF-normalisiert): CRLF wird vor der Hashberechnung zu LF. So bleibt der Nachweis bei Windows-Checkout und frischem Clone gleich.

Zum Lesen: Eine Middleware prüft oder ergänzt eine Anfrage vor der eigentlichen Route. `await` wartet auf ein asynchrones Ergebnis. Ein Schema prüft unbekannte Daten zur Laufzeit. Eine TypeScript-Schnittstelle beschreibt dagegen nur den beim Entwickeln geprüften Vertrag. Ein `Promise` steht für ein später verfügbares Ergebnis; eine Transaktion macht mehrere Datenbankänderungen gemeinsam sichtbar oder verwirft sie gemeinsam.

Die sinnvolle Lesereihenfolge ist `messages.ts` für das Format, `app.ts` für HTTP, `mongodb.ts` für die Speicherung und danach das Einrichtungsskript. Die Dateien stehen im Kapitel nach ihrem Ort im Requestablauf; jeder Teil kann direkt über seine Überschrift gelesen werden.

## Datei: server/src/app.ts

Quelle: [server/src/app.ts](../../server/src/app.ts) · 298 Originalzeilen · SHA-256 (LF-normalisiert): `bd6b9162a4af146f1a14dd0d67f1ad01b9a70ac7f97a63b4cb879a99e60d2e2f`

### Importe: HTTP, Sicherheit und Speichervertrag

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>import { createHash, timingSafeEqual } from &#x27;node:crypto&#x27;;</code> | Importiert SHA-256 und den zeitkonstanten Vergleich für API-Tokens aus Nodes Kryptomodul. |
| 2 | <code>import { Hono } from &#x27;hono&#x27;;</code> | Importiert Hono; daraus wird die HTTP-Anwendung mit GET- und POST-Routen erzeugt. |
| 3 | <code>import { bodyLimit } from &#x27;hono/body-limit&#x27;;</code> | Importiert die Middleware, die den POST-Body vor dem JSON-Verarbeiten begrenzt. |
| 4 | <code>import { cors } from &#x27;hono/cors&#x27;;</code> | Importiert CORS-Unterstützung für browserseitige Anfragen der lokalen Papa-Seite. |
| 5 | <code>import { secureHeaders } from &#x27;hono/secure-headers&#x27;;</code> | Importiert Middleware für zusätzliche Sicherheitsheader in HTTP-Antworten. |
| 6 | <code>import { z } from &#x27;zod&#x27;;</code> | Importiert Zod zum Prüfen unbekannter Eingaben und Umgebungsvariablen. |
| 7 | <code>import {</code> | Öffnet den mehrzeiligen Import der gemeinsamen Nachrichtendefinitionen. |
| 8 | <code>  encryptedMessageSchema,</code> | Holt das Schema für erlaubte verschlüsselte POST-Pakete. |
| 9 | <code>  MessageConflictError,</code> | Holt die Fehlerklasse, die eine wiederverwendete Kennung mit anderem Paket kennzeichnet. |
| 10 | <code>  type MessageStore,</code> | Importiert nur den TypeScript-Typ des austauschbaren Nachrichtenspeichers; zur Laufzeit entsteht daraus kein Importwert. |
| 11 | <code>  messageQuerySchema,</code> | Holt das Schema für GET-Parameter after und limit. |
| 12 | <code>  type SenderId,</code> | Importiert den Typ der beiden zugelassenen Absender zur Typprüfung des Anfragekontexts. |
| 13 | <code>} from &#x27;./messages.js&#x27;;</code> | Beendet den Import aus messages; die .js-Endung passt zur Node-ES-Modulauflösung auch bei TypeScript-Quellen. |
| 14 | <code>import { MongoMessageStore } from &#x27;./mongodb.js&#x27;;</code> | Importiert den dauerhaft in MongoDB speichernden Adapter für den normalen Betrieb. |
| 15 | — | Leerzeile; gliedert den Abschnitt „Importe: HTTP, Sicherheit und Speichervertrag“ optisch und führt keinen Schritt aus. |
### Schemas für Serverkonfiguration und Tokens

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 16 | <code>const tokenSchema = z</code> | Beginnt das wiederverwendbare Zod-Schema für beide API-Tokens. |
| 17 | <code>  .string()</code> | Verlangt einen String statt beispielsweise Zahl oder fehlendem Wert. |
| 18 | <code>  .min(32)</code> | Verlangt mindestens 32 Tokenzeichen. |
| 19 | <code>  .max(256)</code> | Begrenzt ein Token auf höchstens 256 Zeichen. |
| 20 | <code>  .regex(/^[A-Za-z0-9_-]+$/);</code> | Erlaubt nur ASCII-Buchstaben, Ziffern, Unterstrich und Bindestrich; beendet das Tokenschema. |
| 21 | <code>const configurationSchema = z</code> | Beginnt das Schema der gesamten Serverkonfiguration. |
| 22 | <code>  .object({</code> | Öffnet ein Objekt mit den vier erwarteten Konfigurationswerten. |
| 23 | <code>    deviceToken: tokenSchema,</code> | Prüft das Gerätetoken mit dem zuvor definierten Tokenschema. |
| 24 | <code>    papaToken: tokenSchema,</code> | Prüft Papas separates Token mit denselben Formatrestriktionen. |
| 25 | <code>    mongoUri: z</code> | Beginnt die Prüfung der MongoDB-Verbindungsadresse. |
| 26 | <code>      .string()</code> | Verlangt für die MongoDB-URI einen String. |
| 27 | <code>      .min(1)</code> | Verhindert eine leere Verbindungsadresse. |
| 28 | <code>      .max(4096)</code> | Begrenzt die URI auf 4096 Zeichen; Verbindungsdaten werden hier nicht ausgegeben. |
| 29 | <code>      .regex(/^mongodb(?:\+srv)?:\/\//),</code> | Verlangt den Präfix mongodb:// oder mongodb+srv://; prüft hier noch keine Erreichbarkeit. |
| 30 | <code>    database: z</code> | Beginnt die Prüfung des Datenbanknamens. |
| 31 | <code>      .string()</code> | Verlangt den Datenbanknamen als String. |
| 32 | <code>      .min(1)</code> | Verbietet einen leeren Datenbanknamen. |
| 33 | <code>      .max(63)</code> | Begrenzt den Namen auf 63 Zeichen. |
| 34 | <code>      .regex(/^[A-Za-z0-9_-]+$/),</code> | Beschränkt den Namen auf Buchstaben, Ziffern, Unterstrich und Bindestrich. |
| 35 | <code>  })</code> | Schließt die Objektfelder der Konfigurationsprüfung. |
| 36 | <code>  .refine((value) =&gt; value.deviceToken !== value.papaToken);</code> | Verwirft gleiche Geräte- und Papa-Tokens, damit die Absenderzuordnung eindeutig bleibt. |
| 37 | — | Leerzeile; gliedert den Abschnitt „Schemas für Serverkonfiguration und Tokens“ optisch und führt keinen Schritt aus. |
### Token-Digest und Optionen für Tests

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 38 | <code>function digest(value: string) {</code> | Definiert die Hilfsfunktion, die einen Tokenstring in einen Vergleichswert fester Länge umwandelt. |
| 39 | <code>  return createHash(&#x27;sha256&#x27;).update(value).digest();</code> | Berechnet SHA-256 und gibt die 32 Digestbytes zurück; die Klartexttokens werden dadurch nicht Teil der Antwort. |
| 40 | <code>}</code> | Beendet die Digestfunktion. |
| 41 | — | Leerzeile; gliedert den Abschnitt „Token-Digest und Optionen für Tests“ optisch und führt keinen Schritt aus. |
| 42 | <code>type AppOptions = { environment?: NodeJS.ProcessEnv; store?: MessageStore };</code> | Definiert optionale Abhängigkeiten: eine eigene Umgebung und einen MessageStore, vor allem für Tests. |
| 43 | — | Leerzeile; gliedert den Abschnitt „Token-Digest und Optionen für Tests“ optisch und führt keinen Schritt aus. |
### createApp(): Konfiguration und Speicher auswählen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 44 | <code>export function createApp(options: AppOptions = {}) {</code> | Exportiert die Fabrik für getrennte Appinstanzen; ohne Argument gelten leere Optionen. |
| 45 | <code>  const environment = options.environment ?? process.env;</code> | Nimmt die eingespritzte Umgebung oder andernfalls die realen Prozessvariablen. |
| 46 | <code>  const configuration = configurationSchema.safeParse({</code> | Prüft die folgenden Konfigurationswerte ohne bei ungültigen Daten eine Ausnahme auszulösen. |
| 47 | <code>    deviceToken: environment.DEVICE_API_TOKEN,</code> | Liest das Gerätetoken aus DEVICE_API_TOKEN. |
| 48 | <code>    papaToken: environment.PAPA_API_TOKEN,</code> | Liest Papas Token aus PAPA_API_TOKEN. |
| 49 | <code>    mongoUri: environment.MONGODB_URI,</code> | Liest die MongoDB-Verbindungsadresse aus MONGODB_URI. |
| 50 | <code>    database: environment.MONGODB_DB ?? &#x27;lubo&#x27;,</code> | Verwendet MONGODB_DB oder bei fehlendem Wert den Standardnamen lubo; ein leerer String bleibt ungültig. |
| 51 | <code>  });</code> | Beendet die Konfigurationsprüfung; success entscheidet über den weiteren Betrieb. |
| 52 | <code>  const store =</code> | Beginnt die Auswahl des für diese App verwendeten Speichers. |
| 53 | <code>    options.store ??</code> | Ein explizit eingespritzter Speicher hat Vorrang, etwa der Testspeicher. |
| 54 | <code>    (configuration.success</code> | Nur bei erfolgreicher Konfigurationsprüfung darf der normale MongoDB-Adapter entstehen. |
| 55 | <code>      ? new MongoMessageStore(</code> | Erzeugt den MongoMessageStore; die tatsächliche Verbindung wird erst beim ersten Zugriff aufgebaut. |
| 56 | <code>          configuration.data.mongoUri,</code> | Übergibt die geprüfte MongoDB-URI an den Adapter. |
| 57 | <code>          configuration.data.database,</code> | Übergibt den geprüften Datenbanknamen. |
| 58 | <code>        )</code> | Schließt den Aufruf des MongoDB-Konstruktors. |
| 59 | <code>      : undefined);</code> | Lässt den Speicher bei ungültiger Konfiguration undefiniert; die Middleware antwortet dann mit 503. |
| 60 | <code>  const deviceDigest = digest(</code> | Beginnt die Vorberechnung des erwarteten Gerätetoken-Digests. |
| 61 | <code>    configuration.success ? configuration.data.deviceToken : &#x27;&#x27;,</code> | Hasht das konfigurierte Gerätetoken oder bei ungültiger Konfiguration den leeren Ersatzstring. |
| 62 | <code>  );</code> | Schließt die Berechnung des Gerätedigestwerts. |
| 63 | <code>  const papaDigest = digest(</code> | Beginnt die Vorberechnung des erwarteten Papa-Digests. |
| 64 | <code>    configuration.success ? configuration.data.papaToken : &#x27;&#x27;,</code> | Hasht Papas Token oder bei ungültiger Konfiguration den leeren Ersatzstring. |
| 65 | <code>  );</code> | Schließt die Papa-Digestberechnung. |
| 66 | <code>  const app = new Hono&lt;{ Variables: { senderId: SenderId } }&gt;();</code> | Erzeugt Hono mit einem typisierten senderId-Wert pro Anfragekontext. |
| 67 | — | Leerzeile; gliedert den Abschnitt „createApp(): Konfiguration und Speicher auswählen“ optisch und führt keinen Schritt aus. |
### Gemeinsame Antwortheader und CORS

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 68 | <code>  app.use(&#x27;*&#x27;, secureHeaders());</code> | Aktiviert Sicherheitsheader für alle Routen einschließlich Fehlerantworten. |
| 69 | <code>  app.use(&#x27;*&#x27;, async (context, next) =&gt; {</code> | Registriert eine asynchrone Middleware für jeden Pfad; next steht für die nächsten Verarbeitungsschritte. |
| 70 | <code>    context.header(&#x27;Cache-Control&#x27;, &#x27;no-store&#x27;);</code> | Fordert mit no-store, dass Antworten nicht zwischengespeichert werden. |
| 71 | <code>    await next();</code> | Wartet auf den restlichen Anfrageablauf, nachdem der Cacheheader gesetzt wurde. |
| 72 | <code>  });</code> | Schließt die allgemeine Cache-Middleware. |
| 73 | — | Leerzeile; gliedert den Abschnitt „Gemeinsame Antwortheader und CORS“ optisch und führt keinen Schritt aus. |
| 74 | <code>  app.use(</code> | Beginnt die Registrierung der CORS-Middleware. |
| 75 | <code>    &#x27;/api/v1/messages&#x27;,</code> | Beschränkt diese CORS-Regeln auf den Nachrichtenpfad. |
| 76 | <code>    cors({</code> | Erzeugt die CORS-Middleware mit den folgenden Freigaben. |
| 77 | <code>      origin: &#x27;null&#x27;,</code> | Erlaubt Browser-Origin null, wie es bei einer lokal geöffneten HTML-Datei auftreten kann; das ersetzt keinen API-Token. |
| 78 | <code>      allowMethods: [&#x27;GET&#x27;, &#x27;POST&#x27;],</code> | Erlaubt dem Browser GET und POST für diesen Pfad. |
| 79 | <code>      allowHeaders: [&#x27;Authorization&#x27;, &#x27;Content-Type&#x27;],</code> | Erlaubt Authorization und Content-Type in der CORS-Vorabfrage. |
| 80 | <code>      maxAge: 600,</code> | Erlaubt das Zwischenspeichern der CORS-Vorabfrage für 600 Sekunden; das betrifft keine Nachrichtenantworten. |
| 81 | <code>    }),</code> | Schließt die CORS-Konfiguration. |
| 82 | <code>  );</code> | Beendet die Registrierung von CORS vor der folgenden Tokenprüfung. |
| 83 | — | Leerzeile; gliedert den Abschnitt „Gemeinsame Antwortheader und CORS“ optisch und führt keinen Schritt aus. |
### Zugangskontrolle: Token ergibt Absender

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 84 | <code>  app.use(&#x27;/api/v1/messages&#x27;, async (context, next) =&gt; {</code> | Registriert die Konfigurations- und Zugangskontrolle für den Nachrichtenpfad. |
| 85 | <code>    if (!configuration.success &#124;&#124; !store) {</code> | Erkennt ungültige Servereinstellungen oder einen fehlenden Speicheradapter. |
| 86 | <code>      return context.json(</code> | Bricht in diesem Fall mit einer JSON-Fehlerantwort ab; die eigentliche Route wird nicht aufgerufen. |
| 87 | <code>        {</code> | Öffnet das Antwortobjekt für fehlende Serverkonfiguration. |
| 88 | <code>          error: {</code> | Öffnet dessen standardisiertes error-Objekt. |
| 89 | <code>            code: &#x27;SERVER_NOT_CONFIGURED&#x27;,</code> | Setzt den maschinenlesbaren Fehlercode SERVER_NOT_CONFIGURED. |
| 90 | <code>            message: &#x27;Der Server ist noch nicht eingerichtet.&#x27;,</code> | Gibt eine allgemeine Fehlermeldung ohne Umgebungsvariablen oder Zugangsdaten zurück. |
| 91 | <code>          },</code> | Schließt die Fehlerdetails für die fehlende Konfiguration. |
| 92 | <code>        },</code> | Schließt den Antwortinhalt für diesen Konfigurationsfehler. |
| 93 | <code>        503,</code> | Setzt HTTP 503 für den nicht betriebsbereiten Server. |
| 94 | <code>      );</code> | Beendet die JSON-Fehlerantwort. |
| 95 | <code>    }</code> | Schließt den Zweig für fehlende Konfiguration. |
| 96 | — | Leerzeile; gliedert den Abschnitt „Zugangskontrolle: Token ergibt Absender“ optisch und führt keinen Schritt aus. |
| 97 | <code>    const token = context.req</code> | Beginnt das Auslesen des Bearer-Tokens aus der Anfrage. |
| 98 | <code>      .header(&#x27;Authorization&#x27;)</code> | Liest den Authorization-Header; ohne Header ist das Ergebnis undefiniert. |
| 99 | <code>      ?.match(/^Bearer ([A-Za-z0-9_-]+)$/i)?.[1];</code> | Akzeptiert Bearer plus genau einen passenden Tokenwert; die optionale Verkettung verhindert Fehler bei fehlendem Header. |
| 100 | <code>    const suppliedDigest = digest(token ?? &#x27;&#x27;);</code> | Hasht den gelieferten Token oder einen leeren Ersatzwert; alle Vergleichsbuffer sind dadurch gleich lang. |
| 101 | <code>    const isDevice = timingSafeEqual(suppliedDigest, deviceDigest);</code> | Vergleicht den gelieferten Digest zeitkonstant mit dem Gerätedigest. |
| 102 | <code>    const isPapa = timingSafeEqual(suppliedDigest, papaDigest);</code> | Vergleicht ihn zusätzlich mit Papas Digest, unabhängig vom ersten Vergleichsergebnis. |
| 103 | <code>    if (!token &#124;&#124; (!isDevice &amp;&amp; !isPapa)) {</code> | Verwirft einen fehlenden Token oder einen Token, der keiner der beiden Rollen entspricht. |
| 104 | <code>      context.header(&#x27;WWW-Authenticate&#x27;, &#x27;Bearer&#x27;);</code> | Kennzeichnet die erwartete Authentifizierung in der Fehlerantwort als Bearer. |
| 105 | <code>      return context.json(</code> | Beginnt die vorzeitige Antwort für einen nicht autorisierten Zugriff. |
| 106 | <code>        {</code> | Öffnet das Antwortobjekt der Zugangssperre. |
| 107 | <code>          error: {</code> | Öffnet die error-Details zur Zugangssperre. |
| 108 | <code>            code: &#x27;UNAUTHORIZED&#x27;,</code> | Setzt den maschinenlesbaren Code UNAUTHORIZED. |
| 109 | <code>            message: &#x27;Ein gueltiger API-Zugang ist erforderlich.&#x27;,</code> | Beschreibt, dass ein gültiger API-Zugang fehlt; verrät keinen erwarteten Token. |
| 110 | <code>          },</code> | Schließt die error-Details der Zugangssperre. |
| 111 | <code>        },</code> | Schließt deren Antwortobjekt. |
| 112 | <code>        401,</code> | Setzt HTTP 401 für die fehlgeschlagene Tokenprüfung. |
| 113 | <code>      );</code> | Beendet die 401-JSON-Antwort. |
| 114 | <code>    }</code> | Schließt den Zweig für abgewiesene Tokens. |
| 115 | — | Leerzeile; gliedert den Abschnitt „Zugangskontrolle: Token ergibt Absender“ optisch und führt keinen Schritt aus. |
| 116 | <code>    context.set(&#x27;senderId&#x27;, isDevice ? &#x27;luisa&#x27; : &#x27;papa&#x27;);</code> | Speichert die aus dem Token abgeleitete Rolle luisa oder papa im Kontext; das Paket bestimmt diesen Wert nicht. |
| 117 | <code>    await next();</code> | Gibt eine autorisierte Anfrage an die passende Route weiter. |
| 118 | <code>  });</code> | Schließt die Zugangsmiddleware. |
| 119 | — | Leerzeile; gliedert den Abschnitt „Zugangskontrolle: Token ergibt Absender“ optisch und führt keinen Schritt aus. |
### GET: Parameter, Pagination und Fehler

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 120 | <code>  app.get(&#x27;/api/v1/messages&#x27;, async (context) =&gt; {</code> | Registriert den asynchronen GET-Handler für neue Nachrichten. |
| 121 | <code>    const query = context.req.queries();</code> | Liest Queryparameter als Wertelisten; dadurch bleiben mehrfach angegebene Parameter erkennbar. |
| 122 | <code>    const parameters: Record&lt;string, string&gt; = {};</code> | Legt ein Wörterbuch mit genau einem Stringwert je später geprüftem Parameter an. |
| 123 | <code>    for (const [key, values] of Object.entries(query)) {</code> | Durchläuft jeden Parameternamen samt seiner Liste gelieferter Werte. |
| 124 | <code>      if (values.length !== 1) {</code> | Verwirft einen Parameter, wenn seine Werteliste nicht genau einen Eintrag enthält. |
| 125 | <code>        return context.json(</code> | Beginnt die Fehlerantwort für mehrfache Queryparameter. |
| 126 | <code>          {</code> | Öffnet den JSON-Inhalt dieser Parameterfehlermeldung. |
| 127 | <code>            error: {</code> | Öffnet die error-Details für mehrfache Parameter. |
| 128 | <code>              code: &#x27;INVALID_QUERY&#x27;,</code> | Kennzeichnet die Antwort als INVALID_QUERY. |
| 129 | <code>              message: &#x27;Jeder Parameter darf nur einmal vorkommen.&#x27;,</code> | Erläutert die Regel, dass jeder Parameter nur einmal vorkommen darf. |
| 130 | <code>            },</code> | Schließt die error-Details des Mehrfachparameters. |
| 131 | <code>          },</code> | Schließt das zugehörige Antwortobjekt. |
| 132 | <code>          400,</code> | Setzt HTTP 400, weil der Client ungültige Parameter geliefert hat. |
| 133 | <code>        );</code> | Beendet die Antwort und damit diesen GET-Aufruf. |
| 134 | <code>      }</code> | Schließt den Zweig für mehrfach gelieferte Werte. |
| 135 | <code>      const value = values[0];</code> | Greift auf den einzigen Wert zu; die strenge TypeScript-Konfiguration berücksichtigt dabei undefined. |
| 136 | <code>      if (value !== undefined) parameters[key] = value;</code> | Übernimmt nur einen tatsächlich vorhandenen String in das flache Parameterobjekt. |
| 137 | <code>    }</code> | Beendet die Schleife über die Queryparameter. |
| 138 | <code>    const parsed = messageQuerySchema.safeParse(parameters);</code> | Prüft erlaubte Namen, Zahlenformat, Wertebereiche und Standardwerte anhand des Queryschemas. |
| 139 | <code>    if (!parsed.success) {</code> | Erkennt eine fehlgeschlagene Schemavalidierung. |
| 140 | <code>      return context.json(</code> | Beginnt die Fehlerantwort für ungültige Namen oder Zahlenwerte. |
| 141 | <code>        {</code> | Öffnet deren JSON-Antwortobjekt. |
| 142 | <code>          error: {</code> | Öffnet die Details des Queryfehlers. |
| 143 | <code>            code: &#x27;INVALID_QUERY&#x27;,</code> | Setzt auch für diesen Parameterfehler INVALID_QUERY. |
| 144 | <code>            message:</code> | Beginnt die mehrzeilige Beschreibung des erlaubten Parameterformats. |
| 145 | <code>              &#x27;after muss eine nichtnegative Ganzzahl und limit eine Zahl von 1 bis 50 sein.&#x27;,</code> | Beschreibt die Anforderungen an after und limit; die exakten Regeln stehen im Queryschema. |
| 146 | <code>          },</code> | Schließt die Details der Queryvalidierung. |
| 147 | <code>        },</code> | Schließt deren Antwortobjekt. |
| 148 | <code>        400,</code> | Setzt HTTP 400 für fehlerhafte Querydaten. |
| 149 | <code>      );</code> | Beendet die Validierungsfehlerantwort. |
| 150 | <code>    }</code> | Schließt den Zweig der fehlgeschlagenen Queryprüfung. |
| 151 | — | Leerzeile; gliedert den Abschnitt „GET: Parameter, Pagination und Fehler“ optisch und führt keinen Schritt aus. |
| 152 | <code>    try {</code> | Beginnt den abgefangenen Speicherzugriff für einen gültigen GET. |
| 153 | <code>      if (!store) throw new Error(&#x27;Keine Datenbank konfiguriert.&#x27;);</code> | Sichert den Speichertyp auch im Handler ab; bei fehlendem Adapter landet der Fehler im folgenden 503-Zweig. |
| 154 | <code>      const { after, limit } = parsed.data;</code> | Entnimmt die jetzt geprüften Zahlen after und limit aus dem Schemaergebnis. |
| 155 | <code>      const found = await store.listAfter(after, limit);</code> | Fragt den Speicher nach Nachrichten hinter after ab; der Vertrag liefert bis zu limit plus einen Eintrag. |
| 156 | <code>      const messages = found.slice(0, limit);</code> | Nimmt nur die tatsächlich für diese Seite bestimmten ersten limit Nachrichten. |
| 157 | <code>      return context.json({</code> | Beginnt die erfolgreiche GET-JSON-Antwort. |
| 158 | <code>        hasNewMessages: messages.length &gt; 0,</code> | Kennzeichnet, ob diese konkrete Seite mindestens eine Nachricht enthält. |
| 159 | <code>        messages,</code> | Fügt die begrenzte Nachrichtenliste in die Antwort ein. |
| 160 | <code>        nextCursor: messages.at(-1)?.sequence ?? after,</code> | Setzt den Cursor auf die letzte ausgelieferte Sequenz; bei leerer Seite bleibt after erhalten. |
| 161 | <code>        hasMore: found.length &gt; limit,</code> | Erkennt am zusätzlichen Datensatz, ob noch eine Folgeseite vorhanden ist. |
| 162 | <code>      });</code> | Schließt und sendet die erfolgreiche Antwort; ohne expliziten Status gilt 200. |
| 163 | <code>    } catch {</code> | Fängt Verbindungs- und Speicherfehler aus dem GET-Block ab. |
| 164 | <code>      return context.json(</code> | Beginnt die allgemeine Antwort für einen nicht erreichbaren Speicher. |
| 165 | <code>        {</code> | Öffnet deren JSON-Inhalt. |
| 166 | <code>          error: {</code> | Öffnet die standardisierten Speicherfehlerdetails. |
| 167 | <code>            code: &#x27;STORAGE_UNAVAILABLE&#x27;,</code> | Setzt STORAGE_UNAVAILABLE statt eines internen MongoDB-Fehlers. |
| 168 | <code>            message:</code> | Beginnt die mehrzeilige lesbare Speicherfehlermeldung. |
| 169 | <code>              &#x27;Die Nachrichtenspeicherung ist voruebergehend nicht erreichbar.&#x27;,</code> | Beschreibt eine vorübergehend nicht erreichbare Nachrichtenspeicherung. |
| 170 | <code>          },</code> | Schließt die GET-Speicherfehlerdetails. |
| 171 | <code>        },</code> | Schließt deren Antwortobjekt. |
| 172 | <code>        503,</code> | Setzt HTTP 503 für diesen Server- beziehungsweise Datenbankfehler. |
| 173 | <code>      );</code> | Beendet die GET-Speicherfehlerantwort. |
| 174 | <code>    }</code> | Schließt den Fehlerzweig des GET-Speicherzugriffs. |
| 175 | <code>  });</code> | Beendet und registriert den GET-Handler. |
| 176 | — | Leerzeile; gliedert den Abschnitt „GET: Parameter, Pagination und Fehler“ optisch und führt keinen Schritt aus. |
### POST: Größe, Inhaltstyp und Paket prüfen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 177 | <code>  app.post(</code> | Beginnt die POST-Registrierung mit einer vorgeschalteten Größenprüfung. |
| 178 | <code>    &#x27;/api/v1/messages&#x27;,</code> | Wählt denselben Nachrichtenpfad wie beim GET, jetzt für Senden. |
| 179 | <code>    bodyLimit({</code> | Erzeugt die Middleware, die den Anfragerumpf begrenzt. |
| 180 | <code>      maxSize: 8192,</code> | Setzt die maximale Bodygröße auf 8192 Bytes einschließlich JSON-Struktur. |
| 181 | <code>      onError: (context) =&gt;</code> | Definiert die Antwortfunktion für eine Überschreitung der Bodygrenze. |
| 182 | <code>        context.json(</code> | Beginnt die JSON-Antwort dieser Größenprüfung. |
| 183 | <code>          {</code> | Öffnet den Fehlerinhalt für einen zu großen Request. |
| 184 | <code>            error: {</code> | Öffnet dessen error-Details. |
| 185 | <code>              code: &#x27;REQUEST_TOO_LARGE&#x27;,</code> | Setzt den maschinenlesbaren Code REQUEST_TOO_LARGE. |
| 186 | <code>              message: &#x27;Die Anfrage darf hoechstens 8192 Bytes enthalten.&#x27;,</code> | Nennt das zulässige Größenlimit von 8192 Bytes. |
| 187 | <code>            },</code> | Schließt die Größenfehlerdetails. |
| 188 | <code>          },</code> | Schließt das JSON-Antwortobjekt der Größenprüfung. |
| 189 | <code>          413,</code> | Setzt HTTP 413 für einen zu großen Anfragerumpf. |
| 190 | <code>        ),</code> | Beendet die vom Größenlimit verwendete JSON-Antwort. |
| 191 | <code>    }),</code> | Schließt die Middlewarekonfiguration; erst bei akzeptabler Größe folgt der Handler. |
| 192 | <code>    async (context) =&gt; {</code> | Beginnt die eigentliche asynchrone Verarbeitung des POST-Pakets. |
| 193 | <code>      if (</code> | Öffnet die Bedingung für einen unpassenden Inhaltstyp. |
| 194 | <code>        !/^application\/json(?:\s*;&#124;$)/i.test(</code> | Prüft auf application/json, optional gefolgt von Parametern wie charset; Groß-/Kleinschreibung ist unerheblich. |
| 195 | <code>          context.req.header(&#x27;Content-Type&#x27;) ?? &#x27;&#x27;,</code> | Liefert den Content-Type-Header oder einen leeren String für die Prüfung. |
| 196 | <code>        )</code> | Schließt den regulären Ausdruckstest des Inhaltstyps. |
| 197 | <code>      ) {</code> | Öffnet den Fehlerzweig, wenn der Inhaltstyp die JSON-Prüfung nicht besteht. |
| 198 | <code>        return context.json(</code> | Beginnt die Antwort auf einen falschen oder fehlenden Inhaltstyp. |
| 199 | <code>          {</code> | Öffnet den JSON-Fehlerinhalt zum Inhaltstyp. |
| 200 | <code>            error: {</code> | Öffnet dessen error-Details. |
| 201 | <code>              code: &#x27;INVALID_MESSAGE&#x27;,</code> | Kennzeichnet den Inhaltstypfehler als INVALID_MESSAGE. |
| 202 | <code>              message:</code> | Beginnt die dazugehörige mehrzeilige Fehlermeldung. |
| 203 | <code>                &#x27;Die Anfrage muss ein verschluesseltes JSON-Nachrichtenpaket enthalten.&#x27;,</code> | Fordert ein verschlüsseltes JSON-Nachrichtenpaket statt eines anderen Anfragerumpfs. |
| 204 | <code>            },</code> | Schließt die Inhaltstyp-Fehlerdetails. |
| 205 | <code>          },</code> | Schließt das zugehörige Antwortobjekt. |
| 206 | <code>          400,</code> | Setzt HTTP 400 für den unpassenden Inhaltstyp. |
| 207 | <code>        );</code> | Beendet die Antwort des Inhaltstypfehlers. |
| 208 | <code>      }</code> | Schließt den Inhaltstyp-Fehlerzweig. |
| 209 | — | Leerzeile; gliedert den Abschnitt „POST: Größe, Inhaltstyp und Paket prüfen“ optisch und führt keinen Schritt aus. |
| 210 | <code>      let body: unknown;</code> | Reserviert die unbekannte JSON-Eingabe ohne ihr vorab einen vertrauenswürdigen Typ zu geben. |
| 211 | <code>      try {</code> | Beginnt das gesonderte Abfangen ungültiger JSON-Syntax. |
| 212 | <code>        body = await context.req.json();</code> | Liest und parst den Anfragerumpf als JSON. |
| 213 | <code>      } catch {</code> | Fängt Parserfehler ab, etwa ein fehlendes schließendes Anführungszeichen. |
| 214 | <code>        return context.json(</code> | Beginnt die Antwort für nicht parsebares JSON. |
| 215 | <code>          {</code> | Öffnet den zugehörigen JSON-Fehlerinhalt. |
| 216 | <code>            error: {</code> | Öffnet die Details des Syntaxfehlers. |
| 217 | <code>              code: &#x27;INVALID_JSON&#x27;,</code> | Setzt INVALID_JSON, um Syntaxfehler von falschen Paketfeldern zu unterscheiden. |
| 218 | <code>              message: &#x27;Das JSON der Anfrage ist ungueltig.&#x27;,</code> | Beschreibt ungültige JSON-Syntax ohne den gesendeten Inhalt zu spiegeln. |
| 219 | <code>            },</code> | Schließt die Syntaxfehlerdetails. |
| 220 | <code>          },</code> | Schließt deren Antwortobjekt. |
| 221 | <code>          400,</code> | Setzt HTTP 400 für ungültige JSON-Syntax. |
| 222 | <code>        );</code> | Beendet die Syntaxfehlerantwort. |
| 223 | <code>      }</code> | Schließt den Parserfehlerzweig. |
| 224 | <code>      const parsed = encryptedMessageSchema.safeParse(body);</code> | Prüft die unbekannte Eingabe gegen das strenge Schema des verschlüsselten Pakets. |
| 225 | <code>      if (!parsed.success) {</code> | Erkennt fehlende, zusätzliche oder falsch formatierte Paketfelder. |
| 226 | <code>        return context.json(</code> | Beginnt die Antwort auf eine ungültige Paketstruktur. |
| 227 | <code>          {</code> | Öffnet deren JSON-Fehlerinhalt. |
| 228 | <code>            error: {</code> | Öffnet die Paketvalidierungsdetails. |
| 229 | <code>              code: &#x27;INVALID_MESSAGE&#x27;,</code> | Kennzeichnet diesen Fehler als INVALID_MESSAGE. |
| 230 | <code>              message:</code> | Beginnt die lesbare Meldung zur Paketvalidierung. |
| 231 | <code>                &#x27;Das verschluesselte Nachrichtenpaket hat ein ungueltiges Format.&#x27;,</code> | Beschreibt eine ungültige Struktur des verschlüsselten Pakets; es findet keine Entschlüsselung statt. |
| 232 | <code>            },</code> | Schließt die Paketvalidierungsdetails. |
| 233 | <code>          },</code> | Schließt das zugehörige Antwortobjekt. |
| 234 | <code>          400,</code> | Setzt HTTP 400 für den Schemafehler. |
| 235 | <code>        );</code> | Beendet die Paketvalidierungsantwort. |
| 236 | <code>      }</code> | Schließt den Zweig für nicht akzeptierte Paketfelder. |
| 237 | — | Leerzeile; gliedert den Abschnitt „POST: Größe, Inhaltstyp und Paket prüfen“ optisch und führt keinen Schritt aus. |
### POST: Speichern und Wiederholungen beantworten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 238 | <code>      try {</code> | Beginnt den abgefangenen Speicherschritt eines vollständig geprüften POST. |
| 239 | <code>        if (!store) throw new Error(&#x27;Keine Datenbank konfiguriert.&#x27;);</code> | Sichert erneut ab, dass ein Speicheradapter vorhanden ist. |
| 240 | <code>        const result = await store.append(context.get(&#x27;senderId&#x27;), parsed.data);</code> | Speichert das geprüfte Paket unter der serverseitig bestimmten Rolle; wartet auf das Speicherergebnis. |
| 241 | <code>        return context.json(</code> | Beginnt die erfolgreiche POST-Antwort. |
| 242 | <code>          { message: result.message },</code> | Liefert die gespeicherte Nachricht samt Servermetadaten unter message zurück. |
| 243 | <code>          result.created ? 201 : 200,</code> | Wählt 201 bei neuem Datensatz oder 200 bei identischer Wiederholung. |
| 244 | <code>        );</code> | Beendet die Erfolgsantwort des POST. |
| 245 | <code>      } catch (error) {</code> | Fängt Konflikte und technische Speicherfehler getrennt vom Validierungsablauf ab. |
| 246 | <code>        if (error instanceof MessageConflictError) {</code> | Erkennt den fachlichen Konflikt: dieselbe Absender-Kennung mit anderem Paket. |
| 247 | <code>          return context.json(</code> | Beginnt die Antwort auf diesen Nachrichtenkonflikt. |
| 248 | <code>            {</code> | Öffnet den JSON-Inhalt der Konfliktantwort. |
| 249 | <code>              error: {</code> | Öffnet die Fehlerdetails des Konflikts. |
| 250 | <code>                code: &#x27;MESSAGE_CONFLICT&#x27;,</code> | Setzt den Code MESSAGE_CONFLICT. |
| 251 | <code>                message:</code> | Beginnt die lesbare Konfliktbeschreibung. |
| 252 | <code>                  &#x27;Diese Nachrichtenkennung wurde bereits mit anderem Inhalt verwendet.&#x27;,</code> | Erläutert, dass die Nachrichtenkennung bereits für anderen Inhalt vergeben wurde. |
| 253 | <code>              },</code> | Schließt die Konfliktfehlerdetails. |
| 254 | <code>            },</code> | Schließt deren Antwortobjekt. |
| 255 | <code>            409,</code> | Setzt HTTP 409 für die widersprüchliche Wiederholung. |
| 256 | <code>          );</code> | Beendet die Konfliktantwort. |
| 257 | <code>        }</code> | Schließt den speziellen Konfliktzweig; andere Ausnahmen folgen darunter. |
| 258 | <code>        return context.json(</code> | Beginnt die Antwort für alle übrigen Fehler beim Speichern. |
| 259 | <code>          {</code> | Öffnet den technischen Speicherfehlerinhalt. |
| 260 | <code>            error: {</code> | Öffnet dessen error-Details. |
| 261 | <code>              code: &#x27;STORAGE_UNAVAILABLE&#x27;,</code> | Setzt STORAGE_UNAVAILABLE für einen allgemeinen Speicherfehler. |
| 262 | <code>              message:</code> | Beginnt die lesbare Beschreibung dieses Speicherfehlers. |
| 263 | <code>                &#x27;Die Nachrichtenspeicherung ist voruebergehend nicht erreichbar.&#x27;,</code> | Gibt eine allgemeine Verfügbarkeitsmeldung ohne Verbindungsdaten zurück. |
| 264 | <code>            },</code> | Schließt die POST-Speicherfehlerdetails. |
| 265 | <code>          },</code> | Schließt deren Antwortobjekt. |
| 266 | <code>          503,</code> | Setzt HTTP 503 für diesen technischen Fehler. |
| 267 | <code>        );</code> | Beendet die Speicherfehlerantwort. |
| 268 | <code>      }</code> | Schließt die Fehlerbehandlung des POST-Speicherns. |
| 269 | <code>    },</code> | Beendet die asynchrone POST-Handlerfunktion. |
| 270 | <code>  );</code> | Schließt die POST-Registrierung einschließlich Größenmiddleware. |
| 271 | — | Leerzeile; gliedert den Abschnitt „POST: Speichern und Wiederholungen beantworten“ optisch und führt keinen Schritt aus. |
### Unbekannte Routen, unerwartete Fehler und Export

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 272 | <code>  app.notFound((context) =&gt;</code> | Registriert die Behandlung aller nicht gefundenen Pfade. |
| 273 | <code>    context.json(</code> | Beginnt deren JSON-Antwort statt einer HTML-Fehlerseite. |
| 274 | <code>      {</code> | Öffnet das Antwortobjekt für einen unbekannten Endpunkt. |
| 275 | <code>        error: {</code> | Öffnet dessen error-Details. |
| 276 | <code>          code: &#x27;NOT_FOUND&#x27;,</code> | Setzt den Code NOT_FOUND. |
| 277 | <code>          message: &#x27;Dieser Endpunkt existiert nicht.&#x27;,</code> | Beschreibt, dass die angefragte Route nicht existiert. |
| 278 | <code>        },</code> | Schließt die Not-found-Fehlerdetails. |
| 279 | <code>      },</code> | Schließt deren Antwortobjekt. |
| 280 | <code>      404,</code> | Setzt HTTP 404 für unbekannte Routen einschließlich des Wurzelpfads. |
| 281 | <code>    ),</code> | Beendet die JSON-Antwort des unbekannten Pfads. |
| 282 | <code>  );</code> | Schließt die Registrierung des Not-found-Handlers. |
| 283 | <code>  app.onError((_error, context) =&gt;</code> | Registriert den Auffanghandler für nicht zuvor behandelte Ausnahmen; der Fehlerinhalt wird bewusst nicht ausgegeben. |
| 284 | <code>    context.json(</code> | Beginnt die allgemeine JSON-Antwort für einen internen Fehler. |
| 285 | <code>      {</code> | Öffnet deren Antwortobjekt. |
| 286 | <code>        error: {</code> | Öffnet die Details des internen Fehlers. |
| 287 | <code>          code: &#x27;INTERNAL_ERROR&#x27;,</code> | Setzt den Code INTERNAL_ERROR. |
| 288 | <code>          message: &#x27;Die Anfrage konnte nicht verarbeitet werden.&#x27;,</code> | Gibt eine allgemeine Beschreibung ohne internen Stacktrace zurück. |
| 289 | <code>        },</code> | Schließt die internen Fehlerdetails. |
| 290 | <code>      },</code> | Schließt deren Antwortobjekt. |
| 291 | <code>      500,</code> | Setzt HTTP 500 für unerwartete interne Fehler. |
| 292 | <code>    ),</code> | Beendet die allgemeine Fehlerantwort. |
| 293 | <code>  );</code> | Schließt die Registrierung des Auffanghandlers. |
| 294 | <code>  return app;</code> | Gibt die vollständig konfigurierte Hono-Anwendung an Aufrufer oder Tests zurück. |
| 295 | <code>}</code> | Beendet createApp; die registrierten Handler arbeiten später pro Anfrage. |
| 296 | — | Leerzeile; gliedert den Abschnitt „Unbekannte Routen, unerwartete Fehler und Export“ optisch und führt keinen Schritt aus. |
| 297 | <code>// Vercel erkennt diese Datei als Hono-Einstieg und erwartet die fertige Anwendung.</code> | Dokumentiert, weshalb diese Datei direkt eine fertige Hono-App exportiert. |
| 298 | <code>export default createApp();</code> | Erzeugt und exportiert die reguläre Anwendung mit process.env; createApp bleibt separat für Tests aufrufbar. |

## Datei: server/src/messages.ts

Quelle: [server/src/messages.ts](../../server/src/messages.ts) · 82 Originalzeilen · SHA-256 (LF-normalisiert): `de42e9900a013b69867d4b65567cd221113b3a838b4a36a291984203264ac396`

### Zod importieren

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>import { z } from &#x27;zod&#x27;;</code> | Importiert Zod, das hier zugleich Laufzeitprüfungen und daraus abgeleitete TypeScript-Typen liefert. |
| 2 | — | Leerzeile; gliedert den Abschnitt „Zod importieren“ optisch und führt keinen Schritt aus. |
### base64Bytes(): Bytezahl und kanonische Darstellung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 3 | <code>function base64Bytes(minimum: number, maximum: number) {</code> | Definiert eine Schemafabrik für Base64-Strings mit vorgegebenem minimalem und maximalem Byteumfang. |
| 4 | <code>  return z</code> | Gibt ein neu zusammengestelltes Zod-Schema an den Aufrufer zurück. |
| 5 | <code>    .string()</code> | Verlangt zunächst einen String als JSON-Feldwert. |
| 6 | <code>    .min(4)</code> | Verlangt mindestens vier Zeichen, also mindestens eine vollständige Base64-Gruppe. |
| 7 | <code>    .max(Math.ceil(maximum / 3) * 4)</code> | Berechnet aus der maximalen Bytezahl die maximal mögliche Base64-Zeichenlänge. |
| 8 | <code>    .refine((value) =&gt; {</code> | Ergänzt eine Prüfung, die nach der Stringprüfung die tatsächlichen Bytes kontrolliert. |
| 9 | <code>      const bytes = Buffer.from(value, &#x27;base64&#x27;);</code> | Decodiert den gelieferten String mit Nodes Buffer in Bytes; allein dieser tolerante Decoder wäre noch keine strenge Base64-Prüfung. |
| 10 | <code>      return (</code> | Beginnt die gemeinsame Wahrheitsbedingung aller Byte- und Formatregeln. |
| 11 | <code>        bytes.length &gt;= minimum &amp;&amp;</code> | Prüft, dass die decodierte Länge mindestens minimum erreicht. |
| 12 | <code>        bytes.length &lt;= maximum &amp;&amp;</code> | Prüft zusätzlich, dass die Bytezahl maximum nicht überschreitet. |
| 13 | <code>        bytes.toString(&#x27;base64&#x27;) === value</code> | Codiert die Bytes erneut und verlangt exakte Gleichheit; verwirft so unübliche Zeichen, Leerraum und nichtkanonisches Padding. |
| 14 | <code>      );</code> | Beendet die kombinierte Base64-Gültigkeitsbedingung. |
| 15 | <code>    }, &#x27;Das Feld muss kanonisches Base64 mit der erlaubten Bytezahl enthalten.&#x27;);</code> | Schließt die zusätzliche Prüfung und legt ihre lesbare Fehlermeldung fest. |
| 16 | <code>}</code> | Beendet die Schemafabrik base64Bytes. |
| 17 | — | Leerzeile; gliedert den Abschnitt „base64Bytes(): Bytezahl und kanonische Darstellung“ optisch und führt keinen Schritt aus. |
### encryptedMessageSchema: ausschließlich verschlüsselte Felder

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 18 | <code>// Der Server kennt ausschliesslich das verschluesselte Paket, niemals den Text/Key.</code> | Dokumentiert die Servergrenze: Die folgenden Felder enthalten weder Klartext noch geheimen Nachrichtenschlüssel. |
| 19 | <code>export const encryptedMessageSchema = z</code> | Exportiert das Paketprüfschema, das die POST-Route und die TypeScript-Typableitung gemeinsam verwenden. |
| 20 | <code>  .object({</code> | Beginnt das Objekt der erlaubten Paketfelder. |
| 21 | <code>    encryptionVersion: z.literal(1),</code> | Akzeptiert ausschließlich den Zahlenwert 1 als Verschlüsselungsversion. |
| 22 | <code>    // Unveraendert erhalten: Die Kennung kann Teil der GCM-Zusatzdaten sein.</code> | Erläutert, weshalb die Kennung unverändert bleiben soll; die aktuellen ESP-/Papa-Clients verwenden allerdings keine AAD. |
| 23 | <code>    clientMessageId: z.uuid().refine((value) =&gt; value === value.toLowerCase()),</code> | Verlangt eine gültige UUID und lehnt Großbuchstaben ab, statt die Kennung still umzuschreiben. |
| 24 | <code>    keyId: z</code> | Beginnt die Prüfung der öffentlichen Schlüsselkennung, die kein geheimer Schlüssel ist. |
| 25 | <code>      .string()</code> | Verlangt keyId als String. |
| 26 | <code>      .min(1)</code> | Verbietet eine leere Schlüsselkennung. |
| 27 | <code>      .max(64)</code> | Begrenzt keyId auf 64 Zeichen. |
| 28 | <code>      .regex(/^[A-Za-z0-9._-]+$/),</code> | Erlaubt nur Buchstaben, Ziffern, Punkt, Unterstrich und Bindestrich in keyId. |
| 29 | <code>    nonce: base64Bytes(12, 12),</code> | Verlangt kanonisches Base64, das genau zwölf Noncebytes ergibt. |
| 30 | <code>    ciphertext: base64Bytes(1, 4096),</code> | Verlangt zwischen einem und 4096 verschlüsselten Bytes; die Base64-Darstellung ist entsprechend länger. |
| 31 | <code>    tag: base64Bytes(16, 16),</code> | Verlangt kanonisches Base64 für genau 16 GCM-Tagbytes. |
| 32 | <code>  })</code> | Schließt die Liste der sechs Paketfelder. |
| 33 | <code>  .strict();</code> | Lehnt zusätzliche Felder ab, etwa text, key oder frei gewähltes senderId. |
| 34 | — | Leerzeile; gliedert den Abschnitt „encryptedMessageSchema: ausschließlich verschlüsselte Felder“ optisch und führt keinen Schritt aus. |
### messageQuerySchema: sichere Zahlen und Seitenlimits

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 35 | <code>const unsignedInteger = z.string().regex(/^(0&#124;[1-9]\d*)$/);</code> | Erlaubt ausschließlich 0 oder eine Dezimalzahl ohne Vorzeichen, Leerraum, Dezimalpunkt und führende Nullen. |
| 36 | — | Leerzeile; gliedert den Abschnitt „messageQuerySchema: sichere Zahlen und Seitenlimits“ optisch und führt keinen Schritt aus. |
| 37 | <code>export const messageQuerySchema = z</code> | Exportiert das Schema für die GET-Abfrageparameter. |
| 38 | <code>  .object({</code> | Beginnt das Objekt mit den erlaubten Querynamen. |
| 39 | <code>    after: unsignedInteger</code> | Prüft after zunächst als die oben definierte Dezimalzeichenfolge. |
| 40 | <code>      .default(&#x27;0&#x27;)</code> | Verwendet bei fehlendem after den String 0. |
| 41 | <code>      .transform(Number)</code> | Wandelt den geprüften Dezimalstring in eine JavaScript-Zahl um. |
| 42 | <code>      .pipe(z.number().int().min(0).max(Number.MAX_SAFE_INTEGER)),</code> | Verlangt danach eine nichtnegative Ganzzahl im exakt darstellbaren JavaScript-Bereich bis MAX_SAFE_INTEGER. |
| 43 | <code>    limit: unsignedInteger</code> | Prüft limit ebenfalls zunächst als strenge Dezimalzeichenfolge. |
| 44 | <code>      .default(&#x27;20&#x27;)</code> | Verwendet bei fehlendem limit den Standardstring 20. |
| 45 | <code>      .transform(Number)</code> | Wandelt den Limitstring in eine Zahl um. |
| 46 | <code>      .pipe(z.number().int().min(1).max(50)),</code> | Beschränkt die Zahl anschließend auf ganze Werte zwischen 1 und 50. |
| 47 | <code>  })</code> | Schließt die GET-Parameterfelder. |
| 48 | <code>  .strict();</code> | Verwirft unbekannte Querynamen; eine Schreibabweichung wird dadurch nicht still ignoriert. |
| 49 | — | Leerzeile; gliedert den Abschnitt „messageQuerySchema: sichere Zahlen und Seitenlimits“ optisch und führt keinen Schritt aus. |
### Typen und Vertrag des Nachrichtenspeichers

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 50 | <code>export type SenderId = &#x27;luisa&#x27; &#124; &#x27;papa&#x27;;</code> | Erlaubt im Servertyp genau die Absender luisa und papa; das ist kein beliebiger Nutzername. |
| 51 | <code>export type EncryptedMessage = z.infer&lt;typeof encryptedMessageSchema&gt;;</code> | Leitet den TypeScript-Typ des verschlüsselten Pakets direkt aus dem Laufzeitschema ab. |
| 52 | <code>export type StoredMessage = EncryptedMessage &amp; {</code> | Beginnt den Typ einer gespeicherten Nachricht: Paketfelder plus die folgenden Servermetadaten. |
| 53 | <code>  id: string;</code> | Definiert die öffentliche Datenbank-ID als String. |
| 54 | <code>  senderId: SenderId;</code> | Definiert den durch die Authentifizierung bestimmten Absender. |
| 55 | <code>  sequence: number;</code> | Definiert die gemeinsame Reihenfolgenummer als Zahl. |
| 56 | <code>  createdAt: string;</code> | Definiert den als JSON ausgegebenen Zeitstempel als String. |
| 57 | <code>};</code> | Schließt die Erweiterung des verschlüsselten Nachrichtentyps. |
| 58 | — | Leerzeile; gliedert den Abschnitt „Typen und Vertrag des Nachrichtenspeichers“ optisch und führt keinen Schritt aus. |
| 59 | <code>export interface MessageStore {</code> | Beginnt den Vertrag, den MongoDB-Adapter und Testspeicher erfüllen müssen. |
| 60 | <code>  append(</code> | Beginnt die Signatur zum Anfügen einer Nachricht. |
| 61 | <code>    senderId: SenderId,</code> | Übergibt den serverseitig bestimmten Absender unabhängig vom Paket. |
| 62 | <code>    message: EncryptedMessage,</code> | Übergibt das bereits validierte verschlüsselte Nachrichtenobjekt. |
| 63 | <code>  ): Promise&lt;{ message: StoredMessage; created: boolean }&gt;;</code> | Verspricht asynchron die gespeicherte Nachricht plus created; dieses Flag bestimmt HTTP 201 oder 200. |
| 64 | <code>  // Ein zusaetzlicher Eintrag erlaubt hasMore, ohne den Cursor vorzeitig anzuheben.</code> | Dokumentiert den zusätzlichen internen Datensatz zur Erkennung einer Folgeseite. |
| 65 | <code>  listAfter(after: number, limit: number): Promise&lt;StoredMessage[]&gt;;</code> | Definiert das asynchrone Lesen hinter einem Cursor; Implementierungen liefern bis zu limit plus einen Eintrag. |
| 66 | <code>}</code> | Schließt den Speichervertrag; er enthält noch keine konkrete Datenbanklogik. |
| 67 | — | Leerzeile; gliedert den Abschnitt „Typen und Vertrag des Nachrichtenspeichers“ optisch und führt keinen Schritt aus. |
### Konfliktfehler und identische Pakete

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 68 | <code>export class MessageConflictError extends Error {}</code> | Definiert eine unterscheidbare Fehlerklasse für widersprüchliche Wiederholungen ohne zusätzliche eigene Felder. |
| 69 | — | Leerzeile; gliedert den Abschnitt „Konfliktfehler und identische Pakete“ optisch und führt keinen Schritt aus. |
| 70 | <code>export function hasSamePayload(</code> | Exportiert den feldweisen Vergleich zweier verschlüsselter Pakete. |
| 71 | <code>  stored: EncryptedMessage,</code> | Nimmt das bereits gespeicherte Paket als ersten Vergleichspartner entgegen. |
| 72 | <code>  incoming: EncryptedMessage,</code> | Nimmt das jetzt eingegangene Paket als zweiten Vergleichspartner entgegen. |
| 73 | <code>) {</code> | Beginnt den Körper des Paketvergleichs. |
| 74 | <code>  return (</code> | Beginnt die UND-Verknüpfung aller sechs Paketfelder. |
| 75 | <code>    stored.encryptionVersion === incoming.encryptionVersion &amp;&amp;</code> | Vergleicht die Verschlüsselungsversion ohne Typumwandlung. |
| 76 | <code>    stored.clientMessageId === incoming.clientMessageId &amp;&amp;</code> | Vergleicht die ursprüngliche Clientkennung. |
| 77 | <code>    stored.keyId === incoming.keyId &amp;&amp;</code> | Vergleicht die öffentliche Schlüsselkennung. |
| 78 | <code>    stored.nonce === incoming.nonce &amp;&amp;</code> | Vergleicht den Base64-Noncestring exakt. |
| 79 | <code>    stored.ciphertext === incoming.ciphertext &amp;&amp;</code> | Vergleicht den Base64-Ciphertext exakt, nicht nur dessen Länge. |
| 80 | <code>    stored.tag === incoming.tag</code> | Vergleicht zuletzt den Base64-Prüftag. |
| 81 | <code>  );</code> | Beendet die Gesamtabfrage; nur sechs Übereinstimmungen ergeben true. |
| 82 | <code>}</code> | Beendet hasSamePayload; Servermetadaten gehören absichtlich nicht zum Wiederholungsvergleich. |

## Datei: server/src/mongodb.ts

Quelle: [server/src/mongodb.ts](../../server/src/mongodb.ts) · 187 Originalzeilen · SHA-256 (LF-normalisiert): `fdb14e36c8016f778e6daa2c2e305452e9734e9ede891e3c28148d262d311c31`

### Treiber, Datentypen und gemeinsame Definitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>import {</code> | Öffnet den mehrzeiligen Import aus dem offiziellen MongoDB-Treiber. |
| 2 | <code>  type Collection,</code> | Importiert den Collection-Typ zur statischen Prüfung der beiden Collections. |
| 3 | <code>  MongoClient,</code> | Importiert MongoClient zum Aufbau und zur Wiederverwendung des Verbindungspools. |
| 4 | <code>  MongoServerError,</code> | Importiert die Serverfehlerklasse, um später Fehlercode 11000 für eindeutige Indizes zu erkennen. |
| 5 | <code>  ObjectId,</code> | Importiert ObjectId für die neue Datenbankkennung einer Nachricht. |
| 6 | <code>} from &#x27;mongodb&#x27;;</code> | Schließt den MongoDB-Treiberimport. |
| 7 | <code>import {</code> | Öffnet den Import des gemeinsamen Nachrichtenvertrags. |
| 8 | <code>  type EncryptedMessage,</code> | Holt den TypeScript-Typ des verschlüsselten Eingabepakets. |
| 9 | <code>  hasSamePayload,</code> | Holt den exakten Vergleich für wiederholte Pakete. |
| 10 | <code>  MessageConflictError,</code> | Holt die fachliche Fehlerklasse für veränderte Wiederholungen. |
| 11 | <code>  type MessageStore,</code> | Holt den Speichervertrag, den diese Klasse implementiert. |
| 12 | <code>  type SenderId,</code> | Holt den auf luisa und papa beschränkten Absendertyp. |
| 13 | <code>  type StoredMessage,</code> | Holt den nach außen ausgegebenen Nachrichtentyp mit Stringmetadaten. |
| 14 | <code>} from &#x27;./messages.js&#x27;;</code> | Beendet den Import aus messages. |
| 15 | — | Leerzeile; gliedert den Abschnitt „Treiber, Datentypen und gemeinsame Definitionen“ optisch und führt keinen Schritt aus. |
### Datenbankdokumente und Verbindungsobjekt

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 16 | <code>type MessageDocument = EncryptedMessage &amp; {</code> | Definiert ein internes MongoDB-Dokument aus Paketfeldern und Datenbankmetadaten. |
| 17 | <code>  _id: ObjectId;</code> | Speichert die MongoDB-Kennung intern als ObjectId statt als JSON-String. |
| 18 | <code>  senderId: SenderId;</code> | Speichert die authentifizierte Absenderrolle im Dokument. |
| 19 | <code>  sequence: number;</code> | Speichert die gemeinsame fortlaufende Sequenznummer. |
| 20 | <code>  createdAt: Date;</code> | Speichert den Erstellungszeitpunkt intern als Date. |
| 21 | <code>};</code> | Schließt den internen Nachrichtendokumenttyp. |
| 22 | — | Leerzeile; gliedert den Abschnitt „Datenbankdokumente und Verbindungsobjekt“ optisch und führt keinen Schritt aus. |
| 23 | <code>type CounterDocument = { _id: string; sequence: number };</code> | Definiert das Zählerdokument mit Chatkennung und aktueller Sequenz. |
| 24 | <code>type Connection = {</code> | Beginnt das typisierte Ergebnis des Verbindungsaufbaus. |
| 25 | <code>  client: MongoClient;</code> | Behält den MongoClient für Sessions und Transaktionen. |
| 26 | <code>  messages: Collection&lt;MessageDocument&gt;;</code> | Behält die typisierte messages-Collection. |
| 27 | <code>  counters: Collection&lt;CounterDocument&gt;;</code> | Behält die typisierte counters-Collection. |
| 28 | <code>};</code> | Schließt den Connection-Typ. |
| 29 | — | Leerzeile; gliedert den Abschnitt „Datenbankdokumente und Verbindungsobjekt“ optisch und führt keinen Schritt aus. |
| 30 | <code>const COUNTER_ID = &#x27;luisa-papa&#x27;;</code> | Legt einen einzigen Zähler für den gemeinsamen Luisa-Papa-Chat fest; mehrere Chats sind hier noch nicht vorgesehen. |
| 31 | — | Leerzeile; gliedert den Abschnitt „Datenbankdokumente und Verbindungsobjekt“ optisch und führt keinen Schritt aus. |
### toMessage(): Datenbanktypen in JSON-Typen umwandeln

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 32 | <code>function toMessage(document: MessageDocument): StoredMessage {</code> | Definiert die Umwandlung eines internen MongoDB-Dokuments in das öffentliche Antwortformat. |
| 33 | <code>  return {</code> | Beginnt das neue Antwortobjekt; gibt keine unverlangten Datenbankfelder weiter. |
| 34 | <code>    id: document._id.toHexString(),</code> | Wandelt die ObjectId in die 24-stellige hexadezimale JSON-ID um. |
| 35 | <code>    senderId: document.senderId,</code> | Übernimmt die gespeicherte Absenderrolle. |
| 36 | <code>    sequence: document.sequence,</code> | Übernimmt die gespeicherte Sequenznummer unverändert. |
| 37 | <code>    createdAt: document.createdAt.toISOString(),</code> | Formatiert den Date-Wert als UTC-ISO-Zeitstempel für JSON. |
| 38 | <code>    encryptionVersion: document.encryptionVersion,</code> | Übernimmt die Verschlüsselungsversion. |
| 39 | <code>    clientMessageId: document.clientMessageId,</code> | Übernimmt die vom Client erzeugte Nachrichtenkennung. |
| 40 | <code>    keyId: document.keyId,</code> | Übernimmt die öffentliche Schlüsselkennung. |
| 41 | <code>    nonce: document.nonce,</code> | Übernimmt die Base64-Nonce ohne Umkodierung. |
| 42 | <code>    ciphertext: document.ciphertext,</code> | Übernimmt den Base64-Ciphertext ohne Entschlüsselung. |
| 43 | <code>    tag: document.tag,</code> | Übernimmt den Base64-GCM-Tag. |
| 44 | <code>  };</code> | Schließt und liefert das öffentliche Nachrichtenobjekt. |
| 45 | <code>}</code> | Beendet die Typumwandlung toMessage. |
| 46 | — | Leerzeile; gliedert den Abschnitt „toMessage(): Datenbanktypen in JSON-Typen umwandeln“ optisch und führt keinen Schritt aus. |
### repeatedMessage(): Wiederholung oder Konflikt

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 47 | <code>function repeatedMessage(</code> | Beginnt die gemeinsame Behandlung eines bereits existierenden Datensatzes. |
| 48 | <code>  document: MessageDocument,</code> | Nimmt das gefundene Datenbankdokument entgegen. |
| 49 | <code>  incoming: EncryptedMessage,</code> | Nimmt das erneut gesendete Paket zum Vergleich entgegen. |
| 50 | <code>) {</code> | Öffnet den Körper der Wiederholungsbehandlung. |
| 51 | <code>  if (!hasSamePayload(document, incoming)) throw new MessageConflictError();</code> | Wirft bei irgendeinem abweichenden Paketfeld MessageConflictError, den die HTTP-Schicht als 409 beantwortet. |
| 52 | <code>  return { message: toMessage(document), created: false };</code> | Liefert bei gleichem Paket die ursprüngliche Nachricht und created:false; es wird nichts neu gespeichert. |
| 53 | <code>}</code> | Beendet repeatedMessage. |
| 54 | — | Leerzeile; gliedert den Abschnitt „repeatedMessage(): Wiederholung oder Konflikt“ optisch und führt keinen Schritt aus. |
### MongoMessageStore: verzögerten Verbindungsaufbau teilen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 55 | <code>export class MongoMessageStore implements MessageStore {</code> | Exportiert den MongoDB-Adapter und verpflichtet ihn auf den MessageStore-Vertrag. |
| 56 | <code>  private connection: Promise&lt;Connection&gt; &#124; undefined;</code> | Merkt sich ein gemeinsames Promise für fertigen oder noch laufenden Verbindungsaufbau; undefined bedeutet noch kein Aufbau. |
| 57 | — | Leerzeile; gliedert den Abschnitt „MongoMessageStore: verzögerten Verbindungsaufbau teilen“ optisch und führt keinen Schritt aus. |
| 58 | <code>  constructor(</code> | Beginnt den Konstruktor zur Übernahme der Konfiguration. |
| 59 | <code>    private readonly uri: string,</code> | Speichert die Verbindungs-URI als private, nicht neu zuweisbare Instanzeigenschaft. |
| 60 | <code>    private readonly databaseName: string,</code> | Speichert den Datenbanknamen ebenso auf der Instanz. |
| 61 | <code>  ) {}</code> | Beendet den absichtlich leeren Konstruktorkörper; hier entsteht noch keine Netzwerkverbindung. |
| 62 | — | Leerzeile; gliedert den Abschnitt „MongoMessageStore: verzögerten Verbindungsaufbau teilen“ optisch und führt keinen Schritt aus. |
| 63 | <code>  private async connect(): Promise&lt;Connection&gt; {</code> | Beginnt die private Methode zum gemeinsamen, verzögerten Verbindungsaufbau. |
| 64 | <code>    // Eine Verbindung pro laufender API-Instanz, auch bei gleichzeitigen Anfragen.</code> | Erläutert, dass gleichzeitige Anfragen derselben Appinstanz denselben Aufbau teilen. |
| 65 | <code>    this.connection ??= this.initialize().catch((error: unknown) =&gt; {</code> | Startet initialize nur bei fehlendem Promise und hängt sofort eine Fehlerbehandlung an den gemeinsamen Aufbau. |
| 66 | <code>      this.connection = undefined;</code> | Löscht nach einem fehlgeschlagenen Aufbau den Merker, damit eine spätere Anfrage erneut verbinden kann. |
| 67 | <code>      throw error;</code> | Reicht den Verbindungsfehler an die aktuelle Anfrage weiter. |
| 68 | <code>    });</code> | Schließt die Fehlerbehandlung des Verbindungs-Promises. |
| 69 | <code>    return this.connection;</code> | Liefert das bereits laufende oder fertige gemeinsame Promise zurück. |
| 70 | <code>  }</code> | Beendet connect. |
| 71 | — | Leerzeile; gliedert den Abschnitt „MongoMessageStore: verzögerten Verbindungsaufbau teilen“ optisch und führt keinen Schritt aus. |
### initialize(): Pool, Indizes und Sequenzzähler

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 72 | <code>  private async initialize(): Promise&lt;Connection&gt; {</code> | Beginnt den Aufbau von Pool, Collections, Indizes und Startzähler. |
| 73 | <code>    const client = new MongoClient(this.uri, {</code> | Erzeugt den MongoClient mit der privaten URI und den folgenden Betriebsgrenzen. |
| 74 | <code>      maxPoolSize: 5,</code> | Begrenzt den Pool auf fünf Nutzverbindungen pro laufender API-Instanz; zusätzliche Treiberüberwachung ist davon getrennt. |
| 75 | <code>      minPoolSize: 0,</code> | Reserviert keine ständig offenen Mindestverbindungen. |
| 76 | <code>      maxIdleTimeMS: 60_000,</code> | Erlaubt das Schließen seit 60 Sekunden unbenutzter Poolverbindungen. |
| 77 | <code>      serverSelectionTimeoutMS: 5_000,</code> | Begrenzt die Auswahl eines geeigneten Datenbankservers auf fünf Sekunden. |
| 78 | <code>      connectTimeoutMS: 5_000,</code> | Begrenzt den Aufbau einer einzelnen Netzwerkverbindung auf fünf Sekunden. |
| 79 | <code>      waitQueueTimeoutMS: 5_000,</code> | Begrenzt das Warten auf eine freie Poolverbindung auf fünf Sekunden. |
| 80 | <code>      socketTimeoutMS: 10_000,</code> | Begrenzt Socket-Inaktivität auf zehn Sekunden; dies ist kein Gesamttimeout einer HTTP-Anfrage. |
| 81 | <code>      readPreference: &#x27;primary&#x27;,</code> | Richtet Lesezugriffe an den Primary des Replica-Sets. |
| 82 | <code>      readConcern: { level: &#x27;majority&#x27; },</code> | Verlangt für normale Lesezugriffe den Mehrheits-Lesestand. |
| 83 | <code>      writeConcern: { w: &#x27;majority&#x27;, wtimeoutMS: 5_000 },</code> | Verlangt Schreibbestätigung einer Mehrheit mit fünf Sekunden wtimeoutMS. |
| 84 | <code>    });</code> | Schließt die MongoClient-Optionen. |
| 85 | — | Leerzeile; gliedert den Abschnitt „initialize(): Pool, Indizes und Sequenzzähler“ optisch und führt keinen Schritt aus. |
| 86 | <code>    try {</code> | Beginnt den Aufbauabschnitt mit gemeinsamem Aufräumpfad bei Fehlern. |
| 87 | <code>      await client.connect();</code> | Wartet auf den tatsächlichen Verbindungsaufbau. |
| 88 | <code>      const database = client.db(this.databaseName);</code> | Wählt die konfigurierte Datenbank auf dem verbundenen Client. |
| 89 | <code>      const messages = database.collection&lt;MessageDocument&gt;(&#x27;messages&#x27;);</code> | Holt das typisierte Handle der messages-Collection. |
| 90 | <code>      const counters = database.collection&lt;CounterDocument&gt;(&#x27;counters&#x27;);</code> | Holt das typisierte Handle der counters-Collection. |
| 91 | <code>      await messages.createIndexes(</code> | Beginnt die Einrichtung der erforderlichen eindeutigen Nachrichtenindizes. |
| 92 | <code>        [</code> | Öffnet die Liste der beiden Indexdefinitionen. |
| 93 | <code>          {</code> | Öffnet die Definition des zusammengesetzten Wiederholungsindex. |
| 94 | <code>            key: { senderId: 1, clientMessageId: 1 },</code> | Indexiert die Kombination aus Absender und Clientkennung aufsteigend. |
| 95 | <code>            unique: true,</code> | Macht diese Kombination eindeutig, sodass parallele Erstversuche nicht zwei Datensätze anlegen können. |
| 96 | <code>            name: &#x27;sender_client_message_unique&#x27;,</code> | Vergibt einen festen Namen für diesen eindeutigen Index. |
| 97 | <code>          },</code> | Schließt die Definition des Absender-Kennungsindex. |
| 98 | <code>          { key: { sequence: 1 }, unique: true, name: &#x27;sequence_unique&#x27; },</code> | Erstellt außerdem einen eindeutigen Sequenzindex; er unterstützt die Reihenfolge und geordnete GET-Abfragen. |
| 99 | <code>        ],</code> | Schließt die Liste der zwei Indizes. |
| 100 | <code>        { maxTimeMS: 10_000 },</code> | Begrenzt den serverseitigen Indexaufbau auf zehn Sekunden. |
| 101 | <code>      );</code> | Beendet den erwarteten Indexaufbau, bevor normale Operationen starten. |
| 102 | <code>      await counters.updateOne(</code> | Beginnt das Anlegen des gemeinsamen Chat-Zählerdokuments. |
| 103 | <code>        { _id: COUNTER_ID },</code> | Wählt den Zähler anhand der festen Chatkennung. |
| 104 | <code>        { $setOnInsert: { sequence: 0 } },</code> | Setzt sequence nur bei neuem Zähler auf 0; ein bestehender Zähler wird nicht zurückgesetzt. |
| 105 | <code>        { upsert: true, maxTimeMS: 5_000 },</code> | Legt den Zähler bei Bedarf an und begrenzt diese Operation auf fünf Sekunden. |
| 106 | <code>      );</code> | Beendet die Zählerinitialisierung. |
| 107 | <code>      return { client, messages, counters };</code> | Liefert den Client und beide Collectionhandles als wiederverwendbare Verbindung zurück. |
| 108 | <code>    } catch (error) {</code> | Fängt alle Fehler während Verbindung, Indexaufbau oder Zählerinitialisierung ab. |
| 109 | <code>      await client.close().catch(() =&gt; undefined);</code> | Schließt den begonnenen Client; ein zusätzlicher Schließfehler ersetzt den ursprünglichen Fehler nicht. |
| 110 | <code>      throw error;</code> | Gibt den ursprünglichen Aufbaufehler an connect und den HTTP-Aufrufer weiter. |
| 111 | <code>    }</code> | Schließt den Aufräumzweig der Initialisierung. |
| 112 | <code>  }</code> | Beendet initialize. |
| 113 | — | Leerzeile; gliedert den Abschnitt „initialize(): Pool, Indizes und Sequenzzähler“ optisch und führt keinen Schritt aus. |
### append(): Duplikaterkennung und atomare Reihenfolge

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 114 | <code>  async append(senderId: SenderId, incoming: EncryptedMessage) {</code> | Beginnt das Speichern eines validierten Pakets für einen authentifizierten Absender. |
| 115 | <code>    const { client, messages, counters } = await this.connect();</code> | Wartet auf die geteilte Verbindung und entnimmt Client sowie beide Collections. |
| 116 | <code>    const identity = { senderId, clientMessageId: incoming.clientMessageId };</code> | Bildet die Wiederholungskennung aus Absender und clientMessageId; beide Rollen haben getrennte Kennungsräume. |
| 117 | <code>    const existing = await messages.findOne(identity, { maxTimeMS: 5_000 });</code> | Sucht zunächst außerhalb einer Transaktion nach einer vorhandenen Nachricht; begrenzt den Zugriff auf fünf Sekunden. |
| 118 | <code>    if (existing) return repeatedMessage(existing, incoming);</code> | Beantwortet häufige Wiederholungen sofort über repeatedMessage, ohne neue Sequenz oder Transaktion. |
| 119 | — | Leerzeile; gliedert den Abschnitt „append(): Duplikaterkennung und atomare Reihenfolge“ optisch und führt keinen Schritt aus. |
| 120 | <code>    try {</code> | Beginnt den abgefangenen Erstversuch mit Transaktion. |
| 121 | <code>      return await client.withSession((session) =&gt;</code> | Erzeugt eine vom Treiber verwaltete Session und wartet auf ihr Ergebnis; der Treiber kümmert sich um das Sessionende. |
| 122 | <code>        session.withTransaction(</code> | Startet die Transaktion innerhalb dieser Session; der Treiber kann geeignete vorübergehende Transaktionsfehler wiederholen. |
| 123 | <code>          async () =&gt; {</code> | Öffnet die innerhalb der Transaktion auszuführende asynchrone Funktion. |
| 124 | <code>            const repeated = await messages.findOne(identity, {</code> | Prüft die Wiederholungskennung nochmals im Transaktionskontext, weil seit der äußeren Suche ein anderer Aufruf gespeichert haben könnte. |
| 125 | <code>              session,</code> | Bindet diese Suche an dieselbe Session wie die folgenden Schreibzugriffe. |
| 126 | <code>              maxTimeMS: 5_000,</code> | Begrenzt auch die innere Duplikatsuche auf fünf Sekunden. |
| 127 | <code>            });</code> | Schließt den inneren findOne-Aufruf. |
| 128 | <code>            if (repeated) return repeatedMessage(repeated, incoming);</code> | Liefert einen inzwischen gefundenen Datensatz als Wiederholung oder wirft bei Abweichung einen Konflikt. |
| 129 | — | Leerzeile; gliedert den Abschnitt „append(): Duplikaterkennung und atomare Reihenfolge“ optisch und führt keinen Schritt aus. |
| 130 | <code>            // Zaehlerschritt und Insert werden gemeinsam sichtbar. So kann kein</code> | Begründet die Kopplung von Sequenzzähler und Insert in einer Transaktion. |
| 131 | <code>            // spaeterer Cursor eine noch nicht gespeicherte Nachricht ueberspringen.</code> | Erläutert das vermiedene Cursorproblem: Eine spätere Nummer darf nicht vor einer noch unsichtbaren früheren Nachricht erscheinen. |
| 132 | <code>            const counter = await counters.findOneAndUpdate(</code> | Beginnt das atomare Erhöhen und Zurücklesen des gemeinsamen Zählers innerhalb der Transaktion. |
| 133 | <code>              {</code> | Öffnet den Filter für den geeigneten Zählerdatensatz. |
| 134 | <code>                _id: COUNTER_ID,</code> | Wählt den Zähler dieses einzelnen Chats. |
| 135 | <code>                sequence: { $lt: Number.MAX_SAFE_INTEGER },</code> | Verlangt einen noch nicht ausgeschöpften sicher darstellbaren Zahlenbereich vor dem Erhöhen. |
| 136 | <code>              },</code> | Schließt den Zählerfilter. |
| 137 | <code>              { $inc: { sequence: 1 } },</code> | Erhöht sequence genau um eins für die neue Nachricht. |
| 138 | <code>              {</code> | Öffnet die Optionen des atomaren Zählerupdates. |
| 139 | <code>                session,</code> | Verknüpft die Zähleränderung mit der Nachrichtentransaktion. |
| 140 | <code>                returnDocument: &#x27;after&#x27;,</code> | Verlangt den Zählerstand nach der Erhöhung, also die zu vergebende Sequenz. |
| 141 | <code>                includeResultMetadata: false,</code> | Verlangt direkt das Dokument statt eines umschließenden Ergebnisobjekts. |
| 142 | <code>                maxTimeMS: 5_000,</code> | Begrenzt die serverseitige Zähleroperation auf fünf Sekunden. |
| 143 | <code>              },</code> | Schließt die Zählerupdateoptionen. |
| 144 | <code>            );</code> | Beendet und erwartet findOneAndUpdate. |
| 145 | <code>            if (!counter &#124;&#124; !Number.isSafeInteger(counter.sequence)) {</code> | Verwirft einen fehlenden Zähler oder eine nicht sicher darstellbare neue Sequenz. |
| 146 | <code>              throw new Error(&#x27;Kein gueltiger Nachrichtenzaehler verfuegbar.&#x27;);</code> | Wirft einen technischen Fehler; die Transaktion wird abgebrochen, statt mit kaputter Reihenfolge zu speichern. |
| 147 | <code>            }</code> | Schließt die Gültigkeitsprüfung des Zählerergebnisses. |
| 148 | — | Leerzeile; gliedert den Abschnitt „append(): Duplikaterkennung und atomare Reihenfolge“ optisch und führt keinen Schritt aus. |
| 149 | <code>            const document: MessageDocument = {</code> | Beginnt das interne Nachrichtendokument mit den serverseitigen Metadaten. |
| 150 | <code>              _id: new ObjectId(),</code> | Erzeugt eine neue MongoDB-ObjectId. |
| 151 | <code>              ...incoming,</code> | Kopiert die zuvor streng geprüften verschlüsselten Paketfelder. |
| 152 | <code>              senderId,</code> | Setzt danach den authentifizierten Absender; er stammt nicht aus der Nutzereingabe. |
| 153 | <code>              sequence: counter.sequence,</code> | Verwendet die soeben in derselben Transaktion reservierte Sequenz. |
| 154 | <code>              createdAt: new Date(),</code> | Setzt die serverseitige aktuelle Zeit; ein Transaktionswiederholungsversuch kann sie erneut bestimmen. |
| 155 | <code>            };</code> | Schließt das einzufügende Nachrichtendokument. |
| 156 | <code>            await messages.insertOne(document, { session, maxTimeMS: 5_000 });</code> | Schreibt die Nachricht innerhalb derselben Session mit fünf Sekunden serverseitigem Operationslimit. |
| 157 | <code>            return { message: toMessage(document), created: true };</code> | Liefert das öffentliche Nachrichtenformat mit created:true; die äußere Transaktion muss vor dem HTTP-Erfolg noch committen. |
| 158 | <code>          },</code> | Beendet den Transaktionskörper. |
| 159 | <code>          {</code> | Öffnet die Optionen der gesamten Transaktion. |
| 160 | <code>            readConcern: { level: &#x27;snapshot&#x27; },</code> | Verwendet einen konsistenten Snapshot für Lesezugriffe innerhalb der Transaktion. |
| 161 | <code>            writeConcern: { w: &#x27;majority&#x27;, wtimeoutMS: 5_000 },</code> | Verlangt beim Commit Mehrheitsbestätigung und begrenzt deren Wartezeit. |
| 162 | <code>            readPreference: &#x27;primary&#x27;,</code> | Bindet die Transaktion an den Primary. |
| 163 | <code>            maxCommitTimeMS: 5_000,</code> | Begrenzt den einzelnen Commitvorgang auf fünf Sekunden; Transaktionswiederholungen können die Gesamtdauer verlängern. |
| 164 | <code>          },</code> | Schließt die Transaktionsoptionen. |
| 165 | <code>        ),</code> | Schließt session.withTransaction und gibt dessen Promise aus der Sessionfunktion zurück. |
| 166 | <code>      );</code> | Beendet den gesamten verwalteten Sessionaufruf. |
| 167 | <code>    } catch (error) {</code> | Fängt Fehler des Transaktionsversuchs nach dessen Abbruch ab. |
| 168 | <code>      // Der eindeutige Index entscheidet ueber gleichzeitige Erstversuche.</code> | Erläutert, dass bei konkurrierenden Erstversuchen letztlich der eindeutige Index schützt. |
| 169 | <code>      // Nach Abbruch lesen wir den erfolgreich gespeicherten Eintrag.</code> | Beschreibt das anschließende Lesen des bereits erfolgreich gespeicherten Gewinnerdatensatzes. |
| 170 | <code>      if (error instanceof MongoServerError &amp;&amp; error.code === 11000) {</code> | Erkennt ausschließlich den MongoDB-Duplicate-Key-Fehlercode 11000 als Fall für diese Nachprüfung. |
| 171 | <code>        const winner = await messages.findOne(identity, { maxTimeMS: 5_000 });</code> | Sucht den Gewinner nach derselben Absender-Kennung mit fünf Sekunden Limit. |
| 172 | <code>        if (winner) return repeatedMessage(winner, incoming);</code> | Liefert ihn bei gleichem Paket als Wiederholung; ein abweichendes Paket wird weiterhin zum Konflikt. |
| 173 | <code>      }</code> | Schließt die spezielle Behandlung eines Duplicate-Key-Fehlers. |
| 174 | <code>      throw error;</code> | Reicht alle anderen Fehler oder einen nicht auffindbaren Gewinner an die HTTP-Schicht weiter. |
| 175 | <code>    }</code> | Schließt die Fehlerbehandlung der Transaktion. |
| 176 | <code>  }</code> | Beendet append. |
| 177 | — | Leerzeile; gliedert den Abschnitt „append(): Duplikaterkennung und atomare Reihenfolge“ optisch und führt keinen Schritt aus. |
### listAfter(): geordnete Seite plus Vorschau lesen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 178 | <code>  async listAfter(after: number, limit: number) {</code> | Beginnt die Abfrage einer Seite hinter der zuletzt verarbeiteten Sequenz. |
| 179 | <code>    const { messages } = await this.connect();</code> | Wartet auf die geteilte Verbindung und nutzt nur die messages-Collection. |
| 180 | <code>    const documents = await messages</code> | Beginnt den Aufbau des MongoDB-Abfragecursors. |
| 181 | <code>      .find({ sequence: { $gt: after } }, { maxTimeMS: 5_000 })</code> | Filtert ausschließlich Sequenzen größer als after und setzt fünf Sekunden serverseitiges Abfragelimit. |
| 182 | <code>      .sort({ sequence: 1 })</code> | Sortiert aufsteigend nach sequence; Clients erhalten die gemeinsame Reihenfolge. |
| 183 | <code>      .limit(limit + 1)</code> | Fordert einen Eintrag mehr als die gewünschte Seite an, damit die HTTP-Schicht hasMore bestimmen kann. |
| 184 | <code>      .toArray();</code> | Führt die Abfrage aus und materialisiert die begrenzte Trefferliste als Array. |
| 185 | <code>    return documents.map(toMessage);</code> | Wandelt alle internen Dokumente mit toMessage ins öffentliche JSON-fähige Format um. |
| 186 | <code>  }</code> | Beendet listAfter. |
| 187 | <code>}</code> | Schließt die Klasse MongoMessageStore. |

## Datei: server/package.json

Quelle: [server/package.json](../../server/package.json) · 28 Originalzeilen · SHA-256 (LF-normalisiert): `1bf3e2573142d2bdaf138eea20dde4263fa277c8f4cebd2ee86f6394c6d23d8d`

### Paketkennung, Laufzeit und Paketmanager

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>{</code> | Öffnet das JSON-Objekt mit der Serverpaket-Konfiguration; diese Datei enthält keine Anwendungsgeheimnisse. |
| 2 | <code>  &quot;name&quot;: &quot;@lubo/api&quot;,</code> | Gibt dem Paket den internen Namen @lubo/api. |
| 3 | <code>  &quot;version&quot;: &quot;0.1.0&quot;,</code> | Kennzeichnet den Paketstand als Version 0.1.0; das ist nicht die Version des verschlüsselten Nachrichtenformats. |
| 4 | <code>  &quot;private&quot;: true,</code> | Verhindert versehentliches Veröffentlichen dieses Pakets in einer Paketregistrierung; beeinflusst nicht die Erreichbarkeit der HTTP-API. |
| 5 | <code>  &quot;type&quot;: &quot;module&quot;,</code> | Behandelt JavaScript-Dateien dieses Pakets als ES-Module, passend zu import und export. |
| 6 | <code>  &quot;packageManager&quot;: &quot;pnpm@11.25.0&quot;,</code> | Legt pnpm 11.25.0 als verwendeten Paketmanager fest; das Lockfile hält die konkrete Abhängigkeitsauflösung fest. |
| 7 | <code>  &quot;engines&quot;: {</code> | Öffnet die Anforderung an die ausführende Node-Laufzeit. |
| 8 | <code>    &quot;node&quot;: &quot;22.x&quot;</code> | Verlangt Node.js aus der Hauptversionsreihe 22. |
| 9 | <code>  },</code> | Schließt die Laufzeitanforderungen. |
### Entwicklungsbefehle

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 10 | <code>  &quot;scripts&quot;: {</code> | Öffnet die über pnpm aufrufbaren Skripte. |
| 11 | <code>    &quot;build&quot;: &quot;tsc --noEmit&quot;,</code> | pnpm build prüft die TypeScript-Typen ohne JavaScript-Dateien zu erzeugen; Vercel paketiert später den Anwendungseinstieg. |
| 12 | <code>    &quot;check&quot;: &quot;biome check .&quot;,</code> | pnpm check prüft das Paket mit Biome auf dessen Format- und Codequalitätsregeln. |
| 13 | <code>    &quot;format&quot;: &quot;biome check --write .&quot;,</code> | pnpm format lässt Biome erlaubte Korrekturen tatsächlich in die Dateien schreiben. |
| 14 | <code>    &quot;test&quot;: &quot;tsx --test test/*.test.ts&quot;</code> | pnpm test führt TypeScript-Testdateien über tsx mit Nodes Testläufer aus. |
| 15 | <code>  },</code> | Schließt die Skriptdefinitionen. |
### Laufzeitabhängigkeiten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 16 | <code>  &quot;dependencies&quot;: {</code> | Öffnet die direkt für den Serverbetrieb benötigten Bibliotheken. |
| 17 | <code>    &quot;hono&quot;: &quot;4.13.23&quot;,</code> | Pinnt Hono als HTTP-Router und Middlewarebasis auf die im Projekt gewählte Version. |
| 18 | <code>    &quot;mongodb&quot;: &quot;7.9.1&quot;,</code> | Pinnt den offiziellen MongoDB-Treiber für Pool, Abfragen und Transaktionen. |
| 19 | <code>    &quot;zod&quot;: &quot;4.6.7&quot;</code> | Pinnt Zod für Konfigurations-, Query- und Paketvalidierung. |
| 20 | <code>  },</code> | Schließt die Laufzeitabhängigkeiten. |
### Werkzeuge für Entwicklung und Bereitstellung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 21 | <code>  &quot;devDependencies&quot;: {</code> | Öffnet die beim Entwickeln, Prüfen und Bereitstellen verwendeten Werkzeuge. |
| 22 | <code>    &quot;@biomejs/biome&quot;: &quot;2.6.9&quot;,</code> | Pinnt Biome als Formatierungs- und Prüfwerkzeug. |
| 23 | <code>    &quot;@types/node&quot;: &quot;22.20.7&quot;,</code> | Stellt TypeScript die Typen der verwendeten Node-22-APIs zur Verfügung; dies sind keine Runtime-Implementierungen. |
| 24 | <code>    &quot;tsx&quot;: &quot;4.23.15&quot;,</code> | Pinnt tsx zum direkten Ausführen der TypeScript-Tests. |
| 25 | <code>    &quot;typescript&quot;: &quot;7.0.2&quot;,</code> | Pinnt den TypeScript-Compiler, der unter anderem den build-Befehl ausführt. |
| 26 | <code>    &quot;vercel&quot;: &quot;68.0.0&quot;</code> | Pinnt die Vercel-CLI für den lokalen Serverbetrieb und die Bereitstellungswerkzeuge. |
| 27 | <code>  }</code> | Schließt die Entwicklungsabhängigkeiten. |
| 28 | <code>}</code> | Schließt die Paketkonfiguration. |

## Datei: server/tsconfig.json

Quelle: [server/tsconfig.json](../../server/tsconfig.json) · 16 Originalzeilen · SHA-256 (LF-normalisiert): `6c7f3a9a1f87d8ff14417e1fa6b1486f3b5f7a2a7018c1291996075725acc9ea`

### TypeScript-Prüfung für Server und Tests

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>{</code> | Öffnet die JSON-Konfiguration des TypeScript-Compilers. |
| 2 | <code>  &quot;compilerOptions&quot;: {</code> | Öffnet die eigentlichen Compileroptionen. |
| 3 | <code>    &quot;target&quot;: &quot;ES2022&quot;,</code> | Richtet Sprachannahmen und gegebenenfalls Zielsyntax auf ECMAScript 2022 aus; im Projekt ist die Ausgabe abgeschaltet. |
| 4 | <code>    &quot;module&quot;: &quot;NodeNext&quot;,</code> | Verwendet die NodeNext-Modulregeln, passend zu ES-Modulen und .js-Imports in den TypeScript-Quellen. |
| 5 | <code>    &quot;moduleResolution&quot;: &quot;NodeNext&quot;,</code> | Löst Modulimporte nach den NodeNext-Regeln auf, einschließlich Paketgrenzen und passenden Dateiendungen. |
| 6 | <code>    &quot;strict&quot;: true,</code> | Aktiviert die strengen TypeScript-Prüfungen, unter anderem gegen unbemerkte null-/undefined-Nutzung. |
| 7 | <code>    &quot;noUncheckedIndexedAccess&quot;: true,</code> | Behandelt Indexzugriffe etwa values[0] als möglicherweise undefined; deshalb prüft die GET-Route diesen Wert. |
| 8 | <code>    &quot;exactOptionalPropertyTypes&quot;: true,</code> | Unterscheidet eine fehlende optionale Eigenschaft von einer ausdrücklich auf undefined gesetzten Eigenschaft. |
| 9 | <code>    &quot;verbatimModuleSyntax&quot;: true,</code> | Erhält explizite Modulsyntax und unterscheidet type-Importe von zur Laufzeit benötigten Importen. |
| 10 | <code>    &quot;skipLibCheck&quot;: true,</code> | Überspringt die inhaltliche Typprüfung fremder Deklarationsdateien; die eigenen Anwendungsdateien werden weiter geprüft. |
| 11 | <code>    &quot;noEmit&quot;: true,</code> | Unterbindet das Schreiben kompilierter JavaScript-Dateien; der Compiler dient hier der Prüfung. |
| 12 | <code>    &quot;types&quot;: [&quot;node&quot;],</code> | Bindet die Node-Typumgebung für Buffer, process und NodeJS.ProcessEnv ein. |
| 13 | <code>    &quot;typeRoots&quot;: [&quot;./node_modules/@types&quot;]</code> | Sucht Typdeklarationen ausdrücklich im projektlokalen @types-Ordner; das hilft auch beim separaten Vercel-TypeScript-Schritt. |
| 14 | <code>  },</code> | Schließt die Compileroptionen. |
| 15 | <code>  &quot;include&quot;: [&quot;src/**/*.ts&quot;, &quot;test/**/*.ts&quot;]</code> | Bezieht sowohl Serverquellen als auch Testquellen in denselben Typprüflauf ein. |
| 16 | <code>}</code> | Schließt die TypeScript-Konfiguration. |

## Datei: scripts/configure-chat-api.py

Quelle: [scripts/configure-chat-api.py](../../scripts/configure-chat-api.py) · 161 Originalzeilen · SHA-256 (LF-normalisiert): `e4a8387b897bbd2a2cd48dea63187a6914932cb26d3a40da8fdb9e06cd554b9f`

### Aufruf, Standardbibliothek und feste Formate

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#!/usr/bin/env python3</code> | Shebang für einen direkten Python-3-Aufruf auf passenden Systemen; unter Windows kann python den Skriptpfad erhalten. |
| 2 | <code>&quot;&quot;&quot;Create private LuBo client settings without printing credentials.&quot;&quot;&quot;</code> | Dokumentiert das Ziel, private Clientkonfiguration anzulegen und Zugangsdaten nicht auszudrucken. |
| 3 | — | Leerzeile; gliedert den Abschnitt „Aufruf, Standardbibliothek und feste Formate“ optisch und führt keinen Schritt aus. |
| 4 | <code>import argparse</code> | Importiert die Standardbibliothek für das optionale Kommandozeilenargument --key. |
| 5 | <code>import json</code> | Importiert JSON-Lesen und -Schreiben sowie korrektes Stringescaping für den späteren Header. |
| 6 | <code>from pathlib import Path</code> | Importiert Path für vom aktuellen Arbeitsverzeichnis unabhängige Projektpfade. |
| 7 | <code>import re</code> | Importiert reguläre Ausdrücke für Token-, Schlüssel- und .env-Zeilenprüfung. |
| 8 | <code>import secrets</code> | Importiert kryptografisch geeignete Zufallswerte zur einmaligen Schlüsselgenerierung. |
| 9 | <code>import sys</code> | Importiert sys zur Fehlerausgabe auf stderr und zum Beenden mit Exitcode. |
| 10 | — | Leerzeile; gliedert den Abschnitt „Aufruf, Standardbibliothek und feste Formate“ optisch und führt keinen Schritt aus. |
| 11 | — | Leerzeile; gliedert den Abschnitt „Aufruf, Standardbibliothek und feste Formate“ optisch und führt keinen Schritt aus. |
| 12 | <code>API_URL = &quot;https://lubo-lake.vercel.app&quot;</code> | Legt die in diesem Skript akzeptierte und ausgegebene Produktions-API-Adresse fest; dies ist keine frei wählbare Option. |
| 13 | <code>KEY_ID = &quot;shared-key-v1&quot;</code> | Legt die öffentliche Schlüsselkennung des gemeinsamen AES-GCM-Paketformats fest. |
| 14 | <code>TOKEN_PATTERN = re.compile(r&quot;[A-Za-z0-9_-]{32,256}\Z&quot;)</code> | Kompiliert die vollständige Tokenprüfung mit 32 bis 256 Zeichen aus Buchstaben, Ziffern, Unterstrich und Bindestrich. |
| 15 | <code>KEY_PATTERN = re.compile(r&quot;[0-9a-fA-F]{64}\Z&quot;)</code> | Kompiliert die vollständige Prüfung auf genau 64 Hexzeichen für einen 32-Byte-Nachrichtenschlüssel. |
| 16 | — | Leerzeile; gliedert den Abschnitt „Aufruf, Standardbibliothek und feste Formate“ optisch und führt keinen Schritt aus. |
| 17 | — | Leerzeile; gliedert den Abschnitt „Aufruf, Standardbibliothek und feste Formate“ optisch und führt keinen Schritt aus. |
### Eigener Fehler und Gerätetoken aus .env lesen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 18 | <code>class ConfigurationError(Exception):</code> | Definiert eine eigene Ausnahme für verständlich erklärbare Konfigurationsfehler. |
| 19 | <code>    pass</code> | Lässt die Fehlerklasse ohne zusätzliche Methoden oder Felder vom normalen Exception-Verhalten erben. |
| 20 | — | Leerzeile; gliedert den Abschnitt „Eigener Fehler und Gerätetoken aus .env lesen“ optisch und führt keinen Schritt aus. |
| 21 | — | Leerzeile; gliedert den Abschnitt „Eigener Fehler und Gerätetoken aus .env lesen“ optisch und führt keinen Schritt aus. |
| 22 | <code>def read_device_token(path):</code> | Beginnt das gezielte Lesen des Gerätetokens aus einer angegebenen .env-Datei. |
| 23 | <code>    try:</code> | Öffnet die Fehlerbehandlung für den Dateizugriff. |
| 24 | <code>        lines = path.read_text(encoding=&quot;utf-8-sig&quot;).splitlines()</code> | Liest UTF-8 mit möglicher BOM und teilt den Inhalt in Zeilen; gibt die Inhalte nicht aus. |
| 25 | <code>    except OSError:</code> | Erkennt Betriebssystemfehler wie eine fehlende oder nicht lesbare Datei. |
| 26 | <code>        raise ConfigurationError(&quot;server/.env konnte nicht gelesen werden.&quot;) from None</code> | Ersetzt den internen Dateifehler durch eine allgemeine Konfigurationsmeldung; from None blendet die interne Ausnahmekette aus. |
| 27 | — | Leerzeile; gliedert den Abschnitt „Eigener Fehler und Gerätetoken aus .env lesen“ optisch und führt keinen Schritt aus. |
| 28 | <code>    values = []</code> | Legt eine Liste für alle gefundenen gültig geschriebenen DEVICE_API_TOKEN-Zuweisungen an. |
| 29 | <code>    for line in lines:</code> | Untersucht jede eingelesene .env-Zeile einzeln. |
| 30 | <code>        match = re.fullmatch(</code> | Beginnt den vollständigen Regexvergleich für eine Gerätetoken-Zuweisung. |
| 31 | <code>            r&quot;\s*(?:export\s+)?DEVICE_API_TOKEN\s*=\s*(.*?)\s*&quot;, line</code> | Erlaubt Leerraum und optional export vor DEVICE_API_TOKEN=; erfasst den rechten Wert zur anschließenden Prüfung. |
| 32 | <code>        )</code> | Beendet den vollständigen Vergleich der aktuellen Zeile. |
| 33 | <code>        if match is None:</code> | Erkennt Zeilen ohne passende Gerätetoken-Zuweisung. |
| 34 | <code>            continue</code> | Überspringt solche Zeilen, etwa MongoDB- oder Papa-Einstellungen. |
| 35 | <code>        value = match.group(1)</code> | Entnimmt den erfassten rechten Wert der gefundenen Zuweisung. |
| 36 | <code>        quoted = re.fullmatch(r&quot;([&#x27;\&quot;])([A-Za-z0-9_-]+)\1\s*(?:#.*)?&quot;, value)</code> | Prüft eine in passenden einfachen oder doppelten Anführungszeichen stehende Tokenform mit optionalem Kommentar. |
| 37 | <code>        plain = re.fullmatch(r&quot;([A-Za-z0-9_-]+)(?:\s+#.*)?&quot;, value)</code> | Prüft alternativ einen unzitierten Token; ein Kommentar muss hier mit Leerraum getrennt sein. |
| 38 | <code>        if quoted is not None:</code> | Wählt den erfolgreich erkannten zitierten Fall. |
| 39 | <code>            values.append(quoted.group(2))</code> | Übernimmt dessen Tokeninhalt aus Gruppe 2, ohne Anführungszeichen oder Kommentar. |
| 40 | <code>        elif plain is not None:</code> | Wählt andernfalls den erfolgreich erkannten unzitierten Fall. |
| 41 | <code>            values.append(plain.group(1))</code> | Übernimmt dessen eigentlichen Token aus Gruppe 1. |
| 42 | <code>        else:</code> | Öffnet den Fehlerfall einer erkannten Zuweisung mit ungültiger Wertschreibweise. |
| 43 | <code>            raise ConfigurationError(&quot;DEVICE_API_TOKEN hat ein ungueltiges Format.&quot;)</code> | Bricht ab, statt eine missverständliche oder kaputte Tokenzuweisung zu übernehmen. |
| 44 | — | Leerzeile; gliedert den Abschnitt „Eigener Fehler und Gerätetoken aus .env lesen“ optisch und führt keinen Schritt aus. |
| 45 | <code>    if len(values) != 1 or TOKEN_PATTERN.fullmatch(values[0]) is None:</code> | Verlangt genau einen Treffer und ein gültiges Tokenformat; Kurzschlussauswertung verhindert den Indexzugriff bei leerer Liste. |
| 46 | <code>        raise ConfigurationError(</code> | Beginnt die Ausnahme für fehlende, doppelte, zu kurze oder anderweitig ungültige Gerätetokens. |
| 47 | <code>            &quot;server/.env muss genau einen gueltigen DEVICE_API_TOKEN enthalten.&quot;</code> | Erklärt, dass .env genau einen gültigen DEVICE_API_TOKEN enthalten muss. |
| 48 | <code>        )</code> | Schließt diese verständliche Konfigurationsausnahme. |
| 49 | <code>    return values[0]</code> | Liefert den einzigen geprüften Token an die aufrufende Konfigurationserstellung zurück. |
| 50 | — | Leerzeile; gliedert den Abschnitt „Eigener Fehler und Gerätetoken aus .env lesen“ optisch und führt keinen Schritt aus. |
| 51 | — | Leerzeile; gliedert den Abschnitt „Eigener Fehler und Gerätetoken aus .env lesen“ optisch und führt keinen Schritt aus. |
### load_settings(): vorhandene Einstellungen erhalten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 52 | <code>def load_settings(path):</code> | Beginnt die Prüfung einer bereits vorhandenen lokalen JSON-Konfiguration. |
| 53 | <code>    try:</code> | Öffnet das Abfangen von Datei-, Unicode- und JSON-Lesefehlern. |
| 54 | <code>        settings = json.loads(path.read_text(encoding=&quot;utf-8-sig&quot;))</code> | Liest und parst die gesamte vorhandene Einstellungsdatei mit möglicher UTF-8-BOM. |
| 55 | <code>    except (OSError, UnicodeError, json.JSONDecodeError):</code> | Erkennt fehlende Lesbarkeit, kaputte Zeichenkodierung oder ungültiges JSON. |
| 56 | <code>        raise ConfigurationError(</code> | Beginnt die verständliche Ausnahme für eine unlesbare bestehende Konfiguration. |
| 57 | <code>            &quot;Bestehende lokale Einstellungen sind nicht lesbar; nichts wurde ersetzt.&quot;</code> | Beschreibt ausdrücklich, dass vorhandene Einstellungen nicht ersetzt werden. |
| 58 | <code>        ) from None</code> | Unterdrückt interne Ausnahmedetails, damit keine privaten Dateiinhalte in der Standardfehlermeldung erscheinen. |
| 59 | <code>    if not isinstance(settings, dict):</code> | Verlangt ein JSON-Objekt statt einer Liste, Zahl oder Zeichenfolge. |
| 60 | <code>        raise ConfigurationError(&quot;Bestehende lokale Einstellungen sind ungueltig.&quot;)</code> | Bricht bei einem falschen JSON-Grundtyp ab. |
| 61 | <code>    if (</code> | Beginnt die gemeinsame Ungültigkeitsbedingung der vorhandenen Einstellungsfelder. |
| 62 | <code>        settings.get(&quot;apiUrl&quot;) != API_URL</code> | Verwirft eine API-Adresse, die nicht exakt der festgelegten Produktionsadresse entspricht. |
| 63 | <code>        or settings.get(&quot;keyId&quot;) != KEY_ID</code> | Verwirft eine abweichende oder fehlende Schlüsselkennung. |
| 64 | <code>        or not isinstance(settings.get(&quot;deviceToken&quot;), str)</code> | Prüft zuerst, dass deviceToken überhaupt ein String ist. |
| 65 | <code>        or TOKEN_PATTERN.fullmatch(settings[&quot;deviceToken&quot;]) is None</code> | Prüft dessen komplettes Format; durch den vorherigen Typcheck wird fullmatch nicht mit einem falschen Typ aufgerufen. |
| 66 | <code>        or not isinstance(settings.get(&quot;messageKeyHex&quot;), str)</code> | Prüft zuerst den Stringtyp des gespeicherten Nachrichtenschlüssels. |
| 67 | <code>        or KEY_PATTERN.fullmatch(settings[&quot;messageKeyHex&quot;]) is None</code> | Verlangt anschließend dessen 64 Hexzeichen; der Schlüssel wird weder ausgegeben noch neu erzeugt. |
| 68 | <code>    ):</code> | Öffnet den Fehlerzweig, sobald eine der vorherigen Bedingungen zutrifft. |
| 69 | <code>        raise ConfigurationError(</code> | Beginnt die Ausnahme für inhaltlich ungültige bestehende Einstellungen. |
| 70 | <code>            &quot;Bestehende lokale Einstellungen sind ungueltig; nichts wurde ersetzt.&quot;</code> | Meldet den Fehler ohne private Werte und kündigt keinen automatischen Austausch an. |
| 71 | <code>        )</code> | Schließt die Ausnahme der Einstellungsvalidierung. |
| 72 | <code>    return settings</code> | Liefert bei gültiger Konfiguration genau die vorhandenen Einstellungen zurück. |
| 73 | — | Leerzeile; gliedert den Abschnitt „load_settings(): vorhandene Einstellungen erhalten“ optisch und führt keinen Schritt aus. |
| 74 | — | Leerzeile; gliedert den Abschnitt „load_settings(): vorhandene Einstellungen erhalten“ optisch und führt keinen Schritt aus. |
### render_header(): private C++-Makros erzeugen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 75 | <code>def render_header(settings):</code> | Beginnt die Erzeugung des privaten C++-Headertextes aus geprüften Einstellungen. |
| 76 | <code>    def quoted(name):</code> | Definiert eine lokale Hilfsfunktion zum sicheren Zitieren eines Einstellungsstrings. |
| 77 | <code>        return json.dumps(settings[name], ensure_ascii=True)</code> | Verwendet JSON-Stringescaping samt ASCII-Ausgabe, sodass die geprüften Werte als zitierte C++-Makrostrings passen. |
| 78 | — | Leerzeile; gliedert den Abschnitt „render_header(): private C++-Makros erzeugen“ optisch und führt keinen Schritt aus. |
| 79 | <code>    return (</code> | Beginnt den durch aneinandergrenzende Stringliterale zusammengesetzten Headertext. |
| 80 | <code>        &quot;#pragma once\n\n&quot;</code> | Fügt den Headerguard pragma once und eine trennende Leerzeile ein. |
| 81 | <code>        &quot;// Private lokale API-Zugaenge. Diese Datei nicht weitergeben.\n&quot;</code> | Fügt den Hinweis ein, dass der erzeugte Header private Zugangsdaten enthält. |
| 82 | <code>        f&quot;#define LUBO_API_URL {quoted(&#x27;apiUrl&#x27;)}\n&quot;</code> | Erzeugt das Makro LUBO_API_URL aus der geprüften API-Adresse. |
| 83 | <code>        f&quot;#define LUBO_DEVICE_API_TOKEN {quoted(&#x27;deviceToken&#x27;)}\n&quot;</code> | Erzeugt das Makro LUBO_DEVICE_API_TOKEN aus dem privaten Gerätetoken. |
| 84 | <code>        f&quot;#define LUBO_MESSAGE_KEY_HEX {quoted(&#x27;messageKeyHex&#x27;)}\n&quot;</code> | Erzeugt das Makro LUBO_MESSAGE_KEY_HEX aus dem gemeinsamen Nachrichtenschlüssel. |
| 85 | <code>    )</code> | Beendet die Rückgabe des vollständigen Headertexts. |
| 86 | — | Leerzeile; gliedert den Abschnitt „render_header(): private C++-Makros erzeugen“ optisch und führt keinen Schritt aus. |
| 87 | — | Leerzeile; gliedert den Abschnitt „render_header(): private C++-Makros erzeugen“ optisch und führt keinen Schritt aus. |
### configure(): Zustand prüfen und Dateien exklusiv anlegen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 88 | <code>def configure(root, requested_key):</code> | Beginnt die eigentliche Erstellung oder Prüfung der beiden lokalen Konfigurationsdateien. |
| 89 | <code>    settings_path = root / &quot;data&quot; / &quot;chat-api.json&quot;</code> | Bestimmt den Zielpfad data/chat-api.json relativ zur Projektwurzel. |
| 90 | <code>    header_path = root / &quot;include&quot; / &quot;chat_api_local.h&quot;</code> | Bestimmt den Zielpfad include/chat_api_local.h für den Firmware-Build. |
| 91 | <code>    if requested_key is not None and KEY_PATTERN.fullmatch(requested_key) is None:</code> | Prüft einen explizit mit --key verlangten Schlüssel schon vor jeder Dateiveränderung. |
| 92 | <code>        raise ConfigurationError(&quot;--key muss genau 64 Hexzeichen enthalten.&quot;)</code> | Bricht bei falscher Schlüsselform mit einer klaren Formatmeldung ab. |
| 93 | — | Leerzeile; gliedert den Abschnitt „configure(): Zustand prüfen und Dateien exklusiv anlegen“ optisch und führt keinen Schritt aus. |
| 94 | <code>    existing = settings_path.exists()</code> | Merkt, ob die JSON-Konfiguration bereits existiert. |
| 95 | <code>    if existing:</code> | Öffnet den Wiederverwendungszweig für vorhandene Einstellungen. |
| 96 | <code>        settings = load_settings(settings_path)</code> | Lädt und validiert die vorhandene Konfiguration, statt neue Werte zu erfinden. |
| 97 | <code>        if (</code> | Beginnt die Prüfung, ob --key dem vorhandenen Schlüssel widerspricht. |
| 98 | <code>            requested_key is not None</code> | Berücksichtigt den Vergleich nur, wenn der Nutzer tatsächlich --key angegeben hat. |
| 99 | <code>            and requested_key.lower() != settings[&quot;messageKeyHex&quot;].lower()</code> | Vergleicht die Hexstrings ohne Unterschied der Groß-/Kleinschreibung; ein anderer Schlüssel wird nicht überschrieben. |
| 100 | <code>        ):</code> | Öffnet den Fehlerzweig bei einem abweichenden ausdrücklich angeforderten Schlüssel. |
| 101 | <code>            raise ConfigurationError(</code> | Beginnt die entsprechende Konfigurationsausnahme. |
| 102 | <code>                &quot;Der vorhandene Nachrichtenschluessel bleibt erhalten. &quot;</code> | Erläutert im ersten Stringteil, dass der vorhandene Nachrichtenschlüssel erhalten bleibt. |
| 103 | <code>                &quot;--key stimmt nicht mit ihm ueberein.&quot;</code> | Ergänzt die Ursache: --key stimmt nicht mit ihm überein; benachbarte Strings werden zusammengefügt. |
| 104 | <code>            )</code> | Schließt die Ausnahme des Schlüsselkonflikts. |
| 105 | <code>    else:</code> | Öffnet den Zweig der erstmaligen Einrichtung ohne vorhandene JSON-Datei. |
| 106 | <code>        settings = {</code> | Beginnt das neue Einstellungsobjekt. |
| 107 | <code>            &quot;apiUrl&quot;: API_URL,</code> | Trägt die festgelegte Produktionsadresse ein. |
| 108 | <code>            &quot;deviceToken&quot;: read_device_token(root / &quot;server&quot; / &quot;.env&quot;),</code> | Liest ausschließlich bei Erstkonfiguration das Gerätetoken aus server/.env. |
| 109 | <code>            &quot;messageKeyHex&quot;: (</code> | Beginnt die Auswahl des gemeinsamen Nachrichtenschlüssels. |
| 110 | <code>                requested_key.lower() if requested_key is not None else secrets.token_hex(32)</code> | Übernimmt den geprüften Wunschschlüssel in Kleinbuchstaben oder erzeugt 32 Zufallsbytes als 64 Hexzeichen. |
| 111 | <code>            ),</code> | Schließt die bedingte Schlüsselauswahl. |
| 112 | <code>            &quot;keyId&quot;: KEY_ID,</code> | Trägt die öffentliche Schlüsselkennung ein. |
| 113 | <code>        }</code> | Schließt das neue Einstellungsobjekt. |
| 114 | — | Leerzeile; gliedert den Abschnitt „configure(): Zustand prüfen und Dateien exklusiv anlegen“ optisch und führt keinen Schritt aus. |
| 115 | <code>    header = render_header(settings)</code> | Erzeugt den erwarteten Headertext aus neuen oder wiederverwendeten Einstellungen. |
| 116 | <code>    if header_path.exists():</code> | Prüft, ob der private Build-Header bereits existiert. |
| 117 | <code>        if header_path.read_text(encoding=&quot;ascii&quot;) != header:</code> | Liest einen vorhandenen Header als ASCII und vergleicht ihn exakt mit dem erwarteten Inhalt. |
| 118 | <code>            raise ConfigurationError(</code> | Beginnt die Ausnahme für einen widersprüchlichen vorhandenen Header. |
| 119 | <code>                &quot;Der vorhandene lokale Header weicht ab; nichts wurde ersetzt.&quot;</code> | Beschreibt die Abweichung ohne den Inhalt zu drucken und ohne den Header zu ersetzen. |
| 120 | <code>            )</code> | Schließt die Header-Konfliktausnahme. |
| 121 | <code>    else:</code> | Öffnet den Fall eines noch fehlenden Headers. |
| 122 | <code>        # Exclusive creation also protects files created by another process.</code> | Dokumentiert den später verwendeten exklusiven Dateimodus als Schutz vor konkurrierendem Überschreiben. |
| 123 | <code>        # A partial run keeps its settings so a retry reuses the same key.</code> | Dokumentiert, weshalb die JSON-Datei zuerst erhalten bleibt: Nach Teilfehlern verwendet ein erneuter Lauf denselben Schlüssel. |
| 124 | <code>        header_path.parent.mkdir(parents=True, exist_ok=True)</code> | Legt den include-Elternordner bei Bedarf an; vorhandene Ordner sind erlaubt. |
| 125 | — | Leerzeile; gliedert den Abschnitt „configure(): Zustand prüfen und Dateien exklusiv anlegen“ optisch und führt keinen Schritt aus. |
| 126 | <code>    if not existing:</code> | Öffnet die Dateierstellung nur für eine tatsächlich neue JSON-Konfiguration. |
| 127 | <code>        settings_path.parent.mkdir(parents=True, exist_ok=True)</code> | Legt den data-Elternordner bei Bedarf an. |
| 128 | <code>        with settings_path.open(&quot;x&quot;, encoding=&quot;utf-8&quot;, newline=&quot;\n&quot;) as output:</code> | Öffnet die JSON-Datei exklusiv mit x; existiert sie inzwischen, schlägt der Zugriff fehl statt zu überschreiben. |
| 129 | <code>            json.dump(settings, output, ensure_ascii=True, indent=2)</code> | Schreibt alle Einstellungen mit ASCII-escaping und lesbarer Zweier-Einrückung in die private Datei. |
| 130 | <code>            output.write(&quot;\n&quot;)</code> | Fügt der JSON-Datei einen abschließenden Zeilenumbruch hinzu. |
| 131 | <code>    if not header_path.exists():</code> | Prüft erneut, ob der private Header noch fehlt. |
| 132 | <code>        with header_path.open(&quot;x&quot;, encoding=&quot;ascii&quot;, newline=&quot;\n&quot;) as output:</code> | Öffnet den Header ebenfalls exklusiv mit ASCII-Kodierung und LF-Zeilenumbrüchen. |
| 133 | <code>            output.write(header)</code> | Schreibt den zuvor erzeugten Headertext; der with-Block schließt die Datei auch bei Fehlern. |
| 134 | — | Leerzeile; gliedert den Abschnitt „configure(): Zustand prüfen und Dateien exklusiv anlegen“ optisch und führt keinen Schritt aus. |
| 135 | <code>    print(&quot;Lokale API-Konfiguration erfolgreich eingerichtet.&quot;)</code> | Gibt nur die erfolgreiche Einrichtung bekannt, keine Zugangswerte. |
| 136 | <code>    print(settings_path)</code> | Gibt den Pfad der lokalen JSON-Konfiguration aus. |
| 137 | <code>    print(header_path)</code> | Gibt den Pfad des privaten Build-Headers aus. |
| 138 | — | Leerzeile; gliedert den Abschnitt „configure(): Zustand prüfen und Dateien exklusiv anlegen“ optisch und führt keinen Schritt aus. |
| 139 | — | Leerzeile; gliedert den Abschnitt „configure(): Zustand prüfen und Dateien exklusiv anlegen“ optisch und führt keinen Schritt aus. |
### main(): Argumente, Projektpfad und Fehlerausgabe

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 140 | <code>def main():</code> | Beginnt den Kommandozeileneinstieg mit einem späteren numerischen Exitcode. |
| 141 | <code>    parser = argparse.ArgumentParser(description=__doc__)</code> | Erzeugt den Argumentparser mit dem Modul-Docstring als Hilfebeschreibung. |
| 142 | <code>    parser.add_argument(</code> | Beginnt die Definition des optionalen Schlüsselarguments. |
| 143 | <code>        &quot;--key&quot;, help=&quot;Vorhandenen gemeinsamen Nachrichtenschluessel (64 Hexzeichen) verwenden.&quot;</code> | Bietet --key zur einmaligen Übernahme eines bestehenden gemeinsamen Nachrichtenschlüssels an. |
| 144 | <code>    )</code> | Schließt diese Argumentdefinition. |
| 145 | <code>    args = parser.parse_args()</code> | Verarbeitet die tatsächlich übergebenen Kommandozeilenargumente. |
| 146 | <code>    try:</code> | Beginnt das Abfangen verständlicher Konfigurations- und Dateifehler. |
| 147 | <code>        configure(Path(__file__).resolve().parents[1], args.key)</code> | Ermittelt die Projektwurzel aus dem Skriptpfad und ruft configure mit dem optionalen Schlüssel auf. |
| 148 | <code>    except ConfigurationError as error:</code> | Fängt selbst definierte Konfigurationsfehler ab. |
| 149 | <code>        print(f&quot;Fehler: {error}&quot;, file=sys.stderr)</code> | Gibt deren kontrollierte Fehlermeldung auf stderr aus; Werte wie Tokens sind nicht Bestandteil dieser Meldungen. |
| 150 | <code>        return 1</code> | Beendet diesen Fehlerfall mit Exitcode 1. |
| 151 | <code>    except (OSError, UnicodeError):</code> | Fängt zusätzlich Dateisystem- und Unicodefehler ab, die nicht in ConfigurationError übersetzt wurden. |
| 152 | <code>        print(</code> | Beginnt die allgemeine, keine internen Details enthaltende Fehlermeldung. |
| 153 | <code>            &quot;Fehler: Lokale Konfiguration konnte nicht gelesen oder geschrieben werden.&quot;,</code> | Beschreibt den gescheiterten Lese- oder Schreibzugriff auf lokale Einstellungen. |
| 154 | <code>            file=sys.stderr,</code> | Lenkt auch diese Meldung auf stderr statt auf normale Erfolgs-Ausgabe. |
| 155 | <code>        )</code> | Schließt die allgemeine Fehlerausgabe. |
| 156 | <code>        return 1</code> | Liefert für diesen Dateifehler ebenfalls Exitcode 1. |
| 157 | <code>    return 0</code> | Liefert bei komplett erfolgreichem Ablauf Exitcode 0. |
| 158 | — | Leerzeile; gliedert den Abschnitt „main(): Argumente, Projektpfad und Fehlerausgabe“ optisch und führt keinen Schritt aus. |
| 159 | — | Leerzeile; gliedert den Abschnitt „main(): Argumente, Projektpfad und Fehlerausgabe“ optisch und führt keinen Schritt aus. |
| 160 | <code>if __name__ == &quot;__main__&quot;:</code> | Startet das Programm nur bei direktem Skriptaufruf; ein Import führt main nicht automatisch aus. |
| 161 | <code>    raise SystemExit(main())</code> | Führt main aus und übergibt dessen Rückgabewert als Prozess-Exitcode. |

## Stärken mit konkreten Fundstellen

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
