from rest_framework import serializers

from apps.core.serializer_mixins import (
    empresa_efectiva_contexto,
    empresas_visibles_contexto,
    validar_fk_empresa,
)

from . import models


def _contexto_empresa_nomina(
    serializer, attrs: dict, *, empresa_field: str = "id_empresa"
) -> tuple[str | None, set[str] | None]:
    visibles = empresas_visibles_contexto(serializer)
    emp_obj = attrs.get(empresa_field) or getattr(serializer.instance, empresa_field, None)
    if emp_obj is not None:
        return str(emp_obj.pk), visibles
    request = serializer.context.get("request") if hasattr(serializer, "context") else None
    if getattr(getattr(request, "user", None), "is_authenticated", False):
        return empresa_efectiva_contexto(serializer), visibles
    return None, visibles


# Serializadores para nomina.
# CTF-005 (fase 2 — dinero & nómina): cada serializer declara una whitelist
# explícita de campos para cerrar la superficie de asignación masiva (CWE-915)
# en datos de nómina (salarios, deducciones — PII sensible).


class PeriodoNominaSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.PeriodoNomina
        fields = [
            "id_periodo_nomina",
            "nombre_periodo",
            "fecha_inicio",
            "fecha_fin",
            "fecha_pago",
            "tipo_periodo",
            "estado",
            "observaciones",
            "activo",
            "fecha_creacion",
            "id_empresa",
        ]


class ConceptoNominaSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.ConceptoNomina
        fields = [
            "id_concepto_nomina",
            "codigo_concepto",
            "nombre_concepto",
            "tipo_concepto",
            "categoria",
            "formula_calculo",
            "es_fijo",
            "monto_fijo",
            "es_porcentaje",
            "porcentaje",
            "activo",
            "fecha_creacion",
            "id_empresa",
        ]

    def validate_formula_calculo(self, value: str | None) -> str | None:
        if value is None or not str(value).strip():
            return value
        from .formula_ast import FormulaInvalidaError, validar_formula_nomina

        try:
            validar_formula_nomina(str(value))
        except FormulaInvalidaError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        return str(value).strip()


class ProcesoNominaSerializer(serializers.ModelSerializer):
    ambito_display = serializers.CharField(source="get_ambito_display", read_only=True)

    class Meta:
        model = models.ProcesoNomina
        fields = [
            "id_proceso_nomina",
            "numero_proceso",
            "fecha_proceso",
            "total_empleados",
            "total_devengado",
            "total_deducciones",
            "total_neto",
            "estado",
            "ambito",
            "ambito_display",
            "tasa_cambio_aplicada",
            "id_asiento_contable",
            "id_cuenta_bancaria_pago",
            "fecha_pago_real",
            "observaciones",
            "fecha_creacion",
            "id_empresa",
            "id_periodo_nomina",
        ]
        read_only_fields = [
            "tasa_cambio_aplicada",
            "id_asiento_contable",
            "id_cuenta_bancaria_pago",
            "fecha_pago_real",
        ]

    def validate(self, attrs: dict) -> dict:
        emp_ref, visibles = _contexto_empresa_nomina(self, attrs)
        periodo = attrs.get("id_periodo_nomina") or getattr(self.instance, "id_periodo_nomina", None)
        validar_fk_empresa(periodo, "id_periodo_nomina", emp_ref, visibles, etiqueta="El período de nómina")
        return attrs


class NominaSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Nomina
        fields = [
            "id_nomina",
            "sueldo_base",
            "total_devengado",
            "total_deducciones",
            "total_neto",
            "dias_trabajados",
            "horas_trabajadas",
            "horas_extras",
            "estado",
            "fecha_calculo",
            "observaciones",
            "id_proceso_nomina",
            "id_empleado",
        ]

    def validate(self, attrs: dict) -> dict:
        visibles = empresas_visibles_contexto(self)
        proceso = attrs.get("id_proceso_nomina") or getattr(self.instance, "id_proceso_nomina", None)
        empleado = attrs.get("id_empleado") or getattr(self.instance, "id_empleado", None)
        emp_ref = str(proceso.id_empresa_id) if proceso is not None else None
        validar_fk_empresa(proceso, "id_proceso_nomina", emp_ref, visibles, etiqueta="El proceso de nómina")
        validar_fk_empresa(
            empleado,
            "id_empleado",
            emp_ref,
            visibles,
            etiqueta="El empleado",
            empresa_attr="empresa_id",
        )
        return attrs


class DetalleNominaSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.DetalleNomina
        fields = [
            "id_detalle_nomina",
            "cantidad",
            "valor_unitario",
            "valor_total",
            "observaciones",
            "id_nomina",
            "id_concepto_nomina",
        ]

    def validate(self, attrs: dict) -> dict:
        visibles = empresas_visibles_contexto(self)
        nomina = attrs.get("id_nomina") or getattr(self.instance, "id_nomina", None)
        concepto = attrs.get("id_concepto_nomina") or getattr(self.instance, "id_concepto_nomina", None)
        emp_ref = str(nomina.id_proceso_nomina.id_empresa_id) if nomina is not None else None
        if nomina is not None and visibles is not None and emp_ref not in visibles:
            raise serializers.ValidationError({"id_nomina": "La nómina está fuera de su empresa."})
        validar_fk_empresa(concepto, "id_concepto_nomina", emp_ref, visibles, etiqueta="El concepto de nómina")
        return attrs


class ProcesoNominaExtrasalarialSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.ProcesoNominaExtrasalarial
        fields = [
            "id_proceso_extrasalarial",
            "numero_proceso",
            "tipo_proceso",
            "fecha_proceso",
            "fecha_corte",
            "total_empleados",
            "total_monto",
            "estado",
            "observaciones",
            "fecha_creacion",
            "id_empresa",
        ]


class NominaExtrasalarialSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.NominaExtrasalarial
        fields = [
            "id_nomina_extrasalarial",
            "periodo_inicio",
            "periodo_fin",
            "salario_promedio",
            "dias_laborados",
            "monto_calculado",
            "deducciones",
            "monto_neto",
            "estado",
            "fecha_calculo",
            "observaciones",
            "id_proceso_extrasalarial",
            "id_empleado",
        ]
