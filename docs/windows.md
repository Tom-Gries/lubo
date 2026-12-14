# Heemol ESP32-S3: unter Windows bauen und installieren

Dieses Projekt macht den ESP32-S3 zum **USB-CMSIS-DAP-v2-/SWD-Programmiergerät**. Verwendet wird die vorhandene Implementierung von esp-usb-bridge mit begrenzten Boardanpassungen. ESP-IDF ist auf **v5.3.6** festgelegt; PlatformIO/Arduino wird für die Bridge nicht verwendet.

## Bereits vorbereitete Umgebung auf diesem Rechner

Für diesen Auftrag wurden die offiziellen IDF-5.3.6-Werkzeuge bereits isoliert im Windows-Temp-Verzeichnis eingerichtet. Solange diese temporäre Installation vorhanden ist, genügt im Projektverzeichnis:

```powershell
. .\.tools\activate-local-idf.ps1
.\scripts\build.ps1
```

Der lokale, von Git ignorierte Aktivator benötigt den freien Laufwerksbuchstaben `T:` für den Compilerpfad. Er bricht bei einer fremden Belegung ab. Nach Build und Flashen räumt `Disable-HeemolLocalIdf` die eigene Laufwerkszuordnung auf und stellt die vorherige Prozessumgebung wieder her. Keine globale Installation oder Änderung der PowerShell-Sicherheitsrichtlinie ist dafür nötig. Wenn Windows die temporären Dateien gelöscht hat, gilt die folgende reguläre Installation.

## ESP-IDF installieren

Den offiziellen [Windows-Installer und die Anleitung zu ESP-IDF 5.3.6](https://docs.espressif.com/projects/esp-idf/en/v5.3.6/esp32/get-started-cmake/windows-setup.html) verwenden. Version **5.3.6** und ESP32-S3 auswählen. ESP-IDF, Python und Tools in Pfaden ohne Leerzeichen installieren, beispielsweise unter `C:\Espressif`. Eine vorhandene andere IDF-Version ersetzt diese Version nicht.

Alternativ mit Git und vorhandenem Python gemäß [offizieller Skriptinstallation](https://docs.espressif.com/projects/esp-idf/en/v5.3.5/esp32/get-started/windows-setup-update.html):

```powershell
git clone --branch v5.3.6 --recursive https://github.com/espressif/esp-idf.git C:\Espressif\esp-idf-v5.3.6
Set-Location C:\Espressif\esp-idf-v5.3.6
.\install.ps1 esp32s3
. .\export.ps1
```

Die genaue Installationsposition kann abweichen. Später in jeder neuen PowerShell-Sitzung die passende `export.ps1` laden, beispielsweise:

```powershell
. 'C:\Espressif\esp-idf-v5.3.6\export.ps1'
idf.py --version
```

Erwartete Versionskennung: `ESP-IDF v5.3.6`. Die Projektskripte und CMake lehnen eine andere Version ab, weil Upstream ab IDF 5.4 ein bekanntes SWDIO-Problem meldet. [Hintergrund](feasibility.md#esp-idf-version)

## Projekt bauen

```powershell
Set-Location -LiteralPath 'C:\Users\Tom Gries\Documents\PlatformIO\Projects\Chat'
.\scripts\build.ps1
```

Der Projektpfad mit Leerzeichen wird unverändert und als einzelnes Argument übergeben. Er wurde auf diesem Rechner erfolgreich gebaut. Die **Compiler-/Tools-Pfade** müssen ohne Leerzeichen erreichbar sein: Der vorbereitete lokale Aktivator verwendet dafür `T:`. Bei einer regulären Installation einen entsprechenden Installationspfad wählen. Eine automatische Kürzung des Compiler-Dateinamens ist ungeeignet, da der Xtensa-Compiler daraus seinen Zielchip bestimmt.

Wichtige Dateien nach einem erfolgreichen Build:

| Datei | Inhalt |
| --- | --- |
| `build/heemol-swd.bin` | Zusammengeführtes Erstinstallationsimage ab ESP-Flashadresse `0x0`, einschließlich Bootloader/Partitionstabelle/App |
| `build/bridge.bin` | Programmer-Anwendung; allein kein vollständiges Erstinstallationsimage |
| `build/bootloader/bootloader.bin` | ESP-Bootloader |
| `build/partition_table/partition-table.bin` | Partitionstabelle |
| `build/flash_args` / `build/flasher_args.json` | Von ESP-IDF erzeugte Adressen und Flashparameter |

Es werden keine STM32-BIN-/HEX-Dateien verarbeitet. Das spätere Programmieren des STM32 gehört zu Phase 4.

## Nur den ESP32-S3 flashen

Das KeebDeck bleibt für die Programmer-Installation vollständig abgetrennt. Der folgende Vorgang ersetzt die vorhandene Anwendung auf dem **ESP32-S3**; eine Sicherung seines bisherigen Inhalts wurde nicht angefertigt.

Zuerst den tatsächlichen Port auflisten:

```powershell
python -m serial.tools.list_ports -v
```

Der Nutzer nannte ursprünglich COM7. Ein tatsächlicher ROM-Lesezugriff bestätigt inzwischen den ESP32-S3 mit 16 MB Flash und 8 MB PSRAM an **COM8**. Das Flashskript verlangt einen expliziten Port und weicht bei einem fehlenden Port nicht auf einen anderen aus.

Nach bestätigter Portzuordnung beispielsweise:

```powershell
.\scripts\flash.ps1 -Port COM8 -AllowEspOverwrite
```

`-AllowEspOverwrite` bestätigt bewusst das Überschreiben des ESP. Das Skript baut zuerst und verwendet anschließend die von ESP-IDF erzeugte Flashkonfiguration für **esp32s3**. Es setzt weder `--force` noch `erase-flash` ein und enthält keine STM32-Befehle. Standardbaudrate ist konservativ 115200.

Bei fehlender Downloadverbindung den ESP über die vorhandenen, entsprechend beschrifteten BOOT-/RESET-Tasten in den ROM-Downloadmodus bringen: BOOT halten, RESET kurz betätigen, BOOT loslassen. Die genaue Heemol-Tasten-/USB-Zuordnung ist noch nicht bestätigt. Einen seriellen Monitor vor dem Flashen schließen.

## Nativen USB-Anschluss verwenden

Für die laufende Bridge muss der PC direkt am **nativen ESP32-S3-USB-Anschluss** hängen: GPIO19=D− und GPIO20=D+. Ein ausschließlich über CH343 angeschlossener UART-Stecker kann den ESP flashen, stellt aber das CMSIS-DAP-Gerät nicht bereit.

Nach dem Flashen den richtigen nativen USB-Stecker mit einem vorhandenen Datenkabel anschließen. Bei zwei USB-Buchsen ist die eine möglicherweise für UART, die andere für natives USB vorgesehen; die Heemol-Beschriftung ist maßgeblich. Falls das Board keinen zugänglichen nativen USB-Anschluss besitzt, bleibt die Hardwareeinrichtung offen. Der Produktname allein beweist die Verdrahtung nicht.

Die Firmware enthält folgende USB-Merkmale:

- Produktstring `CMSIS-DAP`, USB-VID:PID **303A:1002** aus dem Upstream.
- Vendor-/Bulk-Interface mit Microsoft-OS-2.0-/WinUSB-Deskriptoren.
- Zusätzlich Upstream-CDC und Massenspeicherinterface.

Windows 10/11 sollte das Bulk-Interface mit WinUSB verbinden. Im Geräte-Manager den **CMSIS-DAP-Teil** prüfen. Ein zusätzlicher COM-Port oder Massenspeicher allein erfüllt das Kriterium nicht. Bei Problemen zunächst Kabel, USB-Buchse, Gerätekennung und Treiber des konkreten Composite-Interfaces prüfen. Keine pauschale Treiberersetzung für das ganze Composite-Gerät durchführen.

Optional kann die bestehende Software [pyOCD](https://pyocd.io/docs/debug_probes.html) den Programmer ohne angeschlossenes KeebDeck auflisten:

```powershell
py -m venv .tools\probe-check
.\.tools\probe-check\Scripts\python.exe -m pip install pyocd
.\.tools\probe-check\Scripts\pyocd.exe list
```

Die Probe muss als CMSIS-DAP mit einer eindeutigen Kennung erscheinen. `list` dient hier nur der Probe-Erkennung. Es wird keine Target-Sitzung gestartet. Ein fehlender automatischer Zielchipname ist ohne angeschlossenen STM32 erwartbar. Es wurde für diese Dokumentation keine erfolgreiche Ausgabe erfunden. [CMSIS-DAP v2 und WinUSB in pyOCD](https://pyocd.io/docs/debug_probes.html#cmsis-dap)

## GPIO-Belegung der Programmer-Firmware

| Signal | ESP32-S3-GPIO | Verhalten |
| --- | --- | --- |
| SWDIO | 8 | Bidirektional, bestehender Upstream-SWD-Kern |
| SWCLK | 10 | SWD-Taktausgang |
| nRESET | 11 | Open Drain; LOW zieht Reset, HIGH gibt die Leitung frei |
| GND | GND | Gemeinsames Bezugspotential bei späterer Verdrahtung |
| Native USB | 19 / 20 | D− / D+ zum PC |

GPIO11 ist ein anhand des offiziellen DevKitC-1 plausibler Kandidat, keine gemessene Freigabe der Heemol-Platine. Im Konfigurationsmenü ist `CONFIG_DEBUG_PROBE_GPIO_NRESET` anpassbar; der Build verhindert Kollisionen mit den verwendeten Debug-, UART- und LED-Pins. Die weiteren Upstream-Defaultpins stehen in [feasibility.md](feasibility.md#pins-und-nebenbelegungen-im-unveränderten-upstream).

Die vollständige KeebDeck-Verdrahtung und OpenOCD-Zielkonfiguration gehören zu Phase 3 und sind noch nicht freigegeben. Es gibt im Original-KeebDeck-Design keinen NRST-Testpunkt; diese Zugangsfrage bleibt vor einem STM32-Zugriff zu lösen.

## Aktueller Nachweisstand

Implementierungs-, Build- und Testresultate werden in [README.md](../README.md) und [validation.md](validation.md) festgehalten. Ein erfolgreicher Firmwarebuild oder ein Hosttest ersetzt weder Windows-USB-Enumeration noch einen echten SWD-Hardwaretest. Die Phase-2-Abnahme bleibt bis zum realen CMSIS-DAP-Nachweis offen.
