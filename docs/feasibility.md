# Technische Machbarkeit: ESP32-S3 als SWD-Programmiergerät

Stand: 10. Dezember 2026. **Phase 1: Dokumentations- und Quellcodeprüfung abgeschlossen; Hardwarefragen bleiben offen.** Die anschließende Bitte, Programmiergeräte-Code zu erstellen, wird als Freigabe für Phase 2 behandelt. Phase 3 und 4 sind weiterhin nicht freigegeben.

## 1. Ergebnis und Prüfgrenzen

Ein ESP32-S3 kann mit vorhandener Firmware einen STM32 über SWD ansprechen. `esp-usb-bridge` enthält eine echte CMSIS-DAP/SWD-Implementierung und unterstützt den ESP32-S3. **Der unveränderte geprüfte Upstream reicht für den zuverlässigen Zugriff auf das KeebDeck Basic jedoch nicht aus:** Sein CMSIS-DAP-Hardware-Reset ist nicht implementiert, während die Original-QMK-Firmware die SWD-Pins früh als Tastaturmatrix verwendet. Zusätzlich bestehen ein ESP-IDF-abhängiger SWDIO-Fehler und eine unbeabsichtigte GPIO0-Belegung. [SWD-Code][b-swd], [Reset-Hooks][b-reset], [GPIO-Code][b-gpio], [QMK-Pins][q-pins]

Für Phase 2 ist deshalb eine kleine Boardanpassung der vorhandenen Implementierung vorgesehen: echter Open-Drain-NRST-Hook, Initialisierung vor einem Debug-Verbindungsaufbau und Beseitigung der GPIO0-Zuordnung. Der vorhandene ARM-CMSIS-DAP/SWD-Protokollkern soll unverändert bleiben. Als Basis eignet sich zunächst **ESP-IDF 5.3.6**, vorbehaltlich Build und Funktionstest. Das ist eine begründete Versionswahl, keine bereits bestätigte Hardwarekompatibilität. [Versionsproblem][b-pr40], [IDF-Release][idf-release]

| Prüfgegenstand | Nachweis in Phase 1 | Nicht nachgewiesen |
| --- | --- | --- |
| SWD und USB | Originalquellcode und USB-Deskriptoren gelesen | Enumeration unter Windows, elektrische SWD-Kommunikation |
| KeebDeck | Original-KiCad-Schaltplan und PCB-Netze maschinell ausgewertet und gegengeprüft | Übereinstimmung der vorhandenen Platinenrevision, Durchgang und Spannungen |
| Firmware | Öffentlichen Hersteller-QMK-Quellcode geprüft | Installierte Version, binär identisches Factory-Image |
| Schutz und Sicherung | Anforderungen und Risiken bestimmt | Chip-ID, reale Flash-Größe, RDP, Option Bytes oder Backup |
| Implementierung und Build | Gehören zur danach freigegebenen Phase 2; siehe README | Phase 1 enthält keinen eigenen Build- oder Hardwaretest |

Es wurden in Phase 1 keine seriellen Ports geöffnet, keine Geräte geflasht und keine STM32-Befehle ausgeführt. Die Testdateien des Upstreams sind kein eigener Testerfolg.

## 2. Vorhandene Hardware und Portzuordnung

Vom Nutzer angegeben: **Heemol ESP32 S3 N16R8 DevKitC-1**, [Amazon-ASIN B0FZGJYPHK](https://www.amazon.de/dp/B0FZGJYPHK?th=1), keine weiteren Bauteile angeschlossen; gemeinter Anschluss **COM7**. Die Angebotsseite war mit dem Recherchewerkzeug nicht abrufbar; ein originaler Heemol-Schaltplan wurde nicht gefunden. Die Produktbezeichnung ist eine Nutzerangabe, kein ausgelesener Hardwarebefund.

Die lokale, ausschließlich lesende Portinventur am 10.12.2026 mit `serial.tools.list_ports -v` und der Windows-Registry zeigte COM4, COM5, COM6 sowie **COM8: USB-Enhanced-SERIAL CH343, VID:PID 1A86:55D3**. COM7 erschien dabei nicht. Welches Board COM8 gehört, ist damit nicht bewiesen. Ein COM-Port darf vor einem späteren Flashvorgang nicht ungeprüft übernommen werden.

Die genaue KeebDeck-Revision und die Beschriftung der USB-Buchsen am Heemol-Board sind noch nicht bestätigt. Die offizielle Espressif-DevKitC-1-Dokumentation dient nur als Referenz; ein gleich benannter Nachbau muss nicht dieselbe Stromversorgungs- oder LED-Schaltung besitzen. [Original-DevKitC-1][s3-board]

## 3. esp-usb-bridge: tatsächliche Implementierung

Geprüfter Quellstand: **`espressif/esp-usb-bridge@09a160432555ba936a47a1b32ca7fbf17922d709`**. Das Repository wurde für die Analyse in ein temporäres Verzeichnis geladen.

### SWD, CMSIS-DAP und Windows

`components/debug_probe/swd.c` transportiert USB-Anfragen zum vorhandenen ARM-`DAP_ProcessCommand()`; `DAP/Source/SW_DP.c` enthält die SWD-Transfers. Es handelt sich nicht nur um einen JTAG-Adapter mit irreführender Beschreibung. [Transport][b-swd], [SWD-Protokollkern][b-swd-core]

Die Auswahl steht standardmäßig auf JTAG. `sdkconfig.swd.defaults` aktiviert `CONFIG_DEBUG_PROBE_IFACE_SWD` und den Namen `CMSIS-DAP`. Der SWD-Backend verwendet **USB-Bulk/CMSIS-DAP v2**, kein CMSIS-DAP-HID. Der native USB-Anschluss des ESP32-S3 ist erforderlich. [Interface-Auswahl][b-config], [SWD-Vorgaben][b-defaults], [Upstream-Anleitung][b-readme]

Im USB-Code sind der Produktname `CMSIS-DAP`, CDC-/Vendor-/MSC-Interfaces sowie Microsoft-OS-2.0-/BOS-Deskriptoren mit `WINUSB`-Kennung vorhanden. Damit ist eine Windows-Anbindung vorgesehen. Erst eine reale Enumeration und ein erfolgreicher CMSIS-DAP-Zugriff erfüllen das Abnahmekriterium aus Phase 2. Weder ein CH343-COM-Port noch das ROM-USB-Serial/JTAG-Gerät beweisen dies. [Produktdeskriptoren][b-usb], [WinUSB-Deskriptor][b-winusb]

Das USB-Massenspeicher-/UF2-Angebot des Projekts ist kein Beleg für STM32-Programmierung: Der dokumentierte UF2-Flasher richtet sich an Espressif-Zielcontroller. Für den STM32 ist der CMSIS-DAP/SWD-Pfad maßgeblich. [Upstream-Anleitung][b-readme]

### ESP-IDF-Version

Die README und Komponentenmanifeste verlangen nominell **ESP-IDF >= 5.0**. Die CI beschreibt mehrere IDF-Versionen; das beweist keine fehlerfreie SWD-Kommunikation auf jeder Version. Abhängigkeiten sind unter anderem TinyUSB und `esp-serial-flasher`. [Manifest][b-manifest], [CI][b-ci]

Der am Prüftag offene **PR #40** dokumentiert, dass die SWDIO-Ausgabe bei neueren IDF-Versionen nicht zuverlässig freigegeben wird. Der Maintainer nennt Änderungen ab **5.4** und empfiehlt **5.3**; auch ein ESP32-S3-Befund ist in der Diskussion enthalten. Daher ist „einfach das neueste IDF verwenden“ hier nicht belegt. **5.3.6** ist eine veröffentlichte konkrete Patchversion für die erste Build-Basis. [PR und Diskussion][b-pr40], [Release][idf-release]

Der bereits vorhandene PR-Patch `d3221e69117b5b455892777f76a39845b6258b1f` betrifft die SWDIO-Richtungsumschaltung; er ergänzt weder NRST noch beseitigt er die GPIO0-Zuordnung. Er wurde in Phase 1 nicht angewandt. [Vorhandener Patch][b-pr40-code]

### Pins und Nebenbelegungen im unveränderten Upstream

| Funktion | Default-GPIO am ESP32-S3 | Bedeutung für dieses Vorhaben |
| --- | --- | --- |
| SWDIO / TMS | 8 | Verbindung zum KeebDeck-TP4 |
| SWCLK / TCK | 10 | Verbindung zum KeebDeck-TP5 |
| CMSIS-DAP nRESET | keiner | Hardware-Hooks sind Stubs; GPIO11 ist ein Kandidat für die Phase-2-Boardanpassung |
| Native USB D− / D+ | 19 / 20 | Zum nativen USB-Stecker des ESP-Boards, nicht zum KeebDeck-USB |
| UART RX / TX | 6 / 5 | Zusätzlicher UART-Pfad, für STM32-SWD nicht anschließen |
| UART BOOT / RESET | 4 / 7 | Separater Espressif-Serial-Flasher-Pfad, kein CMSIS-DAP-NRST |
| Aktivitäts-LEDs | 12 / 13 / 14 | Werden vom Upstream initialisiert; keine externen LEDs erforderlich |
| TDI / TDO | 3 / 9 | SWD-Disconnect setzt diese Pins ebenfalls zurück |
| Unbeabsichtigter Bundle-Eintrag | 0 | GPIO-Konflikt; in Phase 2 zu korrigieren |

Quellen: [Debug-Kconfig][b-config], [Serial-Kconfig][b-serial-config], [LED-Kconfig][b-main-config], [GPIO-Zuordnung][b-gpio-header], [Initialisierung][b-gpio].

Im SWCLK-Ausgabebundle ist ein zweiter, nicht zugewiesener Arrayeintrag mit Wert null enthalten. Er führt dazu, dass GPIO0 dem Dedicated-GPIO-Ausgabebundle übergeben wird. GPIO0 ist zugleich Boot-Strapping-Pin. Das ist ein belegter Quellcodebefund; ein bestimmter resultierender Pegel oder Hardwareausfall wurde nicht gemessen. Beim Entfernen dieses Eintrags müssen die Bundle-Bitmasken entsprechend konsistent geändert bzw. geprüft werden. [GPIO-Initialisierung][b-gpio], [Masken][b-gpio-header]

Der vorhandene Hardwaretest richtet sich an **STM32F411**, nicht STM32F042. Er belegt weder eine KeebDeck-Sicherung noch einen Hardware-Reset. [Upstream-Test][b-test]

## 4. ESP32-S3 N16R8 und Stromversorgung

Beim offiziellen ESP32-S3-WROOM-1-N16R8 bedeutet N16R8 **16 MB Quad-SPI-Flash und 8 MB Octal-PSRAM**. GPIO35/36/37 werden vom Octal-Speicher beansprucht; Speicher- und Strapping-Pins dürfen nicht beliebig als Signalleitungen verwendet werden. GPIO8/10 sind beim Originalmodul grundsätzlich verwendbar. Die Bridge benötigt für diese Aufgabe keine PSRAM; deaktivierte PSRAM vereinfacht die Erstkonfiguration. [Moduldatenblatt, Varianten und Pinbelegung][s3-module]

USB-OTG nutzt GPIO19/20. Ein reiner USB-UART-Stecker mit CH343 reicht für das später laufende CMSIS-DAP-Gerät nicht aus. USB-OTG/TinyUSB und USB-Serial/JTAG teilen sich den internen PHY und sind darüber nicht gleichzeitig nutzbar. USB-Flashzugang und CMSIS-DAP-Laufzeitgerät sind zu unterscheiden. [ESP-IDF-USB-Dokumentation][s3-usb]

Beim originalen DevKitC-1 liegen GPIO8/10 an herausgeführten Anschlüssen; die RGB-LED wechselte zwischen Revisionen von GPIO48 zu GPIO38. Diese Angaben dürfen nicht als bestätigte Heemol-Belegung behandelt werden. Auch das `esp_prog2`-Profil von esp-usb-bridge ist wegen abweichender Pins kein geeignetes Heemol-Boardprofil. [Boardreferenz][s3-board], [ESP-Prog2-Profil][b-prog2]

### Versorgung des ESP32-S3

Das Modul arbeitet mit 3,3 V; der USB-Eingang eines Devboards arbeitet typischerweise über einen eigenen Regler. Die tatsächliche Heemol-Reglerschaltung, verfügbare Stromreserve und Rückspeisesicherung sind nicht bekannt. Deshalb ist nicht belegt, dass sein 3V3-Anschluss zusätzlich das KeebDeck versorgen kann. Die Modulvorgabe einer ausreichend dimensionierten Versorgung ist keine Zusicherung über den verbauten Heemol-Regler. [Elektrische Modulvorgaben][s3-module]

### Versorgung des KeebDeck Basic

Der Originalschaltplan verbindet **J1-USB-VBUS mit +5V** und mit VIN/EN des **U2 AP2112K-3.3**. Dessen Ausgang erzeugt **+3.3V** für U3, die I2C-Pull-ups und die eingezeichnete Backlight-Schaltung. U3-Pins 5/17/18 (VDDA/VDD/VDDIO2) liegen auf dieser Schiene; Pin16 ist GND. Es ist keine automatische Entkopplung zweier 3,3-V-Versorgungen erkennbar. [Originalschaltplan][h-sch], [PCB-Netze U2/U3][h-pcb]

Die LED-Boost-Schaltung mit U1 AP3032KTR ist im Design enthalten, laut Hersteller jedoch optional und üblicherweise unbestückt. Ihre reale Bestückung darf nicht angenommen werden. Ihr möglicher höherer LED-Ausgang ist kein geeigneter Versorgungskontakt. [Schaltplan][h-sch], [Hersteller][h-doc]

**Vorgesehene, noch zu prüfende Variante:** Beide Boards aus ihren jeweiligen USB-Eingängen versorgen, GND gemeinsam verbinden, **keine Verbindung zwischen ihren 3V3- oder 5V-Schienen**. TP3 dient dann nur als Messpunkt für die Zielspannung. Die S3-GPIOs besitzen in diesem Aufbau weder Pegelwandler noch eine automatische VTref-Erkennung. Vor Signalanbindung sind die 3,3-V-Zielspannung, gemeinsame Masse und die reale Versorgung zu prüfen; unversorgte Geräte dürfen nicht über SWD-Leitungen rückgespeist werden. Der Hersteller bezeichnet das KeebDeck ausdrücklich als nicht 5-V-tolerant. [Herstellerhinweis][h-doc], [Bridge-GPIO-Code][b-gpio]

Eine Versorgung des KeebDeck über ESP-3V3 ist gegenwärtig **nicht freigegeben oder nachgewiesen**. Weder USB-VBUS noch 5 V dürfen an TP3 oder einen SWD-Pin gelegt werden. Verfügbarkeit geeigneter vorhandener Datenkabel, Leitungen, Lötkontakte und Messmöglichkeit bleibt zu bestätigen; zusätzliche Anschaffungen sind nicht eingeplant.

## 5. Original-KiCad-Dateien und Lötkontakte

Geprüft: **`solderparty/keebdeck_basic_hw@2b537ce5fef3da50b016c18ca66aac520af5abd1`**. Die Dateien `keebdeck_basic.kicad_sch` und `keebdeck_basic.kicad_pcb` wurden vollständig als KiCad-S-Expressions eingelesen. Symbol-Pins, Verbindungen und No-Connect-Markierungen wurden mit den Footprint-Pads und bereits aufgelösten PCB-Netzen abgeglichen. KiCad-ERC/DRC oder eine visuelle Durchgangsprüfung der realen Platine wurden nicht durchgeführt. [Schaltplan][h-sch], [Platine][h-pcb]

SHA-256 der heruntergeladenen Originaldateien:

```text
keebdeck_basic.kicad_sch  cc0ce3ffbe3693c6d174eccccab175e3fd839da4d185aab684032706542105fe
keebdeck_basic.kicad_pcb  39b66d2d24ff7a37967151fc4957458e5c65f7da0e4eb3d84e0bb8f2480a0ccf
```

U3 ist **STM32F042G6Ux im QFN-28/4×4-mm-Gehäuse**, mit 32 KiB Flash und 6 KiB RAM als Designvorgabe. Die PCB-Beschriftung lautet STM32F042/G6U6 und „KeebDeck Basic | by arturo182 | Jan 2025“. Diese Beschriftung ersetzt später keine Chip-Erkennung. [U3 und PCB-Beschriftung][h-pcb], [ST-Datenblatt][stm-ds]

### Testpunkte auf der Rückseite

Alle folgenden Testpunkte sind 1,5-mm-SMD-Kontakte auf **B.Cu/B.Mask**. Die Koordinaten sind unveränderte KiCad-Designkoordinaten in Millimetern, keine Links-/Rechts-Anweisung beim Blick auf die Rückseite. Die Referenzen sind teilweise im Bestückungsdruck ausgeblendet. Vor dem Löten muss die tatsächliche Platine dem Design zugeordnet werden. [PCB-Footprints ab TP5][h-pads]

| Referenz | Bauteilwert im Original | Tatsächliches Netz | Ziel / Funktion | KiCad X/Y mm |
| --- | --- | --- | --- | --- |
| TP4 | TP_SWDIO | /COL0 | U3 Pin21, PA13/SWDIO | 136,6 / 64,1 |
| TP5 | TP_SWCLK | /COL1 | U3 Pin22, PA14/SWCLK | 134,1 / 64,1 |
| TP2 | TP_UART_TX | GND | Gemeinsame Masse | 126,6 / 64,1 |
| TP3 | TP_UART_TX | +3.3V | Zielspannungs-Messpunkt | 124,1 / 64,1 |
| TP1 | TP_SCL | /SCL | U3 Pin27, PB6/I2C | 131,6 / 64,1 |
| TP6 | TP_SDA | /SDA | U3 Pin28, PB7/I2C | 129,1 / 64,1 |

**TP2 und TP3 sind trotz ihres gleichen irreführenden Bauteilwerts keine UART-TX-Pins.** Maßgeblich sind ihre PCB-Netze. Der unbestückte Qwiic-Footprint J2 hat Pin1=GND, Pin2=+3.3V, Pin3=SDA, Pin4=SCL und bietet keine SWD- oder Resetleitung. [PCB-Netze][h-pcb]

Die minimalen Zielverbindungen wären SWDIO, SWCLK und GND bei separat versorgtem Ziel. Für dieses KeebDeck kommt für einen zuverlässigen Zugriff **NRST** hinzu. Eine konkrete NRST-Lötstelle ist noch nicht bestätigt: U3-Pin4 (`RST` im Symbol, NRST laut ST) ist im Schaltplan ausdrücklich unbeschaltet und im PCB als `unconnected-(U3-RST-Pad4)` geführt. **Es gibt im geprüften Design keinen NRST-Testpunkt und keinen verbundenen Reset-Taster.** Ein Eingriff am QFN-Pad wäre eine gesondert zu prüfende Lötarbeit; dessen sichere Zugänglichkeit wird nicht behauptet. [No-Connect im Schaltplan][h-nc], [U3-Pads][h-u3]

## 6. Tastaturmatrix und Reset

| Matrixfunktion | STM32-Pins laut Schaltplan und Hersteller-QMK |
| --- | --- |
| COL0–COL11 | PA13, PA14, PB3, PA1, PA2, PA3, PA4, PA5, PA6, PA7, PB0, PB1 |
| ROW0–ROW5 | PA0, PF1, PF0, PB8, PB5, PB4 |
| ROW3 im Schaltplan | /BOOT0, also zugleich PB8/Boot-Auswahl |
| I2C | PB6/SCL, PB7/SDA, jeweils 4,7-kΩ-Pull-up nach +3.3V |
| Backlight-Steuerung | PA15/BL_CTRL |

Quellen: [Schaltplan][h-sch], [PCB U3][h-u3], [Original-QMK keyboard.json][q-pins].

Die Matrix besitzt 6×12 Positionen. **COL0/PA13 ist SWDIO und COL1/PA14 ist SWCLK.** Die QMK-Konfiguration verwendet `ROW2COL`; die Scanroutine treibt die ausgewählte Spalte aktiv LOW. Bereits die frühe ChibiOS-Boardinitialisierung programmiert PA13/PA14 als normale GPIO-Eingänge statt SWD. Ein laufender Tastaturscan und SWD dürfen daher nicht parallel vorausgesetzt werden. Gedrückte Tasten können zusätzliche Matrixverbindungen herstellen; vor SWD-Zugriff keine Taste gedrückt halten. [Matrixauswahl][q-pins], [Scanroutine][q-matrix], [GPIO-Frühinitialisierung][q-board-h], [Aufruf][q-board-c]

### Ist ein Reset-Pin erforderlich?

SWD benötigt grundsätzlich zwei Signalleitungen und GND; NRST gehört nicht zwingend zu jedem erfolgreichen SWD-Zugriff. **Für den zuverlässigen, automatisierten Zugriff auf dieses KeebDeck mit Original-QMK ist NRST jedoch als praktisch erforderlich einzuplanen:** Die CPU muss vor der frühen Umbelegung der Debug-Pins unter Kontrolle kommen. Ein zufällig gelingender Verbindungsversuch beim Einschalten wäre kein belastbares Verfahren.

Im geprüften esp-usb-bridge sind `PIN_nRESET_IN()`, `PIN_nRESET_OUT()` und `RESET_TARGET()` nicht funktionsfähig implementiert. Die UART-RESET-Leitung auf GPIO7 ergänzt dies nicht automatisch. Ein brauchbarer Hook muss NRST schon **vor DAP_Connect** verfügbar machen und den Zielpin ausschließlich nach LOW ziehen bzw. freigeben (Open Drain). Ein CPU-Software-Reset über den bereits funktionierenden Debug-Zugang ist hiervon zu unterscheiden: Er löst den erstmaligen Zugangsbedarf nicht. [Reset-Hooks][b-reset], [GPIO-Setup][b-gpio]

Ein separat geprüfter manueller Reset-/Power-up-Ablauf oder der Hardware-Bootmodus könnte später eine Alternative sein. Der BOOT-Footprint ist kein Reset-Taster; PB8/BOOT0 ist zugleich ROW3 und die Boot-Auswahl hängt von Option Bytes ab. Ohne Kenntnis dieser Bedingungen wird kein bootbasierter Sicherungsweg freigegeben. [Schaltplan][h-sch], [ST-Bootmodi][stm-ds]

**Esc beim Einstecken nicht vor der Sicherung verwenden.** Der Hersteller beschreibt dies als QMK-Bootloaderzugang. Im geprüften QMK ruft Bootmagic vorher `eeconfig_disable()` auf; das EEPROM-Backend formatiert bzw. schreibt Konfigurationsdaten. Beim STM32F042 liegt das emulierte EEPROM im internen Flash. Dieser Weg ist folglich keine ausschließlich lesende Sicherungsvorbereitung. [Hersteller][h-doc], [Bootmagic][q-bootmagic], [EEPROM-Schreiben][q-eeprom], [Flash-Backend-Auswahl][q-features]

## 7. Öffentliche Original-Firmware

Die Hersteller-Downloadseite verlinkt **`solderparty/qmk_firmware`, Branch `keebdeck_basic`**. Geprüfter Commit: **`4e97ff875369fd8da2dc89d0795b827800ea8204`**. Ziel ist STM32F042/STM32F042x6 mit STM32-DFU-Bootloader und der passenden Basic-Matrix. Die Boardspezifikation passt zum Schaltplan; dies ist eine vorhandene Originalquelle für USB-HID und eine mögliche spätere Wiederherstellungsbasis. [Hersteller-Downloads][h-downloads], [Boarddefinition][q-pins], [MCU-Auswahl][q-mcu]

Der Code legt die USB-Funktionen auf die beim verwendeten Gehäuse herausgeführten Pins um. Eine generische F042-Firmware ohne diese Besonderheit wäre nicht allein aufgrund der MCU-Bezeichnung kompatibel. [USB-Remap][q-remap]

Auf der Downloadseite wurde keine fertige Basic-BIN/HEX gefunden; die öffentliche Release-API des Hersteller-QMK-Repositories lieferte zum Prüftag eine leere Liste. **Öffentlicher Quellcode ist kein binär identisches Backup des vorhandenen Geräts.** Layout, Buildstand und gespeicherte Einstellungen bleiben unbekannt. [Release-API](https://api.github.com/repos/solderparty/qmk_firmware/releases)

Die geprüften QMK-Defaults reservieren für Flash-EEPROM zwei 1-KiB-Seiten am Ende des 32-KiB-Flashs, erwartet also **0x08007800–0x08007FFF**. Eine spätere Sicherung muss die gesamte tatsächlich erkannte Flash-Größe einschließlich solcher Konfigurationsdaten erfassen, nicht nur den vermuteten App-Bereich. Diese Adressen sind Quellcode-Erwartungen, keine am Gerät bestätigten Grenzen. [EEPROM-Defaults][q-eeprom-defs]

Der Hersteller erwähnt eine alternative I2C-Firmware, veröffentlicht auf seiner Downloadseite aber nur den QMK-Link; das HTML enthält noch einen TODO zum I2C-Firmwarelink. Ein passendes öffentliches Original-Image konnte nicht belegt werden. Das Herstellerprojekt `i2c_puppet` ist im geprüften Stand RP2040-basiert und daher kein STM32F042-Ersatz. [Hersteller][h-doc], [Downloads][h-downloads], [i2c_puppet CMake][i2c-cmake]

## 8. Vorhandene Alternativen

Wegen der Reset- und GPIO-Probleme wurde zusätzlich tatsächlicher Quellcode bestehender Alternativen geprüft. Keine wurde in Phase 1 gebaut oder auf Hardware getestet.

| Projekt / geprüfter Commit | Eignung und konkrete Vorbehalte |
| --- | --- |
| `emaoxiong/esp32s3-wireless-daplink` · `5c8395d7a41ce09bc7d4959114ac9bd371783eb1` | ESP-IDF 5.5 laut CI, CMSIS-DAP v2/WinUSB, echte SWDIO-Umschaltung und Open-Drain-NRST (SWCLK1/SWDIO2/NRST3). Konkreter Fehler: Der USB-Pfad verwendet die komplette gepackte Rückgabe von `DAP_ProcessCommand()` als Sendelänge, obwohl nur die unteren 16 Bit die Antwortlänge enthalten. Die tatsächliche Laufzeitfolge hängt unter anderem von TinyUSB ab. Unverändert kein belastbarer Ersatz; außerdem Strapping-GPIO3 und zusätzliche WLAN/Web/OTA-Funktionen. [Reset][a-wireless-reset], [Längenverwendung][a-wireless-usb], [Rückgabevertrag][a-wireless-dap], [CI][a-wireless-ci] |
| `fl4p/daplink-s3` · `c3d85aa28749f82481d458940e2bfe40120860ed` | Bereits vorhandenes PlatformIO-/Arduino-Projekt mit Seeed-CMSIS-DAP und USB-HID. Echter nRESET-GPIO-Hook auf GPIO38, aber als Push-pull konfiguriert; `RESET_TARGET()` ist Stub. Kein ungeprüfter Connect-under-reset-Ersatz; Arduino entspricht nicht der vorgesehenen nativen ESP-IDF-Basis. [Reset-Hooks][a-fl4p], [Projekt](https://github.com/fl4p/daplink-s3/tree/c3d85aa28749f82481d458940e2bfe40120860ed) |
| `hongquan-prog/ESP32-DAPLink` · `9dcd89ab00e6feb66c921e84c7d337ee4d0c3aac` | ESP-IDF-Alternative mit weiterhin leeren nRESET-Hooks. Beseitigt die Zugangsbarriere nicht. [Reset-Code][a-hongquan] |

Es gibt somit keinen in dieser Prüfung belegten unveränderten Ersatz, der alle Anforderungen erfüllt. Die kleinste nachvollziehbare Phase-2-Route ist esp-usb-bridge mit begrenzter Boardanpassung; **keine eigene SWD-Protokollimplementierung**. Falls ein sicherer NRST-Zugang am KeebDeck nicht möglich ist, bleibt Phase 3 unabhängig von der Programmer-Firmware blockiert.

## 9. Risiken, offene Fragen und Phasengrenzen

| Thema | Risiko / offener Punkt | Erforderliche Klärung |
| --- | --- | --- |
| Heemol-Nachbau | Kein Originalschaltplan, native USB-Buchse und zusätzliche interne Belegungen unbekannt | Boardbeschriftung und Anschlüsse bestätigen; GPIO8/10/11 vor Verdrahtung prüfen |
| USB-Port | Nutzer nennt COM7; Inventur zeigt CH343 an COM8 | Physische Zuordnung unmittelbar vor späterem ESP-Flashen; kein automatisches Ausweichen |
| KeebDeck-Revision | Öffentliches Design muss nicht dem vorhandenen Gerät entsprechen | Beschriftung/Revision, Padlage und Durchgang prüfen |
| NRST | Kein herausgeführter Kontakt; QFN-Pad4 möglicherweise schwer zugänglich | Sicheren realen Kontakt oder nachweislich nicht schreibenden Alternativzugang bestimmen |
| Matrix | PA13/PA14 werden von QMK übernommen; mögliche Treiberkollision | Connect-under-reset verifizieren, CPU rechtzeitig anhalten; keine gedrückten Tasten |
| IDF / Dedicated GPIO | Ab 5.4 bekanntes SWDIO-Problem, GPIO0-Dummy im Upstream | Zunächst 5.3.6, Bundlekorrektur; tatsächliche Kommunikation prüfen |
| Reset-Hook | Upstream-Stubs, Reset vor Connect nötig | Board-Hook und Open-Drain-Verhalten testen, keine Push-pull-HIGH-Ansteuerung |
| Versorgung | Unbekannte Heemol-Reglerreserve; Rückspeisung und falsche 5-V-Anbindung | Getrennte USB-Eingänge, gemeinsame Masse, keine verbundenen Versorgungsausgänge, Zielspannung messen |
| Leitungen | Kontaktfehler, lange Drähte, Matrixlast und zu hoher SWD-Takt | Kurze vorhandene Leitungen, konservativer Anfangstakt; Taktrate erst nach stabilen Zugriffen erhöhen |
| Windows | Bulk-Backend benötigt korrektes WinUSB-Interface; COM ist kein DAP-Nachweis | Reale Enumeration und DAP-Identifikation in Phase 2 |
| Installierte Firmware | Unbekannter Build, QMK-Start/Bootmagic können Flash-Konfiguration verändern | Vor Sicherung möglichst keine Anwendungsausführung; kein Esc-Bootmagic; vollständigen Flash sichern |
| Chip / Schutz | MCU, Flash-Größe und RDP real unbekannt | Phase 3 beginnt mit Identifikation/Schutzprüfung; bei RDP oder unklarem Status abbrechen |
| Entsperrung | RDP-Rücksetzung kann Daten löschen; Schutzänderungen sind nicht autorisiert | Kein automatisches Unlock, Unprotect, Mass-Erase oder Option-Byte-Schreiben |
| Restore | Originalquelle ersetzt kein Factory-Backup; Option Bytes nicht blind restaurierbar | Vollständiges Backup und Option-Byte-Dump verifizieren; spätere Wiederherstellung getrennt planen |
| ESP-Inhalt | Programmer-Installation überschreibt vorhandene ESP-Anwendung | ESP-Flashen als separaten ausdrücklichen Bedienvorgang dokumentieren; bisher nichts geflasht |
| Ausstattung | Vorhandene Löt-, Mess- und Datenkabelmöglichkeiten nicht bekannt | Mit vorhandener Ausstattung klären; keine zusätzlichen Anschaffungen |

**Phase 2** wurde durch die anschließende Bitte um Code freigegeben. Ihr eigener Implementierungs-/Build-/Hardwarestand steht in der README. Ein Windows-Abnahmekriterium darf erst nach realem Gerätetest als erfüllt markiert werden.

**Phase 3 und 4 bleiben gesperrt.** In Phase 3 sind ausschließlich Identifikation, eindeutig lesende Schutzprüfung und bei RDP Level 0 die Sicherung/Verifikation erlaubt. Aktivierter oder nicht eindeutig bestimmbarer Schutz bedeutet Abbruch. Keine automatische Aufhebung des Leseschutzes. STM32-Schreiben, Löschvorgänge und Schutzänderungen gehören nicht zur aktuellen Freigabe. Die ST-Dokumentation unterscheidet ausdrücklich die Schutzstufen 0/1/2. [ST-Datenblatt, Speicher- und Bootabschnitt][stm-ds]

## Quellen

Alle Repository-Quellen sind nach Möglichkeit auf den tatsächlich geprüften Commit festgelegt. Diskussionen, Produktseiten und Releases beziehen sich auf den Abrufstand 10.12.2026. Links im Text führen jeweils zur unmittelbar maßgeblichen Originalquelle.

[b-readme]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/README.md
[b-swd]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/components/debug_probe/swd.c#L91-L107
[b-swd-core]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/components/debug_probe/DAP/Source/SW_DP.c
[b-reset]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/components/debug_probe/DAP/Config/DAP_config.h#L465-L481
[b-gpio]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/components/debug_probe/debug_gpio.c#L92-L150
[b-gpio-header]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/components/debug_probe/debug_gpio.h
[b-config]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/components/debug_probe/Kconfig
[b-defaults]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/sdkconfig.swd.defaults
[b-manifest]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/main/idf_component.yml
[b-ci]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/.gitlab-ci.yml#L110
[b-pr40]: https://github.com/espressif/esp-usb-bridge/pull/40
[b-pr40-code]: https://github.com/espressif/esp-usb-bridge/pull/40/commits/d3221e69117b5b455892777f76a39845b6258b1f
[b-usb]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/main/main.c#L66-L108
[b-winusb]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/main/eub_vendord.c#L77-L131
[b-serial-config]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/components/serial_handler/Kconfig
[b-main-config]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/main/Kconfig.projbuild
[b-prog2]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/sdkconfig.defaults.esp_prog2
[b-test]: https://github.com/espressif/esp-usb-bridge/blob/09a160432555ba936a47a1b32ca7fbf17922d709/test/test_target_swd.py
[idf-release]: https://github.com/espressif/esp-idf/releases/tag/v5.3.6
[s3-module]: https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf
[s3-usb]: https://docs.espressif.com/projects/esp-idf/en/v5.4.2/esp32s3/api-reference/peripherals/usb_device.html
[s3-board]: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html
[h-doc]: https://www.solder.party/docs/keebdeck/basic/
[h-downloads]: https://www.solder.party/docs/keebdeck/basic/downloads/
[h-sch]: https://github.com/solderparty/keebdeck_basic_hw/blob/2b537ce5fef3da50b016c18ca66aac520af5abd1/keebdeck_basic.kicad_sch
[h-pcb]: https://github.com/solderparty/keebdeck_basic_hw/blob/2b537ce5fef3da50b016c18ca66aac520af5abd1/keebdeck_basic.kicad_pcb
[h-pads]: https://github.com/solderparty/keebdeck_basic_hw/blob/2b537ce5fef3da50b016c18ca66aac520af5abd1/keebdeck_basic.kicad_pcb#L42250-L44100
[h-nc]: https://github.com/solderparty/keebdeck_basic_hw/blob/2b537ce5fef3da50b016c18ca66aac520af5abd1/keebdeck_basic.kicad_sch#L18383-L18394
[h-u3]: https://github.com/solderparty/keebdeck_basic_hw/blob/2b537ce5fef3da50b016c18ca66aac520af5abd1/keebdeck_basic.kicad_pcb#L10150-L10800
[stm-ds]: https://www.st.com/resource/en/datasheet/stm32f042g6.pdf
[q-pins]: https://github.com/solderparty/qmk_firmware/blob/4e97ff875369fd8da2dc89d0795b827800ea8204/keyboards/solderparty/keebdeck_basic/keyboard.json#L7-L35
[q-matrix]: https://github.com/solderparty/qmk_firmware/blob/4e97ff875369fd8da2dc89d0795b827800ea8204/quantum/matrix.c#L197-L258
[q-board-h]: https://github.com/solderparty/qmk_firmware/blob/4e97ff875369fd8da2dc89d0795b827800ea8204/platforms/chibios/boards/GENERIC_STM32_F042X6/board/board.h#L204-L219
[q-board-c]: https://github.com/solderparty/qmk_firmware/blob/4e97ff875369fd8da2dc89d0795b827800ea8204/platforms/chibios/boards/GENERIC_STM32_F042X6/board/board.c#L205-L213
[q-mcu]: https://github.com/solderparty/qmk_firmware/blob/4e97ff875369fd8da2dc89d0795b827800ea8204/platforms/chibios/mcu_selection.mk#L179-L205
[q-remap]: https://github.com/solderparty/qmk_firmware/blob/4e97ff875369fd8da2dc89d0795b827800ea8204/keyboards/solderparty/keebdeck_basic/keebdeck_basic.c#L6-L8
[q-bootmagic]: https://github.com/solderparty/qmk_firmware/blob/4e97ff875369fd8da2dc89d0795b827800ea8204/quantum/bootmagic/bootmagic.c#L31-L74
[q-eeprom]: https://github.com/solderparty/qmk_firmware/blob/4e97ff875369fd8da2dc89d0795b827800ea8204/quantum/nvm/eeprom/nvm_eeconfig.c#L66-L70
[q-features]: https://github.com/solderparty/qmk_firmware/blob/4e97ff875369fd8da2dc89d0795b827800ea8204/builddefs/common_features.mk#L174-L223
[q-eeprom-defs]: https://github.com/solderparty/qmk_firmware/blob/4e97ff875369fd8da2dc89d0795b827800ea8204/platforms/chibios/drivers/eeprom/eeprom_legacy_emulated_flash_defs.h#L20-L72
[i2c-cmake]: https://github.com/solderparty/i2c_puppet/blob/f085518d78ed38c009f18651abc21321ddf6fcfd/CMakeLists.txt
[a-wireless-reset]: https://github.com/emaoxiong/esp32s3-wireless-daplink/blob/5c8395d7a41ce09bc7d4959114ac9bd371783eb1/components/cmsis_dap/include/DAP_config.h#L185-L218
[a-wireless-usb]: https://github.com/emaoxiong/esp32s3-wireless-daplink/blob/5c8395d7a41ce09bc7d4959114ac9bd371783eb1/main/tusb_composite_main.c#L308-L314
[a-wireless-dap]: https://github.com/emaoxiong/esp32s3-wireless-daplink/blob/5c8395d7a41ce09bc7d4959114ac9bd371783eb1/components/cmsis_dap/src/DAP.c#L1640-L1656
[a-wireless-ci]: https://github.com/emaoxiong/esp32s3-wireless-daplink/blob/5c8395d7a41ce09bc7d4959114ac9bd371783eb1/.github/workflows/build.yml
[a-fl4p]: https://github.com/fl4p/daplink-s3/blob/c3d85aa28749f82481d458940e2bfe40120860ed/lib/Seeed_Arduino_DAPLink/src/DAP_config.h#L440-L460
[a-hongquan]: https://github.com/hongquan-prog/ESP32-DAPLink/blob/9dcd89ab00e6feb66c921e84c7d337ee4d0c3aac/components/debug_probe/DAP/Config/DAP_config.h#L465-L481
