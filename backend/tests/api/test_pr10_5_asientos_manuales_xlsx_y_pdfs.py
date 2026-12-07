"""Tests API e integración PR-10.5:
- Asientos contables manuales multi-línea (FISCAL / GERENCIAL, aprobar, cuadre, período cerrado, R-CODE-1, idempotencia)
- Filtro `?ambito=` y `?fecha_asiento__gte`/`?fecha_asiento__lte` en AsientoContableViewSet
- Exportación `.xlsx` (OOXML zipfile) en los 4 reportes contables canónicos + protección CWE-1236 + tenant scope
- 4 endpoints ReportLab PDF nuevos: OrdenCompra, Pedido, NotaVenta y Pago (Recibo) + 404 cross-tenant + ImportError 503
"""

from __future__ import annotations

import datetime
import io
import zipfile
from decimal import Decimal
from unittest.mock import patch

import defusedxml.ElementTree as DET
import pytest
from django.utils import timezone

pytestmark = pytest.mark.django_db


@pytest.fixture
def entorno_contable_pr105(db, empresa_a, empresa_b):
    from apps.contabilidad.models import CentroCosto, DiarioContable, PlanCuentas
    from apps.core.models import Contacto

    cta_caja = PlanCuentas.objects.create(
        id_empresa=empresa_a,
        codigo_cuenta="1.1.01",
        nombre_cuenta="Caja Principal",
        tipo_cuenta="ACTIVO",
        naturaleza="DEUDORA",
        nivel=3,
    )
    cta_ingreso = PlanCuentas.objects.create(
        id_empresa=empresa_a,
        codigo_cuenta="4.1.01",
        nombre_cuenta="Ingresos Varios",
        tipo_cuenta="INGRESO",
        naturaleza="ACREEDORA",
        nivel=3,
    )
    cta_gasto = PlanCuentas.objects.create(
        id_empresa=empresa_a,
        codigo_cuenta="6.1.01",
        nombre_cuenta="Gastos Administrativos",
        tipo_cuenta="GASTO",
        naturaleza="DEUDORA",
        nivel=3,
    )
    cta_b = PlanCuentas.objects.create(
        id_empresa=empresa_b,
        codigo_cuenta="1.1.01",
        nombre_cuenta="Caja B",
        tipo_cuenta="ACTIVO",
        naturaleza="DEUDORA",
        nivel=3,
    )
    diario_f = DiarioContable.objects.create(
        id_empresa=empresa_a,
        codigo="VAR-F",
        nombre="Varios Fiscal",
        tipo="VARIOS",
        ambito="FISCAL",
        prefijo_secuencia="MFIS",
        activo=True,
    )
    diario_g = DiarioContable.objects.create(
        id_empresa=empresa_a,
        codigo="VAR-G",
        nombre="Varios Gerencial",
        tipo="VARIOS",
        ambito="GERENCIAL",
        prefijo_secuencia="MGER",
        activo=True,
    )
    diario_b = DiarioContable.objects.create(
        id_empresa=empresa_b,
        codigo="VAR-B",
        nombre="Varios B",
        tipo="VARIOS",
        ambito="FISCAL",
        activo=True,
    )
    cc_a = CentroCosto.objects.create(id_empresa=empresa_a, codigo="ADM-01", nombre="Admin", tipo="ADMINISTRATIVO")
    cc_b = CentroCosto.objects.create(id_empresa=empresa_b, codigo="B-01", nombre="B", tipo="OPERATIVO")
    cto_a = Contacto.objects.create(id_empresa=empresa_a, nombre="=FORMULA_INJ", rif="J-30123456-7")
    cto_b = Contacto.objects.create(id_empresa=empresa_b, nombre="Contacto B", rif="J-99999999-1")

    return {
        "empresa_a": empresa_a,
        "empresa_b": empresa_b,
        "cta_caja": cta_caja,
        "cta_ingreso": cta_ingreso,
        "cta_gasto": cta_gasto,
        "cta_b": cta_b,
        "diario_f": diario_f,
        "diario_g": diario_g,
        "diario_b": diario_b,
        "cc_a": cc_a,
        "cc_b": cc_b,
        "cto_a": cto_a,
        "cto_b": cto_b,
    }


class TestAsientosManualesYFiltros:
    URL_MANUAL = "/api/contabilidad/asientos-contables/manual/"
    URL_LIST = "/api/contabilidad/asientos-contables/"

    def test_crear_asiento_manual_fiscal_y_gerencial_idempotente_y_filtros(self, client_a, entorno_contable_pr105):
        env = entorno_contable_pr105
        fecha_hoy = datetime.date(2026, 6, 15).isoformat()

        payload_fiscal = {
            "id_empresa": str(env["empresa_a"].pk),
            "fecha_asiento": fecha_hoy,
            "descripcion": "Ajuste apertura caja fiscal",
            "ambito": "FISCAL",
            "aprobar": True,
            "lineas": [
                {
                    "id_cuenta_contable": str(env["cta_caja"].pk),
                    "debe": "250.00",
                    "haber": "0.00",
                    "id_centro_costo": str(env["cc_a"].pk),
                    "id_contacto": str(env["cto_a"].pk),
                    "descripcion_detalle": "Entrada efectivo",
                },
                {
                    "id_cuenta_contable": str(env["cta_ingreso"].pk),
                    "debe": "0.00",
                    "haber": "250.00",
                    "descripcion_detalle": "Contrapartida ingreso",
                },
            ],
        }
        headers = {"HTTP_IDEMPOTENCY_KEY": "manual-asiento-001"}
        r1 = client_a.post(self.URL_MANUAL, payload_fiscal, format="json", **headers)
        assert r1.status_code == 201, r1.content
        d1 = r1.json()
        assert d1["ambito"] == "FISCAL"
        assert d1["estado_asiento"] == "APROBADO"
        assert d1["nombre_modelo_origen"] == "MANUAL"
        assert len(d1["detalles"]) == 2

        # Reintento idempotente retorna el mismo asiento sin duplicar
        r1_dup = client_a.post(self.URL_MANUAL, payload_fiscal, format="json", **headers)
        assert r1_dup.status_code == 201
        assert r1_dup.json()["id_asiento"] == d1["id_asiento"]

        # Segundo asiento en ámbito GERENCIAL (borrador, inferencia automática de empresa primaria)
        payload_ger = {
            "fecha_asiento": "2026-06-20",
            "descripcion": "Provisión gerencial bono",
            "ambito": "GERENCIAL",
            "aprobar": False,
            "lineas": [
                {"id_cuenta_contable": str(env["cta_gasto"].pk), "debe": "100.00", "haber": "0.00"},
                {"id_cuenta_contable": str(env["cta_caja"].pk), "debe": "0.00", "haber": "100.00"},
            ],
        }
        r2 = client_a.post(self.URL_MANUAL, payload_ger, format="json")
        assert r2.status_code == 201, r2.content
        assert r2.json()["ambito"] == "GERENCIAL"
        assert r2.json()["estado_asiento"] == "BORRADOR"

        # Filtros por ambito y fecha_asiento__gte / fecha_asiento__lte
        r_f = client_a.get(f"{self.URL_LIST}?ambito=FISCAL")
        assert r_f.status_code == 200
        ids_f = {item["id_asiento"] for item in r_f.json()["results"]}
        assert d1["id_asiento"] in ids_f
        assert r2.json()["id_asiento"] not in ids_f

        r_rango = client_a.get(f"{self.URL_LIST}?fecha_asiento__gte=2026-06-18&fecha_asiento__lte=2026-06-25")
        assert r_rango.status_code == 200
        ids_r = {item["id_asiento"] for item in r_rango.json()["results"]}
        assert r2.json()["id_asiento"] in ids_r
        assert d1["id_asiento"] not in ids_r

        # Fecha inválida en query param -> 400
        r_bad_date = client_a.get(f"{self.URL_LIST}?fecha_asiento__gte=no-es-fecha")
        assert r_bad_date.status_code == 400

    def test_asiento_manual_validaciones_negocio_periodo_y_rcode1(self, client_a, client_b, entorno_contable_pr105):
        from apps.contabilidad.models import PeriodoContable

        env = entorno_contable_pr105
        # 1. Descuadre -> 400
        r_desc = client_a.post(
            self.URL_MANUAL,
            {
                "fecha_asiento": "2026-07-05",
                "descripcion": "Descuadrado",
                "lineas": [
                    {"id_cuenta_contable": str(env["cta_caja"].pk), "debe": "100.00", "haber": "0.00"},
                    {"id_cuenta_contable": str(env["cta_ingreso"].pk), "debe": "0.00", "haber": "90.00"},
                ],
            },
            format="json",
        )
        assert r_desc.status_code == 400

        # 2. Menos de 2 líneas -> 400
        r_1l = client_a.post(
            self.URL_MANUAL,
            {
                "fecha_asiento": "2026-07-05",
                "descripcion": "Una línea",
                "lineas": [{"id_cuenta_contable": str(env["cta_caja"].pk), "debe": "50.00", "haber": "0.00"}],
            },
            format="json",
        )
        assert r_1l.status_code == 400

        # 3. Debe y haber simultáneos en una línea -> 400
        r_ambos = client_a.post(
            self.URL_MANUAL,
            {
                "fecha_asiento": "2026-07-05",
                "descripcion": "Debe y haber",
                "lineas": [
                    {"id_cuenta_contable": str(env["cta_caja"].pk), "debe": "50.00", "haber": "50.00"},
                    {"id_cuenta_contable": str(env["cta_ingreso"].pk), "debe": "0.00", "haber": "0.00"},
                ],
            },
            format="json",
        )
        assert r_ambos.status_code == 400

        # 4. R-CODE-1 cross-tenant en empresa, diario, cuenta, contacto y centro de costo
        assert (
            client_a.post(
                self.URL_MANUAL,
                {
                    "id_empresa": str(env["empresa_b"].pk),
                    "fecha_asiento": "2026-07-05",
                    "descripcion": "Cross tenant emp",
                    "lineas": [
                        {"id_cuenta_contable": str(env["cta_caja"].pk), "debe": "10.00", "haber": "0.00"},
                        {"id_cuenta_contable": str(env["cta_ingreso"].pk), "debe": "0.00", "haber": "10.00"},
                    ],
                },
                format="json",
            ).status_code
            == 404
        )
        for campo_extra in (
            {"id_diario": str(env["diario_b"].pk)},
            {
                "lineas": [
                    {"id_cuenta_contable": str(env["cta_b"].pk), "debe": "10.00", "haber": "0.00"},
                    {"id_cuenta_contable": str(env["cta_ingreso"].pk), "debe": "0.00", "haber": "10.00"},
                ]
            },
            {
                "lineas": [
                    {
                        "id_cuenta_contable": str(env["cta_caja"].pk),
                        "debe": "10.00",
                        "haber": "0.00",
                        "id_centro_costo": str(env["cc_b"].pk),
                    },
                    {"id_cuenta_contable": str(env["cta_ingreso"].pk), "debe": "0.00", "haber": "10.00"},
                ]
            },
            {
                "lineas": [
                    {
                        "id_cuenta_contable": str(env["cta_caja"].pk),
                        "debe": "10.00",
                        "haber": "0.00",
                        "id_contacto": str(env["cto_b"].pk),
                    },
                    {"id_cuenta_contable": str(env["cta_ingreso"].pk), "debe": "0.00", "haber": "10.00"},
                ]
            },
        ):
            body = {
                "fecha_asiento": "2026-07-05",
                "descripcion": "Cross tenant FK",
                "lineas": [
                    {"id_cuenta_contable": str(env["cta_caja"].pk), "debe": "10.00", "haber": "0.00"},
                    {"id_cuenta_contable": str(env["cta_ingreso"].pk), "debe": "0.00", "haber": "10.00"},
                ],
                **campo_extra,
            }
            assert client_a.post(self.URL_MANUAL, body, format="json").status_code == 400

        # 5. Período contable cerrado -> 400
        PeriodoContable.objects.create(id_empresa=env["empresa_a"], anio=2025, mes=1, estado="CERRADO")
        r_cerrado = client_a.post(
            self.URL_MANUAL,
            {
                "fecha_asiento": "2025-01-15",
                "descripcion": "En mes cerrado",
                "lineas": [
                    {"id_cuenta_contable": str(env["cta_caja"].pk), "debe": "25.00", "haber": "0.00"},
                    {"id_cuenta_contable": str(env["cta_ingreso"].pk), "debe": "0.00", "haber": "25.00"},
                ],
            },
            format="json",
        )
        assert r_cerrado.status_code == 400

    def test_servicio_crear_asiento_manual_y_bordes_vista(self, client_a, user_a, entorno_contable_pr105):
        from apps.contabilidad.models import PlanCuentas
        from apps.contabilidad.services import AsientoError, crear_asiento_manual

        env = entorno_contable_pr105
        # Diario explícito + numero_asiento explícito y luego duplicado
        asiento = crear_asiento_manual(
            empresa=env["empresa_a"],
            fecha_asiento=datetime.date(2026, 6, 10),
            descripcion="Con diario y numero",
            diario=env["diario_f"],
            numero_asiento="MAN-EX-001",
            usuario=user_a,
            lineas=[
                {"cuenta": env["cta_caja"], "debe": Decimal("10.00"), "haber": Decimal("0.00")},
                {"cuenta": env["cta_ingreso"], "debe": Decimal("0.00"), "haber": Decimal("10.00")},
            ],
        )
        assert asiento.numero_asiento == "MAN-EX-001"

        with pytest.raises(AsientoError, match="número"):
            crear_asiento_manual(
                empresa=env["empresa_a"],
                fecha_asiento=datetime.date(2026, 6, 10),
                descripcion="Duplicado",
                numero_asiento="MAN-EX-001",
                lineas=[
                    {"cuenta": env["cta_caja"], "debe": Decimal("10.00"), "haber": Decimal("0.00")},
                    {"cuenta": env["cta_ingreso"], "debe": Decimal("0.00"), "haber": Decimal("10.00")},
                ],
            )

        cta_inactiva = PlanCuentas.objects.create(
            id_empresa=env["empresa_a"],
            codigo_cuenta="9.9.99",
            nombre_cuenta="Inactiva",
            tipo_cuenta="GASTO",
            naturaleza="DEUDORA",
            nivel=3,
            activo=False,
        )
        casos_error = [
            {"ambito": "OTRO"},
            {"descripcion": "   "},
            {"diario": env["diario_b"]},
            {
                "lineas": [
                    {"cuenta": None, "debe": "10", "haber": "0"},
                    {"cuenta": env["cta_ingreso"], "debe": "0", "haber": "10"},
                ]
            },
            {
                "lineas": [
                    {"cuenta": cta_inactiva, "debe": "10", "haber": "0"},
                    {"cuenta": env["cta_ingreso"], "debe": "0", "haber": "10"},
                ]
            },
            {
                "lineas": [
                    {"cuenta": env["cta_caja"], "contacto": env["cto_b"], "debe": "10", "haber": "0"},
                    {"cuenta": env["cta_ingreso"], "debe": "0", "haber": "10"},
                ]
            },
            {
                "lineas": [
                    {"cuenta": env["cta_caja"], "centro_costo": env["cc_b"], "debe": "10", "haber": "0"},
                    {"cuenta": env["cta_ingreso"], "debe": "0", "haber": "10"},
                ]
            },
            {
                "lineas": [
                    {"cuenta": env["cta_caja"], "debe": "-5.00", "haber": "0"},
                    {"cuenta": env["cta_ingreso"], "debe": "0", "haber": "-5.00"},
                ]
            },
        ]
        for overrides in casos_error:
            kwargs = {
                "empresa": env["empresa_a"],
                "fecha_asiento": datetime.date(2026, 6, 10),
                "descripcion": "Validacion servicio",
                "lineas": [
                    {"cuenta": env["cta_caja"], "debe": "10", "haber": "0"},
                    {"cuenta": env["cta_ingreso"], "debe": "0", "haber": "10"},
                ],
                **overrides,
            }
            with pytest.raises(AsientoError):
                crear_asiento_manual(**kwargs)

        # Vista: NUL en rango fecha -> 400
        assert client_a.get(f"{self.URL_LIST}?fecha_asiento__gte=2026%0001-01").status_code == 400


class TestReportesXlsxPR105:
    def test_cuatro_reportes_xlsx_validos_cwe1236_y_cross_tenant(self, client_a, client_b, entorno_contable_pr105):
        env = entorno_contable_pr105
        emp_id = str(env["empresa_a"].pk)

        # Crear asiento aprobado con contacto cuyo nombre inicia con '=' (CWE-1236)
        r_create = client_a.post(
            "/api/contabilidad/asientos-contables/manual/",
            {
                "id_empresa": emp_id,
                "fecha_asiento": "2026-08-10",
                "descripcion": "Asiento para XLSX",
                "ambito": "FISCAL",
                "aprobar": True,
                "lineas": [
                    {
                        "id_cuenta_contable": str(env["cta_caja"].pk),
                        "debe": "320.50",
                        "haber": "0.00",
                        "id_contacto": str(env["cto_a"].pk),
                    },
                    {
                        "id_cuenta_contable": str(env["cta_ingreso"].pk),
                        "debe": "0.00",
                        "haber": "320.50",
                    },
                ],
            },
            format="json",
        )
        assert r_create.status_code == 201

        for slug in (
            "balance-comprobacion",
            "estado-resultados",
            "balance-general",
            "libro-mayor-auxiliar",
        ):
            resp = client_a.get(f"/api/contabilidad/reportes/{slug}/?empresa_id={emp_id}&formato=xlsx")
            assert resp.status_code == 200, f"{slug}: {resp.content}"
            assert "spreadsheetml.sheet" in resp["Content-Type"]
            assert f"{slug}_{emp_id}.xlsx" in resp["Content-Disposition"]
            assert resp["X-Content-Type-Options"] == "nosniff"

            # Validar ZIP OOXML válido y legible con defusedxml
            with zipfile.ZipFile(io.BytesIO(resp.content), "r") as zf:
                names = set(zf.namelist())
                assert {
                    "[Content_Types].xml",
                    "_rels/.rels",
                    "xl/workbook.xml",
                    "xl/_rels/workbook.xml.rels",
                    "xl/styles.xml",
                    "xl/worksheets/sheet1.xml",
                }.issubset(names)
                sheet_root = DET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
                assert sheet_root.tag.endswith("worksheet")
                if slug == "libro-mayor-auxiliar":
                    raw_xml = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
                    # CWE-1236: '=' escapado con apóstrofo inicial
                    assert "'=FORMULA_INJ" in raw_xml

            # Cross-tenant -> 404
            r_b = client_b.get(f"/api/contabilidad/reportes/{slug}/?empresa_id={emp_id}&formato=xlsx")
            assert r_b.status_code == 404


class TestPDFsPR105:
    def test_cuatro_pdfs_oc_pedido_nota_venta_y_pago(self, client_a, client_b, empresa_a, moneda_usd, metodo_efectivo):
        from apps.compras.models import DetalleOrdenCompra, OrdenCompra
        from apps.core.models import Contacto
        from apps.crm.models import Cliente
        from apps.finanzas.models import CuentaBancariaEmpresa, Pago
        from apps.inventario.models import CategoriaProducto, Producto, UnidadMedida
        from apps.proveedores.models import Proveedor
        from apps.ventas.models import DetalleNotaVenta, DetallePedido, NotaVenta, Pedido

        cat = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Lubricantes")
        uom = UnidadMedida.objects.create(
            id_empresa=empresa_a,
            nombre="Unidad",
            abreviatura="UND",
            tipo="CANTIDAD",
        )
        prod = Producto.objects.create(
            id_empresa=empresa_a,
            id_categoria=cat,
            id_unidad_medida_base=uom,
            id_moneda_precio=moneda_usd,
            nombre_producto="Aceite 20W50 & Filtro <Premium>",
            sku="PRD-PDF-1",
            precio_venta_sugerido=Decimal("15.00"),
        )
        prov = Proveedor.objects.create(
            id_empresa=empresa_a,
            razon_social="Suplidora & Logística C.A.",
            rif="J-40000111-2",
        )
        cli = Cliente.objects.create(
            id_empresa=empresa_a,
            razon_social="Comercial <Andes> & Cía",
            rif="J-30000999-1",
        )
        oc = OrdenCompra.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            numero_orden="OC-PDF-001",
            fecha_orden=datetime.date(2026, 6, 1),
            observaciones="Entrega urgente & verificada",
        )
        DetalleOrdenCompra.objects.create(
            id_orden_compra=oc,
            id_producto=prod,
            cantidad=Decimal("4"),
            precio_unitario=Decimal("12.50"),
            subtotal=Decimal("50.00"),
        )
        pedido = Pedido.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli,
            numero_pedido="PED-PDF-001",
            fecha_pedido=datetime.date(2026, 6, 2),
            observaciones="Despacho <matutino>",
        )
        DetallePedido.objects.create(
            id_pedido=pedido,
            id_producto=prod,
            cantidad=Decimal("2"),
            precio_unitario=Decimal("20.00"),
            subtotal=Decimal("40.00"),
        )
        nota = NotaVenta.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli,
            numero_nota="NV-PDF-001",
            fecha_nota=datetime.date(2026, 6, 3),
            ambito="GERENCIAL",
            observaciones="Control gerencial & entrega",
        )
        DetalleNotaVenta.objects.create(
            id_nota_venta=nota,
            id_producto=prod,
            cantidad=Decimal("3"),
            precio_unitario=Decimal("18.00"),
            subtotal=Decimal("54.00"),
        )
        banco = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre_banco="Mercantil",
            numero_cuenta="0105-0001-0002",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda_usd,
            saldo_actual=Decimal("1000.00"),
            activo=True,
        )
        contacto = Contacto.objects.create(id_empresa=empresa_a, nombre="Cliente & Asociados", rif="J-30111000-5")
        pago = Pago.objects.create(
            id_empresa=empresa_a,
            id_contacto=contacto,
            tipo_operacion="INGRESO",
            tipo_documento="FACTURA",
            fecha_pago=timezone.now(),
            monto=Decimal("125.75"),
            id_moneda=moneda_usd,
            tasa=Decimal("1.0000"),
            id_metodo_pago=metodo_efectivo,
            id_cuenta_bancaria=banco,
            referencia="REF-998877",
            observaciones="Pago total <verificado>",
        )

        rutas = [
            f"/api/compras/ordenes-compra/{oc.pk}/pdf/",
            f"/api/ventas/pedidos/{pedido.pk}/pdf/",
            f"/api/ventas/notas-venta/{nota.pk}/pdf/",
            f"/api/finanzas/pagos/{pago.pk}/pdf/",
        ]
        for url in rutas:
            r = client_a.get(url)
            assert r.status_code == 200, f"{url}: {r.content}"
            assert r["Content-Type"] == "application/pdf"
            assert r["X-Content-Type-Options"] == "nosniff"
            assert r.content.startswith(b"%PDF-")

            # Cross-tenant -> 404
            r_b = client_b.get(url)
            assert r_b.status_code == 404

        # Fallback ImportError -> 503 controlado sin fugas (R-CODE-8)
        for target, url in [
            ("apps.compras.pdf_orden_compra.generar_pdf_orden_compra", rutas[0]),
            ("apps.ventas.pdf_documentos.generar_pdf_pedido", rutas[1]),
            ("apps.finanzas.pdf_recibo_pago.generar_pdf_recibo_pago", rutas[3]),
        ]:
            with patch(target, side_effect=ImportError("no reportlab")):
                r_503 = client_a.get(url)
                assert r_503.status_code == 503
                assert "no reportlab" not in r_503.content.decode("utf-8")
