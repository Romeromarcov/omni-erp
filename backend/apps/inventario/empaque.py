"""Conversión logística Cajas + Unidades Sueltas reutilizable (Plan 12 · Ola C)."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


def _formatear_cantidad_etiqueta(valor: Decimal | int) -> str:
    if isinstance(valor, int) and not isinstance(valor, bool):
        return str(valor)
    dec = Decimal(str(valor))
    if dec == dec.to_integral_value():
        return str(int(dec))
    texto = format(dec.normalize(), "f")
    return texto.rstrip("0").rstrip(".") if "." in texto else texto


def formatear_cajas_y_unidades(
    cantidad: Decimal | int,
    unidades_por_caja: int,
) -> dict[str, Any]:
    """Descompone una cantidad en unidad base en cajas maestras + unidades sueltas.

    Reglas:
    - Si ``unidades_por_caja <= 1``: ``{"cajas": 0, "unidades_sueltas": cantidad, "etiqueta": "<N> und"}``.
    - Si ``unidades_por_caja > 1``: divide en ``cajas = int(cantidad // unidades_por_caja)`` y
      ``unidades_sueltas = cantidad - cajas * unidades_por_caja``, generando etiqueta legible
      ``"3 cj + 4 und"``, ``"3 cj"`` o ``"4 und"``.
    """
    es_entero_puro = isinstance(cantidad, int) and not isinstance(cantidad, bool)
    try:
        upb = int(unidades_por_caja or 1)
    except (TypeError, ValueError):
        upb = 1

    if es_entero_puro:
        cant_int = int(cantidad)
        if upb <= 1 or cant_int <= 0:
            return {
                "cajas": 0,
                "unidades_sueltas": cant_int,
                "etiqueta": f"{_formatear_cantidad_etiqueta(cant_int)} und",
            }
        cajas = cant_int // upb
        sueltas_int = cant_int % upb
        if cajas > 0 and sueltas_int > 0:
            etiqueta = f"{cajas} cj + {sueltas_int} und"
        elif cajas > 0:
            etiqueta = f"{cajas} cj"
        else:
            etiqueta = f"{sueltas_int} und"
        return {
            "cajas": cajas,
            "unidades_sueltas": sueltas_int,
            "etiqueta": etiqueta,
        }

    try:
        cant_dec = cantidad if isinstance(cantidad, Decimal) else Decimal(str(cantidad))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"Cantidad inválida para empaque: {cantidad!r}") from exc
    if not cant_dec.is_finite():
        raise ValueError(f"Cantidad no finita para empaque: {cantidad!r}")

    if upb <= 1 or cant_dec <= Decimal("0"):
        sueltas_base: Decimal | int = (
            int(cant_dec)
            if cant_dec == cant_dec.to_integral_value() and not isinstance(cantidad, Decimal)
            else cant_dec
        )
        return {
            "cajas": 0,
            "unidades_sueltas": sueltas_base,
            "etiqueta": f"{_formatear_cantidad_etiqueta(cant_dec)} und",
        }

    upb_dec = Decimal(upb)
    cajas = int(cant_dec // upb_dec)
    resto = cant_dec - (Decimal(cajas) * upb_dec)
    if resto == resto.to_integral_value():
        resto_out: Decimal = Decimal(int(resto))
    else:
        resto_out = resto.normalize()

    if cajas > 0 and resto_out > Decimal("0"):
        etiqueta = f"{cajas} cj + {_formatear_cantidad_etiqueta(resto_out)} und"
    elif cajas > 0:
        etiqueta = f"{cajas} cj"
    else:
        etiqueta = f"{_formatear_cantidad_etiqueta(resto_out)} und"

    return {
        "cajas": cajas,
        "unidades_sueltas": resto_out,
        "etiqueta": etiqueta,
    }


def etiqueta_resumen_totales(total_cajas: int, total_unidades_sueltas: Decimal | int) -> str:
    """Construye la etiqueta agregada ``'X cj + Y und'`` para totales de parada o ruta."""
    dec_u = Decimal(str(total_unidades_sueltas or 0))
    if total_cajas > 0 and dec_u > Decimal("0"):
        return f"{total_cajas} cj + {_formatear_cantidad_etiqueta(dec_u)} und"
    if total_cajas > 0:
        return f"{total_cajas} cj"
    return f"{_formatear_cantidad_etiqueta(dec_u)} und"
