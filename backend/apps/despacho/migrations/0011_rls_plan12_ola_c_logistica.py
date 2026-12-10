"""RLS (ENABLE + FORCE ROW LEVEL SECURITY) para tablas nuevas de Plan 12 Ola C."""

from django.db import migrations

from apps.core.rls import build_disable_rls_sql, build_enable_rls_sql

_TABLES = [
    ("despacho_causal_novedad", "id_empresa_id", False),
    ("despacho_devolucion_puerta", "id_empresa_id", False),
]


def _enable() -> str:
    return "\n".join(build_enable_rls_sql(t, c, null_visible=n) for t, c, n in _TABLES)


def _disable() -> str:
    return "\n".join(build_disable_rls_sql(t) for t, _c, _n in _TABLES)


class Migration(migrations.Migration):
    dependencies = [
        ("despacho", "0010_plan12_ola_c_logistica_galpon_tms"),
    ]

    operations = [
        migrations.RunSQL(sql=_enable(), reverse_sql=_disable()),
    ]
