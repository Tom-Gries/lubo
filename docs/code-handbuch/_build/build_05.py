"""Erklärt Decoderlogik und ordnet jede generierte Bilddatenzeile ihrem Ziel zu."""
from pathlib import Path
import hashlib
import html
import re

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'docs/code-handbuch/05-grafikdaten-und-decoder.md'

NOTES = {
1:'Der Generator besitzt diese Datei; Bildänderungen sollen aus dem Exportskript kommen, damit Quelle und Ausgabe zusammenpassen.',
2:'Bindet die öffentliche Decoder- und Größenbeschreibung ein.',
4:'Stellt PROGMEM und pgm_read_byte für den Zugriff auf Flashdaten bereit.',
5:'Stellt std::memset für das schnelle Ausfüllen eines Laufs bereit.',
7:'Verbirgt Bildarrays und Hilfsfunktionen im dateilokalen Namensraum.',
4297:'Ein EncodedFrame besteht aus einem Zeiger auf komprimierte Flashdaten und deren Länge in Bytes.',
4298:'Beginn der 16 logischen Frames; wiederholte neutrale Bilder verweisen auf dasselbe Array statt doppelte Daten zu speichern.',
4317:'Übersetzt einen typisierten Spielzustand in den Index seines Viererclips.',
4319:'Wählt den passenden Clip aus dem Zustandsenum.',
4321:'Wake belegt Clip 0 und damit die Frames an den Tabellenindizes 0–3.',
4322:'Idle belegt Clip 1 und damit die Frames an den Tabellenindizes 4–7.',
4323:'Eat belegt Clip 2 und damit die Frames an den Tabellenindizes 8–11.',
4324:'Happy belegt Clip 3 und damit die Frames an den Tabellenindizes 12–15.',
4325:'Ein ungültiger Zustand wird als -1 zurückgegeben und vor dem Arrayzugriff abgewiesen.',
4330:'Öffnet den öffentlich nutzbaren Namensraum der Grafikfunktionen.',
4332:'Gibt für einen gültigen Zustand die Anzahl der Frames seines Clips an.',
4334:'Ungültiger Zustand ergibt null, alle gültigen Zustände besitzen vier Frames.',
4337:'Entpackt genau einen ausgewählten Frame in einen vom Aufrufer bereitgestellten Puffer und meldet Erfolg.',
4339:'Prüft/übersetzt den Zustand einmal vor der Auswahl.',
4340:'Weist ungültigen Zustand, Frame ab vier, Nullzeiger und weniger als 15.000 Bytes Kapazität zurück.',
4341:'Berechnet Clipanfang plus Frameindex und holt Zeiger/Länge des passenden komprimierten Bildes.',
4342:'Jeder Lauf besteht aus zwei Bytes; eine ungerade Datenlänge kann kein gültiges RLE-Paket sein.',
4343:'Zählt die bereits ausgegebenen unkomprimierten Bitmapbytes.',
4344:'Geht den komprimierten Datenstrom in Zwei-Byte-Schritten durch.',
4346:'Liest das erste Byte des Paars als Wiederholungsanzahl aus dem Flash.',
4347:'Liest das zweite Byte als zu wiederholenden Bitmapwert aus dem Flash.',
4348:'Weist Null-Läufe und einen Lauf außerhalb des noch freien Zielpuffers zurück; die vorherige Prüfung hält written innerhalb der Grenze.',
4349:'Füllt count aufeinanderfolgende Zielbytes mit value; jedes dieser Bytes beschreibt acht Pixel.',
4350:'Verschiebt den nächsten freien Zieloffset um die gerade ausgegebene Laufgröße.',
4352:'Erfolg gilt nur, wenn am Ende exakt 15.000 Bytes für 400 × 300 Pixel geschrieben wurden.',
}

REST = {
1:'Verhindert mehrfache Definition beim Einbinden des Headers.',
3:'Stellt size_t für Bitmapgrößen bereit.',
4:'Stellt uint8_t und uint16_t bereit.',
5:'Stellt die Kennzeichnung für Daten im Programmspeicher bereit.',
7:'Kennzeichnet die Datei als Generatorausgabe; Pixeländerungen erfolgen an der Bildquelle.',
8:'Dokumentiert den SHA-256 der damaligen Bildquelle zur Zuordnung der Exportausgabe.',
9:'Die Namen des Ruhebildes bleiben im eigenen Namensraum.',
11:'Das Ruhebild ist 240 Pixel breit, daher benötigt eine vollständige Bildzeile 30 Bytes.',
12:'Das Bild ist 180 Pixel hoch.',
13:'240 × 180 / 8 ergibt 5400 Bitmapbytes.',
14:'Innerhalb jedes Bytes ist das höchstwertige Bit der linke Pixel; Eins steht für Schwarz.',
15:'Beginnt das unkomprimierte Bytearray im Flash; beim Zeichnen wird kein RLE-Decoder gebraucht.',
355:'Prüft schon beim Kompilieren, dass die Arraygröße exakt zur deklarierten Bitmapgröße passt.',
}

INTRO = '''# 05 – Jede Bilddatenzeile und der Grafikdecoder

[Zum Handbuch](README.md)

Auch generierte Daten sind hier vollständig mit ihren Originalzeilennummern erfasst. Eine Hexzeile ist kein Programmschritt: Sie beschreibt Bildbytes. Deshalb erklärt die Tabelle für jede solche Zeile ihren konkreten Datenbereich, ihre Lauflängen und die betroffenen Pixelzeilen. Die 58 Zeilen am Ende von `horse_assets.cpp` enthalten die tatsächlich ausgeführte Auswahl-/Decoderlogik.

## Vom Pixel zum Byte

Ein Schwarzweißpixel benötigt ein Bit. Acht Pixel passen in ein Byte. Ein 400 × 300-Pferdebild benötigt deshalb 400 × 300 / 8 = **15.000 Bytes**. Innerhalb eines Bytes wird das höchstwertige Bit zuerst gezeichnet: `0x80` steht für einen schwarzen Pixel gefolgt von sieben weißen; `0xff` für acht schwarze Pixel.

Die Pferdebilder sind zusätzlich RLE-komprimiert. Je zwei Quellbytes bedeuten **Anzahl, Bitmapwert**. Das Paar `0x03, 0xff` schreibt drei Bytes `ff ff ff` und damit 24 schwarze Pixel in den Ausgabestrom. Die Anzahl zählt Bytes, nicht Pixel. Ein Lauf darf eine Pixelzeilengrenze überschreiten: Das Ziel ist ein fortlaufender Bildpuffer mit 50 Bytes pro Zeile. Die Offsetangaben unten sind nullbasiert und einschließlich beider Grenzen. Pixelkoordinaten beginnen ebenfalls bei null.

Das Ruhebild ist kleiner, 240 × 180, und unkomprimiert. Jede Bytezeile der Tabelle enthält deshalb bereits die direkt zu zeichnenden Pixel.

'''

AFTER = '''
## Stärken, Grenzen und Weiterverwendung

**Stärken:** Die Bilddaten liegen im Flash. Das Programm benötigt nur einen wiederverwendeten 15.000-Byte-Puffer. Identische neutrale Frames werden in `kFrames` mehrfach referenziert und nur einmal gespeichert. `decode()` prüft Zustand, Index, Kapazität, Paarstruktur, Laufgrenzen und die exakte Endgröße. Die mitgelieferten Decoderprüfungen in `tests/horse-host` prüfen die echte C++-Implementierung.

**Grenzen:** RLE spart bei flächigen Schwarzweißgrafiken viel, bei starkem Rauschen kann das Format größer als die Rohbitmap werden. Der Decoder erkennt strukturelle Fehler, aber keine inhaltlich veränderten Bytes, die zufällig dieselbe gültige Endgröße ergeben. Die Bilder sind auf vier Clips mit je vier Frames und diese Displaygröße zugeschnitten. Eine neue Clipanzahl erfordert Generator, Tabellen und Größenkonstanten gemeinsam anzupassen.

**Änderung eines Bildes:** Die Quellen unter `assets/horse/` beziehungsweise `assets/rest/` bearbeiten, anschließend `scripts/build-horse-assets.py` beziehungsweise `scripts/build-rest-image.py` mit der in deren README beschriebenen Python-/Pillow-Umgebung ausführen. Die generierten Arrays nicht von Hand bearbeiten. `--check` dient dem Abgleich ohne Neuschreiben. Nach einem neuen Export die C++-Decoderprüfung und den Firmware-Build ausführen; danach erst die reale E-Paper-Darstellung beurteilen. Ein korrekter Pixelpuffer belegt noch keine angenehme Animation auf dem langsamen Panel.

**Was noch offen ist:** Die aktuelle Animation ist implementiert. Andere Tiere, weitere Posen, zusätzliche Farbstufen und andere Auflösungen sind Erweiterungsideen, keine bestehenden Funktionen. Vor einer solchen Erweiterung Flashbedarf, RAM-Puffer und sichtbare Refreshzeiten messen.
'''

def generic(code):
    line=code.strip()
    if not line: return 'Leerzeile ohne Laufzeitwirkung; trennt Daten oder Funktionen.'
    if line in ('{','}', '};'): return 'Öffnet beziehungsweise schließt den zugehörigen Array-, Funktions- oder Namensraumblock.'
    if line.startswith('//'): return 'Kommentar zur Erzeugung oder Darstellung dieser Daten; wird nicht ausgeführt.'
    raise ValueError(f'Nicht erklärte Logik: {code}')

def table_line(n,code,note):
    return f'| {n} | <code>{html.escape(code,quote=False).replace(chr(124),"&#124;") or " "}</code> | {note} |'

def heading(path):
    raw=(ROOT/path).read_bytes()
    digest=hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest()
    return [f'\n## Datei: {path}\n',f'[Original](../../{path}) · {len(raw.decode("utf-8-sig").splitlines())} Zeilen · SHA-256 (LF-normalisiert): `{digest}`\n','| Zeile | Code | Erklärung |','| ---: | --- | --- |']

def main():
    result=[INTRO]
    path='src/horse_assets.cpp'
    rows=heading(path)
    lines=(ROOT/path).read_text(encoding='utf-8-sig').splitlines()
    image=None
    written=0
    logical=0
    total_encoded=0
    for n,code in enumerate(lines,1):
        declaration=re.search(r'const uint8_t (kImage\d+)\[\] PROGMEM',code)
        values=re.findall(r'0x([0-9a-f]{2})',code)
        if declaration:
            if image and written!=15000: raise ValueError((image,written))
            image=declaration[1];written=0
            note=f'Beginnt {image}, ein eindeutiges RLE-komprimiertes Vollbild im Flash. Der Decoder schreibt daraus 15.000 Bitmapbytes.'
        elif image and values:
            data=[int(x,16) for x in values]
            if len(data)%2: raise ValueError(n)
            count=sum(data[::2])
            if 0 in data[::2]: raise ValueError(n)
            pairs=', '.join(f'{a}×{b:02x}' for a,b in zip(data[::2],data[1::2]))
            note=f'{image}: {len(data)//2} Paare (Byteanzahl × Hexwert): {pairs}. Erzeugt {count} Bytes an Zieloffset {written}–{written+count-1}, Pixelzeilen y={written//50}–{(written+count-1)//50}.'
            written+=count;total_encoded+=len(data)
        elif 4299<=n<=4314:
            clip=('Wake','Idle','Eat','Happy')[logical//4]
            data_name=re.search(r'\{(kImage\d+)',code)[1]
            note=f'Tabelleneintrag {logical}: {clip}, Frame {logical%4}, verweist auf {data_name} und dessen komprimierte Bytelänge. sizeof zählt Arraybytes, nicht Pixel.'
            logical+=1
        else:
            note=NOTES.get(n) or generic(code)
        rows.append(table_line(n,code,note))
    if written!=15000 or logical!=16: raise ValueError((written,logical))
    result.append('\n'.join(rows))
    path='include/rest_image.h';rows=heading(path);offset=0
    for n,code in enumerate((ROOT/path).read_text(encoding='utf-8-sig').splitlines(),1):
        values=re.findall(r'0x([0-9a-f]{2})',code)
        if values:
            count=len(values)
            black=sum(int(x,16).bit_count() for x in values)
            note=f'Direkte Bildbytes {offset}–{offset+count-1}: {count*8} Pixel an fortlaufenden Pixelpositionen {offset*8}–{(offset+count)*8-1}, Bildzeilen y={offset//30}–{(offset+count-1)//30}; {black} schwarze und {count*8-black} weiße Pixel. Reihenfolge von links nach rechts, dann nächste Bildzeile.'
            offset+=count
        else: note=REST.get(n) or generic(code)
        rows.append(table_line(n,code,note))
    if offset!=5400: raise ValueError(offset)
    result.append('\n'.join(rows));result.append(AFTER)
    OUT.write_text('\n'.join(result)+'\n',encoding='utf-8',newline='\n')
    print(f'{OUT.name}: 4710 Originalzeilen; RLE-Daten {total_encoded} Bytes, Ruhebitmap {offset} Bytes.')

if __name__=='__main__':main()
