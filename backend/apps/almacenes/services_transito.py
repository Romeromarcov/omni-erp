"""Servicios de transferencia inter-almacén en tránsito en 2 pasos (Plan 09 Fase 5.4).

Desacopla salida del almacén origen (estado ``EN_TRANSITO``) de la recepción física en
destino (estado ``RECIBIDA``), preservando trazabilidad y ámbito contable.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.contabilidad.models import MapeoContable, PlanCuentas
from apps.contabilidad.services import AsientoError, crear_asiento_compuesto, generar_asiento_o_fallar
from apps.inventario.models import MovimientoInventario, Producto, StockActual
from apps.inventario.services import MovimientoInvalidoError, StockInsuficienteError, registrar_movimiento

from .models import Almacen, DetalleTransferenciaTransito, TransferenciaTransito, UbicacionAlmacen

_CERO = Decimal("0")
_Q4 = Decimal("0.0001")


class TransferenciaTransitoError(Exception):
    """Error de dominio en transferencias inter-almacén en tránsito."""


def _q4(val: Decimal) -> Decimal:
    return val.quantize(_Q4, rounding=ROUND_HALF_UP)


def _dec(val: Any, default: Decimal | None = None) -> Decimal:
    if val is None or val == "":
        if default is not None:
            return default
        raise TransferenciaTransitoError("Valor numérico requerido.")
    if isinstance(val, Decimal):
        return val
    try:
        dec = Decimal(str(val).strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise TransferenciaTransitoError(f"Valor numérico inválido: {val!r}.") from exc
    if not dec.is_finite():
        raise TransferenciaTransitoError(f"Valor numérico no finito: {val!r}.")
    return dec


def _numero_transito(empresa) -> str:
    n = TransferenciaTransito.objects.filter(id_empresa=empresa).count() + 1
    return f"TRF-{n:06d}"


def _ajustar_stock_en_transito(
    empresa, producto: Producto, variante, almacen_destino: Almacen, delta: Decimal
) -> None:
    stock, _ = StockActual.objects.get_or_create(
        id_producto=producto,
        id_variante=variante,
        id_almacen=almacen_destino,
        defaults={"id_empresa": empresa, "cantidad_disponible": _CERO, "cantidad_en_transito": _CERO},
    )
    stock = StockActual.objects.select_for_update().get(pk=stock.pk)
    nuevo_transito = max(_CERO, _dec(stock.cantidad_en_transito, _CERO) + delta)
    stock.cantidad_en_transito = _q4(nuevo_transito)
    stock.save(update_fields=["cantidad_en_transito", "fecha_ultima_actualizacion"])


def _parse_fecha_opt(raw_val: Any) -> date | None:
    if not raw_val:
        return None
    if isinstance(raw_val, date):
        return raw_val
    return date.fromisoformat(str(raw_val))


def _resolver_cuentas_inventario_y_transito(empresa) -> tuple[PlanCuentas | None, PlanCuentas | None]:
    """Resuelve cuentas imputables de Inventario (1.1.04) e Inventario en Tránsito (1.1.07)."""
    cta_transito = PlanCuentas.objects.filter(
        id_empresa=empresa,
        codigo_cuenta="1.1.07",
        activo=True,
        es_imputable=True,
    ).first()
    cta_inv = PlanCuentas.objects.filter(
        id_empresa=empresa,
        codigo_cuenta="1.1.04",
        activo=True,
        es_imputable=True,
    ).first()
    return cta_inv, cta_transito


def _contabilizar_traslado_transito(
    *,
    empresa,
    transferencia: TransferenciaTransito,
    monto_valor: Decimal,
    es_despacho: bool,
    fecha_asiento: date,
    usuario,
    descripcion: str,
):
    """Contabiliza traslado Inventario <-> Inventario en Tránsito cuando contabilidad está activa."""
    from apps.contabilidad.services import contabilidad_habilitada

    val_q = monto_valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    cta_inv, cta_transito = _resolver_cuentas_inventario_y_transito(empresa)
    if not contabilidad_habilitada(empresa) or val_q <= _CERO or cta_inv is None or cta_transito is None:
        return None
    cta_debe = cta_transito if es_despacho else cta_inv
    cta_haber = cta_inv if es_despacho else cta_transito
    return crear_asiento_compuesto(
        empresa=empresa,
        fecha_asiento=fecha_asiento,
        documento=transferencia,
        tipo="TRANSFERENCIA_TRANSITO",
        ambito=transferencia.ambito,
        usuario=usuario,
        descripcion=descripcion,
        lineas=[
            {
                "cuenta": cta_debe,
                "debe": val_q,
                "haber": _CERO,
                "descripcion_detalle": descripcion,
            },
            {
                "cuenta": cta_haber,
                "debe": _CERO,
                "haber": val_q,
                "descripcion_detalle": descripcion,
            },
        ],
    )


@transaction.atomic
def despachar_transferencia_transito(
    *,
    empresa,
    almacen_origen: Almacen,
    almacen_destino: Almacen,
    usuario,
    items: list[dict[str, Any]],
    ubicacion_transito: UbicacionAlmacen | None = None,
    ambito: str = "FISCAL",
    numero: str | None = None,
    observaciones: str = "",
) -> TransferenciaTransito:
    """Paso 1: egresa el stock del almacén origen y crea la TransferenciaTransito EN_TRANSITO."""
    if almacen_origen.id_empresa_id != empresa.pk or almacen_destino.id_empresa_id != empresa.pk:
        raise TransferenciaTransitoError("Los almacenes deben pertenecer a la empresa indicada.")
    if almacen_origen.pk == almacen_destino.pk:
        raise TransferenciaTransitoError("El almacén de origen y destino deben ser distintos.")
    if ambito not in ("FISCAL", "GERENCIAL"):
        raise TransferenciaTransitoError(f"Ámbito contable inválido: {ambito!r}.")
    if not items:
        raise TransferenciaTransitoError("Debe especificar al menos una línea de producto para despachar.")
    if ubicacion_transito is not None and ubicacion_transito.id_empresa_id != empresa.pk:
        raise TransferenciaTransitoError("La ubicación de tránsito no pertenece a la empresa.")

    ahora = timezone.now()
    num = (numero or "").strip() or _numero_transito(empresa)
    trans = TransferenciaTransito.objects.create(
        id_empresa=empresa,
        numero=num,
        id_almacen_origen=almacen_origen,
        id_almacen_destino=almacen_destino,
        id_ubicacion_transito=ubicacion_transito,
        ambito=ambito,
        estado="EN_TRANSITO",
        fecha_despacho=ahora,
        id_usuario_despacho=usuario,
        observaciones=observaciones or "",
    )

    for it in items:
        producto: Producto = it["producto"]
        variante = it.get("variante")
        qty = _q4(_dec(it["cantidad"]))
        if qty <= _CERO:
            raise TransferenciaTransitoError("La cantidad despachada debe ser mayor a cero.")
        if producto.id_empresa_id != empresa.pk:
            raise TransferenciaTransitoError(f"El producto '{producto}' no pertenece a la empresa.")

        lote_arg = (it.get("lote") or it.get("numero_lote") or "").strip() or None
        try:
            mov = registrar_movimiento(
                empresa=empresa,
                fecha_hora_movimiento=ahora,
                tipo_movimiento="SALIDA",
                producto=producto,
                variante=variante,
                cantidad=qty,
                almacen_origen=almacen_origen,
                documento_origen_id=trans.id_transferencia_transito,
                nombre_modelo_origen="TransferenciaTransito",
                usuario=usuario,
                observaciones=f"Despacho tránsito inter-almacén {num}",
                lote=lote_arg,
                ambito=ambito,
            )
        except (StockInsuficienteError, MovimientoInvalidoError) as exc:
            raise TransferenciaTransitoError(str(exc)) from exc

        lotes_info = [
            {
                "numero_lote": ml.id_lote.numero_lote,
                "cantidad": str(ml.cantidad),
                "fecha_fabricacion": ml.id_lote.fecha_fabricacion.isoformat()
                if ml.id_lote.fecha_fabricacion
                else None,
                "fecha_vencimiento": ml.id_lote.fecha_vencimiento.isoformat()
                if ml.id_lote.fecha_vencimiento
                else None,
            }
            for ml in mov.movimientos_lote.select_related("id_lote")
        ]
        _ajustar_stock_en_transito(empresa, producto, variante, almacen_destino, qty)

        costo_u = _q4(_dec(mov.costo_unitario_movimiento, producto.costo_promedio or _CERO))
        DetalleTransferenciaTransito.objects.create(
            id_empresa=empresa,
            id_transferencia=trans,
            id_producto=producto,
            id_variante=variante,
            id_lote=mov.id_lote,
            lotes_despacho_json=lotes_info,
            cantidad_despachada=qty,
            costo_unitario=costo_u,
        )

    total_despacho_valor = sum(
        (_q4(d.cantidad_despachada * _dec(d.costo_unitario, _CERO)) for d in trans.detalles.all()),
        _CERO,
    )
    if total_despacho_valor > _CERO:
        _contabilizar_traslado_transito(
            empresa=empresa,
            transferencia=trans,
            monto_valor=total_despacho_valor,
            es_despacho=True,
            fecha_asiento=ahora.date(),
            usuario=usuario,
            descripcion=f"Despacho a inventario en tránsito {trans.numero}",
        )

    return trans


@transaction.atomic
def recibir_transferencia_transito(
    *,
    transferencia: TransferenciaTransito,
    usuario,
    cantidades_recibidas: dict[str, Any] | None = None,
    observaciones: str = "",
) -> dict[str, Any]:
    """Paso 2: ingresa mercancía en destino al costo unitario de salida y cierra la transferencia."""
    trans_locked = (
        TransferenciaTransito.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_almacen_destino")
        .get(pk=transferencia.pk)
    )
    if trans_locked.estado != "EN_TRANSITO":
        raise TransferenciaTransitoError(
            f"Solo se pueden recibir transferencias EN_TRANSITO. Estado actual: {trans_locked.estado}."
        )

    detalles = list(trans_locked.detalles.select_for_update(of=("self",)).select_related("id_producto", "id_variante"))
    if not detalles:
        raise TransferenciaTransitoError("La transferencia no contiene líneas de detalle.")

    ahora = timezone.now()
    movimientos = []
    movimientos_merma = []
    mermas: list[dict[str, Any]] = []
    total_merma_valor = _CERO

    for det in detalles:
        raw_rec = None
        if cantidades_recibidas:
            if str(det.id_detalle) in cantidades_recibidas:
                raw_rec = cantidades_recibidas[str(det.id_detalle)]
            elif str(det.id_producto_id) in cantidades_recibidas:
                raw_rec = cantidades_recibidas[str(det.id_producto_id)]
        qty_rec = _q4(_dec(raw_rec) if raw_rec is not None else det.cantidad_despachada)
        if qty_rec < _CERO or qty_rec > det.cantidad_despachada:
            raise TransferenciaTransitoError(
                f"Cantidad recibida inválida ({qty_rec}) para '{det.id_producto.nombre_producto}'; "
                f"debe estar entre 0 y {det.cantidad_despachada}."
            )

        det.cantidad_recibida = qty_rec
        det.save(update_fields=["cantidad_recibida", "fecha_actualizacion"])
        _ajustar_stock_en_transito(
            trans_locked.id_empresa,
            det.id_producto,
            det.id_variante,
            trans_locked.id_almacen_destino,
            -det.cantidad_despachada,
        )

        if qty_rec > _CERO:
            lotes_origen = list(det.lotes_despacho_json or [])
            if getattr(det.id_producto, "maneja_lotes", False) and lotes_origen:
                pendiente_lote = qty_rec
                for info in lotes_origen:
                    if pendiente_lote <= _CERO:
                        break
                    qty_l = min(pendiente_lote, _q4(_dec(info.get("cantidad"), _CERO)))
                    if qty_l <= _CERO:
                        continue
                    try:
                        mov = registrar_movimiento(
                            empresa=trans_locked.id_empresa,
                            fecha_hora_movimiento=ahora,
                            tipo_movimiento="ENTRADA",
                            producto=det.id_producto,
                            variante=det.id_variante,
                            cantidad=qty_l,
                            almacen_destino=trans_locked.id_almacen_destino,
                            costo_unitario=det.costo_unitario,
                            documento_origen_id=trans_locked.id_transferencia_transito,
                            nombre_modelo_origen="TransferenciaTransito",
                            usuario=usuario,
                            observaciones=f"Recepción tránsito inter-almacén {trans_locked.numero}",
                            lote=info.get("numero_lote"),
                            fecha_fabricacion=_parse_fecha_opt(info.get("fecha_fabricacion")),
                            fecha_vencimiento=_parse_fecha_opt(info.get("fecha_vencimiento")),
                            ambito=trans_locked.ambito,
                        )
                    except (StockInsuficienteError, MovimientoInvalidoError) as exc:
                        raise TransferenciaTransitoError(str(exc)) from exc
                    movimientos.append(mov)
                    pendiente_lote = _q4(pendiente_lote - qty_l)
            else:
                try:
                    mov = registrar_movimiento(
                        empresa=trans_locked.id_empresa,
                        fecha_hora_movimiento=ahora,
                        tipo_movimiento="ENTRADA",
                        producto=det.id_producto,
                        variante=det.id_variante,
                        cantidad=qty_rec,
                        almacen_destino=trans_locked.id_almacen_destino,
                        costo_unitario=det.costo_unitario,
                        documento_origen_id=trans_locked.id_transferencia_transito,
                        nombre_modelo_origen="TransferenciaTransito",
                        usuario=usuario,
                        observaciones=f"Recepción tránsito inter-almacén {trans_locked.numero}",
                        ambito=trans_locked.ambito,
                    )
                except (StockInsuficienteError, MovimientoInvalidoError) as exc:
                    raise TransferenciaTransitoError(str(exc)) from exc
                movimientos.append(mov)

        if qty_rec < det.cantidad_despachada:
            merma_qty = _q4(det.cantidad_despachada - qty_rec)
            merma_val = _q4(merma_qty * _dec(det.costo_unitario, _CERO))
            total_merma_valor = _q4(total_merma_valor + merma_val)
            mov_merma = MovimientoInventario.objects.create(
                id_empresa=trans_locked.id_empresa,
                fecha_hora_movimiento=ahora,
                tipo_movimiento="AJUSTE",
                id_producto=det.id_producto,
                id_variante=det.id_variante,
                cantidad=-merma_qty,
                id_almacen_origen=trans_locked.id_almacen_origen,
                id_almacen_destino=trans_locked.id_almacen_destino,
                costo_unitario_movimiento=det.costo_unitario,
                id_documento_origen=trans_locked.id_transferencia_transito,
                nombre_modelo_origen="TransferenciaTransito",
                id_usuario_registro=usuario,
                observaciones=f"Merma en tránsito {trans_locked.numero} ({merma_qty}u)",
                ambito=trans_locked.ambito,
            )
            movimientos_merma.append(mov_merma)
            mermas.append(
                {
                    "id_detalle": str(det.id_detalle),
                    "id_producto": str(det.id_producto_id),
                    "cantidad_despachada": str(det.cantidad_despachada),
                    "cantidad_recibida": str(qty_rec),
                    "diferencia_merma": str(merma_qty),
                    "valor_merma": str(merma_val),
                }
            )

    total_recibido_valor = sum(
        (_q4(_dec(d.cantidad_recibida, _CERO) * _dec(d.costo_unitario, _CERO)) for d in detalles),
        _CERO,
    )
    total_despachado_q2 = sum(
        (_q4(d.cantidad_despachada * _dec(d.costo_unitario, _CERO)) for d in detalles),
        _CERO,
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    merma_q2 = total_merma_valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    recibido_q2 = total_recibido_valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    diff_tr = (total_despachado_q2 - (recibido_q2 + merma_q2)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if diff_tr != _CERO and abs(diff_tr) <= Decimal("0.02") and recibido_q2 + diff_tr >= _CERO:
        recibido_q2 = (recibido_q2 + diff_tr).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    asiento_recepcion = None
    if recibido_q2 > _CERO:
        asiento_recepcion = _contabilizar_traslado_transito(
            empresa=trans_locked.id_empresa,
            transferencia=trans_locked,
            monto_valor=recibido_q2,
            es_despacho=False,
            fecha_asiento=ahora.date(),
            usuario=usuario,
            descripcion=f"Recepción desde inventario en tránsito {trans_locked.numero}",
        )

    asiento_merma = None
    if total_merma_valor > _CERO:
        empresa = trans_locked.id_empresa
        if MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="MERMA_TRANSITO", activo=True).exists():
            try:
                asiento_merma, _ = generar_asiento_o_fallar(
                    "MERMA_TRANSITO",
                    trans_locked,
                    empresa,
                    monto=total_merma_valor,
                    usuario=usuario,
                    ambito=trans_locked.ambito,
                )
            except AsientoError as exc:
                raise TransferenciaTransitoError(f"Error contabilizando merma en tránsito: {exc}") from exc
        else:
            cta_perdida = PlanCuentas.objects.filter(
                id_empresa=empresa, codigo_cuenta="5.1.02", activo=True, es_imputable=True
            ).first()
            cta_transito = PlanCuentas.objects.filter(
                id_empresa=empresa, codigo_cuenta="1.1.07", activo=True, es_imputable=True
            ).first()
            if cta_perdida is not None and cta_transito is not None:
                val_q = total_merma_valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                if val_q > _CERO:
                    try:
                        asiento_merma = crear_asiento_compuesto(
                            empresa=empresa,
                            fecha_asiento=ahora.date(),
                            documento=trans_locked,
                            tipo="MERMA_TRANSITO",
                            ambito=trans_locked.ambito,
                            usuario=usuario,
                            descripcion=f"Merma en tránsito {trans_locked.numero}",
                            lineas=[
                                {
                                    "cuenta": cta_perdida,
                                    "debe": val_q,
                                    "haber": _CERO,
                                    "descripcion_detalle": f"Pérdida por merma {trans_locked.numero}",
                                },
                                {
                                    "cuenta": cta_transito,
                                    "debe": _CERO,
                                    "haber": val_q,
                                    "descripcion_detalle": f"Descargo inventario en tránsito {trans_locked.numero}",
                                },
                            ],
                        )
                    except AsientoError as exc:
                        raise TransferenciaTransitoError(f"Error contabilizando merma en tránsito: {exc}") from exc
            else:
                from apps.contabilidad.services import contabilidad_habilitada

                if contabilidad_habilitada(empresa):
                    raise TransferenciaTransitoError(
                        "Configure el Mapeo Contable MERMA_TRANSITO antes de recibir transferencias con merma."
                    )

    trans_locked.estado = "RECIBIDA"
    trans_locked.fecha_recepcion = ahora
    trans_locked.id_usuario_recepcion = usuario
    trans_locked.id_asiento_merma = asiento_merma
    if observaciones:
        trans_locked.observaciones = (
            f"{trans_locked.observaciones}\n{observaciones}".strip() if trans_locked.observaciones else observaciones
        )
    trans_locked.save(
        update_fields=[
            "estado",
            "fecha_recepcion",
            "id_usuario_recepcion",
            "id_asiento_merma",
            "observaciones",
            "fecha_actualizacion",
        ]
    )

    return {
        "transferencia": trans_locked,
        "movimientos_entrada": [str(m.pk) for m in movimientos],
        "movimientos_merma": [str(m.pk) for m in movimientos_merma],
        "asiento_recepcion_id": str(asiento_recepcion.pk) if asiento_recepcion is not None else None,
        "asiento_merma_id": str(asiento_merma.pk) if asiento_merma is not None else None,
        "mermas": mermas,
    }


@transaction.atomic
def cancelar_transferencia_transito(transferencia: TransferenciaTransito, usuario) -> TransferenciaTransito:
    """Cancela una transferencia EN_TRANSITO devolviendo el stock al almacén origen."""
    trans_locked = (
        TransferenciaTransito.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_almacen_origen")
        .get(pk=transferencia.pk)
    )
    if trans_locked.estado != "EN_TRANSITO":
        raise TransferenciaTransitoError(
            f"Solo se pueden cancelar transferencias EN_TRANSITO. Estado actual: {trans_locked.estado}."
        )

    ahora = timezone.now()
    for det in trans_locked.detalles.select_related("id_producto", "id_variante"):
        _ajustar_stock_en_transito(
            trans_locked.id_empresa,
            det.id_producto,
            det.id_variante,
            trans_locked.id_almacen_destino,
            -det.cantidad_despachada,
        )
        lotes_origen = list(det.lotes_despacho_json or [])
        if getattr(det.id_producto, "maneja_lotes", False) and lotes_origen:
            for info in lotes_origen:
                qty_l = _q4(_dec(info.get("cantidad"), _CERO))
                if qty_l <= _CERO:
                    continue
                try:
                    registrar_movimiento(
                        empresa=trans_locked.id_empresa,
                        fecha_hora_movimiento=ahora,
                        tipo_movimiento="ENTRADA",
                        producto=det.id_producto,
                        variante=det.id_variante,
                        cantidad=qty_l,
                        almacen_destino=trans_locked.id_almacen_origen,
                        costo_unitario=det.costo_unitario,
                        documento_origen_id=trans_locked.id_transferencia_transito,
                        nombre_modelo_origen="TransferenciaTransito",
                        usuario=usuario,
                        observaciones=f"Reverso cancelación tránsito {trans_locked.numero}",
                        lote=info.get("numero_lote"),
                        fecha_fabricacion=_parse_fecha_opt(info.get("fecha_fabricacion")),
                        fecha_vencimiento=_parse_fecha_opt(info.get("fecha_vencimiento")),
                        ambito=trans_locked.ambito,
                    )
                except (StockInsuficienteError, MovimientoInvalidoError) as exc:
                    raise TransferenciaTransitoError(str(exc)) from exc
        else:
            try:
                registrar_movimiento(
                    empresa=trans_locked.id_empresa,
                    fecha_hora_movimiento=ahora,
                    tipo_movimiento="ENTRADA",
                    producto=det.id_producto,
                    variante=det.id_variante,
                    cantidad=det.cantidad_despachada,
                    almacen_destino=trans_locked.id_almacen_origen,
                    costo_unitario=det.costo_unitario,
                    documento_origen_id=trans_locked.id_transferencia_transito,
                    nombre_modelo_origen="TransferenciaTransito",
                    usuario=usuario,
                    observaciones=f"Reverso cancelación tránsito {trans_locked.numero}",
                    ambito=trans_locked.ambito,
                )
            except (StockInsuficienteError, MovimientoInvalidoError) as exc:
                raise TransferenciaTransitoError(str(exc)) from exc

    total_cancelado = sum(
        (_q4(d.cantidad_despachada * _dec(d.costo_unitario, _CERO)) for d in trans_locked.detalles.all()),
        _CERO,
    )
    if total_cancelado > _CERO:
        _contabilizar_traslado_transito(
            empresa=trans_locked.id_empresa,
            transferencia=trans_locked,
            monto_valor=total_cancelado,
            es_despacho=False,
            fecha_asiento=ahora.date(),
            usuario=usuario,
            descripcion=f"Reverso cancelación tránsito {trans_locked.numero}",
        )

    trans_locked.estado = "CANCELADA"
    trans_locked.save(update_fields=["estado", "fecha_actualizacion"])
    return trans_locked
