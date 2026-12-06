"""Tests de idempotencia para endpoints de inventario offline-first (Plan 11 — Ola 4)."""

from decimal import Decimal
import uuid

import pytest
from rest_framework.test import APIClient

from apps.almacenes.models import Almacen
from apps.inventario.models import CategoriaProducto, MovimientoInventario, Producto, StockActual, UnidadMedida


pytestmark = pytest.mark.django_db


@pytest.fixture
def inv_setup(empresa_a, moneda_usd):
    cat = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Offline Cat")
    um = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="Unidad", abreviatura="UND", tipo="UNIDAD")
    alm = Almacen.objects.create(id_empresa=empresa_a, nombre_almacen="Almacén Ola4", codigo_almacen="OLA4-A1")
    prod = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Filtro Offline",
        sku="SKU-OLA4-01",
        codigo_barras="7590000001111",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
    )
    return {"almacen": alm, "producto": prod}


@pytest.fixture
def inv_setup_b(empresa_b, moneda_usd):
    cat = CategoriaProducto.objects.create(id_empresa=empresa_b, nombre_categoria="Offline Cat B")
    um = UnidadMedida.objects.create(id_empresa=empresa_b, nombre="Unidad B", abreviatura="UND", tipo="UNIDAD")
    alm = Almacen.objects.create(id_empresa=empresa_b, nombre_almacen="Almacén Ola4 B", codigo_almacen="OLA4-B1")
    prod = Producto.objects.create(
        id_empresa=empresa_b,
        nombre_producto="Filtro Offline B",
        sku="SKU-OLA4-B1",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
    )
    return {"almacen": alm, "producto": prod}


def test_movimiento_inventario_idempotente_reintento_y_conflicto_payload(
    user_a, user_b, empresa_a, empresa_b, inv_setup, inv_setup_b
):
    client_a = APIClient()
    client_a.force_authenticate(user=user_a)
    client_b = APIClient()
    client_b.force_authenticate(user=user_b)

    key = str(uuid.uuid4())
    payload = {
        "id_empresa": str(empresa_a.pk),
        "fecha_hora_movimiento": "2026-06-15T10:00:00Z",
        "tipo_movimiento": "AJUSTE",
        "id_producto": str(inv_setup["producto"].pk),
        "cantidad": "12.0000",
        "id_almacen_destino": str(inv_setup["almacen"].pk),
        "ambito": "FISCAL",
    }

    r1 = client_a.post("/api/inventario/movimientos-inventario/", payload, format="json", HTTP_IDEMPOTENCY_KEY=key)
    assert r1.status_code == 201, r1.data

    # Reintento con la misma Idempotency-Key y mismo payload → reproduce 201 sin duplicar stock
    r2 = client_a.post("/api/inventario/movimientos-inventario/", payload, format="json", HTTP_IDEMPOTENCY_KEY=key)
    assert r2.status_code == 201
    assert r2.data["id_movimiento_inventario"] == r1.data["id_movimiento_inventario"]
    assert MovimientoInventario.objects.filter(id_empresa=empresa_a).count() == 1
    stock = StockActual.objects.get(id_producto=inv_setup["producto"], id_almacen=inv_setup["almacen"])
    assert stock.cantidad_disponible == Decimal("12.0000")

    # Misma clave con payload distinto → 422
    payload_diff = {**payload, "cantidad": "5.0000"}
    r_422 = client_a.post(
        "/api/inventario/movimientos-inventario/", payload_diff, format="json", HTTP_IDEMPOTENCY_KEY=key
    )
    assert r_422.status_code == 422

    # Aislamiento por empresa: empresa_b puede usar exactamente la misma clave sin colisión
    payload_b = {
        "id_empresa": str(empresa_b.pk),
        "fecha_hora_movimiento": "2026-06-15T10:00:00Z",
        "tipo_movimiento": "AJUSTE",
        "id_producto": str(inv_setup_b["producto"].pk),
        "cantidad": "3.0000",
        "id_almacen_destino": str(inv_setup_b["almacen"].pk),
        "ambito": "FISCAL",
    }
    r_b = client_b.post("/api/inventario/movimientos-inventario/", payload_b, format="json", HTTP_IDEMPOTENCY_KEY=key)
    assert r_b.status_code == 201, r_b.data
    stock_b = StockActual.objects.get(id_producto=inv_setup_b["producto"], id_almacen=inv_setup_b["almacen"])
    assert stock_b.cantidad_disponible == Decimal("3.0000")


def test_conteo_escanear_idempotente_no_duplica_incremental(user_a, empresa_a, inv_setup):
    client = APIClient()
    client.force_authenticate(user=user_a)

    r_cre = client.post(
        "/api/inventario/conteos-inventario/",
        {
            "id_almacen": str(inv_setup["almacen"].pk),
            "tipo_conteo": "CICLICO",
            "ambito": "GERENCIAL",
            "items": [{"producto": str(inv_setup["producto"].pk)}],
        },
        format="json",
    )
    assert r_cre.status_code == 201, r_cre.data
    conteo_id = r_cre.data["id_conteo"]

    key = str(uuid.uuid4())
    scan_payload = {
        "codigo": "7590000001111",
        "cantidad": "4.0000",
        "modo": "INCREMENTAL",
    }
    r1 = client.post(
        f"/api/inventario/conteos-inventario/{conteo_id}/escanear/",
        scan_payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    assert r1.status_code == 200, r1.data
    assert Decimal(r1.data["cantidad_contada"]) == Decimal("4.0000")

    # Reintento offline con la misma Idempotency-Key en modo INCREMENTAL: NO suma 4+4=8, queda en 4
    r2 = client.post(
        f"/api/inventario/conteos-inventario/{conteo_id}/escanear/",
        scan_payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    assert r2.status_code == 200
    assert Decimal(r2.data["cantidad_contada"]) == Decimal("4.0000")

    # Misma clave con cantidad distinta → 422
    r_422 = client.post(
        f"/api/inventario/conteos-inventario/{conteo_id}/escanear/",
        {**scan_payload, "cantidad": "9.0000"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    assert r_422.status_code == 422
