from .settings_base import *  # noqa: F403

DEBUG = False

# Ola 1 (fail-closed): CRYPTOGRAPHY_KEY explícita obligatoria en producción.
if not globals().get("CRYPTOGRAPHY_KEY"):
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured(
        "CRYPTOGRAPHY_KEY debe configurarse explícitamente en producción "
        "(no se permite derivar clave Fernet desde SECRET_KEY)."
    )

# RLS habilitado por defecto en producción.
RLS_ENABLED = os.environ.get("RLS_ENABLED", "True").lower() in ("1", "true", "yes", "on")

# M-SEC-14: ALLOWED_HOSTS no puede quedar vacío en producción. Fail-closed.
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h.strip()]
if os.environ.get("RAILWAY_ENVIRONMENT"):
    # Solo dominios explícitos inyectados por Railway (sin wildcards .up.railway.app/.railway.app)
    # más localhost/127.0.0.1 para el HEALTHCHECK local del contenedor.
    for _rh in (
        "localhost",
        "127.0.0.1",
        os.environ.get("RAILWAY_PUBLIC_DOMAIN", "").strip(),
        os.environ.get("RAILWAY_PRIVATE_DOMAIN", "").strip(),
    ):
        if _rh and _rh not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(_rh)
if not ALLOWED_HOSTS:
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured(
        "DJANGO_ALLOWED_HOSTS debe definir al menos un host en producción " "(ej: 'midominio.com,www.midominio.com')."
    )

# CSRF — solo orígenes explícitos por env o hosts concretos configurados (sin wildcards).
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
for _host in ALLOWED_HOSTS:
    if not _host or _host in ("localhost", "127.0.0.1") or _host.endswith(".railway.internal"):
        continue
    if _host.startswith("."):
        continue
    _origin = f"https://{_host}"
    if _origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_origin)

_railway_frontend = os.environ.get("RAILWAY_FRONTEND_DOMAIN", "").strip()
if _railway_frontend:
    _fe_origin = _railway_frontend if _railway_frontend.startswith("http") else f"https://{_railway_frontend}"
    if _fe_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_fe_origin)

# CORS — solo orígenes explícitos en producción
CORS_ALLOW_ALL_ORIGINS = False

if CORS_ALLOW_ALL_ORIGINS:
    raise ValueError(
        "CORS_ALLOW_ALL_ORIGINS=True no está permitido en producción. "
        "Verifique que DEBUG=False y que settings_prod.py esté siendo cargado correctamente."
    )
CORS_ALLOWED_ORIGINS = [
    origin.strip() for origin in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",") if origin.strip()
]
if _railway_frontend:
    _fe_origin = _railway_frontend if _railway_frontend.startswith("http") else f"https://{_railway_frontend}"
    if _fe_origin not in CORS_ALLOWED_ORIGINS:
        CORS_ALLOWED_ORIGINS.append(_fe_origin)

# Shells nativos (sin 'https://localhost' abierto en producción).
if os.environ.get("CORS_NATIVE_SHELLS", "True").lower() in ("1", "true", "yes", "on"):
    for _native_origin in ("app://omni", "capacitor://localhost"):
        if _native_origin not in CORS_ALLOWED_ORIGINS:
            CORS_ALLOWED_ORIGINS.append(_native_origin)

# HTTPS security headers
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Ola 1: 1 reverse proxy confiable delante de Uvicorn en producción (Railway / Nginx)
AXES_IPWARE_PROXY_COUNT = int(os.environ.get("NUM_PROXIES", "1"))
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    "NUM_PROXIES": int(os.environ.get("NUM_PROXIES", "1")),
}

SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "DENY"

# Logs solo INFO en producción (no DEBUG)
LOGGING["handlers"]["console"]["level"] = "INFO"  # type: ignore[index]

# ── Sentry (GAP-10) ─────────────────────────────────────────────────────────
# Configurar SENTRY_DSN en el entorno de producción para habilitar el monitoreo.
# Si SENTRY_DSN no está definido, Sentry permanece deshabilitado.
_SENTRY_DSN = os.environ.get("SENTRY_DSN", "")
if _SENTRY_DSN:
    import sentry_sdk
    from sentry_sdk.integrations.django import DjangoIntegration
    from sentry_sdk.integrations.celery import CeleryIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration
    import logging as _logging

    sentry_sdk.init(
        dsn=_SENTRY_DSN,
        integrations=[
            DjangoIntegration(
                transaction_style="url",
                middleware_spans=True,
                signals_spans=False,
            ),
            CeleryIntegration(monitor_beat_tasks=True),
            LoggingIntegration(
                level=_logging.INFO,  # captura INFO y superiores como breadcrumbs
                event_level=_logging.ERROR,  # envía ERROR y superiores como eventos
            ),
        ],
        # Porcentaje de transacciones enviadas a Sentry Performance.
        # Ajustar según el tráfico real en producción.
        traces_sample_rate=float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "0.1")),
        # Porcentaje de sesiones de usuario capturadas.
        profiles_sample_rate=float(os.environ.get("SENTRY_PROFILES_SAMPLE_RATE", "0.05")),
        environment="production",
        send_default_pii=False,  # SEC: nunca enviar datos personales identificables
    )
