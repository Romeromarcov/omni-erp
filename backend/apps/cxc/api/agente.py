"""
Endpoint de streaming para el Agente IA de Cobranza.
Usa Server-Sent Events (SSE) via StreamingHttpResponse y delega en
``CobranzaEstrategaAgent`` (``apps.agentes.cobranza``).
Rate limit: 10 llamadas/hora por tenant.
"""

import json
import logging
import uuid
from datetime import date

from django.core.cache import cache
from django.db.models import Q
from django.http import StreamingHttpResponse
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.agentes.cobranza import CobranzaEstrategaAgent, SugerenciaCobranza
from apps.core.permissions import HasActiveModulePermission, HasGranularAccess, IsMfaEnrolledIfRequired
from apps.core.viewsets import resolver_empresa_activa

logger = logging.getLogger(__name__)

RATE_LIMIT_MAX = 10  # llamadas por hora
RATE_LIMIT_WINDOW = 3600  # 1 hora en segundos


def _check_rate_limit(empresa_id: str) -> bool:
    """Retorna True si está dentro del límite, False si lo superó."""
    cache_key = f"cxc:agente:ratelimit:{empresa_id}"
    count = cache.get(cache_key, 0)
    if count >= RATE_LIMIT_MAX:
        return False
    cache.set(cache_key, count + 1, timeout=RATE_LIMIT_WINDOW)
    return True


def _formatear_sugerencia(s: SugerenciaCobranza) -> str:
    return (
        f"[{s.prioridad.upper()}] {s.cliente_nombre} — ${s.monto:,.2f} "
        f"({s.dias_vencida} días vencido) | Canal: {s.canal}\n"
        f"Estrategia: {s.razonamiento}\n"
        f"Mensaje sugerido: {s.mensaje_whatsapp}\n\n"
    )


def _sugerencias_cliente(
    agente: CobranzaEstrategaAgent, empresa, cliente_id: str, instrucciones: str
) -> list[SugerenciaCobranza]:
    from apps.cuentas_por_cobrar.models import CuentaPorCobrar

    filtro = Q(cliente_externo_id=cliente_id)
    try:
        uuid.UUID(str(cliente_id))
        filtro |= Q(cliente_id=cliente_id)
    except (ValueError, TypeError, AttributeError):
        pass

    hoy = date.today()
    cxc_qs = (
        CuentaPorCobrar.objects.filter(
            filtro,
            empresa=empresa,
            estado__in=("vencida", "pendiente", "parcial"),
        )
        .select_related("cliente")
        .order_by("fecha_vencimiento")
    )
    sugerencias: list[SugerenciaCobranza] = []
    for cxc in cxc_qs:
        dias = max(0, (hoy - cxc.fecha_vencimiento).days)
        s = agente.sugerir(
            cxc_id=str(cxc.pk),
            cliente_nombre=cxc.cliente_display,
            monto=cxc.monto,
            dias_vencida=dias,
            persistir=False,
        )
        if instrucciones:
            s.razonamiento = f"{s.razonamiento} (Nota: {instrucciones})"
        sugerencias.append(s)
    return sugerencias


class CobranzaAgenteView(APIView):
    permission_classes = [IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission]
    rbac_modulo = "ventas"
    rbac_accion = "VER"
    modulo_activo = "cobranza"

    def post(self, request):
        empresa = resolver_empresa_activa(request)
        if empresa is None:
            return Response({"error": "Sin empresa asignada."}, status=status.HTTP_403_FORBIDDEN)
        empresa_id = str(empresa.pk)

        if not _check_rate_limit(empresa_id):
            return Response(
                {"error": f"Límite de {RATE_LIMIT_MAX} llamadas/hora al agente superado."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        accion = request.data.get("accion", "analizar_cartera")
        cliente_id = request.data.get("cliente_id")
        instrucciones = request.data.get("instrucciones", "")
        try:
            top_n = max(1, min(int(request.data.get("top_n", 10)), 100))
        except (TypeError, ValueError):
            top_n = 10

        agente = CobranzaEstrategaAgent(empresa=empresa)

        def generate_sse():
            """Genera eventos SSE desde CobranzaEstrategaAgent."""
            try:
                if accion == "gestionar_cliente" and cliente_id:
                    sugerencias = _sugerencias_cliente(agente, empresa, str(cliente_id), str(instrucciones or ""))
                    if not sugerencias:
                        yield f"data: {json.dumps({'text': f'Sin cuentas pendientes para el cliente {cliente_id}.'})}\n\n"
                    else:
                        for s in sugerencias:
                            yield f"data: {json.dumps({'text': _formatear_sugerencia(s)})}\n\n"
                else:
                    sugerencias = agente.analizar(persistir=False)[:top_n]
                    if not sugerencias:
                        yield f"data: {json.dumps({'text': 'No hay cuentas por cobrar vencidas para analizar.'})}\n\n"
                    else:
                        for s in sugerencias:
                            yield f"data: {json.dumps({'text': _formatear_sugerencia(s)})}\n\n"
                yield "data: [DONE]\n\n"
            except Exception:
                # SEC-M4 (R-CODE-8): no filtrar el detalle interno al cliente.
                logger.exception("SSE streaming error")
                yield f"data: {json.dumps({'error': 'Error interno del agente de cobranza.'})}\n\n"

        response = StreamingHttpResponse(
            generate_sse(),
            content_type="text/event-stream",
        )
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"
        return response
