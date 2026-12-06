"""Servicios para recepción segura de webhooks entrantes firmados (HMAC-SHA256)."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
import uuid
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core import rls
from apps.core.exceptions import DomainError

from .models import ConectorInstancia, EntidadSincronizada, WebhookEntranteEvento
from .outbox import encolar_evento_outbox

logger = logging.getLogger(__name__)


class WebhookAuthError(DomainError):
    """Fallo de autenticación, firma o ventana anti-replay en webhook entrante."""


class WebhookPayloadError(DomainError):
    """Payload inválido o malformado en webhook entrante."""


def verificar_firma_webhook(
    instancia: ConectorInstancia,
    *,
    timestamp_raw: str | None,
    signature_raw: str | None,
    raw_body: bytes,
    now_ts: int | None = None,
) -> int:
    """Valida habilitación, ventana anti-replay (timestamp) y firma HMAC-SHA256."""
    cfg = instancia.get_config()
    if not instancia.activo or cfg.get("webhook_habilitado") is not True:
        raise WebhookAuthError("Firma de webhook inválida o no autorizada.")

    secret = str(cfg.get("webhook_secret") or cfg.get("hmac_secret") or "").strip()
    if not secret:
        raise WebhookAuthError("Firma de webhook inválida o no autorizada.")

    ts_str = str(timestamp_raw or "").strip()
    sig_str = str(signature_raw or "").strip()
    if not ts_str or not sig_str:
        raise WebhookAuthError("Firma de webhook inválida o no autorizada.")

    try:
        ts_val = int(ts_str)
    except ValueError as exc:
        raise WebhookAuthError("Firma de webhook inválida o no autorizada.") from exc

    ventana_cfg = cfg.get("webhook_replay_window_seconds") or 300
    try:
        ventana = max(30, min(3600, int(ventana_cfg)))
    except (TypeError, ValueError):
        ventana = 300

    ahora = int(time.time()) if now_ts is None else int(now_ts)
    if abs(ahora - ts_val) > ventana:
        raise WebhookAuthError("Firma de webhook inválida o no autorizada.")

    firma_recibida = sig_str[7:] if sig_str.lower().startswith("sha256=") else sig_str
    mensaje = f"{ts_val}.".encode() + (raw_body or b"")
    firma_esperada = hmac.new(secret.encode("utf-8"), mensaje, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(firma_esperada, firma_recibida.lower()):
        raise WebhookAuthError("Firma de webhook inválida o no autorizada.")

    return ts_val


def parsear_payload_webhook(raw_body: bytes) -> dict[str, Any]:
    """Parsea el cuerpo JSON del webhook entrante validando tipo objeto y sin NUL."""
    try:
        data = json.loads((raw_body or b"").decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise WebhookPayloadError("El cuerpo del webhook no es un JSON válido.") from exc

    if not isinstance(data, dict):
        raise WebhookPayloadError("El payload del webhook debe ser un objeto JSON.")
    return data


def procesar_webhook_entrante(
    instancia: ConectorInstancia,
    *,
    delivery_id: str,
    tipo_evento: str,
    entidad_tipo: str,
    entidad_externa_id: str,
    payload: dict[str, Any],
    ip_origen: str = "",
) -> tuple[WebhookEntranteEvento, bool]:
    """Registra de forma idempotente un webhook entrante y ejecuta su despacho tenant-scoped."""
    delivery_limpio = str(delivery_id or "").strip()
    tipo_limpio = str(tipo_evento or "").strip()
    entidad_raw = str(entidad_tipo or "")
    externo_raw = str(entidad_externa_id or "")
    if "\x00" in entidad_raw or "\x00" in externo_raw:
        raise WebhookPayloadError("entidad_tipo / entidad_externa_id contiene caracteres inválidos.")
    entidad_limpia = entidad_raw.strip()[:60]
    externo_limpio = externo_raw.strip()[:120]

    if not delivery_limpio or len(delivery_limpio) > 120 or "\x00" in delivery_limpio:
        raise WebhookPayloadError("delivery_id inválido u omitido.")
    if not tipo_limpio or len(tipo_limpio) > 80 or "\x00" in tipo_limpio:
        raise WebhookPayloadError("tipo_evento inválido u omitido.")

    with rls.rls_tenant_context([instancia.id_empresa_id]):
        with transaction.atomic():
            existente = WebhookEntranteEvento.objects.filter(
                id_instancia=instancia,
                delivery_id=delivery_limpio,
            ).first()
            if existente is not None:
                return existente, True

            webhook = WebhookEntranteEvento(
                id_empresa=instancia.id_empresa,
                id_instancia=instancia,
                delivery_id=delivery_limpio,
                tipo_evento=tipo_limpio,
                entidad_tipo=entidad_limpia,
                entidad_externa_id=externo_limpio,
                payload=payload,
                firma_valida=True,
                estado=WebhookEntranteEvento.Estado.RECIBIDO,
                ip_origen=str(ip_origen or "")[:64],
            )
            try:
                webhook.full_clean()
                with transaction.atomic():
                    webhook.save()
            except IntegrityError:
                existente = WebhookEntranteEvento.objects.get(
                    id_instancia=instancia,
                    delivery_id=delivery_limpio,
                )
                return existente, True
            except DjangoValidationError as exc:
                raise WebhookPayloadError("Payload de webhook contiene campos inválidos.") from exc

            cfg = instancia.get_config()
            evento_outbox = None

            # Si el webhook trae id_omni y entidad_externa_id, actualizar mapeo tenant-safe si aplica
            id_omni_raw = payload.get("id_omni")
            if entidad_limpia and externo_limpio and id_omni_raw:
                try:
                    id_omni_norm = str(uuid.UUID(str(id_omni_raw)))
                    EntidadSincronizada.objects.update_or_create(
                        id_instancia=instancia,
                        tipo_entidad=entidad_limpia,
                        id_externo=externo_limpio,
                        defaults={
                            "id_omni": id_omni_norm,
                            "modelo_omni": str(payload.get("modelo_omni") or f"external.{entidad_limpia}")[:100],
                            "activo": True,
                        },
                    )
                except (ValueError, DjangoValidationError):
                    logger.debug("Webhook %s sin id_omni UUID válido para mapeo.", webhook.pk)

            # Reenvío opcional al Outbox universal (útil para fan-out hacia otro sistema)
            if cfg.get("webhook_reenviar_outbox") is True:
                evento_outbox = encolar_evento_outbox(
                    instancia.id_empresa,
                    tipo_evento=f"webhook.{tipo_limpio.lower().replace(' ', '_')[:60]}",
                    entidad_tipo=entidad_limpia or "webhook",
                    entidad_id=webhook.pk,
                    clave_idempotencia=f"wh-{instancia.pk}-{delivery_limpio}"[:120],
                    payload={
                        "webhook_id": str(webhook.pk),
                        "delivery_id": delivery_limpio,
                        "tipo_evento": tipo_limpio,
                        "entidad_tipo": entidad_limpia,
                        "entidad_externa_id": externo_limpio,
                        "datos": payload,
                    },
                )

            webhook.estado = WebhookEntranteEvento.Estado.PROCESADO
            webhook.procesado_en = timezone.now()
            webhook.id_evento_outbox = evento_outbox
            webhook.save(update_fields=["estado", "procesado_en", "id_evento_outbox", "fecha_actualizacion"])
            return webhook, False
