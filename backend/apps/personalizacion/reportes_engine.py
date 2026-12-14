"""
Motor Universal Declarativo de Reportes Dinámicos IA (Plan 12 Ola D).

Provee:
  1. Whitelist estricta de modelos y campos (``MODELOS_REPORTE_PERMITIDOS``), con bloqueo
     explícito de modelos y substrings sensibles (``password``, ``token``, ``secret``,
     ``hash``, ``api_key``, ``private_key``, ``credenciales``, ``pin_portal``) incluso a
     través de relaciones ``__`` (máx. profundidad 2).
  2. Verificación obligatoria de permisos RBAC ``VER`` sobre el módulo requerido +
     intersección con ``empresa_tiene_modulo_activo`` + doble cinturón multi-tenant
     (``rls_tenant_context`` + filtro ORM explícito por tenant).
  3. Evaluador cerrado de fórmulas aritméticas ``ast.parse(..., mode="eval")`` (JAMÁS
     ``eval`` ni ``exec``) con protección contra división por cero -> ``0.00``.
  4. 18+ presets relativos de fecha en la zona horaria de la empresa.
  5. Ejecución ORM con agrupaciones de hasta 2 niveles, subtotales por grupo, totales
     generales y caché de vista previa invalidable al editar el reporte.
  6. Catálogo de 6 plantillas ejecutivas listas para sembrar en 1 clic.
"""

from __future__ import annotations

import ast
import calendar
from collections import OrderedDict
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import json
import logging
import math
import re
from typing import Any
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.apps import apps
from django.conf import settings
from django.core.cache import cache
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core import rls
from apps.core.exceptions import DomainError
from apps.core.permissions import empresa_tiene_modulo_activo
from apps.core.services_rbac import verificar_acceso

logger = logging.getLogger("omni.personalizacion.reportes_engine")


class ReporteError(DomainError):
    """Error base del motor declarativo de reportes dinámicos."""


class ReporteDefinicionInvalidaError(ReporteError):
    """Definición declarativa inválida, modelo/campo fuera de whitelist o fórmula insegura."""


class ReporteAccesoDenegadoError(ReporteError):
    """El usuario o la empresa no posee acceso al módulo requerido por el reporte."""


# ── 1. Whitelist de Modelos y Reglas Anti-Fuga de Campos Sensibles ───────────

MODELOS_REPORTE_PERMITIDOS: dict[str, dict[str, str]] = {
    "ventas.FacturaFiscal": {
        "etiqueta": "Facturas Fiscales de Venta",
        "categoria": "VENTAS",
        "modulo_requerido": "ventas",
        "rbac_modulo": "ventas",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_emision",
    },
    "ventas.Pedido": {
        "etiqueta": "Pedidos de Venta",
        "categoria": "VENTAS",
        "modulo_requerido": "ventas",
        "rbac_modulo": "ventas",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_pedido",
    },
    "cuentas_por_cobrar.CuentaPorCobrar": {
        "etiqueta": "Cuentas por Cobrar (CxC)",
        "categoria": "CXC",
        "modulo_requerido": "cobranza",
        "rbac_modulo": "ventas",
        "campo_tenant": "empresa",
        "campo_fecha_defecto": "fecha_emision",
    },
    "cuentas_por_pagar.CuentaPorPagar": {
        "etiqueta": "Cuentas por Pagar (CxP)",
        "categoria": "COMPRAS",
        "modulo_requerido": "compras",
        "rbac_modulo": "compras",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_emision",
    },
    "finanzas.Pago": {
        "etiqueta": "Pagos y Cobros de Tesorería",
        "categoria": "FINANZAS",
        "modulo_requerido": "finanzas",
        "rbac_modulo": "finanzas",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_pago",
    },
    "inventario.Producto": {
        "etiqueta": "Catálogo y Valorización de Productos",
        "categoria": "INVENTARIO",
        "modulo_requerido": "inventario",
        "rbac_modulo": "inventario",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_creacion",
    },
    "inventario.MovimientoInventario": {
        "etiqueta": "Movimientos de Inventario (Kardex)",
        "categoria": "INVENTARIO",
        "modulo_requerido": "inventario",
        "rbac_modulo": "inventario",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_hora_movimiento",
    },
    "compras.FacturaCompra": {
        "etiqueta": "Facturas de Compra",
        "categoria": "COMPRAS",
        "modulo_requerido": "compras",
        "rbac_modulo": "compras",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_emision",
    },
    "compras.OrdenCompra": {
        "etiqueta": "Órdenes de Compra",
        "categoria": "COMPRAS",
        "modulo_requerido": "compras",
        "rbac_modulo": "compras",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_orden",
    },
    "fiscal.ComprobanteRetencionIVA": {
        "etiqueta": "Comprobantes de Retención IVA",
        "categoria": "FISCAL",
        "modulo_requerido": "fiscal",
        "rbac_modulo": "fiscal",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_emision",
    },
    "fiscal.ComprobanteRetencionISLR": {
        "etiqueta": "Comprobantes de Retención ISLR",
        "categoria": "FISCAL",
        "modulo_requerido": "fiscal",
        "rbac_modulo": "fiscal",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_emision",
    },
    "fiscal.ComprobanteRetencionMunicipal": {
        "etiqueta": "Comprobantes de Retención Municipal (IAE)",
        "categoria": "FISCAL",
        "modulo_requerido": "fiscal",
        "rbac_modulo": "fiscal",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_emision",
    },
    "despacho.RutaDespacho": {
        "etiqueta": "Rutas de Despacho TMS",
        "categoria": "DESPACHO",
        "modulo_requerido": "despacho",
        "rbac_modulo": "despacho",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_ruta",
    },
    "crm.Cliente": {
        "etiqueta": "Maestro de Clientes CRM",
        "categoria": "VENTAS",
        "modulo_requerido": "crm",
        "rbac_modulo": "crm",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_creacion",
    },
    "proveedores.Proveedor": {
        "etiqueta": "Maestro de Proveedores",
        "categoria": "COMPRAS",
        "modulo_requerido": "proveedores",
        "rbac_modulo": "compras",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_creacion",
    },
    "gastos.Gasto": {
        "etiqueta": "Gastos Operativos",
        "categoria": "FINANZAS",
        "modulo_requerido": "gastos",
        "rbac_modulo": "finanzas",
        "campo_tenant": "id_empresa",
        "campo_fecha_defecto": "fecha_gasto",
    },
}

_MODELOS_RELACIONADOS_PROHIBIDOS = frozenset(
    {
        "core.Empresa",
        "core.CapabilityToken",
        "agentes.ProveedorLLMEmpresa",
        "rrhh.Empleado",
        "rrhh.Cargo",
        "nomina.Nomina",
        "nomina.ProcesoNomina",
    }
)

_PREFIJOS_APP_RELACIONADA_PROHIBIDOS: tuple[str, ...] = (
    "nomina.",
    "rrhh.",
    "agentes.",
    "integration_hub.",
    "personalizacion.",
    "saas.",
    "auditoria.",
)

_CAMPOS_USUARIOS_PERMITIDOS = frozenset({"username", "first_name", "last_name", "email"})

_SUBSTRINGS_CAMPOS_SENSIBLES: tuple[str, ...] = (
    "password",
    "token",
    "secret",
    "hash",
    "api_key",
    "private_key",
    "credenciales",
    "pin_portal",
)

_CAMPOS_CRUDOS_BLOQUEADOS = frozenset(
    {
        "documento_json",
        "geometria_ruta_cache",
        "alertas_cumplimiento",
        "adjunto",
        "intentos_fallidos_pin",
        "bloqueado_pin_hasta",
    }
)

_IDENT_SEGMENT_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

TIPOS_FORMATO_VALIDOS = frozenset({"texto", "numero", "moneda", "porcentaje", "fecha", "booleano"})
AGREGACIONES_VALIDAS = frozenset({"ninguna", "suma", "promedio", "conteo", "min", "max"})
TIPOS_PARAMETRO_VALIDOS = frozenset(
    {"fecha", "rango_fechas", "preset_fecha", "texto", "numero", "booleano", "seleccion", "uuid"}
)
OPERADORES_FILTRO_VALIDOS = frozenset({"eq", "neq", "gt", "gte", "lt", "lte", "icontains", "in", "between", "isnull"})

MAX_PROFUNDIDAD_RELACIONAL = 2  # ej. id_pedido_origen__id_vendedor__username (2 saltos -> 3 segmentos)
MAX_COLUMNAS = 40
MAX_PARAMETROS = 20
MAX_FILTROS_FIJOS = 25
MAX_AGRUPACIONES = 2
MAX_ORDENAMIENTO = 5
MAX_LIMITE_FILAS = 10000
DEFAULT_LIMITE_FILAS = 1000
PREVIEW_CACHE_TTL_SECONDS = 60

_PAIS_TIMEZONE_MAP: dict[str, str] = {
    "VE": "America/Caracas",
    "CO": "America/Bogota",
    "MX": "America/Mexico_City",
    "CL": "America/Santiago",
    "PE": "America/Lima",
    "AR": "America/Argentina/Buenos_Aires",
    "ES": "Europe/Madrid",
    "US": "America/New_York",
}


def _tiene_substring_sensible(segmento: str) -> bool:
    low = segmento.lower()
    return any(sub in low for sub in _SUBSTRINGS_CAMPOS_SENSIBLES)


def _es_modelo_relacionado_prohibido(rel_label: str) -> bool:
    return rel_label in _MODELOS_RELACIONADOS_PROHIBIDOS or rel_label.startswith(_PREFIJOS_APP_RELACIONADA_PROHIBIDOS)


def _validar_texto_limpio(valor: Any, etiqueta: str, *, max_len: int = 200) -> str:
    if not isinstance(valor, str):
        raise ReporteDefinicionInvalidaError(f"{etiqueta} debe ser una cadena de texto.")
    if _CONTROL_CHARS_RE.search(valor):
        raise ReporteDefinicionInvalidaError(f"{etiqueta} contiene caracteres de control no permitidos.")
    limpio = valor.strip()
    if not limpio:
        raise ReporteDefinicionInvalidaError(f"{etiqueta} no puede estar vacío.")
    if len(limpio) > max_len:
        raise ReporteDefinicionInvalidaError(f"{etiqueta} excede la longitud máxima de {max_len} caracteres.")
    return limpio


def obtener_modelo_permitido(modelo_base: str) -> tuple[type[models.Model], dict[str, str]]:
    clave = str(modelo_base or "").strip()
    spec = MODELOS_REPORTE_PERMITIDOS.get(clave)
    if spec is None:
        raise ReporteDefinicionInvalidaError(
            f"El modelo_base '{clave}' no está permitido en el motor de reportes. "
            f"Modelos permitidos: {sorted(MODELOS_REPORTE_PERMITIDOS.keys())}"
        )
    return apps.get_model(clave), spec


def resolver_campo_orm_seguro(
    model_cls: type[models.Model],
    ruta_campo: str,
) -> tuple[models.Field, list[str]]:
    """
    Valida una ruta ORM ``campo`` o ``rel__campo`` o ``rel1__rel2__campo`` (profundidad <= 2).

    Bloquea:
      - Segmentos con caracteres fuera de ``[a-z0-9_]`` o doble guion bajo vacío.
      - Cualquier segmento con substrings sensibles (``password``, ``token``, ``secret``,
        ``hash``, ``api_key``, ``private_key``, ``credenciales``, ``pin_portal``).
      - Relaciones inversas o M2M (únicamente relaciones forward ``many_to_one`` / ``one_to_one``).
      - Modelos relacionados prohibidos (``CapabilityToken``, ``ProveedorLLMEmpresa``).
      - Campos JSON/binarios internos bloqueados.
    """
    if not isinstance(ruta_campo, str) or not ruta_campo.strip():
        raise ReporteDefinicionInvalidaError("La ruta de campo no puede estar vacía.")
    ruta = ruta_campo.strip()
    if _CONTROL_CHARS_RE.search(ruta) or "___" in ruta or ruta.startswith("_") or ruta.endswith("_"):
        raise ReporteDefinicionInvalidaError(f"Ruta de campo inválida: '{ruta}'.")

    segmentos = ruta.split("__")
    if len(segmentos) > MAX_PROFUNDIDAD_RELACIONAL + 1:
        raise ReporteDefinicionInvalidaError(
            f"La ruta '{ruta}' excede la profundidad relacional máxima permitida ({MAX_PROFUNDIDAD_RELACIONAL})."
        )

    actual_model = model_cls
    relaciones_recorridas: list[str] = []

    for idx, seg in enumerate(segmentos):
        if not _IDENT_SEGMENT_RE.match(seg):
            raise ReporteDefinicionInvalidaError(f"Identificador de campo inválido '{seg}' en '{ruta}'.")
        if _tiene_substring_sensible(seg):
            raise ReporteDefinicionInvalidaError(
                f"Acceso bloqueado por seguridad: el campo '{ruta}' contiene un atributo sensible restringido."
            )
        if seg in _CAMPOS_CRUDOS_BLOQUEADOS:
            raise ReporteDefinicionInvalidaError(
                f"El campo interno '{seg}' no está disponible para exposición en reportes."
            )

        concrete_fields_seq: Any = getattr(actual_model._meta, "concrete_fields", ())
        concrete_map = {f.name: f for f in concrete_fields_seq}
        field = concrete_map.get(seg)
        if field is None:
            raise ReporteDefinicionInvalidaError(
                f"El campo '{seg}' no existe como atributo directo permitido en '{actual_model._meta.label}'."
            )

        es_ultimo = idx == len(segmentos) - 1
        if not es_ultimo:
            if not (field.is_relation and (field.many_to_one or field.one_to_one) and field.related_model is not None):
                raise ReporteDefinicionInvalidaError(
                    f"El segmento '{seg}' en '{ruta}' no es una relación directa permitida."
                )
            rel_label = field.related_model._meta.label
            if _es_modelo_relacionado_prohibido(rel_label):
                raise ReporteDefinicionInvalidaError(
                    f"Acceso bloqueado: el modelo relacionado '{rel_label}' es confidencial o requiere permiso dedicado."
                )
            if rel_label == "core.Usuarios" and idx < len(segmentos) - 2:
                raise ReporteDefinicionInvalidaError(
                    "Acceso bloqueado: no se permite atravesar saltos adicionales a través de 'core.Usuarios'."
                )
            relaciones_recorridas.append(seg)
            actual_model = field.related_model
        else:
            if field.is_relation:
                raise ReporteDefinicionInvalidaError(
                    f"El campo final '{ruta}' es una relación; especifique un atributo escalar (ej. '{ruta}__nombre')."
                )
            if actual_model._meta.label == "core.Usuarios" and seg not in _CAMPOS_USUARIOS_PERMITIDOS:
                raise ReporteDefinicionInvalidaError(
                    f"Acceso bloqueado: el atributo '{seg}' de 'core.Usuarios' no está permitido en reportes."
                )
            if isinstance(field, (models.BinaryField, models.FileField, models.JSONField)):
                raise ReporteDefinicionInvalidaError(
                    f"El campo '{ruta}' es binario/archivo/JSON crudo y no es exportable en reportes tabulares."
                )
            return field, relaciones_recorridas

    raise ReporteDefinicionInvalidaError(f"No se pudo resolver el campo '{ruta}'.")


def _inferir_tipo_formato(django_field: models.Field) -> str:
    internal = django_field.get_internal_type()
    if internal == "BooleanField":
        return "booleano"
    if internal in ("DateField", "DateTimeField"):
        return "fecha"
    if internal == "DecimalField":
        return "moneda"
    if internal in (
        "IntegerField",
        "BigIntegerField",
        "SmallIntegerField",
        "PositiveIntegerField",
        "PositiveSmallIntegerField",
        "PositiveBigIntegerField",
        "FloatField",
    ):
        return "numero"
    return "texto"


def listar_catalogo_modelos_reporte(empresa: Any = None, usuario: Any = None) -> list[dict[str, Any]]:
    """
    Devuelve el catálogo de modelos permitidos y sus campos escalares/relaciones seguras
    para alimentar el constructor visual de Reportes Dinámicos en el frontend.
    """
    catalogo: list[dict[str, Any]] = []
    for clave, spec in MODELOS_REPORTE_PERMITIDOS.items():
        if empresa is not None and not empresa_tiene_modulo_activo(empresa, spec["modulo_requerido"]):
            continue
        if (
            empresa is not None
            and usuario is not None
            and getattr(usuario, "is_authenticated", False)
            and not verificar_acceso(usuario, empresa, spec["rbac_modulo"], "VER").get("permitido", False)
        ):
            continue

        model_cls = apps.get_model(clave)
        campos_disponibles: list[dict[str, str]] = []
        for f in model_cls._meta.concrete_fields:
            if _tiene_substring_sensible(f.name) or f.name in _CAMPOS_CRUDOS_BLOQUEADOS:
                continue
            if not f.is_relation:
                if isinstance(f, (models.BinaryField, models.FileField, models.JSONField)):
                    continue
                campos_disponibles.append(
                    {
                        "campo": f.name,
                        "etiqueta": str(getattr(f, "verbose_name", f.name) or f.name).capitalize(),
                        "tipo_formato": _inferir_tipo_formato(f),
                    }
                )
            elif (f.many_to_one or f.one_to_one) and f.related_model is not None:
                rel_model = f.related_model
                rel_label = rel_model._meta.label
                if _es_modelo_relacionado_prohibido(rel_label):
                    continue
                for rf in rel_model._meta.concrete_fields:
                    if (
                        rf.is_relation
                        or rf.primary_key
                        or _tiene_substring_sensible(rf.name)
                        or rf.name in _CAMPOS_CRUDOS_BLOQUEADOS
                        or isinstance(rf, (models.BinaryField, models.FileField, models.JSONField))
                        or (rel_label == "core.Usuarios" and rf.name not in _CAMPOS_USUARIOS_PERMITIDOS)
                    ):
                        continue
                    campos_disponibles.append(
                        {
                            "campo": f"{f.name}__{rf.name}",
                            "etiqueta": f"{f.name.removeprefix('id_').replace('_', ' ').title()} · {rf.name.replace('_', ' ').title()}",
                            "tipo_formato": _inferir_tipo_formato(rf),
                        }
                    )

        catalogo.append(
            {
                "modelo_base": clave,
                "etiqueta": spec["etiqueta"],
                "categoria": spec["categoria"],
                "modulo_requerido": spec["modulo_requerido"],
                "campo_fecha_defecto": spec["campo_fecha_defecto"],
                "campos": campos_disponibles,
            }
        )
    return catalogo


# ── 2. Evaluador Cerrado AST para Fórmulas Aritméticas (CERO eval/exec) ──────

MAX_FORMULA_LEN = 300
MAX_AST_NODES = 64


def validar_formula_ast(formula: str, columnas_numericas_permitidas: set[str]) -> ast.Expression:
    """
    Parsea y valida estáticamente una expresión aritmética cerrada usando ``ast.parse(..., mode="eval")``.
    Solo permite ``BinOp(Add, Sub, Mult, Div)``, ``UnaryOp(USub, UAdd)``, ``Constant(int/float)`` y ``Name(col_id)``.
    """
    if not isinstance(formula, str) or not formula.strip():
        raise ReporteDefinicionInvalidaError("La fórmula calculada no puede estar vacía.")
    expr = formula.strip()
    if len(expr) > MAX_FORMULA_LEN or _CONTROL_CHARS_RE.search(expr):
        raise ReporteDefinicionInvalidaError(
            "La fórmula calculada excede la longitud máxima o contiene caracteres inválidos."
        )

    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ReporteDefinicionInvalidaError(f"Sintaxis inválida en formula_ast '{expr}': {exc.msg}") from exc

    nodos = list(ast.walk(tree))
    if len(nodos) > MAX_AST_NODES:
        raise ReporteDefinicionInvalidaError("La fórmula calculada excede la complejidad máxima permitida.")

    for node in nodos:
        if isinstance(node, ast.Expression):
            continue
        if isinstance(node, ast.Load):
            continue
        if isinstance(node, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.USub, ast.UAdd)):
            continue
        if isinstance(node, ast.BinOp):
            if not isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
                raise ReporteDefinicionInvalidaError(
                    f"Operador binario no permitido en formula_ast: '{type(node.op).__name__}'."
                )
            continue
        if isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, (ast.USub, ast.UAdd)):
                raise ReporteDefinicionInvalidaError(
                    f"Operador unario no permitido en formula_ast: '{type(node.op).__name__}'."
                )
            continue
        if isinstance(node, ast.Constant):
            val = node.value
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise ReporteDefinicionInvalidaError("Solo se permiten constantes numéricas en formula_ast.")
            if isinstance(val, float) and not math.isfinite(val):
                raise ReporteDefinicionInvalidaError("Constante numérica no finita en formula_ast.")
            continue
        if isinstance(node, ast.Name):
            if node.id not in columnas_numericas_permitidas:
                raise ReporteDefinicionInvalidaError(
                    f"Identificador '{node.id}' en formula_ast no corresponde a una columna numérica previa del reporte. "
                    f"Disponibles: {sorted(columnas_numericas_permitidas)}"
                )
            continue
        raise ReporteDefinicionInvalidaError(f"Construcción AST prohibida en formula_ast: '{type(node).__name__}'.")

    return tree


def _a_decimal_seguro(val: Any) -> Decimal:
    if val is None or isinstance(val, bool) or val == "":
        return Decimal("0")
    if isinstance(val, Decimal):
        return val if val.is_finite() else Decimal("0")
    if isinstance(val, int):
        return Decimal(val)
    if isinstance(val, float):
        return Decimal(str(val)) if math.isfinite(val) else Decimal("0")
    try:
        d = Decimal(str(val))
        return d if d.is_finite() else Decimal("0")
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def evaluar_formula_ast(tree: ast.Expression, contexto_fila: dict[str, Decimal]) -> Decimal:
    """Evalúa recursivamente el árbol AST validado con protección contra división por cero -> ``Decimal('0.00')``."""

    def _eval_node(node: ast.AST) -> Decimal:
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, ast.Constant):
            return _a_decimal_seguro(node.value)
        if isinstance(node, ast.Name):
            return _a_decimal_seguro(contexto_fila.get(node.id, Decimal("0")))
        if isinstance(node, ast.UnaryOp):
            operand = _eval_node(node.operand)
            if isinstance(node.op, ast.USub):
                return -operand
            return operand
        if isinstance(node, ast.BinOp):
            izq = _eval_node(node.left)
            der = _eval_node(node.right)
            if isinstance(node.op, ast.Add):
                return izq + der
            if isinstance(node.op, ast.Sub):
                return izq - der
            if isinstance(node.op, ast.Mult):
                return izq * der
            if isinstance(node.op, ast.Div):
                if der == Decimal("0"):
                    return Decimal("0.00")
                return izq / der
        raise ReporteDefinicionInvalidaError(f"Nodo AST inesperado: {type(node).__name__}")

    try:
        resultado = _eval_node(tree)
        if not resultado.is_finite():
            return Decimal("0.00")
        return resultado.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ZeroDivisionError, OverflowError):
        return Decimal("0.00")


# ── 3. Zona Horaria de Empresa y 18+ Presets Relativos de Fecha ──────────────


def obtener_zona_horaria_empresa(empresa: Any = None) -> ZoneInfo:
    tz_name = str(getattr(settings, "TIME_ZONE", "America/Caracas") or "America/Caracas")
    if empresa is not None:
        pais = str(getattr(empresa, "pais_codigo_iso", "") or "").strip().upper()[:2]
        if pais in _PAIS_TIMEZONE_MAP:
            tz_name = _PAIS_TIMEZONE_MAP[pais]
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def fecha_hoy_empresa(empresa: Any = None, *, referencia: datetime | None = None) -> date:
    ahora = referencia if referencia is not None else timezone.now()
    tz = obtener_zona_horaria_empresa(empresa)
    if timezone.is_naive(ahora):
        ahora = timezone.make_aware(ahora, tz)
    return ahora.astimezone(tz).date()


def _ultimo_dia_mes(anio: int, mes: int) -> date:
    return date(anio, mes, calendar.monthrange(anio, mes)[1])


def _mes_anterior(hoy: date) -> tuple[int, int]:
    if hoy.month == 1:
        return hoy.year - 1, 12
    return hoy.year, hoy.month - 1


PRESETS_FECHA_CANONICOS: tuple[dict[str, str], ...] = (
    {"codigo": "hoy", "etiqueta": "Hoy"},
    {"codigo": "ayer", "etiqueta": "Ayer"},
    {"codigo": "esta_semana", "etiqueta": "Esta semana"},
    {"codigo": "semana_anterior", "etiqueta": "Semana anterior"},
    {"codigo": "ultimos_7_dias", "etiqueta": "Últimos 7 días"},
    {"codigo": "ultimos_15_dias", "etiqueta": "Últimos 15 días"},
    {"codigo": "ultimos_30_dias", "etiqueta": "Últimos 30 días"},
    {"codigo": "ultimos_90_dias", "etiqueta": "Últimos 90 días"},
    {"codigo": "ultimos_180_dias", "etiqueta": "Últimos 180 días"},
    {"codigo": "este_mes", "etiqueta": "Este mes completo"},
    {"codigo": "mes_a_la_fecha", "etiqueta": "Mes a la fecha (MTD)"},
    {"codigo": "mes_anterior", "etiqueta": "Mes anterior completo"},
    {"codigo": "primera_quincena_actual", "etiqueta": "1.ª Quincena del mes actual"},
    {"codigo": "segunda_quincena_actual", "etiqueta": "2.ª Quincena del mes actual"},
    {"codigo": "quincena_anterior", "etiqueta": "Quincena inmediata anterior"},
    {"codigo": "este_trimestre", "etiqueta": "Este trimestre"},
    {"codigo": "trimestre_anterior", "etiqueta": "Trimestre anterior"},
    {"codigo": "este_anio", "etiqueta": "Este año"},
    {"codigo": "anio_anterior", "etiqueta": "Año anterior"},
)

_ALIAS_PRESETS_FECHA: dict[str, str] = {
    "today": "hoy",
    "range_today": "hoy",
    "yesterday": "ayer",
    "range_yesterday": "ayer",
    "current_week": "esta_semana",
    "range_current_week": "esta_semana",
    "prev_week": "semana_anterior",
    "range_prev_week": "semana_anterior",
    "last_7_days": "ultimos_7_dias",
    "last_15_days": "ultimos_15_dias",
    "last_30_days": "ultimos_30_dias",
    "range_last_30": "ultimos_30_dias",
    "last_90_days": "ultimos_90_dias",
    "last_180_days": "ultimos_180_dias",
    "current_month": "este_mes",
    "range_current_month": "este_mes",
    "month_to_date": "mes_a_la_fecha",
    "range_month_to_date": "mes_a_la_fecha",
    "prev_month": "mes_anterior",
    "range_prev_month": "mes_anterior",
    "current_quarter": "este_trimestre",
    "prev_quarter": "trimestre_anterior",
    "current_year": "este_anio",
    "year_to_date": "este_anio",
    "range_year_to_date": "este_anio",
    "prev_year": "anio_anterior",
    "range_prev_year": "anio_anterior",
}


def resolver_preset_fecha(
    preset: str,
    *,
    hoy: date | None = None,
    empresa: Any = None,
) -> tuple[date, date]:
    """Resuelve cualquiera de los 18+ presets relativos (y aliases G360) a ``(fecha_desde, fecha_hasta)``."""
    clave_raw = str(preset or "").strip().lower()
    clave = _ALIAS_PRESETS_FECHA.get(clave_raw, clave_raw)
    ref = hoy if hoy is not None else fecha_hoy_empresa(empresa)

    if clave == "hoy":
        return ref, ref
    if clave == "ayer":
        ayer = ref - timedelta(days=1)
        return ayer, ayer
    if clave == "esta_semana":
        lunes = ref - timedelta(days=ref.weekday())
        return lunes, ref
    if clave == "semana_anterior":
        lunes_prev = ref - timedelta(days=ref.weekday() + 7)
        return lunes_prev, lunes_prev + timedelta(days=6)
    if clave == "ultimos_7_dias":
        return ref - timedelta(days=6), ref
    if clave == "ultimos_15_dias":
        return ref - timedelta(days=14), ref
    if clave == "ultimos_30_dias":
        return ref - timedelta(days=29), ref
    if clave == "ultimos_90_dias":
        return ref - timedelta(days=89), ref
    if clave == "ultimos_180_dias":
        return ref - timedelta(days=179), ref
    if clave == "este_mes":
        return ref.replace(day=1), _ultimo_dia_mes(ref.year, ref.month)
    if clave == "mes_a_la_fecha":
        return ref.replace(day=1), ref
    if clave == "mes_anterior":
        p_anio, p_mes = _mes_anterior(ref)
        return date(p_anio, p_mes, 1), _ultimo_dia_mes(p_anio, p_mes)
    if clave == "primera_quincena_actual":
        return ref.replace(day=1), ref.replace(day=15)
    if clave == "segunda_quincena_actual":
        return ref.replace(day=16), _ultimo_dia_mes(ref.year, ref.month)
    if clave == "quincena_anterior":
        if ref.day <= 15:
            p_anio, p_mes = _mes_anterior(ref)
            return date(p_anio, p_mes, 16), _ultimo_dia_mes(p_anio, p_mes)
        return ref.replace(day=1), ref.replace(day=15)
    if clave == "este_trimestre":
        q_idx = (ref.month - 1) // 3
        mes_ini = q_idx * 3 + 1
        mes_fin = mes_ini + 2
        return date(ref.year, mes_ini, 1), _ultimo_dia_mes(ref.year, mes_fin)
    if clave == "trimestre_anterior":
        q_idx = (ref.month - 1) // 3
        if q_idx == 0:
            return date(ref.year - 1, 10, 1), date(ref.year - 1, 12, 31)
        mes_ini = (q_idx - 1) * 3 + 1
        mes_fin = mes_ini + 2
        return date(ref.year, mes_ini, 1), _ultimo_dia_mes(ref.year, mes_fin)
    if clave == "este_anio":
        return date(ref.year, 1, 1), date(ref.year, 12, 31)
    if clave == "anio_anterior":
        return date(ref.year - 1, 1, 1), date(ref.year - 1, 12, 31)

    codigos_validos = [p["codigo"] for p in PRESETS_FECHA_CANONICOS]
    raise ReporteDefinicionInvalidaError(f"Preset de fecha desconocido '{preset}'. Válidos: {codigos_validos}")


# ── 4. Validación Estricta del Esquema Declarativo definicion_json ───────────


def _clave_columna_ast(campo: str, alias: str | None = None) -> str:
    if alias and _IDENT_SEGMENT_RE.match(alias):
        return alias
    normalizada = re.sub(r"[^a-z0-9_]+", "_", campo.lower()).strip("_")
    if not normalizada or normalizada[0].isdigit():
        normalizada = f"col_{normalizada}"
    return normalizada[:64]


def validar_definicion_reporte(modelo_base: str, definicion: dict[str, Any]) -> dict[str, Any]:
    """
    Valida y normaliza un ``definicion_json`` completo contra la whitelist de ``modelo_base``.
    Retorna un diccionario canónico limpio listo para persistir o ejecutar.
    """
    model_cls, _spec = obtener_modelo_permitido(modelo_base)
    if not isinstance(definicion, dict):
        raise ReporteDefinicionInvalidaError("definicion_json debe ser un objeto JSON.")

    claves_permitidas = {
        "columnas",
        "parametros",
        "filtros_fijos",
        "agrupaciones",
        "ordenamiento",
        "limite_filas",
    }
    desconocidas = set(definicion.keys()) - claves_permitidas
    if desconocidas:
        raise ReporteDefinicionInvalidaError(
            f"Claves no reconocidas en definicion_json: {sorted(desconocidas)}. Permitidas: {sorted(claves_permitidas)}"
        )

    # 1. Columnas
    raw_cols = definicion.get("columnas")
    if not isinstance(raw_cols, list) or not raw_cols:
        raise ReporteDefinicionInvalidaError("definicion_json.columnas debe ser una lista no vacía.")
    if len(raw_cols) > MAX_COLUMNAS:
        raise ReporteDefinicionInvalidaError(f"El reporte no puede superar {MAX_COLUMNAS} columnas.")

    columnas_norm: list[dict[str, Any]] = []
    columnas_numericas_ids: set[str] = set()

    for idx, col in enumerate(raw_cols):
        if not isinstance(col, dict):
            raise ReporteDefinicionInvalidaError(f"columnas[{idx}] debe ser un objeto.")
        formula_raw = col.get("formula_ast")
        tiene_formula = formula_raw is not None and str(formula_raw).strip() != ""
        campo_raw = str(col.get("campo") or "").strip()

        if tiene_formula:
            formula_str = _validar_texto_limpio(
                str(formula_raw), f"columnas[{idx}].formula_ast", max_len=MAX_FORMULA_LEN
            )
            validar_formula_ast(formula_str, columnas_numericas_ids)
            alias_id = _clave_columna_ast(
                campo_raw or f"formula_{idx}", str(col.get("id") or campo_raw or "").strip() or None
            )
            tipo_defecto = "moneda"
            campo_norm = campo_raw if (campo_raw and _IDENT_SEGMENT_RE.match(campo_raw)) else alias_id
        else:
            if not campo_raw:
                raise ReporteDefinicionInvalidaError(f"columnas[{idx}] debe indicar 'campo' o 'formula_ast'.")
            django_field, _rels = resolver_campo_orm_seguro(model_cls, campo_raw)
            formula_str = ""
            alias_id = _clave_columna_ast(campo_raw, str(col.get("id") or "").strip() or None)
            tipo_defecto = _inferir_tipo_formato(django_field)
            campo_norm = campo_raw

        etiqueta_def = col.get("etiqueta") or campo_norm.replace("__", " · ").replace("_", " ").title()
        etiqueta = _validar_texto_limpio(str(etiqueta_def), f"columnas[{idx}].etiqueta", max_len=120)

        tipo_formato = str(col.get("tipo_formato") or tipo_defecto).strip().lower()
        if tipo_formato not in TIPOS_FORMATO_VALIDOS:
            raise ReporteDefinicionInvalidaError(
                f"columnas[{idx}].tipo_formato '{tipo_formato}' inválido. Válidos: {sorted(TIPOS_FORMATO_VALIDOS)}"
            )

        agregacion = str(col.get("agregacion") or "ninguna").strip().lower()
        if agregacion not in AGREGACIONES_VALIDAS:
            raise ReporteDefinicionInvalidaError(
                f"columnas[{idx}].agregacion '{agregacion}' inválida. Válidas: {sorted(AGREGACIONES_VALIDAS)}"
            )
        if agregacion in ("suma", "promedio") and tipo_formato not in ("numero", "moneda", "porcentaje"):
            raise ReporteDefinicionInvalidaError(
                f"columnas[{idx}]: la agregación '{agregacion}' requiere tipo_formato numérico/moneda/porcentaje."
            )

        if tipo_formato in ("numero", "moneda", "porcentaje"):
            columnas_numericas_ids.add(alias_id)
            if _IDENT_SEGMENT_RE.match(campo_norm):
                columnas_numericas_ids.add(campo_norm)

        col_entry: dict[str, Any] = {
            "id": alias_id,
            "campo": campo_norm,
            "etiqueta": etiqueta,
            "tipo_formato": tipo_formato,
            "agregacion": agregacion,
        }
        if tiene_formula:
            col_entry["formula_ast"] = formula_str
        columnas_norm.append(col_entry)

    # 2. Parámetros dinámicos
    raw_params = definicion.get("parametros") or []
    if not isinstance(raw_params, list) or len(raw_params) > MAX_PARAMETROS:
        raise ReporteDefinicionInvalidaError(f"parametros debe ser una lista de hasta {MAX_PARAMETROS} elementos.")
    params_norm: list[dict[str, Any]] = []
    nombres_params: set[str] = set()
    for idx, p in enumerate(raw_params):
        if not isinstance(p, dict):
            raise ReporteDefinicionInvalidaError(f"parametros[{idx}] debe ser un objeto.")
        nombre_p = str(p.get("nombre") or "").strip().lower()
        if not _IDENT_SEGMENT_RE.match(nombre_p):
            raise ReporteDefinicionInvalidaError(f"parametros[{idx}].nombre '{nombre_p}' inválido.")
        if nombre_p in nombres_params:
            raise ReporteDefinicionInvalidaError(f"Nombre de parámetro duplicado: '{nombre_p}'.")
        nombres_params.add(nombre_p)

        etiqueta_p = _validar_texto_limpio(
            str(p.get("etiqueta") or nombre_p.replace("_", " ").title()),
            f"parametros[{idx}].etiqueta",
            max_len=120,
        )
        tipo_p = str(p.get("tipo") or "texto").strip().lower()
        if tipo_p not in TIPOS_PARAMETRO_VALIDOS:
            raise ReporteDefinicionInvalidaError(
                f"parametros[{idx}].tipo '{tipo_p}' inválido. Válidos: {sorted(TIPOS_PARAMETRO_VALIDOS)}"
            )
        campo_dest = str(p.get("campo_destino") or "").strip()
        resolver_campo_orm_seguro(model_cls, campo_dest)

        op_def = "between" if tipo_p in ("rango_fechas", "preset_fecha") else "eq"
        op_p = str(p.get("operador") or op_def).strip().lower()
        if op_p not in OPERADORES_FILTRO_VALIDOS:
            raise ReporteDefinicionInvalidaError(
                f"parametros[{idx}].operador '{op_p}' inválido. Válidos: {sorted(OPERADORES_FILTRO_VALIDOS)}"
            )

        val_def = p.get("valor_defecto")
        if tipo_p == "preset_fecha" and val_def not in (None, ""):
            resolver_preset_fecha(str(val_def), hoy=date(2026, 6, 15))

        opciones_raw = p.get("opciones") or []
        if not isinstance(opciones_raw, list):
            raise ReporteDefinicionInvalidaError(f"parametros[{idx}].opciones debe ser una lista.")
        opciones_limpias = [_validar_texto_limpio(str(o), "opcion", max_len=100) for o in opciones_raw]

        params_norm.append(
            {
                "nombre": nombre_p,
                "etiqueta": etiqueta_p,
                "tipo": tipo_p,
                "campo_destino": campo_dest,
                "operador": op_p,
                "obligatorio": bool(p.get("obligatorio", False)),
                "valor_defecto": val_def,
                "opciones": opciones_limpias,
            }
        )

    # 3. Filtros fijos
    raw_filtros = definicion.get("filtros_fijos") or []
    if not isinstance(raw_filtros, list) or len(raw_filtros) > MAX_FILTROS_FIJOS:
        raise ReporteDefinicionInvalidaError(
            f"filtros_fijos debe ser una lista de hasta {MAX_FILTROS_FIJOS} predicados."
        )
    filtros_norm: list[dict[str, Any]] = []
    for idx, flt in enumerate(raw_filtros):
        if not isinstance(flt, dict):
            raise ReporteDefinicionInvalidaError(f"filtros_fijos[{idx}] debe ser un objeto.")
        campo_f = str(flt.get("campo") or "").strip()
        resolver_campo_orm_seguro(model_cls, campo_f)
        op_f = str(flt.get("operador") or "eq").strip().lower()
        if op_f not in OPERADORES_FILTRO_VALIDOS:
            raise ReporteDefinicionInvalidaError(
                f"filtros_fijos[{idx}].operador '{op_f}' inválido. Válidos: {sorted(OPERADORES_FILTRO_VALIDOS)}"
            )
        valor_f = flt.get("valor")
        if isinstance(valor_f, str) and _CONTROL_CHARS_RE.search(valor_f):
            raise ReporteDefinicionInvalidaError(f"filtros_fijos[{idx}].valor contiene caracteres de control.")
        filtros_norm.append({"campo": campo_f, "operador": op_f, "valor": valor_f})

    # 4. Agrupaciones (máx 2 niveles)
    raw_agrup = definicion.get("agrupaciones") or []
    if not isinstance(raw_agrup, list) or len(raw_agrup) > MAX_AGRUPACIONES:
        raise ReporteDefinicionInvalidaError(
            f"agrupaciones soporta entre 0 y {MAX_AGRUPACIONES} niveles de agrupación."
        )
    agrup_norm: list[str] = []
    for idx, g in enumerate(raw_agrup):
        campo_g = g.get("campo") if isinstance(g, dict) else g
        campo_g_str = str(campo_g or "").strip()
        resolver_campo_orm_seguro(model_cls, campo_g_str)
        if campo_g_str not in agrup_norm:
            agrup_norm.append(campo_g_str)

    # 5. Ordenamiento
    raw_ord = definicion.get("ordenamiento") or []
    if not isinstance(raw_ord, list) or len(raw_ord) > MAX_ORDENAMIENTO:
        raise ReporteDefinicionInvalidaError(f"ordenamiento debe ser una lista de hasta {MAX_ORDENAMIENTO} criterios.")
    ord_norm: list[dict[str, str]] = []
    for idx, item in enumerate(raw_ord):
        if isinstance(item, str):
            raw_c = item.strip()
            direccion = "desc" if raw_c.startswith("-") else "asc"
            campo_o = raw_c.lstrip("-")
        elif isinstance(item, dict):
            campo_o = str(item.get("campo") or "").strip()
            direccion = str(item.get("direccion") or "asc").strip().lower()
        else:
            raise ReporteDefinicionInvalidaError(f"ordenamiento[{idx}] inválido.")
        resolver_campo_orm_seguro(model_cls, campo_o)
        if direccion not in ("asc", "desc"):
            raise ReporteDefinicionInvalidaError(f"ordenamiento[{idx}].direccion debe ser 'asc' o 'desc'.")
        ord_norm.append({"campo": campo_o, "direccion": direccion})

    # 6. Límite de filas (1..10000)
    raw_lim = definicion.get("limite_filas", DEFAULT_LIMITE_FILAS)
    if isinstance(raw_lim, bool):
        raise ReporteDefinicionInvalidaError("limite_filas debe ser un entero entre 1 y 10000.")
    try:
        limite_filas = int(raw_lim)
    except (TypeError, ValueError) as exc:
        raise ReporteDefinicionInvalidaError("limite_filas debe ser un entero entre 1 y 10000.") from exc
    if not (1 <= limite_filas <= MAX_LIMITE_FILAS):
        raise ReporteDefinicionInvalidaError(f"limite_filas debe estar entre 1 y {MAX_LIMITE_FILAS}.")

    return {
        "columnas": columnas_norm,
        "parametros": params_norm,
        "filtros_fijos": filtros_norm,
        "agrupaciones": agrup_norm,
        "ordenamiento": ord_norm,
        "limite_filas": limite_filas,
    }


# ── 5. Construcción Segura de Predicados ORM y Ejecución con Caché/RLS ───────


def _parse_date_val(raw: Any, etiqueta: str) -> date:
    if isinstance(raw, datetime):
        return raw.date()
    if isinstance(raw, date):
        return raw
    if isinstance(raw, str):
        limpio = raw.strip()
        try:
            return date.fromisoformat(limpio[:10])
        except ValueError as exc:
            raise ReporteDefinicionInvalidaError(f"Fecha inválida en '{etiqueta}': se esperaba YYYY-MM-DD.") from exc
    raise ReporteDefinicionInvalidaError(f"Valor de fecha inválido en '{etiqueta}'.")


def _adaptar_valor_campo(
    django_field: models.Field,
    raw_val: Any,
    *,
    tz: ZoneInfo,
    es_cota_superior_fecha: bool = False,
    etiqueta: str = "filtro",
) -> Any:
    if raw_val is None:
        return None
    internal = django_field.get_internal_type()
    if internal == "DateTimeField":
        if isinstance(raw_val, datetime):
            return timezone.make_aware(raw_val, tz) if timezone.is_naive(raw_val) else raw_val
        d_val = _parse_date_val(raw_val, etiqueta)
        t_bound = time.max if es_cota_superior_fecha else time.min
        return datetime.combine(d_val, t_bound, tzinfo=tz)
    if internal == "DateField":
        return _parse_date_val(raw_val, etiqueta)
    if internal == "BooleanField":
        if isinstance(raw_val, bool):
            return raw_val
        low = str(raw_val).strip().lower()
        if low in ("true", "1", "yes", "si", "sí"):
            return True
        if low in ("false", "0", "no"):
            return False
        raise ReporteDefinicionInvalidaError(f"Valor booleano inválido en '{etiqueta}'.")
    if internal == "UUIDField":
        try:
            return uuid.UUID(str(raw_val).strip())
        except (ValueError, TypeError) as exc:
            raise ReporteDefinicionInvalidaError(f"UUID inválido en '{etiqueta}'.") from exc
    if internal == "DecimalField":
        if isinstance(raw_val, bool):
            raise ReporteDefinicionInvalidaError(f"Número decimal inválido en '{etiqueta}'.")
        try:
            d = Decimal(str(raw_val))
            if not d.is_finite():
                raise ValueError("non-finite")
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise ReporteDefinicionInvalidaError(f"Número decimal inválido en '{etiqueta}'.") from exc
        max_digits = getattr(django_field, "max_digits", None)
        dec_places = getattr(django_field, "decimal_places", None)
        limite_dec = Decimal("1e14")
        if max_digits is not None and dec_places is not None and int(max_digits) > int(dec_places):
            limite_campo = Decimal(10) ** (int(max_digits) - int(dec_places))
            if limite_campo < limite_dec:
                limite_dec = limite_campo
        if abs(d) >= limite_dec:
            raise ReporteDefinicionInvalidaError(f"Número decimal fuera de rango permitido en '{etiqueta}'.")
        return d
    if internal in (
        "IntegerField",
        "BigIntegerField",
        "SmallIntegerField",
        "PositiveIntegerField",
        "PositiveSmallIntegerField",
        "PositiveBigIntegerField",
    ):
        if isinstance(raw_val, bool):
            raise ReporteDefinicionInvalidaError(f"Entero inválido en '{etiqueta}'.")
        try:
            val_int = int(raw_val)
        except (ValueError, TypeError) as exc:
            raise ReporteDefinicionInvalidaError(f"Entero inválido en '{etiqueta}'.") from exc
        limites_sql: dict[str, tuple[int, int]] = {
            "SmallIntegerField": (-32768, 32767),
            "PositiveSmallIntegerField": (0, 32767),
            "IntegerField": (-2147483648, 2147483647),
            "PositiveIntegerField": (0, 2147483647),
            "BigIntegerField": (-9223372036854775808, 9223372036854775807),
            "PositiveBigIntegerField": (0, 9223372036854775807),
        }
        min_sql, max_sql = limites_sql[internal]
        if val_int < min_sql or val_int > max_sql:
            raise ReporteDefinicionInvalidaError(f"Entero fuera de rango permitido en '{etiqueta}'.")
        return val_int
    if internal == "FloatField":
        if isinstance(raw_val, bool):
            raise ReporteDefinicionInvalidaError(f"Número inválido en '{etiqueta}'.")
        try:
            fl = float(raw_val)
            if not math.isfinite(fl):
                raise ValueError("non-finite")
            return fl
        except (ValueError, TypeError) as exc:
            raise ReporteDefinicionInvalidaError(f"Número inválido en '{etiqueta}'.") from exc

    texto = str(raw_val)
    if _CONTROL_CHARS_RE.search(texto):
        raise ReporteDefinicionInvalidaError(f"Valor inválido en '{etiqueta}'.")
    return texto


def _construir_q_predicado(
    model_cls: type[models.Model],
    campo: str,
    operador: str,
    valor: Any,
    *,
    tz: ZoneInfo,
    empresa: Any,
    etiqueta: str,
) -> Q:
    django_field, _rels = resolver_campo_orm_seguro(model_cls, campo)

    if operador == "isnull":
        es_nulo = valor if isinstance(valor, bool) else str(valor).strip().lower() in ("true", "1", "yes")
        return Q(**{f"{campo}__isnull": es_nulo})

    if operador == "between":
        d_ini: Any
        d_fin: Any
        if isinstance(valor, str):
            d_ini, d_fin = resolver_preset_fecha(valor, empresa=empresa)
        elif isinstance(valor, dict):
            d_ini = valor.get("desde") or valor.get("from") or valor.get("inicio")
            d_fin = valor.get("hasta") or valor.get("to") or valor.get("fin")
        elif isinstance(valor, (list, tuple)) and len(valor) == 2:
            d_ini, d_fin = valor[0], valor[1]
        else:
            raise ReporteDefinicionInvalidaError(
                f"El operador 'between' en '{etiqueta}' requiere [desde, hasta], {{desde, hasta}} o un preset de fecha."
            )
        if d_ini in (None, "") or d_fin in (None, ""):
            raise ReporteDefinicionInvalidaError(f"Rango incompleto en '{etiqueta}'.")
        v_ini = _adaptar_valor_campo(django_field, d_ini, tz=tz, es_cota_superior_fecha=False, etiqueta=etiqueta)
        v_fin = _adaptar_valor_campo(django_field, d_fin, tz=tz, es_cota_superior_fecha=True, etiqueta=etiqueta)
        return Q(**{f"{campo}__gte": v_ini, f"{campo}__lte": v_fin})

    if operador == "in":
        if isinstance(valor, str):
            lista_raw = [x.strip() for x in valor.split(",") if x.strip()]
        elif isinstance(valor, (list, tuple)):
            lista_raw = list(valor)
        else:
            raise ReporteDefinicionInvalidaError(f"El operador 'in' en '{etiqueta}' requiere una lista de valores.")
        if len(lista_raw) > 200:
            raise ReporteDefinicionInvalidaError(f"La lista en '{etiqueta}' excede el máximo de 200 elementos.")
        lista_adaptada = [_adaptar_valor_campo(django_field, item, tz=tz, etiqueta=etiqueta) for item in lista_raw]
        return Q(**{f"{campo}__in": lista_adaptada})

    es_sup = operador == "lte"
    v_adaptado = _adaptar_valor_campo(
        django_field,
        valor,
        tz=tz,
        es_cota_superior_fecha=es_sup,
        etiqueta=etiqueta,
    )
    if operador == "eq":
        return Q(**{campo: v_adaptado})
    if operador == "neq":
        return ~Q(**{campo: v_adaptado})
    if operador in ("gt", "gte", "lt", "lte", "icontains"):
        return Q(**{f"{campo}__{operador}": v_adaptado})
    raise ReporteDefinicionInvalidaError(f"Operador no soportado: '{operador}'.")


def _leer_ruta_objeto(obj: Any, ruta: str) -> Any:
    actual = obj
    for seg in ruta.split("__"):
        if actual is None:
            return None
        actual = getattr(actual, seg, None)
    return actual


def _serializar_valor_celda(val: Any, tipo_formato: str, *, tz: ZoneInfo) -> Any:
    if val is None:
        return None
    if isinstance(val, bool):
        return val
    if isinstance(val, datetime):
        dt_loc = val.astimezone(tz) if timezone.is_aware(val) else val
        return dt_loc.date().isoformat() if tipo_formato == "fecha" else dt_loc.strftime("%Y-%m-%d %H:%M")
    if isinstance(val, date):
        return val.isoformat()
    if isinstance(val, uuid.UUID):
        return str(val)
    if isinstance(val, Decimal):
        if not val.is_finite():
            return None
        return str(val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    if isinstance(val, float):
        if not math.isfinite(val):
            return None
        return round(val, 2)
    if isinstance(val, int):
        return val
    return str(val)


def _calcular_agregacion(valores: list[Any], agregacion: str, tipo_formato: str) -> Any:
    if agregacion == "ninguna":
        return None
    if agregacion == "conteo":
        return sum(1 for v in valores if v not in (None, ""))

    no_nulos = [v for v in valores if v not in (None, "")]
    if not no_nulos:
        return "0.00" if tipo_formato in ("moneda", "porcentaje") else 0

    if tipo_formato in ("numero", "moneda", "porcentaje"):
        decs = [_a_decimal_seguro(v) for v in no_nulos]
        if agregacion == "suma":
            res = sum(decs, Decimal("0"))
        elif agregacion == "promedio":
            res = sum(decs, Decimal("0")) / Decimal(len(decs))
        elif agregacion == "min":
            res = min(decs)
        elif agregacion == "max":
            res = max(decs)
        else:
            return None
        if (
            tipo_formato == "numero"
            and all(isinstance(v, int) and not isinstance(v, bool) for v in no_nulos)
            and agregacion != "promedio"
        ):
            return int(res)
        return str(res.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    textos = [str(v) for v in no_nulos]
    if agregacion == "min":
        return min(textos)
    if agregacion == "max":
        return max(textos)
    return None


def verificar_permisos_ejecucion_reporte(empresa: Any, modelo_base: str, usuario: Any = None) -> dict[str, Any]:
    """Verifica módulo activo de la empresa y permiso RBAC ``VER`` del usuario sobre ``modelo_base``."""
    _model_cls, spec = obtener_modelo_permitido(modelo_base)
    modulo_req = spec["modulo_requerido"]
    if not empresa_tiene_modulo_activo(empresa, modulo_req):
        raise ReporteAccesoDenegadoError(
            f"El módulo '{modulo_req}' requerido por '{modelo_base}' no está habilitado para esta empresa."
        )
    if usuario is not None and getattr(usuario, "is_authenticated", False):
        res_rbac = verificar_acceso(usuario, empresa, spec["rbac_modulo"], "VER")
        if not res_rbac.get("permitido", False):
            raise ReporteAccesoDenegadoError(
                f"No posee permiso de lectura ('VER') sobre el módulo '{spec['rbac_modulo']}'."
            )
        return res_rbac
    return {"permitido": True, "campos_ocultos": []}


def _cache_key_preview(
    empresa_id: str,
    reporte_id: str,
    updated_marker: str,
    definicion_norm: dict[str, Any],
    parametros_valores: dict[str, Any],
) -> str:
    payload = json.dumps(
        {
            "e": empresa_id,
            "r": reporte_id,
            "u": updated_marker,
            "d": definicion_norm,
            "p": parametros_valores,
        },
        sort_keys=True,
        default=str,
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32]
    return f"reporte_dinamico_preview:{empresa_id}:{reporte_id}:{digest}"


def invalidar_cache_reporte(reporte: Any) -> None:
    """Invalida la marca de versión del reporte para forzar recálculo inmediato de vistas previas."""
    if reporte is None or getattr(reporte, "pk", None) is None:
        return
    cache.set(
        f"reporte_dinamico_ver:{reporte.id_empresa_id}:{reporte.pk}",
        timezone.now().isoformat(),
        timeout=PREVIEW_CACHE_TTL_SECONDS * 5,
    )


def ejecutar_reporte_declarativo(
    *,
    empresa: Any,
    modelo_base: str,
    definicion: dict[str, Any],
    parametros_valores: dict[str, Any] | None = None,
    usuario: Any = None,
    reporte_obj: Any = None,
    usar_cache: bool = True,
) -> dict[str, Any]:
    """
    Ejecuta un reporte dinámico declarativo bajo aislamiento multi-tenant estricto:
      - Verifica módulo activo + RBAC ``VER``.
      - Valida ``definicion`` contra la whitelist y compila ASTs aritméticos seguros.
      - Ejecuta la consulta ORM dentro de ``with rls.rls_tenant_context([empresa.pk]):``
        con filtro explícito ``.filter(**{campo_tenant: empresa})``.
      - Calcula fórmulas AST por fila, agrupaciones de hasta 2 niveles, subtotales y totales.
    """
    if empresa is None:
        raise ReporteAccesoDenegadoError("Se requiere una empresa activa para ejecutar el reporte.")
    if parametros_valores is not None and not isinstance(parametros_valores, dict):
        raise ReporteDefinicionInvalidaError("parametros_valores debe ser un objeto JSON.")

    res_rbac = verificar_permisos_ejecucion_reporte(empresa, modelo_base, usuario=usuario)
    campos_ocultos_rbac = set(res_rbac.get("campos_ocultos") or [])

    model_cls, spec = obtener_modelo_permitido(modelo_base)
    definicion_norm = validar_definicion_reporte(modelo_base, definicion)
    params_input = dict(parametros_valores or {})

    for key_p, val_p in params_input.items():
        if _CONTROL_CHARS_RE.search(str(key_p)) or (isinstance(val_p, str) and _CONTROL_CHARS_RE.search(val_p)):
            raise ReporteDefinicionInvalidaError("Los parámetros contienen caracteres de control inválidos.")

    emp_id_str = str(empresa.pk)
    rep_id_str = str(getattr(reporte_obj, "pk", None) or "adhoc")
    ver_override = cache.get(f"reporte_dinamico_ver:{emp_id_str}:{rep_id_str}") or ""
    updated_ts = str(getattr(reporte_obj, "fecha_actualizacion", None) or "") + "|" + str(ver_override)

    cache_key = _cache_key_preview(emp_id_str, rep_id_str, updated_ts, definicion_norm, params_input)
    if usar_cache and not campos_ocultos_rbac:
        cached = cache.get(cache_key)
        if isinstance(cached, dict):
            return cached

    tz = obtener_zona_horaria_empresa(empresa)
    predicados: list[Q] = []
    resumen_parametros: list[dict[str, Any]] = []

    # Filtros fijos declarativos
    for idx, flt in enumerate(definicion_norm["filtros_fijos"]):
        predicados.append(
            _construir_q_predicado(
                model_cls,
                flt["campo"],
                flt["operador"],
                flt["valor"],
                tz=tz,
                empresa=empresa,
                etiqueta=f"filtros_fijos[{idx}]",
            )
        )

    # Parámetros dinámicos
    for p_def in definicion_norm["parametros"]:
        p_nombre = p_def["nombre"]
        raw_val = params_input.get(p_nombre)
        if raw_val in (None, "", []):
            raw_val = p_def.get("valor_defecto")

        esta_vacio = raw_val in (None, "", [])
        if esta_vacio:
            if p_def["obligatorio"]:
                raise ReporteDefinicionInvalidaError(
                    f"El parámetro obligatorio '{p_def['etiqueta']}' ({p_nombre}) es requerido."
                )
            continue

        tipo_p = p_def["tipo"]
        op_p = p_def["operador"]
        valor_efectivo = raw_val
        valor_legible = str(raw_val)

        if tipo_p == "preset_fecha":
            d_ini, d_fin = resolver_preset_fecha(str(raw_val), empresa=empresa)
            valor_efectivo = [d_ini, d_fin]
            op_p = "between"
            valor_legible = f"{raw_val} ({d_ini.isoformat()} a {d_fin.isoformat()})"
        elif tipo_p == "seleccion" and p_def.get("opciones"):
            if str(raw_val) not in p_def["opciones"]:
                raise ReporteDefinicionInvalidaError(
                    f"Valor '{raw_val}' no permitido para '{p_nombre}'. Opciones: {p_def['opciones']}"
                )

        predicados.append(
            _construir_q_predicado(
                model_cls,
                p_def["campo_destino"],
                op_p,
                valor_efectivo,
                tz=tz,
                empresa=empresa,
                etiqueta=f"parametro:{p_nombre}",
            )
        )
        resumen_parametros.append(
            {
                "nombre": p_nombre,
                "etiqueta": p_def["etiqueta"],
                "valor": valor_legible,
            }
        )

    # Compilar ASTs de columnas calculadas antes de iterar filas
    columnas_def = definicion_norm["columnas"]
    trees_formula: dict[str, ast.Expression] = {}
    num_ids_acumulados: set[str] = set()
    relaciones_select: set[str] = set()

    for col in columnas_def:
        if "formula_ast" in col:
            trees_formula[col["id"]] = validar_formula_ast(col["formula_ast"], set(num_ids_acumulados))
        else:
            _df, rels = resolver_campo_orm_seguro(model_cls, col["campo"])
            if rels:
                relaciones_select.add("__".join(rels))
        if col["tipo_formato"] in ("numero", "moneda", "porcentaje"):
            num_ids_acumulados.add(col["id"])
            if _IDENT_SEGMENT_RE.match(col["campo"]):
                num_ids_acumulados.add(col["campo"])

    for campo_g in definicion_norm["agrupaciones"]:
        _df, rels = resolver_campo_orm_seguro(model_cls, campo_g)
        if rels:
            relaciones_select.add("__".join(rels))

    order_args: list[str] = [g for g in definicion_norm["agrupaciones"]]
    for item_o in definicion_norm["ordenamiento"]:
        pref = "-" if item_o["direccion"] == "desc" else ""
        expr_o = f"{pref}{item_o['campo']}"
        if item_o["campo"] not in definicion_norm["agrupaciones"]:
            order_args.append(expr_o)
        elif pref == "-":
            order_args = [expr_o if x == item_o["campo"] else x for x in order_args]
    if not order_args:
        order_args.append("pk")

    limite = definicion_norm["limite_filas"]
    campo_tenant = spec["campo_tenant"]

    # Doble cinturón: PostgreSQL RLS + filtro ORM explícito por empresa
    with rls.rls_tenant_context([empresa.pk]):
        manager: Any = getattr(model_cls, "_default_manager")
        qs = manager.filter(**{campo_tenant: empresa})
        if relaciones_select:
            qs = qs.select_related(*sorted(relaciones_select))
        for pred in predicados:
            qs = qs.filter(pred)
        qs = qs.order_by(*order_args)
        objetos = list(qs[: limite + 1])

    truncado = len(objetos) > limite
    if truncado:
        objetos = objetos[:limite]

    filas: list[dict[str, Any]] = []
    claves_grupo_por_fila: list[tuple[str, ...]] = []
    agrupaciones = definicion_norm["agrupaciones"]

    for obj in objetos:
        fila_dict: dict[str, Any] = {}
        ctx_numerico: dict[str, Decimal] = {}

        for col in columnas_def:
            col_id = col["id"]
            campo = col["campo"]
            ultimo_seg = campo.split("__")[-1]
            if ultimo_seg in campos_ocultos_rbac:
                fila_dict[campo] = None
                ctx_numerico[col_id] = Decimal("0")
                continue

            if col_id in trees_formula:
                dec_val = evaluar_formula_ast(trees_formula[col_id], ctx_numerico)
                ctx_numerico[col_id] = dec_val
                ctx_numerico[campo] = dec_val
                fila_dict[campo] = _serializar_valor_celda(dec_val, col["tipo_formato"], tz=tz)
            else:
                bruto = _leer_ruta_objeto(obj, campo)
                if col["tipo_formato"] in ("numero", "moneda", "porcentaje"):
                    dec_b = _a_decimal_seguro(bruto)
                    ctx_numerico[col_id] = dec_b
                    if _IDENT_SEGMENT_RE.match(campo):
                        ctx_numerico[campo] = dec_b
                fila_dict[campo] = _serializar_valor_celda(bruto, col["tipo_formato"], tz=tz)

        if agrupaciones:
            g_tuple: list[str] = []
            for g_campo in agrupaciones:
                if g_campo in fila_dict and fila_dict[g_campo] not in (None, ""):
                    g_val = str(fila_dict[g_campo])
                else:
                    raw_g = _leer_ruta_objeto(obj, g_campo)
                    g_val = str(raw_g) if raw_g not in (None, "") else "Sin asignar"
                g_tuple.append(g_val)
            claves_grupo_por_fila.append(tuple(g_tuple))

        filas.append(fila_dict)

    # Totales generales sobre columnas con agregación (incl. siempre suma sobre agregacion="suma")
    totales_generales: dict[str, Any] = {}
    for col in columnas_def:
        agg = col["agregacion"]
        if agg != "ninguna":
            vals_col = [f.get(col["campo"]) for f in filas]
            totales_generales[col["campo"]] = _calcular_agregacion(vals_col, agg, col["tipo_formato"])

    # Agrupaciones multinivel (1 o 2 niveles) + subtotales + filas estructuradas para UI y exportadores
    grupos_salida: list[dict[str, Any]] = []
    subtotales_salida: list[dict[str, Any]] = []
    filas_estructuradas: list[dict[str, Any]] = []

    def _subtotal_filas(lote: list[dict[str, Any]]) -> dict[str, Any]:
        sub: dict[str, Any] = {}
        for col in columnas_def:
            agg = col["agregacion"]
            if agg != "ninguna":
                sub[col["campo"]] = _calcular_agregacion(
                    [r.get(col["campo"]) for r in lote],
                    agg,
                    col["tipo_formato"],
                )
        return sub

    def _valores_fila_subtotal(etiqueta_sub: str, sub_dict: dict[str, Any]) -> list[Any]:
        valores: list[Any] = []
        for idx_c, col in enumerate(columnas_def):
            if idx_c == 0:
                valores.append(etiqueta_sub)
            elif col["campo"] in sub_dict:
                valores.append(sub_dict[col["campo"]])
            else:
                valores.append("")
        return valores

    if not agrupaciones:
        for f in filas:
            filas_estructuradas.append(
                {
                    "estilo": "normal",
                    "valores": [f.get(c["campo"]) for c in columnas_def],
                }
            )
    elif len(agrupaciones) == 1:
        campo_g1 = agrupaciones[0]
        etiqueta_g1 = next(
            (c["etiqueta"] for c in columnas_def if c["campo"] == campo_g1),
            campo_g1.replace("__", " · ").replace("_", " ").title(),
        )
        mapa_g1: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()
        for f, g_key in zip(filas, claves_grupo_por_fila):
            mapa_g1.setdefault(g_key[0], []).append(f)

        for val_g1, lote_g1 in mapa_g1.items():
            sub_g1 = _subtotal_filas(lote_g1)
            titulo_grupo = f"{etiqueta_g1}: {val_g1} ({len(lote_g1)})"
            filas_estructuradas.append(
                {
                    "estilo": "grupo",
                    "nivel": 1,
                    "etiqueta": titulo_grupo,
                    "valores": [titulo_grupo] + [""] * max(0, len(columnas_def) - 1),
                }
            )
            for f in lote_g1:
                filas_estructuradas.append(
                    {
                        "estilo": "normal",
                        "valores": [f.get(c["campo"]) for c in columnas_def],
                    }
                )
            filas_estructuradas.append(
                {
                    "estilo": "subtotal",
                    "nivel": 1,
                    "valores": _valores_fila_subtotal(f"Subtotal {val_g1}", sub_g1),
                }
            )
            grupos_salida.append(
                {
                    "campo": campo_g1,
                    "valor": val_g1,
                    "total_filas": len(lote_g1),
                    "subtotales": sub_g1,
                    "filas": lote_g1,
                }
            )
            subtotales_salida.append({"grupo": val_g1, "nivel": 1, "totales": sub_g1})
    else:
        campo_g1, campo_g2 = agrupaciones[0], agrupaciones[1]
        etiqueta_g1 = next(
            (c["etiqueta"] for c in columnas_def if c["campo"] == campo_g1),
            campo_g1.replace("__", " · ").replace("_", " ").title(),
        )
        etiqueta_g2 = next(
            (c["etiqueta"] for c in columnas_def if c["campo"] == campo_g2),
            campo_g2.replace("__", " · ").replace("_", " ").title(),
        )
        mapa_2n: OrderedDict[str, OrderedDict[str, list[dict[str, Any]]]] = OrderedDict()
        for f, g_key in zip(filas, claves_grupo_por_fila):
            sub_map = mapa_2n.setdefault(g_key[0], OrderedDict())
            sub_map.setdefault(g_key[1], []).append(f)

        for val_g1, sub_map in mapa_2n.items():
            todas_g1: list[dict[str, Any]] = []
            subgrupos_g1: list[dict[str, Any]] = []
            titulo_g1 = f"{etiqueta_g1}: {val_g1}"
            filas_estructuradas.append(
                {
                    "estilo": "grupo",
                    "nivel": 1,
                    "etiqueta": titulo_g1,
                    "valores": [titulo_g1] + [""] * max(0, len(columnas_def) - 1),
                }
            )
            for val_g2, lote_g2 in sub_map.items():
                todas_g1.extend(lote_g2)
                sub_g2 = _subtotal_filas(lote_g2)
                titulo_g2 = f"  {etiqueta_g2}: {val_g2} ({len(lote_g2)})"
                filas_estructuradas.append(
                    {
                        "estilo": "grupo",
                        "nivel": 2,
                        "etiqueta": titulo_g2,
                        "valores": [titulo_g2] + [""] * max(0, len(columnas_def) - 1),
                    }
                )
                for f in lote_g2:
                    filas_estructuradas.append(
                        {
                            "estilo": "normal",
                            "valores": [f.get(c["campo"]) for c in columnas_def],
                        }
                    )
                filas_estructuradas.append(
                    {
                        "estilo": "subtotal",
                        "nivel": 2,
                        "valores": _valores_fila_subtotal(f"Subtotal {val_g2}", sub_g2),
                    }
                )
                subgrupos_g1.append(
                    {
                        "campo": campo_g2,
                        "valor": val_g2,
                        "total_filas": len(lote_g2),
                        "subtotales": sub_g2,
                        "filas": lote_g2,
                    }
                )
                subtotales_salida.append({"grupo": f"{val_g1} / {val_g2}", "nivel": 2, "totales": sub_g2})

            sub_g1 = _subtotal_filas(todas_g1)
            filas_estructuradas.append(
                {
                    "estilo": "subtotal",
                    "nivel": 1,
                    "valores": _valores_fila_subtotal(f"Subtotal {val_g1}", sub_g1),
                }
            )
            grupos_salida.append(
                {
                    "campo": campo_g1,
                    "valor": val_g1,
                    "total_filas": len(todas_g1),
                    "subtotales": sub_g1,
                    "subgrupos": subgrupos_g1,
                }
            )
            subtotales_salida.append({"grupo": val_g1, "nivel": 1, "totales": sub_g1})

    if totales_generales and filas:
        filas_estructuradas.append(
            {
                "estilo": "total",
                "valores": _valores_fila_subtotal("TOTAL GENERAL", totales_generales),
            }
        )

    ahora_loc = timezone.now().astimezone(tz)
    resultado = {
        "columnas": columnas_def,
        "filas": filas,
        "filas_estructuradas": filas_estructuradas,
        "grupos": grupos_salida,
        "subtotales": subtotales_salida,
        "totales_generales": totales_generales,
        "total_filas": len(filas),
        "truncado": truncado,
        "metadatos": {
            "empresa_id": emp_id_str,
            "empresa_nombre": getattr(empresa, "nombre_comercial", None) or getattr(empresa, "nombre_legal", ""),
            "reporte_id": str(getattr(reporte_obj, "pk", "")) if reporte_obj is not None else "",
            "reporte_codigo": getattr(reporte_obj, "codigo", "") if reporte_obj is not None else "",
            "reporte_nombre": getattr(reporte_obj, "nombre", spec["etiqueta"])
            if reporte_obj is not None
            else spec["etiqueta"],
            "modelo_base": modelo_base,
            "modulo_requerido": spec["modulo_requerido"],
            "generado_en": ahora_loc.strftime("%Y-%m-%d %H:%M:%S"),
            "zona_horaria": str(tz),
            "parametros_aplicados": resumen_parametros,
            "agrupaciones": agrupaciones,
        },
    }

    if usar_cache and not campos_ocultos_rbac:
        cache.set(cache_key, resultado, timeout=PREVIEW_CACHE_TTL_SECONDS)
    return resultado


# ── 6. Catálogo de 6 Plantillas Ejecutivas Listas para Sembrar en 1 Clic ─────

PLANTILLAS_REPORTES_EJECUTIVOS: tuple[dict[str, Any], ...] = (
    {
        "codigo": "ventas_fiscales_cliente_vendedor",
        "nombre": "Ventas Fiscales por Cliente y Vendedor",
        "descripcion": "Facturación fiscal emitida en el período agrupada por cliente con subtotales de base, IVA, IGTF y total.",
        "categoria": "VENTAS",
        "modelo_base": "ventas.FacturaFiscal",
        "formato_defecto": "XLSX",
        "orientacion_pdf": "AUTO",
        "definicion_json": {
            "columnas": [
                {"campo": "numero_factura", "etiqueta": "N° Factura", "tipo_formato": "texto", "agregacion": "conteo"},
                {
                    "campo": "numero_control",
                    "etiqueta": "N° Control",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "fecha_emision",
                    "etiqueta": "Fecha Emisión",
                    "tipo_formato": "fecha",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "id_cliente__razon_social",
                    "etiqueta": "Cliente",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "id_cliente__rif",
                    "etiqueta": "RIF Cliente",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "id_pedido_origen__id_vendedor__username",
                    "etiqueta": "Vendedor",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "id_moneda__codigo_iso",
                    "etiqueta": "Moneda",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "base_imponible",
                    "etiqueta": "Base Imponible",
                    "tipo_formato": "moneda",
                    "agregacion": "suma",
                },
                {"campo": "monto_iva", "etiqueta": "Monto IVA", "tipo_formato": "moneda", "agregacion": "suma"},
                {"campo": "monto_igtf", "etiqueta": "Monto IGTF", "tipo_formato": "moneda", "agregacion": "suma"},
                {
                    "campo": "monto_total",
                    "etiqueta": "Total Facturado",
                    "tipo_formato": "moneda",
                    "agregacion": "suma",
                },
            ],
            "parametros": [
                {
                    "nombre": "periodo",
                    "etiqueta": "Período de Emisión",
                    "tipo": "preset_fecha",
                    "campo_destino": "fecha_emision",
                    "operador": "between",
                    "obligatorio": False,
                    "valor_defecto": "mes_a_la_fecha",
                }
            ],
            "filtros_fijos": [{"campo": "activo", "operador": "eq", "valor": True}],
            "agrupaciones": ["id_cliente__razon_social"],
            "ordenamiento": [{"campo": "fecha_emision", "direccion": "desc"}],
            "limite_filas": 2000,
        },
    },
    {
        "codigo": "antiguedad_saldos_cxc",
        "nombre": "Antigüedad de Saldos CxC",
        "descripcion": "Cartera de cuentas por cobrar agrupada por estado y cliente con montos, fechas de vencimiento y cargos IGTF.",
        "categoria": "CXC",
        "modelo_base": "cuentas_por_cobrar.CuentaPorCobrar",
        "formato_defecto": "XLSX",
        "orientacion_pdf": "AUTO",
        "definicion_json": {
            "columnas": [
                {
                    "campo": "cliente__razon_social",
                    "etiqueta": "Cliente",
                    "tipo_formato": "texto",
                    "agregacion": "conteo",
                },
                {"campo": "cliente__rif", "etiqueta": "RIF", "tipo_formato": "texto", "agregacion": "ninguna"},
                {
                    "campo": "id_factura_fiscal__numero_factura",
                    "etiqueta": "Factura",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {"campo": "fecha_emision", "etiqueta": "Emisión", "tipo_formato": "fecha", "agregacion": "ninguna"},
                {
                    "campo": "fecha_vencimiento",
                    "etiqueta": "Vencimiento",
                    "tipo_formato": "fecha",
                    "agregacion": "ninguna",
                },
                {"campo": "estado", "etiqueta": "Estado", "tipo_formato": "texto", "agregacion": "ninguna"},
                {
                    "campo": "id_moneda__codigo_iso",
                    "etiqueta": "Moneda",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "es_cargo_igtf",
                    "etiqueta": "Cargo IGTF",
                    "tipo_formato": "booleano",
                    "agregacion": "ninguna",
                },
                {"campo": "monto", "etiqueta": "Monto Documento", "tipo_formato": "moneda", "agregacion": "suma"},
            ],
            "parametros": [
                {
                    "nombre": "periodo",
                    "etiqueta": "Período de Emisión",
                    "tipo": "preset_fecha",
                    "campo_destino": "fecha_emision",
                    "operador": "between",
                    "obligatorio": False,
                    "valor_defecto": "ultimos_90_dias",
                },
                {
                    "nombre": "estado",
                    "etiqueta": "Estado CxC",
                    "tipo": "texto",
                    "campo_destino": "estado",
                    "operador": "eq",
                    "obligatorio": False,
                    "valor_defecto": "",
                },
            ],
            "filtros_fijos": [],
            "agrupaciones": ["estado", "cliente__razon_social"],
            "ordenamiento": [{"campo": "fecha_vencimiento", "direccion": "asc"}],
            "limite_filas": 2000,
        },
    },
    {
        "codigo": "cobranzas_igtf_metodo_pago",
        "nombre": "Cobranzas e IGTF por Método de Pago",
        "descripcion": "Recaudación y pagos registrados por método de pago, moneda, tasa, modo IGTF y total recaudado con IGTF.",
        "categoria": "FINANZAS",
        "modelo_base": "finanzas.Pago",
        "formato_defecto": "XLSX",
        "orientacion_pdf": "LANDSCAPE",
        "definicion_json": {
            "columnas": [
                {"campo": "fecha_pago", "etiqueta": "Fecha Pago", "tipo_formato": "fecha", "agregacion": "conteo"},
                {
                    "campo": "fecha_valor_banco",
                    "etiqueta": "Fecha Valor Banco",
                    "tipo_formato": "fecha",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "id_contacto__nombre",
                    "etiqueta": "Tercero",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "id_metodo_pago__nombre_metodo",
                    "etiqueta": "Método de Pago",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "id_moneda__codigo_iso",
                    "etiqueta": "Moneda",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {"campo": "tasa", "etiqueta": "Tasa BCV", "tipo_formato": "numero", "agregacion": "ninguna"},
                {"campo": "referencia", "etiqueta": "Referencia", "tipo_formato": "texto", "agregacion": "ninguna"},
                {"campo": "modo_igtf", "etiqueta": "Modo IGTF", "tipo_formato": "texto", "agregacion": "ninguna"},
                {
                    "id": "monto",
                    "campo": "monto",
                    "etiqueta": "Monto Base",
                    "tipo_formato": "moneda",
                    "agregacion": "suma",
                },
                {
                    "id": "monto_igtf",
                    "campo": "monto_igtf",
                    "etiqueta": "IGTF 3%",
                    "tipo_formato": "moneda",
                    "agregacion": "suma",
                },
                {
                    "id": "total_con_igtf",
                    "campo": "total_con_igtf",
                    "etiqueta": "Total + IGTF",
                    "tipo_formato": "moneda",
                    "agregacion": "suma",
                    "formula_ast": "monto + monto_igtf",
                },
            ],
            "parametros": [
                {
                    "nombre": "periodo",
                    "etiqueta": "Período de Pago",
                    "tipo": "preset_fecha",
                    "campo_destino": "fecha_pago",
                    "operador": "between",
                    "obligatorio": False,
                    "valor_defecto": "mes_a_la_fecha",
                }
            ],
            "filtros_fijos": [],
            "agrupaciones": ["id_metodo_pago__nombre_metodo"],
            "ordenamiento": [{"campo": "fecha_pago", "direccion": "desc"}],
            "limite_filas": 2000,
        },
    },
    {
        "codigo": "retenciones_seniat_iae_periodo",
        "nombre": "Retenciones SENIAT e IAE del Período",
        "descripcion": "Consolidado quincenal/mensual de comprobantes de retención IVA por tipo de operación y tercero.",
        "categoria": "FISCAL",
        "modelo_base": "fiscal.ComprobanteRetencionIVA",
        "formato_defecto": "XLSX",
        "orientacion_pdf": "LANDSCAPE",
        "definicion_json": {
            "columnas": [
                {
                    "campo": "numero_comprobante",
                    "etiqueta": "N° Comprobante",
                    "tipo_formato": "texto",
                    "agregacion": "conteo",
                },
                {
                    "campo": "fecha_emision",
                    "etiqueta": "Fecha Emisión",
                    "tipo_formato": "fecha",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "periodo_impositivo",
                    "etiqueta": "Período",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {"campo": "quincena", "etiqueta": "Quincena", "tipo_formato": "numero", "agregacion": "ninguna"},
                {"campo": "tipo_operacion", "etiqueta": "Operación", "tipo_formato": "texto", "agregacion": "ninguna"},
                {
                    "campo": "contacto__nombre",
                    "etiqueta": "Sujeto Retenido",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {"campo": "contacto__rif", "etiqueta": "RIF", "tipo_formato": "texto", "agregacion": "ninguna"},
                {"campo": "numero_documento", "etiqueta": "Factura", "tipo_formato": "texto", "agregacion": "ninguna"},
                {
                    "campo": "base_imponible",
                    "etiqueta": "Base Imponible",
                    "tipo_formato": "moneda",
                    "agregacion": "suma",
                },
                {"campo": "monto_iva", "etiqueta": "IVA Causado", "tipo_formato": "moneda", "agregacion": "suma"},
                {
                    "campo": "monto_retenido",
                    "etiqueta": "IVA Retenido",
                    "tipo_formato": "moneda",
                    "agregacion": "suma",
                },
            ],
            "parametros": [
                {
                    "nombre": "periodo",
                    "etiqueta": "Período Fiscal",
                    "tipo": "preset_fecha",
                    "campo_destino": "fecha_emision",
                    "operador": "between",
                    "obligatorio": False,
                    "valor_defecto": "este_mes",
                }
            ],
            "filtros_fijos": [{"campo": "activo", "operador": "eq", "valor": True}],
            "agrupaciones": ["tipo_operacion"],
            "ordenamiento": [{"campo": "fecha_emision", "direccion": "desc"}],
            "limite_filas": 2000,
        },
    },
    {
        "codigo": "valorizacion_rotacion_inventario",
        "nombre": "Valorización y Rotación de Inventario",
        "descripcion": "Análisis de productos por categoría con costo promedio, precio sugerido, margen estimado y empaque por caja.",
        "categoria": "INVENTARIO",
        "modelo_base": "inventario.Producto",
        "formato_defecto": "XLSX",
        "orientacion_pdf": "AUTO",
        "definicion_json": {
            "columnas": [
                {"campo": "sku", "etiqueta": "SKU", "tipo_formato": "texto", "agregacion": "conteo"},
                {"campo": "nombre_producto", "etiqueta": "Producto", "tipo_formato": "texto", "agregacion": "ninguna"},
                {
                    "campo": "id_categoria__nombre_categoria",
                    "etiqueta": "Categoría",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "unidades_por_caja",
                    "etiqueta": "Und / Caja",
                    "tipo_formato": "numero",
                    "agregacion": "ninguna",
                },
                {
                    "id": "costo_promedio",
                    "campo": "costo_promedio",
                    "etiqueta": "Costo Promedio",
                    "tipo_formato": "moneda",
                    "agregacion": "promedio",
                },
                {
                    "id": "precio_venta_sugerido",
                    "campo": "precio_venta_sugerido",
                    "etiqueta": "Precio Sugerido",
                    "tipo_formato": "moneda",
                    "agregacion": "promedio",
                },
                {
                    "id": "margen_unitario",
                    "campo": "margen_unitario",
                    "etiqueta": "Margen Unitario Est.",
                    "tipo_formato": "moneda",
                    "agregacion": "promedio",
                    "formula_ast": "precio_venta_sugerido - costo_promedio",
                },
            ],
            "parametros": [
                {
                    "nombre": "sku",
                    "etiqueta": "Filtrar por SKU",
                    "tipo": "texto",
                    "campo_destino": "sku",
                    "operador": "icontains",
                    "obligatorio": False,
                    "valor_defecto": "",
                }
            ],
            "filtros_fijos": [{"campo": "activo", "operador": "eq", "valor": True}],
            "agrupaciones": ["id_categoria__nombre_categoria"],
            "ordenamiento": [{"campo": "nombre_producto", "direccion": "asc"}],
            "limite_filas": 2000,
        },
    },
    {
        "codigo": "despachos_efectividad_ruta_tms",
        "nombre": "Despachos y Efectividad de Ruta TMS",
        "descripcion": "Control logístico de rutas por estado y zona con vehículo, chofer, peso en kg y costo estimado de flete.",
        "categoria": "DESPACHO",
        "modelo_base": "despacho.RutaDespacho",
        "formato_defecto": "PDF",
        "orientacion_pdf": "LANDSCAPE",
        "definicion_json": {
            "columnas": [
                {"campo": "codigo", "etiqueta": "Código Ruta", "tipo_formato": "texto", "agregacion": "conteo"},
                {"campo": "fecha_ruta", "etiqueta": "Fecha Ruta", "tipo_formato": "fecha", "agregacion": "ninguna"},
                {"campo": "estado", "etiqueta": "Estado", "tipo_formato": "texto", "agregacion": "ninguna"},
                {
                    "campo": "id_zona__nombre",
                    "etiqueta": "Zona Logística",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "id_vehiculo__placa",
                    "etiqueta": "Placa Vehículo",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "id_conductor__nombre_completo",
                    "etiqueta": "Conductor",
                    "tipo_formato": "texto",
                    "agregacion": "ninguna",
                },
                {
                    "campo": "distancia_estimada_km",
                    "etiqueta": "Distancia (km)",
                    "tipo_formato": "numero",
                    "agregacion": "suma",
                },
                {
                    "campo": "peso_total_kg",
                    "etiqueta": "Peso Total (kg)",
                    "tipo_formato": "numero",
                    "agregacion": "suma",
                },
                {
                    "campo": "costo_flete_estimado_usd",
                    "etiqueta": "Flete Est. USD",
                    "tipo_formato": "moneda",
                    "agregacion": "suma",
                },
            ],
            "parametros": [
                {
                    "nombre": "periodo",
                    "etiqueta": "Período de Ruta",
                    "tipo": "preset_fecha",
                    "campo_destino": "fecha_ruta",
                    "operador": "between",
                    "obligatorio": False,
                    "valor_defecto": "ultimos_30_dias",
                }
            ],
            "filtros_fijos": [{"campo": "activo", "operador": "eq", "valor": True}],
            "agrupaciones": ["estado"],
            "ordenamiento": [{"campo": "fecha_ruta", "direccion": "desc"}],
            "limite_filas": 1000,
        },
    },
)


def cargar_plantillas_reportes(empresa: Any, *, usuario: Any = None) -> dict[str, Any]:
    """
    Siembra idempotentemente las 6 plantillas ejecutivas de reportes dinámicos en ``empresa``.
    Solo crea o reactiva plantillas cuyos módulos estén activos en la empresa.
    """
    from .models import ReporteDinamico  # noqa: PLC0415

    creados: list[str] = []
    existentes: list[str] = []
    creador = usuario if getattr(usuario, "is_authenticated", False) else None

    with rls.rls_tenant_context([empresa.pk]):
        for tpl in PLANTILLAS_REPORTES_EJECUTIVOS:
            _m, spec = obtener_modelo_permitido(tpl["modelo_base"])
            if not empresa_tiene_modulo_activo(empresa, spec["modulo_requerido"]):
                continue
            definicion_validada = validar_definicion_reporte(tpl["modelo_base"], tpl["definicion_json"])
            obj, created = ReporteDinamico.objects.update_or_create(
                id_empresa=empresa,
                codigo=tpl["codigo"],
                defaults={
                    "nombre": tpl["nombre"],
                    "descripcion": tpl["descripcion"],
                    "categoria": tpl["categoria"],
                    "modelo_base": tpl["modelo_base"],
                    "definicion_json": definicion_validada,
                    "formato_defecto": tpl["formato_defecto"],
                    "orientacion_pdf": tpl["orientacion_pdf"],
                    "es_plantilla_sistema": True,
                    "activo": True,
                    **({"creado_por": creador} if creador is not None else {}),
                },
            )
            if created:
                creados.append(obj.codigo)
            else:
                existentes.append(obj.codigo)

    return {
        "creados": creados,
        "actualizados": existentes,
        "total_disponibles": len(creados) + len(existentes),
    }
