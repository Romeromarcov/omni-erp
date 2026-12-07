"""Elimina tablas heredadas de la app retirada ``integracion_b2b`` (Plan 11 — Ola 7)."""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0035_alter_contacto_rif_and_more"),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                "DROP TABLE IF EXISTS "
                "integracion_b2b_mapeocampo, "
                "integracion_b2b_logintegracion, "
                "integracion_b2b_configuracionintegracion CASCADE;"
            ),
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
