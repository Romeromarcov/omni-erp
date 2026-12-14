"""
Lógica de negocio del ciclo de ventas.

Flujo correcto (R-CODE-11 en emitir_factura_fiscal):

  obtener_precio()        → resuelve precio de un producto según lista del contacto o Lista 1
  confirmar_pedido()      → APROBADO + reserva cantidad_comprometida (sin mover stock físico)
                            + CuentaPorCobrar del flujo si el cliente es CREDITO
  entregar_nota_venta()   → ENTREGADA + DESPACHO_VENTA (mueve stock físico, libera reserva)
                            + genera CuentaPorCobrar si el flujo aún no tiene una
  emitir_factura_fiscal() → EMITIDA + AsientoContable automático (R-CODE-11)
                            + REUTILIZA la CxC del flujo (monto → total con impuestos)

BUG-A4: existe **una sola CuentaPorCobrar por flujo de venta**, vinculada vía
documento_json (id_pedido / id_nota_venta / id_factura). Nace en confirmar_pedido
(crédito) o en entregar_nota_venta (contado o venta directa) y al facturar se
actualiza al total fiscal — nunca se crea una segunda.
"""

import logging
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import models, transaction
from django.utils import timezone

from apps.contabilidad.services import (
    AsientoError,
    _emitir_outbox_asiento_externo,
    contabilidad_habilitada,
    convertir_a_moneda_base_empresa,
    cuadrar_desglose_moneda_base,
    generar_asiento_o_fallar,
)
from apps.core.services import FlujoError as FlujoError, verificar_paso_flujo  # re-export explícito para callers
from apps.inventario.services import (
    MovimientoInvalidoError,
    ReservaInsuficienteError,
    StockInsuficienteError,
    convertir_a_unidad_base,
    liberar_reserva,
    registrar_movimiento,
    reservar_stock,
)

logger = logging.getLogger(__name__)


def _formatear_control_fiscal_local(serie: str, sec: str) -> str:
    sec_limpio = str(sec or "").strip()
    if "-" in sec_limpio:
        return sec_limpio
    digitos = "".join(ch for ch in sec_limpio if ch.isdigit()) or "1"
    return f"{serie}-{int(digitos[-8:]):08d}"


def obtener_siguiente_numero_control_fiscal(
    empresa,
    *,
    tipo_documento: str,
    referencia_documento: str,
    evitar_colision: str | None = None,
) -> str:
    """
    Obtiene un Número de Control fiscal único secuencial SENIAT (Providencia 0071 / 000102).

    - Si la empresa tiene Imprenta Digital activa en ``ConfiguracionFiscalEmpresa``
      (``SIMULADO`` o proveedor externo con URL configurada), emite control vía Imprenta Digital.
    - Si está en modo formas libres / contingencia local, consume ``CONTROL_FISCAL`` con serie
      de ``ConfiguracionFiscalEmpresa.imprenta_digital_serie`` (default ``00``).
    """
    from apps.fiscal.models import ConfiguracionFiscalEmpresa
    from apps.fiscal.services import siguiente_numero
    from apps.localizacion_ve.imprenta_digital import ImprentaDigitalError, emitir_en_imprenta_digital

    cfg = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
    proveedor = str(getattr(cfg, "imprenta_digital_proveedor", "") or "").strip().upper()
    url_imprenta = str(getattr(cfg, "imprenta_digital_url", "") or "").strip()
    serie = str(getattr(cfg, "imprenta_digital_serie", "") or "00").strip() or "00"

    if proveedor and (proveedor == "SIMULADO" or url_imprenta):
        try:
            doc = emitir_en_imprenta_digital(
                empresa=empresa,
                tipo_documento=tipo_documento,
                referencia_documento=referencia_documento,
            )
            nro_asignado = str(doc.numero_control_asignado or "").strip()
            if nro_asignado and nro_asignado != (evitar_colision or "").strip():
                return nro_asignado
        except ImprentaDigitalError as exc:
            raise VentaError(str(exc)) from exc

    sec = siguiente_numero(empresa, "CONTROL_FISCAL")
    nro_ctrl = _formatear_control_fiscal_local(serie, sec)
    if evitar_colision and nro_ctrl == evitar_colision.strip():
        sec = siguiente_numero(empresa, "CONTROL_FISCAL")
        nro_ctrl = _formatear_control_fiscal_local(serie, sec)
    return nro_ctrl


# ── obtener_precio (M4) ───────────────────────────────────────────────────────


def obtener_precio(producto, empresa, contacto=None, fecha: date | None = None) -> Decimal:
    """
    Resuelve el precio de un producto para un contacto/empresa en una fecha.

    Prioridad:
      1. Lista asignada al contacto (contacto.lista_precio), si existe y tiene el producto.
      2. Lista de referencia de la empresa (es_referencia=True), si tiene el producto.
      3. precio_venta_sugerido del producto.

    Args:
        producto:  Instancia de inventario.Producto.
        empresa:   Instancia de core.Empresa.
        contacto:  Instancia de core.Contacto (opcional). Si es None, usa Lista 1 directamente.
        fecha:     Fecha de vigencia. Si None, usa hoy.

    Returns:
        Decimal con el precio resuelto.
    """
    from apps.ventas.models import DetallePrecio

    hoy = fecha or timezone.localdate()

    def _precio_en_lista(lista_precio):
        qs = (
            DetallePrecio.objects.filter(
                id_lista=lista_precio,
                id_producto=producto,
                activo=True,
            )
            .filter(models.Q(vigente_desde__isnull=True) | models.Q(vigente_desde__lte=hoy))
            .filter(models.Q(vigente_hasta__isnull=True) | models.Q(vigente_hasta__gte=hoy))
        )
        dp = qs.first()
        return dp.precio if dp else None

    # 1. Lista del contacto
    if contacto is not None:
        lista_contacto = getattr(contacto, "lista_precio", None)
        if lista_contacto:
            precio = _precio_en_lista(lista_contacto)
            if precio is not None:
                return precio

    # 2. Lista de referencia (Lista 1)
    from apps.ventas.models import ListaPrecio

    lista_ref = ListaPrecio.objects.filter(id_empresa=empresa, es_referencia=True, activo=True).first()
    if lista_ref:
        precio = _precio_en_lista(lista_ref)
        if precio is not None:
            return precio

    # 3. Fallback: precio sugerido del producto
    return Decimal(str(producto.precio_venta_sugerido))


# ── Excepciones de dominio ────────────────────────────────────────────────────


class VentaError(Exception):
    pass


class LimiteLineasFacturaError(VentaError, DjangoValidationError):
    """Excepción dual (VentaError + Django ValidationError) al superar max_lineas_factura en modo BLOQUEAR."""

    def __init__(self, message: str) -> None:
        self._mensaje_claro = str(message)
        VentaError.__init__(self, self._mensaje_claro)
        DjangoValidationError.__init__(self, self._mensaje_claro)

    def __str__(self) -> str:
        return self._mensaje_claro


# Alias para compatibilidad con código existente
PedidoConfirmacionError = VentaError


# ── confirmar_pedido ──────────────────────────────────────────────────────────


@transaction.atomic
def confirmar_pedido(
    pedido,
    almacen,
    usuario,
    generar_cxc: bool | None = None,
    *,
    validar_credito: bool = False,
    omitir_bloqueo_credito: bool = False,
) -> dict:
    """
    Aprueba el pedido y reserva stock (cantidad_comprometida).
    NO crea MovimientoInventario — el stock físico sale en entregar_nota_venta().

    Args:
        pedido:      Instancia Pedido en estado PENDIENTE o ENVIADO.
        almacen:     Instancia Almacen de donde se despachará.
        usuario:     Instancia Usuarios que confirma.
        generar_cxc: None = auto (sigue tipo_cliente); True/False = forzar.
        validar_credito: si True, evalúa límite de crédito y mora antes de aprobar.
        omitir_bloqueo_credito: si True, permite aprobar por excepción gerencial.

    Returns:
        {"reservas": [StockActual, ...], "cxc": CuentaPorCobrar | None}
    """
    if pedido.estado not in ("PENDIENTE", "ENVIADO"):
        raise VentaError(f"Solo se confirman pedidos PENDIENTE o ENVIADO. Estado actual: {pedido.estado}")

    # M6: verificar que la COTIZACION previa fue completada si está configurada como obligatoria.
    cotizacion_cumplida = bool(
        getattr(pedido, "id_cotizacion_origen_id", None) or getattr(pedido, "id_cotizacion_id", None)
    )
    verificar_paso_flujo(pedido.id_empresa, "VENTAS", "COTIZACION", cotizacion_cumplida)

    detalles = list(pedido.detalles.select_related("id_producto"))
    if not detalles:
        raise VentaError("El pedido no tiene líneas de detalle.")

    def _neto_pedido(dets):
        bruto = sum((Decimal(str(d.subtotal)) for d in dets), Decimal("0"))
        desc_pct = Decimal(str(getattr(pedido, "descuento_global_porcentaje", 0) or 0))
        desc_mto = Decimal(str(getattr(pedido, "descuento_global_monto", 0) or 0))
        neto = bruto * (Decimal("1") - desc_pct / Decimal("100")) - desc_mto
        return max(neto, Decimal("0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    subtotal_neto = _neto_pedido(detalles)

    # T10: un producto solo-compra (es_vendible=False) no puede venderse.
    no_vendibles = [d.id_producto.nombre_producto for d in detalles if not d.id_producto.es_vendible]
    if no_vendibles:
        raise VentaError("Productos solo-compra que no se pueden vender: " + ", ".join(no_vendibles) + ".")

    # Plan 09 §3.3 + Ola 2C: bloqueo inteligente por mora real / límite de crédito (o excepción aprobada)
    if not omitir_bloqueo_credito and (validar_credito or getattr(pedido.id_cliente, "bloquear_por_mora", False)):
        from apps.ventas.services_credito import evaluar_credito_cliente

        eval_cred = evaluar_credito_cliente(
            pedido.id_cliente,
            pedido.id_empresa,
            monto_nuevo=subtotal_neto,
        )
        tiene_mora_en_validacion = bool(validar_credito and eval_cred["monto_vencido"] > Decimal("0"))
        if eval_cred["bloqueado"] or tiene_mora_en_validacion:
            from apps.gestion_aprobaciones.services import esta_aprobada

            aprobacion_excepcion = esta_aprobada(pedido)
            if not aprobacion_excepcion:
                msg = eval_cred["motivo_bloqueo"] or (
                    f"Cliente con deuda vencida por {eval_cred['monto_vencido']:.2f}."
                    if tiene_mora_en_validacion
                    else "Cliente bloqueado por política de crédito."
                )
                raise VentaError(msg)

    # Ola 2C: validar piso de precio mínimo / margen sobre costo (salvo excepción aprobada)
    for d in detalles:
        cant_d = Decimal(str(d.cantidad))
        if cant_d > Decimal("0"):
            precio_ef = (Decimal(str(d.subtotal)) / cant_d).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            _validar_piso_precio_linea(
                d.id_producto,
                pedido.id_empresa,
                precio_ef,
                contacto=getattr(pedido.id_cliente, "contacto", None),
                documento=pedido,
            )

    reservas = []
    for detalle in detalles:
        if getattr(detalle.id_producto, "tipo_producto", None) == "SERVICIO":
            continue
        try:
            cant_base, _ = convertir_a_unidad_base(
                pedido.id_empresa,
                detalle.id_producto,
                detalle.cantidad,
                getattr(detalle, "id_unidad_medida", None),
            )
            stock = reservar_stock(
                empresa=pedido.id_empresa,
                producto=detalle.id_producto,
                variante=None,
                almacen=almacen,
                cantidad=cant_base,
            )
        except (StockInsuficienteError, MovimientoInvalidoError) as exc:
            raise VentaError(str(exc)) from exc
        reservas.append(stock)

        # Sprint 0.H: crear MovimientoInventario(tipo=RESERVA_VENTA) como audit trail.
        # No altera cantidad_disponible — solo registra que el stock fue comprometido.
        try:
            registrar_movimiento(
                empresa=pedido.id_empresa,
                fecha_hora_movimiento=timezone.now(),
                tipo_movimiento="RESERVA_VENTA",
                producto=detalle.id_producto,
                cantidad=cant_base,
                documento_origen_id=pedido.id_pedido,
                nombre_modelo_origen="Pedido",
                usuario=usuario,
                observaciones=f"Reserva pedido {pedido.numero_pedido}",
            )
        except (StockInsuficienteError, MovimientoInvalidoError, ReservaInsuficienteError) as exc:
            # El movimiento de auditoría es best-effort (la reserva ya se hizo),
            # pero NO se traga en silencio: M-BUG-3.
            logger.warning(
                "confirmar_pedido: no se registró movimiento de auditoría para pedido %s: %s",
                pedido.id_pedido,
                exc,
            )

    pedido.estado = "APROBADO"
    pedido.id_almacen_reserva = almacen
    pedido.save(update_fields=["estado", "id_almacen_reserva"])

    cxc = None
    cliente = pedido.id_cliente
    debe_generar = generar_cxc if generar_cxc is not None else (cliente.tipo_cliente == "CREDITO")

    if debe_generar:
        from apps.cuentas_por_cobrar.models import CuentaPorCobrar

        dias = cliente.dias_credito or 30
        cot_origen = getattr(pedido, "id_cotizacion_origen", None)
        moneda_cxc = getattr(cot_origen, "id_moneda", None) or getattr(pedido.id_empresa, "id_moneda_base", None)
        # BUG-A4: documento_json["id_pedido"] vincula la CxC al pedido para que
        # entregar_nota_venta no cree una segunda y emitir_factura_fiscal la
        # reutilice (actualizando el monto al total con impuestos).
        cxc = CuentaPorCobrar.objects.create(
            cliente=cliente,
            empresa=pedido.id_empresa,
            monto=subtotal_neto,
            id_moneda=moneda_cxc,
            tasa_cambio=Decimal("1.000000"),
            fecha_emision=timezone.localdate(),
            fecha_vencimiento=timezone.localdate() + timedelta(days=dias),
            estado="pendiente",
            referencia_externa=pedido.numero_pedido,
            tipo_operacion="PEDIDO_VENTA",
            descripcion=f"Pedido {pedido.numero_pedido}",
            documento_json={"id_pedido": str(pedido.id_pedido)},
        )

    from apps.core.events import VentasEvents, publish

    publish(
        event_type=VentasEvents.PEDIDO_CONFIRMADO,
        tenant_id=str(pedido.id_empresa_id),
        payload={
            "pedido_id": str(pedido.id_pedido),
            "numero_pedido": pedido.numero_pedido,
            "cliente_id": str(pedido.id_cliente_id),
            "cxc_id": str(cxc.pk) if cxc else None,
        },
        actor_id=str(usuario.pk),
    )

    # Notificación in-app al vendedor que confirmó el pedido
    try:
        from apps.notificaciones.services import emitir_notificacion

        emitir_notificacion(
            "PEDIDO_CONFIRMADO",
            pedido.id_empresa,
            usuario,
            {
                "numero_pedido": pedido.numero_pedido,
                "nombre_cliente": str(pedido.id_cliente),
            },
            url_accion=f"/ventas/pedidos/{pedido.id_pedido}/",
        )
    except Exception:  # noqa: BLE001
        pass  # La notificación es best-effort; no bloquea el flujo de venta

    return {"reservas": reservas, "cxc": cxc}


# ── convertir_pedido_a_nota_venta ─────────────────────────────────────────────


@transaction.atomic
def convertir_pedido_a_nota_venta(pedido, usuario=None):
    """
    Crea la NotaVenta (BORRADOR) a partir de un Pedido APROBADO, copiando sus
    líneas de detalle, y marca el pedido como convertido.

    Gap E2E (PR #76): el botón "Convertir a Nota Venta" del frontend llamaba a
    un endpoint inexistente. Este service respalda ese endpoint.

    Args:
        pedido:  Instancia Pedido en estado APROBADO y no convertido aún.
        usuario: Usuario que ejecuta la conversión (auditoría/eventos).

    Returns:
        NotaVenta creada (estado BORRADOR, lista para entregar/facturar).
    """
    from apps.fiscal.services import siguiente_numero
    from apps.ventas.models import DetalleNotaVenta, NotaVenta, Pedido

    # Lock de fila: dos clics simultáneos no deben crear dos notas (doble submit).
    pedido = Pedido.objects.select_for_update().get(pk=pedido.pk)

    if pedido.convertido_a_nota_venta:
        raise VentaError("El pedido ya fue convertido a nota de venta.")
    if pedido.estado not in ("APROBADO", "PARCIALMENTE_ENTREGADO"):
        raise VentaError(f"Solo se convierten pedidos APROBADOS. Estado actual: {pedido.estado}")

    detalles = list(pedido.detalles.select_related("id_producto"))
    if not detalles:
        raise VentaError("El pedido no tiene líneas de detalle.")

    numero_nota = siguiente_numero(pedido.id_empresa, "NOTA_VENTA")
    nota = NotaVenta.objects.create(
        id_empresa=pedido.id_empresa,
        id_cliente=pedido.id_cliente,
        id_cotizacion_origen=pedido.id_cotizacion_origen,
        id_pedido_origen=pedido,
        id_almacen_reserva=pedido.id_almacen_reserva,
        # 1.G: el vendedor del pedido viaja a la nota — es la base del devengo
        # de comisión al entregar.
        id_vendedor=pedido.id_vendedor,
        numero_nota=numero_nota,
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        descuento_global_porcentaje=pedido.descuento_global_porcentaje,
        descuento_global_monto=pedido.descuento_global_monto,
        observaciones=pedido.observaciones,
    )
    DetalleNotaVenta.objects.bulk_create(
        [
            DetalleNotaVenta(
                id_nota_venta=nota,
                id_producto=detalle.id_producto,
                id_unidad_medida=getattr(detalle, "id_unidad_medida", None),
                cantidad=detalle.cantidad,
                cantidad_entregada=detalle.cantidad_entregada,
                precio_unitario=detalle.precio_unitario,
                descuento_porcentaje=detalle.descuento_porcentaje,
                descuento_monto=detalle.descuento_monto,
                subtotal=detalle.subtotal,
                observaciones=detalle.observaciones,
            )
            for detalle in detalles
        ]
    )

    pedido.convertido_a_nota_venta = True
    pedido.id_nota_venta_resultante = nota
    pedido.save(update_fields=["convertido_a_nota_venta", "id_nota_venta_resultante"])

    return nota


# ── CxC del flujo de venta (BUG-A4) ───────────────────────────────────────────


def _buscar_cxc_flujo_venta(
    nota_venta=None, pedido=None, para_actualizar: bool = False, *, notas_venta=None, factura=None
):
    """
    Devuelve la CuentaPorCobrar ya creada para este flujo de venta (la del
    pedido en confirmar_pedido o la de la nota en entregar_nota_venta), o None.

    El vínculo es documento_json["id_pedido"] / documento_json["id_nota_venta"] /
    id_factura_fiscal, siempre acotado a la empresa (multi-tenant).
    """
    from apps.cuentas_por_cobrar.models import CuentaPorCobrar

    notas_list = list(notas_venta or ([] if nota_venta is None else [nota_venta]))
    empresa = None
    if factura is not None:
        empresa = factura.id_empresa
    elif notas_list:
        empresa = notas_list[0].id_empresa
    elif pedido is not None:
        empresa = pedido.id_empresa
    if empresa is None:
        return None

    filtros = models.Q()
    if factura is not None:
        filtros |= models.Q(id_factura_fiscal=factura) | models.Q(documento_json__id_factura=str(factura.id_factura))
    for nv in notas_list:
        filtros |= models.Q(documento_json__id_nota_venta=str(nv.id_nota_venta))
        if getattr(nv, "id_pedido_origen_id", None):
            filtros |= models.Q(documento_json__id_pedido=str(nv.id_pedido_origen_id))
    if pedido is not None:
        filtros |= models.Q(documento_json__id_pedido=str(pedido.id_pedido))

    if not filtros:
        return None

    qs = CuentaPorCobrar.objects.filter(empresa=empresa).filter(filtros).order_by("pk")
    if para_actualizar:
        qs = qs.select_for_update()
    return qs.first()


def _decimal_seguro(valor: Any, default: Decimal = Decimal("0")) -> Decimal:
    """Convierte escalares numéricos/str a Decimal tolerando None o MagicMock en tests."""
    if valor is None or not isinstance(valor, (Decimal, int, float, str)):
        return default
    try:
        return Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError):
        return default


def _neto_nota_venta(nota_venta, detalles=None, *, solo_entregado: bool = False) -> Decimal:
    dets = list(detalles) if detalles is not None else list(nota_venta.detalles.all())
    if solo_entregado:
        bruto = Decimal("0")
        for d in dets:
            cant = _decimal_seguro(getattr(d, "cantidad", 0))
            ent = _decimal_seguro(getattr(d, "cantidad_entregada", cant) or 0)
            if cant > Decimal("0"):
                bruto += (_decimal_seguro(getattr(d, "subtotal", 0)) * ent / cant).quantize(
                    Decimal("0.0001"), rounding=ROUND_HALF_UP
                )
    else:
        bruto = sum((_decimal_seguro(getattr(d, "subtotal", 0)) for d in dets), Decimal("0"))
    desc_pct = _decimal_seguro(getattr(nota_venta, "descuento_global_porcentaje", 0))
    desc_mto = _decimal_seguro(getattr(nota_venta, "descuento_global_monto", 0))
    if solo_entregado:
        bruto_total = sum((_decimal_seguro(getattr(d, "subtotal", 0)) for d in dets), Decimal("0"))
        ratio = (bruto / bruto_total) if bruto_total > Decimal("0") else Decimal("1")
        desc_mto = (desc_mto * ratio).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    neto = bruto * (Decimal("1") - desc_pct / Decimal("100")) - desc_mto
    return max(neto, Decimal("0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ── entregar_nota_venta ───────────────────────────────────────────────────────


@transaction.atomic
def entregar_nota_venta(
    nota_venta,
    almacen=None,
    usuario=None,
    *,
    permitir_stock_negativo: bool = False,
    lineas_entrega: list | None = None,
    seriales_por_producto: dict | None = None,
) -> dict:
    """
    Despacha la NotaVenta (total o parcial): mueve stock físico, libera reservas,
    actualiza cantidades entregadas y genera/actualiza CxC.
    """
    from apps.ventas.models import NotaVenta, Pedido

    nota_venta = NotaVenta.objects.select_for_update().get(pk=nota_venta.pk)
    if nota_venta.estado not in ("BORRADOR", "PARCIALMENTE_ENTREGADA"):
        raise VentaError(
            f"Solo se entregan notas en estado BORRADOR o PARCIALMENTE_ENTREGADA. Estado actual: {nota_venta.estado}"
        )

    pedido = None
    if getattr(nota_venta, "id_pedido_origen_id", None):
        pedido = Pedido.objects.select_for_update().get(pk=nota_venta.id_pedido_origen_id)

    if almacen is None:
        almacen = getattr(nota_venta, "id_almacen_reserva", None) or (
            getattr(pedido, "id_almacen_reserva", None) if pedido is not None else None
        )
    if almacen is None:
        raise VentaError("Debe especificar un almacén para despachar la nota de venta.")
    if almacen.id_empresa_id != nota_venta.id_empresa_id:
        raise VentaError("El almacén seleccionado no pertenece a la empresa de la nota de venta.")

    # M6: verificar que el PEDIDO previo fue completado si está configurado como obligatorio.
    pedido_cumplido = pedido is not None and pedido.estado in ("APROBADO", "PARCIALMENTE_ENTREGADO")
    verificar_paso_flujo(nota_venta.id_empresa, "VENTAS", "PEDIDO", pedido_cumplido)

    if pedido and pedido.estado not in ("APROBADO", "PARCIALMENTE_ENTREGADO"):
        raise VentaError(f"El pedido origen debe estar APROBADO para poder entregar. Estado: {pedido.estado}")

    detalles = list(nota_venta.detalles.select_for_update().select_related("id_producto"))
    if not detalles:
        raise VentaError("La nota de venta no tiene líneas de detalle.")

    a_entregar: list[tuple] = []
    if lineas_entrega is None:
        for det in detalles:
            pendiente = Decimal(str(det.cantidad)) - Decimal(str(getattr(det, "cantidad_entregada", 0) or 0))
            if pendiente > Decimal("0"):
                a_entregar.append((det, pendiente))
        if not a_entregar:
            raise VentaError("La nota de venta ya fue entregada en su totalidad.")
    else:
        if not lineas_entrega:
            raise VentaError("Debe indicar al menos una línea para entrega parcial.")
        por_id = {str(d.id_detalle_nota_venta): d for d in detalles}
        por_prod: dict = {}
        for d in detalles:
            por_prod.setdefault(str(d.id_producto_id), []).append(d)
        acum_por_detalle: dict[str, Decimal] = {}
        for item in lineas_entrega:
            if not isinstance(item, dict):
                raise VentaError("Cada línea de entrega debe ser un objeto con cantidad.")
            raw_qty = item.get("cantidad")
            try:
                qty = Decimal(str(raw_qty))
            except Exception as exc:
                raise VentaError("Cantidad inválida en línea de entrega.") from exc
            if qty <= Decimal("0"):
                raise VentaError("La cantidad a entregar debe ser mayor que cero.")

            det = None
            raw_det = item.get("id_detalle") or item.get("id_detalle_nota_venta")
            if raw_det:
                det = por_id.get(str(raw_det))
                if det is None:
                    raise VentaError(f"El detalle {raw_det} no pertenece a la nota de venta.")
            else:
                raw_prod = item.get("id_producto")
                candidatos = por_prod.get(str(raw_prod), [])
                det = next(
                    (c for c in candidatos if Decimal(str(c.cantidad)) - Decimal(str(c.cantidad_entregada or 0)) > 0),
                    candidatos[0] if candidatos else None,
                )
                if det is None:
                    raise VentaError(f"El producto {raw_prod} no pertenece a la nota de venta.")

            key = str(det.id_detalle_nota_venta)
            acum_por_detalle[key] = acum_por_detalle.get(key, Decimal("0")) + qty

        for key, qty in acum_por_detalle.items():
            det = por_id[key]
            pendiente = Decimal(str(det.cantidad)) - Decimal(str(det.cantidad_entregada or 0))
            if qty > pendiente:
                raise VentaError(
                    f"Sobre-entrega no permitida para '{det.id_producto.nombre_producto}': "
                    f"pendiente {pendiente}, solicitado {qty}."
                )
            a_entregar.append((det, qty))

    detalles_pedido = list(pedido.detalles.select_for_update()) if pedido is not None else []
    movimientos = []
    for detalle, cantidad_despacho in a_entregar:
        if getattr(detalle.id_producto, "tipo_producto", None) != "SERVICIO":
            try:
                cant_base, _ = convertir_a_unidad_base(
                    nota_venta.id_empresa,
                    detalle.id_producto,
                    cantidad_despacho,
                    getattr(detalle, "id_unidad_medida", None),
                )
            except MovimientoInvalidoError as exc:
                raise VentaError(str(exc)) from exc
            try:
                liberar_reserva(
                    empresa=nota_venta.id_empresa,
                    producto=detalle.id_producto,
                    variante=None,
                    almacen=almacen,
                    cantidad=cant_base,
                )
            except ReservaInsuficienteError:
                logger.debug(
                    "entregar_nota_venta: sin reserva previa para producto %s (venta directa).",
                    detalle.id_producto,
                )

            seriales_item = None
            if seriales_por_producto:
                seriales_item = seriales_por_producto.get(str(detalle.id_producto_id)) or seriales_por_producto.get(
                    detalle.id_producto_id
                )

            try:
                mov = registrar_movimiento(
                    empresa=nota_venta.id_empresa,
                    fecha_hora_movimiento=timezone.now(),
                    tipo_movimiento="DESPACHO_VENTA",
                    producto=detalle.id_producto,
                    cantidad=cant_base,
                    almacen_origen=almacen,
                    documento_origen_id=nota_venta.id_nota_venta,
                    nombre_modelo_origen="NotaVenta",
                    usuario=usuario,
                    observaciones=f"Entrega nota {nota_venta.numero_nota}",
                    permitir_negativo=permitir_stock_negativo,
                    seriales=seriales_item,
                    ambito=nota_venta.ambito,
                )
            except (StockInsuficienteError, MovimientoInvalidoError) as exc:
                raise VentaError(str(exc)) from exc
            movimientos.append(mov)

        detalle.cantidad_entregada = Decimal(str(detalle.cantidad_entregada or 0)) + cantidad_despacho
        detalle.save(update_fields=["cantidad_entregada"])

        if detalles_pedido:
            restante_sync = cantidad_despacho
            for dp in detalles_pedido:
                if dp.id_producto_id == detalle.id_producto_id and restante_sync > Decimal("0"):
                    disp_dp = max(Decimal(str(dp.cantidad)) - Decimal(str(dp.cantidad_entregada or 0)), Decimal("0"))
                    inc = min(disp_dp, restante_sync)
                    if inc > Decimal("0"):
                        dp.cantidad_entregada = Decimal(str(dp.cantidad_entregada or 0)) + inc
                        dp.save(update_fields=["cantidad_entregada"])
                        restante_sync -= inc

    entrega_completa = all(Decimal(str(d.cantidad_entregada or 0)) >= Decimal(str(d.cantidad)) for d in detalles)
    nota_venta.estado = "ENTREGADA" if entrega_completa else "PARCIALMENTE_ENTREGADA"
    nota_venta.save(update_fields=["estado"])

    if pedido is not None:
        pedido_completo = all(
            Decimal(str(dp.cantidad_entregada or 0)) >= Decimal(str(dp.cantidad)) for dp in detalles_pedido
        )
        pedido.estado = "ENTREGADO" if pedido_completo else "PARCIALMENTE_ENTREGADO"
        pedido.save(update_fields=["estado"])

    cxc = _buscar_cxc_flujo_venta(nota_venta, pedido, para_actualizar=True)
    cot_origen = getattr(nota_venta, "id_cotizacion_origen", None) or (
        getattr(pedido, "id_cotizacion_origen", None) if pedido is not None else None
    )
    moneda_doc_nv = None
    if isinstance(getattr(nota_venta, "documento_json", None), dict) and nota_venta.documento_json.get("id_moneda"):
        from apps.finanzas.models import Moneda

        moneda_doc_nv = Moneda.objects.filter(pk=nota_venta.documento_json["id_moneda"]).first()
    moneda_cxc = (
        getattr(cot_origen, "id_moneda", None)
        or moneda_doc_nv
        or getattr(nota_venta.id_empresa, "id_moneda_base", None)
    )
    if cxc is None:
        from apps.cuentas_por_cobrar.models import CuentaPorCobrar

        cliente = nota_venta.id_cliente
        subtotal = _neto_nota_venta(nota_venta, detalles, solo_entregado=not entrega_completa)
        dias = getattr(cliente, "dias_credito", None) or 30
        documento_json = {
            "id_nota_venta": str(nota_venta.id_nota_venta),
            "ambito": nota_venta.ambito,
        }
        if pedido is not None:
            documento_json["id_pedido"] = str(pedido.id_pedido)
        cxc = CuentaPorCobrar.objects.create(
            cliente=cliente,
            empresa=nota_venta.id_empresa,
            monto=subtotal,
            id_moneda=moneda_cxc,
            tasa_cambio=Decimal("1.000000"),
            fecha_emision=timezone.localdate(),
            fecha_vencimiento=timezone.localdate() + timedelta(days=dias),
            estado="pendiente",
            referencia_externa=nota_venta.numero_nota,
            tipo_operacion="NOTA_VENTA",
            descripcion=f"Nota de venta {nota_venta.numero_nota}",
            documento_json=documento_json,
        )
    else:
        doc_actual = dict(cxc.documento_json) if isinstance(cxc.documento_json, dict) else {}
        doc_actual["id_nota_venta"] = str(nota_venta.id_nota_venta)
        doc_actual["ambito"] = nota_venta.ambito
        if pedido is not None:
            doc_actual["id_pedido"] = str(pedido.id_pedido)
        cxc.documento_json = doc_actual
        if pedido is None:
            cxc.monto = _neto_nota_venta(nota_venta, detalles, solo_entregado=not entrega_completa)
        if cxc.id_moneda_id is None and moneda_cxc is not None:
            cxc.id_moneda = moneda_cxc
        cxc.save(update_fields=["documento_json", "monto", "id_moneda"])

    comision = devengar_comision_venta(nota_venta) if entrega_completa else None

    return {"movimientos": movimientos, "cxc": cxc, "comision": comision}


# ── confirmar_nota_venta ──────────────────────────────────────────────────────


@transaction.atomic
def confirmar_nota_venta(
    nota_venta,
    almacen=None,
    usuario=None,
    *,
    permitir_stock_negativo: bool = False,
    lineas_entrega: list | None = None,
) -> dict:
    """
    Entrega la NotaVenta y genera el asiento contable NOTA_VENTA (R-CODE-11 — CTF-001).
    """
    resultado = entregar_nota_venta(
        nota_venta,
        almacen,
        usuario,
        permitir_stock_negativo=permitir_stock_negativo,
        lineas_entrega=lineas_entrega,
    )
    nota_venta.refresh_from_db()

    asiento = None
    asiento_error = None
    try:
        from apps.contabilidad.services import convertir_a_moneda_base_empresa

        subtotal = _neto_nota_venta(nota_venta, solo_entregado=(nota_venta.estado == "PARCIALMENTE_ENTREGADA"))
        cxc_res = resultado.get("cxc")
        moneda_nv = getattr(cxc_res, "id_moneda", None) if cxc_res is not None else None
        subtotal_mb = convertir_a_moneda_base_empresa(
            subtotal,
            moneda_nv,
            nota_venta.id_empresa,
            fecha=nota_venta.fecha_nota,
        )
        asiento, asiento_error = generar_asiento_o_fallar(
            "NOTA_VENTA",
            nota_venta,
            nota_venta.id_empresa,
            monto=subtotal_mb,
            usuario=usuario,
            ambito=nota_venta.ambito,
        )
    except AsientoError as exc:
        raise VentaError(f"Configure el Mapeo Contable antes de confirmar (contabilidad activa): {exc}") from exc

    resultado["asiento"] = asiento
    resultado["asiento_error"] = asiento_error
    return resultado


# ── emitir_factura_fiscal ─────────────────────────────────────────────────────


def _resolver_tasa_bcv_factura(empresa, moneda, fecha_emision, tasa_explicit=None) -> Decimal:
    """Persiste tasa histórica BCV para facturas en moneda distinta a VES/local si viene 1 o vacía."""
    tasa = Decimal(str(tasa_explicit)) if tasa_explicit is not None else Decimal("1.0000")
    if moneda is None:
        return tasa
    iso = (getattr(moneda, "codigo_iso", "") or "").strip().upper()
    moneda_base = getattr(empresa, "id_moneda_base", None)
    base_iso = (getattr(moneda_base, "codigo_iso", "") or "").strip().upper()
    necesita_tasa = (iso and iso != "VES") or (moneda_base is not None and moneda.pk != moneda_base.pk)
    if not necesita_tasa or tasa > Decimal("1.0000"):
        return tasa.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    from apps.finanzas.models import TasaCambio
    from apps.finanzas.services import TasaCambioError
    from apps.finanzas.services_trimonetario import obtener_tasa_por_tipo

    pais_iso = (getattr(empresa, "pais_codigo_iso", "") or "VE").strip().upper() or "VE"
    # Para facturas en divisa extranjera (ej. USD vs VES) buscar tasa oficial BCV de esa moneda o base
    codigo_consulta = iso if iso != "VES" else base_iso
    if codigo_consulta and codigo_consulta != "VES":
        try:
            tc = obtener_tasa_por_tipo(
                codigo_consulta,
                pais_iso,
                empresa=empresa,
                fecha=fecha_emision,
                solo_oficial_fiscal=True,
            )
            val = Decimal(str(tc.valor_tasa))
            if val > Decimal("0"):
                return val.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        except TasaCambioError:
            pass

    tc_qs = TasaCambio.objects.filter(fecha_tasa__lte=fecha_emision).filter(
        models.Q(id_empresa=empresa) | models.Q(id_empresa__isnull=True)
    )
    order_cols = (models.F("id_empresa_id").desc(nulls_last=True), "-fecha_tasa", "-hora_tasa", "-fecha_creacion")
    if iso != "VES":
        tc_row = tc_qs.filter(id_moneda_origen=moneda).order_by(*order_cols).first()
        if tc_row is None and moneda_base is not None:
            tc_row = tc_qs.filter(id_moneda_origen=moneda_base, id_moneda_destino=moneda).order_by(*order_cols).first()
    else:
        tc_row = tc_qs.filter(id_moneda_destino=moneda).order_by(*order_cols).first()
    if tc_row is not None and Decimal(str(tc_row.valor_tasa)) > Decimal("0"):
        return Decimal(str(tc_row.valor_tasa)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return tasa.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _compensar_asientos_puente_notas(empresa, notas, factura, usuario) -> None:
    """Revierte o anula asientos puente NOTA_VENTA previos para no duplicar ingresos ni CxC."""
    if not notas:
        return
    from apps.contabilidad.models import AsientoContable
    from apps.contabilidad.services import revertir_asiento

    notas_ids = [n.pk for n in notas]
    puentes = (
        AsientoContable.objects.select_for_update()
        .filter(
            id_empresa=empresa,
            nombre_modelo_origen="NotaVenta",
            id_documento_origen__in=notas_ids,
            asiento_revertido__isnull=True,
        )
        .exclude(estado_asiento="ANULADO")
    )
    for puente in puentes:
        if puente.estado_asiento == "APROBADO":
            if not AsientoContable.objects.filter(asiento_revertido=puente).exists():
                revertir_asiento(
                    puente,
                    usuario=usuario,
                    fecha_reversion=factura.fecha_emision,
                    motivo=f"Compensación por facturación fiscal {factura.numero_factura}",
                )
        elif puente.estado_asiento == "BORRADOR":
            puente.estado_asiento = "ANULADO"
            puente.descripcion = f"{puente.descripcion} [Compensado por factura {factura.numero_factura}]"
            puente.save(update_fields=["estado_asiento", "descripcion"])


def _contabilizar_factura_compuesta(
    factura,
    empresa,
    *,
    base_imponible: Decimal,
    monto_iva: Decimal,
    monto_igtf: Decimal,
    usuario,
    es_directa: bool = False,
) -> tuple[Any, Any, str | None]:
    """Genera un único asiento compuesto cuadrado (CxC ↔ Ingresos + IVA + IGTF)."""
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import AsientoError, crear_asiento_compuesto
    from apps.fiscal.models import ConfiguracionFiscalEmpresa

    total_contable = (base_imponible + monto_iva + monto_igtf).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if total_contable <= Decimal("0"):
        return None, None, None

    if not contabilidad_habilitada(empresa):
        adv = _emitir_outbox_asiento_externo(
            empresa=empresa,
            tipo_asiento="FACTURA_VENTA",
            documento=factura,
            monto=total_contable,
            usuario=usuario,
            ambito="FISCAL",
            detalles=[
                {"concepto": "base_imponible", "monto": str(base_imponible)},
                {"concepto": "monto_iva", "monto": str(monto_iva)},
                {"concepto": "monto_igtf", "monto": str(monto_igtf)},
            ],
        )
        return None, None, adv

    moneda_fac = getattr(factura, "id_moneda", None)
    tasa_fac = getattr(factura, "tasa_cambio", None)
    fecha_fac = getattr(factura, "fecha_emision", None) or getattr(factura, "fecha_nota", None)

    mapeo_venta = (
        MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
        .filter(id_empresa=empresa, tipo_asiento="FACTURA_VENTA", activo=True)
        .first()
    )
    if mapeo_venta is None:
        try:
            total_simple_mb = convertir_a_moneda_base_empresa(
                total_contable,
                moneda_fac,
                empresa,
                tasa_documento=tasa_fac,
                fecha=fecha_fac,
            )
            asiento_simple, _ = generar_asiento_o_fallar(
                "FACTURA_VENTA",
                factura,
                empresa,
                monto=total_simple_mb,
                usuario=usuario,
                ambito="FISCAL",
            )
        except AsientoError as exc:
            raise VentaError(f"Error generando asiento contable: {exc}") from exc

        asiento_iva_simple = None
        asiento_iva_err: str | None = None
        if monto_iva > Decimal("0"):
            config_fiscal = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
            iva_obligatorio = bool(config_fiscal and config_fiscal.contribuyente_iva)
            try:
                iva_simple_mb = convertir_a_moneda_base_empresa(
                    monto_iva,
                    moneda_fac,
                    empresa,
                    tasa_documento=tasa_fac,
                    fecha=fecha_fac,
                )
                asiento_iva_simple, asiento_iva_err = generar_asiento_o_fallar(
                    "FACTURA_VENTA_IVA",
                    factura,
                    empresa,
                    monto=iva_simple_mb,
                    usuario=usuario,
                    ambito="FISCAL",
                )
            except AsientoError as exc:
                if iva_obligatorio:
                    raise VentaError(
                        f"Configure el Mapeo Contable de IVA antes de emitir facturas como contribuyente: {exc}"
                    ) from exc
                asiento_iva_err = str(exc)
        return asiento_simple, asiento_iva_simple, asiento_iva_err

    mapeo_iva = (
        MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber")
        .filter(id_empresa=empresa, tipo_asiento="FACTURA_VENTA_IVA", activo=True)
        .first()
    )
    asiento_iva_error: str | None = None
    incluir_iva = False
    if monto_iva > Decimal("0"):
        if mapeo_iva is not None:
            incluir_iva = True
        else:
            config_fiscal = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
            iva_obligatorio = bool(config_fiscal and config_fiscal.contribuyente_iva)
            msg_iva = f"No hay MapeoContable activo para FACTURA_VENTA_IVA en empresa={empresa.pk!s:.8}."
            if iva_obligatorio:
                raise VentaError(
                    f"Configure el Mapeo Contable de IVA antes de emitir facturas como contribuyente: {msg_iva}"
                )
            asiento_iva_error = msg_iva

    cuenta_igtf = None
    if monto_igtf > Decimal("0"):
        mapeo_igtf = (
            MapeoContable.objects.select_related("cuenta_haber")
            .filter(id_empresa=empresa, tipo_asiento="FACTURA_VENTA_IGTF", activo=True)
            .first()
        )
        if mapeo_igtf is not None:
            cuenta_igtf = mapeo_igtf.cuenta_haber
        else:
            cuenta_igtf = PlanCuentas.objects.filter(
                id_empresa=empresa,
                codigo_cuenta="2.1.09",
                activo=True,
                es_imputable=True,
            ).first()

    base_q = convertir_a_moneda_base_empresa(
        base_imponible,
        moneda_fac,
        empresa,
        tasa_documento=tasa_fac,
        fecha=fecha_fac,
    )
    iva_q = (
        convertir_a_moneda_base_empresa(
            monto_iva,
            moneda_fac,
            empresa,
            tasa_documento=tasa_fac,
            fecha=fecha_fac,
        )
        if incluir_iva
        else Decimal("0.00")
    )
    igtf_q = (
        convertir_a_moneda_base_empresa(
            monto_igtf,
            moneda_fac,
            empresa,
            tasa_documento=tasa_fac,
            fecha=fecha_fac,
        )
        if cuenta_igtf is not None
        else Decimal("0.00")
    )
    total_ef_doc = (
        base_imponible
        + (monto_iva if incluir_iva else Decimal("0"))
        + (monto_igtf if cuenta_igtf is not None else Decimal("0"))
    )
    debe_cxc = convertir_a_moneda_base_empresa(
        total_ef_doc,
        moneda_fac,
        empresa,
        tasa_documento=tasa_fac,
        fecha=fecha_fac,
    )
    debe_cxc, base_q = cuadrar_desglose_moneda_base(debe_cxc, base_q, iva_q, igtf_q)
    if debe_cxc <= Decimal("0"):
        return None, None, asiento_iva_error

    lineas: list[dict[str, Any]] = [
        {
            "cuenta": mapeo_venta.cuenta_debe,
            "debe": debe_cxc,
            "haber": Decimal("0.00"),
            "descripcion_detalle": f"CxC Factura Fiscal {factura.numero_factura}",
        },
        {
            "cuenta": mapeo_venta.cuenta_haber,
            "debe": Decimal("0.00"),
            "haber": base_q,
            "descripcion_detalle": f"Ingresos Factura Fiscal {factura.numero_factura}",
        },
    ]
    if iva_q > Decimal("0") and mapeo_iva is not None:
        lineas.append(
            {
                "cuenta": mapeo_iva.cuenta_haber,
                "debe": Decimal("0.00"),
                "haber": iva_q,
                "descripcion_detalle": f"IVA Débito Fiscal {factura.numero_factura}",
            }
        )
    if igtf_q > Decimal("0") and cuenta_igtf is not None:
        lineas.append(
            {
                "cuenta": cuenta_igtf,
                "debe": Decimal("0.00"),
                "haber": igtf_q,
                "descripcion_detalle": f"IGTF Percibido {factura.numero_factura}",
            }
        )

    try:
        asiento = crear_asiento_compuesto(
            empresa=empresa,
            fecha_asiento=factura.fecha_emision,
            documento=factura,
            tipo="FACTURA_VENTA",
            diario=mapeo_venta.id_diario,
            ambito="FISCAL",
            usuario=usuario,
            descripcion=f"Factura Fiscal {factura.numero_factura}",
            lineas=lineas,
        )
    except AsientoError as exc:
        raise VentaError(f"Error generando asiento contable: {exc}") from exc

    asiento_iva = asiento if (monto_iva > Decimal("0") and incluir_iva) else None
    return asiento, asiento_iva, asiento_iva_error


@transaction.atomic
def emitir_factura_fiscal(
    nota_venta=None,
    numero_control: str | None = None,
    numero_factura: str | None = None,
    moneda=None,
    usuario=None,
    *,
    permitir_desde_gerencial: bool = True,
    notas_venta: list | None = None,
    factura_directa_data: dict | None = None,
    detalles_directos: list[dict] | None = None,
    tasa_cambio: Decimal | None = None,
    empresa=None,
    descuento_global_porcentaje: Decimal | None = None,
    descuento_global_monto: Decimal | None = None,
    _skip_auto_split: bool = False,
    _forzar_cxc_independiente: bool = False,
) -> dict:
    """
    Crea FacturaFiscal + DetalleFacturaFiscal (individual, consolidada desde N notas
    o directa), persiste tasa BCV histórica, contabiliza un único asiento compuesto
    (compensando asientos puente NOTA_VENTA previos) y unifica CuentaPorCobrar.
    """
    from datetime import timedelta

    from django.core.exceptions import ValidationError as DjangoValidationError

    from apps.crm.models import Cliente
    from apps.cuentas_por_cobrar.models import AbonoCxC, CuentaPorCobrar
    from apps.finanzas.models import AsignacionPago
    from apps.fiscal.services import PeriodoCerradoError, siguiente_numero, validar_periodo_abierto
    from apps.localizacion.ports import GeneradorDocumentoLegalNoOp
    from apps.localizacion.services import get_localizacion
    from apps.ventas.models import DetalleFacturaFiscal, FacturaFiscal, NotaVenta

    notas_raw = []
    seen_ids = set()
    for item in ([nota_venta] if nota_venta is not None else []) + list(notas_venta or []):
        if item is not None and item.pk not in seen_ids:
            seen_ids.add(item.pk)
            notas_raw.append(item)

    notas: list[NotaVenta] = []
    if notas_raw:
        notas = list(
            NotaVenta.objects.select_for_update(of=("self",))
            .filter(pk__in=[n.pk for n in notas_raw])
            .select_related("id_empresa", "id_cliente", "id_pedido_origen", "id_cotizacion_origen")
            .order_by("pk")
        )
        if len(notas) != len(notas_raw):
            raise VentaError("Alguna nota de venta a facturar no existe.")

        empresa = empresa or notas[0].id_empresa
        cliente_base_id = notas[0].id_cliente_id
        moneda_nota_ref = None
        for nv in notas:
            if nv.id_empresa_id != empresa.pk:
                raise VentaError("No se pueden consolidar notas de venta de distintas empresas.")
            if nv.id_cliente_id != cliente_base_id:
                raise VentaError("No se pueden consolidar notas de venta de clientes distintos.")
            if nv.convertido_a_factura or nv.id_factura_resultante_id is not None or nv.estado == "FACTURADA":
                raise VentaError(f"La nota de venta {nv.numero_nota} ya fue facturada.")
            if FacturaFiscal.objects.filter(notas_venta_consolidadas=nv).exclude(estado="ANULADA").exists():
                raise VentaError(f"La nota de venta {nv.numero_nota} ya forma parte de una factura fiscal.")
            if nv.estado != "ENTREGADA":
                raise VentaError(f"Solo se facturan notas en estado ENTREGADA. Estado actual: {nv.estado}")

            ambito_nota_orig = (getattr(nv, "ambito", "FISCAL") or "FISCAL").strip().upper()
            bloqueada_facturacion = bool((getattr(nv, "documento_json", None) or {}).get("bloquear_facturacion"))
            if ambito_nota_orig == "GERENCIAL" and (bloqueada_facturacion or not permitir_desde_gerencial):
                raise VentaError(
                    "No se puede emitir una factura fiscal SENIAT desde una nota de venta marcada como exclusivamente GERENCIAL."
                )

            mon_nv = getattr(getattr(nv, "id_cotizacion_origen", None), "id_moneda_id", None) or (
                (nv.documento_json or {}).get("id_moneda") if isinstance(nv.documento_json, dict) else None
            )
            if mon_nv is not None:
                mon_nv_str = str(mon_nv)
                if moneda_nota_ref is None:
                    moneda_nota_ref = mon_nv_str
                elif moneda_nota_ref != mon_nv_str:
                    raise VentaError("No se pueden consolidar notas de venta con distinta moneda.")

        cliente = notas[0].id_cliente
        cotizacion_origen = next(
            (getattr(n, "id_cotizacion_origen", None) for n in notas if getattr(n, "id_cotizacion_origen_id", None)),
            None,
        )
    else:
        if factura_directa_data is None:
            raise VentaError("Debe proporcionar al menos una nota de venta o datos directos de factura.")
        empresa = empresa or factura_directa_data.get("id_empresa")
        cliente_raw: Cliente | None = factura_directa_data.get("id_cliente")
        if empresa is None or cliente_raw is None:
            raise VentaError("La factura directa requiere empresa y cliente.")
        cliente = cliente_raw
        cotizacion_origen = factura_directa_data.get("id_cotizacion_origen")

    fecha_emision = (factura_directa_data or {}).get("fecha_emision") or timezone.localdate()
    try:
        validar_periodo_abierto(empresa, fecha_emision)
    except PeriodoCerradoError as exc:
        raise VentaError(str(exc)) from exc

    if moneda is None:
        if factura_directa_data and factura_directa_data.get("id_moneda") is not None:
            moneda = factura_directa_data["id_moneda"]
        elif cotizacion_origen is not None and getattr(cotizacion_origen, "id_moneda", None) is not None:
            moneda = cotizacion_origen.id_moneda
        else:
            moneda = getattr(empresa, "id_moneda_base", None)
    else:
        from apps.finanzas.services import resolver_moneda_empresa

        try:
            moneda = resolver_moneda_empresa(empresa, moneda, solo_activas=False)
        except ValueError as exc:
            raise VentaError(str(exc)) from exc

    bruto_detalles_notas: list[dict[str, Any]] = []
    if notas:
        for nv in notas:
            for d in nv.detalles.select_related("id_producto"):
                bruto_detalles_notas.append(
                    {
                        "id_producto": d.id_producto,
                        "id_variante": None,
                        "cantidad": Decimal(str(d.cantidad)),
                        "precio_unitario": Decimal(str(d.precio_unitario)),
                        "descuento_porcentaje": Decimal(str(getattr(d, "descuento_porcentaje", 0) or 0)),
                        "descuento_monto": Decimal(str(getattr(d, "descuento_monto", 0) or 0)),
                        "subtotal": Decimal(str(d.subtotal)),
                        "observaciones": d.observaciones,
                    }
                )
        lineas_fuente_split = bruto_detalles_notas
    else:
        lineas_fuente_split = list(detalles_directos or [])

    if not _skip_auto_split and empresa is not None:
        from apps.fiscal.models import ConfiguracionFiscalEmpresa

        cfg_limite = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
        max_lineas_cfg = int(getattr(cfg_limite, "max_lineas_factura", 0) or 0)
        modo_limite_cfg = str(getattr(cfg_limite, "modo_limite_lineas", "SIN_LIMITE") or "SIN_LIMITE").strip().upper()
        total_lineas_solicitud = len(lineas_fuente_split)

        if max_lineas_cfg > 0 and modo_limite_cfg != "SIN_LIMITE" and total_lineas_solicitud > max_lineas_cfg:
            if modo_limite_cfg == "BLOQUEAR":
                raise LimiteLineasFacturaError(
                    f"El documento excede el límite máximo configurado de {max_lineas_cfg} líneas imprimibles "
                    f"por factura (total solicitado: {total_lineas_solicitud} líneas)."
                )
            if modo_limite_cfg == "AUTO_SPLIT":
                return _ejecutar_auto_split_facturas(
                    empresa=empresa,
                    cliente=cliente,
                    cotizacion_origen=cotizacion_origen,
                    notas=notas,
                    factura_directa_data=factura_directa_data,
                    lineas_fuente=lineas_fuente_split,
                    max_lineas=max_lineas_cfg,
                    moneda=moneda,
                    tasa_cambio=tasa_cambio,
                    fecha_emision=fecha_emision,
                    usuario=usuario,
                    descuento_global_porcentaje=descuento_global_porcentaje,
                    descuento_global_monto=descuento_global_monto,
                )

    if not numero_factura:
        numero_factura = siguiente_numero(empresa, "FACTURA")
    if not numero_control:
        numero_control = obtener_siguiente_numero_control_fiscal(
            empresa,
            tipo_documento="FACTURA",
            referencia_documento=numero_factura,
        )

    tasa_resuelta = _resolver_tasa_bcv_factura(
        empresa,
        moneda,
        fecha_emision,
        tasa_explicit=tasa_cambio if tasa_cambio is not None else (factura_directa_data or {}).get("tasa_cambio"),
    )

    loc = get_localizacion(empresa, default_pais="VE")

    lineas_detalle: list[dict[str, Any]] = []
    desc_glob_pct = Decimal(
        str(
            descuento_global_porcentaje
            if descuento_global_porcentaje is not None
            else (
                (factura_directa_data or {}).get("descuento_global_porcentaje")
                if factura_directa_data is not None
                else (notas[0].descuento_global_porcentaje if len(notas) == 1 else 0)
            )
            or 0
        )
    )
    desc_glob_mto = Decimal(
        str(
            descuento_global_monto
            if descuento_global_monto is not None
            else (
                (factura_directa_data or {}).get("descuento_global_monto")
                if factura_directa_data is not None
                else sum((Decimal(str(n.descuento_global_monto or 0)) for n in notas), Decimal("0"))
            )
            or 0
        )
    )

    if notas:
        bruto_detalles = bruto_detalles_notas
        bruto_sum = sum((item["subtotal"] for item in bruto_detalles), Decimal("0"))
        subtotal = max(
            bruto_sum * (Decimal("1") - desc_glob_pct / Decimal("100")) - desc_glob_mto,
            Decimal("0"),
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        impuestos = loc["MotorImpuestos"].calcular(
            subtotal=subtotal,
            empresa=empresa,
            contexto={"moneda": moneda},
        )
        monto_iva = Decimal(str(impuestos.get("monto_iva", impuestos.get("iva", Decimal("0")))))
        monto_igtf = Decimal(str(impuestos.get("monto_igtf", impuestos.get("igtf", Decimal("0")))))
        total = subtotal + monto_iva + monto_igtf

        iva_acum = Decimal("0")
        for idx, item in enumerate(bruto_detalles):
            sub_linea = item["subtotal"]
            if bruto_sum > Decimal("0") and monto_iva > Decimal("0"):
                if idx == len(bruto_detalles) - 1:
                    imp_linea = max(monto_iva - iva_acum, Decimal("0")).quantize(
                        Decimal("0.01"), rounding=ROUND_HALF_UP
                    )
                else:
                    imp_linea = (sub_linea * monto_iva / bruto_sum).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    iva_acum += imp_linea
            else:
                imp_linea = Decimal("0.00")
            lineas_detalle.append(
                {
                    **item,
                    "monto_impuesto": imp_linea,
                    "total_linea": (sub_linea + imp_linea).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
                }
            )
    else:
        raw_dets = lineas_fuente_split
        base_sum = Decimal("0")
        iva_sum = Decimal("0")
        for item in raw_dets:
            sub_linea = Decimal(str(item["subtotal"]))
            imp_linea = Decimal(str(item.get("monto_impuesto") or 0))
            tot_linea = Decimal(
                str(item.get("total_linea") if item.get("total_linea") is not None else (sub_linea + imp_linea))
            )
            lineas_detalle.append(
                {
                    "id_producto": item["id_producto"],
                    "id_variante": item.get("id_variante"),
                    "cantidad": Decimal(str(item["cantidad"])),
                    "precio_unitario": Decimal(str(item["precio_unitario"])),
                    "descuento_porcentaje": Decimal(str(item.get("descuento_porcentaje") or 0)),
                    "descuento_monto": Decimal(str(item.get("descuento_monto") or 0)),
                    "subtotal": sub_linea,
                    "monto_impuesto": imp_linea,
                    "total_linea": tot_linea,
                    "observaciones": item.get("observaciones"),
                }
            )
            base_sum += sub_linea
            iva_sum += imp_linea

        fd = factura_directa_data or {}
        if fd.get("monto_total") is not None:
            subtotal = Decimal(str(fd.get("base_imponible") or base_sum))
            monto_iva = Decimal(str(fd.get("monto_iva") if fd.get("monto_iva") is not None else iva_sum))
            monto_igtf = Decimal(str(fd.get("monto_igtf") or 0))
            total = Decimal(str(fd["monto_total"]))
        else:
            neto_base = max(
                base_sum * (Decimal("1") - desc_glob_pct / Decimal("100")) - desc_glob_mto,
                Decimal("0"),
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if neto_base > Decimal("0") and iva_sum == Decimal("0"):
                imp = loc["MotorImpuestos"].calcular(
                    subtotal=neto_base,
                    empresa=empresa,
                    contexto={"moneda": moneda},
                )
                subtotal = neto_base
                monto_iva = Decimal(str(imp.get("monto_iva", imp.get("iva", Decimal("0")))))
                monto_igtf = Decimal(str(fd.get("monto_igtf") or imp.get("monto_igtf", Decimal("0"))))
                total = subtotal + monto_iva + monto_igtf
            else:
                subtotal = neto_base
                monto_iva = iva_sum
                monto_igtf = Decimal(str(fd.get("monto_igtf") or 0))
                total = subtotal + monto_iva + monto_igtf

    fd_extra = factura_directa_data or {}
    pedido_origen_obj = fd_extra.get("id_pedido_origen") or next(
        (nv.id_pedido_origen for nv in notas if getattr(nv, "id_pedido_origen_id", None)),
        None,
    )
    factura = FacturaFiscal.objects.create(
        id_empresa=empresa,
        id_cliente=cliente,
        id_cotizacion_origen=cotizacion_origen,
        id_pedido_origen=pedido_origen_obj,
        id_nota_venta_origen=notas[0] if notas else fd_extra.get("id_nota_venta_origen"),
        numero_control=numero_control,
        numero_factura=numero_factura,
        fecha_emision=fecha_emision,
        fecha_vencimiento=fd_extra.get("fecha_vencimiento"),
        base_imponible=subtotal,
        descuento_global_porcentaje=desc_glob_pct,
        descuento_global_monto=desc_glob_mto,
        monto_iva=monto_iva,
        monto_igtf=monto_igtf,
        monto_total=total,
        id_moneda=moneda,
        tasa_cambio=tasa_resuelta,
        estado="EMITIDA",
        afecta_inventario_fiscal=fd_extra.get("afecta_inventario_fiscal", True),
        observaciones=fd_extra.get("observaciones"),
    )

    if lineas_detalle:
        DetalleFacturaFiscal.objects.bulk_create(
            [
                DetalleFacturaFiscal(
                    id_factura=factura,
                    id_producto=item["id_producto"],
                    id_variante=item.get("id_variante"),
                    cantidad=item["cantidad"],
                    precio_unitario=item["precio_unitario"],
                    descuento_porcentaje=item.get("descuento_porcentaje", Decimal("0.00")),
                    descuento_monto=item.get("descuento_monto", Decimal("0.0000")),
                    subtotal=item["subtotal"],
                    monto_impuesto=item.get("monto_impuesto", Decimal("0.0000")),
                    total_linea=item["total_linea"],
                    observaciones=item.get("observaciones"),
                )
                for item in lineas_detalle
            ]
        )

    if notas:
        factura.notas_venta_consolidadas.set(notas)

    generador = loc["GeneradorDocumentoLegal"]
    try:
        documento_legal = generador.emitir(documento=factura, empresa=empresa)
    except (ValueError, DjangoValidationError):
        es_noop = isinstance(generador, GeneradorDocumentoLegalNoOp)
        documento_legal = {
            "requiere_pie_legal_seniat": not es_noop,
            "noop": es_noop,
        }

    asiento, asiento_iva, asiento_iva_error = _contabilizar_factura_compuesta(
        factura,
        empresa,
        base_imponible=subtotal,
        monto_iva=monto_iva,
        monto_igtf=monto_igtf,
        usuario=usuario,
        es_directa=not bool(notas),
    )
    _compensar_asientos_puente_notas(empresa, notas, factura, usuario)

    for nv in notas:
        nv.convertido_a_factura = True
        nv.id_factura_resultante = factura
        nv.estado = "FACTURADA"
        nv.ambito = "FISCAL"
        nv.save(update_fields=["convertido_a_factura", "id_factura_resultante", "estado", "ambito"])

    # GAP-01 + BUG-A4 + Ola 2C: una sola CuentaPorCobrar por flujo o consolidación (salvo split multi-factura)
    dias_credito = getattr(cliente, "dias_credito", None) or 30
    documento_json_cxc: dict[str, Any] = {
        "id_factura": str(factura.id_factura),
        "ambito": "FISCAL",
        "base_imponible": str(subtotal),
        "monto_iva": str(monto_iva),
        "monto_igtf": str(monto_igtf),
        "monto_total": str(total),
    }
    if factura.id_pedido_origen_id:
        documento_json_cxc["id_pedido"] = str(factura.id_pedido_origen_id)
    if notas:
        documento_json_cxc["id_nota_venta"] = str(notas[0].id_nota_venta)
        if len(notas) > 1:
            documento_json_cxc["notas_consolidadas"] = [str(n.id_nota_venta) for n in notas]
        if getattr(notas[0], "id_pedido_origen_id", None):
            documento_json_cxc["id_pedido"] = str(notas[0].id_pedido_origen_id)

    cxc = None
    if notas and not _forzar_cxc_independiente:
        # Buscar todas las CxCs abiertas del flujo/notas consolidadas y unificarlas en la primera
        q_cxc = models.Q()
        for nv in notas:
            q_cxc |= models.Q(documento_json__id_nota_venta=str(nv.id_nota_venta))
            if getattr(nv, "id_pedido_origen_id", None):
                q_cxc |= models.Q(documento_json__id_pedido=str(nv.id_pedido_origen_id))
        cxcs_existentes = list(
            CuentaPorCobrar.objects.select_for_update(of=("self",))
            .filter(empresa=empresa)
            .filter(q_cxc)
            .order_by("pk")
        )
        if cxcs_existentes:
            cxc = cxcs_existentes[0]
            for secundaria in cxcs_existentes[1:]:
                AbonoCxC.objects.filter(cuenta_por_cobrar=secundaria).update(cuenta_por_cobrar=cxc)
                AsignacionPago.objects.filter(id_cxc=secundaria).update(id_cxc=cxc)
                secundaria.delete()

    if cxc is not None:
        cxc.monto = total
        cxc.id_moneda = moneda
        cxc.tasa_cambio = tasa_resuelta
        cxc.id_factura_fiscal = factura
        cxc.fecha_vencimiento = fecha_emision + timedelta(days=dias_credito)
        cxc.referencia_externa = factura.numero_factura
        cxc.tipo_operacion = "FACTURA_VENTA"
        cxc.descripcion = f"Factura Fiscal {factura.numero_factura}"
        cxc.documento_json = {**(cxc.documento_json or {}), **documento_json_cxc}
        abonado = cxc.abonos.aggregate(s=models.Sum("monto"))["s"] or Decimal("0")
        if abonado >= cxc.monto:
            cxc.estado = "pagada"
        elif abonado > Decimal("0"):
            cxc.estado = "parcial"
        else:
            cxc.estado = "pendiente"
        cxc.save(
            update_fields=[
                "monto",
                "id_moneda",
                "tasa_cambio",
                "id_factura_fiscal",
                "fecha_vencimiento",
                "referencia_externa",
                "tipo_operacion",
                "descripcion",
                "documento_json",
                "estado",
            ]
        )
    else:
        cxc = CuentaPorCobrar.objects.create(
            cliente=cliente,
            empresa=empresa,
            monto=total,
            id_moneda=moneda,
            tasa_cambio=tasa_resuelta,
            id_factura_fiscal=factura,
            fecha_emision=fecha_emision,
            fecha_vencimiento=fecha_emision + timedelta(days=dias_credito),
            estado="pendiente",
            referencia_externa=factura.numero_factura,
            tipo_operacion="FACTURA_VENTA",
            descripcion=f"Factura Fiscal {factura.numero_factura}",
            documento_json=documento_json_cxc,
        )

    return {
        "factura": factura,
        "facturas": [factura],
        "asiento": asiento,
        "asiento_iva": asiento_iva,
        "asiento_iva_error": asiento_iva_error,
        "cxc": cxc,
        "documento_legal": documento_legal,
    }


def _prorratear_descuento_lotes(
    chunks: list[list[dict[str, Any]]],
    descuento_total: Decimal,
) -> list[Decimal]:
    """Distribuye un descuento global fijo proporcionalmente por subtotal de cada lote."""
    if not chunks:
        return []
    if descuento_total <= Decimal("0"):
        return [Decimal("0.00") for _ in chunks]
    subtotales = [sum((Decimal(str(item["subtotal"])) for item in lote), Decimal("0")) for lote in chunks]
    suma_total = sum(subtotales, Decimal("0"))
    if suma_total <= Decimal("0"):
        return [Decimal("0.00") for _ in chunks]
    asignados: list[Decimal] = []
    acum = Decimal("0.00")
    for idx, sub in enumerate(subtotales):
        if idx == len(subtotales) - 1:
            mto = max(descuento_total - acum, Decimal("0.00")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            mto = (descuento_total * sub / suma_total).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            acum += mto
        asignados.append(mto)
    return asignados


def _limpiar_cxcs_preliminares_sin_abonos(empresa, *, pedido=None, notas=None) -> None:
    """Elimina CxCs preliminares sin factura ni abonos antes de emitir N facturas divididas."""
    from apps.cuentas_por_cobrar.models import CuentaPorCobrar

    q_cxc = models.Q()
    if pedido is not None:
        q_cxc |= models.Q(documento_json__id_pedido=str(pedido.id_pedido))
    for nv in notas or []:
        q_cxc |= models.Q(documento_json__id_nota_venta=str(nv.id_nota_venta))
        if getattr(nv, "id_pedido_origen_id", None):
            q_cxc |= models.Q(documento_json__id_pedido=str(nv.id_pedido_origen_id))
    if not q_cxc:
        return

    preliminares = list(
        CuentaPorCobrar.objects.select_for_update(of=("self",))
        .filter(empresa=empresa, id_factura_fiscal__isnull=True)
        .filter(q_cxc)
    )
    for cxc_pre in preliminares:
        tiene_abonos = cxc_pre.abonos.exists() or cxc_pre.asignaciones_pago.exists()
        if not tiene_abonos:
            cxc_pre.delete()


def _ejecutar_auto_split_facturas(
    *,
    empresa,
    cliente,
    cotizacion_origen,
    notas: list,
    factura_directa_data: dict | None,
    lineas_fuente: list[dict[str, Any]],
    max_lineas: int,
    moneda,
    tasa_cambio: Decimal | None,
    fecha_emision: date,
    usuario,
    descuento_global_porcentaje: Decimal | None,
    descuento_global_monto: Decimal | None,
) -> dict[str, Any]:
    """Divide ``M > max_lineas`` líneas en ``ceil(M / max_lineas)`` FacturaFiscal correlativas."""
    from apps.fiscal.services import siguiente_numero

    fd_base = dict(factura_directa_data or {})
    # Evitar arrastrar totales fijos del documento completo a cada sub-factura
    for campo_total in ("monto_total", "base_imponible", "monto_iva", "monto_igtf"):
        fd_base.pop(campo_total, None)

    pedido_origen = fd_base.get("id_pedido_origen") or next(
        (nv.id_pedido_origen for nv in notas if getattr(nv, "id_pedido_origen_id", None)),
        None,
    )
    desc_pct = Decimal(
        str(
            descuento_global_porcentaje
            if descuento_global_porcentaje is not None
            else (
                fd_base.get("descuento_global_porcentaje")
                if factura_directa_data is not None
                else (notas[0].descuento_global_porcentaje if len(notas) == 1 else 0)
            )
            or 0
        )
    )
    desc_mto_total = Decimal(
        str(
            descuento_global_monto
            if descuento_global_monto is not None
            else (
                fd_base.get("descuento_global_monto")
                if factura_directa_data is not None
                else sum((Decimal(str(n.descuento_global_monto or 0)) for n in notas), Decimal("0"))
            )
            or 0
        )
    )

    _limpiar_cxcs_preliminares_sin_abonos(empresa, pedido=pedido_origen, notas=notas)

    chunks = [lineas_fuente[i : i + max_lineas] for i in range(0, len(lineas_fuente), max_lineas)]
    descuentos_lote = _prorratear_descuento_lotes(chunks, desc_mto_total)

    resultados: list[dict[str, Any]] = []
    ultimo_control: str | None = None
    obs_base = str(fd_base.get("observaciones") or "").strip()

    for idx, (chunk, desc_chunk) in enumerate(zip(chunks, descuentos_lote, strict=True), start=1):
        nro_fact = siguiente_numero(empresa, "FACTURA")
        nro_ctrl = obtener_siguiente_numero_control_fiscal(
            empresa,
            tipo_documento="FACTURA",
            referencia_documento=nro_fact,
            evitar_colision=ultimo_control,
        )
        ultimo_control = nro_ctrl
        etiqueta_parte = f"Parte {idx}/{len(chunks)}"
        obs_parte = f"{obs_base} ({etiqueta_parte})".strip() if obs_base else etiqueta_parte

        fd_chunk = {
            **fd_base,
            "id_empresa": empresa,
            "id_cliente": cliente,
            "id_cotizacion_origen": cotizacion_origen,
            "id_pedido_origen": pedido_origen,
            "id_nota_venta_origen": notas[0] if notas else fd_base.get("id_nota_venta_origen"),
            "fecha_emision": fecha_emision,
            "observaciones": obs_parte,
        }
        res_parte = emitir_factura_fiscal(
            numero_factura=nro_fact,
            numero_control=nro_ctrl,
            moneda=moneda,
            usuario=usuario,
            factura_directa_data=fd_chunk,
            detalles_directos=chunk,
            tasa_cambio=tasa_cambio,
            empresa=empresa,
            descuento_global_porcentaje=desc_pct,
            descuento_global_monto=desc_chunk,
            _skip_auto_split=True,
            _forzar_cxc_independiente=True,
        )
        if notas:
            res_parte["factura"].notas_venta_consolidadas.set(notas)
        resultados.append(res_parte)

    primera_factura = resultados[0]["factura"]
    if notas:
        _compensar_asientos_puente_notas(empresa, notas, primera_factura, usuario)
        for nv in notas:
            nv.convertido_a_factura = True
            nv.id_factura_resultante = primera_factura
            nv.estado = "FACTURADA"
            nv.ambito = "FISCAL"
            nv.save(update_fields=["convertido_a_factura", "id_factura_resultante", "estado", "ambito"])

    return {
        **resultados[0],
        "facturas": [r["factura"] for r in resultados],
        "resultados_split": resultados,
        "total_facturas_emitidas": len(resultados),
    }


@transaction.atomic
def emitir_facturas_desde_pedido_con_split(
    pedido,
    *,
    usuario=None,
    moneda=None,
    tasa_cambio: Decimal | None = None,
    fecha_emision: date | None = None,
    max_lineas_override: int | None = None,
) -> list[dict[str, Any]]:
    """Emite 1 o N ``FacturaFiscal`` correlativas desde un ``Pedido`` respetando límite de forma libre.

    - Si ``modo_limite_lineas == "BLOQUEAR"`` (y no se pasa ``max_lineas_override``) y el pedido
      excede ``max_lineas_factura``, lanza ``LimiteLineasFacturaError``.
    - Si ``modo_limite_lineas == "AUTO_SPLIT"`` o se pasa ``max_lineas_override``, divide las
      ``M`` líneas del pedido en ``ceil(M / max_lineas)`` facturas fiscales correlativas, cada
      una con su propio ``numero_factura``, ``numero_control`` secuencial, IVA/totales exactos,
      ``CuentaPorCobrar`` y ``AsientoContable``, todas vinculadas a ``id_pedido_origen = pedido``.
    """
    from apps.fiscal.models import ConfiguracionFiscalEmpresa
    from apps.fiscal.services import siguiente_numero
    from apps.ventas.models import FacturaFiscal, Pedido

    pedido = (
        Pedido.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_cliente", "id_cotizacion_origen")
        .get(pk=pedido.pk)
    )
    if pedido.estado in ("CANCELADO", "RECHAZADO"):
        raise VentaError(f"No se puede facturar un pedido en estado {pedido.estado}.")

    empresa = pedido.id_empresa
    if FacturaFiscal.objects.filter(id_empresa=empresa, id_pedido_origen=pedido).exclude(estado="ANULADA").exists():
        raise VentaError(f"El pedido {pedido.numero_pedido} ya tiene facturas fiscales emitidas.")

    detalles = list(pedido.detalles.select_related("id_producto").order_by("pk"))
    if not detalles:
        raise VentaError("El pedido no tiene líneas de detalle para facturar.")

    cfg_fiscal = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
    cfg_max = int(getattr(cfg_fiscal, "max_lineas_factura", 0) or 0)
    cfg_modo = str(getattr(cfg_fiscal, "modo_limite_lineas", "SIN_LIMITE") or "SIN_LIMITE").strip().upper()

    if max_lineas_override is not None:
        tamano_lote = int(max_lineas_override)
        if tamano_lote <= 0:
            raise VentaError("El parámetro max_lineas_override debe ser mayor a cero.")
    else:
        if cfg_max > 0 and cfg_modo == "BLOQUEAR" and len(detalles) > cfg_max:
            raise LimiteLineasFacturaError(
                f"El pedido {pedido.numero_pedido} excede el límite máximo configurado de {cfg_max} "
                f"líneas imprimibles por factura (total del pedido: {len(detalles)} líneas)."
            )
        if cfg_max > 0 and cfg_modo == "AUTO_SPLIT":
            tamano_lote = cfg_max
        else:
            tamano_lote = len(detalles)

    lineas_fuente: list[dict[str, Any]] = [
        {
            "id_producto": d.id_producto,
            "id_variante": None,
            "cantidad": Decimal(str(d.cantidad)),
            "precio_unitario": Decimal(str(d.precio_unitario)),
            "descuento_porcentaje": Decimal(str(getattr(d, "descuento_porcentaje", 0) or 0)),
            "descuento_monto": Decimal(str(getattr(d, "descuento_monto", 0) or 0)),
            "subtotal": Decimal(str(d.subtotal)),
            "observaciones": d.observaciones,
        }
        for d in detalles
    ]

    fecha_ef = fecha_emision or timezone.localdate()
    moneda_ef = (
        moneda
        or (getattr(pedido.id_cotizacion_origen, "id_moneda", None) if pedido.id_cotizacion_origen_id else None)
        or getattr(empresa, "id_moneda_base", None)
    )

    if len(lineas_fuente) > tamano_lote:
        split_res = _ejecutar_auto_split_facturas(
            empresa=empresa,
            cliente=pedido.id_cliente,
            cotizacion_origen=pedido.id_cotizacion_origen,
            notas=[],
            factura_directa_data={
                "id_empresa": empresa,
                "id_cliente": pedido.id_cliente,
                "id_cotizacion_origen": pedido.id_cotizacion_origen,
                "id_pedido_origen": pedido,
                "fecha_emision": fecha_ef,
                "observaciones": pedido.observaciones or f"Pedido {pedido.numero_pedido}",
            },
            lineas_fuente=lineas_fuente,
            max_lineas=tamano_lote,
            moneda=moneda_ef,
            tasa_cambio=tasa_cambio,
            fecha_emision=fecha_ef,
            usuario=usuario,
            descuento_global_porcentaje=Decimal(str(pedido.descuento_global_porcentaje or 0)),
            descuento_global_monto=Decimal(str(pedido.descuento_global_monto or 0)),
        )
        return list(split_res["resultados_split"])

    _limpiar_cxcs_preliminares_sin_abonos(empresa, pedido=pedido, notas=[])
    nro_fact = siguiente_numero(empresa, "FACTURA")
    nro_ctrl = obtener_siguiente_numero_control_fiscal(
        empresa,
        tipo_documento="FACTURA",
        referencia_documento=nro_fact,
    )
    unico = emitir_factura_fiscal(
        numero_factura=nro_fact,
        numero_control=nro_ctrl,
        moneda=moneda_ef,
        usuario=usuario,
        factura_directa_data={
            "id_empresa": empresa,
            "id_cliente": pedido.id_cliente,
            "id_cotizacion_origen": pedido.id_cotizacion_origen,
            "id_pedido_origen": pedido,
            "fecha_emision": fecha_ef,
            "observaciones": pedido.observaciones or f"Pedido {pedido.numero_pedido}",
        },
        detalles_directos=lineas_fuente,
        tasa_cambio=tasa_cambio,
        empresa=empresa,
        descuento_global_porcentaje=Decimal(str(pedido.descuento_global_porcentaje or 0)),
        descuento_global_monto=Decimal(str(pedido.descuento_global_monto or 0)),
        _skip_auto_split=True,
        _forzar_cxc_independiente=True,
    )
    return [unico]


# ── registrar_devolucion_pos (1.G) ────────────────────────────────────────────


def _cantidades_devueltas_por_producto(nota_venta) -> dict:
    """
    Acumulado de cantidades ya devueltas de una venta, por producto.

    Cuenta solo devoluciones vivas (PENDIENTE/APROBADA/PROCESADA); las
    RECHAZADAS y ANULADAS no consumen el cupo devolvible.
    """
    from apps.ventas.models import DetalleDevolucionVenta

    filas = (
        DetalleDevolucionVenta.objects.filter(
            id_devolucion__id_nota_venta_origen=nota_venta,
            id_devolucion__id_empresa=nota_venta.id_empresa,
            id_devolucion__estado__in=("PENDIENTE", "APROBADA", "PROCESADA"),
        )
        .values("id_producto")
        .annotate(total=models.Sum("cantidad_devuelta"))
    )
    return {fila["id_producto"]: fila["total"] for fila in filas}


def _factura_de_la_venta(nota_venta):
    """FacturaFiscal viva de la venta (None si la venta no fue fiscal)."""
    factura = getattr(nota_venta, "id_factura_resultante", None)
    if factura is None:
        return None
    if factura.id_empresa_id != nota_venta.id_empresa_id:  # R-CODE-1: defensa en profundidad
        return None
    return factura


def _resolver_costo_original_devolucion(
    empresa,
    producto,
    almacen=None,
    *,
    nota_venta=None,
    factura=None,
) -> Decimal | None:
    """Resuelve el costo unitario real de la capa/lote consumida en el despacho original."""
    from apps.inventario.models import MovimientoInventario, ValoracionInventario

    nota_ids = []
    if nota_venta is not None:
        nota_ids.append(nota_venta.pk)
    if factura is not None:
        if getattr(factura, "id_nota_venta_origen_id", None):
            nota_ids.append(factura.id_nota_venta_origen_id)
        for nv in factura.notas_venta_consolidadas.all():
            nota_ids.append(nv.pk)

    if nota_ids:
        movs_despacho = MovimientoInventario.objects.filter(
            id_empresa=empresa,
            tipo_movimiento="DESPACHO_VENTA",
            id_producto=producto,
            id_documento_origen__in=nota_ids,
        )
        if almacen is not None and movs_despacho.filter(id_almacen_origen=almacen).exists():
            movs_despacho = movs_despacho.filter(id_almacen_origen=almacen)

        vals = ValoracionInventario.objects.filter(id_movimiento__in=movs_despacho, sentido="SALIDA")
        agg = vals.aggregate(tot_val=models.Sum("valor_total"), tot_qty=models.Sum("cantidad"))
        if agg["tot_qty"] and Decimal(str(agg["tot_qty"])) > Decimal("0"):
            return (Decimal(str(agg["tot_val"])) / Decimal(str(agg["tot_qty"]))).quantize(
                Decimal("0.0001"), rounding=ROUND_HALF_UP
            )
        mov_prim = movs_despacho.filter(costo_unitario_movimiento__gt=0).order_by("-fecha_hora_movimiento").first()
        if mov_prim is not None and mov_prim.costo_unitario_movimiento:
            return Decimal(str(mov_prim.costo_unitario_movimiento)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    val_reciente = (
        ValoracionInventario.objects.filter(
            id_empresa=empresa, id_producto=producto, sentido="SALIDA", costo_unitario__gt=0
        )
        .order_by("-fecha_creacion")
        .first()
    )
    if val_reciente is not None:
        return Decimal(str(val_reciente.costo_unitario)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    costo_prom = Decimal(str(getattr(producto, "costo_promedio", 0) or 0))
    return costo_prom if costo_prom > Decimal("0") else None


def _revertir_costo_venta_devolucion(
    empresa,
    documento,
    *,
    monto_costo: Decimal,
    usuario,
    ambito: str,
) -> Any:
    """Reversa COGS (DR Inventario / CR Costo de Ventas) al costo real reingresado."""
    monto_q = Decimal(str(monto_costo or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if monto_q <= Decimal("0"):
        return None
    if not contabilidad_habilitada(empresa):
        _emitir_outbox_asiento_externo(
            empresa=empresa,
            tipo_asiento="COSTO_VENTA",
            documento=documento,
            monto=monto_q,
            usuario=usuario,
            ambito=ambito,
        )
        return None
    from apps.contabilidad.models import MapeoContable
    from apps.contabilidad.services import AsientoError, crear_asiento_compuesto

    mapeo_cogs = (
        MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
        .filter(id_empresa=empresa, tipo_asiento="COSTO_VENTA", activo=True)
        .first()
    )
    if mapeo_cogs is None:
        if contabilidad_habilitada(empresa):
            raise VentaError("Configure el Mapeo Contable COSTO_VENTA para revertir costo de devolución.")
        return None
    try:
        return crear_asiento_compuesto(
            empresa=empresa,
            documento=documento,
            tipo="COSTO_VENTA",
            diario=mapeo_cogs.id_diario,
            ambito=ambito,
            usuario=usuario,
            descripcion=f"Reverso costo de ventas por devolución {documento}",
            lineas=[
                {
                    "cuenta": mapeo_cogs.cuenta_haber,
                    "debe": monto_q,
                    "haber": Decimal("0.00"),
                    "descripcion_detalle": "Reingreso de inventario por devolución",
                },
                {
                    "cuenta": mapeo_cogs.cuenta_debe,
                    "debe": Decimal("0.00"),
                    "haber": monto_q,
                    "descripcion_detalle": "Reverso costo de ventas por devolución",
                },
            ],
        )
    except AsientoError as exc:
        raise VentaError(f"Error revirtiendo costo de ventas en devolución: {exc}") from exc


def _revertir_comision_proporcional(nota_venta, monto_base_devuelto: Decimal, *, referencia: str = "") -> Any:
    """Reversa proporcionalmente ComisionVenta asociada a la nota devuelta (idempotente por referencia)."""
    if nota_venta is None or monto_base_devuelto <= Decimal("0"):
        return None
    from apps.ventas.models import ComisionVenta

    comision = (
        ComisionVenta.objects.select_for_update().filter(nota_venta=nota_venta).exclude(estado="ANULADA").first()
    )
    if comision is None:
        return None

    detalle = (
        dict(comision.detalle_json) if isinstance(comision.detalle_json, dict) else {"lineas": comision.detalle_json}
    )
    refs_aplicadas = list(detalle.get("reversiones_referencia") or [])
    if referencia and referencia in refs_aplicadas:
        return comision

    if comision.estado == "LIQUIDADA":
        logger.warning(
            "Comisión %s ya está LIQUIDADA; requiere ajuste manual en próxima liquidación tras devolución %s.",
            comision.pk,
            referencia,
        )
        return comision

    bruto_nota = sum((Decimal(str(d.subtotal)) for d in nota_venta.detalles.all()), Decimal("0"))
    denominador = bruto_nota if bruto_nota > Decimal("0") else Decimal(str(comision.base_comisionable))
    if denominador <= Decimal("0"):
        return comision

    ratio = min(Decimal("1"), Decimal(str(monto_base_devuelto)) / denominador)
    base_orig = Decimal(str(detalle.get("base_original") or comision.base_comisionable))
    monto_orig = Decimal(str(detalle.get("monto_original") or comision.monto))
    if "base_original" not in detalle:
        detalle["base_original"] = str(base_orig)
        detalle["monto_original"] = str(monto_orig)

    rebaja_base = (base_orig * ratio).quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)
    rebaja_monto = (monto_orig * ratio).quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)

    comision.base_comisionable = max(Decimal(str(comision.base_comisionable)) - rebaja_base, Decimal("0.0000"))
    comision.monto = max(Decimal(str(comision.monto)) - rebaja_monto, Decimal("0.0000"))
    if comision.monto == Decimal("0.0000"):
        comision.estado = "ANULADA"
    if referencia:
        refs_aplicadas.append(referencia)
        detalle["reversiones_referencia"] = refs_aplicadas
    comision.detalle_json = detalle
    comision.save(update_fields=["base_comisionable", "monto", "estado", "detalle_json"])
    return comision


@transaction.atomic
def registrar_devolucion_pos(
    nota_venta,
    lineas,
    almacen,
    usuario,
    metodo_pago,
    motivo: str = "CAMBIO_CLIENTE",
    observaciones: str | None = None,
) -> dict:
    """
    Registra la devolución (total o parcial por líneas) de una venta POS, todo
    en UNA transacción (R-CODE-11):

      1. Reingreso del stock al almacén (MovimientoInventario tipo ENTRADA por línea).
      2. Nota de crédito:
         - venta FISCAL (la nota tiene FacturaFiscal viva) → NotaCreditoFiscal
           espejo de la factura: correlativo NOTA_CREDITO, numero_control
           compartido con la factura e IVA proporcional al de la factura;
         - venta NO fiscal → NotaCreditoVenta interna (correlativo NOTA_CREDITO_VENTA),
           enlazada en DevolucionVenta.id_nota_credito_generada.
      3. Reverso del dinero: Pago EGRESO sobre la caja física de la SESIÓN DE
         CAJA ABIERTA del usuario + registrar_efectos_pago (TransaccionFinanciera
         y saldos) — el mismo mecanismo con el que el POS registró el cobro.
      4. Asiento contable de reverso (espejo del asiento de venta):
         DEVOLUCION_VENTA por el total devuelto y DEVOLUCION_VENTA_IVA por el
         IVA (política H-BUG-2: obligatorio si la empresa es contribuyente).

    Validaciones: venta ENTREGADA o FACTURADA, almacén y método de pago de la
    misma empresa (R-CODE-1), líneas de la venta original, y acumulado por
    producto: nunca se devuelve más de lo vendido (lock de la venta para
    serializar devoluciones concurrentes).

    Args:
        nota_venta:   NotaVenta original (la venta POS a devolver).
        lineas:       iterable de dicts {"id_detalle": uuid, "cantidad": Decimal-able}
                      con id_detalle = pk de DetalleNotaVenta de la venta.
        almacen:      Almacen que recibe el reingreso de stock.
        usuario:      Usuarios que registra la devolución (cajero).
        metodo_pago:  MetodoPago con el que se reembolsa.
        motivo:       choice de DevolucionVenta.motivo_devolucion.
        observaciones: texto libre opcional.

    Returns:
        dict con devolucion, nota_credito_fiscal | nota_credito_venta, pago,
        movimientos, sesion_caja, asiento/asiento_error, asiento_iva/asiento_iva_error.
    """
    from apps.finanzas.models import Pago, SesionCajaFisica
    from apps.finanzas.services import TasaCambioError, registrar_efectos_pago
    from apps.fiscal.services import siguiente_numero
    from apps.ventas.models import (
        DetalleDevolucionVenta,
        DetalleNotaCreditoFiscal,
        DetalleNotaCreditoVenta,
        DevolucionVenta,
        NotaCreditoFiscal,
        NotaCreditoVenta,
        NotaVenta,
    )

    from apps.core.base_models import resolver_ambito_documento

    # Lock de la venta: dos devoluciones simultáneas de la misma venta deben
    # serializar el chequeo de "no devolver más de lo vendido".
    nota_venta = NotaVenta.objects.select_for_update().get(pk=nota_venta.pk)
    empresa = nota_venta.id_empresa
    ambito_nota = resolver_ambito_documento(nota_venta)

    # Enforcement de cierre de período fiscal: la devolución emite una nota de
    # crédito (fiscal o interna) con fecha de hoy; si ese período está cerrado
    # no se puede emitir ni modificar el documento (riesgo SENIAT).
    from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

    try:
        validar_periodo_abierto(empresa, timezone.now().date())
    except PeriodoCerradoError as exc:
        raise VentaError(str(exc)) from exc

    if nota_venta.estado not in ("ENTREGADA", "FACTURADA"):
        raise VentaError(
            "Solo se devuelven ventas ENTREGADAS o FACTURADAS (la mercancía debe "
            f"haber salido del almacén). Estado actual: {nota_venta.estado}"
        )
    if almacen.id_empresa_id != empresa.pk:  # R-CODE-1
        raise VentaError("El almacén no pertenece a la empresa de la venta.")
    if metodo_pago.empresa_id is not None and metodo_pago.empresa_id != empresa.pk:  # R-CODE-1
        raise VentaError("El método de pago no pertenece a la empresa de la venta.")

    factura = _factura_de_la_venta(nota_venta)
    if factura is not None and factura.estado == "ANULADA":
        raise VentaError("La factura de la venta está ANULADA; no se puede emitir nota de crédito.")

    motivos_validos = {m for m, _ in (DevolucionVenta._meta.get_field("motivo_devolucion").choices or ())}
    if motivo not in motivos_validos:
        raise VentaError(f"Motivo de devolución inválido: {motivo!r}. Válidos: {sorted(motivos_validos)}")

    # ── Sesión de caja abierta del cajero (el reembolso sale de SU caja) ─────
    sesion = (
        SesionCajaFisica.objects.select_related("caja_fisica")
        .filter(empresa=empresa, usuario=usuario, estado="ABIERTA")
        .order_by("-fecha_apertura")
        .first()
    )
    if sesion is None:
        raise VentaError("Se requiere una sesión de caja ABIERTA para registrar la devolución.")

    # ── Validar líneas contra la venta original ──────────────────────────────
    detalles_venta = {str(d.id_detalle_nota_venta): d for d in nota_venta.detalles.select_related("id_producto")}
    if not detalles_venta:
        raise VentaError("La venta no tiene líneas de detalle.")
    if not lineas:
        raise VentaError("Indica al menos una línea a devolver.")

    solicitadas: list[tuple] = []  # [(detalle, cantidad)]
    solicitado_por_producto: dict = {}
    for linea in lineas:
        id_detalle = str(linea.get("id_detalle") or "")
        detalle = detalles_venta.get(id_detalle)
        if detalle is None:
            raise VentaError(f"La línea {id_detalle or '?'} no pertenece a esta venta.")
        try:
            cantidad = Decimal(str(linea.get("cantidad")))
        except Exception as exc:  # InvalidOperation/TypeError → entrada inválida
            raise VentaError(f"Cantidad inválida para la línea {id_detalle}.") from exc
        if cantidad <= 0:
            raise VentaError("La cantidad a devolver debe ser mayor que cero.")
        solicitadas.append((detalle, cantidad))
        pid = detalle.id_producto_id
        solicitado_por_producto[pid] = solicitado_por_producto.get(pid, Decimal("0")) + cantidad

    # No devolver más de lo vendido: acumulado por producto contra la venta.
    vendido_por_producto: dict = {}
    for d in detalles_venta.values():
        vendido_por_producto[d.id_producto_id] = vendido_por_producto.get(d.id_producto_id, Decimal("0")) + d.cantidad
    devuelto_por_producto = _cantidades_devueltas_por_producto(nota_venta)
    for pid, cantidad_nueva in solicitado_por_producto.items():
        vendido = vendido_por_producto.get(pid, Decimal("0"))
        ya_devuelto = devuelto_por_producto.get(pid, Decimal("0"))
        if ya_devuelto + cantidad_nueva > vendido:
            producto = next(d.id_producto for d in detalles_venta.values() if d.id_producto_id == pid)
            raise VentaError(
                f"No se puede devolver más de lo vendido para '{producto.nombre_producto}': "
                f"vendido {vendido}, ya devuelto {ya_devuelto}, solicitado {cantidad_nueva}."
            )

    # ── Montos (R-CODE-4: Decimal siempre) ───────────────────────────────────
    CENT = Decimal("0.01")
    lineas_calculadas = []  # [(detalle, cantidad, subtotal, iva_linea)]
    base_devuelta = Decimal("0")
    iva_devuelto = Decimal("0")
    for detalle, cantidad in solicitadas:
        subtotal = (cantidad * detalle.precio_unitario).quantize(Decimal("0.0001"))
        # IVA espejo de la factura: proporcional a la tasa efectiva facturada
        # (monto_iva/base_imponible), NO a la tasa vigente — la NC debe reflejar
        # el impuesto realmente cobrado en la factura original.
        iva_linea = Decimal("0")
        if factura is not None and factura.base_imponible and factura.base_imponible > 0:
            iva_linea = (subtotal * factura.monto_iva / factura.base_imponible).quantize(CENT, rounding=ROUND_HALF_UP)
        lineas_calculadas.append((detalle, cantidad, subtotal, iva_linea))
        base_devuelta += subtotal
        iva_devuelto += iva_linea
    total_devuelto = base_devuelta + iva_devuelto

    moneda = factura.id_moneda if factura is not None else getattr(empresa, "id_moneda_base", None)
    if moneda is None:
        raise VentaError("Configure la moneda base de la empresa antes de registrar devoluciones.")

    # ── Documento de devolución ──────────────────────────────────────────────
    hoy = timezone.now().date()
    devolucion = DevolucionVenta.objects.create(
        id_empresa=empresa,
        id_cliente=nota_venta.id_cliente,
        id_factura_origen=factura,
        id_nota_venta_origen=nota_venta,
        numero_devolucion=siguiente_numero(empresa, "DEVOLUCION"),
        fecha_devolucion=hoy,
        motivo_devolucion=motivo,
        estado="PROCESADA",
        monto_total=total_devuelto,
        id_moneda=moneda,
        observaciones=observaciones,
    )
    DetalleDevolucionVenta.objects.bulk_create(
        [
            DetalleDevolucionVenta(
                id_devolucion=devolucion,
                id_producto=detalle.id_producto,
                cantidad_devuelta=cantidad,
                precio_unitario=detalle.precio_unitario,
                subtotal=subtotal,
                estado_producto="BUENO",
                accion_inventario="REINTEGRAR",
            )
            for detalle, cantidad, subtotal, _iva in lineas_calculadas
        ]
    )

    # ── 1. Reingreso de stock al costo original de capa/lote consumida ──────
    movimientos = []
    costo_total_reingreso = Decimal("0.00")
    for detalle, cantidad, _subtotal, _iva in lineas_calculadas:
        if getattr(detalle.id_producto, "tipo_producto", None) == "SERVICIO":
            continue
        costo_orig = _resolver_costo_original_devolucion(
            empresa,
            detalle.id_producto,
            almacen,
            nota_venta=nota_venta,
            factura=factura,
        )
        try:
            mov = registrar_movimiento(
                empresa=empresa,
                fecha_hora_movimiento=timezone.now(),
                tipo_movimiento="ENTRADA",
                producto=detalle.id_producto,
                cantidad=cantidad,
                almacen_destino=almacen,
                costo_unitario=costo_orig,
                documento_origen_id=devolucion.id_devolucion,
                nombre_modelo_origen="DevolucionVenta",
                usuario=usuario,
                observaciones=(f"Devolución {devolucion.numero_devolucion} de venta {nota_venta.numero_nota}"),
                ambito=ambito_nota,
            )
        except (StockInsuficienteError, MovimientoInvalidoError) as exc:
            raise VentaError(str(exc)) from exc
        movimientos.append(mov)
        if costo_orig is not None and costo_orig > Decimal("0"):
            costo_total_reingreso += (costo_orig * cantidad).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    _revertir_costo_venta_devolucion(
        empresa,
        devolucion,
        monto_costo=costo_total_reingreso,
        usuario=usuario,
        ambito=ambito_nota,
    )
    _revertir_comision_proporcional(nota_venta, base_devuelta, referencia=devolucion.numero_devolucion)

    # ── 2. Nota de crédito (fiscal si la venta fue fiscal) ───────────────────
    nota_credito_fiscal = None
    nota_credito_venta = None
    nota_credito: NotaCreditoFiscal | NotaCreditoVenta
    if factura is not None:
        numero_nc_fiscal = siguiente_numero(empresa, "NOTA_CREDITO")
        numero_ctrl_nc = obtener_siguiente_numero_control_fiscal(
            empresa,
            tipo_documento="NOTA_CREDITO",
            referencia_documento=numero_nc_fiscal,
            evitar_colision=factura.numero_control,
        )
        nota_credito_fiscal = NotaCreditoFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=nota_venta.id_cliente,
            id_factura_origen=factura,
            numero_nota_credito=numero_nc_fiscal,
            numero_control=numero_ctrl_nc,
            fecha_emision=hoy,
            base_imponible=base_devuelta,
            monto_iva=iva_devuelto,
            monto_total=total_devuelto,
            id_moneda=factura.id_moneda,
            tasa_cambio=factura.tasa_cambio,
            motivo="DEVOLUCION",
            estado="EMITIDA",
            observaciones=(f"Devolución {devolucion.numero_devolucion} de factura {factura.numero_factura}"),
        )
        DetalleNotaCreditoFiscal.objects.bulk_create(
            [
                DetalleNotaCreditoFiscal(
                    id_nota_credito_fiscal=nota_credito_fiscal,
                    id_producto=detalle.id_producto,
                    cantidad=cantidad,
                    precio_unitario=detalle.precio_unitario,
                    subtotal=subtotal,
                    monto_impuesto=iva_linea,
                    total_linea=subtotal + iva_linea,
                )
                for detalle, cantidad, subtotal, iva_linea in lineas_calculadas
            ]
        )
        nota_credito = nota_credito_fiscal
    else:
        nota_credito_venta = NotaCreditoVenta.objects.create(
            id_empresa=empresa,
            id_cliente=nota_venta.id_cliente,
            numero_nota_credito=siguiente_numero(empresa, "NOTA_CREDITO_VENTA"),
            fecha_emision=hoy,
            motivo="DEVOLUCION",
            monto_total=total_devuelto,
            id_moneda=moneda,
            estado="APLICADA",
            observaciones=(f"Devolución {devolucion.numero_devolucion} de venta {nota_venta.numero_nota}"),
        )
        DetalleNotaCreditoVenta.objects.bulk_create(
            [
                DetalleNotaCreditoVenta(
                    id_nota_credito=nota_credito_venta,
                    id_producto=detalle.id_producto,
                    cantidad=cantidad,
                    precio_unitario=detalle.precio_unitario,
                    subtotal=subtotal,
                    monto_impuesto=iva_linea,
                    total_linea=subtotal + iva_linea,
                )
                for detalle, cantidad, subtotal, iva_linea in lineas_calculadas
            ]
        )
        devolucion.id_nota_credito_generada = nota_credito_venta
        devolucion.save(update_fields=["id_nota_credito_generada"])
        nota_credito = nota_credito_venta

    # ── 3. Reverso del dinero (Pago EGRESO en la caja de la sesión) ──────────
    # Mismo mecanismo del cobro POS (Pago + registrar_efectos_pago): la
    # TransaccionFinanciera EGRESO queda asociada a la caja física de la sesión.
    pago = Pago.objects.create(
        id_empresa=empresa,
        tipo_operacion="EGRESO",
        tipo_documento="NOTA_CREDITO_VENTA",
        id_documento=nota_credito.pk,
        fecha_pago=timezone.now(),
        monto=total_devuelto,
        id_moneda=moneda,
        tasa=Decimal("1"),
        id_metodo_pago=metodo_pago,
        referencia=devolucion.numero_devolucion,
        observaciones=f"Reembolso devolución {devolucion.numero_devolucion}",
        id_caja_fisica=sesion.caja_fisica,
        id_usuario_registro=usuario,
    )
    try:
        registrar_efectos_pago(pago)
    except TasaCambioError as exc:
        raise VentaError(str(exc)) from exc

    # ── 4. Asiento contable compuesto de reverso POS (sin doble IVA, acreditando Caja/Banco) ──
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import (
        crear_asiento_compuesto,
        generar_asiento_o_fallar,
    )
    from apps.fiscal.models import ConfiguracionFiscalEmpresa

    tasa_dev = getattr(factura, "tasa_cambio", None) if factura is not None else None
    base_mb = convertir_a_moneda_base_empresa(
        base_devuelta,
        moneda,
        empresa,
        tasa_documento=tasa_dev,
        fecha=hoy,
    )
    iva_mb = (
        convertir_a_moneda_base_empresa(
            iva_devuelto,
            moneda,
            empresa,
            tasa_documento=tasa_dev,
            fecha=hoy,
        )
        if iva_devuelto > Decimal("0")
        else Decimal("0.00")
    )
    total_mb = convertir_a_moneda_base_empresa(
        total_devuelto,
        moneda,
        empresa,
        tasa_documento=tasa_dev,
        fecha=hoy,
    )
    total_mb, base_mb = cuadrar_desglose_moneda_base(total_mb, base_mb, iva_mb)

    asiento = None
    asiento_error = None
    asiento_iva = None
    asiento_iva_error = None

    if not contabilidad_habilitada(empresa):
        asiento, asiento_error = generar_asiento_o_fallar(
            "DEVOLUCION_VENTA",
            devolucion,
            empresa,
            monto=total_mb,
            usuario=usuario,
            ambito=ambito_nota,
        )
    else:
        mapeo_dev = (
            MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
            .filter(id_empresa=empresa, tipo_asiento="DEVOLUCION_VENTA", activo=True)
            .first()
        )
        if mapeo_dev is None:
            asiento, asiento_error = generar_asiento_o_fallar(
                "DEVOLUCION_VENTA",
                devolucion,
                empresa,
                monto=base_mb,
                usuario=usuario,
                ambito=ambito_nota,
            )
        else:
            mapeo_dev_iva = None
            incluir_iva_dev = False
            if iva_devuelto > Decimal("0") and iva_mb > Decimal("0"):
                mapeo_dev_iva = (
                    MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber")
                    .filter(id_empresa=empresa, tipo_asiento="DEVOLUCION_VENTA_IVA", activo=True)
                    .first()
                )
                if mapeo_dev_iva is not None:
                    incluir_iva_dev = True
                else:
                    config_fiscal = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
                    iva_obligatorio = bool(config_fiscal and config_fiscal.contribuyente_iva)
                    msg_iva = f"No hay MapeoContable activo para DEVOLUCION_VENTA_IVA en empresa={empresa.pk!s:.8}."
                    if iva_obligatorio:
                        raise VentaError(
                            "Configure el Mapeo Contable de IVA de devoluciones antes de "
                            f"devolver ventas fiscales como contribuyente: {msg_iva}"
                        )
                    asiento_iva_error = msg_iva

            mapeo_pago_pos = (
                MapeoContable.objects.select_related("cuenta_debe")
                .filter(id_empresa=empresa, tipo_asiento="PAGO_CXC", activo=True)
                .first()
            )
            cuenta_reembolso = (
                mapeo_pago_pos.cuenta_debe
                if mapeo_pago_pos is not None
                else PlanCuentas.objects.filter(
                    id_empresa=empresa,
                    codigo_cuenta="1.1.01",
                    activo=True,
                    es_imputable=True,
                ).first()
            ) or mapeo_dev.cuenta_haber

            iva_efectivo = iva_mb if incluir_iva_dev else Decimal("0.00")
            haber_reembolso = (base_mb + iva_efectivo).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if haber_reembolso > Decimal("0"):
                lineas_dev: list[dict[str, Any]] = [
                    {
                        "cuenta": mapeo_dev.cuenta_debe,
                        "debe": base_mb,
                        "haber": Decimal("0.00"),
                        "descripcion_detalle": f"Devolución POS {devolucion.numero_devolucion}",
                    },
                ]
                if incluir_iva_dev and mapeo_dev_iva is not None and iva_efectivo > Decimal("0"):
                    lineas_dev.append(
                        {
                            "cuenta": mapeo_dev_iva.cuenta_debe,
                            "debe": iva_efectivo,
                            "haber": Decimal("0.00"),
                            "descripcion_detalle": f"IVA Débito Reverso POS {devolucion.numero_devolucion}",
                        }
                    )
                lineas_dev.append(
                    {
                        "cuenta": cuenta_reembolso,
                        "debe": Decimal("0.00"),
                        "haber": haber_reembolso,
                        "descripcion_detalle": f"Reembolso Caja/Banco POS {devolucion.numero_devolucion}",
                    }
                )
                try:
                    asiento = crear_asiento_compuesto(
                        empresa=empresa,
                        fecha_asiento=hoy,
                        documento=devolucion,
                        tipo="DEVOLUCION_VENTA",
                        diario=mapeo_dev.id_diario,
                        ambito=ambito_nota,
                        usuario=usuario,
                        descripcion=f"Devolución POS {devolucion.numero_devolucion}",
                        lineas=lineas_dev,
                    )
                except AsientoError as exc:
                    raise VentaError(f"Error generando asiento de devolución POS: {exc}") from exc
                if incluir_iva_dev and iva_efectivo > Decimal("0"):
                    asiento_iva = asiento

    return {
        "devolucion": devolucion,
        "nota_credito_fiscal": nota_credito_fiscal,
        "nota_credito_venta": nota_credito_venta,
        "pago": pago,
        "movimientos": movimientos,
        "sesion_caja": sesion,
        "asiento": asiento,
        "asiento_error": asiento_error,
        "asiento_iva": asiento_iva,
        "asiento_iva_error": asiento_iva_error,
    }


# ── Comisiones de vendedores (1.G) ────────────────────────────────────────────

#: Cuantización de montos de comisión: 4 decimales (convención monetaria del
#: proyecto) con ROUND_HALF_UP (default comercial de omni-decimal-money).
_CUATRO_DECIMALES = Decimal("0.0001")
_CIEN = Decimal("100")


def _esquema_comision_vigente(empresa, vendedor, fecha: date):
    """
    Esquema de comisión aplicable a un vendedor de la empresa en una fecha:
    activo y con la fecha dentro de la vigencia (límites NULL = abiertos).
    Si hay varios vigentes, gana el de ``vigente_desde`` más reciente (regla
    determinística, mismo espíritu que las listas de precio).
    """
    from apps.ventas.models import EsquemaComision

    return (
        EsquemaComision.objects.filter(id_empresa=empresa, vendedor=vendedor, activo=True)
        .filter(models.Q(vigente_desde__isnull=True) | models.Q(vigente_desde__lte=fecha))
        .filter(models.Q(vigente_hasta__isnull=True) | models.Q(vigente_hasta__gte=fecha))
        .order_by(models.F("vigente_desde").desc(nulls_last=True), "-fecha_creacion")
        .first()
    )


def _calcular_detalle_y_meta_comision(
    nota_venta,
    esquema,
    *,
    fecha: date,
    moneda_cobro_tipo: str = "NA",
):
    """Calcula base comisionable, monto por línea (y posible bono por meta mensual)."""
    from apps.ventas.models import ComisionVenta

    overrides = {o.categoria_id: o.porcentaje for o in esquema.overrides_categoria.all()}

    override_modalidad = None
    if moneda_cobro_tipo == "DIVISA" and esquema.porcentaje_cobro_divisa is not None:
        override_modalidad = esquema.porcentaje_cobro_divisa
    elif moneda_cobro_tipo == "MONEDA_LOCAL" and esquema.porcentaje_cobro_bs is not None:
        override_modalidad = esquema.porcentaje_cobro_bs

    base = Decimal("0")
    monto = Decimal("0")
    detalle: list[dict[str, object]] = []
    for linea in nota_venta.detalles.select_related("id_producto"):
        if override_modalidad is not None:
            porcentaje = override_modalidad
        else:
            porcentaje = overrides.get(linea.id_producto.id_categoria_id, esquema.porcentaje_base)
        subtotal = linea.subtotal
        monto_linea = (subtotal * porcentaje / _CIEN).quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)
        base += subtotal
        monto += monto_linea
        detalle.append(
            {
                "id_producto": str(linea.id_producto_id),
                "subtotal": str(subtotal),
                "porcentaje": str(porcentaje),
                "monto": str(monto_linea),
            }
        )

    meta = Decimal(str(esquema.meta_mensual_monto or "0"))
    bono_pct = Decimal(str(esquema.bono_meta_porcentaje or "0"))
    if meta > Decimal("0") and bono_pct > Decimal("0") and base > Decimal("0"):
        acumulado_previo = ComisionVenta.objects.filter(
            id_empresa=nota_venta.id_empresa,
            vendedor=esquema.vendedor,
            fecha_devengo__year=fecha.year,
            fecha_devengo__month=fecha.month,
        ).exclude(estado="ANULADA").aggregate(total=models.Sum("base_comisionable"))["total"] or Decimal("0")
        if (Decimal(str(acumulado_previo)) + base) >= meta:
            bono_monto = (base * bono_pct / _CIEN).quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)
            monto += bono_monto
            detalle.append(
                {
                    "id_producto": None,
                    "concepto": "BONO_META_MENSUAL",
                    "subtotal": str(base),
                    "porcentaje": str(bono_pct),
                    "monto": str(bono_monto),
                }
            )

    return base, monto, detalle


def devengar_comision_venta(nota_venta):
    """
    Registra la comisión devengada de la venta (NotaVenta recién ENTREGADA).

    Si el esquema vigente tiene ``modalidad_devengo == 'COBRO_EFECTIVO'``,
    difiere el devengo hasta ``devengar_comision_por_cobro``.
    """
    from apps.ventas.models import ComisionVenta

    vendedor = nota_venta.id_vendedor
    if vendedor is None:
        return None

    existente = ComisionVenta.objects.filter(nota_venta=nota_venta).first()
    if existente is not None:
        return existente

    fecha = nota_venta.fecha_nota or timezone.localdate()
    esquema = _esquema_comision_vigente(nota_venta.id_empresa, vendedor, fecha)
    if esquema is None:
        logger.info(
            "devengar_comision_venta: nota %s con vendedor %s sin esquema vigente; no se devenga.",
            nota_venta.id_nota_venta,
            vendedor.pk,
        )
        return None

    if esquema.modalidad_devengo == "COBRO_EFECTIVO":
        return None

    base, monto, detalle = _calcular_detalle_y_meta_comision(
        nota_venta,
        esquema,
        fecha=fecha,
        moneda_cobro_tipo="NA",
    )

    return ComisionVenta.objects.create(
        id_empresa=nota_venta.id_empresa,
        vendedor=vendedor,
        nota_venta=nota_venta,
        esquema=esquema,
        base_comisionable=base,
        monto=monto,
        id_moneda=getattr(nota_venta.id_empresa, "id_moneda_base", None),
        estado="DEVENGADA",
        origen_devengo="ENTREGA",
        moneda_cobro_tipo="NA",
        fecha_devengo=fecha,
        detalle_json=detalle,
    )


@transaction.atomic
def devengar_comision_por_cobro(
    nota_venta,
    *,
    pago=None,
    moneda_cobro_iso: str | None = None,
    fecha_cobro: date | None = None,
    proporcion: Decimal | None = None,
):
    """Devenga comisión (total o proporcional al cobro) cuando la cobranza se hace efectiva."""
    from apps.ventas.models import ComisionVenta, NotaVenta

    nota_locked = (
        NotaVenta.objects.select_for_update(of=("self",))
        .select_related("id_vendedor", "id_empresa", "id_empresa__id_moneda_base", "id_empresa__id_moneda_pais")
        .get(pk=nota_venta.pk)
    )
    if nota_locked.estado not in ("ENTREGADA", "FACTURADA"):
        raise VentaError(
            f"Solo se devengan comisiones por cobro sobre ventas ENTREGADA o FACTURADA (actual: {nota_locked.estado})."
        )
    vendedor = nota_locked.id_vendedor
    if vendedor is None:
        raise VentaError("La nota de venta no tiene un vendedor asignado.")

    existente = ComisionVenta.objects.select_for_update().filter(nota_venta=nota_locked).first()
    if existente is not None and (proporcion is None or existente.origen_devengo != "COBRO_EFECTIVO"):
        return existente

    if pago is not None and pago.id_empresa_id != nota_locked.id_empresa_id:
        raise VentaError("El pago no pertenece a la empresa de la nota de venta.")

    fecha = fecha_cobro or timezone.localdate()
    esquema = _esquema_comision_vigente(nota_locked.id_empresa, vendedor, fecha)
    if esquema is None:
        return None
    if esquema.modalidad_devengo != "COBRO_EFECTIVO":
        raise VentaError("El esquema de comisión del vendedor no corresponde a modalidad COBRO_EFECTIVO.")

    iso = ""
    if moneda_cobro_iso:
        iso = moneda_cobro_iso.strip().upper()
    elif pago is not None and getattr(pago, "id_moneda", None) is not None:
        iso = (pago.id_moneda.codigo_iso or "").strip().upper()

    moneda_pais = getattr(nota_locked.id_empresa, "id_moneda_pais", None)
    pais_iso = (moneda_pais.codigo_iso if moneda_pais is not None else "VES").strip().upper()
    moneda_cobro_tipo = "MONEDA_LOCAL" if iso and iso == pais_iso else "DIVISA"

    base_total, monto_total, detalle = _calcular_detalle_y_meta_comision(
        nota_locked,
        esquema,
        fecha=fecha,
        moneda_cobro_tipo=moneda_cobro_tipo,
    )

    factor = Decimal("1")
    if proporcion is not None:
        factor = max(Decimal("0"), min(Decimal("1"), Decimal(str(proporcion))))

    base_inc = (base_total * factor).quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)
    monto_inc = (monto_total * factor).quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)

    if existente is not None:
        if existente.estado == "ANULADA":
            return existente
        existente.base_comisionable = min(base_total, Decimal(str(existente.base_comisionable)) + base_inc)
        existente.monto = min(monto_total, Decimal(str(existente.monto)) + monto_inc)
        existente.save(update_fields=["base_comisionable", "monto"])
        return existente

    return ComisionVenta.objects.create(
        id_empresa=nota_locked.id_empresa,
        vendedor=vendedor,
        nota_venta=nota_locked,
        esquema=esquema,
        base_comisionable=base_inc,
        monto=monto_inc,
        id_moneda=getattr(nota_locked.id_empresa, "id_moneda_base", None),
        estado="DEVENGADA",
        origen_devengo="COBRO_EFECTIVO",
        moneda_cobro_tipo=moneda_cobro_tipo,
        fecha_devengo=fecha,
        detalle_json={"lineas": detalle, "proporcion_cobrada": str(factor)} if proporcion is not None else detalle,
    )


def calcular_avance_meta_vendedor(empresa, vendedor, anio: int, mes: int) -> dict:
    """Resumen mensual de avance de meta comisionable para un vendedor."""
    import calendar

    from apps.ventas.models import ComisionVenta, EsquemaComision

    fecha_inicio = date(anio, mes, 1)
    fecha_fin = date(anio, mes, calendar.monthrange(anio, mes)[1])
    esquema = (
        EsquemaComision.objects.filter(id_empresa=empresa, vendedor=vendedor, activo=True)
        .filter(models.Q(vigente_desde__isnull=True) | models.Q(vigente_desde__lte=fecha_fin))
        .filter(models.Q(vigente_hasta__isnull=True) | models.Q(vigente_hasta__gte=fecha_inicio))
        .order_by(models.F("vigente_desde").desc(nulls_last=True), "-fecha_creacion")
        .first()
    )
    meta = Decimal(str(esquema.meta_mensual_monto)) if esquema is not None else Decimal("0.0000")
    bono_pct = Decimal(str(esquema.bono_meta_porcentaje)) if esquema is not None else Decimal("0.0000")

    agg = (
        ComisionVenta.objects.filter(
            id_empresa=empresa,
            vendedor=vendedor,
            fecha_devengo__year=anio,
            fecha_devengo__month=mes,
        )
        .exclude(estado="ANULADA")
        .aggregate(
            acumulado=models.Sum("base_comisionable"),
            comision_total=models.Sum("monto"),
            cantidad=models.Count("id_comision_venta"),
        )
    )
    acumulado = Decimal(str(agg["acumulado"] or "0")).quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)
    comision_total = Decimal(str(agg["comision_total"] or "0")).quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)
    pct_cumplimiento = Decimal("0.00")
    if meta > Decimal("0"):
        pct_cumplimiento = ((acumulado / meta) * _CIEN).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return {
        "vendedor": str(vendedor.pk),
        "anio": anio,
        "mes": mes,
        "meta_mensual_monto": meta,
        "bono_meta_porcentaje": bono_pct,
        "acumulado_mes": acumulado,
        "comision_total": comision_total,
        "cantidad_ventas": int(agg["cantidad"] or 0),
        "porcentaje_cumplimiento": pct_cumplimiento,
        "meta_alcanzada": bool(meta > Decimal("0") and acumulado >= meta),
    }


def anular_comision_de_nota_venta(nota_venta):
    """
    Anula la comisión asociada a una NotaVenta que se está anulando, en la
    MISMA transacción que el cambio de estado de la nota (el caller garantiza
    el ``transaction.atomic``).

    - Sin comisión o ya ANULADA → no-op (None / la existente).
    - LIQUIDADA → VentaError: la comisión ya se pagó al vendedor; la venta no
      puede anularse "en silencio". El flujo correcto es devolución / nota de
      crédito (resto de 1.G).
    """
    from apps.ventas.models import ComisionVenta

    comision = ComisionVenta.objects.select_for_update().filter(nota_venta=nota_venta).first()
    if comision is None or comision.estado == "ANULADA":
        return comision
    if comision.estado == "LIQUIDADA":
        raise VentaError(
            "La comisión de esta venta ya fue liquidada al vendedor; no se puede "
            "anular la nota. Registre una devolución o nota de crédito."
        )
    comision.estado = "ANULADA"
    comision.save(update_fields=["estado"])
    return comision


@transaction.atomic
def liquidar_comisiones(empresas, vendedor, desde: date, hasta: date, usuario):
    """
    Marca como LIQUIDADAS todas las comisiones DEVENGADAS de un vendedor en un
    período (``fecha_devengo`` en [desde, hasta]), acotado a ``empresas``
    (las visibles del usuario — R-CODE-1).

    Con ``select_for_update``: dos liquidaciones concurrentes del mismo rango
    no duplican el pago (la segunda ve 0 pendientes).

    Returns:
        {"liquidadas": int, "monto_total": Decimal}
    """
    from apps.ventas.models import ComisionVenta

    if desde > hasta:
        raise VentaError("El rango de fechas es inválido: 'desde' es posterior a 'hasta'.")

    pendientes = list(
        ComisionVenta.objects.select_for_update().filter(
            id_empresa__in=empresas,
            vendedor=vendedor,
            estado="DEVENGADA",
            fecha_devengo__gte=desde,
            fecha_devengo__lte=hasta,
        )
    )
    hoy = timezone.localdate()
    total = Decimal("0")
    for comision in pendientes:
        comision.estado = "LIQUIDADA"
        comision.fecha_liquidacion = hoy
        comision.liquidada_por = usuario
        total += comision.monto
    ComisionVenta.objects.bulk_update(pendientes, ["estado", "fecha_liquidacion", "liquidada_por"])
    return {"liquidadas": len(pendientes), "monto_total": total}


@transaction.atomic
def emitir_nota_debito_fiscal(nota_debito, usuario=None) -> dict:
    """Emite una ``NotaDebitoFiscal`` en BORRADOR de forma atómica (R-CODE-11).

    - Valida período fiscal abierto y pertenencia/estado de factura origen.
    - Asigna correlativos si están vacíos y cambia estado a ``EMITIDA``.
    - Crea una ``CuentaPorCobrar`` positiva por ``monto_total``.
    - Registra asientos ``NOTA_DEBITO_FISCAL`` (+ ``NOTA_DEBITO_FISCAL_IVA`` si IVA > 0) en ámbito ``FISCAL``.
    """
    from apps.contabilidad.services import AsientoError, generar_asiento_o_fallar
    from apps.cuentas_por_cobrar.models import CuentaPorCobrar
    from apps.fiscal.services import PeriodoCerradoError, siguiente_numero, validar_periodo_abierto
    from apps.ventas.models import NotaDebitoFiscal

    nd = (
        NotaDebitoFiscal.objects.select_for_update()
        .select_related("id_factura_origen", "id_cliente", "id_empresa")
        .get(pk=nota_debito.pk)
    )
    if not nd.activo:
        raise VentaError("No se puede emitir una nota de débito fiscal inactiva.")
    if nd.estado != "BORRADOR":
        raise VentaError(f"Solo se pueden emitir notas de débito en BORRADOR. Estado actual: {nd.estado}")

    factura = nd.id_factura_origen
    if factura.id_empresa_id != nd.id_empresa_id:
        raise VentaError("La factura de origen no pertenece a la empresa de la nota de débito.")
    if nd.id_cliente_id != factura.id_cliente_id:
        raise VentaError("El cliente de la nota de débito no coincide con la factura de origen.")
    if factura.estado not in ("EMITIDA", "PAGADA", "VENCIDA"):
        raise VentaError(
            f"La factura de origen debe estar emitida para generar una nota de débito (actual: {factura.estado})."
        )
    base = Decimal(str(nd.base_imponible or "0"))
    iva = Decimal(str(nd.monto_iva or "0"))
    total = Decimal(str(nd.monto_total))
    if total <= Decimal("0"):
        raise VentaError("El monto total de la nota de débito debe ser mayor que cero.")
    if base + iva != total:
        raise VentaError("El monto total de la nota de débito debe coincidir con base_imponible + monto_iva.")

    empresa = nd.id_empresa
    fecha_emision = nd.fecha_emision or timezone.localdate()
    try:
        validar_periodo_abierto(empresa, fecha_emision)
    except PeriodoCerradoError as exc:
        raise VentaError(str(exc)) from exc

    if not (nd.numero_nota_debito or "").strip():
        nd.numero_nota_debito = siguiente_numero(empresa, "NOTA_DEBITO")
    if not (nd.numero_control or "").strip():
        nd.numero_control = obtener_siguiente_numero_control_fiscal(
            empresa,
            tipo_documento="NOTA_DEBITO",
            referencia_documento=nd.numero_nota_debito,
            evitar_colision=factura.numero_control,
        )

    nd.fecha_emision = fecha_emision
    nd.estado = "EMITIDA"
    nd.ambito = "FISCAL"
    nd.save(update_fields=["numero_nota_debito", "numero_control", "fecha_emision", "estado", "ambito"])

    fecha_venc = nd.fecha_vencimiento or (fecha_emision + timedelta(days=int(nd.id_cliente.dias_credito or 0)))
    cxc = CuentaPorCobrar.objects.create(
        cliente=nd.id_cliente,
        empresa=empresa,
        monto=nd.monto_total,
        id_moneda=nd.id_moneda,
        tasa_cambio=nd.tasa_cambio,
        fecha_emision=fecha_emision,
        fecha_vencimiento=fecha_venc,
        estado="pendiente",
        referencia_externa=nd.numero_nota_debito,
        tipo_operacion="NOTA_DEBITO_FISCAL",
        descripcion=f"Nota de Débito Fiscal {nd.numero_nota_debito} (Fac. {factura.numero_factura})",
        documento_json={
            "id_nota_debito_fiscal": str(nd.id_nota_debito_fiscal),
            "id_factura": str(factura.id_factura),
            "ambito": "FISCAL",
        },
    )

    asiento_base = None
    asiento_iva = None
    try:
        base_mb = (
            convertir_a_moneda_base_empresa(
                base,
                nd.id_moneda,
                empresa,
                tasa_documento=nd.tasa_cambio,
                fecha=fecha_emision,
            )
            if base > Decimal("0")
            else Decimal("0.00")
        )
        iva_mb = (
            convertir_a_moneda_base_empresa(
                iva,
                nd.id_moneda,
                empresa,
                tasa_documento=nd.tasa_cambio,
                fecha=fecha_emision,
            )
            if iva > Decimal("0")
            else Decimal("0.00")
        )
        if base > Decimal("0") and iva > Decimal("0"):
            total_nd_mb = convertir_a_moneda_base_empresa(
                total,
                nd.id_moneda,
                empresa,
                tasa_documento=nd.tasa_cambio,
                fecha=fecha_emision,
            )
            _, base_mb = cuadrar_desglose_moneda_base(total_nd_mb, base_mb, iva_mb)
        if base_mb > Decimal("0"):
            asiento_base, _ = generar_asiento_o_fallar(
                "NOTA_DEBITO_FISCAL",
                nd,
                empresa,
                monto=base_mb,
                usuario=usuario,
                ambito="FISCAL",
            )
        if iva_mb > Decimal("0"):
            asiento_iva, _ = generar_asiento_o_fallar(
                "NOTA_DEBITO_FISCAL_IVA",
                nd,
                empresa,
                monto=iva_mb,
                usuario=usuario,
                ambito="FISCAL",
            )
    except AsientoError as exc:
        raise VentaError(f"Error generando asiento de nota de débito fiscal: {exc}") from exc

    return {
        "nota_debito": nd,
        "cxc": cxc,
        "asiento": asiento_base,
        "asiento_iva": asiento_iva,
    }


# ── POS Minorista Atómico (Ola 2C) ───────────────────────────────────────────


def _validar_piso_precio_linea(
    producto,
    empresa,
    precio_unitario: Decimal,
    *,
    contacto=None,
    omitir_piso_precio: bool = False,
    documento: Any = None,
) -> None:
    """Hace cumplir precio mínimo / piso de costo+margen salvo excepción aprobada."""
    from apps.ventas.services_precios import _resolver_precio_base_y_minimo

    _precio_base, precio_minimo = _resolver_precio_base_y_minimo(producto, empresa, contacto=contacto)
    costo = Decimal(str(getattr(producto, "costo_promedio", 0) or 0))
    margen_min = Decimal(
        str(getattr(producto, "margen_minimo_pct", None) or getattr(producto, "margen_minimo_porcentaje", 0) or 0)
    )
    piso_costo = (
        (costo * (Decimal("1") + margen_min / Decimal("100"))).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        if costo > Decimal("0") and margen_min > Decimal("0")
        else costo
    )
    piso_efectivo = max(precio_minimo, piso_costo)
    if piso_efectivo <= Decimal("0") or precio_unitario >= piso_efectivo:
        return

    if omitir_piso_precio:
        return
    if documento is not None:
        from apps.gestion_aprobaciones.services import esta_aprobada

        if esta_aprobada(documento):
            return

    raise VentaError(
        f"El precio ({precio_unitario}) para '{producto.nombre_producto}' está por debajo del piso mínimo ({piso_efectivo})."
    )


def _usuario_puede_omitir_piso_precio(
    usuario: Any,
    empresa: Any,
    *,
    ambito: str = "AMBOS",
    id_solicitud_aprobacion: Any = None,
) -> bool:
    """Autoriza override de piso de precio solo a admin, RBAC explícito ventas:APROBAR o solicitud aprobada."""
    if usuario is None:
        return False
    from apps.core.permissions import tiene_permiso_admin_empresa
    from apps.core.services_rbac import verificar_acceso

    if (
        getattr(usuario, "es_superusuario_omni", False)
        or getattr(usuario, "is_superuser", False)
        or getattr(usuario, "is_staff", False)
        or tiene_permiso_admin_empresa(usuario, empresa)
    ):
        return True

    rbac = verificar_acceso(usuario, empresa, "ventas", "APROBAR", ambito=(ambito or "AMBOS").upper())
    if rbac.get("permitido") and rbac.get("codigo") == "OK":
        return True

    if id_solicitud_aprobacion:
        from django.core.exceptions import ValidationError as DjangoValidationError

        from apps.gestion_aprobaciones.models import SolicitudAprobacion

        try:
            return SolicitudAprobacion.objects.filter(
                pk=id_solicitud_aprobacion,
                id_tipo_aprobacion__id_empresa=empresa,
                estado_solicitud="APROBADA",
            ).exists()
        except (DjangoValidationError, ValueError, TypeError):
            return False

    return False


def _resolver_registro_empresa(modelo: Any, pk_val: Any, *, msg_error: str, **filtros: Any) -> Any:
    """Resuelve un registro por PK y filtros de tenant convirtiendo errores de tipo/existencia en VentaError."""
    from django.core.exceptions import ObjectDoesNotExist
    from django.core.exceptions import ValidationError as DjangoValidationError

    try:
        return modelo.objects.get(pk=pk_val, **filtros)
    except (ObjectDoesNotExist, DjangoValidationError, ValueError, TypeError) as exc:
        raise VentaError(msg_error) from exc


def _convertir_tramo_pos_a_doc(
    monto: Decimal,
    moneda_leg,
    moneda_doc,
    empresa,
    *,
    tasa_explicit: Decimal | None = None,
) -> Decimal:
    if moneda_leg.pk == moneda_doc.pk:
        return monto
    iso_leg = (getattr(moneda_leg, "codigo_iso", "") or "").strip().upper()
    iso_doc = (getattr(moneda_doc, "codigo_iso", "") or "").strip().upper()
    if tasa_explicit is not None and tasa_explicit > Decimal("0") and tasa_explicit != Decimal("1"):
        if iso_leg == "VES" and iso_doc != "VES" and tasa_explicit > Decimal("1"):
            return (monto / tasa_explicit).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        if iso_leg != "VES" and iso_doc == "VES" and tasa_explicit > Decimal("1"):
            return (monto * tasa_explicit).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    from apps.finanzas.services import TasaCambioError, convertir_monto

    try:
        return Decimal(str(convertir_monto(monto, moneda_leg, moneda_doc, empresa=empresa)))
    except TasaCambioError as exc:
        raise VentaError(str(exc)) from exc


@transaction.atomic
def cobrar_venta_pos(
    *,
    empresa,
    cliente,
    almacen,
    lineas: list[dict[str, Any]],
    pagos: list[dict[str, Any]],
    vueltos: list[dict[str, Any]] | None = None,
    usuario=None,
    caja_fisica=None,
    sesion_caja=None,
    moneda=None,
    tasa_cambio: Decimal | None = None,
    ambito: str = "FISCAL",
    emitir_factura: bool = True,
    descuento_global_porcentaje: Decimal = Decimal("0.00"),
    descuento_global_monto: Decimal = Decimal("0.00"),
    omitir_piso_precio: bool = False,
    id_solicitud_aprobacion: Any = None,
    observaciones: str = "",
) -> dict[str, Any]:
    """
    Cobro POS minorista 100% atómico:
      1. Valida SesionCajaFisica ABIERTA, cliente, almacén y período fiscal.
      2. Calcula precios dinámicos/descuentos, valida piso de precio y calcula IVA por alícuota.
      3. Calcula IGTF 3% estrictamente sobre tramos en divisa extranjera (excluye VES).
      4. Descuenta stock FEFO/FIFO y calcula COGS real sin doble contabilización.
      5. Crea NotaVenta (+ FacturaFiscal/DetalleFacturaFiscal si emitir_factura=True).
      6. Registra Pago(s) INGRESO + Pago(s) EGRESO por vuelto multimoneda con MovimientoCajaBanco.id_caja_fisica.
      7. Contabiliza 1 único asiento compuesto cuadrado (Caja ↔ Ingresos + IVA + IGTF + COGS/Inventario).
    """
    from decimal import InvalidOperation

    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import AsientoError, crear_asiento_compuesto
    from apps.core.models import Usuarios
    from apps.finanzas.models import (
        Caja,
        CajaFisica,
        CuentaBancariaEmpresa,
        Datafono,
        Pago,
        SesionCajaFisica,
    )
    from apps.finanzas.services import (
        TasaCambioError,
        registrar_efectos_pago,
        resolver_metodo_pago_empresa,
        resolver_moneda_empresa,
    )
    from apps.fiscal.models import ConfiguracionFiscalEmpresa
    from apps.fiscal.services import (
        TASA_IGTF_DEFAULT,
        PeriodoCerradoError,
        calcular_iva,
        siguiente_numero,
        validar_periodo_abierto,
    )
    from apps.inventario.models import Producto, ValoracionInventario, VarianteProducto
    from apps.localizacion.ports import MotorImpuestosNoOp
    from apps.localizacion.services import get_localizacion
    from apps.ventas.models import DetalleFacturaFiscal, DetalleNotaVenta, FacturaFiscal, NotaVenta
    from apps.ventas.services_precios import calcular_precio_dinamico

    if getattr(cliente, "id_empresa_id", None) != empresa.pk:
        raise VentaError("El cliente no pertenece a la empresa activa.")
    if getattr(almacen, "id_empresa_id", None) != empresa.pk:
        raise VentaError("El almacén no pertenece a la empresa activa.")
    if not lineas:
        raise VentaError("Debe incluir al menos un producto para cobrar.")
    if not pagos:
        raise VentaError("Debe incluir al menos un tramo de pago.")
    if omitir_piso_precio and usuario is not None:
        if not _usuario_puede_omitir_piso_precio(
            usuario,
            empresa,
            ambito=ambito or "AMBOS",
            id_solicitud_aprobacion=id_solicitud_aprobacion,
        ):
            raise VentaError("No tiene autorización para omitir el piso de precio.")

    hoy = timezone.localdate()
    try:
        validar_periodo_abierto(empresa, hoy)
    except PeriodoCerradoError as exc:
        raise VentaError(str(exc)) from exc

    # 1. Validar sesión de caja ABIERTA
    sesion: SesionCajaFisica | None = None
    if sesion_caja is not None:
        from django.core.exceptions import ObjectDoesNotExist
        from django.core.exceptions import ValidationError as DjangoValidationError

        try:
            sesion = (
                SesionCajaFisica.objects.select_for_update(of=("self",))
                .select_related("caja_fisica")
                .get(pk=sesion_caja.pk)
            )
        except (ObjectDoesNotExist, DjangoValidationError, ValueError, TypeError) as exc:
            raise VentaError("Sesión de caja inválida o no encontrada.") from exc
    elif caja_fisica is not None:
        sesion = (
            SesionCajaFisica.objects.select_for_update(of=("self",))
            .select_related("caja_fisica")
            .filter(empresa=empresa, caja_fisica=caja_fisica, estado="ABIERTA")
            .order_by("-fecha_apertura")
            .first()
        )
    else:
        sesion = (
            SesionCajaFisica.objects.select_for_update(of=("self",))
            .select_related("caja_fisica")
            .filter(empresa=empresa, usuario=usuario, estado="ABIERTA")
            .order_by("-fecha_apertura")
            .first()
        )
    if sesion is None or sesion.empresa_id != empresa.pk or sesion.estado != "ABIERTA":
        raise VentaError("Se requiere una sesión de caja física ABIERTA para procesar el cobro POS.")
    if caja_fisica is not None and sesion.caja_fisica_id != caja_fisica.pk:
        raise VentaError("La sesión de caja indicada no corresponde a la caja física seleccionada.")
    caja_fis = CajaFisica.objects.select_for_update().get(pk=sesion.caja_fisica_id)

    if moneda is not None:
        try:
            moneda_doc = resolver_moneda_empresa(empresa, moneda)
        except ValueError as exc:
            raise VentaError(str(exc)) from exc
    else:
        moneda_doc = getattr(empresa, "id_moneda_base", None)
    if moneda_doc is None:
        raise VentaError("Configure la moneda base de la empresa.")
    moneda_doc_iso = (getattr(moneda_doc, "codigo_iso", "") or "USD").strip().upper()

    loc = get_localizacion(empresa, default_pais="VE")
    motor_noop = isinstance(loc["MotorImpuestos"], MotorImpuestosNoOp)
    config_fiscal = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
    contribuyente_iva = bool(config_fiscal.contribuyente_iva) if config_fiscal is not None else (not motor_noop)
    aplica_igtf_emp = bool(config_fiscal.aplica_igtf) if config_fiscal is not None else (not motor_noop)

    # 2. Preparar líneas, precios dinámicos, descuentos e IVA por alícuota
    contacto_cli = getattr(cliente, "contacto", None)
    lineas_prep: list[dict[str, Any]] = []
    bruto_total = Decimal("0")
    for idx, item in enumerate(lineas, start=1):
        prod_raw = item.get("id_producto")
        prod = (
            prod_raw
            if isinstance(prod_raw, Producto)
            else _resolver_registro_empresa(
                Producto,
                prod_raw,
                msg_error=f"Línea {idx}: el producto no existe o es inválido.",
            )
        )
        if prod.id_empresa_id != empresa.pk:
            raise VentaError(f"Línea {idx}: el producto no pertenece a la empresa activa.")
        if not prod.es_vendible:
            raise VentaError(f"El producto '{prod.nombre_producto}' no es vendible.")

        variante = None
        var_raw = item.get("id_variante")
        if var_raw:
            variante = (
                var_raw
                if isinstance(var_raw, VarianteProducto)
                else _resolver_registro_empresa(
                    VarianteProducto,
                    var_raw,
                    msg_error=f"Línea {idx}: la variante no existe o es inválida.",
                )
            )
            if variante.id_producto_id != prod.pk:
                raise VentaError(f"Línea {idx}: la variante no corresponde al producto.")

        try:
            cant = Decimal(str(item.get("cantidad") or 0))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise VentaError(f"Línea {idx}: cantidad inválida.") from exc
        if cant <= Decimal("0"):
            raise VentaError(f"Línea {idx}: la cantidad debe ser mayor que cero.")

        if item.get("precio_unitario") is not None:
            try:
                precio_unit = Decimal(str(item["precio_unitario"])).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            except (InvalidOperation, ValueError, TypeError) as exc:
                raise VentaError(f"Línea {idx}: precio unitario inválido.") from exc
        else:
            res_dyn = calcular_precio_dinamico(
                prod,
                empresa,
                contacto=contacto_cli,
                cantidad=cant,
                moneda_pago=moneda_doc_iso,
                fecha=hoy,
            )
            precio_unit = Decimal(str(res_dyn["precio_final"]))

        try:
            desc_pct = Decimal(str(item.get("descuento_porcentaje") or 0))
            desc_mto = Decimal(str(item.get("descuento_monto") or 0))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise VentaError(f"Línea {idx}: descuento inválido.") from exc
        if desc_pct < Decimal("0") or desc_pct > Decimal("100") or desc_mto < Decimal("0"):
            raise VentaError(f"Línea {idx}: descuento inválido.")

        sub_linea = max(
            (cant * precio_unit * (Decimal("1") - desc_pct / Decimal("100")) - desc_mto),
            Decimal("0"),
        ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        precio_efectivo = (sub_linea / cant).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        _validar_piso_precio_linea(
            prod,
            empresa,
            precio_efectivo,
            contacto=contacto_cli,
            omitir_piso_precio=omitir_piso_precio,
        )

        tipo_iva_prod = getattr(prod, "tipo_iva", "GENERAL") or "GENERAL"
        lineas_prep.append(
            {
                "producto": prod,
                "variante": variante,
                "cantidad": cant,
                "precio_unitario": precio_unit,
                "descuento_porcentaje": desc_pct,
                "descuento_monto": desc_mto,
                "subtotal_bruto": sub_linea,
                "tipo_iva": tipo_iva_prod,
            }
        )
        bruto_total += sub_linea

    desc_glob_pct = Decimal(str(descuento_global_porcentaje or 0))
    desc_glob_mto = Decimal(str(descuento_global_monto or 0))
    if desc_glob_pct < Decimal("0") or desc_glob_pct > Decimal("100") or desc_glob_mto < Decimal("0"):
        raise VentaError("Descuento global inválido.")

    base_imponible = max(
        (bruto_total * (Decimal("1") - desc_glob_pct / Decimal("100")) - desc_glob_mto),
        Decimal("0"),
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    monto_iva = Decimal("0.00")
    iva_acum = Decimal("0.00")
    for idx, lp in enumerate(lineas_prep):
        if bruto_total > Decimal("0"):
            if idx == len(lineas_prep) - 1:
                base_linea_neta = max(
                    base_imponible - sum((x.get("base_neta", Decimal("0")) for x in lineas_prep[:-1]), Decimal("0")),
                    Decimal("0"),
                )
            else:
                base_linea_neta = (lp["subtotal_bruto"] * base_imponible / bruto_total).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
        else:
            base_linea_neta = Decimal("0.00")
        lp["base_neta"] = base_linea_neta
        if contribuyente_iva and not motor_noop and base_linea_neta > Decimal("0"):
            res_iva = calcular_iva(base_linea_neta, lp["tipo_iva"], empresa)
            imp_l = Decimal(str(res_iva["monto_iva"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            imp_l = Decimal("0.00")
        lp["monto_impuesto"] = imp_l
        lp["total_linea"] = (lp["subtotal_bruto"] + imp_l).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        iva_acum += imp_l
    monto_iva = iva_acum.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total_antes_igtf = (base_imponible + monto_iva).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # 3. Validar tramos de pago y vuelto multimoneda + calcular IGTF 3% SOLO en divisa extranjera
    pagos_prep: list[dict[str, Any]] = []
    pagos_doc_sum = Decimal("0")
    pagos_foreign_doc = Decimal("0")
    for idx, p_raw in enumerate(pagos, start=1):
        try:
            monto_p = Decimal(str(p_raw.get("monto") or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise VentaError(f"Pago {idx}: monto inválido.") from exc
        if monto_p <= Decimal("0"):
            raise VentaError(f"Pago {idx}: el monto debe ser mayor que cero.")
        try:
            mon_p = resolver_moneda_empresa(empresa, p_raw.get("id_moneda"))
        except ValueError as exc:
            raise VentaError(f"Pago {idx}: {exc}") from exc
        try:
            met_p = resolver_metodo_pago_empresa(empresa, p_raw.get("id_metodo_pago"))
        except ValueError as exc:
            raise VentaError(f"Pago {idx}: {exc}") from exc
        try:
            tasa_p = Decimal(str(p_raw.get("tasa") or "1.0000"))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise VentaError(f"Pago {idx}: tasa inválida.") from exc
        if tasa_p <= Decimal("0"):
            raise VentaError(f"Pago {idx}: la tasa debe ser mayor que cero.")

        caja_v = None
        if p_raw.get("id_caja_virtual"):
            caja_v = _resolver_registro_empresa(
                Caja,
                p_raw["id_caja_virtual"],
                empresa=empresa,
                msg_error=f"Pago {idx}: caja virtual no pertenece a la empresa activa.",
            )
        cta_b = None
        if p_raw.get("id_cuenta_bancaria"):
            cta_b = _resolver_registro_empresa(
                CuentaBancariaEmpresa,
                p_raw["id_cuenta_bancaria"],
                id_empresa=empresa,
                msg_error=f"Pago {idx}: cuenta bancaria no pertenece a la empresa activa.",
            )
        dataf = None
        if p_raw.get("id_datafono"):
            dataf = _resolver_registro_empresa(
                Datafono,
                p_raw["id_datafono"],
                id_empresa=empresa,
                msg_error=f"Pago {idx}: datáfono no pertenece a la empresa activa.",
            )
        if caja_v is None and cta_b is None:
            caja_v = caja_fis.cajas_virtuales.filter(moneda=mon_p, activa=True).first()

        monto_doc = _convertir_tramo_pos_a_doc(monto_p, mon_p, moneda_doc, empresa, tasa_explicit=tasa_p)
        pagos_doc_sum += monto_doc
        if (mon_p.codigo_iso or "").strip().upper() != "VES":
            pagos_foreign_doc += monto_doc

        pagos_prep.append(
            {
                "monto": monto_p,
                "moneda": mon_p,
                "metodo": met_p,
                "tasa": tasa_p,
                "caja_virtual": caja_v,
                "cuenta_bancaria": cta_b,
                "datafono": dataf,
                "referencia": str(p_raw.get("referencia") or f"POS-{idx}")[:100],
            }
        )

    vueltos_prep: list[dict[str, Any]] = []
    vueltos_doc_sum = Decimal("0")
    vueltos_foreign_doc = Decimal("0")
    for idx, v_raw in enumerate(vueltos or [], start=1):
        try:
            monto_v = Decimal(str(v_raw.get("monto") or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise VentaError(f"Vuelto {idx}: monto inválido.") from exc
        if monto_v <= Decimal("0"):
            continue
        try:
            mon_v = resolver_moneda_empresa(empresa, v_raw.get("id_moneda"))
        except ValueError as exc:
            raise VentaError(f"Vuelto {idx}: {exc}") from exc
        try:
            met_v = resolver_metodo_pago_empresa(empresa, v_raw.get("id_metodo_pago"))
        except ValueError as exc:
            raise VentaError(f"Vuelto {idx}: {exc}") from exc
        try:
            tasa_v = Decimal(str(v_raw.get("tasa") or "1.0000"))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise VentaError(f"Vuelto {idx}: tasa inválida.") from exc
        if tasa_v <= Decimal("0"):
            raise VentaError(f"Vuelto {idx}: la tasa debe ser mayor que cero.")

        caja_v_out = None
        if v_raw.get("id_caja_virtual"):
            caja_v_out = _resolver_registro_empresa(
                Caja,
                v_raw["id_caja_virtual"],
                empresa=empresa,
                msg_error=f"Vuelto {idx}: caja virtual no pertenece a la empresa activa.",
            )
        cta_b_out = None
        if v_raw.get("id_cuenta_bancaria"):
            cta_b_out = _resolver_registro_empresa(
                CuentaBancariaEmpresa,
                v_raw["id_cuenta_bancaria"],
                id_empresa=empresa,
                msg_error=f"Vuelto {idx}: cuenta bancaria no pertenece a la empresa activa.",
            )
        if caja_v_out is None and cta_b_out is None:
            caja_v_out = caja_fis.cajas_virtuales.filter(moneda=mon_v, activa=True).first()

        monto_v_doc = _convertir_tramo_pos_a_doc(monto_v, mon_v, moneda_doc, empresa, tasa_explicit=tasa_v)
        vueltos_doc_sum += monto_v_doc
        if (mon_v.codigo_iso or "").strip().upper() != "VES":
            vueltos_foreign_doc += monto_v_doc

        vueltos_prep.append(
            {
                "monto": monto_v,
                "moneda": mon_v,
                "metodo": met_v,
                "tasa": tasa_v,
                "caja_virtual": caja_v_out,
                "cuenta_bancaria": cta_b_out,
                "referencia": str(v_raw.get("referencia") or f"VUELTO-{idx}")[:100],
            }
        )

    tasa_igtf = Decimal(str(config_fiscal.tasa_igtf)) if config_fiscal is not None else TASA_IGTF_DEFAULT
    base_divisa_neta = max(pagos_foreign_doc - vueltos_foreign_doc, Decimal("0"))
    base_igtf = min(base_divisa_neta, total_antes_igtf) if aplica_igtf_emp and not motor_noop else Decimal("0")
    monto_igtf = (
        (base_igtf * tasa_igtf).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if base_igtf > Decimal("0")
        else Decimal("0.00")
    )
    monto_total = (total_antes_igtf + monto_igtf).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    total_neto_cobrado = (pagos_doc_sum - vueltos_doc_sum).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if total_neto_cobrado + Decimal("0.02") < monto_total:
        raise VentaError(
            f"El pago neto recibido ({total_neto_cobrado}) es insuficiente para el total ({monto_total})."
        )

    # 4. Crear NotaVenta + descontar inventario FEFO/FIFO sin asiento COGS individual
    ambito_norm = "FISCAL" if emitir_factura else (ambito or "FISCAL").strip().upper()
    vendedor_obj = usuario if isinstance(usuario, Usuarios) else None
    nota = NotaVenta.objects.create(
        id_empresa=empresa,
        id_cliente=cliente,
        id_almacen_reserva=almacen,
        id_vendedor=vendedor_obj,
        numero_nota=siguiente_numero(empresa, "NOTA_VENTA"),
        fecha_nota=hoy,
        estado="BORRADOR",
        ambito=ambito_norm,
        descuento_global_porcentaje=desc_glob_pct,
        descuento_global_monto=desc_glob_mto,
        observaciones=observaciones or "Venta POS",
    )

    movimientos_inv = []
    total_cogs = Decimal("0.00")
    for lp in lineas_prep:
        DetalleNotaVenta.objects.create(
            id_nota_venta=nota,
            id_producto=lp["producto"],
            cantidad=lp["cantidad"],
            cantidad_entregada=lp["cantidad"],
            precio_unitario=lp["precio_unitario"],
            descuento_porcentaje=lp["descuento_porcentaje"],
            descuento_monto=lp["descuento_monto"],
            subtotal=lp["subtotal_bruto"],
        )
        if getattr(lp["producto"], "tipo_producto", None) != "SERVICIO":
            try:
                mov = registrar_movimiento(
                    empresa=empresa,
                    fecha_hora_movimiento=timezone.now(),
                    tipo_movimiento="DESPACHO_VENTA",
                    producto=lp["producto"],
                    variante=lp["variante"],
                    cantidad=lp["cantidad"],
                    almacen_origen=almacen,
                    documento_origen_id=nota.id_nota_venta,
                    nombre_modelo_origen="NotaVenta",
                    usuario=usuario,
                    observaciones=f"Despacho POS {nota.numero_nota}",
                    ambito=ambito_norm,
                    generar_asiento_cogs=False,
                )
            except (StockInsuficienteError, MovimientoInvalidoError) as exc:
                raise VentaError(str(exc)) from exc
            movimientos_inv.append(mov)
            val_mov = ValoracionInventario.objects.filter(id_movimiento=mov).first()
            if val_mov is not None:
                total_cogs += Decimal(str(val_mov.valor_total))
            elif mov.costo_unitario_movimiento:
                total_cogs += Decimal(str(mov.costo_unitario_movimiento)) * lp["cantidad"]

    nota.estado = "ENTREGADA"
    nota.save(update_fields=["estado"])

    # 5. FacturaFiscal si emitir_factura=True
    tasa_res = _resolver_tasa_bcv_factura(empresa, moneda_doc, hoy, tasa_explicit=tasa_cambio)
    factura = None
    if emitir_factura:
        numero_factura_pos = siguiente_numero(empresa, "FACTURA")
        numero_control_pos = obtener_siguiente_numero_control_fiscal(
            empresa,
            tipo_documento="FACTURA",
            referencia_documento=numero_factura_pos,
        )
        factura = FacturaFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            id_nota_venta_origen=nota,
            numero_control=numero_control_pos,
            numero_factura=numero_factura_pos,
            fecha_emision=hoy,
            base_imponible=base_imponible,
            descuento_global_porcentaje=desc_glob_pct,
            descuento_global_monto=desc_glob_mto,
            monto_iva=monto_iva,
            monto_igtf=monto_igtf,
            monto_total=monto_total,
            id_moneda=moneda_doc,
            tasa_cambio=tasa_res,
            estado="PAGADA",
            observaciones=observaciones or f"POS {nota.numero_nota}",
        )
        DetalleFacturaFiscal.objects.bulk_create(
            [
                DetalleFacturaFiscal(
                    id_factura=factura,
                    id_producto=lp["producto"],
                    id_variante=lp["variante"],
                    cantidad=lp["cantidad"],
                    precio_unitario=lp["precio_unitario"],
                    descuento_porcentaje=lp["descuento_porcentaje"],
                    descuento_monto=lp["descuento_monto"],
                    subtotal=lp["subtotal_bruto"],
                    monto_impuesto=lp["monto_impuesto"],
                    total_linea=lp["total_linea"],
                )
                for lp in lineas_prep
            ]
        )
        factura.notas_venta_consolidadas.add(nota)
        nota.convertido_a_factura = True
        nota.id_factura_resultante = factura
        nota.estado = "FACTURADA"
        nota.save(update_fields=["convertido_a_factura", "id_factura_resultante", "estado"])

    # 6. Registrar Pagos INGRESO + EGRESO vuelto multimoneda con MovimientoCajaBanco(id_caja_fisica)
    doc_origen = factura if factura is not None else nota
    tipo_doc_pago = "FACTURA_VENTA" if factura is not None else "NOTA_VENTA"
    pagos_creados: list[Pago] = []
    vueltos_creados: list[Pago] = []
    movimientos_caja = []

    for pp in pagos_prep:
        pago = Pago.objects.create(
            id_empresa=empresa,
            tipo_operacion="INGRESO",
            tipo_documento=tipo_doc_pago,
            id_documento=doc_origen.pk,
            id_contacto=contacto_cli,
            fecha_pago=timezone.now(),
            monto=pp["monto"],
            id_moneda=pp["moneda"],
            tasa=pp["tasa"],
            id_metodo_pago=pp["metodo"],
            referencia=pp["referencia"],
            observaciones=f"Cobro POS {doc_origen}",
            id_caja_fisica=caja_fis,
            id_caja_virtual=pp["caja_virtual"],
            id_cuenta_bancaria=pp["cuenta_bancaria"],
            id_datafono=pp["datafono"],
            id_usuario_registro=vendedor_obj,
        )
        try:
            _tx, mov_c = registrar_efectos_pago(pago)
        except TasaCambioError as exc:
            raise VentaError(str(exc)) from exc
        pagos_creados.append(pago)
        if mov_c is not None:
            movimientos_caja.append(mov_c)

    for vp in vueltos_prep:
        pago_eg = Pago.objects.create(
            id_empresa=empresa,
            tipo_operacion="EGRESO",
            tipo_documento="OTRO",
            id_documento=doc_origen.pk,
            id_contacto=contacto_cli,
            fecha_pago=timezone.now(),
            monto=vp["monto"],
            id_moneda=vp["moneda"],
            tasa=vp["tasa"],
            id_metodo_pago=vp["metodo"],
            referencia=vp["referencia"],
            observaciones=f"Vuelto POS {doc_origen}",
            id_caja_fisica=caja_fis,
            id_caja_virtual=vp["caja_virtual"],
            id_cuenta_bancaria=vp["cuenta_bancaria"],
            id_usuario_registro=vendedor_obj,
        )
        try:
            _tx_v, mov_v = registrar_efectos_pago(pago_eg)
        except TasaCambioError as exc:
            raise VentaError(str(exc)) from exc
        vueltos_creados.append(pago_eg)
        if mov_v is not None:
            movimientos_caja.append(mov_v)

    # 7. Un único asiento compuesto cuadrado (Caja ↔ Ingresos + IVA + IGTF + COGS/Inventario)
    asiento_pos = None
    if not contabilidad_habilitada(empresa):
        _emitir_outbox_asiento_externo(
            empresa=empresa,
            tipo_asiento="FACTURA_VENTA" if factura is not None else "NOTA_VENTA",
            documento=doc_origen,
            monto=monto_total,
            usuario=vendedor_obj,
            ambito=ambito_norm,
            detalles=[
                {"concepto": "base_imponible", "monto": str(base_imponible)},
                {"concepto": "monto_iva", "monto": str(monto_iva)},
                {"concepto": "monto_igtf", "monto": str(monto_igtf)},
                {"concepto": "total_cogs", "monto": str(total_cogs)},
            ],
        )
    else:
        mapeo_pago = (
            MapeoContable.objects.select_related("cuenta_debe", "id_diario")
            .filter(id_empresa=empresa, tipo_asiento="PAGO_CXC", activo=True)
            .first()
        )
        mapeo_venta = (
            MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
            .filter(
                id_empresa=empresa,
                tipo_asiento="FACTURA_VENTA" if factura is not None else "NOTA_VENTA",
                activo=True,
            )
            .first()
        )
        if mapeo_venta is None:
            mapeo_venta = (
                MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
                .filter(id_empresa=empresa, tipo_asiento="FACTURA_VENTA", activo=True)
                .first()
            )

        cuenta_caja = (
            mapeo_pago.cuenta_debe
            if mapeo_pago is not None
            else PlanCuentas.objects.filter(
                id_empresa=empresa, codigo_cuenta="1.1.01", activo=True, es_imputable=True
            ).first()
        )
        cuenta_ing = mapeo_venta.cuenta_haber if mapeo_venta is not None else None
        if cuenta_caja is not None and cuenta_ing is not None:
            lineas_asiento: list[dict[str, Any]] = []
            mapeo_iva = (
                MapeoContable.objects.select_related("cuenta_haber")
                .filter(id_empresa=empresa, tipo_asiento="FACTURA_VENTA_IVA", activo=True)
                .first()
            )
            if monto_iva > Decimal("0") and mapeo_iva is None and contribuyente_iva and factura is not None:
                raise VentaError(
                    "Configure el Mapeo Contable FACTURA_VENTA_IVA antes de cobrar en POS como contribuyente."
                )

            mapeo_igtf = (
                MapeoContable.objects.select_related("cuenta_haber")
                .filter(id_empresa=empresa, tipo_asiento="FACTURA_VENTA_IGTF", activo=True)
                .first()
            )
            cuenta_igtf = (
                mapeo_igtf.cuenta_haber
                if mapeo_igtf is not None
                else PlanCuentas.objects.filter(
                    id_empresa=empresa, codigo_cuenta="2.1.09", activo=True, es_imputable=True
                ).first()
            )
            from apps.contabilidad.services import convertir_a_moneda_base_empresa

            try:
                iva_q = (
                    convertir_a_moneda_base_empresa(
                        monto_iva,
                        moneda_doc,
                        empresa,
                        tasa_documento=tasa_res,
                        fecha=hoy,
                    )
                    if mapeo_iva is not None
                    else Decimal("0.00")
                )
                igtf_q = (
                    convertir_a_moneda_base_empresa(
                        monto_igtf,
                        moneda_doc,
                        empresa,
                        tasa_documento=tasa_res,
                        fecha=hoy,
                    )
                    if cuenta_igtf is not None
                    else Decimal("0.00")
                )
                base_q = convertir_a_moneda_base_empresa(
                    base_imponible,
                    moneda_doc,
                    empresa,
                    tasa_documento=tasa_res,
                    fecha=hoy,
                )
                total_pos_doc = (
                    base_imponible
                    + (monto_iva if mapeo_iva is not None else Decimal("0"))
                    + (monto_igtf if cuenta_igtf is not None else Decimal("0"))
                )
                debe_caja = convertir_a_moneda_base_empresa(
                    total_pos_doc,
                    moneda_doc,
                    empresa,
                    tasa_documento=tasa_res,
                    fecha=hoy,
                )
            except AsientoError as exc:
                raise VentaError(f"Error convirtiendo asiento POS a moneda base: {exc}") from exc

            debe_caja, base_q = cuadrar_desglose_moneda_base(debe_caja, base_q, iva_q, igtf_q)

            if debe_caja > Decimal("0"):
                lineas_asiento.append(
                    {
                        "cuenta": cuenta_caja,
                        "debe": debe_caja,
                        "haber": Decimal("0.00"),
                        "descripcion_detalle": f"Cobro POS {doc_origen}",
                    }
                )
                lineas_asiento.append(
                    {
                        "cuenta": cuenta_ing,
                        "debe": Decimal("0.00"),
                        "haber": base_q,
                        "descripcion_detalle": f"Ingresos POS {doc_origen}",
                    }
                )
                if iva_q > Decimal("0") and mapeo_iva is not None:
                    lineas_asiento.append(
                        {
                            "cuenta": mapeo_iva.cuenta_haber,
                            "debe": Decimal("0.00"),
                            "haber": iva_q,
                            "descripcion_detalle": f"IVA Débito POS {doc_origen}",
                        }
                    )
                if igtf_q > Decimal("0") and cuenta_igtf is not None:
                    lineas_asiento.append(
                        {
                            "cuenta": cuenta_igtf,
                            "debe": Decimal("0.00"),
                            "haber": igtf_q,
                            "descripcion_detalle": f"IGTF POS {doc_origen}",
                        }
                    )

            cogs_q = total_cogs.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if cogs_q > Decimal("0"):
                mapeo_cogs = (
                    MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber")
                    .filter(id_empresa=empresa, tipo_asiento="COSTO_VENTA", activo=True)
                    .first()
                )
                if mapeo_cogs is not None:
                    lineas_asiento.append(
                        {
                            "cuenta": mapeo_cogs.cuenta_debe,
                            "debe": cogs_q,
                            "haber": Decimal("0.00"),
                            "descripcion_detalle": f"Costo de Ventas POS {doc_origen}",
                        }
                    )
                    lineas_asiento.append(
                        {
                            "cuenta": mapeo_cogs.cuenta_haber,
                            "debe": Decimal("0.00"),
                            "haber": cogs_q,
                            "descripcion_detalle": f"Salida Inventario POS {doc_origen}",
                        }
                    )
                else:
                    raise VentaError("Configure el Mapeo Contable COSTO_VENTA para registrar COGS en POS.")

            if len(lineas_asiento) >= 2:
                try:
                    asiento_pos = crear_asiento_compuesto(
                        empresa=empresa,
                        fecha_asiento=hoy,
                        documento=doc_origen,
                        tipo="FACTURA_VENTA" if factura is not None else "NOTA_VENTA",
                        diario=mapeo_venta.id_diario if mapeo_venta is not None else None,
                        ambito=ambito_norm,
                        usuario=vendedor_obj,
                        descripcion=f"Venta POS {doc_origen}",
                        lineas=lineas_asiento,
                    )
                except AsientoError as exc:
                    raise VentaError(f"Error generando asiento POS: {exc}") from exc
        else:
            raise VentaError("Configure los mapeos contables de ventas/caja antes de cobrar en POS.")

    comision = devengar_comision_venta(nota)

    return {
        "nota_venta": nota,
        "factura": factura,
        "sesion_caja": sesion,
        "base_imponible": base_imponible,
        "monto_iva": monto_iva,
        "monto_igtf": monto_igtf,
        "monto_total": monto_total,
        "total_cogs": total_cogs.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "pagos": pagos_creados,
        "vueltos": vueltos_creados,
        "movimientos_inventario": movimientos_inv,
        "movimientos_caja": movimientos_caja,
        "asiento": asiento_pos,
        "comision": comision,
    }


@transaction.atomic
def aprobar_pago_portal_cliente(
    pago_portal,
    *,
    usuario,
    id_cuenta_bancaria=None,
    id_caja_virtual=None,
    id_caja_fisica=None,
    id_factura_destino=None,
    id_cxc_destino=None,
    tasa: Decimal | None = None,
    aplicar_fifo: bool = True,
    observaciones: str | None = None,
) -> dict[str, Any]:
    """
    Aprueba un PagoPortalCliente pendiente y lo concilia en finanzas/CxC/contabilidad:
      1. Crea finanzas.Pago(INGRESO) + MovimientoCajaBanco vía registrar_efectos_pago.
      2. Aplica el pago a CxC / FacturaFiscal (vía id_cxc_destino, id_factura_destino o FIFO),
         generando AsientoContable PAGO_CXC y diferencial cambiario si aplica.
      3. Marca PagoPortalCliente APROBADO vinculando id_pago_finanzas e id_usuario_validacion.
    """
    from apps.core.models import Usuarios
    from apps.cuentas_por_cobrar.models import CuentaPorCobrar
    from apps.finanzas.models import Caja, CajaFisica, CuentaBancariaEmpresa, Pago
    from apps.finanzas.services import TasaCambioError, registrar_efectos_pago
    from apps.finanzas.services_conciliacion_pagos import (
        ConciliacionPagoError,
        aplicar_pago_a_documentos,
        sugerir_distribucion_fifo,
    )
    from apps.ventas.models import FacturaFiscal, PagoPortalCliente

    pp = (
        PagoPortalCliente.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_cliente", "id_moneda", "id_metodo_pago")
        .get(pk=pago_portal.pk)
    )
    if pp.estado != "PENDIENTE_VALIDACION":
        raise VentaError(f"Solo se aprueban pagos en estado PENDIENTE_VALIDACION. Estado actual: {pp.estado}")

    empresa = pp.id_empresa
    cuenta_b = id_cuenta_bancaria or pp.id_cuenta_bancaria
    caja_v = id_caja_virtual or pp.id_caja_virtual
    caja_f = id_caja_fisica or pp.id_caja_fisica
    factura_dest = id_factura_destino or pp.id_factura_destino

    if cuenta_b is not None and not isinstance(cuenta_b, CuentaBancariaEmpresa):
        cuenta_b = _resolver_registro_empresa(
            CuentaBancariaEmpresa,
            cuenta_b,
            id_empresa=empresa,
            msg_error="La cuenta bancaria no pertenece a la empresa activa.",
        )
    elif cuenta_b is not None and cuenta_b.id_empresa_id != empresa.pk:
        raise VentaError("La cuenta bancaria no pertenece a la empresa activa.")

    if caja_v is not None and not isinstance(caja_v, Caja):
        caja_v = _resolver_registro_empresa(
            Caja,
            caja_v,
            empresa=empresa,
            msg_error="La caja virtual no pertenece a la empresa activa.",
        )
    elif caja_v is not None and caja_v.empresa_id != empresa.pk:
        raise VentaError("La caja virtual no pertenece a la empresa activa.")

    if caja_f is not None and not isinstance(caja_f, CajaFisica):
        caja_f = _resolver_registro_empresa(
            CajaFisica,
            caja_f,
            empresa=empresa,
            msg_error="La caja física no pertenece a la empresa activa.",
        )
    elif caja_f is not None and caja_f.empresa_id != empresa.pk:
        raise VentaError("La caja física no pertenece a la empresa activa.")

    if factura_dest is not None and not isinstance(factura_dest, FacturaFiscal):
        factura_dest = _resolver_registro_empresa(
            FacturaFiscal,
            factura_dest,
            id_empresa=empresa,
            msg_error="La factura destino no pertenece a la empresa activa.",
        )
    elif factura_dest is not None and factura_dest.id_empresa_id != empresa.pk:
        raise VentaError("La factura destino no pertenece a la empresa activa.")

    if cuenta_b is None and caja_v is None and caja_f is None:
        caja_v = Caja.objects.filter(empresa=empresa, moneda=pp.id_moneda, activa=True).first()
        if caja_v is None:
            cuenta_b = CuentaBancariaEmpresa.objects.filter(id_empresa=empresa, activo=True).first()
    if cuenta_b is None and caja_v is None and caja_f is None:
        raise VentaError("Debe indicar caja o cuenta bancaria destino para aprobar el pago del portal.")

    usuario_obj = usuario if isinstance(usuario, Usuarios) else None
    tasa_eff = Decimal(str(tasa)) if tasa is not None else Decimal(str(pp.tasa))

    pago = Pago.objects.create(
        id_empresa=empresa,
        tipo_operacion="INGRESO",
        tipo_documento="FACTURA_VENTA" if factura_dest is not None else "OTRO",
        id_documento=factura_dest.pk if factura_dest is not None else None,
        id_contacto=getattr(pp.id_cliente, "contacto", None),
        fecha_pago=timezone.now(),
        monto=pp.monto,
        id_moneda=pp.id_moneda,
        tasa=tasa_eff,
        id_metodo_pago=pp.id_metodo_pago,
        referencia=pp.referencia or f"PORTAL-{str(pp.id_pago_portal)[:8]}",
        observaciones=observaciones or pp.observaciones or "Pago portal cliente aprobado",
        id_cuenta_bancaria=cuenta_b,
        id_caja_virtual=caja_v,
        id_caja_fisica=caja_f,
        id_usuario_registro=usuario_obj,
    )
    try:
        _tx, mov = registrar_efectos_pago(pago)
    except TasaCambioError as exc:
        raise VentaError(str(exc)) from exc

    asignaciones = []
    if getattr(pp.id_cliente, "contacto_id", None) is not None:
        targets: list[dict[str, Any]] = []
        if id_cxc_destino is not None:
            if isinstance(id_cxc_destino, CuentaPorCobrar):
                cxc_obj = id_cxc_destino
                if cxc_obj.empresa_id != empresa.pk:
                    raise VentaError("La cuenta por cobrar no pertenece a la empresa activa.")
            else:
                cxc_obj = _resolver_registro_empresa(
                    CuentaPorCobrar,
                    id_cxc_destino,
                    empresa=empresa,
                    msg_error="La cuenta por cobrar no pertenece a la empresa activa.",
                )
            targets.append(
                {
                    "tipo_documento": "CUENTA_POR_COBRAR",
                    "id_documento": str(cxc_obj.pk),
                    "monto_asignado_pago": str(pago.monto),
                }
            )
        elif factura_dest is not None:
            cxc_fac = (
                CuentaPorCobrar.objects.filter(empresa=empresa)
                .filter(
                    models.Q(id_factura_fiscal=factura_dest)
                    | models.Q(documento_json__id_factura=str(factura_dest.pk))
                )
                .exclude(estado="pagada")
                .first()
            )
            if cxc_fac is not None:
                targets.append(
                    {
                        "tipo_documento": "CUENTA_POR_COBRAR",
                        "id_documento": str(cxc_fac.pk),
                        "monto_asignado_pago": str(min(Decimal(str(pago.monto)), Decimal(str(cxc_fac.monto)))),
                    }
                )
            else:
                targets.append(
                    {
                        "tipo_documento": "FACTURA_VENTA",
                        "id_documento": str(factura_dest.pk),
                        "monto_asignado_pago": str(pago.monto),
                    }
                )
        elif aplicar_fifo:
            propuesta = sugerir_distribucion_fifo(pago)
            for p_item in propuesta.get("propuestas", []):
                if p_item.get("tipo_documento") in ("CUENTA_POR_COBRAR", "FACTURA_VENTA"):
                    targets.append(
                        {
                            "tipo_documento": p_item["tipo_documento"],
                            "id_documento": p_item["id_documento"],
                            "monto_asignado_pago": str(p_item["monto_asignado_pago"]),
                        }
                    )

        if targets:
            try:
                asignaciones = aplicar_pago_a_documentos(
                    pago,
                    targets,
                    usuario=usuario_obj,
                    generar_asiento=True,
                )
            except ConciliacionPagoError as exc:
                raise VentaError(str(exc)) from exc

    pp.estado = "APROBADO"
    pp.id_pago_finanzas = pago
    pp.id_usuario_validacion = usuario_obj
    pp.fecha_validacion = timezone.now()
    pp.id_cuenta_bancaria = cuenta_b
    pp.id_caja_virtual = caja_v
    pp.id_caja_fisica = caja_f
    pp.id_factura_destino = factura_dest
    if observaciones:
        pp.observaciones = observaciones
    pp.save(
        update_fields=[
            "estado",
            "id_pago_finanzas",
            "id_usuario_validacion",
            "fecha_validacion",
            "id_cuenta_bancaria",
            "id_caja_virtual",
            "id_caja_fisica",
            "id_factura_destino",
            "observaciones",
        ]
    )

    return {
        "pago_portal": pp,
        "pago": pago,
        "movimiento": mov,
        "asignaciones": asignaciones,
    }


@transaction.atomic
def rechazar_pago_portal_cliente(pago_portal, *, usuario, motivo: str = ""):
    from apps.core.models import Usuarios
    from apps.ventas.models import PagoPortalCliente

    pp = PagoPortalCliente.objects.select_for_update(of=("self",)).get(pk=pago_portal.pk)
    if pp.estado != "PENDIENTE_VALIDACION":
        raise VentaError(f"Solo se rechazan pagos PENDIENTE_VALIDACION. Estado actual: {pp.estado}")
    pp.estado = "RECHAZADO"
    pp.id_usuario_validacion = usuario if isinstance(usuario, Usuarios) else None
    pp.fecha_validacion = timezone.now()
    if motivo:
        pp.observaciones = motivo
    pp.save(update_fields=["estado", "id_usuario_validacion", "fecha_validacion", "observaciones"])
    return pp
