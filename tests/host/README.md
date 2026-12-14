# Native GPIO-/Reset-Prüfung

Aus dem Projektverzeichnis in PowerShell mit vorhandenen Visual Studio C++ Build Tools:

```powershell
.\tests\host\run.ps1
```

Der Test kompiliert die tatsächlichen Dateien `debug_gpio.c` und `DAP.c` unverändert mit einem kleinen ESP-IDF-Treibermodell. Er sendet CMSIS-DAP-Befehlspakete an `DAP_ProcessCommand()` und prüft Reset vor dem Verbinden, Open-Drain-Konfiguration ohne Push-Pull-HIGH, physisches Reset-Readback, Erhalt des Resetpegels beim Verbinden, Resetpuls, wiederholtes Trennen sowie unabhängige Dedicated-GPIO-Ein-/Ausgabekanäle ohne GPIO0 als Füllpin. Zwei weitere Prozesse prüfen den Abbruch bei belegtem Ausgabekanal und bei einem Treiberfehler.

`verify-upstream.ps1` vergleicht fünf Protokoll-/Transportdateien mit SHA-256-Werten der Original-Git-Blobs des festgelegten Upstream-Commits. Dabei wird ausschließlich CRLF zu LF normalisiert, damit sowohl Windows-Checkouts als auch die LF-Vorgabe der `.gitattributes` funktionieren. Der Quellinhalt muss ansonsten identisch sein.

Die SWD-Transferfunktionen sind ausschließlich Link-Stubs, die bei einem Aufruf sofort fehlschlagen. Dies ist kein SWD-Protokollersatz. Der Test bestätigt weder USB-Enumeration noch elektrische Pegel, tatsächliches Timing oder Kommunikation mit einem STM32. Kompilate bleiben in einem neuen, von Git ignorierten Unterverzeichnis von `.pio/host-tests/`.


Vorab vergleicht `verify-upstream.ps1` fünf Protokoll-/Transportdateien mit SHA-256-Werten aus den rohen Git-Blobs des festgelegten Upstream-Commits `09a160432555ba936a47a1b32ca7fbf17922d709`. Ausschließlich CRLF-Zeilenenden werden vor dem Hashen zu LF normalisiert; alle anderen Bytes bleiben für den Vergleich erhalten. Damit funktioniert die Prüfung nach normalen Git-Checkouts mit LF oder CRLF. Sie lässt sich auch ohne C-Compiler separat ausführen.


