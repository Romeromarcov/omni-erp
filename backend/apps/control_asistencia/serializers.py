from rest_framework import serializers

from apps.core.serializer_mixins import (
    empresa_efectiva_contexto,
    empresas_visibles_contexto,
    validar_fk_empresa,
)

from . import models


def _contexto_empresa_asistencia(serializer, attrs: dict) -> tuple[str | None, set[str] | None]:
    visibles = empresas_visibles_contexto(serializer)
    inst = getattr(serializer, "instance", None)
    if inst is not None and getattr(inst, "id_empleado", None) is not None:
        return str(inst.id_empleado.empresa_id), visibles
    request = serializer.context.get("request") if hasattr(serializer, "context") else None
    if getattr(getattr(request, "user", None), "is_authenticated", False):
        return empresa_efectiva_contexto(serializer), visibles
    emp = attrs.get("id_empleado")
    if emp is not None:
        return str(emp.empresa_id), visibles
    return None, visibles


class HorarioTrabajoSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.HorarioTrabajo
        fields = [
            "id_horario",
            "nombre_horario",
            "descripcion",
            "dias_semana_json",
            "total_horas_semanales",
            "hora_entrada_default",
            "hora_salida_default",
            "minutos_descanso_default",
            "tolerancia_tardanza_minutos",
            "dias_descanso_json",
            "inicio_jornada_nocturna",
            "fin_jornada_nocturna",
            "activo",
            "id_empresa",
        ]


class FeriadoLaboralSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.FeriadoLaboral
        fields = [
            "id_feriado",
            "id_empresa",
            "fecha",
            "nombre",
            "es_recurrente_anual",
            "activo",
            "fecha_creacion",
        ]
        read_only_fields = ["id_feriado", "fecha_creacion"]


class AsignacionHorarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.AsignacionHorario
        fields = [
            "id_asignacion_horario",
            "fecha_inicio",
            "fecha_fin",
            "activo",
            "id_empleado",
            "id_horario",
        ]

    def validate(self, attrs):
        emp = attrs.get("id_empleado") or getattr(self.instance, "id_empleado", None)
        hor = attrs.get("id_horario") or getattr(self.instance, "id_horario", None)
        if emp is not None and hor is not None and emp.empresa_id != hor.id_empresa_id:
            raise serializers.ValidationError({"id_horario": "El horario no pertenece a la empresa del empleado."})
        return attrs


class RegistroAsistenciaSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.RegistroAsistencia
        fields = [
            "id_registro_asistencia",
            "fecha_hora_marcado",
            "tipo_marcado",
            "metodo_marcado",
            "ubicacion_gps_json",
            "observaciones",
            "fecha_creacion",
            "id_empleado",
        ]

    def validate(self, attrs: dict) -> dict:
        emp_ref, visibles = _contexto_empresa_asistencia(self, attrs)
        empleado = attrs.get("id_empleado") or getattr(self.instance, "id_empleado", None)
        validar_fk_empresa(
            empleado,
            "id_empleado",
            emp_ref,
            visibles,
            etiqueta="El empleado",
            empresa_attr="empresa_id",
        )
        return attrs


class ResumenAsistenciaDiarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.ResumenAsistenciaDiario
        fields = [
            "id_resumen_diario",
            "fecha",
            "hora_entrada_real",
            "hora_salida_real",
            "horas_ordinarias",
            "horas_trabajadas_netas",
            "horas_extras_normal",
            "horas_extras_nocturnas",
            "horas_extras_feriado",
            "horas_nocturnas",
            "minutos_tardanza",
            "es_ausencia",
            "ausencia_justificada",
            "tipo_dia",
            "estado_revision",
            "observaciones_supervisor",
            "fecha_creacion",
            "id_empleado",
            "id_licencia_asociada",
        ]

    def validate(self, attrs: dict) -> dict:
        emp_ref, visibles = _contexto_empresa_asistencia(self, attrs)
        empleado = attrs.get("id_empleado") or getattr(self.instance, "id_empleado", None)
        validar_fk_empresa(
            empleado,
            "id_empleado",
            emp_ref,
            visibles,
            etiqueta="El empleado",
            empresa_attr="empresa_id",
        )
        lic = attrs.get("id_licencia_asociada") or getattr(self.instance, "id_licencia_asociada", None)
        if lic is not None:
            validar_fk_empresa(
                lic.id_empleado,
                "id_licencia_asociada",
                emp_ref or (str(empleado.empresa_id) if empleado is not None else None),
                visibles,
                etiqueta="La licencia asociada",
                empresa_attr="empresa_id",
            )
        return attrs
