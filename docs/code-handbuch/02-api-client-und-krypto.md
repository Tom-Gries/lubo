# 02 – API-Client und Verschlüsselung: jede Quellzeile erklärt

Dieses Kapitel führt durch den Nachrichtenclient im ESP32 und seine Kryptoschnittstelle. Es erklärt den vorhandenen Stand, ohne Firmware oder private Zugangsdaten zu verändern. Lies für den Gesamtzusammenhang zunächst [das Tutorial](../TUTORIAL-LUBO-API.md). Die Quelltabellen geben die tatsächlichen Originalzeilen wieder; Nummern beziehen sich jeweils auf die darüber verlinkte Datei, nicht auf dieses Dokument.

Der Datenfluss lautet: UI-Text → `chat_crypto::encrypt()` → verschlüsseltes `pending` in NVS → Commandqueue → Worker → HTTPS-POST → geprüfte Bestätigung → Eventqueue → lokale Blase bestätigt. Empfang läuft getrennt: GET mit letztem Cursor → Paket-/Metadatenprüfung → GCM-Prüfung → Cacheversuch → Eventqueue → RAM-Verlauf. Eine POST-Sequenz erhöht den GET-Cursor ausdrücklich nicht.

**Leseschlüssel:** `String &` erlaubt eine Ausgabe ohne Rückkopie; `const` verbietet Änderung über diese Referenz. `std::unique_ptr` hat genau einen Besitzer und gibt Speicher beim Verlassen des Gültigkeitsbereichs frei. `std::move` überträgt verwendbare Inhalte statt sie erneut vollständig zu kopieren. `&&` und `||` prüfen von links nach rechts und überspringen nicht mehr benötigte Teilbedingungen. `return false` beendet nur die gerade erläuterte Funktion; was danach passiert, entscheidet ihr Aufrufer.

**Abdeckung:** Enthalten sind alle Zeilen der sechs unten aufgeführten öffentlichen Quelldateien. Leerzeilen und Strukturklammern haben eigene Einträge. Nur der öffentliche PEM-Zertifikatskörper wird als Datenblock erklärt; seine Originalzeilen stehen dennoch einzeln in der Tabelle. Der private `include/chat_api_local.h`, `data/chat-api.json` und `.env` sind absichtlich nicht Bestandteil der Untersuchung.

## Belastbare Stärken

| Stärke | Fundstelle und praktische Wirkung |
| --- | --- |
| Paket vor Netzwerk dauerhaft sichern | `chat_api.cpp:722–757`, insbesondere 738: Erst verschlüsseln und NVS prüfen, dann Workerauftrag und lokale Blase übernehmen. Der Entwurf wird bei normalem Annahmefehler nicht als gesendet behandelt. |
| Wiederholung unverändert | `chat_api.cpp:418–464`: Die UUID, Nonce und verschlüsselten Bytes bleiben über Verbindungsfehler und Neustarts gleich. Zusammen mit Serveridempotenz verhindert dies doppelte Speicherung. |
| Getrennte Aufgaben | `chat_api.cpp:526–602` und `685–711`: Blockierende HTTPS-Arbeit liegt im Worker, die UI übernimmt Nachrichten über Queues. Die langsame Displayausgabe muss selbst keine HTTPS-Anfrage ausführen. |
| Defensive Antwortprüfung | `chat_api.cpp:159–211`, `231–239`, `284–309`, `466–524`: Körpergrößen, Zahlengrenzen, Feldsatz, Reihenfolge und Cursorzusammenhang werden geprüft. |
| Neustartfester Cursorverbund | `chat_api.cpp:311–416`: Cache und Cursor stehen in einem Blob. Der nächste Start akzeptiert nur einen vollständig konsistenten, entschlüsselbaren Schnappschuss. |
| Authentifizierte Verschlüsselung | `chat_crypto.cpp:169–248`: AES-256-GCM prüft den Inhalt; neue Nonces kommen aus dem ESP-Zufallsgenerator. Empfang gibt nur nach Tag- und Textprüfung regulären Text frei. |
| Fehlerarme Besitzverwaltung | `chat_crypto.cpp:24–39` und `chat_api.cpp:50`, `542`, `690`: RAII reduziert Lecks auf Fehlerpfaden; temporäre Krypto-Bytepuffer werden ausdrücklich überschrieben. |

## Grenzen und belegte Schwächen

| Befund | Fundstelle und Folge |
| --- | --- |
| Metadaten sind nicht durch GCM gebunden | `chat_crypto.cpp:194`, `243`: AAD ist leer. Ein gültiger Tag bestätigt den verschlüsselten Inhalt unter dem gemeinsamen Schlüssel, nicht Absender, Sequenz oder Zeitpunkt. `authenticated=true` sollte deshalb nicht als unabhängige kryptografische Absenderprüfung verstanden werden. |
| Beide Teilnehmer teilen einen Schlüssel | `chat_crypto.cpp:20–22`, `149–166`: Der aktuelle Client kennt eine einzige Schlüsselkennung. Es gibt keine Schlüsselrotation, keine Zuordnung alter Schlüssel und keine getrennte Signatur je Teilnehmer. |
| Geheimnisse stehen in der Firmware | `chat_api.cpp:24–29`, `190`, `622`: Token und Schlüssel kommen aus Buildmakros. Dieser Code zeigt keine Flashverschlüsselung oder hardwaregestützte Schlüsselablage. Temporäre SecureBuffer schützen nicht automatisch Arduino-Strings oder die gesamte Firmware gegen Auslesen. |
| Ausstehendes Paket hat keinen Cache-Scope | `chat_api.cpp:632–667` gegenüber `247–274`: Die History ist an Adresse/Token/Schlüsseltext gebunden; pending wird lediglich mit dem aktuellen Schlüssel entschlüsselt. Bei geänderter Adresse oder Token und gleichem Nachrichtenschlüssel könnte eine alte Sendung an die neue Konfiguration gehen. Ein Schlüsselwechsel blockiert eine unlesbare alte Sendung bewusst. |
| Dauerhafte Protokollfehler werden ebenfalls wiederholt | `chat_api.cpp:213–223`, `592–598`: 400, 401 und 409 erhalten keinen eigenen terminalen Zustand mit Korrektur- oder Abbruchaktion; alle offenen Pakete werden nach 15 Sekunden erneut versucht. |
| Cacheerfolg ist keine Voraussetzung des Laufzeitcursors | `chat_api.cpp:518–520`: Empfang läuft bei Cachefehler weiter. Nach Neustart kann der ältere gespeicherte Cursor zu erneutem Abruf führen; das ist eine bewusste Wiederherstellungsstrategie, keine Garantie, dass die letzte Anzeige bereits persistiert ist. |
| Unlesbares Paket wird im laufenden Empfang übersprungen | `chat_api.cpp:515–520`: Die UI zeigt Ersatztext und der Laufzeitcursor steigt. Beim späteren Start verwirft `loadCache()` einen Cache mit nicht entschlüsselbarem Eintrag vollständig (347–349). Ein korrigierter Schlüssel erfordert damit eine passende Wiederanlaufstrategie. |
| Begrenzter Verlauf und begrenzter Versand | `chat_api.cpp:34–36`, `724–726`: Sechs sichtbare Nachrichten und 3584 Cachebytes ergeben keinen vollständigen Offlineverlauf. Nur eine Sendung kann offen sein; ohne WLAN wird auch keine neue Offline-Sendung angenommen. |
| Worker kann an voller Ereignisqueue warten | `chat_api.cpp:124`, `668`, `688`: Vier Eventplätze und portMAX_DELAY schützen vor still verworfenen Ereignissen, können aber bei dauerhaft nicht bedienter UI den Worker blockieren. |
| TLS hängt an Uhr und festem Vertrauensanker | `chat_api.cpp:181`, `560–576`: Ohne brauchbare Uhrzeit wird nicht verbunden. Ein Wechsel der Server-Zertifikatskette kann ein Firmware-/CA-Update nötig machen. Die Mindestzeitprüfung erkennt nicht jede falsch gesetzte Uhr. |
| Bestätigungsprüfung ist nicht vollständig symmetrisch | `chat_api.cpp:429–435`: POST prüft Absender, positive Sequenz und fünf Stringfelder, aber nicht ausdrücklich `encryptionVersion`, `id` oder `createdAt` wie storedPacket. Das ist bei vertragsgetreuem Server ausreichend für die lokale Blase, aber schwächer als die GET-Paketprüfung. |

## Weiternutzung und offene Arbeit

Der vorhandene Client lässt sich als kleines, verschlüsseltes Zwei-Personen-Postfach weiterverwenden. Ein zusätzlicher Client muss AES-256-GCM mit 32-Byte-Schlüssel, 12-Byte-Nonce, 16-Byte-Tag, normalem kanonischem Base64 und **keiner AAD** verwenden. `keyId` muss in diesem Client `shared-key-v1` sein. Jede neue Nachricht erhält eine neue UUID und neue Nonce; Transportwiederholungen verwenden das gespeicherte vollständige Paket. API-Token und Nachrichtenschlüssel bleiben unterschiedliche Einstellungen.

Die folgenden Punkte sind **Vorschläge für spätere Änderungen**, keine bereits vorhandenen Fähigkeiten:

1. Pending um einen Konfigurations-Scope ergänzen und bei Änderungen einen bewussten Export-/Verwerfungs-/Neuübertragungsablauf anbieten. Die konkrete Lücke liegt zwischen `makeCacheScope()` und `begin()` beim Laden von pending.
2. Für Schlüsselrotation einen neuen versionierten Vertrag und ein Schlüsselverzeichnis entwerfen. Wird AAD eingeführt, müssen ESP und Papa-Client gleichzeitig dasselbe AAD-Byteformat und dieselbe Paketversion benutzen; einfach nur auf einer Seite AAD hinzuzufügen bricht Entschlüsselung.
3. Vorübergehende Netzwerkfehler von korrigierbaren 401/400 und Konflikten 409 trennen. Nutzer sollten einen konkreten Fehler beheben können, ohne dass derselbe ungültige POST endlos wiederholt wird.
4. Falls Offline-Schreiben gewünscht ist, eine echte dauerhaft gespeicherte Outbox mit Kapazitätsgrenze und Zuständen ergänzen. Dazu muss die Entropieversorgung ohne die bisherige WLAN-Annahme ausdrücklich geklärt werden; die vorhandene Prüfung darf nicht gedankenlos entfernt werden.
5. Cache-/Queuefehler und Neustartgrenzen mit Fault-Injection prüfen: Ausfall vor/nach Pending-Schreiben, Server-Commit ohne Antwort, fehlgeschlagene Pending-Löschung, volle Queue, NVS-Schreibfehler, ungültige GET-Hülle und zu große Einzelpakete. Die Tabellen erklären vorhandene Fehlerpfade, sie ersetzen keinen ausgeführten Fehlerfalltest.
6. Einen CA-/Firmware-Aktualisierungsweg und messbare Heap-/NVS-Budgets festlegen. Jede empfangene Nachricht kann einen Cacheblob schreiben (`cacheReceived`); die nötige Lebensdauer und das tatsächliche Schreibvolumen wurden in dieser Dokumentationsarbeit nicht gemessen.

**Prüfstatus dieses Kapitels:** Der Generator prüft die lückenlose Zuordnung aller Originalzeilen sowie unveränderte Codewiedergabe. Er führt keine Hardwaretests aus und verändert weder NVS noch Firmware. Die Zeilenkommentare sind eine Codeanalyse, kein Nachweis einer aktuellen Server-, WLAN- oder Atlasverbindung.

## Zeilenweise Quellführung


## Datei: src/chat_api.cpp

[Originalquelle](../../src/chat_api.cpp), Originalzeilen 1–771. SHA-256 (LF-normalisiert): `35f849d120b8eabc61a1db7ed76cd2aa8f0a88abf058f320d3896c32de00d4c8`.


#### Abhängigkeiten und Buildkonfiguration

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#include "chat_api.h"</code> | Bindet die öffentlichen API-Typen und Funktionsdeklarationen ein. |
| 2 | <code>#include "chat_crypto.h"</code> | Bindet die Ver- und Entschlüsselungsschnittstelle ein. |
| 3 | <code>#include "chat_poll_schedule.h"</code> | Bindet den Worker-Abrufzeitplan für Wach- und Ruhemodus ein. |
| 4 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 5 | <code>#include &lt;HTTPClient.h&gt;</code> | Bindet den HTTP-Client für GET, POST und Antworttransfer ein. |
| 6 | <code>#include &lt;Preferences.h&gt;</code> | Bindet NVS-Zugriff für Pendingpaket und Verlaufscache ein. |
| 7 | <code>#include &lt;WiFi.h&gt;</code> | Bindet den tatsächlichen WLAN-Verbindungszustand ein. |
| 8 | <code>#include &lt;WiFiClientSecure.h&gt;</code> | Bindet TLS-Sockets mit Zertifikatsprüfung ein. |
| 9 | <code>#include &lt;cJSON.h&gt;</code> | Bindet JSON-Bäume, Feldprüfung und kompakte Serialisierung ein. |
| 10 | <code>#include &lt;freertos/FreeRTOS.h&gt;</code> | Bindet FreeRTOS-Grundtypen und Ergebniswerte ein. |
| 11 | <code>#include &lt;freertos/queue.h&gt;</code> | Bindet Task-übergreifende Zeigerqueues ein. |
| 12 | <code>#include &lt;freertos/task.h&gt;</code> | Bindet Hintergrundtask und kooperatives Warten ein. |
| 13 | <code>#include &lt;mbedtls/sha256.h&gt;</code> | Bindet SHA-256 für die Konfigurationsbindung des Caches ein. |
| 14 | <code>#include &lt;cmath&gt;</code> | Bindet isfinite und floor zur sicheren Prüfung von JSON-Zahlen ein. |
| 15 | <code>#include &lt;atomic&gt;</code> | Bindet die atomare Ruhemodusübergabe zwischen UI und Worker ein. |
| 16 | <code>#include &lt;cstring&gt;</code> | Bindet C-Stringvergleich, Längen und Byteprüfungen ein. |
| 17 | <code>#include &lt;initializer_list&gt;</code> | Bindet die festen Listen bei Konfigurations- und Paketfeldvergleichen ein. |
| 18 | <code>#include &lt;memory&gt;</code> | Bindet automatische Besitzverwaltung von JSON, Ereignissen und Bytepuffern ein. |
| 19 | <code>#include &lt;new&gt;</code> | Bindet std::nothrow für explizit prüfbare Allokationsfehler ein. |
| 20 | <code>#include &lt;time.h&gt;</code> | Bindet Systemzeit als Voraussetzung der TLS-Zertifikatsprüfung ein. |
| 21 | <code>#include &lt;utility&gt;</code> | Bindet Move und Swap für Nachrichten ohne unnötige Stringkopien ein. |
| 22 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 23 | <code>#include "chat_api_ca.h"</code> | Bindet den öffentlichen mitkompilierten TLS-Vertrauensanker ein. |
| 24 | <code>#if __has_include("chat_api_local.h")</code> | Prüft beim Kompilieren, ob der private Konfigurationsheader existiert; seine Werte werden nicht zur Laufzeit von einem Dateisystem geladen. |
| 25 | <code>#include "chat_api_local.h"</code> | Bindet bei vorhandenem Header API-Adresse, Gerätetoken und Nachrichtenschlüssel in die Firmware ein. |
| 26 | <code>#else</code> | Beginnt den Ersatzfall für einen fehlenden privaten Header. |
| 27 | <code>#define LUBO_API_URL "https://lubo-lake.vercel.app"</code> | Setzt im Ersatzfall nur die öffentliche API-Adresse; dies ist noch keine vollständige Zugangskonfiguration. |
| 28 | <code>#define LUBO_DEVICE_API_TOKEN ""</code> | Lässt das Gerätetoken leer, damit `begin()` ohne lokale Einrichtung keine API-Verbindung startet. |
| 29 | <code>#define LUBO_MESSAGE_KEY_HEX ""</code> | Lässt den Nachrichtenschlüssel leer; `chat_crypto::configure()` wird diese Konfiguration ablehnen. |
| 30 | <code>#endif</code> | Beendet die bedingte Einbindung der Konfiguration. |
| 31 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Interner Zustand und Queueprotokoll

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 32 | <code>namespace</code> | Beginnt den anonymen Namensraum: Hilfstypen, Funktionen und Variablen bleiben auf diese Übersetzungseinheit beschränkt. |
| 33 | <code>{</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 32: <code>namespace</code>. |
| 34 | <code>  constexpr size_t kHistorySize = 6;</code> | Begrenzt den sichtbaren RAM-Verlauf und den Cache auf höchstens sechs Nachrichten. |
| 35 | <code>  constexpr size_t kMaxResponseBytes = 8192;</code> | Begrenzt den dekodierten HTTP-Antwortkörper auf 8192 Bytes; dies begrenzt nicht pauschal den gesamten Heapverbrauch. |
| 36 | <code>  constexpr size_t kMaxCacheBytes = 3584;</code> | Begrenzt den serialisierten Verlaufscache auf 3584 Bytes; Base64 und Metadaten zählen mit. |
| 37 | <code>  constexpr uint32_t kRetryMs = 15000;</code> | Legt 15 Sekunden Abstand für die nächste automatische Wiederholung einer ausstehenden Sendung fest. |
| 38 | <code>  constexpr char kStorage[] = "chat-api";</code> | Benennt den NVS-Namensraum für Chatdaten; WLAN- und Pferdedaten verwenden andere Namensräume. |
| 39 | <code>  constexpr char kPending[] = "pending";</code> | Benennt den NVS-Schlüssel für das exakt wiederzuverwendende ausgehende Paket. |
| 40 | <code>  constexpr char kHistory[] = "history-v1";</code> | Benennt den NVS-Schlüssel für einen Cache-Schnappschuss aus Verlauf und Cursor. |
| 41 | <code>  enum class EventKind { Status, Received, Sent };</code> | Unterscheidet reine Statusmeldungen, empfangene Nachrichten und bestätigte Sendungen für die UI-Queue. |
| 42 | <code>  struct ApiEvent</code> | Definiert das vom Worker erzeugte Ereignis; die Queue transportiert später einen Zeiger darauf. |
| 43 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 42: <code>struct ApiEvent</code>. |
| 44 | <code>    EventKind kind = EventKind::Status;</code> | Initialisiert neue Ereignisse als Statusereignis, solange der Erzeuger keinen anderen Typ setzt. |
| 45 | <code>    chat_api::State state = chat_api::State::Connecting;</code> | Gibt einem Statusereignis zunächst den Zustand Connecting. |
| 46 | <code>    String status;</code> | Hält den menschenlesbaren Statustext für die Oberfläche. |
| 47 | <code>    chat_api::Message message;</code> | Hält die Nutzdaten eines Received- oder Sent-Ereignisses. |
| 48 | <code>  };</code> | Beendet den in Zeile 43 geöffneten Block für <code>struct ApiEvent</code>. Das Semikolon schließt zugleich die Typdefinition ab. |
| 49 | <code>  struct Command { bool send = false; String packet; };</code> | Definiert einen Workerauftrag: `send=true` enthält ein fertiges Paket; `send=false` fordert einen früheren Versuch an. |
| 50 | <code>  using Json = std::unique_ptr&lt;cJSON, decltype(&amp;cJSON_Delete)&gt;;</code> | Verbindet einen cJSON-Zeiger mit automatischem `cJSON_Delete`; JSON-Bäume werden bei Scope-Ende freigegeben. |
| 51 | <code>  QueueHandle_t events = nullptr;</code> | Speichert das Handle der Worker-zu-UI-Queue; nullptr bedeutet noch nicht eingerichtet. |
| 52 | <code>  QueueHandle_t commands = nullptr;</code> | Speichert das Handle der UI-zu-Worker-Queue für Sende- und Wiederholungsaufträge. |
| 53 | <code>  chat_api::State currentState = chat_api::State::NotConfigured;</code> | Hält den von der UI lesbaren Zustand; initial darf noch keine Verbindung angenommen werden. |
| 54 | <code>  String currentStatus = "API-Zugang fehlt.";</code> | Gibt beim Start ohne gültige Konfiguration eine passende Erklärung zurück. |
| 55 | <code>  bool pendingMessage = false;</code> | Merkt UI-seitig, ob genau eine noch nicht abgeschlossene Sendung existiert. |
| 56 | <code>  uint32_t confirmedSends = 0;</code> | Zählt in dieser Laufzeitsitzung lokal abgeschlossene Sendungen; der Wert wird nicht in NVS gespeichert. |
| 57 | <code>  uint32_t changes = 0;</code> | Revisionszähler: Die Oberfläche kann Änderungen erkennen, ohne alle Nachrichten ständig zu vergleichen. |
| 58 | <code>  uint64_t incomingSequence = 0;</code> | Hält die höchste bekannte eingehende Papa-Sequenz unabhängig vom begrenzten sichtbaren Verlauf. |
| 59 | <code>  chat_api::Message history[kHistorySize];</code> | Reserviert sechs Message-Objekte für den RAM-Verlauf. |
| 60 | <code>  size_t historyCount = 0;</code> | Zählt die aktuell belegten Plätze im RAM-Verlauf. |
| 61 | <code>  const chat_api::Message emptyMessage;</code> | Bietet ein stabiles leeres Ersatzobjekt für ungültige Nachrichtenindizes. |
| 62 | <code>  String outbound;</code> | Hält im Worker das verschlüsselte ausstehende Paket für identische POST-Wiederholungen. |
| 63 | <code>  String baseUrl;</code> | Hält die normalisierte Basisadresse ohne abschließende Schrägstriche. |
| 64 | <code>  chat_api::State workerState = chat_api::State::NotConfigured;</code> | Merkt den zuletzt vom Worker gemeldeten Zustand; getrennt vom durch update gepflegten UI-Zustand. |
| 65 | <code>  String workerStatus;</code> | Merkt den zuletzt gemeldeten Workertext, um identische Statusereignisse zu unterdrücken. |
| 66 | <code>  // Populated before the worker starts; only the worker changes it afterwards.</code> | Dokumentiert die Besitzregel: Der Startcode füllt den Cache, nach Taskstart verändert ihn ausschließlich der Worker. |
| 67 | <code>  Json cachedPackets(nullptr, cJSON_Delete);</code> | Verwaltet den JSON-Arraybaum der zuletzt empfangenen verschlüsselten Pakete automatisch. |
| 68 | <code>  String cacheScope;</code> | Hält den SHA-256-Scope, der Cache und Clientkonfiguration zusammenbindet. |
| 69 | <code>  uint64_t workerStartCursor = 0;</code> | Übergibt den beim Start wiederhergestellten GET-Cursor an den erst später gestarteten Worker. |
| 70 | <code>  uint32_t cacheFailures = 0;</code> | Zählt übersprungene Cache-Schreib- oder Speicheroperationen nur für die serielle Diagnose. |
| 71 | <code>  bool firstPoll = true;</code> | Sorgt dafür, dass nur der erste GET dieses Starts die zusätzliche Startdiagnose ausgibt. |
| 72 | <code>  std::atomic&lt;bool&gt; restModeRequested{false};</code> | Übergibt die Ruhemodusanforderung atomar von der UI an den Worker; verhindert einen Datenwettlauf für dieses Flag. |
| 73 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Fälligkeit und begrenzter RAM-Verlauf

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 74 | <code>  bool due(uint32_t when) { return when == 0 &#124;&#124; static_cast&lt;int32_t&gt;(millis() - when) &gt;= 0; }</code> | Behandelt 0 als sofort fällig und vergleicht andere millis-Deadlines per vorzeichenbehafteter Differenz; dies verträgt den Zählerüberlauf bei kurzen Intervallen. |
| 75 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 76 | <code>  size_t findMessage(bool fromPapa, const String &amp;clientMessageId)</code> | Sucht einen Verlaufseintrag anhand von Teilnehmerseite und clientMessageId; gleichlautende Kennungen beider Teilnehmer bleiben getrennt. |
| 77 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 76: <code>size_t findMessage(bool fromPapa, const String &amp;clientMessageId)</code>. |
| 78 | <code>    for (size_t i = 0; i &lt; historyCount; ++i)</code> | Durchläuft nur die tatsächlich belegten RAM-Nachrichten. |
| 79 | <code>      if (history[i].fromPapa == fromPapa &amp;&amp; history[i].clientMessageId == clientMessageId)</code> | Verlangt sowohl denselben Absender als auch dieselbe Clientkennung, damit eine Bestätigung die richtige Blase aktualisiert. |
| 80 | <code>        return i;</code> | Gibt den gefundenen Arrayindex zurück. |
| 81 | <code>    return historyCount;</code> | Verwendet historyCount als Nicht-gefunden-Markierung, also einen Index direkt hinter dem belegten Bereich. |
| 82 | <code>  }</code> | Beendet den in Zeile 77 geöffneten Block für <code>size_t findMessage(bool fromPapa, const String &amp;clientMessageId)</code>. |
| 83 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 84 | <code>  bool messageBefore(const chat_api::Message &amp;left, const chat_api::Message &amp;right)</code> | Vergleicht zwei Nachrichten für die Anzeigeordnung. |
| 85 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 84: <code>bool messageBefore(const chat_api::Message &amp;left, const chat_api::Message &amp;right)</code>. |
| 86 | <code>    if (left.pending != right.pending) return !left.pending;</code> | Sortiert bestätigte Nachrichten vor ausstehenden; eine noch nicht sequenzierte lokale Sendung bleibt am Ende. |
| 87 | <code>    return left.sequence &lt; right.sequence;</code> | Ordnet Nachrichten mit gleichem Pending-Status nach der serverseitigen Sequenz. |
| 88 | <code>  }</code> | Beendet den in Zeile 85 geöffneten Block für <code>bool messageBefore(const chat_api::Message &amp;left, const chat_api::Message &amp;right)</code>. |
| 89 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 90 | <code>  void sortHistory()</code> | Sortiert den kleinen RAM-Verlauf direkt im Array. |
| 91 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 90: <code>void sortHistory()</code>. |
| 92 | <code>    for (size_t i = 1; i &lt; historyCount; ++i)</code> | Beginnt beim zweiten Element; ein einzelnes erstes Element ist bereits sortiert. |
| 93 | <code>      for (size_t j = i; j &gt; 0 &amp;&amp; messageBefore(history[j], history[j - 1]); --j)</code> | Verschiebt das aktuelle Element schrittweise nach links, solange es laut messageBefore vor seinem Vorgänger stehen muss. |
| 94 | <code>        std::swap(history[j], history[j - 1]);</code> | Vertauscht benachbarte Message-Objekte; Text und Metadaten bewegen sich gemeinsam. |
| 95 | <code>  }</code> | Beendet den in Zeile 91 geöffneten Block für <code>void sortHistory()</code>. |
| 96 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 97 | <code>  void upsertMessage(chat_api::Message &amp;&amp;message)</code> | Übernimmt eine Nachricht per Move in den Verlauf: vorhandenen Eintrag ersetzen oder neuen hinzufügen. |
| 98 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 97: <code>void upsertMessage(chat_api::Message &amp;&amp;message)</code>. |
| 99 | <code>    if (message.fromPapa &amp;&amp; !message.pending &amp;&amp; message.sequence &gt; incomingSequence)</code> | Nur bestätigte Papa-Nachrichten mit höherer Sequenz dürfen den eingehenden Höchststand erhöhen. |
| 100 | <code>      incomingSequence = message.sequence;</code> | Merkt die neue eingehende Sequenz bereits vor einer möglichen Begrenzung des sichtbaren Verlaufs. |
| 101 | <code>    const size_t existing = findMessage(message.fromPapa, message.clientMessageId);</code> | Prüft über Absender und Clientkennung, ob die Nachricht bereits als lokale Blase existiert. |
| 102 | <code>    if (existing &lt; historyCount)</code> | Unterscheidet Aktualisierung eines vorhandenen Eintrags vom Einfügen. |
| 103 | <code>      history[existing] = std::move(message);</code> | Ersetzt den vorhandenen Eintrag ohne zusätzliche Blase; Move überträgt den Textspeicher. |
| 104 | <code>    else</code> | Beginnt den Fall einer bisher nicht im RAM-Verlauf enthaltenen Nachricht. |
| 105 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 104: <code>else</code>. |
| 106 | <code>      if (historyCount == kHistorySize)</code> | Muss bei sechs belegten Plätzen zunächst Platz schaffen. |
| 107 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 106: <code>if (historyCount == kHistorySize)</code>. |
| 108 | <code>        // Confirmed entries are sorted first. Never evict the unsent local packet.</code> | Erklärt die Verdrängungsregel: bestätigte Einträge dürfen weichen, das ungesendete lokale Paket bleibt. |
| 109 | <code>        size_t oldest = 0;</code> | Startet die Suche nach dem ältesten verdrängbaren Eintrag. |
| 110 | <code>        while (oldest &lt; historyCount &amp;&amp; history[oldest].pending) ++oldest;</code> | Überspringt Pending-Einträge; gewöhnlich stehen bestätigte Einträge durch die Sortierung bereits zuerst. |
| 111 | <code>        if (oldest == historyCount) return;</code> | Bricht ab, falls alle vorhandenen Einträge ausstehend wären und keiner verdrängt werden darf. |
| 112 | <code>        if (!message.pending &amp;&amp; message.sequence &lt;= history[oldest].sequence) return;</code> | Ignoriert eine bestätigte Nachricht, die nicht neuer als der älteste sichtbare bestätigte Eintrag ist. |
| 113 | <code>        for (size_t i = oldest + 1; i &lt; historyCount; ++i)</code> | Durchläuft die nach der Löschstelle verbleibenden Elemente. |
| 114 | <code>          history[i - 1] = std::move(history[i]);</code> | Schiebt die nachfolgenden Einträge einen Platz nach links, ohne ihre Strings unnötig zu kopieren. |
| 115 | <code>        --historyCount;</code> | Verringert nach dem Verdrängen die Zahl belegter Plätze. |
| 116 | <code>      }</code> | Beendet den in Zeile 107 geöffneten Block für <code>if (historyCount == kHistorySize)</code>. |
| 117 | <code>      history[historyCount++] = std::move(message);</code> | Übernimmt die neue Nachricht in den freien Endplatz und zählt diesen als belegt. |
| 118 | <code>    }</code> | Beendet den in Zeile 105 geöffneten Block für <code>else</code>. |
| 119 | <code>    sortHistory();</code> | Stellt nach Einfügen oder Ersetzen die Reihenfolge bestätigter und ausstehender Nachrichten wieder her. |
| 120 | <code>  }</code> | Beendet den in Zeile 98 geöffneten Block für <code>void upsertMessage(chat_api::Message &amp;&amp;message)</code>. |
| 121 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Ereignisübergabe und Status

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 122 | <code>  void emit(ApiEvent *event)</code> | Übergibt ein heapallokiertes Ereignis an die UI; nach erfolgreichem Versand besitzt die UI den Zeiger. |
| 123 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 122: <code>void emit(ApiEvent *event)</code>. |
| 124 | <code>    if (event &amp;&amp; xQueueSend(events, &amp;event, portMAX_DELAY) != pdTRUE) delete event;</code> | Wartet mit portMAX_DELAY auf Queueplatz; bei einem Queuefehler wird das Ereignis gelöscht. Eine nicht mehr bediente UI kann den Worker hier blockieren. |
| 125 | <code>  }</code> | Beendet den in Zeile 123 geöffneten Block für <code>void emit(ApiEvent *event)</code>. |
| 126 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 127 | <code>  void status(chat_api::State state, const char *description)</code> | Meldet einen geänderten Workerzustand samt Text an die UI. |
| 128 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 127: <code>void status(chat_api::State state, const char *description)</code>. |
| 129 | <code>    if (workerState == state &amp;&amp; workerStatus == description) return;</code> | Unterdrückt doppelte Statusmeldungen, wenn sowohl Zustand als auch Text gleich geblieben sind. |
| 130 | <code>    ApiEvent *event = new (std::nothrow) ApiEvent;</code> | Reserviert ein Ereignis ohne Ausnahme; bei Heapmangel liefert new nullptr. |
| 131 | <code>    if (!event) return;</code> | Kann ohne Ereignisspeicher keinen neuen Status an die UI schicken und beendet die Funktion. |
| 132 | <code>    workerState = state;</code> | Merkt den neuen Zustand auf Workerseite, damit spätere Duplikate erkannt werden. |
| 133 | <code>    workerStatus = description;</code> | Merkt auch den neuen Statustext für den Duplikatvergleich. |
| 134 | <code>    Serial.printf("Chat API state: %u, free heap: %u\n",</code> | Beginnt eine Diagnose mit numerischem Zustand und freiem Heap; Token und Schlüssel werden nicht protokolliert. |
| 135 | <code>                  static_cast&lt;unsigned&gt;(state), ESP.getFreeHeap());</code> | Wandelt den Enumwert in eine druckbare Ganzzahl und fragt den verfügbaren ESP-Heap ab. |
| 136 | <code>    event-&gt;state = state;</code> | Trägt den neuen API-Zustand in das Ereignis ein. |
| 137 | <code>    event-&gt;status = description;</code> | Kopiert die Zustandsbeschreibung in das Ereignis für die UI. |
| 138 | <code>    emit(event);</code> | Stellt das Statusereignis in die Worker-zu-UI-Queue. |
| 139 | <code>  }</code> | Beendet den in Zeile 128 geöffneten Block für <code>void status(chat_api::State state, const char *description)</code>. |
| 140 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Ausstehendes Paket in NVS

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 141 | <code>  bool storePending(const String &amp;packet)</code> | Speichert ein bereits verschlüsseltes Sendepaket vor dessen Übergabe an den Netzwerkworker. |
| 142 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 141: <code>bool storePending(const String &amp;packet)</code>. |
| 143 | <code>    Preferences storage;</code> | Erzeugt einen lokalen NVS-Zugriffshandler. |
| 144 | <code>    if (!storage.begin(kStorage, false)) return false;</code> | Öffnet chat-api schreibbar; bei Öffnungsfehler wird die Sendung nicht angenommen. |
| 145 | <code>    const bool saved = storage.putString(kPending, packet) == packet.length();</code> | Prüft, ob putString exakt so viele Bytes gespeichert hat, wie das Paket enthält. |
| 146 | <code>    storage.end();</code> | Schließt den NVS-Handle unabhängig vom Ergebnis des Schreibens. |
| 147 | <code>    return saved;</code> | Liefert den geprüften Speichererfolg an send zurück. |
| 148 | <code>  }</code> | Beendet den in Zeile 142 geöffneten Block für <code>bool storePending(const String &amp;packet)</code>. |
| 149 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 150 | <code>  bool clearPending()</code> | Entfernt eine lokal abgeschlossene ausstehende Sendung aus NVS. |
| 151 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 150: <code>bool clearPending()</code>. |
| 152 | <code>    Preferences storage;</code> | Erzeugt den NVS-Zugriff für die Löschoperation. |
| 153 | <code>    if (!storage.begin(kStorage, false)) return false;</code> | Bricht mit false ab, falls der Namensraum nicht schreibbar geöffnet werden kann. |
| 154 | <code>    const bool cleared = !storage.isKey(kPending) &#124;&#124; storage.remove(kPending);</code> | Behandelt einen bereits fehlenden Schlüssel als Erfolg; sonst muss remove erfolgreich sein. |
| 155 | <code>    storage.end();</code> | Schließt den NVS-Zugriff nach der Löschprüfung. |
| 156 | <code>    return cleared;</code> | Meldet, ob der Pending-Schlüssel jetzt erfolgreich als erledigt behandelt werden kann. |
| 157 | <code>  }</code> | Beendet den in Zeile 151 geöffneten Block für <code>bool clearPending()</code>. |
| 158 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Begrenzte HTTPS-Anfragen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 159 | <code>  // HTTPClient removes chunk framing while this sink caps the decoded body.</code> | Erklärt die Schutzgrenze: HTTPClient entfernt Chunk-Framing, der eigene Stream begrenzt den daraus entstehenden Körper. |
| 160 | <code>  class LimitedBody : public Stream</code> | Definiert eine Stream-Senke, in die HTTPClient den Antwortkörper schreibt. |
| 161 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 160: <code>class LimitedBody : public Stream</code>. |
| 162 | <code>  public:</code> | Macht die folgenden Stream-Methoden und Prüffelder von request aus zugänglich. |
| 163 | <code>    String body;</code> | Sammelt die übertragenen Antwortbytes in einem Arduino-String. |
| 164 | <code>    bool overflow = false;</code> | Merkt, ob ein Schreibversuch die erlaubte Körpergröße überschritten hat. |
| 165 | <code>    LimitedBody() { body.reserve(kMaxResponseBytes); }</code> | Reserviert möglichst früh Platz für maximal 8192 Körperbytes; reserve allein ist noch kein garantierter Allokationserfolg. |
| 166 | <code>    size_t write(uint8_t value) override { return write(&amp;value, 1); }</code> | Leitet das Schreiben eines einzelnen Bytes auf dieselbe begrenzte Blockmethode um. |
| 167 | <code>    size_t write(const uint8_t *data, size_t count) override</code> | Implementiert die von HTTPClient benutzte Blockschreibmethode. |
| 168 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 167: <code>size_t write(const uint8_t *data, size_t count) override</code>. |
| 169 | <code>      if (count &gt; kMaxResponseBytes - body.length()) { overflow = true; return 0; }</code> | Verweigert einen Block, der zusammen mit bisherigen Bytes 8192 überschreitet; setzt overflow und meldet null angenommene Bytes. |
| 170 | <code>      return body.concat(reinterpret_cast&lt;const char *&gt;(data), count) ? count : 0;</code> | Hängt den Block binär mit expliziter Länge an und meldet bei String-Allokationsfehler null statt eines vorgetäuschten Erfolgs. |
| 171 | <code>    }</code> | Beendet den in Zeile 168 geöffneten Block für <code>size_t write(const uint8_t *data, size_t count) override</code>. |
| 172 | <code>    int available() override { return 0; }</code> | Meldet keine lesbaren Eingabedaten, weil dieser Stream nur als Ausgabeziel dient. |
| 173 | <code>    int read() override { return -1; }</code> | Liefert beim Lesen -1, also kein verfügbares Byte. |
| 174 | <code>    int peek() override { return -1; }</code> | Liefert auch beim Vorschauen -1; die Senke stellt keinen Lesepuffer bereit. |
| 175 | <code>    void flush() override {}</code> | Benötigt kein separates Flush, da angenommene Bytes schon im String liegen. |
| 176 | <code>  };</code> | Beendet den in Zeile 161 geöffneten Block für <code>class LimitedBody : public Stream</code>. Das Semikolon schließt zugleich die Typdefinition ab. |
| 177 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 178 | <code>  int request(const String &amp;path, const String *packet, String &amp;body)</code> | Führt GET aus, wenn packet nullptr ist, sonst POST; gibt HTTP- oder interne negative Fehlercodes und den Körper per Referenz zurück. |
| 179 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 178: <code>int request(const String &amp;path, const String *packet, String &amp;body)</code>. |
| 180 | <code>    WiFiClientSecure client;</code> | Erzeugt einen TLS-fähigen Socket für genau diese Anfrage. |
| 181 | <code>    client.setCACert(kChatApiRootCa);</code> | Setzt die mitkompilierte öffentliche Root-CA als Vertrauensanker; Zertifikatsprüfung wird nicht deaktiviert. |
| 182 | <code>    client.setHandshakeTimeout(10);</code> | Begrenzt den TLS-Handshake auf zehn Sekunden gemäß der Socket-API. |
| 183 | <code>    client.setTimeout(10);</code> | Setzt das Socketzeitlimit auf zehn Sekunden. |
| 184 | <code>    HTTPClient http;</code> | Erzeugt das HTTP-Objekt, das den TLS-Socket verwendet. |
| 185 | <code>    http.setConnectTimeout(5000);</code> | Setzt fünf Sekunden Verbindungsaufbauzeitlimit für HTTPClient. |
| 186 | <code>    http.setTimeout(10000);</code> | Setzt zehn Sekunden HTTP-Lesezeitlimit; dies ist kein globales Zehn-Sekunden-Budget der ganzen Funktion. |
| 187 | <code>    http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);</code> | Verbietet automatische Weiterleitungen, sodass der Authorization-Header nicht automatisch einem Redirectziel folgt. |
| 188 | <code>    http.setReuse(false);</code> | Verwendet die Verbindung nicht für die nächste Anfrage erneut; jeder Aufruf baut seinen Socket neu auf. |
| 189 | <code>    if (!http.begin(client, baseUrl + path)) return -1;</code> | Initialisiert HTTP mit TLS und Basisadresse plus Pfad; bei Fehlschlag liefert request -1. |
| 190 | <code>    http.addHeader("Authorization", String("Bearer ") + LUBO_DEVICE_API_TOKEN);</code> | Setzt das Gerätetoken im Bearer-Header; es ist nicht Bestandteil des verschlüsselten JSON-Pakets. |
| 191 | <code>    http.addHeader("Accept", "application/json");</code> | Fordert JSON als Antwortformat an. |
| 192 | <code>    const char *responseHeaders[] = {"Content-Type"};</code> | Legt fest, dass der Antwortheader Content-Type gespeichert werden soll. |
| 193 | <code>    http.collectHeaders(responseHeaders, 1);</code> | Registriert genau diesen einen Antwortheader bei HTTPClient. |
| 194 | <code>    if (packet) http.addHeader("Content-Type", "application/json");</code> | Kennzeichnet einen vorhandenen POST-Körper als application/json; GET erhält keinen solchen Körperheader. |
| 195 | <code>    const int code = packet ? http.POST(*packet) : http.GET();</code> | Sendet je nach Paketzeiger POST mit dem fertigen Paket oder GET ohne Sendepaket. |
| 196 | <code>    if (code &gt; 0)</code> | Liest nur bei einem positiven HTTP-Statuscode einen Antwortkörper; Transportfehler bleiben negative Codes. |
| 197 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 196: <code>if (code &gt; 0)</code>. |
| 198 | <code>      LimitedBody sink;</code> | Erzeugt die größenbegrenzte Senke für den HTTP-Körper. |
| 199 | <code>      const int length = http.getSize();</code> | Liest die bekannte Content-Length oder einen unbekannten Längenwert vom HTTPClient. |
| 200 | <code>      const String type = http.header("Content-Type");</code> | Liest den zuvor registrierten Content-Type der Antwort. |
| 201 | <code>      if (length &gt; static_cast&lt;int&gt;(kMaxResponseBytes) &#124;&#124;</code> | Lehnt bereits angekündigte Körpergrößen über 8192 Bytes ab; weitere Prüfungen folgen in der nächsten Zeile. |
| 202 | <code>          !type.startsWith("application/json") &#124;&#124; http.writeToStream(&amp;sink) &lt; 0 &#124;&#124; sink.overflow)</code> | Verlangt einen mit application/json beginnenden Typ, erfolgreichen Streamtransfer und keinen Überlauf; wegen Kurzschluss wird bei früherem Fehler nicht weitergelesen. |
| 203 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 202: <code>!type.startsWith("application/json") &#124;&#124; http.writeToStream(&amp;sink) &lt; 0 &#124;&#124; sink.overflow)</code>. |
| 204 | <code>        http.end();</code> | Gibt die HTTP-Verbindung auf dem Fehlerpfad explizit frei. |
| 205 | <code>        return -2;</code> | Meldet -2 für unzulässigen Antworttyp, zu großen Körper oder fehlgeschlagenen Körpertransfer. |
| 206 | <code>      }</code> | Beendet den in Zeile 203 geöffneten Block für <code>!type.startsWith("application/json") &#124;&#124; http.writeToStream(&amp;sink) &lt; 0 &#124;&#124; sink.overflow)</code>. |
| 207 | <code>      body = std::move(sink.body);</code> | Übernimmt den erfolgreich begrenzt eingelesenen String per Move in den Ausgabeparameter. |
| 208 | <code>    }</code> | Beendet den in Zeile 197 geöffneten Block für <code>if (code &gt; 0)</code>. |
| 209 | <code>    http.end();</code> | Beendet die HTTP-Anfrage auch auf dem normalen Pfad. |
| 210 | <code>    return code;</code> | Gibt den Statuscode unverändert zurück; fachliche Erfolgsprüfung erfolgt in poll beziehungsweise sendPending. |
| 211 | <code>  }</code> | Beendet den in Zeile 179 geöffneten Block für <code>int request(const String &amp;path, const String *packet, String &amp;body)</code>. |
| 212 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Fehler und JSON-Grundprüfung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 213 | <code>  void requestError(int code)</code> | Übersetzt Transport- und HTTP-Fehler in einen nutzbaren Status und eine technische Diagnose. |
| 214 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 213: <code>void requestError(int code)</code>. |
| 215 | <code>    const char *description = "API nicht erreichbar. Neuer Versuch folgt.";</code> | Wählt zunächst eine allgemeine Erreichbarkeitsmeldung mit Wiederholungsankündigung. |
| 216 | <code>    if (code == 401 &#124;&#124; code == 403) description = "API-Token ungueltig. Zugang pruefen.";</code> | Erklärt 401 und 403 als Problem mit der Zugangsberechtigung. |
| 217 | <code>    else if (code == 409) description = "Nachrichtenkonflikt. Paket bleibt gespeichert.";</code> | Erklärt 409 als Konflikt einer bereits verwendeten Nachrichtenkennung; das Paket bleibt für Diagnose erhalten. |
| 218 | <code>    else if (code == 400 &#124;&#124; code == 413) description = "API lehnt das Nachrichtenformat ab.";</code> | Erklärt 400 und 413 als abgelehntes Format beziehungsweise überschrittene Größenregel. |
| 219 | <code>    else if (code == 503) description = "Nachrichtenserver derzeit nicht verfuegbar.";</code> | Erklärt 503 als vorübergehende Server- oder Speicherverfügbarkeit. |
| 220 | <code>    else if (code == -2 &#124;&#124; code == 200 &#124;&#124; code == 201) description = "Ungueltige API-Antwort. Neuer Versuch folgt.";</code> | Deutet -2 sowie unerwartete Inhalte trotz 200/201 als ungültige API-Antwort statt als erfolgreichen Versand. |
| 221 | <code>    status(chat_api::State::Error, description);</code> | Meldet den gewählten Text im API-Zustand Error an die Oberfläche. |
| 222 | <code>    Serial.printf("Chat API request failed: HTTP %d\n", code);</code> | Schreibt nur den Fehlercode in die serielle Diagnose. |
| 223 | <code>  }</code> | Beendet den in Zeile 214 geöffneten Block für <code>void requestError(int code)</code>. |
| 224 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 225 | <code>  const char *stringField(const cJSON *object, const char *key)</code> | Liest ein benanntes JSON-Stringfeld sicher aus einem Objekt. |
| 226 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 225: <code>const char *stringField(const cJSON *object, const char *key)</code>. |
| 227 | <code>    const cJSON *value = cJSON_GetObjectItemCaseSensitive(object, key);</code> | Sucht das Feld mit exakt passender Groß-/Kleinschreibung. |
| 228 | <code>    return cJSON_IsString(value) &amp;&amp; value-&gt;valuestring ? value-&gt;valuestring : nullptr;</code> | Gibt nur bei echtem String samt valuestring einen Zeiger zurück; sonst nullptr. |
| 229 | <code>  }</code> | Beendet den in Zeile 226 geöffneten Block für <code>const char *stringField(const cJSON *object, const char *key)</code>. |
| 230 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 231 | <code>  bool sequenceField(const cJSON *object, const char *key, uint64_t &amp;sequence)</code> | Liest eine JSON-Sequenzzahl in einen uint64_t-Ausgabeparameter. |
| 232 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 231: <code>bool sequenceField(const cJSON *object, const char *key, uint64_t &amp;sequence)</code>. |
| 233 | <code>    const cJSON *value = cJSON_GetObjectItemCaseSensitive(object, key);</code> | Sucht das Sequenzfeld unter dem übergebenen Schlüssel. |
| 234 | <code>    if (!cJSON_IsNumber(value) &#124;&#124; !std::isfinite(value-&gt;valuedouble) &#124;&#124;</code> | Lehnt Nichtzahlen, NaN und Unendlich ab; cJSON speichert Zahlen als double. |
| 235 | <code>        value-&gt;valuedouble &lt; 0 &#124;&#124; value-&gt;valuedouble &gt; 9007199254740991.0 &#124;&#124;</code> | Verlangt eine nichtnegative Zahl bis zum größten exakt sicheren JavaScript-Integer. |
| 236 | <code>        std::floor(value-&gt;valuedouble) != value-&gt;valuedouble) return false;</code> | Lehnt Bruchteile ab; nach diesen Prüfungen ist die Umwandlung in eine Ganzzahl zulässig. |
| 237 | <code>    sequence = static_cast&lt;uint64_t&gt;(value-&gt;valuedouble);</code> | Übernimmt die geprüfte Zahl als uint64_t. |
| 238 | <code>    return true;</code> | Bestätigt die erfolgreiche Sequenzvalidierung. |
| 239 | <code>  }</code> | Beendet den in Zeile 232 geöffneten Block für <code>bool sequenceField(const cJSON *object, const char *key, uint64_t &amp;sequence)</code>. |
| 240 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Cachefehler und Konfigurationsbindung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 241 | <code>  void cacheFailure(unsigned code)</code> | Zählt und protokolliert Cacheprobleme, ohne den laufenden Nachrichtenempfang anzuhalten. |
| 242 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 241: <code>void cacheFailure(unsigned code)</code>. |
| 243 | <code>    Serial.printf("Chat cache skipped: code=%u, failures=%lu\n", code,</code> | Beginnt die Diagnose mit einem internen Fehlercode und Fehlerzähler. |
| 244 | <code>                  static_cast&lt;unsigned long&gt;(++cacheFailures));</code> | Erhöht cacheFailures vor der Ausgabe und wandelt ihn passend für das Format um. |
| 245 | <code>  }</code> | Beendet den in Zeile 242 geöffneten Block für <code>void cacheFailure(unsigned code)</code>. |
| 246 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 247 | <code>  bool makeCacheScope()</code> | Berechnet die Konfigurationsbindung des Caches aus Adresse, Gerätetoken und Nachrichtenschlüssel. |
| 248 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 247: <code>bool makeCacheScope()</code>. |
| 249 | <code>    mbedtls_sha256_context context;</code> | Reserviert den SHA-256-Zustand lokal auf dem Stack. |
| 250 | <code>    mbedtls_sha256_init(&amp;context);</code> | Initialisiert den Hashkontext vor dem ersten mbedTLS-Aufruf. |
| 251 | <code>    unsigned char digest[32];</code> | Reserviert 32 Bytes für das vollständige SHA-256-Ergebnis. |
| 252 | <code>    const unsigned char separator = 0;</code> | Definiert ein Nullbyte als Trennzeichen, damit verschiedene Teilekombinationen nicht dieselbe Verkettung ergeben. |
| 253 | <code>    int result = mbedtls_sha256_starts_ret(&amp;context, 0);</code> | Startet SHA-256; der zweite Parameter 0 wählt SHA-256 statt SHA-224. |
| 254 | <code>    for (const char *part : {baseUrl.c_str(), LUBO_DEVICE_API_TOKEN, LUBO_MESSAGE_KEY_HEX})</code> | Durchläuft normalisierte API-Adresse, Token und Schlüsseltext in fester Reihenfolge. |
| 255 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 254: <code>for (const char *part : {baseUrl.c_str(), LUBO_DEVICE_API_TOKEN, LUBO_MESSAGE_KEY_HEX})</code>. |
| 256 | <code>      if (result == 0)</code> | Verarbeitet den nächsten Teil nur, wenn der bisherige Hashaufbau fehlerfrei war. |
| 257 | <code>        result = mbedtls_sha256_update_ret(&amp;context,</code> | Führt den Hash mit dem aktuellen Konfigurationsteil fort. |
| 258 | <code>            reinterpret_cast&lt;const unsigned char *&gt;(part), std::strlen(part));</code> | Überträgt genau die Textbytes des aktuellen Teils ohne dessen abschließendes Nullbyte. |
| 259 | <code>      if (result == 0) result = mbedtls_sha256_update_ret(&amp;context, &amp;separator, 1);</code> | Hängt bei weiterhin gültigem Hashzustand das separate Null-Trennbyte an. |
| 260 | <code>    }</code> | Beendet den in Zeile 255 geöffneten Block für <code>for (const char *part : {baseUrl.c_str(), LUBO_DEVICE_API_TOKEN, LUBO_MESSAGE_KEY_HEX})</code>. |
| 261 | <code>    if (result == 0) result = mbedtls_sha256_finish_ret(&amp;context, digest);</code> | Schließt bei Erfolg SHA-256 ab und füllt digest. |
| 262 | <code>    mbedtls_sha256_free(&amp;context);</code> | Gibt den Hashkontext auch nach einem Hashfehler frei. |
| 263 | <code>    if (result != 0) return false;</code> | Verhindert bei Hashfehler die Nutzung eines uninitialisierten oder unvollständigen Scope. |
| 264 | <code>    char hex[65];</code> | Reserviert 64 Hexzeichen plus Stringabschluss für das Hashresultat. |
| 265 | <code>    constexpr char digits[] = "0123456789abcdef";</code> | Definiert die Zeichen zur kleingeschriebenen Hexdarstellung. |
| 266 | <code>    for (size_t i = 0; i &lt; sizeof(digest); ++i)</code> | Wandelt jedes der 32 Hashbytes in zwei Hexzeichen um. |
| 267 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 266: <code>for (size_t i = 0; i &lt; sizeof(digest); ++i)</code>. |
| 268 | <code>      hex[2 * i] = digits[digest[i] &gt;&gt; 4];</code> | Schreibt das obere Halbbyte an die gerade Hexposition. |
| 269 | <code>      hex[2 * i + 1] = digits[digest[i] &amp; 15];</code> | Schreibt das untere Halbbyte an die folgende Position. |
| 270 | <code>    }</code> | Beendet den in Zeile 267 geöffneten Block für <code>for (size_t i = 0; i &lt; sizeof(digest); ++i)</code>. |
| 271 | <code>    hex[64] = '\0';</code> | Beendet den Hexstring nach genau 64 Zeichen. |
| 272 | <code>    cacheScope = hex;</code> | Übernimmt den Scope in den langlebigen Arduino-String. |
| 273 | <code>    return cacheScope.length() == 64;</code> | Prüft über die Länge, ob die Stringübernahme vollständig gelungen ist. |
| 274 | <code>  }</code> | Beendet den in Zeile 248 geöffneten Block für <code>bool makeCacheScope()</code>. |
| 275 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Paketstruktur und Servermetadaten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 276 | <code>  bool exactFields(const cJSON *object, const char *const *names, size_t count)</code> | Prüft ein JSON-Objekt auf genau die erwartete Feldanzahl und alle erforderlichen Feldnamen. |
| 277 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 276: <code>bool exactFields(const cJSON *object, const char *const *names, size_t count)</code>. |
| 278 | <code>    if (!cJSON_IsObject(object) &#124;&#124; cJSON_GetArraySize(object) != static_cast&lt;int&gt;(count)) return false;</code> | Lehnt Nichtobjekte sowie abweichende Feldanzahlen ab; zusätzliche Felder sind damit nicht erlaubt. |
| 279 | <code>    for (size_t i = 0; i &lt; count; ++i)</code> | Geht jeden erwarteten Feldnamen durch. |
| 280 | <code>      if (!cJSON_GetObjectItemCaseSensitive(object, names[i])) return false;</code> | Bricht ab, sobald ein erwarteter Name im Objekt fehlt. |
| 281 | <code>    return true;</code> | Bestätigt den strukturellen Feldsatz; Feldtypen werden erst von Aufrufern geprüft. |
| 282 | <code>  }</code> | Beendet den in Zeile 277 geöffneten Block für <code>bool exactFields(const cJSON *object, const char *const *names, size_t count)</code>. |
| 283 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 284 | <code>  // Only the server's encrypted message fields are eligible for persistence.</code> | Dokumentiert, dass der Cache nur die festgelegten verschlüsselten Serverfelder aufnehmen darf. |
| 285 | <code>  bool storedPacket(const cJSON *packet, uint64_t &amp;sequence, const char *&amp;identity,</code> | Beginnt die Prüfung eines vollständigen Serverpakets und stellt Sequenz und Clientkennung als Ausgaben bereit. |
| 286 | <code>                    bool &amp;fromPapa)</code> | Ergänzt die Referenzausgabe, die den Absender Papa von Luisa unterscheidet. |
| 287 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 286: <code>bool &amp;fromPapa)</code>. |
| 288 | <code>    static const char *const names[] = {"id", "senderId", "sequence", "createdAt",</code> | Beginnt die Liste der zehn erlaubten Serverfelder mit Kennung, Absender, Sequenz und Zeitpunkt. |
| 289 | <code>        "encryptionVersion", "clientMessageId", "keyId", "nonce", "ciphertext", "tag"};</code> | Ergänzt die sechs Felder des verschlüsselten Pakets; zusätzliche Klartextfelder sollen nicht persistiert werden. |
| 290 | <code>    if (!exactFields(packet, names, sizeof(names) / sizeof(names[0]))) return false;</code> | Verlangt exakt diesen Feldsatz, bevor Metadaten ausgewertet werden. |
| 291 | <code>    const char *id = stringField(packet, "id");</code> | Liest die MongoDB-Kennung als String. |
| 292 | <code>    const char *sender = stringField(packet, "senderId");</code> | Liest den Absender als String. |
| 293 | <code>    const char *created = stringField(packet, "createdAt");</code> | Liest den serverseitigen Zeitpunkt als String. |
| 294 | <code>    identity = stringField(packet, "clientMessageId");</code> | Gibt den Zeiger auf die Clientkennung an den Aufrufer weiter. |
| 295 | <code>    if (!id &#124;&#124; std::strlen(id) != 24 &#124;&#124; !sender &#124;&#124; !created &#124;&#124; std::strlen(created) != 24 &#124;&#124;</code> | Verlangt eine 24-stellige Objektkennung sowie vorhandenen Absender und 24 Zeichen langen Zeitpunkt. |
| 296 | <code>        !identity &#124;&#124; std::strlen(identity) != 36 &#124;&#124; !sequenceField(packet, "sequence", sequence) &#124;&#124;</code> | Verlangt eine 36 Zeichen lange Clientkennung und eine geprüfte Ganzzahlsequenz. |
| 297 | <code>        sequence == 0 &#124;&#124; (std::strcmp(sender, "papa") != 0 &amp;&amp; std::strcmp(sender, "luisa") != 0))</code> | Lehnt Sequenz 0 und Absender außer papa oder luisa ab. |
| 298 | <code>      return false;</code> | Beendet die Metadatenprüfung mit false, sobald eine der genannten Bedingungen verletzt ist. |
| 299 | <code>    for (size_t i = 0; i &lt; 24; ++i)</code> | Prüft jede Stelle der 24-stelligen Objektkennung. |
| 300 | <code>      if (!((id[i] &gt;= '0' &amp;&amp; id[i] &lt;= '9') &#124;&#124; (id[i] &gt;= 'a' &amp;&amp; id[i] &lt;= 'f'))) return false;</code> | Erlaubt dort ausschließlich kleingeschriebene Hexziffern; dies entspricht einer MongoDB-ObjectId-Darstellung. |
| 301 | <code>    for (size_t i = 0; i &lt; 24; ++i)</code> | Prüft jede Stelle des 24-stelligen UTC-Zeitstrings. |
| 302 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 301: <code>for (size_t i = 0; i &lt; 24; ++i)</code>. |
| 303 | <code>      const char expected = i == 4 &#124;&#124; i == 7 ? '-' : i == 10 ? 'T' :</code> | Bestimmt die festen ISO-Trennzeichen für Jahr/Monat, Datum/Uhrzeit und die folgenden Positionen. |
| 304 | <code>          i == 13 &#124;&#124; i == 16 ? ':' : i == 19 ? '.' : i == 23 ? 'Z' : '\0';</code> | Ergänzt Doppelpunkte, Millisekundenpunkt und Z; andere Stellen müssen Dezimalziffern sein. |
| 305 | <code>      if (expected ? created[i] != expected : created[i] &lt; '0' &#124;&#124; created[i] &gt; '9') return false;</code> | Lehnt falsche Trennzeichen oder Nichtziffern ab; eine vollständige Kalenderprüfung etwa des Monats erfolgt hier nicht. |
| 306 | <code>    }</code> | Beendet den in Zeile 302 geöffneten Block für <code>for (size_t i = 0; i &lt; 24; ++i)</code>. |
| 307 | <code>    fromPapa = std::strcmp(sender, "papa") == 0;</code> | Setzt die Absenderausgabe auf true für papa und false für luisa. |
| 308 | <code>    return true;</code> | Bestätigt die geprüfte äußere Paketstruktur; Entschlüsselung ist ein separater Schritt. |
| 309 | <code>  }</code> | Beendet den in Zeile 287 geöffneten Block für <code>bool &amp;fromPapa)</code>. |
| 310 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Verlauf aus NVS wiederherstellen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 311 | <code>  void loadCache(Preferences &amp;storage)</code> | Versucht vor dem Workerstart, den gemeinsamen NVS-Schnappschuss aus Cache und Cursor wiederherzustellen. |
| 312 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 311: <code>void loadCache(Preferences &amp;storage)</code>. |
| 313 | <code>    cachedPackets.reset(cJSON_CreateArray());</code> | Beginnt mit einem neuen leeren Pakete-Array statt ungeprüften alten Daten. |
| 314 | <code>    workerStartCursor = 0;</code> | Setzt den Startcursor vorsorglich auf 0, sodass ein abgelehnter Cache später erneut vom Server gelesen wird. |
| 315 | <code>    if (cacheScope.length() != 64) { cacheFailure(1); return; }</code> | Überspringt das Laden bei fehlendem 64-stelligem Scope und zählt einen Speicher-/Initialisierungsfehler. |
| 316 | <code>    if (!storage.isKey(kHistory)) { Serial.println("Chat cache miss: absent"); return; }</code> | Behandelt einen noch nicht vorhandenen History-Schlüssel als normalen Cache-Miss. |
| 317 | <code>    const size_t length = storage.getBytesLength(kHistory);</code> | Ermittelt die gespeicherte Blobgröße, bevor Speicher dafür reserviert wird. |
| 318 | <code>    if (length == 0 &#124;&#124; length &gt; kMaxCacheBytes)</code> | Lehnt leere oder größere als 3584 Bytes große Blobs ab. |
| 319 | <code>    { Serial.println("Chat cache miss: size-or-type"); return; }</code> | Protokolliert bei dieser Größen-/Typabweichung einen Cache-Miss und beendet das Laden. |
| 320 | <code>    std::unique_ptr&lt;char[]&gt; blob(new (std::nothrow) char[length + 1]);</code> | Reserviert Blobgröße plus ein abschließendes Nullbyte ohne Ausnahme bei Heapmangel. |
| 321 | <code>    if (!blob) { cacheFailure(1); return; }</code> | Überspringt bei Allokationsfehler den Cache, statt ungesicherten Speicher zu lesen. |
| 322 | <code>    if (storage.getBytes(kHistory, blob.get(), length) != length &#124;&#124;</code> | Verlangt, dass der komplette Blob aus NVS gelesen werden kann. |
| 323 | <code>        std::memchr(blob.get(), '\0', length))</code> | Lehnt eingebettete Nullbytes ab, damit JSON-Parser und tatsächliche Blobgrenze nicht auseinanderlaufen. |
| 324 | <code>    { Serial.println("Chat cache miss: read"); return; }</code> | Meldet einen Lesefehler als Cache-Miss und behält den Startcursor 0. |
| 325 | <code>    blob[length] = '\0';</code> | Setzt hinter die gelesenen Bytes einen sicheren C-Stringabschluss. |
| 326 | <code>    Json snapshot(cJSON_ParseWithLengthOpts(blob.get(), length + 1, nullptr, true), cJSON_Delete);</code> | Parst genau den Blob einschließlich vorgeschriebenem Stringende in einen automatisch verwalteten JSON-Baum. |
| 327 | <code>    static const char *const names[] = {"version", "scope", "cursor", "messages"};</code> | Legt die vier erlaubten Felder der Cachehülle fest. |
| 328 | <code>    const cJSON *version = cJSON_GetObjectItemCaseSensitive(snapshot.get(), "version");</code> | Liest die Formatversionszahl aus dem geparsten Schnappschuss. |
| 329 | <code>    const char *scope = stringField(snapshot.get(), "scope");</code> | Liest dessen Konfigurations-Scope als String. |
| 330 | <code>    if (!exactFields(snapshot.get(), names, 4) &#124;&#124; !cJSON_IsNumber(version) &#124;&#124; version-&gt;valuedouble != 1)</code> | Verlangt eine exakte Hülle und numerische Version 1, damit inkompatible Cacheformate nicht geladen werden. |
| 331 | <code>    { Serial.println("Chat cache miss: format"); return; }</code> | Beendet das Laden bei ungültigem Hüllenformat mit einer Diagnose. |
| 332 | <code>    if (!scope &#124;&#124; cacheScope != scope)</code> | Vergleicht den gespeicherten Scope mit dem aus der aktuellen Clientkonfiguration berechneten Hash. |
| 333 | <code>    { Serial.println("Chat cache miss: scope"); return; }</code> | Ignoriert Daten einer anderen API-/Token-/Schlüsselkonfiguration. |
| 334 | <code>    const cJSON *packets = cJSON_GetObjectItemCaseSensitive(snapshot.get(), "messages");</code> | Liest das Array der verschlüsselten Serverpakete. |
| 335 | <code>    uint64_t cursor = 0;</code> | Initialisiert den zu prüfenden gespeicherten Cursor. |
| 336 | <code>    const int count = cJSON_GetArraySize(packets);</code> | Zählt die gespeicherten Nachrichten für die folgende Begrenzung. |
| 337 | <code>    if (!cJSON_IsArray(packets) &#124;&#124; count &lt; 1 &#124;&#124; count &gt; static_cast&lt;int&gt;(kHistorySize) &#124;&#124;</code> | Verlangt ein Array mit einem bis sechs Einträgen; leere Caches werden nicht wiederhergestellt. |
| 338 | <code>        !sequenceField(snapshot.get(), "cursor", cursor))</code> | Verlangt zusätzlich einen gültigen Ganzzahlcursor in derselben Hülle. |
| 339 | <code>    { Serial.println("Chat cache miss: cursor"); return; }</code> | Lehnt einen unbrauchbaren Array-/Cursorverbund vollständig ab. |
| 340 | <code>    chat_api::Message restored[kHistorySize];</code> | Reserviert ein temporäres Array, damit teilweise geprüfte Nachrichten nicht schon im sichtbaren Verlauf erscheinen. |
| 341 | <code>    uint64_t previous = 0;</code> | Merkt die zuletzt geprüfte Sequenz zur Kontrolle streng aufsteigender Reihenfolge. |
| 342 | <code>    for (int i = 0; i &lt; count; ++i)</code> | Geht jedes gespeicherte Paket in der gespeicherten Reihenfolge durch. |
| 343 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 342: <code>for (int i = 0; i &lt; count; ++i)</code>. |
| 344 | <code>      const cJSON *packet = cJSON_GetArrayItem(packets, i);</code> | Liest das aktuelle Paket aus dem Cachearray. |
| 345 | <code>      const char *identity = nullptr;</code> | Initialisiert die Ausgabe für dessen Clientkennung. |
| 346 | <code>      auto &amp;message = restored[i];</code> | Arbeitet direkt auf dem zugehörigen temporären Message-Objekt. |
| 347 | <code>      if (!storedPacket(packet, message.sequence, identity, message.fromPapa) &#124;&#124;</code> | Prüft vollständige Servermetadaten und füllt Sequenz, Clientkennung und Absenderseite. |
| 348 | <code>          message.sequence &lt;= previous &#124;&#124; !chat_crypto::decrypt(packet, message.text))</code> | Verlangt eine strikt höhere Sequenz und erfolgreiche GCM-Entschlüsselung; ein unlesbares Paket verwirft den gesamten Schnappschuss. |
| 349 | <code>      { Serial.println("Chat cache miss: packet"); return; }</code> | Meldet bei Paket-, Reihenfolge- oder Kryptofehler einen Cache-Miss. |
| 350 | <code>      message.clientMessageId = identity;</code> | Kopiert die geprüfte Kennung in das temporäre Message-Objekt. |
| 351 | <code>      message.authenticated = true;</code> | Markiert die wiederhergestellte Nachricht nach erfolgreicher GCM-Prüfung als authentifiziert. |
| 352 | <code>      if (message.clientMessageId.length() != 36)</code> | Prüft, ob der String mit der Clientkennung vollständig kopiert wurde. |
| 353 | <code>      { cacheFailure(1); return; }</code> | Verwirft bei Kopier-/Speicherfehler den noch nicht übernommenen Cache. |
| 354 | <code>      for (int j = 0; j &lt; i; ++j)</code> | Vergleicht den aktuellen Eintrag mit allen zuvor geprüften Einträgen. |
| 355 | <code>        if (restored[j].fromPapa == message.fromPapa &amp;&amp; restored[j].clientMessageId == message.clientMessageId)</code> | Sucht nach derselben Absenderseite und Clientkennung, obwohl die Sequenzen verschieden sein könnten. |
| 356 | <code>        { Serial.println("Chat cache miss: duplicate"); return; }</code> | Lehnt einen solchen doppelten Nachrichteneintrag vollständig ab. |
| 357 | <code>      previous = message.sequence;</code> | Merkt die aktuelle Sequenz für die nächste Reihenfolgeprüfung. |
| 358 | <code>    }</code> | Beendet den in Zeile 343 geöffneten Block für <code>for (int i = 0; i &lt; count; ++i)</code>. |
| 359 | <code>    if (previous != cursor) { Serial.println("Chat cache miss: cursor"); return; }</code> | Verlangt, dass der Cursor exakt zur letzten gespeicherten Nachricht gehört; ein vorausgeeiltes Lesezeichen wäre unsicher. |
| 360 | <code>    cachedPackets.reset(cJSON_DetachItemFromObjectCaseSensitive(snapshot.get(), "messages"));</code> | Löst das erfolgreich geprüfte Nachrichtenarray aus der Hülle und überträgt dessen Besitz auf cachedPackets. |
| 361 | <code>    workerStartCursor = cursor;</code> | Setzt erst nach vollständiger Prüfung den Workerstartcursor. |
| 362 | <code>    for (int i = 0; i &lt; count; ++i) upsertMessage(std::move(restored[i]));</code> | Übernimmt alle temporären entschlüsselten Nachrichten per Move in den sichtbaren RAM-Verlauf. |
| 363 | <code>    Serial.printf("Chat cache loaded: count=%d, cursor=%llu\n", count,</code> | Beginnt die Diagnose des erfolgreich geladenen Nachrichtenzählers und Cursors. |
| 364 | <code>                  static_cast&lt;unsigned long long&gt;(cursor));</code> | Gibt den uint64_t-Cursor im passenden Format aus. |
| 365 | <code>  }</code> | Beendet den in Zeile 312 geöffneten Block für <code>void loadCache(Preferences &amp;storage)</code>. |
| 366 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Verlauf und Cursor gemeinsam sichern

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 367 | <code>  // The runtime suffix may move ahead of the persisted snapshot after a write</code> | Erklärt, dass der RAM-Cache nach einem NVS-Schreibfehler bereits weiter sein kann als der gespeicherte Blob. |
| 368 | <code>  // failure. Keeping the old blob and cursor intact makes reboot replay safe.</code> | Erklärt den Sicherheitsnutzen: Der unveränderte alte Blob samt Cursor erlaubt nach Neustart erneuten Empfang. |
| 369 | <code>  void cacheReceived(const cJSON *packet, uint64_t cursor)</code> | Versucht, ein gerade empfangenes Serverpaket samt neuem Cursor gemeinsam dauerhaft zu sichern. |
| 370 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 369: <code>void cacheReceived(const cJSON *packet, uint64_t cursor)</code>. |
| 371 | <code>    if (cacheScope.length() != 64) { cacheFailure(1); return; }</code> | Überspringt den Cache bei fehlendem Scope; der Empfang selbst kann dennoch weiterlaufen. |
| 372 | <code>    if (!cachedPackets) cachedPackets.reset(cJSON_CreateArray());</code> | Legt nach einem früheren RAM-Cachefehler bei Bedarf wieder ein leeres Nachrichtenarray an. |
| 373 | <code>    Json copy(cJSON_Duplicate(packet, true), cJSON_Delete);</code> | Dupliziert das vollständige empfangene JSON-Paket, damit dessen Lebensdauer nicht vom HTTP-Antwortbaum abhängt. |
| 374 | <code>    if (!cachedPackets &#124;&#124; !copy &#124;&#124; !cJSON_AddItemToArray(cachedPackets.get(), copy.get()))</code> | Verlangt vorhandenes Zielarray, gelungene Kopie und erfolgreiches Anhängen. |
| 375 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 374: <code>if (!cachedPackets &#124;&#124; !copy &#124;&#124; !cJSON_AddItemToArray(cachedPackets.get(), copy.get()))</code>. |
| 376 | <code>      cachedPackets.reset();</code> | Verwirft bei diesem RAM-Fehler den Arbeitscache; der bereits gespeicherte NVS-Blob bleibt erhalten. |
| 377 | <code>      cacheFailure(1);</code> | Erhöht den Diagnosezähler für Speicher-/JSON-Aufbaufehler. |
| 378 | <code>      return;</code> | Beendet nur den Cacheversuch, ohne einen Fehlerwert an poll zurückzugeben. |
| 379 | <code>    }</code> | Beendet den in Zeile 375 geöffneten Block für <code>if (!cachedPackets &#124;&#124; !copy &#124;&#124; !cJSON_AddItemToArray(cachedPackets.get(), copy.get()))</code>. |
| 380 | <code>    copy.release();</code> | Gibt die Kopie aus dem unique_ptr frei, weil jetzt der Arraybaum deren Besitzer ist. |
| 381 | <code>    while (cJSON_GetArraySize(cachedPackets.get()) &gt; static_cast&lt;int&gt;(kHistorySize))</code> | Prüft, ob der RAM-Cache nach dem Anhängen mehr als sechs Pakete enthält. |
| 382 | <code>      cJSON_DeleteItemFromArray(cachedPackets.get(), 0);</code> | Entfernt wiederholt den ältesten Cacheeintrag, bis die Anzahlgrenze eingehalten ist. |
| 383 | <code>    for (;;)</code> | Wiederholt den Schnappschussaufbau, falls durch die Bytebegrenzung weitere alte Einträge entfernt werden müssen. |
| 384 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 383: <code>for (;;)</code>. |
| 385 | <code>      Json snapshot(cJSON_CreateObject(), cJSON_Delete);</code> | Erzeugt die JSON-Hülle des gemeinsamen Cursor-/Verlaufsblobs. |
| 386 | <code>      if (!snapshot &#124;&#124; !cJSON_AddNumberToObject(snapshot.get(), "version", 1) &#124;&#124;</code> | Beginnt die fehlergeprüfte Anlage der Hülle und der Cacheformatversion 1. |
| 387 | <code>          !cJSON_AddStringToObject(snapshot.get(), "scope", cacheScope.c_str()) &#124;&#124;</code> | Fügt die aktuelle Konfigurationsbindung ein, damit der Blob später nicht im falschen Chat geladen wird. |
| 388 | <code>          !cJSON_AddNumberToObject(snapshot.get(), "cursor", static_cast&lt;double&gt;(cursor)) &#124;&#124;</code> | Fügt den zur letzten empfangenen Nachricht gehörenden Cursor ein. |
| 389 | <code>          !cJSON_AddItemReferenceToObject(snapshot.get(), "messages", cachedPackets.get()))</code> | Referenziert das Arbeitsarray, ohne dessen Besitz zu übertragen oder sämtliche Pakete nochmals zu duplizieren. |
| 390 | <code>      { cachedPackets.reset(); cacheFailure(1); return; }</code> | Verwirft bei Hüllenaufbaufehler nur den RAM-Arbeitscache und protokolliert den Fehler. |
| 391 | <code>      char *serialized = cJSON_PrintUnformatted(snapshot.get());</code> | Serialisiert den Schnappschuss ohne unnötige JSON-Leerzeichen. |
| 392 | <code>      if (!serialized) { cachedPackets.reset(); cacheFailure(1); return; }</code> | Bricht bei fehlendem Serialisierungsspeicher ab und setzt den RAM-Arbeitscache zurück. |
| 393 | <code>      const size_t length = std::strlen(serialized);</code> | Misst die tatsächlich zu speichernden Bytes ohne Stringabschluss. |
| 394 | <code>      const int count = cJSON_GetArraySize(cachedPackets.get());</code> | Merkt, wie viele Nachrichten vor einer möglichen Größenkürzung enthalten sind. |
| 395 | <code>      if (length &gt; kMaxCacheBytes)</code> | Prüft die zusätzliche 3584-Byte-Grenze des NVS-Caches. |
| 396 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 395: <code>if (length &gt; kMaxCacheBytes)</code>. |
| 397 | <code>        cJSON_free(serialized);</code> | Gibt die zu große serialisierte Kopie frei, bevor neu aufgebaut wird. |
| 398 | <code>        cJSON_DeleteItemFromArray(cachedPackets.get(), 0);</code> | Entfernt das älteste Paket aus dem Arbeitsarray. |
| 399 | <code>        if (count &gt; 1) continue;</code> | Baut bei zuvor mehreren Paketen einen kleineren Schnappschuss neu auf. |
| 400 | <code>        // A single large message is delivered normally; a later small message</code> | Dokumentiert: Eine einzelne große Nachricht wird trotzdem normal an die Oberfläche zugestellt. |
| 401 | <code>        // starts a fresh cache suffix instead of permanently stalling polling.</code> | Dokumentiert: Eine spätere kleinere Nachricht darf einen neuen Cacheausschnitt beginnen, ohne den Abruf dauerhaft zu blockieren. |
| 402 | <code>        cacheFailure(2);</code> | Zählt den Fall, dass selbst ein einzelnes Paket nicht in die Cachegrenze passt. |
| 403 | <code>        return;</code> | Überspringt dann das Schreiben; der ältere dauerhafte Blob samt Cursor bleibt unverändert. |
| 404 | <code>      }</code> | Beendet den in Zeile 396 geöffneten Block für <code>if (length &gt; kMaxCacheBytes)</code>. |
| 405 | <code>      Preferences storage;</code> | Erzeugt den NVS-Zugriff für den neuen Schnappschuss. |
| 406 | <code>      const bool opened = storage.begin(kStorage, false);</code> | Öffnet den Chatnamensraum schreibbar und merkt, ob das gelungen ist. |
| 407 | <code>      // NVS strings are limited to 4000 bytes; store one atomic JSON blob.</code> | Erklärt die Blobwahl: NVS-Strings haben eine Größenbegrenzung; Cursor und Nachrichten werden als ein Blob gespeichert. |
| 408 | <code>      const bool saved = opened &amp;&amp; storage.putBytes(kHistory, serialized, length) == length;</code> | Schreibt bei geöffnetem NVS exakt die serialisierten Bytes und verlangt vollständige Speicherung. |
| 409 | <code>      storage.end();</code> | Schließt den NVS-Zugriff nach dem Schreibversuch. |
| 410 | <code>      cJSON_free(serialized);</code> | Gibt den von cJSON erzeugten Serialisierungspuffer unabhängig vom NVS-Ergebnis frei. |
| 411 | <code>      if (!saved) { cacheFailure(3); return; }</code> | Meldet einen NVS-Schreibfehler und beendet den Versuch; der Worker darf den Laufzeitcursor trotzdem fortsetzen. |
| 412 | <code>      Serial.printf("Chat cache committed: count=%d, cursor=%llu, bytes=%u\n", count,</code> | Beginnt die Diagnose eines erfolgreich geschriebenen Schnappschusses. |
| 413 | <code>                    static_cast&lt;unsigned long long&gt;(cursor), static_cast&lt;unsigned&gt;(length));</code> | Gibt Cursor und Blobgröße aus, ohne Texte oder Schlüssel zu protokollieren. |
| 414 | <code>      return;</code> | Beendet die Wiederholungsschleife nach erfolgreicher Sicherung. |
| 415 | <code>    }</code> | Beendet den in Zeile 384 geöffneten Block für <code>for (;;)</code>. |
| 416 | <code>  }</code> | Beendet den in Zeile 370 geöffneten Block für <code>void cacheReceived(const cJSON *packet, uint64_t cursor)</code>. |
| 417 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### POST und lokaler Abschluss

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 418 | <code>  bool sendPending()</code> | Überträgt das bereits verschlüsselte outbound-Paket und schließt es erst nach geprüfter Antwort lokal ab. |
| 419 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 418: <code>bool sendPending()</code>. |
| 420 | <code>    status(chat_api::State::Sending, "Nachricht wird gesendet ...");</code> | Meldet den sichtbaren Versandzustand vor der HTTPS-Anfrage. |
| 421 | <code>    String body;</code> | Reserviert den String für die API-Antwort. |
| 422 | <code>    const int code = request("/api/v1/messages", &amp;outbound, body);</code> | Sendet outbound als POST; bei Wiederholungen bleiben Kennung, Nonce und Ciphertext exakt erhalten. |
| 423 | <code>    if (code != 200 &amp;&amp; code != 201) { requestError(code); return false; }</code> | Akzeptiert nur 201 für neu oder 200 für idempotent vorhanden; jeder andere Code lässt die Sendung ausstehend. |
| 424 | <code>    Json response(cJSON_Parse(body.c_str()), cJSON_Delete);</code> | Parst die POST-Antwort in einen automatisch freigegebenen JSON-Baum. |
| 425 | <code>    Json packet(cJSON_Parse(outbound.c_str()), cJSON_Delete);</code> | Parst zum Inhaltsvergleich auch das eigene unveränderte Sendepaket. |
| 426 | <code>    const cJSON *message = cJSON_GetObjectItemCaseSensitive(response.get(), "message");</code> | Liest das vom Server bestätigte Nachrichtenobjekt aus der Antwort. |
| 427 | <code>    const char *sender = stringField(message, "senderId");</code> | Liest dessen Absender, der beim Gerätetoken luisa sein muss. |
| 428 | <code>    uint64_t sequence = 0;</code> | Initialisiert die erst noch zu bestätigende serverseitige Sequenz. |
| 429 | <code>    bool same = cJSON_IsObject(message) &amp;&amp; sender &amp;&amp; String(sender) == "luisa" &amp;&amp;</code> | Verlangt ein Nachrichtenobjekt mit vorhandenem Absender luisa. |
| 430 | <code>                sequenceField(message, "sequence", sequence) &amp;&amp; sequence &gt; 0;</code> | Verlangt außerdem eine gültige positive Sequenz; erst dann kann die lokale Blase bestätigt werden. |
| 431 | <code>    for (const char *name : {"clientMessageId", "keyId", "nonce", "ciphertext", "tag"})</code> | Durchläuft die fünf Stringfelder, deren Inhalt exakt dem ausgehenden Paket entsprechen muss. |
| 432 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 431: <code>for (const char *name : {"clientMessageId", "keyId", "nonce", "ciphertext", "tag"})</code>. |
| 433 | <code>      const char *left = stringField(message, name);</code> | Liest das jeweilige Feld aus der Serverbestätigung. |
| 434 | <code>      const char *right = stringField(packet.get(), name);</code> | Liest das entsprechende Feld aus dem eigenen Paket. |
| 435 | <code>      same = same &amp;&amp; left &amp;&amp; right &amp;&amp; std::strcmp(left, right) == 0;</code> | Verknüpft den bisherigen Vergleich mit vorhandenem und bytegleichem Feldinhalt. |
| 436 | <code>    }</code> | Beendet den in Zeile 432 geöffneten Block für <code>for (const char *name : {"clientMessageId", "keyId", "nonce", "ciphertext", "tag"})</code>. |
| 437 | <code>    if (!same) { requestError(code); return false; }</code> | Behandelt jede Abweichung trotz 200/201 als ungültige Antwort und behält pending. |
| 438 | <code>    std::unique_ptr&lt;ApiEvent&gt; confirmed(new (std::nothrow) ApiEvent);</code> | Reserviert ein Sent-Ereignis, bevor die dauerhafte ausstehende Sendung gelöscht wird. |
| 439 | <code>    if (!confirmed)</code> | Prüft, ob das Bestätigungsereignis angelegt werden konnte. |
| 440 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 439: <code>if (!confirmed)</code>. |
| 441 | <code>      status(chat_api::State::Error, "Zu wenig Speicher. Sendung bleibt gespeichert.");</code> | Meldet bei Heapmangel, dass die Sendung gespeichert bleibt; der Server kann sie bereits besitzen. |
| 442 | <code>      return false;</code> | Lässt die Sendung zur idempotenten Wiederholung offen. |
| 443 | <code>    }</code> | Beendet den in Zeile 440 geöffneten Block für <code>if (!confirmed)</code>. |
| 444 | <code>    const char *identity = stringField(message, "clientMessageId");</code> | Liest die bereits durch den Vergleich bestätigte Clientkennung aus dem Serverobjekt. |
| 445 | <code>    confirmed-&gt;kind = EventKind::Sent;</code> | Markiert das Ereignis als Bestätigung statt als neue empfangene Nachricht. |
| 446 | <code>    confirmed-&gt;message.clientMessageId = identity;</code> | Übernimmt die Kennung, anhand derer update die vorhandene lokale Blase findet. |
| 447 | <code>    confirmed-&gt;message.sequence = sequence;</code> | Übernimmt die bestätigte Sequenz zur Einsortierung dieser Blase. |
| 448 | <code>    if (confirmed-&gt;message.clientMessageId.length() != std::strlen(identity))</code> | Prüft über die Stringlänge, ob die Kennung vollständig kopiert wurde. |
| 449 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 448: <code>if (confirmed-&gt;message.clientMessageId.length() != std::strlen(identity))</code>. |
| 450 | <code>      status(chat_api::State::Error, "Zu wenig Speicher. Sendung bleibt gespeichert.");</code> | Meldet bei fehlgeschlagener Kennungskopie einen Speicherfehler, ohne die Sendung zu verlieren. |
| 451 | <code>      return false;</code> | Beendet den Versuch, sodass später dasselbe Paket erneut geprüft werden kann. |
| 452 | <code>    }</code> | Beendet den in Zeile 449 geöffneten Block für <code>if (confirmed-&gt;message.clientMessageId.length() != std::strlen(identity))</code>. |
| 453 | <code>    // Keep the exact packet across errors and resets until local completion succeeds.</code> | Erklärt, warum das Paket bis zum erfolgreichen lokalen Abschluss unverändert erhalten bleibt. |
| 454 | <code>    if (!clearPending())</code> | Entfernt erst nach vorbereiteter Bestätigung den NVS-Pendingeintrag. |
| 455 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 454: <code>if (!clearPending())</code>. |
| 456 | <code>      status(chat_api::State::Error, "Gesendet. Lokaler Abschluss wird wiederholt.");</code> | Meldet, dass die Serverzustellung erfolgte, der lokale Löschabschluss aber noch wiederholt werden muss. |
| 457 | <code>      return false;</code> | Behält outbound bei Löschfehler für einen späteren identischen POST. |
| 458 | <code>    }</code> | Beendet den in Zeile 455 geöffneten Block für <code>if (!clearPending())</code>. |
| 459 | <code>    outbound = "";</code> | Leert nach erfolgreicher lokaler Löschung das Worker-Sendepaket. |
| 460 | <code>    emit(confirmed.release());</code> | Überträgt den Besitz des Sent-Ereignisses an die UI-Queue. |
| 461 | <code>    status(chat_api::State::Ready, "Nachricht gesendet.");</code> | Meldet den erfolgreich abgeschlossenen Versand. |
| 462 | <code>    // The POST sequence is deliberately not used as the GET cursor.</code> | Dokumentiert die entscheidende Cursorregel: Die POST-Sequenz überspringt keine möglicherweise älteren eingehenden Nachrichten. |
| 463 | <code>    return true;</code> | Meldet dem Worker, dass der Versand lokal abgeschlossen ist. |
| 464 | <code>  }</code> | Beendet den in Zeile 419 geöffneten Block für <code>bool sendPending()</code>. |
| 465 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### GET, Entschlüsselung und Cursorfortschritt

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 466 | <code>  bool poll(uint64_t &amp;cursor, bool &amp;hasMore)</code> | Ruft die nächste Seite ab; cursor wird nur bei verarbeitetem Paket erhöht und hasMore steuert rasches Nachladen. |
| 467 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 466: <code>bool poll(uint64_t &amp;cursor, bool &amp;hasMore)</code>. |
| 468 | <code>    char query[96];</code> | Reserviert einen begrenzten C-Puffer für den GET-Pfad samt Cursor. |
| 469 | <code>    snprintf(query, sizeof(query), "/api/v1/messages?after=%llu&amp;limit=1",</code> | Formatiert den Nachrichtenendpunkt mit aktuellem Cursor und festem limit=1. |
| 470 | <code>             static_cast&lt;unsigned long long&gt;(cursor));</code> | Wandelt den 64-Bit-Cursor passend zum Formatplatzhalter um. |
| 471 | <code>    String body;</code> | Hält den erwarteten JSON-Antwortkörper. |
| 472 | <code>    const bool logFirst = firstPoll;</code> | Merkt, ob dieser Abruf die zusätzliche erste-GET-Diagnose schreiben soll. |
| 473 | <code>    firstPoll = false;</code> | Verhindert diese Zusatzdiagnose bei allen späteren Abrufen dieses Starts. |
| 474 | <code>    const int code = request(query, nullptr, body);</code> | Sendet GET, weil als Paketzeiger nullptr übergeben wird. |
| 475 | <code>    if (code != 200)</code> | Akzeptiert beim Nachrichtenabruf nur HTTP 200. |
| 476 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 475: <code>if (code != 200)</code>. |
| 477 | <code>      if (logFirst) Serial.printf("Chat API first GET: after=%llu, count=0, HTTP=%d\n",</code> | Beginnt bei einem Fehler des ersten GET die Diagnose mit Cursor und HTTP-Code. |
| 478 | <code>          static_cast&lt;unsigned long long&gt;(cursor), code);</code> | Füllt die Diagnose mit dem unverändert verwendeten Cursor und dem Fehlercode. |
| 479 | <code>      requestError(code);</code> | Übersetzt den HTTP-/Transportfehler in einen sichtbaren API-Fehlerzustand. |
| 480 | <code>      return false;</code> | Belässt den Cursor auf der alten Position und signalisiert einen fehlgeschlagenen Abruf. |
| 481 | <code>    }</code> | Beendet den in Zeile 476 geöffneten Block für <code>if (code != 200)</code>. |
| 482 | <code>    Json response(cJSON_Parse(body.c_str()), cJSON_Delete);</code> | Parst den JSON-Antwortbaum für die Protokollprüfung. |
| 483 | <code>    const cJSON *messages = cJSON_GetObjectItemCaseSensitive(response.get(), "messages");</code> | Liest das Array der ausgelieferten Nachrichten. |
| 484 | <code>    const cJSON *more = cJSON_GetObjectItemCaseSensitive(response.get(), "hasMore");</code> | Liest das Flag für weitere Seiten. |
| 485 | <code>    const cJSON *hasNew = cJSON_GetObjectItemCaseSensitive(response.get(), "hasNewMessages");</code> | Liest das Flag, ob diese Seite überhaupt Nachrichten enthält. |
| 486 | <code>    uint64_t next = 0;</code> | Initialisiert den noch ungeprüften Antwortcursor. |
| 487 | <code>    const int count = cJSON_GetArraySize(messages);</code> | Ermittelt die Arrayanzahl; der Typ wird gleich zusätzlich kontrolliert. |
| 488 | <code>    if (logFirst) Serial.printf("Chat API first GET: after=%llu, count=%d, HTTP=%d\n",</code> | Beginnt die Startdiagnose für einen mit HTTP 200 beantworteten ersten GET. |
| 489 | <code>        static_cast&lt;unsigned long long&gt;(cursor), count, code);</code> | Gibt den angefragten Cursor, die gemeldete Anzahl und den Status aus. |
| 490 | <code>    if (!cJSON_IsArray(messages) &#124;&#124; count &gt; 1 &#124;&#124; !cJSON_IsBool(more) &#124;&#124; !cJSON_IsBool(hasNew) &#124;&#124;</code> | Verlangt ein Array mit höchstens einem Eintrag und boolesche Steuerflags entsprechend limit=1. |
| 491 | <code>        cJSON_IsTrue(hasNew) != (count &gt; 0) &#124;&#124; !sequenceField(response.get(), "nextCursor", next) &#124;&#124;</code> | Verlangt Konsistenz zwischen hasNewMessages und Anzahl sowie einen gültigen nächsten Cursor. |
| 492 | <code>        (count == 0 &amp;&amp; (next != cursor &#124;&#124; cJSON_IsTrue(more))))</code> | Bei leerer Seite müssen Cursor unverändert und hasMore false sein; sonst könnte der Client Einträge überspringen. |
| 493 | <code>    { requestError(code); return false; }</code> | Beendet einen widersprüchlichen Antwortsatz als ungültige API-Antwort. |
| 494 | <code>    hasMore = cJSON_IsTrue(more);</code> | Übernimmt hasMore erst nach erfolgreicher Hüllenprüfung. |
| 495 | <code>    if (count == 1)</code> | Verarbeitet den einzigen möglichen Nachrichteneintrag nur, wenn wirklich einer vorhanden ist. |
| 496 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 495: <code>if (count == 1)</code>. |
| 497 | <code>      const cJSON *message = cJSON_GetArrayItem(messages, 0);</code> | Liest das erste Serverpaket aus dem Array. |
| 498 | <code>      const char *identity = nullptr;</code> | Initialisiert den Kennungszeiger für die Paketprüfung. |
| 499 | <code>      bool fromPapa = false;</code> | Initialisiert die Absenderseite; storedPacket überschreibt sie bei Erfolg. |
| 500 | <code>      uint64_t sequence = 0;</code> | Initialisiert die zu prüfende Nachrichtensequenz. |
| 501 | <code>      if (!storedPacket(message, sequence, identity, fromPapa) &#124;&#124; sequence &lt;= cursor &#124;&#124; sequence != next)</code> | Verlangt gültige Servermetadaten, eine höhere Sequenz als bisher und Übereinstimmung mit nextCursor. |
| 502 | <code>      { requestError(code); return false; }</code> | Behält bei einem ungültigen oder rückläufigen Paket den bisherigen Cursor bei. |
| 503 | <code>      ApiEvent *event = new (std::nothrow) ApiEvent;</code> | Reserviert ein Received-Ereignis, das später den entschlüsselten Inhalt zur UI transportiert. |
| 504 | <code>      if (!event) { status(chat_api::State::Error, "Zu wenig Speicher. Neuer Versuch folgt."); return false; }</code> | Meldet Heapmangel, ohne den Cursor zu erhöhen; derselbe Servereintrag kann später erneut verarbeitet werden. |
| 505 | <code>      event-&gt;kind = EventKind::Received;</code> | Kennzeichnet den Auftrag an die UI als eingegangene Nachricht. |
| 506 | <code>      event-&gt;message.clientMessageId = identity;</code> | Kopiert die geprüfte Clientkennung in das Ereignis. |
| 507 | <code>      if (event-&gt;message.clientMessageId.length() != 36)</code> | Prüft, ob alle 36 Kennungszeichen übernommen wurden. |
| 508 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 507: <code>if (event-&gt;message.clientMessageId.length() != 36)</code>. |
| 509 | <code>        delete event;</code> | Gibt das noch nicht in die Queue gestellte Ereignis auf dem Fehlerpfad frei. |
| 510 | <code>        status(chat_api::State::Error, "Zu wenig Speicher. Neuer Versuch folgt.");</code> | Meldet einen Speicherfehler der Kennungskopie. |
| 511 | <code>        return false;</code> | Lässt den Abruf zur späteren Wiederholung fehlschlagen, ohne den Cursor fortzusetzen. |
| 512 | <code>      }</code> | Beendet den in Zeile 508 geöffneten Block für <code>if (event-&gt;message.clientMessageId.length() != 36)</code>. |
| 513 | <code>      event-&gt;message.sequence = sequence;</code> | Übernimmt die geprüfte serverseitige Sequenz in das UI-Ereignis. |
| 514 | <code>      event-&gt;message.fromPapa = fromPapa;</code> | Übernimmt die aus den Servermetadaten bestimmte Absenderseite. |
| 515 | <code>      event-&gt;message.authenticated = chat_crypto::decrypt(message, event-&gt;message.text);</code> | Entschlüsselt und prüft AES-GCM; das boolesche Ergebnis wird am Message-Objekt gespeichert. |
| 516 | <code>      if (!event-&gt;message.authenticated)</code> | Prüft, ob die kryptografische Verarbeitung fehlgeschlagen ist. |
| 517 | <code>        event-&gt;message.text = "Nachricht nicht entschluesselbar. Gemeinsamen Schluessel pruefen.";</code> | Zeigt dann einen erklärenden Ersatztext statt ungeprüfter Klartextbytes an. |
| 518 | <code>      cacheReceived(message, next);</code> | Versucht auch dieses strukturell geprüfte Paket samt Cursor im verschlüsselten Cache zu sichern; das Cacheergebnis stoppt den Empfang nicht. |
| 519 | <code>      emit(event);</code> | Übergibt das Received-Ereignis an die UI; erst update fügt es in den sichtbaren Verlauf ein. |
| 520 | <code>      cursor = next;</code> | Erhöht den Laufzeitcursor nach Ereignisübergabe auch bei unlesbarem Inhalt oder fehlgeschlagenem Cacheversuch. |
| 521 | <code>    }</code> | Beendet den in Zeile 496 geöffneten Block für <code>if (count == 1)</code>. |
| 522 | <code>    status(chat_api::State::Ready, hasMore ? "Chatverlauf wird geladen ..." : "API verbunden.");</code> | Meldet bei weiteren Seiten Laden, sonst die betriebsbereite API-Verbindung. |
| 523 | <code>    return true;</code> | Bestätigt die erfolgreiche Protokollverarbeitung der Seite; dies ist nicht gleichbedeutend mit Entschlüsselung jeder Nachricht. |
| 524 | <code>  }</code> | Beendet den in Zeile 467 geöffneten Block für <code>bool poll(uint64_t &amp;cursor, bool &amp;hasMore)</code>. |
| 525 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Worker: Aufträge, WLAN, Zeit und Zeitplanung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 526 | <code>  void worker(void *)</code> | Definiert den eigenständigen FreeRTOS-Worker; sein unbenannter void-Zeigerparameter wird nicht benötigt. |
| 527 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 526: <code>void worker(void *)</code>. |
| 528 | <code>    uint64_t cursor = workerStartCursor;</code> | Beginnt den GET-Cursor bei der zuvor vollständig geprüften Cacheposition. |
| 529 | <code>    chat_api::PollSchedule polling;</code> | Verwaltet den Abrufzeitplan ausschließlich im Worker; der Scheduler ist separat in chat_poll_schedule.h erklärt. |
| 530 | <code>    uint32_t nextSend = 0;</code> | Markiert die ausstehende Sendung anfangs als sofort fällig. |
| 531 | <code>    uint32_t timeStarted = 0;</code> | Hält den Startzeitpunkt eines laufenden NTP-Synchronisationsversuchs. |
| 532 | <code>    uint32_t timeRetry = 0;</code> | Hält die Deadline für einen neuen NTP-Versuch nach Fehlern. |
| 533 | <code>    bool syncingTime = false;</code> | Merkt, ob gerade auf eine erste brauchbare Uhrzeit gewartet wird. |
| 534 | <code>    bool sendFailed = false;</code> | Merkt, ob die letzte ausstehende Sendung fehlgeschlagen ist. |
| 535 | <code>    String sendError;</code> | Bewahrt ihren Fehlertext, damit ein erfolgreicher GET ihn nicht dauerhaft überdeckt. |
| 536 | <code>    for (;;)</code> | Startet die dauerhafte Worker-Hauptschleife. |
| 537 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 536: <code>for (;;)</code>. |
| 538 | <code>      polling.setRestMode(restModeRequested.load(std::memory_order_relaxed), millis());</code> | Liest das atomare UI-Ruheflag und aktualisiert damit den Abrufzeitplan bei aktuellem millis-Stand. |
| 539 | <code>      Command *raw = nullptr;</code> | Reserviert die Variable, in die die Command-Queue einen Besitzzeiger liefert. |
| 540 | <code>      while (xQueueReceive(commands, &amp;raw, 0) == pdTRUE)</code> | Holt alle aktuell wartenden Aufträge ohne Blockierzeit ab. |
| 541 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 540: <code>while (xQueueReceive(commands, &amp;raw, 0) == pdTRUE)</code>. |
| 542 | <code>        std::unique_ptr&lt;Command&gt; command(raw);</code> | Übernimmt den geholten Auftrag in einen unique_ptr, damit er am Schleifenende sicher gelöscht wird. |
| 543 | <code>        if (command-&gt;send)</code> | Unterscheidet ein neues Sendepaket von einem bloßen Wiederholungs-/Abrufauftrag. |
| 544 | <code>        {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 543: <code>if (command-&gt;send)</code>. |
| 545 | <code>          // send() has already encrypted and persisted this exact packet.</code> | Dokumentiert, dass Verschlüsselung und NVS-Sicherung bereits in der UI-Funktion send erfolgt sind. |
| 546 | <code>          outbound = std::move(command-&gt;packet);</code> | Übernimmt das fertige Paket per Move in den Worker-Sendepuffer. |
| 547 | <code>          nextSend = 0;</code> | Macht diese Sendung ohne weitere Wartefrist fällig. |
| 548 | <code>          sendFailed = false;</code> | Setzt den früheren Sendefehlerstatus für die neue Nachricht zurück. |
| 549 | <code>          sendError = "";</code> | Entfernt den Fehlertext einer vorherigen Sendung. |
| 550 | <code>        }</code> | Beendet den in Zeile 544 geöffneten Block für <code>if (command-&gt;send)</code>. |
| 551 | <code>        else { polling.requestNow(); nextSend = 0; timeRetry = 0; }</code> | Ein Retryauftrag fordert Abruf und Versand zeitnah an und hebt auch die NTP-Wiederholungspause auf; requestNow respektiert dabei den Scheduler-Ruhemodus. |
| 552 | <code>      }</code> | Beendet den in Zeile 541 geöffneten Block für <code>while (xQueueReceive(commands, &amp;raw, 0) == pdTRUE)</code>. |
| 553 | <code>      if (WiFi.status() != WL_CONNECTED)</code> | Prüft die tatsächliche WLAN-Anmeldung, bevor NTP oder HTTPS versucht werden. |
| 554 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 553: <code>if (WiFi.status() != WL_CONNECTED)</code>. |
| 555 | <code>        status(chat_api::State::Offline, "Warte auf WLAN.");</code> | Meldet den Offlinezustand ohne WLAN. |
| 556 | <code>        polling.requestNow();</code> | Fordert den nächsten Abruf beim Wiederverbinden an, soweit der Ruhemodus des Schedulers dies zulässt. |
| 557 | <code>        vTaskDelay(pdMS_TO_TICKS(100));</code> | Gibt den Prozessor 100 Millisekunden für andere Tasks frei, statt aktiv auf WLAN zu warten. |
| 558 | <code>        continue;</code> | Beginnt ohne WLAN den nächsten Workerzyklus; Pendingdaten bleiben erhalten. |
| 559 | <code>      }</code> | Beendet den in Zeile 554 geöffneten Block für <code>if (WiFi.status() != WL_CONNECTED)</code>. |
| 560 | <code>      if (time(nullptr) &lt; 1767225600) // 2026-01-01: no certificate checks with an unset clock.</code> | Verweigert HTTPS, solange die Systemuhr vor dem 1. Januar 2026 liegt; dies erkennt eine ungesetzte, aber nicht jede falsch gesetzte Uhr. |
| 561 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 560: <code>if (time(nullptr) &lt; 1767225600) // 2026-01-01: no certificate checks with an unset clock.</code>. |
| 562 | <code>        if (!syncingTime &amp;&amp; due(timeRetry))</code> | Startet NTP nur ohne laufenden Versuch und nach Ablauf einer eventuellen Wiederholungspause. |
| 563 | <code>        {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 562: <code>if (!syncingTime &amp;&amp; due(timeRetry))</code>. |
| 564 | <code>          configTime(0, 0, "pool.ntp.org", "time.google.com", "time.nist.gov");</code> | Konfiguriert drei NTP-Server mit UTC-Offsets 0; die Synchronisierung läuft asynchron im System. |
| 565 | <code>          syncingTime = true;</code> | Markiert den laufenden Zeitabgleich. |
| 566 | <code>          timeStarted = millis();</code> | Merkt seinen Start mit millis, unabhängig von der noch unbrauchbaren Wanduhr. |
| 567 | <code>          status(chat_api::State::Connecting, "Uhrzeit fuer sichere Verbindung wird geladen.");</code> | Erklärt der Oberfläche, warum vor HTTPS zunächst gewartet wird. |
| 568 | <code>        }</code> | Beendet den in Zeile 563 geöffneten Block für <code>if (!syncingTime &amp;&amp; due(timeRetry))</code>. |
| 569 | <code>        if (syncingTime &amp;&amp; millis() - timeStarted &gt;= 20000)</code> | Begrenzt einen aktiven Warteversuch auf 20 Sekunden. |
| 570 | <code>        {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 569: <code>if (syncingTime &amp;&amp; millis() - timeStarted &gt;= 20000)</code>. |
| 571 | <code>          syncingTime = false;</code> | Beendet nach diesem Limit den aktiven NTP-Wartezustand. |
| 572 | <code>          timeRetry = millis() + 30000;</code> | Plant einen erneuten NTP-Start erst in 30 Sekunden. |
| 573 | <code>          status(chat_api::State::Error, "Keine Uhrzeit. Internetzugang pruefen.");</code> | Meldet das fehlende Zeitresultat als Internet-/Zeitproblem. |
| 574 | <code>        }</code> | Beendet den in Zeile 570 geöffneten Block für <code>if (syncingTime &amp;&amp; millis() - timeStarted &gt;= 20000)</code>. |
| 575 | <code>        vTaskDelay(pdMS_TO_TICKS(100));</code> | Pausiert während des Wartens 100 Millisekunden, um andere Tasks auszuführen. |
| 576 | <code>        continue;</code> | Überspringt solange HTTPS und den weiteren Sende-/Abrufcode. |
| 577 | <code>      }</code> | Beendet den in Zeile 561 geöffneten Block für <code>if (time(nullptr) &lt; 1767225600) // 2026-01-01: no certificate checks with an unset clock.</code>. |
| 578 | <code>      syncingTime = false;</code> | Löscht den NTP-Wartestatus, sobald eine ausreichend späte Systemzeit vorliegt. |
| 579 | <code>      polling.setRestMode(restModeRequested.load(std::memory_order_relaxed), millis());</code> | Übernimmt vor dem Abruf nochmals ein möglicherweise während vorheriger Arbeit geändertes Ruheflag. |
| 580 | <code>      if (polling.due(millis()))</code> | Prüft, ob laut Scheduler jetzt eine GET-Seite fällig ist. |
| 581 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 580: <code>if (polling.due(millis()))</code>. |
| 582 | <code>        if (workerState == chat_api::State::Offline &#124;&#124; workerState == chat_api::State::NotConfigured)</code> | Erkennt den Übergang von Offline oder anfänglicher Nichtkonfiguration zur ersten Verbindung. |
| 583 | <code>          status(chat_api::State::Connecting, "LuBo verbindet sich mit der API ...");</code> | Meldet für diesen Übergang den Verbindungsaufbau. |
| 584 | <code>        bool more = false;</code> | Initialisiert das hasMore-Ergebnis für diesen einzelnen Abruf. |
| 585 | <code>        const bool success = poll(cursor, more);</code> | Führt den begrenzten GET aus; poll kann den Worker-Laufzeitcursor erhöhen. |
| 586 | <code>        if (success &amp;&amp; sendFailed &amp;&amp; !outbound.isEmpty())</code> | Prüft, ob trotz erfolgreichem GET noch ein vorher fehlgeschlagener Versand offen ist. |
| 587 | <code>          status(chat_api::State::Error, sendError.c_str());</code> | Stellt dessen Fehlerstatus wieder her, damit ein erfolgreicher Empfang das Versandproblem nicht versteckt. |
| 588 | <code>        polling.completed(millis(), success, more);</code> | Plant ab dem Abschlusszeitpunkt den nächsten Abruf anhand Erfolg, weiterer Seiten und Ruhemodus. |
| 589 | <code>      }</code> | Beendet den in Zeile 581 geöffneten Block für <code>if (polling.due(millis()))</code>. |
| 590 | <code>      // On boot/awake reconnect receive new messages before retrying</code> | Dokumentiert den Vorrang eines fälligen Empfangs vor einem gespeicherten Sendeversuch beim Start oder Wiederverbinden. |
| 591 | <code>      // a saved outgoing packet. POST results never alter the receive cursor.</code> | Bekräftigt, dass POST-Bestätigungen den GET-Cursor nicht verändern dürfen. |
| 592 | <code>      if (!outbound.isEmpty() &amp;&amp; due(nextSend))</code> | Sendet nur, wenn ein Paket offen und dessen Wiederholungsdeadline erreicht ist. |
| 593 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 592: <code>if (!outbound.isEmpty() &amp;&amp; due(nextSend))</code>. |
| 594 | <code>        const bool sent = sendPending();</code> | Führt den POST samt geprüftem lokalen Abschluss aus. |
| 595 | <code>        sendFailed = !sent;</code> | Merkt den umgekehrten Erfolgswert als weiterhin offenen Sendefehler. |
| 596 | <code>        sendError = sent ? String() : workerStatus;</code> | Leert den gemerkten Fehler bei Erfolg oder übernimmt den zuletzt gemeldeten Workerfehler. |
| 597 | <code>        nextSend = millis() + kRetryMs;</code> | Setzt nach dem Versuch die nächste mögliche Sendung auf 15 Sekunden später. |
| 598 | <code>        if (sent) polling.requestNow();</code> | Fordert nach erfolgreichem POST einen zeitnahen GET an, damit der gemeinsame Verlauf die eigene Nachricht ebenfalls erhält. |
| 599 | <code>      }</code> | Beendet den in Zeile 593 geöffneten Block für <code>if (!outbound.isEmpty() &amp;&amp; due(nextSend))</code>. |
| 600 | <code>      vTaskDelay(pdMS_TO_TICKS(50));</code> | Pausiert pro normalem Workerzyklus 50 Millisekunden; HTTP-Aufrufe können zusätzlich dauern. |
| 601 | <code>    }</code> | Beendet den in Zeile 537 geöffneten Block für <code>for (;;)</code>. |
| 602 | <code>  }</code> | Beendet den in Zeile 527 geöffneten Block für <code>void worker(void *)</code>. |
| 603 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Tokenprüfung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 604 | <code>  bool validToken(const char *token)</code> | Prüft den mitkompilierten Gerätetoken gegen dieselben Zeichen-/Längengrenzen wie die API. |
| 605 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 604: <code>bool validToken(const char *token)</code>. |
| 606 | <code>    const size_t length = std::strlen(token);</code> | Misst die Tokenzeichen; die Funktion erwartet einen gültigen C-Stringzeiger aus einem Makro. |
| 607 | <code>    if (length &lt; 32 &#124;&#124; length &gt; 256) return false;</code> | Lehnt weniger als 32 oder mehr als 256 Zeichen ab. |
| 608 | <code>    for (size_t i = 0; i &lt; length; ++i)</code> | Prüft jedes Tokenzeichen einzeln. |
| 609 | <code>      if (!((token[i] &gt;= 'a' &amp;&amp; token[i] &lt;= 'z') &#124;&#124; (token[i] &gt;= 'A' &amp;&amp; token[i] &lt;= 'Z') &#124;&#124;</code> | Erlaubt lateinische Klein- und Großbuchstaben; die Bedingung wird in der nächsten Zeile ergänzt. |
| 610 | <code>            (token[i] &gt;= '0' &amp;&amp; token[i] &lt;= '9') &#124;&#124; token[i] == '_' &#124;&#124; token[i] == '-')) return false;</code> | Erlaubt außerdem Ziffern, Unterstrich und Bindestrich; jedes andere Zeichen führt zu false. |
| 611 | <code>    return true;</code> | Bestätigt nach vollständiger Prüfung einen syntaktisch zulässigen Token, nicht dessen serverseitige Gültigkeit. |
| 612 | <code>  }</code> | Beendet den in Zeile 605 geöffneten Block für <code>bool validToken(const char *token)</code>. |
| 613 | <code>}</code> | Beendet den in Zeile 33 geöffneten Block für <code>namespace</code>. |
| 614 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Öffentlicher Start und Wiederherstellung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 615 | <code>namespace chat_api</code> | Beginnt die Implementierung der öffentlich deklarierten chat_api-Funktionen. |
| 616 | <code>{</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 615: <code>namespace chat_api</code>. |
| 617 | <code>  void begin()</code> | Initialisiert Konfiguration, gespeicherten Verlauf, offene Sendung und zuletzt den Netzwerkworker. |
| 618 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 617: <code>void begin()</code>. |
| 619 | <code>    baseUrl = LUBO_API_URL;</code> | Übernimmt die beim Build konfigurierte API-Basisadresse. |
| 620 | <code>    while (baseUrl.endsWith("/")) baseUrl.remove(baseUrl.length() - 1);</code> | Entfernt alle abschließenden Schrägstriche, damit die anschließenden API-Pfade korrekt angehängt werden. |
| 621 | <code>    if (!baseUrl.startsWith("https://") &#124;&#124; !validToken(LUBO_DEVICE_API_TOKEN) &#124;&#124;</code> | Verlangt HTTPS-Adresse und syntaktisch gültiges Gerätetoken. |
| 622 | <code>        !chat_crypto::configure(LUBO_MESSAGE_KEY_HEX)) return;</code> | Konfiguriert zusätzlich den Nachrichtenschlüssel; bei einem Fehler bleibt die API im anfänglichen NotConfigured-Zustand. |
| 623 | <code>    Preferences storage;</code> | Erzeugt den NVS-Zugriff für das Wiederherstellen vor dem Taskstart. |
| 624 | <code>    if (!storage.begin(kStorage, false))</code> | Prüft, ob der Chatnamensraum schreibbar geöffnet werden konnte. |
| 625 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 624: <code>if (!storage.begin(kStorage, false))</code>. |
| 626 | <code>      currentState = State::Error;</code> | Meldet bei NVS-Öffnungsfehler einen initialen API-Fehler. |
| 627 | <code>      currentStatus = "Nachrichtenspeicher nicht lesbar. Bitte neu starten.";</code> | Erklärt den nötigen Neustart bei nicht zugänglichem Nachrichtenspeicher. |
| 628 | <code>      return;</code> | Startet in diesem Fall keinen Worker, um nicht ohne verlässliche Pending-Sicherung weiterzumachen. |
| 629 | <code>    }</code> | Beendet den in Zeile 625 geöffneten Block für <code>if (!storage.begin(kStorage, false))</code>. |
| 630 | <code>    if (!makeCacheScope()) cacheFailure(1);</code> | Berechnet die Cache-Konfigurationsbindung; ein Fehler wird protokolliert, verhindert den API-Start aber nicht vollständig. |
| 631 | <code>    loadCache(storage);</code> | Lädt und validiert den gespeicherten Verlauf vor dem ersten Netzwerkzugriff. |
| 632 | <code>    const bool stored = storage.isKey(kPending);</code> | Merkt separat, ob ein Pendingeintrag existiert, um fehlende Daten von einem fehlgeschlagenen Lesen zu unterscheiden. |
| 633 | <code>    outbound = storage.getString(kPending, "");</code> | Lädt das bereits verschlüsselte ausstehende Paket oder einen leeren Ersatzstring. |
| 634 | <code>    storage.end();</code> | Schließt NVS nach dem anfänglichen Lesevorgang. |
| 635 | <code>    if (stored &amp;&amp; outbound.isEmpty())</code> | Erkennt einen vorhandenen Pending-Schlüssel, dessen Inhalt trotzdem leer gelesen wurde. |
| 636 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 635: <code>if (stored &amp;&amp; outbound.isEmpty())</code>. |
| 637 | <code>      currentState = State::Error;</code> | Markiert den Startfehler, ohne die gespeicherte Sendung still zu verwerfen. |
| 638 | <code>      currentStatus = "Gespeicherte Sendung nicht lesbar. Bitte pruefen.";</code> | Erklärt, dass die vorhandene Sendung untersucht werden muss. |
| 639 | <code>      pendingMessage = true;</code> | Blockiert weitere Sendungen durch das Pendingflag, solange die alte Sendung nicht geklärt ist. |
| 640 | <code>      return;</code> | Beendet den Start vor Queue- und Taskanlage. |
| 641 | <code>    }</code> | Beendet den in Zeile 636 geöffneten Block für <code>if (stored &amp;&amp; outbound.isEmpty())</code>. |
| 642 | <code>    if (!outbound.isEmpty())</code> | Beginnt die Wiederherstellung, wenn ein nichtleeres Pendingpaket vorhanden ist. |
| 643 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 642: <code>if (!outbound.isEmpty())</code>. |
| 644 | <code>      Json packet(cJSON_Parse(outbound.c_str()), cJSON_Delete);</code> | Parst das aus NVS gelesene Paket mit automatischer JSON-Freigabe. |
| 645 | <code>      String text;</code> | Reserviert den entschlüsselten Text für die wiederhergestellte lokale Blase. |
| 646 | <code>      if (!chat_crypto::decrypt(packet.get(), text))</code> | Prüft, ob dieses Pendingpaket mit dem aktuell konfigurierten Schlüssel lesbar ist. |
| 647 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 646: <code>if (!chat_crypto::decrypt(packet.get(), text))</code>. |
| 648 | <code>        currentState = State::Error;</code> | Meldet bei unlesbarer alter Sendung einen Fehler statt einen neuen Versand zu starten. |
| 649 | <code>        currentStatus = "Gespeicherte Sendung passt nicht zum Schluessel.";</code> | Weist auf einen unpassenden Schlüssel beziehungsweise ein nicht entschlüsselbares gespeichertes Paket hin. |
| 650 | <code>        pendingMessage = true;</code> | Hält den Versand blockiert, damit die offene Nachricht nicht überschrieben wird. |
| 651 | <code>        return;</code> | Beendet den Start vor Anlage des Workers. |
| 652 | <code>      }</code> | Beendet den in Zeile 647 geöffneten Block für <code>if (!chat_crypto::decrypt(packet.get(), text))</code>. |
| 653 | <code>      Message restored;</code> | Erzeugt ein Message-Objekt für die wiederhergestellte eigene Sendung. |
| 654 | <code>      restored.text = std::move(text);</code> | Übernimmt den entschlüsselten Text per Move. |
| 655 | <code>      restored.clientMessageId = stringField(packet.get(), "clientMessageId");</code> | Übernimmt die Clientkennung aus dem durch decrypt geprüften Paket. |
| 656 | <code>      restored.authenticated = true;</code> | Markiert den Text nach erfolgreicher GCM-Prüfung als authentifiziert. |
| 657 | <code>      restored.pending = true;</code> | Zeigt die Nachricht weiter als ausstehend, bis ein neuer geprüfter POST-Abschluss eintrifft. |
| 658 | <code>      if (restored.clientMessageId.length() != 36)</code> | Prüft, ob die 36-stellige Kennung vollständig übernommen wurde. |
| 659 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 658: <code>if (restored.clientMessageId.length() != 36)</code>. |
| 660 | <code>        currentState = State::Error;</code> | Meldet einen Wiederherstellungsfehler der Clientkennung. |
| 661 | <code>        currentStatus = "Gespeicherte Sendung nicht lesbar. Bitte pruefen.";</code> | Gibt die gespeicherte Sendung als nicht lesbar an die Oberfläche weiter. |
| 662 | <code>        pendingMessage = true;</code> | Blockiert neue Sendungen zum Schutz des bestehenden Pendingeintrags. |
| 663 | <code>        return;</code> | Startet bei diesem Kopierfehler keinen Worker. |
| 664 | <code>      }</code> | Beendet den in Zeile 659 geöffneten Block für <code>if (restored.clientMessageId.length() != 36)</code>. |
| 665 | <code>      upsertMessage(std::move(restored));</code> | Fügt die wiederhergestellte eigene Pendingblase in den sichtbaren RAM-Verlauf ein. |
| 666 | <code>    }</code> | Beendet den in Zeile 643 geöffneten Block für <code>if (!outbound.isEmpty())</code>. |
| 667 | <code>    pendingMessage = !outbound.isEmpty();</code> | Übernimmt das tatsächliche Vorhandensein des Worker-Sendepakets in das UI-Pendingflag. |
| 668 | <code>    events = xQueueCreate(4, sizeof(ApiEvent *));</code> | Legt vier Queueplätze für ApiEvent-Zeiger an; die Ereignisobjekte selbst liegen separat im Heap. |
| 669 | <code>    commands = xQueueCreate(2, sizeof(Command *));</code> | Legt zwei Queueplätze für Command-Zeiger an. |
| 670 | <code>    if (!events &#124;&#124; !commands &#124;&#124; xTaskCreate(worker, "chat-api", 10240, nullptr, 1, nullptr) != pdPASS)</code> | Verlangt beide Queues und erfolgreichen Taskstart mit 10240-Byte-Stack und Priorität 1; bei fehlender Queue wird der Task durch Kurzschluss nicht gestartet. |
| 671 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 670: <code>if (!events &#124;&#124; !commands &#124;&#124; xTaskCreate(worker, "chat-api", 10240, nullptr, 1, nullptr) != pdPASS)</code>. |
| 672 | <code>      if (events) vQueueDelete(events);</code> | Löscht eine eventuell bereits angelegte Ereignisqueue auf dem Fehlerpfad. |
| 673 | <code>      if (commands) vQueueDelete(commands);</code> | Löscht auch eine eventuell angelegte Commandqueue. |
| 674 | <code>      events = nullptr;</code> | Markiert das Ereignishandle anschließend als ungültig. |
| 675 | <code>      commands = nullptr;</code> | Markiert das Auftragshandle als ungültig, sodass send keine Befehle mehr akzeptiert. |
| 676 | <code>      currentState = State::Error;</code> | Setzt den UI-Zustand auf Error nach fehlgeschlagenem Workerstart. |
| 677 | <code>      currentStatus = "API-Task konnte nicht gestartet werden.";</code> | Gibt eine konkrete Startfehlerbeschreibung zurück. |
| 678 | <code>      return;</code> | Beendet die Initialisierung ohne laufenden API-Worker. |
| 679 | <code>    }</code> | Beendet den in Zeile 671 geöffneten Block für <code>if (!events &#124;&#124; !commands &#124;&#124; xTaskCreate(worker, "chat-api", 10240, nullptr, 1, nullptr) != pdPASS)</code>. |
| 680 | <code>    currentState = State::Connecting;</code> | Meldet nach erfolgreicher Anlage zunächst Connecting. |
| 681 | <code>    currentStatus = "LuBo verbindet sich mit der API ...";</code> | Setzt den zugehörigen UI-Statustext für die erste Verbindung. |
| 682 | <code>    ++changes;</code> | Erhöht die Revision, damit die Oberfläche den initialisierten API-Zustand bemerkt. |
| 683 | <code>  }</code> | Beendet den in Zeile 618 geöffneten Block für <code>void begin()</code>. |
| 684 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Workerereignisse in das UI-Modell übernehmen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 685 | <code>  void update()</code> | Verarbeitet im UI-Task alle vom Worker abgelegten Ereignisse; hier wird das sichtbare Modell verändert. |
| 686 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 685: <code>void update()</code>. |
| 687 | <code>    ApiEvent *raw = nullptr;</code> | Reserviert den Rohzeiger für ein aus der Eventqueue geholtes Objekt. |
| 688 | <code>    while (events &amp;&amp; xQueueReceive(events, &amp;raw, 0) == pdTRUE)</code> | Holt ohne Wartezeit alle vorhandenen Ereignisse, sofern die Queue initialisiert ist. |
| 689 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 688: <code>while (events &amp;&amp; xQueueReceive(events, &amp;raw, 0) == pdTRUE)</code>. |
| 690 | <code>      std::unique_ptr&lt;ApiEvent&gt; event(raw);</code> | Übernimmt den Besitz des geholten Ereignisses, damit dessen Strings anschließend sicher freigegeben werden. |
| 691 | <code>      if (event-&gt;kind == EventKind::Status)</code> | Unterscheidet eine reine Statusänderung von Nachrichtenereignissen. |
| 692 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 691: <code>if (event-&gt;kind == EventKind::Status)</code>. |
| 693 | <code>        currentState = event-&gt;state;</code> | Übernimmt den vom Worker gemeldeten Zustand in das UI-Modell. |
| 694 | <code>        currentStatus = event-&gt;status;</code> | Übernimmt den dazugehörigen Statustext. |
| 695 | <code>      }</code> | Beendet den in Zeile 692 geöffneten Block für <code>if (event-&gt;kind == EventKind::Status)</code>. |
| 696 | <code>      else if (event-&gt;kind == EventKind::Sent)</code> | Beginnt die Verarbeitung einer bestätigten eigenen Sendung. |
| 697 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 696: <code>else if (event-&gt;kind == EventKind::Sent)</code>. |
| 698 | <code>        const size_t existing = findMessage(false, event-&gt;message.clientMessageId);</code> | Sucht die vorhandene eigene lokale Blase anhand ihrer Clientkennung. |
| 699 | <code>        if (existing &lt; historyCount)</code> | Aktualisiert die Blase nur, wenn sie noch im begrenzten Verlauf vorhanden ist. |
| 700 | <code>        {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 699: <code>if (existing &lt; historyCount)</code>. |
| 701 | <code>          history[existing].sequence = event-&gt;message.sequence;</code> | Ergänzt ihre bestätigte serverseitige Sequenz. |
| 702 | <code>          history[existing].pending = false;</code> | Entfernt ihre Versandmarkierung. |
| 703 | <code>          sortHistory();</code> | Sortiert den Verlauf neu, weil die Blase jetzt eine echte Sequenz hat und nicht mehr pending ist. |
| 704 | <code>        }</code> | Beendet den in Zeile 700 geöffneten Block für <code>if (existing &lt; historyCount)</code>. |
| 705 | <code>        pendingMessage = false;</code> | Gibt nach lokal abgeschlossenem Versand eine neue Sendung wieder frei. |
| 706 | <code>        ++confirmedSends;</code> | Erhöht den Zähler bestätigter Sendungen für die laufende Sitzung. |
| 707 | <code>      }</code> | Beendet den in Zeile 697 geöffneten Block für <code>else if (event-&gt;kind == EventKind::Sent)</code>. |
| 708 | <code>      else upsertMessage(std::move(event-&gt;message));</code> | Ein Received-Ereignis wird über upsertMessage eingefügt oder mit einer vorhandenen eigenen Blase zusammengeführt. |
| 709 | <code>      ++changes;</code> | Erhöht für jedes verarbeitete Ereignis die Modellrevision. |
| 710 | <code>    }</code> | Beendet den in Zeile 689 geöffneten Block für <code>while (events &amp;&amp; xQueueReceive(events, &amp;raw, 0) == pdTRUE)</code>. |
| 711 | <code>  }</code> | Beendet den in Zeile 686 geöffneten Block für <code>void update()</code>. |
| 712 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Öffentliche Zustandsabfragen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 713 | <code>  State state() { return currentState; }</code> | Liefert den zuletzt von der UI übernommenen API-Zustand. |
| 714 | <code>  const String &amp;status() { return currentStatus; }</code> | Liefert eine konstante Referenz auf den UI-Statustext ohne Stringkopie. |
| 715 | <code>  bool pending() { return pendingMessage; }</code> | Meldet, ob eine Sendung noch lokal offen ist; dies ist keine Lesebestätigung. |
| 716 | <code>  uint32_t sentCount() { return confirmedSends; }</code> | Liefert den sitzungsbezogenen Zähler bestätigter Sendungen. |
| 717 | <code>  uint32_t revision() { return changes; }</code> | Liefert den Änderungszähler, mit dem syncApi neue Modellstände erkennen kann. |
| 718 | <code>  uint64_t newestIncomingSequence() { return incomingSequence; }</code> | Liefert die höchste bekannte Papa-Sequenz für den Hinweis auf neue Nachrichten, auch wenn alte Einträge verdrängt wurden. |
| 719 | <code>  size_t messageCount() { return historyCount; }</code> | Liefert die Zahl tatsächlich sichtbarer RAM-Nachrichten. |
| 720 | <code>  const Message &amp;message(size_t index) { return index &lt; historyCount ? history[index] : emptyMessage; }</code> | Liefert eine konstante Message-Referenz oder bei ungültigem Index das stabile leere Ersatzobjekt. |
| 721 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Neue Sendung lokal sicher annehmen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 722 | <code>  bool send(const String &amp;text)</code> | Nimmt einen neuen Text UI-seitig nur an, wenn er sicher gespeichert und an den Worker übergeben werden kann. |
| 723 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 722: <code>bool send(const String &amp;text)</code>. |
| 724 | <code>    if (!commands &#124;&#124; pendingMessage &#124;&#124; WiFi.status() != WL_CONNECTED &#124;&#124;</code> | Lehnt fehlenden Worker, bereits ausstehende Sendung und fehlendes WLAN ab. |
| 725 | <code>        text.isEmpty() &#124;&#124; text.length() &gt; kMaxOutgoingBytes &#124;&#124;</code> | Lehnt leeren Text und mehr als 512 ausgehende UTF-8-Bytes ab. |
| 726 | <code>        uxQueueSpacesAvailable(commands) == 0) return false;</code> | Lehnt eine volle Commandqueue ab, bevor verschlüsselt oder NVS beschrieben wird. |
| 727 | <code>    std::unique_ptr&lt;Command&gt; command(new (std::nothrow) Command);</code> | Reserviert den Sendeauftrag mit automatischer Freigabe auf jedem folgenden Fehlerpfad. |
| 728 | <code>    if (!command &#124;&#124; !chat_crypto::encrypt(text, command-&gt;packet)) return false;</code> | Lehnt Auftragsallokationsfehler oder fehlgeschlagene Verschlüsselung ab; nur ein vollständiges Paket darf gespeichert werden. |
| 729 | <code>    Json packet(cJSON_Parse(command-&gt;packet.c_str()), cJSON_Delete);</code> | Parst das frisch erzeugte Paket, um dessen zufällige Clientkennung für die lokale Blase zu übernehmen. |
| 730 | <code>    const char *identity = stringField(packet.get(), "clientMessageId");</code> | Liest die Clientkennung aus dem neuen Paket. |
| 731 | <code>    if (!identity &#124;&#124; std::strlen(identity) != 36) return false;</code> | Verlangt eine vorhandene 36-stellige Kennung, bevor lokal etwas angenommen wird. |
| 732 | <code>    Message local;</code> | Erzeugt die lokale Message zunächst mit Standardwerten, darunter fromPapa=false und sequence=0. |
| 733 | <code>    local.text = text;</code> | Kopiert den vom Nutzer geschriebenen Klartext in den RAM-Verlaufseintrag. |
| 734 | <code>    local.clientMessageId = identity;</code> | Verknüpft die Blase mit der Kennung ihres verschlüsselten Pakets. |
| 735 | <code>    local.authenticated = true;</code> | Markiert die lokal erzeugte Nachricht als kryptografisch aus eigener Verschlüsselung stammend. |
| 736 | <code>    local.pending = true;</code> | Markiert die Blase als noch nicht vom Server lokal abgeschlossen. |
| 737 | <code>    if (local.text.length() != text.length() &#124;&#124; local.clientMessageId.length() != 36 &#124;&#124;</code> | Prüft, ob Text und Kennung vollständig in die lokalen Strings übernommen wurden. |
| 738 | <code>        !storePending(command-&gt;packet)) return false;</code> | Speichert erst nach erfolgreichen RAM-Kopien das verschlüsselte Pendingpaket; bei Speicherfehler bleibt der Entwurf durch false erhalten. |
| 739 | <code>    command-&gt;send = true;</code> | Kennzeichnet den Auftrag als wirklichen Versand statt als Retry. |
| 740 | <code>    Command *queued = command.get();</code> | Erzeugt den Zeigerwert, den FreeRTOS in die Commandqueue kopieren soll. |
| 741 | <code>    // The UI is the only producer; a checked free slot cannot be taken meanwhile.</code> | Dokumentiert die Ein-Erzeuger-Annahme: Nur die UI schreibt Aufträge, sodass ein zuvor freier Platz nicht durch einen Konkurrenten verschwindet. |
| 742 | <code>    if (xQueueSend(commands, &amp;queued, 0) != pdTRUE)</code> | Versucht die sofortige Queueübergabe ohne Blockierung. |
| 743 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 742: <code>if (xQueueSend(commands, &amp;queued, 0) != pdTRUE)</code>. |
| 744 | <code>      if (!clearPending())</code> | Versucht bei unerwartetem Queuefehler den gerade gespeicherten Pendingeintrag rückgängig zu machen. |
| 745 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 744: <code>if (!clearPending())</code>. |
| 746 | <code>        pendingMessage = true;</code> | Hält bei fehlgeschlagenem Rückgängigmachen den Versand vorsorglich blockiert. |
| 747 | <code>        currentState = State::Error;</code> | Meldet den dadurch nötigen Fehlerzustand. |
| 748 | <code>        currentStatus = "Nachricht gespeichert. Bitte neu starten.";</code> | Erklärt, dass das Paket zwar gespeichert ist, der Versand aber einen Neustart benötigt. |
| 749 | <code>        ++changes;</code> | Erhöht die Revision, damit die Oberfläche diese Ausnahmesituation anzeigt. |
| 750 | <code>      }</code> | Beendet den in Zeile 745 geöffneten Block für <code>if (!clearPending())</code>. |
| 751 | <code>      return false;</code> | Gibt false zurück, weil der Auftrag nicht beim Worker angekommen ist; der Entwurf wird nicht als erfolgreich angenommen geleert. |
| 752 | <code>    }</code> | Beendet den in Zeile 743 geöffneten Block für <code>if (xQueueSend(commands, &amp;queued, 0) != pdTRUE)</code>. |
| 753 | <code>    command.release();</code> | Überträgt nach erfolgreicher Queueübergabe den Besitz des Commands an den Worker. |
| 754 | <code>    pendingMessage = true;</code> | Sperrt bis zur Sent-Bestätigung eine weitere Sendung. |
| 755 | <code>    upsertMessage(std::move(local));</code> | Übernimmt die neue lokale Pendingblase sofort in den sichtbaren Verlauf. |
| 756 | <code>    ++changes;</code> | Meldet die neue Blase über den Revisionszähler an die Oberfläche. |
| 757 | <code>    return true;</code> | Bestätigt lokale sichere Annahme, nicht bereits Serverzustellung oder Lesen durch Papa. |
| 758 | <code>  }</code> | Beendet den in Zeile 723 geöffneten Block für <code>bool send(const String &amp;text)</code>. |
| 759 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Wiederholung und Ruhemodus

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 760 | <code>  void retry()</code> | Fordert über die Commandqueue einen früheren Abruf beziehungsweise Sende-/Zeitversuch an. |
| 761 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 760: <code>void retry()</code>. |
| 762 | <code>    if (!commands) return;</code> | Tut ohne initialisierte Commandqueue nichts. |
| 763 | <code>    Command *command = new (std::nothrow) Command;</code> | Reserviert einen Standardcommand mit send=false. |
| 764 | <code>    if (command &amp;&amp; xQueueSend(commands, &amp;command, 0) != pdTRUE) delete command;</code> | Stellt ihn ohne Warten ein und löscht ihn bei voller Queue; ein nicht allokierbarer Retry bleibt ebenfalls folgenlos. |
| 765 | <code>  }</code> | Beendet den in Zeile 761 geöffneten Block für <code>void retry()</code>. |
| 766 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 767 | <code>  void setRestMode(bool resting)</code> | Nimmt die Ruhemodusanforderung der Oberfläche ohne unmittelbare Netzwerkoperation entgegen. |
| 768 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 767: <code>void setRestMode(bool resting)</code>. |
| 769 | <code>    restModeRequested.store(resting, std::memory_order_relaxed);</code> | Speichert das einzelne boolesche Flag atomar; relaxed genügt hier, weil darüber keine weiteren Daten veröffentlicht werden. |
| 770 | <code>  }</code> | Beendet den in Zeile 768 geöffneten Block für <code>void setRestMode(bool resting)</code>. |
| 771 | <code>}</code> | Beendet den in Zeile 616 geöffneten Block für <code>namespace chat_api</code>. |

## Datei: src/chat_crypto.cpp

[Originalquelle](../../src/chat_crypto.cpp), Originalzeilen 1–249. SHA-256 (LF-normalisiert): `d05d22b56079427b46d15f143fa6bde2c916c2d426a7940b8b325ebaa7e39fc1`.


#### Abhängigkeiten, Formate und Speicherbesitz

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#include "chat_crypto.h"</code> | Bindet die Ver- und Entschlüsselungsschnittstelle ein. |
| 2 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 3 | <code>#include &lt;WiFi.h&gt;</code> | Bindet den tatsächlichen WLAN-Verbindungszustand ein. |
| 4 | <code>#include &lt;esp_system.h&gt;</code> | Bindet den Hardwarezufallszahlengenerator esp_fill_random ein. |
| 5 | <code>#include &lt;mbedtls/base64.h&gt;</code> | Bindet Base64-Kodierung und -Dekodierung der binären Paketfelder ein. |
| 6 | <code>#include &lt;mbedtls/gcm.h&gt;</code> | Bindet AES-GCM-Verschlüsselung und authentifizierte Entschlüsselung ein. |
| 7 | <code>#include &lt;mbedtls/platform_util.h&gt;</code> | Bindet explizites Überschreiben sensibler temporärer Speicherbereiche ein. |
| 8 | <code>#include &lt;cstdio&gt;</code> | Bindet begrenzte UUID-Formatierung mit snprintf ein. |
| 9 | <code>#include &lt;cstring&gt;</code> | Bindet C-Stringvergleich, Längen und Byteprüfungen ein. |
| 10 | <code>#include &lt;memory&gt;</code> | Bindet automatische Besitzverwaltung von JSON, Ereignissen und Bytepuffern ein. |
| 11 | <code>#include &lt;new&gt;</code> | Bindet std::nothrow für explizit prüfbare Allokationsfehler ein. |
| 12 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 13 | <code>namespace</code> | Beginnt den dateiinternen Namensraum für Schlüsselzustand und Hilfsfunktionen. |
| 14 | <code>{</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 13: <code>namespace</code>. |
| 15 | <code>  constexpr size_t kKeyBytes = 32;</code> | Legt die Schlüssellänge auf 32 Bytes fest; das entspricht AES-256. |
| 16 | <code>  constexpr size_t kNonceBytes = 12;</code> | Legt die GCM-Nonce auf 12 Bytes fest, passend zum gemeinsamen Paketformat. |
| 17 | <code>  constexpr size_t kTagBytes = 16;</code> | Legt den GCM-Authentifizierungstag auf 16 Bytes fest. |
| 18 | <code>  constexpr size_t kMaxOutgoingBytes = 512;</code> | Begrenzt neue ausgehende Texte auf 512 Bytes, nicht auf 512 sichtbare Zeichen. |
| 19 | <code>  constexpr size_t kMaxIncomingBytes = 4096;</code> | Erlaubt maximal 4096 empfangene Ciphertextbytes; bei GCM entspricht dies der Klartextlänge. |
| 20 | <code>  constexpr char kKeyId[] = "shared-key-v1";</code> | Setzt die einzige in dieser Version akzeptierte öffentliche Schlüsselkennung. |
| 21 | <code>  unsigned char sharedKey[kKeyBytes]{};</code> | Reserviert den globalen 32-Byte-Schlüssel und initialisiert ihn mit Nullen. |
| 22 | <code>  bool configured = false;</code> | Verhindert Kryptooperationen, bis configure einen vollständigen gültigen Schlüssel übernommen hat. |
| 23 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 24 | <code>  struct SecureBuffer</code> | Definiert einen Heapbuffer, der seine Bytes vor der Freigabe ausdrücklich überschreibt. |
| 25 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 24: <code>struct SecureBuffer</code>. |
| 26 | <code>    explicit SecureBuffer(size_t length) : size(length), bytes(new (std::nothrow) unsigned char[length]) {}</code> | Merkt die Puffergröße und allokiert ohne Ausnahme; der Aufrufer muss bytes auf nullptr prüfen. |
| 27 | <code>    ~SecureBuffer() { if (bytes) mbedtls_platform_zeroize(bytes.get(), size); }</code> | Überschreibt vorhandene Bytes mit mbedtls_platform_zeroize, bevor unique_ptr den Heapbereich freigibt. |
| 28 | <code>    size_t size;</code> | Hält die Anzahl zu überschreibender beziehungsweise nutzbarer Bytes. |
| 29 | <code>    std::unique_ptr&lt;unsigned char[]&gt; bytes;</code> | Verwaltet den Arraybesitz automatisch mit passendem delete[]. |
| 30 | <code>  };</code> | Beendet den in Zeile 25 geöffneten Block für <code>struct SecureBuffer</code>. Das Semikolon schließt zugleich die Typdefinition ab. |
| 31 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 32 | <code>  struct Gcm</code> | Kapselt den mbedTLS-GCM-Kontext mit automatischer Initialisierung und Freigabe. |
| 33 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 32: <code>struct Gcm</code>. |
| 34 | <code>    Gcm() { mbedtls_gcm_init(&amp;context); }</code> | Initialisiert den internen GCM-Zustand beim Erzeugen des Hilfsobjekts. |
| 35 | <code>    ~Gcm() { mbedtls_gcm_free(&amp;context); }</code> | Gibt den GCM-Zustand beim Verlassen des Scopes auch auf Fehlerpfaden frei. |
| 36 | <code>    mbedtls_gcm_context context;</code> | Speichert den für Setkey, Verschlüsselung und Tagprüfung benötigten Bibliothekskontext. |
| 37 | <code>  };</code> | Beendet den in Zeile 33 geöffneten Block für <code>struct Gcm</code>. Das Semikolon schließt zugleich die Typdefinition ab. |
| 38 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 39 | <code>  using Json = std::unique_ptr&lt;cJSON, decltype(&amp;cJSON_Delete)&gt;;</code> | Verknüpft JSON-Baumbesitz mit automatischem cJSON_Delete. |
| 40 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Zeichenwerte und UTF-8-Prüfung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 41 | <code>  int hexDigit(char c)</code> | Wandelt ein einzelnes Hexzeichen in seinen Zahlenwert 0 bis 15 um. |
| 42 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 41: <code>int hexDigit(char c)</code>. |
| 43 | <code>    if (c &gt;= '0' &amp;&amp; c &lt;= '9') return c - '0';</code> | Erkennt die Dezimalziffern und zieht den Zeichencode von 0 ab. |
| 44 | <code>    if (c &gt;= 'a' &amp;&amp; c &lt;= 'f') return c - 'a' + 10;</code> | Erkennt kleingeschriebene Hexbuchstaben a bis f und addiert deren Wert ab 10. |
| 45 | <code>    if (c &gt;= 'A' &amp;&amp; c &lt;= 'F') return c - 'A' + 10;</code> | Akzeptiert auch großgeschriebene Hexbuchstaben A bis F bei der Schlüsselkonfiguration. |
| 46 | <code>    return -1;</code> | Markiert jedes andere Zeichen als ungültig. |
| 47 | <code>  }</code> | Beendet den in Zeile 42 geöffneten Block für <code>int hexDigit(char c)</code>. |
| 48 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 49 | <code>  int base64Digit(char c)</code> | Liefert den Sechsbitwert eines Zeichens des normalen Base64-Alphabets. |
| 50 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 49: <code>int base64Digit(char c)</code>. |
| 51 | <code>    if (c &gt;= 'A' &amp;&amp; c &lt;= 'Z') return c - 'A';</code> | Ordnet A bis Z die Werte 0 bis 25 zu. |
| 52 | <code>    if (c &gt;= 'a' &amp;&amp; c &lt;= 'z') return c - 'a' + 26;</code> | Ordnet a bis z die Werte 26 bis 51 zu. |
| 53 | <code>    if (c &gt;= '0' &amp;&amp; c &lt;= '9') return c - '0' + 52;</code> | Ordnet 0 bis 9 die Werte 52 bis 61 zu. |
| 54 | <code>    if (c == '+') return 62;</code> | Ordnet dem Pluszeichen den Wert 62 zu. |
| 55 | <code>    if (c == '/') return 63;</code> | Ordnet dem Schrägstrich den Wert 63 zu; Base64url wird hier nicht verwendet. |
| 56 | <code>    return -1;</code> | Lehnt alle anderen Zeichen einschließlich Leerraum und Gleichheitszeichen im Datenbereich ab. |
| 57 | <code>  }</code> | Beendet den in Zeile 50 geöffneten Block für <code>int base64Digit(char c)</code>. |
| 58 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 59 | <code>  bool validText(const unsigned char *bytes, size_t length)</code> | Prüft, ob ein nichtleerer Bytebereich zulässigen UTF-8-Text ohne verbotene Steuerzeichen enthält. |
| 60 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 59: <code>bool validText(const unsigned char *bytes, size_t length)</code>. |
| 61 | <code>    if (length == 0) return false;</code> | Verweigert einen leeren Nachrichtentext. |
| 62 | <code>    for (size_t i = 0; i &lt; length;)</code> | Läuft über Bytes; i wird je nach UTF-8-Sequenz innerhalb des Schleifenkörpers weitergesetzt. |
| 63 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 62: <code>for (size_t i = 0; i &lt; length;)</code>. |
| 64 | <code>      const unsigned char first = bytes[i++];</code> | Liest das nächste Anfangsbyte und erhöht die Byteposition. |
| 65 | <code>      if (first &lt; 0x80)</code> | Unterscheidet einbyteiges ASCII von mehrbyteigem UTF-8. |
| 66 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 65: <code>if (first &lt; 0x80)</code>. |
| 67 | <code>        if ((first &lt; 32 &amp;&amp; first != '\n' &amp;&amp; first != '\r' &amp;&amp; first != '\t') &#124;&#124; first == 127)</code> | Verbietet ASCII-Steuerzeichen außer Zeilenumbruch, Wagenrücklauf und Tab sowie DEL 127. |
| 68 | <code>          return false;</code> | Lehnt den gesamten Text bei einem solchen Steuerzeichen ab. |
| 69 | <code>        continue;</code> | Fährt nach einem zulässigen ASCII-Zeichen direkt mit dem nächsten Byte fort. |
| 70 | <code>      }</code> | Beendet den in Zeile 66 geöffneten Block für <code>if (first &lt; 0x80)</code>. |
| 71 | <code>      size_t remaining;</code> | Reserviert die Anzahl noch nötiger UTF-8-Fortsetzungsbytes. |
| 72 | <code>      uint32_t codepoint;</code> | Reserviert den schrittweise zusammengesetzten Unicode-Codepunkt. |
| 73 | <code>      uint32_t minimum;</code> | Merkt den kleinsten Codepunkt, der für diese Sequenzlänge zulässig ist. |
| 74 | <code>      if (first &gt;= 0xc2 &amp;&amp; first &lt;= 0xdf)</code> | Erkennt gültige Anfangsbytes für eine Zweibyte-Sequenz; C0/C1 werden wegen überlanger Kodierung ausgeschlossen. |
| 75 | <code>      { remaining = 1; codepoint = first &amp; 0x1f; minimum = 0x80; }</code> | Erwartet ein Folgebyte, übernimmt fünf Anfangsbits und setzt die Untergrenze auf U+0080. |
| 76 | <code>      else if (first &gt;= 0xe0 &amp;&amp; first &lt;= 0xef)</code> | Erkennt die Anfangsbytes einer Dreibyte-Sequenz. |
| 77 | <code>      { remaining = 2; codepoint = first &amp; 0x0f; minimum = 0x800; }</code> | Erwartet zwei Folgebytes, übernimmt vier Anfangsbits und setzt die Untergrenze auf U+0800. |
| 78 | <code>      else if (first &gt;= 0xf0 &amp;&amp; first &lt;= 0xf4)</code> | Erkennt nur die möglichen Anfangsbytes einer Vierbyte-Sequenz bis F4. |
| 79 | <code>      { remaining = 3; codepoint = first &amp; 0x07; minimum = 0x10000; }</code> | Erwartet drei Folgebytes, übernimmt drei Anfangsbits und setzt die Untergrenze auf U+10000. |
| 80 | <code>      else return false;</code> | Lehnt einzelne Fortsetzungsbytes und sonstige ungültige UTF-8-Anfänge ab. |
| 81 | <code>      if (remaining &gt; length - i) return false;</code> | Verhindert das Lesen über das Byteende bei abgeschnittenen Mehrbytesequenzen. |
| 82 | <code>      while (remaining--)</code> | Verarbeitet genau die erwartete Zahl an Fortsetzungsbytes. |
| 83 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 82: <code>while (remaining--)</code>. |
| 84 | <code>        const unsigned char next = bytes[i++];</code> | Liest das nächste Fortsetzungsbyte und erhöht die Position. |
| 85 | <code>        if ((next &amp; 0xc0) != 0x80) return false;</code> | Verlangt für jedes Fortsetzungsbyte das Bitmuster 10xxxxxx. |
| 86 | <code>        codepoint = (codepoint &lt;&lt; 6) &#124; (next &amp; 0x3f);</code> | Verschiebt den bisherigen Codepunkt um sechs Bits und ergänzt die sechs Nutzbits des Folgebytes. |
| 87 | <code>      }</code> | Beendet den in Zeile 83 geöffneten Block für <code>while (remaining--)</code>. |
| 88 | <code>      if (codepoint &lt; minimum &#124;&#124; codepoint &gt; 0x10ffff &#124;&#124;</code> | Lehnt überlange Kodierungen sowie Werte oberhalb des Unicode-Maximums U+10FFFF ab. |
| 89 | <code>          (codepoint &gt;= 0xd800 &amp;&amp; codepoint &lt;= 0xdfff) &#124;&#124;</code> | Lehnt den für UTF-16-Surrogate reservierten Bereich ab, der kein gültiger UTF-8-Skalarwert ist. |
| 90 | <code>          (codepoint &gt;= 0x80 &amp;&amp; codepoint &lt;= 0x9f)) return false;</code> | Lehnt zusätzlich C1-Steuerzeichen U+0080 bis U+009F ab. |
| 91 | <code>    }</code> | Beendet den in Zeile 63 geöffneten Block für <code>for (size_t i = 0; i &lt; length;)</code>. |
| 92 | <code>    return true;</code> | Bestätigt nach Prüfung aller Bytes einen zulässigen Nachrichtentext. |
| 93 | <code>  }</code> | Beendet den in Zeile 60 geöffneten Block für <code>bool validText(const unsigned char *bytes, size_t length)</code>. |
| 94 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Base64 streng kodieren und dekodieren

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 95 | <code>  bool encodeBase64(const unsigned char *bytes, size_t length, String &amp;output)</code> | Kodiert einen Binärbereich als normalen Base64-String mit Padding. |
| 96 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 95: <code>bool encodeBase64(const unsigned char *bytes, size_t length, String &amp;output)</code>. |
| 97 | <code>    const size_t capacity = ((length + 2) / 3) * 4 + 1;</code> | Berechnet vier Zeichen pro aufgerundeter Dreiergruppe plus C-Stringabschluss. |
| 98 | <code>    std::unique_ptr&lt;unsigned char[]&gt; buffer(new (std::nothrow) unsigned char[capacity]);</code> | Reserviert den nötigen Ausgabepuffer ohne Ausnahme bei Heapmangel. |
| 99 | <code>    size_t written = 0;</code> | Initialisiert die von mbedTLS zu meldende Zahl geschriebener Zeichen. |
| 100 | <code>    if (!buffer &#124;&#124; mbedtls_base64_encode(buffer.get(), capacity, &amp;written, bytes, length) != 0)</code> | Verlangt vorhandenen Puffer und einen erfolgreichen Base64-Encoderaufruf. |
| 101 | <code>      return false;</code> | Meldet bei Speicher- oder Kodierfehler false, statt einen Teilstring zu verwenden. |
| 102 | <code>    output = reinterpret_cast&lt;const char *&gt;(buffer.get());</code> | Kopiert den erzeugten nullterminierten Base64-Text in den Arduino-Ausgabestring. |
| 103 | <code>    return output.length() == written;</code> | Prüft über die Encoderlänge, dass die vollständige Stringkopie gelungen ist. |
| 104 | <code>  }</code> | Beendet den in Zeile 96 geöffneten Block für <code>bool encodeBase64(const unsigned char *bytes, size_t length, String &amp;output)</code>. |
| 105 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 106 | <code>  const char *stringField(const cJSON *packet, const char *name)</code> | Liest ein benanntes Stringfeld aus einem Paket, ohne dessen Baum zu verändern. |
| 107 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 106: <code>const char *stringField(const cJSON *packet, const char *name)</code>. |
| 108 | <code>    const cJSON *field = cJSON_GetObjectItemCaseSensitive(packet, name);</code> | Sucht das Feld mit genauer Groß-/Kleinschreibung. |
| 109 | <code>    return cJSON_IsString(field) ? field-&gt;valuestring : nullptr;</code> | Gibt nur einen JSON-Stringwert zurück, sonst nullptr. |
| 110 | <code>  }</code> | Beendet den in Zeile 107 geöffneten Block für <code>const char *stringField(const cJSON *packet, const char *name)</code>. |
| 111 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 112 | <code>  bool decodeBase64(const char *input, unsigned char *output, size_t capacity,</code> | Beginnt einen begrenzten Base64-Decoder mit Ein- und Ausgabepuffer sowie Kapazität. |
| 113 | <code>                    size_t minimum, size_t maximum, size_t &amp;written)</code> | Ergänzt die erlaubte Mindest-/Höchstzahl dekodierter Bytes und die Ausgabe der tatsächlichen Länge. |
| 114 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 113: <code>size_t minimum, size_t maximum, size_t &amp;written)</code>. |
| 115 | <code>    if (!input) return false;</code> | Lehnt ein fehlendes Eingabefeld ab, bevor strlen aufgerufen wird. |
| 116 | <code>    const size_t length = std::strlen(input);</code> | Misst die Anzahl kodierter Zeichen. |
| 117 | <code>    if (length == 0 &#124;&#124; length % 4 != 0 &#124;&#124; length &gt; ((maximum + 2) / 3) * 4)</code> | Verlangt nichtleere Eingabe, Vierergruppen und eine aus dem Bytehöchstwert abgeleitete Textgrenze. |
| 118 | <code>      return false;</code> | Lehnt bei verletzter Längenregel die Base64-Daten ab. |
| 119 | <code>    size_t padding = 0;</code> | Beginnt mit keinem erwarteten Paddingzeichen. |
| 120 | <code>    if (input[length - 1] == '=') ++padding;</code> | Zählt ein Gleichheitszeichen am Textende. |
| 121 | <code>    if (input[length - 2] == '=') ++padding;</code> | Zählt gegebenenfalls das zweite Paddingzeichen direkt davor. |
| 122 | <code>    const size_t count = length / 4 * 3 - padding;</code> | Berechnet die durch Vierergruppen und Padding exakt angekündigte Byteanzahl. |
| 123 | <code>    if (count &lt; minimum &#124;&#124; count &gt; maximum &#124;&#124; count &gt; capacity) return false;</code> | Verlangt eine Bytezahl innerhalb des Feldvertrags und des real vorhandenen Ausgabepuffers. |
| 124 | <code>    for (size_t i = 0; i &lt; length - padding; ++i)</code> | Prüft alle Zeichen vor dem Padding. |
| 125 | <code>      if (base64Digit(input[i]) &lt; 0) return false;</code> | Lehnt jedes Zeichen außerhalb des normalen Base64-Alphabets ab, auch eingebettete Gleichheitszeichen. |
| 126 | <code>    const int last = base64Digit(input[length - padding - 1]);</code> | Liest den Wert des letzten tatsächlichen Datenzeichens für die Prüfung ungenutzter Bits. |
| 127 | <code>    if ((padding == 2 &amp;&amp; (last &amp; 15) != 0) &#124;&#124; (padding == 1 &amp;&amp; (last &amp; 3) != 0))</code> | Verlangt bei Padding nullgesetzte ungenutzte Bits, damit alternative nichtkanonische Base64-Schreibweisen abgelehnt werden. |
| 128 | <code>      return false;</code> | Bricht bei nichtkanonischen Paddingbits ab. |
| 129 | <code>    return mbedtls_base64_decode(output, capacity, &amp;written,</code> | Startet erst nach den eigenen Strukturprüfungen den Bibliotheksdecoder. |
| 130 | <code>        reinterpret_cast&lt;const unsigned char *&gt;(input), length) == 0 &amp;&amp; written == count;</code> | Verlangt zugleich Decodererfolg und genau die zuvor berechnete Byteanzahl. |
| 131 | <code>  }</code> | Beendet den in Zeile 114 geöffneten Block für <code>size_t minimum, size_t maximum, size_t &amp;written)</code>. |
| 132 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### UUID-Form

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 133 | <code>  bool validUuid(const char *value)</code> | Prüft die Form einer kleingeschriebenen UUID-Zeichenfolge; Version und Variantbits werden hier nicht zusätzlich geprüft. |
| 134 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 133: <code>bool validUuid(const char *value)</code>. |
| 135 | <code>    if (!value &#124;&#124; std::strlen(value) != 36) return false;</code> | Verlangt einen vorhandenen String mit genau 36 Zeichen. |
| 136 | <code>    for (size_t i = 0; i &lt; 36; ++i)</code> | Prüft jede UUID-Position. |
| 137 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 136: <code>for (size_t i = 0; i &lt; 36; ++i)</code>. |
| 138 | <code>      if (i == 8 &#124;&#124; i == 13 &#124;&#124; i == 18 &#124;&#124; i == 23)</code> | Erkennt die vier festen Trennpositionen einer UUID. |
| 139 | <code>      { if (value[i] != '-') return false; }</code> | Verlangt an diesen Positionen einen Bindestrich. |
| 140 | <code>      else if (!((value[i] &gt;= '0' &amp;&amp; value[i] &lt;= '9') &#124;&#124; (value[i] &gt;= 'a' &amp;&amp; value[i] &lt;= 'f')))</code> | Erlaubt an allen übrigen Stellen nur Ziffern und kleingeschriebene Hexbuchstaben. |
| 141 | <code>        return false;</code> | Lehnt das Paket bei einer ungültigen Kennungsstelle ab. |
| 142 | <code>    }</code> | Beendet den in Zeile 137 geöffneten Block für <code>for (size_t i = 0; i &lt; 36; ++i)</code>. |
| 143 | <code>    return true;</code> | Bestätigt die geprüfte äußere UUID-Form. |
| 144 | <code>  }</code> | Beendet den in Zeile 134 geöffneten Block für <code>bool validUuid(const char *value)</code>. |
| 145 | <code>}</code> | Beendet den in Zeile 14 geöffneten Block für <code>namespace</code>. |
| 146 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Gemeinsamen Schlüssel konfigurieren

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 147 | <code>namespace chat_crypto</code> | Beginnt die öffentlichen Funktionen des Krypto-Moduls. |
| 148 | <code>{</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 147: <code>namespace chat_crypto</code>. |
| 149 | <code>  bool configure(const char *hexKey)</code> | Übernimmt einen gemeinsamen 256-Bit-Schlüssel aus einer Hexdarstellung. |
| 150 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 149: <code>bool configure(const char *hexKey)</code>. |
| 151 | <code>    configured = false;</code> | Sperrt Kryptooperationen vorsorglich während der Neukonfiguration. |
| 152 | <code>    mbedtls_platform_zeroize(sharedKey, sizeof(sharedKey));</code> | Überschreibt den bisherigen Binärschlüssel, damit eine fehlgeschlagene Neukonfiguration ihn nicht weiter nutzbar lässt. |
| 153 | <code>    if (!hexKey &#124;&#124; std::strlen(hexKey) != kKeyBytes * 2) return false;</code> | Verlangt einen vorhandenen Schlüsseltext mit genau 64 Hexzeichen. |
| 154 | <code>    for (size_t i = 0; i &lt; kKeyBytes; ++i)</code> | Wandelt für jedes der 32 Schlüsselbytes zwei Hexzeichen um. |
| 155 | <code>    {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 154: <code>for (size_t i = 0; i &lt; kKeyBytes; ++i)</code>. |
| 156 | <code>      const int high = hexDigit(hexKey[i * 2]);</code> | Dekodiert das erste Zeichen des Bytepaars als oberes Halbbyte. |
| 157 | <code>      const int low = hexDigit(hexKey[i * 2 + 1]);</code> | Dekodiert das zweite Zeichen als unteres Halbbyte. |
| 158 | <code>      if (high &lt; 0 &#124;&#124; low &lt; 0)</code> | Prüft, ob eines der beiden Hexzeichen ungültig war. |
| 159 | <code>      {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 158: <code>if (high &lt; 0 &#124;&#124; low &lt; 0)</code>. |
| 160 | <code>        mbedtls_platform_zeroize(sharedKey, sizeof(sharedKey));</code> | Löscht auch einen bis dahin teilweise übernommenen Schlüssel. |
| 161 | <code>        return false;</code> | Lehnt die vollständige Konfiguration bei einem einzigen ungültigen Hexzeichen ab. |
| 162 | <code>      }</code> | Beendet den in Zeile 159 geöffneten Block für <code>if (high &lt; 0 &#124;&#124; low &lt; 0)</code>. |
| 163 | <code>      sharedKey[i] = static_cast&lt;unsigned char&gt;((high &lt;&lt; 4) &#124; low);</code> | Kombiniert die beiden Halbbytes und schreibt das resultierende Schlüsselbyte. |
| 164 | <code>    }</code> | Beendet den in Zeile 155 geöffneten Block für <code>for (size_t i = 0; i &lt; kKeyBytes; ++i)</code>. |
| 165 | <code>    configured = true;</code> | Gibt Kryptooperationen erst nach vollständiger erfolgreicher Übernahme frei. |
| 166 | <code>    return true;</code> | Meldet dem API-Start einen verwendbaren Schlüssel. |
| 167 | <code>  }</code> | Beendet den in Zeile 150 geöffneten Block für <code>bool configure(const char *hexKey)</code>. |
| 168 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Neue Nachricht verschlüsseln

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 169 | <code>  bool encrypt(const String &amp;text, String &amp;packet)</code> | Verschlüsselt einen neuen Text und gibt ein vollständiges transportierbares JSON-Paket zurück. |
| 170 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 169: <code>bool encrypt(const String &amp;text, String &amp;packet)</code>. |
| 171 | <code>    packet = "";</code> | Leert den Ausgabeparameter, damit ein Fehler kein altes Paket als neues Ergebnis stehen lässt. |
| 172 | <code>    // The enabled radio supplies entropy to the ESP hardware random generator.</code> | Dokumentiert die Abhängigkeit der Zufallserzeugung vom aktivierten Funkteil. |
| 173 | <code>    if (!configured &#124;&#124; WiFi.status() != WL_CONNECTED &#124;&#124; text.length() &gt; kMaxOutgoingBytes &#124;&#124;</code> | Verlangt konfigurierten Schlüssel, verbundene WLAN-Schnittstelle und höchstens 512 Textbytes. |
| 174 | <code>        !validText(reinterpret_cast&lt;const unsigned char *&gt;(text.c_str()), text.length()))</code> | Verlangt zusätzlich einen nichtleeren, zulässigen UTF-8-Text ohne verbotene Steuerzeichen. |
| 175 | <code>      return false;</code> | Lehnt die Verschlüsselung bei einem verletzten Eingangskriterium ab. |
| 176 | <code>    unsigned char nonce[kNonceBytes];</code> | Reserviert zwölf Bytes für die neue GCM-Nonce. |
| 177 | <code>    unsigned char uuidBytes[16];</code> | Reserviert sechzehn zufällige Bytes als Grundlage einer UUID. |
| 178 | <code>    unsigned char tag[kTagBytes];</code> | Reserviert sechzehn Bytes für den von GCM erzeugten Prüftag. |
| 179 | <code>    esp_fill_random(nonce, sizeof(nonce));</code> | Füllt die Nonce aus dem ESP-Hardwarezufallszahlengenerator. |
| 180 | <code>    esp_fill_random(uuidBytes, sizeof(uuidBytes));</code> | Erzeugt unabhängig davon Zufallsbytes für die Nachrichtenkennung. |
| 181 | <code>    uuidBytes[6] = (uuidBytes[6] &amp; 0x0f) &#124; 0x40;</code> | Setzt die UUID-Versionbits auf Version 4, ohne die übrigen Zufallsbits dieses Bytes zu verändern. |
| 182 | <code>    uuidBytes[8] = (uuidBytes[8] &amp; 0x3f) &#124; 0x80;</code> | Setzt die UUID-Variantbits auf das übliche 10-Muster. |
| 183 | <code>    char uuid[37];</code> | Reserviert 36 UUID-Zeichen plus Nullabschluss. |
| 184 | <code>    std::snprintf(uuid, sizeof(uuid),</code> | Beginnt die begrenzte Formatierung der UUID in den lokalen Zeichenpuffer. |
| 185 | <code>        "%02x%02x%02x%02x-%02x%02x-%02x%02x-%02x%02x-%02x%02x%02x%02x%02x%02x",</code> | Definiert die fünf kleingeschriebenen Hexgruppen mit Bindestrichen. |
| 186 | <code>        uuidBytes[0], uuidBytes[1], uuidBytes[2], uuidBytes[3], uuidBytes[4], uuidBytes[5],</code> | Liefert die ersten sechs Zufallsbytes an den Formatierer. |
| 187 | <code>        uuidBytes[6], uuidBytes[7], uuidBytes[8], uuidBytes[9], uuidBytes[10], uuidBytes[11],</code> | Liefert die mittleren sechs UUID-Bytes einschließlich Version und Variante. |
| 188 | <code>        uuidBytes[12], uuidBytes[13], uuidBytes[14], uuidBytes[15]);</code> | Liefert die letzten vier UUID-Bytes; snprintf begrenzt die Ausgabe auf den Puffer. |
| 189 | <code>    SecureBuffer ciphertext(text.length());</code> | Reserviert genau so viele Ciphertextbytes wie Klartextbytes; GCM ändert deren Länge nicht. |
| 190 | <code>    if (!ciphertext.bytes) return false;</code> | Lehnt die Operation bei fehlendem Ciphertextpuffer ab. |
| 191 | <code>    Gcm gcm;</code> | Erzeugt einen automatisch initialisierten und später freigegebenen GCM-Kontext. |
| 192 | <code>    if (mbedtls_gcm_setkey(&amp;gcm.context, MBEDTLS_CIPHER_ID_AES, sharedKey, 256) != 0 &#124;&#124;</code> | Setzt AES mit dem gemeinsamen 256-Bit-Schlüssel; ein Bibliotheksfehler beendet durch Kurzschluss die Verschlüsselung. |
| 193 | <code>        mbedtls_gcm_crypt_and_tag(&amp;gcm.context, MBEDTLS_GCM_ENCRYPT, text.length(),</code> | Startet GCM-Verschlüsselung für die exakte Textbytezahl. |
| 194 | <code>            nonce, sizeof(nonce), nullptr, 0,</code> | Übergibt Nonce und deren Länge; nullptr und 0 bedeuten ausdrücklich keine zusätzlichen authentifizierten Daten (AAD). |
| 195 | <code>            reinterpret_cast&lt;const unsigned char *&gt;(text.c_str()), ciphertext.bytes.get(),</code> | Übergibt den Klartext als Bytebereich und den reservierten Ciphertext als Ausgabe. |
| 196 | <code>            sizeof(tag), tag) != 0) return false;</code> | Lässt den 16-Byte-Tag erzeugen und bricht bei einem Verschlüsselungsfehler ab. |
| 197 | <code>    String nonce64, ciphertext64, tag64;</code> | Reserviert die drei JSON-tauglichen Base64-Ausgaben. |
| 198 | <code>    if (!encodeBase64(nonce, sizeof(nonce), nonce64) &#124;&#124;</code> | Kodiert die zwölf Noncebytes und beginnt die gemeinsame Fehlerprüfung. |
| 199 | <code>        !encodeBase64(ciphertext.bytes.get(), text.length(), ciphertext64) &#124;&#124;</code> | Kodiert genau die erzeugten Ciphertextbytes. |
| 200 | <code>        !encodeBase64(tag, sizeof(tag), tag64)) return false;</code> | Kodiert den GCM-Tag und lehnt jeden der drei Kodierfehler ab. |
| 201 | <code>    Json json(cJSON_CreateObject(), cJSON_Delete);</code> | Erzeugt den JSON-Paketbaum mit automatischer Freigabe. |
| 202 | <code>    if (!json &#124;&#124; !cJSON_AddNumberToObject(json.get(), "encryptionVersion", 1) &#124;&#124;</code> | Verlangt ein vorhandenes Objekt und trägt die Formatversion 1 ein. |
| 203 | <code>        !cJSON_AddStringToObject(json.get(), "clientMessageId", uuid) &#124;&#124;</code> | Trägt die neue Clientkennung ein, die bei Transportwiederholungen unverändert bleiben muss. |
| 204 | <code>        !cJSON_AddStringToObject(json.get(), "keyId", kKeyId) &#124;&#124;</code> | Trägt die öffentliche Schlüsselkennung shared-key-v1 ein, nicht den geheimen Schlüssel. |
| 205 | <code>        !cJSON_AddStringToObject(json.get(), "nonce", nonce64.c_str()) &#124;&#124;</code> | Trägt die Base64-Nonce ein. |
| 206 | <code>        !cJSON_AddStringToObject(json.get(), "ciphertext", ciphertext64.c_str()) &#124;&#124;</code> | Trägt den Base64-Ciphertext ein; Klartext wird dem JSON-Paket nicht hinzugefügt. |
| 207 | <code>        !cJSON_AddStringToObject(json.get(), "tag", tag64.c_str())) return false;</code> | Trägt den Base64-Tag ein und lehnt einen fehlgeschlagenen JSON-Feldaufbau ab. |
| 208 | <code>    char *serialized = cJSON_PrintUnformatted(json.get());</code> | Serialisiert den Paketbaum kompakt in einen von cJSON allokierten Zeichenpuffer. |
| 209 | <code>    if (!serialized) return false;</code> | Meldet einen Serialisierungs-/Allokationsfehler, falls kein Puffer erzeugt wurde. |
| 210 | <code>    const size_t length = std::strlen(serialized);</code> | Merkt die vollständige serialisierte Paketlänge. |
| 211 | <code>    packet = serialized;</code> | Kopiert das Paket in den vom Aufrufer bereitgestellten Arduino-String. |
| 212 | <code>    cJSON_free(serialized);</code> | Gibt den temporären cJSON-Serialisierungspuffer frei. |
| 213 | <code>    return packet.length() == length;</code> | Bestätigt Erfolg nur bei vollständig kopiertem Paketstring. |
| 214 | <code>  }</code> | Beendet den in Zeile 170 geöffneten Block für <code>bool encrypt(const String &amp;text, String &amp;packet)</code>. |
| 215 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |

#### Empfangenes Paket entschlüsseln und prüfen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 216 | <code>  bool decrypt(const cJSON *packet, String &amp;text)</code> | Entschlüsselt und authentifiziert ein Paket; die Ausgabe ist nur bei true als Nachricht zu verwenden. |
| 217 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 216: <code>bool decrypt(const cJSON *packet, String &amp;text)</code>. |
| 218 | <code>    text = "";</code> | Leert einen eventuell alten Klartext, bevor neue Daten geprüft werden. |
| 219 | <code>    if (!configured &#124;&#124; !cJSON_IsObject(packet)) return false;</code> | Verlangt einen konfigurierten Schlüssel und ein JSON-Objekt. |
| 220 | <code>    const cJSON *version = cJSON_GetObjectItemCaseSensitive(packet, "encryptionVersion");</code> | Liest die Paketformatversion als JSON-Feld. |
| 221 | <code>    const char *keyId = stringField(packet, "keyId");</code> | Liest die öffentliche Schlüsselkennung als String. |
| 222 | <code>    if (!cJSON_IsNumber(version) &#124;&#124; version-&gt;valuedouble != 1 &#124;&#124;</code> | Verlangt die numerische Formatversion 1. |
| 223 | <code>        !keyId &#124;&#124; std::strcmp(keyId, kKeyId) != 0 &#124;&#124;</code> | Verlangt genau die einzige unterstützte Schlüsselkennung. |
| 224 | <code>        !validUuid(stringField(packet, "clientMessageId"))) return false;</code> | Verlangt zusätzlich eine formal gültige kleingeschriebene UUID; andernfalls wird nicht dekodiert. |
| 225 | <code>    unsigned char nonce[kNonceBytes];</code> | Reserviert den zwölf Byte großen Noncepuffer. |
| 226 | <code>    unsigned char tag[kTagBytes];</code> | Reserviert den sechzehn Byte großen Tagpuffer. |
| 227 | <code>    size_t nonceLength = 0, tagLength = 0, ciphertextLength = 0;</code> | Initialisiert die tatsächlich dekodierten Bytezahlen der drei Binärfelder. |
| 228 | <code>    const char *encodedCiphertext = stringField(packet, "ciphertext");</code> | Liest den Base64-Ciphertextstring aus dem Paket. |
| 229 | <code>    if (!encodedCiphertext) return false;</code> | Verweigert die Entschlüsselung bei fehlendem Ciphertext. |
| 230 | <code>    const size_t encodedLength = std::strlen(encodedCiphertext);</code> | Misst den kodierten Ciphertext vor der Heapallokation. |
| 231 | <code>    if (encodedLength == 0 &#124;&#124; encodedLength &gt; ((kMaxIncomingBytes + 2) / 3) * 4) return false;</code> | Lehnt leeren oder bereits kodiert zu großen Inhalt vor der Allokation ab. |
| 232 | <code>    SecureBuffer ciphertext(encodedLength / 4 * 3 + 1);</code> | Reserviert einen sicheren Ciphertextpuffer aus der maximal möglichen dekodierten Größe dieser Base64-Länge. |
| 233 | <code>    if (!ciphertext.bytes &#124;&#124;</code> | Beginnt die gemeinsame Prüfung mit erfolgreicher Pufferallokation. |
| 234 | <code>        !decodeBase64(stringField(packet, "nonce"), nonce, sizeof(nonce), kNonceBytes, kNonceBytes, nonceLength) &#124;&#124;</code> | Dekodiert eine kanonische Nonce mit exakt zwölf Bytes in den festen Puffer. |
| 235 | <code>        !decodeBase64(stringField(packet, "tag"), tag, sizeof(tag), kTagBytes, kTagBytes, tagLength) &#124;&#124;</code> | Dekodiert einen kanonischen Tag mit exakt sechzehn Bytes. |
| 236 | <code>        !decodeBase64(encodedCiphertext, ciphertext.bytes.get(), ciphertext.size,</code> | Beginnt das begrenzte Dekodieren des Ciphertexts in den dynamischen Puffer. |
| 237 | <code>                      1, kMaxIncomingBytes, ciphertextLength)) return false;</code> | Verlangt ein bis 4096 Ciphertextbytes; jeder Feld- oder Decoderfehler führt zu false. |
| 238 | <code>    SecureBuffer plaintext(ciphertextLength + 1);</code> | Reserviert einen zu löschenden Klartextpuffer mit einem zusätzlichen Stringabschlussbyte. |
| 239 | <code>    if (!plaintext.bytes) return false;</code> | Lehnt bei Heapmangel ab, ohne eine Teilnachricht weiterzugeben. |
| 240 | <code>    Gcm gcm;</code> | Erzeugt den GCM-Kontext für die authentifizierte Entschlüsselung. |
| 241 | <code>    if (mbedtls_gcm_setkey(&amp;gcm.context, MBEDTLS_CIPHER_ID_AES, sharedKey, 256) != 0 &#124;&#124;</code> | Setzt den aktuellen gemeinsamen AES-256-Schlüssel und prüft den Bibliotheksstatus. |
| 242 | <code>        mbedtls_gcm_auth_decrypt(&amp;gcm.context, ciphertextLength, nonce, sizeof(nonce),</code> | Startet authentifizierte GCM-Entschlüsselung mit der dekodierten Nonce. |
| 243 | <code>            nullptr, 0, tag, sizeof(tag), ciphertext.bytes.get(), plaintext.bytes.get()) != 0 &#124;&#124;</code> | Verwendet keine AAD, prüft den Tag und schreibt nur im Rahmen des Bibliotheksaufrufs in den temporären Klartextpuffer. |
| 244 | <code>        !validText(plaintext.bytes.get(), ciphertextLength)) return false;</code> | Verlangt nach erfolgreicher Tagprüfung zusätzlich gültigen Nachrichtentext; jeder Fehler liefert false. |
| 245 | <code>    plaintext.bytes[ciphertextLength] = 0;</code> | Hängt nach den geprüften Klartextbytes einen Nullabschluss für die Stringübernahme an. |
| 246 | <code>    text = reinterpret_cast&lt;const char *&gt;(plaintext.bytes.get());</code> | Kopiert den Klartext in die Ausgabe; deren Lebensdauer reicht über die temporären SecureBuffer hinaus. |
| 247 | <code>    return text.length() == ciphertextLength;</code> | Bestätigt nur eine vollständige Stringkopie; die temporären Bytepuffer werden anschließend überschrieben. |
| 248 | <code>  }</code> | Beendet den in Zeile 217 geöffneten Block für <code>bool decrypt(const cJSON *packet, String &amp;text)</code>. |
| 249 | <code>}</code> | Beendet den in Zeile 148 geöffneten Block für <code>namespace chat_crypto</code>. |

## Datei: include/chat_api.h

[Originalquelle](../../include/chat_api.h), Originalzeilen 1–39. SHA-256 (LF-normalisiert): `e1f020e6a071c8fb80cb2b415ca5aa76801f8f798a3cf6ccd4159300170c080c`.


#### Vollständiger Header

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert die mehrfache Einbindung dieses Headers innerhalb derselben Übersetzungseinheit. |
| 2 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 3 | <code>#include &lt;Arduino.h&gt;</code> | Bindet Arduino-String und grundlegende ESP/Arduino-Datentypen ein. |
| 4 | <code>#include &lt;cstdint&gt;</code> | Bindet Ganzzahltypen mit festgelegter Bitbreite ein. |
| 5 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 6 | <code>namespace chat_api</code> | Öffnet die öffentliche Schnittstelle des API-Clients im Namensraum chat_api. |
| 7 | <code>{</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 6: <code>namespace chat_api</code>. |
| 8 | <code>  constexpr size_t kMaxOutgoingBytes = 512;</code> | Veröffentlicht die ausgehende 512-Byte-Grenze, damit die Oberfläche Eingaben passend begrenzen kann. |
| 9 | <code>  enum class State { NotConfigured, Offline, Connecting, Ready, Sending, Error };</code> | Definiert Nichtkonfiguration, fehlendes WLAN, Verbindungsaufbau, Bereitschaft, Versand und Fehler als getrennte UI-Zustände. |
| 10 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 11 | <code>  struct Message</code> | Definiert die Darstellung einer Nachricht im RAM; sie ist nicht dasselbe wie das verschlüsselte Transport-JSON. |
| 12 | <code>  {</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 11: <code>struct Message</code>. |
| 13 | <code>    String text;</code> | Speichert den entschlüsselten Nachrichtentext oder einen erklärenden Fehlertext im RAM. |
| 14 | <code>    String clientMessageId;</code> | Verknüpft lokale Blase und Serverpaket über die clientseitige UUID. |
| 15 | <code>    uint64_t sequence = 0;</code> | Speichert die Serverreihenfolge; 0 bezeichnet zunächst eine noch nicht bestätigte eigene Sendung. |
| 16 | <code>    bool fromPapa = false;</code> | Ordnet true Papa und false Luisa zu; Grundlage sind die Servermetadaten. |
| 17 | <code>    bool authenticated = false;</code> | Merkt eine erfolgreiche lokale GCM-Prüfung beziehungsweise die eigene Verschlüsselung; es authentifiziert nicht separat Servermetadaten. |
| 18 | <code>    bool pending = false;</code> | Markiert eine ausstehende lokale Sendung für die Versandpunkte in der Oberfläche. |
| 19 | <code>  };</code> | Beendet den in Zeile 12 geöffneten Block für <code>struct Message</code>. Das Semikolon schließt zugleich die Typdefinition ab. |
| 20 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 21 | <code>  // All functions below are called from the UI task. Network work runs separately.</code> | Dokumentiert die Aufrufregel: Alle folgenden Funktionen werden im UI-Task benutzt; Netzwerk läuft separat. |
| 22 | <code>  void begin();</code> | Startet einmalig Konfiguration, Wiederherstellung und Worker. |
| 23 | <code>  void update();</code> | Übernimmt wartende Workerereignisse in den sichtbaren Zustand; muss regelmäßig im UI-Task laufen. |
| 24 | <code>  State state();</code> | Erlaubt der Oberfläche das Abfragen des aktuellen API-Zustands. |
| 25 | <code>  const String &amp;status();</code> | Liefert den Statustext ohne Kopie als konstante Referenz. |
| 26 | <code>  // true: the encrypted packet is persisted and its local chat entry is visible.</code> | Dokumentiert den Erfolg von send: verschlüsselt persistiert und lokale Blase sichtbar; keine Lesebestätigung. |
| 27 | <code>  bool send(const String &amp;text);</code> | Nimmt Text zum Senden an und meldet boolesch die lokale sichere Annahme. |
| 28 | <code>  void retry();</code> | Fordert über die Workerqueue einen früheren Versuch an. |
| 29 | <code>  // Receive every ten minutes in rest mode; waking requests an immediate poll.</code> | Dokumentiert zehn Minuten Abrufabstand im Ruhemodus und sofortigen Abruf beim Aufwachen. |
| 30 | <code>  void setRestMode(bool resting);</code> | Übergibt die Ruhemoduswahl atomar an den Worker. |
| 31 | <code>  bool pending();</code> | Meldet, ob eine noch nicht abgeschlossene Sendung neue Sendungen blockiert. |
| 32 | <code>  uint32_t sentCount();</code> | Liefert die Anzahl in der aktuellen Sitzung lokal abgeschlossener Sendungen. |
| 33 | <code>  uint32_t revision();</code> | Liefert den Modellrevisionszähler für die Anzeigeaktualisierung. |
| 34 | <code>  // Incoming high-water mark, independent of the six-entry visible history.</code> | Erklärt den eigenständigen eingehenden Höchststand, der nicht auf die sechs sichtbaren Einträge begrenzt ist. |
| 35 | <code>  // Includes restored cache entries; outgoing messages never advance it.</code> | Erklärt, dass auch wiederhergestellte Cacheeinträge zählen, eigene ausgehende Nachrichten jedoch nicht. |
| 36 | <code>  uint64_t newestIncomingSequence();</code> | Liefert diese höchste bekannte Papa-Sequenz für die lokale Inboxanzeige. |
| 37 | <code>  size_t messageCount();</code> | Liefert die aktuelle Zahl belegter RAM-Verlaufseinträge. |
| 38 | <code>  const Message &amp;message(size_t index);</code> | Liefert eine konstante Nachrichtenreferenz; ein ungültiger Index gibt ein leeres Ersatzobjekt zurück. |
| 39 | <code>}</code> | Beendet den in Zeile 7 geöffneten Block für <code>namespace chat_api</code>. |

## Datei: include/chat_crypto.h

[Originalquelle](../../include/chat_crypto.h), Originalzeilen 1–12. SHA-256 (LF-normalisiert): `c3f3740fb36f848e4a5c5ef01861b8c4cf97891dc2bf6514a4c974d490eea43e`.


#### Vollständiger Header

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert die mehrfache Einbindung dieses Headers innerhalb derselben Übersetzungseinheit. |
| 2 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 3 | <code>#include &lt;Arduino.h&gt;</code> | Bindet Arduino-String und grundlegende ESP/Arduino-Datentypen ein. |
| 4 | <code>#include &lt;cJSON.h&gt;</code> | Bindet JSON-Bäume, Feldprüfung und kompakte Serialisierung ein. |
| 5 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 6 | <code>namespace chat_crypto</code> | Öffnet die öffentliche Kryptoschnittstelle im Namensraum chat_crypto. |
| 7 | <code>{</code> | Öffnet den Block zur vorherigen Deklaration oder Bedingung in Zeile 6: <code>namespace chat_crypto</code>. |
| 8 | <code>  // AES-256-GCM v1, no AAD, matching the existing Papa HTML client.</code> | Dokumentiert AES-256-GCM-Paketversion 1 ohne AAD als Kompatibilitätsvertrag mit Papas HTML-Client. |
| 9 | <code>  bool configure(const char *hexKey);</code> | Konfiguriert den gemeinsamen Schlüssel aus 64 Hexzeichen; false bedeutet unbrauchbare Konfiguration. |
| 10 | <code>  bool encrypt(const String &amp;text, String &amp;packet);</code> | Erzeugt aus Text ein neues JSON-Paket; bei false darf das Ergebnis nicht als Sendung verwendet werden. |
| 11 | <code>  bool decrypt(const cJSON *packet, String &amp;text);</code> | Entschlüsselt ein cJSON-Paket und prüft GCM sowie Textformat; nur bei true ist der Ausgabetext gültig. |
| 12 | <code>}</code> | Beendet den in Zeile 7 geöffneten Block für <code>namespace chat_crypto</code>. |

## Datei: include/chat_api_local.example.h

[Originalquelle](../../include/chat_api_local.example.h), Originalzeilen 1–7. SHA-256 (LF-normalisiert): `254426517d4392b44db961a4f7090782ef6b354eb7f8aa525b795217835c33b7`.


#### Vollständiger Header

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert die mehrfache Einbindung dieses Headers innerhalb derselben Übersetzungseinheit. |
| 2 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 3 | <code>// scripts/configure-chat-api.py erzeugt den privaten chat_api_local.h.</code> | Verweist auf das Skript, das den privaten Buildheader erzeugt; dies ist lediglich die veröffentlichbare Vorlage. |
| 4 | <code>// DEVICE_API_TOKEN und Nachrichtenschluessel duerfen nicht ins Repository.</code> | Dokumentiert, dass echte Gerätetokens und Nachrichtenschlüssel nicht eingecheckt werden sollen. |
| 5 | <code>#define LUBO_API_URL "https://lubo-lake.vercel.app"</code> | Zeigt die öffentliche API-Basisadresse als Buildmakro. |
| 6 | <code>#define LUBO_DEVICE_API_TOKEN ""</code> | Lässt das geheime Gerätetoken in der Vorlage bewusst leer; begin lehnt diesen Zustand ab. |
| 7 | <code>#define LUBO_MESSAGE_KEY_HEX ""</code> | Lässt den gemeinsamen Nachrichtenschlüssel in der Vorlage leer; er gehört ausschließlich in die private Konfiguration. |

## Datei: include/chat_api_ca.h

[Originalquelle](../../include/chat_api_ca.h), Originalzeilen 1–37. SHA-256 (LF-normalisiert): `24f2626f60a1df4b9fbc0b74c8529d9ecd37a908082f409b619b55b5d9f35f64`.


#### Vollständiger Header

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert die mehrfache Einbindung dieses Headers innerhalb derselben Übersetzungseinheit. |
| 2 | <code> </code> | Leerzeile trennt die benachbarten Deklarationen oder Verarbeitungsschritte. |
| 3 | <code>// GTS Root R1 from the verified production TLS chain, retrieved 2026-12-12.</code> | Dokumentiert Herkunft und damaliges Abrufdatum des öffentlichen Vertrauensankers; dies ist keine erneute Onlineprüfung. |
| 4 | <code>// CA repository: https://pki.goog/repository/</code> | Nennt die CA-Veröffentlichungsstelle als Provenienzhinweis im Quellcode. |
| 5 | <code>// HTTPS hostname and validity are also verified.</code> | Dokumentiert die zusätzlich von der TLS-Bibliothek geprüften Eigenschaften Hostname und Zertifikatsgültigkeit. |
| 6 | <code>static const char kChatApiRootCa[] PROGMEM = R"PEM(-----BEGIN CERTIFICATE-----</code> | Beginnt den im Programm-Flash gespeicherten PEM-String der öffentlichen GTS Root R1; request übergibt ihn an setCACert. |
| 7 | <code>MIIFVzCCAz+gAwIBAgINAgPlk28xsBNJiGuiFzANBgkqhkiG9w0BAQwFADBHMQsw</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 8 | <code>CQYDVQQGEwJVUzEiMCAGA1UEChMZR29vZ2xlIFRydXN0IFNlcnZpY2VzIExMQzEU</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 9 | <code>MBIGA1UEAxMLR1RTIFJvb3QgUjEwHhcNMTYwNjIyMDAwMDAwWhcNMzYwNjIyMDAw</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 10 | <code>MDAwWjBHMQswCQYDVQQGEwJVUzEiMCAGA1UEChMZR29vZ2xlIFRydXN0IFNlcnZp</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 11 | <code>Y2VzIExMQzEUMBIGA1UEAxMLR1RTIFJvb3QgUjEwggIiMA0GCSqGSIb3DQEBAQUA</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 12 | <code>A4ICDwAwggIKAoICAQC2EQKLHuOhd5s73L+UPreVp0A8of2C+X0yBoJx9vaMf/vo</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 13 | <code>27xqLpeXo4xL+Sv2sfnOhB2x+cWX3u+58qPpvBKJXqeqUqv4IyfLpLGcY9vXmX7w</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 14 | <code>Cl7raKb0xlpHDU0QM+NOsROjyBhsS+z8CZDfnWQpJSMHobTSPS5g4M/SCYe7zUjw</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 15 | <code>TcLCeoiKu7rPWRnWr4+wB7CeMfGCwcDfLqZtbBkOtdh+JhpFAz2weaSUKK0Pfybl</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 16 | <code>qAj+lug8aJRT7oM6iCsVlgmy4HqMLnXWnOunVmSPlk9orj2XwoSPwLxAwAtcvfaH</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 17 | <code>szVsrBhQf4TgTM2S0yDpM7xSma8ytSmzJSq0SPly4cpk9+aCEI3oncKKiPo4Zor8</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 18 | <code>Y/kB+Xj9e1x3+naH+uzfsQ55lVe0vSbv1gHR6xYKu44LtcXFilWr06zqkUspzBmk</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 19 | <code>MiVOKvFlRNACzqrOSbTqn3yDsEB750Orp2yjj32JgfpMpf/VjsPOS+C12LOORc92</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 20 | <code>wO1AK/1TD7Cn1TsNsYqiA94xrcx36m97PtbfkSIS5r762DL8EGMUUXLeXdYWk70p</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 21 | <code>aDPvOmbsB4om3xPXV2V4J95eSRQAogB/mqghtqmxlbCluQ0WEdrHbEg8QOB+DVrN</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 22 | <code>VjzRlwW5y0vtOUucxD/SVRNuJLDWcfr0wbrM7Rv1/oFB2ACYPTrIrnqYNxgFlQID</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 23 | <code>AQABo0IwQDAOBgNVHQ8BAf8EBAMCAYYwDwYDVR0TAQH/BAUwAwEB/zAdBgNVHQ4E</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 24 | <code>FgQU5K8rJnEaK0gnhS9SZizv8IkTcT4wDQYJKoZIhvcNAQEMBQADggIBAJ+qQibb</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 25 | <code>C5u+/x6Wki4+omVKapi6Ist9wTrYggoGxval3sBOh2Z5ofmmWJyq+bXmYOfg6LEe</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 26 | <code>QkEzCzc9zolwFcq1JKjPa7XSQCGYzyI0zzvFIoTgxQ6KfF2I5DUkzps+GlQebtuy</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 27 | <code>h6f88/qBVRRiClmpIgUxPoLW7ttXNLwzldMXG+gnoot7TiYaelpkttGsN/H9oPM4</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 28 | <code>7HLwEXWdyzRSjeZ2axfG34arJ45JK3VmgRAhpuo+9K4l/3wV3s6MJT/KYnAK9y8J</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 29 | <code>ZgfIPxz88NtFMN9iiMG1D53Dn0reWVlHxYciNuaCp+0KueIHoI17eko8cdLiA6Ef</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 30 | <code>MgfdG+RCzgwARWGAtQsgWSl4vflVy2PFPEz0tv/bal8xa5meLMFrUKTX5hgUvYU/</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 31 | <code>Z6tGn6D/Qqc6f1zLXbBwHSs09dR2CQzreExZBfMzQsNhFRAbd03OIozUhfJFfbdT</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 32 | <code>6u9AWpQKXCBfTkBdYiJ23//OYb2MI3jSNwLgjt7RETeJ9r/tSQdirpLsQBqvFAnZ</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 33 | <code>0E6yove+7u7Y/9waLd64NnHi/Hm3lCXRSHNboTXns5lndcEZOitHTtNCjv0xyBZm</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 34 | <code>2tIMPNuzjsmhDYAPexZ3FL//2wmUspO8IFgV6dtxQ/PeEMMA3KgqlbbC1j+Qa3bb</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 35 | <code>bP6MvPJwNQzcmRk13NfIRmPVNnGuV/u3gm3c</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 36 | <code>-----END CERTIFICATE-----</code> | Öffentlicher PEM-Datenblock, Originalzeilen 7–36: Base64-kodiertes X.509-Rootzertifikat einschließlich Endmarkierung; keine Laufzeitlogik und kein geheimer Schlüssel. Einzelne Base64-Zeilen tragen nur zum Gesamtdatenblock bei. |
| 37 | <code>)PEM";</code> | Schließt den rohen PEM-String und die Konstantendeklaration ab. |

## Abdeckungsnachweis

| Quelle | Originalbereich | Tabellenzeilen |
| --- | --- | --- |
| [src/chat_api.cpp](../../src/chat_api.cpp) | 1–771 | 771 |
| [src/chat_crypto.cpp](../../src/chat_crypto.cpp) | 1–249 | 249 |
| [include/chat_api.h](../../include/chat_api.h) | 1–39 | 39 |
| [include/chat_crypto.h](../../include/chat_crypto.h) | 1–12 | 12 |
| [include/chat_api_local.example.h](../../include/chat_api_local.example.h) | 1–7 | 7 |
| [include/chat_api_ca.h](../../include/chat_api_ca.h) | 1–37 | 37 |

Die Ausgabe lässt sich mit `python docs/code-handbuch/_build/build_02.py` aus dem Projektordner neu erzeugen. Der Generator bricht ab, wenn eine nicht als Struktur erkannte Quellzeile keine konkrete Erklärung besitzt. Bei Codeänderungen sind Erläuterungen und Zeilenzuordnung vor einer Neuerzeugung fachlich zu aktualisieren.
