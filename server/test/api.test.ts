import assert from 'node:assert/strict';
import {
  createCipheriv,
  createDecipheriv,
  randomBytes,
  randomUUID,
} from 'node:crypto';
import { test } from 'node:test';
import app, { createApp } from '../src/app.js';
import type { EncryptedMessage, MessageStore } from '../src/messages.js';
import { FakeMessageStore } from './fake-store.js';

const environment = {
  DEVICE_API_TOKEN: 'test-only-luisa-token-at-least-32-characters',
  PAPA_API_TOKEN: 'test-only-papa-token-at-least-32-characters',
  MONGODB_URI: 'mongodb://unused-in-tests:27017',
};
const headers = {
  luisa: {
    Authorization: `Bearer ${environment.DEVICE_API_TOKEN}`,
    'Content-Type': 'application/json',
  },
  papa: {
    Authorization: `Bearer ${environment.PAPA_API_TOKEN}`,
    'Content-Type': 'application/json',
  },
};

function packet(): EncryptedMessage {
  return {
    encryptionVersion: 1,
    clientMessageId: randomUUID(),
    keyId: 'test-key-v1',
    nonce: Buffer.alloc(12, 1).toString('base64'),
    ciphertext: Buffer.from([1, 2, 3]).toString('base64'),
    tag: Buffer.alloc(16, 2).toString('base64'),
  };
}

function setup(store: MessageStore = new FakeMessageStore()) {
  return createApp({ environment, store });
}

test('Der Vercel-Einstieg beantwortet HTTP-Anfragen', async () => {
  const response = await app.request('/');
  assert.equal(response.status, 404);
  assert.equal((await response.json()).error.code, 'NOT_FOUND');
});

test('Separate lokale HTML-Dateien erhalten CORS-Header und brauchen weiterhin einen Token', async () => {
  const app = setup();
  const preflight = await app.request('/api/v1/messages', {
    method: 'OPTIONS',
    headers: {
      Origin: 'null',
      'Access-Control-Request-Method': 'POST',
      'Access-Control-Request-Headers': 'authorization,content-type',
    },
  });
  assert.equal(preflight.status, 204);
  assert.equal(preflight.headers.get('Access-Control-Allow-Origin'), 'null');
  assert.equal(preflight.headers.get('Access-Control-Allow-Credentials'), null);
  assert.match(
    preflight.headers.get('Access-Control-Allow-Headers') ?? '',
    /Authorization/i,
  );
  assert.match(
    preflight.headers.get('Access-Control-Allow-Methods') ?? '',
    /POST/,
  );

  const denied = await app.request('/api/v1/messages', {
    headers: { Origin: 'null' },
  });
  assert.equal(denied.status, 401);
  assert.equal(denied.headers.get('Access-Control-Allow-Origin'), 'null');
  const allowed = await app.request('/api/v1/messages', {
    headers: { ...headers.luisa, Origin: 'null' },
  });
  assert.equal(allowed.status, 200);
  const otherOrigin = await app.request('/api/v1/messages', {
    headers: { Origin: 'https://unrelated.example' },
  });
  assert.notEqual(
    otherOrigin.headers.get('Access-Control-Allow-Origin'),
    'https://unrelated.example',
  );
  assert.notEqual(otherOrigin.headers.get('Access-Control-Allow-Origin'), '*');
});

test('Eine verschluesselte Nachricht bleibt nach Senden und Abrufen entschluesselbar', async () => {
  const app = setup();
  const text = 'Grüße, Luisa! Morgen früh gibt es Brötchen.';
  const key = randomBytes(32);
  const nonce = randomBytes(12);
  const clientMessageId = randomUUID();
  const keyId = 'test-key-v1';
  const cipher = createCipheriv('aes-256-gcm', key, nonce);
  cipher.setAAD(Buffer.from(JSON.stringify({ clientMessageId, keyId })));
  const encrypted: EncryptedMessage = {
    encryptionVersion: 1,
    clientMessageId,
    keyId,
    nonce: nonce.toString('base64'),
    ciphertext: Buffer.concat([
      cipher.update(text, 'utf8'),
      cipher.final(),
    ]).toString('base64'),
    tag: cipher.getAuthTag().toString('base64'),
  };
  const sent = await app.request('/api/v1/messages', {
    method: 'POST',
    headers: headers.papa,
    body: JSON.stringify(encrypted),
  });
  assert.equal(sent.status, 201);

  const received = await app.request('/api/v1/messages?after=0', {
    headers: headers.luisa,
  });
  assert.equal(received.status, 200);
  const { messages } = await received.json();
  const message = messages[0];
  const decipher = createDecipheriv(
    'aes-256-gcm',
    key,
    Buffer.from(message.nonce, 'base64'),
  );
  decipher.setAAD(
    Buffer.from(
      JSON.stringify({
        clientMessageId: message.clientMessageId,
        keyId: message.keyId,
      }),
    ),
  );
  decipher.setAuthTag(Buffer.from(message.tag, 'base64'));
  assert.equal(
    Buffer.concat([
      decipher.update(Buffer.from(message.ciphertext, 'base64')),
      decipher.final(),
    ]).toString('utf8'),
    text,
  );
});

test('Beide Tokens bestimmen den Absender und lesen denselben privaten Verlauf', async () => {
  const app = setup();
  for (const sender of ['luisa', 'papa'] as const) {
    const response = await app.request('/api/v1/messages', {
      method: 'POST',
      headers: headers[sender],
      body: JSON.stringify(packet()),
    });
    assert.equal(response.status, 201);
    const body = await response.json();
    assert.equal(body.message.senderId, sender);
    assert.ok(body.message.id);
    assert.ok(Number.isFinite(Date.parse(body.message.createdAt)));
  }
  for (const sender of ['luisa', 'papa'] as const) {
    const response = await app.request('/api/v1/messages?after=0', {
      headers: headers[sender],
    });
    assert.equal(response.status, 200);
    const body = await response.json();
    assert.equal(body.hasNewMessages, true);
    assert.deepEqual(
      body.messages.map((message: { senderId: string }) => message.senderId),
      ['luisa', 'papa'],
    );
    assert.equal(body.nextCursor, 2);
    assert.equal(body.hasMore, false);
    assert.equal(response.headers.get('Cache-Control'), 'no-store');
  }
});

test('Fehlende, falsche und fehlerhaft formatierte Tokens werden abgewiesen', async () => {
  const app = setup();
  for (const authorization of [
    '',
    'Bearer wrong',
    environment.DEVICE_API_TOKEN,
    `Basic ${environment.PAPA_API_TOKEN}`,
  ]) {
    for (const method of ['GET', 'POST']) {
      const response = await app.request('/api/v1/messages', {
        method,
        headers: { Authorization: authorization },
      });
      assert.equal(response.status, 401);
      assert.equal((await response.json()).error.code, 'UNAUTHORIZED');
    }
  }
});

test('Unvollstaendige oder doppelte Zugangskonfiguration bleibt geschlossen', async () => {
  const configurations = [
    {},
    { ...environment, PAPA_API_TOKEN: environment.DEVICE_API_TOKEN },
    { ...environment, DEVICE_API_TOKEN: 'short' },
    { ...environment, MONGODB_URI: '' },
  ];
  for (const config of configurations) {
    const response = await createApp({
      environment: config,
      store: new FakeMessageStore(),
    }).request('/api/v1/messages', { headers: headers.luisa });
    assert.equal(response.status, 503);
    assert.equal((await response.json()).error.code, 'SERVER_NOT_CONFIGURED');
  }
});

test('Ein leerer Abruf behaelt seinen Cursor bei und veraendert keine Nachrichten', async () => {
  const app = setup();
  const response = await app.request('/api/v1/messages?after=17', {
    headers: headers.papa,
  });
  assert.deepEqual(await response.json(), {
    hasNewMessages: false,
    messages: [],
    nextCursor: 17,
    hasMore: false,
  });
});

test('Pagination verwendet den letzten gelieferten Cursor und holt alle Seiten nach', async () => {
  const app = setup();
  for (let index = 0; index < 5; index++) {
    assert.equal(
      (
        await app.request('/api/v1/messages', {
          method: 'POST',
          headers: headers.luisa,
          body: JSON.stringify(packet()),
        })
      ).status,
      201,
    );
  }
  const seen: number[] = [];
  let cursor = 0;
  for (const expected of [
    { cursor: 2, more: true },
    { cursor: 4, more: true },
    { cursor: 5, more: false },
  ]) {
    const response = await app.request(
      `/api/v1/messages?after=${cursor}&limit=2`,
      { headers: headers.papa },
    );
    const body = await response.json();
    seen.push(
      ...body.messages.map((message: { sequence: number }) => message.sequence),
    );
    assert.equal(body.nextCursor, expected.cursor);
    assert.equal(body.hasMore, expected.more);
    cursor = body.nextCursor;
  }
  assert.deepEqual(seen, [1, 2, 3, 4, 5]);
  const empty = await app.request(`/api/v1/messages?after=${cursor}`, {
    headers: headers.papa,
  });
  assert.deepEqual(await empty.json(), {
    hasNewMessages: false,
    messages: [],
    nextCursor: 5,
    hasMore: false,
  });
});

test('Identische Wiederholungen sind idempotent; andere Pakete derselben Kennung kollidieren', async () => {
  const app = setup();
  const incoming = packet();
  const post = (body: unknown, sender: 'luisa' | 'papa' = 'luisa') =>
    app.request('/api/v1/messages', {
      method: 'POST',
      headers: headers[sender],
      body: JSON.stringify(body),
    });
  const first = await post(incoming);
  assert.equal(first.status, 201);
  const original = await first.json();
  const retry = await post(incoming);
  assert.equal(retry.status, 200);
  assert.deepEqual(await retry.json(), original);
  for (const changes of [
    { keyId: 'other-key' },
    { ciphertext: 'BAUG' },
    { nonce: Buffer.alloc(12, 3).toString('base64') },
    { tag: Buffer.alloc(16, 4).toString('base64') },
  ]) {
    const conflict = await post({ ...incoming, ...changes });
    assert.equal(conflict.status, 409);
    assert.equal((await conflict.json()).error.code, 'MESSAGE_CONFLICT');
  }
  assert.equal(
    (await post(incoming, 'papa')).status,
    201,
    'Jeder Teilnehmer hat einen eigenen Kennungsraum.',
  );
});

test('Neue Nachrichten nach einem Abruf erscheinen erst hinter dessen Cursor', async () => {
  const app = setup();
  const post = () =>
    app.request('/api/v1/messages', {
      method: 'POST',
      headers: headers.papa,
      body: JSON.stringify(packet()),
    });
  await post();
  const first = await (
    await app.request('/api/v1/messages', { headers: headers.luisa })
  ).json();
  await post();
  const next = await (
    await app.request(`/api/v1/messages?after=${first.nextCursor}`, {
      headers: headers.luisa,
    })
  ).json();
  assert.deepEqual(
    next.messages.map((message: { sequence: number }) => message.sequence),
    [2],
  );
});

test('Klartext, Geheimschluessel, Absenderangaben und ungueltige Pakete sind unzulaessig', async () => {
  const app = setup();
  const valid = packet();
  const invalid = [
    { text: 'Hallo Luisa' },
    { ...valid, text: 'Hallo' },
    { ...valid, key: 'secret' },
    { ...valid, senderId: 'papa' },
    { ...valid, encryptionVersion: 2 },
    { ...valid, clientMessageId: 'not-a-uuid' },
    { ...valid, clientMessageId: 'CE3DBCE0-845E-4D4B-B6AC-6DAF63C0530D' },
    { ...valid, keyId: '' },
    { ...valid, nonce: Buffer.alloc(11).toString('base64') },
    { ...valid, nonce: `${valid.nonce}\n` },
    { ...valid, tag: Buffer.alloc(15).toString('base64') },
    { ...valid, tag: valid.tag.replace(/=+$/, '') },
    { ...valid, ciphertext: '' },
    { ...valid, ciphertext: 'AB==' },
    { ...valid, ciphertext: Buffer.alloc(4097).toString('base64') },
  ];
  for (const incoming of invalid) {
    const response = await app.request('/api/v1/messages', {
      method: 'POST',
      headers: headers.luisa,
      body: JSON.stringify(incoming),
    });
    assert.equal(response.status, 400);
  }
  const stored = await (
    await app.request('/api/v1/messages', { headers: headers.papa })
  ).json();
  assert.deepEqual(stored.messages, []);
});

test('JSON- und Groessengrenzen werden vor dem Speichern geprueft', async () => {
  const app = setup();
  const malformed = await app.request('/api/v1/messages', {
    method: 'POST',
    headers: headers.luisa,
    body: '{broken',
  });
  assert.equal(malformed.status, 400);
  const oversized = await app.request('/api/v1/messages', {
    method: 'POST',
    headers: headers.luisa,
    body: 'x'.repeat(8193),
  });
  assert.equal(oversized.status, 413);
  const text = await app.request('/api/v1/messages', {
    method: 'POST',
    headers: { ...headers.luisa, 'Content-Type': 'text/plain' },
    body: JSON.stringify(packet()),
  });
  assert.equal(text.status, 400);
});

test('Cursor und Seitengroesse akzeptieren nur eindeutige begrenzte Ganzzahlen', async () => {
  const app = setup();
  for (const query of [
    'after=-1',
    'after=1.5',
    'after=1e3',
    'after=9007199254740992',
    'limit=0',
    'limit=51',
    'limit=abc',
    'after=1&after=2',
    'senderId=papa',
  ]) {
    const response = await app.request(`/api/v1/messages?${query}`, {
      headers: headers.luisa,
    });
    assert.equal(response.status, 400, query);
  }
});

test('Datenbankfehler werden als begrenzte JSON-Fehler ohne interne Daten ausgegeben', async () => {
  const store: MessageStore = {
    append: async () => {
      throw new Error('mongodb://secret-user:secret-password@private-host');
    },
    listAfter: async () => {
      throw new Error('sensitive database error');
    },
  };
  const app = setup(store);
  for (const method of ['GET', 'POST']) {
    const response = await app.request('/api/v1/messages', {
      method,
      headers: headers.luisa,
      ...(method === 'POST' ? { body: JSON.stringify(packet()) } : {}),
    });
    assert.equal(response.status, 503);
    const body = await response.text();
    assert.equal(body.includes('secret'), false);
    assert.equal(JSON.parse(body).error.code, 'STORAGE_UNAVAILABLE');
  }
});

test('Alte Layout-/Health-Routen und unbekannte Pfade existieren nicht mehr', async () => {
  for (const path of ['/api/v1/layout', '/api/v1/health', '/unknown']) {
    const response = await setup().request(path);
    assert.equal(response.status, 404);
    assert.equal((await response.json()).error.code, 'NOT_FOUND');
  }
});
