# App `connect`

Omni Connect (ADR-014): perfiles digitales públicos (`slug`), gestión de tarjetas/pulseras NFC (`uid_chip`), generación de QR (SVG/PNG), vCard pública, captura de leads con consentimiento/anti-spam y analíticas de toques.

**Prefijo API:** `/api/connect/` (autenticado) y `/api/public/connect/` (público sin login).

## Modelos

| Modelo | Descripción |
|---|---|
| `Perfil` | Perfil digital público único por `(id_empresa, usuario)` con `slug` global normalizado y botones validados (`validar_botones`). |
| `Tarjeta` | Chip NFC físico (`uid_chip` único global, tipo `PVC`/`METAL`/`PULSERA`, estado `INVENTARIO`/`ACTIVA`/`DESACTIVADA`/`PERDIDA`). |
| `Toque` | Evento de toque NFC, escaneo QR o visita directa (`origen`, `dispositivo`, `ip_hash` salado sin IP en claro). |

## Servicios, Celery, MCP y dependencias

- **Servicios (`services.py`, `qr.py`, `analytics.py`, `validators.py`, `throttles.py`):** resolución pública acotada con `rls_bypass()`, deduplicación/captura de leads hacia `crm`, generación QR y estadísticas de toques.
- **Celery (`tasks.py`):** `connect.purgar_toques_antiguos` (retención programada).
- **MCP (`mcp.py`):** `connect_mi_perfil`, `connect_analiticas`, `connect_listar_tarjetas` (`connect:read`); `connect_actualizar_perfil`, `connect_gestionar_tarjeta` (`connect:write`).
- **Dependencias:** `core` (`Empresa`, `Usuarios`, `rls`), `crm` (`Lead`, `Contacto`), `integration_hub` (outbox de leads).

## Endpoints

- **Autenticados (`/api/connect/`):** `perfiles/` (`mi-perfil/`, `{id}/qr/`, `mi-perfil/qr/`), `tarjetas/` (`{id}/asignar/`, `activar/`, `desactivar/`, `marcar-perdida/`, `qr/`), `GET analiticas/`.
- **Públicos (`/api/public/connect/`):** `GET <slug>/`, `GET <slug>/vcard/`, `POST <slug>/leads/`.
