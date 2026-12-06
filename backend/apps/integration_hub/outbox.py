"""Cola transaccional Outbox multi-tenant y dispatcher idempotente (Omni Connect S7–S9)."""

from __future__ import annotations

import hashlib
import logging
import uuid
from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from apps.core import rls
from apps.core.exceptions import _UNSAFE_TRACE_PATTERNS, DomainError
from apps.core.models import Empresa
from apps.core.uuid import uuid7
from apps.integration_hub.connectors.odoo.client import sanitizar_error_odoo
from apps.integration_hub.connectors.registry import registry
from apps.integration_hub.models import ConectorInstancia, EventoOutbox

logger = logging.getLogger(__name__)

ENTIDAD_CRM_LEAD = "crm.Lead"

EVENTO_CRM_LEAD_CAPTURADO = "crm.lead.capturado"
EVENTO_CRM_LEAD_ACTUALIZADO = "crm.lead.actualizado"
EVENTO_CRM_LEAD_ETAPA_CAMBIADA = "crm.lead.etapa_cambiada"
EVENTO_CRM_LEAD_CONVERTIDO = "crm.lead.convertido"
EVENTO_CRM_LEAD_ANONIMIZADO = "crm.lead.anonimizado"
EVENTO_CONTABILIDAD_ASIENTO_EXTERNO = "contabilidad.asiento_externo"
CODIGO_EVENTO_ASIENTO_EXTERNO = "CONTABILIDAD_ASIENTO_EXTERNO"

EVENTOS_CRM_LEAD = frozenset(
    {
        EVENTO_CRM_LEAD_CAPTURADO,
        EVENTO_CRM_LEAD_ACTUALIZADO,
        EVENTO_CRM_LEAD_ETAPA_CAMBIADA,
        EVENTO_CRM_LEAD_CONVERTIDO,
        EVENTO_CRM_LEAD_ANONIMIZADO,
    }
)

OUTBOX_BACKOFF_BASE_SEGUNDOS = 60
OUTBOX_BACKOFF_MAX_SEGUNDOS = 3600
_SECRET_CONFIG_KEYS = ("api_key", "write_api_key", "password", "token", "secret", "hmac_secret", "webhook_secret")


class OutboxError(DomainError):
    """Error de dominio controlado para operaciones sobre la cola Outbox."""


def calcular_backoff_segundos(
    intentos: int,
    *,
    base_segundos: int = OUTBOX_BACKOFF_BASE_SEGUNDOS,
    max_segundos: int = OUTBOX_BACKOFF_MAX_SEGUNDOS,
) -> int:
    """Calcula backoff exponencial acotado: ``min(base * 2**(intentos - 1), max)``."""
    exponente = max(0, int(intentos) - 1)
    return min(int(base_segundos) * (2**exponente), int(max_segundos))


def sanitizar_error_outbox(exc_or_msg: Any, *, secrets: Iterable[str] = ()) -> str:
    """Sanitiza y trunca el error persistido en ``EventoOutbox.ultimo_error`` (R-CODE-8)."""
    limpio = sanitizar_error_odoo(exc_or_msg, secrets=secrets).replace("\x00", "").strip()
    if not limpio or any(patron.search(limpio) for patron in _UNSAFE_TRACE_PATTERNS):
        return "Error despachando evento outbox."
    return limpio[:500]


def _parsear_uuid(valor: uuid.UUID | str, campo: str) -> uuid.UUID:
    if isinstance(valor, uuid.UUID):
        return valor
    texto = str(valor or "")
    if "\x00" in texto:
        raise DjangoValidationError({campo: "El identificador contiene caracteres inválidos."})
    try:
        return uuid.UUID(texto.strip())
    except (ValueError, TypeError) as exc:
        raise DjangoValidationError({campo: f"'{valor}' no es un UUID válido."}) from exc


def construir_clave_idempotencia_unica(prefijo: str) -> str:
    """Construye una clave ``<=120`` chars acotando el prefijo sin truncar ``uuid7().hex``."""
    sufijo = uuid7().hex
    max_prefijo = 120 - 1 - len(sufijo)
    base = str(prefijo or "").strip()[:max_prefijo]
    return f"{base}:{sufijo}" if base else sufijo


@transaction.atomic
def encolar_evento_outbox(
    empresa: Empresa,
    *,
    tipo_evento: str,
    entidad_tipo: str,
    entidad_id: uuid.UUID | str,
    payload: dict[str, Any] | None = None,
    clave_idempotencia: str | None = None,
    max_intentos: int = 5,
    proximo_intento_en: datetime | None = None,
) -> EventoOutbox:
    """Inserta o reutiliza idempotentemente un ``EventoOutbox`` dentro de la transacción activa."""
    entidad_uuid = _parsear_uuid(entidad_id, "entidad_id")

    tipo_raw = "" if tipo_evento is None else str(tipo_evento)
    entidad_raw = "" if entidad_tipo is None else str(entidad_tipo)
    clave_raw = "" if clave_idempotencia is None else str(clave_idempotencia)

    errores_nul: dict[str, str] = {}
    if "\x00" in tipo_raw:
        errores_nul["tipo_evento"] = "tipo_evento contiene caracteres inválidos."
    if "\x00" in entidad_raw:
        errores_nul["entidad_tipo"] = "entidad_tipo contiene caracteres inválidos."
    if "\x00" in clave_raw:
        errores_nul["clave_idempotencia"] = "clave_idempotencia contiene caracteres inválidos."
    if errores_nul:
        raise DjangoValidationError(errores_nul)

    tipo_limpio = tipo_raw.strip()
    entidad_tipo_limpia = entidad_raw.strip()

    if clave_raw.strip():
        clave = clave_raw.strip()
    else:
        clave = construir_clave_idempotencia_unica(f"{tipo_limpio}:{entidad_tipo_limpia}:{entidad_uuid.hex}")

    existente = EventoOutbox.objects.filter(
        id_empresa=empresa,
        clave_idempotencia=clave,
    ).first()
    if existente is not None:
        return existente

    evento = EventoOutbox(
        id_empresa=empresa,
        tipo_evento=tipo_limpio,
        entidad_tipo=entidad_tipo_limpia,
        entidad_id=entidad_uuid,
        clave_idempotencia=clave,
        payload=dict(payload or {}),
        estado=EventoOutbox.Estado.PENDIENTE,
        intentos=0,
        max_intentos=max_intentos,
        proximo_intento_en=proximo_intento_en or timezone.now(),
    )
    evento.full_clean()

    try:
        with transaction.atomic():
            evento.save()
        return evento
    except IntegrityError:
        concurrente = EventoOutbox.objects.filter(
            id_empresa=empresa,
            clave_idempotencia=clave,
        ).first()
        if concurrente is not None:
            return concurrente
        raise


@transaction.atomic
def reintentar_evento_outbox(
    evento_id: uuid.UUID | str,
    *,
    empresa_ids: Sequence[uuid.UUID],
) -> EventoOutbox:
    """Reencola un evento en ``FALLIDO`` o ``DLQ`` hacia ``PENDIENTE`` con ``intentos=0``."""
    try:
        evento_uuid = _parsear_uuid(evento_id, "evento_id")
    except DjangoValidationError as exc:
        raise OutboxError("Identificador de evento outbox inválido.") from exc

    evento = (
        EventoOutbox.objects.select_for_update()
        .filter(
            pk=evento_uuid,
            id_empresa_id__in=list(empresa_ids),
            activo=True,
        )
        .first()
    )
    if evento is None:
        raise OutboxError("Evento outbox no encontrado en las empresas autorizadas.")

    if evento.estado not in (EventoOutbox.Estado.FALLIDO, EventoOutbox.Estado.DLQ):
        raise OutboxError(
            f"Solo se pueden reintentar eventos en estado FALLIDO o DLQ (estado actual: {evento.estado})."
        )

    evento.estado = EventoOutbox.Estado.PENDIENTE
    evento.intentos = 0
    evento.proximo_intento_en = timezone.now()
    evento.procesado_en = None
    evento.ultimo_error = ""
    evento.full_clean()
    evento.save(
        update_fields=[
            "estado",
            "intentos",
            "proximo_intento_en",
            "procesado_en",
            "ultimo_error",
            "fecha_actualizacion",
        ]
    )
    return evento


def _try_advisory_lock_entidad(
    empresa_id: uuid.UUID,
    entidad_tipo: str,
    entidad_id: uuid.UUID,
) -> bool:
    """Serializa el despacho concurrente por entidad sin bloquear (PostgreSQL advisory xact lock)."""
    if connection.vendor != "postgresql":
        return True
    clave_lock = f"outbox-entity:{empresa_id}:{entidad_tipo}:{entidad_id}".encode("utf-8")
    lock_key = int.from_bytes(hashlib.sha256(clave_lock).digest()[:8], "big", signed=True)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_xact_lock(%s)", [lock_key])
        row = cursor.fetchone()
    return bool(row and row[0])


def _resolver_entidad_uuid_seguro(documento: Any) -> uuid.UUID:
    raw_pk = getattr(documento, "pk", None)
    if isinstance(raw_pk, uuid.UUID):
        return raw_pk
    if isinstance(raw_pk, int) and not isinstance(raw_pk, bool) and raw_pk >= 0:
        return uuid.UUID(int=raw_pk)
    if isinstance(raw_pk, str) and raw_pk.strip():
        try:
            return uuid.UUID(raw_pk.strip())
        except ValueError:
            return uuid.uuid5(uuid.NAMESPACE_OID, f"{documento.__class__.__name__}:{raw_pk.strip()}")
    return uuid7()


def encolar_asiento_externo_outbox(
    empresa: Empresa,
    *,
    tipo_asiento: str,
    documento: Any,
    monto: Any = None,
    usuario: Any = None,
    ambito: str | None = None,
    centro_costo: Any = None,
    detalles: Sequence[dict[str, Any]] | None = None,
) -> EventoOutbox | None:
    """Registra en Outbox un asiento contable pendiente de contabilizar en ERP externo (ADR-016)."""
    if empresa is None or not getattr(empresa, "pk", None):
        return None
    entidad_uuid = _resolver_entidad_uuid_seguro(documento)
    modelo_nombre = str(getattr(documento.__class__, "__name__", "Documento"))[:60]
    numero_doc = ""
    for attr in (
        "numero_factura",
        "numero_nota",
        "numero_pedido",
        "numero_orden",
        "numero_despacho",
        "referencia",
        "codigo",
    ):
        val = getattr(documento, attr, None)
        if isinstance(val, str) and val.strip():
            numero_doc = val.strip()[:80]
            break

    monto_str: str | None = None
    if monto is not None and isinstance(monto, (Decimal, int, float, str)):
        monto_str = str(monto)
    else:
        for attr in ("monto_total", "total", "monto", "subtotal", "base_imponible"):
            val = getattr(documento, attr, None)
            if val is not None and isinstance(val, (Decimal, int, float, str)):
                monto_str = str(val)
                break

    moneda_obj = getattr(documento, "id_moneda", None) or getattr(empresa, "id_moneda_base", None)
    raw_iso = getattr(moneda_obj, "codigo_iso", None)
    moneda_iso = raw_iso if isinstance(raw_iso, str) and raw_iso.strip() else "USD"
    fecha_raw = None
    for f_attr in ("fecha_emision", "fecha_documento", "fecha_nota", "fecha"):
        cand = getattr(documento, f_attr, None)
        if isinstance(cand, (date, datetime, str)):
            fecha_raw = cand
            break
    if fecha_raw is None:
        fecha_raw = timezone.localdate()
    fecha_str = fecha_raw.isoformat() if isinstance(fecha_raw, (date, datetime)) else str(fecha_raw)

    payload: dict[str, Any] = {
        "evento": CODIGO_EVENTO_ASIENTO_EXTERNO,
        "tipo_asiento": str(tipo_asiento),
        "documento_modelo": modelo_nombre,
        "documento_id": str(entidad_uuid),
        "numero_documento": numero_doc,
        "monto": monto_str,
        "moneda": str(moneda_iso),
        "fecha": fecha_str,
        "ambito": str(ambito or "FISCAL").upper(),
        "centro_costo_id": str(getattr(centro_costo, "pk", "")) if centro_costo is not None else None,
        "usuario_id": str(getattr(usuario, "pk", "")) if getattr(usuario, "pk", None) is not None else None,
    }
    if detalles:
        payload["detalles"] = list(detalles)

    clave = f"asiento-ext:{str(tipo_asiento).lower()}:{entidad_uuid.hex}"[:120]
    return encolar_evento_outbox(
        empresa,
        tipo_evento=EVENTO_CONTABILIDAD_ASIENTO_EXTERNO,
        entidad_tipo=modelo_nombre,
        entidad_id=entidad_uuid,
        payload=payload,
        clave_idempotencia=clave,
    )


def _evento_coincide_suscripcion(tipo_evento: str, patrones: Any) -> bool:
    if not patrones:
        return True
    if not isinstance(patrones, (list, tuple, set)):
        return False
    for patron in patrones:
        p = str(patron or "").strip()
        if not p:
            continue
        if p == "*" or p == tipo_evento:
            return True
        if p.endswith(".*") and tipo_evento.startswith(p[:-1]):
            return True
    return False


def _destinos_opt_in_evento(evento: EventoOutbox) -> list[ConectorInstancia]:
    """Retorna conectores activos de la empresa con opt-in explícito para el tipo de evento."""
    es_crm_lead = evento.tipo_evento in EVENTOS_CRM_LEAD or evento.entidad_tipo == ENTIDAD_CRM_LEAD
    instancias = list(
        ConectorInstancia.objects.select_related("id_proveedor")
        .filter(
            id_empresa_id=evento.id_empresa_id,
            activo=True,
        )
        .exclude(estado="inactivo")
        .order_by("fecha_creacion", "id_conector")
    )
    destinos: list[ConectorInstancia] = []
    for inst in instancias:
        cfg = inst.get_config()
        if not isinstance(cfg, dict):
            raise OutboxError(f"Configuración inválida o indescifrable en el conector '{inst.nombre}'.")
        codigo = getattr(inst.id_proveedor, "codigo", "")
        if es_crm_lead and codigo == "odoo" and cfg.get("empujar_connect_leads") is True:
            destinos.append(inst)
            continue
        if cfg.get("outbox_habilitado") is True and _evento_coincide_suscripcion(
            evento.tipo_evento, cfg.get("outbox_eventos")
        ):
            destinos.append(inst)
    return destinos


def _secretos_instancias(instancias: Iterable[ConectorInstancia]) -> list[str]:
    secretos: list[str] = []
    for inst in instancias:
        cfg = inst.get_config()
        if not isinstance(cfg, dict):
            continue
        for clave in _SECRET_CONFIG_KEYS:
            val = cfg.get(clave)
            if isinstance(val, str) and val.strip():
                secretos.append(val.strip())
    return secretos


def despachar_lote_outbox(
    limite: int = 50,
    ahora: datetime | None = None,
) -> dict[str, int]:
    """Despacha un lote de eventos elegibles respetando RLS por tenant y ``SKIP LOCKED``."""
    ahora_ref = ahora or timezone.now()
    tope = max(1, min(int(limite), 500))

    with rls.rls_bypass():
        candidatos = list(
            EventoOutbox.objects.filter(
                activo=True,
                estado__in=[EventoOutbox.Estado.PENDIENTE, EventoOutbox.Estado.FALLIDO],
                proximo_intento_en__lte=ahora_ref,
            )
            .order_by("proximo_intento_en", "fecha_creacion", "id_evento")
            .values_list("id_empresa_id", "id_evento")[:tope]
        )

    enviados = 0
    sin_destino = 0
    fallidos = 0
    dlq = 0
    omitidos_bloqueo = 0

    for empresa_id, evento_id in candidatos:
        with rls.rls_tenant_context([empresa_id]):
            with transaction.atomic():
                evento = (
                    EventoOutbox.objects.select_for_update(skip_locked=True)
                    .filter(
                        pk=evento_id,
                        id_empresa_id=empresa_id,
                        activo=True,
                        estado__in=[EventoOutbox.Estado.PENDIENTE, EventoOutbox.Estado.FALLIDO],
                        proximo_intento_en__lte=ahora_ref,
                    )
                    .first()
                )
                if evento is None:
                    omitidos_bloqueo += 1
                    continue

                if not _try_advisory_lock_entidad(empresa_id, evento.entidad_tipo, evento.entidad_id):
                    omitidos_bloqueo += 1
                    continue

                evento.estado = EventoOutbox.Estado.PROCESANDO
                evento.save(update_fields=["estado", "fecha_actualizacion"])

                secretos: list[str] = []
                try:
                    destinos = _destinos_opt_in_evento(evento)
                    if not destinos:
                        evento.estado = EventoOutbox.Estado.ENVIADO
                        evento.procesado_en = ahora_ref
                        evento.ultimo_error = ""
                        evento.full_clean()
                        evento.save(
                            update_fields=[
                                "estado",
                                "procesado_en",
                                "ultimo_error",
                                "fecha_actualizacion",
                            ]
                        )
                        enviados += 1
                        sin_destino += 1
                        continue

                    secretos = _secretos_instancias(destinos)
                    es_crm_lead = evento.tipo_evento in EVENTOS_CRM_LEAD or evento.entidad_tipo == ENTIDAD_CRM_LEAD
                    for instancia in destinos:
                        with transaction.atomic():
                            conector = registry.get_connector(instancia)
                            if es_crm_lead and getattr(instancia.id_proveedor, "codigo", "") == "odoo":
                                conector.push_lead(evento)
                            elif hasattr(conector, "push_evento_outbox"):
                                conector.push_evento_outbox(evento)
                            else:
                                conector.push_lead(evento)
                except Exception as exc:  # noqa: BLE001 — fallos transitorios o de configuración pasan a backoff/DLQ
                    evento.intentos = int(evento.intentos) + 1
                    evento.ultimo_error = sanitizar_error_outbox(exc, secrets=secretos)
                    if evento.intentos >= evento.max_intentos:
                        evento.estado = EventoOutbox.Estado.DLQ
                        evento.procesado_en = ahora_ref
                        dlq += 1
                    else:
                        evento.estado = EventoOutbox.Estado.FALLIDO
                        espera = calcular_backoff_segundos(evento.intentos)
                        evento.proximo_intento_en = ahora_ref + timedelta(seconds=espera)
                        fallidos += 1
                    evento.full_clean()
                    evento.save(
                        update_fields=[
                            "estado",
                            "intentos",
                            "proximo_intento_en",
                            "procesado_en",
                            "ultimo_error",
                            "fecha_actualizacion",
                        ]
                    )
                    logger.warning(
                        "despachar_lote_outbox fallo | evento=%s | tipo=%s | estado=%s | intentos=%d/%d",
                        evento.id_evento,
                        evento.tipo_evento,
                        evento.estado,
                        evento.intentos,
                        evento.max_intentos,
                    )
                else:
                    evento.estado = EventoOutbox.Estado.ENVIADO
                    evento.procesado_en = ahora_ref
                    evento.ultimo_error = ""
                    evento.full_clean()
                    evento.save(
                        update_fields=[
                            "estado",
                            "procesado_en",
                            "ultimo_error",
                            "fecha_actualizacion",
                        ]
                    )
                    enviados += 1

    return {
        "procesados": enviados + fallidos + dlq,
        "enviados": enviados,
        "sin_destino": sin_destino,
        "fallidos": fallidos,
        "dlq": dlq,
        "omitidos_bloqueo": omitidos_bloqueo,
    }
