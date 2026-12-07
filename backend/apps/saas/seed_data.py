"""Seed idempotente de planes SaaS base y métodos de pago globales para Día 1."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from apps.core import rls

PLANES_BASE: tuple[dict[str, Any], ...] = (
    {
        "nombre": "Gratuito",
        "nivel": "FREE",
        "descripcion": "Plan inicial para evaluación y operación básica (1 empresa, hasta 3 usuarios).",
        "precio_mensual": Decimal("0.00"),
        "precio_anual": Decimal("0.00"),
        "max_usuarios": 3,
        "max_empresas": 1,
        "max_documentos_mes": 100,
        "permite_ia": False,
        "permite_api": False,
        "permite_reportes_avanzados": False,
        "permite_multimoneda": True,
        "modulos_permitidos": [
            "ventas",
            "crm",
            "cobranza",
            "compras",
            "proveedores",
            "inventario",
            "gastos",
            "finanzas",
        ],
        "soporte": "email",
        "activo": True,
    },
    {
        "nombre": "Starter",
        "nivel": "STARTER",
        "descripcion": "Para comercios y equipos en crecimiento con inventario, facturación y tesorería.",
        "precio_mensual": Decimal("29.00"),
        "precio_anual": Decimal("290.00"),
        "max_usuarios": 10,
        "max_empresas": 1,
        "max_documentos_mes": 1000,
        "permite_ia": True,
        "permite_api": False,
        "permite_reportes_avanzados": True,
        "permite_multimoneda": True,
        "modulos_permitidos": [
            "ventas",
            "crm",
            "cobranza",
            "compras",
            "proveedores",
            "inventario",
            "escaner",
            "gastos",
            "finanzas",
            "tesoreria",
            "fiscal",
            "agentes",
        ],
        "soporte": "chat",
        "activo": True,
    },
    {
        "nombre": "PyME",
        "nivel": "PRO",
        "descripcion": "ERP operativo completo con contabilidad, banca, despacho, RRHH y reportes avanzados.",
        "precio_mensual": Decimal("79.00"),
        "precio_anual": Decimal("790.00"),
        "max_usuarios": 35,
        "max_empresas": 3,
        "max_documentos_mes": 10000,
        "permite_ia": True,
        "permite_api": True,
        "permite_reportes_avanzados": True,
        "permite_multimoneda": True,
        "modulos_permitidos": [
            "ventas",
            "crm",
            "cobranza",
            "compras",
            "proveedores",
            "inventario",
            "escaner",
            "gastos",
            "finanzas",
            "tesoreria",
            "banca-electronica",
            "contabilidad",
            "fiscal",
            "rrhh",
            "control-asistencia",
            "despacho",
            "flota",
            "agentes",
            "migracion-datos",
        ],
        "soporte": "telefono",
        "activo": True,
    },
    {
        "nombre": "Enterprise",
        "nivel": "ENTERPRISE",
        "descripcion": "Operación multi-empresa ilimitada con API, IA completa y soporte dedicado.",
        "precio_mensual": Decimal("199.00"),
        "precio_anual": Decimal("1990.00"),
        "max_usuarios": 0,
        "max_empresas": 0,
        "max_documentos_mes": 0,
        "permite_ia": True,
        "permite_api": True,
        "permite_reportes_avanzados": True,
        "permite_multimoneda": True,
        "modulos_permitidos": [],
        "soporte": "dedicado",
        "activo": True,
    },
)

METODOS_PAGO_BASE: tuple[dict[str, str], ...] = (
    {"nombre_metodo": "Efectivo", "tipo_metodo": "EFECTIVO", "referencia_externa": "BASE-EFECTIVO"},
    {
        "nombre_metodo": "Transferencia Bancaria",
        "tipo_metodo": "ELECTRONICO",
        "referencia_externa": "BASE-TRANSFERENCIA",
    },
    {"nombre_metodo": "Pago Móvil", "tipo_metodo": "ELECTRONICO", "referencia_externa": "BASE-PAGO-MOVIL"},
    {"nombre_metodo": "Zelle", "tipo_metodo": "ELECTRONICO", "referencia_externa": "BASE-ZELLE"},
    {"nombre_metodo": "Tarjeta de Débito", "tipo_metodo": "TARJETA", "referencia_externa": "BASE-TDB"},
    {"nombre_metodo": "Tarjeta de Crédito", "tipo_metodo": "TARJETA", "referencia_externa": "BASE-TDC"},
    {"nombre_metodo": "Cheque", "tipo_metodo": "CHEQUE", "referencia_externa": "BASE-CHEQUE"},
    {"nombre_metodo": "Crédito", "tipo_metodo": "CREDITO", "referencia_externa": "BASE-CREDITO"},
)


def sembrar_planes_y_metodos_base(*, solo_si_faltan_planes: bool = False) -> dict[str, int]:
    """
    Siembra planes SaaS base y métodos de pago globales de forma idempotente.

    - Planes: usa `nombre` como clave; si el plan ya existe y tiene `modulos_permitidos`
      vacío (y la plantilla define módulos), completa solo `modulos_permitidos` sin
      sobrescribir precios ni límites personalizados.
    - Métodos de pago: crea los registros globales (`empresa=None, es_generico=True,
      es_publico=True`) faltantes por `nombre_metodo` (case-insensitive).
    """
    from apps.finanzas.models import MetodoPago
    from apps.saas.models import Plan

    planes_creados = 0
    planes_actualizados = 0
    metodos_creados = 0

    with rls.rls_bypass():
        if not solo_si_faltan_planes or not Plan.objects.exists():
            for spec in PLANES_BASE:
                plan, created = Plan.objects.get_or_create(
                    nombre=spec["nombre"],
                    defaults=spec,
                )
                if created:
                    planes_creados += 1
                elif not plan.modulos_permitidos and spec["modulos_permitidos"]:
                    plan.modulos_permitidos = list(spec["modulos_permitidos"])
                    plan.save(update_fields=["modulos_permitidos", "fecha_actualizacion"])
                    planes_actualizados += 1

        for spec in METODOS_PAGO_BASE:
            existe = MetodoPago.objects.filter(
                empresa__isnull=True,
                nombre_metodo__iexact=spec["nombre_metodo"],
            ).exists()
            if not existe:
                MetodoPago.objects.create(
                    empresa=None,
                    nombre_metodo=spec["nombre_metodo"],
                    tipo_metodo=spec["tipo_metodo"],
                    referencia_externa=spec["referencia_externa"],
                    es_generico=True,
                    es_publico=True,
                    activo=True,
                )
                metodos_creados += 1

    return {
        "planes_creados": planes_creados,
        "planes_actualizados": planes_actualizados,
        "metodos_creados": metodos_creados,
    }
