"""Servicios transaccionales TMS: ejecución de ruta, GPS, ePOD, cobro, cumplimiento vial, QR/PIN, devoluciones en puerta y mapa OSRM."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import uuid
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request

from django.contrib.auth.hashers import make_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.core.net_security import SSRFValidationError, abrir_url_sin_redirects, validar_url_externa_segura
from apps.finanzas.models import Caja, CuentaBancariaEmpresa, MetodoPago, Moneda, Pago
from apps.finanzas.services import TasaCambioError, registrar_efectos_pago
from apps.finanzas.services_conciliacion_pagos import ConciliacionPagoError, aplicar_pago_a_documentos
from apps.inventario.empaque import etiqueta_resumen_totales, formatear_cajas_y_unidades

from .delivery_externo import DeliveryExternoError, obtener_proveedor_delivery
from .models import (
    CausalNovedadDespacho,
    Conductor,
    Despacho,
    DetalleDespacho,
    DevolucionPuertaRuta,
    ParadaEntrega,
    RutaDespacho,
    Vehiculo,
)
from .services import DespachoError, transicionar_despacho
from .services_vrp import _dec, _validar_coord, distancia_haversine_km

_CERO = Decimal("0")
_Q2 = Decimal("0.01")
_Q4 = Decimal("0.0001")
_PIN_RE = re.compile(r"^\d{6}$")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

DOCUMENTOS_CRITICOS_RUTA = frozenset({"LICENCIA", "CERTIFICADO_MEDICO", "RCV", "PERMISO_SADA"})
UMBRAL_DESVIACION_GPS_METROS = Decimal("500.00")
VENTANA_DEVOLUCION_PUERTA_DIAS = 180
OSRM_DEFAULT_URL = "https://router.project-osrm.org"
OSRM_MAX_BYTES = 1_048_576  # 1 MB máx.
OSRM_TIMEOUT_SECONDS = 4

_ORDEN_GRADO_LICENCIA: dict[str, int] = {
    "1RA": 1,
    "2DA": 2,
    "3RA": 3,
    "4TA": 4,
    "5TA": 5,
    "ESP": 6,
}

_GRADO_MINIMO_POR_VEHICULO: dict[str, str] = {
    "MOTO": "2DA",
    "PANEL": "3RA",
    "CAMION_350": "4TA",
    "CAMION_750": "5TA",
    "GANDOLA": "5TA",
}

CAUSALES_ESTANDAR_DESPACHO: tuple[tuple[str, str, str, bool], ...] = (
    ("CLIENTE_CERRADO", "Cliente cerrado", "ENTREGA_FALLIDA", True),
    ("RECHAZO_AVERIA", "Rechazo por avería", "ENTREGA_PARCIAL", True),
    ("DIFERENCIA_PRECIO_PEDIDO", "Diferencia de precio/pedido", "ENTREGA_FALLIDA", False),
    ("SIN_LIQUIDEZ", "Sin liquidez al recibir", "ENTREGA_FALLIDA", False),
    ("FALTANTE_EN_CARGA", "Faltante en carga", "ENTREGA_PARCIAL", False),
    ("PROXIMO_A_VENCER", "Producto próximo a vencer", "DEVOLUCION_PUERTA", True),
    ("ENVASE_AVERIADO_HISTORICO", "Envase averiado o defecto de fábrica", "DEVOLUCION_PUERTA", True),
    ("ACUERDO_COMERCIAL_DEVOLUCION", "Devolución por acuerdo comercial", "DEVOLUCION_PUERTA", False),
)


class TMSError(Exception):
    """Error de dominio en ejecución operativa de rutas TMS y ePOD."""


class CumplimientoVialError(DjangoValidationError, TMSError):
    """Error lanzado al bloquear el inicio de ruta por documentos viales críticos vencidos."""


def _numero_suelto_json(valor: Decimal | int) -> int | float:
    if isinstance(valor, int) and not isinstance(valor, bool):
        return valor
    dec = Decimal(str(valor or 0))
    if dec == dec.to_integral_value():
        return int(dec)
    return float(dec)


def _resolver_usuario_orm(usuario: Any, empresa: Any) -> Any:
    """Resuelve una instancia real de ``core.Usuarios`` cuando opera un chofer efímero por QR/PIN."""
    from apps.core.models import Usuarios

    if isinstance(usuario, Usuarios):
        return usuario
    cond = getattr(usuario, "conductor", None)
    if cond is not None and getattr(cond, "id_usuario_id", None):
        return cond.id_usuario
    return Usuarios.objects.filter(empresas=empresa, is_active=True).order_by("-is_staff", "date_joined").first()


def _parametro_booleano_empresa(empresa: Any, clave: str, default: bool = False) -> bool:
    try:
        from apps.configuracion_motor.models import ParametroSistema

        param = (
            ParametroSistema.objects.filter(codigo_parametro=clave, activo=True)
            .filter(Q(id_empresa=empresa) | Q(id_empresa__isnull=True))
            .order_by("id_empresa")
            .first()
        )
        if param is None:
            return default
        return str(param.valor_parametro or "").strip().lower() in {"1", "true", "si", "sí", "yes", "on", "estricto"}
    except Exception:
        return default


# ── Bloque 1: Empaque Cajas + Unidades y Agrupación Multi-Factura por Cliente ─


def desglosar_item_despacho(det: DetalleDespacho) -> dict[str, Any]:
    """Serializa un ``DetalleDespacho`` con su conversión logística ``Cajas + Unidades``."""
    prod = det.id_producto
    upb = max(1, int(getattr(prod, "unidades_por_caja", 1) or 1))
    empaque = formatear_cajas_y_unidades(det.cantidad_despachada, upb)
    um = getattr(det, "id_unidad_medida", None) or getattr(prod, "id_unidad_medida_base", None)
    peso_u = _dec(getattr(prod, "peso_unitario_kg", None), _CERO)
    peso_linea = (_dec(det.cantidad_despachada, _CERO) * peso_u).quantize(_Q4, rounding=ROUND_HALF_UP)
    return {
        "id_detalle_despacho": str(det.id_detalle_despacho),
        "id_producto": str(det.id_producto_id),
        "sku": str(getattr(prod, "sku", "") or ""),
        "codigo_barras": str(getattr(prod, "codigo_barras", "") or ""),
        "nombre_producto": str(getattr(prod, "nombre_producto", "") or ""),
        "unidad_medida": str(getattr(um, "abreviatura", "") or "UND"),
        "cantidad_despachada": str(det.cantidad_despachada),
        "unidades_por_caja": upb,
        "cajas": int(empaque["cajas"]),
        "unidades_sueltas": _numero_suelto_json(empaque["unidades_sueltas"]),
        "etiqueta_empaque": str(empaque["etiqueta"]),
        "peso_kg": str(peso_linea),
        "lote": str(det.lote or ""),
    }


def resolver_cliente_y_documentos_parada(parada: ParadaEntrega) -> dict[str, Any]:
    """Resuelve el cliente y los documentos comerciales/fiscales asociados a una parada."""
    from apps.ventas.models import FacturaFiscal

    desp = getattr(parada, "id_despacho", None)
    nota = getattr(desp, "id_nota_venta", None) if desp is not None else None
    pedido = getattr(desp, "id_pedido", None) if desp is not None else None
    direc = getattr(parada, "id_direccion_cliente", None)

    cliente = None
    if nota is not None and getattr(nota, "id_cliente_id", None):
        cliente = nota.id_cliente
    elif pedido is not None and getattr(pedido, "id_cliente_id", None):
        cliente = pedido.id_cliente
    elif direc is not None and getattr(direc, "id_cliente_id", None):
        cliente = direc.id_cliente

    facturas_nums: list[str] = []
    if nota is not None:
        facturas_nums = list(
            FacturaFiscal.objects.filter(
                id_empresa_id=parada.id_empresa_id,
                id_nota_venta_origen=nota,
                activo=True,
            )
            .exclude(estado="ANULADA")
            .order_by("numero_factura")
            .values_list("numero_factura", flat=True)
        )

    documentos = list(facturas_nums)
    if nota is not None and nota.numero_nota and nota.numero_nota not in documentos:
        documentos.append(str(nota.numero_nota))
    if desp is not None and desp.referencia_externa and desp.referencia_externa not in documentos:
        documentos.append(str(desp.referencia_externa))
    if desp is not None and not documentos:
        documentos.append(str(desp.numero_despacho))

    return {
        "cliente": cliente,
        "id_cliente": str(cliente.pk) if cliente is not None else None,
        "cliente_nombre": str(cliente.razon_social) if cliente is not None else "Cliente Directo / Dirección",
        "cliente_rif": str(cliente.rif) if cliente is not None else "",
        "facturas_fiscales": [str(f) for f in facturas_nums],
        "documentos": documentos,
    }


def resumen_empaque_parada(parada: ParadaEntrega) -> dict[str, Any]:
    """Calcula ítems desglosados y totales ``Cajas + Unidades`` y peso de una parada."""
    desp = getattr(parada, "id_despacho", None)
    if desp is None:
        return {
            "items_parada": [],
            "total_cajas": 0,
            "total_unidades_sueltas": 0,
            "etiqueta_empaque": "0 und",
            "peso_total_kg": "0.0000",
        }
    detalles = list(desp.detalles.select_related("id_producto", "id_unidad_medida").all())
    items = [desglosar_item_despacho(det) for det in detalles]
    total_cajas = sum(int(it["cajas"]) for it in items)
    total_sueltas = sum((Decimal(str(it["unidades_sueltas"])) for it in items), _CERO)
    peso_total = sum((Decimal(str(it["peso_kg"])) for it in items), _CERO).quantize(_Q4, rounding=ROUND_HALF_UP)
    return {
        "items_parada": items,
        "total_cajas": total_cajas,
        "total_unidades_sueltas": _numero_suelto_json(total_sueltas),
        "etiqueta_empaque": etiqueta_resumen_totales(total_cajas, total_sueltas),
        "peso_total_kg": str(peso_total),
    }


def resumen_empaque_ruta(ruta: RutaDespacho) -> dict[str, Any]:
    """Suma ``total_cajas`` y ``total_unidades_sueltas`` de todas las paradas activas de una ruta."""
    total_cajas = 0
    total_sueltas = _CERO
    paradas = list(
        ruta.paradas.filter(activo=True)
        .select_related("id_despacho")
        .prefetch_related("id_despacho__detalles__id_producto", "id_despacho__detalles__id_unidad_medida")
        .order_by("secuencia")
    )
    for par in paradas:
        res = resumen_empaque_parada(par)
        total_cajas += int(res["total_cajas"])
        total_sueltas += Decimal(str(res["total_unidades_sueltas"]))
    return {
        "total_cajas": total_cajas,
        "total_unidades_sueltas": _numero_suelto_json(total_sueltas),
        "etiqueta_empaque": etiqueta_resumen_totales(total_cajas, total_sueltas),
    }


def _clave_agrupacion_parada(parada: ParadaEntrega, info_cli: dict[str, Any]) -> str:
    if info_cli["id_cliente"]:
        return f"cli:{info_cli['id_cliente']}"
    dir_norm = re.sub(r"\s+", " ", (parada.direccion_texto or "").strip().lower())
    return f"dir:{dir_norm or parada.pk}"


def agrupar_paradas_por_cliente(ruta: RutaDespacho) -> list[dict[str, Any]]:
    """Agrupa visualmente múltiples facturas/despachos de un mismo cliente/dirección en la ruta."""
    paradas = list(
        ruta.paradas.filter(activo=True)
        .select_related(
            "id_despacho",
            "id_despacho__id_nota_venta",
            "id_despacho__id_nota_venta__id_cliente",
            "id_despacho__id_pedido",
            "id_despacho__id_pedido__id_cliente",
            "id_direccion_cliente",
            "id_direccion_cliente__id_cliente",
        )
        .prefetch_related("id_despacho__detalles__id_producto", "id_despacho__detalles__id_unidad_medida")
        .order_by("secuencia")
    )
    grupos: dict[str, dict[str, Any]] = {}
    orden_claves: list[str] = []

    for p in paradas:
        info_cli = resolver_cliente_y_documentos_parada(p)
        emp_par = resumen_empaque_parada(p)
        clave = _clave_agrupacion_parada(p, info_cli)
        if clave not in grupos:
            orden_claves.append(clave)
            grupos[clave] = {
                "clave_grupo": clave,
                "id_cliente": info_cli["id_cliente"],
                "cliente_nombre": info_cli["cliente_nombre"],
                "cliente_rif": info_cli["cliente_rif"],
                "direccion_texto": p.direccion_texto,
                "latitud": str(p.latitud) if p.latitud is not None else None,
                "longitud": str(p.longitud) if p.longitud is not None else None,
                "secuencia_inicial": p.secuencia,
                "parada_ids": [],
                "despachos": [],
                "facturas": [],
                "estados": [],
                "_cajas": 0,
                "_sueltas": _CERO,
                "_peso": _CERO,
            }
        g = grupos[clave]
        g["parada_ids"].append(str(p.pk))
        if p.id_despacho.numero_despacho not in g["despachos"]:
            g["despachos"].append(p.id_despacho.numero_despacho)
        for doc in info_cli["documentos"]:
            if doc not in g["facturas"]:
                g["facturas"].append(doc)
        g["estados"].append(p.estado)
        g["_cajas"] += int(emp_par["total_cajas"])
        g["_sueltas"] += Decimal(str(emp_par["total_unidades_sueltas"]))
        g["_peso"] += Decimal(str(emp_par["peso_total_kg"]))
        if g["latitud"] is None and p.latitud is not None and p.longitud is not None:
            g["latitud"] = str(p.latitud)
            g["longitud"] = str(p.longitud)

    salida: list[dict[str, Any]] = []
    for clave in orden_claves:
        g = grupos[clave]
        estados_set = set(g.pop("estados"))
        if "EN_CAMINO" in estados_set:
            estado_grupo = "EN_CAMINO"
        elif "PENDIENTE" in estados_set:
            estado_grupo = "PENDIENTE"
        elif estados_set == {"ENTREGADA"}:
            estado_grupo = "ENTREGADA"
        elif estados_set == {"RECHAZADA"}:
            estado_grupo = "RECHAZADA"
        else:
            estado_grupo = "ENTREGA_PARCIAL"

        cajas = int(g.pop("_cajas"))
        sueltas = g.pop("_sueltas")
        peso = g.pop("_peso").quantize(_Q4, rounding=ROUND_HALF_UP)
        g["estado_grupo"] = estado_grupo
        g["cantidad_paradas"] = len(g["parada_ids"])
        g["total_cajas"] = cajas
        g["total_unidades_sueltas"] = _numero_suelto_json(sueltas)
        g["etiqueta_empaque"] = etiqueta_resumen_totales(cajas, sueltas)
        g["peso_total_kg"] = str(peso)
        salida.append(g)
    return salida


@transaction.atomic
def consolidar_paradas_mismo_cliente(ruta: RutaDespacho) -> RutaDespacho:
    """Reagrupa consecutivamente las paradas del mismo cliente/dirección en una ruta PLANIFICADA."""
    ruta_locked = (
        RutaDespacho.objects.select_for_update(of=("self",)).select_related("id_vehiculo", "id_zona").get(pk=ruta.pk)
    )
    if ruta_locked.estado != "PLANIFICADA":
        raise TMSError(f"Solo se pueden consolidar paradas en rutas PLANIFICADA (actual: {ruta_locked.estado}).")

    paradas = list(
        ruta_locked.paradas.select_for_update(of=("self",))
        .filter(activo=True)
        .select_related(
            "id_despacho",
            "id_despacho__id_nota_venta",
            "id_despacho__id_nota_venta__id_cliente",
            "id_despacho__id_pedido",
            "id_despacho__id_pedido__id_cliente",
            "id_direccion_cliente",
            "id_direccion_cliente__id_cliente",
        )
        .order_by("secuencia")
    )
    if len(paradas) <= 1:
        return ruta_locked

    cubetas: dict[str, list[ParadaEntrega]] = {}
    orden_claves: list[str] = []
    for p in paradas:
        info = resolver_cliente_y_documentos_parada(p)
        clave = _clave_agrupacion_parada(p, info)
        if clave not in cubetas:
            orden_claves.append(clave)
            cubetas[clave] = []
        cubetas[clave].append(p)

    ordenadas = [p for c in orden_claves for p in cubetas[c]]

    # Desplazamiento temporal para respetar unique_together (id_ruta, secuencia).
    for offset, p in enumerate(ordenadas, start=10001):
        if p.secuencia != offset:
            ParadaEntrega.objects.filter(pk=p.pk).update(secuencia=offset)

    cur_lat = ruta_locked.origen_lat
    cur_lng = ruta_locked.origen_lng
    dist_total = _CERO
    dur_acum_min = 0
    tiempo_serv = ruta_locked.id_zona.tiempo_servicio_min if ruta_locked.id_zona else 15
    vel_kmh = _dec(
        ruta_locked.id_vehiculo.velocidad_promedio_kmh if ruta_locked.id_vehiculo else None,
        Decimal("35.00"),
    )
    ahora = timezone.now()
    clave_anterior: str | None = None

    for idx, p in enumerate(ordenadas, start=1):
        info = resolver_cliente_y_documentos_parada(p)
        clave = _clave_agrupacion_parada(p, info)
        tramo = _CERO
        if cur_lat is not None and cur_lng is not None and p.latitud is not None and p.longitud is not None:
            tramo = distancia_haversine_km(cur_lat, cur_lng, p.latitud, p.longitud)
            cur_lat, cur_lng = p.latitud, p.longitud
        dist_total += tramo
        min_viaje = int(((tramo / vel_kmh) * Decimal("60")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        # Si es el mismo cliente consecutivo, no duplica tiempo de estacionamiento completo.
        dur_acum_min += min_viaje + (5 if clave == clave_anterior else tiempo_serv)
        clave_anterior = clave
        p.secuencia = idx
        p.distancia_tramo_km = tramo
        p.eta_estimada = ahora + timedelta(minutes=dur_acum_min)
        p.save(update_fields=["secuencia", "distancia_tramo_km", "eta_estimada", "fecha_actualizacion"])

    ruta_locked.distancia_estimada_km = dist_total.quantize(_Q4, rounding=ROUND_HALF_UP)
    ruta_locked.duracion_estimada_min = dur_acum_min
    ruta_locked.geometria_ruta_cache = {}
    ruta_locked.save(
        update_fields=[
            "distancia_estimada_km",
            "duracion_estimada_min",
            "geometria_ruta_cache",
            "fecha_actualizacion",
        ]
    )
    return ruta_locked


# ── Bloque 2: Control Preventivo Vehículo / Chofer (Licencia, Médico, RCV, SADA, INTT) ─


def validar_cumplimiento_vial_ruta(
    ruta: RutaDespacho,
    fecha_referencia: date | None = None,
    *,
    dias_alerta_previa: int = 15,
    persistir: bool = True,
) -> dict[str, Any]:
    """Evalúa vencimientos de Conductor (licencia, cert. médico) y Vehículo (RCV, SADA, INTT, etc.)."""
    from apps.flota.models import DocumentoVehiculo, UnidadFlota

    fecha_ref = fecha_referencia or timezone.localdate()
    alertas: list[dict[str, Any]] = []

    conductor = ruta.id_conductor
    if conductor is not None:
        for campo_fecha, tipo_doc, etiqueta in (
            ("licencia_vence", "LICENCIA", "Licencia de conducir"),
            ("fecha_vencimiento_certificado_medico", "CERTIFICADO_MEDICO", "Certificado médico vial"),
        ):
            f_vence: date | None = getattr(conductor, campo_fecha, None)
            if f_vence is None:
                continue
            dias = (f_vence - fecha_ref).days
            if dias < 0:
                alertas.append(
                    {
                        "codigo": f"{tipo_doc}_VENCIDO",
                        "entidad": "CONDUCTOR",
                        "tipo_documento": tipo_doc,
                        "titular": conductor.nombre_completo,
                        "fecha_vencimiento": f_vence.isoformat(),
                        "dias_restantes": dias,
                        "vencido": True,
                        "critico": True,
                        "severidad": "CRITICA",
                        "mensaje": (
                            f"{etiqueta} del conductor {conductor.nombre_completo} ({conductor.cedula}) "
                            f"VENCIDO el {f_vence.isoformat()} ({abs(dias)} días vencido)."
                        ),
                    }
                )
            elif dias <= dias_alerta_previa:
                alertas.append(
                    {
                        "codigo": f"{tipo_doc}_POR_VENCER",
                        "entidad": "CONDUCTOR",
                        "tipo_documento": tipo_doc,
                        "titular": conductor.nombre_completo,
                        "fecha_vencimiento": f_vence.isoformat(),
                        "dias_restantes": dias,
                        "vencido": False,
                        "critico": True,
                        "severidad": "ADVERTENCIA",
                        "mensaje": (
                            f"{etiqueta} del conductor {conductor.nombre_completo} vence en {dias} día(s) "
                            f"({f_vence.isoformat()})."
                        ),
                    }
                )

    veh = ruta.id_vehiculo
    if veh is not None:
        if conductor is not None and veh.tipo_vehiculo in _GRADO_MINIMO_POR_VEHICULO:
            grado_req = _GRADO_MINIMO_POR_VEHICULO[veh.tipo_vehiculo]
            grado_cond = (conductor.licencia_grado or "").strip().upper()
            if grado_cond in _ORDEN_GRADO_LICENCIA and (
                _ORDEN_GRADO_LICENCIA[grado_cond] < _ORDEN_GRADO_LICENCIA[grado_req]
            ):
                alertas.append(
                    {
                        "codigo": "GRADO_LICENCIA_INSUFICIENTE",
                        "entidad": "CONDUCTOR",
                        "tipo_documento": "GRADO_LICENCIA",
                        "titular": conductor.nombre_completo,
                        "fecha_vencimiento": None,
                        "dias_restantes": None,
                        "vencido": False,
                        "critico": False,
                        "severidad": "ADVERTENCIA",
                        "mensaje": (
                            f"El vehículo {veh.placa} ({veh.tipo_vehiculo}) recomienda licencia {grado_req} "
                            f"y el conductor registra {grado_cond}."
                        ),
                    }
                )

        unidades = list(
            UnidadFlota.objects.filter(id_empresa_id=ruta.id_empresa_id, activo=True).filter(
                Q(id_vehiculo_tms=veh) | Q(placa__iexact=veh.placa)
            )
        )
        if unidades:
            docs = list(
                DocumentoVehiculo.objects.filter(
                    id_empresa_id=ruta.id_empresa_id,
                    id_unidad__in=unidades,
                    activo=True,
                )
                .exclude(estado="RENOVADO")
                .select_related("id_unidad")
                .order_by("fecha_vencimiento")
            )
            for doc in docs:
                dias = (doc.fecha_vencimiento - fecha_ref).days
                es_critico = doc.tipo_documento in DOCUMENTOS_CRITICOS_RUTA
                vencido = dias < 0 or doc.estado == "VENCIDO"
                if vencido:
                    alertas.append(
                        {
                            "codigo": f"{doc.tipo_documento}_VENCIDO",
                            "entidad": "VEHICULO",
                            "tipo_documento": doc.tipo_documento,
                            "numero_documento": doc.numero_documento,
                            "titular": doc.id_unidad.placa,
                            "fecha_vencimiento": doc.fecha_vencimiento.isoformat(),
                            "dias_restantes": dias,
                            "vencido": True,
                            "critico": es_critico,
                            "severidad": "CRITICA" if es_critico else "ALTA",
                            "mensaje": (
                                f"Documento {doc.get_tipo_documento_display()} ({doc.numero_documento}) del vehículo "
                                f"{doc.id_unidad.placa} VENCIDO el {doc.fecha_vencimiento.isoformat()}."
                            ),
                        }
                    )
                elif dias <= dias_alerta_previa:
                    alertas.append(
                        {
                            "codigo": f"{doc.tipo_documento}_POR_VENCER",
                            "entidad": "VEHICULO",
                            "tipo_documento": doc.tipo_documento,
                            "numero_documento": doc.numero_documento,
                            "titular": doc.id_unidad.placa,
                            "fecha_vencimiento": doc.fecha_vencimiento.isoformat(),
                            "dias_restantes": dias,
                            "vencido": False,
                            "critico": es_critico,
                            "severidad": "ADVERTENCIA",
                            "mensaje": (
                                f"Documento {doc.get_tipo_documento_display()} ({doc.numero_documento}) del vehículo "
                                f"{doc.id_unidad.placa} vence en {dias} día(s) ({doc.fecha_vencimiento.isoformat()})."
                            ),
                        }
                    )

    if persistir:
        ruta.alertas_cumplimiento = alertas
        RutaDespacho.objects.filter(pk=ruta.pk).update(
            alertas_cumplimiento=alertas,
            fecha_actualizacion=timezone.now(),
        )

    criticos_vencidos = [
        a for a in alertas if a.get("vencido") and a.get("tipo_documento") in DOCUMENTOS_CRITICOS_RUTA
    ]
    return {
        "id_ruta": str(ruta.pk),
        "codigo": ruta.codigo,
        "fecha_referencia": fecha_ref.isoformat(),
        "cumple": len(criticos_vencidos) == 0,
        "tiene_vencidos_criticos": len(criticos_vencidos) > 0,
        "tiene_advertencias": len(alertas) > 0,
        "documentos_criticos_vencidos": criticos_vencidos,
        "alertas": alertas,
    }


@transaction.atomic
def actualizar_gps_vehiculo(vehiculo: Vehiculo, *, latitud: Any, longitud: Any) -> Vehiculo:
    """Actualiza las coordenadas GPS actuales de un vehículo validando rangos geográficos."""
    veh_locked = Vehiculo.objects.select_for_update().get(pk=vehiculo.pk)
    try:
        lat, lng = _validar_coord(latitud, longitud)
    except Exception as exc:
        raise TMSError(str(exc)) from exc
    veh_locked.latitud_actual = lat
    veh_locked.longitud_actual = lng
    veh_locked.gps_actualizado_en = timezone.now()
    veh_locked.save(update_fields=["latitud_actual", "longitud_actual", "gps_actualizado_en", "fecha_actualizacion"])
    return veh_locked


@transaction.atomic
def iniciar_ruta_despacho(
    ruta: RutaDespacho,
    usuario,
    *,
    bloquear_si_vencido: bool = False,
) -> RutaDespacho:
    """Transiciona la ruta de PLANIFICADA a EN_CURSO, valida cumplimiento vial y ocupa vehículo."""
    ruta_locked = (
        RutaDespacho.objects.select_for_update(of=("self",))
        .select_related("id_vehiculo", "id_conductor", "id_empresa")
        .get(pk=ruta.pk)
    )
    if ruta_locked.estado != "PLANIFICADA":
        raise TMSError(f"Solo se pueden iniciar rutas PLANIFICADA. Estado actual: {ruta_locked.estado}.")

    paradas = list(
        ruta_locked.paradas.select_for_update(of=("self",)).select_related("id_despacho").order_by("secuencia")
    )
    if not paradas:
        raise TMSError("La ruta no posee paradas asignadas.")

    cumplimiento = validar_cumplimiento_vial_ruta(ruta_locked, persistir=True)
    bloquear_efectivo = bloquear_si_vencido or _parametro_booleano_empresa(
        ruta_locked.id_empresa,
        "despacho.bloquear_ruta_documentos_vencidos",
        default=False,
    )
    if bloquear_efectivo and cumplimiento["tiene_vencidos_criticos"]:
        resumen_err = "; ".join(a["mensaje"] for a in cumplimiento["documentos_criticos_vencidos"])
        raise CumplimientoVialError(f"Inicio de ruta bloqueado por cumplimiento vial: {resumen_err}")

    ahora = timezone.now()
    if ruta_locked.id_vehiculo is not None:
        veh = Vehiculo.objects.select_for_update().get(pk=ruta_locked.id_vehiculo.pk)
        veh.estado = "EN_RUTA"
        veh.save(update_fields=["estado", "fecha_actualizacion"])

    usuario_orm = _resolver_usuario_orm(usuario, ruta_locked.id_empresa) or usuario
    transportista = getattr(ruta_locked.id_conductor, "id_empleado", None)
    for idx, parada in enumerate(paradas):
        desp = parada.id_despacho
        if desp.estado_despacho == Despacho.ESTADO_PENDIENTE:
            try:
                transicionar_despacho(
                    desp,
                    Despacho.ESTADO_EN_RUTA,
                    usuario_orm,
                    transportista=transportista,
                )
            except DespachoError as exc:
                raise TMSError(str(exc)) from exc
        if idx == 0 and parada.estado == "PENDIENTE":
            parada.estado = "EN_CAMINO"
            parada.save(update_fields=["estado", "fecha_actualizacion"])

    ruta_locked.estado = "EN_CURSO"
    ruta_locked.fecha_inicio = ahora
    ruta_locked.save(update_fields=["estado", "fecha_inicio", "alertas_cumplimiento", "fecha_actualizacion"])
    return ruta_locked


@transaction.atomic
def cancelar_ruta_despacho(ruta: RutaDespacho) -> RutaDespacho:
    """Cancela una ruta en estado PLANIFICADA."""
    ruta_locked = RutaDespacho.objects.select_for_update().get(pk=ruta.pk)
    if ruta_locked.estado != "PLANIFICADA":
        raise TMSError(f"Solo se pueden cancelar rutas PLANIFICADA. Estado actual: {ruta_locked.estado}.")
    ruta_locked.estado = "CANCELADA"
    ruta_locked.token_acceso_qr = ""
    ruta_locked.token_acceso_expira_en = None
    ruta_locked.save(update_fields=["estado", "token_acceso_qr", "token_acceso_expira_en", "fecha_actualizacion"])
    return ruta_locked


def _actualizar_odometro_cierre_ruta(
    ruta: RutaDespacho, *, kilometraje_final: Any = None, usuario=None
) -> Decimal | None:
    """Sincroniza Vehiculo.kilometraje_actual y UnidadFlota.odometro_actual_km al cerrar ruta TMS."""
    from apps.core.models import Usuarios
    from apps.flota.models import UnidadFlota
    from apps.flota.services import FlotaError, registrar_lectura_odometro

    usuario_flota = usuario if isinstance(usuario, Usuarios) else None
    km_registrado: Decimal | None = None
    if kilometraje_final is not None:
        km_fin = _dec(kilometraje_final).quantize(Decimal("0.01"))
        if km_fin < _CERO:
            raise TMSError("El kilometraje final no puede ser negativo.")
        ruta.kilometraje_final = km_fin
        if ruta.id_vehiculo_id is not None:
            veh = Vehiculo.objects.select_for_update().get(pk=ruta.id_vehiculo_id)
            if km_fin < _dec(veh.kilometraje_actual):
                raise TMSError(
                    f"El kilometraje final ({km_fin} km) no puede ser menor al actual del vehículo ({veh.kilometraje_actual} km)."
                )
            veh.kilometraje_actual = km_fin
            veh.save(update_fields=["kilometraje_actual", "fecha_actualizacion"])
            km_registrado = km_fin
            for unidad in UnidadFlota.objects.filter(id_empresa=ruta.id_empresa, id_vehiculo_tms=veh, activo=True):
                try:
                    registrar_lectura_odometro(
                        unidad,
                        odometro_km=km_fin,
                        origen="RUTA_TMS",
                        observaciones=f"Cierre ruta TMS {ruta.codigo}",
                        usuario=usuario_flota,
                    )
                except FlotaError as exc:
                    raise TMSError(str(exc)) from exc
    elif ruta.id_vehiculo_id is not None and _dec(ruta.distancia_estimada_km) > _CERO:
        dist = _dec(ruta.distancia_estimada_km).quantize(Decimal("0.01"))
        veh = Vehiculo.objects.select_for_update().get(pk=ruta.id_vehiculo_id)
        veh.kilometraje_actual = (_dec(veh.kilometraje_actual) + dist).quantize(Decimal("0.01"))
        veh.save(update_fields=["kilometraje_actual", "fecha_actualizacion"])
        km_registrado = veh.kilometraje_actual
        for unidad in UnidadFlota.objects.filter(id_empresa=ruta.id_empresa, id_vehiculo_tms=veh, activo=True):
            nueva_odo = (_dec(unidad.odometro_actual_km) + dist).quantize(Decimal("0.01"))
            try:
                registrar_lectura_odometro(
                    unidad,
                    odometro_km=nueva_odo,
                    origen="RUTA_TMS",
                    observaciones=f"Cierre ruta TMS {ruta.codigo} (+{dist} km estimados)",
                    usuario=usuario_flota,
                )
            except FlotaError as exc:
                raise TMSError(str(exc)) from exc
    return km_registrado


@transaction.atomic
def cerrar_ruta_despacho(
    ruta: RutaDespacho,
    usuario,
    *,
    kilometraje_final: Any = None,
    observaciones: str = "",
) -> RutaDespacho:
    """Cierra explícitamente una ruta TMS, libera su vehículo y actualiza odómetro en Despacho y Flota."""
    ruta_locked = RutaDespacho.objects.select_for_update(of=("self",)).select_related("id_vehiculo").get(pk=ruta.pk)
    if ruta_locked.estado == "CANCELADA":
        raise TMSError(f"No se puede cerrar una ruta en estado {ruta_locked.estado}.")
    if ruta_locked.estado == "COMPLETADA" and kilometraje_final is None:
        raise TMSError("La ruta ya está COMPLETADA.")

    ahora = timezone.now()
    if ruta_locked.estado != "COMPLETADA":
        ruta_locked.estado = "COMPLETADA"
        ruta_locked.fecha_fin = ahora
    if observaciones:
        ruta_locked.observaciones = (
            f"{ruta_locked.observaciones}\n{observaciones}".strip()
            if ruta_locked.observaciones
            else observaciones.strip()
        )
    _actualizar_odometro_cierre_ruta(ruta_locked, kilometraje_final=kilometraje_final, usuario=usuario)
    ruta_locked.save()

    if ruta_locked.id_vehiculo_id is not None:
        veh = Vehiculo.objects.select_for_update().get(pk=ruta_locked.id_vehiculo_id)
        if veh.estado == "EN_RUTA":
            veh.estado = "DISPONIBLE"
            veh.save(update_fields=["estado", "fecha_actualizacion"])
    return ruta_locked


def _procesar_lineas_epod_parcial(
    despacho: Despacho,
    *,
    detalles_entrega: list[dict[str, Any]],
    usuario,
    motivo_rechazo: str,
) -> dict[str, Any]:
    """Actualiza DetalleDespacho, NotaVenta/Pedido.cantidad_entregada y reingresa unidades rechazadas al stock."""
    from apps.inventario.services import StockInsuficienteError, registrar_movimiento
    from apps.ventas.models import DetalleNotaVenta, DetallePedido

    detalles = list(
        DetalleDespacho.objects.select_for_update().filter(id_despacho=despacho).select_related("id_producto")
    )
    if not detalles:
        raise TMSError("El despacho no tiene líneas de detalle para entrega parcial.")

    por_detalle_id: dict[str, Decimal] = {}
    por_producto_id: dict[str, Decimal] = {}
    for item in detalles_entrega:
        cant_ent = _dec(item.get("cantidad_entregada"), _CERO).quantize(_Q4)
        if item.get("id_detalle_despacho"):
            por_detalle_id[str(item["id_detalle_despacho"])] = cant_ent
        elif item.get("id_producto"):
            por_producto_id[str(item["id_producto"])] = cant_ent
        else:
            raise TMSError("Cada ítem en 'detalles_entrega' debe indicar 'id_detalle_despacho' o 'id_producto'.")

    total_rechazado = _CERO
    devoluciones_mov: list[str] = []
    ahora = timezone.now()
    usuario_inv = _resolver_usuario_orm(usuario, despacho.id_empresa)
    if usuario_inv is None:
        raise TMSError("No existe usuario activo en la empresa para registrar movimiento de devolución parcial.")

    for det in detalles:
        key_det = str(det.pk)
        key_prod = str(det.id_producto_id)
        if key_det in por_detalle_id:
            cant_ent = por_detalle_id[key_det]
        elif key_prod in por_producto_id:
            cant_ent = por_producto_id[key_prod]
        else:
            cant_ent = _dec(det.cantidad_despachada).quantize(_Q4)

        desp_qty = _dec(det.cantidad_despachada).quantize(_Q4)
        if cant_ent < _CERO or cant_ent > desp_qty:
            raise TMSError(
                f"Cantidad entregada ({cant_ent}) fuera de rango [0, {desp_qty}] para {det.id_producto.nombre_producto}."
            )
        rechazada = (desp_qty - cant_ent).quantize(_Q4)
        det.cantidad_entregada = cant_ent
        det.cantidad_rechazada = rechazada
        det.save(update_fields=["cantidad_entregada", "cantidad_rechazada"])

        if rechazada > _CERO:
            total_rechazado += rechazada
            try:
                mov = registrar_movimiento(
                    empresa=despacho.id_empresa,
                    fecha_hora_movimiento=ahora,
                    tipo_movimiento="ENTRADA",
                    producto=det.id_producto,
                    cantidad=rechazada,
                    almacen_destino=despacho.id_almacen_origen,
                    costo_unitario=det.id_producto.costo_promedio,
                    documento_origen_id=despacho.pk,
                    nombre_modelo_origen="despacho.Despacho",
                    usuario=usuario_inv,
                    observaciones=f"Devolución entrega parcial ePOD {despacho.numero_despacho}: {motivo_rechazo or 'rechazo parcial'}",
                )
            except (ValueError, StockInsuficienteError) as exc:
                raise TMSError(f"Error devolviendo stock de entrega parcial: {exc}") from exc
            devoluciones_mov.append(str(mov.pk))

            if despacho.id_nota_venta_id is not None:
                rem_nv = rechazada
                for dnv in DetalleNotaVenta.objects.select_for_update().filter(
                    id_nota_venta_id=despacho.id_nota_venta_id,
                    id_producto_id=det.id_producto_id,
                ):
                    if rem_nv <= _CERO:
                        break
                    cur = _dec(dnv.cantidad_entregada)
                    ajuste = min(cur, rem_nv)
                    if ajuste > _CERO:
                        dnv.cantidad_entregada = max(_CERO, (cur - ajuste).quantize(_Q4))
                        dnv.save(update_fields=["cantidad_entregada"])
                        rem_nv -= ajuste

            if despacho.id_pedido_id is not None:
                rem_ped = rechazada
                for dp in DetallePedido.objects.select_for_update().filter(
                    id_pedido_id=despacho.id_pedido_id,
                    id_producto_id=det.id_producto_id,
                ):
                    if rem_ped <= _CERO:
                        break
                    cur = _dec(dp.cantidad_entregada)
                    ajuste = min(cur, rem_ped)
                    if ajuste > _CERO:
                        dp.cantidad_entregada = max(_CERO, (cur - ajuste).quantize(_Q4))
                        dp.save(update_fields=["cantidad_entregada"])
                        rem_ped -= ajuste

    if total_rechazado > _CERO and despacho.id_nota_venta_id is not None:
        from apps.ventas.models import NotaVenta

        nv = NotaVenta.objects.select_for_update().get(pk=despacho.id_nota_venta_id)
        if nv.estado == "ENTREGADA":
            tiene_entregado = any(_dec(d.cantidad_entregada) > _CERO for d in nv.detalles.all())
            nv.estado = "PARCIALMENTE_ENTREGADA" if tiene_entregado else "CONFIRMADA"
            nv.save(update_fields=["estado"])

    return {"total_rechazado": total_rechazado, "movimientos_devolucion": devoluciones_mov}


def _evaluar_auto_aprendizaje_gps_cliente(
    parada_locked: ParadaEntrega,
    *,
    lat_q: Decimal | None,
    lng_q: Decimal | None,
    actualizar_gps_cliente: bool,
) -> dict[str, Any]:
    """Auto-aprende coordenadas del Contacto si no tenía GPS, o registra alerta si deriva > 500 m."""
    if lat_q is None or lng_q is None:
        return {"gps_aprendido": False, "alerta_desviacion_gps_metros": None}

    info_cli = resolver_cliente_y_documentos_parada(parada_locked)
    cliente = info_cli["cliente"]
    contacto = getattr(cliente, "contacto", None) if cliente is not None else None
    direc = parada_locked.id_direccion_cliente
    ahora = timezone.now()

    if contacto is not None:
        if contacto.latitud is not None and contacto.longitud is not None:
            dist_km = distancia_haversine_km(contacto.latitud, contacto.longitud, lat_q, lng_q)
            dist_m = (dist_km * Decimal("1000")).quantize(_Q2, rounding=ROUND_HALF_UP)
            if dist_m > UMBRAL_DESVIACION_GPS_METROS:
                parada_locked.alerta_desviacion_gps_metros = dist_m
                return {"gps_aprendido": False, "alerta_desviacion_gps_metros": dist_m}
            parada_locked.alerta_desviacion_gps_metros = None
            return {"gps_aprendido": False, "alerta_desviacion_gps_metros": None}

        politica_activa = actualizar_gps_cliente or _parametro_booleano_empresa(
            parada_locked.id_empresa,
            "despacho.auto_aprendizaje_gps_cliente",
            default=False,
        )
        if politica_activa:
            contacto.latitud = lat_q
            contacto.longitud = lng_q
            contacto.gps_capturado_en = ahora
            contacto.save(update_fields=["latitud", "longitud", "gps_capturado_en", "fecha_actualizacion"])
            if direc is not None and (direc.latitud is None or direc.longitud is None):
                direc.latitud = lat_q
                direc.longitud = lng_q
                direc.gps_capturado_en = ahora
                direc.save(update_fields=["latitud", "longitud", "gps_capturado_en", "fecha_actualizacion"])
            parada_locked.alerta_desviacion_gps_metros = None
            return {"gps_aprendido": True, "alerta_desviacion_gps_metros": None}

    return {"gps_aprendido": False, "alerta_desviacion_gps_metros": None}


@transaction.atomic
def registrar_epod_parada(
    parada: ParadaEntrega,
    usuario,
    *,
    resultado: str = "ENTREGADA",
    receptor_nombre: str = "",
    receptor_cedula: str = "",
    firma_base64: str = "",
    foto_url: str = "",
    latitud: Any = None,
    longitud: Any = None,
    observaciones: str = "",
    motivo_rechazo: str = "",
    cobro: dict[str, Any] | None = None,
    detalles_entrega: list[dict[str, Any]] | None = None,
    kilometraje_final: Any = None,
    actualizar_gps_cliente: bool = False,
    causal_id: Any = None,
) -> dict[str, Any]:
    """Registra la Prueba de Entrega Digital (ePOD), transiciona el despacho (incl. ENTREGA_PARCIAL),
    evalúa auto-aprendizaje GPS (con guarda anti-deriva > 500 m), aplica cobro contra entrega y cierra ruta."""
    parada_ref = ParadaEntrega.objects.values("id_ruta_id").get(pk=parada.pk)
    # Orden consistente de locks (RutaDespacho -> ParadaEntrega) igual que iniciar_ruta_despacho.
    ruta = RutaDespacho.objects.select_for_update(of=("self",)).get(pk=parada_ref["id_ruta_id"])
    parada_locked = (
        ParadaEntrega.objects.select_for_update(of=("self",))
        .select_related(
            "id_ruta",
            "id_despacho",
            "id_despacho__id_nota_venta",
            "id_despacho__id_nota_venta__id_cliente",
            "id_despacho__id_nota_venta__id_cliente__contacto",
            "id_despacho__id_pedido",
            "id_despacho__id_pedido__id_cliente",
            "id_despacho__id_pedido__id_cliente__contacto",
            "id_direccion_cliente",
            "id_direccion_cliente__id_cliente",
            "id_direccion_cliente__id_cliente__contacto",
            "id_empresa",
        )
        .get(pk=parada.pk)
    )
    if parada_locked.estado in ("ENTREGADA", "ENTREGA_PARCIAL", "RECHAZADA"):
        raise TMSError(f"La parada #{parada_locked.secuencia} ya fue cerrada ({parada_locked.estado}).")
    if ruta.estado not in ("PLANIFICADA", "EN_CURSO"):
        raise TMSError(f"La ruta {ruta.codigo} no está activa ({ruta.estado}).")
    if resultado not in ("ENTREGADA", "ENTREGA_PARCIAL", "RECHAZADA"):
        raise TMSError(f"Resultado de parada inválido: {resultado!r}.")

    causal_obj: CausalNovedadDespacho | None = None
    if causal_id:
        causal_obj = CausalNovedadDespacho.objects.filter(
            pk=causal_id,
            id_empresa_id=parada_locked.id_empresa_id,
            activo=True,
        ).first()
        if causal_obj is None:
            raise TMSError("La causal de novedad indicada no existe en la empresa.")
        if causal_obj.requiere_foto and not (foto_url or "").strip():
            raise TMSError(f"La causal '{causal_obj.nombre}' exige adjuntar foto de evidencia.")
        if not (motivo_rechazo or "").strip() and resultado in ("RECHAZADA", "ENTREGA_PARCIAL"):
            motivo_rechazo = f"[{causal_obj.codigo}] {causal_obj.nombre}"

    if ruta.estado == "PLANIFICADA":
        iniciar_ruta_despacho(ruta, usuario)
        ruta.refresh_from_db()

    lat_q, lng_q = (None, None)
    if latitud is not None and longitud is not None:
        try:
            lat_q, lng_q = _validar_coord(latitud, longitud)
        except Exception as exc:
            raise TMSError(str(exc)) from exc

    usuario_orm = _resolver_usuario_orm(usuario, parada_locked.id_empresa) or usuario
    despacho = parada_locked.id_despacho
    devoluciones_mov: list[str] = []
    try:
        if resultado == "RECHAZADA":
            if not (motivo_rechazo or "").strip():
                raise TMSError("Debe indicar 'motivo_rechazo' cuando la parada es RECHAZADA.")
            despacho = transicionar_despacho(
                despacho,
                Despacho.ESTADO_DEVUELTO,
                usuario_orm,
                motivo=motivo_rechazo.strip(),
            )
        elif resultado == "ENTREGA_PARCIAL":
            if not (receptor_nombre or "").strip():
                raise TMSError("Debe indicar 'receptor_nombre' para confirmar la entrega parcial ePOD.")
            if not detalles_entrega:
                raise TMSError("Debe indicar 'detalles_entrega' con las cantidades entregadas por línea.")
            despacho = transicionar_despacho(
                despacho,
                Despacho.ESTADO_ENTREGA_PARCIAL,
                usuario_orm,
                receptor=receptor_nombre.strip(),
                documento_receptor=receptor_cedula.strip(),
                firma_base64=firma_base64,
                motivo=motivo_rechazo.strip(),
            )
            res_parcial = _procesar_lineas_epod_parcial(
                despacho,
                detalles_entrega=detalles_entrega,
                usuario=usuario_orm,
                motivo_rechazo=motivo_rechazo.strip(),
            )
            devoluciones_mov = res_parcial["movimientos_devolucion"]
        else:
            if not (receptor_nombre or "").strip():
                raise TMSError("Debe indicar 'receptor_nombre' para confirmar la entrega ePOD.")
            despacho = transicionar_despacho(
                despacho,
                Despacho.ESTADO_ENTREGADO,
                usuario_orm,
                receptor=receptor_nombre.strip(),
                documento_receptor=receptor_cedula.strip(),
                firma_base64=firma_base64,
            )
            for det in DetalleDespacho.objects.select_for_update().filter(id_despacho=despacho):
                det.cantidad_entregada = det.cantidad_despachada
                det.cantidad_rechazada = _CERO
                det.save(update_fields=["cantidad_entregada", "cantidad_rechazada"])
    except DespachoError as exc:
        raise TMSError(str(exc)) from exc

    pago_obj: Pago | None = None
    monto_cobro = _CERO
    asignaciones_cxc: list[str] = []
    if cobro and resultado != "RECHAZADA":
        try:
            monto_cobro = _dec(cobro.get("monto"), _CERO).quantize(_Q4, rounding=ROUND_HALF_UP)
        except Exception as exc:
            raise TMSError(str(exc)) from exc
        if monto_cobro <= _CERO:
            raise TMSError("El monto de cobro en sitio debe ser mayor a cero.")

        metodo_id = cobro.get("id_metodo_pago")
        moneda_id = cobro.get("id_moneda")
        if not metodo_id or not moneda_id:
            raise TMSError("Método de pago y moneda son obligatorios para cobro en sitio.")
        emp = parada_locked.id_empresa
        metodo = (
            MetodoPago.objects.filter(pk=str(metodo_id), activo=True)
            .filter(Q(es_generico=True) | Q(es_publico=True) | Q(empresa__isnull=True) | Q(empresa=emp))
            .first()
        )
        moneda = (
            Moneda.objects.filter(pk=str(moneda_id), activo=True)
            .filter(Q(es_generica=True) | Q(es_publica=True) | Q(empresa__isnull=True) | Q(empresa=emp))
            .first()
        )
        if metodo is None or moneda is None:
            raise TMSError("Método de pago o moneda inválidos para cobro en sitio.")

        caja_obj = None
        if cobro.get("id_caja_virtual"):
            caja_obj = Caja.objects.filter(pk=str(cobro["id_caja_virtual"]), empresa=emp, activa=True).first()
            if caja_obj is None:
                raise TMSError("La caja virtual indicada no pertenece a la empresa.")

        cuenta_obj = None
        if cobro.get("id_cuenta_bancaria"):
            cuenta_obj = CuentaBancariaEmpresa.objects.filter(
                pk=str(cobro["id_cuenta_bancaria"]), id_empresa=emp, activo=True
            ).first()
            if cuenta_obj is None:
                raise TMSError("La cuenta bancaria indicada no pertenece a la empresa.")

        nota = despacho.id_nota_venta
        contacto = getattr(getattr(nota, "id_cliente", None), "contacto", None) if nota else None
        tasa_cobro = _dec(cobro.get("tasa"), Decimal("1.0000")).quantize(_Q4, rounding=ROUND_HALF_UP)
        from apps.core.models import Usuarios

        usr_pago = usuario_orm if isinstance(usuario_orm, Usuarios) else None

        pago_obj = Pago.objects.create(
            id_empresa=parada_locked.id_empresa,
            id_contacto=contacto,
            tipo_operacion="INGRESO",
            tipo_documento="NOTA_VENTA" if nota is not None else "CXC",
            id_documento=nota.pk if nota is not None else despacho.pk,
            id_nota_venta=nota,
            id_caja_virtual=caja_obj,
            id_cuenta_bancaria=cuenta_obj,
            fecha_pago=timezone.now(),
            monto=monto_cobro,
            id_moneda=moneda,
            tasa=tasa_cobro,
            id_metodo_pago=metodo,
            referencia=(cobro.get("referencia") or f"EPOD-{despacho.numero_despacho}").strip(),
            observaciones=f"Cobro contra entrega ruta {ruta.codigo} parada #{parada_locked.secuencia}",
            id_usuario_registro=usr_pago,
        )

        try:
            registrar_efectos_pago(pago_obj)
        except (TasaCambioError, ValueError) as exc:
            raise TMSError(str(exc)) from exc

        from apps.cuentas_por_cobrar.models import CuentaPorCobrar

        cxc_objetivo = None
        if cobro.get("id_cuenta_por_cobrar"):
            cxc_objetivo = CuentaPorCobrar.objects.filter(pk=cobro["id_cuenta_por_cobrar"], empresa=emp).first()
            if cxc_objetivo is None:
                raise TMSError("La cuenta por cobrar indicada no existe en la empresa.")
        elif nota is not None:
            cxc_candidato = (
                CuentaPorCobrar.objects.filter(
                    empresa=emp,
                    id_factura_fiscal__id_nota_venta_origen=nota,
                    estado__in=("pendiente", "parcial", "vencida"),
                )
                .select_related("cliente")
                .order_by("fecha_vencimiento", "pk")
                .first()
            )
            if cxc_candidato is not None and (
                cxc_candidato.id_moneda_id is None or cxc_candidato.id_moneda_id == moneda.pk
            ):
                cxc_objetivo = cxc_candidato

        if cxc_objetivo is not None:
            ya_abonado = sum((_dec(a.monto) for a in cxc_objetivo.abonos.all()), _CERO)
            saldo_cxc = max(_CERO, (_dec(cxc_objetivo.monto) - ya_abonado).quantize(_Q4))
            monto_aplicar = monto_cobro if cobro.get("id_cuenta_por_cobrar") else min(monto_cobro, saldo_cxc)
            if monto_aplicar > _CERO:
                try:
                    asigs = aplicar_pago_a_documentos(
                        pago_obj,
                        [
                            {
                                "tipo_documento": "CUENTA_POR_COBRAR",
                                "id_documento": cxc_objetivo.pk,
                                "monto_asignado_pago": str(monto_aplicar),
                            }
                        ],
                        usuario=usr_pago,
                        descripcion=f"Cobro ePOD ruta {ruta.codigo} parada #{parada_locked.secuencia}",
                    )
                    asignaciones_cxc = [str(a.pk) for a in asigs]
                except ConciliacionPagoError as exc:
                    if cobro.get("id_cuenta_por_cobrar"):
                        raise TMSError(str(exc)) from exc

    gps_res = {"gps_aprendido": False, "alerta_desviacion_gps_metros": None}
    if resultado in ("ENTREGADA", "ENTREGA_PARCIAL") and lat_q is not None and lng_q is not None:
        gps_res = _evaluar_auto_aprendizaje_gps_cliente(
            parada_locked,
            lat_q=lat_q,
            lng_q=lng_q,
            actualizar_gps_cliente=actualizar_gps_cliente,
        )

    ahora = timezone.now()
    parada_locked.estado = resultado
    parada_locked.fecha_llegada_real = ahora
    parada_locked.epod_receptor_nombre = (receptor_nombre or "").strip()
    parada_locked.epod_receptor_cedula = (receptor_cedula or "").strip()
    parada_locked.epod_firma_base64 = firma_base64 or ""
    parada_locked.epod_foto_url = (foto_url or "").strip()
    parada_locked.epod_latitud = lat_q
    parada_locked.epod_longitud = lng_q
    parada_locked.epod_observaciones = observaciones or ""
    parada_locked.motivo_rechazo = (motivo_rechazo or "").strip()
    parada_locked.monto_cobrado_en_sitio = monto_cobro
    parada_locked.id_pago_cobro = pago_obj
    parada_locked.save()

    # Avanza siguiente parada a EN_CAMINO o cierra ruta si todas completaron.
    pendientes = list(ruta.paradas.filter(estado__in=("PENDIENTE", "EN_CAMINO")).order_by("secuencia"))
    ruta_completada = False
    if not pendientes:
        ruta.estado = "COMPLETADA"
        ruta.fecha_fin = ahora
        _actualizar_odometro_cierre_ruta(ruta, kilometraje_final=kilometraje_final, usuario=usuario_orm)
        ruta.save(update_fields=["estado", "fecha_fin", "kilometraje_final", "fecha_actualizacion"])
        ruta_completada = True
        if ruta.id_vehiculo_id is not None:
            veh = Vehiculo.objects.select_for_update().get(pk=ruta.id_vehiculo_id)
            if veh.estado == "EN_RUTA":
                veh.estado = "DISPONIBLE"
                veh.save(update_fields=["estado", "fecha_actualizacion"])
    elif pendientes[0].estado == "PENDIENTE":
        sig = pendientes[0]
        sig.estado = "EN_CAMINO"
        sig.save(update_fields=["estado", "fecha_actualizacion"])

    return {
        "parada": parada_locked,
        "despacho_estado": despacho.estado_despacho,
        "pago_id": str(pago_obj.pk) if pago_obj is not None else None,
        "asignaciones_cxc": asignaciones_cxc,
        "movimientos_devolucion": devoluciones_mov,
        "ruta_completada": ruta_completada,
        "gps_cliente_aprendido": gps_res["gps_aprendido"],
        "alerta_desviacion_gps_metros": (
            str(gps_res["alerta_desviacion_gps_metros"])
            if gps_res["alerta_desviacion_gps_metros"] is not None
            else None
        ),
    }


# ── Bloque 4: Configuración de PIN 6 dígitos y Acceso Ligero QR de Ruta ─────


@transaction.atomic
def configurar_pin_conductor(conductor: Conductor, *, pin: str) -> Conductor:
    """Asigna o rota el PIN numérico de 6 dígitos (PBKDF2) de un conductor y limpia lockouts."""
    pin_limpio = str(pin or "").strip()
    if not _PIN_RE.match(pin_limpio):
        raise TMSError("El PIN del portal de conductores debe contener exactamente 6 dígitos numéricos.")
    cond_locked = Conductor.objects.select_for_update().get(pk=conductor.pk)
    cond_locked.pin_portal_hash = make_password(pin_limpio)
    cond_locked.intentos_fallidos_pin = 0
    cond_locked.bloqueado_pin_hasta = None
    cond_locked.save(
        update_fields=[
            "pin_portal_hash",
            "intentos_fallidos_pin",
            "bloqueado_pin_hasta",
            "fecha_actualizacion",
        ]
    )
    return cond_locked


@transaction.atomic
def generar_acceso_qr_ruta(
    ruta: RutaDespacho,
    *,
    ttl_horas: int = 48,
    base_url: str = "",
) -> dict[str, Any]:
    """Genera/rota un token criptográfico efímero (URL-safe) de acceso QR para el chofer."""
    if ttl_horas < 1 or ttl_horas > 168:
        raise TMSError("El tiempo de expiración del QR debe estar entre 1 y 168 horas.")
    limpio_base = (base_url or "").strip().rstrip("/")
    if limpio_base and not limpio_base.startswith(("https://", "http://")):
        raise TMSError("La 'base_url' del QR debe iniciar con http:// o https://.")

    ruta_locked = RutaDespacho.objects.select_for_update().get(pk=ruta.pk)
    if ruta_locked.estado in ("COMPLETADA", "CANCELADA"):
        raise TMSError(f"No se puede generar código QR para una ruta {ruta_locked.estado}.")
    if ruta_locked.id_conductor_id is None:
        raise TMSError("Debe asignar un conductor a la ruta antes de generar el acceso QR.")

    token = secrets.token_urlsafe(32)
    expira = timezone.now() + timedelta(hours=int(ttl_horas))
    ruta_locked.token_acceso_qr = token
    ruta_locked.token_acceso_expira_en = expira
    ruta_locked.save(update_fields=["token_acceso_qr", "token_acceso_expira_en", "fecha_actualizacion"])

    rel_url = f"/despacho/portal-conductor?qr={quote(token)}"
    portal_url = f"{limpio_base}{rel_url}" if limpio_base else rel_url
    return {
        "id_ruta": str(ruta_locked.pk),
        "codigo": ruta_locked.codigo,
        "token_qr": token,
        "token_acceso_qr": token,
        "expira_en": expira.isoformat(),
        "portal_url": portal_url,
    }


# ── Bloque 5: Causales Tipificadas, Devolución en Puerta 180 días y Mapa OSRM ─


@transaction.atomic
def cargar_catalogo_causales_despacho(empresa) -> dict[str, Any]:
    """Siembra idempotentemente el catálogo estándar de causales de novedad y devoluciones en puerta."""
    creadas = 0
    actualizadas = 0
    causales_out: list[CausalNovedadDespacho] = []
    for codigo, nombre, tipo, requiere_foto in CAUSALES_ESTANDAR_DESPACHO:
        obj, created = CausalNovedadDespacho.objects.update_or_create(
            id_empresa=empresa,
            codigo=codigo,
            defaults={
                "nombre": nombre,
                "tipo": tipo,
                "requiere_foto": requiere_foto,
                "activo": True,
            },
        )
        if created:
            creadas += 1
        else:
            actualizadas += 1
        causales_out.append(obj)
    return {
        "creadas": creadas,
        "actualizadas": actualizadas,
        "total": len(causales_out),
        "causales": causales_out,
    }


def listar_facturas_retornables_cliente(
    *,
    empresa,
    cliente,
    dias_ventana: int = VENTANA_DEVOLUCION_PUERTA_DIAS,
) -> list[dict[str, Any]]:
    """Lista facturas fiscales del cliente emitidas en los últimos ``dias_ventana`` (180 días)."""
    from apps.ventas.models import FacturaFiscal

    if cliente.id_empresa_id != empresa.pk:
        raise TMSError("El cliente no pertenece a la empresa.")
    fecha_corte = timezone.localdate() - timedelta(days=max(1, min(dias_ventana, VENTANA_DEVOLUCION_PUERTA_DIAS)))
    facturas = list(
        FacturaFiscal.objects.filter(
            id_empresa=empresa,
            id_cliente=cliente,
            activo=True,
            fecha_emision__gte=fecha_corte,
            fecha_emision__lte=timezone.localdate(),
        )
        .exclude(estado__in=("BORRADOR", "ANULADA"))
        .prefetch_related("detalles__id_producto")
        .order_by("-fecha_emision", "-numero_factura")[:30]
    )
    resultado: list[dict[str, Any]] = []
    for fac in facturas:
        lineas = []
        for det in fac.detalles.all():
            prod = det.id_producto
            upb = max(1, int(getattr(prod, "unidades_por_caja", 1) or 1))
            emp = formatear_cajas_y_unidades(det.cantidad, upb)
            lineas.append(
                {
                    "id_producto": str(det.id_producto_id),
                    "sku": str(getattr(prod, "sku", "") or ""),
                    "nombre_producto": str(getattr(prod, "nombre_producto", "") or ""),
                    "cantidad_facturada": str(det.cantidad),
                    "unidades_por_caja": upb,
                    "etiqueta_empaque": emp["etiqueta"],
                }
            )
        resultado.append(
            {
                "id_factura": str(fac.pk),
                "numero_factura": fac.numero_factura,
                "numero_control": fac.numero_control,
                "fecha_emision": fac.fecha_emision.isoformat(),
                "dias_antiguedad": (timezone.localdate() - fac.fecha_emision).days,
                "monto_total": str(fac.monto_total),
                "lineas": lineas,
            }
        )
    return resultado


def _normalizar_items_devolucion_puerta(empresa, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from apps.inventario.models import Producto

    if not items:
        raise TMSError("Debe indicar al menos un ítem en la devolución en puerta.")
    normalizados: list[dict[str, Any]] = []
    for idx, raw in enumerate(items, start=1):
        if not isinstance(raw, dict):
            raise TMSError(f"Ítem #{idx} de devolución inválido.")
        raw_sku_str = str(raw.get("sku") or "").strip()
        raw_nombre_str = str(raw.get("nombre_producto") or "").strip()
        raw_lote_str = str(raw.get("lote") or "").strip()
        raw_estado_str = str(raw.get("estado") or "BUEN_ESTADO").strip()
        raw_id_prod_str = str(raw.get("id_producto") or "").strip()
        for texto in (raw_sku_str, raw_nombre_str, raw_lote_str, raw_estado_str, raw_id_prod_str):
            if _CONTROL_RE.search(texto):
                raise TMSError(f"El ítem #{idx} contiene caracteres de control no permitidos.")

        cant = _dec(raw.get("cantidad"), _CERO).quantize(_Q4, rounding=ROUND_HALF_UP)
        if cant <= _CERO or cant > Decimal("1000000"):
            raise TMSError(f"Cantidad inválida en ítem #{idx} de devolución: debe ser > 0 y <= 1000000.")

        prod_obj = None
        if raw_id_prod_str:
            try:
                prod_uuid = uuid.UUID(raw_id_prod_str)
            except (ValueError, TypeError) as exc:
                raise TMSError(f"UUID de producto inválido en ítem #{idx}.") from exc
            prod_obj = Producto.objects.filter(
                pk=prod_uuid,
                id_empresa=empresa,
                activo=True,
            ).first()
            if prod_obj is None:
                raise TMSError(f"El producto del ítem #{idx} no existe en la empresa.")
        elif raw_sku_str:
            prod_obj = Producto.objects.filter(
                sku=raw_sku_str[:100],
                id_empresa=empresa,
                activo=True,
            ).first()

        sku = (raw_sku_str or (prod_obj.sku if prod_obj else "") or "")[:100]
        nombre = (raw_nombre_str or (prod_obj.nombre_producto if prod_obj else "") or sku)[:255]
        if not sku and not nombre:
            raise TMSError(f"El ítem #{idx} debe indicar 'id_producto', 'sku' o 'nombre_producto'.")
        lote = raw_lote_str[:60]
        estado_fisico = raw_estado_str.upper()[:40]
        for texto in (sku, nombre, lote, estado_fisico):
            if _CONTROL_RE.search(texto):
                raise TMSError(f"El ítem #{idx} contiene caracteres de control no permitidos.")

        raw_upb = raw.get("unidades_por_caja")
        if raw_upb is not None:
            try:
                upb_parsed = int(raw_upb)
            except (TypeError, ValueError) as exc:
                raise TMSError(f"unidades_por_caja inválido en ítem #{idx}.") from exc
            if upb_parsed < 1 or upb_parsed > 100000:
                raise TMSError(f"unidades_por_caja fuera de rango (1..100000) en ítem #{idx}.")
            upb = upb_parsed
        elif prod_obj is not None:
            upb = max(1, int(prod_obj.unidades_por_caja or 1))
        else:
            upb = 1
        emp = formatear_cajas_y_unidades(cant, upb)
        normalizados.append(
            {
                "id_producto": str(prod_obj.pk) if prod_obj is not None else None,
                "sku": sku,
                "nombre_producto": nombre,
                "cantidad": str(cant),
                "unidades_por_caja": upb,
                "cajas": int(emp["cajas"]),
                "unidades_sueltas": _numero_suelto_json(emp["unidades_sueltas"]),
                "etiqueta_empaque": str(emp["etiqueta"]),
                "lote": lote,
                "estado": estado_fisico,
            }
        )
    return normalizados


@transaction.atomic
def registrar_devolucion_puerta_ruta(
    *,
    empresa,
    ruta: RutaDespacho,
    cliente,
    items: list[dict[str, Any]],
    parada: ParadaEntrega | None = None,
    factura_historica=None,
    causal: CausalNovedadDespacho | None = None,
    foto_evidencia: str = "",
    latitud: Any = None,
    longitud: Any = None,
    observaciones: str = "",
) -> DevolucionPuertaRuta:
    """Registra devolución en puerta de factura histórica (<= 180 días) en estado REGISTRADA_CHOFER.

    Fiel a la regla operativa: NO emite Nota de Crédito Fiscal ni altera inventario automáticamente
    hasta que recepción/galpón la audite y confirme.
    """
    if ruta.id_empresa_id != empresa.pk:
        raise TMSError("La ruta no pertenece a la empresa.")
    if ruta.estado in ("COMPLETADA", "CANCELADA"):
        raise TMSError(f"No se pueden registrar devoluciones en una ruta {ruta.estado}.")
    if cliente.id_empresa_id != empresa.pk:
        raise TMSError("El cliente no pertenece a la empresa.")
    if parada is not None and (parada.id_empresa_id != empresa.pk or parada.id_ruta_id != ruta.pk):
        raise TMSError("La parada indicada no pertenece a la ruta.")
    if causal is not None:
        if causal.id_empresa_id != empresa.pk:
            raise TMSError("La causal indicada no pertenece a la empresa.")
        if causal.requiere_foto and not (foto_evidencia or "").strip():
            raise TMSError(f"La causal '{causal.nombre}' requiere adjuntar foto de evidencia.")

    if factura_historica is not None:
        if factura_historica.id_empresa_id != empresa.pk:
            raise TMSError("La factura histórica no pertenece a la empresa.")
        if factura_historica.id_cliente_id != cliente.pk:
            raise TMSError("La factura histórica no pertenece al cliente indicado.")
        if factura_historica.estado in ("BORRADOR", "ANULADA") or not factura_historica.activo:
            raise TMSError(f"La factura histórica {factura_historica.numero_factura} no es válida para devolución.")
        dias = (timezone.localdate() - factura_historica.fecha_emision).days
        if dias > VENTANA_DEVOLUCION_PUERTA_DIAS:
            raise TMSError(
                f"La factura {factura_historica.numero_factura} supera el límite de "
                f"{VENTANA_DEVOLUCION_PUERTA_DIAS} días ({dias} días)."
            )
        if dias < 0:
            raise TMSError("La factura histórica tiene fecha de emisión futura inválida.")

    lat_q, lng_q = (None, None)
    if latitud is not None and longitud is not None:
        try:
            lat_q, lng_q = _validar_coord(latitud, longitud)
        except Exception as exc:
            raise TMSError(str(exc)) from exc

    items_norm = _normalizar_items_devolucion_puerta(empresa, items)
    dev = DevolucionPuertaRuta(
        id_empresa=empresa,
        id_ruta=ruta,
        id_parada=parada,
        id_cliente=cliente,
        id_factura_historica=factura_historica,
        causal=causal,
        items_json=items_norm,
        foto_evidencia=(foto_evidencia or "").strip(),
        latitud=lat_q,
        longitud=lng_q,
        estado="REGISTRADA_CHOFER",
        observaciones=(observaciones or "").strip(),
    )
    dev.full_clean()
    dev.save()
    return dev


@transaction.atomic
def confirmar_recepcion_devolucion_puerta(
    devolucion: DevolucionPuertaRuta,
    usuario,
    *,
    decision: str = "RECIBIDA_GALPON",
    ingresar_inventario: bool = True,
    almacen_destino=None,
    observaciones: str = "",
) -> dict[str, Any]:
    """Audita y confirma en galpón una devolución en puerta (RECIBIDA_GALPON o RECHAZADA)."""
    from apps.inventario.models import Producto
    from apps.inventario.services import StockInsuficienteError, registrar_movimiento

    if decision not in ("RECIBIDA_GALPON", "RECHAZADA"):
        raise TMSError("La decisión debe ser 'RECIBIDA_GALPON' o 'RECHAZADA'.")

    dev_locked = (
        DevolucionPuertaRuta.objects.select_for_update()
        .select_related("id_ruta", "id_ruta__id_almacen_origen", "id_empresa")
        .get(pk=devolucion.pk)
    )
    if dev_locked.estado != "REGISTRADA_CHOFER":
        raise TMSError(f"La devolución ya fue procesada previamente (estado: {dev_locked.estado}).")

    almacen_eff = almacen_destino or dev_locked.id_ruta.id_almacen_origen
    if almacen_eff.id_empresa_id != dev_locked.id_empresa_id:
        raise TMSError("El almacén de recepción no pertenece a la empresa.")

    ahora = timezone.now()
    movimientos_ids: list[str] = []
    if decision == "RECIBIDA_GALPON" and ingresar_inventario:
        usuario_inv = _resolver_usuario_orm(usuario, dev_locked.id_empresa)
        if usuario_inv is None:
            raise TMSError("Se requiere un usuario activo para registrar el ingreso a galpón.")
        for item in dev_locked.items_json or []:
            prod = None
            if item.get("id_producto"):
                prod = Producto.objects.filter(
                    pk=item["id_producto"],
                    id_empresa=dev_locked.id_empresa,
                    activo=True,
                ).first()
            elif item.get("sku"):
                prod = Producto.objects.filter(
                    sku=item["sku"],
                    id_empresa=dev_locked.id_empresa,
                    activo=True,
                ).first()
            if prod is None or prod.tipo_producto == "SERVICIO":
                continue
            cant = _dec(item.get("cantidad"), _CERO).quantize(_Q4, rounding=ROUND_HALF_UP)
            if cant <= _CERO:
                continue
            try:
                mov = registrar_movimiento(
                    empresa=dev_locked.id_empresa,
                    fecha_hora_movimiento=ahora,
                    tipo_movimiento="ENTRADA",
                    producto=prod,
                    cantidad=cant,
                    almacen_destino=almacen_eff,
                    costo_unitario=prod.costo_promedio,
                    documento_origen_id=dev_locked.pk,
                    nombre_modelo_origen="despacho.DevolucionPuertaRuta",
                    usuario=usuario_inv,
                    observaciones=(f"Recepción en galpón devolución en puerta ruta {dev_locked.id_ruta.codigo}"),
                )
            except (ValueError, StockInsuficienteError) as exc:
                raise TMSError(f"Error ingresando stock en recepción de devolución: {exc}") from exc
            movimientos_ids.append(str(mov.pk))

    from apps.core.models import Usuarios

    dev_locked.estado = decision
    dev_locked.confirmada_por = usuario if isinstance(usuario, Usuarios) else None
    dev_locked.fecha_confirmacion = ahora
    if observaciones.strip():
        dev_locked.observaciones = (
            f"{dev_locked.observaciones}\n[GALPÓN] {observaciones.strip()}".strip()
            if dev_locked.observaciones
            else f"[GALPÓN] {observaciones.strip()}"
        )
    dev_locked.save(
        update_fields=[
            "estado",
            "confirmada_por",
            "fecha_confirmacion",
            "observaciones",
            "fecha_actualizacion",
        ]
    )
    return {
        "devolucion": dev_locked,
        "movimientos_inventario": movimientos_ids,
    }


def _construir_polilinea_haversine(puntos: list[tuple[Decimal, Decimal]]) -> dict[str, Any]:
    coords = [[float(lat), float(lng)] for lat, lng in puntos]
    dist_total = _CERO
    for idx in range(len(puntos) - 1):
        dist_total += distancia_haversine_km(
            puntos[idx][0],
            puntos[idx][1],
            puntos[idx + 1][0],
            puntos[idx + 1][1],
        )
    dist_q = dist_total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    dur_min = int(((dist_total / Decimal("35.0")) * Decimal("60")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return {
        "fuente": "HAVERSINE_FALLBACK",
        "coordenadas": coords,
        "distancia_km": float(dist_q),
        "duracion_min": dur_min,
    }


def obtener_geometria_mapa_ruta(
    ruta: RutaDespacho,
    *,
    usar_osrm: bool = False,
    osrm_base_url: str | None = None,
    forzar_recalculo: bool = False,
) -> dict[str, Any]:
    """Retorna paradas geolocalizadas, posición actual del vehículo y polilínea vial (OSRM con caché o Haversine).

    Seguridad:
    - Toda URL externa OSRM pasa obligatoriamente por ``validar_url_externa_segura(..., require_https=True)``
      y ``abrir_url_sin_redirects(..., timeout=4)``.
    - Si OSRM no está disponible o el entorno es offline/CI, hace fallback determinístico a Haversine.
    """
    paradas = list(
        ruta.paradas.filter(activo=True)
        .select_related(
            "id_despacho",
            "id_despacho__id_nota_venta",
            "id_despacho__id_nota_venta__id_cliente",
            "id_direccion_cliente",
            "id_direccion_cliente__id_cliente",
        )
        .prefetch_related("id_despacho__detalles__id_producto", "id_despacho__detalles__id_unidad_medida")
        .order_by("secuencia")
    )

    puntos: list[tuple[Decimal, Decimal]] = []
    origen_dict: dict[str, Any] | None = None
    if ruta.origen_lat is not None and ruta.origen_lng is not None:
        o_lat, o_lng = _validar_coord(ruta.origen_lat, ruta.origen_lng)
        puntos.append((o_lat, o_lng))
        origen_dict = {
            "latitud": float(o_lat),
            "longitud": float(o_lng),
            "nombre": ruta.id_almacen_origen.nombre_almacen if ruta.id_almacen_origen_id else "Almacén Origen",
        }

    paradas_mapa: list[dict[str, Any]] = []
    for p in paradas:
        info_cli = resolver_cliente_y_documentos_parada(p)
        emp_par = resumen_empaque_parada(p)
        lat_f: float | None = None
        lng_f: float | None = None
        if p.latitud is not None and p.longitud is not None:
            p_lat, p_lng = _validar_coord(p.latitud, p.longitud)
            puntos.append((p_lat, p_lng))
            lat_f, lng_f = float(p_lat), float(p_lng)
        paradas_mapa.append(
            {
                "id_parada": str(p.pk),
                "secuencia": p.secuencia,
                "estado": p.estado,
                "despacho_numero": p.id_despacho.numero_despacho,
                "cliente_nombre": info_cli["cliente_nombre"],
                "cliente_rif": info_cli["cliente_rif"],
                "documentos": info_cli["documentos"],
                "direccion_texto": p.direccion_texto,
                "latitud": lat_f,
                "longitud": lng_f,
                "etiqueta_empaque": emp_par["etiqueta_empaque"],
                "alerta_desviacion_gps_metros": (
                    str(p.alerta_desviacion_gps_metros) if p.alerta_desviacion_gps_metros is not None else None
                ),
            }
        )

    veh = ruta.id_vehiculo
    vehiculo_gps: dict[str, Any] | None = None
    if veh is not None and veh.latitud_actual is not None and veh.longitud_actual is not None:
        vehiculo_gps = {
            "id_vehiculo": str(veh.pk),
            "placa": veh.placa,
            "estado": veh.estado,
            "latitud": float(veh.latitud_actual),
            "longitud": float(veh.longitud_actual),
            "gps_actualizado_en": veh.gps_actualizado_en.isoformat() if veh.gps_actualizado_en else None,
        }

    # Si el caller especifica osrm_base_url explícitamente, validar anti-SSRF siempre (fail-closed).
    if osrm_base_url is not None:
        try:
            validar_url_externa_segura(osrm_base_url, require_https=True)
        except SSRFValidationError as exc:
            raise TMSError(f"URL de ruteo bloqueada por seguridad anti-SSRF: {exc}") from exc

    if len(puntos) < 2:
        geometria = {
            "fuente": "SIN_TRAMO",
            "coordenadas": [[float(la), float(ln)] for la, ln in puntos],
            "distancia_km": 0.0,
            "duracion_min": 0,
        }
    else:
        cache_key = hashlib.sha256(
            json.dumps(
                {
                    "mode": "osrm" if usar_osrm else "haversine",
                    "pts": [[round(float(la), 5), round(float(ln), 5)] for la, ln in puntos],
                },
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()
        cache_actual = ruta.geometria_ruta_cache if isinstance(ruta.geometria_ruta_cache, dict) else {}
        if not forzar_recalculo and cache_actual.get("key") == cache_key and cache_actual.get("geometria"):
            geometria = cache_actual["geometria"]
        elif usar_osrm:
            base_limpia = (osrm_base_url or OSRM_DEFAULT_URL).strip().rstrip("/")
            coords_qs = ";".join(f"{float(ln):.6f},{float(la):.6f}" for la, ln in puntos[:80])
            full_url = f"{base_limpia}/route/v1/driving/{coords_qs}?overview=full&geometries=geojson"
            geometria = None
            try:
                validar_url_externa_segura(full_url, require_https=True)
                req = Request(full_url, headers={"User-Agent": "OmniERP-TMS/1.0", "Accept": "application/json"})
                with abrir_url_sin_redirects(req, timeout=OSRM_TIMEOUT_SECONDS) as resp:
                    raw_bytes = resp.read(OSRM_MAX_BYTES + 1)
                if len(raw_bytes) <= OSRM_MAX_BYTES:
                    parsed = json.loads(raw_bytes.decode("utf-8"))
                    if isinstance(parsed, dict) and parsed.get("code") == "Ok" and parsed.get("routes"):
                        r0 = parsed["routes"][0]
                        raw_coords = r0.get("geometry", {}).get("coordinates") or []
                        if raw_coords:
                            geometria = {
                                "fuente": "OSRM",
                                "coordenadas": [[float(c[1]), float(c[0])] for c in raw_coords],
                                "distancia_km": round(float(r0.get("distance") or 0.0) / 1000.0, 2),
                                "duracion_min": int(round(float(r0.get("duration") or 0.0) / 60.0)),
                            }
            except SSRFValidationError as exc:
                if osrm_base_url is not None:
                    raise TMSError(f"URL de ruteo bloqueada por seguridad anti-SSRF: {exc}") from exc
                geometria = None
            except (URLError, TimeoutError, OSError, ValueError, KeyError, TypeError):
                geometria = None

            if geometria is None:
                geometria = _construir_polilinea_haversine(puntos)

            nuevo_cache = {"key": cache_key, "geometria": geometria}
            ruta.geometria_ruta_cache = nuevo_cache
            RutaDespacho.objects.filter(pk=ruta.pk).update(geometria_ruta_cache=nuevo_cache)
        else:
            geometria = _construir_polilinea_haversine(puntos)

    return {
        "id_ruta": str(ruta.pk),
        "codigo": ruta.codigo,
        "estado": ruta.estado,
        "origen": origen_dict,
        "vehiculo": vehiculo_gps,
        "paradas": paradas_mapa,
        "paradas_agrupadas_por_cliente": agrupar_paradas_por_cliente(ruta),
        "polilinea": geometria,
    }


@transaction.atomic
def solicitar_delivery_externo_ruta(
    ruta: RutaDespacho,
    *,
    proveedor_codigo: str,
    destino_lat: Any,
    destino_lng: Any,
    direccion_destino: str,
    config: dict[str, str] | None = None,
    transport=None,
) -> dict[str, Any]:
    """Solicita una unidad externa (Uber Direct / Ridery / Yummy / Simulado) y vincula la ruta."""
    ruta_locked = RutaDespacho.objects.select_for_update(of=("self",)).get(pk=ruta.pk)
    if ruta_locked.estado in ("COMPLETADA", "CANCELADA"):
        raise TMSError(f"No se puede asignar delivery externo en estado {ruta_locked.estado}.")
    if ruta_locked.origen_lat is None or ruta_locked.origen_lng is None:
        raise TMSError("La ruta no posee coordenadas de origen para delivery externo.")

    d_lat, d_lng = _validar_coord(destino_lat, destino_lng)
    try:
        adapter = obtener_proveedor_delivery(proveedor_codigo, config=config, transport=transport)
        res = adapter.solicitar_entrega(
            referencia_ruta=ruta_locked.codigo,
            origen_lat=ruta_locked.origen_lat,
            origen_lng=ruta_locked.origen_lng,
            destino_lat=d_lat,
            destino_lng=d_lng,
            direccion_destino=direccion_destino,
            peso_kg=ruta_locked.peso_total_kg or Decimal("1.0000"),
        )
    except DeliveryExternoError as exc:
        raise TMSError(str(exc)) from exc

    ruta_locked.proveedor_delivery_externo = res["proveedor"]
    ruta_locked.referencia_delivery_externo = res["referencia_externa"]
    ruta_locked.tracking_url_externo = res.get("tracking_url", "")
    ruta_locked.save(
        update_fields=[
            "proveedor_delivery_externo",
            "referencia_delivery_externo",
            "tracking_url_externo",
            "fecha_actualizacion",
        ]
    )
    return res


def consultar_tracking_delivery_ruta(
    ruta: RutaDespacho,
    *,
    config: dict[str, str] | None = None,
    transport=None,
) -> dict[str, Any]:
    """Consulta el estado del envío en vivo con el proveedor externo asignado."""
    if not ruta.referencia_delivery_externo or ruta.proveedor_delivery_externo == "PROPIO":
        raise TMSError("La ruta no tiene un envío con proveedor externo asignado.")
    try:
        adapter = obtener_proveedor_delivery(ruta.proveedor_delivery_externo, config=config, transport=transport)
        return adapter.consultar_tracking(referencia_externa=ruta.referencia_delivery_externo)
    except DeliveryExternoError as exc:
        raise TMSError(str(exc)) from exc


@transaction.atomic
def emitir_guia_despacho_seniat(
    ruta: RutaDespacho,
    *,
    proveedor: str = "SIMULADO",
) -> dict[str, Any]:
    """Emite la Guía de Despacho Digital SENIAT (Providencia 000102) desde la ruta."""
    from apps.localizacion_ve.imprenta_digital import ImprentaDigitalError, emitir_en_imprenta_digital

    ruta_locked = RutaDespacho.objects.select_for_update(of=("self",)).get(pk=ruta.pk)
    if ruta_locked.id_guia_imprenta_digital is not None:
        raise TMSError(
            f"La ruta {ruta_locked.codigo} ya tiene Guía de Despacho SENIAT emitida "
            f"(control: {ruta_locked.guia_numero_control})."
        )
    paradas = list(ruta_locked.paradas.select_related("id_despacho").order_by("secuencia"))
    if not paradas:
        raise TMSError("La ruta no posee paradas para emitir Guía de Despacho.")

    payload = {
        "ruta_codigo": ruta_locked.codigo,
        "fecha_ruta": ruta_locked.fecha_ruta.isoformat(),
        "vehiculo_placa": ruta_locked.id_vehiculo.placa if ruta_locked.id_vehiculo else "",
        "conductor_nombre": ruta_locked.id_conductor.nombre_completo if ruta_locked.id_conductor else "",
        "despachos": [p.id_despacho.numero_despacho for p in paradas],
    }
    try:
        doc = emitir_en_imprenta_digital(
            empresa=ruta_locked.id_empresa,
            tipo_documento="GUIA_DESPACHO",
            referencia_documento=ruta_locked.codigo,
            payload=payload,
            proveedor_override=proveedor,
        )
    except ImprentaDigitalError as exc:
        raise TMSError(str(exc)) from exc

    ruta_locked.id_guia_imprenta_digital = doc.id_emision
    ruta_locked.guia_numero_control = doc.numero_control_asignado
    ruta_locked.save(update_fields=["id_guia_imprenta_digital", "guia_numero_control", "fecha_actualizacion"])

    return {
        "id_emision": str(doc.id_emision),
        "numero_control": doc.numero_control_asignado,
        "codigo_validacion": doc.codigo_validacion,
        "url_verificacion": doc.url_verificacion,
        "proveedor": doc.proveedor,
    }


def generar_payload_tracking_whatsapp(parada: ParadaEntrega, base_url: str = "") -> dict[str, Any]:
    """Construye el link público y mensaje listo para WhatsApp del cliente."""
    limpio_base = (base_url or "").strip().rstrip("/")
    if limpio_base and not limpio_base.startswith(("https://", "http://")):
        raise TMSError("La 'base_url' de tracking debe iniciar con http:// o https://.")
    ruta_rel = f"/api/despacho/tracking/{parada.token_tracking}/"
    tracking_url = f"{limpio_base}{ruta_rel}" if limpio_base else ruta_rel
    mensaje = (
        f"Hola! Tu despacho {parada.id_despacho.numero_despacho} va en la parada #{parada.secuencia} "
        f"(estado: {parada.get_estado_display()}). Sigue el recorrido aquí: {tracking_url}"
    )
    return {
        "parada_id": str(parada.pk),
        "token_tracking": str(parada.token_tracking),
        "tracking_url": tracking_url,
        "whatsapp_deeplink": f"https://wa.me/?text={quote(mensaje)}",
        "mensaje": mensaje,
    }


def torre_control_tms(empresa) -> dict[str, Any]:
    """Snapshot de Torre de Control logística para mapa en vivo y KPIs de entrega."""
    rutas_activas = list(
        RutaDespacho.objects.filter(id_empresa=empresa, estado__in=("PLANIFICADA", "EN_CURSO"), activo=True)
        .select_related("id_vehiculo", "id_conductor", "id_zona")
        .prefetch_related("paradas__id_despacho")
    )
    vehiculos = list(Vehiculo.objects.filter(id_empresa=empresa, activo=True).order_by("placa"))

    return {
        "kpis": {
            "rutas_planificadas": sum(1 for r in rutas_activas if r.estado == "PLANIFICADA"),
            "rutas_en_curso": sum(1 for r in rutas_activas if r.estado == "EN_CURSO"),
            "vehiculos_disponibles": sum(1 for v in vehiculos if v.estado == "DISPONIBLE"),
            "vehiculos_en_ruta": sum(1 for v in vehiculos if v.estado == "EN_RUTA"),
            "paradas_pendientes": sum(
                r.paradas.filter(estado__in=("PENDIENTE", "EN_CAMINO")).count() for r in rutas_activas
            ),
        },
        "vehiculos": [
            {
                "id_vehiculo": str(v.pk),
                "placa": v.placa,
                "marca_modelo": v.marca_modelo,
                "estado": v.estado,
                "latitud_actual": str(v.latitud_actual) if v.latitud_actual is not None else None,
                "longitud_actual": str(v.longitud_actual) if v.longitud_actual is not None else None,
                "gps_actualizado_en": v.gps_actualizado_en.isoformat() if v.gps_actualizado_en else None,
            }
            for v in vehiculos
        ],
        "rutas": [
            {
                "id_ruta": str(r.pk),
                "codigo": r.codigo,
                "estado": r.estado,
                "origen_lat": str(r.origen_lat) if r.origen_lat is not None else None,
                "origen_lng": str(r.origen_lng) if r.origen_lng is not None else None,
                "vehiculo": r.id_vehiculo.placa if r.id_vehiculo else None,
                "conductor": r.id_conductor.nombre_completo if r.id_conductor else None,
                "distancia_estimada_km": str(r.distancia_estimada_km),
                "duracion_estimada_min": r.duracion_estimada_min,
                "proveedor_delivery_externo": r.proveedor_delivery_externo,
                "guia_numero_control": r.guia_numero_control,
                "alertas_cumplimiento": r.alertas_cumplimiento or [],
                "paradas": [
                    {
                        "id_parada": str(p.pk),
                        "secuencia": p.secuencia,
                        "estado": p.estado,
                        "despacho": p.id_despacho.numero_despacho,
                        "direccion_texto": p.direccion_texto,
                        "latitud": str(p.latitud) if p.latitud is not None else None,
                        "longitud": str(p.longitud) if p.longitud is not None else None,
                        "eta_estimada": p.eta_estimada.isoformat() if p.eta_estimada else None,
                    }
                    for p in r.paradas.all()
                ],
            }
            for r in rutas_activas
        ],
    }
