# Ruhemodus und Nachrichtenhinweis lokal pruefen

```powershell
.\tests\activity-host\run.ps1
```

Der Test kompiliert den echten, hardwareunabhaengigen Zustandshelfer
`include/lubo_activity.h` und den Abrufplaner `include/chat_poll_schedule.h`.
Er prueft die genaue Fuenf-Minuten-Grenze,
Aufwecken ohne versehentliche Eingabe, gehaltene Tasten, den `millis()`-Ueberlauf,
bereits gespeicherte Nachrichten sowie doppelte und waehrend eines
Displayupdates neu eintreffende Nachrichten. Netzwerkereignisse setzen den
Ruhetimer nicht zurueck.

Der Abrufplaner wird mit fuenf Sekunden im aktiven Zustand und zehn Minuten
im Ruhemodus geprueft: ein sofortiger Abruf beim Aufwecken, unveraenderte
Ruhefristen trotz wiederholter Synchronisierung, Abruffehler, Wiederverbinden,
schnelles Nachladen mehrerer Seiten und ueberlaufende Zeitstempel inklusive
einer gueltigen Frist von null.

Es wird kein Geraet geoeffnet und kein Netzwerk verwendet. Benoetigt werden
die vorhandenen Visual Studio C++ Build Tools.
