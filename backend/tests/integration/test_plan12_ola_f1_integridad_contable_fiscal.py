"""
Plan 12 · Ola F1 — Suite integral de regresión contable, fiscal y operativa (P0 + P1/P2).

Verifica matemáticamente al centavo los hallazgos de la auditoría independiente:
  - [A1-P0-01] Normalización multimoneda a `empresa.id_moneda_base` en ventas, POS, NC/ND y compras/recepción.
  - [A1-P0-02] Cuadre exacto `2.1.08 Mercancía Recibida por Facturar` == 0.00 y `1.1.04` sin capitalizar IVA.
  - [A1-P0-03] Devolución POS sin doble IVA y acreditando `Caja/Banco` en lugar de `1.1.03 CxC`.
  - [A1-P0-04] Venta POS offline liquidando `CuentaPorCobrar` (`pagada`, saldo 0.00) + asiento `PAGO_CXC` + IVA offline.
  - [A1-P0-05] Ajuste negativo de inventario (merma) acreditando `1.1.04 Inventario` y debitando `5.1.02`.
  - [A1-P0-06] Partida doble estricta (`Debe == Haber`) y período abierto obligatorios en API REST contable.
  - [A1-P0-07] Segunda `NotaCreditoFiscal` independiente sobre factura con devolución parcial previa.
  - [A1-P0-08] Serie `CONTROL_FISCAL` / Imprenta Digital en `emitir_factura_fiscal` y `cobrar_venta_pos` + headers Unidigital.
  - [A1-P1-01..08] Plan SaaS en onboarding, seed métodos base, nómina con `contabilidad_auto_aprobar=True`,
                   MRP consumo único + entregas parciales + signo de variación, tránsito `1.1.07` == 0.00,
                   bloqueo de mocks en `DJANGO_ENV=prod`, conciliación bancaria `DEBITO`/`EGRESO` + topes IVSS/RPE,
                   KPI `cxc_pendientes` neto multimoneda y `Migrador1Click` con Kardex/Valoración + moneda base.
"""

from __future__ import annotations

import uuid
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.almacenes.models import Almacen
from apps.almacenes.services_transito import (
    cancelar_transferencia_transito,
    despachar_transferencia_transito,
    recibir_transferencia_transito,
)
from apps.compras.models import DetalleOrdenCompra, OrdenCompra
from apps.compras.services import aprobar_orden_compra, registrar_factura_compra, registrar_recepcion
from apps.contabilidad.models import AsientoContable, DetalleAsiento, MapeoContable, PeriodoContable, PlanCuentas
from apps.contabilidad.services import AsientoError, convertir_a_moneda_base_empresa, cuadrar_desglose_moneda_base
from apps.core.models import Contacto, Empresa
from apps.core.services_onboarding import OnboardingError, inicializar_empresa_operativa, validar_modulos_contra_plan
from apps.costos.models import AnalisisVariacionCosto, CostoEstandarProducto
from apps.crm.models import Cliente
from apps.cuentas_por_cobrar.models import AbonoCxC, CuentaPorCobrar
from apps.despacho.delivery_externo import DeliveryExternoError, obtener_proveedor_delivery
from apps.finanzas.models import (
    Caja,
    CajaFisica,
    CuentaBancariaEmpresa,
    MetodoPago,
    Moneda,
    Pago,
    SesionCajaFisica,
    TasaCambio,
)
from apps.finanzas.services_conciliacion_pagos import aplicar_pago_a_documentos
from apps.fiscal.models import ConfiguracionFiscalEmpresa, NumeroCorrelativo
from apps.inventario.models import (
    CategoriaProducto,
    MovimientoInventario,
    Producto,
    StockActual,
    UnidadMedida,
    ValoracionInventario,
)
from apps.inventario.services import registrar_movimiento
from apps.localizacion_ve.imprenta_digital import UnidigitalImprentaAdapter
from apps.manufactura.models import ListaMateriales, ListaMaterialesDetalle
from apps.manufactura.services import (
    ManufacturaError,
    consumir_materiales_orden,
    crear_orden_produccion,
    registrar_produccion_terminada,
)
from apps.migracion_datos.migrador_1click import ejecutar_migracion_1click
from apps.nomina.calculo_lottt import EntradaNomina, ParametrosLOTTT, calcular_nomina
from apps.nomina.models import PeriodoNomina, ProcesoNomina
from apps.nomina.services import aprobar_proceso_nomina, procesar_proceso_nomina
from apps.notificaciones.whatsapp import WhatsAppBusinessError, enviar_whatsapp_documento
from apps.proveedores.models import Proveedor
from apps.rrhh.models import Empleado
from apps.saas.models import Plan, Suscripcion
from apps.tesoreria.models import MovimientoBancario
from apps.tesoreria.services import conciliar_automatico
from apps.ventas.models import (
    DetalleDevolucionVenta,
    DetalleNotaVenta,
    DevolucionVenta,
    NotaCreditoFiscal,
    NotaCreditoVenta,
    NotaDebitoFiscal,
    NotaVenta,
)
from apps.ventas.services import (
    cobrar_venta_pos,
    confirmar_nota_venta,
    emitir_factura_fiscal,
    emitir_nota_debito_fiscal,
    registrar_devolucion_pos,
)
from apps.ventas.services_flujo import (
    aplicar_nota_credito_fiscal,
    aplicar_nota_credito_venta,
    procesar_devolucion_venta,
)
from tests.factories import EmpresaFactory, UsuariosFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _saldo_cuenta(empresa: Empresa, codigo_cuenta: str) -> Decimal:
    """Retorna saldo neto (sum(debe) - sum(haber)) de asientos activos (no anulados) en moneda base."""
    lineas = DetalleAsiento.objects.filter(
        id_asiento__id_empresa=empresa,
        id_cuenta_contable__codigo_cuenta=codigo_cuenta,
    ).exclude(id_asiento__estado_asiento="ANULADO")
    debe = sum((Decimal(str(d.debe)) for d in lineas), Decimal("0.00"))
    haber = sum((Decimal(str(d.haber)) for d in lineas), Decimal("0.00"))
    return (debe - haber).quantize(Decimal("0.01"))


def _entorno_ve(*, auto_aprobar: bool = True):
    inicial = EmpresaFactory(
        pais_codigo_iso="VE",
        identificador_fiscal=f"J-{uuid.uuid4().int % 89999999 + 10000000}-9",
        contabilidad_activa=True,
        contabilidad_auto_aprobar=auto_aprobar,
    )
    inicializar_empresa_operativa(
        inicial,
        pais_codigo_iso="VE",
        moneda_base_iso="USD",
        moneda_pais_iso="VES",
        activar_contabilidad=True,
        crear_plan_cuentas=True,
        contribuyente_iva=True,
        aplica_igtf=True,
    )
    inicial.refresh_from_db()
    inicial.contabilidad_auto_aprobar = auto_aprobar
    inicial.save(update_fields=["contabilidad_auto_aprobar"])

    usd = Moneda.objects.filter(codigo_iso="USD").first()
    ves = Moneda.objects.filter(codigo_iso="VES").first()
    assert usd is not None and ves is not None

    TasaCambio.objects.update_or_create(
        id_empresa=inicial,
        id_moneda_origen=usd,
        id_moneda_destino=ves,
        tipo_tasa="OFICIAL_BCV",
        fecha_tasa=timezone.localdate(),
        defaults={"valor_tasa": Decimal("50.00000000")},
    )
    TasaCambio.objects.update_or_create(
        id_empresa=None,
        id_moneda_origen=usd,
        id_moneda_destino=ves,
        tipo_tasa="OFICIAL_BCV",
        fecha_tasa=timezone.localdate(),
        defaults={"valor_tasa": Decimal("50.00000000")},
    )
    TasaCambio.objects.update_or_create(
        id_empresa=inicial,
        id_moneda_origen=ves,
        id_moneda_destino=usd,
        tipo_tasa="OFICIAL_BCV",
        fecha_tasa=timezone.localdate(),
        defaults={"valor_tasa": Decimal("0.02000000")},
    )
    TasaCambio.objects.update_or_create(
        id_empresa=None,
        id_moneda_origen=ves,
        id_moneda_destino=usd,
        tipo_tasa="OFICIAL_BCV",
        fecha_tasa=timezone.localdate(),
        defaults={"valor_tasa": Decimal("0.02000000")},
    )

    user = UsuariosFactory(is_staff=True, is_superuser=True)
    user.empresas.add(inicial)
    client = APIClient()
    client.force_authenticate(user=user)
    client.credentials(HTTP_X_EMPRESA_ID=str(inicial.id_empresa))

    almacen = Almacen.objects.filter(id_empresa=inicial, activo=True).first()
    assert almacen is not None
    um, _ = UnidadMedida.objects.get_or_create(
        id_empresa=inicial,
        abreviatura="UND",
        defaults={"nombre": "Unidad", "tipo": "CANTIDAD"},
    )
    cat, _ = CategoriaProducto.objects.get_or_create(
        id_empresa=inicial,
        nombre_categoria="General F1",
    )
    prod = Producto.objects.create(
        id_empresa=inicial,
        nombre_producto="Aceite Sintético F1",
        sku=f"F1-{uuid.uuid4().hex[:6].upper()}",
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=usd,
        precio_venta_sugerido=Decimal("100.00"),
        costo_promedio=Decimal("40.0000"),
    )
    cto_cli = Contacto.objects.create(
        id_empresa=inicial,
        nombre="Cliente Comercial F1",
        rif="J-31234567-8",
        es_cliente=True,
        activo=True,
    )
    cliente = Cliente.objects.create(
        id_empresa=inicial,
        contacto=cto_cli,
        razon_social="Cliente Comercial F1",
        rif="J-31234567-8",
    )
    cto_prov = Contacto.objects.create(
        id_empresa=inicial,
        nombre="Proveedor Mayorista F1",
        rif="J-41234567-1",
        es_proveedor=True,
        activo=True,
    )
    proveedor = Proveedor.objects.create(
        id_empresa=inicial,
        contacto=cto_prov,
        razon_social="Proveedor Mayorista F1",
        rif="J-41234567-1",
    )
    metodo, _ = MetodoPago.objects.get_or_create(
        nombre_metodo="Efectivo F1",
        defaults={"tipo_metodo": "EFECTIVO", "es_publico": True, "activo": True},
    )
    return {
        "empresa": inicial,
        "user": user,
        "client": client,
        "usd": usd,
        "ves": ves,
        "almacen": almacen,
        "producto": prod,
        "um": um,
        "categoria": cat,
        "cliente": cliente,
        "proveedor": proveedor,
        "metodo": metodo,
    }


class TestPlan12OlaF1HallazgosP0:
    def test_p0_01_factura_ves_cobro_nc_nd_y_pos_cuadran_en_moneda_base_usd(self):
        ctx = _entorno_ve()
        emp, user, usd, ves = ctx["empresa"], ctx["user"], ctx["usd"], ctx["ves"]
        cliente, prod, almacen, metodo = ctx["cliente"], ctx["producto"], ctx["almacen"], ctx["metodo"]

        # Helper canónico: ramas borde (cero, moneda None, empresa base VES, tasa directa e inversa, error sin tasa)
        assert convertir_a_moneda_base_empresa(Decimal("0"), ves, emp) == Decimal("0.00")
        assert convertir_a_moneda_base_empresa(Decimal("25"), None, emp) == Decimal("25.00")
        assert convertir_a_moneda_base_empresa(Decimal("5000"), ves, emp) == Decimal("100.00")

        emp_ves = EmpresaFactory(id_moneda_base=ves, id_moneda_pais=ves, contabilidad_activa=True)
        assert convertir_a_moneda_base_empresa(Decimal("10"), usd, emp_ves, tasa_documento=Decimal("50")) == Decimal(
            "500.00"
        )
        eur, _ = Moneda.objects.get_or_create(
            codigo_iso="GBP",
            defaults={"nombre": "Libra", "simbolo": "£", "es_publica": True},
        )
        with pytest.raises(AsientoError, match="tasa de cambio"):
            convertir_a_moneda_base_empresa(Decimal("10"), eur, emp)
        assert convertir_a_moneda_base_empresa(Decimal("10"), eur, emp, tasa_documento=Decimal("1.25")) == Decimal(
            "12.50"
        )
        cad, _ = Moneda.objects.get_or_create(
            codigo_iso="CAD",
            defaults={"nombre": "Dólar Canadiense", "simbolo": "C$", "es_publica": True},
        )
        TasaCambio.objects.update_or_create(
            id_empresa=emp,
            id_moneda_origen=usd,
            id_moneda_destino=cad,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=timezone.localdate(),
            defaults={"valor_tasa": Decimal("2.00000000")},
        )
        assert convertir_a_moneda_base_empresa(Decimal("20"), cad, emp) == Decimal("10.00")
        assert cuadrar_desglose_moneda_base(Decimal("3.87"), Decimal("3.33"), Decimal("0.53")) == (
            Decimal("3.87"),
            Decimal("3.34"),
        )
        assert cuadrar_desglose_moneda_base(Decimal("4.00"), Decimal("3.00"), Decimal("0.50")) == (
            Decimal("3.50"),
            Decimal("3.00"),
        )

        # 1) Factura Fiscal en VES @ 50 Bs/USD: Base 5,000 Bs + IVA 800 Bs = 5,800 Bs -> $100 + $16 = $116 USD
        res_fac = emitir_factura_fiscal(
            moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            usuario=user,
            empresa=emp,
            factura_directa_data={
                "id_empresa": emp,
                "id_cliente": cliente,
                "fecha_emision": timezone.localdate(),
                "base_imponible": Decimal("5000.00"),
                "monto_iva": Decimal("800.00"),
                "monto_igtf": Decimal("0.00"),
                "monto_total": Decimal("5800.00"),
            },
            detalles_directos=[
                {
                    "id_producto": prod,
                    "cantidad": Decimal("1"),
                    "precio_unitario": Decimal("5000.00"),
                    "subtotal": Decimal("5000.00"),
                    "monto_impuesto": Decimal("800.00"),
                    "total_linea": Decimal("5800.00"),
                }
            ],
        )
        cxc = res_fac["cxc"]
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("116.00")
        assert _saldo_cuenta(emp, "4.1.01") == Decimal("-100.00")
        assert _saldo_cuenta(emp, "2.1.02") == Decimal("-16.00")

        # Cobro íntegro en VES @ 50 Bs/USD -> 1.1.03 CxC queda en 0.00 exactos
        pago_ves = Pago.objects.create(
            id_empresa=emp,
            tipo_operacion="INGRESO",
            tipo_documento="CXC",
            id_contacto=cliente.contacto,
            fecha_pago=timezone.now(),
            monto=Decimal("5800.0000"),
            id_moneda=ves,
            tasa=Decimal("50.0000"),
            id_metodo_pago=metodo,
            referencia="COB-VES-5800",
        )
        aplicar_pago_a_documentos(
            pago_ves,
            [
                {
                    "tipo_documento": "CUENTA_POR_COBRAR",
                    "id_documento": str(cxc.pk),
                    "monto_asignado_pago": Decimal("5800.00"),
                }
            ],
            usuario=user,
        )
        cxc.refresh_from_db()
        assert cxc.estado == "pagada"
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("0.00")

        # 2) Nota de Débito Fiscal en VES @ 50 Bs/USD (500 Bs base + 80 Bs IVA = 580 Bs -> $10 + $1.60 = $11.60 USD)
        nd = NotaDebitoFiscal.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            id_factura_origen=res_fac["factura"],
            fecha_emision=timezone.localdate(),
            base_imponible=Decimal("500.00"),
            monto_iva=Decimal("80.00"),
            monto_total=Decimal("580.00"),
            id_moneda=ves,
            tasa_cambio=Decimal("50.000000"),
            motivo="INTERES_MORA",
            estado="BORRADOR",
        )
        res_nd = emitir_nota_debito_fiscal(nd, usuario=user)
        assert res_nd["cxc"].id_moneda_id == ves.pk
        assert Decimal(str(res_nd["cxc"].tasa_cambio)) == Decimal("50.000000")
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("11.60")

        # 3) NotaCreditoVenta gerencial en VES @ 50 Bs/USD (500 Bs -> $10.00 USD)
        ncv = NotaCreditoVenta.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            numero_nota_credito="NCV-VES-001",
            fecha_emision=timezone.localdate(),
            motivo="DESCUENTO",
            monto_total=Decimal("500.00"),
            id_moneda=ves,
            estado="BORRADOR",
        )
        res_ncv = aplicar_nota_credito_venta(ncv, usuario=user)
        assert sum(Decimal(str(d.debe)) for d in res_ncv["asiento"].detalleasiento_set.all()) == Decimal("10.00")

        # 4) Cobro POS en VES @ 50 Bs/USD con COGS en USD ($40.00): asiento único en USD ($116 + $40 = $156)
        registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod,
            cantidad=Decimal("5"),
            almacen_destino=almacen,
            costo_unitario=Decimal("40.0000"),
            usuario=user,
        )
        caja_fis = CajaFisica.objects.filter(empresa=emp).first() or CajaFisica.objects.create(
            empresa=emp, nombre="Caja POS F1", identificador_dispositivo="POS-F1-01"
        )
        sesion = SesionCajaFisica.objects.create(caja_fisica=caja_fis, usuario=user, empresa=emp, estado="ABIERTA")
        res_pos = cobrar_venta_pos(
            empresa=emp,
            cliente=cliente,
            almacen=almacen,
            usuario=user,
            sesion_caja=sesion,
            moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            emitir_factura=True,
            lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "5000.00"}],
            pagos=[
                {
                    "id_metodo_pago": metodo.pk,
                    "id_moneda": ves.pk,
                    "monto": "5800.00",
                    "tasa": "1",
                }
            ],
        )
        asiento_pos = res_pos["asiento"]
        assert asiento_pos is not None
        dets_pos = list(DetalleAsiento.objects.filter(id_asiento=asiento_pos))
        assert sum(Decimal(str(d.debe)) for d in dets_pos) == Decimal("156.00")
        assert sum(Decimal(str(d.haber)) for d in dets_pos) == Decimal("156.00")

    def test_p0_01_y_p0_02_recepcion_y_factura_compra_ves_cuadran_2108_sin_capitalizar_iva(self):
        ctx = _entorno_ve()
        emp, user, ves = ctx["empresa"], ctx["user"], ctx["ves"]
        proveedor, almacen, prod = ctx["proveedor"], ctx["almacen"], ctx["producto"]

        # OC en VES @ 50 Bs/USD: 10 und × 500 Bs = 5,000 Bs ($100 USD) + IVA 16% (800 Bs = $16 USD) -> Total 5,800 Bs ($116 USD)
        oc = OrdenCompra.objects.create(
            id_empresa=emp,
            id_proveedor=proveedor,
            numero_orden="OC-F1-VES-01",
            fecha_orden=timezone.localdate(),
            id_moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            alicuota_iva=Decimal("16.00"),
            base_imponible=Decimal("5000.0000"),
            monto_iva=Decimal("800.0000"),
            monto_total=Decimal("5800.0000"),
            estado="BORRADOR",
        )
        DetalleOrdenCompra.objects.create(
            id_orden_compra=oc,
            id_producto=prod,
            cantidad=Decimal("10"),
            precio_unitario=Decimal("500.0000"),
            alicuota_iva=Decimal("16.00"),
            monto_iva=Decimal("800.0000"),
            subtotal=Decimal("5000.0000"),
        )
        aprobar_orden_compra(oc, user)

        prod.costo_promedio = Decimal("0.0000")
        prod.save(update_fields=["costo_promedio"])

        res_rec = registrar_recepcion(
            oc,
            almacen,
            user,
            items=[{"producto": prod, "cantidad": "10", "costo_unitario": "500.0000", "alicuota_iva": "16.00"}],
            id_moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            alicuota_iva=Decimal("16.00"),
        )
        prod.refresh_from_db()
        # Costo unitario normalizado a USD ($10.0000), jamás 500.0000
        assert prod.costo_promedio == Decimal("10.0000")
        val_inv = ValoracionInventario.objects.get(id_movimiento=res_rec["movimientos"][0])
        assert val_inv.valor_total == Decimal("100.0000")

        # 1.1.04 Inventario == ValoracionInventario == $100.00 (sin IVA capitalizado) y 2.1.08 == -$100.00
        assert _saldo_cuenta(emp, "1.1.04") == Decimal("100.00")
        assert _saldo_cuenta(emp, "2.1.08") == Decimal("-100.00")

        # Factura de compra descarga $100.00 de 2.1.08 + $16.00 en 1.1.05 IVA Crédito / $116.00 en 2.1.01 CxP
        registrar_factura_compra(res_rec["recepcion"], "FAC-PROV-VES-01", usuario=user)
        assert _saldo_cuenta(emp, "2.1.08") == Decimal("0.00")
        assert _saldo_cuenta(emp, "1.1.04") == Decimal("100.00")
        assert _saldo_cuenta(emp, "1.1.05") == Decimal("16.00")
        assert _saldo_cuenta(emp, "2.1.01") == Decimal("-116.00")

    def test_p0_03_devolucion_pos_sin_doble_iva_y_acreditando_caja_banco(self):
        ctx = _entorno_ve()
        emp, user, usd = ctx["empresa"], ctx["user"], ctx["usd"]
        cliente, prod, almacen, metodo = ctx["cliente"], ctx["producto"], ctx["almacen"], ctx["metodo"]

        registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod,
            cantidad=Decimal("5"),
            almacen_destino=almacen,
            costo_unitario=Decimal("40.0000"),
            usuario=user,
        )
        caja_fis = CajaFisica.objects.filter(empresa=emp).first() or CajaFisica.objects.create(
            empresa=emp, nombre="Caja POS Dev", identificador_dispositivo="POS-DEV-01"
        )
        sesion = SesionCajaFisica.objects.create(caja_fisica=caja_fis, usuario=user, empresa=emp, estado="ABIERTA")

        # Venta POS de $100 + $16 IVA = $116 USD (sin IGTF: pago en VES o aplica_igtf=False)
        ConfiguracionFiscalEmpresa.objects.filter(id_empresa=emp).update(aplica_igtf=False)
        res_venta = cobrar_venta_pos(
            empresa=emp,
            cliente=cliente,
            almacen=almacen,
            usuario=user,
            sesion_caja=sesion,
            moneda=usd,
            emitir_factura=True,
            lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "100.00"}],
            pagos=[{"id_metodo_pago": metodo.pk, "id_moneda": usd.pk, "monto": "116.00", "tasa": "1"}],
        )
        nota = res_venta["nota_venta"]
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("0.00")
        assert _saldo_cuenta(emp, "1.1.02") == Decimal("116.00")

        det_nv = nota.detalles.first()
        res_dev = registrar_devolucion_pos(
            nota_venta=nota,
            lineas=[{"id_detalle": str(det_nv.id_detalle_nota_venta), "cantidad": "1"}],
            almacen=almacen,
            usuario=user,
            metodo_pago=metodo,
            motivo="DEFECTO",
        )
        asiento_dev = res_dev["asiento"]
        assert asiento_dev is not None
        dets_dev = list(DetalleAsiento.objects.filter(id_asiento=asiento_dev))
        # Exactamente $116.00 ($100 base + $16 IVA), JAMÁS $132.00, y acreditando Caja/Banco (1.1.02), NO 1.1.03 CxC
        assert sum(Decimal(str(d.debe)) for d in dets_dev) == Decimal("116.00")
        assert sum(Decimal(str(d.haber)) for d in dets_dev) == Decimal("116.00")
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("0.00")
        assert _saldo_cuenta(emp, "1.1.02") == Decimal("0.00")
        assert _saldo_cuenta(emp, "4.1.02") == Decimal("100.00")
        assert _saldo_cuenta(emp, "2.1.02") == Decimal("0.00")

    def test_p0_04_venta_pos_offline_con_iva_liquida_cxc_y_contabiliza_caja(self):
        ctx = _entorno_ve()
        emp, user, client, usd = ctx["empresa"], ctx["user"], ctx["client"], ctx["usd"]
        cliente, prod, almacen, metodo = ctx["cliente"], ctx["producto"], ctx["almacen"], ctx["metodo"]

        registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod,
            cantidad=Decimal("10"),
            almacen_destino=almacen,
            costo_unitario=Decimal("40.0000"),
            usuario=user,
        )
        caja_v = Caja.objects.create(empresa=emp, nombre="Caja Offline USD", moneda=usd, saldo_actual=Decimal("0.00"))
        sobre = {
            "client_uuid": "offline-f1-iva-001",
            "id_cliente": str(cliente.pk),
            "id_almacen": str(almacen.pk),
            "detalles": [
                {
                    "id_producto": str(prod.pk),
                    "cantidad": "1",
                    "precio_unitario": "100.00",
                    "alicuota_iva": "16",
                }
            ],
            "pagos": [
                {
                    "id_metodo_pago": str(metodo.pk),
                    "id_moneda": str(usd.pk),
                    "monto": "116.00",
                    "tasa": "1",
                    "id_caja_virtual": str(caja_v.pk),
                }
            ],
            "totales_cliente": {
                "subtotal": "100.00",
                "iva": "16.00",
                "total": "116.00",
            },
        }
        resp = client.post(
            "/api/sync/push/ventas/",
            sobre,
            format="json",
            HTTP_IDEMPOTENCY_KEY="offline-f1-iva-001",
        )
        assert resp.status_code == 201, resp.data
        assert resp.data["total"] == "116.0000"
        assert resp.data["cxc_estado"] == "pagada"

        cxc = CuentaPorCobrar.objects.get(pk=resp.data["cxc_id"])
        assert cxc.estado == "pagada"
        assert cxc.saldo_pendiente_actual == Decimal("0.00")

        # Saldo físico en caja exacto (sin duplicar por aplicar_pago_a_documentos) y 1.1.03 CxC == 0.00 en Mayor
        caja_v.refresh_from_db()
        assert caja_v.saldo_actual == Decimal("116.00")
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("0.00")
        assert _saldo_cuenta(emp, "1.1.02") == Decimal("116.00")
        assert _saldo_cuenta(emp, "4.1.01") == Decimal("-100.00")
        assert _saldo_cuenta(emp, "2.1.02") == Decimal("-16.00")

        # Venta offline en USD liquidada con pago en VES @ 50 Bs/USD y cliente sin contacto previo
        cli_sin_cto = Cliente.objects.create(
            id_empresa=emp,
            razon_social="Mostrador Offline VES",
            rif="V-29888777-1",
        )
        sobre_ves = {
            "client_uuid": "offline-f1-ves-002",
            "id_cliente": str(cli_sin_cto.pk),
            "id_almacen": str(almacen.pk),
            "id_moneda": str(usd.pk),
            "detalles": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "100.00"}],
            "pagos": [
                {
                    "id_metodo_pago": str(metodo.pk),
                    "id_moneda": str(ctx["ves"].pk),
                    "monto": "5800.00",
                    "tasa": "50.0000",
                }
            ],
            "totales_cliente": {"subtotal": "100.00", "iva": "16.00", "total": "116.00"},
        }
        r_ves = client.post(
            "/api/sync/push/ventas/",
            sobre_ves,
            format="json",
            HTTP_IDEMPOTENCY_KEY="offline-f1-ves-002",
        )
        assert r_ves.status_code == 201, r_ves.data
        assert r_ves.data["cxc_estado"] == "pagada"
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("0.00")

        r_bad_iva = client.post(
            "/api/sync/push/ventas/",
            {**sobre, "client_uuid": "offline-f1-bad-iva", "totales_cliente": {"iva": "-1.00", "total": "99.00"}},
            format="json",
            HTTP_IDEMPOTENCY_KEY="offline-f1-bad-iva",
        )
        assert r_bad_iva.status_code == 422

    def test_p0_05_ajuste_negativo_inventario_acredita_activo_y_positivo_debita_activo(self):
        ctx = _entorno_ve()
        emp, user, almacen, prod = ctx["empresa"], ctx["user"], ctx["almacen"], ctx["producto"]

        registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod,
            cantidad=Decimal("10"),
            almacen_destino=almacen,
            costo_unitario=Decimal("10.0000"),
            usuario=user,
        )
        # Merma negativa (-3 und @ $10 = $30): DR 5.1.02 Ajustes $30 / CR 1.1.04 Inventario $30
        mov_neg = registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="AJUSTE",
            producto=prod,
            cantidad=Decimal("-3"),
            almacen_destino=almacen,
            usuario=user,
        )
        as_neg = AsientoContable.objects.get(
            id_documento_origen=mov_neg.pk, nombre_modelo_origen="MovimientoInventario"
        )
        por_cta_neg = {
            d.id_cuenta_contable.codigo_cuenta: (Decimal(str(d.debe)), Decimal(str(d.haber)))
            for d in DetalleAsiento.objects.filter(id_asiento=as_neg).select_related("id_cuenta_contable")
        }
        assert por_cta_neg["5.1.02"] == (Decimal("30.00"), Decimal("0.00"))
        assert por_cta_neg["1.1.04"] == (Decimal("0.00"), Decimal("30.00"))

        # Sobrante positivo (+2 und @ $10 = $20): DR 1.1.04 Inventario $20 / CR 5.1.02 Ajustes $20
        mov_pos = registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="AJUSTE",
            producto=prod,
            cantidad=Decimal("2"),
            almacen_destino=almacen,
            costo_unitario=Decimal("10.0000"),
            usuario=user,
        )
        as_pos = AsientoContable.objects.get(
            id_documento_origen=mov_pos.pk, nombre_modelo_origen="MovimientoInventario"
        )
        por_cta_pos = {
            d.id_cuenta_contable.codigo_cuenta: (Decimal(str(d.debe)), Decimal(str(d.haber)))
            for d in DetalleAsiento.objects.filter(id_asiento=as_pos).select_related("id_cuenta_contable")
        }
        assert por_cta_pos["1.1.04"] == (Decimal("20.00"), Decimal("0.00"))
        assert por_cta_pos["5.1.02"] == (Decimal("0.00"), Decimal("20.00"))

    def test_p0_06_api_rest_asientos_bloquea_aprobado_directo_descuadre_periodo_cerrado_y_mutacion(self):
        ctx = _entorno_ve()
        emp, client = ctx["empresa"], ctx["client"]
        cta_caja = PlanCuentas.objects.get(id_empresa=emp, codigo_cuenta="1.1.01")
        cta_vta = PlanCuentas.objects.get(id_empresa=emp, codigo_cuenta="4.1.01")
        hoy = timezone.localdate()

        # 1) POST directo con estado_asiento=APROBADO rechazado con 400
        r_directo = client.post(
            "/api/contabilidad/asientos-contables/",
            {
                "id_empresa": str(emp.pk),
                "fecha_asiento": hoy.isoformat(),
                "numero_asiento": "AS-P06-BAD1",
                "descripcion": "Intento aprobado sin líneas",
                "estado_asiento": "APROBADO",
            },
            format="json",
        )
        assert r_directo.status_code == 400

        # 2) Crear BORRADOR válido, intentar PATCH a APROBADO -> 400; intentar aprobar descuadrado -> 400
        r_borr = client.post(
            "/api/contabilidad/asientos-contables/",
            {
                "id_empresa": str(emp.pk),
                "fecha_asiento": hoy.isoformat(),
                "numero_asiento": "AS-P06-OK1",
                "descripcion": "Borrador controlado",
                "estado_asiento": "BORRADOR",
            },
            format="json",
        )
        assert r_borr.status_code == 201, r_borr.data
        asiento_id = r_borr.data["id_asiento"]

        r_patch_ap = client.patch(
            f"/api/contabilidad/asientos-contables/{asiento_id}/",
            {"estado_asiento": "APROBADO"},
            format="json",
        )
        assert r_patch_ap.status_code == 400

        # Línea inválida (debe y haber simultáneos / cero) -> 400
        assert (
            client.post(
                "/api/contabilidad/detalles-asiento/",
                {
                    "id_asiento": asiento_id,
                    "id_cuenta_contable": str(cta_caja.pk),
                    "debe": "-5.00",
                    "haber": "0.00",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client.post(
                "/api/contabilidad/detalles-asiento/",
                {
                    "id_asiento": asiento_id,
                    "id_cuenta_contable": str(cta_caja.pk),
                    "debe": "50.00",
                    "haber": "50.00",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client.post(
                "/api/contabilidad/detalles-asiento/",
                {
                    "id_asiento": asiento_id,
                    "id_cuenta_contable": str(cta_caja.pk),
                    "debe": "0.00",
                    "haber": "0.00",
                },
                format="json",
            ).status_code
            == 400
        )

        d1 = client.post(
            "/api/contabilidad/detalles-asiento/",
            {
                "id_asiento": asiento_id,
                "id_cuenta_contable": str(cta_caja.pk),
                "debe": "100.00",
                "haber": "0.00",
            },
            format="json",
        )
        assert d1.status_code == 201
        d2 = client.post(
            "/api/contabilidad/detalles-asiento/",
            {
                "id_asiento": asiento_id,
                "id_cuenta_contable": str(cta_vta.pk),
                "debe": "0.00",
                "haber": "90.00",
            },
            format="json",
        )
        assert d2.status_code == 201

        assert client.post(f"/api/contabilidad/asientos-contables/{asiento_id}/aprobar/", {}).status_code == 400

        # Cuadrar a 100.00 y aprobar por acción oficial
        det2_id = d2.data["id_detalle_asiento"]
        assert (
            client.patch(
                f"/api/contabilidad/detalles-asiento/{det2_id}/",
                {"haber": "100.00"},
                format="json",
            ).status_code
            == 200
        )
        assert client.post(f"/api/contabilidad/asientos-contables/{asiento_id}/aprobar/", {}).status_code == 200

        # 3) Asiento ya APROBADO: bloquear POST/PATCH/DELETE de líneas
        assert (
            client.post(
                "/api/contabilidad/detalles-asiento/",
                {
                    "id_asiento": asiento_id,
                    "id_cuenta_contable": str(cta_caja.pk),
                    "debe": "10.00",
                    "haber": "0.00",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client.patch(
                f"/api/contabilidad/detalles-asiento/{det2_id}/",
                {"descripcion_detalle": "Intento mutación"},
                format="json",
            ).status_code
            == 400
        )
        assert client.delete(f"/api/contabilidad/detalles-asiento/{det2_id}/").status_code == 400
        assert (
            client.patch(
                f"/api/contabilidad/asientos-contables/{asiento_id}/",
                {"descripcion": "Intento mutación cabecera"},
                format="json",
            ).status_code
            == 400
        )
        assert client.delete(f"/api/contabilidad/asientos-contables/{asiento_id}/").status_code == 400

        # 4) Período contable CERRADO bloquea POST de asiento y mutación/borrado de líneas de un borrador previo
        fecha_cerrada = date(2025, 1, 15)
        PeriodoContable.objects.update_or_create(
            id_empresa=emp,
            anio=2025,
            mes=1,
            defaults={"estado": "ABIERTO"},
        )
        r_borr_p = client.post(
            "/api/contabilidad/asientos-contables/",
            {
                "id_empresa": str(emp.pk),
                "fecha_asiento": fecha_cerrada.isoformat(),
                "numero_asiento": "AS-P06-PRECLOSE",
                "descripcion": "Borrador antes de cierre",
                "estado_asiento": "BORRADOR",
            },
            format="json",
        )
        assert r_borr_p.status_code == 201
        det_p = client.post(
            "/api/contabilidad/detalles-asiento/",
            {
                "id_asiento": r_borr_p.data["id_asiento"],
                "id_cuenta_contable": str(cta_caja.pk),
                "debe": "25.00",
                "haber": "0.00",
            },
            format="json",
        )
        assert det_p.status_code == 201
        PeriodoContable.objects.filter(id_empresa=emp, anio=2025, mes=1).update(estado="CERRADO")
        assert (
            client.post(
                "/api/contabilidad/detalles-asiento/",
                {
                    "id_asiento": r_borr_p.data["id_asiento"],
                    "id_cuenta_contable": str(cta_vta.pk),
                    "debe": "0.00",
                    "haber": "25.00",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client.delete(f"/api/contabilidad/detalles-asiento/{det_p.data['id_detalle_asiento']}/").status_code == 400
        )
        r_cerrado = client.post(
            "/api/contabilidad/asientos-contables/",
            {
                "id_empresa": str(emp.pk),
                "fecha_asiento": fecha_cerrada.isoformat(),
                "numero_asiento": "AS-P06-CLOSED",
                "descripcion": "En periodo cerrado",
                "estado_asiento": "BORRADOR",
            },
            format="json",
        )
        assert r_cerrado.status_code == 400

    def test_p0_07_segunda_nota_credito_fiscal_sobre_factura_con_devolucion_parcial_previa(self):
        ctx = _entorno_ve()
        emp, user, usd = ctx["empresa"], ctx["user"], ctx["usd"]
        cliente, prod, almacen = ctx["cliente"], ctx["producto"], ctx["almacen"]

        registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod,
            cantidad=Decimal("5"),
            almacen_destino=almacen,
            costo_unitario=Decimal("40.0000"),
            usuario=user,
        )
        nv = NotaVenta.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            numero_nota="NV-P07-01",
            fecha_nota=timezone.localdate(),
            estado="BORRADOR",
        )
        DetalleNotaVenta.objects.create(
            id_nota_venta=nv,
            id_producto=prod,
            cantidad=Decimal("2"),
            precio_unitario=Decimal("50.00"),
            subtotal=Decimal("100.00"),
        )
        confirmar_nota_venta(nv, almacen, user)
        nv.refresh_from_db()
        ConfiguracionFiscalEmpresa.objects.filter(id_empresa=emp).update(aplica_igtf=False)
        res_fac = emitir_factura_fiscal(nv, moneda=usd, usuario=user)
        fac = res_fac["factura"]
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("116.00")

        # 1.ª Devolución parcial (1 und = $50 base) + 1.ª NotaCreditoFiscal ($50 base + $8 IVA = $58)
        dev1 = DevolucionVenta.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            id_factura_origen=fac,
            id_nota_venta_origen=nv,
            numero_devolucion="DEV-P07-001",
            fecha_devolucion=timezone.localdate(),
            motivo_devolucion="DEFECTO",
            estado="PENDIENTE",
            monto_total=Decimal("50.00"),
            id_moneda=usd,
        )
        DetalleDevolucionVenta.objects.create(
            id_devolucion=dev1,
            id_producto=prod,
            cantidad_devuelta=Decimal("1"),
            precio_unitario=Decimal("50.00"),
            subtotal=Decimal("50.00"),
            estado_producto="DEFECTUOSO",
            accion_inventario="REINTEGRAR",
        )
        procesar_devolucion_venta(dev1, almacen=almacen, usuario=user)

        nc1 = NotaCreditoFiscal.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            id_factura_origen=fac,
            numero_nota_credito="NCF-P07-001",
            numero_control="00-00900001",
            fecha_emision=timezone.localdate(),
            base_imponible=Decimal("50.00"),
            monto_iva=Decimal("8.00"),
            monto_total=Decimal("58.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("1.0000"),
            motivo="DEVOLUCION",
            observaciones=f"Devolución origen {dev1.numero_devolucion}",
            estado="EMITIDA",
        )
        aplicar_nota_credito_fiscal(nc1, usuario=user)
        assert _saldo_cuenta(emp, "4.1.02") == Decimal("50.00")
        assert _saldo_cuenta(emp, "2.1.02") == Decimal("-8.00")
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("58.00")

        # 2.ª NotaCreditoFiscal independiente ($25 base + $4 IVA = $29, sin nueva DevolucionVenta):
        # DEBE contabilizar su base ($25 en 4.1.02) y su IVA ($4 en 2.1.02), dejando CxC en $29.00!
        nc2 = NotaCreditoFiscal.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            id_factura_origen=fac,
            numero_nota_credito="NCF-P07-002",
            numero_control="00-00900002",
            fecha_emision=timezone.localdate(),
            base_imponible=Decimal("25.00"),
            monto_iva=Decimal("4.00"),
            monto_total=Decimal("29.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("1.0000"),
            motivo="DEVOLUCION",
            estado="EMITIDA",
        )
        aplicar_nota_credito_fiscal(nc2, usuario=user)
        assert _saldo_cuenta(emp, "4.1.02") == Decimal("75.00")
        assert _saldo_cuenta(emp, "2.1.02") == Decimal("-4.00")
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("29.00")

    def test_p0_08_serie_control_fiscal_en_factura_y_pos_mas_credenciales_unidigital(self):
        ctx = _entorno_ve()
        emp, user, usd = ctx["empresa"], ctx["user"], ctx["usd"]
        cliente, prod, almacen, metodo = ctx["cliente"], ctx["producto"], ctx["almacen"], ctx["metodo"]
        ConfiguracionFiscalEmpresa.objects.filter(id_empresa=emp).update(
            aplica_igtf=False,
            imprenta_digital_proveedor="",
            imprenta_digital_serie="00",
        )

        # Factura directa consume CONTROL_FISCAL (00-00000001), jamás NOTA_ENTREGA
        res_f1 = emitir_factura_fiscal(
            moneda=usd,
            usuario=user,
            empresa=emp,
            factura_directa_data={
                "id_empresa": emp,
                "id_cliente": cliente,
                "fecha_emision": timezone.localdate(),
                "base_imponible": Decimal("100.00"),
                "monto_iva": Decimal("16.00"),
                "monto_total": Decimal("116.00"),
            },
            detalles_directos=[
                {
                    "id_producto": prod,
                    "cantidad": Decimal("1"),
                    "precio_unitario": Decimal("100.00"),
                    "subtotal": Decimal("100.00"),
                    "monto_impuesto": Decimal("16.00"),
                    "total_linea": Decimal("116.00"),
                }
            ],
        )
        assert res_f1["factura"].numero_control == "00-00000001"

        # Cobro POS con emitir_factura=True consume el siguiente CONTROL_FISCAL (00-00000002)
        registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod,
            cantidad=Decimal("2"),
            almacen_destino=almacen,
            costo_unitario=Decimal("40.0000"),
            usuario=user,
        )
        caja_fis = CajaFisica.objects.filter(empresa=emp).first() or CajaFisica.objects.create(
            empresa=emp, nombre="Caja POS Ctrl", identificador_dispositivo="POS-CTRL-01"
        )
        sesion = SesionCajaFisica.objects.create(caja_fisica=caja_fis, usuario=user, empresa=emp, estado="ABIERTA")
        res_pos = cobrar_venta_pos(
            empresa=emp,
            cliente=cliente,
            almacen=almacen,
            usuario=user,
            sesion_caja=sesion,
            moneda=usd,
            emitir_factura=True,
            lineas=[{"id_producto": prod.pk, "cantidad": "1", "precio_unitario": "100.00"}],
            pagos=[{"id_metodo_pago": metodo.pk, "id_moneda": usd.pk, "monto": "116.00", "tasa": "1"}],
        )
        assert res_pos["factura"].numero_control == "00-00000002"
        assert not NumeroCorrelativo.objects.filter(id_empresa=emp, tipo="NOTA_ENTREGA").exists()

        # UnidigitalImprentaAdapter envía Authorization Bearer + X-API-Key
        capturado: dict = {}

        def _fake_transport(url, payload, headers, timeout=15):
            capturado["url"] = url
            capturado["headers"] = headers
            return {
                "numero_control": "00-00050001",
                "codigo_validacion": "VAL-UNI-01",
                "url_verificacion": "https://verify.example.com/00-00050001",
            }

        dummy_key = "ci-only-dummy-key-unidigital-auth-01"
        adapter = UnidigitalImprentaAdapter(
            base_url="https://93.184.216.34",
            api_key=dummy_key,
            transport=_fake_transport,
        )
        res_uni = adapter.asignar_control(
            empresa=emp,
            tipo_documento="FACTURA",
            referencia_documento="FAC-0001",
            payload={"monto_total": "116.00"},
        )
        assert res_uni["numero_control"] == "00-00050001"
        assert capturado["headers"]["Authorization"] == f"Bearer {dummy_key}"
        assert capturado["headers"]["X-API-Key"] == dummy_key


class TestPlan12OlaF1HallazgosP1Operativos:
    def test_p1_01_onboarding_plan_restringido_y_seed_metodos_pago(self):
        ctx = _entorno_ve()
        emp = ctx["empresa"]

        plan_free = Plan.objects.create(
            nombre=f"Free 4 Módulos {uuid.uuid4().hex[:4]}",
            nivel="FREE",
            precio_mensual=Decimal("0.00"),
            modulos_permitidos=["ventas", "inventario", "finanzas", "crm"],
            activo=True,
        )
        Suscripcion.objects.create(
            id_empresa=emp,
            id_plan=plan_free,
            estado="ACTIVA",
            fecha_inicio=timezone.localdate(),
            fecha_fin=timezone.localdate() + timedelta(days=30),
        )
        # modulos=[] ("suite completa") bloqueado en plan restringido
        with pytest.raises(OnboardingError, match="suite completa"):
            validar_modulos_contra_plan(emp, [])
        # modulos=None (default de inicialización) acotado a modulos_permitidos
        assert validar_modulos_contra_plan(emp, None) == ["ventas", "inventario", "finanzas", "crm"]
        # módulo fuera del plan bloqueado
        with pytest.raises(OnboardingError, match="no cubre"):
            validar_modulos_contra_plan(emp, ["manufactura"])

        # seed_empresa_inicial siembra métodos de pago base idempotentemente
        rif_seed = f"J-{uuid.uuid4().int % 89999999 + 10000000}-3"
        call_command(
            "seed_empresa_inicial",
            nombre_legal="Distribuidora Seed F1 C.A.",
            rif=rif_seed,
            admin_username=f"admin_f1_{uuid.uuid4().hex[:6]}",
            admin_email="seed_f1@example.com",
            admin_password="ci-only-dummy-key-PasswordF1!2026",
        )
        assert MetodoPago.objects.filter(es_publico=True, activo=True).count() >= 3

    def test_p1_02_nomina_con_contabilidad_auto_aprobar_genera_compuesto_lottt_en_usd(self):
        ctx = _entorno_ve(auto_aprobar=True)
        emp, user = ctx["empresa"], ctx["user"]

        Empleado.objects.create(
            empresa=emp,
            nombre="Ana",
            apellido="Pérez",
            cedula="V-18999888",
            fecha_ingreso=date(2024, 1, 15),
            documento_json={"salario_mensual": "5000.00"},
            activo=True,
        )
        hoy = timezone.localdate()
        periodo = PeriodoNomina.objects.create(
            id_empresa=emp,
            nombre_periodo="Mensual F1",
            tipo_periodo="MENSUAL",
            fecha_inicio=hoy.replace(day=1),
            fecha_fin=hoy,
            fecha_pago=hoy,
        )
        proceso = ProcesoNomina.objects.create(
            id_empresa=emp,
            id_periodo_nomina=periodo,
            numero_proceso="NOM-F1-AUTO-01",
            fecha_proceso=timezone.now(),
            ambito="FISCAL",
            tasa_cambio_aplicada=Decimal("50.00000000"),
            estado="EN_PROCESO",
        )
        proceso, asiento_borr, _ = procesar_proceso_nomina(proceso, usuario=user)
        # El preliminar permanece en BORRADOR aunque contabilidad_auto_aprobar=True
        assert asiento_borr is not None
        assert asiento_borr.estado_asiento == "BORRADOR"

        proceso, asiento_ap, _ = aprobar_proceso_nomina(proceso, usuario=user)
        assert asiento_ap is not None
        assert asiento_ap.estado_asiento == "APROBADO"
        dets = list(DetalleAsiento.objects.filter(id_asiento=asiento_ap).select_related("id_cuenta_contable"))
        # Asiento compuesto LOTTT (> 2 líneas) convertido de 5,000 Bs @ 50 Bs/USD -> $100 USD + aportes patronales
        assert len(dets) >= 3
        total_debe_usd = sum(Decimal(str(d.debe)) for d in dets)
        total_haber_usd = sum(Decimal(str(d.haber)) for d in dets)
        assert total_debe_usd == total_haber_usd
        # 5,000 Bs = $100 USD + aportes patronales 15% ($15 USD) = $115.00 USD (jamás 5,000 USD!)
        assert total_debe_usd == Decimal("115.00")

        # Si existía un preliminar aprobado manualmente antes de aprobar el proceso, se revierte y reemplaza
        periodo2 = PeriodoNomina.objects.create(
            id_empresa=emp,
            nombre_periodo="Quincenal F1",
            tipo_periodo="QUINCENAL",
            fecha_inicio=hoy.replace(day=1),
            fecha_fin=hoy,
            fecha_pago=hoy,
        )
        proceso2 = ProcesoNomina.objects.create(
            id_empresa=emp,
            id_periodo_nomina=periodo2,
            numero_proceso="NOM-F1-AUTO-02",
            fecha_proceso=timezone.now(),
            ambito="FISCAL",
            tasa_cambio_aplicada=Decimal("50.00000000"),
            estado="EN_PROCESO",
        )
        proceso2, ast_pre2, _ = procesar_proceso_nomina(proceso2, usuario=user)
        assert ast_pre2 is not None
        ast_pre2.estado_asiento = "APROBADO"
        ast_pre2.save(update_fields=["estado_asiento"])
        proceso2, ast_ap2, _ = aprobar_proceso_nomina(proceso2, usuario=user)
        assert ast_ap2 is not None and ast_ap2.pk != ast_pre2.pk
        assert AsientoContable.objects.filter(asiento_revertido=ast_pre2).exists()

    def test_p1_03_y_p1_04_mrp_parcial_variacion_signo_y_transito_1107_cero(self):
        ctx = _entorno_ve()
        emp, user, usd, almacen = ctx["empresa"], ctx["user"], ctx["usd"], ctx["almacen"]
        um, cat = ctx["um"], ctx["categoria"]

        mp = Producto.objects.create(
            id_empresa=emp,
            nombre_producto="Materia Prima F1",
            sku=f"MP-{uuid.uuid4().hex[:5]}",
            id_categoria=cat,
            id_unidad_medida_base=um,
            id_moneda_precio=usd,
            costo_promedio=Decimal("10.0000"),
        )
        pt = Producto.objects.create(
            id_empresa=emp,
            nombre_producto="Producto Terminado F1",
            sku=f"PT-{uuid.uuid4().hex[:5]}",
            id_categoria=cat,
            id_unidad_medida_base=um,
            id_moneda_precio=usd,
            costo_promedio=Decimal("0.0000"),
        )
        registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=mp,
            cantidad=Decimal("50"),
            almacen_destino=almacen,
            costo_unitario=Decimal("10.0000"),
            usuario=user,
        )
        # Costo estándar superior ($15/u vs costo real $10/u) -> variación FAVORABLE (-$50 en 10u)
        CostoEstandarProducto.objects.create(
            id_empresa=emp,
            id_producto=pt,
            tipo_costo="MATERIAL_DIRECTO",
            costo_unitario_estandar=Decimal("15.0000"),
            id_moneda=usd,
            fecha_vigencia_desde=timezone.localdate() - timedelta(days=1),
        )
        cta_inv = PlanCuentas.objects.get(id_empresa=emp, codigo_cuenta="1.1.04")
        cta_trf, _ = PlanCuentas.objects.get_or_create(
            id_empresa=emp,
            codigo_cuenta="1.1.07",
            defaults={
                "nombre_cuenta": "Inventario en Tránsito",
                "tipo_cuenta": "ACTIVO",
                "naturaleza": "DEUDORA",
                "es_imputable": True,
                "activo": True,
            },
        )
        cta_wip, _ = PlanCuentas.objects.get_or_create(
            id_empresa=emp,
            codigo_cuenta="1.1.08",
            defaults={
                "nombre_cuenta": "Inventario en Proceso (WIP)",
                "tipo_cuenta": "ACTIVO",
                "naturaleza": "DEUDORA",
                "es_imputable": True,
                "activo": True,
            },
        )
        cta_var, _ = PlanCuentas.objects.get_or_create(
            id_empresa=emp,
            codigo_cuenta="5.1.03",
            defaults={
                "nombre_cuenta": "Variación Costo Producción",
                "tipo_cuenta": "COSTO",
                "naturaleza": "DEUDORA",
                "es_imputable": True,
                "activo": True,
            },
        )
        cta_merma, _ = PlanCuentas.objects.get_or_create(
            id_empresa=emp,
            codigo_cuenta="5.1.02",
            defaults={
                "nombre_cuenta": "Ajustes y Faltantes",
                "tipo_cuenta": "GASTO",
                "naturaleza": "DEUDORA",
                "es_imputable": True,
                "activo": True,
            },
        )
        MapeoContable.objects.update_or_create(
            id_empresa=emp,
            tipo_asiento="CONSUMO_WIP",
            defaults={"cuenta_debe": cta_wip, "cuenta_haber": cta_inv, "activo": True},
        )
        MapeoContable.objects.update_or_create(
            id_empresa=emp,
            tipo_asiento="PRODUCCION_TERMINADA_WIP",
            defaults={"cuenta_debe": cta_inv, "cuenta_haber": cta_wip, "activo": True},
        )
        MapeoContable.objects.update_or_create(
            id_empresa=emp,
            tipo_asiento="VARIACION_COSTO_WIP",
            defaults={"cuenta_debe": cta_var, "cuenta_haber": cta_wip, "activo": True},
        )
        MapeoContable.objects.update_or_create(
            id_empresa=emp,
            tipo_asiento="MERMA_TRANSITO",
            defaults={"cuenta_debe": cta_merma, "cuenta_haber": cta_trf, "activo": True},
        )

        bom = ListaMateriales.objects.create(empresa=emp, producto_final=pt, nombre="BOM PT F1")
        ListaMaterialesDetalle.objects.create(
            id_lista_materiales=bom,
            id_producto=mp,
            cantidad_requerida=Decimal("1.0000"),
            id_unidad_medida=um,
        )

        op = crear_orden_produccion(empresa=emp, producto=pt, cantidad=Decimal("10"), lista_materiales=bom)
        consumir_materiales_orden(op, almacen=almacen, usuario=user)
        # Doble consumo bloqueado salvo consumo_adicional=True
        with pytest.raises(ManufacturaError, match="ya fueron consumidos"):
            consumir_materiales_orden(op, almacen=almacen, usuario=user)

        # Entrega parcial 4 de 10 -> capitaliza $40.00 (40%), NO $100.00
        r_p1 = registrar_produccion_terminada(op, cantidad=Decimal("4"), almacen=almacen, usuario=user)
        assert r_p1["costo"]["costo_total"] == Decimal("40.0000")
        assert _saldo_cuenta(emp, "1.1.08") == Decimal("60.00")

        # Entrega restante 6 de 10 -> capitaliza $60.00 (60%), 1.1.08 WIP queda en $0.00 exactos tras análisis de variación!
        r_p2 = registrar_produccion_terminada(op, cantidad=Decimal("6"), almacen=almacen, usuario=user)
        assert r_p2["costo"]["costo_total"] == Decimal("60.0000")
        var = AnalisisVariacionCosto.objects.get(id_orden_produccion=op, tipo_costo="MATERIAL_DIRECTO")
        assert var.tipo_variacion == "FAVORABLE"
        assert _saldo_cuenta(emp, "1.1.08") == Decimal("0.00")

        # Si una orden tuviera saldo residual en 1.1.08 WIP al ejecutar variación con forzar=True, lo limpia a 0.00
        from apps.contabilidad.services import crear_asiento_compuesto
        from apps.costos.services import generar_analisis_variacion_orden

        crear_asiento_compuesto(
            empresa=emp,
            fecha_asiento=timezone.localdate(),
            documento=op,
            tipo="VARIACION_PRUEBA",
            usuario=user,
            descripcion="Saldo WIP residual simulado",
            lineas=[
                {"cuenta": cta_wip, "debe": Decimal("0.00"), "haber": Decimal("50.00"), "descripcion_detalle": "WIP"},
                {"cuenta": cta_inv, "debe": Decimal("50.00"), "haber": Decimal("0.00"), "descripcion_detalle": "Inv"},
            ],
        )
        assert _saldo_cuenta(emp, "1.1.08") == Decimal("-50.00")
        generar_analisis_variacion_orden(op, usuario=user, forzar=True)
        assert _saldo_cuenta(emp, "1.1.08") == Decimal("0.00")

        # Transferencia en tránsito con merma: 1.1.07 se debita por $100 y se acredita por $80 (recibido) + $20 (merma) -> 0.00
        alm_dest = Almacen.objects.create(
            id_empresa=emp,
            nombre_almacen="Almacén Destino F1",
            codigo_almacen=f"DST-{uuid.uuid4().hex[:4]}",
        )
        trf = despachar_transferencia_transito(
            empresa=emp,
            almacen_origen=almacen,
            almacen_destino=alm_dest,
            usuario=user,
            items=[{"producto": pt, "cantidad": Decimal("10")}],
        )
        assert _saldo_cuenta(emp, "1.1.07") == Decimal("100.00")

        recibir_transferencia_transito(
            transferencia=trf,
            usuario=user,
            cantidades_recibidas={str(pt.pk): Decimal("8")},
        )
        assert _saldo_cuenta(emp, "1.1.07") == Decimal("0.00")

        # Cancelación de transferencia en tránsito también deja 1.1.07 en 0.00
        trf2 = despachar_transferencia_transito(
            empresa=emp,
            almacen_origen=alm_dest,
            almacen_destino=almacen,
            usuario=user,
            items=[{"producto": pt, "cantidad": Decimal("2")}],
        )
        assert _saldo_cuenta(emp, "1.1.07") == Decimal("20.00")
        cancelar_transferencia_transito(trf2, user)
        assert _saldo_cuenta(emp, "1.1.07") == Decimal("0.00")

    def test_p1_05_p1_06_p1_07_p1_08_prod_mocks_tesoreria_egreso_lottt_topes_kpis_y_migrador(self, monkeypatch):
        ctx = _entorno_ve()
        emp, user, client, usd, ves = ctx["empresa"], ctx["user"], ctx["client"], ctx["usd"], ctx["ves"]
        cliente, metodo = ctx["cliente"], ctx["metodo"]

        # [A1-P1-05] En DJANGO_ENV=prod sin credenciales no se simula éxito silencioso
        monkeypatch.delenv("WHATSAPP_CLOUD_TOKEN", raising=False)
        monkeypatch.delenv("WHATSAPP_PHONE_NUMBER_ID", raising=False)
        with override_settings(DJANGO_ENV="prod"):
            with pytest.raises(DeliveryExternoError, match="producción"):
                obtener_proveedor_delivery("UBER_DIRECT", config={})
            with pytest.raises(DeliveryExternoError, match="api_token"):
                obtener_proveedor_delivery("UBER_DIRECT", config={"base_url": "https://93.184.216.34"})
            with pytest.raises(WhatsAppBusinessError, match="producción"):
                enviar_whatsapp_documento(
                    empresa=emp,
                    tipo_documento="FACTURA",
                    documento_id=uuid.uuid4(),
                    telefono="+584121234567",
                    cuerpo="Factura emitida",
                )
            # SIMULADO explícito sigue permitido para pruebas controladas
            assert obtener_proveedor_delivery("SIMULADO").codigo == "SIMULADO"

        # [A1-P1-06a] Conciliación bancaria automática de EGRESO (DEBITO) y de INGRESO (CREDITO)
        cta_banco = CuentaBancariaEmpresa.objects.create(
            id_empresa=emp,
            nombre_banco="Banco Nacional F1",
            numero_cuenta=f"0134{uuid.uuid4().int % 10**16:016d}",
            tipo_cuenta="CORRIENTE",
            id_moneda=usd,
            saldo_actual=Decimal("1000.00"),
        )
        hoy = timezone.localdate()
        pago_in = Pago.objects.create(
            id_empresa=emp,
            tipo_operacion="INGRESO",
            tipo_documento="CXC",
            fecha_pago=timezone.now(),
            monto=Decimal("250.00"),
            id_moneda=usd,
            tasa=Decimal("1"),
            id_metodo_pago=metodo,
            id_cuenta_bancaria=cta_banco,
            referencia="REF-IN-250",
        )
        pago_out = Pago.objects.create(
            id_empresa=emp,
            tipo_operacion="EGRESO",
            tipo_documento="CXP",
            fecha_pago=timezone.now(),
            monto=Decimal("180.00"),
            id_moneda=usd,
            tasa=Decimal("1"),
            id_metodo_pago=metodo,
            id_cuenta_bancaria=cta_banco,
            referencia="REF-OUT-180",
        )
        mov_cr = MovimientoBancario.objects.create(
            id_empresa=emp,
            id_cuenta_bancaria=cta_banco,
            fecha_mov=hoy,
            descripcion="Cobro cliente",
            referencia="REF-IN-250",
            tipo="CREDITO",
            monto=Decimal("250.00"),
            estado="PENDIENTE",
        )
        mov_db = MovimientoBancario.objects.create(
            id_empresa=emp,
            id_cuenta_bancaria=cta_banco,
            fecha_mov=hoy,
            descripcion="Pago proveedor",
            referencia="REF-OUT-180",
            tipo="DEBITO",
            monto=Decimal("180.00"),
            estado="PENDIENTE",
        )
        res_conc = conciliar_automatico(emp, cta_banco)
        assert res_conc["conciliados"] == 2
        mov_cr.refresh_from_db()
        mov_db.refresh_from_db()
        assert mov_cr.id_pago_conciliado_id == pago_in.pk
        assert mov_db.id_pago_conciliado_id == pago_out.pk

        # [A1-P1-06b] Topes legales LOTTT IVSS (5 SM = 650 Bs) y RPE (10 SM = 1,300 Bs) con SM = 130 Bs
        params_tope = ParametrosLOTTT(aplicar_topes_ivss_rpe=True)
        res_lottt = calcular_nomina(EntradaNomina(salario_mensual=Decimal("3000.00"), dias_trabajados=30), params_tope)
        assert res_lottt.sso == Decimal("26.00")  # 4% de 650 Bs
        assert res_lottt.aporte_patronal_sso == Decimal("58.50")  # 9% de 650 Bs
        assert res_lottt.rpe == Decimal("6.50")  # 0.5% de 1,300 Bs
        assert res_lottt.aporte_patronal_rpe == Decimal("26.00")  # 2% de 1,300 Bs
        assert res_lottt.faov == Decimal("30.00")  # 1% sin tope sobre 3,000 Bs

        # [A1-P1-07] Dashboard KPIs: cxc_pendientes descuenta abonos parciales y convierte VES -> USD
        cxc_usd_parcial = CuentaPorCobrar.objects.create(
            empresa=emp,
            cliente=cliente,
            monto=Decimal("100.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("1.000000"),
            fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=15),
            estado="parcial",
        )
        AbonoCxC.objects.create(cuenta_por_cobrar=cxc_usd_parcial, monto=Decimal("60.00"), usuario=user)
        CuentaPorCobrar.objects.create(
            empresa=emp,
            cliente=cliente,
            monto=Decimal("5000.00"),
            id_moneda=ves,
            tasa_cambio=Decimal("50.000000"),
            fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=15),
            estado="pendiente",
        )
        r_kpi = client.get("/api/core/dashboard/kpis/")
        assert r_kpi.status_code == 200, r_kpi.data
        # $40.00 restantes en USD + (5,000 Bs / 50 = $100.00 USD) = $140.00 USD
        assert Decimal(str(r_kpi.data["cxc_pendientes"])) == Decimal("140.00")

        # [A1-P1-08] Migrador1Click: stock crea Kardex + ValoracionInventario y CxC asigna id_moneda = USD
        prod_mig = Producto.objects.create(
            id_empresa=emp,
            nombre_producto="Producto Migrado F1",
            sku="MIG-F1-01",
            id_categoria=ctx["categoria"],
            id_unidad_medida_base=ctx["um"],
            id_moneda_precio=usd,
            costo_promedio=Decimal("12.5000"),
        )
        alm_cod = ctx["almacen"].codigo_almacen
        csv_stock = f"sku,almacen,cantidad_disponible,cantidad_minima,cantidad_maxima\nMIG-F1-01,{alm_cod},20,2,100\n"
        res_mig_st = ejecutar_migracion_1click(
            emp,
            usuario=user,
            fuente="OMNI_CSV",
            entidad="stock",
            contenido_csv=csv_stock.encode("utf-8"),
        )
        assert res_mig_st["creados"] == 1
        mov_mig = MovimientoInventario.objects.get(
            id_empresa=emp, id_producto=prod_mig, nombre_modelo_origen="Migracion1Click"
        )
        assert mov_mig.cantidad == Decimal("20.0000")
        val_mig = ValoracionInventario.objects.get(id_movimiento=mov_mig)
        assert val_mig.valor_total == Decimal("250.0000")

        csv_contactos = "rol,rif,razon_social\nAMBOS,J-55123456-7,Comercial Migrada F1 C.A.\n"
        ejecutar_migracion_1click(
            emp,
            usuario=user,
            fuente="OMNI_CSV",
            entidad="contactos",
            contenido_csv=csv_contactos.encode("utf-8"),
        )
        csv_cxc = (
            "tipo,rif,referencia_externa,monto,fecha_emision,fecha_vencimiento,estado,descripcion\n"
            f"CXC,J-55123456-7,FAC-MIG-01,350.00,{hoy.isoformat()},{hoy.isoformat()},pendiente,Saldo inicial CxC\n"
            f"CXP,J-55123456-7,FACP-MIG-01,210.00,{hoy.isoformat()},{hoy.isoformat()},PENDIENTE,Saldo inicial CxP\n"
        )
        res_mig_cxc = ejecutar_migracion_1click(
            emp,
            usuario=user,
            fuente="OMNI_CSV",
            entidad="cxc_cxp",
            contenido_csv=csv_cxc.encode("utf-8"),
        )
        assert res_mig_cxc["creados"] == 2
        cxc_mig = CuentaPorCobrar.objects.get(empresa=emp, referencia_externa="FAC-MIG-01")
        assert cxc_mig.id_moneda_id == usd.pk

        from apps.cuentas_por_pagar.models import CuentaPorPagar

        CuentaPorCobrar.objects.filter(pk=cxc_mig.pk).update(id_moneda=None)
        CuentaPorPagar.objects.filter(id_empresa=emp, referencia_externa="FACP-MIG-01").update(id_moneda=None)
        res_mig_upd = ejecutar_migracion_1click(
            emp,
            usuario=user,
            fuente="OMNI_CSV",
            entidad="cxc_cxp",
            contenido_csv=csv_cxc.encode("utf-8"),
        )
        assert res_mig_upd["actualizados"] == 2
        cxc_mig.refresh_from_db()
        assert cxc_mig.id_moneda_id == usd.pk

    def test_p0_01_residual_devoluciones_retenciones_abonos_y_gastos_en_ves_cuadran_a_cero(self):
        from apps.compras.services import registrar_devolucion_compra
        from apps.cuentas_por_cobrar.services import registrar_abono
        from apps.cuentas_por_pagar.services import registrar_abono_cxp
        from apps.fiscal.models import ActividadEconomicaMunicipal, ConceptoRetencionISLR
        from apps.fiscal.services_retenciones import (
            emitir_retencion_islr,
            emitir_retencion_iva,
            registrar_comprobante_iva_agrupado,
        )
        from apps.fiscal.services_retenciones_municipales import registrar_retencion_municipal
        from apps.gastos.models import CategoriaGasto, Gasto
        from apps.gastos.services import aprobar_gasto

        ctx = _entorno_ve()
        emp, user, usd, ves = ctx["empresa"], ctx["user"], ctx["usd"], ctx["ves"]
        cliente, proveedor, prod, almacen = ctx["cliente"], ctx["proveedor"], ctx["producto"], ctx["almacen"]
        hoy = timezone.localdate()
        ConfiguracionFiscalEmpresa.objects.filter(id_empresa=emp).update(aplica_igtf=False)

        cta_cxc = PlanCuentas.objects.get(id_empresa=emp, codigo_cuenta="1.1.03")
        cta_cxp = PlanCuentas.objects.get(id_empresa=emp, codigo_cuenta="2.1.01")
        cta_iva_cr = PlanCuentas.objects.get(id_empresa=emp, codigo_cuenta="1.1.05")
        cta_iva_db = PlanCuentas.objects.get(id_empresa=emp, codigo_cuenta="2.1.02")
        cta_caja = PlanCuentas.objects.get(id_empresa=emp, codigo_cuenta="1.1.02")
        cta_gasto, _ = PlanCuentas.objects.get_or_create(
            id_empresa=emp,
            codigo_cuenta="5.2.01",
            defaults={
                "nombre_cuenta": "Gastos Operativos",
                "tipo_cuenta": "GASTO",
                "naturaleza": "DEUDORA",
                "es_imputable": True,
                "activo": True,
            },
        )
        MapeoContable.objects.update_or_create(
            id_empresa=emp,
            tipo_asiento="RETENCION_IVA_VENTA",
            defaults={"cuenta_debe": cta_iva_cr, "cuenta_haber": cta_cxc, "activo": True},
        )
        MapeoContable.objects.update_or_create(
            id_empresa=emp,
            tipo_asiento="RETENCION_IVA_COMPRA",
            defaults={"cuenta_debe": cta_cxp, "cuenta_haber": cta_iva_db, "activo": True},
        )
        MapeoContable.objects.update_or_create(
            id_empresa=emp,
            tipo_asiento="PAGO_CXP",
            defaults={"cuenta_debe": cta_cxp, "cuenta_haber": cta_caja, "activo": True},
        )
        MapeoContable.objects.update_or_create(
            id_empresa=emp,
            tipo_asiento="GASTO",
            defaults={"cuenta_debe": cta_gasto, "cuenta_haber": cta_cxp, "activo": True},
        )
        MapeoContable.objects.update_or_create(
            id_empresa=emp,
            tipo_asiento="GASTO_IVA",
            defaults={"cuenta_debe": cta_iva_cr, "cuenta_haber": cta_cxp, "activo": True},
        )

        # 1) Ciclo Venta en VES @ 50 Bs/USD:
        # Base 10,000 Bs + IVA 1,600 Bs = 11,600 Bs -> DR 1.1.03 CxC = $232.00 USD
        registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod,
            cantidad=Decimal("5"),
            almacen_destino=almacen,
            costo_unitario=Decimal("40.0000"),
            usuario=user,
        )
        nv = NotaVenta.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            numero_nota="NV-RES-VES-01",
            fecha_nota=hoy,
            estado="BORRADOR",
        )
        DetalleNotaVenta.objects.create(
            id_nota_venta=nv,
            id_producto=prod,
            cantidad=Decimal("2"),
            precio_unitario=Decimal("5000.00"),
            subtotal=Decimal("10000.00"),
        )
        confirmar_nota_venta(nv, almacen, user)
        nv.refresh_from_db()
        res_fv = emitir_factura_fiscal(nv, moneda=ves, tasa_cambio=Decimal("50.0000"), usuario=user)
        fv = res_fv["factura"]
        cxc = res_fv["cxc"]
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("232.00")

        # Retención IVA 75% de 1,600 Bs = 1,200 Bs ($24.00 USD)
        emitir_retencion_iva(
            empresa=emp,
            contacto=cliente.contacto,
            fecha_emision=hoy,
            numero_documento=fv.numero_factura,
            numero_control=fv.numero_control,
            base_imponible=Decimal("10000.00"),
            alicuota_iva=Decimal("16.00"),
            monto_iva=Decimal("1600.00"),
            porcentaje_retencion=Decimal("75.00"),
            tipo_operacion="VENTA",
            factura_venta=fv,
            numero_comprobante=f"{hoy:%Y%m}00000101",
            validar_formato_14_digitos=True,
            usuario=user,
        )
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("208.00")

        # Retención Municipal IAE 1% de 10,000 Bs = 100 Bs ($2.00 USD)
        act_muni = ActividadEconomicaMunicipal.objects.create(
            id_empresa=emp,
            municipio="Chacao",
            codigo="IAE-01",
            nombre="Comercio Mayorista",
            alicuota=Decimal("1.000"),
            porcentaje_retencion=Decimal("100.00"),
        )
        registrar_retencion_municipal(
            empresa=emp,
            fecha_emision=hoy,
            actividad_economica=act_muni,
            tipo_operacion="VENTA",
            id_factura_venta=fv,
            contacto=cliente.contacto,
            usuario=user,
        )
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("206.00")

        # Retención ISLR 2% de 10,000 Bs = 200 Bs ($4.00 USD)
        conc_islr = ConceptoRetencionISLR.objects.create(
            codigo=f"055{uuid.uuid4().hex[:3]}",
            nombre="Fletes / Servicios",
            tipo_persona_fiscal="PJDO",
            base_imponible_pct=Decimal("100.00"),
            porcentaje_retencion=Decimal("2.00"),
            aplica_sustraendo=False,
        )
        emitir_retencion_islr(
            empresa=emp,
            contacto=cliente.contacto,
            concepto=conc_islr,
            fecha_emision=hoy,
            numero_factura=fv.numero_factura,
            numero_control=fv.numero_control,
            monto_operacion=Decimal("10000.00"),
            tipo_operacion="VENTA",
            factura_venta=fv,
            usuario=user,
        )
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("202.00")

        # Devolución parcial 1 und = 5,000 Bs base ($100 USD) + NC Fiscal 5,800 Bs ($16 USD IVA)
        dev_v = DevolucionVenta.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            id_factura_origen=fv,
            id_nota_venta_origen=nv,
            numero_devolucion="DEV-RES-VES-01",
            fecha_devolucion=hoy,
            motivo_devolucion="DEFECTO",
            estado="PENDIENTE",
            monto_total=Decimal("5000.00"),
            id_moneda=ves,
        )
        DetalleDevolucionVenta.objects.create(
            id_devolucion=dev_v,
            id_producto=prod,
            cantidad_devuelta=Decimal("1"),
            precio_unitario=Decimal("5000.00"),
            subtotal=Decimal("5000.00"),
            estado_producto="BUENO",
            accion_inventario="REINTEGRAR",
        )
        procesar_devolucion_venta(dev_v, almacen=almacen, usuario=user)
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("102.00")

        nc_v = NotaCreditoFiscal.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            id_factura_origen=fv,
            numero_nota_credito="NCF-RES-VES-01",
            numero_control="00-00950001",
            fecha_emision=hoy,
            base_imponible=Decimal("5000.00"),
            monto_iva=Decimal("800.00"),
            monto_total=Decimal("5800.00"),
            id_moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            motivo="DEVOLUCION",
            observaciones=f"NC por {dev_v.numero_devolucion}",
            estado="EMITIDA",
        )
        aplicar_nota_credito_fiscal(nc_v, usuario=user)
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("86.00")

        # Abono directo final por los 4,300 Bs restantes ($86.00 USD) -> 1.1.03 CxC == 0.00 exactos!
        cxc.refresh_from_db()
        assert cxc.saldo_pendiente_actual == Decimal("4300.00")
        registrar_abono(cxc, Decimal("4300.00"), user, descripcion="Liquidación saldo VES")
        cxc.refresh_from_db()
        assert cxc.estado == "pagada"
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("0.00")

        # 2) Ciclo Compra en VES @ 50 Bs/USD + Retención IVA agrupada + Devolución Compra + Abono CxP -> 2.1.01 CxP == 0.00
        oc = OrdenCompra.objects.create(
            id_empresa=emp,
            id_proveedor=proveedor,
            numero_orden="OC-RES-VES-01",
            fecha_orden=hoy,
            id_moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            monto_total=Decimal("10000.00"),
            estado="BORRADOR",
        )
        DetalleOrdenCompra.objects.create(
            id_orden_compra=oc,
            id_producto=prod,
            cantidad=Decimal("2"),
            precio_unitario=Decimal("5000.00"),
            alicuota_iva=Decimal("16.00"),
            subtotal=Decimal("10000.00"),
        )
        aprobar_orden_compra(oc, usuario=user)
        res_rec = registrar_recepcion(
            oc,
            almacen,
            user,
            [{"producto": prod, "cantidad": Decimal("2"), "costo_unitario": Decimal("5000.00")}],
            tasa_cambio=Decimal("50.0000"),
        )
        rec = res_rec["recepcion"]
        cxp = res_rec["cxp"]
        fc = registrar_factura_compra(
            rec,
            numero_factura="FC-RES-VES-01",
            numero_control="00-00880001",
            usuario=user,
            id_moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            alicuota_iva=Decimal("16.00"),
        )["factura"]
        # CxP en Mayor: -$232.00 USD (11,600 Bs @ 50)
        assert _saldo_cuenta(emp, "2.1.01") == Decimal("-232.00")

        # Retención IVA agrupada 75% de 1,600 Bs = 1,200 Bs -> debita 2.1.01 por $24.00 USD
        registrar_comprobante_iva_agrupado(
            empresa=emp,
            contacto=proveedor.contacto,
            fecha_emision=hoy,
            tipo_operacion="COMPRA",
            lineas=[
                {
                    "factura_compra": fc,
                    "numero_documento": fc.numero_factura,
                    "numero_control": fc.numero_control,
                    "fecha_documento": hoy,
                    "base_imponible": Decimal("10000.00"),
                    "alicuota_iva": Decimal("16.00"),
                    "monto_iva": Decimal("1600.00"),
                    "porcentaje_retencion": Decimal("75.00"),
                }
            ],
            usuario=user,
        )
        assert _saldo_cuenta(emp, "2.1.01") == Decimal("-208.00")

        # Devolución parcial de compra (1 und = 5,000 Bs base + 800 Bs IVA = 5,800 Bs -> debita 2.1.01 por $116.00 USD)
        registrar_devolucion_compra(
            rec,
            almacen,
            user,
            [{"producto": prod, "cantidad": Decimal("1")}],
            factura_compra=fc,
            motivo="Unidad golpeada",
        )
        assert _saldo_cuenta(emp, "2.1.01") == Decimal("-92.00")

        # Abono directo CxP por los 4,600 Bs restantes ($92.00 USD) -> 2.1.01 CxP == 0.00 exactos!
        cxp.refresh_from_db()
        assert cxp.monto_pendiente == Decimal("4600.0000")
        registrar_abono_cxp(cxp, Decimal("4600.00"), user)
        assert _saldo_cuenta(emp, "2.1.01") == Decimal("0.00")

        # 3) Gasto en VES @ 50 Bs/USD (5,800 Bs total, 800 Bs IVA -> $100 base + $16 IVA USD)
        cat_g = CategoriaGasto.objects.create(id_empresa=emp, nombre_categoria="Servicios VES", requiere_factura=True)
        gasto_ves = Gasto.objects.create(
            id_empresa=emp,
            fecha_gasto=hoy,
            descripcion="Servicio eléctrico en VES",
            monto=Decimal("5800.00"),
            monto_iva=Decimal("800.00"),
            id_moneda=ves,
            tasa_cambio=Decimal("50.000000"),
            id_categoria_gasto=cat_g,
            tiene_factura=True,
            numero_factura="FAC-G-VES-01",
            estado_gasto="PENDIENTE_APROBACION",
        )
        res_g = aprobar_gasto(gasto_ves, usuario=user)
        assert sum(Decimal(str(d.debe)) for d in res_g["asiento"].detalleasiento_set.all()) == Decimal("100.00")
        assert sum(Decimal(str(d.debe)) for d in res_g["asiento_iva"].detalleasiento_set.all()) == Decimal("16.00")

    def test_p0_04_y_p1_07_residual_catalogo_iva_api_sync_pull_y_kpis_multimoneda(self):
        from apps.cuentas_por_pagar.models import CuentaPorPagar
        from apps.fiscal.models import ConfiguracionImpuesto, Impuesto
        from apps.ventas.models import FacturaFiscal

        ctx = _entorno_ve()
        emp, user, client, usd, ves = ctx["empresa"], ctx["user"], ctx["client"], ctx["usd"], ctx["ves"]
        cliente, proveedor, prod, almacen, metodo = (
            ctx["cliente"],
            ctx["proveedor"],
            ctx["producto"],
            ctx["almacen"],
            ctx["metodo"],
        )
        hoy = timezone.localdate()

        prod_exento = Producto.objects.create(
            id_empresa=emp,
            nombre_producto="Medicina Exenta F1",
            sku="EXENTO-F1",
            id_categoria=ctx["categoria"],
            id_unidad_medida_base=ctx["um"],
            id_moneda_precio=usd,
            precio_venta_sugerido=Decimal("50.00"),
            documento_json={"exento_iva": True},
        )
        imp_red, _ = Impuesto.objects.get_or_create(
            codigo="IVA8-F1",
            defaults={"nombre": "IVA Reducido 8%", "tipo": "IVA", "alicuota": Decimal("8.00"), "es_publico": True},
        )
        cfg_imp8 = ConfiguracionImpuesto.objects.create(
            empresa=emp,
            impuesto=imp_red,
            aplica_en_venta=True,
            activo=True,
            fecha_inicio=hoy - timedelta(days=30),
        )
        prod_red = Producto.objects.create(
            id_empresa=emp,
            nombre_producto="Alimento Reducido 8%",
            sku="RED8-F1",
            id_categoria=ctx["categoria"],
            id_unidad_medida_base=ctx["um"],
            id_moneda_precio=usd,
            precio_venta_sugerido=Decimal("50.00"),
            id_configuracion_impuesto_venta_default=cfg_imp8,
        )

        # 1) GET /api/inventario/productos/ expone aplica_iva y alicuota_iva reales
        r_prods = client.get("/api/inventario/productos/")
        assert r_prods.status_code == 200
        items_api = r_prods.data["results"] if isinstance(r_prods.data, dict) else r_prods.data
        by_sku_api = {p["sku"]: p for p in items_api}
        assert by_sku_api[prod.sku]["aplica_iva"] is True
        assert by_sku_api[prod.sku]["alicuota_iva"] == "16.00"
        assert by_sku_api["EXENTO-F1"]["aplica_iva"] is False
        assert by_sku_api["EXENTO-F1"]["alicuota_iva"] == "0.00"
        assert by_sku_api["RED8-F1"]["aplica_iva"] is True
        assert by_sku_api["RED8-F1"]["alicuota_iva"] == "8.00"

        # 2) GET /api/sync/pull/?entity=productos expone aplica_iva y alicuota_iva
        r_pull = client.get("/api/sync/pull/", {"entity": "productos"})
        assert r_pull.status_code == 200
        by_sku_pull = {p["sku"]: p for p in r_pull.data["results"]}
        assert by_sku_pull[prod.sku]["aplica_iva"] is True
        assert by_sku_pull[prod.sku]["alicuota_iva"] == "16.00"
        assert by_sku_pull["EXENTO-F1"]["aplica_iva"] is False
        assert by_sku_pull["EXENTO-F1"]["alicuota_iva"] == "0.00"
        assert by_sku_pull["RED8-F1"]["aplica_iva"] is True and by_sku_pull["RED8-F1"]["alicuota_iva"] == "8.00"

        # 3) Push venta offline con iva="0.00" sin alicuota_iva en línea pero pago que cubre subtotal + IVA (116.00)
        registrar_movimiento(
            empresa=emp,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod,
            cantidad=Decimal("5"),
            almacen_destino=almacen,
            costo_unitario=Decimal("40.0000"),
            usuario=user,
        )
        r_push_implicit = client.post(
            "/api/sync/push/ventas/",
            {
                "client_uuid": "offline-f1-implicit-iva-01",
                "id_cliente": str(cliente.pk),
                "id_almacen": str(almacen.pk),
                "detalles": [{"id_producto": str(prod.pk), "cantidad": "1", "precio_unitario": "100.00"}],
                "pagos": [
                    {
                        "id_metodo_pago": str(metodo.pk),
                        "id_moneda": str(usd.pk),
                        "monto": "116.00",
                        "tasa": "1",
                    }
                ],
                "totales_cliente": {"subtotal": "100.00", "iva": "0.00", "total": "116.00"},
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="offline-f1-implicit-iva-01",
        )
        assert r_push_implicit.status_code == 201, r_push_implicit.data
        assert r_push_implicit.data["total"] == "116.0000"
        assert r_push_implicit.data["cxc_estado"] == "pagada"
        assert _saldo_cuenta(emp, "1.1.03") == Decimal("0.00")

        # 4) Dashboard KPIs multimoneda: ventas_mes, ventas_mes_anterior, cxp_pendientes, saldo_cajas y saldo_bancos
        FacturaFiscal.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            numero_control="00-00770001",
            numero_factura="FAC-KPI-USD",
            fecha_emision=hoy,
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("1.0000"),
            estado="EMITIDA",
        )
        FacturaFiscal.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            numero_control="00-00770002",
            numero_factura="FAC-KPI-VES",
            fecha_emision=hoy,
            base_imponible=Decimal("5000.00"),
            monto_iva=Decimal("800.00"),
            monto_total=Decimal("5800.00"),
            id_moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            estado="EMITIDA",
        )
        mes_ant_dia = hoy.replace(day=1) - timedelta(days=5)
        FacturaFiscal.objects.create(
            id_empresa=emp,
            id_cliente=cliente,
            numero_control="00-00770003",
            numero_factura="FAC-KPI-ANT-VES",
            fecha_emision=mes_ant_dia,
            base_imponible=Decimal("2500.00"),
            monto_iva=Decimal("0.00"),
            monto_total=Decimal("2500.00"),
            id_moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            estado="EMITIDA",
        )
        CuentaPorPagar.objects.create(
            id_empresa=emp,
            id_proveedor=proveedor,
            monto_total=Decimal("80.00"),
            monto_pendiente=Decimal("50.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("1.0000"),
            fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=15),
            estado="PARCIAL",
        )
        CuentaPorPagar.objects.create(
            id_empresa=emp,
            id_proveedor=proveedor,
            monto_total=Decimal("5000.00"),
            monto_pendiente=Decimal("2500.00"),
            id_moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            fecha_emision=hoy,
            fecha_vencimiento=hoy + timedelta(days=15),
            estado="PARCIAL",
        )
        Caja.objects.filter(empresa=emp).update(saldo_actual=Decimal("0.00"))
        Caja.objects.create(empresa=emp, nombre="Caja KPI USD", moneda=usd, saldo_actual=Decimal("200.00"))
        Caja.objects.create(empresa=emp, nombre="Caja KPI VES", moneda=ves, saldo_actual=Decimal("5000.00"))
        CuentaBancariaEmpresa.objects.create(
            id_empresa=emp,
            nombre_banco="Banco KPI USD",
            numero_cuenta=f"0102{uuid.uuid4().int % 10**16:016d}",
            tipo_cuenta="CORRIENTE",
            id_moneda=usd,
            saldo_actual=Decimal("300.00"),
        )
        CuentaBancariaEmpresa.objects.create(
            id_empresa=emp,
            nombre_banco="Banco KPI VES",
            numero_cuenta=f"0105{uuid.uuid4().int % 10**16:016d}",
            tipo_cuenta="CORRIENTE",
            id_moneda=ves,
            saldo_actual=Decimal("10000.00"),
        )

        from apps.core.views import _calcular_metricas_empresa

        metricas = _calcular_metricas_empresa(emp)
        assert metricas["ventas_mes"] == Decimal("232.00")  # $116 + 5800/50 ($116)
        assert metricas["ventas_mes_anterior"] == Decimal("50.00")  # 2500/50
        assert metricas["cxp_pendientes"] == Decimal("100.00")  # $50 + 2500/50 ($50)
        assert metricas["efectivo_disponible"] == Decimal("800.00")  # ($200 + 5000/50) + ($300 + 10000/50)

        r_kpi = client.get("/api/core/dashboard/kpis/")
        assert r_kpi.status_code == 200, r_kpi.data
        assert Decimal(str(r_kpi.data["ventas_periodo"])) == Decimal("232.00")
        assert Decimal(str(r_kpi.data["cxp_pendientes"])) == Decimal("100.00")
        assert Decimal(str(r_kpi.data["efectivo_disponible"])) == Decimal("800.00")
