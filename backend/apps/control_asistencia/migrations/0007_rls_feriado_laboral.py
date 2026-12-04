"""RLS para FeriadoLaboral (Plan 11 Ola 2E)."""

from django.db import migrations

from apps.core.rls import build_disable_rls_sql, build_enable_rls_sql


class Migration(migrations.Migration):
    dependencies = [
        ("control_asistencia", "0006_horariotrabajo_dias_descanso_json_and_more"),
    ]

    operations = [
        migrations.RunSQL(
            sql=build_enable_rls_sql("control_asistencia_feriado_laboral", "id_empresa_id", null_visible=False),
            reverse_sql=build_disable_rls_sql("control_asistencia_feriado_laboral"),
        ),
    ]
