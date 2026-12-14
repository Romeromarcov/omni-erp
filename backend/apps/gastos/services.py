"""
Lógica de negocio del módulo de Gastos (R-CODE-11 en la aprobación).

Flujo:
  aprobar_gasto()  → valida respaldo (factura), transiciona a APROBADO/CONTABILIZADO
                     y genera el/los asiento(s) contables:
                       GASTO     → DR Cuenta Gasto  / CR CxP o Banco   (base sin IVA)
                       GASTO_IVA → DR IVA Crédito    / CR CxP o Banco   (porción IVA)
  rechazar_gasto() → transiciona a RECHAZADO.

El crédito (CxP o Banco) lo decide el `MapeoContable` del tenant (cuenta_haber),
no este servicio: una empresa que difiere el pago mapea CxP; una que paga al
contado mapea Banco/Caja. Espejo de `ventas.services.confirmar_nota_venta` y de
`compras.services.registrar_factura_compra`.
"""

import logging
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.contabilidad.services import AsientoError, generar_asiento_o_fallar

logger = logging.getLogger(__name__)


class GastoError(Exception):
    pass


def aprobar_gasto(gasto, usuario=None) -> dict:
    """
    Aprueba un gasto pendiente y genera su(s) asiento(s) contable(s).

    Reglas de respaldo (spec Gastos):
      - Si la categoría exige factura (``requiere_factura``) y el gasto no la
        tiene (``tiene_factura=False``) → se bloquea la aprobación.
      - Si el gasto no tiene factura (y la categoría no la exige) → se aprueba
        igual pero se marca ``sin_respaldo=True`` (gasto sin soporte documental).

    Args:
        gasto:   Instancia Gasto en estado PENDIENTE_APROBACION.
        usuario: Usuarios que aprueba (trazabilidad del asiento). Opcional.

    Returns:
        {"gasto": Gasto, "asiento": AsientoContable|None,
         "asiento_iva": AsientoContable|None}

    Raises:
        GastoError: estado inválido, falta de factura obligatoria, período
                    cerrado o fallo del asiento obligatorio.
    """
    from apps.gastos.models import Gasto

    # Pre-chequeo SIN lock para el gate de aprobación: ``crear_solicitud``
    # confirma su propia transacción y debe sobrevivir al ``raise`` (si estuviera
    # dentro de la atomic de contabilización, el raise la revertiría). La
    # contabilización con lock vive en ``_contabilizar_gasto``.
    gasto = Gasto.objects.select_related("id_categoria_gasto", "id_empresa").get(pk=gasto.pk)

    if gasto.estado_gasto != "PENDIENTE_APROBACION":
        raise GastoError(f"Solo se aprueban gastos PENDIENTE_APROBACION. Estado: {gasto.estado_gasto}")

    categoria = gasto.id_categoria_gasto
    if getattr(categoria, "requiere_factura", False) and not gasto.tiene_factura:
        raise GastoError("La categoría exige factura de respaldo: adjunte la factura antes de aprobar.")

    empresa = gasto.id_empresa

    # Reglas de aprobación configurables (T03): si el monto supera el umbral del
    # tenant (gestion_aprobaciones tipo GASTO), la aprobación se bloquea hasta que
    # la SolicitudAprobacion quede APROBADA.
    from apps.gestion_aprobaciones.services import (
        crear_solicitud,
        esta_aprobada,
        requiere_aprobacion,
    )

    if requiere_aprobacion(empresa, "GASTO", gasto.monto) and not esta_aprobada(
        gasto, monto_minimo_aprobado=gasto.monto
    ):
        crear_solicitud(gasto, empresa, usuario, "GASTO", gasto.monto)
        raise GastoError(
            "El gasto supera el umbral y requiere aprobación. Se registró la "
            "solicitud; un aprobador debe resolverla antes de aprobar el gasto."
        )

    return _contabilizar_gasto(gasto, usuario)


@transaction.atomic
def _contabilizar_gasto(gasto, usuario=None) -> dict:
    """Contabiliza un gasto ya autorizado, bajo lock pesimista. Separado de
    ``aprobar_gasto`` para que el gate de aprobación (que crea la solicitud y
    lanza) no comparta la transacción que aquí se confirma."""
    from apps.gastos.models import Gasto

    # Lock para evitar doble aprobación concurrente; re-valida bajo lock.
    gasto = (
        Gasto.objects.select_for_update(of=("self",))
        .select_related("id_categoria_gasto", "id_empresa", "id_centro_costo")
        .get(pk=gasto.pk)
    )
    if gasto.estado_gasto != "PENDIENTE_APROBACION":
        raise GastoError(f"Solo se aprueban gastos PENDIENTE_APROBACION. Estado: {gasto.estado_gasto}")
    empresa = gasto.id_empresa

    # Enforcement de cierre de período fiscal: la aprobación postea un asiento.
    from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

    try:
        validar_periodo_abierto(empresa, gasto.fecha_gasto)
    except PeriodoCerradoError as exc:
        raise GastoError(str(exc)) from exc

    # Marca de gasto sin soporte documental (no bloquea, pero queda registrado).
    gasto.sin_respaldo = not gasto.tiene_factura
    gasto.estado_gasto = "APROBADO"

    monto_total = Decimal(str(gasto.monto))
    monto_iva = Decimal(str(gasto.monto_iva or 0))
    monto_base = monto_total - monto_iva
    if monto_base < 0:
        raise GastoError(
            f"La base del gasto (monto - IVA = {monto_base}) no puede ser negativa: "
            "el IVA no puede exceder el monto total."
        )
    if monto_total <= 0:
        raise GastoError(f"El monto del gasto debe ser mayor a cero. Obtenido: {monto_total}")

    # Si el gasto tiene líneas de imputación (DetalleGasto), deben reconciliar con
    # el encabezado: el asiento se postea desde el encabezado, así que una
    # divergencia silenciosa entre líneas y total sería un descuadre de imputación.
    detalles = list(gasto.detalles.all())
    if detalles:
        suma_detalles = sum(
            (Decimal(str(d.monto)) + Decimal(str(d.monto_iva or 0)) for d in detalles),
            Decimal("0"),
        )
        if suma_detalles != monto_total:
            raise GastoError(
                f"Las líneas del gasto ({suma_detalles}) no reconcilian con el "
                f"monto del encabezado ({monto_total})."
            )

    # R-CODE-11 centralizado. Si la empresa exige contabilidad y falta el mapeo,
    # AsientoError revierte toda la transacción (la aprobación no queda a medias).
    # Cada porción se postea solo si es > 0: un gasto 100% IVA (base 0) genera
    # únicamente el asiento GASTO_IVA, simétrico al caso sin IVA (solo GASTO).
    asiento = None
    asiento_iva = None
    try:
        from apps.contabilidad.services import convertir_a_moneda_base_empresa, cuadrar_desglose_moneda_base

        mon_gasto = getattr(gasto, "id_moneda", None)
        tasa_gasto = getattr(gasto, "tasa_cambio", None)
        monto_base_mb = (
            convertir_a_moneda_base_empresa(
                monto_base,
                mon_gasto,
                empresa,
                tasa_documento=tasa_gasto,
                fecha=gasto.fecha_gasto,
            )
            if monto_base > 0
            else Decimal("0.00")
        )
        monto_iva_mb = (
            convertir_a_moneda_base_empresa(
                monto_iva,
                mon_gasto,
                empresa,
                tasa_documento=tasa_gasto,
                fecha=gasto.fecha_gasto,
            )
            if monto_iva > 0
            else Decimal("0.00")
        )
        if monto_base > 0 and monto_iva > 0:
            total_gasto_mb = convertir_a_moneda_base_empresa(
                monto_total,
                mon_gasto,
                empresa,
                tasa_documento=tasa_gasto,
                fecha=gasto.fecha_gasto,
            )
            _, monto_base_mb = cuadrar_desglose_moneda_base(total_gasto_mb, monto_base_mb, monto_iva_mb)

        if monto_base_mb > 0:
            asiento, _ = generar_asiento_o_fallar(
                "GASTO",
                gasto,
                empresa,
                monto_base_mb,
                usuario=usuario,
                ambito=gasto.ambito,
                centro_costo=gasto.id_centro_costo,
            )
        if monto_iva_mb > 0:
            asiento_iva, _ = generar_asiento_o_fallar(
                "GASTO_IVA",
                gasto,
                empresa,
                monto_iva_mb,
                usuario=usuario,
                ambito=gasto.ambito,
                centro_costo=gasto.id_centro_costo,
            )
    except AsientoError as exc:
        raise GastoError(f"Error generando asiento del gasto: {exc}") from exc

    # Si se generó algún asiento (base o IVA), el gasto queda contabilizado.
    if asiento is not None or asiento_iva is not None:
        gasto.estado_gasto = "CONTABILIZADO"

    gasto.save(update_fields=["estado_gasto", "sin_respaldo"])

    logger.info(
        "Gasto aprobado | empresa=%s | gasto=%s | estado=%s | sin_respaldo=%s",
        empresa.pk,
        gasto.pk,
        gasto.estado_gasto,
        gasto.sin_respaldo,
    )

    return {"gasto": gasto, "asiento": asiento, "asiento_iva": asiento_iva}


@transaction.atomic
def rechazar_gasto(gasto, usuario=None, motivo: str = "") -> dict:
    """Rechaza un gasto pendiente. No genera asiento."""
    from apps.gastos.models import Gasto

    gasto = Gasto.objects.select_for_update().get(pk=gasto.pk)
    if gasto.estado_gasto != "PENDIENTE_APROBACION":
        raise GastoError(f"Solo se rechazan gastos PENDIENTE_APROBACION. Estado: {gasto.estado_gasto}")
    gasto.estado_gasto = "RECHAZADO"
    gasto.save(update_fields=["estado_gasto"])
    logger.info("Gasto rechazado | gasto=%s | motivo=%s", gasto.pk, motivo or "—")
    return {"gasto": gasto}


def _desembolsar_caja_o_banco(
    *,
    empresa,
    monto: Decimal,
    moneda,
    concepto: str,
    referencia: str,
    usuario,
    caja=None,
    cuenta_bancaria=None,
    fecha=None,
):
    """Registra un egreso atómico en Caja virtual o CuentaBancariaEmpresa."""
    from apps.finanzas.models import Caja, CuentaBancariaEmpresa, MovimientoCajaBanco

    monto = Decimal(str(monto))
    if monto <= 0:
        raise GastoError("El monto a desembolsar debe ser mayor a cero.")
    if bool(caja) == bool(cuenta_bancaria):
        raise GastoError("Debe indicar exactamente una caja o una cuenta bancaria para realizar el pago.")
    if usuario is None:
        raise GastoError("Se requiere el usuario autenticado para registrar el movimiento de caja/banco.")

    ahora = timezone.now()
    fecha_mov = fecha or ahora.date()

    if caja is not None:
        caja_lock = Caja.objects.select_for_update().get(pk=caja.pk)
        if caja_lock.empresa_id != empresa.pk:
            raise GastoError("La caja seleccionada no pertenece a la empresa del documento.")
        if not caja_lock.activa:
            raise GastoError("La caja seleccionada está inactiva.")
        if caja_lock.moneda_id != moneda.pk:
            raise GastoError("La moneda de la caja no coincide con la moneda del gasto/reembolso.")
        if Decimal(str(caja_lock.saldo_actual)) < monto:
            raise GastoError(
                f"Saldo insuficiente en caja '{caja_lock.nombre}' "
                f"(disponible: {caja_lock.saldo_actual}, requerido: {monto})."
            )
        saldo_ant = Decimal(str(caja_lock.saldo_actual))
        saldo_nvo = saldo_ant - monto
        caja_lock.saldo_actual = saldo_nvo
        caja_lock.save(update_fields=["saldo_actual"])
        return MovimientoCajaBanco.objects.create(
            id_empresa=empresa,
            fecha_movimiento=fecha_mov,
            hora_movimiento=ahora.time(),
            tipo_movimiento="EGRESO",
            monto=monto,
            id_moneda=moneda,
            concepto=concepto[:255],
            referencia=(referencia or "")[:100] or None,
            id_caja=caja_lock,
            saldo_anterior=saldo_ant,
            saldo_nuevo=saldo_nvo,
            id_usuario_registro=usuario,
        )

    cuenta_lock = CuentaBancariaEmpresa.objects.select_for_update().get(pk=cuenta_bancaria.pk)
    if cuenta_lock.id_empresa_id != empresa.pk:
        raise GastoError("La cuenta bancaria seleccionada no pertenece a la empresa del documento.")
    if not cuenta_lock.activo:
        raise GastoError("La cuenta bancaria seleccionada está inactiva.")
    if cuenta_lock.id_moneda_id != moneda.pk:
        raise GastoError("La moneda de la cuenta bancaria no coincide con la moneda del gasto/reembolso.")
    if Decimal(str(cuenta_lock.saldo_actual)) < monto:
        raise GastoError(
            f"Saldo insuficiente en cuenta bancaria '{cuenta_lock.nombre_banco}' "
            f"(disponible: {cuenta_lock.saldo_actual}, requerido: {monto})."
        )
    saldo_ant = Decimal(str(cuenta_lock.saldo_actual))
    saldo_nvo = saldo_ant - monto
    cuenta_lock.saldo_actual = saldo_nvo
    cuenta_lock.save(update_fields=["saldo_actual"])
    return MovimientoCajaBanco.objects.create(
        id_empresa=empresa,
        fecha_movimiento=fecha_mov,
        hora_movimiento=ahora.time(),
        tipo_movimiento="EGRESO",
        monto=monto,
        id_moneda=moneda,
        concepto=concepto[:255],
        referencia=(referencia or "")[:100] or None,
        id_cuenta_bancaria=cuenta_lock,
        saldo_anterior=saldo_ant,
        saldo_nuevo=saldo_nvo,
        id_usuario_registro=usuario,
    )


@transaction.atomic
def pagar_gasto(
    gasto,
    *,
    usuario,
    caja=None,
    cuenta_bancaria=None,
    referencia: str = "",
    fecha_pago=None,
) -> dict:
    """Registra el pago directo de un gasto aprobado/contabilizado desde caja o banco."""
    from apps.gastos.models import Gasto

    gasto = (
        Gasto.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_moneda", "id_centro_costo")
        .get(pk=gasto.pk)
    )
    if gasto.estado_gasto not in ("APROBADO", "CONTABILIZADO"):
        raise GastoError(
            f"Solo se pueden pagar gastos en estado APROBADO o CONTABILIZADO. Estado: {gasto.estado_gasto}"
        )

    empresa = gasto.id_empresa
    fecha_ef = fecha_pago or timezone.now().date()
    if gasto.ambito == "FISCAL":
        from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

        try:
            validar_periodo_abierto(empresa, fecha_ef)
        except PeriodoCerradoError as exc:
            raise GastoError(str(exc)) from exc

    mov = _desembolsar_caja_o_banco(
        empresa=empresa,
        monto=gasto.monto,
        moneda=gasto.id_moneda,
        concepto=f"Pago gasto: {gasto.descripcion}",
        referencia=referencia or (gasto.numero_factura or f"GASTO-{str(gasto.pk)[:8]}"),
        usuario=usuario,
        caja=caja,
        cuenta_bancaria=cuenta_bancaria,
        fecha=fecha_ef,
    )

    try:
        asiento, _ = generar_asiento_o_fallar(
            "PAGO_CXP",
            gasto,
            empresa,
            gasto.monto,
            usuario=usuario,
            ambito=gasto.ambito,
            centro_costo=gasto.id_centro_costo,
        )
    except AsientoError as exc:
        raise GastoError(f"Error generando asiento de pago de gasto: {exc}") from exc

    gasto.estado_gasto = "PAGADO"
    gasto.id_movimiento_pago = mov
    gasto.fecha_pago = fecha_ef
    gasto.save(update_fields=["estado_gasto", "id_movimiento_pago", "fecha_pago"])

    return {"gasto": gasto, "movimiento": mov, "asiento": asiento}


@transaction.atomic
def procesar_pago_reembolso(
    reembolso,
    *,
    usuario=None,
    caja=None,
    cuenta_bancaria=None,
    referencia: str = "",
) -> dict:
    """Procesa atómicamente el pago de un reembolso, descontando caja/banco si se especifica."""
    from apps.gastos.models import Gasto, ReembolsoGasto

    reembolso = (
        ReembolsoGasto.objects.select_for_update(of=("self",))
        .select_related(
            "id_empresa",
            "id_moneda",
            "id_gasto",
            "id_gasto__id_centro_costo",
            "id_caja",
            "id_cuenta_bancaria",
        )
        .get(pk=reembolso.pk)
    )
    if reembolso.estado_reembolso != "PENDIENTE":
        raise GastoError("Solo se pueden procesar reembolsos pendientes")
    if caja is not None and cuenta_bancaria is not None:
        raise GastoError("No puede indicar caja y cuenta bancaria simultáneamente.")

    caja_ef = caja if caja is not None else (reembolso.id_caja if cuenta_bancaria is None else None)
    cuenta_ef = (
        cuenta_bancaria if cuenta_bancaria is not None else (reembolso.id_cuenta_bancaria if caja is None else None)
    )

    empresa = reembolso.id_empresa
    gasto = Gasto.objects.select_for_update().get(pk=reembolso.id_gasto_id)

    if gasto.ambito == "FISCAL":
        from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

        try:
            validar_periodo_abierto(empresa, reembolso.fecha_reembolso)
        except PeriodoCerradoError as exc:
            raise GastoError(str(exc)) from exc

    mov = None
    if caja_ef is not None or cuenta_ef is not None:
        mov = _desembolsar_caja_o_banco(
            empresa=empresa,
            monto=reembolso.monto_reembolso,
            moneda=reembolso.id_moneda,
            concepto=f"Reembolso gasto: {gasto.descripcion}",
            referencia=referencia or f"REEMB-{str(reembolso.pk)[:8]}",
            usuario=usuario,
            caja=caja_ef,
            cuenta_bancaria=cuenta_ef,
            fecha=reembolso.fecha_reembolso,
        )
        reembolso.id_caja = caja_ef
        reembolso.id_cuenta_bancaria = cuenta_ef
        reembolso.id_movimiento_pago = mov

    asiento = None
    try:
        asiento, _ = generar_asiento_o_fallar(
            "PAGO_CXP",
            reembolso,
            empresa,
            reembolso.monto_reembolso,
            usuario=usuario,
            ambito=gasto.ambito,
            centro_costo=gasto.id_centro_costo,
        )
    except AsientoError as exc:
        raise GastoError(f"Error generando asiento de pago de reembolso: {exc}") from exc

    reembolso.estado_reembolso = "PAGADO"
    reembolso.save(update_fields=["estado_reembolso", "id_caja", "id_cuenta_bancaria", "id_movimiento_pago"])

    if gasto.estado_gasto in ("APROBADO", "CONTABILIZADO"):
        gasto.estado_gasto = "REEMBOLSADO"
        gasto.save(update_fields=["estado_gasto"])

    return {"reembolso": reembolso, "movimiento": mov, "asiento": asiento}


@transaction.atomic
def anular_reembolso(reembolso):
    """Anula un reembolso siempre que no haya sido pagado."""
    from apps.gastos.models import ReembolsoGasto

    reembolso = ReembolsoGasto.objects.select_for_update().get(pk=reembolso.pk)
    if reembolso.estado_reembolso == "PAGADO":
        raise GastoError("No se puede anular un reembolso ya pagado")
    reembolso.estado_reembolso = "ANULADO"
    reembolso.save(update_fields=["estado_reembolso"])
    return reembolso
