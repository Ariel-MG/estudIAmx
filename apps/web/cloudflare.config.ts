import { bindings, type CloudflareConfig } from 'cf/config';

/**
 * Despliegue de la PWA como Worker con assets estáticos.
 *
 *   VITE_SUPABASE_URL=... VITE_SUPABASE_ANON_KEY=... VITE_API_BASE_URL=/ \
 *   API_ORIGIN=https://<túnel>.trycloudflare.com npx cf deploy
 *
 * API_ORIGIN es el origen de la API en silver-moose; el Worker reenvía /api/* y /health ahí.
 */
export default {
  worker: {
    name: 'estudiamx-web',
    compatibilityDate: '2026-12-08',
    entrypoint: './worker/index.ts',
    workersDev: true,
    // Las Preview URLs serían públicas; el piloto no las usa.
    previewUrls: false,
    observability: {
      enabled: true,
    },
    assets: {
      notFoundHandling: 'single-page-application',
      runWorkerFirst: ['/api/*', '/health'],
    },
    env: {
      API_ORIGIN: bindings.text(process.env.API_ORIGIN ?? ''),
    },
  },
} satisfies CloudflareConfig;
