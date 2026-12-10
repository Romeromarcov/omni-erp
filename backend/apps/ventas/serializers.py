import logging
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.crm.models import Cliente
from apps.finanzas.models import Moneda
from apps.inventario.models import Producto

from .models import (
    ComisionVenta,
    Cotizacion,
    DetalleCotizacion,
    DetalleDevolucionVenta,
    DetalleFacturaFiscal,
    DetalleNotaCreditoFiscal,
    DetalleNotaCreditoVenta,
    DetalleNotaDebitoFiscal,
    DetalleNotaVenta,
    DetallePedido,
    DetallePrecio,
    DevolucionVenta,
    EsquemaComision,
    EsquemaComisionCategoria,
    FacturaFiscal,
    ListaPrecio,
    NotaCreditoFiscal,
    NotaCreditoVenta,
    NotaDebitoFiscal,
    NotaVenta,
    PagoPortalCliente,
    Pedido,
    ReglaPrecioDinamico,
)

logger = logging.getLogger(__name__)


# BUG-DUP-2: este serializer (con id_producto anidado para lectura) se usaba con el
# MISMO nombre que el de validación de más abajo; Python ligaba según la posición
# (PedidoSerializer.detalles usaba este; el ViewSet usaba el otro). Se renombra para
# eliminar la colisión sin cambiar comportamiento.
class DetallePedidoNestedSerializer(serializers.ModelSerializer):
    id_pedido = serializers.PrimaryKeyRelatedField(queryset=Pedido.objects.all(), required=False)
    id_producto = serializers.PrimaryKeyRelatedField(queryset=Producto.objects.all())
    precio_unitario = serializers.DecimalField(max_digits=18, decimal_places=4, required=False)
    subtotal = serializers.DecimalField(max_digits=18, decimal_places=4, required=False)

    def validate_cantidad(self, value):
        if value <= 0:
            raise serializers.ValidationError("La cantidad debe ser mayor que cero.")
        return value

    def validate_precio_unitario(self, value):
        if value < 0:
            raise serializers.ValidationError("El precio unitario debe ser mayor o igual a cero.")
        return value

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        prod = getattr(instance, "id_producto", None)
        if prod:
            rep["id_producto"] = {
                "id_producto": str(getattr(prod, "id_producto", "")),
                "nombre_producto": getattr(prod, "nombre_producto", ""),
                "sku": getattr(prod, "sku", ""),
            }
        else:
            rep["id_producto"] = None
        return rep

    class Meta:
        model = DetallePedido
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle_pedido",
            "id_pedido",
            "id_producto",
            "id_unidad_medida",
            "cantidad",
            "cantidad_entregada",
            "precio_unitario",
            "descuento_porcentaje",
            "descuento_monto",
            "subtotal",
            "observaciones",
        ]
        read_only_fields = ("cantidad_entregada",)


class PedidoListSerializer(serializers.ListSerializer):
    """Pre-carga en bloque los usuarios referenciados en ``documento_json['id_usuario']`` (evita N+1)."""

    def to_representation(self, data):
        import uuid as _uuid

        items = list(data)
        valid_uids: set[_uuid.UUID] = set()
        for obj in items:
            doc_json = getattr(obj, "documento_json", None) or {}
            raw_uid = doc_json.get("id_usuario") if isinstance(doc_json, dict) else None
            if raw_uid:
                try:
                    valid_uids.add(_uuid.UUID(str(raw_uid)))
                except (ValueError, TypeError):
                    pass

        if valid_uids:
            from django.contrib.auth import get_user_model

            User = get_user_model()
            usuarios_map = {str(u.id): u for u in User.objects.filter(id__in=valid_uids)}
        else:
            usuarios_map = {}

        root = self.root
        original_ctx = dict(getattr(root, "_context", {}) or {})
        root._context = {**original_ctx, "_usuarios_por_id": usuarios_map}
        try:
            return [self.child.to_representation(item) for item in items]
        finally:
            root._context = original_ctx


class PedidoSerializer(serializers.ModelSerializer):
    detalles = DetallePedidoNestedSerializer(many=True, required=False)
    # Cliente anidado para mostrar nombre, razon_social, rif, telefono
    id_cliente = serializers.PrimaryKeyRelatedField(queryset=Cliente.objects.all())

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        cli = getattr(instance, "id_cliente", None)
        if cli:
            rep["id_cliente"] = {
                "id_cliente": str(getattr(cli, "id_cliente", "")),
                "nombre": getattr(cli, "nombre", ""),
                "razon_social": getattr(cli, "razon_social", ""),
                "rif": getattr(cli, "rif", ""),
                "telefono": getattr(cli, "telefono", ""),
            }
        else:
            rep["id_cliente"] = None

        # Agregar información de sucursal y usuario
        caja = getattr(instance, "id_caja", None)
        if caja:
            rep["id_caja"] = {"id_caja": str(getattr(caja, "id_caja", "")), "nombre": getattr(caja, "nombre", "")}
            sucursal = getattr(caja, "sucursal", None)
            if sucursal:
                rep["id_sucursal"] = {
                    "id_sucursal": str(getattr(sucursal, "id_sucursal", "")),
                    "nombre": getattr(sucursal, "nombre", ""),
                }

        # Usuario que creó el pedido (de documento_json o de la sesión)
        documento_json = getattr(instance, "documento_json", {}) or {}
        usuario_id = documento_json.get("id_usuario") if isinstance(documento_json, dict) else None
        if usuario_id:
            usuarios_map = self.context.get("_usuarios_por_id")
            if usuarios_map is not None:
                usuario = usuarios_map.get(str(usuario_id))
                if usuario is not None:
                    rep["id_usuario"] = {
                        "id": usuario.id,
                        "username": usuario.username,
                        "first_name": usuario.first_name,
                        "last_name": usuario.last_name,
                    }
            else:
                from django.contrib.auth import get_user_model

                User = get_user_model()
                try:
                    usuario = User.objects.get(id=usuario_id)
                    rep["id_usuario"] = {
                        "id": usuario.id,
                        "username": usuario.username,
                        "first_name": usuario.first_name,
                        "last_name": usuario.last_name,
                    }
                except User.DoesNotExist:
                    pass

        return rep

    class Meta:
        model = Pedido
        list_serializer_class = PedidoListSerializer
        exclude = ("referencia_externa", "documento_json")  # SEC-NEW-3: ocultar campos internos
        # H-API-1: id_empresa nunca lo fija el cliente; lo inyecta el ViewSet.
        read_only_fields = ("numero_pedido", "id_empresa", "id_pedido", "fecha_creacion")

    def validate(self, data):
        if data.get("fecha_cierre_estimada") and data["fecha_cierre_estimada"] < data["fecha_pedido"]:
            raise serializers.ValidationError(
                {"fecha_cierre_estimada": "La fecha de cierre estimada no puede ser anterior a la fecha del pedido."}
            )
        return data

    @transaction.atomic
    def create(self, validated_data):
        detalles_data = validated_data.pop("detalles", [])

        # Asignación automática del número de pedido con lock por empresa
        from apps.core.models import Empresa, Sucursal
        from apps.finanzas.models import Caja, SesionCajaFisica

        id_empresa = validated_data.get("id_empresa")
        if id_empresa is not None:
            Empresa.objects.select_for_update().get(pk=id_empresa.pk)
            _validar_cliente_empresa(validated_data.get("id_cliente"), id_empresa)
            _validar_productos_detalle_empresa(detalles_data, id_empresa)

        # Buscar sucursal y caja - PRIMERO intentar usar sesión activa del usuario
        sucursal = None
        caja = None

        # Obtener usuario del contexto
        usuario = None
        if self.context and "request" in self.context:
            usuario = self.context["request"].user

        # Buscar sesión activa del usuario (acotada a la empresa — multi-tenant)
        # FIX: la rama era inalcanzable — hacía select_related("caja_fisica_principal"),
        # campo que no existe en SesionCajaFisica (el FK es `caja_fisica`); el
        # FieldError se tragaba en un except Exception y siempre caía al fallback.
        sesion_activa = None
        if usuario is not None and getattr(usuario, "is_authenticated", False):
            sesion_activa = (
                SesionCajaFisica.objects.filter(usuario=usuario, estado="ABIERTA", empresa=id_empresa)
                .select_related("caja_fisica__sucursal")
                .first()
            )

        if sesion_activa and sesion_activa.caja_fisica_id:
            # Usar la caja virtual activa asociada a la caja física de la sesión
            # (el resto del flujo — prefijo y filtro por id_caja — trabaja con Caja).
            caja = (
                Caja.objects.filter(caja_fisica=sesion_activa.caja_fisica, activa=True)
                .select_related("sucursal")
                .first()
            )
            sucursal = caja.sucursal if caja else sesion_activa.caja_fisica.sucursal
            logger.debug(
                "Usando caja de sesión activa: %s, sucursal: %s",
                caja.nombre if caja else "N/A",
                sucursal.nombre if sucursal else "N/A",
            )

        if caja is None:
            # Fallback: Si el frontend envía sucursal/caja en documento_json, extraerlo
            doc_json = validated_data.get("documento_json", {})
            sucursal_id = doc_json.get("id_sucursal")
            caja_id = doc_json.get("id_caja")

            # R-CODE-1: acotados a la empresa del pedido — un id ajeno se
            # ignora (cae al código genérico), nunca contamina cross-tenant.
            if sucursal_id:
                try:
                    sucursal = Sucursal.objects.get(id_sucursal=sucursal_id, id_empresa=id_empresa)
                except Sucursal.DoesNotExist:
                    sucursal = None
            if caja_id:
                try:
                    caja = Caja.objects.get(id_caja=caja_id, empresa=id_empresa)
                except Caja.DoesNotExist:
                    caja = None

        # Códigos
        codigo_sucursal = sucursal.codigo_sucursal if sucursal else "GEN"
        codigo_caja = caja.nombre[:6].upper() if caja else "CAJGEN"
        prefijo = f"{codigo_sucursal}-{codigo_caja}-"

        # Secuencia: buscar el último pedido con el mismo prefijo
        filtro = {"id_empresa": id_empresa, "numero_pedido__startswith": prefijo}
        if sucursal:
            filtro["documento_json__id_sucursal"] = str(sucursal.id_sucursal)
        if caja:
            filtro["documento_json__id_caja"] = str(caja.id_caja)

        # Obtener todos los números de pedido con este prefijo bajo select_for_update
        pedidos_con_prefijo = (
            Pedido.objects.select_for_update().filter(**filtro).values_list("numero_pedido", flat=True)
        )
        secuencias = []
        import re

        for num_pedido in pedidos_con_prefijo:
            m = re.search(r"-([0-9]{6})$", num_pedido)
            if m:
                secuencias.append(int(m.group(1)))

        secuencia = max(secuencias) + 1 if secuencias else 1

        numero_pedido = f"{prefijo}{secuencia:06d}"
        validated_data["numero_pedido"] = numero_pedido

        # Agregar información al documento_json
        doc_json = validated_data.get("documento_json", {}) or {}
        if usuario:
            doc_json["id_usuario"] = str(usuario.id)
        if sucursal:
            doc_json["id_sucursal"] = str(sucursal.id_sucursal)
        if caja:
            doc_json["id_caja"] = str(caja.id_caja)
        validated_data["documento_json"] = doc_json

        pedido = super().create(validated_data)

        for detalle in detalles_data:
            det_data = dict(detalle)
            prod_det = det_data["id_producto"]
            cant = Decimal(str(det_data["cantidad"]))
            if det_data.get("precio_unitario") is None and id_empresa is not None:
                from apps.ventas.services_precios import calcular_precio_dinamico

                res_dyn = calcular_precio_dinamico(
                    prod_det,
                    id_empresa,
                    contacto=getattr(pedido.id_cliente, "contacto", None),
                    cantidad=cant,
                )
                det_data["precio_unitario"] = res_dyn["precio_final"]
            precio = Decimal(str(det_data["precio_unitario"]))
            desc_pct = Decimal(str(det_data.get("descuento_porcentaje") or 0))
            desc_mto = Decimal(str(det_data.get("descuento_monto") or 0))
            if det_data.get("subtotal") is None:
                det_data["subtotal"] = max(
                    cant * precio * (Decimal("1") - desc_pct / Decimal("100")) - desc_mto,
                    Decimal("0"),
                ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            if id_empresa is not None and cant > Decimal("0"):
                from apps.ventas.services import VentaError, _validar_piso_precio_linea

                precio_eff = (Decimal(str(det_data["subtotal"])) / cant).quantize(
                    Decimal("0.0001"), rounding=ROUND_HALF_UP
                )
                try:
                    _validar_piso_precio_linea(
                        prod_det,
                        id_empresa,
                        precio_eff,
                        contacto=getattr(pedido.id_cliente, "contacto", None),
                        documento=pedido,
                    )
                except VentaError as exc:
                    raise serializers.ValidationError({"detalles": str(exc)}) from exc
            DetallePedido.objects.create(id_pedido=pedido, **det_data)

        return pedido


class DetallePedidoSerializer(serializers.ModelSerializer):
    id_pedido = serializers.PrimaryKeyRelatedField(queryset=Pedido.objects.all(), required=False)

    class Meta:
        model = DetallePedido
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle_pedido",
            "id_pedido",
            "cantidad",
            "precio_unitario",
            "subtotal",
            "observaciones",
            "id_producto",
        ]

    def validate_cantidad(self, value):
        if value <= 0:
            raise serializers.ValidationError("La cantidad debe ser mayor que cero.")
        return value

    def validate_precio_unitario(self, value):
        if value < 0:
            raise serializers.ValidationError("El precio unitario debe ser mayor o igual a cero.")
        return value


class _DetalleCantidadPrecioValidationMixin:
    """Valida cantidad > 0 y precio_unitario >= 0 en detalles nested."""

    def validate_cantidad(self, value):
        if value <= 0:
            raise serializers.ValidationError("La cantidad debe ser mayor que cero.")
        return value

    def validate_precio_unitario(self, value):
        if value < 0:
            raise serializers.ValidationError("El precio unitario debe ser mayor o igual a cero.")
        return value


def _validar_cliente_empresa(cliente, empresa):
    """R-CODE-1: impide asociar un cliente de otra empresa a documentos de la empresa activa."""
    if cliente is None or empresa is None:
        return
    empresa_pk = getattr(empresa, "pk", empresa)
    if getattr(cliente, "id_empresa_id", None) != empresa_pk:
        raise serializers.ValidationError({"id_cliente": "El cliente no pertenece a la empresa activa."})


def _validar_productos_detalle_empresa(detalles_data, empresa):
    """R-CODE-1: impide inyectar productos o variantes ajenas a la empresa activa."""
    if empresa is None:
        return
    empresa_pk = getattr(empresa, "pk", empresa)
    for det in detalles_data:
        prod = det.get("id_producto")
        if prod is not None and getattr(prod, "id_empresa_id", None) != empresa_pk:
            raise serializers.ValidationError({"detalles": "Uno o más productos no pertenecen a la empresa activa."})
        variante = det.get("id_variante")
        if variante is not None and prod is not None and getattr(variante, "id_producto_id", None) != prod.pk:
            raise serializers.ValidationError({"detalles": "La variante no pertenece al producto indicado."})


def _serializar_producto_detalle(rep, instance):
    """Expande ``id_producto`` en el detalle con su SKU y nombre para lectura UI."""
    prod = getattr(instance, "id_producto", None)
    if prod:
        rep["id_producto"] = {
            "id_producto": str(getattr(prod, "id_producto", "")),
            "nombre_producto": getattr(prod, "nombre_producto", ""),
            "sku": getattr(prod, "sku", ""),
        }
    else:
        rep["id_producto"] = None
    return rep


class DetalleFacturaFiscalNestedSerializer(_DetalleCantidadPrecioValidationMixin, serializers.ModelSerializer):
    id_factura = serializers.PrimaryKeyRelatedField(queryset=FacturaFiscal.objects.all(), required=False)
    id_producto = serializers.PrimaryKeyRelatedField(queryset=Producto.objects.all())
    subtotal = serializers.DecimalField(max_digits=18, decimal_places=4, required=False)
    total_linea = serializers.DecimalField(max_digits=18, decimal_places=4, required=False)

    def to_representation(self, instance):
        return _serializar_producto_detalle(super().to_representation(instance), instance)

    class Meta:
        model = DetalleFacturaFiscal
        fields = [
            "id_detalle_factura",
            "id_factura",
            "id_producto",
            "id_variante",
            "cantidad",
            "precio_unitario",
            "descuento_porcentaje",
            "descuento_monto",
            "subtotal",
            "monto_impuesto",
            "total_linea",
            "observaciones",
        ]


class FacturaFiscalSerializer(serializers.ModelSerializer):
    detalles = DetalleFacturaFiscalNestedSerializer(many=True, required=False)
    # Cliente anidado para mostrar nombre, razon_social, rif, telefono
    id_cliente = serializers.PrimaryKeyRelatedField(queryset=Cliente.objects.all())
    numero_control = serializers.CharField(max_length=50, required=False, allow_blank=True)
    numero_factura = serializers.CharField(max_length=50, required=False, allow_blank=True)
    fecha_emision = serializers.DateField(required=False)
    monto_total = serializers.DecimalField(max_digits=18, decimal_places=4, required=False)
    id_moneda = serializers.PrimaryKeyRelatedField(queryset=Moneda.objects.all(), required=False)
    notas_venta_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False,
        help_text="Notas de venta entregadas a consolidar en esta factura fiscal.",
    )
    notas_venta_consolidadas = serializers.PrimaryKeyRelatedField(many=True, read_only=True)

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        cli = getattr(instance, "id_cliente", None)
        if cli:
            rep["id_cliente"] = {
                "id_cliente": str(getattr(cli, "id_cliente", "")),
                "nombre": getattr(cli, "nombre", ""),
                "razon_social": getattr(cli, "razon_social", ""),
                "rif": getattr(cli, "rif", ""),
                "telefono": getattr(cli, "telefono", ""),
            }
        else:
            rep["id_cliente"] = None
        return rep

    class Meta:
        model = FacturaFiscal
        exclude = ("referencia_externa", "documento_json")  # SEC-NEW-3: ocultar campos internos
        # H-API-1: id_empresa nunca lo fija el cliente; lo inyecta el ViewSet.
        read_only_fields = ("id_empresa", "id_factura", "fecha_creacion")

    @staticmethod
    def _preparar_lineas(detalles_data, empresa=None):
        _validar_productos_detalle_empresa(detalles_data, empresa)
        lineas = []
        base_sum = Decimal("0")
        iva_sum = Decimal("0")
        for det in detalles_data:
            cant = Decimal(str(det["cantidad"]))
            precio = Decimal(str(det["precio_unitario"]))
            desc_pct = Decimal(str(det.get("descuento_porcentaje") or 0))
            desc_mto = Decimal(str(det.get("descuento_monto") or 0))
            sub = det.get("subtotal")
            if sub is None:
                sub = (cant * precio * (Decimal("1") - desc_pct / Decimal("100")) - desc_mto).quantize(
                    Decimal("0.0001"), rounding=ROUND_HALF_UP
                )
            else:
                sub = Decimal(str(sub))
            imp = Decimal(str(det.get("monto_impuesto") or 0))
            tot = Decimal(str(det.get("total_linea") if det.get("total_linea") is not None else (sub + imp)))
            lineas.append({**det, "subtotal": sub, "monto_impuesto": imp, "total_linea": tot})
            base_sum += sub
            iva_sum += imp
        return lineas, base_sum, iva_sum

    @staticmethod
    def _calcular_totales_factura(base_sum, iva_lineas, empresa, moneda, monto_igtf_actual=None):
        from apps.fiscal.services import calcular_impuestos

        if base_sum > Decimal("0") and iva_lineas == Decimal("0") and empresa is not None:
            imp = calcular_impuestos(base_sum, empresa, moneda=moneda)
            return {
                "base_imponible": imp["base_imponible"],
                "monto_iva": imp["monto_iva"],
                "monto_igtf": imp["monto_igtf"],
                "monto_total": imp["total"],
            }
        igtf = Decimal(str(monto_igtf_actual or 0))
        return {
            "base_imponible": base_sum,
            "monto_iva": iva_lineas,
            "monto_igtf": igtf,
            "monto_total": base_sum + iva_lineas + igtf,
        }

    @transaction.atomic
    def create(self, validated_data):
        from apps.fiscal.services import PeriodoCerradoError, siguiente_numero, validar_periodo_abierto
        from apps.ventas.services import VentaError, _resolver_tasa_bcv_factura, emitir_factura_fiscal

        detalles_data = validated_data.pop("detalles", [])
        notas_venta_ids = validated_data.pop("notas_venta_ids", None)
        empresa = validated_data.get("id_empresa")
        _validar_cliente_empresa(validated_data.get("id_cliente"), empresa)
        if not validated_data.get("fecha_emision"):
            validated_data["fecha_emision"] = timezone.localdate()
        if empresa is not None:
            try:
                validar_periodo_abierto(empresa, validated_data["fecha_emision"])
            except PeriodoCerradoError as exc:
                raise serializers.ValidationError({"fecha_emision": str(exc)}) from exc
        if not validated_data.get("id_moneda") and empresa is not None:
            moneda = getattr(empresa, "id_moneda_base", None)
            if moneda is None:
                raise serializers.ValidationError({"id_moneda": "Configure moneda base en la empresa."})
            validated_data["id_moneda"] = moneda

        nota_origen = validated_data.get("id_nota_venta_origen")
        pedido_origen = validated_data.get("id_pedido_origen")
        if pedido_origen is not None and empresa is not None and pedido_origen.id_empresa_id != empresa.pk:
            raise serializers.ValidationError({"id_pedido_origen": "El pedido no pertenece a esta empresa."})
        estado_req = validated_data.get("estado") or "BORRADOR"
        lineas, base_sum, iva_lineas = self._preparar_lineas(detalles_data, empresa=empresa)

        if empresa is not None and not notas_venta_ids and nota_origen is None and estado_req == "BORRADOR":
            from apps.fiscal.models import ConfiguracionFiscalEmpresa

            cfg_lim = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
            max_lim = int(getattr(cfg_lim, "max_lineas_factura", 0) or 0)
            modo_lim = str(getattr(cfg_lim, "modo_limite_lineas", "SIN_LIMITE") or "SIN_LIMITE").strip().upper()
            if max_lim > 0 and modo_lim == "BLOQUEAR" and len(lineas) > max_lim:
                raise serializers.ValidationError(
                    {
                        "detalles": (
                            f"El documento excede el límite máximo configurado de {max_lim} líneas imprimibles "
                            f"por factura (total solicitado: {len(lineas)} líneas)."
                        )
                    }
                )

        # Delegar transaccionalmente a emitir_factura_fiscal cuando se solicita emisión
        # o viene desde nota(s) de venta, manteniendo BORRADOR editable cuando se solicita draft.
        if notas_venta_ids or nota_origen is not None or estado_req == "EMITIDA":
            notas_objs = []
            if nota_origen is not None:
                if empresa is not None and nota_origen.id_empresa_id != empresa.pk:
                    raise serializers.ValidationError(
                        {"id_nota_venta_origen": "La nota de venta no pertenece a esta empresa."}
                    )
                notas_objs.append(nota_origen)
            if notas_venta_ids:
                qs_nvs = NotaVenta.objects.filter(pk__in=notas_venta_ids)
                if empresa is not None:
                    qs_nvs = qs_nvs.filter(id_empresa=empresa)
                encontradas = list(qs_nvs)
                if len(encontradas) != len(set(notas_venta_ids)):
                    raise serializers.ValidationError(
                        {"notas_venta_ids": "Alguna nota de venta no existe en esta empresa."}
                    )
                for nv in encontradas:
                    if nv.pk not in {x.pk for x in notas_objs}:
                        notas_objs.append(nv)

            req_user = self.context["request"].user if self.context and "request" in self.context else None
            if req_user is not None and not getattr(req_user, "is_authenticated", False):
                req_user = None
            try:
                res = emitir_factura_fiscal(
                    nota_venta=notas_objs[0] if len(notas_objs) == 1 else None,
                    notas_venta=notas_objs if len(notas_objs) > 1 else None,
                    numero_control=(validated_data.get("numero_control") or "").strip() or None,
                    numero_factura=(validated_data.get("numero_factura") or "").strip() or None,
                    moneda=validated_data.get("id_moneda"),
                    usuario=req_user,
                    factura_directa_data=None if notas_objs else validated_data,
                    detalles_directos=None if notas_objs else lineas,
                    tasa_cambio=validated_data.get("tasa_cambio"),
                    empresa=empresa,
                    descuento_global_porcentaje=validated_data.get("descuento_global_porcentaje"),
                    descuento_global_monto=validated_data.get("descuento_global_monto"),
                )
            except VentaError as exc:
                raise serializers.ValidationError({"detail": str(exc)}) from exc
            return res["factura"]

        if not validated_data.get("numero_factura") and empresa is not None:
            validated_data["numero_factura"] = siguiente_numero(empresa, "FACTURA")
        if not validated_data.get("numero_control") and empresa is not None:
            validated_data["numero_control"] = siguiente_numero(empresa, "CONTROL")

        if empresa is not None:
            validated_data["tasa_cambio"] = _resolver_tasa_bcv_factura(
                empresa,
                validated_data.get("id_moneda"),
                validated_data["fecha_emision"],
                tasa_explicit=validated_data.get("tasa_cambio"),
            )

        desc_glob_pct = Decimal(str(validated_data.get("descuento_global_porcentaje") or 0))
        desc_glob_mto = Decimal(str(validated_data.get("descuento_global_monto") or 0))
        base_neta = max(base_sum * (Decimal("1") - desc_glob_pct / Decimal("100")) - desc_glob_mto, Decimal("0"))
        if validated_data.get("monto_total") is None:
            totales = self._calcular_totales_factura(
                base_neta,
                iva_lineas,
                empresa,
                validated_data.get("id_moneda"),
                validated_data.get("monto_igtf"),
            )
            for campo, val in totales.items():
                if campo == "monto_total":
                    validated_data["monto_total"] = val
                else:
                    validated_data.setdefault(campo, val)

        factura = super().create(validated_data)
        for linea in lineas:
            DetalleFacturaFiscal.objects.create(id_factura=factura, **linea)
        return factura

    @transaction.atomic
    def update(self, instance, validated_data):
        if instance.estado in ("EMITIDA", "PAGADA", "VENCIDA", "ANULADA"):
            raise serializers.ValidationError(
                {"estado": f"No se puede modificar una factura fiscal en estado {instance.estado}."}
            )
        detalles_data = validated_data.pop("detalles", None)
        validated_data.pop("notas_venta_ids", None)
        if "id_cliente" in validated_data:
            _validar_cliente_empresa(validated_data["id_cliente"], instance.id_empresa)
        if "id_pedido_origen" in validated_data and validated_data["id_pedido_origen"] is not None:
            if validated_data["id_pedido_origen"].id_empresa_id != instance.id_empresa_id:
                raise serializers.ValidationError({"id_pedido_origen": "El pedido no pertenece a esta empresa."})
        if detalles_data is not None and instance.estado != "BORRADOR":
            raise serializers.ValidationError(
                {"detalles": "No se pueden modificar los detalles de una factura fiscal fuera de BORRADOR."}
            )
        factura = super().update(instance, validated_data)
        if detalles_data is not None:
            lineas, base_sum, iva_lineas = self._preparar_lineas(detalles_data, empresa=instance.id_empresa)
            factura.detalles.all().delete()
            for linea in lineas:
                DetalleFacturaFiscal.objects.create(id_factura=factura, **linea)
            desc_glob_pct = Decimal(str(factura.descuento_global_porcentaje or 0))
            desc_glob_mto = Decimal(str(factura.descuento_global_monto or 0))
            base_neta = max(base_sum * (Decimal("1") - desc_glob_pct / Decimal("100")) - desc_glob_mto, Decimal("0"))
            totales = self._calcular_totales_factura(
                base_neta,
                iva_lineas,
                instance.id_empresa,
                factura.id_moneda,
                factura.monto_igtf,
            )
            factura.base_imponible = totales["base_imponible"]
            factura.monto_iva = totales["monto_iva"]
            factura.monto_igtf = totales["monto_igtf"]
            factura.monto_total = totales["monto_total"]
            factura.save(update_fields=["base_imponible", "monto_iva", "monto_igtf", "monto_total"])
        return factura


class DetalleFacturaFiscalSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleFacturaFiscal
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle_factura",
            "id_factura",
            "id_producto",
            "id_variante",
            "cantidad",
            "precio_unitario",
            "descuento_porcentaje",
            "descuento_monto",
            "subtotal",
            "monto_impuesto",
            "total_linea",
            "observaciones",
        ]


class NotaCreditoVentaSerializer(serializers.ModelSerializer):
    # Cliente anidado para mostrar nombre, razon_social, rif, telefono
    id_cliente = serializers.PrimaryKeyRelatedField(queryset=Cliente.objects.all())

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        cli = getattr(instance, "id_cliente", None)
        if cli:
            rep["id_cliente"] = {
                "id_cliente": str(getattr(cli, "id_cliente", "")),
                "nombre": getattr(cli, "nombre", ""),
                "razon_social": getattr(cli, "razon_social", ""),
                "rif": getattr(cli, "rif", ""),
                "telefono": getattr(cli, "telefono", ""),
            }
        else:
            rep["id_cliente"] = None
        return rep

    class Meta:
        model = NotaCreditoVenta
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_nota_credito",
            "id_cliente",
            "id_factura_origen",
            "id_moneda",
            "numero_nota_credito",
            "fecha_emision",
            "motivo",
            "monto_total",
            "estado",
            "observaciones",
            "fecha_creacion",
            "id_empresa",
        ]
        # H-API-1: id_empresa nunca lo fija el cliente; lo inyecta el ViewSet.
        read_only_fields = ("id_empresa", "id_nota_credito", "fecha_creacion")


class DetalleNotaCreditoVentaSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleNotaCreditoVenta
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle_nota_credito",
            "id_nota_credito",
            "id_producto",
            "id_variante",
            "cantidad",
            "precio_unitario",
            "subtotal",
            "monto_impuesto",
            "total_linea",
            "observaciones",
        ]


class DevolucionVentaSerializer(serializers.ModelSerializer):
    # Cliente anidado para mostrar nombre, razon_social, rif, telefono
    id_cliente = serializers.PrimaryKeyRelatedField(queryset=Cliente.objects.all())

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        cli = getattr(instance, "id_cliente", None)
        if cli:
            rep["id_cliente"] = {
                "id_cliente": str(getattr(cli, "id_cliente", "")),
                "nombre": getattr(cli, "nombre", ""),
                "razon_social": getattr(cli, "razon_social", ""),
                "rif": getattr(cli, "rif", ""),
                "telefono": getattr(cli, "telefono", ""),
            }
        else:
            rep["id_cliente"] = None
        return rep

    class Meta:
        model = DevolucionVenta
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_devolucion",
            "id_cliente",
            "id_factura_origen",
            "id_nota_venta_origen",
            "id_nota_credito_generada",
            "id_moneda",
            "numero_devolucion",
            "fecha_devolucion",
            "motivo_devolucion",
            "estado",
            "monto_total",
            "observaciones",
            "fecha_creacion",
            "id_empresa",
        ]
        # H-API-1: id_empresa nunca lo fija el cliente; lo inyecta el ViewSet.
        read_only_fields = ("id_empresa", "id_devolucion", "fecha_creacion")


class DetalleDevolucionVentaSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleDevolucionVenta
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle_devolucion",
            "id_devolucion",
            "id_producto",
            "id_variante",
            "cantidad_devuelta",
            "precio_unitario",
            "subtotal",
            "estado_producto",
            "accion_inventario",
            "observaciones",
        ]


class DetalleCotizacionNestedSerializer(_DetalleCantidadPrecioValidationMixin, serializers.ModelSerializer):
    id_cotizacion = serializers.PrimaryKeyRelatedField(queryset=Cotizacion.objects.all(), required=False)
    id_producto = serializers.PrimaryKeyRelatedField(queryset=Producto.objects.all())
    precio_unitario = serializers.DecimalField(max_digits=18, decimal_places=4, required=False)
    subtotal = serializers.DecimalField(max_digits=18, decimal_places=4, required=False)

    def to_representation(self, instance):
        return _serializar_producto_detalle(super().to_representation(instance), instance)

    class Meta:
        model = DetalleCotizacion
        fields = [
            "id_detalle_cotizacion",
            "id_cotizacion",
            "id_producto",
            "id_variante",
            "cantidad",
            "precio_unitario",
            "descuento_porcentaje",
            "descuento_monto",
            "subtotal",
            "observaciones",
        ]


class CotizacionSerializer(serializers.ModelSerializer):
    detalles = DetalleCotizacionNestedSerializer(many=True, required=False)
    # Cliente anidado para mostrar nombre, razon_social, rif, telefono
    id_cliente = serializers.PrimaryKeyRelatedField(queryset=Cliente.objects.all())
    fecha_cotizacion = serializers.DateField(required=False)
    fecha_vencimiento = serializers.DateField(required=False)
    id_moneda = serializers.PrimaryKeyRelatedField(queryset=Moneda.objects.all(), required=False)

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        cli = getattr(instance, "id_cliente", None)
        if cli:
            rep["id_cliente"] = {
                "id_cliente": str(getattr(cli, "id_cliente", "")),
                "nombre": getattr(cli, "nombre", ""),
                "razon_social": getattr(cli, "razon_social", ""),
                "rif": getattr(cli, "rif", ""),
                "telefono": getattr(cli, "telefono", ""),
            }
        else:
            rep["id_cliente"] = None
        return rep

    class Meta:
        model = Cotizacion
        exclude = ("referencia_externa", "documento_json")  # SEC-NEW-3: ocultar campos internos
        # H-API-1: id_empresa nunca lo fija el cliente; lo inyecta el ViewSet.
        # FE-HIGH-5: numero_cotizacion lo asigna el backend (no el cliente).
        read_only_fields = ("id_empresa", "id_cotizacion", "fecha_creacion", "numero_cotizacion")

    @staticmethod
    def _preparar_lineas(detalles_data, empresa=None, cliente=None, cotizacion=None):
        _validar_productos_detalle_empresa(detalles_data, empresa)
        lineas = []
        total = Decimal("0")
        for det in detalles_data:
            cant = Decimal(str(det["cantidad"]))
            prod_det = det["id_producto"]
            precio_raw = det.get("precio_unitario")
            if precio_raw is None and empresa is not None:
                from apps.ventas.services_precios import calcular_precio_dinamico

                res_dyn = calcular_precio_dinamico(
                    prod_det,
                    empresa,
                    contacto=getattr(cliente, "contacto", None) if cliente is not None else None,
                    cantidad=cant,
                )
                precio = Decimal(str(res_dyn["precio_final"]))
            else:
                precio = Decimal(str(precio_raw))
            desc_pct = Decimal(str(det.get("descuento_porcentaje") or 0))
            desc_mto = Decimal(str(det.get("descuento_monto") or 0))
            sub = det.get("subtotal")
            if sub is None:
                sub = max(
                    cant * precio * (Decimal("1") - desc_pct / Decimal("100")) - desc_mto,
                    Decimal("0"),
                ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            else:
                sub = Decimal(str(sub))
            if empresa is not None and cant > Decimal("0"):
                from apps.ventas.services import VentaError, _validar_piso_precio_linea

                precio_eff = (sub / cant).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
                try:
                    _validar_piso_precio_linea(
                        prod_det,
                        empresa,
                        precio_eff,
                        contacto=getattr(cliente, "contacto", None) if cliente is not None else None,
                        documento=cotizacion,
                    )
                except VentaError as exc:
                    raise serializers.ValidationError({"detalles": str(exc)}) from exc
            lineas.append({**det, "precio_unitario": precio, "subtotal": sub})
            total += sub
        return lineas, total

    @transaction.atomic
    def create(self, validated_data):
        detalles_data = validated_data.pop("detalles", [])
        empresa = validated_data.get("id_empresa")
        cliente = validated_data.get("id_cliente")
        _validar_cliente_empresa(cliente, empresa)
        if not validated_data.get("fecha_cotizacion"):
            validated_data["fecha_cotizacion"] = timezone.localdate()
        if not validated_data.get("fecha_vencimiento"):
            validated_data["fecha_vencimiento"] = validated_data["fecha_cotizacion"] + timedelta(days=15)
        if not validated_data.get("id_moneda") and empresa is not None:
            moneda = getattr(empresa, "id_moneda_base", None)
            if moneda is None:
                raise serializers.ValidationError({"id_moneda": "Configure moneda base en la empresa."})
            validated_data["id_moneda"] = moneda

        lineas, total_calc = self._preparar_lineas(detalles_data, empresa=empresa, cliente=cliente)
        desc_glob_pct = Decimal(str(validated_data.get("descuento_global_porcentaje") or 0))
        desc_glob_mto = Decimal(str(validated_data.get("descuento_global_monto") or 0))
        total_neto = max(total_calc * (Decimal("1") - desc_glob_pct / Decimal("100")) - desc_glob_mto, Decimal("0"))
        if not validated_data.get("monto_total") and total_neto > Decimal("0"):
            validated_data["monto_total"] = total_neto.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

        cot = super().create(validated_data)
        for linea in lineas:
            DetalleCotizacion.objects.create(id_cotizacion=cot, **linea)
        return cot

    @transaction.atomic
    def update(self, instance, validated_data):
        detalles_data = validated_data.pop("detalles", None)
        if "id_cliente" in validated_data:
            _validar_cliente_empresa(validated_data["id_cliente"], instance.id_empresa)
        if detalles_data is not None and instance.estado not in ("BORRADOR", "PENDIENTE"):
            raise serializers.ValidationError(
                {"detalles": "No se pueden modificar los detalles de una cotización en su estado actual."}
            )
        cot = super().update(instance, validated_data)
        if detalles_data is not None:
            lineas, total_calc = self._preparar_lineas(detalles_data, empresa=cot.id_empresa)
            cot.detalles.all().delete()
            for linea in lineas:
                DetalleCotizacion.objects.create(id_cotizacion=cot, **linea)
            if total_calc > Decimal("0"):
                cot.monto_total = total_calc
                cot.save(update_fields=["monto_total"])
        return cot


class DetalleCotizacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleCotizacion
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle_cotizacion",
            "id_cotizacion",
            "id_producto",
            "id_variante",
            "cantidad",
            "precio_unitario",
            "descuento_porcentaje",
            "descuento_monto",
            "subtotal",
            "observaciones",
        ]


class DetalleNotaVentaNestedSerializer(_DetalleCantidadPrecioValidationMixin, serializers.ModelSerializer):
    id_nota_venta = serializers.PrimaryKeyRelatedField(queryset=NotaVenta.objects.all(), required=False)
    id_producto = serializers.PrimaryKeyRelatedField(queryset=Producto.objects.all())
    precio_unitario = serializers.DecimalField(max_digits=18, decimal_places=4, required=False)
    subtotal = serializers.DecimalField(max_digits=18, decimal_places=4, required=False)

    def to_representation(self, instance):
        return _serializar_producto_detalle(super().to_representation(instance), instance)

    class Meta:
        model = DetalleNotaVenta
        fields = [
            "id_detalle_nota_venta",
            "id_nota_venta",
            "id_producto",
            "id_unidad_medida",
            "cantidad",
            "cantidad_entregada",
            "precio_unitario",
            "descuento_porcentaje",
            "descuento_monto",
            "subtotal",
            "observaciones",
        ]
        read_only_fields = ("cantidad_entregada",)


class NotaVentaSerializer(serializers.ModelSerializer):
    detalles = DetalleNotaVentaNestedSerializer(many=True, required=False)
    ambito_display = serializers.CharField(source="get_ambito_display", read_only=True)
    numero_nota_venta = serializers.CharField(source="numero_nota", read_only=True)
    fecha_nota_venta = serializers.DateField(source="fecha_nota", read_only=True)
    # Cliente anidado para mostrar nombre, razon_social, rif, telefono
    id_cliente = serializers.PrimaryKeyRelatedField(queryset=Cliente.objects.all())
    numero_nota = serializers.CharField(max_length=50, required=False, allow_blank=True)
    fecha_nota = serializers.DateField(required=False)

    def to_internal_value(self, data):
        if hasattr(data, "get"):
            mutable = data.copy() if hasattr(data, "copy") else dict(data)
            if "fecha_emision" in mutable and "fecha_nota" not in mutable:
                mutable["fecha_nota"] = mutable.get("fecha_emision")
            if "numero_nota" in mutable and not str(mutable.get("numero_nota") or "").strip():
                mutable.pop("numero_nota", None)
            data = mutable
        return super().to_internal_value(data)

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        cli = getattr(instance, "id_cliente", None)
        if cli:
            rep["id_cliente"] = {
                "id_cliente": str(getattr(cli, "id_cliente", "")),
                "nombre": getattr(cli, "nombre", ""),
                "razon_social": getattr(cli, "razon_social", ""),
                "rif": getattr(cli, "rif", ""),
                "telefono": getattr(cli, "telefono", ""),
            }
        else:
            rep["id_cliente"] = None
        return rep

    class Meta:
        model = NotaVenta
        exclude = ("referencia_externa", "documento_json")  # SEC-NEW-3: ocultar campos internos
        # H-API-1: id_empresa nunca lo fija el cliente; lo inyecta el ViewSet.
        read_only_fields = ("id_empresa", "id_nota_venta", "fecha_creacion")

    def validate_numero_nota(self, value):
        if not value:
            raise serializers.ValidationError("El número de nota es obligatorio.")
        return value

    def validate_ambito(self, value):
        if self.instance is not None and self.instance.estado != "BORRADOR" and value != self.instance.ambito:
            raise serializers.ValidationError("No se puede cambiar el ámbito de una nota de venta fuera de BORRADOR.")
        return value

    @staticmethod
    def _preparar_lineas(detalles_data, empresa=None, cliente=None, nota=None):
        _validar_productos_detalle_empresa(detalles_data, empresa)
        lineas = []
        for det in detalles_data:
            cant = Decimal(str(det["cantidad"]))
            prod_det = det["id_producto"]
            precio_raw = det.get("precio_unitario")
            if precio_raw is None and empresa is not None:
                from apps.ventas.services_precios import calcular_precio_dinamico

                res_dyn = calcular_precio_dinamico(
                    prod_det,
                    empresa,
                    contacto=getattr(cliente, "contacto", None) if cliente is not None else None,
                    cantidad=cant,
                )
                precio = Decimal(str(res_dyn["precio_final"]))
            else:
                precio = Decimal(str(precio_raw))
            desc_pct = Decimal(str(det.get("descuento_porcentaje") or 0))
            desc_mto = Decimal(str(det.get("descuento_monto") or 0))
            sub = det.get("subtotal")
            if sub is None:
                sub = max(
                    cant * precio * (Decimal("1") - desc_pct / Decimal("100")) - desc_mto,
                    Decimal("0"),
                ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            else:
                sub = Decimal(str(sub))
            if empresa is not None and cant > Decimal("0"):
                from apps.ventas.services import VentaError, _validar_piso_precio_linea

                precio_eff = (sub / cant).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
                try:
                    _validar_piso_precio_linea(
                        prod_det,
                        empresa,
                        precio_eff,
                        contacto=getattr(cliente, "contacto", None) if cliente is not None else None,
                        documento=nota,
                    )
                except VentaError as exc:
                    raise serializers.ValidationError({"detalles": str(exc)}) from exc
            lineas.append({**det, "precio_unitario": precio, "subtotal": sub})
        return lineas

    @transaction.atomic
    def create(self, validated_data):
        from apps.fiscal.services import siguiente_numero

        detalles_data = validated_data.pop("detalles", [])
        empresa = validated_data.get("id_empresa")
        cliente = validated_data.get("id_cliente")
        _validar_cliente_empresa(cliente, empresa)
        if not validated_data.get("fecha_nota"):
            validated_data["fecha_nota"] = timezone.localdate()
        if not validated_data.get("numero_nota"):
            if empresa is None:
                raise serializers.ValidationError({"numero_nota": "El número de nota es obligatorio."})
            validated_data["numero_nota"] = siguiente_numero(empresa, "NOTA_VENTA")

        nota = super().create(validated_data)
        for linea in self._preparar_lineas(detalles_data, empresa=empresa, cliente=cliente, nota=nota):
            DetalleNotaVenta.objects.create(id_nota_venta=nota, **linea)
        return nota

    @transaction.atomic
    def update(self, instance, validated_data):
        detalles_data = validated_data.pop("detalles", None)
        if "id_cliente" in validated_data:
            _validar_cliente_empresa(validated_data["id_cliente"], instance.id_empresa)
        if "id_pedido_origen" in validated_data and validated_data["id_pedido_origen"] is not None:
            if validated_data["id_pedido_origen"].id_empresa_id != instance.id_empresa_id:
                raise serializers.ValidationError({"id_pedido_origen": "El pedido no pertenece a esta empresa."})
        if detalles_data is not None and instance.estado != "BORRADOR":
            raise serializers.ValidationError(
                {"detalles": "No se pueden modificar los detalles de una nota de venta fuera de BORRADOR."}
            )
        nota = super().update(instance, validated_data)
        if detalles_data is not None:
            nota.detalles.all().delete()
            for linea in self._preparar_lineas(detalles_data, empresa=instance.id_empresa):
                DetalleNotaVenta.objects.create(id_nota_venta=nota, **linea)
        return nota


class DetalleNotaVentaSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleNotaVenta
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle_nota_venta",
            "id_nota_venta",
            "id_producto",
            "id_unidad_medida",
            "cantidad",
            "precio_unitario",
            "subtotal",
            "observaciones",
        ]

    def validate_cantidad(self, value):
        if value <= 0:
            raise serializers.ValidationError("La cantidad debe ser mayor que cero.")
        return value

    def validate_precio_unitario(self, value):
        if value < 0:
            raise serializers.ValidationError("El precio unitario no puede ser negativo.")
        return value


class NotaCreditoFiscalSerializer(serializers.ModelSerializer):
    # Cliente anidado para mostrar nombre, razon_social, rif, telefono
    id_cliente = serializers.PrimaryKeyRelatedField(queryset=Cliente.objects.all())

    def to_representation(self, instance):
        rep = super().to_representation(instance)
        cli = getattr(instance, "id_cliente", None)
        if cli:
            rep["id_cliente"] = {
                "id_cliente": str(getattr(cli, "id_cliente", "")),
                "nombre": getattr(cli, "nombre", ""),
                "razon_social": getattr(cli, "razon_social", ""),
                "rif": getattr(cli, "rif", ""),
                "telefono": getattr(cli, "telefono", ""),
            }
        else:
            rep["id_cliente"] = None
        return rep

    class Meta:
        model = NotaCreditoFiscal
        exclude = ("referencia_externa", "documento_json")  # SEC-NEW-3: ocultar campos internos
        # H-API-1: id_empresa nunca lo fija el cliente; lo inyecta el ViewSet.
        read_only_fields = ("id_empresa", "id_nota_credito_fiscal", "fecha_creacion")


class DetalleNotaCreditoFiscalSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleNotaCreditoFiscal
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle_nota_credito",
            "id_nota_credito_fiscal",
            "id_producto",
            "id_variante",
            "descripcion",
            "alicuota_iva",
            "cantidad",
            "precio_unitario",
            "descuento_porcentaje",
            "descuento_monto",
            "subtotal",
            "monto_impuesto",
            "total_linea",
            "observaciones",
        ]


class DetalleNotaDebitoFiscalSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleNotaDebitoFiscal
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle_nota_debito",
            "id_nota_debito_fiscal",
            "id_producto",
            "descripcion",
            "cantidad",
            "precio_unitario",
            "alicuota_iva",
            "subtotal",
            "monto_impuesto",
            "total_linea",
            "observaciones",
        ]
        read_only_fields = ["id_detalle_nota_debito"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        nota_actual = getattr(self.instance, "id_nota_debito_fiscal", None)
        nota_nueva = attrs.get("id_nota_debito_fiscal")
        if nota_actual is not None and nota_actual.estado != "BORRADOR":
            raise serializers.ValidationError(
                {"id_nota_debito_fiscal": "Solo se pueden modificar detalles de una nota de débito en BORRADOR."}
            )
        if nota_actual is not None and nota_nueva is not None and nota_nueva.pk != nota_actual.pk:
            raise serializers.ValidationError(
                {"id_nota_debito_fiscal": "No se puede reasignar un detalle a otra nota de débito fiscal."}
            )
        if nota_nueva is not None and nota_nueva.estado != "BORRADOR":
            raise serializers.ValidationError(
                {"id_nota_debito_fiscal": "Solo se pueden modificar detalles de una nota de débito en BORRADOR."}
            )
        nota = nota_nueva or nota_actual
        prod = attrs.get("id_producto") if "id_producto" in attrs else getattr(self.instance, "id_producto", None)
        if nota is not None and prod is not None and prod.id_empresa_id != nota.id_empresa_id:
            raise serializers.ValidationError({"id_producto": "El producto no pertenece a la empresa de la nota."})
        cantidad = attrs.get("cantidad", getattr(self.instance, "cantidad", None))
        if cantidad is not None and cantidad <= 0:
            raise serializers.ValidationError({"cantidad": "La cantidad debe ser mayor que cero."})
        precio = attrs.get("precio_unitario", getattr(self.instance, "precio_unitario", None))
        if precio is not None and precio < 0:
            raise serializers.ValidationError({"precio_unitario": "El precio unitario no puede ser negativo."})
        alicuota = attrs.get("alicuota_iva", getattr(self.instance, "alicuota_iva", None))
        if alicuota is not None and alicuota < 0:
            raise serializers.ValidationError({"alicuota_iva": "La alícuota IVA no puede ser negativa."})
        return attrs


class NotaDebitoFiscalSerializer(serializers.ModelSerializer):
    detalles = DetalleNotaDebitoFiscalSerializer(many=True, read_only=True)
    motivo_display = serializers.CharField(source="get_motivo_display", read_only=True)
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    ambito_display = serializers.CharField(source="get_ambito_display", read_only=True)
    cliente_nombre = serializers.CharField(source="id_cliente.razon_social", read_only=True)
    factura_numero = serializers.CharField(source="id_factura_origen.numero_factura", read_only=True)

    class Meta:
        model = NotaDebitoFiscal
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_nota_debito_fiscal",
            "id_empresa",
            "id_cliente",
            "cliente_nombre",
            "id_factura_origen",
            "factura_numero",
            "numero_control",
            "numero_nota_debito",
            "fecha_emision",
            "fecha_vencimiento",
            "base_imponible",
            "monto_iva",
            "monto_total",
            "id_moneda",
            "tasa_cambio",
            "motivo",
            "motivo_display",
            "estado",
            "estado_display",
            "ambito",
            "ambito_display",
            "observaciones",
            "activo",
            "fecha_creacion",
            "detalles",
        ]
        # H-API-1 / máquina de estados / ámbito fiscal: id_empresa, estado y ambito los fija el backend.
        read_only_fields = ("id_empresa", "id_nota_debito_fiscal", "estado", "ambito", "fecha_creacion")

    def validate(self, attrs):
        attrs = super().validate(attrs)
        factura = attrs.get("id_factura_origen") or getattr(self.instance, "id_factura_origen", None)
        cliente = attrs.get("id_cliente") or getattr(self.instance, "id_cliente", None)
        request = self.context.get("request")
        empresa_ctx = getattr(self.instance, "id_empresa", None)
        if empresa_ctx is None and request is not None:
            from apps.core.viewsets import get_empresa_primaria

            empresa_ctx = get_empresa_primaria(request.user)

        if empresa_ctx is not None:
            if factura is not None and factura.id_empresa_id != empresa_ctx.pk:
                raise serializers.ValidationError(
                    {"id_factura_origen": "La factura no pertenece a la empresa activa."}
                )
            if cliente is not None and cliente.id_empresa_id != empresa_ctx.pk:
                raise serializers.ValidationError({"id_cliente": "El cliente no pertenece a la empresa activa."})

        if factura is not None and cliente is not None and factura.id_cliente_id != cliente.pk:
            raise serializers.ValidationError({"id_cliente": "El cliente no coincide con el de la factura de origen."})

        nro = (attrs.get("numero_nota_debito", getattr(self.instance, "numero_nota_debito", "")) or "").strip()
        if nro and empresa_ctx is not None:
            dup_qs = NotaDebitoFiscal.objects.filter(id_empresa=empresa_ctx, numero_nota_debito=nro)
            if self.instance is not None:
                dup_qs = dup_qs.exclude(pk=self.instance.pk)
            if dup_qs.exists():
                raise serializers.ValidationError(
                    {"numero_nota_debito": "Ya existe una nota de débito fiscal con este número en la empresa."}
                )

        for campo in ("base_imponible", "monto_iva"):
            val = attrs.get(campo, getattr(self.instance, campo, None))
            if val is not None and val < 0:
                raise serializers.ValidationError({campo: "El monto no puede ser negativo."})
        total = attrs.get("monto_total", getattr(self.instance, "monto_total", None))
        if total is not None and total <= 0:
            raise serializers.ValidationError({"monto_total": "El monto total debe ser mayor que cero."})
        base = attrs.get("base_imponible", getattr(self.instance, "base_imponible", Decimal("0.00")))
        iva = attrs.get("monto_iva", getattr(self.instance, "monto_iva", Decimal("0.00")))
        if total is not None and base is not None and iva is not None:
            if Decimal(str(base)) + Decimal(str(iva)) != Decimal(str(total)):
                raise serializers.ValidationError(
                    {"monto_total": "El monto total debe coincidir con base_imponible + monto_iva."}
                )
        return attrs


class ListaPrecioSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListaPrecio
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_lista",
            "id_moneda",
            "nombre",
            "codigo",
            "es_referencia",
            "activo",
            "fecha_creacion",
            "id_empresa",
        ]
        # H-API-1: id_empresa nunca lo fija el cliente; lo inyecta el ViewSet.
        read_only_fields = ["id_lista", "fecha_creacion", "id_empresa"]


class DetallePrecioSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetallePrecio
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_detalle",
            "id_lista",
            "id_producto",
            "precio",
            "precio_minimo",
            "vigente_desde",
            "vigente_hasta",
            "activo",
        ]
        read_only_fields = ["id_detalle"]


# ── Comisiones de vendedores (1.G) ────────────────────────────────────────────


def _validar_porcentaje_comision(value):
    if value < 0 or value > 100:
        raise serializers.ValidationError("El porcentaje debe estar entre 0 y 100.")
    return value


class EsquemaComisionCategoriaSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source="categoria.nombre_categoria", read_only=True)

    class Meta:
        model = EsquemaComisionCategoria
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_esquema_comision_categoria",
            "esquema",
            "categoria",
            "categoria_nombre",
            "porcentaje",
        ]
        read_only_fields = ["id_esquema_comision_categoria"]

    def validate_porcentaje(self, value):
        return _validar_porcentaje_comision(value)

    def validate(self, data):
        # Coherencia de tenant entre los dos FKs: TenantFKScopeMixin ya acota
        # cada uno a empresas VISIBLES, pero un usuario con varias empresas
        # podría cruzar esquema de la empresa A con categoría de la B.
        esquema = data.get("esquema") or getattr(self.instance, "esquema", None)
        categoria = data.get("categoria") or getattr(self.instance, "categoria", None)
        if esquema is not None and categoria is not None and esquema.id_empresa_id != categoria.id_empresa_id:
            raise serializers.ValidationError(
                {"categoria": "La categoría debe pertenecer a la misma empresa que el esquema."}
            )
        return data


class ReglaPrecioDinamicoSerializer(serializers.ModelSerializer):
    tipo_factor_display = serializers.CharField(source="get_tipo_factor_display", read_only=True)
    modo_calculo_display = serializers.CharField(source="get_modo_calculo_display", read_only=True)

    class Meta:
        model = ReglaPrecioDinamico
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_regla",
            "id_empresa",
            "nombre",
            "codigo",
            "tipo_factor",
            "tipo_factor_display",
            "clave_condicion",
            "categoria",
            "producto",
            "cantidad_minima",
            "modo_calculo",
            "modo_calculo_display",
            "valor_factor",
            "codigo_tipo_tasa_referencia",
            "prioridad",
            "acumulable",
            "vigente_desde",
            "vigente_hasta",
            "activo",
            "fecha_creacion",
        ]
        read_only_fields = ("id_regla", "id_empresa", "fecha_creacion")

    def validate(self, attrs):
        attrs = super().validate(attrs)
        request = self.context.get("request")
        empresa_ctx = getattr(self.instance, "id_empresa", None)
        if empresa_ctx is None and request is not None:
            from apps.core.viewsets import get_empresa_primaria

            empresa_ctx = get_empresa_primaria(request.user)

        producto = attrs.get("producto", getattr(self.instance, "producto", None))
        categoria = attrs.get("categoria", getattr(self.instance, "categoria", None))
        if empresa_ctx is not None:
            if producto is not None and producto.id_empresa_id != empresa_ctx.pk:
                raise serializers.ValidationError({"producto": "El producto no pertenece a la empresa activa."})
            if categoria is not None and categoria.id_empresa_id != empresa_ctx.pk:
                raise serializers.ValidationError({"categoria": "La categoría no pertenece a la empresa activa."})

        codigo = (attrs.get("codigo", getattr(self.instance, "codigo", "")) or "").strip()
        if codigo and empresa_ctx is not None:
            dup_qs = ReglaPrecioDinamico.objects.filter(id_empresa=empresa_ctx, codigo=codigo)
            if self.instance is not None:
                dup_qs = dup_qs.exclude(pk=self.instance.pk)
            if dup_qs.exists():
                raise serializers.ValidationError({"codigo": "Ya existe una regla de precio con este código."})

        cant_min = attrs.get("cantidad_minima", getattr(self.instance, "cantidad_minima", Decimal("0")))
        if cant_min is not None and cant_min < 0:
            raise serializers.ValidationError({"cantidad_minima": "La cantidad mínima no puede ser negativa."})

        modo = attrs.get("modo_calculo", getattr(self.instance, "modo_calculo", "PORCENTAJE"))
        valor = attrs.get("valor_factor", getattr(self.instance, "valor_factor", Decimal("0")))
        if modo == "MULTIPLICADOR" and valor is not None and valor <= 0:
            raise serializers.ValidationError({"valor_factor": "El multiplicador debe ser mayor que cero."})

        desde = attrs.get("vigente_desde", getattr(self.instance, "vigente_desde", None))
        hasta = attrs.get("vigente_hasta", getattr(self.instance, "vigente_hasta", None))
        if desde and hasta and desde > hasta:
            raise serializers.ValidationError(
                {"vigente_hasta": "La vigencia 'hasta' no puede ser anterior a 'desde'."}
            )
        return attrs


class CotizarPrecioDinamicoInputSerializer(serializers.Serializer):
    """Input de POST /reglas-precio-dinamico/cotizar/."""

    id_producto = serializers.UUIDField()
    cantidad = serializers.DecimalField(max_digits=18, decimal_places=4, default=Decimal("1.0000"))
    moneda_pago = serializers.CharField(max_length=20, required=False, default="USD")
    id_contacto = serializers.UUIDField(required=False, allow_null=True)
    zona = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    segmento = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    fecha = serializers.DateField(required=False, allow_null=True)
    tipo_tasa_referencia = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")


class EsquemaComisionSerializer(serializers.ModelSerializer):
    vendedor_username = serializers.CharField(source="vendedor.username", read_only=True)
    overrides_categoria = EsquemaComisionCategoriaSerializer(many=True, read_only=True)
    modalidad_devengo_display = serializers.CharField(source="get_modalidad_devengo_display", read_only=True)

    class Meta:
        model = EsquemaComision
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_esquema_comision",
            "vendedor",
            "vendedor_username",
            "overrides_categoria",
            "porcentaje_base",
            "modalidad_devengo",
            "modalidad_devengo_display",
            "porcentaje_cobro_divisa",
            "porcentaje_cobro_bs",
            "meta_mensual_monto",
            "bono_meta_porcentaje",
            "vigente_desde",
            "vigente_hasta",
            "activo",
            "fecha_creacion",
            "id_empresa",
        ]
        # H-API-1: id_empresa nunca lo fija el cliente; lo inyecta el ViewSet.
        read_only_fields = ["id_esquema_comision", "id_empresa", "fecha_creacion"]

    def validate_porcentaje_base(self, value):
        return _validar_porcentaje_comision(value)

    def validate_porcentaje_cobro_divisa(self, value):
        return _validar_porcentaje_comision(value) if value is not None else None

    def validate_porcentaje_cobro_bs(self, value):
        return _validar_porcentaje_comision(value) if value is not None else None

    def validate_bono_meta_porcentaje(self, value):
        return _validar_porcentaje_comision(value)

    def validate_meta_mensual_monto(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("La meta mensual no puede ser negativa.")
        return value

    def validate(self, data):
        desde = data.get("vigente_desde", getattr(self.instance, "vigente_desde", None))
        hasta = data.get("vigente_hasta", getattr(self.instance, "vigente_hasta", None))
        if desde and hasta and desde > hasta:
            raise serializers.ValidationError(
                {"vigente_hasta": "La vigencia 'hasta' no puede ser anterior a 'desde'."}
            )
        return data


class LiquidarComisionesInputSerializer(serializers.Serializer):
    """
    Input de POST /comisiones/liquidar/ — vendedor + período devengado.
    La coherencia del rango (desde ≤ hasta) la valida el service
    ``liquidar_comisiones`` (única fuente de verdad; la vista mapea a 400).
    """

    vendedor = serializers.UUIDField()
    desde = serializers.DateField()
    hasta = serializers.DateField()


class DevengarComisionCobroInputSerializer(serializers.Serializer):
    """Input de POST /comisiones/devengar-cobro/."""

    id_nota_venta = serializers.UUIDField()
    id_pago = serializers.UUIDField(required=False, allow_null=True)
    moneda_cobro_iso = serializers.CharField(max_length=10, required=False, allow_blank=True)
    fecha_cobro = serializers.DateField(required=False, allow_null=True)


class ComisionVentaSerializer(serializers.ModelSerializer):
    """Solo lectura: las comisiones nacen del devengo y mutan vía /liquidar/."""

    vendedor_username = serializers.CharField(source="vendedor.username", read_only=True)
    numero_nota = serializers.CharField(source="nota_venta.numero_nota", read_only=True)

    class Meta:
        model = ComisionVenta
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_comision_venta",
            "vendedor",
            "vendedor_username",
            "nota_venta",
            "numero_nota",
            "esquema",
            "id_moneda",
            "liquidada_por",
            "base_comisionable",
            "monto",
            "estado",
            "origen_devengo",
            "moneda_cobro_tipo",
            "fecha_devengo",
            "fecha_liquidacion",
            "detalle_json",
            "fecha_creacion",
            "id_empresa",
        ]
        read_only_fields = fields


class PosLineaInputSerializer(serializers.Serializer):
    id_producto = serializers.UUIDField()
    id_variante = serializers.UUIDField(required=False, allow_null=True)
    cantidad = serializers.DecimalField(max_digits=18, decimal_places=4)
    precio_unitario = serializers.DecimalField(max_digits=18, decimal_places=4, required=False, allow_null=True)
    descuento_porcentaje = serializers.DecimalField(
        max_digits=5, decimal_places=2, required=False, default=Decimal("0.00")
    )
    descuento_monto = serializers.DecimalField(
        max_digits=18, decimal_places=4, required=False, default=Decimal("0.0000")
    )


class PosPagoInputSerializer(serializers.Serializer):
    id_metodo_pago = serializers.UUIDField()
    id_moneda = serializers.UUIDField()
    monto = serializers.DecimalField(max_digits=18, decimal_places=2)
    tasa = serializers.DecimalField(max_digits=18, decimal_places=4, required=False, default=Decimal("1.0000"))
    id_caja_virtual = serializers.UUIDField(required=False, allow_null=True)
    id_cuenta_bancaria = serializers.UUIDField(required=False, allow_null=True)
    id_datafono = serializers.UUIDField(required=False, allow_null=True)
    referencia = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")


class PosVueltoInputSerializer(serializers.Serializer):
    id_metodo_pago = serializers.UUIDField()
    id_moneda = serializers.UUIDField()
    monto = serializers.DecimalField(max_digits=18, decimal_places=2)
    tasa = serializers.DecimalField(max_digits=18, decimal_places=4, required=False, default=Decimal("1.0000"))
    id_caja_virtual = serializers.UUIDField(required=False, allow_null=True)
    id_cuenta_bancaria = serializers.UUIDField(required=False, allow_null=True)
    referencia = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")


class PosCobrarInputSerializer(serializers.Serializer):
    id_cliente = serializers.UUIDField()
    id_almacen = serializers.UUIDField()
    id_caja_fisica = serializers.UUIDField(required=False, allow_null=True)
    id_sesion_caja = serializers.UUIDField(required=False, allow_null=True)
    id_moneda = serializers.UUIDField(required=False, allow_null=True)
    tasa_cambio = serializers.DecimalField(max_digits=18, decimal_places=4, required=False, allow_null=True)
    ambito = serializers.ChoiceField(choices=["FISCAL", "GERENCIAL"], required=False, default="FISCAL")
    emitir_factura = serializers.BooleanField(required=False, default=True)
    descuento_global_porcentaje = serializers.DecimalField(
        max_digits=5, decimal_places=2, required=False, default=Decimal("0.00")
    )
    descuento_global_monto = serializers.DecimalField(
        max_digits=18, decimal_places=4, required=False, default=Decimal("0.0000")
    )
    omitir_piso_precio = serializers.BooleanField(required=False, default=False)
    id_solicitud_aprobacion = serializers.UUIDField(required=False, allow_null=True)
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")
    lineas = PosLineaInputSerializer(many=True)
    pagos = PosPagoInputSerializer(many=True)
    vueltos = PosVueltoInputSerializer(many=True, required=False, default=list)


class PagoPortalClienteSerializer(serializers.ModelSerializer):
    cliente_nombre = serializers.CharField(source="id_cliente.razon_social", read_only=True)
    moneda_iso = serializers.CharField(source="id_moneda.codigo_iso", read_only=True)
    metodo_pago_nombre = serializers.CharField(source="id_metodo_pago.nombre_metodo", read_only=True)

    class Meta:
        model = PagoPortalCliente
        fields = [
            "id_pago_portal",
            "id_empresa",
            "id_cliente",
            "cliente_nombre",
            "id_vendedor_reporta",
            "monto",
            "id_moneda",
            "moneda_iso",
            "id_metodo_pago",
            "metodo_pago_nombre",
            "tasa",
            "referencia",
            "comprobante_url",
            "estado",
            "observaciones",
            "id_pago_finanzas",
            "id_usuario_validacion",
            "fecha_validacion",
            "id_cuenta_bancaria",
            "id_caja_virtual",
            "id_caja_fisica",
            "id_factura_destino",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = fields


class AprobarPagoPortalInputSerializer(serializers.Serializer):
    id_cuenta_bancaria = serializers.UUIDField(required=False, allow_null=True)
    id_caja_virtual = serializers.UUIDField(required=False, allow_null=True)
    id_caja_fisica = serializers.UUIDField(required=False, allow_null=True)
    id_factura_destino = serializers.UUIDField(required=False, allow_null=True)
    id_cxc_destino = serializers.IntegerField(required=False, allow_null=True)
    tasa = serializers.DecimalField(max_digits=18, decimal_places=4, required=False, allow_null=True)
    aplicar_fifo = serializers.BooleanField(required=False, default=True)
    observaciones = serializers.CharField(required=False, allow_blank=True, default="")
