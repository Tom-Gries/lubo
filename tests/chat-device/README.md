# LuBo-Geraetetest

Der Test liest die Diagnoseausgabe der installierten Firmware ueber PySerial und
startet den ESP zweimal automatisch ueber EN neu. Vorher den seriellen Monitor
schliessen und mindestens eine Nachricht zwischen Papa und LuBo austauschen.

Vom Projektordner aus:

```powershell
& "$env:USERPROFILE\.platformio\penv\Scripts\python.exe" tests/chat-device/check.py --port COM7 --timeout 45
```

Der erste Start muss einen Cache laden oder aufbauen sowie API und Chatbild
erreichen. Bei frisch aufgebautem Cache wartet der Test sechs Sekunden seit dem
letzten Commit. Beim zweiten Start muss das erste Bild bereits der gespeicherte
Chat sein und der erste GET am geladenen Cursor fortsetzen.

Beim zweiten, aus dem Cache gestarteten Boot darf das abgeschlossene Chatbild
standardmaessig hoechstens acht Sekunden brauchen. `--max-frame-seconds 0`
deaktiviert diese Zeitgrenze. Der erste Kaltstart darf den Cache innerhalb des
allgemeinen Zeitlimits aufbauen. Das Zeitlimit
`--timeout` gilt je Start.

Exitcodes: `0` bestanden, `1` fehlgeschlagen/abgebrochen, `2` leerer Chat (erst eine
Nachricht austauschen). Der Test druckt ausschliesslich freigegebene technische
Diagnosezeilen; er liest keine Zugangsdaten, sendet keine Testnachricht und
installiert keine Firmware.
