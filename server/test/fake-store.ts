import { randomUUID } from 'node:crypto';
import {
  type EncryptedMessage,
  hasSamePayload,
  MessageConflictError,
  type MessageStore,
  type SenderId,
  type StoredMessage,
} from '../src/messages.js';

// Ausschliesslich fuer HTTP-Vertragstests. Die Anwendung verwendet immer MongoDB.
export class FakeMessageStore implements MessageStore {
  readonly messages: StoredMessage[] = [];

  async append(senderId: SenderId, incoming: EncryptedMessage) {
    const existing = this.messages.find(
      (message) =>
        message.senderId === senderId &&
        message.clientMessageId === incoming.clientMessageId,
    );
    if (existing) {
      if (!hasSamePayload(existing, incoming)) throw new MessageConflictError();
      return { message: existing, created: false };
    }
    const message: StoredMessage = {
      ...incoming,
      id: randomUUID(),
      senderId,
      sequence: this.messages.length + 1,
      createdAt: new Date().toISOString(),
    };
    this.messages.push(message);
    return { message, created: true };
  }

  async listAfter(after: number, limit: number) {
    return this.messages
      .filter((message) => message.sequence > after)
      .slice(0, limit + 1);
  }
}
