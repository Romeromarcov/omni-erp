"""
Pruebas API e integración PR-10.4:
- Gasto con id_centro_costo, id_proveedor, ambito (FISCAL/GERENCIAL) y R-CODE-1
- Adjunto en Gasto (POST subir / GET descargar autenticados, validación tamaño/extensión)
- Aprobación propaga centro_costo y ambito al asiento
- Pago directo de Gasto desde Caja virtual o CuentaBancariaEmpresa (saldo + MovimientoCajaBanco + AsientoContable PAGO_CXP)
- ReembolsoGasto sobre gasto APROBADO y CONTABILIZADO, filtro ?estado_gasto= multi-valor y pago real desde caja/banco
"""

import datetime
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.gastos.models import CategoriaGasto, Gasto


@pytest.fixture
def entorno_gastos(db, empresa_a, empresa_b, user_a, moneda_usd):
    from apps.contabilidad.models import CentroCosto, DiarioContable, MapeoContable, PlanCuentas
    from apps.finanzas.models import Caja, CuentaBancariaEmpresa, MetodoPago
    from apps.proveedores.models import Proveedor

    cat = CategoriaGasto.objects.create(id_empresa=empresa_a, nombre_categoria="Combustible", activo=True)
    prov = Proveedor.objects.create(id_empresa=empresa_a, razon_social="Estación Norte CA", rif="J-30111222-3")
    cc = CentroCosto.objects.create(
        id_empresa=empresa_a,
        codigo="CC-LOG-01",
        nombre="Logística Nacional",
        tipo="LOGISTICA",
    )
    cc_b = CentroCosto.objects.create(
        id_empresa=empresa_b,
        codigo="CC-B-01",
        nombre="Centro B",
        tipo="OPERATIVO",
    )
    prov_b = Proveedor.objects.create(id_empresa=empresa_b, razon_social="Proveedor B", rif="J-99999999-0")

    empresa_a.contabilidad_activa = True
    empresa_a.save(update_fields=["contabilidad_activa"])

    DiarioContable.objects.get_or_create(
        id_empresa=empresa_a,
        tipo="COMPRAS",
        defaults={"codigo": "COMP", "nombre": "Diario Compras", "activo": True},
    )
    cta_gasto = PlanCuentas.objects.create(
        id_empresa=empresa_a,
        codigo_cuenta="6.1.01",
        nombre_cuenta="Gastos Operativos",
        tipo_cuenta="GASTO",
        naturaleza="DEUDORA",
        nivel=3,
    )
    cta_cxp = PlanCuentas.objects.create(
        id_empresa=empresa_a,
        codigo_cuenta="2.1.01",
        nombre_cuenta="Cuentas por Pagar",
        tipo_cuenta="PASIVO",
        naturaleza="ACREEDORA",
        nivel=3,
    )
    cta_banco = PlanCuentas.objects.create(
        id_empresa=empresa_a,
        codigo_cuenta="1.1.02",
        nombre_cuenta="Banco Nacional",
        tipo_cuenta="ACTIVO",
        naturaleza="DEUDORA",
        nivel=3,
    )
    MapeoContable.objects.create(
        id_empresa=empresa_a,
        tipo_asiento="GASTO",
        cuenta_debe=cta_gasto,
        cuenta_haber=cta_cxp,
    )
    MapeoContable.objects.create(
        id_empresa=empresa_a,
        tipo_asiento="PAGO_CXP",
        cuenta_debe=cta_cxp,
        cuenta_haber=cta_banco,
    )

    caja = Caja.objects.create(
        empresa=empresa_a,
        nombre="Caja Chica USD",
        tipo_caja="MATRIZ",
        moneda=moneda_usd,
        saldo_actual=Decimal("500.00"),
        activa=True,
    )
    banco = CuentaBancariaEmpresa.objects.create(
        id_empresa=empresa_a,
        nombre_banco="Banesco",
        numero_cuenta="0134-0001-00-00001",
        tipo_cuenta="CORRIENTE",
        id_moneda=moneda_usd,
        saldo_actual=Decimal("1000.00"),
        activo=True,
    )
    caja_b = Caja.objects.create(
        empresa=empresa_b,
        nombre="Caja B",
        tipo_caja="MATRIZ",
        moneda=moneda_usd,
        saldo_actual=Decimal("500.00"),
        activa=True,
    )
    metodo = MetodoPago.objects.create(empresa=empresa_a, nombre_metodo="Transferencia", tipo_metodo="ELECTRONICO")

    return {
        "empresa": empresa_a,
        "categoria": cat,
        "proveedor": prov,
        "proveedor_b": prov_b,
        "cc": cc,
        "cc_b": cc_b,
        "moneda": moneda_usd,
        "caja": caja,
        "caja_b": caja_b,
        "banco": banco,
        "metodo": metodo,
    }


class TestGastosPR104:
    def test_centro_costo_proveedor_adjunto_y_rcode1(self, client_a, client_b, entorno_gastos):
        from apps.contabilidad.models import AsientoContable, DetalleAsiento

        empresa = entorno_gastos["empresa"]
        cat = entorno_gastos["categoria"]
        prov = entorno_gastos["proveedor"]
        cc = entorno_gastos["cc"]
        moneda = entorno_gastos["moneda"]

        # R-CODE-1: centro de costo o proveedor de otro tenant -> 400
        assert (
            client_a.post(
                "/api/gastos/gastos/",
                {
                    "id_empresa": str(empresa.pk),
                    "fecha_gasto": "2026-12-01",
                    "descripcion": "Flete",
                    "monto": "50.00",
                    "monto_iva": "0.00",
                    "id_moneda": str(moneda.pk),
                    "id_categoria_gasto": str(cat.pk),
                    "id_centro_costo": str(entorno_gastos["cc_b"].pk),
                },
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/gastos/gastos/",
                {
                    "id_empresa": str(empresa.pk),
                    "fecha_gasto": "2026-12-01",
                    "descripcion": "Flete",
                    "monto": "50.00",
                    "monto_iva": "0.00",
                    "id_moneda": str(moneda.pk),
                    "id_categoria_gasto": str(cat.pk),
                    "id_proveedor": str(entorno_gastos["proveedor_b"].pk),
                },
                format="json",
            ).status_code
            == 400
        )

        # Creación válida con proveedor, centro_costo y ambito GERENCIAL
        r_create = client_a.post(
            "/api/gastos/gastos/",
            {
                "id_empresa": str(empresa.pk),
                "fecha_gasto": "2026-12-01",
                "descripcion": "Gasolina ruta Maracay",
                "monto": "80.00",
                "monto_iva": "0.00",
                "id_moneda": str(moneda.pk),
                "id_categoria_gasto": str(cat.pk),
                "id_proveedor": str(prov.pk),
                "id_centro_costo": str(cc.pk),
                "ambito": "GERENCIAL",
                "tiene_factura": True,
                "numero_factura": "FAC-G-1",
            },
            format="json",
        )
        assert r_create.status_code == 201, r_create.json()
        data = r_create.json()
        gid = data["id_gasto"]
        assert data["centro_costo_nombre"] == "Logística Nacional"
        assert data["proveedor_nombre"] == "Estación Norte CA"
        assert data["tiene_adjunto"] is False

        # Descargar adjunto cuando no existe -> 404
        assert client_a.get(f"/api/gastos/gastos/{gid}/adjunto/").status_code == 404

        # Extensión prohibida -> 400
        bad_file = SimpleUploadedFile("script.exe", b"MZ", content_type="application/octet-stream")
        assert (
            client_a.post(f"/api/gastos/gastos/{gid}/adjunto/", {"archivo": bad_file}, format="multipart").status_code
            == 400
        )

        # Sin archivo -> 400
        assert client_a.post(f"/api/gastos/gastos/{gid}/adjunto/", {}, format="multipart").status_code == 400

        # Subida válida PDF y descarga 200
        pdf = SimpleUploadedFile("recibo.pdf", b"%PDF-1.4\ntest", content_type="application/pdf")
        r_up = client_a.post(f"/api/gastos/gastos/{gid}/adjunto/", {"archivo": pdf}, format="multipart")
        assert r_up.status_code == 200, r_up.json()
        assert r_up.json()["tiene_adjunto"] is True
        assert r_up.json()["adjunto_nombre"] == "recibo.pdf"

        r_dl = client_a.get(f"/api/gastos/gastos/{gid}/adjunto/")
        assert r_dl.status_code == 200
        try:
            assert b"".join(r_dl.streaming_content).startswith(b"%PDF-1.4")
        finally:
            stream = getattr(r_dl, "file_to_stream", None)
            if stream is not None:
                stream.close()
        assert client_b.get(f"/api/gastos/gastos/{gid}/adjunto/").status_code == 404

        # Limpiar archivo físico tras verificar
        Gasto.objects.get(pk=gid).adjunto.delete(save=False)

        # Aprobar propaga ambito + id_centro_costo al asiento y detalles
        r_aprob = client_a.post(f"/api/gastos/gastos/{gid}/aprobar/", {}, format="json")
        assert r_aprob.status_code == 200, r_aprob.json()
        assert r_aprob.json()["estado_gasto"] == "CONTABILIZADO"

        asiento = AsientoContable.objects.get(
            id_empresa=empresa, nombre_modelo_origen="Gasto", id_documento_origen=gid
        )
        assert asiento.ambito == "GERENCIAL"
        detalles = DetalleAsiento.objects.filter(id_asiento=asiento)
        assert detalles.count() == 2
        assert all(d.id_centro_costo_id == cc.pk for d in detalles)

    def test_pagar_gasto_desde_caja_y_banco_y_filtros(self, client_a, entorno_gastos):
        from apps.contabilidad.models import AsientoContable
        from apps.finanzas.models import MovimientoCajaBanco

        empresa = entorno_gastos["empresa"]
        cat = entorno_gastos["categoria"]
        moneda = entorno_gastos["moneda"]
        caja = entorno_gastos["caja"]
        banco = entorno_gastos["banco"]

        g1 = Gasto.objects.create(
            id_empresa=empresa,
            fecha_gasto=datetime.date(2026, 12, 1),
            descripcion="Peaje autopista",
            monto=Decimal("120.00"),
            monto_iva=Decimal("0.00"),
            id_moneda=moneda,
            id_categoria_gasto=cat,
            id_centro_costo=entorno_gastos["cc"],
            ambito="GERENCIAL",
            estado_gasto="PENDIENTE_APROBACION",
        )
        # No se puede pagar PENDIENTE_APROBACION
        assert (
            client_a.post(f"/api/gastos/gastos/{g1.pk}/pagar/", {"id_caja": str(caja.pk)}, format="json").status_code
            == 400
        )

        client_a.post(f"/api/gastos/gastos/{g1.pk}/aprobar/", {}, format="json")

        # Validaciones de pago -> 400
        assert client_a.post(f"/api/gastos/gastos/{g1.pk}/pagar/", {}, format="json").status_code == 400
        assert (
            client_a.post(
                f"/api/gastos/gastos/{g1.pk}/pagar/",
                {"id_caja": str(caja.pk), "id_cuenta_bancaria": str(banco.pk)},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/gastos/gastos/{g1.pk}/pagar/",
                {"id_caja": str(entorno_gastos["caja_b"].pk)},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/gastos/gastos/{g1.pk}/pagar/",
                {"id_caja": str(caja.pk), "fecha_pago": "invalida"},
                format="json",
            ).status_code
            == 400
        )

        # Pago real desde Caja
        r_pay = client_a.post(
            f"/api/gastos/gastos/{g1.pk}/pagar/",
            {"id_caja": str(caja.pk), "referencia": "REC-104", "fecha_pago": "2026-12-01"},
            format="json",
        )
        assert r_pay.status_code == 200, r_pay.json()
        assert r_pay.json()["estado_gasto"] == "PAGADO"
        assert r_pay.json()["fecha_pago"] == "2026-12-01"

        caja.refresh_from_db()
        assert caja.saldo_actual == Decimal("380.00")
        mov = MovimientoCajaBanco.objects.get(pk=r_pay.json()["movimiento_id"])
        assert mov.tipo_movimiento == "EGRESO"
        assert mov.saldo_anterior == Decimal("500.00")
        assert mov.saldo_nuevo == Decimal("380.00")
        assert AsientoContable.objects.filter(pk=r_pay.json()["asiento_id"]).exists()

        # Reembolso sobre gasto CONTABILIZADO + filtro multi-valor ?estado_gasto=APROBADO,CONTABILIZADO
        g2 = Gasto.objects.create(
            id_empresa=empresa,
            fecha_gasto=datetime.date(2026, 12, 1),
            descripcion="Compra insumos",
            monto=Decimal("250.00"),
            monto_iva=Decimal("0.00"),
            id_moneda=moneda,
            id_categoria_gasto=cat,
            ambito="GERENCIAL",
            estado_gasto="PENDIENTE_APROBACION",
        )
        client_a.post(f"/api/gastos/gastos/{g2.pk}/aprobar/", {}, format="json")

        r_list = client_a.get("/api/gastos/gastos/?estado_gasto=APROBADO,CONTABILIZADO")
        assert r_list.status_code == 200
        assert any(row["id_gasto"] == str(g2.pk) for row in r_list.json()["results"])
        assert client_a.get("/api/gastos/gastos/?estado_gasto=NOEXISTE").status_code == 400

        # Crear reembolso con cuenta bancaria y procesar pago
        r_reemb = client_a.post(
            "/api/gastos/reembolsos-gasto/",
            {
                "id_empresa": str(empresa.pk),
                "id_gasto": str(g2.pk),
                "monto_reembolso": "250.00",
                "fecha_reembolso": "2026-12-01",
                "id_moneda": str(moneda.pk),
                "id_metodo_pago": str(entorno_gastos["metodo"].pk),
                "id_cuenta_bancaria": str(banco.pk),
                "estado_reembolso": "PENDIENTE",
            },
            format="json",
        )
        assert r_reemb.status_code == 201, r_reemb.json()
        rid = r_reemb.json()["id_reembolso"]

        r_proc = client_a.post(
            f"/api/gastos/reembolsos-gasto/{rid}/procesar_pago/",
            {"referencia": "TRF-REEMB-1"},
            format="json",
        )
        assert r_proc.status_code == 200, r_proc.json()
        assert r_proc.json()["estado_reembolso"] == "PAGADO"
        assert r_proc.json()["id_movimiento_pago"] is not None

        banco.refresh_from_db()
        assert banco.saldo_actual == Decimal("750.00")
        g2.refresh_from_db()
        assert g2.estado_gasto == "REEMBOLSADO"

    def test_edge_cases_pagos_filtros_iva_y_periodo_cerrado(self, client_a, entorno_gastos):
        from apps.contabilidad.models import AsientoContable, MapeoContable, PlanCuentas
        from apps.finanzas.models import Caja, CuentaBancariaEmpresa, Moneda
        from apps.fiscal.models import PeriodoFiscal

        moneda_ves, _ = Moneda.objects.get_or_create(
            codigo_iso="VES",
            defaults={"nombre": "Bolívar Digital", "simbolo": "Bs."},
        )

        empresa = entorno_gastos["empresa"]
        cat = entorno_gastos["categoria"]
        moneda = entorno_gastos["moneda"]
        caja = entorno_gastos["caja"]
        banco = entorno_gastos["banco"]
        cc = entorno_gastos["cc"]
        prov = entorno_gastos["proveedor"]

        # Mapear GASTO_IVA y probar gasto con IVA > 0 + filtros + reemplazo de adjunto + oversize
        cta_iva = PlanCuentas.objects.create(
            id_empresa=empresa,
            codigo_cuenta="1.1.09",
            nombre_cuenta="IVA Crédito Fiscal",
            tipo_cuenta="ACTIVO",
            naturaleza="DEUDORA",
            nivel=3,
        )
        MapeoContable.objects.create(
            id_empresa=empresa,
            tipo_asiento="GASTO_IVA",
            cuenta_debe=cta_iva,
            cuenta_haber=PlanCuentas.objects.filter(id_empresa=empresa, codigo_cuenta="2.1.01").first(),
        )
        g = Gasto.objects.create(
            id_empresa=empresa,
            fecha_gasto=datetime.date(2026, 12, 1),
            descripcion="Servicio técnico con IVA",
            monto=Decimal("116.00"),
            monto_iva=Decimal("16.00"),
            id_moneda=moneda,
            id_categoria_gasto=cat,
            id_centro_costo=cc,
            id_proveedor=prov,
            ambito="FISCAL",
            estado_gasto="PENDIENTE_APROBACION",
        )
        pdf1 = SimpleUploadedFile("doc1.pdf", b"%PDF-1.4\n1", content_type="application/pdf")
        assert (
            client_a.post(f"/api/gastos/gastos/{g.pk}/adjunto/", {"archivo": pdf1}, format="multipart").status_code
            == 200
        )
        pdf2 = SimpleUploadedFile("doc2.pdf", b"%PDF-1.4\n2", content_type="application/pdf")
        assert (
            client_a.post(f"/api/gastos/gastos/{g.pk}/adjunto/", {"archivo": pdf2}, format="multipart").status_code
            == 200
        )
        Gasto.objects.get(pk=g.pk).adjunto.delete(save=False)

        # Oversized adjunto (>10 MB) -> 400
        big = SimpleUploadedFile("big.pdf", b"x" * (10 * 1024 * 1024 + 10), content_type="application/pdf")
        assert (
            client_a.post(f"/api/gastos/gastos/{g.pk}/adjunto/", {"archivo": big}, format="multipart").status_code
            == 400
        )

        # Aprobar genera GASTO y GASTO_IVA
        assert client_a.post(f"/api/gastos/gastos/{g.pk}/aprobar/", {}, format="json").status_code == 200
        assert (
            AsientoContable.objects.filter(
                id_empresa=empresa, nombre_modelo_origen="Gasto", id_documento_origen=g.pk
            ).count()
            == 2
        )

        # Filtros GET
        r_flt = client_a.get(
            f"/api/gastos/gastos/?id_categoria_gasto={cat.pk}&id_centro_costo={cc.pk}&id_proveedor={prov.pk}"
        )
        assert r_flt.status_code == 200
        assert any(row["id_gasto"] == str(g.pk) for row in r_flt.json()["results"])
        assert client_a.get("/api/gastos/gastos/?estado_gasto=bad%00").status_code == 400

        # Período cerrado bloquea pagar gasto FISCAL
        PeriodoFiscal.objects.create(id_empresa=empresa, año=2025, mes=1, cerrado=True)
        assert (
            client_a.post(
                f"/api/gastos/gastos/{g.pk}/pagar/",
                {"id_caja": str(caja.pk), "fecha_pago": "2025-01-15"},
                format="json",
            ).status_code
            == 400
        )

        # Validaciones UUID, inactivos, moneda distinta y saldo insuficiente
        assert (
            client_a.post(f"/api/gastos/gastos/{g.pk}/pagar/", {"id_caja": "bad-uuid"}, format="json").status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/gastos/gastos/{g.pk}/pagar/", {"id_cuenta_bancaria": "bad-uuid"}, format="json"
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                f"/api/gastos/gastos/{g.pk}/pagar/",
                {"id_cuenta_bancaria": "00000000-0000-0000-0000-000000000000"},
                format="json",
            ).status_code
            == 400
        )

        caja_inactiva = Caja.objects.create(
            empresa=empresa,
            nombre="Inactiva",
            tipo_caja="MATRIZ",
            moneda=moneda,
            saldo_actual=Decimal("999.00"),
            activa=False,
        )
        caja_ves = Caja.objects.create(
            empresa=empresa,
            nombre="VES",
            tipo_caja="MATRIZ",
            moneda=moneda_ves,
            saldo_actual=Decimal("999.00"),
            activa=True,
        )
        caja_pobre = Caja.objects.create(
            empresa=empresa,
            nombre="Pobre",
            tipo_caja="MATRIZ",
            moneda=moneda,
            saldo_actual=Decimal("1.00"),
            activa=True,
        )
        for bad_c in (caja_inactiva, caja_ves, caja_pobre):
            assert (
                client_a.post(
                    f"/api/gastos/gastos/{g.pk}/pagar/", {"id_caja": str(bad_c.pk)}, format="json"
                ).status_code
                == 400
            )

        b_inactivo = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa,
            nombre_banco="B-Inact",
            numero_cuenta="0001-1",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda,
            saldo_actual=Decimal("999.00"),
            activo=False,
        )
        b_ves = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa,
            nombre_banco="B-VES",
            numero_cuenta="0001-2",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda_ves,
            saldo_actual=Decimal("999.00"),
            activo=True,
        )
        b_pobre = CuentaBancariaEmpresa.objects.create(
            id_empresa=empresa,
            nombre_banco="B-Pobre",
            numero_cuenta="0001-3",
            tipo_cuenta="CORRIENTE",
            id_moneda=moneda,
            saldo_actual=Decimal("1.00"),
            activo=True,
        )
        for bad_b in (b_inactivo, b_ves, b_pobre):
            assert (
                client_a.post(
                    f"/api/gastos/gastos/{g.pk}/pagar/",
                    {"id_cuenta_bancaria": str(bad_b.pk)},
                    format="json",
                ).status_code
                == 400
            )

        # Pago exitoso de Gasto desde CuentaBancariaEmpresa
        r_pay_b = client_a.post(
            f"/api/gastos/gastos/{g.pk}/pagar/",
            {"id_cuenta_bancaria": str(banco.pk), "fecha_pago": "2026-12-01", "referencia": "TRF-BANK-1"},
            format="json",
        )
        assert r_pay_b.status_code == 200, r_pay_b.json()
        banco.refresh_from_db()
        assert banco.saldo_actual == Decimal("884.00")

        # Reembolso validations & filtros & closed fiscal period
        base_reemb = {
            "id_empresa": str(empresa.pk),
            "id_gasto": str(g.pk),
            "monto_reembolso": "50.00",
            "fecha_reembolso": "2025-01-15",
            "id_moneda": str(moneda.pk),
            "id_metodo_pago": str(entorno_gastos["metodo"].pk),
            "estado_reembolso": "PENDIENTE",
        }
        assert (
            client_a.post(
                "/api/gastos/reembolsos-gasto/",
                {**base_reemb, "id_caja": str(caja.pk), "id_cuenta_bancaria": str(banco.pk)},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/gastos/reembolsos-gasto/",
                {**base_reemb, "id_caja": str(entorno_gastos["caja_b"].pk)},
                format="json",
            ).status_code
            == 400
        )
        assert client_a.get("/api/gastos/reembolsos-gasto/?estado_reembolso=PENDIENTE").status_code == 200
        assert client_a.get("/api/gastos/reembolsos-gasto/?estado_reembolso=BAD").status_code == 400
        assert client_a.get("/api/gastos/reembolsos-gasto/?estado_reembolso=bad%00").status_code == 400
        assert client_a.get(f"/api/gastos/reembolsos-gasto/?id_gasto={g.pk}").status_code == 200

        r_r_closed = client_a.post("/api/gastos/reembolsos-gasto/", base_reemb, format="json")
        assert r_r_closed.status_code == 201
        rid_c = r_r_closed.json()["id_reembolso"]
        assert (
            client_a.post(
                f"/api/gastos/reembolsos-gasto/{rid_c}/procesar_pago/",
                {"id_caja": str(caja.pk)},
                format="json",
            ).status_code
            == 400
        )

        # Reembolso con id_caja válida de la propia empresa (verifica empresa_attr="empresa_id")
        caja_antes = Caja.objects.get(pk=caja.pk).saldo_actual
        r_reemb_caja = client_a.post(
            "/api/gastos/reembolsos-gasto/",
            {
                **base_reemb,
                "fecha_reembolso": "2026-12-01",
                "monto_reembolso": "30.00",
                "id_caja": str(caja.pk),
            },
            format="json",
        )
        assert r_reemb_caja.status_code == 201, r_reemb_caja.json()
        rid_caja = r_reemb_caja.json()["id_reembolso"]
        r_proc_caja = client_a.post(
            f"/api/gastos/reembolsos-gasto/{rid_caja}/procesar_pago/",
            {},
            format="json",
        )
        assert r_proc_caja.status_code == 200, r_proc_caja.json()
        caja.refresh_from_db()
        assert caja.saldo_actual == caja_antes - Decimal("30.00")
