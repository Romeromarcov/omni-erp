"""Servicios de dominio desacoplados para Flota Patrimonial (Plan 10 · PR-10.11)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.core.exceptions import DomainError

from .models import (
    CargaCombustible,
    DetalleRepuestoMantenimiento,
    DocumentoVehiculo,
    HistorialAsignacionConductor,
    LecturaOdometro,
    MantenimientoVehiculo,
    UnidadFlota,
)

_CERO = Decimal("0.00")
_CERO_4 = Decimal("0.0000")
_CIEN = Decimal("100.00")


class FlotaError(DomainError):
    """Error controlado de negocio en el módulo de Flota Patrimonial."""


def _dec(valor: Any, default: Decimal = _CERO) -> Decimal:
    if valor is None or valor == "":
        return default
    return Decimal(str(valor))


def _resolver_moneda_gasto(empresa, moneda=None):
    from apps.finanzas.models import Moneda, MonedaEmpresaActiva

    if moneda is not None:
        return moneda
    usd = Moneda.objects.filter(codigo_iso="USD").first()
    if usd is not None:
        return usd
    activa = MonedaEmpresaActiva.objects.filter(empresa=empresa, activa=True).select_related("moneda").first()
    if activa is not None:
        return activa.moneda
    fallback = Moneda.objects.order_by("codigo_iso").first()
    if fallback is None:
        raise FlotaError("No hay monedas configuradas para generar el gasto contable.")
    return fallback


def _crear_gasto_flota(
    empresa,
    *,
    fecha_gasto: date,
    descripcion: str,
    monto_usd: Decimal,
    moneda=None,
    tasa_cambio: Decimal = Decimal("1.000000"),
    monto_moneda_original: Decimal | None = None,
    categoria_gasto=None,
    nombre_categoria_default: str,
    proveedor=None,
    centro_costo=None,
    numero_factura: str = "",
    ambito: str = "FISCAL",
    usuario=None,
    aprobar_auto: bool = False,
):
    from apps.gastos.models import CategoriaGasto, Gasto
    from apps.gastos.services import GastoError, aprobar_gasto

    if monto_usd <= 0:
        raise FlotaError("El monto del gasto asociado a flota debe ser mayor a cero.")

    if categoria_gasto is not None:
        if categoria_gasto.id_empresa_id != empresa.pk:
            raise FlotaError("La categoría de gasto no pertenece a la empresa.")
        cat = categoria_gasto
    else:
        cat, _ = CategoriaGasto.objects.get_or_create(
            id_empresa=empresa,
            nombre_categoria=nombre_categoria_default,
            defaults={"activo": True, "requiere_factura": False},
        )

    if proveedor is not None and proveedor.id_empresa_id != empresa.pk:
        raise FlotaError("El proveedor no pertenece a la empresa.")
    if centro_costo is not None and centro_costo.id_empresa_id != empresa.pk:
        raise FlotaError("El centro de costo no pertenece a la empresa.")

    moneda_obj = _resolver_moneda_gasto(empresa, moneda)
    tasa = tasa_cambio if tasa_cambio > 0 else Decimal("1.000000")
    if monto_moneda_original is not None and monto_moneda_original > 0:
        monto_gasto = monto_moneda_original.quantize(Decimal("0.01"))
    elif moneda_obj.codigo_iso == "USD":
        monto_gasto = monto_usd.quantize(Decimal("0.01"))
        tasa = Decimal("1.000000")
    else:
        monto_gasto = (monto_usd * tasa).quantize(Decimal("0.01"))

    num_doc = (numero_factura or "").strip()
    gasto = Gasto.objects.create(
        id_empresa=empresa,
        fecha_gasto=fecha_gasto,
        descripcion=descripcion[:500],
        monto=monto_gasto,
        monto_iva=_CERO,
        id_moneda=moneda_obj,
        tasa_cambio=tasa,
        id_categoria_gasto=cat,
        id_proveedor=proveedor,
        id_centro_costo=centro_costo,
        tiene_factura=bool(num_doc),
        numero_factura=num_doc or None,
        ambito=ambito if ambito in ("FISCAL", "GERENCIAL") else "FISCAL",
        id_usuario_registro=usuario,
    )
    if aprobar_auto:
        try:
            aprobar_gasto(gasto, usuario=usuario)
        except GastoError as exc:
            raise FlotaError(f"No se pudo aprobar/contabilizar el gasto de flota: {exc}") from exc
    return gasto


@transaction.atomic
def registrar_lectura_odometro(
    unidad: UnidadFlota,
    *,
    odometro_km: Decimal,
    fecha_lectura: datetime | None = None,
    origen: str = "MANUAL",
    observaciones: str = "",
    usuario=None,
) -> LecturaOdometro:
    """Registra una lectura monótona de odómetro y actualiza la unidad."""
    unidad_locked = UnidadFlota.objects.select_for_update().get(pk=unidad.pk)
    odo = _dec(odometro_km).quantize(Decimal("0.01"))
    if odo < 0:
        raise FlotaError("El odómetro no puede ser negativo.")
    if odo < unidad_locked.odometro_actual_km:
        raise FlotaError(
            f"El odómetro ({odo} km) no puede ser menor al actual de la unidad ({unidad_locked.odometro_actual_km} km)."
        )

    fecha_dt = fecha_lectura or timezone.now()
    lectura = LecturaOdometro.objects.create(
        id_empresa=unidad_locked.id_empresa,
        id_unidad=unidad_locked,
        fecha_lectura=fecha_dt,
        odometro_km=odo,
        origen=origen,
        observaciones=observaciones or "",
        registrado_por=usuario,
    )
    if odo > unidad_locked.odometro_actual_km:
        unidad_locked.odometro_actual_km = odo
        unidad_locked.save(update_fields=["odometro_actual_km", "fecha_actualizacion"])
    return lectura


@transaction.atomic
def registrar_carga_combustible(
    unidad: UnidadFlota,
    *,
    fecha_carga: date,
    litros: Decimal,
    odometro_km: Decimal,
    precio_unitario_usd: Decimal | None = None,
    monto_total_usd: Decimal | None = None,
    tipo_combustible: str | None = None,
    id_moneda=None,
    monto_moneda_original: Decimal | None = None,
    tasa_cambio: Decimal = Decimal("1.000000"),
    tanque_lleno: bool = True,
    estacion_servicio: str = "",
    numero_comprobante: str = "",
    ambito: str = "FISCAL",
    observaciones: str = "",
    generar_gasto: bool = False,
    aprobar_gasto_auto: bool = False,
    id_categoria_gasto=None,
    id_proveedor=None,
    usuario=None,
) -> CargaCombustible:
    """Registra carga de combustible, calcula km/L, evalúa anomalías y genera gasto opcional."""
    unidad_locked = UnidadFlota.objects.select_for_update().get(pk=unidad.pk)
    litros_d = _dec(litros).quantize(Decimal("0.01"))
    if litros_d <= 0:
        raise FlotaError("Los litros cargados deben ser mayores a cero.")

    odo = _dec(odometro_km).quantize(Decimal("0.01"))
    if odo < unidad_locked.odometro_actual_km:
        raise FlotaError(
            f"El odómetro de carga ({odo} km) es menor al actual de la unidad ({unidad_locked.odometro_actual_km} km)."
        )

    pu = _dec(precio_unitario_usd, _CERO_4).quantize(Decimal("0.0001"))
    total_usd = _dec(monto_total_usd, _CERO).quantize(Decimal("0.01"))
    if total_usd <= 0 and pu > 0:
        total_usd = (litros_d * pu).quantize(Decimal("0.01"))
    elif pu <= 0 and total_usd > 0:
        pu = (total_usd / litros_d).quantize(Decimal("0.0001"))

    if pu < 0 or total_usd < 0:
        raise FlotaError("Los montos de combustible no pueden ser negativos.")

    tasa = _dec(tasa_cambio, Decimal("1.000000"))
    if tasa <= 0:
        raise FlotaError("La tasa de cambio debe ser mayor a cero.")

    odo_prev = unidad_locked.odometro_actual_km
    tiene_historial = (
        odo_prev > 0 or unidad_locked.lecturas_odometro.exists() or unidad_locked.cargas_combustible.exists()
    )
    km_rec = (odo - odo_prev).quantize(Decimal("0.01")) if tiene_historial else None

    rendimiento = None
    if km_rec is not None and km_rec > 0 and tanque_lleno:
        rendimiento = (km_rec / litros_d).quantize(Decimal("0.0001"))

    motivos: list[str] = []
    if unidad_locked.capacidad_tanque_litros > 0 and litros_d > unidad_locked.capacidad_tanque_litros * Decimal(
        "1.05"
    ):
        motivos.append(f"Carga ({litros_d}L) supera capacidad del tanque ({unidad_locked.capacidad_tanque_litros}L)")
    if rendimiento is not None and unidad_locked.rendimiento_esperado_kml > 0:
        umbral = (
            unidad_locked.rendimiento_esperado_kml * (_CIEN - unidad_locked.tolerancia_rendimiento_pct) / _CIEN
        ).quantize(Decimal("0.0001"))
        if rendimiento < umbral:
            motivos.append(f"Rendimiento bajo ({rendimiento} km/L < mínimo esperado {umbral} km/L)")

    gasto = None
    if generar_gasto:
        desc = f"Combustible Flota {unidad_locked.codigo} ({unidad_locked.placa}) - {litros_d}L"
        if estacion_servicio:
            desc = f"{desc} @ {estacion_servicio}"
        gasto = _crear_gasto_flota(
            unidad_locked.id_empresa,
            fecha_gasto=fecha_carga,
            descripcion=desc,
            monto_usd=total_usd,
            moneda=id_moneda,
            tasa_cambio=tasa,
            monto_moneda_original=_dec(monto_moneda_original) if monto_moneda_original is not None else None,
            categoria_gasto=id_categoria_gasto,
            nombre_categoria_default="Combustible Flota",
            proveedor=id_proveedor,
            centro_costo=unidad_locked.id_centro_costo,
            numero_factura=numero_comprobante,
            ambito=ambito,
            usuario=usuario,
            aprobar_auto=aprobar_gasto_auto,
        )

    carga = CargaCombustible.objects.create(
        id_empresa=unidad_locked.id_empresa,
        id_unidad=unidad_locked,
        fecha_carga=fecha_carga,
        tipo_combustible=tipo_combustible or unidad_locked.tipo_combustible,
        litros=litros_d,
        precio_unitario_usd=pu,
        monto_total_usd=total_usd,
        id_moneda=id_moneda,
        monto_moneda_original=_dec(monto_moneda_original) if monto_moneda_original is not None else None,
        tasa_cambio=tasa,
        odometro_km=odo,
        odometro_anterior_km=odo_prev if tiene_historial else None,
        km_recorridos=km_rec,
        rendimiento_kml=rendimiento,
        tanque_lleno=tanque_lleno,
        alerta_consumo=bool(motivos),
        motivo_alerta="; ".join(motivos)[:255],
        estacion_servicio=estacion_servicio or "",
        numero_comprobante=numero_comprobante or "",
        ambito=ambito if ambito in ("FISCAL", "GERENCIAL") else "FISCAL",
        id_gasto=gasto,
        observaciones=observaciones or "",
    )

    if odo > unidad_locked.odometro_actual_km or not tiene_historial:
        fecha_dt = (
            timezone.make_aware(datetime.combine(fecha_carga, timezone.now().time()))
            if timezone.is_naive(datetime.combine(fecha_carga, timezone.now().time()))
            else datetime.combine(fecha_carga, timezone.now().time())
        )
        LecturaOdometro.objects.create(
            id_empresa=unidad_locked.id_empresa,
            id_unidad=unidad_locked,
            fecha_lectura=fecha_dt,
            odometro_km=odo,
            origen="COMBUSTIBLE",
            observaciones=f"Carga combustible {litros_d}L",
            registrado_por=usuario,
        )
        unidad_locked.odometro_actual_km = odo
        unidad_locked.save(update_fields=["odometro_actual_km", "fecha_actualizacion"])

    return carga


def _sincronizar_estado_vehiculo_tms(unidad: UnidadFlota, nuevo_estado_tms: str) -> None:
    if not unidad.id_vehiculo_tms_id:
        return
    veh = unidad.id_vehiculo_tms
    if veh.id_empresa_id != unidad.id_empresa_id:
        return
    if nuevo_estado_tms == "MANTENIMIENTO":
        if veh.estado not in ("EN_RUTA", "INACTIVO"):
            veh.estado = "MANTENIMIENTO"
            veh.save(update_fields=["estado", "fecha_actualizacion"])
    elif nuevo_estado_tms == "DISPONIBLE":
        otros_en_taller = MantenimientoVehiculo.objects.filter(
            id_empresa=unidad.id_empresa,
            id_unidad__id_vehiculo_tms=veh,
            estado="EN_TALLER",
            activo=True,
        ).exists()
        if not otros_en_taller and veh.estado == "MANTENIMIENTO":
            veh.estado = "DISPONIBLE"
            veh.save(update_fields=["estado", "fecha_actualizacion"])


@transaction.atomic
def iniciar_mantenimiento(
    mantenimiento: MantenimientoVehiculo,
    *,
    fecha_inicio: date | None = None,
) -> MantenimientoVehiculo:
    """Inicia mantenimiento y marca unidad patrimonial (y vehículo TMS si aplica) en mantenimiento."""
    mant = MantenimientoVehiculo.objects.select_for_update().select_related("id_unidad").get(pk=mantenimiento.pk)
    if mant.estado != "PROGRAMADO":
        raise FlotaError(f"Solo se puede iniciar un mantenimiento PROGRAMADO (actual: {mant.estado}).")

    unidad = UnidadFlota.objects.select_for_update().get(pk=mant.id_unidad_id)
    mant.estado = "EN_TALLER"
    mant.fecha_inicio = fecha_inicio or timezone.localdate()
    mant.save(update_fields=["estado", "fecha_inicio", "fecha_actualizacion"])

    if unidad.estado == "ACTIVA":
        unidad.estado = "EN_MANTENIMIENTO"
        unidad.save(update_fields=["estado", "fecha_actualizacion"])
    _sincronizar_estado_vehiculo_tms(unidad, "MANTENIMIENTO")
    return mant


def _consumir_repuestos_locked(
    mant: MantenimientoVehiculo,
    *,
    repuestos: list[dict[str, Any]],
    usuario=None,
) -> list[DetalleRepuestoMantenimiento]:
    from apps.almacenes.models import Almacen
    from apps.inventario.models import Producto
    from apps.inventario.services import MovimientoInvalidoError, StockInsuficienteError, registrar_movimiento

    if not repuestos:
        raise FlotaError("Debe especificar al menos un repuesto a consumir.")

    creados: list[DetalleRepuestoMantenimiento] = []
    ahora = timezone.now()
    for item in repuestos:
        prod_id = item.get("id_producto")
        alm_id = item.get("id_almacen")
        cant = _dec(item.get("cantidad"), _CERO_4).quantize(_CERO_4)
        if not prod_id or not alm_id:
            raise FlotaError("Cada repuesto requiere 'id_producto' e 'id_almacen'.")
        if cant <= _CERO_4:
            raise FlotaError("La cantidad de repuesto debe ser mayor a cero.")

        producto = Producto.objects.filter(pk=prod_id, id_empresa=mant.id_empresa).first()
        if producto is None:
            raise FlotaError("El repuesto no existe o no pertenece a la empresa.")
        almacen = Almacen.objects.filter(pk=alm_id, id_empresa=mant.id_empresa).first()
        if almacen is None:
            raise FlotaError("El almacén no existe o no pertenece a la empresa.")

        try:
            mov = registrar_movimiento(
                empresa=mant.id_empresa,
                fecha_hora_movimiento=ahora,
                tipo_movimiento="SALIDA",
                producto=producto,
                cantidad=cant,
                almacen_origen=almacen,
                costo_unitario=None,
                documento_origen_id=mant.pk,
                nombre_modelo_origen="flota.MantenimientoVehiculo",
                usuario=usuario,
                observaciones=item.get("observaciones") or f"Consumo repuesto mantenimiento: {mant.titulo}",
            )
        except (ValueError, StockInsuficienteError, MovimientoInvalidoError) as exc:
            raise FlotaError(f"Error al consumir repuesto '{producto.nombre_producto}': {exc}") from exc

        cu = (
            _dec(mov.costo_unitario_movimiento, _CERO_4)
            if mov.costo_unitario_movimiento is not None
            else _dec(producto.costo_promedio, _CERO_4)
        ).quantize(_CERO_4)
        tot = (cu * cant).quantize(_CERO_4)
        creados.append(
            DetalleRepuestoMantenimiento.objects.create(
                id_empresa=mant.id_empresa,
                id_mantenimiento=mant,
                id_producto=producto,
                id_almacen=almacen,
                cantidad=cant,
                costo_unitario_usd=cu,
                costo_total_usd=tot,
                id_movimiento_inventario=mov,
                observaciones=(item.get("observaciones") or "").strip(),
            )
        )

    total_repuestos = sum(
        (
            _dec(r.costo_total_usd)
            for r in DetalleRepuestoMantenimiento.objects.filter(id_mantenimiento=mant, activo=True)
        ),
        _CERO,
    ).quantize(Decimal("0.01"))
    mant.costo_repuestos_usd = total_repuestos
    mant.costo_total_usd = (_dec(mant.costo_mano_obra_usd) + total_repuestos).quantize(Decimal("0.01"))
    mant.save(update_fields=["costo_repuestos_usd", "costo_total_usd", "fecha_actualizacion"])
    return creados


@transaction.atomic
def consumir_repuestos_mantenimiento(
    mantenimiento: MantenimientoVehiculo,
    *,
    repuestos: list[dict[str, Any]],
    usuario=None,
) -> list[DetalleRepuestoMantenimiento]:
    """Descuenta repuestos del inventario real (SALIDA_INTERNA) y suma su costo al mantenimiento."""
    mant = MantenimientoVehiculo.objects.select_for_update().get(pk=mantenimiento.pk)
    if mant.estado not in ("PROGRAMADO", "EN_TALLER"):
        raise FlotaError(f"No se pueden consumir repuestos en estado {mant.estado}.")
    return _consumir_repuestos_locked(mant, repuestos=repuestos, usuario=usuario)


@transaction.atomic
def completar_mantenimiento(
    mantenimiento: MantenimientoVehiculo,
    *,
    fecha_completado: date | None = None,
    odometro_km: Decimal | None = None,
    costo_mano_obra_usd: Decimal | None = None,
    costo_repuestos_usd: Decimal | None = None,
    proximo_servicio_km: Decimal | None = None,
    taller_externo: str | None = None,
    numero_factura: str | None = None,
    id_proveedor=None,
    generar_gasto: bool = False,
    aprobar_gasto_auto: bool = False,
    id_categoria_gasto=None,
    id_moneda=None,
    tasa_cambio: Decimal = Decimal("1.000000"),
    repuestos: list[dict[str, Any]] | None = None,
    usuario=None,
) -> MantenimientoVehiculo:
    """Completa mantenimiento, consume repuestos opcionales de inventario, actualiza TCO/odómetro y genera gasto."""
    mant = MantenimientoVehiculo.objects.select_for_update().select_related("id_unidad").get(pk=mantenimiento.pk)
    if mant.estado not in ("PROGRAMADO", "EN_TALLER"):
        raise FlotaError(f"No se puede completar un mantenimiento en estado {mant.estado}.")

    unidad = UnidadFlota.objects.select_for_update().get(pk=mant.id_unidad_id)
    fecha_fin = fecha_completado or timezone.localdate()

    if repuestos:
        _consumir_repuestos_locked(mant, repuestos=repuestos, usuario=usuario)

    mo = _dec(costo_mano_obra_usd, mant.costo_mano_obra_usd).quantize(Decimal("0.01"))
    if repuestos or costo_repuestos_usd is None:
        rep = _dec(mant.costo_repuestos_usd).quantize(Decimal("0.01"))
    else:
        rep = _dec(costo_repuestos_usd).quantize(Decimal("0.01"))
    if mo < 0 or rep < 0:
        raise FlotaError("Los costos de mano de obra y repuestos no pueden ser negativos.")
    total = (mo + rep).quantize(Decimal("0.01"))

    if odometro_km is not None:
        odo = _dec(odometro_km).quantize(Decimal("0.01"))
        if odo < unidad.odometro_actual_km:
            raise FlotaError(
                f"El odómetro de servicio ({odo} km) es menor al actual de la unidad ({unidad.odometro_actual_km} km)."
            )
        mant.odometro_km = odo
        if odo > unidad.odometro_actual_km:
            unidad.odometro_actual_km = odo
        LecturaOdometro.objects.create(
            id_empresa=unidad.id_empresa,
            id_unidad=unidad,
            fecha_lectura=timezone.now(),
            odometro_km=odo,
            origen="MANTENIMIENTO",
            observaciones=f"Servicio: {mant.titulo}",
            registrado_por=usuario,
        )

    prox = _dec(proximo_servicio_km) if proximo_servicio_km is not None else mant.proximo_servicio_km
    if prox is None and unidad.intervalo_mantenimiento_km:
        prox = (unidad.odometro_actual_km + Decimal(unidad.intervalo_mantenimiento_km)).quantize(Decimal("0.01"))

    if taller_externo is not None:
        mant.taller_externo = taller_externo
    if numero_factura is not None:
        mant.numero_factura = numero_factura
    if id_proveedor is not None:
        if id_proveedor.id_empresa_id != mant.id_empresa_id:
            raise FlotaError("El proveedor no pertenece a la empresa.")
        mant.id_proveedor = id_proveedor

    mant.estado = "COMPLETADO"
    mant.fecha_inicio = mant.fecha_inicio or fecha_fin
    mant.fecha_completado = fecha_fin
    mant.costo_mano_obra_usd = mo
    mant.costo_repuestos_usd = rep
    mant.costo_total_usd = total
    mant.proximo_servicio_km = prox

    if generar_gasto and total > 0:
        mant.id_gasto = _crear_gasto_flota(
            unidad.id_empresa,
            fecha_gasto=fecha_fin,
            descripcion=f"Mantenimiento Flota {unidad.codigo} ({unidad.placa}): {mant.titulo}",
            monto_usd=total,
            moneda=id_moneda,
            tasa_cambio=_dec(tasa_cambio, Decimal("1.000000")),
            categoria_gasto=id_categoria_gasto,
            nombre_categoria_default="Mantenimiento Flota",
            proveedor=mant.id_proveedor,
            centro_costo=unidad.id_centro_costo,
            numero_factura=mant.numero_factura,
            ambito=mant.ambito,
            usuario=usuario,
            aprobar_auto=aprobar_gasto_auto,
        )

    mant.save()

    unidad.proximo_mantenimiento_km = prox
    otros_en_taller = (
        MantenimientoVehiculo.objects.filter(id_unidad=unidad, estado="EN_TALLER", activo=True)
        .exclude(pk=mant.pk)
        .exists()
    )
    if unidad.estado == "EN_MANTENIMIENTO" and not otros_en_taller:
        unidad.estado = "ACTIVA"
    unidad.save(update_fields=["odometro_actual_km", "proximo_mantenimiento_km", "estado", "fecha_actualizacion"])
    _sincronizar_estado_vehiculo_tms(unidad, "DISPONIBLE")
    return mant


@transaction.atomic
def cancelar_mantenimiento(mantenimiento: MantenimientoVehiculo) -> MantenimientoVehiculo:
    """Cancela un mantenimiento programado o en taller y libera la unidad si corresponde."""
    mant = MantenimientoVehiculo.objects.select_for_update().select_related("id_unidad").get(pk=mantenimiento.pk)
    if mant.estado in ("COMPLETADO", "CANCELADO"):
        raise FlotaError(f"El mantenimiento ya está en estado {mant.estado}.")
    unidad = UnidadFlota.objects.select_for_update().get(pk=mant.id_unidad_id)
    mant.estado = "CANCELADO"
    mant.save(update_fields=["estado", "fecha_actualizacion"])

    otros_en_taller = (
        MantenimientoVehiculo.objects.filter(id_unidad=unidad, estado="EN_TALLER", activo=True)
        .exclude(pk=mant.pk)
        .exists()
    )
    if unidad.estado == "EN_MANTENIMIENTO" and not otros_en_taller:
        unidad.estado = "ACTIVA"
        unidad.save(update_fields=["estado", "fecha_actualizacion"])
    _sincronizar_estado_vehiculo_tms(unidad, "DISPONIBLE")
    return mant


@transaction.atomic
def asignar_conductor(
    unidad: UnidadFlota,
    *,
    conductor_nombre: str = "",
    conductor_cedula: str = "",
    id_empleado=None,
    id_conductor_tms=None,
    fecha_inicio: datetime | None = None,
    odometro_inicio_km: Decimal | None = None,
    observaciones: str = "",
) -> HistorialAsignacionConductor:
    """Asigna un conductor a la unidad, cerrando la asignación vigente anterior."""
    unidad_locked = UnidadFlota.objects.select_for_update().get(pk=unidad.pk)
    empresa = unidad_locked.id_empresa

    if id_empleado is not None and id_empleado.empresa_id != empresa.pk:
        raise FlotaError("El empleado no pertenece a la empresa.")
    if id_conductor_tms is not None and id_conductor_tms.id_empresa_id != empresa.pk:
        raise FlotaError("El conductor TMS no pertenece a la empresa.")

    nombre = (conductor_nombre or "").strip()
    cedula = (conductor_cedula or "").strip()
    if id_conductor_tms is not None:
        nombre = nombre or id_conductor_tms.nombre_completo
        cedula = cedula or id_conductor_tms.cedula
        if id_empleado is None and id_conductor_tms.id_empleado_id:
            id_empleado = id_conductor_tms.id_empleado
    if id_empleado is not None:
        nombre = nombre or f"{id_empleado.nombre} {id_empleado.apellido}".strip()
        cedula = cedula or id_empleado.cedula

    if not nombre:
        raise FlotaError("Debe indicar nombre del conductor, empleado o conductor TMS.")

    ahora = fecha_inicio or timezone.now()
    odo_ref = _dec(odometro_inicio_km, unidad_locked.odometro_actual_km).quantize(Decimal("0.01"))
    if odo_ref < 0:
        raise FlotaError("El odómetro de asignación no puede ser negativo.")

    HistorialAsignacionConductor.objects.filter(id_unidad=unidad_locked, vigente=True).update(
        vigente=False,
        fecha_fin=ahora,
        odometro_fin_km=unidad_locked.odometro_actual_km,
    )

    asig = HistorialAsignacionConductor.objects.create(
        id_empresa=empresa,
        id_unidad=unidad_locked,
        id_empleado=id_empleado,
        id_conductor_tms=id_conductor_tms,
        conductor_nombre=nombre,
        conductor_cedula=cedula,
        fecha_inicio=ahora,
        odometro_inicio_km=odo_ref,
        vigente=True,
        observaciones=observaciones or "",
    )

    unidad_locked.id_empleado_asignado = id_empleado
    unidad_locked.conductor_asignado_nombre = nombre
    unidad_locked.save(update_fields=["id_empleado_asignado", "conductor_asignado_nombre", "fecha_actualizacion"])

    if id_conductor_tms is not None and unidad_locked.id_vehiculo_tms_id:
        id_conductor_tms.id_vehiculo_asignado_id = unidad_locked.id_vehiculo_tms_id
        id_conductor_tms.save(update_fields=["id_vehiculo_asignado", "fecha_actualizacion"])

    return asig


@transaction.atomic
def evaluar_vencimientos_documentos(empresa, *, fecha_referencia: date | None = None) -> dict[str, Any]:
    """Recalcula el estado (VIGENTE / POR_VENCER / VENCIDO) de documentos activos de la empresa."""
    hoy = fecha_referencia or timezone.localdate()
    ahora = timezone.now()
    docs = (
        DocumentoVehiculo.objects.select_for_update()
        .filter(id_empresa=empresa, activo=True)
        .exclude(estado="RENOVADO")
    )

    evaluados = 0
    vencidos = 0
    por_vencer = 0
    alertas = 0
    for doc in docs:
        evaluados += 1
        dias_restantes = (doc.fecha_vencimiento - hoy).days
        if dias_restantes < 0:
            nuevo_estado = "VENCIDO"
            vencidos += 1
        elif dias_restantes <= int(doc.dias_alerta_previa):
            nuevo_estado = "POR_VENCER"
            por_vencer += 1
        else:
            nuevo_estado = "VIGENTE"

        campos = []
        if doc.estado != nuevo_estado:
            doc.estado = nuevo_estado
            campos.append("estado")
        if nuevo_estado in ("VENCIDO", "POR_VENCER"):
            doc.ultima_alerta_en = ahora
            campos.append("ultima_alerta_en")
            alertas += 1
        if campos:
            campos.append("fecha_actualizacion")
            doc.save(update_fields=campos)

    return {
        "empresa_id": str(empresa.pk),
        "fecha_referencia": hoy.isoformat(),
        "evaluados": evaluados,
        "vencidos": vencidos,
        "por_vencer": por_vencer,
        "alertas": alertas,
    }


def _filtrar_rango(qs, campo: str, fecha_desde: date | None, fecha_hasta: date | None):
    if fecha_desde is not None:
        qs = qs.filter(**{f"{campo}__gte": fecha_desde})
    if fecha_hasta is not None:
        qs = qs.filter(**{f"{campo}__lte": fecha_hasta})
    return qs


def calcular_tco_unidad(
    unidad: UnidadFlota,
    *,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
) -> dict[str, Any]:
    """Calcula el Costo Total de Propiedad (TCO) e indicadores de desempeño de una unidad."""
    cargas_qs = _filtrar_rango(
        unidad.cargas_combustible.filter(activo=True),
        "fecha_carga",
        fecha_desde,
        fecha_hasta,
    )
    mants_qs = _filtrar_rango(
        unidad.mantenimientos.filter(activo=True, estado="COMPLETADO"),
        "fecha_completado",
        fecha_desde,
        fecha_hasta,
    )
    docs_qs = unidad.documentos.filter(activo=True)

    costo_combustible = _CERO
    total_litros = _CERO
    km_cargas = _CERO
    alertas_combustible = 0
    for c in cargas_qs:
        costo_combustible += c.monto_total_usd
        total_litros += c.litros
        if c.km_recorridos is not None and c.km_recorridos > 0:
            km_cargas += c.km_recorridos
        if c.alerta_consumo:
            alertas_combustible += 1

    costo_mantenimiento = _CERO
    cantidad_mantenimientos = 0
    for m in mants_qs:
        costo_mantenimiento += m.costo_total_usd
        cantidad_mantenimientos += 1

    costo_documentos = _CERO
    docs_vencidos = 0
    docs_por_vencer = 0
    for d in docs_qs:
        costo_documentos += d.costo_prima_usd
        if d.estado == "VENCIDO":
            docs_vencidos += 1
        elif d.estado == "POR_VENCER":
            docs_por_vencer += 1

    costo_operativo = (costo_combustible + costo_mantenimiento + costo_documentos).quantize(Decimal("0.01"))
    km_ref = km_cargas if km_cargas > 0 else _CERO
    costo_por_km = (costo_operativo / km_ref).quantize(Decimal("0.0001")) if km_ref > 0 else _CERO_4
    rendimiento_prom = (
        (km_cargas / total_litros).quantize(Decimal("0.0001")) if total_litros > 0 and km_cargas > 0 else _CERO_4
    )

    mant_km_vencido = bool(
        unidad.proximo_mantenimiento_km is not None and unidad.odometro_actual_km >= unidad.proximo_mantenimiento_km
    )

    return {
        "id_unidad": str(unidad.id_unidad),
        "codigo": unidad.codigo,
        "placa": unidad.placa,
        "marca_modelo": f"{unidad.marca} {unidad.modelo}".strip(),
        "estado": unidad.estado,
        "odometro_actual_km": str(unidad.odometro_actual_km),
        "costo_adquisicion_usd": str(unidad.costo_adquisicion_usd),
        "costo_combustible_usd": str(costo_combustible.quantize(Decimal("0.01"))),
        "costo_mantenimiento_usd": str(costo_mantenimiento.quantize(Decimal("0.01"))),
        "costo_documentos_usd": str(costo_documentos.quantize(Decimal("0.01"))),
        "costo_total_operativo_usd": str(costo_operativo),
        "total_litros": str(total_litros.quantize(Decimal("0.01"))),
        "km_recorridos": str(km_ref.quantize(Decimal("0.01"))),
        "costo_por_km_usd": str(costo_por_km),
        "rendimiento_promedio_kml": str(rendimiento_prom),
        "cantidad_mantenimientos": cantidad_mantenimientos,
        "alertas": {
            "combustible": alertas_combustible,
            "documentos_vencidos": docs_vencidos,
            "documentos_por_vencer": docs_por_vencer,
            "mantenimiento_vencido_km": mant_km_vencido,
        },
    }


def resumen_tco_flota(
    empresa,
    *,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
) -> dict[str, Any]:
    """Consolida TCO y alertas de toda la flota activa de una empresa."""
    unidades = UnidadFlota.objects.filter(id_empresa=empresa, activo=True).order_by("codigo", "placa")
    items = [calcular_tco_unidad(u, fecha_desde=fecha_desde, fecha_hasta=fecha_hasta) for u in unidades]

    tot_comb = sum((Decimal(i["costo_combustible_usd"]) for i in items), _CERO)
    tot_mant = sum((Decimal(i["costo_mantenimiento_usd"]) for i in items), _CERO)
    tot_docs = sum((Decimal(i["costo_documentos_usd"]) for i in items), _CERO)
    tot_op = (tot_comb + tot_mant + tot_docs).quantize(Decimal("0.01"))
    tot_km = sum((Decimal(i["km_recorridos"]) for i in items), _CERO)
    tot_litros = sum((Decimal(i["total_litros"]) for i in items), _CERO)

    return {
        "empresa_id": str(empresa.pk),
        "total_unidades": len(items),
        "unidades_activas": sum(1 for i in items if i["estado"] == "ACTIVA"),
        "unidades_en_mantenimiento": sum(1 for i in items if i["estado"] == "EN_MANTENIMIENTO"),
        "costo_combustible_usd": str(tot_comb.quantize(Decimal("0.01"))),
        "costo_mantenimiento_usd": str(tot_mant.quantize(Decimal("0.01"))),
        "costo_documentos_usd": str(tot_docs.quantize(Decimal("0.01"))),
        "costo_total_operativo_usd": str(tot_op),
        "total_km_recorridos": str(tot_km.quantize(Decimal("0.01"))),
        "total_litros": str(tot_litros.quantize(Decimal("0.01"))),
        "alertas_totales": {
            "combustible": sum(i["alertas"]["combustible"] for i in items),
            "documentos_vencidos": sum(i["alertas"]["documentos_vencidos"] for i in items),
            "documentos_por_vencer": sum(i["alertas"]["documentos_por_vencer"] for i in items),
            "mantenimiento_vencido_km": sum(1 for i in items if i["alertas"]["mantenimiento_vencido_km"]),
        },
        "unidades": items,
    }
