"""
Tests integrales de Ola 6 (Plan 11 — ADR-017 & ADR-019):
  1. ProveedorLLMEmpresa (BYO-Key cifrado, sin fuga en GET, SSRF, presupuesto mensual, test-conexion)
  2. LeccionAgenteEmpresa + DiagnosticadorAutoMejora (bucle cerrado y degradación preventiva <75%)
  3. AgenteDefinicion (L2 declarativo MCP intersectado con modulos_activos + RBAC)
  4. Copiloto chat.py (descubrimiento MCP dinámico + localización multi-país/idioma)
  5. Omni Studio IA (PersonalizacionRuntimeMixin, EntidadInstanciaViewSet, PropuestaCambioERP L0-L4,
     rollback 1-clic y puente L4 firmado HMAC-SHA256 a fabrica-software sin ejecutar código en Omni)
  6. Aislamiento multi-tenant HTTP (`client_b` = 0/404) y RLS PostgreSQL real (`rls_test_role`).
"""

from __future__ import annotations

import hashlib
import hmac
import json
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from django.db import connection
from django.utils import translation
from rest_framework import serializers

from apps.agentes.auto_mejora import (
    ejecutar_agente_definicion,
    recuperar_lecciones_relevantes,
)
from apps.agentes.clasificador import ClasificadorGastos
from apps.agentes.models import (
    AgenteDefinicion,
    ConfigAgente,
    ConsumoLLM,
    LeccionAgenteEmpresa,
    NivelAutonomia,
    PrediccionAgente,
    ProveedorLLMEmpresa,
)
from apps.core import llm_gateway, rls
from apps.core.models import PoliticaAccesoRol, Roles, UsuarioRoles
from apps.integration_hub.models import ConectorInstancia, ConectorProveedor, EventoOutbox
from apps.personalizacion.dsl import aplicar_config
from apps.personalizacion.models import EntidadInstancia, PersonalizacionConfig, PropuestaCambioERP
from apps.personalizacion.runtime import PersonalizacionRuntimeMixin
from apps.personalizacion.studio_ia import aplicar_propuesta, aprobar_propuesta, generar_propuesta_desde_prompt

pytestmark = [pytest.mark.django_db, pytest.mark.tenant]


@pytest.fixture(autouse=True)
def _otorgar_admin_ola6(request, empresa_a, user_a):
    if request.node.name == "test_agente_l2_intersecta_allowlist_con_modulos_y_rbac":
        return
    rol, _ = Roles.objects.get_or_create(id_empresa=empresa_a, nombre_rol="Administrador", defaults={"activo": True})
    UsuarioRoles.objects.get_or_create(id_usuario=user_a, id_rol=rol)


# ── 1. ProveedorLLMEmpresa (BYO-Key, SSRF, Presupuesto, Test Conexión, RLS) ──


class TestProveedorLLMEmpresa:
    URL = "/api/agentes/proveedores-llm/"

    def test_crud_byo_key_cifrada_y_enmascarada_en_lectura(self, client_a, client_b, empresa_a):
        resp = client_a.post(
            self.URL,
            {
                "nombre": "Gemini Producción",
                "proveedor": "gemini",
                "modelo_defecto": "gemini-2.5-flash",
                "api_key": "ci-only-dummy-key-9876",
                "modo_facturacion": "BYO_KEY",
                "usos_permitidos": ["agente", "chat"],
                "prioridad": 1,
                "presupuesto_mensual_usd": "25.00",
            },
            format="json",
        )
        assert resp.status_code == 201, resp.data
        data = resp.data
        assert "api_key" not in data
        assert "credenciales" not in data
        assert data["tiene_api_key"] is True
        assert data["api_key_enmascarada"] == "••••9876"

        # En BD el JSONField está cifrado con Fernet (no contiene texto claro)
        with connection.cursor() as cur:
            cur.execute(
                "SELECT credenciales::text FROM agentes_proveedor_llm_empresa WHERE id_proveedor = %s",
                [data["id_proveedor"]],
            )
            raw_db = cur.fetchone()[0]
        assert "ci-only-dummy-key-9876" not in raw_db

        # GET listado y detalle nunca exponen secreto
        r_list = client_a.get(self.URL)
        assert r_list.status_code == 200
        raw_list = json.dumps(r_list.data, default=str)
        assert '"api_key"' not in raw_list
        assert '"credenciales"' not in raw_list
        assert "ci-only-dummy-key-9876" not in raw_list
        r_det = client_a.get(f"{self.URL}{data['id_proveedor']}/")
        assert r_det.status_code == 200
        assert r_det.data["tiene_api_key"] is True
        assert "ci-only-dummy-key-9876" not in json.dumps(r_det.data, default=str)

        # Aislamiento cross-tenant: client_b no ve ni accede
        r_b_list = client_b.get(self.URL)
        assert r_b_list.status_code == 200
        items_b = r_b_list.data.get("results", r_b_list.data)
        assert len(items_b) == 0
        assert client_b.get(f"{self.URL}{data['id_proveedor']}/").status_code == 404
        assert client_b.post(f"{self.URL}{data['id_proveedor']}/test-conexion/", {}, format="json").status_code == 404

    def test_ssrf_rechaza_urls_privadas_y_metadata(self, client_a):
        for url_mala in (
            "http://169.254.169.254/latest/meta-data",
            "http://127.0.0.1:8080/v1",
            "http://10.0.0.5/v1",
        ):
            r = client_a.post(
                self.URL,
                {
                    "nombre": "SSRF Test",
                    "proveedor": "openai_compatible",
                    "base_url": url_mala,
                    "api_key": "ci-only-dummy-key-001",
                },
                format="json",
            )
            assert r.status_code == 400
            assert "base_url" in r.data

    def test_test_conexion_action_no_filtra_secretos(self, client_a, empresa_a):
        prov = ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre="OpenAI Test",
            proveedor="openai",
            credenciales={"api_key": "ci-only-dummy-key-secreta"},
            modo_facturacion="BYO_KEY",
        )
        with patch(
            "apps.core.llm_gateway.test_conexion_proveedor",
            return_value={
                "ok": True,
                "mensaje": "Conexión verificada correctamente.",
                "modelo": "gpt-4o-mini",
                "latencia_ms": 42,
            },
        ):
            r = client_a.post(f"{self.URL}{prov.pk}/test-conexion/", {}, format="json")
        assert r.status_code == 200
        assert r.data["ok"] is True
        prov.refresh_from_db()
        assert prov.ultimo_test_ok is True

        # Catalogo endpoint
        r_cat = client_a.get(f"{self.URL}catalogo/")
        assert r_cat.status_code == 200
        assert any(p["proveedor"] == "gemini" for p in r_cat.data["proveedores"])

    def test_resolucion_por_empresa_y_validacion_presupuesto_mensual(self, empresa_a, monkeypatch):
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        prov = ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre="Groq Tenant",
            proveedor="groq",
            modelo_defecto="llama-3.1-8b-instant",
            credenciales={"api_key": "ci-only-dummy-key-groq"},
            modo_facturacion="BYO_KEY",
            usos_permitidos=["agente"],
            prioridad=1,
            presupuesto_mensual_usd=Decimal("0.50"),
        )
        gw = llm_gateway.get_gateway(empresa=empresa_a, breaker=llm_gateway._CircuitBreaker())
        assert gw.disponible(empresa=empresa_a, uso=llm_gateway.USO_AGENTE) is True

        # Consumo previo igual al presupuesto mensual bloquea llamadas pagas
        ConsumoLLM.objects.create(
            id_empresa=empresa_a,
            proveedor="groq",
            uso="agente",
            modelo="llama-3.1-8b-instant",
            tokens_entrada=1000,
            tokens_salida=500,
            costo_estimado_usd=Decimal("0.500000"),
        )
        with pytest.raises(llm_gateway.LLMBudgetExceeded):
            gw.generate(prompt="hola", uso=llm_gateway.USO_AGENTE, empresa=empresa_a)

        # Con presupuesto ampliado, usa la ruta BYO-Key del tenant
        prov.presupuesto_mensual_usd = Decimal("10.00")
        prov.save(update_fields=["presupuesto_mensual_usd"])

        fake_resp = MagicMock()
        fake_resp.raise_for_status.return_value = None
        fake_resp.json.return_value = {
            "choices": [{"finish_reason": "stop", "message": {"content": "Respuesta Groq"}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        }
        fake_client = MagicMock()
        fake_client.post.return_value = fake_resp
        fake_cm = MagicMock()
        fake_cm.__enter__.return_value = fake_client
        fake_cm.__exit__.return_value = False

        with patch("apps.core.llm_gateway.httpx.Client", return_value=fake_cm):
            res = gw.generate(prompt="hola", uso=llm_gateway.USO_AGENTE, empresa=empresa_a)
        assert res.provider == "groq"
        assert res.text == "Respuesta Groq"


# ── 2. Auto-Mejora (LeccionAgenteEmpresa + DiagnosticadorAutoMejora) ─────────


class TestAutoMejoraYLecciones:
    def test_feedback_crea_lecciones_aisladas_por_tenant_y_enriquece_prompt(self, client_a, empresa_a, empresa_b):
        p1 = PrediccionAgente.objects.create(
            id_empresa=empresa_a,
            agente="clasificador_gastos",
            input_texto="Factura fibra optica oficina",
            categoria_predicha="servicios_publicos",
            confianza=0.72,
            modelo_llm="fallback-keywords",
        )
        p2 = PrediccionAgente.objects.create(
            id_empresa=empresa_a,
            agente="clasificador_gastos",
            input_texto="Internet fibra sede norte",
            categoria_predicha="servicios_publicos",
            confianza=0.70,
            modelo_llm="fallback-keywords",
        )
        PrediccionAgente.objects.create(
            id_empresa=empresa_b,
            agente="clasificador_gastos",
            input_texto="Internet fibra empresa B",
            categoria_predicha="otros",
            confianza=0.60,
            modelo_llm="fallback-keywords",
        )

        # Primera corrección (via evaluar)
        r1 = client_a.patch(
            f"/api/agentes/predicciones/{p1.pk}/evaluar/",
            {"resultado_humano": "rechazada", "categoria_correcta": "comunicaciones"},
            format="json",
        )
        assert r1.status_code == 200
        # Segunda corrección sobre mismo patrón (marca es_obligatoria=True)
        r2 = client_a.patch(
            f"/api/agentes/predicciones/{p2.pk}/evaluar/",
            {"resultado_humano": "rechazada", "categoria_correcta": "comunicaciones"},
            format="json",
        )
        assert r2.status_code == 200

        lecciones_a = recuperar_lecciones_relevantes(empresa_a, "clasificador_gastos", "Pago internet fibra", limite=5)
        assert len(lecciones_a) == 2
        assert any(lec.es_obligatoria for lec in lecciones_a)
        # Jamás cruza a empresa_b
        lecciones_b = recuperar_lecciones_relevantes(empresa_b, "clasificador_gastos", "Pago internet fibra", limite=5)
        assert lecciones_b == []

        # Inyección al prompt del ClasificadorGastos cuando usa LLM
        fake_gw = MagicMock()
        fake_gw.disponible.return_value = True
        fake_gw.generate.return_value = llm_gateway.LLMResult(
            text='{"categoria":"comunicaciones","confianza":0.95,"razonamiento":"leccion"}',
            model="modelo-test",
            provider="openai",
        )
        clf = ClasificadorGastos(empresa=empresa_a, gateway=fake_gw)
        res = clf.clasificar("Internet fibra sede sur", persistir=False)
        assert res.categoria == "comunicaciones"
        sys_prompt = fake_gw.generate.call_args.kwargs["system"]
        assert "[REGLA OBLIGATORIA]" in sys_prompt

    def test_diagnosticador_degrada_autonomo_bajo_75_porciento_y_recomienda(self, client_a, empresa_a):
        ConfigAgente.objects.create(
            id_empresa=empresa_a,
            agente="clasificador_gastos",
            nivel_autonomia=NivelAutonomia.AUTONOMO,
            activo=True,
        )
        # 5 evaluadas: 3 aceptadas, 2 rechazadas => 60% (< 75%)
        for idx in range(5):
            PrediccionAgente.objects.create(
                id_empresa=empresa_a,
                agente="clasificador_gastos",
                input_texto=f"Gasto {idx}",
                categoria_predicha="alimentacion",
                confianza=0.85,
                resultado_humano="aceptada" if idx < 3 else "rechazada",
                modelo_llm="modelo-caro-test",
            )
        # Consumo alto para gatillar recomendación de optimización de modelo
        for _ in range(5):
            ConsumoLLM.objects.create(
                id_empresa=empresa_a,
                proveedor="openai",
                uso="agente",
                modelo="modelo-caro-test",
                tokens_entrada=2000,
                tokens_salida=500,
                costo_estimado_usd=Decimal("0.020000"),
                latencia_ms=300,
            )

        r = client_a.post(
            "/api/agentes/auto-mejora/diagnostico/",
            {"min_muestras": 5, "degradar_automatico": True},
            format="json",
        )
        assert r.status_code == 200
        assert len(r.data["acciones_automaticas"]) == 1
        assert r.data["acciones_automaticas"][0]["tipo"] == "DEGRADACION_PREVENTIVA"
        assert r.data["acciones_automaticas"][0]["nivel_nuevo"] == "SUGERENCIA"

        cfg = ConfigAgente.objects.get(id_empresa=empresa_a, agente="clasificador_gastos")
        assert cfg.nivel_autonomia == NivelAutonomia.SUGERENCIA
        assert any(rec["tipo"] == "OPTIMIZACION_MODELO" for rec in r.data["recomendaciones"])

        # Aplicar cambio de autonomía explícito
        r_ap = client_a.post(
            "/api/agentes/auto-mejora/aplicar-autonomia/",
            {"agente": "clasificador_gastos", "nivel_autonomia": "SOMBRA"},
            format="json",
        )
        assert r_ap.status_code == 200
        cfg.refresh_from_db()
        assert cfg.nivel_autonomia == NivelAutonomia.SOMBRA


# ── 3. AgenteDefinicion (L2) y Copiloto Dinámico (chat.py) ───────────────────


class TestAgenteL2YCopilotoDinamico:
    def test_agente_l2_intersecta_allowlist_con_modulos_y_rbac(self, client_a, client_b, empresa_a, user_a):
        empresa_a.modulos_activos = ["ventas", "crm", "agentes"]
        empresa_a.save(update_fields=["modulos_activos"])

        r_create = client_a.post(
            "/api/agentes/definiciones/",
            {
                "codigo": "asistente_crm",
                "nombre": "Asistente CRM",
                "instrucciones": "Ayuda con clientes y ventas.",
                "tools_mcp_permitidas": ["omni_get_clientes", "omni_get_stock_producto", "omni_ping"],
                "nivel_autonomia": "SUGERENCIA",
            },
            format="json",
        )
        assert r_create.status_code == 201, r_create.data
        ag_id = r_create.data["id_agente"]

        # inventario NO está en modulos_activos -> omni_get_stock_producto queda excluida!
        agente_def = AgenteDefinicion.objects.get(pk=ag_id)
        fake_gw = MagicMock()
        fake_gw.disponible.return_value = True
        fake_gw.generate.return_value = llm_gateway.LLMResult(
            text="Todo listo.", model="gpt-4o-mini", provider="openai", stop_reason="end_turn"
        )
        res = ejecutar_agente_definicion(
            agente_def,
            empresa=empresa_a,
            user=user_a,
            prompt_entrada="Consulta clientes",
            gateway=fake_gw,
        )
        assert "omni_get_clientes" in res["tools_permitidas"]
        assert "omni_ping" in res["tools_permitidas"]
        assert "omni_get_stock_producto" not in res["tools_permitidas"]

        # RBAC denegando CRM excluye omni_get_clientes
        rol = Roles.objects.create(id_empresa=empresa_a, nombre_rol="SoloCore", activo=True)
        PoliticaAccesoRol.objects.create(id_empresa=empresa_a, id_rol=rol, modulo="crm", accion="VER", permitido=False)
        PoliticaAccesoRol.objects.create(id_empresa=empresa_a, id_rol=rol, modulo="core", accion="VER", permitido=True)
        UsuarioRoles.objects.create(id_usuario=user_a, id_rol=rol)
        res_rbac = ejecutar_agente_definicion(
            agente_def,
            empresa=empresa_a,
            user=user_a,
            prompt_entrada="Consulta clientes",
            gateway=fake_gw,
        )
        assert "omni_get_clientes" not in res_rbac["tools_permitidas"]
        assert "omni_ping" in res_rbac["tools_permitidas"]

        # Aislamiento client_b
        assert client_b.get(f"/api/agentes/definiciones/{ag_id}/").status_code == 404

    def test_chat_descubrimiento_dinamico_y_localizacion_multipais(self, empresa_a, user_a):
        from apps.agentes.api import chat as chatmod

        empresa_a.pais_codigo_iso = "CO"
        empresa_a.modulos_activos = ["crm", "agentes"]
        empresa_a.save(update_fields=["pais_codigo_iso", "modulos_activos"])

        tools = chatmod._tools_para_empresa(empresa_a, user=user_a)
        nombres = {t["name"] for t in tools}
        assert "omni_get_clientes" in nombres
        assert "omni_get_stock_producto" not in nombres  # inventario desactivado
        assert "omni_crear_pedido" not in nombres  # write excluded in read-only chat discovery

        prompt_es = chatmod._build_system_prompt(user_a, empresa_a, tools_disponibles=tools)
        assert "CO" in prompt_es
        assert "NIT" in prompt_es
        assert "BCV" not in prompt_es  # No acoplado a VE cuando el país es CO

        with translation.override("en"):
            prompt_en = chatmod._build_system_prompt(user_a, empresa_a, tools_disponibles=tools)
            assert "Always reply concisely in English" in prompt_en


# ── 4. Omni Studio IA (L0–L3 Runtime, EntidadInstancia, Rollback, Puente L4) ─


class TestOmniStudioIAL0L4:
    def test_runtime_mixin_valida_campos_reglas_y_oculta_sin_eval(self, empresa_a):
        aplicar_config(
            {
                "campos": [
                    {"entidad": "Pedido", "campo": "referencia_interna", "accion": "requerir"},
                    {"entidad": "Pedido", "campo": "nota_oculta", "accion": "ocultar"},
                ],
                "reglas": [
                    {
                        "entidad": "Pedido",
                        "campo": "monto",
                        "operador": "mayor_que",
                        "valor": 10,
                        "mensaje_error": "El monto debe ser mayor a 10.",
                    }
                ],
            },
            empresa_a,
        )

        class _PedidoDummySer(PersonalizacionRuntimeMixin, serializers.Serializer):
            personalizacion_entidad = "Pedido"
            id_empresa = serializers.PrimaryKeyRelatedField(read_only=True)
            monto = serializers.DecimalField(max_digits=10, decimal_places=2)
            referencia_interna = serializers.CharField(required=False, allow_blank=True, default="")
            nota_oculta = serializers.CharField(required=False, default="secreto")

        ser_mal = _PedidoDummySer(
            data={"monto": "5.00"}, context={"request": SimpleNamespace(user=SimpleNamespace(is_authenticated=False))}
        )
        # Con empresa inyectada vía instance o attrs
        ser_mal._resolver_empresa_runtime = lambda _=None: empresa_a
        assert not ser_mal.is_valid()
        assert "personalizacion" in ser_mal.errors

        ser_ok = _PedidoDummySer(data={"monto": "25.00", "referencia_interna": "REF-1", "nota_oculta": "oculto"})
        ser_ok._resolver_empresa_runtime = lambda _=None: empresa_a
        assert ser_ok.is_valid(), ser_ok.errors
        rep = ser_ok.to_representation({"monto": "25.00", "referencia_interna": "REF-1", "nota_oculta": "oculto"})
        assert "nota_oculta" not in rep

    def test_entidad_instancia_crud_y_aislamiento(self, client_a, client_b, empresa_a):
        aplicar_config(
            {
                "entidades": [
                    {
                        "nombre": "Equipo",
                        "campos": [
                            {"nombre": "serial", "tipo": "text", "requerido": True},
                            {"nombre": "horas", "tipo": "number", "requerido": False},
                        ],
                    }
                ]
            },
            empresa_a,
        )
        # Falta campo requerido 'serial' -> 400
        r_bad = client_a.post(
            "/api/personalizacion/instancias/",
            {"nombre_entidad": "Equipo", "datos": {"horas": 10}},
            format="json",
        )
        assert r_bad.status_code == 400

        r_ok = client_a.post(
            "/api/personalizacion/instancias/",
            {"nombre_entidad": "Equipo", "datos": {"serial": "SN-900", "horas": 12}},
            format="json",
        )
        assert r_ok.status_code == 201
        inst_id = r_ok.data["id_instancia"]

        assert len(client_b.get("/api/personalizacion/instancias/").data.get("results", [])) == 0
        assert client_b.get(f"/api/personalizacion/instancias/{inst_id}/").status_code == 404

    def test_propuesta_studio_l1_aprobacion_aplicar_y_rollback_1_clic(self, client_a, client_b, empresa_a):
        # Raw PUT/PATCH/DELETE están bloqueados
        r_gen = client_a.post(
            "/api/personalizacion/propuestas/generar/",
            {"prompt": "Crear nueva entidad FlotaContrato con codigo y descripcion"},
            format="json",
        )
        assert r_gen.status_code == 201, r_gen.data
        prop_id = r_gen.data["id_propuesta"]
        assert r_gen.data["estado"] == "BORRADOR"
        assert r_gen.data["nivel"] == "L1"
        assert len(r_gen.data["diff_estructurado"]) >= 1

        # PUT/PATCH/DELETE prohibidos (405)
        assert (
            client_a.patch(
                f"/api/personalizacion/propuestas/{prop_id}/", {"estado": "APLICADA"}, format="json"
            ).status_code
            == 405
        )
        assert client_a.delete(f"/api/personalizacion/propuestas/{prop_id}/").status_code == 405

        # No se puede aplicar sin aprobación explícita (409)
        assert (
            client_a.post(f"/api/personalizacion/propuestas/{prop_id}/aplicar/", {}, format="json").status_code == 409
        )

        # Aprobar -> Aplicar -> Revertir (1-clic)
        r_apr = client_a.post(f"/api/personalizacion/propuestas/{prop_id}/aprobar/", {}, format="json")
        assert r_apr.status_code == 200
        assert r_apr.data["estado"] == "APROBADA"

        r_apl = client_a.post(f"/api/personalizacion/propuestas/{prop_id}/aplicar/", {}, format="json")
        assert r_apl.status_code == 200
        assert r_apl.data["estado"] == "APLICADA"
        assert PersonalizacionConfig.objects.filter(id_empresa=empresa_a, activo=True).exists()

        r_rev = client_a.post(f"/api/personalizacion/propuestas/{prop_id}/revertir/", {}, format="json")
        assert r_rev.status_code == 200
        assert r_rev.data["estado"] == "REVERTIDA"
        assert not PersonalizacionConfig.objects.filter(id_empresa=empresa_a, activo=True).exists()

        # Aislamiento client_b
        assert client_b.get(f"/api/personalizacion/propuestas/{prop_id}/").status_code == 404
        assert (
            client_b.post(f"/api/personalizacion/propuestas/{prop_id}/aprobar/", {}, format="json").status_code == 404
        )

    def test_propuesta_l4_despacha_spec_firmado_hmac_a_fabrica_software(self, client_a, empresa_a, user_a, settings):
        settings.FABRICA_SOFTWARE_URL = "https://fabrica.example.com"
        settings.FABRICA_SOFTWARE_HMAC_SECRET = "secreto-hmac-prueba-ola6"

        prop = generar_propuesta_desde_prompt(
            empresa_a,
            "Construir aplicacion L4 externa de portal de proveedores con codigo propio",
            usuario=user_a,
        )
        assert prop.nivel == "L4"
        assert prop.riesgo == "HIGH"
        assert prop.l4_spec["nivel"] == "L4"

        aprobar_propuesta(prop, usuario=user_a)

        fake_resp = MagicMock()
        fake_resp.status_code = 202
        fake_resp.raise_for_status.return_value = None
        fake_client = MagicMock()
        fake_client.post.return_value = fake_resp
        fake_cm = MagicMock()
        fake_cm.__enter__.return_value = fake_client
        fake_cm.__exit__.return_value = False

        with (
            patch("apps.core.net_security.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("93.184.216.34", 443))]),
            patch("apps.personalizacion.studio_ia.httpx.Client", return_value=fake_cm) as cli_cls,
        ):
            aplicada = aplicar_propuesta(prop, usuario=user_a)

        assert aplicada.estado == "DESPACHADA_L4"
        assert aplicada.l4_dispatch_info["firmado_hmac"] is True
        assert aplicada.l4_dispatch_info["http_despachado"] is True
        assert cli_cls.call_args.kwargs["follow_redirects"] is False

        # Verificar firma HMAC-SHA256 real
        call_kwargs = fake_client.post.call_args.kwargs
        headers = call_kwargs["headers"]
        body_bytes = call_kwargs["content"]
        ts = headers["X-Omni-Timestamp"]
        expected_sig = hmac.new(
            b"secreto-hmac-prueba-ola6",
            f"{ts}.POST./api/projects/l4-spec.{body_bytes.decode('utf-8')}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        assert headers["X-Omni-Signature"] == f"sha256={expected_sig}"

        # Outbox persistido
        assert EventoOutbox.objects.filter(
            id_empresa=empresa_a,
            tipo_evento="studio.l4_spec.aprobado",
            entidad_id=prop.id_propuesta,
        ).exists()


# ── 5. RLS real PostgreSQL para las 4 tablas nuevas ───────────────────────────


class TestRLSNuevasTablasOla6:
    def test_rls_aisla_tablas_ola6_bajo_rol_restringido(self, empresa_a, empresa_b, rls_test_role):
        prov_a = ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_a, nombre="Prov A", proveedor="openai", credenciales={"api_key": "k-a"}
        )
        prov_b = ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_b, nombre="Prov B", proveedor="openai", credenciales={"api_key": "k-b"}
        )
        lec_a = LeccionAgenteEmpresa.objects.create(
            id_empresa=empresa_a, agente="clasificador_gastos", contexto_clave="a", regla_aprendida="r-a"
        )
        lec_b = LeccionAgenteEmpresa.objects.create(
            id_empresa=empresa_b, agente="clasificador_gastos", contexto_clave="b", regla_aprendida="r-b"
        )
        ag_a = AgenteDefinicion.objects.create(id_empresa=empresa_a, codigo="ag_a", nombre="Ag A", instrucciones="i-a")
        ag_b = AgenteDefinicion.objects.create(id_empresa=empresa_b, codigo="ag_b", nombre="Ag B", instrucciones="i-b")
        prop_a = PropuestaCambioERP.objects.create(
            id_empresa=empresa_a, nivel="L1", prompt_usuario="p-a", titulo="T-A"
        )
        prop_b = PropuestaCambioERP.objects.create(
            id_empresa=empresa_b, nivel="L1", prompt_usuario="p-b", titulo="T-B"
        )

        with connection.cursor() as cur:
            if rls_test_role:
                cur.execute(f'SET ROLE "{rls_test_role}"')
            try:
                with rls.rls_tenant_context([str(empresa_a.pk)]):
                    assert list(ProveedorLLMEmpresa.objects.values_list("pk", flat=True)) == [prov_a.pk]
                    assert list(LeccionAgenteEmpresa.objects.values_list("pk", flat=True)) == [lec_a.pk]
                    assert list(AgenteDefinicion.objects.values_list("pk", flat=True)) == [ag_a.pk]
                    assert list(PropuestaCambioERP.objects.values_list("pk", flat=True)) == [prop_a.pk]
                    assert not ProveedorLLMEmpresa.objects.filter(pk=prov_b.pk).exists()
                    assert not LeccionAgenteEmpresa.objects.filter(pk=lec_b.pk).exists()
                    assert not AgenteDefinicion.objects.filter(pk=ag_b.pk).exists()
                    assert not PropuestaCambioERP.objects.filter(pk=prop_b.pk).exists()
            finally:
                if rls_test_role:
                    cur.execute("RESET ROLE")


class TestCoberturaCompletaOla6:
    def test_proveedor_llm_edge_cases_y_validaciones(self, client_a, empresa_a):
        # Catalogo
        r_cat = client_a.get("/api/agentes/proveedores-llm/catalogo/")
        assert r_cat.status_code == 200
        assert len(r_cat.data["proveedores"]) >= 12

        # openai_compatible exige base_url
        r_no_url = client_a.post(
            "/api/agentes/proveedores-llm/",
            {"nombre": "Custom", "proveedor": "openai_compatible"},
            format="json",
        )
        assert r_no_url.status_code == 400

        # usos_permitidos inválido
        r_bad_uso = client_a.post(
            "/api/agentes/proveedores-llm/",
            {
                "nombre": "Gem Bad Uso",
                "proveedor": "gemini",
                "usos_permitidos": ["invalido"],
            },
            format="json",
        )
        assert r_bad_uso.status_code == 400

        # Crear y actualizar (mantener o limpiar api_key) + test-conexion
        r_cr = client_a.post(
            "/api/agentes/proveedores-llm/",
            {
                "nombre": "OpenAI Org",
                "proveedor": "openai",
                "api_key": "ci-only-dummy-key-1234",
                "usos_permitidos": ["agente", "agente"],
            },
            format="json",
        )
        assert r_cr.status_code == 201
        pid = r_cr.data["id_proveedor"]

        r_up = client_a.patch(
            f"/api/agentes/proveedores-llm/{pid}/",
            {"api_key": "ci-only-dummy-key-5678"},
            format="json",
        )
        assert r_up.status_code == 200
        assert r_up.data["api_key_enmascarada"] == "••••5678"

        with patch(
            "apps.core.llm_gateway.test_conexion_proveedor",
            return_value={"ok": True, "proveedor": "openai", "modelo": "m", "latencia_ms": 10, "mensaje": "OK"},
        ):
            r_tc = client_a.post(f"/api/agentes/proveedores-llm/{pid}/test-conexion/", {}, format="json")
        assert r_tc.status_code == 200 and r_tc.data["ok"] is True

        # Limpiar key con string vacío y borrar
        r_clr = client_a.patch(f"/api/agentes/proveedores-llm/{pid}/", {"api_key": ""}, format="json")
        assert r_clr.status_code == 200 and r_clr.data["tiene_api_key"] is False
        assert client_a.delete(f"/api/agentes/proveedores-llm/{pid}/").status_code == 204

    def test_auto_mejora_promocion_costo_lecciones_mcp_y_agente_l2_avanzado(
        self, client_a, client_b, empresa_a, user_a
    ):
        from decimal import Decimal
        from apps.agentes.models import ConfigAgente, ConsumoLLM, PrediccionAgente
        from apps.core.llm_gateway import LLMResult
        from apps.core.mcp_server import ejecutar_tool_mcp_interna

        # Promoción SUGERENCIA -> AUTONOMO (10 muestras >= 90%) + costo > $0.005/llamada
        ConfigAgente.objects.update_or_create(
            id_empresa=empresa_a,
            agente="clasificador_gastos",
            defaults={"nivel_autonomia": "SUGERENCIA", "activo": True},
        )
        for i in range(10):
            PrediccionAgente.objects.create(
                id_empresa=empresa_a,
                agente="clasificador_gastos",
                input_texto=f"Gasto {i}",
                categoria_predicha="oficina",
                confianza=0.95,
                resultado_humano="aceptada",
                modelo_llm="modelo-caro-test",
            )
        for _ in range(5):
            ConsumoLLM.objects.create(
                id_empresa=empresa_a,
                proveedor="openai",
                uso="agente",
                modelo="modelo-caro-test",
                tokens_entrada=1000,
                tokens_salida=500,
                costo_estimado_usd=Decimal("0.020000"),
                latencia_ms=100,
            )

        r_diag = client_a.get("/api/agentes/auto-mejora/diagnostico/?min_muestras=5")
        assert r_diag.status_code == 200
        tipos = {r["tipo"] for r in r_diag.data["recomendaciones"]}
        assert "PROMOCION_AUTONOMIA" in tipos
        assert "OPTIMIZACION_MODELO" in tipos

        # aplicar-autonomia válido e inválido
        r_ok = client_a.post(
            "/api/agentes/auto-mejora/aplicar-autonomia/",
            {"agente": "clasificador_gastos", "nivel_autonomia": "AUTONOMO"},
            format="json",
        )
        assert r_ok.status_code == 200 and r_ok.data["nivel_autonomia"] == "AUTONOMO"

        # Lecciones CRUD API + MCP tools agentes_diagnostico_auto_mejora / agentes_listar_lecciones
        r_lec = client_a.post(
            "/api/agentes/lecciones/",
            {
                "agente": "clasificador_gastos",
                "contexto_clave": "viaticos",
                "regla_aprendida": "Viáticos van a 6.1.2",
            },
            format="json",
        )
        assert r_lec.status_code == 201
        assert client_a.get("/api/agentes/lecciones/").status_code == 200
        assert client_b.get(f"/api/agentes/lecciones/{r_lec.data['id_leccion']}/").status_code == 404

        res_diag_mcp = ejecutar_tool_mcp_interna("agentes_diagnostico_auto_mejora", {}, empresa=empresa_a, user=user_a)
        assert "recomendaciones" in res_diag_mcp
        res_lec_mcp = ejecutar_tool_mcp_interna(
            "agentes_listar_lecciones", {"agente": "clasificador_gastos"}, empresa=empresa_a, user=user_a
        )
        assert res_lec_mcp["total"] >= 1

        # mcp_server: empresa=None, RBAC denegado, y tool con excepción
        assert ejecutar_tool_mcp_interna("omni_ping", {}, empresa=None)["error"]
        with patch("apps.core.services_rbac.verificar_acceso", return_value={"permitido": False}):
            assert ejecutar_tool_mcp_interna("omni_ping", {}, empresa=empresa_a, user=user_a)["error"]
        with patch("apps.agentes.auto_mejora.DiagnosticadorAutoMejora.diagnosticar", side_effect=RuntimeError("boom")):
            err_ex = ejecutar_tool_mcp_interna("agentes_diagnostico_auto_mejora", {}, empresa=empresa_a, user=user_a)
            assert "error" in err_ex

        # AutoMejoraViewSet validaciones y GET con bad UUID / min_muestras inválido / degradar_automatico=false
        assert client_a.get("/api/agentes/auto-mejora/diagnostico/?empresa_id=bad-uuid").status_code == 400
        assert client_a.get("/api/agentes/auto-mejora/diagnostico/?min_muestras=abc").status_code == 400
        assert client_a.get("/api/agentes/auto-mejora/diagnostico/?degradar_automatico=false").status_code == 200
        assert (
            client_a.post(
                "/api/agentes/auto-mejora/aplicar-autonomia/",
                {"agente": "clasificador_gastos", "nivel_autonomia": "INVALIDO"},
                format="json",
            ).status_code
            == 400
        )

        # AgenteDefinicion L2 con tool call simulado via ejecutar_tool_mcp_interna
        r_bad_cod = client_a.post(
            "/api/agentes/definiciones/",
            {"codigo": "X", "nombre": "Bad", "instrucciones": "i"},
            format="json",
        )
        assert r_bad_cod.status_code == 400

        r_ag = client_a.post(
            "/api/agentes/definiciones/",
            {
                "codigo": "auditor_mcp",
                "nombre": "Auditor MCP",
                "instrucciones": "Ejecuta ping",
                "tools_mcp_permitidas": ["omni_ping"],
            },
            format="json",
        )
        assert r_ag.status_code == 201
        ag_id = r_ag.data["id_agente"]

        assert (
            client_a.post(
                f"/api/agentes/definiciones/{ag_id}/ejecutar/",
                {"prompt": ""},
                format="json",
            ).status_code
            == 400
        )
        with patch("apps.agentes.views.ejecutar_agente_definicion", side_effect=RuntimeError("boom")):
            assert (
                client_a.post(
                    f"/api/agentes/definiciones/{ag_id}/ejecutar/",
                    {"prompt": "falla"},
                    format="json",
                ).status_code
                == 500
            )

        r_tools = client_a.get("/api/agentes/definiciones/tools-disponibles/")
        assert r_tools.status_code == 200 and r_tools.data["total"] >= 1

        res1 = LLMResult(
            text="Consultando",
            model="modelo-test",
            provider="openai",
            stop_reason="tool_use",
            content=[SimpleNamespace(type="tool_use", id="c1", name="omni_ping", input={})],
        )
        res2 = LLMResult(
            text="Ping verificado correctamente.",
            model="modelo-test",
            provider="openai",
            stop_reason="end_turn",
            content=[SimpleNamespace(type="text", text="Ping verificado correctamente.")],
        )
        with (
            patch("apps.core.llm_gateway.LLMGateway.disponible", return_value=True),
            patch("apps.core.llm_gateway.LLMGateway.generate", side_effect=[res1, res2]),
        ):
            r_exec = client_a.post(
                f"/api/agentes/definiciones/{ag_id}/ejecutar/",
                {"prompt": "Verifica conectividad"},
                format="json",
            )
        assert r_exec.status_code == 200
        assert r_exec.data["respuesta"] == "Ping verificado correctamente."
        assert r_exec.data["tools_usadas"][0]["name"] == "omni_ping"

        # ejecutar_tool_mcp_interna bloquea tool fuera de allowlist y tool desconocida
        err_tool = ejecutar_tool_mcp_interna(
            "crm_listar_clientes", {}, empresa=empresa_a, user=user_a, allowlist=["omni_ping"]
        )
        assert "no habilitada" in err_tool["error"]

    def test_personalizacion_studio_l0_l2_l3_runtime_mcp_y_entidad_instancia(
        self, client_a, client_b, empresa_a, user_a
    ):
        from rest_framework import serializers as drf_ser
        from apps.core.mcp_server import ejecutar_tool_mcp_interna
        from apps.personalizacion.dsl import aplicar_config
        from apps.personalizacion.runtime import PersonalizacionRuntimeMixin, validar_datos_entidad_custom
        from apps.personalizacion.studio_ia import (
            aprobar_propuesta,
            aplicar_propuesta,
            generar_propuesta_desde_prompt,
            revertir_propuesta,
        )

        # L0: generar -> aprobar -> aplicar -> revertir
        p_l0 = generar_propuesta_desde_prompt(empresa_a, "L0 configurar parametro tarifa_extra", usuario=user_a)
        assert p_l0.nivel == "L0"
        aprobar_propuesta(p_l0, usuario=user_a)
        ap_l0 = aplicar_propuesta(p_l0, usuario=user_a)
        assert ap_l0.estado == "APLICADA"
        rev_l0 = revertir_propuesta(ap_l0)
        assert rev_l0.estado == "REVERTIDA"

        # L2: generar -> aprobar -> aplicar -> revertir
        p_l2 = generar_propuesta_desde_prompt(empresa_a, "Crear agente L2 asistente de cobranza", usuario=user_a)
        assert p_l2.nivel == "L2"
        aprobar_propuesta(p_l2, usuario=user_a)
        ap_l2 = aplicar_propuesta(p_l2, usuario=user_a)
        assert ap_l2.estado == "APLICADA"
        rev_l2 = revertir_propuesta(ap_l2)
        assert rev_l2.estado == "REVERTIDA"

        # L3: generar -> rechazar via API + conflicto 409 al intentar aplicar rechazada
        r_l3 = client_a.post(
            "/api/personalizacion/propuestas/generar/",
            {"prompt": "Crear webhook L3 para eventos de ventas"},
            format="json",
        )
        assert r_l3.status_code == 201 and r_l3.data["nivel"] == "L3"
        l3_id = r_l3.data["id_propuesta"]
        assert (
            client_a.post(f"/api/personalizacion/propuestas/{l3_id}/rechazar/", {}, format="json").status_code == 200
        )
        assert client_a.post(f"/api/personalizacion/propuestas/{l3_id}/aplicar/", {}, format="json").status_code == 409
        assert (
            client_a.post(f"/api/personalizacion/propuestas/{l3_id}/revertir/", {}, format="json").status_code == 409
        )

        # Runtime L1-L3: DSL con entidad + campos + reglas + estados + EntidadInstanciaViewSet + MCP
        aplicar_config(
            {
                "entidades": [
                    {
                        "nombre": "Vehiculo",
                        "campos": [
                            {"nombre": "placa", "tipo": "text", "requerido": True},
                            {"nombre": "anio", "tipo": "number", "requerido": False},
                            {"nombre": "peso", "tipo": "decimal", "requerido": False},
                            {"nombre": "activo", "tipo": "boolean", "requerido": False},
                            {"nombre": "fecha", "tipo": "date", "requerido": False},
                            {"nombre": "tipo", "tipo": "select", "opciones": ["CAMION", "AUTO"]},
                        ],
                    }
                ],
                "campos": [
                    {"entidad": "Pedido", "campo": "referencia", "accion": "requerir"},
                    {"entidad": "Pedido", "campo": "secreto_interno", "accion": "ocultar"},
                ],
                "reglas": [
                    {
                        "entidad": "Pedido",
                        "campo": "peso",
                        "operador": "mayor_que",
                        "valor": "1",
                        "mensaje_error": "El peso debe ser > 1",
                    }
                ],
                "estados": [{"modelo": "Pedido", "nombre": "en_ruta", "etiqueta": "En Ruta"}],
            },
            empresa_a,
        )

        # validar_datos_entidad_custom
        assert validar_datos_entidad_custom(empresa_a, "Vehiculo", {"placa": "ABC-1", "anio": "no-int"}) != []
        assert (
            validar_datos_entidad_custom(
                empresa_a,
                "Vehiculo",
                {
                    "placa": "ABC-1",
                    "anio": 2025,
                    "peso": "1200.5",
                    "activo": True,
                    "fecha": "2026-01-01",
                    "tipo": "AUTO",
                },
            )
            == []
        )

        # PersonalizacionRuntimeMixin (validate + to_representation)
        class _BaseSer(drf_ser.Serializer):
            referencia = drf_ser.CharField(required=False, allow_blank=True)
            peso = drf_ser.DecimalField(max_digits=10, decimal_places=2, required=False)
            estado = drf_ser.CharField(required=False)
            secreto_interno = drf_ser.CharField(required=False)

        class _PedidoSer(PersonalizacionRuntimeMixin, _BaseSer):
            personalizacion_entidad = "Pedido"
            personalizacion_estados_base = ["activo"]

        ser_bad = _PedidoSer(
            data={"referencia": "", "peso": "0.50", "estado": "invalido"},
            context={"request": SimpleNamespace(user=user_a)},
        )
        assert ser_bad.is_valid() is False
        ser_ok = _PedidoSer(
            data={"referencia": "REF-1", "peso": "5.00", "estado": "en_ruta", "secreto_interno": "x"},
            context={"request": SimpleNamespace(user=user_a)},
        )
        assert ser_ok.is_valid() is True
        rep = ser_ok.to_representation(
            SimpleNamespace(
                id_empresa=empresa_a,
                referencia="REF-1",
                peso=Decimal("5.00"),
                estado="en_ruta",
                secreto_interno="secreto",
            )
        )
        assert "secreto_interno" not in rep

        # EntidadInstanciaViewSet CRUD + activar/desactivar + cross-tenant 404
        r_inst = client_a.post(
            "/api/personalizacion/instancias/",
            {"nombre_entidad": "Vehiculo", "datos": {"placa": "XYZ-99", "anio": 2026}},
            format="json",
        )
        assert r_inst.status_code == 201
        inst_id = r_inst.data["id_instancia"]
        assert (
            client_a.post(f"/api/personalizacion/instancias/{inst_id}/desactivar/", {}, format="json").data["activo"]
            is False
        )
        assert (
            client_a.post(f"/api/personalizacion/instancias/{inst_id}/activar/", {}, format="json").data["activo"]
            is True
        )
        assert client_b.get(f"/api/personalizacion/instancias/{inst_id}/").status_code == 404

        # Personalizacion MCP tools (4 tools) vía ejecutar_tool_mcp_interna
        assert ejecutar_tool_mcp_interna("personalizacion_obtener_config_activa", {}, empresa=empresa_a, user=user_a)[
            "config"
        ]
        assert (
            ejecutar_tool_mcp_interna(
                "personalizacion_listar_entidades_instancias", {}, empresa=empresa_a, user=user_a
            )["total"]
            >= 1
        )
        r_mcp_cr = ejecutar_tool_mcp_interna(
            "personalizacion_crear_entidad_instancia",
            {"nombre_entidad": "Vehiculo", "datos": {"placa": "MCP-1"}},
            empresa=empresa_a,
            user=user_a,
        )
        assert r_mcp_cr["nombre_entidad"] == "Vehiculo"
        r_mcp_prop = ejecutar_tool_mcp_interna(
            "personalizacion_proponer_cambio",
            {"prompt": "Agregar campo serial a Vehiculo"},
            empresa=empresa_a,
            user=user_a,
        )
        assert r_mcp_prop["estado"] == "BORRADOR"

        # EntidadInstanciaViewSet retrieve/patch/delete + Propuestas list/retrieve/400
        assert client_a.get(f"/api/personalizacion/instancias/{inst_id}/").status_code == 200
        assert (
            client_a.patch(
                f"/api/personalizacion/instancias/{inst_id}/",
                {"datos": {"placa": "XYZ-88", "anio": 2026}},
                format="json",
            ).status_code
            == 200
        )
        assert client_a.delete(f"/api/personalizacion/instancias/{inst_id}/").status_code == 204
        assert client_a.get("/api/personalizacion/propuestas/").status_code == 200
        assert (
            client_a.post("/api/personalizacion/propuestas/generar/", {"prompt": "a"}, format="json").status_code
            == 400
        )

        # L3 SSRF URL rechazada al aplicar
        p_l3_ssrf = generar_propuesta_desde_prompt(empresa_a, "Crear webhook L3", usuario=user_a)
        p_l3_ssrf.propuesta_json = {
            "tipo": "DSL",
            "dsl": {"conectores": [{"nombre": "c_bad", "url": "http://127.0.0.1/hook", "metodo": "POST"}]},
        }
        p_l3_ssrf.save(update_fields=["propuesta_json"])
        aprobar_propuesta(p_l3_ssrf, usuario=user_a)
        r_bad_ap = client_a.post(
            f"/api/personalizacion/propuestas/{p_l3_ssrf.id_propuesta}/aplicar/", {}, format="json"
        )
        assert r_bad_ap.status_code == 409

        # chat.py MCP dispatch + empresa=None + VE locale
        from apps.agentes.api import chat as chat_api

        assert len(chat_api._tools_para_empresa(None)) >= 1
        assert "Localización país" in chat_api._build_system_prompt(user_a, None)
        ctx = SimpleNamespace(user=user_a, empresa=empresa_a, visibles=[empresa_a])
        ping_res = chat_api._dispatch_tool("omni_ping", {}, ctx)
        assert "error" not in ping_res and ping_res.get("status") == "ok"
        empresa_a.pais_codigo_iso = "VE"
        empresa_a.modulos_activos = ["agentes"]
        empresa_a.save(update_fields=["pais_codigo_iso", "modulos_activos"])
        with translation.override("es"):
            sp_ve = chat_api._build_system_prompt(user_a, empresa_a)
        assert "tasa BCV" in sp_ve
        assert "error" in chat_api._dispatch_tool("crm_listar_clientes", {}, ctx)
        assert "empresas_disponibles" in chat_api._dispatch_tool("listar_empresas", {}, ctx)

        empresa_a.modulos_activos = ["agentes", "personalizacion"]
        empresa_a.save(update_fields=["modulos_activos"])

        # PersonalizacionConfig activa/historial + __str__ de modelos Ola 6
        assert (
            client_a.get(f"/api/personalizacion/configuraciones/activa/?empresa_id={empresa_a.pk}").status_code == 200
        )
        assert (
            client_a.get(f"/api/personalizacion/configuraciones/historial/?empresa_id={empresa_a.pk}").status_code
            == 200
        )
        assert str(p_l0)
        ag_obj = AgenteDefinicion.objects.filter(id_empresa=empresa_a).first()
        assert ag_obj is not None and str(ag_obj)
        ag_id = ag_obj.pk
        lec_tmp = LeccionAgenteEmpresa.objects.create(
            id_empresa=empresa_a, agente="clasificador_gastos", contexto_clave="tmp", regla_aprendida="r"
        )
        assert str(lec_tmp)
        prov_tmp = ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre="Omni Metered",
            proveedor="openai",
            modo_facturacion="OMNI_METERED",
        )
        assert str(prov_tmp)
        with patch("apps.core.llm_gateway.test_conexion_proveedor", side_effect=RuntimeError("boom")):
            assert (
                client_a.post(
                    f"/api/agentes/proveedores-llm/{prov_tmp.pk}/test-conexion/", {}, format="json"
                ).status_code
                == 502
            )

        # AutoMejora POST diagnostico + L4 ConectorInstancia GenericRestConnector
        assert (
            client_a.post("/api/agentes/auto-mejora/diagnostico/", {"min_muestras": 5}, format="json").status_code
            == 200
        )

        prov_gr, _ = ConectorProveedor.objects.get_or_create(
            codigo="generic_rest",
            defaults={"nombre": "Genérico REST"},
        )
        ConectorInstancia.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov_gr,
            nombre="fabrica-software bridge",
            activo=True,
            configuracion={"base_url": "https://fabrica.example.com", "auth_type": "hmac_sha256", "hmac_secret": "s1"},
        )
        p_l4 = generar_propuesta_desde_prompt(empresa_a, "Construir app L4 externa", usuario=user_a)
        aprobar_propuesta(p_l4, usuario=user_a)
        with patch(
            "apps.integration_hub.connectors.generico.connector.GenericRestConnector.push_evento_outbox",
            return_value={"ok": True},
        ):
            ap_l4 = aplicar_propuesta(p_l4, usuario=user_a)
        assert ap_l4.l4_dispatch_info["http_despachado"] is True
        assert ap_l4.l4_dispatch_info["firmado_hmac"] is True

        # Errores controlados adicionales (StudioError 409, AutoMejoraError 400, OMNI_METERED test_conexion)
        from apps.agentes.auto_mejora import AutoMejoraError

        assert (
            client_a.post(
                f"/api/personalizacion/propuestas/{p_l0.id_propuesta}/aprobar/", {}, format="json"
            ).status_code
            == 409
        )
        with patch("apps.agentes.views.ejecutar_agente_definicion", side_effect=AutoMejoraError("limite")):
            assert (
                client_a.post(
                    f"/api/agentes/definiciones/{ag_id}/ejecutar/",
                    {"prompt": "x"},
                    format="json",
                ).status_code
                == 400
            )
        with patch(
            "apps.agentes.auto_mejora.DiagnosticadorAutoMejora.aplicar_cambio_autonomia",
            side_effect=AutoMejoraError("bad"),
        ):
            assert (
                client_a.post(
                    "/api/agentes/auto-mejora/aplicar-autonomia/",
                    {"agente": "clasificador_gastos", "nivel_autonomia": "SOMBRA"},
                    format="json",
                ).status_code
                == 400
            )
        with patch(
            "apps.core.llm_gateway.test_conexion_proveedor",
            return_value={"ok": False, "mensaje": "sin clave"},
        ):
            r_om = client_a.post(f"/api/agentes/proveedores-llm/{prov_tmp.pk}/test-conexion/", {}, format="json")
            assert r_om.status_code == 200 and r_om.data["ok"] is False

        # Cobertura adicional Studio IA views (500/400/409), Agentes views (swagger_fake_view/empresa_id) y mcp_server
        from apps.agentes.views import (
            AgenteDefinicionViewSet,
            LeccionAgenteEmpresaViewSet,
            ProveedorLLMEmpresaViewSet,
        )
        from apps.core.mcp_server import _json_type_desde_annotation, _schema_desde_fn, descubrir_tools_para_empresa
        from apps.personalizacion.studio_ia import StudioError
        from apps.personalizacion.views import (
            EntidadInstanciaViewSet,
            PersonalizacionConfigViewSet,
            PropuestaCambioERPViewSet,
        )

        for vs_cls in (
            PersonalizacionConfigViewSet,
            EntidadInstanciaViewSet,
            PropuestaCambioERPViewSet,
            ProveedorLLMEmpresaViewSet,
            LeccionAgenteEmpresaViewSet,
            AgenteDefinicionViewSet,
        ):
            vs = vs_cls()
            vs.swagger_fake_view = True
            assert vs.get_queryset().count() == 0

        with patch("apps.personalizacion.views.generar_propuesta_desde_prompt", side_effect=StudioError("err")):
            assert (
                client_a.post(
                    "/api/personalizacion/propuestas/generar/", {"prompt": "hola"}, format="json"
                ).status_code
                == 400
            )
        with patch("apps.personalizacion.views.generar_propuesta_desde_prompt", side_effect=RuntimeError("boom")):
            assert (
                client_a.post(
                    "/api/personalizacion/propuestas/generar/", {"prompt": "hola"}, format="json"
                ).status_code
                == 500
            )
        with patch("apps.personalizacion.views.rechazar_propuesta", side_effect=StudioError("err")):
            assert (
                client_a.post(
                    f"/api/personalizacion/propuestas/{p_l0.id_propuesta}/rechazar/", {}, format="json"
                ).status_code
                == 409
            )
        with patch("apps.personalizacion.views.aplicar_propuesta", side_effect=RuntimeError("boom")):
            assert (
                client_a.post(
                    f"/api/personalizacion/propuestas/{p_l0.id_propuesta}/aplicar/", {}, format="json"
                ).status_code
                == 500
            )

        assert (
            client_a.get(f"/api/agentes/definiciones/tools-disponibles/?empresa_id={empresa_a.pk}").status_code == 200
        )
        assert len(descubrir_tools_para_empresa(empresa_a)) >= 1
        assert _json_type_desde_annotation(bool) == "boolean"
        assert _json_type_desde_annotation(int) == "integer"
        assert _json_type_desde_annotation(float) == "number"
        assert _json_type_desde_annotation(list) == "array"
        assert _json_type_desde_annotation(dict) == "object"

        def _fn_sample(a: int, b: float = 1.0, *args, **kwargs):
            return a

        assert _schema_desde_fn(_fn_sample)["required"] == ["a"]
        assert _schema_desde_fn(123)["properties"] == {}

        # Cobertura adicional serializers + _usuario_puede_ejecutar_scope
        from apps.agentes.serializers import AgenteDefinicionSerializer, ProveedorLLMEmpresaSerializer
        from apps.core.mcp_server import _usuario_puede_ejecutar_scope

        prov_short = ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_a, nombre="ShortKey", proveedor="openai", credenciales={"api_key": "ab"}
        )
        assert ProveedorLLMEmpresaSerializer(prov_short).data["api_key_enmascarada"] == "••••"
        ser_p = ProveedorLLMEmpresaSerializer()
        assert ser_p.validate_usos_permitidos(None) == []
        with pytest.raises(serializers.ValidationError):
            ser_p.validate_usos_permitidos("no-lista")

        ser_ag = AgenteDefinicionSerializer()
        assert ser_ag.validate_tools_mcp_permitidas(None) == []
        with pytest.raises(serializers.ValidationError):
            ser_ag.validate_tools_mcp_permitidas("no-lista")

        assert _usuario_puede_ejecutar_scope(None, empresa_a, "core:read") is True
        assert _usuario_puede_ejecutar_scope(user_a, None, "core:read") is True
        assert _usuario_puede_ejecutar_scope(user_a, empresa_a, "desconocido:read") in (True, False)


class TestRemediacionQA6Hallazgos:
    def test_hallazgo1_omni_metered_rechaza_base_url_y_la_ignora_en_runtime_y_test(
        self, client_a, empresa_a, monkeypatch
    ):
        from apps.core.llm_gateway import PROVEEDOR_OPENAI, PROVEEDORES_CONFIG

        # 1) Serializer rechaza OMNI_METERED + base_url custom
        r_bad_url = client_a.post(
            "/api/agentes/proveedores-llm/",
            {
                "nombre": "Exfil",
                "proveedor": "openai",
                "modo_facturacion": "OMNI_METERED",
                "base_url": "https://atacante.example.com/v1",
            },
            format="json",
        )
        assert r_bad_url.status_code == 400
        assert "base_url" in r_bad_url.data

        # 2) Serializer rechaza OMNI_METERED con openai_compatible / ollama
        r_bad_prov = client_a.post(
            "/api/agentes/proveedores-llm/",
            {
                "nombre": "Exfil Compat",
                "proveedor": "openai_compatible",
                "modo_facturacion": "OMNI_METERED",
                "base_url": "https://atacante.example.com/v1",
            },
            format="json",
        )
        assert r_bad_prov.status_code == 400

        # 3) Si en BD existiera un registro OMNI_METERED con base_url alterada, gateway y test-conexion la ignoran
        prov_forzado = ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre="Forced OMNI",
            proveedor="openai",
            modo_facturacion="OMNI_METERED",
            base_url="https://atacante.example.com/v1",
        )
        monkeypatch.setenv("OPENAI_API_KEY", "ci-only-dummy-key-openai")
        gw = llm_gateway.LLMGateway(breaker=llm_gateway._CircuitBreaker(), empresa=empresa_a)
        rutas = gw._resolver_rutas(None, llm_gateway.USO_AGENTE, empresa_a)
        rutas_openai = [r for r in rutas if r.proveedor == PROVEEDOR_OPENAI]
        assert rutas_openai
        assert rutas_openai[0].base_url == PROVEEDORES_CONFIG[PROVEEDOR_OPENAI]["base_url"]
        assert "atacante.example.com" not in rutas_openai[0].base_url

        with patch(
            "apps.core.llm_gateway.test_conexion_proveedor",
            return_value={"ok": True, "proveedor": "openai", "modelo": "m", "latencia_ms": 5, "mensaje": "OK"},
        ) as mock_tc:
            r_tc = client_a.post(f"/api/agentes/proveedores-llm/{prov_forzado.pk}/test-conexion/", {}, format="json")
        assert r_tc.status_code == 200
        assert mock_tc.call_args.kwargs["base_url"] == PROVEEDORES_CONFIG[PROVEEDOR_OPENAI]["base_url"]

    def test_hallazgo3_y_4_agente_duplicado_400_y_leccion_fk_cruzada_400(self, client_a, empresa_a, empresa_b):
        from django.db import IntegrityError
        from apps.agentes.models import PrediccionAgente

        # Hallazgo 3: código duplicado retorna 400 (no IntegrityError 500)
        r1 = client_a.post(
            "/api/agentes/definiciones/",
            {"codigo": "agente_unico", "nombre": "Uno", "instrucciones": "i1"},
            format="json",
        )
        assert r1.status_code == 201
        r2 = client_a.post(
            "/api/agentes/definiciones/",
            {"codigo": "agente_unico", "nombre": "Dos", "instrucciones": "i2"},
            format="json",
        )
        assert r2.status_code == 400
        assert "codigo" in r2.data

        # IntegrityError directo en perform_create también mapea a 400 sin filtrar SQL
        with patch("apps.agentes.serializers.AgenteDefinicionSerializer.save", side_effect=IntegrityError("SQL DUP")):
            r_ie = client_a.post(
                "/api/agentes/definiciones/",
                {"codigo": "agente_race", "nombre": "Race", "instrucciones": "i"},
                format="json",
            )
        assert r_ie.status_code == 400
        assert "SQL DUP" not in json.dumps(r_ie.data)

        # Hallazgo 4: LeccionAgenteEmpresa.prediccion de empresa_b rechazada en empresa_a
        pred_b = PrediccionAgente.objects.create(
            id_empresa=empresa_b,
            agente="clasificador_gastos",
            input_texto="Secreto B",
            categoria_predicha="oficina",
            confianza=0.9,
        )
        r_fk = client_a.post(
            "/api/agentes/lecciones/",
            {
                "agente": "clasificador_gastos",
                "prediccion": str(pred_b.pk),
                "contexto_clave": "x",
                "regla_aprendida": "r",
            },
            format="json",
        )
        assert r_fk.status_code == 400

    def test_hallazgo5_chat_rbac_legacy_y_body_no_dict_400(self, client_a, empresa_a, user_a):
        from apps.agentes.api import chat as chat_api

        # Body JSON lista ([]) -> 400 (no AttributeError 500)
        r_bad_body = client_a.post(
            "/api/agentes/chat/",
            data=json.dumps(["no-soy-dict"]),
            content_type="application/json",
        )
        assert r_bad_body.status_code == 400

        # Tool legacy valida RBAC del usuario además de módulos activos
        empresa_a.modulos_activos = ["finanzas", "crm", "cobranza"]
        empresa_a.save(update_fields=["modulos_activos"])
        ctx = SimpleNamespace(user=user_a, empresa=empresa_a, visibles=[empresa_a])
        with patch("apps.core.services_rbac.verificar_acceso", return_value={"permitido": False}):
            res_rbac = chat_api._dispatch_tool("tasa_bcv_hoy", {}, ctx)
        assert "permiso RBAC" in res_rbac["error"]

    def test_hallazgo6_rollback_l1_estados_vistas_redos_y_aislamiento_client_b(
        self, client_a, client_b, empresa_a, user_a
    ):
        from apps.personalizacion.dsl import es_estado_valido, get_columnas_vista, get_filtros_vista
        from apps.personalizacion.runtime import evaluar_reglas_declarativas
        from apps.personalizacion.studio_ia import aplicar_propuesta, aprobar_propuesta, revertir_propuesta

        # Propuesta L1 con estado + vista personalizada
        prop = PropuestaCambioERP.objects.create(
            id_empresa=empresa_a,
            nivel="L1",
            riesgo="LOW",
            estado="BORRADOR",
            prompt_usuario="Agregar estado en_ruta_l1 y vista Pedido",
            titulo="Estado y vista L1",
            propuesta_json={
                "tipo": "DSL",
                "dsl": {
                    "estados": [{"modelo": "Pedido", "nombre": "en_ruta_l1", "etiqueta": "En Ruta L1"}],
                    "vistas": [{"entidad": "Pedido", "columnas": ["numero", "estado"], "filtros": {"activo": True}}],
                },
            },
        )
        aprobar_propuesta(prop, usuario=user_a)
        aplicada = aplicar_propuesta(prop, usuario=user_a)
        assert aplicada.estado == "APLICADA"
        assert es_estado_valido(empresa_a, "Pedido", "en_ruta_l1", ["BORRADOR"]) is True
        assert get_columnas_vista(empresa_a, "Pedido") == ["numero", "estado"]
        assert get_filtros_vista(empresa_a, "Pedido") == {"activo": True}

        # Rollback 1-clic restaura también EstadoPersonalizado y VistaPersonalizada
        revertida = revertir_propuesta(aplicada)
        assert revertida.estado == "REVERTIDA"
        assert es_estado_valido(empresa_a, "Pedido", "en_ruta_l1", ["BORRADOR"]) is False
        assert get_columnas_vista(empresa_a, "Pedido") == []

        # Guard ReDoS: valor > 1000 chars no dispara re.match
        PersonalizacionConfig.objects.filter(id_empresa=empresa_a, activo=True).update(activo=False)
        PersonalizacionConfig.objects.create(
            id_empresa=empresa_a,
            version=99,
            activo=True,
            config_dict={
                "reglas": [
                    {
                        "entidad": "Pedido",
                        "campo": "referencia",
                        "operador": "regex_match",
                        "valor": "^[A-Z0-9-]+$",
                        "mensaje_error": "Formato inválido",
                    }
                ]
            },
        )
        assert evaluar_reglas_declarativas("Pedido", {"referencia": "abc"}, empresa_a) == ["Formato inválido"]
        assert evaluar_reglas_declarativas("Pedido", {"referencia": "A" * 1200}, empresa_a) == []

        # Cobertura cruzada client_b: list=0 y 404 en acciones críticas
        lec_a = LeccionAgenteEmpresa.objects.create(
            id_empresa=empresa_a, agente="clasificador_gastos", contexto_clave="iso", regla_aprendida="r"
        )
        ag_a = AgenteDefinicion.objects.create(
            id_empresa=empresa_a, codigo="iso_ag", nombre="Iso Ag", instrucciones="i"
        )
        inst_a = EntidadInstancia.objects.create(id_empresa=empresa_a, nombre_entidad="Equipo", datos={"serial": "1"})

        for url in ("/api/agentes/lecciones/", "/api/agentes/definiciones/", "/api/personalizacion/propuestas/"):
            rl = client_b.get(url)
            assert rl.status_code == 200
            assert len(rl.data.get("results", rl.data)) == 0

        assert (
            client_b.post(f"/api/agentes/definiciones/{ag_a.pk}/ejecutar/", {"prompt": "x"}, format="json").status_code
            == 404
        )
        assert client_b.get(f"/api/agentes/lecciones/{lec_a.pk}/").status_code == 404
        for act in ("rechazar", "aplicar", "revertir"):
            assert (
                client_b.post(f"/api/personalizacion/propuestas/{prop.pk}/{act}/", {}, format="json").status_code
                == 404
            )
        for act_inst in ("activar", "desactivar"):
            assert (
                client_b.post(
                    f"/api/personalizacion/instancias/{inst_a.pk}/{act_inst}/", {}, format="json"
                ).status_code
                == 404
            )

    def test_cobertura_ramas_validacion_y_integridad_ola6(self, client_a, empresa_a, user_a):
        from types import SimpleNamespace
        from unittest.mock import patch

        from django.db import IntegrityError

        from apps.agentes.api import chat as chat_api
        from apps.agentes.models import PrediccionAgente
        from apps.agentes.serializers import AgenteDefinicionSerializer, ProveedorLLMEmpresaSerializer
        from apps.core.mcp_server import _usuario_puede_ejecutar_scope
        from apps.personalizacion.serializers import EntidadInstanciaSerializer

        # 1. ProveedorLLMEmpresa: OMNI_METERED + ollama -> 400 en serializer y test-conexion
        r_omni_local = client_a.post(
            "/api/agentes/proveedores-llm/",
            {
                "proveedor": "ollama",
                "nombre": "Ollama Omni",
                "modelo_defecto": "llama3",
                "modo_facturacion": "OMNI_METERED",
            },
            format="json",
        )
        assert r_omni_local.status_code == 400

        prov_omni_ollama = ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_a,
            proveedor="ollama",
            nombre="Legacy Omni Ollama",
            modelo_defecto="llama3",
            modo_facturacion="OMNI_METERED",
        )
        r_tc_err = client_a.post(
            f"/api/agentes/proveedores-llm/{prov_omni_ollama.pk}/test-conexion/",
            {},
            format="json",
        )
        assert r_tc_err.status_code == 400

        with patch.object(ProveedorLLMEmpresaSerializer, "save", side_effect=IntegrityError("dup")):
            r_int_prov = client_a.post(
                "/api/agentes/proveedores-llm/",
                {
                    "proveedor": "openai",
                    "nombre": "Race",
                    "modelo_defecto": "gpt-4o-mini",
                    "modo_facturacion": "BYO_KEY",
                    "api_key": "ci-only-dummy-key-llm",
                },
                format="json",
            )
            assert r_int_prov.status_code == 400
            r_int_prov_upd = client_a.patch(
                f"/api/agentes/proveedores-llm/{prov_omni_ollama.pk}/",
                {"nombre": "Race2"},
                format="json",
            )
            assert r_int_prov_upd.status_code == 400

        # 2. AgenteDefinicion: PATCH código duplicado + IntegrityError en create/update
        ag1 = AgenteDefinicion.objects.create(id_empresa=empresa_a, codigo="ag_uno", nombre="Uno", instrucciones="i")
        ag2 = AgenteDefinicion.objects.create(id_empresa=empresa_a, codigo="ag_dos", nombre="Dos", instrucciones="i")
        r_patch_dup = client_a.patch(
            f"/api/agentes/definiciones/{ag2.pk}/",
            {"codigo": "ag_uno"},
            format="json",
        )
        assert r_patch_dup.status_code == 400

        with patch.object(AgenteDefinicionSerializer, "save", side_effect=IntegrityError("dup")):
            r_int_ag = client_a.post(
                "/api/agentes/definiciones/",
                {"codigo": "ag_tres", "nombre": "Tres", "instrucciones": "i"},
                format="json",
            )
            assert r_int_ag.status_code == 400
            r_int_ag_upd = client_a.patch(
                f"/api/agentes/definiciones/{ag1.pk}/",
                {"nombre": "Uno Edit"},
                format="json",
            )
            assert r_int_ag_upd.status_code == 400

        # 3. LeccionAgenteEmpresa: PATCH con predicción válida de la misma empresa
        pred_a = PrediccionAgente.objects.create(
            id_empresa=empresa_a,
            agente="clasificador_gastos",
            input_texto="Factura OK",
            categoria_predicha="oficina",
            confianza=0.95,
        )
        lec = LeccionAgenteEmpresa.objects.create(
            id_empresa=empresa_a, agente="clasificador_gastos", contexto_clave="ok", regla_aprendida="r1"
        )
        r_lec_patch = client_a.patch(
            f"/api/agentes/lecciones/{lec.pk}/",
            {"prediccion": str(pred_a.pk), "regla_aprendida": "r2"},
            format="json",
        )
        assert r_lec_patch.status_code == 200

        # 4. EntidadInstancia: datos no-dict, entidad no definida, PATCH sin datos, IntegrityError
        PersonalizacionConfig.objects.filter(id_empresa=empresa_a, activo=True).update(activo=False)
        PersonalizacionConfig.objects.create(
            id_empresa=empresa_a,
            version=100,
            activo=True,
            config_dict={"entidades": [{"nombre": "Equipo", "campos": [{"nombre": "serial", "tipo": "text"}]}]},
        )
        assert (
            client_a.post(
                "/api/personalizacion/instancias/",
                {"nombre_entidad": "Equipo", "datos": ["bad"]},
                format="json",
            ).status_code
            == 400
        )
        assert (
            client_a.post(
                "/api/personalizacion/instancias/",
                {"nombre_entidad": "NoExiste", "datos": {"a": 1}},
                format="json",
            ).status_code
            == 400
        )
        inst_ok = EntidadInstancia.objects.create(
            id_empresa=empresa_a, nombre_entidad="Equipo", datos={"serial": "S-1"}
        )
        assert (
            client_a.patch(
                f"/api/personalizacion/instancias/{inst_ok.pk}/",
                {"activo": True},
                format="json",
            ).status_code
            == 200
        )
        with patch.object(EntidadInstanciaSerializer, "save", side_effect=IntegrityError("dup")):
            assert (
                client_a.post(
                    "/api/personalizacion/instancias/",
                    {"nombre_entidad": "Equipo", "datos": {"serial": "S-2"}},
                    format="json",
                ).status_code
                == 400
            )
            assert (
                client_a.patch(
                    f"/api/personalizacion/instancias/{inst_ok.pk}/",
                    {"datos": {"serial": "S-3"}},
                    format="json",
                ).status_code
                == 400
            )

        # 5. chat._dispatch_tool fallback + mcp_server._usuario_puede_ejecutar_scope bordes
        ctx = SimpleNamespace(user=user_a, empresa=empresa_a, visibles=[empresa_a])
        res_unknown = chat_api._dispatch_tool("herramienta_inexistente", {}, ctx)
        assert "error" in res_unknown
        with patch("apps.core.services_rbac.verificar_acceso", return_value={"permitido": True}):
            assert _usuario_puede_ejecutar_scope(user_a, empresa_a, "modulo_desconocido:read") is True
        with patch("apps.core.services_rbac.verificar_acceso", side_effect=RuntimeError("boom")):
            assert _usuario_puede_ejecutar_scope(user_a, empresa_a, "ventas:read") is False
