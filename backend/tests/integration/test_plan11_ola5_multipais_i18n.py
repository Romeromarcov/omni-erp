"""Pruebas integrales Plan 11 Ola 5: Desacople Multi-País (GENERIC/CO/MX/ES/US/VE) e i18n (ES/EN)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from django.test import RequestFactory
from django.utils import translation
from rest_framework import status
from rest_framework.test import APIClient

from apps.contabilidad.models import DiarioContable, MapeoContable, PlanCuentas
from apps.core.i18n import msg_i18n, normalizar_idioma, parse_accept_language
from apps.core.middleware import LocaleMiddleware
from apps.core.pdf_membrete import etiqueta_fiscal_empresa, generar_pdf_prueba_membrete
from apps.core.serializers import ContactoSerializer, EmpresaSerializer
from apps.core.services_onboarding import (
    _interpretar_onboarding_deterministico,
    inicializar_empresa_operativa,
    obtener_estado_onboarding,
)
from apps.crm.serializers import ClienteSerializer
from apps.localizacion.planes_cuentas import DIARIOS_IFRS_GENERICO, PLAN_CUENTAS_IFRS_GENERICO
from apps.localizacion.ports import PerfilReglasNomina
from apps.localizacion.services import get_localizacion
from apps.nomina.calculo_lottt import ParametrosLOTTT
from apps.nomina.models import FichaSalarialDual, PeriodoNomina
from apps.nomina.services import config_nomina_de_empresa
from apps.nomina.services_dual import _resolver_tasa_bcv_periodo, calcular_paquete_dual_empleado
from apps.proveedores.serializers import ProveedorSerializer
from apps.rrhh.models import Empleado
from tests.factories.core import EmpresaFactory, UsuariosFactory


class _EmpresaMock:
    def __init__(self, pais_codigo_iso: str | None, *, legal_activa: bool = True, mercado_activa: bool = True):
        self.pais_codigo_iso = pais_codigo_iso
        self.localizacion_legal_activa = legal_activa
        self.localizacion_mercado_activa = mercado_activa


# ── 1. ValidadorFiscal Multi-País ────────────────────────────────────────────


def test_validador_fiscal_etiquetas_validaciones_y_normalizacion_multipais():
    casos = [
        ("VE", "RIF", "j305430125", "J-30543012-5", ["X-12345678-9", "J-123", "J-12345678\x00"]),
        ("CO", "NIT", "899.999.068-1", "899999068-1", ["899999068-9", "00000000-0", "ABC"]),
        ("MX", "RFC", "xaxx-010101-000", "XAXX010101000", ["XAXX010231000", "SHORT", "XAXX011301000"]),
        ("ES", "NIF/CIF", "a-58818501", "A58818501", ["A58818509", "12345678A", "X1234567A"]),
        ("US", "EIN/Tax ID", "123456789", "12-3456789", ["00-1234567", "666-12-3456", "900-12-3456"]),
        ("GENERIC", "ID Fiscal", "tax-intl-2026", "TAX-INTL-2026", ["AB", "A" * 33, "TAX\x00ID"]),
        ("GEN", "ID Fiscal", "eu-vat-998877", "EU-VAT-998877", ["", "   "]),
    ]

    for pais, etiqueta, valido_raw, esperado_norm, invalidos in casos:
        loc = get_localizacion(_EmpresaMock(pais))
        val = loc["ValidadorFiscal"]
        assert val.etiqueta() == etiqueta
        assert val.validar(valido_raw) is True
        assert val.normalizar(valido_raw) == esperado_norm
        for inv in invalidos:
            assert val.validar(inv) is False, f"{pais} debería rechazar {inv!r}"
            with pytest.raises(ValueError):
                val.normalizar(inv)

    # España DNI y NIE válidos
    val_es = get_localizacion(_EmpresaMock("ES"))["ValidadorFiscal"]
    assert val_es.validar("12345678Z") is True
    assert val_es.validar("X1234567L") is True

    # Mensajes localizados ES / EN
    assert "NIT" in get_localizacion(_EmpresaMock("CO"))["ValidadorFiscal"].mensaje_error("es")
    assert "Invalid NIT" in get_localizacion(_EmpresaMock("CO"))["ValidadorFiscal"].mensaje_error("en")
    assert "Invalid RFC" in get_localizacion(_EmpresaMock("MX"))["ValidadorFiscal"].mensaje_error("en")
    assert "Invalid EIN/Tax ID" in get_localizacion(_EmpresaMock("US"))["ValidadorFiscal"].mensaje_error("en")


# ── 2. CRM / Proveedores / Core Serializers y Membretes PDF ─────────────────


@pytest.mark.django_db
def test_serializers_crm_proveedores_core_y_pdfs_usan_validador_por_pais(moneda_usd):
    emp_co = EmpresaFactory(
        nombre_legal="Bogotá Tech S.A.S.",
        identificador_fiscal="899999068-1",
        pais_codigo_iso="CO",
        id_moneda_base=moneda_usd,
    )
    emp_mx = EmpresaFactory(
        nombre_legal="Norte Industrial S.A. de C.V.",
        identificador_fiscal="XAXX010101000",
        pais_codigo_iso="MX",
        id_moneda_base=moneda_usd,
    )

    assert etiqueta_fiscal_empresa(emp_co) == "NIT"
    assert etiqueta_fiscal_empresa(emp_mx) == "RFC"
    pdf_bytes = generar_pdf_prueba_membrete(emp_co)
    assert pdf_bytes.startswith(b"%PDF-")

    # ClienteSerializer CO valida NIT Mod-11 y rechaza RIF VE o dígito erróneo
    s_cli_ok = ClienteSerializer(
        data={
            "id_empresa": str(emp_co.id_empresa),
            "razon_social": "Cliente Andino S.A.S.",
            "rif": "899.999.068-1",
        }
    )
    assert s_cli_ok.is_valid(), s_cli_ok.errors
    assert s_cli_ok.validated_data["rif"] == "899999068-1"

    s_cli_bad = ClienteSerializer(
        data={
            "id_empresa": str(emp_co.id_empresa),
            "razon_social": "Cliente Malo",
            "rif": "899999068-9",
        }
    )
    assert not s_cli_bad.is_valid()
    assert "rif" in s_cli_bad.errors

    # ProveedorSerializer MX valida RFC y normaliza
    s_prov_ok = ProveedorSerializer(
        data={
            "id_empresa": str(emp_mx.id_empresa),
            "razon_social": "Proveedor Regio S.A.",
            "rif": "xaxx-010101-000",
        }
    )
    assert s_prov_ok.is_valid(), s_prov_ok.errors
    assert s_prov_ok.validated_data["rif"] == "XAXX010101000"

    # ContactoSerializer US valida EIN tomando la empresa desde el request del usuario
    emp_us = EmpresaFactory(
        nombre_legal="Austin Supply LLC",
        identificador_fiscal="12-3456789",
        pais_codigo_iso="US",
        id_moneda_base=moneda_usd,
    )
    user_us = UsuariosFactory(username="ola5_us_contacto", email="us_cont@omni.test")
    user_us.empresas.add(emp_us)
    req_us = RequestFactory().post("/api/core/contactos/")
    req_us.user = user_us
    s_cont_ok = ContactoSerializer(
        data={
            "nombre": "Vendor US LLC",
            "rif": "123456789",
            "es_proveedor": True,
        },
        context={"request": req_us},
    )
    assert s_cont_ok.is_valid(), s_cont_ok.errors
    assert s_cont_ok.validated_data["rif"] == "12-3456789"

    # EmpresaSerializer valida identificador_fiscal según pais_codigo_iso
    s_emp_bad = EmpresaSerializer(
        data={
            "nombre_legal": "Empresa US Inválida",
            "identificador_fiscal": "00-1234567",
            "pais_codigo_iso": "US",
            "email_contacto": "us@omni.test",
            "id_moneda_base": str(moneda_usd.id_moneda),
        }
    )
    assert not s_emp_bad.is_valid()
    assert "identificador_fiscal" in s_emp_bad.errors


# ── 3. Onboarding IFRS Genérico vs VEN-NIF ───────────────────────────────────


@pytest.mark.django_db
def test_onboarding_ifrs_generico_no_ve_sin_cuentas_seniat_ni_igtf(moneda_usd):
    propuesta = _interpretar_onboarding_deterministico(
        "Somos una empresa en Colombia con contabilidad activa y plan de cuentas",
        {
            "pais_codigo_iso": "VE",
            "moneda_base_iso": "USD",
            "moneda_pais_iso": "VES",
            "moneda_referencia_iso": None,
            "modulos_activos": [],
            "activar_contabilidad": True,
            "crear_plan_cuentas": True,
            "contribuyente_iva": True,
            "aplica_igtf": True,
        },
    )["configuracion_propuesta"]
    assert propuesta["pais_codigo_iso"] == "CO"
    assert propuesta["moneda_pais_iso"] == "COP"
    assert propuesta["aplica_igtf"] is False

    emp_co = EmpresaFactory(
        nombre_legal="Andina IFRS SAS",
        identificador_fiscal="899999068-1",
        pais_codigo_iso="CO",
        id_moneda_base=moneda_usd,
    )
    estado = inicializar_empresa_operativa(
        emp_co,
        pais_codigo_iso="CO",
        moneda_base_iso="USD",
        moneda_pais_iso="COP",
        moneda_referencia_iso=None,
        activar_contabilidad=True,
        crear_plan_cuentas=True,
        contribuyente_iva=True,
        aplica_igtf=False,
    )
    assert estado["pais_codigo_iso"] == "CO"
    assert estado["conteos"]["cuentas_contables"] == len(PLAN_CUENTAS_IFRS_GENERICO)
    assert estado["conteos"]["diarios"] == len(DIARIOS_IFRS_GENERICO)
    assert not PlanCuentas.objects.filter(id_empresa=emp_co, nombre_cuenta__icontains="IGTF").exists()
    assert not PlanCuentas.objects.filter(id_empresa=emp_co, nombre_cuenta__icontains="SENIAT").exists()
    assert not PlanCuentas.objects.filter(id_empresa=emp_co, nombre_cuenta__icontains="FAOV").exists()
    assert not MapeoContable.objects.filter(id_empresa=emp_co, tipo_asiento="FACTURA_VENTA_IGTF").exists()
    assert DiarioContable.objects.filter(id_empresa=emp_co, codigo="VTA-F").exists()

    estado_reconsultado = obtener_estado_onboarding(emp_co)
    assert estado_reconsultado["conteos"]["mapeos_contables"] == estado_reconsultado["conteos"]["mapeos_requeridos"]
    assert estado_reconsultado["onboarding_completado"] is True


# ── 4. Nómina Multi-País (services_dual.py + calculo_lottt.py) ───────────────


@pytest.mark.django_db
def test_nomina_multipais_desacopla_tasas_parafiscales_fuera_de_ve(moneda_usd):
    emp_co = EmpresaFactory(
        nombre_legal="Nómina CO SAS",
        identificador_fiscal="899999068-1",
        pais_codigo_iso="CO",
        id_moneda_base=moneda_usd,
    )
    emp_ve = EmpresaFactory(
        nombre_legal="Nómina VE CA",
        identificador_fiscal="J-30543012-5",
        pais_codigo_iso="VE",
        id_moneda_base=moneda_usd,
    )

    perfil_co = get_localizacion(emp_co)["CalculadoraNomina"].perfil_reglas()
    perfil_ve = get_localizacion(emp_ve)["CalculadoraNomina"].perfil_reglas()
    assert isinstance(perfil_co, PerfilReglasNomina)
    assert perfil_co.es_lottt is False
    assert perfil_co.sso_empleado == Decimal("0")
    assert perfil_ve.es_lottt is True
    assert perfil_ve.sso_empleado == Decimal("0.04")

    params_co = ParametrosLOTTT.desde_perfil(perfil_co)
    assert params_co.sso_empleado == Decimal("0")
    assert params_co.faov_empleado == Decimal("0")
    assert config_nomina_de_empresa(emp_co).parametros.sso_empleado == Decimal("0")

    # Empresa no-VE sin TasaBCV registrada resuelve tasa 1 sin fallar
    assert _resolver_tasa_bcv_periodo(emp_co, date(2026, 6, 15), None) == Decimal("1")

    empleado_co = Empleado.objects.create(
        empresa=emp_co,
        nombre="Lucía",
        apellido="Gómez",
        cedula="CO-10203040",
        fecha_ingreso=date(2024, 1, 15),
    )
    ficha_co = FichaSalarialDual.objects.create(
        id_empresa=emp_co,
        id_empleado=empleado_co,
        salario_base_formal_ves=Decimal("1000.0000"),
        paquete_objetivo_mensual=Decimal("1000.0000"),
        moneda_paquete=moneda_usd,
    )
    periodo_co = PeriodoNomina.objects.create(
        id_empresa=emp_co,
        nombre_periodo="Junio 2026 CO",
        fecha_inicio=date(2026, 6, 1),
        fecha_fin=date(2026, 6, 15),
        fecha_pago=date(2026, 6, 16),
        tipo_periodo="QUINCENAL",
        estado="ABIERTO",
    )

    paquete_co = calcular_paquete_dual_empleado(
        ficha=ficha_co,
        empleado=empleado_co,
        periodo=periodo_co,
        tasa_bcv=Decimal("1"),
        empresa=emp_co,
    )
    assert paquete_co["formal"]["lottt"].sso == Decimal("0")
    assert paquete_co["formal"]["lottt"].faov == Decimal("0")
    assert paquete_co["formal"]["lottt"].rpe == Decimal("0")
    assert paquete_co["formal"]["aporte_lopcymat_ves"] == Decimal("0.00")
    assert paquete_co["formal"]["total_deducciones_ves"] == Decimal("0.00")

    # Comparación directa con VE: sí calcula retenciones LOTTT (SSO / FAOV / RPE > 0)
    empleado_ve = Empleado.objects.create(
        empresa=emp_ve,
        nombre="Carlos",
        apellido="Rivas",
        cedula="V-19888777",
        fecha_ingreso=date(2024, 1, 15),
    )
    ficha_ve = FichaSalarialDual.objects.create(
        id_empresa=emp_ve,
        id_empleado=empleado_ve,
        salario_base_formal_ves=Decimal("1000.0000"),
        paquete_objetivo_mensual=Decimal("200.0000"),
        moneda_paquete=moneda_usd,
    )
    periodo_ve = PeriodoNomina.objects.create(
        id_empresa=emp_ve,
        nombre_periodo="Junio 2026 VE",
        fecha_inicio=date(2026, 6, 1),
        fecha_fin=date(2026, 6, 15),
        fecha_pago=date(2026, 6, 16),
        tipo_periodo="QUINCENAL",
        estado="ABIERTO",
    )
    paquete_ve = calcular_paquete_dual_empleado(
        ficha=ficha_ve,
        empleado=empleado_ve,
        periodo=periodo_ve,
        tasa_bcv=Decimal("50.0000"),
        empresa=emp_ve,
    )
    assert paquete_ve["formal"]["lottt"].sso > Decimal("0")
    assert paquete_ve["formal"]["lottt"].faov > Decimal("0")
    assert paquete_ve["formal"]["lottt"].rpe > Decimal("0")


# ── 5. LocaleMiddleware + i18n ES/EN + Endpoint Estado ───────────────────────


@pytest.mark.django_db
def test_locale_middleware_y_endpoint_i18n_es_en(moneda_usd):
    assert normalizar_idioma("en-US") == "en"
    assert normalizar_idioma("es-VE") == "es"
    assert normalizar_idioma("fr") is None
    assert parse_accept_language("fr-FR,en-US;q=0.9,es;q=0.7") == "en"
    assert parse_accept_language("en;q=0.6,es-VE;q=0.9") == "es"
    assert parse_accept_language("bad\x00header") is None
    assert msg_i18n("Hola", "Hello", idioma="en") == "Hello"

    emp_co = EmpresaFactory(
        nombre_legal="Andina i18n S.A.S.",
        identificador_fiscal="899999068-1",
        pais_codigo_iso="CO",
        id_moneda_base=moneda_usd,
    )
    user = UsuariosFactory(
        username="ola5_i18n_user",
        email="i18n@omni.test",
    )
    user.empresas.add(emp_co)

    client = APIClient()
    client.force_authenticate(user=user)

    # 1) Accept-Language: en-US
    res_en = client.get("/api/core/i18n/estado/", HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9")
    assert res_en.status_code == status.HTTP_200_OK
    assert res_en.data["idioma"] == "en"
    assert res_en.data["etiquetas"]["guardar"] == "Save"
    assert res_en["Content-Language"] == "en"
    assert "Accept-Language" in res_en["Vary"]

    # 2) Accept-Language: es-VE
    res_es = client.get("/api/core/i18n/estado/", HTTP_ACCEPT_LANGUAGE="es-VE,es;q=0.9")
    assert res_es.status_code == status.HTTP_200_OK
    assert res_es.data["idioma"] == "es"
    assert res_es.data["etiquetas"]["guardar"] == "Guardar"
    assert res_es["Content-Language"] == "es"

    # 3) Sin Accept-Language cae a preferencia user.idioma cuando está presente en sesión/usuario
    req_pref = RequestFactory().get("/api/core/i18n/estado/")
    req_pref.user = user
    user.idioma = "en"
    assert LocaleMiddleware._resolver_idioma(req_pref) == "en"

    # El middleware limpia el thread-local al terminar la request
    assert translation.get_language() in (None, "es", "es-ve")

    # 4) Endpoint /api/localizacion/estado/ expone etiqueta_fiscal e idioma
    res_loc = client.get(
        f"/api/localizacion/estado/?empresa={emp_co.id_empresa}",
        HTTP_ACCEPT_LANGUAGE="en-US",
    )
    assert res_loc.status_code == status.HTTP_200_OK
    assert res_loc.data["etiqueta_fiscal"] == "NIT"
    assert res_loc.data["idioma"] == "en"

    # 5) Error de validación localizado en serializer con header Accept-Language: en
    res_err_en = client.post(
        "/api/crm/clientes/",
        {
            "id_empresa": str(emp_co.id_empresa),
            "razon_social": "Cliente Inválido CO",
            "rif": "899999068-9",
        },
        format="json",
        HTTP_ACCEPT_LANGUAGE="en",
    )
    assert res_err_en.status_code == status.HTTP_400_BAD_REQUEST
    assert "Invalid NIT" in str(res_err_en.data)


@pytest.mark.django_db
def test_cobertura_bordes_ola5_pdfs_vacaciones_y_serializers(moneda_usd):
    from types import SimpleNamespace

    from django.core.exceptions import ValidationError

    from apps.compras.pdf_orden_compra import generar_pdf_orden_compra
    from apps.core.serializers import ContactoSerializer, EmpresaSerializer
    from apps.crm.models import Cliente
    from apps.localizacion.ports import ValidadorFiscal, ValidadorFiscalNoOp
    from apps.nomina.services_dual import crear_vacacion_individual
    from apps.proveedores.serializers import ProveedorSerializer
    from apps.saas.serializers import SignupSerializer
    from apps.ventas.pdf_documentos import generar_pdf_nota_venta

    # Base ValidadorFiscal.mensaje_error y ValidadorFiscalNoOp en ES/EN
    noop = ValidadorFiscalNoOp()
    assert "ID Fiscal" in ValidadorFiscal.mensaje_error(noop, "es")
    assert "Invalid" in ValidadorFiscal.mensaje_error(noop, "en")
    assert "Invalid Tax ID" in noop.mensaje_error("en")

    emp_co = EmpresaFactory(
        nombre_legal="Bordes CO S.A.S.",
        identificador_fiscal="899999068-1",
        pais_codigo_iso="CO",
        id_moneda_base=moneda_usd,
    )
    emp_us = EmpresaFactory(
        nombre_legal="Bordes US LLC",
        identificador_fiscal="12-3456789",
        pais_codigo_iso="US",
        id_moneda_base=moneda_usd,
    )
    user_us = UsuariosFactory(username="ola5_bordes_us", email="bordes_us@omni.test")
    user_us.empresas.add(emp_us)
    req_us = RequestFactory().post("/api/proveedores/proveedores/")
    req_us.user = user_us

    # PDFs Compra y Venta con etiqueta fiscal CO (NIT)
    empty_mgr = SimpleNamespace(select_related=lambda *_a: SimpleNamespace(all=lambda: []))
    orden_mock = SimpleNamespace(
        id_empresa=emp_co,
        id_proveedor=SimpleNamespace(razon_social="Prov CO", rif="899999068-1"),
        numero_orden="OC-CO-001",
        fecha_orden="2026-06-01",
        estado="BORRADOR",
        ambito="FISCAL",
        detalles=empty_mgr,
    )
    assert generar_pdf_orden_compra(orden_mock).startswith(b"%PDF-")

    nota_mock = SimpleNamespace(
        id_empresa=emp_co,
        id_cliente=SimpleNamespace(razon_social="Cli CO", rif="899999068-1"),
        numero_nota="NV-CO-001",
        fecha_nota="2026-06-01",
        estado="BORRADOR",
        ambito="GERENCIAL",
        detalles=empty_mgr,
    )
    assert generar_pdf_nota_venta(nota_mock).startswith(b"%PDF-")

    # EmpresaSerializer: normalización y nul-byte
    s_emp_ok = EmpresaSerializer(
        data={
            "nombre_legal": "Empresa CO Norm",
            "identificador_fiscal": "899.999.068-1",
            "pais_codigo_iso": "CO",
            "email_contacto": "norm@omni.test",
            "id_moneda_base": str(moneda_usd.id_moneda),
        }
    )
    assert s_emp_ok.is_valid(), s_emp_ok.errors
    assert s_emp_ok.validated_data["identificador_fiscal"] == "899999068-1"

    from rest_framework import serializers as drf_serializers

    with pytest.raises(drf_serializers.ValidationError):
        EmpresaSerializer().validate({"identificador_fiscal": "1234\x005", "pais_codigo_iso": "CO"})

    # ContactoSerializer: nul-byte (validate directo) e inválido US
    with pytest.raises(drf_serializers.ValidationError):
        ContactoSerializer(context={"request": req_us}).validate({"nombre": "Bad", "rif": "1234\x005"})
    sc_bad = ContactoSerializer(
        data={"nombre": "Bad", "rif": "00-1234567"},
        context={"request": req_us},
    )
    assert not sc_bad.is_valid()

    # ProveedorSerializer: resolución desde request en validate, nul-byte e inválido CO
    pv_norm = ProveedorSerializer(context={"request": req_us}).validate(
        {"razon_social": "Prov US Req", "rif": "123456789"}
    )
    assert pv_norm["rif"] == "12-3456789"
    with pytest.raises(drf_serializers.ValidationError):
        ProveedorSerializer(context={"request": req_us}).validate({"razon_social": "Prov", "rif": "899\x001"})

    sp_bad = ProveedorSerializer(
        data={"id_empresa": str(emp_co.id_empresa), "razon_social": "Prov Bad", "rif": "899999068-9"}
    )
    assert not sp_bad.is_valid()

    # SignupSerializer: nul-byte (validate directo) e inválido CO
    with pytest.raises(drf_serializers.ValidationError):
        SignupSerializer().validate({"empresa_identificador_fiscal": "899\x001", "codigo_pais": "CO"})
    ss = SignupSerializer(
        data={
            "empresa_nombre_legal": "Signup CO",
            "empresa_identificador_fiscal": "899999068-9",
            "empresa_email": "co@omni.test",
            "codigo_pais": "CO",
            "username": "user_co_bad",
            "email": "user_co_bad@omni.test",
            "password": "Str0ngPassword!2026",
        }
    )
    assert not ss.is_valid()
    assert "empresa_identificador_fiscal" in ss.errors

    # Cliente.clean() rechaza NIT inválido en CO
    cli_bad = Cliente(id_empresa=emp_co, razon_social="Cliente Bad Clean", rif="899999068-9")
    with pytest.raises(ValidationError):
        cli_bad.clean()

    # Onboarding determinístico para México, España y Genérico
    base_prop = {
        "pais_codigo_iso": "VE",
        "moneda_base_iso": "USD",
        "moneda_pais_iso": "VES",
        "moneda_referencia_iso": None,
        "modulos_activos": [],
        "activar_contabilidad": True,
        "crear_plan_cuentas": True,
        "contribuyente_iva": True,
        "aplica_igtf": True,
    }
    assert (
        _interpretar_onboarding_deterministico("empresa en mexico", dict(base_prop))["configuracion_propuesta"][
            "pais_codigo_iso"
        ]
        == "MX"
    )
    assert (
        _interpretar_onboarding_deterministico("empresa en españa", dict(base_prop))["configuracion_propuesta"][
            "pais_codigo_iso"
        ]
        == "ES"
    )
    assert (
        _interpretar_onboarding_deterministico("perfil generico internacional", dict(base_prop))[
            "configuracion_propuesta"
        ]["pais_codigo_iso"]
        == "GEN"
    )

    # Vacaciones no-VE (CO): sin bono vacacional VE por defecto
    empleado_co = Empleado.objects.create(
        empresa=emp_co,
        nombre="Sofía",
        apellido="Mora",
        cedula="CO-55667788",
        fecha_ingreso=date(2023, 1, 10),
    )
    FichaSalarialDual.objects.create(
        id_empresa=emp_co,
        id_empleado=empleado_co,
        salario_base_formal_ves=Decimal("1500.0000"),
        paquete_objetivo_mensual=Decimal("1500.0000"),
        moneda_paquete=moneda_usd,
    )
    vac_co = crear_vacacion_individual(
        empresa=emp_co,
        empleado=empleado_co,
        fecha_inicio=date(2026, 7, 1),
        fecha_fin=date(2026, 7, 10),
    )
    assert vac_co.dias_bono_vacacional == Decimal("0.00")


@pytest.mark.django_db
def test_remediacion_qa_pdfs_nul_json_y_accept_language_nan_dos(moneda_usd):
    """Regresiones QA Ola 5: PDFs CxC/Recibo, ProveedorSerializer JSON NUL y DoS/NaN Accept-Language."""
    from types import SimpleNamespace

    from rest_framework import serializers as drf_serializers

    from apps.crm.models import Cliente
    from apps.cuentas_por_cobrar.pdf_estado_cuenta import generar_pdf_estado_cuenta
    from apps.finanzas.pdf_recibo_pago import generar_pdf_recibo_pago
    from apps.proveedores.serializers import ProveedorSerializer

    emp_co = EmpresaFactory(
        nombre_legal="Andina QA S.A.S.",
        identificador_fiscal="899999068-1",
        pais_codigo_iso="CO",
        id_moneda_base=moneda_usd,
    )
    emp_mx = EmpresaFactory(
        nombre_legal="Norte QA S.A.",
        identificador_fiscal="XAXX010101000",
        pais_codigo_iso="MX",
        id_moneda_base=moneda_usd,
    )
    cli_co = Cliente.objects.create(id_empresa=emp_co, razon_social="Cliente CO QA", rif="899999068-1")

    # 1) PDFs transversales: estado de cuenta CxC y recibo de pago usan etiqueta dinámica (NIT / RFC)
    pdf_cxc = generar_pdf_estado_cuenta(emp_co, cli_co, fecha_corte=date(2026, 6, 15))
    assert pdf_cxc.startswith(b"%PDF-")

    pago_mock = SimpleNamespace(
        id_empresa=emp_mx,
        id_pago="pag-mx-1",
        tipo_operacion="INGRESO",
        fecha_pago="2026-06-15",
        tipo_documento="FACTURA",
        get_tipo_documento_display=lambda: "Factura",
        id_documento="doc-1",
        id_contacto=SimpleNamespace(nombre="Contacto MX", rif="XAXX010101000"),
        id_moneda=moneda_usd,
        id_metodo_pago=SimpleNamespace(nombre_metodo="Transferencia"),
        referencia="REF-MX-1",
        tasa=Decimal("1.0000"),
        monto=Decimal("250.00"),
    )
    pdf_recibo = generar_pdf_recibo_pago(pago_mock)
    assert pdf_recibo.startswith(b"%PDF-")

    # 2) ProveedorSerializer rechaza bytes NUL recursivamente incluso dentro de documento_json
    s_nul_json = ProveedorSerializer(
        data={
            "id_empresa": str(emp_co.id_empresa),
            "razon_social": "Prov JSON NUL",
            "rif": "899999068-1",
            "documento_json": {"meta": {"k": "bad\x00val"}},
        }
    )
    assert not s_nul_json.is_valid()
    with pytest.raises(drf_serializers.ValidationError):
        ProveedorSerializer().to_internal_value(
            {
                "id_empresa": str(emp_co.id_empresa),
                "razon_social": "Prov JSON NUL",
                "rif": "899999068-1",
                "documento_json": {"k": "bad\x00val"},
            }
        )

    # 3) parse_accept_language: descarta q=NaN / inf, limita a 16 segmentos y <= 512 chars
    assert parse_accept_language("en;q=NaN") is None
    assert parse_accept_language("en;q=inf,es;q=0.5") == "es"
    assert parse_accept_language("en;q=-inf,es;q=0.8") == "es"
    header_17 = ",".join(["fr"] * 16 + ["en"])
    assert parse_accept_language(header_17) is None
    header_masivo = "fr," * 200 + "en"
    assert parse_accept_language(header_masivo) is None
