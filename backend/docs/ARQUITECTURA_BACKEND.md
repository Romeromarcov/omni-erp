# Arquitectura del Backend — Omni ERP

Backend Django 5.2 + Django REST Framework 3.18 que expone toda la lógica de negocio como API REST e invocable por agentes vía MCP (`FastMCP`). Este documento es el mapa de entrada: qué app hace qué, cómo se enrutan los endpoints y qué convenciones siguen las **43 apps Django instaladas** (más el paquete de adapters `localizacion_ve` = **44 paquetes** en `backend/apps/`).

> Fuente de verdad del producto: [`docs/PLAN_MAESTRO_UNICO.md`](../../docs/PLAN_MAESTRO_UNICO.md).
> Cada app tiene su propio `README.md` con el detalle de modelos, servicios y endpoints.
> Superficie introspectada automáticamente en [`docs/audit/`](../../docs/audit/MAPA_ENDPOINTS.md) (`python manage.py mapa_superficie`).

---

## Stack

| Componente | Tecnología |
|---|---|
| Framework | Django 5.2 + Django REST Framework 3.18 |
| Auth | SimpleJWT (access + refresh en cookie `httpOnly`) + 2FA/TOTP (`RFC 6238`) + `CapabilityToken` (MCP) |
| Base de datos y aislamiento | PostgreSQL (SQLite no soportado) + **RLS en 248 tablas tenant** (`RLS_ENABLED=True` por defecto en prod) + rol runtime no-dueño `omni_app` |
| Tareas async | Celery 5.6 + Redis 7 (`django-celery-beat`, `django-celery-results`) |
| Event store y outbox | `integration_hub.EventoOutbox` (PostgreSQL `SKIP LOCKED`) + `apps/core/events.py` / `apps/eventos` (degrada limpiamente a modo log sin `confluent_kafka` en prod; `confluent-kafka` opcional solo en dev) |
| IA-Native v2 (`ADR-017`) | `LLMGateway` (`apps/core/llm_gateway.py`: `anthropic` + `_OpenAICompatAdapter` sobre `httpx` para Gemini, OpenAI, OpenRouter, Groq, DeepSeek, Z.ai, Kimi, NVIDIA, Mistral, xAI, Together, Ollama) + `FastMCP` (`mcp==1.30.0`, 113 tools) |
| Docs API | `drf-yasg` — Swagger en `/api/docs/`, ReDoc en `/api/redoc/` (solo `DEBUG`) |
| Calidad estática y tipos | `mypy --no-incremental` bloqueante en **14 apps críticas**, `ruff`, `bandit`, `semgrep`, `pytest` (`--cov-fail-under=92`, `diff-cover ≥95%`) |

`config/` contiene la configuración del proyecto: `settings_base.py` + overrides `settings_dev.py` / `settings_prod.py`, `urls.py` (routing raíz), `celery.py`, `caches.py`, `asgi.py`/`wsgi.py`.

---

## Convenciones comunes a todas las apps

- **Estructura estándar Django:** `models.py`, `serializers.py`, `views.py`, `urls.py`, `services.py`, `mcp.py`, `tasks.py`, `admin.py`, `apps.py`, `migrations/`.
- **Routing:** cada app monta un `DefaultRouter` en su `urls.py` y se incluye en `config/urls.py` bajo un prefijo `/api/<modulo>/`.
- **ViewSets base y control de acceso:**
  - `BaseModelViewSet` (`apps/core/viewsets.py`): aplica `IsAuthenticated`, `HasGranularAccess`, `HasActiveModulePermission`, paginación determinística y `TenantFKScopeMixin`.
  - `BaseReadOnlyViewSet`: utilizado en ledgers/documentos inmutables o gobernados por acciones de servicio (por ejemplo `cuentas_por_cobrar.CuentaPorCobrarViewSet`, `cuentas_por_pagar.CuentaPorPagarViewSet`, `inventario.StockActualViewSet`, `personalizacion.PropuestaCambioERPViewSet`) para bloquear `POST`/`PUT`/`PATCH`/`DELETE` crudos (HTTP `405`).
- **Modelos base:** `OmniBaseModel` / `TenantModel` (`apps/core/base_models.py`) aportan UUIDv7 (`apps/core/uuid.py`), timestamps, soft-delete (`activo`) e `IntegrationFieldsMixin`.
- **Contabilidad opcional en Micro-Apps (`ADR-016`):** `generar_asiento_o_fallar()` respeta `contabilidad_habilitada(empresa)` (`contabilidad_activa=True` y `"contabilidad"` activo en `modulos_activos`); en modo standalone emite eventos a `EventoOutbox` sin bloquear la operación.
- **Localización multi-país (`ADR-007`):** el núcleo es agnóstico; la resolución por empresa entra por `apps/localizacion/` (`MotorImpuestos`, `GeneradorDocumentoLegal`, `CalculadoraNomina`, `LibroLegal`, `ProveedorTasas`, `MetodosPagoLocales`, `ValidadorFiscal` para `GEN`/`CO`/`MX`/`ES`/`US`/`VE`) y los adapters de Venezuela viven en `apps/localizacion_ve/`.

> **Nota de consolidación (Plan 11 Ola 7):** la antigua app `integracion_b2b` fue retirada (`core` migración `0036_drop_integracion_b2b_tables`); todas las integraciones externas, webhooks y outbox viven unificados en `apps/integration_hub/`.

---

## Endpoints globales

Definidos directamente en [`config/urls.py`](../config/urls.py):

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/health/` | Healthcheck para orquestadores y Railway (sin auth) |
| POST | `/api/auth/login/` · `/api/auth/logout/` | Login JWT (access + cookie `httpOnly`) y cierre de sesión |
| POST | `/api/auth/token/` · `/token/refresh/` · `/token/verify/` | Emisión, refresco y verificación JWT |
| GET / PUT / PATCH | `/api/auth/profile/` · `/api/auth/profile/update/` | Consulta y actualización de perfil |
| POST | `/api/auth/change-password/` | Cambio de contraseña |
| GET / POST | `/api/auth/mfa/{estado,iniciar,confirmar,desactivar,regenerar-codigos,verificar}/` | Gestión y verificación 2FA/TOTP (`RFC 6238`) |

---

## Catálogo de apps y prefijos de routing

Cada fila enlaza al `README.md` verificado de la app. "—" indica paquete sin router HTTP propio.

### Núcleo, plataforma e IA

| App | Prefijo API | Rol |
|---|---|---|
| [`core`](../apps/core/README.md) | `/api/core/` | Empresas, sucursales, usuarios, RBAC, `CapabilityToken`, contactos, `LLMGateway`, `rls.py`, `mcp_server.py`. |
| [`configuracion_motor`](../apps/configuracion_motor/README.md) | `/api/configuracion/` | Tipos de documento, parámetros del sistema, catálogos de valores. |
| [`personalizacion`](../apps/personalizacion/README.md) | `/api/personalizacion/` | DSL declarativo por empresa (`EntidadInstancia`, `PropuestaCambioERP`, 7.ª primitiva `ReporteDinamico` + `SuscripcionReporte`, Omni Studio IA L0–L4). |
| [`academia`](../apps/academia/README.md) | `/api/academia/` | Micro-app **Academia Omni 360** (6 rutas por rol/`modulos_activos`, simuladores sandbox, misiones ORM, examen anti-trampa, Certificado PDF, gate POS y tablero gerencial). |
| [`saas`](../apps/saas/README.md) | `/api/saas/` | Planes, suscripciones, signup Día 1 y enforcement `SAAS_FAIL_CLOSED`. |
| [`auditoria`](../apps/auditoria/README.md) | `/api/auditoria/` | Bitácora inmutable de auditoría transversal. |
| [`notificaciones`](../apps/notificaciones/README.md) | `/api/notificaciones/` | Plantillas, eventos, suscripciones, chatter documental y WhatsApp. |
| [`gestion_documental`](../apps/gestion_documental/README.md) | `/api/gestion-documental/` | Carpetas, documentos, vínculos y ACL documental por empresa/rol. |
| [`gestion_aprobaciones`](../apps/gestion_aprobaciones/README.md) | `/api/gestion-aprobaciones/` | Flujos de aprobación, SoD, SLA y escalamiento Celery. |
| [`eventos`](../apps/eventos/README.md) | — | Productor/consumidor de eventos de dominio (con fallback a log si no hay `confluent_kafka`). |
| [`agentes`](../apps/agentes/README.md) | `/api/agentes/` | Agentes IA, `ConsumoLLM`, `ProveedorLLMEmpresa` (BYO-Key), auto-mejora (`LeccionAgenteEmpresa`), `AgenteDefinicion` L2 y chat SSE. |
| [`tareas`](../apps/tareas/README.md) | `/api/tareas/` | Proyectos Kanban, tareas operativas, plantillas recurrentes, minutas IA y alertas escaladas (`ADR-015`). |
| [`sync`](../apps/sync/README.md) | `/api/sync/` | Pull incremental y push optimista (`409`) / ventas POS offline (`CTF-008`). |

### Comercial, CRM y cobranza

| App | Prefijo API | Rol |
|---|---|---|
| [`crm`](../apps/crm/README.md) | `/api/crm/` | Clientes, contactos, direcciones, pipelines, leads y actividades Kanban. |
| [`connect`](../apps/connect/README.md) | `/api/connect/` · `/api/public/connect/` | Omni Connect (`ADR-014`): perfiles públicos, tarjetas NFC/QR, vCard y captura de leads. |
| [`activaciones`](../apps/activaciones/README.md) | `/api/activaciones/` | Calendarios, recursos con capacidad concurrente y sincronización Google Calendar. |
| [`bots_ingest`](../apps/bots_ingest/README.md) | `/api/bots/` | Ingesta idempotente y plano de control de flota de bots Telegram. |
| [`ventas`](../apps/ventas/README.md) | `/api/ventas/` | Cotizaciones, pedidos, notas de venta, POS, facturas fiscales, NC/ND, devoluciones, listas de precio y comisiones. |
| [`cuentas_por_cobrar`](../apps/cuentas_por_cobrar/README.md) | `/api/cxc/` | Ledger CxC (`BaseReadOnlyViewSet`) y abonos atómicos, aging y estado de cuenta PDF. |
| [`cxc`](../apps/cxc/README.md) | `/api/cobranza/` | Cobranza Inteligente: gestiones, acuerdos de pago, fraccionamiento y agente de cobranza. |
| [`cxc_lubrikca`](../apps/cxc_lubrikca/README.md) | `/api/cxc-lubrikca/` | Extensión vertical aislada L4 de cobranza Lubrikca integrada con Odoo (`ADR-013`, `ADR-019`). |
| [`servicio_cliente`](../apps/servicio_cliente/README.md) | `/api/servicio-cliente/` | Tickets de soporte, base de conocimiento y feedback. |

### Compras, inventario, manufactura y logística

| App | Prefijo API | Rol |
|---|---|---|
| [`proveedores`](../apps/proveedores/README.md) | `/api/proveedores/` | Proveedores, contactos y cuentas bancarias de proveedor. |
| [`compras`](../apps/compras/README.md) | `/api/compras/` | Requisiciones, RFQ, ofertas, órdenes de compra, recepciones, 3-Way Match y facturas de compra. |
| [`cuentas_por_pagar`](../apps/cuentas_por_pagar/README.md) | `/api/cuentas-por-pagar/` | Ledger CxP (`BaseReadOnlyViewSet`) y abonos atómicos, aging y retenciones. |
| [`inventario`](../apps/inventario/README.md) | `/api/inventario/` | Productos, variantes, lotes/seriales, valoración FIFO/Promedio, COGS, kardex y reabastecimiento. |
| [`almacenes`](../apps/almacenes/README.md) | `/api/almacenes/` | Almacenes, ubicaciones físicas y transferencias inter-almacén. |
| [`despacho`](../apps/despacho/README.md) | `/api/despacho/` | Logística TMS: `Cajas + Unidades`, Manifiesto/Consolidado `Code128` PDF, cumplimiento vial SADA/RCV, acceso QR+PIN chofer, devoluciones en puerta (180d), ePOD y Mapa Leaflet/OSRM. |
| [`flota`](../apps/flota/README.md) | `/api/flota/` | Micro-app Flota Patrimonial: unidades, odómetro, combustible, mantenimientos, documentos y TCO. |
| [`manufactura`](../apps/manufactura/README.md) | `/api/manufactura/` | BOM multinivel, rutas, centros de trabajo, órdenes de producción, consumos y MRP. |
| [`costos`](../apps/costos/README.md) | `/api/costos/` | Costeo real/estándar de producción, WIP y análisis de variaciones. |

### Finanzas, contabilidad y personas

| App | Prefijo API | Rol |
|---|---|---|
| [`finanzas`](../apps/finanzas/README.md) | `/api/finanzas/` | Monedas, tipos de tasa, métodos de pago, cajas, pagos, `AsignacionPago` N:M y pagos de terceros. |
| [`tesoreria`](../apps/tesoreria/README.md) | `/api/tesoreria/` | Extractos bancarios, pre-conciliación, conciliación `1:N`/`N:1`, movimientos internos y cambio de divisa. |
| [`banca_electronica`](../apps/banca_electronica/README.md) | `/api/banca-electronica/` | Lotes de pago bancario VE (proveedores/nómina) y validadores SUDEBAN/referencias. |
| [`contabilidad`](../apps/contabilidad/README.md) | `/api/contabilidad/` | Plan de cuentas, diarios `FISCAL`/`GERENCIAL`, NIC 21, activos fijos, asientos compuestos y estados financieros. |
| [`gastos`](../apps/gastos/README.md) | `/api/gastos/` | Categorías de gasto, gastos, aprobaciones y reembolsos. |
| [`fiscal`](../apps/fiscal/README.md) | `/api/fiscal/` | Impuestos (IVA/IGTF), retenciones IVA quincenales agrupadas, ISLR Decreto 1.808 (87 códigos, UT, Tarifa 2, XML `ISO-8859-1`, ARC PDF), Retenciones Municipales IAE, parafiscales y libros SENIAT. |
| [`rrhh`](../apps/rrhh/README.md) | `/api/rrhh/` | Empleados, cargos, beneficios, préstamos y licencias. |
| [`nomina`](../apps/nomina/README.md) | `/api/nomina/` | Períodos, conceptos con fórmulas AST, nómina dual, vacaciones, liquidación Art. 142/144/196 LOTTT y dispersión bancaria. |
| [`control_asistencia`](../apps/control_asistencia/README.md) | `/api/control-asistencia/` | Horarios, asignaciones, feriados, tardanzas, ausencias y resúmenes de asistencia. |

### Integración, migración y localización

| App | Prefijo API | Rol |
|---|---|---|
| [`integration_hub`](../apps/integration_hub/README.md) | `/api/integration-hub/` | Conectores (`odoo` con coexistencia dual retrocompatible Odoo 18 / Odoo 20 GS360 en solo lectura, `google_sheets`, `generic_rest`), `EventoOutbox` universal, webhooks entrantes (`/webhooks/<uuid>/entrante/`), cutover y jobs. |
| [`migracion_datos`](../apps/migracion_datos/README.md) | `/api/migracion-datos/` | Plantillas, importadores CSV y Migrador 1-Click Odoo `READ-ONLY` (perfil dual Odoo 18 / GS360 v20) / Saint / Profit / Galac. |
| [`localizacion`](../apps/localizacion/README.md) | `/api/localizacion/` | Framework de puertos de localización, `PLAN_CUENTAS_IFRS_GENERICO` y validadores `GEN`/`CO`/`MX`/`ES`/`US`/`VE`. |
| [`localizacion_ve`](../apps/localizacion_ve/README.md) | — | Paquete de adapters Venezuela (6/6 puertos `ADR-007`: impuestos, documento legal, nómina LOTTT, libros SENIAT, tasas BCV/P2P, métodos locales). |

---

## Cómo explorar la API en vivo

Con `DEBUG=True`:

- **Swagger UI:** http://localhost:8000/api/docs/
- **ReDoc:** http://localhost:8000/api/redoc/

El contrato tipado compartido con el frontend se valida en CI mediante `frontend/src/api/openapi.json` y `npm run check:api-drift`.
