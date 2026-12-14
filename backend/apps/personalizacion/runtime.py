"""
Runtime L0–L3 de Personalización declarativa (ADR-010 / ADR-017).

Provee:
  - ``PersonalizacionRuntimeMixin``: mixin conectable a Serializers/ViewSets del ERP
    para validar campos custom declarativos, obligatoriedad dinámica, ocultamiento,
    estados personalizados y reglas declarativas sin ``eval``/``exec``.
  - ``validar_datos_entidad_custom``: valida el JSON ``datos`` de una
    ``EntidadInstancia`` contra su definición en ``PersonalizacionConfig``.
  - ``evaluar_reglas_declarativas``: motor declarativo seguro (incluye
    comparaciones numéricas/texto, ``requerido_si``, ``en_lista`` y ``regex_match``).
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import logging
import re
from typing import Any
import uuid

from rest_framework import serializers

from .dsl import es_estado_valido, get_config_activa

logger = logging.getLogger("omni.personalizacion.runtime")

_RE_TIMEOUT_MAX_LEN = 128
_RE_VAL_MAX_LEN = 1000


def validar_patron_regex_seguro(patron: str) -> re.Pattern[str]:
    """Compila ``patron`` tras verificar su AST contra vulnerabilidades ReDoS (A2-P0-5).

    Rechaza:
      - Patrones vacíos o mayores a ``_RE_TIMEOUT_MAX_LEN`` (128 caracteres).
      - Cuantificadores anidados tipo ``(a+)+``, ``(.+)*``, ``([a-z]*)+``, ``(x{1,5})+``.
      - Alternaciones cuantificadas potencialmente ambiguas tipo ``(a|aa)+``.
      - Backreferences (``\\1``..``\\9``), que convierten el matching en NP-completo.
    """
    if not isinstance(patron, str) or not patron:
        raise ValueError("El patrón regex no puede estar vacío.")
    if len(patron) > _RE_TIMEOUT_MAX_LEN:
        raise ValueError(f"El patrón regex excede el máximo permitido de {_RE_TIMEOUT_MAX_LEN} caracteres.")

    import re._parser as sre_parse  # stdlib Python 3.11+
    import re._constants as sre_const

    parsed = sre_parse.parse(patron)
    repeat_ops = {sre_const.MAX_REPEAT, sre_const.MIN_REPEAT}

    def _inspeccionar(subpattern, *, dentro_de_repeticion: bool = False) -> None:
        for op, av in subpattern:
            if op == sre_const.GROUPREF:
                raise ValueError("Backreferences no permitidas en reglas regex declarativas (riesgo ReDoS).")
            if op in repeat_ops:
                _min_rep, max_rep, inner = av
                es_cuantificador_multiple = max_rep == sre_const.MAXREPEAT or (
                    isinstance(max_rep, int) and max_rep > 1
                )
                if dentro_de_repeticion and (es_cuantificador_multiple or _min_rep == 0):
                    raise ValueError("Cuantificadores anidados no permitidos en reglas regex declarativas (ReDoS).")
                _inspeccionar(inner, dentro_de_repeticion=(dentro_de_repeticion or es_cuantificador_multiple))
            elif op == sre_const.SUBPATTERN:
                # av = (group, add_flags, del_flags, p)
                _inspeccionar(av[-1], dentro_de_repeticion=dentro_de_repeticion)
            elif op == sre_const.BRANCH:
                # av = (None, [branch1, branch2, ...])
                branches = av[1]
                if dentro_de_repeticion and len(branches) > 1:
                    raise ValueError(
                        "Alternación dentro de grupo cuantificado no permitida en reglas regex declarativas (ReDoS)."
                    )
                for br in branches:
                    _inspeccionar(br, dentro_de_repeticion=dentro_de_repeticion)
            elif op in (sre_const.ASSERT, sre_const.ASSERT_NOT):
                # av = (direction, subpattern)
                _inspeccionar(av[1], dentro_de_repeticion=dentro_de_repeticion)

    _inspeccionar(parsed, dentro_de_repeticion=False)
    return re.compile(patron)


def _valor_tipado_valido(tipo: str, valor: Any, opciones: list[str] | None = None) -> tuple[bool, str]:
    if valor is None or valor == "":
        return True, ""
    if tipo == "text":
        if not isinstance(valor, str):
            return False, "debe ser texto"
    elif tipo == "number":
        if isinstance(valor, bool):
            return False, "debe ser numérico"
        try:
            int(valor)
        except (TypeError, ValueError):
            return False, "debe ser entero"
    elif tipo == "decimal":
        if isinstance(valor, bool):
            return False, "debe ser decimal"
        try:
            d = Decimal(str(valor))
            if not d.is_finite():
                return False, "debe ser un decimal finito"
        except (InvalidOperation, TypeError, ValueError):
            return False, "debe ser decimal válido"
    elif tipo == "boolean":
        if not isinstance(valor, bool):
            return False, "debe ser booleano"
    elif tipo == "date":
        if isinstance(valor, str):
            try:
                date.fromisoformat(valor[:10])
            except ValueError:
                return False, "debe ser fecha ISO YYYY-MM-DD"
        elif not isinstance(valor, date):
            return False, "debe ser fecha"
    elif tipo == "datetime":
        if isinstance(valor, str):
            try:
                datetime.fromisoformat(valor.replace("Z", "+00:00"))
            except ValueError:
                return False, "debe ser fecha/hora ISO-8601"
        elif not isinstance(valor, datetime):
            return False, "debe ser datetime"
    elif tipo == "uuid":
        try:
            uuid.UUID(str(valor))
        except (ValueError, TypeError):
            return False, "debe ser UUID válido"
    elif tipo == "select":
        if opciones and str(valor) not in [str(o) for o in opciones]:
            return False, f"debe ser una de las opciones: {opciones}"
    return True, ""


def validar_datos_entidad_custom(empresa: Any, nombre_entidad: str, datos: dict[str, Any]) -> list[str]:
    """Valida ``datos`` contra la definición DSL de ``nombre_entidad`` para ``empresa``."""
    if not isinstance(datos, dict):
        return ["'datos' debe ser un objeto JSON."]
    config = get_config_activa(empresa)
    entidades = config.get("entidades") or []
    definicion = next((e for e in entidades if e.get("nombre") == nombre_entidad), None)
    if definicion is None:
        return []

    errores: list[str] = []
    for campo_def in definicion.get("campos") or []:
        nombre = str(campo_def.get("nombre") or "").strip()
        if not nombre:
            continue
        requerido = bool(campo_def.get("requerido", False))
        tipo = str(campo_def.get("tipo") or "text")
        opciones = campo_def.get("opciones") or []
        val = datos.get(nombre)
        if requerido and (val is None or val == ""):
            errores.append(f"El campo '{nombre}' es obligatorio para '{nombre_entidad}'.")
            continue
        if nombre in datos and val is not None:
            ok, msg = _valor_tipado_valido(tipo, val, opciones)
            if not ok:
                errores.append(f"Campo '{nombre}' inválido: {msg}.")
    return errores


def _leer_campo_generico(obj_o_dict: Any, campo: str) -> Any:
    if isinstance(obj_o_dict, dict):
        if campo in obj_o_dict:
            return obj_o_dict.get(campo)
        extras = obj_o_dict.get("datos_personalizados") or obj_o_dict.get("datos")
        if isinstance(extras, dict) and campo in extras:
            return extras.get(campo)
        return None
    val = getattr(obj_o_dict, campo, None)
    if val is not None:
        return val
    for extra_attr in ("datos_personalizados", "datos", "metadata"):
        extra = getattr(obj_o_dict, extra_attr, None)
        if isinstance(extra, dict) and campo in extra:
            return extra.get(campo)
    return None


def _comparar_valores(val_campo: Any, valor_regla: Any) -> tuple[Any, Any]:
    if isinstance(val_campo, Decimal) or isinstance(valor_regla, Decimal):
        return Decimal(str(val_campo)), Decimal(str(valor_regla))
    if isinstance(val_campo, (int, float)) and isinstance(valor_regla, (int, float, str)):
        try:
            return float(val_campo), float(valor_regla)
        except (TypeError, ValueError):
            pass
    return val_campo, valor_regla


def evaluar_reglas_declarativas(entidad_nombre: str, data_o_instancia: Any, empresa: Any) -> list[str]:
    """
    Evalúa las reglas declarativas de la configuración DSL activa para ``entidad_nombre``.
    Soporta: ``mayor_que``, ``menor_que``, ``igual_a``, ``distinto_de``,
    ``requerido_si``, ``en_lista``, ``regex_match`` (sin ``eval``/``exec``).
    """
    config = get_config_activa(empresa)
    reglas = [r for r in (config.get("reglas") or []) if r.get("entidad") == entidad_nombre]
    if not reglas:
        return []

    errores: list[str] = []
    for regla in reglas:
        campo = str(regla.get("campo") or "").strip()
        operador = str(regla.get("operador") or "").strip()
        valor = regla.get("valor")
        mensaje = str(regla.get("mensaje_error") or f"Regla de validación fallida en '{campo}'.")
        val_campo = _leer_campo_generico(data_o_instancia, campo)

        try:
            if operador == "mayor_que":
                if val_campo is None:
                    errores.append(mensaje)
                else:
                    a, b = _comparar_valores(val_campo, valor)
                    if not (a > b):
                        errores.append(mensaje)
            elif operador == "menor_que":
                if val_campo is None:
                    errores.append(mensaje)
                else:
                    a, b = _comparar_valores(val_campo, valor)
                    if not (a < b):
                        errores.append(mensaje)
            elif operador == "igual_a":
                if val_campo != valor:
                    errores.append(mensaje)
            elif operador == "distinto_de":
                if val_campo == valor:
                    errores.append(mensaje)
            elif operador == "requerido_si":
                campo_cond = str(regla.get("campo_condicion") or "").strip()
                valor_cond = regla.get("valor_condicion")
                if campo_cond and _leer_campo_generico(data_o_instancia, campo_cond) == valor_cond:
                    if val_campo is None or val_campo == "":
                        errores.append(mensaje)
            elif operador == "en_lista":
                if isinstance(valor, (list, tuple, set)) and val_campo not in valor:
                    errores.append(mensaje)
            elif operador == "regex_match":
                patron_raw = str(valor or "")
                if val_campo is not None:
                    val_str = str(val_campo)
                    compiled = validar_patron_regex_seguro(patron_raw)
                    if len(val_str) <= _RE_VAL_MAX_LEN and not compiled.match(val_str):
                        errores.append(mensaje)
        except (TypeError, ValueError, re.error) as exc:
            if operador == "regex_match":
                errores.append(mensaje)
            logger.warning(
                "evaluar_reglas_declarativas | entidad=%s | campo=%s | op=%s | err=%s",
                entidad_nombre,
                campo,
                operador,
                type(exc).__name__,
            )
    return errores


def validar_campos_declarativos(entidad_nombre: str, attrs: dict[str, Any], empresa: Any) -> list[str]:
    """Valida reglas de ``campos`` (``requerir`` / ``agregar``) en el payload entrante."""
    config = get_config_activa(empresa)
    campos_cfg = [c for c in (config.get("campos") or []) if c.get("entidad") == entidad_nombre]
    if not campos_cfg:
        return []

    errores: list[str] = []
    for cfg in campos_cfg:
        campo = str(cfg.get("campo") or "").strip()
        accion = str(cfg.get("accion") or "").strip()
        val = _leer_campo_generico(attrs, campo)
        if accion == "requerir" and (val is None or val == ""):
            errores.append(f"El campo '{campo}' es obligatorio por política de personalización de la empresa.")
        elif accion == "agregar" and val is not None:
            tipo = str(cfg.get("tipo") or "text")
            opciones = cfg.get("opciones") or []
            ok, msg = _valor_tipado_valido(tipo, val, opciones)
            if not ok:
                errores.append(f"Campo personalizado '{campo}' inválido: {msg}.")
    return errores


class PersonalizacionRuntimeMixin:
    """
    Mixin conectable a Serializers/ViewSets del ERP para aplicar DSL en runtime (L0–L3).

    En Serializers:
      - ``validate(attrs)`` valida campos custom, estados personalizados y reglas declarativas.
      - ``to_representation(instance)`` oculta los campos configurados con ``accion="ocultar"``.
    En ViewSets:
      - ``get_personalizacion_runtime(empresa)`` devuelve metadatos activos de campos/vistas/estados.
    """

    personalizacion_entidad: str | None = None
    personalizacion_estado_field: str = "estado"
    personalizacion_estados_base: list[str] | None = None

    def _resolver_entidad_runtime(self) -> str:
        if self.personalizacion_entidad:
            return self.personalizacion_entidad
        meta = getattr(self, "Meta", None)
        model = getattr(meta, "model", None)
        if model is not None:
            return model.__name__
        qs = getattr(self, "queryset", None)
        if qs is not None:
            return qs.model.__name__
        return ""

    def _resolver_empresa_runtime(self, attrs_o_instance: Any = None) -> Any:
        if isinstance(attrs_o_instance, dict):
            emp = attrs_o_instance.get("id_empresa") or attrs_o_instance.get("empresa")
            if emp is not None:
                return emp
        elif attrs_o_instance is not None:
            emp = getattr(attrs_o_instance, "id_empresa", None) or getattr(attrs_o_instance, "empresa", None)
            if emp is not None:
                return emp

        instance = getattr(self, "instance", None)
        if instance is not None:
            emp = getattr(instance, "id_empresa", None) or getattr(instance, "empresa", None)
            if emp is not None:
                return emp

        ctx = getattr(self, "context", None) or {}
        req = ctx.get("request") if isinstance(ctx, dict) else getattr(self, "request", None)
        user = getattr(req, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            from apps.core.viewsets import get_empresa_primaria  # noqa: PLC0415

            return get_empresa_primaria(user)
        return None

    def validate(self, attrs):
        attrs = super().validate(attrs)  # type: ignore[misc]
        entidad = self._resolver_entidad_runtime()
        empresa = self._resolver_empresa_runtime(attrs)
        if not entidad or empresa is None:
            return attrs

        errores: list[str] = []
        errores.extend(validar_campos_declarativos(entidad, attrs, empresa))
        errores.extend(evaluar_reglas_declarativas(entidad, attrs, empresa))

        estado_val = attrs.get(self.personalizacion_estado_field)
        if estado_val is not None and self.personalizacion_estados_base is not None:
            if not es_estado_valido(empresa, entidad, str(estado_val), self.personalizacion_estados_base):
                errores.append(f"Estado '{estado_val}' no válido para {entidad}.")

        if errores:
            raise serializers.ValidationError({"personalizacion": errores})
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)  # type: ignore[misc]
        entidad = self._resolver_entidad_runtime()
        empresa = self._resolver_empresa_runtime(instance)
        if not entidad or empresa is None or not isinstance(data, dict):
            return data

        config = get_config_activa(empresa)
        for cfg in config.get("campos") or []:
            if cfg.get("entidad") == entidad and cfg.get("accion") == "ocultar":
                data.pop(str(cfg.get("campo") or ""), None)
        return data


def ocultar_campos_personalizados_data(data: Any, entidad_nombre: str, empresa: Any) -> Any:
    """Elimina de una respuesta REST (objeto, lista o paginado) los campos con ``accion='ocultar'``."""
    if not entidad_nombre or empresa is None or not isinstance(data, (dict, list)):
        return data
    config = get_config_activa(empresa)
    if not config:
        return data
    ocultos = {
        str(cfg.get("campo") or "").strip()
        for cfg in (config.get("campos") or [])
        if cfg.get("entidad") == entidad_nombre
        and cfg.get("accion") == "ocultar"
        and str(cfg.get("campo") or "").strip()
    }
    if not ocultos:
        return data

    def _strip(node: Any) -> Any:
        if isinstance(node, dict):
            if "results" in node and isinstance(node.get("results"), list) and "count" in node:
                return {**node, "results": [_strip(it) for it in node["results"]]}
            return {k: v for k, v in node.items() if k not in ocultos}
        if isinstance(node, list):
            return [_strip(it) for it in node]
        return node

    return _strip(data)


def evaluar_personalizacion_viewset_entrada(
    *,
    entidad_nombre: str,
    empresa: Any,
    validated_data: dict[str, Any],
    raw_data: Any = None,
    instance: Any = None,
) -> None:
    """Evalúa reglas, campos obligatorios/tipados y estados L1–L3 en endpoints REST de ``BaseModelViewSet``."""
    from .dsl import ENTIDADES_VALIDAS  # noqa: PLC0415

    if not entidad_nombre or entidad_nombre not in ENTIDADES_VALIDAS or empresa is None:
        return
    config = get_config_activa(empresa)
    if not config:
        return

    merged: dict[str, Any] = {}
    if instance is not None:
        for f in instance._meta.concrete_fields:
            merged[f.name] = getattr(instance, f.name, None)
        for extra_attr in ("datos_personalizados", "datos", "metadata"):
            if hasattr(instance, extra_attr):
                merged[extra_attr] = getattr(instance, extra_attr)
    if isinstance(raw_data, dict):
        for k, v in raw_data.items():
            if k not in validated_data:
                merged[k] = v
    merged.update(validated_data)

    errores: list[str] = []
    errores.extend(validar_campos_declarativos(entidad_nombre, merged, empresa))
    errores.extend(evaluar_reglas_declarativas(entidad_nombre, merged, empresa))
    if errores:
        raise serializers.ValidationError({"personalizacion": errores})
