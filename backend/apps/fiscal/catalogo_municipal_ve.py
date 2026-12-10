"""Catálogo base de Actividades Económicas Municipales (IAE Venezuela).

Extraído del clasificador base de ordenanzas municipales venezolanas
(referencia ``g360_venezuela_retenciones_municipales_v20/data/municipal_activity_data.xml``
más códigos estándar de distribución mayorista y comercio general).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import transaction

# Tuplas: (codigo, nombre, alicuota_pct, porcentaje_retencion_pct, minimo_tributable_ut)
# Nota: factor=0.8 en ordenanzas municipales equivale a porcentaje_retencion=80.00%.
ACTIVIDADES_MUNICIPALES_BASE: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "2.01",
        "COMERCIO AL MAYOR Y DISTRIBUCIÓN DE PRODUCTOS INDUSTRIALES, LUBRICANTES Y REPUESTOS",
        "1.200",
        "100.00",
        "0.0000",
    ),
    (
        "2.1.12",
        "FABRICACIÓN DE PRENDAS DE VESTIR Y DEMÁS ACCESORIOS",
        "1.500",
        "80.00",
        "0.0000",
    ),
    (
        "2.1.17",
        "INDUSTRIA DE IMPRESIÓN, REPRODUCCIÓN, EDITORIAL Y ARTES GRÁFICAS",
        "1.000",
        "80.00",
        "0.0000",
    ),
    (
        "3.3.07",
        "SERVICIOS DE ALMACENAJE",
        "2.000",
        "80.00",
        "0.0000",
    ),
    (
        "3.3.10",
        "SERVICIOS DE SALUD",
        "1.500",
        "80.00",
        "0.0000",
    ),
    (
        "3.3.13",
        "LIMPIEZA, MANTENIMIENTO, ORNATO Y FUMIGACIÓN",
        "1.700",
        "80.00",
        "0.0000",
    ),
    (
        "3.3.15",
        "SERVICIOS DE ESTACIONAMIENTO",
        "2.000",
        "80.00",
        "0.0000",
    ),
    (
        "3.3.21",
        "SERVICIOS DE MECÁNICA, ELECTRICIDAD, GAS SIMILARES",
        "3.000",
        "80.00",
        "0.0000",
    ),
    (
        "3.3.25",
        "SERVICIO DE PUBLICIDAD",
        "3.000",
        "80.00",
        "0.0000",
    ),
    (
        "3.3.28",
        "SERVICIO DE MANTENIMIENTO PREVENTIVO Y CORRECTIVO, REMODELACIONES MENORES",
        "3.000",
        "80.00",
        "0.0000",
    ),
    (
        "3.3.29",
        "SERVICIOS DE ASESORÍA PROFESIONALES Y TÉCNICA",
        "3.000",
        "80.00",
        "0.0000",
    ),
    (
        "3.4.01",
        "ACTIVIDADES IND. COMERCIALES DE SERVICIO Y DE ÍNDOLE SIMILAR NO ESPECÍFICAS EN EL CLASIFICADOR DE ACTIVIDADES ECONÓMICAS",
        "2.700",
        "80.00",
        "0.0000",
    ),
)


@transaction.atomic
def cargar_catalogo_actividades_municipales(
    empresa: Any,
    municipio: str = "General",
    *,
    sucursal: Any = None,
    sobrescribir: bool = False,
) -> dict[str, Any]:
    """Siembra idempotentemente el catálogo base de actividades económicas municipales para ``empresa``."""
    from .models import ActividadEconomicaMunicipal

    muni_limpio = str(municipio or "General").replace("\x00", "").strip() or "General"
    if sucursal is not None and getattr(sucursal, "id_empresa_id", None) != empresa.pk:
        raise ValueError("La sucursal indicada no pertenece a la empresa activa.")

    creados = 0
    actualizados = 0
    existentes = 0

    for codigo, nombre, alicuota, pct_ret, min_ut in ACTIVIDADES_MUNICIPALES_BASE:
        defaults = {
            "id_sucursal": sucursal,
            "nombre": nombre,
            "alicuota": Decimal(alicuota),
            "porcentaje_retencion": Decimal(pct_ret),
            "minimo_tributable_ut": Decimal(min_ut),
            "activo": True,
        }
        obj, created = ActividadEconomicaMunicipal.objects.get_or_create(
            id_empresa=empresa,
            municipio=muni_limpio,
            codigo=codigo,
            defaults=defaults,
        )
        if created:
            creados += 1
        elif sobrescribir or not obj.activo:
            for k, v in defaults.items():
                setattr(obj, k, v)
            obj.save(
                update_fields=[
                    "id_sucursal",
                    "nombre",
                    "alicuota",
                    "porcentaje_retencion",
                    "minimo_tributable_ut",
                    "activo",
                    "fecha_actualizacion",
                ]
            )
            actualizados += 1
        else:
            existentes += 1

    return {
        "municipio": muni_limpio,
        "creados": creados,
        "actualizados": actualizados,
        "existentes": existentes,
        "total_catalogo": len(ACTIVIDADES_MUNICIPALES_BASE),
    }
