"""Herramientas MCP de la micro-app Flota Patrimonial (Plan 10 · PR-10.11)."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
from typing import Any

from apps.core.exceptions import sanitize_mcp_error

logger = logging.getLogger("omni.mcp.flota")

_SCOPE = "flota"


@contextmanager
def _ctx(capability_token: str, scope: str, *, empresa_id: str | None = None) -> Iterator[dict[str, Any]]:
    """Resuelve y valida token/scope/tenant abriendo ``rls_tenant_context``."""
    from apps.core.mcp_server import mcp_tenant_context  # noqa: PLC0415

    with mcp_tenant_context(capability_token, scope, empresa_id=empresa_id) as context:
        yield context


def flota_get_unidades(
    capability_token: str,
    empresa_id: str,
    estado: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Lista las unidades de flota patrimonial de una empresa (scope: ``flota:read``)."""
    from apps.flota.models import UnidadFlota  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:read", empresa_id=empresa_id):
        qs = UnidadFlota.objects.filter(id_empresa_id=empresa_id, activo=True).order_by("codigo", "placa")
        if estado:
            qs = qs.filter(estado=str(estado).strip().upper())
        limit = max(1, min(int(limit or 50), 200))
        return [
            {
                "id_unidad": str(u.id_unidad),
                "codigo": u.codigo,
                "placa": u.placa,
                "marca": u.marca,
                "modelo": u.modelo,
                "tipo_unidad": u.tipo_unidad,
                "estado": u.estado,
                "odometro_actual_km": str(u.odometro_actual_km),
                "conductor_asignado": u.conductor_asignado_nombre,
                "id_vehiculo_tms": str(u.id_vehiculo_tms_id) if u.id_vehiculo_tms_id else None,
            }
            for u in qs[:limit]
        ]


def flota_get_tco_resumen(
    capability_token: str,
    empresa_id: str,
) -> dict[str, Any]:
    """Obtiene el resumen TCO de la flota patrimonial de una empresa (scope: ``flota:read``)."""
    from apps.core.models import Empresa  # noqa: PLC0415
    from apps.flota.services import resumen_tco_flota  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:read", empresa_id=empresa_id):
        empresa = Empresa.objects.filter(pk=empresa_id).first()
        if empresa is None:
            return {"error": "Empresa no encontrada."}
        return resumen_tco_flota(empresa)


def flota_get_alertas(
    capability_token: str,
    empresa_id: str,
) -> dict[str, Any]:
    """Lista alertas activas de documentos vencidos/por vencer, combustible anómalo y km de servicio (``flota:read``)."""
    from apps.flota.models import CargaCombustible, DocumentoVehiculo, UnidadFlota  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:read", empresa_id=empresa_id):
        docs = (
            DocumentoVehiculo.objects.filter(
                id_empresa_id=empresa_id,
                activo=True,
                estado__in=("VENCIDO", "POR_VENCER"),
            )
            .select_related("id_unidad")
            .order_by("fecha_vencimiento")[:50]
        )
        cargas = (
            CargaCombustible.objects.filter(id_empresa_id=empresa_id, activo=True, alerta_consumo=True)
            .select_related("id_unidad")
            .order_by("-fecha_carga")[:30]
        )
        unidades_km = [
            {
                "id_unidad": str(u.id_unidad),
                "placa": u.placa,
                "odometro_actual_km": str(u.odometro_actual_km),
                "proximo_mantenimiento_km": str(u.proximo_mantenimiento_km),
            }
            for u in UnidadFlota.objects.filter(
                id_empresa_id=empresa_id,
                activo=True,
                proximo_mantenimiento_km__isnull=False,
            )
            if u.proximo_mantenimiento_km is not None and u.odometro_actual_km >= u.proximo_mantenimiento_km
        ]
        return {
            "documentos": [
                {
                    "id_documento": str(d.id_documento),
                    "placa": d.id_unidad.placa,
                    "tipo_documento": d.tipo_documento,
                    "estado": d.estado,
                    "fecha_vencimiento": d.fecha_vencimiento.isoformat(),
                }
                for d in docs
            ],
            "combustible": [
                {
                    "id_carga": str(c.id_carga),
                    "placa": c.id_unidad.placa,
                    "fecha_carga": c.fecha_carga.isoformat(),
                    "rendimiento_kml": str(c.rendimiento_kml) if c.rendimiento_kml is not None else None,
                    "motivo_alerta": c.motivo_alerta,
                }
                for c in cargas
            ],
            "mantenimiento_km": unidades_km,
        }


def flota_registrar_odometro(
    capability_token: str,
    empresa_id: str,
    id_unidad: str,
    odometro_km: str,
    observaciones: str = "",
) -> dict[str, Any]:
    """Registra una lectura monótona de odómetro en una unidad de flota (scope: ``flota:write``)."""
    from apps.flota.models import UnidadFlota  # noqa: PLC0415
    from apps.flota.services import FlotaError, registrar_lectura_odometro  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:write", empresa_id=empresa_id):
        try:
            uid = uuid.UUID(str(id_unidad).strip())
            odo = Decimal(str(odometro_km))
        except (ValueError, TypeError, InvalidOperation):
            return {"ok": False, "error": "Parámetros id_unidad o odometro_km inválidos."}

        unidad = UnidadFlota.objects.filter(pk=uid, id_empresa_id=empresa_id, activo=True).first()
        if unidad is None:
            return {"ok": False, "error": "Unidad de flota no encontrada en la empresa."}

        try:
            lectura = registrar_lectura_odometro(
                unidad,
                odometro_km=odo,
                origen="GPS",
                observaciones=observaciones,
            )
            return {
                "ok": True,
                "id_lectura": str(lectura.id_lectura),
                "id_unidad": str(unidad.id_unidad),
                "odometro_km": str(lectura.odometro_km),
            }
        except FlotaError as exc:
            return {"ok": False, "error": sanitize_mcp_error(exc, logger=logger, tool_name="flota_registrar_odometro")}


MCP_TOOLS: list[dict[str, Any]] = [
    {"fn": flota_get_unidades, "name": "flota_get_unidades", "scope": f"{_SCOPE}:read"},
    {"fn": flota_get_tco_resumen, "name": "flota_get_tco_resumen", "scope": f"{_SCOPE}:read"},
    {"fn": flota_get_alertas, "name": "flota_get_alertas", "scope": f"{_SCOPE}:read"},
    {"fn": flota_registrar_odometro, "name": "flota_registrar_odometro", "scope": f"{_SCOPE}:write"},
]
