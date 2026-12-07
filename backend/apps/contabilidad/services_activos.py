"""Servicios de Activos Fijos y Depreciación Mensual Automática (R2R)."""

from __future__ import annotations

import calendar
import uuid
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Any

from django.db import transaction

from apps.contabilidad.models import ActivoFijo, DepreciacionActivo
from apps.contabilidad.services import (
    AsientoValidacionError,
    _validar_anio_mes,
    crear_asiento_compuesto,
    validar_periodo_contable_abierto,
)

if TYPE_CHECKING:
    from apps.core.models import Empresa, Usuarios

_CENT = Decimal("0.01")
_CERO = Decimal("0.00")


@transaction.atomic
def ejecutar_depreciacion_mensual(
    empresa: Empresa,
    anio: int,
    mes: int,
    usuario: Usuarios | None = None,
) -> dict[str, Any]:
    """Ejecuta la depreciación lineal mensual idempotente y genera el asiento compuesto."""
    _validar_anio_mes(anio, mes)
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    fecha_corte = date(anio, mes, ultimo_dia)
    validar_periodo_contable_abierto(empresa, fecha_corte)

    activos = list(
        ActivoFijo.objects.select_for_update(of=("self",))
        .select_related(
            "cuenta_activo",
            "cuenta_depreciacion_acumulada",
            "cuenta_gasto_depreciacion",
            "id_centro_costo",
        )
        .filter(id_empresa=empresa, activo=True, estado="ACTIVO")
        .order_by("codigo")
    )

    existentes_ids = set(
        DepreciacionActivo.objects.filter(
            id_empresa=empresa,
            anio=anio,
            mes=mes,
            activo=True,
        ).values_list("id_activo_id", flat=True)
    )

    por_ambito: dict[str, list[dict[str, Any]]] = {}
    pendientes_crear: list[tuple[ActivoFijo, Decimal, Decimal, Decimal]] = []

    for af in activos:
        if af.pk in existentes_ids:
            continue
        fecha_inicio = af.fecha_inicio_depreciacion or af.fecha_adquisicion
        if fecha_inicio > fecha_corte:
            continue

        base_depreciable = (Decimal(str(af.costo_adquisicion)) - Decimal(str(af.valor_residual))).quantize(
            _CENT, rounding=ROUND_HALF_UP
        )
        dep_acum = Decimal(str(af.depreciacion_acumulada)).quantize(_CENT, rounding=ROUND_HALF_UP)
        restante = (base_depreciable - dep_acum).quantize(_CENT, rounding=ROUND_HALF_UP)
        if restante <= _CERO:
            af.estado = "DEPRECIADO"
            af.save(update_fields=["estado", "fecha_actualizacion"])
            continue

        cuotas_previas = DepreciacionActivo.objects.filter(id_activo=af, activo=True).count()
        if cuotas_previas + 1 >= int(af.vida_util_meses):
            monto = restante
        else:
            cuota_mensual = (base_depreciable / Decimal(int(af.vida_util_meses))).quantize(
                _CENT, rounding=ROUND_HALF_UP
            )
            monto = min(cuota_mensual, restante)

        if monto <= _CERO:
            continue

        nueva_dep_acum = (dep_acum + monto).quantize(_CENT, rounding=ROUND_HALF_UP)
        valor_libros = (Decimal(str(af.costo_adquisicion)) - nueva_dep_acum).quantize(_CENT, rounding=ROUND_HALF_UP)

        ambito_af = str(af.ambito or "FISCAL").strip().upper()
        lineas_amb = por_ambito.setdefault(ambito_af, [])
        lineas_amb.append(
            {
                "cuenta": af.cuenta_gasto_depreciacion,
                "centro_costo": af.id_centro_costo,
                "debe": monto,
                "haber": _CERO,
                "descripcion_detalle": f"Depreciación {af.codigo} ({af.nombre}) {anio:04d}-{mes:02d}",
            }
        )
        lineas_amb.append(
            {
                "cuenta": af.cuenta_depreciacion_acumulada,
                "centro_costo": af.id_centro_costo,
                "debe": _CERO,
                "haber": monto,
                "descripcion_detalle": f"Dep. acum. {af.codigo} ({af.nombre}) {anio:04d}-{mes:02d}",
            }
        )
        pendientes_crear.append((af, monto, nueva_dep_acum, valor_libros))

    if not pendientes_crear:
        return {
            "anio": anio,
            "mes": mes,
            "fecha_depreciacion": fecha_corte.isoformat(),
            "activos_depreciados": 0,
            "monto_total": _CERO,
            "asientos": [],
            "depreciaciones": [],
        }

    asientos_por_ambito: dict[str, Any] = {}
    for ambito_af, lineas_amb in por_ambito.items():
        doc_id = uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"omni:depreciacion-mensual:{empresa.pk}:{anio:04d}-{mes:02d}:{ambito_af}",
        )

        class _DocDep:
            pk = doc_id
            nombre_modelo_asiento = "DepreciacionActivo"

        asiento = crear_asiento_compuesto(
            empresa=empresa,
            fecha_asiento=fecha_corte,
            descripcion=f"Depreciación mensual de activos fijos {anio:04d}-{mes:02d} ({ambito_af})",
            lineas=lineas_amb,
            documento=_DocDep(),
            tipo="DEPRECIACION_ACTIVO",
            usuario=usuario,
            ambito=ambito_af,
            aprobar=True,
        )
        asientos_por_ambito[ambito_af] = asiento

    creadas: list[DepreciacionActivo] = []
    monto_total = _CERO
    for af, monto, nueva_dep_acum, valor_libros in pendientes_crear:
        ambito_af = str(af.ambito or "FISCAL").strip().upper()
        asiento_af = asientos_por_ambito[ambito_af]
        dep_obj = DepreciacionActivo.objects.create(
            id_empresa=empresa,
            id_activo=af,
            anio=anio,
            mes=mes,
            fecha_depreciacion=fecha_corte,
            monto_depreciado=monto,
            depreciacion_acumulada_posterior=nueva_dep_acum,
            valor_libros_posterior=valor_libros,
            asiento_contable=asiento_af,
            usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
        )
        creadas.append(dep_obj)
        monto_total = (monto_total + monto).quantize(_CENT, rounding=ROUND_HALF_UP)

        base_dep = (Decimal(str(af.costo_adquisicion)) - Decimal(str(af.valor_residual))).quantize(
            _CENT, rounding=ROUND_HALF_UP
        )
        af.depreciacion_acumulada = nueva_dep_acum
        if nueva_dep_acum >= base_dep:
            af.estado = "DEPRECIADO"
        af.save(update_fields=["depreciacion_acumulada", "estado", "fecha_actualizacion"])

    return {
        "anio": anio,
        "mes": mes,
        "fecha_depreciacion": fecha_corte.isoformat(),
        "activos_depreciados": len(creadas),
        "monto_total": monto_total,
        "asientos": [str(a.pk) for a in asientos_por_ambito.values()],
        "depreciaciones": creadas,
    }


@transaction.atomic
def dar_de_baja_activo_fijo(activo: ActivoFijo, *, motivo: str = "") -> ActivoFijo:
    af_locked = ActivoFijo.objects.select_for_update().get(pk=activo.pk)
    if af_locked.estado == "BAJA":
        raise AsientoValidacionError("El activo fijo ya fue dado de baja.")
    af_locked.estado = "BAJA"
    if motivo.strip():
        nota = f"Baja: {motivo.strip()}"
        af_locked.descripcion = f"{af_locked.descripcion}\n{nota}".strip() if af_locked.descripcion else nota
    af_locked.save(update_fields=["estado", "descripcion", "fecha_actualizacion"])
    return af_locked
