"""Motor de Nómina Dual Venezolana VE, Vacaciones Individuales y Liquidación LOTTT (Plan 11 Ola 2E).

Une en una sola arquitectura atómica en Decimal puro:
1. Capa Formal LOTTT (``ambito="FISCAL"``, Bs) + Capa Gerencial (``ambito="GERENCIAL"``, USD/USDT),
   consumiendo asistencia real (tardanzas, ausencias injustificadas, horas extra diurnas/nocturnas/feriado),
   evaluador AST seguro de conceptos y amortización de préstamos vía ``CuotaPrestamoNomina``.
2. Vacaciones Individuales LOTTT (Art. 190/192) sobre Salario Normal con ledger en ``Empleado``.
3. Liquidación Individual LOTTT (Art. 142, 144, 196, 92) con fracción por aniversario real,
   descuento automático de anticipos Art. 144 y préstamos, egreso de empleado y asiento contable.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from django.db import transaction
from django.utils import timezone

from .calculo_lottt import (
    ParametrosLOTTT,
    ResultadoNomina,
    calcular_salario_normal_e_integral,
)
from .formula_ast import FormulaInvalidaError
from .services import (
    NominaProcesoError,
    _conceptos_de_empresa,
    _conceptos_formula_activos,
    _salario_mensual,
    config_nomina_de_empresa,
    contabilizar_proceso_nomina_compuesto,
    evaluar_conceptos_formula_empleado,
)

_CERO = Decimal("0.00")
_DOS_DEC = Decimal("0.01")
_CUATRO_DEC = Decimal("0.0001")
_CIEN = Decimal("100")
_DENOMINACIONES_USD: tuple[int, ...] = (100, 50, 20, 10, 5, 1)


class NominaDualError(Exception):
    """Error de dominio en operaciones de Nómina Dual VE, Vacaciones o Liquidación (→ 400 en la API)."""


@dataclass
class _AcumuladorProceso:
    emp: int = 0
    dev: Decimal = _CERO
    ded: Decimal = _CERO
    neto: Decimal = _CERO


def _q2(val: Any) -> Decimal:
    return Decimal(str(val)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)


def _q4(val: Any) -> Decimal:
    return Decimal(str(val)).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)


def _factor_periodo(tipo_periodo: str, dias_trabajados: int) -> Decimal:
    if tipo_periodo == "QUINCENAL":
        base = Decimal(dias_trabajados) / Decimal("15")
        return (base / Decimal("2")).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    return (Decimal(dias_trabajados) / Decimal("30")).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def _dias_nominales_periodo(tipo_periodo: str) -> int:
    if tipo_periodo == "QUINCENAL":
        return 15
    if tipo_periodo == "SEMANAL":
        return 7
    return 30


def _asegurar_conceptos_duales(empresa) -> dict[str, Any]:
    from .models import ConceptoNomina

    conceptos = _conceptos_de_empresa(empresa)
    extras = {
        "BONO_GERENCIAL": ("Diferencial Paquete Objetivo Gerencial", "DEVENGADO", "BONO"),
        "BONO_FIJO_GER": ("Bono Fijo Gerencial", "DEVENGADO", "BONO"),
        "PRESTAMO_DED": ("Descuento Cuota Préstamo/Adelanto", "DEDUCCION", "OTROS"),
        "AP_LOPCYMAT": ("Aporte Patronal LOPCYMAT (0.75%)", "APORTE_PATRONAL", "OTROS"),
    }
    for codigo, (nombre, tipo, categoria) in extras.items():
        obj, _ = ConceptoNomina.objects.get_or_create(
            id_empresa=empresa,
            codigo_concepto=codigo,
            defaults={"nombre_concepto": nombre, "tipo_concepto": tipo, "categoria": categoria},
        )
        conceptos[codigo] = obj
    return conceptos


def calcular_arqueo_efectivo_usd(montos_por_empleado: list[dict[str, Any]]) -> dict[str, Any]:
    """Calcula el desglose óptimo de billetes USD ($100/$50/$20/$10/$5/$1 + centavos) por persona y bóveda."""
    totales_boveda: dict[str, int] = {str(d): 0 for d in _DENOMINACIONES_USD}
    total_efectivo = _CERO
    total_centavos = _CERO
    detalle: list[dict[str, Any]] = []

    for row in montos_por_empleado:
        monto_d = _q2(row.get("monto") or _CERO)
        if monto_d < 0:
            raise NominaDualError("El monto de arqueo no puede ser negativo.")
        entero = int(monto_d)
        centavos = (monto_d - Decimal(entero)).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
        restante = entero
        billetes: dict[str, int] = {}
        for denom in _DENOMINACIONES_USD:
            qty, restante = divmod(restante, denom)
            billetes[str(denom)] = qty
            totales_boveda[str(denom)] += qty
        total_efectivo += monto_d
        total_centavos += centavos
        detalle.append(
            {
                "empleado_id": str(row.get("empleado_id", "")),
                "empleado_nombre": str(row.get("empleado_nombre", "")),
                "monto": str(monto_d),
                "billetes": billetes,
                "centavos_residuales": str(centavos),
            }
        )

    return {
        "total_efectivo_usd": str(_q2(total_efectivo)),
        "total_centavos_residuales_usd": str(_q2(total_centavos)),
        "boveda_billetes": totales_boveda,
        "empleados": detalle,
    }


def extraer_novedades_asistencia(empresa, periodo) -> dict[str, dict[str, Any]]:
    """Agrega novedades reales de ``ResumenAsistenciaDiario`` para el período (sin contar ausencias justificadas)."""
    from apps.control_asistencia.models import ResumenAsistenciaDiario

    resumenes = ResumenAsistenciaDiario.objects.filter(
        id_empleado__empresa=empresa,
        fecha__gte=periodo.fecha_inicio,
        fecha__lte=periodo.fecha_fin,
    ).select_related("id_empleado")

    por_emp: dict[str, dict[str, Any]] = {}
    for res in resumenes:
        if res.id_empleado_id is None:
            continue
        eid = str(res.id_empleado_id)
        item = por_emp.setdefault(
            eid,
            {
                "ausencias": 0,
                "ausencias_justificadas": 0,
                "horas_extra_diurnas": Decimal("0"),
                "horas_extra_nocturnas": Decimal("0"),
                "horas_extras_feriado": Decimal("0"),
                "horas_nocturnas": Decimal("0"),
                "minutos_tardanza": 0,
            },
        )
        if res.es_ausencia:
            if res.ausencia_justificada:
                item["ausencias_justificadas"] += 1
            else:
                item["ausencias"] += 1
        item["horas_extra_diurnas"] += Decimal(str(res.horas_extras_normal or 0))
        item["horas_extra_nocturnas"] += Decimal(str(res.horas_extras_nocturnas or 0))
        item["horas_extras_feriado"] += Decimal(str(res.horas_extras_feriado or 0))
        item["horas_nocturnas"] += Decimal(str(res.horas_nocturnas or 0))
        item["minutos_tardanza"] += int(res.minutos_tardanza or 0)
    return por_emp


def _resolver_tasa_bcv_periodo(empresa, fecha_ref: date, tasa_override: Decimal | None) -> Decimal:
    if tasa_override is not None:
        tasa = Decimal(str(tasa_override))
        if tasa <= 0:
            raise NominaDualError("'tasa_bcv' debe ser mayor a cero.")
        return tasa

    from apps.finanzas.services_trimonetario import TasaCambioError, obtener_tasa_por_tipo
    from apps.localizacion.registry import normalizar_codigo_pais

    moneda_base = getattr(empresa, "id_moneda_base", None)
    moneda_pais = getattr(empresa, "id_moneda_pais", None)
    if moneda_base is not None and moneda_pais is not None and moneda_base.pk != moneda_pais.pk:
        try:
            obj = obtener_tasa_por_tipo(
                moneda_base, moneda_pais, empresa=empresa, solo_oficial_fiscal=True, fecha=fecha_ref
            )
            if obj is not None and Decimal(str(obj.valor_tasa)) > 0:
                return Decimal(str(obj.valor_tasa))
        except TasaCambioError:
            pass
    else:
        pais_norm = normalizar_codigo_pais(getattr(empresa, "pais_codigo_iso", None)) or "VE"
        if pais_norm != "VE":
            return Decimal("1")
    raise NominaDualError("Debe suministrar 'tasa_bcv' o configurar una tasa BCV oficial vigente.")


def _resultado_nomina_desde_dict(datos: dict[str, Any]) -> ResultadoNomina:
    """Construye ``ResultadoNomina`` desde el dict retornado por ``CalculadoraNomina``."""
    campos = {k: datos[k] for k in ResultadoNomina.__dataclass_fields__ if k in datos}
    return ResultadoNomina(**campos)


def calcular_paquete_dual_empleado(
    *,
    ficha,
    empleado,
    periodo,
    tasa_bcv: Decimal,
    empresa=None,
    parametros: ParametrosLOTTT | None = None,
    dias_trabajados: int | None = None,
    horas_extra_diurnas: Decimal = _CERO,
    horas_extra_nocturnas: Decimal = _CERO,
    horas_nocturnas: Decimal = _CERO,
    horas_extras_feriado: Decimal = _CERO,
    minutos_tardanza: int = 0,
    descuento_prestamo_fiscal_ves: Decimal = _CERO,
    descuento_prestamo_gerencial_usd: Decimal = _CERO,
    alicuota_lopcymat: Decimal | None = None,
) -> dict[str, Any]:
    """Calcula en Decimal puro ambas capas (Formal y Gerencial) enrutando tasas por ``get_localizacion``."""
    if tasa_bcv <= 0:
        raise NominaDualError("'tasa_bcv' debe ser mayor a cero.")

    from apps.localizacion.services import get_localizacion  # noqa: PLC0415

    empresa_ref = empresa or getattr(periodo, "id_empresa", None) or getattr(ficha, "id_empresa", None)
    calc_port = get_localizacion(empresa_ref, default_pais="VE")["CalculadoraNomina"]
    perfil = calc_port.perfil_reglas()
    params = parametros or ParametrosLOTTT.desde_perfil(perfil)
    alicuota_riesgo = perfil.alicuota_riesgo_laboral if alicuota_lopcymat is None else Decimal(str(alicuota_lopcymat))

    dias_nom = _dias_nominales_periodo(periodo.tipo_periodo)
    dias_ef = dias_trabajados if dias_trabajados is not None else dias_nom
    if dias_ef < 0:
        raise NominaDualError("'dias_trabajados' no puede ser negativo.")

    antiguedad = max(((periodo.fecha_fin or periodo.fecha_pago) - empleado.fecha_ingreso).days // 365, 0)
    res_dict = calc_port.calcular(
        empleado=empleado,
        periodo=periodo,
        empresa=empresa_ref,
        contexto={
            "salario_mensual": Decimal(str(ficha.salario_base_formal_ves)),
            "antiguedad_anios": antiguedad,
            "cestaticket_mensual": Decimal(str(ficha.cestaticket_mensual_ves)) if perfil.es_lottt else Decimal("0"),
            "parametros": params,
            "datos": {
                "dias_trabajados": dias_ef,
                "horas_extra_diurnas": Decimal(str(horas_extra_diurnas)),
                "horas_extra_nocturnas": Decimal(str(horas_extra_nocturnas)),
                "horas_nocturnas": Decimal(str(horas_nocturnas)),
                "horas_extras_feriado": Decimal(str(horas_extras_feriado)),
                "minutos_tardanza": int(minutos_tardanza),
                "otras_deducciones": Decimal("0"),
            },
        },
    )
    res_lottt = _resultado_nomina_desde_dict(res_dict)

    # AR-I explícito del empleado tiene precedencia sobre estimación simplificada por tramos
    pct_ari = Decimal(str(getattr(ficha, "porcentaje_ari", _CERO) or _CERO))
    islr_ves = res_lottt.islr
    if pct_ari > 0:
        islr_ves = _q2(res_lottt.total_devengado_salarial * pct_ari / _CIEN)

    deducciones_formal_ves = _q2(
        res_lottt.sso
        + res_lottt.faov
        + res_lottt.rpe
        + islr_ves
        + res_lottt.descuento_tardanzas
        + Decimal(str(descuento_prestamo_fiscal_ves))
    )
    neto_formal_ves = max(_CERO, _q2(res_lottt.total_asignaciones - deducciones_formal_ves))
    aporte_lopcymat_ves = _q2(res_lottt.total_devengado_salarial * alicuota_riesgo)

    factor_periodo = _factor_periodo(periodo.tipo_periodo, dias_ef)
    paquete_obj_periodo_usd = _q2(Decimal(str(ficha.paquete_objetivo_mensual)) * factor_periodo)
    bono_fijo_periodo_usd = _q2(Decimal(str(ficha.bono_fijo_gerencial)) * factor_periodo)

    # Equivalente formal sin restar préstamo fiscal para comparar remuneración neta pactada
    neto_formal_sin_prestamo_ves = max(
        _CERO,
        _q2(
            res_lottt.total_asignaciones
            - (res_lottt.sso + res_lottt.faov + res_lottt.rpe + islr_ves + res_lottt.descuento_tardanzas)
        ),
    )
    equivalente_formal_usd = _q2(neto_formal_sin_prestamo_ves / Decimal(str(tasa_bcv)))
    diferencial_bono_usd = max(_CERO, _q2(paquete_obj_periodo_usd - equivalente_formal_usd))

    total_devengado_gerencial_usd = _q2(diferencial_bono_usd + bono_fijo_periodo_usd)
    deduccion_gerencial_usd = _q2(descuento_prestamo_gerencial_usd)
    neto_gerencial_usd = max(_CERO, _q2(total_devengado_gerencial_usd - deduccion_gerencial_usd))

    return {
        "dias_trabajados": dias_ef,
        "tasa_bcv": Decimal(str(tasa_bcv)),
        "formal": {
            "lottt": res_lottt,
            "islr_ves": islr_ves,
            "descuento_tardanzas_ves": res_lottt.descuento_tardanzas,
            "descuento_prestamo_ves": _q2(descuento_prestamo_fiscal_ves),
            "total_deducciones_ves": deducciones_formal_ves,
            "neto_pagar_ves": neto_formal_ves,
            "equivalente_usd": equivalente_formal_usd,
            "aporte_lopcymat_ves": aporte_lopcymat_ves,
        },
        "gerencial": {
            "paquete_objetivo_periodo_usd": paquete_obj_periodo_usd,
            "diferencial_bono_usd": diferencial_bono_usd,
            "bono_fijo_usd": bono_fijo_periodo_usd,
            "total_devengado_usd": total_devengado_gerencial_usd,
            "descuento_prestamo_usd": deduccion_gerencial_usd,
            "neto_pagar_usd": neto_gerencial_usd,
        },
    }


def _crear_nomina_y_detalles(
    *,
    proceso,
    empleado,
    sueldo_base: Decimal,
    total_devengado: Decimal,
    total_deducciones: Decimal,
    total_neto: Decimal,
    dias_trabajados: int,
    horas_extras: Decimal,
    ahora: datetime,
    lineas: list[tuple[Any, Decimal]],
):
    from .models import DetalleNomina, Nomina

    nomina = Nomina.objects.create(
        id_proceso_nomina=proceso,
        id_empleado=empleado,
        sueldo_base=_q4(sueldo_base),
        total_devengado=_q4(total_devengado),
        total_deducciones=_q4(total_deducciones),
        total_neto=_q4(total_neto),
        dias_trabajados=dias_trabajados,
        horas_extras=_q2(horas_extras),
        estado="CALCULADA",
        fecha_calculo=ahora,
    )
    detalles = [
        DetalleNomina(
            id_nomina=nomina,
            id_concepto_nomina=concepto,
            cantidad=Decimal("1.0000"),
            valor_unitario=_q4(monto),
            valor_total=_q4(monto),
        )
        for concepto, monto in lineas
        if monto > 0
    ]
    if detalles:
        DetalleNomina.objects.bulk_create(detalles)
    return nomina


def _parse_override_int(raw: Any, campo: str, *, maximo: int = 366) -> int:
    if raw is None or isinstance(raw, bool):
        raise NominaDualError(f"El campo '{campo}' debe ser un entero válido.")
    try:
        val = int(raw)
        if isinstance(raw, float) and raw != float(val):
            raise ValueError("fractional")
    except (TypeError, ValueError) as exc:
        raise NominaDualError(f"El campo '{campo}' debe ser un entero válido.") from exc
    if val < 0 or val > maximo:
        raise NominaDualError(f"El campo '{campo}' debe estar entre 0 y {maximo}.")
    return val


def _parse_override_dec(raw: Any, campo: str, *, maximo: Decimal = Decimal("744")) -> Decimal:
    if raw is None or isinstance(raw, bool):
        raise NominaDualError(f"El campo '{campo}' debe ser numérico válido.")
    try:
        val = Decimal(str(raw))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise NominaDualError(f"El campo '{campo}' debe ser numérico válido.") from exc
    if not val.is_finite() or val < 0 or val > maximo:
        raise NominaDualError(f"El campo '{campo}' debe ser finito entre 0 y {maximo}.")
    return val


def _monto_en_moneda_ambito(
    monto_orig: Decimal,
    moneda_orig: Any,
    *,
    empresa: Any,
    ambito: str,
    tasa_bcv: Decimal,
) -> Decimal:
    """Convierte explícitamente el monto de un préstamo al ámbito (VES para FISCAL, USD para GERENCIAL)."""
    if moneda_orig is None:
        return monto_orig
    cod = str(getattr(moneda_orig, "codigo_iso", "") or "").strip().upper()
    moneda_pais = getattr(empresa, "id_moneda_pais", None)
    cod_pais = str(getattr(moneda_pais, "codigo_iso", "") or "VES").strip().upper()
    es_ves = cod in {"VES", "BS", "VEF", "VEB"} or (moneda_pais is not None and moneda_orig.pk == moneda_pais.pk)

    if ambito == "FISCAL":
        if es_ves or cod == cod_pais:
            return monto_orig
        return _q4(monto_orig * tasa_bcv)
    # GERENCIAL (USD/divisa base)
    if es_ves:
        return _q4(monto_orig / tasa_bcv)
    return monto_orig


def _planificar_cuotas_prestamos(
    empresa,
    empleado,
    *,
    ambito: str,
    tasa_bcv: Decimal,
) -> tuple[Decimal, list[tuple[Any, int, Decimal, Decimal]]]:
    """Bloquea préstamos activos (excluye anticipos Art. 144) y prepara las cuotas sin doble cobro."""
    from .models import CuotaPrestamoNomina, PrestamoEmpleado

    prestamos = list(
        PrestamoEmpleado.objects.select_for_update(of=("self",))
        .filter(
            id_empresa=empresa,
            id_empleado=empleado,
            tipo_credito="PRESTAMO",
            ambito_descuento=ambito,
            estado="ACTIVO",
            activo=True,
        )
        .select_related("moneda")
        .order_by("fecha_otorgamiento", "pk")
    )
    total_ambito = _CERO
    plan: list[tuple[Any, int, Decimal, Decimal]] = []
    for pres in prestamos:
        cuota_orig = min(Decimal(str(pres.monto_cuota)), Decimal(str(pres.saldo_pendiente)))
        if cuota_orig <= 0:
            continue
        siguiente_num = int(pres.cuotas_pagadas) + 1
        if CuotaPrestamoNomina.objects.filter(
            id_prestamo=pres, numero_cuota=siguiente_num, estado="DESCONTADA"
        ).exists():
            continue
        cuota_ambito = _monto_en_moneda_ambito(
            cuota_orig, pres.moneda, empresa=empresa, ambito=ambito, tasa_bcv=tasa_bcv
        )
        plan.append((pres, siguiente_num, _q4(cuota_orig), _q2(cuota_ambito)))
        total_ambito += _q2(cuota_ambito)
    return _q2(total_ambito), plan


def _aplicar_cuotas_prestamos(
    *,
    empresa,
    proceso,
    nomina,
    ambito: str,
    fecha_descuento: date,
    plan: list[tuple[Any, int, Decimal, Decimal]],
) -> None:
    from .models import CuotaPrestamoNomina

    for pres, num_cuota, cuota_orig, _cuota_ambito in plan:
        pres.saldo_pendiente = _q4(Decimal(str(pres.saldo_pendiente)) - cuota_orig)
        pres.cuotas_pagadas = num_cuota
        if pres.saldo_pendiente <= 0:
            pres.saldo_pendiente = Decimal("0.0000")
            pres.estado = "PAGADO"
        pres.save(update_fields=["saldo_pendiente", "cuotas_pagadas", "estado", "fecha_actualizacion"])
        CuotaPrestamoNomina.objects.create(
            id_empresa=empresa,
            id_prestamo=pres,
            id_proceso_nomina=proceso,
            id_nomina=nomina,
            numero_cuota=num_cuota,
            ambito=ambito,
            moneda=pres.moneda,
            monto_cuota=cuota_orig,
            estado="DESCONTADA",
            fecha_descuento=fecha_descuento,
        )


@transaction.atomic
def procesar_nomina_dual(
    empresa,
    periodo,
    *,
    tasa_bcv: Decimal | None = None,
    incluir_asistencia: bool = True,
    amortizar_prestamos: bool = True,
    generar_dispersion: bool = True,
    datos_empleados: dict[str, Any] | None = None,
    usuario=None,
) -> dict[str, Any]:
    """Ejecuta en una sola transacción atómica ambos procesos (``FISCAL`` y ``GERENCIAL``), préstamos y dispersión."""
    from apps.core.uuid import uuid7
    from apps.rrhh.models import Empleado

    from .models import DispersionPagoNomina, FichaSalarialDual, ProcesoNomina

    if getattr(periodo, "id_empresa_id", None) != empresa.pk:
        raise NominaDualError("El período de nómina no pertenece a la empresa activa.")
    if periodo.estado in ("CERRADO", "PAGADO"):
        raise NominaDualError(f"El período está en estado {periodo.estado}; no puede procesarse nuevamente.")

    tasa = _resolver_tasa_bcv_periodo(empresa, periodo.fecha_fin or timezone.localdate(), tasa_bcv)
    empleados = list(Empleado.objects.filter(empresa=empresa, activo=True).order_by("apellido", "nombre"))
    if not empleados:
        raise NominaDualError("La empresa no tiene empleados activos para procesar.")

    fichas_map = {
        str(f.id_empleado_id): f
        for f in FichaSalarialDual.objects.filter(id_empresa=empresa, activo=True).select_related("moneda_paquete")
    }
    if not fichas_map:
        raise NominaDualError("No hay fichas salariales duales configuradas en la empresa.")

    config = config_nomina_de_empresa(empresa)
    conceptos = _asegurar_conceptos_duales(empresa)
    conceptos_formula = _conceptos_formula_activos(empresa)
    novedades = extraer_novedades_asistencia(empresa, periodo) if incluir_asistencia else {}
    ahora = timezone.now()
    fecha_desc = periodo.fecha_pago or periodo.fecha_fin or ahora.date()
    sufijo = f"{ahora:%Y%m%d%H%M%S}-{uuid7().hex[-6:]}"
    moneda_pais = getattr(empresa, "id_moneda_pais", None) or getattr(empresa, "id_moneda_base", None)
    moneda_base = getattr(empresa, "id_moneda_base", None) or moneda_pais

    proc_fiscal = ProcesoNomina.objects.create(
        id_empresa=empresa,
        id_periodo_nomina=periodo,
        numero_proceso=f"NF-{sufijo}",
        fecha_proceso=ahora,
        estado="COMPLETADO",
        ambito="FISCAL",
        tasa_cambio_aplicada=tasa,
    )
    proc_gerencial = ProcesoNomina.objects.create(
        id_empresa=empresa,
        id_periodo_nomina=periodo,
        numero_proceso=f"NG-{sufijo}",
        fecha_proceso=ahora,
        estado="COMPLETADO",
        ambito="GERENCIAL",
        tasa_cambio_aplicada=tasa,
    )

    tot_f = _AcumuladorProceso()
    tot_g = _AcumuladorProceso()
    dispersiones: list[DispersionPagoNomina] = []

    for emp in empleados:
        ficha = fichas_map.get(str(emp.pk))
        if ficha is None:
            continue
        nov = novedades.get(str(emp.pk), {})
        ovr = (datos_empleados or {}).get(str(emp.pk)) or {}
        if not isinstance(ovr, dict):
            raise NominaDualError("Los datos variables del empleado deben ser un objeto.")
        dias_nom = _dias_nominales_periodo(periodo.tipo_periodo)
        dias_def = max(0, dias_nom - int(nov.get("ausencias", 0)))
        dias_ef = _parse_override_int(ovr.get("dias_trabajados", dias_def), "dias_trabajados", maximo=366)
        hed = _parse_override_dec(
            ovr.get("horas_extra_diurnas", nov.get("horas_extra_diurnas", 0)), "horas_extra_diurnas"
        )
        hen = _parse_override_dec(
            ovr.get("horas_extra_nocturnas", nov.get("horas_extra_nocturnas", 0)), "horas_extra_nocturnas"
        )
        hn = _parse_override_dec(ovr.get("horas_nocturnas", nov.get("horas_nocturnas", 0)), "horas_nocturnas")
        hef = _parse_override_dec(
            ovr.get("horas_extras_feriado", nov.get("horas_extras_feriado", 0)), "horas_extras_feriado"
        )
        min_tard = _parse_override_int(
            ovr.get("minutos_tardanza", nov.get("minutos_tardanza", 0)), "minutos_tardanza", maximo=44_640
        )

        if amortizar_prestamos:
            desc_f, plan_f = _planificar_cuotas_prestamos(empresa, emp, ambito="FISCAL", tasa_bcv=tasa)
            desc_g, plan_g = _planificar_cuotas_prestamos(empresa, emp, ambito="GERENCIAL", tasa_bcv=tasa)
        else:
            desc_f, plan_f = _CERO, []
            desc_g, plan_g = _CERO, []

        calc = calcular_paquete_dual_empleado(
            ficha=ficha,
            empleado=emp,
            periodo=periodo,
            tasa_bcv=tasa,
            empresa=empresa,
            parametros=config.parametros,
            dias_trabajados=dias_ef,
            horas_extra_diurnas=hed,
            horas_extra_nocturnas=hen,
            horas_nocturnas=hn,
            horas_extras_feriado=hef,
            minutos_tardanza=min_tard,
            descuento_prestamo_fiscal_ves=desc_f,
            descuento_prestamo_gerencial_usd=desc_g,
        )

        # ── 1. Persistir Nomina + Detalles FISCAL (Bs) ──
        cf = calc["formal"]
        res_l = cf["lottt"]
        lineas_f: list[tuple[Any, Decimal]] = [
            (conceptos["SUELDO"], res_l.salario_periodo),
            (conceptos["HED"], res_l.monto_horas_extra_diurnas),
            (conceptos["HEN"], res_l.monto_horas_extra_nocturnas),
            (conceptos["BONO_NOCT"], res_l.monto_bono_nocturno),
            (conceptos["HEF"], res_l.monto_horas_feriado),
            (conceptos["CESTATICKET"], res_l.cestaticket),
            (conceptos["SSO"], res_l.sso),
            (conceptos["FAOV"], res_l.faov),
            (conceptos["RPE"], res_l.rpe),
            (conceptos["ISLR"], cf["islr_ves"]),
            (conceptos["TARDANZA"], cf["descuento_tardanzas_ves"]),
            (conceptos["PRESTAMO_DED"], cf["descuento_prestamo_ves"]),
            (conceptos["AP_SSO"], res_l.aporte_patronal_sso),
            (conceptos["AP_FAOV"], res_l.aporte_patronal_faov),
            (conceptos["AP_INCES"], res_l.aporte_patronal_inces),
            (conceptos["AP_RPE"], res_l.aporte_patronal_rpe),
            (conceptos["AP_LOPCYMAT"], cf["aporte_lopcymat_ves"]),
        ]
        dev_f_emp = res_l.total_asignaciones
        ded_f_emp = cf["total_deducciones_ves"]
        neto_f_emp = cf["neto_pagar_ves"]

        if conceptos_formula:
            ant_emp = max(((periodo.fecha_fin or periodo.fecha_pago) - emp.fecha_ingreso).days // 365, 0)
            desglose_f = calcular_salario_normal_e_integral(
                ficha.salario_base_formal_ves, antiguedad_anios=ant_emp, params=config.parametros
            )
            vars_f = {
                "salario_base": Decimal(str(ficha.salario_base_formal_ves)),
                "salario_normal": desglose_f.salario_normal_mensual,
                "salario_integral": desglose_f.salario_integral_mensual,
                "salario_diario": desglose_f.salario_normal_diario,
                "valor_hora": (
                    Decimal(str(ficha.salario_base_formal_ves)) / config.parametros.horas_jornada_mensual
                ).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP),
                "dias_trabajados": Decimal(dias_ef),
                "horas_trabajadas": Decimal(dias_ef) * Decimal("8"),
                "horas_extra_diurnas": hed,
                "horas_extra_nocturnas": hen,
                "horas_nocturnas": hn,
                "horas_feriado": hef,
                "minutos_tardanza": Decimal(min_tard),
                "ausencias": Decimal(nov.get("ausencias", 0)),
                "antiguedad_anios": Decimal(ant_emp),
                "cestaticket": Decimal(str(ficha.cestaticket_mensual_ves)),
                "total_devengado": dev_f_emp,
                "tasa_bcv": tasa,
            }
            try:
                extra_f, dev_fx, ded_fx = evaluar_conceptos_formula_empleado(
                    conceptos_formula=conceptos_formula, variables=vars_f
                )
            except (NominaProcesoError, FormulaInvalidaError, InvalidOperation, ArithmeticError) as exc:
                raise NominaDualError("Error al evaluar fórmula de nómina dual.") from exc
            lineas_f.extend(extra_f)
            dev_f_emp = _q2(dev_f_emp + dev_fx)
            ded_f_emp = _q2(ded_f_emp + ded_fx)
            neto_f_emp = max(_CERO, _q2(dev_f_emp - ded_f_emp))

        nom_f = _crear_nomina_y_detalles(
            proceso=proc_fiscal,
            empleado=emp,
            sueldo_base=ficha.salario_base_formal_ves,
            total_devengado=dev_f_emp,
            total_deducciones=ded_f_emp,
            total_neto=neto_f_emp,
            dias_trabajados=dias_ef,
            horas_extras=hed + hen + hef,
            ahora=ahora,
            lineas=lineas_f,
        )
        if plan_f:
            _aplicar_cuotas_prestamos(
                empresa=empresa,
                proceso=proc_fiscal,
                nomina=nom_f,
                ambito="FISCAL",
                fecha_descuento=fecha_desc,
                plan=plan_f,
            )

        tot_f.emp += 1
        tot_f.dev += dev_f_emp
        tot_f.ded += ded_f_emp
        tot_f.neto += neto_f_emp

        if generar_dispersion and neto_f_emp > 0:
            cta_ref = str(emp.numero_cuenta or ficha.cuenta_bancaria_formal or "").strip()
            dispersiones.append(
                DispersionPagoNomina(
                    id_empresa=empresa,
                    id_proceso_nomina=proc_fiscal,
                    id_nomina=nom_f,
                    id_empleado=emp,
                    ambito="FISCAL",
                    canal_pago="TRANSFERENCIA_BS",
                    moneda=moneda_pais,
                    monto=_q4(neto_f_emp),
                    referencia_destino=cta_ref,
                )
            )

        # ── 2. Persistir Nomina + Detalles GERENCIAL (USD/USDT) ──
        cg = calc["gerencial"]
        nom_g = _crear_nomina_y_detalles(
            proceso=proc_gerencial,
            empleado=emp,
            sueldo_base=cg["paquete_objetivo_periodo_usd"],
            total_devengado=cg["total_devengado_usd"],
            total_deducciones=cg["descuento_prestamo_usd"],
            total_neto=cg["neto_pagar_usd"],
            dias_trabajados=dias_ef,
            horas_extras=Decimal("0.00"),
            ahora=ahora,
            lineas=[
                (conceptos["BONO_GERENCIAL"], cg["diferencial_bono_usd"]),
                (conceptos["BONO_FIJO_GER"], cg["bono_fijo_usd"]),
                (conceptos["PRESTAMO_DED"], cg["descuento_prestamo_usd"]),
            ],
        )
        if plan_g:
            _aplicar_cuotas_prestamos(
                empresa=empresa,
                proceso=proc_gerencial,
                nomina=nom_g,
                ambito="GERENCIAL",
                fecha_descuento=fecha_desc,
                plan=plan_g,
            )

        tot_g.emp += 1
        tot_g.dev += cg["total_devengado_usd"]
        tot_g.ded += cg["descuento_prestamo_usd"]
        tot_g.neto += cg["neto_pagar_usd"]

        if generar_dispersion and cg["neto_pagar_usd"] > 0:
            desglose = {}
            if ficha.canal_pago_gerencial == "EFECTIVO_USD":
                desglose = calcular_arqueo_efectivo_usd(
                    [
                        {
                            "empleado_id": emp.pk,
                            "empleado_nombre": f"{emp.nombre} {emp.apellido}",
                            "monto": cg["neto_pagar_usd"],
                        }
                    ]
                )["empleados"][0]
            dispersiones.append(
                DispersionPagoNomina(
                    id_empresa=empresa,
                    id_proceso_nomina=proc_gerencial,
                    id_nomina=nom_g,
                    id_empleado=emp,
                    ambito="GERENCIAL",
                    canal_pago=ficha.canal_pago_gerencial,
                    moneda=ficha.moneda_paquete or moneda_base,
                    monto=_q4(cg["neto_pagar_usd"]),
                    desglose_denominaciones=desglose,
                    referencia_destino=ficha.referencia_pago_gerencial,
                )
            )

    if tot_f.emp == 0:
        raise NominaDualError("Ningún empleado activo posee ficha salarial dual activa.")

    for proc, tot in ((proc_fiscal, tot_f), (proc_gerencial, tot_g)):
        proc.total_empleados = tot.emp
        proc.total_devengado = _q4(tot.dev)
        proc.total_deducciones = _q4(tot.ded)
        proc.total_neto = _q4(tot.neto)
        proc.save(update_fields=["total_empleados", "total_devengado", "total_deducciones", "total_neto"])

    if dispersiones:
        DispersionPagoNomina.objects.bulk_create(dispersiones)

    asiento_f, _ = contabilizar_proceso_nomina_compuesto(
        proc_fiscal, usuario=usuario, aprobar=True, tasa_bcv_override=tasa
    )
    asiento_g, _ = contabilizar_proceso_nomina_compuesto(
        proc_gerencial, usuario=usuario, aprobar=True, tasa_bcv_override=tasa
    )

    return {
        "tasa_bcv_aplicada": str(tasa),
        "proceso_fiscal": proc_fiscal,
        "proceso_gerencial": proc_gerencial,
        "asiento_fiscal_id": str(asiento_f.pk) if asiento_f else None,
        "asiento_gerencial_id": str(asiento_g.pk) if asiento_g else None,
        "total_dispersiones": len(dispersiones),
    }


# ── Vacaciones Individuales LOTTT (Art. 190 / 192) ───────────────────────────


def calcular_dias_vacaciones_correspondientes(
    fecha_ingreso: date,
    fecha_corte: date,
    *,
    dias_base: int = 15,
    dias_bono_base: int = 15,
) -> tuple[int, int, int]:
    """Devuelve ``(anios_completos, dias_vacaciones, dias_bono_vacacional)`` según perfil país."""
    anios = max((fecha_corte - fecha_ingreso).days // 365, 0)
    adicionales = min(15, max(0, anios - 1)) if anios >= 1 else 0
    dias_bono = (dias_bono_base + adicionales) if dias_bono_base > 0 else 0
    return anios, dias_base + adicionales, dias_bono


@transaction.atomic
def crear_vacacion_individual(
    *,
    empresa,
    empleado,
    fecha_inicio: date,
    fecha_fin: date,
    dias_disfrute: Decimal | None = None,
    dias_bono_vacacional: Decimal | None = None,
    salario_normal_mensual: Decimal | None = None,
    deducciones: Decimal = _CERO,
    moneda=None,
    observaciones: str = "",
) -> Any:
    """Calcula y crea una VacacionIndividual en estado BORRADOR usando Salario Normal."""
    from .models import FichaSalarialDual, VacacionIndividual

    if empleado.empresa_id != empresa.pk:
        raise NominaDualError("El empleado no pertenece a la empresa activa.")
    if fecha_fin < fecha_inicio:
        raise NominaDualError("La fecha fin no puede ser anterior a la fecha de inicio.")
    if fecha_inicio < empleado.fecha_ingreso:
        raise NominaDualError("La fecha de inicio de vacaciones no puede ser anterior al ingreso.")

    sal_norm = Decimal(str(salario_normal_mensual)) if salario_normal_mensual is not None else Decimal("0")
    if sal_norm <= 0:
        ficha = FichaSalarialDual.objects.filter(id_empresa=empresa, id_empleado=empleado, activo=True).first()
        if ficha is not None and Decimal(str(ficha.salario_base_formal_ves)) > 0:
            sal_norm = Decimal(str(ficha.salario_base_formal_ves))
        else:
            sal_norm = _salario_mensual(empleado)
    if sal_norm <= 0:
        raise NominaDualError("Debe indicar o configurar el salario normal del empleado para calcular vacaciones.")

    from apps.localizacion.services import get_localizacion  # noqa: PLC0415

    perfil = get_localizacion(empresa, default_pais="VE")["CalculadoraNomina"].perfil_reglas()
    anios, dias_vac_legal, dias_bono_legal = calcular_dias_vacaciones_correspondientes(
        empleado.fecha_ingreso,
        fecha_inicio,
        dias_base=perfil.dias_vacaciones_base,
        dias_bono_base=perfil.dias_bono_vacacional_base,
    )
    dias_base = perfil.dias_vacaciones_base
    dias_adic = max(0, dias_vac_legal - dias_base)
    dias_sol = _q2(dias_disfrute) if dias_disfrute is not None else Decimal(str(dias_vac_legal))
    if dias_sol <= 0:
        raise NominaDualError("Los días de disfrute deben ser mayores a cero.")
    dias_bono = _q2(dias_bono_vacacional) if dias_bono_vacacional is not None else Decimal(str(dias_bono_legal))
    if dias_bono < 0:
        raise NominaDualError("Los días de bono vacacional no pueden ser negativos.")

    sal_diario_norm = _q4(sal_norm / Decimal("30"))
    monto_vac = _q2(sal_diario_norm * dias_sol)
    monto_bono = _q2(sal_diario_norm * dias_bono)
    ded_q = _q2(deducciones)
    monto_tot = max(_CERO, _q2(monto_vac + monto_bono - ded_q))

    moneda_ef = moneda or getattr(empresa, "id_moneda_pais", None) or getattr(empresa, "id_moneda_base", None)

    return VacacionIndividual.objects.create(
        id_empresa=empresa,
        id_empleado=empleado,
        periodo_correspondiente_anio=fecha_inicio.year,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        dias_base=dias_base,
        dias_adicionales=dias_adic,
        dias_disfrute=dias_sol,
        dias_bono_vacacional=dias_bono,
        salario_normal_mensual=_q4(sal_norm),
        salario_normal_diario=sal_diario_norm,
        monto_vacaciones=_q4(monto_vac),
        monto_bono_vacacional=_q4(monto_bono),
        deducciones=_q4(ded_q),
        monto_total=_q4(monto_tot),
        moneda=moneda_ef,
        estado="BORRADOR",
        observaciones=observaciones,
    )


def _resolver_tasa_bcv_opcional_dual(empresa, fecha_ref: date) -> Decimal | None:
    try:
        return _resolver_tasa_bcv_periodo(empresa, fecha_ref, None)
    except NominaDualError:
        return None


def _contabilizar_documento_laboral(
    *,
    empresa,
    documento,
    descripcion: str,
    monto_gasto_1: Decimal,
    desc_gasto_1: str,
    monto_gasto_2: Decimal = _CERO,
    desc_gasto_2: str = "",
    cuenta_gasto_1=None,
    cuenta_gasto_2=None,
    monto_pasivo_neto: Decimal,
    cuenta_pasivo=None,
    monto_recuperacion: Decimal = _CERO,
    cuenta_recuperacion=None,
    fecha_asiento: date,
    moneda_doc=None,
    tasa_bcv: Decimal | None = None,
    usuario=None,
) -> tuple[Any | None, str | None]:
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import (
        AsientoError,
        _emitir_outbox_asiento_externo,
        contabilidad_habilitada,
        crear_asiento_compuesto,
    )

    if not contabilidad_habilitada(empresa):
        adv = _emitir_outbox_asiento_externo(
            empresa=empresa,
            tipo_asiento="NOMINA",
            documento=documento,
            monto=monto_gasto_1 + monto_gasto_2,
            usuario=usuario,
            ambito="FISCAL",
        )
        return None, adv

    mapeo_nom = (
        MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
        .filter(id_empresa=empresa, tipo_asiento="NOMINA", activo=True)
        .first()
    )
    cta_g1 = cuenta_gasto_1 or (mapeo_nom.cuenta_debe if mapeo_nom else None)
    cta_pas = cuenta_pasivo or (mapeo_nom.cuenta_haber if mapeo_nom else None)
    if cta_g1 is None or cta_pas is None:
        msg = "No hay MapeoContable NOMINA o cuentas configuradas para contabilizar."
        if contabilidad_habilitada(empresa):
            raise AsientoError(msg)
        return None, msg

    cta_g2 = cuenta_gasto_2 or cta_g1
    cta_recuperacion = cuenta_recuperacion
    if cta_recuperacion is None:
        cta_recuperacion = (
            PlanCuentas.objects.filter(
                id_empresa=empresa, codigo_cuenta__in=["1.1.09", "1.1.03.02", "1.1.03"], activo=True, es_imputable=True
            ).first()
            or cta_pas
        )

    moneda_base = getattr(empresa, "id_moneda_base", None)
    moneda_pais = getattr(empresa, "id_moneda_pais", None)
    tiene_doble = moneda_base is not None and moneda_pais is not None and moneda_base.pk != moneda_pais.pk
    en_pais = tiene_doble and moneda_doc is not None and moneda_pais is not None and moneda_doc.pk == moneda_pais.pk
    en_base = tiene_doble and not en_pais

    tasa_ef = tasa_bcv or (_resolver_tasa_bcv_opcional_dual(empresa, fecha_asiento) if tiene_doble else None)
    if tiene_doble and (tasa_ef is None or tasa_ef <= 0):
        raise AsientoError("Se requiere tasa BCV vigente para contabilizar en empresa bimonedaria.")

    from .services import _construir_linea_trimonetaria

    lineas_raw: list[tuple[Any, str, Decimal, str]] = [
        (cta_g1, "DEBE", monto_gasto_1, desc_gasto_1),
    ]
    if monto_gasto_2 > 0:
        lineas_raw.append((cta_g2, "DEBE", monto_gasto_2, desc_gasto_2))
    if monto_pasivo_neto > 0:
        lineas_raw.append((cta_pas, "HABER", monto_pasivo_neto, f"Por pagar - {descripcion}"))
    if monto_recuperacion > 0:
        lineas_raw.append(
            (cta_recuperacion, "HABER", monto_recuperacion, f"Recuperación préstamos/anticipos - {descripcion}")
        )

    sum_d = sum((m for _c, l, m, _d in lineas_raw if l == "DEBE"), _CERO)
    sum_h = sum((m for _c, l, m, _d in lineas_raw if l == "HABER"), _CERO)
    if sum_d != sum_h:
        diff = _q2(sum_d - sum_h)
        if diff > 0:
            lineas_raw.append((cta_pas, "HABER", diff, f"Ajuste centavos - {descripcion}"))
        else:
            lineas_raw.append((cta_g1, "DEBE", abs(diff), f"Ajuste centavos - {descripcion}"))

    lineas: list[dict[str, Any]] = []
    for cta, lado, monto_l, desc_l in lineas_raw:
        built = _construir_linea_trimonetaria(
            cuenta=cta,
            lado=lado,
            monto_proceso=monto_l,
            descripcion=desc_l,
            en_moneda_pais=en_pais,
            en_moneda_base_con_pais=en_base,
            tasa_bcv=tasa_ef,
        )
        if built is not None:
            lineas.append(built)

    if len(lineas) < 2:
        return None, None

    asiento = crear_asiento_compuesto(
        empresa=empresa,
        fecha_asiento=fecha_asiento,
        documento=documento,
        tipo="NOMINA",
        diario=mapeo_nom.id_diario if mapeo_nom else None,
        ambito="FISCAL",
        usuario=usuario,
        descripcion=descripcion,
        lineas=lineas,
        aprobar=True,
        permitir_redondeo_transaccional=True,
    )
    return asiento, None


@transaction.atomic
def aprobar_vacacion_individual(
    vacacion, *, tasa_bcv: Decimal | None = None, usuario=None
) -> tuple[Any, Any | None, str | None]:
    """Aprueba una VacacionIndividual: descuenta saldo en ledger de Empleado y genera asiento contable."""
    from apps.rrhh.models import Empleado

    from .models import VacacionIndividual

    vac = (
        VacacionIndividual.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_empleado", "moneda")
        .get(pk=vacacion.pk)
    )
    if vac.estado != "BORRADOR":
        raise NominaDualError(f"Solo se pueden aprobar vacaciones en BORRADOR (estado actual: {vac.estado}).")

    emp = Empleado.objects.select_for_update().get(pk=vac.id_empleado_id)
    _, dias_corresp, _ = calcular_dias_vacaciones_correspondientes(emp.fecha_ingreso, vac.fecha_inicio)
    acum = Decimal(str(emp.dias_vacaciones_acumulados or 0))
    if acum <= 0:
        acum = Decimal(str(dias_corresp))
    emp.dias_vacaciones_acumulados = acum
    emp.dias_vacaciones_disfrutados = _q2(
        Decimal(str(emp.dias_vacaciones_disfrutados or 0)) + Decimal(str(vac.dias_disfrute))
    )
    hoy = timezone.localdate()
    if vac.fecha_inicio <= hoy <= vac.fecha_fin:
        emp.estado_laboral = "VACACIONES"
    emp.save(update_fields=["dias_vacaciones_acumulados", "dias_vacaciones_disfrutados", "estado_laboral"])

    asiento, adv = _contabilizar_documento_laboral(
        empresa=vac.id_empresa,
        documento=vac,
        descripcion=f"Vacaciones {emp.cedula} ({vac.fecha_inicio}..{vac.fecha_fin})",
        monto_gasto_1=_q2(vac.monto_vacaciones) + _q2(vac.monto_bono_vacacional),
        desc_gasto_1=f"Vacaciones + Bono Vacacional {emp.cedula}",
        monto_pasivo_neto=_q2(vac.monto_total),
        monto_recuperacion=_q2(vac.deducciones),
        fecha_asiento=vac.fecha_inicio,
        moneda_doc=vac.moneda,
        tasa_bcv=tasa_bcv,
        usuario=usuario,
    )
    vac.estado = "APROBADA"
    vac.id_asiento_contable = asiento
    vac.save(update_fields=["estado", "id_asiento_contable", "fecha_actualizacion"])
    return vac, asiento, adv


@transaction.atomic
def pagar_vacacion_individual(
    vacacion,
    *,
    cuenta_bancaria,
    fecha_pago: date | None = None,
    referencia: str = "",
    tasa_bcv: Decimal | None = None,
    usuario=None,
) -> dict[str, Any]:
    """Ejecuta el pago bancario de una VacacionIndividual APROBADA (2.1.04/2.1.06 -> Banco)."""
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import AsientoError, crear_asiento_compuesto
    from apps.finanzas.models import CuentaBancariaEmpresa, MetodoPago, MovimientoCajaBanco, TransaccionFinanciera

    from .models import VacacionIndividual
    from .services import _construir_linea_trimonetaria

    vac = (
        VacacionIndividual.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_empleado", "moneda")
        .get(pk=vacacion.pk)
    )
    if vac.estado == "PAGADA":
        raise NominaDualError("Estas vacaciones ya fueron pagadas.")
    if vac.estado != "APROBADA":
        raise NominaDualError("Solo se pueden pagar vacaciones en estado APROBADA.")

    empresa = vac.id_empresa
    fecha_ef = fecha_pago or timezone.localdate()
    monto_tot = _q2(vac.monto_total)
    movimiento = None
    asiento_pago = None

    if monto_tot > 0:
        if cuenta_bancaria is None:
            raise NominaDualError("Debe seleccionar una cuenta bancaria para pagar las vacaciones.")
        cta_bco = (
            CuentaBancariaEmpresa.objects.select_for_update().select_related("id_moneda").get(pk=cuenta_bancaria.pk)
        )
        if cta_bco.id_empresa_id != empresa.pk or not cta_bco.activo:
            raise NominaDualError("La cuenta bancaria no pertenece a la empresa o está inactiva.")

        moneda_base = getattr(empresa, "id_moneda_base", None)
        moneda_pais = getattr(empresa, "id_moneda_pais", None)
        tiene_doble = moneda_base is not None and moneda_pais is not None and moneda_base.pk != moneda_pais.pk
        tasa_ef = tasa_bcv or (_resolver_tasa_bcv_opcional_dual(empresa, fecha_ef) if tiene_doble else None)

        monto_bco = monto_tot
        if vac.moneda_id and cta_bco.id_moneda_id != vac.moneda_id and tasa_ef and tasa_ef > 0:
            if (
                moneda_pais
                and vac.moneda_id == moneda_pais.pk
                and moneda_base
                and cta_bco.id_moneda_id == moneda_base.pk
            ):
                monto_bco = _q2(monto_tot / tasa_ef)
            elif (
                moneda_base
                and vac.moneda_id == moneda_base.pk
                and moneda_pais
                and cta_bco.id_moneda_id == moneda_pais.pk
            ):
                monto_bco = _q2(monto_tot * tasa_ef)

        metodo = (
            MetodoPago.objects.filter(activo=True, tipo_metodo="ELECTRONICO").first()
            or MetodoPago.objects.filter(activo=True).first()
        )
        tx = None
        if metodo is not None and usuario is not None:
            monto_base_emp = monto_bco
            if tiene_doble and moneda_base is not None and cta_bco.id_moneda_id != moneda_base.pk:
                if tasa_ef is None or tasa_ef <= 0:
                    raise NominaDualError("Se requiere una tasa BCV válida para registrar el pago en moneda base.")
                monto_base_emp = _q2(monto_bco / tasa_ef)
            tx = TransaccionFinanciera.objects.create(
                id_empresa=empresa,
                fecha_hora_transaccion=timezone.now(),
                tipo_transaccion="EGRESO",
                monto_transaccion=monto_bco,
                id_moneda_transaccion=cta_bco.id_moneda,
                id_moneda_base=moneda_base or cta_bco.id_moneda,
                monto_base_empresa=monto_base_emp,
                id_metodo_pago=metodo,
                referencia_pago=referencia or f"VAC-{vac.id_empleado.cedula}",
                descripcion=f"Pago vacaciones {vac.id_empleado.cedula}",
                tipo_documento_asociado="NOMINA",
                nro_documento_asociado=str(vac.pk),
                id_cuenta_bancaria=cta_bco,
                id_usuario_registro=usuario,
            )

        saldo_ant = _q2(cta_bco.saldo_actual)
        saldo_nuevo = _q2(saldo_ant - monto_bco)
        if usuario is not None:
            movimiento = MovimientoCajaBanco.objects.create(
                id_empresa=empresa,
                fecha_movimiento=fecha_ef,
                hora_movimiento=timezone.localtime().time(),
                tipo_movimiento="EGRESO",
                monto=monto_bco,
                id_moneda=cta_bco.id_moneda,
                concepto=f"Pago vacaciones {vac.id_empleado.cedula}",
                referencia=referencia or f"VAC-{vac.id_empleado.cedula}",
                id_cuenta_bancaria=cta_bco,
                id_transaccion_financiera=tx,
                saldo_anterior=saldo_ant,
                saldo_nuevo=saldo_nuevo,
                id_usuario_registro=usuario,
            )
        cta_bco.saldo_actual = saldo_nuevo
        cta_bco.save(update_fields=["saldo_actual"])
        vac.id_cuenta_bancaria = cta_bco

        from apps.contabilidad.services import _emitir_outbox_asiento_externo, contabilidad_habilitada

        if not contabilidad_habilitada(empresa):
            _emitir_outbox_asiento_externo(
                empresa=empresa,
                tipo_asiento="PAGO_CXP",
                documento=vac,
                monto=monto_tot,
                usuario=usuario,
                ambito="FISCAL",
            )
        else:
            mapeo_nom = (
                MapeoContable.objects.select_related("cuenta_haber")
                .filter(id_empresa=empresa, tipo_asiento="NOMINA", activo=True)
                .first()
            )
            cta_pas = (
                mapeo_nom.cuenta_haber
                if mapeo_nom
                else PlanCuentas.objects.filter(
                    id_empresa=empresa, codigo_cuenta__in=["2.1.04", "2.1.06"], activo=True, es_imputable=True
                ).first()
            )
            mapeo_bco = (
                MapeoContable.objects.select_related("cuenta_haber")
                .filter(id_empresa=empresa, tipo_asiento__in=("PAGO_CXP", "PAGO_PARAFISCAL"), activo=True)
                .first()
            )
            cta_gl_bco = (
                mapeo_bco.cuenta_haber
                if mapeo_bco
                else PlanCuentas.objects.filter(
                    id_empresa=empresa, codigo_cuenta="1.1.02", activo=True, es_imputable=True
                ).first()
            )
            if cta_pas and cta_gl_bco:
                en_pais = tiene_doble and vac.moneda_id and moneda_pais and vac.moneda_id == moneda_pais.pk
                en_base = tiene_doble and not en_pais
                ld = _construir_linea_trimonetaria(
                    cuenta=cta_pas,
                    lado="DEBE",
                    monto_proceso=monto_tot,
                    descripcion=f"Cancelación vacaciones por pagar {vac.id_empleado.cedula}",
                    en_moneda_pais=bool(en_pais),
                    en_moneda_base_con_pais=bool(en_base),
                    tasa_bcv=tasa_ef,
                )
                lh = _construir_linea_trimonetaria(
                    cuenta=cta_gl_bco,
                    lado="HABER",
                    monto_proceso=monto_tot,
                    descripcion=f"Egreso banco vacaciones {vac.id_empleado.cedula}",
                    en_moneda_pais=bool(en_pais),
                    en_moneda_base_con_pais=bool(en_base),
                    tasa_bcv=tasa_ef,
                )
                if ld and lh:
                    asiento_pago = crear_asiento_compuesto(
                        empresa=empresa,
                        fecha_asiento=fecha_ef,
                        documento=vac,
                        tipo="PAGO_CXP",
                        ambito="FISCAL",
                        usuario=usuario,
                        descripcion=f"Pago Vacaciones {vac.id_empleado.cedula}",
                        lineas=[ld, lh],
                        aprobar=True,
                        permitir_redondeo_transaccional=True,
                    )
            else:
                raise AsientoError("Configure las cuentas de Nómina por Pagar y Banco antes de pagar vacaciones.")

    vac.estado = "PAGADA"
    vac.fecha_pago = fecha_ef
    vac.save(update_fields=["estado", "id_cuenta_bancaria", "fecha_pago", "fecha_actualizacion"])
    return {
        "vacacion": vac,
        "movimiento_id": str(movimiento.pk) if movimiento else None,
        "asiento_pago_id": str(asiento_pago.pk) if asiento_pago else None,
    }


@transaction.atomic
def anular_vacacion_individual(vacacion, *, usuario=None) -> Any:
    """Anula una VacacionIndividual (BORRADOR o APROBADA), revirtiendo ledger y asiento."""
    from apps.contabilidad.services import revertir_asiento
    from apps.rrhh.models import Empleado

    from .models import VacacionIndividual

    vac = VacacionIndividual.objects.select_for_update().get(pk=vacacion.pk)
    if vac.estado not in ("BORRADOR", "APROBADA"):
        raise NominaDualError(f"No se pueden anular vacaciones en estado {vac.estado}.")

    if vac.estado == "APROBADA":
        emp = Empleado.objects.select_for_update().get(pk=vac.id_empleado_id)
        emp.dias_vacaciones_disfrutados = max(
            _CERO, _q2(Decimal(str(emp.dias_vacaciones_disfrutados or 0)) - Decimal(str(vac.dias_disfrute)))
        )
        if emp.estado_laboral == "VACACIONES":
            emp.estado_laboral = "ACTIVO"
        emp.save(update_fields=["dias_vacaciones_disfrutados", "estado_laboral"])
        asiento_vac = vac.id_asiento_contable
        if asiento_vac is not None and asiento_vac.estado_asiento == "APROBADO":
            revertir_asiento(asiento_vac, usuario=usuario, motivo="Anulación vacaciones individuales")

    vac.estado = "ANULADA"
    vac.save(update_fields=["estado", "fecha_actualizacion"])
    return vac


# ── Liquidación / Finiquito LOTTT (Art. 142, 144, 196, 92) ───────────────────


def _ultimo_aniversario(fecha_ingreso: date, fecha_egreso: date) -> date:
    """Calcula la fecha de aniversario laboral más reciente <= fecha_egreso."""
    anio = fecha_egreso.year
    dia = min(fecha_ingreso.day, calendar.monthrange(anio, fecha_ingreso.month)[1])
    aniv = date(anio, fecha_ingreso.month, dia)
    if aniv > fecha_egreso:
        anio -= 1
        dia = min(fecha_ingreso.day, calendar.monthrange(anio, fecha_ingreso.month)[1])
        aniv = date(anio, fecha_ingreso.month, dia)
    return max(fecha_ingreso, aniv)


def _convertir_saldo_prestamo_a_moneda(
    saldo: Decimal,
    moneda_orig: Any,
    moneda_dest: Any,
    *,
    empresa: Any,
    fecha_ref: date,
    tasa_bcv: Decimal | None,
) -> Decimal:
    """Convierte el saldo de un préstamo/anticipo a la moneda de liquidación sin mezclar VES y USD."""
    if moneda_orig is None or moneda_dest is None or moneda_orig.pk == moneda_dest.pk:
        return saldo

    moneda_base = getattr(empresa, "id_moneda_base", None) if empresa is not None else None
    moneda_pais = getattr(empresa, "id_moneda_pais", None) if empresa is not None else None
    tasa_ef = tasa_bcv
    if tasa_ef is None and empresa is not None:
        tasa_ef = _resolver_tasa_bcv_opcional_dual(empresa, fecha_ref)

    if moneda_base is not None and moneda_pais is not None:
        if moneda_orig.pk == moneda_base.pk and moneda_dest.pk == moneda_pais.pk:
            if tasa_ef is None or tasa_ef <= 0:
                raise NominaDualError("Se requiere una tasa BCV vigente para convertir préstamos USD a moneda fiscal.")
            return _q2(saldo * tasa_ef)
        if moneda_orig.pk == moneda_pais.pk and moneda_dest.pk == moneda_base.pk:
            if tasa_ef is None or tasa_ef <= 0:
                raise NominaDualError("Se requiere una tasa BCV vigente para convertir préstamos VES a moneda base.")
            return _q2(saldo / tasa_ef)

    from apps.finanzas.services_trimonetario import TasaCambioError, obtener_tasa_por_tipo

    try:
        t_dir = obtener_tasa_por_tipo(moneda_orig, moneda_dest, empresa=empresa, fecha=fecha_ref)
        if t_dir is not None and Decimal(str(t_dir.valor_tasa)) > 0:
            return _q2(saldo * Decimal(str(t_dir.valor_tasa)))
    except TasaCambioError:
        pass
    try:
        t_inv = obtener_tasa_por_tipo(moneda_dest, moneda_orig, empresa=empresa, fecha=fecha_ref)
        if t_inv is not None and Decimal(str(t_inv.valor_tasa)) > 0:
            return _q2(saldo / Decimal(str(t_inv.valor_tasa)))
    except TasaCambioError:
        pass

    cod_o = str(getattr(moneda_orig, "codigo_iso", "") or "").upper()
    cod_d = str(getattr(moneda_dest, "codigo_iso", "") or "").upper()
    if tasa_ef is not None and tasa_ef > 0:
        if cod_d in {"VES", "BS", "VEF", "VEB"} and cod_o not in {"VES", "BS", "VEF", "VEB"}:
            return _q2(saldo * tasa_ef)
        if cod_o in {"VES", "BS", "VEF", "VEB"} and cod_d not in {"VES", "BS", "VEF", "VEB"}:
            return _q2(saldo / tasa_ef)
    raise NominaDualError("No existe tasa de cambio válida para convertir préstamos a la moneda de liquidación.")


def simular_liquidacion_lottt(
    *,
    empleado,
    salario_mensual_integral: Decimal,
    fecha_egreso: date,
    salario_normal_mensual: Decimal | None = None,
    dias_vacaciones_pendientes: int | Decimal = 0,
    despido_injustificado: bool = False,
    tasa_interes_prestaciones: Decimal | None = None,
    empresa=None,
    tasa_bcv: Decimal | None = None,
    moneda_liquidacion=None,
) -> dict[str, Any]:
    """Simulador de liquidación: enruta tasas e intereses por ``get_localizacion(empresa)`` (LOTTT en VE)."""
    from apps.localizacion.services import get_localizacion  # noqa: PLC0415

    perfil = get_localizacion(empresa, default_pais="VE")["CalculadoraNomina"].perfil_reglas()
    tasa_interes_ef = (
        Decimal(str(tasa_interes_prestaciones))
        if tasa_interes_prestaciones is not None
        else perfil.tasa_interes_prestaciones
    )
    sal_integral = Decimal(str(salario_mensual_integral))
    if sal_integral <= 0:
        raise NominaDualError("El salario integral mensual debe ser mayor a cero.")
    if fecha_egreso < empleado.fecha_ingreso:
        raise NominaDualError("La fecha de egreso no puede ser anterior a la fecha de ingreso.")

    sal_normal = Decimal(str(salario_normal_mensual)) if salario_normal_mensual is not None else sal_integral
    if sal_normal <= 0:
        raise NominaDualError("El salario normal mensual debe ser mayor a cero.")

    dias_servicio = (fecha_egreso - empleado.fecha_ingreso).days
    anios_completos = dias_servicio // 365
    dias_resto = dias_servicio % 365
    anios_retro = anios_completos + (1 if dias_resto > 180 else 0)
    trimestres = max(1, (dias_servicio // 90))

    sal_diario_integral = (sal_integral / Decimal("30")).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
    sal_diario_normal = (sal_normal / Decimal("30")).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)

    # Garantía Art. 142 lit. a) y b): 15 días/trimestre + 2 días adicionales/año tras el 1er año (máx 30)
    dias_adicionales = min(30, sum(min(30, 2 * i) for i in range(1, anios_completos + 1)))
    dias_garantia = trimestres * 15 + dias_adicionales
    monto_garantia = _q2(Decimal(dias_garantia) * sal_diario_integral)
    intereses_prestaciones = _q2(monto_garantia * tasa_interes_ef * Decimal(dias_servicio) / Decimal("365"))
    total_garantia_con_intereses = _q2(monto_garantia + intereses_prestaciones)

    # Retroactividad Art. 142 lit. c): 30 días por año o fracción > 6 meses al último salario integral
    dias_retro = anios_retro * 30
    monto_retroactividad = _q2(Decimal(dias_retro) * sal_diario_integral)

    regimen_aplicado = (
        "RETROACTIVIDAD_ART142_C" if monto_retroactividad >= total_garantia_con_intereses else "GARANTIA_ART142_AB"
    )
    prestaciones_lottt = max(total_garantia_con_intereses, monto_retroactividad)

    # Fracción por aniversario real (LOTTT Art. 196): nunca truncar ni perder días post-aniversario
    ult_aniv = _ultimo_aniversario(empleado.fecha_ingreso, fecha_egreso)
    dias_desde_aniv = max(0, (fecha_egreso - ult_aniv).days)
    fraccion_aniversario = min(Decimal("1"), Decimal(dias_desde_aniv) / Decimal("365"))
    dias_vac_anuales = Decimal(perfil.dias_vacaciones_base) + Decimal(min(15, anios_completos))

    vacaciones_fracc = _q2(dias_vac_anuales * fraccion_aniversario * sal_diario_normal)
    bono_vac_fracc = vacaciones_fracc if perfil.dias_bono_vacacional_base > 0 else _CERO
    vacaciones_vencidas = _q2(Decimal(max(Decimal("0"), Decimal(str(dias_vacaciones_pendientes)))) * sal_diario_normal)

    # Utilidades fraccionadas del ejercicio fiscal (exactas por días desde inicio de año o ingreso)
    inicio_ej = max(empleado.fecha_ingreso, date(fecha_egreso.year, 1, 1))
    dias_ejercicio = max(1, (fecha_egreso - inicio_ej).days + 1)
    dias_ut_anual = Decimal(perfil.dias_utilidades_anuales)
    if empresa is not None:
        cfg = config_nomina_de_empresa(empresa)
        dias_ut_anual = Decimal(cfg.parametros.dias_utilidades_anuales)
    utilidades_fracc = _q2(
        dias_ut_anual * min(Decimal("1"), Decimal(dias_ejercicio) / Decimal("365")) * sal_diario_normal
    )

    indemnizacion_art92 = prestaciones_lottt if despido_injustificado else _CERO

    prestamos_pendientes = _CERO
    anticipos_art144 = _CERO
    if empresa is not None:
        from .models import PrestamoEmpleado

        prestamos_activos = list(
            PrestamoEmpleado.objects.filter(
                id_empresa=empresa, id_empleado=empleado, estado="ACTIVO", activo=True
            ).select_related("moneda")
        )
        moneda_objetivo = moneda_liquidacion
        if moneda_objetivo is None:
            tasa_disp = tasa_bcv or _resolver_tasa_bcv_opcional_dual(empresa, fecha_egreso)
            monedas_pres = [p.moneda for p in prestamos_activos if p.moneda is not None]
            ids_dist = {m.pk for m in monedas_pres}
            if tasa_disp is None and len(ids_dist) == 1:
                moneda_objetivo = monedas_pres[0]
            else:
                moneda_objetivo = getattr(empresa, "id_moneda_pais", None) or getattr(empresa, "id_moneda_base", None)

        for p in prestamos_activos:
            saldo_orig = Decimal(str(p.saldo_pendiente))
            saldo = _convertir_saldo_prestamo_a_moneda(
                saldo_orig,
                p.moneda,
                moneda_objetivo,
                empresa=empresa,
                fecha_ref=fecha_egreso,
                tasa_bcv=tasa_bcv,
            )
            if getattr(p, "tipo_credito", "PRESTAMO") == "ANTICIPO_PRESTACIONES":
                anticipos_art144 += saldo
            else:
                prestamos_pendientes += saldo
        prestamos_pendientes = _q2(prestamos_pendientes)
        anticipos_art144 = _q2(anticipos_art144)

    bruto = _q2(
        prestaciones_lottt
        + vacaciones_fracc
        + bono_vac_fracc
        + vacaciones_vencidas
        + utilidades_fracc
        + indemnizacion_art92
    )
    total_ded = _q2(prestamos_pendientes + anticipos_art144)
    neto_liquidacion = max(_CERO, _q2(bruto - total_ded))

    return {
        "empleado_id": str(empleado.pk),
        "fecha_ingreso": empleado.fecha_ingreso.isoformat(),
        "fecha_egreso": fecha_egreso.isoformat(),
        "ultimo_aniversario": ult_aniv.isoformat(),
        "dias_desde_aniversario": dias_desde_aniv,
        "dias_servicio": dias_servicio,
        "anios_antiguedad_completos": anios_completos,
        "salario_diario_normal": str(sal_diario_normal),
        "salario_diario_integral": str(sal_diario_integral),
        "garantia_art142_capital": str(monto_garantia),
        "intereses_prestaciones": str(intereses_prestaciones),
        "retroactividad_art142_c": str(monto_retroactividad),
        "regimen_aplicado": regimen_aplicado,
        "prestaciones_aplicadas": str(prestaciones_lottt),
        "vacaciones_fraccionadas": str(vacaciones_fracc),
        "bono_vacacional_fraccionado": str(bono_vac_fracc),
        "vacaciones_pendientes": str(vacaciones_vencidas),
        "utilidades_fraccionadas": str(utilidades_fracc),
        "indemnizacion_art92": str(indemnizacion_art92),
        "deduccion_anticipos_art144": str(anticipos_art144),
        "deduccion_prestamos_pendientes": str(prestamos_pendientes),
        "total_bruto": str(bruto),
        "neto_liquidacion": str(neto_liquidacion),
    }


@transaction.atomic
def crear_liquidacion_empleado(
    *,
    empresa,
    empleado,
    fecha_egreso: date,
    motivo_egreso: str = "RENUNCIA",
    salario_normal_mensual: Decimal | None = None,
    salario_integral_mensual: Decimal | None = None,
    dias_vacaciones_pendientes: Decimal | int | None = None,
    despido_injustificado: bool | None = None,
    tasa_interes_prestaciones: Decimal | None = None,
    otras_deducciones: Decimal = _CERO,
    moneda=None,
    tasa_bcv: Decimal | None = None,
    observaciones: str = "",
) -> Any:
    """Calcula y persiste una LiquidacionEmpleado en BORRADOR."""
    from .models import FichaSalarialDual, LiquidacionEmpleado

    if empleado.empresa_id != empresa.pk:
        raise NominaDualError("El empleado no pertenece a la empresa activa.")
    if fecha_egreso < empleado.fecha_ingreso:
        raise NominaDualError("La fecha de egreso no puede ser anterior a la fecha de ingreso.")

    despido_ef = (
        bool(despido_injustificado) if despido_injustificado is not None else motivo_egreso == "DESPIDO_INJUSTIFICADO"
    )
    sal_norm = Decimal(str(salario_normal_mensual)) if salario_normal_mensual is not None else Decimal("0")
    if sal_norm <= 0:
        ficha = FichaSalarialDual.objects.filter(id_empresa=empresa, id_empleado=empleado, activo=True).first()
        if ficha is not None and Decimal(str(ficha.salario_base_formal_ves)) > 0:
            sal_norm = Decimal(str(ficha.salario_base_formal_ves))
        else:
            sal_norm = _salario_mensual(empleado)
    if sal_norm <= 0:
        raise NominaDualError("Debe indicar o configurar el salario normal del empleado.")

    cfg = config_nomina_de_empresa(empresa)
    anios = max((fecha_egreso - empleado.fecha_ingreso).days // 365, 0)
    desglose = calcular_salario_normal_e_integral(sal_norm, antiguedad_anios=anios, params=cfg.parametros)
    sal_int = Decimal(str(salario_integral_mensual)) if salario_integral_mensual else desglose.salario_integral_mensual

    dias_pend = (
        Decimal(str(dias_vacaciones_pendientes))
        if dias_vacaciones_pendientes is not None
        else empleado.dias_vacaciones_disponibles
    )

    moneda_ef = moneda or getattr(empresa, "id_moneda_pais", None) or getattr(empresa, "id_moneda_base", None)

    sim = simular_liquidacion_lottt(
        empleado=empleado,
        salario_mensual_integral=sal_int,
        salario_normal_mensual=sal_norm,
        fecha_egreso=fecha_egreso,
        dias_vacaciones_pendientes=dias_pend,
        despido_injustificado=despido_ef,
        tasa_interes_prestaciones=tasa_interes_prestaciones,
        empresa=empresa,
        tasa_bcv=tasa_bcv,
        moneda_liquidacion=moneda_ef,
    )

    otras_q = _q2(otras_deducciones)
    ded_ant = Decimal(sim["deduccion_anticipos_art144"])
    ded_pres = Decimal(sim["deduccion_prestamos_pendientes"])
    tot_bruto = Decimal(sim["total_bruto"])
    tot_ded = _q2(ded_ant + ded_pres + otras_q)
    neto = max(_CERO, _q2(tot_bruto - tot_ded))

    return LiquidacionEmpleado.objects.create(
        id_empresa=empresa,
        id_empleado=empleado,
        fecha_ingreso=empleado.fecha_ingreso,
        fecha_egreso=fecha_egreso,
        motivo_egreso=motivo_egreso,
        despido_injustificado=despido_ef,
        salario_normal_mensual=_q4(sal_norm),
        salario_integral_mensual=_q4(sal_int),
        salario_diario_normal=Decimal(sim["salario_diario_normal"]),
        salario_diario_integral=Decimal(sim["salario_diario_integral"]),
        dias_servicio=int(sim["dias_servicio"]),
        anios_antiguedad_completos=int(sim["anios_antiguedad_completos"]),
        regimen_aplicado=sim["regimen_aplicado"],
        garantia_art142_capital=_q4(sim["garantia_art142_capital"]),
        intereses_prestaciones=_q4(sim["intereses_prestaciones"]),
        retroactividad_art142_c=_q4(sim["retroactividad_art142_c"]),
        prestaciones_aplicadas=_q4(sim["prestaciones_aplicadas"]),
        vacaciones_pendientes_dias=_q2(dias_pend),
        vacaciones_pendientes_monto=_q4(sim["vacaciones_pendientes"]),
        vacaciones_fraccionadas=_q4(sim["vacaciones_fraccionadas"]),
        bono_vacacional_fraccionado=_q4(sim["bono_vacacional_fraccionado"]),
        utilidades_fraccionadas=_q4(sim["utilidades_fraccionadas"]),
        indemnizacion_art92=_q4(sim["indemnizacion_art92"]),
        deduccion_anticipos_art144=_q4(ded_ant),
        deduccion_prestamos=_q4(ded_pres),
        otras_deducciones=_q4(otras_q),
        total_bruto=_q4(tot_bruto),
        total_deducciones=_q4(tot_ded),
        neto_pagar=_q4(neto),
        moneda=moneda_ef,
        estado="BORRADOR",
        detalle_calculo_json=sim,
        observaciones=observaciones,
    )


@transaction.atomic
def aprobar_liquidacion_empleado(
    liquidacion, *, tasa_bcv: Decimal | None = None, usuario=None
) -> tuple[Any, Any | None, str | None]:
    """Aprueba LiquidacionEmpleado: descuenta préstamos/anticipos Art. 144, egresa empleado y genera asiento."""
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.rrhh.models import Empleado

    from .models import CuotaPrestamoNomina, LiquidacionEmpleado, PrestamoEmpleado

    liq = (
        LiquidacionEmpleado.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_empleado", "moneda")
        .get(pk=liquidacion.pk)
    )
    if liq.estado != "BORRADOR":
        raise NominaDualError(f"Solo se pueden aprobar liquidaciones en BORRADOR (estado actual: {liq.estado}).")

    emp = Empleado.objects.select_for_update().get(pk=liq.id_empleado_id)
    prestamos = list(
        PrestamoEmpleado.objects.select_for_update()
        .filter(id_empresa=liq.id_empresa, id_empleado=emp, estado="ACTIVO", activo=True)
        .order_by("fecha_otorgamiento", "pk")
    )
    for pres in prestamos:
        saldo = _q4(pres.saldo_pendiente)
        if saldo > 0:
            num_cuota = int(pres.cuotas_pagadas) + 1
            if not CuotaPrestamoNomina.objects.filter(
                id_prestamo=pres, numero_cuota=num_cuota, estado="DESCONTADA"
            ).exists():
                CuotaPrestamoNomina.objects.create(
                    id_empresa=liq.id_empresa,
                    id_prestamo=pres,
                    id_liquidacion=liq,
                    numero_cuota=num_cuota,
                    ambito=pres.ambito_descuento,
                    moneda=pres.moneda,
                    monto_cuota=saldo,
                    estado="DESCONTADA",
                    fecha_descuento=liq.fecha_egreso,
                )
            pres.cuotas_pagadas = num_cuota
        pres.saldo_pendiente = Decimal("0.0000")
        pres.estado = "PAGADO"
        pres.save(update_fields=["saldo_pendiente", "cuotas_pagadas", "estado", "fecha_actualizacion"])

    emp.fecha_egreso = liq.fecha_egreso
    emp.motivo_egreso = liq.motivo_egreso
    emp.estado_laboral = "EGRESADO"
    emp.activo = False
    emp.save(update_fields=["fecha_egreso", "motivo_egreso", "estado_laboral", "activo"])

    mapeo_prov = (
        MapeoContable.objects.select_related("cuenta_haber")
        .filter(id_empresa=liq.id_empresa, tipo_asiento="PROVISION_NOMINA", activo=True)
        .first()
    )
    cta_prov = (
        mapeo_prov.cuenta_haber
        if mapeo_prov
        else PlanCuentas.objects.filter(
            id_empresa=liq.id_empresa, codigo_cuenta="2.1.07", activo=True, es_imputable=True
        ).first()
    )
    monto_prest = _q2(liq.prestaciones_aplicadas)
    monto_otros = _q2(liq.total_bruto) - monto_prest

    asiento, adv = _contabilizar_documento_laboral(
        empresa=liq.id_empresa,
        documento=liq,
        descripcion=f"Liquidación {emp.cedula} ({liq.fecha_egreso})",
        monto_gasto_1=monto_prest if cta_prov else _q2(liq.total_bruto),
        desc_gasto_1=f"Prestaciones Art. 142 {emp.cedula}",
        monto_gasto_2=monto_otros if cta_prov else _CERO,
        desc_gasto_2=f"Vacaciones/Utilidades/Art.92 {emp.cedula}",
        cuenta_gasto_1=cta_prov,
        monto_pasivo_neto=_q2(liq.neto_pagar),
        monto_recuperacion=_q2(liq.deduccion_anticipos_art144)
        + _q2(liq.deduccion_prestamos)
        + _q2(liq.otras_deducciones),
        fecha_asiento=liq.fecha_egreso,
        moneda_doc=liq.moneda,
        tasa_bcv=tasa_bcv,
        usuario=usuario,
    )
    liq.estado = "APROBADA"
    liq.id_asiento_contable = asiento
    liq.save(update_fields=["estado", "id_asiento_contable", "fecha_actualizacion"])
    return liq, asiento, adv


@transaction.atomic
def pagar_liquidacion_empleado(
    liquidacion,
    *,
    cuenta_bancaria,
    fecha_pago: date | None = None,
    referencia: str = "",
    tasa_bcv: Decimal | None = None,
    usuario=None,
) -> dict[str, Any]:
    """Paga una LiquidacionEmpleado APROBADA (2.1.04/2.1.06 -> Banco) con select_for_update."""
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.contabilidad.services import AsientoError, crear_asiento_compuesto
    from apps.finanzas.models import CuentaBancariaEmpresa, MetodoPago, MovimientoCajaBanco, TransaccionFinanciera

    from .models import LiquidacionEmpleado
    from .services import _construir_linea_trimonetaria

    liq = (
        LiquidacionEmpleado.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_empleado", "moneda")
        .get(pk=liquidacion.pk)
    )
    if liq.estado == "PAGADA":
        raise NominaDualError("Esta liquidación ya fue pagada (doble pago bloqueado).")
    if liq.estado != "APROBADA":
        raise NominaDualError("Solo se pueden pagar liquidaciones en estado APROBADA.")

    empresa = liq.id_empresa
    fecha_ef = fecha_pago or timezone.localdate()
    neto = _q2(liq.neto_pagar)
    movimiento = None
    asiento_pago = None

    if neto > 0:
        if cuenta_bancaria is None:
            raise NominaDualError("Debe seleccionar una cuenta bancaria para ejecutar el pago de la liquidación.")
        cta_bco = (
            CuentaBancariaEmpresa.objects.select_for_update().select_related("id_moneda").get(pk=cuenta_bancaria.pk)
        )
        if cta_bco.id_empresa_id != empresa.pk or not cta_bco.activo:
            raise NominaDualError("La cuenta bancaria no pertenece a la empresa o está inactiva.")

        moneda_base = getattr(empresa, "id_moneda_base", None)
        moneda_pais = getattr(empresa, "id_moneda_pais", None)
        tiene_doble = moneda_base is not None and moneda_pais is not None and moneda_base.pk != moneda_pais.pk
        tasa_ef = tasa_bcv or (_resolver_tasa_bcv_opcional_dual(empresa, fecha_ef) if tiene_doble else None)

        monto_bco = neto
        if liq.moneda_id and cta_bco.id_moneda_id != liq.moneda_id and tasa_ef and tasa_ef > 0:
            if (
                moneda_pais
                and liq.moneda_id == moneda_pais.pk
                and moneda_base
                and cta_bco.id_moneda_id == moneda_base.pk
            ):
                monto_bco = _q2(neto / tasa_ef)
            elif (
                moneda_base
                and liq.moneda_id == moneda_base.pk
                and moneda_pais
                and cta_bco.id_moneda_id == moneda_pais.pk
            ):
                monto_bco = _q2(neto * tasa_ef)

        metodo = (
            MetodoPago.objects.filter(activo=True, tipo_metodo="ELECTRONICO").first()
            or MetodoPago.objects.filter(activo=True).first()
        )
        tx = None
        if metodo is not None and usuario is not None:
            monto_base_emp = monto_bco
            if tiene_doble and moneda_base is not None and cta_bco.id_moneda_id != moneda_base.pk:
                if tasa_ef is None or tasa_ef <= 0:
                    raise NominaDualError("Se requiere una tasa BCV válida para registrar el pago en moneda base.")
                monto_base_emp = _q2(monto_bco / tasa_ef)
            tx = TransaccionFinanciera.objects.create(
                id_empresa=empresa,
                fecha_hora_transaccion=timezone.now(),
                tipo_transaccion="EGRESO",
                monto_transaccion=monto_bco,
                id_moneda_transaccion=cta_bco.id_moneda,
                id_moneda_base=moneda_base or cta_bco.id_moneda,
                monto_base_empresa=monto_base_emp,
                id_metodo_pago=metodo,
                referencia_pago=referencia or f"LIQ-{liq.id_empleado.cedula}",
                descripcion=f"Pago liquidación {liq.id_empleado.cedula}",
                tipo_documento_asociado="NOMINA",
                nro_documento_asociado=str(liq.pk),
                id_cuenta_bancaria=cta_bco,
                id_usuario_registro=usuario,
            )

        saldo_ant = _q2(cta_bco.saldo_actual)
        saldo_nuevo = _q2(saldo_ant - monto_bco)
        if usuario is not None:
            movimiento = MovimientoCajaBanco.objects.create(
                id_empresa=empresa,
                fecha_movimiento=fecha_ef,
                hora_movimiento=timezone.localtime().time(),
                tipo_movimiento="EGRESO",
                monto=monto_bco,
                id_moneda=cta_bco.id_moneda,
                concepto=f"Pago liquidación {liq.id_empleado.cedula}",
                referencia=referencia or f"LIQ-{liq.id_empleado.cedula}",
                id_cuenta_bancaria=cta_bco,
                id_transaccion_financiera=tx,
                saldo_anterior=saldo_ant,
                saldo_nuevo=saldo_nuevo,
                id_usuario_registro=usuario,
            )
        cta_bco.saldo_actual = saldo_nuevo
        cta_bco.save(update_fields=["saldo_actual"])
        liq.id_cuenta_bancaria = cta_bco

        from apps.contabilidad.services import _emitir_outbox_asiento_externo, contabilidad_habilitada

        if not contabilidad_habilitada(empresa):
            _emitir_outbox_asiento_externo(
                empresa=empresa,
                tipo_asiento="PAGO_CXP",
                documento=liq,
                monto=neto,
                usuario=usuario,
                ambito="FISCAL",
            )
        else:
            mapeo_nom = (
                MapeoContable.objects.select_related("cuenta_haber")
                .filter(id_empresa=empresa, tipo_asiento="NOMINA", activo=True)
                .first()
            )
            cta_pas = (
                mapeo_nom.cuenta_haber
                if mapeo_nom
                else PlanCuentas.objects.filter(
                    id_empresa=empresa, codigo_cuenta__in=["2.1.04", "2.1.06"], activo=True, es_imputable=True
                ).first()
            )
            mapeo_bco = (
                MapeoContable.objects.select_related("cuenta_haber")
                .filter(id_empresa=empresa, tipo_asiento__in=("PAGO_CXP", "PAGO_PARAFISCAL"), activo=True)
                .first()
            )
            cta_gl_bco = (
                mapeo_bco.cuenta_haber
                if mapeo_bco
                else PlanCuentas.objects.filter(
                    id_empresa=empresa, codigo_cuenta="1.1.02", activo=True, es_imputable=True
                ).first()
            )
            if cta_pas and cta_gl_bco:
                en_pais = tiene_doble and liq.moneda_id and moneda_pais and liq.moneda_id == moneda_pais.pk
                en_base = tiene_doble and not en_pais
                ld = _construir_linea_trimonetaria(
                    cuenta=cta_pas,
                    lado="DEBE",
                    monto_proceso=neto,
                    descripcion=f"Cancelación liquidación por pagar {liq.id_empleado.cedula}",
                    en_moneda_pais=bool(en_pais),
                    en_moneda_base_con_pais=bool(en_base),
                    tasa_bcv=tasa_ef,
                )
                lh = _construir_linea_trimonetaria(
                    cuenta=cta_gl_bco,
                    lado="HABER",
                    monto_proceso=neto,
                    descripcion=f"Egreso banco liquidación {liq.id_empleado.cedula}",
                    en_moneda_pais=bool(en_pais),
                    en_moneda_base_con_pais=bool(en_base),
                    tasa_bcv=tasa_ef,
                )
                if ld and lh:
                    asiento_pago = crear_asiento_compuesto(
                        empresa=empresa,
                        fecha_asiento=fecha_ef,
                        documento=liq,
                        tipo="PAGO_CXP",
                        ambito="FISCAL",
                        usuario=usuario,
                        descripcion=f"Pago Liquidación {liq.id_empleado.cedula}",
                        lineas=[ld, lh],
                        aprobar=True,
                        permitir_redondeo_transaccional=True,
                    )
            else:
                raise AsientoError("Configure las cuentas de Nómina por Pagar y Banco antes de pagar la liquidación.")

    liq.estado = "PAGADA"
    liq.fecha_pago = fecha_ef
    liq.save(update_fields=["estado", "id_cuenta_bancaria", "fecha_pago", "fecha_actualizacion"])
    return {
        "liquidacion": liq,
        "movimiento_id": str(movimiento.pk) if movimiento else None,
        "asiento_pago_id": str(asiento_pago.pk) if asiento_pago else None,
    }


@transaction.atomic
def anular_liquidacion_empleado(liquidacion, *, usuario=None) -> Any:
    """Anula LiquidacionEmpleado (BORRADOR o APROBADA) y revierte egreso/asiento si aplicaba."""
    from apps.contabilidad.services import revertir_asiento
    from apps.rrhh.models import Empleado

    from .models import CuotaPrestamoNomina, LiquidacionEmpleado, PrestamoEmpleado

    liq = LiquidacionEmpleado.objects.select_for_update().get(pk=liquidacion.pk)
    if liq.estado not in ("BORRADOR", "APROBADA"):
        raise NominaDualError(f"No se puede anular una liquidación en estado {liq.estado}.")

    if liq.estado == "APROBADA":
        for cuota in CuotaPrestamoNomina.objects.select_for_update().filter(id_liquidacion=liq, estado="DESCONTADA"):
            pres = PrestamoEmpleado.objects.select_for_update().get(pk=cuota.id_prestamo_id)
            pres.saldo_pendiente = _q4(Decimal(str(pres.saldo_pendiente)) + Decimal(str(cuota.monto_cuota)))
            pres.cuotas_pagadas = max(0, int(pres.cuotas_pagadas) - 1)
            pres.estado = "ACTIVO"
            pres.save(update_fields=["saldo_pendiente", "cuotas_pagadas", "estado", "fecha_actualizacion"])
            cuota.estado = "ANULADA"
            cuota.save(update_fields=["estado", "fecha_actualizacion"])

        emp = Empleado.objects.select_for_update().get(pk=liq.id_empleado_id)
        emp.fecha_egreso = None
        emp.motivo_egreso = ""
        emp.estado_laboral = "ACTIVO"
        emp.activo = True
        emp.save(update_fields=["fecha_egreso", "motivo_egreso", "estado_laboral", "activo"])
        asiento_liq = liq.id_asiento_contable
        if asiento_liq is not None and asiento_liq.estado_asiento == "APROBADO":
            revertir_asiento(asiento_liq, usuario=usuario, motivo="Anulación de liquidación")

    liq.estado = "ANULADA"
    liq.save(update_fields=["estado", "fecha_actualizacion"])
    return liq
