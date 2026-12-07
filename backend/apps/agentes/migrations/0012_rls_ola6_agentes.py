"""RLS Ola 6 — tablas tenant de ``agentes`` (ProveedorLLMEmpresa, LeccionAgenteEmpresa, AgenteDefinicion)."""

from django.db import migrations

from apps.core.rls import build_disable_rls_sql, build_enable_rls_sql

_TABLES = [
    ("agentes_proveedor_llm_empresa", "id_empresa_id", False),
    ("agentes_leccion_agente_empresa", "id_empresa_id", False),
    ("agentes_agente_definicion", "id_empresa_id", False),
]


def _enable():
    return "\n".join(build_enable_rls_sql(t, c, null_visible=n) for t, c, n in _TABLES)


def _disable():
    return "\n".join(build_disable_rls_sql(t) for t, _c, _n in _TABLES)


class Migration(migrations.Migration):
    dependencies = [
        ("agentes", "0011_agentedefinicion_leccionagenteempresa_and_more"),
    ]

    operations = [
        migrations.RunSQL(sql=_enable(), reverse_sql=_disable()),
    ]
