"""
Lógica de negocio del ciclo de compras (R-CODE-11 en recepción y factura).

Flujo:
  aprobar_orden_compra()      → OC pasa a APROBADA
  registrar_recepcion()       → RecepcionMercancia + MovimientoInventario(RECEPCION_COMPRA)
                                + CuentaPorPagar + AsientoContable(RECEPCION_MERCANCIA)
  registrar_factura_compra()  → FacturaCompra + AsientoContable(FACTURA_COMPRA)
"""

from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.dateparse import parse_date

from apps.contabilidad.services import (
    AsientoError,
    _emitir_outbox_asiento_externo,
    contabilidad_habilitada,
    convertir_a_moneda_base_empresa,
    crear_asiento_compuesto,
    cuadrar_desglose_moneda_base,
    generar_asiento_o_fallar,
)
from apps.core.base_models import resolver_ambito_documento
from apps.inventario.services import (
    MovimientoInvalidoError,
    StockInsuficienteError,
    convertir_a_unidad_base,
    registrar_movimiento,
)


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


def _q4(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _parse_dec(raw_val, campo: str) -> Decimal:
    if raw_val is None or isinstance(raw_val, bool):
        raise CompraError(f"{campo} inválido: debe ser un valor numérico válido.")
    if isinstance(raw_val, Decimal):
        return raw_val
    try:
        return Decimal(str(raw_val).strip())
    except (InvalidOperation, ValueError, TypeError, AttributeError) as exc:
        raise CompraError(f"{campo} inválido: debe ser un valor numérico válido.") from exc


def _resolver_cuenta_iva_credito(empresa):
    from apps.contabilidad.models import MapeoContable, PlanCuentas

    for tipo_iva in ("FACTURA_COMPRA_IVA", "GASTO_IVA"):
        mapeo = (
            MapeoContable.objects.select_related("cuenta_debe")
            .filter(id_empresa=empresa, tipo_asiento=tipo_iva, activo=True)
            .first()
        )
        if mapeo is not None and mapeo.cuenta_debe.activo:
            return mapeo.cuenta_debe
    return PlanCuentas.objects.filter(
        id_empresa=empresa,
        codigo_cuenta="1.1.05",
        activo=True,
        es_imputable=True,
    ).first()


def _contabilizar_factura_compra(factura, empresa, usuario, ambito_eff: str):
    from apps.contabilidad.models import MapeoContable

    monto_iva = Decimal(str(getattr(factura, "monto_iva", 0) or 0))
    base = Decimal(str(getattr(factura, "base_imponible", 0) or 0))
    total = Decimal(str(factura.monto_total or 0))
    if base <= Decimal("0") and total > Decimal("0"):
        base = max(Decimal("0"), total - monto_iva)

    moneda_fac = getattr(factura, "id_moneda", None)
    tasa_fac = getattr(factura, "tasa_cambio", None)
    fecha_fac = getattr(factura, "fecha_emision", None)

    if monto_iva <= Decimal("0"):
        total_mb = convertir_a_moneda_base_empresa(
            total,
            moneda_fac,
            empresa,
            tasa_documento=tasa_fac,
            fecha=fecha_fac,
        )
        asiento, _ = generar_asiento_o_fallar(
            "FACTURA_COMPRA",
            factura,
            empresa,
            monto=total_mb,
            usuario=usuario,
            ambito=ambito_eff,
        )
        return asiento

    if not contabilidad_habilitada(empresa):
        _emitir_outbox_asiento_externo(
            empresa=empresa,
            tipo_asiento="FACTURA_COMPRA",
            documento=factura,
            monto=total,
            usuario=usuario,
            ambito=ambito_eff,
        )
        return None

    mapeo_fc = (
        MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
        .filter(id_empresa=empresa, tipo_asiento="FACTURA_COMPRA", activo=True)
        .first()
    )
    cuenta_iva = _resolver_cuenta_iva_credito(empresa)
    if mapeo_fc is None or cuenta_iva is None:
        if contabilidad_habilitada(empresa):
            raise CompraError(
                "Configure el Mapeo Contable FACTURA_COMPRA e IVA Crédito Fiscal antes de contabilizar factura con IVA."
            )
        return None

    base_q = convertir_a_moneda_base_empresa(
        base,
        moneda_fac,
        empresa,
        tasa_documento=tasa_fac,
        fecha=fecha_fac,
    )
    iva_q = convertir_a_moneda_base_empresa(
        monto_iva,
        moneda_fac,
        empresa,
        tasa_documento=tasa_fac,
        fecha=fecha_fac,
    )
    total_q = convertir_a_moneda_base_empresa(
        base + monto_iva,
        moneda_fac,
        empresa,
        tasa_documento=tasa_fac,
        fecha=fecha_fac,
    )
    total_q, base_q = cuadrar_desglose_moneda_base(total_q, base_q, iva_q)
    if total_q <= Decimal("0"):
        return None

    lineas = [
        {
            "cuenta": mapeo_fc.cuenta_debe,
            "debe": base_q,
            "haber": Decimal("0.00"),
            "descripcion_detalle": f"Base compra {factura.numero_factura}",
        },
        {
            "cuenta": cuenta_iva,
            "debe": iva_q,
            "haber": Decimal("0.00"),
            "descripcion_detalle": f"IVA Crédito Fiscal {factura.numero_factura}",
        },
        {
            "cuenta": mapeo_fc.cuenta_haber,
            "debe": Decimal("0.00"),
            "haber": total_q,
            "descripcion_detalle": f"CxP Factura Compra {factura.numero_factura}",
        },
    ]
    return crear_asiento_compuesto(
        empresa=empresa,
        fecha_asiento=factura.fecha_emision,
        documento=factura,
        tipo="FACTURA_COMPRA",
        diario=mapeo_fc.id_diario,
        ambito=ambito_eff,
        usuario=usuario,
        descripcion=f"Factura Compra {factura.numero_factura}",
        lineas=lineas,
    )


@transaction.atomic
def registrar_recepcion(
    orden_compra,
    almacen,
    usuario,
    items: list[dict],
    *,
    id_moneda=None,
    tasa_cambio: Decimal | None = None,
    alicuota_iva: Decimal | None = None,
    es_exento: bool = False,
) -> dict:
    """
    Registra la recepción de mercancía para una OC aprobada.

    Valida que no exista sobre-recepción por encima de las líneas de la OC,
    aplica conversión de unidad de medida si se especifica una unidad alterna,
    registra IVA/moneda y actualiza inventario, CxP y asiento contable.
    """
    from apps.compras.models import (
        DetalleOrdenCompra,
        DetalleRecepcionMercancia,
        OrdenCompra,
        RecepcionMercancia,
    )
    from apps.cuentas_por_pagar.models import CuentaPorPagar
    from apps.inventario.models import UnidadMedida

    if orden_compra is None:
        raise CompraError("Orden de compra requerida.")
    if not items or not isinstance(items, (list, tuple)):
        raise CompraError("Debe especificar al menos un ítem válido para recepcionar.")

    orden_compra = OrdenCompra.objects.select_for_update().get(pk=orden_compra.pk)
    if orden_compra.estado != "APROBADA":
        raise CompraError(f"Solo se puede recepcionar contra una OC APROBADA. Estado: {orden_compra.estado}")

    empresa = orden_compra.id_empresa
    if almacen is None or getattr(almacen, "id_empresa_id", None) != empresa.pk:
        raise CompraError("El almacén no pertenece a la empresa de la orden de compra.")
    fecha_recepcion = timezone.now().date()
    ambito = resolver_ambito_documento(orden_compra)

    if ambito == "FISCAL":
        from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

        try:
            validar_periodo_abierto(empresa, fecha_recepcion)
        except PeriodoCerradoError as exc:
            raise CompraError(str(exc)) from exc

    detalles_oc_list = list(
        DetalleOrdenCompra.objects.filter(id_orden_compra=orden_compra).select_related(
            "id_producto", "id_unidad_medida"
        )
    )
    ordenado_por_prod: dict = {}
    for det_oc in detalles_oc_list:
        qty_oc_base = Decimal(str(det_oc.cantidad))
        if det_oc.id_unidad_medida_id is not None:
            try:
                qty_oc_base, _ = convertir_a_unidad_base(
                    empresa, det_oc.id_producto, qty_oc_base, det_oc.id_unidad_medida
                )
            except MovimientoInvalidoError as exc:
                raise CompraError(str(exc)) from exc
        ordenado_por_prod[det_oc.id_producto_id] = (
            ordenado_por_prod.get(det_oc.id_producto_id, Decimal("0")) + qty_oc_base
        )

    recibido_prev_map = {
        row["id_producto"]: Decimal(str(row["rec"] or 0))
        for row in DetalleRecepcionMercancia.objects.filter(
            id_recepcion__id_orden_compra=orden_compra,
            id_recepcion__activo=True,
        )
        .values("id_producto")
        .annotate(rec=Sum("cantidad_recibida"))
    }
    acumulado_en_lote: dict = {}

    alicuota_header = (
        Decimal("0")
        if es_exento
        else _parse_dec(
            alicuota_iva if alicuota_iva is not None else (orden_compra.alicuota_iva or Decimal("0")),
            "alicuota_iva",
        )
    )
    if alicuota_header < 0:
        raise CompraError("La alícuota de IVA no puede ser negativa.")
    tasa_eff = _parse_dec(
        tasa_cambio if tasa_cambio is not None else (orden_compra.tasa_cambio or Decimal("1")),
        "tasa_cambio",
    )
    if tasa_eff <= 0:
        raise CompraError("La tasa de cambio de la recepción debe ser mayor a cero.")
    moneda_eff = id_moneda or orden_compra.id_moneda
    moneda_emp_id = getattr(moneda_eff, "empresa_id", None)
    if moneda_emp_id is None:
        moneda_emp_id = getattr(moneda_eff, "id_empresa_id", None)
    if moneda_eff is not None and moneda_emp_id not in (None, empresa.pk):
        raise CompraError("La moneda no pertenece a la empresa de la orden de compra.")

    parsed_items = []
    base_total = Decimal("0")
    iva_total = Decimal("0")
    for it in items:
        if not isinstance(it, dict):
            raise CompraError("Cada ítem de recepción debe ser un objeto válido.")
        producto = it.get("producto")
        if producto is None or getattr(producto, "id_empresa_id", None) != empresa.pk:
            raise CompraError("El producto de recepción es inválido o no pertenece a la empresa.")
        cantidad = _parse_dec(it.get("cantidad"), "cantidad")
        costo_u = _parse_dec(it.get("costo_unitario", "0"), "costo_unitario")
        if cantidad <= 0:
            raise CompraError("La cantidad recibida debe ser mayor a cero.")
        if costo_u < 0:
            raise CompraError("El costo unitario no puede ser negativo.")

        unidad_doc = it.get("unidad_medida") or it.get("id_unidad_medida")
        if isinstance(unidad_doc, str):
            try:
                unidad_doc = UnidadMedida.objects.filter(pk=unidad_doc, id_empresa=empresa).first()
            except (DjangoValidationError, ValueError, TypeError) as exc:
                raise CompraError("Identificador de unidad de medida inválido.") from exc
            if unidad_doc is None:
                raise CompraError("Unidad de medida de recepción no encontrada.")
        elif unidad_doc is not None and getattr(unidad_doc, "id_empresa_id", None) != empresa.pk:
            raise CompraError("La unidad de medida de recepción no pertenece a la empresa.")
        try:
            cantidad_base, costo_u_base = convertir_a_unidad_base(empresa, producto, cantidad, unidad_doc, costo_u)
        except MovimientoInvalidoError as exc:
            raise CompraError(str(exc)) from exc
        assert costo_u_base is not None

        if ordenado_por_prod:
            if producto.pk not in ordenado_por_prod:
                raise CompraError(f"El producto '{producto.nombre_producto}' no consta en la Orden de Compra.")
            nuevo_acum = (
                recibido_prev_map.get(producto.pk, Decimal("0"))
                + acumulado_en_lote.get(producto.pk, Decimal("0"))
                + cantidad_base
            )
            if nuevo_acum > ordenado_por_prod[producto.pk]:
                raise CompraError(
                    f"Sobre-recepción de '{producto.nombre_producto}': ordenado {ordenado_por_prod[producto.pk]}, "
                    f"recibido acumulado {nuevo_acum}."
                )
            acumulado_en_lote[producto.pk] = acumulado_en_lote.get(producto.pk, Decimal("0")) + cantidad_base

        raw_seriales = it.get("seriales")
        if raw_seriales is None:
            raw_seriales = []
        if not isinstance(raw_seriales, list):
            raise CompraError("El campo seriales debe ser una lista de códigos.")
        seriales = [str(s).strip() for s in raw_seriales if str(s).strip()]
        if len(seriales) != len(set(seriales)):
            raise CompraError("Los seriales en una línea de recepción no pueden repetirse.")

        item_exento = bool(it.get("es_exento", es_exento))
        raw_it_alic = it.get("alicuota_iva")
        item_alic = (
            Decimal("0")
            if item_exento
            else _parse_dec(raw_it_alic if raw_it_alic is not None else alicuota_header, "alicuota_iva")
        )
        if item_alic < 0:
            raise CompraError("La alícuota de IVA no puede ser negativa.")
        sub_linea = _q4(cantidad_base * costo_u_base)
        iva_linea = _q4(sub_linea * item_alic / Decimal("100"))
        base_total += sub_linea
        iva_total += iva_linea
        parsed_items.append(
            (it, cantidad_base, costo_u_base, unidad_doc, seriales, item_exento, item_alic, sub_linea, iva_linea)
        )

    monto_total = _q4(base_total + iva_total)
    recepcion = RecepcionMercancia.objects.create(
        id_empresa=empresa,
        id_orden_compra=orden_compra,
        fecha_recepcion=fecha_recepcion,
        id_moneda=moneda_eff,
        tasa_cambio=tasa_eff,
        base_imponible=_q4(base_total),
        alicuota_iva=alicuota_header,
        monto_iva=_q4(iva_total),
        es_exento=es_exento,
        monto_total=monto_total,
        ambito=ambito,
    )

    movimientos = []
    for (
        it,
        cantidad_base,
        costo_u_base,
        unidad_doc,
        seriales,
        item_exento,
        item_alic,
        sub_linea,
        iva_linea,
    ) in parsed_items:
        producto = it["producto"]

        DetalleRecepcionMercancia.objects.create(
            id_recepcion=recepcion,
            id_producto=producto,
            id_unidad_medida=unidad_doc,
            cantidad_esperada=ordenado_por_prod.get(producto.pk, Decimal("0")),
            cantidad_recibida=cantidad_base,
            costo_unitario=costo_u_base,
            alicuota_iva=item_alic,
            monto_iva=iva_linea,
            es_exento=item_exento,
            subtotal=sub_linea,
        )

        if getattr(producto, "tipo_producto", None) == "SERVICIO":
            continue

        obs_extra = f" | Seriales: {', '.join(seriales)}" if seriales else ""
        costo_u_inv = convertir_a_moneda_base_empresa(
            costo_u_base,
            moneda_eff,
            empresa,
            tasa_documento=tasa_eff,
            fecha=fecha_recepcion,
            precision=Decimal("0.0001"),
        )

        try:
            mov = registrar_movimiento(
                empresa=empresa,
                fecha_hora_movimiento=timezone.now(),
                tipo_movimiento="RECEPCION_COMPRA",
                producto=producto,
                cantidad=cantidad_base,
                almacen_destino=almacen,
                costo_unitario=costo_u_inv,
                documento_origen_id=recepcion.id_recepcion,
                nombre_modelo_origen="RecepcionMercancia",
                usuario=usuario,
                observaciones=f"Recepción OC {orden_compra.numero_orden}{obs_extra}",
                lote=(it.get("numero_lote") or it.get("lote") or "").strip() or None,
                fecha_fabricacion=it.get("fecha_fabricacion"),
                fecha_vencimiento=it.get("fecha_vencimiento"),
                seriales=seriales or None,
                ambito=ambito,
            )
        except (StockInsuficienteError, MovimientoInvalidoError) as exc:
            raise CompraError(str(exc)) from exc
        movimientos.append(mov)

    orden_cerrada = False
    if ordenado_por_prod:
        recibidos_map = {
            row["id_producto"]: Decimal(str(row["rec"] or 0))
            for row in DetalleRecepcionMercancia.objects.filter(
                id_recepcion__id_orden_compra=orden_compra,
                id_recepcion__activo=True,
            )
            .values("id_producto")
            .annotate(rec=Sum("cantidad_recibida"))
        }
        if all(recibidos_map.get(pid, Decimal("0")) >= qty_ord for pid, qty_ord in ordenado_por_prod.items()):
            orden_compra.estado = "CERRADA"
            orden_compra.save(update_fields=["estado"])
            orden_cerrada = True

    dias_pago = getattr(orden_compra.id_proveedor, "dias_pago", None) or 30
    cxp = CuentaPorPagar.objects.create(
        id_empresa=empresa,
        id_proveedor=orden_compra.id_proveedor,
        id_factura_compra_id=None,
        id_recepcion=recepcion,
        id_moneda=moneda_eff,
        tasa_cambio=tasa_eff,
        monto_total=monto_total,
        monto_pendiente=monto_total,
        fecha_emision=timezone.now().date(),
        fecha_vencimiento=timezone.now().date() + timedelta(days=dias_pago),
        estado="PENDIENTE",
        observaciones=f"Recepción OC {orden_compra.numero_orden}",
        documento_json={"ambito": ambito},
    )

    asiento = None
    try:
        subtotal_recepcion_base = convertir_a_moneda_base_empresa(
            base_total,
            moneda_eff,
            empresa,
            tasa_documento=tasa_eff,
            fecha=fecha_recepcion,
        )
        if subtotal_recepcion_base > Decimal("0"):
            asiento, _ = generar_asiento_o_fallar(
                "RECEPCION_MERCANCIA",
                recepcion,
                empresa,
                monto=subtotal_recepcion_base,
                usuario=usuario,
                ambito=ambito,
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
    *,
    numero_control: str = "",
    id_moneda=None,
    tasa_cambio: Decimal | None = None,
    alicuota_iva: Decimal | None = None,
    es_exento: bool = False,
    items: list[dict] | None = None,
    tolerancia_cantidad_pct: Decimal = Decimal("0"),
    tolerancia_precio_pct: Decimal = Decimal("1.00"),
    validar_matching: bool = True,
) -> dict:
    """
    Registra la factura del proveedor asociada a una recepción, exige 3-Way Matching
    cuando existe OC con líneas y genera el asiento compuesto (incluyendo IVA Crédito Fiscal).
    """
    from apps.compras.models import DetalleFacturaCompra, DetalleOrdenCompra, FacturaCompra, RecepcionMercancia
    from apps.compras.services_supply_chain import SupplyChainCompraError, validar_three_way_matching
    from apps.cuentas_por_pagar.models import CuentaPorPagar

    if recepcion is None:
        raise CompraError("Recepción requerida para registrar la factura de compra.")
    if not isinstance(numero_factura, str) or not numero_factura.strip():
        raise CompraError("El número de factura es obligatorio.")
    num_fac_limpio = numero_factura.strip()

    recepcion = (
        RecepcionMercancia.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_orden_compra", "id_orden_compra__id_proveedor")
        .get(pk=recepcion.pk)
    )
    empresa = recepcion.id_empresa
    proveedor_fac = recepcion.id_orden_compra.id_proveedor if recepcion.id_orden_compra_id else None
    if proveedor_fac is None:
        raise CompraError("La recepción no tiene proveedor ni orden de compra asociada.")

    if (
        FacturaCompra.objects.filter(id_empresa=empresa, id_recepcion=recepcion, activo=True)
        .exclude(estado="ANULADA")
        .exists()
    ):
        raise CompraError("La recepción ya tiene una factura de compra registrada (doble facturación bloqueada).")
    if FacturaCompra.objects.filter(
        id_empresa=empresa, id_proveedor=proveedor_fac, numero_factura=num_fac_limpio
    ).exists():
        raise CompraError(f"Ya existe una factura '{num_fac_limpio}' para este proveedor.")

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

    if ambito_eff == "FISCAL":
        from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

        try:
            validar_periodo_abierto(empresa, fecha)
        except PeriodoCerradoError as exc:
            raise CompraError(str(exc)) from exc

    alicuota_header = (
        Decimal("0")
        if es_exento
        else _parse_dec(
            alicuota_iva if alicuota_iva is not None else (recepcion.alicuota_iva or Decimal("0")),
            "alicuota_iva",
        )
    )
    if alicuota_header < 0:
        raise CompraError("La alícuota de IVA no puede ser negativa.")
    tasa_eff = _parse_dec(
        tasa_cambio if tasa_cambio is not None else (recepcion.tasa_cambio or Decimal("1")),
        "tasa_cambio",
    )
    if tasa_eff <= 0:
        raise CompraError("La tasa de cambio de la factura debe ser mayor a cero.")
    moneda_eff = id_moneda or recepcion.id_moneda
    moneda_emp_id = getattr(moneda_eff, "empresa_id", None)
    if moneda_emp_id is None:
        moneda_emp_id = getattr(moneda_eff, "id_empresa_id", None)
    if moneda_eff is not None and moneda_emp_id not in (None, empresa.pk):
        raise CompraError("La moneda de la factura no pertenece a la empresa.")

    detalles_rec = list(recepcion.detalles.select_related("id_producto"))
    detalles_payload = []
    if items is not None:
        if not isinstance(items, (list, tuple)) or not items:
            raise CompraError("La lista de items de la factura no puede estar vacía.")
        det_rec_map = {d.id_producto_id: d for d in detalles_rec}
        base_total = Decimal("0")
        iva_total = Decimal("0")
        for it in items:
            if not isinstance(it, dict):
                raise CompraError("Cada ítem de la factura debe ser un objeto válido.")
            prod = it.get("producto")
            if prod is None or getattr(prod, "id_empresa_id", None) != empresa.pk:
                raise CompraError("El producto de la factura es inválido o no pertenece a la empresa.")
            cant = _parse_dec(it.get("cantidad"), "cantidad")
            pu = _parse_dec(it.get("precio_unitario"), "precio_unitario")
            if cant <= 0 or pu < 0:
                raise CompraError("Cantidad debe ser > 0 y precio unitario >= 0 en factura.")
            it_ex = bool(it.get("es_exento", es_exento))
            raw_it_al = it.get("alicuota_iva")
            it_al = (
                Decimal("0")
                if it_ex
                else _parse_dec(raw_it_al if raw_it_al is not None else alicuota_header, "alicuota_iva")
            )
            if it_al < 0:
                raise CompraError("La alícuota de IVA no puede ser negativa.")
            sub = _q4(cant * pu)
            iva_l = _q4(sub * it_al / Decimal("100"))
            base_total += sub
            iva_total += iva_l
            detalles_payload.append(
                (prod, det_rec_map.get(prod.pk), cant, pu, it_al, iva_l, it_ex, sub, _q4(sub + iva_l))
            )
    elif detalles_rec:
        base_total = Decimal("0")
        iva_total = Decimal("0")
        for d_rec in detalles_rec:
            it_ex = bool(es_exento or d_rec.es_exento)
            it_al = (
                Decimal("0")
                if it_ex
                else (alicuota_header if alicuota_iva is not None else Decimal(str(d_rec.alicuota_iva or 0)))
            )
            sub = Decimal(str(d_rec.subtotal)) or _q4(
                Decimal(str(d_rec.cantidad_recibida)) * Decimal(str(d_rec.costo_unitario))
            )
            iva_l = _q4(sub * it_al / Decimal("100"))
            base_total += sub
            iva_total += iva_l
            detalles_payload.append(
                (
                    d_rec.id_producto,
                    d_rec,
                    d_rec.cantidad_recibida,
                    d_rec.costo_unitario,
                    it_al,
                    iva_l,
                    it_ex,
                    sub,
                    _q4(sub + iva_l),
                )
            )
    else:
        base_total = Decimal(str(recepcion.base_imponible or 0)) or Decimal(str(recepcion.monto_total))
        iva_total = (
            _q4(base_total * alicuota_header / Decimal("100"))
            if alicuota_header > 0
            else Decimal(str(recepcion.monto_iva or 0))
        )

    base_total = _q4(base_total)
    iva_total = _q4(iva_total)
    monto_total = _q4(base_total + iva_total)

    factura = FacturaCompra.objects.create(
        id_empresa=empresa,
        id_orden_compra=recepcion.id_orden_compra,
        id_proveedor=recepcion.id_orden_compra.id_proveedor,
        id_recepcion=recepcion,
        numero_factura=num_fac_limpio,
        numero_control=(numero_control or "").strip(),
        fecha_emision=fecha,
        id_moneda=moneda_eff,
        tasa_cambio=tasa_eff,
        base_imponible=base_total,
        alicuota_iva=alicuota_header,
        monto_iva=iva_total,
        es_exento=es_exento,
        monto_total=monto_total,
        estado="BORRADOR",
        ambito=ambito_eff,
    )

    for prod, d_rec, cant, pu, it_al, iva_l, it_ex, sub, tot_l in detalles_payload:
        DetalleFacturaCompra.objects.create(
            id_empresa=empresa,
            id_factura_compra=factura,
            id_producto=prod,
            id_detalle_recepcion=d_rec,
            cantidad=cant,
            precio_unitario=pu,
            alicuota_iva=it_al,
            monto_iva=iva_l,
            es_exento=it_ex,
            subtotal=sub,
            monto_impuesto=iva_l,
            total_linea=tot_l,
        )

    if validar_matching and factura.id_orden_compra_id is not None:
        tiene_lineas_oc = DetalleOrdenCompra.objects.filter(id_orden_compra=factura.id_orden_compra).exists()
        if tiene_lineas_oc:
            try:
                match_res = validar_three_way_matching(
                    factura,
                    tolerancia_cantidad_pct=tolerancia_cantidad_pct,
                    tolerancia_precio_pct=tolerancia_precio_pct,
                )
            except SupplyChainCompraError as exc:
                raise CompraError(str(exc)) from exc
            if match_res["estado"] != "CONFORME":
                raise CompraError("3-Way Matching fallido: " + "; ".join(match_res["discrepancias"]))

    cxp = CuentaPorPagar.objects.filter(
        id_empresa=empresa,
        id_recepcion=recepcion,
        id_factura_compra__isnull=True,
    ).first()
    if cxp is not None:
        cxp.id_factura_compra = factura
        update_cxp = ["id_factura_compra"]
        if monto_total != cxp.monto_total:
            delta = monto_total - cxp.monto_total
            cxp.monto_total = monto_total
            cxp.monto_pendiente = max(Decimal("0"), cxp.monto_pendiente + delta)
            update_cxp.extend(["monto_total", "monto_pendiente"])
        cxp.save(update_fields=update_cxp)

    try:
        asiento = _contabilizar_factura_compra(factura, empresa, usuario, ambito_eff)
    except AsientoError as exc:
        raise CompraError(f"Error generando asiento de factura compra: {exc}") from exc

    factura.estado = "CONTABILIZADA"
    factura.id_asiento = asiento
    factura.save(update_fields=["estado", "id_asiento"])

    return {"factura": factura, "asiento": asiento, "cxp": cxp}


@transaction.atomic
def aprobar_factura_compra(
    factura,
    usuario,
    *,
    tolerancia_cantidad_pct: Decimal = Decimal("0"),
    tolerancia_precio_pct: Decimal = Decimal("1.00"),
) -> dict:
    """
    Aprueba y contabiliza una FacturaCompra existente.

    Si la factura está vinculada a una OC/Recepción exige 3-Way Matching CONFORME;
    las facturas directas sin OC ni recepción se contabilizan directamente.
    """
    from apps.compras.models import DetalleOrdenCompra, FacturaCompra
    from apps.compras.services_supply_chain import SupplyChainCompraError, validar_three_way_matching
    from apps.cuentas_por_pagar.models import CuentaPorPagar

    fac = (
        FacturaCompra.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_orden_compra", "id_recepcion", "id_proveedor")
        .get(pk=factura.pk)
    )
    if fac.estado == "ANULADA":
        raise CompraError("No se puede aprobar una factura de compra anulada.")
    if fac.estado == "CONTABILIZADA" and fac.id_asiento_id is not None:
        return {"factura": fac, "asiento": fac.id_asiento, "matching": None}

    empresa = fac.id_empresa
    ambito_eff = resolver_ambito_documento(fac)
    if ambito_eff == "FISCAL":
        from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

        try:
            validar_periodo_abierto(empresa, fac.fecha_emision)
        except PeriodoCerradoError as exc:
            raise CompraError(str(exc)) from exc

    match_res = None
    if fac.id_orden_compra_id is not None:
        if (
            DetalleOrdenCompra.objects.filter(id_orden_compra=fac.id_orden_compra).exists()
            or fac.id_recepcion_id is not None
        ):
            try:
                match_res = validar_three_way_matching(
                    fac,
                    tolerancia_cantidad_pct=tolerancia_cantidad_pct,
                    tolerancia_precio_pct=tolerancia_precio_pct,
                )
            except SupplyChainCompraError as exc:
                raise CompraError(str(exc)) from exc
            if match_res["estado"] != "CONFORME":
                raise CompraError("3-Way Matching fallido: " + "; ".join(match_res["discrepancias"]))
    elif fac.id_recepcion_id is not None:
        raise CompraError("La factura tiene recepción asociada sin Orden de Compra válida.")

    asiento = fac.id_asiento
    if asiento is None:
        try:
            asiento = _contabilizar_factura_compra(fac, empresa, usuario, ambito_eff)
        except AsientoError as exc:
            raise CompraError(f"Error contabilizando factura de compra: {exc}") from exc

    # Si es factura directa sin CxP asociada todavía, crear CxP cuando tenga proveedor
    if (
        fac.id_proveedor is not None
        and not CuentaPorPagar.objects.filter(id_empresa=empresa, id_factura_compra=fac).exists()
    ):
        dias_pago = getattr(fac.id_proveedor, "dias_pago", None) or 30
        CuentaPorPagar.objects.create(
            id_empresa=empresa,
            id_proveedor=fac.id_proveedor,
            id_factura_compra=fac,
            id_recepcion=fac.id_recepcion,
            id_moneda=fac.id_moneda,
            tasa_cambio=fac.tasa_cambio,
            monto_total=fac.monto_total,
            monto_pendiente=fac.monto_total,
            fecha_emision=fac.fecha_emision,
            fecha_vencimiento=fac.fecha_emision + timedelta(days=dias_pago),
            estado="PENDIENTE",
            observaciones=f"Factura compra {fac.numero_factura}",
            documento_json={"ambito": ambito_eff},
        )

    fac.estado = "CONTABILIZADA"
    fac.id_asiento = asiento
    fac.save(update_fields=["estado", "id_asiento"])
    return {"factura": fac, "asiento": asiento, "matching": match_res}


@transaction.atomic
def registrar_devolucion_compra(
    recepcion,
    almacen,
    usuario,
    items: list[dict],
    *,
    factura_compra=None,
    motivo: str = "",
    numero_devolucion: str | None = None,
    numero_nota_credito: str = "",
    fecha_devolucion=None,
) -> dict:
    """
    Registra devolución de compra al proveedor:
      - Valida tope devuelto <= recibido.
      - Descuenta inventario al costo original de compra de la recepción.
      - Rebaja CuentaPorPagar.monto_pendiente o genera saldo/anticipo en NotaCreditoProveedor.
      - Contabiliza reversión de Inventario / CxP / IVA Crédito Fiscal.
    """
    from apps.compras.models import (
        DetalleDevolucionCompra,
        DetalleRecepcionMercancia,
        DevolucionCompra,
        NotaCreditoProveedor,
        RecepcionMercancia,
    )
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.cuentas_por_pagar.models import CuentaPorPagar

    if recepcion is None:
        raise CompraError("Recepción requerida para registrar devolución.")
    if not items or not isinstance(items, (list, tuple)):
        raise CompraError("Debe especificar al menos un ítem válido a devolver.")
    motivo_limpio = (motivo or "").strip() if isinstance(motivo, str) else ""
    if not motivo_limpio:
        raise CompraError("El motivo de la devolución es obligatorio.")

    recepcion = (
        RecepcionMercancia.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_orden_compra", "id_orden_compra__id_proveedor")
        .get(pk=recepcion.pk)
    )
    empresa = recepcion.id_empresa
    if almacen is None or getattr(almacen, "id_empresa_id", None) != empresa.pk:
        raise CompraError("El almacén no pertenece a la empresa de la recepción.")
    if factura_compra is not None and factura_compra.id_empresa_id != empresa.pk:
        raise CompraError("La factura de compra no pertenece a la empresa de la recepción.")

    ambito = resolver_ambito_documento(factura_compra or recepcion)
    fecha = fecha_devolucion or timezone.localdate()
    if ambito == "FISCAL":
        from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

        try:
            validar_periodo_abierto(empresa, fecha)
        except PeriodoCerradoError as exc:
            raise CompraError(str(exc)) from exc

    rec_det_map = {
        d.id_producto_id: d
        for d in DetalleRecepcionMercancia.objects.filter(id_recepcion=recepcion).select_related("id_producto")
    }
    if not rec_det_map:
        raise CompraError("La recepción no tiene líneas de detalle para devolver.")

    devuelto_prev_map = {
        row["id_producto"]: Decimal(str(row["tot"] or 0))
        for row in DetalleDevolucionCompra.objects.filter(
            id_devolucion_compra__id_recepcion=recepcion,
            id_devolucion_compra__estado="PROCESADA",
            id_devolucion_compra__activo=True,
        )
        .values("id_producto")
        .annotate(tot=Sum("cantidad"))
    }

    if factura_compra is None:
        factura_compra = recepcion.facturas.filter(activo=True).exclude(estado="ANULADA").first()

    fac_det_map = {d.id_producto_id: d for d in factura_compra.detalles.all()} if factura_compra is not None else {}

    acum_item: dict = {}
    parsed = []
    base_total = Decimal("0")
    iva_total = Decimal("0")
    for it in items:
        if not isinstance(it, dict):
            raise CompraError("Cada ítem de devolución debe ser un objeto válido.")
        prod = it.get("producto")
        if prod is None or getattr(prod, "id_empresa_id", None) != empresa.pk:
            raise CompraError("El producto de devolución es inválido o no pertenece a la empresa.")
        raw_cant = it.get("cantidad")
        if raw_cant is None or isinstance(raw_cant, bool):
            raise CompraError("Cantidad inválida en detalle de devolución.")
        try:
            cant = Decimal(str(raw_cant).strip())
        except (InvalidOperation, ValueError, TypeError, AttributeError) as exc:
            raise CompraError("Cantidad inválida en detalle de devolución.") from exc
        if cant <= 0:
            raise CompraError("La cantidad devuelta debe ser mayor a cero.")
        d_rec = rec_det_map.get(prod.pk)
        if d_rec is None:
            raise CompraError(f"El producto '{prod.nombre_producto}' no pertenece a la recepción.")

        prev = devuelto_prev_map.get(prod.pk, Decimal("0")) + acum_item.get(prod.pk, Decimal("0"))
        if prev + cant > d_rec.cantidad_recibida:
            raise CompraError(
                f"Cantidad devuelta ({prev + cant}) supera la recibida ({d_rec.cantidad_recibida}) "
                f"para '{prod.nombre_producto}'."
            )
        acum_item[prod.pk] = acum_item.get(prod.pk, Decimal("0")) + cant

        costo_orig = Decimal(str(d_rec.costo_unitario))
        d_fac = fac_det_map.get(prod.pk)
        if it.get("alicuota_iva") is not None:
            alic_iva = _parse_dec(it.get("alicuota_iva"), "alicuota_iva")
            if alic_iva < 0:
                raise CompraError("La alícuota de IVA no puede ser negativa.")
        else:
            alic_iva = Decimal(str(d_fac.alicuota_iva)) if d_fac is not None else Decimal(str(d_rec.alicuota_iva or 0))
        sub = _q4(cant * costo_orig)
        iva_l = _q4(sub * alic_iva / Decimal("100"))
        tot_l = _q4(sub + iva_l)
        base_total += sub
        iva_total += iva_l
        parsed.append((prod, d_rec, cant, costo_orig, alic_iva, iva_l, sub, tot_l))

    base_total = _q4(base_total)
    iva_total = _q4(iva_total)
    monto_total = _q4(base_total + iva_total)

    num_dev = (
        numero_devolucion or ""
    ).strip() or f"DVC-{DevolucionCompra.objects.filter(id_empresa=empresa).count() + 1:06d}"
    num_nc = (
        numero_nota_credito or ""
    ).strip() or f"NCP-{NotaCreditoProveedor.objects.filter(id_empresa=empresa).count() + 1:06d}"
    if DevolucionCompra.objects.filter(id_empresa=empresa, numero_devolucion=num_dev).exists():
        raise CompraError(f"Ya existe una devolución con el número '{num_dev}'.")
    if NotaCreditoProveedor.objects.filter(id_empresa=empresa, numero_nota_credito=num_nc).exists():
        raise CompraError(f"Ya existe una nota de crédito con el número '{num_nc}'.")
    proveedor = (
        factura_compra.id_proveedor
        if factura_compra and factura_compra.id_proveedor_id
        else recepcion.id_orden_compra.id_proveedor
    )

    devolucion = DevolucionCompra.objects.create(
        id_empresa=empresa,
        id_recepcion=recepcion,
        id_factura_compra=factura_compra,
        id_proveedor=proveedor,
        id_almacen=almacen,
        numero_devolucion=num_dev,
        numero_nota_credito=num_nc,
        fecha_devolucion=fecha,
        motivo=motivo_limpio,
        base_imponible=base_total,
        monto_iva=iva_total,
        monto_total=monto_total,
        estado="PROCESADA",
        ambito=ambito,
        id_usuario_registro=usuario,
    )

    moneda_dev_compra = getattr(factura_compra, "id_moneda", None) or getattr(
        recepcion.id_orden_compra, "id_moneda", None
    )
    tasa_dev_compra = (
        getattr(factura_compra, "tasa_cambio", None)
        or getattr(recepcion, "tasa_cambio", None)
        or getattr(recepcion.id_orden_compra, "tasa_cambio", None)
    )

    movimientos = []
    for prod, d_rec, cant, costo_orig, alic_iva, iva_l, sub, tot_l in parsed:
        DetalleDevolucionCompra.objects.create(
            id_empresa=empresa,
            id_devolucion_compra=devolucion,
            id_producto=prod,
            id_detalle_recepcion=d_rec,
            cantidad=cant,
            costo_unitario=costo_orig,
            alicuota_iva=alic_iva,
            monto_iva=iva_l,
            subtotal=sub,
            total_linea=tot_l,
        )
        if getattr(prod, "tipo_producto", None) != "SERVICIO":
            costo_orig_inv = convertir_a_moneda_base_empresa(
                costo_orig,
                moneda_dev_compra,
                empresa,
                tasa_documento=tasa_dev_compra,
                fecha=fecha,
                precision=Decimal("0.0001"),
            )
            try:
                mov = registrar_movimiento(
                    empresa=empresa,
                    fecha_hora_movimiento=timezone.now(),
                    tipo_movimiento="SALIDA",
                    producto=prod,
                    cantidad=cant,
                    almacen_origen=almacen,
                    costo_unitario=costo_orig_inv,
                    documento_origen_id=devolucion.pk,
                    nombre_modelo_origen="DevolucionCompra",
                    usuario=usuario,
                    observaciones=f"Devolución compra {num_dev} (costo original {costo_orig_inv})",
                    ambito=ambito,
                )
            except (StockInsuficienteError, MovimientoInvalidoError) as exc:
                raise CompraError(str(exc)) from exc
            movimientos.append(mov)

    cxp = (
        CuentaPorPagar.objects.select_for_update()
        .filter(id_empresa=empresa, id_recepcion=recepcion)
        .exclude(estado="ANULADA")
        .first()
    )
    if cxp is None and factura_compra is not None:
        cxp = (
            CuentaPorPagar.objects.select_for_update()
            .filter(id_empresa=empresa, id_factura_compra=factura_compra)
            .exclude(estado="ANULADA")
            .first()
        )

    aplicado_cxp = Decimal("0")
    anticipo = monto_total
    if cxp is not None and cxp.monto_pendiente > 0:
        aplicado_cxp = min(cxp.monto_pendiente, monto_total)
        anticipo = _q4(monto_total - aplicado_cxp)
        cxp.monto_pendiente = _q4(cxp.monto_pendiente - aplicado_cxp)
        if cxp.monto_pendiente == Decimal("0"):
            cxp.estado = "PAGADA"
        elif cxp.estado == "PENDIENTE":
            cxp.estado = "PARCIAL"
        cxp.save(update_fields=["monto_pendiente", "estado"])

    devolucion.monto_aplicado_cxp = _q4(aplicado_cxp)
    devolucion.monto_anticipo_proveedor = _q4(anticipo)

    nota_credito = NotaCreditoProveedor.objects.create(
        id_empresa=empresa,
        id_proveedor=proveedor,
        id_devolucion_compra=devolucion,
        id_factura_compra=factura_compra,
        numero_nota_credito=num_nc,
        fecha_emision=fecha,
        base_imponible=base_total,
        monto_iva=iva_total,
        monto_total=monto_total,
        saldo_disponible=_q4(anticipo),
        estado="ACTIVA" if anticipo > 0 else "APLICADA",
        ambito=ambito,
        observaciones=f"Devolución {num_dev}: {motivo_limpio}",
    )

    asiento = None
    mapeo_dev = (
        MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
        .filter(id_empresa=empresa, tipo_asiento="DEVOLUCION_COMPRA", activo=True)
        .first()
    )
    mapeo_rec = (
        MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
        .filter(id_empresa=empresa, tipo_asiento="RECEPCION_MERCANCIA", activo=True)
        .first()
    )
    mapeo_fc = (
        MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
        .filter(id_empresa=empresa, tipo_asiento="FACTURA_COMPRA", activo=True)
        .first()
    )
    cta_cxp = (
        mapeo_dev.cuenta_debe
        if mapeo_dev is not None
        else (
            mapeo_fc.cuenta_haber
            if mapeo_fc is not None
            else PlanCuentas.objects.filter(
                id_empresa=empresa, codigo_cuenta="2.1.01", activo=True, es_imputable=True
            ).first()
        )
    )
    cta_inv = (
        mapeo_dev.cuenta_haber
        if mapeo_dev is not None
        else (
            mapeo_rec.cuenta_debe
            if mapeo_rec is not None
            else PlanCuentas.objects.filter(
                id_empresa=empresa, codigo_cuenta="1.1.04", activo=True, es_imputable=True
            ).first()
        )
    )
    cta_iva = _resolver_cuenta_iva_credito(empresa)

    if cta_cxp is not None and cta_inv is not None and (iva_total <= 0 or cta_iva is not None):
        base_q = convertir_a_moneda_base_empresa(
            base_total,
            moneda_dev_compra,
            empresa,
            tasa_documento=tasa_dev_compra,
            fecha=fecha,
        )
        iva_q = (
            convertir_a_moneda_base_empresa(
                iva_total,
                moneda_dev_compra,
                empresa,
                tasa_documento=tasa_dev_compra,
                fecha=fecha,
            )
            if iva_total > Decimal("0")
            else Decimal("0.00")
        )
        tot_q = convertir_a_moneda_base_empresa(
            monto_total,
            moneda_dev_compra,
            empresa,
            tasa_documento=tasa_dev_compra,
            fecha=fecha,
        )
        tot_q, base_q = cuadrar_desglose_moneda_base(tot_q, base_q, iva_q)
        if tot_q > Decimal("0"):
            lineas_rev = [
                {
                    "cuenta": cta_cxp,
                    "debe": tot_q,
                    "haber": Decimal("0.00"),
                    "descripcion_detalle": f"Reversión CxP / Anticipo {num_dev}",
                },
                {
                    "cuenta": cta_inv,
                    "debe": Decimal("0.00"),
                    "haber": base_q,
                    "descripcion_detalle": f"Reversión Inventario {num_dev}",
                },
            ]
            if iva_q > Decimal("0") and cta_iva is not None:
                lineas_rev.append(
                    {
                        "cuenta": cta_iva,
                        "debe": Decimal("0.00"),
                        "haber": iva_q,
                        "descripcion_detalle": f"Reversión IVA Crédito Fiscal {num_dev}",
                    }
                )
            try:
                asiento = crear_asiento_compuesto(
                    empresa=empresa,
                    fecha_asiento=fecha,
                    documento=devolucion,
                    tipo="DEVOLUCION_COMPRA",
                    diario=(mapeo_dev.id_diario if mapeo_dev else (mapeo_fc.id_diario if mapeo_fc else None)),
                    ambito=ambito,
                    usuario=usuario,
                    descripcion=f"Devolución de Compra {num_dev}",
                    lineas=lineas_rev,
                )
            except AsientoError as exc:
                raise CompraError(f"Error generando asiento de devolución: {exc}") from exc
    elif contabilidad_habilitada(empresa):
        raise CompraError("Configure el Mapeo Contable DEVOLUCION_COMPRA antes de registrar devoluciones de compra.")

    devolucion.id_asiento = asiento
    devolucion.save(update_fields=["monto_aplicado_cxp", "monto_anticipo_proveedor", "id_asiento"])

    return {
        "devolucion": devolucion,
        "nota_credito": nota_credito,
        "movimientos": movimientos,
        "cxp": cxp,
        "asiento": asiento,
    }
