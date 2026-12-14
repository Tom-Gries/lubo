# LuBo-Code-Handbuch: Zeilen, Entscheidungen und Weiterentwicklung

Stand: 14. Dezember 2026. Dieses Handbuch erklärt den aktuellen Code nach der Aufteilung der Oberfläche in Editor, Seitensteuerung und Renderer. Das [erste Tutorial](../TUTORIAL-LUBO-API.md) bleibt als Einstieg erhalten; hier folgen die vollständigen Zeilenerklärungen und die konkrete Entwicklungsplanung.

**[Als zusammenhängendes Codebuch lesen](BUCH.md)** · **[Jede Zeile interaktiv nachschlagen](LESEN.html)**

## Direkt zum Code

| Kapitel | Inhalt |
| --- | --- |
| [01 – Einstieg, Editor, Seitensteuerung und Renderer](01-programm-und-anzeige.md) | Jede Zeile des kleinen `main.cpp`, der drei UI-Module und ihrer Schnittstellen sowie Build-, Ruhe-/Inbox-, Abruf- und Displayhilfen. |
| [02 – API-Client und Verschlüsselung](02-api-client-und-krypto.md) | Jede Zeile von HTTPS-Worker, Senden/Empfangen, Cache, Verschlüsselung, öffentlicher Schnittstelle, Konfigurationsvorlage und öffentlichem CA-Zertifikat. |
| [03 – Tastatur, WLAN und Pferd](03-tastatur-wlan-pferd.md) | Jede Zeile der drei ESP-Module und ihrer öffentlichen Header. |
| [04 – Server und Einrichtung](04-server-und-konfiguration.md) | Jede Zeile von Hono-Routen, Formatregeln, MongoDB, Paket-/TypeScript-Konfiguration und lokalem API-Einrichtungsskript. |
| [05 – Grafikdaten und Decoder](05-grafikdaten-und-decoder.md) | Jede Zeile der generierten Pferde-/Ruhebilder, mit konkreter Zuordnung der Bytezeilen, plus vollständiger Decoderlogik. |
| [06 – Papas Browser-Client](06-papas-browser-client.md) | HTML, CSS und JavaScript der lokalen Chatseite einschließlich Kryptografie, Timer und Schutz gegen veraltete Antworten. |
| [07 – Firmware in der Tastatur](07-tastatur-firmware.md) | QMK-/STM32-Anpassung: Matrix, Ereignis-FIFO, I²C-Register, Interrupts und Keymap. |
| [Abdeckungsnachweis](ABDECKUNG.md) | Geprüfte Quellzeilen, Hashes und Abgleich mit den tatsächlich erklärten Tabellenzeilen. |

Die Tabellen sind als Nachschlagewerk gedacht: links Originalzeilennummer, daneben Originalcode, rechts Erklärung. Du musst nicht tausende Grafikbytes der Reihe nach lesen. Deren Bedeutung ist erklärt und bei Bedarf bis zum Bytebereich auffindbar.

## Was „alle Zeilen“ hier umfasst

Vollständig erfasst werden die aktiven projektseitigen LuBo-Quellen, ihre lokalen Laufzeitheader, die Nachrichten-API, Papas vorhandener HTML-Client und die angepasste Tastaturfirmware. Auch Kommentare, Strukturklammern, Leerzeilen und generierte Bilddaten haben Tabellenplätze. Private Werte aus `.env`, `data/chat-api.json` und `include/chat_api_local.h` stehen nicht im Handbuch; stattdessen wird ihre öffentliche Vorlage erklärt.

Nicht zeilenweise behandelt werden fremde Bibliotheken wie Arduino, mbedTLS, Hono, MongoDB-Treiber und QMK selbst, der getrennte SWD-Programmieradapter, die nicht mitgebaute alte LVGL-Oberfläche, Buildwerkzeuge für Bild-/Firmwareerzeugung und Testimplementierungen. Sie sind nicht Teil des hier dokumentierten aktiven Anwendungscodes. Die Tests und Exportskripte werden dort erläutert, wo sie für Nutzung und Ausbau wichtig sind. Die Tabelle im Abdeckungsnachweis nennt jede einbezogene Datei ausdrücklich; es wird keine Vollständigkeit für das gesamte gemischte Repository behauptet.

Zeilennummern und SHA-256 beziehen sich auf den dokumentierten Quellstand. Die Hashes sind LF-normalisiert: Vor ihrer Berechnung wird CRLF zu LF, damit Windows-Checkout und frischer Clone denselben Nachweis ergeben. Die Codezeilen selbst bleiben unverändert. Nach Änderungen sollte die betroffene Erklärung aktualisiert werden. Der Abdeckungsprüfer erkennt Nummernlücken, doppelte Zeilen, veränderten Quelltext und veraltete Hashes.

## Was der Code heute tatsächlich kann

Luisa und Papa teilen sich einen Chat. LuBo verbindet sich mit einem gespeicherten WLAN oder führt durch die Einrichtung, nimmt Tastatureingaben an und zeigt einen gemeinsamen Verlauf. Beim Senden erzeugt es eine stabile Kennung, verschlüsselt den Text und sichert das fertige Paket vor der Netzwerkübertragung. Der Server bestimmt den Absender aus dem API-Token, prüft das Paketformat und speichert das Paket in MongoDB. Regelmäßige GET-Anfragen holen neue Sequenzen ab. Die Clients entschlüsseln sie lokal.

Parallel kann LuBo das Pferd auf F6 anzeigen und Karotten dauerhaft abbuchen. F1–F5 sind leere Plätze. Nach fünf Minuten ohne frische Taste erscheint das Ruhebild; ESP und WLAN arbeiten weiter. Es gibt keine serverseitigen Lesebestätigungen, keine Kontoverwaltung, keine rückwärts ladbare Chatansicht und keinen Pushkanal. Das folgt aus den vorhandenen Routen und Zuständen, unabhängig von älteren Plantexten.

Ein kurzer Weg durch den Code:

```mermaid
flowchart TD
  K[Tastaturmatrix im STM32] --> I[I²C-Ereignisbyte]
  I --> E[ESP-Decoder: chat_keyboard]
  E --> H[lubo_ui: handleKey und handleChatKey]
  H --> S[chat_api::send: verschlüsseln und NVS sichern]
  S --> W[API-Worker: HTTPS POST]
  W --> A[Hono: Auth und Validierung]
  A --> M[MongoDB: Zähler und Nachricht in Transaktion]
  M --> G[HTTPS GET mit Empfangscursor]
  G --> C[Client: prüfen, entschlüsseln, Cacheversuch]
  C --> U[UI-Ereignis, Layout, Displaytransfer]
```

## So liest du den Code mit einem konkreten Beispiel

1. **Start:** In Kapitel 01 den kurzen Einstieg `main.cpp::setup()` und danach `lubo_ui::begin()`/`showInitialScreen()` lesen. Der Cache wird vor dem ersten Bild geladen; `loop()` verbindet die Dienstaktualisierung mit dem Controller.
2. **Ein Buchstabe:** In Kapitel 03 verfolgen, wie ein Matrixbyte zu `Event{Character, ...}` wird. In Kapitel 01 folgen `lubo_ui.cpp::handleChatKey()` und `chat_editor::Editor::insert()`: Das Zeichen landet im Entwurf, nicht sofort auf dem Server.
3. **Enter:** Der Controller ruft `chat_api::send(page.draft.text())` auf. Kapitel 02 erklärt die lokale Annahme. Der Editor wird erst bei erfolgreicher Übernahme geleert.
4. **Netzwerk:** Im API-Worker `sendPending()` und `request()` lesen. Der versendete Körper enthält verschlüsselte Bytes; das Zugangstoken steht im HTTP-Header.
5. **Server:** In Kapitel 04 die Middleware, dann POST und `MongoMessageStore.append()` verfolgen. Die API hat den gemeinsamen Nachrichtenschlüssel nicht.
6. **Antwort:** Den GET-Weg bis zu `poll()` verfolgen. `sequence` ordnet den Chat; `clientMessageId` verbindet Wiederholungen und die schon sichtbare eigene Blase.
7. **Sichtbar:** Zurück zu `lubo_ui.cpp::syncApi()` und `drawScreen()`, dann `lubo_renderer::draw()`. Erst `DisplayResult.completed` erlaubt dem Controller, den Auftrag abzuschließen und eine angezeigte Eingangssequenz zu quittieren.

## Stärken: Was du beim Ausbau erhalten solltest

| Entscheidung | Nutzen | Erhalten beim Umbau |
| --- | --- | --- |
| Verschlüsseltes Pending vor dem POST speichern | Ein unklarer Netzwerkausgang oder Neustart erfordert keine neue Nachrichtenkennung. | Dasselbe Paket inklusive UUID und Nonce für Wiederholungen behalten. |
| Eindeutigkeit pro Absender und Clientkennung | Gleichzeitige oder wiederholte Übertragungen erzeugen keinen zweiten Datensatz. | Den eindeutigen Index und vollständigen Paketvergleich nicht durch bloßen Textvergleich ersetzen. |
| Nachricht und Sequenzzähler in einer Transaktion | Ein Empfangscursor überspringt keine später sichtbar werdende frühere Nachricht. | Reihenfolgegarantie auch bei anderem Speicher beibehalten. |
| GET-Cursor getrennt von POST-Ergebnissen | Eine Sendebestätigung verdeckt keine dazwischen eingegangene Papa-Nachricht. | Kein `cursor = postResponse.sequence` ergänzen. |
| Verlauf und Cursor in einem NVS-Blob | Nach Stromverlust passen lokaler Ausschnitt und Abrufposition zusammen. | Beide als gemeinsame Sicherungseinheit behandeln. |
| Eigener Tastaturtask und API-Worker | E-Paper-Transfers blockieren nicht das Einlesen jeder Taste und jede Netzwerkanfrage. | Aufgaben-/Datenbesitz respektieren; UI-Modell nicht beliebig aus mehreren Tasks ändern. |
| Begrenzte Pakete und Puffer | Speicherverbrauch und Verarbeitungsgrenzen sind ausdrücklich festgelegt. | Neue Funktionen gegen 512/4096-Byte-Textgrenzen und 8192-Byte-HTTP-Grenzen prüfen. |
| Strikte Serverprüfung und gesperrter Betrieb bei Konfigurationsfehlern | Ungültige Formate und fehlende Datenbank werden nicht unbemerkt akzeptiert. | Testspeicher nur ausdrücklich im Test injizieren. |
| Zustandsmaschinen für Spiel und WLAN | Übergänge sind getrennt prüfbar; Füttern zieht vor Animation dauerhaft ab. | Eine sichtbare Animation darf nicht als alleiniger Nachweis einer gespeicherten Buchung dienen. |

## Schwächen: Auswirkungen und Gegenmaßnahmen

Diese Befunde stammen aus dem Code. Eine mögliche Folge wird als Risiko beschrieben, nicht als bereits beobachteter Fehler ausgegeben.

| Befund | Praktische Grenze | Ausbau |
| --- | --- | --- |
| Ein einzelner Pending-Sendeplatz | Während einer unbestätigten Sendung bleibt die nächste Sendung gesperrt. | Dauerhafte Outbox mit mehreren unabhängigen IDs und einzelnem Abschluss. |
| Neue Sendungen verlangen WLAN | Ein offline geschriebener Entwurf kann aktuell nicht als neue Pending-Nachricht übernommen werden. | Offline-Annahme und sichere Zufallsversorgung gezielt planen; die bestehende Entropiebedingung in `encrypt()` nicht einfach löschen. |
| Sechs RAM-Einträge; Cache höchstens 3584 Bytes | Ältere Chatnachrichten bleiben serverseitig vorhanden, sind auf LuBo aber nicht durch Scrollen nachladbar. | Separaten Abruf älterer Seiten plus begrenzten UI-Puffer entwerfen. |
| Erststart ohne gültigen Cache liest ab null mit `limit=1` | Ein langer Serververlauf verursacht viele einzelne HTTPS-Anfragen. | Speicherverträglichen Initialabruf der letzten Einträge oder größere Seiten mit strengem Antwortbudget planen. |
| API nutzt festes Polling | Bei ruhigem Chat entstehen trotzdem regelmäßig Anfragen; ein Abruf dauert zusätzlich zum Intervall. | Rückstand weiterhin schnell nachladen, bei wiederholten Fehlern begrenzt verzögern; Push ist ein eigener Umbau. |
| Retry nach konstant 15 Sekunden | Anhaltende Probleme werden mit gleichbleibendem Rhythmus erneut versucht. | Begrenztes exponentielles Backoff mit Zufallsstreuung und gezieltem manuellen Retry. |
| Entwurf, Scrollzustand und Briefsymbol-Lesestand liegen im RAM | Ein Neustart erhält den gesicherten Chat, aber nicht jeden Oberflächenzustand. | Nach tatsächlichem Bedarf einzelne Zustände verzögert sichern. |
| Ein gemeinsamer statischer Schlüssel | Alte und neue Inhalte hängen von demselben Schlüssel ab; mehrere Schlüsselversionen sind nicht implementiert. | Schlüsselbund pro keyId, Migration und Verhalten für alte Pending-Pakete vor einem Schlüsselwechsel definieren. |
| GCM-AAD ist leer | Der Tag prüft den Inhalt unter dem gemeinsamen Schlüssel; er bindet nicht unabhängig Absender, Zeit und Reihenfolge. | Falls Metadatenbindung gewünscht ist, das Protokoll versionieren und alle Clients zusammen migrieren. |
| Token und Schlüssel werden in die Firmware eingebunden | Die Zugangswerte liegen im gebauten Image. Aus Git-Ausschluss folgt kein Schutz gegen Auslesen des Geräts. | Geräteschutz und Provisionierung als eigenes Thema behandeln; beim Weitergeben der Firmware den enthaltenen Zugang berücksichtigen. |
| Cache wird beim Empfang häufig neu geschrieben | Der Flash erhält zusätzliche Schreibarbeit pro gesichertem Paket. | Vor Änderung die reale Schreibrate messen und den gewünschten Verlust-/Replaybereich eines gebündelten Checkpoints festlegen. |
| Formgültiges, nicht entschlüsselbares Paket wird im laufenden Cursor verarbeitet | Die UI kann weiter empfangen; ein Cache mit diesem Eintrag wird beim Neustart nicht übernommen. | Einen ausdrücklichen Umgang mit dauerhaft fehlerhaften Paketen und Cache-Sicherung definieren. |
| Renderertransfer bleibt synchron im UI-Task | Die Modultrennung beseitigt das Warten auf das Panel nicht; Tastatur- und API-Worker laufen weiter. | Unnötige Zwischenbilder vermeiden und bei Bedarf eine gesonderte Nebenläufigkeitslösung planen. |
| Feste Pixel-/ASCII-Annahmen | Andere Displays und umfassende Unicode-Eingabe brauchen mehr als einen Fontwechsel. | Zeichenverarbeitung, Messung und Editor gemeinsam umstellen. |
| Server unterstützt genau einen gemeinsamen Chat und zwei Tokens | Mehrere Familien oder unabhängige Unterhaltungen würden Daten und Zähler teilen. | Chatidentität in Zugriffsprüfung, Datenmodell, Indizes, Cursor und Tests einführen. |
| Keine anwendungsseitige Ratebegrenzung oder Verwaltungsrouten | Der Anwendungscode begrenzt Paketgrößen, aber keine Anfragen je Token; Löschen und Aufbewahrung sind nicht umgesetzt. | Geeignete Zugriffs-/Betriebsgrenzen und einen ausdrücklich autorisierten Verwaltungsweg planen. |
| Öffentliche Servertests verwenden einen Fake-Speicher | HTTP-Verhalten ist prüfbar, echte MongoDB-Transaktionen und Netzwerkfehler sind damit nicht belegt. | Separaten Integrationslauf gegen ein isoliertes Test-Replica-Set ergänzen. |

## Was schon umgesetzt ist und was tatsächlich offen ist

Die [PROJEKTPLAN.md](../../PROJEKTPLAN.md) enthält mehrere zeitlich aufeinanderfolgende Berichte. Ältere Absätze nennen WLAN oder API-Anbindung noch als offen, obwohl der neuere Code sie enthält. Für den heutigen Funktionsumfang sind die aktiven Quellen und der neuere LuBo-Abschnitt der [README](../../README.md) maßgeblich. Historische Build-/Gerätenachweise wurden für dieses Handbuch nicht erneut ausgeführt.

| Stand | Aufgabe |
| --- | --- |
| Implementiert | Tastatureingabe über I²C, WLAN-Einrichtung und Wiederverbindung, Chat mit verschlüsseltem Versand und Empfang, Pending-Wiederholung, begrenzter Neustartcache, Papas HTML-Client, Ruhebild, Nachrichtenhinweis, Pferd und dauerhafter Karottenvorrat; Editor, Seitensteuerung und Renderer mit klaren Besitzgrenzen. |
| Explizit noch offen | Inhalte und Regeln der Lernspiele F1–F5 sowie deren tatsächliche Belohnungsvergabe. |
| Für die spätere Fertigstellung vorgesehen | Startvorrat für neu angelegte Pferde-Wallets von 800 auf fünf Karotten ändern. Der aktuelle Nutzerauftrag verlangt weiter 800 in der Testphase. |
| Schnittstelle vorbereitet, Produktfunktion fehlt | `horse_game::awardCarrots()` kann speichern; noch kein Lernspiel ruft sie als Belohnung auf. |
| Sinnvolle technische Verbesserungen | Outbox, ältere Nachrichten nachladen, persistenter Entwurf, gezielte Rückmeldung bei Startfehlern und robustere Provisionierung. |
| Eigene Protokoll-/Produktentscheidungen nötig | Mehrere Chats, Schlüsselwechsel, Metadatenbindung, serverseitige Aufbewahrung, Lesebestätigungen und ein dauerhaft bereitgestellter Papa-Client. |

## Konkreter Weg zum Weiterentwickeln

### Die vorhandene Anwendung weiter benutzen

Für die bestehende Installation kannst du die getrennten Teile so bearbeiten:

1. **LuBo konfigurieren:** `scripts/configure-chat-api.py` erstellt bei der ersten Einrichtung den privaten Header und die JSON-Konfiguration. Der vorhandene Schlüssel muss erhalten bleiben, damit vorhandene Nachrichten lesbar bleiben. Ein später geändertes Token in `server/.env` wird bei bereits existierender JSON-Datei nicht automatisch übernommen; Kapitel 04 erklärt diese Schutz- und Änderungsgrenze.
2. **LuBo bauen:** Im Projektordner `pio run` verwenden. Auf diesem PC liegt die vorhandene ausführbare PlatformIO-Umgebung unter `$env:USERPROFILE\.platformio\penv\Scripts\platformio.exe`. Ein Build verändert die installierte Firmware noch nicht.
3. **Papa verbinden:** [Die lokale Chatseite](../../chat-test/index.html) im Browser öffnen und API-Adresse, Papa-Token aus der eigenen lokalen Serverkonfiguration und `messageKeyHex` aus der eigenen lokalen JSON-Konfiguration eintragen. Kapitel 06 erklärt, was nach Neuladen verloren geht und warum erneut verbunden werden muss.
4. **API bearbeiten:** Im Ordner `server` arbeiten. `.env.example` erklärt die vier Servervariablen; eine bestehende `.env` weiterverwenden. Der gemeinsame Nachrichtenschlüssel ist keine Servervariable. Lokal startet `pnpm exec vercel dev --local` den Hono-Einstieg; dafür wird eine echte MongoDB-Verbindung benötigt.
5. **Zusammengehörige Änderungen erkennen:** Reine Schrift- oder Spieländerungen brauchen normalerweise keine Serveränderung. Änderungen am Paketformat oder an AAD müssen dagegen in ESP, Browser und Servervalidierung zueinander passen. API-Token und Nachrichtenschlüssel haben getrennte Lebenszyklen.

Für die vorhandene Python-Umgebung lautet der Einrichtungsaufruf konkret:

```powershell
& "$env:USERPROFILE\.platformio\penv\Scripts\python.exe" `
  .\scripts\configure-chat-api.py

& "$env:USERPROFILE\.platformio\penv\Scripts\platformio.exe" run
```

Das Konfigurationsskript ist auf die bestehende API-Adresse zugeschnitten und kein frei konfigurierbarer Provisionierungsassistent. Ein Wechsel zu deinem eigenen Server verlangt daher auch eine bewusste Anpassung der Konfiguration und gegebenenfalls des HTTPS-Vertrauensankers. Ein Dateisystem-Upload über PlatformIO ist für den eingebundenen API-Header nicht nötig.

### A. Du willst zuerst eine bestehende Funktion ändern

Nur den zugehörigen Bereich bearbeiten, nicht gleichzeitig Oberfläche, Schlüssel und API-Protokoll. Für Spieltempo `horseClips` und Displaybestätigung ansehen; für Textgröße Mess- und Zeichenfunktionen zusammen ändern; für Ruhezeiten `SleepTimer` und `PollSchedule` getrennt prüfen. Das passende Kapitel nennt genaue Ansatzstellen.

Anschließend die passenden vorhandenen Hosttests aus `tests/` ausführen und `pio run` bauen. Ein Build beweist Übersetzbarkeit, nicht korrekte Verkabelung oder sichtbare Refreshqualität. Ein Upload ist ein eigener Schritt und gehört nicht zu den Dokumentationsprüfungen dieses Handbuchs.

### B. Du willst F1 als erstes Lernspiel nutzen

1. Eine klare Aufgabe und genaues Erfolgskriterium festlegen, etwa eine gelöste Rechenaufgabe mit einmaliger Belohnung.
2. Einen kleinen Spielzustand mit Aufgabe, Eingabe, Ergebnis und Belohnungsstatus definieren.
3. Eine eigene `.h`/`.cpp`-Schnittstelle erstellen und die Quelle in `platformio.ini` aufnehmen.
4. Darstellung in `lubo_renderer.cpp::drawFrame()`, Eingaben im Spielzweig von `lubo_ui.cpp::handleKey()` und laufende Modellupdates in `lubo_ui::update()` anbinden.
5. Karotten über `horse_game::awardCarrots()` erst nach festgestelltem Erfolg vergeben; wiederholtes Enter oder erneutes Öffnen darf dieselbe Belohnung nicht nochmals auslösen.
6. Ruhemodus, Escape, leeren Vorrat, Neustart und einen fehlgeschlagenen NVS-Schreibvorgang in der Spielplanung berücksichtigen.

### C. Du willst mehrere Nachrichten offline vormerken

Die heutige Outbox ist absichtlich nur ein Paket. Für mehrere Einträge braucht es eine dauerhafte Liste mit eigener Kennung und Abschluss je Eintrag. Der UI-Pendingstatus muss von einem bool auf mehrere Einträge erweitert werden. Der Worker sendet geordnet, entfernt nur bestätigte Einträge und verwendet bei jeder Wiederholung dasselbe Paket. Serveridempotenz kann weiterverwendet werden. Zusätzlich muss die neue Offline-Verschlüsselung eine nachweislich geeignete Zufallsquelle erhalten, weil der heutige Krypto-Code WLAN-Verbindung als Voraussetzung der Entropieversorgung fordert.

### D. Du willst Papa einen anderen Client geben

Der HTTP-Vertrag kann von Browser, Desktopprogramm oder Smartphone verwendet werden. Der neue Client benötigt Bearer-Token, gemeinsamen Schlüssel, identisches AES-GCM-Paketformat ohne AAD in Version 1 und stabile Wiederholungskennungen. Web Crypto liefert Ciphertext und Tag gemeinsam; das API-JSON erwartet sie getrennt. Kapitel 06 zeigt das Auftrennen. Für eine gehostete Browserseite muss zusätzlich die auf lokale `Origin: null`-Seiten zugeschnittene CORS-Konfiguration angepasst werden. Eine API-Änderung ist für einen reinen Wechsel der Clientoberfläche nicht nötig, solange der Vertrag eingehalten wird.

### E. Du willst die API erweitern

Zuerst den neuen Vertrag definieren, dann Zod-Regeln und `MessageStore` erweitern, anschließend MongoDB-Implementierung, HTTP-Route und beide Clients. Für ältere Nachrichten wäre ein eigener rückwärts gerichteter Cursor sinnvoll; den vorhandenen Vorwärtscursor weiterhin für neue Nachrichten nutzen. Für mehrere Chats muss auch die Idempotenzidentität und der Sequenzzähler pro Chat betrachtet werden. Eine neue Datenbanktransaktion allein löst keine fehlende Berechtigungsprüfung.

## Wie du Änderungen überprüfst

Die folgenden Befehle sind Nutzungshinweise. Die Dokumentationsprüfung startet weder Geräte noch Server; Editor- und Controllerintegration prüfen die neuen Modulgrenzen mit lokalen Stubs.

```powershell
# Im Projektordner: lokale Modulprüfungen und Firmware-Build
.\scripts\test.ps1

# Zusätzlich die vorhandenen Serverprüfungen
.\scripts\test.ps1 -Server

# Nur Firmware übersetzen, ohne Upload
pio run
```

Im Ordner `server` stehen `pnpm check`, `pnpm test` und `pnpm build` zur Verfügung. Der optionale Gerätetest `scripts/test.ps1 -Device` benötigt vorhandene Nachrichten, einen geschlossenen seriellen Monitor und startet das angeschlossene Gerät zweimal neu. Er flasht nicht und sendet keine Testnachricht. Er ist eine zusätzliche echte Geräteprüfung, kein Ersatz für die gezielte Prüfung einer neuen Funktion.

Für die Dokumentation selbst:

```powershell
& "$env:USERPROFILE\.platformio\penv\Scripts\python.exe" `
  .\docs\code-handbuch\_build\validate_handbook.py
```

Der Prüfer benötigt keine Zugangsdaten und führt keine API-Anfrage aus. Er prüft die Handbuchtabellen gegen die lokalen Quelldateien. Er bewertet nicht automatisch, ob jede deutsche Erklärung fachlich richtig ist; dafür dient die redaktionelle Gegenprüfung am Code.
