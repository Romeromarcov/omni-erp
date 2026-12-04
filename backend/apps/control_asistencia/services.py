"""Servicios de cálculo de asistencia diaria (Decimal puro, horarios, feriados l10n, licencias y vacaciones)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

_CERO = Decimal("0.00")
_DOS_DEC = Decimal("0.01")
_SEGUNDOS_HORA = Decimal("3600")
_SEGUNDOS_MINUTO = Decimal("60")
_JORNADA_DEFAULT = Decimal("8.00")

_DIAS_NOMBRES: dict[int, tuple[str, ...]] = {
    0: ("0", "lunes", "monday", "lun", "mon"),
    1: ("1", "martes", "tuesday", "mar", "tue"),
    2: ("2", "miercoles", "miércoles", "wednesday", "mie", "wed"),
    3: ("3", "jueves", "thursday", "jue", "thu"),
    4: ("4", "viernes", "friday", "vie", "fri"),
    5: ("5", "sabado", "sábado", "saturday", "sab", "sat"),
    6: ("6", "domingo", "sunday", "dom", "sun"),
}


class AsistenciaError(Exception):
    """Error de dominio en control de asistencia."""


def _q2(val: Decimal) -> Decimal:
    return val.quantize(_DOS_DEC, rounding=ROUND_HALF_UP)


def _parse_time(raw: Any) -> time | None:
    if raw is None or raw == "":
        return None
    if isinstance(raw, time):
        return raw
    if isinstance(raw, str):
        partes = raw.strip().split(":")
        if len(partes) >= 2:
            try:
                hh = int(partes[0])
                mm = int(partes[1])
                ss = int(partes[2]) if len(partes) >= 3 else 0
                return time(hh, mm, ss)
            except ValueError:
                return None
    return None


@dataclass(frozen=True)
class ReglaDiaHorario:
    es_laboral: bool
    hora_entrada: time | None
    hora_salida: time | None
    horas_esperadas: Decimal | None
    minutos_descanso: int
    tolerancia_tardanza_min: int
    inicio_nocturna: time
    fin_nocturna: time


def es_fecha_feriado_empresa(empresa: Any, fecha: date) -> bool:
    """Determina si ``fecha`` es feriado por calendario del tenant o por localización (VE LOTTT)."""
    from .models import FeriadoLaboral

    if (
        FeriadoLaboral.objects.filter(
            id_empresa=empresa,
            activo=True,
        )
        .filter(Q(fecha=fecha) | Q(es_recurrente_anual=True, fecha__month=fecha.month, fecha__day=fecha.day))
        .exists()
    ):
        return True

    legal_activa = bool(getattr(empresa, "localizacion_legal_activa", True))
    pais = str(getattr(empresa, "pais_codigo_iso", "") or "").strip().upper()
    if legal_activa and pais == "VE":
        from apps.localizacion_ve.calendario import es_feriado

        return es_feriado(fecha)
    return False


def resolver_regla_dia_horario(horario: Any, fecha: date) -> ReglaDiaHorario:
    """Resuelve la regla esperada para ``fecha`` a partir de ``HorarioTrabajo``."""
    inicio_noct = getattr(horario, "inicio_jornada_nocturna", None) or time(19, 0)
    fin_noct = getattr(horario, "fin_jornada_nocturna", None) or time(5, 0)

    if horario is None:
        return ReglaDiaHorario(
            es_laboral=True,
            hora_entrada=None,
            hora_salida=None,
            horas_esperadas=None,
            minutos_descanso=0,
            tolerancia_tardanza_min=0,
            inicio_nocturna=inicio_noct,
            fin_nocturna=fin_noct,
        )

    weekday = fecha.weekday()
    dias_json = getattr(horario, "dias_semana_json", None)
    dia_cfg: dict[str, Any] | None = None
    dias_laborales_count = 5

    if isinstance(dias_json, dict) and dias_json:
        norm_map = {str(k).strip().lower(): v for k, v in dias_json.items()}
        for alias in _DIAS_NOMBRES[weekday]:
            if alias in norm_map and isinstance(norm_map[alias], dict):
                dia_cfg = norm_map[alias]
                break
        activos = 0
        for d_idx in range(7):
            cfg_d = None
            for alias in _DIAS_NOMBRES[d_idx]:
                if alias in norm_map and isinstance(norm_map[alias], dict):
                    cfg_d = norm_map[alias]
                    break
            if cfg_d is not None:
                if cfg_d.get("laboral", True) and not cfg_d.get("es_descanso", False):
                    activos += 1
            elif d_idx < 5:
                activos += 1
        dias_laborales_count = max(activos, 1)

    dias_descanso = getattr(horario, "dias_descanso_json", None)
    if not isinstance(dias_descanso, list):
        dias_descanso = []
    dias_descanso_set = {int(d) for d in dias_descanso if isinstance(d, int) or (isinstance(d, str) and d.isdigit())}
    if not dias_descanso_set and not (isinstance(dias_json, dict) and dias_json):
        dias_descanso_set = {5, 6} if Decimal(str(horario.total_horas_semanales)) <= Decimal("40") else {6}
        dias_laborales_count = 7 - len(dias_descanso_set)

    if dia_cfg is not None:
        es_laboral = bool(dia_cfg.get("laboral", True)) and not bool(dia_cfg.get("es_descanso", False))
        h_ent = _parse_time(dia_cfg.get("hora_entrada")) or getattr(horario, "hora_entrada_default", None)
        h_sal = _parse_time(dia_cfg.get("hora_salida")) or getattr(horario, "hora_salida_default", None)
        min_desc = int(dia_cfg.get("minutos_descanso", getattr(horario, "minutos_descanso_default", 0) or 0))
        tol_min = int(dia_cfg.get("tolerancia_tardanza_min", getattr(horario, "tolerancia_tardanza_minutos", 0) or 0))
    else:
        es_laboral = weekday not in dias_descanso_set
        h_ent = getattr(horario, "hora_entrada_default", None)
        h_sal = getattr(horario, "hora_salida_default", None)
        min_desc = int(getattr(horario, "minutos_descanso_default", 0) or 0)
        tol_min = int(getattr(horario, "tolerancia_tardanza_minutos", 0) or 0)

    horas_esp: Decimal | None = None
    if es_laboral:
        if h_ent is not None and h_sal is not None:
            dt_e = datetime.combine(fecha, h_ent)
            dt_s = datetime.combine(fecha, h_sal)
            if dt_s <= dt_e:
                dt_s += timedelta(days=1)
            seg_brutos = Decimal(int((dt_s - dt_e).total_seconds()))
            seg_netos = max(Decimal("0"), seg_brutos - Decimal(min_desc) * _SEGUNDOS_MINUTO)
            horas_esp = _q2(seg_netos / _SEGUNDOS_HORA)
        else:
            horas_esp = _q2(Decimal(str(horario.total_horas_semanales)) / Decimal(max(dias_laborales_count, 1)))

    return ReglaDiaHorario(
        es_laboral=es_laboral,
        hora_entrada=h_ent,
        hora_salida=h_sal,
        horas_esperadas=horas_esp,
        minutos_descanso=min_desc,
        tolerancia_tardanza_min=tol_min,
        inicio_nocturna=inicio_noct,
        fin_nocturna=fin_noct,
    )


def _overlap_seconds(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> Decimal:
    start = max(a_start, b_start)
    end = min(a_end, b_end)
    if end <= start:
        return Decimal("0")
    return Decimal(int((end - start).total_seconds()))


def _ventanas_nocturnas_para_rango(
    start_dt: datetime, end_dt: datetime, inicio_noct: time, fin_noct: time
) -> list[tuple[datetime, datetime]]:
    """Genera ventanas nocturnas (ej. 19:00..05:00) que intersectan ``[start_dt, end_dt]``."""
    tz = start_dt.tzinfo
    ventanas: list[tuple[datetime, datetime]] = []
    dia = start_dt.date() - timedelta(days=1)
    limite = end_dt.date() + timedelta(days=1)
    while dia <= limite:
        if inicio_noct > fin_noct:
            w_start = datetime.combine(dia, inicio_noct, tzinfo=tz)
            w_end = datetime.combine(dia + timedelta(days=1), fin_noct, tzinfo=tz)
        else:
            w_start = datetime.combine(dia, inicio_noct, tzinfo=tz)
            w_end = datetime.combine(dia, fin_noct, tzinfo=tz)
        ventanas.append((w_start, w_end))
        dia += timedelta(days=1)
    return ventanas


def _restar_intervalos(
    intervalos: list[tuple[datetime, datetime]],
    descansos: list[tuple[datetime, datetime]],
) -> list[tuple[datetime, datetime]]:
    res = list(intervalos)
    for b_start, b_end in descansos:
        nuevos: list[tuple[datetime, datetime]] = []
        for s, e in res:
            if b_end <= s or b_start >= e:
                nuevos.append((s, e))
            else:
                if b_start > s:
                    nuevos.append((s, b_start))
                if b_end < e:
                    nuevos.append((b_end, e))
        res = nuevos
    return res


def _partir_dia_noche(
    intervalos_netos: list[tuple[datetime, datetime]],
    inicio_noct: time,
    fin_noct: time,
) -> tuple[Decimal, Decimal, Decimal]:
    """Devuelve ``(horas_totales, horas_diurnas, horas_nocturnas)`` en Decimal exacto."""
    if not intervalos_netos:
        return _CERO, _CERO, _CERO
    min_dt = min(s for s, _ in intervalos_netos)
    max_dt = max(e for _, e in intervalos_netos)
    ventanas = _ventanas_nocturnas_para_rango(min_dt, max_dt, inicio_noct, fin_noct)

    seg_tot = Decimal("0")
    seg_noct = Decimal("0")
    for s, e in intervalos_netos:
        seg_tot += Decimal(int((e - s).total_seconds()))
        for ws, we in ventanas:
            seg_noct += _overlap_seconds(s, e, ws, we)

    seg_noct = min(seg_noct, seg_tot)
    seg_diu = seg_tot - seg_noct
    return _q2(seg_tot / _SEGUNDOS_HORA), _q2(seg_diu / _SEGUNDOS_HORA), _q2(seg_noct / _SEGUNDOS_HORA)


def _split_ordinarias_vs_extras(
    intervalos_netos: list[tuple[datetime, datetime]],
    horas_limite_ordinarias: Decimal,
    inicio_noct: time,
    fin_noct: time,
) -> dict[str, Decimal]:
    """Asigna cronológicamente las primeras ``horas_limite_ordinarias`` a ordinaria y el resto a extra."""
    if not intervalos_netos:
        return {
            "netas": _CERO,
            "ordinarias": _CERO,
            "nocturnas": _CERO,
            "extra_diurnas": _CERO,
            "extra_nocturnas": _CERO,
        }

    seg_limite = horas_limite_ordinarias * _SEGUNDOS_HORA
    seg_acum = Decimal("0")
    ordinarios: list[tuple[datetime, datetime]] = []
    extras: list[tuple[datetime, datetime]] = []

    for s, e in intervalos_netos:
        dur = Decimal(int((e - s).total_seconds()))
        if dur <= 0:
            continue
        if seg_acum >= seg_limite:
            extras.append((s, e))
        elif seg_acum + dur <= seg_limite:
            ordinarios.append((s, e))
            seg_acum += dur
        else:
            restante_seg = int((seg_limite - seg_acum).to_integral_value(rounding=ROUND_HALF_UP))
            corte = s + timedelta(seconds=restante_seg)
            if corte > s:
                ordinarios.append((s, corte))
            if e > corte:
                extras.append((corte, e))
            seg_acum = seg_limite

    tot_ord, _ord_diu, ord_noct = _partir_dia_noche(ordinarios, inicio_noct, fin_noct)
    tot_ext, ext_diu, ext_noct = _partir_dia_noche(extras, inicio_noct, fin_noct)
    tot_netas = _q2(tot_ord + tot_ext)
    return {
        "netas": tot_netas,
        "ordinarias": tot_ord,
        "nocturnas": ord_noct,
        "extra_diurnas": ext_diu,
        "extra_nocturnas": ext_noct,
    }


def _to_local(dt: datetime) -> datetime:
    if timezone.is_naive(dt):
        return timezone.make_aware(dt)
    return timezone.localtime(dt)


def calcular_resumen_dia_empleado(
    *,
    empleado: Any,
    fecha: date,
    registros: list[Any],
    asignacion: Any | None = None,
    es_feriado: bool = False,
    licencia: Any | None = None,
    vacacion: Any | None = None,
) -> dict[str, Any]:
    """Calcula en Decimal exacto el resumen diario de asistencia para un empleado."""
    horario = getattr(asignacion, "id_horario", None) if asignacion is not None else None
    regla = resolver_regla_dia_horario(horario, fecha)

    if es_feriado:
        tipo_dia = "FERIADO"
    elif not regla.es_laboral:
        tipo_dia = "DESCANSO"
    elif vacacion is not None:
        tipo_dia = "VACACION"
    elif licencia is not None:
        tipo_dia = "LICENCIA"
    else:
        tipo_dia = "LABORAL"

    if not registros:
        if tipo_dia in {"FERIADO", "DESCANSO"}:
            return {
                "hora_entrada_real": None,
                "hora_salida_real": None,
                "horas_ordinarias": _CERO,
                "horas_trabajadas_netas": _CERO,
                "horas_extras_normal": _CERO,
                "horas_extras_nocturnas": _CERO,
                "horas_extras_feriado": _CERO,
                "horas_nocturnas": _CERO,
                "minutos_tardanza": 0,
                "es_ausencia": False,
                "ausencia_justificada": False,
                "tipo_dia": tipo_dia,
                "id_licencia_asociada": licencia,
            }
        tiene_justificacion = licencia is not None or vacacion is not None
        return {
            "hora_entrada_real": None,
            "hora_salida_real": None,
            "horas_ordinarias": _CERO,
            "horas_trabajadas_netas": _CERO,
            "horas_extras_normal": _CERO,
            "horas_extras_nocturnas": _CERO,
            "horas_extras_feriado": _CERO,
            "horas_nocturnas": _CERO,
            "minutos_tardanza": 0,
            "es_ausencia": True,
            "ausencia_justificada": tiene_justificacion,
            "tipo_dia": tipo_dia,
            "id_licencia_asociada": licencia,
        }

    # Emparejar ENTRADA -> SALIDA y INICIO_DESCANSO -> FIN_DESCANSO en hora local del tenant
    registros_ord = sorted(registros, key=lambda r: r.fecha_hora_marcado)
    intervalos_trabajo: list[tuple[datetime, datetime]] = []
    intervalos_descanso: list[tuple[datetime, datetime]] = []
    entrada_actual: datetime | None = None
    descanso_actual: datetime | None = None
    primera_entrada: datetime | None = None
    ultima_salida: datetime | None = None

    for reg in registros_ord:
        dt_loc = _to_local(reg.fecha_hora_marcado)
        tipo = reg.tipo_marcado
        if tipo == "ENTRADA":
            if primera_entrada is None:
                primera_entrada = dt_loc
            if entrada_actual is None:
                entrada_actual = dt_loc
        elif tipo == "SALIDA":
            ultima_salida = dt_loc
            if entrada_actual is not None and dt_loc >= entrada_actual:
                intervalos_trabajo.append((entrada_actual, dt_loc))
                entrada_actual = None
        elif tipo == "INICIO_DESCANSO":
            if descanso_actual is None:
                descanso_actual = dt_loc
        elif tipo == "FIN_DESCANSO":
            if descanso_actual is not None and dt_loc >= descanso_actual:
                intervalos_descanso.append((descanso_actual, dt_loc))
                descanso_actual = None

    intervalos_netos = _restar_intervalos(intervalos_trabajo, intervalos_descanso)

    # Si el horario tiene descanso fijo y no hubo marcaje de descanso en jornada > 5h, descontar el descanso del turno
    descontar_descanso_programado = not intervalos_descanso and regla.minutos_descanso > 0 and intervalos_netos
    if descontar_descanso_programado:
        total_bruto_seg = sum(int((e - s).total_seconds()) for s, e in intervalos_netos)
        if total_bruto_seg > 5 * 3600:
            desc_seg = regla.minutos_descanso * 60
            # Recortar desde el final del último intervalo neto para mantener orden cronológico exacto
            restante = desc_seg
            ajustados: list[tuple[datetime, datetime]] = []
            for s, e in reversed(intervalos_netos):
                dur = int((e - s).total_seconds())
                if restante <= 0:
                    ajustados.append((s, e))
                elif dur > restante:
                    ajustados.append((s, e - timedelta(seconds=restante)))
                    restante = 0
                else:
                    restante -= dur
            intervalos_netos = list(reversed(ajustados))

    if tipo_dia in {"FERIADO", "DESCANSO"}:
        tot_fer, _fer_diu, fer_noct = _partir_dia_noche(intervalos_netos, regla.inicio_nocturna, regla.fin_nocturna)
        return {
            "hora_entrada_real": primera_entrada.time() if primera_entrada else None,
            "hora_salida_real": ultima_salida.time() if ultima_salida else None,
            "horas_ordinarias": _CERO,
            "horas_trabajadas_netas": tot_fer,
            "horas_extras_normal": _CERO,
            "horas_extras_nocturnas": _CERO,
            "horas_extras_feriado": tot_fer,
            "horas_nocturnas": fer_noct,
            "minutos_tardanza": 0,
            "es_ausencia": False,
            "ausencia_justificada": False,
            "tipo_dia": tipo_dia,
            "id_licencia_asociada": licencia,
        }

    horas_limite = regla.horas_esperadas if regla.horas_esperadas is not None else _JORNADA_DEFAULT
    split = _split_ordinarias_vs_extras(intervalos_netos, horas_limite, regla.inicio_nocturna, regla.fin_nocturna)

    minutos_tardanza = 0
    if primera_entrada is not None and regla.hora_entrada is not None and licencia is None and vacacion is None:
        dt_esp = datetime.combine(fecha, regla.hora_entrada, tzinfo=primera_entrada.tzinfo)
        dt_limite = dt_esp + timedelta(minutes=regla.tolerancia_tardanza_min)
        if primera_entrada > dt_limite:
            minutos_tardanza = int((primera_entrada - dt_esp).total_seconds() // 60)

    return {
        "hora_entrada_real": primera_entrada.time() if primera_entrada else None,
        "hora_salida_real": ultima_salida.time() if ultima_salida else None,
        "horas_ordinarias": split["ordinarias"],
        "horas_trabajadas_netas": split["netas"],
        "horas_extras_normal": split["extra_diurnas"],
        "horas_extras_nocturnas": split["extra_nocturnas"],
        "horas_extras_feriado": _CERO,
        "horas_nocturnas": split["nocturnas"],
        "minutos_tardanza": minutos_tardanza,
        "es_ausencia": False,
        "ausencia_justificada": False,
        "tipo_dia": tipo_dia,
        "id_licencia_asociada": licencia,
    }


@transaction.atomic
def generar_resumenes_diarios(
    *,
    empresas_qs: Any,
    fecha_inicio: date,
    fecha_fin: date | None = None,
    empleado_id: Any | None = None,
    recalcular: bool = False,
) -> int:
    """Genera (o recalcula si ``recalcular=True``) resúmenes diarios de asistencia."""
    from apps.nomina.models import VacacionIndividual
    from apps.rrhh.models import Empleado, LicenciaEmpleado

    from .models import AsignacionHorario, RegistroAsistencia, ResumenAsistenciaDiario

    fin = fecha_fin or fecha_inicio
    if fin < fecha_inicio:
        raise AsistenciaError("La fecha fin no puede ser anterior a la fecha inicio.")
    if (fin - fecha_inicio).days > 366:
        raise AsistenciaError("El rango máximo para generar resúmenes diarios es de 366 días.")

    if empleado_id is not None:
        empleados = list(Empleado.objects.filter(pk=empleado_id, empresa__in=empresas_qs).select_related("empresa"))
        if not empleados:
            raise AsistenciaError("Empleado no encontrado.")
    else:
        emp_ids: set[int] = set(
            RegistroAsistencia.objects.filter(
                fecha_hora_marcado__date__gte=fecha_inicio,
                fecha_hora_marcado__date__lte=fin,
                id_empleado__empresa__in=empresas_qs,
            ).values_list("id_empleado_id", flat=True)
        )
        emp_ids.update(
            AsignacionHorario.objects.filter(
                activo=True,
                fecha_inicio__lte=fin,
                id_empleado__empresa__in=empresas_qs,
                id_empleado__activo=True,
            )
            .filter(Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=fecha_inicio))
            .values_list("id_empleado_id", flat=True)
        )
        emp_ids.update(
            LicenciaEmpleado.objects.filter(
                estado__in=["APROBADA", "EN_CURSO"],
                fecha_inicio__lte=fin,
                fecha_fin__gte=fecha_inicio,
                id_empleado__empresa__in=empresas_qs,
            ).values_list("id_empleado_id", flat=True)
        )
        empleados = list(Empleado.objects.filter(pk__in=emp_ids).select_related("empresa"))

    creados = 0
    fecha_actual = fecha_inicio
    while fecha_actual <= fin:
        for emp in empleados:
            existente = ResumenAsistenciaDiario.objects.filter(id_empleado=emp, fecha=fecha_actual).first()
            if existente is not None and (not recalcular or existente.estado_revision == "APROBADO"):
                continue

            registros = list(
                RegistroAsistencia.objects.filter(
                    id_empleado=emp,
                    fecha_hora_marcado__date=fecha_actual,
                ).order_by("fecha_hora_marcado")
            )
            asignacion = (
                AsignacionHorario.objects.filter(
                    id_empleado=emp,
                    activo=True,
                    fecha_inicio__lte=fecha_actual,
                )
                .filter(Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=fecha_actual))
                .select_related("id_horario")
                .order_by("-fecha_inicio")
                .first()
            )
            licencia = (
                LicenciaEmpleado.objects.filter(
                    id_empleado=emp,
                    estado__in=["APROBADA", "EN_CURSO"],
                    fecha_inicio__lte=fecha_actual,
                    fecha_fin__gte=fecha_actual,
                )
                .select_related("id_tipo_licencia")
                .first()
            )
            vacacion = VacacionIndividual.objects.filter(
                id_empleado=emp,
                estado__in=["APROBADA", "PAGADA"],
                fecha_inicio__lte=fecha_actual,
                fecha_fin__gte=fecha_actual,
                activo=True,
            ).first()
            es_feriado = es_fecha_feriado_empresa(emp.empresa, fecha_actual)

            calc = calcular_resumen_dia_empleado(
                empleado=emp,
                fecha=fecha_actual,
                registros=registros,
                asignacion=asignacion,
                es_feriado=es_feriado,
                licencia=licencia,
                vacacion=vacacion,
            )

            if existente is not None:
                for campo, valor in calc.items():
                    setattr(existente, campo, valor)
                existente.save()
                creados += 1
            else:
                ResumenAsistenciaDiario.objects.create(
                    id_empleado=emp,
                    fecha=fecha_actual,
                    estado_revision="PENDIENTE",
                    **calc,
                )
                creados += 1
        fecha_actual += timedelta(days=1)

    return creados
