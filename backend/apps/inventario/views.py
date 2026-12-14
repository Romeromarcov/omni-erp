from datetime import timedelta
from decimal import Decimal

from django.db.models import F, Prefetch, Q
from django.utils import timezone
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.core.exceptions import domain_error_response
from apps.core.idempotency import IdempotentCreateMixin, idempotent
from apps.core.permissions import HasActiveModulePermission, HasGranularAccess, IsMfaEnrolledIfRequired
from apps.core.throttling import EscrituraRateThrottle
from apps.core.viewsets import (
    BaseModelViewSet,
    BaseReadOnlyViewSet,
    EmpresaInjectMixin,
    NulSafeFilterMixin,
    filtrar_ambito_queryset,
    get_empresa_primaria,
    get_empresas_visible,
    validar_uuid_param,
)
from apps.almacenes.models import Almacen

from .models import (
    CategoriaProducto,
    ConversionUnidadMedida,
    DetalleRequisicion,
    LoteProducto,
    MovimientoInventario,
    OperacionInventario,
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
from .serializers import (
    CategoriaProductoSerializer,
    ConversionUnidadMedidaSerializer,
    CrearOperacionSerializer,
    EvaluarReabastecimientoInputSerializer,
    EvaluarReabastecimientoResponseSerializer,
    GenerarBorradorInputSerializer,
    GenerarBorradorResponseSerializer,
    LoteProductoSerializer,
    MovimientoInventarioSerializer,
    OperacionInventarioSerializer,
    PasoOperacionSerializer,
    ProductoSerializer,
    ReglaReabastecimientoSerializer,
    RequisicionInternaSerializer,
    SerialProductoSerializer,
    StockActualSerializer,
    StockConsignacionClienteSerializer,
    StockConsignacionProveedorSerializer,
    UnidadMedidaSerializer,
    VarianteProductoSerializer,
)


def _empresas(request):
    return get_empresas_visible(request.user)


# ── Catálogo ──────────────────────────────────────────────────────────────────


class UnidadMedidaViewSet(BaseModelViewSet):
    queryset = UnidadMedida.objects.all()
    serializer_class = UnidadMedidaSerializer

    def get_queryset(self):
        return UnidadMedida.objects.filter(id_empresa__in=_empresas(self.request))


class CategoriaProductoViewSet(BaseModelViewSet):
    queryset = CategoriaProducto.objects.all()
    serializer_class = CategoriaProductoSerializer

    def get_queryset(self):
        return CategoriaProducto.objects.filter(id_empresa__in=_empresas(self.request)).order_by("nombre_categoria")


class ProductoViewSet(NulSafeFilterMixin, BaseModelViewSet):
    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer
    search_fields = ["nombre_producto", "sku", "codigo_barras", "descripcion", "referencia_externa"]
    ordering_fields = [
        "nombre_producto",
        "sku",
        "tipo_producto",
        "costo_promedio",
        "precio_venta_sugerido",
        "estrategia_salida",
        "activo",
        "fecha_creacion",
    ]

    def get_queryset(self):
        qs = Producto.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
            "id_categoria", "id_unidad_medida_base"
        )
        empresa_id = self.request.query_params.get("empresa")
        if empresa_id:
            qs = qs.filter(id_empresa=validar_uuid_param(empresa_id, "empresa"))
        return qs

    @action(detail=True, methods=["get"], url_path="kardex")
    def kardex(self, request, pk=None):
        """
        GET /api/inventario/productos/{pk}/kardex/

        Query params:
          almacen      — UUID de almacén (requerido para saldo corriente)
          fecha_desde  — YYYY-MM-DD (inclusive)
          fecha_hasta  — YYYY-MM-DD (inclusive)
        """
        from .services import delta_para_almacen

        producto = self.get_object()
        almacen_id = request.query_params.get("almacen")
        fecha_desde = request.query_params.get("fecha_desde")
        fecha_hasta = request.query_params.get("fecha_hasta")

        qs = MovimientoInventario.objects.filter(
            id_empresa__in=_empresas(request),
            id_producto=producto,
        ).select_related("id_almacen_origen", "id_almacen_destino", "id_usuario_registro")

        if almacen_id:
            qs = qs.filter(Q(id_almacen_origen=almacen_id) | Q(id_almacen_destino=almacen_id))

        if fecha_desde:
            qs = qs.filter(fecha_hora_movimiento__date__gte=fecha_desde)

        if fecha_hasta:
            qs = qs.filter(fecha_hora_movimiento__date__lte=fecha_hasta)

        qs = qs.order_by("fecha_hora_movimiento", "fecha_creacion")

        # Calcular saldo inicial si hay filtro de fecha y almacén
        saldo = Decimal("0")
        if almacen_id and fecha_desde:
            prior_qs = MovimientoInventario.objects.filter(
                id_empresa__in=_empresas(request),
                id_producto=producto,
                fecha_hora_movimiento__date__lt=fecha_desde,
            ).filter(Q(id_almacen_origen=almacen_id) | Q(id_almacen_destino=almacen_id))
            for mov in prior_qs:
                saldo += delta_para_almacen(mov, almacen_id)

        kardex_items = []
        for mov in qs:
            saldo_anterior = saldo
            delta = delta_para_almacen(mov, almacen_id) if almacen_id else Decimal("0")
            saldo += delta

            kardex_items.append(
                {
                    "id_movimiento": str(mov.id_movimiento_inventario),
                    "fecha_hora": mov.fecha_hora_movimiento,
                    "tipo_movimiento": mov.tipo_movimiento,
                    "cantidad": str(mov.cantidad),
                    "delta": str(delta),
                    "almacen_origen": (mov.id_almacen_origen.nombre_almacen if mov.id_almacen_origen else None),
                    "almacen_destino": (mov.id_almacen_destino.nombre_almacen if mov.id_almacen_destino else None),
                    "costo_unitario": (
                        str(mov.costo_unitario_movimiento) if mov.costo_unitario_movimiento is not None else None
                    ),
                    "saldo_anterior": str(saldo_anterior),
                    "saldo_posterior": str(saldo),
                    "observaciones": mov.observaciones,
                }
            )

        return Response(
            {
                "producto_id": str(producto.id_producto),
                "producto_nombre": producto.nombre_producto,
                "almacen_id": almacen_id,
                "saldo_final": str(saldo),
                "kardex": kardex_items,
            }
        )

    @action(detail=True, methods=["get"], url_path="semaforo-margen")
    def semaforo_margen(self, request, pk=None):
        """Evalúa el margen real respecto a ``costo_reposicion_usd`` (?precio_venta_usd=)."""
        from .services_supply_chain import InventarioSupplyChainError, evaluar_semaforo_margen_producto

        producto = self.get_object()
        raw_precio = request.query_params.get("precio_venta_usd")
        if raw_precio is not None and "\x00" in raw_precio:
            raise ValidationError({"precio_venta_usd": "Parámetro inválido."})
        try:
            res = evaluar_semaforo_margen_producto(producto, raw_precio)
        except InventarioSupplyChainError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(res)

    @action(detail=False, methods=["get"], url_path="buscar-barcode")
    def buscar_barcode(self, request):
        """Busca un producto activo por código de barras o SKU (?codigo=)."""
        from .serializers_supply_chain import resolver_empresa_usuario_inventario
        from .services_supply_chain import InventarioSupplyChainError, buscar_producto_por_barcode

        codigo = request.query_params.get("codigo", "")
        if "\x00" in str(codigo):
            raise ValidationError({"codigo": "Parámetro inválido."})
        empresa = resolver_empresa_usuario_inventario(request, request.query_params.get("empresa"))
        try:
            prod = buscar_producto_por_barcode(empresa, codigo)
        except InventarioSupplyChainError as exc:
            return domain_error_response(exc, status_code=status.HTTP_404_NOT_FOUND, key="detail")
        return Response(ProductoSerializer(prod, context={"request": request}).data)


class VarianteProductoViewSet(BaseModelViewSet):
    queryset = VarianteProducto.objects.all()
    serializer_class = VarianteProductoSerializer

    def get_queryset(self):
        # R-CODE-1: filtrar vía FK id_producto → id_empresa
        return VarianteProducto.objects.filter(id_producto__id_empresa__in=_empresas(self.request))


# ── Stock ─────────────────────────────────────────────────────────────────────


class StockActualViewSet(BaseReadOnlyViewSet):
    queryset = StockActual.objects.all()
    serializer_class = StockActualSerializer
    rbac_modulo = "inventario"

    def get_queryset(self):
        qs = StockActual.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
            "id_producto", "id_almacen", "id_variante"
        )
        producto_id = self.request.query_params.get("producto")
        almacen_id = self.request.query_params.get("almacen")
        empresa_id = self.request.query_params.get("empresa")
        if producto_id:
            qs = qs.filter(id_producto_id=validar_uuid_param(producto_id, "producto"))
        if almacen_id:
            qs = qs.filter(id_almacen_id=validar_uuid_param(almacen_id, "almacen"))
        if empresa_id:
            qs = qs.filter(id_empresa_id=validar_uuid_param(empresa_id, "empresa"))
        return qs.order_by("id_producto", "id_almacen")


# ── Movimientos ───────────────────────────────────────────────────────────────


class MovimientoInventarioViewSet(IdempotentCreateMixin, NulSafeFilterMixin, BaseModelViewSet):
    idempotency_scope = "inventario:movimiento_create"
    queryset = MovimientoInventario.objects.all()
    serializer_class = MovimientoInventarioSerializer
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ["tipo_movimiento", "ambito", "id_empresa", "id_producto"]
    search_fields = ["id_producto__nombre_producto", "id_producto__sku", "observaciones", "tipo_movimiento"]
    ordering_fields = ["fecha_hora_movimiento", "tipo_movimiento", "cantidad", "fecha_creacion"]

    def get_queryset(self):
        qs = (
            MovimientoInventario.objects.filter(id_empresa__in=_empresas(self.request))
            .select_related("id_producto", "id_almacen_origen", "id_almacen_destino", "id_lote", "id_unidad_medida")
            .order_by("-fecha_hora_movimiento")
        )
        return filtrar_ambito_queryset(qs, self.request)

    def perform_create(self, serializer):
        from .services import MovimientoInvalidoError, StockInsuficienteError, registrar_movimiento

        vd = serializer.validated_data
        lote_arg = vd.get("id_lote") or (vd.get("numero_lote") or "").strip() or None
        try:
            movimiento = registrar_movimiento(
                empresa=vd["id_empresa"],
                fecha_hora_movimiento=vd["fecha_hora_movimiento"],
                tipo_movimiento=vd["tipo_movimiento"],
                producto=vd["id_producto"],
                variante=vd.get("id_variante"),
                cantidad=vd["cantidad"],
                almacen_origen=vd.get("id_almacen_origen"),
                almacen_destino=vd.get("id_almacen_destino"),
                costo_unitario=vd.get("costo_unitario_movimiento"),
                documento_origen_id=vd.get("id_documento_origen"),
                nombre_modelo_origen=vd.get("nombre_modelo_origen"),
                usuario=self.request.user,
                observaciones=vd.get("observaciones"),
                lote=lote_arg,
                fecha_fabricacion=vd.get("fecha_fabricacion"),
                fecha_vencimiento=vd.get("fecha_vencimiento"),
                unidad_medida=vd.get("id_unidad_medida"),
                seriales=vd.get("seriales") or None,
                ambito=vd.get("ambito", "FISCAL"),
            )
        except (StockInsuficienteError, MovimientoInvalidoError) as exc:
            raise ValidationError(str(exc)) from exc

        serializer.instance = movimiento


# ── Otras tablas de inventario ────────────────────────────────────────────────


class ConversionUnidadMedidaViewSet(BaseModelViewSet):
    queryset = ConversionUnidadMedida.objects.all()
    serializer_class = ConversionUnidadMedidaSerializer

    def get_queryset(self):
        return ConversionUnidadMedida.objects.filter(id_empresa__in=_empresas(self.request))


class StockConsignacionClienteViewSet(BaseModelViewSet):
    queryset = StockConsignacionCliente.objects.all()
    serializer_class = StockConsignacionClienteSerializer

    def get_queryset(self):
        return StockConsignacionCliente.objects.filter(id_empresa__in=_empresas(self.request))


class StockConsignacionProveedorViewSet(BaseModelViewSet):
    queryset = StockConsignacionProveedor.objects.all()
    serializer_class = StockConsignacionProveedorSerializer

    def get_queryset(self):
        return StockConsignacionProveedor.objects.filter(id_empresa__in=_empresas(self.request))


class PasoOperacionViewSet(BaseModelViewSet):
    """CRUD de pasos configurables de operación (recepción/entrega) por almacén."""

    queryset = PasoOperacion.objects.all()
    serializer_class = PasoOperacionSerializer

    def get_queryset(self):
        # R-CODE-1
        qs = PasoOperacion.objects.filter(id_empresa__in=_empresas(self.request))
        almacen_id = self.request.query_params.get("almacen")
        tipo = self.request.query_params.get("tipo_operacion")
        if almacen_id:
            qs = qs.filter(id_almacen=almacen_id)
        if tipo:
            qs = qs.filter(tipo_operacion=tipo)
        return qs.order_by("id_almacen", "tipo_operacion", "secuencia")


class _OperacionInventarioBaseViewSet(BaseModelViewSet):
    """Base de recepciones/entregas con stepper. Las subclases fijan `tipo_operacion`."""

    serializer_class = OperacionInventarioSerializer
    tipo_operacion: str | None = None  # "RECEPCION" | "ENTREGA"

    def get_queryset(self):
        # R-CODE-1
        from .models import OperacionInventarioLinea

        return (
            OperacionInventario.objects.filter(
                id_empresa__in=_empresas(self.request), tipo_operacion=self.tipo_operacion
            )
            .prefetch_related(
                "pasos",
                Prefetch("lineas", queryset=OperacionInventarioLinea.objects.select_related("id_producto")),
            )
            .order_by("-fecha")
        )

    def create(self, request, *args, **kwargs):
        from .models import Producto, VarianteProducto
        from .operaciones import OperacionError, crear_operacion

        entrada = CrearOperacionSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        data = entrada.validated_data

        empresas = _empresas(request)
        almacen = Almacen.objects.filter(id_almacen=data["almacen"], id_empresa__in=empresas).first()
        if almacen is None:
            raise ValidationError({"almacen": "Almacén inexistente o de otra empresa."})
        empresa = almacen.id_empresa

        contraparte = None
        if data.get("almacen_contraparte"):
            contraparte = Almacen.objects.filter(id_almacen=data["almacen_contraparte"], id_empresa=empresa).first()
            if contraparte is None:
                raise ValidationError({"almacen_contraparte": "Almacén inexistente o de otra empresa."})

        lineas = []
        for ln in data["lineas"]:
            producto = Producto.objects.filter(id_producto=ln["producto"], id_empresa=empresa).first()
            if producto is None:
                raise ValidationError({"lineas": f"Producto {ln['producto']} inexistente o de otra empresa."})
            variante = None
            if ln.get("variante"):
                variante = VarianteProducto.objects.filter(id_variante=ln["variante"], id_producto=producto).first()
                if variante is None:
                    raise ValidationError({"lineas": "Variante inexistente para el producto."})
            lineas.append(
                {
                    "producto": producto,
                    "variante": variante,
                    "cantidad": ln["cantidad"],
                    "costo_unitario": ln.get("costo_unitario"),
                    "numero_lote": ln.get("numero_lote"),
                    "fecha_fabricacion": ln.get("fecha_fabricacion"),
                    "fecha_vencimiento": ln.get("fecha_vencimiento"),
                    "seriales_json": ln.get("seriales_json") or [],
                }
            )

        try:
            operacion = crear_operacion(
                empresa=empresa,
                almacen=almacen,
                tipo_operacion=self.tipo_operacion,
                origen_tipo=data["origen_tipo"],
                lineas=lineas,
                usuario=request.user,
                origen_id=data.get("origen_id"),
                almacen_contraparte=contraparte,
                motivo=data.get("motivo", ""),
            )
        except OperacionError as exc:
            raise ValidationError({"detail": str(exc)})

        salida = OperacionInventarioSerializer(operacion)
        return Response(salida.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path=r"step/(?P<step_id>[^/.]+)/confirm")
    def confirmar_step(self, request, pk=None, step_id=None):
        from .models import OperacionInventarioPaso
        from .operaciones import OperacionError, PasoFueraDeOrdenError, confirmar_paso

        operacion = self.get_object()
        paso = OperacionInventarioPaso.objects.filter(id_operacion_paso=step_id, id_operacion=operacion).first()
        if paso is None:
            raise ValidationError({"step_id": "El paso no existe en esta operación."})

        try:
            confirmar_paso(operacion=operacion, paso=paso, usuario=request.user)
        except (PasoFueraDeOrdenError, OperacionError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")

        operacion.refresh_from_db()
        return Response(OperacionInventarioSerializer(operacion).data)

    @action(
        detail=True,
        methods=["post"],
        url_path="escanear",
        throttle_classes=[*BaseModelViewSet.throttle_classes, EscrituraRateThrottle],
    )
    def escanear(self, request, pk=None):
        """Verifica líneas Pick-Pack-Ship mediante código de barras o SKU."""
        from .serializers_supply_chain import EscanearOperacionInputSerializer
        from .services_supply_chain import InventarioSupplyChainError, escanear_linea_operacion

        operacion = self.get_object()
        ser = EscanearOperacionInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            res = escanear_linea_operacion(
                operacion=operacion,
                codigo=vd["codigo"],
                cantidad=vd["cantidad"],
            )
        except InventarioSupplyChainError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(res, status=status.HTTP_200_OK)


class RecepcionViewSet(_OperacionInventarioBaseViewSet):
    tipo_operacion = "RECEPCION"


class EntregaViewSet(_OperacionInventarioBaseViewSet):
    tipo_operacion = "ENTREGA"


class ReportesInventarioViewSet(viewsets.ViewSet):
    """Reportes de inventario: existencias, movimientos y valoración (R-CODE-1)."""

    permission_classes = [IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission]
    rbac_modulo = "inventario"
    modulo_activo = "inventario"

    def _empresas(self):
        return _empresas(self.request)

    @action(detail=False, methods=["get"], url_path="existencias")
    def existencias(self, request):
        """Existencias por producto/almacén. Filtros: ?producto=&almacen=."""
        qs = StockActual.objects.filter(id_empresa__in=self._empresas()).select_related("id_producto", "id_almacen")
        producto = request.query_params.get("producto")
        almacen = request.query_params.get("almacen")
        if producto:
            qs = qs.filter(id_producto=producto)
        if almacen:
            qs = qs.filter(id_almacen=almacen)
        data = [
            {
                "producto_id": str(s.id_producto_id),
                "producto": s.id_producto.nombre_producto,
                "almacen_id": str(s.id_almacen_id),
                "almacen": s.id_almacen.nombre_almacen,
                "cantidad_disponible": str(s.cantidad_disponible),
                "cantidad_comprometida": str(s.cantidad_comprometida),
            }
            for s in qs.order_by("id_producto__nombre_producto", "id_almacen__nombre_almacen")
        ]
        return Response({"existencias": data})

    @action(detail=False, methods=["get"], url_path="movimientos")
    def movimientos(self, request):
        """Historial de movimientos. Filtros: ?producto=&almacen=&tipo=&fecha_desde=&fecha_hasta=."""
        qs = MovimientoInventario.objects.filter(id_empresa__in=self._empresas()).select_related(
            "id_producto", "id_almacen_origen", "id_almacen_destino"
        )
        producto = request.query_params.get("producto")
        almacen = request.query_params.get("almacen")
        tipo = request.query_params.get("tipo")
        fecha_desde = request.query_params.get("fecha_desde")
        fecha_hasta = request.query_params.get("fecha_hasta")
        if producto:
            qs = qs.filter(id_producto=producto)
        if almacen:
            qs = qs.filter(Q(id_almacen_origen=almacen) | Q(id_almacen_destino=almacen))
        if tipo:
            qs = qs.filter(tipo_movimiento=tipo)
        if fecha_desde:
            qs = qs.filter(fecha_hora_movimiento__date__gte=fecha_desde)
        if fecha_hasta:
            qs = qs.filter(fecha_hora_movimiento__date__lte=fecha_hasta)
        data = [
            {
                "id": str(m.id_movimiento_inventario),
                "fecha": m.fecha_hora_movimiento,
                "tipo": m.tipo_movimiento,
                "producto": m.id_producto.nombre_producto,
                "cantidad": str(m.cantidad),
                "costo_unitario": str(m.costo_unitario_movimiento)
                if m.costo_unitario_movimiento is not None
                else None,
                "almacen_origen": m.id_almacen_origen.nombre_almacen if m.id_almacen_origen else None,
                "almacen_destino": m.id_almacen_destino.nombre_almacen if m.id_almacen_destino else None,
            }
            for m in qs.order_by("-fecha_hora_movimiento")[:500]
        ]
        return Response({"movimientos": data})

    @action(detail=False, methods=["get"], url_path="valoracion")
    def valoracion(self, request):
        """
        Valoración de existencias por producto/almacén. Método-agnóstico:
        valor = Σ(ENTRADA.valor_total) − Σ(SALIDA.valor_total); coincide con FIFO
        (capas) y con costo Promedio móvil. Filtros: ?producto=&almacen=.
        """
        from decimal import Decimal as _D

        from django.db.models import Case, DecimalField, Sum, Value, When

        from .models import Producto, ValoracionInventario

        dec = DecimalField(max_digits=22, decimal_places=4)
        cero = Value(_D("0"), output_field=dec)
        qs = ValoracionInventario.objects.filter(id_empresa__in=self._empresas())
        producto = request.query_params.get("producto")
        almacen = request.query_params.get("almacen")
        if producto:
            qs = qs.filter(id_producto=producto)
        if almacen:
            qs = qs.filter(id_almacen=almacen)

        agregado = qs.values("id_producto", "id_almacen").annotate(
            ent_qty=Sum(Case(When(sentido="ENTRADA", then="cantidad"), default=cero, output_field=dec)),
            sal_qty=Sum(Case(When(sentido="SALIDA", then="cantidad"), default=cero, output_field=dec)),
            ent_val=Sum(Case(When(sentido="ENTRADA", then="valor_total"), default=cero, output_field=dec)),
            sal_val=Sum(Case(When(sentido="SALIDA", then="valor_total"), default=cero, output_field=dec)),
        )

        prod_ids = {a["id_producto"] for a in agregado}
        nombres = {
            p.pk: (p.nombre_producto, p.metodo_valoracion) for p in Producto.objects.filter(id_producto__in=prod_ids)
        }
        alm_ids = {a["id_almacen"] for a in agregado}
        almacenes = {a.pk: a.nombre_almacen for a in Almacen.objects.filter(id_almacen__in=alm_ids)}

        data = []
        for a in agregado:
            qty = (a["ent_qty"] or _D("0")) - (a["sal_qty"] or _D("0"))
            valor = (a["ent_val"] or _D("0")) - (a["sal_val"] or _D("0"))
            nombre, metodo = nombres.get(a["id_producto"], ("", ""))
            costo_prom = (valor / qty).quantize(_D("0.0001")) if qty > 0 else _D("0")
            data.append(
                {
                    "producto_id": str(a["id_producto"]),
                    "producto": nombre,
                    "almacen_id": str(a["id_almacen"]),
                    "almacen": almacenes.get(a["id_almacen"], ""),
                    "metodo": metodo,
                    "cantidad": str(qty),
                    "valor_total": str(valor),
                    "costo_promedio": str(costo_prom),
                }
            )
        data.sort(key=lambda d: (d["producto"], d["almacen"]))
        return Response({"valoracion": data})

    @action(detail=False, methods=["get"], url_path="resumen-dual")
    def resumen_dual(self, request):
        """Consolida inventario y movimientos por ámbito FISCAL vs GERENCIAL (?almacen=)."""
        from .serializers_supply_chain import resolver_empresa_usuario_inventario
        from .services_supply_chain import resumen_inventario_dual

        raw_almacen = request.query_params.get("almacen")
        almacen_id = validar_uuid_param(raw_almacen, "almacen") if raw_almacen else None
        raw_empresa = request.query_params.get("empresa")
        empresa_id = validar_uuid_param(raw_empresa, "empresa") if raw_empresa else None
        empresa = resolver_empresa_usuario_inventario(request, empresa_id)
        return Response(resumen_inventario_dual(empresa, almacen_id=almacen_id))


# ── Reabastecimiento y Lotes opt-in (Plan 08 §B.3) ────────────────────────────


class ReglaReabastecimientoViewSet(NulSafeFilterMixin, EmpresaInjectMixin, BaseModelViewSet):
    queryset = ReglaReabastecimiento.objects.all()
    serializer_class = ReglaReabastecimientoSerializer
    search_fields = ["id_producto__nombre_producto", "id_producto__sku", "id_almacen__nombre_almacen", "ruta"]
    ordering_fields = ["ruta", "stock_minimo", "stock_maximo", "activo", "fecha_creacion"]

    def get_queryset(self):
        # R-CODE-1
        qs = ReglaReabastecimiento.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
            "id_producto", "id_variante", "id_almacen", "id_proveedor_preferido", "id_almacen_origen"
        )
        almacen_id = self.request.query_params.get("almacen")
        producto_id = self.request.query_params.get("producto")
        if almacen_id:
            qs = qs.filter(id_almacen_id=validar_uuid_param(almacen_id, "almacen"))
        if producto_id:
            qs = qs.filter(id_producto_id=validar_uuid_param(producto_id, "producto"))
        return qs.order_by("id_producto__nombre_producto", "id_almacen__nombre_almacen", "pk")

    @swagger_auto_schema(
        request_body=EvaluarReabastecimientoInputSerializer,
        responses={200: EvaluarReabastecimientoResponseSerializer},
    )
    @action(detail=False, methods=["post"], url_path="evaluar")
    def evaluar(self, request):
        """POST /api/inventario/reglas-reabastecimiento/evaluar/ — Evalúa déficit y cantidades sugeridas."""
        from .services_reabastecimiento import evaluar_reabastecimiento

        entrada = EvaluarReabastecimientoInputSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data

        almacen = None
        if datos.get("almacen"):
            almacen = Almacen.objects.filter(pk=datos["almacen"], id_empresa__in=_empresas(request)).first()
            if almacen is None:
                return Response({"detail": "Almacén no encontrado."}, status=status.HTTP_404_NOT_FOUND)
            empresa = almacen.id_empresa
        else:
            empresa = get_empresa_primaria(request.user)
            if empresa is None:
                raise PermissionDenied("El usuario no tiene empresa asignada.")

        resultados = evaluar_reabastecimiento(
            empresa,
            almacen=almacen,
            incluir_ok=datos.get("incluir_ok", False),
        )
        serializados = [{k: str(v) if isinstance(v, Decimal) else v for k, v in item.items()} for item in resultados]
        return Response({"resultados": serializados}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        request_body=GenerarBorradorInputSerializer,
        responses={201: GenerarBorradorResponseSerializer},
    )
    @action(detail=True, methods=["post"], url_path="generar-borrador")
    def generar_borrador(self, request, pk=None):
        """POST /api/inventario/reglas-reabastecimiento/{pk}/generar-borrador/ — Crea borrador según ruta."""
        from .services_reabastecimiento import ReabastecimientoError, generar_borrador_reabastecimiento

        regla = self.get_object()
        entrada = GenerarBorradorInputSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data

        try:
            res = generar_borrador_reabastecimiento(
                regla,
                usuario=request.user,
                cantidad=datos.get("cantidad"),
                fecha_necesidad=datos.get("fecha_necesidad"),
            )
        except ReabastecimientoError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")

        return Response(res, status=status.HTTP_201_CREATED)


class LoteProductoViewSet(NulSafeFilterMixin, EmpresaInjectMixin, BaseModelViewSet):
    queryset = LoteProducto.objects.all()
    serializer_class = LoteProductoSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]
    search_fields = ["numero_lote", "id_producto__nombre_producto", "id_producto__sku", "id_almacen__nombre_almacen"]
    ordering_fields = [
        "numero_lote",
        "fecha_fabricacion",
        "fecha_vencimiento",
        "cantidad_disponible",
        "cantidad_reservada",
        "fecha_creacion",
    ]

    def get_queryset(self):
        # R-CODE-1
        qs = LoteProducto.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
            "id_producto", "id_almacen", "id_variante"
        )
        almacen_id = self.request.query_params.get("almacen")
        producto_id = self.request.query_params.get("producto")
        por_vencer_raw = self.request.query_params.get("por_vencer_dias")
        solo_con_stock = self.request.query_params.get("solo_con_stock")

        if almacen_id:
            qs = qs.filter(id_almacen_id=validar_uuid_param(almacen_id, "almacen"))
        if producto_id:
            qs = qs.filter(id_producto_id=validar_uuid_param(producto_id, "producto"))
        if por_vencer_raw is not None and str(por_vencer_raw).strip() != "":
            raw_str = str(por_vencer_raw)
            if "\x00" in raw_str:
                raise ValidationError({"por_vencer_dias": "Parámetro inválido."})
            try:
                dias = int(raw_str.strip())
            except ValueError as exc:
                raise ValidationError({"por_vencer_dias": "Debe ser un entero entre 0 y 36500."}) from exc
            if dias < 0 or dias > 36500:
                raise ValidationError({"por_vencer_dias": "Debe ser un entero entre 0 y 36500."})
            try:
                limite = timezone.localdate() + timedelta(days=dias)
            except (OverflowError, ValueError) as exc:
                raise ValidationError({"por_vencer_dias": "Valor fuera de rango permitido."}) from exc
            qs = qs.filter(fecha_vencimiento__isnull=False, fecha_vencimiento__lte=limite)
        if solo_con_stock is not None and str(solo_con_stock).strip().lower() in ("true", "1", "yes"):
            qs = qs.filter(cantidad_disponible__gt=0)

        return qs.order_by(F("fecha_vencimiento").asc(nulls_last=True), "numero_lote", "pk")


class RequisicionInternaViewSet(NulSafeFilterMixin, EmpresaInjectMixin, BaseModelViewSet):
    queryset = RequisicionInterna.objects.all()
    serializer_class = RequisicionInternaSerializer
    search_fields = ["numero_requisicion", "observaciones"]
    ordering_fields = ["fecha_solicitud", "numero_requisicion", "estado", "fecha_creacion"]

    def get_queryset(self):
        qs = (
            RequisicionInterna.objects.filter(id_empresa__in=_empresas(self.request))
            .select_related("id_almacen_origen", "id_departamento_destino", "solicitado_por", "aprobado_por")
            .prefetch_related(
                Prefetch("detalles", queryset=DetalleRequisicion.objects.select_related("id_producto", "id_variante"))
            )
        )
        estado = self.request.query_params.get("estado")
        if estado is not None and estado != "":
            if "\x00" in estado:
                raise ValidationError({"estado": "Parámetro inválido."})
            estado_norm = estado.strip().upper()
            validos = {"BORRADOR", "APROBADA", "DESPACHADA", "CANCELADA"}
            if estado_norm not in validos:
                raise ValidationError({"estado": f"Estado inválido. Opciones: {', '.join(sorted(validos))}."})
            qs = qs.filter(estado=estado_norm)

        raw_almacen = self.request.query_params.get("id_almacen_origen")
        if raw_almacen is not None and raw_almacen != "":
            qs = qs.filter(id_almacen_origen_id=validar_uuid_param(raw_almacen, "id_almacen_origen"))

        raw_depto = self.request.query_params.get("id_departamento_destino")
        if raw_depto is not None and raw_depto != "":
            qs = qs.filter(id_departamento_destino_id=validar_uuid_param(raw_depto, "id_departamento_destino"))

        return qs.order_by("-fecha_solicitud", "-fecha_creacion")

    def perform_create(self, serializer):
        empresa = get_empresa_primaria(self.request.user)
        if empresa is None:
            raise PermissionDenied("El usuario no tiene empresa asignada.")
        serializer.save(id_empresa=empresa, solicitado_por=self.request.user)

    @idempotent("inventario:aprobar-requisicion")
    @action(detail=True, methods=["post"], url_path="aprobar")
    def aprobar(self, request, pk=None):
        """POST /api/inventario/requisiciones-internas/{pk}/aprobar/ — Aprueba una requisición BORRADOR."""
        from .services import RequisicionError, aprobar_requisicion

        req = self.get_object()
        try:
            aprobar_requisicion(req, request.user)
        except RequisicionError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        req.refresh_from_db()
        return Response(RequisicionInternaSerializer(req, context={"request": request}).data)

    @idempotent("inventario:despachar-requisicion")
    @action(detail=True, methods=["post"], url_path="despachar")
    def despachar(self, request, pk=None):
        """POST /api/inventario/requisiciones-internas/{pk}/despachar/ — Despacha una requisición APROBADA."""
        from .services import RequisicionError, despachar_requisicion_interna

        req = self.get_object()
        try:
            despachar_requisicion_interna(req, request.user)
        except RequisicionError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        req.refresh_from_db()
        return Response(RequisicionInternaSerializer(req, context={"request": request}).data)

    @idempotent("inventario:cancelar-requisicion")
    @action(detail=True, methods=["post"], url_path="cancelar")
    def cancelar(self, request, pk=None):
        """POST /api/inventario/requisiciones-internas/{pk}/cancelar/ — Cancela una requisición BORRADOR/APROBADA."""
        from .services import RequisicionError, cancelar_requisicion

        req = self.get_object()
        try:
            cancelar_requisicion(req)
        except RequisicionError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        req.refresh_from_db()
        return Response(RequisicionInternaSerializer(req, context={"request": request}).data)


class SerialProductoViewSet(NulSafeFilterMixin, EmpresaInjectMixin, BaseModelViewSet):
    queryset = SerialProducto.objects.all()
    serializer_class = SerialProductoSerializer
    rbac_modulo = "inventario"
    search_fields = ["numero_serie", "id_producto__nombre_producto", "id_producto__sku"]
    ordering_fields = ["numero_serie", "estado", "fecha_garantia_fin", "fecha_creacion"]

    def get_queryset(self):
        qs = SerialProducto.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
            "id_producto", "id_almacen", "id_lote"
        )
        producto_id = self.request.query_params.get("producto")
        almacen_id = self.request.query_params.get("almacen")
        estado = self.request.query_params.get("estado")
        if producto_id:
            qs = qs.filter(id_producto_id=validar_uuid_param(producto_id, "producto"))
        if almacen_id:
            qs = qs.filter(id_almacen_id=validar_uuid_param(almacen_id, "almacen"))
        if estado:
            qs = qs.filter(estado=estado.strip().upper())
        return qs.order_by("id_producto__nombre_producto", "numero_serie", "pk")
