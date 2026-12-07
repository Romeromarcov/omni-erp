from rest_framework import serializers

from apps.core.serializer_mixins import (
    empresa_efectiva_contexto,
    empresas_visibles_contexto,
    validar_fk_empresa,
)

from . import models


class CategoriaGastoSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.CategoriaGasto
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_categoria_gasto",
            "nombre_categoria",
            "descripcion",
            "id_cuenta_contable",
            "requiere_factura",
            "activo",
            "id_empresa",
        ]


class DetalleGastoSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        attrs = super().validate(attrs)
        gasto = attrs.get("id_gasto") or getattr(self.instance, "id_gasto", None)
        if gasto is not None and gasto.estado_gasto in ("APROBADO", "CONTABILIZADO", "REEMBOLSADO", "PAGADO"):
            raise serializers.ValidationError(
                {"id_gasto": f"No se pueden modificar líneas de un gasto en estado {gasto.estado_gasto}."}
            )
        return attrs

    class Meta:
        model = models.DetalleGasto
        fields = [
            "id_detalle_gasto",
            "id_gasto",
            "id_cuenta_contable",
            "descripcion",
            "monto",
            "monto_iva",
        ]


class GastoSerializer(serializers.ModelSerializer):
    detalles = DetalleGastoSerializer(many=True, read_only=True)
    estado_gasto_display = serializers.CharField(source="get_estado_gasto_display", read_only=True)
    ambito_display = serializers.CharField(source="get_ambito_display", read_only=True)
    centro_costo_nombre = serializers.CharField(source="id_centro_costo.nombre", read_only=True, allow_null=True)
    proveedor_nombre = serializers.CharField(source="id_proveedor.razon_social", read_only=True, allow_null=True)
    tiene_adjunto = serializers.SerializerMethodField()

    def get_tiene_adjunto(self, obj) -> bool:
        return bool(obj.adjunto)

    def validate(self, attrs):
        visibles = empresas_visibles_contexto(self)
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        empresa_ref = str(empresa.pk) if empresa is not None else empresa_efectiva_contexto(self)

        categoria = attrs.get("id_categoria_gasto", getattr(self.instance, "id_categoria_gasto", None))
        if categoria is not None:
            validar_fk_empresa(categoria, "id_categoria_gasto", empresa_ref, visibles, etiqueta="Categoría")

        centro_costo = attrs.get("id_centro_costo", getattr(self.instance, "id_centro_costo", None))
        if centro_costo is not None:
            validar_fk_empresa(centro_costo, "id_centro_costo", empresa_ref, visibles, etiqueta="Centro de costo")

        proveedor = attrs.get("id_proveedor", getattr(self.instance, "id_proveedor", None))
        if proveedor is not None:
            validar_fk_empresa(proveedor, "id_proveedor", empresa_ref, visibles, etiqueta="Proveedor")

        if self.instance is not None and self.instance.estado_gasto in (
            "APROBADO",
            "CONTABILIZADO",
            "REEMBOLSADO",
            "PAGADO",
        ):
            campos_bloqueados = (
                "monto",
                "monto_iva",
                "tasa_cambio",
                "id_moneda",
                "id_categoria_gasto",
                "id_centro_costo",
                "id_proveedor",
                "ambito",
            )
            for campo in campos_bloqueados:
                if campo in attrs and getattr(attrs[campo], "pk", attrs[campo]) != getattr(
                    getattr(self.instance, campo, None), "pk", getattr(self.instance, campo, None)
                ):
                    raise serializers.ValidationError(
                        f"No se puede modificar los montos o datos contables de un gasto en estado {self.instance.estado_gasto}."
                    )

        return attrs

    class Meta:
        model = models.Gasto
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        # `estado_gasto`/`sin_respaldo` son read-only: solo cambian vía servicio
        # (aprobar/rechazar/pagar), nunca por PATCH directo (defensa de máquina de estados).
        fields = [
            "id_gasto",
            "fecha_gasto",
            "descripcion",
            "monto",
            "monto_iva",
            "tasa_cambio",
            "id_proveedor",
            "proveedor_nombre",
            "id_centro_costo",
            "centro_costo_nombre",
            "id_producto",
            "tiene_factura",
            "numero_factura",
            "sin_respaldo",
            "adjunto_nombre",
            "tiene_adjunto",
            "id_movimiento_pago",
            "fecha_pago",
            "ambito",
            "ambito_display",
            "id_empleado_responsable",
            "id_empleado_responsable_temp",
            "estado_gasto",
            "estado_gasto_display",
            "id_usuario_registro",
            "id_usuario_registro_temp",
            "fecha_creacion",
            "id_empresa",
            "id_moneda",
            "id_categoria_gasto",
            "detalles",
        ]
        read_only_fields = [
            "estado_gasto",
            "sin_respaldo",
            "adjunto_nombre",
            "id_movimiento_pago",
            "fecha_pago",
            "fecha_creacion",
        ]


class ReembolsoGastoSerializer(serializers.ModelSerializer):
    gasto_descripcion = serializers.CharField(source="id_gasto.descripcion", read_only=True, allow_null=True)

    def validate(self, attrs):
        visibles = empresas_visibles_contexto(self)
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        empresa_ref = str(empresa.pk) if empresa is not None else empresa_efectiva_contexto(self)

        gasto = attrs.get("id_gasto", getattr(self.instance, "id_gasto", None))
        if gasto is not None:
            validar_fk_empresa(gasto, "id_gasto", empresa_ref, visibles, etiqueta="Gasto")

        caja = attrs.get("id_caja", getattr(self.instance, "id_caja", None))
        cuenta = attrs.get("id_cuenta_bancaria", getattr(self.instance, "id_cuenta_bancaria", None))
        if caja is not None and cuenta is not None:
            raise serializers.ValidationError("No puede especificar caja y cuenta bancaria simultáneamente.")
        if caja is not None:
            validar_fk_empresa(caja, "id_caja", empresa_ref, visibles, etiqueta="Caja", empresa_attr="empresa_id")
        if cuenta is not None:
            validar_fk_empresa(cuenta, "id_cuenta_bancaria", empresa_ref, visibles, etiqueta="Cuenta bancaria")
        return attrs

    class Meta:
        model = models.ReembolsoGasto
        # CTF-005 (fase 3): whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_reembolso",
            "id_empleado",
            "id_empleado_temp",
            "monto_reembolso",
            "fecha_reembolso",
            "estado_reembolso",
            "id_usuario_registro",
            "id_usuario_registro_temp",
            "fecha_creacion",
            "id_empresa",
            "id_gasto",
            "gasto_descripcion",
            "id_moneda",
            "id_metodo_pago",
            "id_caja",
            "id_cuenta_bancaria",
            "id_movimiento_pago",
        ]
        read_only_fields = ["id_movimiento_pago", "fecha_creacion"]
