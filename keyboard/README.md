# KeebDeck Basic: I2C-Firmware

Diese Tastaturdefinition ergänzt die originale **6x12-KeebDeck-Basic-Firmware für STM32F042G6** um einen vorhandenen I2C-Slave. Die ursprüngliche USB-HID-Funktion, Matrixbelegung, Tastenbelegung und USB-Pinumschaltung bleiben erhalten. Die Firmware ist für das Basic bestimmt; fremde TypixDeck-6x11-Binärdateien passen nicht.

Stand 11. Dezember 2026: ARM-Build erfolgreich, 23.924-Byte-BIN in `artifacts/`. Auf der Testplatine installiert und durch vollständiges Zurücklesen verifiziert; EEPROM und Option Bytes unverändert. Native FIFO-/ISR-Tests bestanden. Der Nutzer hat anschließend bestätigt, dass Tastatur und Bildschirm funktionieren. Die Display-Anwendung im Hauptprojekt nutzt die Tastatur jetzt für die WLAN-Einrichtung. Direkt ausführbare Befehle: [ANLEITUNG.md](ANLEITUNG.md).

## Quellen und begrenzte Änderungen

Die festen Revisionen stehen in [upstream.lock.json](upstream.lock.json):

- [Solder Party QMK, Commit 4e97ff875369fd8da2dc89d0795b827800ea8204](https://github.com/solderparty/qmk_firmware/tree/4e97ff875369fd8da2dc89d0795b827800ea8204/keyboards/solderparty/keebdeck_basic): originale `keyboard.json`, Standard-Keymap und USB-Remap.
- [TypixDeck-I2C-Slave, Commit e7832754567bc008b9e117d728794d9f9f75278a](https://github.com/TypixNode/TypixDeck-keyboard-firmware/blob/e7832754567bc008b9e117d728794d9f9f75278a/i2c_slave_kbd.c): vorhandene FIFO-, Register- und Interruptbehandlung für denselben STM32F042.

Lokale Änderungen: Ereignishooks in die originale Basic-Definition eingebunden; TypixDecks PA13-Interruptausgabe deaktiviert, weil PA13 beim Basic Matrixspalte COL0 ist; `NO_USB_STARTUP_CHECK` hält die Matrixabtastung bei Versorgung ohne USB-Host aktiv. Die Übertragung verwendet das bestehende TypixDeck-Protokoll. Es wurde kein SWD-Protokoll implementiert.

Die übernommenen C-Dateien tragen ihre ursprünglichen Copyright- und `GPL-2.0-or-later`-Hinweise. Der vollständige GPL-v2-Lizenztext liegt in [LICENSE-GPL-2.0.txt](LICENSE-GPL-2.0.txt); weitere QMK-/ChibiOS-Lizenzen bleiben im vollständigen Upstream-Quellbaum. Bei Weitergabe einer Binärdatei gehören der zugehörige Quellstand und die Lizenzhinweise dazu.

## I2C-Anschlüsse

| KeebDeck-Kontakt | Signal | STM32 |
| --- | --- | --- |
| TP1 | SCL | PB6, U3 Pin 27 |
| TP6 | SDA | PB7, U3 Pin 28 |
| TP2 | GND | Masse |
| TP3 | +3.3V | Versorgung |

Die Zuordnung folgt dem [originalen PCB, Commit 2b537ce5](https://github.com/solderparty/keebdeck_basic_hw/blob/2b537ce5fef3da50b016c18ca66aac520af5abd1/keebdeck_basic.kicad_pcb). Das Design enthält R5/R6 mit jeweils 4,7 kOhm nach 3,3 V; die Bestückung der tatsächlichen Platine ist vor dem Bustest zu prüfen. Keinen 5-V-I2C-Pegel verwenden. Es gibt keinen zusätzlichen Interruptanschluss; der ESP pollt. Die konkreten ESP-SCL/SDA-Pins und die endgültige Versorgung werden im Hostprojekt festgelegt; die bisherige SWD-Verdrahtung ist keine I2C-Verdrahtung.

## Vorhandenes Registerprotokoll

**7-Bit-Adresse: `0x1F`.** Das ist trotz gleicher Adresse **nicht das BBQ10-/BBQ20-Registerprotokoll**. Die entsprechenden Arduino-Bibliotheken können nicht unverändert verwendet werden.

Der Host schreibt ein Byte als Registerzeiger und liest danach Daten, vorzugsweise mit Repeated START. STOP löscht den Zeiger nicht. Der Zeiger erhöht sich bei Mehrbyte-Lesevorgängen nicht automatisch.

| Register | Gelesene Bytes |
| --- | --- |
| `0x00` | Feste Kennung `0x6B`; aus dem vorhandenen Protokoll übernommen |
| `0x01` | Anzahl aktuell wartender Ereignisse, `0..31` |
| `0x02` | Pro gelesenem Byte das nächste Ereignis; bei leerem FIFO `0x00` |
| Sonstige | `0xFF` |

Ein Ereignis enthält `gedrückt = (b & 0x80) != 0`, `Zeile = (b >> 4) & 7`, `Spalte = b & 15`. Gültig sind Zeilen 0 bis 5 und Spalten 0 bis 11. Die Daten beschreiben physische Matrixpositionen, keine ASCII-Zeichen und keine fertigen USB-Tastencodes.

**`0x00` ist beim Basic ein gültiges Ereignis: Esc an Position (0,0) wurde losgelassen.** Deshalb immer zuerst COUNT lesen und anschließend genau die gemeldete Anzahl POP-Bytes auswerten. Nullbytes weder überspringen noch als Ende der Daten behandeln.

Hostablauf:

1. Kennung aus Register `0x00` prüfen.
2. COUNT aus Register `0x01` lesen; Werte über 31 oder Busfehler als Fehler behandeln.
3. Falls COUNT größer null ist, Registerzeiger auf `0x02` setzen und COUNT Bytes lesen. Kleine Teilblöcke sind möglich; danach erneut COUNT lesen.
4. Jedes gelesene Ereignis inklusive `0x00` verarbeiten. Zeile/Spalte auf den Basic-Bereich begrenzen.

Für die Chat-Eingabe muss der ESP die ursprüngliche Basic-Tastenbelegung, Shift-/Fn-Zustände, Wiederholung und die mehrfachen Leertastenkontakte berücksichtigen. QMK dedupliziert die Leertaste für USB; der I2C-Kanal überträgt weiterhin die einzelnen physischen Kontakte. Der [vorhandene TypixDeck-ESP-Client](https://github.com/TypixNode/TypixDeck-esp32s3-firmware/blob/bc94bc85a19386d0dda29c90809a49ff916799cc/main/main.c#L295-L347) zeigt COUNT-/POP-Abfragen; sein Nullfilter ist für das Basic zu entfernen, und seine 6x11-/Sondertastenbelegung passt nicht zum Basic.

## Laufzeitgrenzen

Der vorhandene Ringpuffer hat 32 Plätze und kann 31 Ereignisse speichern. Bei Überlauf wird das neueste Ereignis verworfen; ein eigener Überlaufstatus ist im übernommenen Protokoll nicht vorhanden. Der ESP muss deshalb regelmäßig in einer vom E-Ink-Refresh unabhängigen Aufgabe lesen. Verlorene Loslassereignisse können andernfalls Modifierzustände verfälschen. Nach Kommunikationsabbruch oder Tastatur-Neustart sollte der Host seine gehaltenen Tasten zurücksetzen.

Der übernommene Slave nutzt I2C1 mit 8-MHz-HSI-Kerneltakt und Clock Stretching. Für den ersten realen Test 100 kHz verwenden. Buspegel, Stretching, Fehlerverhalten und Betrieb ohne USB-Host sind noch auf echter Hardware zu prüfen. `USB_WAIT_FOR_ENUMERATION` beziehungsweise `WAIT_FOR_USB` dürfen nicht aktiviert werden.

## Unter Windows bauen

Eine [offizielle QMK-MSYS-Umgebung](https://msys.qmk.fm/) mit ARM-GCC, GNU Make und den QMK-Python-Abhängigkeiten verwenden. ESP-IDF und die Xtensa-Werkzeuge bauen die STM32-Firmware nicht. PlatformIO ist hierfür nicht vorgesehen.

In der QMK-MSYS-Shell einen neuen Quellbaum vorbereiten; `<Projekt>` durch den tatsächlichen Pfad dieses Arbeitsverzeichnisses ersetzen:

```sh
git clone --branch keebdeck_basic https://github.com/solderparty/qmk_firmware.git qmk-keebdeck-basic
cd qmk-keebdeck-basic
git checkout --detach 4e97ff875369fd8da2dc89d0795b827800ea8204
git submodule update --init lib/chibios lib/chibios-contrib lib/printf
cp -R '<Projekt>/keyboard/keebdeck_basic_i2c' keyboards/keebdeck_basic_i2c
qmk compile -kb keebdeck_basic_i2c -km default
```

Das Standardziel erzeugt eine BIN-Datei. Eine HEX-Datei kann aus derselben ELF-Datei mit dem mitgelieferten `arm-none-eabi-objcopy -O ihex` erzeugt werden. Der genaue tatsächlich verwendete Compiler und die erzeugten Dateien werden nach erfolgreichem Build dokumentiert.

## Native Regressionstests

Mit vorhandenen Visual Studio C++ Build Tools, im Projektverzeichnis:

```powershell
.\keyboard\tests\run.ps1
```

Der Test kompiliert die tatsächlichen Dateien `i2c_slave_kbd.c` und `keebdeck_basic_i2c.c` als C11 mit Treiber-/Registerstubs. Er prüft alle 72 Matrixpositionen, Press/Release samt Nullbyte-Esc-Release, FIFO-Reihenfolge und Überlauf, mehrfachen Ringumlauf, Registerzeiger, ADDR/RX/TX/NACK/STOP-Interruptbehandlung, USB-Remap und Weitergabe der QMK-Userhooks. Jeder GPIO-Zugriff außerhalb PB6/PB7, insbesondere auf PA13, lässt den Test fehlschlagen. Kompilate bleiben unter dem ignorierten `.pio/keyboard-host-tests/`.

Das bestätigt Softwareverhalten am simulierten Hardwareübergang. Es ersetzt keine Messung der I2C-Pegel, keine reale Zeitmessung und keinen Test der vollständig laufenden QMK-/ChibiOS-Firmware auf dem STM32.

## Installation auf dem STM32

Hier wird kein Flashbefehl bereitgestellt oder automatisch ausgeführt. Vor der Installation sind Chipidentität, Flashgrenzen und eindeutig RDP-Level 0 nachzuweisen und die vollständige ursprüngliche Firmware sowie die auslesbaren Option Bytes unabhängig zweimal zu sichern und zu vergleichen. Bei unklarem oder aktivem Leseschutz abbrechen; niemals automatisch entsperren. Der Schreibvorgang erfolgt erst über den dafür freigegebenen Projektablauf mit anschließender Verifikation.
