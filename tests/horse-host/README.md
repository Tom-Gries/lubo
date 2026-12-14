# Pferdespiel-Logik lokal pruefen

Im Projektordner mit den vorhandenen Visual Studio C++ Build Tools ausfuehren:

```powershell
.\tests\horse-host\run.ps1
```

Der Test kompiliert die echte `src/horse_game.cpp` mit einem simulierten
Preferences-Speicher. Er prueft Animationsreihenfolge und Anzeigezeit, genau eine
gespeicherte Karotte je erfolgreicher Fuetterung, Nullbestand, Belohnungen,
Neustart ohne Nachfuellen, Ueberlaufschutz sowie Speicherfehler und defekte Daten.
Danach wird die echte `src/horse_assets.cpp` mit einem kleinen PROGMEM-Stub
kompiliert. Alle 16 Bilder muessen exakt 15000 Bytes liefern, die umliegenden
Speicherwaechter erhalten und ungueltige Argumente ablehnen. Die neutrale Pose
am Ende des Aufwachens, zu Beginn und Ende von Idle sowie am Ende des Freuens
muss bytegleich sein. Dafuer werden weder Pillow noch temporaere SDK-Dateien
benoetigt.
Es wird kein Geraet geoeffnet und kein Netzwerk verwendet.
