"""Puerto ProveedorImprentaDigital (Providencia SENIAT 000102/000121) + adaptadores Simulado y Unidigital."""

from __future__ import annotations

import hashlib
import json
import os
from abc import ABC, abstractmethod
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request

from django.db import transaction

from apps.core.net_security import SSRFValidationError, abrir_url_sin_redirects, validar_url_externa_segura


class ImprentaDigitalError(ValueError):
    """Error controlado en la comunicación o emisión ante Imprenta Digital."""


class ProveedorImprentaDigital(ABC):
    """Puerto abstracto de Imprenta Digital autorizada por el SENIAT."""

    @abstractmethod
    def emitir_documento(
        self,
        *,
        empresa,
        tipo_documento: str,
        referencia_documento: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]: ...

    @abstractmethod
    def anular_documento(self, *, empresa, numero_control: str, motivo: str = "") -> dict[str, Any]: ...

    @abstractmethod
    def consultar_estado(self, *, empresa, numero_control: str) -> dict[str, Any]: ...


class SimuladoImprentaAdapter(ProveedorImprentaDigital):
    """Adaptador determinista para QA/desarrollo sin credenciales reales de imprenta."""

    def emitir_documento(
        self,
        *,
        empresa,
        tipo_documento: str,
        referencia_documento: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        from apps.fiscal.models import ConfiguracionFiscalEmpresa
        from apps.fiscal.services import siguiente_numero

        cfg = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
        serie = (cfg.imprenta_digital_serie if cfg else "00") or "00"
        sec = siguiente_numero(empresa, "GUIA_DESPACHO" if tipo_documento == "GUIA_DESPACHO" else "FACTURA")
        digitos = "".join(ch for ch in str(sec) if ch.isdigit()) or "1"
        nro_ctrl = f"{serie}-{int(digitos[-8:]):08d}"
        digest = hashlib.sha256(
            f"{empresa.pk}:{tipo_documento}:{referencia_documento}:{nro_ctrl}".encode()
        ).hexdigest()
        return {
            "proveedor": "SIMULADO",
            "numero_control": nro_ctrl,
            "codigo_validacion": digest[:32].upper(),
            "url_verificacion": f"https://imprenta-qa.omni-erp.local/verificar/{nro_ctrl}",
            "estado": "EMITIDO",
            "payload_enviado": {
                "tipo_documento": tipo_documento,
                "referencia_documento": referencia_documento,
                "serie": serie,
                **dict(payload or {}),
            },
            "respuesta_proveedor": {"modo": "simulado", "status": "ok"},
        }

    def anular_documento(self, *, empresa, numero_control: str, motivo: str = "") -> dict[str, Any]:
        return {"proveedor": "SIMULADO", "numero_control": numero_control, "estado": "ANULADO", "motivo": motivo}

    def consultar_estado(self, *, empresa, numero_control: str) -> dict[str, Any]:
        return {"proveedor": "SIMULADO", "numero_control": numero_control, "estado": "EMITIDO"}


def _default_https_transport(
    url: str, payload: dict[str, Any], headers: dict[str, str], timeout: int = 15
) -> dict[str, Any]:
    try:
        validar_url_externa_segura(url, require_https=True)
    except SSRFValidationError as exc:
        raise ImprentaDigitalError(f"El endpoint de Imprenta Digital no es válido o seguro: {exc}") from exc
    body = json.dumps(payload).encode("utf-8")
    req = Request(url, data=body, headers=headers, method="POST")
    try:
        with abrir_url_sin_redirects(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except (SSRFValidationError, HTTPError, URLError, ValueError) as exc:
        raise ImprentaDigitalError(f"Error al comunicarse con Imprenta Digital: {exc}") from exc


class UnidigitalImprentaAdapter(ProveedorImprentaDigital):
    """Adaptador Unidigital compatible con Providencia 000102/000121."""

    _TIPO_DOC_MAP = {
        "FACTURA": "01",
        "NOTA_DEBITO": "02",
        "NOTA_CREDITO": "03",
        "GUIA_DESPACHO": "04",
    }

    def __init__(
        self,
        *,
        base_url: str = "",
        api_key: str = "",
        transport: Callable[..., dict[str, Any]] | None = None,
    ):
        self.base_url = str(base_url or "").strip().rstrip("/")
        self.api_key = str(
            api_key or os.environ.get("UNIDIGITAL_API_KEY", "") or os.environ.get("IMPRENTA_DIGITAL_API_KEY", "") or ""
        ).strip()
        self.transport = transport or _default_https_transport

    def _headers(self, empresa=None) -> dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        key = self.api_key
        if not key and empresa is not None:
            from apps.fiscal.models import ConfiguracionFiscalEmpresa

            cfg = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
            key = str(getattr(cfg, "imprenta_digital_api_key", "") or "").strip()
        if key:
            headers["Authorization"] = f"Bearer {key}"
            headers["X-API-Key"] = key
        return headers

    def _endpoint(self, empresa, suffix: str) -> str:
        from apps.fiscal.models import ConfiguracionFiscalEmpresa

        url = self.base_url
        if not url and empresa is not None:
            cfg = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
            url = str(getattr(cfg, "imprenta_digital_url", "") or "").strip().rstrip("/")
        if not url:
            raise ImprentaDigitalError(
                "No hay URL configurada para el proveedor Unidigital en ConfiguracionFiscalEmpresa."
            )
        endpoint = f"{url}/{suffix.lstrip('/')}"
        try:
            validar_url_externa_segura(endpoint, require_https=True)
        except SSRFValidationError as exc:
            raise ImprentaDigitalError(f"El endpoint de Imprenta Digital no es válido o seguro: {exc}") from exc
        return endpoint

    def emitir_documento(
        self,
        *,
        empresa,
        tipo_documento: str,
        referencia_documento: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        endpoint = self._endpoint(empresa, "v1/documentos/emitir")
        req_payload = {
            "rif_emisor": getattr(empresa, "identificador_fiscal", "") or "",
            "tipo_documento_seniat": self._TIPO_DOC_MAP.get(tipo_documento, "01"),
            "referencia": referencia_documento,
            "datos": dict(payload or {}),
        }
        headers = self._headers(empresa)
        resp = self.transport(endpoint, req_payload, headers, timeout=15)
        nro_ctrl = str(resp.get("numero_control") or "").strip()
        if not nro_ctrl:
            raise ImprentaDigitalError("Unidigital no retornó 'numero_control'.")
        return {
            "proveedor": "UNIDIGITAL",
            "numero_control": nro_ctrl,
            "codigo_validacion": str(resp.get("codigo_validacion") or ""),
            "url_verificacion": str(resp.get("url_verificacion") or ""),
            "estado": "EMITIDO",
            "payload_enviado": req_payload,
            "respuesta_proveedor": resp,
        }

    def asignar_control(
        self,
        *,
        empresa,
        tipo_documento: str = "FACTURA",
        referencia_documento: str = "",
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Alias explícito para asignación de número de control fiscal autenticado."""
        return self.emitir_documento(
            empresa=empresa,
            tipo_documento=tipo_documento,
            referencia_documento=referencia_documento,
            payload=dict(payload or {}),
        )

    def anular_documento(self, *, empresa, numero_control: str, motivo: str = "") -> dict[str, Any]:
        endpoint = self._endpoint(empresa, "v1/documentos/anular")
        resp = self.transport(
            endpoint,
            {"numero_control": numero_control, "motivo": motivo},
            self._headers(empresa),
            timeout=15,
        )
        return {"proveedor": "UNIDIGITAL", "numero_control": numero_control, "estado": "ANULADO", "respuesta": resp}

    def consultar_estado(self, *, empresa, numero_control: str) -> dict[str, Any]:
        endpoint = self._endpoint(empresa, "v1/documentos/consultar")
        resp = self.transport(
            endpoint,
            {"numero_control": numero_control},
            self._headers(empresa),
            timeout=15,
        )
        return {
            "proveedor": "UNIDIGITAL",
            "numero_control": numero_control,
            "estado": str(resp.get("estado") or "EMITIDO"),
            "respuesta": resp,
        }


def obtener_proveedor_imprenta_digital(
    empresa,
    *,
    proveedor_override: str | None = None,
    transport: Callable[..., dict[str, Any]] | None = None,
) -> ProveedorImprentaDigital:
    from apps.fiscal.models import ConfiguracionFiscalEmpresa

    prov = str(proveedor_override or "").strip().upper()
    cfg = ConfiguracionFiscalEmpresa.objects.filter(id_empresa=empresa).first()
    if not prov:
        prov = str(getattr(cfg, "imprenta_digital_proveedor", "") or "SIMULADO").strip().upper() or "SIMULADO"

    if prov == "SIMULADO":
        return SimuladoImprentaAdapter()
    if prov == "UNIDIGITAL":
        return UnidigitalImprentaAdapter(
            base_url=str(getattr(cfg, "imprenta_digital_url", "") or ""),
            api_key=str(getattr(cfg, "imprenta_digital_api_key", "") or ""),
            transport=transport,
        )
    raise ImprentaDigitalError(f"Proveedor de Imprenta Digital no soportado aún: '{prov}'.")


def emitir_en_imprenta_digital(
    *,
    empresa,
    tipo_documento: str,
    referencia_documento: str,
    payload: dict[str, Any] | None = None,
    proveedor_override: str | None = None,
    transport: Callable[..., dict[str, Any]] | None = None,
):
    from apps.fiscal.models import DocumentoImprentaDigital

    tipo_u = str(tipo_documento or "").strip().upper()
    if tipo_u not in {"FACTURA", "NOTA_CREDITO", "NOTA_DEBITO", "GUIA_DESPACHO"}:
        raise ImprentaDigitalError(f"Tipo de documento inválido para imprenta digital: '{tipo_documento}'.")

    # Llamada externa fuera de transaction.atomic() para no retener locks/conexiones de BD esperando red.
    adapter = obtener_proveedor_imprenta_digital(empresa, proveedor_override=proveedor_override, transport=transport)
    res = adapter.emitir_documento(
        empresa=empresa,
        tipo_documento=tipo_u,
        referencia_documento=str(referencia_documento).strip(),
        payload=dict(payload or {}),
    )
    with transaction.atomic():
        doc = DocumentoImprentaDigital.objects.create(
            id_empresa=empresa,
            proveedor=res["proveedor"],
            tipo_documento=tipo_u,
            referencia_documento=str(referencia_documento).strip(),
            numero_control_asignado=res["numero_control"],
            codigo_validacion=res["codigo_validacion"],
            url_verificacion=res["url_verificacion"],
            estado="EMITIDO",
            payload_enviado=res["payload_enviado"],
            respuesta_proveedor=res["respuesta_proveedor"],
        )
    return doc


def anular_en_imprenta_digital(
    documento,
    *,
    motivo: str = "",
    transport: Callable[..., dict[str, Any]] | None = None,
):
    from apps.fiscal.models import DocumentoImprentaDigital

    if documento.estado == "ANULADO":
        raise ImprentaDigitalError("El documento de imprenta digital ya está anulado.")

    # Llamada externa fuera de select_for_update() para no retener lock de fila esperando red externa.
    adapter = obtener_proveedor_imprenta_digital(
        documento.id_empresa, proveedor_override=documento.proveedor, transport=transport
    )
    adapter.anular_documento(
        empresa=documento.id_empresa,
        numero_control=documento.numero_control_asignado,
        motivo=motivo,
    )
    with transaction.atomic():
        locked = DocumentoImprentaDigital.objects.select_for_update().get(pk=documento.pk)
        if locked.estado == "ANULADO":
            raise ImprentaDigitalError("El documento de imprenta digital ya está anulado.")
        locked.estado = "ANULADO"
        locked.save(update_fields=["estado", "fecha_actualizacion"])
        return locked
