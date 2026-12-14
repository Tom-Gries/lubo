# STM32-Tastaturfirmware – jede Quellzeile erklärt

Dieses Kapitel erklärt die **separate Firmware auf dem KeebDeck Basic**, nicht den ESP-Tastaturdecoder aus Kapitel [03](03-tastatur-wlan-pferd.md). Der Quellumfang ist `keyboard/keebdeck_basic_i2c/` mit sieben Dateien und **362 Originalzeilen**. Jede Originalzeile erscheint in einer Tabellenzeile, einschließlich Leerzeilen, Kommentaren, Klammern, Make-Regeln und JSON. Der angegebene SHA-256-Wert identifiziert pro Datei den erklärten Stand vom 13. Dezember 2026.

Auf dem STM32 scannt QMK die 6 × 12 Tastenmatrix. Die Ergänzung kopiert ein eintreffendes Matrixereignis mit Zeile, Spalte und Druckzustand in einen I²C-FIFO. Parallel läuft die normale QMK-Keymap mit ihren USB-Tastencodes weiter. Der ESP liest dagegen **Matrixkoordinaten, keine QMK-Keycodes und keine fertigen Buchstaben**. Sein eigener Decoder in `src/chat_keyboard.cpp` muss daraus Text, Shift, Fn und Bedienaktionen machen.

## Zwei Programme und zwei Verarbeitungspfade

```mermaid
flowchart LR
    M[Physische Matrix 6 × 12] --> Q[QMK auf STM32F042]
    Q --> H[process_record_kb]
    H --> F[I²C-FIFO: 31 Ereignisse]
    F --> E[ESP-Polling und eigener Decoder]
    H --> U[process_record_user und QMK-Keymap]
    U --> P[USB-HID zum PC]
```

In `process_record_kb` wird der I²C-Auftrag **vor** `process_record_user` erzeugt. Deshalb verhindert der USB-Filter für drei Space-Kontakte keine I²C-Matrixereignisse. USB und ESP müssen die Kontakte jeweils selbst zu einer logischen Leertaste zusammenführen. Ein `return false` aus dem Userhook betrifft die weitere QMK-Verarbeitung, nicht die schon gespeicherte I²C-Kopie.

Dasselbe gilt für Fn: Die USB-Keymap enthält unter anderem Delete, F7 bis F12 und Home/Page-Up/Page-Down/End. Auf I²C werden weiterhin ihre Positionen übertragen. Der aktuelle ESP-Decoder bildet nur die dort ausdrücklich behandelten Kombinationen nach. Eine Änderung nur an der QMK-Keymap ändert darum nicht automatisch LuBos Texteingabe.

## Das vollständige I²C-Protokoll

Der STM32 ist Slave an der **7-Bit-Adresse 0x1F**. SCL liegt auf PB6 und SDA auf PB7. Der Master schreibt zuerst ein Byte als Registerzeiger und liest danach Daten. Der Zeiger bleibt über STOP erhalten und zählt beim Mehrbytelesen nicht automatisch weiter.

| Register | Lesen bewirkt |
| --- | --- |
| `0x00` | Liefert immer die feste Kennung `0x6B`. |
| `0x01` | Liefert die Zahl wartender Ereignisse, null bis 31; entfernt noch kein Ereignis. |
| `0x02` | Entfernt und liefert pro Byte das nächste Ereignis; leer liefert null. |
| andere | Liefert `0xFF`. |

Die Ereignisbits bedeuten `gedrückt = (b & 0x80) != 0`, `Zeile = (b >> 4) & 7`, `Spalte = b & 15`. Das reale Basic verwendet Zeilen null bis fünf und Spalten null bis elf. Das Protokoll hat keine gesonderten Felder für Zeichen oder Modifikatoren.

**Null ist ein gültiges Ereignis.** Escape liegt auf Matrixposition (0,0): Drücken ergibt `0x80`, Loslassen `0x00`. Ein Host muss COUNT lesen und genau diese Anzahl POP-Bytes auswerten. Er darf null weder überspringen noch als Ende erkennen. Während er liest, können neue Ereignisse dazukommen; sie werden bei der nächsten COUNT-Abfrage berücksichtigt.

Das Protokoll besitzt trotz derselben Adresse keine BBQ10-Kompatibilität. Eine fremde Bibliothek kann andere Register erwarten. Der hier passende Hostablauf ist direkt in [chat_keyboard.cpp:193](../../src/chat_keyboard.cpp#L193) umgesetzt.

## Was der Ringpuffer leistet und wo er Daten verliert

Das Array besitzt 32 Positionen. `head == tail` steht für leer; für voll muss eine Position frei bleiben. Daher passen **31 Ereignisse**, nicht 32. Ein Tastendruck samt Loslassen benötigt gewöhnlich zwei Ereignisse; mehrere Kontakte oder gleichzeitige Tasten benötigen entsprechend mehr.

Wenn `next == tail` ist, verwirft `kbd_i2c_push_event` das **neu eintreffende** Ereignis. Ältere Reihenfolge und Daten bleiben erhalten, aber es gibt keinen Überlaufzähler, Statusbit, Fehlerregister oder Rückgabewert. Der Host kann diesen Verlust nicht zuverlässig erkennen. Geht ein Loslassereignis verloren, kann sein lokaler Shift-/Fn-/Held-Zustand falsch bleiben oder eine Wiederholung weiterlaufen. Der unabhängige ESP-Tastaturtask mit regelmäßiger Abfrage senkt dieses Risiko, kann es aber prinzipiell nicht ausschließen.

Die spätere 128-Ereignisqueue des ESP ist ein **anderer** Puffer. Deren definierter Escape-Abbruch bei Überlauf repariert keinen schon zuvor unbemerkt übergelaufenen STM32-FIFO. Für robustere Wiederherstellung wären eine Protokollerweiterung mit Überlaufstatus und/oder eine aktuelle Matrixzustandsabfrage konkrete Ansatzpunkte.

## Belastbare Stärken

| Stärke | Wirkung und Fundstelle |
| --- | --- |
| Kleine Ergänzung bestehender QMK-Hooks | Board- und Userhooks bleiben aufgerufen; I²C wird als zusätzlicher Pfad eingebaut; [keebdeck_basic_i2c.c:12](../../keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c#L12), [17](../../keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c#L17), [22](../../keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c#L22). |
| Keine Speicherallokation im Ereignispfad | FIFO und Indizes sind statisch; push/pop brauchen keine Heapblöcke; [i2c_slave_kbd.c:42](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L42). |
| FIFO-Übergabe ist koordiniert | Der Erzeuger schreibt das Byte vor head und verwendet einen Systemlock. Der Verbraucher arbeitet in der ISR; [i2c_slave_kbd.c:59](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L59). |
| Protokoll berücksichtigt das Nullereignis ausdrücklich | Dokumentation und ESP-COUNT-Lesen behandeln Escape-Release als gültige Daten; [i2c_slave_kbd.c:20](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L20). |
| Kein Konflikt mit erster Matrixspalte | Der frühere Interruptausgang ist auf Basic absichtlich wirkungslos; PB6/PB7 dienen I²C, PA13 bleibt Matrix; [i2c_slave_kbd.c:53](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L53), [126](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L126). |
| USB-Space wird separat zusammengeführt | Nur erster Druck und letztes Loslassen erzeugen einen logischen USB-Spacezustand; [keymap.c:30](../../keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c#L30). |
| Native Tests greifen den echten Handler an | [i2c_fifo_test.c](../../keyboard/tests/i2c_fifo_test.c) nutzt die echten Slave- und Boardquellen mit Registerstubs, einschließlich 72 Positionen, Überlauf, Ringumlauf, STOP, NACK, Nullereignis und Userhookweitergabe. Das ist prüfbare Logik, keine bloß nachgebaute Musterimplementierung. |

## Schwächen, Annahmen und offene Verbesserungen

| Grenze | Folge und möglicher nächster Schritt |
| --- | --- |
| Unbemerkter FIFO-Überlauf | Verlust des neuesten Ereignisses ohne Hostwarnung; [i2c_slave_kbd.c:63](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L63). Ein neues Statusregister oder ein lesbarer Überlaufzähler mit definierter Rücksetzregel würde Verlust erkennbar machen. |
| Keine vollständige Zustandsabfrage | Das Protokoll liefert Änderungen, aber keinen aktuellen Matrixsnapshot. Ein verlorener Release lässt sich dadurch nicht sicher rekonstruieren; Registerauswahl in [i2c_slave_kbd.c:101](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L101). Eine Snapshot-Erweiterung müsste mit dem ESP gemeinsam definiert werden. |
| Feste Adresse und begrenztes Bitformat | Adresse 0x1F ist fest, Zeilen haben drei und Spalten vier Bits. `push_event` maskiert Werte, prüft aber nicht die reale Basic-Grenze 6 × 12; [i2c_slave_kbd.c:35](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L35), [60](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L60). Ein anderes Board braucht passende Grenzen und einen abgestimmten Host. |
| Hardware- und Coreannahmen | Fester TIMINGR-Wert, HSI-Kerntakt und ausgeschalteter HAL-I²C1-Treiber müssen zum vollständigen QMK-/ChibiOS-Build passen; [i2c_slave_kbd.c:9](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L9), [131](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L131). Ein anderer Takt erfordert eine neue Registerberechnung und Messung. |
| Nur ein Teil der Busfehler ist ausdrücklich behandelt | Die ISR behandelt ADDR, RXNE, TXIS, NACKF und STOPF. Separate Pfade für Busfehler, Arbitration-Loss oder Overrun sind hier nicht vorhanden; [i2c_slave_kbd.c:85](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L85). Ein definierter Fehler-/Recoverypfad wäre eine mögliche Erweiterung. |
| Polling ist Voraussetzung | Kein zusätzlicher Interruptausgang; ein langsamer oder angehaltener Host leert den kleinen FIFO nicht. Änderungen am Host müssen dessen unabhängige Abfrage erhalten; [i2c_slave_kbd.c:25](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c#L25). |
| USB-Keymap und ESP-Layout können auseinanderlaufen | Nur die Matrixpositionen werden übertragen. Neue QMK-Belegung oder Fn-Aktionen benötigen entsprechende Hostdecoderänderungen, wenn LuBo dasselbe Verhalten erhalten soll; [keebdeck_basic_i2c.c:23](../../keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c#L23). |
| USB-Spacezähler vertraut gepaarten Ereignissen | `space_press_count--` hat keine Unterlaufprüfung und der Zähler kein explizites Resetprotokoll; [keymap.c:32](../../keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c#L32), [44](../../keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c#L44). Der normale QMK-Ablauf liefert gepaarte Ereignisse; künstliche/fehlerhafte Sequenzen sollten bei einer Erweiterung gesondert behandelt werden. |
| Tests simulieren Register und Hooks | Die nativen Tests beweisen keine Buspegel, Pull-up-Bestückung, echte Interruptlatenz oder vollständige QMK-/ChibiOS-Laufzeit. Außerdem ist der separate Space-Userhook nicht derselbe Gegenstand wie der getestete Slave-/Boardhook; Details stehen in [keyboard/tests/README.md](../../keyboard/tests/README.md). |

Die Quellkommentare nennen reale 100-/400-kHz-Abnahme und Betrieb ohne USB als Hardwareprüfungen. Dieser Dokumentationsauftrag führt keine neue solche Messung aus. Ein vorhandener Projektnachweis oder die Bestätigung funktionierender Eingabe ersetzt insbesondere keine neue 400-kHz-Grenzmessung.

## Weiterverwenden: konkrete Arbeitsabläufe

### Einen anderen I²C-Host anschließen

1. Implementiere denselben Slavezugriff mit siebenbittiger Adresse 0x1F und zuerst gesetztem Registerzeiger. Beachte die vorhandene 3,3-V-Pin-/Pull-up-Auslegung; die Pinbelegung steht im Quellkopf und in [keyboard/README.md](../../keyboard/README.md).
2. Prüfe ID 0x6B. Lies COUNT und behandle Werte über 31 oder einen fehlgeschlagenen Buszugriff als Fehler.
3. Lies exakt COUNT Bytes aus POP. Bei blockweisem Lesen bleibt der Registerzeiger auf POP, sodass jedes weitere Byte eine weitere Entnahme ist.
4. Verarbeite auch 0x00 und begrenze Zeile/Spalte auf 6 × 12, bevor du in Tabellen zugreifst. Merke gedrückte Modifikatoren und fasse die drei Spacepositionen zusammen.
5. Frage unabhängig von langsamen Displayoperationen ab. Setze lokale Heldzustände nach Kommunikationsabbruch zurück; ein erkannter Busabbruch ist von unbemerktem FIFO-Überlauf zu unterscheiden.

### Das Protokoll um einen Überlaufstatus erweitern

1. Vergib eine bisher freie Registernummer und definiere genau, ob das Lesen nur anzeigt oder auch quittiert. Ändere bestehende ID-/COUNT-/POP-Bedeutungen nicht stillschweigend.
2. Setze den Status im Vollzweig von `kbd_i2c_push_event`, ohne die älteren FIFO-Einträge umzuschreiben. Lege für einen Zähler eine Sättigungs- oder Umlaufregel fest.
3. Erweitere den Register-switch der ISR um die neue Antwort. Zugriff aus Erzeuger und ISR muss koordiniert bleiben; ein zusätzliches `volatile` allein ist kein vollständiger Synchronisationsplan.
4. Erweitere den ESP-Decoder um Statusprüfung und einen definierten Recoveryablauf. Nur lokale Heldzustände zu löschen zeigt dem Host noch nicht, welche Tasten weiterhin physisch gehalten werden; dafür wäre ein Snapshot oder eine bewusste Freigaberegel nötig.
5. Ergänze einen nativen Test, der 31 Einträge füllt, einen weiteren verwirft, den neuen Status liest, quittiert und anschließend wieder korrekt Ereignisse verarbeitet.

### Keymap, Hardware oder Build anpassen

Eine USB-Belegung wird in `keymaps/default/keymap.c` geändert. Ein neues ESP-Zeichen benötigt zusätzlich eine passende Änderung in dessen `kPlain`/`kShift` beziehungsweise `translate`. Behalte für dieselbe Platine die 6 × 12 Matrixzuordnung und das USB-Remap bei, solange sich die physische Verdrahtung nicht ändert. Eine andere Platine braucht eine eigene geprüfte Definition; eine Firmware für eine ähnlich benannte 6 × 11 Tastatur ist nicht automatisch passend.

Der STM32-Build erfolgt im vollständigen, auf den dokumentierten Stand festgelegten QMK-Quellbaum. Die Buildvorbereitung steht in [keyboard/README.md](../../keyboard/README.md); `rules.mk` bindet hier nur die Zusatzquelle ein. Das PlatformIO-Ziel des Hauptprojekts baut die ESP-Anwendung und ersetzt diesen QMK-Build nicht. Vorhandene Herkunfts- und Lizenzdateien bleiben Teil des weiterverwendeten Quellpakets; siehe [keyboard/LICENSE-GPL-2.0.txt](../../keyboard/LICENSE-GPL-2.0.txt).

Die vorhandene Logik lässt sich aus dem Projektordner mit `./keyboard/tests/run.ps1` gegen Registerstubs prüfen. Dafür werden die vorhandenen Visual Studio C++ Build Tools verwendet. Dieser Test öffnet und programmiert keine Geräte. Ein ARM/QMK-Build und ein realer Bustest prüfen andere Eigenschaften und dürfen nicht als durch diesen Hosttest erledigt gelten.

Die nachfolgenden Tabellen erläutern jede Originalzeile. Für diesen Auftrag werden nur Dokumentationsdateien erzeugt; es erfolgt kein Firmwareupload, kein Flashen und keine Änderung von STM32-Optionbytes.


## Datei: keyboard/keebdeck_basic_i2c/i2c_slave_kbd.h

Quelle: [keyboard/keebdeck_basic_i2c/i2c_slave_kbd.h](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.h) · **12 Zeilen** · SHA-256 (LF-normalisiert): `b58d82becbc001a92d6eb1b748c136067db7e11e2dab2c7d769e258ad95ee5d7`


### Öffentliche Slave-Schnittstelle

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>// Copyright 2026 eggfly (TypixDeck / TypixDeck)</code> | Erhält den übernommenen Urheberhinweis für den I²C-Slave von eggfly beziehungsweise TypixDeck. |
| 2 | <code>// SPDX-License-Identifier: GPL-2.0-or-later</code> | Kennzeichnet die Datei mit dem im Original angegebenen SPDX-Lizenzausdruck GPL-2.0-or-later. |
| 3 | <code>//</code> | Trennt die Herkunftshinweise optisch von der Beschreibung der Schnittstelle; der Kommentar führt nichts aus. |
| 4 | <code>// I2C slave interface: streams every matrix key event to the ESP32-S3.</code> | Beschreibt den Ausgang der Schnittstelle: Matrix-Tastenereignisse gehen über den Slave an den ESP-Host. Dessen aktuelles PlatformIO-Ziel ist separat konfiguriert. |
| 5 | <code>// See i2c_slave_kbd.c for the register map / event byte format.</code> | Verweist für Register und Ereignisbits auf die Implementierungsdatei; der Header definiert selbst kein anderes Paketformat. |
| 6 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden dieses Headers in derselben Übersetzungseinheit. |
| 7 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Öffentliche Slave-Schnittstelle“ ohne Laufzeitwirkung. |
| 8 | <code>#include &lt;stdint.h&gt;</code> | Liefert uint8_t für Zeile, Spalte und die Einbyte-Registerdaten. |
| 9 | <code>#include &lt;stdbool.h&gt;</code> | Liefert bool für den Druck-/Loslasszustand im C-Code. |
| 10 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Öffentliche Slave-Schnittstelle“ ohne Laufzeitwirkung. |
| 11 | <code>void kbd_i2c_slave_init(void);</code> | Deklariert die einmalige Initialisierung von FIFO, Pins, I²C1 und Interrupt. |
| 12 | <code>void kbd_i2c_push_event(uint8_t row, uint8_t col, bool pressed);</code> | Deklariert das Einreihen eines physischen Matrixereignisses mit Zeile, Spalte und gedrückt/frei; ein QMK-Keycode wird nicht übertragen. |

## Datei: keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c

Quelle: [keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c](../../keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c) · **140 Zeilen** · SHA-256 (LF-normalisiert): `9fb01682ec738c15010a4abacec334cf2c0e26ef37635908db9ddca4710c64f8`


### Herkunft, Hardwareannahmen und vollständiger Protokollvertrag

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>// Copyright 2026 eggfly (TypixDeck / TypixDeck)</code> | Erhält den Urheberhinweis des übernommenen I²C-Slavecodes. |
| 2 | <code>// SPDX-License-Identifier: GPL-2.0-or-later</code> | Kennzeichnet den im Original festgelegten SPDX-Lizenzausdruck. |
| 3 | <code>//</code> | Trennt den Lizenzkopf von der Herkunfts- und Hardwarebeschreibung. |
| 4 | <code>// KeebDeck Basic adaptation, 2026-12-11, of TypixDeck's existing STM32F042</code> | Dokumentiert die Anpassung für KeebDeck Basic am angegebenen Datum. |
| 5 | <code>// I2Cv2 slave implementation (e7832754567bc008b9e117d728794d9f9f75278a).</code> | Nennt den festen Upstream-Commit der übernommenen STM32F042-I²Cv2-Implementierung, damit sich die Herkunft nachvollziehen lässt. |
| 6 | <code>// PB6=SCL, PB7=SDA. The original Basic design has 4.7k pull-ups R5/R6 to</code> | Dokumentiert PB6 als SCL, PB7 als SDA und die vorgesehenen 4,7-kOhm-Pull-ups des Basic-Designs. |
| 7 | <code>// 3.3V; confirm that the actual board has these resistors populated.</code> | Beschreibt die vorgesehene 3,3-V-Busspannung und die noch am konkreten Board zu prüfende Bestückung; die Zeile konfiguriert keine Hardware. |
| 8 | <code>//</code> | Trennt die Pinbeschreibung von der Taktkonfiguration. |
| 9 | <code>// QMK's GENERIC_STM32_F042X6 configuration keeps HSI enabled, selects HSI</code> | Beschreibt die erwartete QMK-Plattformkonfiguration mit eingeschaltetem HSI-Oszillator. |
| 10 | <code>// as the I2C1 kernel clock and disables the competing HAL I2C1 driver.</code> | Ergänzt HSI als I²C1-Kerneltakt und den ausgeschalteten konkurrierenden HAL-I²C1-Treiber; diese Voraussetzungen liegen im vollständigen QMK-Aufbau. |
| 11 | <code>//</code> | Trennt die Taktannahmen vom Registerprotokoll. |
| 12 | <code>// Slave address: 0x1F (7-bit). This is the existing TypixDeck protocol,</code> | Dokumentiert die siebenbittige Slaveadresse 0x1F und die Herkunft des Protokolls aus TypixDeck. |
| 13 | <code>// NOT the BBQ10 register protocol, despite using the same address.</code> | Warnt, dass dieselbe Adresse keine Kompatibilität zum BBQ10-Protokoll bedeutet. |
| 14 | <code>// Write one register-pointer byte, then read one or more bytes:</code> | Beschreibt den Zugriff: zuerst einen Registerzeiger schreiben, danach ein oder mehrere Bytes lesen. |
| 15 | <code>//   0x00 ID          fixed protocol identifier 0x6B (retained from upstream)</code> | Dokumentiert ID-Register null mit der festen Kennung 0x6B. |
| 16 | <code>//   0x01 FIFO_COUNT  number of queued key events (0..31)</code> | Dokumentiert Register eins als Zahl wartender Ereignisse mit höchstens 31 nutzbaren Einträgen. |
| 17 | <code>//   0x02 FIFO_POP    each byte removes one event; empty reads return 0x00</code> | Dokumentiert Register zwei als Entnahme eines Ereignisses je gelesenem Byte; bei leerem FIFO wird null geliefert. |
| 18 | <code>// The register pointer does not auto-increment and persists across STOP.</code> | Definiert zwei wichtige Regeln: kein automatisches Weiterzählen des Registerzeigers und kein Zurücksetzen durch STOP. |
| 19 | <code>//</code> | Trennt Registerbeschreibung und Bitformat der Ereignisse. |
| 20 | <code>// Event byte: bit7=pressed, bits6:4=row (0..5), bits3:0=column (0..11).</code> | Definiert Druckstatus in Bit sieben, Matrixzeile in Bits vier bis sechs und Matrixspalte in den unteren vier Bits. |
| 21 | <code>// On the original 6x12 Basic, release of Esc at (0,0) IS a valid 0x00.</code> | Erklärt den Sonderfall Escape-Loslassen an Matrixposition null/null: Das vollständig kodierte Ereignis ist selbst das Byte 0x00. |
| 22 | <code>// The host must read FIFO_COUNT and consume exactly that many events;</code> | Fordert deshalb den Host auf, COUNT zuerst zu lesen und exakt diese Ereigniszahl zu entnehmen. |
| 23 | <code>// it must not discard zero-valued events or use zero as an end marker.</code> | Verbietet die falsche Interpretation eines Nullbytes als Ende oder als ungültiges Ereignis. |
| 24 | <code>//</code> | Trennt das Datenformat von der Entscheidung gegen eine separate Interruptleitung. |
| 25 | <code>// No interrupt output: PA13 is Basic matrix COL0, not an available INT</code> | Erklärt den Pinfkonflikt: PA13 gehört im Basic zur ersten Matrixspalte und darf nicht als zusätzlicher Interruptausgang belegt werden. |
| 26 | <code>// pin. Poll FIFO_COUNT. FIFO/ISR logic is retained from upstream.</code> | Legt Polling des FIFO-Zählers fest und dokumentiert die Übernahme der bestehenden FIFO-/ISR-Logik. |
| 27 | <code>//</code> | Trennt die Interruptentscheidung von den Taktannahmen. |
| 28 | <code>// TIMINGR is retained for the upstream 8MHz I2C1 kernel configuration.</code> | Dokumentiert, dass der feste TIMINGR-Wert für die übernommenen 8 MHz I²C1-Kerneltakt ausgelegt ist. |
| 29 | <code>// Actual 100/400kHz bus operation still requires hardware validation.</code> | Begrenzt die Aussage des Codes: Reale Busfunktion bei 100 beziehungsweise 400 kHz muss an Hardware geprüft werden; der Kommentar ist kein Messergebnis. |
| 30 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Herkunft, Hardwareannahmen und vollständiger Protokollvertrag“ ohne Laufzeitwirkung. |

### Abhängigkeiten, Registerkonstanten und FIFO-Zustand

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 31 | <code>#include "quantum.h"</code> | Bindet QMK-Grundtypen, Tastenereignisse und die ChibiOS-Systemfunktionen ein. |
| 32 | <code>#include &lt;hal.h&gt;</code> | Bindet Hardwareabstraktion, STM32-Register, Pinmodi, Takt- und Interruptfunktionen ein. |
| 33 | <code>#include "i2c_slave_kbd.h"</code> | Prüft die Implementierung gegen die öffentliche Slave-Schnittstelle. |
| 34 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Registerkonstanten und FIFO-Zustand“ ohne Laufzeitwirkung. |
| 35 | <code>#define KBD_I2C_ADDR 0x1F</code> | Legt die siebenbittige I²C-Adresse fest; die Registerdarstellung mit verschobenem Wert folgt erst in der Initialisierung. |
| 36 | <code>#define KBD_ID_BYTE  0x6B</code> | Legt die feste Protokollkennung fest, die der ESP beim Erkennen des Keyboards erwartet. |
| 37 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Registerkonstanten und FIFO-Zustand“ ohne Laufzeitwirkung. |
| 38 | <code>#define REG_ID         0x00</code> | Benennt die Registernummer für das ID-Byte. |
| 39 | <code>#define REG_FIFO_COUNT 0x01</code> | Benennt die Registernummer für die aktuell wartende Ereignisanzahl. |
| 40 | <code>#define REG_FIFO_POP   0x02</code> | Benennt die Registernummer, deren Lesen jeweils ein FIFO-Ereignis verbraucht. |
| 41 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Registerkonstanten und FIFO-Zustand“ ohne Laufzeitwirkung. |
| 42 | <code>#define FIFO_LEN 32   // power of two not required; indices always &lt; FIFO_LEN</code> | Reserviert 32 Ringpositionen; Moduloarithmetik erlaubt prinzipiell auch andere Längen, aber eine Position bleibt als Leer/Voll-Unterscheidung unbenutzt. |
| 43 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Registerkonstanten und FIFO-Zustand“ ohne Laufzeitwirkung. |
| 44 | <code>static volatile uint8_t s_fifo[FIFO_LEN];</code> | Legt den privaten Ringpuffer an; volatile hält die Zugriffe zwischen Hauptkontext und ISR sichtbar, ersetzt aber keine Synchronisation. |
| 45 | <code>static volatile uint8_t s_head;    // producer (key events)</code> | Hält den Schreibindex des Ereigniserzeugers; der statische Wert beginnt beim Programmstart mit null. |
| 46 | <code>static volatile uint8_t s_tail;    // consumer (I2C ISR)</code> | Hält den Leseindex des I²C-Interruptverbrauchers; Gleichheit mit head bedeutet leer. |
| 47 | <code>static volatile uint8_t s_regptr;</code> | Merkt das zuletzt vom Master geschriebene Register, unabhängig von einzelnen STOP-Bedingungen. |
| 48 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten, Registerkonstanten und FIFO-Zustand“ ohne Laufzeitwirkung. |

### fifo_count und int_line_update

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 49 | <code>static inline uint8_t fifo_count(void) {</code> | Definiert die interne Berechnung der aktuellen Ringbelegung; inline erlaubt eine direkte Einbettung des kurzen Aufrufs. |
| 50 | <code>    return (uint8_t)((s_head + FIFO_LEN - s_tail) % FIFO_LEN);</code> | Berechnet den Abstand von tail zu head modulo 32; das Ergebnis liegt zwischen null und 31 und wird als Byte geliefert. |
| 51 | <code>}</code> | Schließt fifo_count nach Rückgabe der Belegung. |
| 52 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „fifo_count und int_line_update“ ohne Laufzeitwirkung. |
| 53 | <code>// Keep the upstream notification hook; no GPIO is touched on Basic.</code> | Erhält den Upstream-Benachrichtigungshook als Funktionsstelle, obwohl auf dem Basic keine GPIO-Ausgabe erfolgt. |
| 54 | <code>static void int_line_update(void) {</code> | Definiert den absichtlich leeren Benachrichtigungshook, den Erzeuger und Verbraucher weiter aufrufen dürfen. |
| 55 | <code>    // KeebDeck Basic adaptation, 2026-12-11: PA13 is matrix COL0.</code> | Begründet die Anpassung erneut mit der Belegung PA13 als erste Matrixspalte. |
| 56 | <code>    // No spare INT pin is required; the ESP polls REG_FIFO_COUNT.</code> | Legt fest, dass kein Ersatz-Interruptpin nötig ist, weil der ESP das COUNT-Register abfragt. |
| 57 | <code>}</code> | Schließt den Hook ohne Hardwarewirkung. |
| 58 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „fifo_count und int_line_update“ ohne Laufzeitwirkung. |

### kbd_i2c_push_event: Ereignis erzeugen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 59 | <code>void kbd_i2c_push_event(uint8_t row, uint8_t col, bool pressed) {</code> | Beginnt den öffentlichen Erzeugerpfad: QMK liefert Zeile, Spalte und Druckzustand. |
| 60 | <code>    uint8_t b = (uint8_t)((pressed ? 0x80 : 0x00) &#124; ((row &amp; 0x07) &lt;&lt; 4) &#124; (col &amp; 0x0F));</code> | Kodiert den Druckstatus als 0x80, begrenzt die Zeile auf drei und die Spalte auf vier Bits und kombiniert sie mit bitweisem Oder. |
| 61 | <code>    chSysLock();</code> | Betritt den ChibiOS-Systemlock, damit die anschließende Veröffentlichung des FIFO-Eintrags zum Interruptkontext koordiniert ist. |
| 62 | <code>    uint8_t next = (uint8_t)((s_head + 1) % FIFO_LEN);</code> | Berechnet die nächste Ringposition mit Umlauf von der letzten Position zu null. |
| 63 | <code>    if (next != s_tail) {   // on overflow the newest event is dropped</code> | Erkennt einen freien Platz daran, dass der nächste Schreibindex nicht den Leseindex erreicht; andernfalls wird das neue Ereignis ohne Statusmeldung verworfen. |
| 64 | <code>        s_fifo[s_head] = b;</code> | Schreibt das vollständige Ereignisbyte an die aktuelle noch freie Schreibposition. |
| 65 | <code>        s_head = next;</code> | Veröffentlicht erst danach den weitergerückten Schreibindex, damit ein Leser kein noch ungeschriebenes Ereignis sieht. |
| 66 | <code>    }</code> | Schließt den Nur-bei-Platz-Zweig; im Vollfall bleiben FIFO und Schreibindex unverändert. |
| 67 | <code>    int_line_update();</code> | Ruft den auf diesem Board wirkungslosen Benachrichtigungshook auch nach einem verworfenen Ereignis auf. |
| 68 | <code>    chSysUnlock();</code> | Verlässt den Systemlock und gibt die vorher gesperrte Verarbeitung wieder frei. |
| 69 | <code>}</code> | Schließt den Erzeugerpfad ohne Rückgabe eines Erfolgs- oder Überlaufwerts. |
| 70 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „kbd_i2c_push_event: Ereignis erzeugen“ ohne Laufzeitwirkung. |

### fifo_pop_isr: Ereignis verbrauchen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 71 | <code>static uint8_t fifo_pop_isr(void) {</code> | Definiert die interne Ereignisentnahme, die ausschließlich aus der I²C-ISR aufgerufen wird. |
| 72 | <code>    if (s_head == s_tail) {</code> | Prüft leeren FIFO durch Gleichheit von Schreib- und Leseindex. |
| 73 | <code>        return 0x00;</code> | Liefert bei leerem FIFO null, ohne einen Index zu verändern; das Byte ist allein nicht von einem echten Escape-Release unterscheidbar. |
| 74 | <code>    }</code> | Schließt die Leerprüfung, sodass der folgende Zugriff nur bei vorhandenem Ereignis erfolgt. |
| 75 | <code>    uint8_t b = s_fifo[s_tail];</code> | Liest das nächste FIFO-Byte an der aktuellen Verbraucherposition. |
| 76 | <code>    s_tail = (uint8_t)((s_tail + 1) % FIFO_LEN);</code> | Rückt den Verbraucherindex mit Ringumlauf um eins vor und gibt damit genau einen Platz frei. |
| 77 | <code>    int_line_update();</code> | Ruft den leeren Basic-Benachrichtigungshook nach der Entnahme auf. |
| 78 | <code>    return b;</code> | Liefert das zuvor gelesene Ereignisbyte an die Registerantwort zurück. |
| 79 | <code>}</code> | Schließt die interne FIFO-Entnahme. |
| 80 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „fifo_pop_isr: Ereignis verbrauchen“ ohne Laufzeitwirkung. |

### Vector9C: I²C-Interrupt behandeln

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 81 | <code>// I2C1 global interrupt (IRQ 23 -&gt; vector offset 0x9C on STM32F0)</code> | Dokumentiert die STM32F0-Zuordnung von I²C1 zu IRQ23 und dem Vektoroffset 0x9C. |
| 82 | <code>OSAL_IRQ_HANDLER(Vector9C) {</code> | Definiert mit dem ChibiOS-OSAL-Makro den Interrupt-Handler Vector9C für I²C1. |
| 83 | <code>    OSAL_IRQ_PROLOGUE();</code> | Führt den vorgeschriebenen OSAL-Eintritt in die Interruptbehandlung aus. |
| 84 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Vector9C: I²C-Interrupt behandeln“ ohne Laufzeitwirkung. |
| 85 | <code>    uint32_t isr = I2C1-&gt;ISR;</code> | Liest die I²C-Statusflags einmal in einen lokalen Snapshot; die folgenden unabhängigen if-Zweige können mehrere darin gesetzte Flags behandeln. |
| 86 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Vector9C: I²C-Interrupt behandeln“ ohne Laufzeitwirkung. |
| 87 | <code>    if (isr &amp; I2C_ISR_ADDR) {</code> | Prüft, ob die Slaveadresse gerade erkannt wurde. |
| 88 | <code>        if (isr &amp; I2C_ISR_DIR) {</code> | Prüft innerhalb der Adressphase die Richtung: DIR bedeutet Slave sendet zum lesenden Master. |
| 89 | <code>            // Slave-transmitter phase starting: flush stale TXDR</code> | Begründet, warum vor dem neuen Lesetransfer ein alter Senderegisterinhalt verworfen wird. |
| 90 | <code>            I2C1-&gt;ISR = I2C_ISR_TXE;</code> | Setzt das TXE-Bit in ISR, um den vorhandenen TXDR-Inhalt für die neue Senderphase zu leeren. |
| 91 | <code>        }</code> | Schließt die richtungsabhängige Senderegisterbereinigung. |
| 92 | <code>        I2C1-&gt;ICR = I2C_ICR_ADDRCF;</code> | Bestätigt die Adresserkennung durch Schreiben von ADDRCF ins Interrupt-Clear-Register. |
| 93 | <code>    }</code> | Schließt den ADDR-Zweig. |
| 94 | <code>    if (isr &amp; I2C_ISR_RXNE) {</code> | Prüft, ob ein vom Master geschriebenes Byte im Empfangsregister vorliegt. |
| 95 | <code>        // Master write: (re)position the register pointer. Extra written</code> | Dokumentiert, dass Master-Schreiben ausschließlich der Wahl des Registerzeigers dient. |
| 96 | <code>        // bytes just keep overwriting it; no writable registers yet.</code> | Erklärt, dass auch weitere Schreibbytes nur den Zeiger erneut überschreiben; es gibt hier keine schreibbaren Datenregister. |
| 97 | <code>        s_regptr = (uint8_t)I2C1-&gt;RXDR;</code> | Übernimmt das Byte aus RXDR als neuen Registerzeiger; es wird nicht als Taste oder FIFO-Inhalt interpretiert. |
| 98 | <code>    }</code> | Schließt den Empfangs-/Registerwahlzweig. |
| 99 | <code>    if (isr &amp; I2C_ISR_TXIS) {</code> | Prüft, ob der Master ein weiteres Sendebyte vom Slave benötigt. |
| 100 | <code>        uint8_t v;</code> | Reserviert eine lokale Bytevariable für die zu liefernde Registerantwort. |
| 101 | <code>        switch (s_regptr) {</code> | Wählt die Antwort anhand des zuletzt geschriebenen Registerzeigers. |
| 102 | <code>            case REG_ID:         v = KBD_ID_BYTE;    break;</code> | Liefert für das ID-Register stets 0x6B und beendet diesen switch-Zweig. |
| 103 | <code>            case REG_FIFO_COUNT: v = fifo_count();   break;</code> | Liefert für COUNT den momentanen FIFO-Abstand, ohne ein Ereignis zu entfernen. |
| 104 | <code>            case REG_FIFO_POP:   v = fifo_pop_isr(); break;</code> | Liefert für POP ein Ereignis und verbraucht es; bei leerem FIFO liefert die Hilfsfunktion null. |
| 105 | <code>            default:             v = 0xFF;           break;</code> | Liefert für unbekannte Registernummern 0xFF als festgelegten Ersatzwert. |
| 106 | <code>        }</code> | Schließt die Registerauswahl; jeder Zweig hat v gesetzt. |
| 107 | <code>        I2C1-&gt;TXDR = v;</code> | Schreibt das ausgewählte Antwortbyte in TXDR und bedient damit die aktuelle Sendeanforderung. |
| 108 | <code>    }</code> | Schließt den TXIS-Zweig; der Registerzeiger wird dabei absichtlich nicht erhöht. |
| 109 | <code>    if (isr &amp; I2C_ISR_NACKF) {</code> | Prüft die NACK-Flagge, etwa wenn der Master das letzte Byte seines Lesevorgangs nicht mehr bestätigt. |
| 110 | <code>        I2C1-&gt;ICR = I2C_ICR_NACKCF;</code> | Löscht die NACK-Flagge durch ihr vorgesehenes Clearbit, damit sie den Handler nicht erneut auslöst. |
| 111 | <code>    }</code> | Schließt die NACK-Behandlung. |
| 112 | <code>    if (isr &amp; I2C_ISR_STOPF) {</code> | Prüft eine empfangene STOP-Bedingung am Ende eines Bustelegramms. |
| 113 | <code>        I2C1-&gt;ICR = I2C_ICR_STOPCF;</code> | Löscht nur die STOP-Flagge; FIFO und Registerzeiger bleiben erhalten. |
| 114 | <code>    }</code> | Schließt die STOP-Behandlung. |
| 115 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Vector9C: I²C-Interrupt behandeln“ ohne Laufzeitwirkung. |
| 116 | <code>    OSAL_IRQ_EPILOGUE();</code> | Führt den vorgeschriebenen OSAL-Austritt aus der Interruptbehandlung aus. |
| 117 | <code>}</code> | Schließt den gesamten I²C1-Interrupt-Handler. |
| 118 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Vector9C: I²C-Interrupt behandeln“ ohne Laufzeitwirkung. |

### kbd_i2c_slave_init: Hardware starten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 119 | <code>void kbd_i2c_slave_init(void) {</code> | Beginnt die einmalige Slaveinitialisierung nach dem QMK-Keyboardstart. |
| 120 | <code>    s_head = s_tail = 0;</code> | Setzt beide Ringindizes gemeinsam auf null; alte Ereignisse sind danach logisch verworfen. |
| 121 | <code>    s_regptr = REG_ID;</code> | Setzt das Startregister auf ID, damit ein erstes Lesen ohne vorherige Registerwahl die Kennung liefert. |
| 122 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „kbd_i2c_slave_init: Hardware starten“ ohne Laufzeitwirkung. |
| 123 | <code>    rccEnableAPB1(RCC_APB1ENR_I2C1EN, true);</code> | Aktiviert den APB1-Takt des I²C1-Peripherieblocks; das zweite Argument steuert die Makrooption für den Takt im Low-Power-Kontext. |
| 124 | <code>    rccResetAPB1(RCC_APB1RSTR_I2C1RST);</code> | Setzt I²C1 über das APB1-Resetbit in einen definierten Ausgangszustand zurück. |
| 125 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „kbd_i2c_slave_init: Hardware starten“ ohne Laufzeitwirkung. |
| 126 | <code>    // PB6=I2C1_SCL, PB7=I2C1_SDA, AF1 open-drain (external pull-ups)</code> | Dokumentiert die Pins und Alternate Function eins mit Open-Drain; die nötigen Pull-ups kommen von der Platine. |
| 127 | <code>    palSetLineMode(B6, PAL_MODE_ALTERNATE(1) &#124; PAL_STM32_OTYPE_OPENDRAIN);</code> | Schaltet PB6 in die I²C1-Alternativfunktion und Open-Drain für SCL. |
| 128 | <code>    palSetLineMode(B7, PAL_MODE_ALTERNATE(1) &#124; PAL_STM32_OTYPE_OPENDRAIN);</code> | Schaltet PB7 entsprechend für SDA; PA13 wird nicht als Interruptpin angerührt. |
| 129 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „kbd_i2c_slave_init: Hardware starten“ ohne Laufzeitwirkung. |
| 130 | <code>    I2C1-&gt;CR1 = 0;                       // PE=0 while configuring</code> | Deaktiviert das I²C-Peripherie-Enable PE während der folgenden Registerkonfiguration. |
| 131 | <code>    I2C1-&gt;TIMINGR = 0x00310309;          // RM0091: 8 MHz kernel, 400 kHz</code> | Setzt den festen übernommenen Timingregisterwert für die dokumentierte 8-MHz-Kerntaktannahme; diese Zuweisung misst keine tatsächliche Busgeschwindigkeit. |
| 132 | <code>    I2C1-&gt;OAR1 = 0;</code> | Löscht das erste eigene Adressregister, bevor Adresse und Aktivierung neu geschrieben werden. |
| 133 | <code>    I2C1-&gt;OAR1 = I2C_OAR1_OA1EN &#124; (KBD_I2C_ADDR &lt;&lt; 1);</code> | Aktiviert Own Address eins und schreibt die siebenbittige Slaveadresse an die vom Register verlangte um ein Bit verschobene Position. |
| 134 | <code>    I2C1-&gt;CR1 = I2C_CR1_PE &#124; I2C_CR1_ADDRIE &#124; I2C_CR1_RXIE &#124; I2C_CR1_TXIE &#124;</code> | Aktiviert I²C1 sowie Interruptquellen für Adresse, Empfang und Sendeanforderung. |
| 135 | <code>                I2C_CR1_STOPIE &#124; I2C_CR1_NACKIE;</code> | Aktiviert zusätzlich STOP- und NACK-Interrupts; weitere Busfehlerquellen werden hier nicht gesondert behandelt. |
| 136 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „kbd_i2c_slave_init: Hardware starten“ ohne Laufzeitwirkung. |
| 137 | <code>    nvicEnableVector(I2C1_IRQn, 3);</code> | Aktiviert den I²C1-Interrupt im NVIC mit Priorität drei, damit die gesetzten Peripheriequellen den Handler auslösen können. |
| 138 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „kbd_i2c_slave_init: Hardware starten“ ohne Laufzeitwirkung. |
| 139 | <code>    // KeebDeck Basic: leave PA13 under the QMK matrix driver.</code> | Dokumentiert abschließend den Pinvertrag: PA13 bleibt beim QMK-Matrixtreiber. |
| 140 | <code>}</code> | Schließt die Slaveinitialisierung. |

## Datei: keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c

Quelle: [keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c](../../keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c) · **25 Zeilen** · SHA-256 (LF-normalisiert): `54280fd588df75481c693eb4e000130a30ccd99b025aeed98df1f71be0959ed5`


### Herkunft und QMK-Abhängigkeiten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>// Copyright 2025 Solder Party</code> | Erhält den Urheberhinweis für die ursprüngliche Basic-Tastaturintegration von Solder Party. |
| 2 | <code>// Copyright 2026 eggfly (TypixDeck / TypixDeck)</code> | Erhält zusätzlich den Urheberhinweis für den übernommenen TypixDeck-I²C-Anteil. |
| 3 | <code>// SPDX-License-Identifier: GPL-2.0-or-later</code> | Kennzeichnet den im Original angegebenen SPDX-Lizenzausdruck GPL-2.0-or-later. |
| 4 | <code>//</code> | Trennt Lizenzkopf und Anpassungsbeschreibung ohne Laufzeitwirkung. |
| 5 | <code>// KeebDeck Basic I2C integration, 2026-12-11. Original 6x12 matrix,</code> | Dokumentiert den Einbau der I²C-Erweiterung in die ursprüngliche 6-mal-12-Matrix am angegebenen Datum. |
| 6 | <code>// keymap and USB remap retained; I2C event hooks reused from TypixDeck.</code> | Beschreibt, dass Keymap und USB-Pinremap beibehalten und die I²C-Ereignishooks ergänzt wurden. |
| 7 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Herkunft und QMK-Abhängigkeiten“ ohne Laufzeitwirkung. |
| 8 | <code>#include "hal.h"</code> | Bindet Hardwaredefinitionen wie SYSCFG und dessen USB-Remapbit ein. |
| 9 | <code>#include "quantum.h"</code> | Bindet QMK-Ereignistypen sowie Keyboard-/Userhooks ein. |
| 10 | <code>#include "i2c_slave_kbd.h"</code> | Bindet die zwei öffentlichen I²C-Slavefunktionen ein. |
| 11 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Herkunft und QMK-Abhängigkeiten“ ohne Laufzeitwirkung. |

### board_init: USB-Pinremap

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 12 | <code>void board_init(void) {</code> | Definiert den QMK-Boardinitialisierungshook für die boardspezifische USB-Verdrahtung. |
| 13 | <code>    // Remap PA11-&gt;PA9 and PA12-&gt;PA10 for USB (original Basic wiring).</code> | Dokumentiert das auf diesem Board nötige Umschalten der USB-Signale von den Standardpins auf PA9/PA10. |
| 14 | <code>    SYSCFG-&gt;CFGR1 &#124;= SYSCFG_CFGR1_PA11_PA12_RMP;</code> | Setzt das Remapbit per Oder-Zuweisung in SYSCFG, ohne andere CFGR1-Einstellungen zu löschen. |
| 15 | <code>}</code> | Schließt die boardspezifische USB-Initialisierung. |
| 16 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „board_init: USB-Pinremap“ ohne Laufzeitwirkung. |

### keyboard_post_init_kb: Slave starten

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 17 | <code>void keyboard_post_init_kb(void) {</code> | Definiert den Keyboardhook nach der allgemeinen QMK-Initialisierung. |
| 18 | <code>    kbd_i2c_slave_init();</code> | Startet den I²C-Slave mit geleertem FIFO, gewählten Pins und aktiviertem Handler. |
| 19 | <code>    keyboard_post_init_user();</code> | Ruft danach den optionalen Userhook auf, damit dessen vorhandene Startlogik weiterhin ausgeführt wird. |
| 20 | <code>}</code> | Schließt den Keyboard-Post-Init-Hook. |
| 21 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „keyboard_post_init_kb: Slave starten“ ohne Laufzeitwirkung. |

### process_record_kb: Matrixereignis und Userhook

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 22 | <code>bool process_record_kb(uint16_t keycode, keyrecord_t *record) {</code> | Definiert den Hook für QMK-Tastenereignisse; keycode gehört zum QMK-Pfad und record enthält die Matrixposition. |
| 23 | <code>    kbd_i2c_push_event(record-&gt;event.key.row, record-&gt;event.key.col, record-&gt;event.pressed);</code> | Stellt zuerst die rohe Zeile, Spalte und Druckinformation in den I²C-FIFO; der nachfolgende USB-Keymapfilter kann diese Kopie nicht mehr unterdrücken. |
| 24 | <code>    return process_record_user(keycode, record);</code> | Übergibt das ursprüngliche QMK-Keycode-/Record-Paar an den Userhook und übernimmt dessen bool-Rückgabe für die weitere QMK-Verarbeitung. |
| 25 | <code>}</code> | Schließt den Keyboard-Ereignishook. |

## Datei: keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c

Quelle: [keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c](../../keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c) · **53 Zeilen** · SHA-256 (LF-normalisiert): `b09f256496b34ed57a346ede4b5319a5d3107adcc89bbf346497153b7979fe42`


### Abhängigkeiten und eigene Space-Keycodes

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>// Copyright 2025 Solder Party</code> | Erhält den Urheberhinweis der originalen Basic-Standardkeymap. |
| 2 | <code>// SPDX-License-Identifier: GPL-2.0-or-later</code> | Kennzeichnet deren SPDX-Lizenzausdruck GPL-2.0-or-later. |
| 3 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten und eigene Space-Keycodes“ ohne Laufzeitwirkung. |
| 4 | <code>#include QMK_KEYBOARD_H</code> | Bindet den durch QMK ausgewählten Keyboardheader einschließlich LAYOUT und Tastencodes ein. |
| 5 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten und eigene Space-Keycodes“ ohne Laufzeitwirkung. |
| 6 | <code>enum CUSTOM_KEYCODES {</code> | Beginnt eine Aufzählung eigener QMK-Keycodes für die zusätzlichen Leertastenkontakte. |
| 7 | <code>  KC_SPC2 = SAFE_RANGE,</code> | Legt KC_SPC2 ab SAFE_RANGE außerhalb der schon verwendeten Standard-Keycodes an. |
| 8 | <code>  KC_SPC3,</code> | Vergibt den nächsten eigenen Wert für den dritten Leertastenkontakt KC_SPC3. |
| 9 | <code>};</code> | Schließt die Aufzählung eigener Keycodes mit dem bei einer C-Typdeklaration nötigen Semikolon. |
| 10 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Abhängigkeiten und eigene Space-Keycodes“ ohne Laufzeitwirkung. |

### keymaps: Grundebene und gehaltene Fn-Ebene

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 11 | <code>const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {</code> | Definiert unveränderliche QMK-Keymaps im Programmspeicher; die Dimensionen verwenden die vom Keyboard generierten Matrixgrößen. |
| 12 | <code>    [0] = LAYOUT(</code> | Beginnt die Grundebene null über das LAYOUT-Makro, das die folgenden Positionen auf die Matrix abbildet. |
| 13 | <code>        KC_ESC,  KC_F1,   _______, KC_F2,   KC_F3,   KC_F4,   KC_F5,   KC_F6,   KC_BSPC, KC_MINS, KC_LBRC, KC_ENT,</code> | Belegt die oberste Matrixreihe mit Escape, F1, reserviertem transparentem Platz, F2 bis F6, Backspace, Minus, linker Klammer und Enter. |
| 14 | <code>        KC_GRV,  KC_1,    KC_2,    KC_3,    KC_4,    KC_5,    KC_6,    KC_7,    KC_8,    KC_9,    KC_0,    KC_EQL,</code> | Belegt die nächste Reihe mit Gravis, Ziffern eins bis null und Gleichheitszeichen. |
| 15 | <code>        KC_E,    KC_Q,    KC_W,    KC_TAB,  KC_R,    KC_T,    KC_Y,    KC_U,    KC_I,    KC_O,    KC_P,    KC_RBRC,</code> | Belegt die dritte Matrixreihe in der tatsächlichen Basic-Reihenfolge E, Q, W, Tab, R bis P und rechter Klammer. |
| 16 | <code>        MO(1),   KC_A,    KC_S,    KC_D,    KC_F,    KC_G,    KC_H,    KC_J,    KC_K,    KC_L,    KC_SCLN, KC_QUOT,</code> | Belegt den ersten Kontakt mit MO(1), also gehaltener Fn-Ebene eins; die übrigen Positionen enthalten A bis L, Semikolon und Apostroph. |
| 17 | <code>        KC_LSFT, KC_Z,    KC_X,    KC_C,    KC_V,    KC_B,    KC_N,    KC_M,    KC_COMM, KC_DOT,  KC_SLSH, KC_UP,</code> | Belegt die fünfte Reihe mit linker Shifttaste, Z bis M, Komma, Punkt, Schrägstrich und Pfeil nach oben. |
| 18 | <code>        KC_LCTL, KC_LGUI, KC_LALT, KC_BSLS, KC_SPC,  KC_SPC2, KC_SPC3, KC_RALT, KC_LEFT, KC_DOWN, KC_RGHT, KC_RSFT</code> | Belegt die letzte Reihe mit Modifikatoren, Backslash, drei getrennten Space-Keycodes, rechtem Alt, Pfeilen links/unten/rechts und rechter Shifttaste. |
| 19 | <code>    ),</code> | Schließt die LAYOUT-Argumentliste der Grundebene und trennt sie von der nächsten Ebene. |
| 20 | <code>    [1] = LAYOUT(</code> | Beginnt Ebene eins, die durch Halten von MO(1) auf der Grundebene aktiviert wird. |
| 21 | <code>        _______, _______, _______, _______, _______, _______, _______, _______, KC_DEL,  KC_F11,  _______, _______,</code> | Lässt die meisten oberen Positionen transparent zur darunterliegenden Ebene; Backspace wird Delete und Minus wird F11. |
| 22 | <code>        _______, KC_F1,   KC_F2,   KC_F3,   KC_F4,   KC_F5,   KC_F6,   KC_F7,   KC_F8,   KC_F9,   KC_F10,  KC_F12,</code> | Macht die Ziffernpositionen zu F1 bis F10 und die Gleichheitsposition zu F12; Gravis bleibt transparent. |
| 23 | <code>        _______, _______, _______, _______, _______, _______, _______, _______, _______, _______, _______, _______,</code> | Lässt die gesamte dritte Reihe unverändert durch die darunterliegende Ebene bestimmen. |
| 24 | <code>        _______, _______, _______, _______, _______, _______, _______, _______, _______, _______, _______, _______,</code> | Lässt auch die mittlere Buchstabenreihe transparent; Fn benötigt keine eigene neue Textbelegung. |
| 25 | <code>        _______, _______, _______, _______, _______, _______, _______, _______, _______, _______, _______, KC_PGUP,</code> | Lässt die fünfte Reihe transparent, außer dass die Aufwärtspfeilposition Page Up erzeugt. |
| 26 | <code>        _______, _______, _______, _______, BL_STEP, BL_STEP, BL_STEP, _______, KC_HOME, KC_PGDN, KC_END,  _______</code> | Belegt die drei Leertastenkontakte mit Helligkeitswechsel BL_STEP und die Pfeilpositionen mit Home, Page Down und End; Modifikatoren bleiben transparent. |
| 27 | <code>    ),</code> | Schließt die LAYOUT-Argumentliste von Ebene eins. |
| 28 | <code>};</code> | Schließt die vollständige Initialisierung des zweiebenigen Keymaparrays. |
| 29 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „keymaps: Grundebene und gehaltene Fn-Ebene“ ohne Laufzeitwirkung. |

### process_record_user: Spacekontakte im USB-Pfad zusammenführen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 30 | <code>// Prevent sending multiple space presses if more than one space dome is pressed at the same time</code> | Beschreibt den Zweck des folgenden USB-Filters: Mehrere gedrückte Space-Kontakte sollen nicht mehrere logische USB-Leerzeichen auslösen. |
| 31 | <code>bool process_record_user(uint16_t keycode, keyrecord_t *record) {</code> | Definiert den Userhook der Keymap; er erhält bereits den von QMK für die aktive Ebene bestimmten Keycode. |
| 32 | <code>    static uint8_t space_press_count = 0;</code> | Merkt die Zahl aktuell gedrückter Space-Kontakte über mehrere Ereignisse hinweg. |
| 33 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „process_record_user: Spacekontakte im USB-Pfad zusammenführen“ ohne Laufzeitwirkung. |
| 34 | <code>    switch (keycode) {</code> | Wählt Sonderverarbeitung anhand des QMK-Keycodes und nicht anhand der Matrixposition. |
| 35 | <code>        case KC_SPC:</code> | Beginnt die gemeinsame Behandlung des normalen Spacecodes ohne eigenen abschließenden break. |
| 36 | <code>        case KC_SPC2:</code> | Nimmt KC_SPC2 in denselben Fall auf, damit der zweite Dome logisch zur selben Taste gehört. |
| 37 | <code>        case KC_SPC3:</code> | Nimmt auch KC_SPC3 in den gemeinsamen Leertastenfall auf. |
| 38 | <code>            if (record-&gt;event.pressed) {</code> | Unterscheidet neu gedrückte Kontakte von losgelassenen Kontakten. |
| 39 | <code>                if (space_press_count == 0)</code> | Prüft, ob dies der erste gerade gedrückte Kontakt der logischen Leertaste ist. |
| 40 | <code>                    register_code(KC_SPC);</code> | Meldet nur bei diesem ersten Kontakt einen USB-Space-Druck über register_code. |
| 41 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „process_record_user: Spacekontakte im USB-Pfad zusammenführen“ ohne Laufzeitwirkung. |
| 42 | <code>                space_press_count++;</code> | Zählt den neuen gedrückten Kontakt unabhängig davon, ob es der erste, zweite oder dritte war. |
| 43 | <code>            } else {</code> | Schließt den Druckzweig und beginnt den Loslasszweig desselben Spaceereignisses. |
| 44 | <code>                space_press_count--;</code> | Verringert die Zahl gehaltener Space-Kontakte; es gibt hier keine zusätzliche Unterlaufprüfung, gepaarte QMK-Ereignisse werden vorausgesetzt. |
| 45 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „process_record_user: Spacekontakte im USB-Pfad zusammenführen“ ohne Laufzeitwirkung. |
| 46 | <code>                if (space_press_count == 0)</code> | Prüft, ob nach diesem Loslassen kein weiterer Space-Kontakt mehr gehalten wird. |
| 47 | <code>                  unregister_code(KC_SPC);</code> | Meldet dann genau ein USB-Space-Loslassen über unregister_code. |
| 48 | <code>            }</code> | Schließt den Loslasszweig der Spacebehandlung. |
| 49 | <code>            return false;</code> | Unterbindet für die drei Space-Keycodes die weitere Standardverarbeitung, da register/unregister sie bereits als eine logische Taste behandelt haben. |
| 50 | <code>    }</code> | Schließt die Keycode-Fallunterscheidung; alle anderen Keycodes wurden darin nicht verändert. |
| 51 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „process_record_user: Spacekontakte im USB-Pfad zusammenführen“ ohne Laufzeitwirkung. |
| 52 | <code>    return true;</code> | Gibt alle anderen Tastencodes für die normale weitere QMK-Verarbeitung frei. |
| 53 | <code>}</code> | Schließt den Keymap-Userhook. |

## Datei: keyboard/keebdeck_basic_i2c/config.h

Quelle: [keyboard/keebdeck_basic_i2c/config.h](../../keyboard/keebdeck_basic_i2c/config.h) · **5 Zeilen** · SHA-256 (LF-normalisiert): `30634a533ed0b0f56350fd3ee7deb39ba17a1453e1850e8735f53d343fae9e0e`


### Betrieb ohne aktiven USB-Host

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>#pragma once</code> | Verhindert mehrfaches Einbinden dieses QMK-Konfigurationsheaders. |
| 2 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „Betrieb ohne aktiven USB-Host“ ohne Laufzeitwirkung. |
| 3 | <code>// Keep matrix scanning and I2C event delivery active with 3.3V power only,</code> | Dokumentiert die Anforderung, Matrixabtastung und I²C-Ereignisse schon mit reiner 3,3-V-Versorgung aktiv zu halten. |
| 4 | <code>// even if no USB host is attached or a previously attached host suspends.</code> | Erweitert diese Anforderung auf fehlenden USB-Host beziehungsweise einen zuvor verbundenen suspendierten Host. |
| 5 | <code>#define NO_USB_STARTUP_CHECK</code> | Definiert den QMK-Schalter NO_USB_STARTUP_CHECK; die wirksame USB-/Suspendbehandlung ergibt sich zusammen mit dem festgelegten QMK-Core, nicht aus einem eigenen Loop in dieser Datei. |

## Datei: keyboard/keebdeck_basic_i2c/rules.mk

Quelle: [keyboard/keebdeck_basic_i2c/rules.mk](../../keyboard/keebdeck_basic_i2c/rules.mk) · **3 Zeilen** · SHA-256 (LF-normalisiert): `948f822699541d00027b16872f3794c9a9f724b5d8bd74944dcbf249d584591c`


### QMK-Bauoptionen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>LTO_ENABLE = yes</code> | Aktiviert Link Time Optimization im QMK-Build; der Linker kann über Übersetzungseinheiten hinweg optimieren. |
| 2 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „QMK-Bauoptionen“ ohne Laufzeitwirkung. |
| 3 | <code>SRC += i2c_slave_kbd.c</code> | Ergänzt die zusätzliche I²C-Slaveimplementierung in der Quellenliste; Keyboard- und Keymapdatei werden über die üblichen QMK-Regeln gefunden. |

## Datei: keyboard/keebdeck_basic_i2c/keyboard.json

Quelle: [keyboard/keebdeck_basic_i2c/keyboard.json](../../keyboard/keebdeck_basic_i2c/keyboard.json) · **124 Zeilen** · SHA-256 (LF-normalisiert): `34629cf6f33ba6506bf5054e46d46c6442783fa58e17b84f3d175aadb835d1d0`


### Hardware, USB- und QMK-Features

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 1 | <code>{</code> | Öffnet das gesamte JSON-Objekt der QMK-Keyboarddefinition; JSON enthält Daten für den Build und keine direkt laufende C-Funktion. |
| 2 | <code>    "backlight": {</code> | Öffnet die Konfiguration der Tastaturhintergrundbeleuchtung. |
| 3 | <code>        "pin": "A15",</code> | Wählt STM32-Pin PA15 als Backlight-Ausgang; dies ist keine zusätzliche I²C-Interruptleitung. |
| 4 | <code>        "levels": 8,</code> | Konfiguriert acht Helligkeitsstufen für die QMK-Hintergrundbeleuchtung. |
| 5 | <code>        "driver": "software"</code> | Wählt den softwarebasierten QMK-Backlighttreiber. |
| 6 | <code>    },</code> | Schließt das Backlightobjekt; das Komma trennt es vom folgenden obersten Konfigurationsfeld. |
| 7 | <code>    "bootloader": "stm32-dfu",</code> | Legt stm32-dfu als QMK-Bootloadertyp fest; dieses Feld führt selbst keinen Bootloaderwechsel und keinen Flashvorgang aus. |
| 8 | <code>    "diode_direction": "ROW2COL",</code> | Legt die Matrixscanrichtung ROW2COL für die generierte QMK-Konfiguration fest. |
| 9 | <code>    "dynamic_keymap": {</code> | Öffnet die Vorgabe für die Anzahl dynamischer Keymapebenen. |
| 10 | <code>        "layer_count": 2</code> | Legt dafür zwei Ebenen fest; auch die hier vorhandene statische Keymap definiert die Grund- und die Fn-Ebene. |
| 11 | <code>    },</code> | Schließt das Objekt für die dynamische Keymapkonfiguration. |
| 12 | <code>    "features": {</code> | Öffnet die beim QMK-Build ein- oder auszuschaltenden Funktionsmerkmale. |
| 13 | <code>        "backlight": true,</code> | Schaltet die Backlightunterstützung ein; Pin und Stufen stehen weiter oben. |
| 14 | <code>        "bootmagic": true,</code> | Aktiviert QMK-Bootmagic und damit dessen Startkombinationsfunktionen; der konkrete Ablauf liegt im QMK-Core. |
| 15 | <code>        "command": true,</code> | Aktiviert die QMK-Commandfunktion für die dort definierten Tastaturbefehle. |
| 16 | <code>        "console": true,</code> | Aktiviert die QMK-Konsole für Diagnoseausgaben; sie ist vom I²C-Ereignisprotokoll getrennt. |
| 17 | <code>        "extrakey": false,</code> | Deaktiviert zusätzliche USB-System-/Medientastencodes des Extrakey-Features. |
| 18 | <code>        "mousekey": false,</code> | Deaktiviert die QMK-Maustastenfunktion. |
| 19 | <code>        "nkro": false</code> | Deaktiviert NKRO im USB-Pfad; die I²C-Seite bleibt trotzdem ein FIFO einzelner Matrixereignisse. |
| 20 | <code>    },</code> | Schließt das Objekt der Feature-Schalter. |
| 21 | <code>    "keyboard_name": "KeebDeck Basic",</code> | Setzt den von QMK verwendeten Keyboardnamen auf KeebDeck Basic. |
| 22 | <code>    "maintainer": "solderparty",</code> | Nennt solderparty als Maintainer der zugrundeliegenden Keyboarddefinition. |
| 23 | <code>    "manufacturer": "Solder Party",</code> | Setzt den Herstellertext auf Solder Party. |
| 24 | <code>    "matrix_pins": {</code> | Öffnet die Definition der physischen Matrixpins. |
| 25 | <code>        "ghost": true,</code> | Aktiviert die Ghosting-bezogene Matrixkonfiguration für den QMK-Aufbau; dieses Flag ersetzt keine Auswertung der realen Schaltung. |
| 26 | <code>        "cols": ["A13", "A14", "B3", "A1", "A2", "A3", "A4", "A5", "A6", "A7", "B0", "B1"],</code> | Ordnet zwölf Matrixspalten den Pins PA13, PA14, PB3, PA1 bis PA7 sowie PB0 und PB1 zu; PA13 und PA14 stehen daher im Tastaturbetrieb für die Matrix in Verwendung. |
| 27 | <code>        "rows": ["A0", "F1", "F0", "B8", "B5", "B4"]</code> | Ordnet sechs Matrixzeilen den Pins PA0, PF1, PF0, PB8, PB5 und PB4 zu. |
| 28 | <code>    },</code> | Schließt die Matrixpindefinition; PB6 und PB7 bleiben für den zusätzlichen I²C-Slave außerhalb dieser Liste. |
| 29 | <code>    "processor": "STM32F042",</code> | Wählt den STM32F042 als Zielprozessor für den QMK-Build; der ESP aus dem Hauptprojekt ist ein anderer Mikrocontroller. |
| 30 | <code>    "url": "https://keebdeck.solder.party/basic",</code> | Hinterlegt die Produkt-Webadresse als Metadatum; es wird von dieser Zeile keine Netzwerkanfrage ausgeführt. |
| 31 | <code>    "usb": {</code> | Öffnet die Metadaten des USB-Geräts. |
| 32 | <code>        "device_version": "1.0.0",</code> | Setzt die im USB-Descriptor angegebene Geräteversion auf 1.0.0. |
| 33 | <code>        "pid": "0x1209",</code> | Setzt die konfigurierte USB-Produktkennung auf den Hexwert 0x1209; das ist keine I²C-Adresse. |
| 34 | <code>        "vid": "0xC182"</code> | Setzt die konfigurierte USB-Herstellerkennung auf den Hexwert 0xC182. |
| 35 | <code>    },</code> | Schließt die USB-Metadaten. |
| 36 | <code>    "settings": {</code> | Öffnet Vorgaben für die beim Start anzuwendenden Tastatureinstellungen. |
| 37 | <code>        "backlight": {</code> | Öffnet darin die Backlight-Standardeinstellung. |
| 38 | <code>            "level": 3</code> | Setzt die voreingestellte Hintergrundbeleuchtung auf Stufe drei. |
| 39 | <code>        }</code> | Schließt die Backlight-Standardeinstellung ohne weiteres gleichrangiges Feld in settings. |
| 40 | <code>    },</code> | Schließt das gesamte Settingsobjekt. |

### LAYOUT: alle 72 Positionen einzeln zuordnen

| Zeile | Code | Erklärung |
| --- | --- | --- |
| 41 | <code>    "layouts": {</code> | Öffnet die Definition der benannten Tastaturlayouts. |
| 42 | <code>        "LAYOUT": {</code> | Öffnet das hier einzige Layout mit dem Namen LAYOUT, auf das die C-Keymap Bezug nimmt. |
| 43 | <code>            "layout": [</code> | Öffnet dessen geordnete Liste von Layoutpositionen; ihre Reihenfolge bestimmt die Argumentfolge des LAYOUT-Makros. |
| 44 | <code>                {"matrix": [0, 0], "x": 0, "y": 0},</code> | Ordnet die Grundebenenposition „Escape“ der Matrixzeile 0, Spalte 0 und der Layoutkoordinate x=0, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 45 | <code>                {"matrix": [0, 1], "x": 1, "y": 0},</code> | Ordnet die Grundebenenposition „F1“ der Matrixzeile 0, Spalte 1 und der Layoutkoordinate x=1, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 46 | <code>                {"matrix": [0, 2], "x": 2, "y": 0},</code> | Ordnet die Grundebenenposition „reservierter transparenter Platz“ der Matrixzeile 0, Spalte 2 und der Layoutkoordinate x=2, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 47 | <code>                {"matrix": [0, 3], "x": 3, "y": 0},</code> | Ordnet die Grundebenenposition „F2“ der Matrixzeile 0, Spalte 3 und der Layoutkoordinate x=3, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 48 | <code>                {"matrix": [0, 4], "x": 4, "y": 0},</code> | Ordnet die Grundebenenposition „F3“ der Matrixzeile 0, Spalte 4 und der Layoutkoordinate x=4, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 49 | <code>                {"matrix": [0, 5], "x": 5, "y": 0},</code> | Ordnet die Grundebenenposition „F4“ der Matrixzeile 0, Spalte 5 und der Layoutkoordinate x=5, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 50 | <code>                {"matrix": [0, 6], "x": 6, "y": 0},</code> | Ordnet die Grundebenenposition „F5“ der Matrixzeile 0, Spalte 6 und der Layoutkoordinate x=6, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 51 | <code>                {"matrix": [0, 7], "x": 7, "y": 0},</code> | Ordnet die Grundebenenposition „F6“ der Matrixzeile 0, Spalte 7 und der Layoutkoordinate x=7, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 52 | <code>                {"matrix": [0, 8], "x": 8, "y": 0},</code> | Ordnet die Grundebenenposition „Backspace“ der Matrixzeile 0, Spalte 8 und der Layoutkoordinate x=8, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 53 | <code>                {"matrix": [0, 9], "x": 9, "y": 0},</code> | Ordnet die Grundebenenposition „Minus“ der Matrixzeile 0, Spalte 9 und der Layoutkoordinate x=9, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 54 | <code>                {"matrix": [0, 10], "x": 10, "y": 0},</code> | Ordnet die Grundebenenposition „linke eckige Klammer“ der Matrixzeile 0, Spalte 10 und der Layoutkoordinate x=10, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 55 | <code>                {"matrix": [0, 11], "x": 11, "y": 0},</code> | Ordnet die Grundebenenposition „Enter“ der Matrixzeile 0, Spalte 11 und der Layoutkoordinate x=11, y=0 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 56 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „LAYOUT: alle 72 Positionen einzeln zuordnen“ ohne Laufzeitwirkung. |
| 57 | <code>                {"matrix": [1, 0], "x": 0, "y": 1},</code> | Ordnet die Grundebenenposition „Gravis“ der Matrixzeile 1, Spalte 0 und der Layoutkoordinate x=0, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 58 | <code>                {"matrix": [1, 1], "x": 1, "y": 1},</code> | Ordnet die Grundebenenposition „Ziffer 1“ der Matrixzeile 1, Spalte 1 und der Layoutkoordinate x=1, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 59 | <code>                {"matrix": [1, 2], "x": 2, "y": 1},</code> | Ordnet die Grundebenenposition „Ziffer 2“ der Matrixzeile 1, Spalte 2 und der Layoutkoordinate x=2, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 60 | <code>                {"matrix": [1, 3], "x": 3, "y": 1},</code> | Ordnet die Grundebenenposition „Ziffer 3“ der Matrixzeile 1, Spalte 3 und der Layoutkoordinate x=3, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 61 | <code>                {"matrix": [1, 4], "x": 4, "y": 1},</code> | Ordnet die Grundebenenposition „Ziffer 4“ der Matrixzeile 1, Spalte 4 und der Layoutkoordinate x=4, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 62 | <code>                {"matrix": [1, 5], "x": 5, "y": 1},</code> | Ordnet die Grundebenenposition „Ziffer 5“ der Matrixzeile 1, Spalte 5 und der Layoutkoordinate x=5, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 63 | <code>                {"matrix": [1, 6], "x": 6, "y": 1},</code> | Ordnet die Grundebenenposition „Ziffer 6“ der Matrixzeile 1, Spalte 6 und der Layoutkoordinate x=6, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 64 | <code>                {"matrix": [1, 7], "x": 7, "y": 1},</code> | Ordnet die Grundebenenposition „Ziffer 7“ der Matrixzeile 1, Spalte 7 und der Layoutkoordinate x=7, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 65 | <code>                {"matrix": [1, 8], "x": 8, "y": 1},</code> | Ordnet die Grundebenenposition „Ziffer 8“ der Matrixzeile 1, Spalte 8 und der Layoutkoordinate x=8, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 66 | <code>                {"matrix": [1, 9], "x": 9, "y": 1},</code> | Ordnet die Grundebenenposition „Ziffer 9“ der Matrixzeile 1, Spalte 9 und der Layoutkoordinate x=9, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 67 | <code>                {"matrix": [1, 10], "x": 10, "y": 1},</code> | Ordnet die Grundebenenposition „Ziffer 0“ der Matrixzeile 1, Spalte 10 und der Layoutkoordinate x=10, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 68 | <code>                {"matrix": [1, 11], "x": 11, "y": 1},</code> | Ordnet die Grundebenenposition „Gleichheitszeichen“ der Matrixzeile 1, Spalte 11 und der Layoutkoordinate x=11, y=1 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 69 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „LAYOUT: alle 72 Positionen einzeln zuordnen“ ohne Laufzeitwirkung. |
| 70 | <code>                {"matrix": [2, 0], "x": 0, "y": 2},</code> | Ordnet die Grundebenenposition „E“ der Matrixzeile 2, Spalte 0 und der Layoutkoordinate x=0, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 71 | <code>                {"matrix": [2, 1], "x": 1, "y": 2},</code> | Ordnet die Grundebenenposition „Q“ der Matrixzeile 2, Spalte 1 und der Layoutkoordinate x=1, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 72 | <code>                {"matrix": [2, 2], "x": 2, "y": 2},</code> | Ordnet die Grundebenenposition „W“ der Matrixzeile 2, Spalte 2 und der Layoutkoordinate x=2, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 73 | <code>                {"matrix": [2, 3], "x": 3, "y": 2},</code> | Ordnet die Grundebenenposition „Tab“ der Matrixzeile 2, Spalte 3 und der Layoutkoordinate x=3, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 74 | <code>                {"matrix": [2, 4], "x": 4, "y": 2},</code> | Ordnet die Grundebenenposition „R“ der Matrixzeile 2, Spalte 4 und der Layoutkoordinate x=4, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 75 | <code>                {"matrix": [2, 5], "x": 5, "y": 2},</code> | Ordnet die Grundebenenposition „T“ der Matrixzeile 2, Spalte 5 und der Layoutkoordinate x=5, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 76 | <code>                {"matrix": [2, 6], "x": 6, "y": 2},</code> | Ordnet die Grundebenenposition „Y“ der Matrixzeile 2, Spalte 6 und der Layoutkoordinate x=6, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 77 | <code>                {"matrix": [2, 7], "x": 7, "y": 2},</code> | Ordnet die Grundebenenposition „U“ der Matrixzeile 2, Spalte 7 und der Layoutkoordinate x=7, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 78 | <code>                {"matrix": [2, 8], "x": 8, "y": 2},</code> | Ordnet die Grundebenenposition „I“ der Matrixzeile 2, Spalte 8 und der Layoutkoordinate x=8, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 79 | <code>                {"matrix": [2, 9], "x": 9, "y": 2},</code> | Ordnet die Grundebenenposition „O“ der Matrixzeile 2, Spalte 9 und der Layoutkoordinate x=9, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 80 | <code>                {"matrix": [2, 10], "x": 10, "y": 2},</code> | Ordnet die Grundebenenposition „P“ der Matrixzeile 2, Spalte 10 und der Layoutkoordinate x=10, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 81 | <code>                {"matrix": [2, 11], "x": 11, "y": 2},</code> | Ordnet die Grundebenenposition „rechte eckige Klammer“ der Matrixzeile 2, Spalte 11 und der Layoutkoordinate x=11, y=2 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 82 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „LAYOUT: alle 72 Positionen einzeln zuordnen“ ohne Laufzeitwirkung. |
| 83 | <code>                {"matrix": [3, 0], "x": 0, "y": 3},</code> | Ordnet die Grundebenenposition „Fn / gehaltene Ebene 1“ der Matrixzeile 3, Spalte 0 und der Layoutkoordinate x=0, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 84 | <code>                {"matrix": [3, 1], "x": 1, "y": 3},</code> | Ordnet die Grundebenenposition „A“ der Matrixzeile 3, Spalte 1 und der Layoutkoordinate x=1, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 85 | <code>                {"matrix": [3, 2], "x": 2, "y": 3},</code> | Ordnet die Grundebenenposition „S“ der Matrixzeile 3, Spalte 2 und der Layoutkoordinate x=2, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 86 | <code>                {"matrix": [3, 3], "x": 3, "y": 3},</code> | Ordnet die Grundebenenposition „D“ der Matrixzeile 3, Spalte 3 und der Layoutkoordinate x=3, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 87 | <code>                {"matrix": [3, 4], "x": 4, "y": 3},</code> | Ordnet die Grundebenenposition „F“ der Matrixzeile 3, Spalte 4 und der Layoutkoordinate x=4, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 88 | <code>                {"matrix": [3, 5], "x": 5, "y": 3},</code> | Ordnet die Grundebenenposition „G“ der Matrixzeile 3, Spalte 5 und der Layoutkoordinate x=5, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 89 | <code>                {"matrix": [3, 6], "x": 6, "y": 3},</code> | Ordnet die Grundebenenposition „H“ der Matrixzeile 3, Spalte 6 und der Layoutkoordinate x=6, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 90 | <code>                {"matrix": [3, 7], "x": 7, "y": 3},</code> | Ordnet die Grundebenenposition „J“ der Matrixzeile 3, Spalte 7 und der Layoutkoordinate x=7, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 91 | <code>                {"matrix": [3, 8], "x": 8, "y": 3},</code> | Ordnet die Grundebenenposition „K“ der Matrixzeile 3, Spalte 8 und der Layoutkoordinate x=8, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 92 | <code>                {"matrix": [3, 9], "x": 9, "y": 3},</code> | Ordnet die Grundebenenposition „L“ der Matrixzeile 3, Spalte 9 und der Layoutkoordinate x=9, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 93 | <code>                {"matrix": [3, 10], "x": 10, "y": 3},</code> | Ordnet die Grundebenenposition „Semikolon“ der Matrixzeile 3, Spalte 10 und der Layoutkoordinate x=10, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 94 | <code>                {"matrix": [3, 11], "x": 11, "y": 3},</code> | Ordnet die Grundebenenposition „Apostroph“ der Matrixzeile 3, Spalte 11 und der Layoutkoordinate x=11, y=3 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 95 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „LAYOUT: alle 72 Positionen einzeln zuordnen“ ohne Laufzeitwirkung. |
| 96 | <code>                {"matrix": [4, 0], "x": 0, "y": 4},</code> | Ordnet die Grundebenenposition „linke Shifttaste“ der Matrixzeile 4, Spalte 0 und der Layoutkoordinate x=0, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 97 | <code>                {"matrix": [4, 1], "x": 1, "y": 4},</code> | Ordnet die Grundebenenposition „Z“ der Matrixzeile 4, Spalte 1 und der Layoutkoordinate x=1, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 98 | <code>                {"matrix": [4, 2], "x": 2, "y": 4},</code> | Ordnet die Grundebenenposition „X“ der Matrixzeile 4, Spalte 2 und der Layoutkoordinate x=2, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 99 | <code>                {"matrix": [4, 3], "x": 3, "y": 4},</code> | Ordnet die Grundebenenposition „C“ der Matrixzeile 4, Spalte 3 und der Layoutkoordinate x=3, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 100 | <code>                {"matrix": [4, 4], "x": 4, "y": 4},</code> | Ordnet die Grundebenenposition „V“ der Matrixzeile 4, Spalte 4 und der Layoutkoordinate x=4, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 101 | <code>                {"matrix": [4, 5], "x": 5, "y": 4},</code> | Ordnet die Grundebenenposition „B“ der Matrixzeile 4, Spalte 5 und der Layoutkoordinate x=5, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 102 | <code>                {"matrix": [4, 6], "x": 6, "y": 4},</code> | Ordnet die Grundebenenposition „N“ der Matrixzeile 4, Spalte 6 und der Layoutkoordinate x=6, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 103 | <code>                {"matrix": [4, 7], "x": 7, "y": 4},</code> | Ordnet die Grundebenenposition „M“ der Matrixzeile 4, Spalte 7 und der Layoutkoordinate x=7, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 104 | <code>                {"matrix": [4, 8], "x": 8, "y": 4},</code> | Ordnet die Grundebenenposition „Komma“ der Matrixzeile 4, Spalte 8 und der Layoutkoordinate x=8, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 105 | <code>                {"matrix": [4, 9], "x": 9, "y": 4},</code> | Ordnet die Grundebenenposition „Punkt“ der Matrixzeile 4, Spalte 9 und der Layoutkoordinate x=9, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 106 | <code>                {"matrix": [4, 10], "x": 10, "y": 4},</code> | Ordnet die Grundebenenposition „Schrägstrich“ der Matrixzeile 4, Spalte 10 und der Layoutkoordinate x=10, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 107 | <code>                {"matrix": [4, 11], "x": 11, "y": 4},</code> | Ordnet die Grundebenenposition „Pfeil nach oben“ der Matrixzeile 4, Spalte 11 und der Layoutkoordinate x=11, y=4 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 108 | <em>Leerzeile</em> | Leerzeile: trennt die Codeabschnitte innerhalb von „LAYOUT: alle 72 Positionen einzeln zuordnen“ ohne Laufzeitwirkung. |
| 109 | <code>                {"matrix": [5, 0], "x": 0, "y": 5},</code> | Ordnet die Grundebenenposition „linkes Ctrl“ der Matrixzeile 5, Spalte 0 und der Layoutkoordinate x=0, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 110 | <code>                {"matrix": [5, 1], "x": 1, "y": 5},</code> | Ordnet die Grundebenenposition „linkes GUI“ der Matrixzeile 5, Spalte 1 und der Layoutkoordinate x=1, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 111 | <code>                {"matrix": [5, 2], "x": 2, "y": 5},</code> | Ordnet die Grundebenenposition „linkes Alt“ der Matrixzeile 5, Spalte 2 und der Layoutkoordinate x=2, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 112 | <code>                {"matrix": [5, 3], "x": 3, "y": 5},</code> | Ordnet die Grundebenenposition „Backslash“ der Matrixzeile 5, Spalte 3 und der Layoutkoordinate x=3, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 113 | <code>                {"matrix": [5, 4], "x": 4, "y": 5},</code> | Ordnet die Grundebenenposition „Leertastenkontakt 1“ der Matrixzeile 5, Spalte 4 und der Layoutkoordinate x=4, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 114 | <code>                {"matrix": [5, 5], "x": 5, "y": 5},</code> | Ordnet die Grundebenenposition „Leertastenkontakt 2 / KC_SPC2“ der Matrixzeile 5, Spalte 5 und der Layoutkoordinate x=5, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 115 | <code>                {"matrix": [5, 6], "x": 6, "y": 5},</code> | Ordnet die Grundebenenposition „Leertastenkontakt 3 / KC_SPC3“ der Matrixzeile 5, Spalte 6 und der Layoutkoordinate x=6, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 116 | <code>                {"matrix": [5, 7], "x": 7, "y": 5},</code> | Ordnet die Grundebenenposition „rechtes Alt“ der Matrixzeile 5, Spalte 7 und der Layoutkoordinate x=7, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 117 | <code>                {"matrix": [5, 8], "x": 8, "y": 5},</code> | Ordnet die Grundebenenposition „Pfeil nach links“ der Matrixzeile 5, Spalte 8 und der Layoutkoordinate x=8, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 118 | <code>                {"matrix": [5, 9], "x": 9, "y": 5},</code> | Ordnet die Grundebenenposition „Pfeil nach unten“ der Matrixzeile 5, Spalte 9 und der Layoutkoordinate x=9, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 119 | <code>                {"matrix": [5, 10], "x": 10, "y": 5},</code> | Ordnet die Grundebenenposition „Pfeil nach rechts“ der Matrixzeile 5, Spalte 10 und der Layoutkoordinate x=10, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 120 | <code>                {"matrix": [5, 11], "x": 11, "y": 5}</code> | Ordnet die Grundebenenposition „rechte Shifttaste“ der Matrixzeile 5, Spalte 11 und der Layoutkoordinate x=11, y=5 zu. Die Matrixkoordinate gelangt in das I²C-Ereignis; die Layoutkoordinate beschreibt dessen Darstellung im QMK-Layout. |
| 121 | <code>            ]</code> | Schließt die Liste mit allen 72 Matrix-/Layoutpositionen. |
| 122 | <code>        }</code> | Schließt die konkrete LAYOUT-Definition. |
| 123 | <code>    }</code> | Schließt das übergeordnete Layoutobjekt. |
| 124 | <code>}</code> | Schließt die gesamte gültige JSON-Keyboarddefinition ohne abschließendes Semikolon. |

## Abdeckungsnachweis

Dieses Kapitel erklärt **362 von 362 Originalzeilen** in sieben Dateien. Jede Quellzeile ist mit ihrer Originalnummer und unverändertem, HTML-maskiertem Code enthalten. Die Generierung bricht bei fehlender oder doppelt vergebener konkreter Erklärung ab. Generator: [_build/build_07.py](_build/build_07.py). Maschinenlesbare Quelldateiliste und SHA-256 (LF-normalisiert): [_build/07-coverage.json](_build/07-coverage.json).
