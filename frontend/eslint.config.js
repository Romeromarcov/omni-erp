import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import security from 'eslint-plugin-security'
import tseslint from 'typescript-eslint'
import { globalIgnores } from 'eslint/config'

export default tseslint.config([
  // `src/api/schema.d.ts` es código generado (openapi-typescript); no se lintea.
  // También se excluyen artefactos nativos/E2E ignorados por git (Capacitor, Electron, Playwright).
  globalIgnores([
    'dist',
    'coverage',
    'android',
    'ios',
    'release',
    'playwright-report',
    'test-results',
    'src/api/schema.d.ts',
  ]),
  // CTF-006: eslint-plugin-security en TODO el código linteado (src, e2e,
  // scripts, electron). Sin `files` aplica globalmente. Las reglas recommended
  // vienen como "warn" y `npm run lint` no usa --max-warnings, así que se
  // elevan a "error" para que el job de lint (BLOQUEANTE en CI) falle ante
  // cualquier hallazgo nuevo. Falsos positivos: suprimir SOLO en la línea con
  // `eslint-disable-next-line security/<regla> -- justificación`.
  {
    ...security.configs.recommended,
    rules: Object.fromEntries(
      Object.keys(security.configs.recommended.rules).map((regla) => [regla, 'error']),
    ),
  },
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      js.configs.recommended,
      tseslint.configs.recommended,
      reactRefresh.configs.vite,
    ],
    plugins: {
      'react-hooks': reactHooks,
    },
    rules: {
      // Reglas clásicas de Hooks (paridad con eslint-plugin-react-hooks 5.x;
      // React Compiler no está activo en vite.config.ts).
      'react-hooks/rules-of-hooks': 'error',
      'react-hooks/exhaustive-deps': 'warn',
      '@typescript-eslint/no-unused-vars': ['error', {
        argsIgnorePattern: '^_',
        varsIgnorePattern: '^_',
        caughtErrorsIgnorePattern: '^_',
      }],
    },
    languageOptions: {
      ecmaVersion: 2020,
      globals: globals.browser,
    },
  },
  // E2E (Playwright) y config: corren en Node, no en el navegador.
  {
    files: ['e2e/**/*.{ts,tsx}', 'playwright.config.ts'],
    languageOptions: {
      globals: { ...globals.node },
    },
  },
  // Scripts de build/tooling en ESM de Node.
  {
    files: ['scripts/**/*.{mjs,js}'],
    extends: [js.configs.recommended],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: 'module',
      globals: { ...globals.node },
    },
  },
  // Proceso principal y preload de Electron (CommonJS).
  {
    files: ['electron/**/*.cjs'],
    extends: [js.configs.recommended],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: 'commonjs',
      globals: { ...globals.node },
    },
  },
])
