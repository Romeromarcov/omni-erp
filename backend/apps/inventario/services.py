"""
Lógica de negocio para movimientos de inventario.

Expone:
  registrar_movimiento()   — crea un MovimientoInventario y actualiza StockActual
                             de forma atómica.
  StockInsuficienteError   — stock disponible menor al solicitado en una SALIDA.
  MovimientoInvalidoError  — datos inválidos (almacén faltante, mismo origen/destino, …).
"""

import logging
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone

from .models import (
    ConversionUnidadMedida,
    LoteProducto,
    MovimientoInventario,
    MovimientoLote,
    Producto,
    SerialProducto,
    StockActual,
)

logger = logging.getLogger(__name__)

# ── Clasificación de tipos de movimiento ─────────────────────────────────────

TIPOS_ENTRADA = frozenset({"ENTRADA", "RECEPCION_COMPRA"})
TIPOS_SALIDA = frozenset({"SALIDA", "DESPACHO_VENTA", "CONSUMO_PRODUCCION", "SALIDA_INTERNA"})
TIPOS_TRANSFERENCIA = frozenset({"TRANSFERENCIA"})
TIPOS_AJUSTE = frozenset({"AJUSTE"})

# Tipos informativos (S0.H): registran un evento sin alterar cantidad_disponible.
# RESERVA_VENTA: creado en confirmar_pedido() como audit trail de la reserva.
# TRANSFERENCIA_UBICACION: creado en transferir_entre_ubicaciones() como audit
# trail intra-almacén sin alterar StockActual ni disparar valoración/COGS.
TIPOS_INFORMATIVO = frozenset({"RESERVA_VENTA", "TRANSFERENCIA_UBICACION"})

ALL_TIPOS = TIPOS_ENTRADA | TIPOS_SALIDA | TIPOS_TRANSFERENCIA | TIPOS_AJUSTE | TIPOS_INFORMATIVO

# Salidas que REQUIEREN un documento origen válido (M5 — control de salidas)
TIPOS_SALIDA_CONTROLADA = frozenset({"SALIDA_INTERNA"})

# M5-T3: tipos que requieren documento de venta aprobado
TIPOS_DESPACHO_VENTA = frozenset({"DESPACHO_VENTA"})

# M5-T3: tipos de ajuste que requieren documento_origen_id como justificante
TIPOS_AJUSTE_CONTROLADO = frozenset({"AJUSTE"})


# ── Excepciones adicionales ───────────────────────────────────────────────────


class ReservaInsuficienteError(Exception):
    pass


# ── Excepciones de dominio ────────────────────────────────────────────────────


class StockInsuficienteError(Exception):
    pass


class MovimientoInvalidoError(Exception):
    pass


# ── Helpers internos ──────────────────────────────────────────────────────────


def _actualizar_stock(
    empresa,
    producto,
    variante,
    almacen,
    delta: Decimal,
    *,
    permitir_negativo: bool = False,
) -> StockActual:
    """
    Aplica `delta` a StockActual.cantidad_disponible dentro de una transacción activa.
    Usa get_or_create + select_for_update para evitar race conditions.

    Por defecto ``permitir_negativo=False`` preserva la semántica estricta del ERP
    (lanza ``StockInsuficienteError`` si el saldo resultante queda < 0). Solo flujos
    opt-in autorizados por tenant (p. ej. POS offline) pasan ``permitir_negativo=True``.
    """
    stock, _ = StockActual.objects.get_or_create(
        id_producto=producto,
        id_variante=variante,
        id_almacen=almacen,
        defaults={"id_empresa": empresa, "cantidad_disponible": Decimal("0")},
    )
    # Lock the row for the rest of the transaction
    stock = StockActual.objects.select_for_update().get(pk=stock.pk)

    nuevo = stock.cantidad_disponible + delta
    if delta < 0 and not permitir_negativo:
        libre = stock.cantidad_disponible - stock.cantidad_comprometida
        if libre + delta < 0:
            raise StockInsuficienteError(
                f"Stock insuficiente (Stock libre insuficiente) en '{almacen}'. "
                f"Disponible: {stock.cantidad_disponible}, Comprometido: {stock.cantidad_comprometida}, "
                f"Libre: {libre}, solicitado: {abs(delta)}"
            )
    if nuevo < 0:
        if not permitir_negativo:
            raise StockInsuficienteError(
                f"Stock insuficiente en '{almacen}'. "
                f"Disponible: {stock.cantidad_disponible}, solicitado: {abs(delta)}"
            )
        logger.warning(
            "Stock negativo permitido | empresa=%s producto=%s variante=%s almacen=%s "
            "disponible_anterior=%s delta=%s disponible_nuevo=%s",
            getattr(empresa, "pk", empresa),
            getattr(producto, "pk", producto),
            getattr(variante, "pk", variante),
            getattr(almacen, "pk", almacen),
            stock.cantidad_disponible,
            delta,
            nuevo,
        )
    stock.cantidad_disponible = nuevo
    stock.save(update_fields=["cantidad_disponible", "fecha_ultima_actualizacion"])
    return stock


def delta_para_almacen(movimiento: MovimientoInventario, almacen_id) -> Decimal:
    """
    Calcula el delta de cantidad_disponible que produce `movimiento` sobre `almacen_id`.
    Retorna Decimal positivo (ingreso) o negativo (egreso) o cero (no afecta este almacén).
    """
    tipo = movimiento.tipo_movimiento
    str_id = str(almacen_id)
    origen = str(movimiento.id_almacen_origen_id) if movimiento.id_almacen_origen_id else None
    destino = str(movimiento.id_almacen_destino_id) if movimiento.id_almacen_destino_id else None

    if tipo in TIPOS_ENTRADA and destino == str_id:
        return movimiento.cantidad
    if tipo in TIPOS_SALIDA and origen == str_id:
        return -movimiento.cantidad
    if tipo in TIPOS_TRANSFERENCIA:
        if destino == str_id:
            return movimiento.cantidad
        if origen == str_id:
            return -movimiento.cantidad
    if tipo in TIPOS_AJUSTE and destino == str_id:
        return movimiento.cantidad  # signed (positive = entrada, negative = salida)
    return Decimal("0")


# ── Reservas de stock (sin movimiento de inventario) ─────────────────────────


@transaction.atomic
def reservar_stock(empresa, producto, variante, almacen, cantidad: Decimal) -> StockActual:
    """
    Incrementa cantidad_comprometida sin crear MovimientoInventario.
    Verifica que haya suficiente stock disponible no comprometido.
    Se usa en confirmar_pedido() — el stock sale físicamente sólo en la entrega.
    """
    cantidad = Decimal(str(cantidad))
    stock, _ = StockActual.objects.get_or_create(
        id_producto=producto,
        id_variante=variante,
        id_almacen=almacen,
        defaults={"id_empresa": empresa, "cantidad_disponible": Decimal("0")},
    )
    stock = StockActual.objects.select_for_update().get(pk=stock.pk)

    libre = stock.cantidad_disponible - stock.cantidad_comprometida
    if libre < cantidad:
        raise StockInsuficienteError(
            f"Stock libre insuficiente en '{almacen}' para '{producto}'. "
            f"Disponible: {stock.cantidad_disponible}, Comprometido: {stock.cantidad_comprometida}, "
            f"Libre: {libre}, Solicitado: {cantidad}"
        )
    stock.cantidad_comprometida += cantidad
    stock.save(update_fields=["cantidad_comprometida", "fecha_ultima_actualizacion"])
    return stock


@transaction.atomic
def liberar_reserva(empresa, producto, variante, almacen, cantidad: Decimal) -> StockActual:
    """
    Reduce cantidad_comprometida. Se usa en entregar_nota_venta() justo antes
    de crear el MovimientoInventario que descuenta cantidad_disponible.
    """
    cantidad = Decimal(str(cantidad))
    try:
        stock = StockActual.objects.select_for_update().get(
            id_producto=producto,
            id_variante=variante,
            id_almacen=almacen,
        )
    except StockActual.DoesNotExist as exc:
        # M-BUG-11: no silenciar. No existe fila de stock → no hay reserva que
        # liberar; se reporta como ReservaInsuficienteError para que el caller
        # (entregar_nota_venta) lo trate como "venta directa sin reserva previa".
        logger.warning(
            "liberar_reserva: no existe StockActual para producto=%s almacen=%s — nada que liberar.",
            getattr(producto, "pk", producto),
            getattr(almacen, "pk", almacen),
        )
        raise ReservaInsuficienteError("No existe reserva para el producto/almacén indicado.") from exc
    if stock.cantidad_comprometida < cantidad:
        raise ReservaInsuficienteError(
            f"Reserva insuficiente para liberar. Comprometido: {stock.cantidad_comprometida}, "
            f"Liberando: {cantidad}"
        )
    stock.cantidad_comprometida -= cantidad
    stock.save(update_fields=["cantidad_comprometida", "fecha_ultima_actualizacion"])
    return stock


def _resolver_y_acreditar_lote(
    *,
    empresa,
    producto,
    variante,
    almacen_destino,
    cantidad: Decimal,
    lote,
    fecha_fabricacion,
    fecha_vencimiento,
    movimiento: MovimientoInventario,
) -> LoteProducto:
    """Acredita `cantidad` al LoteProducto indicado (instancia o numero_lote) y registra MovimientoLote."""
    if lote is None:
        raise MovimientoInvalidoError(
            "El producto maneja lotes: debe especificar 'lote' o 'numero_lote' para esta operación."
        )
    if fecha_fabricacion is not None and fecha_vencimiento is not None and fecha_vencimiento < fecha_fabricacion:
        raise MovimientoInvalidoError("La fecha de vencimiento del lote no puede ser anterior a la de fabricación.")
    if isinstance(lote, LoteProducto):
        variante_id = variante.pk if variante is not None else None
        if (
            lote.id_empresa_id != empresa.pk
            or lote.id_producto_id != producto.pk
            or lote.id_variante_id != variante_id
            or lote.id_almacen_id != almacen_destino.pk
        ):
            raise MovimientoInvalidoError(
                "El lote indicado no corresponde a la empresa, producto, variante y almacén destino."
            )
        lote_obj = LoteProducto.objects.select_for_update().get(pk=lote.pk)
    elif isinstance(lote, str):
        lote_obj, _ = LoteProducto.objects.get_or_create(
            id_empresa=empresa,
            id_producto=producto,
            id_variante=variante,
            id_almacen=almacen_destino,
            numero_lote=lote,
            defaults={
                "fecha_fabricacion": fecha_fabricacion,
                "fecha_vencimiento": fecha_vencimiento,
                "cantidad_disponible": Decimal("0"),
                "cantidad_reservada": Decimal("0"),
            },
        )
        lote_obj = LoteProducto.objects.select_for_update().get(pk=lote_obj.pk)
    else:
        raise MovimientoInvalidoError("Parámetro 'lote' inválido.")

    if (
        fecha_fabricacion is not None
        and lote_obj.fecha_fabricacion is not None
        and lote_obj.fecha_fabricacion != fecha_fabricacion
    ):
        raise MovimientoInvalidoError(
            f"El lote '{lote_obj.numero_lote}' ya tiene fecha de fabricación "
            f"{lote_obj.fecha_fabricacion} y no coincide con {fecha_fabricacion}."
        )
    if (
        fecha_vencimiento is not None
        and lote_obj.fecha_vencimiento is not None
        and lote_obj.fecha_vencimiento != fecha_vencimiento
    ):
        raise MovimientoInvalidoError(
            f"El lote '{lote_obj.numero_lote}' ya tiene fecha de vencimiento "
            f"{lote_obj.fecha_vencimiento} y no coincide con {fecha_vencimiento}."
        )
    fab_final = lote_obj.fecha_fabricacion if lote_obj.fecha_fabricacion is not None else fecha_fabricacion
    ven_final = lote_obj.fecha_vencimiento if lote_obj.fecha_vencimiento is not None else fecha_vencimiento
    if fab_final is not None and ven_final is not None and ven_final < fab_final:
        raise MovimientoInvalidoError("La fecha de vencimiento del lote no puede ser anterior a la de fabricación.")

    lote_obj.cantidad_disponible += cantidad
    update_fields = ["cantidad_disponible", "fecha_actualizacion"]
    if not lote_obj.activo:
        lote_obj.activo = True
        update_fields.append("activo")
    if lote_obj.fecha_fabricacion is None and fecha_fabricacion is not None:
        lote_obj.fecha_fabricacion = fecha_fabricacion
        update_fields.append("fecha_fabricacion")
    if lote_obj.fecha_vencimiento is None and fecha_vencimiento is not None:
        lote_obj.fecha_vencimiento = fecha_vencimiento
        update_fields.append("fecha_vencimiento")
    lote_obj.save(update_fields=update_fields)

    MovimientoLote.objects.create(id_movimiento=movimiento, id_lote=lote_obj, cantidad=cantidad)
    return lote_obj


def _descontar_lotes(
    *,
    empresa,
    producto,
    variante,
    almacen_origen,
    cantidad: Decimal,
    lote,
    permitir_negativo: bool,
    movimiento: MovimientoInventario,
) -> list[tuple[LoteProducto, Decimal]]:
    """Descuenta `cantidad` de un lote explícito o automáticamente vía FIFO/FEFO."""
    variante_id = variante.pk if variante is not None else None
    if lote is not None:
        if isinstance(lote, LoteProducto):
            if (
                lote.id_empresa_id != empresa.pk
                or lote.id_producto_id != producto.pk
                or lote.id_variante_id != variante_id
                or lote.id_almacen_id != almacen_origen.pk
            ):
                raise MovimientoInvalidoError(
                    "El lote indicado no corresponde a la empresa, producto, variante y almacén origen."
                )
            lote_obj = LoteProducto.objects.select_for_update().get(pk=lote.pk)
            if not lote_obj.activo:
                raise MovimientoInvalidoError("El lote indicado está inactivo.")
        elif isinstance(lote, str):
            try:
                lote_obj = LoteProducto.objects.select_for_update().get(
                    id_empresa=empresa,
                    id_producto=producto,
                    id_variante=variante,
                    id_almacen=almacen_origen,
                    numero_lote=lote,
                    activo=True,
                )
            except LoteProducto.DoesNotExist as exc:
                if permitir_negativo:
                    logger.warning(
                        "Salida sin lote existente permitida | empresa=%s producto=%s lote=%s",
                        getattr(empresa, "pk", empresa),
                        getattr(producto, "pk", producto),
                        lote,
                    )
                    return []
                raise StockInsuficienteError(
                    f"El lote '{lote}' no existe o no tiene stock en '{almacen_origen}'."
                ) from exc
        else:
            raise MovimientoInvalidoError("Parámetro 'lote' inválido.")

        libre = lote_obj.cantidad_disponible - lote_obj.cantidad_reservada
        hoy = timezone.localdate()
        if (
            getattr(producto, "estrategia_salida", "FIFO") == "FEFO"
            and lote_obj.fecha_vencimiento is not None
            and lote_obj.fecha_vencimiento < hoy
        ):
            raise StockInsuficienteError(
                f"El lote '{lote_obj.numero_lote}' está vencido ({lote_obj.fecha_vencimiento}) "
                "y no puede descargarse bajo estrategia FEFO."
            )
        if libre < cantidad:
            if not permitir_negativo:
                raise StockInsuficienteError(
                    f"Stock insuficiente en lote '{lote_obj.numero_lote}'. Libre: {libre}, solicitado: {cantidad}"
                )
            toma = min(max(Decimal("0"), libre), cantidad)
            if toma <= 0:
                return []
        else:
            toma = cantidad
        lote_obj.cantidad_disponible -= toma
        lote_obj.save(update_fields=["cantidad_disponible", "fecha_actualizacion"])
        MovimientoLote.objects.create(id_movimiento=movimiento, id_lote=lote_obj, cantidad=toma)
        return [(lote_obj, toma)]

    hoy = timezone.localdate()
    qs_base = LoteProducto.objects.select_for_update().filter(
        id_empresa=empresa,
        id_producto=producto,
        id_variante=variante,
        id_almacen=almacen_origen,
        activo=True,
        cantidad_disponible__gt=F("cantidad_reservada"),
    )
    es_fefo = getattr(producto, "estrategia_salida", "FIFO") == "FEFO"
    if es_fefo:
        qs = qs_base.filter(Q(fecha_vencimiento__isnull=True) | Q(fecha_vencimiento__gte=hoy)).order_by(
            F("fecha_vencimiento").asc(nulls_last=True), "fecha_creacion", "pk"
        )
    else:
        qs = qs_base.order_by("fecha_creacion", "pk")
    lotes = list(qs)
    total_libre = sum((it.cantidad_disponible - it.cantidad_reservada for it in lotes), Decimal("0"))
    if total_libre < cantidad and not permitir_negativo:
        if es_fefo and qs_base.filter(fecha_vencimiento__lt=hoy).exists():
            raise StockInsuficienteError(
                f"Stock vigente insuficiente en lotes de '{almacen_origen}' "
                f"(lotes vencidos excluidos por FEFO). Libre vigente: {total_libre}, solicitado: {cantidad}"
            )
        raise StockInsuficienteError(
            f"Stock insuficiente en lotes de '{almacen_origen}'. Libre: {total_libre}, solicitado: {cantidad}"
        )

    pendiente = cantidad
    consumidos: list[tuple[LoteProducto, Decimal]] = []
    for lote_obj in lotes:
        if pendiente <= 0:
            break
        libre = lote_obj.cantidad_disponible - lote_obj.cantidad_reservada
        toma = min(libre, pendiente)
        if toma <= 0:
            continue
        lote_obj.cantidad_disponible -= toma
        lote_obj.save(update_fields=["cantidad_disponible", "fecha_actualizacion"])
        MovimientoLote.objects.create(id_movimiento=movimiento, id_lote=lote_obj, cantidad=toma)
        consumidos.append((lote_obj, toma))
        pendiente -= toma
    return consumidos


def _acreditar_lote_destino_transferencia(
    *,
    empresa,
    producto,
    variante,
    almacen_destino,
    lote_origen: LoteProducto,
    cantidad: Decimal,
) -> LoteProducto:
    """Acredita la cantidad transferida en el lote equivalente del almacén destino."""
    lote_dest, _ = LoteProducto.objects.get_or_create(
        id_empresa=empresa,
        id_producto=producto,
        id_variante=variante,
        id_almacen=almacen_destino,
        numero_lote=lote_origen.numero_lote,
        defaults={
            "fecha_fabricacion": lote_origen.fecha_fabricacion,
            "fecha_vencimiento": lote_origen.fecha_vencimiento,
            "cantidad_disponible": Decimal("0"),
            "cantidad_reservada": Decimal("0"),
        },
    )
    lote_dest = LoteProducto.objects.select_for_update().get(pk=lote_dest.pk)
    lote_dest.cantidad_disponible += cantidad
    update_fields = ["cantidad_disponible", "fecha_actualizacion"]
    if not lote_dest.activo:
        lote_dest.activo = True
        update_fields.append("activo")
    if lote_dest.fecha_fabricacion is None and lote_origen.fecha_fabricacion is not None:
        lote_dest.fecha_fabricacion = lote_origen.fecha_fabricacion
        update_fields.append("fecha_fabricacion")
    if lote_dest.fecha_vencimiento is None and lote_origen.fecha_vencimiento is not None:
        lote_dest.fecha_vencimiento = lote_origen.fecha_vencimiento
        update_fields.append("fecha_vencimiento")
    lote_dest.save(update_fields=update_fields)
    return lote_dest


def _q4(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def convertir_a_unidad_base(
    empresa,
    producto,
    cantidad,
    unidad_medida=None,
    costo_unitario=None,
) -> tuple[Decimal, Decimal | None]:
    """
    Convierte `cantidad` (y `costo_unitario` equivalente) desde `unidad_medida`
    a `producto.id_unidad_medida_base` usando `ConversionUnidadMedida`.
    """
    cant = Decimal(str(cantidad))
    costo = Decimal(str(costo_unitario)) if costo_unitario is not None else None
    if unidad_medida is None or unidad_medida.pk == producto.id_unidad_medida_base_id:
        return cant, costo

    conv = ConversionUnidadMedida.objects.filter(
        id_empresa=empresa,
        id_producto=producto,
        id_unidad_origen=unidad_medida,
        id_unidad_destino_id=producto.id_unidad_medida_base_id,
        activo=True,
    ).first()
    if conv is not None:
        factor = Decimal(str(conv.factor_conversion))
    else:
        conv_inv = ConversionUnidadMedida.objects.filter(
            id_empresa=empresa,
            id_producto=producto,
            id_unidad_origen_id=producto.id_unidad_medida_base_id,
            id_unidad_destino=unidad_medida,
            activo=True,
        ).first()
        if conv_inv is None:
            raise MovimientoInvalidoError(
                f"No existe conversión de unidad de '{unidad_medida}' a unidad base "
                f"'{producto.id_unidad_medida_base}' para '{producto.nombre_producto}'."
            )
        factor_inv = Decimal(str(conv_inv.factor_conversion))
        if factor_inv <= Decimal("0"):
            raise MovimientoInvalidoError("Factor de conversión inválido (debe ser > 0).")
        factor = Decimal("1") / factor_inv

    if factor <= Decimal("0"):
        raise MovimientoInvalidoError("Factor de conversión inválido (debe ser > 0).")

    cant_base = _q4(cant * factor)
    costo_base = _q4(costo / factor) if costo is not None else None
    return cant_base, costo_base


def _procesar_seriales_movimiento(
    *,
    empresa,
    producto,
    tipo: str,
    cantidad: Decimal,
    almacen_origen,
    almacen_destino,
    movimiento: MovimientoInventario,
    seriales: list[str] | None,
    exigir_seriales: bool,
) -> None:
    """Registra o transiciona SerialProducto cuando hay seriales o el producto requiere serial."""
    limpios = [str(s).strip() for s in (seriales or []) if str(s).strip()]
    if len(limpios) != len(set(limpios)):
        raise MovimientoInvalidoError("Los números de serie no pueden repetirse.")

    obligatorio = bool(getattr(producto, "requiere_serial", False) or exigir_seriales)
    if obligatorio and not limpios:
        raise MovimientoInvalidoError(
            f"El producto '{producto.nombre_producto}' requiere trazabilidad por número de serie."
        )
    if obligatorio:
        qty_abs = abs(cantidad)
        if qty_abs != qty_abs.to_integral_value() or len(limpios) != int(qty_abs):
            raise MovimientoInvalidoError(
                f"Debe indicar exactamente {int(qty_abs)} número(s) de serie para '{producto.nombre_producto}'."
            )

    if not limpios:
        return

    es_entrada = tipo in TIPOS_ENTRADA or (tipo in TIPOS_AJUSTE and cantidad > 0)
    es_salida = tipo in TIPOS_SALIDA or (tipo in TIPOS_AJUSTE and cantidad < 0)

    if es_entrada:
        existentes = {
            s.numero_serie: s
            for s in SerialProducto.objects.select_for_update().filter(
                id_empresa=empresa,
                id_producto=producto,
                numero_serie__in=limpios,
            )
        }
        rec_id = movimiento.id_documento_origen if movimiento.nombre_modelo_origen == "RecepcionMercancia" else None
        for sn in limpios:
            ex = existentes.get(sn)
            if ex is not None:
                if ex.estado in ("DISPONIBLE", "RESERVADO"):
                    raise MovimientoInvalidoError(f"El número de serie '{sn}' ya está registrado y disponible.")
                ex.estado = "DISPONIBLE"
                ex.id_almacen = almacen_destino
                ex.id_lote = movimiento.id_lote
                if rec_id is not None:
                    ex.id_recepcion_id = rec_id
                ex.save(update_fields=["estado", "id_almacen", "id_lote", "id_recepcion", "fecha_actualizacion"])
            else:
                SerialProducto.objects.create(
                    id_empresa=empresa,
                    id_producto=producto,
                    id_almacen=almacen_destino,
                    id_lote=movimiento.id_lote,
                    numero_serie=sn,
                    estado="DISPONIBLE",
                    id_recepcion_id=rec_id,
                )
    elif es_salida or tipo in TIPOS_TRANSFERENCIA:
        alm_check = almacen_destino if tipo in TIPOS_AJUSTE else almacen_origen
        encontrados = {
            s.numero_serie: s
            for s in SerialProducto.objects.select_for_update().filter(
                id_empresa=empresa,
                id_producto=producto,
                numero_serie__in=limpios,
            )
        }
        faltantes = [sn for sn in limpios if sn not in encontrados]
        if faltantes:
            raise MovimientoInvalidoError(
                f"Serial(es) no encontrado(s) para '{producto.nombre_producto}': {', '.join(faltantes)}."
            )
        for sn in limpios:
            ser_obj = encontrados[sn]
            if ser_obj.estado not in ("DISPONIBLE", "RESERVADO"):
                raise MovimientoInvalidoError(
                    f"El serial '{sn}' no está disponible (estado actual: {ser_obj.estado})."
                )
            if alm_check is not None and ser_obj.id_almacen_id is not None and ser_obj.id_almacen_id != alm_check.pk:
                raise MovimientoInvalidoError(
                    f"El serial '{sn}' pertenece al almacén '{ser_obj.id_almacen}', no a '{alm_check}'."
                )
            if tipo in TIPOS_TRANSFERENCIA:
                ser_obj.id_almacen = almacen_destino
                ser_obj.estado = "DISPONIBLE"
                ser_obj.save(update_fields=["id_almacen", "estado", "fecha_actualizacion"])
            elif tipo == "DESPACHO_VENTA":
                ser_obj.estado = "VENDIDO"
                ser_obj.id_almacen = None
                if movimiento.nombre_modelo_origen == "NotaVenta":
                    ser_obj.id_venta_id = movimiento.id_documento_origen
                ser_obj.save(update_fields=["estado", "id_almacen", "id_venta", "fecha_actualizacion"])
            else:
                ser_obj.estado = "BAJA"
                ser_obj.id_almacen = None
                ser_obj.save(update_fields=["estado", "id_almacen", "fecha_actualizacion"])


# ── Función principal ─────────────────────────────────────────────────────────


@transaction.atomic
def registrar_movimiento(
    *,
    empresa,
    fecha_hora_movimiento,
    tipo_movimiento: str,
    producto,
    variante=None,
    cantidad,
    almacen_origen=None,
    almacen_destino=None,
    costo_unitario=None,
    documento_origen_id=None,
    nombre_modelo_origen=None,
    usuario,
    observaciones=None,
    permitir_negativo: bool = False,
    lote=None,
    fecha_fabricacion=None,
    fecha_vencimiento=None,
    unidad_medida=None,
    seriales: list[str] | None = None,
    exigir_seriales: bool = False,
    ambito: str = "FISCAL",
    generar_asiento_cogs: bool = True,
) -> MovimientoInventario:
    """
    Crea un MovimientoInventario y actualiza StockActual de forma atómica.

    Reglas de validación:
      ENTRADA / RECEPCION_COMPRA       → requiere almacen_destino
      SALIDA / DESPACHO_VENTA /
        CONSUMO_PRODUCCION             → requiere almacen_origen
      TRANSFERENCIA                    → requiere ambos; origen ≠ destino
      AJUSTE                           → requiere almacen_destino;
                                         cantidad puede ser negativa (reducción)
    """
    tipo = tipo_movimiento
    cantidad = Decimal(str(cantidad))
    if isinstance(lote, str):
        lote = lote.strip() or None

    if unidad_medida is not None and unidad_medida.pk != producto.id_unidad_medida_base_id:
        cantidad, costo_unitario = convertir_a_unidad_base(empresa, producto, cantidad, unidad_medida, costo_unitario)

    # ── Validaciones de presencia de almacén ─────────────────────────────────
    if tipo in TIPOS_ENTRADA:
        if not almacen_destino:
            raise MovimientoInvalidoError(f"El tipo '{tipo}' requiere id_almacen_destino.")
    elif tipo in TIPOS_SALIDA:
        if not almacen_origen:
            raise MovimientoInvalidoError(f"El tipo '{tipo}' requiere id_almacen_origen.")
    elif tipo in TIPOS_TRANSFERENCIA:
        if not almacen_origen or not almacen_destino:
            raise MovimientoInvalidoError("TRANSFERENCIA requiere id_almacen_origen e id_almacen_destino.")
        if almacen_origen == almacen_destino:
            raise MovimientoInvalidoError("El almacén de origen y destino deben ser distintos.")
    elif tipo in TIPOS_AJUSTE:
        if not almacen_destino:
            raise MovimientoInvalidoError("AJUSTE requiere id_almacen_destino.")
    elif tipo in TIPOS_INFORMATIVO:
        # Tipos informativos no requieren almacén; solo registran el evento.
        pass
    else:
        raise MovimientoInvalidoError(f"Tipo de movimiento desconocido: '{tipo}'.")

    if tipo not in TIPOS_AJUSTE and cantidad <= 0:
        raise MovimientoInvalidoError("La cantidad debe ser mayor a cero.")

    # ── Validar documento origen para salidas controladas (M5) ───────────────
    if tipo in TIPOS_SALIDA_CONTROLADA:
        if not documento_origen_id:
            raise MovimientoInvalidoError(f"El tipo '{tipo}' requiere un documento_origen_id (RequisicionInterna).")
        from .models import RequisicionInterna

        try:
            req = RequisicionInterna.objects.select_for_update().get(
                id_requisicion=documento_origen_id, id_empresa=empresa
            )
        except RequisicionInterna.DoesNotExist:
            raise MovimientoInvalidoError(f"RequisicionInterna '{documento_origen_id}' no existe.")
        if req.estado != "APROBADA":
            raise MovimientoInvalidoError(
                f"La requisición debe estar APROBADA para despachar. Estado actual: {req.estado}"
            )

    # ── M5-T3: Validar documento de venta para DESPACHO_VENTA ────────────────
    if tipo in TIPOS_DESPACHO_VENTA:
        if not documento_origen_id:
            raise MovimientoInvalidoError(
                "DESPACHO_VENTA requiere un documento_origen_id (NotaVenta o FacturaFiscal)."
            )
        from apps.ventas.models import FacturaFiscal, NotaVenta

        nota = NotaVenta.objects.filter(id_nota_venta=documento_origen_id, id_empresa=empresa).first()
        factura = FacturaFiscal.objects.filter(id_factura=documento_origen_id, id_empresa=empresa).first()

        if not nota and not factura:
            raise MovimientoInvalidoError(
                f"El documento_origen_id '{documento_origen_id}' no corresponde a ninguna "
                "NotaVenta o FacturaFiscal activa en esta empresa."
            )

        # Validar estado del documento de venta.
        # NotaVenta pasa a ENTREGADA DESPUÉS del movimiento (ver entregar_nota_venta en services.py),
        # por lo que el estado válido para DESPACHO_VENTA es BORRADOR.
        # ENTREGADA/FACTURADA/ANULADA indican que el documento ya fue procesado.
        _estados_validos_nota = {
            "BORRADOR",
            "CONFIRMADA",
            "APROBADA",
            "PENDIENTE_DESPACHO",
            "PARCIALMENTE_ENTREGADA",
        }
        if nota and nota.estado not in _estados_validos_nota:
            raise MovimientoInvalidoError(
                f"La NotaVenta no puede ser despachada en estado {nota.estado!r}. "
                f"Estados válidos: {sorted(_estados_validos_nota)}"
            )
        if factura and factura.estado not in ("EMITIDA", "PENDIENTE_DESPACHO"):
            raise MovimientoInvalidoError(
                f"La FacturaFiscal debe estar en estado EMITIDA para hacer un despacho. "
                f"Estado actual: {factura.estado}"
            )

    # ── M5-T3: Advertencia para AJUSTE sin justificante ──────────────────────
    if tipo in TIPOS_AJUSTE_CONTROLADO and not documento_origen_id:
        import logging as _logging

        _logging.getLogger(__name__).warning(
            "AJUSTE de inventario registrado sin documento_origen_id. "
            "Se recomienda referenciar una autorización o justificante. "
            "Empresa=%s Producto=%s Cantidad=%s",
            empresa,
            producto,
            cantidad,
        )

    # ── Capturar stock previo para costo promedio ponderado ───────────────────
    stock_prev_empresa = Decimal("0")
    if tipo in TIPOS_ENTRADA or (tipo in TIPOS_AJUSTE and cantidad > 0):
        agg_prev = StockActual.objects.filter(id_empresa=empresa, id_producto=producto).aggregate(
            t=Sum("cantidad_disponible")
        )["t"]
        stock_prev_empresa = max(Decimal("0"), Decimal(str(agg_prev or 0)))

    # ── Persistir movimiento ──────────────────────────────────────────────────
    movimiento = MovimientoInventario.objects.create(
        id_empresa=empresa,
        fecha_hora_movimiento=fecha_hora_movimiento,
        tipo_movimiento=tipo,
        id_producto=producto,
        id_variante=variante,
        cantidad=cantidad,
        id_almacen_origen=almacen_origen,
        id_almacen_destino=almacen_destino,
        costo_unitario_movimiento=costo_unitario,
        id_documento_origen=documento_origen_id,
        nombre_modelo_origen=nombre_modelo_origen,
        id_usuario_registro=usuario,
        id_unidad_medida=unidad_medida,
        observaciones=observaciones,
        ambito=ambito,
    )

    # ── Actualizar StockActual ────────────────────────────────────────────────
    if tipo in TIPOS_ENTRADA:
        _actualizar_stock(empresa, producto, variante, almacen_destino, cantidad)

    elif tipo in TIPOS_SALIDA:
        _actualizar_stock(
            empresa,
            producto,
            variante,
            almacen_origen,
            -cantidad,
            permitir_negativo=permitir_negativo,
        )

    elif tipo in TIPOS_TRANSFERENCIA:
        _actualizar_stock(
            empresa,
            producto,
            variante,
            almacen_origen,
            -cantidad,
            permitir_negativo=permitir_negativo,
        )
        _actualizar_stock(empresa, producto, variante, almacen_destino, cantidad)

    elif tipo in TIPOS_AJUSTE:
        _actualizar_stock(
            empresa,
            producto,
            variante,
            almacen_destino,
            cantidad,
            permitir_negativo=permitir_negativo,
        )

    # TIPOS_INFORMATIVO (RESERVA_VENTA, TRANSFERENCIA_UBICACION): solo registran el evento.

    # ── Trazabilidad de Lotes opt-in (maneja_lotes=True) ──────────────────────
    if getattr(producto, "maneja_lotes", False) and tipo not in TIPOS_INFORMATIVO:
        if tipo in TIPOS_ENTRADA:
            lote_obj = _resolver_y_acreditar_lote(
                empresa=empresa,
                producto=producto,
                variante=variante,
                almacen_destino=almacen_destino,
                cantidad=cantidad,
                lote=lote,
                fecha_fabricacion=fecha_fabricacion,
                fecha_vencimiento=fecha_vencimiento,
                movimiento=movimiento,
            )
            movimiento.id_lote = lote_obj
            movimiento.save(update_fields=["id_lote"])
        elif tipo in TIPOS_SALIDA:
            consumidos = _descontar_lotes(
                empresa=empresa,
                producto=producto,
                variante=variante,
                almacen_origen=almacen_origen,
                cantidad=cantidad,
                lote=lote,
                permitir_negativo=permitir_negativo,
                movimiento=movimiento,
            )
            if consumidos:
                movimiento.id_lote = consumidos[0][0]
                movimiento.save(update_fields=["id_lote"])
        elif tipo in TIPOS_TRANSFERENCIA:
            consumidos = _descontar_lotes(
                empresa=empresa,
                producto=producto,
                variante=variante,
                almacen_origen=almacen_origen,
                cantidad=cantidad,
                lote=lote,
                permitir_negativo=permitir_negativo,
                movimiento=movimiento,
            )
            for lote_orig, qty_lote in consumidos:
                _acreditar_lote_destino_transferencia(
                    empresa=empresa,
                    producto=producto,
                    variante=variante,
                    almacen_destino=almacen_destino,
                    lote_origen=lote_orig,
                    cantidad=qty_lote,
                )
            if consumidos:
                movimiento.id_lote = consumidos[0][0]
                movimiento.save(update_fields=["id_lote"])
        elif tipo in TIPOS_AJUSTE:
            if cantidad > 0:
                lote_obj = _resolver_y_acreditar_lote(
                    empresa=empresa,
                    producto=producto,
                    variante=variante,
                    almacen_destino=almacen_destino,
                    cantidad=cantidad,
                    lote=lote,
                    fecha_fabricacion=fecha_fabricacion,
                    fecha_vencimiento=fecha_vencimiento,
                    movimiento=movimiento,
                )
                movimiento.id_lote = lote_obj
                movimiento.save(update_fields=["id_lote"])
            elif cantidad < 0:
                consumidos = _descontar_lotes(
                    empresa=empresa,
                    producto=producto,
                    variante=variante,
                    almacen_origen=almacen_destino,
                    cantidad=abs(cantidad),
                    lote=lote,
                    permitir_negativo=permitir_negativo,
                    movimiento=movimiento,
                )
                if consumidos:
                    movimiento.id_lote = consumidos[0][0]
                    movimiento.save(update_fields=["id_lote"])

    # ── Valoración de inventario (FIFO / Promedio) ────────────────────────────
    # Crea los registros ValoracionInventario. Para las salidas sin costo
    # explícito, fija costo_unitario_movimiento con el costo calculado (kardex).
    # `valoracion_salida.valor_total` es la fuente de verdad del monto del asiento.
    valoracion_salida = None
    if tipo not in TIPOS_INFORMATIVO:
        from .valuation import valorar_movimiento

        valoracion_salida = valorar_movimiento(movimiento)
        if valoracion_salida is not None and movimiento.costo_unitario_movimiento is None:
            movimiento.costo_unitario_movimiento = valoracion_salida.costo_unitario
            movimiento.save(update_fields=["costo_unitario_movimiento"])

    # ── Costo promedio ponderado en entradas ──────────────────────────────────
    if (tipo in TIPOS_ENTRADA or (tipo in TIPOS_AJUSTE and cantidad > 0)) and cantidad > 0:
        costo_in = (
            Decimal(str(movimiento.costo_unitario_movimiento))
            if movimiento.costo_unitario_movimiento is not None
            else Decimal(str(producto.costo_promedio or 0))
        )
        denom = stock_prev_empresa + cantidad
        if denom > Decimal("0") and costo_in >= Decimal("0"):
            prod_locked = Producto.objects.select_for_update().get(pk=producto.pk)
            costo_prev = Decimal(str(prod_locked.costo_promedio or 0))
            nuevo_prom = _q4((stock_prev_empresa * costo_prev + cantidad * costo_in) / denom)
            prod_locked.costo_promedio = nuevo_prom
            prod_locked.save(update_fields=["costo_promedio", "fecha_actualizacion"])
            producto.costo_promedio = nuevo_prom

    # ── Trazabilidad por Serial (SerialProducto) ──────────────────────────────
    if tipo not in TIPOS_INFORMATIVO:
        _procesar_seriales_movimiento(
            empresa=empresa,
            producto=producto,
            tipo=tipo,
            cantidad=cantidad,
            almacen_origen=almacen_origen,
            almacen_destino=almacen_destino,
            movimiento=movimiento,
            seriales=seriales,
            exigir_seriales=exigir_seriales,
        )

    # ── M5-T4: Asiento contable para ajustes de inventario (R-CODE-11) ──────
    # El monto del asiento = valoración real del movimiento. Para ajustes de
    # salida se toma valor_total (exacto); para ajustes de entrada con costo
    # explícito, monto_total (cantidad × costo). Sin costo → monto 0 → sin asiento.
    monto_asiento = valoracion_salida.valor_total if valoracion_salida is not None else movimiento.monto_total
    if tipo in TIPOS_AJUSTE and monto_asiento > 0:
        # BUG-NEW-1 + A1-P0-05: R-CODE-11 centralizado. Cuando cantidad < 0 (merma/faltante),
        # invertir cuenta_debe y cuenta_haber para acreditar Inventario (1.1.04) y debitar Gasto/Costo (5.1.02).
        from apps.contabilidad.services import generar_asiento_o_fallar

        generar_asiento_o_fallar(
            "AJUSTE_INVENTARIO",
            movimiento,
            empresa,
            monto=monto_asiento,
            usuario=usuario,
            invertir=(cantidad < Decimal("0")),
        )

    # ── Costo de ventas (COGS) al despachar una venta (R-CODE-11) ────────────
    # Inventario perpetuo: la salida física de un DESPACHO_VENTA descarga el
    # inventario contra Costo de Ventas (DR Costo de Ventas / CR Inventario),
    # valuado al costo real del movimiento (valor_total de la valoración FIFO/
    # Promedio). El asiento de ingresos (DR CxC / CR Ingresos) lo genera el flujo
    # de ventas por separado. Best-effort: si no hay mapeo COSTO_VENTA y la
    # empresa no exige contabilidad, se omite; si la exige, revierte la entrega.
    if (
        generar_asiento_cogs
        and tipo in TIPOS_DESPACHO_VENTA
        and valoracion_salida is not None
        and valoracion_salida.valor_total > 0
    ):
        from apps.contabilidad.services import generar_asiento_o_fallar

        generar_asiento_o_fallar(
            "COSTO_VENTA", movimiento, empresa, monto=valoracion_salida.valor_total, usuario=usuario
        )

    return movimiento


# ── despachar_requisicion_interna (M5) ───────────────────────────────────────


class RequisicionError(Exception):
    pass


@transaction.atomic
def aprobar_requisicion(requisicion, aprobado_por) -> None:
    """
    Aprueba una RequisicionInterna en estado BORRADOR.
    Solo cambia el estado; no mueve stock.
    """
    from datetime import date

    from .models import RequisicionInterna

    requisicion = RequisicionInterna.objects.select_for_update().get(pk=requisicion.pk)
    if requisicion.estado != "BORRADOR":
        raise RequisicionError(f"Solo se aprueban requisiciones en BORRADOR. Estado: {requisicion.estado}")
    requisicion.estado = "APROBADA"
    requisicion.aprobado_por = aprobado_por
    requisicion.fecha_aprobacion = date.today()
    requisicion.save(update_fields=["estado", "aprobado_por", "fecha_aprobacion"])


@transaction.atomic
def cancelar_requisicion(requisicion) -> None:
    """Cancela una RequisicionInterna en estado BORRADOR o APROBADA."""
    from .models import RequisicionInterna

    requisicion = RequisicionInterna.objects.select_for_update().get(pk=requisicion.pk)
    if requisicion.estado not in ("BORRADOR", "APROBADA"):
        raise RequisicionError(f"No se puede cancelar una requisición en estado {requisicion.estado}.")
    requisicion.estado = "CANCELADA"
    requisicion.save(update_fields=["estado"])


@transaction.atomic
def despachar_requisicion_interna(requisicion, usuario) -> list:
    """
    Despacha una RequisicionInterna APROBADA:
      - Por cada línea crea un MovimientoInventario tipo SALIDA_INTERNA.
      - Actualiza cantidad_despachada en cada DetalleRequisicion.
      - Transiciona la requisición a DESPACHADA.

    Returns:
        Lista de MovimientoInventario creados.
    """
    from django.utils import timezone

    from .models import RequisicionInterna

    requisicion = RequisicionInterna.objects.select_for_update().get(pk=requisicion.pk)
    if requisicion.estado != "APROBADA":
        raise RequisicionError(f"Solo se despachan requisiciones APROBADAS. Estado: {requisicion.estado}")

    detalles = list(requisicion.detalles.select_related("id_producto", "id_variante"))
    if not detalles:
        raise RequisicionError("La requisición no tiene líneas de detalle.")

    movimientos = []
    for detalle in detalles:
        try:
            mov = registrar_movimiento(
                empresa=requisicion.id_empresa,
                fecha_hora_movimiento=timezone.now(),
                tipo_movimiento="SALIDA_INTERNA",
                producto=detalle.id_producto,
                variante=detalle.id_variante,
                cantidad=detalle.cantidad_solicitada,
                almacen_origen=requisicion.id_almacen_origen,
                documento_origen_id=requisicion.id_requisicion,
                nombre_modelo_origen="RequisicionInterna",
                usuario=usuario,
                observaciones=f"Despacho requisición {requisicion.numero_requisicion}",
            )
        except (StockInsuficienteError, MovimientoInvalidoError) as exc:
            raise RequisicionError(str(exc)) from exc

        detalle.cantidad_despachada = detalle.cantidad_solicitada
        detalle.save(update_fields=["cantidad_despachada"])
        movimientos.append(mov)

    requisicion.estado = "DESPACHADA"
    requisicion.save(update_fields=["estado"])

    return movimientos


def resolver_iva_venta_producto(
    producto: Any,
    empresa: Any = None,
    *,
    cfg_fiscal: Any = None,
    cfg_fiscal_loaded: bool = False,
    tasa_general_iva: Decimal | None = None,
) -> tuple[bool, Decimal]:
    """Resuelve ``(aplica_iva, alicuota_iva)`` de venta de un producto para catálogo y POS offline."""
    from apps.fiscal.models import ConfiguracionFiscalEmpresa, TasaIVAEmpresa

    cero = Decimal("0.00")
    dos_dec = Decimal("0.01")

    if getattr(producto, "id_configuracion_impuesto_venta_default_id", None):
        cfg_imp = getattr(producto, "id_configuracion_impuesto_venta_default", None)
        if cfg_imp is not None and cfg_imp.activo and cfg_imp.aplica_en_venta and cfg_imp.impuesto.activo:
            alic = Decimal(str(cfg_imp.impuesto.alicuota or "0")).quantize(dos_dec, rounding=ROUND_HALF_UP)
            return (alic > cero, alic)
        return (False, cero)

    doc_json = getattr(producto, "documento_json", None) or {}
    if not isinstance(doc_json, dict):
        doc_json = {}
    tipo_iva_raw = str(getattr(producto, "tipo_iva", "") or doc_json.get("tipo_iva") or "").strip().upper()
    es_exento = bool(
        getattr(producto, "exento_iva", False)
        or doc_json.get("exento_iva") is True
        or doc_json.get("aplica_iva") is False
        or tipo_iva_raw == "EXENTO"
    )
    if es_exento:
        return (False, cero)

    if doc_json.get("alicuota_iva") is not None:
        alic_doc = Decimal(str(doc_json["alicuota_iva"])).quantize(dos_dec, rounding=ROUND_HALF_UP)
        return (alic_doc > cero, max(cero, alic_doc))

    emp = empresa or getattr(producto, "id_empresa", None)
    if not cfg_fiscal_loaded and cfg_fiscal is None and emp is not None:
        cfg_fiscal = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=emp).first()

    if cfg_fiscal is not None:
        contribuyente = bool(cfg_fiscal.contribuyente_iva)
    else:
        pais_iso = str(getattr(emp, "pais_codigo_iso", "VE") or "VE").strip().upper()
        contribuyente = pais_iso == "VE"

    if not contribuyente:
        return (False, cero)

    if tasa_general_iva is None and emp is not None:
        tipo_tasa = tipo_iva_raw if tipo_iva_raw in ("GENERAL", "REDUCIDO", "ADICIONAL") else "GENERAL"
        fila_tasa = TasaIVAEmpresa.objects.filter(id_empresa=emp, tipo=tipo_tasa, activo=True).first()
        if fila_tasa is not None:
            raw_t = Decimal(str(fila_tasa.tasa or "0"))
            tasa_general_iva = (raw_t * Decimal("100") if raw_t <= Decimal("1") else raw_t).quantize(
                dos_dec, rounding=ROUND_HALF_UP
            )

    alic_final = (tasa_general_iva if tasa_general_iva is not None else Decimal("16.00")).quantize(
        dos_dec, rounding=ROUND_HALF_UP
    )
    return (alic_final > cero, alic_final)
