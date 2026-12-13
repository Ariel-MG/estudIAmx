/// <reference types="vitest/config" />
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { VitePWA } from 'vite-plugin-pwa';
import { cloudflare } from '@cloudflare/vite-plugin';

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.svg', 'icon-192.svg'],
      manifest: {
        name: 'estudIAmx · Cuenta',
        short_name: 'estudIAmx',
        description: 'Cuaderno de taller digital para preparación de admisión a licenciatura (UNAM, IPN, UAM, INBAL).',
        theme_color: '#F6F3EC',
        background_color: '#F6F3EC',
        display: 'standalone',
        lang: 'es-MX',
        start_url: '/',
        icons: [
          {
            src: 'icon-192.svg',
            sizes: 'any',
            type: 'image/svg+xml',
            purpose: 'any maskable',
          },
          {
            src: 'favicon.svg',
            sizes: '16x16',
            type: 'image/svg+xml',
          },
        ],
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,svg,woff,woff2}'],
        // La API vive en el mismo origen (/api, reenviada por el Worker): nunca la sirve el SW.
        navigateFallbackDenylist: [/^\/api\//, /^\/health$/],
      },
    }),
    // El plugin de Cloudflare solo para dev/build, no en las pruebas de Vitest.
    ...(process.env.VITEST ? [] : [cloudflare()]),
  ],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    css: true,
  },
});
