"""RLS Plan 12 Ola E — tablas multi-tenant de Academia Omni 360 con FORCE ROW LEVEL SECURITY."""

from django.db import migrations

from apps.core.rls import build_disable_rls_sql, build_enable_rls_sql

_TABLES = [
    ("academia_configuracion_empresa", "id_empresa_id", False),
    ("academia_progreso_ruta", "id_empresa_id", False),
    ("academia_mision_usuario", "id_empresa_id", False),
    ("academia_sesion_examen", "id_empresa_id", False),
]


def _enable():
    return "\n".join(build_enable_rls_sql(t, c, null_visible=n) for t, c, n in _TABLES)


def _disable():
    return "\n".join(build_disable_rls_sql(t) for t, _c, _n in _TABLES)


class Migration(migrations.Migration):
    dependencies = [
        ("academia", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=_enable(), reverse_sql=_disable()),
    ]
