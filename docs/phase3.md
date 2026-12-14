# Phase 3 – STM32 erkennen und sichern

Stand: 11. Dezember 2026. **STM32 über BOOT-Neustart ohne NRST erkannt; Sicherung noch nicht erfolgreich.** Keine STM32-Flash-Schreib-/Löschoperationen.

## Vom Nutzer bestätigter Anschluss

| ESP32-S3 | KeebDeck Basic |
| --- | --- |
| GPIO8 | TP4 / SWDIO |
| GPIO10 | TP5 / SWCLK |
| GND | TP2 / GND |
| 3V3 | 3.3V |
| GPIO11 / nRESET | Nicht angeschlossen |

Das KeebDeck wird laut Nutzer ausschließlich vom ESP-3V3-Anschluss versorgt; kein eigenes USB-Kabel, SDA und SCL sind nicht angeschlossen. Die Zielspannung unter Last und die Reglerreserve wurden nicht gemessen. Die Tabelle dokumentiert die Nutzerangabe, keinen Durchgangstest.

## Hardware-BOOT als Zugang ohne zusätzliches Kabel

Die Original-QMK-Firmware belegt PA13/PA14 früh als Tastaturmatrix. Der alternativ geprüfte Hardware-BOOT-Weg umgeht ihren Start: SW72 auf der Rückseite verbindet beim Schließen **+3.3V mit PB8/BOOT0**, nicht mit GND oder NRST. Die Fotos des Nutzers zeigen diesen BOOT-Footprint neben dem 3.3V-Testpunkt. Erst ESP-USB abziehen (damit beide Geräte stromlos sind), BOOT-Pads verbinden, ESP-USB anschließen, nach etwa zwei Sekunden Brücke entfernen. Kein eigener KeebDeck-USB-Anschluss, kein Esc-Bootmagic und kein ESP-Resetknopf als Ersatz für das Abschalten der 3.3V-Versorgung.

Nach diesem Ablauf gelang am 11.12.2026 mit `scripts/openocd/keebdeck-boot-readonly.cfg` und `identify-boot.tcl` bei **25 kHz** die tatsächliche Identifikation:

```text
SWD DPIDR          0x0bb11477
DBGMCU_IDCODE      0x10006445  (DEV_ID 0x445)
Flashgröße        0x20 KiB = 32 KiB
FLASH_OBR         0xffffff00  (RDPRT=0, OPTERR=0)
RDP/nRDP          0x55aa      (RDP Level 0)
PC angehalten     0x1fffc714  (System-ROM)
```

Damit ist ein NRST-Kabel **nicht Voraussetzung für diesen Zugang**. Die frühere Einschätzung „praktisch erforderlich“ war zu pauschal. Die ST-Warnung zu USART2 bedeutet keine generelle SWD-Sperre im ROM-Wartezustand; Bootmodus und erreichbarer Debugzustand mussten tatsächlich geprüft werden. Der Hardware-BOOT-Versuch hat keine Option Bytes oder Flashdaten geschrieben. [Original-BOOT-Pads](https://github.com/solderparty/keebdeck_basic_hw/blob/2b537ce5fef3da50b016c18ca66aac520af5abd1/keebdeck_basic.kicad_pcb#L43900-L43913), [ST AN2606, STM32F04xxx](https://www.st.com/resource/en/application_note/an2606-introduction-to-system-memory-boot-mode-stmicroelectronics.pdf#page=102).

## Noch offener Sicherungsfehler

Bei 100 kHz waren Debug-ID-Lesungen fehlerhaft; 25 kHz ermöglichte zunächst stabile Identitäts- und Schutzprüfungen. Der anschließende vollständige Flash-Dump brach jedoch beim Lesen von `0x08000648` ab. `flash-read1.bin` ist leer und **kein Backup**. Ein Versuch mit OpenOCD-Quirk-Modus lieferte eine ungültige DPIDR und wurde ebenfalls abgebrochen. Die fehlgeschlagenen Protokolle bleiben lokal unter `backups/` erhalten.

Zur Eingrenzung wurde der vorhandene [esp-usb-bridge-PR40](https://github.com/espressif/esp-usb-bridge/pull/40/commits/d3221e69117b5b455892777f76a39845b6258b1f) für normale, abschaltbare SWDIO-GPIO-Ausgabe übernommen. Hosttests und ESP-Build bestanden; das ESP-Appimage wurde über den nativen USB-ROM-Zugang geflasht und per Hash verifiziert. Die STM32-Firmware wurde dabei nicht beschrieben. Nach dem Adapterupdate steht ein neuer Durchlauf ab definiertem Hardware-BOOT-Zustand aus. Eine Ursache der Übertragungsfehler ist damit noch nicht bewiesen.

Vor jeder Sicherungslesung prüft das Skript erneut angehaltenen Kern, Chip-ID, echte Flashgröße, geladenen Schutzstatus und physisches RDP/nRDP-Paar. Nur eindeutiges Level 0 erlaubt das Lesen. Zwei vollständige 32-KiB-Flash-Dumps und zwei 16-Byte-Option-Byte-Dumps müssen anschließend in Länge, Bytes und SHA-256 übereinstimmen. Diese Verifikation steht noch aus. Es gibt keine automatische Entsperrung oder Schutzänderung.
