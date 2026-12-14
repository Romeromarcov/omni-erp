"""
Servicio central de asientos contables automáticos, diarios, contra-asientos y cierre (R-CODE-11).

Uso:
    from apps.contabilidad.services import generar_asiento

    @transaction.atomic
    def aprobar_factura(factura, empresa):
        factura.estado = 'EMITIDA'
        factura.save()
        generar_asiento('FACTURA_VENTA', factura, empresa)  # falla → revierte todo

generar_asiento() se llama SIEMPRE dentro de la misma @transaction.atomic que el
documento origen. Si el asiento no puede crearse, toda la transacción se revierte.
"""

from __future__ import annotations

import logging
import uuid
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import (
    AMBITO_CONTABLE_CHOICES,
    AsientoContable,
    CentroCosto,
    DetalleAsiento,
    DiarioContable,
    MapeoContable,
    PeriodoContable,
    PlanCuentas,
)

if TYPE_CHECKING:
    from apps.core.models import Contacto, Empresa, Usuarios

_AMBITOS_VALIDOS = frozenset(k for k, _ in AMBITO_CONTABLE_CHOICES)
_CENT = Decimal("0.01")

logger = logging.getLogger(__name__)

# ── Tipos soportados ──────────────────────────────────────────────────────────

TIPOS_ASIENTO = frozenset(
    {
        "FACTURA_VENTA",
        "FACTURA_VENTA_IVA",  # CTF-001: asiento separado para el IVA
        "FACTURA_VENTA_IGTF",  # Ola 2C: IGTF percibido por pagar
        "NOTA_VENTA",  # CTF-001: asiento al confirmar nota de venta
        "DEVOLUCION_VENTA",  # 1.G: reverso de la venta (espejo del asiento de venta)
        "DEVOLUCION_VENTA_IVA",  # 1.G: reverso del IVA débito fiscal de la factura
        "NOTA_DEBITO_FISCAL",  # Plan 09 §2.2: base de nota de débito fiscal (cargo adicional / mora / ajuste)
        "NOTA_DEBITO_FISCAL_IVA",  # Plan 09 §2.2: IVA débito fiscal de nota de débito
        "FACTURA_COMPRA",
        "FACTURA_COMPRA_IVA",  # Ola 2D: IVA crédito fiscal de compra
        "DEVOLUCION_COMPRA",  # Ola 2D: reverso de compra / NC proveedor
        "DEVOLUCION_COMPRA_IVA",  # Ola 2D: reverso IVA crédito fiscal
        "GASTO",  # Gasto aprobado → DR Cuenta Gasto / CR CxP o Banco
        "GASTO_IVA",  # Porción IVA crédito fiscal del gasto (asiento separado)
        "RECEPCION_MERCANCIA",
        "COSTO_VENTA",  # COGS: DR Costo de Ventas / CR Inventario al despachar venta
        "AJUSTE_INVENTARIO",
        "SALIDA_INTERNA",
        "PAGO_CXC",
        "PAGO_CXP",
        "GANANCIA_CAMBIARIA",  # Diferencia en cambio favorable al pagar una CxP en divisa
        "PERDIDA_CAMBIARIA",  # Diferencia en cambio desfavorable al pagar una CxP en divisa
        "SOBRANTE_CAJA",  # Ola 2C: sobrante en arqueo de caja
        "FALTANTE_CAJA",  # Ola 2C: faltante en arqueo de caja
        "NOMINA",  # CTF-013: asiento del proceso de nómina LOTTT
        "NOMINA_GERENCIAL",  # Plan 09 Ola 3B: nómina gerencial / paquete bonificaciones
        "PROVISION_NOMINA",  # Plan 09 Ola 3B: provisiones prestaciones/utilidades/vacaciones LOTTT
        "CAMBIO_DIVISA",  # CTF-013: asiento de la operación de cambio de divisa
        "PAGO_TERCERO",  # Capa B §6.6: pago de terceros (Zelle) — abono CxP / reintegro
        "PAGO_PARAFISCAL",  # Capa B §6.7: pago de contribución parafiscal (IVSS/FAOV/INCES…)
        "RETENCION_IVA_COMPRA",
        "RETENCION_IVA_VENTA",
        "RETENCION_ISLR",
        "RETENCION_ISLR_VENTA",
        "RETENCION_MUNICIPAL_COMPRA",
        "RETENCION_MUNICIPAL_VENTA",
        "DEPRECIACION_ACTIVO",
        "COSTO_DESTINO",  # Plan 09 Ola 4A: prorrateo de landed costs en importación/compras
        "COSTO_DESTINO_COGS",  # Ola 2D: porción de landed cost de unidades ya vendidas/consumidas
        "MERMA_TRANSITO",  # Ola 2D: merma en transferencia inter-almacén en tránsito
        "CONSUMO_WIP",  # Ola 2D: consumo MP -> WIP
        "MOD_WIP",  # Ola 2D: mano de obra directa -> WIP
        "CIF_WIP",  # Ola 2D: costos indirectos -> WIP
        "PRODUCCION_TERMINADA_WIP",  # Ola 2D: transferencia WIP -> PT
        "VARIACION_COSTO_WIP",  # Ola 2D: variación de costo estándar vs real en manufactura
        "AJUSTE_CONTEO",  # Plan 09 Ola 4A: diferencia de conteo físico cíclico/total
    }
)

_TIPO_ASIENTO_TO_DIARIO: dict[str, str] = {
    "FACTURA_VENTA": "VENTAS",
    "FACTURA_VENTA_IVA": "VENTAS",
    "FACTURA_VENTA_IGTF": "VENTAS",
    "NOTA_VENTA": "VENTAS",
    "DEVOLUCION_VENTA": "VENTAS",
    "DEVOLUCION_VENTA_IVA": "VENTAS",
    "NOTA_DEBITO_FISCAL": "VENTAS",
    "NOTA_DEBITO_FISCAL_IVA": "VENTAS",
    "RETENCION_IVA_VENTA": "VENTAS",
    "RETENCION_ISLR_VENTA": "VENTAS",
    "RETENCION_MUNICIPAL_VENTA": "VENTAS",
    "COSTO_VENTA": "VENTAS",
    "PAGO_CXC": "VENTAS",
    "SOBRANTE_CAJA": "CAJA",
    "FALTANTE_CAJA": "CAJA",
    "FACTURA_COMPRA": "COMPRAS",
    "FACTURA_COMPRA_IVA": "COMPRAS",
    "DEVOLUCION_COMPRA": "COMPRAS",
    "DEVOLUCION_COMPRA_IVA": "COMPRAS",
    "GASTO": "COMPRAS",
    "GASTO_IVA": "COMPRAS",
    "RECEPCION_MERCANCIA": "COMPRAS",
    "COSTO_DESTINO": "COMPRAS",
    "COSTO_DESTINO_COGS": "COMPRAS",
    "MERMA_TRANSITO": "VARIOS",
    "CONSUMO_WIP": "VARIOS",
    "MOD_WIP": "VARIOS",
    "CIF_WIP": "VARIOS",
    "PRODUCCION_TERMINADA_WIP": "VARIOS",
    "VARIACION_COSTO_WIP": "VARIOS",
    "PAGO_CXP": "COMPRAS",
    "PAGO_TERCERO": "COMPRAS",
    "RETENCION_IVA_COMPRA": "COMPRAS",
    "RETENCION_ISLR": "COMPRAS",
    "RETENCION_MUNICIPAL_COMPRA": "COMPRAS",
    "DEPRECIACION_ACTIVO": "VARIOS",
    "NOMINA": "NOMINA",
    "NOMINA_GERENCIAL": "NOMINA",
    "PROVISION_NOMINA": "NOMINA",
    "PAGO_PARAFISCAL": "NOMINA",
    "CAMBIO_DIVISA": "BANCO",
    "AJUSTE_CONTEO": "VARIOS",
}


# ── Excepciones ───────────────────────────────────────────────────────────────


class AsientoError(Exception):
    pass


class AsientoValidacionError(AsientoError, DjangoValidationError):
    """Error de validación contable compatible con AsientoError y ValidationError."""

    def __init__(self, message: str) -> None:
        DjangoValidationError.__init__(self, message)
        self._msg_text = str(message)

    def __str__(self) -> str:
        return self._msg_text


class MapeoContableNoEncontrado(AsientoError):
    pass


class PeriodoContableCerradoError(AsientoError):
    pass


# ── Validación de período contable / fiscal ───────────────────────────────────


def validar_periodo_contable_abierto(empresa: Empresa, fecha: date) -> None:
    """Valida que el período (contable y fiscal) correspondiente a ``fecha`` esté abierto."""
    from apps.fiscal.services import PeriodoCerradoError, validar_periodo_abierto

    if PeriodoContable.esta_cerrado(empresa, fecha.year, fecha.month):
        raise PeriodoContableCerradoError(
            f"El período contable {fecha.year:04d}-{fecha.month:02d} está cerrado; "
            "no se pueden registrar ni aprobar asientos en ese período."
        )

    try:
        validar_periodo_abierto(empresa, fecha)
    except PeriodoCerradoError as exc:
        raise PeriodoContableCerradoError(str(exc)) from exc


# ── R-CODE-11 + ADR-016 centralizado ──────────────────────────────────────────


def contabilidad_habilitada(empresa: Any) -> bool:
    """True solo si ``contabilidad_activa=True`` y ``contabilidad`` está activo en ``modulos_activos``."""
    if empresa is None or not getattr(empresa, "contabilidad_activa", False):
        return False
    from apps.core.services_onboarding import normalizar_slug_modulo

    activos = getattr(empresa, "modulos_activos", None) or []
    if not activos:
        return True
    return any(normalizar_slug_modulo(m) == "contabilidad" for m in activos)


def _emitir_outbox_asiento_externo(
    *,
    empresa: Empresa,
    tipo_asiento: str,
    documento: Any,
    monto: Decimal | None = None,
    usuario: Usuarios | None = None,
    ambito: str | None = None,
    centro_costo: CentroCosto | None = None,
    detalles: list[dict[str, Any]] | None = None,
) -> str:
    """Emite evento ``CONTABILIDAD_ASIENTO_EXTERNO`` en Outbox cuando contabilidad está deshabilitada."""
    try:
        from apps.integration_hub.outbox import encolar_asiento_externo_outbox

        encolar_asiento_externo_outbox(
            empresa,
            tipo_asiento=tipo_asiento,
            documento=documento,
            monto=monto,
            usuario=usuario,
            ambito=ambito,
            centro_costo=centro_costo,
            detalles=detalles,
        )
    except Exception:
        logger.warning(
            "No se pudo encolar CONTABILIDAD_ASIENTO_EXTERNO | tipo=%s | empresa=%s",
            tipo_asiento,
            getattr(empresa, "pk", None),
        )
    return (
        f"Contabilidad deshabilitada (ADR-016); evento CONTABILIDAD_ASIENTO_EXTERNO "
        f"({tipo_asiento}) registrado en outbox."
    )


def generar_asiento_o_fallar(
    tipo: str,
    documento: Any,
    empresa: Empresa | None = None,
    monto: Decimal | None = None,
    usuario: Usuarios | None = None,
    *,
    ambito: str | None = None,
    centro_costo: CentroCosto | None = None,
    invertir: bool = False,
) -> tuple[AsientoContable | None, str | None]:
    """Aplica la política R-CODE-11 / ADR-016 de forma uniforme en todos los callsites.

    - Si ``contabilidad_habilitada(empresa)`` es False (micro-app standalone o sin
      contabilidad activa): cortocircuita **antes** de consultar mapeos o períodos,
      emite evento ``CONTABILIDAD_ASIENTO_EXTERNO`` en el Outbox universal y
      retorna ``(None, advertencia_outbox)`` sin fallar con ``AsientoError``.
    - Si ``contabilidad_habilitada(empresa)`` es True: ``AsientoError`` (descuadre,
      período cerrado, falta de mapeo) **siempre** se propaga, revirtiendo la
      ``@transaction.atomic`` del documento origen.
    """
    empresa_resuelta = empresa if empresa is not None else _extraer_empresa(documento)
    if not contabilidad_habilitada(empresa_resuelta):
        advertencia = _emitir_outbox_asiento_externo(
            empresa=empresa_resuelta,
            tipo_asiento=tipo,
            documento=documento,
            monto=monto,
            usuario=usuario,
            ambito=ambito,
            centro_costo=centro_costo,
        )
        return None, advertencia

    try:
        extra_kwargs: dict[str, Any] = {}
        if invertir:
            extra_kwargs["invertir"] = True
        asiento = generar_asiento(
            tipo,
            documento,
            empresa_resuelta,
            monto=monto,
            usuario=usuario,
            ambito=ambito,
            centro_costo=centro_costo,
            **extra_kwargs,
        )
        return asiento, None
    except MapeoContableNoEncontrado as exc:
        raise AsientoError(
            f"Configure el Mapeo Contable antes de continuar (contabilidad activa, {tipo}): {exc}"
        ) from exc


# ── Helpers internos ──────────────────────────────────────────────────────────


def _extraer_empresa(documento: Any) -> Any:
    for attr in ("id_empresa", "empresa"):
        val = getattr(documento, attr, None)
        if val is not None:
            return val
    raise AsientoError(f"No se pudo extraer empresa de {documento.__class__.__name__}")


def _extraer_monto(documento: Any) -> Decimal:
    for attr in ("monto_total", "total", "monto", "subtotal", "base_imponible"):
        val = getattr(documento, attr, None)
        if val is not None:
            return Decimal(str(val))
    raise AsientoError(f"No se pudo extraer monto de {documento.__class__.__name__}")


def _numero_asiento(tipo: str) -> str:
    fecha = timezone.localdate().strftime("%Y%m%d")  # M-BUG-12: TZ-aware
    sufijo = uuid.uuid4().hex[:8].upper()
    return f"AST-{tipo[:4]}-{fecha}-{sufijo}"


def _numero_contra_asiento(asiento_original: AsientoContable, fecha: date | None = None) -> str:
    fecha_str = (fecha or timezone.localdate()).strftime("%Y%m%d")
    sufijo = uuid.uuid4().hex[:8].upper()
    return f"REV-{fecha_str}-{sufijo}-{asiento_original.numero_asiento[:40]}"[:100]


def _siguiente_numero_asiento(tipo: str, diario: DiarioContable | None) -> str:
    """Genera un número de asiento usando la secuencia atómica del diario si tiene prefijo."""
    if diario is not None and (diario.prefijo_secuencia or "").strip():
        prefijo = diario.prefijo_secuencia.strip()
        diario_locked = DiarioContable.objects.select_for_update().get(pk=diario.pk)
        numero_seq = int(diario_locked.siguiente_numero)
        candidato = f"{prefijo}-{numero_seq:06d}"
        while AsientoContable.objects.filter(
            id_empresa_id=diario_locked.id_empresa_id,
            numero_asiento=candidato,
        ).exists():
            numero_seq += 1
            candidato = f"{prefijo}-{numero_seq:06d}"
        diario_locked.siguiente_numero = numero_seq + 1
        diario_locked.save(update_fields=["siguiente_numero", "fecha_actualizacion"])
        diario.siguiente_numero = diario_locked.siguiente_numero
        return candidato
    return _numero_asiento(tipo)


def _resolver_diario_para_asiento(
    empresa: Empresa,
    tipo: str,
    mapeo: MapeoContable | None = None,
) -> DiarioContable | None:
    if mapeo is not None and mapeo.id_diario_id is not None:
        diario_mapeo = mapeo.id_diario
        if diario_mapeo is not None and diario_mapeo.activo and diario_mapeo.id_empresa_id == empresa.pk:
            return diario_mapeo
    tipo_diario = _TIPO_ASIENTO_TO_DIARIO.get(tipo, "VARIOS")
    return DiarioContable.objects.filter(id_empresa=empresa, tipo=tipo_diario, activo=True).order_by("codigo").first()


def _contacto_valido_empresa(candidato: Any, empresa: Empresa) -> Contacto | None:
    from apps.core.models import Contacto

    if isinstance(candidato, Contacto) and candidato.id_empresa_id == empresa.pk and candidato.activo:
        return candidato
    return None


def _resolver_contacto_documento_asiento(documento: Any, empresa: Empresa) -> Contacto | None:
    """Extrae el ``core.Contacto`` asociado al documento origen dentro de ``empresa``."""
    if documento is None:
        return None

    directo = _contacto_valido_empresa(getattr(documento, "id_contacto", None), empresa)
    if directo is not None:
        return directo

    directo_alt = _contacto_valido_empresa(getattr(documento, "contacto", None), empresa)
    if directo_alt is not None:
        return directo_alt

    cliente = getattr(documento, "id_cliente", None)
    if cliente is not None:
        c_cli = _contacto_valido_empresa(getattr(cliente, "contacto", None), empresa)
        if c_cli is not None:
            return c_cli

    proveedor = getattr(documento, "id_proveedor", None)
    if proveedor is not None:
        c_prov = _contacto_valido_empresa(getattr(proveedor, "contacto", None), empresa)
        if c_prov is not None:
            return c_prov

    orden = getattr(documento, "id_orden_compra", None)
    if orden is not None:
        prov_orden = getattr(orden, "id_proveedor", None)
        c_ord = _contacto_valido_empresa(getattr(prov_orden, "contacto", None), empresa)
        if c_ord is not None:
            return c_ord

    cxc = getattr(documento, "cuenta_por_cobrar", None)
    if cxc is not None:
        cli_cxc = getattr(cxc, "cliente", None)
        c_cxc = _contacto_valido_empresa(getattr(cli_cxc, "contacto", None), empresa)
        if c_cxc is not None:
            return c_cxc

    cxp = getattr(documento, "cuenta_por_pagar", None)
    if cxp is not None:
        prov_cxp = getattr(cxp, "id_proveedor", None)
        c_cxp = _contacto_valido_empresa(getattr(prov_cxp, "contacto", None), empresa)
        if c_cxp is not None:
            return c_cxp

    abono_cxp = getattr(documento, "id_abono_cxp", None)
    if abono_cxp is not None:
        cxp_abono = getattr(abono_cxp, "cuenta_por_pagar", None)
        if cxp_abono is not None:
            prov_dif = getattr(cxp_abono, "id_proveedor", None)
            c_dif = _contacto_valido_empresa(getattr(prov_dif, "contacto", None), empresa)
            if c_dif is not None:
                return c_dif

    casa = getattr(documento, "casa_de_cambio", None)
    if casa is not None:
        c_casa = _contacto_valido_empresa(getattr(casa, "contacto", None), empresa)
        if c_casa is not None:
            return c_casa

    return None


def _descripcion(plantilla: str, tipo: str, documento: Any) -> str:
    desc = plantilla.replace("{tipo}", tipo)
    for attr in (
        "numero_comprobante",
        "numero_documento",
        "numero_factura",
        "numero_orden",
        "numero_nota",
        "numero_recepcion",
        "numero_pedido",
    ):
        val = getattr(documento, attr, None)
        if val:
            return desc.replace("{numero}", str(val))
    return desc.replace("{numero}", str(documento.pk)[:8])


def _resolver_ambito_asiento(
    ambito: str | None,
    documento: Any,
    diario: DiarioContable | None,
) -> str:
    """Resuelve y valida el ámbito dual del asiento (``FISCAL`` o ``GERENCIAL``)."""
    candidato = ambito
    if not candidato and documento is not None:
        doc_ambito = getattr(documento, "ambito", None)
        if isinstance(doc_ambito, str) and doc_ambito.strip():
            candidato = doc_ambito
    if not candidato and diario is not None:
        candidato = getattr(diario, "ambito", None)
    normalizado = str(candidato or "FISCAL").strip().upper()
    if normalizado not in _AMBITOS_VALIDOS:
        raise AsientoError(f"Ámbito contable inválido: {candidato!r}. Válidos: {sorted(_AMBITOS_VALIDOS)}")
    return normalizado


def _convertir_moneda_opcional(
    base_q: Decimal,
    moneda_origen: Any,
    moneda_destino: Any,
    *,
    empresa: Empresa,
    fecha: date,
    solo_oficial_fiscal: bool,
) -> tuple[Decimal | None, Decimal | None]:
    if moneda_destino is None:
        return None, None
    if moneda_destino.pk == moneda_origen.pk:
        return base_q, Decimal("1.00000000")
    from apps.finanzas.services import TasaCambioError
    from apps.finanzas.services_trimonetario import obtener_tasa_por_tipo

    try:
        tasa = obtener_tasa_por_tipo(
            moneda_origen,
            moneda_destino,
            empresa=empresa,
            fecha=fecha,
            solo_oficial_fiscal=solo_oficial_fiscal,
        )
    except TasaCambioError:
        return None, None
    valor_tasa = Decimal(str(tasa.valor_tasa))
    monto = (base_q * valor_tasa).quantize(_CENT, rounding=ROUND_HALF_UP)
    return monto, valor_tasa


def convertir_a_moneda_base_empresa(
    monto: Decimal,
    moneda_origen: Any,
    empresa: Empresa,
    *,
    tasa_documento: Decimal | None = None,
    fecha: date | None = None,
    precision: Decimal = _CENT,
) -> Decimal:
    """Convierte ``monto`` desde ``moneda_origen`` hacia ``empresa.id_moneda_base``.

    Si ``moneda_origen`` es ``None``, ``empresa.id_moneda_base`` es ``None`` o ambas
    coinciden, retorna ``monto`` cuantizado a ``precision`` sin alterar flujos monomoneda.
    Para documentos en ``VES`` con empresa en ``USD`` (y ``tasa_documento > 1`` en ``Bs/USD``),
    divide ``monto / tasa_documento`` manteniendo simetría exacta con ``aplicar_pago_a_documentos``.
    """
    monto_d = Decimal(str(monto or "0"))
    if monto_d == Decimal("0"):
        return Decimal("0").quantize(precision, rounding=ROUND_HALF_UP)

    moneda_base = getattr(empresa, "id_moneda_base", None)
    if moneda_origen is None or moneda_base is None:
        return monto_d.quantize(precision, rounding=ROUND_HALF_UP)

    orig_pk = getattr(moneda_origen, "pk", moneda_origen)
    if orig_pk == moneda_base.pk:
        return monto_d.quantize(precision, rounding=ROUND_HALF_UP)

    orig_iso = (getattr(moneda_origen, "codigo_iso", "") or "").strip().upper()
    base_iso = (getattr(moneda_base, "codigo_iso", "") or "").strip().upper()
    moneda_pais_id = getattr(empresa, "id_moneda_pais_id", None)
    es_orig_pais = orig_iso == "VES" or (moneda_pais_id is not None and orig_pk == moneda_pais_id)
    es_base_pais = base_iso == "VES" or (moneda_pais_id is not None and moneda_base.pk == moneda_pais_id)

    tasa_doc = Decimal(str(tasa_documento)) if tasa_documento is not None else Decimal("0")
    if tasa_doc > Decimal("0") and tasa_doc != Decimal("1"):
        if es_orig_pais and not es_base_pais:
            res = (monto_d / tasa_doc) if tasa_doc > Decimal("1") else (monto_d * tasa_doc)
            return res.quantize(precision, rounding=ROUND_HALF_UP)
        if es_base_pais and not es_orig_pais:
            res = (monto_d * tasa_doc) if tasa_doc > Decimal("1") else (monto_d / tasa_doc)
            return res.quantize(precision, rounding=ROUND_HALF_UP)

    from apps.finanzas.services import TasaCambioError, obtener_tasa_cambio

    fecha_ref = fecha or timezone.localdate()
    try:
        tasa_dir = obtener_tasa_cambio(moneda_origen, moneda_base, empresa=empresa, fecha=fecha_ref)
        if Decimal(str(tasa_dir.valor_tasa)) > Decimal("0"):
            return (monto_d * Decimal(str(tasa_dir.valor_tasa))).quantize(precision, rounding=ROUND_HALF_UP)
    except TasaCambioError:
        pass

    try:
        tasa_inv = obtener_tasa_cambio(moneda_base, moneda_origen, empresa=empresa, fecha=fecha_ref)
        val_inv = Decimal(str(tasa_inv.valor_tasa))
        if val_inv > Decimal("0"):
            return (monto_d / val_inv).quantize(precision, rounding=ROUND_HALF_UP)
    except TasaCambioError as exc:
        if tasa_doc > Decimal("0") and tasa_doc != Decimal("1"):
            return (monto_d * tasa_doc).quantize(precision, rounding=ROUND_HALF_UP)
        if contabilidad_habilitada(empresa):
            raise AsientoError(
                f"No hay tasa de cambio disponible para convertir {orig_iso or orig_pk} "
                f"a moneda base {base_iso or moneda_base.pk}: {exc}"
            ) from exc

    return monto_d.quantize(precision, rounding=ROUND_HALF_UP)


def cuadrar_desglose_moneda_base(
    total_mb: Decimal,
    base_mb: Decimal,
    *extras_mb: Decimal,
) -> tuple[Decimal, Decimal]:
    """Reconcilia diferencias de redondeo FX (<= 0.02) entre total convertido y suma de componentes."""
    suma_partes = (base_mb + sum(extras_mb, Decimal("0.00"))).quantize(_CENT, rounding=ROUND_HALF_UP)
    diff_fx = (total_mb - suma_partes).quantize(_CENT, rounding=ROUND_HALF_UP)
    if diff_fx != Decimal("0.00") and abs(diff_fx) <= Decimal("0.02") and base_mb + diff_fx > Decimal("0.00"):
        return total_mb.quantize(_CENT, rounding=ROUND_HALF_UP), (base_mb + diff_fx).quantize(
            _CENT, rounding=ROUND_HALF_UP
        )
    return suma_partes, base_mb.quantize(_CENT, rounding=ROUND_HALF_UP)


def _calcular_importes_trimonetarios_linea(
    empresa: Empresa,
    monto_base: Decimal,
    fecha: date,
) -> dict[str, Decimal | None]:
    """Calcula importes Base, País/Fiscal (BCV) y Referencia de forma independiente."""
    base_q = monto_base.quantize(_CENT, rounding=ROUND_HALF_UP)
    moneda_base = getattr(empresa, "id_moneda_base", None)
    moneda_pais = getattr(empresa, "id_moneda_pais", None)

    if moneda_base is None:
        moneda_pais_id = getattr(empresa, "id_moneda_pais_id", None)
        return {
            "base": base_q,
            "pais": base_q
            if moneda_pais_id is not None and moneda_pais_id == getattr(empresa, "id_moneda_base_id", None)
            else None,
            "referencia": None,
            "tasa_bcv": None,
            "tasa_referencia": None,
        }

    from apps.finanzas.services_trimonetario import obtener_moneda_referencia_empresa

    moneda_ref = obtener_moneda_referencia_empresa(empresa)
    monto_pais, tasa_bcv = _convertir_moneda_opcional(
        base_q,
        moneda_base,
        moneda_pais,
        empresa=empresa,
        fecha=fecha,
        solo_oficial_fiscal=True,
    )
    monto_ref, tasa_ref = _convertir_moneda_opcional(
        base_q,
        moneda_base,
        moneda_ref,
        empresa=empresa,
        fecha=fecha,
        solo_oficial_fiscal=False,
    )
    return {
        "base": base_q,
        "pais": monto_pais,
        "referencia": monto_ref,
        "tasa_bcv": tasa_bcv,
        "tasa_referencia": tasa_ref,
    }


def _extraer_fecha_documento(documento: Any) -> date:
    """Extrae la fecha real del documento origen sin recurrir a ``timezone.now()``."""
    if documento is not None:
        for attr in (
            "fecha_asiento",
            "fecha_emision",
            "fecha_mov",
            "fecha_operacion",
            "fecha_gasto",
            "fecha_pago",
            "fecha_depreciacion",
            "fecha",
        ):
            val = getattr(documento, attr, None)
            if val is None:
                continue
            if isinstance(val, datetime):
                return val.date()
            if isinstance(val, date):
                return val
    return timezone.localdate()


def _validar_cuenta_imputable(cuenta: PlanCuentas, *, contexto: str = "asiento") -> None:
    if not getattr(cuenta, "es_imputable", True):
        raise AsientoValidacionError(
            f"La cuenta contable {cuenta.codigo_cuenta} — {cuenta.nombre_cuenta} "
            f"no es imputable (cuenta padre/agrupadora) en {contexto}."
        )


def _ajustar_desbalance_moneda_lineas(
    lineas_norm: list[dict[str, Any]],
    *,
    campo_debe: str,
    campo_haber: str,
    etiqueta: str,
    tolerancia: Decimal = Decimal("0.02"),
    cuenta_redondeo: PlanCuentas | None = None,
    empresa: Empresa | None = None,
    descripcion: str = "",
) -> None:
    """Verifica cuadre en una moneda y absorbe desbalance residual <= 0.02."""
    total_d = sum((Decimal(str(it[campo_debe])) for it in lineas_norm if it[campo_debe] is not None), Decimal("0.00"))
    total_h = sum(
        (Decimal(str(it[campo_haber])) for it in lineas_norm if it[campo_haber] is not None), Decimal("0.00")
    )
    diff = (total_d - total_h).quantize(_CENT, rounding=ROUND_HALF_UP)
    if diff == Decimal("0.00"):
        return
    if abs(diff) > tolerancia:
        raise AsientoValidacionError(
            f"Desbalance en {etiqueta} ({total_d} != {total_h}, diferencia {abs(diff)}) supera la tolerancia de {tolerancia}."
        )

    # Si se indicó cuenta_redondeo o existe mapeo diferencial cambiario, absorber en línea dedicada
    cta_abs = cuenta_redondeo
    if cta_abs is None and empresa is not None and etiqueta != "moneda transaccional":
        tipo_dif = "GANANCIA_CAMBIARIA" if diff > Decimal("0.00") else "PERDIDA_CAMBIARIA"
        mapeo_dif = (
            MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber")
            .filter(id_empresa=empresa, tipo_asiento=tipo_dif, activo=True)
            .first()
        )
        if mapeo_dif is not None:
            cand = mapeo_dif.cuenta_haber if diff > Decimal("0.00") else mapeo_dif.cuenta_debe
            if cand.activo and getattr(cand, "es_imputable", True):
                cta_abs = cand

    cero = Decimal("0.00")
    if cta_abs is not None:
        nueva: dict[str, Any] = {
            "cuenta": cta_abs,
            "contacto": None,
            "centro_costo": None,
            "debe": cero,
            "haber": cero,
            "debe_base": cero,
            "haber_base": cero,
            "debe_pais": cero if any(it["debe_pais"] is not None for it in lineas_norm) else None,
            "haber_pais": cero if any(it["haber_pais"] is not None for it in lineas_norm) else None,
            "debe_referencia": cero if any(it["debe_referencia"] is not None for it in lineas_norm) else None,
            "haber_referencia": cero if any(it["haber_referencia"] is not None for it in lineas_norm) else None,
            "tasa_bcv": None,
            "tasa_referencia": None,
            "descripcion_detalle": f"Ajuste redondeo FX ({etiqueta}) {descripcion}".strip(),
        }
        if diff > cero:
            nueva[campo_haber] = diff
        else:
            nueva[campo_debe] = abs(diff)
        lineas_norm.append(nueva)
        return

    # Sin cuenta de redondeo: ajustar la línea mayor del lado deficitario (o mayor del lado excedente)
    if diff > cero:
        candidatos_h = [
            it for it in lineas_norm if it[campo_haber] is not None and Decimal(str(it[campo_haber])) > cero
        ]
        if candidatos_h:
            mayor = max(candidatos_h, key=lambda x: Decimal(str(x[campo_haber])))
            mayor[campo_haber] = (Decimal(str(mayor[campo_haber])) + diff).quantize(_CENT, rounding=ROUND_HALF_UP)
            return
    else:
        candidatos_d = [it for it in lineas_norm if it[campo_debe] is not None and Decimal(str(it[campo_debe])) > cero]
        if candidatos_d:
            mayor = max(candidatos_d, key=lambda x: Decimal(str(x[campo_debe])))
            mayor[campo_debe] = (Decimal(str(mayor[campo_debe])) + abs(diff)).quantize(_CENT, rounding=ROUND_HALF_UP)
            return


# ── Generación, aprobación y reversión de asientos ────────────────────────────


@transaction.atomic
def generar_asiento(
    tipo: str,
    documento: Any,
    empresa: Empresa | None = None,
    monto: Decimal | None = None,
    usuario: Usuarios | None = None,
    *,
    ambito: str | None = None,
    centro_costo: CentroCosto | None = None,
    invertir: bool = False,
) -> AsientoContable:
    """
    Crea un AsientoContable con dos líneas (debe/haber) para el documento dado.
    """
    if tipo not in TIPOS_ASIENTO:
        raise AsientoError(f"Tipo desconocido: {tipo!r}. Válidos: {sorted(TIPOS_ASIENTO)}")

    if empresa is None:
        empresa = _extraer_empresa(documento)

    assert empresa is not None  # narrowing para mypy tras _extraer_empresa

    if centro_costo is not None and centro_costo.id_empresa_id != empresa.pk:
        raise AsientoError("El centro de costo no pertenece a la empresa del asiento.")

    if monto is None:
        monto = _extraer_monto(documento)
    else:
        monto = Decimal(str(monto))
    if monto <= Decimal("0"):
        raise AsientoError(f"El monto del asiento debe ser mayor a cero. Obtenido: {monto}")

    fecha = timezone.localdate()
    validar_periodo_contable_abierto(empresa, fecha)

    try:
        mapeo = MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber", "id_diario").get(
            id_empresa=empresa, tipo_asiento=tipo, activo=True
        )
    except MapeoContable.DoesNotExist:
        raise MapeoContableNoEncontrado(
            f"No hay MapeoContable activo para empresa={empresa.pk!s:.8}, tipo={tipo!r}. "
            "Configure el mapeo en Contabilidad → Configuración de Mapeos."
        )

    cta_debe = mapeo.cuenta_haber if invertir else mapeo.cuenta_debe
    cta_haber = mapeo.cuenta_debe if invertir else mapeo.cuenta_haber
    _validar_cuenta_imputable(cta_debe, contexto=f"mapeo {tipo} (debe)")
    _validar_cuenta_imputable(cta_haber, contexto=f"mapeo {tipo} (haber)")

    diario = _resolver_diario_para_asiento(empresa, tipo, mapeo)
    ambito_resuelto = _resolver_ambito_asiento(ambito, documento, diario)
    descripcion = _descripcion(mapeo.descripcion_plantilla, tipo, documento)
    numero = _siguiente_numero_asiento(tipo, diario)
    contacto = _resolver_contacto_documento_asiento(documento, empresa)
    trimo = _calcular_importes_trimonetarios_linea(empresa, monto, fecha)
    cero = Decimal("0.00")

    asiento = AsientoContable.objects.create(
        id_empresa=empresa,
        id_diario=diario,
        ambito=ambito_resuelto,
        fecha_asiento=fecha,
        numero_asiento=numero,
        descripcion=descripcion,
        id_documento_origen=documento.pk,
        nombre_modelo_origen=documento.__class__.__name__,
        estado_asiento="BORRADOR",
        id_usuario_registro=usuario,
    )

    DetalleAsiento.objects.create(
        id_asiento=asiento,
        id_cuenta_contable=cta_debe,
        id_contacto=contacto,
        id_centro_costo=centro_costo,
        debe=monto,
        haber=Decimal("0"),
        debe_base=trimo["base"],
        haber_base=cero,
        debe_pais=trimo["pais"],
        haber_pais=cero if trimo["pais"] is not None else None,
        debe_referencia=trimo["referencia"],
        haber_referencia=cero if trimo["referencia"] is not None else None,
        tasa_bcv_aplicada=trimo["tasa_bcv"],
        tasa_referencia_aplicada=trimo["tasa_referencia"],
        descripcion_detalle=descripcion,
    )
    DetalleAsiento.objects.create(
        id_asiento=asiento,
        id_cuenta_contable=cta_haber,
        id_contacto=contacto,
        id_centro_costo=centro_costo,
        debe=Decimal("0"),
        haber=monto,
        debe_base=cero,
        haber_base=trimo["base"],
        debe_pais=cero if trimo["pais"] is not None else None,
        haber_pais=trimo["pais"],
        debe_referencia=cero if trimo["referencia"] is not None else None,
        haber_referencia=trimo["referencia"],
        tasa_bcv_aplicada=trimo["tasa_bcv"],
        tasa_referencia_aplicada=trimo["tasa_referencia"],
        descripcion_detalle=descripcion,
    )

    if getattr(empresa, "contabilidad_auto_aprobar", False):
        asiento.estado_asiento = "APROBADO"
        asiento.save(update_fields=["estado_asiento"])

    return asiento


@transaction.atomic
def crear_asiento_manual(
    *,
    empresa: Empresa,
    fecha_asiento: date,
    descripcion: str,
    lineas: list[dict[str, Any]],
    usuario: Usuarios | None = None,
    ambito: str = "FISCAL",
    diario: DiarioContable | None = None,
    numero_asiento: str | None = None,
    aprobar: bool = False,
) -> AsientoContable:
    """Crea atómicamente un asiento contable manual multi-línea cuadrado (FISCAL o GERENCIAL)."""
    from apps.core.models import Contacto

    ambito_norm = str(ambito or "FISCAL").strip().upper()
    if ambito_norm not in _AMBITOS_VALIDOS:
        raise AsientoError(f"Ámbito contable inválido: {ambito!r}. Valores permitidos: FISCAL, GERENCIAL.")

    desc_limpia = (descripcion or "").strip()
    if not desc_limpia:
        raise AsientoError("La descripción del asiento es requerida.")

    if not isinstance(lineas, list) or len(lineas) < 2:
        raise AsientoError("El asiento manual requiere al menos dos líneas contables.")

    validar_periodo_contable_abierto(empresa, fecha_asiento)

    diario_resuelto: DiarioContable | None = None
    if diario is not None:
        if diario.id_empresa_id != empresa.pk or not diario.activo:
            raise AsientoError("El diario contable no pertenece a la empresa activa o está inactivo.")
        diario_resuelto = diario
    else:
        diario_resuelto = (
            DiarioContable.objects.filter(id_empresa=empresa, tipo="VARIOS", ambito=ambito_norm, activo=True)
            .order_by("codigo")
            .first()
            or DiarioContable.objects.filter(id_empresa=empresa, tipo="VARIOS", activo=True).order_by("codigo").first()
        )

    numero_limpio = (numero_asiento or "").strip()
    if numero_limpio:
        if AsientoContable.objects.filter(id_empresa=empresa, numero_asiento=numero_limpio).exists():
            raise AsientoError(f"Ya existe un asiento con el número '{numero_limpio}' en esta empresa.")
        numero_final = numero_limpio
    else:
        numero_final = _siguiente_numero_asiento("MANUAL", diario_resuelto)

    total_debe = Decimal("0.00")
    total_haber = Decimal("0.00")
    lineas_normalizadas: list[dict[str, Any]] = []
    cero = Decimal("0.00")

    for idx, linea in enumerate(lineas, start=1):
        cuenta = linea.get("cuenta")
        if cuenta is None or not isinstance(cuenta, PlanCuentas):
            raise AsientoError(f"Línea {idx}: cuenta contable requerida.")
        if cuenta.id_empresa_id != empresa.pk or not cuenta.activo:
            raise AsientoError(f"Línea {idx}: la cuenta contable no pertenece a la empresa activa o está inactiva.")
        _validar_cuenta_imputable(cuenta, contexto=f"línea {idx}")

        contacto = linea.get("contacto")
        if contacto is not None:
            if not isinstance(contacto, Contacto) or contacto.id_empresa_id != empresa.pk or not contacto.activo:
                raise AsientoError(f"Línea {idx}: el contacto no pertenece a la empresa activa o está inactivo.")

        centro_costo = linea.get("centro_costo")
        if centro_costo is not None:
            if (
                not isinstance(centro_costo, CentroCosto)
                or centro_costo.id_empresa_id != empresa.pk
                or not centro_costo.activo
            ):
                raise AsientoError(
                    f"Línea {idx}: el centro de costo no pertenece a la empresa activa o está inactivo."
                )

        debe = Decimal(str(linea.get("debe", "0"))).quantize(_CENT, rounding=ROUND_HALF_UP)
        haber = Decimal(str(linea.get("haber", "0"))).quantize(_CENT, rounding=ROUND_HALF_UP)
        if debe < cero or haber < cero:
            raise AsientoError(f"Línea {idx}: debe y haber no pueden ser negativos.")
        if (debe > cero and haber > cero) or (debe == cero and haber == cero):
            raise AsientoError(f"Línea {idx}: debe tener monto mayor a cero en Debe o en Haber, nunca ambos ni cero.")

        total_debe += debe
        total_haber += haber
        monto_linea = debe if debe > cero else haber
        trimo = _calcular_importes_trimonetarios_linea(empresa, monto_linea, fecha_asiento)
        det_desc = str(linea.get("descripcion_detalle") or desc_limpia).strip() or desc_limpia
        lineas_normalizadas.append(
            {
                "cuenta": cuenta,
                "contacto": contacto,
                "centro_costo": centro_costo,
                "debe": debe,
                "haber": haber,
                "debe_base": trimo["base"] if debe > cero else cero,
                "haber_base": trimo["base"] if haber > cero else cero,
                "debe_pais": (trimo["pais"] if debe > cero else cero) if trimo["pais"] is not None else None,
                "haber_pais": (trimo["pais"] if haber > cero else cero) if trimo["pais"] is not None else None,
                "debe_referencia": (trimo["referencia"] if debe > cero else cero)
                if trimo["referencia"] is not None
                else None,
                "haber_referencia": (trimo["referencia"] if haber > cero else cero)
                if trimo["referencia"] is not None
                else None,
                "tasa_bcv": trimo["tasa_bcv"],
                "tasa_referencia": trimo["tasa_referencia"],
                "descripcion_detalle": det_desc,
            }
        )

    if total_debe != total_haber or total_debe <= cero:
        raise AsientoError(f"El asiento manual no cuadra (Debe={total_debe}, Haber={total_haber}).")

    _ajustar_desbalance_moneda_lineas(
        lineas_normalizadas,
        campo_debe="debe_pais",
        campo_haber="haber_pais",
        etiqueta="moneda país",
        empresa=empresa,
        descripcion=desc_limpia,
    )
    _ajustar_desbalance_moneda_lineas(
        lineas_normalizadas,
        campo_debe="debe_referencia",
        campo_haber="haber_referencia",
        etiqueta="moneda referencia",
        empresa=empresa,
        descripcion=desc_limpia,
    )

    asiento = AsientoContable.objects.create(
        id_empresa=empresa,
        id_diario=diario_resuelto,
        ambito=ambito_norm,
        fecha_asiento=fecha_asiento,
        numero_asiento=numero_final,
        descripcion=desc_limpia,
        nombre_modelo_origen="MANUAL",
        estado_asiento="BORRADOR",
        id_usuario_registro=usuario,
    )

    DetalleAsiento.objects.bulk_create(
        [
            DetalleAsiento(
                id_asiento=asiento,
                id_cuenta_contable=item["cuenta"],
                id_contacto=item["contacto"],
                id_centro_costo=item["centro_costo"],
                debe=item["debe"],
                haber=item["haber"],
                debe_base=item["debe_base"],
                haber_base=item["haber_base"],
                debe_pais=item["debe_pais"],
                haber_pais=item["haber_pais"],
                debe_referencia=item["debe_referencia"],
                haber_referencia=item["haber_referencia"],
                tasa_bcv_aplicada=item["tasa_bcv"],
                tasa_referencia_aplicada=item["tasa_referencia"],
                descripcion_detalle=item["descripcion_detalle"],
            )
            for item in lineas_normalizadas
        ]
    )

    if aprobar:
        return aprobar_asiento(asiento, usuario=usuario)
    return asiento


@transaction.atomic
def crear_asiento_compuesto(
    *,
    empresa: Empresa,
    descripcion: str,
    lineas: list[dict[str, Any]],
    fecha_asiento: date | None = None,
    documento: Any = None,
    tipo: str = "VARIOS",
    usuario: Usuarios | None = None,
    ambito: str | None = None,
    diario: DiarioContable | None = None,
    numero_asiento: str | None = None,
    aprobar: bool | None = None,
    cuenta_redondeo: PlanCuentas | None = None,
    permitir_redondeo_transaccional: bool = False,
) -> AsientoContable:
    """Crea atómicamente un asiento compuesto multi-línea usando fecha real y cuadre FX trimonetario."""
    from apps.core.models import Contacto

    desc_limpia = (descripcion or "").strip()
    if not desc_limpia:
        raise AsientoValidacionError("La descripción del asiento es requerida.")

    if not isinstance(lineas, list) or len(lineas) < 2:
        raise AsientoValidacionError("El asiento compuesto requiere al menos dos líneas contables.")

    fecha_doc = fecha_asiento or _extraer_fecha_documento(documento)
    validar_periodo_contable_abierto(empresa, fecha_doc)

    diario_resuelto = diario or _resolver_diario_para_asiento(empresa, tipo)
    if diario_resuelto is not None and (diario_resuelto.id_empresa_id != empresa.pk or not diario_resuelto.activo):
        raise AsientoValidacionError("El diario contable no pertenece a la empresa activa o está inactivo.")

    ambito_norm = _resolver_ambito_asiento(ambito, documento, diario_resuelto)

    if cuenta_redondeo is not None:
        if cuenta_redondeo.id_empresa_id != empresa.pk or not cuenta_redondeo.activo:
            raise AsientoValidacionError("La cuenta de redondeo no pertenece a la empresa o está inactiva.")
        _validar_cuenta_imputable(cuenta_redondeo, contexto="cuenta de redondeo")

    numero_limpio = (numero_asiento or "").strip()
    if numero_limpio:
        if AsientoContable.objects.filter(id_empresa=empresa, numero_asiento=numero_limpio).exists():
            raise AsientoValidacionError(f"Ya existe un asiento con el número '{numero_limpio}' en esta empresa.")
        numero_final = numero_limpio
    else:
        numero_final = _siguiente_numero_asiento(tipo, diario_resuelto)

    contacto_doc = _resolver_contacto_documento_asiento(documento, empresa)
    cero = Decimal("0.00")
    total_debe = cero
    total_haber = cero
    lineas_normalizadas: list[dict[str, Any]] = []

    for idx, linea in enumerate(lineas, start=1):
        cuenta = linea.get("cuenta")
        if cuenta is None or not isinstance(cuenta, PlanCuentas):
            raise AsientoValidacionError(f"Línea {idx}: cuenta contable requerida.")
        if cuenta.id_empresa_id != empresa.pk or not cuenta.activo:
            raise AsientoValidacionError(
                f"Línea {idx}: la cuenta contable no pertenece a la empresa activa o está inactiva."
            )
        _validar_cuenta_imputable(cuenta, contexto=f"línea {idx}")

        contacto = linea.get("contacto") or contacto_doc
        if contacto is not None:
            if not isinstance(contacto, Contacto) or contacto.id_empresa_id != empresa.pk or not contacto.activo:
                raise AsientoValidacionError(
                    f"Línea {idx}: el contacto no pertenece a la empresa activa o está inactivo."
                )

        centro_costo = linea.get("centro_costo")
        if centro_costo is not None:
            if (
                not isinstance(centro_costo, CentroCosto)
                or centro_costo.id_empresa_id != empresa.pk
                or not centro_costo.activo
            ):
                raise AsientoValidacionError(
                    f"Línea {idx}: el centro de costo no pertenece a la empresa activa o está inactivo."
                )

        debe = Decimal(str(linea.get("debe", "0"))).quantize(_CENT, rounding=ROUND_HALF_UP)
        haber = Decimal(str(linea.get("haber", "0"))).quantize(_CENT, rounding=ROUND_HALF_UP)
        if debe < cero or haber < cero:
            raise AsientoValidacionError(f"Línea {idx}: debe y haber no pueden ser negativos.")
        if (debe > cero and haber > cero) or (debe == cero and haber == cero):
            raise AsientoValidacionError(
                f"Línea {idx}: debe tener monto mayor a cero en Debe o en Haber, nunca ambos ni cero."
            )

        total_debe += debe
        total_haber += haber
        monto_linea = debe if debe > cero else haber

        trimo = _calcular_importes_trimonetarios_linea(empresa, monto_linea, fecha_doc)

        # Permitir override explícito de importes base/país/referencia (p. ej. tasas FX por línea)
        debe_base = (
            Decimal(str(linea["debe_base"])).quantize(_CENT, rounding=ROUND_HALF_UP)
            if linea.get("debe_base") is not None
            else (trimo["base"] if debe > cero else cero)
        )
        haber_base = (
            Decimal(str(linea["haber_base"])).quantize(_CENT, rounding=ROUND_HALF_UP)
            if linea.get("haber_base") is not None
            else (trimo["base"] if haber > cero else cero)
        )

        if linea.get("debe_pais") is not None or linea.get("haber_pais") is not None:
            debe_pais: Decimal | None = Decimal(str(linea.get("debe_pais") or "0")).quantize(
                _CENT, rounding=ROUND_HALF_UP
            )
            haber_pais: Decimal | None = Decimal(str(linea.get("haber_pais") or "0")).quantize(
                _CENT, rounding=ROUND_HALF_UP
            )
        else:
            debe_pais = (trimo["pais"] if debe > cero else cero) if trimo["pais"] is not None else None
            haber_pais = (trimo["pais"] if haber > cero else cero) if trimo["pais"] is not None else None

        if linea.get("debe_referencia") is not None or linea.get("haber_referencia") is not None:
            debe_ref: Decimal | None = Decimal(str(linea.get("debe_referencia") or "0")).quantize(
                _CENT, rounding=ROUND_HALF_UP
            )
            haber_ref: Decimal | None = Decimal(str(linea.get("haber_referencia") or "0")).quantize(
                _CENT, rounding=ROUND_HALF_UP
            )
        else:
            debe_ref = (trimo["referencia"] if debe > cero else cero) if trimo["referencia"] is not None else None
            haber_ref = (trimo["referencia"] if haber > cero else cero) if trimo["referencia"] is not None else None

        tasa_bcv_linea = linea.get("tasa_bcv_aplicada", trimo["tasa_bcv"])
        tasa_ref_linea = linea.get("tasa_referencia_aplicada", trimo["tasa_referencia"])
        det_desc = str(linea.get("descripcion_detalle") or desc_limpia).strip() or desc_limpia

        lineas_normalizadas.append(
            {
                "cuenta": cuenta,
                "contacto": contacto,
                "centro_costo": centro_costo,
                "debe": debe,
                "haber": haber,
                "debe_base": debe_base,
                "haber_base": haber_base,
                "debe_pais": debe_pais,
                "haber_pais": haber_pais,
                "debe_referencia": debe_ref,
                "haber_referencia": haber_ref,
                "tasa_bcv": tasa_bcv_linea,
                "tasa_referencia": tasa_ref_linea,
                "descripcion_detalle": det_desc,
            }
        )

    if total_debe <= cero and total_haber <= cero:
        raise AsientoValidacionError("El asiento compuesto debe tener montos mayores a cero.")

    if total_debe != total_haber:
        if permitir_redondeo_transaccional:
            _ajustar_desbalance_moneda_lineas(
                lineas_normalizadas,
                campo_debe="debe",
                campo_haber="haber",
                etiqueta="moneda transaccional",
                cuenta_redondeo=cuenta_redondeo,
                empresa=empresa,
                descripcion=desc_limpia,
            )
        else:
            raise AsientoValidacionError(
                f"El asiento compuesto no cuadra en moneda transaccional (Debe={total_debe}, Haber={total_haber})."
            )

    _ajustar_desbalance_moneda_lineas(
        lineas_normalizadas,
        campo_debe="debe_base",
        campo_haber="haber_base",
        etiqueta="moneda base",
        cuenta_redondeo=cuenta_redondeo,
        empresa=empresa,
        descripcion=desc_limpia,
    )
    _ajustar_desbalance_moneda_lineas(
        lineas_normalizadas,
        campo_debe="debe_pais",
        campo_haber="haber_pais",
        etiqueta="moneda país",
        cuenta_redondeo=cuenta_redondeo,
        empresa=empresa,
        descripcion=desc_limpia,
    )
    _ajustar_desbalance_moneda_lineas(
        lineas_normalizadas,
        campo_debe="debe_referencia",
        campo_haber="haber_referencia",
        etiqueta="moneda referencia",
        cuenta_redondeo=cuenta_redondeo,
        empresa=empresa,
        descripcion=desc_limpia,
    )

    doc_pk = getattr(documento, "pk", None) if documento is not None else None
    doc_modelo = getattr(documento, "nombre_modelo_asiento", None) or (
        documento.__class__.__name__ if documento is not None else "COMPUESTO"
    )

    asiento = AsientoContable.objects.create(
        id_empresa=empresa,
        id_diario=diario_resuelto,
        ambito=ambito_norm,
        fecha_asiento=fecha_doc,
        numero_asiento=numero_final,
        descripcion=desc_limpia,
        id_documento_origen=doc_pk,
        nombre_modelo_origen=str(doc_modelo)[:100],
        estado_asiento="BORRADOR",
        id_usuario_registro=usuario,
    )

    DetalleAsiento.objects.bulk_create(
        [
            DetalleAsiento(
                id_asiento=asiento,
                id_cuenta_contable=item["cuenta"],
                id_contacto=item["contacto"],
                id_centro_costo=item["centro_costo"],
                debe=item["debe"],
                haber=item["haber"],
                debe_base=item["debe_base"],
                haber_base=item["haber_base"],
                debe_pais=item["debe_pais"],
                haber_pais=item["haber_pais"],
                debe_referencia=item["debe_referencia"],
                haber_referencia=item["haber_referencia"],
                tasa_bcv_aplicada=item["tasa_bcv"],
                tasa_referencia_aplicada=item["tasa_referencia"],
                descripcion_detalle=item["descripcion_detalle"],
            )
            for item in lineas_normalizadas
        ]
    )

    auto_ap = bool(getattr(empresa, "contabilidad_auto_aprobar", False)) if aprobar is None else bool(aprobar)
    if auto_ap:
        return aprobar_asiento(asiento, usuario=usuario)
    return asiento


@transaction.atomic
def aprobar_asiento(asiento: AsientoContable, *, usuario: Usuarios | None = None) -> AsientoContable:
    """Aprueba atómicamente un asiento en ``BORRADOR`` tras validar período y cuadre."""
    del usuario  # reservado para trazabilidad futura
    asiento_locked = (
        AsientoContable.objects.select_for_update(of=("self",)).select_related("id_empresa").get(pk=asiento.pk)
    )

    if asiento_locked.estado_asiento != "BORRADOR":
        raise AsientoError("Solo se pueden aprobar asientos en estado borrador")

    validar_periodo_contable_abierto(asiento_locked.id_empresa, asiento_locked.fecha_asiento)

    detalles_qs = DetalleAsiento.objects.filter(id_asiento=asiento_locked)
    if detalles_qs.count() < 2:
        raise AsientoError("El asiento debe tener al menos dos líneas contables para aprobarse.")

    if detalles_qs.filter(id_cuenta_contable__es_imputable=False).exists():
        raise AsientoError("El asiento contiene cuentas no imputables (cuentas padre/agrupadoras).")

    agregados = detalles_qs.aggregate(
        total_debe=Coalesce(Sum("debe"), Decimal("0.00")),
        total_haber=Coalesce(Sum("haber"), Decimal("0.00")),
    )
    total_debe = Decimal(str(agregados["total_debe"]))
    total_haber = Decimal(str(agregados["total_haber"]))

    if total_debe != total_haber:
        raise AsientoError(f"El asiento no cuadra. Debe: {total_debe}, Haber: {total_haber}")
    if total_debe <= Decimal("0.00"):
        raise AsientoError("El asiento debe tener un total mayor a cero para aprobarse.")

    asiento_locked.estado_asiento = "APROBADO"
    asiento_locked.save(update_fields=["estado_asiento"])
    return asiento_locked


@transaction.atomic
def revertir_asiento(
    asiento: AsientoContable,
    *,
    usuario: Usuarios | None = None,
    fecha_reversion: date | None = None,
    motivo: str = "",
) -> AsientoContable:
    """Genera un contra-asiento ``APROBADO`` con debe/haber invertidos para un asiento ``APROBADO``."""
    asiento_locked = (
        AsientoContable.objects.select_for_update(of=("self",))
        .select_related("id_empresa", "id_diario")
        .get(pk=asiento.pk)
    )

    if asiento_locked.estado_asiento != "APROBADO":
        raise AsientoError("Solo se pueden revertir asientos en estado APROBADO.")

    if asiento_locked.asiento_revertido_id is not None:
        raise AsientoError("No se puede revertir un contra-asiento.")

    if AsientoContable.objects.filter(asiento_revertido=asiento_locked).exists():
        raise AsientoError("El asiento ya fue revertido.")

    fecha_rev = fecha_reversion or timezone.localdate()
    validar_periodo_contable_abierto(asiento_locked.id_empresa, fecha_rev)

    detalles = list(
        DetalleAsiento.objects.select_related("id_cuenta_contable", "id_contacto")
        .filter(id_asiento=asiento_locked)
        .order_by("fecha_creacion", "pk")
    )
    if not detalles:
        raise AsientoError(f"El asiento {asiento_locked.numero_asiento} no tiene detalles para revertir.")

    total_orig_debe = sum((Decimal(str(d.debe)) for d in detalles), Decimal("0.00"))
    total_orig_haber = sum((Decimal(str(d.haber)) for d in detalles), Decimal("0.00"))
    if total_orig_debe != total_orig_haber:
        raise AsientoError(
            f"El asiento {asiento_locked.numero_asiento} está descuadrado ({total_orig_debe} != {total_orig_haber})."
        )

    diario = asiento_locked.id_diario
    if diario is not None and diario.activo and (diario.prefijo_secuencia or "").strip():
        numero_contra = _siguiente_numero_asiento("REV", diario)
    else:
        numero_contra = _numero_contra_asiento(asiento_locked, fecha=fecha_rev)

    desc_contra = f"Contra-asiento reversión {asiento_locked.numero_asiento}"
    motivo_limpio = (motivo or "").strip()
    if motivo_limpio:
        desc_contra = f"{desc_contra} — {motivo_limpio}"

    contra = AsientoContable.objects.create(
        id_empresa=asiento_locked.id_empresa,
        id_diario=diario,
        ambito=asiento_locked.ambito,
        asiento_revertido=asiento_locked,
        fecha_asiento=fecha_rev,
        numero_asiento=numero_contra,
        descripcion=desc_contra,
        id_documento_origen=asiento_locked.id_documento_origen,
        nombre_modelo_origen=asiento_locked.nombre_modelo_origen,
        estado_asiento="APROBADO",
        id_usuario_registro=usuario,
    )

    total_rev_debe = Decimal("0.00")
    total_rev_haber = Decimal("0.00")
    for det in detalles:
        rev_debe = Decimal(str(det.haber))
        rev_haber = Decimal(str(det.debe))
        DetalleAsiento.objects.create(
            id_asiento=contra,
            id_cuenta_contable=det.id_cuenta_contable,
            id_contacto=det.id_contacto,
            id_centro_costo=det.id_centro_costo,
            debe=rev_debe,
            haber=rev_haber,
            debe_base=det.haber_base,
            haber_base=det.debe_base,
            debe_pais=det.haber_pais,
            haber_pais=det.debe_pais,
            debe_referencia=det.haber_referencia,
            haber_referencia=det.debe_referencia,
            tasa_bcv_aplicada=det.tasa_bcv_aplicada,
            tasa_referencia_aplicada=det.tasa_referencia_aplicada,
            descripcion_detalle=f"Reversión: {det.descripcion_detalle or asiento_locked.descripcion}",
        )
        total_rev_debe += rev_debe
        total_rev_haber += rev_haber

    if total_rev_debe != total_rev_haber:
        raise AsientoError("El contra-asiento de reversión quedó descuadrado.")

    return contra


# ── Períodos contables y cierre de ejercicio ──────────────────────────────────


def _validar_anio_mes(anio: int, mes: int | None = None) -> None:
    if anio < 1900 or anio > 2100:
        raise AsientoError(f"Año contable fuera de rango válido: {anio}.")
    if mes is not None and (mes < 1 or mes > 12):
        raise AsientoError(f"Mes contable inválido: {mes}. Debe estar entre 1 y 12.")


@transaction.atomic
def cerrar_periodo_contable(
    empresa: Empresa,
    anio: int,
    mes: int,
    *,
    usuario: Usuarios | None = None,
    observaciones: str = "",
) -> PeriodoContable:
    """Cierra el período mensual ``(empresa, anio, mes)`` exigiendo cero borradores."""
    _validar_anio_mes(anio, mes)

    borradores = AsientoContable.objects.filter(
        id_empresa=empresa,
        fecha_asiento__year=anio,
        fecha_asiento__month=mes,
        estado_asiento="BORRADOR",
    ).count()
    if borradores > 0:
        raise AsientoError(
            f"No se puede cerrar el período {anio:04d}-{mes:02d}: existen {borradores} "
            "asiento(s) en estado BORRADOR. Apruébelos o anúlelos antes de cerrar."
        )

    periodo, _ = PeriodoContable.objects.get_or_create(
        id_empresa=empresa,
        anio=anio,
        mes=mes,
    )
    periodo_locked = PeriodoContable.objects.select_for_update().get(pk=periodo.pk)
    if periodo_locked.estado == "CERRADO" and periodo_locked.activo:
        return periodo_locked

    periodo_locked.activo = True
    periodo_locked.estado = "CERRADO"
    periodo_locked.fecha_cierre = timezone.now()
    periodo_locked.cerrado_por = usuario
    if observaciones and observaciones.strip():
        periodo_locked.observaciones = observaciones.strip()
    periodo_locked.save(
        update_fields=["activo", "estado", "fecha_cierre", "cerrado_por", "observaciones", "fecha_actualizacion"]
    )
    return periodo_locked


@transaction.atomic
def reabrir_periodo_contable(
    periodo: PeriodoContable,
    *,
    usuario: Usuarios | None = None,
    motivo: str = "",
) -> PeriodoContable:
    """Reabre un período contable cerrado salvo si está ligado a un cierre anual activo."""
    del usuario
    periodo_locked = (
        PeriodoContable.objects.select_for_update(of=("self",)).select_related("asiento_cierre").get(pk=periodo.pk)
    )
    if periodo_locked.estado != "CERRADO":
        raise AsientoError(f"El período {periodo_locked.anio:04d}-{periodo_locked.mes:02d} ya se encuentra abierto.")

    asiento_cierre = periodo_locked.asiento_cierre
    if asiento_cierre is not None:
        cierre_activo = (
            asiento_cierre.estado_asiento == "APROBADO"
            and not AsientoContable.objects.filter(asiento_revertido=asiento_cierre).exists()
        )
        if cierre_activo:
            raise AsientoError(
                f"No se puede reabrir el período {periodo_locked.anio:04d}-{periodo_locked.mes:02d} "
                "porque pertenece a un ejercicio cerrado con asiento de cierre activo."
            )
        periodo_locked.asiento_cierre = None

    periodo_locked.estado = "ABIERTO"
    periodo_locked.fecha_cierre = None
    periodo_locked.cerrado_por = None
    motivo_limpio = (motivo or "").strip()
    if motivo_limpio:
        nota = f"Reapertura: {motivo_limpio}"
        periodo_locked.observaciones = (
            f"{periodo_locked.observaciones}\n{nota}".strip() if periodo_locked.observaciones else nota
        )
    periodo_locked.save(
        update_fields=[
            "asiento_cierre",
            "estado",
            "fecha_cierre",
            "cerrado_por",
            "observaciones",
            "fecha_actualizacion",
        ]
    )
    return periodo_locked


def _saldar_par(neto: Decimal) -> tuple[Decimal, Decimal]:
    if neto > Decimal("0.00"):
        return Decimal("0.00"), neto
    if neto < Decimal("0.00"):
        return abs(neto), Decimal("0.00")
    return Decimal("0.00"), Decimal("0.00")


def _cerrar_ambito_ejercicio(
    empresa: Empresa,
    anio: int,
    ambito: str,
    cuenta_resultado_acumulado: PlanCuentas,
    *,
    fecha_asiento: date,
    usuario: Usuarios | None,
) -> tuple[AsientoContable | None, Decimal, int]:
    """Salda cuentas de resultado de un ``ambito`` (``FISCAL`` o ``GERENCIAL``) con soporte trimonetario."""
    qs_scope = DetalleAsiento.objects.filter(
        id_asiento__id_empresa=empresa,
        id_asiento__estado_asiento="APROBADO",
        id_asiento__fecha_asiento__year=anio,
        id_asiento__ambito=ambito,
        id_cuenta_contable__tipo_cuenta__in=["INGRESO", "COSTO", "GASTO"],
    )
    filas = list(
        qs_scope.values("id_cuenta_contable")
        .annotate(
            sum_debe=Coalesce(Sum("debe"), Decimal("0.00")),
            sum_haber=Coalesce(Sum("haber"), Decimal("0.00")),
            sum_debe_pais=Coalesce(Sum("debe_pais"), Decimal("0.00")),
            sum_haber_pais=Coalesce(Sum("haber_pais"), Decimal("0.00")),
            sum_debe_ref=Coalesce(Sum("debe_referencia"), Decimal("0.00")),
            sum_haber_ref=Coalesce(Sum("haber_referencia"), Decimal("0.00")),
        )
        .order_by("id_cuenta_contable")
    )
    if not filas:
        return None, Decimal("0.00"), 0

    tiene_pais = qs_scope.filter(Q(debe_pais__isnull=False) | Q(haber_pais__isnull=False)).exists()
    tiene_ref = qs_scope.filter(Q(debe_referencia__isnull=False) | Q(haber_referencia__isnull=False)).exists()

    lineas_cuentas: list[dict[str, Any]] = []
    total_debe = Decimal("0.00")
    total_haber = Decimal("0.00")
    total_debe_pais = Decimal("0.00")
    total_haber_pais = Decimal("0.00")
    total_debe_ref = Decimal("0.00")
    total_haber_ref = Decimal("0.00")

    for fila in filas:
        neto_base = (Decimal(str(fila["sum_debe"])) - Decimal(str(fila["sum_haber"]))).quantize(Decimal("0.01"))
        neto_pais = (Decimal(str(fila["sum_debe_pais"])) - Decimal(str(fila["sum_haber_pais"]))).quantize(
            Decimal("0.01")
        )
        neto_ref = (Decimal(str(fila["sum_debe_ref"])) - Decimal(str(fila["sum_haber_ref"]))).quantize(Decimal("0.01"))
        if neto_base == Decimal("0.00") and neto_pais == Decimal("0.00") and neto_ref == Decimal("0.00"):
            continue
        l_debe, l_haber = _saldar_par(neto_base)
        p_debe, p_haber = _saldar_par(neto_pais)
        r_debe, r_haber = _saldar_par(neto_ref)
        lineas_cuentas.append(
            {
                "cuenta_id": fila["id_cuenta_contable"],
                "debe": l_debe,
                "haber": l_haber,
                "debe_pais": p_debe if tiene_pais else None,
                "haber_pais": p_haber if tiene_pais else None,
                "debe_ref": r_debe if tiene_ref else None,
                "haber_ref": r_haber if tiene_ref else None,
            }
        )
        total_debe += l_debe
        total_haber += l_haber
        total_debe_pais += p_debe
        total_haber_pais += p_haber
        total_debe_ref += r_debe
        total_haber_ref += r_haber

    resultado_ejercicio = (total_debe - total_haber).quantize(Decimal("0.01"))
    resultado_pais = (total_debe_pais - total_haber_pais).quantize(Decimal("0.01"))
    resultado_ref = (total_debe_ref - total_haber_ref).quantize(Decimal("0.01"))

    if not lineas_cuentas:
        return None, Decimal("0.00"), 0

    diario = (
        DiarioContable.objects.filter(id_empresa=empresa, tipo="VARIOS", ambito=ambito, activo=True)
        .order_by("codigo")
        .first()
        or DiarioContable.objects.filter(id_empresa=empresa, tipo="VARIOS", activo=True).order_by("codigo").first()
    )
    if diario is not None and (diario.prefijo_secuencia or "").strip():
        numero_cierre = _siguiente_numero_asiento("CIER", diario)
    else:
        numero_cierre = f"CIER-{anio}-{ambito[:3]}-{uuid.uuid4().hex[:6].upper()}"

    asiento_cierre = AsientoContable.objects.create(
        id_empresa=empresa,
        id_diario=diario,
        ambito=ambito,
        es_cierre=True,
        fecha_asiento=fecha_asiento,
        numero_asiento=numero_cierre,
        descripcion=f"Cierre del ejercicio contable {anio} ({ambito})",
        nombre_modelo_origen="PeriodoContable",
        estado_asiento="APROBADO",
        id_usuario_registro=usuario,
    )

    cuentas_map = PlanCuentas.objects.in_bulk([item["cuenta_id"] for item in lineas_cuentas])
    for item in lineas_cuentas:
        DetalleAsiento.objects.create(
            id_asiento=asiento_cierre,
            id_cuenta_contable=cuentas_map[item["cuenta_id"]],
            debe=item["debe"],
            haber=item["haber"],
            debe_base=item["debe"],
            haber_base=item["haber"],
            debe_pais=item["debe_pais"],
            haber_pais=item["haber_pais"],
            debe_referencia=item["debe_ref"],
            haber_referencia=item["haber_ref"],
            descripcion_detalle=f"Cierre ejercicio {anio} ({ambito})",
        )

    pat_debe = abs(resultado_ejercicio) if resultado_ejercicio < Decimal("0.00") else Decimal("0.00")
    pat_haber = resultado_ejercicio if resultado_ejercicio > Decimal("0.00") else Decimal("0.00")
    pat_pais_debe = abs(resultado_pais) if resultado_pais < Decimal("0.00") else Decimal("0.00")
    pat_pais_haber = resultado_pais if resultado_pais > Decimal("0.00") else Decimal("0.00")
    pat_ref_debe = abs(resultado_ref) if resultado_ref < Decimal("0.00") else Decimal("0.00")
    pat_ref_haber = resultado_ref if resultado_ref > Decimal("0.00") else Decimal("0.00")
    etiqueta_res = (
        "Ganancia"
        if resultado_ejercicio > Decimal("0.00")
        else ("Pérdida" if resultado_ejercicio < Decimal("0.00") else "Equilibrio")
    )
    if (
        pat_debe != Decimal("0.00")
        or pat_haber != Decimal("0.00")
        or pat_pais_debe != Decimal("0.00")
        or pat_pais_haber != Decimal("0.00")
        or pat_ref_debe != Decimal("0.00")
        or pat_ref_haber != Decimal("0.00")
    ):
        DetalleAsiento.objects.create(
            id_asiento=asiento_cierre,
            id_cuenta_contable=cuenta_resultado_acumulado,
            debe=pat_debe,
            haber=pat_haber,
            debe_base=pat_debe,
            haber_base=pat_haber,
            debe_pais=pat_pais_debe if tiene_pais else None,
            haber_pais=pat_pais_haber if tiene_pais else None,
            debe_referencia=pat_ref_debe if tiene_ref else None,
            haber_referencia=pat_ref_haber if tiene_ref else None,
            descripcion_detalle=f"Resultado neto del ejercicio {anio} ({etiqueta_res})",
        )
        total_debe += pat_debe
        total_haber += pat_haber

    if total_debe != total_haber:
        raise AsientoError(f"El asiento de cierre del ejercicio {anio} ({ambito}) quedó descuadrado.")

    return asiento_cierre, resultado_ejercicio, len(lineas_cuentas)


@transaction.atomic
def cerrar_ejercicio_contable(
    empresa: Empresa,
    anio: int,
    cuenta_resultado_acumulado: PlanCuentas,
    *,
    usuario: Usuarios | None = None,
    fecha_cierre: date | None = None,
    ambito: str | None = None,
) -> dict[str, Any]:
    """Salda cuentas de resultado (INGRESO/COSTO/GASTO) a PATRIMONIO por ámbito y cierra los 12 períodos."""
    _validar_anio_mes(anio)

    if cuenta_resultado_acumulado.id_empresa_id != empresa.pk:
        raise AsientoError("La cuenta de resultado acumulado no pertenece a la empresa.")
    if not cuenta_resultado_acumulado.activo:
        raise AsientoError("La cuenta de resultado acumulado está inactiva.")
    if cuenta_resultado_acumulado.tipo_cuenta != "PATRIMONIO":
        raise AsientoError("La cuenta de resultado acumulado debe ser de tipo PATRIMONIO.")

    ambitos_objetivo: tuple[str, ...]
    if ambito is not None:
        amb_norm = str(ambito).strip().upper()
        if amb_norm not in _AMBITOS_VALIDOS:
            raise AsientoError(f"Ámbito inválido para cierre: {ambito!r}.")
        ambitos_objetivo = (amb_norm,)
    else:
        ambitos_objetivo = ("FISCAL", "GERENCIAL")

    fecha_asiento = fecha_cierre or date(anio, 12, 31)
    if fecha_asiento.year != anio:
        raise AsientoError(f"La fecha de cierre ({fecha_asiento}) debe pertenecer al ejercicio {anio}.")

    borradores = AsientoContable.objects.filter(
        id_empresa=empresa,
        fecha_asiento__year=anio,
        estado_asiento="BORRADOR",
    ).count()
    if borradores > 0:
        raise AsientoError(
            f"No se puede cerrar el ejercicio {anio}: existen {borradores} asiento(s) en estado BORRADOR."
        )

    ya_existe_cierre = (
        AsientoContable.objects.filter(
            id_empresa=empresa,
            fecha_asiento__year=anio,
            es_cierre=True,
            ambito__in=ambitos_objetivo,
        )
        .exclude(estado_asiento="ANULADO")
        .filter(contra_asiento__isnull=True)
        .exists()
    )
    if ya_existe_cierre:
        raise AsientoError(f"El ejercicio {anio} ya posee un asiento de cierre activo.")

    periodos_con_cierre = (
        PeriodoContable.objects.filter(
            id_empresa=empresa,
            anio=anio,
            activo=True,
            asiento_cierre__isnull=False,
            asiento_cierre__estado_asiento="APROBADO",
        )
        .filter(asiento_cierre__contra_asiento__isnull=True)
        .exists()
    )
    if periodos_con_cierre:
        raise AsientoError(f"El ejercicio {anio} ya tiene períodos cerrados vinculados a un asiento de cierre.")

    asientos_creados: list[AsientoContable] = []
    resultado_total = Decimal("0.00")
    cuentas_saldadas_total = 0

    for amb in ambitos_objetivo:
        asiento_amb, res_amb, cnt_amb = _cerrar_ambito_ejercicio(
            empresa,
            anio,
            amb,
            cuenta_resultado_acumulado,
            fecha_asiento=fecha_asiento,
            usuario=usuario,
        )
        if asiento_amb is not None:
            asientos_creados.append(asiento_amb)
            resultado_total += res_amb
            cuentas_saldadas_total += cnt_amb

    asiento_cierre = next((a for a in asientos_creados if a.ambito == "FISCAL"), None)
    if asiento_cierre is None and asientos_creados:
        asiento_cierre = asientos_creados[0]

    ahora = timezone.now()
    periodos_cerrados: list[PeriodoContable] = []
    for mes in range(1, 13):
        periodo, _ = PeriodoContable.objects.get_or_create(
            id_empresa=empresa,
            anio=anio,
            mes=mes,
        )
        p_locked = PeriodoContable.objects.select_for_update().get(pk=periodo.pk)
        p_locked.activo = True
        p_locked.estado = "CERRADO"
        if p_locked.fecha_cierre is None:
            p_locked.fecha_cierre = ahora
        if p_locked.cerrado_por_id is None and usuario is not None:
            p_locked.cerrado_por = usuario
        p_locked.asiento_cierre = asiento_cierre
        p_locked.save(
            update_fields=[
                "activo",
                "estado",
                "fecha_cierre",
                "cerrado_por",
                "asiento_cierre",
                "fecha_actualizacion",
            ]
        )
        periodos_cerrados.append(p_locked)

    return {
        "anio": anio,
        "asiento_cierre": asiento_cierre,
        "asientos_cierre": asientos_creados,
        "resultado_ejercicio": resultado_total.quantize(Decimal("0.01")),
        "periodos_cerrados": periodos_cerrados,
        "cantidad_cuentas_saldadas": cuentas_saldadas_total,
    }
