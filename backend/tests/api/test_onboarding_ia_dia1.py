"""
Pruebas de integración y contrato para Onboarding Operativo Día 1,
Chat IA y Activación Modular de Micro-Apps (Plan 10 · PR-10.1).
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from django.core.management import call_command

from apps.almacenes.models import Almacen
from apps.contabilidad.models import (
    CentroCosto,
    DiarioContable,
    MapeoContable,
    PeriodoContable,
    PlanCuentas,
)
from apps.core import llm_gateway
from apps.core.models import Empresa, Roles, Sucursal, UsuarioRoles
from apps.finanzas.models import Caja, CajaFisica, MonedaEmpresaActiva
from apps.fiscal.models import ConfiguracionFiscalEmpresa, PeriodoFiscal, TasaIVAEmpresa

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture(autouse=True)
def _admin_onboarding(user_a, empresa_a, user_b, empresa_b):
    for user, emp in ((user_a, empresa_a), (user_b, empresa_b)):
        rol_admin, _ = Roles.objects.get_or_create(
            id_empresa=emp, nombre_rol="Administrador", defaults={"activo": True}
        )
        UsuarioRoles.objects.get_or_create(id_usuario=user, id_rol=rol_admin)


EXPECTED_CHECKLIST_KEYS = {
    "monedas_configuradas",
    "sucursal_creada",
    "almacen_creado",
    "caja_creada",
    "plan_cuentas_creado",
    "diarios_creados",
    "mapeos_completos",
    "configuracion_fiscal_creada",
    "periodos_abiertos",
}


class TestEstadoEInicializacionOnboarding:
    def test_estado_onboarding_inicial_y_aislamiento_tenant(self, client_a, client_b, empresa_a):
        resp = client_a.get(f"/api/core/empresas/{empresa_a.pk}/estado-onboarding/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["empresa_id"] == str(empresa_a.pk)
        assert set(data["checklist"].keys()) == EXPECTED_CHECKLIST_KEYS
        assert len(data["catalogo_micro_apps"]) == 30
        assert data["porcentaje_completado"] < 100
        assert data["onboarding_completado"] is False

        resp_cross = client_b.get(f"/api/core/empresas/{empresa_a.pk}/estado-onboarding/")
        assert resp_cross.status_code == 404

    def test_inicializar_operacion_ve_trimoneda_idempotente_y_modulos(self, client_a, client_b, empresa_a):
        payload = {
            "pais_codigo_iso": "VE",
            "moneda_base_iso": "USD",
            "moneda_pais_iso": "VES",
            "moneda_referencia_iso": "USDT",
            "nombre_sucursal": "Sede Caracas",
            "nombre_almacen": "Almacén Caracas",
            "nombre_caja": "Caja Caracas",
            "activar_contabilidad": True,
            "crear_plan_cuentas": True,
            "contribuyente_iva": True,
            "aplica_igtf": True,
            "modulos_activos": ["ventas", "flota"],
        }
        resp = client_a.post(
            f"/api/core/empresas/{empresa_a.pk}/inicializar-operacion/",
            payload,
            format="json",
        )
        assert resp.status_code == 200, resp.json()
        data = resp.json()
        assert data["porcentaje_completado"] == 100
        assert data["onboarding_completado"] is True
        assert data["contabilidad_activa"] is True
        assert data["localizacion_legal_activa"] is True
        assert data["localizacion_mercado_activa"] is True
        assert data["modulos_activos"] == ["ventas", "flota"]
        assert all(data["checklist"].values())

        assert PlanCuentas.objects.filter(id_empresa=empresa_a).count() >= 37
        assert DiarioContable.objects.filter(id_empresa=empresa_a).count() == 7
        assert MapeoContable.objects.filter(id_empresa=empresa_a).count() >= len(MapeoContable.TIPOS_ASIENTO)
        assert CentroCosto.objects.filter(id_empresa=empresa_a, codigo="CC-GEN").exists()
        assert ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa_a).exists()
        assert TasaIVAEmpresa.objects.filter(id_empresa=empresa_a).count() == 3
        assert PeriodoFiscal.objects.filter(id_empresa=empresa_a, cerrado=False).exists()
        assert PeriodoContable.objects.filter(id_empresa=empresa_a, estado="ABIERTO").exists()
        assert Sucursal.objects.filter(id_empresa=empresa_a).count() == 1
        assert Almacen.objects.filter(id_empresa=empresa_a).count() == 1
        assert Caja.objects.filter(empresa=empresa_a).count() == 1
        assert CajaFisica.objects.filter(empresa=empresa_a).count() == 1
        assert MonedaEmpresaActiva.objects.filter(
            empresa=empresa_a,
            moneda__codigo_iso="USDT",
            es_moneda_referencia=True,
        ).exists()

        cuentas_before = PlanCuentas.objects.filter(id_empresa=empresa_a).count()
        mapeos_before = MapeoContable.objects.filter(id_empresa=empresa_a).count()
        diarios_before = DiarioContable.objects.filter(id_empresa=empresa_a).count()

        # Idempotencia: segunda llamada no duplica estructuras
        resp2 = client_a.post(
            f"/api/core/empresas/{empresa_a.pk}/inicializar-operacion/",
            payload,
            format="json",
        )
        assert resp2.status_code == 200
        assert PlanCuentas.objects.filter(id_empresa=empresa_a).count() == cuentas_before
        assert MapeoContable.objects.filter(id_empresa=empresa_a).count() == mapeos_before
        assert DiarioContable.objects.filter(id_empresa=empresa_a).count() == diarios_before

        # Aislamiento multi-tenant
        resp_cross = client_b.post(
            f"/api/core/empresas/{empresa_a.pk}/inicializar-operacion/",
            payload,
            format="json",
        )
        assert resp_cross.status_code == 404

        # PATCH posterior a inicialización (VE <-> VEN normalizado)
        resp_patch_post = client_a.patch(
            f"/api/core/empresas/{empresa_a.pk}/",
            {"modulos_activos": ["ventas", "cobranza"]},
            format="json",
        )
        assert resp_patch_post.status_code == 200, resp_patch_post.json()
        assert resp_patch_post.json()["modulos_activos"] == ["ventas", "cobranza"]

    def test_inicializar_operacion_us_no_ve_sin_iva(self, client_a, empresa_a):
        resp = client_a.post(
            f"/api/core/empresas/{empresa_a.pk}/inicializar-operacion/",
            {
                "pais_codigo_iso": "US",
                "moneda_base_iso": "USD",
                "moneda_pais_iso": "USD",
                "moneda_referencia_iso": None,
                "activar_contabilidad": True,
                "crear_plan_cuentas": False,
                "contribuyente_iva": False,
                "aplica_igtf": False,
            },
            format="json",
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["pais_codigo_iso"] == "US"
        assert data["localizacion_legal_activa"] is False
        assert data["localizacion_mercado_activa"] is False
        tasas = list(TasaIVAEmpresa.objects.filter(id_empresa=empresa_a).values_list("tasa", flat=True))
        assert len(tasas) == 1
        assert float(tasas[0]) == 0.0

        # PATCH posterior a inicialización US <-> USA normalizado
        resp_patch_us = client_a.patch(
            f"/api/core/empresas/{empresa_a.pk}/",
            {"modulos_activos": ["despacho"]},
            format="json",
        )
        assert resp_patch_us.status_code == 200, resp_patch_us.json()
        assert resp_patch_us.json()["modulos_activos"] == ["despacho"]

    def test_modulos_invalidos_y_patch_empresa(self, client_a, empresa_a):
        resp_bad = client_a.post(
            f"/api/core/empresas/{empresa_a.pk}/inicializar-operacion/",
            {"modulos_activos": ["modulo_inventado"]},
            format="json",
        )
        assert resp_bad.status_code == 400

        resp_patch_ok = client_a.patch(
            f"/api/core/empresas/{empresa_a.pk}/",
            {"modulos_activos": ["flota", "flota", "despacho"]},
            format="json",
        )
        assert resp_patch_ok.status_code == 200
        assert resp_patch_ok.json()["modulos_activos"] == ["flota", "despacho"]

        resp_patch_bad_type = client_a.patch(
            f"/api/core/empresas/{empresa_a.pk}/",
            {"modulos_activos": "flota"},
            format="json",
        )
        assert resp_patch_bad_type.status_code == 400

        resp_patch_bad_id = client_a.patch(
            f"/api/core/empresas/{empresa_a.pk}/",
            {"modulos_activos": ["no_existe"]},
            format="json",
        )
        assert resp_patch_bad_id.status_code == 400


class TestOnboardingChatIA:
    @pytest.mark.parametrize(
        ("mensaje", "expected_mod"),
        [
            ("Queremos usar solo cobranza conectado a Odoo", "cobranza"),
            ("Solo flota y vehículos para despacho de camiones", "flota"),
            ("Solo POS para tienda de mostrador", "ventas"),
            ("Solo nómina dual y RRHH", "rrhh"),
            ("Distribuidora completa en Venezuela con manufactura y USDT sin igtf", "manufactura"),
            ("Operamos en Estados Unidos sin contabilidad", "ventas"),
            ("Empresa Venezuela BCV con contabilidad e IGTF", "contabilidad"),
        ],
    )
    def test_chat_fallback_deterministico_perfiles(self, client_a, empresa_a, mensaje, expected_mod):
        fake_gw = MagicMock()
        fake_gw.disponible.return_value = False
        with patch.object(llm_gateway, "get_gateway", return_value=fake_gw):
            resp = client_a.post(
                f"/api/core/empresas/{empresa_a.pk}/onboarding-chat/",
                {"mensajes": [{"role": "user", "content": mensaje}]},
                format="json",
            )
        assert resp.status_code == 200, resp.json()
        data = resp.json()
        assert data["modo_ia"] == "DETERMINISTICO"
        assert data["listo_para_aplicar"] is True
        assert expected_mod in data["configuracion_propuesta"]["modulos_activos"]

    def test_chat_mensaje_vacio_genera_preguntas(self, client_a, empresa_a):
        fake_gw = MagicMock()
        fake_gw.disponible.return_value = False
        with patch.object(llm_gateway, "get_gateway", return_value=fake_gw):
            resp = client_a.post(
                f"/api/core/empresas/{empresa_a.pk}/onboarding-chat/",
                {"mensajes": [{"role": "user", "content": "   "}]},
                format="json",
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["modo_ia"] == "DETERMINISTICO"
        assert len(data["preguntas_pendientes"]) >= 1

    def test_chat_con_llm_valido_y_fallback_ante_error(self, client_a, empresa_a):
        fake_gw = MagicMock()
        fake_gw.disponible.return_value = True
        fake_gw.generate.return_value = SimpleNamespace(
            text=(
                '{"respuesta": "Configuración sugerida por IA.", '
                '"configuracion_propuesta": {"pais_codigo_iso": "VE", "modulos_activos": ["flota", "compras"]}, '
                '"preguntas_pendientes": ["¿Cuántas sucursales tienes?"], '
                '"listo_para_aplicar": true}'
            )
        )
        with patch.object(llm_gateway, "get_gateway", return_value=fake_gw):
            resp = client_a.post(
                f"/api/core/empresas/{empresa_a.pk}/onboarding-chat/",
                {
                    "mensajes": [{"role": "user", "content": "Flota y compras en Venezuela"}],
                    "borrador_actual": {"pais_codigo_iso": "VE"},
                },
                format="json",
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["modo_ia"] == "LLM"
        assert data["configuracion_propuesta"]["modulos_activos"] == ["flota", "compras"]

        # JSON malformado -> fallback determinístico
        fake_gw.generate.return_value = SimpleNamespace(text="No es JSON")
        with patch.object(llm_gateway, "get_gateway", return_value=fake_gw):
            resp_mal = client_a.post(
                f"/api/core/empresas/{empresa_a.pk}/onboarding-chat/",
                {"mensajes": [{"role": "user", "content": "Solo flota"}]},
                format="json",
            )
        assert resp_mal.status_code == 200
        assert resp_mal.json()["modo_ia"] == "DETERMINISTICO"

        # Excepción LLMUnavailable -> fallback determinístico
        fake_gw.generate.side_effect = llm_gateway.LLMUnavailable("timeout")
        with patch.object(llm_gateway, "get_gateway", return_value=fake_gw):
            resp_err = client_a.post(
                f"/api/core/empresas/{empresa_a.pk}/onboarding-chat/",
                {"mensajes": [{"role": "user", "content": "Solo cobranza"}]},
                format="json",
            )
        assert resp_err.status_code == 200
        assert resp_err.json()["modo_ia"] == "DETERMINISTICO"

    def test_chat_aislamiento_cross_tenant_y_error_dominio(self, client_a, client_b, empresa_a):
        resp_cross = client_b.post(
            f"/api/core/empresas/{empresa_a.pk}/onboarding-chat/",
            {"mensajes": [{"role": "user", "content": "Solo flota"}]},
            format="json",
        )
        assert resp_cross.status_code == 404

        from apps.core import services_onboarding

        with patch.object(
            services_onboarding,
            "asistente_onboarding_chat",
            side_effect=services_onboarding.OnboardingError("error simulado"),
        ):
            resp_err = client_a.post(
                f"/api/core/empresas/{empresa_a.pk}/onboarding-chat/",
                {"mensajes": [{"role": "user", "content": "Solo flota"}]},
                format="json",
            )
        assert resp_err.status_code == 400


class TestSignupYSeedInicial:
    def test_seed_empresa_inicial_con_plan_cuentas(self, moneda_usd):
        call_command(
            "seed_empresa_inicial",
            "--nombre-legal=Seed Onboarding VE S.A.",
            "--rif=J-55555555-1",
            "--admin-username=seed_admin_onb",
            "--admin-email=seed_admin@onb.test",
            "--con-plan-cuentas",
            "--activar-contabilidad",
        )
        emp = Empresa.objects.get(identificador_fiscal="J-55555555-1")
        assert emp.contabilidad_activa is True
        assert PlanCuentas.objects.filter(id_empresa=emp).count() >= 37
        assert MapeoContable.objects.filter(id_empresa=emp).count() >= len(MapeoContable.TIPOS_ASIENTO)
        assert DiarioContable.objects.filter(id_empresa=emp).count() == 7
        assert Sucursal.objects.filter(id_empresa=emp).exists()
        assert Almacen.objects.filter(id_empresa=emp).exists()

    def test_signup_siembra_estructura_contable_dia1(self, api_client, moneda_usd):
        from apps.saas.models import Plan

        Plan.objects.get_or_create(
            nivel="FREE",
            defaults={
                "nombre": "Free Test",
                "precio_mensual": "0.00",
                "precio_anual": "0.00",
                "max_usuarios": 3,
                "max_empresas": 1,
                "max_documentos_mes": 100,
                "activo": True,
            },
        )
        resp = api_client.post(
            "/api/saas/signup/",
            {
                "empresa_nombre_legal": "Nueva Tenant IA C.A.",
                "empresa_identificador_fiscal": "J-77778888-1",
                "username": "nuevo_tenant_ia",
                "email": "nuevo@tenantia.test",
                "password": "PasswordFuerte2026!",
            },
            format="json",
        )
        assert resp.status_code in (200, 201), resp.json()
        emp = Empresa.objects.get(identificador_fiscal="J-77778888-1")
        assert emp.contabilidad_activa is False
        assert emp.onboarding_completado is False
        assert PlanCuentas.objects.filter(id_empresa=emp).count() >= 37
        assert MapeoContable.objects.filter(id_empresa=emp).count() >= len(MapeoContable.TIPOS_ASIENTO)
        assert Sucursal.objects.filter(id_empresa=emp).exists()
        assert Almacen.objects.filter(id_empresa=emp).exists()
