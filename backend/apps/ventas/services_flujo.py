"""
Servicios atómicos de flujo comercial (Plan 10 · PR-10.2):
  - convertir_cotizacion_a_pedido
  - procesar_devolucion_venta
  - generar_nota_credito_desde_devolucion
  - aplicar_nota_credito_venta
  - aplicar_nota_credito_fiscal

Cumple R-CODE-1 (aislamiento por empresa), R-CODE-4 (Decimal), R-CODE-8
(VentaError) y R-CODE-11 (generar_asiento_o_fallar en la misma transacción).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import models, transaction
from django.utils import timezone

from apps.ventas.services import VentaError


def _aplicar_abono_cxc_por_nota_credito(
    factura, empresa, nc, monto_credito: Decimal, usuario: Any = None
) -> dict[str, Any]:
    """
    Registra crédito sobre la CuentaPorCobrar vinculada a la factura origen y,
    si la factura ya estaba cobrada (total o parcialmente), genera un Pago
    ANTICIPO (saldo a favor del cliente) por el excedente cobrado.
    """
    if factura is None or monto_credito <= Decimal("0"):
        return {"abono": None, "pago_anticipo": None}

    from apps.cuentas_por_cobrar.models import AbonoCxC, CuentaPorCobrar
    from apps.finanzas.models import AsignacionPago, MetodoPago, Pago

    cxc = (
        CuentaPorCobrar.objects.select_for_update(of=("self",))
        .filter(empresa=empresa)
        .filter(models.Q(id_factura_fiscal=factura) | models.Q(documento_json__id_factura=str(factura.id_factura)))
        .first()
    )
    if cxc is None and getattr(factura, "id_nota_venta_origen_id", None):
        cxc = (
            CuentaPorCobrar.objects.select_for_update(of=("self",))
            .filter(
                empresa=empresa,
                documento_json__id_nota_venta=str(factura.id_nota_venta_origen_id),
            )
            .first()
        )

    usuario_obj = usuario if getattr(usuario, "is_authenticated", False) else None
    abono_obj = None
    aplicado_cxc = Decimal("0.00")
    abonado_previo = Decimal("0.00")

    if cxc is not None:
        abonado_previo = Decimal(str(cxc.abonos.aggregate(total=models.Sum("monto"))["total"] or Decimal("0")))
        saldo_restante = max(Decimal(str(cxc.monto)) - abonado_previo, Decimal("0.00"))
        if cxc.estado != "pagada" and saldo_restante > Decimal("0"):
            aplicar = min(Decimal(str(monto_credito)), saldo_restante).quantize(Decimal("0.01"))
            if aplicar > Decimal("0"):
                abono_obj = AbonoCxC.objects.create(
                    cuenta_por_cobrar=cxc,
                    monto=aplicar,
                    usuario=usuario_obj,
                    referencia_externa=nc.numero_nota_credito,
                    descripcion=f"Aplicación automática de Nota de Crédito {nc.numero_nota_credito}",
                )
                aplicado_cxc = aplicar
                nuevo_abonado = abonado_previo + aplicar
                cxc.estado = "pagada" if nuevo_abonado >= Decimal(str(cxc.monto)) else "parcial"
                cxc.save(update_fields=["estado"])
        elif saldo_restante <= Decimal("0") and cxc.estado != "pagada":
            cxc.estado = "pagada"
            cxc.save(update_fields=["estado"])

    excedente = (Decimal(str(monto_credito)) - aplicado_cxc).quantize(Decimal("0.01"))
    pago_anticipo = None
    if excedente > Decimal("0"):
        asig_fac = AsignacionPago.objects.filter(
            id_empresa=empresa,
            id_factura_venta=factura,
            estado="ACTIVA",
            activo=True,
        ).aggregate(t=models.Sum("monto_asignado_documento"))["t"] or Decimal("0")
        cobrado_total = max(
            abonado_previo,
            Decimal(str(asig_fac)),
            Decimal(str(factura.monto_total)) if factura.estado == "PAGADA" else Decimal("0"),
        )
        if cobrado_total > Decimal("0"):
            monto_favor = min(excedente, cobrado_total).quantize(Decimal("0.01"))
            if monto_favor > Decimal("0"):
                metodo = (
                    MetodoPago.objects.filter(
                        models.Q(empresa=empresa) | models.Q(es_generico=True) | models.Q(es_publico=True),
                        activo=True,
                    )
                    .order_by(models.F("empresa_id").desc(nulls_last=True), "id_metodo_pago")
                    .first()
                )
                moneda_nc = (
                    getattr(nc, "id_moneda", None)
                    or getattr(factura, "id_moneda", None)
                    or getattr(empresa, "id_moneda_base", None)
                )
                if metodo is not None and moneda_nc is not None:
                    pago_anticipo = Pago.objects.create(
                        id_empresa=empresa,
                        tipo_operacion="INGRESO",
                        tipo_documento="ANTICIPO",
                        id_documento=nc.pk,
                        id_contacto=getattr(nc.id_cliente, "contacto", None),
                        fecha_pago=timezone.now(),
                        monto=monto_favor,
                        id_moneda=moneda_nc,
                        tasa=Decimal(str(getattr(nc, "tasa_cambio", None) or "1.0000")),
                        id_metodo_pago=metodo,
                        referencia=f"FAVOR-{nc.numero_nota_credito}"[:100],
                        observaciones=f"Saldo a favor generado por NC {nc.numero_nota_credito} sobre factura {factura.numero_factura}",
                        id_usuario_registro=usuario_obj,
                    )

    return {"abono": abono_obj, "pago_anticipo": pago_anticipo}


@transaction.atomic
def convertir_cotizacion_a_pedido(cotizacion, *, usuario: Any = None, observaciones: str | None = None):
    """Convierte una Cotizacion vigente en Pedido copiando sus líneas."""
    from apps.fiscal.services import siguiente_numero
    from apps.ventas.models import Cotizacion, DetallePedido, Pedido

    cot = Cotizacion.objects.select_for_update().get(pk=cotizacion.pk)
    if cot.convertido_a_pedido and cot.id_pedido_resultante_id:
        raise VentaError("Esta cotización ya fue convertida a pedido.")
    if cot.estado in ("ANULADA", "RECHAZADA", "VENCIDA"):
        raise VentaError(f"No se puede convertir una cotización en estado {cot.estado}.")

    detalles_cot = list(cot.detalles.select_related("id_producto"))
    if not detalles_cot:
        raise VentaError("La cotización no tiene líneas de detalle para convertir.")

    doc_json: dict[str, Any] = {"id_cotizacion": str(cot.id_cotizacion)}
    if usuario is not None and getattr(usuario, "is_authenticated", False):
        doc_json["id_usuario"] = str(usuario.pk)

    pedido = Pedido.objects.create(
        id_empresa=cot.id_empresa,
        id_cliente=cot.id_cliente,
        id_cotizacion_origen=cot,
        numero_pedido=siguiente_numero(cot.id_empresa, "PEDIDO"),
        fecha_pedido=timezone.localdate(),
        estado="PENDIENTE",
        descuento_global_porcentaje=getattr(cot, "descuento_global_porcentaje", Decimal("0.00")) or Decimal("0.00"),
        descuento_global_monto=getattr(cot, "descuento_global_monto", Decimal("0.0000")) or Decimal("0.0000"),
        observaciones=observaciones if observaciones is not None else cot.observaciones,
        documento_json=doc_json,
    )
    DetallePedido.objects.bulk_create(
        [
            DetallePedido(
                id_pedido=pedido,
                id_producto=d.id_producto,
                cantidad=d.cantidad,
                precio_unitario=d.precio_unitario,
                descuento_porcentaje=getattr(d, "descuento_porcentaje", Decimal("0.00")) or Decimal("0.00"),
                descuento_monto=getattr(d, "descuento_monto", Decimal("0.0000")) or Decimal("0.0000"),
                subtotal=d.subtotal,
                observaciones=d.observaciones,
            )
            for d in detalles_cot
        ]
    )

    cot.convertido_a_pedido = True
    cot.id_pedido_resultante = pedido
    cot.estado = "ACEPTADA"
    cot.save(update_fields=["convertido_a_pedido", "id_pedido_resultante", "estado"])
    return pedido


@transaction.atomic
def procesar_devolucion_venta(devolucion, *, almacen=None, usuario: Any = None) -> dict[str, Any]:
    """
    Procesa una DevolucionVenta: valida que el acumulado devuelto no exceda lo
    facturado/entregado, reingresa stock al costo original de capa/lote consumida,
    revierte COSTO_VENTA, genera un único asiento neto y revierte comisión.
    """
    from apps.almacenes.models import Almacen
    from apps.inventario.services import MovimientoInvalidoError, StockInsuficienteError, registrar_movimiento
    from apps.ventas.models import DetalleDevolucionVenta, DevolucionVenta
    from apps.ventas.services import (
        _resolver_costo_original_devolucion,
        _revertir_comision_proporcional,
        _revertir_costo_venta_devolucion,
    )

    dev = DevolucionVenta.objects.select_for_update().get(pk=devolucion.pk)
    if dev.estado not in ("PENDIENTE", "APROBADA"):
        raise VentaError(f"Solo se procesan devoluciones PENDIENTE o APROBADA. Estado actual: {dev.estado}")

    detalles = list(dev.detalles.select_related("id_producto", "id_variante"))
    if not detalles:
        raise VentaError("La devolución no tiene líneas de detalle para procesar.")

    empresa = dev.id_empresa
    almacen_destino = almacen
    if almacen_destino is None:
        almacen_destino = Almacen.objects.filter(id_empresa=empresa, activo=True).order_by("fecha_creacion").first()
    elif getattr(almacen_destino, "id_empresa_id", None) != empresa.pk:
        raise VentaError("El almacén seleccionado no pertenece a esta empresa.")

    nota_origen = getattr(dev, "id_nota_venta_origen", None)
    factura_origen = getattr(dev, "id_factura_origen", None)
    if nota_origen is not None:
        ambito = getattr(nota_origen, "ambito", "GERENCIAL")
    elif factura_origen is not None:
        ambito = "FISCAL"
    else:
        ambito = "GERENCIAL"

    # Validar cupo acumulado por producto contra factura o nota de venta origen
    if nota_origen is not None or factura_origen is not None:
        vendido_por_prod: dict[Any, Decimal] = {}
        if factura_origen is not None and factura_origen.detalles.exists():
            for df in factura_origen.detalles.all():
                vendido_por_prod[df.id_producto_id] = vendido_por_prod.get(df.id_producto_id, Decimal("0")) + Decimal(
                    str(df.cantidad)
                )
            filtro_prev = models.Q(id_devolucion__id_factura_origen=factura_origen)
        elif nota_origen is not None:
            for dn in nota_origen.detalles.all():
                qty_vendida = (
                    Decimal(str(dn.cantidad_entregada))
                    if getattr(nota_origen, "estado", None) == "PARCIALMENTE_ENTREGADA"
                    else Decimal(str(dn.cantidad))
                )
                vendido_por_prod[dn.id_producto_id] = (
                    vendido_por_prod.get(dn.id_producto_id, Decimal("0")) + qty_vendida
                )
            filtro_prev = models.Q(id_devolucion__id_nota_venta_origen=nota_origen)
        else:
            filtro_prev = models.Q(pk=None)

        if vendido_por_prod:
            prev_rows = (
                DetalleDevolucionVenta.objects.filter(
                    id_devolucion__id_empresa=empresa,
                    id_devolucion__estado__in=("PENDIENTE", "APROBADA", "PROCESADA"),
                )
                .filter(filtro_prev)
                .exclude(id_devolucion=dev)
                .values("id_producto")
                .annotate(total=models.Sum("cantidad_devuelta"))
            )
            prev_map = {r["id_producto"]: Decimal(str(r["total"] or 0)) for r in prev_rows}
            sol_map: dict[Any, Decimal] = {}
            for d in detalles:
                sol_map[d.id_producto_id] = sol_map.get(d.id_producto_id, Decimal("0")) + Decimal(
                    str(d.cantidad_devuelta)
                )
            for pid, qty_new in sol_map.items():
                max_vend = vendido_por_prod.get(pid, Decimal("0"))
                ya_dev = prev_map.get(pid, Decimal("0"))
                if ya_dev + qty_new > max_vend:
                    raise VentaError(
                        f"Cantidad devuelta ({ya_dev + qty_new}) excede lo vendido/entregado ({max_vend})."
                    )

    requiere_reingreso = any(
        d.accion_inventario == "REINTEGRAR" and getattr(d.id_producto, "tipo_producto", None) != "SERVICIO"
        for d in detalles
    )
    if requiere_reingreso and almacen_destino is None:
        raise VentaError("Configure al menos un almacén activo para reingresar el inventario devuelto.")

    movimientos = []
    costo_total_reingreso = Decimal("0.00")
    for det in detalles:
        if det.accion_inventario != "REINTEGRAR":
            continue
        if getattr(det.id_producto, "tipo_producto", None) == "SERVICIO":
            continue
        costo_orig = _resolver_costo_original_devolucion(
            empresa,
            det.id_producto,
            almacen_destino,
            nota_venta=nota_origen,
            factura=factura_origen,
        )
        try:
            mov = registrar_movimiento(
                empresa=empresa,
                fecha_hora_movimiento=timezone.now(),
                tipo_movimiento="ENTRADA",
                producto=det.id_producto,
                variante=det.id_variante,
                cantidad=det.cantidad_devuelta,
                almacen_destino=almacen_destino,
                costo_unitario=costo_orig,
                documento_origen_id=dev.id_devolucion,
                nombre_modelo_origen="DevolucionVenta",
                usuario=usuario,
                observaciones=f"Devolución {dev.numero_devolucion}",
                ambito=ambito,
            )
            movimientos.append(mov)
            if costo_orig is not None and costo_orig > Decimal("0"):
                costo_total_reingreso += (costo_orig * Decimal(str(det.cantidad_devuelta))).quantize(Decimal("0.01"))
        except (StockInsuficienteError, MovimientoInvalidoError) as exc:
            raise VentaError(str(exc)) from exc

    total_detalles = sum((Decimal(str(d.subtotal)) for d in detalles), Decimal("0"))
    if Decimal(str(dev.monto_total)) <= Decimal("0") and total_detalles > Decimal("0"):
        dev.monto_total = total_detalles

    dev.estado = "PROCESADA"
    dev.save(update_fields=["estado", "monto_total"])

    _revertir_costo_venta_devolucion(
        empresa,
        dev,
        monto_costo=costo_total_reingreso,
        usuario=usuario,
        ambito=ambito,
    )

    from apps.contabilidad.services import AsientoError, convertir_a_moneda_base_empresa

    moneda_dev = dev.id_moneda or getattr(factura_origen, "id_moneda", None)
    tasa_dev = getattr(factura_origen, "tasa_cambio", None)
    try:
        monto_dev_mb = convertir_a_moneda_base_empresa(
            Decimal(str(dev.monto_total)),
            moneda_dev,
            empresa,
            tasa_documento=tasa_dev,
            fecha=dev.fecha_devolucion,
        )
    except AsientoError as exc:
        raise VentaError(f"Error convirtiendo devolución de venta a moneda base: {exc}") from exc

    asiento, _ = _contabilizar_o_venta_error(
        "DEVOLUCION_VENTA",
        dev,
        empresa,
        monto=monto_dev_mb,
        usuario=usuario,
        ambito=ambito,
    )
    if nota_origen is None and factura_origen is not None:
        nota_origen = getattr(factura_origen, "id_nota_venta_origen", None)
    _revertir_comision_proporcional(nota_origen, Decimal(str(dev.monto_total)), referencia=dev.numero_devolucion)
    return {"devolucion": dev, "movimientos": movimientos, "asiento": asiento}


def _contabilizar_o_venta_error(tipo_operacion: str, documento, empresa, *, monto, usuario, ambito: str):
    """Ejecuta generar_asiento_o_fallar traduciendo AsientoError a VentaError (R-CODE-8/11)."""
    from apps.contabilidad.services import AsientoError, generar_asiento_o_fallar

    try:
        return generar_asiento_o_fallar(
            tipo_operacion,
            documento,
            empresa,
            monto=monto,
            usuario=usuario,
            ambito=ambito,
        )
    except AsientoError as exc:
        raise VentaError(f"Error generando asiento contable: {exc}") from exc


@transaction.atomic
def generar_nota_credito_desde_devolucion(devolucion):
    """Genera y vincula una NotaCreditoVenta desde una DevolucionVenta no anulada."""
    from apps.fiscal.services import siguiente_numero
    from apps.ventas.models import DetalleNotaCreditoVenta, DevolucionVenta, NotaCreditoVenta

    dev = DevolucionVenta.objects.select_for_update().get(pk=devolucion.pk)
    if dev.estado in ("RECHAZADA", "ANULADA"):
        raise VentaError(f"No se puede generar nota de crédito para una devolución {dev.estado}.")
    if dev.id_nota_credito_generada_id is not None:
        raise VentaError("Esta devolución ya tiene una nota de crédito generada.")

    detalles = list(dev.detalles.select_related("id_producto", "id_variante"))
    monto_total = Decimal(str(dev.monto_total or 0))
    if monto_total <= Decimal("0") and detalles:
        monto_total = sum((Decimal(str(d.subtotal)) for d in detalles), Decimal("0"))

    nc = NotaCreditoVenta.objects.create(
        id_empresa=dev.id_empresa,
        id_cliente=dev.id_cliente,
        id_factura_origen=dev.id_factura_origen,
        numero_nota_credito=siguiente_numero(dev.id_empresa, "NOTA_CREDITO_VENTA"),
        fecha_emision=timezone.localdate(),
        motivo="DEVOLUCION",
        monto_total=monto_total,
        id_moneda=dev.id_moneda,
        estado="BORRADOR",
        observaciones=f"Generada desde devolución {dev.numero_devolucion}",
    )
    if detalles:
        DetalleNotaCreditoVenta.objects.bulk_create(
            [
                DetalleNotaCreditoVenta(
                    id_nota_credito=nc,
                    id_producto=d.id_producto,
                    id_variante=d.id_variante,
                    cantidad=d.cantidad_devuelta,
                    precio_unitario=d.precio_unitario,
                    subtotal=d.subtotal,
                    monto_impuesto=Decimal("0"),
                    total_linea=d.subtotal,
                    observaciones=d.observaciones,
                )
                for d in detalles
            ]
        )

    dev.id_nota_credito_generada = nc
    dev.save(update_fields=["id_nota_credito_generada"])
    return nc


@transaction.atomic
def aplicar_nota_credito_venta(nota_credito, *, usuario: Any = None) -> dict[str, Any]:
    """Aplica una NotaCreditoVenta: abona CxC o crea anticipo a favor, sin duplicar asiento si ya lo generó la devolución."""
    from apps.contabilidad.models import AsientoContable
    from apps.ventas.models import DevolucionVenta, NotaCreditoVenta
    from apps.ventas.services import _revertir_comision_proporcional

    nc = NotaCreditoVenta.objects.select_for_update().get(pk=nota_credito.pk)
    if nc.estado in ("APLICADA", "ANULADA"):
        raise VentaError(f"La nota de crédito ya está en estado {nc.estado}.")

    res_abono = _aplicar_abono_cxc_por_nota_credito(
        nc.id_factura_origen,
        nc.id_empresa,
        nc,
        Decimal(str(nc.monto_total)),
        usuario=usuario,
    )

    dev_origen = DevolucionVenta.objects.filter(id_nota_credito_generada=nc, estado="PROCESADA").first()
    asiento = None
    if dev_origen is not None:
        asiento = (
            AsientoContable.objects.filter(
                id_empresa=nc.id_empresa,
                nombre_modelo_origen="DevolucionVenta",
                id_documento_origen=dev_origen.id_devolucion,
            )
            .exclude(estado_asiento="ANULADO")
            .first()
        )
    if asiento is None:
        from apps.contabilidad.services import AsientoError, convertir_a_moneda_base_empresa

        try:
            monto_nc_base = convertir_a_moneda_base_empresa(
                Decimal(str(nc.monto_total)),
                nc.id_moneda,
                nc.id_empresa,
                fecha=nc.fecha_emision,
            )
        except AsientoError as exc:
            raise VentaError(f"Error convirtiendo nota de crédito a moneda base: {exc}") from exc
        asiento, _ = _contabilizar_o_venta_error(
            "DEVOLUCION_VENTA",
            nc,
            nc.id_empresa,
            monto=monto_nc_base,
            usuario=usuario,
            ambito="GERENCIAL",
        )

    if nc.id_factura_origen is not None and dev_origen is None:
        nota_orig = getattr(nc.id_factura_origen, "id_nota_venta_origen", None)
        _revertir_comision_proporcional(nota_orig, Decimal(str(nc.monto_total)), referencia=nc.numero_nota_credito)

    nc.estado = "APLICADA"
    nc.save(update_fields=["estado"])
    return {
        "nota_credito": nc,
        "asiento": asiento,
        "pago_anticipo": res_abono.get("pago_anticipo"),
    }


def _resolver_devolucion_no_consumida_para_nc(nc, monto_base_nc: Decimal):
    """Vincula 1-a-1 una DevolucionVenta PROCESADA aún no reclamada por otra NotaCreditoFiscal."""
    from decimal import ROUND_HALF_UP

    from apps.ventas.models import DevolucionVenta, NotaCreditoFiscal

    if not nc.id_factura_origen_id or getattr(nc, "motivo", "") != "DEVOLUCION":
        return None

    devs = list(
        DevolucionVenta.objects.filter(
            id_empresa=nc.id_empresa,
            id_factura_origen_id=nc.id_factura_origen_id,
            estado="PROCESADA",
        ).order_by("fecha_creacion", "pk")
    )
    if not devs:
        return None

    ncs_previas = list(
        NotaCreditoFiscal.objects.filter(
            id_empresa=nc.id_empresa,
            id_factura_origen_id=nc.id_factura_origen_id,
            motivo="DEVOLUCION",
            estado="APLICADA",
        )
        .exclude(pk=nc.pk)
        .order_by("fecha_creacion", "pk")
    )

    reclamadas: set = set()
    for prev in ncs_previas:
        obs_prev = str(prev.observaciones or "")
        match_prev = next(
            (d for d in devs if d.pk not in reclamadas and d.numero_devolucion and d.numero_devolucion in obs_prev),
            None,
        )
        if match_prev is None:
            base_prev = Decimal(str(prev.base_imponible or prev.monto_total or 0)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            match_prev = next(
                (
                    d
                    for d in devs
                    if d.pk not in reclamadas
                    and Decimal(str(d.monto_total or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) == base_prev
                ),
                None,
            )
        if match_prev is None:
            match_prev = next((d for d in devs if d.pk not in reclamadas), None)
        if match_prev is not None:
            reclamadas.add(match_prev.pk)

    disponibles = [d for d in devs if d.pk not in reclamadas]
    if not disponibles:
        return None

    obs_actual = str(nc.observaciones or "")
    por_obs = next((d for d in disponibles if d.numero_devolucion and d.numero_devolucion in obs_actual), None)
    if por_obs is not None:
        return por_obs

    base_q = monto_base_nc.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    tot_q = Decimal(str(nc.monto_total or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return next(
        (
            d
            for d in disponibles
            if Decimal(str(d.monto_total or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) in (base_q, tot_q)
        ),
        None,
    )


@transaction.atomic
def aplicar_nota_credito_fiscal(nota_credito_fiscal, *, usuario: Any = None) -> dict[str, Any]:
    """Aplica una NotaCreditoFiscal SENIAT: valida período, abona CxC o crea anticipo a favor, contabiliza sin duplicar y marca APLICADA."""

    from apps.contabilidad.models import AsientoContable, DetalleAsiento, MapeoContable
    from apps.contabilidad.services import AsientoError, convertir_a_moneda_base_empresa, cuadrar_desglose_moneda_base
    from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto
    from apps.ventas.models import NotaCreditoFiscal
    from apps.ventas.services import _revertir_comision_proporcional

    nc = NotaCreditoFiscal.objects.select_for_update().get(pk=nota_credito_fiscal.pk)
    if nc.estado in ("APLICADA", "ANULADA"):
        raise VentaError(f"La nota de crédito fiscal ya está en estado {nc.estado}.")

    try:
        validar_periodo_abierto(nc.id_empresa, nc.fecha_emision)
    except PeriodoCerradoError as exc:
        raise VentaError(str(exc)) from exc

    res_abono = _aplicar_abono_cxc_por_nota_credito(
        nc.id_factura_origen,
        nc.id_empresa,
        nc,
        Decimal(str(nc.monto_total)),
        usuario=usuario,
    )
    monto_base = Decimal(str(nc.base_imponible or 0))
    if monto_base <= Decimal("0"):
        monto_base = Decimal(str(nc.monto_total))
    monto_iva = Decimal(str(nc.monto_iva or 0))

    total_mb = Decimal("0.00")
    try:
        monto_base_mb = convertir_a_moneda_base_empresa(
            monto_base,
            nc.id_moneda,
            nc.id_empresa,
            tasa_documento=nc.tasa_cambio,
            fecha=nc.fecha_emision,
        )
        monto_iva_mb = (
            convertir_a_moneda_base_empresa(
                monto_iva,
                nc.id_moneda,
                nc.id_empresa,
                tasa_documento=nc.tasa_cambio,
                fecha=nc.fecha_emision,
            )
            if monto_iva > Decimal("0")
            else Decimal("0.00")
        )
        if monto_iva > Decimal("0"):
            total_mb = convertir_a_moneda_base_empresa(
                monto_base + monto_iva,
                nc.id_moneda,
                nc.id_empresa,
                tasa_documento=nc.tasa_cambio,
                fecha=nc.fecha_emision,
            )
            _, monto_base_mb = cuadrar_desglose_moneda_base(total_mb, monto_base_mb, monto_iva_mb)
    except AsientoError as exc:
        raise VentaError(f"Error convirtiendo nota de crédito fiscal a moneda base: {exc}") from exc

    asiento_propio_nc = (
        AsientoContable.objects.filter(
            id_empresa=nc.id_empresa,
            nombre_modelo_origen="NotaCreditoFiscal",
            id_documento_origen=nc.pk,
        )
        .exclude(estado_asiento="ANULADO")
        .first()
    )

    dev_relacionada = _resolver_devolucion_no_consumida_para_nc(nc, monto_base)
    asiento = asiento_propio_nc
    iva_ya_contabilizado_en_dev = False
    if asiento is None and dev_relacionada is not None:
        mapeo_dev = (
            MapeoContable.objects.filter(
                id_empresa=nc.id_empresa,
                tipo_asiento="DEVOLUCION_VENTA",
                activo=True,
            )
            .values_list("cuenta_debe_id", flat=True)
            .first()
        )
        qs_asientos_dev = AsientoContable.objects.filter(
            id_empresa=nc.id_empresa,
            nombre_modelo_origen="DevolucionVenta",
            id_documento_origen=dev_relacionada.id_devolucion,
        ).exclude(estado_asiento="ANULADO")
        if mapeo_dev is not None:
            asiento = qs_asientos_dev.filter(detalleasiento__id_cuenta_contable_id=mapeo_dev).distinct().first()
        else:
            asiento = qs_asientos_dev.first()
        if asiento is not None and monto_iva_mb > Decimal("0"):
            if monto_iva > Decimal("0"):
                debe_base_dev = sum(
                    (Decimal(str(d.debe)) for d in DetalleAsiento.objects.filter(id_asiento=asiento)),
                    Decimal("0.00"),
                )
                if debe_base_dev > Decimal("0.00") and total_mb > debe_base_dev:
                    monto_iva_mb = (total_mb - debe_base_dev).quantize(Decimal("0.01"))
            mapeo_dev_iva_cta = (
                MapeoContable.objects.filter(
                    id_empresa=nc.id_empresa,
                    tipo_asiento="DEVOLUCION_VENTA_IVA",
                    activo=True,
                )
                .values_list("cuenta_debe_id", flat=True)
                .first()
            )
            if mapeo_dev_iva_cta is not None:
                iva_ya_contabilizado_en_dev = DetalleAsiento.objects.filter(
                    id_asiento=asiento,
                    id_cuenta_contable_id=mapeo_dev_iva_cta,
                    debe__gt=Decimal("0"),
                ).exists()

    if asiento is None:
        asiento, _ = _contabilizar_o_venta_error(
            "DEVOLUCION_VENTA",
            nc,
            nc.id_empresa,
            monto=monto_base_mb,
            usuario=usuario,
            ambito="FISCAL",
        )
    asiento_iva = None
    if monto_iva_mb > Decimal("0") and asiento_propio_nc is None and not iva_ya_contabilizado_en_dev:
        asiento_iva, _ = _contabilizar_o_venta_error(
            "DEVOLUCION_VENTA_IVA",
            nc,
            nc.id_empresa,
            monto=monto_iva_mb,
            usuario=usuario,
            ambito="FISCAL",
        )
    elif iva_ya_contabilizado_en_dev:
        asiento_iva = asiento

    if nc.id_factura_origen is not None and dev_relacionada is None:
        nota_orig = getattr(nc.id_factura_origen, "id_nota_venta_origen", None)
        _revertir_comision_proporcional(nota_orig, monto_base, referencia=nc.numero_nota_credito)

    nc.estado = "APLICADA"
    nc.save(update_fields=["estado"])
    return {
        "nota_credito": nc,
        "asiento": asiento,
        "asiento_iva": asiento_iva,
        "pago_anticipo": res_abono.get("pago_anticipo"),
    }
