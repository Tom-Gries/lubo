# KeebDeck programmieren und testen

Arbeitsverzeichnis in PowerShell:

```powershell
Set-Location -LiteralPath 'C:\Users\Tom Gries\Documents\PlatformIO\Projects\Chat'
```

Die angeschlossene Testplatine ist programmiert und bytegenau verifiziert. Beleg: `program-runs/20261211T164201241Z-2df6afe0/verification.json`. Für den Normalbetrieb muss sie neu eingeschaltet werden, BOOT offen. Der Nutzer hat am 11. Dezember 2026 bestätigt, dass Tastatur und Bildschirm funktionieren. Die WLAN-Einrichtung wird mit der Display-Anwendung aus dem Hauptprojekt gebaut; der unten beschriebene Tester bleibt ein getrenntes Diagnoseprogramm.

## Weitere Platinen flashen

Vor jedem Platinenwechsel USB abziehen. Der ESP32-S3 bleibt mit seiner nativen USB-Buchse als Programmiergerät am PC.

| ESP32-S3 | KeebDeck |
| --- | --- |
| GPIO8 | IO / SWDIO / TP4, orange |
| GPIO10 | CLK / SWCLK / TP5, blau |
| GND | GND / TP2, schwarz |
| 3V3 | 3.3V / TP3, rot |

Kein weiteres USB-Kabel am KeebDeck. GPIO11 bleibt frei. BOOT-Pads der stromlosen Tastatur verbinden, ESP-USB einstecken, nach zwei Sekunden BOOT-Brücke entfernen.

Jeweils **nur die gerade angeschlossene Platine** programmieren:

```powershell
.\scripts\flash-keebdeck.ps1 -Board tastatur2
```

Für die weiteren Platinen entsprechend `tastatur3`, `tastatur4`, `tastatur5` einsetzen. Das Skript prüft Chip/Flashgröße/Leseschutz, sichert jede Platine doppelt, verwendet die bereits kompilierte BIN, beschreibt ausschließlich Anwendungsseiten und vergleicht den vollständigen Readback. EEPROM und Option Bytes müssen unverändert bleiben. Bei Schutz oder Fehler wird abgebrochen, niemals automatisch entsperrt.

Erfolgreiches Ende: `4/4 FERTIG`. Danach Strom aus/ein mit **offenen** BOOT-Kontakten. Es ist kein Neubauen der Firmware nötig.

Dateien: `keyboard/artifacts/keebdeck_basic_i2c.bin`, zugehörige HEX und `firmware-manifest.json`. Sicherungen liegen unter `backups/<Platinenname>-<Zeit>/`, Schreibnachweise unter `program-runs/<Zeit>/verification.json`. Die vorhandenen Tools liegen lokal unter `.tools/`.

## Mit zweitem ESP32 Dev Module testen

Beide ESPs vor dem Umstecken stromlos machen. Die KeebDeck-Leitungen **am S3 abziehen**, nicht ablöten. Für den Test versorgt ausschließlich der zweite ESP32 die Tastatur; S3-Verbindungen und KeebDeck-USB bleiben getrennt.

| ESP32 Dev Module | KeebDeck |
| --- | --- |
| GPIO21 | SDA / TP6, gelb |
| GPIO22 | SCL / TP1, grün |
| GND | GND / TP2, schwarz |
| 3V3 | 3.3V / TP3, rot |

SWDIO und SWCLK bleiben beim Test frei. BOOT offen lassen. Zweiten ESP32 per USB mit dem Laptop verbinden.

```powershell
$pio = "$env:USERPROFILE\.platformio\penv\Scripts\platformio.exe"
& $pio device list
$port = Read-Host 'COM-Port des zweiten ESP32 (nicht COM9 des S3-Programmierers)'
& $pio run --project-dir keyboard/test-esp --target nobuild --target upload --upload-port $port
& $pio device monitor --port $port --baud 115200
```

Das Testprogramm ersetzt vorübergehend die bisherige Display-Anwendung dieses ESP32. Deren Quellen im Hauptprojekt bleiben unverändert.

Erwartete Erkennung: `I2C OK: KeebDeck ID=0x6B`. Beim Drücken und Loslassen erscheinen zum Beispiel `DOWN Q` und `UP Q`, dazu Zeile/Spalte. Jede physische Taste einzeln testen; `?` zeigt Zähler und gehaltene Positionen, `r` setzt den Testzähler zurück. Die Leertaste kann mehrere Dome/Positionen melden. Die Ausgabe erfolgt im seriellen Monitor; sie macht den Test-ESP nicht zum USB-HID-Keyboard.

Tester-Quellcode: `keyboard/test-esp/src/main.cpp`. Gebaut für ESP32 Dev Module; GPIO21/22, I2C-Adresse 0x1F, Bus 100 kHz, seriell 115200 Baud.
