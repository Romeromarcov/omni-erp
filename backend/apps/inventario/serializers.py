from decimal import Decimal
from typing import Any

from django.db import IntegrityError, transaction
from drf_yasg.utils import swagger_serializer_method
from rest_framework import serializers

from apps.almacenes.models import Almacen
from apps.core.models import Departamento
from apps.core.serializer_mixins import (
    empresa_efectiva_contexto,
    empresas_visibles_contexto,
    validar_fk_empresa,
)

from .models import (
    CategoriaProducto,
    ConversionUnidadMedida,
    DetalleRequisicion,
    LoteProducto,
    MovimientoInventario,
    OperacionInventario,
    OperacionInventarioLinea,
    OperacionInventarioPaso,
    PasoOperacion,
    Producto,
    ReglaReabastecimiento,
    RequisicionInterna,
    SerialProducto,
    StockActual,
    StockConsignacionCliente,
    StockConsignacionProveedor,
    UnidadMedida,
    VarianteProducto,
)


class UnidadMedidaSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnidadMedida
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_unidad_medida",
            "fecha_creacion",
            "fecha_actualizacion",
            "activo",
            "referencia_externa",
            "documento_json",
            "nombre",
            "abreviatura",
            "tipo",
            "id_empresa",
        ]


class CategoriaProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaProducto
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_categoria_producto",
            "fecha_creacion",
            "fecha_actualizacion",
            "activo",
            "referencia_externa",
            "documento_json",
            "nombre_categoria",
            "descripcion",
            "id_empresa",
            "id_categoria_padre",
        ]


class ProductoSerializer(serializers.ModelSerializer):
    nombre_categoria = serializers.CharField(source="id_categoria.nombre_categoria", read_only=True)
    nombre_unidad_medida = serializers.CharField(source="id_unidad_medida_base.nombre", read_only=True)
    aplica_iva = serializers.SerializerMethodField()
    alicuota_iva = serializers.SerializerMethodField()
    unidades_por_caja = serializers.IntegerField(
        required=False,
        default=1,
        min_value=1,
        max_value=100000,
    )

    class Meta:
        model = Producto
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_producto",
            "nombre_categoria",
            "nombre_unidad_medida",
            "fecha_creacion",
            "fecha_actualizacion",
            "activo",
            "referencia_externa",
            "documento_json",
            "tipo_operacion",
            "fecha_cierre_estimada",
            "nombre_producto",
            "sku",
            "descripcion",
            "tipo_producto",
            "maneja_lotes",
            "maneja_seriales",
            "requiere_serial",
            "estrategia_salida",
            "es_vendible",
            "es_comprable",
            "costo_promedio",
            "costo_reposicion_usd",
            "margen_minimo_pct",
            "margen_alerta_pct",
            "peso_unitario_kg",
            "volumen_unitario_m3",
            "unidades_por_caja",
            "codigo_barras",
            "metodo_valoracion",
            "precio_venta_sugerido",
            "punto_reorden",
            "id_empresa",
            "id_categoria",
            "id_unidad_medida_base",
            "id_moneda_precio",
            "id_configuracion_impuesto_venta_default",
            "id_configuracion_impuesto_compra_default",
            "aplica_iva",
            "alicuota_iva",
        ]
        read_only_fields = ["fecha_creacion", "fecha_actualizacion", "aplica_iva", "alicuota_iva"]

    def _iva_resuelto(self, obj: Producto) -> tuple[bool, Decimal]:
        from apps.fiscal.models import ConfiguracionFiscalEmpresa, TasaIVAEmpresa

        from .services import resolver_iva_venta_producto

        cache: dict[Any, tuple[Any, Decimal | None]] = getattr(self, "_iva_emp_cache", None) or {}
        emp_id = obj.id_empresa_id
        if emp_id not in cache:
            cfg = ConfiguracionFiscalEmpresa.objects.filter(id_empresa_id=emp_id).first()
            fila_t = TasaIVAEmpresa.objects.filter(id_empresa_id=emp_id, tipo="GENERAL", activo=True).first()
            tasa_gen = None
            if fila_t is not None:
                rt = Decimal(str(fila_t.tasa or "0"))
                tasa_gen = (rt * Decimal("100") if rt <= Decimal("1") else rt).quantize(Decimal("0.01"))
            cache[emp_id] = (cfg, tasa_gen)
            self._iva_emp_cache = cache
        cfg_f, tasa_g = cache[emp_id]
        return resolver_iva_venta_producto(
            obj,
            obj.id_empresa,
            cfg_fiscal=cfg_f,
            cfg_fiscal_loaded=True,
            tasa_general_iva=tasa_g,
        )

    @swagger_serializer_method(serializer_or_field=serializers.BooleanField())
    def get_aplica_iva(self, obj: Producto) -> bool:
        return self._iva_resuelto(obj)[0]

    @swagger_serializer_method(serializer_or_field=serializers.DecimalField(max_digits=6, decimal_places=2))
    def get_alicuota_iva(self, obj: Producto) -> str:
        return str(self._iva_resuelto(obj)[1])

    def validate(self, attrs):
        attrs = super().validate(attrs)
        visibles = empresas_visibles_contexto(self)
        if self.instance is not None and "id_empresa" in attrs:
            nueva_emp = attrs["id_empresa"]
            if nueva_emp is None or nueva_emp.pk != self.instance.id_empresa_id:
                raise serializers.ValidationError(
                    {"id_empresa": "No se puede cambiar la empresa de un producto existente."}
                )

        emp = attrs["id_empresa"] if "id_empresa" in attrs else getattr(self.instance, "id_empresa", None)
        empresa_ref = str(emp.pk) if emp is not None else empresa_efectiva_contexto(self)
        if emp is not None and visibles is not None and str(emp.pk) not in visibles:
            raise serializers.ValidationError({"id_empresa": "Empresa fuera de su alcance."})

        categoria = attrs["id_categoria"] if "id_categoria" in attrs else getattr(self.instance, "id_categoria", None)
        unidad = (
            attrs["id_unidad_medida_base"]
            if "id_unidad_medida_base" in attrs
            else getattr(self.instance, "id_unidad_medida_base", None)
        )
        validar_fk_empresa(categoria, "id_categoria", empresa_ref, visibles, etiqueta="Categoría")
        validar_fk_empresa(unidad, "id_unidad_medida_base", empresa_ref, visibles, etiqueta="Unidad de medida base")

        moneda = (
            attrs["id_moneda_precio"]
            if "id_moneda_precio" in attrs
            else getattr(self.instance, "id_moneda_precio", None)
        )
        if (
            moneda is not None
            and not getattr(moneda, "es_generica", False)
            and not getattr(moneda, "es_publica", False)
            and getattr(moneda, "empresa_id", None) is not None
        ):
            validar_fk_empresa(
                moneda,
                "id_moneda_precio",
                empresa_ref,
                visibles,
                etiqueta="Moneda",
                empresa_attr="empresa_id",
            )

        for campo, etiqueta in (
            ("id_configuracion_impuesto_venta_default", "Configuración de impuesto de venta"),
            ("id_configuracion_impuesto_compra_default", "Configuración de impuesto de compra"),
        ):
            imp = attrs[campo] if campo in attrs else getattr(self.instance, campo, None)
            if (
                imp is not None
                and not getattr(imp, "es_generica", False)
                and getattr(imp, "empresa_id", None) is not None
            ):
                validar_fk_empresa(imp, campo, empresa_ref, visibles, etiqueta=etiqueta, empresa_attr="empresa_id")
        return attrs


class VarianteProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = VarianteProducto
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_variante",
            "fecha_creacion",
            "fecha_actualizacion",
            "activo",
            "codigo_variante",
            "atributos_json",
            "sku",
            "id_producto",
        ]


class StockActualSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="id_producto.nombre_producto", read_only=True)
    almacen_nombre = serializers.CharField(source="id_almacen.nombre_almacen", read_only=True)
    cantidad_libre = serializers.SerializerMethodField()

    def get_cantidad_libre(self, obj) -> str:
        disp = Decimal(str(obj.cantidad_disponible or 0))
        comp = Decimal(str(obj.cantidad_comprometida or 0))
        return str((disp - comp).quantize(Decimal("0.0001")))

    class Meta:
        model = StockActual
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_stock_actual",
            "producto_nombre",
            "almacen_nombre",
            "cantidad_disponible",
            "cantidad_comprometida",
            "cantidad_libre",
            "cantidad_en_transito",
            "cantidad_minima",
            "cantidad_maxima",
            "fecha_ultima_actualizacion",
            "id_empresa",
            "id_producto",
            "id_variante",
            "id_almacen",
        ]
        read_only_fields = ["fecha_ultima_actualizacion"]


class MovimientoInventarioSerializer(serializers.ModelSerializer):
    ambito_display = serializers.CharField(source="get_ambito_display", read_only=True)
    producto_nombre = serializers.CharField(source="id_producto.nombre_producto", read_only=True)
    almacen_origen_nombre = serializers.CharField(
        source="id_almacen_origen.nombre_almacen", read_only=True, allow_null=True
    )
    almacen_destino_nombre = serializers.CharField(
        source="id_almacen_destino.nombre_almacen", read_only=True, allow_null=True
    )
    id_lote = serializers.PrimaryKeyRelatedField(queryset=LoteProducto.objects.all(), required=False, allow_null=True)
    lote_numero = serializers.CharField(source="id_lote.numero_lote", read_only=True, allow_null=True)
    numero_lote = serializers.CharField(required=False, allow_blank=True, max_length=80, write_only=True)
    fecha_fabricacion = serializers.DateField(required=False, allow_null=True, write_only=True)
    fecha_vencimiento = serializers.DateField(required=False, allow_null=True, write_only=True)
    seriales = serializers.ListField(
        child=serializers.CharField(max_length=120), required=False, write_only=True, default=list
    )

    class Meta:
        model = MovimientoInventario
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_movimiento_inventario",
            "producto_nombre",
            "almacen_origen_nombre",
            "almacen_destino_nombre",
            "fecha_creacion",
            "fecha_actualizacion",
            "fecha_hora_movimiento",
            "tipo_movimiento",
            "cantidad",
            "costo_unitario_movimiento",
            "id_documento_origen",
            "nombre_modelo_origen",
            "ambito",
            "ambito_display",
            "observaciones",
            "id_empresa",
            "id_producto",
            "id_variante",
            "id_almacen_origen",
            "id_almacen_destino",
            "id_lote",
            "id_unidad_medida",
            "lote_numero",
            "numero_lote",
            "fecha_fabricacion",
            "fecha_vencimiento",
            "seriales",
            "id_usuario_registro",
        ]
        # id_usuario_registro is injected by perform_create from request.user
        read_only_fields = ["id_usuario_registro", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        emp = attrs["id_empresa"] if "id_empresa" in attrs else getattr(self.instance, "id_empresa", None)
        empresa_ref = str(emp.pk) if emp is not None else empresa_efectiva_contexto(self)
        visibles = empresas_visibles_contexto(self)
        if emp is not None and visibles is not None and str(emp.pk) not in visibles:
            raise serializers.ValidationError({"id_empresa": "Empresa fuera de su alcance."})

        producto = attrs["id_producto"] if "id_producto" in attrs else getattr(self.instance, "id_producto", None)
        variante = attrs["id_variante"] if "id_variante" in attrs else getattr(self.instance, "id_variante", None)
        alm_orig = (
            attrs["id_almacen_origen"]
            if "id_almacen_origen" in attrs
            else getattr(self.instance, "id_almacen_origen", None)
        )
        alm_dest = (
            attrs["id_almacen_destino"]
            if "id_almacen_destino" in attrs
            else getattr(self.instance, "id_almacen_destino", None)
        )
        lote = attrs["id_lote"] if "id_lote" in attrs else getattr(self.instance, "id_lote", None)
        unidad_medida = (
            attrs["id_unidad_medida"]
            if "id_unidad_medida" in attrs
            else getattr(self.instance, "id_unidad_medida", None)
        )

        validar_fk_empresa(producto, "id_producto", empresa_ref, visibles, etiqueta="Producto")
        validar_fk_empresa(alm_orig, "id_almacen_origen", empresa_ref, visibles, etiqueta="Almacén origen")
        validar_fk_empresa(alm_dest, "id_almacen_destino", empresa_ref, visibles, etiqueta="Almacén destino")
        validar_fk_empresa(unidad_medida, "id_unidad_medida", empresa_ref, visibles, etiqueta="Unidad de medida")
        if variante is not None:
            validar_fk_empresa(variante.id_producto, "id_variante", empresa_ref, visibles, etiqueta="Variante")
            if producto is not None and variante.id_producto_id != producto.pk:
                raise serializers.ValidationError({"id_variante": "La variante no pertenece al producto indicado."})
        if lote is not None:
            validar_fk_empresa(lote, "id_lote", empresa_ref, visibles, etiqueta="Lote")
            if producto is not None and lote.id_producto_id != producto.pk:
                raise serializers.ValidationError({"id_lote": "El lote no pertenece al producto indicado."})
            var_id = variante.pk if variante is not None else None
            if lote.id_variante_id != var_id:
                raise serializers.ValidationError({"id_lote": "El lote no coincide con la variante indicada."})
            num_lote = (attrs.get("numero_lote") or "").strip()
            if num_lote and lote.numero_lote != num_lote:
                raise serializers.ValidationError(
                    {"numero_lote": "El numero_lote no coincide con el id_lote seleccionado."}
                )
        fecha_fab = attrs.get("fecha_fabricacion")
        fecha_ven = attrs.get("fecha_vencimiento")
        if fecha_fab is not None and fecha_ven is not None and fecha_ven < fecha_fab:
            raise serializers.ValidationError(
                {"fecha_vencimiento": "La fecha de vencimiento no puede ser anterior a la de fabricación."}
            )
        return attrs


class ConversionUnidadMedidaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConversionUnidadMedida
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_conversion",
            "fecha_creacion",
            "fecha_actualizacion",
            "activo",
            "factor_conversion",
            "id_empresa",
            "id_producto",
            "id_unidad_origen",
            "id_unidad_destino",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        emp = attrs["id_empresa"] if "id_empresa" in attrs else getattr(self.instance, "id_empresa", None)
        empresa_ref = str(emp.pk) if emp is not None else empresa_efectiva_contexto(self)
        visibles = empresas_visibles_contexto(self)
        producto = attrs["id_producto"] if "id_producto" in attrs else getattr(self.instance, "id_producto", None)
        u_orig = (
            attrs["id_unidad_origen"]
            if "id_unidad_origen" in attrs
            else getattr(self.instance, "id_unidad_origen", None)
        )
        u_dest = (
            attrs["id_unidad_destino"]
            if "id_unidad_destino" in attrs
            else getattr(self.instance, "id_unidad_destino", None)
        )
        validar_fk_empresa(producto, "id_producto", empresa_ref, visibles, etiqueta="Producto")
        validar_fk_empresa(u_orig, "id_unidad_origen", empresa_ref, visibles, etiqueta="Unidad origen")
        validar_fk_empresa(u_dest, "id_unidad_destino", empresa_ref, visibles, etiqueta="Unidad destino")
        if u_orig is not None and u_dest is not None and u_orig.pk == u_dest.pk:
            raise serializers.ValidationError({"id_unidad_destino": "Las unidades de origen y destino deben diferir."})
        factor = attrs.get("factor_conversion", getattr(self.instance, "factor_conversion", None))
        if factor is not None and Decimal(str(factor)) <= Decimal("0"):
            raise serializers.ValidationError({"factor_conversion": "El factor de conversión debe ser mayor a cero."})
        return attrs


class StockConsignacionClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockConsignacionCliente
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_stock_consignacion",
            "fecha_creacion",
            "fecha_actualizacion",
            "cantidad_consignada",
            "cantidad_vendida",
            "cantidad_devuelta",
            "fecha_consignacion",
            "fecha_vencimiento",
            "precio_unitario_consignacion",
            "estado",
            "id_empresa",
            "id_cliente",
            "id_producto",
            "id_variante",
            "id_moneda",
        ]


class StockConsignacionProveedorSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockConsignacionProveedor
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_stock_consignacion",
            "fecha_creacion",
            "fecha_actualizacion",
            "cantidad_recibida",
            "cantidad_consumida",
            "cantidad_devuelta",
            "fecha_recepcion",
            "fecha_vencimiento",
            "costo_unitario_consignacion",
            "estado",
            "id_empresa",
            "id_proveedor",
            "id_producto",
            "id_variante",
            "id_moneda",
        ]


class PasoOperacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PasoOperacion
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_paso_operacion",
            "id_empresa",
            "id_almacen",
            "tipo_operacion",
            "nombre_paso",
            "secuencia",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]


class OperacionInventarioPasoSerializer(serializers.ModelSerializer):
    class Meta:
        model = OperacionInventarioPaso
        fields = [
            "id_operacion_paso",
            "secuencia",
            "nombre_paso",
            "confirmado",
            "id_usuario_confirmacion",
            "fecha_confirmacion",
        ]
        read_only_fields = fields


class OperacionInventarioLineaSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="id_producto.nombre_producto", read_only=True)

    class Meta:
        model = OperacionInventarioLinea
        fields = [
            "id_linea",
            "id_producto",
            "producto_nombre",
            "id_variante",
            "cantidad",
            "cantidad_escaneada",
            "costo_unitario",
            "numero_lote",
            "fecha_fabricacion",
            "fecha_vencimiento",
            "seriales_json",
        ]


class OperacionInventarioSerializer(serializers.ModelSerializer):
    """Lectura: operación con sus pasos y líneas anidados."""

    pasos = OperacionInventarioPasoSerializer(many=True, read_only=True)
    lineas = OperacionInventarioLineaSerializer(many=True, read_only=True)

    class Meta:
        model = OperacionInventario
        fields = [
            "id_operacion",
            "numero",
            "tipo_operacion",
            "origen_tipo",
            "origen_id",
            "id_almacen",
            "id_almacen_contraparte",
            "estado",
            "motivo",
            "fecha",
            "id_empresa",
            "pasos",
            "lineas",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        # Serializer SOLO de lectura: la creación va por CrearOperacionSerializer,
        # que acota cada FK a la empresa visible del usuario. Marcar todo read-only
        # evita exponer FKs writable sin scope (SEC-M1 / TenantFKScopeMixin).
        read_only_fields = [
            "numero",
            "estado",
            "id_empresa",
            "pasos",
            "lineas",
            "tipo_operacion",
            "origen_tipo",
            "origen_id",
            "id_almacen",
            "id_almacen_contraparte",
            "motivo",
            "fecha",
        ]


class _LineaInputSerializer(serializers.Serializer):
    producto = serializers.UUIDField()
    variante = serializers.UUIDField(required=False, allow_null=True)
    cantidad = serializers.DecimalField(max_digits=18, decimal_places=4)
    costo_unitario = serializers.DecimalField(max_digits=18, decimal_places=4, required=False, allow_null=True)
    numero_lote = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=80)
    fecha_fabricacion = serializers.DateField(required=False, allow_null=True)
    fecha_vencimiento = serializers.DateField(required=False, allow_null=True)
    seriales_json = serializers.ListField(
        child=serializers.CharField(max_length=120, trim_whitespace=True),
        required=False,
        default=list,
    )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        fecha_fab = attrs.get("fecha_fabricacion")
        fecha_ven = attrs.get("fecha_vencimiento")
        if fecha_fab is not None and fecha_ven is not None and fecha_ven < fecha_fab:
            raise serializers.ValidationError(
                {"fecha_vencimiento": "La fecha de vencimiento no puede ser anterior a la de fabricación."}
            )
        seriales = [s.strip() for s in (attrs.get("seriales_json") or []) if s and s.strip()]
        if len(seriales) != len(set(seriales)):
            raise serializers.ValidationError(
                {"seriales_json": "Los números de serie no pueden estar duplicados en la misma línea."}
            )
        attrs["seriales_json"] = seriales
        return attrs


class CrearOperacionSerializer(serializers.Serializer):
    """Escritura: crea una operación con su lista de líneas."""

    almacen = serializers.UUIDField()
    origen_tipo = serializers.ChoiceField(choices=[c[0] for c in OperacionInventario.ORIGENES])
    origen_id = serializers.UUIDField(required=False, allow_null=True)
    almacen_contraparte = serializers.UUIDField(required=False, allow_null=True)
    motivo = serializers.CharField(required=False, allow_blank=True, default="")
    lineas = _LineaInputSerializer(many=True)


# ── Reabastecimiento y Lotes opt-in (Plan 08 §B.3) ────────────────────────────


class ReglaReabastecimientoSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="id_producto.nombre_producto", read_only=True)
    producto_sku = serializers.CharField(source="id_producto.sku", read_only=True, allow_null=True)
    almacen_nombre = serializers.CharField(source="id_almacen.nombre_almacen", read_only=True)
    almacen_origen_nombre = serializers.CharField(
        source="id_almacen_origen.nombre_almacen", read_only=True, allow_null=True
    )
    proveedor_nombre = serializers.CharField(
        source="id_proveedor_preferido.razon_social", read_only=True, allow_null=True
    )

    class Meta:
        model = ReglaReabastecimiento
        fields = [
            "id_regla",
            "id_empresa",
            "id_producto",
            "producto_nombre",
            "producto_sku",
            "id_variante",
            "id_almacen",
            "almacen_nombre",
            "stock_minimo",
            "stock_maximo",
            "cantidad_multiplo",
            "ruta",
            "id_proveedor_preferido",
            "proveedor_nombre",
            "id_almacen_origen",
            "almacen_origen_nombre",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_regla", "id_empresa", "fecha_creacion", "fecha_actualizacion"]
        validators: list[Any] = []

    def validate(self, attrs):
        attrs = super().validate(attrs)
        visibles = empresas_visibles_contexto(self)
        empresa_ref = empresa_efectiva_contexto(self)

        producto = attrs["id_producto"] if "id_producto" in attrs else getattr(self.instance, "id_producto", None)
        variante = attrs["id_variante"] if "id_variante" in attrs else getattr(self.instance, "id_variante", None)
        almacen = attrs["id_almacen"] if "id_almacen" in attrs else getattr(self.instance, "id_almacen", None)
        proveedor = (
            attrs["id_proveedor_preferido"]
            if "id_proveedor_preferido" in attrs
            else getattr(self.instance, "id_proveedor_preferido", None)
        )
        almacen_origen = (
            attrs["id_almacen_origen"]
            if "id_almacen_origen" in attrs
            else getattr(self.instance, "id_almacen_origen", None)
        )

        validar_fk_empresa(producto, "id_producto", empresa_ref, visibles, etiqueta="Producto")
        validar_fk_empresa(almacen, "id_almacen", empresa_ref, visibles, etiqueta="Almacén")
        validar_fk_empresa(proveedor, "id_proveedor_preferido", empresa_ref, visibles, etiqueta="Proveedor preferido")
        validar_fk_empresa(almacen_origen, "id_almacen_origen", empresa_ref, visibles, etiqueta="Almacén origen")

        if variante is not None:
            validar_fk_empresa(variante.id_producto, "id_variante", empresa_ref, visibles, etiqueta="Variante")
            if producto is not None and variante.id_producto_id != producto.pk:
                raise serializers.ValidationError({"id_variante": "La variante no pertenece al producto indicado."})

        stock_min = attrs.get("stock_minimo", getattr(self.instance, "stock_minimo", Decimal("0")))
        stock_max = attrs.get("stock_maximo", getattr(self.instance, "stock_maximo", Decimal("0")))
        multiplo = attrs.get("cantidad_multiplo", getattr(self.instance, "cantidad_multiplo", Decimal("1")))
        if stock_min is not None and Decimal(str(stock_min)) < 0:
            raise serializers.ValidationError({"stock_minimo": "El stock mínimo no puede ser negativo."})
        if stock_min is not None and stock_max is not None and Decimal(str(stock_max)) < Decimal(str(stock_min)):
            raise serializers.ValidationError(
                {"stock_maximo": "El stock máximo debe ser mayor o igual al stock mínimo."}
            )
        if multiplo is not None and Decimal(str(multiplo)) <= 0:
            raise serializers.ValidationError({"cantidad_multiplo": "La cantidad múltiplo debe ser mayor a cero."})

        ruta = attrs.get("ruta", getattr(self.instance, "ruta", "COMPRA"))
        if almacen_origen is not None and almacen is not None and almacen_origen.pk == almacen.pk:
            raise serializers.ValidationError(
                {"id_almacen_origen": "El almacén origen y destino deben ser distintos."}
            )
        if ruta == "TRANSFERENCIA" and almacen_origen is None:
            raise serializers.ValidationError(
                {"id_almacen_origen": "La ruta TRANSFERENCIA requiere indicar id_almacen_origen."}
            )

        activo = attrs.get("activo", getattr(self.instance, "activo", True))
        if activo and empresa_ref and producto is not None and almacen is not None:
            qs = ReglaReabastecimiento.objects.filter(
                id_empresa_id=empresa_ref,
                id_producto=producto,
                id_variante=variante,
                id_almacen=almacen,
                activo=True,
            )
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "Ya existe una regla de reabastecimiento activa para este producto, variante y almacén."
                )
        return attrs


class LoteProductoSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="id_producto.nombre_producto", read_only=True)
    producto_sku = serializers.CharField(source="id_producto.sku", read_only=True, allow_null=True)
    almacen_nombre = serializers.CharField(source="id_almacen.nombre_almacen", read_only=True)
    cantidad_libre = serializers.SerializerMethodField()

    class Meta:
        model = LoteProducto
        fields = [
            "id_lote",
            "id_empresa",
            "id_producto",
            "producto_nombre",
            "producto_sku",
            "id_variante",
            "id_almacen",
            "almacen_nombre",
            "numero_lote",
            "fecha_fabricacion",
            "fecha_vencimiento",
            "cantidad_disponible",
            "cantidad_reservada",
            "cantidad_libre",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_lote",
            "id_empresa",
            "cantidad_disponible",
            "cantidad_reservada",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        validators: list[Any] = []

    def get_cantidad_libre(self, obj: LoteProducto) -> str:
        libre = (obj.cantidad_disponible or Decimal("0")) - (obj.cantidad_reservada or Decimal("0"))
        return str(libre.quantize(Decimal("0.0001")))

    def validate(self, attrs):
        attrs = super().validate(attrs)
        visibles = empresas_visibles_contexto(self)
        empresa_ref = empresa_efectiva_contexto(self)

        if self.instance is not None:
            if "id_producto" in attrs and getattr(attrs["id_producto"], "pk", None) != self.instance.id_producto_id:
                raise serializers.ValidationError(
                    {"id_producto": "No se puede cambiar el producto de un lote existente."}
                )
            if "id_variante" in attrs:
                nueva_var = attrs["id_variante"].pk if attrs["id_variante"] is not None else None
                if nueva_var != self.instance.id_variante_id:
                    raise serializers.ValidationError(
                        {"id_variante": "No se puede cambiar la variante de un lote existente."}
                    )
            if "id_almacen" in attrs and getattr(attrs["id_almacen"], "pk", None) != self.instance.id_almacen_id:
                raise serializers.ValidationError(
                    {"id_almacen": "No se puede cambiar el almacén de un lote existente."}
                )
            if (
                "activo" in attrs
                and not attrs["activo"]
                and (
                    (self.instance.cantidad_disponible or Decimal("0")) > 0
                    or (self.instance.cantidad_reservada or Decimal("0")) > 0
                )
            ):
                raise serializers.ValidationError(
                    {"activo": "No se puede desactivar un lote con cantidad disponible o reservada."}
                )

        producto = attrs["id_producto"] if "id_producto" in attrs else getattr(self.instance, "id_producto", None)
        variante = attrs["id_variante"] if "id_variante" in attrs else getattr(self.instance, "id_variante", None)
        almacen = attrs["id_almacen"] if "id_almacen" in attrs else getattr(self.instance, "id_almacen", None)

        validar_fk_empresa(producto, "id_producto", empresa_ref, visibles, etiqueta="Producto")
        validar_fk_empresa(almacen, "id_almacen", empresa_ref, visibles, etiqueta="Almacén")
        if variante is not None:
            validar_fk_empresa(variante.id_producto, "id_variante", empresa_ref, visibles, etiqueta="Variante")
            if producto is not None and variante.id_producto_id != producto.pk:
                raise serializers.ValidationError({"id_variante": "La variante no pertenece al producto indicado."})

        if "numero_lote" in attrs:
            numero_limpio = str(attrs["numero_lote"] or "").strip()
            if not numero_limpio:
                raise serializers.ValidationError({"numero_lote": "El número de lote no puede estar vacío."})
            attrs["numero_lote"] = numero_limpio
        else:
            numero_limpio = getattr(self.instance, "numero_lote", "")

        fecha_fab = attrs.get("fecha_fabricacion", getattr(self.instance, "fecha_fabricacion", None))
        fecha_ven = attrs.get("fecha_vencimiento", getattr(self.instance, "fecha_vencimiento", None))
        if fecha_fab and fecha_ven and fecha_ven < fecha_fab:
            raise serializers.ValidationError(
                {"fecha_vencimiento": "La fecha de vencimiento no puede ser anterior a la de fabricación."}
            )

        if empresa_ref and producto is not None and almacen is not None and numero_limpio:
            qs = LoteProducto.objects.filter(
                id_empresa_id=empresa_ref,
                id_producto=producto,
                id_variante=variante,
                id_almacen=almacen,
                numero_lote=numero_limpio,
            )
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {"numero_lote": f"Ya existe el lote '{numero_limpio}' para este producto y almacén."}
                )
        return attrs


class DetalleRequisicionNestedSerializer(serializers.ModelSerializer):
    id_producto = serializers.PrimaryKeyRelatedField(queryset=Producto.objects.all())
    id_variante = serializers.PrimaryKeyRelatedField(
        queryset=VarianteProducto.objects.all(), required=False, allow_null=True
    )
    producto_nombre = serializers.CharField(source="id_producto.nombre_producto", read_only=True)
    producto_sku = serializers.CharField(source="id_producto.sku", read_only=True, allow_null=True)

    class Meta:
        model = DetalleRequisicion
        fields = [
            "id_detalle",
            "id_producto",
            "producto_nombre",
            "producto_sku",
            "id_variante",
            "cantidad_solicitada",
            "cantidad_despachada",
        ]
        read_only_fields = ["id_detalle", "cantidad_despachada"]

    def validate_cantidad_solicitada(self, value):
        if value <= 0:
            raise serializers.ValidationError("La cantidad solicitada debe ser mayor a cero.")
        return value


class RequisicionInternaSerializer(serializers.ModelSerializer):
    detalles = DetalleRequisicionNestedSerializer(many=True, required=False)
    numero_requisicion = serializers.CharField(max_length=30, required=False, allow_blank=True)
    id_almacen_origen = serializers.PrimaryKeyRelatedField(queryset=Almacen.objects.all())
    id_departamento_destino = serializers.PrimaryKeyRelatedField(
        queryset=Departamento.objects.all(), required=False, allow_null=True
    )
    almacen_origen_nombre = serializers.CharField(source="id_almacen_origen.nombre_almacen", read_only=True)
    departamento_nombre = serializers.CharField(
        source="id_departamento_destino.nombre_departamento", read_only=True, allow_null=True
    )
    solicitado_por_nombre = serializers.CharField(source="solicitado_por.username", read_only=True)

    class Meta:
        model = RequisicionInterna
        fields = [
            "id_requisicion",
            "id_empresa",
            "numero_requisicion",
            "id_almacen_origen",
            "almacen_origen_nombre",
            "id_departamento_destino",
            "departamento_nombre",
            "solicitado_por",
            "solicitado_por_nombre",
            "aprobado_por",
            "estado",
            "fecha_solicitud",
            "fecha_aprobacion",
            "observaciones",
            "detalles",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = [
            "id_requisicion",
            "id_empresa",
            "solicitado_por",
            "aprobado_por",
            "estado",
            "fecha_solicitud",
            "fecha_aprobacion",
            "fecha_creacion",
            "fecha_actualizacion",
        ]

    def _validar_lineas(self, detalles_data, empresa, visibles):
        empresa_pk = str(empresa.pk) if empresa is not None else empresa_efectiva_contexto(self)
        productos_vistos = set()
        for det in detalles_data:
            prod = det.get("id_producto")
            validar_fk_empresa(prod, "detalles", empresa_pk, visibles, etiqueta="Producto")
            if prod is not None:
                if prod.pk in productos_vistos:
                    raise serializers.ValidationError(
                        {"detalles": "No se puede repetir el mismo producto en las líneas."}
                    )
                productos_vistos.add(prod.pk)
            var = det.get("id_variante")
            if var is not None:
                validar_fk_empresa(var.id_producto, "detalles", empresa_pk, visibles, etiqueta="Variante")
                if prod is not None and var.id_producto_id != prod.pk:
                    raise serializers.ValidationError({"detalles": "La variante no pertenece al producto indicado."})

    def validate(self, attrs):
        attrs = super().validate(attrs)
        visibles = empresas_visibles_contexto(self)
        empresa = attrs.get("id_empresa") or getattr(self.instance, "id_empresa", None)
        empresa_ref = str(empresa.pk) if empresa is not None else empresa_efectiva_contexto(self)
        almacen = attrs.get("id_almacen_origen", getattr(self.instance, "id_almacen_origen", None))
        depto = attrs.get("id_departamento_destino", getattr(self.instance, "id_departamento_destino", None))
        validar_fk_empresa(almacen, "id_almacen_origen", empresa_ref, visibles, etiqueta="Almacén origen")
        if depto is not None:
            validar_fk_empresa(
                depto, "id_departamento_destino", empresa_ref, visibles, etiqueta="Departamento destino"
            )
        return attrs

    def _siguiente_numero_req(self, empresa):
        n = RequisicionInterna.objects.filter(id_empresa=empresa).count() + 1
        while RequisicionInterna.objects.filter(id_empresa=empresa, numero_requisicion=f"REQ-{n:06d}").exists():
            n += 1
        return f"REQ-{n:06d}"

    @transaction.atomic
    def create(self, validated_data):
        detalles_data = validated_data.pop("detalles", [])
        empresa = validated_data.get("id_empresa")
        if not detalles_data:
            raise serializers.ValidationError({"detalles": "Debe incluir al menos un producto."})
        self._validar_lineas(detalles_data, empresa, empresas_visibles_contexto(self))
        numero_explicit = (validated_data.get("numero_requisicion") or "").strip()
        if numero_explicit:
            validated_data["numero_requisicion"] = numero_explicit
            req = super().create(validated_data)
        else:
            req = None
            for intento in range(5):
                validated_data["numero_requisicion"] = self._siguiente_numero_req(empresa)
                try:
                    with transaction.atomic():
                        req = super().create(validated_data)
                    break
                except IntegrityError:
                    if intento == 4:
                        raise
        for det in detalles_data:
            DetalleRequisicion.objects.create(id_requisicion=req, **det)
        return req

    @transaction.atomic
    def update(self, instance, validated_data):
        detalles_data = validated_data.pop("detalles", None)
        if detalles_data is not None and instance.estado != "BORRADOR":
            raise serializers.ValidationError(
                {"detalles": "Solo se pueden editar los detalles de una requisición en BORRADOR."}
            )
        req = super().update(instance, validated_data)
        if detalles_data is not None:
            if not detalles_data:
                raise serializers.ValidationError({"detalles": "Debe incluir al menos un producto."})
            self._validar_lineas(detalles_data, instance.id_empresa, empresas_visibles_contexto(self))
            req.detalles.all().delete()
            for det in detalles_data:
                DetalleRequisicion.objects.create(id_requisicion=req, **det)
        return req


class EvaluarReabastecimientoInputSerializer(serializers.Serializer):
    almacen = serializers.UUIDField(required=False, allow_null=True)
    incluir_ok = serializers.BooleanField(required=False, default=False)


class EvaluarReabastecimientoItemSerializer(serializers.Serializer):
    id_regla = serializers.UUIDField()
    id_producto = serializers.UUIDField()
    producto_nombre = serializers.CharField()
    producto_sku = serializers.CharField(allow_blank=True)
    id_variante = serializers.UUIDField(allow_null=True)
    id_almacen = serializers.UUIDField()
    almacen_nombre = serializers.CharField()
    ruta = serializers.CharField()
    id_proveedor_preferido = serializers.UUIDField(allow_null=True)
    id_almacen_origen = serializers.UUIDField(allow_null=True)
    stock_disponible = serializers.CharField()
    cantidad_comprometida = serializers.CharField()
    cantidad_en_transito = serializers.CharField()
    stock_libre = serializers.CharField()
    stock_proyectado = serializers.CharField()
    stock_minimo = serializers.CharField()
    stock_maximo = serializers.CharField()
    cantidad_multiplo = serializers.CharField()
    requiere_reabastecimiento = serializers.BooleanField()
    deficit = serializers.CharField()
    cantidad_sugerida = serializers.CharField()


class EvaluarReabastecimientoResponseSerializer(serializers.Serializer):
    resultados = EvaluarReabastecimientoItemSerializer(many=True)


class GenerarBorradorInputSerializer(serializers.Serializer):
    cantidad = serializers.DecimalField(max_digits=18, decimal_places=4, required=False, allow_null=True)
    fecha_necesidad = serializers.DateField(required=False, allow_null=True)


class GenerarBorradorResponseSerializer(serializers.Serializer):
    ruta = serializers.CharField()
    tipo_documento = serializers.CharField()
    id_documento = serializers.UUIDField()
    numero = serializers.CharField()
    estado = serializers.CharField()
    cantidad = serializers.CharField()
    lista_materiales_id = serializers.UUIDField(required=False, allow_null=True)


class SerialProductoSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source="id_producto.nombre_producto", read_only=True)
    almacen_nombre = serializers.CharField(source="id_almacen.nombre_almacen", read_only=True, allow_null=True)
    lote_numero = serializers.CharField(source="id_lote.numero_lote", read_only=True, allow_null=True)

    class Meta:
        model = SerialProducto
        fields = [
            "id_serial",
            "id_empresa",
            "id_producto",
            "producto_nombre",
            "id_almacen",
            "almacen_nombre",
            "id_lote",
            "lote_numero",
            "numero_serie",
            "estado",
            "id_recepcion",
            "id_venta",
            "fecha_garantia_fin",
            "observaciones",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_serial", "id_empresa", "fecha_creacion", "fecha_actualizacion"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        visibles = empresas_visibles_contexto(self)
        emp = attrs["id_empresa"] if "id_empresa" in attrs else getattr(self.instance, "id_empresa", None)
        empresa_ref = str(emp.pk) if emp is not None else empresa_efectiva_contexto(self)
        producto = attrs.get("id_producto") or getattr(self.instance, "id_producto", None)
        almacen = attrs.get("id_almacen") or getattr(self.instance, "id_almacen", None)
        lote = attrs.get("id_lote") or getattr(self.instance, "id_lote", None)
        recepcion = attrs.get("id_recepcion") or getattr(self.instance, "id_recepcion", None)
        venta = attrs.get("id_venta") or getattr(self.instance, "id_venta", None)
        validar_fk_empresa(producto, "id_producto", empresa_ref, visibles, etiqueta="Producto")
        validar_fk_empresa(almacen, "id_almacen", empresa_ref, visibles, etiqueta="Almacén")
        validar_fk_empresa(lote, "id_lote", empresa_ref, visibles, etiqueta="Lote")
        validar_fk_empresa(recepcion, "id_recepcion", empresa_ref, visibles, etiqueta="Recepción de mercancía")
        validar_fk_empresa(venta, "id_venta", empresa_ref, visibles, etiqueta="Nota de venta")
        if lote is not None and producto is not None and lote.id_producto_id != producto.pk:
            raise serializers.ValidationError({"id_lote": "El lote no pertenece al producto indicado."})

        num_serie = attrs.get("numero_serie", getattr(self.instance, "numero_serie", None))
        if num_serie and producto is not None and empresa_ref:
            qs_dup = SerialProducto.objects.filter(
                id_empresa_id=empresa_ref,
                id_producto=producto,
                numero_serie=str(num_serie).strip(),
            )
            if self.instance is not None:
                qs_dup = qs_dup.exclude(pk=self.instance.pk)
            if qs_dup.exists():
                raise serializers.ValidationError(
                    {"numero_serie": f"El número de serie '{num_serie}' ya existe para este producto."}
                )
        return attrs
