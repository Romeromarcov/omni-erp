"""
Lógica de negocio del ciclo de compras (R-CODE-11 en recepción y factura).

Flujo:
  aprobar_orden_compra()      → OC pasa a APROBADA
  registrar_recepcion()       → RecepcionMercancia + MovimientoInventario(RECEPCION_COMPRA)
                                + CuentaPorPagar + AsientoContable(RECEPCION_MERCANCIA)
  registrar_factura_compra()  → FacturaCompra + AsientoContable(FACTURA_COMPRA)
"""

from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date

from apps.contabilidad.services import AsientoError, generar_asiento_o_fallar
from apps.core.base_models import resolver_ambito_documento
from apps.inventario.services import MovimientoInvalidoError, StockInsuficienteError, registrar_movimiento


# ── Excepción de dominio ──────────────────────────────────────────────────────


class CompraError(Exception):
    pass


# ── aprobar_orden_compra ──────────────────────────────────────────────────────


def aprobar_orden_compra(orden_compra, usuario) -> None:
    """
    Cambia el estado de la OC de BORRADOR/ENVIADA a APROBADA.

    Reglas de aprobación configurables (T03): si el monto de la OC supera el
    umbral del tenant (``gestion_aprobaciones`` tipo ``ORDEN_COMPRA``), la
    aprobación directa se bloquea hasta que la SolicitudAprobacion quede APROBADA.
    Se crea/recupera la solicitud para que un aprobador la resuelva.

    El gate de aprobación NO se envuelve en una transacción junto al ``raise``:
    ``crear_solicitud`` confirma su propia ``@transaction.atomic`` y luego se
    propaga ``CompraError``, de modo que la solicitud persiste (si estuviera en
    la misma atomic, el raise la revertiría).
    """
    if orden_compra.estado not in ("BORRADOR", "ENVIADA"):
        raise CompraError(f"Solo se aprueban órdenes en BORRADOR o ENVIADA. Estado actual: {orden_compra.estado}")

    no_comprables = [
        det.id_producto.nombre_producto
        for det in orden_compra.detalles.select_related("id_producto")
        if not getattr(det.id_producto, "es_comprable", True)
    ]
    if no_comprables:
        raise CompraError(
            "Productos no comprables que no pueden incluirse en una orden: " + ", ".join(no_comprables) + "."
        )

    from django.db.models import Sum

    from apps.gestion_aprobaciones.services import (
        crear_solicitud,
        esta_aprobada,
        requiere_aprobacion,
    )

    empresa = orden_compra.id_empresa
    # OrdenCompra no almacena total: se suma el subtotal de sus líneas.
    monto = orden_compra.detalles.aggregate(t=Sum("subtotal"))["t"] or Decimal("0")
    if requiere_aprobacion(empresa, "ORDEN_COMPRA", monto) and not esta_aprobada(
        orden_compra, monto_minimo_aprobado=monto
    ):
        crear_solicitud(orden_compra, empresa, usuario, "ORDEN_COMPRA", monto)
        raise CompraError(
            "La orden supera el umbral y requiere aprobación. Se registró la "
            "solicitud; un aprobador debe resolverla antes de aprobar la orden."
        )

    with transaction.atomic():
        orden_compra.estado = "APROBADA"
        orden_compra.save(update_fields=["estado"])


# ── registrar_recepcion ───────────────────────────────────────────────────────


@transaction.atomic
def registrar_recepcion(orden_compra, almacen, usuario, items: list[dict]) -> dict:
    """
    Registra la recepción de mercancía para una OC aprobada.

    Args:
        orden_compra: Instancia OrdenCompra en estado APROBADA.
        almacen:      Instancia Almacen destino de la mercancía.
        usuario:      Instancia Usuarios que registra.
        items:        Lista de dicts con keys: producto, cantidad, costo_unitario.
                      Ejemplo: [{"producto": <Producto>, "cantidad": 10, "costo_unitario": "25.00"}]

    Returns:
        {"recepcion": RecepcionMercancia, "movimientos": [...], "cxp": CuentaPorPagar, "asiento": AsientoContable}
    """
    from apps.compras.models import DetalleRecepcionMercancia, OrdenCompra, RecepcionMercancia
    from apps.cuentas_por_pagar.models import CuentaPorPagar

    orden_compra = OrdenCompra.objects.select_for_update().get(pk=orden_compra.pk)
    if orden_compra.estado != "APROBADA":
        raise CompraError(f"Solo se puede recepcionar contra una OC APROBADA. Estado: {orden_compra.estado}")
    if not items:
        raise CompraError("Debe especificar al menos un ítem para recepcionar.")

    empresa = orden_compra.id_empresa
    fecha_recepcion = timezone.now().date()
    ambito = resolver_ambito_documento(orden_compra)

    # Enforcement de cierre de período fiscal: la recepción fiscal postea en
    # contabilidad fiscal; una compra GERENCIAL opera fuera de libros fiscales.
    if ambito == "FISCAL":
        from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

        try:
            validar_periodo_abierto(empresa, fecha_recepcion)
        except PeriodoCerradoError as exc:
            raise CompraError(str(exc)) from exc

    parsed_items = []
    monto_total = Decimal("0")
    for it in items:
        raw_cant = it.get("cantidad")
        raw_costo = it.get("costo_unitario", "0")
        if raw_cant is None or isinstance(raw_cant, bool):
            raise CompraError("Cantidad inválida en ítem de recepción.")
        if raw_costo is None or isinstance(raw_costo, bool):
            raise CompraError("Costo unitario inválido en ítem de recepción.")
        try:
            cantidad = Decimal(str(raw_cant).strip())
            costo_u = Decimal(str(raw_costo).strip())
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise CompraError("Cantidad y costo unitario deben ser valores numéricos válidos.") from exc
        if cantidad <= 0:
            raise CompraError("La cantidad recibida debe ser mayor a cero.")
        if costo_u < 0:
            raise CompraError("El costo unitario no puede ser negativo.")

        raw_seriales = it.get("seriales")
        if raw_seriales is None:
            raw_seriales = []
        if not isinstance(raw_seriales, list):
            raise CompraError("El campo seriales debe ser una lista de códigos.")
        seriales = [str(s).strip() for s in raw_seriales if str(s).strip()]
        if len(seriales) != len(set(seriales)):
            raise CompraError("Los seriales en una línea de recepción no pueden repetirse.")

        monto_total += cantidad * costo_u
        parsed_items.append((it, cantidad, costo_u, seriales))

    recepcion = RecepcionMercancia.objects.create(
        id_empresa=empresa,
        id_orden_compra=orden_compra,
        fecha_recepcion=fecha_recepcion,
        monto_total=monto_total,
        ambito=ambito,
    )

    movimientos = []
    for it, cantidad, costo_u, seriales in parsed_items:
        producto = it["producto"]
        subtotal = cantidad * costo_u

        DetalleRecepcionMercancia.objects.create(
            id_recepcion=recepcion,
            id_producto=producto,
            cantidad_recibida=cantidad,
            costo_unitario=costo_u,
            subtotal=subtotal,
        )

        if getattr(producto, "tipo_producto", None) == "SERVICIO":
            continue

        obs_extra = f" | Seriales: {', '.join(seriales)}" if seriales else ""

        try:
            mov = registrar_movimiento(
                empresa=empresa,
                fecha_hora_movimiento=timezone.now(),
                tipo_movimiento="RECEPCION_COMPRA",
                producto=producto,
                cantidad=cantidad,
                almacen_destino=almacen,
                costo_unitario=costo_u,
                documento_origen_id=recepcion.id_recepcion,
                nombre_modelo_origen="RecepcionMercancia",
                usuario=usuario,
                observaciones=f"Recepción OC {orden_compra.numero_orden}{obs_extra}",
                lote=(it.get("numero_lote") or it.get("lote") or "").strip() or None,
                fecha_fabricacion=it.get("fecha_fabricacion"),
                fecha_vencimiento=it.get("fecha_vencimiento"),
                ambito=ambito,
            )
        except (StockInsuficienteError, MovimientoInvalidoError) as exc:
            raise CompraError(str(exc)) from exc
        movimientos.append(mov)

    from django.db.models import Sum

    from apps.compras.models import DetalleOrdenCompra

    orden_cerrada = False
    detalles_oc = list(
        DetalleOrdenCompra.objects.filter(id_orden_compra=orden_compra)
        .values("id_producto")
        .annotate(ord=Sum("cantidad"))
    )
    if detalles_oc:
        recibidos_map = {
            row["id_producto"]: Decimal(str(row["rec"] or 0))
            for row in DetalleRecepcionMercancia.objects.filter(id_recepcion__id_orden_compra=orden_compra)
            .values("id_producto")
            .annotate(rec=Sum("cantidad_recibida"))
        }
        if all(recibidos_map.get(d["id_producto"], Decimal("0")) >= Decimal(str(d["ord"] or 0)) for d in detalles_oc):
            orden_compra.estado = "CERRADA"
            orden_compra.save(update_fields=["estado"])
            orden_cerrada = True

    dias_pago = getattr(orden_compra.id_proveedor, "dias_pago", None) or 30
    cxp = CuentaPorPagar.objects.create(
        id_empresa=empresa,
        id_proveedor=orden_compra.id_proveedor,
        id_factura_compra_id=None,  # se enlazará cuando llegue la factura
        id_recepcion=recepcion,  # ancla para re-vincular la factura después
        monto_total=monto_total,
        monto_pendiente=monto_total,
        fecha_emision=timezone.now().date(),
        fecha_vencimiento=timezone.now().date() + timedelta(days=dias_pago),
        estado="PENDIENTE",
        observaciones=f"Recepción OC {orden_compra.numero_orden}",
        documento_json={"ambito": ambito},
    )

    # H-BUG-1: R-CODE-11 centralizado. Si la empresa tiene contabilidad activa y
    # falta el mapeo, esto lanza AsientoError (la transacción revierte); si no,
    # continúa sin asiento. Cualquier AsientoError real también propaga.
    asiento = None
    try:
        asiento, _ = generar_asiento_o_fallar(
            "RECEPCION_MERCANCIA", recepcion, empresa, usuario=usuario, ambito=ambito
        )
    except AsientoError as exc:
        raise CompraError(f"Error generando asiento de recepción: {exc}") from exc

    return {
        "recepcion": recepcion,
        "movimientos": movimientos,
        "cxp": cxp,
        "asiento": asiento,
        "orden_cerrada": orden_cerrada,
    }


# ── registrar_factura_compra ──────────────────────────────────────────────────


@transaction.atomic
def registrar_factura_compra(
    recepcion,
    numero_factura: str,
    fecha_emision=None,
    usuario=None,
    ambito: str | None = None,
) -> dict:
    """
    Registra la factura del proveedor asociada a una recepción y genera el asiento (R-CODE-11).

    Returns:
        {"factura": FacturaCompra, "asiento": AsientoContable | None,
         "cxp": CuentaPorPagar | None}  # la CxP de la recepción, ya re-vinculada
    """
    from apps.compras.models import FacturaCompra

    empresa = recepcion.id_empresa
    if not fecha_emision:
        fecha = timezone.now().date()
    elif isinstance(fecha_emision, date):
        fecha = fecha_emision.date() if isinstance(fecha_emision, datetime) else fecha_emision
    elif isinstance(fecha_emision, str) and (parsed := parse_date(fecha_emision.strip())) is not None:
        fecha = parsed
    else:
        raise CompraError("fecha_emision debe ser una fecha válida en formato YYYY-MM-DD.")

    ambito_origen = resolver_ambito_documento(recepcion)
    ambito_raw = ambito_origen if ambito is None or ambito == "" else ambito
    ambito_eff = ambito_raw.strip().upper() if isinstance(ambito_raw, str) else ""
    if ambito_eff not in ("FISCAL", "GERENCIAL"):
        raise CompraError(f"Ámbito de factura inválido: {ambito!r}. Use 'FISCAL' o 'GERENCIAL'.")
    if ambito_origen == "GERENCIAL" and ambito_eff == "FISCAL":
        raise CompraError("No se puede emitir una factura de compra FISCAL sobre una recepción u orden GERENCIAL.")

    # Enforcement de cierre de período fiscal: la factura fiscal de compra
    # postea en contabilidad FISCAL; no se emite contra un período cerrado.
    if ambito_eff == "FISCAL":
        from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

        try:
            validar_periodo_abierto(empresa, fecha)
        except PeriodoCerradoError as exc:
            raise CompraError(str(exc)) from exc

    factura = FacturaCompra.objects.create(
        id_empresa=empresa,
        id_orden_compra=recepcion.id_orden_compra,
        id_proveedor=recepcion.id_orden_compra.id_proveedor,
        id_recepcion=recepcion,
        numero_factura=numero_factura,
        fecha_emision=fecha,
        monto_total=recepcion.monto_total,
        ambito=ambito_eff,
    )

    # Re-vincula la CxP nacida en la recepción a la factura recién registrada.
    # Se localiza por su ancla id_recepcion (multi-tenant: filtrada por empresa)
    # y solo si aún no estaba vinculada, para no pisar un enlace previo.
    from apps.cuentas_por_pagar.models import CuentaPorPagar

    cxp = CuentaPorPagar.objects.filter(
        id_empresa=empresa,
        id_recepcion=recepcion,
        id_factura_compra__isnull=True,
    ).first()
    if cxp is not None:
        cxp.id_factura_compra = factura
        cxp.save(update_fields=["id_factura_compra"])

    # H-BUG-1: R-CODE-11 centralizado (ver registrar_recepcion).
    asiento = None
    try:
        asiento, _ = generar_asiento_o_fallar("FACTURA_COMPRA", factura, empresa, usuario=usuario, ambito=ambito_eff)
    except AsientoError as exc:
        raise CompraError(f"Error generando asiento de factura compra: {exc}") from exc

    return {"factura": factura, "asiento": asiento, "cxp": cxp}
