"""Middleware de contexto RLS (P0-1 del plan de hardening).

Fija, por request HTTP autenticado, el conjunto de empresas visibles y el flag
de bypass en la conexión PostgreSQL, de modo que las políticas Row Level
Security filtren a nivel de base de datos. Ver ``apps/core/rls.py``.

La autenticación de la API es JWT (DRF la resuelve en la vista, no en
``AuthenticationMiddleware``), por lo que este middleware resuelve el usuario
del token por su cuenta para no depender del tipo de endpoint.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.core.exceptions import MiddlewareNotUsed
from django.utils import translation
from django.utils.cache import patch_vary_headers

from . import rls
from .i18n import DEFAULT_LANGUAGE, normalizar_idioma, parse_accept_language

logger = logging.getLogger("apps")


class LocaleMiddleware:
    """Activa el idioma de Django (``es`` / ``en``) por request según ``Accept-Language`` o usuario/empresa."""

    def __init__(self, get_response):
        self.get_response = get_response

    @staticmethod
    def _resolver_idioma(request) -> str:
        header = request.META.get("HTTP_ACCEPT_LANGUAGE", "")
        lang = parse_accept_language(header)
        if lang:
            return lang

        user = getattr(request, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            pref_user = normalizar_idioma(getattr(user, "idioma", None))
            if pref_user:
                return pref_user

        return normalizar_idioma(getattr(settings, "LANGUAGE_CODE", DEFAULT_LANGUAGE)) or DEFAULT_LANGUAGE

    def __call__(self, request):
        lang = self._resolver_idioma(request)
        translation.activate(lang)
        request.LANGUAGE_CODE = lang
        try:
            response = self.get_response(request)
        finally:
            translation.deactivate()
        if response is not None:
            response.setdefault("Content-Language", lang)
            patch_vary_headers(response, ("Accept-Language",))
        return response


class RLSContextMiddleware:
    """Aplica el contexto RLS según el usuario autenticado del request."""

    def __init__(self, get_response):
        self.get_response = get_response
        if not getattr(settings, "RLS_ENABLED", False):
            # Sin RLS activo el middleware se descarta limpiamente; el signal
            # de default sigue garantizando conexiones consistentes.
            raise MiddlewareNotUsed()

    def __call__(self, request):
        from .viewsets import iniciar_cache_empresas_visible, limpiar_cache_empresas_visible

        cache_token = iniciar_cache_empresas_visible()
        response = None
        try:
            self._apply_context(request)
            response = self.get_response(request)
            return response
        finally:
            limpiar_cache_empresas_visible(cache_token)
            # En respuestas en streaming (SSE) el cuerpo se genera DESPUÉS de
            # salir de este middleware; resetear aquí dejaría al generador sin
            # contexto RLS (perdería el aislamiento o quedaría sin tenant).
            # Con CONN_MAX_AGE=0 la conexión se cierra al terminar el stream, así
            # que no reseteamos. Si se habilita pooling/pgbouncer habrá que fijar
            # el contexto dentro del generador (ver docs/planes/05-seguridad-hardening.md).
            if response is None or not getattr(response, "streaming", False):
                rls.apply_system_default()

    def _apply_context(self, request) -> None:
        # Garantiza punto de partida limpio antes de consultar tablas de autenticación.
        rls.apply_system_default()
        bypass = False
        empresa_ids: list = []
        try:
            # Solo la resolución de credenciales/membresía corre bajo bypass para poder
            # leer CapabilityToken / usuarios_empresas aunque la conexión arranque fail-closed.
            with rls.rls_bypass():
                user = self._resolve_user(request)
                if user is not None and getattr(user, "is_authenticated", False):
                    if getattr(user, "es_superusuario_omni", False):
                        bypass = True
                    else:
                        from .viewsets import get_empresas_visible

                        empresa_ids = list(get_empresas_visible(user).values_list("id_empresa", flat=True))
        finally:
            rls.apply_context(empresa_ids, bypass=bypass)

    @staticmethod
    def _resolve_user(request):
        user = getattr(request, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            return user
        # 1. Resolver vía JWT (la API no usa sesión).
        try:
            from rest_framework_simplejwt.authentication import JWTAuthentication

            result = JWTAuthentication().authenticate(request)
        except Exception:
            result = None
        if result is not None:
            return result[0]
        # 2. Resolver vía CapabilityToken (servicios máquina-a-máquina).
        try:
            from .capability_auth import resolve_capability_principal

            cap = resolve_capability_principal(request, mark_used=False)
        except Exception:
            return None
        if cap is not None:
            return cap[0]
        return None
