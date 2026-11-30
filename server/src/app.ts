import { createHash, timingSafeEqual } from 'node:crypto';
import { Hono } from 'hono';
import { bodyLimit } from 'hono/body-limit';
import { cors } from 'hono/cors';
import { secureHeaders } from 'hono/secure-headers';
import { z } from 'zod';
import {
  encryptedMessageSchema,
  MessageConflictError,
  type MessageStore,
  messageQuerySchema,
  type SenderId,
} from './messages.js';
import { MongoMessageStore } from './mongodb.js';

const tokenSchema = z
  .string()
  .min(32)
  .max(256)
  .regex(/^[A-Za-z0-9_-]+$/);
const configurationSchema = z
  .object({
    deviceToken: tokenSchema,
    papaToken: tokenSchema,
    mongoUri: z
      .string()
      .min(1)
      .max(4096)
      .regex(/^mongodb(?:\+srv)?:\/\//),
    database: z
      .string()
      .min(1)
      .max(63)
      .regex(/^[A-Za-z0-9_-]+$/),
  })
  .refine((value) => value.deviceToken !== value.papaToken);

function digest(value: string) {
  return createHash('sha256').update(value).digest();
}

type AppOptions = { environment?: NodeJS.ProcessEnv; store?: MessageStore };

export function createApp(options: AppOptions = {}) {
  const environment = options.environment ?? process.env;
  const configuration = configurationSchema.safeParse({
    deviceToken: environment.DEVICE_API_TOKEN,
    papaToken: environment.PAPA_API_TOKEN,
    mongoUri: environment.MONGODB_URI,
    database: environment.MONGODB_DB ?? 'lubo',
  });
  const store =
    options.store ??
    (configuration.success
      ? new MongoMessageStore(
          configuration.data.mongoUri,
          configuration.data.database,
        )
      : undefined);
  const deviceDigest = digest(
    configuration.success ? configuration.data.deviceToken : '',
  );
  const papaDigest = digest(
    configuration.success ? configuration.data.papaToken : '',
  );
  const app = new Hono<{ Variables: { senderId: SenderId } }>();

  app.use('*', secureHeaders());
  app.use('*', async (context, next) => {
    context.header('Cache-Control', 'no-store');
    await next();
  });

  app.use(
    '/api/v1/messages',
    cors({
      origin: 'null',
      allowMethods: ['GET', 'POST'],
      allowHeaders: ['Authorization', 'Content-Type'],
      maxAge: 600,
    }),
  );

  app.use('/api/v1/messages', async (context, next) => {
    if (!configuration.success || !store) {
      return context.json(
        {
          error: {
            code: 'SERVER_NOT_CONFIGURED',
            message: 'Der Server ist noch nicht eingerichtet.',
          },
        },
        503,
      );
    }

    const token = context.req
      .header('Authorization')
      ?.match(/^Bearer ([A-Za-z0-9_-]+)$/i)?.[1];
    const suppliedDigest = digest(token ?? '');
    const isDevice = timingSafeEqual(suppliedDigest, deviceDigest);
    const isPapa = timingSafeEqual(suppliedDigest, papaDigest);
    if (!token || (!isDevice && !isPapa)) {
      context.header('WWW-Authenticate', 'Bearer');
      return context.json(
        {
          error: {
            code: 'UNAUTHORIZED',
            message: 'Ein gueltiger API-Zugang ist erforderlich.',
          },
        },
        401,
      );
    }

    context.set('senderId', isDevice ? 'luisa' : 'papa');
    await next();
  });

  app.get('/api/v1/messages', async (context) => {
    const query = context.req.queries();
    const parameters: Record<string, string> = {};
    for (const [key, values] of Object.entries(query)) {
      if (values.length !== 1) {
        return context.json(
          {
            error: {
              code: 'INVALID_QUERY',
              message: 'Jeder Parameter darf nur einmal vorkommen.',
            },
          },
          400,
        );
      }
      const value = values[0];
      if (value !== undefined) parameters[key] = value;
    }
    const parsed = messageQuerySchema.safeParse(parameters);
    if (!parsed.success) {
      return context.json(
        {
          error: {
            code: 'INVALID_QUERY',
            message:
              'after muss eine nichtnegative Ganzzahl und limit eine Zahl von 1 bis 50 sein.',
          },
        },
        400,
      );
    }

    try {
      if (!store) throw new Error('Keine Datenbank konfiguriert.');
      const { after, limit } = parsed.data;
      const found = await store.listAfter(after, limit);
      const messages = found.slice(0, limit);
      return context.json({
        hasNewMessages: messages.length > 0,
        messages,
        nextCursor: messages.at(-1)?.sequence ?? after,
        hasMore: found.length > limit,
      });
    } catch {
      return context.json(
        {
          error: {
            code: 'STORAGE_UNAVAILABLE',
            message:
              'Die Nachrichtenspeicherung ist voruebergehend nicht erreichbar.',
          },
        },
        503,
      );
    }
  });

  app.post(
    '/api/v1/messages',
    bodyLimit({
      maxSize: 8192,
      onError: (context) =>
        context.json(
          {
            error: {
              code: 'REQUEST_TOO_LARGE',
              message: 'Die Anfrage darf hoechstens 8192 Bytes enthalten.',
            },
          },
          413,
        ),
    }),
    async (context) => {
      if (
        !/^application\/json(?:\s*;|$)/i.test(
          context.req.header('Content-Type') ?? '',
        )
      ) {
        return context.json(
          {
            error: {
              code: 'INVALID_MESSAGE',
              message:
                'Die Anfrage muss ein verschluesseltes JSON-Nachrichtenpaket enthalten.',
            },
          },
          400,
        );
      }

      let body: unknown;
      try {
        body = await context.req.json();
      } catch {
        return context.json(
          {
            error: {
              code: 'INVALID_JSON',
              message: 'Das JSON der Anfrage ist ungueltig.',
            },
          },
          400,
        );
      }
      const parsed = encryptedMessageSchema.safeParse(body);
      if (!parsed.success) {
        return context.json(
          {
            error: {
              code: 'INVALID_MESSAGE',
              message:
                'Das verschluesselte Nachrichtenpaket hat ein ungueltiges Format.',
            },
          },
          400,
        );
      }

      try {
        if (!store) throw new Error('Keine Datenbank konfiguriert.');
        const result = await store.append(context.get('senderId'), parsed.data);
        return context.json(
          { message: result.message },
          result.created ? 201 : 200,
        );
      } catch (error) {
        if (error instanceof MessageConflictError) {
          return context.json(
            {
              error: {
                code: 'MESSAGE_CONFLICT',
                message:
                  'Diese Nachrichtenkennung wurde bereits mit anderem Inhalt verwendet.',
              },
            },
            409,
          );
        }
        return context.json(
          {
            error: {
              code: 'STORAGE_UNAVAILABLE',
              message:
                'Die Nachrichtenspeicherung ist voruebergehend nicht erreichbar.',
            },
          },
          503,
        );
      }
    },
  );

  app.notFound((context) =>
    context.json(
      {
        error: {
          code: 'NOT_FOUND',
          message: 'Dieser Endpunkt existiert nicht.',
        },
      },
      404,
    ),
  );
  app.onError((_error, context) =>
    context.json(
      {
        error: {
          code: 'INTERNAL_ERROR',
          message: 'Die Anfrage konnte nicht verarbeitet werden.',
        },
      },
      500,
    ),
  );
  return app;
}

// Vercel erkennt diese Datei als Hono-Einstieg und erwartet die fertige Anwendung.
export default createApp();
