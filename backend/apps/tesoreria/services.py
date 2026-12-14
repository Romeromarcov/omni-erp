"""
Servicios de Tesorería — Conciliación Bancaria.

registrar_movimiento_bancario(): crea un MovimientoBancario manual.
importar_extracto_csv():         importa múltiples movimientos desde CSV.
conciliar_automatico():          empareja movimientos con pagos internos por monto+fecha.
iniciar_conciliacion():          crea una sesión ConciliacionBancaria.
cerrar_conciliacion():           cierra y calcula diferencias.
"""

from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import IO, TYPE_CHECKING

from django.db import transaction

if TYPE_CHECKING:  # BUILD-1: solo para anotaciones (evita F821)
    from .models import MovimientoBancario, ConciliacionBancaria


class ConciliacionError(Exception):
    """Error de negocio en el proceso de conciliación."""


# ── registrar_movimiento_bancario ──────────────────────────────────────────────


def registrar_movimiento_bancario(
    *,
    empresa,
    cuenta_bancaria,
    fecha_mov: date,
    descripcion: str,
    tipo: str,
    monto: Decimal,
    referencia: str = "",
    origen: str = "MANUAL",
) -> "MovimientoBancario":
    """
    Registra un movimiento bancario individual.

    Args:
        empresa:         instancia Empresa (multi-tenant).
        cuenta_bancaria: instancia CuentaBancariaEmpresa.
        fecha_mov:       fecha del movimiento.
        descripcion:     descripción del movimiento.
        tipo:            "DEBITO" o "CREDITO".
        monto:           monto positivo (Decimal).
        referencia:      referencia bancaria (opcional).
        origen:          "MANUAL" | "CSV" | "API".

    Returns:
        MovimientoBancario creado.

    Raises:
        ConciliacionError: si el tipo es inválido o el monto es ≤ 0.
    """
    from .models import MovimientoBancario

    if tipo not in ("DEBITO", "CREDITO"):
        raise ConciliacionError(f"Tipo inválido: '{tipo}'. Use 'DEBITO' o 'CREDITO'.")
    if monto <= 0:
        raise ConciliacionError(f"El monto debe ser mayor que cero. Recibido: {monto}.")

    # Validar que la cuenta pertenece a la empresa
    if str(cuenta_bancaria.id_empresa_id) != str(empresa.pk):
        raise ConciliacionError("La cuenta bancaria no pertenece a la empresa indicada.")

    return MovimientoBancario.objects.create(
        id_empresa=empresa,
        id_cuenta_bancaria=cuenta_bancaria,
        fecha_mov=fecha_mov,
        descripcion=descripcion[:300],
        tipo=tipo,
        monto=monto,
        referencia=referencia[:100] if referencia else "",
        estado="PENDIENTE",
        origen=origen,
    )


# ── importar_extracto_csv ──────────────────────────────────────────────────────

CSV_CAMPOS = ["fecha", "descripcion", "tipo", "monto", "referencia"]


def importar_extracto_csv(
    empresa,
    cuenta_bancaria,
    archivo_csv: IO,
) -> dict:
    """
    Importa un extracto bancario desde un archivo CSV.

    Formato esperado del CSV (con cabecera):
        fecha,descripcion,tipo,monto,referencia
        2026-05-01,Pago cliente X,CREDITO,1500.00,REF-001
        2026-05-03,Débito comision,DEBITO,25.00,

    Args:
        empresa:        instancia Empresa.
        cuenta_bancaria: instancia CuentaBancariaEmpresa.
        archivo_csv:    file-like object (texto) con el CSV.

    Returns:
        dict con claves: importados, errores, lineas_error.
    """
    from .models import MovimientoBancario

    if str(cuenta_bancaria.id_empresa_id) != str(empresa.pk):
        raise ConciliacionError("La cuenta bancaria no pertenece a la empresa indicada.")

    contenido = archivo_csv.read()
    if isinstance(contenido, bytes):
        contenido = contenido.decode("utf-8")

    reader = csv.DictReader(io.StringIO(contenido))
    errores = 0
    lineas_error = []
    por_crear: list[MovimientoBancario] = []

    for i, fila in enumerate(reader, start=2):  # fila 1 = cabecera
        try:
            fecha_str = (fila.get("fecha") or "").strip()
            descripcion = (fila.get("descripcion") or "").strip()
            tipo = (fila.get("tipo") or "").strip().upper()
            monto_str = (fila.get("monto") or "").strip()
            referencia = (fila.get("referencia") or "").strip()

            if not fecha_str or not monto_str:
                raise ValueError("Campos 'fecha' y 'monto' son obligatorios.")

            fecha = date.fromisoformat(fecha_str)
            monto = Decimal(monto_str)
            if tipo not in ("DEBITO", "CREDITO"):
                raise ConciliacionError(f"Tipo inválido: '{tipo}'. Use 'DEBITO' o 'CREDITO'.")
            if monto <= 0:
                raise ConciliacionError(f"El monto debe ser mayor que cero. Recibido: {monto}.")

            por_crear.append(
                MovimientoBancario(
                    id_empresa=empresa,
                    id_cuenta_bancaria=cuenta_bancaria,
                    fecha_mov=fecha,
                    descripcion=(descripcion or "Sin descripción")[:300],
                    tipo=tipo,
                    monto=monto,
                    referencia=referencia[:100] if referencia else "",
                    estado="PENDIENTE",
                    origen="CSV",
                )
            )

        except (ConciliacionError, ValueError, InvalidOperation, KeyError) as exc:
            errores += 1
            lineas_error.append({"linea": i, "error": str(exc)})

    if por_crear:
        MovimientoBancario.objects.bulk_create(por_crear)

    return {"importados": len(por_crear), "errores": errores, "lineas_error": lineas_error}


# ── conciliar_automatico ───────────────────────────────────────────────────────


def conciliar_automatico(
    empresa,
    cuenta_bancaria,
    tolerancia_dias: int = 3,
) -> dict:
    """
    Empareja automáticamente movimientos bancarios pendientes con pagos internos.

    Estrategia de matching (por prioridad):
    1. Monto exacto + misma referencia (texto).
    2. Monto exacto + fecha dentro de tolerancia_dias.

    Concilia movimientos CREDITO con pagos INGRESO y movimientos DEBITO con pagos EGRESO de la misma cuenta.

    Returns:
        dict con claves: conciliados, sin_match, total_procesados.
    """
    from django.db import transaction

    from apps.finanzas.models import CuentaBancariaEmpresa

    from .models import (
        ConciliacionBancaria,
        MovimientoBancario,
        PropuestaConciliacionBancaria,
    )

    conciliados = 0
    sin_match = 0

    # BUG-M5 + orden canónico de locks: CuentaBancariaEmpresa -> MovimientoBancario -> Propuesta
    with transaction.atomic():
        CuentaBancariaEmpresa.objects.select_for_update().get(pk=cuenta_bancaria.pk)
        periodos_cerrados = list(
            ConciliacionBancaria.objects.filter(
                id_empresa=empresa,
                id_cuenta_bancaria=cuenta_bancaria,
                estado="CERRADA",
            ).values_list("periodo_inicio", "periodo_fin")
        )
        movimientos_pendientes = list(
            MovimientoBancario.objects.select_for_update()
            .filter(
                id_empresa=empresa,
                id_cuenta_bancaria=cuenta_bancaria,
                estado="PENDIENTE",
                tipo__in=["CREDITO", "DEBITO"],
                activo=True,
            )
            .order_by("fecha_mov")
        )
        props_por_mov = {
            p.id_movimiento_bancario_id: p
            for p in PropuestaConciliacionBancaria.objects.select_for_update().filter(
                id_empresa=empresa,
                id_movimiento_bancario_id__in=[m.pk for m in movimientos_pendientes],
                activo=True,
            )
        }

        props_desactivar: list = []
        for mov in movimientos_pendientes:
            if any(ini <= mov.fecha_mov <= fin for ini, fin in periodos_cerrados):
                continue
            prop_act = props_por_mov.get(mov.pk)
            if prop_act is not None and prop_act.estado != "PENDIENTE":
                continue
            pago = _buscar_pago_matching(mov, cuenta_bancaria, tolerancia_dias)
            if pago:
                mov.estado = "CONCILIADO"
                mov.id_pago_conciliado = pago
                mov.save(update_fields=["estado", "id_pago_conciliado"])
                if prop_act is not None and prop_act.estado == "PENDIENTE":
                    props_desactivar.append(prop_act.pk)
                conciliados += 1
            else:
                sin_match += 1

        if props_desactivar:
            PropuestaConciliacionBancaria.objects.filter(pk__in=props_desactivar).update(activo=False)

    return {
        "conciliados": conciliados,
        "sin_match": sin_match,
        "total_procesados": conciliados + sin_match,
    }


def _buscar_pago_matching(mov, cuenta_bancaria, tolerancia_dias: int):
    """
    Busca un Pago que coincida con el MovimientoBancario.

    Debe llamarse dentro de una transacción: bloquea (``select_for_update``)
    el Pago elegido y re-verifica que siga sin conciliar antes de devolverlo
    (BUG-M5: evita que dos conciliaciones concurrentes usen el mismo Pago).
    """
    from datetime import timedelta

    from apps.finanzas.models import Pago

    from .models import MovimientoBancario, PropuestaConciliacionBancaria

    ventana_inicio = mov.fecha_mov - timedelta(days=tolerancia_dias)
    ventana_fin = mov.fecha_mov + timedelta(days=tolerancia_dias)

    tipo_op_esperado = "EGRESO" if mov.tipo == "DEBITO" else "INGRESO"
    monto_abs = abs(mov.monto)
    pagos_candidatos = Pago.objects.filter(
        id_cuenta_bancaria=cuenta_bancaria,
        monto=monto_abs,
        tipo_operacion=tipo_op_esperado,
        fecha_pago__date__gte=ventana_inicio,
        fecha_pago__date__lte=ventana_fin,
        movimientos_bancarios_conciliados__isnull=True,  # no conciliado antes
    )

    def _lock_y_verificar(pago):
        """Bloquea el Pago y confirma que nadie lo concilió ni comprometió en paralelo."""
        if pago is None:
            return None
        pago = Pago.objects.select_for_update().get(pk=pago.pk)
        if MovimientoBancario.objects.filter(id_pago_conciliado=pago, activo=True).exists():
            return None
        if PropuestaConciliacionBancaria.objects.filter(
            id_empresa_id=mov.id_empresa_id,
            id_pago_nativo=pago,
            activo=True,
            estado__in=["APROBADA", "CORREGIDA"],
        ).exists():
            return None
        return pago

    # Prioridad 1: referencia exacta (si existe en ambos)
    if mov.referencia:
        for candidato in pagos_candidatos.filter(referencia=mov.referencia):
            pago = _lock_y_verificar(candidato)
            if pago:
                return pago

    # Prioridad 2: monto + ventana de fecha (tomar el más cercano)
    for candidato in pagos_candidatos.order_by("fecha_pago"):
        pago = _lock_y_verificar(candidato)
        if pago:
            return pago
    return None


# ── iniciar / cerrar conciliación ─────────────────────────────────────────────


def iniciar_conciliacion(
    empresa,
    cuenta_bancaria,
    periodo_inicio: date,
    periodo_fin: date,
    saldo_banco: Decimal,
    saldo_libro: Decimal,
    usuario=None,
) -> "ConciliacionBancaria":
    """Crea una nueva sesión de conciliación bancaria."""
    from .models import ConciliacionBancaria

    diferencia = saldo_banco - saldo_libro

    pendientes = _contar_pendientes(empresa, cuenta_bancaria, periodo_inicio, periodo_fin)
    conciliados_cnt = _contar_conciliados(empresa, cuenta_bancaria, periodo_inicio, periodo_fin)

    return ConciliacionBancaria.objects.create(
        id_empresa=empresa,
        id_cuenta_bancaria=cuenta_bancaria,
        periodo_inicio=periodo_inicio,
        periodo_fin=periodo_fin,
        saldo_banco=saldo_banco,
        saldo_libro=saldo_libro,
        diferencia=diferencia,
        estado="ABIERTA",
        movimientos_pendientes=pendientes,
        movimientos_conciliados=conciliados_cnt,
        realizada_por=usuario,
    )


def cerrar_conciliacion(conciliacion, usuario=None) -> "ConciliacionBancaria":
    """Cierra la sesión de conciliación y recalcula contadores."""
    from django.utils import timezone

    empresa = conciliacion.id_empresa
    cuenta = conciliacion.id_cuenta_bancaria
    inicio = conciliacion.periodo_inicio
    fin = conciliacion.periodo_fin

    conciliacion.movimientos_pendientes = _contar_pendientes(empresa, cuenta, inicio, fin)
    conciliacion.movimientos_conciliados = _contar_conciliados(empresa, cuenta, inicio, fin)
    conciliacion.estado = "CERRADA"
    conciliacion.fecha_cierre = timezone.now()
    if usuario:
        conciliacion.realizada_por = usuario
    conciliacion.save(
        update_fields=[
            "movimientos_pendientes",
            "movimientos_conciliados",
            "estado",
            "fecha_cierre",
            "realizada_por",
        ]
    )
    return conciliacion


@transaction.atomic
def conciliar_movimientos(
    *,
    conciliacion: "ConciliacionBancaria",
    movimiento_bancario_ids: list[str],
    pago_ids: list[str] | None = None,
    movimiento_caja_banco_ids: list[str] | None = None,
    tolerancia: Decimal = Decimal("0.01"),
    observaciones: str = "",
    usuario=None,
):
    """Concilia movimientos bancarios con pagos/movimientos contables (1:1, 1:N o N:1)."""
    from apps.finanzas.models import MovimientoCajaBanco, Pago

    from .models import ConciliacionBancaria, DetalleConciliacionBancaria, MovimientoBancario

    conc_locked = ConciliacionBancaria.objects.select_for_update().get(pk=conciliacion.pk)
    if conc_locked.estado == "CERRADA":
        raise ConciliacionError("La conciliación está CERRADA y es inmutable.")

    empresa = conc_locked.id_empresa
    pago_ids = list(dict.fromkeys(str(p) for p in (pago_ids or [])))
    mcb_ids = list(dict.fromkeys(str(m) for m in (movimiento_caja_banco_ids or [])))
    mov_ids = list(dict.fromkeys(str(m) for m in movimiento_bancario_ids))

    if not mov_ids:
        raise ConciliacionError("Debe indicar al menos un movimiento bancario.")
    if not pago_ids and not mcb_ids:
        raise ConciliacionError("Debe indicar al menos un pago o movimiento de caja/banco para conciliar.")

    movs = list(
        MovimientoBancario.objects.select_for_update()
        .filter(
            pk__in=mov_ids,
            id_empresa=empresa,
            id_cuenta_bancaria=conc_locked.id_cuenta_bancaria,
            activo=True,
        )
        .order_by("pk")
    )
    if len(movs) != len(mov_ids):
        raise ConciliacionError("Alguno de los movimientos bancarios no existe o no pertenece a la cuenta/empresa.")
    for mov in movs:
        if mov.estado == "CONCILIADO":
            raise ConciliacionError(f"El movimiento bancario {mov.referencia or mov.pk} ya está conciliado.")

    pagos: list[Pago] = []
    if pago_ids:
        pagos = list(Pago.objects.select_for_update().filter(pk__in=pago_ids, id_empresa=empresa).order_by("pk"))
        if len(pagos) != len(pago_ids):
            raise ConciliacionError("Alguno de los pagos indicados no existe o no pertenece a la empresa.")

    mcbs: list[MovimientoCajaBanco] = []
    if mcb_ids:
        mcbs = list(
            MovimientoCajaBanco.objects.select_for_update().filter(pk__in=mcb_ids, id_empresa=empresa).order_by("pk")
        )
        if len(mcbs) != len(mcb_ids):
            raise ConciliacionError("Alguno de los movimientos de caja/banco no existe o no pertenece a la empresa.")

    def _monto_con_signo_mov(m) -> Decimal:
        val = abs(Decimal(str(m.monto)))
        return val if m.tipo == "CREDITO" else -val

    def _monto_con_signo_pago(p) -> Decimal:
        val = abs(Decimal(str(p.monto)))
        return val if p.tipo_operacion == "INGRESO" else -val

    def _monto_con_signo_mcb(c) -> Decimal:
        val = abs(Decimal(str(c.monto)))
        return val if c.tipo_movimiento in ("INGRESO", "TRANSFERENCIA_ENTRADA", "AJUSTE_POSITIVO") else -val

    total_extracto = sum((_monto_con_signo_mov(m) for m in movs), Decimal("0.00"))
    total_contable = sum((_monto_con_signo_pago(p) for p in pagos), Decimal("0.00")) + sum(
        (_monto_con_signo_mcb(c) for c in mcbs), Decimal("0.00")
    )
    # También permitir coincidencia por suma absoluta cuando se cruzan partidas del mismo signo neto
    diferencia = (total_extracto - total_contable).quantize(Decimal("0.01"))
    if abs(diferencia) > Decimal(str(tolerancia)):
        if abs(abs(total_extracto) - abs(total_contable)) <= Decimal(str(tolerancia)) and len(pagos) + len(mcbs) > 0:
            raise ConciliacionError(
                f"Los signos de extracto ({total_extracto}) y movimientos contables ({total_contable}) no coinciden."
            )
        raise ConciliacionError(
            f"La suma del extracto ({total_extracto}) no cuadra con la suma contable ({total_contable}); "
            f"diferencia={diferencia}, tolerancia={tolerancia}."
        )

    n_ext = len(movs)
    n_cnt = len(pagos) + len(mcbs)
    if n_ext > 1 and n_cnt == 1:
        tipo_rel = "MUCHOS_A_UNO"
    elif n_ext == 1 and n_cnt > 1:
        tipo_rel = "UNO_A_MUCHOS"
    else:
        tipo_rel = "UNO_A_UNO"

    detalle = DetalleConciliacionBancaria.objects.create(
        id_empresa=empresa,
        id_conciliacion=conc_locked,
        tipo_relacion=tipo_rel,
        monto_extracto=total_extracto.quantize(Decimal("0.01")),
        monto_contable=total_contable.quantize(Decimal("0.01")),
        diferencia=diferencia,
        observaciones=(observaciones or "")[:1000],
        realizado_por=usuario if (usuario is not None and getattr(usuario, "is_authenticated", False)) else None,
    )
    detalle.movimientos_bancarios.set(movs)
    if pagos:
        detalle.pagos.set(pagos)
    if mcbs:
        detalle.movimientos_caja_banco.set(mcbs)

    pago_unico = pagos[0] if len(pagos) == 1 and not mcbs and n_ext == 1 else None
    for mov in movs:
        mov.estado = "CONCILIADO"
        if pago_unico is not None:
            mov.id_pago_conciliado = pago_unico
            mov.save(update_fields=["estado", "id_pago_conciliado"])
        else:
            mov.save(update_fields=["estado"])

    conc_locked.movimientos_pendientes = _contar_pendientes(
        empresa, conc_locked.id_cuenta_bancaria, conc_locked.periodo_inicio, conc_locked.periodo_fin
    )
    conc_locked.movimientos_conciliados = _contar_conciliados(
        empresa, conc_locked.id_cuenta_bancaria, conc_locked.periodo_inicio, conc_locked.periodo_fin
    )
    conc_locked.save(update_fields=["movimientos_pendientes", "movimientos_conciliados"])
    return detalle


def _contar_pendientes(empresa, cuenta, inicio, fin) -> int:
    from .models import MovimientoBancario

    return MovimientoBancario.objects.filter(
        id_empresa=empresa,
        id_cuenta_bancaria=cuenta,
        fecha_mov__gte=inicio,
        fecha_mov__lte=fin,
        estado="PENDIENTE",
        activo=True,
    ).count()


def _contar_conciliados(empresa, cuenta, inicio, fin) -> int:
    from .models import MovimientoBancario

    return MovimientoBancario.objects.filter(
        id_empresa=empresa,
        id_cuenta_bancaria=cuenta,
        fecha_mov__gte=inicio,
        fecha_mov__lte=fin,
        estado="CONCILIADO",
        activo=True,
    ).count()
