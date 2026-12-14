# Pferde-Bitmaps für LuBo

`source/horse-sprites-v1.png` enthält vier Zeilen mit je vier Posen:
Aufwachen, Idle, Fressen und Freuen. `source/pasture-v1.png` ist der gemeinsame,
unveränderte Hintergrund. Beide PNGs wurden mit der integrierten Bildgenerierung
des Imagegen-Skills aus den Nutzerreferenzen erzeugt. Die vollständigen Prompts
stehen in [PROMPTS.md](PROMPTS.md).

Der deterministische Export erfolgt mit Pillow:

```powershell
& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" scripts/build-horse-assets.py
```

Eine andere Python-Umgebung funktioniert ebenfalls, wenn Pillow installiert ist.
`--check` prüft die vorhandenen generierten Dateien, ohne sie zu überschreiben.
Die Eingabegrafiken werden niemals verändert.

Der Export teilt das transparente Sheet in ein 4×4-Raster, skaliert mit Nearest
Neighbor und richtet die Hufe nach dem Skalieren an derselben Baseline aus.
Schwach transparente, von der bestehenden Kontur eingeschlossene weiße
Körperflächen werden deckend exportiert, damit der Zaun nicht durch den Körper
scheint. Offene Zwischenräume zwischen den Beinen bleiben transparent.
Alle Posen verwenden denselben Hintergrund. Der Bereich oben rechts
`(300, 0)–(400, 30)` bleibt für den Karottenzähler frei.

Wake 3, Idle 0/3 und Happy 3 verwenden exakt dieselbe neutrale Pose. Dadurch
entsteht beim Wechsel zwischen den Zuständen kein zusätzlicher Formwechsel.

`generated/` enthält 16 Vorschau-PNGs mit exakt 400×300 Schwarzweißpixeln,
eine animierte Vorschau und ein Manifest mit Größen, Quellen-Hashes und
Frame-Prüfsummen. `include/horse_assets.h` und `src/horse_assets.cpp` sind die
generierten Firmwaredateien.

Die Bitmaps verwenden 15.000 Bytes je Bild, MSB zuerst: `1` ist Schwarz und `0`
Weiß. In der Firmware liegen die deduplizierten Frames als `(Länge, Bytewert)`-
RLE-Paare im Flash; Längen sind 1 bis 255. Aktuell benötigen die 13 eindeutigen
Frames zusammen **102.130 RLE-Bytes**, statt 240.000 Bytes für 16 rohe Vollbilder.
Der Decoder benötigt einen vom Aufrufer bereitgestellten 15.000-Byte-Puffer und
prüft Zustands-/Frameindex, Kapazität und alle RLE-Grenzen.

```cpp
horse_assets::decode(horse_game::State::Idle, 0, buffer, sizeof(buffer));
display.drawBitmap(0, 0, buffer, 400, 300, GxEPD_BLACK, GxEPD_WHITE);
```

Der Generator prüft für jedes Bild den Schwarzweiß- und RLE-Roundtrip. Zusätzlich
wurde der tatsächliche C++-Decoder am Host geprüft: alle 16 Ausgaben stimmen
bytegenau mit den Vorschau-Bitmaps überein; zu kleine Puffer und ungültige
Zustands-/Frameindizes werden abgewiesen. Temporäre Prüfarbeitsdateien liegen
unter `.pio/horse-assets-check/`.
