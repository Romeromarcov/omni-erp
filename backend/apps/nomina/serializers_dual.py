"""Serializadores CTF-005 whitelisted para Nómina Dual VE, Vacaciones y Liquidación (Plan 11 Ola 2E)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from rest_framework import serializers

from apps.core.models import Empresa
from apps.core.serializer_mixins import (
    empresa_efectiva_contexto,
    empresas_visibles_contexto,
    validar_fk_empresa,
)
from apps.rrhh.models import Empleado

from .models import (
    CuotaPrestamoNomina,
    DispersionPagoNomina,
    FichaSalarialDual,
    LiquidacionEmpleado,
    PrestamoEmpleado,
    VacacionIndividual,
)

_INT4_MAX = 2_147_483_647


def _validar_empresa_empleado(attrs: dict, instance=None, *, serializer=None) -> dict:
    empresa = attrs.get("id_empresa") or getattr(instance, "id_empresa", None)
    empleado = attrs.get("id_empleado") or getattr(instance, "id_empleado", None)
    visibles = empresas_visibles_contexto(serializer) if serializer is not None else None
    emp_ref = str(empresa.pk) if empresa is not None else None
    if emp_ref is None and serializer is not None:
        req = serializer.context.get("request") if hasattr(serializer, "context") else None
        if getattr(getattr(req, "user", None), "is_authenticated", False):
            emp_ref = empresa_efectiva_contexto(serializer)
    validar_fk_empresa(empleado, "id_empleado", emp_ref, visibles, etiqueta="El empleado", empresa_attr="empresa_id")
    return attrs


def _validar_moneda_empresa(moneda, campo: str, empresa, visibles: set[str] | None) -> None:
    if moneda is None:
        return
    mon_emp_id = getattr(moneda, "empresa_id", None) or getattr(moneda, "id_empresa_id", None)
    if mon_emp_id is None:
        return
    mon_emp_str = str(mon_emp_id)
    if visibles is not None and mon_emp_str not in visibles:
        raise serializers.ValidationError({campo: "La moneda pertenece a otra empresa fuera de su alcance."})
    if empresa is not None and mon_emp_str != str(empresa.pk):
        raise serializers.ValidationError({campo: "La moneda no pertenece a la empresa seleccionada."})


class FichaSalarialDualSerializer(serializers.ModelSerializer):
    empleado_nombre = serializers.SerializerMethodField(read_only=True)
    empleado_cedula = serializers.CharField(source="id_empleado.cedula", read_only=True)

    class Meta:
        model = FichaSalarialDual
        fields = [
            "id_ficha",
            "id_empresa",
            "id_empleado",
            "empleado_nombre",
            "empleado_cedula",
            "salario_base_formal_ves",
            "cestaticket_mensual_ves",
            "porcentaje_ari",
            "cargas_familiares",
            "banco_formal",
            "cuenta_bancaria_formal",
            "tipo_cuenta_formal",
            "paquete_objetivo_mensual",
            "moneda_paquete",
            "bono_fijo_gerencial",
            "canal_pago_gerencial",
            "referencia_pago_gerencial",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_ficha", "empleado_nombre", "empleado_cedula", "fecha_creacion", "fecha_actualizacion"]
        extra_kwargs = {
            "salario_base_formal_ves": {"min_value": Decimal("0.0000")},
            "cestaticket_mensual_ves": {"min_value": Decimal("0.0000")},
            "porcentaje_ari": {"min_value": Decimal("0.00"), "max_value": Decimal("100.00")},
            "cargas_familiares": {"min_value": 0, "max_value": 32767},
            "paquete_objetivo_mensual": {"min_value": Decimal("0.0000")},
            "bono_fijo_gerencial": {"min_value": Decimal("0.0000")},
        }

    def get_empleado_nombre(self, obj: FichaSalarialDual) -> str:
        return f"{obj.id_empleado.nombre} {obj.id_empleado.apellido}".strip()

    def validate_cuenta_bancaria_formal(self, value: str) -> str:
        limpio = str(value or "").strip()
        if not limpio:
            return ""
        digitos = "".join(ch for ch in limpio if ch.isdigit())
        if len(digitos) < 10 or len(digitos) > 32 or digitos == "0" * len(digitos):
            raise serializers.ValidationError("La cuenta bancaria formal debe contener entre 10 y 32 dígitos válidos.")
        return limpio

    def validate(self, attrs: dict) -> dict:
        _validar_empresa_empleado(attrs, instance=self.instance, serializer=self)
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        visibles = empresas_visibles_contexto(self)
        moneda_p = (
            attrs.get("moneda_paquete")
            if "moneda_paquete" in attrs
            else getattr(self.instance, "moneda_paquete", None)
        )
        _validar_moneda_empresa(moneda_p, "moneda_paquete", empresa, visibles)
        empleado = attrs.get("id_empleado") or getattr(self.instance, "id_empleado", None)
        if empleado is not None:
            qs = FichaSalarialDual.objects.filter(id_empleado=empleado)
            inst_pk = getattr(self.instance, "pk", None)
            if inst_pk is not None:
                qs = qs.exclude(pk=inst_pk)
            if qs.exists():
                raise serializers.ValidationError({"id_empleado": "El empleado ya posee una ficha salarial dual."})
        return attrs


class PrestamoEmpleadoSerializer(serializers.ModelSerializer):
    empleado_nombre = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = PrestamoEmpleado
        fields = [
            "id_prestamo",
            "id_empresa",
            "id_empleado",
            "empleado_nombre",
            "tipo_credito",
            "ambito_descuento",
            "moneda",
            "monto_principal",
            "cuotas_totales",
            "cuotas_pagadas",
            "monto_cuota",
            "saldo_pendiente",
            "fecha_otorgamiento",
            "estado",
            "observaciones",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_prestamo",
            "empleado_nombre",
            "cuotas_pagadas",
            "estado",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        extra_kwargs = {
            "monto_principal": {"min_value": Decimal("0.0001")},
            "monto_cuota": {"min_value": Decimal("0.0001")},
            "saldo_pendiente": {"min_value": Decimal("0.0000")},
            "cuotas_totales": {"min_value": 1, "max_value": 32767},
        }

    def get_empleado_nombre(self, obj: PrestamoEmpleado) -> str:
        return f"{obj.id_empleado.nombre} {obj.id_empleado.apellido}".strip()

    def validate(self, attrs: dict) -> dict:
        _validar_empresa_empleado(attrs, instance=self.instance, serializer=self)
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        visibles = empresas_visibles_contexto(self)
        moneda = attrs.get("moneda") if "moneda" in attrs else getattr(self.instance, "moneda", None)
        _validar_moneda_empresa(moneda, "moneda", empresa, visibles)
        principal = attrs.get("monto_principal", getattr(self.instance, "monto_principal", None))
        saldo = attrs.get("saldo_pendiente", getattr(self.instance, "saldo_pendiente", None))
        if principal is not None and saldo is not None and saldo > principal:
            raise serializers.ValidationError({"saldo_pendiente": "El saldo no puede exceder el monto principal."})
        return attrs


class CuotaPrestamoNominaSerializer(serializers.ModelSerializer):
    empleado_nombre = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = CuotaPrestamoNomina
        fields = [
            "id_cuota",
            "id_empresa",
            "id_prestamo",
            "id_proceso_nomina",
            "id_nomina",
            "id_liquidacion",
            "empleado_nombre",
            "numero_cuota",
            "ambito",
            "moneda",
            "monto_cuota",
            "estado",
            "fecha_descuento",
            "activo",
            "fecha_creacion",
        ]
        read_only_fields = fields

    def get_empleado_nombre(self, obj: CuotaPrestamoNomina) -> str:
        emp = obj.id_prestamo.id_empleado
        return f"{emp.nombre} {emp.apellido}".strip()


class DispersionPagoNominaSerializer(serializers.ModelSerializer):
    empleado_nombre = serializers.SerializerMethodField(read_only=True)
    empleado_cedula = serializers.CharField(source="id_empleado.cedula", read_only=True)

    class Meta:
        model = DispersionPagoNomina
        fields = [
            "id_dispersion",
            "id_empresa",
            "id_proceso_nomina",
            "id_nomina",
            "id_empleado",
            "empleado_nombre",
            "empleado_cedula",
            "ambito",
            "canal_pago",
            "moneda",
            "monto",
            "desglose_denominaciones",
            "referencia_destino",
            "estado",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields

    def get_empleado_nombre(self, obj: DispersionPagoNomina) -> str:
        return f"{obj.id_empleado.nombre} {obj.id_empleado.apellido}".strip()


class VacacionIndividualSerializer(serializers.ModelSerializer):
    empleado_nombre = serializers.SerializerMethodField(read_only=True)
    empleado_cedula = serializers.CharField(source="id_empleado.cedula", read_only=True)

    class Meta:
        model = VacacionIndividual
        fields = [
            "id_vacacion",
            "id_empresa",
            "id_empleado",
            "empleado_nombre",
            "empleado_cedula",
            "periodo_correspondiente_anio",
            "fecha_inicio",
            "fecha_fin",
            "fecha_reintegro",
            "dias_base",
            "dias_adicionales",
            "dias_disfrute",
            "dias_bono_vacacional",
            "salario_normal_mensual",
            "salario_normal_diario",
            "monto_vacaciones",
            "monto_bono_vacacional",
            "deducciones",
            "monto_total",
            "moneda",
            "estado",
            "id_asiento_contable",
            "id_cuenta_bancaria",
            "fecha_pago",
            "observaciones",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields

    def get_empleado_nombre(self, obj: VacacionIndividual) -> str:
        return f"{obj.id_empleado.nombre} {obj.id_empleado.apellido}".strip()


class VacacionIndividualCreateSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False, allow_null=True)
    id_empleado = serializers.IntegerField(required=True, min_value=1, max_value=_INT4_MAX)
    fecha_inicio = serializers.DateField(required=True)
    fecha_fin = serializers.DateField(required=True)
    dias_disfrute = serializers.DecimalField(
        max_digits=7,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.50"),
        max_value=Decimal("365.00"),
    )
    dias_bono_vacacional = serializers.DecimalField(
        max_digits=7,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.00"),
        max_value=Decimal("365.00"),
    )
    salario_normal_mensual = serializers.DecimalField(
        max_digits=18, decimal_places=4, required=False, allow_null=True, min_value=Decimal("0.01")
    )
    deducciones = serializers.DecimalField(
        max_digits=18, decimal_places=4, required=False, default=Decimal("0.0000"), min_value=Decimal("0.0000")
    )
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")


class LiquidacionEmpleadoSerializer(serializers.ModelSerializer):
    empleado_nombre = serializers.SerializerMethodField(read_only=True)
    empleado_cedula = serializers.CharField(source="id_empleado.cedula", read_only=True)

    class Meta:
        model = LiquidacionEmpleado
        fields = [
            "id_liquidacion",
            "id_empresa",
            "id_empleado",
            "empleado_nombre",
            "empleado_cedula",
            "fecha_ingreso",
            "fecha_egreso",
            "motivo_egreso",
            "despido_injustificado",
            "salario_normal_mensual",
            "salario_integral_mensual",
            "salario_diario_normal",
            "salario_diario_integral",
            "dias_servicio",
            "anios_antiguedad_completos",
            "regimen_aplicado",
            "garantia_art142_capital",
            "intereses_prestaciones",
            "retroactividad_art142_c",
            "prestaciones_aplicadas",
            "vacaciones_pendientes_dias",
            "vacaciones_pendientes_monto",
            "vacaciones_fraccionadas",
            "bono_vacacional_fraccionado",
            "utilidades_fraccionadas",
            "indemnizacion_art92",
            "deduccion_anticipos_art144",
            "deduccion_prestamos",
            "otras_deducciones",
            "total_bruto",
            "total_deducciones",
            "neto_pagar",
            "moneda",
            "estado",
            "id_asiento_contable",
            "id_cuenta_bancaria",
            "fecha_pago",
            "detalle_calculo_json",
            "observaciones",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields

    def get_empleado_nombre(self, obj: LiquidacionEmpleado) -> str:
        return f"{obj.id_empleado.nombre} {obj.id_empleado.apellido}".strip()


class LiquidacionEmpleadoCreateSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False, allow_null=True)
    id_empleado = serializers.IntegerField(required=True, min_value=1, max_value=_INT4_MAX)
    fecha_egreso = serializers.DateField(required=True)
    motivo_egreso = serializers.ChoiceField(
        choices=[c[0] for c in LiquidacionEmpleado.MOTIVO_CHOICES],
        required=False,
        default="RENUNCIA",
    )
    salario_normal_mensual = serializers.DecimalField(
        max_digits=18, decimal_places=4, required=False, allow_null=True, min_value=Decimal("0.01")
    )
    salario_integral_mensual = serializers.DecimalField(
        max_digits=18, decimal_places=4, required=False, allow_null=True, min_value=Decimal("0.01")
    )
    dias_vacaciones_pendientes = serializers.DecimalField(
        max_digits=7,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.00"),
        max_value=Decimal("3650.00"),
    )
    despido_injustificado = serializers.BooleanField(required=False, allow_null=True, default=None)
    tasa_interes_prestaciones = serializers.DecimalField(
        max_digits=6, decimal_places=4, required=False, default=Decimal("0.1800"), min_value=Decimal("0")
    )
    otras_deducciones = serializers.DecimalField(
        max_digits=18, decimal_places=4, required=False, default=Decimal("0.0000"), min_value=Decimal("0.0000")
    )
    tasa_bcv = serializers.DecimalField(
        max_digits=18, decimal_places=8, required=False, allow_null=True, min_value=Decimal("0.00000001")
    )
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")


class PagarNominaInputSerializer(serializers.Serializer):
    id_cuenta_bancaria = serializers.UUIDField(required=False, allow_null=True)
    fecha_pago = serializers.DateField(required=False, allow_null=True)
    referencia = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    tasa_bcv = serializers.DecimalField(
        max_digits=18, decimal_places=8, required=False, allow_null=True, min_value=Decimal("0.00000001")
    )


class ProcesarNominaDualInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False, allow_null=True)
    id_periodo_nomina = serializers.UUIDField(required=True)
    tasa_bcv = serializers.DecimalField(
        max_digits=18, decimal_places=8, required=False, allow_null=True, min_value=Decimal("0.00000001")
    )
    incluir_asistencia = serializers.BooleanField(required=False, default=True)
    amortizar_prestamos = serializers.BooleanField(required=False, default=True)
    generar_dispersion = serializers.BooleanField(required=False, default=True)
    empleados = serializers.DictField(child=serializers.DictField(), required=False, default=dict)

    def validate_empleados(self, value: dict) -> dict:
        if not isinstance(value, dict):
            raise serializers.ValidationError("'empleados' debe ser un objeto {id_empleado: {overrides}}.")
        limpio: dict[str, dict] = {}
        for emp_key, ovr in value.items():
            key_str = str(emp_key).strip()
            if not key_str.isdigit():
                raise serializers.ValidationError("Cada clave de empleado debe ser un ID entero positivo.")
            emp_int = int(key_str)
            if emp_int < 1 or emp_int > _INT4_MAX:
                raise serializers.ValidationError("ID de empleado fuera de rango válido.")
            if not isinstance(ovr, dict):
                raise serializers.ValidationError(f"Los datos del empleado {key_str} deben ser un objeto.")
            emp_clean: dict = {}
            for campo, maximo in (("dias_trabajados", 366), ("minutos_tardanza", 44_640)):
                if campo in ovr:
                    raw = ovr[campo]
                    if raw is None or isinstance(raw, bool):
                        raise serializers.ValidationError(
                            f"'{campo}' debe ser un entero válido para empleado {key_str}."
                        )
                    try:
                        val_int = int(raw)
                        if isinstance(raw, float) and raw != float(val_int):
                            raise ValueError("fractional")
                    except (TypeError, ValueError) as exc:
                        raise serializers.ValidationError(f"'{campo}' inválido para empleado {key_str}.") from exc
                    if val_int < 0 or val_int > maximo:
                        raise serializers.ValidationError(
                            f"'{campo}' debe estar entre 0 y {maximo} para empleado {key_str}."
                        )
                    emp_clean[campo] = val_int
            for campo in ("horas_extra_diurnas", "horas_extra_nocturnas", "horas_nocturnas", "horas_extras_feriado"):
                if campo in ovr:
                    raw = ovr[campo]
                    if raw is None or isinstance(raw, bool):
                        raise serializers.ValidationError(
                            f"'{campo}' debe ser un número válido para empleado {key_str}."
                        )
                    try:
                        val_dec = Decimal(str(raw))
                    except (InvalidOperation, TypeError, ValueError) as exc:
                        raise serializers.ValidationError(f"'{campo}' inválido para empleado {key_str}.") from exc
                    if not val_dec.is_finite() or val_dec < 0 or val_dec > Decimal("744"):
                        raise serializers.ValidationError(
                            f"'{campo}' debe ser finito entre 0 y 744 para empleado {key_str}."
                        )
                    emp_clean[campo] = str(val_dec)
            limpio[key_str] = emp_clean
        return limpio


class SimularLiquidacionInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False, allow_null=True)
    id_empleado = serializers.IntegerField(required=True, min_value=1, max_value=_INT4_MAX)
    salario_mensual_integral = serializers.DecimalField(max_digits=18, decimal_places=4, min_value=Decimal("0.01"))
    salario_normal_mensual = serializers.DecimalField(
        max_digits=18, decimal_places=4, required=False, allow_null=True, min_value=Decimal("0.01")
    )
    fecha_egreso = serializers.DateField(required=True)
    dias_vacaciones_pendientes = serializers.IntegerField(required=False, default=0, min_value=0, max_value=3650)
    despido_injustificado = serializers.BooleanField(required=False, default=False)
    tasa_interes_prestaciones = serializers.DecimalField(
        max_digits=6, decimal_places=4, required=False, default=Decimal("0.1800"), min_value=Decimal("0")
    )
    tasa_bcv = serializers.DecimalField(
        max_digits=18, decimal_places=8, required=False, allow_null=True, min_value=Decimal("0.00000001")
    )


__all__ = [
    "CuotaPrestamoNominaSerializer",
    "DispersionPagoNominaSerializer",
    "Empleado",
    "Empresa",
    "FichaSalarialDualSerializer",
    "LiquidacionEmpleadoCreateSerializer",
    "LiquidacionEmpleadoSerializer",
    "PagarNominaInputSerializer",
    "PrestamoEmpleadoSerializer",
    "ProcesarNominaDualInputSerializer",
    "SimularLiquidacionInputSerializer",
    "VacacionIndividualCreateSerializer",
    "VacacionIndividualSerializer",
]
