from decimal import InvalidOperation
import logging
import re
import uuid

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.http import HttpResponse
from drf_yasg.utils import no_body, swagger_auto_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.core.exceptions import domain_error_response
from apps.core.viewsets import (
    BaseModelViewSet,
    BaseReadOnlyViewSet,
    EmpresaInjectMixin,
    filtrar_ambito_queryset,
    get_empresas_visible,
)

from .models import (
    DetalleFacturaCompra,
    DetalleOfertaProveedor,
    DetalleOrdenCompra,
    DetalleRecepcionMercancia,
    DetalleRequisicionCompra,
    DetalleSolicitudCotizacion,
    DevolucionCompra,
    FacturaCompra,
    NotaCreditoProveedor,
    OfertaProveedor,
    OrdenCompra,
    RecepcionMercancia,
    RequisicionCompra,
    SolicitudCotizacion,
)
from .serializers import (
    AdjudicarOfertaInputSerializer,
    AdjudicarOfertaResponseSerializer,
    AprobarFacturaCompraInputSerializer,
    CompararOfertasResponseSerializer,
    CrearRfqDesdeRequisicionesInputSerializer,
    DetalleFacturaCompraSerializer,
    DetalleOfertaProveedorSerializer,
    DetalleOrdenCompraSerializer,
    DetalleRecepcionMercanciaSerializer,
    DetalleRequisicionCompraSerializer,
    DetalleSolicitudCotizacionSerializer,
    DevolucionCompraSerializer,
    FacturaCompraSerializer,
    NotaCreditoProveedorSerializer,
    OfertaProveedorSerializer,
    OrdenCompraSerializer,
    RecepcionMercanciaSerializer,
    RegistrarDevolucionCompraInputSerializer,
    RequisicionCompraSerializer,
    SolicitudCotizacionSerializer,
)

logger = logging.getLogger(__name__)


def _empresas(request):
    return get_empresas_visible(request.user)


def _validar_uuid(valor: str, campo: str) -> str:
    limpio = str(valor).replace("\x00", "").strip()
    try:
        return str(uuid.UUID(limpio))
    except (ValueError, TypeError) as exc:
        raise ValidationError({campo: f"'{valor}' no es un UUID válido."}) from exc


class _NulSafeFilterMixin:
    """Rechaza bytes NUL en query params (``?search=``, ``?ordering=``, etc.) con HTTP 400."""

    def filter_queryset(self, queryset):
        request = getattr(self, "request", None)
        if request is not None:
            for key, values in request.query_params.lists():
                if "\x00" in str(key):
                    raise ValidationError({"error": "Parámetro de consulta inválido."})
                for val in values:
                    if isinstance(val, str) and "\x00" in val:
                        raise ValidationError({key: "Parámetro de consulta inválido."})
        return super().filter_queryset(queryset)


class OrdenCompraViewSet(_NulSafeFilterMixin, EmpresaInjectMixin, BaseModelViewSet):  # H-API-2
    queryset = OrdenCompra.objects.all()
    serializer_class = OrdenCompraSerializer
    search_fields = ["numero_orden", "observaciones", "id_proveedor__razon_social"]
    ordering_fields = ["fecha_orden", "numero_orden", "estado", "fecha_creacion"]

    def get_queryset(self):
        # R-CODE-1
        return filtrar_ambito_queryset(
            OrdenCompra.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
                "id_proveedor", "id_almacen_destino", "id_oferta_origen", "id_moneda"
            ),
            self.request,
        )

    def perform_destroy(self, instance):
        if instance.estado in ("APROBADA", "CERRADA", "ANULADA"):
            raise ValidationError({"estado": f"No se puede eliminar una orden de compra en estado {instance.estado}."})
        instance.delete()

    @action(detail=True, methods=["post"], url_path="aprobar")
    def aprobar(self, request, pk=None):
        """POST /ordenes-compra/{pk}/aprobar/ — Aprueba una OC en estado BORRADOR/ENVIADA."""
        from .services import CompraError, aprobar_orden_compra

        oc = self.get_object()
        try:
            aprobar_orden_compra(oc, request.user)
        except CompraError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response({"detail": "Orden aprobada.", "estado": oc.estado})

    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        """GET /api/compras/ordenes-compra/{pk}/pdf/ — Descarga PDF de la orden de compra."""
        from .pdf_orden_compra import generar_pdf_orden_compra

        oc = self.get_object()
        try:
            pdf_bytes = generar_pdf_orden_compra(oc)
        except ImportError:
            logger.exception("Generación de PDF de orden de compra no disponible")
            return Response({"error": "Generación de PDF no disponible en este servidor."}, status=503)

        safe_num = re.sub(r"[^A-Za-z0-9._-]+", "_", str(oc.numero_orden or oc.pk))
        resp = HttpResponse(pdf_bytes, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="orden_compra_{safe_num}.pdf"'
        resp["X-Content-Type-Options"] = "nosniff"
        return resp


class DetalleOrdenCompraViewSet(_NulSafeFilterMixin, BaseModelViewSet):
    queryset = DetalleOrdenCompra.objects.all()
    serializer_class = DetalleOrdenCompraSerializer
    search_fields = ["observaciones", "id_producto__nombre_producto"]
    ordering_fields = ["cantidad", "precio_unitario", "subtotal"]

    def get_queryset(self):
        # R-CODE-1 via parent
        return DetalleOrdenCompra.objects.filter(id_orden_compra__id_empresa__in=_empresas(self.request))

    def perform_destroy(self, instance):
        if instance.id_orden_compra.estado in ("APROBADA", "CERRADA", "ANULADA"):
            raise ValidationError(
                {
                    "id_orden_compra": (
                        f"No se pueden eliminar líneas de una orden de compra en estado {instance.id_orden_compra.estado}."
                    )
                }
            )
        instance.delete()


class RecepcionMercanciaViewSet(_NulSafeFilterMixin, EmpresaInjectMixin, BaseModelViewSet):  # H-API-2
    queryset = RecepcionMercancia.objects.all()
    serializer_class = RecepcionMercanciaSerializer
    search_fields = ["observaciones", "id_orden_compra__numero_orden"]
    ordering_fields = ["fecha_recepcion", "monto_total", "fecha_creacion"]

    def get_queryset(self):
        # R-CODE-1
        return filtrar_ambito_queryset(
            RecepcionMercancia.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
                "id_orden_compra", "id_orden_compra__id_proveedor", "id_moneda"
            ),
            self.request,
        )

    @action(detail=False, methods=["post"], url_path="recepcionar")
    def recepcionar(self, request):
        """
        POST /recepciones-mercancia/recepcionar/ — Registra una recepción de mercancía.

        Body: {
            "orden_compra_id": "<uuid>",
            "almacen_id": "<uuid>",
            "items": [{"producto_id": "<uuid>", "cantidad": 10, "costo_unitario": "25.00"}, ...]
        }
        """
        from datetime import date as _date

        from django.core.exceptions import ValidationError as DjangoValidationError

        from apps.almacenes.models import Almacen
        from .models import OrdenCompra
        from .services import CompraError, registrar_recepcion

        oc_id = request.data.get("orden_compra_id")
        almacen_id = request.data.get("almacen_id")
        items_raw = request.data.get("items", [])

        if not oc_id or not almacen_id or not items_raw:
            return Response(
                {"detail": "orden_compra_id, almacen_id e items son requeridos."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            oc = OrdenCompra.objects.get(pk=oc_id, id_empresa__in=_empresas(request))
            # H-SEC-11: el almacén debe pertenecer a la misma empresa de la OC (R-CODE-1).
            almacen = Almacen.objects.get(pk=almacen_id, id_empresa=oc.id_empresa)
        except (DjangoValidationError, ValueError, TypeError):
            return Response(
                {"detail": "Identificador de orden de compra o almacén inválido."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except (OrdenCompra.DoesNotExist, Almacen.DoesNotExist):
            return Response(
                {"detail": "Orden de compra o almacén no encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Resolve product instances for each item
        from apps.inventario.models import Producto

        def _parse_opt_date(raw_val, field_name):
            if not raw_val:
                return None
            if isinstance(raw_val, _date):
                return raw_val
            try:
                return _date.fromisoformat(str(raw_val).strip())
            except ValueError as exc:
                raise CompraError(f"{field_name} inválida: use formato YYYY-MM-DD.") from exc

        if not isinstance(items_raw, list):
            return Response(
                {"detail": "items debe ser una lista."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        items = []
        for it in items_raw:
            if not isinstance(it, dict):
                return Response(
                    {"detail": "Cada ítem de recepción debe ser un objeto válido."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                # H-SEC-11: el producto debe pertenecer a la empresa de la OC (R-CODE-1).
                producto = Producto.objects.get(pk=it["producto_id"], id_empresa=oc.id_empresa)
            except (Producto.DoesNotExist, KeyError, DjangoValidationError, ValueError, TypeError, AttributeError):
                return Response(
                    {"detail": f"Producto '{it.get('producto_id')}' no encontrado."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                fecha_fab = _parse_opt_date(it.get("fecha_fabricacion"), "fecha_fabricacion")
                fecha_ven = _parse_opt_date(it.get("fecha_vencimiento"), "fecha_vencimiento")
            except CompraError as exc:
                return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
            if fecha_fab is not None and fecha_ven is not None and fecha_ven < fecha_fab:
                return Response(
                    {"detail": "La fecha de vencimiento no puede ser anterior a la de fabricación."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            items.append(
                {
                    "producto": producto,
                    "cantidad": it.get("cantidad"),
                    "costo_unitario": it.get("costo_unitario", "0"),
                    "id_unidad_medida": it.get("id_unidad_medida") or it.get("unidad_medida"),
                    "alicuota_iva": it.get("alicuota_iva"),
                    "es_exento": bool(it.get("es_exento", False)),
                    "numero_lote": it.get("numero_lote") or it.get("lote"),
                    "fecha_fabricacion": fecha_fab,
                    "fecha_vencimiento": fecha_ven,
                    "seriales": it.get("seriales") or [],
                }
            )

        try:
            resultado = registrar_recepcion(
                oc,
                almacen,
                request.user,
                items,
                alicuota_iva=request.data.get("alicuota_iva"),
                es_exento=bool(request.data.get("es_exento", False)),
            )
        except CompraError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        except (DjangoValidationError, IntegrityError, InvalidOperation, ValueError, TypeError, AttributeError):
            logger.exception("Error controlado en recepcionar OC %s", oc_id)
            return Response(
                {"detail": "Datos inválidos al registrar la recepción."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        oc.refresh_from_db()
        return Response(
            {
                "recepcion_id": str(resultado["recepcion"].pk),
                "movimientos": len(resultado["movimientos"]),
                "cxp_id": str(resultado["cxp"].pk) if resultado.get("cxp") else None,
                "monto_total": str(resultado["recepcion"].monto_total),
                "orden_cerrada": bool(resultado.get("orden_cerrada")),
                "orden_estado": oc.estado,
            },
            status=status.HTTP_201_CREATED,
        )


class FacturaCompraViewSet(_NulSafeFilterMixin, EmpresaInjectMixin, BaseModelViewSet):  # H-API-2
    queryset = FacturaCompra.objects.all()
    serializer_class = FacturaCompraSerializer
    filterset_fields = ["ambito", "id_empresa", "id_proveedor", "id_orden_compra"]
    search_fields = ["numero_factura", "observaciones"]
    ordering_fields = ["fecha_emision", "numero_factura", "monto_total", "fecha_creacion"]

    def get_queryset(self):
        # R-CODE-1
        return filtrar_ambito_queryset(
            FacturaCompra.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
                "id_orden_compra", "id_proveedor", "id_recepcion", "id_moneda", "id_asiento"
            ),
            self.request,
        )

    @action(detail=False, methods=["post"], url_path="facturar")
    def facturar(self, request):
        """
        POST /facturas-compra/facturar/ — Registra la factura de proveedor sobre una recepción.

        Body: {"recepcion_id": "<uuid>", "numero_factura": "FAC-001", "fecha_emision": "YYYY-MM-DD"}
        """
        from decimal import Decimal, InvalidOperation

        from apps.inventario.models import Producto

        from .models import RecepcionMercancia
        from .services import CompraError, registrar_factura_compra

        recepcion_id = request.data.get("recepcion_id")
        numero_factura = request.data.get("numero_factura")

        if not recepcion_id or not isinstance(numero_factura, str) or not numero_factura.strip():
            return Response(
                {"detail": "recepcion_id y numero_factura son requeridos."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            recepcion = RecepcionMercancia.objects.get(pk=recepcion_id, id_empresa__in=_empresas(request))
        except (DjangoValidationError, ValueError, TypeError, AttributeError):
            return Response({"detail": "Identificador de recepción inválido."}, status=status.HTTP_400_BAD_REQUEST)
        except RecepcionMercancia.DoesNotExist:
            return Response({"detail": "Recepción no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        items_param = None
        if "items" in request.data and request.data.get("items") is not None:
            raw_items = request.data.get("items")
            if not isinstance(raw_items, list):
                return Response({"detail": "items debe ser una lista."}, status=status.HTTP_400_BAD_REQUEST)
            items_param = []
            for it in raw_items:
                if not isinstance(it, dict):
                    return Response(
                        {"detail": "Cada ítem de factura debe ser un objeto válido."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                try:
                    prod = Producto.objects.get(pk=it.get("producto_id"), id_empresa=recepcion.id_empresa)
                except (Producto.DoesNotExist, DjangoValidationError, ValueError, TypeError, AttributeError, KeyError):
                    return Response(
                        {"detail": f"Producto '{it.get('producto_id')}' no encontrado."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                items_param.append(
                    {
                        "producto": prod,
                        "cantidad": it.get("cantidad"),
                        "precio_unitario": it.get("precio_unitario"),
                        "alicuota_iva": it.get("alicuota_iva"),
                        "es_exento": bool(it.get("es_exento", False)),
                    }
                )

        tol_cant = Decimal("0")
        tol_prec = Decimal("1.00")
        try:
            if request.data.get("tolerancia_cantidad_pct") is not None:
                tol_cant = Decimal(str(request.data.get("tolerancia_cantidad_pct")))
            if request.data.get("tolerancia_precio_pct") is not None:
                tol_prec = Decimal(str(request.data.get("tolerancia_precio_pct")))
        except (InvalidOperation, ValueError, TypeError):
            return Response({"detail": "Tolerancias inválidas."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            resultado = registrar_factura_compra(
                recepcion,
                numero_factura=numero_factura.strip(),
                fecha_emision=request.data.get("fecha_emision"),
                usuario=request.user,
                ambito=request.data.get("ambito"),
                numero_control=request.data.get("numero_control", ""),
                alicuota_iva=request.data.get("alicuota_iva"),
                es_exento=bool(request.data.get("es_exento", False)),
                items=items_param,
                tolerancia_cantidad_pct=tol_cant,
                tolerancia_precio_pct=tol_prec,
            )
        except CompraError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        except (DjangoValidationError, IntegrityError, InvalidOperation, ValueError, TypeError, AttributeError):
            logger.exception("Error controlado en facturar recepción %s", recepcion_id)
            return Response(
                {"detail": "Datos inválidos o duplicados al registrar la factura de compra."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        fac = resultado["factura"]
        return Response(
            {
                "factura_id": str(fac.pk),
                "numero_factura": fac.numero_factura,
                "numero_control": fac.numero_control,
                "base_imponible": str(fac.base_imponible),
                "monto_iva": str(fac.monto_iva),
                "monto_total": str(fac.monto_total),
                "estado": fac.estado,
            },
            status=status.HTTP_201_CREATED,
        )

    @swagger_auto_schema(request_body=AprobarFacturaCompraInputSerializer)
    @action(detail=True, methods=["post"], url_path="aprobar")
    def aprobar(self, request, pk=None):
        """POST /facturas-compra/{pk}/aprobar/ — Exige 3-Way Matching (si tiene OC) y contabiliza."""
        from decimal import Decimal

        from .services import CompraError, aprobar_factura_compra

        factura = self.get_object()
        ser = AprobarFacturaCompraInputSerializer(data=request.data if isinstance(request.data, dict) else {})
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            res = aprobar_factura_compra(
                factura,
                request.user,
                tolerancia_cantidad_pct=vd.get("tolerancia_cantidad_pct", Decimal("0")),
                tolerancia_precio_pct=vd.get("tolerancia_precio_pct", Decimal("1.00")),
            )
        except CompraError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")

        fac = res["factura"]
        return Response(
            {
                "factura_id": str(fac.pk),
                "estado": fac.estado,
                "asiento_id": str(res["asiento"].pk) if res.get("asiento") else None,
                "matching": res.get("matching"),
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["get", "post"], url_path="validar-three-way-matching")
    def validar_three_way_matching(self, request, pk=None):
        """Cruza OrdenCompra ↔ RecepcionMercancia ↔ FacturaCompra (3-Way Matching)."""
        from decimal import Decimal

        from .serializers_supply_chain import ValidarThreeWayMatchingInputSerializer
        from .services_supply_chain import SupplyChainCompraError, validar_three_way_matching

        factura = self.get_object()
        raw = request.data if request.method == "POST" and isinstance(request.data, dict) else {}
        if request.method == "GET":
            for k in ("tolerancia_cantidad_pct", "tolerancia_precio_pct"):
                val = request.query_params.get(k)
                if val is not None:
                    if "\x00" in val:
                        raise ValidationError({k: "Parámetro inválido."})
                    raw = {**raw, k: val}

        ser = ValidarThreeWayMatchingInputSerializer(data=raw)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        try:
            res = validar_three_way_matching(
                factura,
                tolerancia_cantidad_pct=vd.get("tolerancia_cantidad_pct", Decimal("0")),
                tolerancia_precio_pct=vd.get("tolerancia_precio_pct", Decimal("1.00")),
            )
        except SupplyChainCompraError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(res, status=status.HTTP_200_OK)


class RequisicionCompraViewSet(_NulSafeFilterMixin, EmpresaInjectMixin, BaseModelViewSet):  # H-API-2
    queryset = RequisicionCompra.objects.all()
    serializer_class = RequisicionCompraSerializer
    search_fields = ["numero_requisicion", "justificacion", "observaciones"]
    ordering_fields = [
        "fecha_requisicion",
        "fecha_necesidad",
        "numero_requisicion",
        "estado",
        "prioridad",
        "fecha_creacion",
    ]

    def get_queryset(self):
        # R-CODE-1
        qs = RequisicionCompra.objects.filter(id_empresa__in=_empresas(self.request))
        estado = self.request.query_params.get("estado")
        if estado:
            qs = qs.filter(estado=estado.replace("\x00", "").strip())
        return qs

    @swagger_auto_schema(request_body=no_body, responses={200: RequisicionCompraSerializer})
    @action(detail=True, methods=["post"], url_path="enviar-aprobacion")
    def enviar_aprobacion(self, request, pk=None):
        """POST /requisiciones-compra/{pk}/enviar-aprobacion/ — Envía una requisición BORRADOR a aprobación."""
        from apps.gestion_aprobaciones.services import AprobacionError

        from .services import CompraError
        from .services_procurement import enviar_requisicion_aprobacion

        req = self.get_object()
        try:
            actualizada = enviar_requisicion_aprobacion(req, request.user)
        except (CompraError, AprobacionError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(RequisicionCompraSerializer(actualizada).data, status=status.HTTP_200_OK)

    @swagger_auto_schema(request_body=no_body, responses={200: RequisicionCompraSerializer})
    @action(detail=True, methods=["post"], url_path="confirmar-aprobacion")
    def confirmar_aprobacion(self, request, pk=None):
        """POST /requisiciones-compra/{pk}/confirmar-aprobacion/ — Pasa de PENDIENTE a APROBADA tras resolver flujo."""
        from apps.gestion_aprobaciones.services import AprobacionError

        from .services import CompraError
        from .services_procurement import confirmar_aprobacion_requisicion

        req = self.get_object()
        try:
            actualizada = confirmar_aprobacion_requisicion(req, request.user)
        except (CompraError, AprobacionError) as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        return Response(RequisicionCompraSerializer(actualizada).data, status=status.HTTP_200_OK)


class DetalleRequisicionCompraViewSet(_NulSafeFilterMixin, BaseModelViewSet):
    queryset = DetalleRequisicionCompra.objects.all()
    serializer_class = DetalleRequisicionCompraSerializer
    search_fields = ["justificacion", "observaciones", "id_producto__nombre_producto"]
    ordering_fields = ["cantidad_solicitada", "precio_estimado"]

    def get_queryset(self):
        # R-CODE-1 via parent
        return DetalleRequisicionCompra.objects.filter(id_requisicion__id_empresa__in=_empresas(self.request))


class SolicitudCotizacionViewSet(_NulSafeFilterMixin, EmpresaInjectMixin, BaseModelViewSet):  # H-API-2
    queryset = SolicitudCotizacion.objects.all()
    serializer_class = SolicitudCotizacionSerializer
    search_fields = ["numero_solicitud", "observaciones"]
    ordering_fields = ["fecha_solicitud", "fecha_vencimiento", "numero_solicitud", "estado", "fecha_creacion"]

    def get_queryset(self):
        # R-CODE-1
        qs = SolicitudCotizacion.objects.filter(id_empresa__in=_empresas(self.request)).prefetch_related(
            "requisiciones", "proveedores_invitados"
        )
        estado = self.request.query_params.get("estado")
        if estado:
            qs = qs.filter(estado=estado.replace("\x00", "").strip())
        return qs

    @swagger_auto_schema(
        request_body=CrearRfqDesdeRequisicionesInputSerializer,
        responses={201: SolicitudCotizacionSerializer},
    )
    @action(detail=False, methods=["post"], url_path="desde-requisiciones")
    def desde_requisiciones(self, request):
        """POST /solicitudes-cotizacion/desde-requisiciones/ — Consolida requisiciones APROBADA en una RFQ."""
        from .services import CompraError
        from .services_procurement import crear_rfq_desde_requisiciones

        serializer = CrearRfqDesdeRequisicionesInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = serializer.validated_data

        req_ids = [str(pk) for pk in datos["requisicion_ids"]]
        prov_ids = [str(pk) for pk in datos["proveedores_ids"]]
        empresas = _empresas(request)

        reqs = list(
            RequisicionCompra.objects.filter(pk__in=set(req_ids), id_empresa__in=empresas).select_related("id_empresa")
        )
        if len(reqs) != len(set(req_ids)):
            return Response(
                {"detail": "Una o más requisiciones no encontradas."},
                status=status.HTTP_404_NOT_FOUND,
            )

        empresa = reqs[0].id_empresa
        try:
            rfq = crear_rfq_desde_requisiciones(
                empresa=empresa,
                requisicion_ids=req_ids,
                proveedores_ids=prov_ids,
                fecha_vencimiento=datos["fecha_vencimiento"],
                usuario=request.user,
                observaciones=datos.get("observaciones", ""),
                numero_solicitud=datos.get("numero_solicitud", ""),
            )
        except CompraError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")

        return Response(SolicitudCotizacionSerializer(rfq).data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(responses={200: CompararOfertasResponseSerializer})
    @action(detail=True, methods=["get"], url_path="comparar-ofertas")
    def comparar_ofertas(self, request, pk=None):
        """GET /solicitudes-cotizacion/{pk}/comparar-ofertas/ — Matriz comparativa lado a lado."""
        from .services_procurement import comparar_ofertas_rfq

        rfq = self.get_object()
        return Response(comparar_ofertas_rfq(rfq), status=status.HTTP_200_OK)


class DetalleSolicitudCotizacionViewSet(_NulSafeFilterMixin, BaseModelViewSet):
    queryset = DetalleSolicitudCotizacion.objects.all()
    serializer_class = DetalleSolicitudCotizacionSerializer
    search_fields = ["especificaciones", "observaciones", "id_producto__nombre_producto"]
    ordering_fields = ["cantidad"]

    def get_queryset(self):
        # R-CODE-1 via parent
        return DetalleSolicitudCotizacion.objects.filter(
            id_solicitud_cotizacion__id_empresa__in=_empresas(self.request)
        )


class OfertaProveedorViewSet(_NulSafeFilterMixin, BaseModelViewSet):
    queryset = OfertaProveedor.objects.all()
    serializer_class = OfertaProveedorSerializer
    search_fields = ["numero_oferta", "condiciones_pago", "observaciones", "id_proveedor__razon_social"]
    ordering_fields = [
        "fecha_oferta",
        "fecha_vencimiento",
        "numero_oferta",
        "monto_total",
        "estado",
        "fecha_creacion",
    ]

    def get_queryset(self):
        # R-CODE-1 via SolicitudCotizacion parent
        qs = OfertaProveedor.objects.filter(id_solicitud_cotizacion__id_empresa__in=_empresas(self.request))
        estado = self.request.query_params.get("estado")
        solicitud_id = self.request.query_params.get("solicitud")
        if estado:
            qs = qs.filter(estado=estado.replace("\x00", "").strip())
        if solicitud_id:
            qs = qs.filter(id_solicitud_cotizacion_id=_validar_uuid(solicitud_id, "solicitud"))
        return qs

    @swagger_auto_schema(
        request_body=AdjudicarOfertaInputSerializer,
        responses={201: AdjudicarOfertaResponseSerializer},
    )
    @action(detail=True, methods=["post"], url_path="adjudicar")
    def adjudicar(self, request, pk=None):
        """POST /ofertas-proveedor/{pk}/adjudicar/ — Adjudica total/parcialmente la oferta a una OrdenCompra."""
        from apps.almacenes.models import Almacen

        from .services import CompraError
        from .services_procurement import adjudicar_oferta_a_orden_compra

        oferta = self.get_object()
        serializer = AdjudicarOfertaInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = serializer.validated_data

        almacen = Almacen.objects.filter(
            pk=datos["id_almacen_destino"],
            id_empresa__in=_empresas(request),
        ).first()
        if almacen is None:
            return Response({"detail": "Almacén destino no encontrado."}, status=status.HTTP_404_NOT_FOUND)

        parcial = datos.get("adjudicacion_parcial")
        try:
            resultado = adjudicar_oferta_a_orden_compra(
                oferta=oferta,
                almacen_destino=almacen,
                usuario=request.user,
                adjudicacion_parcial=parcial,
                rechazar_competidoras=datos.get("rechazar_competidoras", True),
            )
        except CompraError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")

        oc = resultado["orden_compra"]
        return Response(
            {
                "id_orden_compra": str(oc.pk),
                "numero_orden": oc.numero_orden,
                "estado_orden": oc.estado,
                "monto_total": str(resultado["monto_total"]),
                "oferta_id": str(resultado["oferta"].pk),
                "oferta_estado": resultado["oferta"].estado,
                "rfq_id": str(resultado["rfq"].pk),
                "rfq_estado": resultado["rfq"].estado,
                "lineas": resultado["lineas"],
            },
            status=status.HTTP_201_CREATED,
        )


class DetalleOfertaProveedorViewSet(_NulSafeFilterMixin, BaseModelViewSet):
    queryset = DetalleOfertaProveedor.objects.all()
    serializer_class = DetalleOfertaProveedorSerializer
    search_fields = ["observaciones", "id_producto__nombre_producto"]
    ordering_fields = ["cantidad", "precio_unitario", "subtotal"]

    def get_queryset(self):
        # R-CODE-1 via OfertaProveedor → SolicitudCotizacion
        return DetalleOfertaProveedor.objects.filter(
            id_oferta__id_solicitud_cotizacion__id_empresa__in=_empresas(self.request)
        )


class DetalleRecepcionMercanciaViewSet(_NulSafeFilterMixin, BaseModelViewSet):
    queryset = DetalleRecepcionMercancia.objects.all()
    serializer_class = DetalleRecepcionMercanciaSerializer
    search_fields = ["observaciones", "id_producto__nombre_producto"]
    ordering_fields = ["cantidad_esperada", "cantidad_recibida", "costo_unitario", "subtotal"]

    def get_queryset(self):
        # R-CODE-1 via parent
        return DetalleRecepcionMercancia.objects.filter(id_recepcion__id_empresa__in=_empresas(self.request))


class DetalleFacturaCompraViewSet(_NulSafeFilterMixin, BaseModelViewSet):
    queryset = DetalleFacturaCompra.objects.all()
    serializer_class = DetalleFacturaCompraSerializer
    search_fields = ["observaciones", "id_producto__nombre_producto"]
    ordering_fields = ["cantidad", "precio_unitario", "subtotal", "total_linea"]

    def get_queryset(self):
        # R-CODE-1 via parent
        return DetalleFacturaCompra.objects.filter(
            id_factura_compra__id_empresa__in=_empresas(self.request)
        ).select_related("id_factura_compra", "id_producto", "id_detalle_recepcion")

    def _validar_factura_editable(self, factura):
        if factura is not None and factura.estado in ("CONTABILIZADA", "ANULADA"):
            raise ValidationError(
                {
                    "id_factura_compra": (
                        f"No se pueden modificar ni eliminar líneas de una factura en estado {factura.estado}."
                    )
                }
            )

    def perform_create(self, serializer):
        fac = serializer.validated_data.get("id_factura_compra")
        self._validar_factura_editable(fac)
        serializer.save()

    def perform_update(self, serializer):
        self._validar_factura_editable(serializer.instance.id_factura_compra)
        nueva_factura = serializer.validated_data.get("id_factura_compra")
        if nueva_factura is not None:
            self._validar_factura_editable(nueva_factura)
        serializer.save()

    def perform_destroy(self, instance):
        self._validar_factura_editable(instance.id_factura_compra)
        instance.delete()


class DevolucionCompraViewSet(_NulSafeFilterMixin, BaseReadOnlyViewSet):
    queryset = DevolucionCompra.objects.all()
    serializer_class = DevolucionCompraSerializer
    rbac_modulo = "compras"
    search_fields = ["numero_devolucion", "numero_nota_credito", "motivo", "id_proveedor__razon_social"]
    ordering_fields = ["fecha_devolucion", "monto_total", "estado", "fecha_creacion"]

    def get_queryset(self):
        qs = (
            DevolucionCompra.objects.filter(id_empresa__in=_empresas(self.request))
            .select_related("id_recepcion", "id_factura_compra", "id_proveedor", "id_almacen", "id_asiento")
            .prefetch_related("detalles__id_producto")
        )
        return filtrar_ambito_queryset(qs, self.request)

    @swagger_auto_schema(
        request_body=RegistrarDevolucionCompraInputSerializer, responses={201: DevolucionCompraSerializer}
    )
    @action(detail=False, methods=["post"], url_path="registrar")
    def registrar(self, request):
        """POST /devoluciones-compra/registrar/ — Registra devolución a proveedor + NC + reversión."""
        from apps.almacenes.models import Almacen
        from apps.inventario.models import Producto

        from .services import CompraError, registrar_devolucion_compra

        ser = RegistrarDevolucionCompraInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        vd = ser.validated_data
        empresas = _empresas(request)

        recepcion = RecepcionMercancia.objects.filter(pk=vd["recepcion_id"], id_empresa__in=empresas).first()
        if recepcion is None:
            return Response({"detail": "Recepción no encontrada."}, status=status.HTTP_404_NOT_FOUND)
        almacen = Almacen.objects.filter(pk=vd["almacen_id"], id_empresa=recepcion.id_empresa).first()
        if almacen is None:
            return Response({"detail": "Almacén no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        factura = None
        if vd.get("factura_compra_id"):
            factura = FacturaCompra.objects.filter(pk=vd["factura_compra_id"], id_empresa=recepcion.id_empresa).first()
            if factura is None:
                return Response({"detail": "Factura de compra no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        items = []
        for it in vd["items"]:
            prod = Producto.objects.filter(pk=it["producto_id"], id_empresa=recepcion.id_empresa).first()
            if prod is None:
                return Response(
                    {"detail": f"Producto '{it['producto_id']}' no encontrado."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            items.append(
                {
                    "producto": prod,
                    "cantidad": it["cantidad"],
                    "alicuota_iva": it.get("alicuota_iva"),
                }
            )

        try:
            res = registrar_devolucion_compra(
                recepcion,
                almacen,
                request.user,
                items,
                factura_compra=factura,
                motivo=vd["motivo"],
                numero_devolucion=vd.get("numero_devolucion", ""),
                numero_nota_credito=vd.get("numero_nota_credito", ""),
                fecha_devolucion=vd.get("fecha_devolucion"),
            )
        except CompraError as exc:
            return domain_error_response(exc, status_code=status.HTTP_400_BAD_REQUEST, key="detail")
        except (DjangoValidationError, IntegrityError, InvalidOperation, ValueError, TypeError, AttributeError):
            logger.exception("Error controlado en registrar devolucion compra")
            return Response(
                {"detail": "Datos inválidos al registrar la devolución de compra."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        dev = res["devolucion"]
        return Response(
            DevolucionCompraSerializer(dev, context={"request": request}).data, status=status.HTTP_201_CREATED
        )


class NotaCreditoProveedorViewSet(_NulSafeFilterMixin, BaseReadOnlyViewSet):
    queryset = NotaCreditoProveedor.objects.all()
    serializer_class = NotaCreditoProveedorSerializer
    rbac_modulo = "compras"
    search_fields = ["numero_nota_credito", "numero_control", "id_proveedor__razon_social"]
    ordering_fields = ["fecha_emision", "monto_total", "saldo_disponible", "estado", "fecha_creacion"]

    def get_queryset(self):
        qs = NotaCreditoProveedor.objects.filter(id_empresa__in=_empresas(self.request)).select_related(
            "id_proveedor", "id_devolucion_compra", "id_factura_compra"
        )
        return filtrar_ambito_queryset(qs, self.request)
