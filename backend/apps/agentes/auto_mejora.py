"""
Bucle cerrado de auto-mejora por tenant, memoria de lecciones y ejecución segura
de agentes L2 (``AgenteDefinicion``) — Plan 11 Ola 6 (ADR-010 §5 / ADR-017).
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from django.db import transaction
from django.db.models import Avg, Count, Sum
from django.utils import timezone

from apps.core import llm_gateway
from apps.core.exceptions import DomainError

from .models import (
    AGENTE_CHOICES,
    AgenteDefinicion,
    ConfigAgente,
    ConsumoLLM,
    LeccionAgenteEmpresa,
    NivelAutonomia,
    PrediccionAgente,
)

logger = logging.getLogger("omni.agentes.auto_mejora")

_PRECISION_DEGRADACION_MINIMA = 0.75
_MUESTRAS_MINIMAS_DEFAULT = 5
_STOPWORDS = frozenset({"el", "la", "los", "las", "de", "del", "en", "con", "por", "para", "un", "una", "y", "o", "a"})


class AutoMejoraError(DomainError):
    """Error controlado en diagnóstico o ejecución de agentes L2."""


def _tokens_texto(texto: str) -> set[str]:
    palabras = re.findall(r"[a-zA-Z0-9áéíóúüñÁÉÍÓÚÜÑ]{3,}", (texto or "").lower())
    return {p for p in palabras if p not in _STOPWORDS}


def registrar_leccion_desde_prediccion(
    prediccion: PrediccionAgente,
    *,
    resultado_humano: str,
    categoria_correcta: str = "",
    comentario: str = "",
) -> LeccionAgenteEmpresa | None:
    """
    Persiste o refuerza una ``LeccionAgenteEmpresa`` aislada por ``id_empresa``
    a partir del feedback humano sobre una ``PrediccionAgente``.
    """
    if prediccion is None or not getattr(prediccion, "id_empresa_id", None):
        return None

    cat_corr = (categoria_correcta or prediccion.categoria_correcta or "").strip()
    cat_pred = (prediccion.categoria_predicha or "").strip()
    contexto = (prediccion.input_texto or cat_pred or prediccion.agente).strip()[:255]

    if resultado_humano == "aceptada":
        tipo_fb = "aceptada"
        regla = f"Confirmado: para '{contexto[:120]}', la categoría '{cat_pred}' es correcta."
        if comentario:
            regla += f" Nota: {comentario[:120]}"
        es_obligatoria = False
    elif cat_corr and cat_corr != cat_pred:
        tipo_fb = "corregida"
        regla = (
            f"Corrección obligatoria: para casos similares a '{contexto[:120]}', "
            f"NO clasificar como '{cat_pred}'; usar '{cat_corr}'."
        )
        if comentario:
            regla += f" Motivo: {comentario[:120]}"
        prev_errores = LeccionAgenteEmpresa.objects.filter(
            id_empresa_id=prediccion.id_empresa_id,
            agente=prediccion.agente,
            tipo_feedback__in=("rechazada", "corregida"),
            categoria_predicha=cat_pred,
            activo=True,
        ).count()
        es_obligatoria = prev_errores >= 1
    else:
        tipo_fb = "rechazada"
        regla = f"Evitar clasificar '{contexto[:120]}' como '{cat_pred}'."
        if comentario:
            regla += f" Motivo: {comentario[:120]}"
        prev_errores = LeccionAgenteEmpresa.objects.filter(
            id_empresa_id=prediccion.id_empresa_id,
            agente=prediccion.agente,
            tipo_feedback__in=("rechazada", "corregida"),
            categoria_predicha=cat_pred,
            activo=True,
        ).count()
        es_obligatoria = prev_errores >= 1

    leccion = LeccionAgenteEmpresa.objects.create(
        id_empresa_id=prediccion.id_empresa_id,
        agente=prediccion.agente,
        prediccion=prediccion,
        contexto_clave=contexto,
        categoria_predicha=cat_pred[:100],
        categoria_correcta=cat_corr[:100],
        tipo_feedback=tipo_fb,
        regla_aprendida=regla,
        es_obligatoria=es_obligatoria,
    )
    return leccion


def recuperar_lecciones_relevantes(
    empresa: Any,
    agente: str,
    texto_consulta: str = "",
    *,
    limite: int = 5,
) -> list[LeccionAgenteEmpresa]:
    """
    Recupera las top-N lecciones relevantes del tenant para enriquecer el prompt
    sin cruzar jamás entre empresas (filtrado estricto por ``id_empresa``).
    """
    emp_pk = getattr(empresa, "pk", empresa)
    if emp_pk is None:
        return []
    try:
        candidatas = list(
            LeccionAgenteEmpresa.objects.filter(
                id_empresa_id=emp_pk,
                agente=agente,
                activo=True,
            ).order_by("-es_obligatoria", "-fecha_creacion")[:60]
        )
    except Exception:  # noqa: BLE001 — tests unitarios sin BD
        return []

    if not candidatas:
        return []

    tokens_q = _tokens_texto(texto_consulta)

    def _score(lec: LeccionAgenteEmpresa) -> tuple[int, int, int, float]:
        tokens_l = _tokens_texto(f"{lec.contexto_clave} {lec.categoria_predicha} {lec.categoria_correcta}")
        solapamiento = len(tokens_q & tokens_l) if tokens_q else 0
        oblig = 1 if lec.es_obligatoria else 0
        es_correccion = 1 if lec.tipo_feedback in ("corregida", "rechazada") else 0
        ts = lec.fecha_creacion.timestamp() if lec.fecha_creacion else 0.0
        return (oblig, solapamiento, es_correccion, ts)

    ordenadas = sorted(candidatas, key=_score, reverse=True)
    return ordenadas[: max(1, int(limite))]


def formatear_lecciones_para_prompt(lecciones: list[LeccionAgenteEmpresa]) -> str:
    """Formatea lecciones del tenant en instrucciones concretas para el prompt del agente."""
    if not lecciones:
        return ""
    lineas = ["Lecciones históricas verificadas para esta empresa (úsalas como guía estricta):"]
    for lec in lecciones:
        prefijo = "[REGLA OBLIGATORIA]" if lec.es_obligatoria else "[APRENDIZAJE]"
        lineas.append(f"- {prefijo} {lec.regla_aprendida}")
    return "\n".join(lineas)


class DiagnosticadorAutoMejora:
    """
    Analiza precisión vs costo por modelo y agente para una empresa, recomienda
    cambios de modelo y promociones de autonomía, y degrada preventivamente
    ``AUTONOMO -> SUGERENCIA`` si la precisión cae debajo del 75 %.
    """

    def __init__(self, *, precision_minima: float = _PRECISION_DEGRADACION_MINIMA):
        self.precision_minima = precision_minima

    def diagnosticar(
        self,
        empresa: Any,
        *,
        min_muestras: int = _MUESTRAS_MINIMAS_DEFAULT,
        degradar_automatico: bool = True,
    ) -> dict[str, Any]:
        emp_pk = getattr(empresa, "pk", empresa)
        if emp_pk is None:
            raise AutoMejoraError("Empresa requerida para diagnosticar auto-mejora.")

        muestras_min = max(1, int(min_muestras))
        hace_30_dias = timezone.now() - timedelta(days=30)

        agentes_base = [code for code, _ in AGENTE_CHOICES]
        agentes_l2 = list(
            AgenteDefinicion.objects.filter(id_empresa_id=emp_pk, activo=True).values_list("codigo", flat=True)
        )
        todos_agentes = list(dict.fromkeys([*agentes_base, *agentes_l2]))

        configs = {cfg.agente: cfg for cfg in ConfigAgente.objects.filter(id_empresa_id=emp_pk)}

        reporte_agentes: list[dict[str, Any]] = []
        recomendaciones: list[dict[str, Any]] = []
        acciones_automaticas: list[dict[str, Any]] = []

        for agente_id in todos_agentes:
            qs = PrediccionAgente.objects.filter(id_empresa_id=emp_pk, agente=agente_id)
            total = qs.count()
            evaluadas_qs = qs.exclude(resultado_humano="pendiente")
            evaluadas = evaluadas_qs.count()
            aceptadas = evaluadas_qs.filter(resultado_humano="aceptada").count()
            precision = round(aceptadas / evaluadas, 4) if evaluadas > 0 else None

            por_modelo_rows = list(
                evaluadas_qs.values("modelo_llm")
                .annotate(
                    total=Count("pk"),
                    conf_prom=Avg("confianza"),
                )
                .order_by("-total")
            )

            cfg = configs.get(agente_id)
            nivel_actual = cfg.nivel_autonomia if cfg is not None else NivelAutonomia.SOMBRA

            # Degradación preventiva automática: AUTONOMO -> SUGERENCIA si precisión < 75%
            if (
                nivel_actual == NivelAutonomia.AUTONOMO
                and evaluadas >= muestras_min
                and precision is not None
                and precision < self.precision_minima
            ):
                if degradar_automatico:
                    with transaction.atomic():
                        cfg_obj, _ = ConfigAgente.objects.get_or_create(
                            id_empresa_id=emp_pk,
                            agente=agente_id,
                            defaults={"nivel_autonomia": NivelAutonomia.SUGERENCIA, "activo": True},
                        )
                        if cfg_obj.nivel_autonomia == NivelAutonomia.AUTONOMO:
                            cfg_obj.nivel_autonomia = NivelAutonomia.SUGERENCIA
                            cfg_obj.save(update_fields=["nivel_autonomia", "fecha_actualizacion"])
                    nivel_actual = NivelAutonomia.SUGERENCIA
                    acciones_automaticas.append(
                        {
                            "tipo": "DEGRADACION_PREVENTIVA",
                            "agente": agente_id,
                            "nivel_anterior": NivelAutonomia.AUTONOMO,
                            "nivel_nuevo": NivelAutonomia.SUGERENCIA,
                            "precision": precision,
                            "evaluadas": evaluadas,
                            "motivo": (
                                f"Precisión ({precision:.0%}) inferior al umbral mínimo "
                                f"({self.precision_minima:.0%}) tras {evaluadas} evaluaciones."
                            ),
                        }
                    )
                    logger.warning(
                        "auto_mejora_degradacion | empresa=%s | agente=%s | precision=%.3f",
                        emp_pk,
                        agente_id,
                        precision,
                    )

            # Recomendación de promoción
            if evaluadas >= muestras_min and precision is not None:
                if nivel_actual == NivelAutonomia.SOMBRA and precision >= 0.85:
                    recomendaciones.append(
                        {
                            "tipo": "PROMOCION_AUTONOMIA",
                            "agente": agente_id,
                            "nivel_actual": nivel_actual,
                            "nivel_sugerido": NivelAutonomia.SUGERENCIA,
                            "precision": precision,
                            "evaluadas": evaluadas,
                            "motivo": f"Precisión sólida ({precision:.0%}) en {evaluadas} casos; listo para modo SUGERENCIA.",
                        }
                    )
                elif (
                    nivel_actual == NivelAutonomia.SUGERENCIA
                    and evaluadas >= max(muestras_min * 2, 10)
                    and precision >= 0.90
                ):
                    recomendaciones.append(
                        {
                            "tipo": "PROMOCION_AUTONOMIA",
                            "agente": agente_id,
                            "nivel_actual": nivel_actual,
                            "nivel_sugerido": NivelAutonomia.AUTONOMO,
                            "precision": precision,
                            "evaluadas": evaluadas,
                            "motivo": f"Precisión sobresaliente ({precision:.0%}) en {evaluadas} casos; elegible para AUTONOMO.",
                        }
                    )

            if total > 0 or cfg is not None or agente_id in agentes_l2:
                reporte_agentes.append(
                    {
                        "agente": agente_id,
                        "nivel_autonomia": nivel_actual,
                        "total_predicciones": total,
                        "evaluadas": evaluadas,
                        "aceptadas": aceptadas,
                        "precision": precision,
                        "lecciones_activas": LeccionAgenteEmpresa.objects.filter(
                            id_empresa_id=emp_pk, agente=agente_id, activo=True
                        ).count(),
                        "modelos_evaluados": [
                            {
                                "modelo": r["modelo_llm"],
                                "evaluadas": int(r["total"] or 0),
                                "confianza_promedio": round(float(r["conf_prom"] or 0.0), 3),
                            }
                            for r in por_modelo_rows
                        ],
                    }
                )

        # Análisis costo vs uso en ConsumoLLM (últimos 30 días)
        consumo_modelos = list(
            ConsumoLLM.objects.filter(id_empresa_id=emp_pk, creado_en__gte=hace_30_dias)
            .values("proveedor", "modelo", "uso")
            .annotate(
                llamadas=Count("pk"),
                costo_total_usd=Sum("costo_estimado_usd"),
                latencia_ms=Avg("latencia_ms"),
            )
            .order_by("-costo_total_usd", "-llamadas")
        )
        analisis_modelos: list[dict[str, Any]] = []
        for row in consumo_modelos:
            llamadas = int(row["llamadas"] or 0)
            costo_tot = Decimal(str(row["costo_total_usd"] or "0")).quantize(
                Decimal("0.000001"), rounding=ROUND_HALF_UP
            )
            costo_llamada = (
                (costo_tot / Decimal(llamadas)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
                if llamadas > 0
                else Decimal("0.000000")
            )
            analisis_modelos.append(
                {
                    "proveedor": row["proveedor"],
                    "modelo": row["modelo"],
                    "uso": row["uso"],
                    "llamadas": llamadas,
                    "costo_total_usd": f"{costo_tot:.6f}",
                    "costo_promedio_llamada_usd": f"{costo_llamada:.6f}",
                    "latencia_promedio_ms": int(round(float(row["latencia_ms"] or 0))),
                }
            )
            if (
                row["uso"] == llm_gateway.USO_AGENTE
                and costo_llamada > Decimal("0.005000")
                and llamadas >= muestras_min
            ):
                recomendaciones.append(
                    {
                        "tipo": "OPTIMIZACION_MODELO",
                        "agente": "general",
                        "modelo_actual": row["modelo"],
                        "proveedor": row["proveedor"],
                        "uso": row["uso"],
                        "costo_promedio_llamada_usd": f"{costo_llamada:.6f}",
                        "motivo": (
                            f"El modelo '{row['modelo']}' en uso 'agente' promedia ${costo_llamada:.6f}/llamada. "
                            "Considere configurar un modelo flash/mini en ProveedorLLMEmpresa para reducir costos."
                        ),
                    }
                )

        return {
            "empresa_id": str(emp_pk),
            "umbral_degradacion": self.precision_minima,
            "min_muestras": muestras_min,
            "agentes": reporte_agentes,
            "modelos_consumo": analisis_modelos,
            "recomendaciones": recomendaciones,
            "acciones_automaticas": acciones_automaticas,
        }

    def aplicar_cambio_autonomia(self, empresa: Any, agente: str, nuevo_nivel: str) -> ConfigAgente:
        emp_pk = getattr(empresa, "pk", empresa)
        if nuevo_nivel not in (NivelAutonomia.SOMBRA, NivelAutonomia.SUGERENCIA, NivelAutonomia.AUTONOMO):
            raise AutoMejoraError(f"Nivel de autonomía inválido: {nuevo_nivel}")
        cfg, _ = ConfigAgente.objects.update_or_create(
            id_empresa_id=emp_pk,
            agente=agente,
            defaults={"nivel_autonomia": nuevo_nivel, "activo": True},
        )
        return cfg


def ejecutar_agente_definicion(
    agente_def: AgenteDefinicion,
    *,
    empresa: Any,
    user: Any,
    prompt_entrada: str,
    gateway: llm_gateway.LLMGateway | None = None,
) -> dict[str, Any]:
    """
    Ejecuta un agente declarativo L2 (``AgenteDefinicion``) en runtime sin ``eval``/``exec``.

    Intersecta ``agente_def.tools_mcp_permitidas`` con ``empresa.modulos_activos``
    y los permisos RBAC de ``user``.
    """
    from apps.core.mcp_server import descubrir_tools_para_usuario_empresa, ejecutar_tool_mcp_interna  # noqa: PLC0415
    from apps.localizacion.services import resumen_localizacion  # noqa: PLC0415

    if not agente_def.activo:
        raise AutoMejoraError("El agente L2 está desactivado.")

    allowlist = [str(t).strip() for t in (agente_def.tools_mcp_permitidas or []) if str(t).strip()]
    tools_permitidas = descubrir_tools_para_usuario_empresa(
        empresa,
        user=user,
        allowlist=allowlist if allowlist else [],
    )

    tools_llm = [
        {
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["input_schema"],
        }
        for t in tools_permitidas
    ]

    loc = resumen_localizacion(empresa)
    moneda_obj = getattr(empresa, "id_moneda_base", None)
    moneda_iso = getattr(moneda_obj, "codigo_iso", None) or "USD"

    lecciones = recuperar_lecciones_relevantes(empresa, agente_def.codigo, prompt_entrada, limite=5)
    lecciones_txt = formatear_lecciones_para_prompt(lecciones)

    system_prompt = (
        f"Eres el agente empresarial '{agente_def.nombre}' ({agente_def.codigo}) "
        f"de la empresa {getattr(empresa, 'nombre_legal', str(empresa))}.\n"
        f"Contexto de localización: país={loc.get('pais_normalizado')}, "
        f"moneda_base={moneda_iso}, identificador_fiscal={loc.get('etiqueta_fiscal')}, "
        f"idioma={loc.get('idioma')}.\n"
        f"Nivel de autonomía configurado: {agente_def.nivel_autonomia}.\n\n"
        f"Instrucciones del agente:\n{agente_def.instrucciones}"
    )
    if lecciones_txt:
        system_prompt += f"\n\n{lecciones_txt}"

    gw = gateway if gateway is not None else llm_gateway.get_gateway(empresa=empresa)
    max_tokens = max(128, min(int(agente_def.presupuesto_tokens_max or 1024), 4096))
    modelo_pref = (agente_def.modelo_preferido or "").strip() or None

    if not gw.disponible(empresa=empresa, uso=llm_gateway.USO_AGENTE):
        return {
            "agente_codigo": agente_def.codigo,
            "modo": "DETERMINISTA",
            "respuesta": (
                f"[{agente_def.nombre}] Modo determinista activo (sin proveedor LLM disponible). "
                f"Tools habilitadas ({len(tools_permitidas)}): {[t['name'] for t in tools_permitidas]}."
            ),
            "tools_usadas": [],
            "tools_permitidas": [t["name"] for t in tools_permitidas],
            "modelo": "determinista",
            "lecciones_aplicadas": len(lecciones),
        }

    conversacion: list[dict[str, Any]] = [{"role": "user", "content": prompt_entrada}]
    tools_usadas: list[dict[str, Any]] = []
    ultimo_res: llm_gateway.LLMResult | None = None
    permitidas_set = {t["name"] for t in tools_permitidas}

    for _ in range(3):
        res = gw.generate(
            messages=conversacion,
            system=system_prompt,
            max_tokens=max_tokens,
            tools=tools_llm or None,
            model=modelo_pref,
            uso=llm_gateway.USO_AGENTE,
            empresa=empresa,
        )
        ultimo_res = res

        tool_blocks = [b for b in (res.content or []) if getattr(b, "type", None) == "tool_use"]
        if res.stop_reason != "tool_use" or not tool_blocks:
            break

        conversacion.append({"role": "assistant", "content": res.content})
        tool_results: list[dict[str, Any]] = []
        for tb in tool_blocks:
            t_name = str(getattr(tb, "name", "") or "")
            t_input = getattr(tb, "input", {}) or {}
            if t_name not in permitidas_set:
                out = {"error": f"Herramienta '{t_name}' fuera del alcance permitido del agente."}
            else:
                out = ejecutar_tool_mcp_interna(
                    t_name,
                    t_input if isinstance(t_input, dict) else {},
                    empresa=empresa,
                    user=user,
                    allowlist=list(permitidas_set),
                )
            tools_usadas.append({"name": t_name, "resultado_ok": "error" not in out})
            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": getattr(tb, "id", uuid.uuid4().hex),
                    "content": json.dumps(out, ensure_ascii=False, default=str),
                }
            )
        conversacion.append({"role": "user", "content": tool_results})

    return {
        "agente_codigo": agente_def.codigo,
        "modo": "LLM",
        "respuesta": ultimo_res.text if ultimo_res else "",
        "tools_usadas": tools_usadas,
        "tools_permitidas": sorted(permitidas_set),
        "modelo": ultimo_res.model if ultimo_res else "determinista",
        "proveedor": ultimo_res.provider if ultimo_res else "",
        "lecciones_aplicadas": len(lecciones),
    }
