# Editor-Hosttests

Prüft die aktive Implementierung aus `src/chat_editor.cpp` mit einem kleinen
Arduino-String-Stub. Die Tests erfassen Einfügen am Anfang und in der Mitte,
Cursorgrenzen, Backspace, leere Eingabe, unabhängige Chat-/Passworteditoren sowie
die Grenzen von 64 und 512 Bytes. Der Editor bleibt wie die bisherige Oberfläche
byteorientiert; Unicode-Zeichenbehandlung ist nicht Teil dieses Umbaus.

Vom Projektordner aus:

```powershell
.\tests\editor-host\run.ps1
```

Der Befehl nutzt die vorhandenen Visual Studio C++ Build Tools, findet bei Bedarf
deren Umgebung und legt nur Buildartefakte unter `.pio/editor-host-tests/` an.
