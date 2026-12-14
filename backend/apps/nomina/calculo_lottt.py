"""Motor de cálculo de nómina venezolana (LOTTT) — núcleo PURO.

Este módulo NO toca la base de datos ni el ORM: recibe primitivas (Decimal, int)
y devuelve resultados Decimal. Es código de cálculo puro (R-CODE-4 Decimal,
§5.2-ter del Plan Maestro: las reglas de dinero/IVA/nómina deben ser puras para
poder vivir en `packages/domain` y ser trivialmente testeables).

Cubre los conceptos documentados en el Plan Maestro §6.2:
  Devengados:   salario del período, horas extra (50% diurnas / 100% nocturnas),
                bono nocturno (recargo), cestaticket / bono de alimentación.
  Deducciones:  SSO (4%), FAOV/RPVH (1%), RPE/paro forzoso (0.5%), ISLR.
  Provisiones:  utilidades, vacaciones + bono vacacional, prestaciones (antigüedad).
  Aportes patronales (informativos): SSO 9%, FAOV 2%, INCES 2%, RPE 2%.

Todas las tasas, días y topes son parámetros (`ParametrosLOTTT`) con defaults
venezolanos, de modo que el motor se adapta cuando cambian las leyes/decretos sin
tocar la lógica. El orquestador (`services.py`) inyecta los valores reales desde
`ParametroSistema` por empresa.

Nota sobre el ISLR: la retención de ISLR sobre sueldos en Venezuela se calcula
formalmente vía el porcentaje ARC (estimación anual). Aquí se ofrece un cálculo
**progresivo por tramos en UT, simplificado y parametrizable** como base; la
fórmula ARC oficial se conecta sustituyendo `calcular_islr` o pasando tramos.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

CENTAVO = Decimal("0.01")


def q(valor) -> Decimal:
    """Redondea a 2 decimales (centavos) con HALF_UP."""
    return Decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def _d(valor) -> Decimal:
    return valor if isinstance(valor, Decimal) else Decimal(str(valor))


@dataclass(frozen=True)
class TramoISLR:
    """Tramo progresivo de ISLR expresado en Unidades Tributarias (UT) anuales."""

    desde_ut: Decimal
    hasta_ut: Decimal | None  # None = sin tope superior
    tasa: Decimal  # ej. Decimal("0.06") = 6%
    sustraendo_ut: Decimal = Decimal("0")


# Tabla progresiva ISLR (Art. 50 LISLR), en UT anuales. Simplificada/parametrizable.
TRAMOS_ISLR_DEFAULT: tuple[TramoISLR, ...] = (
    TramoISLR(Decimal("0"), Decimal("1000"), Decimal("0.06"), Decimal("0")),
    TramoISLR(Decimal("1000"), Decimal("1500"), Decimal("0.09"), Decimal("30")),
    TramoISLR(Decimal("1500"), Decimal("2000"), Decimal("0.12"), Decimal("75")),
    TramoISLR(Decimal("2000"), Decimal("2500"), Decimal("0.16"), Decimal("155")),
    TramoISLR(Decimal("2500"), Decimal("3000"), Decimal("0.20"), Decimal("255")),
    TramoISLR(Decimal("3000"), Decimal("4000"), Decimal("0.24"), Decimal("375")),
    TramoISLR(Decimal("4000"), Decimal("6000"), Decimal("0.29"), Decimal("575")),
    TramoISLR(Decimal("6000"), None, Decimal("0.34"), Decimal("875")),
)


@dataclass(frozen=True)
class ParametrosLOTTT:
    """Parámetros legales/económicos (con defaults venezolanos vigentes)."""

    # ── Deducciones del trabajador ──
    sso_empleado: Decimal = Decimal("0.04")
    faov_empleado: Decimal = Decimal("0.01")
    rpe_empleado: Decimal = Decimal("0.005")
    # ── Aportes patronales (informativos, no se descuentan al trabajador) ──
    sso_patronal: Decimal = Decimal("0.09")
    faov_patronal: Decimal = Decimal("0.02")
    inces_patronal: Decimal = Decimal("0.02")
    rpe_patronal: Decimal = Decimal("0.02")
    # ── Recargos ──
    recargo_hora_extra_diurna: Decimal = Decimal("0.50")  # +50%
    recargo_hora_extra_nocturna: Decimal = Decimal("1.00")  # +100%
    recargo_bono_nocturno: Decimal = Decimal("0.30")  # +30% sobre hora nocturna
    recargo_feriado: Decimal = Decimal(
        "1.50"
    )  # Art. 120 LOTTT (+50% sobre salario normal por hora trabajada en feriado/descanso)
    # ── Jornada / base ──
    dias_mes: int = 30
    horas_jornada_mensual: Decimal = Decimal("180")  # 30 días * 6 h (jornada legal diurna)
    # ── Provisiones (días por año) ──
    dias_utilidades_anuales: int = 30  # mínimo legal 15, máx 120
    dias_vacaciones_anuales: int = 15  # base 15 + 1/año (tope 15+15)
    dias_bono_vacacional_anuales: int = 15
    dias_adicionales_vacaciones_por_anio: int = 1
    tope_dias_adicionales_vacaciones: int = 15
    dias_prestaciones_trimestre: int = 15  # garantía LOTTT art. 142(a)
    dias_prestaciones_adicionales_anuales: int = 2  # art. 142(b), tras el 1er año
    incluir_alicuotas_salario_integral: bool = True
    # ── ISLR ──
    valor_ut: Decimal = Decimal("9.00")  # Bs por UT (configurable por decreto)
    tramos_islr: tuple[TramoISLR, ...] = TRAMOS_ISLR_DEFAULT
    aplica_islr: bool = False  # solo si el trabajador supera el umbral exento
    # ── Topes legales IVSS / RPE (5 SM para SSO, 10 SM para RPE cuando salario_minimo_ves > 0 o aplicar_topes_ivss_rpe) ──
    salario_minimo_ves: Decimal = Decimal("0")
    aplicar_topes_ivss_rpe: bool = False
    tope_salarios_minimos_sso: int = 5
    tope_salarios_minimos_rpe: int = 10

    @classmethod
    def desde_perfil(cls, perfil, **overrides) -> ParametrosLOTTT:
        """Construye parámetros desde un ``PerfilReglasNomina`` resuelto por localización."""
        datos = {
            "sso_empleado": perfil.sso_empleado,
            "faov_empleado": perfil.faov_empleado,
            "rpe_empleado": perfil.rpe_empleado,
            "sso_patronal": perfil.sso_patronal,
            "faov_patronal": perfil.faov_patronal,
            "inces_patronal": perfil.inces_patronal,
            "rpe_patronal": perfil.rpe_patronal,
            "recargo_hora_extra_diurna": perfil.recargo_hora_extra_diurna,
            "recargo_hora_extra_nocturna": perfil.recargo_hora_extra_nocturna,
            "recargo_bono_nocturno": perfil.recargo_bono_nocturno,
            "recargo_feriado": perfil.recargo_feriado,
            "dias_utilidades_anuales": perfil.dias_utilidades_anuales,
            "dias_vacaciones_anuales": perfil.dias_vacaciones_base,
            "dias_bono_vacacional_anuales": perfil.dias_bono_vacacional_base,
            "incluir_alicuotas_salario_integral": perfil.incluir_alicuotas_salario_integral,
        }
        datos.update(overrides)
        return cls(**datos)


@dataclass(frozen=True)
class DesgloseSalario:
    """Distinción LOTTT Art. 104/122 entre Salario Normal y Salario Integral."""

    salario_normal_mensual: Decimal
    salario_normal_diario: Decimal
    alicuota_utilidades_diaria: Decimal
    alicuota_bono_vacacional_diaria: Decimal
    salario_integral_diario: Decimal
    salario_integral_mensual: Decimal


@dataclass(frozen=True)
class EntradaNomina:
    """Datos de un trabajador para un período de nómina."""

    salario_mensual: Decimal
    dias_trabajados: int = 30
    horas_extra_diurnas: Decimal = Decimal("0")
    horas_extra_nocturnas: Decimal = Decimal("0")
    horas_nocturnas: Decimal = Decimal("0")  # para el bono nocturno
    horas_extras_feriado: Decimal = Decimal("0")  # trabajo en feriado o descanso
    minutos_tardanza: int = 0
    descontar_tardanzas: bool = True
    antiguedad_anios: int = 0
    cestaticket_mensual: Decimal = Decimal("0")  # bono de alimentación (no salarial)
    otras_asignaciones: Decimal = Decimal("0")
    otras_deducciones: Decimal = Decimal("0")


@dataclass
class ResultadoNomina:
    # Devengados salariales
    salario_periodo: Decimal
    monto_horas_extra_diurnas: Decimal
    monto_horas_extra_nocturnas: Decimal
    monto_bono_nocturno: Decimal
    monto_horas_feriado: Decimal
    otras_asignaciones: Decimal
    total_devengado_salarial: Decimal  # base para deducciones
    # Asignaciones no salariales
    cestaticket: Decimal
    # Deducciones
    sso: Decimal
    faov: Decimal
    rpe: Decimal
    islr: Decimal
    descuento_tardanzas: Decimal
    otras_deducciones: Decimal
    total_deducciones: Decimal
    # Neto a pagar (devengado salarial + cestaticket − deducciones)
    total_asignaciones: Decimal
    neto_pagar: Decimal
    # Provisiones / pasivos laborales (no afectan el neto del período)
    provision_utilidades: Decimal
    provision_vacaciones: Decimal
    provision_bono_vacacional: Decimal
    provision_prestaciones: Decimal
    salario_integral_mensual: Decimal
    # Aportes patronales (costo empresa, informativo)
    aporte_patronal_sso: Decimal
    aporte_patronal_faov: Decimal
    aporte_patronal_inces: Decimal
    aporte_patronal_rpe: Decimal
    total_aportes_patronales: Decimal

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


# ── Helpers de base ──────────────────────────────────────────────────────────


def salario_diario(salario_mensual, params: ParametrosLOTTT) -> Decimal:
    return _d(salario_mensual) / Decimal(params.dias_mes)


def valor_hora(salario_mensual, params: ParametrosLOTTT) -> Decimal:
    return _d(salario_mensual) / params.horas_jornada_mensual


def calcular_salario_normal_e_integral(
    salario_normal_mensual,
    *,
    antiguedad_anios: int = 0,
    params: ParametrosLOTTT | None = None,
    dias_utilidades_override: int | None = None,
    incluir_alicuotas: bool | None = None,
) -> DesgloseSalario:
    """Calcula Salario Normal y Salario Integral (diario y mensual) en Decimal puro.

    Salario Integral diario (LOTTT Art. 104 / 122):
      salario_diario_normal
      + alícuota diaria de utilidades (dias_utilidades / 360)
      + alícuota diaria de bono vacacional ((base + adicional por antigüedad) / 360)
    """
    p = params or ParametrosLOTTT()
    sal_norm_m = q(_d(salario_normal_mensual))
    sal_norm_d = (sal_norm_m / Decimal(p.dias_mes)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    aplicar_alic = p.incluir_alicuotas_salario_integral if incluir_alicuotas is None else incluir_alicuotas
    if not aplicar_alic or sal_norm_m <= 0:
        return DesgloseSalario(
            salario_normal_mensual=sal_norm_m,
            salario_normal_diario=sal_norm_d,
            alicuota_utilidades_diaria=Decimal("0.0000"),
            alicuota_bono_vacacional_diaria=Decimal("0.0000"),
            salario_integral_diario=sal_norm_d,
            salario_integral_mensual=sal_norm_m,
        )

    dias_ut = dias_utilidades_override if dias_utilidades_override is not None else p.dias_utilidades_anuales
    dias_bono_vac = Decimal(p.dias_bono_vacacional_anuales) + min(
        Decimal(max(0, antiguedad_anios)) * Decimal(p.dias_adicionales_vacaciones_por_anio),
        Decimal(p.tope_dias_adicionales_vacaciones),
    )
    alic_ut = (sal_norm_d * Decimal(dias_ut) / Decimal("360")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    alic_bv = (sal_norm_d * dias_bono_vac / Decimal("360")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    sal_int_d = (sal_norm_d + alic_ut + alic_bv).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    sal_int_m = q(sal_int_d * Decimal(p.dias_mes))
    return DesgloseSalario(
        salario_normal_mensual=sal_norm_m,
        salario_normal_diario=sal_norm_d,
        alicuota_utilidades_diaria=alic_ut,
        alicuota_bono_vacacional_diaria=alic_bv,
        salario_integral_diario=sal_int_d,
        salario_integral_mensual=sal_int_m,
    )


def calcular_islr(base_mensual_gravable: Decimal, params: ParametrosLOTTT) -> Decimal:
    """ISLR mensual: anualiza la base, ubica el tramo en UT y prorratea a 1 mes.

    Simplificación documentada (ver encabezado del módulo). Si `aplica_islr` es
    False (trabajador bajo el umbral exento) devuelve 0.
    """
    if not params.aplica_islr or base_mensual_gravable <= 0:
        return Decimal("0")
    base_anual = _d(base_mensual_gravable) * Decimal("12")
    base_anual_ut = base_anual / params.valor_ut
    impuesto_anual_ut = Decimal("0")
    for tramo in params.tramos_islr:
        if base_anual_ut > tramo.desde_ut and (tramo.hasta_ut is None or base_anual_ut <= tramo.hasta_ut):
            impuesto_anual_ut = base_anual_ut * tramo.tasa - tramo.sustraendo_ut
            break
    if impuesto_anual_ut <= 0:
        return Decimal("0")
    impuesto_anual = impuesto_anual_ut * params.valor_ut
    return q(impuesto_anual / Decimal("12"))


# ── Cálculo principal ────────────────────────────────────────────────────────


def calcular_nomina(entrada: EntradaNomina, params: ParametrosLOTTT | None = None) -> ResultadoNomina:
    """Calcula la nómina de un trabajador para un período (todo en Decimal)."""
    p = params or ParametrosLOTTT()
    sal_mensual = _d(entrada.salario_mensual)
    sal_dia = salario_diario(sal_mensual, p)
    val_hora = valor_hora(sal_mensual, p)

    # ── Devengados salariales (sobre Salario Normal) ──
    salario_periodo = q(sal_dia * Decimal(entrada.dias_trabajados))
    monto_he_diurna = q(_d(entrada.horas_extra_diurnas) * val_hora * (Decimal("1") + p.recargo_hora_extra_diurna))
    monto_he_nocturna = q(
        _d(entrada.horas_extra_nocturnas) * val_hora * (Decimal("1") + p.recargo_hora_extra_nocturna)
    )
    monto_bono_nocturno = q(_d(entrada.horas_nocturnas) * val_hora * p.recargo_bono_nocturno)
    monto_horas_feriado = q(_d(entrada.horas_extras_feriado) * val_hora * p.recargo_feriado)
    otras_asig = q(entrada.otras_asignaciones)

    total_dev_salarial = q(
        salario_periodo + monto_he_diurna + monto_he_nocturna + monto_bono_nocturno + monto_horas_feriado + otras_asig
    )

    # ── Deducciones (sobre el devengado salarial, respetando topes IVSS 5 SM y RPE 10 SM si están activos) ──
    sm_tope = _d(p.salario_minimo_ves)
    if sm_tope <= Decimal("0") and p.aplicar_topes_ivss_rpe:
        sm_tope = Decimal("130.00")
    if sm_tope > Decimal("0"):
        factor_dias = (
            Decimal(max(0, entrada.dias_trabajados)) / Decimal(p.dias_mes)
            if p.dias_mes > 0 and entrada.dias_trabajados < p.dias_mes
            else Decimal("1")
        )
        tope_base_sso = q(sm_tope * Decimal(p.tope_salarios_minimos_sso) * factor_dias)
        tope_base_rpe = q(sm_tope * Decimal(p.tope_salarios_minimos_rpe) * factor_dias)
        base_sso = min(total_dev_salarial, tope_base_sso)
        base_rpe = min(total_dev_salarial, tope_base_rpe)
    else:
        base_sso = total_dev_salarial
        base_rpe = total_dev_salarial

    sso = q(base_sso * p.sso_empleado)
    faov = q(total_dev_salarial * p.faov_empleado)
    rpe = q(base_rpe * p.rpe_empleado)
    islr = calcular_islr(total_dev_salarial, p)
    desc_tardanzas = (
        q(val_hora * (Decimal(max(0, int(entrada.minutos_tardanza))) / Decimal("60")))
        if entrada.descontar_tardanzas and int(entrada.minutos_tardanza) > 0
        else Decimal("0.00")
    )
    otras_ded = q(entrada.otras_deducciones)
    total_ded = q(sso + faov + rpe + islr + desc_tardanzas + otras_ded)

    # ── Asignaciones no salariales ──
    cestaticket = q(entrada.cestaticket_mensual)

    total_asignaciones = q(total_dev_salarial + cestaticket)
    neto = q(total_asignaciones - total_ded)

    # ── Provisiones (mensualizadas) ──
    prov_utilidades = q(sal_dia * Decimal(p.dias_utilidades_anuales) / Decimal("12"))
    dias_vac = Decimal(p.dias_vacaciones_anuales) + min(
        Decimal(entrada.antiguedad_anios) * Decimal(p.dias_adicionales_vacaciones_por_anio),
        Decimal(p.tope_dias_adicionales_vacaciones),
    )
    prov_vacaciones = q(sal_dia * dias_vac / Decimal("12"))
    prov_bono_vac = q(sal_dia * Decimal(p.dias_bono_vacacional_anuales) / Decimal("12"))
    # Prestaciones (garantía): 15 días/trimestre = 5 días/mes + adicionales/año
    dias_prest_mes = Decimal(p.dias_prestaciones_trimestre) / Decimal("3")
    dias_adic_mes = (
        Decimal(max(entrada.antiguedad_anios - 1, 0)) * Decimal(p.dias_prestaciones_adicionales_anuales)
    ) / Decimal("12")
    prov_prestaciones = q(sal_dia * (dias_prest_mes + dias_adic_mes))
    desglose_sal = calcular_salario_normal_e_integral(sal_mensual, antiguedad_anios=entrada.antiguedad_anios, params=p)

    # ── Aportes patronales (informativos, respetando los mismos topes legales SSO/RPE) ──
    ap_sso = q(base_sso * p.sso_patronal)
    ap_faov = q(total_dev_salarial * p.faov_patronal)
    ap_inces = q(total_dev_salarial * p.inces_patronal)
    ap_rpe = q(base_rpe * p.rpe_patronal)
    total_aportes = q(ap_sso + ap_faov + ap_inces + ap_rpe)

    return ResultadoNomina(
        salario_periodo=salario_periodo,
        monto_horas_extra_diurnas=monto_he_diurna,
        monto_horas_extra_nocturnas=monto_he_nocturna,
        monto_bono_nocturno=monto_bono_nocturno,
        monto_horas_feriado=monto_horas_feriado,
        otras_asignaciones=otras_asig,
        total_devengado_salarial=total_dev_salarial,
        cestaticket=cestaticket,
        sso=sso,
        faov=faov,
        rpe=rpe,
        islr=islr,
        descuento_tardanzas=desc_tardanzas,
        otras_deducciones=otras_ded,
        total_deducciones=total_ded,
        total_asignaciones=total_asignaciones,
        neto_pagar=neto,
        provision_utilidades=prov_utilidades,
        provision_vacaciones=prov_vacaciones,
        provision_bono_vacacional=prov_bono_vac,
        provision_prestaciones=prov_prestaciones,
        salario_integral_mensual=desglose_sal.salario_integral_mensual,
        aporte_patronal_sso=ap_sso,
        aporte_patronal_faov=ap_faov,
        aporte_patronal_inces=ap_inces,
        aporte_patronal_rpe=ap_rpe,
        total_aportes_patronales=total_aportes,
    )
