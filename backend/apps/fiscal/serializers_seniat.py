"""Serializers con whitelist explícita (CTF-005) para SENIAT 360°, Imprenta Digital e IGTF/ITF."""

import re
from decimal import Decimal

from rest_framework import serializers

from .models import (
    ActividadEconomicaMunicipal,
    ComprobanteRetencionISLR,
    ComprobanteRetencionIVA,
    ComprobanteRetencionMunicipal,
    ConceptoRetencionISLR,
    DeclaracionIVA,
    DocumentoImprentaDigital,
    LineaComprobanteRetencionIVA,
    UnidadTributaria,
)


_CONTROL_HEADER_RE = re.compile(r'[\x00-\x1f\x7f"\\]')


def _validar_sin_nul(valor: str | None) -> str:
    texto = str(valor or "")
    if "\x00" in texto:
        raise serializers.ValidationError("Valor inválido: contiene caracteres nulos.")
    return texto.strip()


def _validar_numero_comprobante_seguro(valor: str | None) -> str:
    texto = _validar_sin_nul(valor)
    if _CONTROL_HEADER_RE.search(texto):
        raise serializers.ValidationError(
            "Número de comprobante inválido: contiene caracteres de control o no permitidos."
        )
    return texto


class UnidadTributariaSerializer(serializers.ModelSerializer):
    gaceta_oficial = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    valor = serializers.DecimalField(max_digits=14, decimal_places=4, min_value=Decimal("0.0001"))

    class Meta:
        model = UnidadTributaria
        # CTF-005: whitelist explícita (CWE-915).
        fields = [
            "id_unidad_tributaria",
            "id_empresa",
            "gaceta_oficial",
            "fecha_vigencia",
            "valor",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_unidad_tributaria", "id_empresa", "fecha_creacion", "fecha_actualizacion"]

    def validate_gaceta_oficial(self, value: str) -> str:
        if "\x00" in str(value or ""):
            raise serializers.ValidationError("Valor inválido.")
        return str(value or "").strip()


class ConceptoRetencionISLRSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConceptoRetencionISLR
        # CTF-005: whitelist explícita (CWE-915).
        fields = [
            "id",
            "codigo",
            "nombre",
            "tipo_persona_fiscal",
            "base_imponible_pct",
            "porcentaje_base_imponible",
            "porcentaje_retencion",
            "es_tarifa_2",
            "factor_minimo_ut",
            "aplica_sustraendo",
            "factor_sustraendo_ut",
            "activo",
        ]
        read_only_fields = fields


class LineaComprobanteRetencionIVASerializer(serializers.ModelSerializer):
    class Meta:
        model = LineaComprobanteRetencionIVA
        fields = [
            "id_linea",
            "orden",
            "factura_compra",
            "factura_venta",
            "fecha_documento",
            "tipo_transaccion",
            "numero_documento",
            "numero_control",
            "numero_documento_afectado",
            "monto_total_documento",
            "monto_exento",
            "base_imponible",
            "alicuota_iva",
            "monto_iva",
            "porcentaje_retencion",
            "monto_retenido",
        ]
        read_only_fields = fields


class ComprobanteRetencionIVASerializer(serializers.ModelSerializer):
    contacto_nombre = serializers.CharField(source="contacto.nombre", read_only=True)
    contacto_rif = serializers.CharField(source="contacto.rif", read_only=True)
    lineas = LineaComprobanteRetencionIVASerializer(many=True, read_only=True)

    class Meta:
        model = ComprobanteRetencionIVA
        # CTF-005: whitelist explícita (CWE-915).
        fields = [
            "id_comprobante",
            "id_empresa",
            "numero_comprobante",
            "tipo_operacion",
            "quincena",
            "contacto",
            "contacto_nombre",
            "contacto_rif",
            "factura_compra",
            "factura_venta",
            "fecha_emision",
            "periodo_impositivo",
            "numero_documento",
            "numero_control",
            "numero_documento_afectado",
            "tipo_transaccion",
            "monto_total_documento",
            "monto_exento",
            "base_imponible",
            "alicuota_iva",
            "monto_iva",
            "porcentaje_retencion",
            "monto_retenido",
            "estado",
            "asiento_contable",
            "lineas",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields


class EmitirRetencionIVAInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False)
    contacto = serializers.UUIDField()
    fecha_emision = serializers.DateField(required=False)
    numero_documento = serializers.CharField(max_length=64)
    numero_control = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    numero_documento_afectado = serializers.CharField(max_length=64, required=False, allow_blank=True, default="0")
    tipo_operacion = serializers.ChoiceField(choices=["COMPRA", "VENTA"], required=False, default="COMPRA")
    tipo_transaccion = serializers.ChoiceField(choices=["01", "02", "03"], required=False, default="01")
    base_imponible = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("999999999.99")
    )
    monto_exento = serializers.DecimalField(
        max_digits=18,
        decimal_places=4,
        min_value=Decimal("0"),
        max_value=Decimal("999999999.99"),
        required=False,
        default=Decimal("0"),
    )
    alicuota_iva = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0"),
        max_value=Decimal("100"),
        required=False,
        default=Decimal("16.00"),
    )
    monto_iva = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("999999999.99"), required=False
    )
    monto_total_documento = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("999999999.99"), required=False
    )
    porcentaje_retencion = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal("0"), max_value=Decimal("100"), required=False
    )
    factura_compra = serializers.UUIDField(required=False, allow_null=True)
    factura_venta = serializers.UUIDField(required=False, allow_null=True)
    numero_comprobante = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    quincena = serializers.IntegerField(min_value=1, max_value=2, required=False, allow_null=True)
    validar_formato_14_digitos = serializers.BooleanField(required=False, default=False)

    def validate_numero_documento(self, value: str) -> str:
        return _validar_sin_nul(value)

    def validate_numero_control(self, value: str) -> str:
        return _validar_sin_nul(value)

    def validate_numero_comprobante(self, value: str) -> str:
        return _validar_numero_comprobante_seguro(value)


class LineaRetencionIVAAgrupadaInputSerializer(serializers.Serializer):
    factura_compra = serializers.UUIDField(required=False, allow_null=True)
    factura_venta = serializers.UUIDField(required=False, allow_null=True)
    fecha_documento = serializers.DateField(required=False, allow_null=True)
    tipo_transaccion = serializers.ChoiceField(choices=["01", "02", "03"], required=False, default="01")
    numero_documento = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    numero_control = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    numero_documento_afectado = serializers.CharField(max_length=64, required=False, allow_blank=True, default="0")
    base_imponible = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("999999999.99")
    )
    monto_exento = serializers.DecimalField(
        max_digits=18,
        decimal_places=4,
        min_value=Decimal("0"),
        max_value=Decimal("999999999.99"),
        required=False,
        default=Decimal("0"),
    )
    alicuota_iva = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0"),
        max_value=Decimal("100"),
        required=False,
        default=Decimal("16.00"),
    )
    monto_iva = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("999999999.99"), required=False
    )
    monto_total_documento = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("999999999.99"), required=False
    )
    porcentaje_retencion = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal("0"), max_value=Decimal("100"), required=False
    )

    def validate_numero_documento(self, value: str) -> str:
        return _validar_sin_nul(value)

    def validate_numero_control(self, value: str) -> str:
        return _validar_sin_nul(value)

    def validate_numero_documento_afectado(self, value: str) -> str:
        return _validar_sin_nul(value) or "0"


class EmitirComprobanteIVAAgrupadoInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False)
    contacto = serializers.UUIDField()
    fecha_emision = serializers.DateField(required=False)
    tipo_operacion = serializers.ChoiceField(choices=["COMPRA", "VENTA"], required=False, default="COMPRA")
    quincena = serializers.IntegerField(min_value=1, max_value=2, required=False, allow_null=True)
    porcentaje_retencion = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal("0"), max_value=Decimal("100"), required=False
    )
    numero_comprobante = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    validar_formato_14_digitos = serializers.BooleanField(required=False, default=False)
    lineas = LineaRetencionIVAAgrupadaInputSerializer(many=True, allow_empty=False)

    def validate_numero_comprobante(self, value: str) -> str:
        return _validar_numero_comprobante_seguro(value)


class ComprobanteRetencionISLRSerializer(serializers.ModelSerializer):
    contacto_nombre = serializers.CharField(source="contacto.nombre", read_only=True)
    contacto_rif = serializers.CharField(source="contacto.rif", read_only=True)
    concepto_codigo = serializers.CharField(source="concepto.codigo", read_only=True)
    concepto_nombre = serializers.CharField(source="concepto.nombre", read_only=True)

    class Meta:
        model = ComprobanteRetencionISLR
        # CTF-005: whitelist explícita (CWE-915).
        fields = [
            "id_comprobante",
            "id_empresa",
            "numero_comprobante",
            "tipo_operacion",
            "contacto",
            "contacto_nombre",
            "contacto_rif",
            "concepto",
            "concepto_codigo",
            "concepto_nombre",
            "factura_compra",
            "factura_venta",
            "fecha_emision",
            "periodo_impositivo",
            "numero_factura",
            "numero_control",
            "monto_operacion",
            "valor_ut_aplicado",
            "sustraendo",
            "porcentaje_retencion",
            "monto_retenido",
            "estado",
            "asiento_contable",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields


class EmitirRetencionISLRInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False)
    contacto = serializers.UUIDField()
    concepto = serializers.UUIDField()
    fecha_emision = serializers.DateField(required=False)
    numero_factura = serializers.CharField(max_length=64)
    numero_control = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    tipo_operacion = serializers.ChoiceField(choices=["COMPRA", "VENTA"], required=False, default="COMPRA")
    monto_operacion = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0.01"), max_value=Decimal("999999999.99")
    )
    valor_ut = serializers.DecimalField(
        max_digits=14, decimal_places=4, min_value=Decimal("0"), max_value=Decimal("999999999.99"), required=False
    )
    factura_compra = serializers.UUIDField(required=False, allow_null=True)
    factura_venta = serializers.UUIDField(required=False, allow_null=True)
    numero_comprobante = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    omitir_exencion = serializers.BooleanField(required=False, default=False)

    def validate_numero_factura(self, value: str) -> str:
        return _validar_sin_nul(value)

    def validate_numero_control(self, value: str) -> str:
        return _validar_sin_nul(value)

    def validate_numero_comprobante(self, value: str) -> str:
        return _validar_numero_comprobante_seguro(value)


class DeclaracionIVASerializer(serializers.ModelSerializer):
    class Meta:
        model = DeclaracionIVA
        fields = [
            "id_declaracion",
            "id_empresa",
            "anio",
            "mes",
            "periodo_impositivo",
            "debito_fiscal",
            "credito_fiscal",
            "retenciones_iva_clientes",
            "excedente_anterior",
            "iva_por_pagar",
            "excedente_trasladable",
            "estado",
            "asiento_contable",
            "fecha_presentacion",
            "observaciones",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields


class CalcularDeclaracionIVAInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False)
    anio = serializers.IntegerField(min_value=2000, max_value=2100)
    mes = serializers.IntegerField(min_value=1, max_value=12)
    excedente_anterior_manual = serializers.DecimalField(
        max_digits=18, decimal_places=2, min_value=Decimal("0.00"), required=False, allow_null=True
    )
    guardar = serializers.BooleanField(required=False, default=True)
    observaciones = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class DocumentoImprentaDigitalSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentoImprentaDigital
        # CTF-005: whitelist explícita (CWE-915).
        fields = [
            "id_emision",
            "id_empresa",
            "proveedor",
            "tipo_documento",
            "referencia_documento",
            "numero_control_asignado",
            "codigo_validacion",
            "url_verificacion",
            "estado",
            "emitido_en",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields


class EmitirImprentaDigitalInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False)
    tipo_documento = serializers.ChoiceField(choices=["FACTURA", "NOTA_CREDITO", "NOTA_DEBITO", "GUIA_DESPACHO"])
    referencia_documento = serializers.CharField(max_length=64)
    proveedor = serializers.ChoiceField(choices=["SIMULADO", "UNIDIGITAL"], required=False)
    payload = serializers.DictField(required=False, default=dict)


class CalcularIGTFITFInputSerializer(serializers.Serializer):
    monto = serializers.DecimalField(max_digits=18, decimal_places=4, min_value=Decimal("0"))
    moneda_iso = serializers.CharField(max_length=8)
    es_contribuyente_especial = serializers.BooleanField(required=False, default=False)
    es_debito_bancario = serializers.BooleanField(required=False, default=False)
    alicuota_igtf = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal("0"), required=False, default=Decimal("3.00")
    )
    alicuota_itf = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal("0"), required=False, default=Decimal("2.00")
    )


class ActividadEconomicaMunicipalSerializer(serializers.ModelSerializer):
    municipio = serializers.CharField(max_length=100)
    codigo = serializers.CharField(max_length=32)
    nombre = serializers.CharField(max_length=255)
    alicuota = serializers.DecimalField(
        max_digits=6,
        decimal_places=3,
        min_value=Decimal("0"),
        max_value=Decimal("100"),
    )
    porcentaje_retencion = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("0"),
        max_value=Decimal("100"),
        required=False,
        default=Decimal("100.00"),
    )
    minimo_tributable_ut = serializers.DecimalField(
        max_digits=12,
        decimal_places=4,
        min_value=Decimal("0"),
        required=False,
        default=Decimal("0.0000"),
    )

    class Meta:
        model = ActividadEconomicaMunicipal
        fields = [
            "id_actividad",
            "id_empresa",
            "id_sucursal",
            "municipio",
            "codigo",
            "nombre",
            "alicuota",
            "porcentaje_retencion",
            "minimo_tributable_ut",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_actividad", "id_empresa", "fecha_creacion", "fecha_actualizacion"]

    def validate_municipio(self, value: str) -> str:
        limpio = _validar_sin_nul(value)
        if not limpio:
            raise serializers.ValidationError("El municipio es obligatorio.")
        return limpio

    def validate_codigo(self, value: str) -> str:
        limpio = _validar_sin_nul(value)
        if not limpio:
            raise serializers.ValidationError("El código de actividad es obligatorio.")
        return limpio

    def validate_nombre(self, value: str) -> str:
        limpio = _validar_sin_nul(value)
        if not limpio:
            raise serializers.ValidationError("El nombre de la actividad es obligatorio.")
        return limpio


class ComprobanteRetencionMunicipalSerializer(serializers.ModelSerializer):
    actividad_codigo = serializers.CharField(source="actividad_economica.codigo", read_only=True)
    actividad_nombre = serializers.CharField(source="actividad_economica.nombre", read_only=True)

    class Meta:
        model = ComprobanteRetencionMunicipal
        fields = [
            "id_comprobante",
            "id_empresa",
            "id_sucursal",
            "contacto",
            "numero_comprobante",
            "tipo_operacion",
            "fecha_emision",
            "periodo_fiscal",
            "municipio",
            "licencia_actividades_economicas",
            "actividad_economica",
            "actividad_codigo",
            "actividad_nombre",
            "id_factura_venta",
            "id_factura_compra",
            "tercero_nombre",
            "tercero_rif",
            "numero_factura_origen",
            "numero_control_origen",
            "moneda_documento",
            "tasa_cambio",
            "base_imponible_ves",
            "alicuota_aplicada",
            "porcentaje_retencion_aplicado",
            "monto_retenido_ves",
            "monto_retenido_usd",
            "id_asiento_contable",
            "estado",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields


class RegistrarRetencionMunicipalInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False)
    id_sucursal = serializers.UUIDField(required=False, allow_null=True)
    contacto = serializers.UUIDField(required=False, allow_null=True)
    actividad_economica = serializers.UUIDField()
    tipo_operacion = serializers.ChoiceField(choices=["COMPRA", "VENTA"], required=False, default="COMPRA")
    fecha_emision = serializers.DateField(required=False)
    municipio = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    licencia_actividades_economicas = serializers.CharField(
        max_length=80, required=False, allow_blank=True, default=""
    )
    id_factura_compra = serializers.UUIDField(required=False, allow_null=True)
    id_factura_venta = serializers.UUIDField(required=False, allow_null=True)
    tercero_nombre = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    tercero_rif = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    numero_factura_origen = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    numero_control_origen = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    moneda_documento = serializers.CharField(max_length=8, required=False, allow_blank=True, default="")
    tasa_cambio = serializers.DecimalField(
        max_digits=18,
        decimal_places=6,
        min_value=Decimal("0.000001"),
        max_value=Decimal("999999.999999"),
        required=False,
        allow_null=True,
    )
    base_imponible_ves = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0.01"),
        max_value=Decimal("999999999999.99"),
        required=False,
        allow_null=True,
    )
    base_imponible_documento = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0.01"),
        max_value=Decimal("999999999.99"),
        required=False,
        allow_null=True,
    )
    alicuota = serializers.DecimalField(
        max_digits=6,
        decimal_places=3,
        min_value=Decimal("0"),
        max_value=Decimal("100"),
        required=False,
        allow_null=True,
    )
    porcentaje_retencion = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("0"),
        max_value=Decimal("100"),
        required=False,
        allow_null=True,
    )
    numero_comprobante = serializers.CharField(max_length=24, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        for campo in (
            "municipio",
            "licencia_actividades_economicas",
            "tercero_nombre",
            "tercero_rif",
            "numero_factura_origen",
            "numero_control_origen",
            "moneda_documento",
        ):
            if campo in attrs and attrs[campo] is not None:
                attrs[campo] = _validar_sin_nul(attrs[campo])
        if "numero_comprobante" in attrs and attrs["numero_comprobante"] is not None:
            attrs["numero_comprobante"] = _validar_numero_comprobante_seguro(attrs["numero_comprobante"])
        return attrs
