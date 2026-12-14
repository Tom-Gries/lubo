"""Prüft Quellabdeckung, kopierten Code, Hashes und lokale Handbuchlinks."""
from pathlib import Path
import hashlib
import html
import json
import re
import sys
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[3]
BOOK=ROOT/'docs/code-handbuch'
EXPECTED={
 '01-programm-und-anzeige.md':['platformio.ini','src/main.cpp','include/chat_editor.h','src/chat_editor.cpp','include/lubo_ui_state.h','include/lubo_ui.h','src/lubo_ui.cpp','include/lubo_renderer.h','src/lubo_renderer.cpp','include/lubo_activity.h','include/chat_poll_schedule.h','include/lubo_display.h'],
 '02-api-client-und-krypto.md':['src/chat_api.cpp','src/chat_crypto.cpp','include/chat_api.h','include/chat_crypto.h','include/chat_api_local.example.h','include/chat_api_ca.h'],
 '03-tastatur-wlan-pferd.md':['src/chat_keyboard.cpp','src/chat_wifi.cpp','src/horse_game.cpp','include/chat_keyboard.h','include/chat_wifi.h','include/horse_game.h','include/horse_assets.h'],
 '04-server-und-konfiguration.md':['server/src/app.ts','server/src/messages.ts','server/src/mongodb.ts','server/package.json','server/tsconfig.json','scripts/configure-chat-api.py'],
 '05-grafikdaten-und-decoder.md':['src/horse_assets.cpp','include/rest_image.h'],
 '06-papas-browser-client.md':['chat-test/index.html'],
 '07-tastatur-firmware.md':['keyboard/keebdeck_basic_i2c/i2c_slave_kbd.c','keyboard/keebdeck_basic_i2c/i2c_slave_kbd.h','keyboard/keebdeck_basic_i2c/keebdeck_basic_i2c.c','keyboard/keebdeck_basic_i2c/keymaps/default/keymap.c','keyboard/keebdeck_basic_i2c/config.h','keyboard/keebdeck_basic_i2c/rules.mk','keyboard/keebdeck_basic_i2c/keyboard.json'],
}

def fail(message):
    raise ValueError(message)

def source_cell(cell):
    if cell in ('—','–','', '` `', '<em>Leerzeile</em>', '*Leerzeile*'):return ''
    if cell.startswith('<code>') and cell.endswith('</code>'):
        value=cell[6:-7]
    elif cell.startswith('`') and cell.endswith('`'):
        value=cell[1:-1]
    else:fail(f'Unbekanntes Quellzellenformat: {cell[:100]}')
    return html.unescape(value).replace('\xa0',' ')

def main():
    report={'scope':'Aktiver projektseitiger Anwendungscode laut docs/code-handbuch/README.md','hashNormalization':'CRLF -> LF','files':[]}
    for chapter,expected in EXPECTED.items():
        document=BOOK/chapter
        if not document.exists():fail(f'Kapitel fehlt: {chapter}')
        text=document.read_text(encoding='utf-8-sig')
        if len(re.findall(r'^```',text,re.M))%2:fail(f'Offener Codeblock: {chapter}')
        matches=list(re.finditer(r'^## Datei: (.+?)\s*$',text,re.M))
        found=[match[1].strip() for match in matches]
        if set(found)!=set(expected) or len(found)!=len(expected):fail(f'Dateiliste in {chapter}: {found}; erwartet {expected}')
        for index,match in enumerate(matches):
            path=match[1].strip()
            segment=text[match.end():matches[index+1].start() if index+1<len(matches) else len(text)]
            raw=(ROOT/path).read_bytes()
            digest=hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest()
            if digest not in segment:fail(f'Veralteter/fehlender SHA-256 (LF-normalisiert): {path}')
            lines=raw.decode('utf-8-sig').splitlines()
            rows=re.findall(r'^\|\s*(\d+)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*$',segment,re.M)
            numbers=[int(row[0]) for row in rows]
            if numbers!=list(range(1,len(lines)+1)):
                missing=sorted(set(range(1,len(lines)+1))-set(numbers))
                fail(f'Nummernlücke/Duplikat/Reihenfolge {path}: fehlt {missing[:30]}, Tabellenzeilen {len(numbers)}, Quelle {len(lines)}')
            for number,cell,explanation in rows:
                actual=source_cell(cell)
                original=lines[int(number)-1]
                if actual!=original and not (not actual.strip() and not original.strip()):
                    fail(f'Quelltextabweichung {chapter} / {path}:{number}: {actual!r} != {original!r}')
                if not explanation.strip():fail(f'Erklärung fehlt: {path}:{number}')
            report['files'].append({'path':path,'chapter':chapter,'lines':len(lines),'explained':len(rows),'sha256':digest})
    link_count=0
    for document in BOOK.glob('*.md'):
        for target in re.findall(r'(?<!!)\[[^\]\n]+\]\(([^)\n]+)\)',document.read_text(encoding='utf-8-sig')):
            target=target.strip('<>')
            if target.startswith(('https:','http:','mailto:','#')):continue
            target=unquote(target.split('#')[0])
            if target == 'ABDECKUNG.md' and not (document.parent/target).exists():
                continue  # Dieser Bericht wird nach erfolgreichem Quellenabgleich unten erstellt.
            if not (document.parent/target).exists():fail(f'Fehlender Link in {document.name}: {target}')
            link_count+=1
    report['totalLines']=sum(item['lines'] for item in report['files'])
    report['fileCount']=len(report['files'])
    report['localLinksChecked']=link_count
    (BOOK/'_build/coverage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    out=['# Abdeckungsnachweis des Code-Handbuchs\n','[Zum Handbuch](README.md)\n',
         f"Geprüft sind **{report['totalLines']} von {report['totalLines']} Originalzeilen in {report['fileCount']} Quelldateien**. Für jede Zeile existiert genau ein Tabellenplatz mit unverändert übernommenem Originalcode und nichtleerer Erklärung. Auch Leerzeilen und Klammern sind enthalten. Zusätzlich stimmen alle dokumentierten Quellhashes überein: SHA-256 (LF-normalisiert), also CRLF vor der Berechnung zu LF. So ergeben Windows-Checkout und frischer Clone denselben Nachweis.\n",
         '| Quelldatei | Kapitel | Zeilen | Erklärt | SHA-256 (LF-normalisiert) |','| --- | --- | ---: | ---: | --- |']
    for item in report['files']:
        out.append(f"| [{item['path']}](../../{item['path']}) | [{item['chapter'][:2]}]({item['chapter']}) | {item['lines']} | {item['explained']} | `{item['sha256']}` |")
    out+=['\n## Was die Prüfung belegt\n',
          'Der Prüfer kontrolliert Dateiliste, lückenlose Zeilennummern, Reihenfolge, unveränderte Codezellen, vorhandene Erklärungen, Hashes, geschlossene Markdown-Codeblöcke und erreichbare lokale Dateiverweise. Grafikdaten werden zusätzlich beim Erzeugen auf RLE-Laufgrenzen und die vollständige Ausgabegröße geprüft.\n',
          'Eine Nummernprüfung allein belegt keine fachlich gute Erklärung. Die Funktionsabläufe und Bewertungen wurden deshalb zusätzlich am Quellcode gegengelesen. Die UI-Referenz wurde nach der Aufteilung in Editor, Seitensteuerung und Renderer aktualisiert. Dieser Prüfer selbst verändert keine Firmware, startet keine Geräte oder Server und sendet keine Nachrichten. Software- und Gerätenachweise gehören zum jeweiligen Änderungsbericht; aus einer erfolgreichen Dokumentationsprüfung folgt kein Hardwaretest.\n',
          'Der maschinenlesbare Bericht liegt in [_build/coverage.json](_build/coverage.json). Neu prüfen mit der vorhandenen PlatformIO-Python-Umgebung:\n',
          '```powershell\n& "$env:USERPROFILE\\.platformio\\penv\\Scripts\\python.exe" `\n  .\\docs\\code-handbuch\\_build\\validate_handbook.py\n```\n',
          'Private Zugangswerte und fremde Bibliotheksquellen gehören nicht zur erklärten Dateiliste. Der genaue Umfang steht in der [Einleitung](README.md).\n']
    (BOOK/'ABDECKUNG.md').write_text('\n'.join(out),encoding='utf-8',newline='\n')
    print(json.dumps({key:report[key] for key in ('fileCount','totalLines','localLinksChecked')},ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except (ValueError,OSError) as error:
        print(f'FEHLER: {error}',file=sys.stderr)
        sys.exit(1)
