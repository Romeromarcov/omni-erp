# Documentación — Omni ERP

Índice de toda la documentación del repositorio. Empieza por el plan maestro si te incorporas al proyecto.

## Punto de partida

- **[`PLAN_MAESTRO_UNICO.md`](PLAN_MAESTRO_UNICO.md)** — Única fuente de verdad del producto: visión, reglas, arquitectura, estado real y roadmap consolidado (§5.2: próximos pasos con DoD). **Empieza aquí.**
- [`DEFINITION_OF_DONE.md`](DEFINITION_OF_DONE.md) — Gate de cierre obligatorio (lectura obligatoria).
- [`FLUJO_DE_TRABAJO.md`](FLUJO_DE_TRABAJO.md) — Branching y entornos (main=prod, develop=staging).
- [`DESPLIEGUE_RAILWAY.md`](DESPLIEGUE_RAILWAY.md) — Topología y despliegue en Railway.
- [`ENTORNO_DE_TRABAJO.md`](ENTORNO_DE_TRABAJO.md) — Entorno de trabajo (local y nube).
- [`../README.md`](../README.md) — Cómo levantar y trabajar con el monorepo.

## Planes y auditorías

- [`planes/`](planes/) — Planes de ejecución (`00`–`11`, incluyendo [Omni Connect](planes/07-omni-connect.md), [Conciliación N:M y Paridad ERP](planes/08-conciliacion-pagos-y-paridad-odoo.md), [ERP Clase Mundial VE](planes/09-erp-clase-mundial-ve.md), [Go-Live Día 1 y Flota](planes/10-golive-paridad-ui-y-flota.md) y [Plan 11 — Blindaje Total e IA-Native v2](planes/11-blindaje-funcional-ia-v2.md)).
- [`PLAN_AUDITORIA_Y_TESTING_CERO_DUDAS.md`](PLAN_AUDITORIA_Y_TESTING_CERO_DUDAS.md) — Plan de calidad "cero dudas"; estado vivo en [`audit/ESTADO_PLAN_CERO_DUDAS.md`](audit/ESTADO_PLAN_CERO_DUDAS.md).
- [`AUDITORIA_2026-06-21.md`](AUDITORIA_2026-06-21.md) — **Auditoría integral más reciente** (estado real verificado vs declarado, tabla de verdad, próximos features).
- [`auditorias/`](auditorias/) — Sin auditoría activa en la raíz; las cerradas viven en [`auditorias/archivo/`](auditorias/archivo/).
- [`audit/`](audit/) — Artefactos del plan cero-dudas: mapas A1 auto-generados (`mapa_superficie`) + estado vivo.
- [`_archive/2026-06-21/`](_archive/2026-06-21/) — Snapshots fechados archivados por la auditoría 2026-06-21 (unificados desde `docs/archive/`).

## Backend

- [`../backend/README.md`](../backend/README.md) — Setup, stack y comandos del backend.
- [`../backend/docs/ARQUITECTURA_BACKEND.md`](../backend/docs/ARQUITECTURA_BACKEND.md) — Mapa de los 43 paquetes/apps, routing y convenciones.
- [`../backend/docs/CIRCULAR_IMPORTS_ANALYSIS.md`](../backend/docs/CIRCULAR_IMPORTS_ANALYSIS.md) — Capas de dependencia entre apps.
- **README por app:** cada `backend/apps/<nombre>/README.md` documenta sus modelos y endpoints.
- API en vivo (con `DEBUG`): Swagger `/api/docs/` · ReDoc `/api/redoc/`.

## Frontend

- [`../frontend/README.md`](../frontend/README.md) — Stack, estructura, routing por dominio, páginas, componentes, hooks, i18n, tests y CI.

## Decisiones de arquitectura (ADR)

[`decisions/`](decisions/) — registro de decisiones técnicas:

- [ADR-001](decisions/ADR-001-postgres-server-offline-clients.md) — PostgreSQL servidor + clientes offline.
- [ADR-002](decisions/ADR-002-arquitectura-modular-wedge.md) — Arquitectura modular (wedge).
- [ADR-003](decisions/ADR-003-integration-hub-mcp.md) — Integration Hub + MCP.
- [ADR-004](decisions/ADR-004-agent-stack-anthropic-sdk.md) — Stack de agentes (Anthropic SDK).
- [ADR-005](decisions/ADR-005-dsl-personalizacion-declarativo.md) — DSL de personalización declarativo.
- [ADR-006](decisions/ADR-006-asientos-contables-automaticos.md) — Asientos contables automáticos.
- [ADR-007](decisions/ADR-007-arquitectura-localizacion-dos-capas.md) — Localización de dos capas (legal + mercado).
- [ADR-008](decisions/ADR-008-monorepo-shells-multiplataforma.md) — Monorepo + shells mobile/desktop.
- [ADR-009](decisions/ADR-009-cxc-vs-cuentas-por-cobrar.md) — `cuentas_por_cobrar` (ledger) vs `cxc` (cobranza IA).
- [ADR-010](decisions/ADR-010-extensibilidad-y-marketplace.md) — Extensibilidad y marketplace.
- [ADR-011](decisions/ADR-011-servicios-hermanos-fabricas.md) — Servicios hermanos / fábricas.
- [ADR-012](decisions/ADR-012-modelo-transaccional-venta-pos-offline.md) — Modelo transaccional de venta POS offline.
- [ADR-013](decisions/ADR-013-cxc-lubrikca-app-dedicada.md) — Subproyecto CxC Lubrikca como app dedicada y aislada (`apps/cxc_lubrikca`).
- [ADR-014](decisions/ADR-014-omni-connect-nfc-crm-en-omni.md) — Omni Connect (tarjetas NFC + CRM ligero) dentro de Omni.
- [ADR-015](decisions/ADR-015-omni-tareas-ejecucion-operativa.md) — Omni Tareas (`apps/tareas`) — ejecución operativa y proyectos nativos.
- [ADR-016](decisions/ADR-016-contabilidad-opcional-microapps-standalone.md) — Contabilidad opcional en Micro-Apps Standalone (enmienda `R-CODE-11` / `ADR-006`).
- [ADR-017](decisions/ADR-017-ia-native-v2-multiproveedor-automejora-studio.md) — Stack IA-Native v2 — Multiproveedor, Auto-Mejora y Omni Studio IA (reemplaza `ADR-004`).
- [ADR-018](decisions/ADR-018-shells-unificados-pwa-electron-capacitor.md) — Shells unificados PWA/Electron/Capacitor y Shell único dinámico (reemplaza `ADR-008`).
- [ADR-019](decisions/ADR-019-aislamiento-extensiones-verticales-l4.md) — Aislamiento y gobierno de extensiones verticales L4 (acota `ADR-013`).

## Skills (guías de implementación reutilizables)

[`skills/`](skills/) — patrones que el equipo (humano + IA) debe seguir:

- `omni-decimal-money` — manejo de dinero con `Decimal`.
- `omni-django-module` — estructura estándar de una app Django.
- `omni-multi-tenant-isolation` — aislamiento multi-tenant.
- `omni-pr-discipline` — disciplina de PRs.
- `omni-venezuela-fiscal` — fiscalidad venezolana.

## Otros

- [`ctf/`](ctf/) — **Compromisos Técnicos Fechados** (deuda diferida con `vence_en` y dueño, R-PROC-6).
- [`tech-debt/`](tech-debt/) — registro de deuda técnica.
- [`_archive/`](_archive/) — **planes históricos archivados.** Material superado por el plan maestro; se conserva solo como referencia histórica, no refleja el estado actual.

## Registro de trabajo

- [`../backend/PROJECT_LOG.md`](../backend/PROJECT_LOG.md) — bitácora cronológica append-only de las sesiones de desarrollo.
