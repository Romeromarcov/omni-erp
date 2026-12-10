"""RLS para tablas de Retenciones Municipales (IAE) y Líneas de Comprobante IVA Agrupado (Plan 12 Ola B)."""

from django.db import migrations

from apps.core.rls import build_disable_rls_sql, build_enable_rls_sql

_TABLES = [
    ("fiscal_actividad_economica_municipal", "id_empresa_id", False),
    ("fiscal_comprobante_retencion_municipal", "id_empresa_id", False),
    ("fiscal_linea_comprobante_retencion_iva", "id_empresa_id", False),
]


def _enable():
    return "\n".join(build_enable_rls_sql(t, c, null_visible=n) for t, c, n in _TABLES)


def _disable():
    return "\n".join(build_disable_rls_sql(t) for t, _c, _n in _TABLES)


class Migration(migrations.Migration):
    dependencies = [
        ("fiscal", "0018_actividadeconomicamunicipal_and_more"),
    ]

    operations = [
        migrations.RunSQL(sql=_enable(), reverse_sql=_disable()),
    ]
