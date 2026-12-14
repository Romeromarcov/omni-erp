# Authentication views for Omni ERP
from http.cookies import Morsel
import logging
import time
from typing import Literal

_morsel_reserved: dict[str, str] = getattr(Morsel, "_reserved", {})
_morsel_reserved.setdefault("partitioned", "Partitioned")
_morsel_flags: set[str] = getattr(Morsel, "_flags", set())
_morsel_flags.add("partitioned")

from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from django.contrib.auth import authenticate
from django.utils import timezone
from django_ratelimit.core import is_ratelimited
from django_ratelimit.decorators import ratelimit
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .net_security import get_client_ip, ratelimit_ip_key

logger = logging.getLogger(__name__)

# P1-3: mensaje genérico de lockout — NO debe filtrar si el usuario existe.
LOCKOUT_MESSAGE = (
    "Demasiados intentos fallidos. La cuenta está temporalmente bloqueada; " "intente de nuevo más tarde."
)


def axes_lockout_response(request, credentials=None):
    """
    P1-3: respuesta de lockout para AxesMiddleware (AXES_LOCKOUT_CALLABLE).

    JSON 429 con mensaje genérico — coherente con la API y sin filtrar si el
    usuario existe (el default de axes devuelve HTML 429).
    """
    from django.http import JsonResponse

    return JsonResponse({"error": LOCKOUT_MESSAGE}, status=429)


def _esta_bloqueado_por_axes(request, username) -> bool:
    """
    P1-3: ¿la combinación usuario+IP está bloqueada por django-axes?

    Se consulta ANTES de authenticate() para poder responder 429 explícito.
    (Si no se consultara, AxesStandaloneBackend igual cortaría el login —
    authenticate() devolvería None — pero el cliente vería un 401 ambiguo.)
    """
    from django.conf import settings as django_settings

    if not getattr(django_settings, "AXES_ENABLED", False):
        return False
    from axes.handlers.proxy import AxesProxyHandler

    django_request = getattr(request, "_request", request)
    return AxesProxyHandler.is_locked(django_request, credentials={"username": username})


def _uref(username) -> str:
    """
    M-SEC-11: referencia no reversible de un username para logs.

    Evita escribir credenciales/identificadores en texto plano en los logs
    (que suelen agregarse a sistemas externos). Devuelve un prefijo de hash.
    """
    import hashlib

    if not username:
        return "user=<vacío>"
    digest = hashlib.sha256(str(username).encode("utf-8")).hexdigest()[:12]
    return f"user#{digest}"


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Custom token serializer to include user information"""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)

        # Add custom claims
        token["username"] = user.username
        token["email"] = user.email
        token["first_name"] = user.first_name
        token["last_name"] = user.last_name
        token["is_staff"] = user.is_staff
        token["is_superuser"] = user.is_superuser
        now_ms = int(time.time() * 1000)
        token["session_origin_iat"] = now_ms // 1000
        token["session_origin_iat_ms"] = now_ms

        return token

    def validate(self, attrs):
        data = super().validate(attrs)

        # Add user information to response
        data.update(
            {
                "user": {
                    "id": self.user.id,
                    "username": self.user.username,
                    "email": self.user.email,
                    "first_name": self.user.first_name,
                    "last_name": self.user.last_name,
                    "is_staff": self.user.is_staff,
                    "is_superuser": self.user.is_superuser,
                    "last_login": self.user.last_login,
                    "date_joined": self.user.date_joined,
                }
            }
        )

        return data


class CustomTokenObtainPairView(TokenObtainPairView):
    """Custom token view with additional logging and rate limiting (SEC-07)."""

    serializer_class = CustomTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        # SEC-07: rate limit login attempts (5/min per IP, explicit group name)
        django_request = getattr(request, "_request", request)
        limited = is_ratelimited(
            request=django_request,
            group="omni_erp.token_obtain",
            key=ratelimit_ip_key,
            rate="5/m",
            method="POST",
            increment=True,
        )
        if limited:
            return Response(
                {"error": "Demasiados intentos de login. Espere un momento antes de intentar de nuevo."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        # P1-3: lockout por usuario+IP (django-axes). Mensaje genérico.
        if _esta_bloqueado_por_axes(request, request.data.get("username")):
            return Response(
                {"error": LOCKOUT_MESSAGE},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        response = super().post(request, *args, **kwargs)
        username = request.data.get("username", "unknown")
        if response.status_code == 200:
            user_id = (response.data or {}).get("user", {}).get("id")
            if user_id:
                from .mfa import emitir_mfa_token, usuario_tiene_mfa_activo
                from .models import Usuarios

                user_obj = Usuarios.objects.filter(pk=user_id).first()
                if user_obj is not None and usuario_tiene_mfa_activo(user_obj):
                    logger.info("MFA challenge issued on token endpoint for %s", _uref(username))
                    return Response(
                        {
                            "mfa_requerido": True,
                            "mfa_token": emitir_mfa_token(user_obj.pk),
                            "metodo": "TOTP",
                        },
                        status=status.HTTP_200_OK,
                    )
            logger.info("Successful login for %s", _uref(username))
        else:
            logger.warning("Failed login attempt for %s", _uref(username))
        return response


def _login_rls_context(user):
    """Context manager RLS para serialización y registro de dispositivo tras validar credenciales."""
    from . import rls
    from .viewsets import get_empresas_visible

    if getattr(user, "es_superusuario_omni", False):
        return rls.rls_bypass()
    with rls.rls_bypass():
        visible_ids = list(get_empresas_visible(user).values_list("id_empresa", flat=True))
    return rls.rls_tenant_context(visible_ids)


def _abrir_sesion_caja_si_aplica(
    dispositivo_info: dict, accion_info: dict, user, device_ip: str, device_user_agent: str
) -> None:
    if accion_info["accion"] not in ("abrir_sesion_automatico", "abrir_sesion"):
        return
    try:
        caja_fisica = accion_info["datos"]["caja_fisica"]
        from apps.finanzas.models import SesionCajaFisica

        sesion = SesionCajaFisica.abrir_sesion(
            caja_fisica=caja_fisica,
            usuario=user,
            ip_address=device_ip,
            user_agent=device_user_agent,
        )
        dispositivo_info["sesion_abierta"] = {
            "id_sesion": str(sesion.id_sesion),
            "estado": sesion.estado,
            "fecha_apertura": sesion.fecha_apertura,
            "caja_fisica": {
                "id_caja_fisica": str(caja_fisica.id_caja_fisica),
                "nombre": caja_fisica.nombre,
            },
        }
    except Exception as e:
        logger.error(f"Error abriendo sesión automáticamente: {e}", exc_info=True)
        dispositivo_info["error_sesion"] = "No se pudo abrir la sesión automáticamente."


def _procesar_dispositivo_login(request, user) -> dict | None:
    device_fingerprint = request.data.get("device_fingerprint")
    if not device_fingerprint:
        return None
    device_user_agent = request.data.get("device_user_agent", request.META.get("HTTP_USER_AGENT", ""))
    device_ip = request.data.get("device_ip") or get_client_ip(request)
    try:
        empresa = user.empresas.first()
        sucursal = user.sucursales.first() or user.id_sucursal_predeterminada
        if not (empresa and sucursal):
            logger.warning("%s no tiene empresa o sucursal asignada", _uref(user.username))
            return None

        from .serializers import DispositivoSerializer
        from .utils import detectar_o_registrar_dispositivo, determinar_accion_dispositivo

        dispositivo, dispositivo_creado = detectar_o_registrar_dispositivo(
            fingerprint=device_fingerprint,
            user_agent=device_user_agent,
            ip_address=device_ip,
            empresa=empresa,
            sucursal=sucursal,
            usuario=user,
        )
        accion_info = determinar_accion_dispositivo(dispositivo, user)
        dispositivo_serializado = DispositivoSerializer(dispositivo).data
        dispositivo_info: dict = {
            "id_dispositivo": str(dispositivo.id_dispositivo),
            "nombre_dispositivo": dispositivo.nombre_dispositivo,
            "creado": dispositivo_creado,
            "accion": accion_info["accion"],
            "mensaje": accion_info["mensaje"],
            "datos": {},
        }

        if accion_info["accion"] in ["abrir_sesion", "abrir_sesion_automatico"]:
            from apps.finanzas.serializers import CajaFisicaSerializer

            dispositivo_info["datos"] = {
                "caja_fisica": CajaFisicaSerializer(accion_info["datos"]["caja_fisica"]).data,
                "dispositivo": dispositivo_serializado,
            }
        elif accion_info["accion"] == "sesion_activa":
            from apps.finanzas.serializers import CajaFisicaSerializer, SesionCajaFisicaSerializer

            dispositivo_info["datos"] = {
                "caja_fisica": CajaFisicaSerializer(accion_info["datos"]["caja_fisica"]).data,
                "sesion": SesionCajaFisicaSerializer(accion_info["datos"]["sesion"]).data,
            }
        elif accion_info["accion"] == "preguntar_caja":
            dispositivo_info["datos"] = {
                "dispositivo": dispositivo_serializado,
                "empresa": {
                    "id_empresa": str(accion_info["datos"]["empresa"].id_empresa),
                    "nombre_comercial": accion_info["datos"]["empresa"].nombre_comercial,
                },
                "sucursal": {
                    "id_sucursal": str(accion_info["datos"]["sucursal"].id_sucursal),
                    "nombre": accion_info["datos"]["sucursal"].nombre,
                },
                "user_agent": accion_info["datos"]["user_agent"],
                "ip_address": accion_info["datos"]["ip_address"],
            }

        _abrir_sesion_caja_si_aplica(dispositivo_info, accion_info, user, device_ip, device_user_agent)
        return dispositivo_info
    except Exception as e:
        logger.error(f"Error procesando dispositivo: {e}", exc_info=True)
        return {"error": "Error interno al procesar el dispositivo."}


MAX_ABSOLUTE_SESSION_SECONDS = 14 * 86400


def _revoked_cache_key(user_id) -> str:
    return f"omni_auth_revoked_ms:{user_id}"


def revocar_tokens_usuario(user) -> int:
    """Revoca todos los refresh tokens emitidos para ``user`` (blacklist + marca temporal de corte)."""
    from django.core.cache import cache

    from . import rls

    user_id = getattr(user, "pk", user)
    if not user_id:
        return 0

    now_ms = int(time.time() * 1000)
    cache.set(_revoked_cache_key(user_id), now_ms, timeout=MAX_ABSOLUTE_SESSION_SECONDS)

    revocados = 0
    try:
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

        with rls.rls_bypass():
            for out_token in OutstandingToken.objects.filter(user_id=user_id):
                _, created = BlacklistedToken.objects.get_or_create(token=out_token)
                if created:
                    revocados += 1
    except Exception as exc:  # noqa: BLE001 — fallback defensivo si token_blacklist no está disponible
        logger.warning("revocar_tokens_usuario: no se pudieron blacklistear OutstandingTokens: %s", exc)
    return revocados


def _set_refresh_cookie(response: Response, token_str: str) -> Response:
    from datetime import timedelta
    from typing import Literal

    from django.conf import settings as django_settings

    cookie_secure = not django_settings.DEBUG
    raw_samesite = getattr(django_settings, "REFRESH_TOKEN_COOKIE_SAMESITE", "Lax")
    cookie_samesite: Literal["Lax", "Strict", "None"] = "Lax"
    if raw_samesite == "Strict":
        cookie_samesite = "Strict"
    elif raw_samesite == "None":
        cookie_samesite = "None"
    lifetime = django_settings.SIMPLE_JWT.get("REFRESH_TOKEN_LIFETIME")
    cookie_max_age = int(lifetime.total_seconds()) if isinstance(lifetime, timedelta) else 7 * 86400
    response.set_cookie(
        key="refresh_token",
        value=token_str,
        max_age=cookie_max_age,
        httponly=True,
        secure=cookie_secure,
        samesite=cookie_samesite,
        path="/api/auth/",
    )
    if cookie_samesite == "None" and cookie_secure and "refresh_token" in response.cookies:
        response.cookies["refresh_token"]["partitioned"] = True
    return response


def emitir_sesion_login_response(request, user) -> Response:
    """Emite JWT access + httpOnly refresh cookie + info de dispositivo para ``user``."""
    refresh = RefreshToken.for_user(user)
    now_ms = int(time.time() * 1000)
    refresh["session_origin_iat"] = now_ms // 1000
    refresh["session_origin_iat_ms"] = now_ms
    user.last_login = timezone.now()
    user.save(update_fields=["last_login"])

    from .serializers import UsuariosSerializer

    with _login_rls_context(user):
        user_data = UsuariosSerializer(user, context={"request": request}).data
        dispositivo_info = _procesar_dispositivo_login(request, user)

    response_data = {"access": str(refresh.access_token), "user": user_data}
    if dispositivo_info:
        response_data["dispositivo"] = dispositivo_info

    response = Response(response_data, status=status.HTTP_200_OK)
    return _set_refresh_cookie(response, str(refresh))


def _delete_refresh_cookie(response: Response) -> Response:
    from django.conf import settings as django_settings

    raw_samesite = str(getattr(django_settings, "REFRESH_TOKEN_COOKIE_SAMESITE", "Lax"))
    cookie_samesite: Literal["Strict", "Lax", "None"] = "Lax"
    if raw_samesite == "Strict":
        cookie_samesite = "Strict"
    elif raw_samesite == "None":
        cookie_samesite = "None"
    response.delete_cookie("refresh_token", path="/api/auth/", samesite=cookie_samesite)
    if cookie_samesite == "None" and not django_settings.DEBUG and "refresh_token" in response.cookies:
        response.cookies["refresh_token"]["secure"] = True
        response.cookies["refresh_token"]["partitioned"] = True
    return response


@ratelimit(key=ratelimit_ip_key, rate="5/m", method="POST", block=False, group="omni_erp.login")
@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    """
    Login endpoint that returns JWT tokens and maneja detección de dispositivos.
    SEC-07: Rate-limited to 5 POST requests per minute per IP.
    """
    if getattr(request, "limited", False):
        return Response(
            {"error": "Demasiados intentos de login. Espere un momento antes de intentar de nuevo."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    username = request.data.get("username")
    password = request.data.get("password")

    if not username or not password:
        logger.warning("Username or password missing in request data")
        return Response({"error": "Username and password are required"}, status=status.HTTP_400_BAD_REQUEST)

    if _esta_bloqueado_por_axes(request, username):
        logger.warning("Login bloqueado por axes para %s", _uref(username))
        return Response({"error": LOCKOUT_MESSAGE}, status=status.HTTP_429_TOO_MANY_REQUESTS)

    user = authenticate(
        request=getattr(request, "_request", request),
        username=username,
        password=password,
    )

    if user is None:
        logger.warning("Failed login attempt for %s", _uref(username))
        return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

    if not user.is_active:
        logger.warning("Login attempt for inactive %s", _uref(username))
        return Response({"error": "User account is disabled"}, status=status.HTTP_401_UNAUTHORIZED)

    from .mfa import emitir_mfa_token, usuario_tiene_mfa_activo

    if usuario_tiene_mfa_activo(user):
        logger.info("MFA challenge issued for %s", _uref(username))
        return Response(
            {
                "mfa_requerido": True,
                "mfa_token": emitir_mfa_token(user.pk),
                "metodo": "TOTP",
            },
            status=status.HTTP_200_OK,
        )

    logger.info("Successful login for %s", _uref(username))
    return emitir_sesion_login_response(request, user)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """
    Logout endpoint that blacklists the refresh token and clears the httpOnly cookie.
    SEC-03: reads refresh from cookie first, falls back to body.
    """
    try:
        # SEC-03: read from cookie first, then body
        refresh_token_str = request.COOKIES.get("refresh_token") or request.data.get("refresh")
        if refresh_token_str:
            token = RefreshToken(refresh_token_str)
            token.blacklist()

        logger.info("%s logged out successfully", _uref(request.user.username))

        response = Response({"message": "Successfully logged out"}, status=status.HTTP_200_OK)
        # SEC-03: clear the httpOnly cookie on logout
        return _delete_refresh_cookie(response)
    except Exception as e:
        logger.error("Logout error for %s: %s", _uref(request.user.username), str(e))
        return Response({"error": "Error during logout"}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_profile_view(request):
    """
    Get current user profile information
    """
    user = request.user

    from .serializers import UsuariosSerializer

    user_data = UsuariosSerializer(user, context={"request": request}).data
    return Response(user_data, status=status.HTTP_200_OK)


@api_view(["PUT"])
@permission_classes([IsAuthenticated])
def update_profile_view(request):
    """
    Update current user profile information
    """
    user = request.user

    # Update allowed fields
    allowed_fields = ["first_name", "last_name", "email"]
    updated_fields = []

    for field in allowed_fields:
        if field in request.data:
            setattr(user, field, request.data[field])
            updated_fields.append(field)

    if updated_fields:
        user.save(update_fields=updated_fields)
        logger.info("%s updated profile fields: %s", _uref(user.username), updated_fields)

    return Response(
        {
            "message": "Profile updated successfully",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "is_staff": user.is_staff,
                "is_superuser": user.is_superuser,
                "last_login": user.last_login,
                "date_joined": user.date_joined,
            },
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password_view(request):
    """Change user password and invalidate all existing tokens."""
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError as DjangoValidationError

    user = request.user
    old_password = request.data.get("old_password")
    new_password = request.data.get("new_password")

    if not old_password or not new_password:
        return Response({"error": "Both old and new passwords are required"}, status=status.HTTP_400_BAD_REQUEST)

    if not user.check_password(old_password):
        return Response({"error": "Current password is incorrect"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        validate_password(new_password, user)
    except DjangoValidationError as e:
        return Response({"error": list(e.messages)}, status=status.HTTP_400_BAD_REQUEST)

    user.set_password(new_password)
    user.save(update_fields=["password"])

    # Invalidar TODOS los OutstandingToken activos del usuario (cookie, body y otras sesiones)
    revocar_tokens_usuario(user)

    for candidate_token in {request.COOKIES.get("refresh_token"), request.data.get("refresh")}:
        if candidate_token:
            try:
                RefreshToken(candidate_token).blacklist()
            except Exception as exc:  # noqa: BLE001 — token ya inválido/blacklisteado
                logger.warning("change_password: no se pudo blacklistear el refresh token: %s", exc)

    logger.info("%s changed password successfully", _uref(user.username))
    response = Response({"message": "Password changed successfully"}, status=status.HTTP_200_OK)
    return _delete_refresh_cookie(response)


@api_view(["POST"])
@permission_classes([AllowAny])
def refresh_token_view(request):
    """
    Refresh JWT access token.
    SEC-03: Reads refresh token from httpOnly cookie first; falls back to request body
    for backward compatibility during migration period.
    On success, issues a new refresh token via httpOnly cookie (if ROTATE_REFRESH_TOKENS).
    """
    from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

    from django.conf import settings as django_settings

    # M-SEC-13: rate-limit del refresh (por IP) para frenar abuso de tokens.
    django_request = getattr(request, "_request", request)
    if is_ratelimited(
        request=django_request,
        group="omni_erp.token_refresh",
        key=ratelimit_ip_key,
        rate="20/m",
        method="POST",
        increment=True,
    ):
        return Response(
            {"error": "Demasiadas solicitudes de refresh. Espere un momento."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    # SEC-03: prefer cookie over body
    refresh_token_str = request.COOKIES.get("refresh_token") or request.data.get("refresh")
    if not refresh_token_str:
        return Response({"error": "Refresh token is required"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        from django.core.cache import cache

        from . import rls
        from .models import Usuarios

        refresh = RefreshToken(refresh_token_str)
        user_id_claim = django_settings.SIMPLE_JWT.get("USER_ID_CLAIM", "user_id")
        user_id = refresh.payload.get(user_id_claim)

        with rls.rls_bypass():
            user_active = bool(user_id and Usuarios.objects.filter(pk=user_id, is_active=True).exists())
        if not user_active:
            try:
                refresh.blacklist()
            except Exception:  # noqa: BLE001
                pass
            resp_inactivo = Response(
                {"error": "User account is disabled or invalid"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
            return _delete_refresh_cookie(resp_inactivo)

        now_ms = int(time.time() * 1000)
        now_sec = now_ms // 1000
        raw_origin = refresh.payload.get("session_origin_iat")
        raw_iat = refresh.payload.get("iat")
        origin_iat = int(raw_origin) if raw_origin is not None else (int(raw_iat) if raw_iat is not None else now_sec)
        max_session = int(getattr(django_settings, "ABSOLUTE_SESSION_LIFETIME_SECONDS", MAX_ABSOLUTE_SESSION_SECONDS))
        if (now_sec - origin_iat) > max_session:
            try:
                refresh.blacklist()
            except Exception:  # noqa: BLE001
                pass
            resp_expired = Response(
                {"error": "Session maximum lifetime exceeded"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
            return _delete_refresh_cookie(resp_expired)

        revoked_ms = cache.get(_revoked_cache_key(user_id))
        token_origin_ms = refresh.payload.get("session_origin_iat_ms")
        if token_origin_ms is None and raw_iat is not None:
            token_origin_ms = int(raw_iat) * 1000
        if revoked_ms is not None and token_origin_ms is not None and int(token_origin_ms) <= int(revoked_ms):
            try:
                refresh.blacklist()
            except Exception:  # noqa: BLE001
                pass
            resp_revoked = Response(
                {"error": "Refresh token has been revoked"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
            return _delete_refresh_cookie(resp_revoked)

        data = {"access": str(refresh.access_token)}

        rotate = django_settings.SIMPLE_JWT.get("ROTATE_REFRESH_TOKENS", False)
        blacklist_after = django_settings.SIMPLE_JWT.get("BLACKLIST_AFTER_ROTATION", False)

        response = Response(data, status=status.HTTP_200_OK)

        if rotate:
            if blacklist_after:
                refresh.blacklist()
            refresh.set_jti()
            refresh.set_exp()
            refresh["session_origin_iat"] = origin_iat
            if token_origin_ms is not None:
                refresh["session_origin_iat_ms"] = int(token_origin_ms)
            new_refresh_str = str(refresh)
            _set_refresh_cookie(response, new_refresh_str)

        return response
    except (TokenError, InvalidToken) as e:
        logger.warning(f"Token refresh failed: {e}")
        return _delete_refresh_cookie(
            Response({"error": "Invalid or expired refresh token"}, status=status.HTTP_401_UNAUTHORIZED)
        )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def verify_token_view(request):
    """
    Verify if the current token is valid
    """
    return Response(
        {
            "valid": True,
            "user": {
                "id": request.user.id,
                "username": request.user.username,
                "email": request.user.email,
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
            },
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def dispositivo_accion_view(request):
    """
    Maneja acciones relacionadas con dispositivos (crear caja física, no preguntar más, etc.)
    """
    accion = request.data.get("accion")
    id_dispositivo = request.data.get("id_dispositivo")

    if not accion or not id_dispositivo:
        return Response({"error": "Se requieren accion e id_dispositivo"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        from .models import Dispositivo

        dispositivo = Dispositivo.objects.get(id_dispositivo=id_dispositivo, creado_por=request.user)
    except Dispositivo.DoesNotExist:
        return Response(
            {"error": "Dispositivo no encontrado o no pertenece al usuario"}, status=status.HTTP_404_NOT_FOUND
        )

    if accion == "crear_caja_fisica":
        # Crear caja física para el dispositivo
        nombre_caja = request.data.get("nombre_caja")
        tipo_caja = request.data.get("tipo_caja", "VENTA")

        if not nombre_caja:
            return Response(
                {"error": "Se requiere nombre_caja para crear la caja física"}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            from apps.finanzas.models import CajaFisica

            # Verificar permisos
            if not dispositivo.puede_crear_caja_fisica:
                return Response(
                    {"error": "No tienes permisos para crear cajas físicas"}, status=status.HTTP_403_FORBIDDEN
                )

            # Crear la caja física
            caja_fisica = CajaFisica.objects.create(
                nombre=nombre_caja,
                tipo_caja=tipo_caja,
                empresa=dispositivo.empresa,
                sucursal=dispositivo.sucursal,
                identificador_dispositivo=dispositivo.fingerprint,
                activa=True,
                nombre_dispositivo=dispositivo.nombre_dispositivo,
                tipo_dispositivo="PC",  # Default to PC
                requiere_sesion_activa=True,
            )

            # Crear la asociación usuario-caja física
            from apps.finanzas.models import CajaFisicaUsuario

            CajaFisicaUsuario.objects.create(
                usuario=request.user,
                caja_fisica=caja_fisica,
                puede_abrir_sesion=True,
                puede_cerrar_sesion=True,
                es_predeterminada=True,  # Hacerla predeterminada para este usuario
            )

            # Asociar al dispositivo
            dispositivo.caja_fisica = caja_fisica
            dispositivo.save()

            # Abrir sesión automáticamente
            from apps.finanzas.models import SesionCajaFisica

            sesion = SesionCajaFisica.abrir_sesion(
                caja_fisica=caja_fisica,
                usuario=request.user,
                ip_address=get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
            )

            return Response(
                {
                    "success": True,
                    "mensaje": f'Caja física "{nombre_caja}" creada y sesión abierta',
                    "caja_fisica": {
                        "id_caja_fisica": str(caja_fisica.id_caja_fisica),
                        "nombre": caja_fisica.nombre,
                        "tipo_caja": caja_fisica.tipo_caja,
                    },
                    "sesion": {
                        "id_sesion": str(sesion.id_sesion),
                        "estado": sesion.estado,
                        "fecha_apertura": sesion.fecha_apertura,
                    },
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as e:
            logger.error(f"Error creando caja física: {e}", exc_info=True)
            return Response(
                {"error": "Error interno al crear la caja física. Contacte al administrador."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    elif accion == "no_preguntar_caja":
        # Marcar que no se pregunte más por caja física
        dispositivo.marcar_no_preguntar_caja()
        dispositivo.save()

        return Response(
            {"success": True, "mensaje": "No se volverá a preguntar por caja física para este dispositivo"},
            status=status.HTTP_200_OK,
        )

    elif accion == "abrir_sesion":
        # Abrir sesión en la caja física asociada
        if not dispositivo.tiene_caja_fisica:
            return Response(
                {"error": "El dispositivo no tiene caja física asociada"}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            from django.core.exceptions import ValidationError as DjangoValidationError

            from apps.finanzas.models import SesionCajaFisica

            sesion = SesionCajaFisica.abrir_sesion(
                caja_fisica=dispositivo.caja_fisica,
                usuario=request.user,
                ip_address=get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
            )

            return Response(
                {
                    "success": True,
                    "mensaje": f"Sesión abierta en {dispositivo.caja_fisica.nombre}",
                    "sesion": {
                        "id_sesion": str(sesion.id_sesion),
                        "estado": sesion.estado,
                        "fecha_apertura": sesion.fecha_apertura,
                        "caja_fisica": {
                            "id_caja_fisica": str(dispositivo.caja_fisica.id_caja_fisica),
                            "nombre": dispositivo.caja_fisica.nombre,
                        },
                    },
                },
                status=status.HTTP_200_OK,
            )

        except (DjangoValidationError, ValueError) as exc:
            msg = "; ".join(exc.messages) if hasattr(exc, "messages") else str(exc)
            return Response({"error": msg}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error abriendo sesión: {e}", exc_info=True)
            return Response(
                {"error": "Error interno al abrir la sesión. Contacte al administrador."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    else:
        return Response({"error": f'Acción "{accion}" no reconocida'}, status=status.HTTP_400_BAD_REQUEST)
