# Heemol ESP32-S3 als SWD-Programmiergerät

Native ESP-IDF-Firmware für das vorhandene **Heemol ESP32-S3 N16R8 DevKitC-1** als **USB-CMSIS-DAP-v2-/SWD-Adapter**. Grundlage ist Espressifs `esp-usb-bridge`; der bestehende ARM-SWD-Protokollkern bleibt unverändert. Details zur Herkunft und zu den kleinen Boardanpassungen stehen in [docs/upstream.md](docs/upstream.md).

**Stand: 11. Dezember 2026.** Aktuelles Ziel ist eine I2C-Firmware auf dem KeebDeck Basic für den ESP/Chat. Der Nutzer hat das Programmieren der Testplatine freigegeben. Vor dem Schreiben bleiben eindeutige Schutzprüfung, Firmware-Kompatibilität und Sicherung erforderlich.

| Phase | Aktueller Stand |
| --- | --- |
| 1 – Machbarkeit | Dokumentation, tatsächlichen Quellcode, originale KiCad-Schaltung/PCB und Hersteller-QMK geprüft; [Ergebnisse und Quellen](docs/feasibility.md) |
| 2 – Programmiergerät | Implementiert, mit ESP-IDF 5.3.6 kompiliert, geflasht und verifiziert. Windows erkennt den ESP an der nativen USB-Buchse als **CMSIS-DAP mit WinUSB** (303A:1002, Interface 2); CDC ist COM9. Windows-Abnahmekriterium erfüllt; STM32-Kommunikation noch nicht getestet |
| 3 – STM32 erkennen/sichern | BOOT-Zugang ohne NRST, 32 KiB Flash/RDP0 erkannt; Flash und 16 Option Bytes jeweils zweimal identisch gesichert. Ursprünglicher Testplatinen-Flash war leer. |
| 4 – STM32 programmieren | I2C-Firmware kompiliert, auf die Testplatine geschrieben und vollständig bytegleich zurückgelesen; EEPROM/Option Bytes unverändert. Der Nutzer bestätigt am 11. Dezember funktionierende Tastatur und Anzeige. [Befehle und Verkabelung](keyboard/ANLEITUNG.md) |

## Bauen und installieren

Die auf diesem Rechner bereits vorbereitete **ESP-IDF-v5.3.6-Umgebung** aktivieren und bauen:

```powershell
. .\.tools\activate-local-idf.ps1
.\scripts\build.ps1
```

Das fertige Installationsimage `build/heemol-swd.bin` ist **351.360 Bytes** groß und enthält Bootloader, Partitionstabelle und Anwendung. Build- und Prüfnachweise stehen in [docs/validation.md](docs/validation.md). Für eine reguläre Neuinstallation der Tools gilt die Windows-Anleitung.

Danach kann die ESP-Firmware bewusst installiert werden. Port vorher mit `python -m serial.tools.list_ports -v` zuordnen:

```powershell
.\scripts\flash.ps1 -Port COM8 -AllowEspOverwrite
```

Dieser ausdrückliche Aufruf überschreibt die vorhandene **ESP-Anwendung**. Für die Programmer-Installation bleibt das KeebDeck abgetrennt. Der Nutzer nannte ursprünglich COM7; ein nachfolgender ROM-Lesezugriff bestätigt den **ESP32-S3 mit 16 MB Flash und 8 MB PSRAM an COM8**. Das Skript wählt keinen Ersatzport.

Die [Windows-Anleitung](docs/windows.md) erklärt Installation, USB-Buchse, Flashen und CMSIS-DAP-Erkennung. Für die Bridge **kein `pio run`** verwenden: Die vorhandene `platformio.ini` gehört zur unten beschriebenen LuBo-Display-Anwendung. Die neue Bridge verwendet `CMakeLists.txt`, `main/`, `components/` und `sdkconfig*.defaults` unmittelbar in diesem Arbeitsverzeichnis.

## Programmer-Pins und offene Hardwarefragen

| Signal | ESP32-S3 |
| --- | --- |
| SWDIO | GPIO8 |
| SWCLK | GPIO10 |
| nRESET | GPIO11, Open Drain |
| Native USB D− / D+ | GPIO19 / GPIO20, über die native USB-Buchse zum PC |
| Bezugspotential | GND |

Die Firmware gibt nRESET vor einer Debug-Verbindung frei, kann ihn nach LOW ziehen und liest den tatsächlichen Pegel. Die unbeabsichtigte GPIO0-Belegung aus dem Upstream wurde entfernt. Der SWD-Code bleibt auf der IDF-5.3-Basis, da Upstream ab IDF 5.4 Probleme mit der SWDIO-Freigabe dokumentiert.

Die native USB-Zuordnung wurde am Gerät bestätigt. GPIO11 bleibt unverbunden: Ein stromloser Neustart mit geschlossenen KeebDeck-BOOT-Kontakten ermöglicht SWD-Zugriff auf den im ROM angehaltenen STM32. **Kein zusätzliches NRST-Kabel erforderlich.** Nach Übernahme des vorhandenen SWDIO-Fixes aus Upstream-PR40 gelangen die vollständigen Sicherungs- und Verifikationslesungen bei 25 kHz. Für den Normalbetrieb nach dem Flashen vollständig aus-/einschalten, BOOT-Kontakte offen lassen.

Keine Versorgungsschienen beider Boards ungeprüft verbinden. Die vorgesehenen Versorgungs- und Kontaktpunkte sowie sämtliche offenen Risiken stehen in [docs/feasibility.md](docs/feasibility.md). Es wurden keine zusätzlichen Hardwareanschaffungen vorausgesetzt. Vor einem späteren Backup kein Esc-Bootmagic verwenden, da die Original-QMK-Firmware dabei Flash-Konfigurationsdaten ändern kann.

Build-, Hosttest- und Hardwarestatus sind in [docs/validation.md](docs/validation.md) getrennt dokumentiert. Das Windows-Abnahmekriterium von Phase 2 ist erfüllt. pyOCD 0.47.0 verwirft den Upstream-USB-Subclass FF; **OpenOCD funktioniert dagegen mit explizitem Bulk-Interface 2** und hat den STM32 gelesen. Es wurden keine STM32-Flash-Schreib-/Löschzugriffe oder Änderungen am Leseschutz ausgeführt.

---

# LuBo-Chat auf dem E-Ink-Display

Das [Tutorial zum LuBo-Code und zur Nachrichten-API](docs/TUTORIAL-LUBO-API.md) erklärt den Weg einer Nachricht von der Tastatur über Verschlüsselung und Server bis zum Empfang sowie Programmstart, WLAN, Speicherung und Pferdespiel.

Das [Code-Handbuch](docs/code-handbuch/README.md) erklärt den aktiven Code zeilenweise und bewertet Stärken, Schwächen, offene Arbeiten und konkrete Wege zum Weiterentwickeln.

[LuBo verstehen – das Codebuch](docs/code-handbuch/BUCH.md) führt als zusammenhängender Text durch die Entscheidungen und Abläufe. Der [interaktive Zeilenleser](docs/code-handbuch/LESEN.html) zeigt Originalcode und Erklärung nebeneinander und bietet Suche und Zeilensprünge.

**14. Dezember 2026:** Die Oberfläche ist in Editor, Seitensteuerung und Renderer aufgeteilt; Details stehen unter „Code“. Der aktuelle Build belegt 78.984 Bytes RAM und 1.134.025 Bytes Programm. Alle neun lokalen Prüfgruppen einschließlich der Editor-/Controllerprüfungen und 15 Server-HTTP-Tests sind bestanden. Dieser Umbau wurde gebaut und lokal geprüft; die zuvor installierte Gerätefirmware wurde dabei nicht überschrieben.

**Stand: 13. Dezember 2026.** Die normale ESP-Anwendung in `src/main.cpp` zeigt WLAN-Einrichtung, Chat, fünf leere Lernspielplätze und das Pferdespiel auf F6 direkt über GxEPD2. Die aktuelle Firmware ist erfolgreich gebaut und auf COM7 per Flash-Hash verifiziert installiert (78.920 Bytes RAM, 1.126.553 Bytes Programm). Gezielte Tastatur-, Pferdespiel- und Bitmapdecoder-Prüfungen sind bestanden. Der lokale Befehl `scripts/test.ps1` führt diese Tests und den Firmware-Build aus; mit `-Device` kommt der Chat-Neustarttest hinzu. Nach der eingerichteten Atlas-IP-Freigabe liefern Geräte- und Papa-Token jeweils HTTP 200; der Nutzer bestätigt den funktionierenden Nachrichtenaustausch. Die vorhandene LVGL-Darstellung wird aktuell nicht kompiliert.

Die folgende Dokumentation gehört zur getrennten Arduino-Anwendung auf dem ESP32; ihre Display-Pinbelegung gilt nicht für die SWD-Bridge.

Die Anzeige verwendet den vorhandenen **GxEPD2_420_GDEY042T81**-Treiber und das bestehende 400 × 300 Pixel große Display.

## Anzeige

- Nach erfolgreicher WLAN-Verbindung erscheint ein gemeinsamer, scrollbarer Chatverlauf mit dem Titel LuBo: Selbst geschriebene Nachrichten rechts, empfangene Nachrichten links in Sprechblasen. Auf LuBo sind damit Luisas Nachrichten rechts und Papas Nachrichten links; auf Papas Seite stehen Papas eigene Nachrichten rechts. Größere FreeSans-Schrift, der feste Titel und das Eingabefeld ersetzen technische Statuszeilen, Seitenzähler und Bedienhinweise. Ein kurzer Hinweis erscheint beim Verbinden, Senden oder bei Problemen.
- **Enter** übernimmt die Nachricht sofort als eigene Sprechblase und leert das Eingabefeld. Vorher ist ihr verschlüsseltes Paket bereits im NVS gespeichert. Kleine Punkte kennzeichnen den laufenden Versand; die Serverbestätigung aktualisiert dieselbe Blase ohne Duplikat. Ein neuer Entwurf kann schon eingegeben werden; eine weitere Nachricht lässt sich absenden, sobald der vorherige Versand bestätigt ist. **Backspace** löscht, **Links/Rechts** bewegt den Cursor.
- **Hoch/Runter** scrollt durch den gemeinsamen Verlauf, auch innerhalb langer Nachrichten. Die letzten sechs Nachrichten bleiben im Arbeitsspeicher. Beim Lesen älterer Nachrichten bleibt die Position erhalten, solange der Eintrag noch im Verlauf liegt. Am unteren Rand folgt die Anzeige neuen Nachrichten automatisch.
- **Tab** stößt einen Abruf beziehungsweise einen erneuten Versuch an. **Esc** öffnet die WLAN-Auswahl; ein noch nicht gesendeter Entwurf bleibt erhalten.
- **F1 bis F5** öffnen die noch leeren Lernspiel-Seiten. **F6** öffnet Luisas Pferd auf seiner Weide. Auch **Fn + 1 bis 6** funktioniert. Auf einer Spielseite führt **Esc** zurück zum Chat; erst ein weiteres **Esc** im Chat öffnet die WLAN-Einstellung. Chatverlauf, Entwurf und Nachrichtenabruf bleiben beim Seitenwechsel erhalten.
- Das Eingabefeld nutzt die volle Breite ohne Sendepfeil. Gesendet wird mit **Enter**. Ausgehende Texte dürfen höchstens 512 Bytes, empfangene Texte höchstens 4096 Bytes enthalten. Für die vorhandene Displayschrift werden Umlaute sichtbar als `ae`, `oe`, `ue` beziehungsweise `ss` dargestellt; der Nachrichtentext selbst bleibt erhalten.

## Ruhemodus und neue Nachrichten

Nach fünf Minuten ohne frischen Tastendruck zeigt LuBo das kleine Campingbild mit dem Hinweis „Drücke eine Taste um den LuBo aufzuwecken.“ Jede Taste, auch Shift oder Fn, weckt die vorherige Seite wieder auf. Die erste Taste und ihre Wiederholungen dienen nur zum Aufwecken; sie schreiben keinen Text und verfüttern keine Karotte. Chatentwurf, Spielzustand und Karotten bleiben erhalten. Die Pferdeanimation pausiert während des Ruhebilds und setzt anschließend mit derselben Pose fort.

Die Nachrichtenabfrage läuft auf allen Spielseiten weiter: im wachen Zustand alle fünf Sekunden, im Ruhemodus nur alle zehn Minuten. Beim Eintritt in den Ruhemodus beginnt die Zehn-Minuten-Pause; beim Aufwecken wird sofort wieder geprüft. Ein bereits laufender Abruf darf noch abschließen. Mehrere wartende Nachrichten werden innerhalb eines Abrufs zügig nacheinander geladen. Sobald eine neue Papa-Nachricht eintrifft, erscheint dort oben links ein kleiner Briefumschlag. Er bleibt bis zur erfolgreichen Anzeige des Chats stehen. Eigene Nachrichten, wiederholte Abrufe und der beim Start wiederhergestellte Verlauf erzeugen keinen neuen Hinweis. Nachrichten und Animationen setzen den Fünf-Minuten-Timer nicht zurück. Der Ruhemodus schaltet die Display-Ansteuerung ab; ESP32, WLAN und Tastatur bleiben für Empfang und Aufwecken aktiv.

Das unveränderte Ausgangsbild liegt unter `assets/rest/source/rest-camp.png`, die 240 × 180 Pixel große Ein-Bit-Vorschau unter `assets/rest/preview.png`. `scripts/build-rest-image.py` erzeugt daraus `include/rest_image.h`; `--check` prüft den Export. Der normale Testbefehl `./scripts/test.ps1` enthält auch die Prüfung von Ruhemodus und Nachrichtenhinweisen.

## Pferdespiel auf F6

Das Pferd wacht beim Öffnen einmal auf und wechselt danach in eine wiederkehrende ruhige Idle-Animation. Ein frischer Druck auf die **Leertaste** verfüttert genau eine Karotte: Fressen, Freuen mit Herz, zurück zu Idle. Gedrückthalten der Taste verbraucht keine weiteren Karotten. Während Aufwachen, Fressen oder Freuen wird kein weiterer Fütterungsauftrag angenommen. Bei null Karotten bleibt das Pferd einfach stehen. Es gibt keinen Hunger, keine Krankheit und keinen Tod.

Oben rechts steht der verfügbare Vorrat. Auf ausdrücklichen Nutzerwunsch werden in dieser Testphase beim erstmaligen Anlegen **800 Karotten** gespeichert. Ein bereits gespeicherter Stand bleibt nach Stromtrennung erhalten; es wird nicht bei jedem Start aufgefüllt. Die Umstellung auf fünf Startkarotten erfolgt erst bei der späteren Fertigstellung. Der gesamte F6-Ablauf funktioniert ohne WLAN und Server. Die vorhandene Chat-Anbindung kann im Hintergrund weiterarbeiten, ist für das Pferdespiel aber nicht erforderlich.

F1–F5 enthalten noch keine festgelegten Lernspiele. Für deren spätere Belohnungen gibt es `horse_game::awardCarrots(amount)`; diese Funktion speichert den neuen Vorrat ebenfalls lokal. Sie vergibt noch keine Karotten für die leeren Seiten.

Die Weide ist in allen 400 × 300 Pixel großen Ein-Bit-Bildern identisch. Vier Bilder je Zustand liegen komprimiert im Programm-Flash. Jedes Bild bleibt nach erfolgreichem E-Paper-Transfer mindestens 500 ms sichtbar; die tatsächliche Partial-Refresh-Zeit kommt dazu. Bei Teilaktualisierungen folgt der Displayrand VCOM (`0x3C = 0x80`), damit er nicht mit jedem Bildwechsel blinkt; Vollrefreshs verwenden weiterhin die normale Randreinigung (`0x01`). Im Pferdespiel erfolgt die periodische Vollreinigung nach mindestens 120 Teilaktualisierungen beim nächsten neutralen Idle-Bild, statt die Animation alle 20 Bilder zu unterbrechen. Die Vollreinigung bleibt sichtbar; bei längeren Spielzeiten können sich vorübergehend mehr Bildreste zeigen. Grafikquellen, Erzeugungsprompts, Vorschauen und Exportbefehl stehen in [assets/horse/README.md](assets/horse/README.md). Der lokale Testbefehl prüft auch Pferdezustände, Fütterung und Speicherung.

## Verkabelung aus dem vorhandenen Displaycode

| Display | ESP32 |
| --- | --- |
| VCC | 3V3 (3,3 V) |
| GND | GND |
| CLK / SCK | GPIO 18 |
| DIN / MOSI | GPIO 23 |
| CS | GPIO 27 |
| DC | GPIO 26 |
| RST | GPIO 25 |
| BUSY | GPIO 33 |

## Serielle Steuerung des älteren LVGL-Beispiels

Die folgenden Scrollbefehle gehören zum älteren LVGL-Beispiel. Die aktuelle GxEPD2-Anwendung wird über die KeebDeck-Tastatur bedient.

Die beiden Scrolltasten verwenden GPIO 32 (hoch) und GPIO 4 (runter), jeweils gegen GND mit internem Pull-up. Die bestehende Entprellung und Ereigniswarteschlange erfassen Tastendruecke auch waehrend eines Display-Refreshs.

115200 Baud einstellen. `u` sendet einen Schritt nach oben, `d` einen Schritt nach unten. Je nach Monitor anschliessend Enter beziehungsweise Senden verwenden. Terminals, die ANSI-Pfeiltasten an den ESP senden, koennen auch Pfeil hoch und Pfeil runter verwenden.

Das Scrollen erfolgt mit `lv_obj_scroll_by_bounded()` und `LV_ANIM_OFF`.

## WLAN direkt am Gerät einrichten

Die Display-Anwendung aus `platformio.ini` verbindet sich beim Start mit dem zuletzt erfolgreich verwendeten WLAN. Gibt es keine gespeicherten Zugangsdaten oder klappt die Verbindung innerhalb von 20 Sekunden nicht, erscheint die WLAN-Auswahl auf dem Display.

Die Suche wartet auf den tatsächlichen Scanabschluss und höchstens 20 Sekunden. Der vorzeitige 6-Sekunden-Status des verwendeten Arduino-Cores beendet einen noch laufenden Scan nicht. Fehler beim Suchen oder Auslesen werden gesondert angezeigt und nicht als „keine WLANs“ behandelt.

1. Mit **Pfeil hoch/runter** auf der KeebDeck-Tastatur ein Netzwerk auswählen und **Enter** drücken.
2. Bei einem geschützten WLAN das Passwort auf dem KeebDeck eingeben und mit **Enter** verbinden. Die Anzeige zeigt ausschließlich Sternchen. Die Tasten entsprechen der **US/QWERTY-Beschriftung** der Tastatur. **Shift links oder rechts einmal antippen** schaltet den nächsten Buchstaben auf groß beziehungsweise die nächste Zeichen-Taste auf ihr Sonderzeichen um; danach gilt automatisch wieder die normale Eingabe. Shift muss dafür nicht gehalten werden. Leerzeichen und Navigation verbrauchen diese Auswahl nicht.
3. **Backspace** korrigiert die Eingabe, **Links/Rechts** bewegt die Eingabeposition. **Esc** führt zur Auswahl zurück. Bei falschem Passwort kann die Eingabe korrigiert und erneut bestätigt werden.
4. Nach Bestätigung des Passworts erscheint **„LuBo versucht sich mit dem Router zu verbinden“**. Das Wartebild wird vollständig übertragen, bevor der Verbindungsversuch beginnt. Bei Erfolg öffnet sich die Chatansicht; die Zugangsdaten werden erst jetzt im ESP gespeichert und beim nächsten Start verwendet. Fehlversuche ersetzen keine funktionierenden gespeicherten Zugangsdaten.

Offene WLANs verbinden sich nach der Auswahl ohne Passwort. `Erneut suchen` aktualisiert die Liste. **Esc** erlaubt das Abbrechen beziehungsweise den Wechsel zu einem anderen WLAN. Nach Verbindungsverlust versucht das Gerät zunächst das gespeicherte WLAN erneut und öffnet bei Misserfolg die Auswahl.

Der ESP32 verwendet **2,4-GHz-WLAN** mit offenen Netzen oder WPA/WPA2-Personal, einschließlich WPA2/WPA3-Mischbetrieb. Reine WPA3- und Enterprise-Netze werden als nicht unterstützt angezeigt. Webseiten zur Anmeldung in Gastnetzen werden nicht geöffnet. Die Zugangsdaten liegen lokal im NVS des ESP; im Quellcode und seriellen Protokoll stehen keine Passwörter.

Die funktionierende KeebDeck-Verkabelung bleibt bei **SDA GPIO21 / SCL GPIO22**, I2C-Adresse **0x1F**, 100 kHz. Ein eigener Tastaturtask liest die Ereignisse auch während eines Display-Refreshs ein. Die drei Leertastenkontakte werden zu einer Leertaste zusammengefasst. Die aktuelle WLAN-Einrichtung wird über diese Tastatur bedient.

## API-Zugang und gemeinsamen Nachrichtenschlüssel einrichten

Der Client verwendet [https://lubo-lake.vercel.app](https://lubo-lake.vercel.app). Vor dem ersten Build die lokale Konfiguration im Projektordner erzeugen:

```powershell
python .\scripts\configure-chat-api.py
```

Das Skript übernimmt `DEVICE_API_TOKEN` aus der vorhandenen `server/.env` und erzeugt beim ersten Aufruf einen zufälligen Nachrichtenschlüssel. Es schreibt `data/chat-api.json` und den Build-Header `include/chat_api_local.h`; beide Dateien sind von Git ausgeschlossen. Weitere Aufrufe behalten denselben Schlüssel und dieselben Einstellungen bei. Ein bereits vorhandener Schlüssel kann beim erstmaligen Einrichten mit `--key` übernommen werden. Ohne gültige Konfiguration zeigt LuBo `API-Zugang fehlt.` und sendet keine Anfragen.

**API-Tokens und Nachrichtenschlüssel haben getrennte Aufgaben.** `DEVICE_API_TOKEN` und `PAPA_API_TOKEN` erlauben den Serverzugriff und müssen mit den entsprechenden Vercel-Umgebungsvariablen übereinstimmen. Papas HTML-Testchat erhält im Feld **API-Token** den `PAPA_API_TOKEN` aus `server/.env`. In dessen Feld **Gemeinsamer Nachrichtenschlüssel** gehört dagegen der Wert `messageKeyHex` aus `data/chat-api.json`. Dieser Schlüssel bleibt auf den Clients und wird **niemals in Vercel eingetragen**. Wer einen anderen Nachrichtenschlüssel verwendet, kann die vorhandenen Nachrichten nicht entschlüsseln.

Der ESP verschlüsselt Texte mit AES-256-GCM, einer zufälligen 12-Byte-Nonce und einem 16-Byte-Prüftag. Das Paketformat verwendet `encryptionVersion: 1`, `keyId: shared-key-v1` und keine AAD-Zusatzdaten; es ist damit zum vorhandenen HTML-Testchat kompatibel. Ein ausstehendes verschlüsseltes Paket bleibt im NVS gespeichert, bis der Server den POST bestätigt. Wiederholungen verwenden unverändert dasselbe Paket und dieselbe Nachrichtenkennung.

HTTPS-Anfragen laufen in einem eigenen Task. Der Client prüft das Serverzertifikat mit der hinterlegten GTS-Root-R1-CA und synchronisiert zuvor die Uhrzeit per NTP. Er fragt alle fünf Sekunden nach neuen Nachrichten, jeweils mit `limit=1`; weitere Seiten werden direkt nachgeladen. Beim Start und nach einer erneuten WLAN-Verbindung haben neue eingehende Nachrichten Vorrang vor der Wiederholung einer ausstehenden Sendung.

Die letzten Nachrichten und der zugehörige Abrufcursor werden gemeinsam als verschlüsseltes Paket in einem NVS-Blob gespeichert. Beim Start wird der lokale Verlauf vor dem ersten Displaybild wiederhergestellt und schon während der automatischen WLAN-Verbindung angezeigt. Der erste Abruf setzt am gespeicherten Cursor fort. Im RAM bleiben sechs Einträge; der lokale Startcache enthält bis zu sechs neueste Nachrichten innerhalb eines Budgets von 3584 Bytes. Sehr große Pakete oder ein Speicherfehler blockieren den Empfang nicht: Der bisherige vollständige Snapshot bleibt erhalten und beim nächsten Neustart werden die seitdem fehlenden Nachrichten erneut abgerufen. Ohne gültigen Cache startet der Abruf bei Cursor `0`. Scope- und GCM-Prüfung verhindern, dass ein Cache zu einem anderen Zugang oder Schlüssel übernommen wird. Klartexte und Nachrichtenschlüssel werden nicht im Verlaufscache gespeichert.

Das kurze schwarze Zwischenbild mit heller Schrift entsteht beim vollständigen E-Ink-Refresh. Dieser Reinigungszyklus entfernt Schriftreste; anschließend bleibt die normale helle Darstellung sichtbar. Vollrefreshs erfolgen beim Bildschirmwechsel und ansonsten nach 20 Teilaktualisierungen; im Pferdespiel erst nach mindestens 120 Teilaktualisierungen beim nächsten neutralen Idle-Bild. Ein erfolgreicher Vollrefresh setzt den Zähler zurück. Mit geladenem Startcache entfallen die vorgeschalteten Such- und Verbindungsbilder beim automatischen Wiederverbinden.

Papas lokale Seite `chat-test/index.html` lädt nach dem Verbinden alle fünf Sekunden sowie bei der Rückkehr zum Tab automatisch neue Nachrichten. Nach dem Senden wird sofort abgerufen. Bei einer Aktualisierung der HTML-Datei muss eine bereits offene Browserseite einmal neu geladen und mit Token und Schlüssel erneut verbunden werden. Der lokale Testchat ist von Git ausgeschlossen und wird nicht zusammen mit dem API-Server bereitgestellt.

## Kompilieren und starten

In einem PlatformIO-Terminal im Projektordner:

```powershell
pio run
pio run --target upload
pio device monitor --baud 115200
```

Falls `pio` nicht im PATH liegt:

```powershell
& "$env:USERPROFILE\.platformio\penv\Scripts\platformio.exe" run
```

Die Anwendung verwendet den vorhandenen Upload-Port COM7. Der private API-Header wird in die Firmware eingebunden; ein Dateisystem-Upload ist nicht erforderlich.

Die lokalen Tests lassen sich mit einem Befehl starten. Er prüft Tastatur, WLAN-Zustände, WLAN-Dialog, die JavaScript-Syntax der vorhandenen Papa-Seite und den Firmware-Build:

```powershell
.\scripts\test.ps1
```

Für den Neustarttest am angeschlossenen LuBo vorher den seriellen Monitor schließen und ausführen:

```powershell
.\scripts\test.ps1 -Device
```

Der Gerätetest startet LuBo zweimal neu und prüft lokalen Verlauf, Abrufcursor, Chatbild und API-Verbindung. Mindestens eine bereits ausgetauschte Nachricht ist dafür erforderlich. Es werden keine Testnachrichten gesendet und keine Zugangsdaten vom PC eingelesen. `-Port COM7` wählt den Anschluss, `-SkipBuild` überspringt das erneute Kompilieren und `-Server` ergänzt die bestehenden Serverprüfungen. Der Testbefehl lädt keine Firmware hoch. Native Softwaretests benötigen die vorhandenen Visual Studio C++ Build Tools, Firmware und Gerätetest die lokale PlatformIO-Umgebung.

## Code

`src/main.cpp` startet die Module und ruft ihre Updates auf. `src/chat_editor.cpp` kapselt Text, Cursor und Bytegrenze für Chatentwurf und WLAN-Passwort. `src/lubo_ui.cpp` besitzt den Seitenzustand und entscheidet über Eingaben, WLAN-/API-Rückmeldungen, Ruhemodus und Spielaktionen. `src/lubo_renderer.cpp` besitzt Display, Bildpuffer, Sprechblasenlayout, Scrollposition und Refreshplanung; es liest den Seitenzustand und meldet das Ergebnis eines Displaytransfers zurück. Erst die Seitensteuerung bestätigt danach gezeichnete Nachrichten beziehungsweise den Pferdeframe. Zwischen den Modulen werden keine veränderlichen globalen UI-Variablen exportiert.

`src/chat_keyboard.cpp` liest und übersetzt die KeebDeck-Matrix. `src/chat_wifi.cpp` übernimmt Scan, Verbindungszustände und WLAN-Speicherung. `src/chat_api.cpp` führt HTTPS-Anfragen, Wiederholungen und die Nachrichtenwarteschlange aus; `src/chat_crypto.cpp` ver- und entschlüsselt die Pakete. `src/chat_ui.cpp`, `src/wifi_setup_ui.cpp` und die LVGL-Schriftdateien gehören zum älteren Chat-Beispiel und werden aktuell nicht kompiliert. Der Testbefehl umfasst eigenständige Editorprüfungen und Controllerprüfungen für Versand/Entwurf, WLAN-/Spielwechsel, Aufwecken und erfolgreiche beziehungsweise fehlgeschlagene Displayrückmeldungen.

### Ältere LVGL-Darstellung

Die folgenden Angaben zu Schrift, I1-Puffer und LVGL-Flush beschreiben den älteren Stand mit LVGL **9.4.0**.

`src/fonts/lubo_sans_16.c` enthaelt die generierte Schrift mit Umlauten. Originalschrift, Lizenz und Anleitung zum Neuerzeugen liegen in `assets/fonts/`. Texte als UTF-8 speichern. `include/lv_conf.h` enthaelt die kleine LVGL-Konfiguration; `platformio.ini` pinnt die Bibliotheksversionen. LVGL nutzt den normalen ESP32-Heap für seine Objekte, statt zusätzlich 64 KiB statischen Speicher zu reservieren, damit Anzeige und WLAN gemeinsam in den Arbeitsspeicher passen.

Der I1-Zeichenpuffer benoetigt 15.008 Bytes: ein Bit pro Pixel plus acht Bytes Palette. Die Flush-Funktion ueberspringt die Palette und uebertraegt erst nach dem letzten LVGL-Flush das fertige Bild an den vorhandenen Displaytreiber. Ein gesetztes Bit bedeutet weiss.

Die erste Anzeige verwendet einen Vollrefresh. Danach nutzt der Treiber Partial Refresh; nach jeweils 20 Aktualisierungen erfolgt wieder ein Vollrefresh, um Ghosting zu begrenzen. Das Display wird zwischen diesen Aktualisierungen nicht in den Tiefschlaf versetzt, damit der vorherige Bildzustand fuer Partial Refresh erhalten bleibt.

Dokumentation: [LVGL 9.4 – I1-Farbformat](https://docs.lvgl.io/9.4/details/main-modules/display/color_format.html), [Flexbox](https://docs.lvgl.io/9.4/details/common-widget-features/layouts/flex.html).

## Nachrichtenserver

Der getrennte Hono-/TypeScript-Server liegt in `server/`. Er nimmt verschlüsselte Nachrichten entgegen und liefert neue Nachrichten seit einer Fortsetzungsmarke. Der ESP-Client verwendet `POST /api/v1/messages` zum Senden und `GET /api/v1/messages` zum Abrufen. Einrichtung, Zugangsdaten, Fehlerantworten und der vollständige API-Vertrag werden in [server/README.md](server/README.md) beschrieben. Ob WLAN, API-Zugang und Datenbank gemeinsam funktionieren, muss durch den Nachrichtenaustausch am Gerät bestätigt werden; ein erfolgreicher Firmware-Build allein belegt das nicht.
