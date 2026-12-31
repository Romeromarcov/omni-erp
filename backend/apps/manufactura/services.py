"""Lógica de manufactura (Ola 5.3): explosión de BOM, órdenes de producción,
consumo de materiales ↔ inventario, costeo real y MRP básico.

El cálculo (explosión, MRP, costeo) está aislado en funciones PURAS (Decimal, sin
I/O) para ser testeable y portable (§5.2-ter); la orquestación lee/escribe el ORM
y reutiliza `inventario.services.registrar_movimiento` (R-CODE-11 vía inventario).
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Sequence

from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


class ManufacturaError(Exception):
    pass


# ── Estructuras puras ────────────────────────────────────────────────────────


@dataclass(frozen=True)
class ComponenteBOM:
    producto_id: str
    cantidad_requerida: Decimal
    es_opcional: bool = False
    porcentaje_merma: Decimal = Decimal("0")


@dataclass(frozen=True)
class RequerimientoMaterial:
    producto_id: str
    cantidad: Decimal


@dataclass(frozen=True)
class FaltanteMaterial:
    producto_id: str
    requerido: Decimal
    disponible: Decimal
    a_comprar: Decimal
    esperado_oc: Decimal = Decimal("0")
    comprometido: Decimal = Decimal("0")


def _d(x: Any) -> Decimal:
    return x if isinstance(x, Decimal) else Decimal(str(x))


# ── Núcleo puro ──────────────────────────────────────────────────────────────


def _explotar_componentes_puros(
    componentes: Sequence[ComponenteBOM],
    cant: Decimal,
    *,
    incluir_opcionales: bool,
    sub_boms: dict[str, list[ComponenteBOM]] | None,
    visitados: frozenset[str],
    reqs: dict[str, Decimal],
) -> None:
    for c in componentes:
        if c.es_opcional and not incluir_opcionales:
            continue
        merma = _d(c.porcentaje_merma)
        if merma < Decimal("0"):
            raise ManufacturaError("El porcentaje de merma no puede ser negativo.")
        cant_comp = _d(c.cantidad_requerida) * cant
        if merma > Decimal("0"):
            cant_comp = (cant_comp * (Decimal("1") + merma / Decimal("100"))).quantize(Decimal("0.0001"))

        if sub_boms and c.producto_id in sub_boms:
            if c.producto_id in visitados:
                raise ManufacturaError(f"Ciclo detectado en BOM para producto {c.producto_id}.")
            _explotar_componentes_puros(
                sub_boms[c.producto_id],
                cant_comp,
                incluir_opcionales=incluir_opcionales,
                sub_boms=sub_boms,
                visitados=visitados | {c.producto_id},
                reqs=reqs,
            )
        else:
            if c.producto_id in visitados:
                raise ManufacturaError(f"Ciclo detectado en BOM para producto {c.producto_id}.")
            reqs[c.producto_id] = reqs.get(c.producto_id, Decimal("0")) + cant_comp


def explotar_bom(
    componentes: Sequence[ComponenteBOM] | Any,
    cantidad_a_producir: Any,
    *,
    incluir_opcionales: bool = False,
    sub_boms: dict[str, list[ComponenteBOM]] | None = None,
) -> list[RequerimientoMaterial]:
    """Explota una lista de materiales (multinivel, con detección de ciclos y merma):
    cantidad total de cada componente hoja para producir `cantidad_a_producir` unidades."""
    cant = _d(cantidad_a_producir)
    if cant <= 0:
        raise ManufacturaError("La cantidad a producir debe ser positiva.")
    if hasattr(componentes, "detalles"):
        return explotar_lista_materiales(componentes, cant, incluir_opcionales=incluir_opcionales)
    reqs: dict[str, Decimal] = {}
    _explotar_componentes_puros(
        componentes,
        cant,
        incluir_opcionales=incluir_opcionales,
        sub_boms=sub_boms,
        visitados=frozenset(),
        reqs=reqs,
    )
    return [RequerimientoMaterial(pid, q) for pid, q in reqs.items()]


def calcular_mrp(
    requerimientos: list[RequerimientoMaterial],
    stock_disponible: dict[str, Decimal],
    *,
    recepciones_esperadas: dict[str, Decimal] | None = None,
    comprometido_otras_of: dict[str, Decimal] | None = None,
) -> list[FaltanteMaterial]:
    """MRP neto: compara requerimientos contra stock libre + recepciones esperadas (OC)
    − comprometido en otras órdenes abiertas."""
    esp_map = recepciones_esperadas or {}
    comp_map = comprometido_otras_of or {}
    faltantes: list[FaltanteMaterial] = []
    for req in requerimientos:
        disp = _d(stock_disponible.get(req.producto_id, Decimal("0")))
        esp = _d(esp_map.get(req.producto_id, Decimal("0")))
        comp = _d(comp_map.get(req.producto_id, Decimal("0")))
        neto_proyectado = disp + esp - comp
        a_comprar = req.cantidad - neto_proyectado
        if a_comprar < 0:
            a_comprar = Decimal("0")
        faltantes.append(
            FaltanteMaterial(
                req.producto_id,
                req.cantidad,
                disp,
                a_comprar,
                esperado_oc=esp,
                comprometido=comp,
            )
        )
    return faltantes


def calcular_costo_mano_obra(
    etapas: list[tuple],  # [(horas, tarifa_hora, pago_destajo), ...]
) -> Decimal:
    """Mano de obra real de una OF a partir de sus etapas completadas:
    Σ (horas × tarifa) + pago a destajo. Función pura, Decimal."""
    total = Decimal("0")
    for horas, tarifa, destajo in etapas:
        total += _d(horas) * _d(tarifa) + _d(destajo)
    return total


def calcular_overhead(base: Decimal, porcentaje: Decimal) -> Decimal:
    """Overhead configurable: % sobre la base (materiales + mano de obra)."""
    return (_d(base) * _d(porcentaje) / Decimal("100")).quantize(Decimal("0.0001"))


def calcular_costo_produccion(
    consumos: list[tuple],  # [(costo_unitario, cantidad), ...]
    *,
    mano_obra: Decimal = Decimal("0"),
    costos_indirectos: Decimal = Decimal("0"),
    cantidad_producida: Decimal = Decimal("1"),
) -> dict:
    """Costo real de una OF: materiales + mano de obra + indirectos; y el costo
    unitario = costo_total / cantidad_producida."""
    cant = _d(cantidad_producida)
    if cant <= 0:
        raise ManufacturaError("La cantidad producida debe ser positiva.")
    cuatro = Decimal("0.0001")
    costo_materiales = sum((_d(cu) * _d(q) for cu, q in consumos), Decimal("0")).quantize(cuatro)
    costo_total = (costo_materiales + _d(mano_obra) + _d(costos_indirectos)).quantize(cuatro)
    costo_unitario = (costo_total / cant).quantize(cuatro)
    return {
        "costo_materiales": costo_materiales,
        "mano_obra": _d(mano_obra).quantize(cuatro),
        "costos_indirectos": _d(costos_indirectos).quantize(cuatro),
        "costo_total": costo_total,
        "costo_unitario": costo_unitario,
    }


# ── Orquestación (ORM) ───────────────────────────────────────────────────────


def _explotar_lista_recursiva(
    lista: Any,
    cant: Decimal,
    *,
    incluir_opcionales: bool,
    visitados: frozenset[str],
    acc: dict[str, Decimal],
) -> None:
    from .models import ListaMateriales

    root_pid = str(lista.producto_final_id)
    if root_pid in visitados:
        raise ManufacturaError("Ciclo detectado en la lista de materiales (BOM).")
    nuevos_visitados = visitados | {root_pid}

    detalles = list(lista.detalles.select_related("id_producto", "id_unidad_medida").all())
    prod_ids = [d.id_producto_id for d in detalles]
    sub_listas_por_prod: dict[Any, Any] = {}
    if prod_ids:
        for sub in (
            ListaMateriales.objects.filter(empresa=lista.empresa, producto_final_id__in=prod_ids, activo=True)
            .prefetch_related("detalles__id_producto", "detalles__id_unidad_medida")
            .order_by("id")
        ):
            sub_listas_por_prod.setdefault(sub.producto_final_id, sub)

    for det in detalles:
        if det.es_opcional and not incluir_opcionales:
            continue
        merma = _d(getattr(det, "porcentaje_merma", Decimal("0")) or Decimal("0"))
        if merma < Decimal("0"):
            raise ManufacturaError("El porcentaje de merma no puede ser negativo.")
        qty_det = _d(det.cantidad_requerida) * cant
        if merma > Decimal("0"):
            qty_det = (qty_det * (Decimal("1") + merma / Decimal("100"))).quantize(Decimal("0.0001"))

        prod = det.id_producto
        if (
            det.id_unidad_medida_id
            and getattr(prod, "id_unidad_medida_base_id", None)
            and det.id_unidad_medida_id != prod.id_unidad_medida_base_id
        ):
            from django.db.models import Q

            from apps.inventario.models import ConversionUnidadMedida
            from apps.inventario.services import convertir_a_unidad_base

            tiene_conv = (
                ConversionUnidadMedida.objects.filter(
                    id_empresa=lista.empresa,
                    id_producto=prod,
                    activo=True,
                )
                .filter(
                    Q(id_unidad_origen_id=det.id_unidad_medida_id, id_unidad_destino_id=prod.id_unidad_medida_base_id)
                    | Q(
                        id_unidad_origen_id=prod.id_unidad_medida_base_id,
                        id_unidad_destino_id=det.id_unidad_medida_id,
                    )
                )
                .exists()
            )
            if tiene_conv:
                qty_det, _ = convertir_a_unidad_base(lista.empresa, prod, qty_det, det.id_unidad_medida)

        pid = str(det.id_producto_id)
        if pid in nuevos_visitados:
            raise ManufacturaError("Ciclo detectado en la lista de materiales (BOM).")

        sub_lista = sub_listas_por_prod.get(det.id_producto_id)
        if sub_lista is not None:
            _explotar_lista_recursiva(
                sub_lista,
                qty_det,
                incluir_opcionales=incluir_opcionales,
                visitados=nuevos_visitados,
                acc=acc,
            )
        else:
            acc[pid] = acc.get(pid, Decimal("0")) + qty_det


def explotar_lista_materiales(
    lista: Any, cantidad: Any, *, incluir_opcionales: bool = False
) -> list[RequerimientoMaterial]:
    """Explota una `ListaMateriales` del ORM (multinivel + merma + anti-ciclos) para `cantidad` unidades."""
    cant = _d(cantidad)
    if cant <= 0:
        raise ManufacturaError("La cantidad a producir debe ser positiva.")
    acc: dict[str, Decimal] = {}
    _explotar_lista_recursiva(
        lista,
        cant,
        incluir_opcionales=incluir_opcionales,
        visitados=frozenset(),
        acc=acc,
    )
    return [RequerimientoMaterial(pid, q) for pid, q in acc.items()]


@transaction.atomic
def crear_orden_produccion(
    *, empresa, producto, cantidad, fecha_inicio=None, lista_materiales=None, ruta_produccion=None, observaciones=""
):
    """Crea una OrdenProduccion en estado pendiente."""
    from .models import OrdenProduccion

    if _d(cantidad) <= 0:
        raise ManufacturaError("La cantidad de la orden debe ser positiva.")
    orden = OrdenProduccion.objects.create(
        empresa=empresa,
        producto=producto,
        cantidad=_d(cantidad),
        fecha_inicio=fecha_inicio or timezone.now().date(),
        estado="pendiente",
        lista_materiales=lista_materiales,
        ruta_produccion=ruta_produccion,
        observaciones=observaciones,
    )
    # 1.I — materializar las etapas vigentes del catálogo de la empresa.
    # Si la empresa no configuró etapas, la OF opera sin ellas (flujo simple).
    crear_etapas_para_orden(orden)
    return orden


# ── Etapas de OF (1.I) ───────────────────────────────────────────────────────


@transaction.atomic
def crear_etapas_estandar(empresa):
    """Siembra el catálogo de etapas estándar de mueblería para una empresa
    (corte → ensamble → lijado → pintura → tapizado → control final).
    Idempotente: no duplica códigos ya existentes."""
    from .models import ETAPAS_ESTANDAR, EtapaProduccion

    creadas = []
    for i, (codigo, nombre) in enumerate(ETAPAS_ESTANDAR, start=1):
        etapa, creada = EtapaProduccion.objects.get_or_create(
            empresa=empresa, codigo=codigo, defaults={"nombre": nombre, "orden": i}
        )
        if creada:
            creadas.append(etapa)
    return creadas


@transaction.atomic
def crear_etapas_para_orden(orden):
    """Copia la secuencia vigente de etapas (catálogo activo de la empresa)
    a la OF. No hace nada si la OF ya tiene etapas."""
    from .models import EtapaOrdenProduccion, EtapaProduccion

    if orden.etapas.exists():
        return list(orden.etapas.all())
    catalogo = EtapaProduccion.objects.filter(empresa=orden.empresa, activo=True).order_by("orden")
    return [
        EtapaOrdenProduccion.objects.create(orden_produccion=orden, etapa=etapa, orden=i)
        for i, etapa in enumerate(catalogo, start=1)
    ]


@transaction.atomic
def avanzar_etapa_orden(
    orden,
    *,
    usuario,
    horas_trabajadas=Decimal("0"),
    tarifa_hora=Decimal("0"),
    cantidad_destajo=Decimal("0"),
    observaciones="",
):
    """Completa la siguiente etapa pendiente de la OF (en secuencia) registrando
    quién/cuándo y la mano de obra de la etapa: horas × tarifa y/o pago a
    destajo (cantidad × tarifa_destajo de la etapa del catálogo)."""
    if orden.estado in ("finalizada", "cancelada"):
        raise ManufacturaError(f"La orden está {orden.estado}; no admite avance de etapas.")

    # select_for_update: dos avances concurrentes no deben completar la misma etapa.
    etapa_of = (
        orden.etapas.select_for_update().filter(estado="pendiente").order_by("orden").select_related("etapa").first()
    )
    if etapa_of is None:
        raise ManufacturaError("La orden no tiene etapas pendientes.")

    horas = _d(horas_trabajadas)
    tarifa = _d(tarifa_hora)
    cant_destajo = _d(cantidad_destajo)
    if horas < 0 or tarifa < 0 or cant_destajo < 0:
        raise ManufacturaError("Horas, tarifa y cantidad a destajo no pueden ser negativas.")

    etapa_of.estado = "completada"
    etapa_of.horas_trabajadas = horas
    etapa_of.tarifa_hora = tarifa
    etapa_of.cantidad_destajo = cant_destajo
    etapa_of.pago_destajo = (cant_destajo * _d(etapa_of.etapa.tarifa_destajo)).quantize(Decimal("0.0001"))
    etapa_of.completada_por = usuario
    etapa_of.fecha_completada = timezone.now()
    if observaciones:
        etapa_of.observaciones = observaciones
    etapa_of.save()

    if orden.estado == "pendiente":
        orden.estado = "en_proceso"
        orden.save(update_fields=["estado"])

    mo_etapa = _d(etapa_of.costo_mano_obra)
    if mo_etapa > Decimal("0"):
        _contabilizar_wip(orden.empresa, "MOD_WIP", etapa_of, monto=mo_etapa, usuario=usuario)
    return etapa_of


def costo_mano_obra_orden(orden) -> Decimal:
    """Mano de obra real acumulada de la OF (etapas completadas)."""
    return calcular_costo_mano_obra(
        [(e.horas_trabajadas, e.tarifa_hora, e.pago_destajo) for e in orden.etapas.filter(estado="completada")]
    )


def _overhead_empresa(empresa, base: Decimal) -> Decimal:
    """Overhead según ConfiguracionManufactura de la empresa (0 si no hay)."""
    from .models import ConfiguracionManufactura

    config = ConfiguracionManufactura.objects.filter(empresa=empresa).first()
    if config is None:
        return Decimal("0")
    return calcular_overhead(base, config.porcentaje_overhead)


def costeo_real_orden(orden, *, mano_obra=None, costos_indirectos=None, cantidad_producida=None) -> dict:
    """Costeo real de la OF: materiales consumidos (al costo del movimiento de
    inventario) + mano de obra (etapas: horas × tarifa + destajo, salvo monto
    explícito) + overhead configurable (salvo monto explícito).

    Devuelve el dict de `calcular_costo_produccion` (Decimal en todo, R-CODE-4).
    """
    from .models import ConsumoMaterial

    consumos = ConsumoMaterial.objects.filter(orden_produccion=orden).select_related("producto")
    # costo_unitario es el snapshot del movimiento; los consumos legados (0)
    # caen al costo_promedio vigente del producto.
    pares = [
        (c.costo_unitario if _d(c.costo_unitario) > 0 else c.producto.costo_promedio, c.cantidad) for c in consumos
    ]
    mo = _d(mano_obra) if mano_obra is not None else costo_mano_obra_orden(orden)
    costo_materiales = sum((_d(cu) * _d(q) for cu, q in pares), Decimal("0"))
    oh = (
        _d(costos_indirectos)
        if costos_indirectos is not None
        else _overhead_empresa(orden.empresa, costo_materiales + mo)
    )
    cant = _d(cantidad_producida) if cantidad_producida is not None else _d(orden.cantidad)
    return calcular_costo_produccion(pares, mano_obra=mo, costos_indirectos=oh, cantidad_producida=cant)


def _contabilizar_wip(empresa: Any, tipo_asiento: str, origen: Any, *, monto: Decimal, usuario: Any) -> Any:
    """Contabiliza movimientos WIP sólo si existe MapeoContable activo para la empresa."""
    if monto <= Decimal("0") or empresa is None:
        return None
    from apps.contabilidad.models import MapeoContable
    from apps.contabilidad.services import generar_asiento_o_fallar

    if not MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento=tipo_asiento, activo=True).exists():
        return None
    return generar_asiento_o_fallar(tipo_asiento, origen, empresa, monto=monto, usuario=usuario)


def calcular_mrp_orden(orden: Any, *, almacen: Any = None, incluir_opcionales: bool = False) -> list[dict[str, Any]]:
    """MRP neto de la OF: explosión multinivel vs StockActual libre + OC abiertas
    − comprometido por otras OF abiertas."""
    if orden.lista_materiales is None:
        raise ManufacturaError("La orden no tiene lista de materiales asociada.")
    return calcular_mrp_lista(
        orden.lista_materiales,
        orden.cantidad,
        almacen=almacen,
        incluir_opcionales=incluir_opcionales,
        orden_excluir=orden,
    )


def calcular_mrp_lista(
    lista: Any,
    cantidad: Any,
    *,
    almacen: Any = None,
    incluir_opcionales: bool = False,
    orden_excluir: Any = None,
) -> list[dict[str, Any]]:
    """MRP neto: compara requerimientos BOM (multinivel + merma) contra stock libre
    + recepciones esperadas de OC abiertas − comprometido en otras OF abiertas."""
    from apps.compras.models import DetalleOrdenCompra, DetalleRecepcionMercancia
    from apps.inventario.models import Producto, StockActual

    from .models import ConsumoMaterial, OrdenProduccion

    requerimientos = explotar_lista_materiales(lista, cantidad, incluir_opcionales=incluir_opcionales)
    producto_ids: list[Any] = [r.producto_id for r in requerimientos]
    if not producto_ids:
        return []

    stock_qs = StockActual.objects.filter(id_empresa=lista.empresa, id_producto_id__in=producto_ids)
    if almacen is not None:
        stock_qs = stock_qs.filter(id_almacen=almacen)
    disponible: dict[str, Decimal] = {}
    for s in stock_qs:
        neto = _d(s.cantidad_disponible) - _d(s.cantidad_comprometida)
        disponible[str(s.id_producto_id)] = disponible.get(str(s.id_producto_id), Decimal("0")) + neto

    # Recepciones esperadas de órdenes de compra abiertas (ENVIADA / APROBADA / PARCIAL)
    esperado_oc: dict[str, Decimal] = {}
    oc_detalles = list(
        DetalleOrdenCompra.objects.filter(
            id_orden_compra__id_empresa=lista.empresa,
            id_orden_compra__activo=True,
            id_orden_compra__estado__in=["ENVIADA", "APROBADA", "PARCIAL"],
            id_producto_id__in=producto_ids,
        ).select_related("id_orden_compra")
    )
    if oc_detalles:
        oc_ids = {d.id_orden_compra_id for d in oc_detalles}
        recibido_map: dict[tuple[Any, Any], Decimal] = {}
        for rdet in DetalleRecepcionMercancia.objects.filter(
            id_recepcion__id_orden_compra_id__in=oc_ids,
            id_recepcion__activo=True,
            id_producto_id__in=producto_ids,
        ).select_related("id_recepcion"):
            key = (rdet.id_recepcion.id_orden_compra_id, rdet.id_producto_id)
            recibido_map[key] = recibido_map.get(key, Decimal("0")) + _d(rdet.cantidad_recibida)

        for d in oc_detalles:
            ya_rec = recibido_map.get((d.id_orden_compra_id, d.id_producto_id), Decimal("0"))
            pendiente_oc = _d(d.cantidad) - ya_rec
            if pendiente_oc > Decimal("0"):
                pid_str = str(d.id_producto_id)
                esperado_oc[pid_str] = esperado_oc.get(pid_str, Decimal("0")) + pendiente_oc

    # Comprometido por otras OF abiertas (pendiente / en_proceso / parcial)
    comprometido_of: dict[str, Decimal] = {}
    otras_qs = OrdenProduccion.objects.filter(
        empresa=lista.empresa,
        estado__in=["pendiente", "en_proceso", "parcial"],
        lista_materiales__isnull=False,
    ).select_related("lista_materiales")
    if orden_excluir is not None:
        otras_qs = otras_qs.exclude(pk=orden_excluir.pk)

    otras_list = list(otras_qs)
    if otras_list:
        consumido_por_op: dict[tuple[Any, str], Decimal] = {}
        for cons in ConsumoMaterial.objects.filter(
            orden_produccion_id__in=[o.pk for o in otras_list],
            producto_id__in=producto_ids,
        ):
            ckey = (cons.orden_produccion_id, str(cons.producto_id))
            consumido_por_op[ckey] = consumido_por_op.get(ckey, Decimal("0")) + _d(cons.cantidad)

        prod_set = set(producto_ids)
        for otra in otras_list:
            if otra.lista_materiales is None:
                continue
            reqs_otra = explotar_lista_materiales(
                otra.lista_materiales, otra.cantidad, incluir_opcionales=incluir_opcionales
            )
            for req_o in reqs_otra:
                if req_o.producto_id not in prod_set:
                    continue
                ya_cons = consumido_por_op.get((otra.pk, req_o.producto_id), Decimal("0"))
                rem = req_o.cantidad - ya_cons
                if rem > Decimal("0"):
                    comprometido_of[req_o.producto_id] = comprometido_of.get(req_o.producto_id, Decimal("0")) + rem

    nombres = dict(Producto.objects.filter(pk__in=producto_ids).values_list("id_producto", "nombre_producto"))
    faltantes = calcular_mrp(
        requerimientos,
        disponible,
        recepciones_esperadas=esperado_oc,
        comprometido_otras_of=comprometido_of,
    )
    return [
        {
            "producto_id": f.producto_id,
            "producto": nombres.get(uuid.UUID(f.producto_id), ""),
            "requerido": f.requerido,
            "disponible": f.disponible,
            "esperado_oc": f.esperado_oc,
            "comprometido": f.comprometido,
            "a_comprar": f.a_comprar,
        }
        for f in faltantes
    ]


@transaction.atomic
def consumir_materiales_orden(
    orden: Any,
    *,
    almacen: Any,
    usuario: Any,
    fecha_hora: Any = None,
    incluir_opcionales: bool = False,
    consumo_adicional: bool = False,
) -> dict[str, Any]:
    """Explota la BOM de la orden y descuenta los materiales del inventario al costo real
    FIFO/Promedio (`CONSUMO_PRODUCCION`), creando `ConsumoMaterial` y contabilizando `MP -> WIP`."""
    from apps.inventario.models import Producto
    from apps.inventario.services import registrar_movimiento

    from .models import ConsumoMaterial, OrdenProduccion

    orden_locked = OrdenProduccion.objects.select_for_update(of=("self",)).get(pk=orden.pk)
    if orden.lista_materiales is None:
        raise ManufacturaError("La orden no tiene lista de materiales asociada.")
    if orden_locked.estado in ("finalizada", "cancelada"):
        raise ManufacturaError(f"La orden está {orden_locked.estado}; no admite consumo de materiales.")
    if not consumo_adicional and ConsumoMaterial.objects.filter(orden_produccion=orden_locked).exists():
        raise ManufacturaError(
            "Los materiales BOM de esta orden de producción ya fueron consumidos; "
            "indique consumo_adicional=True para registrar un consumo extraordinario."
        )

    fecha = fecha_hora or timezone.now()
    requerimientos = explotar_lista_materiales(
        orden.lista_materiales, orden.cantidad, incluir_opcionales=incluir_opcionales
    )
    consumos: list[Any] = []
    costo_materiales = Decimal("0")
    for req in requerimientos:
        producto = Producto.objects.get(pk=req.producto_id)
        mov = registrar_movimiento(
            empresa=orden.empresa,
            fecha_hora_movimiento=fecha,
            tipo_movimiento="CONSUMO_PRODUCCION",
            producto=producto,
            cantidad=req.cantidad,
            almacen_origen=almacen,
            costo_unitario=None,
            documento_origen_id=orden.pk,
            nombre_modelo_origen="manufactura.OrdenProduccion",
            usuario=usuario,
            observaciones=f"Consumo de producción OP {orden.pk}",
        )
        cu_real = (
            _d(mov.costo_unitario_movimiento)
            if mov.costo_unitario_movimiento is not None
            else _d(producto.costo_promedio)
        )
        consumos.append(
            ConsumoMaterial.objects.create(
                orden_produccion=orden,
                producto=producto,
                cantidad=req.cantidad,
                costo_unitario=cu_real,
            )
        )
        costo_materiales += cu_real * req.cantidad

    costo_materiales_q = costo_materiales.quantize(Decimal("0.0001"))
    orden.estado = "en_proceso"
    orden.save(update_fields=["estado"])

    _contabilizar_wip(orden.empresa, "CONSUMO_WIP", orden, monto=costo_materiales_q, usuario=usuario)
    return {"consumos": consumos, "costo_materiales": costo_materiales_q}


@transaction.atomic
def registrar_produccion_terminada(
    orden: Any,
    *,
    cantidad: Any,
    almacen: Any,
    usuario: Any,
    fecha_hora: Any = None,
    mano_obra: Any = None,
    costos_indirectos: Any = None,
) -> dict[str, Any]:
    """Ingresa el producto terminado al inventario al costo real acumulado, actualiza WIP -> PT,
    persiste CostoProduccion y genera AnalisisVariacionCosto al finalizar."""
    from apps.inventario.services import registrar_movimiento

    from .models import ProduccionTerminada

    cant = _d(cantidad)
    if cant <= 0:
        raise ManufacturaError("La cantidad producida debe ser positiva.")
    if orden.estado in ("finalizada", "cancelada"):
        raise ManufacturaError(f"La orden está {orden.estado}; no admite más producción.")
    pendientes = orden.etapas.filter(estado="pendiente").count()
    if pendientes:
        raise ManufacturaError(f"La orden tiene {pendientes} etapa(s) pendiente(s); complétalas antes de cerrar.")
    fecha = fecha_hora or timezone.now()

    cant_orden = _d(orden.cantidad)
    producido_prev = sum(
        (_d(p.cantidad) for p in ProduccionTerminada.objects.filter(orden_produccion=orden)),
        Decimal("0"),
    )
    es_parcial = cant_orden > Decimal("0") and (cant < cant_orden or producido_prev > Decimal("0"))
    if not es_parcial:
        costo = costeo_real_orden(
            orden,
            mano_obra=mano_obra,
            costos_indirectos=costos_indirectos,
            cantidad_producida=cant,
        )
    else:
        factor_entrega = min(Decimal("1"), cant / cant_orden)
        base_orden = costeo_real_orden(
            orden,
            mano_obra=Decimal("0"),
            costos_indirectos=Decimal("0"),
            cantidad_producida=cant_orden,
        )
        mat_entrega = (_d(base_orden["costo_materiales"]) * factor_entrega).quantize(Decimal("0.0001"))
        mo_entrega = (
            _d(mano_obra).quantize(Decimal("0.0001"))
            if mano_obra is not None
            else (costo_mano_obra_orden(orden) * factor_entrega).quantize(Decimal("0.0001"))
        )
        oh_entrega = (
            _d(costos_indirectos).quantize(Decimal("0.0001"))
            if costos_indirectos is not None
            else _overhead_empresa(orden.empresa, mat_entrega + mo_entrega).quantize(Decimal("0.0001"))
        )
        total_entrega = (mat_entrega + mo_entrega + oh_entrega).quantize(Decimal("0.0001"))
        cu_entrega = (total_entrega / cant).quantize(Decimal("0.0001"))
        costo = {
            "costo_materiales": mat_entrega,
            "mano_obra": mo_entrega,
            "costos_indirectos": oh_entrega,
            "costo_total": total_entrega,
            "cantidad_producida": cant,
            "costo_unitario": cu_entrega,
        }

    registrar_movimiento(
        empresa=orden.empresa,
        fecha_hora_movimiento=fecha,
        tipo_movimiento="ENTRADA",
        producto=orden.producto,
        cantidad=cant,
        almacen_destino=almacen,
        costo_unitario=costo["costo_unitario"],
        documento_origen_id=orden.pk,
        nombre_modelo_origen="manufactura.OrdenProduccion",
        usuario=usuario,
        observaciones=f"Producción terminada OP {orden.pk}",
    )
    terminada = ProduccionTerminada.objects.create(orden_produccion=orden, cantidad=cant)

    # Contabilidad WIP: MOD directa (si no hubo etapas), CIF aplicado y WIP -> PT
    if mano_obra is not None and not orden.etapas.filter(estado="completada").exists() and costo["mano_obra"] > 0:
        _contabilizar_wip(orden.empresa, "MOD_WIP", terminada, monto=_d(costo["mano_obra"]), usuario=usuario)
    if _d(costo["costos_indirectos"]) > Decimal("0"):
        _contabilizar_wip(orden.empresa, "CIF_WIP", terminada, monto=_d(costo["costos_indirectos"]), usuario=usuario)
    if _d(costo["costo_total"]) > Decimal("0"):
        _contabilizar_wip(
            orden.empresa, "PRODUCCION_TERMINADA_WIP", terminada, monto=_d(costo["costo_total"]), usuario=usuario
        )

    producido = sum(
        (_d(p.cantidad) for p in ProduccionTerminada.objects.filter(orden_produccion=orden)),
        Decimal("0"),
    )
    orden.estado = "finalizada" if producido >= _d(orden.cantidad) else "parcial"
    orden.save(update_fields=["estado"])

    costos_persistidos: list[Any] = []
    variaciones: list[Any] = []
    if orden.estado == "finalizada":
        from apps.costos.services import generar_analisis_variacion_orden, persistir_costos_orden

        costos_persistidos = persistir_costos_orden(orden, fecha_hora=fecha)
        variaciones = generar_analisis_variacion_orden(orden, fecha_hora=fecha, usuario=usuario)
    return {
        "produccion": terminada,
        "costo": costo,
        "costos_persistidos": costos_persistidos,
        "variaciones": variaciones,
    }
