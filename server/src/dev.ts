import { serve } from '@hono/node-server';
import { z } from 'zod';
import app from './index.js';

const port = z.coerce
  .number()
  .int()
  .min(1)
  .max(65535)
  .parse(process.env.PORT ?? 3000);

const server = serve({ fetch: app.fetch, hostname: '0.0.0.0', port }, (info) =>
  console.info(`Lubo API gestartet: http://localhost:${info.port}`),
);

// Offene Verbindungen beim Beenden sauber schliessen, damit der Port frei wird.
for (const signal of ['SIGINT', 'SIGTERM'] as const) {
  process.once(signal, () => {
    server.close((error) => process.exit(error ? 1 : 0));
    if ('closeAllConnections' in server) server.closeAllConnections();
  });
}
