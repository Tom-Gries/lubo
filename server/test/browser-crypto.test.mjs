import assert from 'node:assert/strict';
import { createCipheriv, createDecipheriv, randomBytes } from 'node:crypto';
import { test } from 'node:test';
import {
  decryptMessage,
  encryptMessage,
  generateKey,
  importKey,
} from '../public/crypto.js';
import { encryptedMessageSchema } from '../src/messages.js';

test('Browser-Pakete passen zur API und lassen sich mit Node.js entschluesseln', async () => {
  const hex = generateKey();
  assert.match(hex, /^[a-f0-9]{64}$/);
  const key = await importKey(hex);
  const text = 'Grüße, Luisa! <img src=x onerror=alert(1)> bleibt Text.';
  const packet = await encryptMessage(text, key);
  assert.equal(encryptedMessageSchema.safeParse(packet).success, true);
  const decipher = createDecipheriv(
    'aes-256-gcm',
    Buffer.from(hex, 'hex'),
    Buffer.from(packet.nonce, 'base64'),
  );
  decipher.setAuthTag(Buffer.from(packet.tag, 'base64'));
  assert.equal(
    Buffer.concat([
      decipher.update(Buffer.from(packet.ciphertext, 'base64')),
      decipher.final(),
    ]).toString('utf8'),
    text,
  );
  assert.equal(await decryptMessage(packet, key), text);
});

test('Der Browser entschluesselt Node.js-Pakete und weist falsche Schluessel ab', async () => {
  const hex = generateKey();
  const key = await importKey(hex);
  const nonce = randomBytes(12);
  const cipher = createCipheriv('aes-256-gcm', Buffer.from(hex, 'hex'), nonce);
  const packet = {
    encryptionVersion: 1,
    nonce: nonce.toString('base64'),
    ciphertext: Buffer.concat([
      cipher.update('Hallo Papa!', 'utf8'),
      cipher.final(),
    ]).toString('base64'),
    tag: cipher.getAuthTag().toString('base64'),
  };
  assert.equal(await decryptMessage(packet, key), 'Hallo Papa!');
  const wrongKey = await importKey(generateKey());
  await assert.rejects(decryptMessage(packet, wrongKey));
  await assert.rejects(
    decryptMessage(
      { ...packet, tag: Buffer.alloc(16).toString('base64') },
      key,
    ),
  );
});

test('Schluessel und Nachrichtengroesse werden vor dem Senden geprueft', async () => {
  assert.throws(() => importKey('kein-schluessel'));
  const key = await importKey(generateKey());
  await assert.rejects(encryptMessage('', key));
  await assert.rejects(encryptMessage('😀'.repeat(1025), key));
});
