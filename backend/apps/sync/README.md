# App `sync`

Motor de sincronización cliente ↔ servidor para operación offline-first (ADR-001, ADR-012, CTF-008 y Plan 11 Ola 4): pull incremental de catálogos por cursor temporal y push idempotente con control de concurrencia optimista.

**Prefijo API:** `/api/sync/`

## Arquitectura (`registry.py`, `services.py`)

- **Sin modelos propios:** opera sobre entidades registradas en `SYNC_ENTITIES` (`productos`, `categorias_producto`, `unidades_medida`, `clientes`, `variantes_producto`) con proyección explícita de campos (`fields`) y whitelist de edición (`editable_fields`, CWE-915; `unidades_medida` y `variantes_producto` son solo lectura en pull).
- **Pull incremental (`SyncPullView`):** consulta registros de la empresa modificados desde `?desde=` (`fecha_actualizacion__gte`), paginados con `limite` (default 500, máx 1000) y serialización `Decimal` como string.
- **Push optimista (`SyncPushView`, `@idempotent("sync:push-ediciones")`):** acepta mutaciones individuales o en lote atómico (máx. 100) con `select_for_update()`, validando `expected_fecha_actualizacion`; devuelve HTTP `409 CONFLICTO_VERSION` con `registro_servidor` ante divergencia.
- **Push de ventas POS offline (`SyncPushVentasView`):** procesa ventas capturadas offline vía `crear_venta_pos_offline` con soporte opt-in de stock negativo POS.

## MCP y dependencias

- **MCP (`mcp.py`):** `sync_aplicar_actualizacion_optimista` (`sync:write`).
- **Dependencias:** `core` (idempotencia, visibilidad multi-tenant, `HasActiveModulePermission`), `inventario`, `crm`, `ventas`.

## Endpoints

| Ruta | Descripción |
|---|---|
| `GET /api/sync/pull/` | Pull incremental por entidad (`?entity=&desde=&limite=`). |
| `POST /api/sync/push/` | Push optimista de ediciones de catálogo (individual o lote). |
| `POST /api/sync/push/ventas/` | Sincronización transaccional de ventas POS offline. |
