"""Build the self-contained, offline LuBo handbook reader from chapter tables.

No third-party packages, network requests or private configuration are used.
Run with --require-all after chapters 01 through 07 have all been written.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
BOOK = ROOT / "docs/code-handbuch"
OUTPUT = BOOK / "LESEN.html"
FILE_HEADING = re.compile(r"^## Datei:\s*(.*?)\s*$")
ROW = re.compile(r"^\|\s*(\d+)(?:\s*[–-]\s*(\d+))?\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*$")


def plain_inline(value: str) -> str:
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.I)
    value = re.sub(r"</?(?:code|strong|em)>", "", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
    return html.unescape(value).replace("`", "").replace("**", "").replace(r"\|", "|")


def source_code(value: str) -> str:
    if value in ('—', '–', '<em>Leerzeile</em>', '*Leerzeile*'):
        return ''
    match = re.fullmatch(r"<code>(.*)</code>", value)
    if match:
        value = match.group(1)
    elif value.startswith("`") and value.endswith("`"):
        value = value[1:-1]
    return html.unescape(value).replace(r"\|", "|")


def read_chapters(require_all: bool) -> dict:
    files = []
    chapters = []
    missing = []
    for number in range(1, 8):
        candidates = sorted(BOOK.glob(f"{number:02d}-*.md"))
        if not candidates:
            missing.append(number)
            continue
        if len(candidates) != 1:
            raise ValueError(f"Mehrdeutige Kapitelnummer {number}: {candidates}")
        chapter = candidates[0]
        lines = chapter.read_text(encoding="utf-8-sig").splitlines()
        title = next((line[2:] for line in lines if line.startswith("# ")), chapter.stem)
        chapters.append({"number": number, "name": chapter.name, "title": title})
        current = None
        section = ""
        for line in lines:
            heading = FILE_HEADING.match(line)
            if heading:
                path = heading.group(1).strip("`")
                source = (ROOT / path).resolve()
                if not source.is_relative_to(ROOT) or not source.is_file():
                    raise ValueError(f"Unbekannte oder nicht lokale Quelle: {path}")
                if source.name in (".env", "chat_api_local.h", "chat-api.json"):
                    raise ValueError(f"Private Quelle darf nicht im Leser erscheinen: {path}")
                raw = source.read_bytes()
                current = {
                    "path": path,
                    "chapter": chapter.name,
                    "chapterTitle": title,
                    "hash": hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest(),
                    "sourceLines": len(raw.decode("utf-8-sig").splitlines()),
                    "rows": [],
                }
                files.append(current)
                section = ""
                continue
            if current is None:
                continue
            if line.startswith("### ") or line.startswith("#### "):
                section = plain_inline(line.lstrip("# "))
            row = ROW.match(line)
            if not row:
                continue
            start = int(row.group(1))
            end = int(row.group(2) or start)
            if start < 1 or end < start or end > current["sourceLines"]:
                raise ValueError(f"Ungültiger Zeilenbereich {current['path']}:{start}–{end}")
            code = source_code(row.group(3))
            if not code.strip():
                code = ""
            current["rows"].append([start, end, code, plain_inline(row.group(4)), section])
    if require_all and missing:
        raise ValueError("Noch fehlende Kapitel: " + ", ".join(map(str, missing)))
    if not files:
        raise ValueError("Keine Quelldateitabellen gefunden.")
    names = [entry["path"] for entry in files]
    if len(set(names)) != len(names):
        raise ValueError("Eine Quelldatei wurde in mehreren Kapiteln gefunden.")
    for entry in files:
        expected = 1
        for start, end, *_ in entry["rows"]:
            if start != expected:
                raise ValueError(f"Nicht lückenlos: {entry['path']} erwartet {expected}, erhielt {start}")
            expected = end + 1
        if expected != entry["sourceLines"] + 1:
            raise ValueError(f"Unvollständig: {entry['path']} bis {expected-1} von {entry['sourceLines']}")
    return {"files": files, "chapters": chapters, "missingChapters": missing}


PAGE = r'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>LuBo – Code lesen</title>
<style>
:root{color-scheme:light dark;--bg:#f4f6f7;--panel:#fff;--ink:#17292e;--muted:#52656b;--line:#d6dfe2;--accent:#086b70;--focus:#df9100;--code:#f1f5f5;--selected:#fff0bd;--soft:#e6f3f1;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.55}
@media(prefers-color-scheme:dark){:root{--bg:#10191d;--panel:#19252a;--ink:#e7f0f2;--muted:#afc2c8;--line:#354b55;--accent:#83d6ce;--focus:#efba47;--code:#132025;--selected:#50421a;--soft:#1d393a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink)}a{color:var(--accent);text-underline-offset:.18em}button,input,select{font:inherit}button,input,select{border:1px solid var(--line);border-radius:.5rem;padding:.5rem .65rem;background:var(--panel);color:var(--ink)}input,select{min-height:2.8rem;max-width:100%}button{cursor:pointer;min-height:2.5rem}button:hover:not(:disabled){background:var(--soft)}button:disabled{opacity:.42;cursor:default}:focus-visible{outline:3px solid var(--focus);outline-offset:3px}.shell{max-width:1680px;margin:auto;padding:1.5rem clamp(1rem,3vw,2.5rem) 3rem}header{margin-bottom:1.2rem}h1{font-size:clamp(1.7rem,3vw,2.4rem);line-height:1.15;margin:.3rem 0 .65rem;letter-spacing:-.03em}.eyebrow{color:var(--accent);font-weight:650;font-size:.85rem;letter-spacing:.08em;text-transform:uppercase}.intro{max-width:83ch;margin:.5rem 0;color:var(--muted)}nav{display:flex;flex-wrap:wrap;gap:.45rem 1.1rem;margin:.9rem 0}nav a{font-size:.92rem}.controls{padding:1rem;background:var(--panel);border:1px solid var(--line);border-radius:.9rem;display:grid;grid-template-columns:minmax(260px,1.3fr) minmax(230px,1fr) auto;gap:.8rem 1rem;align-items:end}.field{display:flex;flex-direction:column;gap:.3rem;min-width:0}.field label,.field-label{font-size:.86rem;font-weight:650}.file-field{grid-column:1/2}.search-field{grid-column:2/3}.search-row{display:flex;gap:.4rem}.search-row input{width:100%;min-width:0}.scope-field{grid-column:3/4}.secondary{display:flex;flex-wrap:wrap;gap:.8rem 1.5rem;grid-column:1/-1;align-items:center;padding-top:.45rem;border-top:1px solid var(--line)}.check{display:flex;gap:.5rem;align-items:center;font-size:.92rem}.check input{min-height:0;width:1.1rem;height:1.1rem}.jump{display:flex;gap:.45rem;align-items:center;flex-wrap:wrap}.jump label{font-size:.9rem}.jump input{width:6.5rem;min-height:2.5rem}.size{display:flex;align-items:center;gap:.5rem;margin-left:auto;font-size:.9rem}.size select{min-height:2.5rem}.sourcebar{margin:1rem 0 .6rem;display:flex;flex-wrap:wrap;align-items:baseline;gap:.4rem 1.1rem}.sourcebar strong{font-family:ui-monospace,"Cascadia Code",Consolas,monospace;font-size:1.03rem;overflow-wrap:anywhere}.sourcebar a{font-size:.9rem}.status{color:var(--muted);font-size:.91rem;min-height:1.5rem;margin:.6rem 0}.notice{border-left:3px solid var(--focus);padding:.5rem .8rem;background:var(--panel)}.pager{display:flex;flex-wrap:wrap;align-items:center;gap:.45rem;margin:.8rem 0}.page-label{padding:0 .6rem;color:var(--muted);font-size:.92rem}.table-wrap{border:1px solid var(--line);border-radius:.8rem;background:var(--panel);overflow:hidden}table{width:100%;border-collapse:collapse;table-layout:fixed}col.number{width:5.1rem}col.code{width:49%}thead{background:var(--soft);text-align:left}th{padding:.75rem .9rem;font-size:.87rem;font-weight:700}td{vertical-align:top;padding:.65rem .9rem;border-top:1px solid var(--line)}td.number{text-align:right;font-size:.82rem;padding:.65rem .45rem}td.number button{padding:.15rem .4rem;min-height:1.8rem;font-family:ui-monospace,"Cascadia Code",Consolas,monospace;color:var(--accent);border:0;background:transparent}td.code{background:var(--code);border-left:1px solid var(--line);border-right:1px solid var(--line)}td.code code{font-family:ui-monospace,"Cascadia Code",Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;tab-size:2;font-size:.85rem;line-height:1.65}td.explanation{font-size:.92rem;overflow-wrap:anywhere;white-space:pre-wrap}.section-label{display:block;color:var(--muted);font-size:.74rem;line-height:1.35;margin-bottom:.3rem}.blank{color:var(--muted);font-style:italic;font-size:.8rem}.selected td{background:var(--selected)}.empty{text-align:center;padding:2rem;color:var(--muted)}details{font-size:.88rem;color:var(--muted);margin:1.1rem 0}summary{cursor:pointer;color:var(--accent)}.hash{font-family:ui-monospace,Consolas,monospace;overflow-wrap:anywhere}.footnote{font-size:.85rem;color:var(--muted);margin-top:1rem;max-width:100ch}.sr-only{position:absolute;width:1px;height:1px;padding:0;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}[hidden]{display:none!important}
@media(max-width:980px){.controls{grid-template-columns:1fr 1fr}.file-field{grid-column:1/-1}.search-field{grid-column:1/2}.scope-field{grid-column:2/3}.size{margin-left:0}col.code{width:47%}}
@media(max-width:680px){.shell{padding:1rem .75rem 2rem}.controls{grid-template-columns:1fr;padding:.8rem}.search-field,.scope-field{grid-column:1/-1}.secondary{gap:.8rem}.table-wrap{border-radius:.6rem}table,tbody,tr,td{display:block;width:100%}thead,colgroup{display:none}tr{border-top:1px solid var(--line)}tr:first-child{border-top:0}td{border-top:0;padding:.6rem .8rem}td.number{text-align:left;padding:.3rem .6rem;font-weight:650}td.code{border:0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}td.explanation::before{content:"Erklärung";display:block;font-size:.74rem;font-weight:700;color:var(--muted);margin-bottom:.2rem}.page-label{padding:0 .2rem;font-size:.83rem}}
@media print{.controls,.pager,nav,.footnote,details{display:none}.shell{max-width:none;padding:0}body{background:white;color:black}.table-wrap{border:0}th,td{border-color:#bbb}.sourcebar{margin-top:0}}
</style>
</head>
<body>
<div class="shell">
<header>
<div class="eyebrow">LuBo · Code-Handbuch</div>
<h1>Code lesen, Zeile für Zeile</h1>
<p class="intro">Wähle eine Quelldatei. Links steht der Originalcode, rechts seine Erklärung. Suche nach einer Funktion oder springe direkt zu einer Originalzeile. Dieser Leser funktioniert vollständig offline.</p>
<nav aria-label="Handbuch"><a href="BUCH.md">Das Codebuch lesen</a><a href="README.md">Überblick, Stärken und nächste Schritte</a><a href="ABDECKUNG.md">Abdeckung und Quellenprüfung</a><a href="../TUTORIAL-LUBO-API.md">Einführungstutorial</a></nav>
<nav id="chapter-links" aria-label="Kapitel"></nav>
</header>
<section class="controls" aria-label="Code auswählen und durchsuchen">
<div class="field file-field"><label for="file">Quelldatei</label><select id="file"></select></div>
<div class="field search-field"><label for="search">Suchen</label><div class="search-row"><input id="search" type="search" placeholder="z. B. sendPending oder Cursor" autocomplete="off" spellcheck="false"><button id="clear-search" type="button" title="Suche leeren" aria-label="Suche leeren">×</button></div></div>
<div class="field scope-field"><label for="scope">Suchbereich</label><select id="scope"><option value="both">Code und Erklärung</option><option value="code">Nur Code</option><option value="explanation">Nur Erklärung</option></select></div>
<div class="secondary">
<label class="check"><input id="all-files" type="checkbox">In allen Dateien suchen</label>
<form class="jump" id="jump-form"><label for="line">Originalzeile</label><input id="line" type="number" min="1" step="1" inputmode="numeric" placeholder="z. B. 722"><button type="submit">Anspringen</button></form>
<label class="size" for="page-size">Zeilen je Seite<select id="page-size"><option value="100">100</option><option value="120" selected>120</option><option value="150">150</option></select></label>
</div>
</section>
<p id="notice" class="notice" hidden></p>
<div class="sourcebar"><strong id="source-name"></strong><a id="source-link" href="#">Originalquelle</a><a id="chapter-link" href="#">Kapitel mit Einordnung</a></div>
<p id="status" class="status" role="status" aria-live="polite"></p>
<div class="pager" aria-label="Seitennavigation oben"><button data-page="first" type="button" aria-label="Erste Seite">« Erste</button><button data-page="previous" type="button">‹ Zurück</button><span class="page-label"></span><button data-page="next" type="button">Weiter ›</button><button data-page="last" type="button" aria-label="Letzte Seite">Letzte »</button></div>
<div class="table-wrap"><table aria-label="Originalzeilen und Erklärungen"><colgroup><col class="number"><col class="code"><col></colgroup><thead><tr><th scope="col">Zeile</th><th scope="col">Originalcode</th><th scope="col">Erklärung</th></tr></thead><tbody id="rows"></tbody></table></div>
<div class="pager" aria-label="Seitennavigation unten"><button data-page="first" type="button" aria-label="Erste Seite">« Erste</button><button data-page="previous" type="button">‹ Zurück</button><span class="page-label"></span><button data-page="next" type="button">Weiter ›</button><button data-page="last" type="button" aria-label="Letzte Seite">Letzte »</button></div>
<details><summary>Quellstand und Nachweis</summary><p id="provenance"></p><p>SHA-256 (LF-normalisiert) der ausgewählten Originaldatei: <span id="hash" class="hash"></span></p><p>Die Erläuterungen stammen aus den verlinkten Markdown-Kapiteln. Der HTML-Leser bildet deren Zeilentabellen ab; allgemeine Bewertungen und Weiterentwicklung stehen im Überblick und in den Kapiteln. Eine spätere Quelländerung aktualisiert diesen gespeicherten Leser nicht automatisch.</p></details>
<p class="footnote">Die Suche findet Text innerhalb einer Originalzeile oder ihrer Erklärung; mehrere Wörter werden als gemeinsame Zeichenfolge gesucht. Ein Zeilensprung bezieht sich auf die ausgewählte Quelldatei und hebt eine aktive Suche auf. Ein Klick auf eine Zeilennummer setzt einen lokalen Direktlink. Es werden höchstens 150 Tabellenzeilen gleichzeitig aufgebaut. Die Taste / setzt den Fokus in die Suche.</p>
<noscript><p class="notice">Für Dateiauswahl und Suche bitte JavaScript zulassen oder die oben verlinkten Markdown-Kapitel öffnen. Es werden keine externen Skripte geladen.</p></noscript>
</div>
<script id="reader-data" type="application/json">__READER_DATA__</script>
<script>
'use strict';
const book = JSON.parse(document.getElementById('reader-data').textContent);
const files = book.files;
const $ = id => document.getElementById(id);
const fileSelect = $('file');
const search = $('search');
const scope = $('scope');
const allFiles = $('all-files');
const pageSizeSelect = $('page-size');
const tbody = $('rows');
let fileIndex = Math.max(0, files.findIndex(file => file.path === 'src/main.cpp'));
let filtered = [];
let page = 0;
let highlighted = 0;
let debounce;

const normalize = value => value.normalize('NFKC').toLocaleLowerCase('de');
const pageSize = () => Number(pageSizeSelect.value);
const totalPages = () => Math.max(1, Math.ceil(filtered.length / pageSize()));
const sourceHref = path => '../../' + path.split('/').map(encodeURIComponent).join('/');

function initializeOptions() {
  for (const chapter of book.chapters) {
    const group = document.createElement('optgroup');
    group.label = chapter.title;
    files.forEach((file, index) => {
      if (file.chapter !== chapter.name) return;
      const option = document.createElement('option');
      option.value = String(index);
      option.textContent = file.path + ' · ' + file.sourceLines + ' Zeilen';
      group.append(option);
    });
    fileSelect.append(group);
    const link = document.createElement('a');
    link.href = chapter.name;
    link.textContent = chapter.title.replace(/^0/, '');
    $('chapter-links').append(link);
  }
  fileSelect.value = String(fileIndex);
  if (book.missingChapters.length) {
    $('notice').textContent = 'Dieser Zwischenstand enthält noch nicht die Kapitel ' + book.missingChapters.join(', ') + '. Nach deren Erstellung den Leser neu erzeugen.';
    $('notice').hidden = false;
  }
}

function refilter(resetPage = true) {
  if (resetPage) page = 0;
  const query = normalize(search.value.trim());
  const indices = allFiles.checked ? files.map((_, index) => index) : [fileIndex];
  filtered = [];
  for (const index of indices) {
    for (const row of files[index].rows) {
      const codeMatches = scope.value !== 'explanation' && normalize(row[2]).includes(query);
      const explanationMatches = scope.value !== 'code' && normalize(row[3]).includes(query);
      if (!query || codeMatches || explanationMatches) filtered.push({fileIndex: index, row});
    }
  }
  page = Math.min(page, totalPages() - 1);
  render();
}

function updateSource() {
  const file = files[fileIndex];
  $('source-name').textContent = allFiles.checked ? 'Alle Quelldateien' : file.path;
  $('source-link').href = sourceHref(file.path);
  $('source-link').textContent = allFiles.checked ? 'Ausgewählte Originalquelle' : 'Originalquelle';
  $('chapter-link').href = file.chapter;
  $('chapter-link').textContent = allFiles.checked ? 'Kapitel der ausgewählten Datei' : 'Kapitel mit Einordnung';
  $('line').max = String(file.sourceLines);
  $('line').title = file.path + ': Originalzeile 1 bis ' + file.sourceLines;
  $('provenance').textContent = files.length + ' Quelldateien mit ' + files.reduce((sum, item) => sum + item.sourceLines, 0).toLocaleString('de-DE') + ' Originalzeilen. Ausgewählt: ' + file.path + ', Zeilen 1–' + file.sourceLines + '.';
  $('hash').textContent = file.hash;
}

function render() {
  updateSource();
  const first = page * pageSize();
  const visible = filtered.slice(first, first + pageSize());
  const fragment = document.createDocumentFragment();
  for (const item of visible) {
    const [start, end, code, explanation, section] = item.row;
    const file = files[item.fileIndex];
    const tr = document.createElement('tr');
    const selected = highlighted >= start && highlighted <= end && item.fileIndex === fileIndex;
    if (selected) tr.className = 'selected';
    tr.id = 'original-' + item.fileIndex + '-' + start;
    const number = document.createElement('td');
    number.className = 'number';
    const lineButton = document.createElement('button');
    lineButton.type = 'button';
    lineButton.textContent = start === end ? String(start) : start + '–' + end;
    lineButton.title = file.path + ', Originalzeile ' + lineButton.textContent + ' als Direktlink';
    lineButton.setAttribute('aria-label', lineButton.title);
    lineButton.addEventListener('click', () => jumpTo(start, item.fileIndex));
    number.append(lineButton);
    const codeCell = document.createElement('td');
    codeCell.className = 'code';
    if (allFiles.checked) {
      const label = document.createElement('span');
      label.className = 'section-label';
      label.textContent = file.path;
      codeCell.append(label);
    }
    const codeNode = document.createElement('code');
    if (code.length) codeNode.textContent = code;
    else {
      codeNode.textContent = 'Leerzeile';
      codeNode.className = 'blank';
    }
    codeCell.append(codeNode);
    const noteCell = document.createElement('td');
    noteCell.className = 'explanation';
    if (section) {
      const label = document.createElement('span');
      label.className = 'section-label';
      label.textContent = section;
      noteCell.append(label);
    }
    noteCell.append(document.createTextNode(explanation));
    tr.append(number, codeCell, noteCell);
    fragment.append(tr);
  }
  if (!visible.length) {
    const tr = document.createElement('tr');
    const td = document.createElement('td');
    td.colSpan = 3;
    td.className = 'empty';
    td.textContent = 'Keine passenden Zeilen. Suche ändern oder leeren.';
    tr.append(td);
    fragment.append(tr);
  }
  tbody.replaceChildren(fragment);
  const pages = totalPages();
  document.querySelectorAll('.page-label').forEach(label => {
    label.textContent = 'Seite ' + (page + 1) + ' von ' + pages;
  });
  document.querySelectorAll('[data-page]').forEach(button => {
    const action = button.dataset.page;
    button.disabled = !filtered.length || (['first', 'previous'].includes(action) ? page === 0 : page === pages - 1);
  });
  const count = filtered.length.toLocaleString('de-DE');
  $('status').textContent = filtered.length ? count + (search.value.trim() ? ' Treffer' : ' Tabellenzeilen') + ' · angezeigt ' + (first + 1) + '–' + (first + visible.length) + (allFiles.checked ? ' in allen Dateien.' : ' in dieser Datei.') : 'Keine Treffer.';
}

function setDirectLink(line) {
  const params = new URLSearchParams({datei: files[fileIndex].path, zeile: String(line)});
  // Hash navigation also works for a locally opened file; no request is sent.
  history.replaceState(null, '', '#' + params.toString());
}

function jumpTo(line, index = fileIndex, updateLink = true) {
  const file = files[index];
  if (!Number.isSafeInteger(line) || line < 1 || line > file.sourceLines) {
    $('status').textContent = 'Bitte eine Originalzeile von 1 bis ' + file.sourceLines + ' für ' + file.path + ' eingeben.';
    return;
  }
  clearTimeout(debounce);
  fileIndex = index;
  fileSelect.value = String(index);
  search.value = '';
  allFiles.checked = false;
  highlighted = line;
  $('line').value = String(line);
  refilter();
  const position = filtered.findIndex(item => item.row[0] <= line && item.row[1] >= line);
  if (position < 0) return;
  page = Math.floor(position / pageSize());
  render();
  if (updateLink) setDirectLink(line);
  requestAnimationFrame(() => {
    const row = filtered[position].row;
    document.getElementById('original-' + fileIndex + '-' + row[0])?.scrollIntoView({block: 'center'});
  });
}

function loadDirectLink() {
  const params = new URLSearchParams(location.hash.slice(1));
  const path = params.get('datei');
  const index = files.findIndex(file => file.path === path);
  const line = Number(params.get('zeile'));
  if (index >= 0 && Number.isSafeInteger(line) && line >= 1 && line <= files[index].sourceLines) {
    jumpTo(line, index, false);
    return true;
  }
  return false;
}

fileSelect.addEventListener('change', () => {
  fileIndex = Number(fileSelect.value);
  highlighted = 0;
  $('line').value = '';
  refilter();
});
search.addEventListener('input', () => {
  clearTimeout(debounce);
  highlighted = 0;
  debounce = setTimeout(() => refilter(), 90);
});
$('clear-search').addEventListener('click', () => {
  clearTimeout(debounce);
  search.value = '';
  highlighted = 0;
  refilter();
  search.focus();
});
scope.addEventListener('change', () => refilter());
allFiles.addEventListener('change', () => refilter());
pageSizeSelect.addEventListener('change', () => refilter());
$('jump-form').addEventListener('submit', event => {
  event.preventDefault();
  jumpTo(Number($('line').value));
});
document.querySelectorAll('[data-page]').forEach(button => {
  button.addEventListener('click', () => {
    const action = button.dataset.page;
    if (action === 'first') page = 0;
    else if (action === 'previous') page = Math.max(0, page - 1);
    else if (action === 'next') page = Math.min(totalPages() - 1, page + 1);
    else if (action === 'last') page = totalPages() - 1;
    render();
  });
});
document.addEventListener('keydown', event => {
  if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !['INPUT', 'SELECT', 'TEXTAREA'].includes(document.activeElement.tagName)) {
    event.preventDefault();
    search.focus();
  }
});
window.addEventListener('hashchange', loadDirectLink);
initializeOptions();
if (!loadDirectLink()) refilter();
</script>
</body>
</html>
'''


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-all", action="store_true", help="Require chapters 01 through 07.")
    args = parser.parse_args()
    data = read_chapters(args.require_all)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # Prevent any quoted code (including literal closing script tags) from
    # terminating the JSON element. Runtime inserts source text via textContent.
    payload = payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    payload = payload.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    OUTPUT.write_text(PAGE.replace("__READER_DATA__", payload), encoding="utf-8")
    script = PAGE.split("<script>\n", 1)[1].split("</script>", 1)[0]
    (BOOK / "_build/reader-ui.js").write_text(script, encoding="utf-8")
    count = sum(len(file["rows"]) for file in data["files"])
    print(f"{OUTPUT.name}: {len(data['chapters'])} Kapitel, {len(data['files'])} Dateien, {count} Tabellenzeilen, {OUTPUT.stat().st_size} Bytes.")
    if data["missingChapters"]:
        print("Noch fehlende Kapitel: " + ", ".join(map(str, data["missingChapters"])))


if __name__ == "__main__":
    main()
