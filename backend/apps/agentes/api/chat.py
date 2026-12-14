"""
Asistente conversacional general del ERP con streaming SSE y descubrimiento
dinámico de herramientas MCP filtradas por módulos activos y RBAC del tenant
(Plan 11 Ola 6 · ADR-017).

POST /api/agentes/chat/  →  recibe {messages:[{role, content}]} y devuelve SSE.
"""

import json
import logging
from datetime import date
from decimal import Decimal

from django.http import StreamingHttpResponse
from django.utils import translation
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core import llm_gateway
from apps.core.permissions import HasActiveModulePermission, HasGranularAccess

logger = logging.getLogger(__name__)

# El modelo del chat lo resuelve el gateway (BYO-Key del tenant o env LLM_MODEL_CHAT).
MAX_TOKENS = 2048
MAX_HISTORY = 20
MAX_TOOL_ROUNDS = 5


# ── Serialización segura ──────────────────────────────────────────────────────


def _jsonable(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return obj


# ── Contexto de empresa de trabajo (SEC-1) ───────────────────────────────────


def _nombre_empresa(empresa) -> str:
    if empresa is None:
        return "—"
    return getattr(empresa, "nombre_legal", None) or getattr(empresa, "nombre_comercial", None) or str(empresa)


class _ChatCtx:
    """Contexto mutable de la conversación: usuario, empresa de trabajo y empresas visibles."""

    def __init__(self, user, empresa, visibles):
        self.user = user
        self.empresa = empresa
        self.visibles = list(visibles)


# ── Herramientas base de contexto multi-empresa + helpers legacy ──────────────


def _tool_tasa_bcv_hoy(ctx, **_):
    from django.db.models import F, Q

    from apps.finanzas.models import TasaCambio

    emp_q = Q(id_empresa__isnull=True)
    if getattr(ctx, "empresa", None) is not None:
        emp_q |= Q(id_empresa=ctx.empresa)

    t = (
        TasaCambio.objects.filter(
            emp_q,
            fecha_tasa=date.today(),
            tipo_tasa="OFICIAL_BCV",
            id_moneda_origen__codigo_iso="USD",
            id_moneda_destino__codigo_iso="VES",
        )
        .order_by(F("id_empresa_id").desc(nulls_last=True), "-fecha_creacion")
        .first()
    )
    if not t:
        return {"resultado": "No hay tasa BCV (USD→VES) registrada para hoy."}
    return {"fecha": str(t.fecha_tasa), "valor_ves_por_usd": str(t.valor_tasa)}


def _tool_aging_cartera(ctx, **_):
    from apps.cuentas_por_cobrar.services_aging import calcular_aging
    from apps.cuentas_por_cobrar.services_cartera_provider import get_cartera_provider

    provider = get_cartera_provider(ctx.empresa)
    resumen = calcular_aging(provider.get_partidas())
    return _jsonable(resumen)


def _tool_buscar_cliente(ctx, termino="", **_):
    from django.db.models import Q

    from apps.crm.models import Cliente

    if not termino:
        return {"error": "Falta el término de búsqueda."}
    qs = Cliente.objects.filter(id_empresa=ctx.empresa, activo=True).filter(
        Q(razon_social__icontains=termino) | Q(nombre_comercial__icontains=termino) | Q(rif__icontains=termino)
    )[:15]
    clientes = [
        {
            "id_cliente": str(c.id_cliente),
            "razon_social": c.razon_social,
            "nombre_comercial": getattr(c, "nombre_comercial", "") or "",
            "rif": getattr(c, "rif", "") or "",
        }
        for c in qs
    ]
    return {"clientes": clientes, "total": len(clientes)}


def _tool_saldo_cliente(ctx, cliente_id="", **_):
    from apps.cuentas_por_cobrar.services_cartera_provider import get_cartera_provider

    if not cliente_id:
        return {"error": "Falta cliente_id (usa buscar_cliente para obtenerlo)."}
    provider = get_cartera_provider(ctx.empresa)
    partidas = [p for p in provider.get_partidas() if str(p.cliente_id) == str(cliente_id)]
    if not partidas:
        return {"resultado": "El cliente no tiene saldo pendiente."}
    total = sum((p.monto_pendiente for p in partidas), Decimal("0"))
    return {
        "cliente": getattr(partidas[0], "cliente_nombre", ""),
        "total_pendiente": str(total),
        "dias_max_vencido": max(p.dias_vencida for p in partidas),
        "facturas_pendientes": len(partidas),
    }


def _tool_listar_empresas(ctx, **_):
    """Empresas sobre las que el usuario puede trabajar + la empresa actual."""
    return {
        "empresa_actual": (
            {"id": str(ctx.empresa.id_empresa), "nombre": _nombre_empresa(ctx.empresa)} if ctx.empresa else None
        ),
        "empresas_disponibles": [{"id": str(e.id_empresa), "nombre": _nombre_empresa(e)} for e in ctx.visibles],
    }


def _tool_usar_empresa(ctx, empresa="", **_):
    """Cambia la empresa de trabajo — SOLO entre las que el usuario tiene permiso."""
    termino = str(empresa).strip()
    if not termino:
        return {"error": "Indica el id o el nombre de la empresa."}
    for e in ctx.visibles:
        if str(e.id_empresa) == termino or termino.lower() in _nombre_empresa(e).lower():
            ctx.empresa = e
            return {
                "ok": True,
                "empresa_actual": {"id": str(e.id_empresa), "nombre": _nombre_empresa(e)},
            }
    return {
        "error": "No tienes permiso sobre esa empresa, o no se encontró por ese nombre/id.",
        "empresas_disponibles": [_nombre_empresa(e) for e in ctx.visibles],
    }


_TOOL_DISPATCH = {
    "tasa_bcv_hoy": _tool_tasa_bcv_hoy,
    "aging_cartera": _tool_aging_cartera,
    "buscar_cliente": _tool_buscar_cliente,
    "saldo_cliente": _tool_saldo_cliente,
    "listar_empresas": _tool_listar_empresas,
    "usar_empresa": _tool_usar_empresa,
}

_TOOL_MODULES = {
    "tasa_bcv_hoy": "finanzas",
    "aging_cartera": "cobranza",
    "buscar_cliente": "crm",
    "saldo_cliente": "cobranza",
    "listar_empresas": "core",
    "usar_empresa": "core",
}

_TOOL_RBAC_SCOPES = {
    "tasa_bcv_hoy": "finanzas:read",
    "aging_cartera": "ventas:read",
    "buscar_cliente": "crm:read",
    "saldo_cliente": "ventas:read",
}

_LEGACY_CHAT_TOOLS = [
    {
        "name": "tasa_bcv_hoy",
        "description": "Devuelve la tasa de cambio oficial de hoy.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "aging_cartera",
        "description": "Resumen de antigüedad de cartera de cuentas por cobrar (CxC) de la empresa.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "buscar_cliente",
        "description": "Busca clientes de la empresa por nombre, razón social o identificador fiscal.",
        "input_schema": {
            "type": "object",
            "properties": {"termino": {"type": "string", "description": "Texto a buscar."}},
            "required": ["termino"],
        },
    },
    {
        "name": "saldo_cliente",
        "description": "Saldo pendiente y días de mora de un cliente específico.",
        "input_schema": {
            "type": "object",
            "properties": {"cliente_id": {"type": "string"}},
            "required": ["cliente_id"],
        },
    },
]

_CHAT_CORE_TOOLS = [
    {
        "name": "listar_empresas",
        "description": "Lista las empresas sobre las que el usuario tiene permiso para trabajar y cuál es la empresa actual.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "usar_empresa",
        "description": (
            "Cambia la empresa de trabajo del asistente a otra sobre las que el usuario TENGA permiso "
            "(por id o nombre)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"empresa": {"type": "string", "description": "Id o nombre de la empresa destino."}},
            "required": ["empresa"],
        },
    },
]


def _tools_para_empresa(empresa, user=None) -> list[dict]:
    """Descubre dinámicamente tools MCP habilitadas por módulos activos + RBAC del tenant."""
    from apps.core.mcp_server import (  # noqa: PLC0415
        _usuario_puede_ejecutar_scope,
        descubrir_tools_para_usuario_empresa,
    )
    from apps.core.permissions import empresa_tiene_modulo_activo  # noqa: PLC0415

    if empresa is None:
        return list(_CHAT_CORE_TOOLS)

    vistas = {t["name"] for t in _CHAT_CORE_TOOLS}
    tools: list[dict] = list(_CHAT_CORE_TOOLS)

    for legacy in _LEGACY_CHAT_TOOLS:
        nombre = legacy["name"]
        modulo = _TOOL_MODULES.get(nombre, "core")
        if modulo != "core" and not empresa_tiene_modulo_activo(empresa, modulo):
            continue
        if user is not None and modulo != "core":
            scope_rbac = _TOOL_RBAC_SCOPES.get(nombre, f"{modulo}:read")
            if not _usuario_puede_ejecutar_scope(user, empresa, scope_rbac):
                continue
        if nombre not in vistas:
            vistas.add(nombre)
            tools.append(legacy)

    descubiertas = descubrir_tools_para_usuario_empresa(
        empresa,
        user=user,
        solo_lectura=True,
    )
    for item in descubiertas:
        nombre = item["name"]
        if nombre in vistas:
            continue
        vistas.add(nombre)
        tools.append(
            {
                "name": nombre,
                "description": item.get("description") or nombre,
                "input_schema": item.get("input_schema") or {"type": "object", "properties": {}},
            }
        )
    return tools


def _dispatch_tool(name, tool_input, ctx):
    from apps.core.mcp_server import (  # noqa: PLC0415
        _usuario_puede_ejecutar_scope,
        descubrir_tools_para_usuario_empresa,
        ejecutar_tool_mcp_interna,
    )
    from apps.core.permissions import empresa_tiene_modulo_activo  # noqa: PLC0415

    fn = _TOOL_DISPATCH.get(name)
    if fn is not None:
        modulo = _TOOL_MODULES.get(name, "core")
        if modulo != "core" and not empresa_tiene_modulo_activo(ctx.empresa, modulo):
            return {"error": f"El módulo '{modulo}' no está activado para la empresa actual."}
        if modulo != "core":
            scope_rbac = _TOOL_RBAC_SCOPES.get(name, f"{modulo}:read")
            if not _usuario_puede_ejecutar_scope(ctx.user, ctx.empresa, scope_rbac):
                return {"error": f"No tienes permiso RBAC para consultar '{modulo}'."}
        try:
            return fn(ctx, **(tool_input or {}))
        except Exception as e:  # noqa: BLE001 - se reporta al modelo, no debe tumbar el stream
            logger.warning("Tool %s falló: %s", name, e)
            return {"error": f"No se pudo ejecutar {name}."}

    # Descubrimiento dinámico MCP (filtrado por módulos activos + RBAC de ctx.user)
    if ctx.empresa is None:
        return {"error": f"Herramienta desconocida: {name}"}

    habilitadas = {
        t["name"]
        for t in descubrir_tools_para_usuario_empresa(
            ctx.empresa,
            user=ctx.user,
            solo_lectura=True,
        )
    }
    if name not in habilitadas:
        return {"error": f"Herramienta desconocida: {name}"}

    return ejecutar_tool_mcp_interna(
        name,
        tool_input or {},
        empresa=ctx.empresa,
        user=ctx.user,
        solo_lectura=True,
    )


# ── Prompt localizado y validación ────────────────────────────────────────────


def _build_system_prompt(user, empresa, *, tools_disponibles: list[dict] | None = None) -> str:
    from apps.localizacion.services import get_localizacion, resumen_localizacion  # noqa: PLC0415

    empresa_nombre = _nombre_empresa(empresa) if empresa else "la empresa actual"
    nombre = (user.get_full_name() or user.username).strip()

    idioma_activo = (translation.get_language() or "es").split("-", 1)[0].lower()
    en_ingles = idioma_activo == "en"

    if empresa is not None:
        loc_res = resumen_localizacion(empresa)
        loc_puertos = get_localizacion(empresa)
        pais = loc_res.get("pais_normalizado") or "GENERIC"
        etiqueta_fiscal = loc_res.get("etiqueta_fiscal") or loc_puertos["ValidadorFiscal"].etiqueta()
        moneda_base_obj = getattr(empresa, "id_moneda_base", None)
        moneda_iso = getattr(moneda_base_obj, "codigo_iso", None) or "USD"
        modulos_activos = getattr(empresa, "modulos_activos", None) or []
    else:
        pais = "GENERIC"
        etiqueta_fiscal = "ID Fiscal"
        moneda_iso = "USD"
        modulos_activos = []

    modulos_txt = ", ".join(str(m) for m in modulos_activos) if modulos_activos else "todos los módulos estándar"
    num_tools = len(tools_disponibles) if tools_disponibles is not None else 0

    if en_ingles:
        contexto_fiscal = (
            f"Country localization: {pais} | Base currency: {moneda_iso} | Tax ID label: {etiqueta_fiscal}."
        )
        return (
            "You are Omni, the integrated AI assistant of Omni ERP. "
            f"You are assisting {nombre}.\n\n"
            f"Current working company: «{empresa_nombre}». If the user asks to switch companies, "
            "use `usar_empresa` (only works for companies the user has access to); use `listar_empresas` "
            "to inspect available companies.\n\n"
            f"Active modules: {modulos_txt}. Discovered MCP read tools: {num_tools}.\n"
            f"{contexto_fiscal}\n\n"
            "Rules: Always reply concisely in English using Markdown when helpful. "
            "Consult real system data via your tools whenever appropriate and never fabricate numbers."
        )

    contexto_local = (
        f"Localización país: {pais} | Moneda base: {moneda_iso} | Identificador fiscal: {etiqueta_fiscal}."
    )
    if pais == "VE":
        contexto_local += " Contexto adicional VE: bolívares (VES), dólares (USD), tasa BCV, IVA e IGTF."

    return (
        "Eres Omni, el asistente de IA integrado en Omni ERP, un sistema de gestión "
        f"empresarial multi-país y multi-empresa. Ayudas a {nombre}.\n\n"
        f"Trabajas actualmente sobre la empresa «{empresa_nombre}». Si el usuario te pide "
        "trabajar sobre otra empresa, usa la herramienta usar_empresa (solo funciona si el "
        "usuario tiene permiso sobre ella); usa listar_empresas para ver sus opciones.\n\n"
        f"Módulos activos del tenant: {modulos_txt}. Herramientas MCP descubiertas: {num_tools}.\n"
        f"{contexto_local}\n\n"
        "Puedes responder dudas sobre el uso del ERP y, cuando sea útil, consultar datos "
        "REALES del sistema con las herramientas MCP habilitadas para el usuario y la empresa.\n\n"
        "Estilo: responde SIEMPRE en español, claro y conciso. Usa Markdown (listas, negritas, "
        "tablas) cuando ayude. No inventes datos: si una herramienta no devuelve algo, dilo."
    )


def _sanitize_messages(raw) -> list:
    if not isinstance(raw, list):
        return []
    mensajes = []
    for m in raw[-MAX_HISTORY:]:
        if not isinstance(m, dict):
            continue
        role = m.get("role")
        content = m.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            mensajes.append({"role": role, "content": content.strip()})
    while mensajes and mensajes[0]["role"] != "user":
        mensajes.pop(0)
    return mensajes


class AsistenteChatView(APIView):
    """Asistente conversacional general con streaming SSE + tool-calling dinámico."""

    permission_classes = [IsAuthenticated, HasGranularAccess, HasActiveModulePermission]
    rbac_modulo = "core"
    modulo_requerido = "agentes"
    modulo_activo = "agentes"

    def post(self, request):
        from contextlib import nullcontext

        from apps.core import rls
        from apps.core.viewsets import get_empresas_visible

        if not isinstance(request.data, dict):
            return Response({"error": "El cuerpo de la petición debe ser un objeto JSON."}, status=400)

        mensajes = _sanitize_messages(request.data.get("messages"))
        if not mensajes:
            return Response({"error": "Se requiere al menos un mensaje del usuario."}, status=400)

        user = request.user

        visibles = list(get_empresas_visible(user))
        empresa_id = (
            request.data.get("empresa_id")
            or request.data.get("id_empresa")
            or request.data.get("empresa")
            or request.headers.get("X-Empresa-ID")
        )
        if empresa_id:
            empresa = next((e for e in visibles if str(e.id_empresa) == str(empresa_id).strip()), None)
            if empresa is None:
                return Response(
                    {"error": "No tienes permiso para trabajar sobre esa empresa."},
                    status=403,
                )
        else:
            empresa = visibles[0] if visibles else None

        ctx = _ChatCtx(user, empresa, visibles)
        gateway = llm_gateway.get_gateway(empresa=empresa)
        tools_iniciales = _tools_para_empresa(ctx.empresa, user=ctx.user)
        system_prompt = _build_system_prompt(user, empresa, tools_disponibles=tools_iniciales)

        def sse(payload: dict) -> str:
            return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

        def event_stream():
            rls_cm = (
                rls.rls_tenant_context([ctx.empresa.pk])
                if ctx.empresa is not None
                else (rls.rls_bypass() if getattr(ctx.user, "es_superusuario_omni", False) else nullcontext())
            )
            with rls_cm:
                if not gateway.disponible(empresa=ctx.empresa, uso=llm_gateway.USO_CHAT):
                    yield sse(
                        {
                            "text": "⚠️ El asistente IA no está configurado en este entorno "
                            "(configura un proveedor LLM o su API key). Aun así puedo orientarte: "
                            "usa el menú lateral para navegar entre los módulos del ERP.",
                        }
                    )
                    yield "data: [DONE]\n\n"
                    return

                try:
                    conversation = list(mensajes)

                    for _ in range(MAX_TOOL_ROUNDS):
                        tools_ronda = _tools_para_empresa(ctx.empresa, user=ctx.user)
                        with gateway.stream(
                            messages=conversation,
                            system=system_prompt,
                            tools=tools_ronda,
                            max_tokens=MAX_TOKENS,
                            uso=llm_gateway.USO_CHAT,
                            empresa=ctx.empresa,
                        ) as stream:
                            for text in stream.text_stream:
                                yield sse({"text": text})
                            final = stream.get_final_message()

                        if final.stop_reason != "tool_use":
                            break

                        conversation.append({"role": "assistant", "content": final.content})
                        tool_results = []
                        for block in final.content:
                            if getattr(block, "type", None) == "tool_use":
                                result = _dispatch_tool(block.name, block.input, ctx)
                                tool_results.append(
                                    {
                                        "type": "tool_result",
                                        "tool_use_id": block.id,
                                        "content": json.dumps(_jsonable(result), ensure_ascii=False),
                                    }
                                )
                        conversation.append({"role": "user", "content": tool_results})

                    yield "data: [DONE]\n\n"
                except Exception:  # pragma: no cover
                    logger.exception("Error en asistente de chat")
                    yield sse({"error": "Ocurrió un error procesando tu solicitud."})

        response = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"
        return response
