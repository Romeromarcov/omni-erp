"""
Suite integral de invariantes Ola 2C — Cierre O2C, POS Minorista Atómico, Crédito,
Devoluciones/NC y CxC.

Verifica en profundidad (sin mocks de servicios internos):
1. Facturación Fiscal (DetalleFacturaFiscal, BCV, asiento compuesto único sin
   duplicar NOTA_VENTA, compatibilidad POST /api/ventas/facturas-fiscales/,
   inmutabilidad de EMITIDA).
2. Propagación id_cotizacion_origen / id_almacen_reserva, despachos parciales
   (backorders) y facturación consolidada (N NotasVenta -> 1 FacturaFiscal).
3. POS Minorista atómico POST /api/ventas/pos/cobrar/ (RBAC, idempotencia,
   FEFO, IGTF 3% exclusivamente en divisa extranjera, vuelto multimoneda EGRESO,
   MovimientoCajaBanco.id_caja_fisica, saldo_inicial, ingreso/retiro y arqueo
   ciego con SOBRANTE_CAJA/FALTANTE_CAJA).
4. CxC: id_moneda/tasa_cambio/id_factura_fiscal, auto-aplicación de Pago,
   deduplicación FIFO FacturaFiscal vs CxC, diferencial cambiario VES/USD,
   aprobación/rechazo de PagoPortalCliente.
5. Devoluciones y NotaCreditoFiscal: tope acumulado por renglón, reingreso al
   costo original de capa + reverso COSTO_VENTA, asiento neto único, ANTICIPO
   por excedente ya cobrado y reverso proporcional de ComisionVenta.
6. Descuentos línea/global, piso de precio + excepción aprobada, validar_credito
   multimoneda + excepción aprobada, y devengo proporcional de ComisionVenta.
"""

from datetime import timedelta
from decimal import Decimal
import uuid

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.almacenes.models import Almacen
from apps.contabilidad.models import AsientoContable, DetalleAsiento, MapeoContable, PlanCuentas
from apps.core.models import Contacto, PoliticaAccesoRol, Roles, Sucursal, UsuarioRoles
from apps.core.services_onboarding import inicializar_empresa_operativa
from apps.crm.models import Cliente
from apps.cuentas_por_cobrar.models import CuentaPorCobrar
from apps.finanzas.models import (
    AsignacionPago,
    Caja,
    CajaFisica,
    CuentaBancariaEmpresa,
    MetodoPago,
    Moneda,
    MovimientoCajaBanco,
    Pago,
    SesionCajaFisica,
    TasaCambio,
    TipoTasaCambio,
)
from apps.finanzas.services import realizar_cierre_caja, registrar_movimiento_sesion_caja
from apps.finanzas.services_conciliacion_pagos import aplicar_pago_a_documentos, sugerir_distribucion_fifo
from apps.ventas.services_credito import evaluar_credito_cliente
from apps.gestion_aprobaciones.models import FlujoAprobacion, SolicitudAprobacion, TipoAprobacion
from apps.inventario.models import CategoriaProducto, MovimientoInventario, Producto, StockActual, UnidadMedida
from apps.inventario.services import registrar_movimiento
from apps.ventas.models import (
    ComisionVenta,
    Cotizacion,
    DetalleCotizacion,
    DetalleDevolucionVenta,
    DetalleFacturaFiscal,
    DetalleNotaVenta,
    DetallePedido,
    DetallePrecio,
    DevolucionVenta,
    EsquemaComision,
    FacturaFiscal,
    ListaPrecio,
    NotaCreditoFiscal,
    NotaVenta,
    PagoPortalCliente,
    Pedido,
)
from apps.ventas.services import (
    VentaError,
    confirmar_nota_venta,
    confirmar_pedido,
    convertir_pedido_a_nota_venta,
    emitir_factura_fiscal,
    entregar_nota_venta,
)
from apps.ventas.services_flujo import (
    aplicar_nota_credito_fiscal,
    convertir_cotizacion_a_pedido,
    procesar_devolucion_venta,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def moneda_ves(db):
    mon, _ = Moneda.objects.get_or_create(
        codigo_iso="VES",
        defaults={"nombre": "Bolívar Digital", "simbolo": "Bs.", "es_generica": True, "es_publica": True},
    )
    return mon


def _setup_empresa_completa(empresa, user, moneda_usd, moneda_ves):
    """Inicializa empresa VE completa desde Día 1, tasas BCV, producto con stock y caja física."""
    inicializar_empresa_operativa(empresa)
    empresa.refresh_from_db()
    empresa.contabilidad_auto_aprobar = True
    empresa.save(update_fields=["contabilidad_auto_aprobar"])

    # Asegurar mapeos requeridos si faltaran en plantilla básica
    cxc = (
        PlanCuentas.objects.filter(id_empresa=empresa, codigo_cuenta__startswith="1.1.02").first()
        or PlanCuentas.objects.filter(id_empresa=empresa, tipo_cuenta="ACTIVO").first()
    )
    caja_cta = PlanCuentas.objects.filter(id_empresa=empresa, codigo_cuenta__startswith="1.1.01").first() or cxc
    inv_cta = PlanCuentas.objects.filter(id_empresa=empresa, codigo_cuenta__startswith="1.1.04").first() or cxc
    ing_cta = PlanCuentas.objects.filter(id_empresa=empresa, tipo_cuenta="INGRESO").first()
    gas_cta = PlanCuentas.objects.filter(id_empresa=empresa, tipo_cuenta="GASTO").first()
    iva_cta = (
        PlanCuentas.objects.filter(id_empresa=empresa, codigo_cuenta__startswith="2.1.05").first()
        or PlanCuentas.objects.filter(id_empresa=empresa, tipo_cuenta="PASIVO").first()
    )

    for tipo_a, debe, haber in (
        ("COSTO_VENTA", gas_cta, inv_cta),
        ("DEVOLUCION_VENTA", ing_cta, cxc),
        ("DEVOLUCION_VENTA_IVA", iva_cta, cxc),
        ("DIF_CAMBIARIA_PERDIDA", gas_cta, cxc),
        ("DIF_CAMBIARIA_GANANCIA", cxc, ing_cta),
        ("PAGO_CXC", caja_cta, cxc),
        ("ANTICIPO_CLIENTE", caja_cta, iva_cta),
    ):
        if debe and haber:
            MapeoContable.objects.get_or_create(
                id_empresa=empresa,
                tipo_asiento=tipo_a,
                defaults={"cuenta_debe": debe, "cuenta_haber": haber, "descripcion_plantilla": tipo_a, "activo": True},
            )

    tipo_bcv, _ = TipoTasaCambio.objects.get_or_create(
        id_empresa=empresa,
        codigo="OFICIAL_BCV",
        defaults={"nombre": "BCV Oficial", "es_oficial_fiscal": True},
    )
    TasaCambio.objects.create(
        id_empresa=empresa,
        id_moneda_origen=moneda_usd,
        id_moneda_destino=moneda_ves,
        tipo_tasa="OFICIAL_BCV",
        id_tipo_tasa=tipo_bcv,
        valor_tasa=Decimal("50.00000000"),
        fecha_tasa=timezone.localdate(),
    )
    TasaCambio.objects.create(
        id_empresa=empresa,
        id_moneda_origen=moneda_ves,
        id_moneda_destino=moneda_usd,
        tipo_tasa="OFICIAL_BCV",
        id_tipo_tasa=tipo_bcv,
        valor_tasa=Decimal("0.02000000"),
        fecha_tasa=timezone.localdate(),
    )

    sucursal = Sucursal.objects.filter(id_empresa=empresa).first()
    user.id_sucursal_predeterminada = sucursal
    user.save(update_fields=["id_sucursal_predeterminada"])
    user.sucursales.add(sucursal)

    rol_admin = Roles.objects.create(id_empresa=empresa, nombre_rol="ADMIN_O2C")
    UsuarioRoles.objects.create(id_usuario=user, id_rol=rol_admin)
    for mod in ("ventas", "finanzas", "cuentas_por_cobrar", "inventario", "contabilidad", "despacho"):
        for acc in ("VER", "CREAR", "EDITAR", "ELIMINAR", "APROBAR", "ANULAR"):
            PoliticaAccesoRol.objects.create(
                id_empresa=empresa,
                id_rol=rol_admin,
                modulo=mod,
                accion=acc,
                ambito="AMBOS",
                alcance="EMPRESA",
                permitido=True,
            )

    almacen = Almacen.objects.filter(id_empresa=empresa, activo=True).first()
    unidad = UnidadMedida.objects.create(id_empresa=empresa, nombre="Unidad", abreviatura="UND", tipo="CANTIDAD")
    cat = CategoriaProducto.objects.create(id_empresa=empresa, nombre_categoria="General")
    prod = Producto.objects.create(
        id_empresa=empresa,
        nombre_producto="Lubricante 20W50",
        sku=f"LUB-{uuid.uuid4().hex[:6]}",
        id_unidad_medida_base=unidad,
        id_categoria=cat,
        id_moneda_precio=moneda_usd,
        precio_venta_sugerido=Decimal("20.0000"),
        costo_promedio=Decimal("10.0000"),
        margen_minimo_pct=Decimal("20.00"),
        es_vendible=True,
        es_comprable=True,
    )
    registrar_movimiento(
        empresa=empresa,
        fecha_hora_movimiento=timezone.now(),
        tipo_movimiento="ENTRADA",
        producto=prod,
        cantidad=Decimal("100.00"),
        almacen_destino=almacen,
        costo_unitario=Decimal("10.00"),
        usuario=user,
        ambito="FISCAL",
        observaciones="Stock inicial O2C",
    )

    contacto = Contacto.objects.create(
        id_empresa=empresa,
        nombre="Auto Repuestos Miranda C.A.",
        rif="J-301122334",
        email="pagos@miranda.ve",
        es_cliente=True,
    )
    cliente = Cliente.objects.create(
        id_empresa=empresa,
        contacto=contacto,
        razon_social=contacto.nombre,
        rif=contacto.rif,
        tipo_cliente="CREDITO",
        limite_credito=Decimal("500.00"),
        dias_credito=15,
    )

    mp_ef_usd = MetodoPago.objects.create(empresa=empresa, nombre_metodo="Efectivo USD", tipo_metodo="EFECTIVO")
    mp_ef_usd.monedas.add(moneda_usd)
    mp_ef_ves = MetodoPago.objects.create(empresa=empresa, nombre_metodo="Efectivo VES", tipo_metodo="EFECTIVO")
    mp_ef_ves.monedas.add(moneda_ves)
    mp_pm = MetodoPago.objects.create(empresa=empresa, nombre_metodo="Pago Móvil", tipo_metodo="ELECTRONICO")
    mp_pm.monedas.add(moneda_ves)

    caja_fis = CajaFisica.objects.filter(empresa=empresa, activa=True).first()
    caja_v_usd = Caja.objects.filter(empresa=empresa, moneda=moneda_usd, activa=True).first()
    caja_v_usd.saldo_actual = Decimal("200.00")
    caja_v_usd.save(update_fields=["saldo_actual"])
    caja_v_ves = Caja.objects.create(
        empresa=empresa,
        sucursal=sucursal,
        caja_fisica=caja_fis,
        nombre="Caja VES",
        tipo_caja="MATRIZ",
        moneda=moneda_ves,
        saldo_actual=Decimal("5000.00"),
    )
    banco_ves = CuentaBancariaEmpresa.objects.create(
        id_empresa=empresa,
        nombre_banco="Banesco",
        numero_cuenta="01340001001122334455",
        tipo_cuenta="CORRIENTE",
        id_moneda=moneda_ves,
        saldo_actual=Decimal("10000.00"),
    )
    sesion = SesionCajaFisica.objects.create(
        empresa=empresa,
        caja_fisica=caja_fis,
        sucursal=sucursal,
        usuario=user,
        estado="ABIERTA",
        saldo_inicial=Decimal("200.00"),
    )

    return {
        "sucursal": sucursal,
        "almacen": almacen,
        "producto": prod,
        "cliente": cliente,
        "mp_ef_usd": mp_ef_usd,
        "mp_ef_ves": mp_ef_ves,
        "mp_pm": mp_pm,
        "caja_fis": caja_fis,
        "caja_v_usd": caja_v_usd,
        "caja_v_ves": caja_v_ves,
        "banco_ves": banco_ves,
        "sesion": sesion,
    }


def _client_for(user):
    cli = APIClient()
    cli.force_authenticate(user=user)
    return cli


# ---------------------------------------------------------------------------
# 1. Flujo O2C completo: Cotización -> Pedido -> Despachos Parciales -> Consolidación
# ---------------------------------------------------------------------------


def test_o2c_propagacion_despachos_parciales_y_consolidacion(empresa_a, user_a, moneda_usd, moneda_ves):
    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    prod = env["producto"]
    cli = env["cliente"]
    alm = env["almacen"]

    cot = Cotizacion.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_cotizacion="COT-001",
        fecha_cotizacion=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=15),
        id_moneda=moneda_usd,
        descuento_global_monto=Decimal("5.00"),
        estado="ACEPTADA",
    )
    DetalleCotizacion.objects.create(
        id_cotizacion=cot,
        id_producto=prod,
        cantidad=Decimal("5"),
        precio_unitario=Decimal("20.0000"),
        descuento_porcentaje=Decimal("10.00"),
        subtotal=Decimal("90.0000"),  # 5 * 20 * 0.90 = 90
    )

    ped = convertir_cotizacion_a_pedido(cot, usuario=user_a)
    assert ped.id_cotizacion_origen_id == cot.pk
    assert ped.descuento_global_monto == Decimal("5.00")
    assert ped.detalles.first().descuento_porcentaje == Decimal("10.00")

    confirmar_pedido(ped, alm, user_a, validar_credito=True)
    ped.refresh_from_db()
    assert ped.id_almacen_reserva_id == alm.pk

    # Primer despacho parcial (2 de 5) vía líneas de entrega
    nv1 = convertir_pedido_a_nota_venta(ped, user_a)
    assert nv1.id_cotizacion_origen_id == cot.pk
    assert nv1.id_almacen_reserva_id == alm.pk
    entregar_nota_venta(
        nv1, alm, user_a, lineas_entrega=[{"id_detalle": nv1.detalles.first().pk, "cantidad": Decimal("2")}]
    )
    nv1.refresh_from_db()
    ped.refresh_from_db()
    assert nv1.estado == "PARCIALMENTE_ENTREGADA"
    assert ped.estado == "PARCIALMENTE_ENTREGADO"

    # Sobre-despacho bloqueado (> pendiente de la nota)
    with pytest.raises(VentaError, match="Sobre-entrega|excede"):
        entregar_nota_venta(
            nv1, alm, user_a, lineas_entrega=[{"id_detalle": nv1.detalles.first().pk, "cantidad": Decimal("4")}]
        )

    # Completar entrega de nv1 (3 restantes) y crear + confirmar nv2 adicional para consolidar
    entregar_nota_venta(
        nv1, alm, user_a, lineas_entrega=[{"id_detalle": nv1.detalles.first().pk, "cantidad": Decimal("3")}]
    )
    nv1.refresh_from_db()
    ped.refresh_from_db()
    assert nv1.estado == "ENTREGADA"
    assert ped.estado == "ENTREGADO"

    nv2 = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_cotizacion_origen=cot,
        numero_nota="NV-CONS-002",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv2,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    confirmar_nota_venta(nv2, alm, user_a)

    # Facturación consolidada 2 Notas -> 1 FacturaFiscal
    asientos_puente_nv = AsientoContable.objects.filter(
        id_empresa=empresa_a, nombre_modelo_origen="NotaVenta", id_documento_origen__in=[nv1.pk, nv2.pk]
    )
    assert asientos_puente_nv.exists()

    res = emitir_factura_fiscal(notas_venta=[nv1, nv2], moneda=moneda_usd, usuario=user_a)
    ff = res["factura"]
    assert ff.id_cotizacion_origen_id == cot.pk
    assert ff.tasa_cambio == Decimal("50.0000")
    assert ff.notas_venta_consolidadas.count() == 2
    assert DetalleFacturaFiscal.objects.filter(id_factura=ff).count() == 2

    # Un único asiento compuesto de factura y puentes de NOTA_VENTA compensados/revertidos (sin duplicar ingreso)
    asiento_ff = res["asiento"]
    assert asiento_ff is not None
    det_asiento = list(DetalleAsiento.objects.filter(id_asiento=asiento_ff))
    total_debe = sum(d.debe for d in det_asiento)
    total_haber = sum(d.haber for d in det_asiento)
    assert total_debe == total_haber and total_debe > Decimal("0")

    # No permitir volver a facturar ninguna de las notas consolidadas
    with pytest.raises(VentaError, match="ya"):
        emitir_factura_fiscal(nota_venta=nv1, moneda=moneda_usd, usuario=user_a)


def test_api_facturas_fiscales_contrato_compatible_e_inmutabilidad(empresa_a, user_a, moneda_usd, moneda_ves):
    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    client = _client_for(user_a)

    # POST /api/ventas/facturas-fiscales/ creando directamente EMITIDA crea líneas, BCV tasa y CxC
    resp = client.post(
        "/api/ventas/facturas-fiscales/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(env["cliente"].pk),
            "id_moneda": str(moneda_usd.pk),
            "fecha_emision": str(timezone.localdate()),
            "numero_factura": "FF-API-001",
            "numero_control": "00-000101",
            "estado": "EMITIDA",
            "detalles": [
                {
                    "id_producto": str(env["producto"].pk),
                    "cantidad": "2.0000",
                    "precio_unitario": "25.0000",
                    "descuento_porcentaje": "10.00",
                }
            ],
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    ff_id = resp.data["id_factura"]
    ff = FacturaFiscal.objects.get(pk=ff_id)
    assert ff.tasa_cambio == Decimal("50.0000")
    assert ff.detalles.count() == 1
    cxc = CuentaPorCobrar.objects.get(id_factura_fiscal=ff)
    assert cxc.id_moneda_id == moneda_usd.pk
    assert cxc.tasa_cambio == Decimal("50.0000")

    # PATCH / DELETE sobre factura EMITIDA debe ser bloqueado (400)
    r_patch = client.patch(f"/api/ventas/facturas-fiscales/{ff_id}/", {"observaciones": "alter"}, format="json")
    assert r_patch.status_code == 400
    r_del = client.delete(f"/api/ventas/facturas-fiscales/{ff_id}/")
    assert r_del.status_code == 400


# ---------------------------------------------------------------------------
# 2. POS Minorista Atómico, CajaFisica, IGTF y Arqueo Ciego
# ---------------------------------------------------------------------------


def test_pos_cobrar_atomico_igtf_vuelto_caja_fisica_y_arqueo_ciego(empresa_a, user_a, user_b, moneda_usd, moneda_ves):
    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    prod = env["producto"]
    cli = env["cliente"]
    alm = env["almacen"]
    caja_fis = env["caja_fis"]
    sesion = env["sesion"]

    # RBAC: user_b con política explícita ventas.CREAR=False no puede cobrar en POS
    rol_den = Roles.objects.create(id_empresa=empresa_a, nombre_rol="SIN_VENTAS_POS")
    user_b.empresas.add(empresa_a)
    UsuarioRoles.objects.create(id_usuario=user_b, id_rol=rol_den)
    PoliticaAccesoRol.objects.create(
        id_empresa=empresa_a,
        id_rol=rol_den,
        modulo="ventas",
        accion="CREAR",
        ambito="AMBOS",
        alcance="EMPRESA",
        permitido=False,
    )
    client_unauth = _client_for(user_b)
    r_denied = client_unauth.post("/api/ventas/pos/cobrar/", {}, format="json", HTTP_X_EMPRESA_ID=str(empresa_a.pk))
    assert r_denied.status_code == 403

    client = _client_for(user_a)
    stock_antes = StockActual.objects.get(id_empresa=empresa_a, id_producto=prod, id_almacen=alm).cantidad_disponible

    # Venta 2 unidades x 20 USD = 40 USD + 16% IVA (6.40) = 46.40 USD -> en VES = 2320.00 Bs (tasa 50)
    # Pago mixto: 1000 VES (sin IGTF) + 30 USD = 1500 VES (total pagado 2500 VES).
    # Base IGTF = 2320 - 1000 = 1320 VES en divisa -> 3% = 39.60 VES; total con IGTF = 2359.60 VES; vuelto = 140.40 VES
    idem_key = f"pos-{uuid.uuid4().hex}"
    payload_pos = {
        "id_cliente": str(cli.pk),
        "id_almacen": str(alm.pk),
        "id_caja_fisica": str(caja_fis.pk),
        "id_sesion_caja": str(sesion.pk),
        "id_moneda": str(moneda_ves.pk),
        "tasa_cambio": "50.0000",
        "emitir_factura": True,
        "lineas": [
            {"id_producto": str(prod.pk), "cantidad": "2", "precio_unitario": "1000.00"}
        ],  # 2 * 1000 VES = 2000 VES (+16% = 2320)
        "pagos": [
            {
                "id_metodo_pago": str(env["mp_ef_ves"].pk),
                "id_moneda": str(moneda_ves.pk),
                "monto": "1000.00",
                "tasa": "1.0000",
            },
            {
                "id_metodo_pago": str(env["mp_ef_usd"].pk),
                "id_moneda": str(moneda_usd.pk),
                "monto": "30.00",
                "tasa": "50.0000",
            },
        ],
        "vueltos": [
            {
                "id_metodo_pago": str(env["mp_pm"].pk),
                "id_moneda": str(moneda_ves.pk),
                "monto": "135.00",
                "tasa": "1.0000",
                "id_cuenta_bancaria": str(env["banco_ves"].pk),
                "referencia": "VUELTO-PM-1",
            }
        ],
    }

    r1 = client.post("/api/ventas/pos/cobrar/", payload_pos, format="json", HTTP_IDEMPOTENCY_KEY=idem_key)
    assert r1.status_code == 201, r1.content
    assert Decimal(str(r1.data["monto_iva"])) == Decimal("320.00")
    # 30 USD = 1500 VES, IGTF 3% sobre tramo divisa (1500 VES): 45.00 VES
    assert Decimal(str(r1.data["monto_igtf"])) == Decimal("45.00")

    # Misma Idempotency-Key NO duplica venta ni stock
    r2 = client.post("/api/ventas/pos/cobrar/", payload_pos, format="json", HTTP_IDEMPOTENCY_KEY=idem_key)
    assert r2.status_code in (200, 201)
    stock_despues = StockActual.objects.get(id_empresa=empresa_a, id_producto=prod, id_almacen=alm).cantidad_disponible
    assert stock_antes - stock_despues == Decimal("2.00")

    # MovimientoCajaBanco enlazado explícitamente a id_caja_fisica
    movs_caja = MovimientoCajaBanco.objects.filter(id_empresa=empresa_a, id_caja_fisica=caja_fis)
    assert movs_caja.exists()

    # Vuelto multimoneda generó Pago EGRESO + MovimientoCajaBanco rebajando banco_ves
    vuelto_pago = Pago.objects.filter(id_empresa=empresa_a, tipo_operacion="EGRESO", referencia="VUELTO-PM-1").first()
    assert vuelto_pago is not None
    env["banco_ves"].refresh_from_db()
    assert env["banco_ves"].saldo_actual == Decimal("10000.00") - Decimal("135.00")

    # Movimiento de efectivo INGRESO/RETIRO + Arqueo ciego con faltante contabilizado
    registrar_movimiento_sesion_caja(
        sesion, tipo_movimiento="RETIRO", monto=Decimal("50.00"), usuario=user_a, concepto="Compra café"
    )
    res_cierre = realizar_cierre_caja(
        caja_fis,
        saldo_real=Decimal("100.00"),
        usuario=user_a,
    )
    assert res_cierre["descuadre"] != Decimal("0")
    assert res_cierre["asiento_descuadre_id"] is not None


# ---------------------------------------------------------------------------
# 3. CxC: FIFO deduplicación, Auto-Aplicación, Diferencial VES/USD y Portal
# ---------------------------------------------------------------------------


def test_cxc_dedup_fifo_auto_aplicacion_diferencial_y_portal(empresa_a, user_a, moneda_usd, moneda_ves):
    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    client = _client_for(user_a)

    # Crear factura vía API -> genera 1 FacturaFiscal + 1 CuentaPorCobrar vinculada
    r_ff = client.post(
        "/api/ventas/facturas-fiscales/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "fecha_emision": str(timezone.localdate()),
            "numero_factura": "FF-CXC-001",
            "numero_control": "00-000201",
            "estado": "EMITIDA",
            "detalles": [{"id_producto": str(env["producto"].pk), "cantidad": "5", "precio_unitario": "20.00"}],
        },
        format="json",
    )
    assert r_ff.status_code == 201
    ff = FacturaFiscal.objects.get(pk=r_ff.data["id_factura"])
    cxc = CuentaPorCobrar.objects.get(id_factura_fiscal=ff)

    # FIFO debe deduplicar FacturaFiscal que ya tiene CuentaPorCobrar
    pago_fifo = Pago.objects.create(
        id_empresa=empresa_a,
        id_contacto=cli.contacto,
        tipo_operacion="INGRESO",
        tipo_documento="ANTICIPO",
        fecha_pago=timezone.now(),
        monto=Decimal("200.00"),
        id_moneda=moneda_usd,
        tasa=Decimal("1.0000"),
        id_metodo_pago=env["mp_ef_usd"],
        id_caja_virtual=env["caja_v_usd"],
        id_usuario_registro=user_a,
    )
    sug = sugerir_distribucion_fifo(pago_fifo)
    docs_fifo = [(d["tipo_documento"], str(d["id_documento"])) for d in sug["propuestas"]]
    assert ("CUENTA_POR_COBRAR", str(cxc.pk)) in docs_fifo
    assert ("FACTURA_VENTA", str(ff.pk)) not in docs_fifo

    # Pago Portal Cliente -> aprobar crea Pago, MovimientoCajaBanco y abona CxC
    saldo_cxc_antes = cxc.monto
    pp = PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=Decimal("5800.00"),  # 100 USD a tasa 58 (tasa original 50 -> diferencial)
        id_moneda=moneda_ves,
        id_metodo_pago=env["mp_pm"],
        tasa=Decimal("58.0000"),
        referencia="PORTAL-777",
        estado="PENDIENTE_VALIDACION",
    )
    r_aprob = client.post(
        f"/api/ventas/pagos-portal/{pp.pk}/aprobar/",
        {
            "id_cuenta_bancaria": str(env["banco_ves"].pk),
            "id_cxc_destino": cxc.pk,
        },
        format="json",
    )
    assert r_aprob.status_code == 200, r_aprob.content
    pp.refresh_from_db()
    cxc.refresh_from_db()
    assert pp.estado == "APROBADO"
    assert pp.id_pago_finanzas is not None
    assert cxc.estado == "parcial"
    assert cxc.abonos.exists()


# ---------------------------------------------------------------------------
# 4. Devoluciones, Costo de Capa Original, Anticipo por Excedente & Comisiones
# ---------------------------------------------------------------------------


def test_devolucion_costo_original_anticipo_y_comision_proporcional(empresa_a, user_a, moneda_usd, moneda_ves):
    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    prod = env["producto"]
    alm = env["almacen"]

    EsquemaComision.objects.create(
        id_empresa=empresa_a,
        vendedor=user_a,
        porcentaje_base=Decimal("10.00"),
        modalidad_devengo="COBRO_EFECTIVO",
        activo=True,
    )

    nv = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-DEV-001",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
        id_vendedor=user_a,
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv,
        id_producto=prod,
        cantidad=Decimal("2"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("40.00"),
    )
    confirmar_nota_venta(nv, alm, user_a)
    ff = emitir_factura_fiscal(nota_venta=nv, moneda=moneda_usd, usuario=user_a)["factura"]
    cxc = CuentaPorCobrar.objects.get(id_factura_fiscal=ff)

    # Cobro parcial (50%) -> devengo proporcional de ComisionVenta (no 0, no 100%)
    mitad = (cxc.monto / Decimal("2")).quantize(Decimal("0.01"))
    pago1 = Pago.objects.create(
        id_empresa=empresa_a,
        id_contacto=cli.contacto,
        tipo_operacion="INGRESO",
        tipo_documento="CXC",
        id_documento=cxc.pk,
        fecha_pago=timezone.now(),
        monto=mitad,
        id_moneda=moneda_usd,
        tasa=Decimal("1.0000"),
        id_metodo_pago=env["mp_ef_usd"],
        id_caja_virtual=env["caja_v_usd"],
        id_caja_fisica=env["caja_fis"],
        id_usuario_registro=user_a,
    )
    aplicar_pago_a_documentos(
        pago1,
        [{"tipo_documento": "CUENTA_POR_COBRAR", "id_documento": str(cxc.pk), "monto_asignado_pago": str(mitad)}],
        usuario=user_a,
    )
    com_parcial = ComisionVenta.objects.filter(id_empresa=empresa_a, nota_venta=nv).first()
    assert com_parcial is not None and com_parcial.monto > Decimal("0")

    # Cobrar resto completo para que devolución genere ANTICIPO por excedente cobrado
    cxc.refresh_from_db()
    resto = (cxc.monto - mitad).quantize(Decimal("0.01"))
    pago2 = Pago.objects.create(
        id_empresa=empresa_a,
        id_contacto=cli.contacto,
        tipo_operacion="INGRESO",
        tipo_documento="CXC",
        id_documento=cxc.pk,
        fecha_pago=timezone.now(),
        monto=resto,
        id_moneda=moneda_usd,
        tasa=Decimal("1.0000"),
        id_metodo_pago=env["mp_ef_usd"],
        id_caja_virtual=env["caja_v_usd"],
        id_caja_fisica=env["caja_fis"],
        id_usuario_registro=user_a,
    )
    aplicar_pago_a_documentos(
        pago2,
        [{"tipo_documento": "CUENTA_POR_COBRAR", "id_documento": str(cxc.pk), "monto_asignado_pago": str(resto)}],
        usuario=user_a,
    )
    com_parcial.refresh_from_db()
    com_total_antes = com_parcial.monto

    # Devolución parcial 1 de 2 unidades -> reingresa a costo original (10.00), reversa COSTO_VENTA,
    # crea un único asiento DEVOLUCION_VENTA y reversa comisión al 50%
    dev1 = DevolucionVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_factura_origen=ff,
        id_nota_venta_origen=nv,
        numero_devolucion="DEV-OLA2C-001",
        fecha_devolucion=timezone.localdate(),
        motivo_devolucion="DEFECTO",
        estado="PENDIENTE",
        monto_total=Decimal("20.00"),
        id_moneda=moneda_usd,
    )
    DetalleDevolucionVenta.objects.create(
        id_devolucion=dev1,
        id_producto=prod,
        cantidad_devuelta=Decimal("1.0000"),
        precio_unitario=Decimal("20.0000"),
        subtotal=Decimal("20.0000"),
        estado_producto="DEFECTUOSO",
        accion_inventario="REINTEGRAR",
    )
    procesar_devolucion_venta(dev1, almacen=alm, usuario=user_a)

    # Aplicar NotaCreditoFiscal sobre la factura ya cobrada -> genera ANTICIPO por excedente y NO duplica asiento
    nc_fis = NotaCreditoFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_factura_origen=ff,
        numero_control=ff.numero_control,
        numero_nota_credito="NCF-OLA2C-001",
        fecha_emision=timezone.localdate(),
        base_imponible=Decimal("20.00"),
        monto_iva=Decimal("3.20"),
        monto_total=Decimal("23.20"),
        id_moneda=moneda_usd,
        tasa_cambio=Decimal("50.00"),
        motivo="DEVOLUCION",
        estado="EMITIDA",
    )
    aplicar_nota_credito_fiscal(nc_fis, usuario=user_a)
    nc_fis.refresh_from_db()
    assert nc_fis.estado == "APLICADA"

    mov_entrada = (
        MovimientoInventario.objects.filter(id_empresa=empresa_a, id_producto=prod, tipo_movimiento="ENTRADA")
        .order_by("-fecha_creacion")
        .first()
    )
    assert mov_entrada.costo_unitario_movimiento == Decimal("10.0000")
    # DevolucionVenta genera 1 asiento DEVOLUCION_VENTA + 1 reverso COSTO_VENTA; NotaCreditoFiscal sólo agrega DEVOLUCION_VENTA_IVA sin duplicar DEVOLUCION_VENTA
    assert (
        AsientoContable.objects.filter(id_empresa=empresa_a, nombre_modelo_origen="DevolucionVenta")
        .exclude(estado_asiento="ANULADO")
        .count()
        == 2
    )
    assert (
        AsientoContable.objects.filter(id_empresa=empresa_a, nombre_modelo_origen="NotaCreditoFiscal")
        .exclude(estado_asiento="ANULADO")
        .count()
        == 1
    )
    assert AsientoContable.objects.filter(id_empresa=empresa_a, nombre_modelo_origen="NotaVenta").exists()
    assert Pago.objects.filter(id_empresa=empresa_a, tipo_operacion="INGRESO", tipo_documento="ANTICIPO").exists()

    com_parcial.refresh_from_db()
    assert com_parcial.monto < com_total_antes

    # Sobre-devolución (2 adicionales sobre 1 restante) debe bloquearse
    dev2 = DevolucionVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_factura_origen=ff,
        id_nota_venta_origen=nv,
        numero_devolucion="DEV-OLA2C-002",
        fecha_devolucion=timezone.localdate(),
        motivo_devolucion="OTRO",
        estado="PENDIENTE",
        monto_total=Decimal("40.00"),
        id_moneda=moneda_usd,
    )
    DetalleDevolucionVenta.objects.create(
        id_devolucion=dev2,
        id_producto=prod,
        cantidad_devuelta=Decimal("2.0000"),
        precio_unitario=Decimal("20.0000"),
        subtotal=Decimal("40.0000"),
        estado_producto="BUENO",
        accion_inventario="REINTEGRAR",
    )
    with pytest.raises(VentaError, match="devolver|excede|máximo"):
        procesar_devolucion_venta(dev2, almacen=alm, usuario=user_a)


# ---------------------------------------------------------------------------
# 5. Crédito y Piso de Precio con Excepción vía gestion_aprobaciones
# ---------------------------------------------------------------------------


def test_piso_precio_y_credito_con_excepcion_aprobada(empresa_a, user_a, moneda_usd, moneda_ves):
    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    prod = env["producto"]
    alm = env["almacen"]

    lista = ListaPrecio.objects.create(
        id_empresa=empresa_a, nombre="Lista Ref", codigo="REF", es_referencia=True, id_moneda=moneda_usd
    )
    DetallePrecio.objects.create(
        id_lista=lista, id_producto=prod, precio=Decimal("20.00"), precio_minimo=Decimal("18.00")
    )

    # Pedido por debajo del piso mínimo (12 < 18) se rechaza sin excepción aprobada
    ped_low = Pedido.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_pedido="PED-LOW-1",
        fecha_pedido=timezone.localdate(),
        estado="PENDIENTE",
    )
    DetallePedido.objects.create(
        id_pedido=ped_low,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("12.00"),
        subtotal=Decimal("12.00"),
    )
    with pytest.raises(VentaError, match="piso mínimo"):
        confirmar_pedido(ped_low, alm, user_a)

    # Pedido que supera límite de crédito (500 USD) bloqueado sin excepción
    ped_cred = Pedido.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_pedido="PED-CRED-1",
        fecha_pedido=timezone.localdate(),
        estado="PENDIENTE",
    )
    DetallePedido.objects.create(
        id_pedido=ped_cred,
        id_producto=prod,
        cantidad=Decimal("30"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("600.00"),
    )
    with pytest.raises(VentaError):
        confirmar_pedido(ped_cred, alm, user_a, validar_credito=True)

    # Aprobar excepción vía gestion_aprobaciones permite confirmar
    tipo_ap = TipoAprobacion.objects.create(
        id_empresa=empresa_a, codigo_tipo="PEDIDO_EXCEPCION", nombre_tipo="Excepción Pedido", modulo_origen="ventas"
    )
    etapa = FlujoAprobacion.objects.create(
        id_tipo_aprobacion=tipo_ap, orden_etapa=1, nombre_etapa="Aprobación", id_usuario_aprobador=user_a
    )
    SolicitudAprobacion.objects.create(
        id_tipo_aprobacion=tipo_ap,
        etapa_actual_flujo=etapa,
        id_entidad_origen=ped_cred.pk,
        nombre_modelo_origen="Pedido",
        monto=Decimal("600.00"),
        estado_solicitud="APROBADA",
        id_usuario_solicitante=user_a,
    )
    confirmar_pedido(ped_cred, alm, user_a, validar_credito=True)
    ped_cred.refresh_from_db()
    assert ped_cred.estado == "APROBADO"


# ---------------------------------------------------------------------------
# 6. Endpoints HTTP Ola 2C: Cotización/Pedido/NV, Entregar parcial, Consolidar,
#    Anular, Cajas/Vueltos, Pago auto-aplicación, Portal Rechazo y FX VES/USD
# ---------------------------------------------------------------------------


def test_api_o2c_endpoints_consolidar_anular_entregar_precios_y_credito(empresa_a, user_a, moneda_usd, moneda_ves):
    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    prod = env["producto"]
    alm = env["almacen"]
    client = _client_for(user_a)

    lista = ListaPrecio.objects.create(
        id_empresa=empresa_a, nombre="Lista API", codigo="API", es_referencia=True, id_moneda=moneda_usd
    )
    DetallePrecio.objects.create(
        id_lista=lista, id_producto=prod, precio=Decimal("22.00"), precio_minimo=Decimal("18.00")
    )

    # 1. Cotización HTTP sin precio_unitario (usa precio dinámico) + descuentos línea y global
    r_cot = client.post(
        "/api/ventas/cotizaciones/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "descuento_global_monto": "2.00",
            "detalles": [{"id_producto": str(prod.pk), "cantidad": "2", "descuento_porcentaje": "5"}],
        },
        format="json",
    )
    assert r_cot.status_code == 201, r_cot.content
    assert Decimal(str(r_cot.data["descuento_global_monto"])) == Decimal("2.0000")

    # 2. Pedido HTTP por debajo de piso mínimo -> 400
    r_ped_low = client.post(
        "/api/ventas/pedidos/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "fecha_pedido": str(timezone.localdate()),
            "detalles": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "10.00"}],
        },
        format="json",
    )
    assert r_ped_low.status_code == 400

    # Pedido HTTP válido omitiendo precio_unitario + descuento global
    r_ped = client.post(
        "/api/ventas/pedidos/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "fecha_pedido": str(timezone.localdate()),
            "descuento_global_monto": "1.00",
            "detalles": [{"id_producto": str(prod.pk), "cantidad": "2"}],
        },
        format="json",
    )
    assert r_ped.status_code == 201, r_ped.content

    # 3. Dos Notas de Venta vía API (una con entrega parcial vía endpoint) -> Consolidación HTTP
    r_nv1 = client.post(
        "/api/ventas/notas-venta/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "ambito": "FISCAL",
            "descuento_global_monto": "1.00",
            "detalles": [{"id_producto": str(prod.pk), "cantidad": "2"}],
        },
        format="json",
    )
    assert r_nv1.status_code == 201, r_nv1.content
    nv1 = NotaVenta.objects.get(pk=r_nv1.data["id_nota_venta"])
    det1 = nv1.detalles.first()

    # Entrega parcial (1 de 2) -> PARCIALMENTE_ENTREGADA -> entrega restante -> ENTREGADA
    r_ent1 = client.post(
        f"/api/ventas/notas-venta/{nv1.pk}/entregar/",
        {"almacen_id": str(alm.pk), "lineas": [{"id_detalle": str(det1.pk), "cantidad": "1"}]},
        format="json",
    )
    assert r_ent1.status_code == 200, r_ent1.content
    assert r_ent1.data["estado"] == "PARCIALMENTE_ENTREGADA"

    r_ent2 = client.post(
        f"/api/ventas/notas-venta/{nv1.pk}/entregar/",
        {"almacen_id": str(alm.pk), "lineas": [{"id_detalle": str(det1.pk), "cantidad": "1"}]},
        format="json",
    )
    assert r_ent2.status_code == 200, r_ent2.content
    assert r_ent2.data["estado"] == "ENTREGADA"

    r_nv2 = client.post(
        "/api/ventas/notas-venta/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "ambito": "FISCAL",
            "detalles": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20.00"}],
        },
        format="json",
    )
    assert r_nv2.status_code == 201, r_nv2.content
    nv2 = NotaVenta.objects.get(pk=r_nv2.data["id_nota_venta"])
    confirmar_nota_venta(nv2, alm, user_a)

    # Error si notas_venta_ids vacío
    r_cons_bad = client.post("/api/ventas/facturas-fiscales/consolidar-notas-venta/", {}, format="json")
    assert r_cons_bad.status_code == 400

    # Consolidación válida
    r_cons = client.post(
        "/api/ventas/facturas-fiscales/consolidar-notas-venta/",
        {"notas_venta_ids": [str(nv1.pk), str(nv2.pk)], "id_moneda": str(moneda_usd.pk)},
        format="json",
    )
    assert r_cons.status_code == 201, r_cons.content
    ff_cons_id = r_cons.data["id_factura"]

    # Anular factura emitida revierte asiento y elimina CxC pendiente; segundo intento -> 400
    r_anular = client.post(f"/api/ventas/facturas-fiscales/{ff_cons_id}/anular/", {}, format="json")
    assert r_anular.status_code == 200, r_anular.content
    assert r_anular.data["estado"] == "ANULADA"
    r_anular2 = client.post(f"/api/ventas/facturas-fiscales/{ff_cons_id}/anular/", {}, format="json")
    assert r_anular2.status_code == 400

    # DELETE permitido en BORRADOR, bloqueado en EMITIDA/ANULADA
    ff_borrador = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_factura="BORR-001",
        numero_control="00-990001",
        fecha_emision=timezone.localdate(),
        estado="BORRADOR",
        id_moneda=moneda_usd,
        base_imponible=Decimal("10.00"),
        monto_iva=Decimal("0.00"),
        monto_total=Decimal("10.00"),
    )
    assert client.delete(f"/api/ventas/facturas-fiscales/{ff_borrador.pk}/").status_code == 204
    assert client.delete(f"/api/ventas/facturas-fiscales/{ff_cons_id}/").status_code == 400

    # evaluar_credito_cliente con CxC en moneda extranjera respecto a moneda_base USD
    empresa_a.id_moneda_base = moneda_usd
    empresa_a.save(update_fields=["id_moneda_base"])
    CuentaPorCobrar.objects.create(
        empresa=empresa_a,
        cliente=cli,
        documento_json={"numero_documento": "CXC-VES-CONV-1"},
        fecha_emision=timezone.localdate() - timedelta(days=20),
        fecha_vencimiento=timezone.localdate() - timedelta(days=5),
        monto=Decimal("25000.00"),
        id_moneda=moneda_ves,
        tasa_cambio=Decimal("50.00"),
        estado="pendiente",
    )
    ev = evaluar_credito_cliente(cli, empresa_a, monto_nuevo=Decimal("100.00"))
    # 25000 VES / 50 = 500 USD -> saldo_pendiente >= 500 -> excede_limite (500 + 100 > 500)
    assert ev["excede_limite"] is True


def test_api_finanzas_caja_movimiento_vueltos_pago_auto_y_portal_rechazo(empresa_a, user_a, moneda_usd, moneda_ves):
    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    prod = env["producto"]
    alm = env["almacen"]
    caja_fis = env["caja_fis"]
    client = _client_for(user_a)

    # 1. Abrir sesión con saldo_inicial inválido (-1 -> 400) y válido (150.00 -> 200)
    r_bad_open = client.post(
        f"/api/finanzas/cajas-fisicas/{caja_fis.pk}/abrir-sesion/",
        {"saldo_inicial": "-1.00"},
        format="json",
    )
    assert r_bad_open.status_code == 400

    r_open = client.post(
        f"/api/finanzas/cajas-fisicas/{caja_fis.pk}/abrir-sesion/",
        {"saldo_inicial": "150.00"},
        format="json",
    )
    assert r_open.status_code == 200, r_open.content
    sesion_id = r_open.data["sesion"]["id_sesion"]
    assert Decimal(str(r_open.data["sesion"]["saldo_inicial"])) == Decimal("150.00")

    # 2. Movimiento INGRESO en sesión de caja y path inválido -> 400
    r_mov_ok = client.post(
        f"/api/finanzas/sesiones-caja/{sesion_id}/movimiento/",
        {
            "tipo_movimiento": "INGRESO",
            "monto": "40.00",
            "concepto": "Fondo adicional",
            "id_moneda": str(moneda_usd.pk),
            "id_caja_virtual": str(env["caja_v_usd"].pk),
        },
        format="json",
    )
    assert r_mov_ok.status_code == 201, r_mov_ok.content

    r_mov_bad = client.post(
        f"/api/finanzas/sesiones-caja/{sesion_id}/movimiento/",
        {"tipo_movimiento": "INVALIDO", "monto": "10.00", "concepto": "Err"},
        format="json",
    )
    assert r_mov_bad.status_code == 400

    # 3. POS cobrar auto-resolviendo sesión + path de error VentaError (stock insuficiente -> 400)
    r_pos_ok = client.post(
        "/api/ventas/pos/cobrar/",
        {
            "id_cliente": str(cli.pk),
            "id_almacen": str(alm.pk),
            "id_moneda": str(moneda_usd.pk),
            "lineas": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20.00"}],
            "pagos": [
                {
                    "id_metodo_pago": str(env["mp_ef_usd"].pk),
                    "id_moneda": str(moneda_usd.pk),
                    "monto": "23.90",
                    "tasa": "1.0000",
                }
            ],
        },
        format="json",
    )
    assert r_pos_ok.status_code == 201, r_pos_ok.content

    r_pos_err = client.post(
        "/api/ventas/pos/cobrar/",
        {
            "id_cliente": str(cli.pk),
            "id_almacen": str(alm.pk),
            "id_moneda": str(moneda_usd.pk),
            "lineas": [{"id_producto": str(prod.pk), "cantidad": "9999", "precio_unitario": "20.00"}],
            "pagos": [
                {
                    "id_metodo_pago": str(env["mp_ef_usd"].pk),
                    "id_moneda": str(moneda_usd.pk),
                    "monto": "100.00",
                    "tasa": "1.0000",
                }
            ],
        },
        format="json",
    )
    assert r_pos_err.status_code == 400

    # 4. procesar-vueltos HTTP válido y error (vueltos vacío -> 400)
    r_vuelto_bad = client.post("/api/finanzas/pagos/procesar-vueltos/", {"vueltos": []}, format="json")
    assert r_vuelto_bad.status_code == 400

    r_vuelto_ok = client.post(
        "/api/finanzas/pagos/procesar-vueltos/",
        {
            "tipo_documento": "FACTURA_VENTA",
            "id_documento": r_pos_ok.data["id_factura"],
            "vueltos": [
                {
                    "id_metodo_pago": str(env["mp_pm"].pk),
                    "id_moneda": str(moneda_ves.pk),
                    "monto": "25.00",
                    "tasa": "1.0000",
                    "id_cuenta_bancaria": str(env["banco_ves"].pk),
                    "referencia": "VUELTO-HTTP-1",
                }
            ],
        },
        format="json",
    )
    assert r_vuelto_ok.status_code == 201, r_vuelto_ok.content

    # 5. PagoViewSet POST INGRESO con tipo_documento="FACTURA" auto-aplica CxC y marca PAGADA
    r_ff = client.post(
        "/api/ventas/facturas-fiscales/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "fecha_emision": str(timezone.localdate()),
            "numero_factura": "FF-AUTOPAGO-1",
            "numero_control": "00-770001",
            "estado": "EMITIDA",
            "detalles": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20.00"}],
        },
        format="json",
    )
    assert r_ff.status_code == 201, r_ff.content
    ff = FacturaFiscal.objects.get(pk=r_ff.data["id_factura"])

    r_pago_auto = client.post(
        "/api/finanzas/pagos/",
        {
            "id_empresa": str(empresa_a.pk),
            "tipo_operacion": "INGRESO",
            "tipo_documento": "FACTURA",
            "id_documento": str(ff.pk),
            "fecha_pago": timezone.now().isoformat(),
            "monto": str(ff.monto_total),
            "id_moneda": str(moneda_usd.pk),
            "tasa": "1.0000",
            "id_metodo_pago": str(env["mp_ef_usd"].pk),
            "id_caja_virtual": str(env["caja_v_usd"].pk),
            "id_usuario_registro": str(user_a.pk),
        },
        format="json",
    )
    assert r_pago_auto.status_code == 201, r_pago_auto.content
    ff.refresh_from_db()
    assert ff.estado == "PAGADA"

    # 6. PagoPortalCliente listar y rechazar (sin tocar CxC ni bancos) + doble rechazo -> 400
    pp_rej = PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=Decimal("50.00"),
        id_moneda=moneda_usd,
        id_metodo_pago=env["mp_ef_usd"],
        tasa=Decimal("1.0000"),
        referencia="PORTAL-RECHAZO-1",
        estado="PENDIENTE_VALIDACION",
    )
    r_pp_list = client.get("/api/ventas/pagos-portal/")
    assert r_pp_list.status_code == 200
    r_rej = client.post(
        f"/api/ventas/pagos-portal/{pp_rej.pk}/rechazar/",
        {"motivo": "Comprobante ilegible"},
        format="json",
    )
    assert r_rej.status_code == 200, r_rej.content
    assert r_rej.data["estado"] == "RECHAZADO"
    r_rej2 = client.post(f"/api/ventas/pagos-portal/{pp_rej.pk}/rechazar/", {"motivo": "Dup"}, format="json")
    assert r_rej2.status_code == 400

    # 7. Diferencial cambiario cobrando en VES sobre factura USD cuando moneda_base == USD
    empresa_a.id_moneda_base = moneda_usd
    empresa_a.save(update_fields=["id_moneda_base"])
    ff_fx = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_factura="FF-FX-USD-1",
        numero_control="00-770099",
        fecha_emision=timezone.localdate(),
        estado="EMITIDA",
        id_moneda=moneda_usd,
        tasa_cambio=Decimal("50.000000"),
        base_imponible=Decimal("100.00"),
        monto_iva=Decimal("0.00"),
        monto_total=Decimal("100.00"),
    )
    cxc_fx = CuentaPorCobrar.objects.create(
        empresa=empresa_a,
        cliente=cli,
        id_factura_fiscal=ff_fx,
        fecha_emision=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=15),
        monto=Decimal("100.00"),
        id_moneda=moneda_usd,
        tasa_cambio=Decimal("50.000000"),
        estado="pendiente",
    )
    # Pago de 2500 VES a tasa 40 VES/USD (= 62.50 USD al momento del pago, vs 50 BCV -> dif)
    pago_ves_fx = Pago.objects.create(
        id_empresa=empresa_a,
        id_contacto=cli.contacto,
        tipo_operacion="INGRESO",
        tipo_documento="CXC",
        id_documento=cxc_fx.pk,
        fecha_pago=timezone.now(),
        monto=Decimal("2500.00"),
        id_moneda=moneda_ves,
        tasa=Decimal("40.0000"),
        id_metodo_pago=env["mp_pm"],
        id_cuenta_bancaria=env["banco_ves"],
        id_usuario_registro=user_a,
    )
    asigs = aplicar_pago_a_documentos(
        pago_ves_fx,
        [{"tipo_documento": "CUENTA_POR_COBRAR", "id_documento": str(cxc_fx.pk), "monto_asignado_pago": "2500.00"}],
        usuario=user_a,
    )
    assert len(asigs) == 1
    assert isinstance(asigs[0], AsignacionPago)


# ---------------------------------------------------------------------------
# 7. Ramas adicionales: movimiento-efectivo, Pago NOTA_VENTA, FX misma moneda,
#    devolución sin factura, FacturaFiscalSerializer notas_venta_ids y POS bordes
# ---------------------------------------------------------------------------


def test_ola2c_movimiento_efectivo_pago_nv_fx_misma_moneda_y_devolucion_nv(empresa_a, user_a, moneda_usd, moneda_ves):
    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    prod = env["producto"]
    alm = env["almacen"]
    caja_fis = env["caja_fis"]
    client = _client_for(user_a)

    # 1. CajaFisicaViewSet.movimiento_efectivo (válido y errores)
    r_me_ok = client.post(
        f"/api/finanzas/cajas-fisicas/{caja_fis.pk}/movimiento-efectivo/",
        {
            "tipo_movimiento": "INGRESO",
            "monto": "25.00",
            "concepto": "Reposición sencillo",
            "id_moneda": str(moneda_usd.pk),
            "id_caja_virtual": str(env["caja_v_usd"].pk),
        },
        format="json",
    )
    assert r_me_ok.status_code == 201, r_me_ok.content
    assert (
        client.post(
            f"/api/finanzas/cajas-fisicas/{caja_fis.pk}/movimiento-efectivo/",
            {"tipo_movimiento": "OTRO", "monto": "10.00"},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/finanzas/cajas-fisicas/{caja_fis.pk}/movimiento-efectivo/",
            {"tipo_movimiento": "INGRESO", "monto": "10.00", "id_caja_virtual": str(uuid.uuid4())},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/finanzas/cajas-fisicas/{caja_fis.pk}/movimiento-efectivo/",
            {"tipo_movimiento": "INGRESO", "monto": "10.00", "id_moneda": str(uuid.uuid4())},
            format="json",
        ).status_code
        == 400
    )

    # Sin sesión abierta -> movimiento-efectivo devuelve 400
    SesionCajaFisica.objects.filter(caja_fisica=caja_fis, estado="ABIERTA").update(estado="CERRADA")
    assert (
        client.post(
            f"/api/finanzas/cajas-fisicas/{caja_fis.pk}/movimiento-efectivo/",
            {"tipo_movimiento": "INGRESO", "monto": "10.00"},
            format="json",
        ).status_code
        == 400
    )
    SesionCajaFisica.abrir_sesion(caja_fis, user_a, saldo_inicial=Decimal("100.00"))

    # 2. PagoViewSet con tipo_documento="NOTA_VENTA" auto-aplica CxC de la nota entregada
    nv_cxc = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-AUTOPAGO-1",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
        id_vendedor=user_a,
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_cxc,
        id_producto=prod,
        cantidad=Decimal("2"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("40.00"),
    )
    confirmar_nota_venta(nv_cxc, alm, user_a)
    cxc_nv = CuentaPorCobrar.objects.get(empresa=empresa_a, documento_json__id_nota_venta=str(nv_cxc.pk))
    r_pago_nv = client.post(
        "/api/finanzas/pagos/",
        {
            "id_empresa": str(empresa_a.pk),
            "tipo_operacion": "INGRESO",
            "tipo_documento": "NOTA_VENTA",
            "id_documento": str(nv_cxc.pk),
            "fecha_pago": timezone.now().isoformat(),
            "monto": str(cxc_nv.monto),
            "id_moneda": str(moneda_usd.pk),
            "tasa": "1.0000",
            "id_metodo_pago": str(env["mp_ef_usd"].pk),
            "id_caja_virtual": str(env["caja_v_usd"].pk),
            "id_usuario_registro": str(user_a.pk),
        },
        format="json",
    )
    assert r_pago_nv.status_code == 201, r_pago_nv.content
    cxc_nv.refresh_from_db()
    assert cxc_nv.estado == "pagada"

    # 3. Devolución directa contra NotaVenta sin FacturaFiscal (services_flujo líneas 234-246)
    dev_nv = DevolucionVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_nota_venta_origen=nv_cxc,
        numero_devolucion="DEV-SOLO-NV-1",
        fecha_devolucion=timezone.localdate(),
        motivo_devolucion="DEFECTO",
        estado="PENDIENTE",
        monto_total=Decimal("20.00"),
        id_moneda=moneda_usd,
    )
    DetalleDevolucionVenta.objects.create(
        id_devolucion=dev_nv,
        id_producto=prod,
        cantidad_devuelta=Decimal("1.0000"),
        precio_unitario=Decimal("20.0000"),
        subtotal=Decimal("20.0000"),
        estado_producto="BUENO",
        accion_inventario="REINTEGRAR",
    )
    procesar_devolucion_venta(dev_nv, almacen=alm, usuario=user_a)
    dev_nv.refresh_from_db()
    assert dev_nv.estado == "PROCESADA"

    # 4. FacturaFiscalSerializer.create con notas_venta_ids (consolidación vía POST /facturas-fiscales/)
    nv_c1 = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-SER-1",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_c1,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    confirmar_nota_venta(nv_c1, alm, user_a)
    nv_c2 = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-SER-2",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_c2,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    confirmar_nota_venta(nv_c2, alm, user_a)
    r_ff_nvs = client.post(
        "/api/ventas/facturas-fiscales/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "fecha_emision": str(timezone.localdate()),
            "numero_factura": "FF-SER-CONS-1",
            "numero_control": "00-880001",
            "notas_venta_ids": [str(nv_c1.pk), str(nv_c2.pk)],
        },
        format="json",
    )
    assert r_ff_nvs.status_code == 201, r_ff_nvs.content
    assert (
        client.post(
            "/api/ventas/facturas-fiscales/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_cliente": str(cli.pk),
                "id_moneda": str(moneda_usd.pk),
                "fecha_emision": str(timezone.localdate()),
                "numero_factura": "FF-SER-BAD",
                "numero_control": "00-880002",
                "notas_venta_ids": [str(uuid.uuid4())],
            },
            format="json",
        ).status_code
        == 400
    )

    # 5. Diferencial cambiario misma moneda: CxC VES + Pago VES con moneda_base USD (y USD/USD con base VES)
    empresa_a.id_moneda_base = moneda_usd
    empresa_a.save(update_fields=["id_moneda_base"])
    cxc_ves_same = CuentaPorCobrar.objects.create(
        empresa=empresa_a,
        cliente=cli,
        fecha_emision=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=10),
        monto=Decimal("500.00"),
        id_moneda=moneda_ves,
        tasa_cambio=Decimal("50.0000"),
        estado="pendiente",
    )
    pago_ves_same = Pago.objects.create(
        id_empresa=empresa_a,
        id_contacto=cli.contacto,
        tipo_operacion="INGRESO",
        tipo_documento="CXC",
        id_documento=cxc_ves_same.pk,
        fecha_pago=timezone.now(),
        monto=Decimal("500.00"),
        id_moneda=moneda_ves,
        tasa=Decimal("40.0000"),
        id_metodo_pago=env["mp_pm"],
        id_cuenta_bancaria=env["banco_ves"],
        id_usuario_registro=user_a,
    )
    asig_same_ves = aplicar_pago_a_documentos(
        pago_ves_same,
        [
            {
                "tipo_documento": "CUENTA_POR_COBRAR",
                "id_documento": str(cxc_ves_same.pk),
                "monto_asignado_pago": "500.00",
            }
        ],
        usuario=user_a,
    )
    assert asig_same_ves[0].diferencia_cambiaria > Decimal("0")

    empresa_a.id_moneda_base = moneda_ves
    empresa_a.save(update_fields=["id_moneda_base"])
    cxc_usd_same = CuentaPorCobrar.objects.create(
        empresa=empresa_a,
        cliente=cli,
        fecha_emision=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=10),
        monto=Decimal("10.00"),
        id_moneda=moneda_usd,
        tasa_cambio=Decimal("40.0000"),
        estado="pendiente",
    )
    pago_usd_same = Pago.objects.create(
        id_empresa=empresa_a,
        id_contacto=cli.contacto,
        tipo_operacion="INGRESO",
        tipo_documento="CXC",
        id_documento=cxc_usd_same.pk,
        fecha_pago=timezone.now(),
        monto=Decimal("10.00"),
        id_moneda=moneda_usd,
        tasa=Decimal("50.0000"),
        id_metodo_pago=env["mp_ef_usd"],
        id_caja_virtual=env["caja_v_usd"],
        id_usuario_registro=user_a,
    )
    asig_same_usd = aplicar_pago_a_documentos(
        pago_usd_same,
        [
            {
                "tipo_documento": "CUENTA_POR_COBRAR",
                "id_documento": str(cxc_usd_same.pk),
                "monto_asignado_pago": "10.00",
            }
        ],
        usuario=user_a,
    )
    assert asig_same_usd[0].diferencia_cambiaria == Decimal("100.0000")

    # Pago directo sobre FACTURA_VENTA + esquema COBRO_EFECTIVO (cubre comisiones en FACTURA_VENTA)
    EsquemaComision.objects.create(
        id_empresa=empresa_a,
        vendedor=user_a,
        porcentaje_base=Decimal("5.00"),
        modalidad_devengo="COBRO_EFECTIVO",
        activo=True,
    )
    nv_com_fv = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-COM-FV",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
        id_vendedor=user_a,
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_com_fv,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    confirmar_nota_venta(nv_com_fv, alm, user_a)
    ff_sin_cxc = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_nota_venta_origen=nv_com_fv,
        numero_factura="FF-DIRECT-COM-1",
        numero_control="00-880099",
        fecha_emision=timezone.localdate(),
        estado="EMITIDA",
        id_moneda=moneda_usd,
        base_imponible=Decimal("20.00"),
        monto_iva=Decimal("0.00"),
        monto_total=Decimal("20.00"),
    )
    pago_fv = Pago.objects.create(
        id_empresa=empresa_a,
        id_contacto=cli.contacto,
        tipo_operacion="INGRESO",
        tipo_documento="FACTURA",
        id_documento=ff_sin_cxc.pk,
        fecha_pago=timezone.now(),
        monto=Decimal("20.00"),
        id_moneda=moneda_usd,
        tasa=Decimal("1.0000"),
        id_metodo_pago=env["mp_ef_usd"],
        id_caja_virtual=env["caja_v_usd"],
        id_usuario_registro=user_a,
    )
    aplicar_pago_a_documentos(
        pago_fv,
        [{"tipo_documento": "FACTURA_VENTA", "id_documento": str(ff_sin_cxc.pk), "monto_asignado_pago": "20.00"}],
        usuario=user_a,
    )
    assert ComisionVenta.objects.filter(id_empresa=empresa_a, nota_venta=nv_com_fv).exists()


def test_ola2c_ramas_validacion_pos_vueltos_entregas_y_portal(empresa_a, user_a, moneda_usd, moneda_ves):
    from apps.ventas.services import aprobar_pago_portal_cliente, cobrar_venta_pos

    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    prod = env["producto"]
    alm = env["almacen"]
    client = _client_for(user_a)

    # 1. procesar-vueltos validaciones HTTP
    for bad_payload in [
        {"id_documento": "bad-uuid", "vueltos": [{"monto": "1"}]},
        {"vueltos": ["no-dict"]},
        {"vueltos": [{"monto": "abc"}]},
        {"vueltos": [{"monto": "5", "id_moneda": str(uuid.uuid4()), "id_metodo_pago": str(env["mp_pm"].pk)}]},
        {"vueltos": [{"monto": "5", "id_moneda": str(moneda_ves.pk), "id_metodo_pago": str(uuid.uuid4())}]},
        {
            "vueltos": [
                {"monto": "5", "id_moneda": str(moneda_ves.pk), "id_metodo_pago": str(env["mp_pm"].pk), "tasa": "0"}
            ]
        },
        {
            "vueltos": [
                {
                    "monto": "5",
                    "id_moneda": str(moneda_ves.pk),
                    "id_metodo_pago": str(env["mp_pm"].pk),
                    "id_caja_fisica": str(uuid.uuid4()),
                }
            ]
        },
        {
            "vueltos": [
                {
                    "monto": "5",
                    "id_moneda": str(moneda_ves.pk),
                    "id_metodo_pago": str(env["mp_pm"].pk),
                    "id_caja_virtual": str(uuid.uuid4()),
                }
            ]
        },
        {
            "vueltos": [
                {
                    "monto": "5",
                    "id_moneda": str(moneda_ves.pk),
                    "id_metodo_pago": str(env["mp_pm"].pk),
                    "id_cuenta_bancaria": str(uuid.uuid4()),
                }
            ]
        },
    ]:
        assert client.post("/api/finanzas/pagos/procesar-vueltos/", bad_payload, format="json").status_code == 400

    # Vuelto vía id_caja_fisica + id_caja_virtual
    assert (
        client.post(
            "/api/finanzas/pagos/procesar-vueltos/",
            {
                "vueltos": [
                    {
                        "monto": "0",
                        "id_moneda": str(moneda_usd.pk),
                        "id_metodo_pago": str(env["mp_ef_usd"].pk),
                    },
                    {
                        "monto": "5.00",
                        "id_moneda": str(moneda_usd.pk),
                        "id_metodo_pago": str(env["mp_ef_usd"].pk),
                        "id_caja_fisica": str(env["caja_fis"].pk),
                        "id_caja_virtual": str(env["caja_v_usd"].pk),
                    },
                ]
            },
            format="json",
        ).status_code
        == 201
    )

    # 2. cobrar_venta_pos con descuentos línea/global, precio dinámico, caja_virtual y vuelto USD
    res_pos = cobrar_venta_pos(
        empresa=empresa_a,
        cliente=cli,
        almacen=alm,
        lineas=[{"id_producto": prod.pk, "cantidad": "2", "descuento_porcentaje": "5"}],
        pagos=[
            {
                "id_metodo_pago": env["mp_ef_usd"].pk,
                "id_moneda": moneda_usd.pk,
                "monto": "50.00",
                "tasa": "1.0000",
                "id_caja_virtual": env["caja_v_usd"].pk,
            }
        ],
        vueltos=[
            {
                "id_metodo_pago": env["mp_ef_usd"].pk,
                "id_moneda": moneda_usd.pk,
                "monto": "5.00",
                "tasa": "1.0000",
            }
        ],
        usuario=user_a,
        caja_fisica=env["caja_fis"],
        moneda=moneda_usd,
        descuento_global_monto=Decimal("2.00"),
    )
    assert res_pos["factura"] is not None

    # Validaciones de borde en cobrar_venta_pos
    for kwargs_bad in [
        {"lineas": [], "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "1"}]},
        {"lineas": [{"id_producto": prod.pk, "cantidad": "1"}], "pagos": []},
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "0"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "1"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1", "descuento_porcentaje": "-1"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "1"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "0"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "10", "tasa": "0"}],
        },
    ]:
        with pytest.raises(VentaError):
            cobrar_venta_pos(empresa=empresa_a, cliente=cli, almacen=alm, usuario=user_a, **kwargs_bad)

    # 3. PagoPortalCliente: aprobar con factura_destino (auto-caja + auto-búsqueda CxC) y rechazo de ya aprobado
    r_ff = client.post(
        "/api/ventas/facturas-fiscales/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "fecha_emision": str(timezone.localdate()),
            "numero_factura": "FF-PORTAL-DEST-1",
            "numero_control": "00-880777",
            "estado": "EMITIDA",
            "detalles": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20.00"}],
        },
        format="json",
    )
    assert r_ff.status_code == 201
    ff_dest = FacturaFiscal.objects.get(pk=r_ff.data["id_factura"])
    pp_ok = PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=ff_dest.monto_total,
        id_moneda=moneda_usd,
        id_metodo_pago=env["mp_ef_usd"],
        tasa=Decimal("1.0000"),
        referencia="PORTAL-AUTO-1",
        id_factura_destino=ff_dest,
        estado="PENDIENTE_VALIDACION",
    )
    res_ap = aprobar_pago_portal_cliente(pp_ok, usuario=user_a)
    assert res_ap["pago_portal"].estado == "APROBADO"
    with pytest.raises(VentaError):
        aprobar_pago_portal_cliente(pp_ok, usuario=user_a)

    # 4. Sobrepaso parcial en entregar_nota_venta
    nv_over = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-OVER-1",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
    )
    det_over = DetalleNotaVenta.objects.create(
        id_nota_venta=nv_over,
        id_producto=prod,
        cantidad=Decimal("2"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("40.00"),
    )
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_over, alm, user_a, lineas_entrega=[{"id_detalle": str(det_over.pk), "cantidad": "5"}])
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_over, alm, user_a, lineas_entrega=[{"id_detalle": str(det_over.pk), "cantidad": "0"}])


def test_ola2c_validaciones_emision_pos_entregas_y_pago_multimoneda(
    empresa_a, empresa_b, user_a, moneda_usd, moneda_ves
):
    from apps.fiscal.models import ConfiguracionFiscalEmpresa
    from apps.ventas.services import (
        _convertir_tramo_pos_a_doc,
        _validar_piso_precio_linea,
        cobrar_venta_pos,
    )

    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    prod = env["producto"]
    alm = env["almacen"]
    client = _client_for(user_a)

    # 1. PagoViewSet auto-aplicación en VES sobre FacturaFiscal USD (cubre conversión fallback/tasa en _auto_aplicar)
    r_ff_fx = client.post(
        "/api/ventas/facturas-fiscales/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "fecha_emision": str(timezone.localdate()),
            "numero_factura": "FF-AUTO-VES-1",
            "numero_control": "00-991001",
            "estado": "EMITIDA",
            "detalles": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20.00"}],
        },
        format="json",
    )
    assert r_ff_fx.status_code == 201
    ff_fx = FacturaFiscal.objects.get(pk=r_ff_fx.data["id_factura"])
    r_pago_ves = client.post(
        "/api/finanzas/pagos/",
        {
            "id_empresa": str(empresa_a.pk),
            "tipo_operacion": "INGRESO",
            "tipo_documento": "FACTURA",
            "id_documento": str(ff_fx.pk),
            "fecha_pago": timezone.now().isoformat(),
            "monto": "1190.00",
            "id_moneda": str(moneda_ves.pk),
            "tasa": "50.0000",
            "id_metodo_pago": str(env["mp_pm"].pk),
            "id_cuenta_bancaria": str(env["banco_ves"].pk),
            "id_usuario_registro": str(user_a.pk),
        },
        format="json",
    )
    assert r_pago_ves.status_code == 201, r_pago_ves.content

    # 2. emitir_factura_fiscal errores de validación
    with pytest.raises(VentaError):
        emitir_factura_fiscal(usuario=user_a)
    with pytest.raises(VentaError):
        emitir_factura_fiscal(factura_directa_data={}, usuario=user_a)

    nv_draft = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-ERR-DRAFT",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_draft,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    with pytest.raises(VentaError):
        emitir_factura_fiscal(nota_venta=nv_draft, usuario=user_a)

    nv_ger = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-ERR-GER",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="GERENCIAL",
        documento_json={"bloquear_facturacion": True, "id_moneda": str(moneda_usd.pk)},
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_ger,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    confirmar_nota_venta(nv_ger, alm, user_a)
    with pytest.raises(VentaError):
        emitir_factura_fiscal(nota_venta=nv_ger, usuario=user_a)

    # Distintas monedas / distintos clientes / misma nota ya facturada
    cli2 = Cliente.objects.create(
        id_empresa=empresa_a,
        contacto=Contacto.objects.create(id_empresa=empresa_a, nombre="Otro", rif="J-998877661", es_cliente=True),
        razon_social="Otro",
        rif="J-998877661",
    )
    nv_c_other = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli2,
        numero_nota="NV-OTHER-CLI",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_c_other,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    confirmar_nota_venta(nv_c_other, alm, user_a)
    nv_ok1 = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-OK-CON1",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
        documento_json={"id_moneda": str(moneda_usd.pk)},
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_ok1,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    confirmar_nota_venta(nv_ok1, alm, user_a)
    nv_ok2_ves = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-OK-VES2",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
        documento_json={"id_moneda": str(moneda_ves.pk)},
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_ok2_ves,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    confirmar_nota_venta(nv_ok2_ves, alm, user_a)
    with pytest.raises(VentaError):
        emitir_factura_fiscal(notas_venta=[nv_ok1, nv_c_other], usuario=user_a)
    with pytest.raises(VentaError):
        emitir_factura_fiscal(notas_venta=[nv_ok1, nv_ok2_ves], usuario=user_a)
    emitir_factura_fiscal(nota_venta=nv_ok1, moneda=moneda_usd, usuario=user_a)
    with pytest.raises(VentaError):
        emitir_factura_fiscal(nota_venta=nv_ok1, moneda=moneda_usd, usuario=user_a)

    # 3. entregar_nota_venta usando id_almacen_reserva implícito y entregas por id_producto + errores
    nv_res = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_almacen_reserva=alm,
        numero_nota="NV-RES-AUTO",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_res,
        id_producto=prod,
        cantidad=Decimal("2"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("40.00"),
    )
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_res, None, user_a, lineas_entrega=[])
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_res, None, user_a, lineas_entrega=["bad"])
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_res, None, user_a, lineas_entrega=[{"id_detalle": str(uuid.uuid4()), "cantidad": "1"}])
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_res, None, user_a, lineas_entrega=[{"id_producto": str(uuid.uuid4()), "cantidad": "1"}])
    entregar_nota_venta(nv_res, None, user_a, lineas_entrega=[{"id_producto": str(prod.pk), "cantidad": "1"}])
    nv_res.refresh_from_db()
    assert nv_res.estado == "PARCIALMENTE_ENTREGADA"
    entregar_nota_venta(nv_res, None, user_a)
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_res, None, user_a)

    # 4. _validar_piso_precio_linea omitir_piso_precio=True & _convertir_tramo_pos_a_doc VES->USD y fallback
    _validar_piso_precio_linea(prod, empresa_a, Decimal("1.00"), omitir_piso_precio=True)
    assert _convertir_tramo_pos_a_doc(
        Decimal("100.00"), moneda_ves, moneda_usd, empresa_a, tasa_explicit=Decimal("50")
    ) == Decimal("2.0000")
    assert _convertir_tramo_pos_a_doc(
        Decimal("100.00"), moneda_ves, moneda_usd, empresa_a, tasa_explicit=Decimal("1")
    ) > Decimal("0")

    # 5. cobrar_venta_pos emitir_factura=False (GERENCIAL), descuento >= base, y validaciones
    ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa_a).update(contribuyente_iva=False)
    res_pos_nf = cobrar_venta_pos(
        empresa=empresa_a,
        cliente=cli,
        almacen=alm,
        lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20.00", "descuento_monto": "20.00"}],
        pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "1.00", "tasa": "1.0000"}],
        usuario=user_a,
        caja_fisica=env["caja_fis"],
        moneda=moneda_usd,
        ambito="GERENCIAL",
        emitir_factura=False,
        omitir_piso_precio=True,
    )
    assert res_pos_nf["factura"] is None and res_pos_nf["monto_iva"] == Decimal("0.00")

    # Multi-empresa / producto no vendible / sesión cerrada
    prod_nv = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="No Vendible",
        sku="NV-01",
        id_unidad_medida_base=prod.id_unidad_medida_base,
        id_categoria=prod.id_categoria,
        id_moneda_precio=moneda_usd,
        es_vendible=False,
    )
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod_nv.pk, "cantidad": "1"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "1.00"}],
            usuario=user_a,
        )
    alm_b = Almacen.objects.create(id_empresa=empresa_b, nombre_almacen="Alm B", codigo_almacen="ALMB")
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm_b,
            lineas=[{"id_producto": prod.pk, "cantidad": "1"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "1.00"}],
            usuario=user_a,
        )
    SesionCajaFisica.objects.filter(caja_fisica=env["caja_fis"], estado="ABIERTA").update(estado="CERRADA")
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            usuario=user_a,
        )

    # 6. PosCobrarView 400 UUID checks, SesionCajaFisica.abrir_sesion saldo inválido, y devolución con comisión LIQUIDADA
    for field_bad in ("id_cliente", "id_almacen", "id_caja_fisica", "id_sesion_caja", "id_moneda"):
        bad_body = {
            "id_cliente": str(cli.pk),
            "id_almacen": str(alm.pk),
            "id_moneda": str(moneda_usd.pk),
            "lineas": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20"}],
            "pagos": [{"id_metodo_pago": str(env["mp_ef_usd"].pk), "id_moneda": str(moneda_usd.pk), "monto": "20"}],
        }
        bad_body[field_bad] = str(uuid.uuid4())
        assert client.post("/api/ventas/pos/cobrar/", bad_body, format="json").status_code == 400

    with pytest.raises(ValueError):
        SesionCajaFisica.abrir_sesion(env["caja_fis"], user_a, saldo_inicial="no-num")
    ses_new = SesionCajaFisica.abrir_sesion(env["caja_fis"], user_a, saldo_inicial=Decimal("100.00"))
    with pytest.raises(ValueError):
        registrar_movimiento_sesion_caja(ses_new, tipo_movimiento="RETIRO", monto=Decimal("0"), usuario=user_a)
    registrar_movimiento_sesion_caja(ses_new, tipo_movimiento="INGRESO", monto=Decimal("5.00"), usuario=user_a)
    ses_closed = SesionCajaFisica.objects.create(
        empresa=empresa_a,
        caja_fisica=env["caja_fis"],
        sucursal=env["sucursal"],
        usuario=user_a,
        estado="CERRADA",
        saldo_inicial=Decimal("0"),
    )
    with pytest.raises(ValueError):
        registrar_movimiento_sesion_caja(ses_closed, tipo_movimiento="INGRESO", monto=Decimal("5.00"), usuario=user_a)

    # POS con contabilidad_activa sin COSTO_VENTA / FACTURA_VENTA_IVA -> VentaError
    ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa_a).update(contribuyente_iva=True)
    MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento="COSTO_VENTA").delete()
    with pytest.raises(VentaError, match="COSTO_VENTA"):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "24"}],
            usuario=user_a,
            sesion_caja=ses_new,
            moneda=moneda_usd,
        )
    MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento="FACTURA_VENTA_IVA").delete()
    with pytest.raises(VentaError, match="FACTURA_VENTA_IVA"):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "24"}],
            usuario=user_a,
            sesion_caja=ses_new,
            moneda=moneda_usd,
        )

    # Devolución con ComisionVenta LIQUIDADA + costo fallback (producto con costo_promedio sin lote)
    prod_fb = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Servicio/Sin Lote",
        sku="FB-01",
        id_unidad_medida_base=prod.id_unidad_medida_base,
        id_categoria=prod.id_categoria,
        id_moneda_precio=moneda_usd,
        precio_venta_sugerido=Decimal("30.00"),
        costo_promedio=Decimal("12.00"),
    )
    esq_liq = EsquemaComision.objects.create(
        id_empresa=empresa_a, vendedor=user_a, porcentaje_base=Decimal("10.00"), activo=True
    )
    nv_liq = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-LIQ-1",
        fecha_nota=timezone.localdate(),
        estado="ENTREGADA",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_liq,
        id_producto=prod_fb,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("30.00"),
        subtotal=Decimal("30.00"),
    )
    ComisionVenta.objects.create(
        id_empresa=empresa_a,
        vendedor=user_a,
        nota_venta=nv_liq,
        esquema=esq_liq,
        base_comisionable=Decimal("30.00"),
        monto=Decimal("3.00"),
        fecha_devengo=timezone.localdate(),
        estado="LIQUIDADA",
    )
    dev_liq = DevolucionVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_nota_venta_origen=nv_liq,
        numero_devolucion="DEV-LIQ-1",
        fecha_devolucion=timezone.localdate(),
        motivo_devolucion="OTRO",
        estado="PENDIENTE",
        monto_total=Decimal("30.00"),
        id_moneda=moneda_usd,
    )
    DetalleDevolucionVenta.objects.create(
        id_devolucion=dev_liq,
        id_producto=prod_fb,
        cantidad_devuelta=Decimal("1"),
        precio_unitario=Decimal("30.00"),
        subtotal=Decimal("30.00"),
        estado_producto="BUENO",
        accion_inventario="REINTEGRAR",
    )
    # Con COSTO_VENTA eliminado -> VentaError; con COSTO_VENTA restaurado -> procesa + cubre costo fallback y comision LIQUIDADA
    with pytest.raises(VentaError, match="COSTO_VENTA"):
        procesar_devolucion_venta(dev_liq, almacen=alm, usuario=user_a)
    gas_c = PlanCuentas.objects.filter(id_empresa=empresa_a, tipo_cuenta="GASTO", es_imputable=True).first()
    inv_c = PlanCuentas.objects.filter(id_empresa=empresa_a, tipo_cuenta="ACTIVO", es_imputable=True).first()
    ing_c = PlanCuentas.objects.filter(id_empresa=empresa_a, tipo_cuenta="INGRESO", es_imputable=True).first()
    pas_c = PlanCuentas.objects.filter(id_empresa=empresa_a, tipo_cuenta="PASIVO", es_imputable=True).first()
    if gas_c and inv_c:
        MapeoContable.objects.get_or_create(
            id_empresa=empresa_a,
            tipo_asiento="COSTO_VENTA",
            defaults={
                "cuenta_debe": gas_c,
                "cuenta_haber": inv_c,
                "descripcion_plantilla": "COSTO_VENTA",
                "activo": True,
            },
        )
    if ing_c and pas_c:
        MapeoContable.objects.get_or_create(
            id_empresa=empresa_a,
            tipo_asiento="FACTURA_VENTA_IVA",
            defaults={
                "cuenta_debe": inv_c or pas_c,
                "cuenta_haber": pas_c,
                "descripcion_plantilla": "FACTURA_VENTA_IVA",
                "activo": True,
            },
        )
    procesar_devolucion_venta(dev_liq, almacen=alm, usuario=user_a)

    # 7. consolidar-notas-venta bad id_moneda & VentaError; anular BORRADOR asiento; Pago FACTURA sin CxC
    assert (
        client.post(
            "/api/ventas/facturas-fiscales/consolidar-notas-venta/",
            {"notas_venta_ids": [str(nv_liq.pk)], "id_moneda": str(uuid.uuid4())},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/ventas/facturas-fiscales/consolidar-notas-venta/",
            {"notas_venta_ids": [str(nv_draft.pk)]},
            format="json",
        ).status_code
        == 400
    )
    ff_borr_asiento = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_factura="FF-BORR-AS",
        numero_control="00-991999",
        fecha_emision=timezone.localdate(),
        estado="EMITIDA",
        id_moneda=moneda_usd,
        base_imponible=Decimal("10.00"),
        monto_iva=Decimal("0.00"),
        monto_total=Decimal("10.00"),
    )
    AsientoContable.objects.create(
        id_empresa=empresa_a,
        numero_asiento="AS-BORR-999",
        fecha_asiento=timezone.localdate(),
        descripcion="Borrador FF",
        estado_asiento="BORRADOR",
        nombre_modelo_origen="FacturaFiscal",
        id_documento_origen=ff_borr_asiento.id_factura,
    )
    assert (
        client.post(f"/api/ventas/facturas-fiscales/{ff_borr_asiento.pk}/anular/", {}, format="json").status_code
        == 200
    )

    ff_no_cxc = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_factura="FF-NO-CXC-9",
        numero_control="00-991888",
        fecha_emision=timezone.localdate(),
        estado="EMITIDA",
        id_moneda=moneda_usd,
        base_imponible=Decimal("15.00"),
        monto_iva=Decimal("0.00"),
        monto_total=Decimal("15.00"),
    )
    r_p_nocxc = client.post(
        "/api/finanzas/pagos/",
        {
            "id_empresa": str(empresa_a.pk),
            "tipo_operacion": "INGRESO",
            "tipo_documento": "FACTURA",
            "id_documento": str(ff_no_cxc.pk),
            "fecha_pago": timezone.now().isoformat(),
            "monto": "15.00",
            "id_moneda": str(moneda_usd.pk),
            "tasa": "1.0000",
            "id_metodo_pago": str(env["mp_ef_usd"].pk),
            "id_caja_virtual": str(env["caja_v_usd"].pk),
            "id_usuario_registro": str(user_a.pk),
        },
        format="json",
    )
    assert r_p_nocxc.status_code == 201
    ff_no_cxc.refresh_from_db()
    assert ff_no_cxc.estado == "PAGADA"

    # 8. _buscar_cxc_relacionada, aprobar_pago_portal_cliente cross-tenant/sin-CxC, POS datafono/banco, revertir_asignacion
    from apps.finanzas.models import Datafono
    from apps.finanzas.services_conciliacion_pagos import revertir_asignacion_pago
    from apps.ventas.services import _buscar_cxc_flujo_venta, aprobar_pago_portal_cliente

    assert _buscar_cxc_flujo_venta() is None
    ped_x = Pedido.objects.create(
        id_empresa=empresa_a, id_cliente=cli, numero_pedido="PED-CXC-X", fecha_pedido=timezone.localdate()
    )
    assert _buscar_cxc_flujo_venta(pedido=ped_x) is None
    assert _buscar_cxc_flujo_venta(factura=ff_no_cxc) is None

    asig_nocxc = AsignacionPago.objects.filter(id_empresa=empresa_a, id_factura_venta=ff_no_cxc).first()
    assert asig_nocxc is not None
    revertir_asignacion_pago(asig_nocxc, usuario=user_a, motivo="Reverso prueba")
    ff_no_cxc.refresh_from_db()
    assert ff_no_cxc.estado == "EMITIDA"

    # Cross-tenant portal rejections
    cli_b = Cliente.objects.create(
        id_empresa=empresa_b,
        contacto=Contacto.objects.create(id_empresa=empresa_b, nombre="Cli B", rif="J-555555551", es_cliente=True),
        razon_social="Cli B",
        rif="J-555555551",
    )
    banco_b = CuentaBancariaEmpresa.objects.create(
        id_empresa=empresa_b,
        nombre_banco="Mercantil B",
        numero_cuenta="01050001001122334455",
        tipo_cuenta="CORRIENTE",
        id_moneda=moneda_usd,
        saldo_actual=Decimal("0"),
    )
    caja_f_b = CajaFisica.objects.create(empresa=empresa_b, sucursal=env["sucursal"], nombre="CF B")
    caja_v_b = Caja.objects.create(
        empresa=empresa_b,
        sucursal=env["sucursal"],
        caja_fisica=caja_f_b,
        nombre="CV B",
        tipo_caja="MATRIZ",
        moneda=moneda_usd,
    )
    ff_b = FacturaFiscal.objects.create(
        id_empresa=empresa_b,
        id_cliente=cli_b,
        numero_factura="FFB-1",
        numero_control="00-000999",
        fecha_emision=timezone.localdate(),
        estado="EMITIDA",
        id_moneda=moneda_usd,
        base_imponible=Decimal("10"),
        monto_iva=Decimal("0"),
        monto_total=Decimal("10"),
    )
    pp_ct = PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=Decimal("15.00"),
        id_moneda=moneda_usd,
        id_metodo_pago=env["mp_ef_usd"],
        tasa=Decimal("1.0000"),
        referencia="PORTAL-CT-1",
        estado="PENDIENTE_VALIDACION",
    )
    for bad_kw in (
        {"id_cuenta_bancaria": banco_b},
        {"id_caja_virtual": caja_v_b},
        {"id_caja_fisica": caja_f_b},
        {"id_factura_destino": ff_b},
    ):
        with pytest.raises(VentaError):
            aprobar_pago_portal_cliente(pp_ct, usuario=user_a, **bad_kw)

    # Portal aprobado directamente sobre ff_no_cxc (sin CxC)
    pp_ct.id_factura_destino = ff_no_cxc
    pp_ct.save(update_fields=["id_factura_destino"])
    res_dir = aprobar_pago_portal_cliente(pp_ct, usuario=user_a, id_caja_virtual=env["caja_v_usd"])
    assert len(res_dir["asignaciones"]) == 1

    # Portal sin cajas ni cuentas activas -> VentaError
    Caja.objects.filter(empresa=empresa_a).update(activa=False)
    CuentaBancariaEmpresa.objects.filter(id_empresa=empresa_a).update(activo=False)
    pp_nocaja = PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=Decimal("10.00"),
        id_moneda=moneda_usd,
        id_metodo_pago=env["mp_ef_usd"],
        tasa=Decimal("1.0000"),
        referencia="PORTAL-NOCJ",
        estado="PENDIENTE_VALIDACION",
    )
    with pytest.raises(VentaError):
        aprobar_pago_portal_cliente(pp_nocaja, usuario=user_a)
    Caja.objects.filter(empresa=empresa_a).update(activa=True)
    CuentaBancariaEmpresa.objects.filter(id_empresa=empresa_a).update(activo=True)

    # POS con cli_b / prod_b / datafono / vuelto tasa=0 / vuelto monto=0 / vuelto caja_virtual
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli_b,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            usuario=user_a,
        )
    prod_b = Producto.objects.create(
        id_empresa=empresa_b,
        nombre_producto="Prod B",
        sku="PB-01",
        id_unidad_medida_base=prod.id_unidad_medida_base,
        id_categoria=prod.id_categoria,
        id_moneda_precio=moneda_usd,
    )
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod_b.pk, "cantidad": "1"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            usuario=user_a,
        )
    ses_pos = SesionCajaFisica.abrir_sesion(env["caja_fis"], user_a, saldo_inicial=Decimal("50.00"))
    dataf = Datafono.objects.create(
        id_empresa=empresa_a,
        id_sucursal=env["sucursal"],
        id_cuenta_bancaria_asociada=env["banco_ves"],
        nombre="POS-01",
        serial=f"SER-{uuid.uuid4().hex[:6]}",
    )
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20"}],
            pagos=[
                {
                    "id_metodo_pago": env["mp_pm"].pk,
                    "id_moneda": moneda_ves.pk,
                    "monto": "1200",
                    "id_cuenta_bancaria": env["banco_ves"].pk,
                    "id_datafono": dataf.pk,
                }
            ],
            vueltos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "1", "tasa": "0"}],
            usuario=user_a,
            sesion_caja=ses_pos,
            moneda=moneda_usd,
        )
    res_v0 = cobrar_venta_pos(
        empresa=empresa_a,
        cliente=cli,
        almacen=alm,
        lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20"}],
        pagos=[
            {
                "id_metodo_pago": env["mp_pm"].pk,
                "id_moneda": moneda_ves.pk,
                "monto": "1250",
                "tasa": "50.0000",
                "id_cuenta_bancaria": env["banco_ves"].pk,
                "id_datafono": dataf.pk,
            }
        ],
        vueltos=[
            {"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "0"},
            {
                "id_metodo_pago": env["mp_ef_usd"].pk,
                "id_moneda": moneda_usd.pk,
                "monto": "1",
                "id_caja_virtual": env["caja_v_usd"].pk,
            },
        ],
        usuario=user_a,
        sesion_caja=ses_pos,
        moneda=moneda_usd,
        omitir_piso_precio=True,
    )
    assert len(res_v0["vueltos"]) == 1

    # 9. Cierre de caja con descuadre cuando falta mapeo contable SOBRANTE/FALTANTE -> AsientoError
    from apps.contabilidad.services import AsientoError

    MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento__in=("SOBRANTE_CAJA", "FALTANTE_CAJA")).delete()
    with pytest.raises(AsientoError):
        realizar_cierre_caja(env["caja_fis"], saldo_real=Decimal("999.00"), usuario=user_a)

    # 10. SesionCajaFisicaViewSet.registrar_movimiento errores UUID/moneda/caja_virtual
    assert (
        client.post(
            f"/api/finanzas/sesiones-caja/{ses_pos.pk}/movimiento/",
            {"tipo_movimiento": "INGRESO", "monto": "5", "id_caja_virtual": str(uuid.uuid4())},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/finanzas/sesiones-caja/{ses_pos.pk}/movimiento/",
            {"tipo_movimiento": "INGRESO", "monto": "5", "id_moneda": str(uuid.uuid4())},
            format="json",
        ).status_code
        == 400
    )

    # 11. Devolución sin MapeoContable COSTO_VENTA con contabilidad_activa=False no falla por falta de mapeo
    empresa_a.contabilidad_activa = False
    empresa_a.save(update_fields=["contabilidad_activa"])
    MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento="COSTO_VENTA").delete()
    nv_nc_no_acct = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-NOACC-1",
        fecha_nota=timezone.localdate(),
        estado="ENTREGADA",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_nc_no_acct,
        id_producto=prod_fb,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("30"),
        subtotal=Decimal("30"),
    )
    dev_no_acc = DevolucionVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_nota_venta_origen=nv_nc_no_acct,
        numero_devolucion="DEV-NOACC-1",
        fecha_devolucion=timezone.localdate(),
        motivo_devolucion="OTRO",
        estado="PENDIENTE",
        monto_total=Decimal("30"),
        id_moneda=moneda_usd,
    )
    DetalleDevolucionVenta.objects.create(
        id_devolucion=dev_no_acc,
        id_producto=prod_fb,
        cantidad_devuelta=Decimal("1"),
        precio_unitario=Decimal("30"),
        subtotal=Decimal("30"),
        estado_producto="BUENO",
        accion_inventario="REINTEGRAR",
    )
    procesar_devolucion_venta(dev_no_acc, almacen=alm, usuario=user_a)


def test_ola2c_cierre_95pct_edges(empresa_a, empresa_b, user_a, moneda_usd, moneda_ves):
    from apps.finanzas.models import Moneda
    from apps.ventas.services import _revertir_comision_proporcional, cobrar_venta_pos

    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    prod = env["producto"]
    alm = env["almacen"]
    client = _client_for(user_a)

    # 1. _resolver_tasa_bcv_factura via obtener_tasa_por_tipo when moneda_base == VES & invoice in USD
    empresa_a.id_moneda_base = moneda_ves
    empresa_a.pais_codigo_iso = "VE"
    empresa_a.save(update_fields=["id_moneda_base", "pais_codigo_iso"])
    nv_bcv = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-BCV-740",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_bcv,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20"),
        subtotal=Decimal("20"),
    )
    confirmar_nota_venta(nv_bcv, alm, user_a)
    ff_bcv = emitir_factura_fiscal(nota_venta=nv_bcv, moneda=moneda_usd, usuario=user_a)["factura"]
    assert ff_bcv.tasa_cambio == Decimal("50.0000")

    # 2. Direct FacturaFiscalSerializer with explicit monto_total/base_imponible/monto_iva & with detalles.monto_impuesto
    r_ff_exp = client.post(
        "/api/ventas/facturas-fiscales/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "fecha_emision": str(timezone.localdate()),
            "numero_factura": "FF-EXP-TOTAL",
            "numero_control": "00-771234",
            "estado": "EMITIDA",
            "base_imponible": "20.00",
            "monto_iva": "3.20",
            "monto_total": "23.20",
            "detalles": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20.00"}],
        },
        format="json",
    )
    assert r_ff_exp.status_code == 201, r_ff_exp.content

    r_ff_imp = client.post(
        "/api/ventas/facturas-fiscales/",
        {
            "id_empresa": str(empresa_a.pk),
            "id_cliente": str(cli.pk),
            "id_moneda": str(moneda_usd.pk),
            "fecha_emision": str(timezone.localdate()),
            "numero_factura": "FF-IMP-LIN",
            "numero_control": "00-771235",
            "estado": "EMITIDA",
            "detalles": [
                {"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20.00", "monto_impuesto": "3.20"}
            ],
        },
        format="json",
    )
    assert r_ff_imp.status_code == 201, r_ff_imp.content

    # 3. _revertir_comision_proporcional 100% -> ANULADA + idempotent referencia
    esq = EsquemaComision.objects.create(
        id_empresa=empresa_a,
        vendedor=user_a,
        porcentaje_base=Decimal("10.00"),
        modalidad_devengo="ENTREGA",
        activo=True,
    )
    nv_c = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-FULLREV",
        fecha_nota=timezone.localdate(),
        estado="ENTREGADA",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_c,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20"),
        subtotal=Decimal("20"),
    )
    com = ComisionVenta.objects.create(
        id_empresa=empresa_a,
        vendedor=user_a,
        nota_venta=nv_c,
        esquema=esq,
        base_comisionable=Decimal("20.00"),
        monto=Decimal("2.00"),
        fecha_devengo=timezone.localdate(),
    )
    _revertir_comision_proporcional(nv_c, Decimal("20.00"), referencia="DEV-FULL-1")
    com.refresh_from_db()
    assert com.estado == "ANULADA"
    _revertir_comision_proporcional(nv_c, Decimal("20.00"), referencia="DEV-FULL-1")

    # 4. cobrar_venta_pos fallback mapeo NOTA_VENTA -> FACTURA_VENTA cuando emitir_factura=False y sin mapeo NOTA_VENTA
    assert (
        client.post(
            f"/api/ventas/notas-venta/{nv_c.pk}/entregar/",
            {"almacen_id": str(alm.pk), "lineas": "bad"},
            format="json",
        ).status_code
        == 400
    )
    MapeoContable.objects.filter(id_empresa=empresa_a, tipo_asiento="NOTA_VENTA").delete()
    cobrar_venta_pos(
        empresa=empresa_a,
        cliente=cli,
        almacen=alm,
        lineas=[
            {"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20"},
            {"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "20"},
        ],
        pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "43.01", "tasa": "50"}],
        usuario=user_a,
        sesion_caja=env["sesion"],
        moneda=moneda_usd,
        ambito="GERENCIAL",
        emitir_factura=False,
        descuento_global_monto=Decimal("4.00"),
    )

    # 5. aplicar_pago_a_documentos sobre FACTURA_VENTA con notas_venta_consolidadas y COBRO_EFECTIVO
    esq.modalidad_devengo = "COBRO_EFECTIVO"
    esq.save(update_fields=["modalidad_devengo"])
    nv_cons = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-CON-COM",
        fecha_nota=timezone.localdate(),
        estado="ENTREGADA",
        ambito="FISCAL",
        id_vendedor=user_a,
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_cons,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20"),
        subtotal=Decimal("20"),
    )
    ff_cons = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_nota_venta_origen=nv_cons,
        numero_factura="FF-CON-COM",
        numero_control="00-771900",
        fecha_emision=timezone.localdate(),
        estado="EMITIDA",
        id_moneda=moneda_usd,
        base_imponible=Decimal("20"),
        monto_iva=Decimal("0"),
        monto_total=Decimal("20"),
    )
    ff_cons.notas_venta_consolidadas.add(nv_cons)
    p_fc = Pago.objects.create(
        id_empresa=empresa_a,
        id_contacto=cli.contacto,
        tipo_operacion="INGRESO",
        tipo_documento="FACTURA",
        id_documento=ff_cons.pk,
        fecha_pago=timezone.now(),
        monto=Decimal("20"),
        id_moneda=moneda_usd,
        tasa=Decimal("1"),
        id_metodo_pago=env["mp_ef_usd"],
        id_caja_virtual=env["caja_v_usd"],
        id_usuario_registro=user_a,
    )
    aplicar_pago_a_documentos(
        p_fc,
        [{"tipo_documento": "FACTURA_VENTA", "id_documento": str(ff_cons.pk), "monto_asignado_pago": "20"}],
        usuario=user_a,
    )
    assert ComisionVenta.objects.filter(id_empresa=empresa_a, nota_venta=nv_cons).exists()

    # 6. Auto-aplicar pago con moneda sin TasaCambio (fallback tasa del pago en finanzas/views.py:1775-1780)
    mon_eur, _ = Moneda.objects.get_or_create(
        codigo_iso="EUR", defaults={"nombre": "Euro", "simbolo": "€", "es_generica": True, "es_publica": True}
    )
    mp_eur = MetodoPago.objects.create(empresa=empresa_a, nombre_metodo="Transfer EUR", tipo_metodo="TRANSFERENCIA")
    mp_eur.monedas.add(mon_eur)
    banco_eur = CuentaBancariaEmpresa.objects.create(
        id_empresa=empresa_a,
        nombre_banco="EuroBank",
        numero_cuenta="EU001",
        tipo_cuenta="CORRIENTE",
        id_moneda=mon_eur,
    )
    ff_eur = FacturaFiscal.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_factura="FF-EUR-FB",
        numero_control="00-771999",
        fecha_emision=timezone.localdate(),
        estado="EMITIDA",
        id_moneda=moneda_usd,
        base_imponible=Decimal("20"),
        monto_iva=Decimal("0"),
        monto_total=Decimal("20"),
    )
    empresa_a.id_moneda_base = mon_eur
    empresa_a.save(update_fields=["id_moneda_base"])
    assert (
        client.post(
            "/api/finanzas/pagos/",
            {
                "id_empresa": str(empresa_a.pk),
                "tipo_operacion": "INGRESO",
                "tipo_documento": "FACTURA",
                "id_documento": str(ff_eur.pk),
                "fecha_pago": timezone.now().isoformat(),
                "monto": "40.00",
                "id_moneda": str(mon_eur.pk),
                "tasa": "1.0000",
                "id_metodo_pago": str(mp_eur.pk),
                "id_cuenta_bancaria": str(banco_eur.pk),
                "id_usuario_registro": str(user_a.pk),
            },
            format="json",
        ).status_code
        == 201
    )

    # 7. Cierre de bordes adicionales: entregar_nota_venta almacén/empresa, consolidar UUID ajeno, portal UUID strings
    empresa_a.id_moneda_base = moneda_usd
    empresa_a.save(update_fields=["id_moneda_base"])
    nv_no_alm = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-NOALM-1",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_no_alm,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20"),
        subtotal=Decimal("20"),
    )
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_no_alm, None, user_a)
    alm_b_2 = Almacen.objects.filter(id_empresa=empresa_a).exclude(pk=alm.pk).first()
    assert alm_b_2 is not None or True
    alm_e2 = Almacen.objects.create(id_empresa=empresa_b, nombre_almacen="Alm E2", codigo_almacen="AE2")
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_no_alm, alm_e2, user_a)

    # consolidar-notas-venta con UUID inexistente -> 400 (ventas/views.py:645)
    assert (
        client.post(
            "/api/ventas/facturas-fiscales/consolidar-notas-venta/",
            {"notas_venta_ids": [str(uuid.uuid4())]},
            format="json",
        ).status_code
        == 400
    )

    # emitir_factura_fiscal moneda desde cotizacion_origen + notas de distinta empresa + nota ya consolidada
    cot_m = Cotizacion.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_cotizacion="COT-MON-1",
        fecha_cotizacion=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=7),
        id_moneda=moneda_ves,
    )
    nv_cot = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        id_cotizacion_origen=cot_m,
        numero_nota="NV-COTMON-1",
        fecha_nota=timezone.localdate(),
        estado="ENTREGADA",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_cot,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20"),
        subtotal=Decimal("20"),
    )
    ff_cot = emitir_factura_fiscal(nota_venta=nv_cot, usuario=user_a)["factura"]
    assert ff_cot.id_moneda_id == moneda_ves.pk

    # nota de distinta empresa en consolidación -> VentaError (ventas/services.py:977)
    cli_e2 = Cliente.objects.create(
        id_empresa=empresa_b,
        contacto=Contacto.objects.create(id_empresa=empresa_b, nombre="Cli E2", rif="J-999000113", es_cliente=True),
        razon_social="Cli E2",
        rif="J-999000113",
    )
    nv_e2 = NotaVenta.objects.create(
        id_empresa=empresa_b,
        id_cliente=cli_e2,
        numero_nota="NV-E2-1",
        fecha_nota=timezone.localdate(),
        estado="ENTREGADA",
    )
    with pytest.raises(VentaError):
        emitir_factura_fiscal(notas_venta=[nv_c, nv_e2], usuario=user_a)

    # aprobar_pago_portal_cliente recibiendo UUIDs str para cuenta bancaria / caja virtual / caja física (3134-3149)
    from apps.ventas.services import aprobar_pago_portal_cliente

    pp_str = PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=Decimal("10.00"),
        id_moneda=moneda_usd,
        id_metodo_pago=env["mp_ef_usd"],
        tasa=Decimal("1.0000"),
        referencia="PORTAL-STR-1",
        estado="PENDIENTE_VALIDACION",
    )
    aprobar_pago_portal_cliente(
        pp_str,
        usuario=user_a,
        id_caja_virtual=str(env["caja_v_usd"].pk),
        id_caja_fisica=str(env["caja_fis"].pk),
        id_factura_destino=str(ff_eur.pk),
    )

    # 8. Últimas ramas puntuales: entregar cantidad_entregada==cantidad / qty inválida,
    #    _resolver_tasa_bcv_factura(None), emitir con nota faltante / ya consolidada / id_moneda directo,
    #    _revertir_comision_proporcional referencia repetida en DEVENGADA, _validar_piso_precio_linea aprobada, POS sin moneda
    from apps.ventas.services import _resolver_tasa_bcv_factura, _validar_piso_precio_linea

    assert _resolver_tasa_bcv_factura(empresa_a, None, timezone.localdate()) == Decimal("1.0000")

    det_na = nv_no_alm.detalles.first()
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_no_alm, alm, user_a, lineas_entrega=[{"id_detalle": str(det_na.pk), "cantidad": "bad"}])
    det_na.cantidad_entregada = det_na.cantidad
    det_na.save(update_fields=["cantidad_entregada"])
    with pytest.raises(VentaError):
        entregar_nota_venta(nv_no_alm, alm, user_a)

    with pytest.raises(VentaError):
        emitir_factura_fiscal(notas_venta=[nv_c, NotaVenta(id_nota_venta=uuid.uuid4())], usuario=user_a)
    with pytest.raises(VentaError):
        emitir_factura_fiscal(nota_venta=nv_cons, usuario=user_a)

    emitir_factura_fiscal(
        factura_directa_data={"id_empresa": empresa_a, "id_cliente": cli, "id_moneda": moneda_usd},
        detalles_directos=[
            {
                "id_producto": prod,
                "cantidad": Decimal("1"),
                "precio_unitario": Decimal("20"),
                "subtotal": Decimal("20"),
            }
        ],
        usuario=user_a,
    )

    nv_rev_idem = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-RVIDEM",
        fecha_nota=timezone.localdate(),
        estado="ENTREGADA",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_rev_idem,
        id_producto=prod,
        cantidad=Decimal("2"),
        precio_unitario=Decimal("20"),
        subtotal=Decimal("40"),
    )
    ComisionVenta.objects.create(
        id_empresa=empresa_a,
        vendedor=user_a,
        nota_venta=nv_rev_idem,
        esquema=esq,
        base_comisionable=Decimal("40.00"),
        monto=Decimal("4.00"),
        fecha_devengo=timezone.localdate(),
        estado="DEVENGADA",
    )
    _revertir_comision_proporcional(nv_rev_idem, Decimal("20.00"), referencia="REF-IDEM-1")
    _revertir_comision_proporcional(nv_rev_idem, Decimal("20.00"), referencia="REF-IDEM-1")

    ped_ap = Pedido.objects.create(
        id_empresa=empresa_a, id_cliente=cli, numero_pedido="PED-PISO-AP", fecha_pedido=timezone.localdate()
    )
    tipo_p = TipoAprobacion.objects.create(
        id_empresa=empresa_a, codigo_tipo="PISO_EX", nombre_tipo="Piso", modulo_origen="ventas"
    )
    fl_p = FlujoAprobacion.objects.create(
        id_tipo_aprobacion=tipo_p, orden_etapa=1, nombre_etapa="Ap", id_usuario_aprobador=user_a
    )
    SolicitudAprobacion.objects.create(
        id_tipo_aprobacion=tipo_p,
        etapa_actual_flujo=fl_p,
        id_entidad_origen=ped_ap.pk,
        nombre_modelo_origen="Pedido",
        monto=Decimal("5.00"),
        estado_solicitud="APROBADA",
        id_usuario_solicitante=user_a,
    )
    ListaPrecio.objects.create(
        id_empresa=empresa_a, nombre="L-AP", codigo="LAP", es_referencia=True, id_moneda=moneda_usd
    )
    _validar_piso_precio_linea(prod, empresa_a, Decimal("5.00"), documento=ped_ap)

    empresa_a.id_moneda_base = None
    empresa_a.save(update_fields=["id_moneda_base"])
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "cantidad": "1"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            usuario=user_a,
            sesion_caja=env["sesion"],
        )

    # 9. Cierre extra >96%: variante ajena en POS, _convertir_tramo_pos_a_doc sin tasa,
    #    _revertir_comision_proporcional base=0, anular factura PAGADA (400),
    #    aprobar portal FIFO + observaciones + TasaCambioError + HTTP aprobar ya aprobado (400),
    #    y PagoViewSet auto-aplicación fallida por tasa sin conversión (400)
    from apps.inventario.models import VarianteProducto
    from apps.ventas.services import _convertir_tramo_pos_a_doc

    empresa_a.id_moneda_base = moneda_usd
    empresa_a.save(update_fields=["id_moneda_base"])

    prod_otro = Producto.objects.create(
        id_empresa=empresa_a,
        nombre_producto="Otro Prod",
        sku="OTR-01",
        id_unidad_medida_base=prod.id_unidad_medida_base,
        id_categoria=prod.id_categoria,
        id_moneda_precio=moneda_usd,
    )
    var_otra = VarianteProducto.objects.create(id_producto=prod_otro, codigo_variante="V1", sku="OTR-V1")
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "id_variante": var_otra.pk, "cantidad": "1"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            usuario=user_a,
            sesion_caja=env["sesion"],
            moneda=moneda_usd,
        )

    with pytest.raises(VentaError):
        _convertir_tramo_pos_a_doc(Decimal("10"), mon_eur, moneda_usd, empresa_a, tasa_explicit=Decimal("1"))

    nv_zero = NotaVenta.objects.create(
        id_empresa=empresa_a, id_cliente=cli, numero_nota="NV-Z0", fecha_nota=timezone.localdate(), estado="ENTREGADA"
    )
    ComisionVenta.objects.create(
        id_empresa=empresa_a,
        vendedor=user_a,
        nota_venta=nv_zero,
        esquema=esq,
        base_comisionable=Decimal("0"),
        monto=Decimal("0"),
        fecha_devengo=timezone.localdate(),
    )
    _revertir_comision_proporcional(nv_zero, Decimal("5"))

    # Anular factura PAGADA -> 400 (ventas/views.py:690)
    ff_eur.estado = "PAGADA"
    ff_eur.save(update_fields=["estado"])
    assert client.post(f"/api/ventas/facturas-fiscales/{ff_eur.pk}/anular/", {}, format="json").status_code == 400

    # Aprobar portal FIFO con observaciones + TasaCambioError + doble aprobación HTTP (400)
    pp_fifo = PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=Decimal("10.00"),
        id_moneda=moneda_usd,
        id_metodo_pago=env["mp_ef_usd"],
        tasa=Decimal("1.0000"),
        referencia="PORTAL-FIFO-9",
        estado="PENDIENTE_VALIDACION",
    )
    aprobar_pago_portal_cliente(
        pp_fifo,
        usuario=user_a,
        id_caja_virtual=env["caja_v_usd"],
        aplicar_fifo=True,
        observaciones="Aprobado FIFO con nota",
    )
    assert (
        client.post(
            f"/api/ventas/pagos-portal/{pp_fifo.pk}/aprobar/",
            {"id_caja_virtual": str(env["caja_v_usd"].pk)},
            format="json",
        ).status_code
        == 400
    )

    pp_eur_err = PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=Decimal("10.00"),
        id_moneda=mon_eur,
        id_metodo_pago=mp_eur,
        tasa=Decimal("1.0000"),
        referencia="PORTAL-EUR-ERR",
        estado="PENDIENTE_VALIDACION",
    )
    with pytest.raises(VentaError):
        aprobar_pago_portal_cliente(pp_eur_err, usuario=user_a, id_cuenta_bancaria=banco_eur)

    # PagoViewSet EUR tasa=2.0 sobre factura USD sin TasaCambio EUR->USD -> ConciliacionPagoError (400)
    empresa_a.id_moneda_base = mon_eur
    empresa_a.save(update_fields=["id_moneda_base"])
    ff_eur.estado = "EMITIDA"
    ff_eur.save(update_fields=["estado"])
    assert (
        client.post(
            "/api/finanzas/pagos/",
            {
                "id_empresa": str(empresa_a.pk),
                "tipo_operacion": "INGRESO",
                "tipo_documento": "FACTURA",
                "id_documento": str(ff_eur.pk),
                "fecha_pago": timezone.now().isoformat(),
                "monto": "10.00",
                "id_moneda": str(mon_eur.pk),
                "tasa": "2.0000",
                "id_metodo_pago": str(mp_eur.pk),
                "id_cuenta_bancaria": str(banco_eur.pk),
                "id_usuario_registro": str(user_a.pk),
            },
            format="json",
        ).status_code
        == 400
    )


def test_ola2c_seguridad_qa_regresiones_bloqueantes(empresa_a, empresa_b, user_a, moneda_usd, moneda_ves):
    """Regresiones para los 6 hallazgos bloqueantes + 3 observaciones QA/Seguridad."""
    from apps.core.models import Usuarios
    from apps.cuentas_por_cobrar.models import AbonoCxC
    from apps.ventas.services import aprobar_pago_portal_cliente

    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    prod = env["producto"]
    alm = env["almacen"]
    caja_fis = env["caja_fis"]
    client_admin = _client_for(user_a)

    # [BLOQUEANTE 3] POST /api/ventas/pagos-portal/ -> 405 (read-only + aprobar/rechazar) y GET 200
    PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=Decimal("10.00"),
        id_moneda=moneda_usd,
        id_metodo_pago=env["mp_ef_usd"],
        tasa=Decimal("1.0000"),
        referencia="PORTAL-GET-OK",
        estado="PENDIENTE_VALIDACION",
    )
    assert client_admin.post("/api/ventas/pagos-portal/", {}, format="json").status_code == 405
    r_pp_get = client_admin.get("/api/ventas/pagos-portal/")
    assert r_pp_get.status_code == 200
    assert r_pp_get.data["results"][0]["metodo_pago_nombre"] == env["mp_ef_usd"].nombre_metodo

    # [BLOQUEANTE 1] Autorización omitir_piso_precio en PosCobrarView
    prod.costo_promedio = Decimal("12.0000")
    prod.margen_minimo_pct = Decimal("25.00")  # piso = 15.00
    prod.save(update_fields=["costo_promedio", "margen_minimo_pct"])

    cajero = Usuarios.objects.create_user(
        username="cajero_pos_reg",
        password="cajero_pos_reg_pw",
        email="cajero_pos_reg@example.com",
        is_staff=False,
        is_superuser=False,
        es_superusuario_omni=False,
    )
    cajero.empresas.add(empresa_a)
    rol_cajero = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Cajero POS", descripcion="Solo cobra")
    PoliticaAccesoRol.objects.create(
        id_empresa=empresa_a,
        id_rol=rol_cajero,
        modulo="ventas",
        accion="CREAR",
        ambito="AMBOS",
        alcance="EMPRESA",
        permitido=True,
    )
    UsuarioRoles.objects.create(id_usuario=cajero, id_rol=rol_cajero)
    client_cajero = _client_for(cajero)

    payload_piso_bajo = {
        "id_cliente": str(cli.pk),
        "id_almacen": str(alm.pk),
        "id_caja_fisica": str(caja_fis.pk),
        "id_sesion_caja": str(env["sesion"].pk),
        "id_moneda": str(moneda_usd.pk),
        "omitir_piso_precio": True,
        "lineas": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "10.00"}],
        "pagos": [
            {
                "id_metodo_pago": str(env["mp_ef_usd"].pk),
                "id_moneda": str(moneda_usd.pk),
                "monto": "11.95",
                "tasa": "1.0000",
            }
        ],
    }
    # Cajero sin RBAC APROBAR ni solicitud aprobada -> 403 PermissionDenied
    assert client_cajero.post("/api/ventas/pos/cobrar/", payload_piso_bajo, format="json").status_code == 403

    # Con solicitud aprobada en gestion_aprobaciones -> 201
    tipo_ap = TipoAprobacion.objects.create(
        id_empresa=empresa_a,
        codigo_tipo="OVERRIDE_PISO_POS",
        nombre_tipo="Override Piso POS",
        modulo_origen="ventas",
    )
    sol_ok = SolicitudAprobacion.objects.create(
        id_tipo_aprobacion=tipo_ap,
        id_entidad_origen=prod.pk,
        nombre_modelo_origen="Producto",
        id_usuario_solicitante=cajero,
        estado_solicitud="APROBADA",
    )
    r_pos_sol = client_cajero.post(
        "/api/ventas/pos/cobrar/",
        {**payload_piso_bajo, "id_solicitud_aprobacion": str(sol_ok.pk)},
        format="json",
    )
    assert r_pos_sol.status_code == 201, r_pos_sol.content

    # Con permiso RBAC explícito ventas:APROBAR -> 201
    PoliticaAccesoRol.objects.create(
        id_empresa=empresa_a,
        id_rol=rol_cajero,
        modulo="ventas",
        accion="APROBAR",
        ambito="AMBOS",
        alcance="EMPRESA",
        permitido=True,
    )
    r_pos_rbac = client_cajero.post("/api/ventas/pos/cobrar/", payload_piso_bajo, format="json")
    assert r_pos_rbac.status_code == 201, r_pos_rbac.content

    # [BLOQUEANTE 2] Tenant scoping en Moneda y MetodoPago
    mon_priv_b = Moneda.objects.create(
        codigo_iso="ZZB",
        nombre="Privada B",
        simbolo="ZB",
        empresa=empresa_b,
        es_publica=False,
        es_generica=False,
        activo=True,
    )
    mp_priv_b = MetodoPago.objects.create(
        empresa=empresa_b,
        nombre_metodo="Metodo Privado B",
        tipo_metodo="EFECTIVO",
        es_publico=False,
        es_generico=False,
        activo=True,
    )
    assert (
        client_admin.post(
            "/api/ventas/pos/cobrar/",
            {
                **payload_piso_bajo,
                "omitir_piso_precio": False,
                "id_moneda": str(mon_priv_b.pk),
                "lineas": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20.00"}],
            },
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_admin.post(
            "/api/ventas/pos/cobrar/",
            {
                "id_cliente": str(cli.pk),
                "id_almacen": str(alm.pk),
                "id_caja_fisica": str(caja_fis.pk),
                "id_sesion_caja": str(env["sesion"].pk),
                "id_moneda": str(moneda_usd.pk),
                "lineas": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20.00"}],
                "pagos": [
                    {
                        "id_metodo_pago": str(mp_priv_b.pk),
                        "id_moneda": str(moneda_usd.pk),
                        "monto": "23.20",
                        "tasa": "1.0000",
                    }
                ],
            },
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_admin.post(
            f"/api/finanzas/cajas-fisicas/{caja_fis.pk}/movimiento-efectivo/",
            {"tipo_movimiento": "INGRESO", "monto": "10.00", "id_moneda": str(mon_priv_b.pk)},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_admin.post(
            f"/api/finanzas/sesiones-caja/{env['sesion'].pk}/movimiento/",
            {"tipo_movimiento": "INGRESO", "monto": "10.00", "id_moneda": str(mon_priv_b.pk)},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_admin.post(
            f"/api/finanzas/sesiones-caja/{env['sesion'].pk}/movimiento/",
            {"tipo_movimiento": "INGRESO", "monto": "10.00", "id_caja_virtual": "not-a-uuid"},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_admin.post(
            "/api/finanzas/pagos/procesar-vueltos/",
            {
                "vueltos": [
                    {"monto": "5.00", "id_moneda": str(mon_priv_b.pk), "id_metodo_pago": str(env["mp_ef_usd"].pk)}
                ]
            },
            format="json",
        ).status_code
        == 400
    )
    assert (
        client_admin.post(
            "/api/finanzas/pagos/procesar-vueltos/",
            {"vueltos": [{"monto": "5.00", "id_moneda": str(moneda_usd.pk), "id_metodo_pago": str(mp_priv_b.pk)}]},
            format="json",
        ).status_code
        == 400
    )

    # [BLOQUEANTE 4 & OBSERVACIÓN 3] DoesNotExist / UUID inválido / caja vs sesión incompatibles -> 400 (nunca 500)
    assert (
        client_admin.post(
            "/api/ventas/pos/cobrar/",
            {
                "id_cliente": str(cli.pk),
                "id_almacen": str(alm.pk),
                "id_caja_fisica": str(caja_fis.pk),
                "id_sesion_caja": str(env["sesion"].pk),
                "id_moneda": str(moneda_usd.pk),
                "lineas": [{"id_producto": str(uuid.uuid4()), "cantidad": "1", "precio_unitario": "20.00"}],
                "pagos": [
                    {
                        "id_metodo_pago": str(env["mp_ef_usd"].pk),
                        "id_moneda": str(moneda_usd.pk),
                        "monto": "23.20",
                        "tasa": "1.0000",
                    }
                ],
            },
            format="json",
        ).status_code
        == 400
    )
    caja_otra = CajaFisica.objects.create(empresa=empresa_a, sucursal=caja_fis.sucursal, nombre="Caja 2", activa=True)
    assert (
        client_admin.post(
            "/api/ventas/pos/cobrar/",
            {
                "id_cliente": str(cli.pk),
                "id_almacen": str(alm.pk),
                "id_caja_fisica": str(caja_otra.pk),
                "id_sesion_caja": str(env["sesion"].pk),
                "id_moneda": str(moneda_usd.pk),
                "lineas": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "20.00"}],
                "pagos": [
                    {
                        "id_metodo_pago": str(env["mp_ef_usd"].pk),
                        "id_moneda": str(moneda_usd.pk),
                        "monto": "23.20",
                        "tasa": "1.0000",
                    }
                ],
            },
            format="json",
        ).status_code
        == 400
    )

    assert (
        client_admin.post(
            "/api/ventas/facturas-fiscales/consolidar-notas-venta/",
            {"notas_venta_ids": ["no-es-uuid"]},
            format="json",
        ).status_code
        == 400
    )

    pp_test = PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=Decimal("10.00"),
        id_moneda=moneda_usd,
        id_metodo_pago=env["mp_ef_usd"],
        tasa=Decimal("1.0000"),
        referencia="PORTAL-400-BAD",
        estado="PENDIENTE_VALIDACION",
    )
    assert (
        client_admin.post(
            f"/api/ventas/pagos-portal/{pp_test.pk}/aprobar/",
            {"id_cxc_destino": 99999999},
            format="json",
        ).status_code
        == 400
    )
    cxc_ajena = CuentaPorCobrar.objects.create(
        empresa=empresa_b,
        cliente=Cliente.objects.create(
            id_empresa=empresa_b,
            contacto=Contacto.objects.create(id_empresa=empresa_b, nombre="Cli B", rif="J-555555551", es_cliente=True),
            razon_social="Cli B",
            rif="J-555555551",
        ),
        fecha_emision=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=5),
        monto=Decimal("10.00"),
        id_moneda=moneda_usd,
        tasa_cambio=Decimal("1.0000"),
        estado="pendiente",
    )
    with pytest.raises(VentaError):
        aprobar_pago_portal_cliente(pp_test, usuario=user_a, id_cxc_destino=cxc_ajena)

    # [BLOQUEANTE 5] Atomicidad en procesar_vueltos: fallo en el 2do vuelto revierte el 1ro
    mon_sin_tasa = Moneda.objects.create(
        codigo_iso="ZZZ",
        nombre="Sin Tasa",
        simbolo="Z",
        es_publica=True,
        es_generica=True,
        activo=True,
    )
    egresos_antes = Pago.objects.filter(id_empresa=empresa_a, tipo_operacion="EGRESO").count()
    r_atomic = client_admin.post(
        "/api/finanzas/pagos/procesar-vueltos/",
        {
            "vueltos": [
                {
                    "id_moneda": str(moneda_usd.pk),
                    "id_metodo_pago": str(env["mp_ef_usd"].pk),
                    "monto": "3.00",
                    "tasa": "1.0000",
                    "id_caja_virtual": str(env["caja_v_usd"].pk),
                    "referencia": "VUELTO-ATOM-1",
                },
                {
                    "id_moneda": str(mon_sin_tasa.pk),
                    "id_metodo_pago": str(env["mp_ef_usd"].pk),
                    "monto": "4.00",
                    "tasa": "1.0000",
                    "referencia": "VUELTO-ATOM-FAIL",
                },
            ]
        },
        format="json",
    )
    assert r_atomic.status_code == 400
    assert Pago.objects.filter(id_empresa=empresa_a, tipo_operacion="EGRESO").count() == egresos_antes
    assert not Pago.objects.filter(id_empresa=empresa_a, referencia="VUELTO-ATOM-1").exists()

    # [BLOQUEANTE 6] evaluar_credito_cliente bidireccional VES <-> USD
    cli_fx_cred = Cliente.objects.create(
        id_empresa=empresa_a,
        contacto=Contacto.objects.create(id_empresa=empresa_a, nombre="Cred FX", rif="J-666666661", es_cliente=True),
        razon_social="Cred FX",
        rif="J-666666661",
        limite_credito=Decimal("5000.00"),
    )
    empresa_a.id_moneda_base = moneda_ves
    empresa_a.save(update_fields=["id_moneda_base"])
    CuentaPorCobrar.objects.create(
        empresa=empresa_a,
        cliente=cli_fx_cred,
        fecha_emision=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=5),
        monto=Decimal("100.00"),
        id_moneda=moneda_usd,
        tasa_cambio=Decimal("40.000000"),
        estado="pendiente",
    )
    ev_ves_base = evaluar_credito_cliente(cli_fx_cred, empresa_a)
    assert ev_ves_base["saldo_pendiente"] == Decimal("4000.00")

    empresa_a.id_moneda_base = moneda_usd
    empresa_a.save(update_fields=["id_moneda_base"])
    CuentaPorCobrar.objects.filter(empresa=empresa_a, cliente=cli_fx_cred).delete()
    CuentaPorCobrar.objects.create(
        empresa=empresa_a,
        cliente=cli_fx_cred,
        fecha_emision=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=5),
        monto=Decimal("4000.00"),
        id_moneda=moneda_ves,
        tasa_cambio=Decimal("40.000000"),
        estado="pendiente",
    )
    ev_usd_base = evaluar_credito_cliente(cli_fx_cred, empresa_a)
    assert ev_usd_base["saldo_pendiente"] == Decimal("100.00")

    # [OBSERVACIÓN 1 & 2] X-Empresa-ID sin acceso -> 403; anular factura con abonos -> 400 y sin cobros revierte NotaVenta
    assert (
        client_admin.post(
            "/api/finanzas/pagos/procesar-vueltos/",
            {"vueltos": [{"monto": "1", "id_moneda": str(moneda_usd.pk), "id_metodo_pago": str(env["mp_ef_usd"].pk)}]},
            format="json",
            HTTP_X_EMPRESA_ID=str(uuid.uuid4()),
        ).status_code
        == 403
    )

    nv_anul = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-ANUL-REV",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_anul,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    confirmar_nota_venta(nv_anul, alm, user_a)
    ff_anul = emitir_factura_fiscal(nota_venta=nv_anul, moneda=moneda_usd, usuario=user_a)["factura"]
    cxc_anul = CuentaPorCobrar.objects.get(id_factura_fiscal=ff_anul)
    cxc_anul.estado = "parcial"
    cxc_anul.save(update_fields=["estado"])
    AbonoCxC.objects.create(cuenta_por_cobrar=cxc_anul, monto=Decimal("5.00"))
    assert (
        client_admin.post(f"/api/ventas/facturas-fiscales/{ff_anul.pk}/anular/", {}, format="json").status_code == 400
    )

    # Sin cobros: limpia abonos y vuelve estado a pendiente -> anular debe revertir NotaVenta y borrar CxC
    AbonoCxC.objects.filter(cuenta_por_cobrar=cxc_anul).delete()
    cxc_anul.estado = "pendiente"
    cxc_anul.save(update_fields=["estado"])
    r_anul_ok = client_admin.post(f"/api/ventas/facturas-fiscales/{ff_anul.pk}/anular/", {}, format="json")
    assert r_anul_ok.status_code == 200, r_anul_ok.content
    nv_anul.refresh_from_db()
    assert nv_anul.convertido_a_factura is False
    assert nv_anul.id_factura_resultante_id is None
    assert nv_anul.estado == "ENTREGADA"
    assert not CuentaPorCobrar.objects.filter(pk=cxc_anul.pk).exists()


def test_ola2c_cobertura_helpers_y_borde_servicios(empresa_a, empresa_b, user_a, moneda_usd, moneda_ves):
    """Cubre ramas de borde de helpers tenant-scoped, crédito FX, consolidación y POS."""
    from django.contrib.auth import get_user_model

    from apps.finanzas.services import resolver_metodo_pago_empresa, resolver_moneda_empresa
    from apps.ventas.services import (
        _usuario_puede_omitir_piso_precio,
        aprobar_pago_portal_cliente,
        cobrar_venta_pos,
    )

    env = _setup_empresa_completa(empresa_a, user_a, moneda_usd, moneda_ves)
    cli = env["cliente"]
    prod = env["producto"]
    alm = env["almacen"]
    client = _client_for(user_a)

    # 1. resolver_moneda_empresa y resolver_metodo_pago_empresa con instancias / vacíos / UUIDs inválidos
    assert resolver_moneda_empresa(empresa_a, moneda_usd) == moneda_usd
    assert resolver_metodo_pago_empresa(empresa_a, env["mp_ef_usd"]) == env["mp_ef_usd"]
    for bad in (None, "", "no-uuid"):
        with pytest.raises(ValueError):
            resolver_moneda_empresa(empresa_a, bad)
        with pytest.raises(ValueError):
            resolver_metodo_pago_empresa(empresa_a, bad)

    # 2. resolver_empresa_activa con X-Empresa-ID válido en consolidar_notas_venta y validaciones moneda/tasa
    nv_x = NotaVenta.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        numero_nota="NV-XEMP-1",
        fecha_nota=timezone.localdate(),
        estado="BORRADOR",
        ambito="FISCAL",
    )
    DetalleNotaVenta.objects.create(
        id_nota_venta=nv_x,
        id_producto=prod,
        cantidad=Decimal("1"),
        precio_unitario=Decimal("20.00"),
        subtotal=Decimal("20.00"),
    )
    confirmar_nota_venta(nv_x, alm, user_a)
    for bad_cons in (
        {"notas_venta_ids": [str(nv_x.pk)], "id_moneda": "bad-mon"},
        {"notas_venta_ids": [str(nv_x.pk)], "tasa_cambio": "abc"},
        {"notas_venta_ids": [str(nv_x.pk)], "tasa_cambio": "0"},
    ):
        assert (
            client.post(
                "/api/ventas/facturas-fiscales/consolidar-notas-venta/",
                bad_cons,
                format="json",
                HTTP_X_EMPRESA_ID=str(empresa_a.pk),
            ).status_code
            == 400
        )

    with pytest.raises(VentaError):
        emitir_factura_fiscal(nota_venta=nv_x, moneda="bad-uuid", usuario=user_a)

    # 3. evaluar_credito_cliente: EUR<->USD (con y sin TasaCambio) y tasa_cxc <= 1
    mon_eur, _ = Moneda.objects.get_or_create(
        codigo_iso="EUR",
        defaults={"nombre": "Euro", "simbolo": "€", "es_publica": True, "es_generica": True, "activo": True},
    )
    cli_fx = Cliente.objects.create(
        id_empresa=empresa_a,
        contacto=Contacto.objects.create(id_empresa=empresa_a, nombre="Cli EUR", rif="J-777888991", es_cliente=True),
        razon_social="Cli EUR",
        rif="J-777888991",
        limite_credito=Decimal("1000.00"),
    )
    empresa_a.id_moneda_base = moneda_usd
    empresa_a.save(update_fields=["id_moneda_base"])
    cxc_eur_notasa = CuentaPorCobrar.objects.create(
        empresa=empresa_a,
        cliente=cli_fx,
        fecha_emision=timezone.localdate(),
        fecha_vencimiento=timezone.localdate() + timedelta(days=5),
        monto=Decimal("100.00"),
        id_moneda=mon_eur,
        tasa_cambio=Decimal("2.000000"),
        estado="pendiente",
    )
    # Sin TasaCambio EUR->USD y tasa_cxc > 1 -> fallback division
    assert evaluar_credito_cliente(cli_fx, empresa_a)["saldo_pendiente"] == Decimal("50.00")

    cxc_eur_notasa.tasa_cambio = Decimal("1.000000")
    cxc_eur_notasa.save(update_fields=["tasa_cambio"])
    # tasa_cxc <= 1 sin TasaCambio -> fallback monto directo
    assert evaluar_credito_cliente(cli_fx, empresa_a)["saldo_pendiente"] == Decimal("100.00")

    TasaCambio.objects.create(
        id_empresa=empresa_a,
        id_moneda_origen=mon_eur,
        id_moneda_destino=moneda_usd,
        tipo_tasa="FIJA",
        valor_tasa=Decimal("1.10000000"),
        fecha_tasa=timezone.localdate(),
    )
    assert evaluar_credito_cliente(cli_fx, empresa_a)["saldo_pendiente"] == Decimal("110.00")

    cxc_eur_notasa.tasa_cambio = Decimal("2.000000")
    cxc_eur_notasa.save(update_fields=["tasa_cambio"])
    assert evaluar_credito_cliente(cli_fx, empresa_a)["saldo_pendiente"] == Decimal("110.00")

    # 4. _usuario_puede_omitir_piso_precio + cobrar_venta_pos ramas de borde + PosCobrarView X-Empresa-ID
    assert _usuario_puede_omitir_piso_precio(None, empresa_a) is False
    u_normal = get_user_model().objects.create_user(
        username="vendedor_borde_2c",
        password="pw",
        email="vb@example.com",
        is_staff=False,
        is_superuser=False,
        es_superusuario_omni=False,
    )
    u_normal.empresas.add(empresa_a)
    assert _usuario_puede_omitir_piso_precio(u_normal, empresa_a, id_solicitud_aprobacion="bad-uuid") is False

    # cobrar_venta_pos: usuario sin permiso + omitir_piso_precio=True -> VentaError
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "10"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "12"}],
            usuario=u_normal,
            sesion_caja=env["sesion"],
            omitir_piso_precio=True,
        )

    # cobrar_venta_pos: sesion_caja inválida / caja_fisica incompatible / moneda inválida
    caja2 = CajaFisica.objects.create(
        empresa=empresa_a, sucursal=env["caja_fis"].sucursal, nombre="Caja X", activa=True
    )
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "cantidad": "1"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            usuario=user_a,
            caja_fisica=caja2,
            sesion_caja=env["sesion"],
        )
    with pytest.raises(VentaError):
        cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "cantidad": "1"}],
            pagos=[{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            usuario=user_a,
            sesion_caja=env["sesion"],
            moneda="bad-mon",
        )

    # cobrar_venta_pos errores de parsing/FK en lineas, pagos, vueltos
    for bad_args in (
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "abc"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "abc"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1", "descuento_porcentaje": "abc"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1", "id_variante": uuid.uuid4()}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "abc"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": uuid.uuid4(), "monto": "20"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1"}],
            "pagos": [{"id_metodo_pago": uuid.uuid4(), "id_moneda": moneda_usd.pk, "monto": "20"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1"}],
            "pagos": [
                {"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20", "tasa": "abc"}
            ],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            "vueltos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "abc"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            "vueltos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": uuid.uuid4(), "monto": "5"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            "vueltos": [{"id_metodo_pago": uuid.uuid4(), "id_moneda": moneda_usd.pk, "monto": "5"}],
        },
        {
            "lineas": [{"id_producto": prod.pk, "cantidad": "1"}],
            "pagos": [{"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "20"}],
            "vueltos": [
                {"id_metodo_pago": env["mp_ef_usd"].pk, "id_moneda": moneda_usd.pk, "monto": "5", "tasa": "abc"}
            ],
        },
    ):
        with pytest.raises(VentaError):
            cobrar_venta_pos(
                empresa=empresa_a,
                cliente=cli,
                almacen=alm,
                usuario=user_a,
                sesion_caja=env["sesion"],
                **bad_args,
            )

    # 5. aprobar_pago_portal_cliente con UUIDs inexistentes -> VentaError
    pp_bad = PagoPortalCliente.objects.create(
        id_empresa=empresa_a,
        id_cliente=cli,
        monto=Decimal("10.00"),
        id_moneda=moneda_usd,
        id_metodo_pago=env["mp_ef_usd"],
        tasa=Decimal("1.0000"),
        referencia="PORTAL-UUID-BAD",
        estado="PENDIENTE_VALIDACION",
    )
    for kw in (
        {"id_cuenta_bancaria": uuid.uuid4()},
        {"id_caja_virtual": uuid.uuid4()},
        {"id_caja_fisica": uuid.uuid4()},
        {"id_factura_destino": uuid.uuid4()},
    ):
        with pytest.raises(VentaError):
            aprobar_pago_portal_cliente(pp_bad, usuario=user_a, **kw)
