# Tastatur, WLAN und Pferdespiel – jede Quellzeile erklärt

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


## Datei: include/chat_keyboard.h

Quelle: [include/chat_keyboard.h](../../include/chat_keyboard.h) · **39 Zeilen** · SHA-256 (LF-normalisiert): `817b9a74209c7b27868fb92dd958716349d97c97b2702e46d140cf21aeeda62a`


### Schnittstelle und Ereignismodell

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden der Tastaturschnittstelle innerhalb einer Übersetzungseinheit. |
| 2 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Schnittstelle und Ereignismodell“; sie führt keine Anweisung aus. |
| 3 | <code>namespace chat_keyboard</code> | Bündelt Tasten, Ereignistyp und die zwei öffentlichen Funktionen im Namensraum chat_keyboard. |
| 4 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 3: <code>namespace chat_keyboard</code>. |
| 5 | <code>  enum class Key</code> | Definiert einen streng typisierten Tastencode; Character transportiert Text, andere Werte benennen Bedienaktionen. |
| 6 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 5: <code>enum class Key</code>. |
| 7 | <code>    Character,</code> | Markiert ein Zeichenereignis; das konkrete Zeichen steht zusätzlich in Event.character. |
| 8 | <code>    Up,</code> | Benennt die Pfeiltaste nach oben, die beispielsweise den Chat nach oben scrollt. |
| 9 | <code>    Down,</code> | Benennt die Pfeiltaste nach unten für Listen- und Chatnavigation. |
| 10 | <code>    Left,</code> | Benennt die linke Pfeiltaste zum Verschieben des Eingabecursors. |
| 11 | <code>    Right,</code> | Benennt die rechte Pfeiltaste zum Verschieben des Eingabecursors. |
| 12 | <code>    Enter,</code> | Benennt Enter: Die Oberfläche entscheidet je Seite zwischen Bestätigen, Verbinden und Senden. |
| 13 | <code>    Escape,</code> | Benennt Escape zum Zurückgehen oder Abbrechen der jeweils aktuellen Eingabe. |
| 14 | <code>    Backspace,</code> | Benennt Backspace zum Löschen des Zeichens vor dem Cursor. |
| 15 | <code>    Tab,</code> | Benennt Tab; im Chat fordert die Oberfläche damit einen API-Wiederholungsversuch an. |
| 16 | <code>    F1,</code> | Benennt die erste Funktionstaste für die erste Spielseite. |
| 17 | <code>    F2,</code> | Benennt die zweite Funktionstaste für die zweite Spielseite. |
| 18 | <code>    F3,</code> | Benennt die dritte Funktionstaste für die dritte Spielseite. |
| 19 | <code>    F4,</code> | Benennt die vierte Funktionstaste für die vierte Spielseite. |
| 20 | <code>    F5,</code> | Benennt die fünfte Funktionstaste für die fünfte Spielseite. |
| 21 | <code>    F6,</code> | Benennt die sechste Funktionstaste; die Oberfläche öffnet damit das Pferdespiel. |
| 22 | <code>    // Fresh physical key press without a mapped UI action (e.g. Shift/Fn).</code> | Dokumentiert frische physische Tasten ohne zugeordnete UI-Aktion, etwa Shift oder Fn. |
| 23 | <code>    Activity</code> | Meldet solche Tasten als Aktivität, damit auch sie den Ruhemodus beenden beziehungsweise verzögern. |
| 24 | <code>  };</code> | Schließt den in Zeile 6 geöffneten Block zu <code>enum class Key</code> (zugehörige Deklaration/Bedingung in Zeile 5). Das Semikolon beendet die Typdeklaration. |
| 25 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Schnittstelle und Ereignismodell“; sie führt keine Anweisung aus. |

### Event und öffentliche Funktionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 26 | <code>  struct Event</code> | Fasst die transportierten Daten eines Tastaturereignisses in einer kopierbaren Struktur zusammen. |
| 27 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 26: <code>struct Event</code>. |
| 28 | <code>    Key key;</code> | Speichert, welche Taste beziehungsweise Bedienaktion ausgelöst wurde. |
| 29 | <code>    char character;</code> | Speichert ein einzelnes Zeichen; für reine Bedienaktionen bleibt es null. |
| 30 | <code>    bool repeated;</code> | Kennzeichnet automatische Wiederholungen; Aufwecken und Pferdefütterung können diese gesondert behandeln. |
| 31 | <code>    constexpr Event(Key value = Key::Character, char text = 0, bool repeat = false) :</code> | Deklariert den constexpr-Konstruktor mit Standardwerten Zeichenereignis, Nullzeichen und frischer Druck. |
| 32 | <code>        key(value), character(text), repeated(repeat) {}</code> | Initialisiert alle drei Felder aus den Argumenten; der leere Konstruktorrumpf braucht keine weiteren Zuweisungen. |
| 33 | <code>  };</code> | Schließt den in Zeile 27 geöffneten Block zu <code>struct Event</code> (zugehörige Deklaration/Bedingung in Zeile 26). Das Semikolon beendet die Typdeklaration. |
| 34 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Event und öffentliche Funktionen“; sie führt keine Anweisung aus. |
| 35 | <code>  // Starts a separate I2C task so E-Ink refreshes cannot block key polling.</code> | Begründet den separaten I²C-Task: Ein E-Paper-Transfer soll die Tastaturabfrage nicht anhalten. |
| 36 | <code>  bool begin();</code> | Deklariert die Initialisierung; false meldet einen Fehler bei Bus, Queue oder Taskanlage. |
| 37 | <code>  // Non-blocking; call only from the UI task.</code> | Legt den Aufrufvertrag fest: Ereignisse ohne Warten und ausschließlich aus dem UI-Task lesen. |
| 38 | <code>  bool read(Event &amp;event);</code> | Deklariert das Entnehmen eines Ereignisses in die übergebene Referenz; true bedeutet tatsächlich ein Ereignis. |
| 39 | <code>}</code> | Schließt den in Zeile 4 geöffneten Block zu <code>namespace chat_keyboard</code> (zugehörige Deklaration/Bedingung in Zeile 3). |

## Datei: include/chat_wifi.h

Quelle: [include/chat_wifi.h](../../include/chat_wifi.h) · **27 Zeilen** · SHA-256 (LF-normalisiert): `bf1be1b440c8a5b35c677f927eb5b9f83705876a299c56d787adcf810bc2cb37`


### Zustände und Netzwerkdaten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden der WLAN-Schnittstelle in derselben Übersetzungseinheit. |
| 2 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Zustände und Netzwerkdaten“; sie führt keine Anweisung aus. |
| 3 | <code>#include &lt;Arduino.h&gt;</code> | Liefert Arduino-Typen wie String sowie die hier verwendeten Ganzzahl- und Größenangaben. |
| 4 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Zustände und Netzwerkdaten“; sie führt keine Anweisung aus. |
| 5 | <code>namespace chat_wifi</code> | Bündelt den WLAN-Ablauf und seine abfragbaren Daten unter chat_wifi. |
| 6 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 5: <code>namespace chat_wifi</code>. |
| 7 | <code>  enum class State { Scanning, Selecting, Connecting, Connected, Error };</code> | Definiert Suche, Auswahl, Verbindungsaufbau, Verbindung und Fehler als getrennte Modulzustände. |
| 8 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Zustände und Netzwerkdaten“; sie führt keine Anweisung aus. |
| 9 | <code>  struct Network</code> | Definiert einen Eintrag der auf dem Display angebotenen Netzwerkliste. |
| 10 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 9: <code>struct Network</code>. |
| 11 | <code>    String ssid;</code> | Speichert die unveränderte SSID; die Darstellung darf den echten Netzwerknamen nicht verändern. |
| 12 | <code>    int32_t rssi;</code> | Speichert die Signalstärke als vorzeichenbehafteten RSSI-Wert; größere Werte bedeuten hier besseren Empfang. |
| 13 | <code>    bool open;</code> | Kennzeichnet ein offenes Netz, für das kein WLAN-Passwort eingegeben werden soll. |
| 14 | <code>    bool supported;</code> | Kennzeichnet einen Sicherheitstyp, den das aktuelle Verbindungsmodul unterstützt. |
| 15 | <code>  };</code> | Schließt den in Zeile 10 geöffneten Block zu <code>struct Network</code> (zugehörige Deklaration/Bedingung in Zeile 9). Das Semikolon beendet die Typdeklaration. |
| 16 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Zustände und Netzwerkdaten“; sie führt keine Anweisung aus. |

### Öffentlicher Aufrufvertrag

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 17 | <code>  // Call from the UI task only. Scans and connections finish in update().</code> | Schreibt vor, dass alle öffentlichen Aufrufe im UI-Task erfolgen; asynchrone Funkoperationen werden in update ausgewertet. |
| 18 | <code>  void begin();</code> | Deklariert den Start mit gespeicherten Zugangsdaten oder einer neuen Netzwerksuche. |
| 19 | <code>  void update();</code> | Deklariert die regelmäßige Auswertung von Scan, Verbindung, Fristen und Verbindungsabbruch. |
| 20 | <code>  void scan();</code> | Deklariert eine erneute asynchrone Netzwerksuche ohne zusätzlichen Hinweistext. |
| 21 | <code>  bool connect(const String &amp;ssid, const String &amp;password);</code> | Deklariert einen manuellen Verbindungsauftrag; true bestätigt dessen Annahme, noch keine erfolgreiche Anmeldung. |
| 22 | <code>  State state();</code> | Deklariert die Abfrage des aktuellen WLAN-Modulzustands. |
| 23 | <code>  const String &amp;message();</code> | Liefert den aktuellen Meldungstext als konstante Referenz; die Oberfläche soll ihn nur lesen. |
| 24 | <code>  size_t networkCount();</code> | Liefert die Anzahl gültiger Einträge in der begrenzten Netzwerkliste. |
| 25 | <code>  const Network &amp;network(size_t index);</code> | Liefert einen Eintrag per Index als konstante Referenz; die Umsetzung bietet für ungültige Indizes einen leeren Ersatz. |
| 26 | <code>  String ssid();</code> | Liefert den verbundenen oder gerade versuchten Netzwerknamen als eigene String-Kopie. |
| 27 | <code>}</code> | Schließt den in Zeile 6 geöffneten Block zu <code>namespace chat_wifi</code> (zugehörige Deklaration/Bedingung in Zeile 5). |

## Datei: include/horse_game.h

Quelle: [include/horse_game.h](../../include/horse_game.h) · **49 Zeilen** · SHA-256 (LF-normalisiert): `6fd8a67899a355ef6f8ab472becc0d8abde1c7930fc3f531e3556f258a5a4ba6`


### Zustände und Animationskonfiguration

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden der Pferdespielschnittstelle. |
| 2 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Zustände und Animationskonfiguration“; sie führt keine Anweisung aus. |
| 3 | <code>#include &lt;cstdint&gt;</code> | Liefert die Ganzzahltypen mit festgelegter Bitbreite für Speicherformat und Animation. |
| 4 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Zustände und Animationskonfiguration“; sie führt keine Anweisung aus. |
| 5 | <code>namespace horse_game</code> | Gruppiert die Pferdelogik im Namensraum horse_game. |
| 6 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 5: <code>namespace horse_game</code>. |
| 7 | <code>  enum class State { Wake, Idle, Eat, Happy };</code> | Definiert die vier Animationszustände Aufwachen, ruhiges Warten, Fressen und Freude. |
| 8 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Zustände und Animationskonfiguration“; sie führt keine Anweisung aus. |
| 9 | <code>  struct Clips</code> | Beschreibt für jeden Zustand die Bildanzahl sowie die Mindestanzeigezeit eines Bildes. |
| 10 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 9: <code>struct Clips</code>. |
| 11 | <code>    uint16_t wake;</code> | Speichert die Anzahl Aufwachbilder. |
| 12 | <code>    uint16_t idle;</code> | Speichert die Anzahl Bilder der wiederholten Ruheanimation. |
| 13 | <code>    uint16_t eat;</code> | Speichert die Anzahl Fressbilder. |
| 14 | <code>    uint16_t happy;</code> | Speichert die Anzahl Freudenbilder. |
| 15 | <code>    uint32_t frameMs;</code> | Speichert die Mindestdauer eines bereits übertragenen Bildes in Millisekunden. |
| 16 | <code>    constexpr Clips(uint16_t wakeFrames = 1, uint16_t idleFrames = 1,</code> | Beginnt den constexpr-Konstruktor; Aufwachen und Idle erhalten standardmäßig je ein Bild. |
| 17 | <code>                    uint16_t eatFrames = 1, uint16_t happyFrames = 1,</code> | Setzt auch Fressen und Freude standardmäßig auf ein Bild; so funktioniert ein statischer Fallback. |
| 18 | <code>                    uint32_t milliseconds = 500) :</code> | Setzt die Standardanzeigezeit auf 500 ms und beginnt die Feldinitialisierung. |
| 19 | <code>        wake(wakeFrames), idle(idleFrames), eat(eatFrames), happy(happyFrames),</code> | Übernimmt die vier übergebenen Bildzahlen in die Zustandskonfiguration. |
| 20 | <code>        frameMs(milliseconds) {}</code> | Übernimmt die Zeitvorgabe; der leere Rumpf lässt alle Arbeit in der Initialisierungsliste. |
| 21 | <code>  };</code> | Schließt den in Zeile 10 geöffneten Block zu <code>struct Clips</code> (zugehörige Deklaration/Bedingung in Zeile 9). Das Semikolon beendet die Typdeklaration. |
| 22 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Zustände und Animationskonfiguration“; sie führt keine Anweisung aus. |

### Spiel- und Speicherfunktionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 23 | <code>  // Call from the UI task only. A saved balance always wins over initialCarrots.</code> | Fordert Aufrufe aus dem UI-Task und erklärt, dass ein gespeicherter Vorrat den Startwert ersetzt. |
| 24 | <code>  // An unreadable existing wallet is preserved and disables balance changes.</code> | Verspricht den Schutz eines vorhandenen unlesbaren Vorrats: Er wird erhalten und Änderungen bleiben gesperrt. |
| 25 | <code>  bool begin(uint32_t initialCarrots, const Clips &amp;clips = Clips{});</code> | Deklariert Laden oder erstmaliges Anlegen des Vorrats; eine Standard-Clips-Konfiguration ist optional. |
| 26 | <code>  void open(uint32_t now);</code> | Deklariert das Öffnen mit Zeitstempel und Neustart der Aufwachanimation. |
| 27 | <code>  void close();</code> | Deklariert das Schließen der Spielseite ohne Löschen des Karottenstands. |
| 28 | <code>  // Sleep freezes the current pose. Resume requests that same frame again,</code> | Dokumentiert das Einfrieren der aktuellen Pose bei Ruhemodus und erneute Anforderung derselben Pose beim Fortsetzen. |
| 29 | <code>  // then its normal delay starts only after the display acknowledges it.</code> | Erklärt den Zeitbezug: Die normale Bilddauer beginnt erst nach Bestätigung durch das Display. |
| 30 | <code>  void pause();</code> | Deklariert das Pausieren eines aktiven Spiels. |
| 31 | <code>  void resume();</code> | Deklariert das Fortsetzen eines zuvor pausierten Spiels. |
| 32 | <code>  void update(uint32_t now);</code> | Deklariert den regelmäßigen Animationsschritt anhand eines Millisekundenzeitstempels. |
| 33 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Spiel- und Speicherfunktionen“; sie führt keine Anweisung aus. |
| 34 | <code>  // A true result means exactly one carrot was durably debited. The caller</code> | Definiert true als genau eine dauerhaft abgebuchte Karotte, nicht bloß eine angefragte Animation. |
| 35 | <code>  // should pass only fresh Space presses, not keyboard auto-repeat events.</code> | Überträgt die Filterung gehaltener Tasten an die Oberfläche: Nur frische Leertastendrücke übergeben. |
| 36 | <code>  bool feed(uint32_t now);</code> | Deklariert die Fütterungsaktion; die Umsetzung prüft Zustand und Speicherung selbst. |
| 37 | <code>  // For future learning-game rewards; saturates at UINT32_MAX without wrapping.</code> | Dokumentiert die zukünftige Belohnungsschnittstelle und das Sättigen bei UINT32_MAX statt Zahlenüberlauf. |
| 38 | <code>  bool awardCarrots(uint32_t amount);</code> | Deklariert die dauerhafte Vergabe zusätzlicher Karotten. |
| 39 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Spiel- und Speicherfunktionen“; sie führt keine Anweisung aus. |
| 40 | <code>  // A pending frame gets its own full delay after the display has finished.</code> | Fordert für jedes neue Bild die volle Anzeigedauer nach Ende des tatsächlichen Displaytransfers. |
| 41 | <code>  // Repeated acknowledgements of the same frame do not extend its lifetime.</code> | Hält fest, dass doppelte Bestätigungen desselben Bildes dessen Anzeigezeit nicht verlängern. |
| 42 | <code>  void onFrameDisplayed(uint32_t now);</code> | Deklariert die Bestätigung eines fertig angezeigten Frames durch die Oberfläche. |
| 43 | <code>  State state();</code> | Liefert den aktuell ausgewählten Animationszustand. |
| 44 | <code>  uint16_t frameIndex();</code> | Liefert den nullbasierten Bildindex innerhalb dieses Zustands. |
| 45 | <code>  uint32_t carrots();</code> | Liefert den aktuellen, erfolgreich gespeicherten Karottenstand im RAM. |
| 46 | <code>  uint32_t revision();</code> | Liefert einen Änderungszähler, mit dem die Oberfläche unnötige Neuzeichnungen vermeidet. |
| 47 | <code>  bool active();</code> | Meldet, ob die Spielseite aktuell aktiv ist; Pausieren und Aktivsein sind getrennte Eigenschaften. |
| 48 | <code>  bool storageAvailable();</code> | Meldet, ob ein gültiger Vorrat geladen wurde und der letzte Speicherstatus erfolgreich ist. |
| 49 | <code>}</code> | Schließt den in Zeile 6 geöffneten Block zu <code>namespace horse_game</code> (zugehörige Deklaration/Bedingung in Zeile 5). |

## Datei: include/horse_assets.h

Quelle: [include/horse_assets.h](../../include/horse_assets.h) · **18 Zeilen** · SHA-256 (LF-normalisiert): `4a6fb834136dd3c30ca0bc8145fbf68e8bb9974cf68bd5af23dccbf16baba758`


### Bildmaße, Speicherformat und Decodervertrag

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden der Schnittstelle für Pferdebilddaten. |
| 2 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Bildmaße, Speicherformat und Decodervertrag“; sie führt keine Anweisung aus. |
| 3 | <code>#include &lt;cstddef&gt;</code> | Liefert size_t für Puffergrößen und Kapazitätsangaben. |
| 4 | <code>#include &lt;cstdint&gt;</code> | Liefert uint8_t und uint16_t für Bitmapbytes, Bildmaße und Indizes. |
| 5 | <code>#include "horse_game.h"</code> | Bindet den Zustandsdatentyp horse_game::State ein, den die Bildauswahl verwendet. |
| 6 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Bildmaße, Speicherformat und Decodervertrag“; sie führt keine Anweisung aus. |
| 7 | <code>namespace horse_assets</code> | Bündelt Konstanten und Decoder-Schnittstelle unter horse_assets. |
| 8 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 7: <code>namespace horse_assets</code>. |
| 9 | <code>  constexpr uint16_t kWidth = 400;</code> | Legt die Bitmapbreite auf 400 Pixel fest, passend zum LuBo-Display. |
| 10 | <code>  constexpr uint16_t kHeight = 300;</code> | Legt die Bitmaphöhe auf 300 Pixel fest. |
| 11 | <code>  constexpr size_t kBitmapBytes = 15000;</code> | Reserviert 15000 Bytes für ein Vollbild: 400 mal 300 Pixel geteilt durch acht Bits pro Byte. |
| 12 | <code>  constexpr uint16_t kFramesPerClip = 4;</code> | Legt die exportierte Bildanzahl je Animationsclip auf vier fest. |
| 13 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Bildmaße, Speicherformat und Decodervertrag“; sie führt keine Anweisung aus. |
| 14 | <code>  uint16_t frameCount(horse_game::State state);</code> | Deklariert die Abfrage der Bildanzahl für einen Pferdezustand; die Umsetzung liegt in src/horse_assets.cpp. |
| 15 | <code>  // MSB-first: 1 = black, 0 = white. Destination needs kBitmapBytes bytes.</code> | Dokumentiert das Ausgabeformat: höchstwertiges Bit zuerst, eins schwarz, null weiß, mindestens 15000 Zielbytes. |
| 16 | <code>  // false on invalid state/frame/buffer or malformed encoded bounds.</code> | Dokumentiert false als Decoderfehler bei unzulässigem Zustand, Bildindex, Puffer oder beschädigten Kodierungsgrenzen. |
| 17 | <code>  bool decode(horse_game::State state, uint16_t frame, uint8_t *destination, size_t capacity);</code> | Deklariert das Entpacken eines Zustandsbildes in den Zielpuffer; capacity verhindert eine zu kleine Ausgabeallokation. |
| 18 | <code>}</code> | Schließt den in Zeile 8 geöffneten Block zu <code>namespace horse_assets</code> (zugehörige Deklaration/Bedingung in Zeile 7). |

## Datei: src/chat_keyboard.cpp

Quelle: [src/chat_keyboard.cpp](../../src/chat_keyboard.cpp) · **261 Zeilen** · SHA-256 (LF-normalisiert): `c6967dec9fea13adb4f062cd445374377e295825ae8a1720564cae32095099d1`


### Abhängigkeiten, Zustand und Tastenmatrizen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>// KeebDeck Basic host mapping follows the original Solder Party keymap.</code> | Dokumentiert die Herkunft der Matrixzuordnung: originale Solder-Party-Tastenbelegung des KeebDeck Basic. |
| 2 | <code>#include "chat_keyboard.h"</code> | Bindet Key, Event und die Deklarationen der öffentlichen Tastaturfunktionen ein. |
| 3 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Zustand und Tastenmatrizen“; sie führt keine Anweisung aus. |
| 4 | <code>#include &lt;Arduino.h&gt;</code> | Liefert Arduino-Zeitfunktionen und Basistypen für Hardware und Zeitsteuerung. |
| 5 | <code>#include &lt;Wire.h&gt;</code> | Bindet Wire ein, damit der ESP über I²C auf die Tastaturregister zugreifen kann. |
| 6 | <code>#include &lt;freertos/FreeRTOS.h&gt;</code> | Liefert FreeRTOS-Konstanten und die Umrechnung von Millisekunden in Scheduler-Ticks. |
| 7 | <code>#include &lt;freertos/queue.h&gt;</code> | Liefert die Queue-Funktionen zum threadsicheren Transport der Tastaturereignisse. |
| 8 | <code>#include &lt;freertos/task.h&gt;</code> | Liefert Taskanlage und Taskpausen für die unabhängige Tastaturabfrage. |
| 9 | <code>#include &lt;cstring&gt;</code> | Liefert memset, mit dem die komplette Matrix der gehaltenen Tasten zurückgesetzt wird. |
| 10 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Zustand und Tastenmatrizen“; sie führt keine Anweisung aus. |
| 11 | <code>namespace</code> | Beginnt den anonymen Namensraum; darin bleiben Hilfsfunktionen und Zustand auf diese Datei beschränkt. |
| 12 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 11: <code>namespace</code>. |
| 13 | <code>  using chat_keyboard::Event;</code> | Macht den Ereignistyp im privaten Code ohne wiederholtes chat_keyboard-Präfix verwendbar. |
| 14 | <code>  using chat_keyboard::Key;</code> | Macht entsprechend den Tastencode Key direkt verfügbar. |
| 15 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Zustand und Tastenmatrizen“; sie führt keine Anweisung aus. |
| 16 | <code>  constexpr uint8_t kAddress = 0x1f;</code> | Setzt die erwartete I²C-Geräteadresse auf 0x1F; ein anderes Keyboard benötigt hier eine passende Adresse. |
| 17 | <code>  constexpr int kSda = 21;</code> | Wählt GPIO21 als I²C-Datenleitung SDA gemäß bestätigter Verkabelung. |
| 18 | <code>  constexpr int kScl = 22;</code> | Wählt GPIO22 als I²C-Taktleitung SCL. |
| 19 | <code>  constexpr uint32_t kRepeatDelayMs = 500;</code> | Lässt einen frischen Tastendruck 500 ms unverändert, bevor automatische Wiederholungen beginnen. |
| 20 | <code>  constexpr uint32_t kRepeatIntervalMs = 90;</code> | Legt den Abstand nachfolgender Wiederholungen auf 90 ms fest. |
| 21 | <code>  QueueHandle_t eventQueue = nullptr;</code> | Hält das Queue-Handle; nullptr kennzeichnet die noch nicht angelegte Ereigniswarteschlange. |
| 22 | <code>  TaskHandle_t keyboardTaskHandle = nullptr;</code> | Hält das Handle des Hintergrundtasks; begin übergibt die Adresse an xTaskCreate. |
| 23 | <code>  bool held[6][12] = {};</code> | Speichert für 6 mal 12 Matrixkontakte gedrückt oder frei; die leere Initialisierung setzt alle auf false. |
| 24 | <code>  bool shiftPending = false;</code> | Merkt einen Shift-Tipp für das nächste geeignete Zeichen, unabhängig davon, ob Shift noch gehalten wird. |
| 25 | <code>  int repeatRow = -1;</code> | Speichert die Matrixzeile der wiederholten Taste; minus eins deaktiviert die Wiederholung. |
| 26 | <code>  int repeatCol = -1;</code> | Speichert die zugehörige Matrixspalte; auch sie beginnt mit dem inaktiven Wert minus eins. |
| 27 | <code>  uint32_t nextRepeat = 0;</code> | Speichert die nächste fällige Wiederholungszeit als millis-Zeitstempel. |
| 28 | <code>  constexpr Key kFunctionKeys[] = {Key::F1, Key::F2, Key::F3, Key::F4, Key::F5, Key::F6};</code> | Ordnet sechs Arrayindizes den Funktionsereignissen F1 bis F6 zu; translate nutzt die Tabelle für zwei Tastenkombinationen. |
| 29 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Zustand und Tastenmatrizen“; sie führt keine Anweisung aus. |
| 30 | <code>  // Matrix positions are deliberately not arranged as normal text rows.</code> | Warnt davor, die physische Matrix mit der optischen Anordnung der Buchstabenzeilen gleichzusetzen. |
| 31 | <code>  constexpr char kPlain[6][12] = {</code> | Beginnt die unverschobene Zeichenmatrix; null markiert Positionen ohne direktes Textzeichen. |
| 32 | <code>      {0, 0, 0, 0, 0, 0, 0, 0, 0, '-', '[', 0},</code> | Belegt Matrixzeile null mit Minus und linker eckiger Klammer; Bedien- und Funktionstasten werden separat übersetzt. |
| 33 | <code>      {'`', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '='},</code> | Belegt die Ziffernreihe einschließlich Gravis und Gleichheitszeichen gemäß US-Tastenbeschriftung. |
| 34 | <code>      {'e', 'q', 'w', 0, 'r', 't', 'y', 'u', 'i', 'o', 'p', ']'},</code> | Ordnet die obere Buchstabenreihe ihrer tatsächlichen Matrix zu; die Nullposition gehört zur gesondert behandelten Tabtaste. |
| 35 | <code>      {0, 'a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l', ';', '\''},</code> | Ordnet die mittlere Buchstabenreihe einschließlich Semikolon und Apostroph zu; Fn an Spalte null liefert kein Zeichen. |
| 36 | <code>      {0, 'z', 'x', 'c', 'v', 'b', 'n', 'm', ',', '.', '/', 0},</code> | Ordnet die untere Buchstabenreihe mit Komma, Punkt und Schrägstrich zu; Shift und Pfeiltaste bleiben null. |
| 37 | <code>      {0, 0, 0, '\\', ' ', ' ', ' ', 0, 0, 0, 0, 0}};</code> | Belegt Backslash und alle drei Leertastenkontakte, schließt die sechste Zeile und die vollständige Normalzeichentabelle. |
| 38 | <code>  constexpr char kShift[6][12] = {</code> | Beginnt dieselbe Matrix für ein durch Shift verändertes Zeichen. |
| 39 | <code>      {0, 0, 0, 0, 0, 0, 0, 0, 0, '_', '{', 0},</code> | Wandelt Minus und eckige Klammer in Unterstrich und geschweifte Klammer um. |
| 40 | <code>      {'~', '!', '@', '#', '$', '%', '^', '&amp;', '*', '(', ')', '+'},</code> | Ordnet Zifferntasten ihre US-Sonderzeichen und Gravis die Tilde zu. |
| 41 | <code>      {'E', 'Q', 'W', 0, 'R', 'T', 'Y', 'U', 'I', 'O', 'P', '}'},</code> | Ordnet den oberen Buchstaben Großbuchstaben und der rechten eckigen Klammer die geschweifte Klammer zu. |
| 42 | <code>      {0, 'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ':', '"'},</code> | Ordnet den mittleren Buchstaben Großbuchstaben sowie Semikolon und Apostroph Doppelpunkt und Anführungszeichen zu. |
| 43 | <code>      {0, 'Z', 'X', 'C', 'V', 'B', 'N', 'M', '&lt;', '&gt;', '?', 0},</code> | Ordnet den unteren Buchstaben Großbuchstaben und den Satzzeichen kleiner, größer und Fragezeichen zu. |
| 44 | <code>      {0, 0, 0, '&#124;', ' ', ' ', ' ', 0, 0, 0, 0, 0}};</code> | Wandelt Backslash in den senkrechten Strich um; Leertaste bleibt Leerzeichen und schließt die Shifttabelle. |
| 45 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Zustand und Tastenmatrizen“; sie führt keine Anweisung aus. |

### isSpace und spaceHeld: drei Kontakte als eine Taste

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 46 | <code>  bool isSpace(unsigned row, unsigned col)</code> | Deklariert die Prüfung, ob eine Matrixposition zu einem der drei Kontakte der Leertaste gehört. |
| 47 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 46: <code>bool isSpace(unsigned row, unsigned col)</code>. |
| 48 | <code>    return row == 5 &amp;&amp; col &gt;= 4 &amp;&amp; col &lt;= 6;</code> | Akzeptiert ausschließlich Zeile fünf und Spalten vier bis sechs; alle drei Kontakte sollen eine logische Taste ergeben. |
| 49 | <code>  }</code> | Schließt den in Zeile 47 geöffneten Block zu <code>bool isSpace(unsigned row, unsigned col)</code> (zugehörige Deklaration/Bedingung in Zeile 46). |
| 50 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „isSpace und spaceHeld: drei Kontakte als eine Taste“; sie führt keine Anweisung aus. |
| 51 | <code>  bool spaceHeld()</code> | Deklariert die Abfrage, ob irgendein Leertastenkontakt aktuell gehalten ist. |
| 52 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 51: <code>bool spaceHeld()</code>. |
| 53 | <code>    return held[5][4] &#124;&#124; held[5][5] &#124;&#124; held[5][6];</code> | Verknüpft die drei Zustandsbits mit logischem Oder; ein einziger gedrückter Kontakt reicht für true. |
| 54 | <code>  }</code> | Schließt den in Zeile 52 geöffneten Block zu <code>bool spaceHeld()</code> (zugehörige Deklaration/Bedingung in Zeile 51). |
| 55 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „isSpace und spaceHeld: drei Kontakte als eine Taste“; sie führt keine Anweisung aus. |

### resetHeld: Eingabe nach Fehler zurücksetzen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 56 | <code>  void resetHeld()</code> | Deklariert das Zurücksetzen des Eingabezustands, etwa nach einem I²C-Abbruch. |
| 57 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 56: <code>void resetHeld()</code>. |
| 58 | <code>    std::memset(held, 0, sizeof(held));</code> | Löscht alle held-Bytes, damit nach einem Verbindungsfehler keine scheinbar dauerhaft gehaltene Taste bleibt. |
| 59 | <code>    shiftPending = false;</code> | Verwirft eine vorher vorgemerkte Shift-Umschaltung, weil der tatsächliche Tastenzustand nach dem Reset unbekannt ist. |
| 60 | <code>    repeatRow = repeatCol = -1;</code> | Deaktiviert zugleich Zeile und Spalte der Tastenwiederholung. |
| 61 | <code>  }</code> | Schließt den in Zeile 57 geöffneten Block zu <code>void resetHeld()</code> (zugehörige Deklaration/Bedingung in Zeile 56). |
| 62 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „resetHeld: Eingabe nach Fehler zurücksetzen“; sie führt keine Anweisung aus. |

### enqueue: Ereignistransport und Überlauf

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 63 | <code>  bool enqueue(const Event &amp;event)</code> | Deklariert den nicht wartenden Transport eines Ereignisses in die UI-Queue; das Ereignis selbst wird kopiert. |
| 64 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 63: <code>bool enqueue(const Event &amp;event)</code>. |
| 65 | <code>    if (xQueueSend(eventQueue, &amp;event, 0) != pdTRUE)</code> | Versucht die Queueübergabe mit null Wartezeit und prüft auf volle Queue beziehungsweise Fehlschlag. |
| 66 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 65: <code>if (xQueueSend(eventQueue, &amp;event, 0) != pdTRUE)</code>. |
| 67 | <code>      // Cancel the current edit instead of silently corrupting a password.</code> | Begründet die Überlaufstrategie: Eine abgebrochene Eingabe ist erkennbarer als ein still ausgelassenes Passwortzeichen. |
| 68 | <code>      xQueueReset(eventQueue);</code> | Leert die bisherigen Ereignisse, damit wieder Platz für ein definiertes Abbruchereignis besteht. |
| 69 | <code>      const Event cancel{Key::Escape, 0};</code> | Erzeugt ein Escape-Ereignis ohne Textzeichen und mit standardmäßig frischem Tastendruck. |
| 70 | <code>      xQueueSend(eventQueue, &amp;cancel, 0);</code> | Stellt den Abbruch in die frisch geleerte Queue; die Oberfläche wird ihn wie Escape behandeln. |
| 71 | <code>      shiftPending = false;</code> | Löscht den Shift-Merker, damit der abgebrochene Text keine unerwartete Umschaltung auf die nächste Eingabe vererbt. |
| 72 | <code>      repeatRow = repeatCol = -1;</code> | Stoppt die Wiederholung der zuletzt gehaltenen Taste nach dem Queuefehler. |
| 73 | <code>      return false;</code> | Meldet dem Aufrufer den fehlgeschlagenen ursprünglichen Transport, damit keine weiteren Eingabeschritte folgen. |
| 74 | <code>    }</code> | Schließt den in Zeile 66 geöffneten Block zu <code>if (xQueueSend(eventQueue, &amp;event, 0) != pdTRUE)</code> (zugehörige Deklaration/Bedingung in Zeile 65). |
| 75 | <code>    return true;</code> | Meldet die erfolgreiche Übernahme des ursprünglichen Ereignisses in die Queue. |
| 76 | <code>  }</code> | Schließt den in Zeile 64 geöffneten Block zu <code>bool enqueue(const Event &amp;event)</code> (zugehörige Deklaration/Bedingung in Zeile 63). |
| 77 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „enqueue: Ereignistransport und Überlauf“; sie führt keine Anweisung aus. |

### translate: Matrixkontakt in UI-Aktion übersetzen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 78 | <code>  bool translate(unsigned row, unsigned col, Event &amp;event, bool usePendingShift = true)</code> | Übersetzt eine gültige Matrixposition in ein UI-Ereignis; usePendingShift erlaubt Wiederholungen ohne Shift-Merker. |
| 79 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 78: <code>bool translate(unsigned row, unsigned col, Event &amp;event, bool usePendingShift = true)</code>. |
| 80 | <code>    event.character = 0;</code> | Löscht das Textfeld vor der Übersetzung; Bedienereignisse sollen kein vorheriges Zeichen mitschicken. |
| 81 | <code>    if (row == 0 &amp;&amp; col == 0) event.key = Key::Escape;</code> | Ordnet den Matrixkontakt null/null der Escapetaste zu. |
| 82 | <code>    // QMK's physical top row has a reserved position between F1 and F2.</code> | Erklärt die reservierte Matrixposition zwischen F1 und F2, die keine lückenlose Spaltenzählung erlaubt. |
| 83 | <code>    else if (row == 0 &amp;&amp; col == 1) event.key = Key::F1;</code> | Ordnet Zeile null, Spalte eins direkt F1 zu. |
| 84 | <code>    else if (row == 0 &amp;&amp; col &gt;= 3 &amp;&amp; col &lt;= 7) event.key = kFunctionKeys[col - 2];</code> | Ordnet Spalten drei bis sieben den Tabellenindizes eins bis fünf zu, also F2 bis F6; die reservierte Spalte wird übersprungen. |
| 85 | <code>    else if (held[3][0] &amp;&amp; row == 1 &amp;&amp; col &gt;= 1 &amp;&amp; col &lt;= 6) event.key = kFunctionKeys[col - 1];</code> | Erkennt gehaltenes Fn an Position drei/null und übersetzt Ziffern eins bis sechs ebenfalls in F1 bis F6. |
| 86 | <code>    else if (row == 0 &amp;&amp; col == 11) event.key = Key::Enter;</code> | Übersetzt Matrixposition null/elf als Enter. |
| 87 | <code>    else if (row == 2 &amp;&amp; col == 3) event.key = Key::Tab;</code> | Übersetzt Matrixposition zwei/drei als Tab. |
| 88 | <code>    else if (row == 0 &amp;&amp; col == 8)</code> | Beginnt die Sonderbehandlung des Backspacekontakts an null/acht. |
| 89 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 88: <code>else if (row == 0 &amp;&amp; col == 8)</code>. |
| 90 | <code>      // Fn+Backspace is Delete in QMK; it is not a backwards deletion.</code> | Erklärt, dass Fn plus Backspace laut QMK Delete bedeutet und daher keine Rückwärtslöschung auslösen darf. |
| 91 | <code>      if (held[3][0]) return false;</code> | Verwirft die nicht unterstützte Deletekombination, sobald Fn gehalten ist. |
| 92 | <code>      event.key = Key::Backspace;</code> | Erzeugt für Backspace ohne Fn das erwartete Rückwärtslöschereignis. |
| 93 | <code>    }</code> | Schließt den in Zeile 89 geöffneten Block zu <code>else if (row == 0 &amp;&amp; col == 8)</code> (zugehörige Deklaration/Bedingung in Zeile 88). |
| 94 | <code>    else if (row == 4 &amp;&amp; col == 11) event.key = Key::Up;</code> | Übersetzt die Position vier/elf als Pfeil nach oben. |
| 95 | <code>    else if (row == 5 &amp;&amp; col == 8) event.key = Key::Left;</code> | Übersetzt die Position fünf/acht als Pfeil nach links. |
| 96 | <code>    else if (row == 5 &amp;&amp; col == 9) event.key = Key::Down;</code> | Übersetzt die Position fünf/neun als Pfeil nach unten. |
| 97 | <code>    else if (row == 5 &amp;&amp; col == 10) event.key = Key::Right;</code> | Übersetzt die Position fünf/zehn als Pfeil nach rechts. |
| 98 | <code>    else</code> | Leitet alle bislang nicht erkannten Positionen an die Zeichenübersetzung weiter. |
| 99 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 98: <code>else</code>. |
| 100 | <code>      // Other Fn+digits are unsupported function keys; Fn+space controls the light.</code> | Erklärt, weshalb nicht unterstützte Fn-Ziffern und die Hardwarelichtkombination Fn plus Leertaste keinen Text schreiben sollen. |
| 101 | <code>      if (held[3][0] &amp;&amp; (row == 1 &#124;&#124; isSpace(row, col) &#124;&#124;</code> | Prüft bei gehaltenem Fn die Ziffernreihe und Leertastenkontakte auf Kombinationen, die kein Textzeichen liefern sollen. |
| 102 | <code>                        (row == 0 &amp;&amp; col == 9))) return false;</code> | Ergänzt Fn plus Minus als zu unterdrückende Kombination und beendet in diesen Fällen die Übersetzung mit false. |
| 103 | <code>      if (held[5][0] &#124;&#124; held[5][1] &#124;&#124; held[5][2] &#124;&#124; held[5][7]) return false;</code> | Unterdrückt Text bei gehaltenen Kontakten weiterer Modifikatortasten an fünf/null, eins, zwei und sieben. |
| 104 | <code>      const bool shifted = usePendingShift &amp;&amp; shiftPending;</code> | Aktiviert die Shifttabelle nur, wenn der Aufrufer Shift erlaubt und ein Shift-Tipp vorgemerkt ist. |
| 105 | <code>      const char character = shifted ? kShift[row][col] : kPlain[row][col];</code> | Liest je nach Umschaltung das Zeichen aus derselben Zeilen-/Spaltenposition der Shift- oder Normaltabelle. |
| 106 | <code>      if (!character) return false;</code> | Verwirft einen Nulltabelleneintrag; die Matrixposition besitzt keine unterstützte Textaktion. |
| 107 | <code>      event.key = Key::Character;</code> | Kennzeichnet die erfolgreiche Tabellenübersetzung als normales Zeichenereignis. |
| 108 | <code>      event.character = character;</code> | Übernimmt das gefundene einzelne Zeichen in das Ausgabeevent. |
| 109 | <code>    }</code> | Schließt den in Zeile 99 geöffneten Block zu <code>else</code> (zugehörige Deklaration/Bedingung in Zeile 98). |
| 110 | <code>    return true;</code> | Bestätigt die erfolgreiche Übersetzung einer Bedientaste oder eines Textzeichens. |
| 111 | <code>  }</code> | Schließt den in Zeile 79 geöffneten Block zu <code>bool translate(unsigned row, unsigned col, Event &amp;event, bool usePendingShift = true)</code> (zugehörige Deklaration/Bedingung in Zeile 78). |
| 112 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „translate: Matrixkontakt in UI-Aktion übersetzen“; sie führt keine Anweisung aus. |

### repeatable: erlaubte Wiederholungstasten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 113 | <code>  bool repeatable(Key key)</code> | Deklariert, für welche Tastencodes automatische Wiederholung erlaubt ist. |
| 114 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 113: <code>bool repeatable(Key key)</code>. |
| 115 | <code>    return key == Key::Character &#124;&#124; key == Key::Backspace &#124;&#124;</code> | Erlaubt Wiederholung für Textzeichen und Backspace, damit längeres Halten schreiben beziehungsweise löschen kann. |
| 116 | <code>           key == Key::Up &#124;&#124; key == Key::Down &#124;&#124; key == Key::Left &#124;&#124; key == Key::Right;</code> | Erlaubt zusätzlich alle Pfeiltasten; Enter, Escape, Tab und Funktionstasten werden nicht wiederholt. |
| 117 | <code>  }</code> | Schließt den in Zeile 114 geöffneten Block zu <code>bool repeatable(Key key)</code> (zugehörige Deklaration/Bedingung in Zeile 113). |
| 118 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „repeatable: erlaubte Wiederholungstasten“; sie führt keine Anweisung aus. |

### handleMatrixEvent: Drücken, Loslassen, Shift und Wiederholung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 119 | <code>  void handleMatrixEvent(uint8_t raw, uint32_t now)</code> | Verarbeitet ein Byte aus dem Tastatur-FIFO zusammen mit der aktuellen Zeit für Zustandswechsel und Wiederholungsfristen. |
| 120 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 119: <code>void handleMatrixEvent(uint8_t raw, uint32_t now)</code>. |
| 121 | <code>    const unsigned row = (raw &gt;&gt; 4) &amp; 7;</code> | Extrahiert Matrixzeile aus den Bits vier bis sechs; das Druckbit sieben wird durch die Maske sieben entfernt. |
| 122 | <code>    const unsigned col = raw &amp; 15;</code> | Extrahiert die Matrixspalte aus den unteren vier Bits. |
| 123 | <code>    if (row &gt;= 6 &#124;&#124; col &gt;= 12) return;</code> | Verwirft Zeilen ab sechs oder Spalten ab zwölf, bevor ein Arrayzugriff außerhalb der Matrix möglich wäre. |
| 124 | <code>    const bool pressed = (raw &amp; 0x80) != 0;</code> | Liest Bit sieben als Druck-/Loslassinformation des Matrixereignisses. |
| 125 | <code>    if (held[row][col] == pressed) return;</code> | Ignoriert identische Wiederholungen desselben Zustands, damit nur echte Zustandswechsel weiterverarbeitet werden. |
| 126 | <code>    const bool spaceWasHeld = spaceHeld();</code> | Merkt den bisherigen logischen Leertastenzustand vor der Änderung dieses einzelnen Kontakts. |
| 127 | <code>    held[row][col] = pressed;</code> | Übernimmt den neuen Druckzustand in die gehaltene Matrix. |
| 128 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „handleMatrixEvent: Drücken, Loslassen, Shift und Wiederholung“; sie führt keine Anweisung aus. |
| 129 | <code>    if (!pressed)</code> | Trennt Loslassereignisse von neu gedrückten Tasten. |
| 130 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 129: <code>if (!pressed)</code>. |
| 131 | <code>      if (repeatRow == static_cast&lt;int&gt;(row) &amp;&amp; repeatCol == static_cast&lt;int&gt;(col))</code> | Prüft, ob die gerade losgelassene Position die aktuell wiederholte Taste ist. |
| 132 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 131: <code>if (repeatRow == static_cast&lt;int&gt;(row) &amp;&amp; repeatCol == static_cast&lt;int&gt;(col))</code>. |
| 133 | <code>        if (isSpace(row, col) &amp;&amp; spaceHeld())</code> | Erkennt das Loslassen eines Leertastenkontakts, während ein anderer Kontakt derselben physischen Taste weiter gedrückt ist. |
| 134 | <code>        {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 133: <code>if (isSpace(row, col) &amp;&amp; spaceHeld())</code>. |
| 135 | <code>          for (int position = 4; position &lt;= 6; ++position)</code> | Sucht unter den drei Leertastenkontakten eine noch gehaltene Position. |
| 136 | <code>            if (held[5][position]) { repeatCol = position; break; }</code> | Übernimmt den verbleibenden Kontakt als Wiederholungsspalte und beendet die Suche; die Zeile bleibt fünf. |
| 137 | <code>        }</code> | Schließt den in Zeile 134 geöffneten Block zu <code>if (isSpace(row, col) &amp;&amp; spaceHeld())</code> (zugehörige Deklaration/Bedingung in Zeile 133). |
| 138 | <code>        else repeatRow = repeatCol = -1;</code> | Beendet die Wiederholung, falls keine Fortsetzung über einen anderen Leertastenkontakt möglich ist. |
| 139 | <code>      }</code> | Schließt den in Zeile 132 geöffneten Block zu <code>if (repeatRow == static_cast&lt;int&gt;(row) &amp;&amp; repeatCol == static_cast&lt;int&gt;(col))</code> (zugehörige Deklaration/Bedingung in Zeile 131). |
| 140 | <code>      return;</code> | Beendet jedes Loslassereignis ohne UI-Aktion; nur der gehaltene Zustand und die Wiederholung mussten angepasst werden. |
| 141 | <code>    }</code> | Schließt den in Zeile 130 geöffneten Block zu <code>if (!pressed)</code> (zugehörige Deklaration/Bedingung in Zeile 129). |
| 142 | <code>    if ((row == 4 &amp;&amp; col == 0) &#124;&#124; (row == 5 &amp;&amp; col == 11))</code> | Erkennt beide Shiftkontakte, unabhängig davon, welche Shifttaste verwendet wurde. |
| 143 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 142: <code>if ((row == 4 &amp;&amp; col == 0) &#124;&#124; (row == 5 &amp;&amp; col == 11))</code>. |
| 144 | <code>      // Either Shift applies to the next typed character, even after release.</code> | Dokumentiert die einmalige Shiftwirkung auch nach dem Loslassen der Shifttaste. |
| 145 | <code>      shiftPending = true;</code> | Merkt die Umschaltung bis zum nächsten nicht leeren Textzeichen. |
| 146 | <code>      enqueue({Key::Activity, 0});</code> | Meldet den frischen Shiftdruck als Activity, damit der Ruhemodus auch dadurch reagiert. |
| 147 | <code>      return;</code> | Beendet die Verarbeitung von Shift ohne ein Textzeichen oder eine Wiederholung zu erzeugen. |
| 148 | <code>    }</code> | Schließt den in Zeile 143 geöffneten Block zu <code>if ((row == 4 &amp;&amp; col == 0) &#124;&#124; (row == 5 &amp;&amp; col == 11))</code> (zugehörige Deklaration/Bedingung in Zeile 142). |
| 149 | <code>    if (isSpace(row, col) &amp;&amp; spaceWasHeld) return;</code> | Unterdrückt den zweiten oder dritten Leertastenkontakt, wenn die logische Leertaste bereits gehalten war. |
| 150 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „handleMatrixEvent: Drücken, Loslassen, Shift und Wiederholung“; sie führt keine Anweisung aus. |
| 151 | <code>    Event event{};</code> | Erstellt ein vollständig initialisiertes Zielereignis für die Übersetzung. |
| 152 | <code>    if (!translate(row, col, event))</code> | Prüft, ob die frisch gedrückte Position eine unterstützte Aktion oder ein Zeichen ergibt. |
| 153 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 152: <code>if (!translate(row, col, event))</code>. |
| 154 | <code>      enqueue({Key::Activity, 0});</code> | Meldet auch eine nicht übersetzbare Taste als physische Aktivität, beispielsweise Fn ohne eigene UI-Aktion. |
| 155 | <code>      return;</code> | Beendet die Verarbeitung ohne Text, weil translate für diese Kombination false geliefert hat. |
| 156 | <code>    }</code> | Schließt den in Zeile 153 geöffneten Block zu <code>if (!translate(row, col, event))</code> (zugehörige Deklaration/Bedingung in Zeile 152). |
| 157 | <code>    if (!enqueue(event)) return;</code> | Stoppt bei Queueüberlauf sofort; die Fehlerbehandlung hat bereits Escape und Zustandsreset ausgelöst. |
| 158 | <code>    if (event.key == Key::Character &amp;&amp; event.character != ' ')</code> | Prüft, ob ein nicht leeres Textzeichen erfolgreich an die Oberfläche übergeben wurde. |
| 159 | <code>      shiftPending = false;</code> | Verbraucht nur dann den Shift-Merker; Leerzeichen und Bedienaktionen lassen ihn bestehen. |
| 160 | <code>    if (repeatable(event.key))</code> | Prüft, ob für das neue erfolgreiche Ereignis Tastenwiederholung vorgesehen ist. |
| 161 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 160: <code>if (repeatable(event.key))</code>. |
| 162 | <code>      repeatRow = row;</code> | Merkt die wiederholbare Taste mit ihrer Matrixzeile. |
| 163 | <code>      repeatCol = col;</code> | Ergänzt die Matrixspalte, um die Taste später erneut unter Berücksichtigung der Modifikatoren zu übersetzen. |
| 164 | <code>      nextRepeat = now + kRepeatDelayMs;</code> | Plant die erste Wiederholung 500 ms nach dem frischen Druck. |
| 165 | <code>    }</code> | Schließt den in Zeile 161 geöffneten Block zu <code>if (repeatable(event.key))</code> (zugehörige Deklaration/Bedingung in Zeile 160). |
| 166 | <code>    else repeatRow = repeatCol = -1;</code> | Deaktiviert eine vorherige Wiederholung, wenn die neue Taste selbst nicht wiederholt werden darf. |
| 167 | <code>  }</code> | Schließt den in Zeile 120 geöffneten Block zu <code>void handleMatrixEvent(uint8_t raw, uint32_t now)</code> (zugehörige Deklaration/Bedingung in Zeile 119). |
| 168 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „handleMatrixEvent: Drücken, Loslassen, Shift und Wiederholung“; sie führt keine Anweisung aus. |

### repeatKey: fällige Wiederholungen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 169 | <code>  void repeatKey(uint32_t now)</code> | Prüft und erzeugt bei Bedarf die nächste automatische Wiederholung. |
| 170 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 169: <code>void repeatKey(uint32_t now)</code>. |
| 171 | <code>    if (repeatRow &lt; 0 &#124;&#124; static_cast&lt;int32_t&gt;(now - nextRepeat) &lt; 0) return;</code> | Kehrt bei inaktiver Wiederholung oder noch nicht erreichter Frist zurück; die vorzeichenbehaftete Differenz verträgt millis-Überlauf bei kurzen Fristen. |
| 172 | <code>    Event event{};</code> | Initialisiert ein neues Ereignis für den Wiederholungsversuch. |
| 173 | <code>    // Repeats neither use nor consume a Shift waiting for the next key press.</code> | Dokumentiert, dass Wiederholungen einen neu vorgemerkten Shift-Tipp weder benutzen noch verbrauchen. |
| 174 | <code>    if (translate(repeatRow, repeatCol, event, false) &amp;&amp; repeatable(event.key))</code> | Übersetzt die gemerkte Position mit ausgeschalteter Shiftvormerkung und prüft erneut, ob sie noch wiederholbar ist. |
| 175 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 174: <code>if (translate(repeatRow, repeatCol, event, false) &amp;&amp; repeatable(event.key))</code>. |
| 176 | <code>      event.repeated = true;</code> | Markiert das Ereignis ausdrücklich als Wiederholung, damit die Oberfläche es beim Aufwecken oder Füttern abweisen kann. |
| 177 | <code>      enqueue(event);</code> | Übergibt das Wiederholungsereignis an die Queue; enqueue übernimmt bei Überlauf die Abbruchbehandlung. |
| 178 | <code>    }</code> | Schließt den in Zeile 175 geöffneten Block zu <code>if (translate(repeatRow, repeatCol, event, false) &amp;&amp; repeatable(event.key))</code> (zugehörige Deklaration/Bedingung in Zeile 174). |
| 179 | <code>    else repeatRow = repeatCol = -1;</code> | Deaktiviert Wiederholung, wenn beispielsweise ein inzwischen gehaltener Modifikator die Übersetzung ungültig macht. |
| 180 | <code>    nextRepeat = now + kRepeatIntervalMs;</code> | Plant die folgende Wiederholung 90 ms nach diesem Versuch; es werden keine verpassten Ereignisse aufgestaut. |
| 181 | <code>  }</code> | Schließt den in Zeile 170 geöffneten Block zu <code>void repeatKey(uint32_t now)</code> (zugehörige Deklaration/Bedingung in Zeile 169). |
| 182 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „repeatKey: fällige Wiederholungen“; sie führt keine Anweisung aus. |

### readRegister: I²C-Einbytezugriff

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 183 | <code>  bool readRegister(uint8_t reg, uint8_t &amp;value)</code> | Liest genau ein Byte eines Keyboardregisters; reg ist Eingabe und value wird nur nach erfolgreichem Lesen geschrieben. |
| 184 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 183: <code>bool readRegister(uint8_t reg, uint8_t &amp;value)</code>. |
| 185 | <code>    Wire.beginTransmission(kAddress);</code> | Beginnt die I²C-Schreibphase an der Tastaturadresse, um das gewünschte Register auszuwählen. |
| 186 | <code>    Wire.write(reg);</code> | Schreibt die Registernummer in die laufende Übertragung. |
| 187 | <code>    if (Wire.endTransmission(false) != 0) return false;</code> | Beendet die Schreibphase ohne STOP für den anschließenden Repeated Start und meldet jeden I²C-Fehler als false. |
| 188 | <code>    if (Wire.requestFrom(kAddress, size_t(1), true) != 1) return false;</code> | Fordert genau ein Byte an und beendet mit STOP; null oder eine andere Byteanzahl gilt als Lesefehler. |
| 189 | <code>    value = static_cast&lt;uint8_t&gt;(Wire.read());</code> | Übernimmt das gelesene Byte in die Referenz und normalisiert den Rückgabewert auf acht Bits. |
| 190 | <code>    return true;</code> | Meldet, dass Registerauswahl und Einbyte-Lesen erfolgreich waren. |
| 191 | <code>  }</code> | Schließt den in Zeile 184 geöffneten Block zu <code>bool readRegister(uint8_t reg, uint8_t &amp;value)</code> (zugehörige Deklaration/Bedingung in Zeile 183). |
| 192 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „readRegister: I²C-Einbytezugriff“; sie führt keine Anweisung aus. |

### keyboardTask: Erkennung und FIFO-Abfrage

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 193 | <code>  void keyboardTask(void *)</code> | Definiert den FreeRTOS-Task; der hier unbenutzte void-Zeiger erfüllt die Taskfunktionssignatur. |
| 194 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 193: <code>void keyboardTask(void *)</code>. |
| 195 | <code>    bool connected = false;</code> | Beginnt ohne bestätigte Tastaturverbindung, damit zuerst die Gerätekennung geprüft wird. |
| 196 | <code>    for (;;)</code> | Startet die dauerhafte Taskschleife; sie endet regulär nicht. |
| 197 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 196: <code>for (;;)</code>. |
| 198 | <code>      if (!connected)</code> | Prüft, ob vor dem nächsten FIFO-Zugriff eine Geräteerkennung nötig ist. |
| 199 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 198: <code>if (!connected)</code>. |
| 200 | <code>        uint8_t id = 0;</code> | Legt ein Nullbyte als Ziel für das ID-Register an. |
| 201 | <code>        connected = readRegister(0x00, id) &amp;&amp; id == 0x6b;</code> | Erkennt das erwartete Gerät nur, wenn Register null lesbar ist und die Kennung 0x6B enthält. |
| 202 | <code>        resetHeld();</code> | Löscht alte gehaltene Tasten nach jedem Erkennungsversuch, weil nach einer Unterbrechung Loslassereignisse fehlen können. |
| 203 | <code>        if (!connected)</code> | Prüft auf fehlgeschlagene Erkennung oder falsche Gerätekennung. |
| 204 | <code>        {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 203: <code>if (!connected)</code>. |
| 205 | <code>          vTaskDelay(pdMS_TO_TICKS(1000));</code> | Gibt dem Scheduler für eine Sekunde den Task frei, bevor erneut nach dem Gerät gesucht wird. |
| 206 | <code>          continue;</code> | Springt zum nächsten Erkennungsversuch und verhindert FIFO-Lesen ohne bestätigtes Gerät. |
| 207 | <code>        }</code> | Schließt den in Zeile 204 geöffneten Block zu <code>if (!connected)</code> (zugehörige Deklaration/Bedingung in Zeile 203). |
| 208 | <code>      }</code> | Schließt den in Zeile 199 geöffneten Block zu <code>if (!connected)</code> (zugehörige Deklaration/Bedingung in Zeile 198). |
| 209 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „keyboardTask: Erkennung und FIFO-Abfrage“; sie führt keine Anweisung aus. |
| 210 | <code>      uint8_t count = 0;</code> | Initialisiert das Ziel für die Anzahl wartender FIFO-Ereignisse. |
| 211 | <code>      if (!readRegister(0x01, count) &#124;&#124; count &gt; 31)</code> | Liest Register eins und verwirft nicht lesbare oder unplausible Ereigniszahlen über 31. |
| 212 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 211: <code>if (!readRegister(0x01, count) &#124;&#124; count &gt; 31)</code>. |
| 213 | <code>        connected = false;</code> | Markiert die Verbindung nach dem Zählerfehler als unbestätigt. |
| 214 | <code>        resetHeld();</code> | Löscht gehaltene Tasten, Shift und Wiederholung nach dem Zählerfehler. |
| 215 | <code>        continue;</code> | Startet die nächste Schleifenrunde mit erneuter Geräteerkennung. |
| 216 | <code>      }</code> | Schließt den in Zeile 212 geöffneten Block zu <code>if (!readRegister(0x01, count) &#124;&#124; count &gt; 31)</code> (zugehörige Deklaration/Bedingung in Zeile 211). |
| 217 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „keyboardTask: Erkennung und FIFO-Abfrage“; sie führt keine Anweisung aus. |
| 218 | <code>      // Read precisely COUNT events. 0x00 is a valid Escape release.</code> | Erklärt, warum die Anzahl und nicht ein Nullbyte das Ende bestimmt: null ist ein gültiges Escape-Loslassereignis. |
| 219 | <code>      for (uint8_t index = 0; index &lt; count; ++index)</code> | Entnimmt exakt die zuvor gemeldete Ereignisanzahl aus dem FIFO. |
| 220 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 219: <code>for (uint8_t index = 0; index &lt; count; ++index)</code>. |
| 221 | <code>        uint8_t raw = 0;</code> | Initialisiert das Zielbyte für das nächste Matrixereignis. |
| 222 | <code>        if (!readRegister(0x02, raw))</code> | Versucht das nächste Ereignis aus Register zwei zu lesen. |
| 223 | <code>        {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 222: <code>if (!readRegister(0x02, raw))</code>. |
| 224 | <code>          connected = false;</code> | Markiert nach Lesefehler die Verbindung für eine erneute Geräteerkennung als getrennt. |
| 225 | <code>          resetHeld();</code> | Verhindert hängende Tastenzustände und Wiederholungen nach dem FIFO-Lesefehler. |
| 226 | <code>          break;</code> | Bricht die restliche Ereignisleseschleife ab; die äußere Taskschleife läuft weiter. |
| 227 | <code>        }</code> | Schließt den in Zeile 223 geöffneten Block zu <code>if (!readRegister(0x02, raw))</code> (zugehörige Deklaration/Bedingung in Zeile 222). |
| 228 | <code>        handleMatrixEvent(raw, millis());</code> | Verarbeitet das erfolgreich gelesene Matrixbyte mit einem frischen millis-Zeitstempel. |
| 229 | <code>      }</code> | Schließt den in Zeile 220 geöffneten Block zu <code>for (uint8_t index = 0; index &lt; count; ++index)</code> (zugehörige Deklaration/Bedingung in Zeile 219). |
| 230 | <code>      if (connected) repeatKey(millis());</code> | Führt automatische Wiederholung nur aus, wenn während des FIFO-Lesens kein Verbindungsfehler auftrat. |
| 231 | <code>      vTaskDelay(pdMS_TO_TICKS(5));</code> | Pausiert den Task fünf Millisekunden zwischen den Abfragezyklen, um andere Aufgaben laufen zu lassen. |
| 232 | <code>    }</code> | Schließt den in Zeile 197 geöffneten Block zu <code>for (;;)</code> (zugehörige Deklaration/Bedingung in Zeile 196). |
| 233 | <code>  }</code> | Schließt den in Zeile 194 geöffneten Block zu <code>void keyboardTask(void *)</code> (zugehörige Deklaration/Bedingung in Zeile 193). |
| 234 | <code>}</code> | Schließt den in Zeile 12 geöffneten Block zu <code>namespace</code> (zugehörige Deklaration/Bedingung in Zeile 11). |
| 235 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „keyboardTask: Erkennung und FIFO-Abfrage“; sie führt keine Anweisung aus. |

### begin: Ressourcen anlegen und Fehler aufräumen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 236 | <code>bool chat_keyboard::begin()</code> | Implementiert die öffentliche Initialisierung von I²C, Ereignisqueue und Tastaturtask. |
| 237 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 236: <code>bool chat_keyboard::begin()</code>. |
| 238 | <code>  if (eventQueue != nullptr) return true;</code> | Behandelt einen bereits vorhandenen Queuezustand als erfolgreiche Initialisierung und verhindert einen zweiten Task. |
| 239 | <code>  if (!Wire.begin(kSda, kScl, 100000)) return false;</code> | Startet Wire mit den zwei bestätigten Pins bei 100 kHz und beendet begin bei Businitialisierungsfehler. |
| 240 | <code>  Wire.setTimeOut(20);</code> | Begrenzt einen einzelnen Wire-Zugriff auf 20 ms, damit ein defekter Bus nicht beliebig lange blockiert. |
| 241 | <code>  eventQueue = xQueueCreate(128, sizeof(Event));</code> | Legt Platz für 128 Kopien des kleinen Event-Datentyps an; dieser Puffer überbrückt langsame Displaytransfers. |
| 242 | <code>  if (eventQueue == nullptr)</code> | Prüft, ob die Speicherallokation der Ereignisqueue gescheitert ist. |
| 243 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 242: <code>if (eventQueue == nullptr)</code>. |
| 244 | <code>    Wire.end();</code> | Gibt den bereits gestarteten I²C-Bus bei Queuefehler wieder frei. |
| 245 | <code>    return false;</code> | Meldet fehlgeschlagene Initialisierung ohne Taskanlage. |
| 246 | <code>  }</code> | Schließt den in Zeile 243 geöffneten Block zu <code>if (eventQueue == nullptr)</code> (zugehörige Deklaration/Bedingung in Zeile 242). |
| 247 | <code>  if (xTaskCreate(keyboardTask, "chat_keyboard", 4096, nullptr, 2,</code> | Beginnt die Taskanlage mit Taskfunktion, Anzeigename, 4096 Byte Stack, keinem Argument und Priorität zwei. |
| 248 | <code>                  &amp;keyboardTaskHandle) != pdPASS)</code> | Speichert das Taskhandle und vergleicht das Ergebnis der Anlage mit pdPASS. |
| 249 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 248: <code>&amp;keyboardTaskHandle) != pdPASS)</code>. |
| 250 | <code>    vQueueDelete(eventQueue);</code> | Gibt die zuvor angelegte Queue bei Taskanlagefehler frei. |
| 251 | <code>    eventQueue = nullptr;</code> | Setzt das Handle auf nullptr zurück, damit spätere Aufrufe nicht irrtümlich Erfolg melden und read nichts liest. |
| 252 | <code>    Wire.end();</code> | Beendet auch Wire nach dem Taskanlagefehler. |
| 253 | <code>    return false;</code> | Meldet den fehlgeschlagenen Start an den Aufrufer. |
| 254 | <code>  }</code> | Schließt den in Zeile 249 geöffneten Block zu <code>&amp;keyboardTaskHandle) != pdPASS)</code> (zugehörige Deklaration/Bedingung in Zeile 248). |
| 255 | <code>  return true;</code> | Bestätigt eine vorhandene Queue und einen erfolgreich gestarteten Task. |
| 256 | <code>}</code> | Schließt den in Zeile 237 geöffneten Block zu <code>bool chat_keyboard::begin()</code> (zugehörige Deklaration/Bedingung in Zeile 236). |
| 257 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „begin: Ressourcen anlegen und Fehler aufräumen“; sie führt keine Anweisung aus. |

### read: Ereignis ohne Warten entnehmen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 258 | <code>bool chat_keyboard::read(Event &amp;event)</code> | Implementiert das nicht wartende Lesen eines Ereignisses durch den UI-Task. |
| 259 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 258: <code>bool chat_keyboard::read(Event &amp;event)</code>. |
| 260 | <code>  return eventQueue != nullptr &amp;&amp; xQueueReceive(eventQueue, &amp;event, 0) == pdTRUE;</code> | Liefert nur true, wenn die Queue existiert und sofort ein Ereignis entnommen wurde; bei leerer Queue wartet read nicht. |
| 261 | <code>}</code> | Schließt den in Zeile 259 geöffneten Block zu <code>bool chat_keyboard::read(Event &amp;event)</code> (zugehörige Deklaration/Bedingung in Zeile 258). |

## Datei: src/chat_wifi.cpp

Quelle: [src/chat_wifi.cpp](../../src/chat_wifi.cpp) · **398 Zeilen** · SHA-256 (LF-normalisiert): `6ce3f7ae0a7306f0a4fecbce67befb0f5a14b27da829f8fec72fa0990aedda53`


### Abhängigkeiten, Speicherformat und Modulzustand

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#include "chat_wifi.h"</code> | Bindet State, Network und die Deklarationen der öffentlichen WLAN-Funktionen ein. |
| 2 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Speicherformat und Modulzustand“; sie führt keine Anweisung aus. |
| 3 | <code>#include &lt;Preferences.h&gt;</code> | Liefert Preferences zum Laden und Speichern eines gemeinsamen NVS-Zugangsdatenblobs. |
| 4 | <code>#include &lt;WiFi.h&gt;</code> | Liefert die Arduino-WLAN-Schnittstelle für Station, Scan, Status und Anmeldung. |
| 5 | <code>#include &lt;esp_wifi.h&gt;</code> | Liefert den direkten Treiberaufruf esp_wifi_scan_stop zum Abbruch einer überlangen Suche. |
| 6 | <code>#include &lt;esp_heap_caps.h&gt;</code> | Liefert die Heapdiagnose des größten freien Blocks, um Scanfehler mit Speicherknappheit untersuchen zu können. |
| 7 | <code>#include &lt;atomic&gt;</code> | Liefert atomare Variablen für den Datenaustausch zwischen WLAN-Ereigniscallback und UI-Task. |
| 8 | <code>#include &lt;cstring&gt;</code> | Liefert strlen und memchr für Stringlängen- und Abschlusszeichenprüfung geladener Zugangsdaten. |
| 9 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Speicherformat und Modulzustand“; sie führt keine Anweisung aus. |
| 10 | <code>namespace</code> | Beginnt den privaten Namensraum für Modulzustand und Hilfsfunktionen. |
| 11 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 10: <code>namespace</code>. |
| 12 | <code>  constexpr size_t kMaxNetworks = 20;</code> | Begrenzt die im RAM und auf der Auswahlliste behaltenen Netze auf zwanzig. |
| 13 | <code>  constexpr uint32_t kTimeoutMs = 20000;</code> | Setzt die maximale logische Dauer einer Suche oder Anmeldung auf 20000 ms; geprüft wird sie in update. |
| 14 | <code>  constexpr uint32_t kCredentialsMagic = 0x57494631;</code> | Markiert das erwartete Format des Credentials-Blobs mit einer festen Kennzahl. |
| 15 | <code>  constexpr char kPreferencesNamespace[] = "chat-wifi";</code> | Legt den NVS-Namensraum für WLAN-Zugangsdaten auf chat-wifi fest. |
| 16 | <code>  constexpr char kCredentialsKey[] = "credentials";</code> | Legt darin den gemeinsamen Schlüssel credentials für SSID und Passwort fest. |
| 17 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Speicherformat und Modulzustand“; sie führt keine Anweisung aus. |
| 18 | <code>  // One NVS blob keeps SSID and password together when a write is interrupted.</code> | Erklärt, warum beide Zugangsdaten in einem Blob liegen: Ein unterbrochener Schreibvorgang soll sie nicht getrennt aktualisieren. |
| 19 | <code>  struct Credentials</code> | Definiert das feste Speicherformat dieses Zugangsdatenblobs. |
| 20 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 19: <code>struct Credentials</code>. |
| 21 | <code>    uint32_t magic;</code> | Speichert die Formatkennung, damit zufällige oder anders aufgebaute Daten nicht als Zugangsdaten gelten. |
| 22 | <code>    char ssid[33];</code> | Reserviert 32 Nutzbytes SSID und ein zusätzliches Nullabschlussbyte. |
| 23 | <code>    char password[65];</code> | Reserviert bis zu 64 Passwortbytes und ein zusätzliches Nullabschlussbyte. |
| 24 | <code>  };</code> | Schließt den in Zeile 20 geöffneten Block zu <code>struct Credentials</code> (zugehörige Deklaration/Bedingung in Zeile 19). Das Semikolon beendet die Typdeklaration. |
| 25 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Speicherformat und Modulzustand“; sie führt keine Anweisung aus. |
| 26 | <code>  chat_wifi::State currentState = chat_wifi::State::Error;</code> | Beginnt im Fehlerzustand; begin ersetzt ihn nach erfolgreicher Hardwareinitialisierung durch Suche oder Verbindungsaufbau. |
| 27 | <code>  String statusMessage;</code> | Hält die aktuelle lesbare Meldung, die die Oberfläche zusätzlich zum Zustand abfragen kann. |
| 28 | <code>  String scanNotice;</code> | Merkt einen besonderen Hinweis für die spätere Auswahlansicht, etwa den fehlgeschlagenen automatischen Verbindungsversuch. |
| 29 | <code>  chat_wifi::Network networks[kMaxNetworks];</code> | Reserviert das feste Array für höchstens zwanzig gesammelte Netzwerke. |
| 30 | <code>  const chat_wifi::Network emptyNetwork{"", 0, false, false};</code> | Legt einen leeren, nicht unterstützten Ersatzdatensatz an, den network bei ungültigem Index zurückgibt. |
| 31 | <code>  size_t networksCount = 0;</code> | Speichert, wie viele Arraypositionen tatsächlich gültige Netzwerke enthalten. |
| 32 | <code>  uint32_t operationStarted = 0;</code> | Merkt den Beginn der laufenden Funkoperation als Grundlage für deren Zeitgrenze. |
| 33 | <code>  String savedSsid;</code> | Hält die letzte erfolgreich verwendete SSID für spätere automatische Wiederverbindungen. |
| 34 | <code>  String savedPassword;</code> | Hält das dazugehörige Passwort im RAM; dieser String wird weder ins Display noch in die Diagnose geschrieben. |
| 35 | <code>  String pendingSsid;</code> | Hält die SSID des gerade angefragten Verbindungsversuchs. |
| 36 | <code>  String pendingPassword;</code> | Hält dessen Passwort bis zur erfolgreichen Anmeldung oder bis zum Abbruch. |
| 37 | <code>  bool automaticAttempt = false;</code> | Unterscheidet automatisches Wiederverbinden von einer ausdrücklichen Netzwerkauswahl, um Fehler unterschiedlich zu behandeln. |
| 38 | <code>  bool credentialsStored = false;</code> | Merkt, ob die aktuell als gespeichert betrachteten RAM-Zugangsdaten auch dauerhaft gesichert sind; vermeidet unnötige Schreibvorgänge. |
| 39 | <code>  std::atomic&lt;int&gt; scanEventStatus{-1};</code> | Hält atomar den echten Scanabschlussstatus; minus eins bedeutet noch kein veröffentlichter Abschluss, null Erfolg. |
| 40 | <code>  std::atomic&lt;unsigned&gt; scanEventCount{0};</code> | Hält atomar die vom Treiberevent gemeldete Anzahl Access Points für eine Plausibilitätskontrolle. |
| 41 | <code>  bool scanSoftTimeoutReported = false;</code> | Verhindert, dass der vorzeitige Core-Softtimeout in jeder update-Runde erneut protokolliert wird. |
| 42 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Speicherformat und Modulzustand“; sie führt keine Anweisung aus. |

### validSsid: unveränderte vollständige Namen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 43 | <code>  bool validSsid(const String &amp;value)</code> | Prüft, ob ein String als vollständige, nicht leere SSID verarbeitet werden kann. |
| 44 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 43: <code>bool validSsid(const String &amp;value)</code>. |
| 45 | <code>    return value.length() &gt; 0 &amp;&amp; value.length() &lt;= 32 &amp;&amp;</code> | Erlaubt nur SSIDs mit einem bis 32 Bytes; es werden Bytes und keine Unicode-Zeichen gezählt. |
| 46 | <code>           std::strlen(value.c_str()) == value.length();</code> | Verlangt, dass die C-Stringlänge der Stringlänge entspricht; eingebettete Nullbytes würden sonst die spätere Anmeldung abschneiden. |
| 47 | <code>  }</code> | Schließt den in Zeile 44 geöffneten Block zu <code>bool validSsid(const String &amp;value)</code> (zugehörige Deklaration/Bedingung in Zeile 43). |
| 48 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „validSsid: unveränderte vollständige Namen“; sie führt keine Anweisung aus. |

### validPassword: unterstützte Passwortformate

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 49 | <code>  bool validPassword(const String &amp;value)</code> | Prüft das unterstützte Passwortformat, unabhängig davon, ob das Zielnetz offen oder geschützt ist. |
| 50 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 49: <code>bool validPassword(const String &amp;value)</code>. |
| 51 | <code>    // An empty password is valid only for an open network.</code> | Erläutert den Sonderfall leeres Passwort; die Beziehung zu einem offenen Netz prüft connect anschließend. |
| 52 | <code>    if (value.length() == 0)</code> | Erkennt den leeren Passwortstring als besonderen zulässigen Formfall. |
| 53 | <code>      return true;</code> | Bestätigt diesen Formfall, damit offene Netze ohne Passwort verbunden werden können. |
| 54 | <code>    if (value.length() &lt; 8 &#124;&#124; value.length() &gt; 64)</code> | Verwirft nicht leere Passwörter unter acht oder über 64 Bytes. |
| 55 | <code>      return false;</code> | Meldet die unzulässige Passwortlänge an den aufrufenden Lade- oder Verbindungspfad. |
| 56 | <code>    for (size_t i = 0; i &lt; value.length(); ++i)</code> | Prüft jedes Byte, nachdem die Grundlänge akzeptiert wurde. |
| 57 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 56: <code>for (size_t i = 0; i &lt; value.length(); ++i)</code>. |
| 58 | <code>      const unsigned char c = static_cast&lt;unsigned char&gt;(value[i]);</code> | Wandelt das Byte in einen vorzeichenlosen Wert um, damit Zeichenbereichsvergleiche bei Bytes über 127 eindeutig sind. |
| 59 | <code>      if (value.length() == 64)</code> | Unterscheidet den 64-Byte-Sonderfall einer hexadezimal dargestellten PSK von einer kürzeren Passphrase. |
| 60 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 59: <code>if (value.length() == 64)</code>. |
| 61 | <code>        if (!((c &gt;= '0' &amp;&amp; c &lt;= '9') &#124;&#124; (c &gt;= 'a' &amp;&amp; c &lt;= 'f') &#124;&#124;</code> | Erlaubt in einer 64-stelligen PSK zunächst Ziffern sowie kleine Hexbuchstaben a bis f. |
| 62 | <code>              (c &gt;= 'A' &amp;&amp; c &lt;= 'F')))</code> | Ergänzt große Hexbuchstaben A bis F und schließt die Negation der zulässigen Zeichengruppen. |
| 63 | <code>          return false;</code> | Verwirft eine 64-Byte-Eingabe mit irgendeinem Nichthexzeichen. |
| 64 | <code>      }</code> | Schließt den in Zeile 60 geöffneten Block zu <code>if (value.length() == 64)</code> (zugehörige Deklaration/Bedingung in Zeile 59). |
| 65 | <code>      else if (c &lt; 32 &#124;&#124; c &gt; 126)</code> | Prüft kürzere Passphrasen auf druckbares ASCII von Leerzeichen bis Tilde. |
| 66 | <code>        return false;</code> | Verwirft Steuerbytes oder Nicht-ASCII-Bytes in solchen Passphrasen. |
| 67 | <code>    }</code> | Schließt den in Zeile 57 geöffneten Block zu <code>for (size_t i = 0; i &lt; value.length(); ++i)</code> (zugehörige Deklaration/Bedingung in Zeile 56). |
| 68 | <code>    return true;</code> | Bestätigt das Passwortformat, nachdem jedes Byte zulässig war. |
| 69 | <code>  }</code> | Schließt den in Zeile 50 geöffneten Block zu <code>bool validPassword(const String &amp;value)</code> (zugehörige Deklaration/Bedingung in Zeile 49). |
| 70 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „validPassword: unterstützte Passwortformate“; sie führt keine Anweisung aus. |

### loadCredentials: gespeicherten Stand prüfen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 71 | <code>  void loadCredentials()</code> | Lädt ausschließlich einen vollständig plausiblen dauerhaften Zugangsdatenstand in die RAM-Variablen. |
| 72 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 71: <code>void loadCredentials()</code>. |
| 73 | <code>    savedSsid = "";</code> | Beginnt ohne gespeicherte SSID, damit ein Lesefehler nicht einen alten Wert weiterverwendet. |
| 74 | <code>    savedPassword = "";</code> | Löscht entsprechend das gespeicherte RAM-Passwort vor dem Laden. |
| 75 | <code>    credentialsStored = false;</code> | Markiert den Speicherstand zunächst als nicht vorhanden beziehungsweise noch nicht geprüft. |
| 76 | <code>    Preferences preferences;</code> | Erzeugt ein lokales Preferences-Objekt für diesen Lesezugriff. |
| 77 | <code>    if (!preferences.begin(kPreferencesNamespace, true))</code> | Öffnet chat-wifi ausschließlich lesend; true verlangt hier keinen Schreibzugriff. |
| 78 | <code>      return;</code> | Verlässt das Laden bei nicht verfügbarem Namensraum; begin wird anschließend eine Netzwerksuche wählen. |
| 79 | <code>    Credentials credentials{};</code> | Initialisiert den gesamten Zielblob auf null, bevor Rohbytes geladen werden. |
| 80 | <code>    const bool loaded = preferences.getBytesLength(kCredentialsKey) == sizeof(credentials) &amp;&amp;</code> | Verlangt zuerst die exakte Blobgröße des aktuellen Credentials-Formats. |
| 81 | <code>                        preferences.getBytes(kCredentialsKey, &amp;credentials, sizeof(credentials)) == sizeof(credentials);</code> | Liest nur bei passender Größe und verlangt die vollständige Rückgabe aller Bytes; das logische Und verhindert den falschen Lesezugriff. |
| 82 | <code>    preferences.end();</code> | Schließt den NVS-Zugriff nach dem Einleseversuch unabhängig von dessen Ergebnis. |
| 83 | <code>    if (!loaded &#124;&#124; credentials.magic != kCredentialsMagic &#124;&#124;</code> | Verwirft unvollständiges Laden oder eine unbekannte Formatkennung. |
| 84 | <code>        std::memchr(credentials.ssid, '\0', sizeof(credentials.ssid)) == nullptr &#124;&#124;</code> | Prüft zusätzlich, dass im fest begrenzten SSID-Feld überhaupt ein Nullabschluss vorhanden ist. |
| 85 | <code>        std::memchr(credentials.password, '\0', sizeof(credentials.password)) == nullptr)</code> | Prüft denselben Nullabschluss im Passwortfeld; so können spätere C-Stringaufrufe den Blob nicht überlesen. |
| 86 | <code>      return;</code> | Verlässt die Funktion ohne Zugangsdatenübernahme, sobald eine dieser Sicherheitsprüfungen fehlschlägt. |
| 87 | <code>    if (validSsid(credentials.ssid) &amp;&amp; validPassword(credentials.password))</code> | Lässt die geladenen, jetzt sicher abgeschlossenen Strings noch durch die normale SSID- und Passwortformatprüfung laufen. |
| 88 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 87: <code>if (validSsid(credentials.ssid) &amp;&amp; validPassword(credentials.password))</code>. |
| 89 | <code>      savedSsid = credentials.ssid;</code> | Übernimmt nur nach vollständiger Prüfung die SSID in den wiederverwendbaren RAM-Stand. |
| 90 | <code>      savedPassword = credentials.password;</code> | Übernimmt das zugehörige Passwort desselben Blobs. |
| 91 | <code>      credentialsStored = true;</code> | Markiert diesen gemeinsamen RAM-Stand als bereits dauerhaft gespeichert. |
| 92 | <code>    }</code> | Schließt den in Zeile 88 geöffneten Block zu <code>if (validSsid(credentials.ssid) &amp;&amp; validPassword(credentials.password))</code> (zugehörige Deklaration/Bedingung in Zeile 87). |
| 93 | <code>  }</code> | Schließt den in Zeile 72 geöffneten Block zu <code>void loadCredentials()</code> (zugehörige Deklaration/Bedingung in Zeile 71). |
| 94 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „loadCredentials: gespeicherten Stand prüfen“; sie führt keine Anweisung aus. |

### saveCredentials: erst bewährte Zugangsdaten sichern

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 95 | <code>  bool saveCredentials()</code> | Speichert die gerade erfolgreich erprobten pending-Zugangsdaten oder erkennt eine unveränderte vorhandene Sicherung. |
| 96 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 95: <code>bool saveCredentials()</code>. |
| 97 | <code>    if (credentialsStored &amp;&amp; pendingSsid == savedSsid &amp;&amp; pendingPassword == savedPassword)</code> | Prüft, ob der NVS-Stand bereits genau dieselbe SSID und dasselbe Passwort enthält. |
| 98 | <code>      return true;</code> | Bestätigt diesen unveränderten Stand ohne erneutes Flashschreiben. |
| 99 | <code>    Credentials credentials{};</code> | Erstellt einen vollständig nullinitialisierten Blob, damit ungenutzte Zeichenfelder und eventuelle Restbytes definiert sind. |
| 100 | <code>    credentials.magic = kCredentialsMagic;</code> | Schreibt die erwartete Formatkennung in den neuen Blob. |
| 101 | <code>    pendingSsid.toCharArray(credentials.ssid, sizeof(credentials.ssid));</code> | Kopiert die pending-SSID einschließlich sicherer Längenbegrenzung und Nullabschluss in das feste Feld. |
| 102 | <code>    pendingPassword.toCharArray(credentials.password, sizeof(credentials.password));</code> | Kopiert das pending-Passwort entsprechend in sein maximal 65 Byte großes Feld. |
| 103 | <code>    Preferences preferences;</code> | Legt den lokalen NVS-Zugriff für die Sicherung an. |
| 104 | <code>    if (!preferences.begin(kPreferencesNamespace, false))</code> | Öffnet den Namensraum schreibbar; false bezeichnet hier den Read-only-Parameter und erlaubt Schreiben. |
| 105 | <code>      return false;</code> | Meldet fehlgeschlagenes Öffnen, ohne den bisherigen NVS-Eintrag absichtlich zu löschen. |
| 106 | <code>    const bool saved = preferences.putBytes(kCredentialsKey, &amp;credentials, sizeof(credentials)) == sizeof(credentials);</code> | Schreibt beide Zugangsdaten zusammen und akzeptiert nur die exakte erwartete Anzahl geschriebener Bytes. |
| 107 | <code>    preferences.end();</code> | Schließt den Zugriff nach dem Schreibversuch. |
| 108 | <code>    return saved;</code> | Gibt das Speicherergebnis weiter; update entscheidet damit über Erfolgsmeldung oder Speicherwarnung. |
| 109 | <code>  }</code> | Schließt den in Zeile 96 geöffneten Block zu <code>bool saveCredentials()</code> (zugehörige Deklaration/Bedingung in Zeile 95). |
| 110 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „saveCredentials: erst bewährte Zugangsdaten sichern“; sie führt keine Anweisung aus. |

### supportedAuthentication: unterstützte Netztypen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 111 | <code>  bool supportedAuthentication(wifi_auth_mode_t authentication)</code> | Prüft einen vom Scan gemeldeten Sicherheitstyp auf Unterstützung durch diesen Client. |
| 112 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 111: <code>bool supportedAuthentication(wifi_auth_mode_t authentication)</code>. |
| 113 | <code>    return authentication == WIFI_AUTH_OPEN &#124;&#124; authentication == WIFI_AUTH_WPA_PSK &#124;&#124;</code> | Erlaubt offene Netze und WPA-Personal. |
| 114 | <code>           authentication == WIFI_AUTH_WPA2_PSK &#124;&#124; authentication == WIFI_AUTH_WPA_WPA2_PSK &#124;&#124;</code> | Erlaubt außerdem WPA2-Personal und den WPA/WPA2-Mischtyp. |
| 115 | <code>           authentication == WIFI_AUTH_WPA2_WPA3_PSK;</code> | Erlaubt den WPA2/WPA3-Mischtyp; reines WPA3 und Enterprise werden durch diese Aufzählung nicht akzeptiert. |
| 116 | <code>  }</code> | Schließt den in Zeile 112 geöffneten Block zu <code>bool supportedAuthentication(wifi_auth_mode_t authentication)</code> (zugehörige Deklaration/Bedingung in Zeile 111). |
| 117 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „supportedAuthentication: unterstützte Netztypen“; sie führt keine Anweisung aus. |

### collectNetworks: auswählen, zusammenführen und sortieren

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 118 | <code>  void collectNetworks(int16_t count)</code> | Übernimmt ein abgeschlossenes Scanergebnis in eine begrenzte, sortierte und nach SSID zusammengeführte Auswahlliste. |
| 119 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 118: <code>void collectNetworks(int16_t count)</code>. |
| 120 | <code>    networksCount = 0;</code> | Leert die logische Netzwerkliste vor der Übernahme neuer Scanergebnisse. |
| 121 | <code>    size_t invalidNames = 0;</code> | Beginnt den Diagnosezähler für verborgene, leere oder anderweitig unzulässige SSIDs bei null. |
| 122 | <code>    // Arduino's result accessors accept an 8-bit index.</code> | Begründet die zusätzliche Grenze von 256 Scanpositionen mit den 8-Bit-Indizes der Arduino-Zugriffsfunktionen. |
| 123 | <code>    for (int16_t i = 0; i &lt; count &amp;&amp; i &lt; 256; ++i)</code> | Durchläuft nur gemeldete Ergebnisse und höchstens Indizes null bis 255; so läuft der spätere uint8_t-Index nicht über. |
| 124 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 123: <code>for (int16_t i = 0; i &lt; count &amp;&amp; i &lt; 256; ++i)</code>. |
| 125 | <code>      const uint8_t scanIndex = static_cast&lt;uint8_t&gt;(i);</code> | Wandelt den zuvor begrenzten Index in den vom Arduino-API erwarteten 8-Bit-Typ um. |
| 126 | <code>      const String name = WiFi.SSID(scanIndex);</code> | Liest die unveränderte SSID dieses Access Points. |
| 127 | <code>      if (!validSsid(name))</code> | Prüft die SSID vor Aufnahme und bevor sie später an WiFi.begin übergeben werden könnte. |
| 128 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 127: <code>if (!validSsid(name))</code>. |
| 129 | <code>        ++invalidNames;</code> | Zählt einen unzulässigen Namen für die spätere Diagnose. |
| 130 | <code>        continue;</code> | Überspringt dieses Scanergebnis, ohne einen Listenplatz zu verbrauchen. |
| 131 | <code>      }</code> | Schließt den in Zeile 128 geöffneten Block zu <code>if (!validSsid(name))</code> (zugehörige Deklaration/Bedingung in Zeile 127). |
| 132 | <code>      const int32_t strength = WiFi.RSSI(scanIndex);</code> | Liest die RSSI-Signalstärke für Auswahl, Duplikatvergleich und spätere Sortierung. |
| 133 | <code>      size_t index = 0;</code> | Beginnt die Suche nach einer bereits bekannten identischen SSID am ersten Listeneintrag. |
| 134 | <code>      for (; index &lt; networksCount; ++index)</code> | Durchläuft alle bisher belegten Listeneinträge, ohne die Variable index neu anzulegen. |
| 135 | <code>        if (networks[index].ssid == name)</code> | Vergleicht die echte SSID des vorhandenen Eintrags mit der aktuellen SSID. |
| 136 | <code>          break;</code> | Beendet die Suche beim ersten Treffer; index zeigt dann auf den zu vergleichenden vorhandenen Datensatz. |
| 137 | <code>      if (index &lt; networksCount)</code> | Erkennt einen Treffer innerhalb des aktuell belegten Bereichs. |
| 138 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 137: <code>if (index &lt; networksCount)</code>. |
| 139 | <code>        if (networks[index].rssi &gt;= strength)</code> | Prüft, ob der vorhandene Access Point dieser SSID mindestens genauso stark ist wie das neue Ergebnis. |
| 140 | <code>          continue;</code> | Überspringt den schwächeren oder gleich starken Doppeleintrag; der vorhandene Datensatz bleibt erhalten. |
| 141 | <code>      }</code> | Schließt den in Zeile 138 geöffneten Block zu <code>if (index &lt; networksCount)</code> (zugehörige Deklaration/Bedingung in Zeile 137). |
| 142 | <code>      else if (networksCount &lt; kMaxNetworks)</code> | Prüft bei einer neuen SSID, ob noch ein freier Platz im begrenzten Array vorhanden ist. |
| 143 | <code>        ++networksCount;</code> | Vergrößert die logische Anzahl um eins; index steht nach der Suche bereits auf dem bisher ersten freien Platz. |
| 144 | <code>      else</code> | Leitet den Fall einer neuen SSID bei vollständig gefüllter Liste an die Ersetzungssuche weiter. |
| 145 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 144: <code>else</code>. |
| 146 | <code>        index = 0;</code> | Beginnt die Suche nach dem schwächsten vorhandenen Eintrag bei Position null. |
| 147 | <code>        for (size_t j = 1; j &lt; networksCount; ++j)</code> | Vergleicht alle weiteren belegten Positionen mit dem bisher schwächsten Kandidaten. |
| 148 | <code>          if (networks[j].rssi &lt; networks[index].rssi)</code> | Erkennt einen noch kleineren RSSI-Wert und damit ein schwächeres Netz. |
| 149 | <code>            index = j;</code> | Merkt dessen Index als möglichen Ersetzungsplatz. |
| 150 | <code>        if (networks[index].rssi &gt;= strength)</code> | Prüft, ob selbst der schwächste gespeicherte Eintrag mindestens so gut wie das neue Ergebnis ist. |
| 151 | <code>          continue;</code> | Verwirft in diesem Fall das neue Netz; die Liste soll die stärksten zwanzig unterschiedlichen SSIDs behalten. |
| 152 | <code>      }</code> | Schließt den in Zeile 145 geöffneten Block zu <code>else</code> (zugehörige Deklaration/Bedingung in Zeile 144). |
| 153 | <code>      const wifi_auth_mode_t authentication = WiFi.encryptionType(scanIndex);</code> | Liest den Authentifizierungsmodus des Access Points, der neu aufgenommen oder als stärkerer Treffer ersetzt wird. |
| 154 | <code>      networks[index] = {name, strength, authentication == WIFI_AUTH_OPEN,</code> | Erstellt den Eintrag mit echter SSID, Signalstärke und dem Flag für ein offenes Netz. |
| 155 | <code>                         supportedAuthentication(authentication)};</code> | Ergänzt das Unterstützungsflag anhand der oben definierten Sicherheitstypen und übernimmt den vollständigen Datensatz ins Array. |
| 156 | <code>    }</code> | Schließt den in Zeile 124 geöffneten Block zu <code>for (int16_t i = 0; i &lt; count &amp;&amp; i &lt; 256; ++i)</code> (zugehörige Deklaration/Bedingung in Zeile 123). |
| 157 | <code>    for (size_t i = 1; i &lt; networksCount; ++i)</code> | Beginnt eine Einfügesortierung ab dem zweiten Listenelement; ein einzelnes erstes Element ist bereits sortiert. |
| 158 | <code>      for (size_t j = i; j &gt; 0 &amp;&amp; networks[j].rssi &gt; networks[j - 1].rssi; --j)</code> | Tauscht den aktuellen Eintrag nach links, solange sein RSSI größer als der des Vorgängers ist. |
| 159 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 158: <code>for (size_t j = i; j &gt; 0 &amp;&amp; networks[j].rssi &gt; networks[j - 1].rssi; --j)</code>. |
| 160 | <code>        const chat_wifi::Network temporary = networks[j - 1];</code> | Bewahrt den linken Eintrag temporär auf, damit beim Tausch keine Netzwerkdaten verloren gehen. |
| 161 | <code>        networks[j - 1] = networks[j];</code> | Schiebt das stärkere rechte Netz eine Position nach links. |
| 162 | <code>        networks[j] = temporary;</code> | Stellt den vorher linken Eintrag an die rechte Position und vervollständigt den Tausch. |
| 163 | <code>      }</code> | Schließt den in Zeile 159 geöffneten Block zu <code>for (size_t j = i; j &gt; 0 &amp;&amp; networks[j].rssi &gt; networks[j - 1].rssi; --j)</code> (zugehörige Deklaration/Bedingung in Zeile 158). |
| 164 | <code>    Serial.printf("WLAN scan result: raw=%d, visible=%u, invalid_names=%u, elapsed=%lu ms\n",</code> | Beginnt eine Diagnosemeldung mit Rohanzahl, angebotener Anzahl, ungültigen Namen und vergangener Scanzeit. |
| 165 | <code>                  count, static_cast&lt;unsigned&gt;(networksCount), static_cast&lt;unsigned&gt;(invalidNames),</code> | Übergibt die drei Zähler mit den zu den Formatplatzhaltern passenden Ganzzahlkonvertierungen. |
| 166 | <code>                  static_cast&lt;unsigned long&gt;(millis() - operationStarted));</code> | Ergänzt die seit dem Start verstrichenen Millisekunden; SSID und Passwort erscheinen in dieser Meldung nicht. |
| 167 | <code>    WiFi.scanDelete();</code> | Gibt die vom WLAN-Core belegten Rohscanergebnisse frei, nachdem die eigene Liste vollständig aufgebaut wurde. |
| 168 | <code>    currentState = chat_wifi::State::Selecting;</code> | Wechselt nach erfolgreicher Verarbeitung in den Zustand Selecting. |
| 169 | <code>    statusMessage = scanNotice.length() ? scanNotice :</code> | Übernimmt einen besonderen scanNotice-Hinweis, falls die Suche nach einem anderen Problem gestartet wurde. |
| 170 | <code>                    networksCount ? "WLAN auswaehlen." : "Kein WLAN gefunden. Erneut suchen.";</code> | Wählt sonst je nach Listeninhalt zwischen Auswahlaufforderung und dem Hinweis, dass kein Netz gefunden wurde. |
| 171 | <code>  }</code> | Schließt den in Zeile 119 geöffneten Block zu <code>void collectNetworks(int16_t count)</code> (zugehörige Deklaration/Bedingung in Zeile 118). |
| 172 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „collectNetworks: auswählen, zusammenführen und sortieren“; sie führt keine Anweisung aus. |

### startScan: asynchron suchen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 173 | <code>  void startScan(const String &amp;notice)</code> | Beginnt eine neue asynchrone Suche und merkt einen optionalen Hinweis für die spätere Auswahlliste. |
| 174 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 173: <code>void startScan(const String &amp;notice)</code>. |
| 175 | <code>    if (currentState == chat_wifi::State::Scanning)</code> | Prüft, ob schon eine Suche läuft, damit ein erneuter Aufruf sie nicht ungewollt neu startet. |
| 176 | <code>      return;</code> | Ignoriert einen solchen doppelten Suchauftrag. |
| 177 | <code>    WiFi.setAutoReconnect(false);</code> | Deaktiviert die automatische Wiederverbindung des Arduino-Cores, weil die eigene Zustandsmaschine die Funkabläufe steuert. |
| 178 | <code>    WiFi.disconnect(false, false);</code> | Trennt eine vorhandene Verbindung, ohne das WLAN auszuschalten oder gespeicherte Core-Zugangsdaten zu löschen. |
| 179 | <code>    WiFi.scanDelete();</code> | Gibt Ergebnisse einer älteren Suche frei, bevor eine neue Suche beginnt. |
| 180 | <code>    pendingSsid = "";</code> | Löscht den Namen eines vorherigen Verbindungsversuchs, der für diese Suche nicht mehr gilt. |
| 181 | <code>    pendingPassword = "";</code> | Verwirft dessen temporäres Passwort. |
| 182 | <code>    automaticAttempt = false;</code> | Markiert die neue Suche als eigenständige Operation, nicht mehr als laufende automatische Anmeldung. |
| 183 | <code>    networksCount = 0;</code> | Setzt die sichtbare Netzwerkanzahl auf null, bis neue Ergebnisse vorliegen. |
| 184 | <code>    scanNotice = notice;</code> | Merkt den übergebenen Hinweis für collectNetworks. |
| 185 | <code>    if (!WiFi.mode(WIFI_STA))</code> | Aktiviert den WLAN-Stationmodus und prüft, ob der Core dies akzeptiert. |
| 186 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 185: <code>if (!WiFi.mode(WIFI_STA))</code>. |
| 187 | <code>      currentState = chat_wifi::State::Error;</code> | Meldet den Modulzustand Error, falls der Stationmodus nicht gestartet werden kann. |
| 188 | <code>      statusMessage = "WLAN konnte nicht gestartet werden.";</code> | Setzt dazu eine für die Oberfläche lesbare Startfehlermeldung. |
| 189 | <code>      return;</code> | Bricht den Suchstart ohne WiFi.scanNetworks ab. |
| 190 | <code>    }</code> | Schließt den in Zeile 186 geöffneten Block zu <code>if (!WiFi.mode(WIFI_STA))</code> (zugehörige Deklaration/Bedingung in Zeile 185). |
| 191 | <code>    currentState = chat_wifi::State::Scanning;</code> | Markiert den angenommenen Suchauftrag als Scanning. |
| 192 | <code>    operationStarted = millis();</code> | Startet die 20-Sekunden-Zeitmessung für diesen Scan. |
| 193 | <code>    statusMessage = "WLAN wird gesucht...";</code> | Setzt den vorübergehenden Meldungstext während der laufenden Suche. |
| 194 | <code>    scanEventCount.store(0, std::memory_order_relaxed);</code> | Löscht die atomare Access-Point-Anzahl des letzten Treiberereignisses. |
| 195 | <code>    scanEventStatus.store(-1, std::memory_order_release);</code> | Veröffentlicht minus eins als noch nicht abgeschlossen; release ordnet vorherige Schreibvorgänge vor einer späteren acquire-Auswertung an. |
| 196 | <code>    scanSoftTimeoutReported = false;</code> | Erlaubt für diesen neuen Scan wieder genau eine Diagnose eines Core-Softtimeouts. |
| 197 | <code>    const int16_t result = WiFi.scanNetworks(true, false);</code> | Startet den Scan asynchron; true fordert asynchron an, false blendet verborgene Netze ohne SSID aus. |
| 198 | <code>    Serial.printf("WLAN scan start: result=%d, mode=%d, heap=%u\n",</code> | Beginnt eine Diagnose über den unmittelbaren Rückgabewert des Scanstarts. |
| 199 | <code>                  result, static_cast&lt;int&gt;(WiFi.getMode()), ESP.getFreeHeap());</code> | Übergibt Rückgabewert, aktuellen WLAN-Modus und freien Heap, ohne Zugangsdaten zu protokollieren. |
| 200 | <code>    if (result &gt;= 0)</code> | Prüft, ob ausnahmsweise bereits eine nicht negative Ergebnisanzahl unmittelbar verfügbar ist. |
| 201 | <code>      collectNetworks(result);</code> | Verarbeitet sofort verfügbare Ergebnisse ohne auf einen späteren update-Aufruf zu warten. |
| 202 | <code>    else if (result != WIFI_SCAN_RUNNING)</code> | Unterscheidet den erwarteten Noch-läuft-Status von einem echten unmittelbaren Scanstartfehler. |
| 203 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 202: <code>else if (result != WIFI_SCAN_RUNNING)</code>. |
| 204 | <code>      currentState = chat_wifi::State::Error;</code> | Setzt den Fehlerzustand, wenn weder Ergebnisse noch ein laufender Scan gemeldet wurden. |
| 205 | <code>      statusMessage = "WLAN-Suche fehlgeschlagen. Erneut suchen.";</code> | Fordert die Oberfläche mit passender Meldung zu einem erneuten Suchversuch auf. |
| 206 | <code>    }</code> | Schließt den in Zeile 203 geöffneten Block zu <code>else if (result != WIFI_SCAN_RUNNING)</code> (zugehörige Deklaration/Bedingung in Zeile 202). |
| 207 | <code>  }</code> | Schließt den in Zeile 174 geöffneten Block zu <code>void startScan(const String &amp;notice)</code> (zugehörige Deklaration/Bedingung in Zeile 173). |
| 208 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „startScan: asynchron suchen“; sie führt keine Anweisung aus. |

### failConnection: Fehler passend behandeln

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 209 | <code>  void failConnection(const char *reason)</code> | Beendet einen fehlgeschlagenen Verbindungsversuch und wählt abhängig von dessen Herkunft den nächsten Schritt. |
| 210 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 209: <code>void failConnection(const char *reason)</code>. |
| 211 | <code>    WiFi.disconnect(false, false);</code> | Trennt den erfolglosen Funkversuch, ohne die eigene gespeicherte Zugangsdatenkopie zu löschen. |
| 212 | <code>    pendingPassword = "";</code> | Verwirft das nur für diesen Versuch vorgemerkte Passwort. |
| 213 | <code>    if (automaticAttempt)</code> | Unterscheidet ein automatisches Wiederverbinden von einer vom Nutzer begonnenen Anmeldung. |
| 214 | <code>      startScan("Gespeichertes WLAN nicht erreichbar. Bitte WLAN auswaehlen.");</code> | Beginnt nach automatischem Fehler eine neue Suche mit erklärendem Hinweis; ein unerreichbares gespeichertes Netz soll nicht endlos blockieren. |
| 215 | <code>    else</code> | Leitet einen manuellen Verbindungsfehler an die Fehleransicht zur Korrektur der Eingabe weiter. |
| 216 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 215: <code>else</code>. |
| 217 | <code>      currentState = chat_wifi::State::Error;</code> | Setzt den Modulzustand bei manuellem Fehlschlag auf Error. |
| 218 | <code>      statusMessage = reason;</code> | Übernimmt den vom Aufrufer angegebenen Fehlertext. |
| 219 | <code>    }</code> | Schließt den in Zeile 216 geöffneten Block zu <code>else</code> (zugehörige Deklaration/Bedingung in Zeile 215). |
| 220 | <code>  }</code> | Schließt den in Zeile 210 geöffneten Block zu <code>void failConnection(const char *reason)</code> (zugehörige Deklaration/Bedingung in Zeile 209). |
| 221 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „failConnection: Fehler passend behandeln“; sie führt keine Anweisung aus. |

### startConnection: Anmeldung beginnen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 222 | <code>  bool startConnection(const String &amp;name, const String &amp;password, bool automatic)</code> | Bereitet nach erfolgter Eingabeprüfung einen asynchronen Verbindungsversuch für name und password vor. |
| 223 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 222: <code>bool startConnection(const String &amp;name, const String &amp;password, bool automatic)</code>. |
| 224 | <code>    WiFi.setAutoReconnect(false);</code> | Schaltet die Core-Autoreconnectlogik ab, damit sie dem ausdrücklich neuen Auftrag nicht dazwischenfunkt. |
| 225 | <code>    WiFi.disconnect(false, false);</code> | Trennt den vorherigen Funkversuch vor Anmeldung am neuen Zielnetz. |
| 226 | <code>    WiFi.scanDelete();</code> | Löscht verbliebene Scanergebnisse, die für den Verbindungsaufbau nicht mehr gebraucht werden. |
| 227 | <code>    pendingSsid = name;</code> | Merkt den Zielnamen als pending-SSID für spätere Erfolgsprüfung und dauerhafte Sicherung. |
| 228 | <code>    pendingPassword = password;</code> | Merkt das zu diesem Versuch gehörende Passwort zunächst nur im RAM. |
| 229 | <code>    automaticAttempt = automatic;</code> | Speichert die Herkunft des Auftrags, um bei Fehlschlag entweder erneut zu suchen oder Eingabekorrektur zu erlauben. |
| 230 | <code>    operationStarted = millis();</code> | Beginnt die Zeitmessung des neuen Anmeldeversuchs. |
| 231 | <code>    currentState = chat_wifi::State::Connecting;</code> | Veröffentlicht Connecting vor dem eigentlichen WiFi.begin-Aufruf. |
| 232 | <code>    statusMessage = automatic ? "Verbinde mit gespeichertem WLAN..." : "Verbindung wird hergestellt...";</code> | Wählt die passende Meldung für automatische beziehungsweise ausdrücklich gestartete Anmeldung. |
| 233 | <code>    // The core defaults to WPA2 minimum security; explicitly allow open/WPA too.</code> | Dokumentiert, weshalb die normalerweise strengere Mindestsicherheit des Cores ausdrücklich angepasst wird. |
| 234 | <code>    WiFi.setMinSecurity(WIFI_AUTH_OPEN);</code> | Erlaubt offene Netze als Mindeststufe; die eigene Netzwerkliste filtert unterstützte Authentifizierungstypen. |
| 235 | <code>    // begin() also returns the previous asynchronous station status. In</code> | Erklärt, dass der direkte Rückgabestatus von WiFi.begin noch zum vorherigen asynchronen Versuch gehören kann. |
| 236 | <code>    // particular, a prior failed attempt may still report WL_CONNECT_FAILED</code> | Nennt WL_CONNECT_FAILED als konkreten veralteten Status nach einem zuvor erfolglosen Versuch. |
| 237 | <code>    // before the new driver's events arrive; evaluate it in update() instead.</code> | Begründet, warum die neue Anmeldung erst in update und nicht anhand dieses unmittelbaren Rückgabewerts bewertet wird. |
| 238 | <code>    WiFi.begin(name.c_str(), password.length() ? password.c_str() : nullptr);</code> | Startet die Anmeldung mit SSID und bei offenem Netz nullptr statt Passwort; bei Passwort wird dessen C-String übergeben. |
| 239 | <code>    return true;</code> | Bestätigt das Starten des Auftrags, ohne einen erfolgreichen WLAN-Verbindungsabschluss zu behaupten. |
| 240 | <code>  }</code> | Schließt den in Zeile 223 geöffneten Block zu <code>bool startConnection(const String &amp;name, const String &amp;password, bool automatic)</code> (zugehörige Deklaration/Bedingung in Zeile 222). |
| 241 | <code>}</code> | Schließt den in Zeile 11 geöffneten Block zu <code>namespace</code> (zugehörige Deklaration/Bedingung in Zeile 10). |
| 242 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „startConnection: Anmeldung beginnen“; sie führt keine Anweisung aus. |

### begin: Callback, gespeichertes Netz und Startentscheidung

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 243 | <code>void chat_wifi::begin()</code> | Implementiert die öffentliche Initialisierung von Ereignisdiagnose, gespeichertem Stand und Startoperation. |
| 244 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 243: <code>void chat_wifi::begin()</code>. |
| 245 | <code>  static bool scanDiagnosticsRegistered = false;</code> | Behält über Funktionsaufrufe hinweg, ob das globale WLAN-Callback bereits registriert wurde. |
| 246 | <code>  if (!scanDiagnosticsRegistered)</code> | Verhindert die mehrfache Registrierung desselben Scanabschluss-Callbacks. |
| 247 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 246: <code>if (!scanDiagnosticsRegistered)</code>. |
| 248 | <code>    WiFi.onEvent([](arduino_event_id_t, arduino_event_info_t info)</code> | Registriert eine Lambda-Funktion; der Ereignistyp ist unbenutzt, die Ereignisdaten enthalten Status und Anzahl. |
| 249 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 248: <code>WiFi.onEvent([](arduino_event_id_t, arduino_event_info_t info)</code>. |
| 250 | <code>      Serial.printf("WLAN scan event: status=%lu, APs=%u, id=%u, heap=%u, largest=%u\n",</code> | Beginnt die Diagnosemeldung des echten Treiberabschlusses mit Status, Access Points, Scan-ID und Speichergrößen. |
| 251 | <code>                    static_cast&lt;unsigned long&gt;(info.wifi_scan_done.status),</code> | Übergibt den tatsächlichen Treiberstatus mit passendem unsigned-long-Typ. |
| 252 | <code>                    static_cast&lt;unsigned&gt;(info.wifi_scan_done.number),</code> | Übergibt die Zahl der vom Treiber gemeldeten Access Points. |
| 253 | <code>                    static_cast&lt;unsigned&gt;(info.wifi_scan_done.scan_id), ESP.getFreeHeap(),</code> | Ergänzt Scan-ID und aktuell freien Heap für die Fehlersuche. |
| 254 | <code>                    static_cast&lt;unsigned&gt;(heap_caps_get_largest_free_block(MALLOC_CAP_8BIT)));</code> | Ergänzt den größten zusammenhängenden 8-Bit-Heapblock; genug Gesamt-Heap bedeutet nicht automatisch genug zusammenhängenden Platz. |
| 255 | <code>      // Der Core setzt sein DONE-Bit vor diesem Callback. Ergebnisse erst</code> | Dokumentiert die Reihenfolge im Core: Dessen DONE-Bit kann vor diesem Callback bereits gesetzt sein. |
| 256 | <code>      // auswerten, wenn auch der echte Abschlussstatus veroeffentlicht ist.</code> | Leitet daraus ab, Ergebnisse erst nach Veröffentlichung des tatsächlichen Abschlussstatus zu übernehmen. |
| 257 | <code>      scanEventCount.store(info.wifi_scan_done.number, std::memory_order_relaxed);</code> | Schreibt zuerst die Access-Point-Anzahl atomar; die anschließende release-Veröffentlichung synchronisiert ihre Auswertung. |
| 258 | <code>      scanEventStatus.store(static_cast&lt;int&gt;(info.wifi_scan_done.status), std::memory_order_release);</code> | Veröffentlicht den Treiberabschlussstatus mit release; update liest ihn mit acquire und sieht dazugehörige vorgelagerte Werte. |
| 259 | <code>    }, ARDUINO_EVENT_WIFI_SCAN_DONE);</code> | Schließt die Callback-Lambda und beschränkt ihre Registrierung auf ARDUINO_EVENT_WIFI_SCAN_DONE. |
| 260 | <code>    scanDiagnosticsRegistered = true;</code> | Merkt die abgeschlossene Registrierung, damit ein späteres begin keinen zweiten Callback hinzufügt. |
| 261 | <code>  }</code> | Schließt den in Zeile 247 geöffneten Block zu <code>if (!scanDiagnosticsRegistered)</code> (zugehörige Deklaration/Bedingung in Zeile 246). |
| 262 | <code>  WiFi.persistent(false);</code> | Deaktiviert die automatische Persistenz der WiFi-Bibliothek; dieses Modul speichert selbst erst nach Erfolg im eigenen Blob. |
| 263 | <code>  loadCredentials();</code> | Lädt gegebenenfalls zuvor erfolgreich verwendete und geprüfte Zugangsdaten. |
| 264 | <code>  if (!WiFi.mode(WIFI_STA))</code> | Versucht den Stationmodus zu aktivieren, bevor eine automatische Anmeldung oder Suche beginnt. |
| 265 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 264: <code>if (!WiFi.mode(WIFI_STA))</code>. |
| 266 | <code>    currentState = State::Error;</code> | Markiert den fehlgeschlagenen Stationstart als Error. |
| 267 | <code>    statusMessage = "WLAN konnte nicht gestartet werden.";</code> | Setzt die passende sichtbare Fehlermeldung. |
| 268 | <code>    return;</code> | Verlässt die Initialisierung ohne eine weitere Funkoperation. |
| 269 | <code>  }</code> | Schließt den in Zeile 265 geöffneten Block zu <code>if (!WiFi.mode(WIFI_STA))</code> (zugehörige Deklaration/Bedingung in Zeile 264). |
| 270 | <code>  if (savedSsid.length())</code> | Prüft, ob loadCredentials einen gültigen gespeicherten Netzwerknamen geliefert hat. |
| 271 | <code>    startConnection(savedSsid, savedPassword, true);</code> | Startet damit einen automatischen Verbindungsversuch; das letzte Argument true kennzeichnet die automatische Herkunft. |
| 272 | <code>  else</code> | Behandelt den Fall ohne gültigen gespeicherten Netzwerknamen. |
| 273 | <code>    scan();</code> | Öffnet dann eine neue Netzwerksuche zur Auswahl am Gerät. |
| 274 | <code>}</code> | Schließt den in Zeile 244 geöffneten Block zu <code>void chat_wifi::begin()</code> (zugehörige Deklaration/Bedingung in Zeile 243). |
| 275 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „begin: Callback, gespeichertes Netz und Startentscheidung“; sie führt keine Anweisung aus. |

### update: laufende Funkoperationen auswerten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 276 | <code>void chat_wifi::update()</code> | Implementiert die regelmäßig aus dem UI-Task aufzurufende Zustandsmaschine; hier werden die asynchronen Ergebnisse bewertet. |
| 277 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 276: <code>void chat_wifi::update()</code>. |
| 278 | <code>  if (currentState == State::Scanning)</code> | Behandelt zuerst den Zustand einer laufenden Netzwerksuche. |
| 279 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 278: <code>if (currentState == State::Scanning)</code>. |
| 280 | <code>    const int16_t result = WiFi.scanComplete();</code> | Liest den aktuellen Ergebnisstand der Arduino-Scanfunktion, ohne eine neue Suche zu starten. |
| 281 | <code>    const int driverStatus = scanEventStatus.load(std::memory_order_acquire);</code> | Liest den vom Callback veröffentlichten Treiberstatus mit acquire für die zuvor beschriebenen Sichtbarkeitsregeln. |
| 282 | <code>    if (driverStatus == 0 &amp;&amp; result &gt;= 0)</code> | Verlangt sowohl erfolgreichen echten Treiberabschluss als auch eine lesbare nicht negative Arduino-Ergebniszahl. |
| 283 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 282: <code>if (driverStatus == 0 &amp;&amp; result &gt;= 0)</code>. |
| 284 | <code>      if (result == 0 &amp;&amp; scanEventCount.load(std::memory_order_relaxed) &gt; 0)</code> | Erkennt den Widerspruch, dass Arduino null Ergebnisse meldet, obwohl das Treiberevent Access Points gezählt hat. |
| 285 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 284: <code>if (result == 0 &amp;&amp; scanEventCount.load(std::memory_order_relaxed) &gt; 0)</code>. |
| 286 | <code>        WiFi.scanDelete();</code> | Gibt die widersprüchlichen Rohdaten frei. |
| 287 | <code>        currentState = State::Error;</code> | Kennzeichnet diesen Fall als Fehler, statt ihn fälschlich als leere Umgebung darzustellen. |
| 288 | <code>        statusMessage = "WLANs erkannt, Lesen fehlgeschlagen. Erneut suchen.";</code> | Zeigt ausdrücklich, dass Netze erkannt, ihre Ergebnisse aber nicht ausgelesen werden konnten. |
| 289 | <code>      }</code> | Schließt den in Zeile 285 geöffneten Block zu <code>if (result == 0 &amp;&amp; scanEventCount.load(std::memory_order_relaxed) &gt; 0)</code> (zugehörige Deklaration/Bedingung in Zeile 284). |
| 290 | <code>      else collectNetworks(result);</code> | Übergibt konsistente Ergebnisse an Sammlung, Zusammenführung und Sortierung. |
| 291 | <code>    }</code> | Schließt den in Zeile 283 geöffneten Block zu <code>if (driverStatus == 0 &amp;&amp; result &gt;= 0)</code> (zugehörige Deklaration/Bedingung in Zeile 282). |
| 292 | <code>    else if (driverStatus &gt; 0)</code> | Erkennt einen positiven und damit fehlerhaften Abschlussstatus des echten Treibers. |
| 293 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 292: <code>else if (driverStatus &gt; 0)</code>. |
| 294 | <code>      WiFi.scanDelete();</code> | Gibt die Rohscanergebnisse nach einem gemeldeten Treiberfehler frei. |
| 295 | <code>      currentState = State::Error;</code> | Wechselt zum Fehlerzustand für eine erneute Suche. |
| 296 | <code>      statusMessage = "WLAN-Suche fehlgeschlagen. Erneut suchen.";</code> | Setzt die Meldung für einen fehlgeschlagenen Scan. |
| 297 | <code>    }</code> | Schließt den in Zeile 293 geöffneten Block zu <code>else if (driverStatus &gt; 0)</code> (zugehörige Deklaration/Bedingung in Zeile 292). |
| 298 | <code>    else if (millis() - operationStarted &gt;= kTimeoutMs)</code> | Prüft unabhängig vom vorläufigen Core-Status die eigene 20-Sekunden-Grenze. |
| 299 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 298: <code>else if (millis() - operationStarted &gt;= kTimeoutMs)</code>. |
| 300 | <code>      Serial.printf("WLAN scan error: result=%d, elapsed=%lu ms\n", result,</code> | Beginnt eine Diagnosemeldung über Ergebnisstand und tatsächlich vergangene Zeit beim Timeout. |
| 301 | <code>                    static_cast&lt;unsigned long&gt;(millis() - operationStarted));</code> | Übergibt die Zeitdifferenz als unsigned long passend zum Platzhalter. |
| 302 | <code>      esp_wifi_scan_stop();</code> | Fordert den Funk-Treiber direkt auf, die überlange Suche zu stoppen. |
| 303 | <code>      WiFi.scanDelete();</code> | Gibt zugehörige Scanergebnisse beziehungsweise deren Puffer frei. |
| 304 | <code>      currentState = State::Error;</code> | Veröffentlicht Error nach Ablauf der eigenen Suchfrist. |
| 305 | <code>      statusMessage = "WLAN-Suche fehlgeschlagen. Erneut suchen.";</code> | Stellt für die Oberfläche die Aufforderung zum erneuten Suchen bereit. |
| 306 | <code>    }</code> | Schließt den in Zeile 299 geöffneten Block zu <code>else if (millis() - operationStarted &gt;= kTimeoutMs)</code> (zugehörige Deklaration/Bedingung in Zeile 298). |
| 307 | <code>    else if (result == WIFI_SCAN_FAILED &amp;&amp; !scanSoftTimeoutReported)</code> | Erkennt den vorzeitigen Arduino-Fehlerstatus nur einmal pro Suche, sofern die echte 20-Sekunden-Frist noch nicht abgelaufen ist. |
| 308 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 307: <code>else if (result == WIFI_SCAN_FAILED &amp;&amp; !scanSoftTimeoutReported)</code>. |
| 309 | <code>      // Arduino 2.0.17 meldet nach 6 s bereits -2, obwohl der Funkchip noch</code> | Dokumentiert den im Projekt beobachteten Core-Softtimeout: Arduino 2.0.17 kann nach sechs Sekunden minus zwei melden. |
| 310 | <code>      // sucht. Nicht abbrechen: auf SCAN_DONE oder unsere 20-s-Frist warten.</code> | Beschreibt die gewählte Behandlung: auf echten SCAN_DONE-Abschluss oder die eigene Frist warten. |
| 311 | <code>      scanSoftTimeoutReported = true;</code> | Merkt, dass diese Diagnose bereits ausgegeben wurde, damit die Schleife das Protokoll nicht flutet. |
| 312 | <code>      Serial.println("WLAN scan: Core-Softtimeout; warte weiter auf Treiberabschluss.");</code> | Protokolliert das Weiterwarten, ohne den Zustand Scanning vorzeitig zu verlassen. |
| 313 | <code>    }</code> | Schließt den in Zeile 308 geöffneten Block zu <code>else if (result == WIFI_SCAN_FAILED &amp;&amp; !scanSoftTimeoutReported)</code> (zugehörige Deklaration/Bedingung in Zeile 307). |
| 314 | <code>  }</code> | Schließt den in Zeile 279 geöffneten Block zu <code>if (currentState == State::Scanning)</code> (zugehörige Deklaration/Bedingung in Zeile 278). |
| 315 | <code>  else if (currentState == State::Connecting)</code> | Behandelt den Zustand eines laufenden Verbindungsversuchs, wenn keine Suche läuft. |
| 316 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 315: <code>else if (currentState == State::Connecting)</code>. |
| 317 | <code>    const wl_status_t status = WiFi.status();</code> | Liest den aktuellen Stationstatus in eine lokale Variable, damit dieser Prüfdurchlauf auf demselben Statuswert arbeitet. |
| 318 | <code>    if (status == WL_CONNECTED &amp;&amp; WiFi.SSID() == pendingSsid)</code> | Akzeptiert Erfolg nur bei WL_CONNECTED und passender SSID; eine alte Verbindung zum falschen Netz reicht nicht aus. |
| 319 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 318: <code>if (status == WL_CONNECTED &amp;&amp; WiFi.SSID() == pendingSsid)</code>. |
| 320 | <code>      const bool saved = saveCredentials();</code> | Versucht erst jetzt, die zuvor nur vorgemerkten funktionierenden Zugangsdaten dauerhaft zu sichern. |
| 321 | <code>      credentialsStored = saved;</code> | Übernimmt das Speicherergebnis in den Merker für unveränderte spätere Sicherungen. |
| 322 | <code>      // Keep the successful credentials for reconnects in this running session,</code> | Dokumentiert, dass die erfolgreiche Verbindung auch bei NVS-Schreibfehler für diese laufende Sitzung verwendbar bleibt. |
| 323 | <code>      // even if flash storage is unavailable. The prior NVS entry stays intact.</code> | Erklärt, dass der vorherige dauerhafte Eintrag bei einem gescheiterten neuen Sicherungsversuch nicht absichtlich ersetzt wird. |
| 324 | <code>      savedSsid = pendingSsid;</code> | Merkt die tatsächlich erfolgreiche SSID im RAM für spätere Wiederverbindungsversuche. |
| 325 | <code>      savedPassword = pendingPassword;</code> | Merkt das erfolgreiche Passwort dafür ebenfalls, auch wenn der NVS-Zugriff fehlgeschlagen ist. |
| 326 | <code>      pendingPassword = "";</code> | Löscht die temporäre Versuchskopie des Passworts; die erfolgreiche RAM-Kopie bleibt für Reconnects erhalten. |
| 327 | <code>      currentState = State::Connected;</code> | Wechselt bei erfolgreicher WLAN-Anmeldung unabhängig vom Speicherergebnis auf Connected. |
| 328 | <code>      statusMessage = saved ? "Mit WLAN verbunden." : "Verbunden. Zugang konnte nicht gespeichert werden.";</code> | Zeigt bei erfolgreicher Sicherung die normale Meldung, ansonsten eine Warnung über die fehlende dauerhafte Sicherung. |
| 329 | <code>    }</code> | Schließt den in Zeile 319 geöffneten Block zu <code>if (status == WL_CONNECTED &amp;&amp; WiFi.SSID() == pendingSsid)</code> (zugehörige Deklaration/Bedingung in Zeile 318). |
| 330 | <code>    else if ((status == WL_CONNECT_FAILED &amp;&amp; millis() - operationStarted &gt;= 500) &#124;&#124;</code> | Erkennt einen expliziten Anmeldefehler erst nach mindestens 500 ms, damit ein alter Status nicht sofort den neuen Versuch beendet. |
| 331 | <code>             millis() - operationStarted &gt;= kTimeoutMs)</code> | Lässt alternativ die gesamte Anmeldung nach 20 Sekunden scheitern, auch wenn kein expliziter Fehlerstatus eintrifft. |
| 332 | <code>      failConnection("Verbindung fehlgeschlagen. Passwort und WLAN pruefen.");</code> | Übergibt beide Fehlschläge an failConnection mit einem Hinweis auf Passwort und Erreichbarkeit. |
| 333 | <code>  }</code> | Schließt den in Zeile 316 geöffneten Block zu <code>else if (currentState == State::Connecting)</code> (zugehörige Deklaration/Bedingung in Zeile 315). |
| 334 | <code>  else if (currentState == State::Connected &amp;&amp; WiFi.status() != WL_CONNECTED)</code> | Erkennt einen Verbindungsverlust, nachdem der eigene Zustand bereits Connected war. |
| 335 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 334: <code>else if (currentState == State::Connected &amp;&amp; WiFi.status() != WL_CONNECTED)</code>. |
| 336 | <code>    if (savedSsid.length())</code> | Prüft, ob für die automatische Wiederverbindung eine erfolgreiche SSID im RAM vorliegt. |
| 337 | <code>      startConnection(savedSsid, savedPassword, true);</code> | Startet damit einen automatischen Wiederverbindungsversuch, der bei Fehlschlag in die Suche übergeht. |
| 338 | <code>    else</code> | Behandelt den ungewöhnlichen Fall eines Verbindungsverlusts ohne gespeicherte erfolgreiche SSID. |
| 339 | <code>      scan();</code> | Beginnt dann direkt eine neue Netzwerksuche. |
| 340 | <code>  }</code> | Schließt den in Zeile 335 geöffneten Block zu <code>else if (currentState == State::Connected &amp;&amp; WiFi.status() != WL_CONNECTED)</code> (zugehörige Deklaration/Bedingung in Zeile 334). |
| 341 | <code>}</code> | Schließt den in Zeile 277 geöffneten Block zu <code>void chat_wifi::update()</code> (zugehörige Deklaration/Bedingung in Zeile 276). |
| 342 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „update: laufende Funkoperationen auswerten“; sie führt keine Anweisung aus. |

### scan: öffentlicher Suchauftrag

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 343 | <code>void chat_wifi::scan()</code> | Implementiert die öffentliche Anforderung einer erneuten Netzwerksuche. |
| 344 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 343: <code>void chat_wifi::scan()</code>. |
| 345 | <code>  startScan("");</code> | Ruft den internen Suchstart ohne besonderen Ergebnis-Hinweistext auf. |
| 346 | <code>}</code> | Schließt den in Zeile 344 geöffneten Block zu <code>void chat_wifi::scan()</code> (zugehörige Deklaration/Bedingung in Zeile 343). |
| 347 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „scan: öffentlicher Suchauftrag“; sie führt keine Anweisung aus. |

### connect: manuellen Auftrag prüfen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 348 | <code>bool chat_wifi::connect(const String &amp;name, const String &amp;password)</code> | Implementiert den geprüften manuellen Verbindungsauftrag; das Ergebnis bedeutet Annahme oder Ablehnung des Starts. |
| 349 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 348: <code>bool chat_wifi::connect(const String &amp;name, const String &amp;password)</code>. |
| 350 | <code>  if (currentState == State::Scanning)</code> | Prüft, ob noch gescannt wird; Suche und expliziter Verbindungsstart sollen hier nicht überlappen. |
| 351 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 350: <code>if (currentState == State::Scanning)</code>. |
| 352 | <code>    statusMessage = "Bitte die WLAN-Suche abwarten.";</code> | Meldet, dass zunächst die laufende Netzwerksuche beendet werden muss. |
| 353 | <code>    return false;</code> | Lehnt den Verbindungsauftrag ohne Änderung des laufenden Scans ab. |
| 354 | <code>  }</code> | Schließt den in Zeile 351 geöffneten Block zu <code>if (currentState == State::Scanning)</code> (zugehörige Deklaration/Bedingung in Zeile 350). |
| 355 | <code>  if (!validSsid(name))</code> | Prüft Zielnamen auf ein bis 32 Bytes und auf fehlende eingebettete Nullbytes. |
| 356 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 355: <code>if (!validSsid(name))</code>. |
| 357 | <code>    statusMessage = "WLAN-Name muss 1 bis 32 Bytes lang sein.";</code> | Setzt die Meldung für einen unzulässigen Netzwerknamen. |
| 358 | <code>    return false;</code> | Lehnt den Auftrag bereits vor jedem WiFi.begin-Aufruf ab. |
| 359 | <code>  }</code> | Schließt den in Zeile 356 geöffneten Block zu <code>if (!validSsid(name))</code> (zugehörige Deklaration/Bedingung in Zeile 355). |
| 360 | <code>  if (!validPassword(password))</code> | Prüft das Passwort auf den unterstützten Leer-, Passphrase- oder Hex-PSK-Fall. |
| 361 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 360: <code>if (!validPassword(password))</code>. |
| 362 | <code>    statusMessage = "Passwort: 8-63 Zeichen oder 64 Hex-Zeichen.";</code> | Erklärt das erwartete Eingabeformat für ein nicht leeres Passwort. |
| 363 | <code>    return false;</code> | Verhindert den Start mit einem formal ungültigen Passwort. |
| 364 | <code>  }</code> | Schließt den in Zeile 361 geöffneten Block zu <code>if (!validPassword(password))</code> (zugehörige Deklaration/Bedingung in Zeile 360). |
| 365 | <code>  for (size_t i = 0; i &lt; networksCount; ++i)</code> | Durchläuft die aktuell angebotenen Netze, um für einen bekannten Zielnamen auch Sicherheitstyp und Offenheit zu prüfen. |
| 366 | <code>    if (networks[i].ssid == name)</code> | Vergleicht den eingegebenen Namen mit der unveränderten SSID eines Listeneintrags. |
| 367 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 366: <code>if (networks[i].ssid == name)</code>. |
| 368 | <code>      if (!networks[i].supported)</code> | Prüft beim gefundenen Netz, ob dessen gemeldeter Authentifizierungstyp unterstützt ist. |
| 369 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 368: <code>if (!networks[i].supported)</code>. |
| 370 | <code>        statusMessage = "Dieser WLAN-Sicherheitstyp wird nicht unterstuetzt.";</code> | Setzt die verständliche Ablehnung eines nicht unterstützten Sicherheitstyps. |
| 371 | <code>        return false;</code> | Verhindert dessen Verbindungsversuch über diese Schnittstelle. |
| 372 | <code>      }</code> | Schließt den in Zeile 369 geöffneten Block zu <code>if (!networks[i].supported)</code> (zugehörige Deklaration/Bedingung in Zeile 368). |
| 373 | <code>      if (!networks[i].open &amp;&amp; password.length() == 0)</code> | Erkennt ein geschütztes bekanntes Netz, für das überhaupt kein Passwort angegeben wurde. |
| 374 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 373: <code>if (!networks[i].open &amp;&amp; password.length() == 0)</code>. |
| 375 | <code>        statusMessage = "Bitte ein WLAN-Passwort eingeben.";</code> | Fordert für diesen Fall eine Passworteingabe an. |
| 376 | <code>        return false;</code> | Verhindert den vorhersehbar erfolglosen Start ohne Passwort. |
| 377 | <code>      }</code> | Schließt den in Zeile 374 geöffneten Block zu <code>if (!networks[i].open &amp;&amp; password.length() == 0)</code> (zugehörige Deklaration/Bedingung in Zeile 373). |
| 378 | <code>      if (networks[i].open &amp;&amp; password.length() != 0)</code> | Erkennt das Gegenstück: Für ein bekanntes offenes Netz wurde unnötig ein Passwort eingegeben. |
| 379 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 378: <code>if (networks[i].open &amp;&amp; password.length() != 0)</code>. |
| 380 | <code>        statusMessage = "Offenes WLAN benoetigt kein Passwort.";</code> | Meldet, dass dieses offene Netz keine Passworteingabe benötigt. |
| 381 | <code>        return false;</code> | Lehnt den widersprüchlichen Auftrag vor dem Start ab. |
| 382 | <code>      }</code> | Schließt den in Zeile 379 geöffneten Block zu <code>if (networks[i].open &amp;&amp; password.length() != 0)</code> (zugehörige Deklaration/Bedingung in Zeile 378). |
| 383 | <code>      break;</code> | Beendet nach dem gefundenen SSID-Eintrag die Listenprüfung; identische SSIDs wurden bereits zusammengeführt. |
| 384 | <code>    }</code> | Schließt den in Zeile 367 geöffneten Block zu <code>if (networks[i].ssid == name)</code> (zugehörige Deklaration/Bedingung in Zeile 366). |
| 385 | <code>  return startConnection(name, password, false);</code> | Startet den validierten Auftrag als manuell; für einen nicht in der Liste stehenden Namen wurden nur die Formatprüfungen durchgeführt. |
| 386 | <code>}</code> | Schließt den in Zeile 349 geöffneten Block zu <code>bool chat_wifi::connect(const String &amp;name, const String &amp;password)</code> (zugehörige Deklaration/Bedingung in Zeile 348). |
| 387 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „connect: manuellen Auftrag prüfen“; sie führt keine Anweisung aus. |

### Zustands- und Listenabfragen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 388 | <code>chat_wifi::State chat_wifi::state() { return currentState; }</code> | Liefert den aktuellen Modulzustand unverändert an die Oberfläche. |
| 389 | <code>const String &amp;chat_wifi::message() { return statusMessage; }</code> | Liefert den Meldungsstring ohne Kopie als konstante Referenz; Aufrufer dürfen ihn nicht verändern. |
| 390 | <code>size_t chat_wifi::networkCount() { return networksCount; }</code> | Liefert die aktuell gültige Anzahl von Netzwerkeinträgen, nicht die Arraykapazität zwanzig. |
| 391 | <code>const chat_wifi::Network &amp;chat_wifi::network(size_t index)</code> | Implementiert die abgrenzte Abfrage eines Netzwerkeintrags per Index. |
| 392 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 391: <code>const chat_wifi::Network &amp;chat_wifi::network(size_t index)</code>. |
| 393 | <code>  return index &lt; networksCount ? networks[index] : emptyNetwork;</code> | Liefert bei gültigem Index das entsprechende Netz und andernfalls den konstanten leeren Ersatz, statt das Array zu überlesen. |
| 394 | <code>}</code> | Schließt den in Zeile 392 geöffneten Block zu <code>const chat_wifi::Network &amp;chat_wifi::network(size_t index)</code> (zugehörige Deklaration/Bedingung in Zeile 391). |
| 395 | <code>String chat_wifi::ssid()</code> | Implementiert die Abfrage des verbundenen beziehungsweise gerade versuchten Netzwerknamens. |
| 396 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 395: <code>String chat_wifi::ssid()</code>. |
| 397 | <code>  return currentState == State::Connected ? WiFi.SSID() : pendingSsid;</code> | Liest bei Connected die tatsächlich gemeldete SSID des Cores, in allen anderen Zuständen den pending-Zielnamen. |
| 398 | <code>}</code> | Schließt den in Zeile 396 geöffneten Block zu <code>String chat_wifi::ssid()</code> (zugehörige Deklaration/Bedingung in Zeile 395). |

## Datei: src/horse_game.cpp

Quelle: [src/horse_game.cpp](../../src/horse_game.cpp) · **232 Zeilen** · SHA-256 (LF-normalisiert): `d00296d2765cbe81064fd355f88ad02ce3cf89e4603c00ce645ce1001d92a4c5`


### Abhängigkeiten, Walletformat und interner Zustand

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#include "horse_game.h"</code> | Bindet Zustände, Clips-Konfiguration und den öffentlichen Vertrag des Pferdespiels ein. |
| 2 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Walletformat und interner Zustand“; sie führt keine Anweisung aus. |
| 3 | <code>#include &lt;Preferences.h&gt;</code> | Liefert Preferences zum Laden und dauerhaften Sichern des Karottenvorrats im ESP-NVS. |
| 4 | <code>#include &lt;initializer_list&gt;</code> | Ermöglicht die Initialisierungsliste der drei Prüfsummenwerte in der range-for-Schleife. |
| 5 | <code>#include &lt;limits&gt;</code> | Liefert numeric_limits für die größte darstellbare Karottenzahl ohne Überlauf. |
| 6 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Walletformat und interner Zustand“; sie führt keine Anweisung aus. |
| 7 | <code>namespace</code> | Beginnt den privaten Namensraum für Speicherformat und internen Animationszustand. |
| 8 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 7: <code>namespace</code>. |
| 9 | <code>  constexpr char kStorage[] = "lubo-horse";</code> | Legt lubo-horse als NVS-Namensraum dieses Spielmoduls fest. |
| 10 | <code>  constexpr char kWalletKey[] = "wallet";</code> | Legt wallet als Schlüssel für den einzigen gemeinsamen Vorratsdatensatz fest. |
| 11 | <code>  constexpr uint32_t kWalletMagic = 0x48525331;</code> | Markiert das erwartete Speicherformat mit einer festen Kennzahl, um fremde oder beschädigte Blobs abzuweisen. |
| 12 | <code>  constexpr uint32_t kWalletVersion = 1;</code> | Setzt die aktuell unterstützte Version des Wallet-Formats auf eins. |
| 13 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Walletformat und interner Zustand“; sie führt keine Anweisung aus. |
| 14 | <code>  struct Wallet</code> | Definiert die vier dauerhaft gespeicherten 32-Bit-Werte des Vorratsdatensatzes. |
| 15 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 14: <code>struct Wallet</code>. |
| 16 | <code>    uint32_t magic;</code> | Speichert die oben definierte Formatkennung im Blob. |
| 17 | <code>    uint32_t version;</code> | Speichert die Formatversion für spätere kontrollierte Änderungen am Speicheraufbau. |
| 18 | <code>    uint32_t carrots;</code> | Speichert die verfügbare Zahl Karotten als vorzeichenlose 32-Bit-Zahl. |
| 19 | <code>    uint32_t checksum;</code> | Speichert eine Prüfsumme über Kennung, Version und Karottenzahl; sie erkennt Datenfehler, ist aber keine kryptografische Signatur. |
| 20 | <code>  };</code> | Schließt den in Zeile 15 geöffneten Block zu <code>struct Wallet</code> (zugehörige Deklaration/Bedingung in Zeile 14). Das Semikolon beendet die Typdeklaration. |
| 21 | <code>  static_assert(sizeof(Wallet) == 16, "The wallet has no padding bytes.");</code> | Prüft schon beim Kompilieren, dass die vier Felder exakt 16 Byte ohne zusätzliche Paddingbytes belegen. |
| 22 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Walletformat und interner Zustand“; sie führt keine Anweisung aus. |
| 23 | <code>  horse_game::Clips clips;</code> | Hält die Bildanzahlen und Mindestbilddauer für die aktuell konfigurierte Animation im RAM. |
| 24 | <code>  horse_game::State currentState = horse_game::State::Wake;</code> | Beginnt mit dem Aufwachzustand; angezeigt und fortgeschaltet wird er erst nach open. |
| 25 | <code>  uint16_t currentFrame = 0;</code> | Speichert den nullbasierten Bildindex innerhalb des aktuellen Zustands. |
| 26 | <code>  uint32_t balance = 0;</code> | Hält den erfolgreich geladenen beziehungsweise zuletzt erfolgreich gesicherten Karottenstand. |
| 27 | <code>  uint32_t changes = 0;</code> | Hält einen Änderungszähler, mit dem der UI-Controller neue Bilder oder geänderten Speicherstatus erkennt. |
| 28 | <code>  uint32_t displayedAt = 0;</code> | Merkt den Zeitpunkt, zu dem der aktuelle Frame tatsächlich fertig angezeigt wurde. |
| 29 | <code>  bool isActive = false;</code> | Merkt, ob die Spielseite geöffnet und damit grundsätzlich aktiv ist. |
| 30 | <code>  bool isPaused = false;</code> | Trennt die vorübergehende Ruhepause vom vollständigen Schließen der Spielseite. |
| 31 | <code>  bool awaitingDisplay = false;</code> | Markiert einen angeforderten Frame, dessen Displaytransfer noch nicht bestätigt wurde. |
| 32 | <code>  bool walletLoaded = false;</code> | Merkt, ob ein gültiger bestehender oder neu angelegter Vorrat geladen wurde; ohne ihn sind Änderungen gesperrt. |
| 33 | <code>  bool storageReady = false;</code> | Hält den letzten bekannten Erfolg des Speicherzugriffs für die UI-Anzeige. |
| 34 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Walletformat und interner Zustand“; sie führt keine Anweisung aus. |

### checksum und makeWallet: prüfbarer Vorratsdatensatz

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 35 | <code>  uint32_t checksum(const Wallet &amp;wallet)</code> | Berechnet die Prüfsumme eines Wallets ohne dessen eigenes checksum-Feld einzubeziehen. |
| 36 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 35: <code>uint32_t checksum(const Wallet &amp;wallet)</code>. |
| 37 | <code>    uint32_t hash = 2166136261u;</code> | Beginnt den 32-Bit-FNV-1a-artigen Hash mit dessen festem Startwert. |
| 38 | <code>    for (uint32_t value : {wallet.magic, wallet.version, wallet.carrots})</code> | Durchläuft nacheinander Formatkennung, Version und Karottenzahl; die Prüfsumme selbst würde einen Zirkelschluss erzeugen. |
| 39 | <code>      for (unsigned byte = 0; byte &lt; 4; ++byte)</code> | Zerlegt jeden 32-Bit-Wert in vier Bytes in festgelegter Reihenfolge vom niederwertigsten zum höchstwertigen Byte. |
| 40 | <code>      {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 39: <code>for (unsigned byte = 0; byte &lt; 4; ++byte)</code>. |
| 41 | <code>        hash ^= (value &gt;&gt; (byte * 8)) &amp; 0xffu;</code> | Mischt das ausgewählte Byte per XOR in den laufenden Hash; die Maske beschränkt den Beitrag auf acht Bits. |
| 42 | <code>        hash *= 16777619u;</code> | Multipliziert im 32-Bit-Typ mit dem FNV-Faktor; der definierte unsigned-Überlauf gehört hier zum Hashverfahren. |
| 43 | <code>      }</code> | Schließt den in Zeile 40 geöffneten Block zu <code>for (unsigned byte = 0; byte &lt; 4; ++byte)</code> (zugehörige Deklaration/Bedingung in Zeile 39). |
| 44 | <code>    return hash;</code> | Gibt den aus allen zwölf Eingabebytes gebildeten Prüfwert zurück. |
| 45 | <code>  }</code> | Schließt den in Zeile 36 geöffneten Block zu <code>uint32_t checksum(const Wallet &amp;wallet)</code> (zugehörige Deklaration/Bedingung in Zeile 35). |
| 46 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „checksum und makeWallet: prüfbarer Vorratsdatensatz“; sie führt keine Anweisung aus. |
| 47 | <code>  Wallet makeWallet(uint32_t count)</code> | Erzeugt einen vollständigen, prüfbaren Vorratsdatensatz für einen gewünschten Stand. |
| 48 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 47: <code>Wallet makeWallet(uint32_t count)</code>. |
| 49 | <code>    Wallet wallet{kWalletMagic, kWalletVersion, count, 0};</code> | Initialisiert Kennung, Version und Stand; die Prüfsumme beginnt vorübergehend mit null. |
| 50 | <code>    wallet.checksum = checksum(wallet);</code> | Berechnet und übernimmt die passende Prüfsumme über die drei Nutzfelder. |
| 51 | <code>    return wallet;</code> | Gibt die fertige Wallet-Struktur als Wert an den Speichercode zurück. |
| 52 | <code>  }</code> | Schließt den in Zeile 48 geöffneten Block zu <code>Wallet makeWallet(uint32_t count)</code> (zugehörige Deklaration/Bedingung in Zeile 47). |
| 53 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „checksum und makeWallet: prüfbarer Vorratsdatensatz“; sie führt keine Anweisung aus. |

### setStorageReady: Speicherstatus an die UI melden

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 54 | <code>  void setStorageReady(bool ready)</code> | Aktualisiert das sichtbare Speicherstatusflag und zählt nur einen tatsächlichen Statuswechsel als Änderung. |
| 55 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 54: <code>void setStorageReady(bool ready)</code>. |
| 56 | <code>    if (storageReady != ready) { storageReady = ready; ++changes; }</code> | Setzt bei verändertem Speicherstatus das Flag und erhöht zugleich changes, damit die Oberfläche die Änderung bemerkt. |
| 57 | <code>  }</code> | Schließt den in Zeile 55 geöffneten Block zu <code>void setStorageReady(bool ready)</code> (zugehörige Deklaration/Bedingung in Zeile 54). |
| 58 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „setStorageReady: Speicherstatus an die UI melden“; sie führt keine Anweisung aus. |

### persist: dauerhafte Änderung vor RAM-Übernahme

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 59 | <code>  bool persist(uint32_t count)</code> | Versucht einen gewünschten Vorrat vollständig zu speichern, bevor der RAM-Stand entsprechend verändert wird. |
| 60 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 59: <code>bool persist(uint32_t count)</code>. |
| 61 | <code>    Preferences storage;</code> | Erzeugt den lokalen Preferences-Zugriff für die neue Sicherung. |
| 62 | <code>    if (!storage.begin(kStorage, false))</code> | Öffnet den Spielnamensraum schreibbar und prüft auf fehlgeschlagenen NVS-Zugriff. |
| 63 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 62: <code>if (!storage.begin(kStorage, false))</code>. |
| 64 | <code>      setStorageReady(false);</code> | Markiert die Speicherung bei Öffnungsfehler als nicht verfügbar; das kann über changes eine UI-Aktualisierung auslösen. |
| 65 | <code>      return false;</code> | Bricht ab, ohne balance auf den noch nicht gesicherten Zielwert zu setzen. |
| 66 | <code>    }</code> | Schließt den in Zeile 63 geöffneten Block zu <code>if (!storage.begin(kStorage, false))</code> (zugehörige Deklaration/Bedingung in Zeile 62). |
| 67 | <code>    const Wallet wallet = makeWallet(count);</code> | Erzeugt für den Zielstand einen vollständigen Blob mit aktueller Kennung, Version und Prüfsumme. |
| 68 | <code>    // One NVS blob keeps the entire balance record together across power loss.</code> | Dokumentiert die gemeinsame Speicherung des gesamten Datensatzes statt getrennter Felder bei einer Stromunterbrechung. |
| 69 | <code>    const bool saved = storage.putBytes(kWalletKey, &amp;wallet, sizeof(wallet)) == sizeof(wallet);</code> | Schreibt den Wallet-Blob und akzeptiert nur die vollständige Rückgabe seiner 16 Byte. |
| 70 | <code>    storage.end();</code> | Schließt den NVS-Zugriff nach dem Schreibversuch. |
| 71 | <code>    setStorageReady(saved);</code> | Übernimmt das Ergebnis auch in das über storageAvailable abfragbare Speicherstatusflag. |
| 72 | <code>    if (!saved) return false;</code> | Meldet fehlgeschlagenes Schreiben, bevor sich der bisher bestätigte RAM-Karottenstand ändert. |
| 73 | <code>    balance = count;</code> | Übernimmt erst nach erfolgreichem Schreiben den Zielstand als aktuellen balance-Wert. |
| 74 | <code>    ++changes;</code> | Erhöht den Änderungszähler für den neuen bestätigten Vorrat, zusätzlich zu einem eventuellen Speicherstatuswechsel. |
| 75 | <code>    return true;</code> | Meldet die vollständig gesicherte Vorratsänderung. |
| 76 | <code>  }</code> | Schließt den in Zeile 60 geöffneten Block zu <code>bool persist(uint32_t count)</code> (zugehörige Deklaration/Bedingung in Zeile 59). |
| 77 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „persist: dauerhafte Änderung vor RAM-Übernahme“; sie führt keine Anweisung aus. |

### frameCount und start: Phase und Bildauftrag

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 78 | <code>  uint16_t frameCount(horse_game::State state)</code> | Liefert die zur Zustandsauswahl passende konfigurierte Bildanzahl. |
| 79 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 78: <code>uint16_t frameCount(horse_game::State state)</code>. |
| 80 | <code>    using horse_game::State;</code> | Macht den Zustandstyp lokal ohne wiederholtes Namensraumpräfix verfügbar. |
| 81 | <code>    switch (state)</code> | Verzweigt nach dem gewünschten Animationszustand. |
| 82 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 81: <code>switch (state)</code>. |
| 83 | <code>      case State::Wake: return clips.wake;</code> | Gibt für Aufwachen die konfigurierte Anzahl Wake-Bilder zurück. |
| 84 | <code>      case State::Idle: return clips.idle;</code> | Gibt für Idle die konfigurierte Anzahl ruhiger Animationsbilder zurück. |
| 85 | <code>      case State::Eat: return clips.eat;</code> | Gibt für Fressen die konfigurierte Anzahl Eat-Bilder zurück. |
| 86 | <code>      case State::Happy: return clips.happy;</code> | Gibt für Freude die konfigurierte Anzahl Happy-Bilder zurück. |
| 87 | <code>    }</code> | Schließt den in Zeile 82 geöffneten Block zu <code>switch (state)</code> (zugehörige Deklaration/Bedingung in Zeile 81). |
| 88 | <code>    return 1;</code> | Liefert für einen außerhalb der Aufzählung liegenden Wert vorsichtshalber ein Bild statt null. |
| 89 | <code>  }</code> | Schließt den in Zeile 79 geöffneten Block zu <code>uint16_t frameCount(horse_game::State state)</code> (zugehörige Deklaration/Bedingung in Zeile 78). |
| 90 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „frameCount und start: Phase und Bildauftrag“; sie führt keine Anweisung aus. |
| 91 | <code>  void start(horse_game::State state)</code> | Startet einen neuen Animationszustand mit dessen erstem Frame und einem offenen Anzeigeauftrag. |
| 92 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 91: <code>void start(horse_game::State state)</code>. |
| 93 | <code>    currentState = state;</code> | Übernimmt den gewünschten Zustand als aktuelle Animationsphase. |
| 94 | <code>    currentFrame = 0;</code> | Setzt dessen Bildindex immer auf den ersten Frame zurück. |
| 95 | <code>    awaitingDisplay = true;</code> | Wartet auf echte Displaybestätigung, bevor die Laufzeit des neuen Bildes verstreichen darf. |
| 96 | <code>    ++changes;</code> | Erhöht die Revision, damit die Oberfläche diesen neu angeforderten Frame zeichnet. |
| 97 | <code>  }</code> | Schließt den in Zeile 92 geöffneten Block zu <code>void start(horse_game::State state)</code> (zugehörige Deklaration/Bedingung in Zeile 91). |
| 98 | <code>}</code> | Schließt den in Zeile 8 geöffneten Block zu <code>namespace</code> (zugehörige Deklaration/Bedingung in Zeile 7). |
| 99 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „frameCount und start: Phase und Bildauftrag“; sie führt keine Anweisung aus. |

### begin: Konfiguration, Wiederherstellung und Erstanlage

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 100 | <code>namespace horse_game</code> | Beginnt die Implementierung der im Header veröffentlichten horse_game-Funktionen. |
| 101 | <code>{</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 100: <code>namespace horse_game</code>. |
| 102 | <code>  bool begin(uint32_t initialCarrots, const Clips &amp;configuration)</code> | Initialisiert Konfiguration und Zustand und lädt einen vorhandenen Vorrat oder legt ihn einmalig mit initialCarrots an. |
| 103 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 102: <code>bool begin(uint32_t initialCarrots, const Clips &amp;configuration)</code>. |
| 104 | <code>    clips = configuration;</code> | Kopiert die übergebenen Clipanzahlen und die gewünschte Bilddauer in den internen Modulzustand. |
| 105 | <code>    if (clips.wake == 0) clips.wake = 1;</code> | Korrigiert null Aufwachbilder auf ein statisches Fallbackbild. |
| 106 | <code>    if (clips.idle == 0) clips.idle = 1;</code> | Korrigiert null Idle-Bilder auf mindestens ein Bild. |
| 107 | <code>    if (clips.eat == 0) clips.eat = 1;</code> | Korrigiert null Fressbilder auf mindestens ein Bild. |
| 108 | <code>    if (clips.happy == 0) clips.happy = 1;</code> | Korrigiert null Freudenbilder auf mindestens ein Bild. |
| 109 | <code>    if (clips.frameMs == 0) clips.frameMs = 1;</code> | Verhindert eine Bilddauer von null und setzt sie mindestens auf eine Millisekunde. |
| 110 | <code>    currentState = State::Wake;</code> | Setzt die vorbereitete Animationsphase auf Wake zurück. |
| 111 | <code>    currentFrame = 0;</code> | Beginnt im ersten Frame der Phase. |
| 112 | <code>    balance = 0;</code> | Löscht den RAM-Vorrat, bis ein gültiger dauerhafter Datensatz übernommen oder neu angelegt wurde. |
| 113 | <code>    displayedAt = 0;</code> | Setzt den bisherigen Anzeigezeitpunkt zurück; es gibt noch keinen bestätigten aktiven Frame. |
| 114 | <code>    isActive = false;</code> | Beginnt mit geschlossener Spielseite; open aktiviert sie später. |
| 115 | <code>    isPaused = false;</code> | Löscht einen eventuell alten Pausenstatus. |
| 116 | <code>    awaitingDisplay = false;</code> | Markiert noch keinen Anzeigeauftrag, weil die Seite nach begin nicht automatisch geöffnet ist. |
| 117 | <code>    walletLoaded = false;</code> | Sperrt zunächst Vorratsänderungen, bis ein gültiges Laden oder Neuanlegen gelungen ist. |
| 118 | <code>    storageReady = false;</code> | Setzt den Speicherstatus zunächst auf nicht bestätigt. |
| 119 | <code>    ++changes;</code> | Markiert die Initialisierung als Änderung für den Beobachter in der Oberfläche. |
| 120 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „begin: Konfiguration, Wiederherstellung und Erstanlage“; sie führt keine Anweisung aus. |
| 121 | <code>    Preferences storage;</code> | Erzeugt den NVS-Zugriff für Lesen oder erstmaliges Anlegen. |
| 122 | <code>    if (!storage.begin(kStorage, false)) return false;</code> | Bricht bei nicht öffnungsfähigem Speicher mit false ab; ohne bestätigten Vorrat bleibt walletLoaded false. |
| 123 | <code>    if (storage.isKey(kWalletKey))</code> | Unterscheidet einen vorhandenen Vorratsdatensatz vom erstmaligen Anlegen. |
| 124 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 123: <code>if (storage.isKey(kWalletKey))</code>. |
| 125 | <code>      Wallet wallet{};</code> | Legt einen vollständig nullinitialisierten Zielblob für den bestehenden Vorrat an. |
| 126 | <code>      const bool loaded = storage.getBytesLength(kWalletKey) == sizeof(wallet) &amp;&amp;</code> | Verlangt die exakte Größe des aktuell unterstützten Wallet-Formats. |
| 127 | <code>          storage.getBytes(kWalletKey, &amp;wallet, sizeof(wallet)) == sizeof(wallet);</code> | Liest nur bei passender Größe und verlangt alle Walletbytes; Teilinhalte gelten nicht als gültiger Stand. |
| 128 | <code>      storage.end();</code> | Schließt den NVS-Zugriff bereits vor der anschließenden Format- und Prüfsummenbewertung. |
| 129 | <code>      if (!loaded &#124;&#124; wallet.magic != kWalletMagic &#124;&#124; wallet.version != kWalletVersion &#124;&#124;</code> | Prüft vollständiges Laden, erwartete Formatkennung und unterstützte Version. |
| 130 | <code>          wallet.checksum != checksum(wallet)) return false;</code> | Prüft zusätzlich die gespeicherte Prüfsumme und bricht bei Fehler ab; der vorhandene unlesbare Blob wird nicht mit dem Startwert überschrieben. |
| 131 | <code>      balance = wallet.carrots;</code> | Übernimmt die bestätigte gespeicherte Karottenzahl; initialCarrots hat in diesem Zweig keine Wirkung. |
| 132 | <code>      walletLoaded = true;</code> | Gibt Vorratsänderungen frei, weil ein gültiger Stand geladen wurde. |
| 133 | <code>      setStorageReady(true);</code> | Markiert die dauerhafte Speicherung als verfügbar. |
| 134 | <code>      return true;</code> | Meldet die erfolgreiche Wiederherstellung und beendet begin, ohne den Startvorrat neu zu vergeben. |
| 135 | <code>    }</code> | Schließt den in Zeile 124 geöffneten Block zu <code>if (storage.isKey(kWalletKey))</code> (zugehörige Deklaration/Bedingung in Zeile 123). |
| 136 | <code>    const Wallet wallet = makeWallet(initialCarrots);</code> | Erzeugt ausschließlich beim fehlenden wallet-Schlüssel einen Datensatz mit initialCarrots. |
| 137 | <code>    const bool saved = storage.putBytes(kWalletKey, &amp;wallet, sizeof(wallet)) == sizeof(wallet);</code> | Speichert diesen vollständigen Startdatensatz und prüft die exakt geschriebene Byteanzahl. |
| 138 | <code>    storage.end();</code> | Schließt den erstmaligen Schreibzugriff. |
| 139 | <code>    if (!saved) return false;</code> | Meldet einen gescheiterten Erstschreibvorgang, ohne walletLoaded freizugeben. |
| 140 | <code>    balance = initialCarrots;</code> | Übernimmt den erfolgreich erstmalig gespeicherten Startvorrat auch in den RAM. |
| 141 | <code>    walletLoaded = true;</code> | Gibt danach Änderungen an diesem gültigen Vorrat frei. |
| 142 | <code>    setStorageReady(true);</code> | Veröffentlicht den erfolgreichen Speicherstatus für die Oberfläche. |
| 143 | <code>    return true;</code> | Bestätigt die erfolgreiche Erstanlage. |
| 144 | <code>  }</code> | Schließt den in Zeile 103 geöffneten Block zu <code>bool begin(uint32_t initialCarrots, const Clips &amp;configuration)</code> (zugehörige Deklaration/Bedingung in Zeile 102). |
| 145 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „begin: Konfiguration, Wiederherstellung und Erstanlage“; sie führt keine Anweisung aus. |

### open und close: Spielseite öffnen und schließen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 146 | <code>  void open(uint32_t now)</code> | Öffnet das Spiel unter Verwendung des vom UI-Task gelieferten Zeitstempels. |
| 147 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 146: <code>void open(uint32_t now)</code>. |
| 148 | <code>    isActive = true;</code> | Aktiviert die Animationslogik, die während geschlossener Seite nichts fortschaltet. |
| 149 | <code>    isPaused = false;</code> | Öffnen beginnt ohne Pausenstatus, auch wenn zuvor ein anderes Spielbild pausiert war. |
| 150 | <code>    displayedAt = now;</code> | Merkt den Öffnungszeitpunkt; die spätere Displaybestätigung setzt den maßgeblichen Bildzeitpunkt erneut. |
| 151 | <code>    start(State::Wake);</code> | Fordert das erste Aufwachbild an und erhöht dabei durch start die Revision. |
| 152 | <code>  }</code> | Schließt den in Zeile 147 geöffneten Block zu <code>void open(uint32_t now)</code> (zugehörige Deklaration/Bedingung in Zeile 146). |
| 153 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „open und close: Spielseite öffnen und schließen“; sie führt keine Anweisung aus. |
| 154 | <code>  void close()</code> | Schließt die Spielseite ohne Karottenverlust oder Zurücksetzen des gespeicherten Vorrats. |
| 155 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 154: <code>void close()</code>. |
| 156 | <code>    isPaused = false;</code> | Entfernt auch beim Schließen einen eventuellen Ruhepausenstatus. |
| 157 | <code>    if (!isActive) return;</code> | Kehrt bei schon geschlossenem Spiel zurück, um keine unnötige Revision zu erzeugen. |
| 158 | <code>    isActive = false;</code> | Deaktiviert die Animationsfortschaltung. |
| 159 | <code>    awaitingDisplay = false;</code> | Verwirft einen noch nicht bestätigten Frameauftrag der nicht mehr sichtbaren Seite. |
| 160 | <code>    ++changes;</code> | Markiert das Schließen als Zustandsänderung. |
| 161 | <code>  }</code> | Schließt den in Zeile 155 geöffneten Block zu <code>void close()</code> (zugehörige Deklaration/Bedingung in Zeile 154). |
| 162 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „open und close: Spielseite öffnen und schließen“; sie führt keine Anweisung aus. |

### pause und resume: Pose im Ruhemodus erhalten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 163 | <code>  void pause()</code> | Pausiert eine geöffnete Spielseite, ohne Zustand, Bildindex oder Vorrat zu verändern. |
| 164 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 163: <code>void pause()</code>. |
| 165 | <code>    if (!isActive &#124;&#124; isPaused) return;</code> | Ignoriert Pausieren bei geschlossenem oder bereits pausiertem Spiel. |
| 166 | <code>    isPaused = true;</code> | Friert die Fortschaltung über das Pausenflag ein; die UI zeichnet das Ruhebild unabhängig von der Pferderevision. |
| 167 | <code>  }</code> | Schließt den in Zeile 164 geöffneten Block zu <code>void pause()</code> (zugehörige Deklaration/Bedingung in Zeile 163). |
| 168 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „pause und resume: Pose im Ruhemodus erhalten“; sie führt keine Anweisung aus. |
| 169 | <code>  void resume()</code> | Setzt eine pausierte und weiterhin geöffnete Spielseite fort. |
| 170 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 169: <code>void resume()</code>. |
| 171 | <code>    if (!isActive &#124;&#124; !isPaused) return;</code> | Ignoriert Fortsetzen bei geschlossenem oder gar nicht pausiertem Spiel. |
| 172 | <code>    isPaused = false;</code> | Gibt die grundsätzliche Animationsfortschaltung wieder frei. |
| 173 | <code>    awaitingDisplay = true;</code> | Verlangt aber zuerst die erneute Anzeige derselben eingefrorenen Pose, bevor eine neue Bildfrist beginnen kann. |
| 174 | <code>    ++changes;</code> | Erhöht die Revision, damit die Oberfläche diesen erneuten Anzeigeauftrag erkennt. |
| 175 | <code>  }</code> | Schließt den in Zeile 170 geöffneten Block zu <code>void resume()</code> (zugehörige Deklaration/Bedingung in Zeile 169). |
| 176 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „pause und resume: Pose im Ruhemodus erhalten“; sie führt keine Anweisung aus. |

### update: bestätigte Bilder zeitgesteuert weiterschalten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 177 | <code>  void update(uint32_t now)</code> | Führt einen möglichen Animationsschritt aus; der Aufrufer soll die Funktion regelmäßig mit millis aufrufen. |
| 178 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 177: <code>void update(uint32_t now)</code>. |
| 179 | <code>    if (!isActive &#124;&#124; isPaused &#124;&#124; awaitingDisplay &#124;&#124; now - displayedAt &lt; clips.frameMs) return;</code> | Wartet bei geschlossener Seite, Pause, offenem Displayauftrag oder noch nicht verstrichener Mindestbilddauer; die unsigned-Zeitdifferenz verträgt millis-Überlauf. |
| 180 | <code>    const uint16_t count = frameCount(currentState);</code> | Ermittelt die Anzahl Frames der aktuellen Phase aus der validierten Konfiguration. |
| 181 | <code>    if (static_cast&lt;uint32_t&gt;(currentFrame) + 1 &lt; count)</code> | Prüft nach Hochstufung auf 32 Bits, ob noch ein weiterer Frame in dieser Phase vorhanden ist; die Addition soll nicht im 16-Bit-Typ überlaufen. |
| 182 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 181: <code>if (static_cast&lt;uint32_t&gt;(currentFrame) + 1 &lt; count)</code>. |
| 183 | <code>      ++currentFrame;</code> | Wechselt auf den nächsten nullbasierten Frameindex. |
| 184 | <code>      awaitingDisplay = true;</code> | Fordert dessen tatsächlichen Transfer an; weitere update-Aufrufe dürfen ihn vorher nicht überspringen. |
| 185 | <code>      ++changes;</code> | Meldet den neuen Frame durch die Revision an die Oberfläche. |
| 186 | <code>      return;</code> | Beendet diesen Schritt, ohne bereits den Übergang in die nächste Phase auszuführen. |
| 187 | <code>    }</code> | Schließt den in Zeile 182 geöffneten Block zu <code>if (static_cast&lt;uint32_t&gt;(currentFrame) + 1 &lt; count)</code> (zugehörige Deklaration/Bedingung in Zeile 181). |
| 188 | <code>    switch (currentState)</code> | Wählt nach Ablauf des letzten Bildes der Phase den nächsten Zustand. |
| 189 | <code>    {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 188: <code>switch (currentState)</code>. |
| 190 | <code>      case State::Wake: start(State::Idle); break;</code> | Wechselt nach dem letzten Aufwachbild in das erste Idle-Bild. |
| 191 | <code>      case State::Eat: start(State::Happy); break;</code> | Wechselt nach der Fressanimation in die Freudenanimation. |
| 192 | <code>      case State::Happy: start(State::Idle); break;</code> | Kehrt nach der Freudenanimation in den ruhigen Idle-Zustand zurück. |
| 193 | <code>      case State::Idle:</code> | Behandelt den Abschluss eines Idle-Durchlaufs gesondert. |
| 194 | <code>        if (count &gt; 1) start(State::Idle);</code> | Beginnt Idle bei mehreren Bildern wieder mit Frame null; so entsteht die wiederkehrende Ruheanimation. |
| 195 | <code>        else displayedAt = now; // A static fallback needs no repeated E-Ink write.</code> | Aktualisiert bei nur einem Idle-Bild lediglich die Zeit, ohne immer wieder denselben statischen Frame ins E-Paper zu schreiben. |
| 196 | <code>        break;</code> | Beendet den Idle-Zweig des switch; der nächste Schritt folgt erst in einem späteren update. |
| 197 | <code>    }</code> | Schließt den in Zeile 189 geöffneten Block zu <code>switch (currentState)</code> (zugehörige Deklaration/Bedingung in Zeile 188). |
| 198 | <code>  }</code> | Schließt den in Zeile 178 geöffneten Block zu <code>void update(uint32_t now)</code> (zugehörige Deklaration/Bedingung in Zeile 177). |
| 199 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „update: bestätigte Bilder zeitgesteuert weiterschalten“; sie führt keine Anweisung aus. |

### feed: genau eine Karotte abbuchen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 200 | <code>  bool feed(uint32_t now)</code> | Prüft und startet genau eine Fütterung; der Zeitparameter ist derzeit für eine einheitliche Aufrufschnittstelle vorhanden. |
| 201 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 200: <code>bool feed(uint32_t now)</code>. |
| 202 | <code>    (void)now;</code> | Kennzeichnet now ausdrücklich als unbenutzt, weil der maßgebliche Fressbildzeitpunkt erst durch onFrameDisplayed entsteht. |
| 203 | <code>    if (!isActive &#124;&#124; isPaused &#124;&#124; currentState != State::Idle &#124;&#124; !walletLoaded &#124;&#124; balance == 0)</code> | Verlangt aktive Seite, keine Ruhepause, Idle-Phase, gültigen geladenen Vorrat und mindestens eine verfügbare Karotte. |
| 204 | <code>      return false;</code> | Lehnt andernfalls die Fütterung ohne Animation und ohne Abbuchung ab. |
| 205 | <code>    if (!persist(balance - 1)) return false;</code> | Sichert zuerst den um eins verringerten Stand; bei Speicherfehler wird nicht gefressen und der bestätigte RAM-Stand bleibt gleich. |
| 206 | <code>    start(State::Eat);</code> | Startet erst nach erfolgreicher Abbuchung die Fressanimation bei Frame null. |
| 207 | <code>    return true;</code> | Bestätigt eine tatsächlich dauerhaft abgebuchte Karotte und angenommene Fütterung. |
| 208 | <code>  }</code> | Schließt den in Zeile 201 geöffneten Block zu <code>bool feed(uint32_t now)</code> (zugehörige Deklaration/Bedingung in Zeile 200). |
| 209 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „feed: genau eine Karotte abbuchen“; sie führt keine Anweisung aus. |

### awardCarrots: Belohnung ohne Überlauf

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 210 | <code>  bool awardCarrots(uint32_t amount)</code> | Vergibt eine Belohnung als Karottenzuwachs unabhängig davon, ob die Pferdeseite geöffnet ist. |
| 211 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 210: <code>bool awardCarrots(uint32_t amount)</code>. |
| 212 | <code>    if (!walletLoaded) return false;</code> | Verhindert Belohnungen ohne vorher erfolgreich geladenen oder angelegten Vorrat. |
| 213 | <code>    const uint32_t maximum = std::numeric_limits&lt;uint32_t&gt;::max();</code> | Bestimmt die größte darstellbare 32-Bit-Karottenzahl. |
| 214 | <code>    const uint32_t next = amount &gt; maximum - balance ? maximum : balance + amount;</code> | Prüft den verfügbaren Abstand zur Obergrenze vor der Addition und sättigt bei zu großer Belohnung auf maximum. |
| 215 | <code>    if (next == balance) return true;</code> | Meldet bei unverändertem Stand Erfolg ohne Flashschreiben, etwa bei Belohnung null oder schon maximalem Vorrat. |
| 216 | <code>    return persist(next);</code> | Delegiert eine tatsächliche Änderung an persist; true bedeutet auch hier dauerhafte Sicherung vor RAM-Übernahme. |
| 217 | <code>  }</code> | Schließt den in Zeile 211 geöffneten Block zu <code>bool awardCarrots(uint32_t amount)</code> (zugehörige Deklaration/Bedingung in Zeile 210). |
| 218 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „awardCarrots: Belohnung ohne Überlauf“; sie führt keine Anweisung aus. |

### onFrameDisplayed: echte Sichtbarkeit bestätigen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 219 | <code>  void onFrameDisplayed(uint32_t now)</code> | Übernimmt die Bestätigung der Oberfläche, dass ein angeforderter Frame tatsächlich fertig angezeigt ist. |
| 220 | <code>  {</code> | Öffnet den Block zur Deklaration/Bedingung aus Zeile 219: <code>void onFrameDisplayed(uint32_t now)</code>. |
| 221 | <code>    if (!isActive &#124;&#124; isPaused &#124;&#124; !awaitingDisplay) return;</code> | Ignoriert Bestätigungen bei unsichtbarem, pausiertem oder bereits bestätigtem Frame; doppelte Bestätigung verlängert dessen Zeit nicht. |
| 222 | <code>    displayedAt = now;</code> | Beginnt jetzt die mindestens einzuhaltende sichtbare Bilddauer mit dem übergebenen Abschlusszeitpunkt. |
| 223 | <code>    awaitingDisplay = false;</code> | Gibt nach dieser Bestätigung spätere zeitgesteuerte update-Schritte frei. |
| 224 | <code>  }</code> | Schließt den in Zeile 220 geöffneten Block zu <code>void onFrameDisplayed(uint32_t now)</code> (zugehörige Deklaration/Bedingung in Zeile 219). |
| 225 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „onFrameDisplayed: echte Sichtbarkeit bestätigen“; sie führt keine Anweisung aus. |

### Öffentliche Zustandsabfragen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 226 | <code>  State state() { return currentState; }</code> | Liefert die aktuelle Animationsphase ohne deren Zustand zu verändern. |
| 227 | <code>  uint16_t frameIndex() { return currentFrame; }</code> | Liefert den aktuellen nullbasierten Frameindex für die Auswahl der Bilddaten. |
| 228 | <code>  uint32_t carrots() { return balance; }</code> | Liefert den bestätigten Karottenstand für den Vorratszähler auf dem Display. |
| 229 | <code>  uint32_t revision() { return changes; }</code> | Liefert die Revision, mit der der UI-Controller Änderungen von Frame, Vorrat und Speicherstatus erkennt. |
| 230 | <code>  bool active() { return isActive; }</code> | Liefert das Aktivflag; ein pausiertes, geöffnetes Spiel ist dabei weiterhin aktiv. |
| 231 | <code>  bool storageAvailable() { return walletLoaded &amp;&amp; storageReady; }</code> | Verlangt sowohl einen gültigen geladenen Vorrat als auch einen erfolgreichen letzten Speicherstatus für die Verfügbarkeitsanzeige. |
| 232 | <code>}</code> | Schließt den in Zeile 101 geöffneten Block zu <code>namespace horse_game</code> (zugehörige Deklaration/Bedingung in Zeile 100). |

## Abdeckungsnachweis

Dieses Kapitel erklärt **1024 von 1024 Originalzeilen** in sieben Dateien. Jede Datei besitzt genau eine Tabellenzeile für jede fortlaufende Originalzeilennummer. Die Generierung bricht bei fehlender konkreter Logikerklärung, doppelter Erklärung oder unstimmiger Struktur ab. Der Generator liegt in [_build/build_03.py](_build/build_03.py), die maschinenlesbare Quelldateiliste mit SHA-256-Werten in [_build/03-coverage.json](_build/03-coverage.json).
