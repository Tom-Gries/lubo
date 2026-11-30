# LVGL-Chatbeispiel auf dem E-Ink-Display

Eigenstaendiges Arduino-Beispiel mit LVGL **9.4.0**, dem vorhandenen **GxEPD2_420_GDEY042T81**-Treiber und dem bestehenden 400 x 300 Pixel grossen Display.

## Anzeige

- Weisser Hintergrund, schwarzer Text und rechteckige Textboxen mit schwarzem 1-Pixel-Rahmen.
- Links und rechts abwechselnde Ausrichtung durch LVGL Flexbox.
- LVGL berechnet Textumbruch, Hoehe und Anordnung automatisch.
- Die Schrift Noto Sans (16 Pixel) unterstuetzt Umlaute und das scharfe S: ÄÖÜäöüß.
- Unten bleibt ein natives LVGL-Eingabefeld mit dem Platzhalter `Nachricht schreiben...` sichtbar. Es scrollt nicht mit dem Verlauf und verwendet keinen blinkenden Cursor. Eine Tastatur ist noch nicht angebunden.
- Die erste Nachricht erscheint sofort. Alle zehn Sekunden folgt eine weitere, bis alle zehn Texte sichtbar im Verlauf enthalten sind (nach etwa 90 Sekunden).
- Der Verlauf scrollt bei neuen Nachrichten mit, solange du bereits am unteren Ende bist. Beim Lesen aelterer Nachrichten bleibt deine Position erhalten.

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

## Steuerung ueber den seriellen Monitor

Die beiden Scrolltasten verwenden GPIO 32 (hoch) und GPIO 4 (runter), jeweils gegen GND mit internem Pull-up. Die bestehende Entprellung und Ereigniswarteschlange erfassen Tastendruecke auch waehrend eines Display-Refreshs.

115200 Baud einstellen. `u` sendet einen Schritt nach oben, `d` einen Schritt nach unten. Je nach Monitor anschliessend Enter beziehungsweise Senden verwenden. Terminals, die ANSI-Pfeiltasten an den ESP senden, koennen auch Pfeil hoch und Pfeil runter verwenden.

Das Scrollen erfolgt mit `lv_obj_scroll_by_bounded()` und `LV_ANIM_OFF`.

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

Die Vorlage verwendet den vorhandenen Upload-Port COM7. Fuer dieses Beispiel ist kein Dateisystem-Upload erforderlich.

## Code

`src/main.cpp` enthaelt nur den Programmstart und die Hauptschleife. Das UI-Modul liegt in `src/chat_ui.cpp`, seine Schnittstelle in `include/chat_ui.h`. Dort werden Display, Scrolltasten, serieller Monitor und LVGL bedient; die Beispieltexte stehen oben in `messages`.

`src/fonts/lubo_sans_16.c` enthaelt die generierte Schrift mit Umlauten. Originalschrift, Lizenz und Anleitung zum Neuerzeugen liegen in `assets/fonts/`. Texte als UTF-8 speichern. `include/lv_conf.h` enthaelt die kleine LVGL-Konfiguration; `platformio.ini` pinnt die Bibliotheksversionen.

Der I1-Zeichenpuffer benoetigt 15.008 Bytes: ein Bit pro Pixel plus acht Bytes Palette. Die Flush-Funktion ueberspringt die Palette und uebertraegt erst nach dem letzten LVGL-Flush das fertige Bild an den vorhandenen Displaytreiber. Ein gesetztes Bit bedeutet weiss.

Die erste Anzeige verwendet einen Vollrefresh. Danach nutzt der Treiber Partial Refresh; nach jeweils 20 Aktualisierungen erfolgt wieder ein Vollrefresh, um Ghosting zu begrenzen. Das Display wird zwischen diesen Aktualisierungen nicht in den Tiefschlaf versetzt, damit der vorherige Bildzustand fuer Partial Refresh erhalten bleibt.

Dokumentation: [LVGL 9.4 – I1-Farbformat](https://docs.lvgl.io/9.4/details/main-modules/display/color_format.html), [Flexbox](https://docs.lvgl.io/9.4/details/common-widget-features/layouts/flex.html).

## Nachrichtenserver

Der getrennte Hono-/TypeScript-Server liegt in `server/`. Er nimmt verschluesselte Nachrichten entgegen und liefert neue Nachrichten seit einer Fortsetzungsmarke. Einrichtung, Zugangsdaten und die beiden Endpunkte werden in [server/README.md](server/README.md) beschrieben. Die aktuelle ESP-Firmware bleibt das lokale UI-Beispiel; die Anbindung an diese API ist ein eigener naechster Schritt.
