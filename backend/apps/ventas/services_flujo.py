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


def _aplicar_abono_cxc_por_nota_credito(factura, empresa, nc, monto_credito: Decimal, usuario: Any = None) -> None:
    """Registra el crédito sobre la CuentaPorCobrar vinculada a la factura origen si existe."""
    if factura is None or monto_credito <= Decimal("0"):
        return

    from apps.cuentas_por_cobrar.models import AbonoCxC, CuentaPorCobrar

    cxc = (
        CuentaPorCobrar.objects.select_for_update()
        .filter(empresa=empresa, documento_json__id_factura=str(factura.id_factura))
        .first()
    )
    if cxc is None and getattr(factura, "id_nota_venta_origen_id", None):
        cxc = (
            CuentaPorCobrar.objects.select_for_update()
            .filter(
                empresa=empresa,
                documento_json__id_nota_venta=str(factura.id_nota_venta_origen_id),
            )
            .first()
        )
    if cxc is None or cxc.estado == "pagada":
        return

    abonado = cxc.abonos.aggregate(total=models.Sum("monto"))["total"] or Decimal("0")
    saldo_restante = Decimal(str(cxc.monto)) - Decimal(str(abonado))
    if saldo_restante <= Decimal("0"):
        cxc.estado = "pagada"
        cxc.save(update_fields=["estado"])
        return

    aplicar = min(Decimal(str(monto_credito)), saldo_restante).quantize(Decimal("0.01"))
    if aplicar <= Decimal("0"):
        return

    AbonoCxC.objects.create(
        cuenta_por_cobrar=cxc,
        monto=aplicar,
        usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
        referencia_externa=nc.numero_nota_credito,
        descripcion=f"Aplicación automática de Nota de Crédito {nc.numero_nota_credito}",
    )
    nuevo_abonado = Decimal(str(abonado)) + aplicar
    cxc.estado = "pagada" if nuevo_abonado >= Decimal(str(cxc.monto)) else "parcial"
    cxc.save(update_fields=["estado"])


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
        numero_pedido=siguiente_numero(cot.id_empresa, "PEDIDO"),
        fecha_pedido=timezone.localdate(),
        estado="PENDIENTE",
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
    Procesa una DevolucionVenta: reingresa stock para líneas ``REINTEGRAR``,
    recalcula el monto si es 0, genera asiento contable R-CODE-11 y marca ``PROCESADA``.
    """
    from apps.almacenes.models import Almacen
    from apps.inventario.services import MovimientoInvalidoError, StockInsuficienteError, registrar_movimiento
    from apps.ventas.models import DevolucionVenta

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
    if nota_origen is not None:
        ambito = getattr(nota_origen, "ambito", "GERENCIAL")
    elif getattr(dev, "id_factura_origen_id", None):
        ambito = "FISCAL"
    else:
        ambito = "GERENCIAL"

    requiere_reingreso = any(
        d.accion_inventario == "REINTEGRAR" and getattr(d.id_producto, "tipo_producto", None) != "SERVICIO"
        for d in detalles
    )
    if requiere_reingreso and almacen_destino is None:
        raise VentaError("Configure al menos un almacén activo para reingresar el inventario devuelto.")

    movimientos = []
    for det in detalles:
        if det.accion_inventario != "REINTEGRAR":
            continue
        if getattr(det.id_producto, "tipo_producto", None) == "SERVICIO":
            continue
        try:
            mov = registrar_movimiento(
                empresa=empresa,
                fecha_hora_movimiento=timezone.now(),
                tipo_movimiento="ENTRADA",
                producto=det.id_producto,
                variante=det.id_variante,
                cantidad=det.cantidad_devuelta,
                almacen_destino=almacen_destino,
                documento_origen_id=dev.id_devolucion,
                nombre_modelo_origen="DevolucionVenta",
                usuario=usuario,
                observaciones=f"Devolución {dev.numero_devolucion}",
                ambito=ambito,
            )
            movimientos.append(mov)
        except (StockInsuficienteError, MovimientoInvalidoError) as exc:
            raise VentaError(str(exc)) from exc

    total_detalles = sum((Decimal(str(d.subtotal)) for d in detalles), Decimal("0"))
    if Decimal(str(dev.monto_total)) <= Decimal("0") and total_detalles > Decimal("0"):
        dev.monto_total = total_detalles

    dev.estado = "PROCESADA"
    dev.save(update_fields=["estado", "monto_total"])

    asiento, _ = _contabilizar_o_venta_error(
        "DEVOLUCION_VENTA",
        dev,
        empresa,
        monto=dev.monto_total,
        usuario=usuario,
        ambito=ambito,
    )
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
    """Aplica una NotaCreditoVenta: abona CxC asociada, genera asiento R-CODE-11 y marca APLICADA."""
    from apps.ventas.models import NotaCreditoVenta

    nc = NotaCreditoVenta.objects.select_for_update().get(pk=nota_credito.pk)
    if nc.estado in ("APLICADA", "ANULADA"):
        raise VentaError(f"La nota de crédito ya está en estado {nc.estado}.")

    _aplicar_abono_cxc_por_nota_credito(
        nc.id_factura_origen,
        nc.id_empresa,
        nc,
        Decimal(str(nc.monto_total)),
        usuario=usuario,
    )
    asiento, _ = _contabilizar_o_venta_error(
        "DEVOLUCION_VENTA",
        nc,
        nc.id_empresa,
        monto=nc.monto_total,
        usuario=usuario,
        ambito="GERENCIAL",
    )
    nc.estado = "APLICADA"
    nc.save(update_fields=["estado"])
    return {"nota_credito": nc, "asiento": asiento}


@transaction.atomic
def aplicar_nota_credito_fiscal(nota_credito_fiscal, *, usuario: Any = None) -> dict[str, Any]:
    """Aplica una NotaCreditoFiscal SENIAT: valida período, abona CxC, genera asientos R-CODE-11 y marca APLICADA."""
    from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto
    from apps.ventas.models import NotaCreditoFiscal

    nc = NotaCreditoFiscal.objects.select_for_update().get(pk=nota_credito_fiscal.pk)
    if nc.estado in ("APLICADA", "ANULADA"):
        raise VentaError(f"La nota de crédito fiscal ya está en estado {nc.estado}.")

    try:
        validar_periodo_abierto(nc.id_empresa, nc.fecha_emision)
    except PeriodoCerradoError as exc:
        raise VentaError(str(exc)) from exc

    _aplicar_abono_cxc_por_nota_credito(
        nc.id_factura_origen,
        nc.id_empresa,
        nc,
        Decimal(str(nc.monto_total)),
        usuario=usuario,
    )
    monto_base = Decimal(str(nc.base_imponible or 0))
    if monto_base <= Decimal("0"):
        monto_base = Decimal(str(nc.monto_total))

    asiento, _ = _contabilizar_o_venta_error(
        "DEVOLUCION_VENTA",
        nc,
        nc.id_empresa,
        monto=monto_base,
        usuario=usuario,
        ambito="FISCAL",
    )
    asiento_iva = None
    monto_iva = Decimal(str(nc.monto_iva or 0))
    if monto_iva > Decimal("0"):
        asiento_iva, _ = _contabilizar_o_venta_error(
            "DEVOLUCION_VENTA_IVA",
            nc,
            nc.id_empresa,
            monto=monto_iva,
            usuario=usuario,
            ambito="FISCAL",
        )

    nc.estado = "APLICADA"
    nc.save(update_fields=["estado"])
    return {"nota_credito": nc, "asiento": asiento, "asiento_iva": asiento_iva}
