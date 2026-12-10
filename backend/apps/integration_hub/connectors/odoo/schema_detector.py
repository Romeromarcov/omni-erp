"""Autodetección SOLO LECTURA de capacidades de esquema Odoo 18 vs Odoo 20 GS360.

Reglas críticas:
  1. Solo invoca ``fields_get`` (parte de la whitelist de solo lectura
     ``fields_get``, ``search_read``, ``read``, ``search_count``, ``read_group``).
  2. Cachea en memoria por instancia/modelo para no repetir llamadas XML-RPC.
  3. Fallback silencioso al esquema legacy Odoo 18 (``set()``) si un mock de test
     no configura ``fields_get``, devuelve algo distinto a ``dict`` o lanza excepción.
"""

from __future__ import annotations

from typing import Any

ODOO_READ_ONLY_METHODS: frozenset[str] = frozenset(
    {
        "fields_get",
        "search_read",
        "read",
        "search_count",
        "read_group",
    }
)

_PERSON_TYPE_G360_MAP: dict[str, str] = {
    "PNR": "PNR",
    "PNNR": "PNNR",
    "PJD": "PJDO",
    "PJDO": "PJDO",
    "PJND": "PJND",
}


def mapear_tipo_persona_g360(raw: Any) -> str:
    """Normaliza ``res.partner.person_type`` de Odoo 20 GS360 (``PJD`` -> ``PJDO``)."""
    if raw in (None, False, ""):
        return ""
    clave = str(raw).strip().upper()
    return _PERSON_TYPE_G360_MAP.get(clave, "")


def detectar_campos_modelo(
    client_or_execute: Any,
    model_name: str,
    candidatos: tuple[str, ...] | list[str] | set[str] | None = None,
    *,
    cache: dict[str, set[str]] | None = None,
) -> set[str]:
    """
    Detecta mediante ``fields_get`` (cacheado) qué campos existen en ``model_name``.

    Acepta tanto un cliente con método ``.call(model, method, args, kwargs)`` como una
    función ``execute(model, method, args, kwargs)``. Si ``fields_get`` falla o no
    devuelve ``dict``, hace fallback silencioso a ``set()`` (esquema legacy Odoo 18).
    """
    cache_key = str(model_name)
    campos_totales: set[str] | None = cache.get(cache_key) if cache is not None else None

    if campos_totales is None:
        try:
            if hasattr(client_or_execute, "call") and callable(client_or_execute.call):
                resp = client_or_execute.call(
                    model_name,
                    "fields_get",
                    [[]],
                    {"attributes": ["string"]},
                )
            elif callable(client_or_execute):
                resp = client_or_execute(
                    model_name,
                    "fields_get",
                    [[]],
                    {"attributes": ["string"]},
                )
            else:
                resp = None
            campos_totales = {str(k) for k in resp.keys()} if isinstance(resp, dict) else set()
        except Exception:
            campos_totales = set()

        if cache is not None:
            cache[cache_key] = campos_totales

    if candidatos is not None:
        return campos_totales & {str(c) for c in candidatos}
    return set(campos_totales)


def esquema_g360_disponible(
    client_or_execute: Any,
    model_name: str,
    campo_ancla: str = "g360_amount_total_ext",
    *,
    cache: dict[str, set[str]] | None = None,
) -> bool:
    """Retorna ``True`` si ``campo_ancla`` existe en ``model_name`` de la instancia conectada."""
    return campo_ancla in detectar_campos_modelo(client_or_execute, model_name, cache=cache)
