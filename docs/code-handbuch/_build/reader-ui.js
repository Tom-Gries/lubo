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
