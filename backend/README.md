# Backend — Omni ERP

Django 5.2 + Django REST Framework · Multi-tenant · API-first

> **Mapa completo de apps y endpoints:** [`docs/ARQUITECTURA_BACKEND.md`](docs/ARQUITECTURA_BACKEND.md). Cada app tiene además su propio `README.md` en `apps/<nombre>/`.

## Stack

| Componente | Tecnología | Notas |
|---|---|---|
| Framework | Django 5.2 | `config/settings_base.py`, `config/settings_dev.py` |
| API | Django REST Framework 3.18 | Swagger en `/api/docs/` |
| Auth | SimpleJWT | `/api/auth/token/`, `/api/auth/token/refresh/` |
| Filtros | django-filter 24.x | `DjangoFilterBackend` en los ViewSets |
| Base de datos | PostgreSQL (obligatorio) | SQLite no soportado |
| Auditoría | Django Signals → LogAuditoria | Automático en toda acción de negocio |
| MCP Server | FastMCP (`mcp==1.30.0`) | `apps/core/mcp_server.py` — 109 tools (18 core + 91 auto-discovery) |
| IA Gateway | `LLMGateway` multiproveedor (`ADR-017`) | `apps/core/llm_gateway.py` (`anthropic` + `httpx` OpenAI-compat) |
| Tests | pytest + pytest-django + pytest-cov | Suite por capas en `tests/` (`--cov-fail-under=92`, `diff-cover ≥95%`) |
| CI | GitHub Actions | `.github/workflows/ci.yml` |

## Comandos principales

```bash
# Instalar dependencias
pip install -r requirements.txt

# Migraciones
python manage.py migrate

# Levantar servidor de desarrollo
python manage.py runserver

# Tests completos con cobertura
python -m pytest tests/ --cov=apps --cov-report=term-missing

# Generar migraciones (verificar antes de push)
python manage.py makemigrations --check
```

## Variables de entorno

Copia y completa `.env.example`:

```bash
cp .env.example .env
```

Variables obligatorias: `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `SECRET_KEY`.

> **Nota:** `DB_HOST` vacío lanza `ImproperlyConfigured` — PostgreSQL es requerido.

## Estructura de apps

El backend está compuesto por **42 apps Django instaladas** más el paquete de adapters `localizacion_ve` (**43 paquetes** en `backend/apps/`), agrupados por dominio (núcleo/IA, comercial, compras, inventario/logística, finanzas, personas, integración, localización). El catálogo completo —con prefijo de routing y rol de cada app— vive en [`docs/ARQUITECTURA_BACKEND.md`](docs/ARQUITECTURA_BACKEND.md), y cada app documenta sus modelos y endpoints en su propio `apps/<nombre>/README.md`.

## Multi-tenancy

Toda tabla de negocio tiene `id_empresa` (o `empresa`). Los ViewSets heredan de `BaseModelViewSet` / `BaseReadOnlyViewSet`, que aplican `HasGranularAccess`, `HasActiveModulePermission` y filtrado por empresas visibles, reforzado con PostgreSQL Row Level Security (`RLS_TABLES`: 236 tablas) y el rol runtime no-dueño `omni_app`.

## CI

El workflow `.github/workflows/ci.yml` corre en cada PR:
- `pytest tests/` contra PostgreSQL 17 (`--cov-fail-under=92` + `diff-cover ≥95%`)
- `manage.py check`, `makemigrations --check --dry-run` y `mapa_superficie --check`
- Análisis estático: `bandit`, `semgrep`, `ruff` y `mypy --no-incremental` bloqueante en 14 apps críticas
- Frontend: `tsc -b`, `eslint`, `npm run check:api-drift`, Vitest y Playwright E2E

## API Docs

Con el servidor corriendo:
- Swagger UI: http://localhost:8000/api/docs/
- ReDoc: http://localhost:8000/api/redoc/
