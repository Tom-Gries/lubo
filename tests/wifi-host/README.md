# WLAN-Hosttests

Die Tests kompilieren die tatsächliche `src/chat_wifi.cpp` mit kleinen Stubs für
Arduino, WiFi, NVS und Heapdiagnose. Es werden keine echten WLANs gesucht und
keine Zugangsdaten des Rechners verwendet.

```powershell
.\tests\wifi-host\run.ps1
```

Neben Netzwerksortierung, Deduplizierung, Eingabeprüfung und dauerhafter
Zugangsspeicherung werden die beiden unabhängigen Scaninformationen nachgestellt:
das Core-Ergebnis von `scanComplete()` und der Treiberabschluss `SCAN_DONE`.
Erfasst sind beide Ankunftsreihenfolgen, ein fehlgeschlagener Treiberabschluss,
nicht auslesbare trotz erkannter Netze und eine tatsächlich leere Netzumgebung.
Der frühe Arduino-Core-Softtimeout darf den laufenden Scan nicht beenden; die
eigene 20-Sekunden-Grenze bleibt auch bei `millis()`-Überlauf wirksam.
