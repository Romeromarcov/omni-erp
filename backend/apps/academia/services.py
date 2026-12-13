"""Servicios de dominio de Academia Omni 360 (Plan 12 · Ola E).

Incluye:
- Catálogo adaptado a ``Empresa.modulos_activos`` y roles del usuario.
- Registro de lecciones y validación en servidor de simuladores sandbox.
- Misiones prácticas Día 1 verificadas contra el ORM bajo ``rls_tenant_context``.
- Motor de examen final anti-trampa con barajado criptográfico y calificación en servidor.
- Tablero gerencial de adopción, leaderboard XP y matriz usuario × ruta.
- Gate opcional ``verificar_certificacion_pos_requerida`` para apertura de sesión POS.
"""

from __future__ import annotations

import secrets
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.core import rls
from apps.core.models import Contacto, Empresa, RolPermisos, UsuarioRoles, Usuarios
from apps.core.permissions import tiene_permiso_admin_empresa

from .catalogo_rutas import (
    CATALOGO_RUTAS_ACADEMIA,
    XP_POR_CERTIFICACION,
    XP_POR_LECCION,
    XP_POR_MISION,
    XP_POR_SIMULADOR,
    obtener_ruta_catalogo,
    ruta_disponible_en_empresa,
    ruta_recomendada_para_usuario,
    serializar_ruta_sin_respuestas,
)
from .models import (
    CODIGOS_RUTAS_OFICIALES,
    ConfiguracionAcademiaEmpresa,
    MisionPracticaUsuario,
    ProgresoRutaAcademia,
    SesionExamenAcademia,
)

_SECURE_RNG = secrets.SystemRandom()
DURACION_EXAMEN_MINUTOS = 45

_ROLES_GESTION_ACADEMIA = (
    "supervisor",
    "supervisor academia",
    "instructor academia",
    "gerente",
    "gerente general",
    "director",
)
_PERMISOS_GESTION_ACADEMIA = (
    "academia.supervisar",
    "academia.gestionar",
    "academia.admin",
    "core.gestionar_empresa",
)


class AcademiaError(Exception):
    """Error de negocio controlado en Academia Omni 360."""


def _puntaje_redondeado(aciertos: int, total: int) -> int:
    if total <= 0 or aciertos <= 0:
        return 0
    return min(100, int((aciertos * 100) / total + 0.5))


def nombres_roles_usuario_en_empresa(usuario: Usuarios, empresa: Empresa) -> list[str]:
    """Obtiene los nombres de roles activos del usuario dentro de ``empresa`` (o globales)."""
    return list(
        UsuarioRoles.objects.filter(id_usuario=usuario, id_rol__activo=True)
        .filter(Q(id_rol__id_empresa=empresa) | Q(id_rol__id_empresa__isnull=True))
        .values_list("id_rol__nombre_rol", flat=True)
    )


def tiene_permiso_gestion_academia(usuario: Any, empresa: Empresa) -> bool:
    """True si ``usuario`` es administrador de la empresa o posee rol/permiso de supervisión Academia."""
    if usuario is None or not getattr(usuario, "is_authenticated", False):
        return False
    if tiene_permiso_admin_empresa(usuario, empresa):
        return True

    rol_ids = list(
        UsuarioRoles.objects.filter(id_usuario=usuario, id_rol__activo=True)
        .filter(Q(id_rol__id_empresa=empresa) | Q(id_rol__id_empresa__isnull=True))
        .values_list("id_rol_id", flat=True)
    )
    if not rol_ids:
        return False

    nombre_q = Q()
    for nombre in _ROLES_GESTION_ACADEMIA:
        nombre_q |= Q(id_rol__nombre_rol__iexact=nombre)
    if UsuarioRoles.objects.filter(nombre_q, id_usuario=usuario, id_rol_id__in=rol_ids).exists():
        return True

    return RolPermisos.objects.filter(
        id_rol_id__in=rol_ids,
        id_permiso__activo=True,
        id_permiso__codigo_permiso__in=_PERMISOS_GESTION_ACADEMIA,
    ).exists()


def obtener_datos_configuracion_academia(empresa: Empresa) -> dict[str, Any]:
    """Devuelve la política vigente de Academia para ``empresa`` sin mutar BD en lecturas."""
    cfg = (
        ConfiguracionAcademiaEmpresa.objects.filter(id_empresa=empresa)
        .order_by("-activo", "-fecha_actualizacion")
        .first()
    )
    if cfg is None:
        return {
            "id_configuracion": None,
            "id_empresa": str(empresa.pk),
            "umbral_aprobacion_examen": 85,
            "exigir_certificacion_pos": False,
            "habilitar_misiones_reales": True,
            "activo": True,
        }
    return {
        "id_configuracion": str(cfg.id_configuracion),
        "id_empresa": str(cfg.id_empresa_id),
        "umbral_aprobacion_examen": int(cfg.umbral_aprobacion_examen) if cfg.activo else 85,
        "exigir_certificacion_pos": bool(cfg.exigir_certificacion_pos and cfg.activo),
        "habilitar_misiones_reales": bool(cfg.habilitar_misiones_reales) if cfg.activo else True,
        "activo": bool(cfg.activo),
    }


def verificar_certificacion_pos_requerida(empresa: Any, usuario: Any) -> None:
    """Gate opcional y desacoplado antes de abrir sesión de caja física POS.

    Por defecto ``exigir_certificacion_pos=False`` (0 impacto en flujos existentes).
    Cuando la empresa activa ``ConfiguracionAcademiaEmpresa(exigir_certificacion_pos=True, activo=True)``,
    exige que el cajero posea certificado emitido en la ruta ``CAJERO_POS``.
    """
    if empresa is None or usuario is None:
        return
    exige = ConfiguracionAcademiaEmpresa.objects.filter(
        id_empresa=empresa,
        activo=True,
        exigir_certificacion_pos=True,
    ).exists()
    if not exige:
        return

    certificado = ProgresoRutaAcademia.objects.filter(
        id_empresa=empresa,
        usuario=usuario,
        codigo_ruta="CAJERO_POS",
        certificado_emitido=True,
        activo=True,
    ).exists()
    if not certificado:
        raise DjangoValidationError(
            "La política de la empresa exige completar y aprobar la certificación 'CAJERO_POS' "
            "en Academia Omni 360 antes de abrir una sesión de caja POS."
        )


def _obtener_o_crear_progreso(empresa: Empresa, usuario: Usuarios, codigo_ruta: str) -> ProgresoRutaAcademia:
    progreso, _ = ProgresoRutaAcademia.objects.get_or_create(
        id_empresa=empresa,
        usuario=usuario,
        codigo_ruta=codigo_ruta,
        defaults={
            "lecciones_completadas": [],
            "simuladores_completados": [],
            "misiones_completadas": [],
            "porcentaje_avance": 0,
            "puntos_xp": 0,
        },
    )
    if not progreso.activo:
        progreso.activo = True
    return progreso


def _recalcular_metricas_progreso(progreso: ProgresoRutaAcademia, ruta_def: dict[str, Any]) -> None:
    cods_lec = {lec["codigo"] for lec in ruta_def["lecciones"]}
    cods_sim = {sim["codigo"] for sim in ruta_def["simuladores"]}
    cods_mis = {mis["codigo"] for mis in ruta_def["misiones"]}

    lec_ok = [c for c in (progreso.lecciones_completadas or []) if c in cods_lec]
    sim_ok = [c for c in (progreso.simuladores_completados or []) if c in cods_sim]
    mis_ok = [c for c in (progreso.misiones_completadas or []) if c in cods_mis]

    progreso.lecciones_completadas = list(dict.fromkeys(lec_ok))
    progreso.simuladores_completados = list(dict.fromkeys(sim_ok))
    progreso.misiones_completadas = list(dict.fromkeys(mis_ok))

    total_practico = max(1, len(cods_lec) + len(cods_sim) + len(cods_mis))
    hechos = (
        len(progreso.lecciones_completadas)
        + len(progreso.simuladores_completados)
        + len(progreso.misiones_completadas)
    )
    avance_practico = min(80, int(round((hechos / total_practico) * 80)))
    progreso.porcentaje_avance = 100 if progreso.certificado_emitido else avance_practico

    xp = (
        len(progreso.lecciones_completadas) * XP_POR_LECCION
        + len(progreso.simuladores_completados) * XP_POR_SIMULADOR
        + len(progreso.misiones_completadas) * XP_POR_MISION
        + int(progreso.puntaje_mejor_examen or 0)
        + (XP_POR_CERTIFICACION if progreso.certificado_emitido else 0)
    )
    progreso.puntos_xp = xp


def _serializar_progreso(progreso: ProgresoRutaAcademia | None, codigo_ruta: str) -> dict[str, Any]:
    if progreso is None:
        return {
            "codigo_ruta": codigo_ruta,
            "lecciones_completadas": [],
            "simuladores_completados": [],
            "misiones_completadas": [],
            "porcentaje_avance": 0,
            "puntos_xp": 0,
            "certificado_emitido": False,
            "codigo_certificado": "",
            "fecha_certificacion": None,
            "puntaje_mejor_examen": 0,
        }
    return {
        "id_progreso": str(progreso.id_progreso),
        "codigo_ruta": progreso.codigo_ruta,
        "lecciones_completadas": list(progreso.lecciones_completadas or []),
        "simuladores_completados": list(progreso.simuladores_completados or []),
        "misiones_completadas": list(progreso.misiones_completadas or []),
        "porcentaje_avance": int(progreso.porcentaje_avance),
        "puntos_xp": int(progreso.puntos_xp),
        "certificado_emitido": bool(progreso.certificado_emitido),
        "codigo_certificado": progreso.codigo_certificado or "",
        "fecha_certificacion": progreso.fecha_certificacion.isoformat() if progreso.fecha_certificacion else None,
        "puntaje_mejor_examen": int(progreso.puntaje_mejor_examen),
    }


def _validar_ruta_activa_para_empresa(empresa: Empresa, codigo_ruta: str) -> dict[str, Any]:
    ruta_def = obtener_ruta_catalogo(codigo_ruta)
    if ruta_def is None:
        raise AcademiaError(f"La ruta '{codigo_ruta}' no existe en el catálogo de Academia Omni 360.")
    if not ruta_disponible_en_empresa(empresa, ruta_def):
        mod = ruta_def.get("modulo_asociado")
        raise AcademiaError(f"La ruta '{codigo_ruta}' requiere que la micro-app '{mod}' esté activa en la empresa.")
    return ruta_def


def obtener_catalogo_usuario(
    empresa: Empresa,
    usuario: Usuarios,
    *,
    incluir_inactivas: bool = False,
) -> dict[str, Any]:
    """Construye el catálogo de rutas adaptado a ``empresa.modulos_activos`` y al rol de ``usuario``."""
    with rls.rls_tenant_context([empresa.pk]):
        cfg = obtener_datos_configuracion_academia(empresa)
        roles_usuario = nombres_roles_usuario_en_empresa(usuario, empresa)
        es_gestor = tiene_permiso_gestion_academia(usuario, empresa)

        progresos_map = {
            p.codigo_ruta: p
            for p in ProgresoRutaAcademia.objects.filter(id_empresa=empresa, usuario=usuario, activo=True)
        }
        misiones_map = {
            m.codigo_mision: {
                "codigo_mision": m.codigo_mision,
                "codigo_ruta": m.codigo_ruta,
                "estado": m.estado,
                "iniciada_en": m.iniciada_en.isoformat(),
                "completada_en": m.completada_en.isoformat() if m.completada_en else None,
                "evidencia": m.evidencia_json or {},
            }
            for m in MisionPracticaUsuario.objects.filter(id_empresa=empresa, usuario=usuario, activo=True)
        }

        rutas_out: list[dict[str, Any]] = []
        xp_total = 0
        certificados_total = 0
        for ruta_def in CATALOGO_RUTAS_ACADEMIA:
            disponible = ruta_disponible_en_empresa(empresa, ruta_def)
            if not disponible and not incluir_inactivas:
                continue
            prog = progresos_map.get(ruta_def["codigo"])
            prog_data = _serializar_progreso(prog, ruta_def["codigo"])
            xp_total += prog_data["puntos_xp"]
            if prog_data["certificado_emitido"]:
                certificados_total += 1

            item = serializar_ruta_sin_respuestas(ruta_def)
            item["disponible_empresa"] = disponible
            item["recomendada"] = ruta_recomendada_para_usuario(empresa, roles_usuario, ruta_def)
            item["progreso"] = prog_data
            for mis in item["misiones"]:
                mis["estado_usuario"] = misiones_map.get(mis["codigo"])
            rutas_out.append(item)

        avance_promedio = (
            int(round(sum(r["progreso"]["porcentaje_avance"] for r in rutas_out) / len(rutas_out))) if rutas_out else 0
        )
        return {
            "empresa_id": str(empresa.pk),
            "nombre_empresa": empresa.nombre_comercial or empresa.nombre_legal,
            "modulos_activos": list(empresa.modulos_activos or []),
            "roles_usuario": roles_usuario,
            "puede_gestionar_academia": es_gestor,
            "configuracion": cfg,
            "resumen_usuario": {
                "puntos_xp_totales": xp_total,
                "certificados_emitidos": certificados_total,
                "rutas_disponibles": len(rutas_out),
                "porcentaje_avance_global": avance_promedio,
            },
            "rutas": rutas_out,
        }


@transaction.atomic
def completar_leccion_ruta(
    empresa: Empresa,
    usuario: Usuarios,
    codigo_ruta: str,
    codigo_leccion: str,
) -> dict[str, Any]:
    """Marca una lección como completada y recalcula avance y XP del usuario."""
    with rls.rls_tenant_context([empresa.pk]):
        ruta_def = _validar_ruta_activa_para_empresa(empresa, codigo_ruta)
        codigos_validos = {lec["codigo"] for lec in ruta_def["lecciones"]}
        cod_limpio = str(codigo_leccion or "").strip().upper()
        if cod_limpio not in codigos_validos:
            raise AcademiaError(f"La lección '{codigo_leccion}' no pertenece a la ruta '{ruta_def['codigo']}'.")

        progreso = _obtener_o_crear_progreso(empresa, usuario, ruta_def["codigo"])
        actuales = list(progreso.lecciones_completadas or [])
        if cod_limpio not in actuales:
            actuales.append(cod_limpio)
        progreso.lecciones_completadas = actuales
        _recalcular_metricas_progreso(progreso, ruta_def)
        progreso.full_clean()
        progreso.save()
        return _serializar_progreso(progreso, ruta_def["codigo"])


def _validar_payload_simulador_servidor(
    tipo_simulador: str,
    datos_ejercicio: dict[str, Any] | None,
) -> dict[str, Any]:
    """Verifica matemáticamente en backend las respuestas clave de un ejercicio sandbox cuando se envían."""
    if not datos_ejercicio:
        return {"verificado_servidor": True}

    if tipo_simulador == "SIM_POS_IGTF_MIXTO":
        if "pago_divisa_usd" in datos_ejercicio and "igtf_calculado_usd" in datos_ejercicio:
            try:
                divisa = Decimal(str(datos_ejercicio["pago_divisa_usd"]))
                igtf_rep = Decimal(str(datos_ejercicio["igtf_calculado_usd"]))
            except (InvalidOperation, ValueError, TypeError) as exc:
                raise AcademiaError("Montos numéricos inválidos en el simulador POS/IGTF.") from exc
            esperado = (divisa * Decimal("0.03")).quantize(Decimal("0.01"))
            if abs(igtf_rep - esperado) > Decimal("0.02"):
                raise AcademiaError(
                    f"Cálculo de IGTF incorrecto: para ${divisa:.2f} en divisa el 3 % esperado es ${esperado}."
                )
        return {"verificado_servidor": True, "tipo": tipo_simulador}

    if tipo_simulador == "SIM_FISCAL_SENIAT":
        rif_raw = datos_ejercicio.get("rif_validado")
        if rif_raw:
            from apps.localizacion_ve.validators import verificar_digito_rif  # noqa: PLC0415

            if not verificar_digito_rif(str(rif_raw)):
                raise AcademiaError(f"El RIF '{rif_raw}' no supera la validación Módulo 11 oficial SENIAT.")
        return {"verificado_servidor": True, "tipo": tipo_simulador}

    if tipo_simulador == "SIM_GALPON_FLUJO":
        if all(k in datos_ejercicio for k in ("cantidad_total", "unidades_por_caja", "cajas", "unidades_sueltas")):
            try:
                total = int(datos_ejercicio["cantidad_total"])
                upc = int(datos_ejercicio["unidades_por_caja"])
                cajas = int(datos_ejercicio["cajas"])
                sueltas = int(datos_ejercicio["unidades_sueltas"])
            except (ValueError, TypeError) as exc:
                raise AcademiaError("Valores enteros inválidos en simulador de empaque Cajas + Unidades.") from exc
            if upc <= 0 or total < 0:
                raise AcademiaError("unidades_por_caja debe ser mayor a 0.")
            if cajas != total // upc or sueltas != total % upc:
                raise AcademiaError(
                    f"Conversión incorrecta: {total} und a {upc} und/caja equivale a "
                    f"{total // upc} cajas + {total % upc} unidades sueltas."
                )
        return {"verificado_servidor": True, "tipo": tipo_simulador}

    return {"verificado_servidor": True, "tipo": tipo_simulador}


@transaction.atomic
def completar_simulador_ruta(
    empresa: Empresa,
    usuario: Usuarios,
    codigo_ruta: str,
    codigo_simulador: str,
    puntaje_obtenido: int = 100,
    datos_ejercicio: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Valida el ejercicio sandbox en servidor y registra el simulador completado."""
    with rls.rls_tenant_context([empresa.pk]):
        ruta_def = _validar_ruta_activa_para_empresa(empresa, codigo_ruta)
        cod_limpio = str(codigo_simulador or "").strip().upper()
        sim_def = next((s for s in ruta_def["simuladores"] if s["codigo"] == cod_limpio), None)
        if sim_def is None:
            raise AcademiaError(f"El simulador '{codigo_simulador}' no pertenece a la ruta '{ruta_def['codigo']}'.")

        validacion = _validar_payload_simulador_servidor(sim_def["tipo_simulador"], datos_ejercicio)
        minimo = int(sim_def.get("puntaje_minimo", 75))
        if int(puntaje_obtenido) < minimo:
            raise AcademiaError(
                f"Necesitas al menos {minimo} puntos en el simulador para aprobarlo (obtuviste {puntaje_obtenido})."
            )

        progreso = _obtener_o_crear_progreso(empresa, usuario, ruta_def["codigo"])
        actuales = list(progreso.simuladores_completados or [])
        if cod_limpio not in actuales:
            actuales.append(cod_limpio)
        progreso.simuladores_completados = actuales
        _recalcular_metricas_progreso(progreso, ruta_def)
        progreso.full_clean()
        progreso.save()
        return {
            "aprobado": True,
            "validacion": validacion,
            "progreso": _serializar_progreso(progreso, ruta_def["codigo"]),
        }


def _buscar_definicion_mision(codigo_mision: str) -> tuple[dict[str, Any], dict[str, Any]]:
    cod = str(codigo_mision or "").strip().upper()
    for ruta_def in CATALOGO_RUTAS_ACADEMIA:
        for mis in ruta_def["misiones"]:
            if mis["codigo"] == cod:
                return ruta_def, mis
    raise AcademiaError(f"La misión '{codigo_mision}' no existe en Academia Omni 360.")


@transaction.atomic
def iniciar_mision_real(
    empresa: Empresa,
    usuario: Usuarios,
    codigo_mision: str,
) -> dict[str, Any]:
    """Inicia o reinicia la marca temporal ``iniciada_en`` de una misión práctica Día 1."""
    with rls.rls_tenant_context([empresa.pk]):
        cfg = obtener_datos_configuracion_academia(empresa)
        if not cfg["habilitar_misiones_reales"]:
            raise AcademiaError(
                "Las misiones prácticas reales están deshabilitadas en la configuración de la empresa."
            )

        ruta_def, mis_def = _buscar_definicion_mision(codigo_mision)
        if not ruta_disponible_en_empresa(empresa, ruta_def):
            raise AcademiaError(
                f"La misión '{mis_def['codigo']}' requiere activar la micro-app '{ruta_def['modulo_asociado']}'."
            )

        ahora = timezone.now()
        mision, created = MisionPracticaUsuario.objects.get_or_create(
            id_empresa=empresa,
            usuario=usuario,
            codigo_mision=mis_def["codigo"],
            defaults={
                "codigo_ruta": ruta_def["codigo"],
                "estado": "EN_PROGRESO",
                "iniciada_en": ahora,
                "evidencia_json": {},
            },
        )
        if not created and mision.estado != "COMPLETADA":
            mision.iniciada_en = ahora
            mision.codigo_ruta = ruta_def["codigo"]
            mision.activo = True
            mision.save(update_fields=["iniciada_en", "codigo_ruta", "activo", "fecha_actualizacion"])

        return {
            "id_mision_usuario": str(mision.id_mision_usuario),
            "codigo_ruta": mision.codigo_ruta,
            "codigo_mision": mision.codigo_mision,
            "estado": mision.estado,
            "iniciada_en": mision.iniciada_en.isoformat(),
            "completada_en": mision.completada_en.isoformat() if mision.completada_en else None,
            "instrucciones": mis_def["instrucciones"],
            "ruta_frontend": mis_def["ruta_frontend"],
        }


def _verificar_evidencia_orm_mision(
    empresa: Empresa,
    usuario: Usuarios,
    codigo_mision: str,
    desde_dt,
) -> tuple[bool, str, dict[str, Any]]:
    """Inspecciona el ORM dentro del contexto RLS del tenant buscando la acción posterior a ``desde_dt``."""
    desde = desde_dt - timedelta(seconds=1)

    if codigo_mision == "MISION_ESEN_TAREA_O_CONTACTO":
        from apps.crm.models import Cliente  # noqa: PLC0415
        from apps.notificaciones.models import MensajeChatterDocumento  # noqa: PLC0415
        from apps.tareas.models import Tarea  # noqa: PLC0415

        tareas_cnt = (
            Tarea.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde)
            .filter(Q(creado_por=usuario) | Q(asignado_a=usuario) | Q(creado_por__isnull=True))
            .count()
        )
        if tareas_cnt > 0:
            return (
                True,
                "¡Tarea operativa verificada exitosamente en tu empresa!",
                {"tipo_entidad": "tareas.Tarea", "registros_detectados": tareas_cnt},
            )
        contactos_cnt = Contacto.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        clientes_cnt = Cliente.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        chatter_cnt = MensajeChatterDocumento.objects.filter(
            id_empresa=empresa,
            autor=usuario,
            fecha_creacion__gte=desde,
        ).count()
        total = contactos_cnt + clientes_cnt + chatter_cnt
        if total > 0:
            return (
                True,
                "¡Registro colaborativo/contacto verificado en Omni ERP!",
                {"tipo_entidad": "core.Contacto/Chatter", "registros_detectados": total},
            )
        return (
            False,
            "Aún no detectamos una Tarea, Contacto o nota de Chatter creados desde que iniciaste la misión.",
            {},
        )

    if codigo_mision == "MISION_POS_SESION_O_PEDIDO":
        from apps.finanzas.models import Pago, SesionCajaFisica  # noqa: PLC0415
        from apps.ventas.models import FacturaFiscal, Pedido  # noqa: PLC0415

        sesiones = SesionCajaFisica.objects.filter(
            empresa=empresa,
            usuario=usuario,
            fecha_apertura__gte=desde,
        ).count()
        if sesiones > 0:
            return (
                True,
                "¡Sesión de Caja Física abierta y verificada en el servidor!",
                {"tipo_entidad": "finanzas.SesionCajaFisica", "registros_detectados": sesiones},
            )
        pedidos = Pedido.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        facturas = FacturaFiscal.objects.filter(id_empresa=empresa, fecha_emision__gte=desde.date()).count()
        pagos = Pago.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        if pedidos + facturas + pagos > 0:
            return (
                True,
                "¡Operación de mostrador/cobro verificada en Ventas y Finanzas!",
                {"tipo_entidad": "ventas.OperacionPOS", "registros_detectados": pedidos + facturas + pagos},
            )
        return (
            False,
            "No encontramos una apertura de sesión de caja ni un pedido/cobro registrado desde que iniciaste la misión.",
            {},
        )

    if codigo_mision == "MISION_CRM_CLIENTE_O_COTIZACION":
        from apps.crm.models import Cliente, Lead  # noqa: PLC0415
        from apps.localizacion.services import get_localizacion  # noqa: PLC0415
        from apps.ventas.models import Cotizacion  # noqa: PLC0415

        validador = get_localizacion(empresa, default_pais="VE")["ValidadorFiscal"]
        nuevos_clientes = list(
            Cliente.objects.filter(id_empresa=empresa, fecha_actualizacion__gte=desde).order_by("-fecha_creacion")[:20]
        )
        clientes_rif_ok = [c for c in nuevos_clientes if c.rif and validador.validar(c.rif)]
        if clientes_rif_ok:
            return (
                True,
                "¡Cliente comercial con identificador fiscal válido verificado!",
                {"tipo_entidad": "crm.Cliente", "registros_detectados": len(clientes_rif_ok)},
            )
        cots = Cotizacion.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        leads = Lead.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        if cots + leads > 0:
            return (
                True,
                "¡Cotización / oportunidad comercial verificada en CRM & Ventas!",
                {"tipo_entidad": "ventas.Cotizacion", "registros_detectados": cots + leads},
            )
        if nuevos_clientes:
            return (
                False,
                "Detectamos un cliente reciente, pero su RIF/ID fiscal no supera la validación oficial del país.",
                {},
            )
        return (
            False,
            "Aún no vemos un Cliente con RIF válido ni una Cotización creados desde que iniciaste la misión.",
            {},
        )

    if codigo_mision == "MISION_ALM_PRODUCTO_EMPAQUE":
        from apps.despacho.models import RutaDespacho  # noqa: PLC0415
        from apps.inventario.models import Producto  # noqa: PLC0415

        prods = Producto.objects.filter(
            id_empresa=empresa,
            fecha_actualizacion__gte=desde,
            unidades_por_caja__gte=1,
        ).count()
        if prods > 0:
            return (
                True,
                "¡Producto con configuración de empaque (unidades_por_caja) verificado en Inventario!",
                {"tipo_entidad": "inventario.Producto", "registros_detectados": prods},
            )
        rutas = RutaDespacho.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        if rutas > 0:
            return (
                True,
                "¡Ruta de Despacho TMS creada y verificada!",
                {"tipo_entidad": "despacho.RutaDespacho", "registros_detectados": rutas},
            )
        return (
            False,
            "Aún no detectamos un Producto creado/actualizado en Inventario ni una Ruta de Despacho desde el inicio de la misión.",
            {},
        )

    if codigo_mision == "MISION_CXC_GESTION":
        from apps.cxc.models.acuerdos import AcuerdoPago  # noqa: PLC0415
        from apps.cxc.models.cobranza import GestionCobranza  # noqa: PLC0415
        from apps.tesoreria.models import ConciliacionBancaria  # noqa: PLC0415

        gestiones = (
            GestionCobranza.objects.filter(empresa=empresa, created_at__gte=desde)
            .filter(Q(gestionado_por=usuario) | Q(gestionado_por__isnull=True))
            .count()
        )
        acuerdos = AcuerdoPago.objects.filter(empresa=empresa, created_at__gte=desde).count()
        conciliaciones = ConciliacionBancaria.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        total = gestiones + acuerdos + conciliaciones
        if total > 0:
            return (
                True,
                "¡Gestión de cobranza / acuerdo / conciliación verificada en servidor!",
                {"tipo_entidad": "cxc.GestionCobranza", "registros_detectados": total},
            )
        return (
            False,
            "Aún no encontramos una Gestión de Cobranza, Acuerdo de Pago ni Conciliación registrada desde que iniciaste la misión.",
            {},
        )

    if codigo_mision == "MISION_FISC_REPORTE_DINAMICO":
        from apps.contabilidad.models import AsientoContable  # noqa: PLC0415
        from apps.fiscal.models import ComprobanteRetencionIVA, ComprobanteRetencionMunicipal  # noqa: PLC0415
        from apps.personalizacion.models import ReporteDinamico  # noqa: PLC0415

        reps = ReporteDinamico.objects.filter(id_empresa=empresa, fecha_actualizacion__gte=desde).count()
        if reps > 0:
            return (
                True,
                "¡Reporte Dinámico IA verificado exitosamente en tu empresa!",
                {"tipo_entidad": "personalizacion.ReporteDinamico", "registros_detectados": reps},
            )
        asientos = AsientoContable.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        ret_iva = ComprobanteRetencionIVA.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        ret_mun = ComprobanteRetencionMunicipal.objects.filter(id_empresa=empresa, fecha_creacion__gte=desde).count()
        if asientos + ret_iva + ret_mun > 0:
            return (
                True,
                "¡Comprobante fiscal / asiento contable verificado en servidor!",
                {"tipo_entidad": "fiscal.ComprobanteFiscal", "registros_detectados": asientos + ret_iva + ret_mun},
            )
        return (
            False,
            "Aún no detectamos un Reporte Dinámico IA, comprobante de retención ni asiento registrado desde que iniciaste la misión.",
            {},
        )

    return False, "No fue posible verificar criterios para esta misión.", {}


@transaction.atomic
def verificar_mision_real(
    empresa: Empresa,
    usuario: Usuarios,
    codigo_mision: str,
) -> dict[str, Any]:
    """Verifica bajo PostgreSQL RLS si el usuario cumplió la misión real posterior a ``iniciada_en``."""
    with rls.rls_tenant_context([empresa.pk]):
        cfg = obtener_datos_configuracion_academia(empresa)
        if not cfg["habilitar_misiones_reales"]:
            raise AcademiaError(
                "Las misiones prácticas reales están deshabilitadas en la configuración de la empresa."
            )

        ruta_def, mis_def = _buscar_definicion_mision(codigo_mision)
        mision = MisionPracticaUsuario.objects.filter(
            id_empresa=empresa,
            usuario=usuario,
            codigo_mision=mis_def["codigo"],
            activo=True,
        ).first()
        if mision is None:
            raise AcademiaError("Primero debes iniciar la misión antes de verificar su cumplimiento.")

        if mision.estado == "COMPLETADA":
            progreso = _obtener_o_crear_progreso(empresa, usuario, ruta_def["codigo"])
            return {
                "cumplida": True,
                "estado": mision.estado,
                "mensaje": "¡Esta misión ya fue verificada y acreditada anteriormente!",
                "evidencia": mision.evidencia_json or {},
                "progreso": _serializar_progreso(progreso, ruta_def["codigo"]),
            }

        ok, mensaje, evidencia = _verificar_evidencia_orm_mision(
            empresa=empresa,
            usuario=usuario,
            codigo_mision=mis_def["codigo"],
            desde_dt=mision.iniciada_en,
        )
        progreso = _obtener_o_crear_progreso(empresa, usuario, ruta_def["codigo"])
        if ok:
            ahora = timezone.now()
            evidencia_segura = {
                **evidencia,
                "verificado_en": ahora.isoformat(),
            }
            mision.estado = "COMPLETADA"
            mision.completada_en = ahora
            mision.evidencia_json = evidencia_segura
            mision.save(update_fields=["estado", "completada_en", "evidencia_json", "fecha_actualizacion"])

            actuales = list(progreso.misiones_completadas or [])
            if mis_def["codigo"] not in actuales:
                actuales.append(mis_def["codigo"])
            progreso.misiones_completadas = actuales
            _recalcular_metricas_progreso(progreso, ruta_def)
            progreso.full_clean()
            progreso.save()

        return {
            "cumplida": ok,
            "estado": mision.estado,
            "mensaje": mensaje,
            "evidencia": mision.evidencia_json if ok else {},
            "progreso": _serializar_progreso(progreso, ruta_def["codigo"]),
        }


@transaction.atomic
def iniciar_examen_ruta(
    empresa: Empresa,
    usuario: Usuarios,
    codigo_ruta: str,
) -> dict[str, Any]:
    """Inicia una sesión de examen final barajando preguntas y opciones en servidor sin exponer la clave."""
    with rls.rls_tenant_context([empresa.pk]):
        ruta_def = _validar_ruta_activa_para_empresa(empresa, codigo_ruta)
        cfg = obtener_datos_configuracion_academia(empresa)
        umbral = int(cfg["umbral_aprobacion_examen"])

        ahora = timezone.now()
        # Cerrar intentos previos en curso para evitar sesiones paralelas ambiguas.
        SesionExamenAcademia.objects.filter(
            id_empresa=empresa,
            usuario=usuario,
            codigo_ruta=ruta_def["codigo"],
            estado="EN_CURSO",
        ).update(estado="EXPIRADO", finalizada_en=ahora)

        banco = list(ruta_def["preguntas_examen"])
        _SECURE_RNG.shuffle(banco)
        seleccionadas = banco[:8]

        preguntas_cliente: list[dict[str, Any]] = []
        clave_servidor: dict[str, dict[str, Any]] = {}
        for idx, item in enumerate(seleccionadas):
            opciones_orig = list(item["opciones"])
            perm = list(range(len(opciones_orig)))
            _SECURE_RNG.shuffle(perm)
            indice_correcto = perm.index(0)
            preguntas_cliente.append(
                {
                    "indice": idx,
                    "tema": item["tema"],
                    "pregunta": item["pregunta"],
                    "opciones": [opciones_orig[i] for i in perm],
                }
            )
            clave_servidor[str(idx)] = {
                "indice_correcto": indice_correcto,
                "explicacion": item["explicacion"],
            }

        expira_en = ahora + timedelta(minutes=DURACION_EXAMEN_MINUTOS)
        sesion = SesionExamenAcademia.objects.create(
            id_empresa=empresa,
            usuario=usuario,
            codigo_ruta=ruta_def["codigo"],
            preguntas_presentadas_json=preguntas_cliente,
            clave_respuestas_servidor_json=clave_servidor,
            respuestas_usuario_json={},
            indice_actual=0,
            total_preguntas=len(preguntas_cliente),
            puntaje_porcentaje=0,
            umbral_requerido=umbral,
            estado="EN_CURSO",
            iniciada_en=ahora,
            expira_en=expira_en,
        )
        return {
            "id_sesion_examen": str(sesion.id_sesion_examen),
            "codigo_ruta": sesion.codigo_ruta,
            "titulo_ruta": ruta_def["titulo"],
            "estado": sesion.estado,
            "indice_actual": sesion.indice_actual,
            "total_preguntas": sesion.total_preguntas,
            "umbral_requerido": sesion.umbral_requerido,
            "iniciada_en": sesion.iniciada_en.isoformat(),
            "expira_en": sesion.expira_en.isoformat(),
            "preguntas": preguntas_cliente,
        }


def _generar_codigo_certificado(empresa: Empresa, codigo_ruta: str, usuario: Usuarios) -> str:
    emp_tag = str(empresa.pk).replace("-", "")[:6].upper()
    ruta_tag = codigo_ruta.replace("_", "")[:6].upper()
    usr_tag = str(usuario.pk).replace("-", "")[:6].upper()
    return f"ACAD-{emp_tag}-{ruta_tag}-{usr_tag}"


def responder_examen_ruta(
    empresa: Empresa,
    usuario: Usuarios,
    id_sesion_examen: str,
    *,
    respuestas: dict[str, int] | None = None,
    indice_pregunta: int | None = None,
    opcion_elegida: int | None = None,
    finalizar: bool = False,
) -> dict[str, Any]:
    """Registra respuestas secuenciales o completas y califica 100 % en servidor cuando concluye el examen."""
    with rls.rls_tenant_context([empresa.pk]):
        expiro = False
        with transaction.atomic():
            sesion = (
                SesionExamenAcademia.objects.select_for_update()
                .filter(pk=id_sesion_examen, id_empresa=empresa, activo=True)
                .first()
            )
            if sesion is None:
                raise LookupError("Sesión de examen no encontrada en esta empresa.")
            if sesion.usuario_id != usuario.pk:
                raise PermissionError("No está permitido consultar ni responder una sesión de examen de otro usuario.")
            if sesion.estado != "EN_CURSO":
                raise AcademiaError(f"La sesión de examen ya no está en curso (estado actual: {sesion.estado}).")

            ahora = timezone.now()
            if ahora > sesion.expira_en:
                sesion.estado = "EXPIRADO"
                sesion.finalizada_en = ahora
                sesion.save(update_fields=["estado", "finalizada_en", "fecha_actualizacion"])
                expiro = True

        if expiro:
            raise AcademiaError("El tiempo límite de la sesión de examen expiró. Inicia un nuevo intento.")

        with transaction.atomic():
            sesion = SesionExamenAcademia.objects.select_for_update().get(pk=id_sesion_examen, id_empresa=empresa)
            ahora = timezone.now()
            total = int(sesion.total_preguntas)
            acumuladas: dict[str, int] = {str(k): int(v) for k, v in (sesion.respuestas_usuario_json or {}).items()}

            if respuestas is not None:
                for raw_k, raw_v in respuestas.items():
                    idx = int(raw_k)
                    opt = int(raw_v)
                    if idx < 0 or idx >= total:
                        raise AcademiaError(f"Índice de pregunta fuera de rango: {idx}.")
                    if opt < 0 or opt > 3:
                        raise AcademiaError(f"Opción fuera de rango (0..3) en la pregunta {idx}.")
                    acumuladas[str(idx)] = opt
                debe_finalizar = True
            elif indice_pregunta is not None and opcion_elegida is not None:
                if indice_pregunta < 0 or indice_pregunta >= total:
                    raise AcademiaError(f"Índice de pregunta fuera de rango: {indice_pregunta}.")
                if opcion_elegida < 0 or opcion_elegida > 3:
                    raise AcademiaError("La opción seleccionada debe estar entre 0 y 3.")
                clave_idx = str(indice_pregunta)
                if clave_idx not in acumuladas and indice_pregunta != len(acumuladas):
                    raise AcademiaError("Las preguntas en modo paso a paso deben responderse en orden secuencial.")
                acumuladas[clave_idx] = int(opcion_elegida)
                debe_finalizar = finalizar or len(acumuladas) >= total
            elif finalizar:
                debe_finalizar = True
            else:
                raise AcademiaError("Debes enviar 'respuestas' o el par ('indice_pregunta', 'opcion_elegida').")

            sesion.respuestas_usuario_json = acumuladas
            sesion.indice_actual = min(total, len(acumuladas))

            # Mientras siga EN_CURSO, JAMÁS exponemos respuestas correctas ni clave_respuestas_servidor_json.
            if not debe_finalizar:
                sesion.save(update_fields=["respuestas_usuario_json", "indice_actual", "fecha_actualizacion"])
                return {
                    "id_sesion_examen": str(sesion.id_sesion_examen),
                    "codigo_ruta": sesion.codigo_ruta,
                    "estado": "EN_CURSO",
                    "finalizado": False,
                    "indice_actual": sesion.indice_actual,
                    "respondidas": len(acumuladas),
                    "total_preguntas": total,
                    "umbral_requerido": sesion.umbral_requerido,
                }

            clave_srv = sesion.clave_respuestas_servidor_json or {}
            aciertos = 0
            retroalimentacion: list[dict[str, Any]] = []
            for i in range(total):
                info_srv = clave_srv.get(str(i), {})
                correcta = int(info_srv.get("indice_correcto", -1))
                elegida = acumuladas.get(str(i), -1)
                es_correcta = elegida == correcta
                if es_correcta:
                    aciertos += 1
                retroalimentacion.append(
                    {
                        "indice": i,
                        "opcion_elegida": elegida,
                        "es_correcta": es_correcta,
                        "explicacion": str(info_srv.get("explicacion", "")),
                    }
                )

            puntaje = _puntaje_redondeado(aciertos, total)
            aprobado = puntaje >= int(sesion.umbral_requerido)
            sesion.puntaje_porcentaje = puntaje
            sesion.estado = "APROBADO" if aprobado else "REPROBADO"
            sesion.finalizada_en = ahora
            sesion.save(
                update_fields=[
                    "respuestas_usuario_json",
                    "indice_actual",
                    "puntaje_porcentaje",
                    "estado",
                    "finalizada_en",
                    "fecha_actualizacion",
                ]
            )

            ruta_def = obtener_ruta_catalogo(sesion.codigo_ruta) or CATALOGO_RUTAS_ACADEMIA[0]
            progreso = _obtener_o_crear_progreso(empresa, usuario, sesion.codigo_ruta)
            if puntaje > int(progreso.puntaje_mejor_examen or 0):
                progreso.puntaje_mejor_examen = puntaje
            if aprobado:
                progreso.certificado_emitido = True
                if not progreso.codigo_certificado:
                    progreso.codigo_certificado = _generar_codigo_certificado(empresa, sesion.codigo_ruta, usuario)
                if not progreso.fecha_certificacion:
                    progreso.fecha_certificacion = ahora
            _recalcular_metricas_progreso(progreso, ruta_def)
            progreso.full_clean()
            progreso.save()

            return {
                "id_sesion_examen": str(sesion.id_sesion_examen),
                "codigo_ruta": sesion.codigo_ruta,
                "estado": sesion.estado,
                "finalizado": True,
                "aprobado": aprobado,
                "aciertos": aciertos,
                "total_preguntas": total,
                "puntaje_porcentaje": puntaje,
                "umbral_requerido": sesion.umbral_requerido,
                "certificado_emitido": progreso.certificado_emitido,
                "codigo_certificado": progreso.codigo_certificado,
                "retroalimentacion": retroalimentacion,
                "progreso": _serializar_progreso(progreso, sesion.codigo_ruta),
            }


def obtener_tablero_gerencial_equipo(empresa: Empresa) -> dict[str, Any]:
    """Calcula KPIs de adopción, leaderboard XP y matriz usuario × ruta de la empresa."""
    with rls.rls_tenant_context([empresa.pk]):
        cfg = obtener_datos_configuracion_academia(empresa)
        rutas_activas = [r for r in CATALOGO_RUTAS_ACADEMIA if ruta_disponible_en_empresa(empresa, r)]
        codigos_rutas_activas = [r["codigo"] for r in rutas_activas]

        usuarios_empresa = list(
            Usuarios.objects.filter(empresas=empresa, is_active=True).order_by("first_name", "last_name", "username")
        )
        progresos = list(
            ProgresoRutaAcademia.objects.filter(
                id_empresa=empresa,
                activo=True,
                codigo_ruta__in=CODIGOS_RUTAS_OFICIALES,
            ).select_related("usuario")
        )

        # Incluir también usuarios que ya tengan progreso en la empresa aunque su M2M se gestione vía rol
        usuarios_por_id: dict[str, Usuarios] = {str(u.pk): u for u in usuarios_empresa}
        for p in progresos:
            uid = str(p.usuario_id)
            if uid not in usuarios_por_id and p.usuario.is_active:
                usuarios_por_id[uid] = p.usuario

        prog_index: dict[tuple[str, str], ProgresoRutaAcademia] = {
            (str(p.usuario_id), p.codigo_ruta): p for p in progresos
        }

        leaderboard: list[dict[str, Any]] = []
        matriz_usuarios: list[dict[str, Any]] = []
        total_certificados = 0
        suma_avance_equipo = 0
        usuarios_con_actividad = 0

        for uid, usr in usuarios_por_id.items():
            nombre_completo = f"{usr.first_name or ''} {usr.last_name or ''}".strip() or usr.username
            xp_usr = 0
            certs_usr = 0
            avances_usr: list[int] = []
            celdas_rutas: dict[str, dict[str, Any]] = {}

            for cod_ruta in codigos_rutas_activas:
                pr = prog_index.get((uid, cod_ruta))
                avance_r = int(pr.porcentaje_avance) if pr else 0
                xp_r = int(pr.puntos_xp) if pr else 0
                cert_r = bool(pr.certificado_emitido) if pr else False
                xp_usr += xp_r
                avances_usr.append(avance_r)
                if cert_r:
                    certs_usr += 1
                    total_certificados += 1
                celdas_rutas[cod_ruta] = {
                    "porcentaje_avance": avance_r,
                    "puntos_xp": xp_r,
                    "certificado_emitido": cert_r,
                    "codigo_certificado": pr.codigo_certificado if pr else "",
                    "puntaje_mejor_examen": int(pr.puntaje_mejor_examen) if pr else 0,
                }

            promedio_usr = int(round(sum(avances_usr) / len(avances_usr))) if avances_usr else 0
            suma_avance_equipo += promedio_usr
            if xp_usr > 0:
                usuarios_con_actividad += 1

            fila_usr = {
                "usuario_id": uid,
                "username": usr.username,
                "nombre_completo": nombre_completo,
                "puntos_xp_totales": xp_usr,
                "certificados_emitidos": certs_usr,
                "porcentaje_avance_promedio": promedio_usr,
                "rutas": celdas_rutas,
            }
            matriz_usuarios.append(fila_usr)
            leaderboard.append(
                {
                    "usuario_id": uid,
                    "username": usr.username,
                    "nombre_completo": nombre_completo,
                    "puntos_xp_totales": xp_usr,
                    "certificados_emitidos": certs_usr,
                    "porcentaje_avance_promedio": promedio_usr,
                }
            )

        leaderboard.sort(
            key=lambda item: (-item["puntos_xp_totales"], -item["certificados_emitidos"], item["nombre_completo"])
        )
        for pos, entry in enumerate(leaderboard, start=1):
            entry["posicion"] = pos

        total_usuarios = len(usuarios_por_id)
        avance_promedio_empresa = int(round(suma_avance_equipo / total_usuarios)) if total_usuarios else 0

        return {
            "empresa_id": str(empresa.pk),
            "nombre_empresa": empresa.nombre_comercial or empresa.nombre_legal,
            "configuracion": cfg,
            "kpis": {
                "usuarios_empresa": total_usuarios,
                "usuarios_activos_academia": usuarios_con_actividad,
                "porcentaje_avance_promedio": avance_promedio_empresa,
                "total_certificados_emitidos": total_certificados,
                "rutas_habilitadas": len(rutas_activas),
            },
            "rutas_columnas": [
                {"codigo": r["codigo"], "titulo": r["titulo"], "modulo_asociado": r["modulo_asociado"]}
                for r in rutas_activas
            ],
            "leaderboard": leaderboard[:20],
            "matriz_certificacion": matriz_usuarios,
        }
