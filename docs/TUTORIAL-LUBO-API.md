# Tutorial: So funktionieren LuBo und die Nachrichten-API

Die vollständige [zeilenweise Code-Erklärung mit Stärken, Schwächen, offenen Arbeiten und Ausbauanleitungen](code-handbuch/README.md) steht im ergänzenden Code-Handbuch.

Stand: 14. Dezember 2026. Dieses Tutorial erklärt den vorhandenen Projektcode anhand einer Nachricht: Luisa schreibt auf LuBo „Hallo Papa“, Papa empfängt sie im Browser und antwortet.

LuBo übernimmt Tastatur, Bildschirm, WLAN und Verschlüsselung. Die API nimmt verschlüsselte Nachrichten entgegen und liefert sie beim nächsten Abruf aus. MongoDB bewahrt die Nachrichten dauerhaft auf. Beide Teilnehmer lesen denselben Chatverlauf einschließlich ihrer eigenen Nachrichten.

## 1. Das Zusammenspiel verstehen

```mermaid
flowchart LR
    K[KeebDeck-Tastatur] --> L[LuBo: ESP32 mit E-Paper]
    L <-->|HTTPS: verschlüsselte Pakete| A[Nachrichten-API: Hono auf Vercel]
    P[Papas lokaler HTML-Chat] <-->|HTTPS: verschlüsselte Pakete| A
    A <--> M[(MongoDB)]
```

Die Nachrichten werden auf dem jeweiligen Client verschlüsselt und auf dem anderen Client entschlüsselt. Der Server erhält den verschlüsselten Inhalt sowie Metadaten wie Absender und Reihenfolge.

Dabei haben drei Dinge unterschiedliche Aufgaben:

| Bestandteil | Aufgabe | Wo verwendet? |
| --- | --- | --- |
| API-Token | Erlaubt Zugriff auf den Chat und bestimmt den Absender. | Je ein unterschiedliches Token für LuBo und Papa; beide kennt der Server. |
| Gemeinsamer Nachrichtenschlüssel | Ver- und entschlüsselt die Texte. | Derselbe Schlüssel auf LuBo und in Papas Client. |
| HTTPS | Schützt die Verbindung und ermöglicht die Prüfung des Serverzertifikats. | Zwischen den Clients und der API. |

Der Nachrichtenschlüssel wird nicht an die API gesendet. `keyId: "shared-key-v1"` ist lediglich seine öffentliche Kennung.

## 2. Die richtigen Dateien öffnen

Im Repository liegen mehrere Programme. Für LuBo gilt die Arduino-Anwendung aus [platformio.ini](../platformio.ini). Der dortige `build_src_filter` zeigt, welche Quelldateien tatsächlich kompiliert werden.

| Datei | Aufgabe |
| --- | --- |
| [src/main.cpp](../src/main.cpp) | Kleiner Programmeinstieg mit Start- und Aufrufreihenfolge der Dienste. |
| [src/chat_editor.cpp](../src/chat_editor.cpp) | Editor für Text, Bytecursor und Kapazitätsgrenze; getrennte Instanzen für Chat und Passwort. |
| [src/lubo_ui.cpp](../src/lubo_ui.cpp) | Seitensteuerung, Tastaturentscheidungen, Aktivität und Inbox. |
| [src/lubo_renderer.cpp](../src/lubo_renderer.cpp) | Display, Layout, Scrollposition, Bildpuffer und Refresh. |
| [include/lubo_ui_state.h](../include/lubo_ui_state.h) | Vom Controller besessener Seitenzustand; der Renderer liest ihn konstant. |
| [src/chat_keyboard.cpp](../src/chat_keyboard.cpp) | KeebDeck über I²C abfragen und Tastaturereignisse erzeugen. |
| [src/chat_wifi.cpp](../src/chat_wifi.cpp) | WLAN suchen, verbinden und erfolgreiche Zugangsdaten speichern. |
| [include/chat_api.h](../include/chat_api.h) | Öffentliche Funktionen und Nachrichtentypen des API-Clients. |
| [src/chat_api.cpp](../src/chat_api.cpp) | HTTPS, Senden, Empfang, Wiederholungen und lokaler Nachrichtenspeicher. |
| [src/chat_crypto.cpp](../src/chat_crypto.cpp) | Nachrichten verschlüsseln und beim Entschlüsseln prüfen. |
| [include/chat_poll_schedule.h](../include/chat_poll_schedule.h) | Zeitplan für den Nachrichtenabruf. |
| [include/lubo_activity.h](../include/lubo_activity.h) | Ruhemodus und Hinweis auf neue Nachrichten. |
| [src/horse_game.cpp](../src/horse_game.cpp) | Pferdezustände, Animation und Karottenvorrat. |
| [server/src/app.ts](../server/src/app.ts) | HTTP-Routen, API-Zugang und Antworten des Servers. |
| [server/src/messages.ts](../server/src/messages.ts) | Paketformat, Validierungsregeln und Schnittstelle zur Speicherung. |
| [server/src/mongodb.ts](../server/src/mongodb.ts) | MongoDB-Verbindung, Reihenfolge und dauerhafte Speicherung. |

Die Dateien `src/chat_ui.cpp` und `src/wifi_setup_ui.cpp` gehören zur älteren LVGL-Oberfläche und werden aktuell nicht mitgebaut. Die Ordner `main/` und `components/` gehören zum getrennten ESP-IDF-Programm für den SWD-Programmieradapter. Der LuBo-Einstieg ist **`src/main.cpp`**.

Zum Lesen des C++-Codes reichen zunächst drei Begriffe:

- Eine `.h`-Datei beschreibt Datentypen und aufrufbare Funktionen; die zugehörige `.cpp`-Datei enthält deren Umsetzung.
- `chat_api::send(...)` ruft `send()` aus dem Namensraum `chat_api` auf. So bleiben Funktionen der einzelnen Module zusammen.
- Ein Zustand wie `State::Connecting` beschreibt, in welcher Phase sich ein Modul gerade befindet. Spätere Aufrufe von `update()` prüfen, ob der nächste Schritt möglich ist.

## 3. Was beim Einschalten passiert

Arduino ruft `setup()` einmal auf und führt danach `loop()` immer wieder aus.

In `setup()` startet LuBo zuerst die serielle Diagnose und die Tastatur. `lubo_ui::begin()` initialisiert danach Aktivitätstimer, Renderer mit SPI/Display und Pferdemodell mit Karottenstand. `chat_api::begin()` stellt anschließend lokal gespeicherte Nachrichten wieder her. Nach dem WLAN-Start setzt `lubo_ui::showInitialScreen()` daraus die Inbox-Ausgangslage und zeichnet das erste Bild.

Das hat einen sichtbaren Nutzen: Ein gespeicherter Chat kann schon erscheinen, während die WLAN-Verbindung noch aufgebaut wird.

Die vollständige Hauptschleife ist jetzt kurz:

```cpp
void loop()
{
  chat_wifi::update();
  chat_api::update();
  lubo_ui::update();
  delay(5);
}
```

`chat_api::update()` übernimmt Ergebnisse aus dem Netzwerk-Task in das lokale Chatmodell. `lubo_ui::update()` synchronisiert danach WLAN und API mit der Seite, verarbeitet Tastatur und Ruhemodus und lässt das Pferdemodell fortschreiten. Das dortige Flag `redraw` fordert ein Bild an; der Renderer verwaltet dessen Layout, Transfer und Wiederholungsfrist.

Diese Aufteilung hat klare Besitzgrenzen: Der Controller besitzt genau einen `PageState` mit beiden Editoren. Der Renderer bekommt eine konstante Referenz und die Ruhe-/Ungelesenflags nur als kurzlebigen `FrameState`. `DisplayResult` meldet, ob der Transfer fertig ist und ein Pferdebild enthalten war. Erst danach quittiert der Controller Inbox und Pferdezeit. Es gibt keine zweite synchron zu haltende Kopie des Entwurfs.

Ein E-Paper-Refresh dauert wesentlich länger als ein Schleifendurchlauf. Deshalb gibt es zusätzlich einen Tastaturtask und einen API-Worker. Diese Hintergrundaufgaben arbeiten auch während eines Displaytransfers weiter. Warteschlangen, im Code `Queue`, transportieren Befehle und Ergebnisse zwischen ihnen und der Oberfläche.

## 4. Von der Taste zur Nachricht

Die Tastatur ist über I²C angebunden: SDA an GPIO21, SCL an GPIO22, Geräteadresse `0x1F`. `keyboardTask()` liest Matrixereignisse und übersetzt sie in ein `chat_keyboard::Event`.

Ein Ereignis enthält die Taste, gegebenenfalls ein Zeichen und die Information, ob es eine Wiederholung einer gehaltenen Taste ist. `handleKey()` in `lubo_ui.cpp` verteilt es an die aktuelle Bildschirmseite.

Im Chat verarbeitet `handleChatKey()` die Eingabe:

- Zeichen verändern `page.draft`, den Editor des noch nicht abgeschickten Texts.
- Links, rechts und Backspace nutzen dessen begrenzte Cursor- und Löschoperationen.
- Hoch und runter verschieben über den Renderer den sichtbaren Chatverlauf.
- Tab ruft `chat_api::retry()` auf.
- Enter übergibt den Entwurf über `page.draft.text()` an `chat_api::send`.

Der entscheidende Teil bei Enter lautet:

```cpp
if (chat_api::send(page.draft.text()))
{
  page.draft.clear();
  page.chatNotice = "";
  syncApi();
  lubo_renderer::followNewest();
}
```

**`send()` mit Ergebnis `true` bedeutet: Das verschlüsselte Paket ist lokal gespeichert und als ausstehende Nachricht übernommen.** Es bedeutet noch nicht, dass die API es bestätigt oder Papa es gelesen hat.

LuBo zeigt die eigene Sprechblase deshalb sofort mit Versandmarkierung und leert den Entwurf. Die Bestätigung aktualisiert später denselben Eintrag. Währenddessen lässt sich ein neuer Entwurf schreiben; eine weitere Nachricht kann erst abgeschickt werden, wenn der Server die vorherige bestätigt hat und ihr Versand lokal abgeschlossen ist.

## 5. WLAN als eigener Ablauf

[chat_wifi.cpp](../src/chat_wifi.cpp) verwendet die Zustände `Scanning`, `Selecting`, `Connecting`, `Connected` und `Error`. Die Bildschirmseite wird getrennt davon verwaltet; `syncWifi()` verbindet beide Ebenen.

Beim Start lädt das Modul die letzte erfolgreiche Verbindung aus NVS, dem dauerhaften Speicher im ESP. Gibt es keine gültigen Daten oder scheitert die Anmeldung, öffnet sich die Netzwerkauswahl. Scan und Verbindungsversuch haben jeweils eine Grenze von 20 Sekunden.

Neue Zugangsdaten werden erst nach erfolgreicher WLAN-Anmeldung gespeichert. Ein falsches Passwort ersetzt somit keine vorher funktionierende Verbindung. Das Wartebild wird vollständig gezeichnet, bevor `chat_wifi::connect()` den eigentlichen Verbindungsversuch startet.

WLAN und API sind getrennte Zustände: LuBo kann mit dem Router verbunden sein, während etwa der Internetzugang oder die Datenbank noch nicht erreichbar ist.

## 6. Wie aus Text ein verschlüsseltes Paket wird

In [chat_crypto.cpp](../src/chat_crypto.cpp) stellt `configure()` den gemeinsamen Schlüssel ein. Er besteht aus 32 Bytes; in der lokalen Konfiguration stehen dafür 64 Hexzeichen.

`encrypt()` führt für eine neue Nachricht diese Schritte aus:

1. WLAN-Verbindung, Textformat und Länge prüfen. LuBo erlaubt ausgehend höchstens **512 Bytes**.
2. Eine zufällige UUID als `clientMessageId` und eine zufällige 12-Byte-Nonce erzeugen.
3. Den Text mit **AES-256-GCM** verschlüsseln. Dabei entsteht auch ein 16-Byte-Prüftag.
4. Nonce, verschlüsselte Bytes und Tag als Base64 in ein JSON-Paket schreiben.

Eine Nonce ist ein zusätzlicher Wert für einen Verschlüsselungsvorgang. Der Tag ermöglicht beim Entschlüsseln die Prüfung, ob Schlüssel und verschlüsselter Inhalt zusammenpassen. Base64 macht Binärdaten in JSON übertragbar; die Verschlüsselung geschieht zuvor durch AES-GCM.

So sieht das Paketformat aus. Die folgenden Testbytes dienen nur der Formaterklärung und ergeben keinen gültig entschlüsselbaren Beispieltext:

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

| Feld | Bedeutung |
| --- | --- |
| `encryptionVersion` | Version des Paketformats, aktuell `1`. |
| `clientMessageId` | Vom Client erzeugte Kennung für genau diese Nachricht. |
| `keyId` | Öffentliche Kennung des verwendeten Nachrichtenschlüssels. |
| `nonce` | Zufallswert für die Verschlüsselung, genau 12 Bytes. |
| `ciphertext` | Verschlüsselter Nachrichtentext. |
| `tag` | GCM-Prüftag, genau 16 Bytes. |

`decrypt()` liest das Paket, prüft Format und GCM-Tag und gibt nur bei Erfolg den entschlüsselten Text zurück. Empfangene Texte dürfen bis zu 4096 Bytes enthalten. Die Grenzen beziehen sich auf UTF-8-Bytes; Umlaute können mehrere Bytes benötigen.

Der aktuelle LuBo- und Papa-Client verwendet **keine zusätzlichen GCM-Daten, AAD**. Das ist bei einem weiteren Client zu beachten: Beide Seiten müssen dieselben Verschlüsselungsparameter verwenden. Absender, Sequenz und Zeitpunkt werden vom Server verwaltet und sind in dieser Version nicht als AAD an den verschlüsselten Inhalt gebunden.

## 7. Senden: erst lokal sichern, dann übertragen

`chat_api::send()` in [chat_api.cpp](../src/chat_api.cpp) verschlüsselt den Text und speichert das fertige JSON-Paket unter `chat-api/pending` im NVS. Erst danach stellt es den Auftrag in die Queue des API-Workers und übernimmt die ausstehende Sprechblase.

```mermaid
sequenceDiagram
    participant U as Chatoberfläche
    participant N as NVS im ESP
    participant W as API-Worker
    participant A as Nachrichten-API
    participant D as MongoDB
    U->>U: Text verschlüsseln, Kennung erzeugen
    U->>N: Fertiges Paket als pending speichern
    U->>W: Sendeauftrag in Queue
    U->>U: Eigene Sprechblase anzeigen
    W->>A: POST /api/v1/messages
    A->>D: Paket mit Sequenz speichern
    D-->>A: Speicherung bestätigt
    A-->>W: 201 bei neuer Nachricht, 200 bei Wiederholung
    W->>N: pending entfernen
    W-->>U: Sent-Ereignis über Queue
    U->>U: Versandmarkierung entfernen
```

Die Funktion `request()` führt HTTPS aus. Sie setzt unter anderem:

```http
Authorization: Bearer <DEVICE_API_TOKEN>
Accept: application/json
Content-Type: application/json
```

`Content-Type` wird für POST gesetzt. Das Token kommt aus dem privaten Build-Header; es ist kein Feld im Nachrichtenpaket.

Der Worker wartet vor HTTPS auf eine brauchbare Uhrzeit aus NTP. `WiFiClientSecure` prüft das Serverzertifikat anhand der hinterlegten Root-CA. Antwortkörper sind auf 8192 Bytes begrenzt und müssen als JSON gekennzeichnet sein.

`sendPending()` akzeptiert eine Bestätigung erst, wenn unter anderem Absender, Kennung und verschlüsselte Paketfelder zur gespeicherten Sendung passen. Bei einem Fehler bleibt das Paket erhalten. Ein automatischer erneuter Sendeversuch folgt nach 15 Sekunden; Tab kann einen früheren Versuch anstoßen.

Nach einem Neustart lädt `begin()` die gespeicherte Sendung und zeigt sie erneut als ausstehend an. Wiederholungen verwenden unverändert **dieselbe Kennung und dasselbe verschlüsselte Paket**.

## 8. Was die API mit einem POST macht

Der Servercode ist TypeScript. `createApp()` in [app.ts](../server/src/app.ts) erstellt die Hono-Anwendung; `export default createApp()` exportiert den tatsächlichen Anwendungseinstieg für Vercel.

Vor der Route laufen gemeinsame Prüfschritte, sogenannte Middleware:

1. Antwortheader setzen, darunter `Cache-Control: no-store`.
2. Browseranfragen der lokalen HTML-Seite über CORS ermöglichen.
3. Serverkonfiguration prüfen.
4. Das Bearer-Token prüfen und daraus den Absender bestimmen.

Die Zuordnung ist fest: `DEVICE_API_TOKEN` ergibt `luisa`, `PAPA_API_TOKEN` ergibt `papa`. Der Client kann kein beliebiges `senderId` im Paket setzen. Zum Tokenvergleich verwendet der Server SHA-256-Digests und `timingSafeEqual()`.

Danach prüft die POST-Route JSON-Typ, Größe und Paketstruktur. Die Regeln stehen im `encryptedMessageSchema` in [messages.ts](../server/src/messages.ts). Zusätzliche Felder wie `text`, `key` oder `senderId` werden abgewiesen. Die gesamte Anfrage darf höchstens 8192 Bytes groß sein; der entschlüsselte Inhalt ist dem Server dabei unbekannt.

Der Kern der Speicherung lautet im Original:

```ts
const result = await store.append(context.get('senderId'), parsed.data);
return context.json(
  { message: result.message },
  result.created ? 201 : 200,
);
```

`store` ist eine Umsetzung der Schnittstelle `MessageStore`. Im normalen Betrieb ist das `MongoMessageStore`. Tests können einen eigenen Speicher einsetzen, um die HTTP-Routen ohne echte Datenbank zu prüfen.

Die Antwort enthält das Paket mit vier zusätzlichen Feldern:

| Feld | Bedeutung |
| --- | --- |
| `id` | Vom Server erzeugte Datenbankkennung. |
| `senderId` | Durch das API-Token bestimmter Absender. |
| `sequence` | Fortlaufende Nummer im gemeinsamen Chat. |
| `createdAt` | Serverseitiger Zeitpunkt als UTC-Zeichenfolge. |

Der Server kann prüfen, ob Nonce und Tag die richtige Länge haben. Ob der Tag kryptografisch zum Inhalt passt, stellt erst der empfangende Client fest, der den gemeinsamen Schlüssel besitzt.

## 9. Warum Wiederholungen keine Duplikate erzeugen

Angenommen, der Server speichert „Hallo Papa“, aber die Antwort erreicht LuBo wegen eines WLAN-Abbruchs nicht. LuBo weiß dann nicht, ob die Speicherung geklappt hat, und sendet das gespeicherte Paket erneut.

`MongoMessageStore.append()` sucht nach der Kombination aus `senderId` und `clientMessageId`:

- Neue Kennung: Nachricht speichern und `201` zurückgeben.
- Vorhandene Kennung mit identischem Paket: vorhandene Nachricht mit `200` zurückgeben.
- Vorhandene Kennung mit verändertem Paket: Konflikt mit `409` melden.

Dieses Verhalten heißt **Idempotenz**: Ein wiederholter Sendeversuch für dieselbe Nachricht erzeugt keinen weiteren Datensatz. Derselbe Klartext mit einer neuen Kennung wäre dagegen eine neue Nachricht.

In [mongodb.ts](../server/src/mongodb.ts) sichern eindeutige Indizes die Kombination `(senderId, clientMessageId)` sowie die `sequence` ab. `hasSamePayload()` vergleicht bei Wiederholungen die Paketfelder.

Für eine neue Nachricht erhöht der Server außerdem einen gemeinsamen Zähler in `counters` und schreibt die Nachricht nach `messages`. Beides geschieht in einer MongoDB-Transaktion: Zähleränderung und Nachricht werden gemeinsam sichtbar.

Das ist für den Empfang wichtig. Würde Nachricht 14 schon sichtbar, während Nachricht 13 noch auf ihre Speicherung wartet, könnte ein Client seinen Abrufcursor auf 14 setzen und 13 später übergehen. Die Transaktion mit dem gemeinsamen Zähler verhindert diese Situation. Dafür benötigt MongoDB ein Replica-Set, wie es bei Atlas verwendet wird.

## 10. Empfang: Der Cursor merkt die letzte Position

LuBo empfängt Nachrichten durch regelmäßige GET-Anfragen, im Code `poll()`:

```http
GET /api/v1/messages?after=12&limit=1
Authorization: Bearer <DEVICE_API_TOKEN>
```

`after=12` bedeutet: „Gib mir Nachrichten mit einer größeren Sequenznummer als 12.“ `limit=1` begrenzt LuBos einzelne Antwort und damit den Speicherbedarf. Die API erlaubt allgemein 1 bis 50 Nachrichten pro Seite.

Eine Antwort enthält:

```json
{
  "hasNewMessages": true,
  "messages": [
    {
      "id": "507f1f77bcf86cd799439011",
      "senderId": "papa",
      "sequence": 13,
      "createdAt": "2026-12-13T10:00:00.000Z",
      "encryptionVersion": 1,
      "clientMessageId": "ce3dbce0-845e-4d4b-b6ac-6daf63c0530d",
      "keyId": "shared-key-v1",
      "nonce": "AAECAwQFBgcICQoL",
      "ciphertext": "AQID",
      "tag": "AAECAwQFBgcICQoLDA0ODw=="
    }
  ],
  "nextCursor": 13,
  "hasMore": true
}
```

Auch diese Antwort verwendet die Testbytes aus dem Paketbeispiel. Sie zeigt die vollständige Struktur einer Seite; zum Entschlüsseln wäre ein vom Client erzeugtes Paket mit passendem GCM-Tag erforderlich.

Die Felder bedeuten:

- `messages`: die Nachrichten dieser Seite, nach Sequenz aufsteigend.
- `hasNewMessages`: ob diese Antwort mindestens eine Nachricht enthält.
- `nextCursor`: Sequenz der letzten tatsächlich ausgelieferten Nachricht.
- `hasMore`: ob weitere Nachrichten auf die nächste Seite warten.

Der Server liest intern `limit + 1` Datensätze. Den zusätzlichen Eintrag liefert er noch nicht aus; er dient dazu, `hasMore` zu bestimmen.

Ein Beispiel mit zwei Nachrichten pro Seite:

| Anfrage | Gelieferte Sequenzen | `nextCursor` | `hasMore` |
| --- | --- | --- | --- |
| `after=12&limit=2` | 13, 14 | 14 | `true` |
| `after=14&limit=2` | 15 | 15 | `false` |
| `after=15&limit=2` | keine | 15 | `false` |

LuBo prüft das Antwortformat, entschlüsselt das Paket, versucht es lokal zu sichern und übergibt ein `Received`-Ereignis an die Oberfläche. `chat_api::update()` übernimmt es später in den Verlauf. `upsertMessage()` erkennt eigene bereits angezeigte Nachrichten anhand von Absender und `clientMessageId` wieder.

**Eine POST-Bestätigung verändert den GET-Cursor ausdrücklich nicht.** Beispiel: LuBo kennt bisher Sequenz 12, Papa schreibt 13, LuBos POST erhält 14. Würde der Client direkt auf 14 springen, würde er Papas 13 übersehen. Stattdessen ruft er weiterhin ab 12 ab und verarbeitet 13 und 14 in Reihenfolge.

Ein GET bestätigt auf dem Server keine gelesene Nachricht und löscht nichts. Es gibt in dieser API keine Lesebestätigung.

## 11. Was nach einem Neustart erhalten bleibt

LuBo verwendet mehrere getrennte NVS-Einträge:

| Speicherort | Inhalt |
| --- | --- |
| `chat-wifi/credentials` | Zuletzt erfolgreich verwendete WLAN-Zugangsdaten. |
| `chat-api/pending` | Ein noch nicht lokal abgeschlossener Versand als verschlüsseltes Paket. |
| `chat-api/history-v1` | Zuletzt gesicherte empfangene Pakete zusammen mit dem Abrufcursor. |
| `lubo-horse/wallet` | Karottenstand mit Version und Prüfsumme. |

Der sichtbare Chat im RAM umfasst höchstens sechs Einträge. Der dauerhafte Chatcache enthält ebenfalls höchstens sechs Pakete und hat zusätzlich ein Größenlimit von **3584 Bytes**. Bei längeren Nachrichten passen entsprechend weniger hinein. Nachrichtentexte werden dort als verschlüsselte Pakete gespeichert; Metadaten und Cursor sind im Cache lesbar abgelegt.

`cacheReceived()` schreibt Verlauf und Cursor gemeinsam als einen NVS-Blob. So kann beim Neustart kein separat gespeicherter neuer Cursor auf einen älteren Verlauf treffen. `loadCache()` prüft Format, Reihenfolge und Entschlüsselbarkeit, bevor es den Cache übernimmt.

Über einen `scope` bindet der Client den Cache an API-Adresse, Gerätetoken und Nachrichtenschlüssel. Passen diese Einstellungen nicht mehr zusammen, wird der alte Cache nicht als aktueller Verlauf übernommen.

Zwei Details erklären das Verhalten bei Fehlern:

- Scheitert ein Cache-Schreibvorgang oder passt eine große Nachricht nicht hinein, kann der Empfang in der laufenden Sitzung weitergehen. Folgt keine weitere erfolgreiche Sicherung, gilt nach dem Neustart der ältere gespeicherte Cursor; der Server liefert die inzwischen empfangenen Nachrichten erneut.
- Hat eine empfangene Nachricht ein gültiges Paketformat, lässt sich aber nicht entschlüsseln, übernimmt LuBo einen nicht lesbaren Eintrag und setzt den laufenden Cursor trotzdem fort. Die Verarbeitung bleibt dadurch nicht an derselben Nachricht hängen. Enthält der Cache beim Neustart noch diesen Eintrag, wird er nicht übernommen; ein solcher Eintrag kann durch spätere Nachrichten auch wieder aus dem begrenzten Cache herausfallen.

Der vollständige Verlauf liegt auf dem Server. Der lokale Cache ist ein begrenzter Ausschnitt für schnellen Start und Anzeige.

## 12. Anzeige, Ruhemodus und Pferdespiel

`drawScreen()` im Controller übergibt die Seite lesend an den Renderer. Dessen `drawFrame()` zeichnet in den Bildpuffer und überträgt ihn auf das 400 × 300 Pixel große E-Paper. Der Controller wertet `DisplayResult.completed` aus, bevor er Anzeigequittungen ausführt. `syncApi()` vergleicht Revisionszähler und fragt eine Layoutänderung ab, damit eine unveränderte API-Antwort keinen unnötigen Refresh auslöst.

Die Oberfläche nutzt überwiegend Teilaktualisierungen. Beim ersten Bild, beim Seitenwechsel und regelmäßig zur Reinigung erfolgt ein Vollrefresh. Im Chat beträgt das Reinigungsintervall 20 Teilaktualisierungen; beim Pferd wird nach mindestens 120 auf eine neutrale Idle-Pose gewartet.

Umlaute werden durch `visibleName()` für die vorhandene Displayschrift etwa als `ae` dargestellt. Der zugrunde liegende Nachrichtentext bleibt erhalten.

Die Zeitsteuerung ist auf zwei Module verteilt:

| Modul | Regel |
| --- | --- |
| `SleepTimer` | Nach fünf Minuten ohne frischen Tastendruck das Ruhebild anzeigen. |
| `PollSchedule` | Wach alle fünf Sekunden nach Nachrichten fragen, im Ruhemodus alle zehn Minuten. |

Beim Aufwachen wird sofort ein Abruf angefordert. Wenn `hasMore` gesetzt ist, folgt die nächste Seite bereits nach 50 ms, auch im Ruhemodus. Die Intervalle werden nach Abschluss des jeweiligen Abrufs geplant; die Dauer der Netzwerkanfrage kommt hinzu.

Der Ruhemodus schaltet die Display-Ansteuerung ab. ESP, WLAN und Tastatur arbeiten weiter. Das Pferd pausiert und setzt beim Aufwachen mit derselben Pose fort. Der aufweckende Tastendruck samt Wiederholungen wird verbraucht, damit er keine Nachricht verändert oder Karotte verfüttert.

`InboxTracker` merkt neue eingehende Sequenzen. Auf Spiel- und Ruheseiten erscheint dafür ein Briefsymbol. Erst ein erfolgreicher Displaytransfer der Chatansicht bestätigt die tatsächlich gezeichnete Sequenz lokal als angezeigt. Wiederhergestellte Cacheeinträge erzeugen beim Start keinen neuen Hinweis.

Das Pferdespiel auf F6 läuft vollständig lokal:

```text
Öffnen → Wake → Idle
                 │ frischer Druck auf Leertaste, Karotte vorhanden
                 ▼
                Eat → Happy → Idle
```

`feed()` speichert zuerst den um eine Karotte verringerten Vorrat und startet dann das Fressen. `onFrameDisplayed()` beginnt die sichtbare Zeit eines Bildes erst nach dessen Displaytransfer. So überspringt die Animation bei einem langsamen Refresh keine Bilder.

Beim erstmaligen Anlegen gibt es aktuell 800 Testkarotten. Ein vorhandener gespeicherter Stand hat Vorrang. F1 bis F5 sind noch leere Lernspielseiten; `awardCarrots()` ist für spätere Belohnungen vorbereitet.

## 13. Papas Client verwendet dieselbe API

Die lokale, von Git ausgeschlossene Seite `chat-test/index.html` ist der zweite Chat-Client. Papa verbindet sie mit API-Adresse, `PAPA_API_TOKEN` und demselben gemeinsamen Nachrichtenschlüssel wie LuBo.

Die wichtigsten Funktionen dort sind:

- `encryptMessage()` und `decryptMessage()` verwenden Web Crypto mit AES-GCM.
- `request()` setzt das Bearer-Token und führt GET beziehungsweise POST aus.
- `load()` fragt mit `limit=50` ab und lädt weitere Seiten über `hasMore`.

Web Crypto liefert verschlüsselte Bytes und GCM-Tag zusammen. Der HTML-Client trennt die letzten 16 Bytes als `tag` ab und fügt sie zum Entschlüsseln wieder an. Dadurch entsteht dasselbe JSON-Format, das LuBo mit mbedTLS erzeugt.

Papa kann bis zu 4096 UTF-8-Bytes senden. Token, Schlüssel, Cursor und ausstehende Sendung liegen in dieser Seite nur im RAM. Nach einem Neuladen muss Papa erneut verbinden; der Cursor beginnt bei 0. Während einer laufenden Sitzung verhindert ein Set anhand der Server-ID doppelte Anzeige. Automatische Abrufe erfolgen alle fünf Sekunden bei sichtbarem Tab.

## 14. Den Ablauf selbst nachvollziehen

Lies zuerst `setup()` und `loop()` in `src/main.cpp`, dann `lubo_ui::update()`. Folge anschließend dieser Kette mit der Suchfunktion des Editors:

```text
handleChatKey()
  → chat_api::send()
  → chat_crypto::encrypt()
  → storePending()
  → worker() / sendPending()
  → request()
  → POST-Route in app.ts
  → MongoMessageStore.append()
```

Für die Antwort geht es über `poll()` → `chat_crypto::decrypt()` → Ereignisqueue → `chat_api::update()` → `lubo_ui.cpp::syncApi()` → `lubo_renderer::draw()` zurück zur Anzeige. Die erfolgreiche Anzeige wird anschließend im Controller quittiert.

Die folgenden Befehle sind zum eigenen Ausprobieren gedacht. Die Dokumentationsgeneratoren führen sie nicht selbst aus; ausgeführte Software- und Geräteprüfungen gehören zum jeweiligen Änderungsnachweis.

### Firmware vorbereiten und bauen

Im Projektordner:

```powershell
python .\scripts\configure-chat-api.py
pio run
```

Das Konfigurationsskript übernimmt beim ersten Einrichten das Gerätetoken aus `server/.env` und erzeugt einen Nachrichtenschlüssel. Es schreibt `data/chat-api.json` und `include/chat_api_local.h`; beide bleiben lokal und sind von Git ausgeschlossen. Vorhandene Einstellungen werden beibehalten. Papas Client benötigt denselben `messageKeyHex`. Das Skript richtet keine Vercel-Variablen ein.

`pio run` kompiliert die LuBo-Firmware. Der Upload ist ein eigener Schritt; ein Dateisystem-Upload wird für diese API-Konfiguration nicht benötigt.

### Server lokal verstehen und prüfen

Im Ordner `server`:

```powershell
pnpm install --frozen-lockfile
pnpm check
pnpm test
pnpm build
```

`pnpm build` führt die TypeScript-Prüfung mit `tsc --noEmit` aus. Die HTTP-Tests verwenden einen eingespritzten Testspeicher; sie benötigen keine echte MongoDB. Eine erfolgreiche Testsuite belegt deshalb noch keine Verbindung zu Atlas.

Für den lokalen Serverbetrieb werden zusätzlich die Variablen aus [server/.env.example](../server/.env.example) mit echten lokalen Werten benötigt. Eine vorhandene `.env` weiterverwenden. Der gemeinsame Nachrichtenschlüssel gehört auf die Clients. Der Startbefehl lautet:

```powershell
pnpm exec vercel dev --local
```

Ein reiner Abruf in einem weiteren PowerShell-Terminal sieht so aus:

```powershell
$papaToken = Read-Host 'PAPA_API_TOKEN aus deiner lokalen Konfiguration'
$headers = @{ Authorization = "Bearer $papaToken" }
Invoke-RestMethod `
  -Uri 'http://localhost:3000/api/v1/messages?after=0&limit=20' `
  -Headers $headers
```

Die Antwort enthält verschlüsselte Pakete. Zum Anzeigen der Texte übernimmt Papas HTML-Client die Entschlüsselung.

Weitere Einrichtungsschritte stehen in [server/README.md](../server/README.md). Die lokale HTTP-Adresse dient dem lokalen Test; die ESP-Firmware verlangt für ihre API-Adresse HTTPS.

### LuBos vorhandene Prüfungen

Im Projektordner führt `scripts/test.ps1` die lokalen Modulprüfungen, einschließlich Editor und Controllerintegration, sowie den Firmware-Build aus:

```powershell
.\scripts\test.ps1
```

Mit `-Server` kommen Formatprüfung, HTTP-Tests und TypeScript-Prüfung hinzu. `-Device` startet die bereits installierte LuBo-Firmware zweimal neu und prüft die Wiederherstellung des Chats und des Cursors. Für diesen Gerätetest den seriellen Monitor schließen; mindestens eine vorhandene Nachricht ist erforderlich. Der Test lädt keine Firmware hoch und sendet keine Testnachrichten.

### Fehler der richtigen Ebene zuordnen

| Beobachtung | Wo nachsehen? |
| --- | --- |
| Keine Tasteneingabe | `chat_keyboard.cpp`, I²C-Verbindung und Ereignisqueue. |
| Keine Verbindung zum Router | `chat_wifi.cpp`, WLAN-Auswahl und Passwort. |
| `API-Zugang fehlt.` | Privater Build-Header, Tokenformat und Nachrichtenschlüssel. |
| Keine Uhrzeit für HTTPS | Internetzugang und NTP im API-Worker. |
| HTTP `400` oder `413` | Paketformat, Parameter oder Größe. |
| HTTP `401` | API-Token und dessen Serverkonfiguration. |
| HTTP `409` | Wiederverwendete Kennung mit verändertem Paket. |
| HTTP `503` | Serverkonfiguration oder MongoDB-Verbindung. |
| Nachricht nicht lesbar | Gemeinsamer Schlüssel, Paketversion und GCM-Parameter. |

Für die Diagnose helfen die seriellen Meldungen bei 115200 Baud, insbesondere `Chat API state`, `Chat cache loaded`, `Chat cache committed`, `Chat API first GET` und `Display frame completed`. Sie zeigen, an welcher Stelle der Weg von der gespeicherten Nachricht bis zur Anzeige angekommen ist.
