from rest_framework import serializers

from apps.crm.serializers import _NulSafeSerializerMixin

from .models import ContactoProveedor, CuentaBancariaProveedor, Proveedor


class ProveedorSerializer(_NulSafeSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = Proveedor
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_proveedor",
            "fecha_creacion",
            "fecha_actualizacion",
            "activo",
            "referencia_externa",
            "documento_json",
            "razon_social",
            "nombre_comercial",
            "rif",
            "direccion",
            "telefono",
            "email",
            "id_empresa",
            "contacto",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        inst = self.instance if isinstance(self.instance, Proveedor) else None
        empresa = attrs.get("id_empresa") or (inst.id_empresa if inst is not None else None)
        if empresa is None and hasattr(self, "context"):
            request = self.context.get("request")
            user = getattr(request, "user", None)
            if user is not None and getattr(user, "is_authenticated", False):
                from apps.core.viewsets import get_empresa_primaria  # noqa: PLC0415

                empresa = get_empresa_primaria(user)
        if "rif" in attrs or inst is None:
            rif_val = attrs.get("rif", inst.rif if inst is not None else "")
            if isinstance(rif_val, str) and "\x00" in rif_val:
                raise serializers.ValidationError({"rif": "El identificador fiscal contiene caracteres inválidos."})
            from apps.localizacion.services import get_localizacion  # noqa: PLC0415

            validador = get_localizacion(empresa, default_pais="VE")["ValidadorFiscal"]
            if not validador.validar(str(rif_val or ""), estricto=False):
                raise serializers.ValidationError({"rif": validador.mensaje_error()})
            attrs["rif"] = validador.normalizar(str(rif_val or ""), estricto=False)
        return attrs


class ContactoProveedorSerializer(_NulSafeSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = ContactoProveedor
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_contacto",
            "fecha_creacion",
            "fecha_actualizacion",
            "activo",
            "nombre",
            "apellido",
            "cargo",
            "telefono",
            "email",
            "es_contacto_principal",
            "area_responsabilidad",
            "observaciones",
            "id_proveedor",
        ]


class CuentaBancariaProveedorSerializer(_NulSafeSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = CuentaBancariaProveedor
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_cuenta_bancaria",
            "fecha_creacion",
            "fecha_actualizacion",
            "activo",
            "nombre_banco",
            "numero_cuenta",
            "tipo_cuenta",
            "titular_cuenta",
            "identificacion_titular",
            "es_cuenta_principal",
            "observaciones",
            "id_proveedor",
            "moneda",
        ]
