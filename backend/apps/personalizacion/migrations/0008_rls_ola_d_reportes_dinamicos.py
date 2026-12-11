"""RLS Plan 12 Ola D — tablas tenant ``personalizacion_reporte_dinamico`` y ``personalizacion_suscripcion_reporte``."""

from django.db import migrations

from apps.core.rls import build_disable_rls_sql, build_enable_rls_sql

_TABLES = [
    ("personalizacion_reporte_dinamico", "id_empresa_id", False),
    ("personalizacion_suscripcion_reporte", "id_empresa_id", False),
]


def _enable():
    return "\n".join(build_enable_rls_sql(t, c, null_visible=n) for t, c, n in _TABLES)


def _disable():
    return "\n".join(build_disable_rls_sql(t) for t, _c, _n in _TABLES)


class Migration(migrations.Migration):
    dependencies = [
        ("personalizacion", "0007_reportedinamico_suscripcionreporte"),
    ]

    operations = [
        migrations.RunSQL(sql=_enable(), reverse_sql=_disable()),
    ]
