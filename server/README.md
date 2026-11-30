# Lubo Nachrichten-API

Der Server speichert verschlüsselte Nachrichten und liefert neue Nachrichten seit einem gespeicherten Cursor. Er verwendet Hono, TypeScript, Zod und den offiziellen MongoDB-Treiber. Luisa und Papa teilen sich genau einen privaten Chat; beide sehen den gemeinsamen Verlauf einschließlich ihrer eigenen Nachrichten.

Einziger Anwendungseinstieg ist `src/app.ts`: Die Datei erstellt und exportiert die Hono-Anwendung direkt, wie von Vercel vorgesehen. Lokal und auf Vercel wird derselbe Einstieg verwendet. [Quelle: Hono auf Vercel](https://vercel.com/docs/frameworks/backend/hono#exporting-the-hono-application).

Produktionsadresse: [https://lubo-lake.vercel.app](https://lubo-lake.vercel.app).

## Kleine Testseite

Unter [https://lubo-lake.vercel.app/index.html](https://lubo-lake.vercel.app/index.html) liegt eine einfache HTML-Seite zum Senden und Abrufen. Die Dateien in `public/` werden von Vercel statisch ausgeliefert; die beiden Nachrichtenendpunkte bleiben unverändert.

1. Den Wert von `PAPA_API_TOKEN` und einen gemeinsamen Nachrichtenschlüssel eingeben. Mit **Schlüssel erzeugen** lässt sich ein neuer Schlüssel anlegen; mit **Schlüssel kopieren** für den zweiten Tab übernehmen und separat aufbewahren.
2. **Verbinden und laden** wählen, eine Nachricht schreiben und **Senden** drücken.
3. Im zweiten Tab `DEVICE_API_TOKEN` und denselben Nachrichtenschlüssel verwenden. **Neue Nachrichten abrufen** lädt den jeweils neuen Verlauf.

Die Seite verschlüsselt mit der Web-Crypto-API im Browser (AES-256-GCM, zufällige 12-Byte-Nonce, 16-Byte-Tag). Der Nachrichtenschlüssel wird nicht an die API gesendet. Token und Schlüssel werden nicht dauerhaft im Browser gespeichert und müssen nach einem Neuladen erneut eingegeben werden. Eine nicht entschlüsselbare Nachricht wird entsprechend gekennzeichnet. Bei einem unklaren Sendeergebnis wiederholt **Senden** dasselbe Paket mit derselben Kennung, solange Text und Zugang nicht verändert wurden.

## Lokal starten

Voraussetzungen: Node.js 22 ab 22.16, pnpm 11.25 und eine MongoDB-Atlas-Datenbank oder ein lokales MongoDB-Replica-Set. Node.js 22 ist auch für Vercel und die automatischen Prüfungen festgelegt. Transaktionen benötigen ein Replica-Set; ein allein gestarteter MongoDB-Standalone-Server genügt nicht.

Die Befehle werden im Ordner `server` ausgeführt:

```powershell
pnpm install --frozen-lockfile
Copy-Item .env.example .env
node -e "console.log(require('node:crypto').randomBytes(32).toString('hex'))"
```

Führe den letzten Befehl zweimal aus und trage zwei unterschiedliche Werte in die lokale `.env` ein:

| Variable | Bedeutung |
| --- | --- |
| `DEVICE_API_TOKEN` | Geheimen API-Zugang für Luisas Gerät festlegen. |
| `PAPA_API_TOKEN` | Separaten geheimen API-Zugang für Papa festlegen. |
| `MONGODB_URI` | Verbindung zur Atlas-Datenbank einschließlich Datenbankbenutzer. |
| `MONGODB_DB` | Datenbankname; Standardwert `lubo`. |

Die Tokens müssen verschieden sein und jeweils 32 bis 256 Zeichen aus Buchstaben, Ziffern, `_` oder `-` enthalten. Echte `.env`-Dateien und Zugangsdaten gehören nicht ins Repository.

In Atlas müssen ein Datenbankbenutzer mit den nötigen Lese-/Schreib- und Indexrechten sowie der Netzwerkzugang für den lokalen PC beziehungsweise den späteren Server eingerichtet sein. Der Benutzer benötigt keine Atlas-Verwaltungsrechte.

```powershell
pnpm exec vercel dev --local
```

Die im Projekt festgelegte Vercel-CLI startet dieselbe Hono-Anwendung wie das Deployment unter `http://localhost:3000`, ohne Anmeldung und ohne ein weiteres Vercel-Projekt anzulegen. Die lokalen Variablen stehen in `.env`. Ein anderer Port lässt sich mit `pnpm exec vercel dev --local --listen 3001` wählen. [Quelle: Vercel lokal starten](https://vercel.com/docs/cli/dev#local).

Unter Windows benötigt die Vercel-CLI beim Installieren ihrer Builder die Berechtigung, symbolische Verknüpfungen anzulegen. `EPERM ... symlink` an dieser Stelle verhindert den lokalen Start bereits vor dem Laden der Anwendung. Das betrifft die lokale Windows-Umgebung; die API benötigt keine Administratorrechte. Die Windows-Einstellungen für Entwickler sind bei [Microsoft](https://learn.microsoft.com/en-us/windows/advanced-settings/developer-mode) beschrieben.

Im Internet wird die API ausschließlich über HTTPS verwendet. Eine fehlende oder ungültige Konfiguration sperrt die Nachrichtenendpunkte mit `503 SERVER_NOT_CONFIGURED`; der Server ersetzt MongoDB nicht durch einen flüchtigen Speicher.

## Authentifizierung

Beide Endpunkte verlangen `Authorization: Bearer <API_TOKEN>`. Der Server ordnet das Gerätetoken dem Absender `luisa` und Papas Token dem Absender `papa` zu. Der Client übermittelt keinen frei wählbaren Absender.

Das API-Token erlaubt den Zugriff auf den Chat. Der gemeinsame Nachrichtenschlüssel erlaubt das Entschlüsseln der Inhalte und bleibt ausschließlich auf dem ESP beziehungsweise lokal in Papas künftigem Client. Der Nachrichtenschlüssel wird weder an diesen Server gesendet noch als Server-Umgebungsvariable eingerichtet.

## Nachricht senden: `POST /api/v1/messages`

Der Client verschlüsselt den Text vor der Anfrage und sendet ein JSON-Paket mit `Content-Type: application/json`:

```json
{
  "encryptionVersion": 1,
  "clientMessageId": "ce3dbce0-845e-4d4b-b6ac-6daf63c0530d",
  "keyId": "shared-key-v1",
  "nonce": "AAECAwQFBgcICQoL",
  "ciphertext": "AQID",
  "tag": "AAECAwQFBgcICQoLDA0ODw=="
}
```

Dieses Beispiel zeigt das Datenformat mit Testbytes; es ist keine echte entschlüsselbare Nachricht und enthält keinen Schlüssel.

| Feld | Vorgabe |
| --- | --- |
| `encryptionVersion` | Fest `1`, vorgesehen für AES-256-GCM-Pakete. |
| `clientMessageId` | UUID in Kleinbuchstaben; vor dem ersten Sendeversuch erzeugen und bei Wiederholung unverändert beibehalten. Großbuchstaben werden abgewiesen, damit der Server keine möglicherweise authentifizierten Zusatzdaten verändert. |
| `keyId` | Öffentliche Schlüsselkennung, 1 bis 64 Zeichen aus Buchstaben, Ziffern, `.`, `_` oder `-`. |
| `nonce` | Kanonisches Base64 für genau 12 Bytes. |
| `ciphertext` | Kanonisches Base64 für 1 bis 4096 verschlüsselte Bytes. |
| `tag` | Kanonisches Base64 für genau 16 Bytes GCM-Prüftag. |

Kanonisches Base64 bedeutet hier die normale Base64-Schreibweise mit erforderlichen `=`-Zeichen, ohne Leerraum oder Zeilenumbrüche. Zusätzliche Felder wie `senderId`, `text` oder `key` werden abgewiesen. Die gesamte Anfrage darf höchstens 8192 Bytes enthalten.

Der Server prüft Struktur und Größen des Pakets. Ob ein Paket mit dem richtigen Nachrichtenschlüssel erzeugt wurde, kann ausschließlich der empfangende Client anhand des GCM-Prüftags feststellen. Die sichere Nonce-Erzeugung sowie Ver- und Entschlüsselung gehören in den Client. Ein erneut gesendetes Paket bleibt bytegleich; dafür wird nicht erneut mit derselben Nonce verschlüsselt.

Eine neue Nachricht ergibt `201` und folgende Antwortstruktur:

```json
{
  "message": {
    "id": "507f1f77bcf86cd799439011",
    "senderId": "papa",
    "sequence": 1,
    "createdAt": "2026-11-30T12:00:00.000Z",
    "encryptionVersion": 1,
    "clientMessageId": "ce3dbce0-845e-4d4b-b6ac-6daf63c0530d",
    "keyId": "shared-key-v1",
    "nonce": "AAECAwQFBgcICQoL",
    "ciphertext": "AQID",
    "tag": "AAECAwQFBgcICQoLDA0ODw=="
  }
}
```

Bei identischer Wiederholung derselben `clientMessageId` desselben Absenders liefert der Server die bereits gespeicherte Nachricht mit `200`. Wird dieselbe Kennung mit einem veränderten Paket verwendet, antwortet er mit `409`. Luisas und Papas Kennungsräume sind getrennt. Der serverseitige Zeitpunkt ist in UTC; `sequence` bestimmt die Reihenfolge.

## Neue Nachrichten abrufen: `GET /api/v1/messages?after=0&limit=20`

`after` ist die zuletzt erfolgreich verarbeitete Sequenznummer, anfangs `0`. `limit` ist optional und liegt zwischen 1 und 50; Standardwert `20`. Der Server liefert ausschließlich Nachrichten mit einer größeren Sequenznummer, aufsteigend geordnet.

```json
{
  "hasNewMessages": true,
  "messages": ["Hier stehen die vollständigen Nachrichtenobjekte wie oben."],
  "nextCursor": 20,
  "hasMore": true
}
```

`hasNewMessages` bedeutet, dass die Antwort mindestens eine Nachricht enthält. `nextCursor` entspricht der letzten tatsächlich gelieferten Nachricht. Solange `hasMore` wahr ist, lädt der Client die nächste Seite mit diesem Cursor. Erst nach erfolgreicher lokaler Verarbeitung und Sicherung merkt er sich den neuen Cursor dauerhaft.

Ohne neue Nachrichten lautet die Antwort beispielsweise:

```json
{
  "hasNewMessages": false,
  "messages": [],
  "nextCursor": 20,
  "hasMore": false
}
```

Der Cursor bleibt dann unverändert. Mehrfach angegebene, unbekannte oder ungültige Parameter werden mit `400` abgewiesen. Die API markiert durch einen Abruf keine Nachrichten als gelesen und löscht keine Einträge. Eigene Nachrichten sind ebenfalls Teil des Verlaufs.

## Mit PowerShell prüfen

Nach dem Start kannst du zunächst mit Papas Zugang nach neuen Nachrichten fragen:

```powershell
$papaToken = Read-Host 'PAPA_API_TOKEN aus deiner lokalen .env'
$headers = @{ Authorization = "Bearer $papaToken" }
Invoke-RestMethod 'http://localhost:3000/api/v1/messages?after=0&limit=20' -Headers $headers
```

Ein bereits vom Client erzeugtes verschlüsseltes Paket lässt sich aus einer lokalen JSON-Datei senden:

```powershell
Invoke-RestMethod 'http://localhost:3000/api/v1/messages' -Method Post -Headers $headers -ContentType 'application/json' -Body (Get-Content -Raw -Encoding utf8 .\message.json)
```

## Fehler und Speicherung

| Status | Bedeutung |
| --- | --- |
| `400` | Ungültige Parameter, JSON oder Paketstruktur. |
| `401` | Fehlendes oder ungültiges API-Token. |
| `404` | Unbekannter Endpunkt. |
| `409` | Dieselbe Nachrichtenkennung wurde mit einem anderen Paket benutzt. |
| `413` | Anfrage überschreitet 8192 Bytes. |
| `503` | Unvollständige Serverkonfiguration oder vorübergehend nicht verfügbare Datenbank. |

Fehlerantworten enthalten `error.code` und `error.message`, aber keine Verbindungsdaten oder internen Datenbankfehler. Antworten werden mit `Cache-Control: no-store` ausgeliefert.

Die Collections `messages` und `counters` liegen in MongoDB. Beim ersten Zugriff werden ein eindeutiger Index auf `(senderId, clientMessageId)` und ein eindeutiger Sequenzindex angelegt. Sequenzzähler und Nachricht werden innerhalb einer Transaktion gemeinsam gespeichert. Damit wird keine spätere Sequenz sichtbar, während eine frühere Nachricht noch ungespeichert ist. Der Treiber wiederholt vorübergehend kollidierende Transaktionen; ein eindeutiger Index sichert zusätzlich die Duplikaterkennung. [Quelle: MongoDB-Transaktionen](https://www.mongodb.com/docs/drivers/node/current/crud/transactions/).

Die API verwendet pro laufender Instanz einen wiederverwendeten Pool mit höchstens fünf Nutzverbindungen. Serverauswahl, Verbindungsaufbau und Poolwarteschlange sind jeweils auf fünf Sekunden begrenzt, Socket-Inaktivität auf zehn Sekunden. Datenbankoperationen erhalten serverseitig fünf Sekunden `maxTimeMS`, der Indexaufbau zehn Sekunden; der Transaktions-Commit hat fünf Sekunden `maxCommitTimeMS`. Der Treiber kann vorübergehend kollidierende Transaktionen innerhalb seines eigenen Wiederholungsbudgets von 120 Sekunden erneut versuchen. Diese Werte ergeben deshalb kein Zehn-Sekunden-Gesamtlimit für eine HTTP-Anfrage. Teilnehmerkennung, Zeitpunkt, Reihenfolge, Schlüsselkennung und Paketgröße sind Metadaten, die der Server weiterhin sieht. Nachrichtentexte und der geheime Nachrichtenschlüssel liegen dort nicht vor. [Quelle: MongoDB-Verbindungspools](https://www.mongodb.com/docs/drivers/node/current/connect/connection-options/connection-pools/).

## Prüfen und bereitstellen

```powershell
pnpm check
pnpm test
pnpm build
```

Die HTTP-Tests prüfen den tatsächlichen Anwendungsexport sowie Berechtigungen, Validierung, Cursor, Pagination und Wiederholungen. Ein Test verschlüsselt einen Text mit AES-256-GCM, sendet und empfängt das Paket über die beiden Routen und entschlüsselt es wieder auf Clientseite. Dafür verwenden die Tests einen ausdrücklich eingespritzten Testspeicher. Er ist kein Ersatzspeicher der laufenden Anwendung. Für einen echten Atlas-Integrationslauf werden passende Zugangsdaten benötigt.

`pnpm build` prüft TypeScript vollständig, ohne einen zweiten Anwendungseinstieg oder einen separaten `dist`-Server zu erzeugen. Vercel übernimmt anschließend die Übersetzung und Paketierung für seine Laufzeit.

In Vercel gelten diese Einstellungen:

| Einstellung | Wert |
| --- | --- |
| Root Directory | `server` |
| Framework Preset | `Hono` |
| Install Command | `pnpm install --frozen-lockfile` |
| Build Command | `pnpm build` |
| Output Directory | Standardwert, keinen eigenen Ordner eintragen. |
| Development Command | Standardwert des Hono-Presets, keinen eigenen Befehl eintragen. |

Die Werte für `DEVICE_API_TOKEN`, `PAPA_API_TOKEN` und `MONGODB_URI` werden dort als Umgebungsvariablen eingerichtet, `MONGODB_DB` ist optional mit Standard `lubo`. Nach Änderungen an den Variablen neu deployen. Die statische Testseite liegt unter `/index.html`; `/` und unbekannte API-Pfade liefern JSON mit Status `404`. Bei gültiger Konfiguration antworten die Nachrichtenendpunkte ohne API-Token mit `401`. Ein erfolgreicher Build allein bestätigt weder diese Antworten noch die Atlas-Verbindung.

GitHub Actions führt bei Serveränderungen eine frische Installation mit Lockfile sowie Formatprüfung, Tests und TypeScript-Prüfung aus. Anschließend startet der Workflow die echte lokale Vercel-Laufzeit unter Linux und prüft JSON-Fehler für unbekannte Routen und den Zugangsschutz beider Nachrichtenendpunkte. Dabei werden keine Datenbankzugriffe oder echten Zugangsdaten verwendet. Die Konfiguration liegt in `.github/workflows/server.yml` im Repository.

Vercel führt nach dem Projekt-Build einen eigenen TypeScript-Schritt aus. Bei TypeScript 7 liegt dessen temporäre Konfiguration außerhalb des Projekts. Deshalb verweist `typeRoots` in `tsconfig.json` ausdrücklich auf `./node_modules/@types`; so werden die installierten Node.js-Typen auch dort gefunden. `@types/node` bleibt eine Entwicklungsabhängigkeit. [Quelle: Vercel-TypeScript-Builder](https://github.com/vercel/vercel/blob/main/packages/node/src/typescript.ts).

Die drei Anwendungsdateien haben klare Aufgaben: `app.ts` enthält den Anwendungseinstieg, HTTP-Routen und Zugangskontrolle; `messages.ts` definiert Paketformat und Speichervertrag; `mongodb.ts` übernimmt die dauerhafte Speicherung. `createApp()` erlaubt den Tests, einen eigenen Speicher einzusetzen. Diese Serverversion enthält ausschließlich Senden und Abrufen von Nachrichten.
