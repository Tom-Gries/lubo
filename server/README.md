# Lubo Nachrichten-API

Der Server speichert verschlüsselte Nachrichten und liefert neue Nachrichten seit einem gespeicherten Cursor. Er verwendet Hono, TypeScript, Zod und den offiziellen MongoDB-Treiber. Luisa und Papa teilen sich genau einen privaten Chat; beide sehen den gemeinsamen Verlauf einschließlich ihrer eigenen Nachrichten.

## Lokal starten

Voraussetzungen: Node.js ab 22.16, pnpm 11.25 und eine MongoDB-Atlas-Datenbank oder ein lokales MongoDB-Replica-Set. Transaktionen benötigen ein Replica-Set; ein allein gestarteter MongoDB-Standalone-Server genügt nicht.

Die Befehle werden im Ordner `server` ausgeführt:

```powershell
pnpm install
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
| `PORT` | Lokaler HTTP-Port; Standardwert `3000`. |

Die Tokens müssen verschieden sein und jeweils 32 bis 256 Zeichen aus Buchstaben, Ziffern, `_` oder `-` enthalten. Echte `.env`-Dateien und Zugangsdaten gehören nicht ins Repository.

In Atlas müssen ein Datenbankbenutzer mit den nötigen Lese-/Schreib- und Indexrechten sowie der Netzwerkzugang für den lokalen PC beziehungsweise den späteren Server eingerichtet sein. Der Benutzer benötigt keine Atlas-Verwaltungsrechte.

```powershell
pnpm dev
```

Der Server lauscht lokal auf `http://localhost:3000` und ist über die LAN-Adresse des PCs auch im eigenen Netz erreichbar. Im Internet wird die API ausschließlich über HTTPS verwendet. Eine fehlende Konfiguration sperrt die Nachrichtenendpunkte mit `503`; der Server ersetzt MongoDB nicht durch einen flüchtigen Speicher.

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
pnpm typecheck
pnpm check
pnpm test
pnpm build
```

Die HTTP-Tests verwenden einen ausdrücklich eingespritzten Testspeicher für Berechtigungen, Validierung, Cursor, Pagination und Wiederholungen. Er ist kein Ersatzspeicher der laufenden Anwendung. Für einen echten Atlas-Integrationslauf werden passende Zugangsdaten benötigt.

`pnpm build` übersetzt den Server nach `dist/`; `pnpm start` startet diesen Stand. Für Vercel das Repository verbinden, `server` als **Root Directory** und **Hono** als Framework verwenden. Die vier Konfigurationswerte für Tokens und MongoDB werden dort als Umgebungsvariablen eingerichtet. Vercel erkennt `src/app.ts` als Einstieg; diese Datei exportiert die fertige Hono-Anwendung als Standardexport. Eine echte Atlas-Verbindung und ein Deployment werden durch das Anlegen dieser Dateien nicht automatisch eingerichtet. [Quelle: Hono auf Vercel](https://hono.dev/docs/getting-started/vercel).

Vercel führt nach dem Projekt-Build einen eigenen TypeScript-Schritt aus. Bei TypeScript 7 liegt dessen temporäre Konfiguration außerhalb des Projekts. Deshalb verweist `typeRoots` in `tsconfig.json` ausdrücklich auf `./node_modules/@types`; so werden die installierten Node.js-Typen auch dort gefunden. `@types/node` bleibt eine Entwicklungsabhängigkeit. [Quelle: Vercel-TypeScript-Builder](https://github.com/vercel/vercel/blob/main/packages/node/src/typescript.ts).

Die Zuständigkeiten im Code sind klein gehalten: `app.ts` enthält HTTP-Routen, Zugangskontrolle und den Vercel-Einstieg, `messages.ts` das Paketformat und den Speichervertrag, `mongodb.ts` die dauerhafte Speicherung. `index.ts` reicht dieselbe Anwendung an den lokalen Einstieg `dev.ts` weiter. Die Tests verwenden `createApp()` aus `app.ts` mit einem eigenen Testspeicher und prüfen zusätzlich den Standardexport. Diese Serverversion enthält ausschließlich Senden und Abrufen von Nachrichten.
