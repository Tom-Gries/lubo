# Pferdegrafiken

Erstellt am 13. Dezember 2026 mit der integrierten Bildgenerierung (Imagegen-Skill), anschließend technisch als 400 × 300 Pixel große Ein-Bit-Bitmaps für die Firmware exportiert. Die Originaldateien bleiben erhalten.

Referenzen des Nutzers: `Ruhiger Pony-Idle im Pixelstil.gif`, `Pixel-Pferd entdeckt eine Karotte.gif` und `Aufwachendes Pony im Pixelstil.gif`. Die neue Serie verwendet ein einheitliches Pony und einen feststehenden Hintergrund.

## Hintergrund

Datei: `source/pasture-v1.png`. Referenz: erstes Bild des Idle-GIFs.

```text
Use case: stylized-concept. Asset type: background bitmap for a 400 by 300 pixel monochrome e-paper horse game. Use the supplied image as the visual style and pasture reference only. Create ONE landscape 4:3 image, preferably exactly 400x300 pixels: a calm black and white Game Boy pixel-art pasture, one cropped tree at far left, a simple wooden fence crossing the middle distance, a few sparse grass tufts near the lower corners. Remove the horse entirely: the foreground is empty and clean to receive a separate horse sprite. Keep the central area from about x100 to x320, y70 to y285 mostly open. Leave the upper-right sky blank for a carrot counter. Pure solid black and solid white only, no gray, no cream, no dithering, no paper texture, no gradients. Crisp chunky pixel edges, 2 to 3 pixel looking strokes, quiet charming children's-game aesthetic matching the supplied reference. No letters, no numbers, no interface, no carrots, no hearts, no animals, no drop shadows. Keep the image flat, fully opaque and clean.
```

## Animationsbilder

Datei: `source/horse-sprites-v1.png`. Referenzen: erstes Idle-Bild für die Ponyfigur und erstes Aufwachen-Bild für die liegende Pose. Transparenter Hintergrund.

```text
Use case: stylized-concept. Asset type: production 4x4 animation sprite sheet for a monochrome e-paper pony game. Create a perfectly regular square sprite sheet of 16 equal cells, FOUR columns and FOUR rows, preferably 1024x1024 pixels with each cell 256x256. Every cell contains the SAME cute white pony with black mane and tail, one small black heart marking on its flank, facing RIGHT, following the first supplied reference's pony identity. Second reference is ONLY a guide to its sleeping/waking pose. Strict consistency: same anatomy, proportions, size, placement and pixel grid in all cells. Each cell has the same foot/ground baseline near y224 and generous transparent padding so the pony and heart/carrot never touch the cell boundary. Filled white pony body must be OPAQUE WHITE inside the black outline, not see-through. Outside the pony and animation effects is fully transparent. No tree, fence, grass, ground, scenery, lettering, labels, cell borders, or grid lines. Pure black and white pixel art only; absolutely no gray, cream, texture, dithering or gradients. Thick clean pixel-edged outlines, charming Game Boy sprite, no antialiasing. ROW 1, left to right WAKE: (1) lying asleep eyes closed; (2) lying with eyes open and head raised; (3) sitting halfway up, alert; (4) standing neutral with eyes open. ROW 2 IDLE: (1) same standing neutral pose as row1 cell4; (2) same pose but blinking with closed eyes; (3) same pose, ears slightly turned and tail gently to one side; (4) EXACT neutral standing pose again. Do not move its feet or whole body in idle. ROW 3 EAT: (1) neutral standing, one small black-and-white carrot appears immediately in front of mouth; (2) head lowered toward carrot; (3) biting and chewing half of that carrot; (4) chewing with carrot gone, head low. ROW 4 HAPPY: (1) standing upright and smiling, tiny outlined heart above head; (2) same smiling pose, clearly visible black heart above head; (3) same smile, heart smaller; (4) returns to the EXACT neutral standing pose with NO heart, identical to row2 cell1. All 16 cells must remain distinct fixed-size frames in the exact row/column order specified. Keep horse safely within cell x20..230 and y25..225 including mane/tail; heart may reach y8. Consistent baseline and same side-view identity are essential.
```
