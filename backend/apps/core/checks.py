"""Django system checks de seguridad de despliegue (Plan 12 Ola F2 — A3-P0-05)."""

from __future__ import annotations

import os

from django.conf import settings
from django.core.checks import Error, Tags, register


@register(Tags.security, deploy=True)
def check_production_rls_role_not_superuser(app_configs, **kwargs):
    """Falla cerrado en ``check --deploy`` en producción si la BD salta RLS."""
    if os.environ.get("DJANGO_ENV") != "prod":
        return []
    if not getattr(settings, "RLS_ENABLED", False):
        return []
    if os.environ.get("SKIP_RLS_ROLE_CHECK", "").lower() in ("1", "true", "yes", "on"):
        return []

    from . import rls

    try:
        bypasses = rls.current_role_bypasses_rls()
    except Exception as exc:  # noqa: BLE001
        return [
            Error(
                f"No se pudo verificar el rol PostgreSQL para RLS en producción: {type(exc).__name__}.",
                id="omni.E001",
            )
        ]

    if bypasses:
        return [
            Error(
                "DATABASE_URL en producción conecta con un rol PostgreSQL SUPERUSER o BYPASSRLS mientras "
                "RLS_ENABLED=True. Configure el rol dedicado 'omni_app' (NOSUPERUSER NOBYPASSRLS).",
                hint="Ejecute 'python manage.py configurar_rol_rls --aplicar' y actualice DATABASE_URL.",
                id="omni.E001",
            )
        ]
    return []
