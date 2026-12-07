"""
Pruebas integrales del ciclo comercial completo Ventas + POS (Plan 10 · PR-10.2):
  - Cotización (con detalles nested) -> convertir-pedido
  - NotaVenta (detalles nested + auto-numeración + fecha_emision POS) -> entregar -> convertir-factura
  - FacturaFiscal directa con detalles nested + cálculo fiscal automático
  - DevolucionVenta -> procesar (reingreso inventario + R-CODE-11) -> generar-nota-credito
  - NotaCreditoVenta y NotaCreditoFiscal -> aplicar (AbonoCxC + R-CODE-11)
  - Aislamiento multi-tenant (R-CODE-1) y validación de transiciones inválidas (R-CODE-8)
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from apps.almacenes.models import Almacen
from apps.core.services_onboarding import inicializar_empresa_operativa
from apps.crm.models import Cliente
from apps.cuentas_por_cobrar.models import AbonoCxC, CuentaPorCobrar
from apps.inventario.models import CategoriaProducto, MovimientoInventario, Producto, StockActual, UnidadMedida
from apps.ventas.models import (
    Cotizacion,
    DetalleDevolucionVenta,
    DevolucionVenta,
    FacturaFiscal,
    NotaCreditoFiscal,
    NotaCreditoVenta,
    NotaVenta,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def entorno_ventas(empresa_a, moneda_usd):
    inicializar_empresa_operativa(
        empresa_a,
        pais_codigo_iso="VE",
        moneda_base_iso="USD",
        moneda_pais_iso="VES",
        moneda_referencia_iso="USDT",
        activar_contabilidad=True,
        crear_plan_cuentas=True,
    )
    almacen = Almacen.objects.filter(id_empresa=empresa_a, activo=True).first()
    cliente = Cliente.objects.create(
        id_empresa=empresa_a,
        razon_social="Comercial Caracas C.A.",
        rif="J-40123456-7",
        tipo_cliente="CREDITO",
    )
    unidad = UnidadMedida.objects.create(
        id_empresa=empresa_a, nombre="Unidad", abreviatura="UN-PR102", tipo="CANTIDAD"
    )
    categoria = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Lubricantes PR102")
    producto = Producto.objects.create(
        id_empresa=empresa_a,
        sku="SKU-V01",
        codigo_barras="7590000123456",
        nombre_producto="Aceite Sintético 20W50",
        id_unidad_medida_base=unidad,
        id_categoria=categoria,
        id_moneda_precio=moneda_usd,
        precio_venta_sugerido=Decimal("25.00"),
        costo_promedio=Decimal("12.00"),
        es_vendible=True,
        es_comprable=True,
    )
    StockActual.objects.create(
        id_empresa=empresa_a,
        id_producto=producto,
        id_almacen=almacen,
        cantidad_disponible=Decimal("20.0000"),
    )
    return {
        "empresa": empresa_a,
        "almacen": almacen,
        "cliente": cliente,
        "producto": producto,
        "moneda": moneda_usd,
    }


class TestCicloComercialCompletoVentas:
    def test_cotizacion_pedido_nv_entregar_factura_devolucion_y_nc(self, client_a, client_b, entorno_ventas):
        empresa = entorno_ventas["empresa"]
        almacen = entorno_ventas["almacen"]
        cliente = entorno_ventas["cliente"]
        producto = entorno_ventas["producto"]

        # 1. Crear Cotización con detalles anidados y defaults automáticos
        resp_cot = client_a.post(
            "/api/ventas/cotizaciones/",
            {
                "id_cliente": str(cliente.pk),
                "observaciones": "Cotización inicial E2E",
                "detalles": [
                    {
                        "id_producto": str(producto.pk),
                        "cantidad": "4",
                        "precio_unitario": "25.00",
                    }
                ],
            },
            format="json",
        )
        assert resp_cot.status_code == 201, resp_cot.json()
        cot_data = resp_cot.json()
        assert cot_data["monto_total"] in ("100.0000", "100.00")
        assert len(cot_data["detalles"]) == 1
        assert cot_data["detalles"][0]["id_producto"]["sku"] == "SKU-V01"
        cot_id = cot_data["id_cotizacion"]

        # Cross-tenant 404 en convertir-pedido
        assert (
            client_b.post(f"/api/ventas/cotizaciones/{cot_id}/convertir-pedido/", {}, format="json").status_code == 404
        )

        # 2. Convertir Cotización -> Pedido
        resp_ped = client_a.post(
            f"/api/ventas/cotizaciones/{cot_id}/convertir-pedido/",
            {"observaciones": "Pedido convertido"},
            format="json",
        )
        assert resp_ped.status_code == 201, resp_ped.json()
        ped_data = resp_ped.json()
        ped_id = ped_data["id_pedido"]
        assert len(ped_data["detalles"]) == 1

        # Doble conversión falla con 400
        assert (
            client_a.post(f"/api/ventas/cotizaciones/{cot_id}/convertir-pedido/", {}, format="json").status_code == 400
        )

        # Actualizar detalle en cotización y crear NV directa estilo POS (sin numero_nota, con fecha_emision)
        resp_nv = client_a.post(
            "/api/ventas/notas-venta/",
            {
                "id_cliente": str(cliente.pk),
                "fecha_emision": str(date.today()),
                "observaciones": "Nota directa POS",
                "ambito": "FISCAL",
                "detalles": [
                    {
                        "id_producto": str(producto.pk),
                        "cantidad": "3",
                        "precio_unitario": "25.00",
                    }
                ],
            },
            format="json",
        )
        assert resp_nv.status_code == 201, resp_nv.json()
        nv_data = resp_nv.json()
        nv_id = nv_data["id_nota_venta"]
        assert nv_data["numero_nota"]
        assert nv_data["numero_nota_venta"] == nv_data["numero_nota"]
        assert len(nv_data["detalles"]) == 1

        # Actualizar detalles de NV en borrador
        resp_nv_patch = client_a.patch(
            f"/api/ventas/notas-venta/{nv_id}/",
            {
                "detalles": [
                    {"id_producto": str(producto.pk), "cantidad": "4", "precio_unitario": "25.00"},
                ]
            },
            format="json",
        )
        assert resp_nv_patch.status_code == 200
        assert Decimal(str(resp_nv_patch.json()["detalles"][0]["subtotal"])) == Decimal("100.0000")

        # 3. Entregar NotaVenta (descuenta stock y genera CxC + asiento)
        resp_ent = client_a.post(
            f"/api/ventas/notas-venta/{nv_id}/entregar/",
            {"almacen_id": str(almacen.pk)},
            format="json",
        )
        assert resp_ent.status_code == 200, resp_ent.json()
        stock = StockActual.objects.get(id_empresa=empresa, id_producto=producto, id_almacen=almacen)
        assert stock.cantidad_disponible == Decimal("16.0000")

        # 4. Convertir NotaVenta ENTREGADA -> FacturaFiscal
        resp_fac = client_a.post(f"/api/ventas/notas-venta/{nv_id}/convertir-factura/", {}, format="json")
        assert resp_fac.status_code == 201, resp_fac.json()
        fac_id = resp_fac.json()["id_factura"]
        cxc = CuentaPorCobrar.objects.get(empresa=empresa, documento_json__id_factura=fac_id)
        monto_cxc_inicial = cxc.monto

        # Verificar pedido previo convertido existe en BD
        assert Cotizacion.objects.get(pk=cot_id).id_pedido_resultante_id is not None
        assert NotaVenta.objects.get(pk=nv_id).estado == "FACTURADA"

        # 5. Devolución de venta -> procesar (reingresa 1 unidad) -> generar-nota-credito -> aplicar
        dev = DevolucionVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            id_factura_origen_id=fac_id,
            numero_devolucion="DEV-PR10-001",
            fecha_devolucion=date.today(),
            motivo_devolucion="DEFECTO",
            estado="PENDIENTE",
            monto_total=Decimal("0"),
            id_moneda=entorno_ventas["moneda"],
        )
        DetalleDevolucionVenta.objects.create(
            id_devolucion=dev,
            id_producto=producto,
            cantidad_devuelta=Decimal("1"),
            precio_unitario=Decimal("25.00"),
            subtotal=Decimal("25.00"),
            estado_producto="BUENO",
            accion_inventario="REINTEGRAR",
        )

        # Cross-tenant 404
        assert (
            client_b.post(f"/api/ventas/devoluciones-venta/{dev.pk}/procesar/", {}, format="json").status_code == 404
        )

        resp_proc = client_a.post(
            f"/api/ventas/devoluciones-venta/{dev.pk}/procesar/",
            {"almacen_id": str(almacen.pk)},
            format="json",
        )
        assert resp_proc.status_code == 200, resp_proc.json()
        assert resp_proc.json()["estado"] == "PROCESADA"
        stock.refresh_from_db()
        assert stock.cantidad_disponible == Decimal("17.0000")
        assert MovimientoInventario.objects.filter(
            id_empresa=empresa, id_documento_origen=dev.pk, tipo_movimiento="ENTRADA"
        ).exists()

        # Reprocesar devolución ya PROCESADA falla 400
        assert (
            client_a.post(f"/api/ventas/devoluciones-venta/{dev.pk}/procesar/", {}, format="json").status_code == 400
        )

        # Generar NotaCreditoVenta desde devolución
        assert (
            client_b.post(
                f"/api/ventas/devoluciones-venta/{dev.pk}/generar-nota-credito/", {}, format="json"
            ).status_code
            == 404
        )
        resp_gnc = client_a.post(
            f"/api/ventas/devoluciones-venta/{dev.pk}/generar-nota-credito/",
            {},
            format="json",
        )
        assert resp_gnc.status_code == 201, resp_gnc.json()
        ncv_id = resp_gnc.json()["id_nota_credito"]

        # Doble generación falla 400
        assert (
            client_a.post(
                f"/api/ventas/devoluciones-venta/{dev.pk}/generar-nota-credito/", {}, format="json"
            ).status_code
            == 400
        )

        # Aplicar NotaCreditoVenta -> abona CxC y marca APLICADA
        assert (
            client_b.post(f"/api/ventas/notas-credito-venta/{ncv_id}/aplicar/", {}, format="json").status_code == 404
        )
        resp_ancv = client_a.post(f"/api/ventas/notas-credito-venta/{ncv_id}/aplicar/", {}, format="json")
        assert resp_ancv.status_code == 200, resp_ancv.json()
        assert resp_ancv.json()["estado"] == "APLICADA"
        cxc.refresh_from_db()
        assert AbonoCxC.objects.filter(cuenta_por_cobrar=cxc).exists()
        assert cxc.estado == "parcial"
        assert cxc.monto == monto_cxc_inicial

        # Doble aplicación falla 400
        assert (
            client_a.post(f"/api/ventas/notas-credito-venta/{ncv_id}/aplicar/", {}, format="json").status_code == 400
        )

        # 6. Aplicar NotaCreditoFiscal sobre la factura
        ncf = NotaCreditoFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            id_factura_origen_id=fac_id,
            numero_control="00-000001",
            numero_nota_credito="NCF-PR10-001",
            fecha_emision=date.today(),
            base_imponible=Decimal("20.00"),
            monto_iva=Decimal("3.20"),
            monto_total=Decimal("23.20"),
            id_moneda=entorno_ventas["moneda"],
            motivo="DESCUENTO",
            estado="EMITIDA",
        )
        assert (
            client_b.post(f"/api/ventas/notas-credito-fiscal/{ncf.pk}/aplicar/", {}, format="json").status_code == 404
        )
        resp_ancf = client_a.post(f"/api/ventas/notas-credito-fiscal/{ncf.pk}/aplicar/", {}, format="json")
        assert resp_ancf.status_code == 200, resp_ancf.json()
        assert resp_ancf.json()["estado"] == "APLICADA"
        assert (
            client_a.post(f"/api/ventas/notas-credito-fiscal/{ncf.pk}/aplicar/", {}, format="json").status_code == 400
        )
        assert NotaCreditoVenta.objects.get(pk=ncv_id).estado == "APLICADA"
        assert ped_id is not None

    def test_factura_directa_y_cotizacion_errores_validacion(self, client_a, entorno_ventas):
        cliente = entorno_ventas["cliente"]
        producto = entorno_ventas["producto"]

        # Crear FacturaFiscal directa con nested detalles y cálculo automático de impuestos
        resp = client_a.post(
            "/api/ventas/facturas-fiscales/",
            {
                "id_cliente": str(cliente.pk),
                "detalles": [
                    {
                        "id_producto": str(producto.pk),
                        "cantidad": "2",
                        "precio_unitario": "50.00",
                    }
                ],
            },
            format="json",
        )
        assert resp.status_code == 201, resp.json()
        data = resp.json()
        assert data["numero_factura"]
        assert data["numero_control"]
        assert Decimal(str(data["base_imponible"])) == Decimal("100.0000")
        assert Decimal(str(data["monto_iva"])) == Decimal("16.0000")
        assert Decimal(str(data["monto_total"])) >= Decimal("116.0000")
        assert len(data["detalles"]) == 1

        # Actualizar factura con nuevos detalles
        fac_id = data["id_factura"]
        resp_patch = client_a.patch(
            f"/api/ventas/facturas-fiscales/{fac_id}/",
            {"detalles": [{"id_producto": str(producto.pk), "cantidad": "3", "precio_unitario": "40.00"}]},
            format="json",
        )
        assert resp_patch.status_code == 200
        assert len(resp_patch.json()["detalles"]) == 1

        # Cotización sin detalles o anulada rechaza conversión con 400
        cot_vacia = Cotizacion.objects.create(
            id_empresa=entorno_ventas["empresa"],
            id_cliente=cliente,
            numero_cotizacion="COT-VACIA-1",
            fecha_cotizacion=date.today(),
            fecha_vencimiento=date.today() + timedelta(days=5),
            estado="ANULADA",
            id_moneda=entorno_ventas["moneda"],
        )
        assert (
            client_a.post(f"/api/ventas/cotizaciones/{cot_vacia.pk}/convertir-pedido/", {}, format="json").status_code
            == 400
        )
        assert FacturaFiscal.objects.filter(pk=fac_id).exists()

    def test_rechaza_producto_de_otra_empresa_en_detalles_nested(self, client_a, empresa_b, entorno_ventas):
        unidad_b = UnidadMedida.objects.create(
            id_empresa=empresa_b, nombre="Unidad B", abreviatura="UN-B102", tipo="CANTIDAD"
        )
        cat_b = CategoriaProducto.objects.create(id_empresa=empresa_b, nombre_categoria="Cat B PR102")
        prod_ajeno = Producto.objects.create(
            id_empresa=empresa_b,
            sku="EXT-B01",
            nombre_producto="Producto Ajeno",
            id_unidad_medida_base=unidad_b,
            id_categoria=cat_b,
            id_moneda_precio=entorno_ventas["moneda"],
            precio_venta_sugerido=Decimal("10.00"),
            costo_promedio=Decimal("5.00"),
        )
        resp = client_a.post(
            "/api/ventas/notas-venta/",
            {
                "id_cliente": str(entorno_ventas["cliente"].pk),
                "detalles": [{"id_producto": str(prod_ajeno.pk), "cantidad": "1", "precio_unitario": "10.00"}],
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_patch_cotizacion_subtotales_explicitos_y_edge_procesar_devolucion(self, client_a, entorno_ventas):
        empresa = entorno_ventas["empresa"]
        cliente = entorno_ventas["cliente"]
        producto = entorno_ventas["producto"]

        # Cotización con subtotal explícito + PATCH detalles
        resp_cot = client_a.post(
            "/api/ventas/cotizaciones/",
            {
                "id_cliente": str(cliente.pk),
                "detalles": [
                    {
                        "id_producto": str(producto.pk),
                        "cantidad": "2",
                        "precio_unitario": "25.00",
                        "subtotal": "50.00",
                    }
                ],
            },
            format="json",
        )
        assert resp_cot.status_code == 201
        cot_id = resp_cot.json()["id_cotizacion"]
        resp_patch_cot = client_a.patch(
            f"/api/ventas/cotizaciones/{cot_id}/",
            {
                "detalles": [
                    {
                        "id_producto": str(producto.pk),
                        "cantidad": "3",
                        "precio_unitario": "25.00",
                        "subtotal": "75.00",
                    }
                ]
            },
            format="json",
        )
        assert resp_patch_cot.status_code == 200
        assert Decimal(str(resp_patch_cot.json()["monto_total"])) == Decimal("75.0000")

        # NotaVenta y FacturaFiscal con subtotal explícito en detalles
        resp_nv = client_a.post(
            "/api/ventas/notas-venta/",
            {
                "id_cliente": str(cliente.pk),
                "detalles": [
                    {
                        "id_producto": str(producto.pk),
                        "cantidad": "1",
                        "precio_unitario": "30.00",
                        "subtotal": "30.00",
                    }
                ],
            },
            format="json",
        )
        assert resp_nv.status_code == 201

        resp_ff = client_a.post(
            "/api/ventas/facturas-fiscales/",
            {
                "id_cliente": str(cliente.pk),
                "detalles": [
                    {
                        "id_producto": str(producto.pk),
                        "cantidad": "1",
                        "precio_unitario": "40.00",
                        "subtotal": "40.00",
                    }
                ],
            },
            format="json",
        )
        assert resp_ff.status_code == 201

        # Devolucion sin detalles y con almacen_id inexistente
        dev_vacia = DevolucionVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_devolucion="DEV-VACIA-1",
            fecha_devolucion=date.today(),
            motivo_devolucion="OTRO",
            estado="PENDIENTE",
            monto_total=Decimal("0"),
            id_moneda=entorno_ventas["moneda"],
        )
        resp_bad_alm = client_a.post(
            f"/api/ventas/devoluciones-venta/{dev_vacia.pk}/procesar/",
            {"almacen_id": "00000000-0000-0000-0000-000000000000"},
            format="json",
        )
        assert resp_bad_alm.status_code == 400
        resp_empty = client_a.post(
            f"/api/ventas/devoluciones-venta/{dev_vacia.pk}/procesar/",
            {},
            format="json",
        )
        assert resp_empty.status_code == 400

    def test_ramas_edge_services_flujo(self, client_a, empresa_b, entorno_ventas):
        from apps.fiscal.models import PeriodoFiscal
        from apps.ventas.services import VentaError
        from apps.ventas.services_flujo import procesar_devolucion_venta

        empresa = entorno_ventas["empresa"]
        cliente = entorno_ventas["cliente"]
        producto = entorno_ventas["producto"]
        moneda = entorno_ventas["moneda"]

        # Cotizacion BORRADOR sin detalles rechaza convertir-pedido (400)
        cot_sin_lineas = Cotizacion.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_cotizacion="COT-SL-1",
            fecha_cotizacion=date.today(),
            fecha_vencimiento=date.today() + timedelta(days=5),
            estado="BORRADOR",
            id_moneda=moneda,
        )
        assert (
            client_a.post(
                f"/api/ventas/cotizaciones/{cot_sin_lineas.pk}/convertir-pedido/", {}, format="json"
            ).status_code
            == 400
        )

        # Devolucion DESCARTAR + SERVICIO sin almacen_id (resuelve default + scope GERENCIAL)
        prod_serv = Producto.objects.create(
            id_empresa=empresa,
            sku="SRV-01",
            nombre_producto="Servicio Instalación",
            id_unidad_medida_base=producto.id_unidad_medida_base,
            id_categoria=producto.id_categoria,
            id_moneda_precio=moneda,
            precio_venta_sugerido=Decimal("15.00"),
            costo_promedio=Decimal("0.00"),
            tipo_producto="SERVICIO",
        )
        dev_mix = DevolucionVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_devolucion="DEV-MIX-1",
            fecha_devolucion=date.today(),
            motivo_devolucion="OTRO",
            estado="PENDIENTE",
            monto_total=Decimal("0"),
            id_moneda=moneda,
        )
        DetalleDevolucionVenta.objects.create(
            id_devolucion=dev_mix,
            id_producto=producto,
            cantidad_devuelta=Decimal("1"),
            precio_unitario=Decimal("25.00"),
            subtotal=Decimal("25.00"),
            estado_producto="DAÑADO",
            accion_inventario="DESCARTAR",
        )
        DetalleDevolucionVenta.objects.create(
            id_devolucion=dev_mix,
            id_producto=prod_serv,
            cantidad_devuelta=Decimal("1"),
            precio_unitario=Decimal("15.00"),
            subtotal=Decimal("15.00"),
            estado_producto="BUENO",
            accion_inventario="REINTEGRAR",
        )
        # Almacen de otra empresa rechazado
        alm_b = Almacen.objects.create(id_empresa=empresa_b, nombre_almacen="Alm B", codigo_almacen="ALM-B")
        with pytest.raises(VentaError):
            procesar_devolucion_venta(dev_mix, almacen=alm_b)

        resp_mix = client_a.post(f"/api/ventas/devoluciones-venta/{dev_mix.pk}/procesar/", {}, format="json")
        assert resp_mix.status_code == 200

        # Devolucion ANULADA rechaza generar-nota-credito (400)
        dev_anulada = DevolucionVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_devolucion="DEV-ANUL-1",
            fecha_devolucion=date.today(),
            motivo_devolucion="OTRO",
            estado="ANULADA",
            monto_total=Decimal("10.00"),
            id_moneda=moneda,
        )
        assert (
            client_a.post(
                f"/api/ventas/devoluciones-venta/{dev_anulada.pk}/generar-nota-credito/", {}, format="json"
            ).status_code
            == 400
        )

        # NC Venta sin factura origen (aplica ok) + NC Venta sobre CxC ya saldada
        ncv_suelta = NotaCreditoVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_nota_credito="NCV-SUELTA-1",
            fecha_emision=date.today(),
            motivo="OTRO",
            monto_total=Decimal("10.00"),
            id_moneda=moneda,
            estado="BORRADOR",
        )
        assert (
            client_a.post(f"/api/ventas/notas-credito-venta/{ncv_suelta.pk}/aplicar/", {}, format="json").status_code
            == 200
        )

        fac = FacturaFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_control="00-99001",
            numero_factura="FF-99001",
            fecha_emision=date.today(),
            base_imponible=Decimal("10.00"),
            monto_iva=Decimal("0.00"),
            monto_total=Decimal("10.00"),
            id_moneda=moneda,
            estado="EMITIDA",
        )
        cxc = CuentaPorCobrar.objects.create(
            cliente=cliente,
            empresa=empresa,
            monto=Decimal("10.00"),
            fecha_emision=date.today(),
            fecha_vencimiento=date.today() + timedelta(days=5),
            estado="pendiente",
            documento_json={"id_factura": str(fac.pk)},
        )
        AbonoCxC.objects.create(cuenta_por_cobrar=cxc, monto=Decimal("10.00"))
        ncv_saldada = NotaCreditoVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            id_factura_origen=fac,
            numero_nota_credito="NCV-SALDADA-1",
            fecha_emision=date.today(),
            motivo="DESCUENTO",
            monto_total=Decimal("5.00"),
            id_moneda=moneda,
            estado="EMITIDA",
        )
        assert (
            client_a.post(f"/api/ventas/notas-credito-venta/{ncv_saldada.pk}/aplicar/", {}, format="json").status_code
            == 200
        )
        cxc.refresh_from_db()
        assert cxc.estado == "pagada"

        # NotaCreditoFiscal con base_imponible=0 + PeriodoCerradoError -> 400
        ncf_base0 = NotaCreditoFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            id_factura_origen=fac,
            numero_control="00-99001",
            numero_nota_credito="NCF-B0-1",
            fecha_emision=date.today(),
            base_imponible=Decimal("0"),
            monto_iva=Decimal("0"),
            monto_total=Decimal("10.00"),
            id_moneda=moneda,
            motivo="AJUSTE_PRECIO",
            estado="EMITIDA",
        )
        assert (
            client_a.post(f"/api/ventas/notas-credito-fiscal/{ncf_base0.pk}/aplicar/", {}, format="json").status_code
            == 200
        )

        PeriodoFiscal.objects.update_or_create(
            id_empresa=empresa,
            año=2025,
            mes=1,
            defaults={"cerrado": True},
        )
        ncf_cerrada = NotaCreditoFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            id_factura_origen=fac,
            numero_control="00-99002",
            numero_nota_credito="NCF-CERR-1",
            fecha_emision=date(2025, 1, 15),
            base_imponible=Decimal("10.00"),
            monto_iva=Decimal("0"),
            monto_total=Decimal("10.00"),
            id_moneda=moneda,
            motivo="OTRO",
            estado="BORRADOR",
        )
        assert (
            client_a.post(f"/api/ventas/notas-credito-fiscal/{ncf_cerrada.pk}/aplicar/", {}, format="json").status_code
            == 400
        )

    def test_reglas_revision_seguridad_y_validaciones(self, user_a, client_a, empresa_b, entorno_ventas):
        from apps.contabilidad.models import MapeoContable
        from apps.fiscal.models import PeriodoFiscal

        empresa = entorno_ventas["empresa"]
        cliente = entorno_ventas["cliente"]
        producto = entorno_ventas["producto"]
        almacen = entorno_ventas["almacen"]
        moneda = entorno_ventas["moneda"]

        # 1) AsientoError traducido a HTTP 400 (nunca 500) con contabilidad_activa=True sin mapeo
        empresa.contabilidad_activa = True
        empresa.save(update_fields=["contabilidad_activa"])
        MapeoContable.objects.filter(id_empresa=empresa, tipo_asiento="DEVOLUCION_VENTA").delete()
        ncv_err = NotaCreditoVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_nota_credito="NCV-ERR-400",
            fecha_emision=date.today(),
            motivo="OTRO",
            monto_total=Decimal("10.00"),
            id_moneda=moneda,
            estado="BORRADOR",
        )
        resp_asiento_err = client_a.post(
            f"/api/ventas/notas-credito-venta/{ncv_err.pk}/aplicar/",
            {},
            format="json",
        )
        assert resp_asiento_err.status_code == 400
        empresa.contabilidad_activa = False
        empresa.save(update_fields=["contabilidad_activa"])

        # 2) almacen_id no-UUID en procesar devolucion -> 400
        dev_bad_uuid = DevolucionVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_devolucion="DEV-BADUUID-1",
            fecha_devolucion=date.today(),
            motivo_devolucion="OTRO",
            estado="PENDIENTE",
            monto_total=Decimal("10.00"),
            id_moneda=moneda,
        )
        resp_bad_uuid = client_a.post(
            f"/api/ventas/devoluciones-venta/{dev_bad_uuid.pk}/procesar/",
            {"almacen_id": "no-es-uuid"},
            format="json",
        )
        assert resp_bad_uuid.status_code == 400

        # 3) FacturaFiscal rechaza periodo cerrado, recalcula PATCH BORRADOR y bloquea PATCH EMITIDA
        PeriodoFiscal.objects.update_or_create(
            id_empresa=empresa,
            año=2025,
            mes=2,
            defaults={"cerrado": True},
        )
        resp_fac_cerrada = client_a.post(
            "/api/ventas/facturas-fiscales/",
            {
                "id_cliente": str(cliente.pk),
                "fecha_emision": "2025-02-10",
                "detalles": [{"id_producto": str(producto.pk), "cantidad": "1", "precio_unitario": "10.00"}],
            },
            format="json",
        )
        assert resp_fac_cerrada.status_code == 400

        resp_fac_borr = client_a.post(
            "/api/ventas/facturas-fiscales/",
            {
                "id_cliente": str(cliente.pk),
                "estado": "BORRADOR",
                "detalles": [{"id_producto": str(producto.pk), "cantidad": "1", "precio_unitario": "10.00"}],
            },
            format="json",
        )
        assert resp_fac_borr.status_code == 201
        fac_id = resp_fac_borr.json()["id_factura"]

        resp_patch_borr = client_a.patch(
            f"/api/ventas/facturas-fiscales/{fac_id}/",
            {"detalles": [{"id_producto": str(producto.pk), "cantidad": "3", "precio_unitario": "20.00"}]},
            format="json",
        )
        assert resp_patch_borr.status_code == 200
        assert Decimal(str(resp_patch_borr.json()["base_imponible"])) == Decimal("60.0000")

        FacturaFiscal.objects.filter(pk=fac_id).update(estado="EMITIDA")
        resp_patch_emitida = client_a.patch(
            f"/api/ventas/facturas-fiscales/{fac_id}/",
            {"detalles": [{"id_producto": str(producto.pk), "cantidad": "5", "precio_unitario": "20.00"}]},
            format="json",
        )
        assert resp_patch_emitida.status_code == 400

        # 4) NotaVenta ENTREGADA bloquea edicion de detalles; cantidad <= 0 bloqueada
        resp_nv = client_a.post(
            "/api/ventas/notas-venta/",
            {
                "id_cliente": str(cliente.pk),
                "numero_nota": "",
                "detalles": [{"id_producto": str(producto.pk), "cantidad": "1", "precio_unitario": "15.00"}],
            },
            format="json",
        )
        assert resp_nv.status_code == 201
        nv_id = resp_nv.json()["id_nota_venta"]
        assert (
            client_a.post(
                f"/api/ventas/notas-venta/{nv_id}/entregar/", {"almacen_id": str(almacen.pk)}, format="json"
            ).status_code
            == 200
        )
        assert (
            client_a.patch(
                f"/api/ventas/notas-venta/{nv_id}/",
                {"detalles": [{"id_producto": str(producto.pk), "cantidad": "2", "precio_unitario": "15.00"}]},
                format="json",
            ).status_code
            == 400
        )

        assert (
            client_a.post(
                "/api/ventas/cotizaciones/",
                {
                    "id_cliente": str(cliente.pk),
                    "detalles": [{"id_producto": str(producto.pk), "cantidad": "0", "precio_unitario": "10.00"}],
                },
                format="json",
            ).status_code
            == 400
        )

        # 5) R-CODE-1: cliente de empresa_b rechazado aunque user_a pueda existir
        cli_b = Cliente.objects.create(
            id_empresa=empresa_b,
            razon_social="Cli B S.A.",
            rif="J-99999999-1",
            tipo_cliente="CREDITO",
        )
        assert (
            client_a.post(
                "/api/ventas/cotizaciones/",
                {
                    "id_cliente": str(cli_b.pk),
                    "detalles": [{"id_producto": str(producto.pk), "cantidad": "1", "precio_unitario": "10.00"}],
                },
                format="json",
            ).status_code
            == 400
        )
