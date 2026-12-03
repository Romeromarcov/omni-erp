"""Liquidación y Declaración Mensual de IVA (Forma 30 SENIAT)."""

from __future__ import annotations

import calendar
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db import transaction

from apps.contabilidad.models import MapeoContable, PlanCuentas
from apps.contabilidad.services import AsientoError, crear_asiento_compuesto

from .libros_seniat import _factor_conversion_ves, _filas_libro_compras, _filas_libro_ventas
from .models import ComprobanteRetencionIVA, DeclaracionIVA
from .services_retenciones import RetencionFiscalError

_CERO = Decimal("0.00")
_CENT = Decimal("0.01")


def _q2(valor: Any) -> Decimal:
    return Decimal(str(valor or 0)).quantize(_CENT, rounding=ROUND_HALF_UP)


@transaction.atomic
def calcular_declaracion_iva(
    empresa,
    anio: int,
    mes: int,
    *,
    excedente_anterior_manual: Decimal | None = None,
    guardar: bool = True,
    observaciones: str = "",
) -> dict[str, Any]:
    """Calcula la liquidación mensual de IVA (Débito - Crédito - Retenciones IVA Clientes - Excedente anterior)."""
    if mes < 1 or mes > 12:
        raise RetencionFiscalError("El mes de liquidación de IVA debe estar entre 1 y 12.")

    ultimo_dia = calendar.monthrange(anio, mes)[1]
    fecha_inicio = date(anio, mes, 1)
    fecha_fin = date(anio, mes, ultimo_dia)
    periodo = f"{anio:04d}{mes:02d}"

    filas_ventas = _filas_libro_ventas(empresa, fecha_inicio, fecha_fin)
    filas_compras = _filas_libro_compras(empresa, fecha_inicio, fecha_fin)

    debito_fiscal = _q2(sum((Decimal(f[6]) for f in filas_ventas), _CERO))
    credito_fiscal = _q2(sum((Decimal(f[6]) for f in filas_compras), _CERO))

    # Retenciones IVA soportadas por nuestros clientes (tipo_operacion="VENTA", EMITIDO en el período)
    ret_qs = ComprobanteRetencionIVA.objects.filter(
        id_empresa=empresa,
        periodo_impositivo=periodo,
        tipo_operacion="VENTA",
        estado="EMITIDO",
        activo=True,
    ).select_related("factura_venta", "factura_venta__id_moneda")

    cache_tasas: dict = {}
    retenciones_clientes = _CERO
    for r in ret_qs:
        fv = r.factura_venta
        factor = (
            _factor_conversion_ves(
                empresa, fv.id_moneda, getattr(fv, "tasa_cambio", None), r.fecha_emision, cache_tasas
            )
            if fv is not None
            else Decimal("1")
        )
        retenciones_clientes = _q2(retenciones_clientes + Decimal(str(r.monto_retenido)) * factor)

    if excedente_anterior_manual is not None:
        excedente_ant = max(_CERO, _q2(excedente_anterior_manual))
    else:
        prev_anio = anio - 1 if mes == 1 else anio
        prev_mes = 12 if mes == 1 else mes - 1
        prev = DeclaracionIVA.objects.filter(id_empresa=empresa, anio=prev_anio, mes=prev_mes, activo=True).first()
        excedente_ant = _q2(prev.excedente_trasladable) if prev is not None else _CERO

    neto = _q2(debito_fiscal - credito_fiscal - retenciones_clientes - excedente_ant)
    if neto > _CERO:
        iva_por_pagar = neto
        excedente_trasladable = _CERO
    else:
        iva_por_pagar = _CERO
        excedente_trasladable = abs(neto)

    declaracion = None
    if guardar:
        existente = DeclaracionIVA.objects.select_for_update().filter(id_empresa=empresa, anio=anio, mes=mes).first()
        if existente is not None and existente.estado == "CONTABILIZADA":
            raise RetencionFiscalError(
                f"La declaración de IVA {periodo} ya está CONTABILIZADA y no puede recalcularse."
            )
        declaracion, _ = DeclaracionIVA.objects.update_or_create(
            id_empresa=empresa,
            anio=anio,
            mes=mes,
            defaults={
                "periodo_impositivo": periodo,
                "debito_fiscal": debito_fiscal,
                "credito_fiscal": credito_fiscal,
                "retenciones_iva_clientes": retenciones_clientes,
                "excedente_anterior": excedente_ant,
                "iva_por_pagar": iva_por_pagar,
                "excedente_trasladable": excedente_trasladable,
                "observaciones": observaciones or "",
                "activo": True,
            },
        )

    return {
        "declaracion_id": str(declaracion.pk) if declaracion is not None else None,
        "declaracion": declaracion,
        "anio": anio,
        "mes": mes,
        "periodo_impositivo": periodo,
        "debito_fiscal": debito_fiscal,
        "credito_fiscal": credito_fiscal,
        "retenciones_iva_clientes": retenciones_clientes,
        "excedente_anterior": excedente_ant,
        "iva_por_pagar": iva_por_pagar,
        "excedente_trasladable": excedente_trasladable,
        "estado": declaracion.estado if declaracion is not None else "SIMULACION",
    }


def _buscar_cuenta(
    empresa, *, tipo_mapeo: str | None = None, usar_haber: bool = False, codigos: list[str] | None = None
):
    if tipo_mapeo:
        mapeo = (
            MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento=tipo_mapeo, activo=True)
            .select_related("cuenta_debe", "cuenta_haber")
            .first()
        )
        if mapeo is not None:
            cta = mapeo.cuenta_haber if usar_haber else mapeo.cuenta_debe
            if cta is not None and cta.activo and getattr(cta, "es_imputable", True):
                return cta
    if codigos:
        return (
            PlanCuentas.objects.filter(id_empresa=empresa, codigo_cuenta__in=codigos, activo=True, es_imputable=True)
            .order_by("codigo_cuenta")
            .first()
        )
    return None


@transaction.atomic
def contabilizar_declaracion_iva(
    declaracion: DeclaracionIVA,
    *,
    usuario=None,
    fecha_asiento: date | None = None,
) -> DeclaracionIVA:
    """Contabiliza idempotente el cierre mensual de IVA dejando el neto por pagar o excedente a compensar."""
    locked = DeclaracionIVA.objects.select_for_update().select_related("id_empresa").get(pk=declaracion.pk)
    if locked.estado == "CONTABILIZADA":
        return locked

    empresa = locked.id_empresa
    ultimo_dia = calendar.monthrange(locked.anio, locked.mes)[1]
    fecha_doc = fecha_asiento or date(locked.anio, locked.mes, ultimo_dia)

    debito = _q2(locked.debito_fiscal)
    credito = _q2(locked.credito_fiscal)
    retenciones = _q2(locked.retenciones_iva_clientes)
    exc_ant = _q2(locked.excedente_anterior)
    por_pagar = _q2(locked.iva_por_pagar)
    exc_nuevo = _q2(locked.excedente_trasladable)

    # Identidad: debito + exc_nuevo == credito + retenciones + exc_ant + por_pagar
    if all(v == _CERO for v in (debito, credito, retenciones, exc_ant, por_pagar, exc_nuevo)):
        locked.estado = "CONTABILIZADA"
        locked.fecha_presentacion = locked.fecha_presentacion or fecha_doc
        locked.save(update_fields=["estado", "fecha_presentacion", "fecha_actualizacion"])
        return locked

    cta_debito = _buscar_cuenta(empresa, tipo_mapeo="VENTA_IVA", usar_haber=True, codigos=["2.1.02", "2.1.02.01"])
    cta_credito = _buscar_cuenta(empresa, tipo_mapeo="GASTO_IVA", usar_haber=False, codigos=["1.1.05", "1.1.05.01"])
    cta_ret_cli = (
        _buscar_cuenta(empresa, tipo_mapeo="RETENCION_IVA_VENTA", usar_haber=False, codigos=["1.1.06", "1.1.05"])
        or cta_credito
    )
    cta_iva_pagar = _buscar_cuenta(empresa, codigos=["2.1.09", "2.1.02", "2.1.01"]) or cta_debito

    lineas: list[dict[str, Any]] = []
    if debito > _CERO:
        if cta_debito is None:
            raise AsientoError("No se encontró cuenta contable de Débito Fiscal IVA (2.1.02).")
        lineas.append(
            {
                "cuenta": cta_debito,
                "debe": debito,
                "haber": _CERO,
                "descripcion_detalle": f"Cierre Débito Fiscal IVA {locked.periodo_impositivo}",
            }
        )
    if credito > _CERO:
        if cta_credito is None:
            raise AsientoError("No se encontró cuenta contable de Crédito Fiscal IVA (1.1.05).")
        lineas.append(
            {
                "cuenta": cta_credito,
                "debe": _CERO,
                "haber": credito,
                "descripcion_detalle": f"Cierre Crédito Fiscal IVA {locked.periodo_impositivo}",
            }
        )
    if retenciones > _CERO:
        if cta_ret_cli is None:
            raise AsientoError("No se encontró cuenta contable de Retenciones IVA Clientes (1.1.06).")
        lineas.append(
            {
                "cuenta": cta_ret_cli,
                "debe": _CERO,
                "haber": retenciones,
                "descripcion_detalle": f"Compensación Retenciones IVA Clientes {locked.periodo_impositivo}",
            }
        )
    if exc_ant > _CERO:
        if cta_credito is None:
            raise AsientoError("No se encontró cuenta contable de Excedente Crédito Fiscal IVA (1.1.05).")
        lineas.append(
            {
                "cuenta": cta_credito,
                "debe": _CERO,
                "haber": exc_ant,
                "descripcion_detalle": f"Aplicación Excedente Crédito Fiscal anterior {locked.periodo_impositivo}",
            }
        )
    if exc_nuevo > _CERO:
        if cta_credito is None:
            raise AsientoError("No se encontró cuenta contable de Crédito Fiscal IVA (1.1.05).")
        lineas.append(
            {
                "cuenta": cta_credito,
                "debe": exc_nuevo,
                "haber": _CERO,
                "descripcion_detalle": f"Excedente Crédito Fiscal trasladable {locked.periodo_impositivo}",
            }
        )
    if por_pagar > _CERO:
        if cta_iva_pagar is None:
            raise AsientoError("No se encontró cuenta contable de IVA por Pagar SENIAT.")
        lineas.append(
            {
                "cuenta": cta_iva_pagar,
                "debe": _CERO,
                "haber": por_pagar,
                "descripcion_detalle": f"IVA por Pagar SENIAT {locked.periodo_impositivo}",
            }
        )

    asiento = crear_asiento_compuesto(
        empresa=empresa,
        descripcion=f"Liquidación mensual IVA {locked.periodo_impositivo}",
        lineas=lineas,
        fecha_asiento=fecha_doc,
        documento=locked,
        tipo="VARIOS",
        usuario=usuario,
        ambito="FISCAL",
        aprobar=True,
    )
    locked.asiento_contable = asiento
    locked.estado = "CONTABILIZADA"
    locked.fecha_presentacion = locked.fecha_presentacion or fecha_doc
    locked.save(update_fields=["asiento_contable", "estado", "fecha_presentacion", "fecha_actualizacion"])
    return locked
