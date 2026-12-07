"""
Views for the Core module.

El CRUD de ``Empresa``, ``Usuarios``, ``Sucursal``, ``Departamento``,
``Roles`` y ``Permisos`` lo manejan los ViewSets registrados en el router
(ver ``viewsets.py`` y ``urls.py``), que aplican aislamiento de tenant vía
``get_empresas_visible``.

Históricamente este módulo contenía además ``*DetailView`` (RetrieveUpdate
DestroyAPIView con ``.objects.all()`` SIN filtro de tenant) y vistas
``placeholder_*`` mock. Eran endpoints paralelos sombreados por el router
pero registrados — bombas de retardo de IDOR cross-tenant (auditoría
CRIT-1..3 / M-API-1). Se eliminaron; aquí solo quedan endpoints de función
que no encajan en un ViewSet.
"""

import logging
from datetime import date
from decimal import Decimal

from django.db.models import DecimalField, F, Q, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import UsuarioRoles, Usuarios
from .serializers import I18nEstadoResponseSerializer, UsuarioRolesSerializer, UsuariosSerializer
from .viewsets import get_empresas_visible, validar_uuid_param

logger = logging.getLogger(__name__)


@api_view(["GET"])
@permission_classes([AllowAny])
def health_view(request):
    """
    Healthcheck liviano para orquestadores (Docker HEALTHCHECK, Railway, k8s).

    No toca la base de datos para que un fallo de BD no tumbe el liveness;
    para readiness con BD existe ``?db=1``. NEW-INFRA-5.
    """
    payload = {"status": "ok"}
    if request.query_params.get("db") == "1":
        from django.db import connection

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            payload["db"] = "ok"
        except Exception:  # noqa: BLE001 — readiness: reportar, no propagar
            payload["db"] = "error"
            return Response(payload, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    return Response(payload, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me_view(request):
    """Devuelve el usuario autenticado."""
    user = request.user
    try:
        usuario = Usuarios.objects.get(id=user.id)
    except Usuarios.DoesNotExist:
        return Response({"detail": "Usuario no encontrado."}, status=status.HTTP_404_NOT_FOUND)
    serializer = UsuariosSerializer(usuario)
    return Response(serializer.data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def usuario_roles_view(request):
    """
    Lista los roles asignados a usuarios visibles para el solicitante.

    H-SEC-7: restringe a usuarios de empresas visibles (``get_empresas_visible``)
    para no filtrar asignaciones de otros tenants.
    """
    empresas = get_empresas_visible(request.user)
    queryset = UsuarioRoles.objects.filter(id_usuario__empresas__in=empresas).distinct()
    id_usuario = request.GET.get("id_usuario")
    if id_usuario:
        queryset = queryset.filter(id_usuario__id=id_usuario)
    serializer = UsuarioRolesSerializer(queryset, many=True)
    return Response(serializer.data)


def _resolver_empresa_dashboard(request):
    empresas = get_empresas_visible(request.user)
    raw_id = request.query_params.get("id_empresa") or request.headers.get("X-Empresa-ID")
    if raw_id:
        uid = validar_uuid_param(str(raw_id), "id_empresa")
        empresa = empresas.filter(pk=uid).first()
        if empresa is None:
            raise PermissionDenied("No tiene acceso a la empresa solicitada.")
        return empresa
    return empresas.first()


def _q2(valor: Decimal | None) -> str:
    return str((valor or Decimal("0.00")).quantize(Decimal("0.01")))


def _calcular_metricas_empresa(empresa) -> dict:
    from apps.crm.models import Cliente
    from apps.cuentas_por_cobrar.models import CuentaPorCobrar
    from apps.cuentas_por_pagar.models import CuentaPorPagar
    from apps.finanzas.models import Caja, CuentaBancariaEmpresa
    from apps.gestion_aprobaciones.models import SolicitudAprobacion
    from apps.inventario.models import Producto, StockActual
    from apps.ventas.models import FacturaFiscal, Pedido

    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)
    if inicio_mes.month == 1:
        inicio_mes_ant = date(inicio_mes.year - 1, 12, 1)
    else:
        inicio_mes_ant = date(inicio_mes.year, inicio_mes.month - 1, 1)

    if empresa is None:
        return {
            "ventas_mes": Decimal("0.00"),
            "ventas_mes_anterior": Decimal("0.00"),
            "cxc_pendientes": Decimal("0.00"),
            "cxp_pendientes": Decimal("0.00"),
            "efectivo_disponible": Decimal("0.00"),
            "valor_inventario": Decimal("0.00"),
            "pedidos_abiertos": 0,
            "aprobaciones_pendientes": 0,
            "alertas_inventario": 0,
            "clientes_nuevos": 0,
            "usuarios_activos": 0,
            "total_productos": 0,
        }

    ventas_mes = (
        FacturaFiscal.objects.filter(
            id_empresa=empresa,
            fecha_emision__gte=inicio_mes,
        )
        .exclude(estado__in=["BORRADOR", "ANULADA"])
        .aggregate(total=Coalesce(Sum("monto_total"), Decimal("0.00")))["total"]
    )

    ventas_mes_anterior = (
        FacturaFiscal.objects.filter(
            id_empresa=empresa,
            fecha_emision__gte=inicio_mes_ant,
            fecha_emision__lt=inicio_mes,
        )
        .exclude(estado__in=["BORRADOR", "ANULADA"])
        .aggregate(total=Coalesce(Sum("monto_total"), Decimal("0.00")))["total"]
    )

    cxc_pendientes = CuentaPorCobrar.objects.filter(
        empresa=empresa,
        estado__in=["pendiente", "vencida", "parcial"],
    ).aggregate(total=Coalesce(Sum("monto"), Decimal("0.00")))["total"]

    cxp_pendientes = CuentaPorPagar.objects.filter(
        id_empresa=empresa,
        activo=True,
        estado__in=["PENDIENTE", "VENCIDA", "PARCIAL"],
    ).aggregate(total=Coalesce(Sum("monto_pendiente"), Decimal("0.00")))["total"]

    saldo_cajas = Caja.objects.filter(
        empresa=empresa,
        activa=True,
    ).aggregate(total=Coalesce(Sum("saldo_actual"), Decimal("0.00")))["total"]

    saldo_bancos = CuentaBancariaEmpresa.objects.filter(
        id_empresa=empresa,
        activo=True,
    ).aggregate(total=Coalesce(Sum("saldo_actual"), Decimal("0.00")))["total"]

    valor_inventario = StockActual.objects.filter(
        id_empresa=empresa,
        cantidad_disponible__gt=Decimal("0"),
    ).aggregate(
        total=Coalesce(
            Sum(
                F("cantidad_disponible") * F("id_producto__costo_promedio"),
                output_field=DecimalField(max_digits=22, decimal_places=2),
            ),
            Decimal("0.00"),
        )
    )["total"]

    alertas_inventario = (
        StockActual.objects.filter(id_empresa=empresa)
        .filter(
            Q(id_producto__punto_reorden__isnull=False, cantidad_disponible__lte=F("id_producto__punto_reorden"))
            | Q(cantidad_minima__gt=Decimal("0"), cantidad_disponible__lte=F("cantidad_minima"))
        )
        .count()
    )

    pedidos_abiertos = Pedido.objects.filter(
        id_empresa=empresa,
        activo=True,
        estado__in=["PENDIENTE", "ENVIADO", "APROBADO"],
    ).count()

    aprobaciones_pendientes = SolicitudAprobacion.objects.filter(
        id_tipo_aprobacion__id_empresa=empresa,
        estado_solicitud="PENDIENTE",
    ).count()

    clientes_nuevos = Cliente.objects.filter(
        id_empresa=empresa,
        activo=True,
        fecha_creacion__date__gte=inicio_mes,
    ).count()

    usuarios_activos = (
        Usuarios.objects.filter(
            empresas=empresa,
            is_active=True,
        )
        .distinct()
        .count()
    )

    total_productos = Producto.objects.filter(
        id_empresa=empresa,
        activo=True,
    ).count()

    return {
        "ventas_mes": ventas_mes,
        "ventas_mes_anterior": ventas_mes_anterior,
        "cxc_pendientes": cxc_pendientes,
        "cxp_pendientes": cxp_pendientes,
        "efectivo_disponible": saldo_cajas + saldo_bancos,
        "valor_inventario": valor_inventario,
        "pedidos_abiertos": pedidos_abiertos,
        "aprobaciones_pendientes": aprobaciones_pendientes,
        "alertas_inventario": alertas_inventario,
        "clientes_nuevos": clientes_nuevos,
        "usuarios_activos": usuarios_activos,
        "total_productos": total_productos,
    }


def _variacion_pct(actual: Decimal, anterior: Decimal) -> tuple[str, str]:
    if anterior == Decimal("0"):
        if actual > Decimal("0"):
            return "+100.0%", "positive"
        return "0.0%", "neutral"
    pct = ((actual - anterior) / anterior * Decimal("100")).quantize(Decimal("0.1"))
    if pct > Decimal("0"):
        return f"+{pct}%", "positive"
    if pct < Decimal("0"):
        return f"{pct}%", "negative"
    return "0.0%", "neutral"


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard_kpis_view(request):
    """Dashboard KPIs endpoint (agregados reales acotados al tenant activo)."""
    empresa = _resolver_empresa_dashboard(request)
    m = _calcular_metricas_empresa(empresa)
    rev_change, rev_type = _variacion_pct(m["ventas_mes"], m["ventas_mes_anterior"])
    kpis = {
        "totalRevenue": _q2(m["ventas_mes"]),
        "revenueChange": rev_change,
        "revenueChangeType": rev_type,
        "openOrders": m["pedidos_abiertos"],
        "ordersChange": str(m["pedidos_abiertos"]),
        "ordersChangeType": "neutral",
        "inventoryValue": _q2(m["valor_inventario"]),
        "inventoryChange": str(m["alertas_inventario"]),
        "inventoryChangeType": "negative" if m["alertas_inventario"] > 0 else "positive",
        "pendingApprovals": m["aprobaciones_pendientes"],
        "approvalsChange": str(m["aprobaciones_pendientes"]),
        "approvalsChangeType": "negative" if m["aprobaciones_pendientes"] > 0 else "neutral",
        "ventas_periodo": _q2(m["ventas_mes"]),
        "cxc_pendientes": _q2(m["cxc_pendientes"]),
        "cxp_pendientes": _q2(m["cxp_pendientes"]),
        "alertas_inventario": m["alertas_inventario"],
        "efectivo_disponible": _q2(m["efectivo_disponible"]),
    }
    return Response(kpis, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard_stats_view(request):
    """Dashboard statistics endpoint (métricas reales acotadas al tenant activo)."""
    empresa = _resolver_empresa_dashboard(request)
    m = _calcular_metricas_empresa(empresa)
    stats = {
        "sales_this_month": _q2(m["ventas_mes"]),
        "sales_last_month": _q2(m["ventas_mes_anterior"]),
        "new_customers": m["clientes_nuevos"],
        "active_users": m["usuarios_activos"],
        "total_products": m["total_productos"],
        "low_stock_items": m["alertas_inventario"],
        "cxc_pendientes": _q2(m["cxc_pendientes"]),
        "cxp_pendientes": _q2(m["cxp_pendientes"]),
        "efectivo_disponible": _q2(m["efectivo_disponible"]),
    }
    return Response(stats, status=status.HTTP_200_OK)


@swagger_auto_schema(
    method="get",
    operation_summary="Estado del idioma activo (ES/EN) y etiquetas localizadas",
    responses={200: I18nEstadoResponseSerializer},
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def i18n_estado_view(request):
    """GET /api/core/i18n/estado/ — Estado del idioma activo y etiquetas localizadas."""
    from .i18n import SUPPORTED_LANGUAGES, idioma_activo, msg_i18n

    lang = idioma_activo()
    return Response(
        {
            "idioma": lang,
            "idiomas_soportados": list(SUPPORTED_LANGUAGES),
            "saludo": msg_i18n("Idioma español activo.", "English language active.", idioma=lang),
            "etiquetas": {
                "guardar": msg_i18n("Guardar", "Save", idioma=lang),
                "cancelar": msg_i18n("Cancelar", "Cancel", idioma=lang),
                "empresa": msg_i18n("Empresa", "Company", idioma=lang),
                "cerrar_sesion": msg_i18n("Cerrar sesión", "Log out", idioma=lang),
            },
        },
        status=status.HTTP_200_OK,
    )
