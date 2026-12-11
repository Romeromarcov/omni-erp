"""Herramientas MCP de ``apps/personalizacion`` — Entidades L1–L3 y Studio IA (Ola 6)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import logging
from typing import Any
import uuid

from apps.core.exceptions import sanitize_mcp_error

logger = logging.getLogger("omni.mcp.personalizacion")

_SCOPE = "personalizacion"


@contextmanager
def _ctx(capability_token: str, scope: str, *, empresa_id: str | None = None) -> Iterator[dict[str, Any]]:
    from apps.core.mcp_server import mcp_tenant_context  # noqa: PLC0415

    with mcp_tenant_context(capability_token, scope, empresa_id=empresa_id) as context:
        yield context


def personalizacion_obtener_config_activa(capability_token: str, empresa_id: str) -> dict[str, Any]:
    """Consulta el DSL activo de personalización (campos, entidades, reglas, vistas) de la empresa. Scope: ``personalizacion:read``."""
    from apps.core.models import Empresa  # noqa: PLC0415
    from apps.personalizacion.dsl import get_config_activa  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:read", empresa_id=empresa_id) as ctx:
        empresa = Empresa.objects.filter(pk=uuid.UUID(str(ctx["empresa_id"])), activo=True).first()
        if empresa is None:
            return {"error": "Empresa inactiva o no encontrada."}
        return {"empresa_id": str(empresa.pk), "config": get_config_activa(empresa)}


def personalizacion_listar_entidades_instancias(
    capability_token: str,
    empresa_id: str,
    nombre_entidad: str | None = None,
    limite: int = 50,
) -> dict[str, Any]:
    """Lista registros activos de ``EntidadInstancia`` (entidades custom L1–L3) de la empresa. Scope: ``personalizacion:read``."""
    from apps.personalizacion.models import EntidadInstancia  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:read", empresa_id=empresa_id) as ctx:
        qs = EntidadInstancia.objects.filter(id_empresa_id=ctx["empresa_id"], activo=True)
        if nombre_entidad and str(nombre_entidad).strip():
            qs = qs.filter(nombre_entidad=str(nombre_entidad).strip())
        tope = max(1, min(int(limite), 100))
        items = [
            {
                "id_instancia": str(inst.id_instancia),
                "nombre_entidad": inst.nombre_entidad,
                "datos": inst.datos or {},
                "fecha_creacion": inst.fecha_creacion.isoformat() if inst.fecha_creacion else None,
            }
            for inst in qs.order_by("-fecha_creacion")[:tope]
        ]
        return {"instancias": items, "total": len(items)}


def personalizacion_crear_entidad_instancia(
    capability_token: str,
    empresa_id: str,
    nombre_entidad: str,
    datos: dict[str, Any],
) -> dict[str, Any]:
    """Crea una instancia de entidad personalizada L1–L3 validada contra el DSL de la empresa. Scope: ``personalizacion:write``."""
    from apps.core.models import Empresa  # noqa: PLC0415
    from apps.personalizacion.dsl import crear_instancia_entidad  # noqa: PLC0415
    from apps.personalizacion.runtime import validar_datos_entidad_custom  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:write", empresa_id=empresa_id) as ctx:
        empresa = Empresa.objects.filter(pk=uuid.UUID(str(ctx["empresa_id"])), activo=True).first()
        if empresa is None:
            return {"error": "Empresa inactiva o no encontrada."}
        errores = validar_datos_entidad_custom(empresa, nombre_entidad, datos)
        if errores:
            return {"error": "; ".join(errores)}
        try:
            inst = crear_instancia_entidad(empresa, nombre_entidad, datos)
        except Exception as exc:  # noqa: BLE001
            return {
                "error": sanitize_mcp_error(
                    exc,
                    logger=logger,
                    tool_name="personalizacion_crear_entidad_instancia",
                    controlled_types=(ValueError,),
                )
            }
        return {
            "id_instancia": str(inst.id_instancia),
            "nombre_entidad": inst.nombre_entidad,
            "datos": inst.datos,
        }


def personalizacion_proponer_cambio(
    capability_token: str,
    empresa_id: str,
    prompt: str,
) -> dict[str, Any]:
    """Genera una ``PropuestaCambioERP`` en borrador vía Omni Studio IA (sin aplicarla automáticamente). Scope: ``personalizacion:write``."""
    from apps.core.models import Empresa  # noqa: PLC0415
    from apps.personalizacion.studio_ia import StudioError, generar_propuesta_desde_prompt  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:write", empresa_id=empresa_id) as ctx:
        empresa = Empresa.objects.filter(pk=uuid.UUID(str(ctx["empresa_id"])), activo=True).first()
        if empresa is None:
            return {"error": "Empresa inactiva o no encontrada."}
        try:
            prop = generar_propuesta_desde_prompt(empresa, prompt)
        except Exception as exc:  # noqa: BLE001
            return {
                "error": sanitize_mcp_error(
                    exc,
                    logger=logger,
                    tool_name="personalizacion_proponer_cambio",
                    controlled_types=(StudioError, ValueError),
                )
            }
        return {
            "id_propuesta": str(prop.id_propuesta),
            "nivel": prop.nivel,
            "riesgo": prop.riesgo,
            "estado": prop.estado,
            "titulo": prop.titulo,
            "resumen_preview": prop.resumen_preview,
        }


def personalizacion_listar_reportes(
    capability_token: str,
    empresa_id: str,
    categoria: str | None = None,
) -> dict[str, Any]:
    """Lista los ``ReporteDinamico`` activos disponibles en la empresa. Scope: ``personalizacion:read``."""
    from apps.personalizacion.models import ReporteDinamico  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:read", empresa_id=empresa_id) as ctx:
        qs = ReporteDinamico.objects.filter(id_empresa_id=ctx["empresa_id"], activo=True)
        if categoria and str(categoria).strip():
            qs = qs.filter(categoria=str(categoria).strip().upper())
        items = [
            {
                "id_reporte": str(rep.id_reporte),
                "codigo": rep.codigo,
                "nombre": rep.nombre,
                "descripcion": rep.descripcion,
                "categoria": rep.categoria,
                "modelo_base": rep.modelo_base,
                "formato_defecto": rep.formato_defecto,
                "es_plantilla_sistema": rep.es_plantilla_sistema,
            }
            for rep in qs.order_by("nombre")[:100]
        ]
        return {"reportes": items, "total": len(items)}


def personalizacion_ejecutar_reporte(
    capability_token: str,
    empresa_id: str,
    codigo_o_id_reporte: str,
    parametros_valores: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Ejecuta un ``ReporteDinamico`` de la empresa y retorna vista previa tabular y totales. Scope: ``personalizacion:read``."""
    from apps.core.models import Empresa  # noqa: PLC0415
    from apps.personalizacion.models import ReporteDinamico  # noqa: PLC0415
    from apps.personalizacion.reportes_engine import ReporteError, ejecutar_reporte_declarativo  # noqa: PLC0415

    with _ctx(capability_token, f"{_SCOPE}:read", empresa_id=empresa_id) as ctx:
        empresa = Empresa.objects.filter(pk=uuid.UUID(str(ctx["empresa_id"])), activo=True).first()
        if empresa is None:
            return {"error": "Empresa inactiva o no encontrada."}
        ident = str(codigo_o_id_reporte or "").strip()
        if not ident:
            return {"error": "Debe indicar 'codigo_o_id_reporte'."}

        qs = ReporteDinamico.objects.filter(id_empresa=empresa, activo=True)
        rep = None
        try:
            rep = qs.filter(pk=uuid.UUID(ident)).first()
        except ValueError:
            rep = None
        if rep is None:
            rep = qs.filter(codigo=ident.lower()).first()
        if rep is None:
            return {"error": f"Reporte '{ident}' no encontrado o inactivo."}

        try:
            resultado = ejecutar_reporte_declarativo(
                empresa=empresa,
                modelo_base=rep.modelo_base,
                definicion=rep.definicion_json or {},
                parametros_valores=parametros_valores or {},
                reporte_obj=rep,
            )
        except Exception as exc:  # noqa: BLE001
            return {
                "error": sanitize_mcp_error(
                    exc,
                    logger=logger,
                    tool_name="personalizacion_ejecutar_reporte",
                    controlled_types=(ReporteError, ValueError),
                )
            }
        return {
            "id_reporte": str(rep.id_reporte),
            "codigo": rep.codigo,
            "nombre": rep.nombre,
            "total_filas": resultado["total_filas"],
            "truncado": resultado["truncado"],
            "columnas": resultado["columnas"],
            "filas": resultado["filas"][:200],
            "subtotales": resultado["subtotales"],
            "totales_generales": resultado["totales_generales"],
        }


MCP_TOOLS: list[dict[str, Any]] = [
    {
        "fn": personalizacion_obtener_config_activa,
        "name": "personalizacion_obtener_config_activa",
        "scope": f"{_SCOPE}:read",
    },
    {
        "fn": personalizacion_listar_entidades_instancias,
        "name": "personalizacion_listar_entidades_instancias",
        "scope": f"{_SCOPE}:read",
    },
    {
        "fn": personalizacion_crear_entidad_instancia,
        "name": "personalizacion_crear_entidad_instancia",
        "scope": f"{_SCOPE}:write",
    },
    {
        "fn": personalizacion_proponer_cambio,
        "name": "personalizacion_proponer_cambio",
        "scope": f"{_SCOPE}:write",
    },
    {
        "fn": personalizacion_listar_reportes,
        "name": "personalizacion_listar_reportes",
        "scope": f"{_SCOPE}:read",
    },
    {
        "fn": personalizacion_ejecutar_reporte,
        "name": "personalizacion_ejecutar_reporte",
        "scope": f"{_SCOPE}:read",
    },
]
