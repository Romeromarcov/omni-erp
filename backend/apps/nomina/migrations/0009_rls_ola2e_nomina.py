"""RLS para CuotaPrestamoNomina, VacacionIndividual y LiquidacionEmpleado (Plan 11 Ola 2E)."""

from django.db import migrations

from apps.core.rls import build_disable_rls_sql, build_enable_rls_sql

_TABLES = [
    ("nomina_cuota_prestamo", "id_empresa_id", False),
    ("nomina_vacacion_individual", "id_empresa_id", False),
    ("nomina_liquidacion_empleado", "id_empresa_id", False),
]


def _enable():
    return "\n".join(build_enable_rls_sql(t, c, null_visible=n) for t, c, n in _TABLES)


def _disable():
    return "\n".join(build_disable_rls_sql(t) for t, _c, _n in _TABLES)


class Migration(migrations.Migration):
    dependencies = [
        ("nomina", "0008_prestamoempleado_tipo_credito_and_more"),
    ]

    operations = [
        migrations.RunSQL(sql=_enable(), reverse_sql=_disable()),
    ]
