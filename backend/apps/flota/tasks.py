"""Tareas programadas Celery de Flota Patrimonial bajo RLS fail-closed (Plan 10 · PR-10.11)."""

from __future__ import annotations

import logging

from celery import shared_task

from apps.core import rls

from .services import evaluar_vencimientos_documentos

logger = logging.getLogger("omni.flota")


@shared_task(name="flota.verificar_vencimientos_documentos_todos")
def verificar_vencimientos_documentos_todos() -> list[dict]:
    """Evalúa diariamente el vencimiento de pólizas/permisos de todas las empresas activas."""
    from apps.core.models import Empresa

    with rls.rls_bypass():
        empresas = list(Empresa.objects.filter(activo=True).only("id_empresa"))

    resultados = []
    for emp in empresas:
        with rls.rls_tenant_context([emp.pk]):
            res = evaluar_vencimientos_documentos(emp)
            resultados.append(res)
    return resultados
