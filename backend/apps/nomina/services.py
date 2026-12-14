"""Orquestación de nómina (Ola 5.2 + CTF-013 + Plan 11 Ola 2E).

Mapea entidades del ORM (Empleado, PeriodoNomina) a la entrada del motor de
cálculo PURO ``calculo_lottt`` y devuelve el resultado. La lógica monetaria vive
en ``calculo_lottt`` (sin I/O, testeable); aquí se orquestan DB, fórmulas AST,
asientos contables compuestos (con conversión VES <-> USD exacta) y pagos bancarios.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from django.db import transaction
from django.utils import timezone

from .calculo_lottt import (
    EntradaNomina,
    ParametrosLOTTT,
    ResultadoNomina,
    calcular_nomina,
    calcular_salario_normal_e_integral,
    q,
)
from .formula_ast import FormulaInvalidaError, evaluar_formula_nomina

logger = logging.getLogger(__name__)


class NominaProcesoError(Exception):
    """Error de negocio al procesar, aprobar, anular o pagar un proceso de nómina (→ 400 en la API)."""


PARAM_SALARIO_MINIMO = "nomina.salario_minimo"
PARAM_CESTATICKET = "nomina.cestaticket_mensual"
PARAM_VALOR_UT = "nomina.valor_ut"
PARAM_APLICA_ISLR = "nomina.aplica_islr"
PARAM_DIAS_UTILIDADES = "nomina.dias_utilidades_anuales"

_DUAL_ONLY_CODES = frozenset({"BONO_GERENCIAL", "BONO_FIJO_GER", "PRESTAMO_DED", "AP_LOPCYMAT"})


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
    """Parámetros LOTTT actualizables por empresa (salario mínimo, UT, cestaticket, utilidades)."""

    parametros: ParametrosLOTTT
    salario_minimo: Decimal
    cestaticket_mensual: Decimal


def config_nomina_de_empresa(empresa) -> ConfigNominaEmpresa:
    """Construye los parámetros laborales de la empresa vía ``get_localizacion`` + ``ParametroSistema``."""
    from apps.localizacion.services import get_localizacion  # noqa: PLC0415

    perfil = get_localizacion(empresa, default_pais="VE")["CalculadoraNomina"].perfil_reglas()
    defaults = ParametrosLOTTT.desde_perfil(perfil)
    valor_ut = _parametro_decimal(empresa, PARAM_VALOR_UT, defaults.valor_ut)
    dias_ut_dec = _parametro_decimal(empresa, PARAM_DIAS_UTILIDADES, Decimal(defaults.dias_utilidades_anuales))
    min_ut = 15 if perfil.es_lottt else 0
    dias_ut = max(min_ut, min(120, int(dias_ut_dec)))
    aplica_islr_raw = _leer_parametro(empresa, PARAM_APLICA_ISLR)
    aplica_islr = (
        defaults.aplica_islr
        if aplica_islr_raw is None
        else aplica_islr_raw.lower() in ("true", "1", "si", "sí", "yes")
    )
    return ConfigNominaEmpresa(
        parametros=ParametrosLOTTT.desde_perfil(
            perfil,
            valor_ut=valor_ut,
            aplica_islr=aplica_islr,
            dias_utilidades_anuales=dias_ut,
            incluir_alicuotas_salario_integral=perfil.incluir_alicuotas_salario_integral,
        ),
        salario_minimo=_parametro_decimal(empresa, PARAM_SALARIO_MINIMO, Decimal("0")),
        cestaticket_mensual=_parametro_decimal(empresa, PARAM_CESTATICKET, Decimal("0")),
    )


def _salario_mensual(empleado) -> Decimal:
    """Lee el salario mensual del empleado (campo directo en Empleado o fallback en documento_json)."""
    for attr in ("salario_mensual", "sueldo_base", "salario_base", "salario"):
        val = getattr(empleado, attr, None)
        if val is not None and Decimal(str(val)) > 0:
            return Decimal(str(val))
    doc = getattr(empleado, "documento_json", None)
    if isinstance(doc, dict):
        for key in ("salario_mensual", "sueldo_base", "salario_base", "salario"):
            if doc.get(key) is not None and str(doc[key]).strip() != "":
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
    horas_extras_feriado: Decimal = Decimal("0"),
    minutos_tardanza: int = 0,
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
        horas_extras_feriado=horas_extras_feriado,
        minutos_tardanza=minutos_tardanza,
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


CONCEPTOS_LOTTT = {
    "SUELDO": ("Sueldo del período", "DEVENGADO", "SUELDO_BASE", "salario_periodo"),
    "HED": ("Horas extra diurnas (50%)", "DEVENGADO", "HORAS_EXTRAS", "monto_horas_extra_diurnas"),
    "HEN": ("Horas extra nocturnas (100%)", "DEVENGADO", "HORAS_EXTRAS", "monto_horas_extra_nocturnas"),
    "BONO_NOCT": ("Bono nocturno (30%)", "DEVENGADO", "BONO", "monto_bono_nocturno"),
    "HEF": ("Trabajo en feriado / descanso (150%)", "DEVENGADO", "HORAS_EXTRAS", "monto_horas_feriado"),
    "OTRAS_ASIG": ("Otras asignaciones", "DEVENGADO", "OTROS", "otras_asignaciones"),
    "CESTATICKET": ("Cestaticket / bono de alimentación", "DEVENGADO", "OTROS", "cestaticket"),
    "SSO": ("Retención SSO (4%)", "DEDUCCION", "SEGURO_SOCIAL", "sso"),
    "FAOV": ("Retención FAOV (1%)", "DEDUCCION", "OTROS", "faov"),
    "RPE": ("Retención RPE / paro forzoso (0.5%)", "DEDUCCION", "OTROS", "rpe"),
    "ISLR": ("Retención ISLR", "DEDUCCION", "IMPUESTO_RENTA", "islr"),
    "TARDANZA": ("Descuento por tardanzas", "DEDUCCION", "OTROS", "descuento_tardanzas"),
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
    "horas_extras_feriado",
    "minutos_tardanza",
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


def _conceptos_formula_activos(empresa) -> list[Any]:
    """Devuelve ConceptoNomina activos propios de la empresa que poseen formula_calculo."""
    from .models import ConceptoNomina  # noqa: PLC0415

    codigos_std = set(CONCEPTOS_LOTTT) | _DUAL_ONLY_CODES
    return list(
        ConceptoNomina.objects.filter(id_empresa=empresa, activo=True)
        .exclude(codigo_concepto__in=codigos_std)
        .exclude(formula_calculo__isnull=True)
        .exclude(formula_calculo="")
        .order_by("codigo_concepto")
    )


def evaluar_conceptos_formula_empleado(
    *,
    conceptos_formula: list[Any],
    variables: dict[str, Any],
) -> tuple[list[tuple[Any, Decimal]], Decimal, Decimal]:
    """Evalúa conceptos con formula_calculo vía AST seguro. Retorna (lineas, dev_extra, ded_extra)."""
    lineas: list[tuple[Any, Decimal]] = []
    dev_extra = Decimal("0.00")
    ded_extra = Decimal("0.00")
    for conc in conceptos_formula:
        try:
            monto = evaluar_formula_nomina(conc.formula_calculo, variables)
        except (FormulaInvalidaError, InvalidOperation, ArithmeticError, OverflowError) as exc:
            raise NominaProcesoError(
                f"Fórmula inválida o fuera de rango en el concepto {conc.codigo_concepto}."
            ) from exc
        if monto <= 0:
            continue
        lineas.append((conc, monto))
        if conc.tipo_concepto == "DEVENGADO":
            dev_extra += monto
        elif conc.tipo_concepto == "DEDUCCION":
            ded_extra += monto
    return lineas, q(dev_extra), q(ded_extra)


def _datos_de_empleado(datos_empleados: dict | None, empleado) -> dict:
    """Extrae y valida los datos variables (horas extra, días…) de un empleado."""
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
            if campo in ("dias_trabajados", "minutos_tardanza"):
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
    """Procesa un ProcesoNomina completo (CTF-013, TEST-5 nómina). Atómico."""
    from apps.localizacion.services import get_localizacion  # noqa: PLC0415
    from apps.rrhh.models import Empleado  # noqa: PLC0415

    from .models import DetalleNomina, Nomina, ProcesoNomina  # noqa: PLC0415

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
    conceptos_formula = _conceptos_formula_activos(empresa)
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
        antiguedad = _antiguedad_anios(empleado, periodo)
        horas_extras = q(
            Decimal(str(datos.get("horas_extra_diurnas", Decimal("0"))))
            + Decimal(str(datos.get("horas_extra_nocturnas", Decimal("0"))))
            + Decimal(str(datos.get("horas_extras_feriado", Decimal("0"))))
        )
        resultado = calc_nomina.calcular(
            empleado=empleado,
            periodo=periodo,
            empresa=empresa,
            contexto={
                "salario_mensual": salario,
                "antiguedad_anios": antiguedad,
                "cestaticket_mensual": config.cestaticket_mensual,
                "parametros": config.parametros,
                "datos": datos,
            },
        )

        total_asignaciones_emp = resultado["total_asignaciones"]
        total_deducciones_emp = resultado["total_deducciones"]
        neto_pagar_emp = resultado["neto_pagar"]

        extra_lineas: list[tuple[Any, Decimal]] = []
        if conceptos_formula:
            desglose = calcular_salario_normal_e_integral(
                salario, antiguedad_anios=antiguedad, params=config.parametros
            )
            vars_ast = {
                "salario_base": salario,
                "salario_normal": desglose.salario_normal_mensual,
                "salario_integral": desglose.salario_integral_mensual,
                "salario_diario": desglose.salario_normal_diario,
                "valor_hora": (salario / config.parametros.horas_jornada_mensual).quantize(
                    Decimal("0.0001"), rounding=ROUND_HALF_UP
                ),
                "dias_trabajados": Decimal(dias_trabajados),
                "horas_trabajadas": Decimal(dias_trabajados) * Decimal("8"),
                "horas_extra_diurnas": Decimal(str(datos.get("horas_extra_diurnas", "0"))),
                "horas_extra_nocturnas": Decimal(str(datos.get("horas_extra_nocturnas", "0"))),
                "horas_nocturnas": Decimal(str(datos.get("horas_nocturnas", "0"))),
                "horas_feriado": Decimal(str(datos.get("horas_extras_feriado", "0"))),
                "minutos_tardanza": Decimal(datos.get("minutos_tardanza", 0)),
                "ausencias": Decimal("0"),
                "antiguedad_anios": Decimal(antiguedad),
                "cestaticket": config.cestaticket_mensual,
                "total_devengado": total_asignaciones_emp,
                "tasa_bcv": Decimal("1"),
            }
            extra_lineas, dev_x, ded_x = evaluar_conceptos_formula_empleado(
                conceptos_formula=conceptos_formula, variables=vars_ast
            )
            total_asignaciones_emp = q(total_asignaciones_emp + dev_x)
            total_deducciones_emp = q(total_deducciones_emp + ded_x)
            neto_pagar_emp = max(Decimal("0.00"), q(total_asignaciones_emp - total_deducciones_emp))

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
            monto = resultado.get(campo, Decimal("0"))
            if monto == 0 and codigo != "SUELDO":
                continue
            detalles.append(
                DetalleNomina(
                    id_nomina=nomina,
                    id_concepto_nomina=conceptos[codigo],
                    cantidad=Decimal("1"),
                    valor_unitario=monto,
                    valor_total=monto,
                )
            )
        for conc_x, monto_x in extra_lineas:
            detalles.append(
                DetalleNomina(
                    id_nomina=nomina,
                    id_concepto_nomina=conc_x,
                    cantidad=Decimal("1"),
                    valor_unitario=monto_x,
                    valor_total=monto_x,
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

    from apps.contabilidad.services import convertir_a_moneda_base_empresa, generar_asiento_o_fallar  # noqa: PLC0415

    tasa_proc = Decimal(str(proceso.tasa_cambio_aplicada or "0"))
    mon_origen_nom = (
        getattr(empresa, "id_moneda_pais", None)
        if tasa_proc > Decimal("1")
        else getattr(empresa, "id_moneda_base", None)
    )
    monto_preliminar_base = convertir_a_moneda_base_empresa(
        total_neto,
        mon_origen_nom,
        empresa,
        tasa_documento=tasa_proc if tasa_proc > Decimal("1") else None,
        fecha=periodo.fecha_fin,
    )
    asiento, advertencia = generar_asiento_o_fallar(
        "NOMINA", proceso, empresa, monto=monto_preliminar_base, usuario=usuario
    )
    if asiento is not None:
        if asiento.estado_asiento == "APROBADO":
            asiento.estado_asiento = "BORRADOR"
            asiento.save(update_fields=["estado_asiento"])
        proceso.id_asiento_contable = asiento
        proceso.save(update_fields=["id_asiento_contable"])

    logger.info(
        "nomina.procesar | proceso=%s | empresa=%s | empleados=%d | neto=%s | asiento=%s",
        proceso.numero_proceso,
        empresa.pk,
        len(empleados),
        total_neto,
        getattr(asiento, "numero_asiento", None),
    )
    return proceso, asiento, advertencia


# ── Contabilización compuesta VES <-> USD, Aprobación, Anulación y Pago ───────


def _resolver_tasa_bcv_opcional(empresa, fecha_ref: date) -> Decimal | None:
    from apps.finanzas.services_trimonetario import TasaCambioError, obtener_tasa_por_tipo  # noqa: PLC0415

    moneda_base = getattr(empresa, "id_moneda_base", None)
    moneda_pais = getattr(empresa, "id_moneda_pais", None)
    if moneda_base is None or moneda_pais is None or moneda_base.pk == moneda_pais.pk:
        return None
    try:
        tasa_obj = obtener_tasa_por_tipo(
            moneda_base, moneda_pais, empresa=empresa, solo_oficial_fiscal=True, fecha=fecha_ref
        )
        if tasa_obj is not None and Decimal(str(tasa_obj.valor_tasa)) > 0:
            return Decimal(str(tasa_obj.valor_tasa))
    except TasaCambioError:
        return None
    return None


def _buscar_cuenta_imputable(empresa, codigos: tuple[str, ...]) -> Any | None:
    from apps.contabilidad.models import PlanCuentas  # noqa: PLC0415

    for cod in codigos:
        cta = PlanCuentas.objects.filter(id_empresa=empresa, codigo_cuenta=cod, activo=True, es_imputable=True).first()
        if cta is not None:
            return cta
    return None


def _construir_linea_trimonetaria(
    *,
    cuenta: Any,
    lado: str,
    monto_proceso: Decimal,
    descripcion: str,
    en_moneda_pais: bool,
    en_moneda_base_con_pais: bool,
    tasa_bcv: Decimal | None,
) -> dict[str, Any] | None:
    monto_q = q(monto_proceso)
    if monto_q <= 0:
        return None
    cero = Decimal("0.00")

    if en_moneda_pais and tasa_bcv is not None and tasa_bcv > 0:
        monto_pais = monto_q
        monto_base = q(monto_pais / tasa_bcv)
        if monto_base <= 0:
            return None
        return {
            "cuenta": cuenta,
            "debe": monto_base if lado == "DEBE" else cero,
            "haber": monto_base if lado == "HABER" else cero,
            "debe_base": monto_base if lado == "DEBE" else cero,
            "haber_base": monto_base if lado == "HABER" else cero,
            "debe_pais": monto_pais if lado == "DEBE" else cero,
            "haber_pais": monto_pais if lado == "HABER" else cero,
            "tasa_bcv_aplicada": tasa_bcv,
            "descripcion_detalle": descripcion,
        }

    if en_moneda_base_con_pais and tasa_bcv is not None and tasa_bcv > 0:
        monto_base = monto_q
        monto_pais = q(monto_base * tasa_bcv)
        return {
            "cuenta": cuenta,
            "debe": monto_base if lado == "DEBE" else cero,
            "haber": monto_base if lado == "HABER" else cero,
            "debe_base": monto_base if lado == "DEBE" else cero,
            "haber_base": monto_base if lado == "HABER" else cero,
            "debe_pais": monto_pais if lado == "DEBE" else cero,
            "haber_pais": monto_pais if lado == "HABER" else cero,
            "tasa_bcv_aplicada": tasa_bcv,
            "descripcion_detalle": descripcion,
        }

    return {
        "cuenta": cuenta,
        "debe": monto_q if lado == "DEBE" else cero,
        "haber": monto_q if lado == "HABER" else cero,
        "descripcion_detalle": descripcion,
    }


def contabilizar_proceso_nomina_compuesto(
    proceso,
    *,
    usuario=None,
    aprobar: bool = False,
    tasa_bcv_override: Decimal | None = None,
) -> tuple[Any | None, str | None]:
    """Genera un asiento contable compuesto balanceado (con conversión VES <-> USD exacta)."""
    from apps.contabilidad.models import AsientoContable, MapeoContable  # noqa: PLC0415
    from apps.contabilidad.services import (  # noqa: PLC0415
        AsientoError,
        _emitir_outbox_asiento_externo,
        contabilidad_habilitada,
        crear_asiento_compuesto,
    )

    from .models import DetalleNomina, Nomina  # noqa: PLC0415

    empresa = proceso.id_empresa
    tipo_pref = "NOMINA_GERENCIAL" if proceso.ambito == "GERENCIAL" else "NOMINA"
    if not contabilidad_habilitada(empresa):
        total_neto_nom = sum(
            (Decimal(str(n.total_neto or 0)) for n in Nomina.objects.filter(id_proceso_nomina=proceso)),
            Decimal("0.00"),
        )
        msg_outbox = _emitir_outbox_asiento_externo(
            empresa=empresa,
            tipo_asiento=tipo_pref,
            documento=proceso,
            monto=total_neto_nom,
            usuario=usuario,
            ambito=proceso.ambito,
        )
        return None, msg_outbox
    mapeo = (
        MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
        .filter(id_empresa=empresa, tipo_asiento=tipo_pref, activo=True)
        .first()
        or MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario")
        .filter(id_empresa=empresa, tipo_asiento="NOMINA", activo=True)
        .first()
    )
    if mapeo is None:
        msg = f"No hay MapeoContable activo para tipo={tipo_pref!r} en empresa={empresa.pk!s:.8}."
        raise AsientoError(f"Configure el Mapeo Contable antes de continuar (contabilidad activa, {tipo_pref}): {msg}")

    cta_gasto = mapeo.cuenta_debe
    cta_nomina_pagar = mapeo.cuenta_haber

    # Resolver cuentas de retenciones/aportes/préstamos (con fallback seguro si el plan es reducido)
    mapeo_paraf = (
        MapeoContable.objects.select_related("cuenta_debe")
        .filter(id_empresa=empresa, tipo_asiento="PAGO_PARAFISCAL", activo=True)
        .first()
    )
    cta_parafiscales = (
        mapeo_paraf.cuenta_debe if mapeo_paraf is not None else _buscar_cuenta_imputable(empresa, ("2.1.05",))
    )
    mapeo_islr = (
        MapeoContable.objects.select_related("cuenta_haber")
        .filter(id_empresa=empresa, tipo_asiento="RETENCION_ISLR", activo=True)
        .first()
    )
    cta_islr = mapeo_islr.cuenta_haber if mapeo_islr is not None else _buscar_cuenta_imputable(empresa, ("2.1.04",))
    if cta_islr is not None and cta_islr.pk == cta_nomina_pagar.pk:
        cta_islr = cta_parafiscales or cta_nomina_pagar

    cta_prestamos = _buscar_cuenta_imputable(empresa, ("1.1.09", "1.1.03.02", "1.1.03")) or cta_nomina_pagar

    nominas = list(Nomina.objects.filter(id_proceso_nomina=proceso))
    detalles = list(DetalleNomina.objects.filter(id_nomina__in=nominas).select_related("id_concepto_nomina"))

    tot_asignaciones = Decimal("0.00")
    tot_paraf = Decimal("0.00")
    tot_islr = Decimal("0.00")
    tot_prest = Decimal("0.00")
    tot_otras_ded = Decimal("0.00")
    tot_ap_pat = Decimal("0.00")
    tot_neto = sum((q(n.total_neto) for n in nominas), Decimal("0.00"))

    if detalles:
        for d in detalles:
            cod = d.id_concepto_nomina.codigo_concepto
            tipo_c = d.id_concepto_nomina.tipo_concepto
            val = q(d.valor_total)
            if val <= 0:
                continue
            if tipo_c == "DEVENGADO":
                tot_asignaciones += val
            elif tipo_c == "DEDUCCION":
                if cod in ("SSO", "FAOV", "RPE"):
                    tot_paraf += val
                elif cod == "ISLR":
                    tot_islr += val
                elif cod == "PRESTAMO_DED":
                    tot_prest += val
                else:
                    tot_otras_ded += val
            elif tipo_c == "APORTE_PATRONAL":
                tot_ap_pat += val
    else:
        tot_asignaciones = sum((q(n.total_devengado) for n in nominas), Decimal("0.00")) or q(proceso.total_devengado)
        tot_otras_ded = sum((q(n.total_deducciones) for n in nominas), Decimal("0.00")) or q(proceso.total_deducciones)
        if tot_neto <= 0:
            tot_neto = q(proceso.total_neto)

    if tot_asignaciones <= 0 and tot_neto <= 0:
        return None, None

    # Determinar esquema de monedas VES <-> USD según ámbito del proceso
    moneda_base = getattr(empresa, "id_moneda_base", None)
    moneda_pais = getattr(empresa, "id_moneda_pais", None)
    tiene_doble_moneda = moneda_base is not None and moneda_pais is not None and moneda_base.pk != moneda_pais.pk
    en_moneda_pais = tiene_doble_moneda and proceso.ambito == "FISCAL"
    en_moneda_base_con_pais = tiene_doble_moneda and proceso.ambito == "GERENCIAL"

    fecha_doc = proceso.fecha_proceso.date() if hasattr(proceso.fecha_proceso, "date") else timezone.localdate()
    tasa_bcv: Decimal | None = None
    if tiene_doble_moneda:
        tasa_bcv = tasa_bcv_override or proceso.tasa_cambio_aplicada or _resolver_tasa_bcv_opcional(empresa, fecha_doc)
        if tasa_bcv is None or tasa_bcv <= 0:
            raise AsientoError("Se requiere una tasa BCV vigente para contabilizar nómina bimonedaria (VES <-> USD).")

    # Consolidar partidas por (cuenta, lado, descripcion)
    lineas_crudas: list[tuple[Any, str, Decimal, str]] = [
        (cta_gasto, "DEBE", tot_asignaciones, f"Gasto nómina y asignaciones {proceso.numero_proceso}"),
        (cta_nomina_pagar, "HABER", tot_neto, f"Nóminas por pagar {proceso.numero_proceso}"),
    ]

    if tot_paraf > 0:
        dest_paraf = cta_parafiscales or cta_nomina_pagar
        lineas_crudas.append((dest_paraf, "HABER", tot_paraf, f"Retenciones parafiscales {proceso.numero_proceso}"))
    if tot_islr > 0:
        dest_islr = cta_islr or cta_parafiscales or cta_nomina_pagar
        lineas_crudas.append((dest_islr, "HABER", tot_islr, f"Retención ISLR por enterar {proceso.numero_proceso}"))
    if tot_prest > 0:
        lineas_crudas.append((cta_prestamos, "HABER", tot_prest, f"Recuperación préstamos {proceso.numero_proceso}"))
    if tot_otras_ded > 0:
        lineas_crudas.append((cta_nomina_pagar, "HABER", tot_otras_ded, f"Otras deducciones {proceso.numero_proceso}"))

    # Solo contabilizar aportes patronales cuando existe cuenta específica de parafiscales distinta al pasivo neto
    if tot_ap_pat > 0 and cta_parafiscales is not None and cta_parafiscales.pk != cta_nomina_pagar.pk:
        lineas_crudas.append((cta_gasto, "DEBE", tot_ap_pat, f"Aportes patronales LOTTT {proceso.numero_proceso}"))
        lineas_crudas.append(
            (cta_parafiscales, "HABER", tot_ap_pat, f"Aportes patronales por pagar {proceso.numero_proceso}")
        )

    # Verificar cuadre exacto en moneda del proceso antes de convertir
    sum_d = sum((m for _c, l, m, _d in lineas_crudas if l == "DEBE"), Decimal("0.00"))
    sum_h = sum((m for _c, l, m, _d in lineas_crudas if l == "HABER"), Decimal("0.00"))
    if sum_d != sum_h:
        diff = q(sum_d - sum_h)
        if diff > 0:
            lineas_crudas.append((cta_nomina_pagar, "HABER", diff, f"Ajuste centavos nómina {proceso.numero_proceso}"))
        else:
            lineas_crudas.append((cta_gasto, "DEBE", abs(diff), f"Ajuste centavos nómina {proceso.numero_proceso}"))

    lineas_asiento: list[dict[str, Any]] = []
    for cta, lado, monto_l, desc_l in lineas_crudas:
        built = _construir_linea_trimonetaria(
            cuenta=cta,
            lado=lado,
            monto_proceso=monto_l,
            descripcion=desc_l,
            en_moneda_pais=en_moneda_pais,
            en_moneda_base_con_pais=en_moneda_base_con_pais,
            tasa_bcv=tasa_bcv,
        )
        if built is not None:
            lineas_asiento.append(built)

    if len(lineas_asiento) < 2:
        return None, None

    # Cuadrar cualquier diferencia residual en moneda base por redondeo de división VES -> USD
    if en_moneda_pais:
        tot_db = sum((Decimal(str(it["debe"])) for it in lineas_asiento), Decimal("0.00"))
        tot_hb = sum((Decimal(str(it["haber"])) for it in lineas_asiento), Decimal("0.00"))
        diff_b = q(tot_db - tot_hb)
        if diff_b != 0:
            lado_obj = "haber" if diff_b > 0 else "debe"
            candidatos = [it for it in lineas_asiento if Decimal(str(it[lado_obj])) > 0]
            if candidatos:
                mayor = max(candidatos, key=lambda x: Decimal(str(x[lado_obj])))
                nuevo_v = q(Decimal(str(mayor[lado_obj])) + abs(diff_b))
                mayor[lado_obj] = nuevo_v
                mayor[f"{lado_obj}_base"] = nuevo_v

    # Si había un borrador previo del mismo proceso, reemplazarlo limpiamente
    borrador = None
    if proceso.id_asiento_contable_id:
        borrador = AsientoContable.objects.filter(pk=proceso.id_asiento_contable_id, estado_asiento="BORRADOR").first()
    if borrador is None:
        borrador = AsientoContable.objects.filter(
            id_empresa=empresa,
            id_documento_origen=proceso.pk,
            nombre_modelo_origen="ProcesoNomina",
            estado_asiento="BORRADOR",
        ).first()
    if borrador is not None:
        if proceso.id_asiento_contable_id == borrador.pk:
            proceso.id_asiento_contable = None
            proceso.save(update_fields=["id_asiento_contable"])
        borrador.delete()

    asiento = crear_asiento_compuesto(
        empresa=empresa,
        fecha_asiento=fecha_doc,
        documento=proceso,
        tipo=tipo_pref,
        diario=mapeo.id_diario,
        ambito=proceso.ambito,
        usuario=usuario,
        descripcion=f"Nómina {proceso.ambito} {proceso.numero_proceso}",
        lineas=lineas_asiento,
        aprobar=aprobar,
        permitir_redondeo_transaccional=True,
    )
    proceso.id_asiento_contable = asiento
    proceso.save(update_fields=["id_asiento_contable"])
    return asiento, None


@transaction.atomic
def aprobar_proceso_nomina(proceso, *, usuario=None) -> tuple[Any, Any | None, str | None]:
    """Aprueba atómicamente un ProcesoNomina (COMPLETADO -> APROBADO) y contabiliza asiento compuesto."""
    from apps.contabilidad.models import AsientoContable  # noqa: PLC0415

    from .models import Nomina, ProcesoNomina  # noqa: PLC0415

    proceso = (
        ProcesoNomina.objects.select_for_update().select_related("id_empresa", "id_periodo_nomina").get(pk=proceso.pk)
    )
    if proceso.estado != "COMPLETADO":
        raise NominaProcesoError("Solo se pueden aprobar procesos completados")

    asiento = None
    advertencia = None

    # Verificar si ya existe un asiento preliminar APROBADO antes de aprobar el proceso
    # (p. ej. si se generó un asiento simple preliminar con contabilidad_auto_aprobar=True):
    # revertirlo para que aprobar_proceso_nomina contabilice siempre el asiento compuesto LOTTT completo en moneda base.
    from apps.contabilidad.services import revertir_asiento  # noqa: PLC0415

    preliminares_aprobados = list(
        AsientoContable.objects.select_for_update().filter(
            id_empresa=proceso.id_empresa,
            id_documento_origen=proceso.pk,
            nombre_modelo_origen="ProcesoNomina",
            estado_asiento="APROBADO",
            asiento_revertido__isnull=True,
        )
    )
    for ast_prev in preliminares_aprobados:
        if not AsientoContable.objects.filter(asiento_revertido=ast_prev).exists():
            revertir_asiento(
                ast_prev,
                usuario=usuario,
                motivo=f"Reemplazo de asiento preliminar por aprobación compuesta LOTTT {proceso.numero_proceso}",
            )
        if proceso.id_asiento_contable_id == ast_prev.pk:
            proceso.id_asiento_contable = None
            proceso.save(update_fields=["id_asiento_contable"])

    asiento, advertencia = contabilizar_proceso_nomina_compuesto(proceso, usuario=usuario, aprobar=True)

    proceso.estado = "APROBADO"
    proceso.save(update_fields=["estado"])
    Nomina.objects.filter(id_proceso_nomina=proceso, estado="CALCULADA").update(estado="APROBADA")
    return proceso, asiento, advertencia


@transaction.atomic
def anular_proceso_nomina(proceso, *, usuario=None) -> Any:
    """Anula un ProcesoNomina antes de aprobar, revirtiendo cuotas de préstamos, dispersiones y asiento."""
    from apps.contabilidad.models import AsientoContable  # noqa: PLC0415
    from apps.contabilidad.services import revertir_asiento  # noqa: PLC0415

    from .models import CuotaPrestamoNomina, DispersionPagoNomina, PrestamoEmpleado, ProcesoNomina  # noqa: PLC0415

    proceso = ProcesoNomina.objects.select_for_update().select_related("id_empresa").get(pk=proceso.pk)
    if proceso.estado not in ("EN_PROCESO", "COMPLETADO"):
        raise NominaProcesoError(
            f"No se puede anular un proceso en estado {proceso.estado}; solo se anulan procesos EN_PROCESO o COMPLETADO."
        )
    if DispersionPagoNomina.objects.filter(id_proceso_nomina=proceso, estado="PAGADO").exists():
        raise NominaProcesoError("No se puede anular el proceso porque tiene dispersiones ya pagadas.")

    # Revertir cuotas descontadas de préstamos
    cuotas = list(
        CuotaPrestamoNomina.objects.select_for_update()
        .filter(id_proceso_nomina=proceso, estado="DESCONTADA")
        .select_related("id_prestamo")
    )
    for cuota in cuotas:
        pres = PrestamoEmpleado.objects.select_for_update().get(pk=cuota.id_prestamo_id)
        pres.saldo_pendiente = (Decimal(str(pres.saldo_pendiente)) + Decimal(str(cuota.monto_cuota))).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        pres.cuotas_pagadas = max(0, int(pres.cuotas_pagadas) - 1)
        pres.estado = "ACTIVO"
        pres.save(update_fields=["saldo_pendiente", "cuotas_pagadas", "estado", "fecha_actualizacion"])
        cuota.estado = "ANULADA"
        cuota.save(update_fields=["estado", "fecha_actualizacion"])

    DispersionPagoNomina.objects.filter(id_proceso_nomina=proceso, estado="PENDIENTE").update(estado="ANULADO")

    # Anular o revertir asiento asociado
    asientos = list(
        AsientoContable.objects.select_for_update()
        .filter(id_empresa=proceso.id_empresa, id_documento_origen=proceso.pk, nombre_modelo_origen="ProcesoNomina")
        .exclude(estado_asiento="ANULADO")
    )
    for ast in asientos:
        if ast.estado_asiento == "BORRADOR":
            ast.estado_asiento = "ANULADO"
            ast.save(update_fields=["estado_asiento"])
        elif ast.estado_asiento == "APROBADO":
            revertir_asiento(ast, usuario=usuario, motivo=f"Anulación proceso nómina {proceso.numero_proceso}")

    proceso.estado = "CANCELADO"
    proceso.save(update_fields=["estado"])
    return proceso


@transaction.atomic
def ejecutar_pago_proceso_nomina(
    proceso,
    *,
    cuenta_bancaria=None,
    fecha_pago: date | None = None,
    referencia: str = "",
    tasa_bcv: Decimal | None = None,
    cuenta_contable_banco=None,
    usuario=None,
) -> dict[str, Any]:
    """Paga un ProcesoNomina APROBADO: mueve 2.1.04/2.1.06 -> Banco y registra movimiento financiero."""
    from apps.contabilidad.models import MapeoContable  # noqa: PLC0415
    from apps.contabilidad.services import AsientoError, crear_asiento_compuesto  # noqa: PLC0415
    from apps.finanzas.models import (  # noqa: PLC0415
        CuentaBancariaEmpresa,
        MetodoPago,
        MovimientoCajaBanco,
        TransaccionFinanciera,
    )

    from .models import DispersionPagoNomina, Nomina, ProcesoNomina  # noqa: PLC0415

    proceso = (
        ProcesoNomina.objects.select_for_update().select_related("id_empresa", "id_periodo_nomina").get(pk=proceso.pk)
    )
    if proceso.estado == "PAGADO":
        raise NominaProcesoError("Este proceso de nómina ya fue pagado (doble pago bloqueado).")
    if proceso.estado != "APROBADO":
        raise NominaProcesoError("Solo se pueden pagar procesos de nómina en estado APROBADO.")

    empresa = proceso.id_empresa
    total_neto = q(proceso.total_neto)
    fecha_ef = fecha_pago or timezone.localdate()

    movimiento = None
    transaccion = None
    asiento_pago = None
    advertencia = None

    moneda_base = getattr(empresa, "id_moneda_base", None)
    moneda_pais = getattr(empresa, "id_moneda_pais", None)
    tiene_doble_moneda = moneda_base is not None and moneda_pais is not None and moneda_base.pk != moneda_pais.pk
    en_moneda_pais = tiene_doble_moneda and proceso.ambito == "FISCAL"
    en_moneda_base_con_pais = tiene_doble_moneda and proceso.ambito == "GERENCIAL"

    tasa_ef: Decimal | None = None
    if tiene_doble_moneda:
        tasa_ef = tasa_bcv or proceso.tasa_cambio_aplicada or _resolver_tasa_bcv_opcional(empresa, fecha_ef)

    if total_neto > 0:
        if cuenta_bancaria is None:
            raise NominaProcesoError("Debe indicar la cuenta bancaria de la empresa para ejecutar el pago.")
        cuenta_locked = (
            CuentaBancariaEmpresa.objects.select_for_update().select_related("id_moneda").get(pk=cuenta_bancaria.pk)
        )
        if cuenta_locked.id_empresa_id != empresa.pk or not cuenta_locked.activo:
            raise NominaProcesoError("La cuenta bancaria no pertenece a la empresa activa o está inactiva.")

        moneda_proc = moneda_pais if en_moneda_pais else (moneda_base or cuenta_locked.id_moneda)
        monto_banco = total_neto
        if moneda_proc is not None and cuenta_locked.id_moneda_id != moneda_proc.pk:
            if tasa_ef is None or tasa_ef <= 0:
                raise NominaProcesoError(
                    "Se requiere una tasa BCV válida para convertir el pago entre monedas distintas."
                )
            if en_moneda_pais and moneda_base is not None and cuenta_locked.id_moneda_id == moneda_base.pk:
                monto_banco = q(total_neto / tasa_ef)
            elif not en_moneda_pais and moneda_pais is not None and cuenta_locked.id_moneda_id == moneda_pais.pk:
                monto_banco = q(total_neto * tasa_ef)

        monto_base_tx = total_neto
        if en_moneda_pais:
            if tasa_ef is None or tasa_ef <= 0:
                raise NominaProcesoError("Se requiere tasa BCV vigente para registrar pago fiscal en VES.")
            monto_base_tx = q(total_neto / tasa_ef)

        metodo_tx = (
            MetodoPago.objects.filter(activo=True, tipo_metodo="ELECTRONICO").first()
            or MetodoPago.objects.filter(activo=True).first()
        )
        if metodo_tx is not None and usuario is not None:
            transaccion = TransaccionFinanciera.objects.create(
                id_empresa=empresa,
                fecha_hora_transaccion=timezone.now(),
                tipo_transaccion="EGRESO",
                monto_transaccion=monto_banco,
                id_moneda_transaccion=cuenta_locked.id_moneda,
                id_moneda_base=moneda_base or cuenta_locked.id_moneda,
                monto_base_empresa=monto_base_tx,
                id_metodo_pago=metodo_tx,
                referencia_pago=referencia or f"NOM-{proceso.numero_proceso}",
                descripcion=f"Pago nómina {proceso.numero_proceso}",
                tipo_documento_asociado="NOMINA",
                nro_documento_asociado=str(proceso.pk),
                id_cuenta_bancaria=cuenta_locked,
                id_usuario_registro=usuario,
            )

        saldo_ant = q(cuenta_locked.saldo_actual)
        saldo_nuevo = q(saldo_ant - monto_banco)
        if usuario is not None:
            movimiento = MovimientoCajaBanco.objects.create(
                id_empresa=empresa,
                fecha_movimiento=fecha_ef,
                hora_movimiento=timezone.localtime().time(),
                tipo_movimiento="EGRESO",
                monto=monto_banco,
                id_moneda=cuenta_locked.id_moneda,
                concepto=f"Pago nómina {proceso.numero_proceso}",
                referencia=referencia or f"NOM-{proceso.numero_proceso}",
                id_cuenta_bancaria=cuenta_locked,
                id_transaccion_financiera=transaccion,
                saldo_anterior=saldo_ant,
                saldo_nuevo=saldo_nuevo,
                id_usuario_registro=usuario,
            )
        cuenta_locked.saldo_actual = saldo_nuevo
        cuenta_locked.save(update_fields=["saldo_actual"])
        proceso.id_cuenta_bancaria_pago = cuenta_locked

        from apps.contabilidad.services import _emitir_outbox_asiento_externo, contabilidad_habilitada

        if not contabilidad_habilitada(empresa):
            advertencia = _emitir_outbox_asiento_externo(
                empresa=empresa,
                tipo_asiento="PAGO_NOMINA",
                documento=proceso,
                monto=total_neto,
                usuario=usuario,
                ambito=proceso.ambito,
            )
        else:
            # Asiento de pago: Pasivo Nómina por Pagar (2.1.04/2.1.06) DEBE -> Banco (1.1.02) HABER
            tipo_pref = "NOMINA_GERENCIAL" if proceso.ambito == "GERENCIAL" else "NOMINA"
            mapeo_nom = (
                MapeoContable.objects.select_related("cuenta_haber", "id_diario")
                .filter(id_empresa=empresa, tipo_asiento=tipo_pref, activo=True)
                .first()
                or MapeoContable.objects.select_related("cuenta_haber", "id_diario")
                .filter(id_empresa=empresa, tipo_asiento="NOMINA", activo=True)
                .first()
            )
            cta_pasivo_nom = (
                mapeo_nom.cuenta_haber
                if mapeo_nom is not None
                else _buscar_cuenta_imputable(empresa, ("2.1.04", "2.1.06"))
            )
            cta_banco = cuenta_contable_banco
            if cta_banco is None:
                mapeo_bco = (
                    MapeoContable.objects.select_related("cuenta_haber")
                    .filter(
                        id_empresa=empresa,
                        tipo_asiento__in=("PAGO_CXP", "PAGO_PARAFISCAL", "PAGO_TERCERO"),
                        activo=True,
                    )
                    .first()
                )
                cta_banco = (
                    mapeo_bco.cuenta_haber if mapeo_bco is not None else _buscar_cuenta_imputable(empresa, ("1.1.02",))
                )

            if cta_pasivo_nom is not None and cta_banco is not None:
                linea_d = _construir_linea_trimonetaria(
                    cuenta=cta_pasivo_nom,
                    lado="DEBE",
                    monto_proceso=total_neto,
                    descripcion=f"Cancelación nómina por pagar {proceso.numero_proceso}",
                    en_moneda_pais=en_moneda_pais,
                    en_moneda_base_con_pais=en_moneda_base_con_pais,
                    tasa_bcv=tasa_ef,
                )
                linea_h = _construir_linea_trimonetaria(
                    cuenta=cta_banco,
                    lado="HABER",
                    monto_proceso=total_neto,
                    descripcion=f"Egreso banco pago nómina {proceso.numero_proceso}",
                    en_moneda_pais=en_moneda_pais,
                    en_moneda_base_con_pais=en_moneda_base_con_pais,
                    tasa_bcv=tasa_ef,
                )
                if linea_d is not None and linea_h is not None:
                    asiento_pago = crear_asiento_compuesto(
                        empresa=empresa,
                        fecha_asiento=fecha_ef,
                        documento=proceso,
                        tipo="PAGO_CXP",
                        ambito=proceso.ambito,
                        usuario=usuario,
                        descripcion=f"Pago Nómina {proceso.numero_proceso}",
                        lineas=[linea_d, linea_h],
                        aprobar=True,
                        permitir_redondeo_transaccional=True,
                    )
            else:
                raise AsientoError("Configure las cuentas de Nómina por Pagar y Banco antes de ejecutar el pago.")

    proceso.estado = "PAGADO"
    proceso.fecha_pago_real = fecha_ef
    proceso.save(update_fields=["estado", "id_cuenta_bancaria_pago", "fecha_pago_real"])
    Nomina.objects.filter(id_proceso_nomina=proceso).exclude(estado="PAGADA").update(estado="PAGADA")
    DispersionPagoNomina.objects.filter(id_proceso_nomina=proceso, estado="PENDIENTE").update(estado="PAGADO")

    return {
        "proceso": proceso,
        "movimiento_id": str(movimiento.pk) if movimiento else None,
        "transaccion_id": str(transaccion.pk) if transaccion else None,
        "asiento_pago_id": str(asiento_pago.pk) if asiento_pago else None,
        "advertencia_asiento": advertencia,
    }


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
            f"Vacaciones {dias_vac}d + Bono Vacacional {dias_bono}d LOTTT",
        )

    if tipo in {"PRESTACIONES", "LIQUIDACION"}:
        dias_vac_pend = _parse_int_param(params, "dias_vacaciones_pendientes", 0)
        if dias_vac_pend < 0:
            raise NominaProcesoError("'dias_vacaciones_pendientes' no puede ser negativo.")
        despido = bool(params.get("despido_injustificado", False))
        anios_emp = max((fecha_corte - empleado.fecha_ingreso).days // 365, 0)
        desglose = calcular_salario_normal_e_integral(
            sal_mensual, antiguedad_anios=anios_emp, params=config.parametros
        )
        try:
            sim = simular_liquidacion_lottt(
                empleado=empleado,
                salario_mensual_integral=desglose.salario_integral_mensual,
                salario_normal_mensual=sal_mensual,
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
        ded = q(Decimal(str(sim["deduccion_prestamos_pendientes"])) + Decimal(str(sim["deduccion_anticipos_art144"])))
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
