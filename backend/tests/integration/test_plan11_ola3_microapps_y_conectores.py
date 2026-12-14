"""Plan 11 — Ola 3: Micro-Apps Modulares, Desacople Contable ADR-016, REST/Outbox/Webhooks y Cutover."""

from __future__ import annotations

import hashlib
import hmac
import json
import socket
import time
import uuid
from datetime import timedelta
from decimal import Decimal

import httpx
import pytest
from django.db import connection
from django.utils import timezone

from apps.almacenes.models import Almacen
from apps.contabilidad.models import AsientoContable, PlanCuentas
from apps.contabilidad.services import AsientoError, contabilidad_habilitada, generar_asiento_o_fallar
from apps.core import rls
from apps.core.mcp_server import descubrir_tools_para_empresa, mcp_tenant_context
from apps.core.models import CapabilityToken, Empresa
from apps.core.services_onboarding import inicializar_empresa_operativa
from apps.crm.models import Cliente
from apps.despacho.models import Despacho
from apps.integration_hub.connectors.base import ConnectorConnectionError
from apps.integration_hub.connectors.generico.connector import GenericRestConnector
from apps.integration_hub.models import (
    ConectorInstancia,
    ConectorProveedor,
    EntidadSincronizada,
    EventoOutbox,
    WebhookEntranteEvento,
)
from apps.integration_hub.outbox import despachar_lote_outbox, encolar_evento_outbox
from apps.saas.models import Plan, Suscripcion
from apps.ventas.models import NotaVenta

pytestmark = pytest.mark.django_db


def _mock_dns_publico(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda host, port, *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))],
    )


def _crear_proveedor_rest():
    prov, _ = ConectorProveedor.objects.get_or_create(
        codigo="generic_rest",
        defaults={
            "nombre": "REST Universal / Webhooks",
            "capacidades": ["contactos", "productos", "pedidos_venta", "pagos", "inventario"],
            "clase_conector": "apps.integration_hub.connectors.generico.connector.GenericRestConnector",
            "estado": "activo",
            "activo": True,
        },
    )
    if not prov.clase_conector:
        prov.clase_conector = "apps.integration_hub.connectors.generico.connector.GenericRestConnector"
        prov.save(update_fields=["clase_conector"])
    return prov


def _firmar_webhook(secret: str, ts: int, raw_body: bytes) -> str:
    msg = f"{ts}.".encode() + raw_body
    return "sha256=" + hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()


class TestHasActiveModulePermissionYPlan:
    def test_module_gating_permite_core_y_modulo_activo_bloquea_inactivo(self, client_a, empresa_a):
        empresa_a.modulos_activos = ["ventas"]
        empresa_a.save(update_fields=["modulos_activos"])

        assert client_a.get("/api/ventas/pedidos/").status_code == 200
        assert client_a.get("/api/integration-hub/instancias/").status_code == 200
        assert client_a.get("/api/integration-hub/status/").status_code == 200

        # A2-P1-1: Lectura GET del catálogo maestro referencial de productos se permite para 'ventas',
        # pero escrituras POST y rutas operativas propias de inventario siguen bloqueadas con 403 MODULO_NO_ACTIVO.
        assert client_a.get("/api/inventario/productos/").status_code == 200
        resp_inv_write = client_a.post("/api/inventario/productos/", {"nombre_producto": "X"}, format="json")
        assert resp_inv_write.status_code == 403
        assert resp_inv_write.data["detail"].code == "MODULO_NO_ACTIVO"
        resp_inv_propia = client_a.get("/api/inventario/movimientos-inventario/")
        assert resp_inv_propia.status_code == 403
        assert resp_inv_propia.data["detail"].code == "MODULO_NO_ACTIVO"

        resp_contab = client_a.get("/api/contabilidad/plan-cuentas/")
        assert resp_contab.status_code == 403

        resp_desp = client_a.get("/api/despacho/despachos/")
        assert resp_desp.status_code == 403

    def test_cxc_lubrikca_opt_in_y_normalizacion_slug(self, client_a, empresa_a):
        # Con modulos_activos=[], los módulos estándar están activos pero cxc-lubrikca NO (ADR-019)
        empresa_a.modulos_activos = []
        empresa_a.save(update_fields=["modulos_activos"])
        assert client_a.get("/api/cxc-lubrikca/pedidos/").status_code == 403

        # Al activar con guión bajo (cxc_lubrikca), se normaliza y permite el acceso
        empresa_a.modulos_activos = ["cxc_lubrikca"]
        empresa_a.save(update_fields=["modulos_activos"])
        assert client_a.get("/api/cxc-lubrikca/pedidos/").status_code == 200

    def test_plan_modulos_permitidos_bloquea_activacion_en_empresa_y_signup(
        self, client_a, api_client, empresa_a, user_a
    ):
        user_a.is_superuser = True
        user_a.save(update_fields=["is_superuser"])
        plan_solo_ventas = Plan.objects.create(
            nombre="Plan Solo Ventas Ola3",
            nivel="STARTER",
            modulos_permitidos=["ventas", "inventario"],
            activo=True,
        )
        hoy = timezone.localdate()
        Suscripcion.objects.create(
            id_empresa=empresa_a,
            id_plan=plan_solo_ventas,
            estado="ACTIVA",
            fecha_inicio=hoy,
            fecha_fin=hoy + timedelta(days=30),
        )

        # Intentar activar 'contabilidad' vía PATCH empresa falla por Plan
        resp_bad = client_a.patch(
            f"/api/core/empresas/{empresa_a.pk}/",
            {"modulos_activos": ["ventas", "contabilidad"]},
            format="json",
        )
        assert resp_bad.status_code == 400

        # Activar módulo permitido por el plan funciona
        resp_ok = client_a.patch(
            f"/api/core/empresas/{empresa_a.pk}/",
            {"modulos_activos": ["ventas", "inventario"]},
            format="json",
        )
        assert resp_ok.status_code == 200

        # En SignupView: bloquear módulo fuera del plan
        resp_signup_bad = api_client.post(
            "/api/saas/signup/",
            {
                "username": "ola3_blocked_user",
                "email": "ola3_blocked@test.local",
                "password": "StrongPassword!123",
                "empresa_nombre_legal": "Empresa Plan Limitado",
                "plan_nivel": "STARTER",
                "modulos_activos": ["ventas", "contabilidad"],
            },
            format="json",
        )
        assert resp_signup_bad.status_code == 400

        # En SignupView: perfil standalone no crea Plan de Cuentas
        resp_signup_ok = api_client.post(
            "/api/saas/signup/",
            {
                "username": "ola3_standalone_user",
                "email": "ola3_standalone@test.local",
                "password": "StrongPassword!123",
                "empresa_nombre_legal": "Empresa Standalone POS",
                "plan_nivel": "STARTER",
                "modulos_activos": ["ventas"],
            },
            format="json",
        )
        assert resp_signup_ok.status_code == 201
        emp_nueva = Empresa.objects.get(pk=resp_signup_ok.data["empresa_id"])
        assert emp_nueva.contabilidad_activa is False
        assert PlanCuentas.objects.filter(id_empresa=emp_nueva).count() == 0


class TestMCPYAgentesFiltradoPorModulo:
    def test_mcp_discovery_y_ejecucion_filtrados_por_modulos_activos(self, empresa_a, user_a):
        empresa_a.modulos_activos = ["ventas"]
        empresa_a.save(update_fields=["modulos_activos"])

        tools = {t["name"] for t in descubrir_tools_para_empresa(empresa_a)}
        assert "omni_ping" in tools
        assert "omni_get_pedidos" in tools
        assert "omni_get_stock_producto" not in tools
        assert "omni_get_cxc_aging" not in tools

        cap = CapabilityToken.objects.create(
            empresa=empresa_a,
            nombre="tok-ola3-mcp",
            creado_por=user_a,
            scopes=["ventas:read", "inventario:read"],
            expires_at=timezone.now() + timedelta(hours=1),
        )
        with pytest.raises(PermissionError):
            with mcp_tenant_context(cap.token, "inventario:read", modulo="inventario"):
                pass

        with mcp_tenant_context(cap.token, "ventas:read", modulo="ventas") as ctx:
            assert ctx["empresa"].pk == empresa_a.pk

    def test_agentes_chat_filtra_tools_y_bloquea_dispatch_no_activo(self, empresa_a, user_a):
        from apps.agentes.api.chat import _ChatCtx, _dispatch_tool, _tools_para_empresa

        empresa_a.modulos_activos = ["crm"]
        empresa_a.save(update_fields=["modulos_activos"])

        schemas = _tools_para_empresa(empresa_a)
        nombres = {t["name"] for t in schemas}
        assert "buscar_cliente" in nombres
        assert "listar_empresas" in nombres
        assert "aging_cartera" not in nombres

        res = _dispatch_tool("aging_cartera", {}, _ChatCtx(user_a, empresa_a, [empresa_a]))
        assert "no está activado" in res["error"]


class TestADR016DesacopleContableYDespachoStandalone:
    def test_cortocircuito_contable_emite_outbox_y_mantiene_fail_closed_si_activa(self, empresa_a, user_a):
        empresa_a.contabilidad_activa = False
        empresa_a.modulos_activos = ["ventas"]
        empresa_a.save(update_fields=["contabilidad_activa", "modulos_activos"])
        assert contabilidad_habilitada(empresa_a) is False

        cliente = Cliente.objects.create(
            id_empresa=empresa_a,
            razon_social="Cliente Ola3 C.A.",
            rif="J-11122233-4",
        )
        nota = NotaVenta.objects.create(
            id_empresa=empresa_a,
            id_cliente=cliente,
            numero_nota="NV-OLA3-001",
            fecha_nota=timezone.now(),
            estado="CONFIRMADA",
        )
        asiento, advertencia = generar_asiento_o_fallar(
            "VENTA",
            nota,
            empresa_a,
            monto=Decimal("150.00"),
            usuario=user_a,
        )
        assert asiento is None
        assert "outbox" in (advertencia or "").lower()
        assert AsientoContable.objects.filter(id_empresa=empresa_a).count() == 0

        evento = EventoOutbox.objects.get(id_empresa=empresa_a, entidad_id=nota.pk)
        assert evento.tipo_evento == "contabilidad.asiento_externo"
        assert evento.payload["evento"] == "CONTABILIDAD_ASIENTO_EXTERNO"
        assert evento.payload["tipo_asiento"] == "VENTA"
        assert evento.payload["monto"] == "150.00"

        # Si contabilidad SÍ está habilitada pero falta MapeoContable, sigue fail-closed (AsientoError)
        empresa_a.contabilidad_activa = True
        empresa_a.modulos_activos = ["ventas", "contabilidad"]
        empresa_a.save(update_fields=["contabilidad_activa", "modulos_activos"])
        assert contabilidad_habilitada(empresa_a) is True
        with pytest.raises(AsientoError):
            generar_asiento_o_fallar("VENTA", nota, empresa_a, monto=Decimal("150.00"), usuario=user_a)

    def test_onboarding_standalone_omite_plan_cuentas(self, empresa_a):
        res = inicializar_empresa_operativa(
            empresa_a,
            crear_plan_cuentas=False,
            activar_contabilidad=False,
            modulos_activos=["ventas", "inventario"],
        )
        assert res["contabilidad_activa"] is False
        assert PlanCuentas.objects.filter(id_empresa=empresa_a).count() == 0

    def test_despacho_standalone_y_aislamiento_client_b(self, client_a, client_b, empresa_a):
        empresa_a.modulos_activos = ["despacho", "inventario"]
        empresa_a.save(update_fields=["modulos_activos"])
        almacen = Almacen.objects.create(
            id_empresa=empresa_a,
            nombre_almacen="Almacén Central Ola3",
            codigo_almacen="ALM-OLA3",
        )

        resp = client_a.post(
            "/api/despacho/despachos/standalone/",
            {
                "almacen_id": str(almacen.pk),
                "direccion_entrega": "Av. Principal Las Mercedes, Caracas",
                "referencia_externa": "SAP-SO-9001",
                "origen_externo": {"erp": "SAP_B1", "doc_entry": 9001},
                "items_externos": [
                    {"codigo": "LUB-20W50", "descripcion": "Aceite 20W50 Caja", "cantidad": "5.0000", "unidad": "CAJ"}
                ],
            },
            format="json",
        )
        assert resp.status_code == 201
        despacho_id = resp.data["id_despacho"]
        desp = Despacho.objects.get(pk=despacho_id)
        assert desp.id_nota_venta is None
        assert desp.referencia_externa == "SAP-SO-9001"
        assert desp.documento_json["modo_standalone"] is True

        # Transición completa PENDIENTE -> EN_RUTA -> ENTREGADO (ePOD)
        r_ruta = client_a.post(f"/api/despacho/despachos/{despacho_id}/iniciar-ruta/", {}, format="json")
        assert r_ruta.status_code == 200
        r_ent = client_a.post(
            f"/api/despacho/despachos/{despacho_id}/entregar/",
            {"receptor": "Carlos Pérez", "documento_receptor": "V-12345678"},
            format="json",
        )
        assert r_ent.status_code == 200
        assert r_ent.data["estado_despacho"] == "ENTREGADO"

        # Aislamiento client_b: list=0, detail=404
        assert client_b.get("/api/despacho/despachos/").data["results"] == []
        assert client_b.get(f"/api/despacho/despachos/{despacho_id}/").status_code == 404


class TestGenericRestConnectorYOutboxUniversal:
    def test_crud_generic_rest_ssrf_y_secretos_protegidos(self, client_a, empresa_a, user_a, monkeypatch):
        from apps.core.models import Roles, UsuarioRoles

        rol, _ = Roles.objects.get_or_create(
            id_empresa=empresa_a, nombre_rol="Administrador", defaults={"activo": True}
        )
        UsuarioRoles.objects.get_or_create(id_usuario=user_a, id_rol=rol)
        _mock_dns_publico(monkeypatch)
        prov = _crear_proveedor_rest()

        # Bloqueo SSRF en creación
        for bad_url in (
            "http://127.0.0.1:8000",
            "http://169.254.169.254/latest/meta-data/",
            "file:///etc/passwd",
            "http://localhost/internal",
        ):
            r_ssrf = client_a.post(
                "/api/integration-hub/instancias/",
                {
                    "id_proveedor": str(prov.pk),
                    "nombre": f"SSRF {bad_url}",
                    "configuracion": {"base_url": bad_url, "auth_type": "hmac_sha256", "hmac_secret": "s"},
                },
                format="json",
            )
            assert r_ssrf.status_code == 400

        # Creación válida con HMAC + API Key
        r_ok = client_a.post(
            "/api/integration-hub/instancias/",
            {
                "id_proveedor": str(prov.pk),
                "nombre": "ERP REST Externo",
                "configuracion": {
                    "base_url": "https://api.erp.test",
                    "auth_type": "hmac_sha256",
                    "api_key": "tok-super-secreto",
                    "hmac_secret": "hmac-super-secreto",
                    "webhook_secret": "wh-super-secreto",
                    "webhook_habilitado": True,
                    "outbox_habilitado": True,
                    "outbox_eventos": ["contabilidad.asiento_externo"],
                    "outbox_endpoint": "/webhooks/asientos",
                },
                "entidades_activas": ["pedidos_venta", "pagos"],
            },
            format="json",
        )
        assert r_ok.status_code == 201
        pub = r_ok.data["configuracion_publica"]
        assert pub["tiene_hmac_secret"] is True
        assert pub["tiene_webhook_secret"] is True
        assert pub["outbox_habilitado"] is True
        assert "hmac-super-secreto" not in json.dumps(r_ok.data, default=str)
        assert "tok-super-secreto" not in json.dumps(r_ok.data, default=str)

        # Bloqueo SSRF en PATCH
        r_patch_ssrf = client_a.patch(
            f"/api/integration-hub/instancias/{r_ok.data['id_conector']}/",
            {"configuracion": {"base_url": "http://10.0.0.5"}},
            format="json",
        )
        assert r_patch_ssrf.status_code == 400

    def test_generic_rest_hmac_pull_push_y_outbox_backoff_dlq(self, client_a, empresa_a, monkeypatch):
        _mock_dns_publico(monkeypatch)
        prov = _crear_proveedor_rest()
        instancia = ConectorInstancia.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            nombre="REST Outbox Inst",
            estado="activo",
            configuracion={
                "base_url": "https://api.erp.test",
                "auth_type": "hmac_sha256",
                "api_key": "api-123",
                "hmac_secret": "hmac-secret-xyz",
                "outbox_habilitado": True,
                "outbox_eventos": ["contabilidad.asiento_externo"],
                "outbox_endpoint": "/api/outbox-in",
                "entidades": {
                    "pedidos_venta": {"endpoint": "/orders", "raiz": "items", "mapa": {"id_externo": "oid"}},
                    "pagos": {"push_endpoint": "/payments", "push_method": "POST"},
                },
            },
        )
        conn = GenericRestConnector(instancia)
        assert conn.supports("pedidos_venta") is True

        captured = {}

        class _Resp:
            status_code = 200

            def __init__(self, data):
                self._data = data

            def raise_for_status(self):
                return None

            def json(self):
                return self._data

        def _fake_get(url, **kwargs):
            captured["get"] = {"url": url, "headers": kwargs.get("headers")}
            return _Resp({"items": [{"oid": "ORD-1", "total": "99.50"}]})

        def _fake_req(method, url, **kwargs):
            captured["req"] = {
                "method": method,
                "url": url,
                "headers": kwargs.get("headers"),
                "content": kwargs.get("content"),
            }
            return _Resp({"id_externo": "EXT-99"})

        monkeypatch.setattr(httpx, "get", _fake_get)
        monkeypatch.setattr(httpx, "request", _fake_req)

        pulled = conn.pull_pedidos_venta()
        assert pulled[0]["id_externo"] == "ORD-1"
        assert captured["get"]["headers"]["X-Omni-Signature"].startswith("sha256=")
        assert "X-Omni-Timestamp" in captured["get"]["headers"]

        pushed = conn.push_pago({"id_omni": str(uuid.uuid4()), "monto": "50.00"})
        assert pushed["id_externo"] == "EXT-99"
        assert captured["req"]["method"] == "POST"

        # Encolar EventoOutbox y despachar OK
        ev = encolar_evento_outbox(
            empresa_a,
            tipo_evento="contabilidad.asiento_externo",
            entidad_tipo="NotaVenta",
            entidad_id=uuid.uuid4(),
            clave_idempotencia="ola3-outbox-ok-1",
            payload={"evento": "CONTABILIDAD_ASIENTO_EXTERNO", "monto": "100.00"},
        )
        res_ok = despachar_lote_outbox(limite=10)
        assert res_ok["enviados"] == 1
        ev.refresh_from_db()
        assert ev.estado == EventoOutbox.Estado.ENVIADO

        # Fallo -> backoff exponencial -> DLQ -> reintento manual vía API
        ev_fail = encolar_evento_outbox(
            empresa_a,
            tipo_evento="contabilidad.asiento_externo",
            entidad_tipo="NotaVenta",
            entidad_id=uuid.uuid4(),
            clave_idempotencia="ola3-outbox-dlq-1",
            payload={"evento": "CONTABILIDAD_ASIENTO_EXTERNO"},
            max_intentos=2,
        )

        def _fail_req(method, url, **kwargs):
            raise httpx.ConnectError("secret-url-should-not-leak")

        monkeypatch.setattr(httpx, "request", _fail_req)
        r1 = despachar_lote_outbox(limite=10)
        assert r1["fallidos"] == 1
        ev_fail.refresh_from_db()
        assert ev_fail.estado == EventoOutbox.Estado.FALLIDO
        assert ev_fail.proximo_intento_en > timezone.now()

        # Forzar vencimiento de proximo_intento_en para probar transición a DLQ en intento 2
        ev_fail.proximo_intento_en = timezone.now() - timedelta(seconds=5)
        ev_fail.save(update_fields=["proximo_intento_en"])
        r2 = despachar_lote_outbox(limite=10)
        assert r2["dlq"] == 1
        ev_fail.refresh_from_db()
        assert ev_fail.estado == EventoOutbox.Estado.DLQ
        assert isinstance(ConnectorConnectionError("x"), Exception)

        resp_retry = client_a.post(f"/api/integration-hub/outbox/{ev_fail.pk}/reintentar/", {}, format="json")
        assert resp_retry.status_code == 200
        assert resp_retry.data["estado"] == EventoOutbox.Estado.PENDIENTE


class TestWebhooksEntrantesFirmadosYRls:
    def test_webhook_hmac_antireplay_idempotencia_aislamiento_y_rls(
        self, api_client, client_a, client_b, empresa_a, empresa_b, rls_test_role
    ):
        prov = _crear_proveedor_rest()
        secret = "wh-secret-ola3-superseguro"
        instancia = ConectorInstancia.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            nombre="Conector Webhooks",
            estado="activo",
            configuracion={
                "base_url": "https://api.erp.test",
                "webhook_habilitado": True,
                "webhook_secret": secret,
                "webhook_reenviar_outbox": True,
            },
        )
        url = f"/api/integration-hub/webhooks/{instancia.pk}/entrante/"
        body = json.dumps(
            {"tipo_evento": "pedido.actualizado", "entidad_tipo": "pedidos_venta", "id_externo": "EXT-55"}
        ).encode("utf-8")
        ts_now = int(time.time())
        sig = _firmar_webhook(secret, ts_now, body)

        # Firma inválida -> 401 genérico
        r_bad_sig = api_client.post(
            url,
            data=body,
            content_type="application/json",
            HTTP_X_OMNI_TIMESTAMP=str(ts_now),
            HTTP_X_OMNI_SIGNATURE="sha256=deadbeef",
            HTTP_X_OMNI_DELIVERY_ID="deliv-bad",
        )
        assert r_bad_sig.status_code == 401

        # Anti-replay (timestamp viejo > 300s) -> 401
        ts_old = ts_now - 900
        r_replay = api_client.post(
            url,
            data=body,
            content_type="application/json",
            HTTP_X_OMNI_TIMESTAMP=str(ts_old),
            HTTP_X_OMNI_SIGNATURE=_firmar_webhook(secret, ts_old, body),
            HTTP_X_OMNI_DELIVERY_ID="deliv-old",
        )
        assert r_replay.status_code == 401

        # Válido -> 202 Accepted + WebhookEntranteEvento + EventoOutbox
        r_ok = api_client.post(
            url,
            data=body,
            content_type="application/json",
            HTTP_X_OMNI_TIMESTAMP=str(ts_now),
            HTTP_X_OMNI_SIGNATURE=sig,
            HTTP_X_OMNI_DELIVERY_ID="deliv-001",
        )
        assert r_ok.status_code == 202
        webhook_id = r_ok.data["id_webhook"]
        assert r_ok.data["id_evento_outbox"] is not None
        assert WebhookEntranteEvento.objects.filter(pk=webhook_id, id_empresa=empresa_a).exists()

        # Reenvío idempotente -> 200 duplicado sin crear segundo registro
        r_dup = api_client.post(
            url,
            data=body,
            content_type="application/json",
            HTTP_X_OMNI_TIMESTAMP=str(ts_now),
            HTTP_X_OMNI_SIGNATURE=sig,
            HTTP_X_OMNI_DELIVERY_ID="deliv-001",
        )
        assert r_dup.status_code == 200
        assert r_dup.data["status"] == "duplicado"
        assert WebhookEntranteEvento.objects.filter(id_instancia=instancia, delivery_id="deliv-001").count() == 1

        # Aislamiento HTTP client_b
        assert client_a.get("/api/integration-hub/webhooks-entrantes/").data["count"] == 1
        assert client_b.get("/api/integration-hub/webhooks-entrantes/").data["count"] == 0
        assert client_b.get(f"/api/integration-hub/webhooks-entrantes/{webhook_id}/").status_code == 404

        # Verificación RLS PostgreSQL directa en tabla integration_hub_webhook_entrante
        try:
            if rls_test_role is not None:
                with connection.cursor() as cur:
                    cur.execute(f'SET ROLE "{rls_test_role}"')
            with rls.rls_tenant_context([empresa_b.pk]):
                assert WebhookEntranteEvento.objects.filter(pk=webhook_id).count() == 0
            with rls.rls_tenant_context([empresa_a.pk]):
                assert WebhookEntranteEvento.objects.filter(pk=webhook_id).count() == 1
        finally:
            if rls_test_role is not None:
                with connection.cursor() as cur:
                    cur.execute("RESET ROLE")


class TestAsistenteCutoverGradual:
    def test_cutover_checklist_validaciones_y_transicion_progresiva(self, client_a, empresa_a):
        empresa_a.contabilidad_activa = False
        empresa_a.modulos_activos = ["ventas"]
        empresa_a.save(update_fields=["contabilidad_activa", "modulos_activos"])

        prov = _crear_proveedor_rest()
        inst = ConectorInstancia.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            nombre="Conector Cutover",
            estado="activo",
            configuracion={"base_url": "https://api.erp.test"},
        )
        EntidadSincronizada.objects.create(
            id_instancia=inst,
            tipo_entidad="contactos",
            id_externo="C-1",
            id_omni=str(uuid.uuid4()),
            modelo_omni="apps.crm.models.Cliente",
        )

        # GET checklist inicial
        r_get = client_a.get("/api/integration-hub/cutover/")
        assert r_get.status_code == 200
        assert r_get.data["modo_operacion"] == "HIBRIDO_CUTOVER"
        assert r_get.data["checks"]["conectores"]["saludable"] is True
        assert r_get.data["checks"]["mapeo_basico"]["completo"] is True

        # Bloqueo si existe un DLQ en Outbox
        dlq_ev = encolar_evento_outbox(
            empresa_a,
            tipo_evento="contabilidad.asiento_externo",
            entidad_tipo="NotaVenta",
            entidad_id=uuid.uuid4(),
            clave_idempotencia="cutover-dlq-block",
            payload={},
        )
        dlq_ev.estado = EventoOutbox.Estado.DLQ
        dlq_ev.save(update_fields=["estado"])

        r_dlq = client_a.post(
            "/api/integration-hub/cutover/",
            {"modulos_activar": ["inventario"]},
            format="json",
        )
        assert r_dlq.status_code == 400

        dlq_ev.estado = EventoOutbox.Estado.ENVIADO
        dlq_ev.save(update_fields=["estado"])

        # Transición gradual hacia inventario y contabilidad inicializando Plan de Cuentas
        r_trans = client_a.post(
            "/api/integration-hub/cutover/",
            {"modulos_activar": ["inventario", "contabilidad"], "crear_plan_cuentas_si_falta": True},
            format="json",
        )
        assert r_trans.status_code == 200
        empresa_a.refresh_from_db()
        assert "inventario" in empresa_a.modulos_activos
        assert "contabilidad" in empresa_a.modulos_activos
        assert empresa_a.contabilidad_activa is True
        assert contabilidad_habilitada(empresa_a) is True
        assert PlanCuentas.objects.filter(id_empresa=empresa_a).exists()


class TestCoberturaRamasOla3:
    def test_permissions_mcp_y_onboarding_ramas(self, api_client, client_a, empresa_a, empresa_b, user_a):
        from types import SimpleNamespace

        from django.test import RequestFactory

        from apps.core.mcp_server import _modulo_desde_scope, descubrir_tools_para_empresa
        from apps.core.permissions import HasActiveModulePermission
        from apps.core.services_onboarding import validar_modulos_contra_plan

        perm = HasActiveModulePermission()
        rf = RequestFactory()
        anon_req = rf.get("/api/ventas/pedidos/")
        anon_req.user = SimpleNamespace(is_authenticated=False)
        assert perm.has_permission(anon_req, object()) is False
        assert perm.has_object_permission(anon_req, object(), empresa_a) is False

        # Fallback _resolver_modulo via rbac_modulo y view.__module__
        view_rbac = SimpleNamespace(rbac_modulo="ventas")
        assert perm._resolver_modulo(view_rbac) == "ventas"
        view_core = SimpleNamespace(modulo_activo="core")
        auth_req = rf.get("/api/core/empresas/", HTTP_X_EMPRESA_ID=str(empresa_a.pk))
        auth_req.user = user_a
        assert perm.has_permission(auth_req, view_core) is True
        assert perm.has_object_permission(auth_req, view_core, empresa_a) is True
        assert perm.has_object_permission(auth_req, view_rbac, SimpleNamespace()) is True

        empresa_a.modulos_activos = ["despacho"]
        empresa_a.save(update_fields=["modulos_activos"])
        assert perm.has_object_permission(auth_req, view_rbac, SimpleNamespace(id_empresa=empresa_a)) is False

        # MCP helpers & onboarding
        assert _modulo_desde_scope("") is None
        assert len(descubrir_tools_para_empresa(None)) >= 1
        assert validar_modulos_contra_plan(None, []) == []
        assert validar_modulos_contra_plan(empresa_a, ["despacho"]) == ["despacho"]

    def test_generic_rest_y_outbox_ramas(self, client_a, empresa_a, monkeypatch):
        from types import SimpleNamespace

        from django.core.exceptions import ValidationError as DjangoValidationError

        from apps.integration_hub.connectors.base import ConnectorDataError, ConnectorNotSupportedError
        from apps.integration_hub.outbox import (
            _evento_coincide_suscripcion,
            _resolver_entidad_uuid_seguro,
            encolar_asiento_externo_outbox,
        )

        _mock_dns_publico(monkeypatch)
        prov = _crear_proveedor_rest()

        # Validaciones de serializer: auth_type inválido, hmac sin secret, test_endpoint absoluto, bool/list inválidos
        for bad_cfg in (
            {"base_url": "https://api.erp.test", "auth_type": "oauth1"},
            {"base_url": "https://api.erp.test", "auth_type": "hmac_sha256"},
            {"base_url": "https://api.erp.test", "test_endpoint": "https://otra.test/x"},
            {"base_url": "https://api.erp.test", "outbox_habilitado": "si"},
            {"base_url": "https://api.erp.test", "webhook_habilitado": "si"},
            {"base_url": "https://api.erp.test", "outbox_eventos": [123]},
        ):
            r = client_a.post(
                "/api/integration-hub/instancias/",
                {"id_proveedor": str(prov.pk), "nombre": f"Bad {uuid.uuid4().hex[:6]}", "configuracion": bad_cfg},
                format="json",
            )
            assert r.status_code == 400

        # Conector con auth_type="api_key" y todas las entidades pull/push
        inst = ConectorInstancia.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            nombre="REST Full Entities",
            estado="activo",
            configuracion={
                "base_url": "https://api.erp.test",
                "auth_type": "api_key",
                "api_key": "k-api-1",
                "entidades": {
                    "contactos": {"endpoint": "/c", "push_endpoint": "/c"},
                    "productos": {"endpoint": "/p"},
                    "pedidos_compra": {"endpoint": "/po"},
                    "facturas_venta": {"endpoint": "/fv", "push_endpoint": "/fv", "push_mapa": {"total": "amount"}},
                    "facturas_compra": {"endpoint": "/fc"},
                    "gestiones_cobranza": {"push_endpoint": "/gc"},
                    "inventario": {"endpoint": "/inv"},
                    "vacia": {},
                },
            },
        )
        conn = GenericRestConnector(inst)
        assert conn.supports("desconocida") is False
        assert "auth_type" in conn.get_version_info()

        class _Resp:
            status_code = 200

            def raise_for_status(self):
                return None

            def json(self):
                return [{"id": 1}]

        class _RespDict:
            status_code = 200

            def raise_for_status(self):
                return None

            def json(self):
                return {"id": "EXT-1"}

        monkeypatch.setattr(httpx, "get", lambda url, **kw: _Resp())
        monkeypatch.setattr(httpx, "request", lambda m, url, **kw: _RespDict())

        assert len(conn.pull_entidad("productos")) == 1
        assert len(conn.pull_pedidos_compra()) == 1
        assert len(conn.pull_facturas_venta()) == 1
        assert len(conn.pull_facturas_compra()) == 1
        assert len(conn.pull_inventario()) == 1
        assert conn.push_cliente({"id_omni": "1"})["status"] == "ok"
        assert conn.push_gestion_cobranza({"id_omni": "1"})["status"] == "ok"
        assert conn.push_factura({"id_omni": "1", "total": "10"})["status"] == "ok"

        with pytest.raises(ConnectorNotSupportedError):
            conn.push_entidad("no_existe", {})
        with pytest.raises(ConnectorDataError):
            conn.push_entidad("vacia", {})
        with pytest.raises(ConnectorConnectionError):
            conn._request("/x", method="DELETE")
        with pytest.raises(ConnectorConnectionError):
            conn._request("https://otro.test/x")

        # Helpers de outbox
        assert isinstance(_resolver_entidad_uuid_seguro(SimpleNamespace(pk=42)), uuid.UUID)
        assert isinstance(_resolver_entidad_uuid_seguro(SimpleNamespace(pk="abc-ext")), uuid.UUID)
        assert isinstance(_resolver_entidad_uuid_seguro(SimpleNamespace(pk=None)), uuid.UUID)
        assert _evento_coincide_suscripcion("contabilidad.asiento_externo", "*") is False
        assert _evento_coincide_suscripcion("contabilidad.asiento_externo", ["*"]) is True
        assert _evento_coincide_suscripcion("contabilidad.asiento_externo", ["contabilidad.*"]) is True
        assert encolar_asiento_externo_outbox(None, tipo_asiento="VENTA", documento=SimpleNamespace(pk=1)) is None

        doc_con_monto = SimpleNamespace(pk=str(uuid.uuid4()), monto_total=Decimal("55.00"))
        ev_det = encolar_asiento_externo_outbox(
            empresa_a,
            tipo_asiento="VENTA",
            documento=doc_con_monto,
            detalles=[{"cuenta": "1.1.01", "debe": "55.00"}],
        )
        assert ev_det is not None
        assert ev_det.payload["monto"] == "55.00"

        # WebhookEntranteView errores 401/400 + mapping id_omni + clean()
        url_bad = f"/api/integration-hub/webhooks/{uuid.uuid4()}/entrante/"
        assert api_client_post_raw(url_bad, b"{}") == 401

        inst_wh = ConectorInstancia.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            nombre="WH Edge",
            estado="activo",
            configuracion={"base_url": "https://api.erp.test", "webhook_habilitado": True, "webhook_secret": "wh-s"},
        )
        ts = int(time.time())
        bad_json = b"{not-json"
        from django.test import Client as DjangoClient

        dc = DjangoClient()
        r_bad_json = dc.post(
            f"/api/integration-hub/webhooks/{inst_wh.pk}/entrante/",
            data=bad_json,
            content_type="application/json",
            HTTP_X_OMNI_TIMESTAMP=str(ts),
            HTTP_X_OMNI_SIGNATURE=_firmar_webhook("wh-s", ts, bad_json),
        )
        assert r_bad_json.status_code == 400

        # Falta delivery_id
        no_deliv = json.dumps({"tipo_evento": "ping"}).encode("utf-8")
        r_no_deliv = dc.post(
            f"/api/integration-hub/webhooks/{inst_wh.pk}/entrante/",
            data=no_deliv,
            content_type="application/json",
            HTTP_X_OMNI_TIMESTAMP=str(ts),
            HTTP_X_OMNI_SIGNATURE=_firmar_webhook("wh-s", ts, no_deliv),
        )
        assert r_no_deliv.status_code == 400

        # Mapeo con id_omni
        id_omni = str(uuid.uuid4())
        map_body = json.dumps(
            {"tipo_evento": "contacto.sync", "entidad_tipo": "contactos", "id_externo": "C-99", "id_omni": id_omni}
        ).encode("utf-8")
        r_map = dc.post(
            f"/api/integration-hub/webhooks/{inst_wh.pk}/entrante/",
            data=map_body,
            content_type="application/json",
            HTTP_X_OMNI_TIMESTAMP=str(ts),
            HTTP_X_OMNI_SIGNATURE=_firmar_webhook("wh-s", ts, map_body),
            HTTP_X_OMNI_DELIVERY_ID="deliv-map-99",
        )
        assert r_map.status_code == 202
        assert EntidadSincronizada.objects.filter(id_instancia=inst_wh, id_externo="C-99", id_omni=id_omni).exists()

        wh_bad = WebhookEntranteEvento(
            id_empresa=empresa_a,
            id_instancia=inst_wh,
            delivery_id="",
            tipo_evento="",
            payload=["not-a-dict"],
        )
        with pytest.raises(DjangoValidationError):
            wh_bad.clean()

    def test_despacho_standalone_errores_y_cutover_errores(self, client_a, empresa_a, empresa_b, user_a, moneda_usd):
        from apps.despacho.services import DespachoError, crear_despacho_standalone
        from apps.inventario.models import CategoriaProducto, Producto, UnidadMedida

        empresa_a.modulos_activos = ["despacho", "inventario"]
        empresa_a.save(update_fields=["modulos_activos"])

        alm = Almacen.objects.create(id_empresa=empresa_a, nombre_almacen="Alm Edge", codigo_almacen="ALM-EDG")
        alm_b = Almacen.objects.create(id_empresa=empresa_b, nombre_almacen="Alm B", codigo_almacen="ALM-B")

        # HTTP 400 serializer sin lineas ni items_externos + almacén de otra empresa
        r_empty = client_a.post(
            "/api/despacho/despachos/standalone/",
            {"almacen_id": str(alm.pk), "direccion_entrega": "Dir 1", "referencia_externa": "REF-1"},
            format="json",
        )
        assert r_empty.status_code == 400

        r_other_alm = client_a.post(
            "/api/despacho/despachos/standalone/",
            {
                "almacen_id": str(alm_b.pk),
                "direccion_entrega": "Dir 1",
                "referencia_externa": "REF-1",
                "items_externos": [{"descripcion": "Item", "cantidad": "1"}],
            },
            format="json",
        )
        assert r_other_alm.status_code in (400, 404)

        with pytest.raises(DespachoError):
            crear_despacho_standalone(
                alm,
                user_a,
                direccion_entrega="D",
                referencia_externa="",
                items_externos=[{"descripcion": "X", "cantidad": 1}],
            )
        with pytest.raises(DespachoError):
            crear_despacho_standalone(
                alm,
                user_a,
                direccion_entrega="",
                referencia_externa="R1",
                items_externos=[{"descripcion": "X", "cantidad": 1}],
            )
        with pytest.raises(DespachoError):
            crear_despacho_standalone(alm, user_a, direccion_entrega="D", referencia_externa="R1")

        # Standalone con Producto real
        um = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="Unidad", abreviatura="UND-E", tipo="CANTIDAD")
        cat = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Cat Edge")
        prod = Producto.objects.create(
            id_empresa=empresa_a,
            id_categoria=cat,
            id_unidad_medida_base=um,
            id_moneda_precio=moneda_usd,
            nombre_producto="Filtro Aceite",
            metodo_valoracion="PROMEDIO",
        )
        r_prod = client_a.post(
            "/api/despacho/despachos/standalone/",
            {
                "almacen_id": str(alm.pk),
                "direccion_entrega": "Av. Bolívar",
                "referencia_externa": "ERP-ORD-55",
                "lineas": [{"id_producto": str(prod.pk), "cantidad": "2.0000"}],
            },
            format="json",
        )
        assert r_prod.status_code == 201

        # Cutover: activar contabilidad sin Plan de Cuentas y sin flag crear_plan_cuentas_si_falta -> 400
        r_cut_err = client_a.post(
            "/api/integration-hub/cutover/",
            {"modulos_activar": ["contabilidad"], "crear_plan_cuentas_si_falta": False},
            format="json",
        )
        assert r_cut_err.status_code == 400


def api_client_post_raw(url: str, body: bytes) -> int:
    from django.test import Client as DjangoClient

    return DjangoClient().post(url, data=body, content_type="application/json").status_code


class TestOla3CoberturaRamasYStandalone:
    def test_pos_standalone_outbox_y_ventas_contabilidad_strict_fallbacks(
        self, empresa_a, user_a, moneda_usd, monkeypatch
    ):
        from apps.contabilidad.models import MapeoContable, PlanCuentas
        from apps.contabilidad.services import AsientoError
        from apps.finanzas.models import CajaFisica, MetodoPago, SesionCajaFisica
        from apps.fiscal.models import ConfiguracionFiscalEmpresa
        from apps.inventario.models import CategoriaProducto, Producto, StockActual, UnidadMedida
        from apps.ventas.models import DetalleNotaVenta, NotaVenta
        from apps.ventas.services import (
            VentaError,
            _contabilizar_factura_compuesta,
            cobrar_venta_pos,
            emitir_factura_fiscal,
        )

        # Standalone POS: contabilidad_activa=False -> emite Outbox y completa venta
        empresa_a.contabilidad_activa = False
        empresa_a.modulos_activos = ["ventas", "pos", "inventario"]
        empresa_a.save(update_fields=["contabilidad_activa", "modulos_activos"])

        cli = Cliente.objects.create(
            id_empresa=empresa_a, razon_social="Cliente POS Standalone", rif="V-10203040-5", tipo_cliente="CONTADO"
        )
        alm = Almacen.objects.create(id_empresa=empresa_a, nombre_almacen="Alm POS", codigo_almacen="ALM-POS-O3")
        um = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="Unid", abreviatura="UN-O3", tipo="CANTIDAD")
        cat = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Cat POS O3")
        prod = Producto.objects.create(
            id_empresa=empresa_a,
            id_categoria=cat,
            id_unidad_medida_base=um,
            id_moneda_precio=moneda_usd,
            nombre_producto="Aceite 1L",
            precio_venta_sugerido=Decimal("20.00"),
            costo_promedio=Decimal("10.00"),
            es_vendible=True,
        )
        StockActual.objects.create(
            id_empresa=empresa_a, id_producto=prod, id_almacen=alm, cantidad_disponible=Decimal("10.0000")
        )
        metodo = MetodoPago.objects.create(empresa=empresa_a, nombre_metodo="Efectivo O3", tipo_metodo="EFECTIVO")
        caja_fis = CajaFisica.objects.create(empresa=empresa_a, nombre="Caja O3", identificador_dispositivo="POS-O3-1")
        sesion = SesionCajaFisica.objects.create(
            caja_fisica=caja_fis, usuario=user_a, empresa=empresa_a, estado="ABIERTA"
        )

        res_pos = cobrar_venta_pos(
            empresa=empresa_a,
            cliente=cli,
            almacen=alm,
            lineas=[{"id_producto": prod.pk, "cantidad": Decimal("1.0000"), "precio_unitario": Decimal("20.00")}],
            pagos=[{"id_metodo_pago": metodo.pk, "id_moneda": moneda_usd.pk, "monto": Decimal("25.00")}],
            usuario=user_a,
            caja_fisica=caja_fis,
            sesion_caja=sesion,
            moneda=moneda_usd,
            emitir_factura=False,
        )
        assert res_pos["asiento"] is None
        assert EventoOutbox.objects.filter(id_empresa=empresa_a, tipo_evento="contabilidad.asiento_externo").exists()

        # POS con contabilidad_activa=True sin mapeos -> VentaError
        empresa_a.contabilidad_activa = True
        empresa_a.modulos_activos = ["ventas", "pos", "inventario", "contabilidad"]
        empresa_a.save(update_fields=["contabilidad_activa", "modulos_activos"])
        with pytest.raises(VentaError, match="mapeos contables"):
            cobrar_venta_pos(
                empresa=empresa_a,
                cliente=cli,
                almacen=alm,
                lineas=[{"id_producto": prod.pk, "cantidad": Decimal("1.0000"), "precio_unitario": Decimal("20.00")}],
                pagos=[{"id_metodo_pago": metodo.pk, "id_moneda": moneda_usd.pk, "monto": Decimal("25.00")}],
                usuario=user_a,
                caja_fisica=caja_fis,
                sesion_caja=sesion,
                moneda=moneda_usd,
                emitir_factura=False,
            )

        # _contabilizar_factura_compuesta sin MapeoContable FACTURA_VENTA -> fallback a generar_asiento_o_fallar -> VentaError
        nota = NotaVenta.objects.create(
            id_empresa=empresa_a,
            id_cliente=cli,
            numero_nota="NV-O3-FAC",
            fecha_nota=timezone.localdate(),
            estado="ENTREGADA",
        )
        DetalleNotaVenta.objects.create(
            id_nota_venta=nota,
            id_producto=prod,
            cantidad=Decimal("1.0000"),
            precio_unitario=Decimal("50.00"),
            subtotal=Decimal("50.00"),
        )
        with pytest.raises(VentaError, match="asiento contable"):
            emitir_factura_fiscal(nota, moneda=moneda_usd, usuario=user_a)

        # Fallback cuando FACTURA_VENTA pasa en mock pero FACTURA_VENTA_IVA falla con contribuyente_iva=False
        ConfiguracionFiscalEmpresa.objects.update_or_create(
            id_empresa=empresa_a, defaults={"contribuyente_iva": False}
        )
        calls = {"n": 0}

        def _fake_gaf(tipo, doc, emp, **kwargs):
            calls["n"] += 1
            if calls["n"] == 1:
                return ("asiento_fake", None)
            raise AsientoError("iva opcional")

        import apps.ventas.services as vs

        monkeypatch.setattr(vs, "generar_asiento_o_fallar", _fake_gaf)
        a_base, a_iva, err_iva = _contabilizar_factura_compuesta(
            nota,
            empresa_a,
            base_imponible=Decimal("50.00"),
            monto_iva=Decimal("8.00"),
            monto_igtf=Decimal("0.00"),
            usuario=user_a,
        )
        assert a_base == "asiento_fake"
        assert a_iva is None
        assert "iva opcional" in (err_iva or "")

        # POS crear_asiento_compuesto lanza AsientoError -> VentaError
        cta1 = PlanCuentas.objects.create(
            id_empresa=empresa_a, codigo_cuenta="1.1.99", nombre_cuenta="Caja Test", tipo_cuenta="ACTIVO", nivel=1
        )
        cta2 = PlanCuentas.objects.create(
            id_empresa=empresa_a, codigo_cuenta="4.1.99", nombre_cuenta="Venta Test", tipo_cuenta="INGRESO", nivel=1
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="PAGO_CXC", cuenta_debe=cta1, cuenta_haber=cta2, activo=True
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="FACTURA_VENTA", cuenta_debe=cta1, cuenta_haber=cta2, activo=True
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="NOTA_VENTA", cuenta_debe=cta1, cuenta_haber=cta2, activo=True
        )
        MapeoContable.objects.create(
            id_empresa=empresa_a, tipo_asiento="COSTO_VENTA", cuenta_debe=cta1, cuenta_haber=cta2, activo=True
        )
        with monkeypatch.context() as mp:
            import apps.contabilidad.services as cs

            mp.setattr(cs, "crear_asiento_compuesto", lambda **kw: (_ for _ in ()).throw(AsientoError("descuadre")))
            with pytest.raises(VentaError, match="asiento POS"):
                cobrar_venta_pos(
                    empresa=empresa_a,
                    cliente=cli,
                    almacen=alm,
                    lineas=[
                        {"id_producto": prod.pk, "cantidad": Decimal("1.0000"), "precio_unitario": Decimal("20.00")}
                    ],
                    pagos=[{"id_metodo_pago": metodo.pk, "id_moneda": moneda_usd.pk, "monto": Decimal("25.00")}],
                    usuario=user_a,
                    caja_fisica=caja_fis,
                    sesion_caja=sesion,
                    moneda=moneda_usd,
                    emitir_factura=False,
                )

    def test_despacho_standalone_errores_http_y_servicio(self, client_a, empresa_a, empresa_b, user_a, moneda_usd):
        from apps.despacho.services import DespachoError, crear_despacho_standalone
        from apps.inventario.models import CategoriaProducto, Producto, UnidadMedida
        from apps.rrhh.models import Empleado

        empresa_a.modulos_activos = ["despacho", "inventario"]
        empresa_a.save(update_fields=["modulos_activos"])

        alm_a = Almacen.objects.create(id_empresa=empresa_a, nombre_almacen="Alm A Cov", codigo_almacen="ALM-ACOV")
        emp_b = Empleado.objects.create(
            empresa=empresa_b,
            nombre="Chofer",
            apellido="Ajeno",
            cedula="V-99112233",
            fecha_ingreso=timezone.localdate(),
        )
        um_a = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="U", abreviatura="UCOV", tipo="CANTIDAD")
        cat_a = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Cat Cov")
        prod_a = Producto.objects.create(
            id_empresa=empresa_a,
            id_categoria=cat_a,
            id_unidad_medida_base=um_a,
            id_moneda_precio=moneda_usd,
            nombre_producto="Prod A Cov",
        )
        um_b = UnidadMedida.objects.create(id_empresa=empresa_b, nombre="U", abreviatura="UBCOV", tipo="CANTIDAD")
        cat_b = CategoriaProducto.objects.create(id_empresa=empresa_b, nombre_categoria="Cat B Cov")
        prod_b = Producto.objects.create(
            id_empresa=empresa_b,
            id_categoria=cat_b,
            id_unidad_medida_base=um_b,
            id_moneda_precio=moneda_usd,
            nombre_producto="Prod B Cov",
        )

        # HTTP transportista ajeno -> 400
        r_transp = client_a.post(
            "/api/despacho/despachos/standalone/",
            {
                "almacen_id": str(alm_a.pk),
                "direccion_entrega": "Av. Sucre",
                "referencia_externa": "REF-TR-1",
                "id_transportista": str(emp_b.pk),
                "items_externos": [{"descripcion": "Caja", "cantidad": "1"}],
            },
            format="json",
        )
        assert r_transp.status_code == 400

        # HTTP DespachoError (referencia_externa > 100 chars) -> 400
        r_long = client_a.post(
            "/api/despacho/despachos/standalone/",
            {
                "almacen_id": str(alm_a.pk),
                "direccion_entrega": "Av. Sucre",
                "referencia_externa": "X" * 101,
                "items_externos": [{"descripcion": "Caja", "cantidad": "1"}],
            },
            format="json",
        )
        assert r_long.status_code == 400

        # Validaciones de servicio directas
        with pytest.raises(DespachoError):
            crear_despacho_standalone(
                alm_a,
                user_a,
                direccion_entrega="D",
                referencia_externa="R" * 101,
                items_externos=[{"descripcion": "X", "cantidad": 1}],
            )
        with pytest.raises(DespachoError):
            crear_despacho_standalone(
                alm_a,
                user_a,
                direccion_entrega="D",
                referencia_externa="R1",
                transportista=emp_b,
                items_externos=[{"descripcion": "X", "cantidad": 1}],
            )
        with pytest.raises(DespachoError):
            crear_despacho_standalone(
                alm_a,
                user_a,
                direccion_entrega="D",
                referencia_externa="R1",
                lineas=[
                    {"id_producto": prod_a.pk, "cantidad": Decimal("1")},
                    {"id_producto": prod_a.pk, "cantidad": Decimal("2")},
                ],
            )
        with pytest.raises(DespachoError):
            crear_despacho_standalone(
                alm_a,
                user_a,
                direccion_entrega="D",
                referencia_externa="R1",
                lineas=[{"id_producto": prod_a.pk, "cantidad": Decimal("0")}],
            )
        with pytest.raises(DespachoError):
            crear_despacho_standalone(
                alm_a,
                user_a,
                direccion_entrega="D",
                referencia_externa="R1",
                lineas=[{"id_producto": prod_b.pk, "cantidad": Decimal("1")}],
            )

    def test_permissions_mcp_y_hub_edge_branches(self, api_client, empresa_a, user_a):
        from types import SimpleNamespace
        from apps.core.mcp_server import _resolver_modulo_tool
        from apps.core.models import Usuarios
        from apps.core.permissions import HasActiveModulePermission

        # HasActiveModulePermission helpers
        assert HasActiveModulePermission._resolver_modulo(SimpleNamespace(module_exempt=True)) is None
        assert HasActiveModulePermission._resolver_modulo(SimpleNamespace()) is None
        assert HasActiveModulePermission._resolver_empresas_request(SimpleNamespace(user=None)) == []
        cap_user = SimpleNamespace(is_authenticated=True, capability_token=SimpleNamespace(empresa=empresa_a))
        assert HasActiveModulePermission._resolver_empresas_request(SimpleNamespace(user=cap_user)) == [empresa_a]
        bad_hdr_req = SimpleNamespace(user=user_a, headers={"X-Empresa-ID": "no-es-uuid"}, query_params={}, data={})
        assert HasActiveModulePermission._resolver_empresas_request(bad_hdr_req) == [empresa_a]

        # _resolver_modulo_tool ramas + descubrir con fiscal
        assert _resolver_modulo_tool("omni_get_correlativo_fiscal") == "fiscal"
        assert _resolver_modulo_tool("tool_desconocido", module_path="apps.despacho.mcp") == "despacho"
        assert _resolver_modulo_tool("tool_desconocido", scope="ventas:read") == "ventas"
        assert _resolver_modulo_tool("tool_desconocido") == "core"

        empresa_a.modulos_activos = ["fiscal"]
        empresa_a.save(update_fields=["modulos_activos"])
        tools_fiscal = {t["name"] for t in descubrir_tools_para_empresa(empresa_a)}
        assert "omni_get_correlativo_fiscal" in tools_fiscal

        # CutoverAssistantView sin empresa -> HTTP 403 y view directa 400
        user_sin_emp = Usuarios.objects.create_user(
            username="ola3_no_emp", email="ola3_noemp@test.local", password="StrongPassword!123"
        )
        from apps.integration_hub.views import CutoverAssistantView
        from rest_framework.test import APIClient

        c_sin = APIClient()
        c_sin.force_authenticate(user=user_sin_emp)
        assert c_sin.get("/api/integration-hub/cutover/").status_code == 403
        req_sin = SimpleNamespace(user=user_sin_emp, headers={}, query_params={}, data={})
        assert CutoverAssistantView().get(req_sin).status_code == 400
        assert CutoverAssistantView().post(req_sin).status_code == 400

        # WebhookEntranteView WebhookPayloadError -> 400 + WebhookEntranteEventoViewSet
        prov = _crear_proveedor_rest()
        inst = ConectorInstancia.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            nombre="WH PayloadErr",
            estado="activo",
            configuracion={"base_url": "https://api.erp.test", "webhook_habilitado": True, "webhook_secret": "wh-p"},
        )
        ts = int(time.time())
        bad_payload = json.dumps({"tipo_evento": "x" * 81}).encode("utf-8")
        r_bad_payload = api_client.post(
            f"/api/integration-hub/webhooks/{inst.pk}/entrante/",
            data=bad_payload,
            content_type="application/json",
            HTTP_X_OMNI_TIMESTAMP=str(ts),
            HTTP_X_OMNI_SIGNATURE=_firmar_webhook("wh-p", ts, bad_payload),
            HTTP_X_OMNI_DELIVERY_ID="deliv-bad-tipo",
        )
        assert r_bad_payload.status_code == 400

        c_a = APIClient()
        c_a.force_authenticate(user=user_a)
        assert c_a.get("/api/integration-hub/webhooks-entrantes/").status_code == 200


class TestRegresionesAuditoriaQA:
    def test_hallazgo1_mcp_mock_sin_empresa_y_uuid_invalido_o_inexistente(self, monkeypatch):
        from apps.core import mcp_server

        monkeypatch.setattr(
            mcp_server,
            "_resolve_token",
            lambda _tok: {
                "tenant_id": "emp-1",
                "empresa_id": "emp-1",
                "actor_id": "mcp-token:unit",
                "scopes": ["ventas:read"],
            },
        )
        with mcp_server.mcp_tenant_context("tok", "ventas:read", empresa_id="emp-1") as ctx:
            assert ctx["empresa_id"] == "emp-1"

        # UUID válido pero empresa inexistente -> fail-closed PermissionError
        uid_no_existe = str(uuid.uuid4())
        monkeypatch.setattr(
            mcp_server,
            "_resolve_token",
            lambda _tok: {
                "tenant_id": uid_no_existe,
                "empresa_id": uid_no_existe,
                "actor_id": "mcp-token:uuid",
                "scopes": ["ventas:read"],
            },
        )
        with pytest.raises(PermissionError):
            with mcp_server.mcp_tenant_context("tok", "ventas:read", empresa_id=uid_no_existe):
                pass

    def test_hallazgo2_endpoints_microapps_bloqueados_403_si_modulo_inactivo(self, client_a, empresa_a):
        empresa_a.modulos_activos = ["ventas"]
        empresa_a.save(update_fields=["modulos_activos"])

        endpoints_bloqueados = [
            ("GET", "/api/cxc-lubrikca/vinculaciones/"),
            ("GET", "/api/cxc-lubrikca/bandeja/"),
            ("GET", "/api/despacho/paradas/"),
            ("GET", "/api/almacenes/transferencias-transito/"),
            ("GET", "/api/inventario/reportes/existencias/"),
            ("POST", "/api/finanzas/ajustes-caja-banco/crear_ajuste/"),
            ("GET", "/api/finanzas/tasa-oficial-bcv/"),
            ("GET", "/api/tareas/areas/"),
            ("GET", "/api/tareas/configuracion/"),
            ("GET", "/api/tareas/resumen/"),
            ("POST", "/api/tareas/seguimiento/ejecutar/"),
            ("GET", "/api/activaciones/calendarios/"),
            ("GET", "/api/activaciones/recursos/"),
            ("GET", "/api/bots/destinos/"),
            ("GET", "/api/bots/bitacora/"),
            ("GET", "/api/bots/control/"),
            ("POST", "/api/bots/heartbeat/"),
            ("GET", "/api/bots/ingest/"),
            ("GET", "/api/bots/usuarios/"),
        ]
        for method, path in endpoints_bloqueados:
            resp = client_a.get(path) if method == "GET" else client_a.post(path, {}, format="json")
            assert resp.status_code == 403, f"Esperado 403 en {method} {path}, obtuvo {resp.status_code}"

        # Sync (módulo ventas) pasa con ["ventas"], pero se bloquea con ["contabilidad"]
        assert client_a.get("/api/sync/pull/?entity=productos").status_code == 200
        empresa_a.modulos_activos = ["contabilidad"]
        empresa_a.save(update_fields=["modulos_activos"])
        assert client_a.get("/api/sync/pull/?entity=productos").status_code == 403
        assert client_a.post("/api/sync/push/", {}, format="json").status_code == 403

        # cxc-lubrikca opt-in explícito desbloquea vinculaciones y bandeja
        empresa_a.modulos_activos = ["cxc-lubrikca"]
        empresa_a.save(update_fields=["modulos_activos"])
        assert client_a.get("/api/cxc-lubrikca/vinculaciones/").status_code == 200
        assert client_a.get("/api/cxc-lubrikca/bandeja/").status_code == 200

    def test_hallazgo3_signup_free_erp_completo_rechazado_y_default_acotado_a_plan(self, api_client):
        from django.core.management import call_command

        call_command("seed_planes_y_metodos_base")

        # Solicitar explícitamente plan FREE + perfil ERP_COMPLETO -> 400 (no bypass)
        r_incompat = api_client.post(
            "/api/saas/signup/",
            {
                "username": "ola3_free_completo",
                "email": "ola3_fc@test.local",
                "password": "StrongPassword!123",
                "empresa_nombre_legal": "Empresa Free Completo",
                "plan_nivel": "FREE",
                "perfil_operativo": "ERP_COMPLETO",
            },
            format="json",
        )
        assert r_incompat.status_code == 400
        assert not Empresa.objects.filter(nombre_legal="Empresa Free Completo").exists()

        # Si omite perfil_operativo con plan FREE, solo se activan módulos cubiertos por FREE
        r_ok = api_client.post(
            "/api/saas/signup/",
            {
                "username": "ola3_free_acotado",
                "email": "ola3_fa@test.local",
                "password": "StrongPassword!123",
                "empresa_nombre_legal": "Empresa Free Acotada",
                "plan_nivel": "FREE",
            },
            format="json",
        )
        assert r_ok.status_code == 201
        plan_free = Plan.objects.filter(nivel="FREE", activo=True).first()
        emp = Empresa.objects.get(pk=r_ok.data["empresa_id"])
        assert set(emp.modulos_activos) <= set(plan_free.modulos_permitidos)

        # Perfil sin intersección cuando plan_nivel se omite -> fallback a permitidos del plan (line 280/301)
        Plan.objects.filter(nivel="FREE").update(modulos_permitidos=["agentes"])
        r_fb = api_client.post(
            "/api/saas/signup/",
            {
                "username": "ola3_free_fallback",
                "email": "ola3_ffb@test.local",
                "password": "StrongPassword!123",
                "empresa_nombre_legal": "Empresa Free Fallback",
                "perfil_operativo": "SOLO_COBRANZA",
            },
            format="json",
        )
        assert r_fb.status_code == 201
        emp_fb = Empresa.objects.get(pk=r_fb.data["empresa_id"])
        assert emp_fb.modulos_activos == ["agentes"]

    def test_hallazgo4_fuzzing_int4_nul_y_test_connection_no_json(
        self, api_client, client_a, client_b, empresa_a, empresa_b, user_a, monkeypatch
    ):
        _mock_dns_publico(monkeypatch)
        empresa_a.modulos_activos = ["despacho", "inventario"]
        empresa_a.save(update_fields=["modulos_activos"])
        alm = Almacen.objects.create(id_empresa=empresa_a, nombre_almacen="Alm Fuzz", codigo_almacen="ALM-FUZZ")

        # 1) Overflow int4 en id_transportista -> 400
        r_int4 = client_a.post(
            "/api/despacho/despachos/standalone/",
            {
                "almacen_id": str(alm.pk),
                "direccion_entrega": "Av. Principal",
                "referencia_externa": "REF-INT4",
                "id_transportista": 9_999_999_999,
                "items_externos": [{"descripcion": "Aceite", "cantidad": "1"}],
            },
            format="json",
        )
        assert r_int4.status_code == 400

        # 2) Bytes NUL en strings y dentro de origen_externo -> 400 (nunca DataError 500)
        for bad_payload in (
            {
                "almacen_id": str(alm.pk),
                "direccion_entrega": "Av.\x00Principal",
                "referencia_externa": "REF-NUL1",
                "items_externos": [{"descripcion": "Aceite", "cantidad": "1"}],
            },
            {
                "almacen_id": str(alm.pk),
                "direccion_entrega": "Av. Principal",
                "referencia_externa": "REF-NUL2",
                "origen_externo": {"erp": "SAP\x00"},
                "items_externos": [{"descripcion": "Aceite", "cantidad": "1"}],
            },
            {
                "almacen_id": str(alm.pk),
                "direccion_entrega": "Av. Principal",
                "referencia_externa": "REF-NUL3",
                "items_externos": [{"descripcion": "Aceite\x00", "cantidad": "1"}],
            },
            {
                "almacen_id": str(alm.pk),
                "direccion_entrega": "Av. Principal",
                "referencia_externa": "REF-NUL4",
                "origen_externo": {"k\x00": "v"},
                "items_externos": [{"descripcion": "Aceite", "cantidad": "1"}],
            },
            {
                "almacen_id": str(alm.pk),
                "direccion_entrega": "Av. Principal",
                "referencia_externa": "REF-NUL5",
                "origen_externo": {"arr": ["x\x00"]},
                "items_externos": [{"descripcion": "Aceite", "cantidad": "1"}],
            },
        ):
            r_nul = client_a.post("/api/despacho/despachos/standalone/", bad_payload, format="json")
            assert r_nul.status_code == 400

        # DespachoError propagado a HTTP 400 en view (producto repetido)
        from apps.inventario.models import CategoriaProducto, Producto, UnidadMedida

        um_f = UnidadMedida.objects.create(id_empresa=empresa_a, nombre="U", abreviatura="UFZ", tipo="CANTIDAD")
        cat_f = CategoriaProducto.objects.create(id_empresa=empresa_a, nombre_categoria="Cat Fz")
        prod_f = Producto.objects.create(
            id_empresa=empresa_a,
            id_categoria=cat_f,
            id_unidad_medida_base=um_f,
            id_moneda_precio=empresa_a.id_moneda_base,
            nombre_producto="Prod Fz",
        )
        r_dup = client_a.post(
            "/api/despacho/despachos/standalone/",
            {
                "almacen_id": str(alm.pk),
                "direccion_entrega": "Av. Principal",
                "referencia_externa": "REF-DUP",
                "lineas": [
                    {"id_producto": str(prod_f.pk), "cantidad": "1"},
                    {"id_producto": str(prod_f.pk), "cantidad": "2"},
                ],
            },
            format="json",
        )
        assert r_dup.status_code == 400

        from apps.despacho.services import DespachoError, crear_despacho_standalone

        with pytest.raises(DespachoError):
            crear_despacho_standalone(
                alm,
                user_a,
                direccion_entrega="Dir",
                referencia_externa="REF-SVC",
                origen_externo={"k": "v\x00"},
                items_externos=[{"descripcion": "Aceite", "cantidad": "1"}],
            )

        # 3) Webhook con \x00 en entidad_tipo / entidad_externa_id -> 400
        prov = _crear_proveedor_rest()
        inst = ConectorInstancia.objects.create(
            id_empresa=empresa_a,
            id_proveedor=prov,
            nombre="Inst QA Aislamiento",
            estado="configurando",
            configuracion={
                "base_url": "https://api.erp.test",
                "test_endpoint": "/health",
                "webhook_habilitado": True,
                "webhook_secret": "wh-qa",
            },
        )
        ts = int(time.time())
        wh_nul = json.dumps(
            {"tipo_evento": "pedido.sync", "entidad_tipo": "ped\x00ido", "entidad_externa_id": "E-1"}
        ).encode("utf-8")
        r_wh_nul = api_client.post(
            f"/api/integration-hub/webhooks/{inst.pk}/entrante/",
            data=wh_nul,
            content_type="application/json",
            HTTP_X_OMNI_TIMESTAMP=str(ts),
            HTTP_X_OMNI_SIGNATURE=_firmar_webhook("wh-qa", ts, wh_nul),
            HTTP_X_OMNI_DELIVERY_ID="deliv-nul-ent",
        )
        assert r_wh_nul.status_code == 400

        # 4) GenericRestConnector.test_connection con respuesta 200 HTML no-JSON -> controlado (success=False, 200)
        class _HtmlResp:
            status_code = 200

            def raise_for_status(self):
                return None

            def json(self):
                raise json.JSONDecodeError("Expecting value", "<html>ok</html>", 0)

        monkeypatch.setattr(httpx, "get", lambda url, **kw: _HtmlResp())
        from apps.core.models import Roles, UsuarioRoles

        rol_adm, _ = Roles.objects.get_or_create(
            id_empresa=empresa_a, nombre_rol="Administrador", defaults={"activo": True}
        )
        UsuarioRoles.objects.get_or_create(id_usuario=client_a.handler._force_user, id_rol=rol_adm)
        r_test = client_a.post(f"/api/integration-hub/instancias/{inst.pk}/test/", {}, format="json")
        assert r_test.status_code == 200
        assert r_test.data["success"] is False

        # 5) Aislamiento client_b HTTP para instancias (generic_rest) y cutover
        assert client_b.get("/api/integration-hub/instancias/").data["results"] == []
        assert client_b.get(f"/api/integration-hub/instancias/{inst.pk}/").status_code == 404
        assert client_b.post(f"/api/integration-hub/instancias/{inst.pk}/test/", {}, format="json").status_code == 404

        r_cut_b = client_b.get("/api/integration-hub/cutover/")
        assert r_cut_b.status_code == 200
        assert r_cut_b.data["checks"]["conectores"]["saludable"] is False
        assert r_cut_b.data["checks"]["conectores"]["activos"] == 0

        # Cobertura adicional: WebhookEntranteEvento __str__/clean NUL y params GET/POST en GenericRestConnector
        from django.core.exceptions import ValidationError as DjangoValidationError

        wh_obj = WebhookEntranteEvento(
            id_empresa=empresa_a,
            id_instancia=inst,
            delivery_id="d-1",
            tipo_evento="ev.test",
            entidad_tipo="a\x00b",
            payload={"nested": "x\x00y"},
        )
        assert "ev.test" in str(wh_obj)
        with pytest.raises(DjangoValidationError):
            wh_obj.clean()

        conn = GenericRestConnector(inst)
        monkeypatch.setattr(
            httpx,
            "get",
            lambda url, **kw: type("_R", (), {"raise_for_status": lambda s: None, "json": lambda s: {"ok": True}})(),
        )
        monkeypatch.setattr(
            httpx,
            "request",
            lambda m, url, **kw: type(
                "_R2", (), {"raise_for_status": lambda s: None, "json": lambda s: {"ok": True}}
            )(),
        )
        assert conn._request("/p", method="GET", params={"q": "1"}) == {"ok": True}
        assert conn._request("/p", method="POST", json_body={"a": 1}, params={"q": "1"}) == {"ok": True}
