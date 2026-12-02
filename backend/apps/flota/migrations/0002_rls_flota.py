"""RLS multi-tenant para las 6 tablas de Flota Patrimonial (Plan 10 · PR-10.11)."""

from django.db import migrations

from apps.core.rls import build_disable_rls_sql, build_enable_rls_sql

_TABLES = [
    ("flota_unidad", "id_empresa_id", False),
    ("flota_lectura_odometro", "id_empresa_id", False),
    ("flota_carga_combustible", "id_empresa_id", False),
    ("flota_mantenimiento", "id_empresa_id", False),
    ("flota_documento_vehiculo", "id_empresa_id", False),
    ("flota_historial_asignacion", "id_empresa_id", False),
]


def _enable() -> str:
    return "\n".join(build_enable_rls_sql(t, c, null_visible=n) for t, c, n in _TABLES)


def _disable() -> str:
    return "\n".join(build_disable_rls_sql(t) for t, _c, _n in _TABLES)


class Migration(migrations.Migration):
    dependencies = [
        ("flota", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=_enable(), reverse_sql=_disable()),
    ]
