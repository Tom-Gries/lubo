# 01 – Programmeinstieg, Editor, Seitensteuerung und Renderer

[Zum Handbuch](README.md) · [Einführungstutorial](../TUTORIAL-LUBO-API.md)

Stand: 14. Dezember 2026. Die Oberfläche ist in **Editor**, **Seitensteuerung** und **Renderer** aufgeteilt. Der kleine Einstieg `src/main.cpp` verbindet die Dienste. Dieses Kapitel erklärt jede Zeile dieser aktiven Quellen, ihrer Schnittstellen, der Buildkonfiguration und der weiterhin verwendeten Ruhe-/Inbox-/Displayhilfen. Jede Tabellenzeile übernimmt den aktuellen Originalcode; SHA-256 bindet die Erklärung an diesen Dateistand.

## Wer welche Daten besitzt

| Bereich | Besitz und Aufgabe | Übergabe an andere Bereiche |
| --- | --- | --- |
| `chat_editor::Editor` | Text, Bytecursor und Kapazitätsgrenze; je eine unabhängige Instanz für Entwurf und Passwort. | Lesende Text-/Cursorabfragen und begrenzte Änderungsoperationen. Keine API-, Seiten- oder Displayentscheidung. |
| Controller `lubo_ui.cpp` | Genau ein `PageState`, Aktivitätstimer, Inbox-Lesestand, Dienstbeobachtung und Seiten-/Tastenentscheidungen. | Kurzlebiger `FrameState`: konstante Referenz auf die Seite und aktuelle Ruhe-/Ungelesenflags. |
| Renderer `lubo_renderer.cpp` | Display, 15000-Byte-Pferdepuffer, Blasenlayout, Scrollposition, Refreshhistorie und Wiederholungsfrist. | `DisplayResult{completed, horseFrameDrawn}`. Keine Inbox- oder Pferdequittung. |
| `main.cpp` | Arduino-Einstieg und Dienstreihenfolge. | Controlleraufrufe `begin`, `showInitialScreen`, `update`; keine Kopie des Seitenzustands. |

`FrameState` ist keine zweite fortlaufend synchronisierte Zustandsmaschine. Seine Seitenreferenz ist konstant, und die zwei bool-Werte beschreiben nur den aktuellen Zeichenauftrag. Der Controller bleibt der einzige verändernde Besitzer von `PageState`; der Renderer erhält keine schreibbare Editoransicht. Seine eigenen Layout- und Refreshdaten sind Darstellungszustand, keine zweite Kopie des Chatentwurfs.

```mermaid
flowchart LR
    M[main: Dienste aktualisieren] --> C[lubo_ui: Seitensteuerung]
    K[Tastaturqueue] --> C
    C --> E[Editor: Entwurf und Passwort]
    C -->|const PageState und Frameflags| R[Renderer: Layout und Display]
    R -->|DisplayResult| C
    C -->|nur bei completed| I[Inbox quittieren / Pferdeframe bestätigen]
```

## Start- und Erfolgsreihenfolge

`setup` startet Diagnose und Tastatur. `lubo_ui::begin` initialisiert danach Timer, Renderer und Pferdemodell. Erst anschließend laden `chat_api::begin` den lokalen Verlauf und `chat_wifi::begin` den Verbindungszustand. `showInitialScreen` setzt daraus die Inbox-Ausgangslage, synchronisiert Seite und Layout und zeichnet die erste Ansicht. Der Cache ist somit vor dem ersten Chatbild verfügbar.

`loop` ruft WLAN-`update`, API-`update` und Controller-`update` auf. Im Controller folgen Dienstsynchronisierung, Tasten, Ruhefrist, Pferdezeit und angeforderte Frames. Ein Enter leert den Editor nur nach `chat_api::send(...) == true`; ausstehendes Paket, Cursor und Versandbestätigung behalten ihre getrennten Bedeutungen.

`drawScreen` im Controller erfasst die eingehende Sequenz vor dem Transfer und ruft `lubo_renderer::draw` auf. Nur wenn `completed` wahr ist, bestätigt er den tatsächlich gezeichneten Pferdeframe beziehungsweise den wachen Chat. Bei zweimaligem BUSY-Fehler liefert der Renderer ein erfolgloses Ergebnis, verwaltet eine Drei-Sekunden-Frist und der Controller behält `redraw`. Das verhindert eine fälschliche Anzeigequittung und vorzeitig fortgesetzte Animation.

## Leseschlüssel und Lesereihenfolge

Lies zuerst den kurzen Einstieg, danach Editorvertrag und Controllerzustand. Folge einer Taste über `lubo_ui.cpp::handleKey`, `handleChatKey`, die Editoroperation und `chat_api::send`. Für die Anzeige geht es über `syncApi`, `updateChatLayout`, den Frameauftrag und den Renderer zurück zum Transferergebnis.

`const T &` ist ein lesender Verweis ohne umfangreiche Kopie. `String::length` und der Editorcursor zählen Bytes. `return` beendet die Funktion, `&&`/`||` verwenden Kurzschlussauswertung und `constexpr` kennzeichnet feste Werte. Reine Klammerzeilen werden mit ihrem Abschnitt erklärt; Leerzeilen trennen den Code ohne Laufzeitwirkung.


## Datei: platformio.ini

[Original öffnen](../../platformio.ini) · 22 Zeilen · SHA-256 (LF-normalisiert): `b55016971ea012bdf55e1801ea2e1f701eb67e259b4301bdbddee30d93b50775`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>[env:esp32dev]</code> | Definiert das PlatformIO-Ziel esp32dev für die aktive Arduino-Anwendung. |
| 2 | <code>platform = espressif32@6.12.0</code> | Fixiert die espressif32-Plattform auf Version 6.12.0. |
| 3 | <code>board = esp32dev</code> | Wählt das vorhandene esp32dev-Boardprofil; durch den UI-Umbau ändert sich kein Hardwareziel. |
| 4 | <code>framework = arduino</code> | Verwendet Arduino mit setup und loop als Programmeinstieg. |
| 5 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 6 | <code>build_src_filter =</code> | Beginnt die ausdrückliche Liste der zu kompilierenden Quellen unter src. |
| 7 | <code>    +&lt;main.cpp&gt;</code> | Nimmt den kleinen Programmeinstieg auf, der Dienste und Controller verkabelt. |
| 8 | <code>    +&lt;chat_editor.cpp&gt;</code> | Nimmt den eigenständigen Editor für Entwurf und Passwort auf. |
| 9 | <code>    +&lt;lubo_ui.cpp&gt;</code> | Nimmt die Seitensteuerung mit Aktivität, Inbox und Eingabeentscheidungen auf. |
| 10 | <code>    +&lt;lubo_renderer.cpp&gt;</code> | Nimmt den Renderer für Displayhardware, Layout, Scrollen und Refresh auf. |
| 11 | <code>    +&lt;chat_keyboard.cpp&gt;</code> | Nimmt den unabhängigen Tastaturtask auf. |
| 12 | <code>    +&lt;chat_wifi.cpp&gt;</code> | Nimmt die WLAN-Zustandsmaschine auf. |
| 13 | <code>    +&lt;chat_api.cpp&gt;</code> | Nimmt HTTPS-Worker, Versand und Nachrichtenpersistenz auf. |
| 14 | <code>    +&lt;chat_crypto.cpp&gt;</code> | Nimmt die Nachrichtenver- und -entschlüsselung auf. |
| 15 | <code>    +&lt;horse_game.cpp&gt;</code> | Nimmt das lokale Pferdemodell mit dauerhaftem Karottenstand auf. |
| 16 | <code>    +&lt;horse_assets.cpp&gt;</code> | Nimmt Pferdebilddaten und Decoder auf; alte LVGL-Dateien stehen weiterhin nicht in dieser Liste. |
| 17 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 18 | <code>lib_deps =</code> | Beginnt die externen Bibliotheksabhängigkeiten. |
| 19 | <code>    zinggjm/GxEPD2@1.6.9</code> | Fixiert GxEPD2 auf Version 1.6.9 für die bestehende Displayansteuerung. |
| 20 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 21 | <code>upload_port = COM7</code> | Wählt COM7 für einen ausdrücklich gestarteten Upload; Kompilieren allein lädt keine Firmware hoch. |
| 22 | <code>monitor_speed = 115200</code> | Legt 115200 Baud für die serielle Diagnose fest. |

## Datei: src/main.cpp

[Original öffnen](../../src/main.cpp) · 24 Zeilen · SHA-256 (LF-normalisiert): `dbebb6565f439d247689eb2d1c0cce89bcaec154d52cda54aaad04fce20ec87d`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#include &lt;Arduino.h&gt;</code> | Lädt Arduino-Grundtypen, String, Zeitfunktionen und serielle Diagnose. |
| 2 | <code>#include "chat_api.h"</code> | Kennt die öffentliche Schnittstelle des Chatmodells und API-Clients. |
| 3 | <code>#include "chat_keyboard.h"</code> | Kennt Tastaturereignisse und das nicht blockierende Lesen der Tastaturqueue. |
| 4 | <code>#include "chat_wifi.h"</code> | Kennt WLAN-Zustände, Netzwerkliste und Verbindungsfunktionen. |
| 5 | <code>#include "lubo_ui.h"</code> | Bindet die kleine Controller-Schnittstelle ein; main kennt keine Editor-, Layout- oder Displayinternas mehr. |
| 6 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### setup (ab Originalzeile 7)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 7 | <code>void setup()</code> | Definiert den einmaligen Arduino-Programmeinstieg. |
| 8 | <code>{</code> | Öffnet den angekündigten Block in „setup“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 9 | <code>  Serial.begin(115200);</code> | Startet serielle Diagnose mit 115200 Baud. |
| 10 | <code>  chat_keyboard::begin();</code> | Startet den unabhängigen Tastaturtask; der bool-Rückgabewert wird hier weiterhin nicht ausgewertet. |
| 11 | <code>  lubo_ui::begin();</code> | Initialisiert über den Controller Timer, Displayrenderer und Pferdemodell, bevor Netzwerkdienste starten. |
| 12 | <code>  // Restore the cache before the first frame; WLAN connects during its transfer.</code> | Dokumentiert die Startreihenfolge: Cache vor dem ersten Bild laden, WLAN während dessen Transfer verbinden lassen. |
| 13 | <code>  chat_api::begin();</code> | Lädt Chatcache und ausstehenden Versand und startet den API-Worker. |
| 14 | <code>  chat_wifi::begin();</code> | Startet die WLAN-Zustandsmaschine mit dem gespeicherten Netz oder einer neuen Suche. |
| 15 | <code>  lubo_ui::showInitialScreen();</code> | Setzt nach dem Cacheladen die Inbox-Ausgangslage und zeichnet über den Controller die erste passende Ansicht. |
| 16 | <code>}</code> | Schließt den zugehörigen Block in „setup“. |
| 17 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### loop (ab Originalzeile 18)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 18 | <code>void loop()</code> | Definiert die ständig erneut aufgerufene Arduino-Hauptschleife. |
| 19 | <code>{</code> | Öffnet den angekündigten Block in „loop“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 20 | <code>  chat_wifi::update();</code> | Lässt den WLAN-Ablauf fortschreiten, einschließlich asynchroner Scan- und Anmeldeergebnisse. |
| 21 | <code>  chat_api::update();</code> | Übernimmt API-Workerereignisse in das UI-eigene Nachrichtenmodell. |
| 22 | <code>  lubo_ui::update();</code> | Delegiert Seitensynchronisierung, Tasten, Ruhemodus, Spielzeit und angeforderte Bilder an den Controller. |
| 23 | <code>  delay(5);</code> | Gibt dem Scheduler fünf Millisekunden; Tastatur- und API-Task laufen unabhängig weiter. |
| 24 | <code>}</code> | Schließt den zugehörigen Block in „loop“. |

## Datei: include/chat_editor.h

[Original öffnen](../../include/chat_editor.h) · 33 Zeilen · SHA-256 (LF-normalisiert): `6f97a1ccc10bce6d4f594e78ea7d0a8c74ece39483930ebfec467e5abc6fc81b`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden der Editor-Klassendefinition. |
| 2 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 3 | <code>#include &lt;Arduino.h&gt;</code> | Lädt Arduino-Grundtypen, String, Zeitfunktionen und serielle Diagnose. |
| 4 | <code>#include &lt;cstddef&gt;</code> | Liefert size_t für Bytekapazität und Cursorposition. |
| 5 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 6 | <code>namespace chat_editor</code> | Bündelt den von UI und Hardware unabhängigen Editor im eigenen Namensraum. |
| 7 | <code>{</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 8 | <code>  // Byte-oriented editor for the existing ASCII keyboard. No UI or persistence.</code> | Dokumentiert die beabsichtigte Grenze: Einzelbyte-/ASCII-Eingabe ohne Darstellung und ohne dauerhafte Speicherung. |
| 9 | <code>  class Editor</code> | Definiert den gekapselten Texteditor für sowohl Chatentwurf als auch Passwort. |
| 10 | <code>  {</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 11 | <code>  public:</code> | Beginnt die öffentlich aufrufbaren Editoroperationen. |

### Editor (ab Originalzeile 12)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 12 | <code>    explicit Editor(size_t maximumBytes);</code> | Verlangt eine ausdrückliche Bytekapazität; explicit verhindert unbeabsichtigtes Erzeugen eines Editors aus einer Zahl. |
| 13 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 14 | <code>    const String &amp;text() const;</code> | Liefert den Text lesend als Referenz, damit die Darstellung keine zweite bearbeitbare Kopie benötigt. |

### cursor (ab Originalzeile 15)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 15 | <code>    size_t cursor() const;</code> | Liefert die gegen Anfang und Textende begrenzte Bytecursorposition. |

### empty (ab Originalzeile 16)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 16 | <code>    bool empty() const;</code> | Meldet leeren Text. |

### full (ab Originalzeile 17)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 17 | <code>    bool full() const;</code> | Meldet die erreichte konfigurierte Bytegrenze. |

### maximumBytes (ab Originalzeile 18)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 18 | <code>    size_t maximumBytes() const;</code> | Liefert die konfigurierte Kapazität für Aufrufer und Tests. |
| 19 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 20 | <code>    // True only when the text or cursor actually changes.</code> | Legt für die vier Änderungsoperationen fest: true wird nur bei tatsächlicher Text- oder Cursoränderung geliefert. |

### insert (ab Originalzeile 21)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 21 | <code>    bool insert(char character);</code> | Deklariert Einfügen eines einzelnen Bytes unter Einhaltung der Kapazität. |

### backspace (ab Originalzeile 22)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 22 | <code>    bool backspace();</code> | Deklariert Löschen genau eines Bytes links vom Cursor. |

### moveLeft (ab Originalzeile 23)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 23 | <code>    bool moveLeft();</code> | Deklariert einen begrenzten Cursorschritt nach links. |

### moveRight (ab Originalzeile 24)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 24 | <code>    bool moveRight();</code> | Deklariert einen begrenzten Cursorschritt nach rechts. |
| 25 | <code>    // The controller decides when a draft has been accepted or discarded.</code> | Belässt die Entscheidung über angenommene Sendung oder verworfene Eingabe ausdrücklich beim Controller. |

### clear (ab Originalzeile 26)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 26 | <code>    void clear();</code> | Deklariert das gemeinsame Leeren von Text und Cursor. |
| 27 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 28 | <code>  private:</code> | Beginnt die nur durch Editoroperationen veränderbaren privaten Felder. |
| 29 | <code>    String text_;</code> | Besitzt den einzigen Textstring dieser Editorsitzung. |
| 30 | <code>    size_t cursor_ = 0;</code> | Beginnt den Cursor bei Byteposition null. |
| 31 | <code>    size_t maximumBytes_;</code> | Speichert die beim Erzeugen festgelegte Bytekapazität. |
| 32 | <code>  };</code> | Schließt den zugehörigen Block in „clear“ und beendet die Typdefinition. |
| 33 | <code>}</code> | Schließt den zugehörigen Block in „clear“. |

## Datei: src/chat_editor.cpp

[Original öffnen](../../src/chat_editor.cpp) · 57 Zeilen · SHA-256 (LF-normalisiert): `84f807b1009d4fe69ccdab70f4ac0f6b86513f54b6ef59c9460dda7efe86d7bd`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#include "chat_editor.h"</code> | Bindet den Vertrag des wiederverwendbaren, byteorientierten Editors ein. |
| 2 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 3 | <code>#include &lt;utility&gt;</code> | Liefert std::move zum Übernehmen eines fertig aufgebauten temporären Strings. |
| 4 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 5 | <code>namespace chat_editor</code> | Beginnt den Namensraum des Editors, der weder API noch Display oder WLANzustände kennt. |
| 6 | <code>{</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 7 | <code>  Editor::Editor(size_t maximumBytes) : maximumBytes_(maximumBytes) {}</code> | Initialisiert die feste Kapazitätsgrenze; Text und Cursor beginnen durch ihre Feldinitialisierung leer beziehungsweise bei null. |
| 8 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 9 | <code>  const String &amp;Editor::text() const { return text_; }</code> | Liefert den Text lesend als Referenz, ohne eine zweite Kopie des Entwurfs anzulegen. |

### Editor::cursor (ab Originalzeile 10)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 10 | <code>  size_t Editor::cursor() const { return cursor_; }</code> | Liefert den Cursor als Byteposition innerhalb des aktuellen Textes. |

### Editor::empty (ab Originalzeile 11)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 11 | <code>  bool Editor::empty() const { return text_.length() == 0; }</code> | Meldet, ob der Text keine Bytes enthält. |

### Editor::full (ab Originalzeile 12)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 12 | <code>  bool Editor::full() const { return text_.length() &gt;= maximumBytes_; }</code> | Meldet, ob die aktuelle Bytelänge die konfigurierte Grenze erreicht oder überschreitet. |

### Editor::maximumBytes (ab Originalzeile 13)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 13 | <code>  size_t Editor::maximumBytes() const { return maximumBytes_; }</code> | Liefert die beim Erzeugen festgelegte Kapazitätsgrenze. |
| 14 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### Editor::insert (ab Originalzeile 15)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 15 | <code>  bool Editor::insert(char character)</code> | Beginnt das Einfügen eines einzelnen Bytes an der aktuellen Cursorposition. |
| 16 | <code>  {</code> | Öffnet den angekündigten Block in „Editor::insert“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 17 | <code>    if (full()) return false;</code> | Lehnt Einfügen bei erreichter Grenze ohne Text- oder Cursoränderung ab. |
| 18 | <code>    // Build separately so an allocation failure cannot destroy the draft.</code> | Begründet den temporären Aufbau: Eine fehlgeschlagene Stringallokation soll den bisherigen Entwurf erhalten. |
| 19 | <code>    String next;</code> | Legt einen zunächst leeren Kandidaten für den neuen vollständigen Text an. |
| 20 | <code>    if (!next.reserve(text_.length() + 1) &#124;&#124;</code> | Reserviert genügend Platz für den bisherigen Text plus ein neues Byte und beginnt die Fehlerkette. |
| 21 | <code>        !next.concat(text_.c_str(), cursor_) &#124;&#124;</code> | Hängt den bisherigen Textabschnitt vor dem Cursor an; ein Fehler beendet durch Kurzschluss die weitere Kette. |
| 22 | <code>        !next.concat(character) &#124;&#124;</code> | Hängt das einzufügende einzelne Zeichen an den temporären Text an. |
| 23 | <code>        !next.concat(text_.c_str() + cursor_, text_.length() - cursor_))</code> | Hängt den bisherigen Rest ab Cursor an; der bestehende Editor wird dabei noch nicht verändert. |
| 24 | <code>      return false;</code> | Meldet einen fehlgeschlagenen Reservierungs- oder Kopierschritt; alter Text und Cursor bleiben erhalten. |
| 25 | <code>    text_ = std::move(next);</code> | Übernimmt erst den vollständig erfolgreich aufgebauten Kandidaten in das Textfeld. |
| 26 | <code>    ++cursor_;</code> | Verschiebt den Cursor um genau das eingefügte Byte nach rechts. |
| 27 | <code>    return true;</code> | Bestätigt die tatsächliche Text- und Cursoränderung. |
| 28 | <code>  }</code> | Schließt den zugehörigen Block in „Editor::insert“. |
| 29 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### Editor::backspace (ab Originalzeile 30)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 30 | <code>  bool Editor::backspace()</code> | Beginnt das Löschen des Bytes unmittelbar vor dem Cursor. |
| 31 | <code>  {</code> | Öffnet den angekündigten Block in „Editor::backspace“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 32 | <code>    if (cursor_ == 0) return false;</code> | Verhindert Löschen am Anfang und damit auch den Unterlauf bei cursor minus eins. |
| 33 | <code>    text_.remove(cursor_ - 1, 1);</code> | Entfernt genau ein Byte links vom Cursor; der übrige Text rückt nach. |
| 34 | <code>    --cursor_;</code> | Rückt die Cursorposition um das gelöschte Byte nach links. |
| 35 | <code>    return true;</code> | Bestätigt die tatsächliche Löschoperation. |
| 36 | <code>  }</code> | Schließt den zugehörigen Block in „Editor::backspace“. |
| 37 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### Editor::moveLeft (ab Originalzeile 38)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 38 | <code>  bool Editor::moveLeft()</code> | Beginnt einen Cursorschritt nach links ohne Textänderung. |
| 39 | <code>  {</code> | Öffnet den angekündigten Block in „Editor::moveLeft“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 40 | <code>    if (cursor_ == 0) return false;</code> | Verhindert das Überschreiten des Textanfangs. |
| 41 | <code>    --cursor_;</code> | Verschiebt die Byteposition um eins nach links. |
| 42 | <code>    return true;</code> | Bestätigt, dass der Cursor tatsächlich bewegt wurde. |
| 43 | <code>  }</code> | Schließt den zugehörigen Block in „Editor::moveLeft“. |
| 44 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### Editor::moveRight (ab Originalzeile 45)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 45 | <code>  bool Editor::moveRight()</code> | Beginnt einen Cursorschritt nach rechts ohne Textänderung. |
| 46 | <code>  {</code> | Öffnet den angekündigten Block in „Editor::moveRight“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 47 | <code>    if (cursor_ &gt;= text_.length()) return false;</code> | Verhindert das Überschreiten des aktuellen Textendes. |
| 48 | <code>    ++cursor_;</code> | Verschiebt die Byteposition um eins nach rechts. |
| 49 | <code>    return true;</code> | Bestätigt die tatsächliche Cursorbewegung. |
| 50 | <code>  }</code> | Schließt den zugehörigen Block in „Editor::moveRight“. |
| 51 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### Editor::clear (ab Originalzeile 52)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 52 | <code>  void Editor::clear()</code> | Beginnt das ausdrückliche Leeren durch den Controller, etwa nach angenommener Sendung oder verworfener Passworteingabe. |
| 53 | <code>  {</code> | Öffnet den angekündigten Block in „Editor::clear“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 54 | <code>    text_.remove(0);</code> | Entfernt alle Textbytes ab Position null. |
| 55 | <code>    cursor_ = 0;</code> | Setzt auch den Cursor auf den Anfang des nun leeren Texts zurück. |
| 56 | <code>  }</code> | Schließt den zugehörigen Block in „Editor::clear“. |
| 57 | <code>}</code> | Schließt den zugehörigen Block in „Editor::clear“. |

## Datei: include/lubo_ui_state.h

[Original öffnen](../../include/lubo_ui_state.h) · 25 Zeilen · SHA-256 (LF-normalisiert): `62f29c728edf6af3918c573f55786b7133bf1cb3e9ac60277c2dee8dac0b7743`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden des gemeinsamen Seitenzustands. |
| 2 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 3 | <code>#include &lt;Arduino.h&gt;</code> | Lädt Arduino-Grundtypen, String, Zeitfunktionen und serielle Diagnose. |
| 4 | <code>#include "chat_api.h"</code> | Kennt die öffentliche Schnittstelle des Chatmodells und API-Clients. |
| 5 | <code>#include "chat_editor.h"</code> | Macht die beiden getrennten Editorinstanzen für Entwurf und Passwort verfügbar. |
| 6 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 7 | <code>namespace lubo_ui</code> | Ordnet Seitenaufzählung und PageState dem Controller-Namensraum zu. |
| 8 | <code>{</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 9 | <code>  // Values are also used by the existing serial device diagnostics.</code> | Dokumentiert die Beibehaltung der bisherigen Seitenwerte für serielle Geräteprüfungen. |
| 10 | <code>  enum class Screen { Scanning, Networks, Password, Connecting, Connected, Game };</code> | Definiert Such-, Netz-, Passwort-, Verbindungs-, Chat- und Spielseite in der bisherigen Reihenfolge; Connected bleibt der Name der Chatseite. |
| 11 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 12 | <code>  // Owned by the page controller. The renderer only reads this state.</code> | Legt den Datenbesitz fest: Der Controller verändert die Seite, der Renderer liest sie nur. |
| 13 | <code>  struct PageState</code> | Bündelt die sichtbaren Seitendaten statt verteilte globale Editor-/Auswahlvariablen zu verwenden. |
| 14 | <code>  {</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 15 | <code>    Screen screen = Screen::Scanning;</code> | Startet auf der Suchseite, bis die WLAN-Synchronisierung die passende tatsächliche Ansicht bestimmt. |
| 16 | <code>    uint8_t gameNumber = 1;</code> | Merkt die aktuell gewählte Spielnummer eins bis sechs, unabhängig vom Animationsmodell. |
| 17 | <code>    String notice;</code> | Besitzt den allgemeinen Hinweis der WLAN-/Einrichtungsseite. |
| 18 | <code>    String selectedSsid;</code> | Besitzt den unveränderten vollständigen gewählten WLANnamen. |
| 19 | <code>    size_t selected = 0;</code> | Merkt den Auswahlindex in der Netzwerkliste einschließlich der zusätzlichen Suchaktion. |
| 20 | <code>    String chatNotice;</code> | Besitzt den Chat-Eingabehinweis, etwa volle Nachricht oder laufende vorherige Sendung. |
| 21 | <code>    String chatBadge;</code> | Besitzt den vom Controller berechneten API-/Versandkurzstatus für die Darstellung. |
| 22 | <code>    chat_editor::Editor draft{chat_api::kMaxOutgoingBytes};</code> | Erzeugt den eigenen Chatentwurfseditor mit der aus chat_api übernommenen Grenze von 512 Bytes. |
| 23 | <code>    chat_editor::Editor password{64};</code> | Erzeugt einen unabhängigen Passworteditor mit 64 Bytes; dessen Cursor und Text werden nicht mit dem Chat geteilt. |
| 24 | <code>  };</code> | Schließt den zugehörigen Block in „Abhängigkeiten und Zustandsdefinitionen“ und beendet die Typdefinition. |
| 25 | <code>}</code> | Schließt den zugehörigen Block in „Abhängigkeiten und Zustandsdefinitionen“. |

## Datei: include/lubo_ui.h

[Original öffnen](../../include/lubo_ui.h) · 11 Zeilen · SHA-256 (LF-normalisiert): `e0db9386c435bbe85a606141123d57aa7ce2a6ec7e1fdcc76f073a5f77cbb7a9`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden der kleinen Controller-Schnittstelle. |
| 2 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 3 | <code>namespace lubo_ui</code> | Bündelt die Start- und Schleifenaufrufe der Oberfläche unter lubo_ui. |
| 4 | <code>{</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 5 | <code>  // Initialize UI/display/game before starting the API and WLAN services.</code> | Dokumentiert den Initialisierungsvertrag vor dem Start von API und WLAN. |

### begin (ab Originalzeile 6)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 6 | <code>  void begin();</code> | Deklariert Initialisierung von Timer, Renderer und Pferdemodell ohne erstes Chatbild. |
| 7 | <code>  // Restore the inbox baseline and draw once after both services begin().</code> | Erfordert die erste Anzeige erst nach Cacheladen und Dienststart, damit gespeicherte Nachrichten die Inbox-Ausgangslage bilden. |

### showInitialScreen (ab Originalzeile 8)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 8 | <code>  void showInitialScreen();</code> | Deklariert das einmalige Synchronisieren und Zeichnen dieser ersten Ansicht. |
| 9 | <code>  // Handle service changes, keys, activity, game timing and requested frames.</code> | Benennt die laufenden Controlleraufgaben: Dienständerungen, Tasten, Aktivität, Spielzeit und angeforderte Bilder. |

### update (ab Originalzeile 10)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 10 | <code>  void update();</code> | Deklariert deren regelmäßigen Aufruf aus der Arduino-Hauptschleife. |
| 11 | <code>}</code> | Schließt den zugehörigen Block in „update“. |

## Datei: src/lubo_ui.cpp

[Original öffnen](../../src/lubo_ui.cpp) · 388 Zeilen · SHA-256 (LF-normalisiert): `f40f9cf553f4c87a30472fab41db2c74c17068ba5da0c729300f44ead99de19f`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#include "lubo_ui.h"</code> | Bindet die drei öffentlichen Controlleraufrufe ein. |
| 2 | <code>#include "lubo_ui_state.h"</code> | Bindet PageState als alleinigen bearbeitbaren Seitenzustand und seine zwei Editoren ein. |
| 3 | <code>#include "lubo_renderer.h"</code> | Bindet die Rendererbefehle und die Rückmeldung über einen tatsächlich abgeschlossenen Displaytransfer ein. |
| 4 | <code>#include "lubo_activity.h"</code> | Bindet Inaktivitätstimer und Verwaltung des Nachrichtenhinweises ein. |
| 5 | <code>#include "chat_keyboard.h"</code> | Kennt Tastaturereignisse und das nicht blockierende Lesen der Tastaturqueue. |
| 6 | <code>#include "chat_wifi.h"</code> | Kennt WLAN-Zustände, Netzwerkliste und Verbindungsfunktionen. |
| 7 | <code>#include "horse_game.h"</code> | Kennt Zustände, Karottenkonto und Zeitsteuerung des Pferdespiels. |
| 8 | <code>#include "horse_assets.h"</code> | Kennt Bildabmessungen und den Decoder der Pferdeanimation. |
| 9 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 10 | <code>namespace</code> | Beginnt den privaten Bereich für Controllerzustand und Seitenentscheidungen. |
| 11 | <code>{</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 12 | <code>  using lubo_ui::Screen;</code> | Macht die gemeinsame Seitenaufzählung lokal ohne Namensraumpräfix verfügbar. |
| 13 | <code>  lubo_ui::PageState page;</code> | Legt genau einen vom Controller besessenen PageState an; der Renderer erhält später nur eine konstante Referenz darauf. |
| 14 | <code>  // Test phase: change to 5 only when the finished version is requested.</code> | Hält die ausdrückliche Testvorgabe fest: 800 bleiben erhalten, die Umstellung auf fünf erfolgt erst bei der späteren Fertigstellung. |
| 15 | <code>  constexpr uint32_t kHorseStartingCarrots = 800;</code> | Legt 800 Startkarotten für das erstmalige Anlegen fest. Ein bestehender Vorrat wird dadurch nicht aufgefüllt. |
| 16 | <code>  uint32_t observedHorseRevision = 0;</code> | Merkt die zuletzt dargestellte Spielrevision, um unveränderte Bilder zu erkennen. |
| 17 | <code>  chat_wifi::State observedState = chat_wifi::State::Error;</code> | Startwert des beobachteten WLAN-Zustands; die erste echte Zustandsübernahme wird dadurch ausgelöst. |
| 18 | <code>  String observedMessage;</code> | Merkt den letzten WLAN-Statustext zusätzlich zum Zustand. |
| 19 | <code>  bool selectedOpen = false;</code> | Merkt, ob das gewählte Netz ohne Passwort arbeitet. |
| 20 | <code>  bool ownConnectionAttempt = false;</code> | Unterscheidet eine bewusst gestartete WLAN-Anmeldung von automatischem Wiederverbinden. |
| 21 | <code>  bool redraw = true;</code> | Fordert direkt das erste Bildschirmbild an. |
| 22 | <code>  lubo_activity::SleepTimer activity;</code> | Erstellt den Inaktivitätstimer; dieser ist unabhängig von Netzwerk- oder Animationsereignissen. |
| 23 | <code>  lubo_activity::InboxTracker inbox;</code> | Erstellt den lokalen Zähler für neue und bereits dargestellte eingehende Nachrichten. |
| 24 | <code>  bool hasObservedApi = false;</code> | Kennzeichnet, ob bereits ein API-Zustand übernommen wurde. |
| 25 | <code>  uint32_t observedApiRevision = 0;</code> | Merkt die zuletzt ausgewertete Modellrevision des API-Clients. |
| 26 | <code>  uint32_t observedSentCount = 0;</code> | Merkt die Zahl lokal abgeschlossener Sendungen, um Versandbestätigungen sichtbar zu machen. |
| 27 | <code>  String observedChatBadge;</code> | Merkt den dargestellten kurzen Verbindungs-/Versandstatus. |
| 28 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### chatBadge (ab Originalzeile 29)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 29 | <code>  String chatBadge()</code> | Übersetzt technische API-Zustände in einen kurzen Bildschirmtext. |
| 30 | <code>  {</code> | Öffnet den angekündigten Block in „chatBadge“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 31 | <code>    switch (chat_api::state())</code> | Wählt anhand des lokalen API-Zustands einen Statushinweis aus. |
| 32 | <code>    {</code> | Öffnet den angekündigten Block in „chatBadge“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 33 | <code>      case chat_api::State::NotConfigured: return "Einrichtung fehlt";</code> | Fehlende oder ungültige Grundkonfiguration wird als fehlende Einrichtung gezeigt. |
| 34 | <code>      case chat_api::State::Offline: return "Offline";</code> | Ohne WLAN zeigt die UI Offline. |
| 35 | <code>      case chat_api::State::Connecting: return "Verbinden ...";</code> | Zeigt den laufenden Verbindungsaufbau. |

### chat_api::pending (ab Originalzeile 36)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 36 | <code>      case chat_api::State::Error: return chat_api::pending() ? "Senden wartet" : "Verbindung pruefen";</code> | Bei Fehlern unterscheidet der Hinweis zwischen wartendem Versand und allgemeiner Verbindungsstörung. |

### chat_api::pending (ab Originalzeile 37)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 37 | <code>      default: return chat_api::pending() ? "Sendet ..." : "";</code> | Ready und Sending nutzen den pending-Status: Sendet ... oder kein Hinweis. |
| 38 | <code>    }</code> | Schließt den zugehörigen Block in „chat_api::pending“. |
| 39 | <code>  }</code> | Schließt den zugehörigen Block in „chat_api::pending“. |
| 40 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### drawScreen (ab Originalzeile 41)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 41 | <code>  void drawScreen()</code> | Koordiniert einen angeforderten Frame und die erst nach dessen Erfolg erlaubten Modellquittungen. |
| 42 | <code>  {</code> | Öffnet den angekündigten Block in „drawScreen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 43 | <code>    const uint64_t incomingDrawnThrough = inbox.latest();</code> | Hält vor dem Zeichnen die aktuelle höchste eingehende Sequenz als zu quittierenden Schnappschuss fest. |
| 44 | <code>    const lubo_renderer::FrameState frame{page, activity.sleeping(), inbox.unread()};</code> | Erstellt einen kurzlebigen Frameauftrag aus Referenz auf page sowie den aktuellen Ruhe-/Ungelesenwerten; dies ist keine zweite dauerhafte Zustandskopie. |
| 45 | <code>    const auto result = lubo_renderer::draw(frame);</code> | Übergibt den lesenden Frameauftrag an den Renderer und erhält ausschließlich dessen Transferergebnis zurück. |
| 46 | <code>    if (!result.completed)</code> | Prüft zuerst, ob der Transfer wirklich abgeschlossen wurde; ohne Erfolg darf keine Anzeige quittiert werden. |
| 47 | <code>    {</code> | Öffnet den angekündigten Block in „drawScreen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 48 | <code>      redraw = true;</code> | Hält bei fehlgeschlagenem Transfer den Neuzeichenauftrag aufrecht, auch wenn dieser Frame direkt etwa vom WLAN-Dialog angefordert wurde. |
| 49 | <code>      return;</code> | Beendet den Fehlversuch ohne Inboxquittung und ohne Animationsbestätigung; der Renderer verwaltet die Wiederholungsfrist. |
| 50 | <code>    }</code> | Schließt den zugehörigen Block in „drawScreen“. |
| 51 | <code>    if (result.horseFrameDrawn)</code> | Prüft nach Transfererfolg zusätzlich, ob tatsächlich ein decodiertes Pferdebild enthalten war. |
| 52 | <code>    {</code> | Öffnet den angekündigten Block in „drawScreen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 53 | <code>      horse_game::onFrameDisplayed(millis());</code> | Bestätigt dem Pferdemodell erst jetzt den sichtbaren Frame und beginnt dadurch dessen Mindestanzeigezeit. |
| 54 | <code>      observedHorseRevision = horse_game::revision();</code> | Gleicht die beobachtete Pferderevision nach dieser erfolgreichen Anzeige ab. |
| 55 | <code>    }</code> | Schließt den zugehörigen Block in „drawScreen“. |
| 56 | <code>    if (!frame.resting &amp;&amp; page.screen == Screen::Connected)</code> | Beschränkt eine Inboxquittung auf den erfolgreich gezeichneten wachen Chat, nicht Spiel- oder Ruhebild. |
| 57 | <code>      inbox.acknowledge(incomingDrawnThrough);</code> | Quittiert die vor dem Transfer erfasste eingehende Sequenz; spätere neue Nachrichten bleiben als ungelesen erkennbar. |
| 58 | <code>    redraw = false;</code> | Löscht den Zeichenauftrag erst nach erfolgreich abgeschlossenem Transfer. |
| 59 | <code>  }</code> | Schließt den zugehörigen Block in „drawScreen“. |
| 60 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### syncApi (ab Originalzeile 61)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 61 | <code>  void syncApi()</code> | Überträgt Änderungen des API-Modells auf Badge, Layout und Briefsymbol. |
| 62 | <code>  {</code> | Öffnet den angekündigten Block in „syncApi“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 63 | <code>    const bool hadUnread = inbox.unread();</code> | Merkt den vorherigen Zustand des Briefsymbols. |
| 64 | <code>    inbox.observe(chat_api::newestIncomingSequence());</code> | Beobachtet die höchste bekannte eingehende Papa-Sequenz. |
| 65 | <code>    if (hadUnread != inbox.unread() &amp;&amp; (activity.sleeping() &#124;&#124; page.screen == Screen::Game))</code> | Eine Änderung des Briefsymbols auf Ruhe-/Spielseiten erfordert ein neues Bild. |
| 66 | <code>      redraw = true;</code> | Setzt dafür den Zeichenauftrag. |
| 67 | <code>    if (hasObservedApi &amp;&amp; observedApiRevision == chat_api::revision() &amp;&amp;</code> | Prüft, ob bereits ein Modell bekannt ist und dessen Revision unverändert blieb. |
| 68 | <code>        observedSentCount == chat_api::sentCount()) return;</code> | Wenn außerdem keine weitere Sendung abgeschlossen wurde, entfallen Badge-/Layoutberechnungen. |
| 69 | <code>    const String badge = chatBadge();</code> | Berechnet den aktuell sichtbaren Kurzstatus. |
| 70 | <code>    bool changed = !hasObservedApi &#124;&#124; observedChatBadge != badge;</code> | Ein erstmaliger Aufruf oder veränderter Badge zählt als sichtbare Änderung. |
| 71 | <code>    hasObservedApi = true;</code> | Merkt, dass der API-Zustand nun beobachtet wurde. |
| 72 | <code>    observedApiRevision = chat_api::revision();</code> | Speichert die ausgewertete Modellrevision. |
| 73 | <code>    observedChatBadge = badge;</code> | Speichert den ausgewerteten Kurzstatus. |
| 74 | <code>    page.chatBadge = badge;</code> | Legt den ermittelten Chat-Kurzstatus im PageState ab; der Renderer liest ihn und entscheidet nicht selbst über API-Zustände. |
| 75 | <code>    if (observedSentCount != chat_api::sentCount())</code> | Prüft, ob seit dem letzten Abgleich eine Sendung lokal abgeschlossen wurde. |
| 76 | <code>    {</code> | Öffnet den angekündigten Block in „syncApi“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 77 | <code>      observedSentCount = chat_api::sentCount();</code> | Übernimmt den aktuellen Bestätigungszähler. |
| 78 | <code>      changed = true;</code> | Erzwingt in diesem Fall eine sichtbare Aktualisierung. |
| 79 | <code>    }</code> | Schließt den zugehörigen Block in „syncApi“. |
| 80 | <code>    const bool layoutChanged = lubo_renderer::updateChatLayout();</code> | Fordert den Renderer auf, bei geändertem Nachrichtenmodell sein Layout zu erneuern; das Ergebnis meldet eine sichtbare Layoutänderung. |
| 81 | <code>    changed = changed &#124;&#124; layoutChanged;</code> | Verknüpft sichtbare Statusänderung und Layoutänderung. |
| 82 | <code>    if (!activity.sleeping() &amp;&amp; page.screen == Screen::Connected &amp;&amp; changed) redraw = true;</code> | Nur eine wache sichtbare Chatseite wird dafür neu gezeichnet; eine Spielseite bleibt stehen. |
| 83 | <code>  }</code> | Schließt den zugehörigen Block in „syncApi“. |
| 84 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### syncHorse (ab Originalzeile 85)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 85 | <code>  void syncHorse()</code> | Übernimmt sichtbare Änderungen der Pferdelogik. |
| 86 | <code>  {</code> | Öffnet den angekündigten Block in „syncHorse“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 87 | <code>    if (observedHorseRevision == horse_game::revision()) return;</code> | Ohne neue Revision gibt es keinen Anlass für eine Displayaktualisierung. |
| 88 | <code>    observedHorseRevision = horse_game::revision();</code> | Merkt die neue beobachtete Spielrevision. |
| 89 | <code>    if (!activity.sleeping() &amp;&amp; page.screen == Screen::Game &amp;&amp; page.gameNumber == 6) redraw = true;</code> | Zeichnet nur dann deswegen neu, wenn F6 gerade wach sichtbar ist. |
| 90 | <code>  }</code> | Schließt den zugehörigen Block in „syncHorse“. |
| 91 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### handleChatKey (ab Originalzeile 92)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 92 | <code>  void handleChatKey(const chat_keyboard::Event &amp;event)</code> | Verarbeitet die Eingaben, die ausschließlich die Chatseite betreffen. |
| 93 | <code>  {</code> | Öffnet den angekündigten Block in „handleChatKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 94 | <code>    using chat_keyboard::Key;</code> | Verkürzt den typisierten Tastennamen im folgenden Funktionskörper. |
| 95 | <code>    if (event.key == Key::Tab)</code> | Tab fordert neue Abrufe beziehungsweise einen früheren Versandversuch an. |
| 96 | <code>    {</code> | Öffnet den angekündigten Block in „handleChatKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 97 | <code>      page.chatNotice = "";</code> | Löscht vorherige Eingabehinweise. |
| 98 | <code>      chat_api::retry();</code> | Stellt einen Retry-Befehl in die Queue des API-Workers; hier läuft kein HTTP. |
| 99 | <code>      redraw = true;</code> | Fordert ein Bild für den aktualisierten Hinweiszustand an. |
| 100 | <code>      return;</code> | Beendet die Bearbeitung dieser Taste. |
| 101 | <code>    }</code> | Schließt den zugehörigen Block in „handleChatKey“. |
| 102 | <code>    if (event.key == Key::Up &#124;&#124; event.key == Key::Down)</code> | Hoch und runter werden als Verlaufsscrollen behandelt. |
| 103 | <code>    {</code> | Öffnet den angekündigten Block in „handleChatKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 104 | <code>      if (lubo_renderer::scrollChat(event.key == Key::Up ? -48 : 48)) redraw = true;</code> | Delegiert 48 Pixel Auf-/Abwärtsscrollen an den Renderer und fordert nur bei geänderter Position ein Bild an. |
| 105 | <code>      return;</code> | Eine Scrolltaste verändert den Entwurf nicht. |
| 106 | <code>    }</code> | Schließt den zugehörigen Block in „handleChatKey“. |
| 107 | <code>    if (event.key == Key::Character)</code> | Ein Zeichenereignis wird in den Entwurf eingefügt. |
| 108 | <code>    {</code> | Öffnet den angekündigten Block in „handleChatKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 109 | <code>      if (page.draft.full()) page.chatNotice = "Nachricht ist voll.";</code> | Prüft die Editorgrenze und zeigt bei vollem Entwurf den bisherigen Füllhinweis. |
| 110 | <code>      else if (page.draft.insert(event.character)) page.chatNotice = "";</code> | Fügt andernfalls das Zeichen über den Editor ein; nur bei erfolgreicher Änderung wird der vorherige Hinweis geleert. |
| 111 | <code>    }</code> | Schließt den zugehörigen Block in „handleChatKey“. |
| 112 | <code>    else if (event.key == Key::Backspace)</code> | Backspace löscht links vom Cursor. |
| 113 | <code>    {</code> | Öffnet den angekündigten Block in „handleChatKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 114 | <code>      page.draft.backspace();</code> | Lässt den Entwurfseditor das Byte links vom Cursor löschen; Grenzprüfung liegt im Editor selbst. |
| 115 | <code>      page.chatNotice = "";</code> | Löscht einen alten Hinweis auch nach einer Löschaktion. |
| 116 | <code>    }</code> | Schließt den zugehörigen Block in „handleChatKey“. |
| 117 | <code>    else if (event.key == Key::Left) page.draft.moveLeft();</code> | Delegiert den linken Cursorschritt an den Entwurfseditor. |
| 118 | <code>    else if (event.key == Key::Right) page.draft.moveRight();</code> | Delegiert den rechten Cursorschritt an den Entwurfseditor. |
| 119 | <code>    else if (event.key == Key::Enter)</code> | Enter ist der Sendewunsch. |
| 120 | <code>    {</code> | Öffnet den angekündigten Block in „handleChatKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 121 | <code>      if (page.draft.empty()) return;</code> | Unterdrückt das Senden eines leeren Editorinhalts. |
| 122 | <code>      if (chat_api::send(page.draft.text()))</code> | Übergibt den Text lesend an chat_api::send; erst dessen true erlaubt es, den lokalen Entwurf zu leeren. |
| 123 | <code>      {</code> | Öffnet den angekündigten Block in „handleChatKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 124 | <code>        page.draft.clear();</code> | Leert Text und Cursor zusammen über den Editor, nachdem das verschlüsselte Paket lokal angenommen wurde. |
| 125 | <code>        page.chatNotice = "";</code> | Löscht einen bisherigen Chat-Eingabehinweis. |
| 126 | <code>        syncApi();</code> | Übernimmt die gerade lokal eingefügte Pending-Nachricht in das Layout. |
| 127 | <code>        lubo_renderer::followNewest();</code> | Aktiviert nach der Modell-/Layoutaktualisierung das Folgen der neuesten Nachricht und springt zu deren unterem Rand. |
| 128 | <code>      }</code> | Schließt den zugehörigen Block in „handleChatKey“. |
| 129 | <code>      else page.chatNotice = chat_api::pending() ? "Vorherige Nachricht wird noch gesendet." : "Senden fehlgeschlagen.";</code> | Unterscheidet einen noch blockierten vorherigen Versand von einem allgemeinen Sendefehler. |
| 130 | <code>    }</code> | Schließt den zugehörigen Block in „handleChatKey“. |
| 131 | <code>    else return;</code> | Nicht zugeordnete Tasten bewirken auf der Chatseite keine Aktualisierung. |
| 132 | <code>    redraw = true;</code> | Nach einer bearbeiteten Eingabe wird die Chatansicht neu angefordert. |
| 133 | <code>  }</code> | Schließt den zugehörigen Block in „handleChatKey“. |
| 134 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### syncWifi (ab Originalzeile 135)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 135 | <code>  void syncWifi()</code> | Übersetzt WLAN-Zustände in UI-Seiten, erhält aber sichtbare Spielseiten. |
| 136 | <code>  {</code> | Öffnet den angekündigten Block in „syncWifi“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 137 | <code>    const chat_wifi::State state = chat_wifi::state();</code> | Holt den aktuellen Zustand des WLAN-Moduls. |
| 138 | <code>    if (state == observedState &amp;&amp; observedMessage == chat_wifi::message()) return;</code> | Ohne Zustands- oder Textänderung bleibt die Oberfläche unverändert. |
| 139 | <code>    const chat_wifi::State previous = observedState;</code> | Merkt den vorherigen WLAN-Zustand für Übergangsentscheidungen. |
| 140 | <code>    const bool gameVisible = page.screen == Screen::Game;</code> | Merkt, ob der Benutzer gerade eine Spielseite betrachtet. |
| 141 | <code>    observedState = state;</code> | Übernimmt den neuen beobachteten Zustand. |
| 142 | <code>    observedMessage = chat_wifi::message();</code> | Übernimmt den aktuellen Statustext. |
| 143 | <code>    switch (state)</code> | Verteilt den Zustandswechsel auf die passende UI-Reaktion. |
| 144 | <code>    {</code> | Öffnet den angekündigten Block in „syncWifi“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 145 | <code>      case chat_wifi::State::Scanning:</code> | Ein neuer Scan setzt die Oberfläche auf die Suchansicht. |
| 146 | <code>        page.screen = Screen::Scanning;</code> | Wählt die Suchseite. |
| 147 | <code>        page.selected = 0;</code> | Setzt die Netzwerkauswahl auf den ersten Eintrag zurück. |
| 148 | <code>        page.notice = "";</code> | Löscht den vorherigen Hinweis. |
| 149 | <code>        ownConnectionAttempt = false;</code> | Nach Beginn einer Suche besteht noch kein expliziter Anmeldeversuch. |
| 150 | <code>        break;</code> | Verhindert Durchfallen in den nächsten switch-Zweig. |
| 151 | <code>      case chat_wifi::State::Selecting:</code> | Eine fertige Auswahlphase soll die Netzwerkliste zeigen. |
| 152 | <code>        if (previous != state)</code> | Die Auswahl wird nur beim Eintritt in diesen Zustand neu initialisiert. |
| 153 | <code>        {</code> | Öffnet den angekündigten Block in „syncWifi“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 154 | <code>          page.screen = Screen::Networks;</code> | Wählt die Netzwerkliste als UI-Seite. |
| 155 | <code>          page.selected = 0;</code> | Startet die Auswahl am ersten Listeneintrag. |
| 156 | <code>        }</code> | Schließt den zugehörigen Block in „syncWifi“. |
| 157 | <code>        page.notice = observedMessage;</code> | Ein innerhalb des Zustands geänderter Hinweis wird trotzdem übernommen. |
| 158 | <code>        break;</code> | Beendet den Auswahlzustandszweig. |
| 159 | <code>      case chat_wifi::State::Connecting:</code> | Bei laufender WLAN-Verbindung wird zwischen automatischem und explizitem Verbinden unterschieden. |
| 160 | <code>        // Automatic reconnects keep the saved conversation visible.</code> | Dokumentiert, dass automatisches Wiederverbinden den bereits vorhandenen Chat sichtbar lassen darf. |
| 161 | <code>        // Explicit WLAN selection still uses the connection waiting page.screen.</code> | Grenzt die ausdrückliche WLAN-Auswahl ab: Dort erscheint weiterhin die Verbindungswarteseite. |
| 162 | <code>        page.screen = chat_api::messageCount() &gt; 0 &amp;&amp; !ownConnectionAttempt ?</code> | Ein vorhandener Chatcache darf bei automatischer Anmeldung sichtbar bleiben. |
| 163 | <code>            Screen::Connected : Screen::Connecting;</code> | Sonst wird das ausdrückliche Verbindungswartebild verwendet. |
| 164 | <code>        page.selectedSsid = chat_wifi::ssid();</code> | Merkt die Ziel-SSID für die Anzeige. |
| 165 | <code>        page.notice = "";</code> | Löscht alte Dialoghinweise. |
| 166 | <code>        if (previous == chat_wifi::State::Connected) ownConnectionAttempt = false;</code> | Bei Verlust einer bestehenden Verbindung bleibt die Wiederverbindung als automatisch gekennzeichnet. |
| 167 | <code>        break;</code> | Beendet den Connecting-Zweig. |
| 168 | <code>      case chat_wifi::State::Connected:</code> | Ein erfolgreicher WLAN-Verbindungszustand führt standardmäßig zur Chatseite. |
| 169 | <code>        page.screen = Screen::Connected;</code> | Wählt den Chat. |
| 170 | <code>        page.selectedSsid = chat_wifi::ssid();</code> | Übernimmt den tatsächlich verbundenen WLAN-Namen. |
| 171 | <code>        page.password.clear();</code> | Verwirft die erfolgreiche Passwort-Eingabesitzung über den Editor einschließlich Cursor; erfolgreiche WLAN-Zugangsdaten liegen im WLAN-Modul. |
| 172 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 173 | <code>        page.notice = observedMessage == "Mit WLAN verbunden." ? "" : observedMessage;</code> | Unterdrückt die normale Erfolgsmeldung, zeigt aber besondere Speicher-/Verbindungshinweise weiter. |
| 174 | <code>        ownConnectionAttempt = false;</code> | Schließt die Kennzeichnung des expliziten Anmeldeversuchs ab. |
| 175 | <code>        break;</code> | Beendet den Connected-Zweig. |
| 176 | <code>      case chat_wifi::State::Error:</code> | Bei Fehlern entscheidet der vorherige Anmeldekontext über die Rückkehrseite. |
| 177 | <code>        page.screen = previous == chat_wifi::State::Connecting &amp;&amp; ownConnectionAttempt &amp;&amp; !selectedOpen ?</code> | Ein fehlgeschlagener bewusster Versuch mit geschütztem Netz kehrt zur korrigierbaren Passworteingabe zurück. |
| 178 | <code>            Screen::Password : Screen::Networks;</code> | Alle übrigen Fehler führen zur Netzwerkliste. |
| 179 | <code>        page.notice = observedMessage;</code> | Zeigt die konkrete WLAN-Fehlermeldung. |
| 180 | <code>        ownConnectionAttempt = false;</code> | Beendet den bisherigen expliziten Verbindungsversuch. |
| 181 | <code>        break;</code> | Beendet den Error-Zweig. |
| 182 | <code>    }</code> | Schließt den zugehörigen Block in „syncWifi“. |
| 183 | <code>    if (gameVisible)</code> | Falls vorher ein Spiel sichtbar war, hat dessen Erhaltung Vorrang vor der errechneten WLAN-Seite. |
| 184 | <code>    {</code> | Öffnet den angekündigten Block in „syncWifi“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 185 | <code>      page.screen = Screen::Game;</code> | Stellt die Spielseite wieder her; gameNumber und Spielzustand wurden nicht geändert. |
| 186 | <code>      return;</code> | Ein automatischer WLAN-Wechsel soll das Spielbild nicht neu zeichnen. |
| 187 | <code>    }</code> | Schließt den zugehörigen Block in „syncWifi“. |
| 188 | <code>    if (activity.sleeping()) return;</code> | Im Ruhemodus wird das gewählte Hintergrundziel aktualisiert, aber nicht das Ruhebild ersetzt. |
| 189 | <code>    // Das bereits sichtbare Suchbild nicht noch einmal zeichnen, nur weil der</code> | Erklärt, dass ein bereits tatsächlich gezeichnetes Suchbild nicht wegen desselben Treiberzustands nochmals übertragen werden soll. |
| 190 | <code>    // WLAN-Treiber jetzt ebenfalls den Zustand Scanning meldet.</code> | Ergänzt den Bezug auf die Zustandsmeldung Scanning; die nächste Bedingung fragt den zuständigen Renderer nach der Anzeigehistorie. |
| 191 | <code>    if (page.screen != Screen::Scanning &#124;&#124; !lubo_renderer::hasDrawn(page.screen))</code> | Fordert bei anderem Ziel oder noch nicht angezeigtem Suchbild einen Frame an, ohne Rendererinterne als globale Variablen zu kennen. |
| 192 | <code>      redraw = true;</code> | Andere sichtbare Änderungen erhalten einen Zeichenauftrag. |
| 193 | <code>  }</code> | Schließt den zugehörigen Block in „syncWifi“. |
| 194 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### searchNetworks (ab Originalzeile 195)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 195 | <code>  void searchNetworks()</code> | Beginnt eine bewusste neue WLAN-Suche und räumt den bisherigen Auswahlentwurf auf. |
| 196 | <code>  {</code> | Öffnet den angekündigten Block in „searchNetworks“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 197 | <code>    page.password.clear();</code> | Leert vor neuer Suche den Passworteditor einschließlich Cursor. |
| 198 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 199 | <code>    page.selected = 0;</code> | Beginnt die nächste Auswahl am ersten Eintrag. |
| 200 | <code>    page.selectedSsid = "";</code> | Entfernt das bisher gewählte Verbindungsziel. |
| 201 | <code>    chat_wifi::scan();</code> | Stößt den asynchronen Scan im WLAN-Modul an. |
| 202 | <code>    syncWifi();</code> | Überträgt dessen neuen Zustand sofort in das UI-Modell. |
| 203 | <code>  }</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 204 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### connectSelected (ab Originalzeile 205)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 205 | <code>  void connectSelected()</code> | Beginnt die Anmeldung am aktuell gewählten WLAN mit dem Passwortentwurf. |
| 206 | <code>  {</code> | Öffnet den angekündigten Block in „connectSelected“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 207 | <code>    // Das Wartebild zuerst wirklich auf das E-Ink-Display uebertragen.</code> | Begründet die unmittelbare Zeichenanforderung vor der Anmeldung: Der Nutzer soll zuerst das Wartebild sehen. |
| 208 | <code>    page.screen = Screen::Connecting;</code> | Wählt zuerst die Warteansicht. |
| 209 | <code>    page.notice = "";</code> | Entfernt alte Hinweise. |
| 210 | <code>    drawScreen();</code> | Überträgt das Wartebild tatsächlich, bevor connect() gestartet wird. |
| 211 | <code>    if (chat_wifi::connect(page.selectedSsid, page.password.text()))</code> | Übergibt die unveränderte Ziel-SSID und den Passworteditorinhalt an das WLAN-Modul; true bedeutet gestarteten Versuch. |
| 212 | <code>    {</code> | Öffnet den angekündigten Block in „connectSelected“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 213 | <code>      ownConnectionAttempt = true;</code> | Merkt den bewusst vom Benutzer gestarteten Versuch. |
| 214 | <code>      observedState = chat_wifi::State::Connecting;</code> | Gleicht den beobachteten Zustand vor, um das Wartebild nicht sofort doppelt zu zeichnen. |
| 215 | <code>      observedMessage = chat_wifi::message();</code> | Merkt den Text des gestarteten Versuchs. |
| 216 | <code>    }</code> | Schließt den zugehörigen Block in „connectSelected“. |
| 217 | <code>    else</code> | Beginnt in „connectSelected“ die Alternative zur unmittelbar vorherigen if-Bedingung. |
| 218 | <code>    {</code> | Öffnet den angekündigten Block in „connectSelected“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 219 | <code>      page.screen = selectedOpen ? Screen::Networks : Screen::Password;</code> | Ein sofort abgewiesener Start führt bei offenen Netzen zur Liste, sonst zum Passwort. |
| 220 | <code>      page.notice = chat_wifi::message();</code> | Übernimmt die unmittelbare Ablehnungsursache. |
| 221 | <code>      observedMessage = page.notice;</code> | Hält beobachteten WLAN-Text und Hinweis konsistent. |
| 222 | <code>      redraw = true;</code> | Fordert die Fehlerdarstellung an. |
| 223 | <code>    }</code> | Schließt den zugehörigen Block in „connectSelected“. |
| 224 | <code>  }</code> | Schließt den zugehörigen Block in „connectSelected“. |
| 225 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### handleKey (ab Originalzeile 226)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 226 | <code>  void handleKey(const chat_keyboard::Event &amp;event)</code> | Zentraler Verteiler aller Tastaturereignisse einschließlich Aufwecken und Seitenwechsel. |
| 227 | <code>  {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 228 | <code>    using chat_keyboard::Key;</code> | Macht den Tastenenum innerhalb dieser Funktion kürzer verwendbar. |
| 229 | <code>    const bool wasResting = activity.sleeping();</code> | Merkt den Ruhemodus vor der Taste. |
| 230 | <code>    if (activity.onKey(millis(), event.repeated))</code> | Der Aktivitätstimer entscheidet zuerst, ob die Taste nur zum Wecken/Unterdrücken dient. |
| 231 | <code>    {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 232 | <code>      if (wasResting &amp;&amp; !activity.sleeping())</code> | Nur ein echter Übergang von Ruhe zu Wach löst den Aufweckablauf aus. |
| 233 | <code>      {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 234 | <code>        chat_api::setRestMode(false);</code> | Stellt den Nachrichtenzeitplan wieder auf Wachmodus mit sofortigem Abruf. |
| 235 | <code>        horse_game::resume();</code> | Setzt eine pausierte Pferdepose fort. |
| 236 | <code>        redraw = true;</code> | Fordert die zuletzt gewählte Seite neu an. |
| 237 | <code>        Serial.println("Display rest: wake.");</code> | Protokolliert den Wachwechsel ohne Tastaturinhalt. |
| 238 | <code>      }</code> | Schließt den zugehörigen Block in „handleKey“. |
| 239 | <code>      return; // The wake press and its held-key repeats perform no chat/game action.</code> | Verbraucht den Aufwecktastendruck und seine Wiederholungen vollständig. |
| 240 | <code>    }</code> | Schließt den zugehörigen Block in „handleKey“. |
| 241 | <code>    if (event.key == Key::Activity) return;</code> | Reine Aktivität, etwa Shift oder Fn, hält wach, hat aber keine zusätzliche UI-Aktion. |
| 242 | <code>    uint8_t requestedGame = 0;</code> | Null bedeutet zunächst: keine Spielseite angefordert. |
| 243 | <code>    switch (event.key)</code> | Übersetzt Funktionstasten in eine Spielnummer. |
| 244 | <code>    {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 245 | <code>      case Key::F1: requestedGame = 1; break;</code> | F1 fordert Spielseite 1 an. |
| 246 | <code>      case Key::F2: requestedGame = 2; break;</code> | F2 fordert Spielseite 2 an. |
| 247 | <code>      case Key::F3: requestedGame = 3; break;</code> | F3 fordert Spielseite 3 an. |
| 248 | <code>      case Key::F4: requestedGame = 4; break;</code> | F4 fordert Spielseite 4 an. |
| 249 | <code>      case Key::F5: requestedGame = 5; break;</code> | F5 fordert Spielseite 5 an. |
| 250 | <code>      case Key::F6: requestedGame = 6; break;</code> | F6 fordert das Pferdespiel an. |
| 251 | <code>      default: break;</code> | Alle übrigen Tasten lassen requestedGame bei null. |
| 252 | <code>    }</code> | Schließt den zugehörigen Block in „handleKey“. |
| 253 | <code>    if (requestedGame)</code> | Eine gesetzte Spielnummer wird vor den übrigen Seiteneingaben bearbeitet. |
| 254 | <code>    {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 255 | <code>      if (page.screen != Screen::Game &#124;&#124; page.gameNumber != requestedGame)</code> | Ein bereits geöffnetes identisches Spiel wird nicht neu gestartet. |
| 256 | <code>      {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 257 | <code>        horse_game::close();</code> | Schließt gegebenenfalls das bisherige Pferdespiel, bevor eine andere Seite geöffnet wird. |
| 258 | <code>        page.gameNumber = requestedGame;</code> | Merkt die Zielspielnummer. |
| 259 | <code>        page.screen = Screen::Game;</code> | Wählt die allgemeine Spielseite. |
| 260 | <code>        if (page.gameNumber == 6) horse_game::open(millis());</code> | F6 startet das Pferd mit der Aufwachanimation und aktueller Millisekundenzeit. |
| 261 | <code>        redraw = true;</code> | Fordert die neue Seite an. |
| 262 | <code>      }</code> | Schließt den zugehörigen Block in „handleKey“. |
| 263 | <code>      return;</code> | Die Funktionstaste hat ihre Aufgabe erledigt. |
| 264 | <code>    }</code> | Schließt den zugehörigen Block in „handleKey“. |
| 265 | <code>    if (page.screen == Screen::Game)</code> | Auf einer Spielseite gelten nur Rückkehr und gegebenenfalls Füttern. |
| 266 | <code>    {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 267 | <code>      if (event.key == Key::Escape)</code> | Escape beendet die Spielansicht. |
| 268 | <code>      {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 269 | <code>        horse_game::close();</code> | Schließt eine laufende Pferdeanimation. |
| 270 | <code>        page.screen = Screen::Connected;</code> | Wählt den Chat, ohne Entwurf oder Verlauf zurückzusetzen. |
| 271 | <code>        redraw = true;</code> | Fordert den Chat als neues Bild an. |
| 272 | <code>      }</code> | Schließt den zugehörigen Block in „handleKey“. |
| 273 | <code>      else if (page.gameNumber == 6 &amp;&amp; event.key == Key::Character &amp;&amp;</code> | Füttern beginnt nur auf F6 mit einem Zeichenereignis. |
| 274 | <code>               event.character == ' ' &amp;&amp; !event.repeated)</code> | Das Zeichen muss ein Leerzeichen aus einem frischen Tastendruck sein, nicht die automatische Wiederholung. |
| 275 | <code>      {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 276 | <code>        if (horse_game::feed(millis())) redraw = true;</code> | Nur eine erfolgreich dauerhaft abgebuchte Fütterung fordert einen neuen Frame an. |
| 277 | <code>      }</code> | Schließt den zugehörigen Block in „handleKey“. |
| 278 | <code>      return;</code> | Alle anderen Spieltasten verändern weder WLAN noch Chat. |
| 279 | <code>    }</code> | Schließt den zugehörigen Block in „handleKey“. |
| 280 | <code>    if (page.screen == Screen::Scanning) return;</code> | Während der laufenden Suche werden die übrigen normalen Dialogtasten ignoriert. |
| 281 | <code>    if (event.key == Key::Escape)</code> | Escape hat in WLAN-/Chatansichten eine vom Kontext abhängige Rückwirkung. |
| 282 | <code>    {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 283 | <code>      if (page.screen == Screen::Password)</code> | In der Passwortseite kehrt Escape nur zur vorhandenen Netzwerkliste zurück. |
| 284 | <code>      {</code> | Öffnet den angekündigten Block in „handleKey“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 285 | <code>        page.password.clear();</code> | Verwirft beim Verlassen der Passwortseite Text und Cursor des Passworteditors gemeinsam. |
| 286 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 287 | <code>        page.notice = "";</code> | Entfernt den alten Dialoghinweis. |
| 288 | <code>        page.screen = Screen::Networks;</code> | Zeigt wieder die aktuelle Netzwerkliste. |
| 289 | <code>        redraw = true;</code> | Fordert dafür ein neues Bild an. |
| 290 | <code>      }</code> | Schließt den zugehörigen Block in „handleKey“. |

### searchNetworks (ab Originalzeile 291)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 291 | <code>      else searchNetworks();</code> | In den übrigen zulässigen Seiten stößt Escape eine neue Netzwerksuche an. |
| 292 | <code>      return;</code> | Escape wird danach nicht zusätzlich als Chat- oder Texteingabe verarbeitet. |
| 293 | <code>    }</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 294 | <code>    if (page.screen == Screen::Connecting) return;</code> | Während eines Verbindungsversuchs sind normale Tasten gesperrt; Escape wurde vorher behandelt. |
| 295 | <code>    if (page.screen == Screen::Connected) { handleChatKey(event); return; }</code> | Auf der Chatseite übernimmt der eigene Eingabehandler den Rest. |
| 296 | <code>    if (page.screen == Screen::Networks)</code> | Die Auswahlseite interpretiert die Pfeile als Netzwerknavigation. |
| 297 | <code>    {</code> | Öffnet den angekündigten Block in „searchNetworks“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 298 | <code>      const size_t count = chat_wifi::networkCount();</code> | Holt die Zahl echter Netzwerke; Index count gehört dem zusätzlichen Suchbefehl. |
| 299 | <code>      if (event.key == Key::Up) page.selected = page.selected == 0 ? count : page.selected - 1;</code> | Hoch läuft vom ersten Eintrag zum zusätzlichen letzten Suchbefehl zyklisch weiter. |
| 300 | <code>      else if (event.key == Key::Down) page.selected = (page.selected + 1) % (count + 1);</code> | Runter läuft modulo count+1 über Netze und Suchbefehl. |
| 301 | <code>      else if (event.key == Key::Enter)</code> | Enter bestätigt den ausgewählten Listeneintrag. |
| 302 | <code>      {</code> | Öffnet den angekündigten Block in „searchNetworks“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 303 | <code>        if (page.selected == count) { searchNetworks(); return; }</code> | Der zusätzliche letzte Eintrag startet statt einer Anmeldung eine neue Suche. |
| 304 | <code>        const chat_wifi::Network &amp;network = chat_wifi::network(page.selected);</code> | Holt das ausgewählte echte Netzwerk per Referenz. |
| 305 | <code>        if (!network.supported)</code> | Prüft, ob dessen Verschlüsselungs-/Anmeldemethode unterstützt wird. |
| 306 | <code>          page.notice = "Dieses WLAN wird nicht unterstuetzt. Anderes WLAN waehlen.";</code> | Zeigt bei ungeeignetem Netz einen Hinweis, ohne einen Verbindungsversuch zu beginnen. |
| 307 | <code>        else</code> | Beginnt in „searchNetworks“ die Alternative zur unmittelbar vorherigen if-Bedingung. |
| 308 | <code>        {</code> | Öffnet den angekündigten Block in „searchNetworks“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 309 | <code>          page.selectedSsid = network.ssid;</code> | Speichert die vollständige unveränderte SSID als Ziel. |
| 310 | <code>          selectedOpen = network.open;</code> | Merkt, ob dafür ein Passwortdialog erforderlich ist. |
| 311 | <code>          page.password.clear();</code> | Beginnt für ein neu gewähltes Netzwerk mit einem leeren Passworteditor. |
| 312 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 313 | <code>          page.notice = "";</code> | Löscht alte Hinweise. |
| 314 | <code>          if (selectedOpen) { connectSelected(); return; }</code> | Bei einem offenen WLAN startet die Anmeldung sofort. |
| 315 | <code>          page.screen = Screen::Password;</code> | Bei geschütztem WLAN öffnet sich die Passworteingabe. |
| 316 | <code>        }</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 317 | <code>      }</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 318 | <code>      else return;</code> | Unbekannte Tasten auf der Liste lösen keinen Refresh aus. |
| 319 | <code>      redraw = true;</code> | Eine Auswahländerung oder Meldung erhält einen Zeichenauftrag. |
| 320 | <code>    }</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 321 | <code>    else if (page.screen == Screen::Password)</code> | Die Passwortseite hat einen eigenen Editorzustand. |
| 322 | <code>    {</code> | Öffnet den angekündigten Block in „searchNetworks“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 323 | <code>      if (event.key == Key::Character)</code> | Zeichenereignisse sollen in das Passwort eingefügt werden. |
| 324 | <code>      {</code> | Öffnet den angekündigten Block in „searchNetworks“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 325 | <code>        if (page.password.full()) page.notice = "Maximal 64 Zeichen.";</code> | Prüft das 64-Byte-Editorlimit und setzt bei voller Eingabe den bestehenden Begrenzungshinweis. |
| 326 | <code>        else</code> | Beginnt in „searchNetworks“ die Alternative zur unmittelbar vorherigen if-Bedingung. |
| 327 | <code>        {</code> | Öffnet den angekündigten Block in „searchNetworks“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 328 | <code>          page.password.insert(event.character);</code> | Fügt ein Passwortzeichen über den Editor ein; dessen unveränderte Eingabe bleibt bei Allokationsfehler erhalten. |
| 329 | <code>          page.notice = "";</code> | Löscht einen zuvor angezeigten Eingabefehler. |
| 330 | <code>        }</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 331 | <code>      }</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 332 | <code>      else if (event.key == Key::Backspace)</code> | Backspace wird separat behandelt. |
| 333 | <code>      {</code> | Öffnet den angekündigten Block in „searchNetworks“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 334 | <code>        page.password.backspace();</code> | Delegiert Rückwärtslöschen an den Passworteditor statt Text und Cursor getrennt zu verwalten. |
| 335 | <code>        page.notice = "";</code> | Löscht den alten Hinweis nach einer Löschaktion. |
| 336 | <code>      }</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 337 | <code>      else if (event.key == Key::Left) page.password.moveLeft();</code> | Bewegt den Passwortcursor mit der Editor-Grenzprüfung nach links. |
| 338 | <code>      else if (event.key == Key::Right) page.password.moveRight();</code> | Bewegt den Passwortcursor mit der Editor-Grenzprüfung nach rechts. |
| 339 | <code>      else if (event.key == Key::Enter) { connectSelected(); return; }</code> | Enter zeigt das Wartebild und startet die Anmeldung mit den aktuellen Daten. |
| 340 | <code>      else return;</code> | Nicht zugeordnete Tasten verlassen den Handler ohne Zeichenauftrag. |
| 341 | <code>      redraw = true;</code> | Änderungen im Passworteditor müssen als neue Sternchen-/Cursordarstellung erscheinen. |
| 342 | <code>    }</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 343 | <code>  }</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 344 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 345 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 346 | <code>}</code> | Schließt den zugehörigen Block in „searchNetworks“. |
| 347 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 348 | <code>namespace lubo_ui</code> | Beginnt die Implementierung der öffentlich aus main aufgerufenen Controllerfunktionen. |
| 349 | <code>{</code> | Öffnet den angekündigten Block in „searchNetworks“; die Schlussklammer beendet dessen Gültigkeitsbereich. |

### begin (ab Originalzeile 350)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 350 | <code>  void begin()</code> | Initialisiert Controllergrundlagen, Renderer und Pferdemodell vor dem Start der API- und WLAN-Dienste. |
| 351 | <code>  {</code> | Öffnet den angekündigten Block in „begin“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 352 | <code>    activity.begin(millis());</code> | Startet den Aktivitätstimer mit der aktuellen Zeit, bevor das erste Bild angefordert wird. |
| 353 | <code>    lubo_renderer::begin();</code> | Startet den Renderer mit dessen SPI- und Displayinitialisierung; die Pins bleiben in dessen Modul gekapselt. |

### horseClips (ab Originalzeile 354)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 354 | <code>    const horse_game::Clips horseClips(</code> | Beginnt die Konfiguration der vier Animationsclips aus dem vorhandenen Assetpaket. |
| 355 | <code>        horse_assets::frameCount(horse_game::State::Wake),</code> | Fragt die tatsächlich exportierte Bildanzahl für Aufwachen ab. |
| 356 | <code>        horse_assets::frameCount(horse_game::State::Idle),</code> | Fragt die Bildanzahl für die ruhige Idle-Schleife ab. |
| 357 | <code>        horse_assets::frameCount(horse_game::State::Eat),</code> | Fragt die Bildanzahl für das Fressen ab. |
| 358 | <code>        horse_assets::frameCount(horse_game::State::Happy), 500);</code> | Ergänzt die Freudenbildanzahl und setzt die Mindestanzeigezeit je tatsächlich übertragenem Frame auf 500 ms. |
| 359 | <code>    if (!horse_game::begin(kHorseStartingCarrots, horseClips))</code> | Lädt oder erzeugt den dauerhaften Karottenstand mit weiterhin 800 Teststartkarotten und der ermittelten Clipkonfiguration. |
| 360 | <code>      Serial.println("Horse game: wallet unavailable.");</code> | Protokolliert eine fehlgeschlagene Vorratsinitialisierung; ein vorhandener beschädigter Datensatz wird im Spielmodul erhalten. |
| 361 | <code>  }</code> | Schließt den zugehörigen Block in „horseClips“. |
| 362 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### showInitialScreen (ab Originalzeile 363)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 363 | <code>  void showInitialScreen()</code> | Setzt nach gestarteter API und gestartetem WLAN die lokale Ausgangslage und fordert das erste Bild an. |
| 364 | <code>  {</code> | Öffnet den angekündigten Block in „showInitialScreen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 365 | <code>    inbox.begin(chat_api::newestIncomingSequence());</code> | Setzt die höchste aus dem Cache bekannte Eingangssequenz als schon bekannte Inbox-Ausgangslage, damit der Neustart keinen falschen Briefhinweis erzeugt. |
| 366 | <code>    syncWifi();</code> | Übernimmt den vom gestarteten WLAN-Modul bereits bekannten Zustand in die passende Seite. |
| 367 | <code>    syncApi();</code> | Übernimmt Cache, Chatstatus und Layout vor dem ersten Bild. |
| 368 | <code>    drawScreen();</code> | Zeichnet die erste passende Seite über denselben erfolgsgeprüften Controllerpfad wie spätere Frames. |
| 369 | <code>  }</code> | Schließt den zugehörigen Block in „showInitialScreen“. |
| 370 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### update (ab Originalzeile 371)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 371 | <code>  void update()</code> | Führt die Controllerarbeit nach den WLAN- und API-update-Aufrufen von main aus. |
| 372 | <code>  {</code> | Öffnet den angekündigten Block in „update“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 373 | <code>    syncWifi();</code> | Übersetzt neue WLANzustände in die passende Seite beziehungsweise sichtbare Hinweise. |
| 374 | <code>    syncApi();</code> | Übernimmt neue API-Revisionen in Badge, Briefstatus und Chatlayout. |
| 375 | <code>    chat_keyboard::Event event;</code> | Legt das lokale Ziel für das nächste aus der Tastaturqueue entnommene Ereignis an. |
| 376 | <code>    while (chat_keyboard::read(event)) handleKey(event);</code> | Verarbeitet alle momentan verfügbaren Tastaturereignisse über die zentrale Seitensteuerung. |
| 377 | <code>    if (activity.update(millis()))</code> | Prüft unabhängig von Empfang und Animation, ob die Fünf-Minuten-Frist ohne frischen Tastendruck erreicht wurde. |
| 378 | <code>    {</code> | Öffnet den angekündigten Block in „update“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 379 | <code>      chat_api::setRestMode(true);</code> | Meldet dem API-Worker den Ruhemodus, damit dessen längerer Abrufabstand beginnt. |
| 380 | <code>      horse_game::pause();</code> | Friert die aktuelle Pferdepose ein, ohne Vorrat oder Animationsphase zurückzusetzen. |
| 381 | <code>      redraw = true;</code> | Fordert nach neu erkanntem Ruheeintritt das Ruhebild an; Timer und Inbox bleiben im Controller. |
| 382 | <code>      Serial.println("Display rest: sleep.");</code> | Protokolliert den Eintritt in den Displayruhemodus. |
| 383 | <code>    }</code> | Schließt den zugehörigen Block in „update“. |
| 384 | <code>    horse_game::update(millis());</code> | Lässt das Pferdemodell nach Anzeigequittung und Mindestbilddauer seinen nächsten Frame oder Zustand wählen. |
| 385 | <code>    syncHorse();</code> | Übersetzt eine neue Pferderevision bei sichtbarer Spielseite in eine Zeichenanforderung. |
| 386 | <code>    if (redraw &amp;&amp; lubo_renderer::ready(millis())) drawScreen();</code> | Zeichnet bei offenem Auftrag erst, wenn die ausschließlich im Renderer verwaltete Display-Wiederholungsfrist abgelaufen ist. |
| 387 | <code>  }</code> | Schließt den zugehörigen Block in „update“. |
| 388 | <code>}</code> | Schließt den zugehörigen Block in „update“. |

## Datei: include/lubo_renderer.h

[Original öffnen](../../include/lubo_renderer.h) · 31 Zeilen · SHA-256 (LF-normalisiert): `3d849855f96de01b110a743b8fd2834ffad0dbd5d915e883e78fdc5eef958a49`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden der Renderer-Schnittstelle. |
| 2 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 3 | <code>#include "lubo_ui_state.h"</code> | Bindet den gemeinsamen Seitenzustand ein, ohne einen zweiten Seitenbesitzer anzulegen. |
| 4 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 5 | <code>namespace lubo_renderer</code> | Bündelt die Anzeigeoperationen unter lubo_renderer. |
| 6 | <code>{</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 7 | <code>  // Rest/unread are a snapshot, not another mutable copy of controller state.</code> | Stellt ausdrücklich klar, dass Ruhe- und Ungelesenflags nur den aktuellen Frame beschreiben und keine weiteren dauerhaften Zustandsautomaten sind. |
| 8 | <code>  struct FrameState</code> | Definiert den kurzlebigen lesenden Auftrag für genau einen Frame. |
| 9 | <code>  {</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 10 | <code>    const lubo_ui::PageState &amp;page;</code> | Verweist konstant auf den vom Controller besessenen PageState; Texte und Editoren werden nicht kopiert und nicht verändert. |
| 11 | <code>    bool resting;</code> | Speichert den zum Aufrufzeitpunkt erfassten Ruhezustand für die Bildauswahl. |
| 12 | <code>    bool unread;</code> | Speichert, ob auf diesem Frame der Briefhinweis erscheinen soll. |
| 13 | <code>  };</code> | Schließt den zugehörigen Block in „Abhängigkeiten und Zustandsdefinitionen“ und beendet die Typdefinition. |
| 14 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 15 | <code>  struct DisplayResult</code> | Definiert die Rückmeldung des Renderers, getrennt von jeglicher Veränderung des Controller- oder Pferdemodells. |
| 16 | <code>  {</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 17 | <code>    bool completed;</code> | Meldet, ob der Frame tatsächlich ohne verbleibenden BUSY-Fehler übertragen wurde. |
| 18 | <code>    bool horseFrameDrawn;</code> | Meldet zusätzlich, ob ein decodiertes Pferdebild Teil dieses Frames war. |

### DisplayResult (ab Originalzeile 19)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 19 | <code>    constexpr DisplayResult(bool success = false, bool horse = false)</code> | Definiert ein standardmäßig erfolgloses Ergebnis; leeres return {} darf keine Anzeige bestätigen. |

### completed (ab Originalzeile 20)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 20 | <code>        : completed(success), horseFrameDrawn(horse) {}</code> | Initialisiert beide Ergebnisfelder aus den Argumenten ohne weitere Nebenwirkung. |
| 21 | <code>  };</code> | Schließt den zugehörigen Block in „completed“ und beendet die Typdefinition. |
| 22 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 23 | <code>  // All calls belong to the UI task; begin() also initializes display SPI.</code> | Beschränkt alle Aufrufe auf den UI-Task und ordnet die SPI-Initialisierung dem Renderer zu. |

### begin (ab Originalzeile 24)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 24 | <code>  void begin();</code> | Deklariert die Initialisierung von SPI und Panel. |

### updateChatLayout (ab Originalzeile 25)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 25 | <code>  bool updateChatLayout();</code> | Deklariert das Erneuern des im Renderer besessenen Chatlayouts; true bedeutet sichtbare Layoutänderung. |

### scrollChat (ab Originalzeile 26)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 26 | <code>  bool scrollChat(int32_t delta);</code> | Deklariert eine begrenzte Pixelbewegung des Chatverlaufs und meldet tatsächliche Bewegung. |

### followNewest (ab Originalzeile 27)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 27 | <code>  void followNewest();</code> | Deklariert das Folgen des neuesten Chatbeitrags und Springen zum unteren Rand. |

### ready (ab Originalzeile 28)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 28 | <code>  bool ready(uint32_t now);</code> | Deklariert die Prüfung der rendererinternen Wiederholungsfrist nach Displayfehlern. |

### hasDrawn (ab Originalzeile 29)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 29 | <code>  bool hasDrawn(lubo_ui::Screen screen);</code> | Deklariert die lesende Abfrage der letzten erfolgreich angezeigten Seite, damit der Controller keinen doppelten Anzeigezustand pflegt. |

### draw (ab Originalzeile 30)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 30 | <code>  DisplayResult draw(const FrameState &amp;frame);</code> | Deklariert Aufbau und Transfer des Frames mit erfolgsabhängiger Rückmeldung. |
| 31 | <code>}</code> | Schließt den zugehörigen Block in „draw“. |

## Datei: src/lubo_renderer.cpp

[Original öffnen](../../src/lubo_renderer.cpp) · 524 Zeilen · SHA-256 (LF-normalisiert): `0c6b86e997f9cd870d2d1bfc80177994c9924ac6e30e6d1a10c9f1dd45b850c8`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#include "lubo_renderer.h"</code> | Bindet die lesende Frameschnittstelle und die Rückmeldung über den Displaytransfer ein. |
| 2 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 3 | <code>#include &lt;GxEPD2_BW.h&gt;</code> | Bindet die Schwarzweiß-Displayklasse ein, die Bildpuffer und Paneltreiber verbindet. |
| 4 | <code>#include &lt;SPI.h&gt;</code> | Macht den SPI-Bus für die Displaykommunikation verfügbar. |
| 5 | <code>#include &lt;Fonts/FreeSans9pt7b.h&gt;</code> | Bindet die im Flash liegenden Glyphen der größeren Chatschrift ein. |
| 6 | <code>#include &lt;algorithm&gt;</code> | Liefert std::min und std::max zur Begrenzung von Größen und Positionen. |
| 7 | <code>#include &lt;vector&gt;</code> | Liefert den dynamischen Vektor für die berechneten Sprechblasen. |
| 8 | <code>#include "horse_game.h"</code> | Kennt Zustände, Karottenkonto und Zeitsteuerung des Pferdespiels. |
| 9 | <code>#include "horse_assets.h"</code> | Kennt Bildabmessungen und den Decoder der Pferdeanimation. |
| 10 | <code>#include "chat_wifi.h"</code> | Kennt WLAN-Zustände, Netzwerkliste und Verbindungsfunktionen. |
| 11 | <code>#include "lubo_display.h"</code> | Bindet den angepassten Paneltreiber für die Randsteuerung ein. |
| 12 | <code>#include "rest_image.h"</code> | Bindet die generierten Pixeldaten des Ruhebildes ein. |
| 13 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 14 | <code>namespace</code> | Beginnt den privaten Bereich für Displayhardware, Layoutpuffer, Scrollposition und Refreshhistorie. |
| 15 | <code>{</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 16 | <code>  using lubo_ui::Screen;</code> | Macht die gemeinsame Seitenaufzählung für die Zeichenauswahl lokal verfügbar. |
| 17 | <code>  using lubo_ui::PageState;</code> | Macht den gemeinsamen, vom Controller besessenen Seitenzustand als lesenden Typ verfügbar. |
| 18 | <code>  using lubo_renderer::DisplayResult;</code> | Macht den Ergebnisdatentyp für erfolgreiche beziehungsweise fehlgeschlagene Frameübertragung verfügbar. |
| 19 | <code>  // Die bestaetigte Verkabelung beibehalten.</code> | Dokumentiert, dass die bestätigte Displayverdrahtung unverändert bleiben soll. |
| 20 | <code>  // Display: CS=27, DC=26, RST=25, BUSY=33; SCK=18, MOSI=23.</code> | Nennt CS, DC, Reset, Busy sowie SPI-Takt und MOSI als Hardwarevertrag dieses Renderers. |
| 21 | <code>  GxEPD2_BW&lt;LuBoDisplayPanel, 300&gt; display(</code> | Legt das globale Schwarzweißdisplay an. Der Templateparameter 300 reserviert einen Puffer für alle 300 Bildschirmzeilen. |
| 22 | <code>      LuBoDisplayPanel(27, 26, 25, 33));</code> | Übergibt CS=27, DC=26, RESET=25 und BUSY=33 an den angepassten Paneltreiber. |
| 23 | <code>  alignas(4) uint8_t horseBitmap[horse_assets::kBitmapBytes];</code> | Reserviert den 15.000-Byte-Decoderpuffer mit 4-Byte-Ausrichtung im RAM. |
| 24 | <code>  unsigned partialRefreshes = 0;</code> | Zählt Teilaktualisierungen seit dem letzten Vollrefresh. |
| 25 | <code>  constexpr unsigned kStandardRefreshLimit = 20;</code> | Nach 20 Teilaktualisierungen soll die normale Anzeige gereinigt werden. |
| 26 | <code>  constexpr unsigned kHorseRefreshLimit = 120;</code> | Beim animierten Pferd wird das längere Reinigungsintervall 120 verwendet. |
| 27 | <code>  Screen lastDrawnScreen = Screen::Scanning;</code> | Merkt die zuletzt erfolgreich übertragene Seite zur Erkennung von Seitenwechseln. |
| 28 | <code>  bool hasDrawnScreen = false;</code> | Verhindert, dass vor dem ersten erfolgreichen Transfer ein alter Bildzustand angenommen wird. |
| 29 | <code>  bool lastDrawnRest = false;</code> | Merkt, ob das zuletzt übertragene Bild eine Ruheansicht war. |
| 30 | <code>  uint32_t displayRetryAt = 0;</code> | Eine Frist ungleich null verschiebt einen erneuten Displayversuch nach einem BUSY-Fehler. |
| 31 | <code>  int32_t chatScroll = 0;</code> | Vertikale Verschiebung des Verlaufs, in Pixeln; null bezeichnet seinen Anfang. |
| 32 | <code>  int32_t chatHeight = 0;</code> | Gesamthöhe aller berechneten Sprechblasen in Pixeln. |
| 33 | <code>  bool followNewestMessage = true;</code> | Entscheidet, ob das Layout bei neuen Nachrichten automatisch zum Ende springt. |
| 34 | <code>  constexpr int32_t kChatTop = 40;</code> | Obere Pixelgrenze des scrollbaren Chatbereichs. |
| 35 | <code>  constexpr int32_t kChatBottom = 232;</code> | Untere Pixelgrenze des Chatbereichs; darunter liegen Hinweis und Eingabe. |
| 36 | <code>  constexpr int32_t kChatViewHeight = kChatBottom - kChatTop;</code> | Berechnet die sichtbare Chathöhe aus beiden Grenzen: 192 Pixel. |
| 37 | <code>  constexpr int16_t kBubbleMaxTextWidth = 300;</code> | Maximal 300 Pixel Textbreite pro Sprechblase vor Innenabständen. |
| 38 | <code>  constexpr int16_t kChatLineHeight = 20;</code> | Vertikaler Abstand zweier Textgrundlinien innerhalb einer Sprechblase. |
| 39 | <code>  constexpr int16_t kBubblePadding = 8;</code> | Acht Pixel Innenabstand an jeder Seite der Sprechblase. |
| 40 | <code>  constexpr int16_t kBubbleGap = 8;</code> | Acht Pixel Abstand zwischen zwei Sprechblasen. |
| 41 | <code>  constexpr int16_t kComposerTop = 244;</code> | Oberkante des Eingabefelds bei Pixel 244. |
| 42 | <code>  constexpr int16_t kComposerTextWidth = 360;</code> | Für den Entwurf stehen 360 Pixel Textbreite zur Verfügung. |
| 43 | <code>  struct ChatBubble</code> | Beginnt den Datentyp für eine fertig berechnete Sprechblase; der Text selbst bleibt im API-Modell. |
| 44 | <code>  {</code> | Öffnet den angekündigten Block in „Abhängigkeiten und Zustandsdefinitionen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 45 | <code>    size_t index;</code> | Verweist auf den Nachrichtenindex im API-Verlauf. |
| 46 | <code>    String clientMessageId;</code> | Stabile Clientkennung für Abgleich und Scrollanker. |
| 47 | <code>    uint64_t sequence;</code> | Serversequenz zur Erkennung von Bestätigungen und Reihenfolgeänderungen. |
| 48 | <code>    bool pending;</code> | Kennzeichnet eine noch nicht lokal abgeschlossene Sendung für die drei Punkte. |
| 49 | <code>    bool authenticated;</code> | Merkt, ob die kryptografische Prüfung des Inhalts erfolgreich war. |
| 50 | <code>    bool fromPapa;</code> | Legt fest, ob die Blase links (Papa) oder rechts (Luisa) steht. |
| 51 | <code>    int32_t top;</code> | Oberkante im gesamten Verlauf vor Anwendung des Scrolloffsets. |
| 52 | <code>    int32_t height;</code> | Gesamthöhe der Blase einschließlich Innenabstand. |
| 53 | <code>    int16_t width;</code> | Gesamtbreite der Blase einschließlich Innenabstand. |
| 54 | <code>  };</code> | Schließt den zugehörigen Block in „Abhängigkeiten und Zustandsdefinitionen“ und beendet die Typdefinition. |
| 55 | <code>  std::vector&lt;ChatBubble&gt; chatBubbles;</code> | Enthält die Layoutdaten aller aktuell im RAM sichtbaren Chatnachrichten. |
| 56 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### initDisplay (ab Originalzeile 57)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 57 | <code>  void initDisplay()</code> | Initialisiert den Displaytreiber; wird beim Start und als Erholungsversuch nach BUSY-Fehlern genutzt. |
| 58 | <code>  {</code> | Öffnet den angekündigten Block in „initDisplay“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 59 | <code>    // Das erste Bild wird unten explizit vollstaendig aktualisiert. Dadurch</code> | Begründet die explizite erste Vollübertragung des vom Renderer aufgebauten Bildes. |
| 60 | <code>    // entfaellt der zusaetzliche implizite Weiss-Refresh vor dem ersten Bild.</code> | Erklärt die vermiedene zusätzliche implizite Weißbildaktualisierung vor dem ersten eigentlichen Bild. |
| 61 | <code>    display.init(115200, false, 2, false);</code> | Initialisiert mit 115200-Baud-Diagnose, initial=false, 2-ms-Reset und pulldown_rst_mode=false. Der anschließende eigene Zeichenablauf erzwingt das erste Vollbild. |
| 62 | <code>    display.epd2.selectFastFullUpdate(false);</code> | Deaktiviert den schnellen Vollupdate-Modus; vollständige Reinigung nutzt den normalen Modus. |
| 63 | <code>    display.setRotation(0);</code> | Verwendet die native Ausrichtung 400 × 300 ohne Drehung. |
| 64 | <code>    display.setTextWrap(false);</code> | Schaltet automatischen Bibliotheks-Zeilenumbruch ab; Chat und Dialog berechnen Zeilen selbst. |
| 65 | <code>  }</code> | Schließt den zugehörigen Block in „initDisplay“. |
| 66 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### visibleName (ab Originalzeile 67)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 67 | <code>  String visibleName(String name, size_t limit, bool preserveNewlines = false)</code> | Nimmt eine Textkopie, eine Längengrenze und optional die Erlaubnis für Zeilenumbrüche entgegen; Originaltexte werden dadurch nicht geändert. |
| 68 | <code>  {</code> | Öffnet den angekündigten Block in „visibleName“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 69 | <code>    // Nur die Anzeige vereinfachen; der echte WLAN-Name bleibt erhalten.</code> | Stellt klar, dass die folgende Umschreibung nur für die Anzeige gilt, nicht für den echten SSID- oder Nachrichteninhalt. |
| 70 | <code>    name.replace("ä", "ae"); name.replace("ö", "oe"); name.replace("ü", "ue");</code> | Ersetzt kleine Umlaute in der Anzeigekopie durch lesbare ASCII-Paare. |
| 71 | <code>    name.replace("Ä", "Ae"); name.replace("Ö", "Oe"); name.replace("Ü", "Ue");</code> | Ersetzt große Umlaute in derselben Anzeigekopie. |
| 72 | <code>    name.replace("ß", "ss");</code> | Ersetzt das scharfe ß durch ss. |
| 73 | <code>    for (size_t i = 0; i &lt; name.length(); ++i)</code> | Prüft jedes Byte der bereits vereinfachten Anzeigekopie. |
| 74 | <code>      if (!(preserveNewlines &amp;&amp; name[i] == '\n') &amp;&amp;</code> | Erhält einen Zeilenumbruch ausschließlich dann, wenn preserveNewlines aktiv ist. |
| 75 | <code>          (static_cast&lt;uint8_t&gt;(name[i]) &lt; 32 &#124;&#124; static_cast&lt;uint8_t&gt;(name[i]) &gt; 126))</code> | Alle übrigen Bytes außerhalb des druckbaren ASCII-Bereichs 32–126 gelten als nicht darstellbar. |
| 76 | <code>        name.setCharAt(i, '?');</code> | Ersetzt ein nicht darstellbares Byte durch ?. Andere Unicode-Zeichen können dabei mehrere Fragezeichen ergeben. |
| 77 | <code>    if (name.length() &gt; limit) name = name.substring(0, limit - 3) + "...";</code> | Kürzt zu lange Anzeigezeichenfolgen und reserviert drei Stellen für die Auslassungspunkte. Die aktuellen Aufrufe übergeben Grenzen größer als drei. |
| 78 | <code>    return name;</code> | Gibt die Anzeigekopie zurück; WLAN-SSID und Nachrichtentext bleiben unverändert. |
| 79 | <code>  }</code> | Schließt den zugehörigen Block in „visibleName“. |
| 80 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### text (ab Originalzeile 81)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 81 | <code>  void text(int x, int y, int size, const String &amp;value)</code> | Hilfsfunktion für kleine pixelbasierte UI-Texte mit Position und Größenfaktor. |
| 82 | <code>  {</code> | Öffnet den angekündigten Block in „text“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 83 | <code>    display.setFont(nullptr);</code> | Wählt die eingebaute Pixelschrift statt FreeSans. |
| 84 | <code>    display.setTextSize(size);</code> | Setzt den ganzzahligen Skalierungsfaktor der Pixelschrift. |
| 85 | <code>    display.setCursor(x, y);</code> | Positioniert den Schreibcursor; bei dieser Schrift ist y die obere Zeichenposition. |
| 86 | <code>    display.print(value);</code> | Zeichnet den übergebenen Text in den RAM-Bildpuffer. |
| 87 | <code>  }</code> | Schließt den zugehörigen Block in „text“. |
| 88 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### drawNotice (ab Originalzeile 89)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 89 | <code>  void drawNotice(int y, const PageState &amp;view)</code> | Zeichnet den Hinweis einer Seite an y; die konstante Referenz erlaubt keine Änderung des Controllerzustands. |
| 90 | <code>  {</code> | Öffnet den angekündigten Block in „drawNotice“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 91 | <code>    text(12, y, 1, view.notice.substring(0, 62));</code> | Erste Zeile: bis zu 62 Bytes ab Anfang des Hinweises. |
| 92 | <code>    text(12, y + 12, 1, view.notice.substring(62, 124));</code> | Zweite Zeile: nächste bis zu 62 Bytes, zwölf Pixel tiefer. |
| 93 | <code>  }</code> | Schließt den zugehörigen Block in „drawNotice“. |
| 94 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### readableMessage (ab Originalzeile 95)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 95 | <code>  String readableMessage(const chat_api::Message &amp;message)</code> | Bereitet eine Nachricht für die begrenzte Displayschrift vor. |
| 96 | <code>  {</code> | Öffnet den angekündigten Block in „readableMessage“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 97 | <code>    if (!message.authenticated) return "Nachricht nicht lesbar.";</code> | Unterdrückt einen nicht authentifizierten Klartext und zeigt einen festen Fehlertext. |
| 98 | <code>    String value = message.text;</code> | Kopiert den Nachrichtentext, damit Formatänderungen nur die Anzeige betreffen. |
| 99 | <code>    value.replace("\r", "");</code> | Entfernt Wagenrückläufe; ein LF bleibt als Zeilentrenner erhalten. |
| 100 | <code>    value.replace("\t", "  ");</code> | Ersetzt einen Tabulator durch zwei Leerzeichen. |
| 101 | <code>    return visibleName(value, 16385, true);</code> | Vereinfacht die Anzeigekopie, erhält LF und erlaubt eine hohe Grenze für die mögliche ASCII-Erweiterung. |
| 102 | <code>  }</code> | Schließt den zugehörigen Block in „readableMessage“. |
| 103 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### characterWidth (ab Originalzeile 104)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 104 | <code>  int16_t characterWidth(char value)</code> | Liefert die horizontale Schrittweite eines darstellbaren Zeichens in der Chatschrift. |
| 105 | <code>  {</code> | Öffnet den angekündigten Block in „characterWidth“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 106 | <code>    const uint8_t c = value &gt;= 32 &amp;&amp; value &lt;= 126 ? value : '?';</code> | Verwendet für unzulässige Zeichen das druckbare Ersatzzeichen ?. |
| 107 | <code>    return pgm_read_byte(&amp;FreeSans9pt7bGlyphs[c - 32].xAdvance);</code> | Liest xAdvance der passenden FreeSans-Glyphe aus dem Programmspeicher; ASCII 32 ist der erste Glyphenindex. |
| 108 | <code>  }</code> | Schließt den zugehörigen Block in „characterWidth“. |
| 109 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### chatTextWidth (ab Originalzeile 110)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 110 | <code>  int16_t chatTextWidth(const String &amp;value, size_t first, size_t last)</code> | Berechnet die Pixelbreite eines halboffenen Textbereichs [first,last). |
| 111 | <code>  {</code> | Öffnet den angekündigten Block in „chatTextWidth“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 112 | <code>    int16_t width = 0;</code> | Startet die Summe bei null Pixeln. |
| 113 | <code>    for (size_t i = first; i &lt; last; ++i) width += characterWidth(value[i]);</code> | Addiert für jedes enthaltene Zeichen dessen echte Schrift-Schrittweite. |
| 114 | <code>    return width;</code> | Gibt die summierte Textbreite zurück. |
| 115 | <code>  }</code> | Schließt den zugehörigen Block in „chatTextWidth“. |
| 116 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 117 | <code>  struct ChatLine { size_t first; size_t last; size_t next; int16_t width; };</code> | Eine berechnete Zeile enthält Anfang, exklusives Ende, Start der nächsten Zeile und Pixelbreite. |
| 118 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### nextChatLine (ab Originalzeile 119)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 119 | <code>  ChatLine nextChatLine(const String &amp;value, size_t offset, int16_t maxWidth, bool words = true)</code> | Sucht ab offset eine passende Textzeile; words bestimmt, ob bevorzugt an Wortgrenzen umbrochen wird. |
| 120 | <code>  {</code> | Öffnet den angekündigten Block in „nextChatLine“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 121 | <code>    const size_t first = offset;</code> | Behält den Anfang dieser Zeile für das Ergebnis. |
| 122 | <code>    size_t lastSpace = first;</code> | Merkt die letzte bekannte Leerstelle; anfangs existiert noch keine brauchbare Wortgrenze. |
| 123 | <code>    int16_t width = 0;</code> | Beginnt die Breitenberechnung der Zeile bei null. |
| 124 | <code>    while (offset &lt; value.length() &amp;&amp; value[offset] != '\n')</code> | Liest bis Textende oder explizitem LF; LF wird selbst nicht gezeichnet. |
| 125 | <code>    {</code> | Öffnet den angekündigten Block in „nextChatLine“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 126 | <code>      const int16_t advance = characterWidth(value[offset]);</code> | Bestimmt den Platzbedarf des nächsten Zeichens. |
| 127 | <code>      if (offset &gt; first &amp;&amp; width + advance &gt; maxWidth) break;</code> | Bricht vor einem zu breiten Folgezeichen ab. Das erste Zeichen darf trotzdem hinein, damit immer Fortschritt entsteht. |
| 128 | <code>      if (value[offset] == ' ') lastSpace = offset;</code> | Merkt ein Leerzeichen als möglichen Wortumbruchpunkt. |
| 129 | <code>      width += advance;</code> | Nimmt die Zeichenbreite in die laufende Summe auf. |
| 130 | <code>      ++offset;</code> | Rückt um ein Byte/ASCII-Zeichen weiter. |
| 131 | <code>    }</code> | Schließt den zugehörigen Block in „nextChatLine“. |
| 132 | <code>    size_t last = offset;</code> | Setzt das vorläufige exklusive Zeilenende auf die erreichte Position. |
| 133 | <code>    size_t next = offset;</code> | Die Folgezeile beginnt zunächst an derselben Position. |
| 134 | <code>    if (offset &lt; value.length() &amp;&amp; value[offset] == '\n') ++next;</code> | Überspringt ein erreichtes LF für den Beginn der nächsten Zeile. |
| 135 | <code>    else if (words &amp;&amp; offset &lt; value.length() &amp;&amp; lastSpace &gt; first)</code> | Nutzt bei Wortumbruch und noch verbleibendem Text die letzte Leerstelle, sofern diese nicht ganz am Anfang liegt. |
| 136 | <code>    {</code> | Öffnet den angekündigten Block in „nextChatLine“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 137 | <code>      last = lastSpace;</code> | Verkürzt die aktuelle Zeile bis vor dieses Leerzeichen. |
| 138 | <code>      next = lastSpace + 1;</code> | Beginnt die nächste Zeile nach dem Leerzeichen. |
| 139 | <code>      while (next &lt; value.length() &amp;&amp; value[next] == ' ') ++next;</code> | Überspringt weitere Leerzeichen am Anfang der Folgezeile. |
| 140 | <code>    }</code> | Schließt den zugehörigen Block in „nextChatLine“. |
| 141 | <code>    return {first, last, next, chatTextWidth(value, first, last)};</code> | Gibt Bereich, nächste Position und die tatsächliche Breite des gewählten Bereichs zurück. |
| 142 | <code>  }</code> | Schließt den zugehörigen Block in „nextChatLine“. |
| 143 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### chatText (ab Originalzeile 144)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 144 | <code>  void chatText(int16_t x, int16_t baseline, const String &amp;value)</code> | Zeichnet einen Chattext an einer Grundlinie; y bezeichnet hier die Schrift-Baseline. |
| 145 | <code>  {</code> | Öffnet den angekündigten Block in „chatText“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 146 | <code>    display.setFont(&amp;FreeSans9pt7b);</code> | Wählt die größere FreeSans-Schrift für Sprechblasen und Entwurf. |
| 147 | <code>    display.setTextSize(1);</code> | Verwendet ihre Originalgröße ohne zusätzliche Skalierung. |
| 148 | <code>    display.setCursor(x, baseline);</code> | Setzt Position und Baseline für den folgenden Text. |
| 149 | <code>    display.print(value);</code> | Zeichnet den Text in den Bildpuffer. |
| 150 | <code>  }</code> | Schließt den zugehörigen Block in „chatText“. |
| 151 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### maxChatScroll (ab Originalzeile 152)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 152 | <code>  int32_t maxChatScroll() { return std::max&lt;int32_t&gt;(0, chatHeight - kChatViewHeight); }</code> | Maximale Scrollverschiebung ist Gesamthöhe minus sichtbare Höhe, mindestens null. |
| 153 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### rebuildChatLayout (ab Originalzeile 154)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 154 | <code>  bool rebuildChatLayout()</code> | Berechnet das Chatlayout bei erkannten Modelländerungen neu und meldet, ob sich das Layout änderte. |
| 155 | <code>  {</code> | Öffnet den angekündigten Block in „rebuildChatLayout“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 156 | <code>    const size_t count = chat_api::messageCount();</code> | Holt die aktuelle Zahl der Nachrichten aus dem API-Modell. |
| 157 | <code>    bool changed = count != chatBubbles.size();</code> | Unterschiedliche Anzahl von Nachrichten und Blasen erfordert sofort einen Neuaufbau. |
| 158 | <code>    for (size_t i = 0; i &lt; count &amp;&amp; !changed; ++i)</code> | Prüft bei gleicher Anzahl die Einträge bis zur ersten gefundenen Änderung. |
| 159 | <code>    {</code> | Öffnet den angekündigten Block in „rebuildChatLayout“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 160 | <code>      const auto &amp;message = chat_api::message(i);</code> | Liest die Nachricht per Referenz, ohne den Text zu kopieren. |
| 161 | <code>      const auto &amp;bubble = chatBubbles[i];</code> | Liest die bisherige Blase am gleichen Listenplatz. |
| 162 | <code>      changed = bubble.clientMessageId != message.clientMessageId &#124;&#124; bubble.sequence != message.sequence &#124;&#124;</code> | Eine andere Kennung oder Sequenz kann Position oder Bestätigungszustand ändern. |
| 163 | <code>                bubble.pending != message.pending &#124;&#124; bubble.authenticated != message.authenticated &#124;&#124;</code> | Auch pending und Authentifizierungsstatus beeinflussen die Darstellung. |
| 164 | <code>                bubble.fromPapa != message.fromPapa;</code> | Ein anderer Absender verändert die horizontale Ausrichtung. |
| 165 | <code>    }</code> | Schließt den zugehörigen Block in „rebuildChatLayout“. |
| 166 | <code>    if (!changed) return false;</code> | Ohne erkannte Änderung bleibt das vorhandene Layout erhalten. Der Text selbst wird nicht verglichen; dessen Unveränderlichkeit ist eine Annahme. |
| 167 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 168 | <code>    String anchor;</code> | Hält die Kennung der zuerst sichtbaren alten Blase als Scrollanker. |
| 169 | <code>    bool anchorFromPapa = false;</code> | Ergänzt den Anker um den Absender, weil die Kennungsräume pro Teilnehmer getrennt sind. |
| 170 | <code>    int32_t anchorOffset = 0;</code> | Merkt den Pixelabstand der bisherigen Scrollposition innerhalb der Ankerblase. |
| 171 | <code>    for (const auto &amp;bubble : chatBubbles)</code> | Durchsucht das bisherige Layout in seiner Reihenfolge. |
| 172 | <code>    {</code> | Öffnet den angekündigten Block in „rebuildChatLayout“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 173 | <code>      if (bubble.top + bubble.height &gt; chatScroll)</code> | Sucht die erste Blase, deren untere Kante unterhalb der bisherigen Scrollposition liegt. |
| 174 | <code>      {</code> | Öffnet den angekündigten Block in „rebuildChatLayout“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 175 | <code>        anchor = bubble.clientMessageId;</code> | Speichert ihre stabile Clientkennung. |
| 176 | <code>        anchorFromPapa = bubble.fromPapa;</code> | Speichert ihren Teilnehmer zur eindeutigen Wiedererkennung. |
| 177 | <code>        anchorOffset = chatScroll - bubble.top;</code> | Speichert die relative Position innerhalb dieser Blase, auch wenn sie teilweise sichtbar ist. |
| 178 | <code>        break;</code> | Nach dem ersten passenden Anker ist keine weitere Suche nötig. |
| 179 | <code>      }</code> | Schließt den zugehörigen Block in „rebuildChatLayout“. |
| 180 | <code>    }</code> | Schließt den zugehörigen Block in „rebuildChatLayout“. |
| 181 | <code>    chatBubbles.clear();</code> | Verwirft alte Geometrien; die Nachrichten selbst bleiben im API-Modell. |
| 182 | <code>    chatBubbles.reserve(count);</code> | Reserviert ausreichend Vektorplatz für die neue Anzahl Blasen. |
| 183 | <code>    chatHeight = 0;</code> | Beginnt die neue Gesamthöhe bei null. |
| 184 | <code>    for (size_t i = 0; i &lt; count; ++i)</code> | Berechnet jede Nachricht der Reihe nach neu. |
| 185 | <code>    {</code> | Öffnet den angekündigten Block in „rebuildChatLayout“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 186 | <code>      const auto &amp;message = chat_api::message(i);</code> | Holt die unveränderte Modellnachricht. |
| 187 | <code>      const String value = readableMessage(message);</code> | Erzeugt die darstellbare Textkopie einschließlich Fehlerersatz bei ungültiger Authentifizierung. |
| 188 | <code>      size_t offset = 0;</code> | Startet den Zeilenscanner am Anfang der Kopie. |
| 189 | <code>      int32_t lines = 0;</code> | Zählt die benötigten Textzeilen. |
| 190 | <code>      int16_t widest = 0;</code> | Merkt die breiteste berechnete Zeile. |
| 191 | <code>      while (offset &lt; value.length())</code> | Zerlegt den Text solange, bis alle Zeichen berücksichtigt sind. |
| 192 | <code>      {</code> | Öffnet den angekündigten Block in „rebuildChatLayout“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 193 | <code>        const auto line = nextChatLine(value, offset, kBubbleMaxTextWidth);</code> | Berechnet die nächste wortweise umbrochene Zeile mit maximal 300 Pixeln. |
| 194 | <code>        widest = std::max(widest, line.width);</code> | Aktualisiert die größte Zeilenbreite. |
| 195 | <code>        offset = line.next;</code> | Setzt an der nächsten noch nicht verarbeiteten Textposition fort. |
| 196 | <code>        ++lines;</code> | Eine weitere berechnete Zeile erhöht die Blasenhöhe. |
| 197 | <code>      }</code> | Schließt den zugehörigen Block in „rebuildChatLayout“. |
| 198 | <code>      const int32_t height = std::max&lt;int32_t&gt;(1, lines) * kChatLineHeight + 2 * kBubblePadding;</code> | Berechnet mindestens eine Zeilenhöhe plus je acht Pixel oben und unten. |
| 199 | <code>      chatBubbles.push_back({i, message.clientMessageId, message.sequence, message.pending,</code> | Fügt eine Blase mit Modellindex, Kennung, Sequenz und Versandstatus ein. |
| 200 | <code>                             message.authenticated, message.fromPapa, chatHeight, height,</code> | Übernimmt Authentifizierung, Absender, aktuelle Gesamthöhe als Oberkante und berechnete Höhe. |
| 201 | <code>                             std::max&lt;int16_t&gt;(40, widest + 2 * kBubblePadding)});</code> | Verwendet als Breite die breiteste Zeile plus Rand, mindestens 40 Pixel. |
| 202 | <code>      chatHeight += height + kBubbleGap;</code> | Die nächste Blase beginnt nach dieser Höhe und einem Acht-Pixel-Abstand. |
| 203 | <code>    }</code> | Schließt den zugehörigen Block in „rebuildChatLayout“. |
| 204 | <code>    if (count) chatHeight -= kBubbleGap;</code> | Entfernt den unnötigen letzten Zwischenraum, sofern Nachrichten existieren. |
| 205 | <code>    if (followNewestMessage) chatScroll = maxChatScroll();</code> | Beim Folgen neuer Nachrichten wird die maximale Scrollposition gewählt. |
| 206 | <code>    else</code> | Beginnt in „rebuildChatLayout“ die Alternative zur unmittelbar vorherigen if-Bedingung. |
| 207 | <code>    {</code> | Öffnet den angekündigten Block in „rebuildChatLayout“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 208 | <code>      chatScroll = 0;</code> | Ohne automatisches Folgen beginnt die Ankersuche vorsichtshalber am Anfang. |
| 209 | <code>      for (const auto &amp;bubble : chatBubbles)</code> | Durchsucht die neu berechneten Blasen. |
| 210 | <code>        if (bubble.clientMessageId == anchor &amp;&amp; bubble.fromPapa == anchorFromPapa)</code> | Sucht denselben Absender und dieselbe Clientkennung wie vor dem Neuaufbau. |
| 211 | <code>        { chatScroll = bubble.top + anchorOffset; break; }</code> | Stellt die frühere relative Leseposition wieder her und beendet die Ankersuche. |
| 212 | <code>      chatScroll = std::max&lt;int32_t&gt;(0, std::min(chatScroll, maxChatScroll()));</code> | Begrenzt die wiederhergestellte Position auf den tatsächlich vorhandenen Verlauf. |
| 213 | <code>    }</code> | Schließt den zugehörigen Block in „rebuildChatLayout“. |
| 214 | <code>    return true;</code> | Meldet, dass ein Neuaufbau erfolgt ist und ein Chatrefresh sinnvoll sein kann. |
| 215 | <code>  }</code> | Schließt den zugehörigen Block in „rebuildChatLayout“. |
| 216 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 217 | <code>  // Clip every border row explicitly: GxEPD2's partial window changes buffer layout.</code> | Dokumentiert das zeilenweise Begrenzen der Blasenränder, weil partielle GxEPD2-Fenster den Pufferbezug verändern. |

### drawBubbleBorder (ab Originalzeile 218)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 218 | <code>  void drawBubbleBorder(int16_t x, int32_t top, int16_t width, int32_t height)</code> | Zeichnet den Rand einer Sprechblase und beschränkt ihn auf den sichtbaren Chatbereich. |
| 219 | <code>  {</code> | Öffnet den angekündigten Block in „drawBubbleBorder“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 220 | <code>    const int32_t first = std::max&lt;int32_t&gt;(kChatTop, top);</code> | Erste zeichnbare Zeile ist höchstens so weit oben wie die Chatoberkante. |
| 221 | <code>    const int32_t last = std::min&lt;int32_t&gt;(kChatBottom, top + height);</code> | Letzte zeichnbare Zeile liegt höchstens an der Chatunterkante; sie ist exklusiv. |
| 222 | <code>    constexpr uint8_t corner[] = {5, 3, 2, 1, 1};</code> | Die Werte 5,3,2,1,1 formen die abgerundeten Ecken als seitliche Einrückung. |
| 223 | <code>    for (int32_t y = first; y &lt; last; ++y)</code> | Zeichnet nur die vertikalen Zeilen des sichtbaren Ausschnitts. |
| 224 | <code>    {</code> | Öffnet den angekündigten Block in „drawBubbleBorder“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 225 | <code>      const int32_t edge = std::min(y - top, top + height - 1 - y);</code> | Berechnet den Abstand dieser Zeile zur näheren oberen oder unteren Blasenkante. |
| 226 | <code>      const int16_t inset = edge &lt; 5 ? corner[edge] : 0;</code> | In den ersten fünf Randzeilen greift die Eckentabelle; sonst stehen die Seiten ohne Einrückung. |
| 227 | <code>      if (edge == 0) display.drawFastHLine(x + inset, y, width - 2 * inset, GxEPD_BLACK);</code> | An der obersten/untersten Blasenkante entsteht eine horizontale Abschlusslinie. |
| 228 | <code>      else</code> | Beginnt in „drawBubbleBorder“ die Alternative zur unmittelbar vorherigen if-Bedingung. |
| 229 | <code>      {</code> | Öffnet den angekündigten Block in „drawBubbleBorder“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 230 | <code>        display.drawPixel(x + inset, y, GxEPD_BLACK);</code> | Sonst wird nur der linke Randpixel dieser Bildzeile gesetzt. |
| 231 | <code>        display.drawPixel(x + width - 1 - inset, y, GxEPD_BLACK);</code> | Setzt zusätzlich den rechten Randpixel; das Innere bleibt weiß. |
| 232 | <code>      }</code> | Schließt den zugehörigen Block in „drawBubbleBorder“. |
| 233 | <code>    }</code> | Schließt den zugehörigen Block in „drawBubbleBorder“. |
| 234 | <code>  }</code> | Schließt den zugehörigen Block in „drawBubbleBorder“. |
| 235 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### drawComposer (ab Originalzeile 236)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 236 | <code>  void drawComposer(const PageState &amp;view)</code> | Zeichnet Entwurf und Cursor aus der lesenden Editoransicht, ohne selbst Text zu bearbeiten. |
| 237 | <code>  {</code> | Öffnet den angekündigten Block in „drawComposer“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 238 | <code>    display.drawRoundRect(12, kComposerTop, 376, 44, 6, GxEPD_BLACK);</code> | Zeichnet das abgerundete Feld mit 376 × 44 Pixeln. |
| 239 | <code>    if (view.draft.empty())</code> | Erkennt einen leeren Entwurf über die Editorabfrage und wählt dafür den Platzhalter statt eines Textcursors. |
| 240 | <code>    {</code> | Öffnet den angekündigten Block in „drawComposer“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 241 | <code>      chatText(20, 271, "Nachricht ...");</code> | Zeichnet den Hinweis an der Text-Baseline 271. |
| 242 | <code>      return;</code> | Ohne Text gibt es keinen weiteren Umbruch- oder Cursoraufwand. |
| 243 | <code>    }</code> | Schließt den zugehörigen Block in „drawComposer“. |
| 244 | <code>    size_t cursorRow = 0;</code> | Beginnt die Ermittlung der Cursorzeile bei der ersten Textzeile. |
| 245 | <code>    ChatLine cursorLine{};</code> | Nullinitialisiertes Ergebnis für die jeweils geprüfte Zeile. |
| 246 | <code>    size_t offset = 0;</code> | Startposition des Zeilenscanners. |
| 247 | <code>    while (offset &lt; view.draft.text().length())</code> | Sucht, welche umgebrochene Zeile den Eingabecursor enthält. |
| 248 | <code>    {</code> | Öffnet den angekündigten Block in „drawComposer“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 249 | <code>      cursorLine = nextChatLine(view.draft.text(), offset, kComposerTextWidth, false);</code> | Umbricht den Editor nach Zeichenbreite; words=false verhindert das Auslassen von Leerzeichen. |
| 250 | <code>      if (view.draft.cursor() &lt; cursorLine.next &#124;&#124; cursorLine.next == view.draft.text().length()) break;</code> | Die Cursorzeile ist gefunden, wenn der Cursor vor ihrem Folgeanfang liegt oder dies die letzte Zeile ist. |
| 251 | <code>      offset = cursorLine.next;</code> | Wechselt andernfalls zum Beginn der Folgezeile. |
| 252 | <code>      ++cursorRow;</code> | Zählt die erreichte logische Editorzeile. |
| 253 | <code>    }</code> | Schließt den zugehörigen Block in „drawComposer“. |
| 254 | <code>    const size_t firstRow = cursorRow &gt; 0 ? cursorRow - 1 : 0;</code> | Bei mehr als einer Cursorzeile wird die vorherige Zeile als obere sichtbare Zeile gewählt. |
| 255 | <code>    offset = 0;</code> | Startet einen zweiten Scan, diesmal zum tatsächlichen Zeichnen. |
| 256 | <code>    size_t row = 0;</code> | Zählt dabei ab der ersten logischen Zeile. |
| 257 | <code>    while (offset &lt; view.draft.text().length() &amp;&amp; row &lt; firstRow + 2)</code> | Zeichnet höchstens bis zum Ende der zwei sichtbaren Editorzeilen. |
| 258 | <code>    {</code> | Öffnet den angekündigten Block in „drawComposer“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 259 | <code>      const auto line = nextChatLine(view.draft.text(), offset, kComposerTextWidth, false);</code> | Berechnet die Zeile erneut mit derselben Breitenregel wie beim Cursor. |
| 260 | <code>      if (row &gt;= firstRow)</code> | Nur Zeilen im sichtbaren Zweizeilenfenster werden ausgegeben. |
| 261 | <code>        chatText(20, 263 + (row - firstRow) * 18, view.draft.text().substring(line.first, line.last));</code> | Zeichnet den passenden Textausschnitt mit 18 Pixeln Abstand zwischen den Editor-Baselines. |
| 262 | <code>      offset = line.next;</code> | Setzt den Zeichenscanner auf die Folgezeile. |
| 263 | <code>      ++row;</code> | Erhöht den logischen Zeilenindex. |
| 264 | <code>    }</code> | Schließt den zugehörigen Block in „drawComposer“. |
| 265 | <code>    const int16_t x = 20 + chatTextWidth(view.draft.text(), cursorLine.first, std::min(view.draft.cursor(), cursorLine.last));</code> | Cursor-x ist linker Innenrand plus echte Textbreite vor der Cursorposition; min begrenzt auf das Zeilenende. |
| 266 | <code>    display.drawFastVLine(x, 249 + (cursorRow - firstRow) * 18, 17, GxEPD_BLACK);</code> | Zeichnet die 17 Pixel hohe senkrechte Schreibmarke auf der sichtbaren Cursorzeile. |
| 267 | <code>  }</code> | Schließt den zugehörigen Block in „drawComposer“. |
| 268 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### drawChat (ab Originalzeile 269)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 269 | <code>  void drawChat(const PageState &amp;view)</code> | Zeichnet den Chat aus API-Modell, eigenem Layout und lesendem Seitenzustand. |
| 270 | <code>  {</code> | Öffnet den angekündigten Block in „drawChat“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 271 | <code>    text(12, 10, 2, "LuBo");</code> | Schreibt den festen Titel LuBo oben links. |
| 272 | <code>    const String &amp;badge = view.chatBadge;</code> | Übernimmt den bereits vom Controller berechneten Badge als Referenz; der Renderer trifft keine API-Statusentscheidung. |
| 273 | <code>    if (!badge.isEmpty()) text(388 - badge.length() * 6, 16, 1, badge);</code> | Zeichnet ihn rechtsbündig anhand der sechs Pixel breiten kleinen Schrift. |
| 274 | <code>    display.drawFastHLine(12, 32, 376, GxEPD_BLACK);</code> | Trennt den festen Titelbereich mit einer horizontalen Linie vom Verlauf. |
| 275 | <code>    if (chatBubbles.empty()) chatText(20, 132, "Schreib Papa eine Nachricht.");</code> | Zeigt bei leerem Verlauf eine Aufforderung statt leerer Sprechblasen. |
| 276 | <code>    const int32_t origin = chatHeight &lt; kChatViewHeight ? kChatBottom - chatHeight : kChatTop - chatScroll;</code> | Kurzer Verlauf wird unten ausgerichtet; langer Verlauf beginnt oben minus Scrolloffset. |
| 277 | <code>    for (const auto &amp;bubble : chatBubbles)</code> | Geht alle berechneten Blasen durch. |
| 278 | <code>    {</code> | Öffnet den angekündigten Block in „drawChat“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 279 | <code>      const int32_t top = origin + bubble.top;</code> | Überträgt die relative Blasenoberkante in eine Bildschirmkoordinate. |
| 280 | <code>      if (top &gt;= kChatBottom &#124;&#124; top + bubble.height &lt;= kChatTop) continue;</code> | Überspringt Blasen, die vollständig oberhalb oder unterhalb des sichtbaren Bereichs liegen. |
| 281 | <code>      const int16_t x = bubble.fromPapa ? 12 : 388 - bubble.width;</code> | Papas Nachricht steht links bei x=12; Luisas eigene Nachricht endet rechts bei x=388. |
| 282 | <code>      drawBubbleBorder(x, top, bubble.width, bubble.height);</code> | Zeichnet den sichtbaren Ausschnitt des Blasenrands. |
| 283 | <code>      const String value = readableMessage(chat_api::message(bubble.index));</code> | Holt und vereinfacht den zu dieser Blase gehörenden Nachrichtentext. |
| 284 | <code>      size_t offset = 0;</code> | Beginnt beim ersten Zeichen des Nachrichtentexts. |
| 285 | <code>      int32_t baseline = top + kBubblePadding + 14;</code> | Erste Grundlinie liegt 14 Pixel plus Innenabstand unterhalb der Blasenoberkante. |
| 286 | <code>      while (offset &lt; value.length() &amp;&amp; baseline + 4 &lt; kChatBottom)</code> | Verarbeitet Zeilen nur bis zum Textende oder dem unteren sichtbaren Rand. |
| 287 | <code>      {</code> | Öffnet den angekündigten Block in „drawChat“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 288 | <code>        const auto line = nextChatLine(value, offset, kBubbleMaxTextWidth);</code> | Berechnet dieselbe Zeileneinteilung wie der Layoutaufbau. |
| 289 | <code>        if (baseline - 14 &gt;= kChatTop)</code> | Zeichnet nur vollständig von oben in den Bereich passende Schriftzeilen. |
| 290 | <code>          chatText(x + kBubblePadding, baseline, value.substring(line.first, line.last));</code> | Gibt den Zeilentext am linken Innenrand der Blase aus. |
| 291 | <code>        offset = line.next;</code> | Springt auf den Anfang der folgenden Zeile. |
| 292 | <code>        baseline += kChatLineHeight;</code> | Verschiebt die nächste Grundlinie um 20 Pixel nach unten. |
| 293 | <code>      }</code> | Schließt den zugehörigen Block in „drawChat“. |
| 294 | <code>      const int32_t dotsY = top + bubble.height - 4;</code> | Legt die drei Versandpunkte vier Pixel vor die Blasenunterkante. |
| 295 | <code>      if (bubble.pending &amp;&amp; dotsY &gt;= kChatTop &amp;&amp; dotsY &lt; kChatBottom)</code> | Die Punkte erscheinen nur bei pending und nur im sichtbaren Chatbereich. |
| 296 | <code>        for (int16_t dx : {18, 14, 10}) display.drawPixel(x + bubble.width - dx, dotsY, GxEPD_BLACK);</code> | Setzt drei einzelne schwarze Pixel nahe dem rechten Blasenrand; es ist keine laufende Punktanimation. |
| 297 | <code>    }</code> | Schließt den zugehörigen Block in „drawChat“. |
| 298 | <code>    if (chatScroll &gt; 0)</code> | Ein Scrolloffset größer null bedeutet: Oberhalb gibt es weiteren Verlauf. |
| 299 | <code>    {</code> | Öffnet den angekündigten Block in „drawChat“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 300 | <code>      display.drawLine(391, 45, 394, 42, GxEPD_BLACK);</code> | Zeichnet die linke Hälfte des kleinen Pfeils nach oben. |
| 301 | <code>      display.drawLine(394, 42, 397, 45, GxEPD_BLACK);</code> | Ergänzt die rechte Hälfte desselben Pfeils. |
| 302 | <code>    }</code> | Schließt den zugehörigen Block in „drawChat“. |
| 303 | <code>    if (chatScroll &lt; maxChatScroll())</code> | Unterhalb gibt es noch Verlauf, wenn die aktuelle Position kleiner als das Scrollmaximum ist. |
| 304 | <code>    {</code> | Öffnet den angekündigten Block in „drawChat“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 305 | <code>      display.drawLine(391, 226, 394, 229, GxEPD_BLACK);</code> | Zeichnet die linke Hälfte des Pfeils nach unten. |
| 306 | <code>      display.drawLine(394, 229, 397, 226, GxEPD_BLACK);</code> | Ergänzt die rechte Hälfte des unteren Pfeils. |
| 307 | <code>    }</code> | Schließt den zugehörigen Block in „drawChat“. |
| 308 | <code>    if (!view.chatNotice.isEmpty()) text(12, 234, 1, visibleName(view.chatNotice, 62));</code> | Ein vorhandener Eingabe-/Versandhinweis wird klein unter dem Verlauf ausgegeben. |
| 309 | <code>    drawComposer(view);</code> | Zeichnet das Eingabefeld aus derselben konstanten Seitenreferenz. |
| 310 | <code>    display.setFont(nullptr);</code> | Stellt für nachfolgende UI-Elemente wieder die Pixelschrift ein. |
| 311 | <code>    display.setTextSize(1);</code> | Setzt deren Standardgröße auf eins zurück. |
| 312 | <code>  }</code> | Schließt den zugehörigen Block in „drawChat“. |
| 313 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### drawHorseGame (ab Originalzeile 314)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 314 | <code>  bool drawHorseGame()</code> | Zeichnet das aktuelle Pferdebild samt Vorrat und meldet, ob der Frame decodiert wurde. |
| 315 | <code>  {</code> | Öffnet den angekündigten Block in „drawHorseGame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 316 | <code>    const bool decoded = horse_assets::decode(horse_game::state(), horse_game::frameIndex(),</code> | Startet den Decoder für aktuellen Spielzustand und Bildindex. |
| 317 | <code>                                             horseBitmap, sizeof(horseBitmap));</code> | Stellt den gemeinsamen RAM-Puffer und dessen tatsächliche Kapazität bereit. |
| 318 | <code>    if (decoded)</code> | Nur erfolgreich decodierte Bilder werden als Pferdebitmap gezeichnet. |
| 319 | <code>      display.drawBitmap(0, 0, horseBitmap, horse_assets::kWidth, horse_assets::kHeight,</code> | Zeichnet das entpackte 400 × 300-Bild ab der linken oberen Ecke. |
| 320 | <code>                         GxEPD_BLACK, GxEPD_WHITE);</code> | Setzt Bitmapbits schwarz und ungesetzte Bits weiß. |

### text (ab Originalzeile 321)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 321 | <code>    else text(12, 130, 1, "Pferdebild konnte nicht geladen werden.");</code> | Bei einem Decoderfehler erscheint ein Fehlertext statt eines unvollständigen Bildes. |
| 322 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 323 | <code>    const String count = horse_game::storageAvailable() ? String(horse_game::carrots()) : "?";</code> | Zeigt den gespeicherten Karottenwert oder ? bei unbrauchbarem Speicher. |
| 324 | <code>    const int16_t width = 24 + count.length() * 12;</code> | Reserviert Platz für das 24 Pixel breite Symbol und zwölf Pixel je Ziffer. |
| 325 | <code>    const int16_t x = 390 - width;</code> | Richtet den gesamten Zähler am rechten Rand aus. |
| 326 | <code>    display.fillRect(x - 4, 4, width + 8, 24, GxEPD_WHITE);</code> | Übermalt den Bildbereich unter dem Zähler weiß, damit der Wert lesbar bleibt. |
| 327 | <code>    // Small monochrome carrot icon; the counter is the only game HUD.</code> | Dokumentiert das kleine monochrome Karottensymbol; neben dem Vorrat gibt es hier keine weiteren Spielanzeigen. |
| 328 | <code>    display.drawTriangle(x + 2, 24, x + 7, 11, x + 15, 17, GxEPD_BLACK);</code> | Zeichnet den Umriss der Karotte als Dreieck. |
| 329 | <code>    display.drawLine(x + 10, 12, x + 11, 6, GxEPD_BLACK);</code> | Zeichnet den ersten Blattstrich über der Karotte. |
| 330 | <code>    display.drawLine(x + 12, 14, x + 18, 8, GxEPD_BLACK);</code> | Zeichnet den zweiten schrägen Blattstrich. |
| 331 | <code>    display.drawFastHLine(x + 13, 15, 7, GxEPD_BLACK);</code> | Ergänzt einen waagrechten Blattstrich. |
| 332 | <code>    text(x + 24, 8, 2, count);</code> | Zeichnet die Vorratszahl neben dem Symbol. |
| 333 | <code>    return decoded;</code> | Nur ein wirklich decodierter Frame darf später als angezeigt bestätigt werden. |
| 334 | <code>  }</code> | Schließt den zugehörigen Block in „text“. |
| 335 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### drawRestScreen (ab Originalzeile 336)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 336 | <code>  void drawRestScreen()</code> | Zeichnet das statische Campingbild und den Aufwecktext. |
| 337 | <code>  {</code> | Öffnet den angekündigten Block in „drawRestScreen“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 338 | <code>    display.drawBitmap((400 - rest_image::kWidth) / 2, 22, rest_image::kBitmap,</code> | Zentriert das Ruhebild horizontal und setzt seine Oberkante auf 22 Pixel. |
| 339 | <code>                       rest_image::kWidth, rest_image::kHeight, GxEPD_BLACK, GxEPD_WHITE);</code> | Übergibt die Bildabmessungen und Schwarz-/Weißzuordnung an drawBitmap. |
| 340 | <code>    // The built-in pixel font has a real umlaut in CP437; print one glyph,</code> | Erklärt die CP437-Sonderbehandlung eines echten Umlautglyphen der eingebauten Pixelschrift. |
| 341 | <code>    // rather than treating the two UTF-8 bytes as two characters.</code> | Begründet, weshalb ein Glyph und nicht zwei UTF-8-Bytes ausgegeben werden. |
| 342 | <code>    display.cp437(true);</code> | Aktiviert die CP437-Zuordnung der eingebauten Pixelschrift vorübergehend. |
| 343 | <code>    const String prompt = String("Dr") + static_cast&lt;char&gt;(0x81) + "cke eine Taste um den";</code> | Baut das Wort Drücke mit dem einzelnen CP437-Byte 0x81 für ü zusammen; UTF-8 wäre an dieser Stelle zweibyteig. |
| 344 | <code>    const String secondLine = "LuBo aufzuwecken.";</code> | Zweite Zeile der Aufweckaufforderung. |
| 345 | <code>    text((400 - prompt.length() * 12) / 2, 230, 2, prompt);</code> | Zentriert die erste Zeile mit zwölf Pixeln pro Zeichen in Schriftgröße zwei. |
| 346 | <code>    text((400 - secondLine.length() * 12) / 2, 254, 2, secondLine);</code> | Zentriert die zweite Zeile nach derselben Regel tiefer auf dem Bildschirm. |
| 347 | <code>    display.cp437(false);</code> | Stellt die vorherige Standard-Zeichenzuordnung wieder her. |
| 348 | <code>  }</code> | Schließt den zugehörigen Block in „drawRestScreen“. |
| 349 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### drawNewMessageIcon (ab Originalzeile 350)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 350 | <code>  void drawNewMessageIcon()</code> | Zeichnet den Briefumschlag als lokalen Hinweis auf neue eingehende Nachrichten. |
| 351 | <code>  {</code> | Öffnet den angekündigten Block in „drawNewMessageIcon“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 352 | <code>    display.fillRect(5, 5, 36, 28, GxEPD_WHITE);</code> | Räumt den Symbolbereich weiß frei, auch über einem Spiel-/Ruhebild. |
| 353 | <code>    display.drawRect(10, 11, 26, 18, GxEPD_BLACK);</code> | Zeichnet das rechteckige Umschlagformat. |
| 354 | <code>    display.drawLine(10, 11, 23, 21, GxEPD_BLACK);</code> | Erste Diagonale der oberen Umschlagklappe. |
| 355 | <code>    display.drawLine(35, 11, 23, 21, GxEPD_BLACK);</code> | Zweite Diagonale der oberen Umschlagklappe. |
| 356 | <code>    display.drawLine(10, 28, 19, 19, GxEPD_BLACK);</code> | Linke untere Faltlinie des Umschlags. |
| 357 | <code>    display.drawLine(35, 28, 27, 19, GxEPD_BLACK);</code> | Rechte untere Faltlinie des Umschlags. |
| 358 | <code>  }</code> | Schließt den zugehörigen Block in „drawNewMessageIcon“. |
| 359 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### drawFrame (ab Originalzeile 360)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 360 | <code>  DisplayResult drawFrame(const lubo_renderer::FrameState &amp;frame)</code> | Baut und überträgt einen Frame anhand des lesenden Auftrags und liefert dessen Ergebnis statt Modellzustände selbst zu quittieren. |
| 361 | <code>  {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 362 | <code>    const PageState &amp;view = frame.page;</code> | Bindet die Controllerseite als konstante Referenz an den lokalen Namen view; keine Kopie wird fortgeschrieben. |
| 363 | <code>    const bool resting = frame.resting;</code> | Übernimmt nur für diesen Zeichenaufruf den mitgegebenen Ruhezustand. |
| 364 | <code>    bool horseFrameDrawn = false;</code> | Beginnt ohne erfolgreich gezeichneten Pferdeframe. |
| 365 | <code>    display.fillScreen(GxEPD_WHITE);</code> | Löscht ausschließlich den RAM-Bildpuffer weiß, noch nicht das physische Display. |
| 366 | <code>    display.setTextColor(GxEPD_BLACK);</code> | Wählt schwarze Schrift als Standardfarbe. |
| 367 | <code>    if (!resting &amp;&amp; view.screen != Screen::Connected &amp;&amp; view.screen != Screen::Game)</code> | WLAN-Titel gilt nur für wache Einrichtungsseiten, nicht für Chat und Spiele. |
| 368 | <code>    {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 369 | <code>      text(12, 12, 2, "LuBo - WLAN");</code> | Zeichnet den gemeinsamen Titel der WLAN-Ansichten. |
| 370 | <code>      display.drawFastHLine(12, 36, 376, GxEPD_BLACK);</code> | Fügt die Titeltrennlinie hinzu. |
| 371 | <code>    }</code> | Schließt den zugehörigen Block in „drawFrame“. |
| 372 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 373 | <code>    if (resting)</code> | Ruhemodus hat Vorrang vor allen normalerweise gewählten Seiten. |
| 374 | <code>    {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 375 | <code>      drawRestScreen();</code> | Zeichnet das Campingbild und Aufweckhinweise. |
| 376 | <code>    }</code> | Schließt den zugehörigen Block in „drawFrame“. |
| 377 | <code>    else if (view.screen == Screen::Scanning)</code> | Wählt die WLAN-Suchansicht, sofern LuBo wach ist. |
| 378 | <code>    {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 379 | <code>      text(12, 80, 2, "WLANs werden gesucht ...");</code> | Meldet eine laufende Netzwerksuche. |
| 380 | <code>      text(12, 120, 1, "Bitte kurz warten.");</code> | Ergänzt den Wartehinweis. |
| 381 | <code>    }</code> | Schließt den zugehörigen Block in „drawFrame“. |
| 382 | <code>    else if (view.screen == Screen::Networks)</code> | Wählt die WLAN-Auswahlliste. |
| 383 | <code>    {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 384 | <code>      const size_t count = chat_wifi::networkCount();</code> | Holt die Zahl gefundener sichtbarer Netzwerke. |
| 385 | <code>      const size_t first = (view.selected / 5) * 5;</code> | Berechnet den ersten Index der Fünferseite, die die gewählte Zeile enthält. |
| 386 | <code>      for (size_t row = 0; row &lt; 5 &amp;&amp; first + row &lt; count + 1; ++row)</code> | Zeichnet bis zu fünf Zeilen und berücksichtigt den zusätzlichen Eintrag Erneut suchen. |
| 387 | <code>      {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 388 | <code>        const size_t index = first + row;</code> | Übersetzt die Zeile der sichtbaren Seite in den globalen Netzwerkindex. |
| 389 | <code>        const int y = 52 + row * 32;</code> | Platziert die Zeilen mit 32 Pixeln Abstand ab y=52. |
| 390 | <code>        if (index == view.selected)</code> | Prüft, ob diese Zeile aktuell ausgewählt ist. |
| 391 | <code>        {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 392 | <code>          display.fillRect(8, y - 5, 384, 28, GxEPD_BLACK);</code> | Hinterlegt die ausgewählte Zeile mit einem schwarzen Rechteck. |
| 393 | <code>          display.setTextColor(GxEPD_WHITE);</code> | Wählt dafür weiße Schrift auf schwarzem Grund. |
| 394 | <code>        }</code> | Schließt den zugehörigen Block in „drawFrame“. |
| 395 | <code>        else display.setTextColor(GxEPD_BLACK);</code> | Andere Zeilen verwenden schwarze Schrift auf weißem Grund. |
| 396 | <code>        String name = "Erneut suchen";</code> | Der zusätzliche Listeneintrag heißt standardmäßig Erneut suchen. |
| 397 | <code>        if (index &lt; count)</code> | Ein Index innerhalb der Netzwerkanzahl bezeichnet stattdessen ein echtes WLAN. |
| 398 | <code>        {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 399 | <code>          const chat_wifi::Network &amp;network = chat_wifi::network(index);</code> | Holt dessen Daten ohne Kopieren. |
| 400 | <code>          name = visibleName(network.ssid, 27);</code> | Kürzt und vereinfacht nur die angezeigte SSID auf 27 Zeichen. |
| 401 | <code>          if (!network.supported) name = "! " + name;</code> | Kennzeichnet ein nicht unterstütztes Netz zusätzlich mit einem Ausrufezeichen. |
| 402 | <code>        }</code> | Schließt den zugehörigen Block in „drawFrame“. |
| 403 | <code>        text(16, y, 2, (index == view.selected ? "&gt; " : "  ") + name);</code> | Fügt bei der Auswahl einen Pfeil vor den Namen und zeichnet die Zeile. |
| 404 | <code>      }</code> | Schließt den zugehörigen Block in „drawFrame“. |
| 405 | <code>      display.setTextColor(GxEPD_BLACK);</code> | Setzt die Schriftfarbe für Hinweise nach der Liste zurück. |
| 406 | <code>      drawNotice(216, view);</code> | Zeichnet den Netzwerkauswahlhinweis aus der konstanten Seitenansicht. |
| 407 | <code>      text(12, 252, 1, "Pfeil hoch/runter: WLAN waehlen");</code> | Erklärt die Navigation zwischen Netzwerken. |
| 408 | <code>      text(12, 272, 1, "Enter: bestaetigen     Esc: erneut suchen");</code> | Erklärt Bestätigen und erneute Suche. |
| 409 | <code>    }</code> | Schließt den zugehörigen Block in „drawFrame“. |
| 410 | <code>    else if (view.screen == Screen::Password)</code> | Wählt die Passworteingabeansicht. |
| 411 | <code>    {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 412 | <code>      text(12, 52, 2, visibleName(view.selectedSsid, 30));</code> | Zeigt die ausgewählte SSID in einer Anzeigekopie mit Längengrenze 30. |
| 413 | <code>      text(12, 90, 2, "Passwort eingeben:");</code> | Schreibt die Eingabeaufforderung. |
| 414 | <code>      display.drawRect(12, 120, 376, 48, GxEPD_BLACK);</code> | Zeichnet den Rahmen des Passwortfeldes. |
| 415 | <code>      const size_t offset = view.password.cursor() &gt; 27 ? view.password.cursor() - 27 : 0;</code> | Bei langen Passwörtern wandert das sichtbare Fenster so, dass der Cursor hineinpasst. |
| 416 | <code>      String masked;</code> | Bereitet die maskierte Zeichenfolge vor; hier wird kein Passworttext ausgegeben. |
| 417 | <code>      for (size_t i = offset; i &lt; view.password.text().length() &amp;&amp; i &lt; offset + 28; ++i)</code> | Berücksichtigt höchstens 28 Passwortbytes im sichtbaren Ausschnitt. |
| 418 | <code>        masked += '*';</code> | Fügt je Passwortbyte einen Stern hinzu. |
| 419 | <code>      text(22, 132, 2, masked);</code> | Zeichnet die maskierte Eingabe. |
| 420 | <code>      display.drawFastHLine(22 + (view.password.cursor() - offset) * 12, 151, 10, GxEPD_BLACK);</code> | Zeichnet die Cursorposition als Unterstrich mit zwölf Pixeln Zeichenabstand. |
| 421 | <code>      drawNotice(184, view);</code> | Zeichnet den Passworthinweis aus derselben konstanten Ansicht. |
| 422 | <code>      text(12, 228, 1, "Enter: verbinden       Esc: zurueck");</code> | Erklärt Bestätigen und Abbrechen. |
| 423 | <code>      text(12, 248, 1, "Links/rechts: Cursor   Backspace: loeschen");</code> | Erklärt Cursorbewegung und Löschen. |
| 424 | <code>      text(12, 272, 1, "Shift links/rechts: naechstes Zeichen gross");</code> | Erklärt das einmalige Vormerken von Shift für das nächste Zeichen. |
| 425 | <code>    }</code> | Schließt den zugehörigen Block in „drawFrame“. |
| 426 | <code>    else if (view.screen == Screen::Connecting)</code> | Wählt das Verbindungswartebild. |
| 427 | <code>    {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 428 | <code>      text(12, 76, 2, "LuBo versucht sich");</code> | Schreibt die erste Zeile der kindgerechten Verbindungsanzeige. |
| 429 | <code>      text(12, 104, 2, "mit dem Router");</code> | Schreibt deren zweite Zeile. |
| 430 | <code>      text(12, 132, 2, "zu verbinden");</code> | Schreibt deren dritte Zeile. |
| 431 | <code>      text(12, 192, 1, visibleName(view.selectedSsid, 60));</code> | Zeigt das Zielnetz als vereinfachte Anzeigekopie. |
| 432 | <code>      text(12, 224, 1, "Bitte warten ...");</code> | Ergänzt den Wartehinweis. |
| 433 | <code>      text(12, 272, 1, "Esc: abbrechen");</code> | Zeigt die Abbruchmöglichkeit über Escape. |
| 434 | <code>    }</code> | Schließt den zugehörigen Block in „drawFrame“. |
| 435 | <code>    else if (view.screen == Screen::Connected)</code> | Connected als UI-Seite steht für die Chatansicht, auch bei automatischer WLAN-Wiederverbindung mit Cache. |
| 436 | <code>    {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 437 | <code>      drawChat(view);</code> | Zeichnet den Chat mit lesendem Zugriff auf dessen Seiten-/Editorzustand. |
| 438 | <code>    }</code> | Schließt den zugehörigen Block in „drawFrame“. |
| 439 | <code>    else if (view.screen == Screen::Game)</code> | Wählt eine der Spielseiten. |
| 440 | <code>    {</code> | Öffnet den angekündigten Block in „drawFrame“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 441 | <code>      if (view.gameNumber == 6) horseFrameDrawn = drawHorseGame();</code> | F6 zeichnet Pferd und Zähler und merkt, ob das Bitmap erfolgreich war. |

### text (ab Originalzeile 442)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 442 | <code>      else text(frame.unread ? 52 : 12, 12, 2, String("LuBo- Spiel ") + String(view.gameNumber));</code> | Zeichnet für die noch leeren Spielseiten den Titel; ein vorhandener Briefhinweis verschiebt ihn um Platz für das Symbol. |
| 443 | <code>    }</code> | Schließt den zugehörigen Block in „text“. |
| 444 | <code>    if (frame.unread &amp;&amp; (resting &#124;&#124; view.screen == Screen::Game)) drawNewMessageIcon();</code> | Fügt auf Ruhe- oder Spielbild das Briefsymbol hinzu, wenn der Controller diesen Frame als ungelesen markiert hat. |
| 445 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 446 | <code>    const bool horseVisible = !resting &amp;&amp; view.screen == Screen::Game &amp;&amp; view.gameNumber == 6;</code> | Ein Pferdeframe ist nur auf der wachen F6-Seite sichtbar. |
| 447 | <code>    const unsigned refreshLimit = horseVisible ? kHorseRefreshLimit : kStandardRefreshLimit;</code> | Wählt das passende Vollreinigungsintervall für diese Bildart. |
| 448 | <code>    // Continuous animation reached the chat's 20-frame cleaning interval in</code> | Dokumentiert, dass die übliche 20-Frame-Reinigung eine laufende Animation zu oft unterbrechen würde. |
| 449 | <code>    // seconds. Clean less often, at a neutral pose, without interrupting eating.</code> | Begründet das längere Pferdeintervall und die Reinigung erst in neutraler Pose. |
| 450 | <code>    const bool readyToClean = !horseVisible &#124;&#124;</code> | Ohne sichtbares Pferd darf sofort gereinigt werden; mit Pferd wird eine neutrale Pose gesucht. |
| 451 | <code>        (horse_game::state() == horse_game::State::Idle &amp;&amp; horse_game::frameIndex() == 0);</code> | Neutral bedeutet Idle und Frame null, damit Fressen/Freuen nicht durch Reinigung unterbrochen wird. |
| 452 | <code>    bool fullRefresh = !hasDrawnScreen &#124;&#124; resting != lastDrawnRest &#124;&#124;</code> | Das erste Bild und ein Wechsel zwischen Ruhe und Wach benötigen Vollrefresh. |
| 453 | <code>        (!resting &amp;&amp; view.screen != lastDrawnScreen) &#124;&#124;</code> | Ein wacher Seitenwechsel fordert ebenfalls Vollrefresh an. |
| 454 | <code>        (partialRefreshes &gt;= refreshLimit &amp;&amp; readyToClean);</code> | Sonst wird erst nach dem Intervall und an einem geeigneten Animationspunkt vollständig gereinigt. |
| 455 | <code>    Serial.printf("Display frame: screen=%u, networks=%u, full=%u, busy=%d\n",</code> | Beginnt die Diagnoseausgabe zum bevorstehenden Displaytransfer. |
| 456 | <code>                  static_cast&lt;unsigned&gt;(view.screen), static_cast&lt;unsigned&gt;(chat_wifi::networkCount()),</code> | Liefert Seitennummer und Netzwerkanzahl als unsigned-Diagnosewerte. |
| 457 | <code>                  fullRefresh, digitalRead(33));</code> | Ergänzt Vollrefreshflag und den BUSY-Eingangspegel. |
| 458 | <code>    display.display(!fullRefresh);</code> | Überträgt den fertigen Puffer; display erwartet partial=true, daher wird fullRefresh invertiert. |
| 459 | <code>    if (digitalRead(33) == HIGH)</code> | Ein weiterhin hoher BUSY-Pegel wird als nicht abgeschlossener Displaytransfer behandelt. |
| 460 | <code>    {</code> | Öffnet den angekündigten Block in „text“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 461 | <code>      // GxEPD2 meldet einen Busy-Timeout nur seriell. Den gleichen Zeichenpuffer</code> | Erläutert die Fehlerbehandlung des Treibers, der BUSY-Timeouts nur seriell meldet. |
| 462 | <code>      // nach Hardware-Reset einmal erneut als Vollbild uebertragen.</code> | Kündigt an, denselben Puffer nach Reset noch einmal vollständig zu übertragen. |
| 463 | <code>      Serial.println("Display busy timeout: reset and full refresh.");</code> | Meldet den Fehlerfall vor dem Erholungsversuch. |
| 464 | <code>      initDisplay();</code> | Initialisiert den Paneltreiber erneut. |
| 465 | <code>      fullRefresh = true;</code> | Merkt, dass der zweite Versuch ein Vollrefresh ist. |
| 466 | <code>      display.display(false);</code> | Überträgt denselben RAM-Bildpuffer erneut als Vollbild. |
| 467 | <code>      if (digitalRead(33) == HIGH)</code> | Prüft, ob das Panel auch danach beschäftigt bleibt. |
| 468 | <code>      {</code> | Öffnet den angekündigten Block in „text“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 469 | <code>        Serial.println("Display still busy: frame remains pending.");</code> | Protokolliert den anhaltenden BUSY-Fehler. |
| 470 | <code>        displayRetryAt = millis() + 3000;</code> | Plant den nächsten Versuch nach drei Sekunden. |
| 471 | <code>        return {};</code> | Liefert beim zweiten BUSY-Fehler ein standardmäßig erfolgloses DisplayResult; keine Inbox oder Pferdezeit wird hier bestätigt. |
| 472 | <code>      }</code> | Schließt den zugehörigen Block in „text“. |
| 473 | <code>    }</code> | Schließt den zugehörigen Block in „text“. |
| 474 | <code>    partialRefreshes = fullRefresh ? 0 : partialRefreshes + 1;</code> | Nach Vollrefresh wird der Teilzähler null, sonst steigt er um eins. |
| 475 | <code>    lastDrawnScreen = view.screen;</code> | Merkt die tatsächlich übertragene Seite. |
| 476 | <code>    lastDrawnRest = resting;</code> | Merkt den tatsächlich übertragenen Ruhemodus. |
| 477 | <code>    hasDrawnScreen = true;</code> | Ab jetzt existiert ein erfolgreich übertragener Bildschirmzustand. |
| 478 | <code>    displayRetryAt = 0;</code> | Löscht eine zuvor gesetzte Wiederholungsfrist. |
| 479 | <code>    // Keep the static E-Paper image while its driving voltages are off. WLAN,</code> | Dokumentiert den Erhalt des statischen E-Paper-Bilds bei abgeschalteter Panelansteuerung. |
| 480 | <code>    // the API worker and keyboard polling continue so messages and keys arrive.</code> | Erklärt, dass API-Worker, WLAN und Tastatur trotzdem weiterlaufen und neue Daten ankommen können. |
| 481 | <code>    if (resting) display.epd2.powerOff();</code> | Schaltet im Ruhemodus die Panel-Ansteuerspannungen ab; das E-Paper-Bild bleibt bestehen. |
| 482 | <code>    Serial.printf("Display frame completed: screen=%u\n", static_cast&lt;unsigned&gt;(view.screen));</code> | Meldet den abgeschlossenen Bildschirmtransfer für Diagnose und Gerätetest. |
| 483 | <code>    return {true, horseFrameDrawn};</code> | Meldet abgeschlossenen Transfer und separat, ob ein Pferdeframe gezeichnet wurde; die Modellquittung bleibt Aufgabe des Controllers. |
| 484 | <code>  }</code> | Schließt den zugehörigen Block in „text“. |
| 485 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 486 | <code>}</code> | Schließt den zugehörigen Block in „text“. |
| 487 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |
| 488 | <code>namespace lubo_renderer</code> | Beginnt die öffentlichen Rendererfunktionen für den UI-Task. |
| 489 | <code>{</code> | Öffnet den angekündigten Block in „text“; die Schlussklammer beendet dessen Gültigkeitsbereich. |

### begin (ab Originalzeile 490)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 490 | <code>  void begin()</code> | Initialisiert ausschließlich die Displayseite des Systems. |
| 491 | <code>  {</code> | Öffnet den angekündigten Block in „begin“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 492 | <code>    SPI.begin(18, -1, 23, 27);</code> | Startet SPI mit SCK18, ohne MISO, MOSI23 und CS27; die unveränderte Displayverdrahtung bleibt im Renderer. |
| 493 | <code>    initDisplay();</code> | Initialisiert nach SPI den gekapselten Paneltreiber; der Controller muss dessen konkrete Hardwareklasse nicht kennen. |
| 494 | <code>  }</code> | Schließt den zugehörigen Block in „begin“. |
| 495 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### updateChatLayout (ab Originalzeile 496)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 496 | <code>  bool updateChatLayout() { return rebuildChatLayout(); }</code> | Aktualisiert die eigenen Blasen-/Scrollberechnungen aus dem Chatmodell und meldet eine Layoutänderung. |
| 497 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### scrollChat (ab Originalzeile 498)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 498 | <code>  bool scrollChat(int32_t delta)</code> | Verschiebt die eigene Chat-Scrollposition um die übergebene Pixelzahl. |
| 499 | <code>  {</code> | Öffnet den angekündigten Block in „scrollChat“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 500 | <code>    const int32_t previous = chatScroll;</code> | Merkt die bisherige Scrollposition, um echte Bewegung vom bereits erreichten Rand zu unterscheiden. |
| 501 | <code>    chatScroll = std::max&lt;int32_t&gt;(0, std::min(maxChatScroll(), chatScroll + delta));</code> | Begrenzt die neue Position auf null bis maxChatScroll, bevor sie gespeichert wird. |
| 502 | <code>    if (previous == chatScroll) return false;</code> | Meldet false, wenn die Begrenzung eine tatsächliche Bewegung verhindert hat. |
| 503 | <code>    followNewestMessage = chatScroll == maxChatScroll();</code> | Aktiviert das automatische Folgen nur, wenn der neue Scrollwert genau dem unteren Rand entspricht. |
| 504 | <code>    return true;</code> | Meldet die tatsächlich geänderte Scrollposition an den Controller zurück. |
| 505 | <code>  }</code> | Schließt den zugehörigen Block in „scrollChat“. |
| 506 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### followNewest (ab Originalzeile 507)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 507 | <code>  void followNewest()</code> | Aktiviert automatisches Folgen des neuesten Eintrags und springt sofort zum momentan berechneten unteren Rand. |
| 508 | <code>  {</code> | Öffnet den angekündigten Block in „followNewest“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 509 | <code>    followNewestMessage = true;</code> | Aktiviert dauerhaftes Folgen nach einer vom Controller angenommenen eigenen Sendung. |
| 510 | <code>    chatScroll = maxChatScroll();</code> | Springt sofort zum aus dem aktuellen Layout berechneten unteren Chatende. |
| 511 | <code>  }</code> | Schließt den zugehörigen Block in „followNewest“. |
| 512 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### ready (ab Originalzeile 513)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 513 | <code>  bool ready(uint32_t now)</code> | Prüft die rendererinterne Frist, zu der nach einem Displayfehler der nächste Versuch erlaubt ist. |
| 514 | <code>  {</code> | Öffnet den angekündigten Block in „ready“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 515 | <code>    return displayRetryAt == 0 &#124;&#124; static_cast&lt;int32_t&gt;(now - displayRetryAt) &gt;= 0;</code> | Erlaubt einen Transfer ohne offene Frist oder nach Erreichen der Frist; die vorzeichenbehaftete Differenz behandelt kurze Fristen über millis-Überlauf hinweg. |
| 516 | <code>  }</code> | Schließt den zugehörigen Block in „ready“. |
| 517 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### draw (ab Originalzeile 518)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 518 | <code>  DisplayResult draw(const FrameState &amp;frame) { return drawFrame(frame); }</code> | Führt die Frameübertragung aus und reicht deren DisplayResult unverändert an den Controller weiter. |
| 519 | <code></code> | Leerzeile zur Trennung benachbarter Anweisungen; keine Laufzeitwirkung. |

### hasDrawn (ab Originalzeile 520)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 520 | <code>  bool hasDrawn(lubo_ui::Screen screen)</code> | Fragt ab, ob diese Zielseite dem zuletzt erfolgreich gezeichneten Bildschirm entspricht. |
| 521 | <code>  {</code> | Öffnet den angekündigten Block in „hasDrawn“; die Schlussklammer beendet dessen Gültigkeitsbereich. |
| 522 | <code>    return hasDrawnScreen &amp;&amp; lastDrawnScreen == screen;</code> | Prüft vorhandene Anzeigehistorie und passende Seite; ein gescheiterter Transfer aktualisiert diese Historie nicht. |
| 523 | <code>  }</code> | Schließt den zugehörigen Block in „hasDrawn“. |
| 524 | <code>}</code> | Schließt den zugehörigen Block in „hasDrawn“. |

## Datei: include/lubo_activity.h

[Original öffnen](../../include/lubo_activity.h) · 82 Zeilen · SHA-256 (LF-normalisiert): `61e69e77a62ad561a283af2d3dbf6f50a0c4ab5dba2f3d5317df1a1e0c5f1b9a`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden dieser Headerdefinition. |
| 2 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 3 | <code>#include &lt;cstdint&gt;</code> | Stellt die Ganzzahltypen mit festgelegter Bitbreite bereit. |
| 4 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 5 | <code>namespace lubo_activity</code> | Ordnet beide Hilfsklassen dem Namensraum lubo_activity zu. |
| 6 | <code>{</code> | Öffnet den gerade angekündigten Block in „Ruhetimer und Nachrichtenhinweis“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 7 | <code>  class SleepTimer</code> | Definiert den Inaktivitätstimer unabhängig von Display und WLAN. |
| 8 | <code>  {</code> | Öffnet den gerade angekündigten Block in „Ruhetimer und Nachrichtenhinweis“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 9 | <code>  public:</code> | Öffentliche Methoden und Konstanten können vom UI-Controller aufgerufen werden. |
| 10 | <code>    static constexpr uint32_t kTimeoutMs = 5u * 60u * 1000u;</code> | Berechnet fünf Minuten als 300.000 Millisekunden mit vorzeichenlosen Ganzzahlen. |
| 11 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |

### begin (ab Originalzeile 12)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 12 | <code>    void begin(uint32_t now)</code> | Initialisiert den Timer mit einem vom Aufrufer gelieferten Zeitpunkt; dadurch ist die Klasse leicht testbar. |
| 13 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Ruhetimer und Nachrichtenhinweis“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 14 | <code>      lastActivity_ = now;</code> | Der Startzeitpunkt gilt als letzte Aktivität. |
| 15 | <code>      sleeping_ = false;</code> | Ein neuer Timer beginnt im Wachzustand. |
| 16 | <code>      suppressWakeRepeats_ = false;</code> | Es muss anfangs keine Wiederholung einer Aufwecktaste unterdrückt werden. |
| 17 | <code>    }</code> | Schließt den zugehörigen Block in „Ruhetimer und Nachrichtenhinweis“. |
| 18 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 19 | <code>    // True means consume the key: a wake press (including its repeats), or a</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 20 | <code>    // repeat received while asleep. Only a fresh press counts as activity.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |

### onKey (ab Originalzeile 21)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 21 | <code>    bool onKey(uint32_t now, bool repeated = false)</code> | Verarbeitet einen Tastendruck; repeated unterscheidet eine echte neue Taste von automatischer Wiederholung. |
| 22 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Ruhetimer und Nachrichtenhinweis“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 23 | <code>      if (repeated) return sleeping_ &#124;&#124; suppressWakeRepeats_;</code> | Wiederholungen wecken nicht selbst und werden während Ruhe oder nach der Wecktaste verbraucht. |
| 24 | <code>      lastActivity_ = now;</code> | Nur ein frischer Tastendruck setzt die Inaktivitätsfrist neu. |
| 25 | <code>      suppressWakeRepeats_ = sleeping_;</code> | Wenn diese Taste aus dem Schlaf kommt, werden auch ihre folgenden Wiederholungen unterdrückt. |
| 26 | <code>      if (!sleeping_) return false;</code> | Im bereits wachen Zustand ist die frische Taste eine normale Eingabe und wird nicht verbraucht. |
| 27 | <code>      sleeping_ = false;</code> | Ein frischer Tastendruck beendet den Ruhemodus. |
| 28 | <code>      return true;</code> | true bedeutet hier: Taste nur zum Aufwecken konsumieren, keine zusätzliche Aktion ausführen. |
| 29 | <code>    }</code> | Schließt den zugehörigen Block in „Ruhetimer und Nachrichtenhinweis“. |
| 30 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 31 | <code>    // Called independently of rendering/network events, which are not input.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |

### update (ab Originalzeile 32)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 32 | <code>    bool update(uint32_t now)</code> | Prüft die Fälligkeit des Ruhemodus mit einem expliziten Zeitpunkt. |
| 33 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Ruhetimer und Nachrichtenhinweis“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 34 | <code>      if (sleeping_ &#124;&#124; static_cast&lt;uint32_t&gt;(now - lastActivity_) &lt; kTimeoutMs)</code> | Bereits schlafend oder weniger als fünf Minuten inaktiv bedeutet keinen neuen Zustandswechsel. Unsigned-Subtraktion toleriert den Zeitüberlauf. |
| 35 | <code>        return false;</code> | Meldet in diesen Fällen keine Änderung. |
| 36 | <code>      sleeping_ = true;</code> | Nach abgelaufener Frist setzt die Klasse den Ruhemodus. |
| 37 | <code>      return true;</code> | Meldet genau diesen Eintritt, sodass der UI-Controller einmal das Ruhebild anfordern kann. |
| 38 | <code>    }</code> | Schließt den zugehörigen Block in „Ruhetimer und Nachrichtenhinweis“. |
| 39 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |

### sleeping (ab Originalzeile 40)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 40 | <code>    bool sleeping() const { return sleeping_; }</code> | Getter ohne Änderung des Zustands; const erlaubt den Aufruf an unveränderlichen Instanzen. |
| 41 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 42 | <code>  private:</code> | Folgende Felder sind nur innerhalb der Klasse veränderbar. |
| 43 | <code>    uint32_t lastActivity_ = 0;</code> | Speichert den Zeitpunkt des letzten frischen Tastendrucks. |
| 44 | <code>    bool sleeping_ = false;</code> | Speichert den Ruhemodus. |
| 45 | <code>    bool suppressWakeRepeats_ = false;</code> | Merkt die Sperre für Folgeereignisse der Aufwecktaste bis zum nächsten frischen Druck. |
| 46 | <code>  };</code> | Schließt den zugehörigen Block in „Ruhetimer und Nachrichtenhinweis“ und beendet die Typdefinition. |
| 47 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 48 | <code>  class InboxTracker</code> | Definiert die lokale Trennung zwischen bekanntem Eingang und tatsächlich dargestelltem Chat. |
| 49 | <code>  {</code> | Öffnet den gerade angekündigten Block in „Ruhetimer und Nachrichtenhinweis“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 50 | <code>  public:</code> | Öffentliche Inbox-Operationen für den UI-Controller. |
| 51 | <code>    // Cached incoming messages form a baseline, not a new-message alert.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |

### begin (ab Originalzeile 52)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 52 | <code>    void begin(uint64_t cachedIncomingSequence = 0)</code> | Initialisiert mit dem höchsten aus dem Cache wiederhergestellten Papa-Eingang, standardmäßig null. |
| 53 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Ruhetimer und Nachrichtenhinweis“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 54 | <code>      latest_ = readThrough_ = cachedIncomingSequence;</code> | Setzt neuesten und bereits gelesenen Stand gleich, damit der alte Cache kein neues Briefsymbol erzeugt. |
| 55 | <code>    }</code> | Schließt den zugehörigen Block in „Ruhetimer und Nachrichtenhinweis“. |
| 56 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 57 | <code>    // Call only for incoming messages, never local/outgoing entries.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |

### observe (ab Originalzeile 58)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 58 | <code>    bool observe(uint64_t sequence)</code> | Übernimmt eine neue eingehende Sequenz; ausgehende Sequenzen dürfen hier nicht übergeben werden. |
| 59 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Ruhetimer und Nachrichtenhinweis“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 60 | <code>      if (sequence &lt;= latest_) return false;</code> | Alte oder doppelte Eingänge ändern den Stand nicht. |
| 61 | <code>      latest_ = sequence;</code> | Merkt den neuen höchsten Eingang unabhängig von der Länge der sichtbaren Historie. |
| 62 | <code>      return true;</code> | Meldet einen tatsächlich neuen Eingang. |
| 63 | <code>    }</code> | Schließt den zugehörigen Block in „Ruhetimer und Nachrichtenhinweis“. |
| 64 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 65 | <code>    // Capture latest() before drawing chat, then acknowledge that snapshot</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 66 | <code>    // only after the real display update succeeds. Later arrivals stay unread.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |

### acknowledge (ab Originalzeile 67)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 67 | <code>    bool acknowledge(uint64_t drawnThrough)</code> | Bestätigt eine vor dem Zeichnen festgehaltene Sequenz erst nach erfolgreichem physischem Displaytransfer. |
| 68 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Ruhetimer und Nachrichtenhinweis“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 69 | <code>      const bool previous = unread();</code> | Merkt, ob zuvor ein Briefsymbol erforderlich war. |
| 70 | <code>      const uint64_t known = drawnThrough &lt; latest_ ? drawnThrough : latest_;</code> | Begrenzt die Bestätigung auf den aktuell bekannten höchsten Eingang. |
| 71 | <code>      if (known &gt; readThrough_) readThrough_ = known;</code> | Erhöht den angezeigten Stand nur, setzt ihn niemals zurück. |
| 72 | <code>      return previous != unread();</code> | Meldet, ob sich die Ungelesen-Eigenschaft dadurch geändert hat. |
| 73 | <code>    }</code> | Schließt den zugehörigen Block in „Ruhetimer und Nachrichtenhinweis“. |
| 74 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |

### unread (ab Originalzeile 75)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 75 | <code>    bool unread() const { return latest_ &gt; readThrough_; }</code> | Ungelesen bedeutet hier: höhere Papa-Sequenz bekannt als bereits auf dem Chatbild bestätigt. |

### latest (ab Originalzeile 76)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 76 | <code>    uint64_t latest() const { return latest_; }</code> | Gibt die höchste bekannte Eingangssequenz für einen Zeichen-Snapshot zurück. |
| 77 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 78 | <code>  private:</code> | Verbirgt die internen Zähler vor direkter Veränderung. |
| 79 | <code>    uint64_t latest_ = 0;</code> | Anfangs existiert kein bekannter Eingang. |
| 80 | <code>    uint64_t readThrough_ = 0;</code> | Anfangs wurde keine Eingangssequenz angezeigt. |
| 81 | <code>  };</code> | Schließt den zugehörigen Block in „Ruhetimer und Nachrichtenhinweis“ und beendet die Typdefinition. |
| 82 | <code>}</code> | Schließt den zugehörigen Block in „Ruhetimer und Nachrichtenhinweis“. |

## Datei: include/chat_poll_schedule.h

[Original öffnen](../../include/chat_poll_schedule.h) · 51 Zeilen · SHA-256 (LF-normalisiert): `2be6b8dd4045399268c8390a17acfc63bceed536fcbe4e02759f969512eb2ad8`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Schützt den Header vor doppelter Definition. |
| 2 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 3 | <code>#include &lt;cstdint&gt;</code> | Stellt uint32_t und int32_t bereit. |
| 4 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 5 | <code>namespace chat_api</code> | Die Klasse gehört zum API-Client-Namensraum. |
| 6 | <code>{</code> | Öffnet den gerade angekündigten Block in „Zeitplan des API-Workers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 7 | <code>  // Owned by the API worker. UI rest-state changes are handed to it separately.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 8 | <code>  class PollSchedule</code> | Enthält nur den Zeitplan, ohne HTTP, NVS oder UI; dies erleichtert gezielte Tests. |
| 9 | <code>  {</code> | Öffnet den gerade angekündigten Block in „Zeitplan des API-Workers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 10 | <code>  public:</code> | Beginn der von außen zugänglichen Schnittstelle. |
| 11 | <code>    static constexpr uint32_t kActiveMs = 5000;</code> | Aktives Abrufintervall: 5000 Millisekunden. |
| 12 | <code>    static constexpr uint32_t kRestMs = 10u * 60u * 1000u;</code> | Ruheintervall: zehn Minuten beziehungsweise 600.000 Millisekunden. |
| 13 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |

### setRestMode (ab Originalzeile 14)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 14 | <code>    bool setRestMode(bool resting, uint32_t now)</code> | Übernimmt einen gewünschten Ruhemodus samt aktuellem Zeitpunkt. |
| 15 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Zeitplan des API-Workers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 16 | <code>      if (resting == resting_) return false;</code> | Ein unveränderter Modus darf die bestehende Frist nicht bei jedem Workerumlauf neu starten. |
| 17 | <code>      resting_ = resting;</code> | Merkt den neuen Modus. |
| 18 | <code>      force_ = !resting;</code> | Beim Aufwachen wird force_ gesetzt; beim Eintritt in Ruhe wird eine alte Sofortanforderung gelöscht. |
| 19 | <code>      if (resting) deadline_ = now + kRestMs;</code> | Beginnt die volle Zehn-Minuten-Pause ab dem Ruheeintritt. |
| 20 | <code>      return true;</code> | Meldet einen tatsächlich übernommenen Moduswechsel. |
| 21 | <code>    }</code> | Schließt den zugehörigen Block in „Zeitplan des API-Workers“. |
| 22 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |

### due (ab Originalzeile 23)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 23 | <code>    bool due(uint32_t now) const</code> | Fragt ohne Zustandsänderung ab, ob ein HTTP-Abruf jetzt fällig ist. |
| 24 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Zeitplan des API-Workers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 25 | <code>      // Both intervals are below 2^31 ms, so subtraction handles rollover.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 26 | <code>      // An explicit flag keeps a legitimate deadline of zero meaningful.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 27 | <code>      return force_ &#124;&#124; static_cast&lt;int32_t&gt;(now - deadline_) &gt;= 0;</code> | Fällig bei erzwungenem Abruf oder erreichter Frist; die vorzeichenbehaftete Differenz ist für Intervalle unter 2^31 ms überlaufsicher. |
| 28 | <code>    }</code> | Schließt den zugehörigen Block in „Zeitplan des API-Workers“. |
| 29 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |

### completed (ab Originalzeile 30)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 30 | <code>    void completed(uint32_t now, bool success, bool hasMore)</code> | Plant nach Abschluss eines Abrufs die nächste Anfrage; success und hasMore stammen aus poll(). |
| 31 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Zeitplan des API-Workers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 32 | <code>      force_ = false;</code> | Verbraucht die vorherige Sofortanforderung. |
| 33 | <code>      // Finish a multi-page backlog promptly, even if the device is resting.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 34 | <code>      const uint32_t interval = success &amp;&amp; hasMore ? 50u :</code> | Bei erfolgreicher Seite mit Rückstand beträgt die Pause nur 50 ms. |
| 35 | <code>          (resting_ ? kRestMs : kActiveMs);</code> | Andernfalls gilt das Intervall des aktuellen Wach-/Ruhezustands. |
| 36 | <code>      deadline_ = now + interval;</code> | Setzt die Frist relativ zum Abschluss, nicht zum Start der vorigen Anfrage. |
| 37 | <code>    }</code> | Schließt den zugehörigen Block in „Zeitplan des API-Workers“. |
| 38 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |

### requestNow (ab Originalzeile 39)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 39 | <code>    void requestNow()</code> | Fordert einen sofortigen Abruf an, soweit der Modus dies erlaubt. |
| 40 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Zeitplan des API-Workers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 41 | <code>      if (!resting_) force_ = true;</code> | Im Ruhemodus wird ein gewöhnlicher Retry nicht als zusätzlicher GET erzwungen. |
| 42 | <code>    }</code> | Schließt den zugehörigen Block in „Zeitplan des API-Workers“. |
| 43 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |

### resting (ab Originalzeile 44)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 44 | <code>    bool resting() const { return resting_; }</code> | Gibt den aktuellen Planmodus zurück. |
| 45 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 46 | <code>  private:</code> | Nachfolgende Felder gehören allein zum Planobjekt. |
| 47 | <code>    uint32_t deadline_ = 0;</code> | Speichert die nächste Millisekundenfrist; der Startwert wird durch force_ ergänzt. |
| 48 | <code>    bool resting_ = false;</code> | Der anfängliche Modus ist wach. |
| 49 | <code>    bool force_ = true;</code> | Erzwingt den ersten Empfang beim Workerstart. |
| 50 | <code>  };</code> | Schließt den zugehörigen Block in „Zeitplan des API-Workers“ und beendet die Typdefinition. |
| 51 | <code>}</code> | Schließt den zugehörigen Block in „Zeitplan des API-Workers“. |

## Datei: include/lubo_display.h

[Original öffnen](../../include/lubo_display.h) · 49 Zeilen · SHA-256 (LF-normalisiert): `dfd84b4da09db43d1a56f1a78765c88e9db611eff4a458d4a84c5d6c2b88b6ef`


### Abhängigkeiten und Zustandsdefinitionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert die mehrfache Klassendefinition beim Einbinden. |
| 2 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 3 | <code>#include &lt;gdey/GxEPD2_420_GDEY042T81.h&gt;</code> | Bindet genau den Treiber des vorhandenen 4,2-Zoll-Panels ein. |
| 4 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 5 | <code>// Panel-specific border control, kept outside PlatformIO's dependency cache.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 6 | <code>class LuBoDisplayPanel : public GxEPD2_420_GDEY042T81</code> | Leitet eine eigene kleine Panelklasse vom Bibliothekstreiber ab, ohne dessen Installationsdateien zu verändern. |
| 7 | <code>{</code> | Öffnet den gerade angekündigten Block in „Angepasste Randsteuerung des E-Papers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 8 | <code>  using Base = GxEPD2_420_GDEY042T81;</code> | Macht den langen Basisklassennamen als Base nutzbar. |
| 9 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 10 | <code>public:</code> | Öffentlicher Konstruktor und überladene Refreshmethoden. |
| 11 | <code>  LuBoDisplayPanel(int16_t cs, int16_t dc, int16_t rst, int16_t busy)</code> | Der Konstruktor übernimmt die vier Steuerpins. |

### Base (ab Originalzeile 12)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 12 | <code>      : Base(cs, dc, rst, busy) {}</code> | Leitet alle Pins unverändert an den Basistreiber weiter; kein zusätzlicher Konstruktorcode. |
| 13 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |

### refresh (ab Originalzeile 14)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 14 | <code>  void refresh(bool partialUpdate = false) override</code> | Überschreibt die virtuelle Refreshmethode; standardmäßig wird ein Vollrefresh gewünscht. |
| 15 | <code>  {</code> | Öffnet den gerade angekündigten Block in „Angepasste Randsteuerung des E-Papers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 16 | <code>    if (partialUpdate)</code> | Prüft, ob der Aufrufer einen Teilrefresh anfordert. |
| 17 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Angepasste Randsteuerung des E-Papers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 18 | <code>      refresh(0, 0, WIDTH, HEIGHT);</code> | Nutzt dann die Koordinatenvariante für das ganze Panel mit dessen WIDTH und HEIGHT. |
| 19 | <code>      return;</code> | Beendet diesen Zweig ohne anschließenden Vollrefresh. |
| 20 | <code>    }</code> | Schließt den zugehörigen Block in „Angepasste Randsteuerung des E-Papers“. |
| 21 | <code>    setBorder(0x01); // LUT1: clean the border along with a full refresh.</code> | Beim Vollrefresh wird auch der Rand über Einstellung 0x01 gereinigt. |
| 22 | <code>    Base::refresh(false);</code> | Löst den eigentlichen Vollrefresh in der Basisklasse aus. |
| 23 | <code>  }</code> | Schließt den zugehörigen Block in „Angepasste Randsteuerung des E-Papers“. |
| 24 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |

### refresh (ab Originalzeile 25)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 25 | <code>  void refresh(int16_t x, int16_t y, int16_t width, int16_t height) override</code> | Überschreibt auch die Refreshvariante für einen rechteckigen Teilbereich. |
| 26 | <code>  {</code> | Öffnet den gerade angekündigten Block in „Angepasste Randsteuerung des E-Papers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 27 | <code>    if (_initial_refresh)</code> | Ein noch nicht initial gereinigtes Panel benötigt zuerst ein Vollbild. |
| 28 | <code>    {</code> | Öffnet den gerade angekündigten Block in „Angepasste Randsteuerung des E-Papers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 29 | <code>      refresh(false);</code> | Ruft dazu die eigene Vollrefreshvariante auf, einschließlich Randreinigung. |
| 30 | <code>      return;</code> | Ein zusätzlicher Teilrefresh ist dann nicht erforderlich. |
| 31 | <code>    }</code> | Schließt den zugehörigen Block in „Angepasste Randsteuerung des E-Papers“. |
| 32 | <code>    // SSD1683 register 0x3C, bits 7:6 = 10: follow VCOM, keeping the</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 33 | <code>    // border quiet instead of replaying LUT1 on every animation frame.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 34 | <code>    // This is also the Waveshare epd4in2_V2 partial-refresh setting:</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 35 | <code>    // https://github.com/waveshareteam/e-Paper/blob/master/Arduino/epd4in2_V2/epd4in2_V2.cpp</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 36 | <code>    setBorder(0x80);</code> | Stellt den Rand bei Teilupdates auf 0x80, damit er während Animationen nicht jedes Mal mitblinkt. |
| 37 | <code>    Base::refresh(x, y, width, height);</code> | Überlässt den rechteckigen Teilrefresh mit unveränderten Koordinaten der Bibliothek. |
| 38 | <code>  }</code> | Schließt den zugehörigen Block in „Angepasste Randsteuerung des E-Papers“. |
| 39 | <code></code> | Leerzeile zur Trennung der benachbarten Anweisungen; keine Laufzeitwirkung. |
| 40 | <code>private:</code> | Die direkte Registerhilfe ist kein Teil der öffentlichen API. |

### setBorder (ab Originalzeile 41)

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 41 | <code>  void setBorder(uint8_t value)</code> | Sendet einen neuen Wert für das Border-Waveform-Register. |
| 42 | <code>  {</code> | Öffnet den gerade angekündigten Block in „Angepasste Randsteuerung des E-Papers“; lokale Variablen gelten bis zur zugehörigen Schlussklammer. |
| 43 | <code>    // GxEPD2_BW writes the frame (including lazy controller init) before</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 44 | <code>    // refresh(), so init cannot overwrite this setting. Set it for every</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 45 | <code>    // refresh to also cover reinitialization after a BUSY timeout.</code> | Quellkommentar: dokumentiert die Absicht des folgenden beziehungsweise benachbarten Codes; wird nicht ausgeführt. |
| 46 | <code>    _writeCommand(0x3C);</code> | Wählt das Controllerregister 0x3C. |
| 47 | <code>    _writeData(value);</code> | Schreibt den übergebenen Randmodus an dieses Register. |
| 48 | <code>  }</code> | Schließt den zugehörigen Block in „Angepasste Randsteuerung des E-Papers“. |
| 49 | <code>};</code> | Schließt den zugehörigen Block in „Angepasste Randsteuerung des E-Papers“ und beendet die Typdefinition. |

## Stärken der aktuellen Aufteilung

- **Kleine Verantwortungsgrenzen:** Der Editor kann ohne WLAN oder Display geprüft werden; der Controller entscheidet über Seiten, der Renderer über Pixel und Transfers.
- **Ein Seitenbesitzer:** `PageState` liegt im Controller. Entwurf und Passwort haben je einen eigenen Editor; die Frameübergabe erzeugt keine zweite bearbeitbare Kopie.
- **Angezeigte Wirklichkeit bleibt entscheidend:** Inbox und Pferdezeit werden ausschließlich im Controller und erst nach `DisplayResult.completed` quittiert. Der ursprüngliche E-Paper-Erfolgsvertrag bleibt erhalten.
- **Übernommene Robustheit:** Cache vor dem ersten Bild, Scrollanker, API-/Pferderevisionen, verbrauchte Wake-Taste, BUSY-Wiederholung und 800 Teststartkarotten bleiben Teil des Ablaufs.
- **Erhalt bei Allokationsfehler:** Der Editor baut den neuen Text separat auf und übernimmt ihn erst nach erfolgreichem Zusammensetzen.

## Grenzen und sinnvolle nächste Schritte

| Grenze | Konkrete Bedeutung | Weiterarbeit |
| --- | --- | --- |
| Byteeditor | Cursor und Backspace arbeiten mit Einzelbytes. Das passt zur vorhandenen ASCII-Tastatur, reicht nicht für beliebige UTF-8-Zeichen. | Zeicheneingabe, Editor und Renderer gemeinsam erweitern. |
| RAM-Entwürfe | Die Modultrennung macht Eingaben nicht dauerhaft. Ein Neustart verliert ungesendete Eingaben; angenommenes Pending bleibt separat im API-Modul gesichert. | Bei Bedarf eine verzögerte Entwurfssicherung ergänzen. |
| Synchroner Renderer | Der Transfer läuft weiterhin im UI-Task. UI und WLANzustandsauswertung warten; Tastatur- und API-Worker laufen weiter. | Unnötige Zwischenframes vermeiden; ein weiterer Renderertask wäre eine eigene Nebenläufigkeitsänderung. |
| Statische Einzelinstanzen | Controller und Renderer besitzen weiterhin jeweils einen statischen Gerätezustand. | Erst bei Bedarf mehrere Instanzen und deren Besitzgrenzen entwerfen. |
| Ungeprüfter Tastaturstart | `setup` wertet `chat_keyboard::begin()` weiterhin nicht aus. | Sichtbaren Eingabefehler anbieten. |
| Geringe Fehlerrückmeldung bei Editorallokation | `insert` meldet false und erhält den alten Text. Der Controller zeigt dafür keine eigene Speichermeldung. | Allokationsfehler von voller Nachricht unterscheiden. |
| Feste Pixel und Schrift | Displaymaße, Blasenbreiten und Fontmessung bleiben im Renderer festgelegt. | Eine gemeinsame Layoutkonfiguration vor einem Display-/Fontwechsel einführen. |
| Layout erkennt Metadatenänderungen | Nachträgliche Textänderung unter derselben Kennung benötigt ein zusätzliches Änderungssignal. | Textrevision oder Textvergleich ergänzen, bevor Editiernachrichten implementiert werden. |
| Begrenzter Verlauf | Scrollen lädt keine älteren Einträge vom Server nach. | Rückwärtsabruf und eigenes UI-Lademodell ergänzen. |

## Konkrete Erweiterungen

**Lernspiel auf F1:** Lege dessen Modell getrennt von Darstellung an und nimm seine Quelle in `build_src_filter` auf. Ergänze Eingabe und Seitenübergänge in `lubo_ui.cpp::handleKey`, laufende Zeitlogik in `lubo_ui::update` und die Zeichenfunktion in `lubo_renderer.cpp::drawFrame`. Escape und Ruhemodus sollen das Modell passend schließen oder pausieren. Die Belohnung über `horse_game::awardCarrots` benötigt ein eindeutig nur einmal verarbeitetes Erfolgskriterium.

**Editorverhalten ändern:** Passe `chat_editor::Editor` und dessen Tests an. Die Controllerentscheidung, wann eine Sendung angenommen ist und wann ein Passwort verworfen werden darf, bleibt außerhalb des Editors. Ein Cursortest behauptet daher keine erfolgreiche Netzwerksendung.

**Schrift oder Blasengröße ändern:** Ändere im Renderer `characterWidth`, `chatText` und die Layoutkonstanten gemeinsam. Prüfe lange Wörter, Leerzeilen, 4096-Byte-Empfangstexte, Cursor am Textende und eine alte Scrollposition. Der Controller sollte dazu keine Pixelberechnung benötigen.

**Ruhefrist ändern:** `SleepTimer::kTimeoutMs` bleibt die Inaktivitätsfrist; `PollSchedule` besitzt davon getrennt die API-Intervalle. Bewahre die Regel, dass die erste Wake-Taste samt Wiederholungen keine Chat- oder Spielaktion auslöst.

**Späteren Startvorrat ändern:** `kHorseStartingCarrots` liegt jetzt in `lubo_ui.cpp`. Für die Testphase bleibt der Wert **800**. Eine spätere Änderung auf fünf betrifft nur neu angelegte Wallets und setzt vorhandene Vorräte nicht zurück.

## Prüfung und weiterhin offene Produktarbeit

Die [Editor-Hosttests](../../tests/editor-host/README.md) prüfen Einfügen, Cursorgrenzen, Löschen, unabhängige Chat-/Passwortinstanzen und 64-/512-Byte-Grenzen. Die [Controllerintegration](../../tests/ui-controller-host/README.md) verwendet die echte Seitensteuerung mit Dienst- und Rendererstubs für die Eingabe- und Anzeigeerfolgsgrenzen. Hosttests belegen keine echte Panelübertragung oder Routerverbindung. Der Firmwarebuild prüft zusätzlich die reale Zusammenstellung der Module; ein Upload ist dafür nicht nötig.

Der lokale Standardtestbefehl steht im [Handbuchüberblick](README.md). Dieser Generator prüft Originalcode, Zeilenabdeckung und die redaktionelle Zuordnung. Er startet keine Firmwaretests und führt keinen Upload aus. Aktuelle ausgeführte Prüfungen gehören in den jeweiligen Änderungsnachweis, nicht rückwirkend in alte Hardwareberichte.

F1–F5 bleiben Produktplatzhalter. Lernaufgaben, Erfolgskriterien und gegen Wiederholung geschützte Belohnungen fehlen weiterhin. Die Trennung in Editor, Seitensteuerung und Renderer ist umgesetzt und gehört nicht mehr zur offenen Arbeit. Weitere mögliche Aufgaben sind persistente Entwürfe, Unicode-Eingabe und bessere sichtbare Start-/Speicherfehler.


## Abdeckungsnachweis

Dieses Kapitel erklärt **1297 Originalzeilen in 12 Dateien**. Jede konkrete Erklärung ist an ihre tatsächliche Codezeile gebunden. Geänderte Logik ohne redaktionelle Aktualisierung bricht die Erzeugung ab. Die zentrale [Abdeckungsprüfung](ABDECKUNG.md) gleicht zusätzlich alle Kapitel mit den aktuellen Quellen ab.
