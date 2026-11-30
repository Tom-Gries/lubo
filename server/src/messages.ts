import { z } from 'zod';

function base64Bytes(minimum: number, maximum: number) {
  return z
    .string()
    .min(4)
    .max(Math.ceil(maximum / 3) * 4)
    .refine((value) => {
      const bytes = Buffer.from(value, 'base64');
      return (
        bytes.length >= minimum &&
        bytes.length <= maximum &&
        bytes.toString('base64') === value
      );
    }, 'Das Feld muss kanonisches Base64 mit der erlaubten Bytezahl enthalten.');
}

// Der Server kennt ausschliesslich das verschluesselte Paket, niemals den Text/Key.
export const encryptedMessageSchema = z
  .object({
    encryptionVersion: z.literal(1),
    // Unveraendert erhalten: Die Kennung kann Teil der GCM-Zusatzdaten sein.
    clientMessageId: z.uuid().refine((value) => value === value.toLowerCase()),
    keyId: z
      .string()
      .min(1)
      .max(64)
      .regex(/^[A-Za-z0-9._-]+$/),
    nonce: base64Bytes(12, 12),
    ciphertext: base64Bytes(1, 4096),
    tag: base64Bytes(16, 16),
  })
  .strict();

const unsignedInteger = z.string().regex(/^(0|[1-9]\d*)$/);

export const messageQuerySchema = z
  .object({
    after: unsignedInteger
      .default('0')
      .transform(Number)
      .pipe(z.number().int().min(0).max(Number.MAX_SAFE_INTEGER)),
    limit: unsignedInteger
      .default('20')
      .transform(Number)
      .pipe(z.number().int().min(1).max(50)),
  })
  .strict();

export type SenderId = 'luisa' | 'papa';
export type EncryptedMessage = z.infer<typeof encryptedMessageSchema>;
export type StoredMessage = EncryptedMessage & {
  id: string;
  senderId: SenderId;
  sequence: number;
  createdAt: string;
};

export interface MessageStore {
  append(
    senderId: SenderId,
    message: EncryptedMessage,
  ): Promise<{ message: StoredMessage; created: boolean }>;
  // Ein zusaetzlicher Eintrag erlaubt hasMore, ohne den Cursor vorzeitig anzuheben.
  listAfter(after: number, limit: number): Promise<StoredMessage[]>;
}

export class MessageConflictError extends Error {}

export function hasSamePayload(
  stored: EncryptedMessage,
  incoming: EncryptedMessage,
) {
  return (
    stored.encryptionVersion === incoming.encryptionVersion &&
    stored.clientMessageId === incoming.clientMessageId &&
    stored.keyId === incoming.keyId &&
    stored.nonce === incoming.nonce &&
    stored.ciphertext === incoming.ciphertext &&
    stored.tag === incoming.tag
  );
}
