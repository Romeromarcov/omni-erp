from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.core.exceptions import ObjectDoesNotExist
from drf_yasg.utils import swagger_serializer_method
from rest_framework import serializers

from .models import (
    ActivoFijo,
    AsientoContable,
    CentroCosto,
    DepreciacionActivo,
    DetalleAsiento,
    DiarioContable,
    MapeoContable,
    PeriodoContable,
    PlanCuentas,
)


class PlanCuentasSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlanCuentas
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_cuenta_contable",
            "codigo_cuenta",
            "nombre_cuenta",
            "tipo_cuenta",
            "naturaleza",
            "nivel",
            "es_imputable",
            "id_moneda",
            "activo",
            "fecha_creacion",
            "id_empresa",
            "id_cuenta_padre",
        ]


class DiarioContableSerializer(serializers.ModelSerializer):
    """Diario contable (estilo ``account.journal``) con validación de pertenencia por empresa."""

    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)
    ambito_display = serializers.CharField(source="get_ambito_display", read_only=True)
    cuenta_defecto_debe_nombre = serializers.CharField(
        source="cuenta_defecto_debe.nombre_cuenta",
        read_only=True,
        allow_null=True,
        allow_blank=True,
        default="",
    )
    cuenta_defecto_haber_nombre = serializers.CharField(
        source="cuenta_defecto_haber.nombre_cuenta",
        read_only=True,
        allow_null=True,
        allow_blank=True,
        default="",
    )

    class Meta:
        model = DiarioContable
        fields = [
            "id_diario",
            "id_empresa",
            "codigo",
            "nombre",
            "tipo",
            "tipo_display",
            "ambito",
            "ambito_display",
            "prefijo_secuencia",
            "siguiente_numero",
            "cuenta_defecto_debe",
            "cuenta_defecto_debe_nombre",
            "cuenta_defecto_haber",
            "cuenta_defecto_haber_nombre",
            "id_cuenta_bancaria",
            "id_caja",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_diario", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        siguiente = attrs.get("siguiente_numero")
        if siguiente is not None and siguiente < 1:
            raise serializers.ValidationError({"siguiente_numero": "El siguiente número debe ser mayor o igual a 1."})

        if empresa is not None:
            for campo in ("cuenta_defecto_debe", "cuenta_defecto_haber"):
                cuenta = attrs.get(campo) if campo in attrs else getattr(self.instance, campo, None)
                if cuenta is not None and cuenta.id_empresa_id != empresa.pk:
                    raise serializers.ValidationError({campo: "La cuenta no pertenece a la empresa del diario."})

            cta_bancaria = (
                attrs.get("id_cuenta_bancaria")
                if "id_cuenta_bancaria" in attrs
                else getattr(self.instance, "id_cuenta_bancaria", None)
            )
            if cta_bancaria is not None and cta_bancaria.id_empresa_id != empresa.pk:
                raise serializers.ValidationError(
                    {"id_cuenta_bancaria": "La cuenta bancaria no pertenece a la empresa del diario."}
                )

            caja = attrs.get("id_caja") if "id_caja" in attrs else getattr(self.instance, "id_caja", None)
            if caja is not None and caja.empresa_id is not None and caja.empresa_id != empresa.pk:
                raise serializers.ValidationError({"id_caja": "La caja no pertenece a la empresa del diario."})

        return attrs


class CentroCostoSerializer(serializers.ModelSerializer):
    """Centro de costo analítico con validación multi-tenant y jerarquía acíclica."""

    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)
    padre_nombre = serializers.CharField(
        source="id_padre.nombre",
        read_only=True,
        allow_null=True,
        allow_blank=True,
        default="",
    )

    class Meta:
        model = CentroCosto
        fields = [
            "id_centro_costo",
            "id_empresa",
            "codigo",
            "nombre",
            "tipo",
            "tipo_display",
            "id_padre",
            "padre_nombre",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_centro_costo", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        if isinstance(self.instance, CentroCosto) and "id_empresa" in attrs:
            if attrs["id_empresa"].pk != self.instance.id_empresa_id:
                raise serializers.ValidationError(
                    {"id_empresa": "No se puede cambiar la empresa de un centro de costo."}
                )
        padre = attrs.get("id_padre") if "id_padre" in attrs else getattr(self.instance, "id_padre", None)
        if padre is not None:
            if empresa is not None and padre.id_empresa_id != empresa.pk:
                raise serializers.ValidationError({"id_padre": "El centro de costo padre no pertenece a la empresa."})
            actual: CentroCosto | None = padre
            visitados: set[Any] = {self.instance.pk} if isinstance(self.instance, CentroCosto) else set()
            while actual is not None:
                if actual.pk in visitados:
                    raise serializers.ValidationError(
                        {"id_padre": "La jerarquía de centros de costo no puede contener ciclos."}
                    )
                visitados.add(actual.pk)
                actual = actual.id_padre
        return attrs


class DetalleAsientoSerializer(serializers.ModelSerializer):
    contacto_nombre = serializers.CharField(
        source="id_contacto.nombre_completo",
        read_only=True,
        allow_null=True,
        allow_blank=True,
        default="",
    )
    centro_costo_nombre = serializers.CharField(
        source="id_centro_costo.nombre",
        read_only=True,
        allow_null=True,
        allow_blank=True,
        default="",
    )

    class Meta:
        model = DetalleAsiento
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle_asiento",
            "debe",
            "haber",
            "debe_base",
            "haber_base",
            "debe_pais",
            "haber_pais",
            "debe_referencia",
            "haber_referencia",
            "tasa_bcv_aplicada",
            "tasa_referencia_aplicada",
            "descripcion_detalle",
            "fecha_creacion",
            "id_asiento",
            "id_cuenta_contable",
            "id_contacto",
            "contacto_nombre",
            "id_centro_costo",
            "centro_costo_nombre",
        ]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        from decimal import Decimal

        from .services import PeriodoContableCerradoError, validar_periodo_contable_abierto

        if isinstance(self.instance, DetalleAsiento) and self.instance.id_asiento.estado_asiento != "BORRADOR":
            raise serializers.ValidationError(
                {"id_asiento": "No se pueden modificar líneas de un asiento APROBADO o ANULADO."}
            )
        asiento = attrs.get("id_asiento") or getattr(self.instance, "id_asiento", None)
        contacto = attrs.get("id_contacto") if "id_contacto" in attrs else getattr(self.instance, "id_contacto", None)
        centro = (
            attrs.get("id_centro_costo")
            if "id_centro_costo" in attrs
            else getattr(self.instance, "id_centro_costo", None)
        )
        cuenta = (
            attrs.get("id_cuenta_contable")
            if "id_cuenta_contable" in attrs
            else getattr(self.instance, "id_cuenta_contable", None)
        )
        debe_val = Decimal(str(attrs["debe"] if "debe" in attrs else getattr(self.instance, "debe", "0") or "0"))
        haber_val = Decimal(str(attrs["haber"] if "haber" in attrs else getattr(self.instance, "haber", "0") or "0"))
        if debe_val < Decimal("0") or haber_val < Decimal("0"):
            raise serializers.ValidationError({"debe": "Los montos de Debe y Haber no pueden ser negativos."})
        if debe_val > Decimal("0") and haber_val > Decimal("0"):
            raise serializers.ValidationError(
                {"debe": "Una línea contable no puede tener montos positivos simultáneamente en Debe y Haber."}
            )
        if debe_val == Decimal("0") and haber_val == Decimal("0"):
            raise serializers.ValidationError({"debe": "La línea contable debe tener un monto mayor a cero."})
        if asiento is not None:
            if asiento.estado_asiento != "BORRADOR":
                raise serializers.ValidationError(
                    {"id_asiento": "No se pueden agregar o editar líneas en un asiento APROBADO o ANULADO."}
                )
            try:
                validar_periodo_contable_abierto(asiento.id_empresa, asiento.fecha_asiento)
            except PeriodoContableCerradoError as exc:
                raise serializers.ValidationError({"id_asiento": str(exc)}) from exc
            if cuenta is not None and cuenta.id_empresa_id != asiento.id_empresa_id:
                raise serializers.ValidationError(
                    {"id_cuenta_contable": "La cuenta contable no pertenece a la empresa del asiento."}
                )
            if cuenta is not None and not getattr(cuenta, "es_imputable", True):
                raise serializers.ValidationError(
                    {"id_cuenta_contable": "La cuenta contable seleccionada no es imputable (cuenta agrupadora)."}
                )
            if contacto is not None and contacto.id_empresa_id != asiento.id_empresa_id:
                raise serializers.ValidationError(
                    {"id_contacto": "El contacto no pertenece a la empresa del asiento."}
                )
            if centro is not None and centro.id_empresa_id != asiento.id_empresa_id:
                raise serializers.ValidationError(
                    {"id_centro_costo": "El centro de costo no pertenece a la empresa del asiento."}
                )
        return attrs


class AsientoContableSerializer(serializers.ModelSerializer):
    detalles = DetalleAsientoSerializer(many=True, read_only=True, source="detalleasiento_set")
    ambito_display = serializers.CharField(source="get_ambito_display", read_only=True)
    diario_nombre = serializers.CharField(
        source="id_diario.nombre",
        read_only=True,
        allow_null=True,
        allow_blank=True,
        default="",
    )
    contra_asiento_id = serializers.SerializerMethodField()

    class Meta:
        model = AsientoContable
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_asiento",
            "detalles",
            "ambito",
            "ambito_display",
            "fecha_asiento",
            "numero_asiento",
            "descripcion",
            "id_documento_origen",
            "nombre_modelo_origen",
            "estado_asiento",
            "id_usuario_registro",
            "id_usuario_registro_temp",
            "fecha_creacion",
            "id_empresa",
            "id_diario",
            "diario_nombre",
            "asiento_revertido",
            "contra_asiento_id",
            "es_cierre",
        ]
        read_only_fields = ["id_asiento", "asiento_revertido", "es_cierre", "fecha_creacion"]

    @swagger_serializer_method(serializer_or_field=serializers.UUIDField(allow_null=True))
    def get_contra_asiento_id(self, obj: AsientoContable) -> str | None:
        try:
            contra = obj.contra_asiento
        except ObjectDoesNotExist:
            return None
        return str(contra.pk) if contra is not None else None

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Valida inmutabilidad de asientos no borradores, período abierto y pertenencia del diario."""
        from .services import PeriodoContableCerradoError, validar_periodo_contable_abierto

        if isinstance(self.instance, AsientoContable) and self.instance.estado_asiento != "BORRADOR":
            raise serializers.ValidationError(
                {
                    "estado_asiento": (
                        "Un asiento APROBADO o ANULADO es inmutable y no puede editarse; "
                        "los asientos aprobados se revierten mediante contra-asiento."
                    )
                }
            )
        nuevo_estado = attrs.get("estado_asiento")
        if nuevo_estado is not None and nuevo_estado != "BORRADOR":
            raise serializers.ValidationError(
                {
                    "estado_asiento": (
                        "No se puede fijar estado APROBADO o ANULADO directamente por API; "
                        "registre el asiento en BORRADOR y utilice las acciones /aprobar/ o /anular/."
                    )
                }
            )
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        diario = attrs.get("id_diario") if "id_diario" in attrs else getattr(self.instance, "id_diario", None)
        if empresa is not None and diario is not None and diario.id_empresa_id != empresa.pk:
            raise serializers.ValidationError({"id_diario": "El diario no pertenece a la empresa del asiento."})
        fecha_asiento = attrs.get("fecha_asiento") or getattr(self.instance, "fecha_asiento", None)
        if empresa is not None and fecha_asiento is not None:
            try:
                validar_periodo_contable_abierto(empresa, fecha_asiento)
            except PeriodoContableCerradoError as exc:
                raise serializers.ValidationError({"fecha_asiento": str(exc)}) from exc
        return attrs


class MapeoContableSerializer(serializers.ModelSerializer):
    """
    Mapeo tipo de asiento → cuentas (workstream F). Sin la fila correspondiente,
    `generar_asiento_o_fallar()` responde 422 ("falta mapeo X") en los flujos
    automáticos (CAMBIO_DIVISA, FACTURA_VENTA, …).
    """

    tipo_asiento_display = serializers.CharField(source="get_tipo_asiento_display", read_only=True)
    cuenta_debe_nombre = serializers.CharField(source="cuenta_debe.nombre_cuenta", read_only=True)
    cuenta_haber_nombre = serializers.CharField(source="cuenta_haber.nombre_cuenta", read_only=True)
    diario_nombre = serializers.CharField(
        source="id_diario.nombre",
        read_only=True,
        allow_null=True,
        allow_blank=True,
        default="",
    )

    class Meta:
        model = MapeoContable
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_mapeo",
            "tipo_asiento_display",
            "cuenta_debe_nombre",
            "cuenta_haber_nombre",
            "tipo_asiento",
            "descripcion_plantilla",
            "activo",
            "fecha_creacion",
            "id_empresa",
            "id_diario",
            "diario_nombre",
            "cuenta_debe",
            "cuenta_haber",
        ]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Las cuentas y el diario del mapeo deben pertenecer a la misma empresa del mapeo."""
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        for campo in ("cuenta_debe", "cuenta_haber"):
            cuenta = attrs.get(campo) or getattr(self.instance, campo, None)
            if empresa is not None and cuenta is not None and cuenta.id_empresa_id != empresa.pk:
                raise serializers.ValidationError({campo: "La cuenta no pertenece a la empresa del mapeo."})
        diario = attrs.get("id_diario") if "id_diario" in attrs else getattr(self.instance, "id_diario", None)
        if empresa is not None and diario is not None and diario.id_empresa_id != empresa.pk:
            raise serializers.ValidationError({"id_diario": "El diario no pertenece a la empresa del mapeo."})
        return attrs


class PeriodoContableSerializer(serializers.ModelSerializer):
    """Período contable mensual con trazabilidad de cierre y enlace al cierre anual."""

    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    asiento_cierre_numero = serializers.CharField(
        source="asiento_cierre.numero_asiento",
        read_only=True,
        allow_null=True,
        allow_blank=True,
        default="",
    )
    cerrado_por_username = serializers.CharField(
        source="cerrado_por.username",
        read_only=True,
        allow_null=True,
        allow_blank=True,
        default="",
    )

    class Meta:
        model = PeriodoContable
        fields = [
            "id_periodo",
            "id_empresa",
            "anio",
            "mes",
            "estado",
            "estado_display",
            "fecha_cierre",
            "cerrado_por",
            "cerrado_por_username",
            "asiento_cierre",
            "asiento_cierre_numero",
            "observaciones",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_periodo",
            "estado",
            "fecha_cierre",
            "cerrado_por",
            "asiento_cierre",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        anio = attrs.get("anio", getattr(self.instance, "anio", None))
        mes = attrs.get("mes", getattr(self.instance, "mes", None))
        if anio is not None and (anio < 1900 or anio > 2100):
            raise serializers.ValidationError({"anio": "El año contable debe estar entre 1900 y 2100."})
        if mes is not None and (mes < 1 or mes > 12):
            raise serializers.ValidationError({"mes": "El mes debe estar entre 1 y 12."})
        return attrs


class RevertirAsientoInputSerializer(serializers.Serializer):
    """Payload de entrada para ``POST /api/contabilidad/asientos-contables/{id}/revertir/``."""

    fecha_reversion = serializers.DateField(required=False, allow_null=True)
    motivo = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class CerrarPeriodoInputSerializer(serializers.Serializer):
    """Payload de entrada para ``POST /api/contabilidad/periodos-contables/cerrar/``."""

    id_empresa = serializers.UUIDField()
    anio = serializers.IntegerField(min_value=1900, max_value=2100)
    mes = serializers.IntegerField(min_value=1, max_value=12)
    observaciones = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class CerrarPeriodoDetalleInputSerializer(serializers.Serializer):
    """Payload de entrada para ``POST /api/contabilidad/periodos-contables/{id}/cerrar/``."""

    observaciones = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class ReabrirPeriodoInputSerializer(serializers.Serializer):
    """Payload de entrada para ``POST /api/contabilidad/periodos-contables/{id}/reabrir/``."""

    motivo = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class CerrarEjercicioInputSerializer(serializers.Serializer):
    """Payload de entrada para ``POST /api/contabilidad/periodos-contables/cerrar-ejercicio/``."""

    id_empresa = serializers.UUIDField()
    anio = serializers.IntegerField(min_value=1900, max_value=2100)
    cuenta_resultado_acumulado = serializers.UUIDField()
    fecha_cierre = serializers.DateField(required=False, allow_null=True)


class CerrarEjercicioResponseSerializer(serializers.Serializer):
    """Respuesta OpenAPI de ``POST /api/contabilidad/periodos-contables/cerrar-ejercicio/``."""

    anio = serializers.IntegerField(read_only=True)
    asiento_cierre = AsientoContableSerializer(read_only=True, allow_null=True)
    resultado_ejercicio = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    cantidad_cuentas_saldadas = serializers.IntegerField(read_only=True)
    periodos_cerrados = PeriodoContableSerializer(many=True, read_only=True)


class DetalleAsientoManualInputSerializer(serializers.Serializer):
    """Línea de entrada para ``POST /api/contabilidad/asientos-contables/manual/``."""

    id_cuenta_contable = serializers.UUIDField()
    debe = serializers.DecimalField(
        max_digits=18, decimal_places=2, min_value=Decimal("0.00"), default=Decimal("0.00")
    )
    haber = serializers.DecimalField(
        max_digits=18, decimal_places=2, min_value=Decimal("0.00"), default=Decimal("0.00")
    )
    descripcion_detalle = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    id_contacto = serializers.UUIDField(required=False, allow_null=True)
    id_centro_costo = serializers.UUIDField(required=False, allow_null=True)


class AsientoManualCreateSerializer(serializers.Serializer):
    """Payload de creación atómica de asiento contable manual multi-línea."""

    id_empresa = serializers.UUIDField(required=False, allow_null=True)
    fecha_asiento = serializers.DateField()
    descripcion = serializers.CharField(max_length=500)
    ambito = serializers.ChoiceField(choices=["FISCAL", "GERENCIAL"], default="FISCAL")
    id_diario = serializers.UUIDField(required=False, allow_null=True)
    numero_asiento = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    aprobar = serializers.BooleanField(required=False, default=False)
    lineas = DetalleAsientoManualInputSerializer(many=True)


class ActivoFijoSerializer(serializers.ModelSerializer):
    """Serializer de activos fijos con cálculo de valor en libros y validación multi-tenant."""

    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    valor_en_libros = serializers.SerializerMethodField()
    cuenta_activo_nombre = serializers.CharField(source="cuenta_activo.nombre_cuenta", read_only=True)
    cuenta_dep_acum_nombre = serializers.CharField(
        source="cuenta_depreciacion_acumulada.nombre_cuenta", read_only=True
    )
    cuenta_gasto_dep_nombre = serializers.CharField(source="cuenta_gasto_depreciacion.nombre_cuenta", read_only=True)

    class Meta:
        model = ActivoFijo
        fields = [
            "id_activo",
            "id_empresa",
            "codigo",
            "nombre",
            "descripcion",
            "fecha_adquisicion",
            "fecha_inicio_depreciacion",
            "costo_adquisicion",
            "valor_residual",
            "vida_util_meses",
            "depreciacion_acumulada",
            "valor_en_libros",
            "metodo_depreciacion",
            "estado",
            "estado_display",
            "cuenta_activo",
            "cuenta_activo_nombre",
            "cuenta_depreciacion_acumulada",
            "cuenta_dep_acum_nombre",
            "cuenta_gasto_depreciacion",
            "cuenta_gasto_dep_nombre",
            "id_centro_costo",
            "ambito",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_activo",
            "depreciacion_acumulada",
            "estado",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    @swagger_serializer_method(serializer_or_field=serializers.DecimalField(max_digits=18, decimal_places=2))
    def get_valor_en_libros(self, obj: ActivoFijo) -> Decimal:
        return Decimal(str(obj.costo_adquisicion)) - Decimal(str(obj.depreciacion_acumulada))

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        costo = attrs.get("costo_adquisicion", getattr(self.instance, "costo_adquisicion", None))
        residual = attrs.get("valor_residual", getattr(self.instance, "valor_residual", Decimal("0.00")))
        vida = attrs.get("vida_util_meses", getattr(self.instance, "vida_util_meses", None))

        if costo is not None and Decimal(str(costo)) <= Decimal("0.00"):
            raise serializers.ValidationError({"costo_adquisicion": "El costo de adquisición debe ser mayor a cero."})
        if residual is not None and Decimal(str(residual)) < Decimal("0.00"):
            raise serializers.ValidationError({"valor_residual": "El valor residual no puede ser negativo."})
        if costo is not None and residual is not None and Decimal(str(residual)) >= Decimal(str(costo)):
            raise serializers.ValidationError(
                {"valor_residual": "El valor residual debe ser menor al costo de adquisición."}
            )
        if vida is not None and int(vida) < 1:
            raise serializers.ValidationError({"vida_util_meses": "La vida útil debe ser al menos 1 mes."})

        if empresa is not None:
            for campo in ("cuenta_activo", "cuenta_depreciacion_acumulada", "cuenta_gasto_depreciacion"):
                cta = attrs.get(campo, getattr(self.instance, campo, None))
                if cta is not None:
                    if cta.id_empresa_id != empresa.pk or not cta.activo:
                        raise serializers.ValidationError(
                            {campo: "La cuenta contable no pertenece a la empresa o está inactiva."}
                        )
                    if not getattr(cta, "es_imputable", True):
                        raise serializers.ValidationError({campo: "La cuenta contable debe ser imputable."})
            cc = attrs.get("id_centro_costo", getattr(self.instance, "id_centro_costo", None))
            if cc is not None and cc.id_empresa_id != empresa.pk:
                raise serializers.ValidationError({"id_centro_costo": "El centro de costo no pertenece a la empresa."})
        return attrs


class DepreciacionActivoSerializer(serializers.ModelSerializer):
    activo_codigo = serializers.CharField(source="id_activo.codigo", read_only=True)
    activo_nombre = serializers.CharField(source="id_activo.nombre", read_only=True)
    asiento_numero = serializers.CharField(
        source="asiento_contable.numero_asiento",
        read_only=True,
        allow_null=True,
        allow_blank=True,
        default="",
    )

    class Meta:
        model = DepreciacionActivo
        fields = [
            "id_depreciacion",
            "id_empresa",
            "id_activo",
            "activo_codigo",
            "activo_nombre",
            "anio",
            "mes",
            "fecha_depreciacion",
            "monto_depreciado",
            "depreciacion_acumulada_posterior",
            "valor_libros_posterior",
            "asiento_contable",
            "asiento_numero",
            "usuario",
            "activo",
            "fecha_creacion",
        ]
        read_only_fields = fields


class EjecutarDepreciacionInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False, allow_null=True)
    anio = serializers.IntegerField(min_value=1900, max_value=2100)
    mes = serializers.IntegerField(min_value=1, max_value=12)


class EjecutarDepreciacionResponseSerializer(serializers.Serializer):
    anio = serializers.IntegerField(read_only=True)
    mes = serializers.IntegerField(read_only=True)
    fecha_depreciacion = serializers.DateField(read_only=True)
    activos_depreciados = serializers.IntegerField(read_only=True)
    monto_total = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    asientos = serializers.ListField(child=serializers.UUIDField(), read_only=True)
    depreciaciones = DepreciacionActivoSerializer(many=True, read_only=True)


class DarDeBajaActivoInputSerializer(serializers.Serializer):
    motivo = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class RevaluacionNIC21InputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False, allow_null=True)
    anio = serializers.IntegerField(min_value=1900, max_value=2100)
    mes = serializers.IntegerField(min_value=1, max_value=12)
    ambito = serializers.ChoiceField(choices=["FISCAL", "GERENCIAL"], required=False, default="FISCAL")
    tasa_cierre = serializers.DecimalField(
        max_digits=18, decimal_places=8, required=False, allow_null=True, min_value=Decimal("0.00000001")
    )
    cuentas_ids = serializers.ListField(child=serializers.UUIDField(), required=False)


class RevaluacionNIC21DetalleSerializer(serializers.Serializer):
    id_cuenta_contable = serializers.UUIDField(read_only=True)
    codigo_cuenta = serializers.CharField(read_only=True)
    nombre_cuenta = serializers.CharField(read_only=True)
    moneda_iso = serializers.CharField(read_only=True)
    saldo_me = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    saldo_libros = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    saldo_cierre = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    ajuste = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    tasa_cierre = serializers.DecimalField(max_digits=18, decimal_places=8, read_only=True)


class RevaluacionNIC21ResponseSerializer(serializers.Serializer):
    anio = serializers.IntegerField(read_only=True)
    mes = serializers.IntegerField(read_only=True)
    fecha_corte = serializers.DateField(read_only=True)
    ambito = serializers.CharField(read_only=True)
    ya_existia = serializers.BooleanField(read_only=True)
    asiento_id = serializers.UUIDField(allow_null=True, read_only=True)
    numero_asiento = serializers.CharField(allow_null=True, read_only=True)
    cuentas_revaluadas = serializers.IntegerField(read_only=True)
    diferencia_neta = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    detalles = RevaluacionNIC21DetalleSerializer(many=True, read_only=True)
