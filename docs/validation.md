# Build- und Prüfnachweise

Stand: **11. Dezember 2026**. Programmer-Firmware implementiert, kompiliert und nach ausdrücklicher Nutzerfreigabe **auf den ESP geflasht und verifiziert**. Erfolgreicher Programmstart wurde per UART beobachtet. Nach dem Kabelwechsel erkennt Windows den ESP als **CMSIS-DAP mit WinUSB**. Das Windows-Abnahmekriterium von Phase 2 ist erfüllt; ein echter SWD-Zugriff wurde noch nicht getestet.

## Firmwarebuild

- ESP-IDF **v5.3.6**, offizieller Commit `79e3454c68248bd7d881721c9b2e94561378a8ce`.
- Ziel **esp32s3**, GCC **13.2.0 / esp-13.2.0_20250707**, CMake 3.30.2, Ninja 1.12.1, Python 3.11.
- Vollständiger nativer Build erfolgreich; das finale Log enthält alle **1078/1078** Schritte und den erfolgreichen Größencheck.
- Danach tatsächlicher erneuter Aufruf von `scripts/build.ps1` über den lokalen Aktivator erfolgreich, einschließlich Image-Zusammenführung; Exitcode **0**.
- Projektpfad mit Leerzeichen bleibt unverändert. Die offiziellen Compilerwerkzeuge sind über `T:` erreichbar. Die anfängliche CMake-Kürzung des Compiler-Dateinamens verursachte eine Xtensa-Konfigurationskollision; die lokale Toolpfad-Aktivierung behebt dies. Eine zusätzliche unnötige Kurzpfad-Prüfung im Projektskript wurde entfernt und der korrigierte Aufruf erfolgreich ausgeführt.
- Keine Änderungen am ESP-IDF-Quellcode. Component-Manager-Versionen und Hashes stehen in [dependencies.lock](../dependencies.lock), darunter `esp-serial-flasher 1.11.0` und `tinyusb 0.18.0~6`.

Reproduzierbarer Aufruf für die hier vorbereitete temporäre Installation:

```powershell
. .\.tools\activate-local-idf.ps1
.\scripts\build.ps1
Disable-HeemolLocalIdf
```

Der Aktivator wurde auf Aktivierung, wiederholte Aktivierung und Wiederherstellung der Prozessumgebung geprüft. Für eine dauerhafte Toolinstallation siehe [Windows-Anleitung](windows.md).

## Firmwaredateien und Integrität

| Datei | Größe | Verwendung |
| --- | --- | --- |
| `build/heemol-swd.bin` | 351.360 Bytes | Vollständiges ESP-Installationsimage ab `0x0` |
| `build/bridge.bin` | 285.824 Bytes (`0x45c80`) | Anwendung an `0x10000` |
| `build/bootloader/bootloader.bin` | 21.552 Bytes | Bootloader an `0x0` |
| `build/partition_table/partition-table.bin` | 3.072 Bytes | Partitionstabelle an `0x8000` |

```text
SHA-256 heemol-swd.bin
fbcbcbd1ad35abdc4ed6fefc99f36a57f4ac6e0f099dfcdd3f89fb3ebd45154a

SHA-256 bridge.bin
b400935176173e9a71960013caecf908c2ef92cd675d4de1a66b5e51ccc1535d
```

Das offizielle `esptool 4.14.0` meldet gültige Image-Checksummen und Validierungshashes für die Anwendung sowie den Bootloader am Anfang des Gesamtimages. Zusätzlich wurde für **alle drei Dateien** byteweise geprüft, dass sie an den von `flasher_args.json` vorgegebenen Offsets im Gesamtimage liegen. Das Flashziel in diesen Argumenten ist `esp32s3`, DIO/40 MHz/16 MB.

Der IDF-Größencheck bestätigt, dass die App in die 1-MiB-App-Partition passt; 73 % sind frei. Dies ist eine Prüfung der Dateien, keine Flashverifikation am Gerät.

## Hosttests der Boardanpassungen

Die tatsächlichen Produktionsdateien `debug_gpio.c` und `DAP.c` wurden mit MSVC C11 und simulierten ESP-IDF-Treibergrenzen kompiliert und ausgeführt. Bestanden:

- Open-Drain-Reset, freigegebener Startpegel und Reset-Steuerung vor `DAP_Connect`.
- Tatsächliches simuliertes Leitungs-Readback, auch bei extern nach LOW gezogenem Reset.
- Gehaltener Reset während Connect, Resetpuls-Aufrufsequenz und sichere wiederholte Disconnects.
- Unabhängige Dedicated-GPIO-Kanäle für SWCLK/SWDIO ohne GPIO0-Füllpin.
- Kontrollierter Abbruch bei bereits belegtem Kanal bzw. fehlgeschlagener Kanalallokation.

Eine bestehende MSVC-Warnung zur Zeitstempelkonvertierung von `int64_t` nach `uint32_t` verhindert den Testbuild nicht. Die SWD-Transferfunktionen im Hosttest sind ausschließlich Grenzen, die bei einem Aufruf fehlschlagen; es wird kein SWD-Protokoll simuliert oder neu implementiert.

Der unabhängige Hashvergleich mit den ursprünglichen Git-Blobs bestätigt unveränderten Inhalt von `DAP.c`, `SW_DP.c`, `JTAG_DP.c`, `DAP_vendor.c` und `swd.c`. Der Vergleich normalisiert nur Windows-Zeilenenden zu LF und wurde nach dieser Anpassung erneut erfolgreich ausgeführt. [Testanleitung](../tests/host/README.md)

## ESP-Hardware lesend identifiziert

Am 11.12.2026 wurde der an **COM8** angeschlossene ESP mit dem offiziellen `esptool 4.14.0` und `--no-stub ... flash_id` über den ROM-Bootloader gelesen. Ergebnis: **ESP32-S3 (QFN56), Revision v0.2**, 40-MHz-Quarz, **8 MB PSRAM (AP_3v3)** und **16 MB Quad-Flash** (Hersteller-ID `c8`, Device-ID `4018`, Flashspannung laut eFuse 3,3 V). Damit sind COM8 und die Speicherbestückung am tatsächlich angeschlossenen ESP bestätigt.

Der Aufruf führte einen Reset zum ROM-Bootloader und anschließend einen Hardware-Reset aus. Es wurde kein Flash geschrieben oder gelöscht und kein STM32 angesprochen. Dies bestätigt die ESP-Hardware und ihren UART-Downloadzugang, nicht die native USB-Buchse oder die Funktion der neuen CMSIS-DAP-Firmware.

## ESP geflasht und gestartet

Nach der ausdrücklichen Nutzerfreigabe „ok mach“ wurde `scripts/flash.ps1 -Port COM8 -AllowEspOverwrite` ausgeführt; Exitcode **0**. Der angeschlossene Chip wurde dabei erneut als ESP32-S3 mit 8 MB PSRAM erkannt. Bootloader an `0x0` (21.552 Bytes), Anwendung an `0x10000` (285.824 Bytes) und Partitionstabelle an `0x8000` (3.072 Bytes) wurden geschrieben. **Esptool meldete für jede der drei Dateien `Hash of data verified`.** Anschließend erfolgte der Hardware-Reset. Es gab keinen vollständigen Chip-Erase und keine STM32-Operation.

Der danach mit 115200 Baud aufgezeichnete Start an COM8 bestätigt ESP-IDF v5.3.6, 16-MB-DIO-Flash mit 40 MHz, 240-MHz-CPU und das Projekt `bridge`. LED-GPIOs, UART-Handler, Serial Bridge und MSC-RAM wurden initialisiert; `app_main()` endete regulär. Im beobachteten Sieben-Sekunden-Fenster war kein Panic-/Neustartzyklus sichtbar. Das Startprotokoll liegt lokal in `build/esp-startup.log`.

Zunächst zeigte `pnputil /enum-devices /connected` nur den CH343-UART-Anschluss. Nach dem vom Nutzer bestätigten Kabelwechsel zur nativen USB-Buchse erschien **USB VID303A/PID1002, Interface MI_02, Gerätebeschreibung CMSIS-DAP, Klasse USBDevice, Status Gestartet, Treiber winusb.inf**. Zusätzlich erscheinen CDC an **COM9** und das Upstream-Massenspeicherinterface. Damit ist die Windows-Erkennung auf echter Hardware nachgewiesen. `Get-PnpDevice` war mit „Zugriff verweigert“ nicht nutzbar; deshalb dient das funktionierende `pnputil` als Inventurnachweis.

Eine unabhängige PyUSB-/libusb-Abfrage bestätigt Produktname CMSIS-DAP und Bulk-Endpunkte OUT `0x03`/IN `0x83` an Interface 2. Der bestehende Upstream setzt dort weiterhin Class/Subclass/Protocol **FF/FF/01**. Die optionale Probe-Erkennung mit pyOCD 0.47.0 meldet deshalb keine Probe: Dessen Bulk-Filter verlangt Subclass 0. Es wurde keine erfolgreiche pyOCD-/DAP_Info-Kommunikation behauptet. Auf Nutzerwunsch wurden weitere optionale Debugsoftware-Tests gestoppt. Eine begonnene, noch nicht gebaute oder geflashte USB-Descriptor-Anpassung wurde wieder entfernt; Quellcode, dokumentiertes Image und installierte Firmware behalten dieselbe Upstream-Descriptor-Variante. Für die spätere STM32-Sicherung ist ein tatsächlich funktionierender Hostzugriff weiterhin Voraussetzung.

## Noch nicht durchgeführt

Noch keine erfolgreiche DAP_Info-/OpenOCD-Kommunikation und keine Messung der SWD-/NRST-GPIO-Pegel oder des realen Reset-Timings. Kein STM32-Zugriff, keine Chip-ID-/RDP-Abfrage, keine Sicherung und keine STM32-Schreib-/Löschoperationen.

Die Portinventur am 11.12.2026 zeigt einen **CH343 an COM8**, kein COM7; der nachfolgende ROM-Lesezugriff bestätigt dort den ESP32-S3. Das Flashskript wählt keinen Ersatzport. Die weitere KeebDeck-Verdrahtung und dessen fehlender NRST-Testpunkt bleiben Gegenstand der noch nicht freigegebenen Phase 3.
