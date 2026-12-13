"""Suite exhaustiva de integración y seguridad Plan 12 — Ola B:
Operación Fiscal Venezolana, Multimoneda, Retenciones Municipales (IAE),
Diferencial Cambiario con ND/NC + IVA Proporcional, IGTF 3 Modos,
Comprobante IVA Agrupado Quincenal + Certificado ARC ISLR,
Tasas BCV EUR + Contingencia Art. 9 + Fecha Valor y Auto-Split de Facturas.
"""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Sum
from django.utils import timezone
from rest_framework.test import APIClient

from apps.almacenes.models import Almacen
from apps.compras.models import FacturaCompra
from apps.contabilidad.models import AsientoContable, DetalleAsiento, DiarioContable, MapeoContable, PlanCuentas
from apps.core.models import Contacto, Sucursal
from apps.core.net_security import SSRFValidationError
from apps.crm.models import Cliente
from apps.cuentas_por_cobrar.models import CuentaPorCobrar
from apps.cuentas_por_pagar.models import CuentaPorPagar
from apps.finanzas.cache import obtener_tasa_oficial_bcv_payload
from apps.finanzas.models import MetodoPago, Moneda, Pago, TasaCambio
from apps.finanzas.services import obtener_tasa_cambio
from apps.finanzas.services_conciliacion_pagos import (
    ConciliacionPagoError,
    aplicar_pago_a_documentos,
    saldo_disponible_pago,
)
from apps.finanzas.services_operacion_ve import (
    desglosar_diferencial_iva_proporcional,
    liquidar_cobro_ves_con_diferencial_fiscal,
    registrar_cobro_con_modo_igtf,
)
from apps.finanzas.services_tasas import (
    SincronizacionBCVError,
    calcular_eur_contingencia_art9,
    extraer_tasas_y_fecha_valor_html_bcv,
    resolver_fecha_valor_bcv,
    sincronizar_tasas_bcv,
)
from apps.fiscal.catalogo_islr_seniat import cargar_catalogo_islr_seniat
from apps.fiscal.catalogo_municipal_ve import cargar_catalogo_actividades_municipales
from apps.fiscal.models import (
    ActividadEconomicaMunicipal,
    ComprobanteRetencionIVA,
    ComprobanteRetencionMunicipal,
    ConceptoRetencionISLR,
    ConfiguracionFiscalEmpresa,
    LineaComprobanteRetencionIVA,
)
from apps.fiscal.pdf_arc_islr import construir_resumen_arc_anual
from apps.fiscal.pdf_factura import generar_pdf_nota_credito_fiscal
from apps.fiscal.services_retenciones import (
    RetencionFiscalError,
    anular_retencion_islr,
    anular_retencion_iva,
    emitir_retencion_islr,
    emitir_retencion_iva,
    generar_txt_retenciones_iva_seniat,
    registrar_comprobante_iva_agrupado,
    registrar_retencion_iva_cliente,
    validar_numero_comprobante_seniat_14,
)
from apps.fiscal.services_retenciones_municipales import (
    anular_retencion_municipal,
    generar_pdf_comprobante_retencion_municipal,
    registrar_retencion_municipal,
)
from apps.inventario.models import CategoriaProducto, Producto, UnidadMedida
from apps.proveedores.models import Proveedor
from apps.ventas.models import (
    DetalleNotaVenta,
    DetallePedido,
    FacturaFiscal,
    NotaCreditoFiscal,
    NotaDebitoFiscal,
    NotaVenta,
    Pedido,
)
from apps.ventas.services import (
    LimiteLineasFacturaError,
    VentaError,
    emitir_factura_fiscal,
    emitir_facturas_desde_pedido_con_split,
)
from tests.factories.core import EmpresaFactory, UsuariosFactory

pytestmark = [pytest.mark.django_db]


# ══════════════════════════════════════════════════════════════════════════════
# Helpers compartidos de configuración contable/multimoneda VE
# ══════════════════════════════════════════════════════════════════════════════


def _asegurar_monedas_ve() -> tuple[Moneda, Moneda, Moneda]:
    usd, _ = Moneda.objects.get_or_create(
        codigo_iso="USD",
        empresa=None,
        defaults={
            "nombre": "Dólar Estadounidense",
            "simbolo": "$",
            "tipo_moneda": "fiat",
            "es_generica": True,
            "es_publica": True,
        },
    )
    ves, _ = Moneda.objects.get_or_create(
        codigo_iso="VES",
        empresa=None,
        defaults={
            "nombre": "Bolívar Soberano",
            "simbolo": "Bs.",
            "tipo_moneda": "fiat",
            "es_generica": True,
            "es_publica": True,
        },
    )
    eur, _ = Moneda.objects.get_or_create(
        codigo_iso="EUR",
        empresa=None,
        defaults={
            "nombre": "Euro",
            "simbolo": "€",
            "tipo_moneda": "fiat",
            "es_generica": True,
            "es_publica": True,
        },
    )
    return usd, ves, eur


def _configurar_plan_y_mapeos_empresa(empresa) -> dict[str, PlanCuentas]:
    cuentas_def = [
        ("1.1.01", "Caja y Bancos", "ACTIVO", "DEUDORA"),
        ("1.1.03", "Cuentas por Cobrar Clientes", "ACTIVO", "DEUDORA"),
        ("1.1.08", "IVA Retenido por Clientes", "ACTIVO", "DEUDORA"),
        ("1.1.09", "IAE Municipal Retenido por Clientes", "ACTIVO", "DEUDORA"),
        ("2.1.01", "Cuentas por Pagar Proveedores", "PASIVO", "ACREEDORA"),
        ("2.1.05", "IVA Débito Fiscal", "PASIVO", "ACREEDORA"),
        ("2.1.06", "Retenciones IVA por Enterar", "PASIVO", "ACREEDORA"),
        ("2.1.07", "Retenciones ISLR por Enterar", "PASIVO", "ACREEDORA"),
        ("2.1.08", "Retenciones Municipales por Enterar", "PASIVO", "ACREEDORA"),
        ("2.1.09", "IGTF Percibido por Enterar", "PASIVO", "ACREEDORA"),
        ("4.1.01", "Ingresos por Ventas", "INGRESO", "ACREEDORA"),
        ("4.2.01", "Ganancia por Diferencial Cambiario", "INGRESO", "ACREEDORA"),
        ("5.2.01", "Pérdida por Diferencial Cambiario", "GASTO", "DEUDORA"),
    ]
    cuentas: dict[str, PlanCuentas] = {}
    for codigo, nombre, tipo, nat in cuentas_def:
        cta, _ = PlanCuentas.objects.get_or_create(
            id_empresa=empresa,
            codigo_cuenta=codigo,
            defaults={
                "nombre_cuenta": nombre,
                "tipo_cuenta": tipo,
                "naturaleza": nat,
                "nivel": 3,
                "es_imputable": True,
                "activo": True,
            },
        )
        cuentas[codigo] = cta

    diarios_def = [
        ("DV", "Diario Ventas", "VENTAS"),
        ("DC", "Diario Compras", "COMPRAS"),
        ("DB", "Diario Bancos", "BANCO"),
        ("DG", "Diario General", "VARIOS"),
    ]
    diarios: dict[str, DiarioContable] = {}
    for cod, nom, tipo in diarios_def:
        d, _ = DiarioContable.objects.get_or_create(
            id_empresa=empresa,
            codigo=cod,
            defaults={"nombre": nom, "tipo": tipo, "activo": True},
        )
        diarios[tipo] = d

    mapeos_def = [
        ("FACTURA_VENTA", "1.1.03", "4.1.01", "VENTAS"),
        ("FACTURA_VENTA_IVA", "1.1.03", "2.1.05", "VENTAS"),
        ("FACTURA_VENTA_IGTF", "1.1.03", "2.1.09", "VENTAS"),
        ("NOTA_DEBITO_FISCAL", "1.1.03", "4.2.01", "VENTAS"),
        ("NOTA_DEBITO_FISCAL_IVA", "1.1.03", "2.1.05", "VENTAS"),
        ("DEVOLUCION_VENTA", "5.2.01", "1.1.03", "VENTAS"),
        ("DEVOLUCION_VENTA_IVA", "2.1.05", "1.1.03", "VENTAS"),
        ("PAGO_CXC", "1.1.01", "1.1.03", "BANCO"),
        ("GANANCIA_CAMBIARIA", "1.1.01", "4.2.01", "VARIOS"),
        ("PERDIDA_CAMBIARIA", "5.2.01", "1.1.03", "VARIOS"),
        ("RETENCION_IVA_COMPRA", "2.1.01", "2.1.06", "COMPRAS"),
        ("RETENCION_IVA_VENTA", "1.1.08", "1.1.03", "VENTAS"),
        ("RETENCION_ISLR", "2.1.01", "2.1.07", "COMPRAS"),
        ("RETENCION_MUNICIPAL_COMPRA", "2.1.01", "2.1.08", "COMPRAS"),
        ("RETENCION_MUNICIPAL_VENTA", "1.1.09", "1.1.03", "VENTAS"),
    ]
    for tipo_asiento, deb, hab, tipo_diario in mapeos_def:
        MapeoContable.objects.update_or_create(
            id_empresa=empresa,
            tipo_asiento=tipo_asiento,
            defaults={
                "cuenta_debe": cuentas[deb],
                "cuenta_haber": cuentas[hab],
                "id_diario": diarios[tipo_diario],
                "activo": True,
            },
        )
    return cuentas


def _crear_entorno_empresa_ve(*, contabilidad_activa: bool = True, moneda_base_iso: str = "USD"):
    usd, ves, eur = _asegurar_monedas_ve()
    moneda_base = usd if moneda_base_iso == "USD" else ves
    empresa = EmpresaFactory(
        pais_codigo_iso="VE",
        identificador_fiscal="J-00002967-9",
        id_moneda_base=moneda_base,
        contabilidad_activa=contabilidad_activa,
        modulos_activos=[
            "fiscal",
            "finanzas",
            "ventas",
            "compras",
            "contabilidad",
            "cuentas_por_cobrar",
            "cobranza",
        ],
    )
    ConfiguracionFiscalEmpresa.objects.update_or_create(
        id_empresa=empresa,
        defaults={
            "contribuyente_iva": True,
            "aplica_igtf": False,
            "tasa_igtf": Decimal("0.0300"),
            "valor_unidad_tributaria": Decimal("9.0000"),
        },
    )
    if contabilidad_activa:
        _configurar_plan_y_mapeos_empresa(empresa)

    TasaCambio.objects.update_or_create(
        id_empresa=None,
        id_moneda_origen=usd,
        id_moneda_destino=ves,
        tipo_tasa="OFICIAL_BCV",
        fecha_tasa=timezone.localdate(),
        defaults={"valor_tasa": Decimal("50.00000000")},
    )
    user = UsuariosFactory(is_staff=True, is_superuser=True)
    user.empresas.add(empresa)
    client = APIClient()
    client.force_authenticate(user=user)
    client.credentials(HTTP_X_EMPRESA_ID=str(empresa.id_empresa))
    return empresa, user, client, usd, ves, eur


def _crear_producto_base(empresa, moneda_usd: Moneda, sku: str = "LUB-20W50", precio: str = "100.00") -> Producto:
    um, _ = UnidadMedida.objects.get_or_create(
        id_empresa=empresa,
        abreviatura="UND",
        defaults={"nombre": "Unidad", "tipo": "CANTIDAD"},
    )
    cat, _ = CategoriaProducto.objects.get_or_create(
        id_empresa=empresa,
        nombre_categoria="Lubricantes",
    )
    return Producto.objects.create(
        id_empresa=empresa,
        nombre_producto=f"Producto {sku}",
        sku=sku,
        id_categoria=cat,
        id_unidad_medida_base=um,
        id_moneda_precio=moneda_usd,
        precio_venta_sugerido=Decimal(precio),
        costo_promedio=Decimal("50.00"),
    )


# ══════════════════════════════════════════════════════════════════════════════
# 1. ENTREGABLE 1: Retenciones Municipales (IAE) Multi-Alcaldía (COMPRA y VENTA)
# ══════════════════════════════════════════════════════════════════════════════


class TestEntregable1RetencionesMunicipalesIAE:
    def test_catalogo_municipal_compra_venta_anulacion_pdf_txt_csv_y_aislamiento(self):
        empresa_a, user_a, client_a, usd, ves, _ = _crear_entorno_empresa_ve()
        empresa_b, user_b, client_b, _, _, _ = _crear_entorno_empresa_ve()

        sucursal_chacao = Sucursal.objects.create(
            id_empresa=empresa_a,
            nombre="Sucursal Chacao",
            codigo_sucursal="SUC-CHA",
        )

        # 1. Carga idempotente del catálogo de actividades vía API y servicio
        r_cat1 = client_a.post(
            "/api/fiscal/actividades-municipales/cargar-catalogo/",
            {"municipio": "Chacao", "id_sucursal": str(sucursal_chacao.pk)},
            format="json",
        )
        assert r_cat1.status_code == 200, r_cat1.content
        assert r_cat1.data["creados"] >= 8
        assert r_cat1.data["existentes"] == 0

        r_cat2 = client_a.post(
            "/api/fiscal/actividades-municipales/cargar-catalogo/",
            {"municipio": "Chacao"},
            format="json",
        )
        assert r_cat2.status_code == 200
        assert r_cat2.data["creados"] == 0
        assert r_cat2.data["existentes"] >= 8

        res_sob = cargar_catalogo_actividades_municipales(empresa_a, municipio="Chacao", sobrescribir=True)
        assert res_sob["actualizados"] >= 8

        # CRUD Actividad + colisión unique_together -> 400 + NUL byte -> 400
        r_new_act = client_a.post(
            "/api/fiscal/actividades-municipales/",
            {
                "municipio": "Valencia",
                "codigo": "2.99",
                "nombre": "Distribución Especial Lubricantes",
                "alicuota": "1.250",
                "porcentaje_retencion": "80.00",
                "minimo_tributable_ut": "5.00",
            },
            format="json",
        )
        assert r_new_act.status_code == 201, r_new_act.content
        act_valencia_id = r_new_act.data["id_actividad"]

        r_dup_act = client_a.post(
            "/api/fiscal/actividades-municipales/",
            {
                "municipio": "Valencia",
                "codigo": "2.99",
                "nombre": "Duplicada",
                "alicuota": "1.000",
            },
            format="json",
        )
        assert r_dup_act.status_code == 400

        r_nul_act = client_a.post(
            "/api/fiscal/actividades-municipales/",
            {"municipio": "Val\x00encia", "codigo": "9.99", "nombre": "Test", "alicuota": "1.000"},
            format="json",
        )
        assert r_nul_act.status_code == 400

        # Empresa B no ve las actividades de Empresa A
        r_list_b = client_b.get("/api/fiscal/actividades-municipales/")
        assert r_list_b.status_code == 200
        assert r_list_b.data["count"] == 0

        # 2. Retención Municipal en COMPRA (80% ordenanza Valencia sobre FacturaCompra en USD)
        contacto_prov = Contacto.objects.create(
            id_empresa=empresa_a,
            nombre="Transporte Carabobo CA",
            tipo_persona="JURIDICA",
            rif="J-31234567-8",
            es_proveedor=True,
        )
        proveedor = Proveedor.objects.create(
            id_empresa=empresa_a,
            contacto=contacto_prov,
            razon_social="Transporte Carabobo CA",
            rif="J-31234567-8",
        )
        fc = FacturaCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=proveedor,
            numero_factura="FC-MUNI-001",
            numero_control="00-88001",
            fecha_emision=date(2026, 12, 5),
            id_moneda=usd,
            tasa_cambio=Decimal("50.000000"),
            base_imponible=Decimal("1000.0000"),
            alicuota_iva=Decimal("16.00"),
            monto_iva=Decimal("160.0000"),
            monto_total=Decimal("1160.0000"),
            estado="CONTABILIZADA",
            ambito="FISCAL",
        )
        cxp = CuentaPorPagar.objects.create(
            id_empresa=empresa_a,
            id_proveedor=proveedor,
            id_factura_compra=fc,
            id_moneda=usd,
            monto_total=Decimal("1160.0000"),
            monto_pendiente=Decimal("1160.0000"),
            fecha_emision=date(2026, 12, 5),
            fecha_vencimiento=date(2026, 12, 30),
            estado="PENDIENTE",
        )

        # Base USD 1000 * tasa 50 = 50,000.00 Bs * 1.25% * 80% = 500.00 Bs (= 10.00 USD)
        r_reg_compra = client_a.post(
            "/api/fiscal/retenciones-municipales/registrar/",
            {
                "actividad_economica": act_valencia_id,
                "tipo_operacion": "COMPRA",
                "fecha_emision": "2026-12-06",
                "contacto": str(contacto_prov.pk),
                "id_factura_compra": str(fc.pk),
                "licencia_actividades_economicas": "LAE-VAL-2026",
            },
            format="json",
        )
        assert r_reg_compra.status_code == 201, r_reg_compra.content
        comp_compra_id = r_reg_compra.data["id_comprobante"]
        assert Decimal(r_reg_compra.data["base_imponible_ves"]) == Decimal("50000.00")
        assert Decimal(r_reg_compra.data["monto_retenido_ves"]) == Decimal("500.00")
        assert Decimal(r_reg_compra.data["monto_retenido_usd"]) == Decimal("10.0000")
        assert r_reg_compra.data["id_asiento_contable"] is not None

        cxp.refresh_from_db()
        assert cxp.monto_pendiente == Decimal("1150.0000")
        asiento_c = AsientoContable.objects.get(pk=r_reg_compra.data["id_asiento_contable"])
        tot_c = DetalleAsiento.objects.filter(id_asiento=asiento_c).aggregate(d=Sum("debe"), h=Sum("haber"))
        assert tot_c["d"] == tot_c["h"] == Decimal("10.00")

        # Anti-duplicado sobre la misma FacturaCompra -> 400
        r_dup_compra = client_a.post(
            "/api/fiscal/retenciones-municipales/registrar/",
            {
                "actividad_economica": act_valencia_id,
                "tipo_operacion": "COMPRA",
                "id_factura_compra": str(fc.pk),
            },
            format="json",
        )
        assert r_dup_compra.status_code == 400

        # 3. Retención Municipal en VENTA (cliente nos retiene IAE Chacao 1.50% * 100%)
        act_chacao = ActividadEconomicaMunicipal.objects.filter(
            id_empresa=empresa_a,
            municipio="Chacao",
            codigo="2.01",
        ).first()
        assert act_chacao is not None

        prod = _crear_producto_base(empresa_a, usd, sku="MUNI-VTA-01", precio="200.00")
        cliente = Cliente.objects.create(
            id_empresa=empresa_a,
            razon_social="Distribuidora Chacao CA",
            rif="J-00002967-9",
        )
        res_fv = emitir_factura_fiscal(
            numero_factura="FAC-MUNI-V01",
            numero_control="00-99001",
            moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            usuario=user_a,
            empresa=empresa_a,
            factura_directa_data={
                "id_empresa": empresa_a,
                "id_cliente": cliente,
                "fecha_emision": date(2026, 12, 6),
            },
            detalles_directos=[
                {
                    "id_producto": prod,
                    "cantidad": Decimal("5"),
                    "precio_unitario": Decimal("200.00"),
                    "subtotal": Decimal("1000.00"),
                }
            ],
        )
        fv: FacturaFiscal = res_fv["factura"]
        cxc_fv: CuentaPorCobrar = res_fv["cxc"]
        saldo_antes = cxc_fv.saldo_pendiente_actual

        # Base 1000 USD * 50 = 50,000 Bs * 1.20% * 100% = 600.00 Bs (= 12.00 USD)
        r_reg_venta = client_a.post(
            "/api/fiscal/retenciones-municipales/registrar/",
            {
                "actividad_economica": str(act_chacao.pk),
                "tipo_operacion": "VENTA",
                "fecha_emision": "2026-12-07",
                "id_factura_venta": str(fv.pk),
                "id_sucursal": str(sucursal_chacao.pk),
            },
            format="json",
        )
        assert r_reg_venta.status_code == 201, r_reg_venta.content
        comp_venta_id = r_reg_venta.data["id_comprobante"]
        assert Decimal(r_reg_venta.data["monto_retenido_ves"]) == Decimal("600.00")
        cxc_fv.refresh_from_db()
        assert cxc_fv.saldo_pendiente_actual == saldo_antes - Decimal("12.00")

        # Anti-duplicado sobre la misma FacturaFiscal -> 400
        assert (
            client_a.post(
                "/api/fiscal/retenciones-municipales/registrar/",
                {
                    "actividad_economica": str(act_chacao.pk),
                    "tipo_operacion": "VENTA",
                    "id_factura_venta": str(fv.pk),
                },
                format="json",
            ).status_code
            == 400
        )

        # 4. PDF y exportación TXT / CSV del período
        r_pdf = client_a.get(f"/api/fiscal/retenciones-municipales/{comp_compra_id}/pdf/")
        assert r_pdf.status_code == 200
        assert r_pdf.content.startswith(b"%PDF")

        r_txt = client_a.get("/api/fiscal/retenciones-municipales/exportar-txt/?periodo=202612&formato=TXT")
        assert r_txt.status_code == 200
        lineas_txt = r_txt.content.decode("utf-8").strip().splitlines()
        assert len(lineas_txt) == 3  # cabecera + 2 comprobantes (COMPRA y VENTA)
        assert "FC-MUNI-001" in r_txt.content.decode("utf-8")
        assert "FAC-MUNI-V01" in r_txt.content.decode("utf-8")

        r_csv = client_a.get(
            "/api/fiscal/retenciones-municipales/exportar-txt/?periodo=202612&formato=CSV&municipio=Valencia"
        )
        assert r_csv.status_code == 200
        lineas_csv = r_csv.content.decode("utf-8").strip().splitlines()
        assert len(lineas_csv) == 2
        assert "Valencia" in lineas_csv[1]

        assert (
            client_a.get("/api/fiscal/retenciones-municipales/exportar-txt/?periodo=202612&formato=XML").status_code
            == 400
        )

        # 5. Aislamiento multi-tenant y anulación limpia
        assert client_b.post(f"/api/fiscal/retenciones-municipales/{comp_compra_id}/anular/").status_code == 404

        r_anular_c = client_a.post(f"/api/fiscal/retenciones-municipales/{comp_compra_id}/anular/")
        assert r_anular_c.status_code == 200
        assert r_anular_c.data["estado"] == "ANULADO"
        cxp.refresh_from_db()
        assert cxp.monto_pendiente == Decimal("1160.0000")

        # Doble anulación -> 400
        assert client_a.post(f"/api/fiscal/retenciones-municipales/{comp_compra_id}/anular/").status_code == 400

        r_anular_v = client_a.post(f"/api/fiscal/retenciones-municipales/{comp_venta_id}/anular/")
        assert r_anular_v.status_code == 200
        cxc_fv.refresh_from_db()
        assert cxc_fv.saldo_pendiente_actual == saldo_antes


# ══════════════════════════════════════════════════════════════════════════════
# 2. ENTREGABLE 2: Diferencial Cambiario Realizado en VES con ND/NC + IVA Proporcional
# ══════════════════════════════════════════════════════════════════════════════


class TestEntregable2DiferencialCambiarioRealizadoVES:
    def test_prorrateo_multialicuota_nd_nc_y_redondeo_centimos(self):
        empresa, user, client, usd, ves, _ = _crear_entorno_empresa_ve()
        contacto_cli = Contacto.objects.create(
            id_empresa=empresa,
            nombre="Comercializadora Orinoco CA",
            tipo_persona="JURIDICA",
            rif="J-00002967-9",
            es_cliente=True,
        )
        cliente = Cliente.objects.create(
            id_empresa=empresa,
            contacto=contacto_cli,
            razon_social="Comercializadora Orinoco CA",
            rif="J-00002967-9",
        )
        metodo_ves = MetodoPago.objects.create(
            nombre_metodo="Transferencia Bancaria Bs",
            tipo_metodo="ELECTRONICO",
            es_publico=True,
        )
        prod_ex = _crear_producto_base(empresa, usd, sku="DIF-EX", precio="50.00")
        prod_8 = _crear_producto_base(empresa, usd, sku="DIF-08", precio="50.00")
        prod_16 = _crear_producto_base(empresa, usd, sku="DIF-16", precio="100.00")

        # Factura multi-alícuota emitida a tasa 40.00 Bs/USD:
        # Línea 1 (Exento 0%): base 50.00, IVA 0.00 -> total 50.00
        # Línea 2 (Reducido 8%): base 50.00, IVA 4.00 -> total 54.00
        # Línea 3 (General 16%): base 100.00, IVA 16.00 -> total 116.00
        # Total factura = 220.00 USD (a tasa 40.00 = 8,800.00 Bs)
        res_f1 = emitir_factura_fiscal(
            numero_factura="FAC-FX-ND01",
            numero_control="00-00001001",
            moneda=usd,
            tasa_cambio=Decimal("40.0000"),
            usuario=user,
            empresa=empresa,
            factura_directa_data={
                "id_empresa": empresa,
                "id_cliente": cliente,
                "fecha_emision": date(2026, 12, 1),
                "base_imponible": Decimal("200.00"),
                "monto_iva": Decimal("20.00"),
                "monto_igtf": Decimal("0.00"),
                "monto_total": Decimal("220.00"),
            },
            detalles_directos=[
                {
                    "id_producto": prod_ex,
                    "cantidad": Decimal("1"),
                    "precio_unitario": Decimal("50.00"),
                    "subtotal": Decimal("50.00"),
                    "monto_impuesto": Decimal("0.00"),
                    "total_linea": Decimal("50.00"),
                },
                {
                    "id_producto": prod_8,
                    "cantidad": Decimal("1"),
                    "precio_unitario": Decimal("50.00"),
                    "subtotal": Decimal("50.00"),
                    "monto_impuesto": Decimal("4.00"),
                    "total_linea": Decimal("54.00"),
                },
                {
                    "id_producto": prod_16,
                    "cantidad": Decimal("1"),
                    "precio_unitario": Decimal("100.00"),
                    "subtotal": Decimal("100.00"),
                    "monto_impuesto": Decimal("16.00"),
                    "total_linea": Decimal("116.00"),
                },
            ],
        )
        fac_nd: FacturaFiscal = res_f1["factura"]
        cxc_f1: CuentaPorCobrar = res_f1["cxc"]

        # Verificar desglose proporcional puro de +2,200.00 Bs (tasa 50 vs 40 sobre 220 USD):
        # Pesos exactos: 50/220 -> 500 Bs (base 500, IVA 0);
        # 54/220 -> 540 Bs (base 500, IVA 40);
        # 116/220 -> 1160 Bs (base 1000, IVA 160).
        desglose = desglosar_diferencial_iva_proporcional(fac_nd, Decimal("2200.00"))
        assert desglose["base_total"] == Decimal("2000.00")
        assert desglose["iva_total"] == Decimal("200.00")
        assert desglose["monto_total"] == Decimal("2200.00")
        assert len(desglose["grupos"]) == 3

        # Caso A: Cobro en VES a tasa 50.00 (11,000.00 Bs) -> emite NotaDebitoFiscal por 2,200.00 Bs
        pago_nd = Pago.objects.create(
            id_empresa=empresa,
            tipo_operacion="INGRESO",
            tipo_documento="CXC",
            fecha_pago=timezone.now(),
            monto=Decimal("11000.0000"),
            id_moneda=ves,
            tasa=Decimal("50.0000"),
            id_metodo_pago=metodo_ves,
            referencia="TRF-ND-11000",
        )
        r_liq_nd = client.post(
            f"/api/finanzas/pagos/{pago_nd.id_pago}/liquidar-diferencial-fiscal/",
            {
                "cuenta_por_cobrar": cxc_f1.pk,
                "tasa_pago": "50.000000",
            },
            format="json",
        )
        assert r_liq_nd.status_code == 200, r_liq_nd.content
        assert Decimal(r_liq_nd.data["diferencial_ves"]) == Decimal("2200.00")
        assert r_liq_nd.data["nota_debito_fiscal"] is not None

        nd = NotaDebitoFiscal.objects.get(pk=r_liq_nd.data["nota_debito_fiscal"]["id_nota_debito_fiscal"])
        assert nd.motivo == "DIFERENCIA_CAMBIARIA"
        assert nd.numero_control != fac_nd.numero_control
        assert nd.base_imponible == Decimal("2000.0000")
        assert nd.monto_iva == Decimal("200.0000")
        assert nd.monto_total == Decimal("2200.0000")

        fac_nd.refresh_from_db()
        cxc_f1.refresh_from_db()
        cxc_nd = CuentaPorCobrar.objects.get(pk=r_liq_nd.data["nota_debito_fiscal"]["cxc_nd_id"])
        assert fac_nd.estado == "PAGADA"
        assert cxc_f1.estado == "pagada"
        assert cxc_f1.saldo_pendiente_actual == Decimal("0.00")
        assert cxc_nd.estado == "pagada"
        assert cxc_nd.saldo_pendiente_actual == Decimal("0.00")
        pago_nd.refresh_from_db()
        assert saldo_disponible_pago(pago_nd) == Decimal("0.00")

        # Caso B: Cobro en VES a tasa menor (35.00 < 40.00) -> emite NotaCreditoFiscal y cierra saldo a 0.00
        res_f2 = emitir_factura_fiscal(
            numero_factura="FAC-FX-NC01",
            numero_control="00-00001002",
            moneda=usd,
            tasa_cambio=Decimal("40.0000"),
            usuario=user,
            empresa=empresa,
            factura_directa_data={
                "id_empresa": empresa,
                "id_cliente": cliente,
                "fecha_emision": date(2026, 12, 2),
                "base_imponible": Decimal("100.00"),
                "monto_iva": Decimal("16.00"),
                "monto_igtf": Decimal("0.00"),
                "monto_total": Decimal("116.00"),
            },
            detalles_directos=[
                {
                    "id_producto": prod_16,
                    "cantidad": Decimal("1"),
                    "precio_unitario": Decimal("100.00"),
                    "subtotal": Decimal("100.00"),
                    "monto_impuesto": Decimal("16.00"),
                    "total_linea": Decimal("116.00"),
                }
            ],
        )
        fac_nc: FacturaFiscal = res_f2["factura"]
        cxc_f2: CuentaPorCobrar = res_f2["cxc"]

        # 116 USD * 35.00 = 4,060.00 Bs (vs 4,640.00 Bs histórico -> diff_ves = -580.00 Bs: base 500 + IVA 80)
        pago_nc = Pago.objects.create(
            id_empresa=empresa,
            tipo_operacion="INGRESO",
            tipo_documento="CXC",
            fecha_pago=timezone.now(),
            monto=Decimal("4060.0000"),
            id_moneda=ves,
            tasa=Decimal("35.0000"),
            id_metodo_pago=metodo_ves,
            referencia="TRF-NC-4060",
        )
        res_conc_nc = aplicar_pago_a_documentos(
            pago_nc,
            [
                {
                    "tipo_documento": "CUENTA_POR_COBRAR",
                    "id_documento": str(cxc_f2.pk),
                    "monto_asignado_pago": Decimal("4060.00"),
                    "tasa_aplicada": Decimal("35.0000"),
                }
            ],
            usuario=user,
            generar_documento_diferencial_fiscal=True,
        )
        assert len(res_conc_nc) == 1
        nc = NotaCreditoFiscal.objects.filter(id_empresa=empresa, id_factura_origen=fac_nc).first()
        assert nc is not None
        assert nc.motivo == "DIFERENCIA_CAMBIARIA"
        assert nc.numero_control != fac_nc.numero_control
        assert nc.base_imponible == Decimal("500.0000")
        assert nc.monto_iva == Decimal("80.0000")
        assert nc.monto_total == Decimal("580.0000")

        # PDF de NC fiscal con detalle sin id_producto (usa det.descripcion)
        pdf_nc = generar_pdf_nota_credito_fiscal(nc)
        assert pdf_nc.startswith(b"%PDF")

        cxc_f2.refresh_from_db()
        fac_nc.refresh_from_db()
        assert cxc_f2.estado == "pagada"
        assert cxc_f2.saldo_pendiente_actual == Decimal("0.00")
        assert fac_nc.estado == "PAGADA"

        # Caso C: Redondeo de céntimos (|diff_ves| <= 0.05 Bs) -> NO emite ND ni NC
        res_f3 = emitir_factura_fiscal(
            numero_factura="FAC-FX-CENT",
            numero_control="00-00001003",
            moneda=usd,
            tasa_cambio=Decimal("40.0000"),
            usuario=user,
            empresa=empresa,
            factura_directa_data={
                "id_empresa": empresa,
                "id_cliente": cliente,
                "fecha_emision": date(2026, 12, 3),
                "base_imponible": Decimal("100.00"),
                "monto_iva": Decimal("0.00"),
                "monto_igtf": Decimal("0.00"),
                "monto_total": Decimal("100.00"),
            },
            detalles_directos=[
                {
                    "id_producto": prod_ex,
                    "cantidad": Decimal("2"),
                    "precio_unitario": Decimal("50.00"),
                    "subtotal": Decimal("100.00"),
                    "monto_impuesto": Decimal("0.00"),
                    "total_linea": Decimal("100.00"),
                }
            ],
        )
        fac_cent: FacturaFiscal = res_f3["factura"]
        cxc_f3: CuentaPorCobrar = res_f3["cxc"]
        pago_cent = Pago.objects.create(
            id_empresa=empresa,
            tipo_operacion="INGRESO",
            tipo_documento="CXC",
            fecha_pago=timezone.now(),
            monto=Decimal("4000.0300"),
            id_moneda=ves,
            tasa=Decimal("40.0003"),
            id_metodo_pago=metodo_ves,
            referencia="TRF-CENT-003",
        )
        res_cent = liquidar_cobro_ves_con_diferencial_fiscal(
            pago=pago_cent,
            cuenta_por_cobrar=cxc_f3,
            tasa_pago=Decimal("40.0003"),
            usuario=user,
        )
        assert res_cent["nota_debito_fiscal"] is None
        assert res_cent["nota_credito_fiscal"] is None
        assert abs(res_cent["diferencial_ves"]) <= Decimal("0.05")
        assert NotaDebitoFiscal.objects.filter(id_factura_origen=fac_cent).count() == 0
        assert NotaCreditoFiscal.objects.filter(id_factura_origen=fac_cent).count() == 0
        cxc_f3.refresh_from_db()
        assert cxc_f3.estado == "pagada"


# ══════════════════════════════════════════════════════════════════════════════
# 3. ENTREGABLE 3: IGTF 3 Modos, fecha_valor_banco y Saldo Neto sin Retención IVA
# ══════════════════════════════════════════════════════════════════════════════


class TestEntregable3IGTFTresModosFechaValorYSaldoSinRetencion:
    def test_igtf_tres_modos_cargo_diferido_fijo_ves_y_saldo_sin_retencion_esperada(self):
        empresa, user, client, usd, ves, _ = _crear_entorno_empresa_ve()
        prod = _crear_producto_base(empresa, usd, sku="IGTF-01", precio="100.00")

        # Contacto Contribuyente Especial (75% retención IVA)
        contacto_esp = Contacto.objects.create(
            id_empresa=empresa,
            nombre="Supermercados Especiales CA",
            tipo_persona="JURIDICA",
            rif="J-00002967-9",
            es_cliente=True,
            es_agente_retencion_iva=True,
            porcentaje_retencion_iva=Decimal("75.00"),
        )
        cliente_esp = Cliente.objects.create(
            id_empresa=empresa,
            contacto=contacto_esp,
            razon_social="Supermercados Especiales CA",
            rif="J-00002967-9",
        )

        metodo_usd = MetodoPago.objects.create(
            nombre_metodo="Zelle / Efectivo USD",
            tipo_metodo="EFECTIVO",
            es_publico=True,
        )
        metodo_ves = MetodoPago.objects.create(
            nombre_metodo="Pago Móvil Bs",
            tipo_metodo="ELECTRONICO",
            es_publico=True,
        )

        # ── Verificar retencion_iva_esperada y saldo_neto_cobrar_sin_retencion ──
        # Factura: Base 100 + IVA 16 = 116 USD -> retención esperada 75% de 16 = 12.00 -> neto calle = 104.00
        res_f_ret = emitir_factura_fiscal(
            numero_factura="FAC-SRET-001",
            numero_control="00-00002001",
            moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            usuario=user,
            empresa=empresa,
            factura_directa_data={
                "id_empresa": empresa,
                "id_cliente": cliente_esp,
                "fecha_emision": date(2026, 12, 4),
                "base_imponible": Decimal("100.00"),
                "monto_iva": Decimal("16.00"),
                "monto_igtf": Decimal("0.00"),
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
        fac_ret: FacturaFiscal = res_f_ret["factura"]
        cxc_ret: CuentaPorCobrar = res_f_ret["cxc"]
        assert cxc_ret.retencion_iva_esperada == Decimal("12.00")
        assert cxc_ret.saldo_neto_cobrar_sin_retencion == Decimal("104.00")

        r_cxc_api = client.get(f"/api/cxc/cuentas-por-cobrar/{cxc_ret.pk}/")
        assert r_cxc_api.status_code == 200, r_cxc_api.content
        assert Decimal(r_cxc_api.data["retencion_iva_esperada"]) == Decimal("12.00")
        assert Decimal(r_cxc_api.data["saldo_neto_cobrar_sin_retencion"]) == Decimal("104.00")

        # Al registrar el comprobante SENIAT real, retencion_iva_esperada pasa a 0.00 (sin doble descuento)
        registrar_retencion_iva_cliente(
            empresa=empresa,
            contacto=contacto_esp,
            factura_venta=fac_ret,
            numero_comprobante="20261200000001",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("100.00"),
            alicuota_iva=Decimal("16.00"),
            porcentaje_retencion=Decimal("75.00"),
            usuario=user,
        )
        cxc_ret.refresh_from_db()
        assert cxc_ret.retencion_iva_esperada == Decimal("0.00")
        assert cxc_ret.saldo_neto_cobrar_sin_retencion == Decimal("104.00")

        # ── Modo 1: MISMO_METODO (100 USD + 3% = 103 USD en el mismo medio) ──
        res_m1 = emitir_factura_fiscal(
            numero_factura="FAC-IGTF-M1",
            numero_control="00-00002002",
            moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            usuario=user,
            empresa=empresa,
            factura_directa_data={
                "id_empresa": empresa,
                "id_cliente": cliente_esp,
                "fecha_emision": date(2026, 12, 5),
                "base_imponible": Decimal("100.00"),
                "monto_iva": Decimal("0.00"),
                "monto_igtf": Decimal("0.00"),
                "monto_total": Decimal("100.00"),
            },
            detalles_directos=[
                {
                    "id_producto": prod,
                    "cantidad": Decimal("1"),
                    "precio_unitario": Decimal("100.00"),
                    "subtotal": Decimal("100.00"),
                    "monto_impuesto": Decimal("0.00"),
                    "total_linea": Decimal("100.00"),
                }
            ],
        )
        cxc_m1: CuentaPorCobrar = res_m1["cxc"]
        r_igtf_m1 = client.post(
            "/api/finanzas/pagos/registrar-con-igtf/",
            {
                "id_contacto": str(contacto_esp.pk),
                "cuenta_por_cobrar": cxc_m1.pk,
                "monto_principal_divisa": "100.00",
                "id_moneda": str(usd.pk),
                "id_metodo_pago": str(metodo_usd.pk),
                "modo_igtf": "MISMO_METODO",
                "alicuota_igtf": "0.0300",
                "tasa_bcv": "50.000000",
                "fecha_pago": "2026-12-05T14:00:00Z",
                "fecha_valor_banco": "2026-12-06",
                "referencia": "ZELLE-001",
                "referencia_secundaria": "CONF-BANK-9981",
            },
            format="json",
        )
        assert r_igtf_m1.status_code == 201, r_igtf_m1.content
        pago_m1 = Pago.objects.get(pk=r_igtf_m1.data["pago_principal"]["id_pago"])
        assert pago_m1.modo_igtf == "MISMO_METODO"
        assert pago_m1.fecha_valor_banco == date(2026, 12, 6)
        assert pago_m1.referencia_secundaria == "CONF-BANK-9981"
        assert pago_m1.monto == Decimal("103.0000")
        cxc_m1.refresh_from_db()
        assert cxc_m1.estado == "pagada"

        # ── Modo 2: METODO_ALTERNO_VES (100 USD en efectivo + 150 Bs por Pago Móvil) ──
        res_m2 = emitir_factura_fiscal(
            numero_factura="FAC-IGTF-M2",
            numero_control="00-00002003",
            moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            usuario=user,
            empresa=empresa,
            factura_directa_data={
                "id_empresa": empresa,
                "id_cliente": cliente_esp,
                "fecha_emision": date(2026, 12, 5),
                "base_imponible": Decimal("100.00"),
                "monto_iva": Decimal("0.00"),
                "monto_igtf": Decimal("0.00"),
                "monto_total": Decimal("100.00"),
            },
            detalles_directos=[
                {
                    "id_producto": prod,
                    "cantidad": Decimal("1"),
                    "precio_unitario": Decimal("100.00"),
                    "subtotal": Decimal("100.00"),
                    "monto_impuesto": Decimal("0.00"),
                    "total_linea": Decimal("100.00"),
                }
            ],
        )
        cxc_m2: CuentaPorCobrar = res_m2["cxc"]
        r_igtf_m2 = client.post(
            "/api/finanzas/pagos/registrar-con-igtf/",
            {
                "id_contacto": str(contacto_esp.pk),
                "cuenta_por_cobrar": cxc_m2.pk,
                "monto_principal_divisa": "100.00",
                "id_moneda": str(usd.pk),
                "id_metodo_pago": str(metodo_usd.pk),
                "modo_igtf": "METODO_ALTERNO_VES",
                "alicuota_igtf": "0.0300",
                "id_metodo_pago_ves": str(metodo_ves.pk),
                "tasa_bcv": "50.000000",
                "referencia": "CASH-USD-02",
                "referencia_ves": "PMOVIL-150BS",
                "fecha_valor_banco": "2026-12-05",
            },
            format="json",
        )
        assert r_igtf_m2.status_code == 201, r_igtf_m2.content
        assert r_igtf_m2.data["pago_igtf_ves"] is not None
        pago_hermano = Pago.objects.get(pk=r_igtf_m2.data["pago_igtf_ves"]["id_pago"])
        assert pago_hermano.id_moneda_id == ves.pk
        assert pago_hermano.monto == Decimal("150.0000")
        assert pago_hermano.modo_igtf == "METODO_ALTERNO_VES"
        cxc_m2.refresh_from_db()
        assert cxc_m2.estado == "pagada"

        # ── Modo 3: CARGO_DIFERIDO_VES (CxC fija en Bs NO re-indexable aunque suba la tasa BCV) ──
        res_m3 = emitir_factura_fiscal(
            numero_factura="FAC-IGTF-M3",
            numero_control="00-00002004",
            moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            usuario=user,
            empresa=empresa,
            factura_directa_data={
                "id_empresa": empresa,
                "id_cliente": cliente_esp,
                "fecha_emision": date(2026, 12, 5),
                "base_imponible": Decimal("100.00"),
                "monto_iva": Decimal("0.00"),
                "monto_igtf": Decimal("0.00"),
                "monto_total": Decimal("100.00"),
            },
            detalles_directos=[
                {
                    "id_producto": prod,
                    "cantidad": Decimal("1"),
                    "precio_unitario": Decimal("100.00"),
                    "subtotal": Decimal("100.00"),
                    "monto_impuesto": Decimal("0.00"),
                    "total_linea": Decimal("100.00"),
                }
            ],
        )
        cxc_m3: CuentaPorCobrar = res_m3["cxc"]
        out_m3 = registrar_cobro_con_modo_igtf(
            empresa=empresa,
            contacto=contacto_esp,
            cuenta_por_cobrar=cxc_m3,
            monto_principal_divisa=Decimal("100.00"),
            moneda_divisa=usd,
            metodo_pago_divisa=metodo_usd,
            modo_igtf="CARGO_DIFERIDO_VES",
            alicuota_igtf=Decimal("0.0300"),
            tasa_bcv=Decimal("50.00"),
            referencia="EFEC-USD-M3",
            usuario=user,
        )
        cxc_m3.refresh_from_db()
        assert cxc_m3.estado == "pagada"
        cxc_igtf: CuentaPorCobrar = out_m3["cxc_cargo_igtf"]
        assert cxc_igtf is not None
        assert cxc_igtf.es_cargo_igtf is True
        assert cxc_igtf.id_moneda_id == ves.pk
        assert cxc_igtf.monto == Decimal("150.00")

        # Sube la tasa BCV a 65.00 Bs/USD -> el cargo diferido IGTF NO se re-indexa a USD!
        pago_diferido_bs = Pago.objects.create(
            id_empresa=empresa,
            id_contacto=contacto_esp,
            tipo_operacion="INGRESO",
            tipo_documento="CXC",
            fecha_pago=timezone.now(),
            monto=Decimal("150.0000"),
            id_moneda=ves,
            tasa=Decimal("65.0000"),
            id_metodo_pago=metodo_ves,
            referencia="PAGO-CARGO-IGTF-150",
        )
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(
                pago=pago_diferido_bs,
                cuenta_por_cobrar=cxc_igtf,
                tasa_pago=Decimal("65.00"),
                usuario=user,
            )

        # Liquidación nominal exacta de 150.00 Bs cierra el cargo diferido a 0.00
        aplicar_pago_a_documentos(
            pago_diferido_bs,
            [
                {
                    "tipo_documento": "CUENTA_POR_COBRAR",
                    "id_documento": str(cxc_igtf.pk),
                    "monto_asignado_pago": Decimal("150.00"),
                }
            ],
            usuario=user,
        )
        cxc_igtf.refresh_from_db()
        assert cxc_igtf.estado == "pagada"
        assert cxc_igtf.saldo_pendiente_actual == Decimal("0.00")


# ══════════════════════════════════════════════════════════════════════════════
# 4. ENTREGABLE 4: Comprobante IVA Quincenal Agrupado Multi-Alícuota + ARC Anual ISLR
# ══════════════════════════════════════════════════════════════════════════════


class TestEntregable4ComprobanteIVAAgrupadoQuincenalYCertificadoARC:
    def test_iva_agrupado_multialicuota_txt_exento_no_duplicado_y_arc_anual_pdf(self):
        empresa, user, client, usd, ves, _ = _crear_entorno_empresa_ve(moneda_base_iso="VES")

        # Validación SENIAT de 14 dígitos y cálculo automático de quincena
        assert validar_numero_comprobante_seniat_14("20261200000099") == "20261200000099"
        with pytest.raises(RetencionFiscalError):
            validar_numero_comprobante_seniat_14("CLI-123")

        contacto_prov = Contacto.objects.create(
            id_empresa=empresa,
            nombre="Refinería Oriente CA",
            tipo_persona="JURIDICA",
            rif="J-00002967-9",
            es_proveedor=True,
            es_agente_retencion_iva=True,
            porcentaje_retencion_iva=Decimal("75.00"),
            tipo_persona_fiscal="PJDO",
        )
        proveedor = Proveedor.objects.create(
            id_empresa=empresa,
            contacto=contacto_prov,
            razon_social="Refinería Oriente CA",
            rif="J-00002967-9",
        )

        # Factura Compra 1: tiene alícuota 16% (base 1000 -> IVA 160), alícuota 8% (base 500 -> IVA 40) y Exento 250 = 1950 Bs
        fc1 = FacturaCompra.objects.create(
            id_empresa=empresa,
            id_proveedor=proveedor,
            numero_factura="FC-AGR-101",
            numero_control="00-70101",
            fecha_emision=date(2026, 12, 18),
            id_moneda=ves,
            tasa_cambio=Decimal("1.000000"),
            base_imponible=Decimal("1500.0000"),
            alicuota_iva=Decimal("16.00"),
            monto_iva=Decimal("200.0000"),
            monto_total=Decimal("1950.0000"),
            estado="CONTABILIZADA",
            ambito="FISCAL",
        )
        cxp1 = CuentaPorPagar.objects.create(
            id_empresa=empresa,
            id_proveedor=proveedor,
            id_factura_compra=fc1,
            id_moneda=ves,
            monto_total=Decimal("1950.0000"),
            monto_pendiente=Decimal("1950.0000"),
            fecha_emision=date(2026, 12, 18),
            fecha_vencimiento=date(2026, 12, 31),
            estado="PENDIENTE",
        )

        # Factura Compra 2: mismo proveedor en la misma 2da quincena, con numero_control vacío -> debe salir 'NA' en TXT
        fc2 = FacturaCompra.objects.create(
            id_empresa=empresa,
            id_proveedor=proveedor,
            numero_factura="FC-AGR-102",
            numero_control="",
            fecha_emision=date(2026, 12, 20),
            id_moneda=ves,
            tasa_cambio=Decimal("1.000000"),
            base_imponible=Decimal("400.0000"),
            alicuota_iva=Decimal("16.00"),
            monto_iva=Decimal("64.0000"),
            monto_total=Decimal("464.0000"),
            estado="CONTABILIZADA",
            ambito="FISCAL",
        )
        cxp2 = CuentaPorPagar.objects.create(
            id_empresa=empresa,
            id_proveedor=proveedor,
            id_factura_compra=fc2,
            id_moneda=ves,
            monto_total=Decimal("464.0000"),
            monto_pendiente=Decimal("464.0000"),
            fecha_emision=date(2026, 12, 20),
            fecha_vencimiento=date(2026, 12, 31),
            estado="PENDIENTE",
        )

        r_agrup = client.post(
            "/api/fiscal/retenciones-iva/emitir-agrupado/",
            {
                "contacto": str(contacto_prov.pk),
                "tipo_operacion": "COMPRA",
                "fecha_emision": "2026-12-20",
                "lineas": [
                    {
                        "factura_compra": str(fc1.pk),
                        "numero_documento": "FC-AGR-101",
                        "numero_control": "00-70101",
                        "fecha_documento": "2026-12-18",
                        "monto_total_documento": "1950.00",
                        "monto_exento": "250.00",
                        "base_imponible": "1000.00",
                        "alicuota_iva": "16.00",
                    },
                    {
                        "factura_compra": str(fc1.pk),
                        "numero_documento": "FC-AGR-101",
                        "numero_control": "00-70101",
                        "fecha_documento": "2026-12-18",
                        "monto_total_documento": "1950.00",
                        "monto_exento": "250.00",
                        "base_imponible": "500.00",
                        "alicuota_iva": "8.00",
                    },
                    {
                        "factura_compra": str(fc2.pk),
                        "numero_documento": "FC-AGR-102",
                        "numero_control": "",
                        "fecha_documento": "2026-12-20",
                        "monto_total_documento": "464.00",
                        "monto_exento": "0.00",
                        "base_imponible": "400.00",
                        "alicuota_iva": "16.00",
                    },
                ],
            },
            format="json",
        )
        assert r_agrup.status_code == 201, r_agrup.content
        comp_iva = ComprobanteRetencionIVA.objects.get(pk=r_agrup.data["id_comprobante"])
        assert comp_iva.quincena == 2  # día 20 -> 2da quincena
        assert LineaComprobanteRetencionIVA.objects.filter(comprobante=comp_iva).count() == 3
        # Retención total: 75% de (160 + 40 + 64 = 264) = 198.00 Bs (150 en FC1 + 48 en FC2)
        assert comp_iva.monto_retenido == Decimal("198.0000")

        cxp1.refresh_from_db()
        cxp2.refresh_from_db()
        assert cxp1.monto_pendiente == Decimal("1800.0000")  # 1950 - 150
        assert cxp2.monto_pendiente == Decimal("416.0000")  # 464 - 48

        # Comprobante legacy (sin LineaComprobanteRetencionIVA) en 1ra quincena
        comp_legacy = emitir_retencion_iva(
            empresa=empresa,
            contacto=contacto_prov,
            fecha_emision=date(2026, 12, 10),
            numero_documento="FC-LEG-001",
            numero_control="",
            base_imponible=Decimal("200.00"),
            monto_exento=Decimal("50.00"),
            alicuota_iva=Decimal("16.00"),
            usuario=user,
        )
        assert comp_legacy.quincena == 1

        # Exportación TXT SENIAT: verificar regla de Exento único por factura y 'NA' en numero_control vacío
        txt_iva = generar_txt_retenciones_iva_seniat(empresa, "202612")
        filas = [line.split("\t") for line in txt_iva.strip().splitlines()]
        assert len(filas) == 4  # 1 legacy + 3 líneas del comprobante agrupado

        filas_fc101 = [f for f in filas if f[6] == "FC-AGR-101"]
        assert len(filas_fc101) == 2
        # Columna 14 (índice 13) es Monto Exento: 250.00 SOLO en la primera fila, 0.00 en la segunda!
        assert filas_fc101[0][13] == "250.00"
        assert filas_fc101[1][13] == "0.00"

        filas_fc102 = [f for f in filas if f[6] == "FC-AGR-102"]
        assert len(filas_fc102) == 1
        assert filas_fc102[0][7] == "NA"  # numero_control vacío -> 'NA'

        filas_leg = [f for f in filas if f[6] == "FC-LEG-001"]
        assert len(filas_leg) == 1
        assert filas_leg[0][7] == "NA"
        assert filas_leg[0][13] == "50.00"

        # Anular comprobante agrupado restituye CxP de ambas facturas
        anular_retencion_iva(comp_iva, usuario=user)
        cxp1.refresh_from_db()
        cxp2.refresh_from_db()
        assert cxp1.monto_pendiente == Decimal("1950.0000")
        assert cxp2.monto_pendiente == Decimal("464.0000")

        # ── Certificado Anual ARC de ISLR (Art. 24 Decreto 1.808) ──
        cargar_catalogo_islr_seniat(empresa)
        concepto = ConceptoRetencionISLR.objects.filter(activo=True).first()
        assert concepto is not None

        emitir_retencion_islr(
            empresa=empresa,
            contacto=contacto_prov,
            concepto=concepto,
            fecha_emision=date(2026, 1, 20),
            numero_factura="F-ISLR-ENE",
            numero_control="00-001",
            monto_operacion=Decimal("10000.00"),
            omitir_exencion=True,
            usuario=user,
        )
        emitir_retencion_islr(
            empresa=empresa,
            contacto=contacto_prov,
            concepto=concepto,
            fecha_emision=date(2026, 7, 15),
            numero_factura="F-ISLR-JUL",
            numero_control="00-002",
            monto_operacion=Decimal("20000.00"),
            omitir_exencion=True,
            usuario=user,
        )
        comp_anulado = emitir_retencion_islr(
            empresa=empresa,
            contacto=contacto_prov,
            concepto=concepto,
            fecha_emision=date(2026, 11, 10),
            numero_factura="F-ISLR-NOV-ANU",
            numero_control="00-003",
            monto_operacion=Decimal("99999.00"),
            omitir_exencion=True,
            usuario=user,
        )
        anular_retencion_islr(comp_anulado, usuario=user)

        resumen_arc = construir_resumen_arc_anual(empresa=empresa, anio=2026, contacto=contacto_prov)
        assert len(resumen_arc["meses"]) == 12
        assert resumen_arc["total_comprobantes"] == 2
        assert resumen_arc["total_base_anual"] == Decimal("30000.00")
        assert resumen_arc["meses"][0]["cantidad_comprobantes"] == 1  # Enero
        assert resumen_arc["meses"][6]["cantidad_comprobantes"] == 1  # Julio
        assert resumen_arc["meses"][10]["cantidad_comprobantes"] == 0  # Noviembre anulado excluido

        r_arc_pdf = client.get("/api/fiscal/retenciones-islr/arc-anual-pdf/?anio=2026&rif_sujeto=J-00002967-9")
        assert r_arc_pdf.status_code == 200
        assert r_arc_pdf.content.startswith(b"%PDF")

        r_arc_by_id = client.get(f"/api/fiscal/retenciones-islr/arc-anual-pdf/?anio=2026&contacto={contacto_prov.pk}")
        assert r_arc_by_id.status_code == 200
        assert r_arc_by_id.content.startswith(b"%PDF")

        assert client.get("/api/fiscal/retenciones-islr/arc-anual-pdf/?anio=abc").status_code == 400
        assert client.get("/api/fiscal/retenciones-islr/arc-anual-pdf/?anio=2026").status_code == 400


# ══════════════════════════════════════════════════════════════════════════════
# 5. ENTREGABLE 5: Tasa EUR BCV + Fallback Cruzado Art. 9 + Regla Fecha Valor
# ══════════════════════════════════════════════════════════════════════════════


class TestEntregable5TasasBCVEurContingenciaArt9YFechaValor:
    def test_bcv_eur_contingencia_art9_ssrf_y_regla_viernes_a_lunes_fecha_valor(self):
        empresa, user, client, usd, ves, eur = _crear_entorno_empresa_ve()

        # 1. Sembrar tasa activa del viernes 2026-12-11 (USD=48.00, EUR=51.00),
        # limpiando cualquier tasa global futura sembrada por _crear_entorno_empresa_ve en timezone.localdate().
        viernes = date(2026, 12, 11)
        sabado = date(2026, 12, 12)
        domingo = date(2026, 12, 13)
        lunes = date(2026, 12, 14)
        from apps.finanzas.cache import invalidar_cache_tasa_cambio

        TasaCambio.objects.filter(
            id_empresa__isnull=True,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa__gte=viernes,
        ).delete()
        invalidar_cache_tasa_cambio(empresa_id=None)

        TasaCambio.objects.update_or_create(
            id_empresa=None,
            id_moneda_origen=usd,
            id_moneda_destino=ves,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=viernes,
            defaults={"valor_tasa": Decimal("48.00000000")},
        )
        TasaCambio.objects.update_or_create(
            id_empresa=None,
            id_moneda_origen=eur,
            id_moneda_destino=ves,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=viernes,
            defaults={"valor_tasa": Decimal("51.00000000")},
        )

        # 2. Viernes en la tarde: el BCV publica HTML con Fecha Valor del LUNES 2026-12-14
        html_viernes_tarde = """
        <html>
          <body>
            <div id="euro"><div class="centrado"><strong> 52,65000000 </strong></div></div>
            <div id="dolar"><div class="centrado"><strong> 49,25000000 </strong></div></div>
            <div class="pull-right dinpro center">
              Fecha Valor:
              <span class="date-display-single" content="2026-12-14T00:00:00-04:00">Lunes, 14 Diciembre 2026</span>
            </div>
          </body>
        </html>
        """
        parsed = extraer_tasas_y_fecha_valor_html_bcv(html_viernes_tarde)
        assert parsed["tasas"]["USD"] == Decimal("49.25000000")
        assert parsed["tasas"]["EUR"] == Decimal("52.65000000")
        assert parsed["fecha_valor"] == lunes

        res_sync = sincronizar_tasas_bcv(
            fecha_sync=viernes,
            html_bcv_override=html_viernes_tarde,
        )
        assert res_sync["fecha_sincronizacion"] == viernes
        assert res_sync["fecha_valor_efectiva"] == lunes
        assert res_sync["es_fecha_valor_futura"] is True
        assert res_sync["preservo_tasa_vigente_hoy"] is True

        # CRÍTICO: La tasa del viernes (hoy) NO fue sobrescrita; sábado y domingo mantienen viernes;
        # y el lunes entra automáticamente en vigor la tasa con Fecha Valor lunes!
        for dia_fin_semana in (viernes, sabado, domingo):
            p_usd = obtener_tasa_oficial_bcv_payload(usd.pk, ves.pk, dia_fin_semana)
            p_eur = obtener_tasa_oficial_bcv_payload(eur.pk, ves.pk, dia_fin_semana)
            assert p_usd is not None and Decimal(p_usd["valor_tasa"]) == Decimal("48.00000000")
            assert p_eur is not None and Decimal(p_eur["valor_tasa"]) == Decimal("51.00000000")
            assert obtener_tasa_cambio("USD", "VES", empresa=empresa, fecha=dia_fin_semana).valor_tasa == Decimal(
                "48.00000000"
            )

        p_lunes_usd = obtener_tasa_oficial_bcv_payload(usd.pk, ves.pk, lunes)
        p_lunes_eur = obtener_tasa_oficial_bcv_payload(eur.pk, ves.pk, lunes)
        assert p_lunes_usd is not None and Decimal(p_lunes_usd["valor_tasa"]) == Decimal("49.25000000")
        assert p_lunes_eur is not None and Decimal(p_lunes_eur["valor_tasa"]) == Decimal("52.65000000")

        # 3. Fallback cruzado Art. 9 cuando el bloque HTML de EUR falla o no está disponible
        html_sin_eur_texto_es = """
        <html>
          <body>
            <div id="dolar"><strong>50,00000000</strong></div>
            <div>Fecha Valor: Martes, 15 de Diciembre de 2026</div>
          </body>
        </html>
        """
        with patch(
            "apps.finanzas.services_tasas.validar_url_externa_segura", side_effect=lambda u, **kw: u
        ) as spy_ssrf:
            res_art9 = sincronizar_tasas_bcv(
                fecha_sync=lunes,
                html_bcv_override=html_sin_eur_texto_es,
                fetcher_json=lambda _url: {"rates": {"EUR": 0.92592593}},
            )
            assert spy_ssrf.called
        assert res_art9["fuente_usd"] == "BCV_HTML"
        assert res_art9["fuente_eur"] == "CONTINGENCIA_ART9_CRUZADA"
        assert res_art9["fecha_valor_efectiva"] == date(2026, 12, 15)
        # 50.00 / 0.92592593 ≈ 54.00 Bs/EUR
        assert res_art9["eur"].quantize(Decimal("0.01")) == Decimal("54.00")

        # 4. Calendario bancario en fin de semana y feriado venezolano (24/12 Nochebuena + 25/12 Navidad)
        assert resolver_fecha_valor_bcv(sabado, None) == lunes
        assert resolver_fecha_valor_bcv(date(2026, 12, 24), None) == date(2026, 12, 28)

        # 5. Protección anti-SSRF activa sobre URL privada/interna y endpoint API sincronizar-bcv
        with pytest.raises(SSRFValidationError):
            from apps.core.net_security import validar_url_externa_segura

            validar_url_externa_segura("https://169.254.169.254/latest/meta-data/", require_https=True)

        assert calcular_eur_contingencia_art9(Decimal("50.00"), par_eur_usd=Decimal("1.0800")) == Decimal(
            "54.00000000"
        )
        with pytest.raises(SincronizacionBCVError):
            calcular_eur_contingencia_art9(Decimal("0"), par_eur_usd=Decimal("1.08"))

        # [P0-1] Usuario sin es_superusuario_omni recibe 403 Forbidden y NO puede envenenar tasas globales BCV
        r_forbidden_sync = client.post(
            "/api/finanzas/tasas-cambio/sincronizar-bcv/",
            {"fecha_sync": "2026-12-16", "tasa_usd": "0.01", "tasa_eur": "0.01"},
            format="json",
        )
        assert r_forbidden_sync.status_code == 403

        user.es_superusuario_omni = True
        user.save(update_fields=["es_superusuario_omni"])
        r_api_sync = client.post(
            "/api/finanzas/tasas-cambio/sincronizar-bcv/",
            {
                "fecha_sync": "2026-12-16",
                "tasa_usd": "50.500000",
                "par_eur_usd": "1.080000",
            },
            format="json",
        )
        assert r_api_sync.status_code == 200, r_api_sync.content
        assert Decimal(r_api_sync.data["usd"]) == Decimal("50.50000000")
        assert Decimal(r_api_sync.data["eur"]) == Decimal("54.54000000")


# ══════════════════════════════════════════════════════════════════════════════
# 6. ENTREGABLE 6: Límite de Ítems Imprimibles en Forma Libre y Auto-Split
# ══════════════════════════════════════════════════════════════════════════════


class TestEntregable6LimiteLineasFormaLibreYAutoSplitFacturas:
    def test_sin_limite_bloquear_y_auto_split_correlativo_con_cxc_y_asientos(self):
        empresa, user, client, usd, _, _ = _crear_entorno_empresa_ve()
        cliente = Cliente.objects.create(
            id_empresa=empresa,
            razon_social="Autopartes Guayana CA",
            rif="J-00002967-9",
        )
        productos = [_crear_producto_base(empresa, usd, sku=f"SPL-SKU-{i:02d}", precio="10.00") for i in range(1, 8)]

        def _crear_pedido_7_lineas(numero: str, descuento_monto: Decimal = Decimal("0.00")) -> Pedido:
            ped = Pedido.objects.create(
                id_empresa=empresa,
                id_cliente=cliente,
                numero_pedido=numero,
                fecha_pedido=date(2026, 12, 8),
                estado="APROBADO",
                descuento_global_monto=descuento_monto,
            )
            for idx, p in enumerate(productos, start=1):
                DetallePedido.objects.create(
                    id_pedido=ped,
                    id_producto=p,
                    cantidad=Decimal(str(idx)),
                    precio_unitario=Decimal("10.00"),
                    subtotal=Decimal(str(idx * 10)),
                )
            return ped

        # 1. Default max_lineas_factura=0 / SIN_LIMITE -> 1 sola factura de 7 líneas
        ped_default = _crear_pedido_7_lineas("PED-SINLIM-01")
        res_def = emitir_facturas_desde_pedido_con_split(ped_default, usuario=user, moneda=usd)
        assert len(res_def) == 1
        assert res_def[0]["factura"].detalles.count() == 7

        # 2. Modo BLOQUEAR (max_lineas_factura=3) -> lanza ValidationError / LimiteLineasFacturaError claro
        ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).update(
            max_lineas_factura=3,
            modo_limite_lineas="BLOQUEAR",
        )
        ped_bloq = _crear_pedido_7_lineas("PED-BLOQ-01")
        with pytest.raises((DjangoValidationError, VentaError)) as exc_info:
            emitir_facturas_desde_pedido_con_split(ped_bloq, usuario=user, moneda=usd)
        assert isinstance(exc_info.value, LimiteLineasFacturaError)
        assert isinstance(exc_info.value, DjangoValidationError)
        assert "3" in str(exc_info.value) and "7" in str(exc_info.value)

        r_bloq_api = client.post(f"/api/ventas/pedidos/{ped_bloq.pk}/facturar-con-split/", {}, format="json")
        assert r_bloq_api.status_code == 400
        assert "3" in str(r_bloq_api.data) and "7" in str(r_bloq_api.data)

        # 3. Modo AUTO_SPLIT (max_lineas_factura=3) sobre pedido de 7 líneas con descuento global 14.00 USD
        # Suma subtotales líneas: (10+20+30) + (40+50+60) + (70) = 60 + 150 + 70 = 280.00 USD
        # Descuento global 14.00 USD -> neto total = 266.00 USD + 16% IVA (42.56) = 308.56 USD
        ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).update(
            max_lineas_factura=3,
            modo_limite_lineas="AUTO_SPLIT",
        )
        ped_split = _crear_pedido_7_lineas("PED-SPLIT-01", descuento_monto=Decimal("14.00"))
        r_split_api = client.post(
            f"/api/ventas/pedidos/{ped_split.pk}/facturar-con-split/",
            {"id_moneda": str(usd.pk), "tasa_cambio": "50.0000"},
            format="json",
        )
        assert r_split_api.status_code == 201, r_split_api.content
        assert r_split_api.data["total_facturas"] == 3  # ceil(7 / 3) = 3 facturas (3 + 3 + 1)

        facturas_split = list(
            FacturaFiscal.objects.filter(id_empresa=empresa, id_pedido_origen=ped_split).order_by(
                "fecha_creacion", "pk"
            )
        )
        assert len(facturas_split) == 3
        assert [f.detalles.count() for f in facturas_split] == [3, 3, 1]

        # Numeración correlativa independiente de factura y número de control secuencial
        assert len({f.numero_factura for f in facturas_split}) == 3
        assert len({f.numero_control for f in facturas_split}) == 3

        # Suma exacta de bases, descuentos, CxC independientes y asientos contables por cada factura
        assert sum((f.descuento_global_monto for f in facturas_split), Decimal("0")) == Decimal("14.0000")
        assert sum((f.base_imponible for f in facturas_split), Decimal("0")) == Decimal("266.0000")

        cxcs_split = list(CuentaPorCobrar.objects.filter(empresa=empresa, id_factura_fiscal__in=facturas_split))
        assert len(cxcs_split) == 3
        for fac_i in facturas_split:
            cxc_i = CuentaPorCobrar.objects.get(empresa=empresa, id_factura_fiscal=fac_i)
            assert cxc_i.monto == fac_i.monto_total
            asiento_i = AsientoContable.objects.filter(
                id_empresa=empresa,
                nombre_modelo_origen="FacturaFiscal",
                id_documento_origen=fac_i.pk,
            ).first()
            assert asiento_i is not None
            tot_i = DetalleAsiento.objects.filter(id_asiento=asiento_i).aggregate(d=Sum("debe"), h=Sum("haber"))
            assert tot_i["d"] == tot_i["h"] and tot_i["d"] > Decimal("0")

        # Anti-doble facturación del mismo pedido -> 400
        assert (
            client.post(f"/api/ventas/pedidos/{ped_split.pk}/facturar-con-split/", {}, format="json").status_code
            == 400
        )

        # 4. AUTO_SPLIT también funciona directamente al llamar emitir_factura_fiscal sobre NotaVenta > max_lineas
        alm = Almacen.objects.create(id_empresa=empresa, nombre_almacen="Galpón Split", codigo_almacen="ALM-SPL")
        nv = NotaVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_nota="NV-SPLIT-05",
            fecha_nota=date(2026, 12, 8),
            estado="ENTREGADA",
            id_almacen_reserva=alm,
        )
        for idx, p in enumerate(productos[:5], start=1):
            DetalleNotaVenta.objects.create(
                id_nota_venta=nv,
                id_producto=p,
                cantidad=Decimal("1"),
                cantidad_entregada=Decimal("1"),
                precio_unitario=Decimal("20.00"),
                subtotal=Decimal("20.00"),
            )
        res_nv_split = emitir_factura_fiscal(nv, moneda=usd, tasa_cambio=Decimal("50.0000"), usuario=user)
        assert len(res_nv_split["facturas"]) == 2  # ceil(5 / 3) = 2 facturas (3 + 2)
        assert [f.detalles.count() for f in res_nv_split["facturas"]] == [3, 2]
        nv.refresh_from_db()
        assert nv.estado == "FACTURADA"


# ══════════════════════════════════════════════════════════════════════════════
# 7. Cobertura Exhaustiva de Ramas Fallback Contables, Validaciones y Bordes API
# ══════════════════════════════════════════════════════════════════════════════


class TestCoberturaExhaustivaRamasYValidacionesOlaB:
    def test_fallbacks_plan_cuentas_sin_mapeo_y_modo_sin_contabilidad(self):
        from apps.fiscal import services_retenciones as srv_ret_mod
        from apps.fiscal.pdf_arc_islr import resolver_sujeto_arc
        from apps.fiscal.pdf_factura import generar_pdf_factura

        # 1. Re-exports PEP 562 en apps.fiscal.services_retenciones
        assert callable(srv_ret_mod.registrar_retencion_municipal)
        assert callable(srv_ret_mod.generar_pdf_arc_anual)
        with pytest.raises(AttributeError):
            _ = srv_ret_mod.atributo_inexistente_xyz

        # 2. Empresa con PlanCuentas pero SIN MapeoContable de ND/NC/Municipal/IGTF/Redondeo
        empresa, user, client, usd, ves, _ = _crear_entorno_empresa_ve(moneda_base_iso="VES")
        PlanCuentas.objects.get_or_create(
            id_empresa=empresa,
            codigo_cuenta="1.1.06",
            defaults={
                "nombre_cuenta": "Anticipo IAE Municipal",
                "tipo_cuenta": "ACTIVO",
                "naturaleza": "DEUDORA",
                "nivel": 3,
                "es_imputable": True,
                "activo": True,
            },
        )
        MapeoContable.objects.filter(
            id_empresa=empresa,
            tipo_asiento__in=[
                "NOTA_DEBITO_FISCAL",
                "NOTA_DEBITO_FISCAL_IVA",
                "DEVOLUCION_VENTA",
                "DEVOLUCION_VENTA_IVA",
                "GANANCIA_CAMBIARIA",
                "PERDIDA_CAMBIARIA",
                "RETENCION_MUNICIPAL_COMPRA",
                "RETENCION_MUNICIPAL_VENTA",
                "FACTURA_VENTA_IGTF",
            ],
        ).delete()

        cargar_catalogo_actividades_municipales(empresa, municipio="Maturín")
        act = ActividadEconomicaMunicipal.objects.filter(id_empresa=empresa, municipio="Maturín").first()
        assert act is not None
        assert "Maturín" in str(act)
        act.clean()

        cto_p = Contacto.objects.create(
            id_empresa=empresa,
            nombre="Servicios Monagas CA",
            tipo_persona="JURIDICA",
            rif="J-00002967-9",
            es_proveedor=True,
            es_cliente=True,
            tipo_contribuyente="ESPECIAL",
        )
        prov = Proveedor.objects.create(
            id_empresa=empresa,
            contacto=cto_p,
            razon_social="Servicios Monagas CA",
            rif="J-00002967-9",
        )
        cli = Cliente.objects.create(
            id_empresa=empresa,
            contacto=cto_p,
            razon_social="Servicios Monagas CA",
            rif="J-00002967-9",
        )
        metodo_ves = MetodoPago.objects.create(
            nombre_metodo="Transferencia VES Fallback",
            tipo_metodo="ELECTRONICO",
            es_publico=True,
        )
        metodo_usd = MetodoPago.objects.create(
            nombre_metodo="Zelle USD Fallback",
            tipo_metodo="ELECTRONICO",
            es_publico=True,
        )
        TasaCambio.objects.update_or_create(
            id_empresa=None,
            id_moneda_origen=ves,
            id_moneda_destino=usd,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=timezone.localdate(),
            defaults={"valor_tasa": Decimal("0.02000000")},
        )

        # Retención municipal COMPRA y VENTA en VES usando fallback PlanCuentas + PDF VENTA
        comp_mc = registrar_retencion_municipal(
            empresa=empresa,
            actividad_economica=act,
            fecha_emision=date(2026, 12, 5),
            tipo_operacion="COMPRA",
            base_imponible_documento=Decimal("10000.00"),
            moneda_documento="VES",
            contacto=cto_p,
            numero_factura_origen="FC-FB-01",
            usuario=user,
        )
        assert comp_mc.id_asiento_contable is not None
        assert "RetMuni" in str(comp_mc)
        comp_mc.clean()

        comp_mv = registrar_retencion_municipal(
            empresa=empresa,
            actividad_economica=act,
            fecha_emision=date(2026, 12, 5),
            tipo_operacion="VENTA",
            base_imponible_documento=Decimal("200.00"),
            moneda_documento="USD",
            tasa_cambio=Decimal("50.00"),
            contacto=cto_p,
            numero_factura_origen="FV-FB-01",
            usuario=user,
        )
        assert comp_mv.id_asiento_contable is not None
        assert generar_pdf_comprobante_retencion_municipal(comp_mv).startswith(b"%PDF")
        # Anular cuando asiento está APROBADO
        comp_mv.id_asiento_contable.estado_asiento = "APROBADO"
        comp_mv.id_asiento_contable.save(update_fields=["estado_asiento"])
        anular_retencion_municipal(comp_mv, usuario=user)

        # Factura sin líneas de detalle (usa cabecera en desglosar_diferencial_iva_proporcional)
        fac_hdr = FacturaFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=cli,
            numero_factura="FAC-HDR-01",
            numero_control="00-500001",
            fecha_emision=date(2026, 12, 1),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_igtf=Decimal("0.00"),
            monto_total=Decimal("136.00"),  # incluye 20.00 exento implícito
            id_moneda=usd,
            tasa_cambio=Decimal("40.0000"),
            estado="EMITIDA",
        )
        assert desglosar_diferencial_iva_proporcional(fac_hdr, Decimal("0.00"))["monto_total"] == Decimal("0.00")
        desg_hdr = desglosar_diferencial_iva_proporcional(fac_hdr, Decimal("1360.00"))
        assert len(desg_hdr["grupos"]) == 2
        assert generar_pdf_factura(fac_hdr).startswith(b"%PDF")

        # Liquidar diferencial por factura directa (crea CxC si no existía) + fallback PlanCuentas ND
        pago_fb_nd = Pago.objects.create(
            id_empresa=empresa,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            fecha_pago=timezone.now(),
            monto=Decimal("6800.0000"),
            id_moneda=ves,
            tasa=Decimal("50.0000"),
            id_metodo_pago=metodo_ves,
            referencia="FB-ND-01",
        )
        res_fb_nd = liquidar_cobro_ves_con_diferencial_fiscal(
            pago=pago_fb_nd,
            factura=fac_hdr,
            tasa_pago=Decimal("50.00"),
            usuario=user,
        )
        assert res_fb_nd["nota_debito_fiscal"] is not None

        # Fallback PlanCuentas NC + Fallback Redondeo negativo (-0.03 Bs)
        fac_hdr_nc = FacturaFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=cli,
            numero_factura="FAC-HDR-02",
            numero_control="00-500002",
            fecha_emision=date(2026, 12, 1),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_igtf=Decimal("0.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("40.0000"),
            estado="EMITIDA",
        )
        pago_fb_nc = Pago.objects.create(
            id_empresa=empresa,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            fecha_pago=timezone.now(),
            monto=Decimal("4060.0000"),
            id_moneda=ves,
            tasa=Decimal("35.0000"),
            id_metodo_pago=metodo_ves,
            referencia="FB-NC-01",
        )
        res_fb_nc = liquidar_cobro_ves_con_diferencial_fiscal(
            pago=pago_fb_nc,
            factura=fac_hdr_nc,
            tasa_pago=Decimal("35.00"),
            usuario=user,
        )
        assert res_fb_nc["nota_credito_fiscal"] is not None

        fac_hdr_red = FacturaFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=cli,
            numero_factura="FAC-HDR-03",
            numero_control="00-500003",
            fecha_emision=date(2026, 12, 1),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("0.00"),
            monto_igtf=Decimal("0.00"),
            monto_total=Decimal("100.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("40.0000"),
            estado="EMITIDA",
        )
        pago_fb_red = Pago.objects.create(
            id_empresa=empresa,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            fecha_pago=timezone.now(),
            monto=Decimal("3999.9700"),
            id_moneda=ves,
            tasa=Decimal("39.9997"),
            id_metodo_pago=metodo_ves,
            referencia="FB-RED-NEG",
        )
        res_fb_red = liquidar_cobro_ves_con_diferencial_fiscal(
            pago=pago_fb_red,
            factura=fac_hdr_red,
            tasa_pago=Decimal("39.9997"),
            usuario=user,
        )
        assert res_fb_red["asiento_redondeo"] is not None

        # Cobro IGTF CARGO_DIFERIDO_VES para un Contacto SIN Cliente -> cliente_externo_id="contacto:<uuid>"
        cto_sin_cli = Contacto.objects.create(
            id_empresa=empresa,
            nombre="Comprador Eventual Sin Ficha CRM",
            tipo_persona="NATURAL",
            rif="V-12345678-5",
            es_cliente=True,
        )
        out_ext = registrar_cobro_con_modo_igtf(
            empresa=empresa,
            contacto=cto_sin_cli,
            monto_principal_divisa=Decimal("100.00"),
            moneda_divisa=usd,
            metodo_pago_divisa=metodo_usd,
            modo_igtf="CARGO_DIFERIDO_VES",
            alicuota_igtf=Decimal("3"),
            tasa_bcv=Decimal("50.00"),
        )
        cxc_ext: CuentaPorCobrar = out_ext["cxc_cargo_igtf"]
        assert cxc_ext.cliente_externo_id == f"contacto:{cto_sin_cli.pk}"
        assert cxc_ext.retencion_iva_esperada == Decimal("0.00")

        # Conciliar pago VES contra esa CuentaPorCobrar con cliente_externo_id="contacto:<uuid>"
        pago_ext = Pago.objects.create(
            id_empresa=empresa,
            id_contacto=cto_sin_cli,
            tipo_operacion="INGRESO",
            tipo_documento="CXC",
            fecha_pago=timezone.now(),
            monto=Decimal("150.0000"),
            id_moneda=ves,
            tasa=Decimal("1.0000"),
            id_metodo_pago=metodo_ves,
            referencia="PAGO-EXT-CTO",
        )
        aplicar_pago_a_documentos(
            pago_ext,
            [
                {
                    "tipo_documento": "CUENTA_POR_COBRAR",
                    "id_documento": str(cxc_ext.pk),
                    "monto_asignado_pago": "150.00",
                }
            ],
            usuario=user,
        )
        cxc_ext.refresh_from_db()
        assert cxc_ext.estado == "pagada"

        # CxC multimoneda (CxC en VES sobre factura USD + CxC con documento_json fallback)
        fac_mm = FacturaFiscal.objects.create(
            id_empresa=empresa,
            id_cliente=cli,
            numero_factura="FAC-MM-01",
            numero_control="00-500004",
            fecha_emision=date(2026, 12, 1),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            estado="EMITIDA",
        )
        cxc_ves_fac_usd = CuentaPorCobrar.objects.create(
            empresa=empresa,
            cliente=cli,
            id_factura_fiscal=fac_mm,
            id_moneda=ves,
            monto=Decimal("5800.00"),
            fecha_emision=date(2026, 12, 1),
            fecha_vencimiento=date(2026, 12, 31),
            estado="pendiente",
        )
        # 16 USD * 50 = 800 Bs * 75% (tipo_contribuyente=ESPECIAL) = 600.00 Bs
        assert cxc_ves_fac_usd.retencion_iva_esperada == Decimal("600.00")

        cxc_json_only = CuentaPorCobrar.objects.create(
            empresa=empresa,
            cliente_externo_id="EXT-99",
            cliente_externo_nombre="Externo",
            id_moneda=ves,
            monto=Decimal("1160.00"),
            fecha_emision=date(2026, 12, 1),
            fecha_vencimiento=date(2026, 12, 31),
            estado="pendiente",
            documento_json={"porcentaje_retencion_iva": "100", "monto_iva": "160.00"},
        )
        assert cxc_json_only.retencion_iva_esperada == Decimal("160.00")

        # ARC resolver_sujeto_arc por proveedor_id, RIF sin guiones y errores
        assert resolver_sujeto_arc(empresa, proveedor_id=prov.pk) == cto_p
        assert resolver_sujeto_arc(empresa, rif_sujeto="j000029679") == cto_p
        with pytest.raises(RetencionFiscalError):
            resolver_sujeto_arc(empresa, contacto_id=uuid.uuid4())
        with pytest.raises(RetencionFiscalError):
            resolver_sujeto_arc(empresa, proveedor_id=uuid.uuid4())
        with pytest.raises(RetencionFiscalError):
            resolver_sujeto_arc(empresa, rif_sujeto="J-99999999-0")
        with pytest.raises(RetencionFiscalError):
            construir_resumen_arc_anual(empresa, 1995, contacto=cto_p)

    def test_validaciones_api_y_ramas_error_modelos_tasas_retenciones_y_ventas(self):
        from apps.finanzas.services_tasas import _parsear_decimal_bcv

        empresa_a, user_a, client_a, usd, ves, _ = _crear_entorno_empresa_ve(contabilidad_activa=False)
        empresa_b, _, _, _, _, _ = _crear_entorno_empresa_ve(contabilidad_activa=False)

        # 1. Parser numérico y ramas de contingencia de services_tasas.py
        assert _parsear_decimal_bcv("") is None
        assert _parsear_decimal_bcv("abc") is None
        assert _parsear_decimal_bcv("0,00") is None
        assert _parsear_decimal_bcv("1.234,56") == Decimal("1234.56000000")
        assert _parsear_decimal_bcv("1,234.56") == Decimal("1234.56000000")
        assert extraer_tasas_y_fecha_valor_html_bcv("") == {"tasas": {}, "fecha_valor": None}
        parsed_slash = extraer_tasas_y_fecha_valor_html_bcv(
            '<div id="dolar"><strong>45,10</strong></div><div>Fecha Valor: 16/12/2026</div>'
        )
        assert parsed_slash["fecha_valor"] == date(2026, 12, 16)
        assert resolver_fecha_valor_bcv(date(2026, 12, 11), date(2026, 12, 12)) == date(2026, 12, 14)

        # Contingencia completa DolarAPI + OpenER cuando portal BCV lanza excepción + actualización upsert
        with patch("apps.finanzas.services_tasas.validar_url_externa_segura", side_effect=lambda u, **kw: u):
            res_dolarapi = sincronizar_tasas_bcv(
                fecha_sync=date(2026, 12, 16),
                fetcher_html=lambda _u: (_ for _ in ()).throw(TimeoutError("BCV timeout")),
                fetcher_json=lambda u: {"promedio": 51.25} if "dolarapi" in u else {"rates": {"EUR": 0.90}},
                usuario=user_a,
            )
            assert res_dolarapi["fuente_usd"] == "DOLARAPI_OFICIAL"
            assert res_dolarapi["fuente_eur"] == "CONTINGENCIA_ART9_CRUZADA"
            # Segunda ejecución misma fecha -> actualiza registro existente en _upsert_tasa_global_bcv
            res_upd = sincronizar_tasas_bcv(
                fecha_sync=date(2026, 12, 16),
                tasa_usd_override=Decimal("51.50"),
                tasa_eur_override=Decimal("56.00"),
                usuario=user_a,
            )
            assert res_upd["fuente_eur"] == "MANUAL_OVERRIDE"

            with pytest.raises(SincronizacionBCVError):
                sincronizar_tasas_bcv(
                    fecha_sync=date(2026, 12, 16),
                    html_bcv_override="<html></html>",
                    fetcher_json=lambda _u: {},
                )
            with pytest.raises(SincronizacionBCVError):
                calcular_eur_contingencia_art9(Decimal("50"), fetcher_json=lambda _u: {"rates": {}})
            with pytest.raises(SincronizacionBCVError):
                calcular_eur_contingencia_art9(Decimal("50"), fetcher_json=lambda _u: {"rates": {"EUR": "bad"}})
            with pytest.raises(SincronizacionBCVError):
                calcular_eur_contingencia_art9(Decimal("50"), fetcher_json=lambda _u: {"rates": {"EUR": 0}})

        # Validaciones HTTP 403 (no superusuario Omni) y HTTP 400 (superusuario Omni) del endpoint sincronizar-bcv
        assert client_a.post("/api/finanzas/tasas-cambio/sincronizar-bcv/", {}, format="json").status_code == 403
        user_a.es_superusuario_omni = True
        user_a.save(update_fields=["es_superusuario_omni"])
        assert (
            client_a.post(
                "/api/finanzas/tasas-cambio/sincronizar-bcv/",
                ["no-dict"],
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/finanzas/tasas-cambio/sincronizar-bcv/",
                {"fecha_sync": "fecha-mala"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/finanzas/tasas-cambio/sincronizar-bcv/",
                {"tasa_usd": "-5"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/finanzas/tasas-cambio/sincronizar-bcv/",
                {"tasa_usd": True},
                format="json",
            ).status_code
            == 400
        )

        # 2. Validaciones clean() multi-tenant en modelos fiscales nuevos y catálogo municipal
        suc_b = Sucursal.objects.create(id_empresa=empresa_b, nombre="Suc B", codigo_sucursal="SB-01")
        with pytest.raises(ValueError):
            cargar_catalogo_actividades_municipales(empresa_a, sucursal=suc_b)

        cargar_catalogo_actividades_municipales(empresa_a, municipio="Chacao")
        cargar_catalogo_actividades_municipales(empresa_b, municipio="Chacao")
        act_a = ActividadEconomicaMunicipal.objects.filter(id_empresa=empresa_a).first()
        act_b = ActividadEconomicaMunicipal.objects.filter(id_empresa=empresa_b).first()
        assert act_a is not None and act_b is not None

        act_bad = ActividadEconomicaMunicipal(
            id_empresa=empresa_a,
            id_sucursal=suc_b,
            municipio="X",
            codigo="X1",
            nombre="X",
            alicuota=Decimal("1.0"),
        )
        with pytest.raises(DjangoValidationError):
            act_bad.clean()

        cto_a = Contacto.objects.create(id_empresa=empresa_a, nombre="Cto A", rif="J-00002967-9", es_cliente=True)
        cto_b = Contacto.objects.create(id_empresa=empresa_b, nombre="Cto B", rif="J-00002967-9", es_cliente=True)
        comp_bad = ComprobanteRetencionMunicipal(
            id_empresa=empresa_a,
            actividad_economica=act_b,
            contacto=cto_b,
            id_sucursal=suc_b,
            numero_comprobante="20261299999999",
            fecha_emision=date(2026, 12, 5),
            periodo_fiscal="202612",
            municipio="Chacao",
            tercero_nombre="X",
            tercero_rif="J-00002967-9",
            numero_factura_origen="F1",
            base_imponible_ves=Decimal("100.00"),
            alicuota_aplicada=Decimal("1.000"),
            monto_retenido_ves=Decimal("1.00"),
        )
        with pytest.raises(DjangoValidationError):
            comp_bad.clean()

        # Umbral mínimo tributable UT en registrar_retencion_municipal y errores de entrada
        act_min = ActividadEconomicaMunicipal.objects.create(
            id_empresa=empresa_a,
            municipio="Baruta",
            codigo="9.01",
            nombre="Con Mínimo UT",
            alicuota=Decimal("2.000"),
            minimo_tributable_ut=Decimal("1000.0000"),  # 1000 * 9 = 9000 Bs
        )
        comp_bajo_min = registrar_retencion_municipal(
            empresa=empresa_a,
            actividad_economica=act_min,
            fecha_emision=date(2026, 12, 5),
            base_imponible_ves=Decimal("500.00"),
            contacto=cto_a,
            numero_factura_origen="F-MIN-01",
        )
        assert comp_bajo_min.monto_retenido_ves == Decimal("0.00")
        with pytest.raises(RetencionFiscalError):
            registrar_retencion_municipal(
                empresa=empresa_a,
                actividad_economica=act_b,
                fecha_emision=date(2026, 12, 5),
                base_imponible_ves=Decimal("500.00"),
            )

        # Comprobante IVA agrupado en VENTA con validación de 14 dígitos SENIAT
        cli_a = Cliente.objects.create(id_empresa=empresa_a, contacto=cto_a, razon_social="Cto A", rif="J-00002967-9")
        prod_a = _crear_producto_base(empresa_a, usd, sku="VAL-01", precio="100.00")
        fv_a = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_factura="FV-AGR-V01",
            numero_control="00-33001",
            fecha_emision=date(2026, 12, 10),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            estado="EMITIDA",
        )
        CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli_a,
            id_factura_fiscal=fv_a,
            id_moneda=usd,
            monto=Decimal("116.00"),
            fecha_emision=date(2026, 12, 10),
            fecha_vencimiento=date(2026, 12, 30),
            estado="pendiente",
        )
        with pytest.raises(RetencionFiscalError):
            registrar_comprobante_iva_agrupado(
                empresa=empresa_a,
                contacto=cto_a,
                tipo_operacion="VENTA",
                fecha_emision=date(2026, 12, 12),
                numero_comprobante="CORTO-123",
                validar_formato_14_digitos=True,
                lineas=[{"factura_venta": fv_a, "base_imponible": "100.00", "alicuota_iva": "16.00"}],
            )
        comp_v_agr = registrar_comprobante_iva_agrupado(
            empresa=empresa_a,
            contacto=cto_a,
            tipo_operacion="VENTA",
            fecha_emision=date(2026, 12, 12),
            numero_comprobante="20261200000888",
            validar_formato_14_digitos=True,
            lineas=[{"factura_venta": fv_a, "base_imponible": "100.00", "alicuota_iva": "16.00"}],
        )
        lin_v = comp_v_agr.lineas.first()
        assert lin_v is not None and "LineaRetIVA" in str(lin_v)
        lin_v.clean()
        anular_retencion_iva(comp_v_agr, usuario=user_a)

        # 3. Validaciones de FacturaFiscal BORRADOR en modo BLOQUEAR, id_pedido_origen cross-tenant y facturar-con-split
        ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa_a).update(
            max_lineas_factura=1,
            modo_limite_lineas="BLOQUEAR",
        )
        r_borr_bloq = client_a.post(
            "/api/ventas/facturas-fiscales/",
            {
                "id_cliente": str(cli_a.pk),
                "estado": "BORRADOR",
                "detalles": [
                    {"id_producto": str(prod_a.pk), "cantidad": "1", "precio_unitario": "10.00"},
                    {"id_producto": str(prod_a.pk), "cantidad": "1", "precio_unitario": "20.00"},
                ],
            },
            format="json",
        )
        assert r_borr_bloq.status_code == 400

        cli_b = Cliente.objects.create(id_empresa=empresa_b, contacto=cto_b, razon_social="Cto B", rif="J-00002967-9")
        ped_b = Pedido.objects.create(
            id_empresa=empresa_b,
            id_cliente=cli_b,
            numero_pedido="PED-B-01",
            fecha_pedido=date(2026, 12, 10),
            estado="APROBADO",
        )
        r_idor_ped = client_a.post(
            "/api/ventas/facturas-fiscales/",
            {
                "id_cliente": str(cli_a.pk),
                "id_pedido_origen": str(ped_b.pk),
                "estado": "BORRADOR",
                "detalles": [{"id_producto": str(prod_a.pk), "cantidad": "1", "precio_unitario": "10.00"}],
            },
            format="json",
        )
        assert r_idor_ped.status_code == 400

        ped_a = Pedido.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_pedido="PED-A-VAL",
            fecha_pedido=date(2026, 12, 10),
            estado="APROBADO",
        )
        DetallePedido.objects.create(
            id_pedido=ped_a,
            id_producto=prod_a,
            cantidad=Decimal("1"),
            precio_unitario=Decimal("10.00"),
            subtotal=Decimal("10.00"),
        )
        assert (
            client_a.post(f"/api/ventas/pedidos/{ped_a.pk}/facturar-con-split/", ["bad"], format="json").status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/ventas/pedidos/{ped_a.pk}/facturar-con-split/", {"max_lineas": 0}, format="json"
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/ventas/pedidos/{ped_a.pk}/facturar-con-split/", {"tasa_cambio": -1}, format="json"
            ).status_code
            == 400
        )

        # 4. Validaciones API de pagos: referencia_secundaria NUL, liquidar-diferencial y registrar-con-igtf
        metodo_pub = MetodoPago.objects.create(nombre_metodo="Efectivo Val", tipo_metodo="EFECTIVO", es_publico=True)
        r_pago_nul = client_a.post(
            "/api/finanzas/pagos/",
            {
                "tipo_operacion": "INGRESO",
                "tipo_documento": "ANTICIPO",
                "fecha_pago": "2026-12-10T12:00:00Z",
                "monto": "10.00",
                "id_moneda": str(usd.pk),
                "id_metodo_pago": str(metodo_pub.pk),
                "id_contacto": str(cto_a.pk),
                "referencia_secundaria": "ABC\x00DEF",
            },
            format="json",
        )
        assert r_pago_nul.status_code == 400

        assert (
            client_a.post(
                "/api/finanzas/pagos/registrar-con-igtf/",
                {
                    "id_contacto": str(cto_a.pk),
                    "monto_principal_divisa": "100.00",
                    "id_moneda": str(usd.pk),
                    "id_metodo_pago": str(metodo_pub.pk),
                    "modo_igtf": "METODO_ALTERNO_VES",
                },
                format="json",
            ).status_code
            == 400
        )

    def test_cobertura_exhaustiva_guardas_validacion_api_y_modelos(self):
        import io
        from apps.finanzas.services_conciliacion_pagos import ConciliacionTenantError, _resolver_contacto_documento
        from apps.finanzas.services_tasas import _asegurar_moneda_global, _http_get_json
        from apps.fiscal.models import PeriodoFiscal
        from apps.ventas.services import _limpiar_cxcs_preliminares_sin_abonos, _prorratear_descuento_lotes

        empresa_a, user_a, client_a, usd, ves, _ = _crear_entorno_empresa_ve(contabilidad_activa=False)
        empresa_b, _, _, _, _, _ = _crear_entorno_empresa_ve(contabilidad_activa=False)

        suc_a = Sucursal.objects.create(id_empresa=empresa_a, nombre="Suc A", codigo_sucursal="SA-99")
        suc_b = Sucursal.objects.create(id_empresa=empresa_b, nombre="Suc B", codigo_sucursal="SB-99")
        cto_a = Contacto.objects.create(
            id_empresa=empresa_a,
            nombre="Tercero A",
            rif="J-00002967-9",
            es_cliente=True,
            es_proveedor=True,
            tipo_contribuyente="ESPECIAL",
        )
        cto_a2 = Contacto.objects.create(
            id_empresa=empresa_a,
            nombre="Tercero A2 Ordinario",
            rif="J-11111111-8",
            es_cliente=True,
            es_proveedor=True,
        )
        cto_b = Contacto.objects.create(
            id_empresa=empresa_b,
            nombre="Tercero B",
            rif="J-00002967-9",
            es_cliente=True,
            es_proveedor=True,
        )
        cli_a = Cliente.objects.create(
            id_empresa=empresa_a, contacto=cto_a, razon_social="Tercero A", rif="J-00002967-9"
        )
        cli_a_ord = Cliente.objects.create(
            id_empresa=empresa_a, contacto=cto_a2, razon_social="Tercero A2", rif="J-11111111-8"
        )
        cli_b = Cliente.objects.create(
            id_empresa=empresa_b, contacto=cto_b, razon_social="Tercero B", rif="J-00002967-9"
        )
        prov_a = Proveedor.objects.create(
            id_empresa=empresa_a, contacto=cto_a, razon_social="Prov A", rif="J-00002967-9"
        )
        prov_a2 = Proveedor.objects.create(
            id_empresa=empresa_a, contacto=cto_a2, razon_social="Prov A2", rif="J-11111111-8"
        )
        prov_b = Proveedor.objects.create(
            id_empresa=empresa_b, contacto=cto_b, razon_social="Prov B", rif="J-00002967-9"
        )

        fc_a = FacturaCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov_a,
            numero_factura="FCA-G01",
            numero_control="00-701",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("50.00"),
        )
        fc_a2 = FacturaCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov_a2,
            numero_factura="FCA-G02",
            numero_control="00-702",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("50.00"),
        )
        fc_b = FacturaCompra.objects.create(
            id_empresa=empresa_b,
            id_proveedor=prov_b,
            numero_factura="FCB-G01",
            numero_control="00-703",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("50.00"),
        )
        fv_a = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_factura="FVA-G01",
            numero_control="00-801",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            estado="EMITIDA",
        )
        fv_a2 = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a_ord,
            numero_factura="FVA-G02",
            numero_control="00-802",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            estado="EMITIDA",
        )
        fv_b = FacturaFiscal.objects.create(
            id_empresa=empresa_b,
            id_cliente=cli_b,
            numero_factura="FVB-G01",
            numero_control="00-803",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            estado="EMITIDA",
        )

        # 1. clean() individual cross-tenant checks en modelos fiscales y FacturaFiscal
        act_a = ActividadEconomicaMunicipal.objects.create(
            id_empresa=empresa_a,
            id_sucursal=suc_a,
            municipio="Chacao",
            codigo="2.99",
            nombre="Serv",
            alicuota=Decimal("1.5"),
        )
        for kwargs_muni in (
            {"contacto": cto_b},
            {"id_sucursal": suc_b},
            {"id_factura_compra": fc_b},
            {"id_factura_venta": fv_b},
        ):
            cm = ComprobanteRetencionMunicipal(
                id_empresa=empresa_a,
                actividad_economica=act_a,
                numero_comprobante="20261288888888",
                fecha_emision=date(2026, 12, 5),
                periodo_fiscal="202612",
                municipio="Chacao",
                tercero_nombre="X",
                tercero_rif="J-00002967-9",
                numero_factura_origen="F1",
                base_imponible_ves=Decimal("100"),
                alicuota_aplicada=Decimal("1.5"),
                monto_retenido_ves=Decimal("1.5"),
                **kwargs_muni,
            )
            with pytest.raises(DjangoValidationError):
                cm.clean()

        comp_iva_b = emitir_retencion_iva(
            empresa=empresa_b,
            contacto=cto_b,
            fecha_emision=date(2026, 12, 5),
            numero_documento="FB-1",
            base_imponible=Decimal("100.00"),
            porcentaje_retencion=Decimal("75.00"),
        )
        comp_iva_a = emitir_retencion_iva(
            empresa=empresa_a,
            contacto=cto_a,
            fecha_emision=date(2026, 12, 5),
            numero_documento="FA-1",
            base_imponible=Decimal("100.00"),
            porcentaje_retencion=Decimal("75.00"),
        )
        for kwargs_lin in (
            {"comprobante": comp_iva_b},
            {"comprobante": comp_iva_a, "factura_compra": fc_b},
            {"comprobante": comp_iva_a, "factura_venta": fv_b},
        ):
            lin_bad = LineaComprobanteRetencionIVA(
                id_empresa=empresa_a,
                numero_documento="DOC-X",
                monto_total_documento=Decimal("116"),
                base_imponible=Decimal("100"),
                monto_iva=Decimal("16"),
                monto_retenido=Decimal("12"),
                **kwargs_lin,
            )
            with pytest.raises(DjangoValidationError):
                lin_bad.clean()

        from apps.ventas.models import DetalleNotaCreditoFiscal

        ped_b = Pedido.objects.create(
            id_empresa=empresa_b, id_cliente=cli_b, numero_pedido="PED-XB", fecha_pedido=date(2026, 12, 5)
        )
        nc_dummy = NotaCreditoFiscal.objects.create(
            id_empresa=empresa_a,
            id_factura_origen=fv_a,
            id_cliente=cli_a,
            numero_nota_credito="NC-STR-01",
            numero_control="00-9998",
            fecha_emision=date(2026, 12, 5),
            motivo="DIFERENCIA_CAMBIARIA",
            base_imponible=Decimal("10.00"),
            monto_iva=Decimal("1.60"),
            monto_total=Decimal("11.60"),
            id_moneda=ves,
            estado="BORRADOR",
        )
        det_nc_str = DetalleNotaCreditoFiscal.objects.create(
            id_nota_credito_fiscal=nc_dummy,
            id_producto=None,
            descripcion="Ajuste Cambiario Art. 25",
            cantidad=Decimal("1"),
            precio_unitario=Decimal("10.00"),
            subtotal=Decimal("10.00"),
            monto_impuesto=Decimal("1.60"),
            total_linea=Decimal("11.60"),
        )
        assert "Ajuste Cambiario Art. 25" in str(det_nc_str)

        # 2. Views SENIAT: filtros, validaciones 400, IntegrityError -> 400 y exportación quincenal
        assert client_a.get("/api/fiscal/retenciones-iva/?quincena=9").status_code == 400
        assert client_a.get("/api/fiscal/retenciones-iva/?quincena=1").status_code == 200
        assert client_a.post("/api/fiscal/retenciones-iva/emitir/", ["bad"], format="json").status_code == 400
        assert client_a.post("/api/fiscal/retenciones-iva/emitir-agrupado/", ["bad"], format="json").status_code == 400
        assert (
            client_a.post(
                "/api/fiscal/retenciones-iva/emitir-agrupado/",
                {
                    "contacto": str(uuid.uuid4()),
                    "lineas": [{"numero_documento": "F1", "base_imponible": "100.00"}],
                },
                format="json",
            ).status_code
            == 400
        )
        assert client_a.get("/api/fiscal/retenciones-iva/exportar-txt/?periodo=202612&quincena=9").status_code == 400
        assert client_a.get("/api/fiscal/retenciones-iva/exportar-txt/?periodo=BAD").status_code == 400
        r_txt_q1 = client_a.get("/api/fiscal/retenciones-iva/exportar-txt/?periodo=202612&quincena=1")
        assert r_txt_q1.status_code == 200 and "_Q1.txt" in r_txt_q1["Content-Disposition"]

        assert (
            client_a.get(f"/api/fiscal/actividades-municipales/?municipio=Chacao&id_sucursal={suc_a.pk}").status_code
            == 200
        )
        assert (
            client_a.post(
                "/api/fiscal/actividades-municipales/",
                {"municipio": "Chacao", "codigo": "2.99", "nombre": "Dup", "alicuota": "1.0"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/fiscal/actividades-municipales/",
                {
                    "municipio": "Chacao",
                    "codigo": "3.55",
                    "nombre": "CrossSuc",
                    "alicuota": "1.0",
                    "id_sucursal": str(suc_b.pk),
                },
                format="json",
            ).status_code
            == 400
        )
        act_a_2 = ActividadEconomicaMunicipal.objects.create(
            id_empresa=empresa_a, municipio="Chacao", codigo="2.98", nombre="Otra", alicuota=Decimal("1.0")
        )
        assert (
            client_a.patch(
                f"/api/fiscal/actividades-municipales/{act_a_2.pk}/",
                {"codigo": "2.99"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post("/api/fiscal/actividades-municipales/cargar-catalogo/", ["bad"], format="json").status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/fiscal/actividades-municipales/cargar-catalogo/",
                {"id_sucursal": str(uuid.uuid4())},
                format="json",
            ).status_code
            == 400
        )

        assert (
            client_a.get(
                "/api/fiscal/retenciones-municipales/?periodo=202612&estado=EMITIDO&tipo_operacion=COMPRA&municipio=Chacao"
            ).status_code
            == 200
        )
        assert (
            client_a.post("/api/fiscal/retenciones-municipales/registrar/", ["bad"], format="json").status_code == 400
        )
        for bad_payload in (
            {"actividad_economica": str(uuid.uuid4()), "base_imponible_ves": "100"},
            {"actividad_economica": str(act_a.pk), "id_sucursal": str(uuid.uuid4()), "base_imponible_ves": "100"},
            {"actividad_economica": str(act_a.pk), "contacto": str(uuid.uuid4()), "base_imponible_ves": "100"},
            {
                "actividad_economica": str(act_a.pk),
                "id_factura_compra": str(uuid.uuid4()),
                "base_imponible_ves": "100",
            },
            {
                "actividad_economica": str(act_a.pk),
                "tipo_operacion": "VENTA",
                "id_factura_venta": str(uuid.uuid4()),
                "base_imponible_ves": "100",
            },
        ):
            assert client_a.post("/api/fiscal/retenciones-municipales/", bad_payload, format="json").status_code == 400
        assert client_a.get("/api/fiscal/retenciones-municipales/exportar-txt/?periodo=BAD").status_code == 400
        assert (
            client_a.get("/api/fiscal/retenciones-municipales/exportar-txt/?periodo=202612&formato=XML").status_code
            == 400
        )

        # 3. Guardas de dominio en services_retenciones_municipales y services_retenciones
        act_inactiva = ActividadEconomicaMunicipal.objects.create(
            id_empresa=empresa_a,
            municipio="Chacao",
            codigo="9.99",
            nombre="Inac",
            alicuota=Decimal("1.0"),
            activo=False,
        )
        for bad_call in (
            {"actividad_economica": act_inactiva, "base_imponible_ves": Decimal("100")},
            {"actividad_economica": act_a, "id_sucursal": suc_b, "base_imponible_ves": Decimal("100")},
            {"actividad_economica": act_a, "contacto": cto_b, "base_imponible_ves": Decimal("100")},
            {"actividad_economica": act_a, "id_factura_compra": fc_b, "base_imponible_ves": Decimal("100")},
            {
                "actividad_economica": act_a,
                "tipo_operacion": "VENTA",
                "id_factura_venta": fv_b,
                "base_imponible_ves": Decimal("100"),
            },
            {"actividad_economica": act_a, "tipo_operacion": "INVALIDO", "base_imponible_ves": Decimal("100")},
            {
                "actividad_economica": act_a,
                "tipo_operacion": "COMPRA",
                "id_factura_venta": fv_a,
                "base_imponible_ves": Decimal("100"),
            },
            {
                "actividad_economica": act_a,
                "tipo_operacion": "VENTA",
                "id_factura_compra": fc_a,
                "base_imponible_ves": Decimal("100"),
            },
            {"actividad_economica": act_a, "base_imponible_ves": Decimal("100")},  # falta tercero
            {"actividad_economica": act_a, "contacto": cto_a, "base_imponible_ves": Decimal("100")},  # falta nro fac
            {"actividad_economica": act_a, "contacto": cto_a, "numero_factura_origen": "F1"},  # falta base
            {
                "actividad_economica": act_a,
                "contacto": cto_a,
                "numero_factura_origen": "F1",
                "base_imponible_ves": Decimal("0"),
            },
            {
                "actividad_economica": act_a,
                "contacto": cto_a,
                "numero_factura_origen": "F1",
                "base_imponible_ves": Decimal("100"),
                "tasa_cambio": Decimal("-1"),
            },
            {
                "actividad_economica": act_a,
                "contacto": cto_a,
                "numero_factura_origen": "F1",
                "base_imponible_ves": Decimal("100"),
                "alicuota": Decimal("120"),
            },
            {
                "actividad_economica": act_a,
                "contacto": cto_a,
                "numero_factura_origen": "F1",
                "base_imponible_ves": Decimal("100"),
                "porcentaje_retencion": Decimal("120"),
            },
        ):
            with pytest.raises(RetencionFiscalError):
                registrar_retencion_municipal(empresa=empresa_a, fecha_emision=date(2026, 12, 5), **bad_call)

        c_num_dup = registrar_retencion_municipal(
            empresa=empresa_a,
            actividad_economica=act_a,
            fecha_emision=date(2026, 12, 5),
            contacto=cto_a,
            numero_factura_origen="F-DUP-1",
            base_imponible_ves=Decimal("1000.00"),
            numero_comprobante="20261200007777",
        )
        with pytest.raises(RetencionFiscalError):
            registrar_retencion_municipal(
                empresa=empresa_a,
                actividad_economica=act_a,
                fecha_emision=date(2026, 12, 5),
                contacto=cto_a,
                numero_factura_origen="F-DUP-2",
                base_imponible_ves=Decimal("1000.00"),
                numero_comprobante=c_num_dup.numero_comprobante,
            )

        for bad_agr in (
            {"contacto": cto_b, "lineas": [{"numero_documento": "F1", "base_imponible": "10"}]},
            {"contacto": cto_a, "lineas": []},
            {
                "contacto": cto_a,
                "tipo_operacion": "OTRO",
                "lineas": [{"numero_documento": "F1", "base_imponible": "10"}],
            },
            {"contacto": cto_a, "quincena": 9, "lineas": [{"numero_documento": "F1", "base_imponible": "10"}]},
            {
                "contacto": cto_a,
                "porcentaje_retencion": Decimal("150"),
                "lineas": [{"numero_documento": "F1", "base_imponible": "10"}],
            },
            {
                "contacto": cto_a,
                "numero_comprobante": comp_iva_a.numero_comprobante,
                "lineas": [{"numero_documento": "F1", "base_imponible": "10"}],
            },
            {"contacto": cto_a, "lineas": ["no-dict"]},
            {
                "contacto": cto_a,
                "tipo_operacion": "VENTA",
                "lineas": [{"factura_compra": fc_a, "base_imponible": "10"}],
            },
            {"contacto": cto_a, "lineas": [{"factura_compra": uuid.uuid4(), "base_imponible": "10"}]},
            {"contacto": cto_a, "lineas": [{"factura_compra": fc_a2, "base_imponible": "10"}]},
            {
                "contacto": cto_a,
                "tipo_operacion": "COMPRA",
                "lineas": [{"factura_venta": fv_a, "base_imponible": "10"}],
            },
            {
                "contacto": cto_a,
                "tipo_operacion": "VENTA",
                "lineas": [{"factura_venta": uuid.uuid4(), "base_imponible": "10"}],
            },
            {
                "contacto": cto_a,
                "tipo_operacion": "VENTA",
                "lineas": [{"factura_venta": fv_a2, "base_imponible": "10"}],
            },
            {"contacto": cto_a, "lineas": [{"base_imponible": "10"}]},  # sin numero_documento
            {
                "contacto": cto_a,
                "lineas": [{"numero_documento": "F1", "tipo_transaccion": "99", "base_imponible": "10"}],
            },
            {"contacto": cto_a, "lineas": [{"numero_documento": "F1", "base_imponible": "-10"}]},
            {
                "contacto": cto_a,
                "lineas": [
                    {"numero_documento": "F1", "base_imponible": "10", "alicuota_iva": "16"},
                    {"numero_documento": "F1", "base_imponible": "20", "alicuota_iva": "16"},
                ],
            },
            {
                "contacto": cto_a,
                "lineas": [{"numero_documento": "F1", "base_imponible": "10", "porcentaje_retencion": "150"}],
            },
        ):
            with pytest.raises(RetencionFiscalError):
                registrar_comprobante_iva_agrupado(empresa=empresa_a, fecha_emision=date(2026, 12, 5), **bad_agr)

        # Período fiscal cerrado bloquea municipal e IVA agrupado
        PeriodoFiscal.objects.create(id_empresa=empresa_a, año=2025, mes=1, cerrado=True)
        with pytest.raises(RetencionFiscalError):
            registrar_retencion_municipal(
                empresa=empresa_a,
                actividad_economica=act_a,
                fecha_emision=date(2025, 1, 10),
                contacto=cto_a,
                numero_factura_origen="F-CERR",
                base_imponible_ves=Decimal("100.00"),
            )
        with pytest.raises(RetencionFiscalError):
            registrar_comprobante_iva_agrupado(
                empresa=empresa_a,
                contacto=cto_a,
                fecha_emision=date(2025, 1, 10),
                lineas=[{"numero_documento": "F-CERR", "base_imponible": "100.00"}],
            )
        PeriodoFiscal.objects.filter(id_empresa=empresa_a, año=2025, mes=1).delete()

        # 4. Finanzas views / serializers / services_operacion_ve / services_conciliacion_pagos
        metodo_pub = MetodoPago.objects.create(nombre_metodo="PM Guardas", tipo_metodo="ELECTRONICO", es_publico=True)
        pago_ves = Pago.objects.create(
            id_empresa=empresa_a,
            id_contacto=cto_a,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            fecha_pago=timezone.now(),
            monto=Decimal("10000.0000"),
            id_moneda=ves,
            tasa=Decimal("55.0000"),
            id_metodo_pago=metodo_pub,
            referencia="PAG-GUARD-01",
        )
        assert (
            client_a.post(
                f"/api/finanzas/pagos/{pago_ves.pk}/liquidar-diferencial-fiscal/", ["bad"], format="json"
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/finanzas/pagos/{pago_ves.pk}/liquidar-diferencial-fiscal/", {}, format="json"
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/finanzas/pagos/{pago_ves.pk}/liquidar-diferencial-fiscal/",
                {"factura": str(uuid.uuid4())},
                format="json",
            ).status_code
            == 404
        )
        assert (
            client_a.post(
                f"/api/finanzas/pagos/{pago_ves.pk}/liquidar-diferencial-fiscal/",
                {"cuenta_por_cobrar": 999999999},
                format="json",
            ).status_code
            == 404
        )
        assert client_a.post("/api/finanzas/pagos/registrar-con-igtf/", ["bad"], format="json").status_code == 400
        assert (
            client_a.post(
                "/api/finanzas/pagos/registrar-con-igtf/",
                {
                    "id_contacto": str(cto_a.pk),
                    "monto_principal_divisa": "10.00",
                    "id_moneda": str(usd.pk),
                    "id_metodo_pago": str(metodo_pub.pk),
                    "referencia": "BAD\x00REF",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/finanzas/pagos/registrar-con-igtf/",
                {
                    "id_empresa": str(uuid.uuid4()),
                    "id_contacto": str(cto_a.pk),
                    "monto_principal_divisa": "10.00",
                    "id_moneda": str(usd.pk),
                    "id_metodo_pago": str(metodo_pub.pk),
                },
                format="json",
            ).status_code
            == 404
        )
        assert (
            client_a.post(
                "/api/finanzas/pagos/registrar-con-igtf/",
                {
                    "id_contacto": str(uuid.uuid4()),
                    "monto_principal_divisa": "10.00",
                    "id_moneda": str(usd.pk),
                    "id_metodo_pago": str(metodo_pub.pk),
                },
                format="json",
            ).status_code
            == 404
        )
        assert (
            client_a.post(
                "/api/finanzas/pagos/registrar-con-igtf/",
                {
                    "id_contacto": str(cto_a.pk),
                    "monto_principal_divisa": "10.00",
                    "id_moneda": str(uuid.uuid4()),
                    "id_metodo_pago": str(metodo_pub.pk),
                },
                format="json",
            ).status_code
            == 400
        )

        # Liquidación parcial y con sobrepago en VES + guardas de liquidar_cobro_ves_con_diferencial_fiscal
        res_parcial = liquidar_cobro_ves_con_diferencial_fiscal(
            pago=pago_ves,
            factura=fv_a,
            tasa_pago=Decimal("55.00"),
            monto_ves_aplicar=Decimal("3190.00"),  # 58 USD parciales de 116 USD
            generar_asiento=False,
        )
        assert res_parcial["cuenta_por_cobrar"].estado == "parcial"
        # Resto con pago excedente (ves_candidato > ves_requerido_total)
        res_resto = liquidar_cobro_ves_con_diferencial_fiscal(
            pago=pago_ves,
            factura=fv_a,
            tasa_pago=Decimal("55.00"),
            generar_asiento=False,
        )
        assert res_resto["cuenta_por_cobrar"].estado == "pagada"

        pago_egr = Pago.objects.create(
            id_empresa=empresa_a,
            tipo_operacion="EGRESO",
            tipo_documento="FACTURA_COMPRA",
            fecha_pago=timezone.now(),
            monto=Decimal("100.00"),
            id_moneda=ves,
            tasa=Decimal("50.00"),
            id_metodo_pago=metodo_pub,
        )
        pago_usd_err = Pago.objects.create(
            id_empresa=empresa_a,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            fecha_pago=timezone.now(),
            monto=Decimal("100.00"),
            id_moneda=usd,
            tasa=Decimal("50.00"),
            id_metodo_pago=metodo_pub,
        )
        cxc_b = CuentaPorCobrar.objects.create(
            empresa=empresa_b,
            cliente=cli_b,
            monto=Decimal("100.00"),
            id_moneda=usd,
            fecha_emision=date(2026, 12, 5),
            fecha_vencimiento=date(2026, 12, 20),
        )
        cxc_sin_fac = CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli_a,
            monto=Decimal("100.00"),
            id_moneda=usd,
            fecha_emision=date(2026, 12, 5),
            fecha_vencimiento=date(2026, 12, 20),
        )
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(pago=pago_egr, factura=fv_a2)
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(pago=pago_usd_err, factura=fv_a2)
        with pytest.raises(ConciliacionTenantError):
            liquidar_cobro_ves_con_diferencial_fiscal(pago=pago_ves, cuenta_por_cobrar=cxc_b)
        with pytest.raises(ConciliacionTenantError):
            liquidar_cobro_ves_con_diferencial_fiscal(pago=pago_ves, factura=fv_b)
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(pago=pago_ves, cuenta_por_cobrar=cxc_sin_fac)
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(pago=pago_ves, factura=fv_a)  # ya PAGADA
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(pago=pago_ves, factura=fv_a2)  # contacto distinto
        pago_ves_a2 = Pago.objects.create(
            id_empresa=empresa_a,
            id_contacto=cto_a2,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            fecha_pago=timezone.now(),
            monto=Decimal("100.00"),
            id_moneda=ves,
            tasa=Decimal("50.00"),
            id_metodo_pago=metodo_pub,
        )
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(
                pago=pago_ves_a2, factura=fv_a2, monto_ves_aplicar=Decimal("999.00")
            )

        # registrar_cobro_con_modo_igtf guardas + vínculo directo con factura_venta y tasa automática BCV
        TasaCambio.objects.update_or_create(
            id_empresa=None,
            id_moneda_origen=usd,
            id_moneda_destino=ves,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=timezone.localdate(),
            defaults={"valor_tasa": Decimal("50.00000000")},
        )
        with pytest.raises(ConciliacionTenantError):
            registrar_cobro_con_modo_igtf(
                empresa=empresa_a,
                contacto=cto_b,
                monto_principal_divisa=Decimal("10"),
                moneda_divisa=usd,
                metodo_pago_divisa=metodo_pub,
            )
        with pytest.raises(ConciliacionPagoError):
            registrar_cobro_con_modo_igtf(
                empresa=empresa_a,
                contacto=cto_a,
                monto_principal_divisa=Decimal("10"),
                moneda_divisa=ves,
                metodo_pago_divisa=metodo_pub,
            )
        with pytest.raises(ConciliacionPagoError):
            registrar_cobro_con_modo_igtf(
                empresa=empresa_a,
                contacto=cto_a,
                monto_principal_divisa=Decimal("10"),
                moneda_divisa=usd,
                metodo_pago_divisa=metodo_pub,
                modo_igtf="MODO_X",
            )
        with pytest.raises(ConciliacionPagoError):
            registrar_cobro_con_modo_igtf(
                empresa=empresa_a,
                contacto=cto_a,
                monto_principal_divisa=Decimal("10"),
                moneda_divisa=usd,
                metodo_pago_divisa=metodo_pub,
                modo_igtf="METODO_ALTERNO_VES",
            )
        res_igtf_fv = registrar_cobro_con_modo_igtf(
            empresa=empresa_a,
            contacto=cto_a2,
            monto_principal_divisa=Decimal("50.00"),
            moneda_divisa=usd,
            metodo_pago_divisa=metodo_pub,
            modo_igtf="MISMO_METODO",
            factura_venta=fv_a2,
            generar_asiento=False,
        )
        assert len(res_igtf_fv["asignaciones"]) == 1

        # _resolver_contacto_documento ramas contacto:<id> en services_conciliacion_pagos
        cto_inac = Contacto.objects.create(id_empresa=empresa_a, nombre="Inac", activo=False)
        for ext_id, exc_cls in (
            ("contacto:no-es-uuid", ConciliacionPagoError),
            (f"contacto:{uuid.uuid4()}", ConciliacionPagoError),
            (f"contacto:{cto_b.pk}", ConciliacionTenantError),
            (f"contacto:{cto_inac.pk}", ConciliacionPagoError),
        ):
            cxc_tmp = CuentaPorCobrar(empresa=empresa_a, cliente_externo_id=ext_id, monto=Decimal("10"))
            with pytest.raises(exc_cls):
                _resolver_contacto_documento(empresa_a, cxc_tmp)

        # 5. Ramas de CuentaPorCobrar.retencion_iva_esperada
        cxc_ord = CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli_a_ord,
            monto=Decimal("100.00"),
            id_moneda=usd,
            fecha_emision=date(2026, 12, 5),
            fecha_vencimiento=date(2026, 12, 20),
            documento_json={"porcentaje_retencion_iva": "invalido"},
        )
        assert cxc_ord.retencion_iva_esperada == Decimal("0.00")

        fv_ves = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_factura="FVA-VES-01",
            numero_control="00-850",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("5000.00"),
            monto_iva=Decimal("800.00"),
            monto_total=Decimal("5800.00"),
            id_moneda=ves,
            tasa_cambio=Decimal("50.0000"),
            estado="EMITIDA",
        )
        cxc_usd_fac_ves = CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli_a,
            id_moneda=usd,
            monto=Decimal("116.00"),
            fecha_emision=date(2026, 12, 5),
            fecha_vencimiento=date(2026, 12, 20),
            documento_json={"id_factura": str(fv_ves.pk)},
        )
        # 800 Bs / 50 = 16 USD * 75% = 12.00 USD
        assert cxc_usd_fac_ves.retencion_iva_esperada == Decimal("12.00")

        cxc_bad_iva = CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli_a,
            id_moneda=usd,
            monto=Decimal("116.00"),
            fecha_emision=date(2026, 12, 5),
            fecha_vencimiento=date(2026, 12, 20),
            documento_json={"monto_iva": "malo"},
        )
        assert cxc_bad_iva.retencion_iva_esperada == Decimal("0.00")

        # 6. Ventas views/services/serializers y services_tasas HTTP/moneda ramas restantes
        assert _prorratear_descuento_lotes([], Decimal("10")) == []
        assert _prorratear_descuento_lotes([[{"subtotal": "0"}]], Decimal("10")) == [Decimal("0.00")]
        _limpiar_cxcs_preliminares_sin_abonos(empresa_a)

        prod_a = _crear_producto_base(empresa_a, usd, sku="G-01", precio="10.00")
        fv_borr = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_factura="FV-BORR-G1",
            numero_control="00-899",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("10.00"),
            monto_iva=Decimal("1.60"),
            monto_total=Decimal("11.60"),
            id_moneda=usd,
            estado="BORRADOR",
        )
        assert (
            client_a.patch(
                f"/api/ventas/facturas-fiscales/{fv_borr.pk}/",
                {"id_pedido_origen": str(ped_b.pk)},
                format="json",
            ).status_code
            == 400
        )

        ped_a = Pedido.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_pedido="PED-GA",
            fecha_pedido=date(2026, 12, 5),
            estado="APROBADO",
        )
        DetallePedido.objects.create(
            id_pedido=ped_a,
            id_producto=prod_a,
            cantidad=Decimal("1"),
            precio_unitario=Decimal("10"),
            subtotal=Decimal("10"),
        )
        for bad_split in (
            {"max_lineas": True},
            {"max_lineas": "abc"},
            {"id_moneda": 123},
            {"id_moneda": "MONEDA_NO_EXISTE"},
            {"tasa_cambio": True},
            {"tasa_cambio": "abc"},
        ):
            assert (
                client_a.post(
                    f"/api/ventas/pedidos/{ped_a.pk}/facturar-con-split/", bad_split, format="json"
                ).status_code
                == 400
            )

        # services_tasas: fechas inválidas en HTML, domingo en fecha_valor_publicada, _http_get_json y _asegurar_moneda_global
        assert (
            extraer_tasas_y_fecha_valor_html_bcv(
                '<span class="date-display-single" content="fecha-mala"></span><div>Fecha Valor: 99/99/2026</div>'
            )["fecha_valor"]
            is None
        )
        assert resolver_fecha_valor_bcv(date(2026, 12, 11), date(2026, 12, 13)) == date(2026, 12, 14)

        class _FakeResp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with (
            patch("apps.finanzas.services_tasas.validar_url_externa_segura", side_effect=lambda u, **kw: u),
            patch(
                "apps.finanzas.services_tasas.abrir_url_sin_redirects",
                side_effect=lambda *_a, **_kw: _FakeResp(b'{"rates": {"EUR": 0.92}}'),
            ),
        ):
            assert _http_get_json("https://open.er-api.com/v6/latest/USD")["rates"]["EUR"] == 0.92

        with (
            patch("apps.finanzas.services_tasas.validar_url_externa_segura", side_effect=lambda u, **kw: u),
            patch(
                "apps.finanzas.services_tasas.abrir_url_sin_redirects",
                side_effect=lambda *_a, **_kw: _FakeResp(b"[1, 2, 3]"),
            ),
            pytest.raises(SincronizacionBCVError),
        ):
            _http_get_json("https://open.er-api.com/v6/latest/USD")

        mon_gbp = _asegurar_moneda_global("GBP", "Libra Esterlina", "£")
        assert mon_gbp.codigo_iso == "GBP"

        # 7. Cobertura adicional de ramas de serializers, vistas y servicios para >=97% diff-cover
        from apps.finanzas.serializers import PagoSerializer
        from apps.finanzas.serializers_conciliacion_pagos import ConciliarDocumentosInputSerializer
        from apps.fiscal.serializers_seniat import ActividadEconomicaMunicipalSerializer

        ps = PagoSerializer()
        assert ps.validate_referencia_secundaria("  REF-OK  ") == "REF-OK"
        with pytest.raises(Exception):
            ps.validate_referencia_secundaria("A\x00B")

        cds = ConciliarDocumentosInputSerializer()
        assert cds.validate_descripcion("  ok ") == "ok"
        with pytest.raises(Exception):
            cds.validate_descripcion("x\x00y")

        ser_act_blank = ActividadEconomicaMunicipalSerializer(
            data={"municipio": "   ", "codigo": "   ", "nombre": "   ", "alicuota": "1.0"}
        )
        assert not ser_act_blank.is_valid()
        assert {"municipio", "codigo", "nombre"} <= set(ser_act_blank.errors.keys())

        # sincronizar-bcv ramas de error en finanzas/views.py y services_tasas.py
        user_a.es_superusuario_omni = True
        user_a.save(update_fields=["es_superusuario_omni"])
        assert (
            client_a.post(
                "/api/finanzas/tasas-cambio/sincronizar-bcv/", {"fecha_sync": 123}, format="json"
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/finanzas/tasas-cambio/sincronizar-bcv/", {"tasa_usd": "abc"}, format="json"
            ).status_code
            == 400
        )
        with patch(
            "apps.finanzas.services_tasas.sincronizar_tasas_bcv", side_effect=SincronizacionBCVError("fallo bcv")
        ):
            assert client_a.post("/api/finanzas/tasas-cambio/sincronizar-bcv/", {}, format="json").status_code == 400

        with pytest.raises(SincronizacionBCVError):
            calcular_eur_contingencia_art9(Decimal("50"), par_eur_usd=Decimal("-1"))
        with pytest.raises(SincronizacionBCVError):
            sincronizar_tasas_bcv(
                fecha_sync=date(2026, 12, 16),
                tasa_usd_override=Decimal("50"),
                tasa_eur_override=Decimal("-1"),
            )
        with patch("apps.finanzas.services_tasas.validar_url_externa_segura", side_effect=lambda u, **kw: u):
            res_html_directo = sincronizar_tasas_bcv(
                fecha_sync=date(2026, 12, 16),
                fetcher_html=lambda _u: '<div id="dolar"><strong>50,10</strong></div><div id="euro"><strong>54,20</strong></div>',
            )
            assert res_html_directo["fuente_usd"] == "BCV_HTML"
            with pytest.raises(SincronizacionBCVError):
                sincronizar_tasas_bcv(
                    fecha_sync=date(2026, 12, 16),
                    html_bcv_override="<html></html>",
                    fetcher_json=lambda _u: (_ for _ in ()).throw(RuntimeError("dolarapi down")),
                )

        # finanzas/views.py ramas de excepción en liquidar-diferencial-fiscal y registrar-con-igtf
        assert (
            client_a.post(
                f"/api/finanzas/pagos/{pago_egr.pk}/liquidar-diferencial-fiscal/",
                {"factura": str(fv_a2.pk)},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/finanzas/pagos/registrar-con-igtf/",
                {
                    "id_contacto": str(cto_a.pk),
                    "monto_principal_divisa": "10.00",
                    "id_moneda": str(ves.pk),
                    "id_metodo_pago": str(metodo_pub.pk),
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/finanzas/pagos/registrar-con-igtf/",
                {
                    "id_contacto": str(cto_a.pk),
                    "monto_principal_divisa": "10.00",
                    "id_moneda": str(mon_gbp.pk),
                    "id_metodo_pago": str(metodo_pub.pk),
                },
                format="json",
            ).status_code
            == 400
        )

        # services_operacion_ve: cxc con documento_json id_factura, factura discordante, cxc pagada, periodo cerrado, cxc en VES
        fv_ves_diff = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_factura="FVA-VES-DIFF",
            numero_control="00-860",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            estado="EMITIDA",
        )
        cxc_doc_json_ves = CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli_a,
            id_moneda=ves,
            monto=Decimal("5800.00"),
            fecha_emision=date(2026, 12, 5),
            fecha_vencimiento=date(2026, 12, 25),
            estado="pendiente",
            documento_json={"id_factura": str(fv_ves_diff.pk)},
        )
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(
                pago=pago_ves,
                cuenta_por_cobrar=cxc_doc_json_ves,
                factura=fv_a2,  # discordante
            )
        PeriodoFiscal.objects.create(
            id_empresa=empresa_a, año=timezone.localdate().year, mes=timezone.localdate().month, cerrado=True
        )
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(pago=pago_ves, cuenta_por_cobrar=cxc_doc_json_ves)
        PeriodoFiscal.objects.filter(
            id_empresa=empresa_a, año=timezone.localdate().year, mes=timezone.localdate().month
        ).delete()

        pago_ves_exacto = Pago.objects.create(
            id_empresa=empresa_a,
            id_contacto=cto_a,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            fecha_pago=timezone.now(),
            monto=Decimal("6380.0000"),
            id_moneda=ves,
            tasa=Decimal("55.0000"),
            id_metodo_pago=metodo_pub,
        )
        res_cxc_ves = liquidar_cobro_ves_con_diferencial_fiscal(
            pago=pago_ves_exacto,
            cuenta_por_cobrar=cxc_doc_json_ves,
            tasa_pago=Decimal("55.00"),
            generar_asiento=False,
        )
        assert res_cxc_ves["cuenta_por_cobrar"].estado == "pagada"
        # pago_ves_exacto ahora tiene saldo_disponible == 0 -> error saldo disponible
        fv_extra = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_factura="FVA-EXTRA-1",
            numero_control="00-861",
            fecha_emision=date(2026, 12, 5),
            base_imponible=Decimal("10.00"),
            monto_iva=Decimal("0.00"),
            monto_total=Decimal("10.00"),
            id_moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            estado="EMITIDA",
        )
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(pago=pago_ves_exacto, factura=fv_extra)

        cxc_pagada_err = CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli_a,
            id_factura_fiscal=fv_extra,
            id_moneda=usd,
            monto=Decimal("10.00"),
            fecha_emision=date(2026, 12, 5),
            fecha_vencimiento=date(2026, 12, 25),
            estado="pagada",
        )
        with pytest.raises(ConciliacionPagoError):
            liquidar_cobro_ves_con_diferencial_fiscal(pago=pago_ves, cuenta_por_cobrar=cxc_pagada_err)

        # services_retenciones: anular_retencion_iva agrupada ya anulada + periodo cerrado + quincena inválida en TXT
        comp_agr_ok = registrar_comprobante_iva_agrupado(
            empresa=empresa_a,
            contacto=cto_a,
            fecha_emision=date(2026, 12, 6),
            lineas=[{"numero_documento": "FAC-ANUL-G1", "base_imponible": "100.00"}],
        )
        PeriodoFiscal.objects.create(id_empresa=empresa_a, año=2026, mes=12, cerrado=True)
        with pytest.raises(RetencionFiscalError):
            anular_retencion_iva(comp_agr_ok, usuario=user_a)
        PeriodoFiscal.objects.filter(id_empresa=empresa_a, año=2026, mes=12).delete()
        anular_retencion_iva(comp_agr_ok, usuario=user_a)
        with pytest.raises(RetencionFiscalError):
            anular_retencion_iva(comp_agr_ok, usuario=user_a)
        with pytest.raises(RetencionFiscalError):
            generar_txt_retenciones_iva_seniat(empresa_a, "202612", quincena=9)

        # ventas/services.py: pedido cancelado, pedido vacío, max_lineas_override<=0 y limpieza CxC preliminar
        ped_canc = Pedido.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_pedido="PED-CANC",
            fecha_pedido=date(2026, 12, 5),
            estado="CANCELADO",
        )
        with pytest.raises(VentaError):
            emitir_facturas_desde_pedido_con_split(ped_canc)

        ped_vacio = Pedido.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_pedido="PED-VAC",
            fecha_pedido=date(2026, 12, 5),
            estado="APROBADO",
        )
        with pytest.raises(VentaError):
            emitir_facturas_desde_pedido_con_split(ped_vacio)
        with pytest.raises(VentaError):
            emitir_facturas_desde_pedido_con_split(ped_a, max_lineas_override=0)

        CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli_a,
            id_moneda=usd,
            monto=Decimal("10.00"),
            fecha_emision=date(2026, 12, 5),
            fecha_vencimiento=date(2026, 12, 25),
            documento_json={"id_pedido": str(ped_a.pk)},
        )
        res_ped_a = emitir_facturas_desde_pedido_con_split(
            ped_a, moneda=usd, tasa_cambio=Decimal("50.00"), max_lineas_override=2
        )
        assert len(res_ped_a) == 1

        # 8. Ramas directas de helpers contables/fiscales/serializers para superar 97%+
        from apps.finanzas.services_operacion_ve import (
            _contabilizar_documento_diferencial,
            _contabilizar_redondeo_centimos,
            _normalizar_alicuota_ve,
        )
        from apps.fiscal.services_retenciones_municipales import (
            _monto_en_moneda_base_empresa,
            _resolver_tasa_usd_ves_referencia,
        )
        from apps.ventas.serializers import FacturaFiscalSerializer, NotaVentaSerializer

        assert _normalizar_alicuota_ve(Decimal("100"), Decimal("12")) == Decimal("12.00")
        assert desglosar_diferencial_iva_proporcional(fv_extra, Decimal("50.00"))["iva_total"] == Decimal("0.00")
        assert (
            _contabilizar_redondeo_centimos(
                empresa=empresa_a,
                pago=pago_ves,
                diff_ves=Decimal("0.00"),
                tasa_pago=Decimal("50"),
                fecha_asiento=date(2026, 12, 5),
            )
            is None
        )
        assert (
            _contabilizar_redondeo_centimos(
                empresa=empresa_a,
                pago=pago_ves,
                diff_ves=Decimal("0.03"),
                tasa_pago=Decimal("50"),
                fecha_asiento=date(2026, 12, 5),
            )
            is None
        )
        assert (
            _contabilizar_documento_diferencial(
                empresa=empresa_a,
                documento=nc_dummy,
                es_nota_debito=False,
                base_ves=Decimal("10.00"),
                iva_ves=Decimal("1.60"),
                tasa_pago=Decimal("50.00"),
                fecha_asiento=date(2026, 12, 5),
            )
            is None
        )

        assert _resolver_tasa_usd_ves_referencia(empresa_a, date(2026, 12, 5), Decimal("45.00"), "VES") == Decimal(
            "45.00"
        )
        assert _monto_en_moneda_base_empresa(empresa_a, Decimal("100.00"), Decimal("0"), Decimal("50.00")) == Decimal(
            "2.00"
        )

        fc_sin_mon = FacturaCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov_a,
            numero_factura="FCA-SINMON",
            numero_control="00-790",
            fecha_emision=date(2026, 12, 5),
            id_moneda=None,
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
        )
        comp_fc_sin_mon = registrar_retencion_municipal(
            empresa=empresa_a,
            actividad_economica=act_a,
            fecha_emision=date(2026, 12, 5),
            tipo_operacion="COMPRA",
            id_factura_compra=fc_sin_mon,
            tasa_cambio=Decimal("50.00"),
        )
        assert comp_fc_sin_mon.contacto == cto_a

        PeriodoFiscal.objects.create(id_empresa=empresa_a, año=2026, mes=12, cerrado=True)
        with pytest.raises(RetencionFiscalError):
            anular_retencion_municipal(comp_fc_sin_mon, usuario=user_a)
        PeriodoFiscal.objects.filter(id_empresa=empresa_a, año=2026, mes=12).delete()

        cxc_sin_iva_ni_fac = CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli_a,
            id_moneda=usd,
            monto=Decimal("100.00"),
            fecha_emision=date(2026, 12, 5),
            fecha_vencimiento=date(2026, 12, 25),
        )
        assert cxc_sin_iva_ni_fac.retencion_iva_esperada == Decimal("0.00")

        with pytest.raises(Exception):
            FacturaFiscalSerializer(instance=fv_borr).update(fv_borr, {"id_pedido_origen": ped_b})
        alm_g = Almacen.objects.create(id_empresa=empresa_a, nombre_almacen="Alm G", codigo_almacen="AG-01")
        nv_borr = NotaVenta.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_nota="NV-G-01",
            fecha_nota=date(2026, 12, 5),
            estado="BORRADOR",
            id_almacen_reserva=alm_g,
        )
        with pytest.raises(Exception):
            NotaVentaSerializer(instance=nv_borr).update(nv_borr, {"id_pedido_origen": ped_b})


# ══════════════════════════════════════════════════════════════════════════════
# 8. Remediación de Auditoría QA & Seguridad (P0-1..P0-3, P1-1..P1-4)
# ══════════════════════════════════════════════════════════════════════════════


class TestRemediacionQASeguridadOlaB:
    def test_p0_1_p0_2_rbac_fiscal_y_proteccion_tasas_globales_bcv(self):
        from apps.core.models import PoliticaAccesoRol, Roles, UsuarioRoles
        from tests.factories import UsuariosFactory

        empresa_a, user_admin, client_admin, usd, ves, _ = _crear_entorno_empresa_ve()
        cargar_catalogo_islr_seniat()
        concepto_islr = ConceptoRetencionISLR.objects.filter(tipo_persona_fiscal="PJDO", activo=True).first()
        assert concepto_islr is not None

        # [P0-1] Un administrador regular de tenant (sin es_superusuario_omni) NO puede mutar tasas globales BCV
        tasa_previa = TasaCambio.objects.get(
            id_empresa=None,
            id_moneda_origen=usd,
            id_moneda_destino=ves,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=timezone.localdate(),
        ).valor_tasa
        r_poison = client_admin.post(
            "/api/finanzas/tasas-cambio/sincronizar-bcv/",
            {"tasa_usd": "0.01", "tasa_eur": "0.01"},
            format="json",
        )
        assert r_poison.status_code == 403
        tasa_posterior = TasaCambio.objects.get(
            id_empresa=None,
            id_moneda_origen=usd,
            id_moneda_destino=ves,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=timezone.localdate(),
        ).valor_tasa
        assert tasa_posterior == tasa_previa

        # [P0-2] HasGranularAccess activo en ComprobanteRetencionIVAViewSet y ComprobanteRetencionISLRViewSet
        cto = Contacto.objects.create(
            id_empresa=empresa_a,
            nombre="Proveedor RBAC Fiscal CA",
            tipo_persona="JURIDICA",
            rif="J-00002967-9",
            es_proveedor=True,
        )
        comp_iva = emitir_retencion_iva(
            empresa=empresa_a,
            contacto=cto,
            fecha_emision=date(2026, 12, 10),
            numero_documento="FAC-RBAC-01",
            base_imponible=Decimal("100.00"),
            porcentaje_retencion=Decimal("75.00"),
            usuario=user_admin,
        )
        comp_islr = emitir_retencion_islr(
            empresa=empresa_a,
            contacto=cto,
            concepto=concepto_islr,
            fecha_emision=date(2026, 12, 10),
            numero_factura="FAC-RBAC-01",
            monto_operacion=Decimal("500.00"),
            omitir_exencion=True,
            usuario=user_admin,
        )

        user_lector = UsuariosFactory(is_staff=False, is_superuser=False, es_superusuario_omni=False)
        user_lector.empresas.add(empresa_a)
        rol_solo_lectura = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Auditor Fiscal Lectura")
        UsuarioRoles.objects.create(id_usuario=user_lector, id_rol=rol_solo_lectura)
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a, id_rol=rol_solo_lectura, modulo="fiscal", accion="VER", permitido=True
        )
        for accion_denegada in ("CREAR", "ANULAR", "EDITAR", "ELIMINAR"):
            PoliticaAccesoRol.objects.create(
                id_empresa=empresa_a,
                id_rol=rol_solo_lectura,
                modulo="fiscal",
                accion=accion_denegada,
                permitido=False,
            )

        client_lector = APIClient()
        client_lector.force_authenticate(user=user_lector)
        client_lector.credentials(HTTP_X_EMPRESA_ID=str(empresa_a.id_empresa))

        # VER permitido -> 200
        assert client_lector.get("/api/fiscal/retenciones-iva/").status_code == 200
        assert client_lector.get("/api/fiscal/retenciones-islr/").status_code == 200

        # CREAR y ANULAR denegados por PoliticaAccesoRol -> 403 Forbidden
        assert (
            client_lector.post(
                "/api/fiscal/retenciones-iva/emitir/",
                {"contacto": str(cto.pk), "numero_documento": "F-DENY", "base_imponible": "100.00"},
                format="json",
            ).status_code
            == 403
        )
        assert (
            client_lector.post(
                "/api/fiscal/retenciones-iva/emitir-agrupado/",
                {"contacto": str(cto.pk), "lineas": [{"numero_documento": "F-DENY", "base_imponible": "100.00"}]},
                format="json",
            ).status_code
            == 403
        )
        assert (
            client_lector.post(f"/api/fiscal/retenciones-iva/{comp_iva.pk}/anular/", {}, format="json").status_code
            == 403
        )
        assert (
            client_lector.post(
                "/api/fiscal/retenciones-islr/emitir/",
                {
                    "contacto": str(cto.pk),
                    "concepto": str(concepto_islr.pk),
                    "numero_factura": "F-DENY",
                    "monto_operacion": "500.00",
                },
                format="json",
            ).status_code
            == 403
        )
        assert (
            client_lector.post(f"/api/fiscal/retenciones-islr/{comp_islr.pk}/anular/", {}, format="json").status_code
            == 403
        )

        # Si también se deniega VER en fiscal -> 403 en GET
        PoliticaAccesoRol.objects.filter(
            id_empresa=empresa_a, id_rol=rol_solo_lectura, modulo="fiscal", accion="VER"
        ).update(permitido=False)
        assert client_lector.get("/api/fiscal/retenciones-iva/").status_code == 403
        assert client_lector.get("/api/fiscal/retenciones-islr/").status_code == 403

    def test_p0_3_igtf_abono_parcial_sin_saldo_fantasma_y_asiento_caja_banco(self):
        from apps.finanzas.services_conciliacion_pagos import saldo_a_favor_contacto, saldo_pendiente_documento

        empresa, user, client, usd, ves, _ = _crear_entorno_empresa_ve()
        prod = _crear_producto_base(empresa, usd, sku="P03-IGTF", precio="200.00")
        cto = Contacto.objects.create(
            id_empresa=empresa,
            nombre="Cliente Abono Parcial IGTF CA",
            tipo_persona="JURIDICA",
            rif="J-00002967-9",
            es_cliente=True,
        )
        cli = Cliente.objects.create(
            id_empresa=empresa,
            contacto=cto,
            razon_social="Cliente Abono Parcial IGTF CA",
            rif="J-00002967-9",
        )
        metodo_usd = MetodoPago.objects.create(
            nombre_metodo="Efectivo USD P03", tipo_metodo="EFECTIVO", es_publico=True
        )
        metodo_ves = MetodoPago.objects.create(
            nombre_metodo="Pago Móvil P03", tipo_metodo="ELECTRONICO", es_publico=True
        )

        # Factura de 200.00 USD exenta
        res_f200 = emitir_factura_fiscal(
            numero_factura="FAC-P03-200",
            numero_control="00-00900200",
            moneda=usd,
            tasa_cambio=Decimal("50.0000"),
            usuario=user,
            empresa=empresa,
            factura_directa_data={
                "id_empresa": empresa,
                "id_cliente": cli,
                "fecha_emision": date(2026, 12, 10),
                "base_imponible": Decimal("200.00"),
                "monto_iva": Decimal("0.00"),
                "monto_igtf": Decimal("0.00"),
                "monto_total": Decimal("200.00"),
            },
            detalles_directos=[
                {
                    "id_producto": prod,
                    "cantidad": Decimal("1"),
                    "precio_unitario": Decimal("200.00"),
                    "subtotal": Decimal("200.00"),
                    "monto_impuesto": Decimal("0.00"),
                    "total_linea": Decimal("200.00"),
                }
            ],
        )
        fac_200: FacturaFiscal = res_f200["factura"]
        cxc_200: CuentaPorCobrar = res_f200["cxc"]

        # Abono parcial: principal = 100.00 USD + 3% IGTF = 3.00 USD (total recibido = 103.00 USD) en MISMO_METODO
        out_parcial = registrar_cobro_con_modo_igtf(
            empresa=empresa,
            contacto=cto,
            monto_principal_divisa=Decimal("100.00"),
            moneda_divisa=usd,
            metodo_pago_divisa=metodo_usd,
            modo_igtf="MISMO_METODO",
            alicuota_igtf=Decimal("0.03"),
            tasa_bcv=Decimal("50.00"),
            cuenta_por_cobrar=cxc_200,
            referencia="ABONO-100-DE-200",
            usuario=user,
        )
        pago_p: Pago = out_parcial["pago_principal"]
        assert pago_p.monto == Decimal("103.0000")
        assert pago_p.monto_igtf == Decimal("3.0000")

        # 1) Saldo restante de la factura DEBE ser exactamente 100.00 USD (JAMÁS 97.00 USD!)
        cxc_200.refresh_from_db()
        fac_200.refresh_from_db()
        assert cxc_200.estado == "parcial"
        assert fac_200.estado == "EMITIDA"
        assert cxc_200.saldo_pendiente_actual == Decimal("100.00")
        assert saldo_pendiente_documento(cxc_200, empresa_id=empresa.pk) == Decimal("100.0000")

        # 2) El 3% de IGTF NO queda como saldo_disponible libre reutilizable para otras facturas
        assert saldo_disponible_pago(pago_p) == Decimal("0.0000")
        resumen_favor = saldo_a_favor_contacto(empresa, cto)
        assert resumen_favor["pagos_con_saldo"] == []

        with pytest.raises(ConciliacionPagoError):
            aplicar_pago_a_documentos(
                pago_p,
                [
                    {
                        "tipo_documento": "CUENTA_POR_COBRAR",
                        "id_documento": str(cxc_200.pk),
                        "monto_asignado_pago": "1.00",
                    }
                ],
                usuario=user,
            )

        # 3) Asiento de IGTF en MISMO_METODO debita Caja/Banco (1.1.01, NO 1.1.03 CxC!) contra 2.1.09 IGTF
        asiento_igtf: AsientoContable = out_parcial["asiento_igtf"]
        assert asiento_igtf is not None
        lineas_asiento = list(
            DetalleAsiento.objects.filter(id_asiento=asiento_igtf).select_related("id_cuenta_contable")
        )
        cuentas_debe = {ln.id_cuenta_contable.codigo_cuenta: ln.debe for ln in lineas_asiento if ln.debe > 0}
        cuentas_haber = {ln.id_cuenta_contable.codigo_cuenta: ln.haber for ln in lineas_asiento if ln.haber > 0}
        assert "1.1.03" not in cuentas_debe
        assert cuentas_debe == {"1.1.01": Decimal("3.00")}
        assert cuentas_haber == {"2.1.09": Decimal("3.00")}

        # 4) Segundo abono en METODO_ALTERNO_VES por los 100.00 USD restantes: asiento IGTF también debita Caja/Banco
        out_alt = registrar_cobro_con_modo_igtf(
            empresa=empresa,
            contacto=cto,
            monto_principal_divisa=Decimal("100.00"),
            moneda_divisa=usd,
            metodo_pago_divisa=metodo_usd,
            modo_igtf="METODO_ALTERNO_VES",
            metodo_pago_ves=metodo_ves,
            alicuota_igtf=Decimal("0.03"),
            tasa_bcv=Decimal("50.00"),
            cuenta_por_cobrar=cxc_200,
            referencia="SALDO-FINAL-100",
            usuario=user,
        )
        cxc_200.refresh_from_db()
        assert cxc_200.estado == "pagada"
        pago_igtf_ves: Pago = out_alt["pago_igtf_ves"]
        assert saldo_disponible_pago(pago_igtf_ves) == Decimal("0.0000")
        assert saldo_a_favor_contacto(empresa, cto)["pagos_con_saldo"] == []
        with pytest.raises(ConciliacionPagoError):
            aplicar_pago_a_documentos(
                pago_igtf_ves,
                [
                    {
                        "tipo_documento": "CUENTA_POR_COBRAR",
                        "id_documento": str(cxc_200.pk),
                        "monto_asignado_pago": "10.00",
                    }
                ],
                usuario=user,
            )
        asiento_alt = out_alt["asiento_igtf"]
        assert asiento_alt is not None
        debe_alt = {
            ln.id_cuenta_contable.codigo_cuenta: ln.debe
            for ln in DetalleAsiento.objects.filter(id_asiento=asiento_alt).select_related("id_cuenta_contable")
            if ln.debe > 0
        }
        assert "1.1.03" not in debe_alt
        assert debe_alt == {"1.1.01": Decimal("3.00")}

        # 5) En CARGO_DIFERIDO_VES (donde sí nace CuentaPorCobrar(es_cargo_igtf=True)), el asiento SÍ debita 1.1.03 CxC
        out_dif = registrar_cobro_con_modo_igtf(
            empresa=empresa,
            contacto=cto,
            monto_principal_divisa=Decimal("100.00"),
            moneda_divisa=usd,
            metodo_pago_divisa=metodo_usd,
            modo_igtf="CARGO_DIFERIDO_VES",
            alicuota_igtf=Decimal("0.03"),
            tasa_bcv=Decimal("50.00"),
            usuario=user,
        )
        # En anticipo puro MISMO_METODO/CARGO_DIFERIDO_VES el principal queda disponible (100.00), no el IGTF
        assert saldo_disponible_pago(out_dif["pago_principal"]) == Decimal("100.0000")
        debe_dif = {
            ln.id_cuenta_contable.codigo_cuenta: ln.debe
            for ln in DetalleAsiento.objects.filter(id_asiento=out_dif["asiento_igtf"]).select_related(
                "id_cuenta_contable"
            )
            if ln.debe > 0
        }
        assert debe_dif == {"1.1.03": Decimal("3.00")}

    def test_p1_1_a_p1_4_blindaje_schemathesis_fks_readonly_y_headers(self):
        empresa_a, user_a, client_a, usd, ves, _ = _crear_entorno_empresa_ve()
        user_a.es_superusuario_omni = True
        user_a.save(update_fields=["es_superusuario_omni"])

        cto_a = Contacto.objects.create(
            id_empresa=empresa_a,
            nombre="Cliente Hardening P1",
            tipo_persona="JURIDICA",
            rif="J-00002967-9",
            es_cliente=True,
            es_proveedor=True,
        )
        cli_a = Cliente.objects.create(
            id_empresa=empresa_a, contacto=cto_a, razon_social="Cliente Hardening P1", rif="J-00002967-9"
        )
        metodo_usd = MetodoPago.objects.create(nombre_metodo="Zelle P1", tipo_metodo="ELECTRONICO", es_publico=True)

        # [P1-1] ComprobanteRetencionMunicipalViewSet NO expone /desactivar/ (solo /anular/)
        cargar_catalogo_actividades_municipales(empresa_a, municipio="Chacao")
        act = ActividadEconomicaMunicipal.objects.filter(id_empresa=empresa_a, municipio="Chacao").first()
        comp_muni = registrar_retencion_municipal(
            empresa=empresa_a,
            actividad_economica=act,
            fecha_emision=date(2026, 12, 10),
            contacto=cto_a,
            numero_factura_origen="FM-P1-01",
            base_imponible_ves=Decimal("1000.00"),
            usuario=user_a,
        )
        r_desactivar = client_a.post(
            f"/api/fiscal/retenciones-municipales/{comp_muni.pk}/desactivar/", {}, format="json"
        )
        assert r_desactivar.status_code == 404
        comp_muni.refresh_from_db()
        assert comp_muni.activo is True and comp_muni.estado == "EMITIDO"

        # [P1-2] CuentaPorCobrarSerializer tiene es_cargo_igtf como read_only (y ViewSet bloquea POST crudo con 405)
        from apps.cuentas_por_cobrar.serializers import CuentaPorCobrarSerializer

        r_cxc_create = client_a.post(
            "/api/cxc/cuentas-por-cobrar/",
            {
                "cliente": str(cli_a.pk),
                "empresa": str(empresa_a.pk),
                "monto": "150.00",
                "id_moneda": str(ves.pk),
                "fecha_emision": "2026-12-10",
                "fecha_vencimiento": "2026-12-25",
                "estado": "pendiente",
                "es_cargo_igtf": True,
            },
            format="json",
        )
        assert r_cxc_create.status_code == 405
        ser_cxc = CuentaPorCobrarSerializer(
            data={
                "cliente": str(cli_a.pk),
                "empresa": str(empresa_a.pk),
                "monto": "150.00",
                "id_moneda": str(ves.pk),
                "fecha_emision": "2026-12-10",
                "fecha_vencimiento": "2026-12-25",
                "estado": "pendiente",
                "es_cargo_igtf": True,
            }
        )
        assert ser_cxc.fields["es_cargo_igtf"].read_only is True
        assert ser_cxc.is_valid(), ser_cxc.errors
        assert "es_cargo_igtf" not in ser_cxc.validated_data

        # [P1-3] NaN / Infinity, topes max_value anti-DataError y rechazo de caracteres de control en numero_comprobante
        for val_inf in ("NaN", "Infinity", "-Infinity", "9999999999.99"):
            r_bcv_fuzz = client_a.post(
                "/api/finanzas/tasas-cambio/sincronizar-bcv/",
                {"tasa_usd": val_inf},
                format="json",
            )
            assert r_bcv_fuzz.status_code == 400

        prod = _crear_producto_base(empresa_a, usd, sku="P1-SPL", precio="10.00")
        ped = Pedido.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli_a,
            numero_pedido="PED-P1-FUZZ",
            fecha_pedido=date(2026, 12, 10),
            estado="APROBADO",
        )
        DetallePedido.objects.create(
            id_pedido=ped,
            id_producto=prod,
            cantidad=Decimal("1"),
            precio_unitario=Decimal("10.00"),
            subtotal=Decimal("10.00"),
        )
        for val_inf in ("NaN", "Infinity", "-Infinity", "9999999999.99"):
            r_spl_fuzz = client_a.post(
                f"/api/ventas/pedidos/{ped.pk}/facturar-con-split/",
                {"tasa_cambio": val_inf},
                format="json",
            )
            assert r_spl_fuzz.status_code == 400

        # Overflow bounds en serializers (400 en vez de 500 DataError)
        assert (
            client_a.post(
                "/api/finanzas/pagos/registrar-con-igtf/",
                {
                    "id_contacto": str(cto_a.pk),
                    "monto_principal_divisa": "99999999999.99",
                    "id_moneda": str(usd.pk),
                    "id_metodo_pago": str(metodo_usd.pk),
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/fiscal/retenciones-municipales/registrar/",
                {
                    "actividad_economica": str(act.pk),
                    "contacto": str(cto_a.pk),
                    "numero_factura_origen": "F-OVF",
                    "base_imponible_documento": "999999999999.99",
                    "tasa_cambio": "999999999.99",
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/fiscal/retenciones-iva/emitir-agrupado/",
                {
                    "contacto": str(cto_a.pk),
                    "lineas": [{"numero_documento": "F-OVF", "base_imponible": "999999999999.99"}],
                },
                format="json",
            ).status_code
            == 400
        )

        # Caracteres de control / header injection en numero_comprobante -> 400
        for bad_num in ("202612\r\nX:1", '202612"evil', "202612\\bad"):
            assert (
                client_a.post(
                    "/api/fiscal/retenciones-iva/emitir/",
                    {
                        "contacto": str(cto_a.pk),
                        "numero_documento": "F-HDR",
                        "base_imponible": "100.00",
                        "numero_comprobante": bad_num,
                    },
                    format="json",
                ).status_code
                == 400
            )
            assert (
                client_a.post(
                    "/api/fiscal/retenciones-municipales/registrar/",
                    {
                        "actividad_economica": str(act.pk),
                        "contacto": str(cto_a.pk),
                        "numero_factura_origen": "F-HDR",
                        "base_imponible_ves": "100.00",
                        "numero_comprobante": bad_num,
                    },
                    format="json",
                ).status_code
                == 400
            )

        # Sanitización de Content-Disposition en PDF de IVA e ISLR aunque la BD contuviera caracteres extraños
        cargar_catalogo_islr_seniat()
        concepto_islr = ConceptoRetencionISLR.objects.filter(tipo_persona_fiscal="PJDO", activo=True).first()
        comp_iva_hdr = emitir_retencion_iva(
            empresa=empresa_a,
            contacto=cto_a,
            fecha_emision=date(2026, 12, 10),
            numero_documento="F-PDF-1",
            base_imponible=Decimal("100.00"),
            numero_comprobante='202612"x\r\ny',
            usuario=user_a,
        )
        r_pdf_iva = client_a.get(f"/api/fiscal/retenciones-iva/{comp_iva_hdr.pk}/pdf/")
        assert r_pdf_iva.status_code == 200
        assert "\r" not in r_pdf_iva["Content-Disposition"] and "\n" not in r_pdf_iva["Content-Disposition"]

        comp_islr_hdr = emitir_retencion_islr(
            empresa=empresa_a,
            contacto=cto_a,
            concepto=concepto_islr,
            fecha_emision=date(2026, 12, 10),
            numero_factura="F-PDF-2",
            monto_operacion=Decimal("100.00"),
            omitir_exencion=True,
            numero_comprobante='ISLR"x\r\ny',
            usuario=user_a,
        )
        r_pdf_islr = client_a.get(f"/api/fiscal/retenciones-islr/{comp_islr_hdr.pk}/pdf/")
        assert r_pdf_islr.status_code == 200
        assert "\r" not in r_pdf_islr["Content-Disposition"] and "\n" not in r_pdf_islr["Content-Disposition"]

        # [P1-4] Fail-closed (HTTP 400) cuando cualquier FK opcional en registrar-con-igtf no existe o es de otra empresa
        for fk_field, bad_val in (
            ("id_cuenta_bancaria", str(uuid.uuid4())),
            ("id_caja_virtual", str(uuid.uuid4())),
            ("id_caja_fisica", str(uuid.uuid4())),
            ("id_cuenta_bancaria_ves", str(uuid.uuid4())),
            ("id_caja_virtual_ves", str(uuid.uuid4())),
            ("cuenta_por_cobrar", 999999999),
            ("factura_venta", str(uuid.uuid4())),
        ):
            r_fk = client_a.post(
                "/api/finanzas/pagos/registrar-con-igtf/",
                {
                    "id_contacto": str(cto_a.pk),
                    "monto_principal_divisa": "50.00",
                    "id_moneda": str(usd.pk),
                    "id_metodo_pago": str(metodo_usd.pk),
                    "tasa_bcv": "50.00",
                    fk_field: bad_val,
                },
                format="json",
            )
            assert (
                r_fk.status_code == 400
            ), f"Campo {fk_field} debía fallar cerrado con 400, devolvió {r_fk.status_code}"
            assert fk_field in r_fk.data
