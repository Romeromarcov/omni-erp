"""Servicios SENIAT 360°: Retenciones IVA (.txt/PDF), ISLR (.xml/PDF), IGTF/ITF y Libro Inv. Art. 177."""

from __future__ import annotations

import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import date, datetime, time
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO
from typing import TYPE_CHECKING, Any

from django.db import transaction
from django.utils import timezone

_CERO = Decimal("0.0000")
_CIEN = Decimal("100")
_DOS_DEC = Decimal("0.01")
_CUATRO_DEC = Decimal("0.0001")
_PERIODO_RE = re.compile(r"^\d{6}$")
_COMPROBANTE_SENIAT_14_RE = re.compile(r"^\d{14}$")

_TIPOS_ENTRADA = frozenset({"ENTRADA", "RECEPCION_COMPRA"})
_TIPOS_RETIRO = frozenset({"SALIDA_INTERNA"})
_TIPOS_SALIDA = frozenset({"SALIDA", "DESPACHO_VENTA", "CONSUMO_PRODUCCION"})


class RetencionFiscalError(ValueError):
    """Error de dominio en cálculo, emisión o exportación fiscal SENIAT."""


def _q2(val: Decimal | str | int | float) -> str:
    d = Decimal(str(val or "0")).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    return f"{d:.2f}"


def _q4(val: Decimal | str | int | float) -> Decimal:
    return Decimal(str(val or "0")).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)


def _normalizar_rif(raw: str | None) -> str:
    limpio = re.sub(r"[^A-Za-z0-9]", "", str(raw or "")).upper()
    return limpio or "J000000000"


def _limpiar_numero_factura_xml_seniat(raw: str | None) -> str:
    ascii_txt = unicodedata.normalize("NFKD", str(raw or "")).encode("ascii", "ignore").decode("ascii")
    limpio = re.sub(r"[^A-Za-z0-9]", "", ascii_txt)[:20]
    return limpio or "0"


def _limpiar_numero_control_xml_seniat(raw: str | None) -> str:
    ascii_txt = unicodedata.normalize("NFKD", str(raw or "")).encode("ascii", "ignore").decode("ascii")
    limpio = re.sub(r"[^A-Za-z0-9]", "", ascii_txt)[:20]
    return limpio or "NA"


def _validar_periodo_yyyymm(periodo: str) -> str:
    limpio = str(periodo or "").strip()
    if not _PERIODO_RE.match(limpio):
        raise RetencionFiscalError(f"Período impositivo inválido '{periodo}'. Use formato AAAAMM (ej. 202611).")
    mes = int(limpio[4:6])
    if mes < 1 or mes > 12:
        raise RetencionFiscalError(f"Mes inválido en período '{periodo}'. Debe estar entre 01 y 12.")
    return limpio


def _generar_correlativo_comprobante(empresa, tipo_seq: str, periodo: str) -> str:
    from .services import siguiente_numero

    crudo = siguiente_numero(empresa, tipo_seq)
    digitos = re.sub(r"\D", "", crudo) or "1"
    sec = int(digitos[-8:])
    return f"{periodo}{sec:08d}"


def _buscar_cxp_para_factura(empresa, factura_compra):
    from apps.cuentas_por_pagar.models import CuentaPorPagar

    cxp = (
        CuentaPorPagar.objects.select_for_update().filter(id_empresa=empresa, id_factura_compra=factura_compra).first()
    )
    if cxp is None and getattr(factura_compra, "id_recepcion_id", None):
        cxp = (
            CuentaPorPagar.objects.select_for_update()
            .filter(id_empresa=empresa, id_recepcion=factura_compra.id_recepcion)
            .first()
        )
    return cxp


def _reducir_cxp_por_retencion(
    *,
    empresa,
    factura_compra,
    monto_retenido: Decimal,
    numero_comprobante: str,
    etiqueta: str,
    usuario=None,
) -> None:
    from apps.cuentas_por_pagar.models import AbonoCxP

    monto_2d = Decimal(str(monto_retenido)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if factura_compra is None or monto_2d <= Decimal("0.00"):
        return

    cxp = _buscar_cxp_para_factura(empresa, factura_compra)
    if cxp is None:
        return
    if cxp.estado == "ANULADA":
        raise RetencionFiscalError("No se puede aplicar retención sobre una Cuenta por Pagar anulada.")
    if monto_2d > Decimal(str(cxp.monto_pendiente)):
        raise RetencionFiscalError(
            f"La retención {etiqueta} ({monto_2d}) excede el saldo pendiente de la Cuenta por Pagar ({cxp.monto_pendiente})."
        )

    nuevo_pendiente = (Decimal(str(cxp.monto_pendiente)) - monto_2d).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    cxp.monto_pendiente = nuevo_pendiente
    cxp.estado = "PAGADA" if nuevo_pendiente == Decimal("0.00") else "PARCIAL"
    cxp.save(update_fields=["monto_pendiente", "estado"])

    usuario_abono = usuario if (usuario is not None and getattr(usuario, "is_authenticated", False)) else None
    AbonoCxP.objects.create(
        cuenta_por_pagar=cxp,
        monto=monto_2d,
        usuario=usuario_abono,
        descripcion=f"Retención {etiqueta} {numero_comprobante}",
    )


def _restaurar_cxp_por_anulacion(
    *,
    empresa,
    factura_compra,
    monto_retenido: Decimal,
    numero_comprobante: str,
    etiqueta: str,
) -> None:
    from apps.cuentas_por_pagar.models import AbonoCxP

    monto_2d = Decimal(str(monto_retenido)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if factura_compra is None or monto_2d <= Decimal("0.00"):
        return
    cxp = _buscar_cxp_para_factura(empresa, factura_compra)
    if cxp is None:
        return

    abono = AbonoCxP.objects.filter(
        cuenta_por_pagar=cxp,
        descripcion=f"Retención {etiqueta} {numero_comprobante}",
    ).first()
    if abono is not None:
        abono.delete()

    nuevo_pend = min(
        Decimal(str(cxp.monto_total)),
        (Decimal(str(cxp.monto_pendiente)) + monto_2d).quantize(_DOS_DEC, rounding=ROUND_HALF_UP),
    )
    cxp.monto_pendiente = nuevo_pend
    if nuevo_pend >= Decimal(str(cxp.monto_total)):
        cxp.estado = "PENDIENTE"
    elif nuevo_pend > Decimal("0.00"):
        cxp.estado = "PARCIAL"
    cxp.save(update_fields=["monto_pendiente", "estado"])


def _buscar_cxc_para_factura(empresa, factura_venta):
    from apps.cuentas_por_cobrar.models import CuentaPorCobrar

    cxc = (
        CuentaPorCobrar.objects.select_for_update()
        .filter(empresa=empresa, documento_json__id_factura=str(factura_venta.id_factura))
        .first()
    )
    if cxc is None and getattr(factura_venta, "id_nota_venta_origen_id", None):
        cxc = (
            CuentaPorCobrar.objects.select_for_update()
            .filter(empresa=empresa, documento_json__id_nota_venta=str(factura_venta.id_nota_venta_origen_id))
            .first()
        )
    return cxc


def _reducir_cxc_por_retencion(
    *,
    empresa,
    factura_venta,
    monto_retenido: Decimal,
    numero_comprobante: str,
    etiqueta: str,
    usuario=None,
) -> None:
    from django.db import models as dj_models

    from apps.cuentas_por_cobrar.models import AbonoCxC

    monto_2d = Decimal(str(monto_retenido)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if factura_venta is None or monto_2d <= Decimal("0.00"):
        return

    cxc = _buscar_cxc_para_factura(empresa, factura_venta)
    if cxc is None:
        return
    if cxc.estado == "pagada":
        raise RetencionFiscalError("La Cuenta por Cobrar de la factura ya está pagada.")

    abonado = cxc.abonos.aggregate(total=dj_models.Sum("monto"))["total"] or Decimal("0.00")
    saldo_restante = (Decimal(str(cxc.monto)) - Decimal(str(abonado))).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if monto_2d > saldo_restante:
        raise RetencionFiscalError(
            f"La retención {etiqueta} ({monto_2d}) excede el saldo pendiente de la Cuenta por Cobrar ({saldo_restante})."
        )

    usuario_abono = usuario if (usuario is not None and getattr(usuario, "is_authenticated", False)) else None
    AbonoCxC.objects.create(
        cuenta_por_cobrar=cxc,
        monto=monto_2d,
        usuario=usuario_abono,
        referencia_externa=numero_comprobante,
        descripcion=f"Retención {etiqueta} Cliente {numero_comprobante}",
    )
    nuevo_abonado = (Decimal(str(abonado)) + monto_2d).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    cxc.estado = "pagada" if nuevo_abonado >= Decimal(str(cxc.monto)) else "parcial"
    cxc.save(update_fields=["estado"])


def _restaurar_cxc_por_anulacion(
    *,
    empresa,
    factura_venta,
    numero_comprobante: str,
    etiqueta: str,
) -> None:
    from django.db import models as dj_models

    from apps.cuentas_por_cobrar.models import AbonoCxC

    if factura_venta is None:
        return
    cxc = _buscar_cxc_para_factura(empresa, factura_venta)
    if cxc is None:
        return

    abono = AbonoCxC.objects.filter(
        cuenta_por_cobrar=cxc,
        referencia_externa=numero_comprobante,
        descripcion=f"Retención {etiqueta} Cliente {numero_comprobante}",
    ).first()
    if abono is not None:
        abono.delete()

    abonado = cxc.abonos.aggregate(total=dj_models.Sum("monto"))["total"] or Decimal("0.00")
    abonado_d = Decimal(str(abonado)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if abonado_d >= Decimal(str(cxc.monto)):
        cxc.estado = "pagada"
    elif abonado_d > Decimal("0.00"):
        cxc.estado = "parcial"
    else:
        cxc.estado = "pendiente"
    cxc.save(update_fields=["estado"])


def _monto_retencion_moneda_base(
    monto_ret: Decimal,
    empresa,
    *,
    factura_compra=None,
    factura_venta=None,
    fecha_emision=None,
) -> Decimal:
    from django.utils import timezone as dj_tz

    from apps.contabilidad.services import AsientoError, convertir_a_moneda_base_empresa

    doc = factura_compra if factura_compra is not None else factura_venta
    mon_doc = getattr(doc, "id_moneda", None) if doc is not None else None
    tasa_doc = getattr(doc, "tasa_cambio", None) if doc is not None else None
    for f_cand in (fecha_emision, dj_tz.localdate()):
        try:
            return convertir_a_moneda_base_empresa(
                monto_ret,
                mon_doc,
                empresa,
                tasa_documento=tasa_doc,
                fecha=f_cand,
            )
        except AsientoError:
            continue
    return Decimal(str(monto_ret)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)


def _contabilizar_retencion_islr_venta(comp, empresa, monto: Decimal, usuario=None):
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import crear_asiento_compuesto, generar_asiento_o_fallar

    if MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="RETENCION_ISLR_VENTA", activo=True).exists():
        asiento, _err = generar_asiento_o_fallar(
            "RETENCION_ISLR_VENTA",
            comp,
            empresa=empresa,
            monto=monto,
            usuario=usuario,
            ambito="FISCAL",
        )
        return asiento

    cta_anticipo = PlanCuentas.objects.filter(
        id_empresa=empresa, codigo_cuenta__in=["1.1.06", "1.1.05"], activo=True, es_imputable=True
    ).first()
    cta_cxc = PlanCuentas.objects.filter(
        id_empresa=empresa, codigo_cuenta="1.1.03", activo=True, es_imputable=True
    ).first()
    if cta_anticipo is not None and cta_cxc is not None:
        return crear_asiento_compuesto(
            empresa=empresa,
            descripcion=f"Retención ISLR Cliente {comp.numero_comprobante}",
            lineas=[
                {
                    "cuenta": cta_anticipo,
                    "debe": monto,
                    "haber": Decimal("0.00"),
                    "descripcion_detalle": f"Anticipo ISLR retenido por cliente {comp.numero_comprobante}",
                },
                {
                    "cuenta": cta_cxc,
                    "debe": Decimal("0.00"),
                    "haber": monto,
                    "descripcion_detalle": f"Rebaja CxC por Retención ISLR {comp.numero_comprobante}",
                },
            ],
            fecha_asiento=comp.fecha_emision,
            documento=comp,
            tipo="RETENCION_ISLR_VENTA",
            usuario=usuario,
            ambito="FISCAL",
            aprobar=True,
        )

    asiento, _err = generar_asiento_o_fallar(
        "RETENCION_ISLR_VENTA",
        comp,
        empresa=empresa,
        monto=monto,
        usuario=usuario,
        ambito="FISCAL",
    )
    return asiento


def validar_numero_comprobante_seniat_14(numero_comprobante: str | None) -> str:
    """Valida formato oficial SENIAT de 14 dígitos numéricos (AAAAMM + 8 correlativos)."""
    limpio = str(numero_comprobante or "").strip()
    if not _COMPROBANTE_SENIAT_14_RE.match(limpio):
        raise RetencionFiscalError(
            f"Número de comprobante SENIAT inválido '{numero_comprobante}'. "
            "Debe contener exactamente 14 dígitos numéricos (AAAAMM + 8 dígitos)."
        )
    mes = int(limpio[4:6])
    if mes < 1 or mes > 12:
        raise RetencionFiscalError(
            f"Número de comprobante SENIAT inválido '{numero_comprobante}': mes '{limpio[4:6]}' fuera de rango 01..12."
        )
    return limpio


@transaction.atomic
def emitir_retencion_iva(
    *,
    empresa,
    contacto,
    fecha_emision: date,
    numero_documento: str,
    base_imponible: Decimal,
    monto_total_documento: Decimal | None = None,
    monto_exento: Decimal = Decimal("0"),
    alicuota_iva: Decimal = Decimal("16.00"),
    monto_iva: Decimal | None = None,
    porcentaje_retencion: Decimal | None = None,
    numero_control: str = "",
    numero_documento_afectado: str = "0",
    tipo_operacion: str = "COMPRA",
    tipo_transaccion: str = "01",
    factura_compra=None,
    factura_venta=None,
    numero_comprobante: str | None = None,
    quincena: int | None = None,
    validar_formato_14_digitos: bool = False,
    usuario=None,
):
    """Emite atómicamente un Comprobante de Retención de IVA con afectación a CxP/CxC e idempotencia por documento."""
    from apps.contabilidad.services import generar_asiento_o_fallar

    from .models import ComprobanteRetencionIVA, LineaComprobanteRetencionIVA
    from .services import PeriodoCerradoError, validar_periodo_abierto

    if getattr(contacto, "id_empresa_id", None) != empresa.pk:
        raise RetencionFiscalError("El contacto no pertenece a la empresa.")
    if factura_compra is not None and factura_compra.id_empresa_id != empresa.pk:
        raise RetencionFiscalError("La factura de compra no pertenece a la empresa.")
    if factura_venta is not None and factura_venta.id_empresa_id != empresa.pk:
        raise RetencionFiscalError("La factura de venta no pertenece a la empresa.")

    tipo_op = str(tipo_operacion or "COMPRA").strip().upper()
    if tipo_op not in ("COMPRA", "VENTA"):
        raise RetencionFiscalError("El tipo de operación debe ser COMPRA o VENTA.")

    if quincena is not None and quincena not in (1, 2):
        raise RetencionFiscalError("La quincena debe ser 1 (01-15) o 2 (16-Fin).")

    try:
        validar_periodo_abierto(empresa, fecha_emision)
    except PeriodoCerradoError as exc:
        raise RetencionFiscalError(str(exc)) from exc

    base_d = _q4(base_imponible)
    exento_d = _q4(monto_exento)
    alic_d = Decimal(str(alicuota_iva)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if base_d < 0 or exento_d < 0:
        raise RetencionFiscalError("Los montos base y exento no pueden ser negativos.")

    iva_d = (
        _q4(monto_iva)
        if monto_iva is not None
        else (base_d * alic_d / _CIEN).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
    )
    pct_ret = porcentaje_retencion
    if pct_ret is None:
        pct_cfg = getattr(contacto, "porcentaje_retencion_iva", None)
        pct_ret = Decimal(str(pct_cfg)) if pct_cfg and Decimal(str(pct_cfg)) > 0 else Decimal("75.00")
    pct_d = Decimal(str(pct_ret)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if pct_d < 0 or pct_d > _CIEN:
        raise RetencionFiscalError("El porcentaje de retención IVA debe estar entre 0 y 100.")

    ret_d = (iva_d * pct_d / _CIEN).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
    total_d = _q4(monto_total_documento) if monto_total_documento is not None else (base_d + exento_d + iva_d)

    # Guardia de duplicidad por documento (comprobante simple o agrupado)
    if tipo_op == "COMPRA" and factura_compra is not None:
        ya_en_padre = ComprobanteRetencionIVA.objects.filter(
            id_empresa=empresa,
            factura_compra=factura_compra,
            tipo_operacion="COMPRA",
            estado="EMITIDO",
            activo=True,
        ).exists()
        ya_en_linea = LineaComprobanteRetencionIVA.objects.filter(
            id_empresa=empresa,
            factura_compra=factura_compra,
            activo=True,
            comprobante__tipo_operacion="COMPRA",
            comprobante__estado="EMITIDO",
            comprobante__activo=True,
        ).exists()
        if ya_en_padre or ya_en_linea:
            raise RetencionFiscalError(
                f"La factura de compra '{factura_compra.numero_factura}' ya posee una retención de IVA emitida."
            )
    if tipo_op == "VENTA" and factura_venta is not None:
        ya_en_padre_v = ComprobanteRetencionIVA.objects.filter(
            id_empresa=empresa,
            factura_venta=factura_venta,
            tipo_operacion="VENTA",
            estado="EMITIDO",
            activo=True,
        ).exists()
        ya_en_linea_v = LineaComprobanteRetencionIVA.objects.filter(
            id_empresa=empresa,
            factura_venta=factura_venta,
            activo=True,
            comprobante__tipo_operacion="VENTA",
            comprobante__estado="EMITIDO",
            comprobante__activo=True,
        ).exists()
        if ya_en_padre_v or ya_en_linea_v:
            raise RetencionFiscalError(
                f"La factura de venta '{factura_venta.numero_factura}' ya posee una retención de IVA emitida."
            )

    periodo = f"{fecha_emision:%Y%m}"
    comp_num_limpio = str(numero_comprobante or "").strip()
    if validar_formato_14_digitos and tipo_op == "VENTA":
        comp_num_limpio = validar_numero_comprobante_seniat_14(comp_num_limpio)

    if comp_num_limpio:
        if ComprobanteRetencionIVA.objects.filter(id_empresa=empresa, numero_comprobante=comp_num_limpio).exists():
            raise RetencionFiscalError(f"Ya existe un comprobante de retención IVA con número '{comp_num_limpio}'.")
        numero_comp_final = comp_num_limpio[:20]
    else:
        numero_comp_final = _generar_correlativo_comprobante(empresa, "RETENCION_IVA", periodo)

    quincena_eff = quincena if quincena is not None else (1 if fecha_emision.day <= 15 else 2)
    comp = ComprobanteRetencionIVA(
        id_empresa=empresa,
        numero_comprobante=numero_comp_final,
        tipo_operacion=tipo_op,
        quincena=quincena_eff,
        contacto=contacto,
        factura_compra=factura_compra,
        factura_venta=factura_venta,
        fecha_emision=fecha_emision,
        periodo_impositivo=periodo,
        numero_documento=str(numero_documento).strip(),
        numero_control=str(numero_control or "").strip(),
        numero_documento_afectado=str(numero_documento_afectado or "0").strip() or "0",
        tipo_transaccion=str(tipo_transaccion or "01").strip(),
        monto_total_documento=total_d,
        monto_exento=exento_d,
        base_imponible=base_d,
        alicuota_iva=alic_d,
        monto_iva=iva_d,
        porcentaje_retencion=pct_d,
        monto_retenido=ret_d,
        estado="EMITIDO",
    )
    comp.full_clean()
    comp.save()

    if tipo_op == "COMPRA" and factura_compra is not None and ret_d > 0:
        _reducir_cxp_por_retencion(
            empresa=empresa,
            factura_compra=factura_compra,
            monto_retenido=ret_d,
            numero_comprobante=numero_comp_final,
            etiqueta="IVA",
            usuario=usuario,
        )
    elif tipo_op == "VENTA" and factura_venta is not None and ret_d > 0:
        _reducir_cxc_por_retencion(
            empresa=empresa,
            factura_venta=factura_venta,
            monto_retenido=ret_d,
            numero_comprobante=numero_comp_final,
            etiqueta="IVA",
            usuario=usuario,
        )

    if ret_d > 0:
        tipo_asiento = "RETENCION_IVA_COMPRA" if tipo_op == "COMPRA" else "RETENCION_IVA_VENTA"
        ret_mb = _monto_retencion_moneda_base(
            ret_d,
            empresa,
            factura_compra=factura_compra,
            factura_venta=factura_venta,
            fecha_emision=fecha_emision,
        )
        asiento, _err = generar_asiento_o_fallar(
            tipo_asiento,
            comp,
            empresa=empresa,
            monto=ret_mb,
            usuario=usuario,
            ambito="FISCAL",
        )
        if asiento is not None:
            comp.asiento_contable = asiento
            comp.save(update_fields=["asiento_contable"])
    return comp


def registrar_retencion_iva_cliente(
    *,
    validar_formato_14_digitos: bool = True,
    **kwargs: Any,
):
    """Registra una retención de IVA recibida de cliente (VENTA), validando 14 dígitos SENIAT cuando se indica."""
    kwargs["tipo_operacion"] = "VENTA"
    fv = kwargs.get("factura_venta")
    if fv is not None:
        if not kwargs.get("numero_documento"):
            kwargs["numero_documento"] = fv.numero_factura
        if "numero_control" not in kwargs:
            kwargs["numero_control"] = getattr(fv, "numero_control", "") or ""
    return emitir_retencion_iva(validar_formato_14_digitos=validar_formato_14_digitos, **kwargs)


@transaction.atomic
def registrar_comprobante_iva_agrupado(
    *,
    empresa,
    contacto,
    lineas: list[dict[str, Any]],
    fecha_emision: date,
    tipo_operacion: str = "COMPRA",
    quincena: int | None = None,
    porcentaje_retencion: Decimal | None = None,
    numero_comprobante: str | None = None,
    validar_formato_14_digitos: bool = False,
    usuario=None,
):
    """Emite un único ComprobanteRetencionIVA quincenal agrupando múltiples facturas y/o múltiples alícuotas."""
    from apps.compras.models import FacturaCompra
    from apps.contabilidad.services import generar_asiento_o_fallar
    from apps.ventas.models import FacturaFiscal

    from .models import ComprobanteRetencionIVA, LineaComprobanteRetencionIVA
    from .services import PeriodoCerradoError, validar_periodo_abierto

    if getattr(contacto, "id_empresa_id", None) != empresa.pk:
        raise RetencionFiscalError("El contacto no pertenece a la empresa.")
    if not isinstance(lineas, list) or not lineas:
        raise RetencionFiscalError("Debe especificar al menos una línea de documento/alícuota a agrupar.")

    tipo_op = str(tipo_operacion or "COMPRA").strip().upper()
    if tipo_op not in ("COMPRA", "VENTA"):
        raise RetencionFiscalError("El tipo de operación debe ser COMPRA o VENTA.")
    if quincena is not None and quincena not in (1, 2):
        raise RetencionFiscalError("La quincena debe ser 1 (01-15) o 2 (16-Fin).")

    try:
        validar_periodo_abierto(empresa, fecha_emision)
    except PeriodoCerradoError as exc:
        raise RetencionFiscalError(str(exc)) from exc

    pct_default_raw = porcentaje_retencion
    if pct_default_raw is None:
        pct_cfg = getattr(contacto, "porcentaje_retencion_iva", None)
        pct_default_raw = Decimal(str(pct_cfg)) if pct_cfg and Decimal(str(pct_cfg)) > 0 else Decimal("75.00")
    pct_default = Decimal(str(pct_default_raw)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if pct_default < 0 or pct_default > _CIEN:
        raise RetencionFiscalError("El porcentaje de retención IVA debe estar entre 0 y 100.")

    periodo = f"{fecha_emision:%Y%m}"
    comp_num_limpio = str(numero_comprobante or "").strip()
    if validar_formato_14_digitos and tipo_op == "VENTA":
        comp_num_limpio = validar_numero_comprobante_seniat_14(comp_num_limpio)
    if comp_num_limpio:
        if ComprobanteRetencionIVA.objects.filter(id_empresa=empresa, numero_comprobante=comp_num_limpio).exists():
            raise RetencionFiscalError(f"Ya existe un comprobante de retención IVA con número '{comp_num_limpio}'.")
        numero_comp_final = comp_num_limpio[:20]
    else:
        numero_comp_final = _generar_correlativo_comprobante(empresa, "RETENCION_IVA", periodo)

    lineas_preparadas: list[dict[str, Any]] = []
    pares_doc_alicuota: set[tuple[str, Decimal]] = set()
    docs_exento_imputado: set[str] = set()
    docs_orden: list[str] = []
    totales_por_doc: dict[str, Decimal] = {}
    retencion_por_fc: dict[Any, tuple[Any, Decimal]] = {}
    retencion_por_fv: dict[Any, tuple[Any, Decimal]] = {}

    for idx, raw in enumerate(lineas, start=1):
        if not isinstance(raw, dict):
            raise RetencionFiscalError(f"Línea {idx}: estructura inválida.")

        fc_obj = None
        fv_obj = None
        raw_fc = raw.get("factura_compra")
        raw_fv = raw.get("factura_venta")
        if raw_fc is not None and raw_fc != "":
            if tipo_op != "COMPRA":
                raise RetencionFiscalError(f"Línea {idx}: factura_compra solo aplica en COMPRA.")
            fc_obj = (
                raw_fc
                if isinstance(raw_fc, FacturaCompra)
                else FacturaCompra.objects.filter(pk=raw_fc, id_empresa=empresa, activo=True).first()
            )
            if fc_obj is None or fc_obj.id_empresa_id != empresa.pk:
                raise RetencionFiscalError(f"Línea {idx}: factura de compra no encontrada en la empresa.")
            prov = getattr(fc_obj, "id_proveedor", None) or getattr(
                getattr(fc_obj, "id_orden_compra", None), "id_proveedor", None
            )
            if prov is not None and getattr(prov, "contacto_id", None) and prov.contacto_id != contacto.pk:
                raise RetencionFiscalError(
                    f"Línea {idx}: la factura de compra '{fc_obj.numero_factura}' pertenece a otro proveedor."
                )

        if raw_fv is not None and raw_fv != "":
            if tipo_op != "VENTA":
                raise RetencionFiscalError(f"Línea {idx}: factura_venta solo aplica en VENTA.")
            fv_obj = (
                raw_fv
                if isinstance(raw_fv, FacturaFiscal)
                else FacturaFiscal.objects.filter(pk=raw_fv, id_empresa=empresa, activo=True).first()
            )
            if fv_obj is None or fv_obj.id_empresa_id != empresa.pk:
                raise RetencionFiscalError(f"Línea {idx}: factura de venta no encontrada en la empresa.")
            cli = getattr(fv_obj, "id_cliente", None)
            if cli is not None and getattr(cli, "contacto_id", None) and cli.contacto_id != contacto.pk:
                raise RetencionFiscalError(
                    f"Línea {idx}: la factura de venta '{fv_obj.numero_factura}' pertenece a otro cliente."
                )

        nro_doc = str(
            raw.get("numero_documento")
            or (fc_obj.numero_factura if fc_obj is not None else "")
            or (fv_obj.numero_factura if fv_obj is not None else "")
        ).strip()
        if not nro_doc:
            raise RetencionFiscalError(f"Línea {idx}: debe indicar numero_documento.")

        nro_ctrl = str(
            raw.get("numero_control")
            if raw.get("numero_control") is not None
            else (
                getattr(fc_obj, "numero_control", "")
                if fc_obj is not None
                else (getattr(fv_obj, "numero_control", "") if fv_obj is not None else "")
            )
            or ""
        ).strip()

        fecha_doc = raw.get("fecha_documento") or (
            fc_obj.fecha_emision
            if fc_obj is not None
            else (fv_obj.fecha_emision if fv_obj is not None else fecha_emision)
        )
        tipo_tx = str(raw.get("tipo_transaccion") or "01").strip()
        if tipo_tx not in ("01", "02", "03"):
            raise RetencionFiscalError(f"Línea {idx}: tipo_transaccion inválido '{tipo_tx}'.")

        doc_key = (
            f"fc:{fc_obj.pk}"
            if fc_obj is not None
            else (f"fv:{fv_obj.pk}" if fv_obj is not None else f"doc:{nro_doc}")
        )
        if doc_key not in docs_orden:
            docs_orden.append(doc_key)

        # Anti-duplicado contra comprobantes previos ya emitidos
        if fc_obj is not None:
            if (
                ComprobanteRetencionIVA.objects.filter(
                    id_empresa=empresa,
                    factura_compra=fc_obj,
                    tipo_operacion="COMPRA",
                    estado="EMITIDO",
                    activo=True,
                ).exists()
                or LineaComprobanteRetencionIVA.objects.filter(
                    id_empresa=empresa,
                    factura_compra=fc_obj,
                    activo=True,
                    comprobante__tipo_operacion="COMPRA",
                    comprobante__estado="EMITIDO",
                    comprobante__activo=True,
                ).exists()
            ):
                raise RetencionFiscalError(
                    f"La factura de compra '{fc_obj.numero_factura}' ya posee una retención de IVA activa."
                )
        if fv_obj is not None:
            if (
                ComprobanteRetencionIVA.objects.filter(
                    id_empresa=empresa,
                    factura_venta=fv_obj,
                    tipo_operacion="VENTA",
                    estado="EMITIDO",
                    activo=True,
                ).exists()
                or LineaComprobanteRetencionIVA.objects.filter(
                    id_empresa=empresa,
                    factura_venta=fv_obj,
                    activo=True,
                    comprobante__tipo_operacion="VENTA",
                    comprobante__estado="EMITIDO",
                    comprobante__activo=True,
                ).exists()
            ):
                raise RetencionFiscalError(
                    f"La factura de venta '{fv_obj.numero_factura}' ya posee una retención de IVA activa."
                )

        base_l = _q4(raw.get("base_imponible", 0))
        exento_raw = _q4(raw.get("monto_exento", 0))
        alic_l = Decimal(str(raw.get("alicuota_iva", "16.00"))).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
        if base_l < 0 or exento_raw < 0 or alic_l < 0 or alic_l > _CIEN:
            raise RetencionFiscalError(f"Línea {idx}: montos base/exento o alícuota inválidos.")

        if (doc_key, alic_l) in pares_doc_alicuota:
            raise RetencionFiscalError(
                f"Línea {idx}: la alícuota {alic_l}% está duplicada para el documento '{nro_doc}' en el mismo comprobante."
            )
        pares_doc_alicuota.add((doc_key, alic_l))

        # Regla SENIAT TXT: el Monto Exento de una misma factura va solo en su primera fila
        if doc_key in docs_exento_imputado:
            exento_l = _CERO
        else:
            exento_l = exento_raw
            docs_exento_imputado.add(doc_key)

        iva_l = (
            _q4(raw["monto_iva"])
            if raw.get("monto_iva") is not None
            else (base_l * alic_l / _CIEN).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
        )
        pct_l = (
            Decimal(str(raw["porcentaje_retencion"])).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
            if raw.get("porcentaje_retencion") is not None
            else pct_default
        )
        if pct_l < 0 or pct_l > _CIEN:
            raise RetencionFiscalError(f"Línea {idx}: porcentaje_retencion fuera de rango 0..100.")
        ret_l = (iva_l * pct_l / _CIEN).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)

        total_l_explicit = _q4(raw["monto_total_documento"]) if raw.get("monto_total_documento") is not None else None
        totales_por_doc[doc_key] = totales_por_doc.get(doc_key, _CERO) + base_l + exento_l + iva_l

        if fc_obj is not None and ret_l > 0:
            prev_fc = retencion_por_fc.get(fc_obj.pk, (fc_obj, _CERO))[1]
            retencion_por_fc[fc_obj.pk] = (fc_obj, prev_fc + ret_l)
        if fv_obj is not None and ret_l > 0:
            prev_fv = retencion_por_fv.get(fv_obj.pk, (fv_obj, _CERO))[1]
            retencion_por_fv[fv_obj.pk] = (fv_obj, prev_fv + ret_l)

        lineas_preparadas.append(
            {
                "orden": idx,
                "doc_key": doc_key,
                "factura_compra": fc_obj,
                "factura_venta": fv_obj,
                "fecha_documento": fecha_doc,
                "tipo_transaccion": tipo_tx,
                "numero_documento": nro_doc,
                "numero_control": nro_ctrl,
                "numero_documento_afectado": str(raw.get("numero_documento_afectado") or "0").strip() or "0",
                "monto_total_explicit": total_l_explicit,
                "monto_exento": exento_l,
                "base_imponible": base_l,
                "alicuota_iva": alic_l,
                "monto_iva": iva_l,
                "porcentaje_retencion": pct_l,
                "monto_retenido": ret_l,
            }
        )

    for lp in lineas_preparadas:
        lp["monto_total_documento"] = (
            lp["monto_total_explicit"] if lp["monto_total_explicit"] is not None else totales_por_doc[lp["doc_key"]]
        )

    sum_base = sum((lp["base_imponible"] for lp in lineas_preparadas), _CERO)
    sum_exento = sum((lp["monto_exento"] for lp in lineas_preparadas), _CERO)
    sum_iva = sum((lp["monto_iva"] for lp in lineas_preparadas), _CERO)
    sum_ret = sum((lp["monto_retenido"] for lp in lineas_preparadas), _CERO)
    sum_total_docs = sum((totales_por_doc[dk] for dk in docs_orden), _CERO)

    primera = lineas_preparadas[0]
    unico_doc = len(docs_orden) == 1
    quincena_eff = quincena if quincena is not None else (1 if fecha_emision.day <= 15 else 2)

    comp = ComprobanteRetencionIVA(
        id_empresa=empresa,
        numero_comprobante=numero_comp_final,
        tipo_operacion=tipo_op,
        quincena=quincena_eff,
        contacto=contacto,
        factura_compra=primera["factura_compra"] if unico_doc else None,
        factura_venta=primera["factura_venta"] if unico_doc else None,
        fecha_emision=fecha_emision,
        periodo_impositivo=periodo,
        numero_documento=primera["numero_documento"] if unico_doc else f"AGRUPADO-{len(docs_orden)}-DOCS",
        numero_control=primera["numero_control"] if unico_doc else "",
        numero_documento_afectado=primera["numero_documento_afectado"] if unico_doc else "0",
        tipo_transaccion=primera["tipo_transaccion"] if unico_doc else "01",
        monto_total_documento=sum_total_docs,
        monto_exento=sum_exento,
        base_imponible=sum_base,
        alicuota_iva=primera["alicuota_iva"],
        monto_iva=sum_iva,
        porcentaje_retencion=primera["porcentaje_retencion"],
        monto_retenido=sum_ret,
        estado="EMITIDO",
    )
    comp.full_clean()
    comp.save()

    for lp in lineas_preparadas:
        linea_obj = LineaComprobanteRetencionIVA(
            id_empresa=empresa,
            comprobante=comp,
            orden=lp["orden"],
            factura_compra=lp["factura_compra"],
            factura_venta=lp["factura_venta"],
            fecha_documento=lp["fecha_documento"],
            tipo_transaccion=lp["tipo_transaccion"],
            numero_documento=lp["numero_documento"],
            numero_control=lp["numero_control"],
            numero_documento_afectado=lp["numero_documento_afectado"],
            monto_total_documento=lp["monto_total_documento"],
            monto_exento=lp["monto_exento"],
            base_imponible=lp["base_imponible"],
            alicuota_iva=lp["alicuota_iva"],
            monto_iva=lp["monto_iva"],
            porcentaje_retencion=lp["porcentaje_retencion"],
            monto_retenido=lp["monto_retenido"],
        )
        linea_obj.full_clean()
        linea_obj.save()

    for fc_item, monto_ret_fc in retencion_por_fc.values():
        _reducir_cxp_por_retencion(
            empresa=empresa,
            factura_compra=fc_item,
            monto_retenido=monto_ret_fc,
            numero_comprobante=numero_comp_final,
            etiqueta="IVA",
            usuario=usuario,
        )
    for fv_item, monto_ret_fv in retencion_por_fv.values():
        _reducir_cxc_por_retencion(
            empresa=empresa,
            factura_venta=fv_item,
            monto_retenido=monto_ret_fv,
            numero_comprobante=numero_comp_final,
            etiqueta="IVA",
            usuario=usuario,
        )

    if sum_ret > 0:
        tipo_asiento = "RETENCION_IVA_COMPRA" if tipo_op == "COMPRA" else "RETENCION_IVA_VENTA"
        sum_ret_mb = sum(
            (
                _monto_retencion_moneda_base(
                    lp["monto_retenido"],
                    empresa,
                    factura_compra=lp["factura_compra"],
                    factura_venta=lp["factura_venta"],
                    fecha_emision=fecha_emision,
                )
                for lp in lineas_preparadas
            ),
            Decimal("0.00"),
        )
        asiento, _err = generar_asiento_o_fallar(
            tipo_asiento,
            comp,
            empresa=empresa,
            monto=sum_ret_mb,
            usuario=usuario,
            ambito="FISCAL",
        )
        if asiento is not None:
            comp.asiento_contable = asiento
            comp.save(update_fields=["asiento_contable"])

    return comp


def _anular_comprobante_y_asiento(model_cls, comprobante, *, etiqueta: str, usuario=None):
    from apps.contabilidad.models import AsientoContable
    from apps.contabilidad.services import revertir_asiento

    from .services import PeriodoCerradoError, validar_periodo_abierto

    locked = model_cls.objects.select_for_update().get(pk=comprobante.pk)
    if locked.estado == "ANULADO":
        raise RetencionFiscalError(f"El comprobante de retención {etiqueta} ya está anulado.")
    try:
        validar_periodo_abierto(locked.id_empresa, locked.fecha_emision)
    except PeriodoCerradoError as exc:
        raise RetencionFiscalError(str(exc)) from exc

    if locked.asiento_contable_id is not None:
        asiento = AsientoContable.objects.select_for_update().get(pk=locked.asiento_contable_id)
        if asiento.estado_asiento == "BORRADOR":
            asiento.estado_asiento = "ANULADO"
            asiento.save(update_fields=["estado_asiento"])
        elif asiento.estado_asiento == "APROBADO":
            revertir_asiento(
                asiento,
                usuario=usuario,
                motivo=f"Anulación comprobante {locked.numero_comprobante}",
            )

    if getattr(locked, "tipo_operacion", "COMPRA") == "COMPRA" and locked.factura_compra_id is not None:
        _restaurar_cxp_por_anulacion(
            empresa=locked.id_empresa,
            factura_compra=locked.factura_compra,
            monto_retenido=locked.monto_retenido,
            numero_comprobante=locked.numero_comprobante,
            etiqueta=etiqueta,
        )
    elif (
        getattr(locked, "tipo_operacion", "COMPRA") == "VENTA"
        and getattr(locked, "factura_venta_id", None) is not None
    ):
        _restaurar_cxc_por_anulacion(
            empresa=locked.id_empresa,
            factura_venta=locked.factura_venta,
            numero_comprobante=locked.numero_comprobante,
            etiqueta=etiqueta,
        )

    locked.estado = "ANULADO"
    locked.save(update_fields=["estado", "fecha_actualizacion"])
    return locked


@transaction.atomic
def anular_retencion_iva(comprobante, *, usuario=None):
    from apps.contabilidad.models import AsientoContable
    from apps.contabilidad.services import revertir_asiento

    from .models import ComprobanteRetencionIVA, LineaComprobanteRetencionIVA
    from .services import PeriodoCerradoError, validar_periodo_abierto

    lineas_activas = list(
        LineaComprobanteRetencionIVA.objects.filter(comprobante=comprobante, activo=True).select_related(
            "factura_compra", "factura_venta"
        )
    )
    if not lineas_activas:
        return _anular_comprobante_y_asiento(ComprobanteRetencionIVA, comprobante, etiqueta="IVA", usuario=usuario)

    locked = ComprobanteRetencionIVA.objects.select_for_update().get(pk=comprobante.pk)
    if locked.estado == "ANULADO":
        raise RetencionFiscalError("El comprobante de retención IVA ya está anulado.")
    try:
        validar_periodo_abierto(locked.id_empresa, locked.fecha_emision)
    except PeriodoCerradoError as exc:
        raise RetencionFiscalError(str(exc)) from exc

    if locked.asiento_contable_id is not None:
        asiento = AsientoContable.objects.select_for_update().get(pk=locked.asiento_contable_id)
        if asiento.estado_asiento == "BORRADOR":
            asiento.estado_asiento = "ANULADO"
            asiento.save(update_fields=["estado_asiento"])
        elif asiento.estado_asiento == "APROBADO" and asiento.asiento_revertido_id is None:
            revertir_asiento(
                asiento,
                usuario=usuario,
                motivo=f"Anulación comprobante {locked.numero_comprobante}",
            )

    if locked.tipo_operacion == "COMPRA":
        por_fc: dict[Any, tuple[Any, Decimal]] = {}
        for ln in lineas_activas:
            if ln.factura_compra_id is not None:
                prev = por_fc.get(ln.factura_compra_id, (ln.factura_compra, _CERO))[1]
                por_fc[ln.factura_compra_id] = (ln.factura_compra, prev + Decimal(str(ln.monto_retenido)))
        for fc_obj, mto in por_fc.values():
            _restaurar_cxp_por_anulacion(
                empresa=locked.id_empresa,
                factura_compra=fc_obj,
                monto_retenido=mto,
                numero_comprobante=locked.numero_comprobante,
                etiqueta="IVA",
            )
    else:
        fvs_vistas: set[Any] = set()
        for ln in lineas_activas:
            if ln.factura_venta_id is not None and ln.factura_venta_id not in fvs_vistas:
                fvs_vistas.add(ln.factura_venta_id)
                _restaurar_cxc_por_anulacion(
                    empresa=locked.id_empresa,
                    factura_venta=ln.factura_venta,
                    numero_comprobante=locked.numero_comprobante,
                    etiqueta="IVA",
                )

    locked.estado = "ANULADO"
    locked.save(update_fields=["estado", "fecha_actualizacion"])
    return locked


def generar_txt_retenciones_iva_seniat(
    empresa,
    periodo_yyyymm: str,
    *,
    quincena: int | None = None,
) -> str:
    """Exporta archivo TXT SENIAT de 16 columnas separadas por tabulador (solo agente en COMPRA)."""
    from django.db.models import Prefetch

    from .models import ComprobanteRetencionIVA, LineaComprobanteRetencionIVA

    periodo = _validar_periodo_yyyymm(periodo_yyyymm)
    if quincena is not None and quincena not in (1, 2):
        raise RetencionFiscalError("La quincena debe ser 1 o 2.")

    rif_agente = _normalizar_rif(getattr(empresa, "identificador_fiscal", None))
    qs = (
        ComprobanteRetencionIVA.objects.filter(
            id_empresa=empresa,
            periodo_impositivo=periodo,
            tipo_operacion="COMPRA",
            estado="EMITIDO",
            activo=True,
        )
        .select_related("contacto")
        .prefetch_related(
            Prefetch(
                "lineas",
                queryset=LineaComprobanteRetencionIVA.objects.filter(activo=True).order_by("orden", "fecha_creacion"),
            )
        )
        .order_by("fecha_emision", "numero_comprobante")
    )
    if quincena is not None:
        qs = qs.filter(quincena=quincena)

    lineas: list[str] = []
    for c in qs:
        tipo_op_txt = "C" if c.tipo_operacion == "COMPRA" else "V"
        rif_sujeto = _normalizar_rif(getattr(c.contacto, "rif", None))
        detalles_agrupados = list(c.lineas.all())
        if detalles_agrupados:
            facturas_exento_emitido: set[str] = set()
            for ln in detalles_agrupados:
                doc_key = str(ln.factura_compra_id or ln.factura_venta_id or ln.numero_documento)
                if doc_key in facturas_exento_emitido:
                    exento_fila = Decimal("0.00")
                else:
                    exento_fila = Decimal(str(ln.monto_exento or "0"))
                    facturas_exento_emitido.add(doc_key)
                fecha_doc = (ln.fecha_documento or c.fecha_emision).strftime("%Y-%m-%d")
                nro_ctrl = (ln.numero_control or "").strip() or "NA"
                cols = [
                    rif_agente,
                    c.periodo_impositivo,
                    fecha_doc,
                    tipo_op_txt,
                    ln.tipo_transaccion or "01",
                    rif_sujeto,
                    ln.numero_documento,
                    nro_ctrl,
                    _q2(ln.monto_total_documento),
                    _q2(ln.base_imponible),
                    _q2(ln.monto_retenido),
                    (ln.numero_documento_afectado or "0").strip() or "0",
                    c.numero_comprobante,
                    _q2(exento_fila),
                    _q2(ln.alicuota_iva),
                    "0",
                ]
                lineas.append("\t".join(cols))
        else:
            nro_ctrl_legacy = (c.numero_control or "").strip() or "NA"
            cols = [
                rif_agente,
                c.periodo_impositivo,
                c.fecha_emision.strftime("%Y-%m-%d"),
                tipo_op_txt,
                c.tipo_transaccion,
                rif_sujeto,
                c.numero_documento,
                nro_ctrl_legacy,
                _q2(c.monto_total_documento),
                _q2(c.base_imponible),
                _q2(c.monto_retenido),
                c.numero_documento_afectado or "0",
                c.numero_comprobante,
                _q2(c.monto_exento),
                _q2(c.alicuota_iva),
                "0",
            ]
            lineas.append("\t".join(cols))
    return "\n".join(lineas)


@transaction.atomic
def emitir_retencion_islr(
    *,
    empresa,
    contacto,
    concepto,
    fecha_emision: date,
    numero_factura: str,
    monto_operacion: Decimal,
    numero_control: str = "",
    tipo_operacion: str = "COMPRA",
    factura_compra=None,
    factura_venta=None,
    numero_comprobante: str | None = None,
    valor_ut: Decimal | None = None,
    omitir_exencion: bool = False,
    usuario=None,
):
    """Emite atómicamente Comprobante de Retención ISLR (COMPRA o VENTA) con rebaja a CxP/CxC."""
    from apps.contabilidad.services import generar_asiento_o_fallar

    from .catalogo_islr_seniat import calcular_tarifa_2_islr, obtener_valor_ut
    from .models import ComprobanteRetencionISLR
    from .services import PeriodoCerradoError, validar_periodo_abierto

    if getattr(contacto, "id_empresa_id", None) != empresa.pk:
        raise RetencionFiscalError("El contacto no pertenece a la empresa.")
    if factura_compra is not None and factura_compra.id_empresa_id != empresa.pk:
        raise RetencionFiscalError("La factura de compra no pertenece a la empresa.")
    if factura_venta is not None and factura_venta.id_empresa_id != empresa.pk:
        raise RetencionFiscalError("La factura de venta no pertenece a la empresa.")

    tipo_op = str(tipo_operacion or "COMPRA").strip().upper()
    if tipo_op not in ("COMPRA", "VENTA"):
        raise RetencionFiscalError("El tipo de operación debe ser COMPRA o VENTA.")

    if tipo_op == "COMPRA" and getattr(contacto, "exento_islr", False) and not omitir_exencion:
        raise RetencionFiscalError("El sujeto retenido está marcado como exento de ISLR.")

    try:
        validar_periodo_abierto(empresa, fecha_emision)
    except PeriodoCerradoError as exc:
        raise RetencionFiscalError(str(exc)) from exc

    monto_d = _q4(monto_operacion)
    if monto_d <= 0:
        raise RetencionFiscalError("El monto de la operación debe ser mayor a cero.")

    if valor_ut is None:
        ut_d = obtener_valor_ut(empresa, fecha_emision)
    else:
        ut_d = _q4(valor_ut)

    pct_base_nuevo = Decimal(str(getattr(concepto, "porcentaje_base_imponible", Decimal("100.00"))))
    pct_base_legacy = Decimal(str(getattr(concepto, "base_imponible_pct", Decimal("100.00"))))
    base_pct = pct_base_nuevo if pct_base_nuevo != Decimal("100.00") else pct_base_legacy
    pct_ret = Decimal(str(concepto.porcentaje_retencion))
    base_gravable = (monto_d * base_pct / _CIEN).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)

    factor_min_ut = Decimal(str(getattr(concepto, "factor_minimo_ut", Decimal("0.0000")) or "0"))
    bajo_minimo_ut = (
        factor_min_ut > 0
        and ut_d > 0
        and base_gravable < (factor_min_ut * ut_d).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
    )

    if bajo_minimo_ut:
        sustraendo = _CERO
        retenido = _CERO
    elif bool(getattr(concepto, "es_tarifa_2", False)):
        if ut_d <= 0:
            raise RetencionFiscalError(
                "El valor de la Unidad Tributaria debe ser mayor a cero para calcular Tarifa N° 2."
            )
        retenido, pct_ret, sustraendo = calcular_tarifa_2_islr(base_gravable, ut_d)
    else:
        sustraendo = _CERO
        if concepto.aplica_sustraendo and Decimal(str(concepto.factor_sustraendo_ut)) > 0:
            sustraendo = (Decimal(str(concepto.factor_sustraendo_ut)) * ut_d * (pct_ret / _CIEN)).quantize(
                _CUATRO_DEC, rounding=ROUND_HALF_UP
            )
        retenido = max(
            _CERO,
            (base_gravable * pct_ret / _CIEN - sustraendo).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP),
        )

    if tipo_op == "COMPRA" and factura_compra is not None:
        if ComprobanteRetencionISLR.objects.filter(
            id_empresa=empresa,
            factura_compra=factura_compra,
            tipo_operacion="COMPRA",
            estado="EMITIDO",
            activo=True,
        ).exists():
            raise RetencionFiscalError(
                f"La factura de compra '{factura_compra.numero_factura}' ya posee una retención ISLR emitida."
            )
    if tipo_op == "VENTA" and factura_venta is not None:
        if ComprobanteRetencionISLR.objects.filter(
            id_empresa=empresa,
            factura_venta=factura_venta,
            tipo_operacion="VENTA",
            estado="EMITIDO",
            activo=True,
        ).exists():
            raise RetencionFiscalError(
                f"La factura de venta '{factura_venta.numero_factura}' ya posee una retención ISLR emitida."
            )

    periodo = f"{fecha_emision:%Y%m}"
    comp_num_limpio = str(numero_comprobante or "").strip()
    if comp_num_limpio:
        if ComprobanteRetencionISLR.objects.filter(id_empresa=empresa, numero_comprobante=comp_num_limpio).exists():
            raise RetencionFiscalError(f"Ya existe un comprobante ISLR con número '{comp_num_limpio}'.")
        numero_comp_final = comp_num_limpio[:20]
    else:
        numero_comp_final = _generar_correlativo_comprobante(empresa, "RETENCION_ISLR", periodo)

    comp = ComprobanteRetencionISLR(
        id_empresa=empresa,
        numero_comprobante=numero_comp_final,
        tipo_operacion=tipo_op,
        contacto=contacto,
        concepto=concepto,
        factura_compra=factura_compra,
        factura_venta=factura_venta,
        fecha_emision=fecha_emision,
        periodo_impositivo=periodo,
        numero_factura=str(numero_factura).strip(),
        numero_control=str(numero_control or "").strip(),
        monto_operacion=monto_d,
        valor_ut_aplicado=ut_d,
        sustraendo=sustraendo,
        porcentaje_retencion=pct_ret,
        monto_retenido=retenido,
        estado="EMITIDO",
    )
    comp.full_clean()
    comp.save()

    if tipo_op == "COMPRA" and factura_compra is not None and retenido > 0:
        _reducir_cxp_por_retencion(
            empresa=empresa,
            factura_compra=factura_compra,
            monto_retenido=retenido,
            numero_comprobante=numero_comp_final,
            etiqueta="ISLR",
            usuario=usuario,
        )
    elif tipo_op == "VENTA" and factura_venta is not None and retenido > 0:
        _reducir_cxc_por_retencion(
            empresa=empresa,
            factura_venta=factura_venta,
            monto_retenido=retenido,
            numero_comprobante=numero_comp_final,
            etiqueta="ISLR",
            usuario=usuario,
        )

    if retenido > 0:
        retenido_mb = _monto_retencion_moneda_base(
            retenido,
            empresa,
            factura_compra=factura_compra,
            factura_venta=factura_venta,
            fecha_emision=fecha_emision,
        )
        if tipo_op == "VENTA":
            asiento = _contabilizar_retencion_islr_venta(comp, empresa, retenido_mb, usuario=usuario)
        else:
            asiento, _err = generar_asiento_o_fallar(
                "RETENCION_ISLR",
                comp,
                empresa=empresa,
                monto=retenido_mb,
                usuario=usuario,
                ambito="FISCAL",
            )
        if asiento is not None:
            comp.asiento_contable = asiento
            comp.save(update_fields=["asiento_contable"])
    return comp


@transaction.atomic
def anular_retencion_islr(comprobante, *, usuario=None):
    from .models import ComprobanteRetencionISLR

    return _anular_comprobante_y_asiento(ComprobanteRetencionISLR, comprobante, etiqueta="ISLR", usuario=usuario)


def generar_xml_retenciones_islr_seniat(empresa, periodo_yyyymm: str) -> str:
    """Exporta XML SENIAT de relación mensual de retenciones ISLR (solo agente COMPRA)."""
    from .models import ComprobanteRetencionISLR

    periodo = _validar_periodo_yyyymm(periodo_yyyymm)
    rif_agente = _normalizar_rif(getattr(empresa, "identificador_fiscal", None))

    root = ET.Element(
        "RelacionRetencionesISLR",
        attrib={"RifAgente": rif_agente, "Periodo": periodo},
    )
    qs = (
        ComprobanteRetencionISLR.objects.filter(
            id_empresa=empresa,
            periodo_impositivo=periodo,
            tipo_operacion="COMPRA",
            estado="EMITIDO",
            activo=True,
        )
        .select_related("contacto", "concepto")
        .order_by("fecha_emision", "numero_comprobante")
    )
    for c in qs:
        if Decimal(str(c.monto_retenido or "0")) <= Decimal("0"):
            continue
        det = ET.SubElement(root, "DetalleRetencion")
        ET.SubElement(det, "RifRetenido").text = _normalizar_rif(getattr(c.contacto, "rif", None))
        ET.SubElement(det, "NumeroFactura").text = _limpiar_numero_factura_xml_seniat(c.numero_factura)
        ET.SubElement(det, "NumeroControl").text = _limpiar_numero_control_xml_seniat(c.numero_control)
        ET.SubElement(det, "FechaOperacion").text = c.fecha_emision.strftime("%d/%m/%Y")
        ET.SubElement(det, "CodigoConcepto").text = str(c.concepto.codigo or "").strip().zfill(3)
        ET.SubElement(det, "MontoOperacion").text = _q2(c.monto_operacion)
        ET.SubElement(det, "PorcentajeRetencion").text = _q2(c.porcentaje_retencion)

    cuerpo_xml = ET.tostring(root, encoding="iso-8859-1", xml_declaration=False).decode("iso-8859-1")
    return f'<?xml version="1.0" encoding="ISO-8859-1"?>\n{cuerpo_xml}'


def _render_comprobante_pdf(*, titulo: str, lineas: list[tuple[str, str]]) -> bytes:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buf = BytesIO()
    pdf = canvas.Canvas(buf, pagesize=letter)
    pdf.setTitle(titulo)
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, 740, titulo)
    pdf.line(50, 732, 560, 732)
    y = 706
    pdf.setFont("Helvetica", 10)
    for etiqueta, valor in lineas:
        pdf.drawString(50, y, f"{etiqueta}:")
        pdf.drawString(220, y, str(valor))
        y -= 20
        if y < 60:
            pdf.showPage()
            pdf.setFont("Helvetica", 10)
            y = 740
    pdf.save()
    return buf.getvalue()


def _etiquetas_agente_sujeto(comprobante) -> tuple[str, str]:
    emp_txt = f"{comprobante.id_empresa.nombre_legal} ({_normalizar_rif(comprobante.id_empresa.identificador_fiscal)})"
    cto_txt = f"{comprobante.contacto.nombre} ({_normalizar_rif(comprobante.contacto.rif)})"
    if getattr(comprobante, "tipo_operacion", "COMPRA") == "VENTA":
        return cto_txt, emp_txt
    return emp_txt, cto_txt


def generar_pdf_comprobante_retencion_iva(comprobante) -> bytes:
    agente, sujeto = _etiquetas_agente_sujeto(comprobante)
    return _render_comprobante_pdf(
        titulo="COMPROBANTE DE RETENCIÓN DE IVA (SENIAT)",
        lineas=[
            ("Nro. Comprobante", comprobante.numero_comprobante),
            ("Tipo Operación", getattr(comprobante, "tipo_operacion", "COMPRA")),
            ("Período Impositivo", comprobante.periodo_impositivo),
            ("Fecha de Emisión", comprobante.fecha_emision.isoformat()),
            ("Agente de Retención", agente),
            ("Sujeto Retenido", sujeto),
            ("Documento / Control", f"{comprobante.numero_documento} / {comprobante.numero_control or 'N/A'}"),
            ("Monto Total Documento", _q2(comprobante.monto_total_documento)),
            ("Base Imponible", _q2(comprobante.base_imponible)),
            ("IVA Causado", _q2(comprobante.monto_iva)),
            ("% Retención", f"{_q2(comprobante.porcentaje_retencion)}%"),
            ("IVA Retenido", _q2(comprobante.monto_retenido)),
            ("Estado", comprobante.estado),
        ],
    )


def generar_pdf_comprobante_retencion_islr(comprobante) -> bytes:
    agente, sujeto = _etiquetas_agente_sujeto(comprobante)
    return _render_comprobante_pdf(
        titulo="COMPROBANTE DE RETENCIÓN DE ISLR (DECRETO 1808)",
        lineas=[
            ("Nro. Comprobante", comprobante.numero_comprobante),
            ("Tipo Operación", getattr(comprobante, "tipo_operacion", "COMPRA")),
            ("Período Impositivo", comprobante.periodo_impositivo),
            ("Fecha de Emisión", comprobante.fecha_emision.isoformat()),
            ("Agente de Retención", agente),
            ("Sujeto Retenido", sujeto),
            ("Concepto", f"{comprobante.concepto.codigo} - {comprobante.concepto.nombre}"),
            ("Factura / Control", f"{comprobante.numero_factura} / {comprobante.numero_control or 'N/A'}"),
            ("Monto Operación", _q2(comprobante.monto_operacion)),
            ("% Retención", f"{_q2(comprobante.porcentaje_retencion)}%"),
            ("Sustraendo Aplicado", _q2(comprobante.sustraendo)),
            ("ISLR Retenido", _q2(comprobante.monto_retenido)),
            ("Estado", comprobante.estado),
        ],
    )


def calcular_igtf_y_itf_bancario(
    monto: Decimal,
    moneda_iso: str,
    *,
    es_contribuyente_especial: bool = False,
    es_debito_bancario: bool = False,
    alicuota_igtf: Decimal = Decimal("3.00"),
    alicuota_itf: Decimal = Decimal("2.00"),
) -> dict[str, Any]:
    """Desglosa IGTF 3% (divisas/cripto) e ITF bancario 2% (débitos Bs de SPE)."""
    monto_d = _q4(monto)
    if monto_d < 0:
        raise RetencionFiscalError("El monto base para IGTF/ITF no puede ser negativo.")
    iso = str(moneda_iso or "USD").strip().upper()
    es_bolivar = iso in {"VES", "BS", "VEF", "VEB"}

    igtf_d = _CERO
    aplica_igtf = not es_bolivar and monto_d > 0
    if aplica_igtf:
        igtf_d = (monto_d * Decimal(str(alicuota_igtf)) / _CIEN).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)

    itf_d = _CERO
    aplica_itf = es_bolivar and es_contribuyente_especial and es_debito_bancario and monto_d > 0
    if aplica_itf:
        itf_d = (monto_d * Decimal(str(alicuota_itf)) / _CIEN).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)

    return {
        "moneda_iso": iso,
        "monto_base": monto_d,
        "aplica_igtf": aplica_igtf,
        "alicuota_igtf": Decimal(str(alicuota_igtf)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP),
        "igtf": igtf_d,
        "aplica_itf_bancario": aplica_itf,
        "alicuota_itf_bancario": Decimal(str(alicuota_itf)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP),
        "itf_bancario": itf_d,
        "total_impuestos": (igtf_d + itf_d).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP),
    }


def generar_libro_inventario_art177(empresa, fecha_inicio: date, fecha_fin: date) -> dict[str, Any]:
    """Libro de Inventario Fiscal (Art. 177 LISLR) usando únicamente movimientos ``ambito='FISCAL'``."""
    from apps.finanzas.services_trimonetario import TasaCambioError, obtener_tasa_por_tipo
    from apps.inventario.models import MovimientoInventario

    if fecha_inicio > fecha_fin:
        raise RetencionFiscalError("'fecha_inicio' no puede ser posterior a 'fecha_fin'.")

    tz = timezone.get_current_timezone()
    dt_inicio = timezone.make_aware(datetime.combine(fecha_inicio, time.min), tz)
    dt_fin = timezone.make_aware(datetime.combine(fecha_fin, time.max), tz)

    moneda_base = getattr(empresa, "id_moneda_base", None)
    moneda_pais = getattr(empresa, "id_moneda_pais", None) or moneda_base
    tasa_fiscal = Decimal("1.0000")
    if moneda_base is not None and moneda_pais is not None and moneda_base.pk != moneda_pais.pk:
        try:
            tasa_obj = obtener_tasa_por_tipo(
                moneda_base,
                moneda_pais,
                empresa=empresa,
                solo_oficial_fiscal=True,
                fecha=fecha_fin,
            )
            if tasa_obj is not None:
                tasa_fiscal = Decimal(str(tasa_obj.valor_tasa))
        except TasaCambioError:
            tasa_fiscal = Decimal("1.0000")

    movs = (
        MovimientoInventario.objects.filter(
            id_empresa=empresa,
            ambito="FISCAL",
            fecha_hora_movimiento__lte=dt_fin,
        )
        .select_related("id_producto")
        .order_by("fecha_hora_movimiento")
    )

    por_prod: dict[str, dict[str, Any]] = {}
    for m in movs:
        pid = str(m.id_producto_id)
        item = por_prod.setdefault(
            pid,
            {
                "id_producto": pid,
                "sku": getattr(m.id_producto, "sku", "") or "",
                "nombre_producto": m.id_producto.nombre_producto,
                "existencia_inicial": _CERO,
                "entradas": _CERO,
                "salidas": _CERO,
                "retiros_autoconsumo": _CERO,
                "costo_unitario_base": Decimal(str(getattr(m.id_producto, "costo_promedio", 0) or 0)),
            },
        )
        cant = Decimal(str(m.cantidad))
        es_previo = m.fecha_hora_movimiento < dt_inicio

        if m.tipo_movimiento in _TIPOS_ENTRADA:
            if es_previo:
                item["existencia_inicial"] += cant
            else:
                item["entradas"] += cant
        elif m.tipo_movimiento in _TIPOS_RETIRO:
            if es_previo:
                item["existencia_inicial"] -= cant
            else:
                item["retiros_autoconsumo"] += cant
        elif m.tipo_movimiento in _TIPOS_SALIDA:
            if es_previo:
                item["existencia_inicial"] -= cant
            else:
                item["salidas"] += cant
        elif m.tipo_movimiento == "AJUSTE":
            if es_previo:
                item["existencia_inicial"] += cant
            elif cant >= 0:
                item["entradas"] += cant
            else:
                item["salidas"] += abs(cant)

        if m.costo_unitario_movimiento is not None and not es_previo:
            item["costo_unitario_base"] = Decimal(str(m.costo_unitario_movimiento))

    filas: list[dict[str, Any]] = []
    valor_total_fiscal = _CERO
    for item in sorted(por_prod.values(), key=lambda x: x["nombre_producto"]):
        ex_final = (
            item["existencia_inicial"] + item["entradas"] - item["salidas"] - item["retiros_autoconsumo"]
        ).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
        costo_fiscal = (item["costo_unitario_base"] * tasa_fiscal).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
        val_final = (ex_final * costo_fiscal).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
        valor_total_fiscal += val_final
        filas.append(
            {
                "id_producto": item["id_producto"],
                "sku": item["sku"],
                "nombre_producto": item["nombre_producto"],
                "existencia_inicial": str(item["existencia_inicial"].quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)),
                "entradas": str(item["entradas"].quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)),
                "salidas": str(item["salidas"].quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)),
                "retiros_autoconsumo": str(item["retiros_autoconsumo"].quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)),
                "existencia_final": str(ex_final),
                "costo_unitario_fiscal": str(costo_fiscal),
                "valor_final_fiscal": str(val_final),
            }
        )

    return {
        "empresa_id": str(empresa.pk),
        "fecha_inicio": fecha_inicio.isoformat(),
        "fecha_fin": fecha_fin.isoformat(),
        "ambito": "FISCAL",
        "moneda_pais": getattr(moneda_pais, "codigo_iso", "USD") if moneda_pais else "USD",
        "tasa_fiscal_aplicada": str(tasa_fiscal.quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)),
        "valor_total_fiscal": str(valor_total_fiscal.quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)),
        "items": filas,
    }


if TYPE_CHECKING:
    from .pdf_arc_islr import construir_resumen_arc_anual, generar_pdf_arc_anual
    from .services_retenciones_municipales import (
        anular_retencion_municipal,
        generar_pdf_comprobante_retencion_municipal,
        generar_txt_retenciones_municipales,
        registrar_retencion_municipal,
    )

_REEXPORTS_MUNICIPALES = (
    "anular_retencion_municipal",
    "generar_pdf_comprobante_retencion_municipal",
    "generar_txt_retenciones_municipales",
    "registrar_retencion_municipal",
)
_REEXPORTS_ARC = (
    "construir_resumen_arc_anual",
    "generar_pdf_arc_anual",
)


def __getattr__(name: str) -> Any:
    if name in _REEXPORTS_MUNICIPALES:
        from . import services_retenciones_municipales as _muni

        return getattr(_muni, name)
    if name in _REEXPORTS_ARC:
        from . import pdf_arc_islr as _arc

        return getattr(_arc, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "RetencionFiscalError",
    "anular_retencion_islr",
    "anular_retencion_iva",
    "anular_retencion_municipal",
    "calcular_igtf_y_itf_bancario",
    "construir_resumen_arc_anual",
    "emitir_retencion_islr",
    "emitir_retencion_iva",
    "generar_libro_inventario_art177",
    "generar_pdf_arc_anual",
    "generar_pdf_comprobante_retencion_islr",
    "generar_pdf_comprobante_retencion_iva",
    "generar_pdf_comprobante_retencion_municipal",
    "generar_txt_retenciones_iva_seniat",
    "generar_txt_retenciones_municipales",
    "generar_xml_retenciones_islr_seniat",
    "registrar_comprobante_iva_agrupado",
    "registrar_retencion_iva_cliente",
    "registrar_retencion_municipal",
    "validar_numero_comprobante_seniat_14",
]
