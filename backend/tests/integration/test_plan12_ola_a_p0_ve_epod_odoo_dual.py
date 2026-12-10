"""Suite exhaustiva Plan 12 — Ola A: Fixes P0 VE (RIF Mód 11, Control NC, ISLR 87/UT/Tarifa 2/XML), ePOD Parcial y Conector Dual Odoo 18 / Odoo 20 GS360."""

from __future__ import annotations

import uuid
import xml.etree.ElementTree as ET
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from apps.cxc_lubrikca.services.odoo_reader import LubrikcaOdooReader
from apps.fiscal.catalogo_islr_seniat import (
    CATALOGO_ISLR_SENIAT_87,
    calcular_tarifa_2_islr,
    cargar_catalogo_islr_seniat,
    obtener_valor_ut,
)
from apps.fiscal.libros_seniat import generar_libro_ventas_txt
from apps.fiscal.models import (
    ConceptoRetencionISLR,
    ConfiguracionFiscalEmpresa,
    UnidadTributaria,
)
from apps.fiscal.pdf_factura import generar_pdf_nota_credito_fiscal
from apps.fiscal.services_retenciones import (
    RetencionFiscalError,
    emitir_retencion_islr,
    generar_xml_retenciones_islr_seniat,
)
from apps.integration_hub.connectors.odoo.client import OdooXMLRPCClient
from apps.integration_hub.connectors.odoo.connector import OdooConnector
from apps.integration_hub.connectors.odoo.schema_detector import (
    detectar_campos_modelo,
    esquema_g360_disponible,
    mapear_tipo_persona_g360,
)
from apps.localizacion.validadores import ValidadorFiscalVE
from apps.localizacion_ve.validators import (
    FACTORES_LETRA_RIF,
    calcular_digito_rif,
    normalizar_o_autocompletar_rif,
    normalizar_rif,
    validar_rif,
    verificar_digito_rif,
)
from apps.migracion_datos.migrador_1click import OdooReadOnlyGuard
from tests.factories.core import EmpresaFactory, UsuariosFactory

pytestmark = [pytest.mark.django_db]


# ══════════════════════════════════════════════════════════════════════════════
# 1. FIX P0-1: Algoritmo Oficial SENIAT Módulo 11 de RIF (V, E, J, P, G, C)
# ══════════════════════════════════════════════════════════════════════════════


class TestRifSeniatModulo11:
    def test_factores_oficiales_y_casos_reales_por_letra_y_resto(self):
        assert FACTORES_LETRA_RIF == {"V": 1, "E": 2, "J": 3, "P": 4, "G": 5, "C": 6}

        # Casos reales / verificados matemáticamente con pesos [4, 3, 2, 7, 6, 5, 4, 3, 2]:
        # J-00002967-9 (CANTV): 3*4 + 0+0+0+0 + 2*5 + 9*4 + 6*3 + 7*2 = 12+10+36+18+14 = 90 -> 90%11=2 -> 11-2=9
        assert calcular_digito_rif("J00002967") == 9
        assert verificar_digito_rif("J-00002967-9") is True
        assert verificar_digito_rif("J-00002967-8") is False

        # J-20000000-0 (PDVSA / G-20000001-?): verifiquemos las 6 letras V, E, J, P, G, C
        casos_letras = [
            ("V", "12345678"),
            ("E", "82345678"),
            ("J", "31234567"),
            ("P", "00123456"),
            ("G", "20000001"),
            ("C", "40123456"),
        ]
        for letra, cuerpo in casos_letras:
            dv = calcular_digito_rif(f"{letra}-{cuerpo}")
            rif_completo = f"{letra}-{cuerpo}-{dv}"
            assert validar_rif(rif_completo) is True
            assert verificar_digito_rif(rif_completo) is True
            assert normalizar_rif(f"{letra.lower()}{cuerpo}{dv}") == rif_completo
            dv_malo = (dv + 1) % 10
            assert verificar_digito_rif(f"{letra}-{cuerpo}-{dv_malo}") is False

        # Cubrir todos los restos posibles (resto 0 -> DV 0, resto 1 -> DV 0, resto 2..10 -> 11 - resto)
        restos_vistos: set[int] = set()
        for n in range(0, 120):
            cuerpo = f"{n:08d}"
            pesos_cuerpo = [3, 2, 7, 6, 5, 4, 3, 2]
            suma = 3 * 4 + sum(int(d) * p for d, p in zip(cuerpo, pesos_cuerpo, strict=True))
            resto = suma % 11
            restos_vistos.add(resto)
            esperado = 0 if resto in (0, 1) else 11 - resto
            assert calcular_digito_rif(f"J{cuerpo}") == esperado
            assert verificar_digito_rif(f"J-{cuerpo}-{esperado}") is True
        assert restos_vistos == set(range(11))

    def test_autocompletado_y_error_con_digito_sugerido(self):
        # 8 dígitos sin verificador -> calcula y anexa el 9.º dígito
        dv_j = calcular_digito_rif("J31234567")
        assert normalizar_o_autocompletar_rif("j-31234567") == f"J31234567{dv_j}"
        assert normalizar_o_autocompletar_rif("J31234567", verificar_modulo11=True) == f"J31234567{dv_j}"
        assert normalizar_o_autocompletar_rif("C-40123456") == f"C40123456{calcular_digito_rif('C40123456')}"

        # 9 dígitos válidos con verificar_modulo11=True
        assert normalizar_o_autocompletar_rif("J-00002967-9", verificar_modulo11=True) == "J000029679"

        # 9 dígitos con verificador inválido y verificar_modulo11=True -> ValidationError con sugerencia explícita
        with pytest.raises(DjangoValidationError) as exc_info:
            normalizar_o_autocompletar_rif("J-00002967-4", verificar_modulo11=True)
        assert "Dígito verificador RIF inválido para J000029674" in str(exc_info.value)
        assert "dígito esperado: 9 (J000029679)" in str(exc_info.value)

        # Entradas inválidas / NUL / vacías / 7 dígitos con guion y RIF completo en calcular_digito_rif
        assert calcular_digito_rif("V-1234567") == calcular_digito_rif("V01234567")
        assert calcular_digito_rif("J-00002967-9") == 9
        assert validar_rif("V-1234567-0") is True
        assert validar_rif(None) is False  # type: ignore[arg-type]
        for invalido in ("", "   ", "X-12345678-9", "J-123", "J1234567\x008"):
            with pytest.raises(DjangoValidationError):
                normalizar_o_autocompletar_rif(invalido, verificar_modulo11=True)
        with pytest.raises(ValueError):
            calcular_digito_rif("X12345678")
        with pytest.raises(ValueError):
            calcular_digito_rif("")
        with pytest.raises(ValueError):
            calcular_digito_rif("J123\x00")
        assert verificar_digito_rif("INVALIDO") is False

    def test_validador_fiscal_ve_soporta_c_autocompletado_y_validar_estricto(self):
        val = ValidadorFiscalVE()
        dv_c = calcular_digito_rif("C40123456")
        assert val.validar(f"C-40123456-{dv_c}") is True
        assert val.validar_estricto(f"C-40123456-{dv_c}") is True
        assert val.validar_estricto(f"C-40123456-{(dv_c + 1) % 10}") is False
        assert val.validar("J-00002967-9", verificar_modulo11=True) is True
        assert val.validar("J-00002967-1", verificar_modulo11=True) is False

        # Autocompletado en normalizar estricto cuando vienen letra + 8 dígitos
        assert val.normalizar("J31234567") == f"J-31234567-{calcular_digito_rif('J31234567')}"
        assert val.normalizar("c-40123456") == f"C-40123456-{dv_c}"
        # Modo flexible CRM sin autocompletar por defecto conserva base sin DV
        assert val.normalizar("J-77889900", estricto=False) == "J-77889900"
        assert val.normalizar("V-1234567-0") == "V-01234567-0"
        assert val.normalizar("J-77889900", estricto=False, autocompletar=True) == (
            f"J-77889900-{calcular_digito_rif('J77889900')}"
        )
        with pytest.raises(ValueError):
            val.normalizar("J-00002967-1", verificar_modulo11=True)
        assert "V/J/E/G/P/C" in val.mensaje_error("es")
        assert "V/J/E/G/P/C" in val.mensaje_error("en")


# ══════════════════════════════════════════════════════════════════════════════
# 2. FIX P0-2: Correlativo Propio de numero_control en NotaCreditoFiscal y PDF
# ══════════════════════════════════════════════════════════════════════════════


class TestNotaCreditoNumeroControlPropio:
    def test_nc_fiscal_consume_numero_control_propio_pdf_y_libro_seniat(self, moneda_usd):
        from apps.almacenes.models import Almacen
        from apps.crm.models import Cliente
        from apps.finanzas.models import CajaFisica, MetodoPago, SesionCajaFisica
        from apps.inventario.models import CategoriaProducto, Producto, UnidadMedida
        from apps.inventario.services import registrar_movimiento
        from apps.ventas.models import DetalleNotaVenta, FacturaFiscal, NotaVenta
        from apps.ventas.services import (
            VentaError,
            _formatear_control_fiscal_local,
            confirmar_nota_venta,
            emitir_factura_fiscal,
            obtener_siguiente_numero_control_fiscal,
            registrar_devolucion_pos,
        )

        empresa = EmpresaFactory(
            pais_codigo_iso="VE",
            identificador_fiscal="J-00002967-9",
            id_moneda_base=moneda_usd,
            contabilidad_activa=False,
        )
        user = UsuariosFactory(is_staff=True, is_superuser=True)
        user.empresas.add(empresa)

        alm = Almacen.objects.create(id_empresa=empresa, nombre_almacen="Principal VE", codigo_almacen="ALM-NC1")
        um = UnidadMedida.objects.create(id_empresa=empresa, nombre="Unidad", abreviatura="UND", tipo="CANTIDAD")
        cat = CategoriaProducto.objects.create(id_empresa=empresa, nombre_categoria="General")
        prod = Producto.objects.create(
            id_empresa=empresa,
            nombre_producto="Filtro Aceite VE",
            sku="FIL-VE-01",
            id_categoria=cat,
            id_unidad_medida_base=um,
            id_moneda_precio=moneda_usd,
            precio_venta_sugerido=Decimal("10.00"),
            costo_promedio=Decimal("5.00"),
        )
        registrar_movimiento(
            empresa=empresa,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod,
            cantidad=Decimal("50"),
            almacen_destino=alm,
            costo_unitario=Decimal("5.00"),
            usuario=user,
        )
        cliente = Cliente.objects.create(
            id_empresa=empresa,
            razon_social="Repuestos Orinoco CA",
            rif="J-00002967-9",
        )
        metodo = MetodoPago.objects.create(
            nombre_metodo="Efectivo USD Ola A",
            tipo_metodo="EFECTIVO",
            es_publico=True,
        )
        caja = CajaFisica.objects.create(
            empresa=empresa,
            nombre="Caja NC Ola A",
            identificador_dispositivo="POS-NC-OLA-A",
        )
        SesionCajaFisica.objects.create(
            caja_fisica=caja,
            usuario=user,
            empresa=empresa,
            estado="ABIERTA",
        )
        hoy = timezone.localdate()
        nota = NotaVenta.objects.create(
            id_empresa=empresa,
            id_cliente=cliente,
            numero_nota="NV-NC-CTRL-01",
            fecha_nota=hoy,
            estado="BORRADOR",
        )
        det_nv = DetalleNotaVenta.objects.create(
            id_nota_venta=nota,
            id_producto=prod,
            cantidad=Decimal("10"),
            precio_unitario=Decimal("10.00"),
            subtotal=Decimal("100.00"),
        )
        confirmar_nota_venta(nota, alm, user)
        nota.refresh_from_db()

        res_fac = emitir_factura_fiscal(
            nota,
            numero_control="00-00000001",
            numero_factura="FAC-CTRL-0001",
            moneda=moneda_usd,
        )
        factura: FacturaFiscal = res_fac["factura"]
        assert factura.numero_control == "00-00000001"

        # Devolución parcial -> NotaCreditoFiscal DEBE obtener su propio numero_control != factura.numero_control
        res_dev = registrar_devolucion_pos(
            nota_venta=nota,
            lineas=[{"id_detalle": str(det_nv.id_detalle_nota_venta), "cantidad": "2"}],
            almacen=alm,
            usuario=user,
            metodo_pago=metodo,
            motivo="DEFECTO",
        )
        nc1 = res_dev["nota_credito_fiscal"]
        assert nc1 is not None
        assert nc1.numero_control != factura.numero_control
        assert nc1.numero_control == "00-00000002"

        # Segunda devolución parcial -> siguiente correlativo único secuencial
        res_dev2 = registrar_devolucion_pos(
            nota_venta=nota,
            lineas=[{"id_detalle": str(det_nv.id_detalle_nota_venta), "cantidad": "1"}],
            almacen=alm,
            usuario=user,
            metodo_pago=metodo,
            motivo="DEFECTO",
        )
        nc2 = res_dev2["nota_credito_fiscal"]
        assert nc2.numero_control != factura.numero_control
        assert nc2.numero_control != nc1.numero_control
        assert nc2.numero_control == "00-00000003"

        # Modo Imprenta Digital SIMULADO en ConfiguracionFiscalEmpresa
        ConfiguracionFiscalEmpresa.objects.update_or_create(
            id_empresa=empresa,
            defaults={"imprenta_digital_proveedor": "SIMULADO", "imprenta_digital_serie": "01"},
        )
        ctrl_imp = obtener_siguiente_numero_control_fiscal(
            empresa,
            tipo_documento="NOTA_CREDITO",
            referencia_documento="NC-IMP-01",
            evitar_colision=factura.numero_control,
        )
        assert ctrl_imp.startswith("01-")
        assert _formatear_control_fiscal_local("00", "01-00000099") == "01-00000099"

        ConfiguracionFiscalEmpresa.objects.update_or_create(
            id_empresa=empresa,
            defaults={
                "imprenta_digital_proveedor": "PROVEEDOR_DESCONOCIDO",
                "imprenta_digital_url": "https://imprenta-invalida.example.com",
            },
        )
        with pytest.raises(VentaError):
            obtener_siguiente_numero_control_fiscal(
                empresa,
                tipo_documento="NOTA_CREDITO",
                referencia_documento="NC-IMP-ERR",
            )

        # PDF de NotaCreditoFiscal (con y sin detalles + manejo ImportError 503) y endpoint REST /pdf/
        pdf_bytes = generar_pdf_nota_credito_fiscal(nc1)
        assert pdf_bytes.startswith(b"%PDF")
        nc2.detalles.all().delete()
        assert generar_pdf_nota_credito_fiscal(nc2).startswith(b"%PDF")

        api = APIClient()
        api.force_authenticate(user=user)
        r_pdf = api.get(f"/api/ventas/notas-credito-fiscal/{nc1.pk}/pdf/")
        assert r_pdf.status_code == 200
        assert r_pdf.content.startswith(b"%PDF")
        nc1.numero_nota_credito = 'NC/2026"01\r\n'
        nc1.save(update_fields=["numero_nota_credito"])
        r_pdf_san = api.get(f"/api/ventas/notas-credito-fiscal/{nc1.pk}/pdf/")
        assert r_pdf_san.status_code == 200
        assert 'filename="nota_credito_NC_2026_01__.pdf"' in r_pdf_san["Content-Disposition"]
        nc1.numero_nota_credito = "00000001"
        nc1.save(update_fields=["numero_nota_credito"])
        with patch("apps.fiscal.pdf_factura.generar_pdf_nota_credito_fiscal", side_effect=ImportError("no reportlab")):
            r_503 = api.get(f"/api/ventas/notas-credito-fiscal/{nc1.pk}/pdf/")
            assert r_503.status_code == 503

        # Libro de Ventas SENIAT TXT incluye factura con su control y NC con su propio control
        f_ini = min(factura.fecha_emision, nc1.fecha_emision)
        f_fin = max(factura.fecha_emision, nc1.fecha_emision)
        txt_libro = generar_libro_ventas_txt(empresa, f_ini, f_fin)
        assert "00-00000001|FAC-CTRL-0001" in txt_libro
        assert f"{nc1.numero_control}|{nc1.numero_nota_credito}" in txt_libro


# ══════════════════════════════════════════════════════════════════════════════
# 3. FIX P0-3: ISLR Decreto 1.808 (87 Códigos, UT RLS, Mínimo UT, Tarifa 2, XML ISO-8859-1)
# ══════════════════════════════════════════════════════════════════════════════


class TestISLRDecreto1808Completo:
    def test_catalogo_87_codigos_unidad_tributaria_minimo_ut_tarifa2_y_xml_iso88591(self, moneda_usd):
        from apps.core.models import Contacto

        assert len(CATALOGO_ISLR_SENIAT_87) == 87
        assert [row[0] for row in CATALOGO_ISLR_SENIAT_87] == [f"{i:03d}" for i in range(1, 88)]

        empresa_a = EmpresaFactory(
            pais_codigo_iso="VE", identificador_fiscal="J-00002967-9", id_moneda_base=moneda_usd
        )
        empresa_b = EmpresaFactory(
            pais_codigo_iso="VE", identificador_fiscal="J-31234567-6", id_moneda_base=moneda_usd
        )
        user_a = UsuariosFactory(is_staff=True, is_superuser=True)
        user_a.empresas.add(empresa_a)

        # Concepto personalizado fuera de 001..087 no debe borrarse
        ConceptoRetencionISLR.objects.update_or_create(
            codigo="999",
            defaults={
                "nombre": "Concepto Interno Personalizado",
                "tipo_persona_fiscal": "PJDO",
                "porcentaje_base_imponible": Decimal("100.00"),
                "porcentaje_retencion": Decimal("2.00"),
            },
        )
        ConceptoRetencionISLR.objects.filter(codigo="087").delete()
        res_seed = cargar_catalogo_islr_seniat(empresa_a, sobrescribir_existentes=True)
        assert res_seed["total_catalogo"] == 87
        assert res_seed["creados"] == 1
        assert ConceptoRetencionISLR.objects.filter(codigo__in=[f"{i:03d}" for i in range(1, 88)]).count() == 87
        assert ConceptoRetencionISLR.objects.filter(codigo="999").exists()

        from apps.fiscal.serializers_seniat import UnidadTributariaSerializer
        from rest_framework import serializers as drf_serializers

        with pytest.raises(drf_serializers.ValidationError):
            UnidadTributariaSerializer().validate_gaceta_oficial("GO\x00")
        with pytest.raises(ValueError):
            calcular_tarifa_2_islr(Decimal("100.00"), Decimal("0"))
        assert calcular_tarifa_2_islr(Decimal("0"), Decimal("10")) == (
            Decimal("0.0000"),
            Decimal("0.00"),
            Decimal("0.0000"),
        )

        # Management command idempotente + endpoint REST cargar-catalogo-seniat
        call_command("cargar_catalogo_islr_seniat")
        api = APIClient()
        api.force_authenticate(user=user_a)
        r_cat = api.post(
            "/api/fiscal/conceptos-islr/cargar-catalogo-seniat/",
            {"id_empresa": str(empresa_a.pk), "sobrescribir": "false"},
            format="json",
            HTTP_IDEMPOTENCY_KEY="islr-cat-87-1",
        )
        assert r_cat.status_code == 200
        assert r_cat.data["total_catalogo"] == 87
        assert r_cat.data["actualizados"] == 0

        # UnidadTributaria por vigencia y aislamiento tenant
        assert obtener_valor_ut(empresa_a, date(2026, 1, 10)) == Decimal("9.0000")
        ut_obj = UnidadTributaria.objects.create(
            id_empresa=empresa_a,
            gaceta_oficial="GO 42.623",
            fecha_vigencia=date(2025, 1, 1),
            valor=Decimal("9.0000"),
        )
        assert "9.0000" in str(ut_obj)

        r_ut_post = api.post(
            "/api/fiscal/unidades-tributarias/",
            {
                "id_empresa": str(empresa_a.pk),
                "gaceta_oficial": "GO 43.200",
                "fecha_vigencia": "2024-01-01",
                "valor": "9.0000",
            },
            format="json",
        )
        assert r_ut_post.status_code == 201
        ut_2024_id = r_ut_post.data["id_unidad_tributaria"]

        # [P0-1] valor <= 0 rechazado con HTTP 400 (no IntegrityError 500)
        for bad_val in ("0.0000", "-5.0000"):
            r_bad_val = api.post(
                "/api/fiscal/unidades-tributarias/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "gaceta_oficial": "GO CERO",
                    "fecha_vigencia": "2022-01-01",
                    "valor": bad_val,
                },
                format="json",
            )
            assert r_bad_val.status_code == 400

        # [P0-2] duplicado en (id_empresa, fecha_vigencia) en POST y PATCH -> HTTP 400 (no IntegrityError 500)
        r_dup_post = api.post(
            "/api/fiscal/unidades-tributarias/",
            {
                "id_empresa": str(empresa_a.pk),
                "gaceta_oficial": "GO DUP",
                "fecha_vigencia": "2024-01-01",
                "valor": "12.0000",
            },
            format="json",
        )
        assert r_dup_post.status_code == 400
        assert "fecha_vigencia" in r_dup_post.data

        r_dup_patch = api.patch(
            f"/api/fiscal/unidades-tributarias/{ut_2024_id}/",
            {"fecha_vigencia": "2025-01-01"},
            format="json",
        )
        assert r_dup_patch.status_code == 400
        assert "fecha_vigencia" in r_dup_patch.data

        # [P1-1] Soft-delete en UnidadTributariaViewSet + RBAC HasGranularAccess
        from apps.core.permissions import HasGranularAccess
        from apps.fiscal.views_seniat import UnidadTributariaViewSet

        assert HasGranularAccess in UnidadTributariaViewSet.permission_classes
        r_del_ut = api.delete(f"/api/fiscal/unidades-tributarias/{ut_2024_id}/")
        assert r_del_ut.status_code in (200, 204)
        assert UnidadTributaria.objects.get(pk=ut_2024_id).activo is False

        from apps.core.models import PoliticaAccesoRol, Roles, UsuarioRoles

        user_sin_perm = UsuariosFactory(is_staff=False, is_superuser=False)
        user_sin_perm.empresas.add(empresa_a)
        rol_ro = Roles.objects.create(
            id_empresa=empresa_a,
            nombre_rol="Consulta Fiscal RO",
            activo=True,
        )
        UsuarioRoles.objects.create(id_usuario=user_sin_perm, id_rol=rol_ro)
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a,
            id_rol=rol_ro,
            modulo="fiscal",
            accion="CREAR",
            ambito="AMBOS",
            alcance="EMPRESA",
            permitido=False,
        )
        api_no_perm = APIClient()
        api_no_perm.force_authenticate(user=user_sin_perm)
        r_forbidden = api_no_perm.post(
            "/api/fiscal/unidades-tributarias/",
            {
                "id_empresa": str(empresa_a.pk),
                "gaceta_oficial": "GO NO RBAC",
                "fecha_vigencia": "2021-01-01",
                "valor": "9.0000",
            },
            format="json",
        )
        assert r_forbidden.status_code == 403
        r_ut_nul = api.post(
            "/api/fiscal/unidades-tributarias/",
            {
                "id_empresa": str(empresa_a.pk),
                "gaceta_oficial": "GO\x00MAL",
                "fecha_vigencia": "2023-01-01",
                "valor": "9.0000",
            },
            format="json",
        )
        assert r_ut_nul.status_code == 400
        UnidadTributaria.objects.create(
            id_empresa=empresa_a,
            gaceta_oficial="GO 43.100",
            fecha_vigencia=date(2026, 5, 1),
            valor=Decimal("43.0000"),
        )
        UnidadTributaria.objects.create(
            id_empresa=empresa_b,
            gaceta_oficial="GO B",
            fecha_vigencia=date(2026, 1, 1),
            valor=Decimal("99.0000"),
        )
        assert obtener_valor_ut(empresa_a, date(2026, 4, 30)) == Decimal("9.0000")
        assert obtener_valor_ut(empresa_a, date(2026, 6, 15)) == Decimal("43.0000")
        assert obtener_valor_ut(empresa_b, date(2026, 6, 15)) == Decimal("99.0000")

        r_ut_list = api.get("/api/fiscal/unidades-tributarias/")
        assert r_ut_list.status_code == 200

        # Contacto proveedor
        prov = Contacto.objects.create(
            id_empresa=empresa_a,
            nombre="Consultores Globales",
            rif="J-31234567-6",
            es_proveedor=True,
        )
        fecha_op = date(2026, 6, 15)  # UT vigente = 43.00 Bs

        # A) Umbral mínimo en UT (factor_minimo_ut = 83.3334 -> mínimo = 83.3334 * 43 = 3583.3362 Bs)
        c_pnr = ConceptoRetencionISLR.objects.get(codigo="002")  # Honorarios PNR 3%, min 83.3334 UT
        comp_bajo_min = emitir_retencion_islr(
            empresa=empresa_a,
            contacto=prov,
            concepto=c_pnr,
            fecha_emision=fecha_op,
            numero_factura="FAC-MIN-001",
            numero_control="",
            monto_operacion=Decimal("3000.0000"),
        )
        assert comp_bajo_min.valor_ut_aplicado == Decimal("43.0000")
        assert comp_bajo_min.monto_retenido == Decimal("0.0000")

        # [P2-3] base_gravable < factor_minimo_ut * ut_d cuando porcentaje_base_imponible < 100
        c_base_50_min, _ = ConceptoRetencionISLR.objects.update_or_create(
            codigo="998",
            defaults={
                "nombre": "Concepto Base 50% con Mínimo UT",
                "tipo_persona_fiscal": "PNR",
                "base_imponible_pct": Decimal("50.00"),
                "porcentaje_base_imponible": Decimal("50.00"),
                "porcentaje_retencion": Decimal("3.00"),
                "factor_minimo_ut": Decimal("83.3334"),
                "aplica_sustraendo": True,
                "factor_sustraendo_ut": Decimal("83.3334"),
            },
        )
        # monto_operacion = 4000 (> 3583.3362), pero base_gravable = 50% * 4000 = 2000 (< 3583.3362) -> retenido = 0
        comp_base_parcial_min = emitir_retencion_islr(
            empresa=empresa_a,
            contacto=prov,
            concepto=c_base_50_min,
            fecha_emision=fecha_op,
            numero_factura="FAC-MIN-BASE50",
            monto_operacion=Decimal("4000.0000"),
        )
        assert comp_base_parcial_min.monto_retenido == Decimal("0.0000")

        # B) Base imponible parcial (codigo 038: Servicios Tecnológicos PNNR 50% base, 34% tarifa)
        c_parcial = ConceptoRetencionISLR.objects.get(codigo="038")
        comp_parcial = emitir_retencion_islr(
            empresa=empresa_a,
            contacto=prov,
            concepto=c_parcial,
            fecha_emision=fecha_op,
            numero_factura="FAC/EXT-2026#99-ABCDEFGHIJKLMN",
            numero_control="",
            monto_operacion=Decimal("10000.0000"),
        )
        # Base gravable = 50% de 10000 = 5000; 34% de 5000 = 1700.0000
        assert comp_parcial.monto_retenido == Decimal("1700.0000")

        # C) Tarifa N° 2 progresiva en sus 3 tramos (0..2000 UT, 2000..3000 UT, >3000 UT)
        ut_10 = Decimal("10.0000")
        # Tramo 1: 1000 UT -> 15% - 0 = 150 UT = 1500 Bs
        assert calcular_tarifa_2_islr(Decimal("10000.00"), ut_10) == (
            Decimal("1500.0000"),
            Decimal("15.00"),
            Decimal("0.0000"),
        )
        # Tramo 2: 2500 UT -> 2500*22% - 140 = 550 - 140 = 410 UT = 4100 Bs
        assert calcular_tarifa_2_islr(Decimal("25000.00"), ut_10) == (
            Decimal("4100.0000"),
            Decimal("22.00"),
            Decimal("1400.0000"),
        )
        # Tramo 3: 4000 UT -> 4000*34% - 500 = 1360 - 500 = 860 UT = 8600 Bs
        assert calcular_tarifa_2_islr(Decimal("40000.00"), ut_10) == (
            Decimal("8600.0000"),
            Decimal("34.00"),
            Decimal("5000.0000"),
        )

        c_t2 = ConceptoRetencionISLR.objects.get(codigo="056")  # Servicios PJND 100% base, Tarifa 2
        comp_t2 = emitir_retencion_islr(
            empresa=empresa_a,
            contacto=prov,
            concepto=c_t2,
            fecha_emision=fecha_op,
            numero_factura="---",
            numero_control="00-009876",
            monto_operacion=Decimal("25000.0000"),
            valor_ut=ut_10,
        )
        assert comp_t2.monto_retenido == Decimal("4100.0000")
        assert comp_t2.porcentaje_retencion == Decimal("22.00")

        with pytest.raises(RetencionFiscalError):
            emitir_retencion_islr(
                empresa=empresa_a,
                contacto=prov,
                concepto=c_t2,
                fecha_emision=fecha_op,
                numero_factura="F-ERR",
                monto_operacion=Decimal("1000.00"),
                valor_ut=Decimal("0"),
            )

        # D) Exportación XML SENIAT estricta ISO-8859-1
        xml_str = generar_xml_retenciones_islr_seniat(empresa_a, "202606")
        assert xml_str.startswith('<?xml version="1.0" encoding="ISO-8859-1"?>')

        r_xml = api.get(f"/api/fiscal/retenciones-islr/exportar-xml/?id_empresa={empresa_a.pk}&periodo=202606")
        assert r_xml.status_code == 200
        assert "iso-8859-1" in r_xml["Content-Type"].lower()
        decoded = r_xml.content.decode("iso-8859-1")
        assert decoded.startswith('<?xml version="1.0" encoding="ISO-8859-1"?>')

        root = ET.fromstring(decoded)
        assert root.attrib["RifAgente"] == "J000029679"
        assert root.attrib["Periodo"] == "202606"
        detalles = root.findall("DetalleRetencion")
        # comp_bajo_min (monto_retenido == 0) DEBE omitirse; quedan comp_parcial y comp_t2
        assert len(detalles) == 2
        d1, d2 = detalles
        assert d1.findtext("RifRetenido") == "J312345676"
        assert d1.findtext("NumeroFactura") == "FACEXT202699ABCDEFGH"  # alfanumérico ASCII [:20]
        assert len(d1.findtext("NumeroFactura") or "") == 20
        assert d1.findtext("NumeroControl") == "NA"  # control vacío -> NA
        assert d1.findtext("FechaOperacion") == "15/06/2026"
        assert d1.findtext("CodigoConcepto") == "038"
        assert d1.findtext("MontoOperacion") == "10000.00"
        assert d1.findtext("PorcentajeRetencion") == "34.00"

        assert d2.findtext("NumeroFactura") == "0"  # '---' sin alfanuméricos -> '0'
        assert d2.findtext("NumeroControl") == "00009876"


# ══════════════════════════════════════════════════════════════════════════════
# 4. FIX P0-4: Portal Conductor Backend (items_parada, ENTREGA_PARCIAL, foto >500 chars y NUL)
# ══════════════════════════════════════════════════════════════════════════════


class TestPortalConductorEpodParcialYFoto:
    def test_mis_rutas_incluye_items_y_epod_entrega_parcial_con_foto_base64_y_anti_nul(self, moneda_usd):
        from apps.almacenes.models import Almacen
        from apps.despacho.models import Conductor, Despacho, DetalleDespacho, ParadaEntrega, RutaDespacho, Vehiculo
        from apps.inventario.models import CategoriaProducto, Producto, StockActual, UnidadMedida
        from apps.inventario.services import registrar_movimiento

        empresa = EmpresaFactory(pais_codigo_iso="VE", identificador_fiscal="J-00002967-9", id_moneda_base=moneda_usd)
        user = UsuariosFactory(is_staff=True, is_superuser=True)
        user.empresas.add(empresa)

        alm = Almacen.objects.create(id_empresa=empresa, nombre_almacen="CD Valencia", codigo_almacen="CD-VAL")
        um = UnidadMedida.objects.create(id_empresa=empresa, nombre="Paila", abreviatura="PAI", tipo="CANTIDAD")
        cat = CategoriaProducto.objects.create(id_empresa=empresa, nombre_categoria="Lubricantes")
        prod = Producto.objects.create(
            id_empresa=empresa,
            nombre_producto="Paila SAE 50",
            sku="PAI-SAE50",
            id_categoria=cat,
            id_unidad_medida_base=um,
            id_moneda_precio=moneda_usd,
            costo_promedio=Decimal("40.00"),
        )
        registrar_movimiento(
            empresa=empresa,
            fecha_hora_movimiento=timezone.now(),
            tipo_movimiento="ENTRADA",
            producto=prod,
            cantidad=Decimal("20"),
            almacen_destino=alm,
            costo_unitario=Decimal("40.00"),
            usuario=user,
        )

        veh = Vehiculo.objects.create(
            id_empresa=empresa,
            placa="A99BC1V",
            marca_modelo="NPR Cargo",
            capacidad_kg=Decimal("3500"),
            capacidad_m3=Decimal("18"),
        )
        cond = Conductor.objects.create(
            id_empresa=empresa,
            id_usuario=user,
            nombre_completo="José Hernández",
            cedula="V-15888999",
            licencia_grado="5TA",
            licencia_vence=date(2028, 12, 31),
        )
        desp = Despacho.objects.create(
            id_empresa=empresa,
            numero_despacho="DSP-PARCIAL-01",
            fecha_despacho=timezone.now(),
            id_almacen_origen=alm,
            direccion_destino="Av. Bolívar Valencia",
            estado_despacho=Despacho.ESTADO_EN_RUTA,
        )
        det = DetalleDespacho.objects.create(
            id_despacho=desp,
            id_producto=prod,
            cantidad_despachada=Decimal("10.0000"),
            id_unidad_medida=um,
        )
        ruta = RutaDespacho.objects.create(
            id_empresa=empresa,
            codigo="RUT-EPOD-01",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=alm,
            id_vehiculo=veh,
            id_conductor=cond,
            estado="EN_CURSO",
        )
        parada = ParadaEntrega.objects.create(
            id_empresa=empresa,
            id_ruta=ruta,
            id_despacho=desp,
            secuencia=1,
            estado="EN_CAMINO",
            direccion_texto="Av. Bolívar Valencia",
            latitud=Decimal("10.180000"),
            longitud=Decimal("-68.000000"),
        )

        api = APIClient()
        api.force_authenticate(user=user)

        # 1. mis-rutas expone items_parada
        r_rutas = api.get(f"/api/despacho/portal-conductor/mis-rutas/?empresa={empresa.pk}")
        assert r_rutas.status_code == 200
        items = r_rutas.data["rutas"][0]["paradas"][0]["items_parada"]
        assert len(items) == 1
        assert items[0]["id_detalle_despacho"] == str(det.id_detalle_despacho)
        assert items[0]["sku"] == "PAI-SAE50"
        assert Decimal(items[0]["cantidad_despachada"]) == Decimal("10.0000")

        # 2. Rechazo limpio 400 ante NUL bytes (\x00)
        r_nul = api.post(
            f"/api/despacho/portal-conductor/paradas/{parada.pk}/epod/",
            {
                "resultado": "ENTREGADA",
                "receptor_nombre": "Juan",
                "foto_url": "data:image/jpeg;base64,AAA\x00BBB",
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="epod-nul-1",
        )
        assert r_nul.status_code == 400

        r_nul_cobro = api.post(
            f"/api/despacho/portal-conductor/paradas/{parada.pk}/epod/",
            {
                "resultado": "ENTREGADA",
                "receptor_nombre": "Juan",
                "cobro": {
                    "monto": "10.00",
                    "id_moneda": str(moneda_usd.pk),
                    "id_metodo_pago": str(uuid.uuid4()),
                    "referencia": "REF\x00MAL",
                },
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="epod-nul-2",
        )
        assert r_nul_cobro.status_code == 400

        # [P1-2] id_cuenta_por_cobrar fuera de rango bigint (int8) -> HTTP 400 (no DataError 500)
        r_bigint = api.post(
            f"/api/despacho/portal-conductor/paradas/{parada.pk}/epod/",
            {
                "resultado": "ENTREGADA",
                "receptor_nombre": "Juan",
                "cobro": {
                    "monto": "10.00",
                    "id_moneda": str(moneda_usd.pk),
                    "id_metodo_pago": str(uuid.uuid4()),
                    "id_cuenta_por_cobrar": 9_223_372_036_854_775_808,
                },
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="epod-bigint-overflow",
        )
        assert r_bigint.status_code == 400

        from apps.despacho.serializers_tms import ParadaEntregaSerializer, RegistrarEPODInputSerializer
        from rest_framework import serializers as drf_ser

        with pytest.raises(drf_ser.ValidationError):
            RegistrarEPODInputSerializer().validate({"foto_url": "A\x00B"})
        with pytest.raises(drf_ser.ValidationError):
            RegistrarEPODInputSerializer().validate({"cobro": {"referencia": "R\x00"}})
        assert ParadaEntregaSerializer().get_items_parada(MagicMock(id_despacho=None)) == []

        r_ruta_det = api.get(f"/api/despacho/rutas/{ruta.pk}/")
        assert r_ruta_det.status_code == 200
        assert len(r_ruta_det.data["paradas"][0]["items_parada"]) == 1

        # 3. ENTREGA_PARCIAL real con foto base64 comprimida (>12.000 caracteres, sin truncar a 500)
        foto_larga = "data:image/jpeg;base64," + ("Q" * 12000)
        r_epod = api.post(
            f"/api/despacho/portal-conductor/paradas/{parada.pk}/epod/",
            {
                "resultado": "ENTREGA_PARCIAL",
                "receptor_nombre": "Encargado Almacén",
                "receptor_cedula": "V-12000111",
                "foto_url": foto_larga,
                "observaciones": "Faltante: 3 pailas rechazadas por sello roto",
                "motivo_rechazo": "3 pailas rechazadas por sello roto",
                "detalles_entrega": [
                    {
                        "id_detalle_despacho": str(det.id_detalle_despacho),
                        "id_producto": str(prod.pk),
                        "cantidad_entregada": "7.0000",
                    }
                ],
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="epod-parcial-ok-1",
        )
        assert r_epod.status_code == 200, r_epod.data
        assert r_epod.data["despacho_estado"] == "ENTREGA_PARCIAL"

        parada.refresh_from_db()
        det.refresh_from_db()
        assert parada.estado == "ENTREGA_PARCIAL"
        assert len(parada.epod_foto_url) == len(foto_larga)
        assert det.cantidad_entregada == Decimal("7.0000")
        assert det.cantidad_rechazada == Decimal("3.0000")
        stock = StockActual.objects.get(id_empresa=empresa, id_producto=prod, id_almacen=alm)
        assert stock.cantidad_disponible == Decimal("23.0000")  # 20 iniciales + 3 devueltas


# ══════════════════════════════════════════════════════════════════════════════
# 5. ENTREGABLE 6: Conector Dual Retrocompatible Odoo 18 + Odoo 20 GS360 (Mocks)
# ══════════════════════════════════════════════════════════════════════════════


class TestConectorDualOdoo18YOdoo20GS360:
    def test_schema_detector_cache_y_fallback_silencioso(self):
        calls: list[tuple[str, str]] = []

        def fake_exec(model, method, args, kwargs):
            calls.append((model, method))
            if model == "account.move" and method == "fields_get":
                return {"id": {}, "g360_amount_total_ext": {}, "control_number": {}}
            raise RuntimeError("fields_get no configurado en mock viejo")

        cache: dict[str, set[str]] = {}
        assert esquema_g360_disponible(fake_exec, "account.move", cache=cache) is True
        # Segunda llamada usa caché en memoria sin re-invocar fields_get
        assert detectar_campos_modelo(fake_exec, "account.move", ("control_number", "no_existe"), cache=cache) == {
            "control_number"
        }
        assert calls.count(("account.move", "fields_get")) == 1

        # Fallback silencioso a set() cuando fields_get lanza excepción o objeto no es cliente
        assert detectar_campos_modelo(fake_exec, "res.partner", cache=cache) == set()
        assert detectar_campos_modelo(object(), "res.partner") == set()
        assert mapear_tipo_persona_g360("PJD") == "PJDO"
        assert mapear_tipo_persona_g360("pjnd") == "PJND"
        assert mapear_tipo_persona_g360(None) == ""

    def test_lubrikca_odoo_reader_caso_a_odoo18_intacto_y_caso_b_odoo20_g360(self):
        # ── Caso A: Odoo 18 actual (sin campos g360_*) ──
        calls_v18: list[tuple[str, str, dict]] = []

        def exec_v18(model, method, args, kwargs):
            calls_v18.append((model, method, kwargs))
            if method == "fields_get":
                return {"id": {}, "name": {}, "amount_total_signed_usd": {}, "date": {}}
            if (model, method) == ("account.move", "search_read"):
                return [
                    {
                        "id": 101,
                        "invoice_origin": "S00900",
                        "move_type": "out_invoice",
                        "amount_total_signed_usd": 500.25,
                    },
                    {
                        "id": 102,
                        "invoice_origin": "S00900",
                        "move_type": "out_refund",
                        "amount_total_signed_usd": -40.00,
                    },
                ]
            if (model, method) == ("account.payment", "search_read"):
                return [
                    {
                        "id": 901,
                        "partner_id": [10, "Cliente V18"],
                        "amount": 460.25,
                        "currency_id": [2, "USD"],
                        "journal_id": [7, "Banesco USD"],
                        "date": "2026-12-01",
                    }
                ]
            if (model, method) == ("res.partner", "read"):
                return [{"id": 10, "user_id": [3, "Vendedor"]}]
            if (model, method) == ("res.users", "read"):
                return [{"id": 3, "login": "vendedor18@lubrikca.com"}]
            return []

        reader_v18 = LubrikcaOdooReader(exec_v18)
        fac_v18 = reader_v18.leer_facturas(["S00900"])
        assert fac_v18 == {
            "S00900": {
                "monto_facturado_usd": Decimal("500.25"),
                "ncs": Decimal("40.00"),
                "factura_id": "101",
            }
        }
        move_sr_v18 = next(kw for m, meth, kw in calls_v18 if m == "account.move" and meth == "search_read")
        assert move_sr_v18["fields"] == ["id", "invoice_origin", "move_type", "amount_total_signed_usd"]

        pag_v18 = reader_v18.leer_pagos()
        assert pag_v18 == [
            {
                "pago_id": "901",
                "cliente_externo_id": "10",
                "monto": Decimal("460.25"),
                "moneda": "USD",
                "metodo_pago": "7",
                "fecha_pago": "2026-12-01",
                "vendedor_email": "vendedor18@lubrikca.com",
            }
        ]

        # ── Caso B: Odoo 20 GS360 (con campos g360_*) ──
        def exec_v20(model, method, args, kwargs):
            if (model, method) == ("account.move", "fields_get"):
                return {
                    k: {}
                    for k in (
                        "id",
                        "name",
                        "invoice_origin",
                        "move_type",
                        "ref",
                        "control_number",
                        "document_type_ve",
                        "g360_currency_rate",
                        "g360_amount_total_ext",
                        "g360_amount_residual_ext",
                        "g360_amount_total_ves",
                        "g360_amount_residual_ves",
                        "g360_salesperson_id",
                        "g360_is_igtf_charge",
                    )
                }
            if (model, method) == ("account.payment", "fields_get"):
                return {
                    k: {}
                    for k in (
                        "id",
                        "partner_id",
                        "amount",
                        "currency_id",
                        "journal_id",
                        "date",
                        "memo",
                        "g360_fecha_banco",
                        "g360_tasa",
                        "g360_referencia",
                        "g360_referencia_secundaria",
                        "g360_salesperson_id",
                    )
                }
            if (model, method) == ("account.move", "search_read"):
                return [
                    {
                        "id": 201,
                        "name": "FAC/2027/0001",
                        "invoice_origin": "S02000",
                        "move_type": "out_invoice",
                        "ref": "PED-2000",
                        "control_number": "00-008877",
                        "document_type_ve": "01",
                        "g360_currency_rate": "52.5000",
                        "g360_amount_total_ext": "1200.00",
                        "g360_amount_residual_ext": "300.00",
                        "g360_amount_total_ves": "63000.00",
                        "g360_amount_residual_ves": "15750.00",
                        "g360_salesperson_id": [8, "Ana Ventas"],
                        "g360_is_igtf_charge": True,
                    },
                    {
                        "id": 202,
                        "name": "NC/2027/0001",
                        "invoice_origin": "S02000",
                        "move_type": "out_refund",
                        "g360_amount_total_ext": "100.00",
                        "g360_amount_residual_ext": "50.00",
                        "g360_amount_total_ves": "5250.00",
                        "g360_amount_residual_ves": "2625.00",
                    },
                ]
            if (model, method) == ("account.payment", "search_read"):
                return [
                    {
                        "id": 950,
                        "partner_id": [22, "Lubri Oriente CA"],
                        "amount": "47250.00",
                        "currency_id": [166, "VES"],
                        "journal_id": [9, "Mercantil Bs"],
                        "date": "2027-03-15",
                        "memo": "MEMO-VIEJO",
                        "g360_fecha_banco": "2027-03-14",
                        "g360_tasa": "52.5000",
                        "g360_referencia": "REF-BANCO-7788",
                        "g360_referencia_secundaria": "LOTE-99",
                        "g360_salesperson_id": [8, "Ana Ventas"],
                    }
                ]
            if (model, method) == ("res.partner", "read"):
                return [{"id": 22, "user_id": False}]
            if (model, method) == ("res.users", "read"):
                return [{"id": 8, "login": "ana.v20@lubrikca.com"}]
            return []

        reader_v20 = LubrikcaOdooReader(exec_v20)
        fac_v20 = reader_v20.leer_facturas(["S02000"])["S02000"]
        assert fac_v20["monto_facturado_usd"] == Decimal("1200.00")
        assert fac_v20["monto_usd"] == Decimal("1200.00")
        assert fac_v20["ncs"] == Decimal("100.00")
        assert fac_v20["saldo_usd"] == Decimal("250.00")
        assert fac_v20["tasa"] == Decimal("52.5000")
        assert fac_v20["numero_control"] == "00-008877"
        assert fac_v20["documento_fiscal"] == "01"
        assert fac_v20["vendedor"] == "ana.v20@lubrikca.com"
        assert fac_v20["es_cargo_igtf"] is True

        pag_v20 = reader_v20.leer_pagos()[0]
        assert pag_v20["fecha_pago"] == "2027-03-14"  # prioriza g360_fecha_banco
        assert pag_v20["fecha_contable"] == "2027-03-15"
        assert pag_v20["referencia"] == "REF-BANCO-7788"  # prioriza g360_referencia sobre memo
        assert pag_v20["referencia_secundaria"] == "LOTE-99"
        assert pag_v20["tasa"] == Decimal("52.5000")
        assert pag_v20["vendedor_email"] == "ana.v20@lubrikca.com"

    def test_integration_hub_client_connector_y_migrador_1click_dual_v18_y_v20(self):
        with patch.object(OdooXMLRPCClient, "_authenticate", return_value=1):
            cli = OdooXMLRPCClient("https://odoo-mock.example.com", "mock_db", "ro_user", "ci-only-dummy-key-odoo")

        # Simulamos esquema Odoo 20 GS360 en client.call
        g360_schemas = {
            "res.partner": {
                "id": {},
                "name": {},
                "vat": {},
                "rif": {},
                "email": {},
                "phone": {},
                "street": {},
                "customer_rank": {},
                "supplier_rank": {},
                "company_type": {},
                "person_type": {},
                "taxpayer_type": {},
                "iva_retention_percentage": {},
                "is_driver": {},
            },
            "product.template": {
                "id": {},
                "name": {},
                "default_code": {},
                "list_price": {},
                "standard_price": {},
                "categ_id": {},
                "uom_id": {},
                "type": {},
                "barcode": {},
                "units_per_box": {},
            },
            "account.move": {
                "id": {},
                "name": {},
                "move_type": {},
                "partner_id": {},
                "amount_total": {},
                "amount_residual": {},
                "invoice_date": {},
                "invoice_date_due": {},
                "currency_id": {},
                "payment_state": {},
                "ref": {},
                "control_number": {},
                "document_type_ve": {},
                "g360_currency_rate": {},
                "g360_amount_total_ext": {},
                "g360_amount_residual_ext": {},
                "g360_is_igtf_charge": {},
            },
            "account.payment": {
                "id": {},
                "name": {},
                "partner_id": {},
                "payment_type": {},
                "partner_type": {},
                "amount": {},
                "date": {},
                "state": {},
                "journal_id": {},
                "currency_id": {},
                "memo": {},
                "g360_fecha_banco": {},
                "g360_tasa": {},
                "g360_referencia": {},
                "g360_referencia_secundaria": {},
            },
        }

        captured_fields: dict[str, list[str]] = {}

        def fake_call(model, method, domain=None, kwargs=None):
            if method == "fields_get":
                return g360_schemas.get(model, {})
            if method == "search_read":
                captured_fields[model] = list((kwargs or {}).get("fields") or [])
                if model == "res.partner":
                    return [
                        {
                            "id": 50,
                            "name": "Distribuidora Maracaibo CA",
                            "vat": "J-00002967-9",
                            "customer_rank": 2,
                            "supplier_rank": 0,
                            "company_type": "company",
                            "person_type": "PJD",
                            "taxpayer_type": "special",
                            "iva_retention_percentage": "75",
                            "is_driver": True,
                        }
                    ]
                if model == "product.template":
                    return [
                        {
                            "id": 60,
                            "name": "Caja 12x1L 20W50",
                            "default_code": "CAJ-20W50",
                            "list_price": 48.0,
                            "standard_price": 32.0,
                            "type": "consu",
                            "units_per_box": 12,
                        }
                    ]
                if model == "account.move":
                    return [
                        {
                            "id": 70,
                            "name": "FAC-V20-001",
                            "move_type": "out_invoice",
                            "partner_id": [50, "Distribuidora Maracaibo CA"],
                            "amount_total": 52500.0,
                            "amount_residual": 26250.0,
                            "currency_id": [166, "VES"],
                            "payment_state": "partial",
                            "invoice_date": "2027-03-10",
                            "invoice_date_due": "2027-03-25",
                            "ref": "SO-70",
                            "control_number": "00-004411",
                            "document_type_ve": "01",
                            "g360_currency_rate": 52.5,
                            "g360_amount_total_ext": 1000.0,
                            "g360_amount_residual_ext": 500.0,
                            "g360_is_igtf_charge": False,
                        }
                    ]
                if model == "account.payment":
                    return [
                        {
                            "id": 80,
                            "name": "PAY-V20-001",
                            "partner_id": [50, "Distribuidora Maracaibo CA"],
                            "payment_type": "inbound",
                            "partner_type": "customer",
                            "amount": 26250.0,
                            "date": "2027-03-12",
                            "state": "posted",
                            "journal_id": [4, "Banesco Bs"],
                            "currency_id": [166, "VES"],
                            "memo": "MEMO-OLD",
                            "g360_fecha_banco": "2027-03-11",
                            "g360_tasa": 52.5,
                            "g360_referencia": "ZELLE-5566",
                            "g360_referencia_secundaria": "SEC-01",
                        }
                    ]
            return []

        cli.call = MagicMock(side_effect=fake_call)  # type: ignore[method-assign]

        socios = cli.get_socios()
        prods = cli.get_productos()
        facs = cli.get_facturas()
        pags = cli.get_pagos()
        assert "person_type" in captured_fields["res.partner"]
        assert "units_per_box" in captured_fields["product.template"]
        assert "g360_amount_total_ext" in captured_fields["account.move"]
        assert "g360_fecha_banco" in captured_fields["account.payment"]

        conn = OdooConnector.__new__(OdooConnector)
        c_norm = conn.normalizar_contacto(socios[0])
        assert c_norm["tipo_persona_fiscal"] == "PJDO"  # PJD -> PJDO
        assert c_norm["tipo_contribuyente"] == "special"
        assert c_norm["porcentaje_retencion_iva"] == Decimal("75")
        assert c_norm["es_conductor"] is True

        p_norm = conn.normalizar_producto(prods[0])
        assert p_norm["unidades_por_caja"] == 12
        assert conn.normalizar_producto({**prods[0], "units_per_box": "invalido"})["unidades_por_caja"] == 0

        f_norm = conn._normalizar_factura(facs[0])
        assert f_norm["numero_control"] == "00-004411"
        assert f_norm["tipo_documento_ve"] == "01"
        assert f_norm["tasa_cambio"] == Decimal("52.5")
        assert f_norm["total_usd"] == Decimal("1000.0")
        assert f_norm["saldo_pendiente_usd"] == Decimal("500.0")

        pay_norm = conn._normalizar_pago(pags[0])
        assert pay_norm["fecha"] == "2027-03-11"
        assert pay_norm["fecha_contable"] == "2027-03-12"
        assert pay_norm["referencia"] == "ZELLE-5566"
        assert pay_norm["tasa_cambio"] == Decimal("52.5")
        assert pay_norm["referencia_secundaria"] == "SEC-01"

        # OdooReadOnlyGuard (migrador_1click) sobre el mismo cliente mockeado Odoo 20 GS360
        guard = OdooReadOnlyGuard(cli)
        m_contactos = guard.extraer_contactos()
        assert m_contactos[0]["tipo_persona_fiscal"] == "PJDO"
        assert m_contactos[0]["es_conductor"] is True
        m_prods = guard.extraer_productos()
        assert m_prods[0]["unidades_por_caja"] == 12
        cli_bad_box = MagicMock()
        cli_bad_box.call.side_effect = lambda m, meth, d=None, kw=None: (
            {"id": {}, "units_per_box": {}}
            if meth == "fields_get"
            else [{"id": 1, "name": "X", "units_per_box": "bad"}]
        )
        assert OdooReadOnlyGuard(cli_bad_box).extraer_productos()[0]["unidades_por_caja"] == 0
        m_cxc = guard.extraer_cxc_cxp()
        assert Decimal(str(m_cxc[0]["monto"])) == Decimal("500.0")  # usa g360_amount_residual_ext USD
        assert m_cxc[0]["numero_control"] == "00-004411"
        m_pagos = guard.extraer_pagos()
        assert m_pagos[0]["fecha"] == "2027-03-11"
        assert m_pagos[0]["referencia"] == "ZELLE-5566"
