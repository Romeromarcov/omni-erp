"""Asistente de Cutover Gradual ERP Externo -> Omni ERP (Plan 11 Ola 3)."""

from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.core.exceptions import DomainError
from apps.core.services_onboarding import (
    CATALOGO_MICRO_APPS,
    OPT_IN_MICRO_APPS,
    inicializar_empresa_operativa,
    normalizar_slug_modulo,
    validar_modulos_activos,
    validar_modulos_contra_plan,
)

from .models import ConectorInstancia, EntidadSincronizada, EventoOutbox


class CutoverError(DomainError):
    """Error de precondición o transición en el asistente de cutover gradual."""


def _modulos_permitidos_plan(empresa) -> list[str] | None:
    from apps.saas.models import suscripcion_activa

    sus = suscripcion_activa(empresa)
    if sus is None or getattr(sus, "id_plan_id", None) is None:
        return None
    permitidos = getattr(sus.id_plan, "modulos_permitidos", None) or []
    if not permitidos:
        return None
    return [normalizar_slug_modulo(m) for m in permitidos if str(m).strip()]


def evaluar_cutover_empresa(empresa) -> dict[str, Any]:
    """Evalúa el estado de preparación para cutover gradual por micro-app."""
    from apps.contabilidad.models import MapeoContable, PeriodoContable, PlanCuentas
    from apps.contabilidad.services import contabilidad_habilitada
    from apps.core.permissions import empresa_tiene_modulo_activo

    conectores_qs = ConectorInstancia.objects.filter(id_empresa=empresa, activo=True)
    total_conectores = conectores_qs.count()
    activos = conectores_qs.filter(estado="activo").count()
    con_error = conectores_qs.filter(estado="error").count()
    configurando = conectores_qs.filter(estado="configurando").count()
    conectores_saludables = activos > 0 and con_error == 0

    mapeos_total = EntidadSincronizada.objects.filter(id_instancia__id_empresa=empresa).count()
    mapeos_por_tipo: dict[str, int] = {}
    for row in (
        EntidadSincronizada.objects.filter(id_instancia__id_empresa=empresa).values_list("tipo_entidad").distinct()
    ):
        tipo = row[0]
        mapeos_por_tipo[tipo] = EntidadSincronizada.objects.filter(
            id_instancia__id_empresa=empresa,
            tipo_entidad=tipo,
        ).count()

    outbox_qs = EventoOutbox.objects.filter(id_empresa=empresa, activo=True)
    outbox_dlq = outbox_qs.filter(estado=EventoOutbox.Estado.DLQ).count()
    outbox_pendientes = outbox_qs.filter(estado=EventoOutbox.Estado.PENDIENTE).count()
    outbox_fallidos = outbox_qs.filter(estado=EventoOutbox.Estado.FALLIDO).count()
    outbox_enviados = outbox_qs.filter(estado=EventoOutbox.Estado.ENVIADO).count()
    sin_dlq = outbox_dlq == 0

    plan_cuentas_count = PlanCuentas.objects.filter(id_empresa=empresa, activo=True).count()
    mapeos_contables_count = MapeoContable.objects.filter(id_empresa=empresa, activo=True).count()
    periodos_abiertos_count = PeriodoContable.objects.filter(id_empresa=empresa, estado="ABIERTO").count()
    contabilidad_lista = plan_cuentas_count > 0 and mapeos_contables_count > 0 and periodos_abiertos_count > 0

    permitidos_plan = _modulos_permitidos_plan(empresa)
    modulos_activos_raw = list(getattr(empresa, "modulos_activos", None) or [])

    if contabilidad_habilitada(empresa) and total_conectores == 0:
        modo_operacion = "COMPLETO"
    elif total_conectores > 0:
        modo_operacion = "HIBRIDO_CUTOVER"
    else:
        modo_operacion = "STANDALONE"

    checklist_modulos: list[dict[str, Any]] = []
    for item in CATALOGO_MICRO_APPS:
        slug = item["id"]
        if slug == "core":
            continue
        activo = empresa_tiene_modulo_activo(empresa, slug)
        permitido = permitidos_plan is None or slug in permitidos_plan
        faltantes: list[str] = []
        if not permitido:
            faltantes.append("Incluir módulo en el Plan SaaS de la empresa")
        if not sin_dlq:
            faltantes.append(f"Resolver {outbox_dlq} evento(s) Outbox en DLQ")
        if slug == "contabilidad" and not contabilidad_lista:
            if plan_cuentas_count == 0:
                faltantes.append("Inicializar Plan de Cuentas")
            if mapeos_contables_count == 0:
                faltantes.append("Configurar Mapeo Contable")
            if periodos_abiertos_count == 0:
                faltantes.append("Abrir un Período Contable")
        elif total_conectores > 0 and not conectores_saludables:
            faltantes.append("Verificar salud del conector externo (sin estado error)")

        checklist_modulos.append(
            {
                "modulo": slug,
                "nombre": item["nombre"],
                "categoria": item["categoria"],
                "activo": activo,
                "opt_in": slug in OPT_IN_MICRO_APPS,
                "permitido_por_plan": permitido,
                "listo_para_activar": len(faltantes) == 0,
                "requisitos_faltantes": faltantes,
            }
        )

    return {
        "empresa_id": str(empresa.pk),
        "modo_operacion": modo_operacion,
        "contabilidad_habilitada": contabilidad_habilitada(empresa),
        "modulos_activos": modulos_activos_raw,
        "checks": {
            "conectores": {
                "total": total_conectores,
                "activos": activos,
                "con_error": con_error,
                "configurando": configurando,
                "saludable": conectores_saludables,
            },
            "mapeo_basico": {
                "total_entidades": mapeos_total,
                "por_tipo": mapeos_por_tipo,
                "completo": mapeos_total > 0,
            },
            "outbox": {
                "pendientes": outbox_pendientes,
                "fallidos": outbox_fallidos,
                "dlq": outbox_dlq,
                "enviados": outbox_enviados,
                "sin_dlq": sin_dlq,
            },
            "contabilidad": {
                "plan_cuentas": plan_cuentas_count,
                "mapeos_contables": mapeos_contables_count,
                "periodos_abiertos": periodos_abiertos_count,
                "lista": contabilidad_lista,
            },
        },
        "modulos": checklist_modulos,
    }


@transaction.atomic
def ejecutar_transicion_cutover(
    empresa,
    *,
    modulos_activar: list[str],
    forzar_sin_conector: bool = False,
    crear_plan_cuentas_si_falta: bool = False,
    usuario=None,
) -> dict[str, Any]:
    """Activa progresivamente módulos en una empresa validando precondiciones de cutover."""
    if not modulos_activar:
        raise CutoverError("Debe especificar al menos un módulo a activar.")

    normalizados = validar_modulos_activos(modulos_activar)
    validar_modulos_contra_plan(empresa, normalizados)

    estado = evaluar_cutover_empresa(empresa)
    if not estado["checks"]["outbox"]["sin_dlq"]:
        raise CutoverError(
            "No se puede ejecutar la transición de cutover mientras existan eventos Outbox en estado DLQ."
        )

    if (
        estado["checks"]["conectores"]["total"] > 0
        and not estado["checks"]["conectores"]["saludable"]
        and not forzar_sin_conector
    ):
        raise CutoverError(
            "El conector ERP presenta errores o no está activo; ejecute test de conexión antes del cutover."
        )

    quiere_contabilidad = "contabilidad" in normalizados
    if quiere_contabilidad:
        if not estado["checks"]["contabilidad"]["plan_cuentas"]:
            if crear_plan_cuentas_si_falta:
                inicializar_empresa_operativa(
                    empresa,
                    crear_plan_cuentas=True,
                    activar_contabilidad=True,
                    modulos_activos=None,
                )
                empresa.refresh_from_db()
            else:
                raise CutoverError(
                    "Contabilidad requiere Plan de Cuentas inicializado antes del cutover "
                    "(o active crear_plan_cuentas_si_falta=true)."
                )
        empresa.contabilidad_activa = True

    actuales = list(empresa.modulos_activos or [])
    if not actuales:
        # Si usaba configuración abierta ([]), preservar todos los módulos estándar
        # al agregar opt-in o consolidar lista explícita.
        base = [item["id"] for item in CATALOGO_MICRO_APPS if item["id"] not in OPT_IN_MICRO_APPS]
    else:
        base = [normalizar_slug_modulo(m) for m in actuales]
        if "core" not in base:
            base.insert(0, "core")

    combinados: list[str] = list(base)
    for mod in normalizados:
        if mod not in combinados:
            combinados.append(mod)

    empresa.modulos_activos = combinados
    update_fields = ["modulos_activos", "fecha_actualizacion"]
    if quiere_contabilidad:
        update_fields.append("contabilidad_activa")
    empresa.save(update_fields=update_fields)

    return evaluar_cutover_empresa(empresa)
