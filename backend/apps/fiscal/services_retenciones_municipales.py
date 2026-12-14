"""Servicios transaccionales y reportes para Retenciones Municipales (IAE Venezuela)."""

from __future__ import annotations

import csv
import html
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO, StringIO
from typing import Any

from django.db import transaction

from .services_retenciones import (
    RetencionFiscalError,
    _buscar_cxc_para_factura,
    _buscar_cxp_para_factura,
    _generar_correlativo_comprobante,
    _normalizar_rif,
    _q2,
    _reducir_cxc_por_retencion,
    _reducir_cxp_por_retencion,
    _restaurar_cxc_por_anulacion,
    _restaurar_cxp_por_anulacion,
    _validar_periodo_yyyymm,
)

_DOS_DEC = Decimal("0.01")
_TRES_DEC = Decimal("0.001")
_CUATRO_DEC = Decimal("0.0001")
_SEIS_DEC = Decimal("0.000001")
_CIEN = Decimal("100")


def _resolver_tasa_usd_ves_referencia(
    empresa: Any, fecha_emision: date, tasa_doc: Decimal, moneda_doc: str
) -> Decimal:
    """Obtiene la tasa VES/USD aplicable para calcular el equivalente en USD y moneda base."""
    if moneda_doc != "VES" and tasa_doc > Decimal("0"):
        return tasa_doc
    if tasa_doc > Decimal("1"):
        return tasa_doc
    from apps.finanzas.services import TasaCambioError, obtener_tasa_cambio
    from apps.finanzas.services_trimonetario import obtener_tasa_por_tipo

    for fn in (
        lambda: obtener_tasa_por_tipo("USD", "VES", empresa=empresa, fecha=fecha_emision, solo_oficial_fiscal=True),
        lambda: obtener_tasa_cambio("USD", "VES", empresa=empresa, fecha=fecha_emision),
    ):
        try:
            tc = fn()
            val = Decimal(str(tc.valor_tasa))
            if val > Decimal("0"):
                return val.quantize(_SEIS_DEC, rounding=ROUND_HALF_UP)
        except TasaCambioError:
            continue
    return Decimal("1.000000")


def _monto_en_moneda_base_empresa(
    empresa: Any,
    monto_ves: Decimal,
    monto_usd: Decimal,
    tasa_usd_ves: Decimal,
    fecha_emision: date | None = None,
) -> Decimal:
    from django.utils import timezone as dj_tz

    from apps.contabilidad.services import AsientoError, convertir_a_moneda_base_empresa
    from apps.finanzas.models import Moneda

    moneda_base = getattr(empresa, "id_moneda_base", None)
    base_iso = (getattr(moneda_base, "codigo_iso", "") or "VES").strip().upper()
    if base_iso == "VES":
        return monto_ves.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    moneda_ves = getattr(empresa, "id_moneda_pais", None)
    if getattr(moneda_ves, "codigo_iso", None) != "VES":
        moneda_ves = Moneda.objects.filter(codigo_iso="VES", activo=True).first()
    if moneda_ves is not None and moneda_base is not None:
        for f_cand in (fecha_emision, dj_tz.localdate()):
            try:
                return convertir_a_moneda_base_empresa(
                    monto_ves,
                    moneda_ves,
                    empresa,
                    tasa_documento=tasa_usd_ves if tasa_usd_ves > Decimal("1") else None,
                    fecha=f_cand,
                )
            except AsientoError:
                continue
    if monto_usd > Decimal("0"):
        return monto_usd.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    return monto_ves.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)


def _contabilizar_retencion_municipal(
    comp: Any,
    empresa: Any,
    *,
    monto_base_empresa: Decimal,
    usuario: Any = None,
) -> Any:
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import contabilidad_habilitada, crear_asiento_compuesto, generar_asiento_o_fallar

    if monto_base_empresa <= Decimal("0"):
        return None

    tipo_asiento = "RETENCION_MUNICIPAL_COMPRA" if comp.tipo_operacion == "COMPRA" else "RETENCION_MUNICIPAL_VENTA"
    if MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento=tipo_asiento, activo=True).exists():
        asiento, _err = generar_asiento_o_fallar(
            tipo_asiento,
            comp,
            empresa=empresa,
            monto=monto_base_empresa,
            usuario=usuario,
            ambito="FISCAL",
        )
        return asiento

    if comp.tipo_operacion == "COMPRA":
        cta_debe = PlanCuentas.objects.filter(
            id_empresa=empresa,
            codigo_cuenta__in=["2.1.01", "2.1.02"],
            activo=True,
            es_imputable=True,
        ).first()
        cta_haber = PlanCuentas.objects.filter(
            id_empresa=empresa,
            codigo_cuenta__in=["2.1.08", "2.1.07", "2.1.06", "2.1.05"],
            activo=True,
            es_imputable=True,
        ).first()
        desc_debe = f"Rebaja CxP por Retención Municipal IAE {comp.numero_comprobante}"
        desc_haber = f"Retención Municipal IAE por enterar ({comp.municipio}) {comp.numero_comprobante}"
    else:
        cta_debe = PlanCuentas.objects.filter(
            id_empresa=empresa,
            codigo_cuenta__in=["1.1.06", "1.1.05", "1.1.07"],
            activo=True,
            es_imputable=True,
        ).first()
        cta_haber = PlanCuentas.objects.filter(
            id_empresa=empresa,
            codigo_cuenta__in=["1.1.03", "1.1.02"],
            activo=True,
            es_imputable=True,
        ).first()
        desc_debe = f"Anticipo IAE Municipal retenido por cliente ({comp.municipio}) {comp.numero_comprobante}"
        desc_haber = f"Rebaja CxC por Retención Municipal IAE {comp.numero_comprobante}"

    if cta_debe is not None and cta_haber is not None and cta_debe.pk != cta_haber.pk:
        return crear_asiento_compuesto(
            empresa=empresa,
            descripcion=f"Retención Municipal IAE ({comp.municipio}) {comp.numero_comprobante}",
            lineas=[
                {
                    "cuenta": cta_debe,
                    "debe": monto_base_empresa,
                    "haber": Decimal("0.00"),
                    "descripcion_detalle": desc_debe,
                },
                {
                    "cuenta": cta_haber,
                    "debe": Decimal("0.00"),
                    "haber": monto_base_empresa,
                    "descripcion_detalle": desc_haber,
                },
            ],
            fecha_asiento=comp.fecha_emision,
            documento=comp,
            tipo=tipo_asiento,
            usuario=usuario,
            ambito="FISCAL",
            aprobar=True,
        )

    if not contabilidad_habilitada(empresa):
        return None

    asiento, _err = generar_asiento_o_fallar(
        tipo_asiento,
        comp,
        empresa=empresa,
        monto=monto_base_empresa,
        usuario=usuario,
        ambito="FISCAL",
    )
    return asiento


def _monto_afectacion_cxp_municipal(
    empresa: Any,
    factura_compra: Any,
    moneda_doc: str,
    monto_ves: Decimal,
    monto_usd: Decimal,
) -> Decimal:
    cxp = _buscar_cxp_para_factura(empresa, factura_compra)
    if cxp is None:
        return Decimal("0.00")
    if moneda_doc != "VES" and monto_usd > Decimal("0"):
        return monto_usd.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    return monto_ves.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)


def _monto_afectacion_cxc_municipal(
    empresa: Any,
    factura_venta: Any,
    moneda_doc: str,
    monto_ves: Decimal,
    monto_usd: Decimal,
) -> Decimal:
    cxc = _buscar_cxc_para_factura(empresa, factura_venta)
    if cxc is None:
        return Decimal("0.00")
    cxc_iso = (
        (getattr(cxc.id_moneda, "codigo_iso", "") or "").strip().upper()
        if getattr(cxc, "id_moneda_id", None)
        else moneda_doc
    )
    if cxc_iso and cxc_iso != "VES" and monto_usd > Decimal("0"):
        return monto_usd.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    return monto_ves.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)


@transaction.atomic
def registrar_retencion_municipal(
    *,
    empresa: Any,
    actividad_economica: Any,
    fecha_emision: date,
    tipo_operacion: str = "COMPRA",
    base_imponible_ves: Decimal | None = None,
    base_imponible_documento: Decimal | None = None,
    moneda_documento: str | None = None,
    tasa_cambio: Decimal | None = None,
    alicuota: Decimal | None = None,
    porcentaje_retencion: Decimal | None = None,
    municipio: str | None = None,
    licencia_actividades_economicas: str = "",
    id_sucursal: Any = None,
    contacto: Any = None,
    id_factura_compra: Any = None,
    id_factura_venta: Any = None,
    tercero_nombre: str | None = None,
    tercero_rif: str | None = None,
    numero_factura_origen: str | None = None,
    numero_control_origen: str | None = None,
    numero_comprobante: str | None = None,
    usuario: Any = None,
):
    """Registra atómicamente un ComprobanteRetencionMunicipal (COMPRA o VENTA) con rebaja CxP/CxC y asiento."""
    from .catalogo_islr_seniat import obtener_valor_ut
    from .models import ComprobanteRetencionMunicipal
    from .services import PeriodoCerradoError, validar_periodo_abierto

    if getattr(actividad_economica, "id_empresa_id", None) != empresa.pk:
        raise RetencionFiscalError("La actividad económica municipal no pertenece a la empresa activa.")
    if not getattr(actividad_economica, "activo", True):
        raise RetencionFiscalError("La actividad económica municipal seleccionada está inactiva.")
    if id_sucursal is not None and getattr(id_sucursal, "id_empresa_id", None) != empresa.pk:
        raise RetencionFiscalError("La sucursal indicada no pertenece a la empresa activa.")
    if contacto is not None and getattr(contacto, "id_empresa_id", None) != empresa.pk:
        raise RetencionFiscalError("El contacto indicado no pertenece a la empresa activa.")
    if id_factura_compra is not None and getattr(id_factura_compra, "id_empresa_id", None) != empresa.pk:
        raise RetencionFiscalError("La factura de compra no pertenece a la empresa activa.")
    if id_factura_venta is not None and getattr(id_factura_venta, "id_empresa_id", None) != empresa.pk:
        raise RetencionFiscalError("La factura de venta no pertenece a la empresa activa.")

    tipo_op = str(tipo_operacion or "COMPRA").strip().upper()
    if tipo_op not in ("COMPRA", "VENTA"):
        raise RetencionFiscalError("El tipo de operación municipal debe ser COMPRA o VENTA.")
    if tipo_op == "COMPRA" and id_factura_venta is not None:
        raise RetencionFiscalError("Una retención municipal de COMPRA no puede vincularse a una factura de venta.")
    if tipo_op == "VENTA" and id_factura_compra is not None:
        raise RetencionFiscalError("Una retención municipal de VENTA no puede vincularse a una factura de compra.")

    try:
        validar_periodo_abierto(empresa, fecha_emision)
    except PeriodoCerradoError as exc:
        raise RetencionFiscalError(str(exc)) from exc

    # Anti-duplicado por factura
    if tipo_op == "COMPRA" and id_factura_compra is not None:
        if ComprobanteRetencionMunicipal.objects.filter(
            id_empresa=empresa,
            id_factura_compra=id_factura_compra,
            tipo_operacion="COMPRA",
            estado="EMITIDO",
            activo=True,
        ).exists():
            raise RetencionFiscalError(
                f"La factura de compra '{id_factura_compra.numero_factura}' ya posee una retención municipal activa."
            )
    if tipo_op == "VENTA" and id_factura_venta is not None:
        if ComprobanteRetencionMunicipal.objects.filter(
            id_empresa=empresa,
            id_factura_venta=id_factura_venta,
            tipo_operacion="VENTA",
            estado="EMITIDO",
            activo=True,
        ).exists():
            raise RetencionFiscalError(
                f"La factura de venta '{id_factura_venta.numero_factura}' ya posee una retención municipal activa."
            )

    # Derivar tercero, documento, moneda y tasa desde la factura/contacto si faltan
    cto_resuelto = contacto
    nro_fac = str(numero_factura_origen or "").strip()
    nro_ctrl = str(numero_control_origen or "").strip()
    mon_iso = str(moneda_documento or "").strip().upper()
    tasa_d: Decimal | None = Decimal(str(tasa_cambio)) if tasa_cambio is not None else None

    if id_factura_compra is not None:
        if not nro_fac:
            nro_fac = str(id_factura_compra.numero_factura or "").strip()
        if not nro_ctrl:
            nro_ctrl = str(getattr(id_factura_compra, "numero_control", "") or "").strip()
        prov = getattr(id_factura_compra, "id_proveedor", None) or getattr(
            getattr(id_factura_compra, "id_orden_compra", None), "id_proveedor", None
        )
        if cto_resuelto is None and prov is not None:
            cto_resuelto = getattr(prov, "contacto", None)
        if not tercero_nombre and prov is not None:
            tercero_nombre = getattr(prov, "razon_social", "")
        if not tercero_rif and prov is not None:
            tercero_rif = getattr(prov, "rif", "")
        if not mon_iso:
            if getattr(id_factura_compra, "id_moneda_id", None):
                mon_iso = (getattr(id_factura_compra.id_moneda, "codigo_iso", "") or "VES").strip().upper()
            else:
                mon_emp = getattr(empresa, "id_moneda_base", None)
                mon_iso = (getattr(mon_emp, "codigo_iso", "") or "VES").strip().upper()
        if tasa_d is None and getattr(id_factura_compra, "tasa_cambio", None):
            tasa_d = Decimal(str(id_factura_compra.tasa_cambio))

    if id_factura_venta is not None:
        if not nro_fac:
            nro_fac = str(id_factura_venta.numero_factura or "").strip()
        if not nro_ctrl:
            nro_ctrl = str(getattr(id_factura_venta, "numero_control", "") or "").strip()
        cli = getattr(id_factura_venta, "id_cliente", None)
        if cto_resuelto is None and cli is not None:
            cto_resuelto = getattr(cli, "contacto", None)
        if not tercero_nombre and cli is not None:
            tercero_nombre = getattr(cli, "razon_social", "")
        if not tercero_rif and cli is not None:
            tercero_rif = getattr(cli, "rif", "")
        if not mon_iso and getattr(id_factura_venta, "id_moneda_id", None):
            mon_iso = (getattr(id_factura_venta.id_moneda, "codigo_iso", "") or "VES").strip().upper()
        if tasa_d is None and getattr(id_factura_venta, "tasa_cambio", None):
            tasa_d = Decimal(str(id_factura_venta.tasa_cambio))

    if cto_resuelto is not None:
        if not tercero_nombre:
            tercero_nombre = getattr(cto_resuelto, "nombre_completo", None) or getattr(cto_resuelto, "nombre", "")
        if not tercero_rif:
            tercero_rif = getattr(cto_resuelto, "rif", "")

    nombre_final = str(tercero_nombre or "").replace("\x00", "").strip()
    rif_final = _normalizar_rif(tercero_rif) if tercero_rif else ""
    if not nombre_final or not rif_final:
        raise RetencionFiscalError("Debe indicar nombre y RIF del tercero sujeto a retención municipal.")
    if not nro_fac:
        raise RetencionFiscalError("Debe indicar el número de factura origen de la retención municipal.")

    mon_iso = mon_iso or "VES"
    if tasa_d is None:
        tasa_d = (
            Decimal("1.000000")
            if mon_iso == "VES"
            else _resolver_tasa_usd_ves_referencia(empresa, fecha_emision, Decimal("0"), mon_iso)
        )
    tasa_d = tasa_d.quantize(_SEIS_DEC, rounding=ROUND_HALF_UP)
    if tasa_d <= Decimal("0"):
        raise RetencionFiscalError("La tasa de cambio debe ser mayor a cero.")

    if base_imponible_ves is not None:
        base_ves_d = Decimal(str(base_imponible_ves)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    elif base_imponible_documento is not None:
        base_doc_d = Decimal(str(base_imponible_documento))
        base_ves_d = (
            base_doc_d.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
            if mon_iso == "VES"
            else (base_doc_d * tasa_d).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
        )
    elif id_factura_venta is not None:
        base_fv = Decimal(str(id_factura_venta.base_imponible))
        base_ves_d = (
            base_fv.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
            if mon_iso == "VES"
            else (base_fv * tasa_d).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
        )
    elif id_factura_compra is not None:
        base_fc = Decimal(
            str(
                getattr(id_factura_compra, "base_imponible", None)
                or getattr(id_factura_compra, "subtotal", None)
                or id_factura_compra.monto_total
            )
        )
        base_ves_d = (
            base_fc.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
            if mon_iso == "VES"
            else (base_fc * tasa_d).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
        )
    else:
        raise RetencionFiscalError("Debe indicar la base imponible en VES para la retención municipal.")

    if base_ves_d <= Decimal("0"):
        raise RetencionFiscalError("La base imponible en VES debe ser mayor a cero.")

    alic_d = Decimal(str(alicuota if alicuota is not None else actividad_economica.alicuota)).quantize(
        _TRES_DEC, rounding=ROUND_HALF_UP
    )
    pct_ret_d = Decimal(
        str(porcentaje_retencion if porcentaje_retencion is not None else actividad_economica.porcentaje_retencion)
    ).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if alic_d < Decimal("0") or alic_d > _CIEN:
        raise RetencionFiscalError("La alícuota municipal debe estar entre 0 y 100.")
    if pct_ret_d < Decimal("0") or pct_ret_d > _CIEN:
        raise RetencionFiscalError("El porcentaje de retención municipal debe estar entre 0 y 100.")

    min_ut = Decimal(str(getattr(actividad_economica, "minimo_tributable_ut", Decimal("0")) or "0"))
    bajo_minimo = False
    if min_ut > Decimal("0"):
        val_ut = obtener_valor_ut(empresa, fecha_emision)
        if val_ut > Decimal("0") and base_ves_d < (min_ut * val_ut).quantize(_DOS_DEC, rounding=ROUND_HALF_UP):
            bajo_minimo = True

    if bajo_minimo:
        retenido_ves = Decimal("0.00")
    else:
        retenido_ves = (base_ves_d * (alic_d / _CIEN) * (pct_ret_d / _CIEN)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)

    tasa_usd_ref = _resolver_tasa_usd_ves_referencia(empresa, fecha_emision, tasa_d, mon_iso)
    retenido_usd = (
        (retenido_ves / tasa_usd_ref).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
        if tasa_usd_ref > Decimal("0")
        else Decimal("0.0000")
    )

    periodo = f"{fecha_emision:%Y%m}"
    muni_final = (
        str(municipio or getattr(actividad_economica, "municipio", "") or "General").replace("\x00", "").strip()
        or "General"
    )
    sucursal_final = id_sucursal or getattr(actividad_economica, "id_sucursal", None)

    comp_num_limpio = str(numero_comprobante or "").replace("\x00", "").strip()
    if comp_num_limpio:
        if ComprobanteRetencionMunicipal.objects.filter(
            id_empresa=empresa, numero_comprobante=comp_num_limpio
        ).exists():
            raise RetencionFiscalError(
                f"Ya existe un comprobante de retención municipal con número '{comp_num_limpio}'."
            )
        numero_comp_final = comp_num_limpio[:24]
    else:
        numero_comp_final = _generar_correlativo_comprobante(empresa, "RETENCION_MUNICIPAL", periodo)

    comp = ComprobanteRetencionMunicipal(
        id_empresa=empresa,
        id_sucursal=sucursal_final,
        contacto=cto_resuelto,
        numero_comprobante=numero_comp_final,
        tipo_operacion=tipo_op,
        fecha_emision=fecha_emision,
        periodo_fiscal=periodo,
        municipio=muni_final,
        licencia_actividades_economicas=str(licencia_actividades_economicas or "").replace("\x00", "").strip()[:80],
        actividad_economica=actividad_economica,
        id_factura_venta=id_factura_venta,
        id_factura_compra=id_factura_compra,
        tercero_nombre=nombre_final[:255],
        tercero_rif=rif_final[:32],
        numero_factura_origen=nro_fac[:64],
        numero_control_origen=nro_ctrl[:64],
        moneda_documento=mon_iso[:8],
        tasa_cambio=tasa_d,
        base_imponible_ves=base_ves_d,
        alicuota_aplicada=alic_d,
        porcentaje_retencion_aplicado=pct_ret_d,
        monto_retenido_ves=retenido_ves,
        monto_retenido_usd=retenido_usd,
        estado="EMITIDO",
    )
    comp.full_clean()
    comp.save()

    if tipo_op == "COMPRA" and id_factura_compra is not None and retenido_ves > Decimal("0"):
        monto_cxp = _monto_afectacion_cxp_municipal(empresa, id_factura_compra, mon_iso, retenido_ves, retenido_usd)
        if monto_cxp > Decimal("0"):
            _reducir_cxp_por_retencion(
                empresa=empresa,
                factura_compra=id_factura_compra,
                monto_retenido=monto_cxp,
                numero_comprobante=numero_comp_final,
                etiqueta="MUNICIPAL",
                usuario=usuario,
            )
    elif tipo_op == "VENTA" and id_factura_venta is not None and retenido_ves > Decimal("0"):
        monto_cxc = _monto_afectacion_cxc_municipal(empresa, id_factura_venta, mon_iso, retenido_ves, retenido_usd)
        if monto_cxc > Decimal("0"):
            _reducir_cxc_por_retencion(
                empresa=empresa,
                factura_venta=id_factura_venta,
                monto_retenido=monto_cxc,
                numero_comprobante=numero_comp_final,
                etiqueta="MUNICIPAL",
                usuario=usuario,
            )

    if retenido_ves > Decimal("0"):
        monto_asiento = _monto_en_moneda_base_empresa(
            empresa,
            retenido_ves,
            retenido_usd,
            tasa_usd_ref,
            fecha_emision=fecha_emision,
        )
        asiento = _contabilizar_retencion_municipal(
            comp,
            empresa,
            monto_base_empresa=monto_asiento,
            usuario=usuario,
        )
        if asiento is not None:
            comp.id_asiento_contable = asiento
            comp.save(update_fields=["id_asiento_contable"])

    return comp


@transaction.atomic
def anular_retencion_municipal(comprobante: Any, *, usuario: Any = None):
    """Anula un ComprobanteRetencionMunicipal revirtiendo su asiento contable y restituyendo CxP/CxC."""
    from apps.contabilidad.models import AsientoContable
    from apps.contabilidad.services import revertir_asiento

    from .models import ComprobanteRetencionMunicipal
    from .services import PeriodoCerradoError, validar_periodo_abierto

    locked = ComprobanteRetencionMunicipal.objects.select_for_update().get(pk=comprobante.pk)
    if locked.estado == "ANULADO":
        raise RetencionFiscalError("El comprobante de retención municipal ya está anulado.")

    try:
        validar_periodo_abierto(locked.id_empresa, locked.fecha_emision)
    except PeriodoCerradoError as exc:
        raise RetencionFiscalError(str(exc)) from exc

    if locked.id_asiento_contable_id is not None:
        asiento = AsientoContable.objects.select_for_update().get(pk=locked.id_asiento_contable_id)
        if asiento.estado_asiento == "BORRADOR":
            asiento.estado_asiento = "ANULADO"
            asiento.save(update_fields=["estado_asiento"])
        elif asiento.estado_asiento == "APROBADO" and asiento.asiento_revertido_id is None:
            revertir_asiento(
                asiento,
                usuario=usuario,
                motivo=f"Anulación retención municipal {locked.numero_comprobante}",
            )

    if locked.tipo_operacion == "COMPRA" and locked.id_factura_compra_id is not None:
        monto_cxp = _monto_afectacion_cxp_municipal(
            locked.id_empresa,
            locked.id_factura_compra,
            locked.moneda_documento,
            locked.monto_retenido_ves,
            locked.monto_retenido_usd,
        )
        _restaurar_cxp_por_anulacion(
            empresa=locked.id_empresa,
            factura_compra=locked.id_factura_compra,
            monto_retenido=monto_cxp,
            numero_comprobante=locked.numero_comprobante,
            etiqueta="MUNICIPAL",
        )
    elif locked.tipo_operacion == "VENTA" and locked.id_factura_venta_id is not None:
        _restaurar_cxc_por_anulacion(
            empresa=locked.id_empresa,
            factura_venta=locked.id_factura_venta,
            numero_comprobante=locked.numero_comprobante,
            etiqueta="MUNICIPAL",
        )

    locked.estado = "ANULADO"
    locked.save(update_fields=["estado", "fecha_actualizacion"])
    return locked


def generar_pdf_comprobante_retencion_municipal(comprobante: Any) -> bytes:
    """Genera PDF ReportLab del Comprobante de Retención Municipal (IAE) con membrete, alcaldía y firmas."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    empresa = comprobante.id_empresa
    emp_nombre = html.escape(str(getattr(empresa, "nombre_legal", "") or getattr(empresa, "nombre_comercial", "")))
    emp_rif = html.escape(_normalizar_rif(getattr(empresa, "identificador_fiscal", "")))
    emp_dir = html.escape(str(getattr(empresa, "direccion_fiscal", "") or getattr(empresa, "direccion", "") or "—"))

    terc_nombre = html.escape(str(comprobante.tercero_nombre or ""))
    terc_rif = html.escape(_normalizar_rif(comprobante.tercero_rif))

    if comprobante.tipo_operacion == "COMPRA":
        agente_nombre, agente_rif, agente_dir = emp_nombre, emp_rif, emp_dir
        sujeto_nombre, sujeto_rif = terc_nombre, terc_rif
    else:
        agente_nombre, agente_rif, agente_dir = terc_nombre, terc_rif, "—"
        sujeto_nombre, sujeto_rif = emp_nombre, emp_rif

    act = comprobante.actividad_economica
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
    )
    styles = getSampleStyleSheet()
    azul = colors.HexColor("#003366")
    gris = colors.HexColor("#f4f6f8")

    titulo_style = ParagraphStyle("muni_tit", parent=styles["Title"], fontSize=13, textColor=azul, spaceAfter=4)
    sub_style = ParagraphStyle("muni_sub", parent=styles["Normal"], fontSize=9, alignment=1, spaceAfter=8)
    cell_style = ParagraphStyle("muni_cell", parent=styles["Normal"], fontSize=8.5, leading=11)

    elems: list[Any] = [
        Paragraph("<b>COMPROBANTE DE RETENCIÓN MUNICIPAL (ACTIVIDADES ECONÓMICAS — IAE)</b>", titulo_style),
        Paragraph(
            f"Alcaldía / Municipio: <b>{html.escape(comprobante.municipio)}</b> · "
            f"Licencia IAE: <b>{html.escape(comprobante.licencia_actividades_economicas or 'N/A')}</b> · "
            f"Estado: <b>{html.escape(comprobante.estado)}</b>",
            sub_style,
        ),
    ]

    meta_rows = [
        ["N° Comprobante:", comprobante.numero_comprobante, "Fecha Emisión:", comprobante.fecha_emision.isoformat()],
        ["Período Fiscal:", comprobante.periodo_fiscal, "Tipo Operación:", comprobante.tipo_operacion],
    ]
    t_meta = Table(meta_rows, colWidths=[3.5 * cm, 5.5 * cm, 3.5 * cm, 5.5 * cm])
    t_meta.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), gris),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elems.extend([t_meta, Spacer(1, 0.35 * cm)])

    partes_rows = [
        [
            Paragraph(
                f"<b>AGENTE DE RETENCIÓN</b><br/>{agente_nombre}<br/>RIF: {agente_rif}<br/>Dir.: {agente_dir}",
                cell_style,
            ),
            Paragraph(f"<b>SUJETO RETENIDO</b><br/>{sujeto_nombre}<br/>RIF: {sujeto_rif}", cell_style),
        ]
    ]
    t_partes = Table(partes_rows, colWidths=[9 * cm, 9 * cm])
    t_partes.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elems.extend([t_partes, Spacer(1, 0.4 * cm)])

    det_rows = [
        [
            "Factura / Control",
            "Código / Actividad Económica",
            "Base Imponible (VES)",
            "Alícuota (%)",
            "% Ret.",
            "Retenido (VES)",
        ],
        [
            Paragraph(
                f"{html.escape(comprobante.numero_factura_origen)}<br/>Ctrl: {html.escape(comprobante.numero_control_origen or 'NA')}",
                cell_style,
            ),
            Paragraph(f"<b>{html.escape(act.codigo)}</b> — {html.escape(act.nombre)}", cell_style),
            _q2(comprobante.base_imponible_ves),
            f"{Decimal(str(comprobante.alicuota_aplicada)):.3f}%",
            f"{_q2(comprobante.porcentaje_retencion_aplicado)}%",
            _q2(comprobante.monto_retenido_ves),
        ],
    ]
    t_det = Table(det_rows, colWidths=[3.0 * cm, 5.8 * cm, 2.9 * cm, 2.0 * cm, 1.6 * cm, 2.7 * cm])
    t_det.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), azul),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
                ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elems.extend([t_det, Spacer(1, 0.3 * cm)])

    elems.append(
        Paragraph(
            f"Moneda Documento: <b>{html.escape(comprobante.moneda_documento)}</b> · "
            f"Tasa Histórica Aplicada: <b>{Decimal(str(comprobante.tasa_cambio)):.4f}</b> · "
            f"Equivalente Retenido USD: <b>{_q2(comprobante.monto_retenido_usd)} USD</b>",
            cell_style,
        )
    )
    elems.append(Spacer(1, 1.4 * cm))

    firmas = Table(
        [
            ["____________________________________", "____________________________________"],
            ["Firma y Sello Agente de Retención", "Firma y Sello Sujeto Retenido (Recibido)"],
        ],
        colWidths=[9 * cm, 9 * cm],
    )
    firmas.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ]
        )
    )
    elems.append(firmas)

    doc.build(elems)
    return buf.getvalue()


def generar_txt_retenciones_municipales(
    empresa: Any,
    periodo_yyyymm: str,
    *,
    municipio: str | None = None,
    tipo_operacion: str | None = None,
    formato: str = "TXT",
) -> str:
    """Exporta relación tabular TXT (tabulador) o CSV de retenciones municipales activas del período."""
    from .models import ComprobanteRetencionMunicipal

    periodo = _validar_periodo_yyyymm(periodo_yyyymm)
    rif_agente = _normalizar_rif(getattr(empresa, "identificador_fiscal", None))

    qs = (
        ComprobanteRetencionMunicipal.objects.filter(
            id_empresa=empresa,
            periodo_fiscal=periodo,
            estado="EMITIDO",
            activo=True,
        )
        .select_related("actividad_economica")
        .order_by("fecha_emision", "numero_comprobante")
    )
    if municipio:
        qs = qs.filter(municipio__iexact=municipio.strip())
    if tipo_operacion:
        qs = qs.filter(tipo_operacion=tipo_operacion.strip().upper())

    delimiter = "," if str(formato or "TXT").strip().upper() == "CSV" else "\t"
    out = StringIO()
    writer = csv.writer(out, delimiter=delimiter, lineterminator="\n")
    writer.writerow(
        [
            "RIF_AGENTE",
            "PERIODO",
            "MUNICIPIO",
            "LICENCIA_IAE",
            "NRO_COMPROBANTE",
            "FECHA_EMISION",
            "TIPO_OPERACION",
            "RIF_SUJETO",
            "NOMBRE_SUJETO",
            "NRO_FACTURA",
            "NRO_CONTROL",
            "CODIGO_ACTIVIDAD",
            "BASE_IMPONIBLE_VES",
            "ALICUOTA_PCT",
            "PORCENTAJE_RETENCION",
            "MONTO_RETENIDO_VES",
        ]
    )
    for c in qs:
        writer.writerow(
            [
                rif_agente,
                c.periodo_fiscal,
                c.municipio,
                c.licencia_actividades_economicas or "NA",
                c.numero_comprobante,
                c.fecha_emision.strftime("%Y-%m-%d"),
                c.tipo_operacion,
                _normalizar_rif(c.tercero_rif),
                c.tercero_nombre,
                c.numero_factura_origen,
                c.numero_control_origen or "NA",
                c.actividad_economica.codigo,
                _q2(c.base_imponible_ves),
                f"{Decimal(str(c.alicuota_aplicada)):.3f}",
                _q2(c.porcentaje_retencion_aplicado),
                _q2(c.monto_retenido_ves),
            ]
        )
    return out.getvalue()
