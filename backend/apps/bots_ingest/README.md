# App `bots_ingest`

Ingesta multi-tenant de borradores confirmados y telemetría/control desde la flota de bots de Telegram (pedidos/CRM, cobranza, compras, pagos a proveedores, gastos y eventos), autenticados vía JWT o `CapabilityToken` (`bots:ingest`, `bots:read`).

**Prefijo API:** `/api/bots/`

## Modelos

| Modelo | Descripción |
|---|---|
| `BotUsuario` | Mapea `telegram_user_id` único a un usuario Omni (`core.Usuarios`) y empresa. |
| `IngestaBot` | Registro idempotente (`idempotency_key` único por empresa) de borradores (`contacto`, `cotizacion`, `pedido`, `pago`, `pago_proveedor`, `proveedor`, `factura_proveedor`, `gasto`, `evento`) con estados `PROCESADO`, `BORRADOR`, `INCOMPLETO`, `SINCRONIZADO`, `ERROR`. |
| `BotRegistro` | Ficha de gobierno y estado en vivo por empresa (`codigo`, `habilitado`, `parametros`, `ultimo_latido`). |
| `BotLatidoDiario` | Historial diario de heartbeats por bot. |
| `BotBitacora` | Bitácora operativa de eventos reportados por los bots. |

## Servicios, Celery, MCP y dependencias

- **Handlers y control (`services/ingesta.py`, `services/handlers.py`, `services/control.py`):** procesan y completan borradores hacia módulos destino.
- **Celery (`tasks.py`):** `bots_ingest.sincronizar_odoo` empuja borradores opt-in a Odoo vía `integration_hub`.
- **MCP (`mcp.py`):** `bots_estado_flota` (`bots:read`), `bots_cambiar_habilitado` (`bots:write`).
- **Dependencias:** `core`, `integration_hub`, `crm`, `ventas`, `compras`, `proveedores`, `gastos`, `finanzas`, `activaciones`.

## Endpoints

Recursos REST (vía router): `ingest/`, `usuarios/`, `control/`.

| Ruta | Descripción |
|---|---|
| `POST ingest/` · `POST ingest/{id}/completar/` · `POST ingest/{id}/sincronizar/` | Ingesta idempotente, completado y push opt-in a Odoo. |
| `POST heartbeat/` | Recepción de latido y estado en vivo de bots. |
| `GET destinos/` · `GET bitacora/` | Destinos habilitados y bitácora operativa. |
