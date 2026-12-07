"""Tests de blindaje P0 para Ola 1 (Auth, RBAC, Sesiones, SSRF, Settings, Storage, Fugas y CI)."""

from __future__ import annotations

import hashlib
import importlib
import sys
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from apps.almacenes.models import Almacen
from apps.core.capability_auth import resolve_capability_principal
from apps.core.mfa import calcular_totp, emitir_mfa_token, generar_secreto_totp
from apps.core.models import (
    CapabilityToken,
    ConfiguracionMFA,
    Departamento,
    Empresa,
    PoliticaAccesoRol,
    Roles,
    Sucursal,
    UsuarioRoles,
    hash_capability_token,
)
from apps.core.net_security import (
    SSRFValidationError,
    get_client_ip,
    validar_url_externa_segura,
    verificar_ssl_permitido,
)
from apps.core.permissions import (
    APP_LABEL_TO_RBAC_MODULO,
    HasGranularAccess,
    IsEmpresaAdmin,
    tiene_permiso_admin_empresa,
)
from apps.core.serializers import UsuariosSerializer
from apps.core.storage import StorageService, _get_boto_config
from apps.crm.models import Cliente
from apps.despacho.models import Conductor, Despacho, ParadaEntrega, RutaDespacho, Vehiculo
from apps.gastos.models import CategoriaGasto, Gasto
from apps.gestion_documental.models import Carpeta
from apps.integration_hub.connectors.base import ConnectorConnectionError
from apps.integration_hub.connectors.generico.connector import GenericRestConnector
from apps.integration_hub.connectors.odoo.client import OdooAuthError, OdooXMLRPCClient
from apps.localizacion_ve.imprenta_digital import ImprentaDigitalError, UnidigitalImprentaAdapter
from apps.ventas.models import TokenPortalCliente
from tests.factories.core import UsuariosFactory

User = get_user_model()
REPO_ROOT = Path(__file__).resolve().parents[3]


def _asignar_politica_modulo(user, empresa, modulo: str, accion: str = "VER", *, permitido: bool = True):
    rol, _ = Roles.objects.get_or_create(
        id_empresa=empresa,
        nombre_rol=f"Rol-{modulo}",
        defaults={"activo": True},
    )
    PoliticaAccesoRol.objects.update_or_create(
        id_empresa=empresa,
        id_rol=rol,
        modulo=modulo,
        accion=accion,
        defaults={"permitido": permitido, "activo": True},
    )
    UsuarioRoles.objects.get_or_create(id_usuario=user, id_rol=rol)
    return rol


def _asignar_rol_admin(user, empresa):
    rol, _ = Roles.objects.get_or_create(
        id_empresa=empresa,
        nombre_rol="Administrador",
        defaults={"activo": True},
    )
    UsuarioRoles.objects.get_or_create(id_usuario=user, id_rol=rol)
    return rol


# ── 1. Auth, Passwords y RBAC Multi-Tenant ───────────────────────────────────


@pytest.mark.django_db
class TestAuthPasswordsAndRBAC:
    def test_usuario_serializer_valida_y_hashea_password(self, empresa_a, user_a):
        req = APIRequestFactory().post("/api/core/usuarios/")
        req.user = user_a

        bad = UsuariosSerializer(
            data={
                "username": "weak_u1",
                "email": "weak1@example.com",
                "password": "123",
                "empresas": [str(empresa_a.pk)],
            },
            context={"request": req},
        )
        assert not bad.is_valid()
        assert "password" in bad.errors

        ok = UsuariosSerializer(
            data={
                "username": "strong_u1",
                "email": "strong1@example.com",
                "password": "Str0ng!Password#2026",
                "empresas": [str(empresa_a.pk)],
            },
            context={"request": req},
        )
        assert ok.is_valid(), ok.errors
        created = ok.save()
        assert created.password != "Str0ng!Password#2026"
        assert created.check_password("Str0ng!Password#2026")

        upd = UsuariosSerializer(
            created,
            data={"password": "Another$StrongPass2026"},
            partial=True,
            context={"request": req},
        )
        assert upd.is_valid(), upd.errors
        updated = upd.save()
        assert updated.password != "Another$StrongPass2026"
        assert updated.check_password("Another$StrongPass2026")

    def test_usuario_serializer_bloquea_depto_y_sucursal_otro_tenant(self, empresa_a, empresa_b, user_a):
        suc_b = Sucursal.objects.create(id_empresa=empresa_b, nombre="Suc B", codigo_sucursal="SUC-B1")
        dep_b = Departamento.objects.create(id_empresa=empresa_b, nombre_departamento="Dep B")

        req = APIRequestFactory().post("/api/core/usuarios/")
        req.user = user_a

        ser_suc = UsuariosSerializer(
            data={
                "username": "cross_suc_u",
                "email": "cross_suc@example.com",
                "password": "Str0ng!Password#2026",
                "id_sucursal_predeterminada": str(suc_b.pk),
            },
            context={"request": req},
        )
        assert not ser_suc.is_valid()
        assert "id_sucursal_predeterminada" in ser_suc.errors

        ser_dep = UsuariosSerializer(
            data={
                "username": "cross_dep_u",
                "email": "cross_dep@example.com",
                "password": "Str0ng!Password#2026",
                "departamentos": [str(dep_b.pk)],
            },
            context={"request": req},
        )
        assert not ser_dep.is_valid()
        assert "departamentos" in ser_dep.errors

    def test_admin_empresa_gestiona_usuarios_sin_superusuario_y_sin_escalar(
        self, empresa_a, empresa_b, user_a, user_b
    ):
        _asignar_rol_admin(user_a, empresa_a)
        cli = APIClient()
        cli.force_authenticate(user=user_a)

        # Admin empresa puede listar/crear/editar/desactivar usuarios de su empresa
        r_create = cli.post(
            "/api/core/usuarios/",
            {
                "username": "emp_a_operador",
                "email": "op@a.test",
                "password": "Str0ng!Password#2026",
                "empresas": [str(empresa_a.pk)],
            },
            format="json",
        )
        assert r_create.status_code == 201, r_create.data
        new_uid = r_create.data["id"]

        r_deact = cli.post(f"/api/core/usuarios/{new_uid}/desactivar/")
        assert r_deact.status_code == 200
        assert User.objects.get(pk=new_uid).is_active is False

        # No puede asignar empresa ajena
        r_cross = cli.post(
            "/api/core/usuarios/",
            {
                "username": "emp_b_hack",
                "email": "hack@b.test",
                "password": "Str0ng!Password#2026",
                "empresas": [str(empresa_b.pk)],
            },
            format="json",
        )
        assert r_cross.status_code in (400, 403)

    def test_empresa_y_roles_protegidos_contra_no_admin(self, empresa_a, user_a):
        cli = APIClient()
        cli.force_authenticate(user=user_a)

        # Usuario sin rol admin ni permiso admin no puede mutar Empresa ni Roles
        r_emp = cli.patch(f"/api/core/empresas/{empresa_a.pk}/", {"nombre_comercial": "Hack"}, format="json")
        assert r_emp.status_code == 403

        rol = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Cajero")
        r_rol_create = cli.post("/api/core/roles/", {"nombre_rol": "NuevoRol"}, format="json")
        assert r_rol_create.status_code == 403
        r_rol_patch = cli.patch(f"/api/core/roles/{rol.pk}/", {"nombre_rol": "AdminHack"}, format="json")
        assert r_rol_patch.status_code == 403

        # Al recibir rol Administrador de su empresa sí puede mutar su Empresa y Roles
        _asignar_rol_admin(user_a, empresa_a)
        r_emp_ok = cli.patch(f"/api/core/empresas/{empresa_a.pk}/", {"nombre_comercial": "Legit"}, format="json")
        assert r_emp_ok.status_code == 200
        r_rol_ok = cli.patch(f"/api/core/roles/{rol.pk}/", {"nombre_rol": "Cajero Principal"}, format="json")
        assert r_rol_ok.status_code == 200

    def test_has_granular_access_en_base_model_viewset(self, empresa_a):
        assert "gastos" in APP_LABEL_TO_RBAC_MODULO
        assert "ventas" in APP_LABEL_TO_RBAC_MODULO

        # Usuario sin permisos explícitos sobre gastos (módulo finanzas) es bloqueado cuando tiene políticas
        u_sin = UsuariosFactory(username="u_sin_gastos", email="sin@gastos.test")
        u_sin.empresas.add(empresa_a)
        _asignar_politica_modulo(u_sin, empresa_a, "inventario", accion="VER", permitido=True)

        cli = APIClient()
        cli.force_authenticate(user=u_sin)
        assert cli.get("/api/gastos/categorias-gasto/").status_code == 403

        # Con permiso VER en finanzas pasa GET pero no POST (CREAR)
        _asignar_politica_modulo(u_sin, empresa_a, "finanzas", accion="VER", permitido=True)
        assert cli.get("/api/gastos/categorias-gasto/").status_code == 200
        assert (
            cli.post(
                "/api/gastos/categorias-gasto/",
                {"nombre_categoria": "Viaticos"},
                format="json",
            ).status_code
            == 403
        )


# ── 2. Sesiones, MFA y CapabilityToken ───────────────────────────────────────


@pytest.mark.django_db
class TestSessionsMFAAndCapabilityToken:
    def test_change_password_revoca_todos_outstanding_tokens_y_borra_cookie(self, empresa_a):
        user = UsuariosFactory(username="pwd_user", email="pwd@example.com", password="OldPassword#2026")
        user.empresas.add(empresa_a)

        ref1 = RefreshToken.for_user(user)
        ref2 = RefreshToken.for_user(user)
        assert OutstandingToken.objects.filter(user=user).count() >= 2

        cli = APIClient()
        cli.force_authenticate(user=user)
        cli.cookies["refresh_token"] = str(ref1)
        resp = cli.post(
            "/api/auth/change-password/",
            {"old_password": "OldPassword#2026", "new_password": "NewStrong!Password#2026"},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.cookies["refresh_token"].value == ""

        jti1 = ref1["jti"]
        jti2 = ref2["jti"]
        assert BlacklistedToken.objects.filter(token__jti=jti1).exists()
        assert BlacklistedToken.objects.filter(token__jti=jti2).exists()

    def test_mfa_verify_revoca_token_tras_5_fallos(self, empresa_a):
        cache.clear()
        user = UsuariosFactory(username="mfa_user", email="mfa@example.com", password="Str0ng!Password#2026")
        user.empresas.add(empresa_a)
        secret = generar_secreto_totp()
        ConfiguracionMFA.objects.create(usuario=user, habilitado=True, secret=secret)

        mfa_tok = emitir_mfa_token(user.pk)
        cli = APIClient()

        for i in range(4):
            r = cli.post("/api/auth/mfa/verificar/", {"mfa_token": mfa_tok, "codigo": "000000"}, format="json")
            assert r.status_code == 401, f"Intento {i+1} dio {r.status_code}"

        # 5to intento fallido revoca el token
        r5 = cli.post("/api/auth/mfa/verificar/", {"mfa_token": mfa_tok, "codigo": "000000"}, format="json")
        assert r5.status_code == 429

        # 6to intento bloqueado aunque el código TOTP sea válido
        valid_code = calcular_totp(secret)
        r6 = cli.post("/api/auth/mfa/verificar/", {"mfa_token": mfa_tok, "codigo": valid_code}, format="json")
        assert r6.status_code == 429

    def test_capability_token_persiste_solo_hash_y_autentica(self, empresa_a, user_a):
        tok = CapabilityToken.objects.create(
            empresa=empresa_a,
            nombre="Tok Ola1",
            scopes=["crm:read"],
            creado_por=user_a,
        )
        raw_plaintext = str(tok.token)
        assert tok.token is not None
        assert tok.token_hash == hash_capability_token(raw_plaintext)
        assert tok.token_prefijo == raw_plaintext[:8]

        # En BD el campo token queda en NULL
        reloaded = CapabilityToken.objects.get(pk=tok.pk)
        assert reloaded.token is None
        assert reloaded.token_hash == hashlib.sha256(raw_plaintext.lower().encode()).hexdigest()

        req = APIRequestFactory().get("/api/tareas/", HTTP_X_CAPABILITY_TOKEN=raw_plaintext)
        resolved = resolve_capability_principal(req, mark_used=True)
        assert resolved is not None
        principal, tok_db = resolved
        assert tok_db.pk == tok.pk
        assert principal.has_scope("crm:read")


# ── 3. Net Security (Proxy IP & Anti-SSRF) ───────────────────────────────────


class TestNetSecurityAndSSRF:
    def test_get_client_ip_con_num_proxies(self):
        rf = APIRequestFactory()
        req = rf.get(
            "/api/auth/login/",
            REMOTE_ADDR="10.0.0.5",
            HTTP_X_FORWARDED_FOR="127.0.0.1, 198.51.100.20, 203.0.113.9",
        )
        # Con NUM_PROXIES=1, toma el último añadido por el proxy confiable (no el spoof inicial)
        assert get_client_ip(req, num_proxies=1) == "203.0.113.9"
        assert get_client_ip(req, num_proxies=2) == "198.51.100.20"
        assert get_client_ip(req, num_proxies=0) == "10.0.0.5"

    @pytest.mark.parametrize(
        "bad_url",
        [
            "file:///etc/passwd",
            "ftp://example.com/a",
            "http://127.0.0.1:8000/admin",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.1/internal",
            "http://192.168.1.50/secret",
            "http://100.64.1.2/cgnat",
            "http://localhost/health",
            "https://postgres.railway.internal/db",
            "https://api.service.local/v1",
        ],
    )
    def test_validar_url_externa_segura_rechaza_ssrf(self, bad_url):
        with pytest.raises(SSRFValidationError):
            validar_url_externa_segura(bad_url)

    def test_validar_url_externa_segura_acepta_ip_publica_y_bloquea_verify_ssl_en_prod(self):
        assert validar_url_externa_segura("https://8.8.8.8/dns") == "https://8.8.8.8/dns"

        with override_settings(DEBUG=False):
            with pytest.raises(SSRFValidationError):
                verificar_ssl_permitido(False)

        conn = GenericRestConnector(SimpleNamespace(get_config=lambda: {"base_url": "http://169.254.169.254"}))
        res = conn.test_connection()
        assert res.success is False

        with override_settings(DEBUG=False):
            conn_nossl = GenericRestConnector(
                SimpleNamespace(get_config=lambda: {"base_url": "https://8.8.8.8", "verify_ssl": False})
            )
            with pytest.raises(ConnectorConnectionError):
                conn_nossl._request("/health")

    def test_odoo_imprenta_y_delivery_bloquean_ssrf(self):
        with pytest.raises(OdooAuthError):
            OdooXMLRPCClient("http://169.254.169.254", "db", "user", "key")

        adapter = UnidigitalImprentaAdapter(base_url="https://127.0.0.1")
        with pytest.raises(ImprentaDigitalError):
            adapter.emitir_documento(empresa=None, tipo_documento="FACTURA", referencia_documento="F1", payload={})


# ── 4. Settings Prod & Base Hardening ────────────────────────────────────────


class TestSettingsHardening:
    _BASE_PROD_ENV = {
        "DJANGO_ENV": "prod",
        "SECRET_KEY": "test-" + ("0" * 40),
        "CRYPTOGRAPHY_KEY": ("A" * 43) + "=",
        "DJANGO_ALLOWED_HOSTS": "api.omni-prod.com",
        "DATABASE_URL": "postgres://u:p@h:5432/db",
    }

    def _load_prod(self, monkeypatch, **overrides):
        for k, v in {**self._BASE_PROD_ENV, **overrides}.items():
            if v is None:
                monkeypatch.delenv(k, raising=False)
            else:
                monkeypatch.setenv(k, v)
        sys.modules.pop("config.settings_prod", None)
        sys.modules.pop("config.settings_base", None)
        return importlib.import_module("config.settings_prod")

    @pytest.fixture(autouse=True)
    def _cleanup(self):
        yield
        sys.modules.pop("config.settings_prod", None)
        sys.modules.pop("config.settings_base", None)

    def test_settings_prod_sin_wildcards_railway_ni_localhost_cors(self, monkeypatch):
        sp = self._load_prod(
            monkeypatch,
            RAILWAY_ENVIRONMENT="production",
            RAILWAY_PUBLIC_DOMAIN="omni-api.up.railway.app",
            RAILWAY_FRONTEND_DOMAIN="omni-web.up.railway.app",
        )
        assert ".up.railway.app" not in sp.ALLOWED_HOSTS
        assert ".railway.app" not in sp.ALLOWED_HOSTS
        assert ".railway.internal" not in sp.ALLOWED_HOSTS
        assert "omni-api.up.railway.app" in sp.ALLOWED_HOSTS
        assert "https://*.up.railway.app" not in sp.CSRF_TRUSTED_ORIGINS
        assert "https://omni-api.up.railway.app" in sp.CSRF_TRUSTED_ORIGINS
        assert "https://omni-web.up.railway.app" in sp.CORS_ALLOWED_ORIGINS
        assert "https://localhost" not in sp.CORS_ALLOWED_ORIGINS
        assert sp.RLS_ENABLED is True
        assert sp.DATA_UPLOAD_MAX_MEMORY_SIZE == 10 * 1024 * 1024
        assert sp.FILE_UPLOAD_MAX_MEMORY_SIZE == 10 * 1024 * 1024
        assert sp.REST_FRAMEWORK["NUM_PROXIES"] == 1

    def test_settings_prod_exige_cryptography_key(self, monkeypatch):
        with pytest.raises(ImproperlyConfigured, match="CRYPTOGRAPHY_KEY"):
            self._load_prod(monkeypatch, CRYPTOGRAPHY_KEY=None)

    def test_s3_addressing_style_virtual(self, settings):
        settings.AWS_S3_ADDRESSING_STYLE = "virtual"
        cfg = _get_boto_config()
        assert cfg.s3["addressing_style"] == "virtual"


# ── 5. Storage & Uploads Seguros ─────────────────────────────────────────────


@pytest.mark.django_db
class TestStorageAndUploadSecurity:
    def test_storage_verifica_size_antes_de_read_y_valida_carpeta_y_header(self, settings):
        settings.USE_S3 = False
        svc = StorageService()

        # size > límite NO debe invocar .read()
        fake_huge = MagicMock()
        fake_huge.size = (svc.MAX_FILE_SIZE_MB + 1) * 1024 * 1024
        with pytest.raises(ValueError, match="supera el límite"):
            svc.upload_file("emp1", "facturas", "doc.pdf", fake_huge)
        fake_huge.read.assert_not_called()

        # carpeta traversal bloqueada
        with pytest.raises(ValueError, match="carpeta inválido"):
            svc.upload_file("emp1", "../evil", "doc.pdf", BytesIO(b"%PDF-1.4 ok"))

        # WEBP con RIFF pero sin WEBP en offset 8 bloqueado
        with pytest.raises(ValueError, match="WEBP"):
            svc.upload_file("emp1", "imgs", "x.webp", BytesIO(b"RIFF\x00\x00\x00\x00AVI "))

        # MIME incompatible con extensión bloqueado
        with pytest.raises(ValueError, match="Content-Type"):
            svc.upload_file("emp1", "docs", "x.pdf", BytesIO(b"%PDF-1.4"), content_type="text/html")

        # Content-Disposition sanitiza CRLF y comillas manteniendo espacios
        settings.USE_S3 = True
        svc_s3 = StorageService()
        mock_client = MagicMock()
        mock_client.generate_presigned_url.return_value = "https://s3.example/x"
        with patch("apps.core.storage._get_s3_client", return_value=mock_client):
            svc_s3.generate_presigned_url("k", filename_hint='evil"\r\nX-Injected: 1.pdf')
        _, kwargs = mock_client.generate_presigned_url.call_args
        disp = kwargs["Params"]["ResponseContentDisposition"]
        assert "\r" not in disp and "\n" not in disp and "X-Injected" in disp  # sin ruptura de cabecera

    def test_gestion_documental_valida_carpeta_tenant_y_gastos_prefijo_y_magic(
        self, empresa_a, empresa_b, user_a, moneda_usd
    ):
        _asignar_rol_admin(user_a, empresa_a)
        carp_b = Carpeta.objects.create(id_empresa=empresa_b, nombre_carpeta="Secreta B", id_usuario_creacion=user_a)

        cli = APIClient()
        cli.force_authenticate(user=user_a)

        pdf = SimpleUploadedFile("test.pdf", b"%PDF-1.4 content", content_type="application/pdf")
        r_bad_uuid = cli.post(
            "/api/gestion-documental/documentos/subir/",
            {"archivo": pdf, "empresa_id": str(empresa_a.pk), "carpeta_id": "not-a-uuid"},
            format="multipart",
        )
        assert r_bad_uuid.status_code == 400

        pdf2 = SimpleUploadedFile("test2.pdf", b"%PDF-1.4 content", content_type="application/pdf")
        r_cross_carp = cli.post(
            "/api/gestion-documental/documentos/subir/",
            {"archivo": pdf2, "empresa_id": str(empresa_a.pk), "carpeta_id": str(carp_b.pk)},
            format="multipart",
        )
        assert r_cross_carp.status_code == 404

        cat = CategoriaGasto.objects.create(id_empresa=empresa_a, nombre_categoria="Ops", activo=True)
        gasto = Gasto.objects.create(
            id_empresa=empresa_a,
            id_categoria_gasto=cat,
            id_moneda=moneda_usd,
            fecha_gasto=timezone.localdate(),
            descripcion="Gasto test",
            monto=10,
            monto_iva=0,
            id_usuario_registro=user_a,
        )
        bad_pdf = SimpleUploadedFile("fake.pdf", b"<html>alert(1)</html>", content_type="application/pdf")
        r_bad_gasto = cli.post(f"/api/gastos/gastos/{gasto.pk}/adjunto/", {"archivo": bad_pdf}, format="multipart")
        assert r_bad_gasto.status_code == 400

        good_pdf = SimpleUploadedFile("ok.pdf", b"%PDF-1.4 valid", content_type="application/pdf")
        r_ok_gasto = cli.post(f"/api/gastos/gastos/{gasto.pk}/adjunto/", {"archivo": good_pdf}, format="multipart")
        assert r_ok_gasto.status_code == 200
        gasto.refresh_from_db()
        assert gasto.adjunto.name.startswith(f"empresas/{empresa_a.pk}/gastos/")
        gasto.adjunto.delete(save=False)


# ── 6. Cierre de Fugas (Portal Cliente, Tracking TMS, MCP Settings) ──────────


@pytest.mark.django_db
class TestLeakClosures:
    def test_portal_otp_uniforme_cooldown_y_envia_email(self, empresa_a, mailoutbox):
        cache.clear()
        Cliente.objects.create(
            id_empresa=empresa_a,
            rif="J-12345678-9",
            razon_social="Cliente Portal",
            email="cliente@portal.test",
            activo=True,
        )
        cli = APIClient()

        r_ok = cli.post(
            "/api/ventas/portal-cliente/auth/solicitar-otp/",
            {"rif": "J-12345678-9", "canal": "EMAIL"},
            format="json",
        )
        assert r_ok.status_code == 200
        assert "id_token" not in r_ok.data
        assert "otp" not in r_ok.data
        assert len(mailoutbox) == 1
        assert TokenPortalCliente.objects.filter(id_empresa=empresa_a).count() == 1

        # Repetir en < 60s -> 429 cooldown
        r_cool = cli.post(
            "/api/ventas/portal-cliente/auth/solicitar-otp/",
            {"rif": "J-12345678-9", "canal": "EMAIL"},
            format="json",
        )
        assert r_cool.status_code == 429

        # RIF inexistente da misma respuesta 200 uniforme
        r_missing = cli.post(
            "/api/ventas/portal-cliente/auth/solicitar-otp/",
            {"rif": "J-99999999-9", "canal": "EMAIL"},
            format="json",
        )
        assert r_missing.status_code == 200
        assert r_missing.data == r_ok.data

    def test_tracking_publico_oculta_gps_en_estado_final(self, empresa_a, user_a):
        alm = Almacen.objects.create(id_empresa=empresa_a, nombre_almacen="Almacen TMS", codigo_almacen="ALM-TMS")
        veh = Vehiculo.objects.create(
            id_empresa=empresa_a,
            placa="ABC123",
            marca_modelo="Ford",
            latitud_actual="10.480600",
            longitud_actual="-66.903600",
        )
        cond = Conductor.objects.create(id_empresa=empresa_a, nombre_completo="Juan Chofer", cedula="V-1234567")
        desp = Despacho.objects.create(
            id_empresa=empresa_a,
            numero_despacho="DESP-OLA1",
            fecha_despacho=timezone.now(),
            id_almacen_origen=alm,
            direccion_destino="Caracas Centro",
        )
        ruta = RutaDespacho.objects.create(
            id_empresa=empresa_a,
            codigo="R-OLA1",
            fecha_ruta=timezone.localdate(),
            id_almacen_origen=alm,
            id_vehiculo=veh,
            id_conductor=cond,
        )
        parada = ParadaEntrega.objects.create(
            id_empresa=empresa_a,
            id_ruta=ruta,
            id_despacho=desp,
            secuencia=1,
            estado="EN_CAMINO",
        )
        cli = APIClient()
        r_live = cli.get(f"/api/despacho/tracking/{parada.token_tracking}/")
        assert r_live.status_code == 200
        assert r_live.data["vehiculo_lat"] == "10.480600"
        assert r_live.data["vehiculo_lng"] == "-66.903600"

        for estado_final in ("ENTREGADA", "RECHAZADA"):
            parada.estado = estado_final
            parada.save(update_fields=["estado"])
            r_done = cli.get(f"/api/despacho/tracking/{parada.token_tracking}/")
            assert r_done.status_code == 200
            assert r_done.data["vehiculo_lat"] is None
            assert r_done.data["vehiculo_lng"] is None

    def test_mcp_server_default_settings_module(self):
        content = (REPO_ROOT / "backend" / "apps" / "core" / "mcp_server.py").read_text(encoding="utf-8")
        assert 'setdefault("DJANGO_SETTINGS_MODULE", "config.settings")' in content
        assert "config.settings_dev" not in content


# ── 7. GitHub Workflows Hardening ────────────────────────────────────────────


class TestWorkflowsHardening:
    def test_workflows_seguros(self):
        long_yml = (REPO_ROOT / ".github" / "workflows" / "long-tests.yml").read_text(encoding="utf-8")
        assert "PYTEST_EXTRA_ARGS" in long_yml
        assert "shlex.split" in long_yml
        bloque_exec = long_yml.split("- name: Ejecutar suite larga", 1)[1].split("- name: Subir artefactos", 1)[0]
        assert (
            "${{ inputs.pytest_args }}" not in bloque_exec.split("run:", 1)[1].split("- name: Resumen del run", 1)[0]
        )

        ci_yml = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        assert "branches: [main, develop]" in ci_yml
        assert "trivy/main/" not in ci_yml
        assert "TRIVY_VERSION" in ci_yml

        deploy_yml = (REPO_ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        assert "continue-on-error: true" not in deploy_yml
        assert "VITE_API_URL:" in deploy_yml
        assert "VITE_API_BASE_URL" not in deploy_yml
        assert "github.head_ref || github.ref" in ci_yml


@pytest.mark.django_db
class TestQASecurityRegressions:
    def test_portal_otp_ignora_destino_atacante_account_takeover(self, empresa_a, mailoutbox):
        cache.clear()
        Cliente.objects.create(
            id_empresa=empresa_a,
            rif="J-77777777-1",
            razon_social="Cliente Real",
            email="real@cliente.test",
            telefono="+584121112233",
            activo=True,
        )
        cli = APIClient()

        r_takeover = cli.post(
            "/api/ventas/portal-cliente/auth/solicitar-otp/",
            {"rif": "J-77777777-1", "canal": "EMAIL", "destino": "atacante@evil.test"},
            format="json",
        )
        assert r_takeover.status_code == 200
        assert len(mailoutbox) == 0
        assert TokenPortalCliente.objects.filter(id_empresa=empresa_a).count() == 0

        # Case-insensitive coincidente con cliente.email sí envía exclusivamente a cliente.email
        cache.clear()
        r_legit = cli.post(
            "/api/ventas/portal-cliente/auth/solicitar-otp/",
            {"rif": "J-77777777-1", "canal": "EMAIL", "destino": "REAL@CLIENTE.TEST"},
            format="json",
        )
        assert r_legit.status_code == 200
        assert r_legit.data == r_takeover.data
        assert len(mailoutbox) == 1
        assert mailoutbox[0].to == ["real@cliente.test"]

    def test_politica_acceso_rol_bloquea_admin_de_otra_empresa(self, empresa_a, empresa_b):
        # Usuario pertenece a A (sin rol admin) y es Administrador solo en B
        u_multi = UsuariosFactory(username="admin_solo_b", email="ab@test.local")
        u_multi.empresas.add(empresa_a, empresa_b)
        _asignar_rol_admin(u_multi, empresa_b)
        rol_a = Roles.objects.create(id_empresa=empresa_a, nombre_rol="Vendedor A")
        pol_a = PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a,
            id_rol=rol_a,
            modulo="ventas",
            accion="VER",
            permitido=True,
            activo=True,
        )

        cli = APIClient()
        cli.force_authenticate(user=u_multi)

        r_post = cli.post(
            "/api/core/politicas-acceso/",
            {
                "id_empresa": str(empresa_a.pk),
                "id_rol": str(rol_a.pk),
                "modulo": "ventas",
                "accion": "CREAR",
                "permitido": True,
            },
            format="json",
        )
        assert r_post.status_code == 403

        r_patch = cli.patch(
            f"/api/core/politicas-acceso/{pol_a.pk}/",
            {"permitido": False},
            format="json",
        )
        assert r_patch.status_code == 403

        assert cli.post(f"/api/core/politicas-acceso/{pol_a.pk}/desactivar/").status_code == 403
        assert cli.delete(f"/api/core/politicas-acceso/{pol_a.pk}/").status_code == 403

        pol_a.activo = False
        pol_a.save(update_fields=["activo"])
        assert cli.post(f"/api/core/politicas-acceso/{pol_a.pk}/activar/").status_code == 403

    def test_empresa_subsidiaria_exige_admin_en_empresa_matriz(self, empresa_a, empresa_b):
        u_multi = UsuariosFactory(username="sub_attacker", email="sub@test.local")
        u_multi.empresas.add(empresa_a, empresa_b)
        _asignar_rol_admin(u_multi, empresa_b)

        cli = APIClient()
        cli.force_authenticate(user=u_multi)

        r_sub = cli.post(
            "/api/core/empresas/",
            {
                "nombre_legal": "Sub No Autorizada S.A.",
                "identificador_fiscal": "J-88888888-1",
                "empresa_matriz": str(empresa_a.pk),
            },
            format="json",
        )
        assert r_sub.status_code == 403

    def test_has_granular_access_bloquea_mismatch_header_body_y_objeto(self, empresa_a, empresa_b):
        u_multi = UsuariosFactory(username="multi_rbac", email="multi_rbac@test.local")
        u_multi.empresas.add(empresa_a, empresa_b)
        _asignar_politica_modulo(u_multi, empresa_b, "finanzas", accion="VER", permitido=True)
        _asignar_politica_modulo(u_multi, empresa_b, "finanzas", accion="CREAR", permitido=True)
        _asignar_politica_modulo(u_multi, empresa_a, "finanzas", accion="VER", permitido=False)
        _asignar_politica_modulo(u_multi, empresa_a, "finanzas", accion="CREAR", permitido=False)

        cat_a = CategoriaGasto.objects.create(id_empresa=empresa_a, nombre_categoria="Privada A", activo=True)

        cli = APIClient()
        cli.force_authenticate(user=u_multi)

        # Mismatch header (Empresa B permitida) vs body (Empresa A denegada) -> 403
        r_mismatch = cli.post(
            "/api/gastos/categorias-gasto/",
            {"nombre_categoria": "Bypass", "id_empresa": str(empresa_a.pk)},
            format="json",
            HTTP_X_EMPRESA_ID=str(empresa_b.pk),
        )
        assert r_mismatch.status_code == 403

        # Acceso a objeto de Empresa A mandando header X-Empresa-ID de Empresa B -> 403 por has_object_permission
        r_obj = cli.get(
            f"/api/gastos/categorias-gasto/{cat_a.pk}/",
            HTTP_X_EMPRESA_ID=str(empresa_b.pk),
        )
        assert r_obj.status_code == 403

        # MonedaEmpresaActivaViewSet también aplica HasGranularAccess
        r_mon = cli.get(
            "/api/finanzas/monedas-empresa-activas/",
            HTTP_X_EMPRESA_ID=str(empresa_a.pk),
        )
        assert r_mon.status_code == 403

    def test_capability_principal_username_y_mfa_single_use(self, empresa_a, user_a):
        cache.clear()
        tok = CapabilityToken.objects.create(
            empresa=empresa_a,
            nombre="Tok Prefijo",
            scopes=["crm:read"],
            creado_por=user_a,
        )
        raw_tok = str(tok.token)
        tok_db = CapabilityToken.objects.get(pk=tok.pk)
        assert tok_db.token is None

        req = APIRequestFactory().get("/api/tareas/", HTTP_X_CAPABILITY_TOKEN=raw_tok)
        principal, _ = resolve_capability_principal(req, mark_used=False)
        assert principal.username == f"cap:{tok.token_prefijo}"
        assert "None" not in principal.username

        secret = generar_secreto_totp()
        ConfiguracionMFA.objects.create(usuario=user_a, habilitado=True, secret=secret)
        mfa_tok = emitir_mfa_token(user_a.pk)

        cli = APIClient()
        code1 = calcular_totp(secret)
        r_ok = cli.post("/api/auth/mfa/verificar/", {"mfa_token": mfa_tok, "codigo": code1}, format="json")
        assert r_ok.status_code == 200

        # Reusar mismo mfa_token tras éxito -> 401 incluso con código de paso futuro válido
        import time

        code2 = calcular_totp(secret, paso=int(time.time() // 30) + 1)
        r_reuse = cli.post("/api/auth/mfa/verificar/", {"mfa_token": mfa_tok, "codigo": code2}, format="json")
        assert r_reuse.status_code == 401


@pytest.mark.django_db
class TestOla1CoberturaComplementaria:
    """Cobertura directa de ramas críticas añadidas en Ola 1 (permisos, viewsets, serializers, storage, portal y webhook)."""

    def test_permisos_helpers_y_has_granular_access_edge_cases(self, empresa_a, empresa_b, user_a, user_b):
        from apps.core.capability_auth import CapabilityPrincipal

        assert not tiene_permiso_admin_empresa(None)
        tok = CapabilityToken.objects.create(
            empresa=empresa_a,
            nombre="Cap Perm Check",
            scopes=["crm:read"],
            creado_por=user_a,
        )
        cap_user = CapabilityPrincipal(tok)
        assert not tiene_permiso_admin_empresa(cap_user)

        user_b.is_staff = True
        user_b.save(update_fields=["is_staff"])
        assert tiene_permiso_admin_empresa(user_b)
        assert not tiene_permiso_admin_empresa(user_b, empresa_a)

        u_sin_emp = UsuariosFactory(username="sin_emp_adm", email="sinemp@test.local")
        assert not tiene_permiso_admin_empresa(u_sin_emp)

        perm_admin = IsEmpresaAdmin()
        req_anon = APIRequestFactory().get("/api/core/empresas/")
        req_anon.user = SimpleNamespace(is_authenticated=False)
        assert not perm_admin.has_permission(req_anon, None)
        assert not perm_admin.has_object_permission(req_anon, None, empresa_a)

        req_staff = APIRequestFactory().get("/api/core/empresas/")
        req_staff.user = user_b
        assert perm_admin.has_permission(req_staff, None)
        assert perm_admin.has_object_permission(req_staff, None, empresa_b)
        assert not perm_admin.has_object_permission(req_staff, None, empresa_a)

        # HasGranularAccess: capability_token passthrough + body invalid UUID / non-visible + parent resolution
        granular = HasGranularAccess()
        req_cap = APIRequestFactory().get("/api/gastos/categorias-gasto/")
        req_cap.user = cap_user
        view_mock = SimpleNamespace(rbac_modulo="gastos", rbac_exempt=False)
        assert granular.has_permission(req_cap, view_mock)
        assert granular.has_object_permission(req_cap, view_mock, empresa_a)

        assert granular._resolver_empresa_objeto(None) is None
        nested_obj = SimpleNamespace(id_pedido=SimpleNamespace(id_empresa=empresa_a))
        assert granular._resolver_empresa_objeto(nested_obj) == empresa_a

        _asignar_politica_modulo(user_a, empresa_a, "gastos", accion="CREAR", permitido=True)
        cli = APIClient()
        cli.force_authenticate(user=user_a)
        assert (
            cli.post(
                "/api/gastos/categorias-gasto/",
                {"nombre_categoria": "BadBody", "id_empresa": "no-es-uuid"},
                format="json",
                HTTP_X_EMPRESA_ID=str(empresa_a.pk),
            ).status_code
            == 403
        )
        assert (
            cli.post(
                "/api/gastos/categorias-gasto/",
                {"nombre_categoria": "OtherBody", "id_empresa": str(empresa_b.pk)},
                format="json",
                HTTP_X_EMPRESA_ID=str(empresa_a.pk),
            ).status_code
            == 403
        )
        assert (
            cli.post(
                "/api/gastos/categorias-gasto/",
                {"nombre_categoria": "NotVisibleHdr"},
                format="json",
                HTTP_X_EMPRESA_ID=str(empresa_b.pk),
            ).status_code
            == 403
        )

    def test_usuarios_serializer_scope_departamentos_y_sin_password(self, empresa_a, empresa_b, user_a):
        dep_a = Departamento.objects.create(id_empresa=empresa_a, nombre_departamento="Ventas A")
        dep_b = Departamento.objects.create(id_empresa=empresa_b, nombre_departamento="Ventas B")
        suc_a = Sucursal.objects.create(id_empresa=empresa_a, nombre="Suc A", codigo_sucursal="SA01")
        suc_b = Sucursal.objects.create(id_empresa=empresa_b, nombre="Suc B", codigo_sucursal="SB01")

        req_a = SimpleNamespace(user=user_a)
        ser_bad_dep = UsuariosSerializer(
            data={
                "username": "u_bad_dep",
                "email": "ubaddep@test.local",
                "departamentos": [str(dep_b.pk)],
            },
            context={"request": req_a},
        )
        assert not ser_bad_dep.is_valid()
        assert "departamentos" in ser_bad_dep.errors

        ser_bad_suc = UsuariosSerializer(
            data={
                "username": "u_bad_suc",
                "email": "ubadsuc@test.local",
                "id_sucursal_predeterminada": str(suc_b.pk),
            },
            context={"request": req_a},
        )
        assert not ser_bad_suc.is_valid()
        assert "id_sucursal_predeterminada" in ser_bad_suc.errors

        ser_ok = UsuariosSerializer(
            data={
                "username": "u_no_pass_dep",
                "email": "unopass@test.local",
                "password": "Str0ng!Password2026",
                "departamentos": [str(dep_a.pk)],
                "id_sucursal_predeterminada": str(suc_a.pk),
            },
            context={"request": req_a},
        )
        assert ser_ok.is_valid(), ser_ok.errors
        assert ser_ok.validate_departamentos([dep_a]) == [dep_a]
        assert ser_ok.validate_id_sucursal_predeterminada(None) is None
        from rest_framework import serializers as drf_serializers

        with pytest.raises(drf_serializers.ValidationError):
            ser_ok.validate_departamentos([dep_b])
        with pytest.raises(drf_serializers.ValidationError):
            ser_ok.validate_id_sucursal_predeterminada(suc_b)

        created = ser_ok.save()
        assert created.id_sucursal_predeterminada == suc_a

        created_np = UsuariosSerializer().create({"username": "u_unusable_np", "email": "unp@test.local"})
        assert not created_np.has_usable_password()

        ser_upd = UsuariosSerializer(
            instance=created,
            data={"first_name": "Updated"},
            partial=True,
            context={"request": req_a},
        )
        assert ser_upd.is_valid(), ser_upd.errors
        ser_upd.save()

    def test_core_viewsets_empresa_usuarios_roles_y_politicas_completo(self, empresa_a, empresa_b, user_a, user_b):
        admin_a = UsuariosFactory(username="admin_full_a", email="afulla@test.local")
        admin_a.empresas.add(empresa_a)
        _asignar_rol_admin(admin_a, empresa_a)

        cli_no_admin = APIClient()
        cli_no_admin.force_authenticate(user=user_a)
        assert (
            cli_no_admin.post(
                "/api/core/empresas/",
                {"nombre_legal": "No Admin SA", "identificador_fiscal": "J-77777771-0"},
                format="json",
            ).status_code
            == 403
        )
        assert cli_no_admin.delete(f"/api/core/empresas/{empresa_a.pk}/").status_code == 403
        assert (
            cli_no_admin.post(
                f"/api/core/empresas/{empresa_a.pk}/inicializar-operacion/", {}, format="json"
            ).status_code
            == 403
        )
        assert (
            cli_no_admin.post(
                f"/api/core/empresas/{empresa_a.pk}/onboarding-chat/",
                {"mensajes": [{"role": "user", "content": "hola"}]},
                format="json",
            ).status_code
            == 403
        )

        # Admin crea empresa standalone y luego la elimina
        cli_admin = APIClient()
        cli_admin.force_authenticate(user=admin_a)
        r_new_emp = cli_admin.post(
            "/api/core/empresas/",
            {"nombre_legal": "Nueva Tenant SA", "identificador_fiscal": "J-77777772-9"},
            format="json",
        )
        assert r_new_emp.status_code == 201, r_new_emp.data
        new_emp_id = r_new_emp.data["id_empresa"]
        assert admin_a.empresas.filter(pk=new_emp_id).exists()
        _asignar_rol_admin(admin_a, Empresa.objects.get(pk=new_emp_id))
        assert cli_admin.delete(f"/api/core/empresas/{new_emp_id}/").status_code == 204

        # UsuariosViewSet: activar/desactivar/DELETE/self-edit/payload errors
        assert (
            cli_no_admin.post(
                "/api/core/usuarios/",
                {"username": "fail_user", "email": "f@test.local", "password": "Str0ng!Password2026"},
                format="json",
            ).status_code
            == 403
        )

        assert (
            cli_admin.post(
                "/api/core/usuarios/",
                {"username": "bad_emps", "email": "be@test.local", "empresas_ids": []},
                format="json",
            ).status_code
            == 400
        )
        r_u_single = cli_admin.post(
            "/api/core/usuarios/",
            {
                "username": "u_single_emp",
                "email": "usingle@test.local",
                "password": "Str0ng!Password2026",
                "id_empresa": str(empresa_a.pk),
            },
            format="json",
        )
        assert r_u_single.status_code == 201, r_u_single.data
        uid_single = r_u_single.data["id"]

        r_u_hdr = cli_admin.post(
            "/api/core/usuarios/",
            {
                "username": "u_hdr_emp",
                "email": "uhdr@test.local",
                "password": "Str0ng!Password2026",
            },
            format="json",
            HTTP_X_EMPRESA_ID=str(empresa_a.pk),
        )
        assert r_u_hdr.status_code == 201, r_u_hdr.data

        assert cli_admin.post(f"/api/core/usuarios/{admin_a.pk}/desactivar/").status_code == 400
        assert cli_admin.delete(f"/api/core/usuarios/{admin_a.pk}/").status_code == 400
        assert cli_admin.post(f"/api/core/usuarios/{uid_single}/activar/").status_code == 400
        assert cli_admin.post(f"/api/core/usuarios/{uid_single}/desactivar/").status_code == 200
        assert cli_admin.post(f"/api/core/usuarios/{uid_single}/desactivar/").status_code == 400
        assert cli_admin.post(f"/api/core/usuarios/{uid_single}/activar/").status_code == 200
        assert cli_admin.delete(f"/api/core/usuarios/{uid_single}/").status_code == 204

        # Non-admin self PATCH no puede alterar is_active ni empresas
        assert (
            cli_no_admin.patch(
                f"/api/core/usuarios/{user_a.pk}/",
                {"is_active": False, "first_name": "SelfUpdated"},
                format="json",
            ).status_code
            == 200
        )
        user_a.refresh_from_db()
        assert user_a.is_active is True
        assert (
            cli_no_admin.patch(
                f"/api/core/usuarios/{user_a.pk}/",
                {"empresas_ids": [str(empresa_a.pk)]},
                format="json",
            ).status_code
            == 403
        )
        assert cli_no_admin.patch(
            f"/api/core/usuarios/{uid_single}/",
            {"first_name": "NoPuede"},
            format="json",
        ).status_code in (403, 404)

        # RolesViewSet & PoliticaAccesoRolViewSet multi-empresa
        assert (
            cli_no_admin.post(
                "/api/core/roles/",
                {"nombre_rol": "NoAdminRol", "id_empresa": str(empresa_a.pk)},
                format="json",
            ).status_code
            == 403
        )
        r_rol_auto = cli_admin.post(
            "/api/core/roles/",
            {"nombre_rol": "RolAutoEmpresa"},
            format="json",
        )
        assert r_rol_auto.status_code == 201, r_rol_auto.data

        omni = UsuariosFactory(username="omni_roles_chk", email="omnir@test.local", es_superusuario_omni=True)
        cli_omni = APIClient()
        cli_omni.force_authenticate(user=omni)
        rol_b = Roles.objects.create(id_empresa=empresa_b, nombre_rol="RolBPolitica")
        pol_a = PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a,
            id_rol=Roles.objects.get(pk=r_rol_auto.data["id_rol"]),
            modulo="crm",
            accion="VER",
            permitido=True,
        )
        admin_a.empresas.add(empresa_b)
        assert (
            cli_admin.patch(
                f"/api/core/politicas-acceso/{pol_a.pk}/",
                {"id_empresa": str(empresa_b.pk), "id_rol": str(rol_b.pk)},
                format="json",
            ).status_code
            == 403
        )
        from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied

        from apps.core.viewsets import PoliticaAccesoRolViewSet

        view_pol = PoliticaAccesoRolViewSet()
        view_pol.request = SimpleNamespace(user=admin_a)
        with pytest.raises(DRFPermissionDenied):
            view_pol.perform_update(
                SimpleNamespace(instance=pol_a, validated_data={"id_rol": rol_b}, save=lambda: None)
            )
        assert cli_omni.post("/api/core/roles/", {"nombre_rol": "RolGlobalOmni"}, format="json").status_code == 201

    def test_storage_auth_portal_y_webhook_ramas_restantes(self, empresa_a, user_a):
        # 1. Storage fallback style + invalid empresa_id + 0-arg read()
        with override_settings(AWS_S3_ADDRESSING_STYLE="unsupported_style"):
            assert _get_boto_config().s3["addressing_style"] == "path"

        storage = StorageService()
        storage.use_s3 = False
        with pytest.raises(ValueError):
            storage.upload_file("../bad", "docs", "doc.pdf", BytesIO(b"abc"), "application/pdf")

        class _ZeroArgFile:
            name = "mini.pdf"
            content_type = "application/pdf"

            def read(self):
                return b"%PDF-1.4\n%test"

        _s3_key, size_bytes = storage.upload_file(
            str(empresa_a.pk), "docs", "mini.pdf", _ZeroArgFile(), "application/pdf"
        )
        assert size_bytes == len(b"%PDF-1.4\n%test")

        # 2. Portal OTP edge cases: cliente sin email / WHATSAPP mismatch / send_mail error
        cli_sin_email = Cliente.objects.create(
            id_empresa=empresa_a,
            rif="J-77777778-1",
            razon_social="SinEmail",
            email="",
            telefono="+584140000001",
            activo=True,
        )
        cli = APIClient()
        cache.clear()
        r_no_email = cli.post(
            "/api/ventas/portal-cliente/auth/solicitar-otp/",
            {"rif": "J-77777778-1", "canal": "EMAIL"},
            format="json",
        )
        assert r_no_email.status_code == 200
        assert TokenPortalCliente.objects.filter(id_cliente=cli_sin_email).count() == 0

        cache.clear()
        r_wa_mismatch = cli.post(
            "/api/ventas/portal-cliente/auth/solicitar-otp/",
            {
                "rif": "J-77777778-1",
                "canal": "WHATSAPP",
                "destino": "+584149999999",
            },
            format="json",
        )
        assert r_wa_mismatch.status_code == 200
        assert TokenPortalCliente.objects.filter(id_cliente=cli_sin_email).count() == 0

        cli_con_email = Cliente.objects.create(
            id_empresa=empresa_a,
            rif="J-77777779-1",
            razon_social="ConEmail",
            email="real@cliente.com",
            activo=True,
        )
        cache.clear()
        with patch("apps.ventas.portal_cliente.send_mail", side_effect=RuntimeError("SMTP down")):
            r_smtp_err = cli.post(
                "/api/ventas/portal-cliente/auth/solicitar-otp/",
                {"rif": "J-77777779-1", "canal": "EMAIL"},
                format="json",
            )
            assert r_smtp_err.status_code == 200

        # 3. _enviar_webhook usa abrir_url_sin_redirects
        from apps.personalizacion.dsl import _enviar_webhook

        with (
            patch("apps.personalizacion.dsl._validar_url_externa"),
            patch("apps.core.net_security.abrir_url_sin_redirects") as mock_open,
        ):
            mock_open.return_value.__enter__.return_value = SimpleNamespace(status=202)
            _enviar_webhook("https://hooks.example.com/ev", "POST", {"ok": True}, {"X-Test": "1"})
            assert mock_open.called

        # 4. logout_view limpia cookie + change_password resiste error en token_blacklist
        cli_auth = APIClient()
        cli_auth.force_authenticate(user=user_a)
        r_logout = cli_auth.post("/api/auth/logout/", {}, format="json")
        assert r_logout.status_code == 200
        assert r_logout.cookies["refresh_token"].value == ""

        user_a.set_password("OldPass!2026")
        user_a.save(update_fields=["password"])
        with patch(
            "rest_framework_simplejwt.token_blacklist.models.OutstandingToken.objects.filter",
            side_effect=RuntimeError("db hiccup"),
        ):
            r_chg = cli_auth.post(
                "/api/core/usuarios/change_password/",
                {"old_password": "OldPass!2026", "new_password": "NewStrong!Pass2026"},
                format="json",
            )
            assert r_chg.status_code == 200

        # 5. Gasto adjunto sin size reportado pero contenido > 10MB -> 400
        from apps.gastos.views import GastoViewSet

        gasto = SimpleNamespace(pk="00000000-0000-0000-0000-000000000001", id_empresa=empresa_a)
        oversized = SimpleUploadedFile(
            "big.pdf",
            b"%PDF-" + (b"x" * (10 * 1024 * 1024 + 5)),
            content_type="application/pdf",
        )
        oversized.size = None
        view_gasto = GastoViewSet()
        view_gasto.kwargs = {"pk": str(gasto.pk)}
        fake_req = SimpleNamespace(method="POST", FILES={"archivo": oversized}, user=user_a)
        with patch.object(GastoViewSet, "get_object", return_value=gasto):
            r_big = view_gasto.adjunto(fake_req, pk=str(gasto.pk))
            assert r_big.status_code == 400

        # 6. OdooXMLRPCClient write auth SSRF error -> OdooAuthError
        with patch.object(OdooXMLRPCClient, "_authenticate"):
            c_odoo = OdooXMLRPCClient(
                host="https://erp.example.com",
                db="db",
                user="u1",
                api_key="k1",
                write_user="u2",
                write_api_key="k2",
            )
            c_odoo._models = MagicMock()  # noqa: SLF001
        with (
            patch("apps.core.net_security.validar_url_externa_segura", side_effect=SSRFValidationError("bloqueado")),
            pytest.raises(OdooAuthError, match="política de seguridad"),
        ):
            c_odoo._execute_crm_lead_write("write", [[1], {"name": "X"}])  # noqa: SLF001

    def test_cobertura_mcp_dsl_y_core_viewsets_edges(self, empresa_a, empresa_b, user_a, user_b):
        # 1. MCP import lines across agentes, connect, crm, notificaciones
        from apps.agentes.mcp import (
            agentes_calificar_lead_connect,
            agentes_ejecutar_operativo,
            agentes_proponer_seguimiento_connect,
        )
        from apps.connect.mcp import (
            _resolver_empresa_y_usuario,
            connect_actualizar_perfil,
            connect_gestionar_tarjeta,
        )
        from apps.crm.mcp import _resolver_actor_token, _resolver_propietario, crm_registrar_actividad
        from apps.notificaciones.mcp import notificaciones_enviar_whatsapp_documento

        eid = str(empresa_a.pk)
        for fn, args in [
            (agentes_calificar_lead_connect, ("bad-tok", eid, eid)),
            (agentes_proponer_seguimiento_connect, ("bad-tok", eid, eid)),
            (agentes_ejecutar_operativo, ("bad-tok", eid, "COBRANZA")),
            (connect_actualizar_perfil, ("bad-tok", eid)),
            (connect_gestionar_tarjeta, ("bad-tok", eid, "ACTIVAR", eid)),
            (crm_registrar_actividad, ("bad-tok", eid, eid)),
            (notificaciones_enviar_whatsapp_documento, ("bad-tok", eid, "FACTURA", eid, "+584121112233")),
        ]:
            with pytest.raises((PermissionError, ValueError, RuntimeError)):
                fn(*args)

        tok = CapabilityToken.objects.create(
            empresa=empresa_a,
            nombre="Tok MCP Prop",
            scopes=["crm:read"],
            creado_por=user_a,
        )
        raw_tok = str(tok.token)
        assert _resolver_propietario(raw_tok, empresa_a, None) == user_a
        assert _resolver_actor_token(raw_tok, empresa_a) == user_a
        emp_res, usr_res = _resolver_empresa_y_usuario(
            capability_token=raw_tok,
            ctx={"empresa_id": eid},
            usuario_id=None,
        )
        assert emp_res == empresa_a and usr_res == user_a

        # 2. personalizacion/dsl._validar_url_externa + portal_cliente WHATSAPP sin teléfono
        from apps.personalizacion.dsl import _validar_url_externa

        with pytest.raises(SSRFValidationError):
            _validar_url_externa("http://127.0.0.1/hook")

        cli_no_tel = Cliente.objects.create(
            id_empresa=empresa_a,
            rif="J-77777780-1",
            razon_social="SinTel",
            email="",
            telefono="",
            activo=True,
        )
        cli_pub = APIClient()
        cache.clear()
        r_no_tel = cli_pub.post(
            "/api/ventas/portal-cliente/auth/solicitar-otp/",
            {"rif": "J-77777780-1", "canal": "WHATSAPP"},
            format="json",
        )
        assert r_no_tel.status_code == 200
        assert TokenPortalCliente.objects.filter(id_cliente=cli_no_tel).count() == 0

        # 3. core/permissions edge lines
        from apps.core.permissions import _resolver_empresa_objeto

        assert _resolver_empresa_objeto(None) is None
        assert _resolver_empresa_objeto(SimpleNamespace(id_empresa=empresa_a)) == empresa_a
        assert _resolver_empresa_objeto(SimpleNamespace(empresa=empresa_a)) == empresa_a
        assert _resolver_empresa_objeto(SimpleNamespace()) is None

        omni = UsuariosFactory(username="omni_perm_edge", email="omnipe@test.local", es_superusuario_omni=True)
        assert tiene_permiso_admin_empresa(omni)

        granular = HasGranularAccess()
        req_bad_body = APIRequestFactory().post(
            "/api/gastos/categorias-gasto/", {"id_empresa": "bad-uuid"}, format="json"
        )
        req_bad_body.user = user_a
        assert isinstance(
            granular.has_permission(req_bad_body, SimpleNamespace(rbac_modulo="finanzas", rbac_ambito="INVALIDO")),
            bool,
        )

        u_no_emp = UsuariosFactory(username="noemp_perm", email="noempperm@test.local")
        req_no_emp = APIRequestFactory().get("/api/gastos/categorias-gasto/")
        req_no_emp.user = u_no_emp
        assert not granular.has_permission(req_no_emp, SimpleNamespace(rbac_modulo="finanzas"))

        # 4. core/viewsets edge lines (UsuariosViewSet, RolesViewSet, PoliticaAccesoRolViewSet)
        admin_a = UsuariosFactory(username="adm_edge_a", email="admedgea@test.local")
        admin_a.empresas.add(empresa_a)
        _asignar_rol_admin(admin_a, empresa_a)

        cli_adm = APIClient()
        cli_adm.force_authenticate(user=admin_a)

        assert (
            cli_adm.post(
                "/api/core/usuarios/",
                {
                    "username": "u_empty_emps",
                    "email": "ue@test.local",
                    "password": "Str0ng!Password2026",
                    "empresas": [],
                },
                format="json",
            ).status_code
            == 400
        )
        r_primary = cli_adm.post(
            "/api/core/usuarios/",
            {"username": "u_prim_emp", "email": "up@test.local", "password": "Str0ng!Password2026"},
            format="json",
        )
        assert r_primary.status_code == 201, r_primary.data
        u_prim_id = r_primary.data["id"]

        # Admin reasigna empresas de un usuario
        assert (
            cli_adm.patch(
                f"/api/core/usuarios/{u_prim_id}/",
                {"empresas_ids": [str(empresa_a.pk)]},
                format="json",
            ).status_code
            == 200
        )

        # Admin de A sin empresas activas o gestionando superuser -> PermissionDenied
        assert cli_adm.patch(f"/api/core/usuarios/{omni.pk}/", {"first_name": "X"}, format="json").status_code in (
            403,
            404,
        )
        assert cli_adm.patch(f"/api/core/usuarios/{user_b.pk}/", {"first_name": "X"}, format="json").status_code in (
            403,
            404,
        )

        # Superuser Omni gestionando usuario directamente
        cli_omni = APIClient()
        cli_omni.force_authenticate(user=omni)
        assert (
            cli_omni.patch(f"/api/core/usuarios/{u_prim_id}/", {"first_name": "OmniEdit"}, format="json").status_code
            == 200
        )

        # Admin intentando desactivar usuario sin empresa -> cubierto por _assert_puede_gestionar_usuario
        from apps.core.viewsets import RolesViewSet, UsuariosViewSet

        uv = UsuariosViewSet()
        uv.request = SimpleNamespace(user=admin_a)
        uv._assert_puede_gestionar_usuario(u_no_emp)  # noqa: SLF001
        uv._assert_puede_gestionar_usuario(admin_a, permitir_auto=True)  # noqa: SLF001
        uv_no_adm = UsuariosViewSet()
        uv_no_adm.request = SimpleNamespace(user=user_a)
        with pytest.raises(Exception):
            uv_no_adm._assert_puede_gestionar_usuario(u_no_emp)  # noqa: SLF001

        # RolesViewSet activar/desactivar/delete + PoliticaAccesoRolViewSet activar
        rol_edge = Roles.objects.create(id_empresa=empresa_a, nombre_rol="RolEdgeOps", activo=True)
        assert cli_adm.post(f"/api/core/roles/{rol_edge.pk}/desactivar/").status_code == 200
        assert cli_adm.post(f"/api/core/roles/{rol_edge.pk}/activar/").status_code == 200
        assert cli_adm.delete(f"/api/core/roles/{rol_edge.pk}/").status_code == 204

        rv = RolesViewSet()
        rv.request = SimpleNamespace(user=admin_a)
        with pytest.raises(Exception):
            rv._assert_admin_rol(None)  # noqa: SLF001

        pol_edge = PoliticaAccesoRol.objects.create(
            id_empresa=empresa_a,
            id_rol=Roles.objects.create(id_empresa=empresa_a, nombre_rol="RolPolAct"),
            modulo="finanzas",
            accion="VER",
            permitido=True,
            activo=False,
        )
        assert cli_adm.post(f"/api/core/politicas-acceso/{pol_edge.pk}/activar/").status_code == 200

    def test_cobertura_net_security_permissions_migracion(self, empresa_a, empresa_b, user_a):
        import ipaddress
        import urllib.request
        from urllib.error import HTTPError

        from django.apps import apps as django_apps

        from apps.core.net_security import (
            _NoRedirectHandler,
            _normalizar_ip_candidata,
            _num_proxies_configurado,
            _validar_ip_publica,
            abrir_url_sin_redirects,
        )

        # 1. net_security.py edge lines
        with override_settings(REST_FRAMEWORK={"NUM_PROXIES": "bad"}, NUM_PROXIES="bad"):
            assert _num_proxies_configurado() == 1
        with override_settings(REST_FRAMEWORK={}, NUM_PROXIES=2):
            assert _num_proxies_configurado() == 2

        assert _normalizar_ip_candidata("bad\x00ip") is None
        assert _normalizar_ip_candidata("[::1]:8080") == "::1"
        assert _normalizar_ip_candidata("203.0.113.5:8080") == "203.0.113.5"
        assert _normalizar_ip_candidata("not-an-ip") is None

        with pytest.raises(SSRFValidationError):
            _validar_ip_publica(ipaddress.ip_address("::ffff:127.0.0.1"))
        with pytest.raises(SSRFValidationError):
            _validar_ip_publica(ipaddress.ip_address("100.64.0.1"))
        with pytest.raises(SSRFValidationError):
            validar_url_externa_segura("")
        with pytest.raises(SSRFValidationError):
            validar_url_externa_segura("https://example.com/\x00bad")
        with pytest.raises(SSRFValidationError):
            validar_url_externa_segura("https://./path")
        with override_settings(DEBUG=True):
            assert validar_url_externa_segura("http://127.0.0.1/dev", allow_private_in_dev=True).startswith(
                "http://127."
            )

        with patch("socket.getaddrinfo", return_value=[]):
            with pytest.raises(SSRFValidationError):
                validar_url_externa_segura("https://empty.example.com/")
        with patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("not-an-ip", 443))]):
            with pytest.raises(SSRFValidationError):
                validar_url_externa_segura("https://badip.example.com/")

        handler = _NoRedirectHandler()
        with pytest.raises(HTTPError, match="anti-SSRF"):
            handler.redirect_request(urllib.request.Request("https://8.8.8.8/"), None, 302, "Found", {}, "https://x")
        with patch("apps.core.net_security.build_opener") as mock_opener:
            mock_opener.return_value.open.return_value = SimpleNamespace(status=200)
            res_open = abrir_url_sin_redirects(urllib.request.Request("https://8.8.8.8/"))
            assert res_open.status == 200

        # 2. permissions.py header + query_params + body mismatch edge lines
        u_multi = UsuariosFactory(username="u_qp_edge", email="uqpedge@test.local")
        u_multi.empresas.add(empresa_a, empresa_b)
        _asignar_politica_modulo(u_multi, empresa_a, "finanzas", accion="VER", permitido=True)
        _asignar_politica_modulo(u_multi, empresa_a, "finanzas", accion="CREAR", permitido=True)
        _asignar_politica_modulo(u_multi, empresa_b, "finanzas", accion="CREAR", permitido=False)
        cli = APIClient()
        cli.force_authenticate(user=u_multi)

        assert cli.get("/api/gastos/categorias-gasto/", HTTP_X_EMPRESA_ID="no-uuid").status_code == 403
        assert (
            cli.get(
                "/api/gastos/categorias-gasto/?id_empresa=no-uuid",
                HTTP_X_EMPRESA_ID=str(empresa_a.pk),
            ).status_code
            == 400
        )
        assert (
            cli.post(
                f"/api/gastos/categorias-gasto/?id_empresa={empresa_b.pk}",
                {"nombre_categoria": "QPBloq"},
                format="json",
                HTTP_X_EMPRESA_ID=str(empresa_a.pk),
            ).status_code
            == 403
        )
        assert (
            cli.post(
                "/api/gastos/categorias-gasto/?id_empresa=no-uuid",
                {"nombre_categoria": "BadQP"},
                format="json",
            ).status_code
            == 400
        )
        assert (
            cli.post(
                f"/api/gastos/categorias-gasto/?id_empresa={empresa_a.pk}",
                {"nombre_categoria": "BadBody", "id_empresa": "no-uuid"},
                format="json",
            ).status_code
            == 403
        )
        assert (
            cli.post(
                f"/api/gastos/categorias-gasto/?id_empresa={empresa_a.pk}",
                {"nombre_categoria": "MismatchBody", "id_empresa": str(empresa_b.pk)},
                format="json",
            ).status_code
            == 403
        )
        # Usuario de una sola empresa intentando POST con ?id_empresa=<ajeno>
        cli_a = APIClient()
        cli_a.force_authenticate(user=user_a)
        assert (
            cli_a.post(
                f"/api/gastos/categorias-gasto/?id_empresa={empresa_b.pk}",
                {"nombre_categoria": "CrossQP"},
                format="json",
            ).status_code
            == 403
        )

        # 3. Migración 0034 reversible (forwards y backwards)
        import uuid as _uuid

        mig = importlib.import_module("apps.core.migrations.0034_capability_token_hash")
        tok = CapabilityToken.objects.create(
            empresa=empresa_a, nombre="MigTest", scopes=["crm:read"], creado_por=user_a
        )
        CapabilityToken.objects.filter(pk=tok.pk).update(token=_uuid.uuid4(), token_hash="", token_prefijo="")
        mig.forwards_hash_capability_tokens(django_apps, None)
        tok.refresh_from_db()
        assert tok.token is None and len(tok.token_hash) == 64

        CapabilityToken.objects.filter(pk=tok.pk).update(token=None, token_hash="")
        mig.forwards_hash_capability_tokens(django_apps, None)
        tok.refresh_from_db()
        assert tok.token is None and len(tok.token_hash) == 64

        with patch.object(CapabilityToken, "save") as mock_save:
            mig.backwards_restore_capability_tokens(django_apps, None)
            assert mock_save.called

        # 4. gestion_documental.views non-QuerySet fallback invalid UUID
        from apps.gestion_documental.views import DocumentoViewSet

        doc_vs = DocumentoViewSet()
        qs_fake = MagicMock()
        qs_fake.filter.side_effect = ValueError("not a uuid")
        with patch("apps.gestion_documental.views._empresas", return_value=qs_fake):
            with pytest.raises(Exception):
                doc_vs.subir(
                    SimpleNamespace(
                        FILES={"archivo": SimpleUploadedFile("a.pdf", b"%PDF-1.4", content_type="application/pdf")},
                        data={"empresa_id": "bad-uuid"},
                        user=user_a,
                    )
                )
