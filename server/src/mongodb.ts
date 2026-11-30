import {
  type Collection,
  MongoClient,
  MongoServerError,
  ObjectId,
} from 'mongodb';
import {
  type EncryptedMessage,
  hasSamePayload,
  MessageConflictError,
  type MessageStore,
  type SenderId,
  type StoredMessage,
} from './messages.js';

type MessageDocument = EncryptedMessage & {
  _id: ObjectId;
  senderId: SenderId;
  sequence: number;
  createdAt: Date;
};

type CounterDocument = { _id: string; sequence: number };
type Connection = {
  client: MongoClient;
  messages: Collection<MessageDocument>;
  counters: Collection<CounterDocument>;
};

const COUNTER_ID = 'luisa-papa';

function toMessage(document: MessageDocument): StoredMessage {
  return {
    id: document._id.toHexString(),
    senderId: document.senderId,
    sequence: document.sequence,
    createdAt: document.createdAt.toISOString(),
    encryptionVersion: document.encryptionVersion,
    clientMessageId: document.clientMessageId,
    keyId: document.keyId,
    nonce: document.nonce,
    ciphertext: document.ciphertext,
    tag: document.tag,
  };
}

function repeatedMessage(
  document: MessageDocument,
  incoming: EncryptedMessage,
) {
  if (!hasSamePayload(document, incoming)) throw new MessageConflictError();
  return { message: toMessage(document), created: false };
}

export class MongoMessageStore implements MessageStore {
  private connection: Promise<Connection> | undefined;

  constructor(
    private readonly uri: string,
    private readonly databaseName: string,
  ) {}

  private async connect(): Promise<Connection> {
    // Eine Verbindung pro laufender API-Instanz, auch bei gleichzeitigen Anfragen.
    this.connection ??= this.initialize().catch((error: unknown) => {
      this.connection = undefined;
      throw error;
    });
    return this.connection;
  }

  private async initialize(): Promise<Connection> {
    const client = new MongoClient(this.uri, {
      maxPoolSize: 5,
      minPoolSize: 0,
      maxIdleTimeMS: 60_000,
      serverSelectionTimeoutMS: 5_000,
      connectTimeoutMS: 5_000,
      waitQueueTimeoutMS: 5_000,
      socketTimeoutMS: 10_000,
      readPreference: 'primary',
      readConcern: { level: 'majority' },
      writeConcern: { w: 'majority', wtimeoutMS: 5_000 },
    });

    try {
      await client.connect();
      const database = client.db(this.databaseName);
      const messages = database.collection<MessageDocument>('messages');
      const counters = database.collection<CounterDocument>('counters');
      await messages.createIndexes(
        [
          {
            key: { senderId: 1, clientMessageId: 1 },
            unique: true,
            name: 'sender_client_message_unique',
          },
          { key: { sequence: 1 }, unique: true, name: 'sequence_unique' },
        ],
        { maxTimeMS: 10_000 },
      );
      await counters.updateOne(
        { _id: COUNTER_ID },
        { $setOnInsert: { sequence: 0 } },
        { upsert: true, maxTimeMS: 5_000 },
      );
      return { client, messages, counters };
    } catch (error) {
      await client.close().catch(() => undefined);
      throw error;
    }
  }

  async append(senderId: SenderId, incoming: EncryptedMessage) {
    const { client, messages, counters } = await this.connect();
    const identity = { senderId, clientMessageId: incoming.clientMessageId };
    const existing = await messages.findOne(identity, { maxTimeMS: 5_000 });
    if (existing) return repeatedMessage(existing, incoming);

    try {
      return await client.withSession((session) =>
        session.withTransaction(
          async () => {
            const repeated = await messages.findOne(identity, {
              session,
              maxTimeMS: 5_000,
            });
            if (repeated) return repeatedMessage(repeated, incoming);

            // Zaehlerschritt und Insert werden gemeinsam sichtbar. So kann kein
            // spaeterer Cursor eine noch nicht gespeicherte Nachricht ueberspringen.
            const counter = await counters.findOneAndUpdate(
              {
                _id: COUNTER_ID,
                sequence: { $lt: Number.MAX_SAFE_INTEGER },
              },
              { $inc: { sequence: 1 } },
              {
                session,
                returnDocument: 'after',
                includeResultMetadata: false,
                maxTimeMS: 5_000,
              },
            );
            if (!counter || !Number.isSafeInteger(counter.sequence)) {
              throw new Error('Kein gueltiger Nachrichtenzaehler verfuegbar.');
            }

            const document: MessageDocument = {
              _id: new ObjectId(),
              ...incoming,
              senderId,
              sequence: counter.sequence,
              createdAt: new Date(),
            };
            await messages.insertOne(document, { session, maxTimeMS: 5_000 });
            return { message: toMessage(document), created: true };
          },
          {
            readConcern: { level: 'snapshot' },
            writeConcern: { w: 'majority', wtimeoutMS: 5_000 },
            readPreference: 'primary',
            maxCommitTimeMS: 5_000,
          },
        ),
      );
    } catch (error) {
      // Der eindeutige Index entscheidet ueber gleichzeitige Erstversuche.
      // Nach Abbruch lesen wir den erfolgreich gespeicherten Eintrag.
      if (error instanceof MongoServerError && error.code === 11000) {
        const winner = await messages.findOne(identity, { maxTimeMS: 5_000 });
        if (winner) return repeatedMessage(winner, incoming);
      }
      throw error;
    }
  }

  async listAfter(after: number, limit: number) {
    const { messages } = await this.connect();
    const documents = await messages
      .find({ sequence: { $gt: after } }, { maxTimeMS: 5_000 })
      .sort({ sequence: 1 })
      .limit(limit + 1)
      .toArray();
    return documents.map(toMessage);
  }
}
