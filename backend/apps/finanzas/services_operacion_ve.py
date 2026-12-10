"""Operación Venezolana Avanzada de Cobros (Plan 12 — Ola B, Entregables 2 y 3):

1. Diferencial Cambiario Realizado al cobrar en ``VES`` facturas indexadas a ``USD``
   con emisión atómica de ``NotaDebitoFiscal`` / ``NotaCreditoFiscal`` e IVA proporcional
   (Art. 25 Ley de IVA / Art. 38 Reglamento) y ajuste de redondeo de céntimos (<= 0.05 Bs).
2. Cobro de IGTF (3%) en 3 modos operativos reales de calle:
   - ``MISMO_METODO``: principal + 3% en el mismo medio en divisas.
   - ``METODO_ALTERNO_VES``: principal en divisas + pago hermano simultáneo en ``VES`` a tasa BCV.
   - ``CARGO_DIFERIDO_VES``: principal en divisas + ``CuentaPorCobrar`` separada fija en ``VES``
     (``es_cargo_igtf=True``, no re-indexable a USD aunque suba la tasa después).
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db import models as dj_models
from django.db import transaction
from django.utils import timezone

from .services_conciliacion_pagos import (
    ConciliacionContableError,
    ConciliacionPagoError,
    ConciliacionTenantError,
    _extraer_empresa_id,
    _fecha_local_pago,
    _parse_decimal_positivo,
    _resolver_contacto_documento,
    _sincronizar_factura_desde_cxc,
    aplicar_pago_a_documentos,
    saldo_disponible_pago,
    saldo_pendiente_documento,
)

_DOS_DEC = Decimal("0.01")
_CUATRO_DEC = Decimal("0.0001")
_OCHO_DEC = Decimal("0.00000001")
_CIEN = Decimal("100")
_UMBRAL_REDONDEO_VES = Decimal("0.05")
_TASAS_IVA_ESTANDAR_VE = (Decimal("0.00"), Decimal("8.00"), Decimal("16.00"), Decimal("31.00"))


def _obtener_moneda_ves(empresa: Any):
    from .models import Moneda

    mon = (
        Moneda.objects.filter(codigo_iso__iexact="VES")
        .filter(dj_models.Q(empresa=empresa) | dj_models.Q(empresa__isnull=True) | dj_models.Q(es_publica=True))
        .order_by("empresa_id")
        .first()
    )
    if mon is None:
        raise ConciliacionPagoError("No existe la moneda 'VES' activa o configurada en el sistema.")
    return mon


def _normalizar_alicuota_ve(subtotal: Decimal, impuesto: Decimal) -> Decimal:
    if subtotal <= Decimal("0") or impuesto <= Decimal("0"):
        return Decimal("0.00")
    cruda = ((impuesto / subtotal) * _CIEN).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    for est in _TASAS_IVA_ESTANDAR_VE:
        if abs(cruda - est) <= Decimal("0.20"):
            return est
    return cruda


def desglosar_diferencial_iva_proporcional(factura: Any, monto_diferencial_ves: Decimal) -> dict[str, Any]:
    """Prorratea ``abs(diff_ves)`` según la composición tributaria original de ``factura``.

    Para cada grupo de alícuota ``g`` (Exento 0%, Reducido 8%, General 16%, Suntuario 31%):
    - ``w_g = total_grupo / total_factura_sin_igtf``
    - ``total_diff_g = round(abs_diff * w_g, 2)`` (residuo al último grupo)
    - ``base_g = round(total_diff_g / (1 + alicuota_g / 100), 2)``
    - ``iva_g = total_diff_g - base_g``
    """
    total_abs = abs(Decimal(str(monto_diferencial_ves))).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if total_abs <= Decimal("0.00"):
        return {
            "base_total": Decimal("0.00"),
            "iva_total": Decimal("0.00"),
            "monto_total": Decimal("0.00"),
            "grupos": [],
        }

    grupos_brutos: dict[Decimal, Decimal] = {}
    detalles = list(factura.detalles.all()) if hasattr(factura, "detalles") else []
    for det in detalles:
        sub = Decimal(str(det.subtotal or "0"))
        imp = Decimal(str(det.monto_impuesto or "0"))
        tot = (sub + imp).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
        if tot <= Decimal("0"):
            continue
        alic = _normalizar_alicuota_ve(sub, imp)
        grupos_brutos[alic] = grupos_brutos.get(alic, Decimal("0")) + tot

    if not grupos_brutos:
        base_f = Decimal(str(getattr(factura, "base_imponible", "0") or "0"))
        iva_f = Decimal(str(getattr(factura, "monto_iva", "0") or "0"))
        igtf_f = Decimal(str(getattr(factura, "monto_igtf", "0") or "0"))
        tot_f = max(Decimal("0"), Decimal(str(factura.monto_total)) - igtf_f)
        if iva_f > Decimal("0") and base_f > Decimal("0"):
            alic_hdr = _normalizar_alicuota_ve(base_f, iva_f)
            gravado_tot = base_f + iva_f
            exento_tot = max(Decimal("0"), tot_f - gravado_tot)
            if exento_tot > Decimal("0.01"):
                grupos_brutos[Decimal("0.00")] = exento_tot
                grupos_brutos[alic_hdr] = gravado_tot
            else:
                grupos_brutos[alic_hdr] = tot_f if tot_f > Decimal("0") else gravado_tot
        else:
            grupos_brutos[Decimal("0.00")] = tot_f if tot_f > Decimal("0") else Decimal("1.00")

    suma_pesos = sum(grupos_brutos.values(), Decimal("0"))
    alicuotas_ordenadas = sorted(grupos_brutos.keys())
    grupos_out: list[dict[str, Decimal]] = []
    acum_total = Decimal("0.00")
    base_acum = Decimal("0.00")
    iva_acum = Decimal("0.00")

    for idx, alic in enumerate(alicuotas_ordenadas):
        es_ultimo = idx == len(alicuotas_ordenadas) - 1
        if es_ultimo:
            tot_g = (total_abs - acum_total).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
        else:
            peso = grupos_brutos[alic] / suma_pesos
            tot_g = (total_abs * peso).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
            acum_total += tot_g

        if alic <= Decimal("0"):
            base_g = tot_g
            iva_g = Decimal("0.00")
        else:
            factor = Decimal("1") + (alic / _CIEN)
            base_g = (tot_g / factor).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
            iva_g = (tot_g - base_g).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)

        base_acum += base_g
        iva_acum += iva_g
        grupos_out.append(
            {
                "alicuota_iva": alic,
                "base_imponible": base_g,
                "monto_iva": iva_g,
                "total_grupo": tot_g,
            }
        )

    return {
        "base_total": base_acum.quantize(_DOS_DEC, rounding=ROUND_HALF_UP),
        "iva_total": iva_acum.quantize(_DOS_DEC, rounding=ROUND_HALF_UP),
        "monto_total": (base_acum + iva_acum).quantize(_DOS_DEC, rounding=ROUND_HALF_UP),
        "grupos": grupos_out,
    }


def _convertir_ves_a_moneda_base_empresa(empresa: Any, monto_ves: Decimal, tasa_pago: Decimal) -> Decimal:
    moneda_base = getattr(empresa, "id_moneda_base", None)
    base_iso = (getattr(moneda_base, "codigo_iso", "") or "VES").strip().upper()
    if base_iso == "VES" or tasa_pago <= Decimal("0"):
        return monto_ves.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    return (monto_ves / tasa_pago).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)


def _contabilizar_documento_diferencial(
    *,
    empresa: Any,
    documento: Any,
    es_nota_debito: bool,
    base_ves: Decimal,
    iva_ves: Decimal,
    tasa_pago: Decimal,
    fecha_asiento: date,
    usuario: Any = None,
) -> Any:
    """Contabiliza la ND/NC fiscal de diferencial cambiario en moneda base de la empresa."""
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import (
        AsientoError,
        contabilidad_habilitada,
        crear_asiento_compuesto,
        generar_asiento_o_fallar,
    )

    base_mb = _convertir_ves_a_moneda_base_empresa(empresa, base_ves, tasa_pago)
    iva_mb = _convertir_ves_a_moneda_base_empresa(empresa, iva_ves, tasa_pago)
    total_mb = (base_mb + iva_mb).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if total_mb <= Decimal("0.00"):
        return None

    tipo_base = "NOTA_DEBITO_FISCAL" if es_nota_debito else "DEVOLUCION_VENTA"
    tipo_iva = "NOTA_DEBITO_FISCAL_IVA" if es_nota_debito else "DEVOLUCION_VENTA_IVA"

    tiene_mapeo_base = MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento=tipo_base, activo=True).exists()
    tiene_mapeo_iva = (
        iva_mb <= Decimal("0.00")
        or MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento=tipo_iva, activo=True).exists()
    )

    try:
        if tiene_mapeo_base and tiene_mapeo_iva:
            asiento_b = None
            if base_mb > Decimal("0.00"):
                asiento_b, _ = generar_asiento_o_fallar(
                    tipo_base,
                    documento,
                    empresa,
                    monto=base_mb,
                    usuario=usuario,
                    ambito="FISCAL",
                )
            if iva_mb > Decimal("0.00"):
                asiento_i, _ = generar_asiento_o_fallar(
                    tipo_iva,
                    documento,
                    empresa,
                    monto=iva_mb,
                    usuario=usuario,
                    ambito="FISCAL",
                )
                if asiento_b is None:
                    asiento_b = asiento_i
            return asiento_b

        # Fallback por PlanCuentas cuando no existen mapeos específicos de ND/NC
        cta_cxc = PlanCuentas.objects.filter(
            id_empresa=empresa, codigo_cuenta__in=["1.1.03", "1.1.02"], activo=True, es_imputable=True
        ).first()
        cta_iva = PlanCuentas.objects.filter(
            id_empresa=empresa, codigo_cuenta__in=["2.1.05", "2.1.04"], activo=True, es_imputable=True
        ).first()
        if es_nota_debito:
            cta_dif = PlanCuentas.objects.filter(
                id_empresa=empresa, codigo_cuenta__in=["4.2.01", "4.1.01"], activo=True, es_imputable=True
            ).first()
        else:
            cta_dif = PlanCuentas.objects.filter(
                id_empresa=empresa, codigo_cuenta__in=["5.2.01", "5.1.01", "4.1.01"], activo=True, es_imputable=True
            ).first()

        if cta_cxc is not None and cta_dif is not None:
            lineas: list[dict[str, Any]] = []
            if es_nota_debito:
                lineas.append(
                    {
                        "cuenta": cta_cxc,
                        "debe": total_mb,
                        "haber": Decimal("0.00"),
                        "descripcion_detalle": f"CxC Diferencial Cambiario {documento}",
                    }
                )
                if base_mb > Decimal("0.00"):
                    lineas.append(
                        {
                            "cuenta": cta_dif,
                            "debe": Decimal("0.00"),
                            "haber": base_mb,
                            "descripcion_detalle": f"Ingreso por Diferencial Cambiario {documento}",
                        }
                    )
                if iva_mb > Decimal("0.00"):
                    lineas.append(
                        {
                            "cuenta": cta_iva or cta_dif,
                            "debe": Decimal("0.00"),
                            "haber": iva_mb,
                            "descripcion_detalle": f"IVA Débito Fiscal Diferencial {documento}",
                        }
                    )
            else:
                if base_mb > Decimal("0.00"):
                    lineas.append(
                        {
                            "cuenta": cta_dif,
                            "debe": base_mb,
                            "haber": Decimal("0.00"),
                            "descripcion_detalle": f"Pérdida por Diferencial Cambiario {documento}",
                        }
                    )
                if iva_mb > Decimal("0.00"):
                    lineas.append(
                        {
                            "cuenta": cta_iva or cta_dif,
                            "debe": iva_mb,
                            "haber": Decimal("0.00"),
                            "descripcion_detalle": f"Rebaja IVA Débito Fiscal Diferencial {documento}",
                        }
                    )
                lineas.append(
                    {
                        "cuenta": cta_cxc,
                        "debe": Decimal("0.00"),
                        "haber": total_mb,
                        "descripcion_detalle": f"Rebaja CxC por NC Diferencial {documento}",
                    }
                )
            return crear_asiento_compuesto(
                empresa=empresa,
                descripcion=f"{'Nota de Débito' if es_nota_debito else 'Nota de Crédito'} Diferencial Cambiario {documento}",
                lineas=lineas,
                fecha_asiento=fecha_asiento,
                documento=documento,
                tipo=tipo_base,
                usuario=usuario,
                ambito="FISCAL",
                aprobar=True,
            )

        if not contabilidad_habilitada(empresa):
            return None

        asiento_fb, _ = generar_asiento_o_fallar(
            tipo_base,
            documento,
            empresa,
            monto=total_mb,
            usuario=usuario,
            ambito="FISCAL",
        )
        return asiento_fb
    except AsientoError as exc:
        raise ConciliacionContableError(str(exc)) from exc


def _contabilizar_redondeo_centimos(
    *,
    empresa: Any,
    pago: Any,
    diff_ves: Decimal,
    tasa_pago: Decimal,
    fecha_asiento: date,
    usuario: Any = None,
) -> Any:
    """Registra ajuste de redondeo de céntimos (<= 0.05 Bs) sin emitir ND/NC."""
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import contabilidad_habilitada, crear_asiento_compuesto, generar_asiento_o_fallar

    abs_ves = abs(diff_ves).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if abs_ves <= Decimal("0.00"):
        return None
    monto_mb = _convertir_ves_a_moneda_base_empresa(empresa, abs_ves, tasa_pago)
    if monto_mb <= Decimal("0.00"):
        monto_mb = Decimal("0.01")

    es_ganancia = diff_ves > Decimal("0.00")
    tipo_asiento = "GANANCIA_CAMBIARIA" if es_ganancia else "PERDIDA_CAMBIARIA"
    if MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento=tipo_asiento, activo=True).exists():
        asiento, _ = generar_asiento_o_fallar(
            tipo_asiento,
            pago,
            empresa,
            monto=monto_mb,
            usuario=usuario,
            ambito="FISCAL",
        )
        return asiento

    cta_cxc = PlanCuentas.objects.filter(
        id_empresa=empresa, codigo_cuenta__in=["1.1.03", "1.1.01", "1.1.02"], activo=True, es_imputable=True
    ).first()
    qs_red = PlanCuentas.objects.filter(
        id_empresa=empresa,
        codigo_cuenta__in=["4.2.01", "5.2.01", "4.1.01", "5.1.01"],
        activo=True,
        es_imputable=True,
    )
    if cta_cxc is not None:
        qs_red = qs_red.exclude(pk=cta_cxc.pk)
    cta_red = qs_red.first()

    if cta_cxc is not None and cta_red is not None:
        lineas = (
            [
                {
                    "cuenta": cta_cxc,
                    "debe": monto_mb,
                    "haber": Decimal("0.00"),
                    "descripcion_detalle": f"Ajuste redondeo céntimos cobro VES ({diff_ves} Bs)",
                },
                {
                    "cuenta": cta_red,
                    "debe": Decimal("0.00"),
                    "haber": monto_mb,
                    "descripcion_detalle": f"Redondeo cambiario cobro VES ({diff_ves} Bs)",
                },
            ]
            if es_ganancia
            else [
                {
                    "cuenta": cta_red,
                    "debe": monto_mb,
                    "haber": Decimal("0.00"),
                    "descripcion_detalle": f"Redondeo cambiario cobro VES ({diff_ves} Bs)",
                },
                {
                    "cuenta": cta_cxc,
                    "debe": Decimal("0.00"),
                    "haber": monto_mb,
                    "descripcion_detalle": f"Ajuste redondeo céntimos cobro VES ({diff_ves} Bs)",
                },
            ]
        )
        return crear_asiento_compuesto(
            empresa=empresa,
            descripcion=f"Ajuste redondeo céntimos ({diff_ves} VES) — Pago {pago.referencia or pago.pk}",
            lineas=lineas,
            fecha_asiento=fecha_asiento,
            documento=pago,
            tipo=tipo_asiento,
            usuario=usuario,
            ambito="FISCAL",
            aprobar=True,
        )

    if not contabilidad_habilitada(empresa):
        return None
    return None


@transaction.atomic
def liquidar_cobro_ves_con_diferencial_fiscal(
    *,
    pago: Any,
    factura: Any = None,
    cuenta_por_cobrar: Any = None,
    tasa_pago: Decimal | None = None,
    tasa_factura: Decimal | None = None,
    monto_ves_aplicar: Decimal | None = None,
    generar_asiento: bool = True,
    usuario: Any = None,
) -> dict[str, Any]:
    """Liquida atómicamente un cobro en ``VES`` sobre una factura indexada a ``USD`` emitiendo ND/NC fiscal.

    - Si ``diff_ves > 0.05`` (``tasa_pago > tasa_factura``): emite ``NotaDebitoFiscal`` en ``VES`` con
      IVA proporcional + su ``CuentaPorCobrar`` y reparte el único ``Pago`` en ``VES`` liquidando
      tanto la ``FacturaFiscal`` original (a su Bs histórico) como la ``NotaDebitoFiscal`` del diferencial.
    - Si ``diff_ves < -0.05`` (``tasa_pago < tasa_factura``): emite ``NotaCreditoFiscal`` en ``VES``
      con IVA proporcional que rebaja la factura original y aplica el ``Pago`` en ``VES`` cerrando a ``0.00``.
    - Si ``abs(diff_ves) <= 0.05``: no emite ND/NC por céntimos; cierra la factura y contabiliza el redondeo.
    """
    from apps.cuentas_por_cobrar.models import AbonoCxC, CuentaPorCobrar
    from apps.fiscal.services import PeriodoCerradoError, siguiente_numero, validar_periodo_abierto
    from apps.ventas.models import (
        DetalleNotaCreditoFiscal,
        DetalleNotaDebitoFiscal,
        FacturaFiscal,
        NotaCreditoFiscal,
        NotaDebitoFiscal,
    )
    from apps.ventas.services import obtener_siguiente_numero_control_fiscal

    from .models import AsignacionPago, Pago

    pago_locked = (
        Pago.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_moneda", "id_contacto")
        .get(pk=pago.pk)
    )
    if pago_locked.tipo_operacion != "INGRESO":
        raise ConciliacionPagoError("Solo los pagos de INGRESO pueden liquidar cobros con diferencial fiscal.")

    pago_iso = (getattr(pago_locked.id_moneda, "codigo_iso", "") or "").strip().upper()
    if pago_iso != "VES":
        raise ConciliacionPagoError("La liquidación con diferencial cambiario fiscal requiere un Pago en moneda VES.")

    empresa = pago_locked.id_empresa
    empresa_id = _extraer_empresa_id(pago_locked)

    cxc_locked: CuentaPorCobrar | None = None
    factura_locked: FacturaFiscal | None = None

    if cuenta_por_cobrar is not None:
        cxc_locked = (
            CuentaPorCobrar.objects.select_for_update(of=("self",))
            .select_related("id_moneda", "id_factura_fiscal", "cliente")
            .get(pk=cuenta_por_cobrar.pk)
        )
        if cxc_locked.empresa_id != empresa_id:
            raise ConciliacionTenantError("La CuentaPorCobrar pertenece a otra empresa.")
        if getattr(cxc_locked, "es_cargo_igtf", False):
            raise ConciliacionPagoError(
                "Los cargos diferidos de IGTF en VES son fijos (no re-indexables) y no generan ND/NC cambiaria."
            )
        if cxc_locked.id_factura_fiscal_id:
            factura_locked = (
                FacturaFiscal.objects.select_for_update(of=("self",))
                .select_related("id_moneda", "id_cliente")
                .get(pk=cxc_locked.id_factura_fiscal_id)
            )
        elif isinstance(cxc_locked.documento_json, dict) and cxc_locked.documento_json.get("id_factura"):
            factura_locked = (
                FacturaFiscal.objects.select_for_update(of=("self",))
                .select_related("id_moneda", "id_cliente")
                .filter(pk=cxc_locked.documento_json["id_factura"], id_empresa=empresa)
                .first()
            )

    if factura is not None:
        fac_cand = (
            FacturaFiscal.objects.select_for_update(of=("self",))
            .select_related("id_moneda", "id_cliente")
            .get(pk=factura.pk)
        )
        if fac_cand.id_empresa_id != empresa_id:
            raise ConciliacionTenantError("La FacturaFiscal pertenece a otra empresa.")
        if factura_locked is not None and factura_locked.pk != fac_cand.pk:
            raise ConciliacionPagoError("La factura indicada no coincide con la CuentaPorCobrar seleccionada.")
        factura_locked = fac_cand

    if factura_locked is None:
        raise ConciliacionPagoError(
            "Se requiere una FacturaFiscal asociada para emitir ND/NC por diferencial cambiario."
        )
    if factura_locked.estado in ("ANULADA", "BORRADOR", "PAGADA"):
        raise ConciliacionPagoError(
            f"La factura '{factura_locked.numero_factura}' no está abierta ({factura_locked.estado})."
        )

    if cxc_locked is None:
        cxc_locked = (
            CuentaPorCobrar.objects.select_for_update(of=("self",))
            .select_related("id_moneda", "cliente")
            .filter(empresa=empresa)
            .filter(
                dj_models.Q(id_factura_fiscal=factura_locked)
                | dj_models.Q(documento_json__id_factura=str(factura_locked.pk))
            )
            .first()
        )
        if cxc_locked is None:
            cxc_locked = CuentaPorCobrar.objects.create(
                cliente=factura_locked.id_cliente,
                empresa=empresa,
                monto=Decimal(str(factura_locked.monto_total)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP),
                id_moneda=factura_locked.id_moneda,
                tasa_cambio=factura_locked.tasa_cambio,
                id_factura_fiscal=factura_locked,
                fecha_emision=factura_locked.fecha_emision,
                fecha_vencimiento=factura_locked.fecha_vencimiento or factura_locked.fecha_emision,
                estado="pendiente",
                referencia_externa=factura_locked.numero_factura,
                tipo_operacion="FACTURA_VENTA",
                descripcion=f"Factura Fiscal {factura_locked.numero_factura}",
                documento_json={"id_factura": str(factura_locked.pk), "ambito": "FISCAL"},
            )

    if cxc_locked.estado == "pagada":
        raise ConciliacionPagoError("La CuentaPorCobrar de la factura ya está pagada.")

    contacto_doc = _resolver_contacto_documento(empresa, factura_locked)
    if pago_locked.id_contacto_id is not None and pago_locked.id_contacto_id != contacto_doc.pk:
        raise ConciliacionPagoError("El contacto del pago no coincide con el cliente de la factura.")
    if pago_locked.id_contacto_id is None:
        pago_locked.id_contacto = contacto_doc
        pago_locked.save(update_fields=["id_contacto", "fecha_actualizacion"])

    fecha_op = _fecha_local_pago(pago_locked)
    try:
        validar_periodo_abierto(empresa, fecha_op)
    except PeriodoCerradoError as exc:
        raise ConciliacionPagoError(str(exc)) from exc

    tasa_fac_eff = (
        _parse_decimal_positivo(tasa_factura, "tasa_factura")
        if tasa_factura is not None
        else _parse_decimal_positivo(factura_locked.tasa_cambio, "tasa_factura")
    )
    tasa_pag_eff = (
        _parse_decimal_positivo(tasa_pago, "tasa_pago")
        if tasa_pago is not None
        else _parse_decimal_positivo(pago_locked.tasa, "tasa_pago")
    )

    disp_ves = saldo_disponible_pago(pago_locked).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if disp_ves <= Decimal("0.00"):
        raise ConciliacionPagoError("El pago no tiene saldo disponible en VES.")

    if monto_ves_aplicar is not None:
        ves_candidato = _parse_decimal_positivo(monto_ves_aplicar, "monto_ves_aplicar").quantize(
            _DOS_DEC, rounding=ROUND_HALF_UP
        )
        if ves_candidato > disp_ves:
            raise ConciliacionPagoError(
                f"El monto VES a aplicar ({ves_candidato}) excede el saldo disponible del pago ({disp_ves})."
            )
    else:
        ves_candidato = disp_ves

    cxc_moneda = cxc_locked.id_moneda or factura_locked.id_moneda
    cxc_iso = (getattr(cxc_moneda, "codigo_iso", "") or "").strip().upper()
    saldo_cxc = saldo_pendiente_documento(cxc_locked, empresa_id=empresa_id).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if saldo_cxc <= Decimal("0.00"):
        raise ConciliacionPagoError("La factura no tiene saldo pendiente por cobrar.")

    if cxc_iso == "VES":
        saldo_ves_orig = saldo_cxc
        saldo_usd_pend = (saldo_ves_orig / tasa_fac_eff).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    else:
        saldo_usd_pend = saldo_cxc
        saldo_ves_orig = (saldo_usd_pend * tasa_fac_eff).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)

    ves_requerido_total = (saldo_usd_pend * tasa_pag_eff).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    if abs(ves_candidato - ves_requerido_total) <= _UMBRAL_REDONDEO_VES:
        monto_usd_liquidado = saldo_usd_pend
        ves_efectivo = ves_candidato
        es_liquidacion_total = True
    elif ves_candidato >= ves_requerido_total:
        monto_usd_liquidado = saldo_usd_pend
        ves_efectivo = ves_requerido_total
        es_liquidacion_total = True
    else:
        monto_usd_liquidado = (ves_candidato / tasa_pag_eff).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
        if monto_usd_liquidado <= Decimal("0.00"):
            raise ConciliacionPagoError("El monto en VES es insuficiente para liquidar al menos 0.01 USD.")
        ves_efectivo = ves_candidato
        es_liquidacion_total = monto_usd_liquidado >= saldo_usd_pend

    ves_historico = (
        saldo_ves_orig
        if es_liquidacion_total
        else (monto_usd_liquidado * tasa_fac_eff).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    )
    diff_ves = (ves_efectivo - ves_historico).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)

    moneda_ves = _obtener_moneda_ves(empresa)
    nd_emitida: NotaDebitoFiscal | None = None
    nc_emitida: NotaCreditoFiscal | None = None
    cxc_nd: CuentaPorCobrar | None = None
    asiento_redondeo = None
    asignaciones_creadas: list[AsignacionPago] = []
    desglose_iva: dict[str, Any] = {
        "base_total": Decimal("0.00"),
        "iva_total": Decimal("0.00"),
        "monto_total": Decimal("0.00"),
        "grupos": [],
    }

    def _crear_asignacion_directa(
        *,
        target_cxc: CuentaPorCobrar,
        monto_pago_ves: Decimal,
        monto_doc_cxc: Decimal,
        moneda_target: Any,
        desc: str,
        sincronizar_factura: bool = True,
    ) -> AsignacionPago:
        from apps.contabilidad.services import AsientoError, generar_asiento_o_fallar

        abono = AbonoCxC.objects.create(
            cuenta_por_cobrar=target_cxc,
            monto=monto_doc_cxc.quantize(_DOS_DEC, rounding=ROUND_HALF_UP),
            usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
            descripcion=desc,
            referencia_externa=pago_locked.referencia or None,
        )
        rest_despues = saldo_pendiente_documento(target_cxc, empresa_id=empresa_id)
        target_cxc.estado = "pagada" if rest_despues <= Decimal("0.00") else "parcial"
        target_cxc.save(update_fields=["estado"])
        if sincronizar_factura:
            _sincronizar_factura_desde_cxc(target_cxc)

        tasa_ap = (
            Decimal("1.00000000")
            if moneda_target.pk == pago_locked.id_moneda_id
            else (monto_doc_cxc / monto_pago_ves).quantize(_OCHO_DEC, rounding=ROUND_HALF_UP)
        )
        asig = AsignacionPago.objects.create(
            id_empresa=empresa,
            id_contacto=contacto_doc,
            id_pago=pago_locked,
            tipo_documento="CUENTA_POR_COBRAR",
            id_cxc=target_cxc,
            id_abono_cxc=abono,
            monto_asignado_pago=monto_pago_ves.quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP),
            monto_asignado_documento=monto_doc_cxc.quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP),
            id_moneda_documento=moneda_target,
            tasa_aplicada=tasa_ap,
            diferencia_cambiaria=Decimal("0.0000"),
            tipo_diferencia="",
            estado="ACTIVA",
            id_usuario_registro=usuario if getattr(usuario, "is_authenticated", False) else None,
            referencia_externa=(pago_locked.referencia or "")[:100],
        )
        if generar_asiento:
            monto_asiento = _convertir_ves_a_moneda_base_empresa(empresa, monto_pago_ves, tasa_pag_eff)
            if monto_asiento > Decimal("0.00"):
                try:
                    asiento_p, _ = generar_asiento_o_fallar(
                        "PAGO_CXC",
                        asig,
                        empresa,
                        monto=monto_asiento,
                        usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
                        ambito="FISCAL",
                    )
                except AsientoError as exc:
                    raise ConciliacionContableError(str(exc)) from exc
                if asiento_p is not None:
                    asig.id_asiento = asiento_p
                    asig.save(update_fields=["id_asiento", "fecha_actualizacion"])
        return asig

    # Caso 1: Redondeo de céntimos (|diff_ves| <= 0.05 Bs) -> NO emitir ND ni NC
    if abs(diff_ves) <= _UMBRAL_REDONDEO_VES:
        monto_doc_aplicar = (
            saldo_cxc if es_liquidacion_total else (ves_historico if cxc_iso == "VES" else monto_usd_liquidado)
        )
        asig_orig = _crear_asignacion_directa(
            target_cxc=cxc_locked,
            monto_pago_ves=ves_efectivo,
            monto_doc_cxc=monto_doc_aplicar,
            moneda_target=cxc_moneda,
            desc=f"Cobro VES Fac. {factura_locked.numero_factura} (redondeo {diff_ves} Bs)",
        )
        asignaciones_creadas.append(asig_orig)
        if abs(diff_ves) > Decimal("0.00") and generar_asiento:
            asiento_redondeo = _contabilizar_redondeo_centimos(
                empresa=empresa,
                pago=pago_locked,
                diff_ves=diff_ves,
                tasa_pago=tasa_pag_eff,
                fecha_asiento=fecha_op,
                usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
            )

    # Caso 2: Devaluación del Bs (diff_ves > 0.05) -> Emitir NotaDebitoFiscal en VES y liquidar (Factura + ND)
    elif diff_ves > _UMBRAL_REDONDEO_VES:
        desglose_iva = desglosar_diferencial_iva_proporcional(factura_locked, diff_ves)
        nro_nd = siguiente_numero(empresa, "NOTA_DEBITO")
        ctrl_nd = obtener_siguiente_numero_control_fiscal(
            empresa,
            tipo_documento="NOTA_DEBITO",
            referencia_documento=nro_nd,
            evitar_colision=factura_locked.numero_control,
        )
        nd_emitida = NotaDebitoFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=factura_locked.id_cliente,
            id_factura_origen=factura_locked,
            numero_nota_debito=nro_nd,
            numero_control=ctrl_nd,
            fecha_emision=fecha_op,
            fecha_vencimiento=fecha_op,
            base_imponible=desglose_iva["base_total"],
            monto_iva=desglose_iva["iva_total"],
            monto_total=desglose_iva["monto_total"],
            id_moneda=moneda_ves,
            tasa_cambio=tasa_pag_eff.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP),
            motivo="DIFERENCIA_CAMBIARIA",
            estado="EMITIDA",
            ambito="FISCAL",
            observaciones=(
                f"Diferencial cambiario realizado sobre Factura {factura_locked.numero_factura} "
                f"(Tasa doc: {tasa_fac_eff} -> Tasa cobro: {tasa_pag_eff} VES/USD)."
            ),
        )
        DetalleNotaDebitoFiscal.objects.bulk_create(
            [
                DetalleNotaDebitoFiscal(
                    id_nota_debito_fiscal=nd_emitida,
                    id_producto=None,
                    descripcion=(
                        f"Diferencial cambiario Fac. {factura_locked.numero_factura} " f"(IVA {g['alicuota_iva']}%)"
                    ),
                    cantidad=Decimal("1.0000"),
                    precio_unitario=g["base_imponible"],
                    alicuota_iva=g["alicuota_iva"],
                    subtotal=g["base_imponible"],
                    monto_impuesto=g["monto_iva"],
                    total_linea=g["total_grupo"],
                )
                for g in desglose_iva["grupos"]
            ]
        )
        cxc_nd = CuentaPorCobrar.objects.create(
            cliente=factura_locked.id_cliente,
            empresa=empresa,
            monto=desglose_iva["monto_total"],
            id_moneda=moneda_ves,
            tasa_cambio=tasa_pag_eff.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP),
            fecha_emision=fecha_op,
            fecha_vencimiento=fecha_op,
            estado="pendiente",
            referencia_externa=nd_emitida.numero_nota_debito,
            tipo_operacion="NOTA_DEBITO_FISCAL",
            descripcion=f"ND Diferencial Cambiario {nd_emitida.numero_nota_debito} (Fac. {factura_locked.numero_factura})",
            documento_json={
                "id_nota_debito_fiscal": str(nd_emitida.id_nota_debito_fiscal),
                "id_factura": str(factura_locked.pk),
                "motivo": "DIFERENCIA_CAMBIARIA",
                "ambito": "FISCAL",
            },
        )
        if generar_asiento:
            _contabilizar_documento_diferencial(
                empresa=empresa,
                documento=nd_emitida,
                es_nota_debito=True,
                base_ves=desglose_iva["base_total"],
                iva_ves=desglose_iva["iva_total"],
                tasa_pago=tasa_pag_eff,
                fecha_asiento=fecha_op,
                usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
            )

        monto_doc_orig = (
            saldo_cxc if es_liquidacion_total else (ves_historico if cxc_iso == "VES" else monto_usd_liquidado)
        )
        asig_fac = _crear_asignacion_directa(
            target_cxc=cxc_locked,
            monto_pago_ves=ves_historico,
            monto_doc_cxc=monto_doc_orig,
            moneda_target=cxc_moneda,
            desc=f"Cobro histórico VES Fac. {factura_locked.numero_factura}",
        )
        asig_nd = _crear_asignacion_directa(
            target_cxc=cxc_nd,
            monto_pago_ves=diff_ves,
            monto_doc_cxc=diff_ves,
            moneda_target=moneda_ves,
            desc=f"Cobro VES ND Diferencial {nd_emitida.numero_nota_debito}",
            sincronizar_factura=False,
        )
        nd_emitida.estado = "APLICADA"
        nd_emitida.save(update_fields=["estado"])
        asignaciones_creadas.extend([asig_fac, asig_nd])

    # Caso 3: Revaluación del Bs / tasa menor (diff_ves < -0.05) -> Emitir NotaCreditoFiscal en VES y rebajar CxC
    else:
        abs_nc = abs(diff_ves)
        desglose_iva = desglosar_diferencial_iva_proporcional(factura_locked, abs_nc)
        nro_nc = siguiente_numero(empresa, "NOTA_CREDITO")
        ctrl_nc = obtener_siguiente_numero_control_fiscal(
            empresa,
            tipo_documento="NOTA_CREDITO",
            referencia_documento=nro_nc,
            evitar_colision=factura_locked.numero_control,
        )
        nc_emitida = NotaCreditoFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=factura_locked.id_cliente,
            id_factura_origen=factura_locked,
            numero_nota_credito=nro_nc,
            numero_control=ctrl_nc,
            fecha_emision=fecha_op,
            fecha_vencimiento=fecha_op,
            base_imponible=desglose_iva["base_total"],
            monto_iva=desglose_iva["iva_total"],
            monto_total=desglose_iva["monto_total"],
            id_moneda=moneda_ves,
            tasa_cambio=tasa_pag_eff.quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP),
            motivo="DIFERENCIA_CAMBIARIA",
            estado="APLICADA",
            afecta_inventario_fiscal=False,
            observaciones=(
                f"Diferencial cambiario realizado sobre Factura {factura_locked.numero_factura} "
                f"(Tasa doc: {tasa_fac_eff} -> Tasa cobro: {tasa_pag_eff} VES/USD)."
            ),
        )
        DetalleNotaCreditoFiscal.objects.bulk_create(
            [
                DetalleNotaCreditoFiscal(
                    id_nota_credito_fiscal=nc_emitida,
                    id_producto=None,
                    descripcion=(
                        f"Diferencial cambiario Fac. {factura_locked.numero_factura} " f"(IVA {g['alicuota_iva']}%)"
                    ),
                    alicuota_iva=g["alicuota_iva"],
                    cantidad=Decimal("1.0000"),
                    precio_unitario=g["base_imponible"],
                    subtotal=g["base_imponible"],
                    monto_impuesto=g["monto_iva"],
                    total_linea=g["total_grupo"],
                )
                for g in desglose_iva["grupos"]
            ]
        )
        if generar_asiento:
            _contabilizar_documento_diferencial(
                empresa=empresa,
                documento=nc_emitida,
                es_nota_debito=False,
                base_ves=desglose_iva["base_total"],
                iva_ves=desglose_iva["iva_total"],
                tasa_pago=tasa_pag_eff,
                fecha_asiento=fecha_op,
                usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
            )

        if cxc_iso == "VES":
            rebaja_cxc = abs_nc
            pago_doc_cxc = ves_efectivo
        else:
            monto_total_objetivo = saldo_cxc if es_liquidacion_total else monto_usd_liquidado
            rebaja_cxc = min(
                monto_total_objetivo - Decimal("0.01"),
                (abs_nc / tasa_fac_eff).quantize(_DOS_DEC, rounding=ROUND_HALF_UP),
            )
            pago_doc_cxc = (monto_total_objetivo - rebaja_cxc).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)

        if rebaja_cxc > Decimal("0.00"):
            AbonoCxC.objects.create(
                cuenta_por_cobrar=cxc_locked,
                monto=rebaja_cxc,
                usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
                referencia_externa=nc_emitida.numero_nota_credito,
                descripcion=f"NC Diferencial Cambiario {nc_emitida.numero_nota_credito}",
            )

        asig_fac = _crear_asignacion_directa(
            target_cxc=cxc_locked,
            monto_pago_ves=ves_efectivo,
            monto_doc_cxc=pago_doc_cxc,
            moneda_target=cxc_moneda,
            desc=f"Cobro VES Fac. {factura_locked.numero_factura} (con NC {nc_emitida.numero_nota_credito})",
        )
        asignaciones_creadas.append(asig_fac)

    cxc_locked.refresh_from_db()
    factura_locked.refresh_from_db()

    return {
        "pago": pago_locked,
        "factura": factura_locked,
        "cuenta_por_cobrar": cxc_locked,
        "monto_usd_liquidado": monto_usd_liquidado,
        "ves_historico": ves_historico,
        "ves_pagado": ves_efectivo,
        "diferencial_ves": diff_ves,
        "desglose_iva": desglose_iva,
        "nota_debito_fiscal": nd_emitida,
        "cuenta_por_cobrar_nd": cxc_nd,
        "nota_credito_fiscal": nc_emitida,
        "asiento_redondeo": asiento_redondeo,
        "asignaciones": asignaciones_creadas,
    }


def _resolver_cuenta_caja_banco_recepcion(empresa: Any, documento: Any) -> Any:
    """Resuelve la cuenta contable receptora de Caja/Banco (jamás 1.1.03 CxC) para IGTF cobrado."""
    from apps.contabilidad.models import MapeoContable, PlanCuentas

    for rel_attr in ("id_cuenta_bancaria", "id_caja_virtual", "banco_destino"):
        medio = getattr(documento, rel_attr, None)
        if medio is None:
            continue
        for cta_attr in ("id_cuenta_contable", "cuenta_contable"):
            cta_cand = getattr(medio, cta_attr, None)
            if (
                cta_cand is not None
                and getattr(cta_cand, "id_empresa_id", None) == empresa.pk
                and getattr(cta_cand, "activo", False)
                and getattr(cta_cand, "es_imputable", False)
            ):
                return cta_cand

    mapeo_pago = (
        MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="PAGO_CXC", activo=True)
        .select_related("cuenta_debe")
        .first()
    )
    if (
        mapeo_pago is not None
        and mapeo_pago.cuenta_debe is not None
        and mapeo_pago.cuenta_debe.activo
        and mapeo_pago.cuenta_debe.es_imputable
    ):
        return mapeo_pago.cuenta_debe

    return PlanCuentas.objects.filter(
        id_empresa=empresa, codigo_cuenta__in=["1.1.02", "1.1.01"], activo=True, es_imputable=True
    ).first()


def _contabilizar_igtf_percibido(
    *,
    empresa: Any,
    documento: Any,
    monto_base_empresa: Decimal,
    es_cargo_diferido_cxc: bool,
    fecha_asiento: date,
    usuario: Any = None,
) -> Any:
    """Contabiliza el IGTF 3% percibido:
    - ``es_cargo_diferido_cxc=True`` (``CARGO_DIFERIDO_VES``): Debe ``1.1.03 CxC`` vs Haber ``2.1.09 IGTF``.
    - ``es_cargo_diferido_cxc=False`` (``MISMO_METODO`` / ``METODO_ALTERNO_VES``): Debe ``Caja/Banco`` vs Haber ``2.1.09 IGTF``.
    """
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import contabilidad_habilitada, crear_asiento_compuesto, generar_asiento_o_fallar

    if monto_base_empresa <= Decimal("0.00"):
        return None

    if (
        es_cargo_diferido_cxc
        and MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="FACTURA_VENTA_IGTF", activo=True).exists()
    ):
        asiento, _ = generar_asiento_o_fallar(
            "FACTURA_VENTA_IGTF",
            documento,
            empresa,
            monto=monto_base_empresa,
            usuario=usuario,
            ambito="FISCAL",
        )
        return asiento

    if es_cargo_diferido_cxc:
        cta_debe = PlanCuentas.objects.filter(
            id_empresa=empresa, codigo_cuenta__in=["1.1.03", "1.1.02"], activo=True, es_imputable=True
        ).first()
    else:
        cta_debe = _resolver_cuenta_caja_banco_recepcion(empresa, documento)

    mapeo_igtf = (
        MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="FACTURA_VENTA_IGTF", activo=True)
        .select_related("cuenta_haber")
        .first()
    )
    cta_igtf: PlanCuentas | None = None
    if (
        mapeo_igtf is not None
        and mapeo_igtf.cuenta_haber is not None
        and mapeo_igtf.cuenta_haber.activo
        and mapeo_igtf.cuenta_haber.es_imputable
    ):
        cta_igtf = mapeo_igtf.cuenta_haber
    else:
        cta_igtf = PlanCuentas.objects.filter(
            id_empresa=empresa,
            codigo_cuenta__in=["2.1.09", "2.1.08", "2.1.07", "2.1.05"],
            activo=True,
            es_imputable=True,
        ).first()

    if cta_debe is not None and cta_igtf is not None and cta_debe.pk != cta_igtf.pk:
        return crear_asiento_compuesto(
            empresa=empresa,
            descripcion=f"IGTF 3% Percibido ({'Cargo Diferido VES' if es_cargo_diferido_cxc else 'Cobro'}) {documento}",
            lineas=[
                {
                    "cuenta": cta_debe,
                    "debe": monto_base_empresa,
                    "haber": Decimal("0.00"),
                    "descripcion_detalle": f"{'CxC IGTF fijo en VES' if es_cargo_diferido_cxc else 'Recaudación IGTF 3% en Caja/Banco'} {documento}",
                },
                {
                    "cuenta": cta_igtf,
                    "debe": Decimal("0.00"),
                    "haber": monto_base_empresa,
                    "descripcion_detalle": f"IGTF 3% percibido por enterar SENIAT {documento}",
                },
            ],
            fecha_asiento=fecha_asiento,
            documento=documento,
            tipo="FACTURA_VENTA_IGTF",
            usuario=usuario,
            ambito="FISCAL",
            aprobar=True,
        )

    if not contabilidad_habilitada(empresa):
        return None
    return None


def _registrar_efectos_pago_seguro(pago: Any, *, monto_base_fallback: Decimal) -> None:
    """Ejecuta ``registrar_efectos_pago`` con respaldo seguro cuando solo existe par directo USD->VES o sin usuario."""
    from apps.finanzas.services import TasaCambioError, registrar_efectos_pago

    from .models import TransaccionFinanciera

    if getattr(pago, "id_usuario_registro_id", None) is None:
        return
    try:
        registrar_efectos_pago(pago)
    except TasaCambioError:
        moneda_base = pago.id_empresa.id_moneda_base or pago.id_moneda
        transaccion = TransaccionFinanciera.objects.create(
            id_empresa=pago.id_empresa,
            fecha_hora_transaccion=pago.fecha_pago,
            tipo_transaccion=pago.tipo_operacion,
            monto_transaccion=pago.monto,
            id_moneda_transaccion=pago.id_moneda,
            id_moneda_base=moneda_base,
            monto_base_empresa=monto_base_fallback,
            id_metodo_pago=pago.id_metodo_pago,
            referencia_pago=pago.referencia,
            descripcion=f"Pago {pago.tipo_operacion.lower()} - {pago.get_tipo_documento_display()}",
            tipo_documento_asociado=pago.tipo_documento,
            nro_documento_asociado=str(pago.id_documento or pago.id_pago),
            id_caja=pago.id_caja_virtual,
            id_cuenta_bancaria=pago.id_cuenta_bancaria,
            id_usuario_registro=pago.id_usuario_registro,
        )
        pago.id_transaccion_financiera = transaccion
        pago.save(update_fields=["id_transaccion_financiera"])


@transaction.atomic
def registrar_cobro_con_modo_igtf(
    *,
    empresa: Any,
    contacto: Any,
    monto_principal_divisa: Decimal,
    moneda_divisa: Any,
    metodo_pago_divisa: Any,
    modo_igtf: str = "MISMO_METODO",
    tasa_bcv: Decimal | None = None,
    alicuota_igtf: Decimal | None = None,
    fecha_pago: datetime | None = None,
    fecha_valor_banco: date | None = None,
    referencia: str = "",
    referencia_secundaria: str = "",
    cuenta_bancaria_divisa: Any = None,
    caja_virtual_divisa: Any = None,
    caja_fisica: Any = None,
    metodo_pago_ves: Any = None,
    cuenta_bancaria_ves: Any = None,
    caja_virtual_ves: Any = None,
    referencia_ves: str = "",
    fecha_valor_banco_ves: date | None = None,
    cuenta_por_cobrar: Any = None,
    factura_venta: Any = None,
    cliente: Any = None,
    generar_asiento: bool = True,
    usuario: Any = None,
) -> dict[str, Any]:
    """Registra un cobro en divisa extranjera aplicando uno de los 3 modos operativos de IGTF (3%)."""
    from apps.cuentas_por_cobrar.models import CuentaPorCobrar
    from apps.finanzas.services_trimonetario import obtener_tasa_por_tipo
    from apps.fiscal.models import ConfiguracionFiscalEmpresa

    from .models import Pago

    if getattr(contacto, "id_empresa_id", None) != empresa.pk:
        raise ConciliacionTenantError("El contacto no pertenece a la empresa activa.")

    iso_div = (getattr(moneda_divisa, "codigo_iso", "") or "").strip().upper()
    if iso_div == "VES":
        raise ConciliacionPagoError(
            "El cobro sujeto a IGTF 3% debe originarse en divisa o criptoactivo distinto a VES."
        )

    modo = str(modo_igtf or "MISMO_METODO").strip().upper()
    if modo not in ("MISMO_METODO", "METODO_ALTERNO_VES", "CARGO_DIFERIDO_VES"):
        raise ConciliacionPagoError(f"modo_igtf inválido '{modo_igtf}'.")

    principal = _parse_decimal_positivo(monto_principal_divisa, "monto_principal_divisa").quantize(
        _DOS_DEC, rounding=ROUND_HALF_UP
    )

    if alicuota_igtf is not None:
        tasa_igtf_frac = Decimal(str(alicuota_igtf))
        if tasa_igtf_frac >= Decimal("1"):
            tasa_igtf_frac = tasa_igtf_frac / _CIEN
    else:
        cfg = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
        tasa_igtf_frac = Decimal(str(cfg.tasa_igtf)) if cfg and cfg.aplica_igtf else Decimal("0.03")

    fecha_dt = fecha_pago or timezone.now()
    fecha_contable = timezone.localdate(fecha_dt) if timezone.is_aware(fecha_dt) else fecha_dt.date()
    fecha_tasa_ref = fecha_valor_banco or fecha_contable

    if tasa_bcv is not None:
        tasa_bcv_eff = _parse_decimal_positivo(tasa_bcv, "tasa_bcv")
    else:
        tc_obj = obtener_tasa_por_tipo(
            moneda_divisa,
            "VES",
            empresa=empresa,
            fecha=fecha_tasa_ref,
            solo_oficial_fiscal=True,
        )
        tasa_bcv_eff = Decimal(str(tc_obj.valor_tasa))

    monto_igtf_divisa = (principal * tasa_igtf_frac).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    monto_igtf_ves = (principal * tasa_igtf_frac * tasa_bcv_eff).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)

    monto_pago_principal = (principal + monto_igtf_divisa) if modo == "MISMO_METODO" else principal
    tipo_doc_pago = (
        "CXC" if cuenta_por_cobrar is not None else ("FACTURA" if factura_venta is not None else "ANTICIPO")
    )
    id_doc_pago = factura_venta.pk if factura_venta is not None else None
    usuario_obj = usuario if getattr(usuario, "is_authenticated", False) else None

    pago_principal = Pago.objects.create(
        id_empresa=empresa,
        id_contacto=contacto,
        tipo_operacion="INGRESO",
        tipo_documento=tipo_doc_pago,
        id_documento=id_doc_pago,
        id_factura=factura_venta,
        fecha_pago=fecha_dt,
        fecha_valor_banco=fecha_valor_banco,
        monto=monto_pago_principal,
        monto_igtf=monto_igtf_divisa if modo == "MISMO_METODO" else Decimal("0.0000"),
        id_moneda=moneda_divisa,
        tasa=tasa_bcv_eff.quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP),
        modo_igtf=modo,
        id_metodo_pago=metodo_pago_divisa,
        referencia=(referencia or None),
        referencia_secundaria=str(referencia_secundaria or "")[:120],
        observaciones=f"Cobro en {iso_div} (Modo IGTF: {modo})",
        id_cuenta_bancaria=cuenta_bancaria_divisa,
        id_caja_virtual=caja_virtual_divisa,
        id_caja_fisica=caja_fisica,
        id_usuario_registro=usuario_obj,
    )
    monto_principal_mb = (
        monto_pago_principal
        if getattr(empresa.id_moneda_base, "pk", None) == moneda_divisa.pk
        else (monto_pago_principal * tasa_bcv_eff).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
    )
    _registrar_efectos_pago_seguro(pago_principal, monto_base_fallback=monto_principal_mb)

    asignaciones: list[Any] = []
    if cuenta_por_cobrar is not None or factura_venta is not None:
        if cuenta_por_cobrar is not None:
            tipo_target = "CUENTA_POR_COBRAR"
            pk_target = str(cuenta_por_cobrar.pk)
            saldo_target = saldo_pendiente_documento(cuenta_por_cobrar, empresa_id=empresa.pk)
        else:
            tipo_target = "FACTURA_VENTA"
            pk_target = str(factura_venta.pk)
            saldo_target = saldo_pendiente_documento(factura_venta, empresa_id=empresa.pk)

        monto_aplicar_doc = min(principal, saldo_target)
        if monto_aplicar_doc > Decimal("0"):
            asignaciones = aplicar_pago_a_documentos(
                pago_principal,
                [
                    {
                        "tipo_documento": tipo_target,
                        "id_documento": pk_target,
                        "monto_asignado_pago": monto_aplicar_doc,
                    }
                ],
                usuario=usuario_obj,
                generar_asiento=generar_asiento,
                descripcion=f"Cobro principal {iso_div} ({modo})",
            )

    pago_igtf_ves = None
    cxc_cargo_igtf = None
    asiento_igtf = None
    monto_igtf_mb = _convertir_ves_a_moneda_base_empresa(empresa, monto_igtf_ves, tasa_bcv_eff)

    if modo == "MISMO_METODO":
        if generar_asiento and monto_igtf_divisa > Decimal("0"):
            asiento_igtf = _contabilizar_igtf_percibido(
                empresa=empresa,
                documento=pago_principal,
                monto_base_empresa=monto_igtf_mb,
                es_cargo_diferido_cxc=False,
                fecha_asiento=fecha_contable,
                usuario=usuario_obj,
            )

    elif modo == "METODO_ALTERNO_VES":
        if metodo_pago_ves is None:
            raise ConciliacionPagoError("Para modo_igtf='METODO_ALTERNO_VES' debe especificar 'metodo_pago_ves'.")
        moneda_ves = _obtener_moneda_ves(empresa)
        pago_igtf_ves = Pago.objects.create(
            id_empresa=empresa,
            id_contacto=contacto,
            tipo_operacion="INGRESO",
            tipo_documento="IMPUESTO",
            fecha_pago=fecha_dt,
            fecha_valor_banco=fecha_valor_banco_ves or fecha_valor_banco,
            monto=monto_igtf_ves,
            monto_igtf=monto_igtf_ves,
            id_moneda=moneda_ves,
            tasa=Decimal("1.0000"),
            modo_igtf="METODO_ALTERNO_VES",
            id_metodo_pago=metodo_pago_ves,
            referencia=(referencia_ves or f"IGTF-{referencia}" if referencia else "IGTF-VES")[:100],
            referencia_secundaria=f"PRINCIPAL:{pago_principal.id_pago}",
            observaciones=f"Pago separado en VES de IGTF 3% sobre pago {pago_principal.id_pago}",
            id_cuenta_bancaria=cuenta_bancaria_ves,
            id_caja_virtual=caja_virtual_ves,
            id_caja_fisica=caja_fisica if (cuenta_bancaria_ves is None and caja_virtual_ves is None) else None,
            id_usuario_registro=usuario_obj,
        )
        _registrar_efectos_pago_seguro(pago_igtf_ves, monto_base_fallback=monto_igtf_mb)
        if not pago_principal.referencia_secundaria:
            pago_principal.referencia_secundaria = f"IGTF_VES:{pago_igtf_ves.id_pago}"
            pago_principal.save(update_fields=["referencia_secundaria", "fecha_actualizacion"])
        if generar_asiento and monto_igtf_ves > Decimal("0"):
            asiento_igtf = _contabilizar_igtf_percibido(
                empresa=empresa,
                documento=pago_igtf_ves,
                monto_base_empresa=monto_igtf_mb,
                es_cargo_diferido_cxc=False,
                fecha_asiento=fecha_contable,
                usuario=usuario_obj,
            )

    elif modo == "CARGO_DIFERIDO_VES":
        moneda_ves = _obtener_moneda_ves(empresa)
        cli_obj = (
            cliente
            or (getattr(cuenta_por_cobrar, "cliente", None) if cuenta_por_cobrar is not None else None)
            or (getattr(factura_venta, "id_cliente", None) if factura_venta is not None else None)
            or getattr(contacto, "cliente", None)
        )
        dias_cred = int(getattr(cli_obj, "dias_credito", None) or getattr(contacto, "dias_credito", 0) or 0)
        cxc_kwargs: dict[str, Any] = {
            "empresa": empresa,
            "monto": monto_igtf_ves,
            "id_moneda": moneda_ves,
            "tasa_cambio": Decimal("1.000000"),
            "es_cargo_igtf": True,
            "id_factura_fiscal": factura_venta
            or (getattr(cuenta_por_cobrar, "id_factura_fiscal", None) if cuenta_por_cobrar is not None else None),
            "fecha_emision": fecha_contable,
            "fecha_vencimiento": fecha_contable + timedelta(days=dias_cred),
            "estado": "pendiente",
            "referencia_externa": f"IGTF-{pago_principal.referencia or str(pago_principal.id_pago)[:8]}"[:100],
            "tipo_operacion": "CARGO_IGTF_VES",
            "descripcion": (
                f"Cargo IGTF 3% fijo en VES (no indexado) sobre cobro de {principal} {iso_div} "
                f"a tasa BCV {tasa_bcv_eff:.4f}"
            ),
            "documento_json": {
                "es_cargo_igtf": True,
                "no_indexable_usd": True,
                "id_pago_origen": str(pago_principal.id_pago),
                "moneda_cobro_origen": iso_div,
                "monto_principal_divisa": str(principal),
                "tasa_bcv_fijada": str(tasa_bcv_eff),
                "ambito": "FISCAL",
            },
        }
        if cli_obj is not None:
            cxc_kwargs["cliente"] = cli_obj
        else:
            cxc_kwargs["cliente_externo_id"] = f"contacto:{contacto.pk}"
            cxc_kwargs["cliente_externo_nombre"] = getattr(contacto, "nombre_completo", None) or contacto.nombre

        cxc_cargo_igtf = CuentaPorCobrar.objects.create(**cxc_kwargs)
        if not pago_principal.referencia_secundaria:
            pago_principal.referencia_secundaria = f"CXC_IGTF_VES:{cxc_cargo_igtf.pk}"
            pago_principal.save(update_fields=["referencia_secundaria", "fecha_actualizacion"])
        if generar_asiento and monto_igtf_ves > Decimal("0"):
            asiento_igtf = _contabilizar_igtf_percibido(
                empresa=empresa,
                documento=pago_principal,
                monto_base_empresa=monto_igtf_mb,
                es_cargo_diferido_cxc=True,
                fecha_asiento=fecha_contable,
                usuario=usuario_obj,
            )

    return {
        "modo_igtf": modo,
        "pago_principal": pago_principal,
        "pago_igtf_ves": pago_igtf_ves,
        "cxc_cargo_igtf": cxc_cargo_igtf,
        "monto_principal_divisa": principal,
        "monto_igtf_divisa": monto_igtf_divisa,
        "monto_igtf_ves": monto_igtf_ves,
        "tasa_bcv_aplicada": tasa_bcv_eff,
        "asignaciones": asignaciones,
        "asiento_igtf": asiento_igtf,
    }
