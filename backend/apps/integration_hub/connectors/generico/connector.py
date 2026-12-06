"""
GenericRestConnector — conector genérico REST (Integration Hub, Fase 3).

Permite sumar sistemas externos que exponen una API REST/JSON **sin escribir un
conector por cada uno**: toda la lógica se configura por datos en
``ConectorInstancia.configuracion`` y la clase se conecta al sistema vía el
registry dinámico (``ConectorProveedor.clase_conector`` → esta clase).

Configuración esperada (``instancia.configuracion``)::

    {
      "base_url": "https://api.mierp.com",          # obligatorio
      "headers": {"Authorization": "Bearer ..."},   # opcional (secreto, no se loguea)
      "timeout": 30,                                 # opcional
      "verify_ssl": true,                            # opcional
      "test_endpoint": "/health",                    # opcional (para test_connection)
      "entidades": {
        "contactos": {
          "endpoint": "/clientes",
          "raiz": "data",                            # opcional: ruta a la lista anidada
          "mapa": {                                  # campo canónico → campo de la API
            "id_externo": "id",
            "nombre": "razon_social",
            "email": "correo",
            "identificador_fiscal": "rif",
            "es_cliente": "es_cliente"
          }
        },
        "productos": { "endpoint": "/productos", "mapa": {...} }
      }
    }

Solo lectura (``pull_*``); nunca modifica el sistema externo. R-CODE-8: jamás se
loguean ni se incluyen en mensajes de error las cabeceras/credenciales ni la URL
completa (que podría llevar tokens en query).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
from datetime import datetime
from typing import Any

import httpx

from apps.core.net_security import (
    SSRFValidationError,
    validar_url_externa_segura,
    verificar_ssl_permitido,
)
from apps.integration_hub.connectors.base import (
    BaseConnector,
    ConnectorConnectionError,
    ConnectorDataError,
    ConnectorNotSupportedError,
    TestConnectionResult,
)

logger = logging.getLogger(__name__)


class GenericRestConnector(BaseConnector):
    PROVIDER_CODE = "generic_rest"
    PROVIDER_NAME = "Genérico REST"
    # Entidades canónicas soportadas; la disponibilidad real depende de que estén
    # configuradas en ``configuracion['entidades']`` (o ``outbox_habilitado`` para push).
    SUPPORTED_ENTITIES = [
        "contactos",
        "productos",
        "pedidos_venta",
        "pedidos_compra",
        "facturas_venta",
        "facturas_compra",
        "pagos",
        "gestiones_cobranza",
        "inventario",
    ]

    # ── Capacidad efectiva (config-driven) ────────────────────────────────────

    def supports(self, entidad: str) -> bool:
        configuradas = self._config.get("entidades") or {}
        if not isinstance(configuradas, dict):
            return False
        if entidad in configuradas:
            return entidad in self.SUPPORTED_ENTITIES or bool(
                isinstance(configuradas[entidad], dict) and configuradas[entidad].get("endpoint")
            )
        return False

    # ── HTTP & Autenticación (API Key / Bearer / HMAC-SHA256) ─────────────────

    def _base_url(self) -> str:
        url = (self._config.get("base_url") or "").strip().rstrip("/")
        if not url:
            raise ConnectorConnectionError("Falta 'base_url' en la configuración del conector genérico.")
        return url

    def _construir_headers(self, *, method: str, endpoint: str, body_str: str = "") -> dict[str, str]:
        """Construye cabeceras autenticadas (custom headers, API Key/Bearer y firma HMAC-SHA256)."""
        headers: dict[str, str] = {}
        custom_headers = self._config.get("headers") or {}
        if isinstance(custom_headers, dict):
            for k, v in custom_headers.items():
                headers[str(k)] = str(v)

        auth_type = str(self._config.get("auth_type") or "").strip().lower()
        api_key = str(self._config.get("api_key") or "").strip()
        if api_key:
            if auth_type == "api_key":
                header_name = str(self._config.get("api_key_header") or "X-API-Key").strip() or "X-API-Key"
                headers.setdefault(header_name, api_key)
            else:
                headers.setdefault("Authorization", f"Bearer {api_key}")

        hmac_secret = str(self._config.get("hmac_secret") or "").strip()
        if hmac_secret or auth_type == "hmac_sha256":
            if not hmac_secret:
                raise ConnectorConnectionError("Falta 'hmac_secret' para autenticación HMAC-SHA256.")
            ts = str(int(time.time()))
            ep_norm = f"/{(endpoint or '').lstrip('/')}"
            firma_msg = f"{ts}.{method.upper()}.{ep_norm}.{body_str}".encode("utf-8")
            digest = hmac.new(hmac_secret.encode("utf-8"), firma_msg, hashlib.sha256).hexdigest()
            headers["X-Omni-Timestamp"] = ts
            headers["X-Omni-Signature"] = f"sha256={digest}"

        if body_str:
            headers.setdefault("Content-Type", "application/json")
        return headers

    def _request(
        self,
        endpoint: str,
        *,
        method: str = "GET",
        json_body: Any | None = None,
        params: dict[str, Any] | None = None,
    ) -> object:
        """Ejecuta HTTP autenticado a ``base_url + endpoint``; retorna el JSON parseado.

        No incluye cabeceras ni la URL en los mensajes de error (R-CODE-8).
        """
        metodo = (method or "GET").strip().upper()
        if metodo not in ("GET", "POST", "PUT", "PATCH"):
            raise ConnectorConnectionError(f"Método HTTP no permitido: {metodo}.")
        if endpoint and "://" in str(endpoint):
            raise ConnectorConnectionError("El endpoint debe ser una ruta relativa a 'base_url'.")

        base = self._base_url()
        ep_rel = (endpoint or "").lstrip("/")
        url = f"{base}/{ep_rel}" if ep_rel else base
        timeout = self._config.get("timeout") or 30
        body_str = (
            json.dumps(json_body, separators=(",", ":"), sort_keys=True, default=str) if json_body is not None else ""
        )
        headers = self._construir_headers(method=metodo, endpoint=endpoint, body_str=body_str)

        try:
            validar_url_externa_segura(url)
            verify = verificar_ssl_permitido(bool(self._config.get("verify_ssl", True)))
        except SSRFValidationError as exc:
            raise ConnectorConnectionError(str(exc)) from exc

        try:
            if metodo == "GET":
                kwargs: dict[str, Any] = {
                    "headers": headers,
                    "timeout": timeout,
                    "verify": verify,
                    "follow_redirects": False,
                }
                if params:
                    kwargs["params"] = params
                resp = httpx.get(url, **kwargs)
            else:
                req_kwargs: dict[str, Any] = {
                    "headers": headers,
                    "timeout": timeout,
                    "verify": verify,
                    "follow_redirects": False,
                }
                if body_str:
                    req_kwargs["content"] = body_str.encode("utf-8")
                if params:
                    req_kwargs["params"] = params
                resp = httpx.request(metodo, url, **req_kwargs)
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise ConnectorConnectionError(
                f"HTTP {exc.response.status_code} al invocar '{endpoint}' del sistema externo."
            ) from exc
        except httpx.HTTPError as exc:
            raise ConnectorConnectionError(
                f"Error de conexión al invocar '{endpoint}' del sistema externo: {type(exc).__name__}."
            ) from exc
        try:
            return resp.json()
        except (ValueError, json.JSONDecodeError) as exc:
            raise ConnectorDataError(f"Respuesta no-JSON al invocar '{endpoint}'.") from exc

    @staticmethod
    def _extraer_lista(payload, raiz: str | None) -> list:
        """Navega ``raiz`` (dotted) hasta la lista de registros."""
        if raiz:
            for parte in raiz.split("."):
                payload = payload.get(parte) if isinstance(payload, dict) else None
        if payload is None:
            return []
        if isinstance(payload, list):
            return payload
        raise ConnectorDataError("La respuesta del sistema externo no es una lista de registros.")

    @staticmethod
    def _checksum(data: dict) -> str:
        serialized = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(serialized.encode()).hexdigest()[:16]

    def _mapear(self, raw: dict, mapa: dict) -> dict:
        """Aplica el mapa ``campo_canónico → campo_fuente`` sobre un registro."""
        out = {canonico: raw.get(fuente) for canonico, fuente in (mapa or {}).items()}
        out["id_externo"] = str(out.get("id_externo") or raw.get("id") or "")
        out["_checksum"] = self._checksum(raw)
        out["_fuente"] = self.PROVIDER_CODE
        return out

    def _pull_entidad(self, entidad: str, limite: int | None = None) -> list[dict]:
        conf = (self._config.get("entidades") or {}).get(entidad)
        if not conf:
            raise ConnectorNotSupportedError(f"El conector genérico no tiene configurada la entidad '{entidad}'.")
        endpoint = conf.get("endpoint") or ""
        if not endpoint:
            raise ConnectorDataError(f"Falta 'endpoint' para la entidad '{entidad}'.")

        payload = self._request(endpoint)
        registros = self._extraer_lista(payload, conf.get("raiz"))
        mapa = conf.get("mapa") or {}
        normalizados = [self._mapear(r, mapa) for r in registros]
        if limite:
            normalizados = normalizados[:limite]
        return normalizados

    # ── Conexión ──────────────────────────────────────────────────────────────

    def test_connection(self) -> TestConnectionResult:
        try:
            url = self._base_url()
        except ConnectorConnectionError as exc:
            return TestConnectionResult(success=False, message=str(exc))

        test_endpoint = self._config.get("test_endpoint")
        try:
            if test_endpoint is not None:
                self._request(test_endpoint)
            else:
                validar_url_externa_segura(url)
                verify = verificar_ssl_permitido(bool(self._config.get("verify_ssl", True)))
                headers = self._construir_headers(method="GET", endpoint="")
                resp = httpx.get(
                    url,
                    headers=headers,
                    timeout=self._config.get("timeout") or 30,
                    verify=verify,
                    follow_redirects=False,
                )
                resp.raise_for_status()
            return TestConnectionResult(success=True, message="Conexión REST exitosa.")
        except (ConnectorConnectionError, ConnectorDataError, SSRFValidationError) as exc:
            return TestConnectionResult(success=False, message=str(exc))
        except httpx.HTTPError as exc:
            return TestConnectionResult(success=False, message=f"Fallo de conexión: {type(exc).__name__}.")

    def get_version_info(self) -> dict:
        return {
            "provider": self.PROVIDER_CODE,
            "base_url_configurado": bool(self._config.get("base_url")),
            "auth_type": str(
                self._config.get("auth_type") or ("hmac_sha256" if self._config.get("hmac_secret") else "headers")
            ),
            "entidades": sorted((self._config.get("entidades") or {}).keys()),
        }

    # ── Lectura (pull) configurable ───────────────────────────────────────────

    def pull_entidad(self, entidad: str, desde: datetime | None = None, limite: int = 500) -> list[dict]:
        return self._pull_entidad(entidad, limite)

    def pull_contactos(self, desde: datetime | None = None, limite: int = 500) -> list[dict]:
        return self._pull_entidad("contactos", limite)

    def pull_productos(self, desde: datetime | None = None, limite: int = 500) -> list[dict]:
        return self._pull_entidad("productos", limite)

    def pull_pedidos_venta(self, desde: datetime | None = None, limite: int = 500) -> list[dict]:
        return self._pull_entidad("pedidos_venta", limite)

    def pull_pedidos_compra(self, desde: datetime | None = None, limite: int = 500) -> list[dict]:
        return self._pull_entidad("pedidos_compra", limite)

    def pull_facturas_venta(self, desde: datetime | None = None, limite: int = 500) -> list[dict]:
        return self._pull_entidad("facturas_venta", limite)

    def pull_facturas_compra(self, desde: datetime | None = None, limite: int = 500) -> list[dict]:
        return self._pull_entidad("facturas_compra", limite)

    def pull_inventario(self, desde: datetime | None = None, limite: int = 500) -> list[dict]:
        return self._pull_entidad("inventario", limite)

    # ── Escritura (push) & Outbox universal ───────────────────────────────────

    def _mapear_push(self, datos: dict, push_mapa: dict | None) -> dict:
        if not push_mapa:
            return dict(datos)
        out: dict[str, Any] = {}
        for canonico, destino in push_mapa.items():
            if canonico in datos:
                out[str(destino)] = datos[canonico]
        if "id_omni" in datos and "id_omni" not in out:
            out["id_omni"] = datos["id_omni"]
        return out

    def push_entidad(self, entidad: str, datos: dict) -> dict:
        """Envía un registro hacia el endpoint push configurado de la entidad."""
        conf = (self._config.get("entidades") or {}).get(entidad)
        if not isinstance(conf, dict):
            raise ConnectorNotSupportedError(f"El conector genérico no tiene configurada la entidad '{entidad}'.")
        endpoint = str(conf.get("push_endpoint") or conf.get("endpoint") or "").strip()
        if not endpoint:
            raise ConnectorDataError(f"Falta 'push_endpoint' o 'endpoint' para push de '{entidad}'.")
        metodo = str(conf.get("push_method") or "POST").strip().upper()
        payload = self._mapear_push(datos, conf.get("push_mapa"))
        res = self._request(endpoint, method=metodo, json_body=payload)
        id_ext = ""
        if isinstance(res, dict):
            id_ext = str(res.get("id_externo") or res.get("id") or "")
        return {
            "status": "ok",
            "entidad": entidad,
            "id_externo": id_ext,
            "checksum": self._checksum(payload),
        }

    def push_cliente(self, datos: dict) -> dict:
        return self.push_entidad("contactos", datos)

    def push_pago(self, datos: dict) -> dict:
        return self.push_entidad("pagos", datos)

    def push_gestion_cobranza(self, datos: dict) -> dict:
        return self.push_entidad("gestiones_cobranza", datos)

    def push_factura(self, datos: dict) -> dict:
        return self.push_entidad("facturas_venta", datos)

    def push_evento_outbox(self, evento) -> dict:
        """Despacha un EventoOutbox universal al webhook/endpoint REST configurado."""
        ent_conf = (self._config.get("entidades") or {}).get(getattr(evento, "entidad_tipo", "")) or {}
        endpoint = str(
            self._config.get("outbox_endpoint")
            or (ent_conf.get("push_endpoint") if isinstance(ent_conf, dict) else "")
            or "/webhooks/omni"
        ).strip()
        metodo = str(self._config.get("outbox_method") or "POST").strip().upper()
        body = {
            "id_evento": str(evento.id_evento),
            "tipo_evento": evento.tipo_evento,
            "entidad_tipo": evento.entidad_tipo,
            "entidad_id": str(evento.entidad_id),
            "clave_idempotencia": evento.clave_idempotencia,
            "payload": evento.payload if isinstance(evento.payload, dict) else {},
        }
        res = self._request(endpoint, method=metodo, json_body=body)
        id_ext = ""
        if isinstance(res, dict):
            id_ext = str(res.get("id_externo") or res.get("id") or evento.clave_idempotencia)
        return {"status": "ok", "id_externo": id_ext}
