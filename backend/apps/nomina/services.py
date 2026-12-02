"""Orquestación de nómina (Ola 5.2 + CTF-013).

Mapea entidades del ORM (Empleado, PeriodoNomina) a la entrada del motor de
cálculo PURO `calculo_lottt` y devuelve el resultado. La lógica monetaria vive
en `calculo_lottt` (sin I/O, testeable); aquí solo se extraen datos.

`procesar_proceso_nomina` es la orquestación completa del proceso (CTF-013):
calcula la nómina LOTTT de cada empleado activo, persiste `Nomina` +
`DetalleNomina`, totaliza el `ProcesoNomina` y genera el asiento contable
`NOMINA` (R-CODE-11) — todo dentro de UNA transacción atómica.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from django.db import transaction
from django.utils import timezone

from .calculo_lottt import EntradaNomina, ParametrosLOTTT, ResultadoNomina, calcular_nomina

logger = logging.getLogger(__name__)


class NominaProcesoError(Exception):
    """Error de negocio al procesar un proceso de nómina (→ 400 en la API)."""


# ── Parámetros por empresa (ParametroSistema) ────────────────────────────────
#
# Códigos en `configuracion_motor.ParametroSistema` (tipo_dato NUMERO salvo bool):
#   nomina.salario_minimo      → fallback de salario mensual si el empleado no
#                                tiene salario propio (decreto vigente)
#   nomina.cestaticket_mensual → bono de alimentación mensual por empleado
#   nomina.valor_ut            → valor de la Unidad Tributaria (ISLR)
#   nomina.aplica_islr         → "true"/"false": activa la retención de ISLR

PARAM_SALARIO_MINIMO = "nomina.salario_minimo"
PARAM_CESTATICKET = "nomina.cestaticket_mensual"
PARAM_VALOR_UT = "nomina.valor_ut"
PARAM_APLICA_ISLR = "nomina.aplica_islr"


def _leer_parametro(empresa: Any, codigo: str) -> str | None:
    from apps.configuracion_motor.services import obtener_parametro  # noqa: PLC0415

    return obtener_parametro(codigo, empresa=empresa, default=None)


def _parametro_decimal(empresa, codigo: str, default: Decimal) -> Decimal:
    valor = _leer_parametro(empresa, codigo)
    if valor is None:
        return default
    try:
        return Decimal(valor)
    except InvalidOperation:
        logger.warning("ParametroSistema %s inválido (%r) para empresa=%s; uso default", codigo, valor, empresa.pk)
        return default


@dataclass(frozen=True)
class ConfigNominaEmpresa:
    """Parámetros LOTTT actualizables por empresa (salario mínimo, UT, cestaticket)."""

    parametros: ParametrosLOTTT
    salario_minimo: Decimal
    cestaticket_mensual: Decimal


def config_nomina_de_empresa(empresa) -> ConfigNominaEmpresa:
    """Construye los parámetros LOTTT de la empresa desde `ParametroSistema`.

    Los defaults del motor (`ParametrosLOTTT`) aplican cuando el parámetro no
    está configurado; así salario mínimo, UT y cestaticket se actualizan por
    decreto sin tocar código (Plan Maestro §6.2).
    """
    defaults = ParametrosLOTTT()
    valor_ut = _parametro_decimal(empresa, PARAM_VALOR_UT, defaults.valor_ut)
    aplica_islr_raw = _leer_parametro(empresa, PARAM_APLICA_ISLR)
    aplica_islr = (
        defaults.aplica_islr
        if aplica_islr_raw is None
        else aplica_islr_raw.lower() in ("true", "1", "si", "sí", "yes")
    )
    return ConfigNominaEmpresa(
        parametros=ParametrosLOTTT(valor_ut=valor_ut, aplica_islr=aplica_islr),
        salario_minimo=_parametro_decimal(empresa, PARAM_SALARIO_MINIMO, Decimal("0")),
        cestaticket_mensual=_parametro_decimal(empresa, PARAM_CESTATICKET, Decimal("0")),
    )


def _salario_mensual(empleado) -> Decimal:
    """Lee el salario mensual del empleado de forma defensiva (varios nombres
    posibles según evolucione el modelo de rrhh; `documento_json` como puente
    mientras rrhh.Empleado no tiene campo de salario propio)."""
    for attr in ("salario_mensual", "sueldo_base", "salario_base", "salario"):
        val = getattr(empleado, attr, None)
        if val is not None:
            return Decimal(str(val))
    doc = getattr(empleado, "documento_json", None)
    if isinstance(doc, dict):
        for key in ("salario_mensual", "sueldo_base", "salario_base", "salario"):
            if doc.get(key) is not None:
                try:
                    return Decimal(str(doc[key]))
                except InvalidOperation:
                    logger.warning("documento_json.%s inválido para empleado=%s", key, empleado.pk)
    return Decimal("0")


def _antiguedad_anios(empleado, periodo) -> int:
    fecha_ingreso = getattr(empleado, "fecha_ingreso", None)
    fecha_corte = getattr(periodo, "fecha_fin", None) or getattr(periodo, "fecha_pago", None)
    if not fecha_ingreso or not fecha_corte:
        return 0
    return max((fecha_corte - fecha_ingreso).days // 365, 0)


def entrada_desde_empleado(
    empleado,
    periodo,
    *,
    dias_trabajados: int = 30,
    horas_extra_diurnas: Decimal = Decimal("0"),
    horas_extra_nocturnas: Decimal = Decimal("0"),
    horas_nocturnas: Decimal = Decimal("0"),
    cestaticket_mensual: Decimal = Decimal("0"),
    otras_asignaciones: Decimal = Decimal("0"),
    otras_deducciones: Decimal = Decimal("0"),
) -> EntradaNomina:
    return EntradaNomina(
        salario_mensual=_salario_mensual(empleado),
        dias_trabajados=dias_trabajados,
        horas_extra_diurnas=horas_extra_diurnas,
        horas_extra_nocturnas=horas_extra_nocturnas,
        horas_nocturnas=horas_nocturnas,
        antiguedad_anios=_antiguedad_anios(empleado, periodo),
        cestaticket_mensual=cestaticket_mensual,
        otras_asignaciones=otras_asignaciones,
        otras_deducciones=otras_deducciones,
    )


def calcular_nomina_empleado(
    empleado,
    periodo,
    *,
    parametros: ParametrosLOTTT | None = None,
    **kwargs,
) -> ResultadoNomina:
    """Calcula la nómina LOTTT de un empleado para un período (Decimal end-to-end)."""
    entrada = entrada_desde_empleado(empleado, periodo, **kwargs)
    return calcular_nomina(entrada, parametros)


# ── Procesamiento del proceso de nómina (CTF-013) ────────────────────────────
#
# Conceptos estándar que el proceso materializa como DetalleNomina. Se crean
# con get_or_create por empresa (idempotente, multi-tenant).
CONCEPTOS_LOTTT = {
    # codigo: (nombre, tipo_concepto, categoria, campo de ResultadoNomina)
    "SUELDO": ("Sueldo del período", "DEVENGADO", "SUELDO_BASE", "salario_periodo"),
    "HED": ("Horas extra diurnas (50%)", "DEVENGADO", "HORAS_EXTRAS", "monto_horas_extra_diurnas"),
    "HEN": ("Horas extra nocturnas (100%)", "DEVENGADO", "HORAS_EXTRAS", "monto_horas_extra_nocturnas"),
    "BONO_NOCT": ("Bono nocturno (30%)", "DEVENGADO", "BONO", "monto_bono_nocturno"),
    "OTRAS_ASIG": ("Otras asignaciones", "DEVENGADO", "OTROS", "otras_asignaciones"),
    "CESTATICKET": ("Cestaticket / bono de alimentación", "DEVENGADO", "OTROS", "cestaticket"),
    "SSO": ("Retención SSO (4%)", "DEDUCCION", "SEGURO_SOCIAL", "sso"),
    "FAOV": ("Retención FAOV (1%)", "DEDUCCION", "OTROS", "faov"),
    "RPE": ("Retención RPE / paro forzoso (0.5%)", "DEDUCCION", "OTROS", "rpe"),
    "ISLR": ("Retención ISLR", "DEDUCCION", "IMPUESTO_RENTA", "islr"),
    "OTRAS_DED": ("Otras deducciones", "DEDUCCION", "OTROS", "otras_deducciones"),
    "AP_SSO": ("Aporte patronal SSO (9%)", "APORTE_PATRONAL", "SEGURO_SOCIAL", "aporte_patronal_sso"),
    "AP_FAOV": ("Aporte patronal FAOV (2%)", "APORTE_PATRONAL", "OTROS", "aporte_patronal_faov"),
    "AP_INCES": ("Aporte patronal INCES (2%)", "APORTE_PATRONAL", "OTROS", "aporte_patronal_inces"),
    "AP_RPE": ("Aporte patronal RPE (2%)", "APORTE_PATRONAL", "OTROS", "aporte_patronal_rpe"),
}

_CAMPOS_DATOS_EMPLEADO = (
    "dias_trabajados",
    "horas_extra_diurnas",
    "horas_extra_nocturnas",
    "horas_nocturnas",
    "otras_asignaciones",
    "otras_deducciones",
    "salario_mensual",
)


def _conceptos_de_empresa(empresa) -> dict:
    """Garantiza los ConceptoNomina estándar de la empresa (idempotente)."""
    from .models import ConceptoNomina  # noqa: PLC0415

    conceptos = {}
    for codigo, (nombre, tipo, categoria, _campo) in CONCEPTOS_LOTTT.items():
        concepto, _ = ConceptoNomina.objects.get_or_create(
            id_empresa=empresa,
            codigo_concepto=codigo,
            defaults={"nombre_concepto": nombre, "tipo_concepto": tipo, "categoria": categoria},
        )
        conceptos[codigo] = concepto
    return conceptos


def _datos_de_empleado(datos_empleados: dict | None, empleado) -> dict:
    """Extrae y valida los datos variables (horas extra, días…) de un empleado.

    `datos_empleados` viene del request: {"<id_empleado>": {"horas_extra_diurnas": "4", ...}}.
    """
    if not datos_empleados:
        return {}
    crudo = datos_empleados.get(str(empleado.pk)) or {}
    if not isinstance(crudo, dict):
        raise NominaProcesoError(f"Datos inválidos para el empleado {empleado.pk}: se esperaba un objeto.")
    datos: dict = {}
    for campo in _CAMPOS_DATOS_EMPLEADO:
        if campo not in crudo:
            continue
        try:
            if campo == "dias_trabajados":
                datos[campo] = int(crudo[campo])
            else:
                datos[campo] = Decimal(str(crudo[campo]))
        except (InvalidOperation, TypeError, ValueError):
            raise NominaProcesoError(
                f"Valor inválido en '{campo}' para el empleado {empleado.pk}: {crudo[campo]!r}"
            ) from None
    desconocidos = set(crudo) - set(_CAMPOS_DATOS_EMPLEADO)
    if desconocidos:
        raise NominaProcesoError(
            f"Campos no soportados para el empleado {empleado.pk}: {sorted(desconocidos)}. "
            f"Soportados: {sorted(_CAMPOS_DATOS_EMPLEADO)}"
        )
    return datos


@transaction.atomic
def procesar_proceso_nomina(proceso, datos_empleados: dict | None = None, usuario=None):
    """Procesa un ProcesoNomina completo (CTF-013, TEST-5 nómina). Atómico.

    Para cada empleado activo de la empresa: calcula la nómina LOTTT (motor puro
    `calculo_lottt` con parámetros de `ParametroSistema`), crea `Nomina` +
    `DetalleNomina`, totaliza el proceso y genera el asiento contable `NOMINA`
    (R-CODE-11, monto = total neto a pagar) en la MISMA transacción. Cualquier
    fallo (empleado sin salario, datos inválidos, asiento con contabilidad
    activa sin mapeo) revierte TODO el proceso.

    Contrato de re-proceso: solo procesa procesos en estado EN_PROCESO. Un
    proceso COMPLETADO/APROBADO/CANCELADO devuelve error (la API responde 400);
    para recalcular se cancela y se crea un proceso nuevo — no se regeneran
    recibos en sitio (los recibos emitidos son inmutables).

    Returns:
        (proceso actualizado, asiento|None, advertencia_asiento|None)
    """
    from apps.contabilidad.services import generar_asiento_o_fallar  # noqa: PLC0415
    from apps.localizacion.services import get_localizacion  # noqa: PLC0415
    from apps.rrhh.models import Empleado  # noqa: PLC0415

    from .calculo_lottt import q  # noqa: PLC0415
    from .models import DetalleNomina, Nomina, ProcesoNomina  # noqa: PLC0415

    # Lock del proceso: evita doble procesamiento concurrente del mismo proceso.
    proceso = (
        ProcesoNomina.objects.select_for_update().select_related("id_empresa", "id_periodo_nomina").get(pk=proceso.pk)
    )
    if proceso.estado != "EN_PROCESO":
        raise NominaProcesoError(
            f"El proceso está en estado {proceso.estado}; solo se procesan procesos EN_PROCESO. "
            "Para recalcular, cancele este proceso y cree uno nuevo."
        )

    empresa = proceso.id_empresa
    periodo = proceso.id_periodo_nomina
    empleados = list(Empleado.objects.filter(empresa=empresa, activo=True).order_by("apellido", "nombre"))
    if not empleados:
        raise NominaProcesoError("La empresa no tiene empleados activos para procesar.")

    config = config_nomina_de_empresa(empresa)
    conceptos = _conceptos_de_empresa(empresa)
    calc_nomina = get_localizacion(empresa, default_pais="VE")["CalculadoraNomina"]
    ahora = timezone.now()

    total_devengado = Decimal("0")
    total_deducciones = Decimal("0")
    total_neto = Decimal("0")

    for empleado in empleados:
        datos = _datos_de_empleado(datos_empleados, empleado)
        salario = datos.pop("salario_mensual", None) or _salario_mensual(empleado) or config.salario_minimo
        if salario <= 0:
            raise NominaProcesoError(
                f"El empleado {empleado.nombre} {empleado.apellido} ({empleado.cedula}) no tiene salario "
                f"definido y no hay parámetro '{PARAM_SALARIO_MINIMO}' configurado para la empresa."
            )
        dias_trabajados = int(datos.get("dias_trabajados", 30))
        horas_extras = q(
            Decimal(str(datos.get("horas_extra_diurnas", Decimal("0"))))
            + Decimal(str(datos.get("horas_extra_nocturnas", Decimal("0"))))
        )
        resultado = calc_nomina.calcular(
            empleado=empleado,
            periodo=periodo,
            empresa=empresa,
            contexto={
                "salario_mensual": salario,
                "antiguedad_anios": _antiguedad_anios(empleado, periodo),
                "cestaticket_mensual": config.cestaticket_mensual,
                "parametros": config.parametros,
                "datos": datos,
            },
        )

        total_asignaciones_emp = resultado["total_asignaciones"]
        total_deducciones_emp = resultado["total_deducciones"]
        neto_pagar_emp = resultado["neto_pagar"]

        nomina = Nomina.objects.create(
            id_proceso_nomina=proceso,
            id_empleado=empleado,
            sueldo_base=salario,
            total_devengado=total_asignaciones_emp,
            total_deducciones=total_deducciones_emp,
            total_neto=neto_pagar_emp,
            dias_trabajados=dias_trabajados,
            horas_extras=horas_extras,
            estado="CALCULADA",
            fecha_calculo=ahora,
        )
        detalles = []
        for codigo, (_n, _t, _c, campo) in CONCEPTOS_LOTTT.items():
            monto = resultado[campo]
            if monto == 0 and codigo != "SUELDO":
                continue  # solo líneas con monto (el sueldo siempre se registra)
            detalles.append(
                DetalleNomina(
                    id_nomina=nomina,
                    id_concepto_nomina=conceptos[codigo],
                    cantidad=Decimal("1"),
                    valor_unitario=monto,
                    valor_total=monto,
                )
            )
        DetalleNomina.objects.bulk_create(detalles)

        total_devengado += total_asignaciones_emp
        total_deducciones += total_deducciones_emp
        total_neto += neto_pagar_emp

    proceso.total_empleados = len(empleados)
    proceso.total_devengado = total_devengado
    proceso.total_deducciones = total_deducciones
    proceso.total_neto = total_neto
    proceso.estado = "COMPLETADO"
    proceso.fecha_proceso = ahora
    proceso.save()

    # R-CODE-11: asiento contable en la MISMA transacción. Si la empresa exige
    # contabilidad y falta el mapeo NOMINA, AsientoError revienta y revierte todo.
    asiento, advertencia = generar_asiento_o_fallar("NOMINA", proceso, empresa, monto=total_neto, usuario=usuario)

    logger.info(
        "nomina.procesar | proceso=%s | empresa=%s | empleados=%d | neto=%s | asiento=%s",
        proceso.numero_proceso,
        empresa.pk,
        len(empleados),
        total_neto,
        getattr(asiento, "numero_asiento", None),
    )
    return proceso, asiento, advertencia


def _parse_int_param(params: dict[str, Any], key: str, default: int) -> int:
    raw = params.get(key)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except (TypeError, ValueError) as exc:
        raise NominaProcesoError(f"Parámetro '{key}' inválido: {raw!r}.") from exc


def _calcular_extrasalarial_empleado(
    *,
    proceso,
    empleado,
    sal_mensual: Decimal,
    params: dict[str, Any],
    config: ConfigNominaEmpresa,
) -> tuple[date, int, Decimal, Decimal, Decimal, str]:
    from .calculo_lottt import q  # noqa: PLC0415
    from .services_dual import NominaDualError, simular_liquidacion_lottt  # noqa: PLC0415

    fecha_corte: date = proceso.fecha_corte
    sal_diario = (sal_mensual / Decimal("30")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    tipo = proceso.tipo_proceso

    if tipo == "AGUINALDO":
        dias_ut = _parse_int_param(params, "dias_utilidades", config.parametros.dias_utilidades_anuales)
        if dias_ut < 15 or dias_ut > 120:
            raise NominaProcesoError("Los días de utilidades (AGUINALDO) deben estar entre 15 y 120.")
        p_ini = max(empleado.fecha_ingreso, date(fecha_corte.year, 1, 1))
        dias_lab = min(365, max(1, (fecha_corte - p_ini).days + 1))
        bruto = q(sal_diario * Decimal(dias_ut) * Decimal(dias_lab) / Decimal("365"))
        return p_ini, dias_lab, bruto, Decimal("0.00"), bruto, f"Utilidades {dias_ut}d ({dias_lab}/365d)"

    if tipo == "VACACIONES":
        anios = max((fecha_corte - empleado.fecha_ingreso).days // 365, 0)
        dias_vac = _parse_int_param(params, "dias_vacaciones", 15 + min(15, anios))
        if dias_vac <= 0:
            raise NominaProcesoError("Los días de vacaciones deben ser mayores que cero.")
        dias_bono = 15 + min(15, anios)
        bruto = q(sal_diario * Decimal(dias_vac + dias_bono))
        dias_lab = max(1, (fecha_corte - empleado.fecha_ingreso).days)
        return (
            empleado.fecha_ingreso,
            dias_lab,
            bruto,
            Decimal("0.00"),
            bruto,
            (f"Vacaciones {dias_vac}d + Bono Vacacional {dias_bono}d LOTTT"),
        )

    if tipo in {"PRESTACIONES", "LIQUIDACION"}:
        dias_vac_pend = _parse_int_param(params, "dias_vacaciones_pendientes", 0)
        if dias_vac_pend < 0:
            raise NominaProcesoError("'dias_vacaciones_pendientes' no puede ser negativo.")
        despido = bool(params.get("despido_injustificado", False))
        try:
            sim = simular_liquidacion_lottt(
                empleado=empleado,
                salario_mensual_integral=sal_mensual,
                fecha_egreso=fecha_corte,
                dias_vacaciones_pendientes=dias_vac_pend,
                despido_injustificado=despido,
                empresa=proceso.id_empresa,
            )
        except NominaDualError as exc:
            raise NominaProcesoError(str(exc)) from exc
        if tipo == "PRESTACIONES":
            bruto = q(sim["prestaciones_aplicadas"])
            return (
                empleado.fecha_ingreso,
                int(sim["dias_servicio"]),
                bruto,
                Decimal("0.00"),
                bruto,
                f"Prestaciones Art. 142 ({sim['regimen_aplicado']})",
            )
        bruto = q(sim["total_bruto"])
        ded = q(sim["deduccion_prestamos_pendientes"])
        neto = q(sim["neto_liquidacion"])
        return (
            empleado.fecha_ingreso,
            int(sim["dias_servicio"]),
            bruto,
            ded,
            neto,
            f"Liquidación Art. 142 ({sim['regimen_aplicado']})",
        )

    if tipo == "BONO_ESPECIAL":
        raw_bono = params.get("monto_bono")
        if raw_bono is not None and raw_bono != "":
            try:
                bruto = q(Decimal(str(raw_bono)))
            except InvalidOperation as exc:
                raise NominaProcesoError(f"Monto de bono inválido: {raw_bono!r}.") from exc
        else:
            bruto = q(sal_diario * Decimal("15"))
        if bruto <= 0:
            raise NominaProcesoError("El monto del bono especial debe ser mayor a cero.")
        p_ini = date(fecha_corte.year, fecha_corte.month, 1)
        return p_ini, 30, bruto, Decimal("0.00"), bruto, "Bono especial"

    raise NominaProcesoError(f"Tipo de proceso extrasalarial no soportado: {tipo!r}.")


@transaction.atomic
def procesar_proceso_nomina_extrasalarial(proceso, *, params: dict[str, Any] | None = None, usuario=None):
    """Calcula nómina extrasalarial LOTTT real (utilidades/vacaciones/Art. 142/liquidación) y contabiliza."""
    from apps.contabilidad.services import generar_asiento_o_fallar  # noqa: PLC0415
    from apps.rrhh.models import Empleado  # noqa: PLC0415

    from .models import FichaSalarialDual, NominaExtrasalarial, ProcesoNominaExtrasalarial  # noqa: PLC0415

    proceso = ProcesoNominaExtrasalarial.objects.select_for_update().select_related("id_empresa").get(pk=proceso.pk)
    if proceso.estado != "EN_PROCESO":
        raise NominaProcesoError("El proceso ya ha sido completado o cancelado")

    empresa = proceso.id_empresa
    empleados = list(Empleado.objects.filter(empresa=empresa, activo=True).order_by("apellido", "nombre"))
    if not empleados:
        raise NominaProcesoError("La empresa no tiene empleados activos para procesar.")

    config = config_nomina_de_empresa(empresa)
    fichas_map = {str(f.id_empleado_id): f for f in FichaSalarialDual.objects.filter(id_empresa=empresa, activo=True)}
    parametros = params or {}
    ahora = timezone.now()
    NominaExtrasalarial.objects.filter(id_proceso_extrasalarial=proceso).delete()

    registros: list[NominaExtrasalarial] = []
    total_monto = Decimal("0.00")

    for empleado in empleados:
        if empleado.fecha_ingreso > proceso.fecha_corte:
            continue
        ficha = fichas_map.get(str(empleado.pk))
        sal_ficha = Decimal(str(ficha.salario_base_formal_ves)) if ficha is not None else Decimal("0")
        sal_mensual = sal_ficha if sal_ficha > 0 else (_salario_mensual(empleado) or config.salario_minimo)
        if sal_mensual <= 0:
            raise NominaProcesoError(
                f"El empleado {empleado.nombre} {empleado.apellido} ({empleado.cedula}) no tiene salario configurado."
            )
        p_ini, dias_lab, bruto, ded, neto, obs = _calcular_extrasalarial_empleado(
            proceso=proceso,
            empleado=empleado,
            sal_mensual=sal_mensual,
            params=parametros,
            config=config,
        )
        registros.append(
            NominaExtrasalarial(
                id_proceso_extrasalarial=proceso,
                id_empleado=empleado,
                periodo_inicio=p_ini,
                periodo_fin=proceso.fecha_corte,
                salario_promedio=sal_mensual,
                dias_laborados=dias_lab,
                monto_calculado=bruto,
                deducciones=ded,
                monto_neto=neto,
                estado="CALCULADA",
                fecha_calculo=ahora,
                observaciones=obs,
            )
        )
        total_monto += neto

    if not registros:
        raise NominaProcesoError("Ningún empleado activo cumple con fecha de ingreso previa a la fecha de corte.")

    NominaExtrasalarial.objects.bulk_create(registros)
    proceso.total_empleados = len(registros)
    proceso.total_monto = total_monto
    proceso.estado = "COMPLETADO"
    proceso.fecha_proceso = ahora
    proceso.save()

    if total_monto > 0:
        asiento, advertencia = generar_asiento_o_fallar("NOMINA", proceso, empresa, monto=total_monto, usuario=usuario)
    else:
        asiento, advertencia = None, None
    return proceso, asiento, advertencia
