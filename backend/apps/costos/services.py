"""Persistencia del costeo real de una orden de fabricación (Sub-fase 1.I).

`manufactura.services.costeo_real_orden` calcula el costo real de una OF pero no
lo guarda; la app `costos` quedaba sin datos. Este módulo materializa ese cálculo
como registros `CostoProduccion` (uno por tipo de costo) cuando la OF se cierra,
habilitando el reporte de costos y el análisis de variación.

Reglas: Decimal en todo (R-CODE-4), atómico (R-CODE-11), aislado por empresa
(R-CODE-1) e idempotente (no duplica si la OF ya fue costeada).
"""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

# Mapa tipo de CostoProduccion → clave del dict de costeo_real_orden.
_TIPOS = (
    ("MATERIAL_DIRECTO", "costo_materiales"),
    ("MANO_OBRA_DIRECTA", "mano_obra"),
    ("COSTOS_INDIRECTOS", "costos_indirectos"),
)

_CUATRO = Decimal("0.0001")


def _d(x) -> Decimal:
    return x if isinstance(x, Decimal) else Decimal(str(x))


@transaction.atomic
def persistir_costos_orden(orden, *, fecha_hora=None, forzar=False):
    """Crea los `CostoProduccion` de la OF a partir de su costeo real.

    - Idempotente: si la OF ya tiene costos activos no crea duplicados (salvo
      `forzar=True`, que desactiva los previos y recostea).
    - La cantidad base es lo realmente producido (suma de `ProduccionTerminada`),
      con fallback a la cantidad planificada de la OF.
    - Moneda: la moneda base de la empresa (`id_moneda_base`).

    Devuelve la lista de `CostoProduccion` creados (vacía si ya existían).
    """
    from apps.manufactura.models import ProduccionTerminada
    from apps.manufactura.services import ManufacturaError, costeo_real_orden

    from .models import CostoProduccion

    existentes = CostoProduccion.objects.filter(id_orden_produccion=orden, activo=True)
    if existentes.exists():
        if not forzar:
            return []
        existentes.update(activo=False)

    moneda = orden.empresa.id_moneda_base
    if moneda is None:
        raise ManufacturaError("La empresa no tiene moneda base configurada; no se puede costear la orden.")

    producido = sum(
        (_d(p.cantidad) for p in ProduccionTerminada.objects.filter(orden_produccion=orden)),
        Decimal("0"),
    )
    if producido <= 0:
        producido = _d(orden.cantidad)

    costo = costeo_real_orden(orden, cantidad_producida=producido)
    fecha = fecha_hora or timezone.now()

    creados = []
    for tipo, clave in _TIPOS:
        total = _d(costo[clave])
        unitario = (total / producido).quantize(_CUATRO)
        creados.append(
            CostoProduccion.objects.create(
                id_empresa=orden.empresa,
                id_orden_produccion=orden,
                tipo_costo=tipo,
                costo_unitario=unitario,
                cantidad=producido,
                costo_total=total,
                id_moneda=moneda,
                fecha_calculo=fecha,
            )
        )
    return creados


@transaction.atomic
def generar_analisis_variacion_orden(orden, *, fecha_hora=None, usuario=None, forzar=False):
    """Genera registros `AnalisisVariacionCosto` comparando el costo real vs
    el `CostoEstandarProducto` vigente del producto terminado (Ola 2D).

    Si existe mapeo `VARIACION_COSTO_WIP` activo y variación neta != 0, contabiliza
    la variación contra WIP vía `generar_asiento_o_fallar`.
    """
    from apps.contabilidad.models import MapeoContable
    from apps.contabilidad.services import generar_asiento_o_fallar
    from apps.manufactura.models import ProduccionTerminada
    from apps.manufactura.services import costeo_real_orden

    from .models import AnalisisVariacionCosto, CostoEstandarProducto, CostoProduccion

    existentes = AnalisisVariacionCosto.objects.filter(id_orden_produccion=orden, activo=True)
    if existentes.exists():
        if not forzar:
            return []
        existentes.update(activo=False)

    fecha = fecha_hora or timezone.now()
    fecha_dia = fecha.date()
    producido = sum(
        (_d(p.cantidad) for p in ProduccionTerminada.objects.filter(orden_produccion=orden)),
        Decimal("0"),
    )
    if producido <= 0:
        producido = _d(orden.cantidad)

    reales_qs = list(CostoProduccion.objects.filter(id_orden_produccion=orden, activo=True))
    if reales_qs:
        mapa_real = {r.tipo_costo: _d(r.costo_total) for r in reales_qs}
    else:
        costo_calc = costeo_real_orden(orden, cantidad_producida=producido)
        mapa_real = {tipo: _d(costo_calc[clave]) for tipo, clave in _TIPOS}

    estandares_qs = (
        CostoEstandarProducto.objects.filter(
            id_empresa=orden.empresa,
            id_producto=orden.producto,
            activo=True,
            fecha_vigencia_desde__lte=fecha_dia,
        )
        .filter(Q(fecha_vigencia_hasta__isnull=True) | Q(fecha_vigencia_hasta__gte=fecha_dia))
        .order_by("-fecha_vigencia_desde", "-fecha_creacion")
    )
    estandar_por_tipo: dict[str, CostoEstandarProducto] = {}
    for est in estandares_qs:
        estandar_por_tipo.setdefault(est.tipo_costo, est)

    creados = []
    variacion_neta = Decimal("0")
    for tipo, _clave in _TIPOS:
        est = estandar_por_tipo.get(tipo)
        if est is None and tipo == "COSTOS_INDIRECTOS":
            est = estandar_por_tipo.get("OVERHEAD")
        if est is None:
            continue

        costo_est = (_d(est.costo_unitario_estandar) * producido).quantize(_CUATRO)
        costo_real = _d(mapa_real.get(tipo, Decimal("0"))).quantize(_CUATRO)
        variacion_total = (costo_real - costo_est).quantize(_CUATRO)
        if variacion_total < Decimal("0"):
            tipo_variacion = "FAVORABLE"
        elif variacion_total > Decimal("0"):
            tipo_variacion = "DESFAVORABLE"
        else:
            tipo_variacion = "NEUTRO"

        if costo_est > Decimal("0"):
            pct = ((variacion_total / costo_est) * Decimal("100")).quantize(Decimal("0.01"))
        else:
            pct = Decimal("0.00")

        creados.append(
            AnalisisVariacionCosto.objects.create(
                id_empresa=orden.empresa,
                id_orden_produccion=orden,
                id_producto=orden.producto,
                tipo_costo=tipo,
                costo_estandar=costo_est,
                costo_real=costo_real,
                variacion_cantidad=Decimal("0"),
                variacion_precio=variacion_total,
                variacion_total=variacion_total,
                porcentaje_variacion=pct,
                tipo_variacion=tipo_variacion,
                fecha_analisis=fecha,
                observaciones=f"Análisis automático al cierre OP {orden.pk}",
            )
        )
        variacion_neta += variacion_total

    if creados and abs(variacion_neta) > Decimal("0"):
        from apps.contabilidad.models import DetalleAsiento

        mapeo_var = (
            MapeoContable.objects.select_related("cuenta_debe", "cuenta_haber")
            .filter(id_empresa=orden.empresa, tipo_asiento="VARIACION_COSTO_WIP", activo=True)
            .first()
        )
        if mapeo_var is not None:
            ids_docs_op = [orden.pk]
            ids_docs_op.extend(orden.produccion_terminada.values_list("pk", flat=True))
            ids_docs_op.extend(orden.etapas.values_list("pk", flat=True))
            lineas_wip = DetalleAsiento.objects.filter(
                id_asiento__id_empresa=orden.empresa,
                id_asiento__id_documento_origen__in=ids_docs_op,
                id_cuenta_contable=mapeo_var.cuenta_haber,
            ).exclude(id_asiento__estado_asiento="ANULADO")
            debe_wip = sum((Decimal(str(d.debe)) for d in lineas_wip), Decimal("0.00"))
            haber_wip = sum((Decimal(str(d.haber)) for d in lineas_wip), Decimal("0.00"))
            saldo_wip_orden = (debe_wip - haber_wip).quantize(Decimal("0.01"))
            # Si PRODUCCION_TERMINADA_WIP ya capitalizó el 100 % del costo real dejando 1.1.08 WIP == 0.00,
            # no se reabre saldo fantasma en WIP; solo se liquida si quedó un remanente real de variación en WIP.
            if saldo_wip_orden != Decimal("0.00"):
                generar_asiento_o_fallar(
                    "VARIACION_COSTO_WIP",
                    creados[0],
                    orden.empresa,
                    monto=abs(saldo_wip_orden),
                    usuario=usuario,
                    invertir=(saldo_wip_orden < Decimal("0.00")),
                )

    return creados
