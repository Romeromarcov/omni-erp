import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'

// BACKEND_URL puede venir del entorno:
//   - Local dev:  no se setea → default localhost:8000
//   - Docker dev: se setea como http://backend:8000 en docker-compose.yml
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const backendUrl: string = (globalThis as any).process?.env?.BACKEND_URL ?? 'http://localhost:8000'

// Base de assets: '/' para web/PWA; './' (relativa) para builds nativos
// (Electron carga con file:// y Capacitor desde un origen embebido).
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const base: string = (globalThis as any).process?.env?.VITE_BASE ?? '/'

// https://vite.dev/config/
export default defineConfig({
  base,
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.ico', 'robots.txt'],
      manifest: {
        name: 'OmniERP',
        short_name: 'OmniERP',
        description: 'Sistema ERP empresarial multi-tenant',
        theme_color: '#1976d2',
        background_color: '#ffffff',
        display: 'standalone',
        scope: '/',
        start_url: '/',
        icons: [
          { src: '/pwa-192x192.png', sizes: '192x192', type: 'image/png' },
          { src: '/pwa-512x512.png', sizes: '512x512', type: 'image/png' },
        ],
      },
      // PWA offline Nivel 1 (ADR-001 / Plan Maestro §5.2-ter Fase 2):
      // precache del shell + NetworkFirst para la API + fallback de navegación.
      workbox: {
        // Precache del shell completo (JS/CSS/HTML/iconos/fuentes).
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
        maximumFileSizeToCacheInBytes: 5 * 1024 * 1024,
        cleanupOutdatedCaches: true,
        // SPA: cualquier navegación sin red sirve el shell precacheado.
        // Las rutas de API/admin nunca deben caer al shell.
        navigateFallback: '/index.html',
        navigateFallbackDenylist: [/^\/api\//, /^\/admin\//],
        runtimeCaching: [
          {
            // NOTA (auditoría Fase 2): el patrón anterior era el RegExp
            // /^\/api\//, que Workbox evalúa contra url.href completo
            // (https://…) y por tanto NUNCA matcheaba — la API no se estaba
            // cacheando en absoluto. Se usa un callback explícito: solo GET
            // same-origin bajo /api/, excluyendo /api/auth/ (tokens y
            // credenciales jamás se cachean).
            urlPattern: ({ url, request, sameOrigin }) =>
              sameOrigin &&
              request.method === 'GET' &&
              url.pathname.startsWith('/api/') &&
              !url.pathname.startsWith('/api/auth/'),
            handler: 'NetworkFirst',
            options: {
              cacheName: 'api-cache',
              // 24 h de expiración: 300 s era demasiado corto (un corte de
              // 5 min ya vaciaba el caché, rompiendo el DoD de la fase).
              // NetworkFirst garantiza frescura cuando hay red.
              expiration: { maxEntries: 200, maxAgeSeconds: 60 * 60 * 24 },
              networkTimeoutSeconds: 5,
              cacheableResponse: { statuses: [200] },
            },
          },
          {
            // Imágenes no fingerprinteadas (logos subidos, media).
            urlPattern: ({ request, sameOrigin }) =>
              sameOrigin && request.destination === 'image',
            handler: 'CacheFirst',
            options: {
              cacheName: 'img-cache',
              expiration: { maxEntries: 100, maxAgeSeconds: 60 * 60 * 24 * 30 },
              cacheableResponse: { statuses: [200] },
            },
          },
          {
            // Teselas cartográficas OpenStreetMap para Mapa TMS offline (Plan 12 Ola C).
            urlPattern: ({ url, request }) =>
              request.method === 'GET' && url.hostname.endsWith('tile.openstreetmap.org'),
            handler: 'CacheFirst',
            options: {
              cacheName: 'osm-tiles-cache',
              expiration: { maxEntries: 400, maxAgeSeconds: 60 * 60 * 24 * 30 },
              cacheableResponse: { statuses: [0, 200] },
            },
          },
        ],
      },
    }),
  ],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes('node_modules')) return undefined
          if (id.includes('@mui/icons-material')) return 'vendor-mui-icons'
          if (id.includes('@emotion/')) return 'vendor-emotion'
          if (id.includes('@mui/')) return 'vendor-mui'
          if (id.includes('@tanstack/')) return 'vendor-query'
          if (id.includes('i18next') || id.includes('react-i18next')) return 'vendor-i18n'
          if (
            id.includes('react-markdown') ||
            id.includes('remark-') ||
            id.includes('micromark') ||
            id.includes('mdast') ||
            id.includes('unist') ||
            id.includes('hast') ||
            id.includes('vfile')
          ) {
            return 'vendor-markdown'
          }
          if (id.includes('react-router') || id.includes('react-dom') || id.includes('/react/') || id.includes('\\react\\') || id.includes('scheduler')) {
            return 'vendor-react'
          }
          if (id.includes('zod') || id.includes('react-hook-form') || id.includes('@hookform/')) {
            return 'vendor-forms'
          }
          if (id.includes('decimal.js') || id.includes('fuse.js')) {
            return 'vendor-utils'
          }
          if (id.includes('leaflet')) {
            return 'vendor-maps'
          }
          return undefined
        },
      },
    },
  },
  server: {
    proxy: {
      '/api': {
        target: backendUrl,
        changeOrigin: true,
        secure: false,
      },
    },
  },
  // `vite preview` no hereda `server.proxy`: se replica aquí para que el E2E
  // local contra el build (recomendado sobre `dev`, ver e2e/README.md) pueda
  // resolver las llamadas relativas a `/api` (login programático del helper de
  // sesión) contra el backend.
  preview: {
    proxy: {
      '/api': {
        target: backendUrl,
        changeOrigin: true,
        secure: false,
      },
    },
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/test-setup.ts'],
    // Los specs de Playwright viven en `e2e/` y NO los corre Vitest (requieren
    // navegador + servidor vivos). Se excluyen para que el job unit no los tome.
    exclude: ['**/node_modules/**', '**/dist/**', 'e2e/**'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html'],
      // El contrato generado (schema.d.ts) y el esquema versionado no son código
      // ejecutable: se excluyen del denominador de cobertura.
      exclude: ['node_modules/', 'src/test-setup.ts', 'src/api/**', 'e2e/**'],
      // INFRA-NEW-3: el gate de cobertura ahora SÍ corre en CI (npm run
      // test:coverage). Los umbrales son un "ratchet" fijado al piso actual del
      // código para prevenir regresión; el objetivo de la Fase 4 del plan
      // cero-dudas es 80% y se sube por escalones conforme se agregan tests.
      // No bajar. Piso actual (Q1: +saasService, +ventas.schemas — cobertura
      // medida 2026-06-16): stmts 85.6 / branches 75.1 / funcs 79.2 / lines 87.1
      // — umbral con ~2 puntos de margen para tolerar fluctuación entre corridas.
      thresholds: {
        statements: 83,
        branches: 73,
        functions: 77,
        lines: 85,
        // TEST-6: pisos de cobertura por carpeta (ratchet, igual filosofía que el
        // global). Fijados al piso ACTUAL de cada carpeta para impedir regresión.
        // El objetivo del Plan Maestro (≥85% en services/ y hooks/) sigue pendiente;
        // se sube conforme se agregan tests con MSW. NO bajar estos números.
        // Piso actual: services 93.1/86.5/90/94.9 · hooks 88.3/78.7/84.4/91.2
        // (escalón 3: services/api a fondo + useFacturaFiscalForm con suite propia).
        'src/services/**': {
          statements: 91,
          branches: 84,
          functions: 88,
          lines: 93,
        },
        'src/hooks/**': {
          statements: 86,
          branches: 77,
          functions: 82,
          lines: 89,
        },
        'src/lib/**': {
          statements: 85,
          branches: 70,
          functions: 85,
          lines: 85,
        },
      },
    },
  },
})
