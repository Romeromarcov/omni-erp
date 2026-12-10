"""Serializers CTF-005 (whitelist explícita) para Logística TMS Inteligente y Plan 12 Ola C."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import DataError, IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from apps.core.viewsets import get_empresa_primaria, get_empresas_visible

from .models import (
    CausalNovedadDespacho,
    Conductor,
    DevolucionPuertaRuta,
    ParadaEntrega,
    RutaDespacho,
    TarifaFlete,
    Vehiculo,
    ZonaLogistica,
)
from .services_tms import (
    TMSError,
    _normalizar_items_devolucion_puerta,
    agrupar_paradas_por_cliente,
    resolver_cliente_y_documentos_parada,
    resumen_empaque_parada,
    resumen_empaque_ruta,
)

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _validar_texto_limpio(valor: Any, campo: str) -> None:
    if isinstance(valor, str) and ("\x00" in valor or _CONTROL_CHARS_RE.search(valor)):
        raise serializers.ValidationError(
            {campo: "El campo contiene caracteres de control o bytes NUL no permitidos."}
        )


def _empresa_efectiva(serializer) -> str | None:
    if getattr(serializer, "instance", None) is not None:
        return str(serializer.instance.id_empresa_id)
    request = serializer.context.get("request") if hasattr(serializer, "context") else None
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False):
        emp_attr = getattr(user, "empresa", None)
        if emp_attr is not None and hasattr(emp_attr, "pk"):
            return str(emp_attr.pk)
        prim = get_empresa_primaria(user)
        if prim is None:
            raise serializers.ValidationError({"id_empresa": "El usuario no tiene empresa asignada."})
        return str(prim.pk)
    return None


class _SafeSaveSerializerMixin:
    """Convierte errores de integridad/rango de BD en HTTP 400 determinístico (anti-500 Schemathesis)."""

    def save(self, **kwargs):
        try:
            with transaction.atomic():
                return super().save(**kwargs)  # type: ignore[misc]
        except DjangoValidationError as exc:
            detail = exc.message_dict if hasattr(exc, "message_dict") else {"detail": exc.messages}
            raise serializers.ValidationError(detail) from exc
        except (IntegrityError, DataError) as exc:
            raise serializers.ValidationError(
                {"detail": "Conflicto de integridad o formato en los datos suministrados."}
            ) from exc


class ZonaLogisticaSerializer(_SafeSaveSerializerMixin, serializers.ModelSerializer):
    centro_lat = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-90"),
        max_value=Decimal("90"),
    )
    centro_lng = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-180"),
        max_value=Decimal("180"),
    )
    radio_km = serializers.DecimalField(
        max_digits=8,
        decimal_places=2,
        required=False,
        default=Decimal("15.00"),
        min_value=Decimal("0"),
        max_value=Decimal("999999.99"),
    )
    tarifa_base_usd = serializers.DecimalField(
        max_digits=14,
        decimal_places=4,
        required=False,
        default=Decimal("0"),
        min_value=Decimal("0"),
        max_value=Decimal("9999999999.9999"),
    )
    tiempo_servicio_min = serializers.IntegerField(required=False, default=15, min_value=0, max_value=1440)

    class Meta:
        model = ZonaLogistica
        fields = [
            "id_zona",
            "id_empresa",
            "codigo",
            "nombre",
            "ciudad",
            "estado_provincia",
            "centro_lat",
            "centro_lng",
            "radio_km",
            "tarifa_base_usd",
            "tiempo_servicio_min",
            "observaciones",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_zona", "id_empresa", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        for campo in ("codigo", "nombre", "ciudad", "estado_provincia", "observaciones"):
            _validar_texto_limpio(attrs.get(campo), campo)
        return attrs


class TarifaFleteSerializer(_SafeSaveSerializerMixin, serializers.ModelSerializer):
    zona_nombre = serializers.CharField(source="id_zona.nombre", read_only=True)
    monto_base_usd = serializers.DecimalField(
        max_digits=14, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("9999999999.9999")
    )
    tarifa_unidad_usd = serializers.DecimalField(
        max_digits=14, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("9999999999.9999")
    )
    minimo_usd = serializers.DecimalField(
        max_digits=14, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("9999999999.9999")
    )

    class Meta:
        model = TarifaFlete
        fields = [
            "id_tarifa",
            "id_empresa",
            "id_zona",
            "zona_nombre",
            "tipo_calculo",
            "monto_base_usd",
            "tarifa_unidad_usd",
            "minimo_usd",
            "moneda_referencia",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_tarifa", "id_empresa", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        _validar_texto_limpio(attrs.get("moneda_referencia"), "moneda_referencia")
        zona = attrs.get("id_zona") or getattr(self.instance, "id_zona", None)
        emp_ref = _empresa_efectiva(self)
        if zona is not None and emp_ref is not None and str(zona.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_zona": "La zona logística no pertenece a la empresa."})
        return attrs


class VehiculoSerializer(_SafeSaveSerializerMixin, serializers.ModelSerializer):
    capacidad_kg = serializers.DecimalField(
        max_digits=14,
        decimal_places=4,
        required=False,
        default=Decimal("1000.0000"),
        min_value=Decimal("0.0001"),
        max_value=Decimal("9999999999.9999"),
    )
    capacidad_m3 = serializers.DecimalField(
        max_digits=12,
        decimal_places=4,
        required=False,
        default=Decimal("10.0000"),
        min_value=Decimal("0.0001"),
        max_value=Decimal("99999999.9999"),
    )
    capacidad_paletas = serializers.DecimalField(
        max_digits=8,
        decimal_places=2,
        required=False,
        default=Decimal("0"),
        min_value=Decimal("0"),
        max_value=Decimal("999999.99"),
    )
    capacidad_litros = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        default=Decimal("0"),
        min_value=Decimal("0"),
        max_value=Decimal("9999999999.99"),
    )
    velocidad_promedio_kmh = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        default=Decimal("35.00"),
        min_value=Decimal("0.01"),
        max_value=Decimal("300.00"),
    )
    kilometraje_actual = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        default=Decimal("0.00"),
        min_value=Decimal("0.00"),
        max_value=Decimal("9999999999.99"),
    )
    latitud_actual = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-90"),
        max_value=Decimal("90"),
    )
    longitud_actual = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-180"),
        max_value=Decimal("180"),
    )

    class Meta:
        model = Vehiculo
        fields = [
            "id_vehiculo",
            "id_empresa",
            "placa",
            "marca_modelo",
            "tipo_vehiculo",
            "capacidad_kg",
            "capacidad_m3",
            "capacidad_paletas",
            "capacidad_litros",
            "velocidad_promedio_kmh",
            "estado",
            "kilometraje_actual",
            "latitud_actual",
            "longitud_actual",
            "gps_actualizado_en",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_vehiculo", "id_empresa", "gps_actualizado_en", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        for campo in ("placa", "marca_modelo"):
            _validar_texto_limpio(attrs.get(campo), campo)
        lat = attrs.get("latitud_actual")
        lng = attrs.get("longitud_actual")
        if lat is not None and (lat < Decimal("-90") or lat > Decimal("90")):
            raise serializers.ValidationError({"latitud_actual": "Latitud fuera de rango [-90, 90]."})
        if lng is not None and (lng < Decimal("-180") or lng > Decimal("180")):
            raise serializers.ValidationError({"longitud_actual": "Longitud fuera de rango [-180, 180]."})
        if self.instance is not None and "estado" in attrs and self.instance.estado == "EN_RUTA":
            if attrs["estado"] != "EN_RUTA":
                raise serializers.ValidationError(
                    {"estado": "No se puede cambiar manualmente el estado de un vehículo EN_RUTA."}
                )
        return attrs


class ConductorSerializer(_SafeSaveSerializerMixin, serializers.ModelSerializer):
    """Serializer seguro de Conductor (JAMÁS expone ``pin_portal_hash``)."""

    vehiculo_placa = serializers.CharField(source="id_vehiculo_asignado.placa", read_only=True)
    grado_licencia = serializers.CharField(max_length=20, required=False, allow_blank=True)
    fecha_vencimiento_licencia = serializers.DateField(required=False, allow_null=True)
    pin_configurado = serializers.BooleanField(read_only=True)

    class Meta:
        model = Conductor
        fields = [
            "id_conductor",
            "id_empresa",
            "id_empleado",
            "id_usuario",
            "nombre_completo",
            "cedula",
            "telefono",
            "licencia_grado",
            "grado_licencia",
            "licencia_vence",
            "fecha_vencimiento_licencia",
            "fecha_vencimiento_certificado_medico",
            "pin_configurado",
            "intentos_fallidos_pin",
            "bloqueado_pin_hasta",
            "id_vehiculo_asignado",
            "vehiculo_placa",
            "disponible",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_conductor",
            "id_empresa",
            "pin_configurado",
            "intentos_fallidos_pin",
            "bloqueado_pin_hasta",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        for campo in ("nombre_completo", "cedula", "telefono", "licencia_grado", "grado_licencia"):
            _validar_texto_limpio(attrs.get(campo), campo)

        if "grado_licencia" in attrs:
            val_grado = attrs.pop("grado_licencia")
            if "licencia_grado" not in attrs:
                attrs["licencia_grado"] = val_grado
        if "fecha_vencimiento_licencia" in attrs:
            val_vence = attrs.pop("fecha_vencimiento_licencia")
            if "licencia_vence" not in attrs:
                attrs["licencia_vence"] = val_vence

        emp_ref = _empresa_efectiva(self)
        veh = attrs.get("id_vehiculo_asignado") or getattr(self.instance, "id_vehiculo_asignado", None)
        empl = attrs.get("id_empleado") or getattr(self.instance, "id_empleado", None)
        usr = attrs.get("id_usuario")
        if usr is None and "id_usuario" not in attrs and self.instance is not None:
            usr = self.instance.id_usuario
        if veh is not None and emp_ref is not None and str(veh.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_vehiculo_asignado": "El vehículo no pertenece a la empresa."})
        if empl is not None and emp_ref is not None and str(empl.empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_empleado": "El empleado no pertenece a la empresa."})
        if (
            usr is not None
            and emp_ref is not None
            and not (getattr(usr, "es_superusuario_omni", False) or getattr(usr, "is_superuser", False))
            and not usr.empresas.filter(pk=emp_ref).exists()
        ):
            raise serializers.ValidationError({"id_usuario": "El usuario asignado no pertenece a la empresa."})
        return attrs


class ParadaEntregaSerializer(serializers.ModelSerializer):
    despacho_numero = serializers.CharField(source="id_despacho.numero_despacho", read_only=True)
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    items_parada = serializers.SerializerMethodField()
    total_cajas = serializers.SerializerMethodField()
    total_unidades_sueltas = serializers.SerializerMethodField()
    etiqueta_empaque = serializers.SerializerMethodField()
    cliente_id = serializers.SerializerMethodField()
    cliente_nombre = serializers.SerializerMethodField()
    cliente_rif = serializers.SerializerMethodField()
    documentos_fiscales = serializers.SerializerMethodField()

    def _cache_resumen(self, obj: ParadaEntrega) -> dict[str, Any]:
        cache_attr = "_resumen_empaque_cache"
        cached = getattr(obj, cache_attr, None)
        if cached is None:
            cached = resumen_empaque_parada(obj)
            setattr(obj, cache_attr, cached)
        return cached

    def _cache_cliente(self, obj: ParadaEntrega) -> dict[str, Any]:
        cache_attr = "_info_cliente_cache"
        cached = getattr(obj, cache_attr, None)
        if cached is None:
            cached = resolver_cliente_y_documentos_parada(obj)
            setattr(obj, cache_attr, cached)
        return cached

    def get_items_parada(self, obj: ParadaEntrega) -> list[dict]:
        return list(self._cache_resumen(obj)["items_parada"])

    def get_total_cajas(self, obj: ParadaEntrega) -> int:
        return int(self._cache_resumen(obj)["total_cajas"])

    def get_total_unidades_sueltas(self, obj: ParadaEntrega) -> int | float:
        return self._cache_resumen(obj)["total_unidades_sueltas"]

    def get_etiqueta_empaque(self, obj: ParadaEntrega) -> str:
        return str(self._cache_resumen(obj)["etiqueta_empaque"])

    def get_cliente_id(self, obj: ParadaEntrega) -> str | None:
        return self._cache_cliente(obj)["id_cliente"]

    def get_cliente_nombre(self, obj: ParadaEntrega) -> str:
        return str(self._cache_cliente(obj)["cliente_nombre"])

    def get_cliente_rif(self, obj: ParadaEntrega) -> str:
        return str(self._cache_cliente(obj)["cliente_rif"])

    def get_documentos_fiscales(self, obj: ParadaEntrega) -> list[str]:
        return list(self._cache_cliente(obj)["documentos"])

    class Meta:
        model = ParadaEntrega
        fields = [
            "id_parada",
            "id_empresa",
            "id_ruta",
            "id_despacho",
            "despacho_numero",
            "id_direccion_cliente",
            "cliente_id",
            "cliente_nombre",
            "cliente_rif",
            "documentos_fiscales",
            "secuencia",
            "estado",
            "estado_display",
            "latitud",
            "longitud",
            "direccion_texto",
            "distancia_tramo_km",
            "eta_estimada",
            "fecha_llegada_real",
            "token_tracking",
            "epod_receptor_nombre",
            "epod_receptor_cedula",
            "epod_firma_base64",
            "epod_foto_url",
            "epod_latitud",
            "epod_longitud",
            "epod_observaciones",
            "motivo_rechazo",
            "monto_cobrado_en_sitio",
            "id_pago_cobro",
            "alerta_desviacion_gps_metros",
            "total_cajas",
            "total_unidades_sueltas",
            "etiqueta_empaque",
            "items_parada",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields


class RutaDespachoSerializer(_SafeSaveSerializerMixin, serializers.ModelSerializer):
    paradas = ParadaEntregaSerializer(many=True, read_only=True)
    vehiculo_placa = serializers.CharField(source="id_vehiculo.placa", read_only=True)
    conductor_nombre = serializers.CharField(source="id_conductor.nombre_completo", read_only=True)
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    origen_lat = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-90"),
        max_value=Decimal("90"),
    )
    origen_lng = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-180"),
        max_value=Decimal("180"),
    )
    kilometraje_final = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0"),
        max_value=Decimal("9999999999.99"),
    )
    tiene_acceso_qr = serializers.SerializerMethodField()
    total_cajas = serializers.SerializerMethodField()
    total_unidades_sueltas = serializers.SerializerMethodField()
    etiqueta_empaque = serializers.SerializerMethodField()
    paradas_agrupadas_por_cliente = serializers.SerializerMethodField()

    def _cache_empaque(self, obj: RutaDespacho) -> dict[str, Any]:
        cached = getattr(obj, "_resumen_ruta_cache", None)
        if cached is None:
            cached = resumen_empaque_ruta(obj)
            setattr(obj, "_resumen_ruta_cache", cached)
        return cached

    def get_tiene_acceso_qr(self, obj: RutaDespacho) -> bool:
        return bool(
            obj.token_acceso_qr
            and obj.token_acceso_expira_en is not None
            and obj.token_acceso_expira_en > timezone.now()
        )

    def get_total_cajas(self, obj: RutaDespacho) -> int:
        return int(self._cache_empaque(obj)["total_cajas"])

    def get_total_unidades_sueltas(self, obj: RutaDespacho) -> int | float:
        return self._cache_empaque(obj)["total_unidades_sueltas"]

    def get_etiqueta_empaque(self, obj: RutaDespacho) -> str:
        return str(self._cache_empaque(obj)["etiqueta_empaque"])

    def get_paradas_agrupadas_por_cliente(self, obj: RutaDespacho) -> list[dict]:
        return agrupar_paradas_por_cliente(obj)

    class Meta:
        model = RutaDespacho
        fields = [
            "id_ruta",
            "id_empresa",
            "codigo",
            "fecha_ruta",
            "id_almacen_origen",
            "origen_lat",
            "origen_lng",
            "id_vehiculo",
            "vehiculo_placa",
            "id_conductor",
            "conductor_nombre",
            "id_zona",
            "estado",
            "estado_display",
            "distancia_estimada_km",
            "duracion_estimada_min",
            "peso_total_kg",
            "volumen_total_m3",
            "costo_flete_estimado_usd",
            "proveedor_delivery_externo",
            "referencia_delivery_externo",
            "tracking_url_externo",
            "id_guia_imprenta_digital",
            "guia_numero_control",
            "fecha_inicio",
            "fecha_fin",
            "kilometraje_final",
            "ayudante_nombre",
            "ayudante_cedula",
            "numeros_precinto",
            "alertas_cumplimiento",
            "tiene_acceso_qr",
            "token_acceso_expira_en",
            "total_cajas",
            "total_unidades_sueltas",
            "etiqueta_empaque",
            "observaciones",
            "paradas",
            "paradas_agrupadas_por_cliente",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_ruta",
            "id_empresa",
            "estado",
            "distancia_estimada_km",
            "duracion_estimada_min",
            "peso_total_kg",
            "volumen_total_m3",
            "costo_flete_estimado_usd",
            "referencia_delivery_externo",
            "tracking_url_externo",
            "id_guia_imprenta_digital",
            "guia_numero_control",
            "fecha_inicio",
            "fecha_fin",
            "alertas_cumplimiento",
            "tiene_acceso_qr",
            "token_acceso_expira_en",
            "total_cajas",
            "total_unidades_sueltas",
            "etiqueta_empaque",
            "paradas_agrupadas_por_cliente",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        for campo in ("codigo", "ayudante_nombre", "ayudante_cedula", "numeros_precinto", "observaciones"):
            _validar_texto_limpio(attrs.get(campo), campo)
        if self.instance is not None and self.instance.estado != "PLANIFICADA":
            raise serializers.ValidationError(
                {"estado": f"No se puede modificar una ruta en estado {self.instance.estado}."}
            )
        request = self.context.get("request") if hasattr(self, "context") else None
        user = getattr(request, "user", None)
        visibles = (
            {str(pk) for pk in get_empresas_visible(user).values_list("pk", flat=True)}
            if user is not None and getattr(user, "is_authenticated", False)
            else None
        )
        emp_ref = _empresa_efectiva(self)
        if emp_ref is not None and visibles is not None and emp_ref not in visibles:
            raise serializers.ValidationError({"id_empresa": "Empresa fuera de su alcance."})

        alm = attrs.get("id_almacen_origen") or getattr(self.instance, "id_almacen_origen", None)
        veh = attrs.get("id_vehiculo") or getattr(self.instance, "id_vehiculo", None)
        cond = attrs.get("id_conductor") or getattr(self.instance, "id_conductor", None)
        zona = attrs.get("id_zona") or getattr(self.instance, "id_zona", None)
        if alm is not None and emp_ref is not None and str(alm.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_almacen_origen": "El almacén no pertenece a la empresa."})
        if veh is not None and emp_ref is not None and str(veh.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_vehiculo": "El vehículo no pertenece a la empresa."})
        if cond is not None and emp_ref is not None and str(cond.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_conductor": "El conductor no pertenece a la empresa."})
        if zona is not None and emp_ref is not None and str(zona.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_zona": "La zona no pertenece a la empresa."})
        return attrs


class CausalNovedadDespachoSerializer(_SafeSaveSerializerMixin, serializers.ModelSerializer):
    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)

    class Meta:
        model = CausalNovedadDespacho
        fields = [
            "id_causal",
            "id_empresa",
            "codigo",
            "nombre",
            "tipo",
            "tipo_display",
            "requiere_foto",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_causal", "id_empresa", "tipo_display", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        for campo in ("codigo", "nombre"):
            _validar_texto_limpio(attrs.get(campo), campo)
        if "codigo" in attrs and isinstance(attrs["codigo"], str):
            attrs["codigo"] = attrs["codigo"].strip().upper()
            if not attrs["codigo"]:
                raise serializers.ValidationError({"codigo": "El código de causal no puede estar vacío."})
        return attrs


class ItemDevolucionPuertaInputSerializer(serializers.Serializer):
    id_producto = serializers.UUIDField(required=False, allow_null=True)
    sku = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    nombre_producto = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    cantidad = serializers.DecimalField(
        max_digits=18,
        decimal_places=4,
        min_value=Decimal("0.0001"),
        max_value=Decimal("1000000.0000"),
    )
    unidades_por_caja = serializers.IntegerField(required=False, min_value=1, max_value=100000)
    lote = serializers.CharField(max_length=60, required=False, allow_blank=True, default="")
    estado = serializers.CharField(max_length=40, required=False, allow_blank=True, default="BUEN_ESTADO")

    def validate(self, attrs):
        for campo in ("sku", "nombre_producto", "lote", "estado"):
            _validar_texto_limpio(attrs.get(campo), campo)
        if (
            not attrs.get("id_producto")
            and not (attrs.get("sku") or "").strip()
            and not (attrs.get("nombre_producto") or "").strip()
        ):
            raise serializers.ValidationError(
                "Cada ítem devuelto debe indicar 'id_producto', 'sku' o 'nombre_producto'."
            )
        return attrs


class RegistrarDevolucionPuertaInputSerializer(serializers.Serializer):
    id_ruta = serializers.UUIDField(required=False, allow_null=True)
    id_parada = serializers.UUIDField(required=False, allow_null=True)
    id_cliente = serializers.UUIDField()
    id_factura_historica = serializers.UUIDField(required=False, allow_null=True)
    causal = serializers.UUIDField(required=False, allow_null=True)
    items = ItemDevolucionPuertaInputSerializer(many=True, allow_empty=False)
    foto_evidencia = serializers.CharField(max_length=350_000, required=False, allow_blank=True, default="")
    latitud = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-90"),
        max_value=Decimal("90"),
    )
    longitud = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-180"),
        max_value=Decimal("180"),
    )
    observaciones = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")

    def validate_id_ruta(self, value):
        empresa = self.context.get("empresa")
        if value is not None and empresa is not None:
            if not RutaDespacho.objects.filter(pk=value, id_empresa=empresa, activo=True).exists():
                raise serializers.ValidationError("La ruta no existe en la empresa.")
        return value

    def validate_id_parada(self, value):
        empresa = self.context.get("empresa")
        if value is not None and empresa is not None:
            if not ParadaEntrega.objects.filter(pk=value, id_empresa=empresa, activo=True).exists():
                raise serializers.ValidationError("La parada no existe en la empresa.")
        return value

    def validate_id_cliente(self, value):
        empresa = self.context.get("empresa")
        if value is not None and empresa is not None:
            from apps.crm.models import Cliente

            if not Cliente.objects.filter(pk=value, id_empresa=empresa, activo=True).exists():
                raise serializers.ValidationError("El cliente no existe en la empresa.")
        return value

    def validate_id_factura_historica(self, value):
        empresa = self.context.get("empresa")
        if value is not None and empresa is not None:
            from apps.ventas.models import FacturaFiscal

            if not FacturaFiscal.objects.filter(pk=value, id_empresa=empresa).exists():
                raise serializers.ValidationError("La factura histórica no pertenece a la empresa.")
        return value

    def validate_causal(self, value):
        empresa = self.context.get("empresa")
        if value is not None and empresa is not None:
            if not CausalNovedadDespacho.objects.filter(pk=value, id_empresa=empresa, activo=True).exists():
                raise serializers.ValidationError("La causal no existe en la empresa.")
        return value

    def validate(self, attrs):
        if isinstance(attrs.get("foto_evidencia"), str) and "\x00" in attrs["foto_evidencia"]:
            raise serializers.ValidationError({"foto_evidencia": "La foto no puede contener bytes NUL."})
        _validar_texto_limpio(attrs.get("observaciones"), "observaciones")
        return attrs


class ConfirmarRecepcionDevolucionInputSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=["RECIBIDA_GALPON", "RECHAZADA"],
        required=False,
        default="RECIBIDA_GALPON",
    )
    ingresar_inventario = serializers.BooleanField(required=False, default=True)
    id_almacen_destino = serializers.UUIDField(required=False, allow_null=True)
    observaciones = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        _validar_texto_limpio(attrs.get("observaciones"), "observaciones")
        return attrs


class DevolucionPuertaRutaSerializer(_SafeSaveSerializerMixin, serializers.ModelSerializer):
    ruta_codigo = serializers.CharField(source="id_ruta.codigo", read_only=True)
    cliente_nombre = serializers.CharField(source="id_cliente.razon_social", read_only=True)
    cliente_rif = serializers.CharField(source="id_cliente.rif", read_only=True)
    factura_numero = serializers.CharField(source="id_factura_historica.numero_factura", read_only=True)
    causal_nombre = serializers.CharField(source="causal.nombre", read_only=True)
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    latitud = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-90"),
        max_value=Decimal("90"),
    )
    longitud = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-180"),
        max_value=Decimal("180"),
    )

    class Meta:
        model = DevolucionPuertaRuta
        fields = [
            "id_devolucion_puerta",
            "id_empresa",
            "id_ruta",
            "ruta_codigo",
            "id_parada",
            "id_cliente",
            "cliente_nombre",
            "cliente_rif",
            "id_factura_historica",
            "factura_numero",
            "causal",
            "causal_nombre",
            "items_json",
            "foto_evidencia",
            "latitud",
            "longitud",
            "estado",
            "estado_display",
            "observaciones",
            "confirmada_por",
            "fecha_confirmacion",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_devolucion_puerta",
            "id_empresa",
            "ruta_codigo",
            "cliente_nombre",
            "cliente_rif",
            "factura_numero",
            "causal_nombre",
            "estado",
            "estado_display",
            "confirmada_por",
            "fecha_confirmacion",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if self.instance is not None and self.instance.estado != "REGISTRADA_CHOFER":
            raise serializers.ValidationError(
                {"estado": f"No se puede modificar una devolución ya auditada ({self.instance.estado})."}
            )
        if isinstance(attrs.get("foto_evidencia"), str) and "\x00" in attrs["foto_evidencia"]:
            raise serializers.ValidationError({"foto_evidencia": "La foto no puede contener bytes NUL."})
        _validar_texto_limpio(attrs.get("observaciones"), "observaciones")
        emp_ref = _empresa_efectiva(self)
        ruta = attrs.get("id_ruta") or getattr(self.instance, "id_ruta", None)
        parada = attrs.get("id_parada") or getattr(self.instance, "id_parada", None)
        cliente = attrs.get("id_cliente") or getattr(self.instance, "id_cliente", None)
        fac = attrs.get("id_factura_historica") or getattr(self.instance, "id_factura_historica", None)
        causal = attrs.get("causal") or getattr(self.instance, "causal", None)

        if ruta is not None and emp_ref is not None and str(ruta.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_ruta": "La ruta no pertenece a la empresa."})
        if parada is not None:
            if emp_ref is not None and str(parada.id_empresa_id) != emp_ref:
                raise serializers.ValidationError({"id_parada": "La parada no pertenece a la empresa."})
            if ruta is not None and parada.id_ruta_id != ruta.pk:
                raise serializers.ValidationError({"id_parada": "La parada no pertenece a la ruta indicada."})
        if cliente is not None and emp_ref is not None and str(cliente.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"id_cliente": "El cliente no pertenece a la empresa."})
        if causal is not None and emp_ref is not None and str(causal.id_empresa_id) != emp_ref:
            raise serializers.ValidationError({"causal": "La causal no pertenece a la empresa."})
        if fac is not None:
            if emp_ref is not None and str(fac.id_empresa_id) != emp_ref:
                raise serializers.ValidationError(
                    {"id_factura_historica": "La factura histórica no pertenece a la empresa."}
                )
            if cliente is not None and fac.id_cliente_id != cliente.pk:
                raise serializers.ValidationError(
                    {"id_factura_historica": "La factura histórica no pertenece al cliente indicado."}
                )
            dias = (timezone.localdate() - fac.fecha_emision).days
            if dias > 180 or dias < 0:
                raise serializers.ValidationError(
                    {"id_factura_historica": "La factura histórica debe haberse emitido en los últimos 180 días."}
                )
        if "items_json" in attrs:
            raw_items = attrs["items_json"]
            if not isinstance(raw_items, list):
                raise serializers.ValidationError({"items_json": "Debe ser una lista de ítems devueltos."})
            emp_obj = (
                getattr(self.instance, "id_empresa", None)
                or (ruta.id_empresa if ruta is not None else None)
                or (cliente.id_empresa if cliente is not None else None)
            )
            if emp_obj is not None:
                try:
                    attrs["items_json"] = _normalizar_items_devolucion_puerta(emp_obj, raw_items)
                except TMSError as exc:
                    raise serializers.ValidationError({"items_json": str(exc)}) from exc
        return attrs


class ConfigurarPinConductorInputSerializer(serializers.Serializer):
    pin = serializers.RegexField(
        regex=r"^\d{6}$",
        min_length=6,
        max_length=6,
        error_messages={"invalid": "El PIN debe contener exactamente 6 dígitos numéricos."},
    )


class GenerarAccesoQrRutaInputSerializer(serializers.Serializer):
    ttl_horas = serializers.IntegerField(required=False, default=48, min_value=1, max_value=168)
    base_url = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        _validar_texto_limpio(attrs.get("base_url"), "base_url")
        return attrs


class IniciarRutaTMSInputSerializer(serializers.Serializer):
    bloquear_si_vencido = serializers.BooleanField(required=False, default=False)


class ActualizarGPSVehiculoInputSerializer(serializers.Serializer):
    latitud = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-90"), max_value=Decimal("90")
    )
    longitud = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-180"), max_value=Decimal("180")
    )


class OptimizarVRPInputSerializer(serializers.Serializer):
    id_almacen_origen = serializers.UUIDField()
    despachos = serializers.ListField(child=serializers.UUIDField(), allow_empty=False, max_length=500)
    vehiculos = serializers.ListField(child=serializers.UUIDField(), allow_empty=False, max_length=200)
    origen_lat = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-90"), max_value=Decimal("90")
    )
    origen_lng = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-180"), max_value=Decimal("180")
    )
    fecha_ruta = serializers.DateField(required=False)
    factor_trafico = serializers.DecimalField(
        max_digits=4,
        decimal_places=2,
        required=False,
        default=Decimal("1.00"),
        min_value=Decimal("0.50"),
        max_value=Decimal("5.00"),
    )
    id_zona = serializers.UUIDField(required=False, allow_null=True)


class CotizarDeliveryInputSerializer(serializers.Serializer):
    proveedor = serializers.ChoiceField(choices=["SIMULADO", "UBER_DIRECT", "RIDERY", "YUMMY"])
    origen_lat = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-90"), max_value=Decimal("90")
    )
    origen_lng = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-180"), max_value=Decimal("180")
    )
    destino_lat = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-90"), max_value=Decimal("90")
    )
    destino_lng = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-180"), max_value=Decimal("180")
    )
    peso_kg = serializers.DecimalField(
        max_digits=12,
        decimal_places=4,
        required=False,
        default=Decimal("1.0000"),
        min_value=Decimal("0.0001"),
        max_value=Decimal("99999999.9999"),
    )


class SolicitarDeliveryRutaInputSerializer(serializers.Serializer):
    proveedor = serializers.ChoiceField(choices=["SIMULADO", "UBER_DIRECT", "RIDERY", "YUMMY"])
    destino_lat = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-90"), max_value=Decimal("90")
    )
    destino_lng = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-180"), max_value=Decimal("180")
    )
    direccion_destino = serializers.CharField(max_length=500)

    def validate(self, attrs):
        _validar_texto_limpio(attrs.get("direccion_destino"), "direccion_destino")
        return attrs


class EmitirGuiaSeniatInputSerializer(serializers.Serializer):
    proveedor = serializers.ChoiceField(choices=["SIMULADO", "UNIDIGITAL"], required=False, default="SIMULADO")


class CobroEnSitioInputSerializer(serializers.Serializer):
    monto = serializers.DecimalField(
        max_digits=18,
        decimal_places=4,
        min_value=Decimal("0.0001"),
        max_value=Decimal("999999999999.9999"),
    )
    id_metodo_pago = serializers.UUIDField()
    id_moneda = serializers.UUIDField()
    tasa = serializers.DecimalField(
        max_digits=18,
        decimal_places=4,
        min_value=Decimal("0.0001"),
        max_value=Decimal("999999999999.9999"),
        required=False,
        default=Decimal("1.0000"),
    )
    referencia = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    id_caja_virtual = serializers.UUIDField(required=False, allow_null=True)
    id_cuenta_bancaria = serializers.UUIDField(required=False, allow_null=True)
    id_cuenta_por_cobrar = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
        max_value=9_223_372_036_854_775_807,
    )


class DetalleEPODInputSerializer(serializers.Serializer):
    id_detalle_despacho = serializers.UUIDField(required=False, allow_null=True)
    id_producto = serializers.UUIDField(required=False, allow_null=True)
    cantidad_entregada = serializers.DecimalField(
        max_digits=18,
        decimal_places=4,
        min_value=Decimal("0"),
        max_value=Decimal("999999999999.9999"),
    )


class RegistrarEPODInputSerializer(serializers.Serializer):
    resultado = serializers.ChoiceField(
        choices=["ENTREGADA", "ENTREGA_PARCIAL", "RECHAZADA"], required=False, default="ENTREGADA"
    )
    receptor_nombre = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    receptor_cedula = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    firma_base64 = serializers.CharField(max_length=350_000, required=False, allow_blank=True, default="")
    foto_url = serializers.CharField(max_length=350_000, required=False, allow_blank=True, default="")
    latitud = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-90"),
        max_value=Decimal("90"),
    )
    longitud = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True,
        min_value=Decimal("-180"),
        max_value=Decimal("180"),
    )
    observaciones = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    motivo_rechazo = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    cobro = CobroEnSitioInputSerializer(required=False, allow_null=True)
    detalles_entrega = DetalleEPODInputSerializer(many=True, required=False, default=list)
    kilometraje_final = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.00"),
        max_value=Decimal("9999999999.99"),
    )
    actualizar_gps_cliente = serializers.BooleanField(required=False, default=False)
    causal = serializers.UUIDField(required=False, allow_null=True)

    def validate(self, attrs: dict) -> dict:
        for campo in (
            "receptor_nombre",
            "receptor_cedula",
            "firma_base64",
            "foto_url",
            "observaciones",
            "motivo_rechazo",
        ):
            val = attrs.get(campo)
            if isinstance(val, str) and "\x00" in val:
                raise serializers.ValidationError({campo: "El campo no puede contener caracteres NUL (\\x00)."})
        cobro = attrs.get("cobro")
        if isinstance(cobro, dict) and "\x00" in str(cobro.get("referencia") or ""):
            raise serializers.ValidationError({"cobro": "La referencia no puede contener caracteres NUL (\\x00)."})
        return attrs


class CerrarRutaInputSerializer(serializers.Serializer):
    kilometraje_final = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.00"),
        max_value=Decimal("9999999999.99"),
    )
    observaciones = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        _validar_texto_limpio(attrs.get("observaciones"), "observaciones")
        return attrs
