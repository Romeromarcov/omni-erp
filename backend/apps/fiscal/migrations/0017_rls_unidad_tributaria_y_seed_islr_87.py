"""RLS para fiscal_unidad_tributaria y seed idempotente de códigos ISLR SENIAT 036..087 (completando 87 conceptos)."""

from decimal import Decimal
import uuid

from django.db import migrations

from apps.core.rls import build_disable_rls_sql, build_enable_rls_sql
from apps.fiscal.catalogo_islr_seniat import CATALOGO_ISLR_SENIAT_87

_TABLES = [
    ("fiscal_unidad_tributaria", "id_empresa_id", False),
]


def _enable():
    return "\n".join(build_enable_rls_sql(t, c, null_visible=n) for t, c, n in _TABLES)


def _disable():
    return "\n".join(build_disable_rls_sql(t) for t, _c, _n in _TABLES)


def _seed_restantes_87(apps, schema_editor):
    Concepto = apps.get_model("fiscal", "ConceptoRetencionISLR")
    existentes = set(Concepto.objects.values_list("codigo", flat=True))
    for (
        codigo,
        nombre,
        tipo_persona,
        pct_base,
        pct_ret,
        es_t2,
        factor_min_ut,
        aplica_sust,
        factor_sust_ut,
    ) in CATALOGO_ISLR_SENIAT_87:
        if codigo in existentes:
            continue
        Concepto.objects.create(
            id=uuid.uuid5(uuid.NAMESPACE_DNS, f"omni-erp.islr.seniat87.{codigo}"),
            codigo=codigo,
            nombre=nombre,
            tipo_persona_fiscal=tipo_persona,
            base_imponible_pct=Decimal(pct_base),
            porcentaje_base_imponible=Decimal(pct_base),
            porcentaje_retencion=Decimal(pct_ret),
            es_tarifa_2=es_t2,
            factor_minimo_ut=Decimal(factor_min_ut),
            aplica_sustraendo=aplica_sust,
            factor_sustraendo_ut=Decimal(factor_sust_ut),
            activo=True,
        )
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE;")


def _unseed_restantes_87(apps, schema_editor):
    Concepto = apps.get_model("fiscal", "ConceptoRetencionISLR")
    codigos_nuevos = [f"{i:03d}" for i in range(36, 88)]
    Concepto.objects.filter(codigo__in=codigos_nuevos).delete()
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE;")


class Migration(migrations.Migration):
    dependencies = [
        ("fiscal", "0016_plan12_ola_a_ve_epod"),
    ]

    operations = [
        migrations.RunSQL(sql=_enable(), reverse_sql=_disable()),
        migrations.RunPython(code=_seed_restantes_87, reverse_code=_unseed_restantes_87),
    ]
