# Omni ERP — Monorepo

Sistema de gestión empresarial integral, modular, multi-tenant, multi-país, offline-first e **AI-nativo** (Planes 06–11 y Plan 12 Olas A–E completados sobre `main`).

## Capacidades principales

- **30 Micro-Apps modulares (`Empresa.modulos_activos`):** una empresa puede operar con una sola micro-app (Ventas/POS, Cobranza, Flota Patrimonial, Despacho TMS, Nómina/RRHH, Manufactura, Tareas, Omni Connect, **Academia Omni 360**, etc.) o con el ERP completo, con **contabilidad opcional en modo standalone** (`ADR-016`) y conectores externos (`Integration Hub`: **Conector Dual Retrocompatible Odoo 18 / Odoo 20 GS360 en solo lectura**, Google Sheets, `GenericRestConnector` + `EventoOutbox` + webhooks).
- **IA-Native v2 & Reportes Dinámicos IA (`ADR-017` + Plan 12 Ola D):** `LLMGateway` multiproveedor (`anthropic` + adaptador OpenAI-compatible sobre `httpx` para Gemini, OpenAI, OpenRouter, Groq, DeepSeek, Z.ai, Kimi, NVIDIA, Mistral, xAI, Together y Ollama), BYO-Key por empresa (`ProveedorLLMEmpresa`), bucle cerrado de auto-mejora (`LeccionAgenteEmpresa` + `DiagnosticadorAutoMejora`), **113 tools MCP** (`FastMCP`), **Omni Studio IA** L0–L3 con 7.ª primitiva declarativa `reportes` (Query Builder ORM seguro sin `eval`, exportadores `XLSX`/`PDF`/`CSV`/`XML` con blindaje CWE-1236 y `SuscripcionReporte` vía Celery Beat) + puente `L4_SPEC` hacia `fabrica-software`.
- **Multi-País y Paridad Operativa Venezolana de Calle (`ADR-007` + Plan 12 Olas A–C):** núcleo agnóstico (`GEN`, `CO`, `MX`, `ES`, `US`) y localización integral Venezuela (`apps/localizacion_ve/` + `fiscal` + `finanzas` + `despacho`): RIF Módulo 11 SENIAT (`V/E/J/P/G/C`), NC/ND con `numero_control` propio, ISLR Decreto 1.808 (87 códigos oficiales, `UnidadTributaria`, Tarifa N° 2, XML `ISO-8859-1` y ARC PDF), Retenciones Municipales IAE multi-alcaldía por `Sucursal`, Diferencial Cambiario Realizado con ND/NC + IVA proporcional, IGTF 3 modos + `CxC S/Ret`, Tasas BCV `USD`/`EUR` con `Fecha Valor` viernes→lunes, Auto-Split en formas libres, Galpón `Cajas + Unidades`, Manifiesto/Picking `Code128`, Chofer QR+PIN y Mapa TMS Leaflet/OSRM.
- **Academia Omni 360 In-App (`/academia`, Plan 12 Ola E):** entrenamiento y certificación operativa por rol consciente de `modulos_activos`, con 4 simuladores sandbox 100 % en memoria, misiones Día 1 verificadas en servidor, examen final anti-trampa, Certificado PDF ReportLab, política opcional `exigir_certificacion_pos` y tablero gerencial de progreso del equipo.
- **Multi-Idioma (`i18n`):** interfaz React y backend Django en **Español (`es`) e Inglés (`en`)** con selector visible y `LocaleMiddleware`.
- **Offline-First v2 (`ADR-001`, `ADR-012`, `ADR-018`):** shell único unificado (Web/PWA + Electron 42 + Capacitor 8), arranque en frío (`F5`) sin red con ventana de gracia de 24 h, `domainOutbox` unificado (POS, Cobranza, Portal Conductor, Inventario, Escáner), sincronización incremental (`/api/sync/`) y resolución de conflictos HTTP `409` (`SyncConflictDialog`).
- **Seguridad y Calidad:** PostgreSQL **Row Level Security (`RLS`) en el 100 % de las tablas tenant aplicables** (`248` tablas en `RLS_TABLES`) + rol runtime no-dueño `omni_app` operativo en código, `staging` y `production` (`CTF-012`), `0` CVEs `high+` en `npm audit` (sin `axios`), `mypy --no-incremental` bloqueante en 14 apps críticas, `ruff`, `bandit`, `semgrep`, `check:api-drift` y `mapa_superficie --check`.

## Estructura

- `backend/` — Backend Django 5.2 + DRF 3.18 (43 apps instaladas + `localizacion_ve` = 44 paquetes en `backend/apps/`)
- `frontend/` — Frontend único React 19 + Vite 7 + MUI v7 + TanStack Query v5 (PWA / Electron / Capacitor)
- `docs/` — Plan Maestro Único, ADRs 001–019, planes de ejecución, CTFs y matrices `docs/audit/`
- `docker-compose.yml` — Orquestación de todos los servicios

## Levantar el stack

```bash
docker compose up --build
```

- Backend: http://localhost:8000
- Frontend: http://localhost:3000
- API Docs (Swagger): http://localhost:8000/api/docs/
- Base de datos: PostgreSQL en el puerto 5432

## Tests automatizados

```bash
docker compose run --rm test
```

## Variables de entorno

Copia `.env.example` a `.env` y ajusta los valores:

```bash
cp .env.example .env
```

No subas archivos `.env` reales al repositorio.

## Scripts de calidad

- Frontend (`cd frontend`): `npm run lint`, `npx tsc -b`, `npm run check:api-drift`, `npm run test:coverage`, `npm audit --audit-level=high`
- Backend (`cd backend`): `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py mapa_superficie --check`, `python -m pytest tests/ -v`, `ruff check apps/ config/`, `mypy --no-incremental ...`

## Desarrollo local (sin Docker)

> Docker Compose es la vía recomendada (ver arriba). Si necesitás correr el backend directamente:

**Pre-requisito:** PostgreSQL instalado y corriendo (v14+).

**Paso 1 — Clonar y configurar el entorno:**
```bash
cd backend
cp .env.example .env    # Completá DB_HOST, DB_NAME, DB_USER, DB_PASSWORD
```

**Paso 2 — Crear el usuario y la base de datos:**
```bash
# Reemplazá 5432 por tu puerto si es distinto (ej: 5433 para PG18)
createuser -h localhost -p 5432 --pwprompt omni_erp
createdb -h localhost -p 5432 -O omni_erp omni_erp
```

**Paso 3 — Instalar dependencias Python:**
```bash
pip install -r requirements.txt
```

**Paso 4 — Correr migraciones:**
```bash
python manage.py migrate
```

**Paso 5 — Levantar el servidor:**
```bash
python manage.py runserver
```

**Tests:**
```bash
python -m pytest tests/ -v
```

> **Nota:** SQLite no está soportado. Si `DB_HOST` está vacío, Django lanza un error con instrucciones.

## Documentación

- **Índice de documentación:** [`docs/README.md`](docs/README.md) — mapa de toda la documentación.
- **Plan maestro único (fuente de verdad):** [`docs/PLAN_MAESTRO_UNICO.md`](docs/PLAN_MAESTRO_UNICO.md) — empieza aquí.
- **Arquitectura del backend:** [`backend/docs/ARQUITECTURA_BACKEND.md`](backend/docs/ARQUITECTURA_BACKEND.md) — catálogo de los 44 paquetes/apps y su routing.
- **README por app:** `backend/apps/<nombre>/README.md` — modelos, servicios, MCP y endpoints de cada app.
- **Frontend:** [`frontend/README.md`](frontend/README.md) — arquitectura React/Vite/MUI, contratos OpenAPI y offline-first.
- **Decisiones arquitectónicas:** [`docs/decisions/README.md`](docs/decisions/README.md) (`ADR-001` a `ADR-019`).
- **Registro cronológico de sesiones:** [`backend/PROJECT_LOG.md`](backend/PROJECT_LOG.md)
- **Planes históricos archivados:** `docs/_archive/`
- API interactiva (solo `DEBUG`): http://localhost:8000/api/docs/ · ReDoc: http://localhost:8000/api/redoc/

## Contribución

- Usa ramas `feature/`, `fix/` o `docs/` desde `develop`.
- Asegúrate de que todos los gates de backend y frontend pasen antes de abrir PR.
- Lee [`docs/PLAN_MAESTRO_UNICO.md`](docs/PLAN_MAESTRO_UNICO.md) y [`docs/DEFINITION_OF_DONE.md`](docs/DEFINITION_OF_DONE.md) antes de incorporarte al proyecto.
