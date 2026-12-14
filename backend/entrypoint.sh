#!/bin/sh
set -e

if [ "${OMNI_ENTRYPOINT_DONE}" = "1" ]; then
    exec "$@"
fi
export OMNI_ENTRYPOINT_DONE=1

# Derivar DB_HOST/DB_PORT desde DATABASE_URL cuando solo se inyecta DATABASE_URL
# (p. ej. omni-erp-worker y omni-erp-beat en Railway), sin imprimir jamás credenciales.
if [ -z "${DB_HOST}" ] && [ -n "${DATABASE_URL}" ]; then
    DB_HOST="$(python -c 'import os; from urllib.parse import urlparse; print(urlparse(os.environ["DATABASE_URL"]).hostname or "")')"
    DB_PORT="$(python -c 'import os; from urllib.parse import urlparse; print(urlparse(os.environ["DATABASE_URL"]).port or 5432)')"
fi
# Exportar defaults para que Django los vea si no vienen del entorno
export DB_HOST="${DB_HOST:-db}"
export DB_PORT="${DB_PORT:-5432}"

if [ -n "$DB_HOST" ]; then
    echo "Waiting for postgres at ${DB_HOST}:${DB_PORT}..."
    MAX_RETRIES=30
    RETRIES=0
    while ! nc -z "${DB_HOST}" "${DB_PORT}"; do
        RETRIES=$((RETRIES + 1))
        if [ "$RETRIES" -ge "$MAX_RETRIES" ]; then
            echo "Error: PostgreSQL did not start in time" >&2
            exit 1
        fi
        sleep 1
    done
    echo "PostgreSQL started"
fi

# SKIP_MIGRATIONS=1 lo usan los servicios celery worker/beat: comparten este
# mismo ENTRYPOINT (el startCommand de Railway sólo sustituye al CMD, no al
# ENTRYPOINT), pero NO deben re-correr migraciones ni collectstatic. Migrar es
# tarea exclusiva del servicio web: hacerlo en worker/beat causa carreras de
# migración y arranques lentos. Con la variable sin definir, el web migra normal.
if [ "${SKIP_MIGRATIONS}" = "1" ]; then
    echo "SKIP_MIGRATIONS=1: omito migrate/seed/collectstatic (servicio worker/beat)."

    # worker/beat no migran, pero SÍ necesitan el esquema ya aplicado (p. ej.
    # beat con DatabaseScheduler consulta tablas de django_celery_beat). El
    # `nc -z` de arriba solo garantiza que Postgres acepta conexiones, no que el
    # servicio web ya haya migrado. En entornos efímeros (previews de PR) worker/
    # beat arrancan antes que termine el migrate del web y crashean con tablas
    # inexistentes. Para evitar esa carrera, esperamos a que NO haya migraciones
    # pendientes. Desactivable con WAIT_FOR_MIGRATIONS=0 (p. ej. primer arranque
    # de un entorno donde el web aún no existe).
    if [ "${WAIT_FOR_MIGRATIONS:-1}" = "1" ]; then
        echo "Esperando a que el servicio web aplique las migraciones (migrate --check)..."
        MAX_MIG_RETRIES="${WAIT_FOR_MIGRATIONS_RETRIES:-60}"
        MIG_RETRIES=0
        until python manage.py migrate --check >/dev/null 2>&1; do
            MIG_RETRIES=$((MIG_RETRIES + 1))
            if [ "$MIG_RETRIES" -ge "$MAX_MIG_RETRIES" ]; then
                echo "Error: hay migraciones pendientes tras ${MAX_MIG_RETRIES} reintentos." >&2
                exit 1
            fi
            echo "  migraciones pendientes; reintento ${MIG_RETRIES}/${MAX_MIG_RETRIES} en 5s..."
            sleep 5
        done
        echo "Migraciones aplicadas."
    fi

    echo "Starting process..."
    exec "$@"
fi

echo "Applying database migrations..."
if [ -n "${MIGRATIONS_DATABASE_URL}" ]; then
    # CTF-012 (RLS): el runtime conecta con el rol de aplicación no-dueño
    # (omni_app, en DATABASE_URL), pero el DDL de migraciones requiere el rol
    # DUEÑO de las tablas. Con MIGRATIONS_DATABASE_URL definida (URL del rol
    # dueño), migrate corre con ella y después se reaplica idempotentemente
    # el rol de aplicación (atributos + GRANTs para tablas nuevas; no cambia
    # la contraseña si OMNI_APP_DB_PASSWORD no está definida).
    # Ver docs/runbooks/RUNBOOK_RLS_ROL_APP.md.
    DATABASE_URL="${MIGRATIONS_DATABASE_URL}" python manage.py migrate --noinput
    echo "Refreshing RLS application role grants..."
    DATABASE_URL="${MIGRATIONS_DATABASE_URL}" python manage.py configurar_rol_rls
else
    python manage.py migrate --noinput
fi

# Catálogo base de proveedores de integración (Odoo, Google Sheets, etc.).
# Idempotente y no destructivo: garantiza que el catálogo exista en CADA deploy
# (dev/staging/prod) sin depender de la migración de datos de una sola vez (que
# no se refleja si la BD del entorno se reprovisiona). No bloqueante: si fallara,
# el arranque continúa (|| true) y se diagnostica aparte.
echo "Sembrando catálogo de proveedores de integración (idempotente)..."
python manage.py seed_proveedores_integracion || echo "WARN: seed de proveedores de integración falló (no bloqueante)."

# Catálogo base de monedas (USD, VES, EUR, USDT). Idempotente y no destructivo: completa solo lo que
# falte o siga en placeholder. Sin USD/VES, integration_hub.sync_tasas_ve y la captura de CxC Lubrikca
# no funcionan en un entorno nuevo. No bloqueante, igual que el seed anterior.
echo "Sembrando catálogo de monedas (idempotente)..."
python manage.py seed_catalogo_monedas || echo "WARN: seed del catálogo de monedas falló (no bloqueante)."

# Planes SaaS base (Gratuito, Starter, PyME, Enterprise) y catálogo global de métodos de pago.
# Idempotente y no destructivo: garantiza que /signup y cobranzas funcionen desde el Día 1.
echo "Sembrando planes SaaS y métodos de pago base (idempotente)..."
python manage.py seed_planes_y_metodos_base || echo "WARN: seed de planes y métodos de pago falló (no bloqueante)."

# Seed demo opcional e idempotente, SOLO para entornos de desarrollo. Activar con
# RUN_SEED=1 en un entorno nuevo para crear la empresa y el superusuario demo. El
# comando create_initial_data está bloqueado fuera de DEBUG (crea admin/admin123),
# así que en prod este bloque no siembra nada aunque RUN_SEED=1 (|| true lo absorbe).
# Para sembrar una empresa en PRODUCCIÓN usar:
#   python manage.py seed_empresa_inicial --nombre-legal ... --rif ... (ver docs/planes/runbook-arranque-piloto.md)
if [ "${RUN_SEED}" = "1" ]; then
    echo "RUN_SEED=1: ejecutando create_initial_data (dev-only, idempotente)..."
    python manage.py create_initial_data || true
fi

# collectstatic solo en prod — en dev uvicorn sirve estáticos directamente
# y el volume mount genera conflictos de permisos con el usuario no-root
if [ "${DJANGO_ENV}" = "prod" ]; then
    echo "Collecting static files..."
    python manage.py collectstatic --noinput
else
    echo "Skipping collectstatic (DJANGO_ENV=${DJANGO_ENV:-dev})"
fi

echo "Starting server..."
exec "$@"
