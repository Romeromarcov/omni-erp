"""Serializers (whitelist explícita CTF-005) para Flota Patrimonial (Plan 10 · PR-10.11)."""

from __future__ import annotations

from decimal import Decimal

from rest_framework import serializers

from apps.core.viewsets import get_empresa_primaria
from apps.gastos.models import CategoriaGasto
from apps.proveedores.models import Proveedor

from .models import (
    CargaCombustible,
    DetalleRepuestoMantenimiento,
    DocumentoVehiculo,
    HistorialAsignacionConductor,
    LecturaOdometro,
    MantenimientoVehiculo,
    UnidadFlota,
)


def _empresa_efectiva(serializer) -> str | None:
    if getattr(serializer, "instance", None) is not None:
        return str(serializer.instance.id_empresa_id)
    request = serializer.context.get("request") if hasattr(serializer, "context") else None
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False):
        prim = get_empresa_primaria(user)
        if prim is None:
            raise serializers.ValidationError({"id_empresa": "El usuario no tiene empresa asignada."})
        return str(prim.pk)
    return None


class UnidadFlotaSerializer(serializers.ModelSerializer):
    vehiculo_tms_placa = serializers.CharField(source="id_vehiculo_tms.placa", read_only=True)
    centro_costo_nombre = serializers.CharField(source="id_centro_costo.nombre", read_only=True)

    class Meta:
        model = UnidadFlota
        fields = [
            "id_unidad",
            "id_empresa",
            "codigo",
            "placa",
            "marca",
            "modelo",
            "anio",
            "vin_serial_carroceria",
            "serial_motor",
            "color",
            "tipo_unidad",
            "tipo_combustible",
            "estado",
            "odometro_actual_km",
            "capacidad_tanque_litros",
            "rendimiento_esperado_kml",
            "tolerancia_rendimiento_pct",
            "fecha_adquisicion",
            "costo_adquisicion_usd",
            "intervalo_mantenimiento_km",
            "proximo_mantenimiento_km",
            "id_vehiculo_tms",
            "vehiculo_tms_placa",
            "id_centro_costo",
            "centro_costo_nombre",
            "id_empleado_asignado",
            "conductor_asignado_nombre",
            "observaciones",
            "referencia_externa",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_unidad", "id_empresa", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        emp_ref = _empresa_efectiva(self)
        veh = (
            attrs.get("id_vehiculo_tms")
            if "id_vehiculo_tms" in attrs
            else getattr(self.instance, "id_vehiculo_tms", None)
        )
        cc = (
            attrs.get("id_centro_costo")
            if "id_centro_costo" in attrs
            else getattr(self.instance, "id_centro_costo", None)
        )
        empl = (
            attrs.get("id_empleado_asignado")
            if "id_empleado_asignado" in attrs
            else getattr(self.instance, "id_empleado_asignado", None)
        )
        if veh is not None and emp_ref is not None and str(veh.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_vehiculo_tms": "El vehículo TMS no pertenece a la empresa."})
        if cc is not None and emp_ref is not None and str(cc.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_centro_costo": "El centro de costo no pertenece a la empresa."})
        if empl is not None and emp_ref is not None and str(empl.empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_empleado_asignado": "El empleado no pertenece a la empresa."})
        return attrs


class LecturaOdometroSerializer(serializers.ModelSerializer):
    unidad_codigo = serializers.CharField(source="id_unidad.codigo", read_only=True)
    unidad_placa = serializers.CharField(source="id_unidad.placa", read_only=True)

    class Meta:
        model = LecturaOdometro
        fields = [
            "id_lectura",
            "id_empresa",
            "id_unidad",
            "unidad_codigo",
            "unidad_placa",
            "fecha_lectura",
            "odometro_km",
            "origen",
            "observaciones",
            "registrado_por",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_lectura",
            "id_empresa",
            "registrado_por",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        emp_ref = _empresa_efectiva(self)
        unidad = attrs.get("id_unidad") or getattr(self.instance, "id_unidad", None)
        if unidad is not None and emp_ref is not None and str(unidad.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_unidad": "La unidad de flota no pertenece a la empresa."})
        return attrs


class CargaCombustibleSerializer(serializers.ModelSerializer):
    unidad_codigo = serializers.CharField(source="id_unidad.codigo", read_only=True)
    unidad_placa = serializers.CharField(source="id_unidad.placa", read_only=True)
    moneda_codigo = serializers.CharField(source="id_moneda.codigo_iso", read_only=True)

    generar_gasto = serializers.BooleanField(write_only=True, required=False, default=False)
    aprobar_gasto_auto = serializers.BooleanField(write_only=True, required=False, default=False)
    id_categoria_gasto = serializers.PrimaryKeyRelatedField(
        queryset=CategoriaGasto.objects.all(), write_only=True, required=False, allow_null=True
    )
    id_proveedor = serializers.PrimaryKeyRelatedField(
        queryset=Proveedor.objects.all(), write_only=True, required=False, allow_null=True
    )

    class Meta:
        model = CargaCombustible
        fields = [
            "id_carga",
            "id_empresa",
            "id_unidad",
            "unidad_codigo",
            "unidad_placa",
            "fecha_carga",
            "tipo_combustible",
            "litros",
            "precio_unitario_usd",
            "monto_total_usd",
            "id_moneda",
            "moneda_codigo",
            "monto_moneda_original",
            "tasa_cambio",
            "odometro_km",
            "odometro_anterior_km",
            "km_recorridos",
            "rendimiento_kml",
            "tanque_lleno",
            "alerta_consumo",
            "motivo_alerta",
            "estacion_servicio",
            "numero_comprobante",
            "ambito",
            "id_gasto",
            "observaciones",
            "generar_gasto",
            "aprobar_gasto_auto",
            "id_categoria_gasto",
            "id_proveedor",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_carga",
            "id_empresa",
            "odometro_anterior_km",
            "km_recorridos",
            "rendimiento_kml",
            "alerta_consumo",
            "motivo_alerta",
            "id_gasto",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        emp_ref = _empresa_efectiva(self)
        unidad = attrs.get("id_unidad") or getattr(self.instance, "id_unidad", None)
        cat = attrs.get("id_categoria_gasto")
        prov = attrs.get("id_proveedor")
        if unidad is not None and emp_ref is not None and str(unidad.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_unidad": "La unidad de flota no pertenece a la empresa."})
        if cat is not None and emp_ref is not None and str(cat.id_empresa_id) != emp_ref:
            raise serializers.ValidationError(
                {"id_categoria_gasto": "La categoría de gasto no pertenece a la empresa."}
            )
        if prov is not None and emp_ref is not None and str(prov.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_proveedor": "El proveedor no pertenece a la empresa."})
        return attrs


class DetalleRepuestoMantenimientoSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="id_producto.nombre_producto", read_only=True)
    almacen_nombre = serializers.CharField(source="id_almacen.nombre_almacen", read_only=True)

    class Meta:
        model = DetalleRepuestoMantenimiento
        fields = [
            "id_detalle_repuesto",
            "id_empresa",
            "id_mantenimiento",
            "id_producto",
            "producto_nombre",
            "id_almacen",
            "almacen_nombre",
            "cantidad",
            "costo_unitario_usd",
            "costo_total_usd",
            "id_movimiento_inventario",
            "observaciones",
            "activo",
            "fecha_creacion",
        ]
        read_only_fields = fields


class MantenimientoVehiculoSerializer(serializers.ModelSerializer):
    unidad_codigo = serializers.CharField(source="id_unidad.codigo", read_only=True)
    unidad_placa = serializers.CharField(source="id_unidad.placa", read_only=True)
    proveedor_nombre = serializers.CharField(source="id_proveedor.razon_social", read_only=True)
    repuestos = DetalleRepuestoMantenimientoSerializer(many=True, read_only=True)

    class Meta:
        model = MantenimientoVehiculo
        fields = [
            "id_mantenimiento",
            "id_empresa",
            "id_unidad",
            "unidad_codigo",
            "unidad_placa",
            "tipo",
            "estado",
            "titulo",
            "descripcion",
            "fecha_programada",
            "fecha_inicio",
            "fecha_completado",
            "odometro_km",
            "proximo_servicio_km",
            "costo_mano_obra_usd",
            "costo_repuestos_usd",
            "costo_total_usd",
            "ambito",
            "taller_externo",
            "numero_factura",
            "id_proveedor",
            "proveedor_nombre",
            "id_gasto",
            "id_factura_compra",
            "id_cuenta_por_pagar",
            "repuestos",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_mantenimiento",
            "id_empresa",
            "estado",
            "fecha_inicio",
            "fecha_completado",
            "costo_total_usd",
            "id_gasto",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        emp_ref = _empresa_efectiva(self)
        unidad = attrs.get("id_unidad") or getattr(self.instance, "id_unidad", None)
        prov = attrs.get("id_proveedor") if "id_proveedor" in attrs else getattr(self.instance, "id_proveedor", None)
        fc = (
            attrs.get("id_factura_compra")
            if "id_factura_compra" in attrs
            else getattr(self.instance, "id_factura_compra", None)
        )
        cxp = (
            attrs.get("id_cuenta_por_pagar")
            if "id_cuenta_por_pagar" in attrs
            else getattr(self.instance, "id_cuenta_por_pagar", None)
        )
        if unidad is not None and emp_ref is not None and str(unidad.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_unidad": "La unidad de flota no pertenece a la empresa."})
        if prov is not None and emp_ref is not None and str(prov.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_proveedor": "El proveedor no pertenece a la empresa."})
        if fc is not None and emp_ref is not None and str(fc.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_factura_compra": "La factura no pertenece a la empresa."})
        if cxp is not None and emp_ref is not None and str(cxp.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_cuenta_por_pagar": "La CxP no pertenece a la empresa."})
        return attrs


class DocumentoVehiculoSerializer(serializers.ModelSerializer):
    unidad_codigo = serializers.CharField(source="id_unidad.codigo", read_only=True)
    unidad_placa = serializers.CharField(source="id_unidad.placa", read_only=True)

    class Meta:
        model = DocumentoVehiculo
        fields = [
            "id_documento",
            "id_empresa",
            "id_unidad",
            "unidad_codigo",
            "unidad_placa",
            "tipo_documento",
            "numero_documento",
            "entidad_emisora",
            "fecha_emision",
            "fecha_vencimiento",
            "dias_alerta_previa",
            "costo_prima_usd",
            "estado",
            "ultima_alerta_en",
            "archivo_url",
            "observaciones",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_documento",
            "id_empresa",
            "ultima_alerta_en",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        emp_ref = _empresa_efectiva(self)
        unidad = attrs.get("id_unidad") or getattr(self.instance, "id_unidad", None)
        if unidad is not None and emp_ref is not None and str(unidad.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_unidad": "La unidad de flota no pertenece a la empresa."})
        return attrs


class HistorialAsignacionConductorSerializer(serializers.ModelSerializer):
    unidad_codigo = serializers.CharField(source="id_unidad.codigo", read_only=True)
    unidad_placa = serializers.CharField(source="id_unidad.placa", read_only=True)

    class Meta:
        model = HistorialAsignacionConductor
        fields = [
            "id_asignacion",
            "id_empresa",
            "id_unidad",
            "unidad_codigo",
            "unidad_placa",
            "id_empleado",
            "id_conductor_tms",
            "conductor_nombre",
            "conductor_cedula",
            "fecha_inicio",
            "fecha_fin",
            "odometro_inicio_km",
            "odometro_fin_km",
            "vigente",
            "observaciones",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_asignacion",
            "id_empresa",
            "fecha_fin",
            "odometro_fin_km",
            "vigente",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        emp_ref = _empresa_efectiva(self)
        unidad = attrs.get("id_unidad") or getattr(self.instance, "id_unidad", None)
        empl = attrs.get("id_empleado")
        cond = attrs.get("id_conductor_tms")
        if unidad is not None and emp_ref is not None and str(unidad.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_unidad": "La unidad de flota no pertenece a la empresa."})
        if empl is not None and emp_ref is not None and str(empl.empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_empleado": "El empleado no pertenece a la empresa."})
        if cond is not None and emp_ref is not None and str(cond.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_conductor_tms": "El conductor TMS no pertenece a la empresa."})
        return attrs


# ── Input Serializers específicos para Swagger / Actions ─────────────────────


class FlotaRegistrarOdometroInputSerializer(serializers.Serializer):
    odometro_km = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.00"))
    fecha_lectura = serializers.DateTimeField(required=False, allow_null=True)
    origen = serializers.ChoiceField(choices=LecturaOdometro.ORIGENES, required=False, default="MANUAL")
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")


class FlotaAsignarConductorInputSerializer(serializers.Serializer):
    conductor_nombre = serializers.CharField(required=False, allow_blank=True, default="", max_length=150)
    conductor_cedula = serializers.CharField(required=False, allow_blank=True, default="", max_length=30)
    id_empleado = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    id_conductor_tms = serializers.UUIDField(required=False, allow_null=True)
    fecha_inicio = serializers.DateTimeField(required=False, allow_null=True)
    odometro_inicio_km = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True, min_value=Decimal("0.00")
    )
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")


class FlotaIniciarMantenimientoInputSerializer(serializers.Serializer):
    fecha_inicio = serializers.DateField(required=False, allow_null=True)


class FlotaRepuestoItemInputSerializer(serializers.Serializer):
    id_producto = serializers.UUIDField()
    id_almacen = serializers.UUIDField()
    cantidad = serializers.DecimalField(max_digits=18, decimal_places=4, min_value=Decimal("0.0001"))
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")


class FlotaConsumirRepuestosInputSerializer(serializers.Serializer):
    repuestos = FlotaRepuestoItemInputSerializer(many=True, allow_empty=False)


class FlotaCompletarMantenimientoInputSerializer(serializers.Serializer):
    fecha_completado = serializers.DateField(required=False, allow_null=True)
    odometro_km = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True, min_value=Decimal("0.00")
    )
    costo_mano_obra_usd = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True, min_value=Decimal("0.00")
    )
    costo_repuestos_usd = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True, min_value=Decimal("0.00")
    )
    proximo_servicio_km = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True, min_value=Decimal("0.00")
    )
    taller_externo = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=150)
    numero_factura = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=80)
    id_proveedor = serializers.UUIDField(required=False, allow_null=True)
    generar_gasto = serializers.BooleanField(required=False, default=False)
    aprobar_gasto_auto = serializers.BooleanField(required=False, default=False)
    id_categoria_gasto = serializers.UUIDField(required=False, allow_null=True)
    id_moneda = serializers.UUIDField(required=False, allow_null=True)
    tasa_cambio = serializers.DecimalField(
        max_digits=18, decimal_places=6, required=False, default=Decimal("1.000000"), min_value=Decimal("0.000001")
    )
    repuestos = FlotaRepuestoItemInputSerializer(many=True, required=False, default=list)


class FlotaEvaluarVencimientosInputSerializer(serializers.Serializer):
    fecha_referencia = serializers.DateField(required=False, allow_null=True)
