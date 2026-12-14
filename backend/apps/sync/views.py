"""Endpoint de pull de deltas para clientes offline — CTF-008 Nivel 2 (paso 1).

`GET /api/sync/pull/?entity=<tipo>&desde=<ISO8601>&limite=<n>`

Read-only: devuelve los registros del catálogo de la empresa creados o
modificados desde `desde` (cursor por `fecha_actualizacion`). No hay escritura
todavía (el push idempotente + outbox son incrementos posteriores), así que este
paso no tiene riesgo de pérdida de datos.

Reglas: autenticado, aislado por empresa (R-CODE-1), Decimal serializado como
string para no perder precisión (R-CODE-4).
"""

from __future__ import annotations

import datetime
import uuid
from decimal import Decimal

from django.apps import apps as django_apps
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.exceptions import domain_error_response
from apps.core.idempotency import idempotent
from apps.core.permissions import HasActiveModulePermission, HasGranularAccess, IsMfaEnrolledIfRequired
from apps.core.viewsets import get_empresas_visible, resolver_empresa_activa

from .registry import SYNC_ENTITIES
from .serializers import SyncPushInputSerializer
from .services import (
    SyncConflictError,
    SyncPushError,
    VentaPosError,
    aplicar_actualizacion_optimista,
    aplicar_lote_actualizaciones_optimistas,
    contiene_nul,
    crear_venta_pos_offline,
)

LIMITE_DEFECTO = 500
LIMITE_MAXIMO = 1000


def _jsonificar(valor):
    """Convierte valores del ORM a tipos JSON-safe preservando precisión."""
    if isinstance(valor, Decimal):
        return str(valor)
    if isinstance(valor, uuid.UUID):
        return str(valor)
    if isinstance(valor, (datetime.datetime, datetime.date)):
        return valor.isoformat()
    return valor


class SyncPullView(APIView):
    """Pull incremental de una entidad de catálogo para la réplica local."""

    permission_classes = [IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission]
    rbac_modulo = "ventas"
    modulo_activo = "ventas"

    def get(self, request):
        nombre = request.query_params.get("entity")
        entidad = SYNC_ENTITIES.get(nombre)
        if entidad is None:
            return Response(
                {"error": f"Entidad no sincronizable: {nombre!r}.", "entidades": sorted(SYNC_ENTITIES)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        desde = None
        desde_raw = request.query_params.get("desde")
        if desde_raw:
            desde = parse_datetime(desde_raw)
            if desde is None:
                return Response(
                    {"error": "El parámetro 'desde' no es un timestamp ISO 8601 válido."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        try:
            limite = int(request.query_params.get("limite", LIMITE_DEFECTO))
        except (TypeError, ValueError):
            return Response(
                {"error": "El parámetro 'limite' debe ser un entero."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        limite = max(1, min(limite, LIMITE_MAXIMO))

        empresas = get_empresas_visible(request.user)
        if not empresas.exists():
            return Response(
                {"error": "El usuario no tiene empresa asignada."},
                status=status.HTTP_403_FORBIDDEN,
            )

        tiene_selector_empresa = bool(
            request.headers.get("X-Empresa-ID")
            or request.query_params.get("id_empresa")
            or request.query_params.get("empresa")
            or request.query_params.get("empresa_id")
        )
        if tiene_selector_empresa:
            empresa_activa = resolver_empresa_activa(request)
            empresas = empresas.filter(pk=empresa_activa.pk)

        modelo = django_apps.get_model(entidad.model_label)
        qs = modelo.objects.filter(**{f"{entidad.empresa_field}__in": empresas})
        if desde is not None:
            # `__gte` (inclusivo) es idempotente: reenviar el mismo cursor puede
            # repetir el registro del borde, que el cliente reaplica por PK.
            qs = qs.filter(**{f"{entidad.delta_field}__gte": desde})

        order = tuple(entidad.pk_field if c == "pk" else c for c in entidad.order_by)
        qs = qs.order_by(*order)

        # Pedimos uno extra para saber si hay más páginas.
        filas = list(qs.values(*entidad.fields)[: limite + 1])
        hay_mas = len(filas) > limite
        filas = filas[:limite]
        resultados = [{k: _jsonificar(v) for k, v in fila.items()} for fila in filas]

        if nombre == "productos" and resultados:
            from apps.fiscal.models import ConfiguracionFiscalEmpresa, TasaIVAEmpresa
            from apps.inventario.models import Producto
            from apps.inventario.services import resolver_iva_venta_producto

            prod_ids = [r["id_producto"] for r in resultados]
            prods_map = {
                str(p.pk): p
                for p in Producto.objects.filter(pk__in=prod_ids).select_related(
                    "id_empresa",
                    "id_configuracion_impuesto_venta_default__impuesto",
                )
            }
            emp_ids = {p.id_empresa_id for p in prods_map.values()}
            cfg_map = {
                c.id_empresa_id: c for c in ConfiguracionFiscalEmpresa.objects.filter(id_empresa_id__in=emp_ids)
            }
            tasa_map: dict = {}
            for ft in TasaIVAEmpresa.objects.filter(id_empresa_id__in=emp_ids, tipo="GENERAL", activo=True):
                rt = Decimal(str(ft.tasa or "0"))
                tasa_map[ft.id_empresa_id] = (rt * Decimal("100") if rt <= Decimal("1") else rt).quantize(
                    Decimal("0.01")
                )
            for item_r in resultados:
                p_obj = prods_map.get(str(item_r["id_producto"]))
                if p_obj is not None:
                    ap_iva, alic_iva = resolver_iva_venta_producto(
                        p_obj,
                        p_obj.id_empresa,
                        cfg_fiscal=cfg_map.get(p_obj.id_empresa_id),
                        cfg_fiscal_loaded=True,
                        tasa_general_iva=tasa_map.get(p_obj.id_empresa_id),
                    )
                    item_r["aplica_iva"] = ap_iva
                    item_r["alicuota_iva"] = str(alic_iva)

        return Response(
            {
                "entity": nombre,
                # Cursor autoritativo para el próximo pull (reloj del servidor).
                "server_time": timezone.now().isoformat(),
                "count": len(resultados),
                "has_more": hay_mas,
                "results": resultados,
            }
        )


class SyncPushVentasView(APIView):
    """Push atómico e idempotente de una venta POS offline — ADR-012.

    ``POST /api/sync/push/ventas/`` (cabecera ``Idempotency-Key: <client_uuid>``)

    Recibe el sobre ``VentaOffline`` completo y crea nota + detalles + entrega +
    pagos en una sola transacción reutilizando los services de dinero existentes
    (ver ``apps.sync.services.crear_venta_pos_offline``). Reenviar el mismo sobre
    (misma clave) devuelve la misma respuesta sin duplicar la venta.
    """

    permission_classes = [IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission]
    rbac_modulo = "ventas"
    modulo_activo = "ventas"

    @idempotent("sync:push-venta")
    def post(self, request):
        clave = request.META.get("HTTP_IDEMPOTENCY_KEY") or request.headers.get("Idempotency-Key")
        if not clave:
            return Response(
                {
                    "error": "Esta operación requiere la cabecera 'Idempotency-Key' "
                    "(client_uuid de la venta) para no duplicar dinero."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        empresa = resolver_empresa_activa(request)
        if empresa is None:
            return Response(
                {"error": "El usuario no tiene empresa asignada."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            resultado = crear_venta_pos_offline(empresa, request.user, request.data)
        except VentaPosError as exc:
            # 4xx de validación → la clave de idempotencia NO se consume; el cajero
            # corrige y reenvía (ADR-012 §5: no es transitorio, no se reintenta en bucle).
            codigo = getattr(exc, "codigo", None)
            extra = {"codigo": codigo} if codigo else None
            return domain_error_response(
                exc,
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                extra=extra,
            )

        return Response(resultado, status=status.HTTP_201_CREATED)


class SyncPushView(APIView):
    """Push optimista de ediciones offline (individual o lote) — CTF-008 Nivel 2.

    ``POST /api/sync/push/``

    Aplica mutaciones sobre entidades whitelistadas en ``registry.py`` verificando
    ``expected_fecha_actualizacion`` bajo bloqueo ``select_for_update()``. Ante
    divergencia retorna HTTP 409 ``CONFLICTO_VERSION`` con ``registro_servidor``.
    """

    permission_classes = [IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission]
    rbac_modulo = "ventas"
    rbac_accion = "EDITAR"
    modulo_activo = "ventas"

    @swagger_auto_schema(request_body=SyncPushInputSerializer)
    @idempotent("sync:push-ediciones")
    def post(self, request):
        if contiene_nul(request.data):
            return Response(
                {"error": "El payload contiene caracteres inválidos.", "codigo": "CARACTER_INVALIDO"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        empresas = get_empresas_visible(request.user)
        if not empresas.exists():
            return Response(
                {"error": "El usuario no tiene empresa asignada."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not isinstance(request.data, dict):
            return Response(
                {"error": "El cuerpo debe ser un objeto JSON."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tiene_selector_empresa = bool(
            request.headers.get("X-Empresa-ID")
            or request.query_params.get("id_empresa")
            or request.query_params.get("empresa")
            or request.query_params.get("empresa_id")
            or request.data.get("id_empresa")
            or request.data.get("empresa")
            or request.data.get("empresa_id")
        )
        if tiene_selector_empresa:
            empresa_activa = resolver_empresa_activa(request)
            empresas = empresas.filter(pk=empresa_activa.pk)

        try:
            if "mutaciones" in request.data:
                resultado = aplicar_lote_actualizaciones_optimistas(
                    empresas=empresas,
                    mutaciones=request.data.get("mutaciones"),
                )
            else:
                resultado = aplicar_actualizacion_optimista(
                    empresas=empresas,
                    entity=request.data.get("entity"),
                    record_id=request.data.get("id"),
                    expected_fecha_actualizacion=request.data.get("expected_fecha_actualizacion"),
                    cambios=request.data.get("cambios"),
                )
        except SyncConflictError as exc:
            cuerpo = {
                "error": str(exc),
                "codigo": exc.codigo,
                "entity": exc.entity,
                "id": exc.record_id,
                "registro_servidor": exc.registro_servidor,
            }
            if exc.index is not None:
                cuerpo["index"] = exc.index
            return Response(cuerpo, status=status.HTTP_409_CONFLICT)
        except SyncPushError as exc:
            http_status = (
                status.HTTP_404_NOT_FOUND if exc.codigo == "NO_ENCONTRADO" else status.HTTP_422_UNPROCESSABLE_ENTITY
            )
            extra = {"codigo": exc.codigo} if exc.codigo else None
            return domain_error_response(exc, status_code=http_status, extra=extra)

        return Response(resultado, status=status.HTTP_200_OK)
