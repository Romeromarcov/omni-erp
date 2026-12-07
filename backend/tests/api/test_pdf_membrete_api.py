"""Tests API e integración PR-10.12:
- Campos de identidad PDF en Empresa (color_primario_pdf, slogan_pdf, pie_pagina_pdf) + validación hex
- Endpoint GET /api/core/empresas/{id}/preview-membrete-pdf/ (200 PDF + 404 cross-tenant)
- Seguridad SSRF-safe (no fetch de logo_url) y escape HTML (<>&) en apps/core/pdf_membrete.py
- Generación de los 7 tipos de documentos ReportLab con membrete personalizado
"""

from __future__ import annotations

import datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


@pytest.fixture
def client_a(user_a, empresa_a):
    from apps.core.models import Roles, UsuarioRoles

    rol_admin, _ = Roles.objects.get_or_create(
        id_empresa=empresa_a, nombre_rol="Administrador", defaults={"activo": True}
    )
    UsuarioRoles.objects.get_or_create(id_usuario=user_a, id_rol=rol_admin)
    c = APIClient()
    c.force_authenticate(user=user_a)
    return c


@pytest.fixture
def client_b(user_b):
    c = APIClient()
    c.force_authenticate(user=user_b)
    return c


class TestEmpresaMembreteIdentidadAPI:
    def test_actualizar_membrete_y_validar_hex(self, client_a, client_b, empresa_a):
        url = f"/api/core/empresas/{empresa_a.id_empresa}/"

        # Hex inválido -> 400
        resp_bad = client_a.patch(url, {"color_primario_pdf": "azul-marino"}, format="json")
        assert resp_bad.status_code == 400
        assert "color_primario_pdf" in resp_bad.data

        resp_short = client_a.patch(url, {"color_primario_pdf": "#FFF"}, format="json")
        assert resp_short.status_code == 400

        # Hex válido minúscula se normaliza a mayúsculas
        resp_ok = client_a.patch(
            url,
            {
                "color_primario_pdf": "#0f766e",
                "slogan_pdf": "Lubricantes & Soluciones <24/7>",
                "pie_pagina_pdf": "Gracias por confiar en nosotros & nuestro equipo.",
                "telefono": "+58 212 555-0199",
                "web_url": "https://omni.example.com",
            },
            format="json",
        )
        assert resp_ok.status_code == 200, resp_ok.content
        assert resp_ok.data["color_primario_pdf"] == "#0F766E"
        assert resp_ok.data["slogan_pdf"] == "Lubricantes & Soluciones <24/7>"
        assert resp_ok.data["pie_pagina_pdf"] == "Gracias por confiar en nosotros & nuestro equipo."

        # Vacío -> respaldo #1B365D
        resp_empty = client_a.patch(url, {"color_primario_pdf": "   "}, format="json")
        assert resp_empty.status_code == 200
        assert resp_empty.data["color_primario_pdf"] == "#1B365D"

        # Cross-tenant -> 404
        resp_b = client_b.get(f"/api/core/empresas/{empresa_a.id_empresa}/preview-membrete-pdf/")
        assert resp_b.status_code == 404

    def test_preview_membrete_pdf_200_y_escape_ssrf(self, client_a, empresa_a):
        empresa_a.nombre_comercial = "Distribuidora <Omni> & Cía"
        empresa_a.direccion_fiscal = "Av. Libertador <Piso 4>, Caracas"
        empresa_a.telefono = "+58 212 555-0100"
        empresa_a.email_contacto = "ventas@omni.example.com"
        empresa_a.web_url = "https://omni.example.com"
        empresa_a.logo_url = "http://169.254.169.254/latest/meta-data/"
        empresa_a.color_primario_pdf = "#8B1E3F"
        empresa_a.slogan_pdf = "Energía & Confiabilidad <VE>"
        empresa_a.pie_pagina_pdf = "Documento emitido con respaldo <Omni-ERP>."
        empresa_a.save()

        # Nunca debe intentar abrir conexiones HTTP por logo_url (SSRF-safe)
        with patch("urllib.request.urlopen", side_effect=AssertionError("No debe hacer HTTP fetch")) as mock_url:
            resp = client_a.get(f"/api/core/empresas/{empresa_a.id_empresa}/preview-membrete-pdf/")
            mock_url.assert_not_called()

        assert resp.status_code == 200, resp.content
        assert resp["Content-Type"] == "application/pdf"
        assert 'filename="membrete-empresa.pdf"' in resp["Content-Disposition"]
        assert resp.content.startswith(b"%PDF")
        assert b"%%EOF" in resp.content


class TestHelperPdfMembreteUnitario:
    def test_iniciales_y_respaldo_color(self):
        from apps.core.pdf_membrete import _iniciales_empresa, resolver_color_hex_empresa

        assert _iniciales_empresa("") == "OM"
        assert _iniciales_empresa("Lubrikca") == "LU"
        assert _iniciales_empresa("Distribuidora Global C.A.") == "DG"

        mock_emp = SimpleNamespace(color_primario_pdf="not-a-hex")
        assert resolver_color_hex_empresa(mock_emp) == "#1B365D"
        mock_emp_ok = SimpleNamespace(color_primario_pdf="#2b4c7e")
        assert resolver_color_hex_empresa(mock_emp_ok) == "#2B4C7E"

    def test_todos_los_generadores_pdf_con_membrete_personalizado(self, empresa_a, moneda_usd, metodo_efectivo):
        from apps.compras.models import DetalleOrdenCompra, OrdenCompra
        from apps.compras.pdf_orden_compra import generar_pdf_orden_compra
        from apps.core.models import Contacto
        from apps.crm.models import Cliente
        from apps.cuentas_por_cobrar.models import CuentaPorCobrar
        from apps.cuentas_por_cobrar.pdf_estado_cuenta import generar_pdf_estado_cuenta
        from apps.despacho.models import Despacho
        from apps.despacho.pdf_nota_entrega import generar_pdf_nota_entrega
        from apps.finanzas.models import Pago
        from apps.finanzas.pdf_recibo_pago import generar_pdf_recibo_pago
        from apps.fiscal.pdf_factura import generar_pdf_factura
        from apps.inventario.models import CategoriaProducto, Producto, UnidadMedida
        from apps.proveedores.models import Proveedor
        from apps.ventas.models import (
            Cotizacion,
            DetalleNotaVenta,
            DetallePedido,
            FacturaFiscal,
            NotaVenta,
            Pedido,
        )
        from apps.ventas.pdf_cotizacion import generar_pdf_cotizacion
        from apps.ventas.pdf_documentos import generar_pdf_nota_venta, generar_pdf_pedido
        from apps.almacenes.models import Almacen

        empresa_a.nombre_comercial = "Comercial <Patria> & Sons"
        empresa_a.direccion_fiscal = "Zona Industrial <II>, Valencia"
        empresa_a.telefono = "+58 241 555-0000"
        empresa_a.email_contacto = "facturacion@patria.example.com"
        empresa_a.web_url = "https://patria.example.com"
        empresa_a.color_primario_pdf = "#0F4C81"
        empresa_a.slogan_pdf = "Calidad & Servicio <Superior>"
        empresa_a.pie_pagina_pdf = "Pie personalizado <Omni> & Co."
        empresa_a.save()

        cat = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="General")
        uom = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="Unidad", abreviatura="UND", tipo="CANTIDAD")
        prod = Producto.objects.create(
            id_empresa=empresa_a,
            id_categoria=cat,
            id_unidad_medida_base=uom,
            id_moneda_precio=moneda_usd,
            nombre_producto="Producto Membrete",
            sku="MEM-01",
            precio_venta_sugerido=Decimal("25.00"),
        )
        cli = Cliente.objects.create(
            id_empresa=empresa_a, razon_social="Cliente <Membrete> & C.A.", rif="J-30111222-3"
        )
        prov = Proveedor.objects.create(
            id_empresa=empresa_a, razon_social="Proveedor Membrete C.A.", rif="J-40111222-3"
        )
        cto = Contacto.objects.create(id_empresa=empresa_a, nombre="Contacto Membrete", rif="V-12345678")
        alm = Almacen.objects.create(id_empresa=empresa_a, nombre_almacen="Almacén Membrete", codigo_almacen="ALM-MEM")

        # 1. Pedido
        pedido = Pedido.objects.create(
            id_empresa=empresa_a, id_cliente=cli, numero_pedido="PED-MEM-1", fecha_pedido=datetime.date(2026, 6, 1)
        )
        DetallePedido.objects.create(
            id_pedido=pedido,
            id_producto=prod,
            cantidad=Decimal("2"),
            precio_unitario=Decimal("25"),
            subtotal=Decimal("50"),
        )
        assert generar_pdf_pedido(pedido).startswith(b"%PDF")

        # 2. Nota de Venta
        nv = NotaVenta.objects.create(
            id_empresa=empresa_a, id_cliente=cli, numero_nota="NV-MEM-1", fecha_nota=datetime.date(2026, 6, 1)
        )
        DetalleNotaVenta.objects.create(
            id_nota_venta=nv,
            id_producto=prod,
            cantidad=Decimal("1"),
            precio_unitario=Decimal("25"),
            subtotal=Decimal("25"),
        )
        assert generar_pdf_nota_venta(nv).startswith(b"%PDF")

        # 3. Orden de Compra
        oc = OrdenCompra.objects.create(
            id_empresa=empresa_a, id_proveedor=prov, numero_orden="OC-MEM-1", fecha_orden=datetime.date(2026, 6, 1)
        )
        DetalleOrdenCompra.objects.create(
            id_orden_compra=oc,
            id_producto=prod,
            cantidad=Decimal("3"),
            precio_unitario=Decimal("10"),
            subtotal=Decimal("30"),
        )
        assert generar_pdf_orden_compra(oc).startswith(b"%PDF")

        # 4. Recibo de Pago
        pago = Pago.objects.create(
            id_empresa=empresa_a,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA_VENTA",
            id_contacto=cto,
            id_moneda=moneda_usd,
            id_metodo_pago=metodo_efectivo,
            monto=Decimal("25.00"),
            tasa=Decimal("1.0000"),
            fecha_pago=datetime.date(2026, 6, 1),
        )
        assert generar_pdf_recibo_pago(pago).startswith(b"%PDF")

        # 5. Nota de Entrega
        desp = Despacho.objects.create(
            id_empresa=empresa_a,
            numero_despacho="DESP-MEM-1",
            fecha_despacho=timezone.now(),
            id_almacen_origen=alm,
            direccion_destino="Calle 1",
            id_nota_venta=nv,
            id_pedido=pedido,
            observaciones="Entrega <urgente> & sellada",
        )
        assert generar_pdf_nota_entrega(desp).startswith(b"%PDF")

        # 6. Cotización
        cot = Cotizacion.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli,
            numero_cotizacion="COT-MEM-1",
            fecha_cotizacion=datetime.date(2026, 6, 1),
            fecha_vencimiento=datetime.date(2026, 6, 15),
            id_moneda=moneda_usd,
            monto_total=Decimal("100.00"),
            estado="BORRADOR",
            condiciones_comerciales="Pago <50%> anticipado & saldo contra entrega",
            observaciones="Validez <15> días & sujeta a stock",
        )
        assert generar_pdf_cotizacion(cot).startswith(b"%PDF")

        # 7. Estado de Cuenta
        CuentaPorCobrar.objects.create(
            empresa=empresa_a,
            cliente=cli,
            monto=Decimal("100.00"),
            fecha_emision=datetime.date(2026, 6, 1),
            fecha_vencimiento=datetime.date(2026, 6, 30),
            estado="pendiente",
        )
        assert generar_pdf_estado_cuenta(empresa_a, cli).startswith(b"%PDF")

        # 8. Factura Fiscal SENIAT
        fac = FacturaFiscal.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli,
            numero_control="00099",
            numero_factura="F-MEM-1",
            fecha_emision=datetime.date(2026, 6, 1),
            id_moneda=moneda_usd,
            base_imponible=Decimal("100.00"),
            monto_iva=Decimal("16.00"),
            monto_total=Decimal("116.00"),
            estado="EMITIDA",
            observaciones="Factura <fiscal> & verificada",
        )
        assert generar_pdf_factura(fac).startswith(b"%PDF")
