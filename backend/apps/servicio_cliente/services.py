"""Servicios de dominio para servicio_cliente: cálculo de SLA y vinculación RMA."""

from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

SLA_HORAS_POR_PRIORIDAD: dict[str, int] = {
    "URGENTE": 4,
    "ALTA": 8,
    "MEDIA": 24,
    "BAJA": 72,
}


class ServicioClienteError(ValidationError):
    """Error de dominio para operaciones de soporte, SLA y RMA."""

    def __str__(self) -> str:
        if getattr(self, "messages", None):
            return "; ".join(str(m) for m in self.messages)
        return super().__str__()


def calcular_fecha_limite_sla(prioridad: str, base_dt: datetime | None = None) -> datetime:
    """Calcula la fecha límite de SLA a partir de la prioridad del ticket."""
    horas = SLA_HORAS_POR_PRIORIDAD.get(str(prioridad or "MEDIA").upper(), 24)
    inicio = base_dt or timezone.now()
    return inicio + timedelta(hours=horas)


def evaluar_sla_ticket(ticket, *, ahora: datetime | None = None, guardar: bool = True) -> bool:
    """Evalúa y actualiza ``fecha_limite_sla``, ``sla_vencimiento`` y ``sla_incumplido``."""
    cambios: list[str] = []
    limite = ticket.fecha_limite_sla or ticket.sla_vencimiento
    if limite is None:
        limite = calcular_fecha_limite_sla(ticket.prioridad, ticket.fecha_apertura)
        ticket.fecha_limite_sla = limite
        ticket.sla_vencimiento = limite
        cambios.extend(["fecha_limite_sla", "sla_vencimiento"])
    else:
        if ticket.fecha_limite_sla != limite:
            ticket.fecha_limite_sla = limite
            cambios.append("fecha_limite_sla")
        if ticket.sla_vencimiento != limite:
            ticket.sla_vencimiento = limite
            cambios.append("sla_vencimiento")

    referencia = (
        ticket.fecha_cierre
        if ticket.estado_ticket in ("RESUELTO", "CERRADO") and ticket.fecha_cierre is not None
        else (ahora or timezone.now())
    )
    incumplido = bool(limite and referencia > limite)
    if ticket.sla_incumplido != incumplido:
        ticket.sla_incumplido = incumplido
        cambios.append("sla_incumplido")

    if guardar and cambios:
        ticket.save(update_fields=cambios)
    return incumplido


def evaluar_sla_tickets_queryset(queryset, *, ahora: datetime | None = None) -> dict[str, int]:
    """Evalúa el SLA sobre un queryset de tickets y devuelve contadores de actualización."""
    now_ref = ahora or timezone.now()
    evaluados = 0
    incumplidos = 0
    for ticket in queryset:
        evaluados += 1
        if evaluar_sla_ticket(ticket, ahora=now_ref, guardar=True):
            incumplidos += 1
    return {"evaluados": evaluados, "incumplidos": incumplidos}


@transaction.atomic
def crear_o_vincular_rma(
    ticket,
    *,
    motivo_devolucion: str = "DEFECTO",
    usuario=None,
    devolucion_existente=None,
    observaciones: str = "",
):
    """
    Vincula una ``ventas.DevolucionVenta`` existente al ticket o genera un nuevo
    RMA (DevolucionVenta en estado PENDIENTE) ligado al cliente/factura del ticket.
    """
    from apps.crm.models import Cliente
    from apps.finanzas.models import Moneda
    from apps.servicio_cliente.models import InteraccionTicket
    from apps.ventas.models import DevolucionVenta

    if devolucion_existente is not None:
        if devolucion_existente.id_empresa_id != ticket.id_empresa_id:
            raise ServicioClienteError("La devolución seleccionada pertenece a otra empresa.")
        ticket.id_devolucion = devolucion_existente
        ticket.save(update_fields=["id_devolucion"])
        InteraccionTicket.objects.create(
            id_ticket=ticket,
            tipo_interaccion="CAMBIO_ESTADO",
            contenido=f"Ticket vinculado al RMA {devolucion_existente.numero_devolucion}.",
            id_usuario_interactor_temp=getattr(usuario, "pk", None),
        )
        return devolucion_existente

    cliente = ticket.id_cliente
    if cliente is None and ticket.id_factura is not None:
        cliente = ticket.id_factura.id_cliente
    if cliente is None and ticket.id_pedido is not None:
        cliente = ticket.id_pedido.id_cliente
    if cliente is None and ticket.id_cliente_temp is not None:
        cliente = Cliente.objects.filter(id_empresa=ticket.id_empresa, pk=ticket.id_cliente_temp).first()
    if cliente is None:
        raise ServicioClienteError("El ticket debe tener un cliente, factura o pedido asociado para generar un RMA.")

    motivo_norm = str(motivo_devolucion or "DEFECTO").strip().upper()
    motivos_validos = {"DEFECTO", "GARANTIA", "ERROR_ENTREGA", "CAMBIO_CLIENTE", "VENCIMIENTO", "OTRO"}
    if motivo_norm not in motivos_validos:
        raise ServicioClienteError("Motivo de devolución inválido para el RMA.")

    moneda = (
        getattr(ticket.id_factura, "id_moneda", None)
        or ticket.id_empresa.id_moneda_base
        or ticket.id_empresa.id_moneda_pais
        or Moneda.objects.filter(es_generica=True).first()
    )
    if moneda is None:
        raise ServicioClienteError("No existe moneda configurada en la empresa para registrar la devolución RMA.")

    base_num = f"RMA-{ticket.numero_ticket}"[:42]
    numero_rma = base_num
    if DevolucionVenta.objects.filter(id_empresa=ticket.id_empresa, numero_devolucion=numero_rma).exists():
        numero_rma = f"{base_num[:35]}-{str(ticket.pk.hex)[:6].upper()}"

    devolucion = DevolucionVenta.objects.create(
        id_empresa=ticket.id_empresa,
        id_cliente=cliente,
        id_factura_origen=ticket.id_factura,
        numero_devolucion=numero_rma,
        fecha_devolucion=timezone.localdate(),
        motivo_devolucion=motivo_norm,
        estado="PENDIENTE",
        monto_total=Decimal("0.00"),
        id_moneda=moneda,
        observaciones=observaciones or f"RMA generado desde ticket {ticket.numero_ticket}",
    )
    ticket.id_devolucion = devolucion
    if ticket.id_cliente is None:
        ticket.id_cliente = cliente
    ticket.save(update_fields=["id_devolucion", "id_cliente"])

    InteraccionTicket.objects.create(
        id_ticket=ticket,
        tipo_interaccion="CAMBIO_ESTADO",
        contenido=f"RMA generado y vinculado al ticket: {devolucion.numero_devolucion}.",
        id_usuario_interactor_temp=getattr(usuario, "pk", None),
    )
    return devolucion
