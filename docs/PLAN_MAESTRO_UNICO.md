# Omni ERP — Plan Maestro Único

**Versión:** 1.8 — Documento consolidado y única fuente de verdad
**Fecha de consolidación:** 2026-05-28 · **Última actualización integral:** 2026-12-11 (cierre de **Plan 12 Olas A–E** `#379`, `#386`, `#387`, `#388` + Ola E sobre `main`, Planes `06–11` y `12` Olas A–E completados;
auditoría base [`docs/AUDITORIA_2026-06-21.md`](AUDITORIA_2026-06-21.md);
auditoría previa archivada en [`docs/auditorias/archivo/AUDITORIA_INTEGRAL_2026-06-10.md`](auditorias/archivo/AUDITORIA_INTEGRAL_2026-06-10.md))
**Autor del proyecto:** Marco · Caracas, Venezuela
**Mantenido por:** founder + agentes de IA co-desarrolladores

---

## CÓMO USAR ESTE DOCUMENTO

> Este es el **único documento que necesitas leer para entender Omni ERP y poder incorporarte en cualquier etapa.**
> Cualquier persona —desarrollador, diseñador, inversor, socio o agente de IA— empieza aquí.

Este plan **consolida y reemplaza como fuente de verdad operativa** a todos los documentos de planificación previos, que quedan como material histórico (ver [§10 Mapa de documentos](#10--mapa-de-documentos-vigencia)). En adelante, conforme a la regla **R-PROC-1 (una sola fuente de verdad por dominio)**:

- Lo que se construye **desde ahora** se planifica y se mide contra este documento.
- El registro cronológico de trabajo sigue en `backend/PROJECT_LOG.md` (inmutable, append-only).
- Las decisiones arquitectónicas siguen en `docs/decisions/ADR-*.md`.
- Este documento se actualiza al cerrar cada sub-fase.

### Índice

1. [Qué es Omni ERP — Visión y negocio](#1--qué-es-omni-erp--visión-y-negocio)
2. [Reglas inviolables del proyecto](#2--reglas-inviolables-del-proyecto)
3. [Arquitectura técnica](#3--arquitectura-técnica)
4. [Estado actual real del proyecto](#4--estado-actual-real-del-proyecto)
5. [Roadmap unificado — desde hoy hasta la culminación](#5--roadmap-unificado)
6. [Localización Venezuela (l10n-ve)](#6--localización-venezuela-l10n-ve)
7. [Estándares de código y proceso de desarrollo](#7--estándares-de-código-y-proceso)
8. [Protocolo de trabajo por sesión (founder + IA)](#8--protocolo-de-trabajo-por-sesión)
9. [Guía de incorporación al equipo](#9--guía-de-incorporación)
10. [Mapa de documentos (vigencia)](#10--mapa-de-documentos-vigencia)
11. [Glosario](#11--glosario)

---

# 1 — Qué es Omni ERP — Visión y negocio

## 1.1 En una frase

Omni ERP es un sistema de gestión empresarial **modular, multi-tenant y AI-nativo**, construido desde Venezuela para operar en entornos de alta complejidad monetaria (multimoneda real, pagos mixtos, fiscalidad cambiante) y, por diseño, listo para cualquier otro mercado de LATAM y el mundo hispanohablante.

No es un clon de SAP ni de Odoo. Su diferenciador es ser **AI-nativo**: cada capacidad de negocio existe primero como una API invocable (REST + MCP), de modo que agentes de IA pueden operar el sistema, sugerir acciones y, con autonomía graduada, ejecutarlas con supervisión humana.

## 1.2 Filosofía central

- **Modular sin fricción:** cada empresa activa solo los módulos que necesita.
- **Sin rigidez contable impuesta:** una bodega informal puede vender, cobrar y controlar stock sin plan de cuentas; una empresa formal tiene contabilidad automática completa.
- **Venezuela-first, world-ready:** resolver lo más difícil (IVA + IGTF + retenciones + multimoneda + nómina LOTTT) hace que funcione en cualquier contexto más simple. **Pero "Venezuela-first" no significa "Venezuela-hardcoded":** todo lo específico de Venezuela vive en una **localización activable/desactivable**, no incrustado en el núcleo (ver [§3.7](#37-arquitectura-de-localización-l10n-de-dos-capas)). El sistema debe poder operar de forma genérica para una empresa no venezolana sin arrastrar la tropicalización venezolana.
- **Núcleo agnóstico + localizaciones enchufables:** el core no conoce ningún país. Las reglas, documentos y dinámicas de cada país son paquetes de localización que el core descubre y activa por empresa.
- **AI-nativo, no "AI-powered":** la IA no es un chatbot pegado encima; es la forma de operar el sistema (R-PROD-1).
- **La complejidad se esconde, no se elimina** (R-PROD-3).

## 1.3 Modelo de ejecución: founder solo + IA

El proyecto lo desarrolla **un founder trabajando 15–25 h/semana con agentes de IA como co-desarrolladores**. Esto define el ritmo (bloques de meses, no sprints de equipo) y la disciplina (cada sesión termina con algo que corre; code review humano obligatorio aunque el código lo escriba la IA — R-PROC-3).

## 1.4 Los dos negocios piloto (el MVP se define por ellos)

El MVP no se diseña en abstracto: se construye para **dos negocios familiares reales** con acceso directo y tolerancia al error:

| | **Negocio A — Fábrica de muebles artesanales** | **Negocio B — Distribuidora de tapicería** |
|---|---|---|
| Tipo | Manufactura discreta bajo pedido | Comercio mayorista/minorista |
| Volumen | Bajo, alta complejidad por transacción | Alto, baja complejidad por transacción |
| Inventario | Materias primas + WIP + terminados | Solo terminados |
| Cliente | B2C / B2B mediano | Mix B2B y B2C |
| Pago dominante | Adelanto 50% + saldo | Crédito mayoristas, contado detal |

**Por qué esta combinación es afortunada:** son complementarios (uno produce, otro distribuye), verticalmente conectados (la fábrica compra tapicería; la distribuidora vende a fábricas), y combinan los dos extremos de complejidad. Si el sistema sirve a ambos, sirve al 80% de las pymes venezolanas. **Lo común entre ambos = el núcleo del MVP. Lo específico de cada uno entra después.**

> `apps/cxc` (Cobranza Inteligente) nació de un tercer sistema real previo (GestionCxC) que se está absorbiendo dentro de Omni.

## 1.5 Propuesta de valor por segmento

| Segmento | Problema que resuelve | Diferenciador |
|---|---|---|
| PYME venezolana | Ventas USD+VES+crypto, IVA, IGTF, retenciones | Nativo multimoneda y fiscal VE |
| Empresa mediana | Nómina venezolana (LOTTT), RRHH, CxC/CxP | Fiscalidad VE de fábrica |
| Retail / restaurante | POS multimoneda, divisas en caja | Sin configuración extra |
| Vendedores de campo | Portal offline | Funciona sin internet |
| Manufactura | Producción + costos + calidad integrados | Módulos que sí se hablan entre sí |

## 1.6 Mercado objetivo

- **Bloque 1 (MVP→piloto):** los dos negocios familiares.
- **Bloque 2 (producto):** 5–10 PYMEs venezolanas externas (5–100 empleados).
- **Bloque 3+ (expansión):** empresas medianas VE, luego Colombia/Ecuador/Perú, y finalmente mercado global hispanohablante como competidor de Odoo Community.

---

# 2 — Reglas inviolables del proyecto

> Estas son reglas **operativas**. La violación de cualquiera **bloquea la entrega (no hay merge).** Son la defensa contra la deriva de visión y la "muerte por 60 módulos a medias".

## 2.1 Reglas de código (R-CODE)

| # | Regla | Resumen |
|---|---|---|
| **R-CODE-1** | Multi-tenant siempre | Todo modelo de negocio tiene `id_empresa`/`empresa` (FK a `core.Empresa`). Todo ViewSet filtra por la empresa del usuario en `get_queryset()`. **Cada PR incluye un test de aislamiento.** Sin los tres, no hay merge. |
| **R-CODE-2** | Sin SQLite, nunca | PostgreSQL en dev, staging y prod. Las diferencias de constraints parciales y transacciones ya costaron bugs. Excepción única: SQLite como *local storage* en cliente móvil nativo. |
| **R-CODE-3** | Sin `any` (TS) ni `print()` (Python prod) | TypeScript estricto. Python usa `logger`, nunca `print`/`traceback.print_exc()`. Chequeado en CI. |
| **R-CODE-4** | Decimal para dinero, siempre | Nunca `float`. `DecimalField(max_digits=18, decimal_places=4)` general; `2` para totales al cliente; `8` para crypto y tasas. |
| **R-CODE-5** | UUIDv7, no UUIDv4 | PK ordenable temporalmente. Implementación propia en `apps/core/uuid.py` (`uuid7`). |
| **R-CODE-6** | Soft delete, no hard delete | `activo=False` / `estado='ANULADO'`. Excepción: borrado obligado por ley (GDPR/LGPD) con proceso documentado y auditado. |
| **R-CODE-7** | API-first | Toda lógica existe primero como capacidad invocable (**REST + MCP**) antes de tener UI. UI sobre lógica sin API → PR rechazado. |
| **R-CODE-8** | Sin secretos en código ni en logs | Variables de entorno / vault. Logs jamás contienen tokens, contraseñas, datos de tarjeta, claves ni datos médicos. |
| **R-CODE-9** | Tests de integración para flujos críticos antes de merge | Flujo crítico = crear venta → factura → descontar stock → asiento contable → saldo CxC. El e2e debe seguir verde. |
| **R-CODE-10** | Prohibido `null=True, blank=True` en campos lógicamente obligatorios | Si un campo debe tener valor, es obligatorio; la migración resuelve los datos heredados. |
| **R-CODE-11** | Todo movimiento contable genera su asiento automáticamente (con modo standalone) | En la misma `@transaction.atomic` **cuando `contabilidad_habilitada(empresa)` es `True`** (`contabilidad_activa=True` y `"contabilidad"` activo en `modulos_activos`; ver `ADR-016`). Si el asiento falla, la transacción falla. En modo Micro-App Standalone (`False`), cortocircuita en `O(1)` y emite a `EventoOutbox`. |
| **R-CODE-12** | Enforcement real de RBAC, módulos activos y RLS en BD | Todo ViewSet de negocio hereda de `BaseModelViewSet` con `HasGranularAccess` + `HasActiveModulePermission`; `staging` y `prod` ejecutan con rol no-dueño `omni_app` y `RLS_ENABLED=True` (`CTF-012`). |
| **R-CODE-13** | Cero acoplamiento país en el núcleo | Ninguna validación fiscal (`RIF`, `NIT`, `RFC`), tabla de nómina (`LOTTT`) ni etiqueta legal (`SENIAT`) puede hardcodearse fuera de `apps/localizacion_<pais>/`. Toda lógica país-específica entra por `apps/localizacion/`. |

## 2.2 Reglas de proceso (R-PROC)

| # | Regla | Resumen |
|---|---|---|
| **R-PROC-1** | Una sola fuente de verdad por dominio | Este documento es la fuente de verdad de lo que se construye desde ahora. No se duplica documentación; se enlaza. |
| **R-PROC-2** | PRs pequeños, focales | Un PR hace una cosa. >800 líneas (sin tests/migraciones/locks) → se divide. Excepción: refactors mecánicos marcados como tales. |
| **R-PROC-3** | Review humano en la puerta a producción | Todo PR `develop`→`main` requiere **revisión y aprobación humana obligatoria del owner**. **PRs hacia `develop` (loop autónomo):** nacen en `draft`, pasan el Gate DoD completo, reciben dictamen **`APROBADO`** de un agente revisor independiente y distinto del autor (`QA + Seguridad` en comentario del PR), el agente/orquestador marca `ready`, espera CI 100 % verde y ejecuta el merge a `develop` (autorizado por el owner 2026-06-11 y ampliado el 2026-11-17, ver [`docs/FLUJO_DE_TRABAJO.md`](FLUJO_DE_TRABAJO.md)). |
| **R-PROC-4** | CI verde es no-negociable | Tests + lint + type-check + build. Flaky = bug que se arregla, no se ignora. |
| **R-PROC-5** | Migraciones reversibles | Toda migración Django se prueba en reverse, o se documenta explícitamente por qué no lo es. |
| **R-PROC-6** | Los compromisos técnicos se vencen | Toda excepción a una regla es un "Compromiso técnico fechado" con `vence_en` y `dueño`. Se rastrean en `docs/ctf/`. |
| **R-PROC-7** | La quincena impar es de pago de deuda | ~30% del tiempo va a deuda técnica, refactor, tests y documentación. No se pospone. |
| **R-PROC-8** | Un cliente real desde el día 90 | Un design partner real usando el sistema en producción para algo, como defensa contra la deriva de visión. |

## 2.3 Reglas de producto (R-PROD)

| # | Regla |
|---|---|
| **R-PROD-1** | Nada se llama "AI-powered" si no es AI-nativo. |
| **R-PROD-2** | Personalización del usuario (conversacional) antes que personalización por consultoría técnica. |
| **R-PROD-3** | La complejidad se esconde, no se elimina (fiscalidad, crypto, etc. invisibles para el usuario). |
| **R-PROD-4** | Reversibilidad por defecto: el usuario deshace cualquier acción (suya o de un agente) en un plazo configurable (default 30 días). Co-requisito del agentic. |
| **R-PROD-5** | Transparencia de la IA: toda acción de un agente queda registrada (prompt, herramientas, datos, decisión, humano que aprobó) y es explicable en lenguaje natural. |
| **R-PROD-6** | Micro-Apps aisladas y resiliencia offline en arranque frío: una empresa con 1 sola micro-app opera sin ruido ni bloqueos, y una sesión autenticada sobrevive a recarga (`F5`) sin red. |

## 2.4 Árbol de decisión cuando hay dudas

1. ¿Viola una regla inviolable (§2)? → No se hace.
2. ¿Sirve a alguno de los dos pilotos en su operación real? → Si no, probablemente no entra al MVP (ver [§1.4](#14-los-dos-negocios-piloto-el-mvp-se-define-por-ellos)).
3. ¿Existe ya infraestructura que lo resuelve? → Reutilizar, no duplicar (ver mapa de infraestructura del Integration Hub / finanzas).
4. ¿Aumenta el alcance sin cerrar un flujo? → Cerrar el flujo primero.
5. Cuando un agente proponga algo razonable que incomoda → escalar a revisión humana (R-PROC-3).

## 2.5 Gate de cierre (Definition of Done) — obligatorio

Ningún feature, fix o cambio está **terminado** hasta pasar el gate de cierre: **build
verde, tests verdes, revisión de seguridad, revisión de bugs, revisión de gaps y cero deuda
técnica nueva** (o un CTF fechado). El objetivo es que **cada avance quede 100 % sólido y no
haya que retroceder**.

El gate completo, con comandos y checklists, es de lectura obligatoria para todo agente y
vive en **[`docs/DEFINITION_OF_DONE.md`](DEFINITION_OF_DONE.md)**. La puerta de entrada para
agentes es **[`CLAUDE.md`](../CLAUDE.md)** (y `AGENTS.md`) en la raíz del repo.

---

# 3 — Arquitectura técnica

## 3.1 Stack tecnológico

**Backend**
| Componente | Tecnología | Estado |
|---|---|---|
| Framework | Django 5.2 + Django REST Framework 3.18 | ✅ |
| Auth | SimpleJWT (access en body, **refresh en cookie httpOnly**) | ✅ |
| Base de datos | PostgreSQL (único, sin SQLite) | ✅ |
| Tareas async | Celery 5.6 + Redis 7 (broker) | ✅ |
| Scheduler | django-celery-beat (DatabaseScheduler) | ✅ |
| Resultados Celery | django-celery-results (PostgreSQL) | ✅ |
| Storage archivos | django-storages + boto3 → MinIO/S3 (toggle `USE_S3`) | ✅ |
| Event store | `integration_hub.EventoOutbox` (PostgreSQL `SKIP LOCKED`) / `apps/core/events.py` (fallback a log en prod sin `confluent_kafka`; Redpanda opcional en dev) | ✅ |
| MCP runtime | FastMCP (`mcp==1.30.0`) — **109 tools** (18 core + 91 en 24 módulos `apps.*.mcp`) | ✅ |
| Agentes IA | `LLMGateway v2` multiproveedor (`anthropic` + `_OpenAICompatAdapter` sobre `httpx`, `ADR-017`) + BYO-Key + Auto-Mejora + Omni Studio IA L0–L4 | ✅ |
| PDF | ReportLab (activo); membrete corporativo SSRF-safe; WeasyPrint evaluado (ADR/A-019) | ✅ |
| Monitoreo | Sentry (`sentry-sdk[django]`) en `settings_prod.py` | ✅ |
| Rate limiting | django-ratelimit (login) + nginx (prod) | ✅ |
| Calidad | pytest + pytest-cov (`--cov-fail-under=92`), `diff-cover ≥95%`, `ruff`, `bandit`, `semgrep`, `mypy --no-incremental` bloqueante en **14 apps críticas**, mutation nightly (mutmut) | ✅ |

**Frontend**
| Componente | Tecnología | Estado |
|---|---|---|
| Framework | React 19 + TypeScript estricto | ✅ |
| Build | Vite | ✅ |
| UI | MUI v7 (**única librería UI permitida**, sin wrappers propios) | ✅ |
| Routing | React Router v7 (rutas por dominio en `src/routes/`) | ✅ |
| Estado servidor | TanStack Query v5 (`useQuery`/`useMutation`; nada de `useEffect`+fetch) | ✅ |
| Estado global | Context API (`AuthContext`, `SidebarContext`) | ✅ |
| i18n | react-i18next (es/en) | ✅ |
| PWA | vite-plugin-pwa | ✅ |
| Validación formularios | react-hook-form + zod (`src/schemas/`) | ✅ |
| Tests | Vitest + Testing Library (gate cobertura 83% statements / 85% lines) | ✅ |

**Infraestructura**
| Componente | Estado |
|---|---|
| Docker Compose dev (`docker-compose.yml`) | ✅ db, redis, backend, frontend, celery_worker/beat, minio, redpanda + console |
| Docker Compose prod (`docker-compose.prod.yml`) | ✅ + nginx reverse-proxy con rate limit y headers de seguridad (topología self-hosted) |
| **Deploy Railway (topología activa)** | ✅ `backend/Dockerfile` (con appuser non-root) + `frontend/Dockerfile.prod` + `frontend/nginx.conf` (Railway termina TLS upstream). PRs #3, #4, #5 — 2026-06-01 |
| CI/CD | ✅ GitHub Actions (`.github/workflows/ci.yml`): jobs backend, frontend, agent-eval |
| Monitoreo APM | ⚠️ Sentry configurado; Prometheus/Grafana pendiente |
| Backup automático PostgreSQL | ⚠️ `backup.yml` (pg_dump diario → S3) existe pero **se omite en silencio si falta el secret `BACKUP_DB_HOST`** — verificar secret + restore probado (GAP-4-bis, Plan 05 P1-7) |
| SSL automático (Let's Encrypt) | ⚠️ Railway: TLS upstream automático (cubierto). Self-hosted: diferido (GAP-5) hasta que el negocio justifique la migración |
| Security headers en nginx (Railway) | ✅ hecho — Django prod + nginx con CSP (ver `docs/planes/05-seguridad-hardening.md` #3) |

## 3.2 Estrategia multi-tenant

**Decisión (ADR-002):** Single Database + Row-Level Tenancy. Todo modelo de negocio tiene `id_empresa`. Migración futura a schema-per-tenant posible sin cambiar modelos (>500 tenants).

Reglas obligatorias: ver **R-CODE-1**. Excepción documentada: catálogos globales (`Moneda`, `Permiso`, `MetodoPago` genérico).

## 3.3 Convenciones del modelo de datos

```python
# apps/core/base_models.py — librería de modelos abstractos
TimeStampedModel       # fecha_creacion (auto_now_add) + fecha_actualizacion (auto_now)
SoftDeleteModel        # activo + soft_delete()/restore()/hard_delete()
IntegrationFieldsMixin # referencia_externa + documento_json
OmniBaseModel          # TimeStampedModel + SoftDeleteModel (combo estándar)
TenantModel            # OmniBaseModel para entidades tenant-aware
```

- **PK:** `UUIDField(primary_key=True, default=uuid7)` (R-CODE-5).
- **Unicidad:** `unique_together = ['id_empresa', 'campo']`, nunca `unique=True` global (rompe multi-tenancy).
- **Dinero:** `DecimalField` (R-CODE-4).
- **Relaciones polimórficas:** `id_entidad_origen` (UUID) + `modelo_origen` (str, ej. `'ventas.Pedido'`). No se usa `ContentType` de Django.

## 3.4 API design

- **Base URL:** `/api/...` (por app). Auth: `Authorization: Bearer <access>`.
- Respuesta paginada DRF estándar (`count`, `next`, `previous`, `results`); el frontend normaliza con `toList()`/`toCount()`.
- Errores: `{ "error": CODIGO, "message": ..., "details": {...} }`. En 500, **nunca** se filtra `str(e)` al cliente (R-CODE-8); se loguea con `logger.exception`.
- Swagger/ReDoc solo accesibles con `DEBUG=True`.

## 3.5 Primitivas AI-nativas (el moat del producto)

| Primitiva | Dónde | Qué hace |
|---|---|---|
| **Event store** | `apps/core/events.py` + `apps/eventos/` | `build_event()` + `integration_hub.EventoOutbox` (PostgreSQL `SKIP LOCKED`); en producción degrada a modo log cuando no está `confluent_kafka` (`confluent-kafka` vive solo en `requirements-dev.txt`). **Nunca rompe la transacción de negocio**. |
| **MCP runtime** | `apps/core/mcp_server.py` + 24 módulos `apps/<modulo>/mcp.py` | Servidor FastMCP (`mcp==1.30.0`) con auto-discovery (`_DISCOVERED_TOOLS`): **109 tools** (18 core + 91 por módulo). Comando `python manage.py run_mcp_server`. |
| **Capability tokens** | `apps/core.CapabilityToken` | Tokens con `scopes` (ej. `cxc:read`), expiración, `comodin_autorizado` y auditoría de uso. Toda tool MCP valida scope + tenant + módulo activo. |
| **Agentes e IA v2** | `apps/core/llm_gateway.py` + `apps/agentes/` | `LLMGateway` multiproveedor (`anthropic` + `httpx` OpenAI-compat), `ProveedorLLMEmpresa` (`BYO-Key`), bucle de auto-mejora (`LeccionAgenteEmpresa` + `DiagnosticadorAutoMejora`), `AgenteDefinicion` L2, `OmniAgente` (**SOMBRA / SUGERENCIA / AUTONOMO**) y `PrediccionAgente`. |
| **Eval suite** | `tests_eval/` | Casos dorados con `precision@1 ≥ 80%` en CI (cobranza y reorden). |
| **Omni Studio IA & DSL** | `apps/personalizacion/` | DSL declarativo de 6 primitivas (`PersonalizacionRuntimeMixin`, `EntidadInstanciaViewSet`) + **Omni Studio IA** L0–L3 (`PropuestaCambioERP` con preview/diff/rollback) + puente `L4_SPEC` firmado hacia `fabrica-software`. |
| **Integration Hub** | `apps/integration_hub/` | Punto único para toda conexión externa (`ADR-003`): Odoo XML-RPC, Google Sheets, `GenericRestConnector`, `EventoOutbox`, webhooks entrantes (`/webhooks/<uuid>/entrante/`) y SyncEngine. Absorbió la antigua app `integracion_b2b`. |

### Niveles de autonomía de agentes
1. **Sombra:** el agente predice y se guarda la predicción; no toca datos. (Estado actual de los agentes.)
2. **Sugerencia:** el agente propone, el humano acepta/rechaza en UI (`SugerenciasWidget`).
3. **Autónomo:** el agente ejecuta dentro de límites (umbral de confianza, máx. acciones/día), siempre reversible (R-PROD-4) y transparente (R-PROD-5).

## 3.7 Arquitectura de localización (l10n de dos capas)

> **Principio rector:** el ERP es internacionalizable por diseño. Venezuela es la **primera** localización, no la única ni la base. Nada específico de un país se incrusta en el núcleo: vive en un **paquete de localización** que se activa/desactiva por empresa según su país de operación.

### Dos planos ortogonales

- **i18n (internacionalización):** idioma y formato (es/en/pt; formatos de fecha, número y moneda). Ya implementado parcialmente con react-i18next. Es presentación, no comportamiento.
- **l10n (localización):** **comportamiento** específico de país. Es la arquitectura que se describe aquí.

### Cada localización tiene DOS capas

Una localización (ej. `l10n_ve`) se divide explícitamente en dos capas independientes que se activan por separado:

**Capa A — Regulatoria / Legal (obligatoria por ley del país)**
Lo que el Estado exige. Si cambia la ley, cambia esta capa.
- **Fiscal:** impuestos (IVA general/reducido/exento, IGTF), retenciones (IVA 75%/100%, ISLR), condición de agente de retención, alícuotas.
- **Documentos legales:** factura fiscal (número de control, RIF emisor/receptor, pie legal), notas de crédito/débito, comprobantes de retención.
- **Libros y declaraciones:** Libro de Compras / Libro de Ventas formato SENIAT (TXT + PDF), períodos fiscales, declaraciones mensuales.
- **Contabilidad:** plan de cuentas sugerido y mapeos contables del país.
- **Nómina legal:** parámetros LOTTT (utilidades, vacaciones, antigüedad, bono vacacional), aportes/deducciones (SSO, FAOV, INCES, RPE, ISLR), pagos parafiscales (Alcaldía, INCES, Aseo Urbano, SENIAT, SSO).

**Capa B — Dinámica de mercado (tropicalización; no es ley, pero la operación real la exige)**
Lo que la realidad económica del país obliga aunque ninguna ley lo pida. Es el conocimiento de negocio que diferencia a Omni de un ERP importado.
- **Multimoneda real:** VES/USD/USDT simultáneas; precios en cualquiera; totales convertidos a la moneda base.
- **Doble tasa en cada operación:** oficial (BCV) + custom/paralela. **Cada movimiento registra su equivalente en USD a tasa oficial y a tasa real** (campos tipo `tasa_bcv`/`monto_usd_bcv` + `tasa_real`/`monto_real_usd`). Tasas multi-fuente: cascade BCV (dolarapi → exchangedynamic → scrape bcv.org.ve con workaround SSL) + Binance P2P (promedio 5 BUY + 5 SELL). Pares `USD_VES`, `EUR_VES`, con tasa en fecha histórica.
- **Métodos de pago mixtos venezolanos:** efectivo VES/USD, Pago Móvil, transferencia VES/USD, Zelle, USDT (TRC-20), datáfono, divisas en efectivo.
- **Pagos de terceros** (dinámica clave por restricciones de USD): un pago se recibe/emite a través de la cuenta de un proveedor. Acciones: **abonar** (reduce CxP del proveedor como pago en USD), **solicitar reintegro** (CxC contra el proveedor, con comisión opcional y asiento contable), **asociar proveedor** a un cobro originado en caja. Aplica a **Zelle de terceros** y a **nómina/proveedores de terceros**.
- **Cambios de divisa:** operación de conversión moneda→moneda con doble registro (egreso + ingreso) y asiento contable.
- **Ventas con / sin factura:** control de lo facturado vs. no facturado (realidad de la informalidad gestionada).
- **Ventas en etapas:** adelanto (ej. 50%) + saldo contra entrega/despacho.
- **Fraccionamiento de lotes, descuentos y promociones por volumen.**
- **Libro maestro de flujo de caja** ("maestro de operaciones"): ledger unificado que normaliza ingresos/egresos de **todos** los orígenes (ventas, compras, nómina, gastos, pagos fiscales, cambios de divisa, Zelle de terceros) con su doble equivalencia en USD. Es la vista real de caja que el dueño necesita.

### Mecanismo de activación

- `Empresa.pais` (ISO 3166) determina qué localización aplica.
- Flags independientes por capa: `localizacion_legal_activa` y `localizacion_mercado_activa` (granularizables vía DSL en `configuracion_motor`). Una empresa venezolana formal activa ambas; una bodega informal podría activar solo la Capa B; una empresa de otro país, ninguna de las dos venezolanas.
- **Empresa NO venezolana → el core opera genérico:** una moneda, factura simple, métodos de pago estándar, sin IGTF, sin doble tasa, sin pagos de terceros. La UI, la API y los agentes muestran/ocultan capacidades según las capas activas.

### Implementación recomendada (strangler fig, sin big-bang)

- **`apps/localizacion/`** — framework base: registro de localizaciones, resolución por empresa, definición de **puertos/interfaces** neutrales que el core invoca: `MotorImpuestos`, `GeneradorDocumentoLegal`, `CalculadoraNomina`, `ProveedorTasas`, `MetodosPagoLocales`, `LibroLegal`.
- **`apps/localizacion_ve/`** — app de localización Venezuela (antes llamada `vzla_localizacion`). Implementa los puertos para Venezuela (Capa A y Capa B). La lógica VE hoy dispersa (`apps/fiscal`, detección de IGTF en `apps/ventas`, métodos de pago IGTF, libros SENIAT, conector `tasas_ve` del Hub) se **migra gradualmente** hacia aquí dejando el core agnóstico. No se reescribe de golpe.
- **Futuras localizaciones** (Colombia DIAN/CUFE, México SAT/CFDI, Ecuador SRI, Perú SUNAT) son paquetes nuevos que implementan los mismos puertos. Ninguna toca el core.
- **Regla desde hoy:** todo módulo nuevo con lógica país-específica debe entrar por un puerto de localización, no hardcodear Venezuela. Esto evita aumentar el acoplamiento mientras se completa la extracción.

> Decisión formalizada en **[ADR-007](decisions/ADR-007-arquitectura-localizacion-dos-capas.md)** (aceptado 2026-06-01). Implementación actual: `apps/localizacion` (framework/registry, app instalada) + `apps/localizacion_ve` (paquete de adapters consumido vía el registry; **no** es app Django instalada).

## 3.8 Decisiones arquitectónicas (ADRs)

| ADR | Decisión | Estado |
|---|---|---|
| ADR-001 | PostgreSQL en servidor + offline-first en 3 niveles en clientes | ✅ |
| ADR-002 | Arquitectura modular + estrategia wedge (entrar por un dolor agudo) | ✅ |
| ADR-003 | Integration Hub centralizado con MCP bidireccional | ✅ |
| ADR-004 | Stack de agentes: Anthropic SDK directo (histórico; **reemplazado por ADR-017**) | 🔁 Reemplazado |
| ADR-005 | DSL de personalización declarativo (no JSON Schema/Pydantic/parser propio) | ✅ |
| ADR-006 | Asientos contables automáticos (R-CODE-11; **enmendado por ADR-016**) | 🔁 Enmendado |
| ADR-007 | **Arquitectura de localización de dos capas (legal + mercado), activable por empresa** | ✅ Aceptado 2026-06-01 |
| ADR-008 | Monorepo de clientes + shells mobile/desktop (histórico; **reemplazado por ADR-018**) | 🔁 Reemplazado |
| ADR-009 | Separar `cuentas_por_cobrar` (ledger) de `cxc` (cobranza IA) | ✅ Aceptado 2026-06-01 |
| ADR-010 | Extensibilidad y marketplace de extensiones | ✅ Aceptado 2026-06-12 |
| ADR-011 | Servicios hermanos / fábricas | ✅ Aceptado 2026-06-12 |
| ADR-012 | Modelo transaccional de venta POS offline | ✅ Aceptado / Implementado |
| ADR-013 | Subproyecto `cxc_lubrikca` como app dedicada y aislada (**acotado por ADR-019**) | ✅ Aceptado 2026-06-27 |
| ADR-014 | Omni Connect (tarjetas NFC + CRM ligero) como módulo dentro de Omni | ✅ Aceptado 2026-11-13 (Plan 07 `S1`–`S12` 100% completado: `#261`, PR-26..PR-30) |
| ADR-015 | Omni Tareas (`apps/tareas`) — ejecución operativa, minutas IA y proyectos nativos | ✅ Aceptado 2026-11-16 (PRs #286–#287) |
| ADR-016 | Contabilidad opcional en Micro-Apps Standalone (enmienda R-CODE-11 / ADR-006) | ✅ Aceptado 2026-12-02 |
| ADR-017 | Stack IA-Native v2 — Multiproveedor, Auto-Mejora y Omni Studio IA L0–L4 | ✅ Aceptado 2026-12-02 |
| ADR-018 | Shells unificados PWA/Electron/Capacitor y Shell único dinámico | ✅ Aceptado 2026-12-02 |
| ADR-019 | Aislamiento y gobierno de extensiones verticales L4 (acota ADR-013) | ✅ Aceptado 2026-12-02 |

---

# 4 — Estado actual real del proyecto

> **Foto verificada contra `main` el 2026-12-11** (sobre la base auditada
> el 2026-06-21 en [`docs/AUDITORIA_2026-06-21.md`](AUDITORIA_2026-06-21.md), incorporando el
> cierre completo de Planes `06–11` (`#288–#377`) y **Plan 12 Olas A–E (`#379`, `#386`, `#387`, `#388` + Ola E)**:
> paridad operativa venezolana de calle SENIAT/IAE/IGTF 3 modos/diferencial cambiario/Fecha Valor BCV, logística de galpón `Cajas + Unidades` + Chofer QR+PIN + Mapa TMS Leaflet/OSRM, coexistencia dual retrocompatible Odoo 18 / Odoo 20 GS360 en solo lectura, Motor Universal de Reportes Dinámicos IA + Suscripciones y la 30.ª micro-app **Academia Omni 360** In-App).

## 4.1 Estado actual

- **Build y superficie:** `manage.py check` sin issues · `makemigrations --check --dry-run` sin drift · `mapa_superficie --check` bloqueante en CI (**358 ViewSets/Views**, **326 modelos**, **113 tools MCP**, **28 tareas Celery**, **22 commands**).
- **Tests y calidad backend:** suite por capas en `backend/tests/` (`unit`, `api`, `integration`, `tenant`, `security`, `e2e`, `bots_ingest`, `cxc_lubrikca`, `tareas`). Ratchet `--cov-fail-under=92` + `diff-cover ≥95%` vs `origin/main`, `ruff`, `bandit`, `semgrep` y `mypy --no-incremental` bloqueante en **14 apps críticas**.
- **Tests y calidad frontend:** Vitest + Testing Library (`vite.config.ts` ratchet `statements: 83`, `lines: 85`, `services >= 91%`), `decimal.js`, `npm run check:api-drift`, `npm audit --audit-level=high` (`0` CVEs, `axios` retirado), `manualChunks <350 KB` y Playwright E2E bloqueante en CI (`ubuntu-24.04`).
- **Apps y micro-apps:** **43 apps Django instaladas** bajo `apps.*` (`config/settings_base.py`) + `localizacion_ve` como paquete de adapters (**44 paquetes en `backend/apps/`**); **30 micro-apps** configurables en `CATALOGO_MICRO_APPS` (`Empresa.modulos_activos`, incluyendo `academia` — **Academia Omni 360**).
- **RLS PostgreSQL (`CTF-012` — operativo en código, `staging` y `production`):** **248 tablas** tenant cubiertas en `rls.RLS_TABLES` (100 % de las aplicables, más 2 exclusiones documentadas), rol no-superusuario `omni_app` y `RLS_ENABLED=True` activos en código/`entrypoint.sh`, Railway `staging` y Railway `production` (`@main`); resta únicamente migrar el job CI de PostgreSQL a un usuario no-superusuario sin `SET ROLE`.
- **Plan 11 — Blindaje Total, Paridad ERP, Micro-Apps e IA-Native v2 (✅ Olas 0–8 completadas, `#365`–`#376` + Ola 8):**
  - **Ola 0 (`#365`):** Enmiendas `R-CODE-11..13`, `R-PROD-6` y `ADR-016..019`.
  - **Ola 1 (`#366`):** Blindaje P0 de seguridad (hash passwords, `UsuariosViewSet`, RBAC `HasGranularAccess` real, cookies/MFA/CapabilityToken, proxy IP, `settings_prod` fail-closed, anti-SSRF, subida segura S3, `portal_cliente`/`views_tms`/`mcp_server`, CI y Railway `staging` con `omni_app` + `RLS_ENABLED=True` + S3).
  - **Ola 2A (`#367`):** Flujo Día 1 (`/signup` con `Plan` + `MetodoPago` seed + Admin empresa + SMTP + KPIs reales + `402` UI), SoD en `gestion_aprobaciones`, `search_fields`, DMS ACL y `servicio_cliente` FKs.
  - **Ola 2B (`#368`):** Cierre R2R (inmutabilidad y asientos compuestos, cuadre trimonetario `0.01`, Libro Diario/Mayor/Flujo de Efectivo, NIC 21, Activos Fijos, Tesorería `1:N`/`N:1` + pre-conciliación + cambio divisa, retenciones CxC/CxP, Libro Ventas y Declaración IVA SENIAT).
  - **Ola 2C (`#369`):** Cierre O2C & POS (`DetalleFacturaFiscal` + `tasa_cambio` + asiento único, POS atómico con `CajaFisica`/IVA/IGTF/vuelto/cierre ciego, unificación CxC, devoluciones con reverso COGS/anticipo/comisión, backorders, crédito y comisiones al cobro).
  - **Ola 2D (`#370`):** Cierre P2P, Inventario/WMS, MRP/WIP y Flota/TMS (IVA compras + 3-Way Match bloqueante + devoluciones + Landed Costs, FEFO, `ConversionUnidadMedida`, `SerialProducto`, `costo_promedio`, merma tránsito, BOM multinivel, MRP + WIP/variaciones, `ENTREGA_PARCIAL`/ePOD cobro y repuestos en Flota).
  - **Ola 2E (`#371`):** Cierre Hire-to-Retire (`control_asistencia` real, Salario Normal vs Integral, evaluador AST seguro de `ConceptoNomina.formula_calculo`, Vacaciones y Liquidación Art. 142/144/196 LOTTT, asiento multi-línea de nómina y dispersión bancaria TXT).
  - **Ola 3 (`#372`):** 29 Micro-Apps reales (`Empresa.modulos_activos` en router/Topbar/BottomNav/API/MCP/SaaS), desacople contable standalone (`ADR-016`), `despacho` standalone y conectores Multi-ERP + `EventoOutbox` + webhooks.
  - **Ola 4 (`#373`):** Offline-first en frío (`F5` 24 h), `domainOutbox` unificado (POS, Cobranza, Portal Conductor, Inventario, Escáner) y `SyncConflictDialog` en `AppLayout`.
  - **Ola 5 (`#374`):** Desacople multi-país (`ValidadorFiscal` por país, `GEN/CO/MX/ES/US/VE`, `pdf_membrete` dinámico, `NominaDual` vía `l10n`, Plan IFRS genérico) e `i18n` (`es`/`en` con selector visible).
  - **Ola 6 (`#375`):** IA-Native v2 (`LLMGateway` multiproveedor sobre `httpx`, `ProveedorLLMEmpresa` BYO-Key, `LeccionAgenteEmpresa` + `DiagnosticadorAutoMejora`, `PersonalizacionRuntimeMixin`, `EntidadInstanciaViewSet`, `AgenteDefinicion` L2, **Omni Studio IA** L0–L3 con preview/rollback + puente `L4_SPEC` a `fabrica-software`).
  - **Ola 7 (`#376`):** Adelgazamiento y calidad (`npm audit` `0` CVEs `high+`, retiro de `axios`, `pre-commit` y `confluent-kafka` fuera de `requirements.txt`, retiro de `integracion_b2b` y agente duplicado, `BaseReadOnlyViewSet` en CxC/CxP, paginación/N+1/Decimal puro/`api.ts` genérico/`manualChunks <350 KB` y `mypy` bloqueante en 14 apps).
  - **Ola 8:** Cierre documental (`README.md`, `PLAN_MAESTRO_UNICO.md`, `ARQUITECTURA_BACKEND.md`, 7 READMEs faltantes de apps, `mapa_superficie` con 109 tools MCP, enlaces verificados y actualización de `CTF-008`, `CTF-010` y `CTF-012`).
- **Plan 12 — Paridad Operativa Venezolana de Calle, Conector Dual Odoo (18 / GS360 v20), Reportes Dinámicos IA y Academia Omni 360 (✅ Olas A–E completadas):**
  - **Ola A (`#379`):** RIF Módulo 11 oficial SENIAT (`V/E/J/P/G/C`), `numero_control` propio en `NotaCreditoFiscal`, ISLR Decreto 1.808 (87 códigos oficiales `001..087`, `UnidadTributaria` RLS, Tarifa N° 2, XML `ISO-8859-1`), PWA `PortalConductorPage` (`ENTREGA_PARCIAL` + compresión `<canvas>`) y Conector Dual Retrocompatible Odoo 18 / Odoo 20 GS360 (`fields_get()` cacheado, **solo lectura**).
  - **Ola B (`#386`):** Retenciones Municipales IAE multi-alcaldía por `Sucursal` + TXT/CSV, Diferencial Cambiario Realizado con emisión atómica de `NotaDebitoFiscal`/`NotaCreditoFiscal` e IVA proporcional, IGTF 3 modos + `fecha_valor_banco` + `CxC S/Ret`, Retenciones IVA quincenales agrupadas + ARC anual PDF, Tasas BCV `USD`/`EUR` con `Fecha Valor` viernes→lunes y Auto-Split de facturas en formas libres.
  - **Ola C (`#387`):** Conversión logística `Cajas + Unidades` (`unidades_por_caja`), 2 PDFs de `RutaDespacho` (Manifiesto con triple firma/QR/SADA + Consolidado SKU `Code128`), validación preventiva chofer/flota, acceso ligero chofer QR + Cédula + PIN 6 dígitos con lockout, devoluciones en puerta (180 días), guarda GPS anti-deriva y Mapa TMS Leaflet/OSRM offline.
  - **Ola D (`#388`):** 7.ª primitiva declarativa `reportes` en `apps/personalizacion` (`Omni Studio IA`) sobre Safe ORM Query Builder + fórmulas AST cerradas (sin `eval`), 4 exportadores binarios (`XLSX`/`PDF`/`CSV`/`XML` con blindaje CWE-1236), portabilidad JSON y `SuscripcionReporte` ejecutada por Celery Beat cada 15 min.
  - **Ola E:** 30.ª micro-app `apps/academia` (**Academia Omni 360** In-App) con 6 rutas por rol/`modulos_activos`, 4 simuladores sandbox 100 % en memoria, misiones reales Día 1 verificadas en servidor bajo RLS, examen final anti-trampa, Certificado PDF ReportLab, gate opcional `exigir_certificacion_pos` en apertura de sesión POS, tools MCP y tablero gerencial.
- **Offline-first (`CTF-008`):** cierre técnico completo (`#335` + Ola 4 `#373`); resta únicamente la condición operativa #4 (pruebas reales de campo 8–24 h sin red).
- **Plan B (Multiplataforma, `CTF-010`):** `.github/workflows/package.yml` operativo para Windows/Linux/Android sobre shell unificado (`ADR-018`); pendiente firma EV/keystore y validación final de auto-update (lead time externo del owner).

## 4.2 Módulos — estado verificado (`develop` post-Plan 11 Olas 0–8)

**✅ REAL_DONE (código + tests + UI verificados en disco)**

- **Núcleo/plataforma e IA:** `core` (Empresa/Sucursal/Usuario/Rol/Permiso/Contacto/CapabilityToken/Notificacion/LLMGateway v2/idempotency/rls/MCP server/event store/`uuid7` monótono), `configuracion_motor`, `auditoria`, `saas` (`SAAS_FAIL_CLOSED`, `/signup`, `402` UI), `integration_hub` (Odoo XML-RPC con perfil dual retrocompatible Odoo 18 / Odoo 20 GS360 + Google Sheets + `GenericRestConnector` + `EventoOutbox` + webhooks entrantes + SyncEngine + Celery + MCP; absorbió `integracion_b2b`, retirada en Ola 7 `#376`), `personalizacion` (DSL runtime 7 primitivas incl. `ReporteDinamico`/`SuscripcionReporte` + Omni Studio IA L0–L4), `academia` (**Academia Omni 360** In-App con 6 rutas por rol, simuladores sandbox, misiones ORM, examen anti-trampa, Certificado PDF y gate POS), `agentes` (LLMGateway multiproveedor, `ProveedorLLMEmpresa`, auto-mejora `LeccionAgenteEmpresa`/`DiagnosticadorAutoMejora`, `AgenteDefinicion` L2, `ConsumoLLM`, eval suite + UI), `notificaciones` (+ Chatter/WhatsApp + UI), `gestion_documental` (+ ACL por rol/empresa + UI), `migracion_datos` (importadores + Migrador 1-Click con autodetección dual Odoo 18 / GS360).
- **Ciclo comercial:** `ventas` (Cotización→Pedido→NotaVenta→FacturaFiscal→NC/devoluciones, listas de precio + comisiones, integrado stock+IVA/IGTF+asiento+CxC), `inventario` (kardex, valoración FIFO/Promedio, COGS, stepper de operaciones, lotes, reabastecimiento, datos maestros + UI), `almacenes` (Almacen/UbicacionAlmacen, transferencias inter-almacén + UI), `compras` (`RequisicionCompra`→`RFQ`→`OfertaProveedor`→`OC`→Recepción→FacturaCompra + aprobaciones SLA + asientos; UI aprovisionamiento), `gestion_aprobaciones` (etapas por monto/rol/usuario/depto + UI), `crm` (Cliente/Contacto/Dirección + `Pipeline`/`Etapa`/`Lead`/`Actividad` + dedup/anonimización/conversión + Kanban `/crm/pipeline` + MCP), `connect` (Plan 07 `S1`–`S12` ✅ 100%: perfil público `/c/:slug`, vCard, leads con consentimiento, outbox Odoo `crm.lead`, analíticas + retención Beat, tarjetas NFC + QR SVG/PNG, agentes IA con `gestion_aprobaciones` + UI `/connect/{perfil,tarjetas,analiticas}`), `proveedores` (RIF + UI), `finanzas` (`Moneda`/`MonedaEmpresaActiva` con `es_moneda_referencia`/`TipoTasaCambio`/`services_trimonetario`, `MetodoPago`/`Pago`/`AsignacionPago` N:M/`PagoTercero`/Cajas/`TasaCambio`/FX/MCP + UI), `fiscal` (IVA/IGTF config-driven, Libros SENIAT TXT+PDF, cierre período, pagos parafiscales + UI), `contabilidad` (DiarioContable, PeriodoContable, reversión atómica, cierre ejercicio, P&L/Balance/Mayor, `generar_asiento()` en `@transaction.atomic`, R-CODE-11, FK usuario).
- **Cobranza, tesorería y operación:** `cuentas_por_cobrar` (`BaseReadOnlyViewSet`, abono atómico con lock+tope, aging 5 tramos, scoring, PDF), `cuentas_por_pagar` (`BaseReadOnlyViewSet`, abonos con write-guard, aging, diferencia cambiaria), `cxc` (GestionCobranza, AcuerdoPago/CuotaAcuerdo, agente IA SSE sobre `LLMGateway`), `cxc_lubrikca` (Fases 0–6 + standalone staging, gateado por `ADR-019`), `banca_electronica` + `tesoreria` (cuentas consolidadas, conciliación `1:N`/`N:1` con lock, `OperacionCambioDivisa`, ingesta extractos VE + pre-conciliación humana), `tareas` (Kanban/minutas/recurrencia/escalación/MCP), `activaciones` (+ Google Calendar), `bots_ingest` (flota + CapabilityToken + push borrador Odoo 7 tipos).
- **Logística y flota patrimonial:** `despacho` (máquina de estados, TMS IA, Guía SENIAT, Delivery Externo, Torre GPS, ePOD móvil con cobro, PDF + UI), `flota` (micro-app desacoplada compatible ERP externo o ligada a `despacho`: unidades, odómetro, combustible, mantenimientos + repuestos ligados a Gastos/CxP, documentos con alertas Beat, choferes, TCO por unidad, MCP + UI `/flota`).
- **Localización (framework + multi-país):** `localizacion` instalada (`ValidadorFiscal` + puertos ABC + `NoOp` + `PLAN_CUENTAS_IFRS_GENERICO` + registro `GEN`/`CO`/`MX`/`ES`/`US`/`VE` + `GET /api/localizacion/estado/` + MCP `localizacion_estado_empresa`). `localizacion_ve` **6/6 puertos ✅** (`MotorImpuestosVE`, `GeneradorDocumentoLegalVE`, `CalculadoraNominaVE`, `LibroLegalVE`, `ProveedorTasasVE`, `MetodosPagoLocalesVE`). `eventos` (subsistema sin `models.py`). `sync` (pull deltas + `POST /api/sync/push/` optimista + `POST /api/sync/push/ventas/`).

**✅ CERRADOS EN OLA 6 (`#333–#337`), PLAN 09–10 (`#318–#364`) Y PLAN 11 (`#365–#376` + Ola 8)**

- Plan 11 Olas 0–8 completas: seguridad P0 + `omni_app`/`RLS_ENABLED=True` en `staging` (`#366`), Día 1 + SoD (`#367`), R2R (`#368`), O2C/POS (`#369`), P2P/MRP/Flota (`#370`), Hire-to-Retire (`#371`), 29 Micro-Apps + `ADR-016` (`#372`), Offline-First `F5` 24h + `domainOutbox` (`#373`), Multi-País `GEN/CO/MX/ES/US/VE` + `i18n es/en` (`#374`), IA-Native v2 multiproveedor + Omni Studio IA (`#375`), Adelgazamiento `0` CVEs + `mypy` 14 apps + retiro `integracion_b2b` (`#376`), y Cierre Documental + actualización de CTFs (Ola 8).

## 4.3 Deuda técnica activa (verificada en código)

> Inventario estático actualizado en [`docs/tech-debt/INVENTORY.md`](tech-debt/INVENTORY.md).
> CTFs abiertos en [`docs/ctf/`](ctf/): **CTF-008** (cierre técnico completo `#335` + `#373`; falta únicamente condición operativa #4 campo 8–24 h), **CTF-010** (empaquetado CI operativo; pendiente firma EV/keystore Android + auto-update por lead time externo del owner) y **CTF-012** (operativo en código y `staging` con 236 tablas RLS + `omni_app` + `RLS_ENABLED=True`; pendiente activación en `production` y migrar el job CI a usuario no-superusuario sin `SET ROLE`).

- **Ítems exclusivos del `OWNER` / Operación real:** activar `omni_app` + `MIGRATIONS_DATABASE_URL` + `RLS_ENABLED=True` en Railway `production` (`RUNBOOK_RLS_ROL_APP.md`) y migrar el job CI de Postgres a usuario no-superusuario (`CTF-012`), cargar secrets `BACKUP_*` y probar restore (`P1-7`), branch protection en GitHub, firma de instaladores (`CTF-010`), carga de datos reales + pruebas campo `CTF-008 #4`, go-live `cxc_lubrikca` y aprobación humana del PR `develop → main`.

---

# 5 — Roadmap unificado

> **Reconciliación de marcos.** El proyecto se ha descrito con tres vocabularios distintos. Este es el mapeo único de aquí en adelante:
>
> | Marco | Equivalencia |
> |---|---|
> | "Fases 0–5" (Master Plan / AI-Native) | Hitos técnicos del producto |
> | "Bloques 1–3" (Founder Solo) | Hitos de negocio (la métrica que importa) |
> | "Sub-fases 1.A–1.J / Sesiones / M1–M10" | Unidades de ejecución |
>
> **A partir de ahora usamos los Bloques de negocio como guía maestra**, porque la métrica única (un negocio operando en producción) es lo que cierra cada bloque, no una checklist de features.

## 5.1 Dónde estamos

```
BLOQUE 1 — De idea a primer cliente piloto  [EN CURSO]
├── 1.A Fundación técnica .................... ✅ COMPLETO (Fase 0 cerrada)
├── 1.B Núcleo común parte 1 (catálogos,
│        inventario, multimoneda) ............ ✅ COMPLETO
├── 1.C Núcleo común parte 2 (ciclo comercial,
│        fiscal VE) ........................... ✅ COMPLETO
├── 1.D Núcleo común parte 3 (compras, CxP,
│        listas precios, reportes/PDF) ........ ✅ COMPLETO
├── 1.E Personalización + agentes (DSL,
│        agentes en modo sugerir) ............. ✅ COMPLETO (sombra/sugerencia)
│        + Cobranza Inteligente (apps/cxc) ..... ✅ COMPLETO (backend + frontend shippeado)
├── 1.F Distribuidora en producción .......... ⬜ SIGUIENTE HITO (software listo; falta datos+operación)
├── 1.G Específicos distribuidora (POS,
│        comisiones, devoluciones, despacho) ... ✅ software/POS offline + push optimista (`#335`) + `domainOutbox` (`#373`) listos; resta campo CTF-008 #4
├── 1.H Onboarding fábrica + BOM ............. 🔶 BOM/modelos/UI maestros hechos (`#244`); falta carga de datos reales
├── 1.I OF y costeo (manufactura) ............ ✅ software hecho (`costeo_real_orden`, `calcular_mrp`, `CostoProduccion`, UI `#235`/`#244`); falta operación
└── 1.J Estabilización ....................... ✅ AUTOMATIZABLE CERRADO (Plan 05/06 + Ola 6 `#333` + Plan 11 Olas 1 y 7 `#366`/`#376`); resta `OWNER` (`CTF-012` en prod/CI, `P1-7`)
```

**Conclusión:** El alcance técnico de Planes 0–11 (incluyendo **Plan 11 Olas 0–8**, `#365–#376` + Ola 8) está completado sobre `develop`, dejando únicamente los frentes operativos de pilotos (`1.F`, `cxc_lubrikca`, campo `CTF-008 #4`) y las acciones exclusivas del owner (`CTF-012` en `production` + usuario CI no-superusuario, `P1-7`, `CTF-010`, branch protection y aprobación humana del release `develop → main`).

## 5.1-bis Reglas de implementación autónoma

> Cómo un agente ejecuta un feature pendiente sin intervención humana salvo escalación.

1. **Unidad de trabajo = un feature** con criterio de done objetivo (un comando o test que pasa),
   no una fecha ni un sprint. Solo se marca DONE lo que un test/comando confirma en verde.
2. **Rama `feature/<slug>` / `fix/<slug>` / `docs/<slug>` desde `develop`**. Un cambio **nunca** salta directo a `main`.
3. **Antes de editar código:** consultar impacto y relaciones en el grafo local (`graphify query`, `graphify explain`, `graphify affected` cuando exista `graphify-out/graph.json`).
4. **PR en `draft` hacia `develop`** con el gate completo verde ([`DEFINITION_OF_DONE.md`](DEFINITION_OF_DONE.md)):
   build + tests + `/security-review` + `/code-review` + revisión de gaps + cero deuda nueva (o CTF fechado).
5. **Loop autónomo hacia `develop` (autorizado por el owner, 2026-11-17):** un agente revisor **independiente y distinto del autor** (`QA + Seguridad`) revisa el diff y emite dictamen **`APROBADO`** evidenciado en comentario del PR; con ese dictamen, el agente/orquestador **marca el PR `ready`**, espera que **100 % de los checks de CI estén verdes** y ejecuta el **merge a `develop`** (luego actualiza el grafo con `graphify update .`).
6. **Puerta de producción (`develop` → `main`):** exige **revisión y aprobación humana obligatoria del owner (`R-PROC-3`)**. Ningún agente marca `ready` ni mergea a `main` sin aprobación humana.
7. **Escalación a humano** solo tras **3 fallos** del mismo feature en CI/revisión, o si toca una acción
   exclusiva del owner (branch protection, secrets, RLS en prod, firma de apps, billing real).
8. **R-CODE/R-PROC son bloqueantes:** multi-tenant + test de aislamiento, Decimal, UUIDv7, soft delete,
   asiento automático, API-first (REST+MCP), sin secretos/`print`/`any`. Sin esto no hay merge.

## 5.2 Próximos pasos — roadmap consolidado hasta producto vendible

> **Consolidado 2026-06-10.** Esta sección absorbe y ordena TODO el trabajo pendiente declarado en:
> auditoría integral 2026-06-10, plan cero-dudas (Fases 4–5), planes 0/A/B/C/D/05 (`docs/planes/`),
> auditoría 2026-06-01 (su §11 frontend migra aquí como workstream F), CTFs abiertos y §5.2-bis/ter.
> Cada paquete = PRs pequeños y focales (R-PROC-2) que pasan el [gate completo](DEFINITION_OF_DONE.md).
>
> **Definición de "producto soñado listo para vender":** los workstreams P0 + 1.F + S1 + Q1 cerrados
> (seguro y operando con un cliente real) habilitan **vender a pilotos**; Bloque 2 (5+ clientes pagando,
> retención >70%) es el producto vendible a escala.

### P0 — Correcciones de auditoría 2026-06-10 — ✅ CÓDIGO CERRADO (2026-06-11)

> **Cierre 2026-06-11:** los 8 paquetes de código (P0-1…P0-8) están mergeados a `develop`
> con CI verde (PRs #64–#69, #72; extras #71 flaky-fix y #73 cierre de caja física).
> La auditoría se movió a `docs/auditorias/archivo/`. **Queda P0-9 (operativo, owner):**
> verificar el secret `BACKUP_DB_HOST` y probar un restore real.

Hallazgos verificados línea por línea — detalle y explotabilidad en
[`AUDITORIA_INTEGRAL_2026-06-10.md`](auditorias/archivo/AUDITORIA_INTEGRAL_2026-06-10.md). Orden por riesgo:

| # | PR (focal) | Contenido | DoD |
|---|---|---|---|
| P0-1 | `fix/finanzas-metodos-pago-tenant` | SEC-A1/A2/A3 + SEC-M2: quitar override de `get_object`, validar empresa destino contra `get_empresas_visible`, restringir `buscar_reutilizar` a `es_publico\|es_generico` con proyección de campos, `empresa` read-only en `MetodoPagoEmpresaActivaSerializer` | Tests cross-tenant: GET/POST con UUID/empresa ajena → 404/400; `buscar_reutilizar` no expone privados de terceros ni `documento_json`; gate completo verde |
| P0-2 | `fix/cxc-abonos-crud` | BUG-C1: `AbonoCxCViewSet` deja de ser CRUD libre — create delega en `registrar_abono` (atómico+lock+tope) validando tenant; update/delete bloqueados (anulación con proceso) | Test: abono por API actualiza saldo/estado; monto ≤0 o > saldo → 400; CxC ajena → 404; DELETE → 405 |
| P0-3 | `fix/finanzas-pagos-saldos` | BUG-C2 + BUG-A1: mover side-effects (TransaccionFinanciera + MovimientoCajaBanco + saldos) de `CajaFisicaViewSet` a un service invocado por `PagoViewSet`, con `transaction.atomic` + `select_for_update`; `transferencia_entre_cajas` atómica, con lock, validando monto>0, saldo y misma moneda | Test de integración: POST pago → transacción+movimiento+saldo correctos; POST caja física ya no 500; transferencia concurrente no pierde saldo; rollback total ante fallo a mitad |
| P0-4 | `fix/cxc-acuerdos-cuotas` | BUG-A2 + BUG-M3: acumular `monto_pagado` (no sobrescribir), `min_value` en monto, lock + check dentro de `atomic`, conversión de moneda pago→acuerdo, capear `generar_cuotas` al total y validar serializer (total>0, coherencia, tenant del FK `cxc`) | Tests: pagos parciales suman; doble pago concurrente → uno falla; 100 VES no saldan 100 USD; cuotas nunca exceden el total |
| P0-5 | `fix/ventas-cxc-duplicada` | BUG-A4: anular/reutilizar la CxC del pedido al facturar (no crear segunda); crear CxC en entrega de venta CONTADO con pedido no facturada (o decidir y documentar el flujo) | Test flujo crédito: 1 sola CxC por el total; test contado+pedido: CxC presente; `tests/e2e/test_e2e_ciclo_venta` sigue verde |
| P0-6 | `fix/serializers-fk-tenant` | SEC-M1 + SEC-B1 (sistémico): mixin que acota el queryset de toda FK tenant-aware a `get_empresas_visible`; extender guard TEST-1 a modelos "detalle" (FK a Empresa a 2 saltos) | Test paramétrico nuevo "POST con FK ajena → 400" sobre los ViewSets de escritura; guard estructural cubre detalle-ViewSets |
| P0-7 | `fix/fugas-y-comandos` | SEC-M3 + SEC-M4 + SEC-B2/B3: borrar/gatear `create_initial_data` (admin/admin123); `str(exc)`→mensaje genérico + `logger.exception` en integration_hub/cxc-agente/ventas/cuentas_por_cobrar; fix `fiscal/views.py:46` (`id__in`→`id_empresa__in`); validar `?empresa=` en `monedas_info` | Grep guard: 0 `str(exc)` en Responses; comando inseguro inejecutable en prod; tests de los 2 fixes puntuales |
| P0-8 | `fix/correctness-medios` | BUG-M1 (promedio nómina), BUG-M2 (N+1 saldos CxC → annotate), BUG-M4 (ventana de cierre de caja), BUG-M5 (lock en conciliación), BUG-A5 (eliminar código muerto `crear_transaccion_financiera_pago` o corregir la conversión + tests) | Tests unitarios de cada fix; aging sin N+1 (assertNumQueries) |
| P0-9 | Operativo (sin PR de código) | Sincronizar `develop` con `main` (6 commits); verificar secret `BACKUP_DB_HOST` y **probar un restore**; borrar `backend/db.sqlite3` y `sqlite-tools/` locales | `develop` == `main`; un backup nocturno real en S3 + restore documentado en runbook |

**DoD del workstream P0:** los 9 paquetes cerrados con gate completo; re-corrida de la suite de
aislamiento + los tests nuevos de FK-injection en verde; los ~30 bugs del backfill Fase 3 que
solapan con P0 quedan cubiertos y el resto triagéado en `docs/tech-debt/INVENTORY.md`.

### Orden maestro de Olas activas y pendientes (actualizado 2026-12-07)

```
P0 (✅ #64–#73) + UI/E2E sweep (✅ #215–#247) + Planes 05–10 (✅ #288–#364)
   ├─ Plan 11 — Blindaje Total, Paridad ERP e IA-Native v2 [✅ COMPLETADO]:
   │    • Ola 0 (#365): Gobernanza, reglas R-CODE-11..13 / R-PROD-6 y ADR-016..019
   │    • Ola 1 (#366): Blindaje P0 Seguridad, Proxy/SSRF/Archivos, CI y Railway staging (S3 + omni_app/RLS)
   │    • Ola 2A–2E (#367–#371): Día 1 + SoD + Cierre Funcional R2R / O2C-POS / P2P-MRP / Hire-to-Retire
   │    • Olas 3–5 (#372–#374): 29 Micro-Apps reales (ADR-016), Offline-First F5 24h + domainOutbox, Multi-País + i18n
   │    • Ola 6 (#375): IA-Native v2 Multiproveedor + Auto-Mejora + Omni Studio IA (fabrica-software)
   │    • Ola 7 (#376): Adelgazamiento (npm audit 0 CVEs, sin axios/integracion_b2b, mypy 14 apps, chunks <350 KB)
   │    • Ola 8: Cierre Documental, mapa_superficie (109 tools MCP), 7 READMEs, enlaces y actualización CTFs
   └─ Ítems operativos de Pilotos y Owner (no autónomos en producción):
        • 1.F Distribuidora en producción (datos reales + 30d operación + CTF-008 #4) + Go-live cxc_lubrikca
        • Owner: secrets BACKUP_* prod (P1-7), CTF-012 en production + usuario CI no-superusuario, firma apps (CTF-010), branch protection, promoción develop→main
```

### S1 — Seguridad residual (Plan 05) — detalle en [`planes/05-seguridad-hardening.md`](planes/05-seguridad-hardening.md)
- **✅ Cerrados (automatizables + staging):** `P1-1` throttling DRF global (`#84`), `P1-2` idempotencia pagos (`#86`), `P1-3` `django-axes` + política contraseñas (`#84`), `P1-4` revocación JWT (`#84`), `P1-5` auditoría inmutable, `P1-6` pasada IDOR, `P2-1` gateway LLM (`#99`), `P2-2`/`P2-3`/`P2-4`/`P2-6` (`#288–#302`), `P2-5` CSP Django (`#106`), `P3-1` (`#336`: `SAAS_FAIL_CLOSED` + `X-Empresa-ID` + `2FA/TOTP RFC 6238`), **Ola 1 (`#366`)** y la infraestructura RLS en código/staging (236 tablas con RLS + `omni_app` + `RLS_ENABLED=True` en Railway `staging`).
- [ ] **CTF-012 (parcial — pendiente `production` + CI no-superusuario):** operativo en código y `staging`; falta activación de `omni_app` + `RLS_ENABLED=True` en Railway `production` (owner) y migrar el job CI de Postgres a usuario no-superusuario sin `SET ROLE`.
- [ ] **P1-7 (acción owner):** secrets `BACKUP_*` del owner en GitHub Actions + restore probado (workflows `#96` listos).

### Q1 — Calidad "cero dudas" — detalle en [`audit/ESTADO_PLAN_CERO_DUDAS.md`](audit/ESTADO_PLAN_CERO_DUDAS.md)
- **✅ Cerrado:** backend ≥92 % + `diff-cover ≥95 %`, frontend >80 % (`statements: 83`, `lines: 85`), `eslint-plugin-security` (CTF-006), `decimal.js` en flujos monetarios (FE-HIGH-7), E2E Playwright bloqueante en CI (`ubuntu-24.04`), `trivy` CRITICAL + `schemathesis` + `npm audit --audit-level=high` (CTF-007).
- [ ] **Branch protection en GitHub — acción exclusiva del owner (Marco).**

### F — Workstream frontend (cerrado en barrido #215–#247 + Planes 07/08/09 + Ola 6 + Plan 11 Olas 3–7)
- **✅ Cerrado:** 16/16 FormPages en `react-hook-form` + `zod` (FE-CRIT-1), 15 apps + 9 sub-módulos con UI + `toList()` + E2E cross-módulo, `PosPage` offline + `domainOutbox` unificado + `F5` 24h (`#373`), UI resolución de conflictos `409 CONFLICTO_VERSION` (`#335`, `#373`), UI/flujo 2FA TOTP (`#336`), Kanban/consolas `Omni Connect` (`Plan 07`), UI `Plan 08`, Portales Independientes (`#347`), UI `Omni Studio IA` (`#375`) y `manualChunks <350 KB` sin `axios` (`#376`).

### Sub-fases 1.F–1.J (pilotos distribuidora y fábrica)
- **1.F Distribuidora en producción:** software listo; resta carga de datos reales de la distribuidora, configuración fiscal real y 30 días continuos de operación.
- **1.G Específicos distribuidora:** despacho, NC, comisiones, POS offline FE, push optimista general (`#335`) y `domainOutbox` + sesión en frío `F5` 24h (`#373`) listos; resta únicamente la verificación de campo 8–24h sin red (`CTF-008 #4`).
- **1.H–1.I Fábrica + BOM + OF/Costeo/MRP:** modelos, services (`costeo_real_orden`, `calcular_mrp`), `CostoProduccion`, UI maestros (`#244`), UI crear OF/consumir (`#235`) y E2E completos; resta carga de BOM reales y operación en fábrica.
- **1.J Estabilización:** automatizable cerrado vía Plan 05/06 (`#288–#302`), Ola 6 (`#333`), Plan 11 Ola 1 (`#366`) y Ola 7 (`#376`: `mypy` 14 apps, `CVE=0`); restan ítems exclusivos del owner (`CTF-012` en `production` + usuario CI no-superusuario, `P1-7` backups reales en S3/R2).

### 5.2-quater Desglose por capa de 1.F–1.I (GAP-3)

> La auditoría 2026-06-01 mostró que el plan estaba pesimista: hay capas
> (modelos, services, e incluso management commands) ya construidas. Se desglosa
> cada sub-fase en **datos / lógica (software) / UI / operación** para no
> declarar "pendiente" lo que ya existe.

| Sub-fase | Datos (carga) | Lógica / software | UI | Operación |
|---|---|---|---|---|
| **1.F** Caja + migración | ⬜ cargar reales | ✅ caja, fiscal, CxC + **commands TRACK-1F-1..5** (`apps/migracion_datos`) | ✅ (caja/factura) | ⬜ 30 días |
| **1.G** Devoluciones/POS | n/a | ✅ modelos/servicios devolución/NC, comisiones, despacho + sync push (`#335`) | ✅ POS offline (`PosPage` + conflictos 409) | ⬜ campo CTF-008 #4 |
| **1.H** BOM | ⬜ cargar BOM | ✅ modelos/services `apps/manufactura` (`ListaMateriales`) | ✅ UI maestros (`#244`) | ⬜ |
| **1.I** OF + costeo | ⬜ | ✅ `costeo_real_orden`, `calcular_mrp`, `CostoProduccion` | ✅ UI etapas/crear OF/consumir (`#235`) | ⬜ |

Implicación: 1.F ya no requiere "construir software"; el trabajo es **carga de
datos reales + operación 30 días** (los importadores ya están, ver
`apps/migracion_datos/management/commands/`).

## 5.2-bis Workstream transversal — Arquitectura de localización (l10n)

> Es **transversal**, no una fase. No frena la sub-fase 1.F (la distribuidora se pone en producción con la lógica VE actual), pero **gobierna cómo se escribe todo código país-específico desde ahora** (R-PROC-1) para no profundizar el acoplamiento.

**Desde ahora (regla activa, costo cero):**
- [x] Todo código nuevo con lógica de un país entra por un **puerto de localización**, nunca hardcodeado en el core (ver [§3.7](#37-arquitectura-de-localización-l10n-de-dos-capas)).
- [x] Redactar **ADR-007** (arquitectura de localización de dos capas).

**Extracción gradual (strangler fig):**
- [x] Crear `apps/localizacion/` (framework: registro, resolución por empresa, puertos `MotorImpuestos`/`GeneradorDocumentoLegal`/`CalculadoraNomina`/`ProveedorTasas`/`MetodosPagoLocales`/`LibroLegal` + `NoOp`).
- [x] Implementar **6/6 puertos** en `apps/localizacion_ve` (`#312`) cubriendo Capa A y Capa B.
- [x] Añadir `Empresa.pais_codigo_iso` + flags `localizacion_legal_activa` / `localizacion_mercado_activa`.
- [x] **Cableado strangler fig (Ola 6 PR-32 / `#334`):** enrutar `fiscal/services.py`, `ventas/services.py` y `nomina` a través de `get_localizacion(empresa)` (`MotorImpuestos`, `GeneradorDocumentoLegal`, `LibroLegal`, `CalculadoraNomina`).
- [ ] Portar insumos pendientes de `GestionCxC` que aún no están en Omni (ver [§6.8](#68-backlog-de-tropicalización-desde-gestioncxc)).

**Criterio de salida (verificado en Ola 6 PR-32):** una empresa de prueba **no venezolana** (`pais_codigo_iso="US"`/`"CO"` o flags desactivados) opera el ciclo comercial completo (cotización→pedido→entrega/factura→cobro→asiento) usando adaptadores `NoOp` sin aplicar IVA 16 %/IGTF 3 % ni tasas/métodos VE, mientras la empresa venezolana mantiene paridad 100 %.

## 5.2-ter Workstream transversal — Shells unificados y plataforma multiplataforma (ADR-018)

> **Actualizado por [ADR-018](decisions/ADR-018-shells-unificados-pwa-electron-capacitor.md)** (que reemplaza al histórico [ADR-008](decisions/ADR-008-monorepo-shells-multiplataforma.md)). El equipo descartó migrar a `Tauri 2` / `React Native` / `drf-spectacular` / monorepo `packages/` y consolidó un único codebase en `frontend/` para **Web/PWA (`vite-plugin-pwa`) + Electron 42 + Capacitor 8**, con contrato `drf-yasg + openapi-typescript` (`check:api-drift`) y experiencia modular en runtime gobernada por `Empresa.modulos_activos` (`Plan 11` Olas 3, 4 y 7).

### Regla activa desde ahora

- Todo cálculo de dinero, IVA, IGTF o scoring vive en funciones/servicios puros sin acoplar componentes UI.
- Ningún módulo nuevo usa builds estáticos separados por cliente (`VITE_APP_PROFILE` deprecado a favor de `modulos_activos` en runtime).
- Todas las rutas, caché IndexedDB y cola `domainOutbox` operan bajo el shell unificado con resiliencia offline en arranque frío (`R-PROD-6`).

## 5.3 Bloque 2 — De piloto a producto (Mes 16–33 aprox.)
**Métrica única:** 5+ clientes externos pagando con retención >70%, y el founder puede pasar 2 semanas sin tocar el sistema sin que se rompa.
- 2.A Primer cliente externo (onboarding real, no familiar tolerante).
- 2.B Estabilización seria (no más hotfix a las 2am).
- 2.C Crecimiento controlado (5–10 clientes).
- 2.D Decisión de Bloque 3.
- Features probables: multi-sucursal, conciliación/banca electrónica real, nómina completa, WhatsApp Business API, dashboard de analítica (`analitica_negocio`), constructor de reportes.
- **NO entra:** Platform Spaces, blockchain, multi-país, levantar capital.

## 5.4 Bloque 3 — Bifurcación
Al cerrar Bloque 2 se elige un camino: **A)** lifestyle business · **B)** levantar capital · **C)** vender a un consolidador. Cada uno tiene su propio plan que se redactará en su momento.

## 5.5 Visión de largo plazo (post-Bloque 2, referencial)
Del catálogo del Master Plan, en orden de prioridad histórica:
- **Diferenciación competitiva:** manufactura completa, control de calidad, costos, servicio al cliente con SLA, CRM avanzado, restaurante POS, portales (clientes, vendedores, proveedores, conductores delivery), BPM/motor de reglas, planificación financiera, activos fijos.
- **Liderazgo técnico:** `asistente_ia` (copiloto conversacional), IA aplicada (predicción de demanda, scoring crediticio, detección de fraude), ml_ops, iot_data, wms_avanzado, marketplace de extensiones, developer portal.
- **Expansión global:** i18n completo (en/pt/fr), módulos fiscales por país (DIAN, SAT/CFDI, SRI, SUNAT), compliance internacional (GDPR/LGPD/SOC2), multi-región, schema-per-tenant para enterprise.

> El catálogo completo de ~60 módulos y sus prioridades originales se conserva archivado en `docs/_archive/OMNI_ERP_MASTER_PLAN.md` (Parte IV) como **referencia de visión**, no como compromiso de roadmap.

---

# 6 — Localización Venezuela (l10n-ve)

> Esta sección es el **catálogo de la localización venezolana**, organizada en las dos capas de [§3.7](#37-arquitectura-de-localización-l10n-de-dos-capas). Todo lo de aquí se activa/desactiva por empresa y, a término, vive en `apps/localizacion_ve`, no en el núcleo.

## CAPA A — Regulatoria / Legal

## 6.1 Fiscalidad (SENIAT)

**IVA:** general 16%, reducida 8%, cero 0% (exportaciones), exento. **IGTF:** 3% sobre pagos en divisas/crypto/oro (no aplica a VES); lo paga el pagador; se discrimina en factura. **Retenciones:** IVA 75%/100%, ISLR (tabla por actividad).

```python
def calcular_igtf(monto_divisas: Decimal, empresa) -> Decimal:
    config = empresa.configuracion_fiscal
    if not config.aplica_igtf:
        return Decimal('0')
    return (monto_divisas * config.alicuota_igtf / 100).quantize(Decimal('0.01'))
```

Métodos de pago con IGTF (implementados): `DIVISA_EFECTIVO`, `DIVISA_TRANSFERENCIA`, `CRYPTO`, `PETRO`.

**Documentos fiscales:** Factura con número de control + número de factura + RIF receptor; Notas de débito/crédito vinculadas; Comprobantes de retención; **Libro de Compras y Libro de Ventas mensuales formato SENIAT** (TXT pipe-delimited con cabecera + PDF, ya implementados).

## 6.2 Nómina venezolana (LOTTT) — implementado (Plan 09 `#343` + Plan 10 `PR-10.9`, endurecimiento en Plan 11 Ola 2E)
Componentes: salario base (VES + equiv. USD), cestaticket (USD/BCV), bono alimentación/transporte, horas extra (50% diurnas / 100% nocturnas), bono nocturno, utilidades (15–120 días), vacaciones + bono vacacional, antigüedad (5 días/año + 2 adicionales tras 3 años). Deducciones: SSO 4%, FAOV 1%, RPE 0.5%, ISLR progresivo (UT), préstamos, comedor. Aportes patronales: SSO 9%, FAOV 2%, INCES 2%, RPE 2%. Salario mínimo y UT actualizables vía `ParametroSistema`.

## 6.3 Pagos parafiscales (Capa A)
Pagos al Estado más allá de IVA/ISLR: **Alcaldía, INCES, Aseo Urbano, SENIAT, SSO**, cada uno con su cuenta de gasto y diario contable configurable. Genera egreso en el libro de caja + asiento contable automático (R-CODE-11).

---

## CAPA B — Dinámica de mercado (tropicalización)

## 6.4 Multimoneda y doble tasa

```
VES → moneda base legal
USD → moneda de referencia operativa
USDT → reserva de valor más usada
Tasas: OFICIAL_BCV (cascade 3 fuentes + scrape) · PROMEDIO_MERCADO (Binance P2P 5+5) · USUARIO_LIBRE
```
- **Doble tasa universal:** cada operación monetaria registra su equivalente en USD a **tasa oficial (BCV)** y a **tasa real/custom (paralela)** — campos tipo `tasa_bcv`/`monto_usd_bcv` + `tasa_real`/`monto_real_usd`. Esto permite reportes "a tasa oficial" y "a tasa real" simultáneos, que es lo que el dueño realmente necesita.
- Tasas multi-fuente sincronizadas por el Integration Hub (`sync_tasas_ve`, ya implementado): cascade BCV (dolarapi → exchangedynamic → scrape `bcv.org.ve` con workaround SSL) + Binance P2P (promedio 5 BUY + 5 SELL). Pares `USD_VES`, `EUR_VES`. Soporta tasa en fecha histórica. Persiste en `finanzas.TasaCambio`.
- Regla crítica: mostrar precios en la moneda que el cliente desee, pero **todos los totales se convierten a la moneda base** para contabilidad y reportes.

## 6.5 Métodos de pago y dinámicas comerciales
- Métodos mixtos: efectivo VES/USD, Pago Móvil, transferencia VES/USD, Zelle, USDT (TRC-20), datáfono, divisas en efectivo.
- **Ventas con / sin factura:** control separado de lo facturado vs. no facturado.
- **Ventas en etapas:** adelanto (ej. 50%) + saldo contra entrega.
- Fraccionamiento de lotes, descuentos y promociones por volumen.

## 6.6 Pagos de terceros y cambios de divisa
Dinámica forzada por las restricciones para recibir/emitir USD en Venezuela:
- **Pago de terceros (Zelle y nómina/proveedores):** un cobro o pago pasa por la cuenta de un proveedor. Acciones modeladas: **abonar** (reduce CxP del proveedor como pago USD + asiento), **solicitar reintegro** (genera CxC contra el proveedor, con comisión opcional y su asiento), **asociar proveedor** a un cobro originado en caja, **marcar reintegrado**. Estados: `pendiente → abonado | reintegro_pendiente → reintegrado | anulado`.
- **Cambios de divisa:** operación de conversión moneda→moneda con doble registro (egreso + ingreso) en el libro de caja y asiento contable; flujo borrador → validado → enviado a contabilidad, con aprobación.

## 6.7 Libro maestro de flujo de caja
Ledger unificado ("maestro de operaciones") que normaliza **ingresos y egresos de todos los orígenes** (ventas, compras, nómina, gastos, pagos fiscales, cambios de divisa, pagos de terceros) en una sola vista, cada uno con su doble equivalencia USD (oficial + real). Es la radiografía de caja diaria que el dueño consulta y la base de los reportes financieros tropicalizados.

## 6.8 Backlog de tropicalización desde GestionCxC

GestionCxC (repositorio previo en FastAPI + Odoo) es un sistema previo con lógica venezolana madura y probada en producción. La conexión Odoo y las CxC/cobranza **ya se portaron** a Omni (`apps/integration_hub`, `apps/cxc`, `apps/cuentas_por_cobrar`). Quedan como insumos a portar hacia `apps/localizacion_ve` (Capa B, salvo lo fiscal que es Capa A):

| Origen en GestionCxC | Concepto a portar | Capa | Destino sugerido en Omni |
|---|---|---|---|
| `routers/zelle_terceros.py` | Zelle de terceros (abonar / reintegro+comisión / asociar proveedor) | B | `localizacion_ve` + `finanzas`/`cuentas_por_pagar` |
| `routers/nomina.py` (terceros) | Nómina de terceros (pago vía proveedor, descuento AP) | B | `localizacion_ve` + `nomina` |
| `routers/nomina.py` | Nómina manual/import + config de cuentas por tipo | A/B | `nomina` + `localizacion_ve` |
| `routers/cambios_divisa.py` | Cambios de divisa (doble registro + asiento + aprobación) | B | `localizacion_ve` + `tesoreria`/`finanzas` |
| `routers/pagos_fiscales.py` | Pagos parafiscales (Alcaldía, INCES, Aseo, IVA, ISLR, SENIAT, SSO) | A | `localizacion_ve` + `contabilidad` |
| `routers/gastos.py` | Gastos únicos/recurrentes/servicios públicos + config contable por categoría | B | `gastos` |
| `routers/cuentas_por_pagar.py` | CxP con dinámica VE | B | `cuentas_por_pagar` |
| `routers/creditos.py`, `fraccionamiento.py`, `descuentos.py`, `promociones.py`, `precios.py` | Crédito, fraccionamiento, descuentos/promos por volumen | B | `ventas`/`cxc`/`localizacion_ve` |
| `services/tasas_cambio.py`, `binance_p2p.py` | Tasas multi-fuente + doble tasa | B | ✅ ya en `integration_hub/connectors/tasas_ve` |
| `maestro_operaciones` (modelo) | Libro maestro de flujo de caja con doble equivalencia | B | nuevo en `tesoreria` o `localizacion_ve` |

> Al portar: respetar R-CODE (multi-tenant, Decimal, UUIDv7, soft delete, asiento automático) y entrar por puertos de localización, no replicar el acoplamiento de GestionCxC. La lógica de negocio (algoritmos, estados, flujos) es el insumo; la arquitectura es la de Omni.

---

# 7 — Estándares de código y proceso

## 7.1 Backend (Django/DRF)
- ViewSets heredan de `BaseModelViewSet` (aplica `IsAuthenticated` + filtro por empresa). `perform_create` inyecta `empresa` y usuario.
- `read_only_fields` incluye PK, `id_empresa`, fechas y correlativos.
- `logger = logging.getLogger(__name__)` al top. Niveles: info/warning/error/exception. Nunca `print`.
- Cada módulo: `models.py`, `views.py`, `serializers.py`, `urls.py`, `services.py` (lógica de negocio), `mcp.py` (tools), `tests` (incluido test de aislamiento).
- Toda lógica de negocio en `services.py` con `@transaction.atomic` y `select_for_update` donde haya carreras.
- Índices: `(id_empresa, fecha_creacion)`, `(id_empresa, estado)`, `(id_empresa, id_cliente)`.

## 7.2 Frontend (React/TS)
- Toda llamada a API pasa por `services/api.ts`; nunca `fetch()` directo ni URLs hardcodeadas (`import.meta.env.VITE_API_URL`).
- TanStack Query para server state; QueryKeys incluyen filtros/paginación para refetch automático.
- MUI directo; errores con `<Alert>`, no `alert()`. Acciones destructivas piden confirmación.
- Formularios con react-hook-form + zod (`src/schemas/`).
- Sin `any`; interfaces tipadas para respuestas API.

## 7.3 Git y PRs
- Ramas: `feature/...`, `fix/...`, `chore/...`, `hotfix/...`. Conventional Commits en español (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`).
- Checklist PR: ver R-CODE/R-PROC §2 + checklist de incorporación §9.4. CI verde obligatorio.

## 7.4 Definition of Done de un módulo nuevo
Modelos con `id_empresa`+UUIDv7 · unique_together correcto · ViewSet `BaseModelViewSet` · servicios con `@transaction.atomic` · R-CODE-11 si tiene impacto contable · tool MCP (R-CODE-7) · test de aislamiento · migración reversible · sin secretos/`print`/`any` · UI conectada al sidebar · entrada en `backend/PROJECT_LOG.md`.

---

# 8 — Protocolo de trabajo por sesión

> Cada sesión de trabajo (founder + IA) es la unidad básica. El protocolo original se conserva en `docs/_archive/AGENTE_IA_PROTOCOLO_EJECUCION.md`; lo esencial está aquí.

1. **Arranque:** leer `backend/PROJECT_LOG.md` (últimas sesiones) + este plan; verificar repo limpio y CI verde.
2. **Planear:** elegir la tarea más pequeña que avance la sub-fase actual (hoy: 1.F). Confirmar que no viola §2.
3. **Ejecutar:** una cosa, con tests. `@transaction.atomic`, R-CODE-* aplicadas.
4. **Verificar:** `pytest` + `tsc --noEmit` + `vitest` verdes; `python manage.py check` sin issues.
5. **Auto-checklist del PR:** qué cambia, conexión con el plan, reglas verificadas, eventos/MCP expuestos, decisiones, compromisos técnicos fechados creados, riesgos.
6. **Cerrar:** commit con Conventional Commits; **append** al `backend/PROJECT_LOG.md` (nunca editar/borrar entradas previas).
7. **Ritual del lunes:** responder en 5 min — ¿qué se construyó la semana pasada y sirve a un piloto? ¿qué se construye esta semana? ¿qué regla podría romperse y cómo se evita?

**Lo que un agente NO hace jamás:** mergear a `main` sin revisión humana del owner, marcar `ready` o mergear a `develop` sin Gate DoD + dictamen `APROBADO` en comentario de revisor independiente (`QA + Seguridad`) + CI 100 % verde, borrar datos sin proceso, saltarse el test de aislamiento, introducir SQLite, exponer secretos, llamar APIs externas fuera del Integration Hub, ampliar alcance sin cerrar un flujo.

---

# 9 — Guía de incorporación

## 9.1 Lee en este orden
1. Este documento completo.
2. `backend/PROJECT_LOG.md` (últimas 5 sesiones) para el contexto reciente.
3. `docs/decisions/` (ADRs).
4. El código: `apps/core/` → `apps/finanzas/` → `apps/ventas/` → `apps/cxc/` → `frontend/src/pages/Ventas/`.

## 9.2 Requisitos
Python 3.11+, Node 20+, Docker Desktop, Git, PostgreSQL (o usar el de Docker).

## 9.3 Setup
```bash
git clone <repo> && cd omni-erp
cp backend/.env.example backend/.env       # editar valores locales
cp frontend/.env.example frontend/.env

# Opción A — local
cd backend && python -m venv .venv && source .venv/bin/activate   # Win: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate && python manage.py createsuperuser && python manage.py runserver
cd ../frontend && npm install && npm run dev

# Opción B — Docker (stack completo)
docker compose up --build
```
**URLs dev:** Frontend `:5173` · API `:8000/api/` · Admin `:8000/admin/` · Swagger `:8000/api/docs/` (solo DEBUG) · Redpanda console `:8080` · MinIO `:9001`.
**Notas de puertos:** PostgreSQL nativo del dev en `5433`; PostgreSQL de Docker expuesto en `5434` (evita colisión). MCP server: `python manage.py run_mcp_server [--sse --port N]`.

## 9.4 Estructura del repositorio
```
omni-erp/
├── backend/
│   ├── apps/<modulo>/   models, views, serializers, urls, services, mcp, tests, migrations
│   ├── config/          settings_base/prod, urls, celery
│   ├── tests/           suite por capas: unit, integration, tenant, api, e2e (+factories)
│   ├── tests_eval/      eval suite de agentes
│   ├── PROJECT_LOG.md   ← registro cronológico VIGENTE
│   ├── docs/            análisis técnicos (ej. CIRCULAR_IMPORTS_ANALYSIS)
│   └── requirements.txt
├── frontend/
│   └── src/  pages, components, contexts, hooks, services, routes, schemas, i18n, __tests__
├── docs/                PLAN_MAESTRO_UNICO (este), decisions/ (ADRs), skills/, ctf/, _archive/ (planes históricos)
├── infra/               nginx, redpanda config
├── docker-compose.yml · docker-compose.prod.yml
└── .github/workflows/ci.yml
```

## 9.5 Áreas de trabajo abiertas hoy
- **Backend / Frontend (software en `main`):** alcance automatizable completado 100 % (`Plan 05–10`, **Plan 11 Olas 0–8** `#365–#377` y **Plan 12 Olas A–E** `#379`, `#386`, `#387`, `#388` + Ola E: 30 micro-apps modulares incl. `Academia Omni 360`, Motor de Reportes Dinámicos IA + Suscripciones, Paridad Fiscal/Operativa VE SENIAT/IAE/IGTF 3 modos/diferencial/Fecha Valor BCV, Galpón `Cajas + Unidades` + Chofer QR+PIN + Mapa TMS Leaflet/OSRM, Conector Dual Odoo 18/20 GS360 `solo lectura`, `omni_app`/`RLS_ENABLED=True` en `production`, `domainOutbox` + `F5` 24h, multi-país `GEN/CO/MX/ES/US/VE` + `i18n es/en`, IA-Native v2 multiproveedor + Omni Studio IA y `0` CVEs + `mypy` 14 apps).
- **DevOps / Owner:** migración del job CI de Postgres a usuario no-superusuario sin `SET ROLE` (`CTF-012`; `omni_app` + `RLS_ENABLED=True` ya activos en código, Railway `staging` y Railway `production` sobre `main`), secrets `BACKUP_*` en GitHub (`P1-7`), firma de código Electron/Android (`CTF-010`), billing/pasarela SaaS en producción, branch protection en GitHub, validación `cxc_lubrikca` contra Odoo real, SSL self-hosted (diferido) y Prometheus/Grafana.
- **Datos / Campo:** migración de la distribuidora real (sub-fase `1.F` con Migrador 1-Click) y pruebas campo offline 8–24h (`CTF-008 #4`).

---

# 10 — Mapa de documentos (vigencia)

**Este es el único documento de planificación vivo.** Toda la planificación previa fue consolidada aquí y archivada. Lo que permanece vivo son registros operativos, no planes.

### Documentación viva

| Documento | Rol |
|---|---|
| **`docs/PLAN_MAESTRO_UNICO.md`** (este) | Único documento de planificación — fuente de verdad |
| `CLAUDE.md` / `AGENTS.md` | Puerta de entrada para agentes (reglas + gate + flujo) |
| `docs/DEFINITION_OF_DONE.md` | Gate de cierre obligatorio (R-PROC-*) |
| **`docs/FLUJO_DE_TRABAJO.md`** | Branching + despliegue (`rama → develop → main`; todo cambio nace en `develop`) |
| `docs/DESPLIEGUE_RAILWAY.md` | Topología y despliegue en Railway (prod + staging) |
| `backend/PROJECT_LOG.md` | Registro cronológico de sesiones (append-only, inmutable) |
| **`docs/planes/*`** | Planes de ejecución que aterrizan este roadmap (`00`–`06`, [`07`](planes/07-omni-connect.md), [`08`](planes/08-conciliacion-pagos-y-paridad-odoo.md), [`09`](planes/09-erp-clase-mundial-ve.md), [`10`](planes/10-golive-paridad-ui-y-flota.md), [`11`](planes/11-blindaje-funcional-ia-v2.md), [`12`](planes/12-paridad-ve-reportes-ia-academia.md) + runbook piloto) |
| `docs/PLAN_AUDITORIA_Y_TESTING_CERO_DUDAS.md` | Plan de calidad "cero dudas"; su estado vive en `docs/audit/ESTADO_PLAN_CERO_DUDAS.md` |
| `docs/decisions/ADR-*.md` (001–019, aceptados/vigentes) | Decisiones arquitectónicas |
| `docs/ctf/*` | Compromisos técnicos fechados (R-PROC-6) — único registro de deuda con fecha |
| `docs/skills/*` | Skills del proyecto (incl. `diagnostico-railway` — diagnóstico read-only) |
| `docs/auditorias/*` | Auditoría **activa** en la raíz (hoy: ninguna — P0 cerrado 2026-06-11); cerradas en `archivo/` |
| `docs/audit/*` | Artefactos del plan cero-dudas: estado vivo + mapas A1 auto-generados (`mapa_superficie`) + reportes A2/A3 |
| `docs/tech-debt/INVENTORY.md` | Deuda baja/media sin fecha (la fechada va a CTF) |
| `backend/docs/CIRCULAR_IMPORTS_ANALYSIS.md` | Análisis técnico puntual (no es plan) |

### Archivado en `docs/_archive/` (consolidado en este documento)

Planes históricos, conservados solo como referencia de origen. **No se actualizan ni se usan para planificar.**

| Archivado | Era | Su contenido vive ahora en |
|---|---|---|
| `OMNI_ERP_MASTER_PLAN.md` | Catálogo de ~60 módulos y visión | §1, §3, §5.5, §6 |
| `01_MVP_SCOPE_NEGOCIOS_PILOTO.md` | Alcance MVP por pilotos | §1.4 |
| `02_PLAN_EJECUCION_FOUNDER_SOLO.md` | Metodología founder + Bloques | §1, §5, §8 |
| `OMNI_AI_NATIVE_EXECUTION_PLAN.md` | Reglas R-CODE/R-PROC/R-PROD + DoD | §2 |
| `AGENTE_IA_PROTOCOLO_EJECUCION.md` | Protocolo por sesión | §8 |
| `CXC-PLAN-IMPLEMENTACION.md` | Plan del módulo CxC (ejecutado) | §4.2, §6.8 |
| `PLAN_FASE1_DETALLADO.md` | Plan M1–M10 (ejecutado) | §4 |
| `PLAN_TRABAJO_POST_AUDIT.md` | Plan Fases A–D (ejecutado) | §4 |
| `PLAN_TRABAJO_COMPLETO.md` | 39 ítems hardening (completo) | §4 |
| `DIAGNOSTICO_INICIAL.md` | Diagnóstico Sesión 1 (obsoleto) | — |
| `CHANGELOG_FASE1.md` | Changelog M1–M7 (histórico) | `backend/PROJECT_LOG.md` |
| `05_PLAN_CREACION_SKILLS.md`, `06_PLANTILLAS_PROMPTS_SKILLS.md` | Planes de creación de skills | `docs/skills/*` |
| `PROJECT_LOG_root_obsoleto.md` | Log divergente de la raíz (paró en Sesión 18) | `backend/PROJECT_LOG.md` |
| `AUDITORIA_2026-06-02.md` | Auditoría integral 2026-06-02 (Olas 1–5 resueltas y verificadas) | histórico; estado vigente en §4 |
| `RAILWAY_TROUBLESHOOTING_2026-06-03.md` | Troubleshooting puntual de Railway | `docs/DESPLIEGUE_RAILWAY.md` |

### Eliminado
- `docs/tmp/*` — duplicados temporales (un ADR-001 duplicado y un borrador de cambios), sin valor histórico.
- `docs/_staging_smoke.md` — marcador de prueba del pipeline de staging (sin valor).

---

# 11 — Glosario

- **AI-nativo:** la IA opera el sistema vía capacidades invocables, no es un chatbot superpuesto.
- **MCP:** Model Context Protocol; servidores que exponen "tools" para que agentes operen el ERP.
- **Capability token:** credencial con scopes y expiración que autoriza a un agente sobre un tenant.
- **Event store:** registro de eventos de dominio (`integration_hub.EventoOutbox` sobre PostgreSQL `SKIP LOCKED`; Redpanda legado/opcional) que nunca rompe la transacción de negocio.
- **DSL de personalización:** lenguaje declarativo (7 primitivas, incluyendo reportes dinámicos) para personalizar el sistema sin código.
- **Integration Hub:** punto único de toda integración externa (Odoo, BCV, Binance…).
- **CTF:** Compromiso Técnico Fechado (excepción a una regla con fecha de vencimiento y dueño).
- **Mode A / Mode B (CxC):** datasource Odoo (vía Hub) vs. datos nativos de Omni.
- **Aging / scoring (cobranza):** clasificación de cartera por antigüedad y priorización por score.
- **Bloque vs Fase vs Sub-fase:** Bloque = hito de negocio; Fase = hito técnico; Sub-fase/M# = unidad de ejecución.

---

*Documento consolidado a partir de: OMNI_ERP_MASTER_PLAN, OMNI_AI_NATIVE_EXECUTION_PLAN, 02_PLAN_EJECUCION_FOUNDER_SOLO, 01_MVP_SCOPE_NEGOCIOS_PILOTO, AGENTE_IA_PROTOCOLO_EJECUCION, PLAN_FASE1_DETALLADO, PLAN_TRABAJO_POST_AUDIT, PLAN_TRABAJO_COMPLETO, CXC-PLAN-IMPLEMENTACION, ADR-001…006, DIAGNOSTICO_INICIAL y ambos PROJECT_LOG. Verificado contra el estado real del código (37 apps, tag v0.1.0-phase0-complete, commit 463c502).*
*Revisión integral 2026-06-21 (auditoría verificada contra el código; ver [`docs/AUDITORIA_2026-06-21.md`](AUDITORIA_2026-06-21.md)). Actualización v1.8 el **2026-12-11** tras cierre de **Plan 12 Olas A–E** (`#379`, `#386`, `#387`, `#388` + Ola E) sobre `main` (43 apps instaladas + `localizacion_ve` = 44 paquetes, 30 micro-apps, 358 ViewSets/Views, 326 modelos, 113 tools MCP, 248 tablas RLS, `ADR-001..019`, `CTF-012` operativo en código/staging/production).*
