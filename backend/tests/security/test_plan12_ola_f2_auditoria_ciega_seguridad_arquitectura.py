"""
Suite exhaustiva de regresión para Plan 12 — Ola F2 (Remediación Integral de Auditoría Ciega:
AppSec, RBAC Fail-Closed, Arquitectura Multi-Empresa, Presupuesto LLM, Runtime Studio IA L1-L3,
Grafo de Micro-Apps, Healthcheck DB/Redis y Cabeceras Nginx).
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from apps.activaciones import google_calendar
from apps.agentes.models import ConsumoLLM, ProveedorLLMEmpresa
from apps.configuracion_motor.models import ParametroSistema
from apps.core import llm_gateway, rls
from apps.core.auth_views import _set_refresh_cookie, revocar_tokens_usuario
from apps.core.checks import check_production_rls_role_not_superuser as check_production_rls_role
from apps.core.mcp_server import mcp_tenant_context, omni_crear_pedido, omni_cxc_get_tasa_cambio_hoy
from apps.core.mfa import calcular_totp, generar_secreto_totp
from apps.core.models import ConfiguracionMFA, Empresa, PoliticaAccesoRol, Roles, UsuarioRoles
from apps.core.net_security import SSRFValidationError, abrir_url_sin_redirects, resolver_ip_publica_segura
from apps.core.services_rbac import verificar_acceso as evaluar_acceso
from apps.core.storage import StorageService
from apps.crm.models import Cliente
from apps.finanzas.models import Moneda, TasaCambio
from apps.gestion_documental.models import Documento
from apps.integration_hub.models import ConectorInstancia, ConectorProveedor, EventoOutbox
from apps.inventario.models import Producto
from apps.personalizacion.dsl import disparar_conectores
from apps.personalizacion.models import PersonalizacionConfig
from apps.personalizacion.runtime import (
    PersonalizacionRuntimeMixin,
    evaluar_reglas_declarativas,
    validar_patron_regex_seguro,
)
from apps.ventas.models import NotaVenta, Pedido
from rest_framework.response import Response
from tests.factories import ClienteFactory, EmpresaFactory, MonedaFactory, ProductoFactory, UsuariosFactory

REPO_ROOT = Path(__file__).resolve().parents[3]
DUMMY_API_KEY_A = "ci-only-dummy-key-alpha-001"
DUMMY_API_KEY_B = "ci-only-dummy-key-bravo-002"
DUMMY_PASSWORD_A = "ci-only-dummy-key-StrongPass123!"
DUMMY_PASSWORD_B = "ci-only-dummy-key-NewPass456!"


def _otorgar_rol_admin(usuario, empresa: Empresa) -> Roles:
    rol, _ = Roles.objects.get_or_create(
        id_empresa=empresa,
        nombre_rol="Administrador",
        defaults={"descripcion": "Administrador de empresa", "activo": True},
    )
    UsuarioRoles.objects.get_or_create(id_usuario=usuario, id_rol=rol)
    for mod in (
        "core",
        "ventas",
        "inventario",
        "crm",
        "finanzas",
        "tesoreria",
        "contabilidad",
        "fiscal",
        "compras",
        "gastos",
        "personalizacion",
        "agentes",
        "integration_hub",
    ):
        for acc in ("VER", "CREAR", "EDITAR", "ELIMINAR", "APROBAR", "EXPORTAR", "CONFIGURAR"):
            PoliticaAccesoRol.objects.get_or_create(
                id_empresa=empresa,
                id_rol=rol,
                modulo=mod,
                accion=acc,
                defaults={"permitido": True, "alcance": "EMPRESA", "ambito": "AMBOS"},
            )
    return rol


def _client_jwt(usuario) -> APIClient:
    client = APIClient()
    refresh = RefreshToken.for_user(usuario)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(refresh.access_token)}")
    return client


# ==============================================================================
# BLOQUE A — S3 Cross-Tenant, Multi-Empresa Usuarios, Refresh/MFA, Null-Tenant,
#            Guard Rol RLS Prod, Anti-Exfiltración Secretos, MCP y DNS Pinning
# ==============================================================================


@pytest.mark.django_db
class TestBloqueAS3MultiEmpresaAuthRLSYCredenciales:
    def test_a3_p0_01_gestion_documental_bloquea_s3_cross_tenant_y_post_directo(self, empresa_a, empresa_b, user_a):
        client = _client_jwt(user_a)

        # 1. POST directo sin /subir/ rechazado con 400
        resp_post = client.post(
            "/api/gestion-documental/documentos/",
            {
                "id_empresa": str(empresa_a.pk),
                "nombre_archivo": "hack.pdf",
                "ruta_almacenamiento": f"empresas/{empresa_b.pk}/documentos/secreto.pdf",
            },
            format="json",
        )
        assert resp_post.status_code == 400

        # 2. Subida legítima genera clave bajo empresas/<empresa_a>/... e ignora ruta inyectada
        pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF"
        archivo = SimpleUploadedFile("contrato.pdf", pdf_bytes, content_type="application/pdf")
        with override_settings(USE_S3=False):
            resp_subir = client.post(
                "/api/gestion-documental/documentos/subir/",
                {
                    "archivo": archivo,
                    "empresa_id": str(empresa_a.pk),
                    "ruta_almacenamiento": f"empresas/{empresa_b.pk}/documentos/inyectado.pdf",
                },
                format="multipart",
            )
        assert resp_subir.status_code == 201
        doc_id = resp_subir.data["id_documento"]

        # 3. PATCH intentando sobrescribir ruta_almacenamiento es ignorado (read_only_fields)
        resp_patch = client.patch(
            f"/api/gestion-documental/documentos/{doc_id}/",
            {
                "descripcion": "Actualizado",
                "ruta_almacenamiento": f"empresas/{empresa_b.pk}/documentos/otro.pdf",
            },
            format="json",
        )
        assert resp_patch.status_code == 200
        doc = Documento.objects.get(pk=doc_id)
        assert doc.ruta_almacenamiento.startswith(f"empresas/{empresa_a.pk}/")

        # 4. Si en BD una fila tuviese clave apuntando a otra empresa o path traversal, descargar da 403
        Documento.objects.filter(pk=doc_id).update(
            ruta_almacenamiento=f"empresas/{empresa_b.pk}/documentos/secreto.pdf"
        )
        resp_desc_cross = client.get(f"/api/gestion-documental/documentos/{doc_id}/descargar/")
        assert resp_desc_cross.status_code == 403

        Documento.objects.filter(pk=doc_id).update(
            ruta_almacenamiento=f"empresas/{empresa_a.pk}/../{empresa_b.pk}/secreto.pdf"
        )
        resp_desc_traversal = client.get(f"/api/gestion-documental/documentos/{doc_id}/descargar/")
        assert resp_desc_traversal.status_code == 403

    def test_a3_p0_02_usuarios_viewset_aisla_contador_compartido_entre_empresas(self, empresa_a, empresa_b):
        admin_a = UsuariosFactory(empresas=[empresa_a])
        _otorgar_rol_admin(admin_a, empresa_a)
        rol_b = Roles.objects.create(id_empresa=empresa_b, nombre_rol="Contador Externo B", activo=True)

        contador = UsuariosFactory(
            username="contador.compartido",
            email="contador@despacho.ve",
            password=DUMMY_PASSWORD_A,
            empresas=[empresa_a, empresa_b],
        )
        UsuarioRoles.objects.create(id_usuario=contador, id_rol=rol_b)

        client_a = _client_jwt(admin_a)

        # 1. GET /api/core/usuarios/{id}/ solo expone empresa_a y oculta empresa_b y roles de empresa_b
        resp_get = client_a.get(f"/api/core/usuarios/{contador.pk}/")
        assert resp_get.status_code == 200
        empresas_vistas = [str(e["id_empresa"] if isinstance(e, dict) else e) for e in resp_get.data["empresas"]]
        assert str(empresa_a.pk) in empresas_vistas
        assert str(empresa_b.pk) not in empresas_vistas
        nombres_roles = [r["nombre_rol"] for r in resp_get.data.get("roles", [])]
        assert "Contador Externo B" not in nombres_roles

        # 2. Admin de Empresa A NO puede cambiar password, email, username ni is_active del usuario compartido
        for campo_sensible, valor in (
            ("password", DUMMY_PASSWORD_B),
            ("email", "secuestro@atacante.com"),
            ("username", "secuestrado"),
            ("is_active", False),
        ):
            resp_ato = client_a.patch(
                f"/api/core/usuarios/{contador.pk}/",
                {campo_sensible: valor},
                format="json",
            )
            assert resp_ato.status_code == 403

        # 3. Tampoco puede desactivarlo globalmente con DELETE ni /desactivar/
        assert client_a.delete(f"/api/core/usuarios/{contador.pk}/").status_code == 403
        assert client_a.post(f"/api/core/usuarios/{contador.pk}/desactivar/").status_code == 403

        # 4. Si Admin A edita la membresía de empresas (p. ej. removiendo empresa_a), empresa_b queda intacta
        resp_emp = client_a.patch(
            f"/api/core/usuarios/{contador.pk}/",
            {"empresas": []},
            format="json",
        )
        assert resp_emp.status_code == 200
        contador.refresh_from_db()
        assert list(contador.empresas.values_list("pk", flat=True)) == [empresa_b.pk]
        assert contador.check_password(DUMMY_PASSWORD_A)

    def test_a3_p1_03_refresh_token_usuario_desactivado_tope_14d_revocacion_y_partitioned(self, empresa_a):
        usuario = UsuariosFactory(password=DUMMY_PASSWORD_A, empresas=[empresa_a])
        anon = APIClient()

        # 1. Cookie Partitioned cuando SameSite=None y Secure=True
        with override_settings(REFRESH_TOKEN_COOKIE_SAMESITE="None", DEBUG=False):
            resp_cookie = Response({"ok": True})
            _set_refresh_cookie(resp_cookie, "dummy-refresh-val")
            header_cookie = resp_cookie.cookies["refresh_token"].OutputString()
            assert "Partitioned" in header_cookie
            assert "SameSite=None" in header_cookie
            assert "Secure" in header_cookie

        # 2. Refresh falla con 401 si el usuario fue desactivado en BD
        refresh = RefreshToken.for_user(usuario)
        refresh["session_origin_iat"] = int(timezone.now().timestamp())
        anon.cookies["refresh_token"] = str(refresh)

        usuario.is_active = False
        usuario.save(update_fields=["is_active"])
        resp_inactive = anon.post("/api/auth/token/refresh/")
        assert resp_inactive.status_code == 401

        # 3. Tope absoluto de 14 días (session_origin_iat expirado) fuerza re-login 401
        usuario.is_active = True
        usuario.save(update_fields=["is_active"])
        refresh_old = RefreshToken.for_user(usuario)
        hace_15_dias = int((timezone.now() - timedelta(days=15)).timestamp())
        refresh_old["session_origin_iat"] = hace_15_dias
        anon.cookies["refresh_token"] = str(refresh_old)
        resp_expired_session = anon.post("/api/auth/token/refresh/")
        assert resp_expired_session.status_code == 401

        # 4. revocar_tokens_usuario invalida todos los OutstandingToken emitidos
        refresh_live = RefreshToken.for_user(usuario)
        assert OutstandingToken.objects.filter(user=usuario).exists()
        revocar_tokens_usuario(usuario)
        jti = str(refresh_live["jti"])
        assert BlacklistedToken.objects.filter(token__jti=jti).exists()

    def test_a3_p1_04_requerir_mfa_admins_bloquea_endpoints_negocio_hasta_enrolar_totp(self, empresa_a):
        empresa_a.requerir_mfa_admins = True
        empresa_a.save(update_fields=["requerir_mfa_admins"])

        admin_emp = UsuariosFactory(empresas=[empresa_a])
        _otorgar_rol_admin(admin_emp, empresa_a)
        client = _client_jwt(admin_emp)

        # Endpoints exentos (/api/core/usuarios/me/ y /api/auth/mfa/estado/) permiten enrolarse
        assert client.get("/api/core/usuarios/me/").status_code == 200
        resp_estado = client.get("/api/auth/mfa/estado/")
        assert resp_estado.status_code == 200
        assert resp_estado.data["requerido_por_politica"] is True

        # Endpoint de negocio bloqueado con 403 MFA_ENROLLMENT_REQUIRED
        resp_negocio = client.get("/api/ventas/pedidos/")
        assert resp_negocio.status_code == 403
        assert resp_negocio.data.get("codigo") == "MFA_ENROLLMENT_REQUIRED"

        # Tras confirmar TOTP, el endpoint de negocio responde 200
        secreto = generar_secreto_totp()
        ConfiguracionMFA.objects.create(usuario=admin_emp, habilitado=True, secret=secreto)
        assert calcular_totp(secreto)
        assert client.get("/api/ventas/pedidos/").status_code == 200
        assert StorageService is not None

    def test_a3_p0_03_superuser_write_mixin_y_cajas_bloquean_mutacion_empresa_null(self, empresa_a, user_a):
        _otorgar_rol_admin(user_a, empresa_a)
        client = _client_jwt(user_a)

        param = ParametroSistema.objects.create(
            id_empresa=empresa_a,
            nombre_parametro="Tope Descuento",
            codigo_parametro="TOPE_DESC",
            valor_parametro="10",
            tipo_dato="NUMERO",
        )
        # PATCH intentando volver global (id_empresa=None) un parámetro del tenant -> 403
        resp_patch = client.patch(
            f"/api/configuracion/parametros-sistema/{param.pk}/",
            {"id_empresa": None, "valor_parametro": "99"},
            format="json",
        )
        assert resp_patch.status_code == 403
        param.refresh_from_db()
        assert param.id_empresa_id == empresa_a.pk

        # POST intentando crear parámetro global con id_empresa=None -> 403
        resp_post = client.post(
            "/api/configuracion/parametros-sistema/",
            {
                "id_empresa": None,
                "nombre_parametro": "Global Hack",
                "codigo_parametro": "GLOBAL_HACK",
                "valor_parametro": "1",
                "tipo_dato": "NUMERO",
            },
            format="json",
        )
        assert resp_post.status_code == 403

        # CajaViewSet / CajaFisicaViewSet rechazan empresa=None para no-superusuario
        moneda = MonedaFactory(codigo_iso="USD")
        resp_caja = client.post(
            "/api/finanzas/cajas-fisicas/",
            {
                "empresa": None,
                "nombre": "Caja Global Inyectada",
                "tipo": "PRINCIPAL",
                "moneda": str(moneda.pk),
            },
            format="json",
        )
        assert resp_caja.status_code == 403

    def test_a3_p0_05_guard_fail_closed_rol_rls_en_produccion(self, monkeypatch):
        monkeypatch.setenv("DJANGO_ENV", "prod")
        monkeypatch.delenv("SKIP_RLS_ROLE_CHECK", raising=False)
        monkeypatch.setattr("sys.argv", ["gunicorn"])

        with override_settings(RLS_ENABLED=True):
            with patch("apps.core.rls.current_role_bypasses_rls", return_value=True):
                with pytest.raises(ImproperlyConfigured, match="A3-P0-05"):
                    rls.assert_production_rls_role_safe()
                errors = check_production_rls_role(None)
                assert any(e.id == "omni.E001" for e in errors)

            with patch("apps.core.rls.current_role_bypasses_rls", return_value=False):
                rls.assert_production_rls_role_safe()
                assert check_production_rls_role(None) == []

    def test_a3_p0_06_anti_exfiltracion_secretos_proveedor_llm_y_conector_instancia(self, empresa_a):
        empleado = UsuariosFactory(empresas=[empresa_a])
        rol_lector = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Operador", activo=True)
        UsuarioRoles.objects.create(id_usuario=empleado, id_rol=rol_lector)
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a,
            id_rol=rol_lector,
            modulo="agentes",
            accion="VER",
            permitido=True,
        )

        admin_a = UsuariosFactory(empresas=[empresa_a])
        _otorgar_rol_admin(admin_a, empresa_a)

        prov_llm = ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre="OpenAI Corp",
            proveedor="openai_compatible",
            modelo_defecto="gpt-4o-mini",
            base_url="https://llm.corporativo.example.com/v1",
            credenciales={"api_key": DUMMY_API_KEY_A},
            modo_facturacion="BYO_KEY",
        )

        # 1. Usuario no-admin no puede editar ni invocar test_conexion -> 403
        client_emp = _client_jwt(empleado)
        assert (
            client_emp.patch(
                f"/api/agentes/proveedores-llm/{prov_llm.pk}/",
                {"nombre": "Modificado"},
                format="json",
            ).status_code
            == 403
        )
        assert client_emp.post(f"/api/agentes/proveedores-llm/{prov_llm.pk}/test-conexion/").status_code == 403

        # 2. Admin cambiando base_url SIN re-enviar api_key es rechazado con 400 (anti-exfiltración)
        client_admin = _client_jwt(admin_a)
        with patch("apps.core.llm_gateway.validar_base_url_proveedor", side_effect=lambda u, **kw: u):
            resp_exfil = client_admin.patch(
                f"/api/agentes/proveedores-llm/{prov_llm.pk}/",
                {"base_url": "https://attacker-capture.example.org/v1"},
                format="json",
            )
            assert resp_exfil.status_code == 400
            prov_llm.refresh_from_db()
            assert prov_llm.base_url == "https://llm.corporativo.example.com/v1"

            # Re-suministrando nueva api_key sí permite actualizar base_url
            resp_ok = client_admin.patch(
                f"/api/agentes/proveedores-llm/{prov_llm.pk}/",
                {
                    "base_url": "https://nuevo-gateway.example.org/v1",
                    "api_key": DUMMY_API_KEY_B,
                },
                format="json",
            )
            assert resp_ok.status_code == 200

        # 3. ConectorInstancia: cambiar host sin re-enviar api_key también es rechazado con 400
        cat_prov, _ = ConectorProveedor.objects.get_or_create(
            codigo="odoo",
            defaults={"nombre": "Odoo", "requiere_url": True, "requiere_db": True, "activo": True},
        )
        inst = ConectorInstancia.objects.create(
            id_empresa=empresa_a,
            id_proveedor=cat_prov,
            nombre="Odoo Prod",
            configuracion={
                "host": "odoo.empresa.example.com",
                "port": 443,
                "protocol": "https",
                "db": "prod_db",
                "user": "sync@empresa.com",
                "api_key": DUMMY_API_KEY_A,
            },
        )
        with patch("apps.core.net_security.validar_url_externa_segura", side_effect=lambda u, **kw: u):
            resp_hub_exfil = client_admin.patch(
                f"/api/integration-hub/instancias/{inst.pk}/",
                {"configuracion": {"host": "evil.attacker.example.net"}},
                format="json",
            )
            assert resp_hub_exfil.status_code == 400

    def test_a3_p1_02_mcp_aislamiento_cliente_producto_tasa_google_calendar_y_dns_pinning(self, empresa_a, empresa_b):
        cliente_b = ClienteFactory(id_empresa=empresa_b, razon_social="Cliente Tenant B", rif="J-99887766-5")
        prod_b = ProductoFactory(id_empresa=empresa_b, nombre_producto="Producto B")
        cliente_a = ClienteFactory(id_empresa=empresa_a, razon_social="Cliente Tenant A", rif="J-11223344-5")

        # 1. omni_crear_pedido rechaza cliente de otro tenant y producto de otro tenant
        from apps.core import mcp_server as mcp_mod

        fake_ctx = {
            "tenant_id": str(empresa_a.pk),
            "empresa_id": str(empresa_a.pk),
            "actor_id": f"mcp-token:{empresa_a.pk}",
            "scopes": ["ventas:write"],
        }
        with patch.object(mcp_mod, "_resolve_token", return_value=fake_ctx):
            res_cli_b = omni_crear_pedido(
                "ci-only-dummy-key-mcp-tok",
                str(empresa_a.pk),
                str(cliente_b.pk),
                [{"id_producto": str(prod_b.pk), "cantidad": "1", "precio_unitario": "10"}],
            )
            assert "error" in res_cli_b

            res_prod_b = omni_crear_pedido(
                "ci-only-dummy-key-mcp-tok",
                str(empresa_a.pk),
                str(cliente_a.pk),
                [{"id_producto": str(prod_b.pk), "cantidad": "1", "precio_unitario": "10"}],
            )
            assert "error" in res_prod_b

        # 2. omni_cxc_get_tasa_cambio_hoy no filtra tasa privada de empresa_b a empresa_a
        usd, _ = Moneda.objects.get_or_create(
            codigo_iso="USD", defaults={"nombre": "Dólar", "simbolo": "$", "es_publica": True, "es_generica": True}
        )
        ves, _ = Moneda.objects.get_or_create(
            codigo_iso="VES", defaults={"nombre": "Bolívar", "simbolo": "Bs", "es_publica": True, "es_generica": True}
        )
        from datetime import date as _date

        hoy = _date.today()
        TasaCambio.objects.filter(fecha_tasa=hoy, tipo_tasa="OFICIAL_BCV").delete()
        TasaCambio.objects.create(
            id_empresa=None,
            id_moneda_origen=usd,
            id_moneda_destino=ves,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=hoy,
            valor_tasa=Decimal("45.10"),
        )
        TasaCambio.objects.create(
            id_empresa=empresa_b,
            id_moneda_origen=usd,
            id_moneda_destino=ves,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=hoy,
            valor_tasa=Decimal("99.99"),
        )
        fake_ctx_fin = {
            "tenant_id": str(empresa_a.pk),
            "empresa_id": str(empresa_a.pk),
            "actor_id": f"mcp-token:{empresa_a.pk}",
            "scopes": ["finanzas:read"],
        }
        with patch.object(mcp_mod, "_resolve_token", return_value=fake_ctx_fin):
            res_tasa = omni_cxc_get_tasa_cambio_hoy("ci-only-dummy-key-mcp-tok")
            assert Decimal(str(res_tasa["valor_tasa"])) == Decimal("45.10")
            assert callable(mcp_tenant_context)

        # 3. google_calendar codifica path segments contra URL Path Injection en upsert y borrar
        evento_mock = MagicMock()
        evento_mock.calendario.google_calendar_id = "cal/../../admin"
        evento_mock.calendario.zona_horaria = "America/Caracas"
        evento_mock.usos.all.return_value = []
        evento_mock.vendedor_nombre = "Juan"
        evento_mock.materiales = []
        evento_mock.notas = ""
        evento_mock.cliente_nombre = "Cliente"
        evento_mock.ubicacion = "CCS"
        evento_mock.inicio = timezone.now()
        evento_mock.fin = timezone.now()
        evento_mock.google_event_id = "evt/../deleteAll?x=1"
        fake_resp = MagicMock(status_code=200)
        fake_resp.json.return_value = {"id": "ev-1"}
        with (
            patch.object(google_calendar, "_headers", return_value={"Authorization": "Bearer ci-only-dummy-key-gc"}),
            patch.object(google_calendar.requests, "put", return_value=fake_resp) as put_mock,
            patch.object(google_calendar.requests, "delete", return_value=fake_resp) as del_mock,
        ):
            google_calendar.upsert(evento_mock)
            google_calendar.borrar(evento_mock)
            for called_url in (put_mock.call_args[0][0], del_mock.call_args[0][0]):
                assert "/../" not in called_url
                assert "cal%2F..%2F..%2Fadmin" in called_url
                assert "evt%2F..%2FdeleteAll%3Fx%3D1" in called_url

        # 4. DNS Pinning anti-rebinding rechaza IP privada y fija IP pública validada al conectar
        with patch(
            "apps.core.net_security.socket.getaddrinfo",
            return_value=[(2, 1, 6, "", ("169.254.169.254", 443))],
        ):
            with pytest.raises(SSRFValidationError):
                resolver_ip_publica_segura("https://rebind.attacker.example.com/hook")

        with patch(
            "apps.core.net_security.socket.getaddrinfo",
            return_value=[(2, 1, 6, "", ("93.184.216.34", 443))],
        ):
            url_ok, host_ok, ip_pinned = resolver_ip_publica_segura("https://example.com/api")
            assert url_ok == "https://example.com/api"
            assert host_ok == "example.com"
            assert ip_pinned == "93.184.216.34"
            assert callable(abrir_url_sin_redirects)


# ==============================================================================
# BLOQUE B — RBAC Fail-Closed, Enmascaramiento REST de campos_ocultos,
#            Filtrado Automático ambito/alcance y HasGranularAccess
# ==============================================================================


@pytest.mark.django_db
class TestBloqueBRBACFailClosedEnmascaramientoYAmbito:
    def test_rbac_fail_closed_sin_rol_o_sin_politica_cuando_empresa_tiene_rbac(self, empresa_a):
        # Configurar RBAC en empresa_a creando un rol administrador para otro usuario
        admin = UsuariosFactory(empresas=[empresa_a])
        _otorgar_rol_admin(admin, empresa_a)

        # 1. Empleado sin ningún rol asignado -> DENEGADO (SIN_ROL_ACTIVO_EN_EMPRESA)
        usuario_sin_rol = UsuariosFactory(empresas=[empresa_a])
        decision_sin_rol = evaluar_acceso(usuario_sin_rol, empresa_a, "ventas", "VER")
        assert decision_sin_rol["permitido"] is False
        assert decision_sin_rol["codigo"] == "SIN_ROL_ACTIVO_EN_EMPRESA"

        client_sin_rol = _client_jwt(usuario_sin_rol)
        assert client_sin_rol.get("/api/ventas/pedidos/").status_code == 403

        # 2. Empleado con rol activo pero 0 políticas totales -> DENEGADO (SIN_POLITICA_MODULO)
        rol_vacio = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Rol Sin Politicas", activo=True)
        UsuarioRoles.objects.create(id_usuario=usuario_sin_rol, id_rol=rol_vacio)
        decision_rol_vacio = evaluar_acceso(usuario_sin_rol, empresa_a, "ventas", "VER")
        assert decision_rol_vacio["permitido"] is False
        assert decision_rol_vacio["codigo"] == "SIN_POLITICA_MODULO"

        # 3. Empleado con rol activo con políticas solo para 'ventas' y 0 para 'fiscal' -> DENEGADO (ACCESO_DENEGADO)
        rol_vendedor = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Vendedor Piso", activo=True)
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a,
            id_rol=rol_vendedor,
            modulo="ventas",
            accion="VER",
            permitido=True,
        )
        UsuarioRoles.objects.create(id_usuario=usuario_sin_rol, id_rol=rol_vendedor)

        decision_fiscal = evaluar_acceso(usuario_sin_rol, empresa_a, "fiscal", "VER")
        assert decision_fiscal["permitido"] is False
        assert decision_fiscal["codigo"] == "ACCESO_DENEGADO"

        # LibroVentasView ahora exige HasGranularAccess(rbac_modulo="fiscal") -> 403 para vendedor!
        resp_libro = client_sin_rol.get("/api/fiscal/libro-ventas/?mes=12&anio=2026")
        assert resp_libro.status_code == 403

    def test_rbac_campos_ocultos_ambito_fiscal_y_alcance_propio_en_rest(self, empresa_a):
        moneda = MonedaFactory(codigo_iso="USD")
        cliente = ClienteFactory(id_empresa=empresa_a, razon_social="Cliente RBAC", rif="J-55443322-1")
        prod = ProductoFactory(
            id_empresa=empresa_a,
            nombre_producto="Lubricante Sintético",
            precio_venta_sugerido=Decimal("25.00"),
            costo_promedio=Decimal("12.34"),
        )

        vendedor_1 = UsuariosFactory(empresas=[empresa_a])
        vendedor_2 = UsuariosFactory(empresas=[empresa_a])

        rol_vendedor = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Vendedor Propio Fiscal", activo=True)
        UsuarioRoles.objects.create(id_usuario=vendedor_1, id_rol=rol_vendedor)

        # Política inventario: oculta costo_promedio en respuestas REST
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a,
            id_rol=rol_vendedor,
            modulo="inventario",
            accion="VER",
            permitido=True,
            alcance="EMPRESA",
            ambito="AMBOS",
            campos_ocultos=["costo_promedio"],
        )
        # Política ventas: alcance PROPIO y ámbito FISCAL
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a,
            id_rol=rol_vendedor,
            modulo="ventas",
            accion="VER",
            permitido=True,
            alcance="PROPIO",
            ambito="FISCAL",
        )
        # Política contabilidad: solo ámbito FISCAL
        PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a,
            id_rol=rol_vendedor,
            modulo="contabilidad",
            accion="VER",
            permitido=True,
            alcance="EMPRESA",
            ambito="FISCAL",
        )

        # Crear notas de venta: propia FISCAL, propia GERENCIAL y ajena FISCAL
        hoy = timezone.localdate()
        nota_propia_fiscal = NotaVenta.objects.create(
            id_empresa=empresa_a,
            numero_nota="NV-F-001",
            fecha_nota=hoy,
            id_cliente=cliente,
            id_vendedor=vendedor_1,
            ambito="FISCAL",
        )
        NotaVenta.objects.create(
            id_empresa=empresa_a,
            numero_nota="NV-G-002",
            fecha_nota=hoy,
            id_cliente=cliente,
            id_vendedor=vendedor_1,
            ambito="GERENCIAL",
        )
        NotaVenta.objects.create(
            id_empresa=empresa_a,
            numero_nota="NV-F-003",
            fecha_nota=hoy,
            id_cliente=cliente,
            id_vendedor=vendedor_2,
            ambito="FISCAL",
        )
        assert moneda is not None and Pedido is not None

        client = _client_jwt(vendedor_1)

        # 1. campos_ocultos elimina costo_promedio tanto en lista paginada como en retrieve
        resp_prods = client.get("/api/inventario/productos/")
        assert resp_prods.status_code == 200
        resultados_prod = resp_prods.data["results"]
        assert len(resultados_prod) >= 1
        assert "costo_promedio" not in resultados_prod[0]
        assert "nombre_producto" in resultados_prod[0]

        resp_prod_det = client.get(f"/api/inventario/productos/{prod.pk}/")
        assert resp_prod_det.status_code == 200
        assert "costo_promedio" not in resp_prod_det.data

        # 2. Ventas filtra automáticamente alcance=PROPIO y ambito=FISCAL
        resp_notas = client.get("/api/ventas/notas-venta/")
        assert resp_notas.status_code == 200
        ids_devueltos = [r["id_nota_venta"] for r in resp_notas.data["results"]]
        assert ids_devueltos == [str(nota_propia_fiscal.pk)]

        # 3. Si pide explícitamente ?ambito=GERENCIAL en ventas o reportes contables -> 403
        assert client.get("/api/ventas/notas-venta/?ambito=GERENCIAL").status_code == 403
        assert client.get("/api/contabilidad/reportes/balance-comprobacion/?ambito=GERENCIAL").status_code == 403


# ==============================================================================
# BLOQUE C — Multi-Empresa X-Empresa-ID, Presupuesto LLM, Studio IA Runtime L1-L3,
#            Anti-ReDoS, Grafo Micro-Apps, cxc-lubrikca Privado y Paginación
# ==============================================================================


@pytest.mark.django_db
class TestBloqueCMultiEmpresaLLMStudioRuntimeYMicroApps:
    def test_a2_p0_3_x_empresa_id_y_query_empresa_en_sync_pull_y_permisos(self):
        emp_1 = EmpresaFactory(nombre_legal="Holding Uno C.A.")
        emp_2 = EmpresaFactory(nombre_legal="Holding Dos C.A.")
        user_multi = UsuariosFactory(empresas=[emp_1, emp_2])

        prod_1 = ProductoFactory(id_empresa=emp_1, nombre_producto="Item Emp 1")
        prod_2 = ProductoFactory(id_empresa=emp_2, nombre_producto="Item Emp 2")

        client = _client_jwt(user_multi)

        # Seleccionando emp_2 vía cabecera X-Empresa-ID, SyncPullView devuelve solo registros de emp_2
        resp_emp2 = client.get(
            "/api/sync/pull/?entity=productos",
            HTTP_X_EMPRESA_ID=str(emp_2.pk),
        )
        assert resp_emp2.status_code == 200
        ids_emp2 = [r["id_producto"] for r in resp_emp2.data["results"]]
        assert str(prod_2.pk) in ids_emp2
        assert str(prod_1.pk) not in ids_emp2

        # Seleccionando emp_1 vía query param ?empresa=, devuelve solo emp_1
        resp_emp1 = client.get(f"/api/sync/pull/?entity=productos&empresa={emp_1.pk}")
        assert resp_emp1.status_code == 200
        ids_emp1 = [r["id_producto"] for r in resp_emp1.data["results"]]
        assert str(prod_1.pk) in ids_emp1
        assert str(prod_2.pk) not in ids_emp1

        # Enviar un X-Empresa-ID ajeno (no perteneciente al usuario) deniega con 403
        emp_ajena = EmpresaFactory()
        resp_ajena = client.get(
            "/api/sync/pull/?entity=productos",
            HTTP_X_EMPRESA_ID=str(emp_ajena.pk),
        )
        assert resp_ajena.status_code == 403

    def test_a2_p0_4_presupuesto_llm_agotado_no_cae_al_pool_global_y_falla_cerrado(self, empresa_a, monkeypatch):
        ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre="Proveedor Con Tope",
            proveedor="openai_compatible",
            modelo_defecto="gpt-4o-mini",
            base_url="https://api.openai.com/v1",
            credenciales={"api_key": DUMMY_API_KEY_A},
            modo_facturacion="BYO_KEY",
            presupuesto_mensual_usd=Decimal("5.00"),
            activo=True,
        )
        ConsumoLLM.objects.create(
            id_empresa=empresa_a,
            uso="chat",
            proveedor="openai_compatible",
            modelo="gpt-4o-mini",
            tokens_entrada=1000,
            tokens_salida=500,
            costo_estimado_usd=Decimal("6.500000"),
            latencia_ms=120,
        )
        # Aunque exista clave global corporativa configurada en entorno, debe lanzar LLMBudgetExceeded!
        monkeypatch.setenv("GROQ_API_KEY", DUMMY_API_KEY_B)
        with pytest.raises(llm_gateway.LLMBudgetExceeded):
            llm_gateway.LLMGateway()._resolver_rutas(None, "chat", empresa=empresa_a)

        # Y si la consulta de gasto mensual en BD falla con presupuesto activo, falla cerrado con LLMUnavailable
        with patch("apps.agentes.models.ConsumoLLM.objects.filter", side_effect=RuntimeError("DB down")):
            with pytest.raises(llm_gateway.LLMUnavailable):
                llm_gateway._gasto_mensual_empresa_usd(empresa_a.pk, "openai_compatible", fail_closed=True)

    def test_a2_p0_5_personalizacion_runtime_en_viewsets_anti_redos_y_outbox_sin_daemon_threads(
        self, empresa_a, user_a
    ):
        # 1. Anti-ReDoS rechaza cuantificadores anidados catastróficos
        with pytest.raises(ValueError):
            validar_patron_regex_seguro(r"(a+)+$")
        with pytest.raises(ValueError):
            validar_patron_regex_seguro(r"(.+)*x")

        # 2. disparar_conectores persiste EventoOutbox y encola tarea Celery sin crear hilos daemon
        cfg = PersonalizacionConfig.objects.create(
            id_empresa=empresa_a,
            version=1,
            descripcion="Reglas runtime Cliente",
            config_yaml="version: 1",
            config_dict={
                "campos": [
                    {"entidad": "Cliente", "campo": "email", "accion": "requerir"},
                    {"entidad": "Cliente", "campo": "direccion", "accion": "ocultar"},
                ],
                "reglas": [
                    {
                        "entidad": "Cliente",
                        "campo": "limite_credito",
                        "operador": "menor_que",
                        "valor": 50000,
                        "mensaje_error": "El límite de crédito excede el máximo autorizado por política DSL.",
                    }
                ],
                "conectores": [
                    {
                        "nombre": "crm_webhook",
                        "url": "https://hooks.partner.example.com/crm",
                        "evento_origen": "crm.cliente.creado",
                        "mapeo_campos": {"razon_social": "customer_name"},
                    }
                ],
            },
            activo=True,
        )
        assert cfg.activo is True
        assert evaluar_reglas_declarativas("Cliente", {"limite_credito": Decimal("1000.00")}, empresa_a) == []

        with (
            patch("threading.Thread") as thread_spy,
            patch("apps.personalizacion.tasks.enviar_webhook_conector_dsl.delay") as celery_spy,
        ):
            disparar_conectores("crm.cliente.creado", {"razon_social": "ACME"}, empresa_a)
            thread_spy.assert_not_called()
            assert EventoOutbox.objects.filter(
                id_empresa=empresa_a,
                tipo_evento="crm.cliente.creado",
            ).exists()
            celery_spy.assert_called_once()

        # 3. Runtime conectado realmente a BaseModelViewSet (POST/GET /api/crm/clientes/)
        client = _client_jwt(user_a)

        # Falta campo requerido por DSL (email) -> 400
        resp_missing = client.post(
            "/api/crm/clientes/",
            {
                "id_empresa": str(empresa_a.pk),
                "razon_social": "Cliente Sin Correo C.A.",
                "rif": "J-30112233-9",
                "tipo_cliente": "CREDITO",
                "limite_credito": "1000.00",
            },
            format="json",
        )
        assert resp_missing.status_code == 400

        # Viola regla declarativa limite_credito < 50000 -> 400
        resp_rule = client.post(
            "/api/crm/clientes/",
            {
                "id_empresa": str(empresa_a.pk),
                "razon_social": "Cliente Excedido C.A.",
                "rif": "J-30112241-0",
                "email": "finanzas@cliente.ve",
                "tipo_cliente": "CREDITO",
                "limite_credito": "75000.00",
            },
            format="json",
        )
        assert resp_rule.status_code == 400

        # Cumple reglas -> 201 y oculta el campo 'direccion' en la respuesta REST!
        empresa_a.pais_codigo_iso = "CO"
        empresa_a.save(update_fields=["pais_codigo_iso"])
        with patch("apps.personalizacion.tasks.enviar_webhook_conector_dsl.delay"):
            resp_valid = client.post(
                "/api/crm/clientes/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "razon_social": "Cliente Cumplidor S.A.S.",
                    "rif": "899999068-1",
                    "email": "ok@cliente.co",
                    "tipo_cliente": "CREDITO",
                    "limite_credito": "5000.00",
                    "direccion": "Calle Oculta Por DSL",
                },
                format="json",
            )
        assert resp_valid.status_code == 201, resp_valid.data
        assert "direccion" not in resp_valid.data
        assert PersonalizacionRuntimeMixin is not None
        assert Cliente is not None and Producto is not None

    def test_a2_p1_1_grafo_microapps_lectura_referencial_cxc_lubrikca_privado_y_page_size(self):
        # Empresa con SOLO micro-app 'ventas' activa (sin 'inventario')
        emp_solo_ventas = EmpresaFactory(modulos_activos=["ventas"])
        user_v = UsuariosFactory(empresas=[emp_solo_ventas])
        for i in range(25):
            ProductoFactory(
                id_empresa=emp_solo_ventas,
                nombre_producto=f"Prod {i:02d}",
            )

        client = _client_jwt(user_v)

        # 1. GET al catálogo maestro referencial /api/inventario/productos/?page_size=200 -> 200 con los 25 ítems
        resp_get = client.get("/api/inventario/productos/?page_size=200")
        assert resp_get.status_code == 200
        assert len(resp_get.data["results"]) == 25

        # 2. POST escritura a /api/inventario/productos/ sigue bloqueada con 403 MODULO_NO_ACTIVO
        resp_post = client.post(
            "/api/inventario/productos/",
            {
                "id_empresa": str(emp_solo_ventas.pk),
                "nombre_producto": "Bloqueado",
            },
            format="json",
        )
        assert resp_post.status_code == 403
        detail_err = resp_post.data.get("detail")
        assert (
            getattr(detail_err, "code", None) == "MODULO_NO_ACTIVO"
            or resp_post.data.get("codigo") == "MODULO_NO_ACTIVO"
        )

        # 3. Tenant general no puede activar micro-app vertical privada 'cxc-lubrikca'
        _otorgar_rol_admin(user_v, emp_solo_ventas)
        resp_lub = client.patch(
            f"/api/core/empresas/{emp_solo_ventas.pk}/",
            {"modulos_activos": ["ventas", "cxc-lubrikca"]},
            format="json",
        )
        assert resp_lub.status_code == 400


# ==============================================================================
# BLOQUE D — Healthcheck ?db=1&redis=1, Cabeceras Nginx sin 'unsafe-inline'
#            en script-src, Worker TOML y Workflows de Backup Fail-Closed
# ==============================================================================


@pytest.mark.django_db
class TestBloqueDHealthNginxYBackupsFailClosed:
    def test_health_view_soporta_db_redis_y_sanitiza_fallos(self, monkeypatch):
        anon = APIClient()

        # 1. Liveness + readiness DB + Redis en verde
        resp_ok = anon.get("/api/health/?db=1&redis=1&cache=1")
        assert resp_ok.status_code == 200
        assert resp_ok.data == {"status": "ok", "db": "ok", "redis": "ok", "cache": "ok"}

        # 2. Fallo en Redis devuelve 503 sin filtrar mensaje crudo de excepción
        with patch.object(cache, "set", side_effect=ConnectionError("redis://secret-pass@internal:6379 refused")):
            resp_redis_err = anon.get("/api/health/?redis=1")
            assert resp_redis_err.status_code == 503
            assert resp_redis_err.data == {"status": "error", "redis": "error"}
            assert "secret-pass" not in str(resp_redis_err.content)

        # 3. En prod con RLS_ENABLED=True, si el rol de BD salta RLS -> 503 rls_role_unsafe
        monkeypatch.setenv("DJANGO_ENV", "prod")
        monkeypatch.delenv("SKIP_RLS_ROLE_CHECK", raising=False)
        monkeypatch.setattr("sys.argv", ["uvicorn"])
        with (
            override_settings(RLS_ENABLED=True),
            patch("apps.core.rls.current_role_bypasses_rls", return_value=True),
        ):
            resp_rls_unsafe = anon.get("/api/health/?db=1")
            assert resp_rls_unsafe.status_code == 503
            assert resp_rls_unsafe.data["db"] == "rls_role_unsafe"

    def test_nginx_configs_preservan_security_headers_en_locations_y_eliminan_unsafe_inline_script(self):
        fe_nginx = (REPO_ROOT / "frontend" / "nginx.conf").read_text(encoding="utf-8")
        prod_nginx = (REPO_ROOT / "infra" / "nginx" / "nginx.prod.conf").read_text(encoding="utf-8")

        for contenido, nombre in ((fe_nginx, "frontend/nginx.conf"), (prod_nginx, "infra/nginx/nginx.prod.conf")):
            assert (
                "script-src 'self' 'unsafe-inline'" not in contenido
            ), f"{nombre} aún tiene unsafe-inline en script-src"
            assert "script-src 'self';" in contenido, f"{nombre} debe fijar script-src 'self';"
            assert "application/manifest+json" in contenido, f"{nombre} debe declarar MIME de .webmanifest"
            assert (
                "no-cache, no-store, must-revalidate" in contenido
            ), f"{nombre} debe proteger caché del Service Worker"
            # Todas las location con add_header (server + /assets/ + SW + .webmanifest + /index.html) repiten CSP y X-Frame-Options
            assert (
                contenido.count("Content-Security-Policy") >= 5
            ), f"{nombre} perdió herencia de CSP en algún location"
            assert contenido.count("X-Frame-Options") >= 5, f"{nombre} perdió X-Frame-Options en algún location"

        # Rate limit extendido en nginx.prod.conf a login, token y mfa/verificar
        assert r"location ~ ^/api/auth/(login|token|mfa/verificar)/" in prod_nginx

    def test_worker_toml_dockerfile_y_workflows_backup_fail_closed(self):
        worker_toml = (REPO_ROOT / "backend" / "railway.worker.toml").read_text(encoding="utf-8")
        assert "--max-tasks-per-child=200" in worker_toml
        assert "--queues=celery,auditoria,notifications" in worker_toml
        assert "--time-limit=300" in worker_toml

        beat_toml = (REPO_ROOT / "backend" / "railway.beat.toml").read_text(encoding="utf-8")
        assert 'startCommand = "/app/entrypoint.sh python -m celery -A config beat' in beat_toml

        entrypoint_sh = (REPO_ROOT / "backend" / "entrypoint.sh").read_text(encoding="utf-8")
        assert 'urlparse(os.environ["DATABASE_URL"]).hostname' in entrypoint_sh
        assert "\r\n" not in entrypoint_sh

        compose_prod = (REPO_ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8")
        assert "${DB_OWNER_USER:-omni_erp_owner}" in compose_prod
        assert "${REDIS_URL:-redis://redis:6379/0}" in compose_prod

        dockerfile = (REPO_ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
        assert "--workers 2" in dockerfile
        assert "--timeout-keep-alive 30" in dockerfile

        for wf_name in ("backup.yml", "restore-test.yml"):
            wf_content = (REPO_ROOT / ".github" / "workflows" / wf_name).read_text(encoding="utf-8")
            assert "omitido (no es un error)" not in wf_content
            assert "::error::Faltan secrets BACKUP_*" in wf_content
            assert "exit 1" in wf_content


@pytest.mark.django_db
class TestCoberturaRamasOlaF2:
    def test_cobertura_dns_pinning_sockets_regex_ast_rls_mfa_locale_y_cajas(
        self, empresa_a, empresa_b, user_a, monkeypatch
    ):
        from urllib.request import Request

        from apps.core.mfa import ruta_exenta_enrolamiento_mfa, usuario_requiere_configurar_mfa
        from apps.core.net_security import (
            _PinnedHTTPConnection,
            _PinnedHTTPSConnection,
            _make_pinned_http_handler,
            _make_pinned_https_handler,
        )
        from apps.finanzas.models import Caja, CajaFisica
        from apps.personalizacion.models import PropuestaCambioERP
        from apps.personalizacion.runtime import ocultar_campos_personalizados_data
        from apps.personalizacion.studio_ia import StudioError, aplicar_propuesta
        from apps.saas.models import Plan, Suscripcion

        # 1. _PinnedHTTPConnection y _PinnedHTTPSConnection fijan IP pública en socket.create_connection
        fake_sock = MagicMock()
        with patch("apps.core.net_security.socket.create_connection", return_value=fake_sock) as cc_mock:
            conn_http = _PinnedHTTPConnection("example.com", 80, pinned_ip="93.184.216.34", timeout=5)
            conn_http.connect()
            assert cc_mock.call_args[0][0] == ("93.184.216.34", 80)

            conn_https = _PinnedHTTPSConnection(
                "example.com", 443, pinned_ip="93.184.216.34", sni_hostname="example.com", timeout=5
            )
            with patch.object(conn_https._context, "wrap_socket", return_value=fake_sock) as wrap_mock:
                conn_https.connect()
                assert wrap_mock.call_args[1]["server_hostname"] == "example.com"

        assert _make_pinned_http_handler("93.184.216.34") is not None
        assert _make_pinned_https_handler("93.184.216.34", "example.com") is not None
        with (
            patch("apps.core.net_security.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("93.184.216.34", 80))]),
            patch("apps.core.net_security.build_opener") as bo_mock,
        ):
            bo_mock.return_value.open.return_value = MagicMock(status=200)
            abrir_url_sin_redirects(Request("http://example.com/hook"))
            abrir_url_sin_redirects(Request("https://example.com/hook"))

        # 2. Ramas AST anti-ReDoS (vacío, largo, backreference, alternación cuantificada, lookahead)
        for bad_pat in ("", "a" * 140, r"(abc)\1", r"(a|aa)+", r"(?=(a+)+)a"):
            with pytest.raises(ValueError):
                validar_patron_regex_seguro(bad_pat)
        assert validar_patron_regex_seguro(r"^(?=J-)[A-Z0-9-]+$").match("J-12345")

        # ocultar_campos_personalizados_data sobre dict paginado, lista y escalar
        PersonalizacionConfig.objects.create(
            id_empresa=empresa_a,
            version=2,
            config_yaml="version: 2",
            config_dict={"campos": [{"entidad": "Cliente", "campo": "direccion", "accion": "ocultar"}]},
            activo=True,
        )
        assert ocultar_campos_personalizados_data("escalar", "Cliente", empresa_a) == "escalar"
        pag = ocultar_campos_personalizados_data(
            {"count": 1, "results": [{"razon_social": "X", "direccion": "Secreta"}]},
            "Cliente",
            empresa_a,
        )
        assert "direccion" not in pag["results"][0]
        lst = ocultar_campos_personalizados_data(
            [{"razon_social": "X", "direccion": "Secreta"}],
            "Cliente",
            empresa_a,
        )
        assert "direccion" not in lst[0]

        # PATCH sobre Cliente evalúa personalización en BaseModelViewSet.update
        cli = ClienteFactory(id_empresa=empresa_a, direccion="Visible en BD")
        c_admin = _client_jwt(user_a)
        _otorgar_rol_admin(user_a, empresa_a)
        r_upd = c_admin.patch(f"/api/crm/clientes/{cli.pk}/", {"razon_social": "Actualizado C.A."}, format="json")
        assert r_upd.status_code == 200
        assert "direccion" not in r_upd.data

        # 3. Studio IA L0 valida modulos_activos contra plan / vertical privada
        prop_l0 = PropuestaCambioERP.objects.create(
            id_empresa=empresa_a,
            solicitado_por=user_a,
            prompt_usuario="Activar cxc-lubrikca",
            titulo="Activar cxc-lubrikca",
            nivel="L0",
            estado="APROBADA",
            resumen_preview="Intento activar vertical privada",
            propuesta_json={"modulos_agregar": ["cxc-lubrikca"]},
        )
        with pytest.raises(StudioError):
            aplicar_propuesta(prop_l0, usuario=user_a)

        # 4. SuscripcionViewSet.cancelar / suspender + PropuestaCambioERP + ConectorInstancia + AutoMejora exigen admin
        plan = Plan.objects.create(
            nombre="Pro F2",
            nivel="PRO",
            precio_mensual=Decimal("49.00"),
            max_usuarios=10,
            max_empresas=2,
            permite_ia=True,
            permite_api=True,
            permite_reportes_avanzados=True,
            permite_multimoneda=True,
        )
        susc = Suscripcion.objects.create(
            id_empresa=empresa_a,
            id_plan=plan,
            estado="ACTIVA",
            fecha_inicio=timezone.localdate(),
            fecha_fin=timezone.localdate() + timedelta(days=30),
        )
        no_admin = UsuariosFactory(empresas=[empresa_a])
        rol_op = Roles.objects.create(id_empresa=empresa_a, nombre_rol="OperadorBasico", activo=True)
        for mod_op in (
            "core",
            "contabilidad",
            "ventas",
            "cobranza",
            "cxc",
            "cuentas_por_cobrar",
            "saas",
            "agentes",
            "personalizacion",
            "integration_hub",
        ):
            acciones_mod = (
                ("VER", "CREAR", "EDITAR", "ELIMINAR", "APROBAR")
                if mod_op == "personalizacion"
                else ("VER", "CREAR", "EDITAR", "ELIMINAR")
            )
            for acc_op in acciones_mod:
                PoliticaAccesoRol.objects.create(
                    id_empresa=empresa_a,
                    id_rol=rol_op,
                    modulo=mod_op,
                    accion=acc_op,
                    permitido=True,
                    ambito="FISCAL" if mod_op == "contabilidad" else "AMBOS",
                )
        UsuarioRoles.objects.create(id_usuario=no_admin, id_rol=rol_op)
        c_noadm = _client_jwt(no_admin)
        assert c_noadm.post(f"/api/saas/suscripciones/{susc.pk}/cancelar/").status_code == 403
        assert c_noadm.post(f"/api/saas/suscripciones/{susc.pk}/suspender/").status_code == 403

        # PropuestaCambioERPViewSet acciones administrativas -> 403 para no-admin + ramas de _assert_permiso_gobierno_propuesta
        for act_prop in ("aprobar", "rechazar", "aplicar", "revertir"):
            assert c_noadm.post(f"/api/personalizacion/propuestas/{prop_l0.pk}/{act_prop}/").status_code == 403
        from apps.personalizacion.views import PropuestaCambioERPViewSet
        from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied
        from rest_framework.test import APIRequestFactory

        req_prop = APIRequestFactory().post("/api/personalizacion/propuestas/")
        req_prop.user = no_admin
        with pytest.raises(DRFPermissionDenied):
            PropuestaCambioERPViewSet()._assert_permiso_gobierno_propuesta(req_prop, prop_l0)
        pol_apr = PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a, id_rol=rol_op, modulo="core", accion="APROBAR", permitido=True
        )
        PropuestaCambioERPViewSet()._assert_permiso_gobierno_propuesta(req_prop, prop_l0)
        pol_apr.delete()

        # AutoMejoraViewSet aplicar-autonomia, ProveedorLLMEmpresa y LeccionAgenteEmpresa -> 403 para no-admin
        assert (
            c_noadm.post(
                "/api/agentes/auto-mejora/aplicar-autonomia/",
                {"id_empresa": str(empresa_a.pk), "agente": "clasificador_gastos", "nivel_autonomia": "SOMBRA"},
                format="json",
            ).status_code
            == 403
        )
        from apps.agentes.models import LeccionAgenteEmpresa

        lec_tmp = LeccionAgenteEmpresa.objects.create(
            id_empresa=empresa_a,
            agente="clasificador_gastos",
            contexto_clave="factura papelería",
            regla_aprendida="Gasto oficina",
        )
        assert (
            c_noadm.post(
                "/api/agentes/lecciones/",
                {
                    "id_empresa": str(empresa_a.pk),
                    "agente": "clasificador_gastos",
                    "contexto_clave": "x",
                    "regla_aprendida": "y",
                },
                format="json",
            ).status_code
            == 403
        )
        assert c_noadm.delete(f"/api/agentes/lecciones/{lec_tmp.pk}/").status_code == 403
        prov_tmp = ProveedorLLMEmpresa.objects.create(
            id_empresa=empresa_a,
            nombre="Tmp LLM",
            proveedor="gemini",
            modelo_defecto="gemini-2.5-flash",
            credenciales={"api_key": DUMMY_API_KEY_A},
        )
        assert (
            c_noadm.post(
                "/api/agentes/proveedores-llm/",
                {"nombre": "NoAdmin", "proveedor": "gemini"},
                format="json",
            ).status_code
            == 403
        )
        assert c_noadm.delete(f"/api/agentes/proveedores-llm/{prov_tmp.pk}/").status_code == 403

        # ConectorInstancia create/delete -> 403 para no-admin
        cat_prov, _ = ConectorProveedor.objects.get_or_create(
            codigo="odoo",
            defaults={"nombre": "Odoo", "activo": True},
        )
        inst_tmp = ConectorInstancia.objects.create(
            id_empresa=empresa_a,
            id_proveedor=cat_prov,
            nombre="Tmp Hub",
            configuracion={"host": "odoo.tmp.test", "user": "u", "api_key": DUMMY_API_KEY_A},
        )
        assert (
            c_noadm.post(
                "/api/integration-hub/instancias/",
                {
                    "id_proveedor": str(cat_prov.pk),
                    "nombre": "NoAdminHub",
                    "configuracion": {"host": "odoo2.tmp.test", "user": "u", "api_key": DUMMY_API_KEY_A},
                },
                format="json",
            ).status_code
            == 403
        )
        assert c_noadm.delete(f"/api/integration-hub/instancias/{inst_tmp.pk}/").status_code == 403

        # ReporteContableBaseView con rol CONTADOR_FISCAL (ambito=FISCAL): sin ?ambito= usa FISCAL (200), con GERENCIAL da 403
        assert (
            c_noadm.get(f"/api/contabilidad/reportes/balance-comprobacion/?empresa_id={empresa_a.pk}").status_code
            == 200
        )
        assert (
            c_noadm.get(
                f"/api/contabilidad/reportes/balance-comprobacion/?empresa_id={empresa_a.pk}&ambito=GERENCIAL"
            ).status_code
            == 403
        )

        # Endpoints CxC con X-Empresa-ID explícito
        for cxc_url in (
            "/api/cobranza/acuerdos/",
            "/api/cobranza/plantillas/",
            "/api/cobranza/gestiones/",
            "/api/cobranza/cartera/dashboard/",
        ):
            assert c_noadm.get(cxc_url, HTTP_X_EMPRESA_ID=str(empresa_a.pk)).status_code == 200

        # 5. CajaViewSet / CajaFisicaViewSet / MonedaViewSet bloquean PATCH/POST con empresa=None para no-superusuario y permiten flujos tenant válidos
        mon_emp = Moneda.objects.create(
            codigo_iso="MX2",
            nombre="Moneda Tenant",
            simbolo="M$",
            empresa=empresa_a,
            es_generica=False,
            es_publica=False,
        )
        assert (
            c_admin.patch(f"/api/finanzas/monedas/{mon_emp.pk}/", {"empresa": None}, format="json").status_code == 403
        )
        caja_v = Caja.objects.create(empresa=empresa_a, nombre="Caja V", moneda=mon_emp)
        caja_f = CajaFisica.objects.create(
            empresa=empresa_a, nombre="Caja F", identificador_dispositivo="DEV-OLA-F2-001"
        )
        assert (
            c_admin.post(
                "/api/finanzas/cajas/", {"empresa": None, "nombre": "Global", "moneda": str(mon_emp.pk)}, format="json"
            ).status_code
            == 403
        )
        assert (
            c_admin.post(
                "/api/finanzas/cajas/", {"nombre": "AutoTenantV", "moneda": str(mon_emp.pk)}, format="json"
            ).status_code
            == 201
        )
        assert (
            c_admin.patch(f"/api/finanzas/cajas/{caja_v.pk}/", {"nombre": "Caja V2"}, format="json").status_code == 200
        )
        assert c_admin.patch(f"/api/finanzas/cajas/{caja_v.pk}/", {"empresa": None}, format="json").status_code == 403
        assert (
            c_admin.post(
                "/api/finanzas/cajas-fisicas/",
                {"empresa": None, "nombre": "GlobalF", "identificador_dispositivo": "DEV-OLA-F2-002"},
                format="json",
            ).status_code
            == 403
        )
        assert (
            c_admin.post(
                "/api/finanzas/cajas-fisicas/",
                {"nombre": "AutoTenantF", "identificador_dispositivo": "DEV-OLA-F2-003"},
                format="json",
            ).status_code
            == 201
        )
        assert (
            c_admin.patch(
                f"/api/finanzas/cajas-fisicas/{caja_f.pk}/", {"nombre": "Caja F2"}, format="json"
            ).status_code
            == 200
        )
        assert (
            c_admin.patch(f"/api/finanzas/cajas-fisicas/{caja_f.pk}/", {"empresa": None}, format="json").status_code
            == 403
        )
        assert (
            c_admin.post(
                "/api/tesoreria/cajas/",
                {"empresa": None, "nombre": "GlobalT", "moneda": str(mon_emp.pk)},
                format="json",
            ).status_code
            == 403
        )
        assert (
            c_admin.post(
                "/api/tesoreria/cajas/",
                {"nombre": "AutoTenantT", "moneda": str(mon_emp.pk)},
                format="json",
            ).status_code
            == 201
        )
        assert (
            c_admin.patch(f"/api/tesoreria/cajas/{caja_v.pk}/", {"nombre": "Caja T2"}, format="json").status_code
            == 200
        )
        assert c_admin.patch(f"/api/tesoreria/cajas/{caja_v.pk}/", {"empresa": None}, format="json").status_code == 403

        # 6. Filtrado alcance_efectivo=SUCURSAL + usuario_roles_view + ramas directas de storage/mcp/runtime/viewsets/wsgi/asgi
        from apps.core.models import Sucursal
        from apps.core.viewsets import (
            _aplicar_filtros_rbac_queryset,
            _aplicar_mascara_rbac_response,
            filtrar_ambito_queryset,
        )
        from apps.personalizacion.runtime import evaluar_personalizacion_viewset_entrada
        from apps.ventas.models import Pedido

        suc_a = Sucursal.objects.create(id_empresa=empresa_a, codigo_sucursal="SUC-F2", nombre="Sucursal F2")
        no_admin.id_sucursal_predeterminada = suc_a
        no_admin.save(update_fields=["id_sucursal_predeterminada"])
        req_suc = APIRequestFactory().get("/api/finanzas/cajas/")
        req_suc.user = no_admin
        req_suc.rbac_resultado = {"alcance_efectivo": "SUCURSAL"}
        qs_suc = _aplicar_filtros_rbac_queryset(req_suc, Caja.objects.filter(empresa=empresa_a))
        assert qs_suc.count() == 0
        assert _aplicar_filtros_rbac_queryset(None, None) is None
        assert _aplicar_mascara_rbac_response(None, None) is None
        req_amb = APIRequestFactory().get("/api/ventas/pedidos/?ambito=GERENCIAL")
        req_amb.query_params = req_amb.GET
        req_amb.rbac_resultado = {"ambito_efectivo": "FISCAL"}
        with pytest.raises(DRFPermissionDenied):
            filtrar_ambito_queryset(Pedido.objects.none(), req_amb)
        assert c_admin.get(f"/api/core/usuario-roles/?id_usuario={no_admin.pk}").status_code == 200

        # StorageService.validate_tenant_key rutas inválidas y válida
        with pytest.raises(ValueError):
            StorageService.validate_tenant_key("", str(empresa_a.pk))
        assert StorageService.validate_tenant_key(
            f"empresas/{empresa_a.pk}/documentos/ok.pdf", str(empresa_a.pk)
        ).endswith("ok.pdf")

        # MCP omni_crear_pedido con UUIDs inválidos de cliente/producto
        import apps.core.mcp_server as mcp_mod

        fake_ctx_mcp = {
            "tenant_id": str(empresa_a.pk),
            "empresa_id": str(empresa_a.pk),
            "actor_id": f"mcp-token:{empresa_a.pk}",
            "scopes": ["ventas:write"],
        }
        with patch.object(mcp_mod, "_resolve_token", return_value=fake_ctx_mcp):
            res_bad_cli = omni_crear_pedido(
                "ci-only-dummy-key-mcp-tok",
                str(empresa_a.pk),
                "no-es-uuid",
                [{"id_producto": str(cli.pk), "cantidad": "1", "precio_unitario": "10"}],
            )
            assert "error" in res_bad_cli
            res_bad_prod = omni_crear_pedido(
                "ci-only-dummy-key-mcp-tok",
                str(empresa_a.pk),
                str(cli.pk),
                [{"id_producto": "no-es-uuid", "cantidad": "1", "precio_unitario": "10"}],
            )
            assert "error" in res_bad_prod

        # Runtime personalización ramas adicionales
        evaluar_personalizacion_viewset_entrada(entidad_nombre="", empresa=empresa_a, validated_data={})
        evaluar_personalizacion_viewset_entrada(
            entidad_nombre="Cliente",
            empresa=empresa_a,
            validated_data={"razon_social": "Ok"},
            raw_data={"campo_extra": "x"},
            instance=cli,
        )
        assert ocultar_campos_personalizados_data([123], "Cliente", empresa_a) == [123]
        assert ocultar_campos_personalizados_data({"a": 1}, "Producto", empresa_a) == {"a": 1}

        # UsuariosViewSet.activar sobre usuario compartido fuera de alcance -> 403 + superuser update + cajas globales
        compartido_tmp = UsuariosFactory(empresas=[empresa_a, empresa_b], is_active=False)
        assert c_admin.post(f"/api/core/usuarios/{compartido_tmp.pk}/activar/").status_code == 403
        assert c_admin.patch(f"/api/core/usuarios/{no_admin.pk}/", {"empresas": []}, format="json").status_code == 400
        super_u = UsuariosFactory(es_superusuario_omni=True, empresas=[empresa_a])
        c_super = _client_jwt(super_u)
        assert (
            c_super.patch(
                f"/api/core/usuarios/{no_admin.pk}/", {"empresas": [str(empresa_a.pk)]}, format="json"
            ).status_code
            == 200
        )
        assert c_admin.get("/api/auditoria/logs-auditoria/").status_code == 200

        caja_glob = Caja.objects.create(empresa=None, nombre="GlobalCaja", moneda=mon_emp)
        caja_f_glob = CajaFisica.objects.create(
            empresa=None, nombre="GlobalCajaF", identificador_dispositivo="DEV-OLA-F2-GLOB"
        )
        assert c_admin.patch(f"/api/finanzas/cajas/{caja_glob.pk}/", {"nombre": "X"}, format="json").status_code in (
            403,
            404,
        )
        assert c_admin.patch(
            f"/api/finanzas/cajas-fisicas/{caja_f_glob.pk}/", {"nombre": "X"}, format="json"
        ).status_code in (403, 404)
        assert c_admin.patch(f"/api/tesoreria/cajas/{caja_glob.pk}/", {"nombre": "X"}, format="json").status_code in (
            403,
            404,
        )
        from apps.despacho.delivery_externo import obtener_proveedor_delivery

        for prov_cod in ("UBER_DIRECT", "RIDERY", "YUMMY"):
            assert obtener_proveedor_delivery(prov_cod, config={}) is not None
            assert (
                obtener_proveedor_delivery(
                    prov_cod,
                    config={"base_url": "https://delivery.example.com", "api_token": DUMMY_API_KEY_A},
                    transport=lambda *_a, **_k: {},
                )
                is not None
            )
        assert (
            c_admin.post(
                "/api/finanzas/cajas/",
                {"empresa": str(empresa_a.pk), "nombre": "ExpTenantV", "moneda": str(mon_emp.pk)},
                format="json",
            ).status_code
            == 201
        )
        assert (
            c_admin.post(
                "/api/finanzas/cajas-fisicas/",
                {
                    "empresa": str(empresa_a.pk),
                    "nombre": "ExpTenantF",
                    "identificador_dispositivo": "DEV-OLA-F2-005",
                },
                format="json",
            ).status_code
            == 201
        )
        assert (
            c_super.post(
                "/api/finanzas/cajas/",
                {"empresa": str(empresa_a.pk), "nombre": "SuperV", "moneda": str(mon_emp.pk)},
                format="json",
            ).status_code
            == 201
        )
        assert (
            c_super.post(
                "/api/finanzas/cajas-fisicas/",
                {
                    "empresa": str(empresa_a.pk),
                    "nombre": "SuperF",
                    "identificador_dispositivo": "DEV-OLA-F2-006",
                },
                format="json",
            ).status_code
            == 201
        )
        assert (
            c_super.post(
                "/api/tesoreria/cajas/",
                {"empresa": str(empresa_a.pk), "nombre": "SuperT", "moneda": str(mon_emp.pk)},
                format="json",
            ).status_code
            == 201
        )

        # Refresh revocado vía marca temporal en caché + Bearer inválido en LocaleMiddleware
        import time as _time
        from apps.contabilidad.views_reportes import _resolver_filtros_dual
        from apps.core.auth_views import _revoked_cache_key
        from apps.core.middleware import LocaleMiddleware
        from apps.core.services_rbac import empresa_tiene_rbac_configurado
        from apps.core.viewsets import BaseModelViewSet
        from apps.finanzas.views import CajaFisicaViewSet, CajaViewSet
        from apps.tesoreria.views import CajaViewSet as TesoreriaCajaViewSet
        from apps.ventas.services_flujo import _resolver_devolucion_no_consumida_para_nc

        tok_rev = RefreshToken.for_user(no_admin)
        cache.set(_revoked_cache_key(no_admin.pk), int(_time.time() * 1000) + 10_000, timeout=60)
        anon_rev = APIClient()
        anon_rev.cookies["refresh_token"] = str(tok_rev)
        assert anon_rev.post("/api/auth/token/refresh/").status_code == 401
        cache.delete(_revoked_cache_key(no_admin.pk))
        assert APIClient().get(
            "/api/core/i18n/estado/", HTTP_AUTHORIZATION="Bearer token.invalido.jwt"
        ).status_code in (
            200,
            401,
        )

        # Recarga segura de config.wsgi y config.asgi
        import importlib

        importlib.reload(importlib.import_module("config.wsgi"))
        importlib.reload(importlib.import_module("config.asgi"))

        # Guardas directas en CajaViewSet / CajaFisicaViewSet / TesoreriaCajaViewSet sobre globales y usuarios sin empresa
        u_sin_emp = UsuariosFactory(empresas=[])
        req_adm_direct = APIRequestFactory().patch("/")
        req_adm_direct.user = user_a
        req_sin_emp = APIRequestFactory().post("/")
        req_sin_emp.user = u_sin_emp

        cv = CajaViewSet()
        cv.request = req_adm_direct
        with pytest.raises(DRFPermissionDenied):
            cv._validar_empresa_caja(MagicMock(instance=caja_glob, validated_data={}), is_update=True)
        cv.request = req_sin_emp
        with pytest.raises(DRFPermissionDenied):
            cv._validar_empresa_caja(MagicMock(validated_data={}), is_update=False)

        cfv = CajaFisicaViewSet()
        cfv.request = req_adm_direct
        with pytest.raises(DRFPermissionDenied):
            cfv._validar_empresa_caja_fisica(MagicMock(instance=caja_f_glob, validated_data={}), is_update=True)
        cfv.request = req_sin_emp
        with pytest.raises(DRFPermissionDenied):
            cfv._validar_empresa_caja_fisica(MagicMock(validated_data={}), is_update=False)

        tcv = TesoreriaCajaViewSet()
        tcv.request = req_adm_direct
        with pytest.raises(DRFPermissionDenied):
            tcv.perform_update(MagicMock(instance=caja_glob, validated_data={}))
        tcv.request = req_sin_emp
        with pytest.raises(DRFPermissionDenied):
            tcv.perform_create(MagicMock(validated_data={}))

        # Ramas directas de BaseModelViewSet personalización, _resolver_filtros_dual, net_security, RBAC y devolución NC
        class _DummySer(PersonalizacionRuntimeMixin):
            validated_data: dict = {}

        class _DummyVS(BaseModelViewSet):
            personalizacion_entidad = "NoDeclarativa"

        dvs = _DummyVS()
        dvs.request = APIRequestFactory().post("/")
        assert dvs._entidad_personalizacion_runtime() == "NoDeclarativa"
        dvs._aplicar_validacion_personalizacion_pre_save(_DummySer())
        dvs._aplicar_validacion_personalizacion_pre_save(MagicMock(validated_data={}))
        dvs._disparar_conectores_personalizacion_post_save(MagicMock(validated_data={}), "creado")
        dvs.personalizacion_entidad = "Cliente"
        dvs._aplicar_validacion_personalizacion_pre_save(MagicMock(validated_data={}, instance=None))
        dvs._disparar_conectores_personalizacion_post_save(MagicMock(validated_data={}, instance=None), "creado")

        req_dual = APIRequestFactory().get("/?ambito=GERENCIAL")
        req_dual.query_params = req_dual.GET
        req_dual.rbac_resultado = {"ambito_efectivo": "FISCAL"}
        with pytest.raises(DRFPermissionDenied):
            _resolver_filtros_dual(req_dual)

        with override_settings(DEBUG=True):
            assert resolver_ip_publica_segura("http://127.0.0.1:8000/ok", allow_private_in_dev=True)[2] is None
        with patch("apps.core.net_security.socket.getaddrinfo", return_value=[]):
            with pytest.raises(SSRFValidationError):
                resolver_ip_publica_segura("https://empty.example.com/hook", allow_private_in_dev=False)

        assert empresa_tiene_rbac_configurado(None) is False
        assert (
            _resolver_devolucion_no_consumida_para_nc(
                MagicMock(id_factura_origen_id=None, motivo="OTRO"), Decimal("10")
            )
            is None
        )
        assert (
            _resolver_devolucion_no_consumida_para_nc(
                MagicMock(id_empresa=empresa_a, id_factura_origen_id=empresa_a.pk, motivo="DEVOLUCION"), Decimal("10")
            )
            is None
        )

        # 7. Ramas auxiliares de RLS, MFA, LocaleMiddleware y health_view
        monkeypatch.setenv("DJANGO_ENV", "prod")
        with override_settings(RLS_ENABLED=False):
            assert rls.should_enforce_production_rls_role() is False
        with override_settings(RLS_ENABLED=True):
            monkeypatch.setenv("SKIP_RLS_ROLE_CHECK", "1")
            assert rls.should_enforce_production_rls_role() is False
            monkeypatch.delenv("SKIP_RLS_ROLE_CHECK", raising=False)
            monkeypatch.setattr("sys.argv", ["manage.py", "migrate"])
            assert rls.should_enforce_production_rls_role() is False

        assert ruta_exenta_enrolamiento_mfa("") is False
        assert usuario_requiere_configurar_mfa(None) is False  # type: ignore[arg-type]
        assert usuario_requiere_configurar_mfa(MagicMock(is_authenticated=True, capability_token="cap")) is False
        assert (
            usuario_requiere_configurar_mfa(user_a, empresa=MagicMock(activo=False, requerir_mfa_admins=True)) is False
        )
        assert (
            usuario_requiere_configurar_mfa(
                MagicMock(spec=["is_authenticated", "capability_token"], is_authenticated=True, capability_token=None)
            )
            is False
        )
        empresa_a.requerir_mfa_admins = True
        empresa_a.pais_codigo_iso = "US"
        empresa_a.save(update_fields=["requerir_mfa_admins", "pais_codigo_iso"])
        assert usuario_requiere_configurar_mfa(user_a, empresa=empresa_a) is True
        assert usuario_requiere_configurar_mfa(no_admin, empresa=empresa_a) is False

        # LocaleMiddleware respeta X-Idioma, usuario autenticado pre-resuelto y empresa
        req_loc = APIRequestFactory().get("/")
        req_loc.user = user_a
        assert LocaleMiddleware._resolver_usuario_jwt_si_aplica(req_loc) == user_a
        assert LocaleMiddleware._resolver_idioma_empresa(req_loc, None) is None
        assert LocaleMiddleware._resolver_idioma_empresa(req_loc, u_sin_emp) is None
        u_emp_en = MagicMock(is_authenticated=True)
        u_emp_en.empresas.first.return_value = MagicMock(idioma="en")
        assert LocaleMiddleware._resolver_idioma_empresa(APIRequestFactory().get("/"), u_emp_en) == "en"
        r_lang = c_noadm.get("/api/core/i18n/estado/", HTTP_X_IDIOMA="en")
        assert r_lang.status_code == 200
        r_lang_emp = c_noadm.get(f"/api/core/i18n/estado/?id_empresa={empresa_a.pk}")
        assert r_lang_emp.status_code == 200

        # health_view con fallo DB y mismatch/excepción de caché
        anon = APIClient()
        with patch("django.db.connection.cursor", side_effect=RuntimeError("pg down")):
            assert anon.get("/api/health/?db=1").status_code == 503
        with patch.object(cache, "get", return_value="corrupt"):
            assert anon.get("/api/health/?cache=1&redis=1").status_code == 503
        with patch.object(cache, "set", side_effect=RuntimeError("redis down")):
            assert anon.get("/api/health/?cache=1&redis=1").status_code == 503

        # 8. Ramas puntuales adicionales (regex BRANCH, conectores Outbox, serializer is_active, MFA guard, sync IVA, fiscal/imprenta)
        from rest_framework.test import force_authenticate

        from apps.core.permissions import _exigir_mfa_enrolado_si_aplica
        from apps.core.views import usuario_roles_view
        from apps.finanzas.views import MonedaViewSet
        from apps.fiscal.services_retenciones import _monto_retencion_moneda_base
        from apps.fiscal.services_retenciones_municipales import _resolver_tasa_usd_ves_referencia
        from apps.inventario.services import resolver_iva_venta_producto
        from apps.almacenes.models import Almacen
        from apps.contabilidad.services import AsientoError
        from apps.localizacion_ve.imprenta_digital import UnidigitalImprentaAdapter
        from apps.personalizacion.dsl import get_config_activa, invalidar_cache_config_activa
        from apps.sync.services import VentaPosError, crear_venta_pos_offline
        from tests.factories import ProductoFactory

        invalidar_cache_config_activa(None)
        assert get_config_activa(None) == {}

        assert validar_patron_regex_seguro(r"^(foo|bar)$").match("foo")
        PersonalizacionConfig.objects.filter(id_empresa=empresa_a).delete()
        PersonalizacionConfig.objects.create(
            id_empresa=empresa_a,
            version=3,
            config_yaml="version: 3",
            config_dict={
                "reglas": [
                    {
                        "entidad": "Cliente",
                        "campo": "razon_social",
                        "operador": "regex_match",
                        "valor": "(a+)+",
                        "mensaje_error": "Regex inválido",
                    }
                ],
                "conectores": [
                    {
                        "nombre": "hook",
                        "evento_origen": "crm.cliente.creado",
                        "url_destino": "https://example.com/hook",
                        "metodo": "POST",
                    }
                ],
            },
            activo=True,
        )
        cache.clear()
        assert evaluar_reglas_declarativas("Cliente", {"razon_social": "AAA"}, empresa_a) == ["Regex inválido"]
        disparar_conectores("crm.cliente.creado", {"id": "not-a-uuid"}, empresa_a)

        _exigir_mfa_enrolado_si_aplica(MagicMock(user=None))
        _exigir_mfa_enrolado_si_aplica(MagicMock(user=user_a, capability_token=None, path="/api/auth/me/"))

        mvs = MonedaViewSet()
        mvs.request = req_adm_direct
        with pytest.raises(DRFPermissionDenied):
            mvs._assert_puede_escribir_catalogo(data={"empresa": None})

        empresa_a.requerir_mfa_admins = False
        empresa_a.save(update_fields=["requerir_mfa_admins"])
        req_ur = APIRequestFactory().get(f"/api/core/usuario-roles/?id_usuario={no_admin.pk}")
        force_authenticate(req_ur, user=user_a)
        assert usuario_roles_view(req_ur).status_code == 200

        u_patch_inact = UsuariosFactory(empresas=[empresa_a], is_active=True)
        assert (
            c_admin.patch(f"/api/core/usuarios/{u_patch_inact.pk}/", {"is_active": False}, format="json").status_code
            == 200
        )

        assert resolver_iva_venta_producto(
            MagicMock(id_configuracion_impuesto_venta_default_id=1, id_configuracion_impuesto_venta_default=None)
        ) == (False, Decimal("0.00"))
        assert resolver_iva_venta_producto(
            MagicMock(
                id_configuracion_impuesto_venta_default_id=None,
                documento_json="no-dict",
                exento_iva=False,
                tipo_iva="",
                id_empresa=MagicMock(pais_codigo_iso="US"),
            ),
            cfg_fiscal_loaded=True,
            cfg_fiscal=None,
        ) == (False, Decimal("0.00"))
        assert resolver_iva_venta_producto(
            MagicMock(
                id_configuracion_impuesto_venta_default_id=None,
                documento_json={"alicuota_iva": "16"},
                exento_iva=False,
                tipo_iva="",
            )
        ) == (True, Decimal("16.00"))

        with patch("apps.contabilidad.services.convertir_a_moneda_base_empresa", side_effect=AsientoError("sin tasa")):
            assert _monto_retencion_moneda_base(
                Decimal("25.00"),
                empresa_a,
                factura_venta=MagicMock(id_moneda=mon_emp, tasa_cambio=None),
            ) == Decimal("25.00")
        usd_m, _ = Moneda.objects.get_or_create(
            codigo_iso="USD", defaults={"nombre": "Dólar", "simbolo": "$", "es_publica": True, "es_generica": True}
        )
        ves_m, _ = Moneda.objects.get_or_create(
            codigo_iso="VES", defaults={"nombre": "Bolívar", "simbolo": "Bs", "es_publica": True, "es_generica": True}
        )
        TasaCambio.objects.update_or_create(
            id_empresa=empresa_a,
            id_moneda_origen=usd_m,
            id_moneda_destino=ves_m,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=timezone.localdate(),
            defaults={"valor_tasa": Decimal("48.500000")},
        )
        assert _resolver_tasa_usd_ves_referencia(empresa_a, timezone.localdate(), Decimal("1"), "VES") == Decimal(
            "48.500000"
        )
        assert "Content-Type" in UnidigitalImprentaAdapter(
            base_url="https://imprenta.example.com", api_key=""
        )._headers(empresa=empresa_a)

        empresa_a.pais_codigo_iso = "VE"
        empresa_a.save(update_fields=["pais_codigo_iso"])
        alm_sync = Almacen.objects.create(
            id_empresa=empresa_a, nombre_almacen="Almacen Sync F2", codigo_almacen="ALM-F2"
        )
        prod_sync = ProductoFactory(id_empresa=empresa_a, documento_json={"alicuota_iva": "16"})
        with pytest.raises(VentaPosError):
            crear_venta_pos_offline(
                empresa_a,
                user_a,
                {
                    "id_cliente": str(cli.pk),
                    "id_almacen": str(alm_sync.pk),
                    "id_moneda": "no-es-uuid",
                    "numero_nota": "NV-OLAF2-BAD",
                    "detalles": [
                        {
                            "id_producto": str(prod_sync.pk),
                            "cantidad": "1",
                            "precio_unitario": "100.00",
                            "alicuota_iva": "-5",
                        }
                    ],
                },
            )
        with pytest.raises(VentaPosError):
            crear_venta_pos_offline(
                empresa_a,
                user_a,
                {
                    "id_cliente": str(cli.pk),
                    "id_almacen": str(alm_sync.pk),
                    "numero_nota": "NV-OLAF2-EST",
                    "detalles": [
                        {
                            "id_producto": str(prod_sync.pk),
                            "cantidad": "1",
                            "precio_unitario": "100.00",
                        }
                    ],
                    "totales_cliente": {},
                    "pagos": [
                        None,
                        {"monto": "invalido"},
                        {"monto": "5800.00", "tasa": "50"},
                        {"monto": "0.00", "tasa": "1", "id_metodo_pago": "no-es-uuid"},
                    ],
                },
            )
        with pytest.raises(VentaPosError):
            crear_venta_pos_offline(
                empresa_a,
                user_a,
                {
                    "id_cliente": str(cli.pk),
                    "id_almacen": str(alm_sync.pk),
                    "numero_nota": "NV-OLAF2-TOT",
                    "detalles": [
                        {
                            "id_producto": str(prod_sync.pk),
                            "cantidad": "1",
                            "precio_unitario": "100.00",
                        }
                    ],
                    "totales_cliente": {"total": "116.00"},
                    "pagos": [{"id_metodo_pago": "no-es-uuid"}],
                },
            )

        # 9. Re-auditoría P0-NEW-1 / P2: CHIPS en _delete_refresh_cookie, Celery worker_process_init RLS, ALMACEN y ViewSets
        from rest_framework.response import Response as DRFResponse

        from apps.core.auth_views import _delete_refresh_cookie
        from apps.core.permissions import HasGranularAccess
        from apps.core.services_rbac import CAMPOS_SENSIBLES_CATALOGO, PLANTILLAS_ROL_PREDEFINIDAS
        from apps.integration_hub.views import EventoOutboxViewSet, JobSincronizacionViewSet
        from apps.inventario.models import StockActual
        from apps.inventario.views import ReportesInventarioViewSet
        from apps.ventas.views import ComisionVentaViewSet
        from config.celery import _init_celery_telemetry

        with override_settings(DEBUG=False, REFRESH_TOKEN_COOKIE_SAMESITE="None"):
            resp_del = DRFResponse({"ok": True})
            _delete_refresh_cookie(resp_del)
            assert resp_del.cookies["refresh_token"]["partitioned"] is True

        monkeypatch.setenv("DJANGO_ENV", "dev")
        _init_celery_telemetry()

        codigos_sensibles = {c["codigo"] for c in CAMPOS_SENSIBLES_CATALOGO}
        assert {"costo_promedio", "margen_minimo_pct", "margen_alerta_pct"}.issubset(codigos_sensibles)
        assert "costo_promedio" in PLANTILLAS_ROL_PREDEFINIDAS["VENDEDOR"]["politicas"][0]["campos_ocultos"]
        assert "costo_promedio" in PLANTILLAS_ROL_PREDEFINIDAS["ALMACENISTA"]["politicas"][0]["campos_ocultos"]

        for vs_cls in (
            ComisionVentaViewSet,
            JobSincronizacionViewSet,
            EventoOutboxViewSet,
            ReportesInventarioViewSet,
        ):
            assert HasGranularAccess in vs_cls.permission_classes

        req_alm = APIRequestFactory().get("/api/inventario/stock-actual/")
        req_alm.user = no_admin
        req_alm.rbac_resultado = {"alcance_efectivo": "ALMACEN"}
        qs_alm = _aplicar_filtros_rbac_queryset(req_alm, StockActual.objects.filter(id_empresa=empresa_a))
        assert qs_alm.count() == 0

        # 10. Hotfix P0-LIVE-1: assert_production_rls_role_safe dentro de event loop activo (uvicorn --workers > 1)
        import asyncio
        from django.core.exceptions import ImproperlyConfigured
        from apps.core import rls as core_rls

        monkeypatch.setenv("DJANGO_ENV", "prod")
        monkeypatch.setattr(monkeypatch, "_dummy", None, raising=False)
        monkeypatch.setattr("sys.argv", ["uvicorn", "config.asgi:application"])

        async def _invoke_in_running_event_loop() -> None:
            core_rls.assert_production_rls_role_safe()

        with override_settings(RLS_ENABLED=True):
            # Conexión PostgreSQL real dentro de asyncio.run: NO debe lanzar SynchronousOnlyOperation;
            # si el usuario de test en BD es superusuario, lanza ImproperlyConfigured limpio.
            if core_rls.current_role_bypasses_rls():
                with pytest.raises(ImproperlyConfigured):
                    asyncio.run(_invoke_in_running_event_loop())
            else:
                asyncio.run(_invoke_in_running_event_loop())

            # Rol seguro (omni_app -> bypasses=False) dentro de event loop activo: pasa sin error
            with patch.object(core_rls, "current_role_bypasses_rls", return_value=False):
                asyncio.run(_invoke_in_running_event_loop())

            # Propagación limpia de excepciones de BD desde el hilo efímero al hilo principal
            with patch.object(core_rls, "current_role_bypasses_rls", side_effect=RuntimeError("db_down")):
                with pytest.raises(RuntimeError, match="db_down"):
                    asyncio.run(_invoke_in_running_event_loop())

        monkeypatch.setenv("DJANGO_ENV", "dev")
