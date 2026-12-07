"""Agrega id_moneda y tasa_cambio a CuentaPorPagar para aging multimoneda (Plan 11 — Ola 7)."""

from decimal import Decimal

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("cuentas_por_pagar", "0009_rls_diferencia_cambiaria"),
        ("finanzas", "0046_rls_tipo_tasa_cambio"),
    ]

    operations = [
        migrations.AddField(
            model_name="cuentaporpagar",
            name="id_moneda",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="cuentas_por_pagar",
                to="finanzas.moneda",
            ),
        ),
        migrations.AddField(
            model_name="cuentaporpagar",
            name="tasa_cambio",
            field=models.DecimalField(
                blank=True,
                decimal_places=6,
                default=Decimal("1.000000"),
                max_digits=18,
                null=True,
            ),
        ),
    ]
