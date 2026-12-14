"""
Servicio de Onboarding Operativo Día 1 + Chat Asistido por IA + Catálogo Modular
de Micro-Apps (Plan 10 · PR-10.1).

Un solo sistema, múltiples micro-apps activables por empresa:
  - ``CATALOGO_MICRO_APPS`` define las capacidades independientes (Ventas/POS,
    Cobranza, Flota, Despacho, Contabilidad, Nómina, Gastos, Compras, etc.).
  - ``inicializar_empresa_operativa`` siembra idempotente y atómicamente:
    monedas, sucursal, almacén, cajas, Plan de Cuentas VEN-NIF, diarios
    FISCAL/GERENCIAL, los 27 mapeos contables, centro de costo, tasas IVA,
    configuración fiscal y períodos abiertos del mes en curso.
  - ``asistente_onboarding_chat`` guía la configuración vía lenguaje natural
    usando ``llm_gateway`` con fallback determinístico seguro.
"""

from __future__ import annotations

import json
import logging
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.localizacion.planes_cuentas import DIARIOS_IFRS_GENERICO, PLAN_CUENTAS_IFRS_GENERICO
from apps.localizacion.registry import normalizar_codigo_pais

logger = logging.getLogger("omni.onboarding")

_VE_ONLY_MAPEOS: frozenset[str] = frozenset(
    {
        "FACTURA_VENTA_IGTF",
        "PAGO_PARAFISCAL",
        "RETENCION_IVA_COMPRA",
        "RETENCION_IVA_VENTA",
        "RETENCION_ISLR",
        "RETENCION_ISLR_VENTA",
        "RETENCION_MUNICIPAL_COMPRA",
        "RETENCION_MUNICIPAL_VENTA",
    }
)


class OnboardingError(Exception):
    """Error de dominio en la inicialización modular de empresa."""


# ── Catálogo oficial de Micro-Apps activables por empresa ─────────────────────

CATALOGO_MICRO_APPS: tuple[dict[str, Any], ...] = (
    {"id": "ventas", "nombre": "Ventas y POS", "categoria": "Comercial"},
    {"id": "crm", "nombre": "Clientes (CRM)", "categoria": "Comercial"},
    {"id": "connect", "nombre": "Omni Connect (NFC/QR)", "categoria": "Comercial"},
    {"id": "cobranza", "nombre": "Cobranza (CxC)", "categoria": "Finanzas"},
    {
        "id": "cxc-lubrikca",
        "nombre": "Motor CxC Lubrikca (Vertical L4)",
        "categoria": "Vertical L4",
        "privado_vertical": True,
        "vertical_opt_in": True,
    },
    {"id": "compras", "nombre": "Compras y CxP", "categoria": "Operaciones"},
    {"id": "proveedores", "nombre": "Proveedores", "categoria": "Operaciones"},
    {"id": "inventario", "nombre": "Inventario y Almacenes", "categoria": "Operaciones"},
    {"id": "escaner", "nombre": "Escáner QR / Barras", "categoria": "Operaciones"},
    {"id": "gastos", "nombre": "Gastos y Reembolsos", "categoria": "Finanzas"},
    {"id": "finanzas", "nombre": "Finanzas y Cajas", "categoria": "Finanzas"},
    {"id": "tesoreria", "nombre": "Tesorería y Conciliación", "categoria": "Finanzas"},
    {"id": "banca-electronica", "nombre": "Banca Electrónica VE", "categoria": "Finanzas"},
    {"id": "contabilidad", "nombre": "Contabilidad Dual", "categoria": "Contabilidad"},
    {"id": "fiscal", "nombre": "Fiscal y SENIAT", "categoria": "Contabilidad"},
    {"id": "rrhh", "nombre": "RRHH y Nómina Dual", "categoria": "Talento"},
    {"id": "control-asistencia", "nombre": "Control de Asistencia", "categoria": "Talento"},
    {"id": "despacho", "nombre": "Logística y Despacho TMS", "categoria": "Logística"},
    {"id": "flota", "nombre": "Flota Patrimonial", "categoria": "Logística"},
    {"id": "manufactura", "nombre": "Manufactura", "categoria": "Producción"},
    {"id": "costos", "nombre": "Costos de Producción", "categoria": "Producción"},
    {"id": "servicio-cliente", "nombre": "Servicio al Cliente", "categoria": "Soporte"},
    {"id": "gestion-documental", "nombre": "Gestión Documental", "categoria": "Gobierno"},
    {"id": "gestion-aprobaciones", "nombre": "Aprobaciones", "categoria": "Gobierno"},
    {"id": "migracion-datos", "nombre": "Migración de Datos", "categoria": "Plataforma"},
    {"id": "agentes", "nombre": "Agentes IA Operativos", "categoria": "IA"},
    {"id": "activaciones", "nombre": "Activaciones y Bots", "categoria": "IA"},
    {"id": "tareas", "nombre": "Tareas y Proyectos", "categoria": "Plataforma"},
    {"id": "personalizacion", "nombre": "Personalización DSL", "categoria": "Plataforma"},
    {"id": "academia", "nombre": "Academia Omni 360", "categoria": "Plataforma"},
)

MICRO_APPS_IDS: frozenset[str] = frozenset(m["id"] for m in CATALOGO_MICRO_APPS)
OPT_IN_MICRO_APPS: frozenset[str] = frozenset({"cxc-lubrikca"})


def normalizar_slug_modulo(raw: Any) -> str:
    """Normaliza un identificador de micro-app (ej. ``cxc_lubrikca`` -> ``cxc-lubrikca``)."""
    return str(raw or "").strip().lower().replace("_", "-")


# ── Plan de Cuentas Base VEN-NIF (~36 cuentas esenciales) ─────────────────────
# Tupla: (codigo, nombre, tipo_cuenta, naturaleza, nivel, codigo_padre)
PLAN_CUENTAS_VE_ESTANDAR: tuple[tuple[str, str, str, str, int, str | None], ...] = (
    ("1", "ACTIVO", "ACTIVO", "DEUDORA", 1, None),
    ("1.1", "Activo Corriente", "ACTIVO", "DEUDORA", 2, "1"),
    ("1.1.01", "Caja General", "ACTIVO", "DEUDORA", 3, "1.1"),
    ("1.1.02", "Bancos Moneda Nacional / Divisas", "ACTIVO", "DEUDORA", 3, "1.1"),
    ("1.1.03", "Cuentas por Cobrar Clientes", "ACTIVO", "DEUDORA", 3, "1.1"),
    ("1.1.04", "Inventario de Mercancías", "ACTIVO", "DEUDORA", 3, "1.1"),
    ("1.1.05", "IVA Crédito Fiscal", "ACTIVO", "DEUDORA", 3, "1.1"),
    ("1.1.06", "Anticipo Retención IVA / ISLR Clientes", "ACTIVO", "DEUDORA", 3, "1.1"),
    ("1.1.07", "Inventario en Tránsito / Costos por Liquidar", "ACTIVO", "DEUDORA", 3, "1.1"),
    ("1.1.08", "Inventario de Productos en Proceso (WIP)", "ACTIVO", "DEUDORA", 3, "1.1"),
    ("1.2", "Activo No Corriente", "ACTIVO", "DEUDORA", 2, "1"),
    ("1.2.01", "Propiedad, Planta y Equipo", "ACTIVO", "DEUDORA", 3, "1.2"),
    ("1.2.02", "Depreciación Acumulada de Activos Fijos", "ACTIVO", "ACREEDORA", 3, "1.2"),
    ("2", "PASIVO", "PASIVO", "ACREEDORA", 1, None),
    ("2.1", "Pasivo Corriente", "PASIVO", "ACREEDORA", 2, "2"),
    ("2.1.01", "Cuentas por Pagar Proveedores", "PASIVO", "ACREEDORA", 3, "2.1"),
    ("2.1.02", "IVA Débito Fiscal por Pagar", "PASIVO", "ACREEDORA", 3, "2.1"),
    ("2.1.03", "Retenciones IVA Proveedores por Pagar", "PASIVO", "ACREEDORA", 3, "2.1"),
    ("2.1.04", "Retenciones ISLR por Enterar", "PASIVO", "ACREEDORA", 3, "2.1"),
    ("2.1.05", "Contribuciones Parafiscales por Pagar", "PASIVO", "ACREEDORA", 3, "2.1"),
    ("2.1.06", "Nómina y Beneficios por Pagar", "PASIVO", "ACREEDORA", 3, "2.1"),
    ("2.1.07", "Provisión Prestaciones Sociales Art. 142 LOTTT", "PASIVO", "ACREEDORA", 3, "2.1"),
    ("2.1.08", "Mercancía Recibida por Facturar", "PASIVO", "ACREEDORA", 3, "2.1"),
    ("2.1.09", "IGTF Percibido por Pagar", "PASIVO", "ACREEDORA", 3, "2.1"),
    ("3", "PATRIMONIO", "PATRIMONIO", "ACREEDORA", 1, None),
    ("3.1", "Capital Social", "PATRIMONIO", "ACREEDORA", 2, "3"),
    ("3.1.01", "Capital Suscrito y Pagado", "PATRIMONIO", "ACREEDORA", 3, "3.1"),
    ("3.1.02", "Resultados Acumulados", "PATRIMONIO", "ACREEDORA", 3, "3.1"),
    ("4", "INGRESOS", "INGRESO", "ACREEDORA", 1, None),
    ("4.1", "Ingresos Operacionales", "INGRESO", "ACREEDORA", 2, "4"),
    ("4.1.01", "Ventas de Bienes y Servicios", "INGRESO", "ACREEDORA", 3, "4.1"),
    ("4.1.02", "Devoluciones y Rebajas en Ventas", "INGRESO", "DEUDORA", 3, "4.1"),
    ("4.2.01", "Ganancia en Diferencial Cambiario", "INGRESO", "ACREEDORA", 3, "4"),
    ("4.2.02", "Sobrantes de Caja", "INGRESO", "ACREEDORA", 3, "4"),
    ("5", "COSTOS Y GASTOS", "COSTO", "DEUDORA", 1, None),
    ("5.1.01", "Costo de Ventas", "COSTO", "DEUDORA", 3, "5"),
    ("5.1.02", "Ajustes y Faltantes de Inventario", "COSTO", "DEUDORA", 3, "5"),
    ("5.1.03", "Variación de Costos de Manufactura", "COSTO", "DEUDORA", 3, "5"),
    ("5.2.01", "Mano de Obra y Costos Indirectos Aplicados", "COSTO", "ACREEDORA", 3, "5"),
    ("6", "GASTOS OPERATIVOS", "GASTO", "DEUDORA", 1, None),
    ("6.1.01", "Gastos Generales y Administrativos", "GASTO", "DEUDORA", 3, "6"),
    ("6.1.02", "Consumo Interno y Suministros", "GASTO", "DEUDORA", 3, "6"),
    ("6.1.03", "Sueldos, Salarios y Cargas Sociales LOTTT", "GASTO", "DEUDORA", 3, "6"),
    ("6.1.04", "Bonificaciones y Paquete Gerencial", "GASTO", "DEUDORA", 3, "6"),
    ("6.1.05", "Depreciación de Activos Fijos", "GASTO", "DEUDORA", 3, "6"),
    ("6.2.01", "Pérdida en Diferencial Cambiario", "GASTO", "DEUDORA", 3, "6"),
    ("6.2.02", "Faltantes de Caja", "GASTO", "DEUDORA", 3, "6"),
)

# Diarios estándar: (codigo, nombre, tipo, ambito, prefijo)
DIARIOS_ESTANDAR: tuple[tuple[str, str, str, str, str], ...] = (
    ("VTA-F", "Diario de Ventas Fiscal", "VENTAS", "FISCAL", "ASI-VF-"),
    ("CMP-F", "Diario de Compras Fiscal", "COMPRAS", "FISCAL", "ASI-CF-"),
    ("CAJ-F", "Diario de Caja y Tesorería", "CAJA", "FISCAL", "ASI-CJ-"),
    ("BNK-F", "Diario de Bancos", "BANCO", "FISCAL", "ASI-BK-"),
    ("NOM-F", "Diario de Nómina LOTTT", "NOMINA", "FISCAL", "ASI-NM-"),
    ("VAR-F", "Diario de Operaciones Varias Fiscal", "VARIOS", "FISCAL", "ASI-VR-"),
    ("GER-I", "Diario Operativo Gerencial Interno", "VARIOS", "GERENCIAL", "ASI-GR-"),
)

# Los 27 TIPOS_ASIENTO de MapeoContable + claves operativas de ventas -> (cuenta_debe, cuenta_haber, codigo_diario)
MAPEOS_CONTABLES_ESTANDAR: dict[str, tuple[str, str, str]] = {
    "FACTURA_VENTA": ("1.1.03", "4.1.01", "VTA-F"),
    "FACTURA_VENTA_IVA": ("1.1.03", "2.1.02", "VTA-F"),
    "FACTURA_VENTA_IGTF": ("1.1.03", "2.1.09", "VTA-F"),
    "NOTA_VENTA": ("1.1.03", "4.1.01", "GER-I"),
    "DEVOLUCION_VENTA": ("4.1.02", "1.1.03", "VTA-F"),
    "DEVOLUCION_VENTA_IVA": ("2.1.02", "1.1.03", "VTA-F"),
    "NOTA_DEBITO_FISCAL": ("1.1.03", "4.1.01", "VTA-F"),
    "NOTA_DEBITO_FISCAL_IVA": ("1.1.03", "2.1.02", "VTA-F"),
    "FACTURA_COMPRA": ("2.1.08", "2.1.01", "CMP-F"),
    "FACTURA_COMPRA_IVA": ("1.1.05", "2.1.01", "CMP-F"),
    "DEVOLUCION_COMPRA": ("2.1.01", "1.1.04", "CMP-F"),
    "DEVOLUCION_COMPRA_IVA": ("2.1.01", "1.1.05", "CMP-F"),
    "GASTO": ("6.1.01", "2.1.01", "CMP-F"),
    "GASTO_IVA": ("1.1.05", "2.1.01", "CMP-F"),
    "RECEPCION_MERCANCIA": ("1.1.04", "2.1.08", "CMP-F"),
    "COSTO_VENTA": ("5.1.01", "1.1.04", "VTA-F"),
    "AJUSTE_INVENTARIO": ("1.1.04", "5.1.02", "VAR-F"),
    "SALIDA_INTERNA": ("6.1.02", "1.1.04", "VAR-F"),
    "PAGO_CXC": ("1.1.02", "1.1.03", "CAJ-F"),
    "PAGO_CXP": ("2.1.01", "1.1.02", "CAJ-F"),
    "GANANCIA_CAMBIARIA": ("1.1.02", "4.2.01", "VAR-F"),
    "PERDIDA_CAMBIARIA": ("6.2.01", "1.1.02", "VAR-F"),
    "SOBRANTE_CAJA": ("1.1.01", "4.2.02", "CAJ-F"),
    "FALTANTE_CAJA": ("6.2.02", "1.1.01", "CAJ-F"),
    "NOMINA": ("6.1.03", "2.1.06", "NOM-F"),
    "NOMINA_GERENCIAL": ("6.1.04", "2.1.06", "GER-I"),
    "PROVISION_NOMINA": ("6.1.03", "2.1.07", "NOM-F"),
    "CAMBIO_DIVISA": ("1.1.02", "1.1.01", "CAJ-F"),
    "PAGO_TERCERO": ("2.1.01", "1.1.02", "BNK-F"),
    "PAGO_PARAFISCAL": ("2.1.05", "1.1.02", "BNK-F"),
    "RETENCION_IVA_COMPRA": ("2.1.01", "2.1.03", "CMP-F"),
    "RETENCION_IVA_VENTA": ("1.1.06", "1.1.03", "VTA-F"),
    "RETENCION_ISLR": ("2.1.01", "2.1.04", "CMP-F"),
    "RETENCION_ISLR_VENTA": ("1.1.06", "1.1.03", "VTA-F"),
    "RETENCION_MUNICIPAL_COMPRA": ("2.1.01", "2.1.03", "CMP-F"),
    "RETENCION_MUNICIPAL_VENTA": ("1.1.06", "1.1.03", "VTA-F"),
    "DEPRECIACION_ACTIVO": ("6.1.05", "1.2.02", "VAR-F"),
    "COSTO_DESTINO": ("1.1.04", "1.1.07", "CMP-F"),
    "COSTO_DESTINO_COGS": ("5.1.01", "1.1.07", "CMP-F"),
    "MERMA_TRANSITO": ("5.1.02", "1.1.07", "VAR-F"),
    "CONSUMO_WIP": ("1.1.08", "1.1.04", "VAR-F"),
    "MOD_WIP": ("1.1.08", "5.2.01", "VAR-F"),
    "CIF_WIP": ("1.1.08", "5.2.01", "VAR-F"),
    "PRODUCCION_TERMINADA_WIP": ("1.1.04", "1.1.08", "VAR-F"),
    "VARIACION_COSTO_WIP": ("5.1.03", "1.1.08", "VAR-F"),
    "AJUSTE_CONTEO": ("1.1.04", "5.1.02", "VAR-F"),
}


def validar_modulos_activos(modulos: Any) -> list[str]:
    """Normaliza y valida los IDs de micro-apps contra ``CATALOGO_MICRO_APPS``."""
    if modulos is None:
        return []
    if not isinstance(modulos, list):
        raise OnboardingError("modulos_activos debe ser una lista de identificadores.")
    limpios: list[str] = []
    desconocidos: list[str] = []
    for raw in modulos:
        if not isinstance(raw, str):
            raise OnboardingError("Cada identificador en modulos_activos debe ser texto.")
        slug = normalizar_slug_modulo(raw)
        if not slug:
            continue
        if slug not in MICRO_APPS_IDS:
            desconocidos.append(slug)
        elif slug not in limpios:
            limpios.append(slug)
    if desconocidos:
        raise OnboardingError(f"Módulos desconocidos en modulos_activos: {', '.join(desconocidos)}.")
    return limpios


def validar_modulos_contra_plan(empresa: Any, modulos: list[str] | None, *, actor: Any = None) -> list[str]:
    """Valida que los módulos solicitados estén cubiertos por el plan SaaS activo y restricciones verticales."""
    normalizados = validar_modulos_activos(modulos)
    es_omni = bool(actor is not None and getattr(actor, "es_superusuario_omni", False))
    actuales = (
        {normalizar_slug_modulo(m) for m in (getattr(empresa, "modulos_activos", None) or []) if str(m).strip()}
        if empresa is not None
        else set()
    )
    from apps.saas.models import suscripcion_activa

    sus = suscripcion_activa(empresa) if empresa is not None else None
    permitidos_raw = getattr(sus.id_plan, "modulos_permitidos", None) or [] if sus is not None else []
    permitidos_plan = {normalizar_slug_modulo(m) for m in permitidos_raw if str(m).strip()}

    for mod_v in OPT_IN_MICRO_APPS:
        if mod_v in normalizados and mod_v not in actuales and not es_omni and mod_v not in permitidos_plan:
            raise OnboardingError(
                f"El módulo vertical '{mod_v}' es privado y requiere un plan vertical autorizado "
                "o habilitación por un superusuario Omni."
            )

    if empresa is None or sus is None or not permitidos_raw:
        return normalizados
    permitidos_ordenados: list[str] = []
    for raw_m in permitidos_raw:
        slug_m = normalizar_slug_modulo(raw_m)
        if slug_m and slug_m in MICRO_APPS_IDS and slug_m not in permitidos_ordenados:
            permitidos_ordenados.append(slug_m)
    if not permitidos_ordenados:
        return normalizados
    permitidos = set(permitidos_ordenados)
    if not normalizados:
        if isinstance(modulos, list):
            raise OnboardingError(
                f"El plan '{sus.id_plan.nombre}' no incluye la suite completa; "
                f"seleccione módulos dentro de: {', '.join(permitidos_ordenados)}."
            )
        return permitidos_ordenados
    no_cubiertos = [m for m in normalizados if m not in permitidos]
    if no_cubiertos:
        raise OnboardingError(
            f"El plan '{sus.id_plan.nombre}' no cubre los módulos solicitados: {', '.join(no_cubiertos)}."
        )
    return normalizados


def _codigo_sucursal_unico(empresa: Any) -> str:
    """Genera un código único global ≤ 10 chars para Sucursal sin colisionar entre empresas."""
    from apps.core.models import Sucursal

    base = "".join(c for c in (empresa.identificador_fiscal or "") if c.isalnum()).upper()
    candidato = ("S" + base)[:10] if base else f"S{empresa.pk.hex[-9:].upper()}"
    if not Sucursal.objects.filter(codigo_sucursal=candidato).exclude(id_empresa=empresa).exists():
        return candidato
    return f"S{empresa.pk.hex[-9:].upper()}"


def obtener_estado_onboarding(empresa: Any) -> dict[str, Any]:
    """Devuelve el checklist real de preparación operativa Día 1 de una empresa."""
    from apps.almacenes.models import Almacen
    from apps.contabilidad.models import CentroCosto, DiarioContable, MapeoContable, PeriodoContable, PlanCuentas
    from apps.core.models import Sucursal
    from apps.finanzas.models import Caja, CajaFisica, MonedaEmpresaActiva
    from apps.fiscal.models import ConfiguracionFiscalEmpresa, PeriodoFiscal, TasaIVAEmpresa

    hoy = timezone.localdate()
    es_ve = (normalizar_codigo_pais(empresa.pais_codigo_iso or "VE") or "VE") == "VE"
    total_tipos = len([t for t, _ in MapeoContable.TIPOS_ASIENTO if es_ve or t not in _VE_ONLY_MAPEOS])
    mapeos_ok = MapeoContable.objects.filter(id_empresa=empresa, activo=True).count()
    monedas_count = MonedaEmpresaActiva.objects.filter(empresa=empresa, activa=True).count()
    sucursales_count = Sucursal.objects.filter(id_empresa=empresa, activo=True).count()
    almacenes_count = Almacen.objects.filter(id_empresa=empresa, activo=True).count()
    cajas_count = Caja.objects.filter(empresa=empresa, activa=True).count()
    cajas_fisicas_count = CajaFisica.objects.filter(empresa=empresa, activa=True).count()
    cuentas_count = PlanCuentas.objects.filter(id_empresa=empresa, activo=True).count()
    diarios_count = DiarioContable.objects.filter(id_empresa=empresa, activo=True).count()
    centros_count = CentroCosto.objects.filter(id_empresa=empresa, activo=True).count()
    tasas_iva_count = TasaIVAEmpresa.objects.filter(id_empresa=empresa, activo=True).count()
    tiene_cfg_fiscal = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).exists()
    periodo_fiscal_abierto = PeriodoFiscal.objects.filter(
        id_empresa=empresa, año=hoy.year, mes=hoy.month, cerrado=False
    ).exists()
    periodo_contable_abierto = PeriodoContable.objects.filter(
        id_empresa=empresa, anio=hoy.year, mes=hoy.month, estado="ABIERTO", activo=True
    ).exists()

    checklist = {
        "monedas_configuradas": bool(empresa.id_moneda_base_id and monedas_count > 0),
        "sucursal_creada": sucursales_count > 0,
        "almacen_creado": almacenes_count > 0,
        "caja_creada": cajas_count > 0 and cajas_fisicas_count > 0,
        "plan_cuentas_creado": cuentas_count > 0,
        "diarios_creados": diarios_count > 0,
        "mapeos_completos": mapeos_ok >= total_tipos,
        "configuracion_fiscal_creada": tiene_cfg_fiscal and tasas_iva_count > 0,
        "periodos_abiertos": periodo_fiscal_abierto and periodo_contable_abierto,
    }
    completados = sum(1 for v in checklist.values() if v)
    return {
        "empresa_id": str(empresa.pk),
        "nombre_empresa": empresa.nombre_comercial or empresa.nombre_legal,
        "pais_codigo_iso": empresa.pais_codigo_iso or "VE",
        "contabilidad_activa": bool(empresa.contabilidad_activa),
        "localizacion_legal_activa": bool(empresa.localizacion_legal_activa),
        "localizacion_mercado_activa": bool(empresa.localizacion_mercado_activa),
        "onboarding_completado": bool(empresa.onboarding_completado),
        "modulos_activos": list(empresa.modulos_activos or []),
        "checklist": checklist,
        "porcentaje_completado": int(round(completados * 100 / len(checklist))),
        "conteos": {
            "monedas": monedas_count,
            "sucursales": sucursales_count,
            "almacenes": almacenes_count,
            "cajas": cajas_count,
            "cuentas_contables": cuentas_count,
            "diarios": diarios_count,
            "mapeos_contables": mapeos_ok,
            "mapeos_requeridos": total_tipos,
            "centros_costo": centros_count,
            "tasas_iva": tasas_iva_count,
        },
        "catalogo_micro_apps": list(CATALOGO_MICRO_APPS),
        "catalogo_micro_apps_publicas": [
            m
            for m in CATALOGO_MICRO_APPS
            if not m.get("privado_vertical")
            or m["id"] in {normalizar_slug_modulo(x) for x in (empresa.modulos_activos or [])}
        ],
    }


@transaction.atomic
def inicializar_empresa_operativa(
    empresa: Any,
    *,
    pais_codigo_iso: str = "VE",
    pais_nombre: str | None = None,
    moneda_base_iso: str = "USD",
    moneda_pais_iso: str = "VES",
    moneda_referencia_iso: str | None = "USDT",
    nombre_sucursal: str = "Principal",
    nombre_almacen: str = "Almacén Principal",
    nombre_caja: str = "Caja Principal",
    activar_contabilidad: bool = True,
    contribuyente_iva: bool = True,
    aplica_igtf: bool = True,
    localizacion_legal_activa: bool | None = None,
    localizacion_mercado_activa: bool | None = None,
    crear_plan_cuentas: bool = True,
    modulos_activos: list[str] | None = None,
    marcar_completado: bool = True,
    actor: Any = None,
) -> dict[str, Any]:
    """
    Inicializa idempotente y atómicamente una empresa para operar desde el Día 1.

    Crea o garantiza: catálogo de monedas + monedas activas (BASE/PAIS/REFERENCIA),
    sucursal, almacén principal, caja física + caja virtual, Plan de Cuentas VEN-NIF,
    diarios FISCAL/GERENCIAL, los 27 ``MapeoContable``, centro de costo inicial,
    configuración fiscal + tasas IVA y períodos abiertos del mes en curso.
    """
    from apps.almacenes.models import Almacen
    from apps.contabilidad.models import CentroCosto, DiarioContable, MapeoContable, PeriodoContable, PlanCuentas
    from apps.core.models import Sucursal
    from apps.finanzas.catalogo_monedas import sembrar_catalogo_monedas
    from apps.finanzas.models import Caja, CajaFisica, Moneda, MonedaEmpresaActiva
    from apps.fiscal.models import ConfiguracionFiscalEmpresa, PeriodoFiscal, TasaIVAEmpresa

    pais = (pais_codigo_iso or "VE").strip().upper()[:3] or "VE"
    pais_norm = normalizar_codigo_pais(pais) or "VE"
    es_ve = pais_norm == "VE"
    legal_on = es_ve if localizacion_legal_activa is None else bool(localizacion_legal_activa)
    mercado_on = es_ve if localizacion_mercado_activa is None else bool(localizacion_mercado_activa)

    modulos_validados: list[str] | None = None
    if modulos_activos is not None:
        modulos_validados = validar_modulos_contra_plan(empresa, modulos_activos, actor=actor)

    sembrar_catalogo_monedas()

    def _get_or_create_moneda(iso: str, pais_iso_moneda: str | None = None) -> Moneda:
        code = iso.strip().upper()[:5]
        mon, _ = Moneda.objects.get_or_create(
            codigo_iso=code,
            defaults={
                "nombre": code,
                "simbolo": code[:5],
                "es_publica": True,
                "pais_codigo_iso": pais_iso_moneda or ("VE" if code == "VES" else None),
            },
        )
        return mon

    mon_base = _get_or_create_moneda(moneda_base_iso or "USD")
    mon_pais = _get_or_create_moneda(
        moneda_pais_iso or ("VES" if es_ve else mon_base.codigo_iso), pais_iso_moneda=pais
    )
    mon_ref = _get_or_create_moneda(moneda_referencia_iso) if moneda_referencia_iso else None

    for mon in (mon_base, mon_pais):
        MonedaEmpresaActiva.objects.update_or_create(
            empresa=empresa,
            moneda=mon,
            defaults={"activa": True, "es_moneda_referencia": False},
        )
    if mon_ref is not None and mon_ref.pk not in (mon_base.pk, mon_pais.pk):
        MonedaEmpresaActiva.objects.filter(empresa=empresa, es_moneda_referencia=True).exclude(moneda=mon_ref).update(
            es_moneda_referencia=False
        )
        MonedaEmpresaActiva.objects.update_or_create(
            empresa=empresa,
            moneda=mon_ref,
            defaults={"activa": True, "es_moneda_referencia": True},
        )

    empresa.pais_codigo_iso = pais
    empresa.pais_nombre = pais_nombre or ("Venezuela" if es_ve else empresa.pais_nombre or pais)
    empresa.id_moneda_base = mon_base
    empresa.id_moneda_pais = mon_pais
    empresa.localizacion_legal_activa = legal_on
    empresa.localizacion_mercado_activa = mercado_on
    empresa.contabilidad_activa = bool(activar_contabilidad)
    if modulos_validados is not None:
        empresa.modulos_activos = modulos_validados
    if marcar_completado:
        empresa.onboarding_completado = True
    empresa.save(
        update_fields=[
            "pais_codigo_iso",
            "pais_nombre",
            "id_moneda_base",
            "id_moneda_pais",
            "localizacion_legal_activa",
            "localizacion_mercado_activa",
            "contabilidad_activa",
            "modulos_activos",
            "onboarding_completado",
        ]
    )

    sucursal = Sucursal.objects.filter(id_empresa=empresa, activo=True).order_by("fecha_creacion").first()
    if sucursal is None:
        sucursal = Sucursal.objects.create(
            id_empresa=empresa,
            nombre=(nombre_sucursal or "Principal").strip()[:100],
            codigo_sucursal=_codigo_sucursal_unico(empresa),
        )

    almacen = Almacen.objects.filter(id_empresa=empresa, activo=True).order_by("fecha_creacion").first()
    if almacen is None:
        almacen, _ = Almacen.objects.get_or_create(
            id_empresa=empresa,
            codigo_almacen="ALM-PPAL",
            defaults={
                "nombre_almacen": (nombre_almacen or "Almacén Principal").strip()[:100],
                "id_sucursal": sucursal,
            },
        )

    caja_fisica = CajaFisica.objects.filter(empresa=empresa, activa=True).order_by("fecha_creacion").first()
    if caja_fisica is None:
        caja_fisica = CajaFisica.objects.create(
            empresa=empresa,
            sucursal=sucursal,
            nombre=(nombre_caja or "Caja Principal").strip()[:100],
            tipo_caja="REGISTRADORA",
            identificador_dispositivo=f"ONB-{empresa.pk.hex[:12]}",
        )
    if not Caja.objects.filter(empresa=empresa, activa=True).exists():
        Caja.objects.create(
            empresa=empresa,
            sucursal=sucursal,
            nombre=(nombre_caja or "Caja Principal").strip()[:100],
            tipo_caja="REGISTRADORA",
            moneda=mon_base,
            caja_fisica=caja_fisica,
        )

    if crear_plan_cuentas:
        plan_spec = PLAN_CUENTAS_VE_ESTANDAR if es_ve else PLAN_CUENTAS_IFRS_GENERICO
        diarios_spec = DIARIOS_ESTANDAR if es_ve else DIARIOS_IFRS_GENERICO
        codigos_padre = {cod_padre for *_, cod_padre in plan_spec if cod_padre}
        cuentas_por_codigo: dict[str, PlanCuentas] = {
            c.codigo_cuenta: c for c in PlanCuentas.objects.filter(id_empresa=empresa)
        }
        for codigo, nombre, tipo, nat, nivel, cod_padre in plan_spec:
            if codigo in cuentas_por_codigo:
                continue
            padre = cuentas_por_codigo.get(cod_padre) if cod_padre else None
            cuenta = PlanCuentas.objects.create(
                id_empresa=empresa,
                codigo_cuenta=codigo,
                nombre_cuenta=nombre,
                tipo_cuenta=tipo,
                naturaleza=nat,
                nivel=nivel,
                id_cuenta_padre=padre,
                es_imputable=(codigo not in codigos_padre),
                activo=True,
            )
            cuentas_por_codigo[codigo] = cuenta

        diarios_por_codigo: dict[str, DiarioContable] = {}
        for cod_d, nom_d, tipo_d, amb_d, pref_d in diarios_spec:
            diario, _ = DiarioContable.objects.get_or_create(
                id_empresa=empresa,
                codigo=cod_d,
                defaults={
                    "nombre": nom_d,
                    "tipo": tipo_d,
                    "ambito": amb_d,
                    "prefijo_secuencia": pref_d,
                },
            )
            diarios_por_codigo[cod_d] = diario

        for tipo_asiento, (cod_debe, cod_haber, cod_diario) in MAPEOS_CONTABLES_ESTANDAR.items():
            if not es_ve and tipo_asiento in _VE_ONLY_MAPEOS:
                continue
            cta_debe = cuentas_por_codigo.get(cod_debe)
            cta_haber = cuentas_por_codigo.get(cod_haber)
            if cta_debe is None or cta_haber is None:
                continue
            MapeoContable.objects.get_or_create(
                id_empresa=empresa,
                tipo_asiento=tipo_asiento,
                defaults={
                    "id_diario": diarios_por_codigo.get(cod_diario),
                    "cuenta_debe": cta_debe,
                    "cuenta_haber": cta_haber,
                    "activo": True,
                },
            )

        hoy_contable = timezone.localdate()
        PeriodoContable.objects.get_or_create(
            id_empresa=empresa,
            anio=hoy_contable.year,
            mes=hoy_contable.month,
            defaults={"estado": "ABIERTO"},
        )

    CentroCosto.objects.get_or_create(
        id_empresa=empresa,
        codigo="CC-GEN",
        defaults={"nombre": "Operaciones Generales", "tipo": "OPERATIVO"},
    )

    ConfiguracionFiscalEmpresa.objects.update_or_create(
        id_empresa=empresa,
        defaults={
            "contribuyente_iva": bool(contribuyente_iva and legal_on),
            "aplica_igtf": bool(aplica_igtf and legal_on),
            "tasa_igtf": Decimal("0.0300") if legal_on else Decimal("0.0000"),
        },
    )

    tasas_spec = (
        [
            ("GENERAL", "IVA General 16%", Decimal("0.160000")),
            ("REDUCIDO", "IVA Reducido 8%", Decimal("0.080000")),
            ("EXENTO", "Exento 0%", Decimal("0.000000")),
        ]
        if (legal_on and contribuyente_iva and es_ve)
        else [("EXENTO", "Exento 0%", Decimal("0.000000"))]
    )
    for tipo_iva, nom_iva, tasa_iva in tasas_spec:
        TasaIVAEmpresa.objects.get_or_create(
            id_empresa=empresa,
            tipo=tipo_iva,
            defaults={"nombre": nom_iva, "tasa": tasa_iva, "activo": True},
        )

    hoy = timezone.localdate()
    PeriodoFiscal.objects.get_or_create(
        id_empresa=empresa,
        año=hoy.year,
        mes=hoy.month,
        defaults={"cerrado": False},
    )

    # Garantizar rol Administrador con matriz GERENTE_GENERAL fail-closed y asignarlo a usuarios fundadores sin rol
    from apps.core.models import PoliticaAccesoRol, Roles, UsuarioRoles
    from apps.core.services_rbac import PLANTILLAS_ROL_PREDEFINIDAS

    rol_admin, _ = Roles.objects.get_or_create(
        id_empresa=empresa,
        nombre_rol="Administrador",
        defaults={"descripcion": "Administrador principal de la empresa", "activo": True},
    )
    if not PoliticaAccesoRol.objects.filter(id_empresa=empresa, id_rol=rol_admin).exists():
        tpl = PLANTILLAS_ROL_PREDEFINIDAS["GERENTE_GENERAL"]["politicas"]
        PoliticaAccesoRol.objects.bulk_create(
            [
                PoliticaAccesoRol(
                    id_empresa=empresa,
                    id_rol=rol_admin,
                    modulo=p["modulo"],
                    accion=p["accion"],
                    ambito=p["ambito"],
                    alcance=p["alcance"],
                    permitido=p["permitido"],
                    campos_ocultos=list(p.get("campos_ocultos") or []),
                )
                for p in tpl
            ],
            ignore_conflicts=True,
        )
    if hasattr(empresa, "usuarios"):
        for usr in empresa.usuarios.all():
            tiene_rol = UsuarioRoles.objects.filter(
                id_usuario=usr,
                id_rol__id_empresa=empresa,
                id_rol__activo=True,
            ).exists()
            if not tiene_rol:
                UsuarioRoles.objects.get_or_create(id_usuario=usr, id_rol=rol_admin)

    return obtener_estado_onboarding(empresa)


# ── Asistente Conversacional IA de Onboarding ─────────────────────────────────

_PERFIL_MODULOS: dict[str, list[str]] = {
    "COMPLETA_VE": [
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
        "despacho",
        "flota",
        "agentes",
        "migracion-datos",
        "academia",
    ],
    "SOLO_COBRANZA": ["cobranza", "crm", "finanzas"],
    "SOLO_FLOTA": ["flota", "despacho", "gastos"],
    "SOLO_VENTAS_POS": ["ventas", "crm", "inventario", "escaner", "finanzas", "cobranza"],
    "SOLO_NOMINA": ["rrhh", "control-asistencia", "fiscal", "banca-electronica"],
}


def _config_base_desde_empresa(empresa: Any, borrador: dict[str, Any] | None = None) -> dict[str, Any]:
    base = {
        "pais_codigo_iso": (empresa.pais_codigo_iso or "VE").upper(),
        "moneda_base_iso": empresa.id_moneda_base.codigo_iso if empresa.id_moneda_base_id else "USD",
        "moneda_pais_iso": empresa.id_moneda_pais.codigo_iso if empresa.id_moneda_pais_id else "VES",
        "moneda_referencia_iso": "USDT",
        "nombre_sucursal": "Principal",
        "nombre_almacen": "Almacén Principal",
        "nombre_caja": "Caja Principal",
        "activar_contabilidad": True,
        "crear_plan_cuentas": True,
        "contribuyente_iva": True,
        "aplica_igtf": True,
        "modulos_activos": list(empresa.modulos_activos or []) or list(_PERFIL_MODULOS["COMPLETA_VE"]),
    }
    if isinstance(borrador, dict):
        for k in base:
            if k in borrador and borrador[k] is not None:
                base[k] = borrador[k]
    return base


def _interpretar_onboarding_deterministico(texto: str, propuesta: dict[str, Any]) -> dict[str, Any]:
    """Fallback determinístico cuando el proveedor LLM no está configurado o no responde."""
    msg = texto.lower()
    preguntas: list[str] = []
    notas: list[str] = []

    if any(w in msg for w in ("solo cobranza", "cuentas por cobrar", "odoo")):
        propuesta["modulos_activos"] = list(_PERFIL_MODULOS["SOLO_COBRANZA"])
        propuesta["activar_contabilidad"] = False
        propuesta["crear_plan_cuentas"] = False
        notas.append("Activadas micro-apps de Cobranza (CxC), CRM, Finanzas y Conectores Externos.")
    elif any(w in msg for w in ("solo flota", "vehiculo", "vehículo", "combustible", "camiones")):
        propuesta["modulos_activos"] = list(_PERFIL_MODULOS["SOLO_FLOTA"])
        propuesta["activar_contabilidad"] = False
        propuesta["crear_plan_cuentas"] = False
        notas.append("Activadas micro-apps de Flota Patrimonial, Despacho, Gastos y Conectores Externos.")
    elif any(w in msg for w in ("solo pos", "solo ventas", "tienda", "mostrador")):
        propuesta["modulos_activos"] = list(_PERFIL_MODULOS["SOLO_VENTAS_POS"])
        propuesta["activar_contabilidad"] = False
        propuesta["crear_plan_cuentas"] = False
        notas.append("Activadas micro-apps de Ventas/POS, Inventario, Escáner, Finanzas y Cobranza.")
    elif any(w in msg for w in ("solo nomina", "solo nómina", "rrhh")):
        propuesta["modulos_activos"] = list(_PERFIL_MODULOS["SOLO_NOMINA"])
        propuesta["activar_contabilidad"] = False
        propuesta["crear_plan_cuentas"] = False
        notas.append("Activadas micro-apps de RRHH/Nómina Dual, Control Asistencia, Fiscal y Banca VE.")
    elif any(w in msg for w in ("distribuidora", "completa", "todo", "erp completo", "mayorista")):
        propuesta["modulos_activos"] = list(_PERFIL_MODULOS["COMPLETA_VE"])
        propuesta["activar_contabilidad"] = True
        notas.append(
            "Activada suite completa VE (Ventas, Compras, Inventario, Doble Contabilidad, Nómina, TMS y Flota)."
        )

    if any(w in msg for w in ("manufactura", "fabrica", "fábrica", "produccion", "producción")):
        for mod in ("manufactura", "costos"):
            if mod not in propuesta["modulos_activos"]:
                propuesta["modulos_activos"].append(mod)
        notas.append("Añadidos módulos de Manufactura y Costos de Producción.")

    if "usdt" in msg or "binance" in msg or "crypto" in msg:
        propuesta["moneda_referencia_iso"] = "USDT"
    if any(w in msg for w in ("estados unidos", "usa", "dolares sin bolivar", "no venezuela")):
        propuesta["pais_codigo_iso"] = "US"
        propuesta["moneda_pais_iso"] = "USD"
        propuesta["contribuyente_iva"] = False
        propuesta["aplica_igtf"] = False
        notas.append("Configuración internacional US/USD sin localización VE.")
    elif "colombia" in msg:
        propuesta["pais_codigo_iso"] = "CO"
        propuesta["moneda_pais_iso"] = "COP"
        propuesta["contribuyente_iva"] = True
        propuesta["aplica_igtf"] = False
        notas.append("Configuración Colombia (CO/COP) con plan de cuentas IFRS.")
    elif any(w in msg for w in ("mexico", "méxico")):
        propuesta["pais_codigo_iso"] = "MX"
        propuesta["moneda_pais_iso"] = "MXN"
        propuesta["contribuyente_iva"] = True
        propuesta["aplica_igtf"] = False
        notas.append("Configuración México (MX/MXN) con plan de cuentas IFRS.")
    elif any(w in msg for w in ("espana", "españa")):
        propuesta["pais_codigo_iso"] = "ES"
        propuesta["moneda_pais_iso"] = "EUR"
        propuesta["contribuyente_iva"] = True
        propuesta["aplica_igtf"] = False
        notas.append("Configuración España (ES/EUR) con plan de cuentas IFRS.")
    elif any(w in msg for w in ("generico", "genérico", "internacional")):
        propuesta["pais_codigo_iso"] = "GEN"
        propuesta["moneda_pais_iso"] = "USD"
        propuesta["contribuyente_iva"] = True
        propuesta["aplica_igtf"] = False
        notas.append("Configuración multi-país genérica (IFRS) sin localización VE.")
    elif any(w in msg for w in ("venezuela", "bcv", "seniat", "bolivares", "bolívares", "ves")):
        propuesta["pais_codigo_iso"] = "VE"
        propuesta["moneda_pais_iso"] = "VES"
        propuesta["contribuyente_iva"] = True

    if any(w in msg for w in ("sin contabilidad", "informal", "desactivar contabilidad")):
        propuesta["activar_contabilidad"] = False
        notas.append("Contabilidad en modo flexible (contabilidad_activa=False).")
    elif any(w in msg for w in ("con contabilidad", "contabilidad activa", "plan de cuentas")):
        propuesta["activar_contabilidad"] = True
        propuesta["crear_plan_cuentas"] = True

    if "sin igtf" in msg:
        propuesta["aplica_igtf"] = False
    elif "igtf" in msg:
        propuesta["aplica_igtf"] = True

    if not msg.strip():
        preguntas.append("¿Qué micro-apps necesitas hoy (ERP completo, solo Cobranza, solo Flota o POS)?")

    resumen_mod = ", ".join(propuesta["modulos_activos"][:6])
    extra = f" (+{len(propuesta['modulos_activos']) - 6} más)" if len(propuesta["modulos_activos"]) > 6 else ""
    detalle = " ".join(notas) or (
        f"Preparé la configuración para {propuesta['pais_codigo_iso']} "
        f"({propuesta['moneda_base_iso']}/{propuesta['moneda_pais_iso']}/{propuesta['moneda_referencia_iso']})."
    )
    respuesta = (
        f"{detalle} Micro-apps propuestas: {resumen_mod}{extra}. "
        "Revisa el panel derecho y pulsa «Aplicar configuración» para dejar tu empresa lista."
    )
    return {
        "respuesta": respuesta,
        "configuracion_propuesta": propuesta,
        "preguntas_pendientes": preguntas,
        "listo_para_aplicar": True,
        "modo_ia": "DETERMINISTICO",
    }


def _extraer_json_objeto(texto: str) -> dict[str, Any] | None:
    inicio = texto.find("{")
    fin = texto.rfind("}")
    if inicio == -1 or fin <= inicio:
        return None
    try:
        data = json.loads(texto[inicio : fin + 1])
        return data if isinstance(data, dict) else None
    except ValueError:
        return None


def asistente_onboarding_chat(
    empresa: Any,
    mensajes: list[dict[str, str]],
    borrador_actual: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Asiste conversacionalmente en la parametrización Día 1 de una empresa.

    Usa ``llm_gateway`` (USO_CHAT) si está disponible y cae de forma
    determinística ante ausencia de API key o error de red.
    """
    from apps.core import llm_gateway

    propuesta = _config_base_desde_empresa(empresa, borrador_actual)
    ultimo_usuario = next(
        (str(m.get("content") or "") for m in reversed(mensajes) if m.get("role") == "user"),
        "",
    )
    gw = llm_gateway.get_gateway()
    if not gw.disponible():
        return _interpretar_onboarding_deterministico(ultimo_usuario, propuesta)

    catalogo_str = ", ".join(f"{m['id']} ({m['nombre']})" for m in CATALOGO_MICRO_APPS)
    system_prompt = (
        "Eres el arquitecto de implementación de Omni ERP. Ayudas al dueño o administrador a "
        "parametrizar su empresa el Día 1 y seleccionar solo las micro-apps que necesita usar.\n"
        f"IDs válidos de modulos_activos: {catalogo_str}.\n"
        "Responde ÚNICAMENTE con un objeto JSON válido con las claves: "
        '"respuesta" (texto breve en español), "configuracion_propuesta" (pais_codigo_iso, moneda_base_iso, '
        "moneda_pais_iso, moneda_referencia_iso, nombre_sucursal, nombre_almacen, nombre_caja, "
        "activar_contabilidad, crear_plan_cuentas, contribuyente_iva, aplica_igtf, modulos_activos), "
        '"preguntas_pendientes" (lista corta) y "listo_para_aplicar" (bool).'
    )
    historial = "\n".join(f"{m.get('role', 'user')}: {m.get('content', '')}" for m in mensajes[-8:])
    prompt = f"Borrador actual: {json.dumps(propuesta, ensure_ascii=False)}\n\nConversación:\n{historial}"

    try:
        res = gw.generate(
            prompt=prompt, system=system_prompt, max_tokens=700, uso=llm_gateway.USO_CHAT, empresa=empresa
        )
        parsed = _extraer_json_objeto(res.text)
        if not parsed or not isinstance(parsed.get("configuracion_propuesta"), dict):
            return _interpretar_onboarding_deterministico(ultimo_usuario, propuesta)
        combinada = _config_base_desde_empresa(empresa, {**propuesta, **parsed["configuracion_propuesta"]})
        combinada["modulos_activos"] = validar_modulos_activos(combinada.get("modulos_activos"))
        return {
            "respuesta": str(parsed.get("respuesta") or "Configuración actualizada."),
            "configuracion_propuesta": combinada,
            "preguntas_pendientes": list(parsed.get("preguntas_pendientes") or []),
            "listo_para_aplicar": bool(parsed.get("listo_para_aplicar", True)),
            "modo_ia": "LLM",
        }
    except (llm_gateway.LLMUnavailable, OnboardingError, Exception) as exc:
        logger.info("onboarding_chat fallback determinístico (%s): %s", empresa.pk, exc)
        return _interpretar_onboarding_deterministico(ultimo_usuario, propuesta)
