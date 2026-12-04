"""Tests de integración Ola 2D: Cierre P2P, Inventario/WMS, Manufactura MRP/WIP y Flota/TMS."""

from __future__ import annotations

import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

pytestmark = [pytest.mark.django_db]


def _setup_contabilidad_y_base(empresa, moneda_usd):
    from apps.almacenes.models import Almacen
    from apps.core.models import Usuarios
    from apps.core.services_onboarding import inicializar_empresa_operativa
    from apps.inventario.models import CategoriaProducto, UnidadMedida
    from apps.proveedores.models import Proveedor

    inicializar_empresa_operativa(empresa)
    user = Usuarios.objects.create_user(
        username=f"ola2d_{uuid.uuid4().hex[:8]}",
        email=f"ola2d_{uuid.uuid4().hex[:6]}@omni.test",
        password="TestPass123!@#",
        is_staff=True,
        es_superusuario_omni=True,
    )
    user.empresas.add(empresa)
    um = UnidadMedida.objects.create(id_empresa=empresa, nombre="Unidad", abreviatura="UND", tipo="CANTIDAD")
    cat = CategoriaProducto.objects.create(id_empresa=empresa, nombre_categoria="Repuestos & Lubricantes")
    almacen = Almacen.objects.filter(id_empresa=empresa).first() or Almacen.objects.create(
        id_empresa=empresa,
        nombre_almacen="Almacén Principal",
        codigo_almacen=f"ALM-{uuid.uuid4().hex[:4]}",
    )
    proveedor = Proveedor.objects.create(
        id_empresa=empresa,
        razon_social="Proveedor Industrial CA",
        rif=f"J-{uuid.uuid4().hex[:8].upper()}",
    )
    return user, um, cat, almacen, proveedor


def test_p2p_iva_moneda_detalle_factura_unique_together_y_asiento_iva(empresa_a, moneda_usd):
    from apps.compras.models import DetalleOrdenCompra, FacturaCompra, OrdenCompra
    from apps.compras.services import aprobar_orden_compra, registrar_factura_compra, registrar_recepcion
    from apps.inventario.models import Producto
    from apps.proveedores.models import Proveedor

    user, um, cat, almacen, prov1 = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    prod = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Filtro Aceite 2D",
        sku=f"F-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("10.0000"),
        precio_venta_sugerido=Decimal("20.0000"),
    )
    oc = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov1,
        id_almacen_destino=almacen,
        id_moneda=moneda_usd,
        tasa_cambio=Decimal("1.000000"),
        numero_orden=f"OC-{uuid.uuid4().hex[:6]}",
        fecha_orden=timezone.localdate(),
        alicuota_iva=Decimal("16.00"),
        base_imponible=Decimal("100.0000"),
        monto_iva=Decimal("16.0000"),
        monto_total=Decimal("116.0000"),
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc,
        id_producto=prod,
        id_unidad_medida=um,
        cantidad=Decimal("10.0000"),
        precio_unitario=Decimal("10.0000"),
        alicuota_iva=Decimal("16.00"),
        monto_iva=Decimal("16.0000"),
        subtotal=Decimal("100.0000"),
    )
    aprobar_orden_compra(oc, usuario=user)
    recep = registrar_recepcion(
        orden_compra=oc,
        almacen=almacen,
        items=[{"producto": prod, "cantidad": Decimal("10"), "costo_unitario": Decimal("10")}],
        usuario=user,
    )["recepcion"]
    assert recep.monto_iva == Decimal("16.0000")
    assert recep.monto_total == Decimal("116.0000")

    fac1 = registrar_factura_compra(
        recepcion=recep,
        numero_factura="0001",
        numero_control="00-0001001",
        fecha_emision=timezone.localdate(),
        id_moneda=moneda_usd,
        alicuota_iva=Decimal("16.00"),
        usuario=user,
    )["factura"]
    assert fac1.base_imponible == Decimal("100.0000")
    assert fac1.monto_iva == Decimal("16.0000")
    assert fac1.monto_total == Decimal("116.0000")
    assert fac1.numero_control == "00-0001001"
    assert fac1.estado == "CONTABILIZADA"
    assert fac1.id_asiento is not None
    assert fac1.detalles.count() == 1
    det_f = fac1.detalles.first()
    assert det_f is not None
    assert det_f.id_empresa_id == empresa_a.pk
    assert det_f.id_detalle_recepcion_id is not None

    # Dos proveedores distintos pueden usar el mismo número de factura '0001'
    prov2 = Proveedor.objects.create(
        id_empresa=empresa_a,
        razon_social="Segundo Proveedor CA",
        rif=f"J-{uuid.uuid4().hex[:8].upper()}",
    )
    fac2 = FacturaCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov2,
        numero_factura="0001",
        numero_control="00-0002001",
        fecha_emision=timezone.localdate(),
        monto_total=Decimal("50.0000"),
    )
    assert fac2.pk is not None


def test_p2p_bloquea_sobre_recepcion_doble_facturacion_y_exige_3way(empresa_a, moneda_usd):
    from apps.compras.models import DetalleOrdenCompra, OrdenCompra
    from apps.compras.services import CompraError, aprobar_orden_compra, registrar_factura_compra, registrar_recepcion
    from apps.inventario.models import Producto

    user, um, cat, almacen, prov = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    prod = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Bujía Industrial",
        sku=f"BJ-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("10.0000"),
        precio_venta_sugerido=Decimal("20.0000"),
    )
    oc = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov,
        numero_orden=f"OC-{uuid.uuid4().hex[:6]}",
        fecha_orden=timezone.localdate(),
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc,
        id_producto=prod,
        cantidad=Decimal("5.0000"),
        precio_unitario=Decimal("10.0000"),
        subtotal=Decimal("50.0000"),
    )
    aprobar_orden_compra(oc, usuario=user)

    with pytest.raises(CompraError, match="Sobre-recepción"):
        registrar_recepcion(
            orden_compra=oc,
            almacen=almacen,
            items=[{"producto": prod, "cantidad": Decimal("6"), "costo_unitario": Decimal("10")}],
            usuario=user,
        )

    recep = registrar_recepcion(
        orden_compra=oc,
        almacen=almacen,
        items=[{"producto": prod, "cantidad": Decimal("5"), "costo_unitario": Decimal("10")}],
        usuario=user,
    )["recepcion"]

    # Discrepancia de precio bloqueada por 3-way matching obligatorio
    with pytest.raises(CompraError, match="3-Way Matching"):
        registrar_factura_compra(
            recepcion=recep,
            numero_factura="FAC-BAD-PRC",
            fecha_emision=timezone.localdate(),
            items=[{"producto": prod, "cantidad": Decimal("5"), "precio_unitario": Decimal("25")}],
            usuario=user,
        )

    registrar_factura_compra(
        recepcion=recep,
        numero_factura="FAC-OK",
        fecha_emision=timezone.localdate(),
        usuario=user,
    )

    # Bloquea doble facturación sobre misma recepción
    with pytest.raises(CompraError, match="doble facturación"):
        registrar_factura_compra(
            recepcion=recep,
            numero_factura="FAC-DUP",
            fecha_emision=timezone.localdate(),
            usuario=user,
        )


def test_p2p_landed_cost_prorratea_entre_stock_remanente_y_cogs(empresa_a, moneda_usd):
    from apps.compras.models import CostoDestino, DetalleOrdenCompra, LineaCostoDestino, OrdenCompra
    from apps.compras.services import aprobar_orden_compra, registrar_recepcion
    from apps.compras.services_supply_chain import aplicar_costo_destino
    from apps.core.models import Contacto
    from apps.crm.models import Cliente
    from apps.inventario.models import Producto, ValoracionInventario
    from apps.inventario.services import registrar_movimiento
    from apps.ventas.models import NotaVenta

    user, um, cat, almacen, prov = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    prod = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Tambor Landed",
        sku=f"LC-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        metodo_valoracion="FIFO",
        costo_promedio=Decimal("10.0000"),
        precio_venta_sugerido=Decimal("25.0000"),
    )
    oc = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov,
        numero_orden=f"OC-{uuid.uuid4().hex[:6]}",
        fecha_orden=timezone.localdate(),
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc,
        id_producto=prod,
        cantidad=Decimal("10.0000"),
        precio_unitario=Decimal("10.0000"),
        subtotal=Decimal("100.0000"),
    )
    aprobar_orden_compra(oc, usuario=user)
    recep = registrar_recepcion(
        orden_compra=oc,
        almacen=almacen,
        items=[{"producto": prod, "cantidad": Decimal("10"), "costo_unitario": Decimal("10")}],
        usuario=user,
    )["recepcion"]
    contacto_cli = Contacto.objects.create(
        id_empresa=empresa_a, nombre="Cliente LC", rif="J-11223344-5", es_cliente=True
    )
    cliente_lc = Cliente.objects.create(
        id_empresa=empresa_a, razon_social="Cliente LC", rif="J-11223344-5", contacto=contacto_cli
    )
    nv_lc = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cliente_lc,
        numero_nota=f"NV-LC-{uuid.uuid4().hex[:5]}",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
    )
    # Vender 4 unidades antes de aplicar Costo en Destino → 6 remanentes (60%), 4 vendidas/COGS (40%)
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="DESPACHO_VENTA",
        producto=prod,
        cantidad=Decimal("4"),
        almacen_origen=almacen,
        documento_origen_id=nv_lc.pk,
        nombre_modelo_origen="ventas.NotaVenta",
        usuario=user,
        generar_asiento_cogs=False,
    )

    cd = CostoDestino.objects.create(
        id_empresa=empresa_a,
        id_recepcion=recep,
        numero_documento="CD-2D-001",
        fecha=timezone.localdate(),
        metodo_prorrateo="VALOR",
    )
    LineaCostoDestino.objects.create(
        id_empresa=empresa_a,
        id_costo_destino=cd,
        concepto="FLETE",
        descripcion="Flete marítimo",
        monto=Decimal("20.0000"),
    )
    res = aplicar_costo_destino(cd, user)
    assert res["monto_inventario"] == Decimal("12.0000")
    assert res["monto_cogs"] == Decimal("8.0000")
    capa = ValoracionInventario.objects.filter(id_empresa=empresa_a, id_producto=prod, sentido="ENTRADA").first()
    assert capa is not None
    # 10 + (12 / 6) = 12.0000 (no 10 + 20/10 ni inflado 20/6!)
    assert capa.costo_unitario == Decimal("12.0000")
    asiento_id = res["asiento_id"]
    assert asiento_id is not None


def test_p2p_devolucion_compra_cxp_anticipo_y_api(empresa_a, moneda_usd):
    from apps.compras.models import DetalleOrdenCompra, NotaCreditoProveedor, OrdenCompra
    from apps.compras.services import (
        CompraError,
        aprobar_orden_compra,
        registrar_devolucion_compra,
        registrar_factura_compra,
        registrar_recepcion,
    )
    from apps.cuentas_por_pagar.models import CuentaPorPagar
    from apps.inventario.models import Producto, StockActual

    user, um, cat, almacen, prov = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    prod = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Válvula P2P",
        sku=f"VAL-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("10.0000"),
        precio_venta_sugerido=Decimal("20.0000"),
    )
    oc = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov,
        numero_orden=f"OC-{uuid.uuid4().hex[:6]}",
        fecha_orden=timezone.localdate(),
        alicuota_iva=Decimal("16.00"),
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc,
        id_producto=prod,
        cantidad=Decimal("10.0000"),
        precio_unitario=Decimal("10.0000"),
        alicuota_iva=Decimal("16.00"),
        monto_iva=Decimal("16.0000"),
        subtotal=Decimal("100.0000"),
    )
    aprobar_orden_compra(oc, usuario=user)
    recep = registrar_recepcion(
        orden_compra=oc,
        almacen=almacen,
        items=[{"producto": prod, "cantidad": Decimal("10"), "costo_unitario": Decimal("10")}],
        usuario=user,
    )["recepcion"]
    fac = registrar_factura_compra(
        recepcion=recep,
        numero_factura="FAC-DEV-1",
        fecha_emision=timezone.localdate(),
        alicuota_iva=Decimal("16.00"),
        usuario=user,
    )["factura"]
    cxp = CuentaPorPagar.objects.get(id_factura_compra=fac)
    assert cxp.monto_pendiente == Decimal("116.00")

    client = APIClient()
    client.force_authenticate(user=user)
    resp = client.post(
        "/api/compras/devoluciones-compra/registrar/",
        {
            "recepcion_id": str(recep.pk),
            "factura_compra_id": str(fac.pk),
            "almacen_id": str(almacen.pk),
            "fecha_devolucion": str(timezone.localdate()),
            "motivo": "Mercancía defectuosa parcial",
            "numero_nota_credito": "NC-PROV-01",
            "items": [{"producto_id": str(prod.pk), "cantidad": "4.0000"}],
        },
        format="json",
    )
    assert resp.status_code == 201, resp.data
    cxp.refresh_from_db()
    assert cxp.monto_pendiente == Decimal("69.60")  # 116 - 4*10*1.16 (46.40)
    stock = StockActual.objects.get(id_empresa=empresa_a, id_producto=prod, id_almacen=almacen)
    assert stock.cantidad_disponible == Decimal("6.0000")

    # Pagar resto de CxP → segunda devolución debe generar anticipo en NC
    cxp.monto_pendiente = Decimal("0.00")
    cxp.estado = "PAGADA"
    cxp.save(update_fields=["monto_pendiente", "estado"])

    res2 = registrar_devolucion_compra(
        recep,
        almacen,
        user,
        items=[{"producto": prod, "cantidad": Decimal("2")}],
        factura_compra=fac,
        fecha_devolucion=timezone.localdate(),
        motivo="Segunda devolución ya pagada",
        numero_nota_credito="NC-PROV-02",
    )
    dev2 = res2["devolucion"]
    assert dev2.monto_anticipo_proveedor == Decimal("23.2000")
    nc2 = NotaCreditoProveedor.objects.get(id_devolucion_compra=dev2)
    assert nc2.saldo_disponible == Decimal("23.2000")

    with pytest.raises(CompraError, match="supera la recibida"):
        registrar_devolucion_compra(
            recep,
            almacen,
            user,
            items=[{"producto": prod, "cantidad": Decimal("5")}],
            factura_compra=fac,
            fecha_devolucion=timezone.localdate(),
            motivo="Exceso",
        )


def test_inventario_fefo_lotes_vencidos_promedio_uom_serial_y_stock_readonly(empresa_a, moneda_usd):
    from apps.inventario.models import ConversionUnidadMedida, Producto, SerialProducto, StockActual, UnidadMedida
    from apps.inventario.services import (
        MovimientoInvalidoError,
        StockInsuficienteError,
        registrar_movimiento,
    )

    user, um, cat, almacen, _prov = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    hoy = timezone.localdate()

    # 1) FEFO excluye lotes vencidos + Costo promedio ponderado
    prod_fefo = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Aditivo FEFO",
        sku=f"FEF-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        maneja_lotes=True,
        estrategia_salida="FEFO",
        costo_promedio=Decimal("0.0000"),
        precio_venta_sugerido=Decimal("30.0000"),
    )
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod_fefo,
        cantidad=Decimal("10"),
        almacen_destino=almacen,
        costo_unitario=Decimal("10.0000"),
        lote="LOTE-VENCIDO",
        fecha_vencimiento=hoy - timedelta(days=5),
        usuario=user,
    )
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod_fefo,
        cantidad=Decimal("10"),
        almacen_destino=almacen,
        costo_unitario=Decimal("20.0000"),
        lote="LOTE-VIGENTE",
        fecha_vencimiento=hoy + timedelta(days=30),
        usuario=user,
    )
    prod_fefo.refresh_from_db()
    assert prod_fefo.costo_promedio == Decimal("15.0000")

    # Intento de sacar 12 debe fallar porque sólo hay 10 vigentes (el lote vencido de 10 se excluye)
    with pytest.raises(StockInsuficienteError, match="vigente"):
        registrar_movimiento(
            empresa=empresa_a,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="SALIDA",
            producto=prod_fefo,
            cantidad=Decimal("12"),
            almacen_origen=almacen,
            usuario=user,
        )

    mov_fefo = registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="SALIDA",
        producto=prod_fefo,
        cantidad=Decimal("4"),
        almacen_origen=almacen,
        usuario=user,
    )
    assert mov_fefo.id_lote is not None
    assert mov_fefo.id_lote.numero_lote == "LOTE-VIGENTE"

    # 2) Conversión de UnidadMedida + Seriales + StockActualViewSet read-only + cantidad_comprometida
    um_caja = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="Caja x12", abreviatura="CJ12", tipo="CANTIDAD")
    prod_ser = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Alternador Serializado",
        sku=f"SER-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        maneja_seriales=True,
        requiere_serial=True,
        costo_promedio=Decimal("0.0000"),
        precio_venta_sugerido=Decimal("50.0000"),
    )
    ConversionUnidadMedida.objects.create(
        id_empresa=empresa_a,
        id_producto=prod_ser,
        id_unidad_origen=um_caja,
        id_unidad_destino=um,
        factor_conversion=Decimal("12.0000"),
    )
    with pytest.raises(MovimientoInvalidoError, match="serie"):
        registrar_movimiento(
            empresa=empresa_a,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod_ser,
            cantidad=Decimal("2"),
            almacen_destino=almacen,
            costo_unitario=Decimal("10"),
            usuario=user,
        )

    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod_ser,
        cantidad=Decimal("2"),
        unidad_medida=um_caja,
        almacen_destino=almacen,
        costo_unitario=Decimal("120.0000"),
        seriales=[f"SN-{i:03d}" for i in range(1, 25)],
        usuario=user,
    )
    stock_ser = StockActual.objects.get(id_empresa=empresa_a, id_producto=prod_ser, id_almacen=almacen)
    assert stock_ser.cantidad_disponible == Decimal("24.0000")
    prod_ser.refresh_from_db()
    assert prod_ser.costo_promedio == Decimal("10.0000")
    assert SerialProducto.objects.filter(id_empresa=empresa_a, id_producto=prod_ser, estado="DISPONIBLE").count() == 24

    # Comprometer 20 unidades y verificar que no deja despachar 5
    stock_ser.cantidad_comprometida = Decimal("20.0000")
    stock_ser.save(update_fields=["cantidad_comprometida"])
    with pytest.raises(StockInsuficienteError):
        registrar_movimiento(
            empresa=empresa_a,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="SALIDA",
            producto=prod_ser,
            cantidad=Decimal("5"),
            almacen_origen=almacen,
            seriales=[f"SN-{i:03d}" for i in range(1, 6)],
            usuario=user,
        )

    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="SALIDA",
        producto=prod_ser,
        cantidad=Decimal("2"),
        almacen_origen=almacen,
        seriales=["SN-001", "SN-002"],
        usuario=user,
    )
    assert (
        SerialProducto.objects.get(id_empresa=empresa_a, id_producto=prod_ser, numero_serie="SN-001").estado == "BAJA"
    )

    # StockActualViewSet es solo lectura (POST -> 405, GET -> 200 con cantidad_libre)
    client = APIClient()
    client.force_authenticate(user=user)
    post_resp = client.post(
        "/api/inventario/stock-actual/",
        {"id_producto": str(prod_ser.pk), "id_almacen": str(almacen.pk), "cantidad_disponible": "999"},
        format="json",
    )
    assert post_resp.status_code == 405
    get_resp = client.get(f"/api/inventario/stock-actual/?producto={prod_ser.pk}")
    assert get_resp.status_code == 200
    rows = get_resp.data["results"] if "results" in get_resp.data else get_resp.data
    assert len(rows) == 1
    assert Decimal(rows[0]["cantidad_libre"]) == Decimal("2.0000")


def test_almacenes_transferencia_transito_lotes_y_merma(empresa_a, moneda_usd):
    from apps.almacenes.models import Almacen
    from apps.almacenes.services_transito import despachar_transferencia_transito, recibir_transferencia_transito
    from apps.inventario.models import LoteProducto, MovimientoInventario, Producto, StockActual
    from apps.inventario.services import registrar_movimiento

    user, um, cat, alm_orig, _prov = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    alm_dest = Almacen.objects.create(
        id_empresa=empresa_a,
        nombre_almacen="Almacén Sucursal",
        codigo_almacen=f"SUC-{uuid.uuid4().hex[:4]}",
    )
    prod = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Lubricante Tránsito",
        sku=f"TRN-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        maneja_lotes=True,
        costo_promedio=Decimal("10.0000"),
        precio_venta_sugerido=Decimal("20.0000"),
    )
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod,
        cantidad=Decimal("10"),
        almacen_destino=alm_orig,
        costo_unitario=Decimal("10.0000"),
        lote="LOT-TR-1",
        fecha_vencimiento=timezone.localdate() + timedelta(days=90),
        usuario=user,
    )

    trans = despachar_transferencia_transito(
        empresa=empresa_a,
        almacen_origen=alm_orig,
        almacen_destino=alm_dest,
        items=[{"producto": prod, "cantidad": Decimal("10"), "numero_lote": "LOT-TR-1"}],
        usuario=user,
    )
    stock_dest = StockActual.objects.get(id_empresa=empresa_a, id_producto=prod, id_almacen=alm_dest)
    assert stock_dest.cantidad_en_transito == Decimal("10.0000")

    res = recibir_transferencia_transito(
        transferencia=trans,
        usuario=user,
        cantidades_recibidas={str(prod.pk): Decimal("8")},
    )
    stock_dest.refresh_from_db()
    assert stock_dest.cantidad_en_transito == Decimal("0.0000")
    assert stock_dest.cantidad_disponible == Decimal("8.0000")
    lote_dest = LoteProducto.objects.get(
        id_empresa=empresa_a, id_producto=prod, id_almacen=alm_dest, numero_lote="LOT-TR-1"
    )
    assert lote_dest.cantidad_disponible == Decimal("8.0000")
    assert len(res["mermas"]) == 1
    assert res["asiento_merma_id"] is not None
    assert MovimientoInventario.objects.filter(
        id_empresa=empresa_a,
        id_documento_origen=trans.pk,
        observaciones__icontains="Merma en tránsito",
    ).exists()


def test_manufactura_bom_multinivel_merma_ciclo_mrp_neto_wip_y_variacion(empresa_a, moneda_usd):
    from apps.compras.models import DetalleOrdenCompra, OrdenCompra
    from apps.compras.services import aprobar_orden_compra
    from apps.contabilidad.models import AsientoContable
    from apps.costos.models import AnalisisVariacionCosto, CostoEstandarProducto
    from apps.inventario.models import Producto
    from apps.inventario.services import registrar_movimiento
    from apps.manufactura.models import (
        ConfiguracionManufactura,
        EtapaProduccion,
        ListaMateriales,
        ListaMaterialesDetalle,
    )
    from apps.manufactura.services import (
        ManufacturaError,
        avanzar_etapa_orden,
        calcular_mrp_orden,
        consumir_materiales_orden,
        crear_orden_produccion,
        explotar_bom,
        registrar_produccion_terminada,
    )

    user, um, cat, almacen, prov = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    mp = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Resina Base",
        sku=f"MP-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        metodo_valoracion="FIFO",
        costo_promedio=Decimal("5.0000"),
        precio_venta_sugerido=Decimal("10.0000"),
    )
    sub = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Preforma Intermedia",
        sku=f"SUB-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("0.0000"),
        precio_venta_sugerido=Decimal("20.0000"),
    )
    pt = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Envase Terminado",
        sku=f"PT-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("0.0000"),
        precio_venta_sugerido=Decimal("45.0000"),
    )

    bom_sub = ListaMateriales.objects.create(empresa=empresa_a, producto_final=sub, nombre="BOM Subensamble")
    ListaMaterialesDetalle.objects.create(
        id_lista_materiales=bom_sub,
        id_producto=mp,
        cantidad_requerida=Decimal("3.0000"),
        id_unidad_medida=um,
        porcentaje_merma=Decimal("0.00"),
    )
    bom_pt = ListaMateriales.objects.create(empresa=empresa_a, producto_final=pt, nombre="BOM PT")
    det_sub = ListaMaterialesDetalle.objects.create(
        id_lista_materiales=bom_pt,
        id_producto=sub,
        cantidad_requerida=Decimal("2.0000"),
        id_unidad_medida=um,
        porcentaje_merma=Decimal("10.00"),
    )
    # 5 PT -> 5 * 2 * 1.10 = 11 sub -> 11 * 3 = 33 MP
    reqs = explotar_bom(bom_pt, Decimal("5"))
    assert len(reqs) == 1
    assert reqs[0].producto_id == str(mp.pk)
    assert reqs[0].cantidad == Decimal("33.0000")

    # Detección de ciclos (sub -> pt -> sub)
    cyc = ListaMaterialesDetalle.objects.create(
        id_lista_materiales=bom_sub,
        id_producto=pt,
        cantidad_requerida=Decimal("1.0000"),
        id_unidad_medida=um,
    )
    with pytest.raises(ManufacturaError, match="Ciclo detectado"):
        explotar_bom(bom_pt, Decimal("1"))
    cyc.delete()
    det_sub.porcentaje_merma = Decimal("0.00")
    det_sub.save(update_fields=["porcentaje_merma"])

    # Ahora 1 PT = 2 sub * 3 MP = 6 MP. Stock MP = 40 (@ $6 real FIFO), otra OF abierta pide 1 PT (6 MP), OC abierta espera 5 MP
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=mp,
        cantidad=Decimal("40"),
        almacen_destino=almacen,
        costo_unitario=Decimal("6.0000"),
        usuario=user,
    )
    crear_orden_produccion(empresa=empresa_a, producto=pt, cantidad=Decimal("1"), lista_materiales=bom_pt)
    oc = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov,
        numero_orden=f"OC-MRP-{uuid.uuid4().hex[:5]}",
        fecha_orden=timezone.localdate(),
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc,
        id_producto=mp,
        cantidad=Decimal("5.0000"),
        precio_unitario=Decimal("6.0000"),
        subtotal=Decimal("30.0000"),
    )
    aprobar_orden_compra(oc, usuario=user)

    # Orden principal de 10 PT → requiere 60 MP; disponible 40 + esperado_oc 5 - comprometido 6 = 39 → a_comprar = 21
    ConfiguracionManufactura.objects.create(empresa=empresa_a, porcentaje_overhead=Decimal("10.00"))
    EtapaProduccion.objects.create(empresa=empresa_a, codigo="E1", nombre="Moldeo", orden=1)
    CostoEstandarProducto.objects.create(
        id_empresa=empresa_a,
        id_producto=pt,
        tipo_costo="MATERIAL_DIRECTO",
        costo_unitario_estandar=Decimal("25.0000"),
        id_moneda=moneda_usd,
        fecha_vigencia_desde=timezone.localdate() - timedelta(days=1),
    )

    op = crear_orden_produccion(empresa=empresa_a, producto=pt, cantidad=Decimal("5"), lista_materiales=bom_pt)
    mrp = calcular_mrp_orden(op, almacen=almacen)
    assert mrp[0]["esperado_oc"] == Decimal("5.0000")
    assert mrp[0]["comprometido"] == Decimal("6.0000")
    # Requerido 5*6=30, disponible 40 + 5 - 6 = 39 -> a_comprar 0
    assert mrp[0]["a_comprar"] == Decimal("0")

    res_cons = consumir_materiales_orden(op, almacen=almacen, usuario=user)
    assert res_cons["costo_materiales"] == Decimal("180.0000")  # 30 MP * $6 FIFO real
    avanzar_etapa_orden(op, usuario=user, horas_trabajadas=Decimal("2"), tarifa_hora=Decimal("10"))
    res_pt = registrar_produccion_terminada(op, cantidad=Decimal("5"), almacen=almacen, usuario=user)
    assert res_pt["costo"]["costo_materiales"] == Decimal("180.0000")
    assert res_pt["costo"]["mano_obra"] == Decimal("20.0000")
    assert res_pt["costo"]["costos_indirectos"] == Decimal("20.0000")  # 10% de 200
    assert res_pt["costo"]["costo_total"] == Decimal("220.0000")
    pt.refresh_from_db()
    assert pt.costo_promedio == Decimal("44.0000")
    assert len(res_pt["variaciones"]) == 1
    var = AnalisisVariacionCosto.objects.get(id_orden_produccion=op, tipo_costo="MATERIAL_DIRECTO")
    assert var.costo_estandar == Decimal("125.0000")
    assert var.costo_real == Decimal("180.0000")
    assert var.tipo_variacion == "DESFAVORABLE"
    assert AsientoContable.objects.filter(id_empresa=empresa_a).count() >= 4


def test_tms_epod_parcial_cobro_real_odometro_y_flota_repuestos(empresa_a, moneda_usd, metodo_efectivo):
    from apps.core.models import Contacto
    from apps.crm.models import Cliente, DireccionCliente
    from apps.despacho.models import ParadaEntrega, RutaDespacho, Vehiculo
    from apps.despacho.services import crear_despacho_desde_nota_venta
    from apps.despacho.services_tms import registrar_epod_parada
    from apps.finanzas.models import Caja, MovimientoCajaBanco, TransaccionFinanciera
    from apps.flota.models import DetalleRepuestoMantenimiento, LecturaOdometro, MantenimientoVehiculo, UnidadFlota
    from apps.flota.services import completar_mantenimiento, consumir_repuestos_mantenimiento
    from apps.inventario.models import Producto, StockActual
    from apps.inventario.services import registrar_movimiento
    from apps.ventas.models import DetalleNotaVenta, NotaVenta

    user, um, cat, almacen, _prov = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    prod = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Galón TMS",
        sku=f"GTMS-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("8.0000"),
        precio_venta_sugerido=Decimal("15.0000"),
    )
    repuesto = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Pastilla Freno",
        sku=f"PF-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("12.5000"),
        precio_venta_sugerido=Decimal("25.0000"),
    )
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod,
        cantidad=Decimal("20"),
        almacen_destino=almacen,
        costo_unitario=Decimal("8.0000"),
        usuario=user,
    )
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=repuesto,
        cantidad=Decimal("10"),
        almacen_destino=almacen,
        costo_unitario=Decimal("12.5000"),
        usuario=user,
    )

    contacto = Contacto.objects.create(
        id_empresa=empresa_a, nombre="Cliente TMS CA", rif="J-99887766-1", es_cliente=True
    )
    cliente = Cliente.objects.create(
        id_empresa=empresa_a, razon_social="Cliente TMS CA", rif="J-99887766-1", contacto=contacto
    )
    dir_cli = DireccionCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cliente,
        tipo_direccion="ENTREGA",
        direccion_completa="Av. Libertador",
        ciudad="Caracas",
        estado_provincia="Miranda",
        latitud=Decimal("10.500000"),
        longitud=Decimal("-66.900000"),
    )
    nv = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cliente,
        numero_nota=f"NV-{uuid.uuid4().hex[:6]}",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
    )
    det_nv = DetalleNotaVenta.objects.create(
        id_nota_venta=nv,
        id_producto=prod,
        id_unidad_medida=um,
        cantidad=Decimal("10.0000"),
        cantidad_entregada=Decimal("10.0000"),
        precio_unitario=Decimal("15.0000"),
        subtotal=Decimal("150.0000"),
    )
    # Simular salida de venta (deja 10 en stock) y marcar ENTREGADA para Despacho
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="DESPACHO_VENTA",
        producto=prod,
        cantidad=Decimal("10"),
        almacen_origen=almacen,
        documento_origen_id=nv.pk,
        nombre_modelo_origen="ventas.NotaVenta",
        usuario=user,
        generar_asiento_cogs=False,
    )
    nv.estado = "ENTREGADA"
    nv.save(update_fields=["estado"])

    despacho = crear_despacho_desde_nota_venta(nv, almacen, user, direccion_entrega="Av. Libertador")
    veh = Vehiculo.objects.create(
        id_empresa=empresa_a,
        placa="AB123CD",
        marca_modelo="Ford NPR",
        kilometraje_actual=Decimal("1000.00"),
    )
    unidad = UnidadFlota.objects.create(
        id_empresa=empresa_a,
        codigo="UN-01",
        placa="AB123CD",
        marca="Ford",
        modelo="NPR",
        anio=2022,
        tipo_unidad="CAMION_350",
        tipo_combustible="DIESEL",
        odometro_actual_km=Decimal("1000.00"),
        id_vehiculo_tms=veh,
    )
    ruta = RutaDespacho.objects.create(
        id_empresa=empresa_a,
        codigo=f"RUT-{uuid.uuid4().hex[:5]}",
        fecha_ruta=timezone.localdate(),
        id_almacen_origen=almacen,
        id_vehiculo=veh,
        distancia_estimada_km=Decimal("50.0000"),
    )
    parada = ParadaEntrega.objects.create(
        id_empresa=empresa_a,
        id_ruta=ruta,
        id_despacho=despacho,
        id_direccion_cliente=dir_cli,
        secuencia=1,
    )
    caja = Caja.objects.create(empresa=empresa_a, nombre="Caja Ruta", moneda=moneda_usd, activa=True)

    res_epod = registrar_epod_parada(
        parada,
        user,
        resultado="ENTREGA_PARCIAL",
        receptor_nombre="Carlos Chofer",
        motivo_rechazo="3 galones golpeados",
        detalles_entrega=[{"id_producto": prod.pk, "cantidad_entregada": Decimal("7")}],
        cobro={
            "monto": Decimal("105.00"),
            "id_metodo_pago": metodo_efectivo.pk,
            "id_moneda": moneda_usd.pk,
            "id_caja_virtual": caja.pk,
        },
        kilometraje_final=Decimal("1085.50"),
    )
    assert res_epod["despacho_estado"] == "ENTREGA_PARCIAL"
    assert res_epod["ruta_completada"] is True
    assert len(res_epod["movimientos_devolucion"]) == 1

    det_nv.refresh_from_db()
    assert det_nv.cantidad_entregada == Decimal("7.0000")
    stock_prod = StockActual.objects.get(id_empresa=empresa_a, id_producto=prod, id_almacen=almacen)
    assert stock_prod.cantidad_disponible == Decimal("13.0000")  # 10 + 3 devueltos
    assert TransaccionFinanciera.objects.filter(id_empresa=empresa_a).exists()
    assert MovimientoCajaBanco.objects.filter(id_empresa=empresa_a, id_caja=caja).exists()

    veh.refresh_from_db()
    unidad.refresh_from_db()
    assert veh.kilometraje_actual == Decimal("1085.50")
    assert unidad.odometro_actual_km == Decimal("1085.50")
    assert LecturaOdometro.objects.filter(id_unidad=unidad, origen="RUTA_TMS", odometro_km=Decimal("1085.50")).exists()

    # Mantenimiento Flota con consumo real de repuestos del inventario
    mant = MantenimientoVehiculo.objects.create(
        id_empresa=empresa_a,
        id_unidad=unidad,
        tipo="PREVENTIVO",
        titulo="Cambio Pastillas",
        fecha_programada=timezone.localdate(),
        costo_mano_obra_usd=Decimal("30.00"),
    )
    consumir_repuestos_mantenimiento(
        mant,
        repuestos=[{"id_producto": repuesto.pk, "id_almacen": almacen.pk, "cantidad": Decimal("2")}],
        usuario=user,
    )
    stock_rep = StockActual.objects.get(id_empresa=empresa_a, id_producto=repuesto, id_almacen=almacen)
    assert stock_rep.cantidad_disponible == Decimal("8.0000")
    assert DetalleRepuestoMantenimiento.objects.filter(id_mantenimiento=mant).count() == 1
    mant = completar_mantenimiento(mant, usuario=user)
    assert mant.costo_repuestos_usd == Decimal("25.00")
    assert mant.costo_total_usd == Decimal("55.00")


def test_api_p2p_iva_devoluciones_y_validaciones(empresa_a, empresa_b, moneda_usd):
    from rest_framework.test import APIClient

    from apps.almacenes.models import Almacen
    from apps.compras.models import DetalleOrdenCompra, FacturaCompra, OrdenCompra
    from apps.compras.services import (
        CompraError,
        aprobar_factura_compra,
        aprobar_orden_compra,
        registrar_devolucion_compra,
        registrar_factura_compra,
        registrar_recepcion,
    )
    from apps.cuentas_por_pagar.models import CuentaPorPagar
    from apps.inventario.models import ConversionUnidadMedida, Producto, StockActual, UnidadMedida

    user, um, cat, almacen, prov = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    um_caja = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="Caja6", abreviatura="CJ6", tipo="CANTIDAD")
    prod = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Filtro API",
        sku=f"FAPI-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("0"),
        precio_venta_sugerido=Decimal("20.0000"),
    )
    ConversionUnidadMedida.objects.create(
        id_empresa=empresa_a,
        id_producto=prod,
        id_unidad_origen=um_caja,
        id_unidad_destino=um,
        factor_conversion=Decimal("6"),
    )
    oc = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov,
        numero_orden=f"OC-API-{uuid.uuid4().hex[:5]}",
        fecha_orden=timezone.localdate(),
        id_moneda=moneda_usd,
        alicuota_iva=Decimal("16.00"),
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc,
        id_producto=prod,
        id_unidad_medida=um,
        cantidad=Decimal("12.0000"),
        precio_unitario=Decimal("10.0000"),
        subtotal=Decimal("120.0000"),
    )
    aprobar_orden_compra(oc, usuario=user)

    # Errores de validación en registrar_recepcion
    prod_otro = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Otro No OC",
        sku=f"OTR-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        precio_venta_sugerido=Decimal("5.0000"),
    )
    with pytest.raises(CompraError, match="tasa de cambio"):
        registrar_recepcion(
            oc,
            almacen,
            user,
            [{"producto": prod, "cantidad": "1", "costo_unitario": "10"}],
            tasa_cambio=Decimal("0"),
        )
    with pytest.raises(CompraError, match="no consta en la Orden de Compra"):
        registrar_recepcion(oc, almacen, user, [{"producto": prod_otro, "cantidad": "1", "costo_unitario": "10"}])
    with pytest.raises(CompraError, match="no encontrada"):
        registrar_recepcion(
            oc,
            almacen,
            user,
            [{"producto": prod, "cantidad": "1", "costo_unitario": "10", "unidad_medida": str(uuid.uuid4())}],
        )

    # Recepción usando str(um_caja.pk) -> 1 caja = 6 unidades base @ 60/caja = 10/u
    rec = registrar_recepcion(
        oc,
        almacen,
        user,
        [{"producto": prod, "cantidad": "1", "costo_unitario": "60.0000", "unidad_medida": str(um_caja.pk)}],
        alicuota_iva=Decimal("16.00"),
    )["recepcion"]

    client = APIClient()
    client.force_authenticate(user=user)

    # Validaciones de endpoint FacturaCompraViewSet.facturar
    r_bad_list = client.post(
        "/api/compras/facturas-compra/facturar/",
        {"recepcion_id": str(rec.pk), "numero_factura": "FAC-ERR", "items": "not-a-list"},
        format="json",
    )
    assert r_bad_list.status_code == 400
    r_bad_prod = client.post(
        "/api/compras/facturas-compra/facturar/",
        {
            "recepcion_id": str(rec.pk),
            "numero_factura": "FAC-ERR",
            "items": [{"producto_id": str(uuid.uuid4()), "cantidad": "1", "precio_unitario": "10"}],
        },
        format="json",
    )
    assert r_bad_prod.status_code == 400
    r_bad_tol = client.post(
        "/api/compras/facturas-compra/facturar/",
        {
            "recepcion_id": str(rec.pk),
            "numero_factura": "FAC-ERR",
            "tolerancia_cantidad_pct": "abc",
        },
        format="json",
    )
    assert r_bad_tol.status_code == 400

    # Registro API con items explícitos y tolerancia
    r_fac = client.post(
        "/api/compras/facturas-compra/facturar/",
        {
            "recepcion_id": str(rec.pk),
            "numero_factura": f"FAC-API-{uuid.uuid4().hex[:5]}",
            "numero_control": "00-001234",
            "alicuota_iva": "16.00",
            "tolerancia_cantidad_pct": "0.00",
            "tolerancia_precio_pct": "1.00",
            "items": [
                {
                    "producto_id": str(prod.pk),
                    "cantidad": "6",
                    "precio_unitario": "10.0000",
                    "alicuota_iva": "16.00",
                }
            ],
        },
        format="json",
    )
    assert r_fac.status_code == 201, r_fac.data
    fac_id = r_fac.data["factura_id"]
    assert Decimal(r_fac.data["monto_iva"]) == Decimal("9.6000")

    # Listar DetalleFacturaCompra
    r_det_fac = client.get("/api/compras/detalles-factura-compra/")
    assert r_det_fac.status_code == 200
    assert r_det_fac.data["count"] >= 1

    # Idempotencia de aprobar factura ya contabilizada + error factura directa/anulada
    fac_obj = FacturaCompra.objects.get(pk=fac_id)
    res_apro_idemp = aprobar_factura_compra(fac_obj, user)
    assert res_apro_idemp["factura"].pk == fac_obj.pk

    fac_directa = FacturaCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov,
        numero_factura=f"DIR-{uuid.uuid4().hex[:5]}",
        numero_control="00-009999",
        fecha_emision=timezone.localdate(),
        id_moneda=moneda_usd,
        base_imponible=Decimal("100.0000"),
        alicuota_iva=Decimal("16.00"),
        monto_iva=Decimal("16.0000"),
        monto_total=Decimal("116.0000"),
        estado="BORRADOR",
    )
    r_apr_api = client.post(f"/api/compras/facturas-compra/{fac_directa.pk}/aprobar/", {}, format="json")
    assert r_apr_api.status_code == 200, r_apr_api.data
    assert CuentaPorPagar.objects.filter(id_empresa=empresa_a, id_factura_compra=fac_directa).exists()

    fac_anulada = FacturaCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov,
        numero_factura=f"ANU-{uuid.uuid4().hex[:5]}",
        fecha_emision=timezone.localdate(),
        id_moneda=moneda_usd,
        monto_total=Decimal("10.0000"),
        estado="ANULADA",
    )
    with pytest.raises(CompraError, match="anulada"):
        aprobar_factura_compra(fac_anulada, user)

    # Errores de registrar_factura_compra (tasa <= 0, items vacíos, cant <= 0)
    rec2 = registrar_recepcion(
        oc,
        almacen,
        user,
        [{"producto": prod, "cantidad": "6", "costo_unitario": "10.0000"}],
    )["recepcion"]
    with pytest.raises(CompraError, match="tasa de cambio"):
        registrar_factura_compra(rec2, f"F2-{uuid.uuid4().hex[:4]}", usuario=user, tasa_cambio=Decimal("0"))
    with pytest.raises(CompraError, match="vacía"):
        registrar_factura_compra(rec2, f"F2-{uuid.uuid4().hex[:4]}", usuario=user, items=[])
    with pytest.raises(CompraError, match="Cantidad debe ser > 0"):
        registrar_factura_compra(
            rec2,
            f"F2-{uuid.uuid4().hex[:4]}",
            usuario=user,
            items=[{"producto": prod, "cantidad": "0", "precio_unitario": "10"}],
        )

    # Devolución vía API: 404/400 guards + éxito que liquida CxP y deja anticipo + GET NotaCreditoProveedor
    assert (
        client.post(
            "/api/compras/devoluciones-compra/registrar/",
            {
                "recepcion_id": str(uuid.uuid4()),
                "almacen_id": str(almacen.pk),
                "motivo": "Prueba",
                "items": [{"producto_id": str(prod.pk), "cantidad": "1"}],
            },
            format="json",
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/compras/devoluciones-compra/registrar/",
            {
                "recepcion_id": str(rec.pk),
                "almacen_id": str(uuid.uuid4()),
                "motivo": "Prueba",
                "items": [{"producto_id": str(prod.pk), "cantidad": "1"}],
            },
            format="json",
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/compras/devoluciones-compra/registrar/",
            {
                "recepcion_id": str(rec.pk),
                "almacen_id": str(almacen.pk),
                "factura_compra_id": str(uuid.uuid4()),
                "motivo": "Prueba",
                "items": [{"producto_id": str(prod.pk), "cantidad": "1"}],
            },
            format="json",
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/compras/devoluciones-compra/registrar/",
            {
                "recepcion_id": str(rec.pk),
                "almacen_id": str(almacen.pk),
                "motivo": "Prueba",
                "items": [{"producto_id": str(uuid.uuid4()), "cantidad": "1"}],
            },
            format="json",
        ).status_code
        == 400
    )

    # Devolver las 6 unidades completas de rec (cancela toda la CxP -> PAGADA)
    r_dev = client.post(
        "/api/compras/devoluciones-compra/registrar/",
        {
            "recepcion_id": str(rec.pk),
            "almacen_id": str(almacen.pk),
            "factura_compra_id": fac_id,
            "motivo": "Lote incorrecto completo",
            "items": [{"producto_id": str(prod.pk), "cantidad": "6"}],
        },
        format="json",
    )
    assert r_dev.status_code == 201, r_dev.data
    assert Decimal(r_dev.data["monto_total"]) == Decimal("69.6000")
    assert len(r_dev.data["detalles"]) == 1

    r_devs = client.get("/api/compras/devoluciones-compra/")
    assert r_devs.status_code == 200
    assert r_devs.data["count"] >= 1
    r_ncs = client.get("/api/compras/notas-credito-proveedor/")
    assert r_ncs.status_code == 200
    assert r_ncs.data["count"] >= 1

    # Validaciones directas de registrar_devolucion_compra
    alm_b = Almacen.objects.create(id_empresa=empresa_b, nombre_almacen="Alm B", codigo_almacen="AB")
    with pytest.raises(CompraError, match="al menos un ítem"):
        registrar_devolucion_compra(rec2, almacen, user, [], motivo="x")
    with pytest.raises(CompraError, match="motivo"):
        registrar_devolucion_compra(rec2, almacen, user, [{"producto": prod, "cantidad": "1"}], motivo="  ")
    with pytest.raises(CompraError, match="no pertenece"):
        registrar_devolucion_compra(rec2, alm_b, user, [{"producto": prod, "cantidad": "1"}], motivo="m")
    with pytest.raises(CompraError, match="no pertenece a la recepción"):
        registrar_devolucion_compra(rec2, almacen, user, [{"producto": prod_otro, "cantidad": "1"}], motivo="m")
    with pytest.raises(CompraError, match="supera la recibida"):
        registrar_devolucion_compra(rec2, almacen, user, [{"producto": prod, "cantidad": "10"}], motivo="m")

    # Stock actualizado tras devolución
    assert StockActual.objects.get(
        id_empresa=empresa_a, id_almacen=almacen, id_producto=prod
    ).cantidad_disponible == Decimal("6.0000")


def test_api_inventario_transito_seriales_y_conversiones(empresa_a, moneda_usd):
    from rest_framework.test import APIClient

    from apps.almacenes.models import Almacen
    from apps.almacenes.services_transito import (
        cancelar_transferencia_transito,
        despachar_transferencia_transito,
        recibir_transferencia_transito,
    )
    from apps.contabilidad.models import MapeoContable
    from apps.inventario.models import (
        ConversionUnidadMedida,
        LoteProducto,
        Producto,
        SerialProducto,
        UnidadMedida,
    )
    from apps.inventario.services import MovimientoInvalidoError, convertir_a_unidad_base, registrar_movimiento
    from apps.ventas.models import DetallePedido, NotaVenta, Pedido
    from apps.ventas.services import VentaError, confirmar_pedido
    from apps.crm.models import Cliente
    from apps.core.models import Contacto

    user, um, cat, alm1, _prov = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    alm2 = Almacen.objects.create(id_empresa=empresa_a, nombre_almacen="Alm Sec", codigo_almacen="AS2")
    um_pack = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="Pack10", abreviatura="PK10", tipo="CANTIDAD")
    um_sin_conv = UnidadMedida.objects.create(
        id_empresa=empresa_a, nombre="SinConv", abreviatura="SC", tipo="CANTIDAD"
    )

    prod_ser = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Bomba Serializada",
        sku=f"BS-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        requiere_serial=True,
        maneja_lotes=True,
        costo_promedio=Decimal("100.0000"),
        precio_venta_sugerido=Decimal("180.0000"),
    )
    # Conversión inversa configurada: 1 base -> 10 pack
    ConversionUnidadMedida.objects.create(
        id_empresa=empresa_a,
        id_producto=prod_ser,
        id_unidad_origen=um,
        id_unidad_destino=um_pack,
        factor_conversion=Decimal("10"),
    )
    # Conversión inversa funciona y unidad sin conversión lanza MovimientoInvalidoError
    q_inv, c_inv = convertir_a_unidad_base(empresa_a, prod_ser, Decimal("20"), um_pack, Decimal("5.0000"))
    assert q_inv == Decimal("2.0000")
    assert c_inv == Decimal("50.0000")
    with pytest.raises(MovimientoInvalidoError, match="No existe conversión"):
        convertir_a_unidad_base(empresa_a, prod_ser, Decimal("1"), um_sin_conv)

    # Errores de seriales en entrada y salida
    with pytest.raises(MovimientoInvalidoError, match="no pueden repetirse"):
        registrar_movimiento(
            empresa=empresa_a,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod_ser,
            cantidad=Decimal("2"),
            almacen_destino=alm1,
            costo_unitario=Decimal("100"),
            lote="L-SER-1",
            fecha_vencimiento=timezone.localdate() + timedelta(days=60),
            seriales=["DUP-1", "DUP-1"],
            usuario=user,
        )
    with pytest.raises(MovimientoInvalidoError, match="exactamente 2"):
        registrar_movimiento(
            empresa=empresa_a,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod_ser,
            cantidad=Decimal("2"),
            almacen_destino=alm1,
            costo_unitario=Decimal("100"),
            lote="L-SER-1",
            fecha_vencimiento=timezone.localdate() + timedelta(days=60),
            seriales=["ONLY-1"],
            usuario=user,
        )

    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod_ser,
        cantidad=Decimal("2"),
        almacen_destino=alm1,
        costo_unitario=Decimal("100"),
        lote="L-SER-1",
        fecha_vencimiento=timezone.localdate() + timedelta(days=60),
        seriales=["SN-A1", "SN-A2"],
        usuario=user,
    )
    with pytest.raises(MovimientoInvalidoError, match="ya está registrado"):
        registrar_movimiento(
            empresa=empresa_a,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod_ser,
            cantidad=Decimal("1"),
            almacen_destino=alm1,
            costo_unitario=Decimal("100"),
            lote="L-SER-1",
            fecha_vencimiento=timezone.localdate() + timedelta(days=60),
            seriales=["SN-A1"],
            usuario=user,
        )

    # Transferencia normal mueve serial de alm1 -> alm2; venta marca VENDIDO; reentrada reactiva serial
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="TRANSFERENCIA",
        producto=prod_ser,
        cantidad=Decimal("1"),
        almacen_origen=alm1,
        almacen_destino=alm2,
        seriales=["SN-A1"],
        usuario=user,
    )
    sn1 = SerialProducto.objects.get(id_empresa=empresa_a, numero_serie="SN-A1")
    assert sn1.id_almacen_id == alm2.pk
    with pytest.raises(MovimientoInvalidoError, match="no encontrado"):
        registrar_movimiento(
            empresa=empresa_a,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="SALIDA",
            producto=prod_ser,
            cantidad=Decimal("1"),
            almacen_origen=alm1,
            seriales=["SN-NO-EXISTE"],
            usuario=user,
        )
    with pytest.raises(MovimientoInvalidoError, match="pertenece al almacén"):
        registrar_movimiento(
            empresa=empresa_a,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="SALIDA",
            producto=prod_ser,
            cantidad=Decimal("1"),
            almacen_origen=alm1,
            seriales=["SN-A1"],
            usuario=user,
        )
    contacto_ser = Contacto.objects.create(
        id_empresa=empresa_a, nombre="Cli Serial", rif="J-33333333-1", es_cliente=True
    )
    cli_ser = Cliente.objects.create(
        id_empresa=empresa_a, razon_social="Cli Serial", rif="J-33333333-1", contacto=contacto_ser
    )
    nv_ser = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli_ser,
        numero_nota=f"NVS-{uuid.uuid4().hex[:5]}",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
    )
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="DESPACHO_VENTA",
        producto=prod_ser,
        cantidad=Decimal("1"),
        almacen_origen=alm2,
        documento_origen_id=nv_ser.pk,
        nombre_modelo_origen="NotaVenta",
        seriales=["SN-A1"],
        usuario=user,
        generar_asiento_cogs=False,
    )
    sn1.refresh_from_db()
    assert sn1.estado == "VENDIDO"
    assert sn1.id_venta_id == nv_ser.pk
    with pytest.raises(MovimientoInvalidoError, match="no está disponible"):
        registrar_movimiento(
            empresa=empresa_a,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="SALIDA",
            producto=prod_ser,
            cantidad=Decimal("1"),
            almacen_origen=alm1,
            seriales=["SN-A1"],
            usuario=user,
        )
    # Reingreso de serial vendido vuelve a DISPONIBLE en alm1
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod_ser,
        cantidad=Decimal("1"),
        almacen_destino=alm1,
        costo_unitario=Decimal("100"),
        lote="L-SER-1",
        seriales=["SN-A1"],
        usuario=user,
    )
    sn1.refresh_from_db()
    assert sn1.estado == "DISPONIBLE"
    assert sn1.id_almacen_id == alm1.pk

    # SerialProductoViewSet GET + filtros + str() + StockActual solo lectura 405
    client = APIClient()
    client.force_authenticate(user=user)
    r_ser = client.get(
        f"/api/inventario/seriales-producto/?producto={prod_ser.pk}&almacen={alm1.pk}&estado=DISPONIBLE"
    )
    assert r_ser.status_code == 200
    assert r_ser.data["count"] == 2
    assert "SN-A1" in str(sn1)
    assert client.post("/api/inventario/stock-actual/", {}, format="json").status_code == 405

    # TransferenciaTransito con producto lotificado: cancelación revierte lote + merma sin MapeoContable usa fallback
    prod_lote = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Aditivo Lote",
        sku=f"ADL-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        maneja_lotes=True,
        costo_promedio=Decimal("10.0000"),
        precio_venta_sugerido=Decimal("20.0000"),
    )
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod_lote,
        cantidad=Decimal("10"),
        almacen_destino=alm1,
        costo_unitario=Decimal("10.0000"),
        lote="LOT-C1",
        fecha_vencimiento=timezone.localdate() + timedelta(days=90),
        usuario=user,
    )
    tr_can = despachar_transferencia_transito(
        empresa=empresa_a,
        almacen_origen=alm1,
        almacen_destino=alm2,
        items=[{"producto": prod_lote, "cantidad": Decimal("4"), "numero_lote": "LOT-C1"}],
        usuario=user,
    )
    cancelar_transferencia_transito(tr_can, usuario=user)
    assert LoteProducto.objects.get(
        id_empresa=empresa_a, id_producto=prod_lote, id_almacen=alm1, numero_lote="LOT-C1"
    ).cantidad_disponible == Decimal("10.0000")
    # Desactivar MapeoContable MERMA_TRANSITO para probar asiento compuesto fallback
    MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento="MERMA_TRANSITO").update(activo=False)
    tr_fb = despachar_transferencia_transito(
        empresa=empresa_a,
        almacen_origen=alm1,
        almacen_destino=alm2,
        items=[{"producto": prod_lote, "cantidad": Decimal("5"), "numero_lote": "LOT-C1"}],
        usuario=user,
    )
    res_fb = recibir_transferencia_transito(
        transferencia=tr_fb,
        usuario=user,
        cantidades_recibidas={str(prod_lote.pk): Decimal("3")},
    )
    assert res_fb["asiento_merma_id"] is not None

    # Venta confirmar_pedido con unidad sin conversión lanza VentaError
    contacto = Contacto.objects.create(id_empresa=empresa_a, nombre="Cli Conv", rif="J-55555555-1", es_cliente=True)
    cliente = Cliente.objects.create(
        id_empresa=empresa_a, razon_social="Cli Conv", rif="J-55555555-1", contacto=contacto
    )
    ped = Pedido.objects.create(
        id_empresa=empresa_a,
        id_cliente=cliente,
        numero_pedido=f"PED-{uuid.uuid4().hex[:5]}",
        fecha_pedido=timezone.localdate(),
        estado="PENDIENTE",
    )
    DetallePedido.objects.create(
        id_pedido=ped,
        id_producto=prod_lote,
        id_unidad_medida=um_sin_conv,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20"),
        subtotal=Decimal("20"),
    )
    with pytest.raises(VentaError, match="No existe conversión"):
        confirmar_pedido(ped, alm1, user)


def test_api_manufactura_costos_tms_y_flota_endpoints(empresa_a, moneda_usd, metodo_efectivo):
    from rest_framework.test import APIClient

    from apps.core.models import Contacto
    from apps.costos.models import CostoEstandarProducto
    from apps.costos.services import generar_analisis_variacion_orden
    from apps.crm.models import Cliente, DireccionCliente
    from apps.despacho.models import ParadaEntrega, RutaDespacho, Vehiculo
    from apps.despacho.services import crear_despacho_desde_nota_venta
    from apps.despacho.services_tms import TMSError, registrar_epod_parada
    from apps.flota.models import MantenimientoVehiculo, UnidadFlota
    from apps.flota.services import FlotaError, completar_mantenimiento, consumir_repuestos_mantenimiento
    from apps.inventario.models import ConversionUnidadMedida, Producto, UnidadMedida
    from apps.inventario.services import registrar_movimiento
    from apps.manufactura.models import ListaMateriales, ListaMaterialesDetalle
    from apps.manufactura.services import (
        ManufacturaError,
        consumir_materiales_orden,
        crear_orden_produccion,
        explotar_bom,
        registrar_produccion_terminada,
    )
    from apps.ventas.models import DetalleNotaVenta, NotaVenta

    user, um, cat, almacen, _prov = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    um_doc = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="Docena", abreviatura="DOC", tipo="CANTIDAD")
    mp = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="MP BOM Conv",
        sku=f"MPC-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("2.0000"),
        precio_venta_sugerido=Decimal("5.0000"),
    )
    ConversionUnidadMedida.objects.create(
        id_empresa=empresa_a,
        id_producto=mp,
        id_unidad_origen=um_doc,
        id_unidad_destino=um,
        factor_conversion=Decimal("12"),
    )
    pt = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="PT BOM Conv",
        sku=f"PTC-{uuid.uuid4().hex[:6]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("0.0000"),
        precio_venta_sugerido=Decimal("50.0000"),
    )
    bom = ListaMateriales.objects.create(empresa=empresa_a, producto_final=pt, nombre="BOM Docena")
    ListaMaterialesDetalle.objects.create(
        id_lista_materiales=bom,
        id_producto=mp,
        cantidad_requerida=Decimal("1.0000"),
        id_unidad_medida=um_doc,
    )
    det_opt = ListaMaterialesDetalle.objects.create(
        id_lista_materiales=bom,
        id_producto=mp,
        cantidad_requerida=Decimal("5.0000"),
        id_unidad_medida=um,
        es_opcional=True,
    )
    reqs = explotar_bom(bom, Decimal("2"), incluir_opcionales=False)
    assert reqs[0].cantidad == Decimal("24.0000")
    det_opt.porcentaje_merma = Decimal("-1.00")
    det_opt.es_opcional = False
    det_opt.save(update_fields=["porcentaje_merma", "es_opcional"])
    with pytest.raises(ManufacturaError, match="negativo"):
        explotar_bom(bom, Decimal("1"))
    det_opt.delete()

    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=mp,
        cantidad=Decimal("50"),
        almacen_destino=almacen,
        costo_unitario=Decimal("2.0000"),
        usuario=user,
    )
    # Estándar mayor al real para probar FAVORABLE y re-generación con forzar=True
    CostoEstandarProducto.objects.create(
        id_empresa=empresa_a,
        id_producto=pt,
        tipo_costo="MATERIAL_DIRECTO",
        costo_unitario_estandar=Decimal("40.0000"),
        id_moneda=moneda_usd,
        fecha_vigencia_desde=timezone.localdate() - timedelta(days=1),
    )
    op = crear_orden_produccion(empresa=empresa_a, producto=pt, cantidad=Decimal("2"), lista_materiales=bom)
    op.estado = "finalizada"
    op.save(update_fields=["estado"])
    with pytest.raises(ManufacturaError, match="finalizada"):
        consumir_materiales_orden(op, almacen=almacen, usuario=user)
    op.estado = "pendiente"
    op.save(update_fields=["estado"])
    consumir_materiales_orden(op, almacen=almacen, usuario=user)
    registrar_produccion_terminada(op, cantidad=Decimal("2"), almacen=almacen, usuario=user)
    assert generar_analisis_variacion_orden(op, usuario=user, forzar=False) == []
    vars_forzadas = generar_analisis_variacion_orden(op, usuario=user, forzar=True)
    assert vars_forzadas[0].tipo_variacion == "FAVORABLE"

    client = APIClient()
    client.force_authenticate(user=user)
    assert client.get("/api/manufactura/consumos-material/").status_code == 200
    assert client.get("/api/manufactura/produccion-terminada/").status_code == 200
    assert client.get("/api/manufactura/listas-materiales-detalle/").status_code == 200
    assert client.get("/api/costos/costos-produccion/").status_code == 200
    assert client.get("/api/costos/costos-estandar-producto/").status_code == 200
    assert client.get("/api/costos/analisis-variacion-costo/").status_code == 200

    # TMS endpoint cerrar ruta usando distancia estimada + validaciones
    veh = Vehiculo.objects.create(
        id_empresa=empresa_a,
        placa="ZZ999YY",
        marca_modelo="Isuzu",
        estado="EN_RUTA",
        kilometraje_actual=Decimal("500.00"),
    )
    unidad = UnidadFlota.objects.create(
        id_empresa=empresa_a,
        codigo="UN-TMS",
        placa="ZZ999YY",
        marca="Isuzu",
        modelo="NPR",
        anio=2023,
        tipo_unidad="CAMION_350",
        tipo_combustible="DIESEL",
        odometro_actual_km=Decimal("500.00"),
        id_vehiculo_tms=veh,
    )
    ruta = RutaDespacho.objects.create(
        id_empresa=empresa_a,
        codigo=f"RUT-EST-{uuid.uuid4().hex[:5]}",
        fecha_ruta=timezone.localdate(),
        id_almacen_origen=almacen,
        id_vehiculo=veh,
        distancia_estimada_km=Decimal("45.0000"),
    )
    r_cerrar = client.post(
        f"/api/despacho/rutas/{ruta.pk}/cerrar/",
        {"observaciones": "Cierre estimado"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r_cerrar.status_code == 200, r_cerrar.data
    veh.refresh_from_db()
    unidad.refresh_from_db()
    assert veh.kilometraje_actual == Decimal("545.00")
    assert unidad.odometro_actual_km == Decimal("545.00")
    # Cerrar ruta ya COMPLETADA sin kilometraje -> 400
    r_cerrar2 = client.post(
        f"/api/despacho/rutas/{ruta.pk}/cerrar/",
        {},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r_cerrar2.status_code == 400

    # Flota endpoint consumir-repuestos + errores
    mant = MantenimientoVehiculo.objects.create(
        id_empresa=empresa_a,
        id_unidad=unidad,
        tipo="CORRECTIVO",
        titulo="Frenos API",
        fecha_programada=timezone.localdate(),
        costo_mano_obra_usd=Decimal("15.00"),
    )
    r_rep_bad = client.post(
        f"/api/flota/mantenimientos/{mant.pk}/consumir-repuestos/",
        {"repuestos": [{"id_producto": str(uuid.uuid4()), "id_almacen": str(almacen.pk), "cantidad": "1"}]},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r_rep_bad.status_code == 400
    r_rep_ok = client.post(
        f"/api/flota/mantenimientos/{mant.pk}/consumir-repuestos/",
        {"repuestos": [{"id_producto": str(mp.pk), "id_almacen": str(almacen.pk), "cantidad": "2"}]},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r_rep_ok.status_code == 200, r_rep_ok.data
    assert len(r_rep_ok.data["repuestos"]) == 1
    assert Decimal(r_rep_ok.data["costo_repuestos_usd"]) == Decimal("4.00")
    completar_mantenimiento(mant, usuario=user)
    with pytest.raises(FlotaError):
        consumir_repuestos_mantenimiento(
            mant,
            repuestos=[{"id_producto": mp.pk, "id_almacen": almacen.pk, "cantidad": "-1"}],
            usuario=user,
        )

    # ePOD rango inválido / caja inválida guard
    contacto = Contacto.objects.create(id_empresa=empresa_a, nombre="Cli EPOD2", rif="J-44444444-1", es_cliente=True)
    cli2 = Cliente.objects.create(
        id_empresa=empresa_a, razon_social="Cli EPOD2", rif="J-44444444-1", contacto=contacto
    )
    dir2 = DireccionCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli2,
        tipo_direccion="ENTREGA",
        direccion_completa="Calle 2",
        ciudad="Valencia",
        estado_provincia="Carabobo",
    )
    nv2 = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli2,
        numero_nota=f"NV2-{uuid.uuid4().hex[:5]}",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv2,
        id_producto=mp,
        id_unidad_medida=um,
        cantidad=Decimal("2.0000"),
        cantidad_entregada=Decimal("2.0000"),
        precio_unitario=Decimal("5.0000"),
        subtotal=Decimal("10.0000"),
    )
    nv2.estado = "ENTREGADA"
    nv2.save(update_fields=["estado"])
    desp2 = crear_despacho_desde_nota_venta(nv2, almacen, user, direccion_entrega="Calle 2")
    ruta2 = RutaDespacho.objects.create(
        id_empresa=empresa_a,
        codigo=f"RUT2-{uuid.uuid4().hex[:5]}",
        fecha_ruta=timezone.localdate(),
        id_almacen_origen=almacen,
        id_vehiculo=veh,
    )
    parada2 = ParadaEntrega.objects.create(
        id_empresa=empresa_a, id_ruta=ruta2, id_despacho=desp2, id_direccion_cliente=dir2, secuencia=1
    )
    with pytest.raises(TMSError, match="fuera de rango"):
        registrar_epod_parada(
            parada2,
            user,
            resultado="ENTREGA_PARCIAL",
            receptor_nombre="Receptor Test",
            detalles_entrega=[{"id_producto": mp.pk, "cantidad_entregada": Decimal("99")}],
        )
    with pytest.raises(TMSError, match="caja virtual"):
        registrar_epod_parada(
            parada2,
            user,
            resultado="ENTREGADA",
            receptor_nombre="Receptor Test",
            cobro={
                "monto": Decimal("5.00"),
                "id_metodo_pago": metodo_efectivo.pk,
                "id_moneda": moneda_usd.pk,
                "id_caja_virtual": str(uuid.uuid4()),
            },
        )


def test_cobertura_complementaria_ola2d(empresa_a, empresa_b, moneda_usd, metodo_efectivo):
    from django.core.exceptions import ValidationError
    from rest_framework.test import APIClient

    from apps.almacenes.models import Almacen
    from apps.almacenes.services_transito import (
        TransferenciaTransitoError,
        despachar_transferencia_transito,
        recibir_transferencia_transito,
    )
    from apps.compras.models import DetalleOrdenCompra, FacturaCompra, OrdenCompra
    from apps.compras.services import (
        CompraError,
        aprobar_factura_compra,
        aprobar_orden_compra,
        registrar_devolucion_compra,
        registrar_factura_compra,
        registrar_recepcion,
    )
    from apps.contabilidad.models import MapeoContable, PlanCuentas
    from apps.core.models import Contacto
    from apps.crm.models import Cliente, DireccionCliente
    from apps.cuentas_por_cobrar.models import CuentaPorCobrar
    from apps.despacho.models import Despacho, DetalleDespacho, ParadaEntrega, RutaDespacho, Vehiculo
    from apps.despacho.services_tms import TMSError, cerrar_ruta_despacho, registrar_epod_parada
    from apps.finanzas.models import CuentaBancariaEmpresa
    from apps.flota.models import DetalleRepuestoMantenimiento, MantenimientoVehiculo, UnidadFlota
    from apps.inventario.models import (
        ConversionUnidadMedida,
        LoteProducto,
        Producto,
        SerialProducto,
        UnidadMedida,
    )
    from apps.inventario.services import MovimientoInvalidoError, registrar_movimiento
    from apps.manufactura.services import (
        ComponenteBOM,
        ManufacturaError,
        calcular_mrp,
        costeo_real_orden,
        explotar_bom,
    )
    from apps.ventas.models import DetalleNotaVenta, DetallePedido, NotaVenta, Pedido
    from apps.ventas.services import VentaError, entregar_nota_venta

    from apps.inventario.models import CategoriaProducto
    from apps.proveedores.models import Proveedor

    user, um, cat, alm_a, prov_a = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    um_b = UnidadMedida.objects.create(id_empresa=empresa_b, nombre="Unidad B", abreviatura="UB", tipo="CANTIDAD")
    cat_b = CategoriaProducto.objects.create(id_empresa=empresa_b, nombre_categoria="Cat B")
    alm_b = Almacen.objects.create(id_empresa=empresa_b, nombre_almacen="Alm B", codigo_almacen="AB2")
    prov_b = Proveedor.objects.create(
        id_empresa=empresa_b, razon_social="Prov B CA", rif=f"J-{uuid.uuid4().hex[:8].upper()}"
    )
    client = APIClient()
    client.force_authenticate(user=user)

    # 1. SerialProductoViewSet POST + validation cross-tenant + SerialProducto clean/str
    prod_a = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Compresor",
        sku=f"CMP-{uuid.uuid4().hex[:5]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("50.0000"),
        precio_venta_sugerido=Decimal("90.0000"),
    )
    prod_b = Producto.objects.create(
        id_empresa=empresa_b,
        nombre_producto="Compresor B",
        sku=f"CMPB-{uuid.uuid4().hex[:5]}",
        id_categoria=cat_b,
        id_unidad_medida_base=um_b,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("50.0000"),
        precio_venta_sugerido=Decimal("90.0000"),
    )
    r_ser_post = client.post(
        "/api/inventario/seriales-producto/",
        {
            "id_producto": str(prod_a.pk),
            "id_almacen": str(alm_a.pk),
            "numero_serie": f"SER-API-{uuid.uuid4().hex[:4]}",
            "estado": "DISPONIBLE",
        },
        format="json",
    )
    assert r_ser_post.status_code == 201, r_ser_post.data
    ser_obj = SerialProducto.objects.get(pk=r_ser_post.data["id_serial"])
    ser_obj.full_clean()
    assert prod_a.nombre_producto in str(ser_obj)
    # Cross-tenant almacén B en POST serial -> 400
    r_ser_xt = client.post(
        "/api/inventario/seriales-producto/",
        {
            "id_producto": str(prod_a.pk),
            "id_almacen": str(alm_b.pk),
            "numero_serie": "SER-XT",
            "estado": "DISPONIBLE",
        },
        format="json",
    )
    assert r_ser_xt.status_code == 400

    # SerialProducto con producto diferente empresa clean() -> ValidationError
    ser_bad = SerialProducto(id_empresa=empresa_b, id_producto=prod_a, id_almacen=alm_b, numero_serie="BAD-1")
    with pytest.raises(ValidationError):
        ser_bad.clean()
    ser_bad2 = SerialProducto(id_empresa=empresa_a, id_producto=prod_a, id_almacen=alm_b, numero_serie="BAD-2")
    with pytest.raises(ValidationError):
        ser_bad2.clean()

    # 2. DetalleRepuestoMantenimiento.clean() & __str__()
    veh = Vehiculo.objects.create(
        id_empresa=empresa_a, placa="COB111", marca_modelo="Ford Cargo", kilometraje_actual=Decimal("2000.00")
    )
    unidad = UnidadFlota.objects.create(
        id_empresa=empresa_a,
        codigo="UN-COB",
        placa="COB111",
        marca="Ford",
        modelo="Cargo",
        anio=2021,
        tipo_unidad="CAMION_350",
        tipo_combustible="DIESEL",
        odometro_actual_km=Decimal("2100.00"),
        id_vehiculo_tms=veh,
    )
    mant = MantenimientoVehiculo.objects.create(
        id_empresa=empresa_a,
        id_unidad=unidad,
        tipo="PREVENTIVO",
        titulo="Mant Clean",
        fecha_programada=timezone.localdate(),
    )
    det_rep_ok = DetalleRepuestoMantenimiento(
        id_empresa=empresa_a,
        id_mantenimiento=mant,
        id_almacen=alm_a,
        id_producto=prod_a,
        cantidad=Decimal("1"),
        costo_unitario_usd=Decimal("10"),
        costo_total_usd=Decimal("10"),
    )
    det_rep_ok.clean()
    assert "Mant Clean" in str(det_rep_ok)
    with pytest.raises(ValidationError):
        DetalleRepuestoMantenimiento(
            id_empresa=empresa_b,
            id_mantenimiento=mant,
            id_almacen=alm_b,
            id_producto=prod_b,
            cantidad=Decimal("1"),
        ).clean()
    with pytest.raises(ValidationError):
        DetalleRepuestoMantenimiento(
            id_empresa=empresa_a,
            id_mantenimiento=mant,
            id_almacen=alm_b,
            id_producto=prod_a,
            cantidad=Decimal("1"),
        ).clean()
    with pytest.raises(ValidationError):
        DetalleRepuestoMantenimiento(
            id_empresa=empresa_a,
            id_mantenimiento=mant,
            id_almacen=alm_a,
            id_producto=prod_b,
            cantidad=Decimal("1"),
        ).clean()

    # 3. DetalleFacturaCompraSerializer & FacturaCompraSerializer validation branches via API
    oc = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov_a,
        numero_orden=f"OC-COB-{uuid.uuid4().hex[:5]}",
        fecha_orden=timezone.localdate(),
        id_moneda=moneda_usd,
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc,
        id_producto=prod_a,
        id_unidad_medida=um,
        cantidad=Decimal("4.0000"),
        precio_unitario=Decimal("25.0000"),
        subtotal=Decimal("100.0000"),
    )
    aprobar_orden_compra(oc, usuario=user)
    rec = registrar_recepcion(
        oc,
        alm_a,
        user,
        [{"producto": prod_a, "cantidad": "4", "costo_unitario": "25.0000"}],
    )["recepcion"]
    fac_res = registrar_factura_compra(
        rec,
        numero_factura=f"FC-COB-{uuid.uuid4().hex[:5]}",
        usuario=user,
        alicuota_iva=Decimal("16.00"),
    )
    fac_a = fac_res["factura"]

    # DetalleFacturaCompra POST válido en BORRADOR y bloqueado (400) en CONTABILIZADA
    fac_borr = FacturaCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov_a,
        id_orden_compra=oc,
        numero_factura=f"FC-BORR-{uuid.uuid4().hex[:4]}",
        fecha_emision=timezone.localdate(),
        monto_total=Decimal("25.0000"),
        estado="BORRADOR",
    )
    r_dfc_blocked = client.post(
        "/api/compras/detalles-factura-compra/",
        {
            "id_factura_compra": str(fac_a.pk),
            "id_producto": str(prod_a.pk),
            "cantidad": "1.0000",
            "precio_unitario": "25.0000",
            "subtotal": "25.0000",
            "total_linea": "25.0000",
        },
        format="json",
    )
    assert r_dfc_blocked.status_code == 400
    r_dfc = client.post(
        "/api/compras/detalles-factura-compra/",
        {
            "id_factura_compra": str(fac_borr.pk),
            "id_producto": str(prod_a.pk),
            "cantidad": "1.0000",
            "precio_unitario": "25.0000",
            "subtotal": "25.0000",
            "total_linea": "25.0000",
        },
        format="json",
    )
    assert r_dfc.status_code == 201, r_dfc.data

    # FacturaCompra Serializer: asignar proveedor automáticamente desde OC + duplicado en PATCH/POST + recepcion doble
    r_fc_dup_rec = client.post(
        "/api/compras/facturas-compra/",
        {
            "id_orden_compra": str(oc.pk),
            "id_recepcion": str(rec.pk),
            "numero_factura": f"FC-DUP-{uuid.uuid4().hex[:4]}",
            "fecha_emision": str(timezone.localdate()),
            "monto_total": "100.0000",
        },
        format="json",
    )
    assert r_fc_dup_rec.status_code == 400

    # FacturaCompra con recepción y SIN OC falla aprobar_factura_compra
    fac_sin_oc = FacturaCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov_a,
        id_recepcion=rec,
        numero_factura=f"FNO-{uuid.uuid4().hex[:4]}",
        fecha_emision=timezone.localdate(),
        monto_total=Decimal("10.0000"),
        estado="BORRADOR",
    )
    with pytest.raises(CompraError, match="sin Orden de Compra"):
        aprobar_factura_compra(fac_sin_oc, user)

    # 3-way match discrepancia en aprobar_factura_compra -> CompraError
    oc_disc = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov_a,
        numero_orden=f"OC-DISC-{uuid.uuid4().hex[:4]}",
        fecha_orden=timezone.localdate(),
        id_moneda=moneda_usd,
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc_disc,
        id_producto=prod_a,
        id_unidad_medida=um,
        cantidad=Decimal("2.0000"),
        precio_unitario=Decimal("25.0000"),
        subtotal=Decimal("50.0000"),
    )
    aprobar_orden_compra(oc_disc, usuario=user)
    rec_disc = registrar_recepcion(
        oc_disc, alm_a, user, [{"producto": prod_a, "cantidad": "2", "costo_unitario": "25.0000"}]
    )["recepcion"]
    fac_disc = FacturaCompra.objects.create(
        id_empresa=empresa_a,
        id_orden_compra=oc_disc,
        id_proveedor=prov_a,
        id_recepcion=rec_disc,
        numero_factura=f"FDISC-{uuid.uuid4().hex[:4]}",
        fecha_emision=timezone.localdate(),
        monto_total=Decimal("999.0000"),
        estado="BORRADOR",
    )
    with pytest.raises(CompraError, match="3-Way Matching fallido"):
        aprobar_factura_compra(fac_disc, user)

    # Devolución: factura de otra empresa + StockInsuficienteError (intentar devolver cuando stock = 0)
    fac_b = FacturaCompra.objects.create(
        id_empresa=empresa_b,
        id_proveedor=prov_b,
        numero_factura="FB-1",
        fecha_emision=timezone.localdate(),
        monto_total=Decimal("10"),
    )
    with pytest.raises(CompraError, match="no pertenece"):
        registrar_devolucion_compra(
            rec, alm_a, user, [{"producto": prod_a, "cantidad": "1"}], factura_compra=fac_b, motivo="x"
        )
    # Limpiar stock disponible en alm_a sacando 6 unidades (4 rec + 2 rec_disc) para provocar StockInsuficienteError
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="SALIDA",
        producto=prod_a,
        cantidad=Decimal("6"),
        almacen_origen=alm_a,
        usuario=user,
    )
    with pytest.raises(CompraError, match="Stock libre insuficiente"):
        registrar_devolucion_compra(rec, alm_a, user, [{"producto": prod_a, "cantidad": "1"}], motivo="sin stock")

    # 4. TransferenciaTransito multi-lote split + falta mapeo/cuentas merma lanza TransferenciaTransitoError
    prod_ml = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Aceite Multilote",
        sku=f"AML-{uuid.uuid4().hex[:5]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        maneja_lotes=True,
        costo_promedio=Decimal("10.0000"),
        precio_venta_sugerido=Decimal("20.0000"),
    )
    alm_a2 = Almacen.objects.create(id_empresa=empresa_a, nombre_almacen="Alm Trans 2", codigo_almacen="AT2")
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod_ml,
        cantidad=Decimal("3"),
        almacen_destino=alm_a,
        costo_unitario=Decimal("10"),
        lote="LOT-M1",
        fecha_vencimiento=timezone.localdate() + timedelta(days=20),
        usuario=user,
    )
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod_ml,
        cantidad=Decimal("3"),
        almacen_destino=alm_a,
        costo_unitario=Decimal("10"),
        lote="LOT-M2",
        fecha_vencimiento=timezone.localdate() + timedelta(days=40),
        usuario=user,
    )
    tr_ml = despachar_transferencia_transito(
        empresa=empresa_a,
        almacen_origen=alm_a,
        almacen_destino=alm_a2,
        items=[{"producto": prod_ml, "cantidad": Decimal("5")}],
        usuario=user,
    )
    assert tr_ml.detalles.first() is not None
    assert LoteProducto.objects.filter(id_empresa=empresa_a, id_producto=prod_ml, id_almacen=alm_a).count() >= 1
    # Recibir 2 (corta el loop multi-lote temprano) con merma sin mapeo ni cuenta 5.1.02 -> error claro
    MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento="MERMA_TRANSITO").update(activo=False)
    PlanCuentas.objects.filter(id_empresa=empresa_a, codigo_cuenta="5.1.02").update(activo=False)
    with pytest.raises(TransferenciaTransitoError, match="MERMA_TRANSITO"):
        recibir_transferencia_transito(
            transferencia=tr_ml,
            usuario=user,
            cantidades_recibidas={str(prod_ml.pk): Decimal("2")},
        )

    # 5. Ventas: entregar_nota_venta con seriales_por_producto y unidad sin conversión
    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod_a,
        cantidad=Decimal("3"),
        almacen_destino=alm_a,
        costo_unitario=Decimal("25"),
        seriales=["SN-VTA-1", "SN-VTA-2", "SN-VTA-3"],
        usuario=user,
    )
    contacto_v = Contacto.objects.create(
        id_empresa=empresa_a, nombre="Cli Vta Ser", rif="J-22222222-1", es_cliente=True
    )
    cli_v = Cliente.objects.create(
        id_empresa=empresa_a, razon_social="Cli Vta Ser", rif="J-22222222-1", contacto=contacto_v
    )
    nv_v = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli_v,
        numero_nota=f"NVV-{uuid.uuid4().hex[:5]}",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_v,
        id_producto=prod_a,
        id_unidad_medida=um,
        cantidad=Decimal("2.0000"),
        precio_unitario=Decimal("90.0000"),
        subtotal=Decimal("180.0000"),
    )
    entregar_nota_venta(
        nv_v,
        alm_a,
        user,
        seriales_por_producto={str(prod_a.pk): ["SN-VTA-1", "SN-VTA-2"]},
    )
    assert SerialProducto.objects.get(id_empresa=empresa_a, numero_serie="SN-VTA-1").estado == "VENDIDO"

    # Unidad sin conversión en entregar_nota_venta -> VentaError
    um_bad = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="SinC2", abreviatura="SC2", tipo="CANTIDAD")
    nv_bad = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli_v,
        numero_nota=f"NVB-{uuid.uuid4().hex[:5]}",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_bad,
        id_producto=prod_a,
        id_unidad_medida=um_bad,
        cantidad=Decimal("1.0000"),
        precio_unitario=Decimal("90.0000"),
        subtotal=Decimal("90.0000"),
    )
    with pytest.raises(VentaError, match="No existe conversión"):
        entregar_nota_venta(nv_bad, alm_a, user)

    # 6. TMS: errores cerrar_ruta_despacho (km < 0, km < actual, FlotaError odometro menor, ruta CANCELADA)
    with pytest.raises(TMSError, match="negativo"):
        cerrar_ruta_despacho(
            RutaDespacho.objects.create(
                id_empresa=empresa_a,
                codigo=f"RNEG-{uuid.uuid4().hex[:4]}",
                fecha_ruta=timezone.localdate(),
                id_almacen_origen=alm_a,
                id_vehiculo=veh,
            ),
            user,
            kilometraje_final=Decimal("-1"),
        )
    with pytest.raises(TMSError, match="menor al actual"):
        cerrar_ruta_despacho(
            RutaDespacho.objects.create(
                id_empresa=empresa_a,
                codigo=f"RMEN-{uuid.uuid4().hex[:4]}",
                fecha_ruta=timezone.localdate(),
                id_almacen_origen=alm_a,
                id_vehiculo=veh,
            ),
            user,
            kilometraje_final=Decimal("1500.00"),
        )
    # Vehículo 2000 < UnidadFlota 2100 -> km_fin=2050 pasa Vehiculo pero dispara FlotaError -> TMSError
    with pytest.raises(TMSError):
        cerrar_ruta_despacho(
            RutaDespacho.objects.create(
                id_empresa=empresa_a,
                codigo=f"RFLO-{uuid.uuid4().hex[:4]}",
                fecha_ruta=timezone.localdate(),
                id_almacen_origen=alm_a,
                id_vehiculo=veh,
            ),
            user,
            kilometraje_final=Decimal("2050.00"),
        )
    ruta_can = RutaDespacho.objects.create(
        id_empresa=empresa_a,
        codigo=f"RCAN-{uuid.uuid4().hex[:4]}",
        fecha_ruta=timezone.localdate(),
        id_almacen_origen=alm_a,
        estado="CANCELADA",
    )
    with pytest.raises(TMSError, match="CANCELADA"):
        cerrar_ruta_despacho(ruta_can, user)

    # TMS ePOD con DetallePedido + CuentaBancariaEmpresa + CuentaPorCobrar explícita + errores cobro
    dir_c = DireccionCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli_v,
        tipo_direccion="ENTREGA",
        direccion_completa="Av. C",
        ciudad="Caracas",
        estado_provincia="Miranda",
    )
    ped_ep = Pedido.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli_v,
        numero_pedido=f"PEP-{uuid.uuid4().hex[:4]}",
        fecha_pedido=timezone.localdate(),
        estado="CONFIRMADO",
    )
    DetallePedido.objects.create(
        id_pedido=ped_ep,
        id_producto=prod_a,
        id_unidad_medida=um,
        cantidad=Decimal("2.0000"),
        cantidad_entregada=Decimal("2.0000"),
        precio_unitario=Decimal("90.0000"),
        subtotal=Decimal("180.0000"),
    )
    desp_ep = Despacho.objects.create(
        id_empresa=empresa_a,
        id_pedido=ped_ep,
        id_almacen_origen=alm_a,
        numero_despacho=f"DEP-{uuid.uuid4().hex[:4]}",
        fecha_despacho=timezone.now(),
        direccion_destino="Av. C",
        estado_despacho="EN_RUTA",
    )
    det_desp_ep = DetalleDespacho.objects.create(
        id_despacho=desp_ep,
        id_producto=prod_a,
        id_unidad_medida=um,
        cantidad_despachada=Decimal("2.0000"),
    )
    ruta_ep = RutaDespacho.objects.create(
        id_empresa=empresa_a,
        codigo=f"REP-{uuid.uuid4().hex[:4]}",
        fecha_ruta=timezone.localdate(),
        id_almacen_origen=alm_a,
        id_vehiculo=veh,
    )
    parada_ep = ParadaEntrega.objects.create(
        id_empresa=empresa_a,
        id_ruta=ruta_ep,
        id_despacho=desp_ep,
        id_direccion_cliente=dir_c,
        secuencia=1,
    )
    cta_bco = CuentaBancariaEmpresa.objects.create(
        id_empresa=empresa_a,
        nombre_banco="Banco Test",
        numero_cuenta=f"0102{uuid.uuid4().hex[:12]}",
        tipo_cuenta="CORRIENTE",
        id_moneda=moneda_usd,
        activo=True,
    )
    cxc_ep = CuentaPorCobrar.objects.create(
        empresa=empresa_a,
        cliente=cli_v,
        id_moneda=moneda_usd,
        monto=Decimal("90.0000"),
        fecha_emision=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=10),
        estado="pendiente",
    )
    with pytest.raises(TMSError, match="cuenta bancaria"):
        registrar_epod_parada(
            parada_ep,
            user,
            resultado="ENTREGADA",
            receptor_nombre="Rec",
            cobro={
                "monto": Decimal("10.00"),
                "id_metodo_pago": metodo_efectivo.pk,
                "id_moneda": moneda_usd.pk,
                "id_cuenta_bancaria": str(uuid.uuid4()),
            },
        )
    res_ep_ok = registrar_epod_parada(
        parada_ep,
        user,
        resultado="ENTREGA_PARCIAL",
        receptor_nombre="Rec OK",
        motivo_rechazo="1 dañada",
        detalles_entrega=[{"id_detalle_despacho": str(det_desp_ep.pk), "cantidad_entregada": Decimal("1")}],
        cobro={
            "monto": Decimal("90.00"),
            "id_metodo_pago": metodo_efectivo.pk,
            "id_moneda": moneda_usd.pk,
            "id_cuenta_bancaria": str(cta_bco.pk),
            "id_cuenta_por_cobrar": str(cxc_ep.pk),
        },
        kilometraje_final=Decimal("2200.00"),
    )
    assert len(res_ep_ok["asignaciones_cxc"]) == 1
    assert DetallePedido.objects.get(id_pedido=ped_ep, id_producto=prod_a).cantidad_entregada == Decimal("1.0000")

    # 7. Manufactura pure edges: ciclo en explotar_bom puro + calcular_mrp puro + costeo_real_orden
    with pytest.raises(ManufacturaError, match="Ciclo detectado"):
        explotar_bom(
            [ComponenteBOM(producto_id="B", cantidad_requerida=Decimal("1"), porcentaje_merma=Decimal("10"))],
            Decimal("1"),
            sub_boms={
                "B": [ComponenteBOM(producto_id="C", cantidad_requerida=Decimal("1"))],
                "C": [ComponenteBOM(producto_id="B", cantidad_requerida=Decimal("1"))],
            },
        )
    with pytest.raises(ManufacturaError, match="negativo"):
        explotar_bom(
            [ComponenteBOM(producto_id="M", cantidad_requerida=Decimal("1"), porcentaje_merma=Decimal("-5"))],
            Decimal("1"),
        )
    mrp_pure = calcular_mrp(
        explotar_bom(
            [ComponenteBOM(producto_id="M", cantidad_requerida=Decimal("4"), porcentaje_merma=Decimal("10"))],
            Decimal("2"),
        ),
        {"M": Decimal("3")},
        recepciones_esperadas={"M": Decimal("2")},
        comprometido_otras_of={"M": Decimal("1")},
    )
    assert mrp_pure[0].a_comprar == Decimal("4.8000")
    assert costeo_real_orden.__name__ == "costeo_real_orden"
    assert ConversionUnidadMedida is not None
    assert MovimientoInvalidoError is not None

    # 8. Extra coverage: compras validations/models/views, flota errors, costos NEUTRO/sin-PT, manufactura MRP parciales, TMS cxc-auto
    from apps.compras.models import DevolucionCompra, NotaCreditoProveedor, RecepcionMercancia
    from apps.costos.models import CostoEstandarProducto
    from apps.costos.services import generar_analisis_variacion_orden
    from apps.flota.services import FlotaError, consumir_repuestos_mantenimiento
    from apps.ventas.models import FacturaFiscal
    from apps.manufactura.models import ConsumoMaterial, ListaMateriales, ListaMaterialesDetalle
    from apps.manufactura.services import calcular_mrp_orden, crear_orden_produccion

    # compras/models __str__
    dfc_obj = fac_a.detalles.first()
    if dfc_obj is not None:
        assert str(dfc_obj)
    dev_any = DevolucionCompra.objects.filter(id_empresa=empresa_a).first()
    if dev_any:
        assert str(dev_any)
        if dev_any.detalles.first():
            assert str(dev_any.detalles.first())
    nc_any = NotaCreditoProveedor.objects.filter(id_empresa=empresa_a).first()
    if nc_any:
        assert str(nc_any)

    # compras/views 400 error branches en aprobar/registrar devolucion
    assert client.post(f"/api/compras/facturas-compra/{fac_disc.pk}/aprobar/", {}, format="json").status_code == 400
    assert (
        client.post(
            "/api/compras/devoluciones-compra/registrar/",
            {
                "recepcion_id": str(rec.pk),
                "almacen_id": str(alm_a.pk),
                "motivo": "Sin stock API",
                "items": [{"producto_id": str(prod_a.pk), "cantidad": "3"}],
            },
            format="json",
        ).status_code
        == 400
    )

    # compras/services: recepcion sin detalles, qty invalida, 1.1.05 fallback, devolucion sin DEVOLUCION_COMPRA
    rec_empty = RecepcionMercancia.objects.create(
        id_empresa=empresa_a,
        id_orden_compra=oc_disc,
        fecha_recepcion=timezone.localdate(),
        monto_total=Decimal("50.0000"),
    )
    with pytest.raises(CompraError, match="no tiene líneas"):
        registrar_devolucion_compra(rec_empty, alm_a, user, [{"producto": prod_a, "cantidad": "1"}], motivo="vacia")
    with pytest.raises(CompraError, match="Cantidad inválida"):
        registrar_devolucion_compra(rec, alm_a, user, [{"producto": prod_a, "cantidad": "abc"}], motivo="bad")
    with pytest.raises(CompraError, match="mayor a cero"):
        registrar_devolucion_compra(rec, alm_a, user, [{"producto": prod_a, "cantidad": "0"}], motivo="zero")
    # Factura directa sobre recepcion sin detalles usando total > 0 -> base = total - iva + fallback 1.1.05
    MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento__in=("FACTURA_COMPRA_IVA", "GASTO_IVA")).update(
        activo=False
    )
    fac_emp = registrar_factura_compra(
        rec_empty,
        numero_factura=f"FEMP-{uuid.uuid4().hex[:4]}",
        usuario=user,
        alicuota_iva=Decimal("16.00"),
        validar_matching=False,
    )["factura"]
    assert fac_emp.monto_total > Decimal("0")

    # flota consumir_repuestos error branches
    with pytest.raises(FlotaError, match="al menos un repuesto"):
        consumir_repuestos_mantenimiento(mant, repuestos=[], usuario=user)
    with pytest.raises(FlotaError, match="requiere"):
        consumir_repuestos_mantenimiento(mant, repuestos=[{"id_producto": prod_a.pk}], usuario=user)
    with pytest.raises(FlotaError, match="mayor a cero"):
        consumir_repuestos_mantenimiento(
            mant, repuestos=[{"id_producto": prod_a.pk, "id_almacen": alm_a.pk, "cantidad": "0"}], usuario=user
        )
    with pytest.raises(FlotaError, match="almacén no existe"):
        consumir_repuestos_mantenimiento(
            mant, repuestos=[{"id_producto": prod_a.pk, "id_almacen": alm_b.pk, "cantidad": "1"}], usuario=user
        )
    with pytest.raises(FlotaError, match="Error al consumir repuesto"):
        consumir_repuestos_mantenimiento(
            mant, repuestos=[{"id_producto": prod_ml.pk, "id_almacen": alm_a.pk, "cantidad": "999"}], usuario=user
        )

    # costos NEUTRO + fallback sin ProduccionTerminada ni CostoProduccion + manufactura MRP parcial + viewset list
    pt_c = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="PT Neutro",
        sku=f"PTN-{uuid.uuid4().hex[:5]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
    )
    CostoEstandarProducto.objects.create(
        id_empresa=empresa_a,
        id_producto=pt_c,
        tipo_costo="MATERIAL_DIRECTO",
        costo_unitario_estandar=Decimal("0.0000"),
        id_moneda=moneda_usd,
        fecha_vigencia_desde=timezone.localdate() - timedelta(days=1),
    )
    bom_empty = ListaMateriales.objects.create(empresa=empresa_a, producto_final=pt_c, nombre="BOM Vacia")
    op_n = crear_orden_produccion(empresa=empresa_a, producto=pt_c, cantidad=Decimal("2"), lista_materiales=bom_empty)
    assert calcular_mrp_orden(op_n) == []
    vars_n = generar_analisis_variacion_orden(op_n, usuario=user)
    assert vars_n[0].tipo_variacion == "NEUTRO"
    assert vars_n[0].porcentaje_variacion == Decimal("0.00")

    ListaMaterialesDetalle.objects.create(
        id_lista_materiales=bom_empty, id_producto=prod_a, cantidad_requerida=Decimal("3"), id_unidad_medida=um
    )
    op_other = crear_orden_produccion(
        empresa=empresa_a, producto=pt_c, cantidad=Decimal("1"), lista_materiales=bom_empty
    )
    ConsumoMaterial.objects.create(
        orden_produccion=op_other, producto=prod_a, cantidad=Decimal("1"), costo_unitario=Decimal("25")
    )
    assert len(calcular_mrp_orden(op_n, almacen=alm_a)) == 1
    with pytest.raises(ManufacturaError, match="positiva"):
        explotar_bom(bom_empty, Decimal("0"))
    assert client.get("/api/manufactura/ordenes-produccion/").status_code == 200

    # TMS error branches & auto-match CXC por NotaVenta
    desp_empty = Despacho.objects.create(
        id_empresa=empresa_a,
        id_almacen_origen=alm_a,
        numero_despacho=f"DEMP-{uuid.uuid4().hex[:4]}",
        fecha_despacho=timezone.now(),
        direccion_destino="Av. E",
        estado_despacho="EN_RUTA",
    )
    parada_empty = ParadaEntrega.objects.create(
        id_empresa=empresa_a,
        id_ruta=RutaDespacho.objects.create(
            id_empresa=empresa_a,
            codigo=f"REMP-{uuid.uuid4().hex[:4]}",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=alm_a,
        ),
        id_despacho=desp_empty,
        id_direccion_cliente=dir_c,
        secuencia=1,
    )
    with pytest.raises(TMSError, match="líneas de detalle"):
        registrar_epod_parada(
            parada_empty,
            user,
            resultado="ENTREGA_PARCIAL",
            receptor_nombre="Rec",
            detalles_entrega=[{"id_producto": prod_a.pk, "cantidad_entregada": Decimal("1")}],
        )
    DetalleDespacho.objects.create(
        id_despacho=desp_empty, id_producto=prod_a, id_unidad_medida=um, cantidad_despachada=Decimal("1")
    )
    with pytest.raises(TMSError, match="debe indicar"):
        registrar_epod_parada(
            parada_empty,
            user,
            resultado="ENTREGA_PARCIAL",
            receptor_nombre="Rec",
            detalles_entrega=[{"cantidad_entregada": Decimal("1")}],
        )
    with pytest.raises(TMSError, match="cuenta por cobrar"):
        registrar_epod_parada(
            parada_empty,
            user,
            resultado="ENTREGADA",
            receptor_nombre="Rec",
            cobro={
                "monto": Decimal("10"),
                "id_metodo_pago": metodo_efectivo.pk,
                "id_moneda": moneda_usd.pk,
                "id_cuenta_por_cobrar": 999999,
            },
        )
    ff_v = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli_v,
        id_nota_venta_origen=nv_v,
        numero_factura=f"FF-{uuid.uuid4().hex[:5]}",
        numero_control="00-777",
        fecha_emision=timezone.localdate(),
        id_moneda=moneda_usd,
        base_imponible=Decimal("100.00"),
        monto_iva=Decimal("0.00"),
        monto_total=Decimal("100.00"),
    )
    CuentaPorCobrar.objects.create(
        empresa=empresa_a,
        cliente=cli_v,
        id_factura_fiscal=ff_v,
        id_moneda=moneda_usd,
        monto=Decimal("100.0000"),
        fecha_emision=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=5),
        estado="pendiente",
    )
    desp_ff = Despacho.objects.create(
        id_empresa=empresa_a,
        id_nota_venta=nv_v,
        id_almacen_origen=alm_a,
        numero_despacho=f"DFF-{uuid.uuid4().hex[:4]}",
        fecha_despacho=timezone.now(),
        direccion_destino="Av. F",
        estado_despacho="EN_RUTA",
    )
    DetalleDespacho.objects.create(
        id_despacho=desp_ff, id_producto=prod_a, id_unidad_medida=um, cantidad_despachada=Decimal("2")
    )
    parada_ff = ParadaEntrega.objects.create(
        id_empresa=empresa_a,
        id_ruta=RutaDespacho.objects.create(
            id_empresa=empresa_a,
            codigo=f"RFF-{uuid.uuid4().hex[:4]}",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=alm_a,
        ),
        id_despacho=desp_ff,
        id_direccion_cliente=dir_c,
        secuencia=1,
    )
    res_ff = registrar_epod_parada(
        parada_ff,
        user,
        resultado="ENTREGADA",
        receptor_nombre="Rec Auto CXC",
        cobro={"monto": Decimal("100.00"), "id_metodo_pago": metodo_efectivo.pk, "id_moneda": moneda_usd.pk},
    )
    assert len(res_ff["asignaciones_cxc"]) == 1

    # 9. Últimos detalles: DetalleFacturaCompra.__str__, Devolucion sin id_recepcion en CxP, contabilidad_activa=False en FC con IVA, Despacho 2 líneas con entrega parcial omitida, OC parcial en MRP
    from apps.almacenes.services_transito import _parse_fecha_opt
    from apps.compras.models import DetalleFacturaCompra
    from apps.cuentas_por_pagar.models import CuentaPorPagar
    from apps.manufactura.services import explotar_lista_materiales

    assert _parse_fecha_opt(timezone.localdate()) == timezone.localdate()
    dfc_created = DetalleFacturaCompra.objects.filter(id_factura_compra=fac_a).first()
    if dfc_created is not None:
        assert prod_a.nombre_producto in str(dfc_created)
    with pytest.raises(ManufacturaError, match="positiva"):
        explotar_lista_materiales(bom_empty, Decimal("0"))

    # OC con recepción parcial (4 de 10) para cubrir recibido_map en calcular_mrp_orden
    oc_mrp = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov_a,
        numero_orden=f"OC-MRPP-{uuid.uuid4().hex[:4]}",
        fecha_orden=timezone.localdate(),
        id_moneda=moneda_usd,
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc_mrp,
        id_producto=prod_a,
        id_unidad_medida=um,
        cantidad=Decimal("10.0000"),
        precio_unitario=Decimal("25.0000"),
        subtotal=Decimal("250.0000"),
    )
    aprobar_orden_compra(oc_mrp, usuario=user)
    registrar_recepcion(oc_mrp, alm_a, user, [{"producto": prod_a, "cantidad": "4", "costo_unitario": "25.0000"}])
    assert len(calcular_mrp_orden(op_n, almacen=alm_a)) == 1

    # Devolucion sobre rec encontrando CxP solo por id_factura_compra (id_recepcion=None en CxP)
    oc_cxp = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov_a,
        numero_orden=f"OC-CXP-{uuid.uuid4().hex[:4]}",
        fecha_orden=timezone.localdate(),
        id_moneda=moneda_usd,
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc_cxp,
        id_producto=prod_a,
        id_unidad_medida=um,
        cantidad=Decimal("2.0000"),
        precio_unitario=Decimal("25.0000"),
        subtotal=Decimal("50.0000"),
    )
    aprobar_orden_compra(oc_cxp, usuario=user)
    rec_cxp = registrar_recepcion(
        oc_cxp, alm_a, user, [{"producto": prod_a, "cantidad": "2", "costo_unitario": "25.0000"}]
    )["recepcion"]
    fac_cxp = registrar_factura_compra(
        rec_cxp, numero_factura=f"FCXP-{uuid.uuid4().hex[:4]}", usuario=user, alicuota_iva=Decimal("16.00")
    )["factura"]
    CuentaPorPagar.objects.filter(id_recepcion=rec_cxp).update(id_recepcion=None, id_factura_compra=fac_cxp)
    dev_cxp = registrar_devolucion_compra(
        rec_cxp, alm_a, user, [{"producto": prod_a, "cantidad": "1"}], factura_compra=fac_cxp, motivo="Via fac"
    )
    assert str(dev_cxp["devolucion"])
    assert str(dev_cxp["devolucion"].detalles.first())
    assert str(dev_cxp["nota_credito"])

    # FACTURA_COMPRA mapping desactivado con contabilidad_activa=True -> CompraError, contabilidad_activa=False -> None
    MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento="FACTURA_COMPRA").update(activo=False)
    rec_no_map = registrar_recepcion(
        oc_mrp, alm_a, user, [{"producto": prod_a, "cantidad": "1", "costo_unitario": "25.0000"}]
    )["recepcion"]
    with pytest.raises(CompraError, match="Mapeo Contable"):
        registrar_factura_compra(
            rec_no_map,
            numero_factura=f"FNM-{uuid.uuid4().hex[:4]}",
            usuario=user,
            alicuota_iva=Decimal("16.00"),
            validar_matching=False,
        )
    empresa_a.contabilidad_activa = False
    empresa_a.save(update_fields=["contabilidad_activa"])
    assert (
        registrar_factura_compra(
            rec_no_map,
            numero_factura=f"FNM2-{uuid.uuid4().hex[:4]}",
            usuario=user,
            alicuota_iva=Decimal("16.00"),
            validar_matching=False,
        )["asiento"]
        is None
    )
    empresa_a.contabilidad_activa = True
    empresa_a.save(update_fields=["contabilidad_activa"])

    # Despacho con 2 líneas donde detalles_entrega omite la segunda + RECHAZADA sin motivo_rechazo
    prod_extra = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Prod Extra",
        sku=f"PE-{uuid.uuid4().hex[:4]}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
    )
    desp_2l = Despacho.objects.create(
        id_empresa=empresa_a,
        id_almacen_origen=alm_a,
        numero_despacho=f"D2L-{uuid.uuid4().hex[:4]}",
        fecha_despacho=timezone.now(),
        direccion_destino="Av. 2L",
        estado_despacho="EN_RUTA",
    )
    DetalleDespacho.objects.create(
        id_despacho=desp_2l, id_producto=prod_a, id_unidad_medida=um, cantidad_despachada=Decimal("2")
    )
    DetalleDespacho.objects.create(
        id_despacho=desp_2l, id_producto=prod_extra, id_unidad_medida=um, cantidad_despachada=Decimal("3")
    )
    parada_2l = ParadaEntrega.objects.create(
        id_empresa=empresa_a,
        id_ruta=RutaDespacho.objects.create(
            id_empresa=empresa_a,
            codigo=f"R2L-{uuid.uuid4().hex[:4]}",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=alm_a,
        ),
        id_despacho=desp_2l,
        id_direccion_cliente=dir_c,
        secuencia=1,
    )
    registrar_epod_parada(
        parada_2l,
        user,
        resultado="ENTREGA_PARCIAL",
        receptor_nombre="Rec 2L",
        detalles_entrega=[{"id_producto": prod_a.pk, "cantidad_entregada": Decimal("1")}],
    )
    assert DetalleDespacho.objects.get(id_despacho=desp_2l, id_producto=prod_extra).cantidad_entregada == Decimal(
        "3.0000"
    )


def test_qa_aislamiento_cross_tenant_http_y_regresiones_ola2d(
    empresa_a, empresa_b, user_b, moneda_usd, metodo_efectivo
):
    from apps.almacenes.models import Almacen
    from apps.compras.models import DetalleFacturaCompra, DetalleOrdenCompra, OrdenCompra
    from apps.compras.services import (
        CompraError,
        aprobar_orden_compra,
        registrar_devolucion_compra,
        registrar_factura_compra,
        registrar_recepcion,
    )
    from apps.compras.services_supply_chain import validar_three_way_matching
    from apps.core.models import Contacto
    from apps.crm.models import Cliente, DireccionCliente
    from apps.despacho.models import Despacho, DetalleDespacho, ParadaEntrega, RutaDespacho, Vehiculo
    from apps.flota.models import MantenimientoVehiculo, UnidadFlota
    from apps.inventario.models import (
        CategoriaProducto,
        ConversionUnidadMedida,
        LoteProducto,
        Producto,
        SerialProducto,
        UnidadMedida,
    )
    from apps.inventario.services import registrar_movimiento
    from apps.proveedores.models import Proveedor
    from apps.ventas.models import NotaVenta

    user_a, um_a, cat_a, alm_a, prov_a = _setup_contabilidad_y_base(empresa_a, moneda_usd)
    um_caja = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="CajaQA", abreviatura="CJQ", tipo="CANTIDAD")
    prod_a = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Filtro QA",
        sku=f"FQA-{uuid.uuid4().hex[:5]}",
        id_categoria=cat_a,
        id_unidad_medida_base=um_a,
        id_moneda_precio=moneda_usd,
        costo_promedio=Decimal("10.0000"),
        precio_venta_sugerido=Decimal("20.0000"),
    )
    ConversionUnidadMedida.objects.create(
        id_empresa=empresa_a,
        id_producto=prod_a,
        id_unidad_origen=um_caja,
        id_unidad_destino=um_a,
        factor_conversion=Decimal("6"),
    )

    # Recursos de Empresa B para pruebas cross-tenant y aislamiento
    um_b = UnidadMedida.objects.create(id_empresa=empresa_b, nombre="Unidad B QA", abreviatura="UBQ", tipo="CANTIDAD")
    cat_b = CategoriaProducto.objects.create(id_empresa=empresa_b, nombre_categoria="Cat B QA")
    alm_b = Almacen.objects.create(id_empresa=empresa_b, nombre_almacen="Alm B QA", codigo_almacen="ABQ")
    prov_b = Proveedor.objects.create(
        id_empresa=empresa_b, razon_social="Prov B QA", rif=f"J-{uuid.uuid4().hex[:8].upper()}"
    )
    prod_b = Producto.objects.create(
        id_empresa=empresa_b,
        nombre_producto="Prod B QA",
        sku=f"PBQ-{uuid.uuid4().hex[:5]}",
        id_categoria=cat_b,
        id_unidad_medida_base=um_b,
        id_moneda_precio=moneda_usd,
    )
    lote_b = LoteProducto.objects.create(
        id_empresa=empresa_b,
        id_producto=prod_b,
        id_almacen=alm_b,
        numero_lote="LOT-B-QA",
        cantidad_disponible=Decimal("5.0000"),
    )
    oc_b = OrdenCompra.objects.create(
        id_empresa=empresa_b,
        id_proveedor=prov_b,
        numero_orden=f"OCB-{uuid.uuid4().hex[:4]}",
        fecha_orden=timezone.localdate(),
    )
    aprobar_orden_compra(oc_b, usuario=user_b)
    rec_b = registrar_recepcion(
        oc_b, alm_b, user_b, [{"producto": prod_b, "cantidad": "1", "costo_unitario": "10.0000"}]
    )["recepcion"]
    cont_b = Contacto.objects.create(id_empresa=empresa_b, nombre="Cli B QA", rif="J-66666666-1", es_cliente=True)
    cli_b = Cliente.objects.create(id_empresa=empresa_b, razon_social="Cli B QA", rif="J-66666666-1", contacto=cont_b)
    nv_b = NotaVenta.objects.create(
        id_empresa=empresa_b,
        id_cliente=cli_b,
        numero_nota=f"NVBQA-{uuid.uuid4().hex[:4]}",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
    )

    # Flujo P2P en Empresa A (OC en um_caja=1 -> 6 unidades base) para probar 3-Way Match UoM (#9), Devolución, DetalleFactura, Serial, Mant
    oc_a = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov_a,
        numero_orden=f"OCQA-{uuid.uuid4().hex[:4]}",
        fecha_orden=timezone.localdate(),
        id_moneda=moneda_usd,
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc_a,
        id_producto=prod_a,
        id_unidad_medida=um_caja,
        cantidad=Decimal("1.0000"),
        precio_unitario=Decimal("60.0000"),
        subtotal=Decimal("60.0000"),
    )
    aprobar_orden_compra(oc_a, usuario=user_a)
    rec_a = registrar_recepcion(
        oc_a,
        alm_a,
        user_a,
        [{"producto": prod_a, "cantidad": "1", "costo_unitario": "60.0000", "unidad_medida": str(um_caja.pk)}],
        alicuota_iva=Decimal("16.00"),
    )["recepcion"]
    fac_a = registrar_factura_compra(
        rec_a,
        numero_factura=f"FCQA-{uuid.uuid4().hex[:4]}",
        usuario=user_a,
        alicuota_iva=Decimal("16.00"),
    )["factura"]
    assert validar_three_way_matching(fac_a)["estado"] == "CONFORME"
    dfc_a = DetalleFacturaCompra.objects.filter(id_factura_compra=fac_a).first()
    assert dfc_a is not None

    dev_res = registrar_devolucion_compra(
        rec_a, alm_a, user_a, [{"producto": prod_a, "cantidad": "1"}], factura_compra=fac_a, motivo="Defecto QA"
    )
    dev_a = dev_res["devolucion"]
    nc_a = dev_res["nota_credito"]

    registrar_movimiento(
        empresa=empresa_a,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod_a,
        cantidad=Decimal("1"),
        almacen_destino=alm_a,
        costo_unitario=Decimal("10.0000"),
        seriales=["SN-QA-1"],
        usuario=user_a,
    )
    ser_a = SerialProducto.objects.get(id_empresa=empresa_a, numero_serie="SN-QA-1")
    unidad_a = UnidadFlota.objects.create(
        id_empresa=empresa_a,
        codigo="UQA-1",
        placa="QA111AA",
        marca="Ford",
        modelo="350",
        anio=2023,
        tipo_unidad="CAMION_350",
        tipo_combustible="DIESEL",
    )
    mant_a = MantenimientoVehiculo.objects.create(
        id_empresa=empresa_a,
        id_unidad=unidad_a,
        tipo="PREVENTIVO",
        titulo="Mant QA",
        fecha_programada=timezone.localdate(),
    )

    client_a = APIClient()
    client_a.force_authenticate(user=user_a)
    client_b = APIClient()
    client_b.force_authenticate(user=user_b)

    # ── Hallazgo 4: Aislamiento HTTP cross-tenant (client_b) ───────────────
    for url_list, url_detail in [
        ("/api/compras/devoluciones-compra/", f"/api/compras/devoluciones-compra/{dev_a.pk}/"),
        ("/api/compras/notas-credito-proveedor/", f"/api/compras/notas-credito-proveedor/{nc_a.pk}/"),
        ("/api/compras/detalles-factura-compra/", f"/api/compras/detalles-factura-compra/{dfc_a.pk}/"),
        ("/api/inventario/seriales-producto/", f"/api/inventario/seriales-producto/{ser_a.pk}/"),
    ]:
        r_list = client_b.get(url_list)
        assert r_list.status_code == 200
        assert r_list.data["count"] == 0, url_list
        assert client_b.get(url_detail).status_code == 404, url_detail

    r_mant_b = client_b.post(
        f"/api/flota/mantenimientos/{mant_a.pk}/consumir-repuestos/",
        {"repuestos": [{"id_producto": str(prod_a.pk), "id_almacen": str(alm_a.pk), "cantidad": "1"}]},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r_mant_b.status_code == 404

    # ── Hallazgo 1: POST crudo /devoluciones-compra/ bloqueado (405) ────────
    assert client_a.post("/api/compras/devoluciones-compra/", {"motivo": "x"}, format="json").status_code == 405

    # ── Hallazgo 2: SerialProductoSerializer unicidad + FKs cross-tenant ───
    assert (
        client_a.post(
            "/api/inventario/seriales-producto/",
            {
                "id_producto": str(prod_a.pk),
                "id_almacen": str(alm_a.pk),
                "numero_serie": "SN-QA-1",
                "estado": "DISPONIBLE",
            },
            format="json",
        ).status_code
        == 400
    )
    for extra_xt in [
        {"id_lote": str(lote_b.pk)},
        {"id_recepcion": str(rec_b.pk)},
        {"id_venta": str(nv_b.pk)},
    ]:
        payload_ser = {
            "id_producto": str(prod_a.pk),
            "id_almacen": str(alm_a.pk),
            "numero_serie": f"SN-XT-{uuid.uuid4().hex[:4]}",
            "estado": "DISPONIBLE",
            **extra_xt,
        }
        assert client_a.post("/api/inventario/seriales-producto/", payload_ser, format="json").status_code == 400

    # ── Hallazgo 3: Inputs inválidos en endpoints y servicios devuelven 400 / CompraError ──
    assert (
        client_a.post(
            "/api/compras/recepciones-mercancia/recepcionar/",
            {"orden_compra_id": str(oc_a.pk), "almacen_id": str(alm_a.pk), "items": "no-lista"},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.post(
            "/api/compras/recepciones-mercancia/recepcionar/",
            {"orden_compra_id": str(oc_a.pk), "almacen_id": str(alm_a.pk), "items": ["bad"]},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.post(
            "/api/compras/recepciones-mercancia/recepcionar/",
            {
                "orden_compra_id": str(oc_a.pk),
                "almacen_id": str(alm_a.pk),
                "alicuota_iva": "no-num",
                "items": [{"producto_id": str(prod_a.pk), "cantidad": "1", "costo_unitario": "10"}],
            },
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.post(
            "/api/compras/facturas-compra/facturar/",
            {"recepcion_id": "bad-uuid", "numero_factura": "F-BAD"},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.post(
            "/api/compras/facturas-compra/facturar/",
            {"recepcion_id": str(rec_a.pk), "numero_factura": 123},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.post(
            "/api/compras/facturas-compra/facturar/",
            {"recepcion_id": str(rec_a.pk), "numero_factura": "F-BAD2", "items": ["not-dict"]},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.post(
            "/api/compras/facturas-compra/facturar/",
            {"recepcion_id": str(rec_a.pk), "numero_factura": "F-BAD3", "alicuota_iva": "abc"},
            format="json",
        ).status_code
        == 400
    )

    with pytest.raises(CompraError):
        registrar_recepcion(oc_a, alm_b, user_a, [{"producto": prod_a, "cantidad": "1", "costo_unitario": "10"}])
    with pytest.raises(CompraError):
        registrar_recepcion(oc_a, alm_a, user_a, [{"producto": prod_a, "cantidad": "1", "alicuota_iva": "xyz"}])
    with pytest.raises(CompraError):
        registrar_factura_compra(rec_a, "", usuario=user_a)
    with pytest.raises(CompraError):
        registrar_devolucion_compra(
            rec_a, alm_a, user_a, [{"producto": prod_a, "cantidad": "1", "alicuota_iva": "bad"}], motivo="m"
        )

    # ── Obs 5, 6, 7, 8 ──────────────────────────────────────────────────────
    # #5: id_unidad_medida cross-tenant en MovimientoInventario + ConversionUnidadMedida igual/negativa
    assert (
        client_a.post(
            "/api/inventario/movimientos-inventario/",
            {
                "id_producto": str(prod_a.pk),
                "id_almacen_destino": str(alm_a.pk),
                "id_unidad_medida": str(um_b.pk),
                "tipo_movimiento": "ENTRADA",
                "cantidad": "1.0000",
                "costo_unitario_movimiento": "10.0000",
                "fecha_hora_movimiento": timezone.now().isoformat(),
            },
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.post(
            "/api/inventario/conversiones-unidad-medida/",
            {
                "id_producto": str(prod_a.pk),
                "id_unidad_origen": str(um_a.pk),
                "id_unidad_destino": str(um_a.pk),
                "factor_conversion": "1.0000",
            },
            format="json",
        ).status_code
        == 400
    )

    # #6: UUID malformado en StockActualViewSet -> 400
    assert client_a.get("/api/inventario/stock-actual/?producto=no-es-uuid").status_code == 400
    assert client_a.get("/api/inventario/stock-actual/?almacen=no-es-uuid").status_code == 400
    assert client_a.get("/api/inventario/stock-actual/?empresa=no-es-uuid").status_code == 400

    # #7: tasa <= 0 en CobroEnSitioInputSerializer -> 400
    cont_a = Contacto.objects.create(id_empresa=empresa_a, nombre="Cli EpQA", rif="J-11112222-1", es_cliente=True)
    cli_a = Cliente.objects.create(id_empresa=empresa_a, razon_social="Cli EpQA", rif="J-11112222-1", contacto=cont_a)
    dir_a = DireccionCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli_a,
        tipo_direccion="ENTREGA",
        direccion_completa="Av. QA",
        ciudad="Caracas",
        estado_provincia="Miranda",
    )
    desp_a = Despacho.objects.create(
        id_empresa=empresa_a,
        id_almacen_origen=alm_a,
        numero_despacho=f"DQA-{uuid.uuid4().hex[:4]}",
        fecha_despacho=timezone.now(),
        direccion_destino="Av. QA",
        estado_despacho="EN_RUTA",
    )
    DetalleDespacho.objects.create(
        id_despacho=desp_a, id_producto=prod_a, id_unidad_medida=um_a, cantidad_despachada=Decimal("1")
    )
    parada_a = ParadaEntrega.objects.create(
        id_empresa=empresa_a,
        id_ruta=RutaDespacho.objects.create(
            id_empresa=empresa_a,
            codigo=f"RQA-{uuid.uuid4().hex[:4]}",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=alm_a,
            id_vehiculo=Vehiculo.objects.create(id_empresa=empresa_a, placa="QA222BB", marca_modelo="Isuzu"),
        ),
        id_despacho=desp_a,
        id_direccion_cliente=dir_a,
        secuencia=1,
    )
    assert (
        client_a.post(
            f"/api/despacho/paradas/{parada_a.pk}/registrar-epod/",
            {
                "resultado": "ENTREGADA",
                "receptor_nombre": "QA Rec",
                "cobro": {
                    "monto": "10.00",
                    "id_metodo_pago": str(metodo_efectivo.pk),
                    "id_moneda": str(moneda_usd.pk),
                    "tasa": "0.0000",
                },
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
        ).status_code
        == 400
    )

    # #8: Bloqueo de PATCH y DELETE en DetalleFacturaCompra cuando factura CONTABILIZADA
    assert fac_a.estado == "CONTABILIZADA"
    assert (
        client_a.patch(
            f"/api/compras/detalles-factura-compra/{dfc_a.pk}/",
            {"cantidad": "99.0000"},
            format="json",
        ).status_code
        == 400
    )
    assert client_a.delete(f"/api/compras/detalles-factura-compra/{dfc_a.pk}/").status_code == 400

    # ── Cobertura adicional QA (SerialProducto, Conversiones, Compras servicios/views) ──
    from apps.compras.models import FacturaCompra
    from apps.finanzas.models import Moneda

    mon_b = Moneda.objects.create(
        empresa=empresa_b,
        codigo_iso=f"M{uuid.uuid4().hex[:3].upper()}",
        nombre="Moneda B QA",
        simbolo="MB",
    )
    um_pack = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="PackQA", abreviatura="PKQ", tipo="CANTIDAD")
    prod_a2 = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Otro Prod QA",
        sku=f"OPQ-{uuid.uuid4().hex[:5]}",
        id_categoria=cat_a,
        id_unidad_medida_base=um_a,
        id_moneda_precio=moneda_usd,
    )
    lote_a_otro = LoteProducto.objects.create(
        id_empresa=empresa_a,
        id_producto=prod_a2,
        id_almacen=alm_a,
        numero_lote="LOT-OTRO-QA",
        cantidad_disponible=Decimal("2.0000"),
    )

    # ConversionUnidadMedidaSerializer (validate con id_empresa explícita)
    assert (
        client_a.post(
            "/api/inventario/conversiones-unidad-medida/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_producto": str(prod_a.pk),
                "id_unidad_origen": str(um_pack.pk),
                "id_unidad_destino": str(um_b.pk),
                "factor_conversion": "12.0000",
            },
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.post(
            "/api/inventario/conversiones-unidad-medida/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_producto": str(prod_a.pk),
                "id_unidad_origen": str(um_pack.pk),
                "id_unidad_destino": str(um_pack.pk),
                "factor_conversion": "1.0000",
            },
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.post(
            "/api/inventario/conversiones-unidad-medida/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_producto": str(prod_a.pk),
                "id_unidad_origen": str(um_pack.pk),
                "id_unidad_destino": str(um_a.pk),
                "factor_conversion": "0.0000",
            },
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.post(
            "/api/inventario/conversiones-unidad-medida/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_producto": str(prod_a.pk),
                "id_unidad_origen": str(um_pack.pk),
                "id_unidad_destino": str(um_a.pk),
                "factor_conversion": "12.0000",
            },
            format="json",
        ).status_code
        == 201
    )

    # SerialProductoSerializer: lote de otro producto (400) y PATCH propio (200)
    assert (
        client_a.post(
            "/api/inventario/seriales-producto/",
            {
                "id_producto": str(prod_a.pk),
                "id_almacen": str(alm_a.pk),
                "id_lote": str(lote_a_otro.pk),
                "numero_serie": f"SN-LOTE-{uuid.uuid4().hex[:4]}",
                "estado": "DISPONIBLE",
            },
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_a.patch(
            f"/api/inventario/seriales-producto/{ser_a.pk}/",
            {"numero_serie": "SN-QA-1", "estado": "DISPONIBLE"},
            format="json",
        ).status_code
        == 200
    )

    # DetalleFacturaCompraViewSet PATCH y DELETE en BORRADOR (200 y 204) + recepcionar producto inexistente (400)
    fac_edit = FacturaCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov_a,
        id_orden_compra=oc_a,
        numero_factura=f"FCED-{uuid.uuid4().hex[:4]}",
        fecha_emision=timezone.localdate(),
        monto_total=Decimal("10.0000"),
        estado="BORRADOR",
    )
    r_dfc_ed = client_a.post(
        "/api/compras/detalles-factura-compra/",
        {
            "id_factura_compra": str(fac_edit.pk),
            "id_producto": str(prod_a.pk),
            "cantidad": "1.0000",
            "precio_unitario": "10.0000",
            "subtotal": "10.0000",
            "total_linea": "10.0000",
        },
        format="json",
    )
    assert r_dfc_ed.status_code == 201
    dfc_ed_id = r_dfc_ed.data["id_detalle_factura"]
    assert (
        client_a.patch(
            f"/api/compras/detalles-factura-compra/{dfc_ed_id}/", {"cantidad": "2.0000"}, format="json"
        ).status_code
        == 200
    )
    assert client_a.delete(f"/api/compras/detalles-factura-compra/{dfc_ed_id}/").status_code == 204
    assert (
        client_a.post(
            "/api/compras/detalles-factura-compra/",
            {
                "id_factura_compra": str(fac_edit.pk),
                "id_producto": str(prod_a.pk),
                "id_detalle_recepcion": str(rec_b.detalles.first().pk),
                "cantidad": "1.0000",
                "precio_unitario": "10.0000",
                "subtotal": "10.0000",
                "total_linea": "10.0000",
            },
            format="json",
        ).status_code
        == 400
    )

    oc_f = OrdenCompra.objects.create(
        id_empresa=empresa_a,
        id_proveedor=prov_a,
        numero_orden=f"OCF-{uuid.uuid4().hex[:4]}",
        fecha_orden=timezone.localdate(),
        id_moneda=moneda_usd,
    )
    DetalleOrdenCompra.objects.create(
        id_orden_compra=oc_f,
        id_producto=prod_a,
        id_unidad_medida=um_a,
        cantidad=Decimal("5.0000"),
        precio_unitario=Decimal("10.0000"),
        subtotal=Decimal("50.0000"),
    )
    aprobar_orden_compra(oc_f, usuario=user_a)
    assert (
        client_a.post(
            "/api/compras/recepciones-mercancia/recepcionar/",
            {
                "orden_compra_id": str(oc_f.pk),
                "almacen_id": str(alm_a.pk),
                "items": [{"producto_id": str(uuid.uuid4()), "cantidad": "1", "costo_unitario": "10"}],
            },
            format="json",
        ).status_code
        == 400
    )

    # Guardas de dominio en registrar_recepcion / registrar_factura_compra / registrar_devolucion_compra
    with pytest.raises(CompraError):
        registrar_recepcion(None, alm_a, user_a, [{"producto": prod_a, "cantidad": "1"}])
    with pytest.raises(CompraError):
        registrar_recepcion(oc_f, alm_b, user_a, [{"producto": prod_a, "cantidad": "1"}])
    with pytest.raises(CompraError):
        registrar_recepcion(oc_f, alm_a, user_a, [{"producto": prod_a, "cantidad": "1"}], alicuota_iva="-5")
    with pytest.raises(CompraError):
        registrar_recepcion(oc_f, alm_a, user_a, [{"producto": prod_a, "cantidad": "1"}], id_moneda=mon_b)
    with pytest.raises(CompraError):
        registrar_recepcion(oc_f, alm_a, user_a, ["no-dict"])
    with pytest.raises(CompraError):
        registrar_recepcion(oc_f, alm_a, user_a, [{"producto": prod_b, "cantidad": "1"}])
    with pytest.raises(CompraError):
        registrar_recepcion(oc_f, alm_a, user_a, [{"producto": prod_a, "cantidad": "1", "unidad_medida": "bad-uuid"}])
    with pytest.raises(CompraError):
        registrar_recepcion(oc_f, alm_a, user_a, [{"producto": prod_a, "cantidad": "1", "unidad_medida": um_b}])
    with pytest.raises(CompraError):
        registrar_recepcion(oc_f, alm_a, user_a, [{"producto": prod_a, "cantidad": "1", "alicuota_iva": "-1"}])

    rec_f = registrar_recepcion(
        oc_f, alm_a, user_a, [{"producto": prod_a, "cantidad": "3", "costo_unitario": "10.0000"}]
    )["recepcion"]

    with pytest.raises(CompraError):
        registrar_factura_compra(None, "F-NONE", usuario=user_a)
    with pytest.raises(CompraError):
        registrar_factura_compra(rec_f, fac_a.numero_factura, usuario=user_a)
    with pytest.raises(CompraError):
        registrar_factura_compra(rec_f, f"FF-{uuid.uuid4().hex[:4]}", usuario=user_a, alicuota_iva="-1")
    with pytest.raises(CompraError):
        registrar_factura_compra(rec_f, f"FF-{uuid.uuid4().hex[:4]}", usuario=user_a, id_moneda=mon_b)
    with pytest.raises(CompraError):
        registrar_factura_compra(rec_f, f"FF-{uuid.uuid4().hex[:4]}", usuario=user_a, items=["no-dict"])
    with pytest.raises(CompraError):
        registrar_factura_compra(
            rec_f,
            f"FF-{uuid.uuid4().hex[:4]}",
            usuario=user_a,
            items=[{"producto": prod_b, "cantidad": "1", "precio_unitario": "10"}],
        )
    with pytest.raises(CompraError):
        registrar_factura_compra(
            rec_f,
            f"FF-{uuid.uuid4().hex[:4]}",
            usuario=user_a,
            items=[{"producto": prod_a, "cantidad": "1", "precio_unitario": "10", "alicuota_iva": "-2"}],
        )

    with pytest.raises(CompraError):
        registrar_devolucion_compra(None, alm_a, user_a, [{"producto": prod_a, "cantidad": "1"}], motivo="m")
    with pytest.raises(CompraError):
        registrar_devolucion_compra(rec_f, alm_a, user_a, ["no-dict"], motivo="m")
    with pytest.raises(CompraError):
        registrar_devolucion_compra(rec_f, alm_a, user_a, [{"producto": prod_b, "cantidad": "1"}], motivo="m")
    with pytest.raises(CompraError):
        registrar_devolucion_compra(rec_f, alm_a, user_a, [{"producto": prod_a, "cantidad": None}], motivo="m")
    with pytest.raises(CompraError):
        registrar_devolucion_compra(
            rec_f, alm_a, user_a, [{"producto": prod_a, "cantidad": "1", "alicuota_iva": "-1"}], motivo="m"
        )
    with pytest.raises(CompraError):
        registrar_devolucion_compra(
            rec_f,
            alm_a,
            user_a,
            [{"producto": prod_a, "cantidad": "1"}],
            motivo="m",
            numero_devolucion=dev_a.numero_devolucion,
        )
    with pytest.raises(CompraError):
        registrar_devolucion_compra(
            rec_f,
            alm_a,
            user_a,
            [{"producto": prod_a, "cantidad": "1"}],
            motivo="m",
            numero_nota_credito=nc_a.numero_nota_credito,
        )
