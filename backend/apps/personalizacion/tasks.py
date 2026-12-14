"""
Tareas Celery multi-tenant de suscripciones programadas de Reportes Dinámicos (Plan 12 Ola D).

Nota RLS:
  - ``despachar_suscripciones_reportes`` usa ``with rls.rls_bypass():`` exclusivamente para
    descubrir las tuplas ``(id_suscripcion, id_empresa_id)`` de ``SuscripcionReporte`` activas
    cuya ``proxima_ejecucion_en <= ahora`` (o ``NULL``).
  - Cada suscripción se procesa de forma completamente aislada dentro de
    ``with rls.rls_tenant_context([empresa_id]):``, generando el binario (``XLSX``/``PDF``/``CSV``/``XML``),
    enviando el correo con adjunto, registrando ``ultima_ejecucion_en`` / ``ultimo_estado`` y
    calculando la siguiente ``proxima_ejecucion_en``.
"""

from __future__ import annotations

import calendar
from datetime import UTC, datetime, time, timedelta
from html import escape as html_escape
import logging
from typing import Any

from celery import shared_task
from django.db.models import Q
from django.utils import timezone

from apps.core import rls
from apps.notificaciones.services import enviar_correo_con_adjuntos

from .models import SuscripcionReporte
from .reportes_engine import (
    ReporteAccesoDenegadoError,
    ejecutar_reporte_declarativo,
    obtener_zona_horaria_empresa,
)
from .reportes_exporters import renderizar_reporte_binario

logger = logging.getLogger("omni.personalizacion.tasks")


def calcular_proxima_ejecucion_suscripcion(
    *,
    frecuencia: str,
    hora_envio: int = 8,
    minuto_envio: int = 0,
    dia_semana: int | None = None,
    dia_mes: int | None = None,
    empresa: Any = None,
    referencia: datetime | None = None,
) -> datetime:
    """
    Calcula la próxima fecha/hora UTC de ejecución para una ``SuscripcionReporte``
    respetando la zona horaria local de ``empresa`` y saltando cualquier instante pasado.
    """
    tz = obtener_zona_horaria_empresa(empresa)
    ahora_utc = referencia if referencia is not None else timezone.now()
    if timezone.is_naive(ahora_utc):
        ahora_utc = timezone.make_aware(ahora_utc, tz)
    ahora_local = ahora_utc.astimezone(tz)

    hora = max(0, min(23, int(hora_envio)))
    minuto = max(0, min(59, int(minuto_envio)))
    hora_obj = time(hora, minuto, 0)
    frec = str(frecuencia or "SEMANAL").strip().upper()

    if frec == "DIARIA":
        candidato_fecha = ahora_local.date()
        candidato = datetime.combine(candidato_fecha, hora_obj, tzinfo=tz)
        if candidato <= ahora_local:
            candidato = datetime.combine(candidato_fecha + timedelta(days=1), hora_obj, tzinfo=tz)
        return candidato.astimezone(UTC)

    if frec == "SEMANAL":
        objetivo_sem = int(dia_semana) if dia_semana is not None else 0
        objetivo_sem = max(0, min(6, objetivo_sem))
        dias_adelante = (objetivo_sem - ahora_local.weekday()) % 7
        candidato_fecha = ahora_local.date() + timedelta(days=dias_adelante)
        candidato = datetime.combine(candidato_fecha, hora_obj, tzinfo=tz)
        if candidato <= ahora_local:
            candidato = datetime.combine(candidato_fecha + timedelta(days=7), hora_obj, tzinfo=tz)
        return candidato.astimezone(UTC)

    if frec == "QUINCENAL":
        hoy = ahora_local.date()
        for offset_mes in range(0, 3):
            mes_abs = (hoy.year * 12 + (hoy.month - 1)) + offset_mes
            anio_c, mes_c = divmod(mes_abs, 12)
            mes_c += 1
            for dia_q in (1, 16):
                cand_dt = datetime.combine(hoy.replace(year=anio_c, month=mes_c, day=dia_q), hora_obj, tzinfo=tz)
                if cand_dt > ahora_local:
                    return cand_dt.astimezone(UTC)
        return (ahora_local + timedelta(days=15)).astimezone(UTC)

    # MENSUAL (default seguro para días 1..28)
    dia_obj = int(dia_mes) if dia_mes is not None else 1
    dia_obj = max(1, min(28, dia_obj))
    hoy = ahora_local.date()
    for offset_mes in range(0, 3):
        mes_abs = (hoy.year * 12 + (hoy.month - 1)) + offset_mes
        anio_c, mes_c = divmod(mes_abs, 12)
        mes_c += 1
        max_d = calendar.monthrange(anio_c, mes_c)[1]
        dia_efectivo = min(dia_obj, max_d)
        cand_dt = datetime.combine(hoy.replace(year=anio_c, month=mes_c, day=dia_efectivo), hora_obj, tzinfo=tz)
        if cand_dt > ahora_local:
            return cand_dt.astimezone(UTC)
    return (ahora_local + timedelta(days=30)).astimezone(UTC)


def _marcar_acceso_revocado(
    suscripcion: SuscripcionReporte,
    *,
    empresa: Any,
    instante: datetime,
    motivo: str,
    actualizar_proxima: bool,
) -> dict[str, Any]:
    suscripcion.ultima_ejecucion_en = instante
    suscripcion.ultimo_estado = "ACCESO_REVOCADO"
    suscripcion.ultimo_error = str(motivo)[:500]
    if actualizar_proxima or suscripcion.proxima_ejecucion_en is None:
        suscripcion.proxima_ejecucion_en = calcular_proxima_ejecucion_suscripcion(
            frecuencia=suscripcion.frecuencia,
            hora_envio=suscripcion.hora_envio,
            minuto_envio=suscripcion.minuto_envio,
            dia_semana=suscripcion.dia_semana,
            dia_mes=suscripcion.dia_mes,
            empresa=empresa,
            referencia=instante,
        )
    suscripcion.save(update_fields=["ultima_ejecucion_en", "ultimo_estado", "ultimo_error", "proxima_ejecucion_en"])
    return {
        "estado": "ACCESO_REVOCADO",
        "enviado": False,
        "total_filas": 0,
        "motivo": suscripcion.ultimo_error,
        "proxima_ejecucion_en": (
            suscripcion.proxima_ejecucion_en.isoformat() if suscripcion.proxima_ejecucion_en else None
        ),
    }


def ejecutar_envio_suscripcion(
    suscripcion: SuscripcionReporte,
    *,
    usuario: Any = None,
    actualizar_proxima: bool = True,
    ahora: datetime | None = None,
) -> dict[str, Any]:
    """
    Ejecuta una ``SuscripcionReporte`` dentro del contexto RLS de su empresa:
      1. En ejecuciones programadas (``usuario is None``), resuelve el actor creador y valida que
         siga activo, vinculado a ``empresa`` y con permiso RBAC ``VER`` (incluyendo ``campos_ocultos``).
      2. Ejecuta ``ejecutar_reporte_declarativo``.
      3. Si ``total_filas == 0`` y ``enviar_si_vacio=False``, omite el correo con estado ``OMITIDO_VACIO``.
      4. Si corresponde enviar, renderiza el adjunto binario y despacha vía ``enviar_correo_con_adjuntos``.
      5. Actualiza ``ultima_ejecucion_en``, ``ultimo_estado``, ``ultimo_error`` y ``proxima_ejecucion_en``.
    """
    instante = ahora if ahora is not None else timezone.now()
    empresa = suscripcion.id_empresa
    reporte = suscripcion.reporte
    es_ejecucion_programada = usuario is None

    with rls.rls_tenant_context([empresa.pk]):
        if not reporte.activo:
            suscripcion.ultima_ejecucion_en = instante
            suscripcion.ultimo_estado = "REPORTE_INACTIVO"
            suscripcion.ultimo_error = "El reporte asociado se encuentra inactivo."
            if actualizar_proxima:
                suscripcion.proxima_ejecucion_en = calcular_proxima_ejecucion_suscripcion(
                    frecuencia=suscripcion.frecuencia,
                    hora_envio=suscripcion.hora_envio,
                    minuto_envio=suscripcion.minuto_envio,
                    dia_semana=suscripcion.dia_semana,
                    dia_mes=suscripcion.dia_mes,
                    empresa=empresa,
                    referencia=instante,
                )
            suscripcion.save(
                update_fields=["ultima_ejecucion_en", "ultimo_estado", "ultimo_error", "proxima_ejecucion_en"]
            )
            return {"estado": "REPORTE_INACTIVO", "enviado": False, "total_filas": 0}

        actor = usuario if not es_ejecucion_programada else (suscripcion.creado_por or reporte.creado_por)
        if es_ejecucion_programada and actor is not None:
            if not getattr(actor, "is_active", False):
                return _marcar_acceso_revocado(
                    suscripcion,
                    empresa=empresa,
                    instante=instante,
                    motivo="El usuario creador de la suscripción se encuentra inactivo.",
                    actualizar_proxima=actualizar_proxima,
                )
            pertenece_empresa = (
                bool(getattr(actor, "es_superusuario_omni", False)) or actor.empresas.filter(pk=empresa.pk).exists()
            )
            if not pertenece_empresa:
                return _marcar_acceso_revocado(
                    suscripcion,
                    empresa=empresa,
                    instante=instante,
                    motivo="El usuario creador ya no pertenece a la empresa de la suscripción.",
                    actualizar_proxima=actualizar_proxima,
                )

        try:
            resultado = ejecutar_reporte_declarativo(
                empresa=empresa,
                modelo_base=reporte.modelo_base,
                definicion=reporte.definicion_json or {},
                parametros_valores=suscripcion.parametros_valores or {},
                usuario=actor,
                reporte_obj=reporte,
                usar_cache=False,
            )
        except ReporteAccesoDenegadoError as exc:
            if es_ejecucion_programada:
                return _marcar_acceso_revocado(
                    suscripcion,
                    empresa=empresa,
                    instante=instante,
                    motivo=str(exc),
                    actualizar_proxima=actualizar_proxima,
                )
            raise
        total_filas = int(resultado.get("total_filas", 0))

        if total_filas == 0 and not suscripcion.enviar_si_vacio:
            suscripcion.ultima_ejecucion_en = instante
            suscripcion.ultimo_estado = "OMITIDO_VACIO"
            suscripcion.ultimo_error = ""
            if actualizar_proxima:
                suscripcion.proxima_ejecucion_en = calcular_proxima_ejecucion_suscripcion(
                    frecuencia=suscripcion.frecuencia,
                    hora_envio=suscripcion.hora_envio,
                    minuto_envio=suscripcion.minuto_envio,
                    dia_semana=suscripcion.dia_semana,
                    dia_mes=suscripcion.dia_mes,
                    empresa=empresa,
                    referencia=instante,
                )
            suscripcion.save(
                update_fields=["ultima_ejecucion_en", "ultimo_estado", "ultimo_error", "proxima_ejecucion_en"]
            )
            return {
                "estado": "OMITIDO_VACIO",
                "enviado": False,
                "total_filas": 0,
                "proxima_ejecucion_en": (
                    suscripcion.proxima_ejecucion_en.isoformat() if suscripcion.proxima_ejecucion_en else None
                ),
            }

        binario, mimetype, filename = renderizar_reporte_binario(
            suscripcion.formato,
            resultado,
            empresa=empresa,
            reporte_obj=reporte,
        )
        emp_nombre = getattr(empresa, "nombre_comercial", None) or getattr(empresa, "nombre_legal", "Omni ERP")
        asunto = f"[{emp_nombre}] {suscripcion.nombre} — {reporte.nombre}"
        cuerpo_texto = (
            f"Estimado equipo,\n\n"
            f"Adjunto encontrará el reporte programado '{reporte.nombre}' ({suscripcion.formato}) "
            f"con {total_filas} registro(s).\n\n"
            f"Generado automáticamente por Omni ERP."
        )
        cuerpo_html = (
            f"<p>Estimado equipo,</p>"
            f"<p>Adjunto encontrará el reporte programado <strong>{html_escape(reporte.nombre)}</strong> "
            f"(formato <code>{html_escape(suscripcion.formato)}</code>) con <strong>{total_filas}</strong> registro(s).</p>"
            f"<p><small>Generado automáticamente por Omni ERP · {html_escape(str(emp_nombre))}</small></p>"
        )

        enviar_correo_con_adjuntos(
            asunto=asunto,
            destinatarios=list(suscripcion.destinatarios_emails or []),
            cuerpo_texto=cuerpo_texto,
            cuerpo_html=cuerpo_html,
            adjuntos=[(filename, binario, mimetype)],
        )

        suscripcion.ultima_ejecucion_en = instante
        suscripcion.ultimo_estado = "ENVIADO"
        suscripcion.ultimo_error = ""
        if actualizar_proxima or suscripcion.proxima_ejecucion_en is None:
            suscripcion.proxima_ejecucion_en = calcular_proxima_ejecucion_suscripcion(
                frecuencia=suscripcion.frecuencia,
                hora_envio=suscripcion.hora_envio,
                minuto_envio=suscripcion.minuto_envio,
                dia_semana=suscripcion.dia_semana,
                dia_mes=suscripcion.dia_mes,
                empresa=empresa,
                referencia=instante,
            )
        suscripcion.save(
            update_fields=["ultima_ejecucion_en", "ultimo_estado", "ultimo_error", "proxima_ejecucion_en"]
        )

        return {
            "estado": "ENVIADO",
            "enviado": True,
            "total_filas": total_filas,
            "filename": filename,
            "formato": suscripcion.formato,
            "destinatarios": list(suscripcion.destinatarios_emails or []),
            "proxima_ejecucion_en": (
                suscripcion.proxima_ejecucion_en.isoformat() if suscripcion.proxima_ejecucion_en else None
            ),
        }


@shared_task(name="personalizacion.despachar_suscripciones_reportes")
def despachar_suscripciones_reportes() -> dict[str, Any]:
    """
    Tarea periódica Celery Beat (cada 15 min): despacha todas las ``SuscripcionReporte`` vencidas
    aislando estrictamente cada ejecución en ``rls_tenant_context([empresa_id])``.
    """
    ahora = timezone.now()
    # Nota RLS: rls_bypass acotado únicamente a recolectar pares (id_suscripcion, id_empresa_id) vencidos.
    with rls.rls_bypass():
        pendientes = list(
            SuscripcionReporte.objects.filter(
                activo=True,
                id_empresa__activo=True,
            )
            .filter(Q(proxima_ejecucion_en__lte=ahora) | Q(proxima_ejecucion_en__isnull=True))
            .values_list("id_suscripcion", "id_empresa_id")
        )

    enviadas = 0
    omitidas = 0
    errores = 0

    for id_suscripcion, empresa_id in pendientes:
        try:
            with rls.rls_tenant_context([empresa_id]):
                susc = (
                    SuscripcionReporte.objects.select_related(
                        "id_empresa",
                        "reporte",
                        "creado_por",
                        "reporte__creado_por",
                    )
                    .filter(pk=id_suscripcion, id_empresa_id=empresa_id, activo=True)
                    .first()
                )
                if susc is None:
                    continue
                res = ejecutar_envio_suscripcion(susc, actualizar_proxima=True, ahora=ahora)
                if res.get("enviado"):
                    enviadas += 1
                else:
                    omitidas += 1
        except Exception as exc:  # noqa: BLE001
            errores += 1
            logger.exception("Error despachando suscripción de reporte %s (empresa %s)", id_suscripcion, empresa_id)
            try:
                with rls.rls_tenant_context([empresa_id]):
                    susc_err = (
                        SuscripcionReporte.objects.select_related("id_empresa")
                        .filter(pk=id_suscripcion, id_empresa_id=empresa_id)
                        .first()
                    )
                    if susc_err is not None:
                        susc_err.ultima_ejecucion_en = ahora
                        susc_err.ultimo_estado = "ERROR"
                        susc_err.ultimo_error = str(exc)[:500]
                        susc_err.proxima_ejecucion_en = calcular_proxima_ejecucion_suscripcion(
                            frecuencia=susc_err.frecuencia,
                            hora_envio=susc_err.hora_envio,
                            minuto_envio=susc_err.minuto_envio,
                            dia_semana=susc_err.dia_semana,
                            dia_mes=susc_err.dia_mes,
                            empresa=susc_err.id_empresa,
                            referencia=ahora,
                        )
                        susc_err.save(
                            update_fields=[
                                "ultima_ejecucion_en",
                                "ultimo_estado",
                                "ultimo_error",
                                "proxima_ejecucion_en",
                            ]
                        )
            except Exception:  # noqa: BLE001
                logger.exception("No se pudo persistir estado ERROR en suscripción %s", id_suscripcion)

    return {
        "evaluadas": len(pendientes),
        "enviadas": enviadas,
        "omitidas": omitidas,
        "errores": errores,
    }


@shared_task(name="personalizacion.enviar_webhook_conector_dsl", ignore_result=True)
def enviar_webhook_conector_dsl(
    *,
    url: str,
    metodo: str = "POST",
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> None:
    """Despacha un webhook declarativo DSL en worker Celery validando anti-SSRF/DNS-pinning."""
    from . import dsl  # noqa: PLC0415

    dsl._enviar_webhook(url, metodo, dict(payload or {}), dict(headers or {}))
