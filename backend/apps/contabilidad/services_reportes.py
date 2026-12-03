"""Motor SQL de reportes financieros canónicos (Plan 08 §B.1 ítem 5 / PR-14).

Genera los cuatro reportes contables canónicos agregados en PostgreSQL, con
aritmética exacta en ``Decimal`` (R-CODE-4) y conversión doble opcional a USD:

- ``generar_balance_comprobacion``: saldo inicial + período + saldo final + jerarquía.
- ``generar_estado_resultados``: P&L operativo (excluye asientos ``es_cierre=True``).
- ``generar_balance_general``: Activos = Pasivos + Patrimonio + Resultado no cerrado.
- ``generar_libro_mayor_auxiliar``: por cuenta, contacto y/o diario con saldo corrido.
"""

from __future__ import annotations

import uuid
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Any

from django.db.models import DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import AsientoContable, CentroCosto, DetalleAsiento, DiarioContable, PlanCuentas

if TYPE_CHECKING:
    from apps.core.models import Contacto, Empresa

_CERO = Decimal("0.00")
_CENT = Decimal("0.01")
_TASA_UNO = Decimal("1.00000000")
_DEC_ZERO_EXPR = Value(_CERO, output_field=DecimalField(max_digits=18, decimal_places=2))
_SIN_TASA_USD_MSG = "Sin tasa USD disponible"

AMBITOS_REPORTE = frozenset({"CONSOLIDADO", "FISCAL", "GERENCIAL"})
MONEDAS_REPORTE = frozenset({"BASE", "PAIS", "REFERENCIA"})


class ReporteContableError(Exception):
    """Error de dominio o validación al construir un reporte contable."""


class ReporteTenantError(ReporteContableError):
    """Referencia a entidad inexistente o perteneciente a otro tenant."""


def _q2(valor: Decimal | int | str | None) -> Decimal:
    if valor is None:
        return _CERO
    dec = valor if isinstance(valor, Decimal) else Decimal(str(valor))
    return dec.quantize(_CENT, rounding=ROUND_HALF_UP)


def _validar_rango_fechas(fecha_desde: date | None, fecha_hasta: date | None) -> None:
    if fecha_desde is not None and fecha_hasta is not None and fecha_desde > fecha_hasta:
        raise ReporteContableError("La fecha desde no puede ser posterior a la fecha hasta.")


def _parse_uuid(raw: Any, campo: str) -> uuid.UUID:
    if isinstance(raw, uuid.UUID):
        return raw
    texto = str(raw).strip()
    if "\x00" in texto or not texto:
        raise ReporteContableError(f"El parámetro {campo} es inválido.")
    try:
        return uuid.UUID(texto)
    except (ValueError, TypeError) as exc:
        raise ReporteContableError(f"El parámetro {campo} no es un UUID válido.") from exc


def _resolver_diario(empresa: Empresa, id_diario: DiarioContable | uuid.UUID | str | None) -> DiarioContable | None:
    if id_diario is None or id_diario == "":
        return None
    if isinstance(id_diario, DiarioContable):
        if id_diario.id_empresa_id != empresa.pk:
            raise ReporteTenantError("El diario contable no pertenece a la empresa.")
        return id_diario
    diario_uuid = _parse_uuid(id_diario, "id_diario")
    diario = DiarioContable.objects.filter(pk=diario_uuid, id_empresa=empresa).first()
    if diario is None:
        raise ReporteTenantError("Diario contable no encontrado en la empresa.")
    return diario


def _resolver_cuenta(empresa: Empresa, id_cuenta: PlanCuentas | uuid.UUID | str | None) -> PlanCuentas | None:
    if id_cuenta is None or id_cuenta == "":
        return None
    if isinstance(id_cuenta, PlanCuentas):
        if id_cuenta.id_empresa_id != empresa.pk:
            raise ReporteTenantError("La cuenta contable no pertenece a la empresa.")
        return id_cuenta
    cuenta_uuid = _parse_uuid(id_cuenta, "id_cuenta_contable")
    cuenta = PlanCuentas.objects.filter(pk=cuenta_uuid, id_empresa=empresa).first()
    if cuenta is None:
        raise ReporteTenantError("Cuenta contable no encontrada en la empresa.")
    return cuenta


def _resolver_contacto(empresa: Empresa, id_contacto: Contacto | uuid.UUID | str | None) -> Contacto | None:
    from apps.core.models import Contacto

    if id_contacto is None or id_contacto == "":
        return None
    if isinstance(id_contacto, Contacto):
        if id_contacto.id_empresa_id != empresa.pk:
            raise ReporteTenantError("El contacto no pertenece a la empresa.")
        return id_contacto
    contacto_uuid = _parse_uuid(id_contacto, "id_contacto")
    contacto = Contacto.objects.filter(pk=contacto_uuid, id_empresa=empresa).first()
    if contacto is None:
        raise ReporteTenantError("Contacto no encontrado en la empresa.")
    return contacto


def _resolver_centro_costo(
    empresa: Empresa,
    id_centro_costo: CentroCosto | uuid.UUID | str | None,
) -> CentroCosto | None:
    if id_centro_costo is None or id_centro_costo == "":
        return None
    if isinstance(id_centro_costo, CentroCosto):
        if id_centro_costo.id_empresa_id != empresa.pk:
            raise ReporteTenantError("El centro de costo no pertenece a la empresa.")
        return id_centro_costo
    centro_uuid = _parse_uuid(id_centro_costo, "id_centro_costo")
    centro = CentroCosto.objects.filter(pk=centro_uuid, id_empresa=empresa).first()
    if centro is None:
        raise ReporteTenantError("Centro de costo no encontrado en la empresa.")
    return centro


def _validar_ambito_reporte(ambito: str | None) -> str:
    norm = str(ambito or "FISCAL").strip().upper()
    if norm not in AMBITOS_REPORTE:
        raise ReporteContableError(f"Ámbito de reporte inválido: {ambito!r}. Válidos: {sorted(AMBITOS_REPORTE)}.")
    return norm


def _validar_moneda_reporte(moneda: str | None) -> str:
    norm = str(moneda or "BASE").strip().upper()
    if norm not in MONEDAS_REPORTE:
        raise ReporteContableError(f"Moneda de reporte inválida: {moneda!r}. Válidas: {sorted(MONEDAS_REPORTE)}.")
    return norm


def _expresiones_debe_haber(empresa: Empresa, moneda: str) -> tuple[Any, Any]:
    if moneda == "BASE":
        return F("debe"), F("haber")
    if moneda == "PAIS":
        base_id = getattr(empresa, "id_moneda_base_id", None)
        pais_id = getattr(empresa, "id_moneda_pais_id", None)
        if base_id is not None and pais_id is not None and base_id == pais_id:
            return Coalesce("debe_pais", "debe", _DEC_ZERO_EXPR), Coalesce("haber_pais", "haber", _DEC_ZERO_EXPR)
        return Coalesce("debe_pais", _DEC_ZERO_EXPR), Coalesce("haber_pais", _DEC_ZERO_EXPR)
    return Coalesce("debe_referencia", _DEC_ZERO_EXPR), Coalesce("haber_referencia", _DEC_ZERO_EXPR)


def _valores_linea_moneda(det: DetalleAsiento, empresa: Empresa, moneda: str) -> tuple[Decimal, Decimal]:
    if moneda == "BASE":
        return _q2(det.debe), _q2(det.haber)
    if moneda == "PAIS":
        base_id = getattr(empresa, "id_moneda_base_id", None)
        pais_id = getattr(empresa, "id_moneda_pais_id", None)
        if base_id is not None and pais_id is not None and base_id == pais_id:
            debe_val = det.debe_pais if det.debe_pais is not None else det.debe
            haber_val = det.haber_pais if det.haber_pais is not None else det.haber
            return _q2(debe_val), _q2(haber_val)
        return _q2(det.debe_pais), _q2(det.haber_pais)
    return _q2(det.debe_referencia), _q2(det.haber_referencia)


def _aplicar_filtros_dual_analitico(
    qs: Any,
    *,
    ambito: str,
    centro_costo: CentroCosto | None,
) -> Any:
    if ambito != "CONSOLIDADO":
        qs = qs.filter(id_asiento__ambito=ambito)
    if centro_costo is not None:
        qs = qs.filter(id_centro_costo=centro_costo)
    return qs


def _meta_dual_y_analitica(
    *,
    ambito: str,
    moneda: str,
    centro_costo: CentroCosto | None,
) -> dict[str, Any]:
    return {
        "ambito": ambito,
        "moneda_reporte": moneda,
        "id_centro_costo": str(centro_costo.pk) if centro_costo is not None else None,
        "centro_costo_nombre": centro_costo.nombre if centro_costo is not None else "",
    }


def _moneda_origen_reporte(empresa: Empresa, moneda: str) -> Any:
    if moneda == "BASE":
        return getattr(empresa, "id_moneda_base", None)
    if moneda == "PAIS":
        return getattr(empresa, "id_moneda_pais", None)
    from apps.finanzas.services_trimonetario import obtener_moneda_referencia_empresa

    return obtener_moneda_referencia_empresa(empresa)


def _resolver_conversion_usd(
    empresa: Empresa,
    fecha_ref: date | None = None,
    *,
    moneda: str = "BASE",
) -> tuple[Decimal | None, bool, bool]:
    """Resuelve ``(tasa, usd_disponible, es_inversa)`` para convertir montos de la moneda del reporte a USD.

    - Si ``es_inversa=False``: ``tasa`` expresa cuántas unidades de la moneda del reporte
      equivalen a 1 USD (``monto_usd = monto / tasa``).
    - Si ``es_inversa=True``: ``tasa`` proviene de una ``TasaCambio`` almacenada como
      ``moneda_reporte -> USD`` (``monto_usd = monto * tasa``).
    """
    from apps.finanzas.models import Moneda
    from apps.finanzas.services import TasaCambioError, obtener_tasa_cambio

    moneda_origen = _moneda_origen_reporte(empresa, moneda)
    if moneda_origen is None:
        return None, False, False

    if (moneda_origen.codigo_iso or "").upper() == "USD":
        return _TASA_UNO, True, False

    moneda_usd = Moneda.objects.filter(codigo_iso="USD", activo=True).order_by("-es_generica", "pk").first()
    if moneda_usd is None:
        return None, False, False

    ref = fecha_ref or timezone.localdate()

    try:
        tasa_directa = obtener_tasa_cambio(moneda_usd, moneda_origen, empresa=empresa, fecha=ref)
        valor_directa = Decimal(str(tasa_directa.valor_tasa))
        if valor_directa > Decimal("0"):
            return valor_directa, True, False
    except TasaCambioError:
        pass

    try:
        tasa_inversa = obtener_tasa_cambio(moneda_origen, moneda_usd, empresa=empresa, fecha=ref)
        valor_inversa = Decimal(str(tasa_inversa.valor_tasa))
        if valor_inversa > Decimal("0"):
            return valor_inversa, True, True
    except TasaCambioError:
        pass

    return None, False, False


def _resolver_tasa_usd(
    empresa: Empresa,
    fecha_ref: date | None = None,
    *,
    moneda: str = "BASE",
) -> tuple[Decimal | None, bool]:
    """Retorna ``(tasa_usd, usd_disponible)`` sin inventar 1:1 cuando falta tasa."""
    tasa, disponible, _es_inversa = _resolver_conversion_usd(empresa, fecha_ref=fecha_ref, moneda=moneda)
    return tasa, disponible


def _convertir_a_usd(monto: Decimal, tasa: Decimal | None, *, es_inversa: bool) -> Decimal | None:
    if tasa is None or tasa <= Decimal("0"):
        return None
    if es_inversa:
        return (monto * tasa).quantize(_CENT, rounding=ROUND_HALF_UP)
    return (monto / tasa).quantize(_CENT, rounding=ROUND_HALF_UP)


def _metadata_moneda_y_usd(
    empresa: Empresa,
    *,
    incluir_equivalentes_usd: bool,
    fecha_ref: date | None,
    moneda: str = "BASE",
) -> tuple[dict[str, Any], Decimal | None, bool, bool]:
    moneda_base = getattr(empresa, "id_moneda_base", None)
    moneda_codigo = str(moneda_base.codigo_iso) if moneda_base is not None else ""
    moneda_simbolo = str(moneda_base.simbolo) if moneda_base is not None else ""

    tasa_usd: Decimal | None = None
    usd_disponible = False
    es_inversa = False
    usd_mensaje = ""

    if incluir_equivalentes_usd:
        tasa_usd, usd_disponible, es_inversa = _resolver_conversion_usd(
            empresa,
            fecha_ref=fecha_ref,
            moneda=moneda,
        )
        if not usd_disponible:
            usd_mensaje = _SIN_TASA_USD_MSG

    meta: dict[str, Any] = {
        "moneda_base": moneda_codigo,
        "moneda_base_simbolo": moneda_simbolo,
        "incluir_equivalentes_usd": incluir_equivalentes_usd,
        "usd_disponible": usd_disponible,
        "tasa_usd": tasa_usd,
        "tasa_usd_inversa": es_inversa if usd_disponible else False,
        "usd_mensaje": usd_mensaje,
    }
    return meta, tasa_usd, usd_disponible, es_inversa


def _saldo_por_naturaleza(naturaleza: str, debe: Decimal, haber: Decimal) -> Decimal:
    """Devuelve el saldo positivo según naturaleza contable (DEUDORA=D-H, ACREEDORA=H-D)."""
    if str(naturaleza).upper() == "ACREEDORA":
        return _q2(haber - debe)
    return _q2(debe - haber)


def _cargar_plan_cuentas_empresa(empresa: Empresa) -> dict[str, PlanCuentas]:
    return {str(c.pk): c for c in PlanCuentas.objects.filter(id_empresa=empresa)}


def _acumular_rollup_cuentas(
    plan_map: dict[str, PlanCuentas],
    hojas: dict[str, dict[str, Decimal]],
    *,
    tipos_permitidos: frozenset[str] | None = None,
) -> tuple[dict[str, dict[str, Decimal]], set[str]]:
    """Propaga montos de cuentas hijas imputables hacia sus cuentas padre."""
    acum: dict[str, dict[str, Decimal]] = {}
    padres_con_hijas: set[str] = set()

    for cta_id, vals in hojas.items():
        actual_id: str | None = cta_id
        visitados: set[str] = set()
        es_raiz_hoja = True
        while actual_id and actual_id not in visitados:
            visitados.add(actual_id)
            cta_obj = plan_map.get(actual_id)
            if cta_obj is None:
                break
            if tipos_permitidos is not None and str(cta_obj.tipo_cuenta) not in tipos_permitidos:
                break
            if not es_raiz_hoja:
                padres_con_hijas.add(actual_id)
            bucket = acum.setdefault(actual_id, {k: _CERO for k in vals})
            for k, v in vals.items():
                bucket[k] = _q2(bucket[k] + v)
            padre_pk = getattr(cta_obj, "id_cuenta_padre_id", None)
            actual_id = str(padre_pk) if padre_pk is not None else None
            es_raiz_hoja = False

    return acum, padres_con_hijas


def generar_balance_comprobacion(
    empresa: Empresa,
    *,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    id_diario: DiarioContable | uuid.UUID | str | None = None,
    incluir_equivalentes_usd: bool = False,
    ambito: str = "FISCAL",
    moneda: str = "BASE",
    id_centro_costo: CentroCosto | uuid.UUID | str | None = None,
    incluir_cierre: bool = False,
) -> dict[str, Any]:
    """Genera el Balance de Comprobación agregado en PostgreSQL con rollup jerárquico."""
    _validar_rango_fechas(fecha_desde, fecha_hasta)
    ambito_norm = _validar_ambito_reporte(ambito)
    moneda_norm = _validar_moneda_reporte(moneda)
    diario = _resolver_diario(empresa, id_diario)
    centro_costo = _resolver_centro_costo(empresa, id_centro_costo)
    debe_expr, haber_expr = _expresiones_debe_haber(empresa, moneda_norm)

    meta_usd, tasa_usd, usd_disponible, es_inversa = _metadata_moneda_y_usd(
        empresa,
        incluir_equivalentes_usd=incluir_equivalentes_usd,
        fecha_ref=fecha_hasta,
        moneda=moneda_norm,
    )

    qs = DetalleAsiento.objects.filter(
        id_asiento__id_empresa=empresa,
        id_asiento__estado_asiento="APROBADO",
    )
    if not incluir_cierre:
        qs = qs.filter(id_asiento__es_cierre=False)
    if diario is not None:
        qs = qs.filter(id_asiento__id_diario=diario)
    if fecha_hasta is not None:
        qs = qs.filter(id_asiento__fecha_asiento__lte=fecha_hasta)
    qs = _aplicar_filtros_dual_analitico(qs, ambito=ambito_norm, centro_costo=centro_costo)

    if fecha_desde is not None:
        agregados = qs.values(
            "id_cuenta_contable",
            "id_cuenta_contable__codigo_cuenta",
            "id_cuenta_contable__nombre_cuenta",
            "id_cuenta_contable__tipo_cuenta",
            "id_cuenta_contable__naturaleza",
            "id_cuenta_contable__nivel",
            "id_cuenta_contable__id_cuenta_padre",
        ).annotate(
            debe_inicial=Coalesce(Sum(debe_expr, filter=Q(id_asiento__fecha_asiento__lt=fecha_desde)), _DEC_ZERO_EXPR),
            haber_inicial=Coalesce(
                Sum(haber_expr, filter=Q(id_asiento__fecha_asiento__lt=fecha_desde)), _DEC_ZERO_EXPR
            ),
            debe_periodo=Coalesce(
                Sum(debe_expr, filter=Q(id_asiento__fecha_asiento__gte=fecha_desde)), _DEC_ZERO_EXPR
            ),
            haber_periodo=Coalesce(
                Sum(haber_expr, filter=Q(id_asiento__fecha_asiento__gte=fecha_desde)), _DEC_ZERO_EXPR
            ),
        )
    else:
        agregados = qs.values(
            "id_cuenta_contable",
            "id_cuenta_contable__codigo_cuenta",
            "id_cuenta_contable__nombre_cuenta",
            "id_cuenta_contable__tipo_cuenta",
            "id_cuenta_contable__naturaleza",
            "id_cuenta_contable__nivel",
            "id_cuenta_contable__id_cuenta_padre",
        ).annotate(
            debe_inicial=_DEC_ZERO_EXPR,
            haber_inicial=_DEC_ZERO_EXPR,
            debe_periodo=Coalesce(Sum(debe_expr), _DEC_ZERO_EXPR),
            haber_periodo=Coalesce(Sum(haber_expr), _DEC_ZERO_EXPR),
        )

    filas = list(agregados.order_by("id_cuenta_contable__codigo_cuenta", "id_cuenta_contable"))
    plan_map = _cargar_plan_cuentas_empresa(empresa)
    hojas: dict[str, dict[str, Decimal]] = {}

    total_debe_inicial = _CERO
    total_haber_inicial = _CERO
    total_saldo_inicial_deudor = _CERO
    total_saldo_inicial_acreedor = _CERO
    total_debe = _CERO
    total_haber = _CERO
    total_debe_final_acum = _CERO
    total_haber_final_acum = _CERO
    total_saldo_final_deudor = _CERO
    total_saldo_final_acreedor = _CERO

    for fila in filas:
        cta_id = str(fila["id_cuenta_contable"])
        debe_ini = _q2(fila["debe_inicial"])
        haber_ini = _q2(fila["haber_inicial"])
        debe_per = _q2(fila["debe_periodo"])
        haber_per = _q2(fila["haber_periodo"])

        hojas[cta_id] = {
            "debe_inicial": debe_ini,
            "haber_inicial": haber_ini,
            "debe_periodo": debe_per,
            "haber_periodo": haber_per,
        }

        saldo_ini = _q2(debe_ini - haber_ini)
        debe_acum = _q2(debe_ini + debe_per)
        haber_acum = _q2(haber_ini + haber_per)
        saldo_final = _q2(debe_acum - haber_acum)

        total_debe_inicial = _q2(total_debe_inicial + debe_ini)
        total_haber_inicial = _q2(total_haber_inicial + haber_ini)
        total_saldo_inicial_deudor = _q2(total_saldo_inicial_deudor + (saldo_ini if saldo_ini > _CERO else _CERO))
        total_saldo_inicial_acreedor = _q2(
            total_saldo_inicial_acreedor + (abs(saldo_ini) if saldo_ini < _CERO else _CERO)
        )
        total_debe = _q2(total_debe + debe_per)
        total_haber = _q2(total_haber + haber_per)
        total_debe_final_acum = _q2(total_debe_final_acum + debe_acum)
        total_haber_final_acum = _q2(total_haber_final_acum + haber_acum)
        total_saldo_final_deudor = _q2(total_saldo_final_deudor + (saldo_final if saldo_final > _CERO else _CERO))
        total_saldo_final_acreedor = _q2(
            total_saldo_final_acreedor + (abs(saldo_final) if saldo_final < _CERO else _CERO)
        )

    acum, padres_con_hijas = _acumular_rollup_cuentas(plan_map, hojas)
    cuentas: list[dict[str, Any]] = []
    for cta_id, vals in acum.items():
        cta_obj = plan_map[cta_id]
        debe_ini = vals["debe_inicial"]
        haber_ini = vals["haber_inicial"]
        debe_per = vals["debe_periodo"]
        haber_per = vals["haber_periodo"]

        saldo_ini = _q2(debe_ini - haber_ini)
        saldo_ini_deudor = saldo_ini if saldo_ini > _CERO else _CERO
        saldo_ini_acreedor = abs(saldo_ini) if saldo_ini < _CERO else _CERO

        debe_acum = _q2(debe_ini + debe_per)
        haber_acum = _q2(haber_ini + haber_per)
        saldo_final = _q2(debe_acum - haber_acum)
        saldo_nat = _saldo_por_naturaleza(cta_obj.naturaleza, debe_acum, haber_acum)
        saldo_fin_deudor = saldo_final if saldo_final > _CERO else _CERO
        saldo_fin_acreedor = abs(saldo_final) if saldo_final < _CERO else _CERO

        padre_id = cta_obj.id_cuenta_padre_id
        item: dict[str, Any] = {
            "id_cuenta_contable": cta_id,
            "id_cuenta_padre": str(padre_id) if padre_id is not None else None,
            "codigo_cuenta": str(cta_obj.codigo_cuenta),
            "nombre_cuenta": str(cta_obj.nombre_cuenta),
            "tipo_cuenta": str(cta_obj.tipo_cuenta),
            "naturaleza": str(cta_obj.naturaleza),
            "nivel": int(cta_obj.nivel),
            "es_imputable": bool(cta_obj.es_imputable),
            "es_totalizador": cta_id in padres_con_hijas or not bool(cta_obj.es_imputable),
            "debe_inicial": debe_ini,
            "haber_inicial": haber_ini,
            "saldo_inicial": saldo_ini,
            "saldo_inicial_deudor": saldo_ini_deudor,
            "saldo_inicial_acreedor": saldo_ini_acreedor,
            "debe": debe_per,
            "haber": haber_per,
            "debe_periodo": debe_per,
            "haber_periodo": haber_per,
            "debe_final_acum": debe_acum,
            "haber_final_acum": haber_acum,
            "saldo": saldo_final,
            "saldo_naturaleza": saldo_nat,
            "saldo_final_deudor": saldo_fin_deudor,
            "saldo_final_acreedor": saldo_fin_acreedor,
        }
        if incluir_equivalentes_usd:
            item.update(
                {
                    "debe_inicial_usd": _convertir_a_usd(debe_ini, tasa_usd, es_inversa=es_inversa)
                    if usd_disponible
                    else None,
                    "haber_inicial_usd": _convertir_a_usd(haber_ini, tasa_usd, es_inversa=es_inversa)
                    if usd_disponible
                    else None,
                    "saldo_inicial_usd": _convertir_a_usd(saldo_ini, tasa_usd, es_inversa=es_inversa)
                    if usd_disponible
                    else None,
                    "debe_usd": _convertir_a_usd(debe_per, tasa_usd, es_inversa=es_inversa)
                    if usd_disponible
                    else None,
                    "haber_usd": _convertir_a_usd(haber_per, tasa_usd, es_inversa=es_inversa)
                    if usd_disponible
                    else None,
                    "debe_final_acum_usd": _convertir_a_usd(debe_acum, tasa_usd, es_inversa=es_inversa)
                    if usd_disponible
                    else None,
                    "haber_final_acum_usd": _convertir_a_usd(haber_acum, tasa_usd, es_inversa=es_inversa)
                    if usd_disponible
                    else None,
                    "saldo_usd": _convertir_a_usd(saldo_final, tasa_usd, es_inversa=es_inversa)
                    if usd_disponible
                    else None,
                }
            )
        cuentas.append(item)

    cuentas.sort(key=lambda c: (c["codigo_cuenta"], c["id_cuenta_contable"]))
    cuadrado = total_debe == total_haber and total_debe_final_acum == total_haber_final_acum

    resultado: dict[str, Any] = {
        "empresa_id": str(empresa.pk),
        "fecha_desde": fecha_desde.isoformat() if fecha_desde is not None else None,
        "fecha_hasta": fecha_hasta.isoformat() if fecha_hasta is not None else None,
        "id_diario": str(diario.pk) if diario is not None else None,
        "diario_nombre": diario.nombre if diario is not None else "",
        **_meta_dual_y_analitica(ambito=ambito_norm, moneda=moneda_norm, centro_costo=centro_costo),
        **meta_usd,
        "cuentas": cuentas,
        "total_debe_inicial": total_debe_inicial,
        "total_haber_inicial": total_haber_inicial,
        "total_saldo_inicial_deudor": total_saldo_inicial_deudor,
        "total_saldo_inicial_acreedor": total_saldo_inicial_acreedor,
        "total_debe": total_debe,
        "total_haber": total_haber,
        "total_debe_periodo": total_debe,
        "total_haber_periodo": total_haber,
        "total_debe_final_acum": total_debe_final_acum,
        "total_haber_final_acum": total_haber_final_acum,
        "total_saldo_final_deudor": total_saldo_final_deudor,
        "total_saldo_final_acreedor": total_saldo_final_acreedor,
        "cuadrado": cuadrado,
    }
    if incluir_equivalentes_usd:
        resultado.update(
            {
                "total_debe_inicial_usd": _convertir_a_usd(total_debe_inicial, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_haber_inicial_usd": _convertir_a_usd(total_haber_inicial, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_saldo_inicial_deudor_usd": _convertir_a_usd(
                    total_saldo_inicial_deudor, tasa_usd, es_inversa=es_inversa
                )
                if usd_disponible
                else None,
                "total_saldo_inicial_acreedor_usd": _convertir_a_usd(
                    total_saldo_inicial_acreedor, tasa_usd, es_inversa=es_inversa
                )
                if usd_disponible
                else None,
                "total_debe_usd": _convertir_a_usd(total_debe, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_haber_usd": _convertir_a_usd(total_haber, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_debe_final_acum_usd": _convertir_a_usd(total_debe_final_acum, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_haber_final_acum_usd": _convertir_a_usd(total_haber_final_acum, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_saldo_final_deudor_usd": _convertir_a_usd(
                    total_saldo_final_deudor, tasa_usd, es_inversa=es_inversa
                )
                if usd_disponible
                else None,
                "total_saldo_final_acreedor_usd": _convertir_a_usd(
                    total_saldo_final_acreedor, tasa_usd, es_inversa=es_inversa
                )
                if usd_disponible
                else None,
            }
        )
    return resultado


def generar_estado_resultados(
    empresa: Empresa,
    *,
    fecha_desde: date,
    fecha_hasta: date,
    incluir_equivalentes_usd: bool = False,
    ambito: str = "FISCAL",
    moneda: str = "BASE",
    id_centro_costo: CentroCosto | uuid.UUID | str | None = None,
    incluir_cierre: bool = False,
) -> dict[str, Any]:
    """Genera el Estado de Resultados (P&L) con rollup jerárquico y respeto a ``naturaleza``."""
    _validar_rango_fechas(fecha_desde, fecha_hasta)
    ambito_norm = _validar_ambito_reporte(ambito)
    moneda_norm = _validar_moneda_reporte(moneda)
    centro_costo = _resolver_centro_costo(empresa, id_centro_costo)
    debe_expr, haber_expr = _expresiones_debe_haber(empresa, moneda_norm)

    meta_usd, tasa_usd, usd_disponible, es_inversa = _metadata_moneda_y_usd(
        empresa,
        incluir_equivalentes_usd=incluir_equivalentes_usd,
        fecha_ref=fecha_hasta,
        moneda=moneda_norm,
    )

    qs = DetalleAsiento.objects.filter(
        id_asiento__id_empresa=empresa,
        id_asiento__estado_asiento="APROBADO",
        id_asiento__fecha_asiento__gte=fecha_desde,
        id_asiento__fecha_asiento__lte=fecha_hasta,
        id_cuenta_contable__tipo_cuenta__in=["INGRESO", "COSTO", "GASTO"],
    )
    if not incluir_cierre:
        qs = qs.filter(id_asiento__es_cierre=False)
    qs = _aplicar_filtros_dual_analitico(qs, ambito=ambito_norm, centro_costo=centro_costo)
    filas = list(
        qs.values(
            "id_cuenta_contable",
            "id_cuenta_contable__codigo_cuenta",
            "id_cuenta_contable__nombre_cuenta",
            "id_cuenta_contable__tipo_cuenta",
            "id_cuenta_contable__naturaleza",
            "id_cuenta_contable__nivel",
            "id_cuenta_contable__id_cuenta_padre",
        )
        .annotate(
            sum_debe=Coalesce(Sum(debe_expr), _DEC_ZERO_EXPR),
            sum_haber=Coalesce(Sum(haber_expr), _DEC_ZERO_EXPR),
        )
        .order_by("id_cuenta_contable__codigo_cuenta", "id_cuenta_contable")
    )

    plan_map = _cargar_plan_cuentas_empresa(empresa)
    hojas: dict[str, dict[str, Decimal]] = {}
    total_ingresos = _CERO
    total_costos = _CERO
    total_gastos = _CERO

    for fila in filas:
        cta_id = str(fila["id_cuenta_contable"])
        tipo = str(fila["id_cuenta_contable__tipo_cuenta"])
        debe = _q2(fila["sum_debe"])
        haber = _q2(fila["sum_haber"])
        hojas[cta_id] = {"debe": debe, "haber": haber}
        if tipo == "INGRESO":
            total_ingresos = _q2(total_ingresos + (haber - debe))
        elif tipo == "COSTO":
            total_costos = _q2(total_costos + (debe - haber))
        else:
            total_gastos = _q2(total_gastos + (debe - haber))

    acum, padres_con_hijas = _acumular_rollup_cuentas(
        plan_map,
        hojas,
        tipos_permitidos=frozenset({"INGRESO", "COSTO", "GASTO"}),
    )

    ingresos: list[dict[str, Any]] = []
    costos: list[dict[str, Any]] = []
    gastos: list[dict[str, Any]] = []

    for cta_id, vals in acum.items():
        cta_obj = plan_map[cta_id]
        tipo = str(cta_obj.tipo_cuenta)
        naturaleza = str(cta_obj.naturaleza)
        debe = vals["debe"]
        haber = vals["haber"]
        saldo_nat = _saldo_por_naturaleza(naturaleza, debe, haber)
        padre_id = cta_obj.id_cuenta_padre_id

        item: dict[str, Any] = {
            "id_cuenta_contable": cta_id,
            "id_cuenta_padre": str(padre_id) if padre_id is not None else None,
            "codigo_cuenta": str(cta_obj.codigo_cuenta),
            "nombre_cuenta": str(cta_obj.nombre_cuenta),
            "tipo_cuenta": tipo,
            "naturaleza": naturaleza,
            "nivel": int(cta_obj.nivel),
            "es_imputable": bool(cta_obj.es_imputable),
            "es_totalizador": cta_id in padres_con_hijas or not bool(cta_obj.es_imputable),
            "debe": debe,
            "haber": haber,
            "saldo": saldo_nat,
        }
        if incluir_equivalentes_usd:
            item["saldo_usd"] = (
                _convertir_a_usd(saldo_nat, tasa_usd, es_inversa=es_inversa) if usd_disponible else None
            )

        if tipo == "INGRESO":
            ingresos.append(item)
        elif tipo == "COSTO":
            costos.append(item)
        else:
            gastos.append(item)

    ingresos.sort(key=lambda c: (c["codigo_cuenta"], c["id_cuenta_contable"]))
    costos.sort(key=lambda c: (c["codigo_cuenta"], c["id_cuenta_contable"]))
    gastos.sort(key=lambda c: (c["codigo_cuenta"], c["id_cuenta_contable"]))

    utilidad_bruta = _q2(total_ingresos - total_costos)
    resultado_neto = _q2(total_ingresos - total_costos - total_gastos)

    resultado: dict[str, Any] = {
        "empresa_id": str(empresa.pk),
        "fecha_desde": fecha_desde.isoformat(),
        "fecha_hasta": fecha_hasta.isoformat(),
        "incluir_cierre": bool(incluir_cierre),
        **_meta_dual_y_analitica(ambito=ambito_norm, moneda=moneda_norm, centro_costo=centro_costo),
        **meta_usd,
        "ingresos": ingresos,
        "costos": costos,
        "gastos": gastos,
        "total_ingresos": total_ingresos,
        "total_costos": total_costos,
        "total_gastos": total_gastos,
        "utilidad_bruta": utilidad_bruta,
        "resultado_neto": resultado_neto,
    }
    if incluir_equivalentes_usd:
        resultado.update(
            {
                "total_ingresos_usd": _convertir_a_usd(total_ingresos, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_costos_usd": _convertir_a_usd(total_costos, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_gastos_usd": _convertir_a_usd(total_gastos, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "utilidad_bruta_usd": _convertir_a_usd(utilidad_bruta, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "resultado_neto_usd": _convertir_a_usd(resultado_neto, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
            }
        )
    return resultado


def generar_balance_general(
    empresa: Empresa,
    *,
    fecha_corte: date,
    incluir_equivalentes_usd: bool = False,
    ambito: str = "FISCAL",
    moneda: str = "BASE",
    id_centro_costo: CentroCosto | uuid.UUID | str | None = None,
) -> dict[str, Any]:
    """Genera el Balance General acumulado hasta ``fecha_corte`` con rollup y ecuación patrimonial."""
    ambito_norm = _validar_ambito_reporte(ambito)
    moneda_norm = _validar_moneda_reporte(moneda)
    centro_costo = _resolver_centro_costo(empresa, id_centro_costo)
    debe_expr, haber_expr = _expresiones_debe_haber(empresa, moneda_norm)

    meta_usd, tasa_usd, usd_disponible, es_inversa = _metadata_moneda_y_usd(
        empresa,
        incluir_equivalentes_usd=incluir_equivalentes_usd,
        fecha_ref=fecha_corte,
        moneda=moneda_norm,
    )

    qs = DetalleAsiento.objects.filter(
        id_asiento__id_empresa=empresa,
        id_asiento__estado_asiento="APROBADO",
        id_asiento__fecha_asiento__lte=fecha_corte,
    )
    qs = _aplicar_filtros_dual_analitico(qs, ambito=ambito_norm, centro_costo=centro_costo)
    filas = list(
        qs.values(
            "id_cuenta_contable",
            "id_cuenta_contable__codigo_cuenta",
            "id_cuenta_contable__nombre_cuenta",
            "id_cuenta_contable__tipo_cuenta",
            "id_cuenta_contable__naturaleza",
            "id_cuenta_contable__nivel",
            "id_cuenta_contable__id_cuenta_padre",
        )
        .annotate(
            sum_debe=Coalesce(Sum(debe_expr), _DEC_ZERO_EXPR),
            sum_haber=Coalesce(Sum(haber_expr), _DEC_ZERO_EXPR),
        )
        .order_by("id_cuenta_contable__codigo_cuenta", "id_cuenta_contable")
    )

    plan_map = _cargar_plan_cuentas_empresa(empresa)
    hojas_balance: dict[str, dict[str, Decimal]] = {}

    total_activos = _CERO
    total_pasivos = _CERO
    total_patrimonio = _CERO
    ingresos_no_cerrados = _CERO
    costos_gastos_no_cerrados = _CERO

    for fila in filas:
        cta_id = str(fila["id_cuenta_contable"])
        tipo = str(fila["id_cuenta_contable__tipo_cuenta"])
        debe = _q2(fila["sum_debe"])
        haber = _q2(fila["sum_haber"])

        if tipo == "INGRESO":
            ingresos_no_cerrados = _q2(ingresos_no_cerrados + (haber - debe))
            continue
        if tipo in ("COSTO", "GASTO"):
            costos_gastos_no_cerrados = _q2(costos_gastos_no_cerrados + (debe - haber))
            continue

        hojas_balance[cta_id] = {"debe": debe, "haber": haber}
        if tipo == "ACTIVO":
            total_activos = _q2(total_activos + (debe - haber))
        elif tipo == "PASIVO":
            total_pasivos = _q2(total_pasivos + (haber - debe))
        elif tipo == "PATRIMONIO":
            total_patrimonio = _q2(total_patrimonio + (haber - debe))

    acum, padres_con_hijas = _acumular_rollup_cuentas(
        plan_map,
        hojas_balance,
        tipos_permitidos=frozenset({"ACTIVO", "PASIVO", "PATRIMONIO"}),
    )

    activos: list[dict[str, Any]] = []
    pasivos: list[dict[str, Any]] = []
    patrimonio: list[dict[str, Any]] = []

    for cta_id, vals in acum.items():
        cta_obj = plan_map[cta_id]
        tipo = str(cta_obj.tipo_cuenta)
        naturaleza = str(cta_obj.naturaleza)
        debe = vals["debe"]
        haber = vals["haber"]
        saldo_nat = _saldo_por_naturaleza(naturaleza, debe, haber)
        padre_id = cta_obj.id_cuenta_padre_id

        item: dict[str, Any] = {
            "id_cuenta_contable": cta_id,
            "id_cuenta_padre": str(padre_id) if padre_id is not None else None,
            "codigo_cuenta": str(cta_obj.codigo_cuenta),
            "nombre_cuenta": str(cta_obj.nombre_cuenta),
            "tipo_cuenta": tipo,
            "naturaleza": naturaleza,
            "nivel": int(cta_obj.nivel),
            "es_imputable": bool(cta_obj.es_imputable),
            "es_totalizador": cta_id in padres_con_hijas or not bool(cta_obj.es_imputable),
            "debe": debe,
            "haber": haber,
            "saldo": saldo_nat,
        }
        if incluir_equivalentes_usd:
            item["saldo_usd"] = (
                _convertir_a_usd(saldo_nat, tasa_usd, es_inversa=es_inversa) if usd_disponible else None
            )

        if tipo == "ACTIVO":
            activos.append(item)
        elif tipo == "PASIVO":
            pasivos.append(item)
        elif tipo == "PATRIMONIO":
            patrimonio.append(item)

    activos.sort(key=lambda c: (c["codigo_cuenta"], c["id_cuenta_contable"]))
    pasivos.sort(key=lambda c: (c["codigo_cuenta"], c["id_cuenta_contable"]))
    patrimonio.sort(key=lambda c: (c["codigo_cuenta"], c["id_cuenta_contable"]))

    resultado_periodo = _q2(ingresos_no_cerrados - costos_gastos_no_cerrados)
    total_pasivo_patrimonio_y_resultado = _q2(total_pasivos + total_patrimonio + resultado_periodo)
    ecuacion_cuadrada = total_activos == total_pasivo_patrimonio_y_resultado

    resultado: dict[str, Any] = {
        "empresa_id": str(empresa.pk),
        "fecha_corte": fecha_corte.isoformat(),
        **_meta_dual_y_analitica(ambito=ambito_norm, moneda=moneda_norm, centro_costo=centro_costo),
        **meta_usd,
        "activos": activos,
        "pasivos": pasivos,
        "patrimonio": patrimonio,
        "total_activos": total_activos,
        "total_pasivos": total_pasivos,
        "total_patrimonio": total_patrimonio,
        "resultado_periodo": resultado_periodo,
        "total_pasivo_patrimonio_y_resultado": total_pasivo_patrimonio_y_resultado,
        "ecuacion_cuadrada": ecuacion_cuadrada,
    }
    if incluir_equivalentes_usd:
        resultado.update(
            {
                "total_activos_usd": _convertir_a_usd(total_activos, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_pasivos_usd": _convertir_a_usd(total_pasivos, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_patrimonio_usd": _convertir_a_usd(total_patrimonio, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "resultado_periodo_usd": _convertir_a_usd(resultado_periodo, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_pasivo_patrimonio_y_resultado_usd": _convertir_a_usd(
                    total_pasivo_patrimonio_y_resultado, tasa_usd, es_inversa=es_inversa
                )
                if usd_disponible
                else None,
            }
        )
    return resultado


def generar_libro_mayor_auxiliar(
    empresa: Empresa,
    *,
    id_cuenta_contable: PlanCuentas | uuid.UUID | str | None = None,
    id_contacto: Contacto | uuid.UUID | str | None = None,
    id_diario: DiarioContable | uuid.UUID | str | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    limit: int = 1000,
    incluir_equivalentes_usd: bool = False,
    ambito: str = "FISCAL",
    moneda: str = "BASE",
    id_centro_costo: CentroCosto | uuid.UUID | str | None = None,
) -> dict[str, Any]:
    """Genera el Libro Mayor Auxiliar con saldo inicial SQL y saldo corrido en ``Decimal``."""
    _validar_rango_fechas(fecha_desde, fecha_hasta)
    if limit < 1 or limit > 5000:
        raise ReporteContableError("El parámetro limit debe estar entre 1 y 5000.")

    ambito_norm = _validar_ambito_reporte(ambito)
    moneda_norm = _validar_moneda_reporte(moneda)
    cuenta = _resolver_cuenta(empresa, id_cuenta_contable)
    contacto = _resolver_contacto(empresa, id_contacto)
    diario = _resolver_diario(empresa, id_diario)
    centro_costo = _resolver_centro_costo(empresa, id_centro_costo)
    debe_expr, haber_expr = _expresiones_debe_haber(empresa, moneda_norm)

    meta_usd, tasa_usd, usd_disponible, es_inversa = _metadata_moneda_y_usd(
        empresa,
        incluir_equivalentes_usd=incluir_equivalentes_usd,
        fecha_ref=fecha_hasta,
        moneda=moneda_norm,
    )

    base_qs = DetalleAsiento.objects.filter(
        id_asiento__id_empresa=empresa,
        id_asiento__estado_asiento="APROBADO",
    )
    if cuenta is not None:
        base_qs = base_qs.filter(id_cuenta_contable=cuenta)
    if contacto is not None:
        base_qs = base_qs.filter(id_contacto=contacto)
    if diario is not None:
        base_qs = base_qs.filter(id_asiento__id_diario=diario)
    base_qs = _aplicar_filtros_dual_analitico(base_qs, ambito=ambito_norm, centro_costo=centro_costo)

    saldo_inicial = _CERO
    if fecha_desde is not None:
        agg_ini = base_qs.filter(id_asiento__fecha_asiento__lt=fecha_desde).aggregate(
            sum_debe=Coalesce(Sum(debe_expr), _DEC_ZERO_EXPR),
            sum_haber=Coalesce(Sum(haber_expr), _DEC_ZERO_EXPR),
        )
        saldo_inicial = _q2(_q2(agg_ini["sum_debe"]) - _q2(agg_ini["sum_haber"]))

    periodo_qs = base_qs
    if fecha_desde is not None:
        periodo_qs = periodo_qs.filter(id_asiento__fecha_asiento__gte=fecha_desde)
    if fecha_hasta is not None:
        periodo_qs = periodo_qs.filter(id_asiento__fecha_asiento__lte=fecha_hasta)

    rows = list(
        periodo_qs.select_related(
            "id_asiento",
            "id_asiento__id_diario",
            "id_cuenta_contable",
            "id_contacto",
            "id_centro_costo",
        ).order_by("id_asiento__fecha_asiento", "id_asiento__fecha_creacion", "pk")[: limit + 1]
    )
    truncado = len(rows) > limit
    if truncado:
        rows = rows[:limit]

    movimientos: list[dict[str, Any]] = []
    corrido = saldo_inicial
    total_debe = _CERO
    total_haber = _CERO

    for det in rows:
        debe, haber = _valores_linea_moneda(det, empresa, moneda_norm)
        corrido = _q2(corrido + debe - haber)
        total_debe = _q2(total_debe + debe)
        total_haber = _q2(total_haber + haber)

        asiento = det.id_asiento
        diario_det = asiento.id_diario
        cuenta_det = det.id_cuenta_contable
        contacto_det = det.id_contacto
        centro_det = det.id_centro_costo

        mov: dict[str, Any] = {
            "id_detalle_asiento": str(det.pk),
            "id_asiento": str(asiento.pk),
            "ambito": asiento.ambito,
            "fecha_asiento": asiento.fecha_asiento.isoformat(),
            "numero_asiento": asiento.numero_asiento,
            "descripcion_asiento": asiento.descripcion,
            "descripcion_detalle": det.descripcion_detalle or "",
            "id_diario": str(diario_det.pk) if diario_det is not None else None,
            "diario_codigo": diario_det.codigo if diario_det is not None else "",
            "diario_nombre": diario_det.nombre if diario_det is not None else "",
            "id_cuenta_contable": str(cuenta_det.pk),
            "codigo_cuenta": cuenta_det.codigo_cuenta,
            "nombre_cuenta": cuenta_det.nombre_cuenta,
            "id_contacto": str(contacto_det.pk) if contacto_det is not None else None,
            "contacto_nombre": contacto_det.nombre_completo if contacto_det is not None else "",
            "id_centro_costo": str(centro_det.pk) if centro_det is not None else None,
            "centro_costo_nombre": centro_det.nombre if centro_det is not None else "",
            "debe": debe,
            "haber": haber,
            "saldo_corrido": corrido,
        }
        if incluir_equivalentes_usd:
            mov.update(
                {
                    "debe_usd": _convertir_a_usd(debe, tasa_usd, es_inversa=es_inversa) if usd_disponible else None,
                    "haber_usd": _convertir_a_usd(haber, tasa_usd, es_inversa=es_inversa) if usd_disponible else None,
                    "saldo_corrido_usd": _convertir_a_usd(corrido, tasa_usd, es_inversa=es_inversa)
                    if usd_disponible
                    else None,
                }
            )
        movimientos.append(mov)

    saldo_final = corrido

    resultado: dict[str, Any] = {
        "empresa_id": str(empresa.pk),
        "fecha_desde": fecha_desde.isoformat() if fecha_desde is not None else None,
        "fecha_hasta": fecha_hasta.isoformat() if fecha_hasta is not None else None,
        "id_cuenta_contable": str(cuenta.pk) if cuenta is not None else None,
        "cuenta_label": f"{cuenta.codigo_cuenta} — {cuenta.nombre_cuenta}" if cuenta is not None else "",
        "id_contacto": str(contacto.pk) if contacto is not None else None,
        "contacto_label": contacto.nombre_completo if contacto is not None else "",
        "id_diario": str(diario.pk) if diario is not None else None,
        "diario_label": f"{diario.codigo} — {diario.nombre}" if diario is not None else "",
        **_meta_dual_y_analitica(ambito=ambito_norm, moneda=moneda_norm, centro_costo=centro_costo),
        "limit": limit,
        **meta_usd,
        "saldo_inicial": saldo_inicial,
        "total_debe": total_debe,
        "total_haber": total_haber,
        "saldo_final": saldo_final,
        "truncado": truncado,
        "movimientos": movimientos,
    }
    if incluir_equivalentes_usd:
        resultado.update(
            {
                "saldo_inicial_usd": _convertir_a_usd(saldo_inicial, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_debe_usd": _convertir_a_usd(total_debe, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "total_haber_usd": _convertir_a_usd(total_haber, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
                "saldo_final_usd": _convertir_a_usd(saldo_final, tasa_usd, es_inversa=es_inversa)
                if usd_disponible
                else None,
            }
        )
    return resultado


def generar_libro_diario_legal(
    empresa: Empresa,
    *,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    id_diario: DiarioContable | uuid.UUID | str | None = None,
    incluir_equivalentes_usd: bool = False,
    ambito: str = "FISCAL",
    moneda: str = "BASE",
    id_centro_costo: CentroCosto | uuid.UUID | str | None = None,
    incluir_cierre: bool = False,
    folio_inicial: int = 1,
) -> dict[str, Any]:
    """Genera el Libro Diario Legal cronológico y foliado de asientos aprobados con sus líneas."""
    _validar_rango_fechas(fecha_desde, fecha_hasta)
    if folio_inicial < 1:
        raise ReporteContableError("El folio inicial debe ser mayor o igual a 1.")

    ambito_norm = _validar_ambito_reporte(ambito)
    moneda_norm = _validar_moneda_reporte(moneda)
    diario = _resolver_diario(empresa, id_diario)
    centro_costo = _resolver_centro_costo(empresa, id_centro_costo)

    meta_usd, tasa_usd, usd_disponible, es_inversa = _metadata_moneda_y_usd(
        empresa,
        incluir_equivalentes_usd=incluir_equivalentes_usd,
        fecha_ref=fecha_hasta,
        moneda=moneda_norm,
    )

    qs = AsientoContable.objects.filter(
        id_empresa=empresa,
        estado_asiento="APROBADO",
    ).select_related("id_diario")
    if ambito_norm != "CONSOLIDADO":
        qs = qs.filter(ambito=ambito_norm)
    if not incluir_cierre:
        qs = qs.filter(es_cierre=False)
    if diario is not None:
        qs = qs.filter(id_diario=diario)
    if fecha_desde is not None:
        qs = qs.filter(fecha_asiento__gte=fecha_desde)
    if fecha_hasta is not None:
        qs = qs.filter(fecha_asiento__lte=fecha_hasta)
    if centro_costo is not None:
        qs = qs.filter(detalleasiento__id_centro_costo=centro_costo).distinct()

    asientos_db = list(
        qs.prefetch_related(
            "detalleasiento_set__id_cuenta_contable",
            "detalleasiento_set__id_contacto",
            "detalleasiento_set__id_centro_costo",
        ).order_by("fecha_asiento", "fecha_creacion", "numero_asiento", "pk")
    )

    asientos_out: list[dict[str, Any]] = []
    total_debe = _CERO
    total_haber = _CERO
    folio = folio_inicial

    for asiento in asientos_db:
        detalles = sorted(
            asiento.detalleasiento_set.all(),
            key=lambda d: (d.fecha_creacion, str(d.pk)),
        )
        if centro_costo is not None:
            detalles = [d for d in detalles if d.id_centro_costo_id == centro_costo.pk]
        if not detalles:
            continue

        lineas_out: list[dict[str, Any]] = []
        asiento_debe = _CERO
        asiento_haber = _CERO

        for det in detalles:
            debe_val, haber_val = _valores_linea_moneda(det, empresa, moneda_norm)
            asiento_debe = _q2(asiento_debe + debe_val)
            asiento_haber = _q2(asiento_haber + haber_val)
            cta = det.id_cuenta_contable
            cnt = det.id_contacto
            cc = det.id_centro_costo
            linea: dict[str, Any] = {
                "id_detalle_asiento": str(det.pk),
                "id_cuenta_contable": str(cta.pk),
                "codigo_cuenta": cta.codigo_cuenta,
                "nombre_cuenta": cta.nombre_cuenta,
                "id_contacto": str(cnt.pk) if cnt is not None else None,
                "contacto_nombre": cnt.nombre_completo if cnt is not None else "",
                "id_centro_costo": str(cc.pk) if cc is not None else None,
                "centro_costo_nombre": cc.nombre if cc is not None else "",
                "descripcion_detalle": det.descripcion_detalle or "",
                "debe": debe_val,
                "haber": haber_val,
            }
            if incluir_equivalentes_usd:
                linea["debe_usd"] = (
                    _convertir_a_usd(debe_val, tasa_usd, es_inversa=es_inversa) if usd_disponible else None
                )
                linea["haber_usd"] = (
                    _convertir_a_usd(haber_val, tasa_usd, es_inversa=es_inversa) if usd_disponible else None
                )
            lineas_out.append(linea)

        total_debe = _q2(total_debe + asiento_debe)
        total_haber = _q2(total_haber + asiento_haber)
        diario_obj = asiento.id_diario
        asiento_item: dict[str, Any] = {
            "folio": folio,
            "id_asiento": str(asiento.pk),
            "numero_asiento": asiento.numero_asiento,
            "fecha_asiento": asiento.fecha_asiento.isoformat(),
            "descripcion": asiento.descripcion,
            "ambito": asiento.ambito,
            "es_cierre": bool(asiento.es_cierre),
            "id_diario": str(diario_obj.pk) if diario_obj is not None else None,
            "diario_codigo": diario_obj.codigo if diario_obj is not None else "",
            "diario_nombre": diario_obj.nombre if diario_obj is not None else "",
            "total_debe": asiento_debe,
            "total_haber": asiento_haber,
            "cuadrado": asiento_debe == asiento_haber,
            "lineas": lineas_out,
        }
        if incluir_equivalentes_usd:
            asiento_item["total_debe_usd"] = (
                _convertir_a_usd(asiento_debe, tasa_usd, es_inversa=es_inversa) if usd_disponible else None
            )
            asiento_item["total_haber_usd"] = (
                _convertir_a_usd(asiento_haber, tasa_usd, es_inversa=es_inversa) if usd_disponible else None
            )
        asientos_out.append(asiento_item)
        folio += 1

    resultado: dict[str, Any] = {
        "empresa_id": str(empresa.pk),
        "fecha_desde": fecha_desde.isoformat() if fecha_desde is not None else None,
        "fecha_hasta": fecha_hasta.isoformat() if fecha_hasta is not None else None,
        "id_diario": str(diario.pk) if diario is not None else None,
        "diario_nombre": diario.nombre if diario is not None else "",
        "incluir_cierre": bool(incluir_cierre),
        "folio_inicial": folio_inicial,
        "folio_final": (folio - 1) if asientos_out else folio_inicial,
        **_meta_dual_y_analitica(ambito=ambito_norm, moneda=moneda_norm, centro_costo=centro_costo),
        **meta_usd,
        "total_asientos": len(asientos_out),
        "total_debe": total_debe,
        "total_haber": total_haber,
        "cuadrado": total_debe == total_haber,
        "asientos": asientos_out,
    }
    if incluir_equivalentes_usd:
        resultado["total_debe_usd"] = (
            _convertir_a_usd(total_debe, tasa_usd, es_inversa=es_inversa) if usd_disponible else None
        )
        resultado["total_haber_usd"] = (
            _convertir_a_usd(total_haber, tasa_usd, es_inversa=es_inversa) if usd_disponible else None
        )
    return resultado


def _es_cuenta_efectivo(cta: PlanCuentas, diarios_efectivo_ctas: set[str]) -> bool:
    if str(cta.tipo_cuenta) != "ACTIVO":
        return False
    if str(cta.pk) in diarios_efectivo_ctas:
        return True
    nombre = str(cta.nombre_cuenta or "").lower()
    if any(ex in nombre for ex in ("cobrar", "cxc", "cliente", "inventario", "anticip")):
        return False
    return any(tok in nombre for tok in ("caja", "banco", "efectivo", "equivalente"))


def _clasificar_cuenta_flujo(cta: PlanCuentas) -> str:
    """Clasifica una cuenta no-efectivo en NO_MONETARIO, OPERACION, INVERSION o FINANCIAMIENTO."""
    tipo = str(cta.tipo_cuenta)
    nombre = str(cta.nombre_cuenta or "").lower()
    codigo = str(cta.codigo_cuenta or "").strip()

    if tipo == "ACTIVO":
        if "depreciaci" in nombre or "amortizaci" in nombre:
            return "NO_MONETARIO"
        if codigo.startswith(("1.2", "1.3", "12", "13")) or any(
            tok in nombre
            for tok in (
                "activo fijo",
                "propiedad",
                "planta",
                "equipo",
                "maquinaria",
                "vehic",
                "vehíc",
                "inmueble",
                "intangible",
                "mobiliario",
                "comput",
                "inversi",
            )
        ):
            return "INVERSION"
        return "OPERACION"

    if tipo == "PATRIMONIO":
        return "FINANCIAMIENTO"

    if tipo == "PASIVO":
        if codigo.startswith(("2.2", "22")) or any(
            tok in nombre for tok in ("préstamo", "prestamo", "hipoteca", "bono", "largo plazo", "financiam")
        ):
            return "FINANCIAMIENTO"
        return "OPERACION"

    return "OPERACION"


def generar_estado_flujo_efectivo(
    empresa: Empresa,
    *,
    fecha_desde: date,
    fecha_hasta: date,
    incluir_equivalentes_usd: bool = False,
    ambito: str = "FISCAL",
    moneda: str = "BASE",
    id_centro_costo: CentroCosto | uuid.UUID | str | None = None,
) -> dict[str, Any]:
    """Genera el Estado de Flujo de Efectivo (método indirecto NIC 7) cuadrado con variación de efectivo."""
    _validar_rango_fechas(fecha_desde, fecha_hasta)
    ambito_norm = _validar_ambito_reporte(ambito)
    moneda_norm = _validar_moneda_reporte(moneda)
    centro_costo = _resolver_centro_costo(empresa, id_centro_costo)
    debe_expr, haber_expr = _expresiones_debe_haber(empresa, moneda_norm)

    meta_usd, tasa_usd, usd_disponible, es_inversa = _metadata_moneda_y_usd(
        empresa,
        incluir_equivalentes_usd=incluir_equivalentes_usd,
        fecha_ref=fecha_hasta,
        moneda=moneda_norm,
    )

    diarios_efectivo_ctas: set[str] = set()
    for d in DiarioContable.objects.filter(id_empresa=empresa, tipo__in=["CAJA", "BANCO"], activo=True):
        if d.cuenta_defecto_debe_id:
            diarios_efectivo_ctas.add(str(d.cuenta_defecto_debe_id))
        if d.cuenta_defecto_haber_id:
            diarios_efectivo_ctas.add(str(d.cuenta_defecto_haber_id))

    plan_map = _cargar_plan_cuentas_empresa(empresa)
    cuentas_efectivo_ids = [cta.pk for cta in plan_map.values() if _es_cuenta_efectivo(cta, diarios_efectivo_ctas)]

    # Efectivo inicial (< fecha_desde, incluye todos los asientos aprobados previos)
    efectivo_inicial = _CERO
    if cuentas_efectivo_ids:
        qs_ini = DetalleAsiento.objects.filter(
            id_asiento__id_empresa=empresa,
            id_asiento__estado_asiento="APROBADO",
            id_asiento__fecha_asiento__lt=fecha_desde,
            id_cuenta_contable_id__in=cuentas_efectivo_ids,
        )
        qs_ini = _aplicar_filtros_dual_analitico(qs_ini, ambito=ambito_norm, centro_costo=centro_costo)
        agg_ini = qs_ini.aggregate(
            sum_debe=Coalesce(Sum(debe_expr), _DEC_ZERO_EXPR),
            sum_haber=Coalesce(Sum(haber_expr), _DEC_ZERO_EXPR),
        )
        efectivo_inicial = _q2(_q2(agg_ini["sum_debe"]) - _q2(agg_ini["sum_haber"]))

    # Movimientos del período [fecha_desde, fecha_hasta] sin asientos de cierre
    qs_per = DetalleAsiento.objects.filter(
        id_asiento__id_empresa=empresa,
        id_asiento__estado_asiento="APROBADO",
        id_asiento__es_cierre=False,
        id_asiento__fecha_asiento__gte=fecha_desde,
        id_asiento__fecha_asiento__lte=fecha_hasta,
    )
    qs_per = _aplicar_filtros_dual_analitico(qs_per, ambito=ambito_norm, centro_costo=centro_costo)

    filas = list(
        qs_per.values("id_cuenta_contable").annotate(
            sum_debe=Coalesce(Sum(debe_expr), _DEC_ZERO_EXPR),
            sum_haber=Coalesce(Sum(haber_expr), _DEC_ZERO_EXPR),
        )
    )

    cuentas_efectivo_set = {str(cid) for cid in cuentas_efectivo_ids}
    variacion_efectivo_directa = _CERO
    utilidad_neta = _CERO
    ajustes_no_monetarios = _CERO
    variacion_capital_trabajo = _CERO
    flujo_inversion = _CERO
    flujo_financiamiento = _CERO

    detalle_operacion: list[dict[str, Any]] = []
    detalle_inversion: list[dict[str, Any]] = []
    detalle_financiamiento: list[dict[str, Any]] = []

    for fila in filas:
        cta_id = str(fila["id_cuenta_contable"])
        cta_obj = plan_map.get(cta_id)
        if cta_obj is None:
            continue
        debe = _q2(fila["sum_debe"])
        haber = _q2(fila["sum_haber"])
        efecto_efectivo = _q2(haber - debe)

        if cta_id in cuentas_efectivo_set:
            variacion_efectivo_directa = _q2(variacion_efectivo_directa + _q2(debe - haber))
            continue

        if str(cta_obj.tipo_cuenta) in ("INGRESO", "COSTO", "GASTO"):
            utilidad_neta = _q2(utilidad_neta + efecto_efectivo)
            continue

        categoria = _clasificar_cuenta_flujo(cta_obj)
        linea_detalle = {
            "id_cuenta_contable": cta_id,
            "codigo_cuenta": cta_obj.codigo_cuenta,
            "nombre_cuenta": cta_obj.nombre_cuenta,
            "tipo_cuenta": cta_obj.tipo_cuenta,
            "monto": efecto_efectivo,
        }
        if categoria == "NO_MONETARIO":
            ajustes_no_monetarios = _q2(ajustes_no_monetarios + efecto_efectivo)
            detalle_operacion.append(linea_detalle)
        elif categoria == "INVERSION":
            flujo_inversion = _q2(flujo_inversion + efecto_efectivo)
            detalle_inversion.append(linea_detalle)
        elif categoria == "FINANCIAMIENTO":
            flujo_financiamiento = _q2(flujo_financiamiento + efecto_efectivo)
            detalle_financiamiento.append(linea_detalle)
        else:
            variacion_capital_trabajo = _q2(variacion_capital_trabajo + efecto_efectivo)
            detalle_operacion.append(linea_detalle)

    detalle_operacion.sort(key=lambda x: x["codigo_cuenta"])
    detalle_inversion.sort(key=lambda x: x["codigo_cuenta"])
    detalle_financiamiento.sort(key=lambda x: x["codigo_cuenta"])

    flujo_operacion = _q2(utilidad_neta + ajustes_no_monetarios + variacion_capital_trabajo)
    flujo_neto_efectivo = _q2(flujo_operacion + flujo_inversion + flujo_financiamiento)
    efectivo_final = _q2(efectivo_inicial + variacion_efectivo_directa)
    cuadrado = flujo_neto_efectivo == variacion_efectivo_directa

    resultado: dict[str, Any] = {
        "empresa_id": str(empresa.pk),
        "fecha_desde": fecha_desde.isoformat(),
        "fecha_hasta": fecha_hasta.isoformat(),
        "metodo": "INDIRECTO",
        **_meta_dual_y_analitica(ambito=ambito_norm, moneda=moneda_norm, centro_costo=centro_costo),
        **meta_usd,
        "efectivo_inicial": efectivo_inicial,
        "utilidad_neta": utilidad_neta,
        "ajustes_no_monetarios": ajustes_no_monetarios,
        "variacion_capital_trabajo": variacion_capital_trabajo,
        "flujo_operacion": flujo_operacion,
        "flujo_inversion": flujo_inversion,
        "flujo_financiamiento": flujo_financiamiento,
        "flujo_neto_efectivo": flujo_neto_efectivo,
        "variacion_efectivo_directa": variacion_efectivo_directa,
        "efectivo_final": efectivo_final,
        "cuadrado": cuadrado,
        "detalle_operacion": detalle_operacion,
        "detalle_inversion": detalle_inversion,
        "detalle_financiamiento": detalle_financiamiento,
    }
    if incluir_equivalentes_usd:
        for campo in (
            "efectivo_inicial",
            "utilidad_neta",
            "ajustes_no_monetarios",
            "variacion_capital_trabajo",
            "flujo_operacion",
            "flujo_inversion",
            "flujo_financiamiento",
            "flujo_neto_efectivo",
            "efectivo_final",
        ):
            resultado[f"{campo}_usd"] = (
                _convertir_a_usd(resultado[campo], tasa_usd, es_inversa=es_inversa) if usd_disponible else None
            )
    return resultado
