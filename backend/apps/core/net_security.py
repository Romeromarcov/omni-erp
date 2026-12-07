"""Utilidades de seguridad de red: IP real detrás de proxy y protección anti-SSRF.

Centraliza:
1. ``get_client_ip(request)``: extracción de IP real del cliente respetando
   ``REST_FRAMEWORK['NUM_PROXIES']`` (p. ej. 1 en Railway/Nginx) para evitar
   spoofing trivial de la cabecera ``X-Forwarded-For``.
2. ``validar_url_externa_segura(url)``: validación estricta (fail-closed) contra
   SSRF — solo ``http``/``https``, resolución DNS con rechazo de rangos
   privados, loopback, link-local (metadata AWS/GCP/Railway ``169.254.0.0/16``),
   CGNAT, multicast, reservados y dominios internos (``.internal``, ``.local``,
   ``localhost``).
3. Helpers para peticiones HTTP salientes sin redirecciones inseguras.
"""

from __future__ import annotations

import ipaddress
import os
import re
import socket
import urllib.request as _urllib_request
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

_STDLIB_URLOPEN = _urllib_request.urlopen

from django.conf import settings

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_BLOCKED_HOST_SUFFIXES = (".internal", ".local", ".localhost", ".localdomain")
_CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")
_METADATA_NET = ipaddress.ip_network("169.254.0.0/16")


class SSRFValidationError(ValueError):
    """Error lanzado cuando una URL externa no supera la validación anti-SSRF."""


def _num_proxies_configurado(num_proxies: int | None = None) -> int:
    if num_proxies is not None:
        return max(0, int(num_proxies))
    rf_cfg = getattr(settings, "REST_FRAMEWORK", None)
    if isinstance(rf_cfg, dict) and rf_cfg.get("NUM_PROXIES") is not None:
        try:
            return max(0, int(rf_cfg["NUM_PROXIES"]))
        except (TypeError, ValueError):
            return 1
    try:
        return max(0, int(getattr(settings, "NUM_PROXIES", 1)))
    except (TypeError, ValueError):
        return 1


def _normalizar_ip_candidata(raw: str) -> str | None:
    candidato = str(raw or "").strip()
    if not candidato or _CONTROL_CHARS_RE.search(candidato):
        return None
    if candidato.startswith("[") and "]" in candidato:
        candidato = candidato[1 : candidato.index("]")]
    elif candidato.count(":") == 1 and "." in candidato:
        # Formato IPv4:puerto enviado por algunos proxies.
        candidato = candidato.split(":", 1)[0]
    try:
        return str(ipaddress.ip_address(candidato))
    except ValueError:
        return None


def get_client_ip(request: Any, *, num_proxies: int | None = None) -> str:
    """Extrae la IP real del cliente considerando ``NUM_PROXIES`` proxies confiables.

    Cuando ``NUM_PROXIES=1`` (Railway / Nginx delante de Uvicorn), toma la última
    IP añadida por el proxy confiable en ``HTTP_X_FORWARDED_FOR`` (contando desde
    la derecha), evitando que un cliente falsifique la primera entrada.
    """
    meta = getattr(request, "META", None) or {}
    remote_raw = str(meta.get("REMOTE_ADDR") or "").strip()
    remote_ip = _normalizar_ip_candidata(remote_raw) or remote_raw

    proxies = _num_proxies_configurado(num_proxies)
    if proxies <= 0:
        return remote_ip

    xff = meta.get("HTTP_X_FORWARDED_FOR")
    if isinstance(xff, str) and xff.strip():
        partes = [p.strip() for p in xff.split(",") if p.strip()]
        if partes:
            idx = max(0, len(partes) - proxies)
            ip_xff = _normalizar_ip_candidata(partes[idx])
            if ip_xff:
                return ip_xff

    return remote_ip


def ratelimit_ip_key(group: str, request: Any) -> str:
    """Callable ``key`` para ``django-ratelimit`` usando ``get_client_ip``."""
    return get_client_ip(request) or "127.0.0.1"


def _validar_ip_publica(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        _validar_ip_publica(ip.ipv4_mapped)
        return
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
        or not ip.is_global
    ):
        raise SSRFValidationError(f"Destino externo no permitido (IP interna / no pública): {ip}")
    if isinstance(ip, ipaddress.IPv4Address) and (ip in _METADATA_NET or ip in _CGNAT_NET):
        raise SSRFValidationError(f"Destino externo no permitido (IP interna / rango restringido): {ip}")


def validar_url_externa_segura(
    url: str,
    *,
    allow_private_in_dev: bool | None = None,
    require_https: bool = False,
) -> str:
    """Valida que ``url`` apunte a un destino público seguro (anti-SSRF, fail-closed).

    Args:
        url: URL HTTP/HTTPS destino.
        allow_private_in_dev: Opt-in explícito para permitir hosts privados/locales
            únicamente cuando ``settings.DEBUG`` es ``True``. Por defecto ``False``
            (fail-closed), salvo que ``settings.ALLOW_PRIVATE_URLS_IN_DEV=True`` en dev.
        require_https: Si es ``True``, rechaza ``http://`` y exige ``https://``.

    Returns:
        URL normalizada (stripped) si pasa todas las comprobaciones.

    Raises:
        SSRFValidationError (subclase de ``ValueError``) si la URL es insegura.
    """
    if not isinstance(url, str) or not url.strip():
        raise SSRFValidationError("URL externa vacía o inválida.")
    limpia = url.strip()
    if _CONTROL_CHARS_RE.search(limpia):
        raise SSRFValidationError("URL externa contiene caracteres de control no permitidos.")

    parsed = urlparse(limpia)
    esquemas = ("https",) if require_https else ("http", "https")
    if parsed.scheme.lower() not in esquemas:
        raise SSRFValidationError(f"Esquema de URL no permitido: {parsed.scheme!r}")

    raw_host = parsed.hostname
    if not raw_host:
        raise SSRFValidationError("URL externa sin host válido.")
    host = raw_host.rstrip(".").lower()
    if not host:
        raise SSRFValidationError("URL externa sin host válido.")

    if allow_private_in_dev is None:
        allow_private = bool(
            getattr(settings, "DEBUG", False) and getattr(settings, "ALLOW_PRIVATE_URLS_IN_DEV", False)
        )
    else:
        allow_private = bool(allow_private_in_dev and getattr(settings, "DEBUG", False))

    if allow_private:
        return limpia

    if host == "localhost" or host.endswith(_BLOCKED_HOST_SUFFIXES):
        raise SSRFValidationError(f"Host interno o local no permitido: {host}")

    # Si es literal IP, validarlo inmediatamente antes incluso de resolver DNS.
    try:
        ip_literal = ipaddress.ip_address(host)
    except ValueError:
        ip_literal = None
    if ip_literal is not None:
        _validar_ip_publica(ip_literal)
        return limpia

    puerto = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, puerto, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SSRFValidationError(f"No se pudo resolver el host externo: {host}") from exc

    if not infos:
        raise SSRFValidationError(f"El host externo no devolvió direcciones IP: {host}")

    for info in infos:
        sockaddr = info[4]
        raw_ip = str(sockaddr[0]).split("%", 1)[0]
        try:
            ip = ipaddress.ip_address(raw_ip)
        except ValueError as exc:
            raise SSRFValidationError(f"Dirección IP resuelta inválida para {host}: {raw_ip}") from exc
        _validar_ip_publica(ip)

    return limpia


def verificar_ssl_permitido(verify_ssl: bool) -> bool:
    """Bloquea ``verify_ssl=False`` en producción o cuando ``DEBUG=False``."""
    if verify_ssl:
        return True
    if os.environ.get("DJANGO_ENV") == "prod" or not getattr(settings, "DEBUG", False):
        raise SSRFValidationError("Deshabilitar verify_ssl no está permitido en producción.")
    return False


class _NoRedirectHandler(HTTPRedirectHandler):
    """Impide seguir redirecciones HTTP automáticamente para prevenir bypass SSRF."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HTTPError(req.full_url, code, f"Redirección bloqueada por política anti-SSRF ({code}).", headers, fp)


def abrir_url_sin_redirects(req: Request, *, timeout: int = 15):
    """Ejecuta un ``urllib.request.Request`` validado previamente sin seguir redirects."""
    validar_url_externa_segura(req.full_url, require_https=(urlparse(req.full_url).scheme.lower() == "https"))
    opener = build_opener(_NoRedirectHandler)
    return opener.open(req, timeout=timeout)
