"""
Pruebas API e integración PR-10.3:
- Ajuste inicial con lotes/vencimientos (entrada/salida) vía /movimientos-inventario/
- Búsqueda por código de barras y SKU vía /productos/buscar-barcode/
- Flujo completo RequisicionInterna (/requisiciones-internas/: crear, editar, aprobar, despachar, cancelar)
- Recepción OperacionInventario con numero_lote, fechas y seriales_json
- Recepción OC (/compras/recepciones-mercancia/recepcionar/) con lote/seriales y cierre automático
- Aislamiento multi-tenant R-CODE-1 y validaciones borde
"""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone


@pytest.fixture
def entorno_inv(db, empresa_a, user_a, moneda_usd):
    from apps.almacenes.models import Almacen
    from apps.core.models import Departamento
    from apps.inventario.models import (
        CategoriaProducto,
        PasoOperacion,
        Producto,
        UnidadMedida,
    )
    from apps.proveedores.models import Proveedor

    almacen = Almacen.objects.create(
        id_empresa=empresa_a,
        nombre_almacen="Almacén Principal PR103",
        codigo_almacen="ALM-PR103",
    )
    PasoOperacion.objects.create(
        id_empresa=empresa_a,
        id_almacen=almacen,
        tipo_operacion="RECEPCION",
        nombre_paso="Control de Calidad y Lote",
        secuencia=1,
    )
    depto = Departamento.objects.create(id_empresa=empresa_a, nombre_departamento="Taller")
    cat = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Lubricantes PR103")
    unidad = UnidadMedida.objects.create(
        id_empresa=empresa_a,
        nombre="Galón",
        abreviatura="GAL103",
        tipo="VOLUMEN",
    )
    prod = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Aceite Full Lote",
        sku="SKU-LOTE-103",
        codigo_barras="7590001031031",
        id_categoria=cat,
        id_unidad_medida_base=unidad,
        id_moneda_precio=moneda_usd,
        maneja_lotes=True,
        maneja_seriales=True,
        estrategia_salida="FEFO",
        costo_promedio=Decimal("10.00"),
        precio_venta_sugerido=Decimal("22.00"),
        es_vendible=True,
        es_comprable=True,
    )
    prod_interno = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Guantes Consumo Interno",
        sku="SKU-INT-103",
        id_categoria=cat,
        id_unidad_medida_base=unidad,
        id_moneda_precio=moneda_usd,
        es_vendible=False,
        es_comprable=True,
        costo_promedio=Decimal("4.00"),
    )
    proveedor = Proveedor.objects.create(
        id_empresa=empresa_a,
        razon_social="Suplidora Norte PR103",
        rif="J-40999103-2",
    )
    return {
        "empresa": empresa_a,
        "almacen": almacen,
        "depto": depto,
        "producto": prod,
        "producto_interno": prod_interno,
        "proveedor": proveedor,
        "moneda": moneda_usd,
        "user": user_a,
    }


class TestPR103InventarioEscanerYLotes:
    def test_ajuste_inicial_con_lote_y_buscar_barcode(self, client_a, client_b, empresa_b, entorno_inv):
        from apps.inventario.models import LoteProducto, StockActual

        almacen = entorno_inv["almacen"]
        prod = entorno_inv["producto"]
        empresa = entorno_inv["empresa"]
        hoy = date.today()

        # Fecha vencimiento < fabricacion -> 400
        resp_bad = client_a.post(
            "/api/inventario/movimientos-inventario/",
            {
                "id_empresa": str(empresa.pk),
                "id_producto": str(prod.pk),
                "id_almacen_destino": str(almacen.pk),
                "tipo_movimiento": "AJUSTE",
                "cantidad": "5.0000",
                "fecha_hora_movimiento": timezone.now().isoformat(),
                "numero_lote": "LOT-BAD",
                "fecha_fabricacion": str(hoy),
                "fecha_vencimiento": str(hoy - timedelta(days=5)),
                "ambito": "FISCAL",
            },
            format="json",
        )
        assert resp_bad.status_code == 400

        # Entrada inicial positiva con lote y vencimiento
        resp_in = client_a.post(
            "/api/inventario/movimientos-inventario/",
            {
                "id_empresa": str(empresa.pk),
                "id_producto": str(prod.pk),
                "id_almacen_destino": str(almacen.pk),
                "tipo_movimiento": "AJUSTE",
                "cantidad": "12.0000",
                "costo_unitario_movimiento": "10.0000",
                "fecha_hora_movimiento": timezone.now().isoformat(),
                "numero_lote": "LOT-PR103-A",
                "fecha_fabricacion": str(hoy - timedelta(days=2)),
                "fecha_vencimiento": str(hoy + timedelta(days=180)),
                "observaciones": "Stock inicial Día 1",
                "ambito": "GERENCIAL",
            },
            format="json",
        )
        assert resp_in.status_code == 201, resp_in.json()
        assert LoteProducto.objects.filter(
            id_empresa=empresa, id_producto=prod, numero_lote="LOT-PR103-A", cantidad_disponible=Decimal("12.0000")
        ).exists()

        # Ajuste negativo via id_almacen_destino
        resp_out = client_a.post(
            "/api/inventario/movimientos-inventario/",
            {
                "id_empresa": str(empresa.pk),
                "id_producto": str(prod.pk),
                "id_almacen_destino": str(almacen.pk),
                "tipo_movimiento": "AJUSTE",
                "cantidad": "-2.0000",
                "fecha_hora_movimiento": timezone.now().isoformat(),
                "numero_lote": "LOT-PR103-A",
                "observaciones": "Merma conteo",
                "ambito": "GERENCIAL",
            },
            format="json",
        )
        assert resp_out.status_code == 201, resp_out.json()
        stock = StockActual.objects.get(id_empresa=empresa, id_producto=prod, id_almacen=almacen)
        assert stock.cantidad_disponible == Decimal("10.0000")

        # Buscar por codigo_barras y SKU + 404 + R-CODE-1
        r_bc = client_a.get(f"/api/inventario/productos/buscar-barcode/?codigo={prod.codigo_barras}")
        assert r_bc.status_code == 200
        assert r_bc.json()["id_producto"] == str(prod.pk)

        r_sku = client_a.get(f"/api/inventario/productos/buscar-barcode/?codigo={prod.sku}")
        assert r_sku.status_code == 200
        assert r_sku.json()["id_producto"] == str(prod.pk)

        assert client_a.get("/api/inventario/productos/buscar-barcode/?codigo=NO-EXISTE").status_code == 404
        assert (
            client_b.get(f"/api/inventario/productos/buscar-barcode/?codigo={prod.codigo_barras}").status_code == 404
        )

    def test_requisicion_interna_ciclo_completo_y_rcode1(self, client_a, client_b, empresa_b, entorno_inv):
        from apps.almacenes.models import Almacen
        from apps.core.models import Departamento
        from apps.inventario.models import StockActual, VarianteProducto

        almacen = entorno_inv["almacen"]
        depto = entorno_inv["depto"]
        prod_int = entorno_inv["producto_interno"]
        empresa = entorno_inv["empresa"]

        StockActual.objects.create(
            id_empresa=empresa,
            id_producto=prod_int,
            id_almacen=almacen,
            cantidad_disponible=Decimal("15.0000"),
        )

        # Validaciones de creación
        assert (
            client_a.post(
                "/api/inventario/requisiciones-internas/",
                {"id_almacen_origen": str(almacen.pk), "detalles": []},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/inventario/requisiciones-internas/",
                {
                    "id_almacen_origen": str(almacen.pk),
                    "detalles": [{"id_producto": str(prod_int.pk), "cantidad_solicitada": "0"}],
                },
                format="json",
            ).status_code
            == 400
        )
        # Producto duplicado y variante ajena al producto -> 400
        assert (
            client_a.post(
                "/api/inventario/requisiciones-internas/",
                {
                    "id_almacen_origen": str(almacen.pk),
                    "detalles": [
                        {"id_producto": str(prod_int.pk), "cantidad_solicitada": "1"},
                        {"id_producto": str(prod_int.pk), "cantidad_solicitada": "2"},
                    ],
                },
                format="json",
            ).status_code
            == 400
        )
        var_otro = VarianteProducto.objects.create(id_producto=entorno_inv["producto"], codigo_variante="VAR-OTHER")
        assert (
            client_a.post(
                "/api/inventario/requisiciones-internas/",
                {
                    "id_almacen_origen": str(almacen.pk),
                    "detalles": [
                        {
                            "id_producto": str(prod_int.pk),
                            "id_variante": str(var_otro.pk),
                            "cantidad_solicitada": "1",
                        }
                    ],
                },
                format="json",
            ).status_code
            == 400
        )

        # R-CODE-1: almacen o departamento de empresa_b rechazado
        alm_b = Almacen.objects.create(id_empresa=empresa_b, nombre_almacen="Alm B", codigo_almacen="AB-103")
        depto_b = Departamento.objects.create(id_empresa=empresa_b, nombre_departamento="Taller B")
        assert (
            client_a.post(
                "/api/inventario/requisiciones-internas/",
                {
                    "id_almacen_origen": str(alm_b.pk),
                    "detalles": [{"id_producto": str(prod_int.pk), "cantidad_solicitada": "2"}],
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/inventario/requisiciones-internas/",
                {
                    "id_almacen_origen": str(almacen.pk),
                    "id_departamento_destino": str(depto_b.pk),
                    "detalles": [{"id_producto": str(prod_int.pk), "cantidad_solicitada": "2"}],
                },
                format="json",
            ).status_code
            == 400
        )

        # Crear requisicion con auto-numeracion REQ-000001
        r_create = client_a.post(
            "/api/inventario/requisiciones-internas/",
            {
                "id_almacen_origen": str(almacen.pk),
                "id_departamento_destino": str(depto.pk),
                "observaciones": "Dotación taller",
                "detalles": [{"id_producto": str(prod_int.pk), "cantidad_solicitada": "5.0000"}],
            },
            format="json",
        )
        assert r_create.status_code == 201, r_create.json()
        req_id = r_create.json()["id_requisicion"]
        assert r_create.json()["numero_requisicion"].startswith("REQ-")
        assert r_create.json()["estado"] == "BORRADOR"

        # Filtro ?estado=, ?id_almacen_origen=, ?id_departamento_destino= funciona realmente
        r_f_borr = client_a.get(
            f"/api/inventario/requisiciones-internas/?estado=BORRADOR"
            f"&id_almacen_origen={almacen.pk}&id_departamento_destino={depto.pk}"
        )
        assert r_f_borr.status_code == 200
        assert any(r["id_requisicion"] == req_id for r in r_f_borr.json()["results"])
        r_f_aprob = client_a.get("/api/inventario/requisiciones-internas/?estado=APROBADA")
        assert r_f_aprob.status_code == 200
        assert not any(r["id_requisicion"] == req_id for r in r_f_aprob.json()["results"])
        assert client_a.get("/api/inventario/requisiciones-internas/?estado=INVALIDO").status_code == 400

        # Número explícito en creación
        r_explicit = client_a.post(
            "/api/inventario/requisiciones-internas/",
            {
                "numero_requisicion": "REQ-EXPLICITO-01",
                "id_almacen_origen": str(almacen.pk),
                "detalles": [{"id_producto": str(prod_int.pk), "cantidad_solicitada": "1.0000"}],
            },
            format="json",
        )
        assert r_explicit.status_code == 201
        assert r_explicit.json()["numero_requisicion"] == "REQ-EXPLICITO-01"

        # No se puede despachar en BORRADOR ni PATCH detalles vacío
        assert (
            client_a.post(f"/api/inventario/requisiciones-internas/{req_id}/despachar/", {}, format="json").status_code
            == 400
        )
        assert (
            client_a.patch(
                f"/api/inventario/requisiciones-internas/{req_id}/",
                {"detalles": []},
                format="json",
            ).status_code
            == 400
        )

        # Editar detalles en BORRADOR
        r_patch = client_a.patch(
            f"/api/inventario/requisiciones-internas/{req_id}/",
            {"detalles": [{"id_producto": str(prod_int.pk), "cantidad_solicitada": "4.0000"}]},
            format="json",
        )
        assert r_patch.status_code == 200
        assert Decimal(r_patch.json()["detalles"][0]["cantidad_solicitada"]) == Decimal("4")

        # R-CODE-1: client_b no ve ni aprueba req de empresa_a
        assert client_b.get(f"/api/inventario/requisiciones-internas/{req_id}/").status_code == 404
        assert (
            client_b.post(f"/api/inventario/requisiciones-internas/{req_id}/aprobar/", {}, format="json").status_code
            == 404
        )

        # Aprobar -> APROBADA; re-aprobar devuelve 400
        r_ap = client_a.post(f"/api/inventario/requisiciones-internas/{req_id}/aprobar/", {}, format="json")
        assert r_ap.status_code == 200
        assert r_ap.json()["estado"] == "APROBADA"
        assert (
            client_a.post(f"/api/inventario/requisiciones-internas/{req_id}/aprobar/", {}, format="json").status_code
            == 400
        )

        # Ya aprobada, PATCH detalles debe fallar con 400
        assert (
            client_a.patch(
                f"/api/inventario/requisiciones-internas/{req_id}/",
                {"detalles": [{"id_producto": str(prod_int.pk), "cantidad_solicitada": "2"}]},
                format="json",
            ).status_code
            == 400
        )

        # Despachar -> DESPACHADA y descuenta stock 15 - 4 = 11
        r_desp = client_a.post(f"/api/inventario/requisiciones-internas/{req_id}/despachar/", {}, format="json")
        assert r_desp.status_code == 200, r_desp.json()
        assert r_desp.json()["estado"] == "DESPACHADA"
        assert Decimal(r_desp.json()["detalles"][0]["cantidad_despachada"]) == Decimal("4")

        stock = StockActual.objects.get(id_empresa=empresa, id_producto=prod_int, id_almacen=almacen)
        assert stock.cantidad_disponible == Decimal("11.0000")

        # No se puede cancelar una DESPACHADA
        assert (
            client_a.post(f"/api/inventario/requisiciones-internas/{req_id}/cancelar/", {}, format="json").status_code
            == 400
        )

        # Crear segunda requisición y cancelarla
        r_req2 = client_a.post(
            "/api/inventario/requisiciones-internas/",
            {
                "id_almacen_origen": str(almacen.pk),
                "detalles": [{"id_producto": str(prod_int.pk), "cantidad_solicitada": "1"}],
            },
            format="json",
        )
        req2_id = r_req2.json()["id_requisicion"]
        r_cancel = client_a.post(f"/api/inventario/requisiciones-internas/{req2_id}/cancelar/", {}, format="json")
        assert r_cancel.status_code == 200
        assert r_cancel.json()["estado"] == "CANCELADA"

    def test_operacion_recepcion_lote_vencimiento_y_seriales(self, client_a, entorno_inv):
        from apps.inventario.models import LoteProducto, MovimientoInventario
        from apps.inventario.operaciones import OperacionError, crear_operacion

        almacen = entorno_inv["almacen"]
        prod = entorno_inv["producto"]
        empresa = entorno_inv["empresa"]
        hoy = date.today()

        # Vencimiento < fabricacion y seriales duplicados -> 400
        assert (
            client_a.post(
                "/api/inventario/recepciones/",
                {
                    "almacen": str(almacen.pk),
                    "origen_tipo": "PURCHASE",
                    "lineas": [
                        {
                            "producto": str(prod.pk),
                            "cantidad": "2",
                            "costo_unitario": "10.00",
                            "fecha_fabricacion": str(hoy),
                            "fecha_vencimiento": str(hoy - timedelta(days=2)),
                        }
                    ],
                },
                format="json",
            ).status_code
            == 400
        )
        with pytest.raises(OperacionError):
            crear_operacion(
                empresa=empresa,
                almacen=almacen,
                tipo_operacion="RECEPCION",
                origen_tipo="PURCHASE",
                usuario=entorno_inv["user"],
                lineas=[
                    {
                        "producto": prod,
                        "cantidad": Decimal("1"),
                        "fecha_fabricacion": hoy,
                        "fecha_vencimiento": hoy - timedelta(days=1),
                    }
                ],
            )
        with pytest.raises(OperacionError):
            crear_operacion(
                empresa=empresa,
                almacen=almacen,
                tipo_operacion="RECEPCION",
                origen_tipo="PURCHASE",
                usuario=entorno_inv["user"],
                lineas=[{"producto": prod, "cantidad": Decimal("1"), "seriales_json": ["S1", "S1"]}],
            )

        # Seriales duplicados -> 400
        assert (
            client_a.post(
                "/api/inventario/recepciones/",
                {
                    "almacen": str(almacen.pk),
                    "origen_tipo": "PURCHASE",
                    "lineas": [
                        {
                            "producto": str(prod.pk),
                            "cantidad": "2",
                            "costo_unitario": "10.00",
                            "numero_lote": "LOT-OP-1",
                            "seriales_json": ["SER-1", "SER-1"],
                        }
                    ],
                },
                format="json",
            ).status_code
            == 400
        )

        r_op = client_a.post(
            "/api/inventario/recepciones/",
            {
                "almacen": str(almacen.pk),
                "origen_tipo": "PURCHASE",
                "lineas": [
                    {
                        "producto": str(prod.pk),
                        "cantidad": "3",
                        "costo_unitario": "11.00",
                        "numero_lote": "LOT-OP-3",
                        "fecha_fabricacion": str(hoy - timedelta(days=1)),
                        "fecha_vencimiento": str(hoy + timedelta(days=90)),
                        "seriales_json": ["SER-101", "SER-102", "SER-103"],
                    }
                ],
            },
            format="json",
        )
        assert r_op.status_code == 201, r_op.json()
        op_data = r_op.json()
        assert op_data["lineas"][0]["numero_lote"] == "LOT-OP-3"
        assert op_data["lineas"][0]["seriales_json"] == ["SER-101", "SER-102", "SER-103"]

        paso_id = op_data["pasos"][0]["id_operacion_paso"]
        r_conf = client_a.post(
            f"/api/inventario/recepciones/{op_data['id_operacion']}/step/{paso_id}/confirm/",
            {},
            format="json",
        )
        assert r_conf.status_code == 200, r_conf.json()
        assert r_conf.json()["estado"] == "COMPLETADA"

        assert LoteProducto.objects.filter(
            id_empresa=empresa, id_producto=prod, numero_lote="LOT-OP-3", cantidad_disponible=Decimal("3.0000")
        ).exists()
        mov = MovimientoInventario.objects.filter(
            id_empresa=empresa, id_producto=prod, id_documento_origen=op_data["id_operacion"]
        ).first()
        assert mov is not None
        assert "SER-101, SER-102, SER-103" in (mov.observaciones or "")

    def test_compras_recepcion_con_lote_y_cierre_automatico_oc(self, client_a, entorno_inv):
        from apps.compras.models import DetalleOrdenCompra, OrdenCompra
        from apps.inventario.models import LoteProducto, StockActual

        almacen = entorno_inv["almacen"]
        prod = entorno_inv["producto"]
        empresa = entorno_inv["empresa"]
        proveedor = entorno_inv["proveedor"]
        hoy = date.today()

        oc = OrdenCompra.objects.create(
            id_empresa=empresa,
            id_proveedor=proveedor,
            numero_orden="OC-PR103-01",
            fecha_orden=hoy,
            estado="APROBADA",
            ambito="GERENCIAL",
        )
        DetalleOrdenCompra.objects.create(
            id_orden_compra=oc,
            id_producto=prod,
            cantidad=Decimal("10.0000"),
            precio_unitario=Decimal("10.0000"),
            subtotal=Decimal("100.0000"),
        )

        # UUID inválido -> 400 (no 500), fecha inválida y vencimiento < fabricacion -> 400
        assert (
            client_a.post(
                "/api/compras/recepciones-mercancia/recepcionar/",
                {
                    "orden_compra_id": "no-es-uuid",
                    "almacen_id": str(almacen.pk),
                    "items": [{"producto_id": str(prod.pk), "cantidad": "5", "costo_unitario": "10.00"}],
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/compras/recepciones-mercancia/recepcionar/",
                {
                    "orden_compra_id": "00000000-0000-0000-0000-000000000000",
                    "almacen_id": str(almacen.pk),
                    "items": [{"producto_id": str(prod.pk), "cantidad": "5", "costo_unitario": "10.00"}],
                },
                format="json",
            ).status_code
            == 404
        )
        assert (
            client_a.post(
                "/api/compras/recepciones-mercancia/recepcionar/",
                {
                    "orden_compra_id": str(oc.pk),
                    "almacen_id": str(almacen.pk),
                    "items": [{"producto_id": "00000000-0000-0000-0000-000000000000", "cantidad": "1"}],
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/compras/recepciones-mercancia/recepcionar/",
                {
                    "orden_compra_id": str(oc.pk),
                    "almacen_id": str(almacen.pk),
                    "items": [
                        {
                            "producto_id": str(prod.pk),
                            "cantidad": "1",
                            "fecha_fabricacion": "no-es-fecha",
                        }
                    ],
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/compras/recepciones-mercancia/recepcionar/",
                {
                    "orden_compra_id": str(oc.pk),
                    "almacen_id": str(almacen.pk),
                    "items": [
                        {
                            "producto_id": str(prod.pk),
                            "cantidad": "1",
                            "fecha_fabricacion": str(hoy),
                            "fecha_vencimiento": str(hoy - timedelta(days=3)),
                        }
                    ],
                },
                format="json",
            ).status_code
            == 400
        )

        # 1) Validaciones de fecha/cantidad/seriales en compras
        for bad_item in (
            {"producto_id": str(prod.pk), "cantidad": None, "costo_unitario": "10.00"},
            {"producto_id": str(prod.pk), "cantidad": "1", "costo_unitario": None},
            {"producto_id": str(prod.pk), "cantidad": "abc", "costo_unitario": "10.00"},
            {"producto_id": str(prod.pk), "cantidad": "0", "costo_unitario": "10.00"},
            {"producto_id": str(prod.pk), "cantidad": "1", "costo_unitario": "-5.00"},
            {"producto_id": str(prod.pk), "cantidad": "1", "costo_unitario": "10.00", "seriales": "SN-1"},
            {"producto_id": str(prod.pk), "cantidad": "1", "costo_unitario": "10.00", "seriales": ["SN-1", "SN-1"]},
            {"producto_id": str(prod.pk), "cantidad": "1", "fecha_fabricacion": "2026-12-01xyz"},
        ):
            assert (
                client_a.post(
                    "/api/compras/recepciones-mercancia/recepcionar/",
                    {
                        "orden_compra_id": str(oc.pk),
                        "almacen_id": str(almacen.pk),
                        "items": [bad_item],
                    },
                    format="json",
                ).status_code
                == 400
            )

        # 2) Recepción parcial: 6 de 10 -> OC permanece APROBADA
        r_parcial = client_a.post(
            "/api/compras/recepciones-mercancia/recepcionar/",
            {
                "orden_compra_id": str(oc.pk),
                "almacen_id": str(almacen.pk),
                "items": [
                    {
                        "producto_id": str(prod.pk),
                        "cantidad": "6",
                        "costo_unitario": "10.00",
                        "numero_lote": "LOT-OC-1",
                        "fecha_fabricacion": str(hoy - timedelta(days=3)),
                        "fecha_vencimiento": str(hoy + timedelta(days=365)),
                        "seriales": ["SN-A1", "SN-A2"],
                    }
                ],
            },
            format="json",
        )
        assert r_parcial.status_code == 201, r_parcial.json()
        assert r_parcial.json()["orden_cerrada"] is False
        assert r_parcial.json()["orden_estado"] == "APROBADA"
        oc.refresh_from_db()
        assert oc.estado == "APROBADA"
        assert LoteProducto.objects.filter(id_empresa=empresa, id_producto=prod, numero_lote="LOT-OC-1").exists()

        # 3) Recepción completando los 4 restantes -> OC se cierra automáticamente (CERRADA)
        r_final = client_a.post(
            "/api/compras/recepciones-mercancia/recepcionar/",
            {
                "orden_compra_id": str(oc.pk),
                "almacen_id": str(almacen.pk),
                "items": [
                    {
                        "producto_id": str(prod.pk),
                        "cantidad": "4",
                        "costo_unitario": "10.00",
                        "numero_lote": "LOT-OC-2",
                    }
                ],
            },
            format="json",
        )
        assert r_final.status_code == 201, r_final.json()
        assert r_final.json()["orden_cerrada"] is True
        assert r_final.json()["orden_estado"] == "CERRADA"
        oc.refresh_from_db()
        assert oc.estado == "CERRADA"

        stock = StockActual.objects.get(id_empresa=empresa, id_producto=prod, id_almacen=almacen)
        assert stock.cantidad_disponible == Decimal("10.0000")

    def test_search_ventas_escaner_filtra_sin_falsos_positivos(self, client_a, entorno_inv):
        from apps.crm.models import Cliente
        from apps.ventas.models import FacturaFiscal, NotaVenta

        empresa = entorno_inv["empresa"]
        moneda = entorno_inv["moneda"]
        cliente = Cliente.objects.create(
            id_empresa=empresa,
            razon_social="Cliente Scan PR103",
            rif="J-99900103-1",
        )
        NotaVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_nota="NV-EXISTE-001",
            fecha_nota=date.today(),
            estado="ENTREGADA",
        )
        FacturaFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_control="00-000123",
            numero_factura="FAC-EXISTE-001",
            fecha_emision=date.today(),
            monto_total=Decimal("100.00"),
            id_moneda=moneda,
            tasa_cambio=Decimal("1.0000"),
            estado="EMITIDA",
        )
        assert client_a.get("/api/ventas/notas-venta/?search=INEXISTENTE-XYZ").json()["results"] == []
        assert client_a.get("/api/ventas/facturas-fiscales/?search=INEXISTENTE-XYZ").json()["results"] == []
        assert len(client_a.get("/api/ventas/notas-venta/?search=NV-EXISTE-001").json()["results"]) == 1
        assert len(client_a.get("/api/ventas/facturas-fiscales/?search=FAC-EXISTE-001").json()["results"]) == 1
