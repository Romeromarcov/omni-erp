"""Servicio idempotente de revaluación cambiaria mensual NIC 21."""

from __future__ import annotations

import calendar
import uuid
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Any

from django.db import transaction

from apps.contabilidad.models import AsientoContable, DetalleAsiento, MapeoContable, PlanCuentas
from apps.contabilidad.services import (
    AsientoError,
    AsientoValidacionError,
    _validar_anio_mes,
    crear_asiento_compuesto,
    validar_periodo_contable_abierto,
)

if TYPE_CHECKING:
    from apps.core.models import Empresa, Usuarios

_CENT = Decimal("0.01")
_CERO = Decimal("0.00")


def _resolver_cuentas_diferencial(
    empresa: Empresa,
    *,
    cuenta_ganancia: PlanCuentas | None,
    cuenta_perdida: PlanCuentas | None,
) -> tuple[PlanCuentas | None, PlanCuentas | None]:
    gan = cuenta_ganancia
    per = cuenta_perdida
    if gan is None:
        m_gan = (
            MapeoContable.objects.select_related("cuenta_haber")
            .filter(id_empresa=empresa, tipo_asiento="GANANCIA_CAMBIARIA", activo=True)
            .first()
        )
        if m_gan is not None:
            gan = m_gan.cuenta_haber
    if per is None:
        m_per = (
            MapeoContable.objects.select_related("cuenta_debe")
            .filter(id_empresa=empresa, tipo_asiento="PERDIDA_CAMBIARIA", activo=True)
            .first()
        )
        if m_per is not None:
            per = m_per.cuenta_debe
    return gan, per


def _resolver_tasa_cierre_a_base(
    empresa: Empresa,
    moneda_origen: Any,
    moneda_base: Any,
    fecha_corte: date,
    tasa_cierre_override: Decimal | None,
) -> Decimal:
    if tasa_cierre_override is not None:
        val = Decimal(str(tasa_cierre_override))
        if val <= Decimal("0"):
            raise AsientoValidacionError("La tasa de cierre debe ser mayor a cero.")
        return val

    from apps.finanzas.services import TasaCambioError
    from apps.finanzas.services_trimonetario import obtener_tasa_por_tipo

    try:
        tasa_obj = obtener_tasa_por_tipo(
            moneda_origen,
            moneda_base,
            empresa=empresa,
            fecha=fecha_corte,
        )
        return Decimal(str(tasa_obj.valor_tasa))
    except TasaCambioError as exc:
        raise AsientoValidacionError(
            f"No se encontró tasa de cierre entre {moneda_origen.codigo_iso} y {moneda_base.codigo_iso} "
            f"para {fecha_corte.isoformat()}."
        ) from exc


@transaction.atomic
def ejecutar_revaluacion_cambiaria_mensual(
    empresa: Empresa,
    anio: int,
    mes: int,
    *,
    tasa_cierre: Decimal | None = None,
    usuario: Usuarios | None = None,
    ambito: str = "FISCAL",
    cuenta_ganancia: PlanCuentas | None = None,
    cuenta_perdida: PlanCuentas | None = None,
    cuentas_ids: list[uuid.UUID | str] | None = None,
) -> dict[str, Any]:
    """Ejecuta de forma idempotente la revaluación de cierre mensual NIC 21 sobre saldos monetarios en ME."""
    from apps.finanzas.services_trimonetario import obtener_moneda_referencia_empresa

    _validar_anio_mes(anio, mes)
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    fecha_corte = date(anio, mes, ultimo_dia)
    ambito_norm = str(ambito or "FISCAL").strip().upper()
    if ambito_norm not in ("FISCAL", "GERENCIAL"):
        raise AsientoValidacionError(f"Ámbito inválido para revaluación NIC 21: {ambito!r}.")

    validar_periodo_contable_abierto(empresa, fecha_corte)

    doc_id = uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"omni:revaluacion-nic21:{empresa.pk}:{anio:04d}-{mes:02d}:{ambito_norm}",
    )
    existente = (
        AsientoContable.objects.filter(
            id_empresa=empresa,
            id_documento_origen=doc_id,
            nombre_modelo_origen="RevaluacionNIC21",
            estado_asiento="APROBADO",
            contra_asiento__isnull=True,
            asiento_revertido__isnull=True,
        )
        .prefetch_related("detalleasiento_set__id_cuenta_contable")
        .first()
    )
    if existente is not None:
        return {
            "anio": anio,
            "mes": mes,
            "fecha_corte": fecha_corte.isoformat(),
            "ambito": ambito_norm,
            "ya_existia": True,
            "asiento": existente,
            "asiento_id": str(existente.pk),
            "numero_asiento": existente.numero_asiento,
            "cuentas_revaluadas": existente.detalleasiento_set.count(),
            "diferencia_neta": _CERO,
            "detalles": [],
        }

    moneda_base = getattr(empresa, "id_moneda_base", None)
    if moneda_base is None:
        raise AsientoValidacionError("La empresa debe tener una moneda base configurada para ejecutar NIC 21.")

    moneda_pais_id = getattr(empresa, "id_moneda_pais_id", None)
    moneda_ref = obtener_moneda_referencia_empresa(empresa)
    moneda_ref_id = getattr(moneda_ref, "pk", None)

    cuentas_qs = (
        PlanCuentas.objects.filter(
            id_empresa=empresa,
            activo=True,
            es_imputable=True,
            id_moneda__isnull=False,
        )
        .exclude(id_moneda=moneda_base)
        .select_related("id_moneda")
    )
    if cuentas_ids:
        cuentas_qs = cuentas_qs.filter(pk__in=cuentas_ids)

    cuentas_monetarias = list(cuentas_qs.order_by("codigo_cuenta"))
    if not cuentas_monetarias:
        return {
            "anio": anio,
            "mes": mes,
            "fecha_corte": fecha_corte.isoformat(),
            "ambito": ambito_norm,
            "ya_existia": False,
            "asiento": None,
            "asiento_id": None,
            "numero_asiento": None,
            "cuentas_revaluadas": 0,
            "diferencia_neta": _CERO,
            "detalles": [],
        }

    lineas_ajuste: list[dict[str, Any]] = []
    detalles_resumen: list[dict[str, Any]] = []
    neto_diferencia = _CERO
    neto_no_ref = _CERO
    hay_cuenta_ref = False
    hubo_no_ref = False

    for cta in cuentas_monetarias:
        movs = list(
            DetalleAsiento.objects.filter(
                id_asiento__id_empresa=empresa,
                id_asiento__estado_asiento="APROBADO",
                id_asiento__ambito=ambito_norm,
                id_asiento__fecha_asiento__lte=fecha_corte,
                id_cuenta_contable=cta,
            ).select_related("id_asiento")
        )
        if not movs:
            continue

        saldo_funcional = _CERO
        saldo_me = _CERO
        for det in movs:
            d_base = Decimal(str(det.debe))
            h_base = Decimal(str(det.haber))
            saldo_funcional += d_base - h_base

            if (
                moneda_ref_id is not None
                and cta.id_moneda_id == moneda_ref_id
                and (det.debe_referencia is not None or det.haber_referencia is not None)
            ):
                d_me = Decimal(str(det.debe_referencia or "0"))
                h_me = Decimal(str(det.haber_referencia or "0"))
                saldo_me += d_me - h_me
            elif (
                moneda_pais_id is not None
                and cta.id_moneda_id == moneda_pais_id
                and (det.debe_pais is not None or det.haber_pais is not None)
            ):
                d_me = Decimal(str(det.debe_pais or "0"))
                h_me = Decimal(str(det.haber_pais or "0"))
                saldo_me += d_me - h_me
            elif det.tasa_bcv_aplicada and Decimal(str(det.tasa_bcv_aplicada)) > Decimal("0"):
                tasa_hist = Decimal(str(det.tasa_bcv_aplicada))
                saldo_me += (d_base - h_base) / tasa_hist
            elif det.tasa_referencia_aplicada and Decimal(str(det.tasa_referencia_aplicada)) > Decimal("0"):
                tasa_hist = Decimal(str(det.tasa_referencia_aplicada))
                saldo_me += (d_base - h_base) / tasa_hist
            else:
                tasa_hist = _resolver_tasa_cierre_a_base(
                    empresa,
                    cta.id_moneda,
                    moneda_base,
                    det.id_asiento.fecha_asiento,
                    None,
                )
                saldo_me += (d_base - h_base) / tasa_hist

        saldo_funcional = saldo_funcional.quantize(_CENT, rounding=ROUND_HALF_UP)
        saldo_me = saldo_me.quantize(_CENT, rounding=ROUND_HALF_UP)
        if saldo_me == _CERO and saldo_funcional == _CERO:
            continue

        tasa_cierre_eff = _resolver_tasa_cierre_a_base(
            empresa,
            cta.id_moneda,
            moneda_base,
            fecha_corte,
            tasa_cierre,
        )
        saldo_cierre = (saldo_me * tasa_cierre_eff).quantize(_CENT, rounding=ROUND_HALF_UP)
        ajuste = (saldo_cierre - saldo_funcional).quantize(_CENT, rounding=ROUND_HALF_UP)
        if ajuste == _CERO:
            continue

        es_cta_ref = moneda_ref_id is not None and cta.id_moneda_id == moneda_ref_id
        if es_cta_ref:
            hay_cuenta_ref = True
        else:
            hubo_no_ref = True
            neto_no_ref = (neto_no_ref + ajuste).quantize(_CENT, rounding=ROUND_HALF_UP)

        moneda_iso_cta = cta.id_moneda.codigo_iso if cta.id_moneda is not None else ""
        neto_diferencia = (neto_diferencia + ajuste).quantize(_CENT, rounding=ROUND_HALF_UP)
        lineas_ajuste.append(
            {
                "cuenta": cta,
                "debe": ajuste if ajuste > _CERO else _CERO,
                "haber": abs(ajuste) if ajuste < _CERO else _CERO,
                "debe_pais": ajuste
                if (moneda_pais_id == moneda_base.pk and ajuste > _CERO)
                else (_CERO if moneda_pais_id == moneda_base.pk else None),
                "haber_pais": abs(ajuste)
                if (moneda_pais_id == moneda_base.pk and ajuste < _CERO)
                else (_CERO if moneda_pais_id == moneda_base.pk else None),
                "debe_referencia": _CERO if es_cta_ref else None,
                "haber_referencia": _CERO if es_cta_ref else None,
                "descripcion_detalle": (
                    f"Revaluación NIC 21 {cta.codigo_cuenta} ({moneda_iso_cta}) "
                    f"saldo ME={saldo_me} @ {tasa_cierre_eff}"
                ),
            }
        )
        detalles_resumen.append(
            {
                "id_cuenta_contable": str(cta.pk),
                "codigo_cuenta": cta.codigo_cuenta,
                "nombre_cuenta": cta.nombre_cuenta,
                "moneda_iso": moneda_iso_cta,
                "saldo_me": saldo_me,
                "saldo_libros": saldo_funcional,
                "saldo_cierre": saldo_cierre,
                "ajuste": ajuste,
                "tasa_cierre": tasa_cierre_eff,
            }
        )

    if not lineas_ajuste:
        return {
            "anio": anio,
            "mes": mes,
            "fecha_corte": fecha_corte.isoformat(),
            "ambito": ambito_norm,
            "ya_existia": False,
            "asiento": None,
            "asiento_id": None,
            "numero_asiento": None,
            "cuentas_revaluadas": 0,
            "diferencia_neta": _CERO,
            "detalles": [],
        }

    cta_gan, cta_per = _resolver_cuentas_diferencial(
        empresa,
        cuenta_ganancia=cuenta_ganancia,
        cuenta_perdida=cuenta_perdida,
    )

    ref_kwargs: dict[str, Any] = {}
    if hay_cuenta_ref:
        if not hubo_no_ref or neto_no_ref == _CERO:
            ref_kwargs = {"debe_referencia": _CERO, "haber_referencia": _CERO}
        else:
            from apps.contabilidad.services import _calcular_importes_trimonetarios_linea

            ref_monto = _calcular_importes_trimonetarios_linea(empresa, abs(neto_no_ref), fecha_corte)["referencia"]
            if ref_monto is None:
                ref_kwargs = {"debe_referencia": _CERO, "haber_referencia": _CERO}
            elif neto_no_ref > _CERO:
                ref_kwargs = {"debe_referencia": _CERO, "haber_referencia": ref_monto}
            else:
                ref_kwargs = {"debe_referencia": ref_monto, "haber_referencia": _CERO}

    if neto_diferencia > _CERO:
        if cta_gan is None:
            raise AsientoError("Configure el Mapeo Contable GANANCIA_CAMBIARIA para registrar la revaluación NIC 21.")
        lineas_ajuste.append(
            {
                "cuenta": cta_gan,
                "debe": _CERO,
                "haber": neto_diferencia,
                **ref_kwargs,
                "descripcion_detalle": f"Ganancia cambiaria no realizada NIC 21 {anio:04d}-{mes:02d}",
            }
        )
    elif neto_diferencia < _CERO:
        if cta_per is None:
            raise AsientoError("Configure el Mapeo Contable PERDIDA_CAMBIARIA para registrar la revaluación NIC 21.")
        lineas_ajuste.append(
            {
                "cuenta": cta_per,
                "debe": abs(neto_diferencia),
                "haber": _CERO,
                **ref_kwargs,
                "descripcion_detalle": f"Pérdida cambiaria no realizada NIC 21 {anio:04d}-{mes:02d}",
            }
        )
    else:
        # Ajuste neto exactamente cero entre varias cuentas: las líneas ya suman 0, no hace falta línea contrapartida
        pass

    class _DocRevaluacion:
        pk = doc_id
        nombre_modelo_asiento = "RevaluacionNIC21"

    base_num = f"REV-NIC21-{anio:04d}{mes:02d}-{ambito_norm[:3]}"
    numero_asiento = base_num
    seq = 2
    while AsientoContable.objects.filter(id_empresa=empresa, numero_asiento=numero_asiento).exists():
        numero_asiento = f"{base_num}-{seq}"
        seq += 1

    asiento = crear_asiento_compuesto(
        empresa=empresa,
        fecha_asiento=fecha_corte,
        descripcion=f"Revaluación cambiaria mensual NIC 21 {anio:04d}-{mes:02d} ({ambito_norm})",
        lineas=lineas_ajuste,
        documento=_DocRevaluacion(),
        tipo="VARIOS",
        usuario=usuario,
        ambito=ambito_norm,
        numero_asiento=numero_asiento,
        aprobar=True,
    )

    return {
        "anio": anio,
        "mes": mes,
        "fecha_corte": fecha_corte.isoformat(),
        "ambito": ambito_norm,
        "ya_existia": False,
        "asiento": asiento,
        "asiento_id": str(asiento.pk),
        "numero_asiento": asiento.numero_asiento,
        "cuentas_revaluadas": len(detalles_resumen),
        "diferencia_neta": neto_diferencia,
        "detalles": detalles_resumen,
    }
