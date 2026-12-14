"""
Omni Studio IA (Niveles L0–L4) + Puente firmado L4 a ``fabrica-software``
(Plan 11 Ola 6 · ADR-011 / ADR-017 / ADR-019).

Flujo gobernado:
  1. ``generar_propuesta_desde_prompt``: convierte lenguaje natural en una
     ``PropuestaCambioERP`` en estado ``BORRADOR`` con preview, diff estructurado
     y nivel de riesgo (``LOW`` / ``MEDIUM`` / ``HIGH``).
  2. ``aprobar_propuesta`` / ``rechazar_propuesta``: gate humano explícito.
  3. ``aplicar_propuesta``:
       - L0–L3: captura ``snapshot_previo`` y aplica declarativamente sin ``eval``/``exec``.
       - L4: construye ``L4_SPEC`` estructurado compatible con ``fabrica-software``
         y lo despacha firmado con HMAC-SHA256 vía ``GenericRestConnector`` / Outbox
         con validación anti-SSRF (``follow_redirects=False``), sin ejecutar código
         generado en Omni.
  4. ``revertir_propuesta``: rollback en 1 clic restaurando ``snapshot_previo``.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
import time
import uuid
from copy import deepcopy
from typing import Any

import httpx
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core import llm_gateway
from apps.core.exceptions import DomainError
from apps.core.net_security import SSRFValidationError, validar_url_externa_segura

from .dsl import aplicar_config, get_config_activa, validar_config
from .models import PersonalizacionConfig, PropuestaCambioERP

logger = logging.getLogger("omni.personalizacion.studio_ia")

_SCHEMA_PROPUESTA: dict[str, Any] = {
    "type": "object",
    "required": ["nivel", "riesgo", "titulo", "resumen_preview", "propuesta_json"],
    "properties": {
        "nivel": {"type": "string", "enum": ["L0", "L1", "L2", "L3", "L4"]},
        "riesgo": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH"]},
        "titulo": {"type": "string", "minLength": 3, "maxLength": 200},
        "resumen_preview": {"type": "string", "minLength": 3},
        "propuesta_json": {"type": "object"},
        "l4_spec": {"type": "object"},
    },
}

_SLUG_RE = re.compile(r"[^a-z0-9_]+")


class StudioError(DomainError):
    """Error controlado en el ciclo de propuestas de Omni Studio IA."""


def _slugify(texto: str, max_len: int = 40) -> str:
    limpio = _SLUG_RE.sub("_", (texto or "").lower()).strip("_")
    return (limpio or "cambio_studio")[:max_len]


_DIAS_SEMANA_MAP: dict[str, int] = {
    "lunes": 0,
    "martes": 1,
    "miercoles": 2,
    "miércoles": 2,
    "jueves": 3,
    "viernes": 4,
    "sabado": 5,
    "sábado": 5,
    "domingo": 6,
}

_EMAIL_PROMPT_RE = re.compile(r"[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9-.]+")
_HORA_PROMPT_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)\b")


def _construir_propuesta_reporte_determinista(empresa: Any, prompt: str) -> dict[str, Any]:
    """Construye una propuesta L1 declarativa sobre la 7.ª primitiva ``reportes`` (+ suscripción opcional)."""
    p_low = (prompt or "").lower()

    if any(
        k in p_low for k in ("cuenta por cobrar", "cuentas por cobrar", "cxc", "cartera", "antigüedad", "antiguedad")
    ):
        modelo_base = "cuentas_por_cobrar.CuentaPorCobrar"
        categoria = "CXC"
        campo_fecha = "fecha_emision"
        columnas = [
            {"campo": "cliente__razon_social", "etiqueta": "Cliente", "tipo_formato": "texto", "agregacion": "conteo"},
            {"campo": "cliente__rif", "etiqueta": "RIF", "tipo_formato": "texto", "agregacion": "ninguna"},
            {"campo": "fecha_emision", "etiqueta": "Fecha Emisión", "tipo_formato": "fecha", "agregacion": "ninguna"},
            {
                "campo": "fecha_vencimiento",
                "etiqueta": "Vencimiento",
                "tipo_formato": "fecha",
                "agregacion": "ninguna",
            },
            {"campo": "estado", "etiqueta": "Estado", "tipo_formato": "texto", "agregacion": "ninguna"},
            {"campo": "monto", "etiqueta": "Monto / Saldo", "tipo_formato": "moneda", "agregacion": "suma"},
        ]
        agrupacion_def = ["cliente__razon_social"] if "cliente" in p_low else (["estado"] if "estado" in p_low else [])
    elif any(k in p_low for k in ("pago", "cobranza", "igtf", "recaudaci")):
        modelo_base = "finanzas.Pago"
        categoria = "FINANZAS"
        campo_fecha = "fecha_pago"
        columnas = [
            {"campo": "fecha_pago", "etiqueta": "Fecha Pago", "tipo_formato": "fecha", "agregacion": "conteo"},
            {"campo": "id_contacto__nombre", "etiqueta": "Tercero", "tipo_formato": "texto", "agregacion": "ninguna"},
            {
                "campo": "id_metodo_pago__nombre_metodo",
                "etiqueta": "Método de Pago",
                "tipo_formato": "texto",
                "agregacion": "ninguna",
            },
            {"campo": "id_moneda__codigo_iso", "etiqueta": "Moneda", "tipo_formato": "texto", "agregacion": "ninguna"},
            {"id": "monto", "campo": "monto", "etiqueta": "Monto", "tipo_formato": "moneda", "agregacion": "suma"},
            {
                "id": "monto_igtf",
                "campo": "monto_igtf",
                "etiqueta": "IGTF",
                "tipo_formato": "moneda",
                "agregacion": "suma",
            },
        ]
        agrupacion_def = ["id_metodo_pago__nombre_metodo"] if ("método" in p_low or "metodo" in p_low) else []
    elif any(k in p_low for k in ("inventario", "producto", "stock", "rotación", "rotacion")):
        modelo_base = "inventario.Producto"
        categoria = "INVENTARIO"
        campo_fecha = "fecha_creacion"
        columnas = [
            {"campo": "sku", "etiqueta": "SKU", "tipo_formato": "texto", "agregacion": "conteo"},
            {"campo": "nombre_producto", "etiqueta": "Producto", "tipo_formato": "texto", "agregacion": "ninguna"},
            {
                "campo": "id_categoria__nombre_categoria",
                "etiqueta": "Categoría",
                "tipo_formato": "texto",
                "agregacion": "ninguna",
            },
            {
                "campo": "costo_promedio",
                "etiqueta": "Costo Promedio",
                "tipo_formato": "moneda",
                "agregacion": "promedio",
            },
            {
                "campo": "precio_venta_sugerido",
                "etiqueta": "Precio Venta",
                "tipo_formato": "moneda",
                "agregacion": "promedio",
            },
        ]
        agrupacion_def = ["id_categoria__nombre_categoria"] if ("categor" in p_low or "agrup" in p_low) else []
    elif any(k in p_low for k in ("despacho", "ruta", "tms", "chofer")):
        modelo_base = "despacho.RutaDespacho"
        categoria = "DESPACHO"
        campo_fecha = "fecha_ruta"
        columnas = [
            {"campo": "codigo", "etiqueta": "Código Ruta", "tipo_formato": "texto", "agregacion": "conteo"},
            {"campo": "fecha_ruta", "etiqueta": "Fecha Ruta", "tipo_formato": "fecha", "agregacion": "ninguna"},
            {"campo": "estado", "etiqueta": "Estado", "tipo_formato": "texto", "agregacion": "ninguna"},
            {"campo": "id_vehiculo__placa", "etiqueta": "Vehículo", "tipo_formato": "texto", "agregacion": "ninguna"},
            {
                "campo": "id_conductor__nombre_completo",
                "etiqueta": "Conductor",
                "tipo_formato": "texto",
                "agregacion": "ninguna",
            },
            {"campo": "peso_total_kg", "etiqueta": "Peso (kg)", "tipo_formato": "numero", "agregacion": "suma"},
        ]
        agrupacion_def = ["estado"] if "agrup" in p_low else []
    elif any(k in p_low for k in ("retenci", "seniat", "islr", "municipal", "iae")):
        modelo_base = "fiscal.ComprobanteRetencionIVA"
        categoria = "FISCAL"
        campo_fecha = "fecha_emision"
        columnas = [
            {
                "campo": "numero_comprobante",
                "etiqueta": "Comprobante",
                "tipo_formato": "texto",
                "agregacion": "conteo",
            },
            {"campo": "fecha_emision", "etiqueta": "Fecha", "tipo_formato": "fecha", "agregacion": "ninguna"},
            {
                "campo": "contacto__nombre",
                "etiqueta": "Sujeto Retenido",
                "tipo_formato": "texto",
                "agregacion": "ninguna",
            },
            {"campo": "base_imponible", "etiqueta": "Base Imponible", "tipo_formato": "moneda", "agregacion": "suma"},
            {"campo": "monto_retenido", "etiqueta": "Monto Retenido", "tipo_formato": "moneda", "agregacion": "suma"},
        ]
        agrupacion_def = ["contacto__nombre"] if "agrup" in p_low else []
    elif "pedido" in p_low:
        modelo_base = "ventas.Pedido"
        categoria = "VENTAS"
        campo_fecha = "fecha_pedido"
        columnas = [
            {"campo": "numero_pedido", "etiqueta": "N° Pedido", "tipo_formato": "texto", "agregacion": "conteo"},
            {"campo": "fecha_pedido", "etiqueta": "Fecha Pedido", "tipo_formato": "fecha", "agregacion": "ninguna"},
            {
                "campo": "id_cliente__razon_social",
                "etiqueta": "Cliente",
                "tipo_formato": "texto",
                "agregacion": "ninguna",
            },
            {
                "campo": "id_vendedor__username",
                "etiqueta": "Vendedor",
                "tipo_formato": "texto",
                "agregacion": "ninguna",
            },
            {"campo": "estado", "etiqueta": "Estado", "tipo_formato": "texto", "agregacion": "ninguna"},
        ]
        agrupacion_def = (
            ["id_vendedor__username"]
            if "vendedor" in p_low
            else (["id_cliente__razon_social"] if "cliente" in p_low else [])
        )
    else:
        modelo_base = "ventas.FacturaFiscal"
        categoria = "VENTAS"
        campo_fecha = "fecha_emision"
        columnas = [
            {"campo": "numero_factura", "etiqueta": "N° Factura", "tipo_formato": "texto", "agregacion": "conteo"},
            {"campo": "numero_control", "etiqueta": "N° Control", "tipo_formato": "texto", "agregacion": "ninguna"},
            {"campo": "fecha_emision", "etiqueta": "Fecha Emisión", "tipo_formato": "fecha", "agregacion": "ninguna"},
            {
                "campo": "id_cliente__razon_social",
                "etiqueta": "Cliente",
                "tipo_formato": "texto",
                "agregacion": "ninguna",
            },
            {"campo": "id_moneda__codigo_iso", "etiqueta": "Moneda", "tipo_formato": "texto", "agregacion": "ninguna"},
            {"campo": "base_imponible", "etiqueta": "Base Imponible", "tipo_formato": "moneda", "agregacion": "suma"},
            {"campo": "monto_iva", "etiqueta": "Monto IVA", "tipo_formato": "moneda", "agregacion": "suma"},
            {"campo": "monto_total", "etiqueta": "Monto Total", "tipo_formato": "moneda", "agregacion": "suma"},
        ]
        agrupacion_def = (
            ["id_cliente__razon_social"]
            if ("cliente" in p_low or "agrup" in p_low)
            else (["estado"] if "estado" in p_low else [])
        )

    preset = "mes_a_la_fecha"
    for frase, cod_preset in (
        ("mes a la fecha", "mes_a_la_fecha"),
        ("month_to_date", "mes_a_la_fecha"),
        ("mes anterior", "mes_anterior"),
        ("semana anterior", "semana_anterior"),
        ("esta semana", "esta_semana"),
        ("ayer", "ayer"),
        ("hoy", "hoy"),
        ("quincena anterior", "quincena_anterior"),
        ("30 días", "ultimos_30_dias"),
        ("30 dias", "ultimos_30_dias"),
        ("este mes", "este_mes"),
        ("este año", "este_anio"),
        ("este anio", "este_anio"),
    ):
        if frase in p_low:
            preset = cod_preset
            break

    formato = "XLSX"
    if "pdf" in p_low:
        formato = "PDF"
    elif "csv" in p_low:
        formato = "CSV"
    elif "xml" in p_low:
        formato = "XML"

    codigo_rep = f"rep_{_slugify(prompt, 28)}"
    titulo_corto = prompt.strip()[:80]
    reporte_entry: dict[str, Any] = {
        "codigo": codigo_rep,
        "nombre": f"Reporte IA: {titulo_corto}"[:150],
        "descripcion": prompt.strip(),
        "categoria": categoria,
        "modelo_base": modelo_base,
        "formato_defecto": formato,
        "orientacion_pdf": "AUTO",
        "definicion_json": {
            "columnas": columnas,
            "parametros": [
                {
                    "nombre": "periodo",
                    "etiqueta": "Período",
                    "tipo": "preset_fecha",
                    "campo_destino": campo_fecha,
                    "operador": "between",
                    "obligatorio": False,
                    "valor_defecto": preset,
                }
            ],
            "filtros_fijos": [],
            "agrupaciones": agrupacion_def,
            "ordenamiento": [{"campo": campo_fecha, "direccion": "desc"}],
            "limite_filas": 1000,
        },
    }

    quiere_suscripcion = any(
        k in p_low
        for k in (
            "prográmalo",
            "programalo",
            "programar",
            "todos los ",
            "cada lunes",
            "cada martes",
            "cada miércoles",
            "cada miercoles",
            "cada jueves",
            "cada viernes",
            "diario",
            "diaria",
            "semanal",
            "quincenal",
            "mensual",
            "suscripci",
        )
    )
    if quiere_suscripcion:
        frecuencia = "SEMANAL"
        dia_semana: int | None = 0
        dia_mes: int | None = None
        for nombre_dia, idx_dia in _DIAS_SEMANA_MAP.items():
            if nombre_dia in p_low:
                frecuencia = "SEMANAL"
                dia_semana = idx_dia
                break
        if "diari" in p_low or "todos los días" in p_low or "todos los dias" in p_low:
            frecuencia = "DIARIA"
            dia_semana = None
        elif "quincenal" in p_low:
            frecuencia = "QUINCENAL"
            dia_semana = None
        elif "mensual" in p_low or "cada mes" in p_low:
            frecuencia = "MENSUAL"
            dia_semana = None
            dia_mes = 1

        hora_envio = 8
        minuto_envio = 0
        m_hora = _HORA_PROMPT_RE.search(p_low)
        if m_hora:
            h_raw = int(m_hora.group(1))
            min_raw = int(m_hora.group(2) or 0)
            ampm = m_hora.group(3)
            if "p" in ampm and h_raw < 12:
                h_raw += 12
            elif "a" in ampm and h_raw == 12:
                h_raw = 0
            hora_envio = max(0, min(23, h_raw))
            minuto_envio = max(0, min(59, min_raw))

        emails = _EMAIL_PROMPT_RE.findall(prompt or "")
        if not emails:
            emp_mail = str(getattr(empresa, "email_contacto", "") or "").strip()
            emails = [emp_mail] if "@" in emp_mail else ["gerencia@empresa.local"]

        reporte_entry["suscripcion"] = {
            "nombre": f"Suscripción {formato}: {titulo_corto}"[:140],
            "frecuencia": frecuencia,
            "hora_envio": hora_envio,
            "minuto_envio": minuto_envio,
            "dia_semana": dia_semana,
            "dia_mes": dia_mes,
            "formato": formato,
            "parametros_valores": {"periodo": preset},
            "destinatarios_emails": emails[:20],
            "enviar_si_vacio": False,
        }

    resumen = f"Define el reporte declarativo '{codigo_rep}' sobre '{modelo_base}' ({formato}, preset '{preset}')" + (
        " con suscripción programada por correo." if "suscripcion" in reporte_entry else "."
    )
    return {
        "nivel": "L1",
        "riesgo": "LOW",
        "titulo": f"Reporte dinámico L1: {titulo_corto}",
        "resumen_preview": resumen,
        "propuesta_json": {
            "tipo": "DSL",
            "dsl": {
                "reportes": [reporte_entry],
            },
        },
    }


def _generar_determinista(empresa: Any, prompt: str) -> dict[str, Any]:
    """Fallback determinista cuando no hay proveedor LLM disponible."""
    p_low = (prompt or "").lower()
    if any(
        k in p_low
        for k in (
            "app ",
            "aplicación",
            "aplicacion",
            "servicio externo",
            "microservicio",
            "l4",
            "código nuevo",
            "codigo nuevo",
            "código fuente",
            "codigo fuente",
            "código propio",
            "codigo propio",
            "portal dedicado",
        )
    ):
        slug = _slugify(prompt, 24)
        l4_spec = {
            "spec_version": "1.0",
            "nivel": "L4",
            "project_name": f"omni_ext_{slug}",
            "project_brief": prompt.strip(),
            "repo_name": f"omni-ext-{slug.replace('_', '-')}",
            "is_new_project": True,
            "empresa_id": str(getattr(empresa, "pk", "")),
            "alcance": "Aplicación satélite externa comunicada por REST/MCP con OAuth2/CapabilityToken.",
            "requisitos": [prompt.strip()],
            "entidades_sugeridas": [],
            "scopes_mcp_requeridos": ["core:read"],
        }
        return {
            "nivel": "L4",
            "riesgo": "HIGH",
            "titulo": f"Extensión L4: {prompt.strip()[:80]}",
            "resumen_preview": (
                "Requiere lógica/código fuera del núcleo compartido (ADR-019). Se generará un L4_SPEC "
                "para despacharlo firmado al servicio hermano fabrica-software."
            ),
            "propuesta_json": {"tipo": "L4_SPEC", "l4_spec": l4_spec},
            "l4_spec": l4_spec,
        }

    if any(k in p_low for k in ("reporte", "informe", "listado en excel", "exportar reporte")):
        return _construir_propuesta_reporte_determinista(empresa, prompt)

    if any(k in p_low for k in ("agente", "automatiz", "bot ", "asistente ", "l2")):
        codigo = f"agente_{_slugify(prompt, 24)}"
        return {
            "nivel": "L2",
            "riesgo": "MEDIUM",
            "titulo": f"Agente L2: {prompt.strip()[:80]}",
            "resumen_preview": f"Crea definición declarativa de agente L2 '{codigo}' en modo SUGERENCIA.",
            "propuesta_json": {
                "tipo": "AGENTE_L2",
                "agente": {
                    "codigo": codigo,
                    "nombre": prompt.strip()[:80],
                    "descripcion": prompt.strip(),
                    "instrucciones": f"Ejecuta el siguiente objetivo respetando la política de la empresa: {prompt.strip()}",
                    "tools_mcp_permitidas": ["omni_ping", "omni_get_clientes"],
                    "nivel_autonomia": "SUGERENCIA",
                    "trigger_tipo": "CONVERSACIONAL",
                },
            },
        }

    if any(k in p_low for k in ("webhook", "conector", "api externa", "l3")):
        return {
            "nivel": "L3",
            "riesgo": "HIGH",
            "titulo": f"Conector L3: {prompt.strip()[:80]}",
            "resumen_preview": "Define un conector declarativo L3 (requiere URL HTTPS pública validada).",
            "propuesta_json": {
                "tipo": "DSL",
                "dsl": {
                    "conectores": [
                        {
                            "nombre": f"conector_{_slugify(prompt, 20)}",
                            "url": "https://hooks.example.com/omni-webhook",
                            "metodo": "POST",
                            "evento_origen": "ventas.pedido.confirmado",
                        }
                    ]
                },
            },
        }

    if any(k in p_low for k in ("módulo", "modulo", "activar ", "desactivar ", "parámetro", "parametro", "l0")):
        return {
            "nivel": "L0",
            "riesgo": "LOW",
            "titulo": f"Configuración L0: {prompt.strip()[:80]}",
            "resumen_preview": "Ajuste de configuración L0 sobre parámetros o módulos activos del tenant.",
            "propuesta_json": {
                "tipo": "L0_CONFIG",
                "modulos_agregar": [],
                "modulos_remover": [],
                "parametros": [{"clave": f"STUDIO_{_slugify(prompt, 20).upper()}", "valor": "true"}],
            },
        }

    # Default L1 declarativo (entidad o campo o regla)
    nombre_entidad = "RegistroCustom"
    for palabra in re.findall(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]{4,}", prompt):
        if palabra.lower() not in {"crear", "nueva", "nuevo", "entidad", "campo", "agregar", "regla", "para", "con"}:
            nombre_entidad = palabra.capitalize()[:40]
            break
    return {
        "nivel": "L1",
        "riesgo": "LOW",
        "titulo": f"Entidad declarativa L1: {nombre_entidad}",
        "resumen_preview": f"Agrega la entidad personalizada '{nombre_entidad}' en el DSL declarativo de la empresa.",
        "propuesta_json": {
            "tipo": "DSL",
            "dsl": {
                "entidades": [
                    {
                        "nombre": nombre_entidad,
                        "campos": [
                            {"nombre": "codigo", "tipo": "text", "requerido": True},
                            {"nombre": "descripcion", "tipo": "text", "requerido": False},
                        ],
                    }
                ]
            },
        },
    }


def _construir_diff_estructurado(empresa: Any, nivel: str, propuesta_json: dict[str, Any]) -> list[dict[str, Any]]:
    diff: list[dict[str, Any]] = []
    config_actual = get_config_activa(empresa)

    if nivel in ("L1", "L3"):
        raw_dsl = propuesta_json.get("dsl")
        dsl_nuevo: dict[str, Any] = raw_dsl if isinstance(raw_dsl, dict) else propuesta_json
        for primitiva in ("campos", "entidades", "estados", "reglas", "vistas", "conectores", "reportes"):
            items_nuevos = dsl_nuevo.get(primitiva)
            if items_nuevos:
                diff.append(
                    {
                        "tipo": "AGREGAR_O_ACTUALIZAR",
                        "ruta": f"dsl.{primitiva}",
                        "antes": config_actual.get(primitiva, []),
                        "despues": items_nuevos,
                    }
                )
    elif nivel == "L0":
        diff.append(
            {
                "tipo": "CONFIGURACION_L0",
                "ruta": "empresa.configuracion",
                "antes": {"modulos_activos": list(getattr(empresa, "modulos_activos", None) or [])},
                "despues": propuesta_json,
            }
        )
    elif nivel == "L2":
        agente_data = propuesta_json.get("agente") or propuesta_json
        diff.append(
            {
                "tipo": "AGENTE_L2",
                "ruta": f"agentes.AgenteDefinicion.{agente_data.get('codigo', 'nuevo')}",
                "antes": None,
                "despues": agente_data,
            }
        )
    elif nivel == "L4":
        diff.append(
            {
                "tipo": "PUENTE_L4_FABRICA",
                "ruta": "fabrica_software.l4_spec",
                "antes": None,
                "despues": propuesta_json.get("l4_spec") or propuesta_json,
            }
        )
    return diff


def _normalizar_l4_spec(
    empresa: Any, prompt: str, propuesta_json: dict[str, Any], raw_l4: dict[str, Any] | None
) -> dict[str, Any]:
    base = dict(raw_l4 or propuesta_json.get("l4_spec") or {})
    slug = _slugify(str(base.get("project_name") or prompt), 24)
    return {
        "spec_version": str(base.get("spec_version") or "1.0"),
        "nivel": "L4",
        "empresa_id": str(getattr(empresa, "pk", "")),
        "empresa_nombre": getattr(empresa, "nombre_legal", ""),
        "project_name": str(base.get("project_name") or f"omni_ext_{slug}")[:64],
        "project_brief": str(base.get("project_brief") or prompt.strip()),
        "repo_name": str(base.get("repo_name") or f"omni-ext-{slug.replace('_', '-')}")[:80],
        "is_new_project": bool(base.get("is_new_project", True)),
        "alcance": str(
            base.get("alcance")
            or "Extensión vertical externa aislada (ADR-019), integrada vía REST/MCP con CapabilityToken."
        ),
        "requisitos": list(base.get("requisitos") or [prompt.strip()]),
        "entidades_sugeridas": list(base.get("entidades_sugeridas") or []),
        "scopes_mcp_requeridos": list(base.get("scopes_mcp_requeridos") or ["core:read"]),
    }


def generar_propuesta_desde_prompt(
    empresa: Any,
    prompt: str,
    *,
    usuario: Any = None,
    gateway: llm_gateway.LLMGateway | None = None,
) -> PropuestaCambioERP:
    """Genera una ``PropuestaCambioERP`` en estado ``BORRADOR`` desde lenguaje natural."""
    if empresa is None:
        raise StudioError("Se requiere una empresa activa para generar propuestas.")
    prompt_clean = (prompt or "").strip()
    if not prompt_clean:
        raise StudioError("El prompt no puede estar vacío.")

    gw = gateway if gateway is not None else llm_gateway.get_gateway(empresa=empresa)
    data: dict[str, Any] | None = None

    if gw.disponible(empresa=empresa, uso=llm_gateway.USO_CONSTRUCTOR):
        system = (
            "Eres Omni Studio IA, el arquitecto declarativo de Omni ERP.\n"
            "Clasifica la petición del usuario en un nivel L0..L4:\n"
            "- L0: flags de módulos o parámetros.\n"
            "- L1: DSL declarativo (campos, entidades, estados, reglas, vistas, reportes dinámicos + suscripción).\n"
            "- L2: AgenteDefinicion declarativo sobre tools MCP.\n"
            "- L3: Conectores webhook/REST declarativos.\n"
            "- L4: Código nuevo / app satélite (genera l4_spec para fabrica-software; jamás ejecutable en Omni).\n"
            "Evalúa riesgo: LOW, MEDIUM o HIGH."
        )
        try:
            res = gw.generate_structured(
                prompt=f"Empresa: {getattr(empresa, 'nombre_legal', '')}\nPetición: {prompt_clean}",
                system=system,
                schema=_SCHEMA_PROPUESTA,
                max_tokens=1500,
                uso=llm_gateway.USO_CONSTRUCTOR,
                empresa=empresa,
            )
            if isinstance(res.parsed, dict):
                data = res.parsed
        except (llm_gateway.LLMUnavailable, ValueError, TypeError):
            data = None

    if data is None:
        data = _generar_determinista(empresa, prompt_clean)

    nivel = str(data.get("nivel") or "L1").upper()
    if nivel not in ("L0", "L1", "L2", "L3", "L4"):
        nivel = "L1"
    riesgo = str(data.get("riesgo") or ("HIGH" if nivel in ("L3", "L4") else "MEDIUM")).upper()
    if riesgo not in ("LOW", "MEDIUM", "HIGH"):
        riesgo = "MEDIUM"

    raw_prop = data.get("propuesta_json")
    propuesta_json: dict[str, Any] = deepcopy(raw_prop) if isinstance(raw_prop, dict) else {}
    if nivel in ("L1", "L3") and "dsl" in propuesta_json and isinstance(propuesta_json["dsl"], dict):
        errores_dsl = validar_config(propuesta_json["dsl"])
        if errores_dsl:
            logger.warning("Studio IA fallback determinista por DSL inválido: %s", errores_dsl)
            data = _generar_determinista(empresa, prompt_clean)
            raw_fb = data.get("propuesta_json")
            propuesta_json = deepcopy(raw_fb) if isinstance(raw_fb, dict) else {}
            nivel = str(data.get("nivel") or "L1")
            riesgo = str(data.get("riesgo") or "MEDIUM")

    l4_spec = _normalizar_l4_spec(empresa, prompt_clean, propuesta_json, data.get("l4_spec")) if nivel == "L4" else {}
    diff = _construir_diff_estructurado(empresa, nivel, propuesta_json)

    solicitado = usuario if getattr(usuario, "is_authenticated", False) else None
    return PropuestaCambioERP.objects.create(
        id_empresa=empresa,
        nivel=nivel,
        riesgo=riesgo,
        estado="BORRADOR",
        prompt_usuario=prompt_clean,
        titulo=str(data.get("titulo") or prompt_clean[:120])[:200],
        resumen_preview=str(data.get("resumen_preview") or ""),
        propuesta_json=propuesta_json,
        diff_estructurado=diff,
        l4_spec=l4_spec,
        solicitado_por=solicitado,
    )


@transaction.atomic
def aprobar_propuesta(propuesta: PropuestaCambioERP, *, usuario: Any = None) -> PropuestaCambioERP:
    prop = PropuestaCambioERP.objects.select_for_update().get(pk=propuesta.pk)
    if prop.estado != "BORRADOR":
        raise StudioError(f"Solo se pueden aprobar propuestas en estado BORRADOR (actual: {prop.estado}).")
    prop.estado = "APROBADA"
    prop.aprobado_por = usuario if getattr(usuario, "is_authenticated", False) else None
    prop.fecha_aprobacion = timezone.now()
    prop.save(update_fields=["estado", "aprobado_por", "fecha_aprobacion"])
    return prop


@transaction.atomic
def rechazar_propuesta(propuesta: PropuestaCambioERP) -> PropuestaCambioERP:
    prop = PropuestaCambioERP.objects.select_for_update().get(pk=propuesta.pk)
    if prop.estado not in ("BORRADOR", "APROBADA"):
        raise StudioError(f"No se puede rechazar una propuesta en estado {prop.estado}.")
    prop.estado = "RECHAZADA"
    prop.save(update_fields=["estado"])
    return prop


def _firmar_hmac_sha256(secret: str, method: str, endpoint: str, body_str: str) -> dict[str, str]:
    ts = str(int(time.time()))
    ep_norm = f"/{(endpoint or '').lstrip('/')}"
    msg = f"{ts}.{method.upper()}.{ep_norm}.{body_str}".encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return {
        "X-Omni-Timestamp": ts,
        "X-Omni-Signature": f"sha256={digest}",
    }


def _despachar_l4_spec_fabrica(propuesta: PropuestaCambioERP, empresa: Any) -> dict[str, Any]:
    """
    Construye el ``L4_SPEC`` definitivo y lo despacha vía Outbox + ``GenericRestConnector``
    (o HTTP firmado HMAC-SHA256 con validación anti-SSRF y ``follow_redirects=False``).
    """
    from apps.integration_hub.models import ConectorInstancia  # noqa: PLC0415
    from apps.integration_hub.outbox import encolar_evento_outbox  # noqa: PLC0415

    l4_spec = _normalizar_l4_spec(empresa, propuesta.prompt_usuario, propuesta.propuesta_json, propuesta.l4_spec)
    l4_spec["propuesta_id"] = str(propuesta.id_propuesta)

    evento = encolar_evento_outbox(
        empresa,
        tipo_evento="studio.l4_spec.aprobado",
        entidad_tipo="personalizacion.PropuestaCambioERP",
        entidad_id=propuesta.id_propuesta,
        payload=l4_spec,
        clave_idempotencia=f"studio-l4:{propuesta.id_propuesta.hex}",
    )

    dispatch_info: dict[str, Any] = {
        "outbox_evento_id": str(evento.id_evento),
        "outbox_estado": evento.estado,
        "http_despachado": False,
        "firmado_hmac": False,
    }

    # 1) Preferir ConectorInstancia GenericRestConnector configurado para fabrica-software
    conector_inst = (
        ConectorInstancia.objects.select_related("id_proveedor")
        .filter(
            id_empresa=empresa,
            activo=True,
            id_proveedor__codigo="generic_rest",
        )
        .filter(nombre__icontains="fabrica")
        .first()
    )
    if conector_inst is not None:
        from apps.integration_hub.connectors.generico.connector import GenericRestConnector  # noqa: PLC0415

        cfg = dict(conector_inst.configuracion or {})
        conn = GenericRestConnector(conector_inst)
        res = conn.push_evento_outbox(evento)
        dispatch_info["http_despachado"] = True
        dispatch_info["firmado_hmac"] = bool(cfg.get("hmac_secret") or cfg.get("auth_type") == "hmac_sha256")
        dispatch_info["conector_id"] = str(conector_inst.pk)
        dispatch_info["respuesta"] = res
        return dispatch_info

    # 2) O URL explícita vía settings.FABRICA_SOFTWARE_URL (con SSRF + HMAC-SHA256 + follow_redirects=False)
    fabrica_url = (
        (getattr(settings, "FABRICA_SOFTWARE_URL", "") or os.environ.get("FABRICA_SOFTWARE_URL", ""))
        .strip()
        .rstrip("/")
    )
    if fabrica_url:
        try:
            url_segura = validar_url_externa_segura(fabrica_url)
        except SSRFValidationError as exc:
            raise StudioError(f"URL de fábrica externa rechazada por política anti-SSRF: {exc}") from exc

        endpoint = "/api/projects/l4-spec"
        body_str = json.dumps(l4_spec, separators=(",", ":"), sort_keys=True, default=str)
        headers = {"Content-Type": "application/json"}
        secret = (
            getattr(settings, "FABRICA_SOFTWARE_HMAC_SECRET", "") or os.environ.get("FABRICA_SOFTWARE_HMAC_SECRET", "")
        ).strip()
        if secret:
            headers.update(_firmar_hmac_sha256(secret, "POST", endpoint, body_str))
            dispatch_info["firmado_hmac"] = True

        try:
            with httpx.Client(timeout=15.0, follow_redirects=False) as client:
                resp = client.post(f"{url_segura}{endpoint}", headers=headers, content=body_str.encode("utf-8"))
                resp.raise_for_status()
            dispatch_info["http_despachado"] = True
            dispatch_info["http_status"] = resp.status_code
        except httpx.HTTPError as exc:
            logger.warning("Despacho HTTP directo L4 a fabrica-software diferido al Outbox: %s", type(exc).__name__)
            dispatch_info["http_diferido_outbox"] = True

    return dispatch_info


@transaction.atomic
def aplicar_propuesta(propuesta: PropuestaCambioERP, *, usuario: Any = None) -> PropuestaCambioERP:
    """
    Aplica una propuesta ``APROBADA`` capturando ``snapshot_previo`` para rollback 1-clic.
    Para L4, despacha ``L4_SPEC`` firmado a ``fabrica-software`` sin ejecutar código aquí.
    """
    prop = PropuestaCambioERP.objects.select_for_update().get(pk=propuesta.pk)
    if prop.estado != "APROBADA":
        raise StudioError(
            f"La propuesta requiere aprobación explícita antes de aplicarse (estado actual: {prop.estado})."
        )

    empresa = prop.id_empresa
    config_previa = PersonalizacionConfig.objects.filter(id_empresa=empresa, activo=True).order_by("-version").first()
    snapshot: dict[str, Any] = {
        "config_activa_id": str(config_previa.pk) if config_previa else None,
        "modulos_activos": list(getattr(empresa, "modulos_activos", None) or []),
        "nivel": prop.nivel,
    }

    if prop.nivel == "L4":
        dispatch_info = _despachar_l4_spec_fabrica(prop, empresa)
        prop.snapshot_previo = snapshot
        prop.l4_spec = _normalizar_l4_spec(empresa, prop.prompt_usuario, prop.propuesta_json, prop.l4_spec)
        prop.l4_spec["propuesta_id"] = str(prop.id_propuesta)
        prop.l4_dispatch_info = dispatch_info
        prop.estado = "DESPACHADA_L4"
        prop.fecha_aplicacion = timezone.now()
        prop.save(update_fields=["snapshot_previo", "l4_spec", "l4_dispatch_info", "estado", "fecha_aplicacion"])
        return prop

    if prop.nivel in ("L1", "L3"):
        dsl_raw = (
            prop.propuesta_json.get("dsl") if isinstance(prop.propuesta_json.get("dsl"), dict) else prop.propuesta_json
        )
        if not isinstance(dsl_raw, dict) or not dsl_raw:
            raise StudioError("La propuesta declarativa no contiene un bloque DSL válido.")
        for con in dsl_raw.get("conectores") or []:
            url_c = str(con.get("url") or "").strip()
            try:
                validar_url_externa_segura(url_c)
            except SSRFValidationError as exc:
                raise StudioError(f"URL de conector L3 rechazada por anti-SSRF: {exc}") from exc

        base_dict = (
            deepcopy(config_previa.config_dict)
            if (config_previa and isinstance(config_previa.config_dict, dict))
            else {}
        )
        merged = deepcopy(base_dict)
        for primitiva, items in dsl_raw.items():
            if isinstance(items, list):
                existentes = list(merged.get(primitiva) or [])
                if primitiva == "reportes":
                    nuevos_codigos = {
                        str(it.get("codigo") or "").strip().lower()
                        for it in items
                        if isinstance(it, dict) and it.get("codigo")
                    }
                    existentes = [
                        it
                        for it in existentes
                        if not (isinstance(it, dict) and str(it.get("codigo") or "").strip().lower() in nuevos_codigos)
                    ]
                existentes.extend(items)
                merged[primitiva] = existentes
        errores = validar_config(merged)
        if errores:
            raise StudioError(f"DSL inválido al aplicar propuesta: {errores[0]}")

        from .models import EstadoPersonalizado, ReporteDinamico, SuscripcionReporte, VistaPersonalizada  # noqa: PLC0415

        estados_previos: list[dict[str, Any]] = []
        for e_def in dsl_raw.get("estados") or []:
            modelo_e = str(e_def.get("modelo") or "")
            nombre_e = str(e_def.get("nombre") or "")
            if not modelo_e or not nombre_e:
                continue
            prev_e = EstadoPersonalizado.objects.filter(id_empresa=empresa, modelo=modelo_e, nombre=nombre_e).first()
            estados_previos.append(
                {
                    "modelo": modelo_e,
                    "nombre": nombre_e,
                    "existed": prev_e is not None,
                    "etiqueta": prev_e.etiqueta if prev_e is not None else "",
                    "activo": bool(prev_e.activo) if prev_e is not None else False,
                }
            )

        vistas_previas: list[dict[str, Any]] = []
        for v_def in dsl_raw.get("vistas") or []:
            entidad_v = str(v_def.get("entidad") or "")
            if not entidad_v:
                continue
            prev_v = VistaPersonalizada.objects.filter(id_empresa=empresa, entidad=entidad_v).first()
            vistas_previas.append(
                {
                    "entidad": entidad_v,
                    "existed": prev_v is not None,
                    "columnas": list(prev_v.columnas or []) if prev_v is not None else [],
                    "filtros": dict(prev_v.filtros or {}) if prev_v is not None else {},
                    "activo": bool(prev_v.activo) if prev_v is not None else False,
                }
            )

        reportes_previos: list[dict[str, Any]] = []
        for r_def in dsl_raw.get("reportes") or []:
            codigo_r = str(r_def.get("codigo") or "").strip().lower()
            if not codigo_r:
                continue
            prev_r = ReporteDinamico.objects.filter(id_empresa=empresa, codigo=codigo_r).first()
            suscs_r: list[dict[str, Any]] = []
            if prev_r is not None:
                for s_prev in SuscripcionReporte.objects.filter(id_empresa=empresa, reporte=prev_r):
                    suscs_r.append(
                        {
                            "id_suscripcion": str(s_prev.pk),
                            "nombre": s_prev.nombre,
                            "frecuencia": s_prev.frecuencia,
                            "hora_envio": s_prev.hora_envio,
                            "minuto_envio": s_prev.minuto_envio,
                            "dia_semana": s_prev.dia_semana,
                            "dia_mes": s_prev.dia_mes,
                            "formato": s_prev.formato,
                            "parametros_valores": dict(s_prev.parametros_valores or {}),
                            "destinatarios_emails": list(s_prev.destinatarios_emails or []),
                            "enviar_si_vacio": bool(s_prev.enviar_si_vacio),
                            "activo": bool(s_prev.activo),
                        }
                    )
            reportes_previos.append(
                {
                    "codigo": codigo_r,
                    "existed": prev_r is not None,
                    "nombre": prev_r.nombre if prev_r is not None else "",
                    "descripcion": prev_r.descripcion if prev_r is not None else "",
                    "categoria": prev_r.categoria if prev_r is not None else "GENERAL",
                    "modelo_base": prev_r.modelo_base if prev_r is not None else "",
                    "definicion_json": deepcopy(prev_r.definicion_json or {}) if prev_r is not None else {},
                    "formato_defecto": prev_r.formato_defecto if prev_r is not None else "XLSX",
                    "orientacion_pdf": prev_r.orientacion_pdf if prev_r is not None else "AUTO",
                    "activo": bool(prev_r.activo) if prev_r is not None else False,
                    "suscripciones": suscs_r,
                }
            )

        actor = usuario or prop.aprobado_por or prop.solicitado_por
        res_ap = aplicar_config(merged, empresa, usuario=actor)
        snapshot["nueva_version"] = res_ap.get("version")
        snapshot["estados_previos"] = estados_previos
        snapshot["vistas_previas"] = vistas_previas
        snapshot["reportes_previos"] = reportes_previos

    elif prop.nivel == "L0":
        from apps.configuracion_motor.models import ParametroSistema  # noqa: PLC0415
        from apps.core.services_onboarding import OnboardingError, validar_modulos_contra_plan  # noqa: PLC0415

        mod_add = [str(m).strip() for m in (prop.propuesta_json.get("modulos_agregar") or []) if str(m).strip()]
        mod_rem = {str(m).strip() for m in (prop.propuesta_json.get("modulos_remover") or []) if str(m).strip()}
        actuales = list(getattr(empresa, "modulos_activos", None) or [])
        nuevos_mod = [m for m in actuales if m not in mod_rem]
        for m in mod_add:
            if m not in nuevos_mod:
                nuevos_mod.append(m)
        if mod_add or mod_rem:
            try:
                nuevos_mod = validar_modulos_contra_plan(empresa, nuevos_mod)
            except OnboardingError as exc:
                raise StudioError(str(exc)) from exc
            empresa.modulos_activos = nuevos_mod
            empresa.save(update_fields=["modulos_activos"])

        params_previos: list[dict[str, Any]] = []
        for p_item in prop.propuesta_json.get("parametros") or []:
            clave = str(p_item.get("clave") or p_item.get("codigo_parametro") or "").strip()[:50]
            valor = str(p_item.get("valor") or p_item.get("valor_parametro") or "")
            if not clave:
                continue
            prev_p = ParametroSistema.objects.filter(id_empresa=empresa, codigo_parametro=clave).first()
            params_previos.append(
                {
                    "clave": clave,
                    "existed": prev_p is not None,
                    "valor_previo": prev_p.valor_parametro if prev_p is not None else None,
                }
            )
            ParametroSistema.objects.update_or_create(
                id_empresa=empresa,
                codigo_parametro=clave,
                defaults={
                    "nombre_parametro": str(p_item.get("nombre") or clave)[:100],
                    "valor_parametro": valor,
                    "tipo_dato": str(p_item.get("tipo_dato") or "TEXTO"),
                    "activo": True,
                },
            )
        snapshot["parametros_previos"] = params_previos

    elif prop.nivel == "L2":
        from apps.agentes.models import AgenteDefinicion  # noqa: PLC0415

        ag_data = (
            prop.propuesta_json.get("agente")
            if isinstance(prop.propuesta_json.get("agente"), dict)
            else prop.propuesta_json
        )
        codigo = str(ag_data.get("codigo") or f"l2_{prop.id_propuesta.hex[:8]}").strip().lower()
        prev_ag = AgenteDefinicion.objects.filter(id_empresa=empresa, codigo=codigo).first()
        snapshot["agente_previo"] = (
            {
                "existed": True,
                "codigo": prev_ag.codigo,
                "nombre": prev_ag.nombre,
                "descripcion": prev_ag.descripcion,
                "instrucciones": prev_ag.instrucciones,
                "tools_mcp_permitidas": prev_ag.tools_mcp_permitidas,
                "nivel_autonomia": prev_ag.nivel_autonomia,
                "activo": prev_ag.activo,
            }
            if prev_ag is not None
            else {"existed": False, "codigo": codigo}
        )
        AgenteDefinicion.objects.update_or_create(
            id_empresa=empresa,
            codigo=codigo,
            defaults={
                "nombre": str(ag_data.get("nombre") or prop.titulo)[:120],
                "descripcion": str(ag_data.get("descripcion") or prop.resumen_preview),
                "instrucciones": str(ag_data.get("instrucciones") or prop.prompt_usuario),
                "tools_mcp_permitidas": list(ag_data.get("tools_mcp_permitidas") or []),
                "nivel_autonomia": str(ag_data.get("nivel_autonomia") or "SUGERENCIA"),
                "trigger_tipo": str(ag_data.get("trigger_tipo") or "CONVERSACIONAL"),
                "activo": True,
                "creado_por": usuario if getattr(usuario, "is_authenticated", False) else None,
            },
        )

    prop.snapshot_previo = snapshot
    prop.estado = "APLICADA"
    prop.fecha_aplicacion = timezone.now()
    prop.save(update_fields=["snapshot_previo", "estado", "fecha_aplicacion"])
    return prop


@transaction.atomic
def revertir_propuesta(propuesta: PropuestaCambioERP) -> PropuestaCambioERP:
    """Rollback en 1 clic (R-PROD-4): restaura el ``snapshot_previo`` de una propuesta aplicada."""
    prop = PropuestaCambioERP.objects.select_for_update().get(pk=propuesta.pk)
    if prop.estado != "APLICADA":
        raise StudioError(f"Solo se pueden revertir propuestas en estado APLICADA (actual: {prop.estado}).")

    empresa = prop.id_empresa
    snap = prop.snapshot_previo if isinstance(prop.snapshot_previo, dict) else {}

    if prop.nivel in ("L1", "L3"):
        from .models import EstadoPersonalizado, ReporteDinamico, SuscripcionReporte, VistaPersonalizada  # noqa: PLC0415

        prev_cfg_id = snap.get("config_activa_id")
        PersonalizacionConfig.objects.filter(id_empresa=empresa, activo=True).update(activo=False)
        if prev_cfg_id:
            PersonalizacionConfig.objects.filter(id_empresa=empresa, pk=uuid.UUID(str(prev_cfg_id))).update(
                activo=True
            )
        for e_prev in snap.get("estados_previos") or []:
            modelo_e = e_prev.get("modelo")
            nombre_e = e_prev.get("nombre")
            if not modelo_e or not nombre_e:
                continue
            if e_prev.get("existed"):
                EstadoPersonalizado.objects.filter(id_empresa=empresa, modelo=modelo_e, nombre=nombre_e).update(
                    etiqueta=e_prev.get("etiqueta") or nombre_e,
                    activo=bool(e_prev.get("activo", True)),
                )
            else:
                EstadoPersonalizado.objects.filter(id_empresa=empresa, modelo=modelo_e, nombre=nombre_e).update(
                    activo=False
                )

        for v_prev in snap.get("vistas_previas") or []:
            entidad_v = v_prev.get("entidad")
            if not entidad_v:
                continue
            if v_prev.get("existed"):
                VistaPersonalizada.objects.filter(id_empresa=empresa, entidad=entidad_v).update(
                    columnas=list(v_prev.get("columnas") or []),
                    filtros=dict(v_prev.get("filtros") or {}),
                    activo=bool(v_prev.get("activo", True)),
                )
            else:
                VistaPersonalizada.objects.filter(id_empresa=empresa, entidad=entidad_v).update(activo=False)

        for r_prev in snap.get("reportes_previos") or []:
            codigo_r = r_prev.get("codigo")
            if not codigo_r:
                continue
            rep_actual = ReporteDinamico.objects.filter(id_empresa=empresa, codigo=codigo_r).first()
            if r_prev.get("existed") and rep_actual is not None:
                ReporteDinamico.objects.filter(pk=rep_actual.pk, id_empresa=empresa).update(
                    nombre=r_prev.get("nombre") or rep_actual.nombre,
                    descripcion=r_prev.get("descripcion") or "",
                    categoria=r_prev.get("categoria") or "GENERAL",
                    modelo_base=r_prev.get("modelo_base") or rep_actual.modelo_base,
                    definicion_json=dict(r_prev.get("definicion_json") or {}),
                    formato_defecto=r_prev.get("formato_defecto") or "XLSX",
                    orientacion_pdf=r_prev.get("orientacion_pdf") or "AUTO",
                    activo=bool(r_prev.get("activo", True)),
                )
                ids_prev_susc = {
                    uuid.UUID(str(s["id_suscripcion"]))
                    for s in (r_prev.get("suscripciones") or [])
                    if s.get("id_suscripcion")
                }
                SuscripcionReporte.objects.filter(id_empresa=empresa, reporte=rep_actual).exclude(
                    pk__in=ids_prev_susc
                ).update(activo=False)
                for s_prev in r_prev.get("suscripciones") or []:
                    if s_prev.get("id_suscripcion"):
                        SuscripcionReporte.objects.filter(
                            id_empresa=empresa,
                            pk=uuid.UUID(str(s_prev["id_suscripcion"])),
                        ).update(
                            nombre=s_prev.get("nombre") or "Suscripción",
                            frecuencia=s_prev.get("frecuencia") or "SEMANAL",
                            hora_envio=int(s_prev.get("hora_envio", 8)),
                            minuto_envio=int(s_prev.get("minuto_envio", 0)),
                            dia_semana=s_prev.get("dia_semana"),
                            dia_mes=s_prev.get("dia_mes"),
                            formato=s_prev.get("formato") or "XLSX",
                            parametros_valores=dict(s_prev.get("parametros_valores") or {}),
                            destinatarios_emails=list(s_prev.get("destinatarios_emails") or []),
                            enviar_si_vacio=bool(s_prev.get("enviar_si_vacio", False)),
                            activo=bool(s_prev.get("activo", True)),
                        )
            elif rep_actual is not None:
                SuscripcionReporte.objects.filter(id_empresa=empresa, reporte=rep_actual).update(activo=False)
                ReporteDinamico.objects.filter(pk=rep_actual.pk, id_empresa=empresa).update(activo=False)

    elif prop.nivel == "L0":
        from apps.configuracion_motor.models import ParametroSistema  # noqa: PLC0415

        if "modulos_activos" in snap:
            empresa.modulos_activos = list(snap.get("modulos_activos") or [])
            empresa.save(update_fields=["modulos_activos"])
        for p_prev in snap.get("parametros_previos") or []:
            clave = p_prev.get("clave")
            if not clave:
                continue
            if p_prev.get("existed"):
                ParametroSistema.objects.filter(id_empresa=empresa, codigo_parametro=clave).update(
                    valor_parametro=p_prev.get("valor_previo") or ""
                )
            else:
                ParametroSistema.objects.filter(id_empresa=empresa, codigo_parametro=clave).delete()

    elif prop.nivel == "L2":
        from apps.agentes.models import AgenteDefinicion  # noqa: PLC0415

        ag_prev = snap.get("agente_previo") or {}
        codigo = ag_prev.get("codigo")
        if codigo:
            if ag_prev.get("existed"):
                AgenteDefinicion.objects.filter(id_empresa=empresa, codigo=codigo).update(
                    nombre=ag_prev.get("nombre", codigo),
                    descripcion=ag_prev.get("descripcion", ""),
                    instrucciones=ag_prev.get("instrucciones", ""),
                    tools_mcp_permitidas=ag_prev.get("tools_mcp_permitidas") or [],
                    nivel_autonomia=ag_prev.get("nivel_autonomia", "SUGERENCIA"),
                    activo=bool(ag_prev.get("activo", True)),
                )
            else:
                AgenteDefinicion.objects.filter(id_empresa=empresa, codigo=codigo).update(activo=False)

    prop.estado = "REVERTIDA"
    prop.fecha_reversion = timezone.now()
    prop.save(update_fields=["estado", "fecha_reversion"])
    return prop
