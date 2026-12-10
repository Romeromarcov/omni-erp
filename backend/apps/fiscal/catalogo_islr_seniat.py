"""Catálogo oficial SENIAT de 87 conceptos de Retención ISLR (Decreto 1.808) + Tarifa N° 2 y UT."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

_CERO = Decimal("0.0000")
_CIEN = Decimal("100")
_CUATRO_DEC = Decimal("0.0001")


@dataclass(frozen=True)
class TramoTarifa2ISLR:
    """Tramo progresivo en Unidades Tributarias de la Tarifa N° 2 (Art. 52 LISLR / Decreto 1.808)."""

    nombre: str
    limite_inferior_ut: Decimal
    limite_superior_ut: Decimal | None
    porcentaje: Decimal
    sustraendo_ut: Decimal


TRAMOS_TARIFA_2_ISLR: tuple[TramoTarifa2ISLR, ...] = (
    TramoTarifa2ISLR(
        nombre="Hasta 2.000 U.T.",
        limite_inferior_ut=Decimal("0"),
        limite_superior_ut=Decimal("2000"),
        porcentaje=Decimal("15.00"),
        sustraendo_ut=Decimal("0"),
    ),
    TramoTarifa2ISLR(
        nombre="Más de 2.000 hasta 3.000 U.T.",
        limite_inferior_ut=Decimal("2000"),
        limite_superior_ut=Decimal("3000"),
        porcentaje=Decimal("22.00"),
        sustraendo_ut=Decimal("140"),
    ),
    TramoTarifa2ISLR(
        nombre="Más de 3.000 U.T.",
        limite_inferior_ut=Decimal("3000"),
        limite_superior_ut=None,
        porcentaje=Decimal("34.00"),
        sustraendo_ut=Decimal("500"),
    ),
)


# Tupla: (codigo_seniat, nombre, tipo_persona_fiscal, porcentaje_base_imponible,
#         porcentaje_retencion, es_tarifa_2, factor_minimo_ut, aplica_sustraendo, factor_sustraendo_ut)
CATALOGO_ISLR_SENIAT_87: tuple[tuple[str, str, str, str, str, bool, str, bool, str], ...] = (
    (
        "001",
        "Sueldos, Salarios y Demás Remuneraciones Similares (PNR)",
        "PNR",
        "100.00",
        "3.00",
        False,
        "83.3334",
        True,
        "83.3334",
    ),
    ("002", "Honorarios Profesionales (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    ("003", "Honorarios Profesionales (PNNR)", "PNNR", "90.00", "34.00", False, "0.0000", False, "0.0000"),
    ("004", "Honorarios Profesionales (PJDO)", "PJDO", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("005", "Honorarios Profesionales (PJND)", "PJND", "90.00", "0.00", True, "0.0000", False, "0.0000"),
    (
        "006",
        "Honorarios Profesionales Mancomunados o Co-Deudores (PNR)",
        "PNR",
        "100.00",
        "3.00",
        False,
        "83.3334",
        True,
        "83.3334",
    ),
    (
        "007",
        "Honorarios Profesionales Mancomunados o Co-Deudores (PNNR)",
        "PNNR",
        "90.00",
        "34.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "008",
        "Honorarios Profesionales Sociedades Civiles Domiciliadas (PJDO)",
        "PJDO",
        "100.00",
        "5.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "009",
        "Honorarios Profesionales Sociedades No Domiciliadas (PJND)",
        "PJND",
        "90.00",
        "0.00",
        True,
        "0.0000",
        False,
        "0.0000",
    ),
    ("010", "Honorarios Prof. En Hipódromos (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    ("011", "Honorarios Prof. En Hipódromos (PNNR)", "PNNR", "90.00", "34.00", False, "0.0000", False, "0.0000"),
    ("012", "Honorarios Prof. En Centros De Salud (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    ("013", "Honorarios Prof. En Centros De Salud (PNNR)", "PNNR", "90.00", "34.00", False, "0.0000", False, "0.0000"),
    ("014", "Comisiones Enajenación Inmuebles (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    ("015", "Comisiones Enajenación Inmuebles (PNNR)", "PNNR", "100.00", "34.00", False, "0.0000", False, "0.0000"),
    ("016", "Comisiones Enajenación Inmuebles (PJDO)", "PJDO", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("017", "Comisiones Enajenación Inmuebles (PJND)", "PJND", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("018", "Comisiones Mercantiles Y Otras (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    ("019", "Comisiones Mercantiles Y Otras (PNNR)", "PNNR", "100.00", "34.00", False, "0.0000", False, "0.0000"),
    ("020", "Comisiones Mercantiles Y Otras (PJDO)", "PJDO", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("021", "Comisiones Mercantiles Y Otras (PJND)", "PJND", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("022", "Intereses Art. 27 # 2 L.I.S.L.R. (PNNR)", "PNNR", "95.00", "34.00", False, "0.0000", False, "0.0000"),
    ("023", "Intereses Art. 27 # 2 L.I.S.L.R. (PJND)", "PJND", "95.00", "0.00", True, "0.0000", False, "0.0000"),
    (
        "024",
        "Intereses Art. 52 Parágrafo 2° L.I.S.L.R. (PJND)",
        "PJND",
        "100.00",
        "4.95",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    ("025", "Intereses (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    ("026", "Intereses (PNNR)", "PNNR", "95.00", "34.00", False, "0.0000", False, "0.0000"),
    ("027", "Intereses (PJDO)", "PJDO", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("028", "Intereses (PJND)", "PJND", "95.00", "0.00", True, "0.0000", False, "0.0000"),
    (
        "029",
        "Agencias De Noticias Internacionales Art. 35 Lislr (PJND)",
        "PJND",
        "15.00",
        "0.00",
        True,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "030",
        "Fletes Y Gtos De Transp. Internac. Art. 36 Lislr (PNNR)",
        "PNNR",
        "100.00",
        "0.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "031",
        "Fletes Y Gtos De Transp. Internac. Art. 36 Lislr (PJND)",
        "PJND",
        "5.00",
        "0.00",
        True,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "032",
        "Exhibición De Películas. Art 27 # 15 Y 34 Lislr (PNNR)",
        "PNNR",
        "25.00",
        "34.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "033",
        "Exhibición De Películas. Art 27 # 15 Y 34 Lislr (PJND)",
        "PJND",
        "25.00",
        "0.00",
        True,
        "0.0000",
        False,
        "0.0000",
    ),
    ("034", "Regalias Art 27 # 16 Lislr (PNNR)", "PNNR", "90.00", "34.00", False, "0.0000", False, "0.0000"),
    ("035", "Regalias Art 27 # 16 Lislr (PJND)", "PJND", "90.00", "0.00", True, "0.0000", False, "0.0000"),
    ("036", "Asistencia Técnica Art 27 # 16 Lislr (PNNR)", "PNNR", "30.00", "34.00", False, "0.0000", False, "0.0000"),
    ("037", "Asistencia Técnica Art 27 # 16 Lislr (PJND)", "PJND", "30.00", "0.00", True, "0.0000", False, "0.0000"),
    (
        "038",
        "Servicios Tecnológicos Art 27 # 16 Lislr (PNNR)",
        "PNNR",
        "50.00",
        "34.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "039",
        "Servicios Tecnológicos Art 27 # 16 Lislr (PJND)",
        "PJND",
        "50.00",
        "0.00",
        True,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "040",
        "Primas De Seguro Y Reaseg. Art. 27 #18 Y Parágrafo 3° Art. 52 (PJND)",
        "PJND",
        "30.00",
        "10.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    ("041", "Ganancias En Juegos Y Apuestas (PNR)", "PNR", "100.00", "34.00", False, "0.0000", False, "0.0000"),
    ("042", "Ganancias En Juegos Y Apuestas (PNNR)", "PNNR", "100.00", "34.00", False, "0.0000", False, "0.0000"),
    ("043", "Ganancias En Juegos Y Apuestas (PJDO)", "PJDO", "100.00", "34.00", False, "0.0000", False, "0.0000"),
    ("044", "Ganancias En Juegos Y Apuestas (PJND)", "PJND", "100.00", "34.00", False, "0.0000", False, "0.0000"),
    (
        "045",
        "Premios Lotería E Hipódromos Art. 62 Lislr (PNR)",
        "PNR",
        "100.00",
        "16.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "046",
        "Premios Lotería E Hipódromos Art. 62 Lislr (PNNR)",
        "PNNR",
        "100.00",
        "16.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "047",
        "Premios Lotería E Hipódromos Art. 62 Lislr (PJDO)",
        "PJDO",
        "100.00",
        "16.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "048",
        "Premios Lotería E Hipódromos Art. 62 Lislr (PJND)",
        "PJND",
        "100.00",
        "16.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    ("049", "Propietarios De Animales De Carreras (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    (
        "050",
        "Propietarios De Animales De Carreras (PNNR)",
        "PNNR",
        "100.00",
        "34.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    ("051", "Propietarios De Animales De Carreras (PJDO)", "PJDO", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("052", "Propietarios De Animales De Carreras (PJND)", "PJND", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("053", "Servicios (PNR)", "PNR", "100.00", "1.00", False, "83.3334", True, "83.3334"),
    ("054", "Servicios (PNNR)", "PNNR", "100.00", "34.00", False, "0.0000", False, "0.0000"),
    ("055", "Servicios (PJDO)", "PJDO", "100.00", "2.00", False, "0.0000", False, "0.0000"),
    ("056", "Servicios (PJND)", "PJND", "100.00", "0.00", True, "0.0000", False, "0.0000"),
    ("057", "Arrendamiento Bienes Inmuebles (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    ("058", "Arrendamiento Bienes Inmuebles (PNNR)", "PNNR", "100.00", "34.00", False, "0.0000", False, "0.0000"),
    ("059", "Arrendamiento Bienes Inmuebles (PJDO)", "PJDO", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("060", "Arrendamiento Bienes Inmuebles (PJND)", "PJND", "100.00", "0.00", True, "0.0000", False, "0.0000"),
    ("061", "Arrendamiento Bienes Muebles (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    ("062", "Arrendamiento Bienes Muebles (PNNR)", "PNNR", "100.00", "34.00", False, "0.0000", False, "0.0000"),
    ("063", "Arrendamiento Bienes Muebles (PJDO)", "PJDO", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("064", "Arrendamiento Bienes Muebles (PJND)", "PJND", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("065", "Pagos De Tarjetas De Crédito O Consumo (PNR)", "PNR", "100.00", "3.00", False, "0.0000", False, "0.0000"),
    (
        "066",
        "Pagos De Tarjetas De Crédito O Consumo (PNNR)",
        "PNNR",
        "100.00",
        "34.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "067",
        "Pagos De Tarjetas De Crédito O Consumo (PJDO)",
        "PJDO",
        "100.00",
        "5.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "068",
        "Pagos De Tarjetas De Crédito O Consumo (PJND)",
        "PJND",
        "100.00",
        "5.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "069",
        "Pago De Gasolina Con Tarjeta De Crédito O Consumo (PNR)",
        "PNR",
        "100.00",
        "1.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "070",
        "Pago De Gasolina Con Tarjeta De Crédito O Consumo (PJDO)",
        "PJDO",
        "100.00",
        "1.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "071",
        "Fletes Y Gastos De Transporte Nacional (PNR)",
        "PNR",
        "100.00",
        "1.00",
        False,
        "83.3334",
        True,
        "83.3334",
    ),
    (
        "072",
        "Fletes Y Gastos De Transporte Nacional (PJDO)",
        "PJDO",
        "100.00",
        "3.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    ("073", "Pago De Emp. De Seguro A Corredores (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    ("074", "Pago De Emp. De Seguro A Corredores (PJDO)", "PJDO", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    (
        "075",
        "Pago De Empresas De Seguros Por Reparación De Bienes (PNR)",
        "PNR",
        "100.00",
        "3.00",
        False,
        "83.3334",
        True,
        "83.3334",
    ),
    (
        "076",
        "Pago De Empresas De Seguros Por Reparación De Bienes (PJDO)",
        "PJDO",
        "100.00",
        "5.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "077",
        "Pagos De Empresas De Seguro A Centros De Salud (PNR)",
        "PNR",
        "100.00",
        "3.00",
        False,
        "83.3334",
        True,
        "83.3334",
    ),
    (
        "078",
        "Pagos De Empresas De Seguro A Centros De Salud (PJDO)",
        "PJDO",
        "100.00",
        "5.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "079",
        "Pagos Por Adquisición De Fondos De Comercio (PNR)",
        "PNR",
        "100.00",
        "3.00",
        False,
        "83.3334",
        True,
        "83.3334",
    ),
    (
        "080",
        "Pagos Por Adquisición De Fondos De Comercio (PNNR)",
        "PNNR",
        "100.00",
        "34.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "081",
        "Pagos Por Adquisición De Fondos De Comercio (PJDO)",
        "PJDO",
        "100.00",
        "5.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "082",
        "Pagos Por Adquisición De Fondos De Comercio (PJND)",
        "PJND",
        "100.00",
        "5.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    ("083", "Publicidad Y Propaganda (PNR)", "PNR", "100.00", "3.00", False, "83.3334", True, "83.3334"),
    ("084", "Publicidad Y Propaganda (PJDO)", "PJDO", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    ("085", "Publicidad Y Propaganda (PJND)", "PJND", "100.00", "5.00", False, "0.0000", False, "0.0000"),
    (
        "086",
        "Publicidad Y Propaganda Emisoras De Radio (PJDO)",
        "PJDO",
        "100.00",
        "3.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
    (
        "087",
        "Enriquecimientos por Enajenación de Acciones en Bolsa de Valores (PJDO)",
        "PJDO",
        "100.00",
        "1.00",
        False,
        "0.0000",
        False,
        "0.0000",
    ),
)


def obtener_valor_ut(empresa: Any = None, fecha: date | None = None) -> Decimal:
    """
    Resuelve el valor vigente de la Unidad Tributaria (SENIAT) para ``empresa`` en ``fecha``:
      1. ``UnidadTributaria`` activa de la empresa con ``fecha_vigencia <= fecha`` más reciente.
      2. ``ConfiguracionFiscalEmpresa.valor_unidad_tributaria`` de la empresa.
      3. Fallback vigente seguro (``Decimal('9.0000')``).
    """
    from .models import ConfiguracionFiscalEmpresa, UnidadTributaria

    fecha_ref = fecha or timezone.localdate()
    if empresa is not None:
        ut_row = (
            UnidadTributaria.objects.filter(
                id_empresa=empresa,
                activo=True,
                fecha_vigencia__lte=fecha_ref,
            )
            .order_by("-fecha_vigencia")
            .first()
        )
        if ut_row is not None and ut_row.valor > 0:
            return Decimal(str(ut_row.valor)).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)

        cfg = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
        if cfg is not None and cfg.valor_unidad_tributaria > 0:
            return Decimal(str(cfg.valor_unidad_tributaria)).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)

    return Decimal("9.0000")


def calcular_tarifa_2_islr(base_gravable: Decimal, valor_ut: Decimal) -> tuple[Decimal, Decimal, Decimal]:
    """
    Aplica la Tarifa N° 2 progresiva por tramos en Unidades Tributarias (Art. 52 LISLR):
      - ``0 < base_ut <= 2000``: 15% - 0 UT
      - ``2000 < base_ut <= 3000``: 22% - 140 UT
      - ``base_ut > 3000``: 34% - 500 UT

    Retorna ``(monto_retenido_bs, porcentaje_tramo, sustraendo_bs)``.
    """
    if valor_ut <= 0:
        raise ValueError("El valor de la Unidad Tributaria debe ser mayor a cero para aplicar Tarifa N° 2.")
    if base_gravable <= 0:
        return _CERO, Decimal("0.00"), _CERO

    base_ut = base_gravable / valor_ut
    tramo_aplicado = TRAMOS_TARIFA_2_ISLR[-1]
    for tramo in TRAMOS_TARIFA_2_ISLR:
        if tramo.limite_superior_ut is None or base_ut <= tramo.limite_superior_ut:
            tramo_aplicado = tramo
            break

    impuesto_ut = max(_CERO, (base_ut * tramo_aplicado.porcentaje / _CIEN) - tramo_aplicado.sustraendo_ut)
    sustraendo_bs = (tramo_aplicado.sustraendo_ut * valor_ut).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP)
    retenido_bs = max(_CERO, (impuesto_ut * valor_ut).quantize(_CUATRO_DEC, rounding=ROUND_HALF_UP))
    return retenido_bs, tramo_aplicado.porcentaje, sustraendo_bs


@transaction.atomic
def cargar_catalogo_islr_seniat(
    empresa: Any = None,
    *,
    sobrescribir_existentes: bool = False,
) -> dict[str, Any]:
    """
    Siembra idempotentemente los 87 conceptos oficiales SENIAT (``001``..``087``)
    en ``ConceptoRetencionISLR`` sin duplicar ni eliminar conceptos personalizados existentes.
    """
    from .models import ConceptoRetencionISLR

    creados = 0
    actualizados = 0
    existentes = 0

    for (
        codigo,
        nombre,
        tipo_persona,
        pct_base,
        pct_ret,
        es_t2,
        factor_min_ut,
        aplica_sust,
        factor_sust_ut,
    ) in CATALOGO_ISLR_SENIAT_87:
        defaults = {
            "nombre": nombre,
            "tipo_persona_fiscal": tipo_persona,
            "base_imponible_pct": Decimal(pct_base),
            "porcentaje_base_imponible": Decimal(pct_base),
            "porcentaje_retencion": Decimal(pct_ret),
            "es_tarifa_2": es_t2,
            "factor_minimo_ut": Decimal(factor_min_ut),
            "aplica_sustraendo": aplica_sust,
            "factor_sustraendo_ut": Decimal(factor_sust_ut),
            "activo": True,
        }
        obj = ConceptoRetencionISLR.objects.filter(codigo=codigo).first()
        if obj is None:
            ConceptoRetencionISLR.objects.create(
                id=uuid.uuid5(uuid.NAMESPACE_DNS, f"omni-erp.islr.seniat87.{codigo}"),
                codigo=codigo,
                **defaults,
            )
            creados += 1
        elif sobrescribir_existentes:
            for k, v in defaults.items():
                setattr(obj, k, v)
            obj.save(update_fields=list(defaults.keys()))
            actualizados += 1
        else:
            existentes += 1

    return {
        "total_catalogo": len(CATALOGO_ISLR_SENIAT_87),
        "creados": creados,
        "actualizados": actualizados,
        "existentes": existentes,
        "empresa_id": str(getattr(empresa, "pk", "") or ""),
    }
