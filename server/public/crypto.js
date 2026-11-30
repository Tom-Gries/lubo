const encoder = new TextEncoder();
const decoder = new TextDecoder('utf-8', { fatal: true });

function toBase64(bytes) {
  return btoa(String.fromCharCode(...bytes));
}

function fromBase64(value) {
  return Uint8Array.from(atob(value), (character) => character.charCodeAt(0));
}

export function generateKey() {
  return Array.from(crypto.getRandomValues(new Uint8Array(32)), (byte) =>
    byte.toString(16).padStart(2, '0'),
  ).join('');
}

export function importKey(hex) {
  if (!/^[a-fA-F0-9]{64}$/.test(hex)) {
    throw new Error(
      'Der Nachrichtenschlüssel muss aus genau 64 Hexzeichen bestehen.',
    );
  }
  const bytes = Uint8Array.from(hex.match(/../g), (pair) =>
    Number.parseInt(pair, 16),
  );
  return crypto.subtle.importKey('raw', bytes, 'AES-GCM', false, [
    'encrypt',
    'decrypt',
  ]);
}

export async function encryptMessage(text, key) {
  const bytes = encoder.encode(text);
  if (bytes.length === 0 || bytes.length > 4096) {
    throw new Error('Die Nachricht ist leer oder zu lang.');
  }
  const nonce = crypto.getRandomValues(new Uint8Array(12));
  const encrypted = new Uint8Array(
    await crypto.subtle.encrypt(
      { name: 'AES-GCM', iv: nonce, tagLength: 128 },
      key,
      bytes,
    ),
  );
  return {
    encryptionVersion: 1,
    clientMessageId: crypto.randomUUID(),
    keyId: 'shared-key-v1',
    nonce: toBase64(nonce),
    ciphertext: toBase64(encrypted.subarray(0, -16)),
    tag: toBase64(encrypted.subarray(-16)),
  };
}

export async function decryptMessage(message, key) {
  const nonce = fromBase64(message.nonce);
  const ciphertext = fromBase64(message.ciphertext);
  const tag = fromBase64(message.tag);
  if (
    message.encryptionVersion !== 1 ||
    nonce.length !== 12 ||
    tag.length !== 16
  ) {
    throw new Error('Unbekanntes Nachrichtenformat.');
  }
  const encrypted = new Uint8Array(ciphertext.length + tag.length);
  encrypted.set(ciphertext);
  encrypted.set(tag, ciphertext.length);
  const plain = await crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: nonce, tagLength: 128 },
    key,
    encrypted,
  );
  return decoder.decode(plain);
}
