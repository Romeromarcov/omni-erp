"""RLS para ``contabilidad_activo_fijo`` y ``contabilidad_depreciacion_activo`` (Plan 11 Ola 2B)."""

from django.db import migrations

from apps.core.rls import build_disable_rls_sql, build_enable_rls_sql

_TABLES = [
    ("contabilidad_activo_fijo", "id_empresa_id", False),
    ("contabilidad_depreciacion_activo", "id_empresa_id", False),
]


def _enable() -> str:
    return "\n".join(build_enable_rls_sql(t, c, null_visible=n) for t, c, n in _TABLES)


def _disable() -> str:
    return "\n".join(build_disable_rls_sql(t) for t, _c, _n in _TABLES)


class Migration(migrations.Migration):

    dependencies = [
        ("contabilidad", "0024_plan11_ola2b_r2r_activos_imputable"),
    ]

    operations = [
        migrations.RunSQL(sql=_enable(), reverse_sql=_disable()),
    ]
