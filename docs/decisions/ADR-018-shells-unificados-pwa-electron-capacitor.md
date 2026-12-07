# ADR-018: Shells Unificados Multiplataforma (PWA + Electron + Capacitor) y Shell Único Dinámico (Reemplaza ADR-008)

**Estado:** Aceptado (reemplaza `ADR-008`)
**Fecha:** 2026-12-02
**Autor(es):** Marco Romero + Agentes de IA co-desarrolladores
**Categoría:** Frontend / Multiplataforma / Arquitectura Modular
**Relacionado con:** `ADR-001`, `ADR-002`, `ADR-008` (histórico), `ADR-012`, Plan 11 (Olas 3, 4 y 7)

---

## Contexto

`ADR-008` propuso inicialmente Tauri 2 + React Native / Expo + `drf-spectacular` + división de `frontend/` en `packages/`. En la implementación real (Planes B, 07–10) el equipo consolidó con éxito en CI y empaquetado otro stack:
- **React 19 + TypeScript estricto + Vite + MUI v7** único en `frontend/`.
- **PWA** (`vite-plugin-pwa`), **Escritorio Electron 42** (`app://omni` + `electron-updater`) y **Móvil Capacitor 8** (Android `.apk` / iOS).
- Contrato tipado OpenAPI mediante **`drf-yasg` + `swagger2openapi` + `openapi-typescript`** (`npm run check:api-drift`).

Por otro lado, `Dockerfile.cobranza` y `VITE_APP_PROFILE=cobranza` introdujeron un segundo mecanismo estático en tiempo de compilación para entregar una micro-app aislada, fragmentando despliegues en lugar de sostener *"muchas micro-apps, un solo sistema"*.

---

## Decisión

1. **Stack oficial único de clientes:**
   - **Web / PWA**, **Electron 42** (Windows/Linux/macOS) y **Capacitor 8** (Android/iOS) comparten **un único código base** en `frontend/`.
   - El contrato API se mantiene validado con **`drf-yasg` + `openapi-typescript`** (`check:api-drift` bloqueante en CI).
2. **Shell único dinámico gobernado por `Empresa.modulos_activos`:**
   - La experiencia modular (empezar con 1 micro-app y crecer a todo el ERP) **se resuelve en runtime** mediante `Empresa.modulos_activos`, `<ModuleGuard>`, navegación/buscador/bottom-nav filtrados, permisos backend `HasActiveModulePermission` y tools MCP filtradas.
   - Se **depreca la creación de nuevos builds estáticos por módulo** (`Dockerfile.<app>`): `Dockerfile.cobranza` queda solo como alias transicional hacia `omni-erp-frontend` hasta retirar la dependencia operativa en Railway.
3. **Offline-First por defecto en los 3 shells:**
   - La sesión autenticada mantiene ventana de gracia offline ante fallos transitorios de red al abrir/recargar (`F5`), operando sobre caché IndexedDB y cola `domainOutbox` idempotente (POS, Cobranza, Portal Conductor, Inventario).

---

## Consecuencias

- Se elimina la divergencia documental entre `ADR-008` y el repositorio real.
- Escalar a N micro-apps no requiere mantener N imágenes Docker de frontend ni duplicar rutas o despliegues.
