import {
  decryptMessage,
  encryptMessage,
  generateKey,
  importKey,
} from './crypto.js';

const connection = document.querySelector('#connection');
const tokenInput = document.querySelector('#token');
const keyInput = document.querySelector('#key');
const compose = document.querySelector('#compose');
const messageInput = document.querySelector('#message');
const messages = document.querySelector('#messages');
const status = document.querySelector('#status');
const refresh = document.querySelector('#refresh');
const send = document.querySelector('#send');
let key;
let token = '';
let cursor = 0;
let connected = false;
let working = false;
let pending;
const shown = new Set();

function inform(text, error = false) {
  status.textContent = text;
  status.classList.toggle('error', error);
}

async function perform(action) {
  if (working) return;
  working = true;
  const controls = document.querySelectorAll('input, textarea, button');
  for (const control of controls) control.disabled = true;
  try {
    await action();
  } catch (error) {
    inform(
      error.name === 'TimeoutError'
        ? 'Die Anfrage dauert zu lange. Bitte erneut versuchen.'
        : error.message,
      true,
    );
  } finally {
    working = false;
    for (const control of controls) control.disabled = false;
    refresh.disabled = send.disabled = messageInput.disabled = !connected;
  }
}

async function request(query = '', packet) {
  const response = await fetch(`/api/v1/messages${query}`, {
    method: packet ? 'POST' : 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
      ...(packet ? { 'Content-Type': 'application/json' } : {}),
    },
    ...(packet ? { body: JSON.stringify(packet) } : {}),
    cache: 'no-store',
    credentials: 'omit',
    signal: AbortSignal.timeout(15000),
  });
  let body;
  try {
    body = await response.json();
  } catch {
    throw new Error(
      `Die API antwortet nicht mit JSON (HTTP ${response.status}).`,
    );
  }
  if (!response.ok)
    throw new Error(
      `${body.error?.message || 'Anfrage fehlgeschlagen.'} (HTTP ${response.status})`,
    );
  return body;
}

async function append(message) {
  if (shown.has(message.id)) return;
  let text;
  try {
    text = await decryptMessage(message, key);
  } catch {
    text =
      'Diese Nachricht lässt sich mit diesem Schlüssel nicht entschlüsseln.';
  }
  const item = document.createElement('li');
  item.className = message.senderId === 'papa' ? 'bubble papa' : 'bubble';
  const content = document.createElement('p');
  content.textContent = text;
  const meta = document.createElement('small');
  meta.textContent = `${message.senderId === 'papa' ? 'Papa' : 'Luisa'} · ${new Date(message.createdAt).toLocaleString('de-DE', { dateStyle: 'short', timeStyle: 'short' })}`;
  item.append(content, meta);
  messages.querySelector('.empty')?.remove();
  messages.append(item);
  shown.add(message.id);
}

async function load() {
  let count = 0;
  let more;
  do {
    const body = await request(`?after=${cursor}&limit=50`);
    if (
      !Array.isArray(body.messages) ||
      !Number.isSafeInteger(body.nextCursor) ||
      body.nextCursor < cursor ||
      (body.hasMore && body.nextCursor === cursor)
    ) {
      throw new Error(
        'Die API hat einen ungültigen Nachrichtenverlauf geliefert.',
      );
    }
    for (const message of body.messages) await append(message);
    count += body.messages.length;
    cursor = body.nextCursor;
    more = body.hasMore;
  } while (more);
  if (shown.size === 0)
    messages.replaceChildren(
      Object.assign(document.createElement('li'), {
        className: 'empty',
        textContent: 'Noch keine Nachrichten. Schreib die erste.',
      }),
    );
  if (count > 0) messages.scrollTop = messages.scrollHeight;
  return count;
}

connection.addEventListener('submit', (event) => {
  event.preventDefault();
  perform(async () => {
    if (!crypto.subtle)
      throw new Error('Bitte die Seite über HTTPS oder localhost öffnen.');
    const candidate = tokenInput.value.trim();
    if (!/^[A-Za-z0-9_-]{32,256}$/.test(candidate))
      throw new Error('Bitte den vollständigen API-Token eingeben.');
    connected = false;
    key = await importKey(keyInput.value.trim());
    token = candidate;
    cursor = 0;
    pending = undefined;
    shown.clear();
    messages.replaceChildren();
    inform('Nachrichten werden geladen …');
    const count = await load();
    connected = true;
    connection.closest('details').open = false;
    inform(`Verbunden. ${count} Nachrichten geladen.`);
  });
});

connection.addEventListener('input', () => {
  connected = false;
  key = undefined;
  token = '';
  pending = undefined;
  refresh.disabled = send.disabled = messageInput.disabled = true;
  inform('Zugang geändert. Bitte erneut verbinden.');
});

document.querySelector('#generate').addEventListener('click', () => {
  keyInput.value = generateKey();
  keyInput.dispatchEvent(new Event('input', { bubbles: true }));
  inform(
    'Schlüssel erzeugt. Kopiere ihn für den zweiten Tab und bewahre ihn auf.',
  );
});

document.querySelector('#copy').addEventListener('click', () =>
  perform(async () => {
    if (!/^[a-fA-F0-9]{64}$/.test(keyInput.value))
      throw new Error(
        'Bitte zuerst einen gültigen Schlüssel eingeben oder erzeugen.',
      );
    await navigator.clipboard.writeText(keyInput.value);
    inform('Nachrichtenschlüssel kopiert.');
  }),
);

refresh.addEventListener('click', () =>
  perform(async () => {
    const count = await load();
    inform(
      count ? `${count} neue Nachrichten geladen.` : 'Keine neuen Nachrichten.',
    );
  }),
);

compose.addEventListener('submit', (event) => {
  event.preventDefault();
  perform(async () => {
    const text = messageInput.value.trim();
    // Bei einem unklaren Sendeergebnis wird dasselbe Paket erneut verwendet.
    if (!pending || pending.text !== text)
      pending = { text, packet: await encryptMessage(text, key) };
    inform('Nachricht wird gesendet …');
    await request('', pending.packet);
    pending = undefined;
    messageInput.value = '';
    try {
      await load();
      inform('Nachricht gesendet und Verlauf aktualisiert.');
    } catch (error) {
      inform(
        `Nachricht gesendet. Abruf fehlgeschlagen: ${error.message}`,
        true,
      );
    }
  });
});

if (location.protocol === 'file:') {
  inform(
    'Bitte diese Seite über die Vercel-Adresse oder den lokalen Webserver öffnen.',
    true,
  );
}
