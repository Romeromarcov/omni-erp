from rest_framework import serializers

from .models import ConfiguracionFiscalEmpresa, TasaIVAEmpresa


class ConfiguracionFiscalEmpresaSerializer(serializers.ModelSerializer):
    max_lineas_factura = serializers.IntegerField(min_value=0, max_value=32767, required=False, default=0)

    class Meta:
        model = ConfiguracionFiscalEmpresa
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id",
            "contribuyente_iva",
            "aplica_igtf",
            "tasa_igtf",
            "valor_unidad_tributaria",
            "imprenta_digital_proveedor",
            "imprenta_digital_url",
            "imprenta_digital_serie",
            "max_lineas_factura",
            "modo_limite_lineas",
            "fecha_creacion",
            "fecha_actualizacion",
            "id_empresa",
        ]
        read_only_fields = ["fecha_creacion", "fecha_actualizacion"]


class TasaIVAEmpresaSerializer(serializers.ModelSerializer):
    class Meta:
        model = TasaIVAEmpresa
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id",
            "tipo",
            "nombre",
            "tasa",
            "activo",
            "fecha_creacion",
            "id_empresa",
        ]
        read_only_fields = ["fecha_creacion"]
