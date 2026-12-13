"""Herramientas MCP de la micro-app Academia Omni 360 (Plan 12 · Ola E)."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

logger = logging.getLogger("omni.mcp.academia")

_SCOPE = "academia"


@contextmanager
def _ctx(capability_token: str, scope: str, *, empresa_id: str | None = None) -> Iterator[dict[str, Any]]:
    """Resuelve y valida token/scope/tenant abriendo ``rls_tenant_context``."""
    from apps.core.mcp_server import mcp_tenant_context  # noqa: PLC0415

    with mcp_tenant_context(capability_token, scope, empresa_id=empresa_id) as context:
        yield context


def _resolver_usuario_actor(ctx: dict[str, Any]) -> tuple[bool, Any]:
    """Si ``actor_id`` representa a un usuario humano (``user:<uuid>``), resuelve ``Usuarios`` (fail-closed)."""
    from apps.core.models import Usuarios  # noqa: PLC0415

    raw_actor = str(ctx.get("actor_id") or "").strip()
    if not raw_actor.startswith("user:"):
        return False, None
    raw_uid = raw_actor[5:].strip()
    try:
        actor_uuid = uuid.UUID(raw_uid)
    except (ValueError, TypeError):
        return True, None
    actor_user = Usuarios.objects.filter(pk=actor_uuid, is_active=True).first()
    return True, actor_user


def academia_mi_progreso(
    capability_token: str,
    empresa_id: str,
    usuario_id: str | None = None,
) -> dict[str, Any]:
    """Consulta el progreso de rutas y certificaciones de un usuario en Academia Omni 360 (scope: ``academia:read``)."""
    from apps.academia.models import ProgresoRutaAcademia  # noqa: PLC0415
    from apps.academia.services import tiene_permiso_gestion_academia  # noqa: PLC0415
    from apps.core.models import Empresa, Usuarios  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:read", empresa_id=empresa_id) as ctx:
        empresa = Empresa.objects.filter(pk=empresa_id).first()
        if empresa is None:
            return {"error": "Empresa no encontrada."}

        es_actor_usuario, actor_user = _resolver_usuario_actor(ctx)
        if es_actor_usuario:
            if actor_user is None:
                return {"error": "Actor de usuario inválido o inactivo para consultar Academia."}
            if not tiene_permiso_gestion_academia(actor_user, empresa):
                if usuario_id in (None, ""):
                    usuario_id = str(actor_user.pk)
                else:
                    try:
                        uid_solicitado = uuid.UUID(str(usuario_id).strip())
                    except (ValueError, TypeError):
                        return {"error": "usuario_id inválido."}
                    if uid_solicitado != actor_user.pk:
                        return {
                            "error": (
                                "Solo administradores o supervisores autorizados de Academia pueden consultar el "
                                "progreso de otros usuarios."
                            )
                        }

        qs = ProgresoRutaAcademia.objects.filter(id_empresa=empresa, activo=True).select_related("usuario")
        if usuario_id:
            try:
                uid = uuid.UUID(str(usuario_id).strip())
            except (ValueError, TypeError):
                return {"error": "usuario_id inválido."}
            if not Usuarios.objects.filter(pk=uid).exists():
                return {"error": "Usuario no encontrado."}
            qs = qs.filter(usuario_id=uid)

        items = [
            {
                "usuario_id": str(p.usuario_id),
                "username": p.usuario.username,
                "codigo_ruta": p.codigo_ruta,
                "porcentaje_avance": int(p.porcentaje_avance),
                "puntos_xp": int(p.puntos_xp),
                "certificado_emitido": bool(p.certificado_emitido),
                "codigo_certificado": p.codigo_certificado,
                "puntaje_mejor_examen": int(p.puntaje_mejor_examen),
            }
            for p in qs.order_by("-puntos_xp", "codigo_ruta")[:50]
        ]
        return {
            "empresa_id": str(empresa.pk),
            "total_registros": len(items),
            "progresos": items,
        }


def academia_resumen_equipo(
    capability_token: str,
    empresa_id: str,
) -> dict[str, Any]:
    """Obtiene KPIs de adopción, leaderboard XP y matriz de certificaciones del equipo (scope: ``academia:read``)."""
    from apps.academia.services import (  # noqa: PLC0415
        obtener_tablero_gerencial_equipo,
        tiene_permiso_gestion_academia,
    )
    from apps.core.models import Empresa  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:read", empresa_id=empresa_id) as ctx:
        empresa = Empresa.objects.filter(pk=empresa_id).first()
        if empresa is None:
            return {"error": "Empresa no encontrada."}
        es_actor_usuario, actor_user = _resolver_usuario_actor(ctx)
        if es_actor_usuario and (actor_user is None or not tiene_permiso_gestion_academia(actor_user, empresa)):
            return {
                "error": (
                    "Solo administradores o supervisores autorizados de Academia pueden consultar el tablero del "
                    "equipo."
                )
            }
        return obtener_tablero_gerencial_equipo(empresa)


MCP_TOOLS: list[dict[str, Any]] = [
    {"fn": academia_mi_progreso, "name": "academia_mi_progreso", "scope": f"{_SCOPE}:read"},
    {"fn": academia_resumen_equipo, "name": "academia_resumen_equipo", "scope": f"{_SCOPE}:read"},
]
