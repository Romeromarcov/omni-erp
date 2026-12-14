"""
Gateway LLM agnóstico de proveedor — punto ÚNICO de entrada a modelos de
lenguaje en Omni ERP (Plan 05 · P2-1 / Plan 11 Ola 6 · ADR-017).

Ningún otro módulo debe instanciar SDKs de proveedor ni hardcodear IDs de
modelo; ``tests/unit/test_llm_gateway.py`` lo verifica con un test de
superficie (grep) sobre ``apps/``.

Soporta:
  - Anthropic (SDK oficial ``anthropic``, con prompt caching opcional)
  - Proveedores OpenAI-compatibles vía ``_OpenAICompatAdapter`` sobre ``httpx``:
    Google Gemini (``/v1beta/openai/``), OpenAI, OpenRouter, Groq, DeepSeek,
    Z.ai/GLM, Kimi/Moonshot, NVIDIA NIM, Mistral, xAI, Together, Ollama local
    (dev explícito) y endpoints ``openai_compatible`` validados contra SSRF.

Características v2 (ADR-017):
  - Preserva 100 % las firmas ``generate()`` y ``stream()``.
  - Añade ``generate_structured()`` con validación Pydantic/JSON Schema y
    reintento guiado por error de validación.
  - Normaliza ``tools`` / ``tool_calls`` y chunks SSE entre todos los proveedores.
  - Aísla el circuit breaker por ``(proveedor, empresa_id)``.
  - Resuelve dinámicamente proveedores ``ProveedorLLMEmpresa`` (BYO-Key +
    presupuesto mensual en ``Decimal`` contra ``ConsumoLLM``) con fallback al
    pool global de Omni (``OMNI_METERED``) o modo determinista.
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from types import SimpleNamespace
from typing import Any, Callable, Optional

import httpx

logger = logging.getLogger("omni.llm_gateway")

# ── Proveedores y usos ────────────────────────────────────────────────────────

PROVEEDOR_ANTHROPIC = "anthropic"
PROVEEDOR_GEMINI = "gemini"
PROVEEDOR_OPENAI = "openai"
PROVEEDOR_OPENROUTER = "openrouter"
PROVEEDOR_GROQ = "groq"
PROVEEDOR_DEEPSEEK = "deepseek"
PROVEEDOR_ZAI = "zai"
PROVEEDOR_KIMI = "kimi"
PROVEEDOR_NVIDIA = "nvidia"
PROVEEDOR_MISTRAL = "mistral"
PROVEEDOR_XAI = "xai"
PROVEEDOR_TOGETHER = "together"
PROVEEDOR_OLLAMA = "ollama"
PROVEEDOR_OPENAI_COMPATIBLE = "openai_compatible"

#: Usos conocidos: cada uno resuelve su modelo principal desde env / config.
USO_AGENTE = "agente"  # agentes operativos y shadow
USO_CHAT = "chat"  # asistente conversacional (SSE)
USO_ANALISIS = "analisis"  # análisis profundos (CFO / CxC)
USO_CONSTRUCTOR = "constructor"  # Omni Studio IA (L0–L4)

_MODELOS_DEFAULT = {
    USO_AGENTE: "claude-haiku-4-5-20251001",
    USO_CHAT: "claude-sonnet-4-6",
    USO_ANALISIS: "claude-opus-4-5",
    USO_CONSTRUCTOR: "claude-sonnet-4-6",
}
_ENV_MODELO_POR_USO = {
    USO_AGENTE: "LLM_MODEL",
    USO_CHAT: "LLM_MODEL_CHAT",
    USO_ANALISIS: "LLM_MODEL_ANALISIS",
    USO_CONSTRUCTOR: "LLM_MODEL_CONSTRUCTOR",
}
_MODELO_FALLBACK_DEFAULT = "claude-sonnet-4-6"

#: Registro declarativo de proveedores soportados.
#: Todos los IDs de modelo por defecto viven exclusivamente en este módulo.
PROVEEDORES_CONFIG: dict[str, dict[str, Any]] = {
    PROVEEDOR_ANTHROPIC: {
        "nombre": "Anthropic",
        "env_key": "ANTHROPIC_API_KEY",
        "base_url": "https://api.anthropic.com",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "claude-haiku-4-5-20251001",
            USO_CHAT: "claude-sonnet-4-6",
            USO_ANALISIS: "claude-opus-4-5",
            USO_CONSTRUCTOR: "claude-sonnet-4-6",
        },
        "fallback": "claude-sonnet-4-6",
    },
    PROVEEDOR_GEMINI: {
        "nombre": "Google Gemini",
        "env_key": "GEMINI_API_KEY",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "gemini-2.5-flash",
            USO_CHAT: "gemini-2.5-flash",
            USO_ANALISIS: "gemini-2.5-pro",
            USO_CONSTRUCTOR: "gemini-2.5-pro",
        },
        "fallback": "gemini-2.5-flash",
    },
    PROVEEDOR_OPENAI: {
        "nombre": "OpenAI",
        "env_key": "OPENAI_API_KEY",
        "base_url": "https://api.openai.com/v1",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "gpt-4o-mini",
            USO_CHAT: "gpt-4o",
            USO_ANALISIS: "gpt-4o",
            USO_CONSTRUCTOR: "gpt-4o",
        },
        "fallback": "gpt-4o-mini",
    },
    PROVEEDOR_OPENROUTER: {
        "nombre": "OpenRouter",
        "env_key": "OPENROUTER_API_KEY",
        "base_url": "https://openrouter.ai/api/v1",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "google/gemini-2.5-flash",
            USO_CHAT: "openai/gpt-4o-mini",
            USO_ANALISIS: "openai/gpt-4o",
            USO_CONSTRUCTOR: "openai/gpt-4o",
        },
        "fallback": "openai/gpt-4o-mini",
    },
    PROVEEDOR_GROQ: {
        "nombre": "Groq",
        "env_key": "GROQ_API_KEY",
        "base_url": "https://api.groq.com/openai/v1",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "llama-3.1-8b-instant",
            USO_CHAT: "llama-3.3-70b-versatile",
            USO_ANALISIS: "llama-3.3-70b-versatile",
            USO_CONSTRUCTOR: "llama-3.3-70b-versatile",
        },
        "fallback": "llama-3.1-8b-instant",
    },
    PROVEEDOR_DEEPSEEK: {
        "nombre": "DeepSeek",
        "env_key": "DEEPSEEK_API_KEY",
        "base_url": "https://api.deepseek.com/v1",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "deepseek-chat",
            USO_CHAT: "deepseek-chat",
            USO_ANALISIS: "deepseek-reasoner",
            USO_CONSTRUCTOR: "deepseek-chat",
        },
        "fallback": "deepseek-chat",
    },
    PROVEEDOR_ZAI: {
        "nombre": "Z.ai / GLM",
        "env_key": "ZAI_API_KEY",
        "base_url": "https://api.z.ai/api/paas/v4",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "glm-4.5-flash",
            USO_CHAT: "glm-4.5",
            USO_ANALISIS: "glm-4.5",
            USO_CONSTRUCTOR: "glm-4.5",
        },
        "fallback": "glm-4.5-flash",
    },
    PROVEEDOR_KIMI: {
        "nombre": "Kimi / Moonshot",
        "env_key": "KIMI_API_KEY",
        "base_url": "https://api.moonshot.ai/v1",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "moonshot-v1-8k",
            USO_CHAT: "moonshot-v1-32k",
            USO_ANALISIS: "moonshot-v1-128k",
            USO_CONSTRUCTOR: "moonshot-v1-32k",
        },
        "fallback": "moonshot-v1-8k",
    },
    PROVEEDOR_NVIDIA: {
        "nombre": "NVIDIA NIM",
        "env_key": "NVIDIA_API_KEY",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "meta/llama-3.1-8b-instruct",
            USO_CHAT: "meta/llama-3.3-70b-instruct",
            USO_ANALISIS: "meta/llama-3.3-70b-instruct",
            USO_CONSTRUCTOR: "meta/llama-3.3-70b-instruct",
        },
        "fallback": "meta/llama-3.1-8b-instruct",
    },
    PROVEEDOR_MISTRAL: {
        "nombre": "Mistral AI",
        "env_key": "MISTRAL_API_KEY",
        "base_url": "https://api.mistral.ai/v1",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "mistral-small-latest",
            USO_CHAT: "mistral-medium-latest",
            USO_ANALISIS: "mistral-large-latest",
            USO_CONSTRUCTOR: "mistral-large-latest",
        },
        "fallback": "mistral-small-latest",
    },
    PROVEEDOR_XAI: {
        "nombre": "xAI (Grok)",
        "env_key": "XAI_API_KEY",
        "base_url": "https://api.x.ai/v1",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "grok-3-mini",
            USO_CHAT: "grok-3",
            USO_ANALISIS: "grok-3",
            USO_CONSTRUCTOR: "grok-3",
        },
        "fallback": "grok-3-mini",
    },
    PROVEEDOR_TOGETHER: {
        "nombre": "Together AI",
        "env_key": "TOGETHER_API_KEY",
        "base_url": "https://api.together.xyz/v1",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "meta-llama/Llama-3.3-70B-Instruct-Turbo",
            USO_CHAT: "meta-llama/Llama-3.3-70B-Instruct-Turbo",
            USO_ANALISIS: "meta-llama/Llama-3.3-70B-Instruct-Turbo",
            USO_CONSTRUCTOR: "meta-llama/Llama-3.3-70B-Instruct-Turbo",
        },
        "fallback": "meta-llama/Llama-3.3-70B-Instruct-Turbo",
    },
    PROVEEDOR_OLLAMA: {
        "nombre": "Ollama (Local)",
        "env_key": "OLLAMA_API_KEY",
        "base_url": "http://localhost:11434/v1",
        "requiere_api_key": False,
        "pago": False,
        "modelos": {
            USO_AGENTE: "llama3.2",
            USO_CHAT: "qwen2.5:14b",
            USO_ANALISIS: "qwen2.5:14b",
            USO_CONSTRUCTOR: "qwen2.5-coder:14b",
        },
        "fallback": "llama3.2",
    },
    PROVEEDOR_OPENAI_COMPATIBLE: {
        "nombre": "OpenAI-Compatible",
        "env_key": "OPENAI_COMPATIBLE_API_KEY",
        "base_url": "",
        "requiere_api_key": True,
        "pago": True,
        "modelos": {
            USO_AGENTE: "gpt-4o-mini",
            USO_CHAT: "gpt-4o-mini",
            USO_ANALISIS: "gpt-4o",
            USO_CONSTRUCTOR: "gpt-4o",
        },
        "fallback": "gpt-4o-mini",
    },
}

PROVEEDORES_SOPORTADOS: tuple[str, ...] = tuple(PROVEEDORES_CONFIG.keys())

_ORDEN_POOL_GLOBAL: tuple[str, ...] = (
    PROVEEDOR_ANTHROPIC,
    PROVEEDOR_GEMINI,
    PROVEEDOR_OPENAI,
    PROVEEDOR_OPENROUTER,
    PROVEEDOR_GROQ,
    PROVEEDOR_DEEPSEEK,
    PROVEEDOR_ZAI,
    PROVEEDOR_KIMI,
    PROVEEDOR_NVIDIA,
    PROVEEDOR_MISTRAL,
    PROVEEDOR_XAI,
    PROVEEDOR_TOGETHER,
)

#: Punto de inyección para tests: si se asigna un módulo aquí, ``_sdk()`` lo
#: devuelve en lugar de importar el SDK real.
anthropic = None


def _sdk():
    """Devuelve el módulo ``anthropic`` o ``None`` si no está instalado.

    El import es perezoso y por llamada para respetar ``sys.modules``
    parcheado en tests (p. ej. simular "SDK no instalado").
    """
    if anthropic is not None:
        return anthropic
    try:
        import anthropic as sdk_real  # noqa: PLC0415 — perezoso a propósito
    except ImportError:
        return None
    return sdk_real


# ── Configuración por env ─────────────────────────────────────────────────────


def _int_env(nombre: str, default: int) -> int:
    try:
        return int(os.environ.get(nombre, "") or default)
    except (TypeError, ValueError):
        logger.warning("Valor inválido en %s; usando default %s", nombre, default)
        return default


def _float_env(nombre: str, default: float) -> float:
    try:
        return float(os.environ.get(nombre, "") or default)
    except (TypeError, ValueError):
        logger.warning("Valor inválido en %s; usando default %s", nombre, default)
        return default


def modelo_configurado(uso: str = USO_AGENTE, *, proveedor: str | None = None) -> str:
    """Modelo principal para un uso y proveedor, resuelto por env con default sensato."""
    prov = (proveedor or os.environ.get("LLM_PROVIDER") or PROVEEDOR_ANTHROPIC).strip().lower()
    env_var = _ENV_MODELO_POR_USO.get(uso, "LLM_MODEL")
    env_val = os.environ.get(env_var)
    if env_val and (not proveedor or prov == PROVEEDOR_ANTHROPIC):
        return env_val
    cfg = PROVEEDORES_CONFIG.get(prov)
    if cfg is not None:
        modelos = cfg.get("modelos") or {}
        if uso in modelos:
            return str(modelos[uso])
        return str(modelos.get(USO_AGENTE, _MODELOS_DEFAULT[USO_AGENTE]))
    return env_val or _MODELOS_DEFAULT.get(uso, _MODELOS_DEFAULT[USO_AGENTE])


def modelo_fallback(*, proveedor: str | None = None) -> str:
    """Modelo alterno de la cascada, resuelto por env o por proveedor."""
    prov = (proveedor or os.environ.get("LLM_PROVIDER") or PROVEEDOR_ANTHROPIC).strip().lower()
    env_val = os.environ.get("LLM_MODEL_FALLBACK")
    if env_val and (not proveedor or prov == PROVEEDOR_ANTHROPIC):
        return env_val
    cfg = PROVEEDORES_CONFIG.get(prov)
    if cfg is not None:
        return str(cfg.get("fallback") or _MODELO_FALLBACK_DEFAULT)
    return env_val or _MODELO_FALLBACK_DEFAULT


# ── Tarifas y cálculo de costo USD (P2-3) ─────────────────────────────────────

_MILLON = Decimal("1000000")
_COSTO_QUANT = Decimal("0.000001")

#: Tarifas por defecto en USD por cada 1,000,000 de tokens (entrada / salida).
#: Todo ID de modelo vive exclusivamente en este módulo (guardia de superficie).
DEFAULT_PRICING_PER_MILLION_USD: dict[str, dict[str, Decimal]] = {
    "claude-haiku-4-5-20251001": {"input": Decimal("1.00"), "output": Decimal("5.00")},
    "claude-sonnet-4-6": {"input": Decimal("3.00"), "output": Decimal("15.00")},
    "claude-opus-4-5": {"input": Decimal("5.00"), "output": Decimal("25.00")},
    # Familias Anthropic (match por prefijo)
    "claude-haiku": {"input": Decimal("1.00"), "output": Decimal("5.00")},
    "claude-sonnet": {"input": Decimal("3.00"), "output": Decimal("15.00")},
    "claude-opus": {"input": Decimal("5.00"), "output": Decimal("25.00")},
    # Gemini
    "gemini-2.5-flash": {"input": Decimal("0.15"), "output": Decimal("0.60")},
    "gemini-2.5-pro": {"input": Decimal("1.25"), "output": Decimal("10.00")},
    "gemini-2.0-flash": {"input": Decimal("0.10"), "output": Decimal("0.40")},
    # OpenAI
    "gpt-4o-mini": {"input": Decimal("0.15"), "output": Decimal("0.60")},
    "gpt-4o": {"input": Decimal("2.50"), "output": Decimal("10.00")},
    "gpt-4.1-mini": {"input": Decimal("0.40"), "output": Decimal("1.60")},
    # Groq / DeepSeek / Z.ai / Kimi / Mistral / xAI
    "llama-3.1-8b-instant": {"input": Decimal("0.05"), "output": Decimal("0.08")},
    "llama-3.3-70b-versatile": {"input": Decimal("0.59"), "output": Decimal("0.79")},
    "deepseek-chat": {"input": Decimal("0.27"), "output": Decimal("1.10")},
    "deepseek-reasoner": {"input": Decimal("0.55"), "output": Decimal("2.19")},
    "glm-4.5": {"input": Decimal("0.60"), "output": Decimal("2.20")},
    "glm-4.5-flash": {"input": Decimal("0.10"), "output": Decimal("0.30")},
    "moonshot-v1": {"input": Decimal("0.50"), "output": Decimal("2.00")},
    "mistral-small": {"input": Decimal("0.10"), "output": Decimal("0.30")},
    "mistral-large": {"input": Decimal("2.00"), "output": Decimal("6.00")},
    "grok-3-mini": {"input": Decimal("0.30"), "output": Decimal("0.50")},
    "grok-3": {"input": Decimal("3.00"), "output": Decimal("15.00")},
    # Local / Ollama
    "llama3.2": {"input": Decimal("0.00"), "output": Decimal("0.00")},
    "qwen2.5": {"input": Decimal("0.00"), "output": Decimal("0.00")},
    "default": {"input": Decimal("3.00"), "output": Decimal("15.00")},
}


def _parse_decimal_tarifa(valor: Any) -> Decimal | None:
    if isinstance(valor, bool):
        return None
    try:
        d = Decimal(str(valor))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not d.is_finite() or d < 0:
        return None
    return d


def _cargar_tarifas_pricing() -> dict[str, dict[str, Decimal]]:
    """Combina ``DEFAULT_PRICING_PER_MILLION_USD`` con overrides de ``LLM_PRICING_JSON``."""
    tabla = {k.strip().lower(): dict(v) for k, v in DEFAULT_PRICING_PER_MILLION_USD.items()}
    raw = (os.environ.get("LLM_PRICING_JSON") or "").strip()
    if not raw:
        return tabla
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        logger.warning("LLM_PRICING_JSON inválido; usando tarifas por defecto")
        return tabla
    if not isinstance(data, dict):
        logger.warning("LLM_PRICING_JSON debe ser un objeto JSON; usando tarifas por defecto")
        return tabla

    for modelo_key, entrada in data.items():
        if not isinstance(modelo_key, str) or not modelo_key.strip() or not isinstance(entrada, dict):
            continue
        t_in = _parse_decimal_tarifa(entrada.get("input"))
        t_out = _parse_decimal_tarifa(entrada.get("output"))
        if t_in is None or t_out is None:
            logger.warning("Tarifa inválida en LLM_PRICING_JSON para '%s'; ignorada", modelo_key)
            continue
        tabla[modelo_key.strip().lower()] = {"input": t_in, "output": t_out}
    return tabla


def _tarifa_para_modelo(modelo: str) -> dict[str, Decimal]:
    tabla = _cargar_tarifas_pricing()
    clave = (modelo or "").strip().lower()
    if clave and clave != "default" and clave in tabla:
        return tabla[clave]

    prefijos = [k for k in tabla if k != "default" and clave.startswith(k)]
    if prefijos:
        mejor = max(prefijos, key=len)
        return tabla[mejor]

    return tabla.get("default", DEFAULT_PRICING_PER_MILLION_USD["default"])


def _tokens_no_negativos(valor: Any) -> int:
    if isinstance(valor, bool):
        return 0
    return max(0, _entero(valor))


def calcular_costo_estimado_usd(modelo: str, tokens_entrada: int, tokens_salida: int) -> Decimal:
    """Calcula el costo estimado en USD con aritmética exacta ``Decimal`` (R-CODE-4).

    Redondea a 6 decimales (``0.000001`` USD, ``ROUND_HALF_UP``).
    """
    t_in = _tokens_no_negativos(tokens_entrada)
    t_out = _tokens_no_negativos(tokens_salida)
    tarifa = _tarifa_para_modelo(modelo)
    costo_in = (Decimal(t_in) * tarifa["input"]) / _MILLON
    costo_out = (Decimal(t_out) * tarifa["output"]) / _MILLON
    return (costo_in + costo_out).quantize(_COSTO_QUANT, rounding=ROUND_HALF_UP)


# ── Seguridad anti-SSRF de base_url ───────────────────────────────────────────


def validar_base_url_proveedor(base_url: str, *, proveedor: str = PROVEEDOR_OPENAI_COMPATIBLE) -> str:
    """Valida ``base_url`` de proveedor LLM contra SSRF (fail-closed).

    Loopback (``localhost`` / ``127.0.0.1``) para ``ollama`` solo se permite en
    entorno de desarrollo local cuando ``settings.DEBUG=True`` y el flag
    explícito ``settings.ALLOW_LOCAL_OLLAMA_IN_DEV=True`` (y nunca en
    staging/prod).
    """
    from urllib.parse import urlparse  # noqa: PLC0415

    from django.conf import settings  # noqa: PLC0415

    from apps.core.net_security import SSRFValidationError, validar_url_externa_segura  # noqa: PLC0415

    limpia = (base_url or "").strip().rstrip("/")
    if not limpia:
        raise SSRFValidationError("La URL base del proveedor LLM está vacía.")

    env_actual = (os.environ.get("DJANGO_ENV") or "dev").strip().lower()
    es_entorno_desarrollo = bool(getattr(settings, "DEBUG", False)) and env_actual not in (
        "prod",
        "production",
        "staging",
    )
    allow_ollama_dev = (
        proveedor == PROVEEDOR_OLLAMA
        and es_entorno_desarrollo
        and bool(getattr(settings, "ALLOW_LOCAL_OLLAMA_IN_DEV", False))
    )

    if allow_ollama_dev:
        parsed = urlparse(limpia)
        host = (parsed.hostname or "").lower()
        if parsed.scheme.lower() in ("http", "https") and host in ("localhost", "127.0.0.1", "::1"):
            return limpia

    return validar_url_externa_segura(limpia, allow_private_in_dev=False)


# ── Excepciones y resultado tipados ───────────────────────────────────────────


class LLMUnavailable(Exception):
    """El proveedor LLM no está disponible (cascada agotada, circuito abierto o presupuesto)."""

    def __init__(
        self, mensaje: str, *, proveedor: str = "", modelos: tuple | list = (), causa: Exception | None = None
    ):
        super().__init__(mensaje)
        self.proveedor = proveedor
        self.modelos = list(modelos)
        self.causa = causa


class LLMBudgetExceeded(LLMUnavailable):
    """El presupuesto mensual USD de la empresa para LLM fue alcanzado."""


class LLMStructuredValidationError(LLMUnavailable, ValueError):
    """La respuesta del LLM no cumplió el esquema estructurado tras los reintentos."""


def nombre_error(exc: Exception) -> str:
    """Nombre del tipo de error original (desempaqueta ``LLMUnavailable.causa``)."""
    if isinstance(exc, LLMUnavailable) and exc.causa is not None:
        return type(exc.causa).__name__
    return type(exc).__name__


@dataclass
class LLMResult:
    """Resultado unificado de una llamada al gateway."""

    text: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    stop_reason: Optional[str] = None
    latencia_ms: int = 0
    content: list = field(default_factory=list)  # bloques normalizados (text, tool_use, etc.)
    parsed: Any = None


# ── Helpers defensivos ────────────────────────────────────────────────────────


def _entero(valor: Any) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError):
        return 0


def _texto_de(content: Any) -> str:
    """Concatena los bloques de texto de un ``response.content``."""
    partes = []
    for bloque in content or []:
        texto = getattr(bloque, "text", None)
        if isinstance(texto, str):
            partes.append(texto)
    return "".join(partes)


def _stop_reason_de(respuesta: Any) -> Optional[str]:
    valor = getattr(respuesta, "stop_reason", None)
    return valor if isinstance(valor, str) else None


def _contenido_de(respuesta: Any) -> list:
    contenido = getattr(respuesta, "content", None)
    if contenido is None:
        return []
    try:
        return list(contenido)
    except TypeError:
        return []


def _empresa_pk(empresa: Any):
    """Acepta instancia de Empresa, pk (uuid/str) o ``None``."""
    if empresa is None:
        return None
    return getattr(empresa, "pk", empresa)


def _clave_circuito(proveedor: str, empresa: Any = None) -> str:
    emp_pk = _empresa_pk(empresa)
    if emp_pk is None:
        return proveedor
    return f"{proveedor}:{emp_pk}"


# ── Circuit breaker ───────────────────────────────────────────────────────────


class _CircuitBreaker:
    """Contador de fallos consecutivos con ventana, por clave ``(proveedor, empresa)``."""

    _ESTADO_CERO = {"fallos": 0, "abierto_hasta": 0.0}

    def __init__(self, compartido: bool = False, reloj: Callable[[], float] = time.time):
        self._compartido = compartido
        self._reloj = reloj
        self._local: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._claves: set[str] = set()

    @staticmethod
    def _umbral() -> int:
        return max(1, _int_env("LLM_CB_UMBRAL", 5))

    @staticmethod
    def _ventana() -> float:
        return _float_env("LLM_CB_VENTANA", 60.0)

    @staticmethod
    def _clave_cache(clave: str) -> str:
        return f"llm_gw:cb:{clave}"

    def _cache(self):
        if not self._compartido:
            return None
        try:
            from django.core.cache import cache  # noqa: PLC0415

            return cache
        except Exception:  # noqa: BLE001
            return None

    def _leer(self, clave: str) -> dict:
        cache = self._cache()
        if cache is not None:
            try:
                estado = cache.get(self._clave_cache(clave))
                if isinstance(estado, dict):
                    return dict(estado)
            except Exception:  # noqa: BLE001
                logger.debug("Cache no disponible para el circuito LLM; usando memoria local")
        with self._lock:
            return dict(self._local.get(clave, self._ESTADO_CERO))

    def _guardar(self, clave: str, estado: dict) -> None:
        self._claves.add(clave)
        with self._lock:
            self._local[clave] = dict(estado)
        cache = self._cache()
        if cache is not None:
            try:
                cache.set(self._clave_cache(clave), dict(estado), timeout=max(int(self._ventana()) * 4, 300))
            except Exception:  # noqa: BLE001
                logger.debug("No se pudo guardar el circuito LLM en cache; queda en memoria local")

    def permite(self, clave: str) -> bool:
        estado = self._leer(clave)
        return self._reloj() >= float(estado.get("abierto_hasta") or 0.0)

    def _incrementar_fallos(self, clave: str) -> int:
        cache = self._cache()
        if cache is not None:
            clave_n = self._clave_cache(clave) + ":n"
            ttl = max(int(self._ventana()) * 4, 300)
            try:
                try:
                    return int(cache.incr(clave_n))
                except ValueError:
                    cache.add(clave_n, 0, timeout=ttl)
                    return int(cache.incr(clave_n))
            except Exception:  # noqa: BLE001
                logger.debug("Cache no disponible para el contador del circuito LLM")
        with self._lock:
            estado = dict(self._local.get(clave, self._ESTADO_CERO))
            estado["fallos"] = _entero(estado.get("fallos")) + 1
            self._local[clave] = estado
            self._claves.add(clave)
            return int(estado["fallos"])

    def registrar_fallo(self, clave: str) -> None:
        fallos = self._incrementar_fallos(clave)
        if fallos >= self._umbral():
            estado = self._leer(clave)
            estado["fallos"] = fallos
            estado["abierto_hasta"] = self._reloj() + self._ventana()
            logger.warning(
                "Circuito LLM ABIERTO | clave=%s | fallos_consecutivos=%d | reintento_en=%.0fs",
                clave,
                fallos,
                self._ventana(),
            )
            self._guardar(clave, estado)

    def registrar_exito(self, clave: str) -> None:
        cache = self._cache()
        if cache is not None:
            try:
                cache.delete(self._clave_cache(clave) + ":n")
            except Exception:  # noqa: BLE001
                pass
        estado = self._leer(clave)
        if estado.get("fallos") or estado.get("abierto_hasta"):
            self._guardar(clave, dict(self._ESTADO_CERO))

    def reset(self) -> None:
        cache = self._cache()
        if cache is not None:
            for clave in list(self._claves):
                try:
                    cache.delete(self._clave_cache(clave))
                    cache.delete(self._clave_cache(clave) + ":n")
                except Exception:  # noqa: BLE001
                    pass
        with self._lock:
            self._local.clear()
        self._claves.clear()


_breaker_compartido = _CircuitBreaker(compartido=True)


def resetear_circuito() -> None:
    """Limpia el estado del circuit breaker compartido (uso en tests)."""
    _breaker_compartido.reset()


# ── Hook de consumo (punto de extensión P2-3) ────────────────────────────────

registrar_consumo_hook: Optional[Callable[[dict[str, Any]], Any]] = None


# ── Normalización OpenAI-compatible sobre httpx ───────────────────────────────


def _extraer_texto_bloque(bloque: Any) -> str:
    if isinstance(bloque, dict):
        return str(bloque.get("text") or bloque.get("content") or "")
    return str(getattr(bloque, "text", None) or getattr(bloque, "content", None) or "")


def _normalizar_mensajes_openai(messages: list[dict[str, Any]], system: str | list | None) -> list[dict[str, Any]]:
    """Convierte mensajes estilo Anthropic (incl. tool_use/tool_result) a Chat Completions."""
    salida: list[dict[str, Any]] = []
    if system:
        if isinstance(system, list):
            sys_txt = "\n".join(_extraer_texto_bloque(b) for b in system).strip()
        else:
            sys_txt = str(system)
        if sys_txt:
            salida.append({"role": "system", "content": sys_txt})

    for msg in messages or []:
        role = msg.get("role", "user")
        content = msg.get("content")
        if isinstance(content, str):
            salida.append({"role": role, "content": content})
            continue
        if not isinstance(content, list):
            salida.append({"role": role, "content": str(content or "")})
            continue

        if role == "assistant":
            textos: list[str] = []
            tool_calls: list[dict[str, Any]] = []
            for bloque in content:
                btype = bloque.get("type") if isinstance(bloque, dict) else getattr(bloque, "type", None)
                if btype == "tool_use":
                    tid = (bloque.get("id") if isinstance(bloque, dict) else getattr(bloque, "id", "")) or ""
                    tname = (bloque.get("name") if isinstance(bloque, dict) else getattr(bloque, "name", "")) or ""
                    tinput = (bloque.get("input") if isinstance(bloque, dict) else getattr(bloque, "input", {})) or {}
                    tool_calls.append(
                        {
                            "id": str(tid),
                            "type": "function",
                            "function": {
                                "name": str(tname),
                                "arguments": json.dumps(tinput, ensure_ascii=False),
                            },
                        }
                    )
                else:
                    txt = _extraer_texto_bloque(bloque)
                    if txt:
                        textos.append(txt)
            entry: dict[str, Any] = {"role": "assistant", "content": "".join(textos) or None}
            if tool_calls:
                entry["tool_calls"] = tool_calls
            salida.append(entry)
        else:
            textos_user: list[str] = []
            for bloque in content:
                btype = bloque.get("type") if isinstance(bloque, dict) else getattr(bloque, "type", None)
                if btype == "tool_result":
                    tuid = (
                        bloque.get("tool_use_id") if isinstance(bloque, dict) else getattr(bloque, "tool_use_id", "")
                    ) or ""
                    tcontent = bloque.get("content") if isinstance(bloque, dict) else getattr(bloque, "content", "")
                    if not isinstance(tcontent, str):
                        tcontent = json.dumps(tcontent, ensure_ascii=False)
                    salida.append({"role": "tool", "tool_call_id": str(tuid), "content": tcontent})
                else:
                    txt = _extraer_texto_bloque(bloque)
                    if txt:
                        textos_user.append(txt)
            if textos_user:
                salida.append({"role": role, "content": "\n".join(textos_user)})

    return salida


def _normalizar_tools_openai(tools: list[dict[str, Any]] | None) -> list[dict[str, Any]] | None:
    if not tools:
        return None
    out: list[dict[str, Any]] = []
    for t in tools:
        if not isinstance(t, dict):
            continue
        if t.get("type") == "function" and isinstance(t.get("function"), dict):
            out.append(t)
        else:
            out.append(
                {
                    "type": "function",
                    "function": {
                        "name": str(t.get("name") or ""),
                        "description": str(t.get("description") or ""),
                        "parameters": t.get("input_schema") or {"type": "object", "properties": {}},
                    },
                }
            )
    return out or None


def _mapear_stop_reason_openai(finish_reason: str | None, tiene_tool_calls: bool) -> str:
    if tiene_tool_calls or finish_reason == "tool_calls":
        return "tool_use"
    if finish_reason == "length":
        return "max_tokens"
    return "end_turn"


def _parsear_json_args_seguro(raw_args: str) -> dict[str, Any]:
    if not raw_args or not isinstance(raw_args, str):
        return {}
    try:
        parsed = json.loads(raw_args)
        return parsed if isinstance(parsed, dict) else {"value": parsed}
    except (ValueError, TypeError):
        return {}


class _OpenAICompatStream:
    """Wrapper SSE para respuestas streaming Chat Completions (OpenAI/Gemini/Groq/etc.)."""

    def __init__(self, response: httpx.Response):
        self._response = response
        self._text_parts: list[str] = []
        self._tool_calls_acc: dict[int, dict[str, str]] = {}
        self._finish_reason: str | None = None
        self._input_tokens: int = 0
        self._output_tokens: int = 0
        self._consumido = False

    @property
    def text_stream(self):
        if self._consumido:
            return
        self._consumido = True
        for line in self._response.iter_lines():
            if not line:
                continue
            raw = line.decode("utf-8", errors="replace") if isinstance(line, bytes) else line
            raw = raw.strip()
            if not raw.startswith("data:"):
                continue
            payload_str = raw[5:].strip()
            if payload_str == "[DONE]":
                break
            try:
                chunk = json.loads(payload_str)
            except (ValueError, TypeError):
                continue

            usage = chunk.get("usage")
            if isinstance(usage, dict):
                self._input_tokens = _entero(usage.get("prompt_tokens", self._input_tokens))
                self._output_tokens = _entero(usage.get("completion_tokens", self._output_tokens))

            choices = chunk.get("choices") or []
            if not choices:
                continue
            c0 = choices[0]
            if c0.get("finish_reason"):
                self._finish_reason = str(c0["finish_reason"])
            delta = c0.get("delta") or {}
            txt = delta.get("content")
            if isinstance(txt, str) and txt:
                self._text_parts.append(txt)
                yield txt

            for tc in delta.get("tool_calls") or []:
                idx = _entero(tc.get("index", 0))
                slot = self._tool_calls_acc.setdefault(idx, {"id": "", "name": "", "arguments": ""})
                if tc.get("id"):
                    slot["id"] = str(tc["id"])
                fn = tc.get("function") or {}
                if fn.get("name"):
                    slot["name"] += str(fn["name"])
                if fn.get("arguments"):
                    slot["arguments"] += str(fn["arguments"])

    def get_final_message(self):
        # Si el caller no iteró text_stream completo, consumirlo ahora.
        if not self._consumido:
            for _ in self.text_stream:
                pass
        blocks: list[Any] = []
        full_text = "".join(self._text_parts)
        if full_text:
            blocks.append(SimpleNamespace(type="text", text=full_text))
        for idx in sorted(self._tool_calls_acc):
            tc = self._tool_calls_acc[idx]
            blocks.append(
                SimpleNamespace(
                    type="tool_use",
                    id=tc["id"] or f"call_{idx}",
                    name=tc["name"],
                    input=_parsear_json_args_seguro(tc["arguments"]),
                )
            )
        has_tools = bool(self._tool_calls_acc)
        return SimpleNamespace(
            content=blocks,
            usage=SimpleNamespace(input_tokens=self._input_tokens, output_tokens=self._output_tokens),
            stop_reason=_mapear_stop_reason_openai(self._finish_reason, has_tools),
        )


class _OpenAICompatStreamManager:
    def __init__(self, adapter: _OpenAICompatAdapter, payload: dict[str, Any]):
        self._adapter = adapter
        self._payload = payload
        self._client_cm: Any = None
        self._client: httpx.Client | None = None
        self._stream_cm: Any = None
        self._stream_obj: _OpenAICompatStream | None = None

    def __enter__(self) -> _OpenAICompatStream:
        url = f"{self._adapter.base_url}/chat/completions"
        validar_base_url_proveedor(self._adapter.base_url, proveedor=self._adapter.proveedor)
        headers = self._adapter._headers()
        self._client_cm = httpx.Client(timeout=self._adapter.timeout, follow_redirects=False)
        try:
            self._client = self._client_cm.__enter__()
            self._stream_cm = self._client.stream("POST", url, headers=headers, json=self._payload)
            resp = self._stream_cm.__enter__()
            resp.raise_for_status()
            self._stream_obj = _OpenAICompatStream(resp)
            return self._stream_obj
        except Exception:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if self._stream_cm is not None:
                self._stream_cm.__exit__(exc_type, exc_val, exc_tb)
        finally:
            if self._client_cm is not None:
                self._client_cm.__exit__(exc_type, exc_val, exc_tb)
            elif self._client is not None:
                self._client.close()
        return False


class _OpenAICompatMessagesProxy:
    def __init__(self, adapter: _OpenAICompatAdapter):
        self._adapter = adapter

    def create(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        max_tokens: int = 1024,
        system: str | list | None = None,
        tools: list[dict[str, Any]] | None = None,
        **_extra: Any,
    ):
        payload: dict[str, Any] = {
            "model": model,
            "messages": _normalizar_mensajes_openai(messages, system),
            "max_tokens": max_tokens,
        }
        norm_tools = _normalizar_tools_openai(tools)
        if norm_tools:
            payload["tools"] = norm_tools

        data = self._adapter._post_json("/chat/completions", payload)
        choices = data.get("choices") or []
        c0 = choices[0] if choices else {}
        msg = c0.get("message") or {}
        blocks: list[Any] = []
        txt = msg.get("content")
        if isinstance(txt, str) and txt:
            blocks.append(SimpleNamespace(type="text", text=txt))
        tcalls = msg.get("tool_calls") or []
        for idx, tc in enumerate(tcalls):
            fn = tc.get("function") or {}
            blocks.append(
                SimpleNamespace(
                    type="tool_use",
                    id=str(tc.get("id") or f"call_{idx}"),
                    name=str(fn.get("name") or ""),
                    input=_parsear_json_args_seguro(fn.get("arguments") or "{}"),
                )
            )
        usage = data.get("usage") or {}
        return SimpleNamespace(
            content=blocks,
            usage=SimpleNamespace(
                input_tokens=_entero(usage.get("prompt_tokens", 0)),
                output_tokens=_entero(usage.get("completion_tokens", 0)),
            ),
            stop_reason=_mapear_stop_reason_openai(c0.get("finish_reason"), bool(tcalls)),
        )

    def stream(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        max_tokens: int = 1024,
        system: str | list | None = None,
        tools: list[dict[str, Any]] | None = None,
        **_extra: Any,
    ) -> _OpenAICompatStreamManager:
        payload: dict[str, Any] = {
            "model": model,
            "messages": _normalizar_mensajes_openai(messages, system),
            "max_tokens": max_tokens,
            "stream": True,
        }
        norm_tools = _normalizar_tools_openai(tools)
        if norm_tools:
            payload["tools"] = norm_tools
        return _OpenAICompatStreamManager(self._adapter, payload)


class _OpenAICompatAdapter:
    """Adaptador unificado OpenAI Chat Completions sobre ``httpx`` (sin redirecciones)."""

    def __init__(
        self,
        *,
        proveedor: str,
        api_key: str,
        base_url: str,
        timeout: float = 60.0,
        max_retries: int = 2,
        extra_headers: dict[str, str] | None = None,
    ):
        self.proveedor = proveedor
        self.api_key = api_key
        self.base_url = validar_base_url_proveedor(base_url, proveedor=proveedor)
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self.extra_headers = dict(extra_headers or {})
        self.messages = _OpenAICompatMessagesProxy(self)

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        for k, v in self.extra_headers.items():
            if str(k).strip().lower() not in ("host",):
                headers[str(k)] = str(v)
        return headers

    def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        validar_base_url_proveedor(self.base_url, proveedor=self.proveedor)
        url = f"{self.base_url}{path}"
        headers = self._headers()
        ultima_exc: Exception | None = None

        for intento in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout, follow_redirects=False) as client:
                    resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data if isinstance(data, dict) else {}
            except httpx.HTTPStatusError as exc:
                ultima_exc = exc
                code = exc.response.status_code
                if code != 429 and code < 500:
                    raise
            except (httpx.RequestError, ValueError) as exc:
                ultima_exc = exc

            if intento < self.max_retries:
                time.sleep(min(0.2 * (2**intento), 1.5))

        if ultima_exc is not None:
            raise ultima_exc
        return {}


# ── Stream envuelto ───────────────────────────────────────────────────────────


class _LLMStream:
    """Envoltura mínima del stream del proveedor."""

    def __init__(self, interno: Any, model: str, provider: str):
        self._interno = interno
        self.model = model
        self.provider = provider
        self._final: Any = None

    @property
    def text_stream(self):
        return self._interno.text_stream

    def get_final_message(self):
        if self._final is None:
            self._final = self._interno.get_final_message()
        return self._final

    def __iter__(self):
        return iter(self._interno)


# ── Validación estructurada (JSON Schema / Pydantic) ──────────────────────────

_FENCE_JSON_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


def _extraer_json_de_texto(texto: str) -> Any:
    limpio = (texto or "").strip()
    if not limpio:
        raise ValueError("Respuesta vacía del modelo (se esperaba JSON).")
    match = _FENCE_JSON_RE.search(limpio)
    if match:
        limpio = match.group(1).strip()
    try:
        return json.loads(limpio)
    except (ValueError, TypeError):
        # Intentar recortar al primer objeto/arreglo balanceado
        inicio_obj = limpio.find("{")
        inicio_arr = limpio.find("[")
        candidatos = [i for i in (inicio_obj, inicio_arr) if i >= 0]
        if candidatos:
            inicio = min(candidatos)
            cierre = "}" if limpio[inicio] == "{" else "]"
            fin = limpio.rfind(cierre)
            if fin > inicio:
                return json.loads(limpio[inicio : fin + 1])
        raise


def _validar_json_schema(valor: Any, schema: dict[str, Any], ruta: str = "$") -> None:
    if not isinstance(schema, dict):
        return
    tipo = schema.get("type")
    if tipo == "object":
        if not isinstance(valor, dict):
            raise ValueError(f"{ruta}: se esperaba objeto JSON.")
        for req in schema.get("required") or []:
            if req not in valor:
                raise ValueError(f"{ruta}: falta campo requerido '{req}'.")
        props = schema.get("properties") or {}
        if schema.get("additionalProperties") is False:
            extras = set(valor.keys()) - set(props.keys())
            if extras:
                raise ValueError(f"{ruta}: propiedades no permitidas: {sorted(extras)}.")
        for k, subschema in props.items():
            if k in valor and valor[k] is not None:
                _validar_json_schema(valor[k], subschema, f"{ruta}.{k}")
    elif tipo == "array":
        if not isinstance(valor, list):
            raise ValueError(f"{ruta}: se esperaba arreglo JSON.")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(valor):
                _validar_json_schema(item, item_schema, f"{ruta}[{idx}]")
    elif tipo == "string":
        if not isinstance(valor, str):
            raise ValueError(f"{ruta}: se esperaba string.")
        if "minLength" in schema and len(valor) < int(schema["minLength"]):
            raise ValueError(f"{ruta}: longitud mínima {schema['minLength']}.")
        if "maxLength" in schema and len(valor) > int(schema["maxLength"]):
            raise ValueError(f"{ruta}: longitud máxima {schema['maxLength']}.")
    elif tipo == "integer":
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise ValueError(f"{ruta}: se esperaba entero.")
    elif tipo == "number":
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError(f"{ruta}: se esperaba número.")
    elif tipo == "boolean":
        if not isinstance(valor, bool):
            raise ValueError(f"{ruta}: se esperaba booleano.")
    elif tipo == "null":
        if valor is not None:
            raise ValueError(f"{ruta}: se esperaba null.")

    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        if "minimum" in schema and valor < schema["minimum"]:
            raise ValueError(f"{ruta}: debe ser >= {schema['minimum']}.")
        if "maximum" in schema and valor > schema["maximum"]:
            raise ValueError(f"{ruta}: debe ser <= {schema['maximum']}.")

    if "enum" in schema and valor not in schema["enum"]:
        raise ValueError(f"{ruta}: valor '{valor}' fuera de enum permitido {schema['enum']}.")


def _es_modelo_pydantic(obj: Any) -> bool:
    return isinstance(obj, type) and hasattr(obj, "model_validate") and hasattr(obj, "model_json_schema")


def _validar_estructurado(texto: str, schema: dict[str, Any] | None, pydantic_model: Any | None) -> Any:
    data = _extraer_json_de_texto(texto)
    if pydantic_model is not None and _es_modelo_pydantic(pydantic_model):
        return pydantic_model.model_validate(data)
    if schema is not None:
        _validar_json_schema(data, schema)
    return data


# ── Resolución de rutas de proveedor (tenant BYO-Key → pool global) ───────────


@dataclass
class _RutaProveedor:
    proveedor: str
    modelos: list[str]
    api_key: str = ""
    base_url: str = ""
    extra_headers: dict[str, str] = field(default_factory=dict)
    client_inyectado: Any = None
    es_byo_key: bool = False


def _gasto_mensual_empresa_usd(empresa_pk: Any, proveedor: str, *, fail_closed: bool = True) -> Decimal:
    """Suma el consumo USD del mes calendario actual para ``(empresa, proveedor)``.

    A2-P0-4: Cuando ``fail_closed=True`` (comportamiento por defecto al evaluar topes
    de presupuesto), un fallo de BD NO se silencia devolviendo 0: lanza ``LLMUnavailable``
    para impedir consumir presupuesto sin control.
    """
    if empresa_pk is None:
        return Decimal("0.000000")
    try:
        from django.db.models import Sum  # noqa: PLC0415
        from django.utils import timezone  # noqa: PLC0415

        from apps.agentes.models import ConsumoLLM  # noqa: PLC0415

        ahora = timezone.now()
        agg = ConsumoLLM.objects.filter(
            id_empresa_id=empresa_pk,
            proveedor=proveedor,
            creado_en__year=ahora.year,
            creado_en__month=ahora.month,
        ).aggregate(total=Sum("costo_estimado_usd"))
        return Decimal(str(agg.get("total") or "0"))
    except Exception as exc:  # noqa: BLE001
        if fail_closed:
            logger.error(
                "llm_presupuesto_verificacion_fallida | empresa=%s | proveedor=%s | err=%s",
                empresa_pk,
                proveedor,
                type(exc).__name__,
            )
            raise LLMUnavailable(
                "No se pudo verificar el consumo mensual de presupuesto LLM de la empresa.",
                proveedor=proveedor,
            ) from exc
        return Decimal("0.000000")


def _cargar_proveedores_empresa(empresa: Any) -> list[Any]:
    emp_pk = _empresa_pk(empresa)
    if emp_pk is None:
        return []
    try:
        from apps.agentes.models import ProveedorLLMEmpresa  # noqa: PLC0415

        return list(
            ProveedorLLMEmpresa.objects.filter(id_empresa_id=emp_pk, activo=True).order_by(
                "prioridad", "fecha_creacion"
            )
        )
    except Exception:  # noqa: BLE001 — tests sin django_db o migración previa
        return []


# ── Gateway ───────────────────────────────────────────────────────────────────


class LLMGateway:
    """Cliente LLM unificado multiproveedor con fallback en cascada,
    validación estructurada, presupuesto mensual por tenant y circuit breaker
    aislado por ``(proveedor, empresa_id)``.
    """

    def __init__(
        self,
        *,
        proveedor: str | None = None,
        client: Any = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        breaker: _CircuitBreaker | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        empresa: Any = None,
        allow_tenant_resolution: bool = True,
    ):
        self._proveedor_explicito = proveedor.lower().strip() if proveedor else None
        self.proveedor = (proveedor or os.environ.get("LLM_PROVIDER") or PROVEEDOR_ANTHROPIC).lower().strip()
        self._client = client
        self._api_key = api_key
        self._base_url = base_url
        self._default_empresa = empresa
        self._allow_tenant_resolution = allow_tenant_resolution
        self.timeout = timeout if timeout is not None else _float_env("LLM_TIMEOUT", 60.0)
        self.max_retries = max_retries if max_retries is not None else _int_env("LLM_MAX_RETRIES", 2)
        if breaker is not None:
            self._breaker = breaker
        elif client is not None:
            self._breaker = _CircuitBreaker()
        else:
            self._breaker = _breaker_compartido

    # ── Disponibilidad y cliente ──────────────────────────────────────────────

    def _credenciales_env_para(self, proveedor: str) -> tuple[bool, str, str]:
        cfg = PROVEEDORES_CONFIG.get(proveedor)
        if cfg is None:
            return False, "", ""
        env_key_name = cfg.get("env_key", "")
        key_val = self._api_key if (self._api_key is not None and proveedor == self.proveedor) else ""
        if not key_val and env_key_name:
            key_val = os.environ.get(env_key_name, "").strip()
        if proveedor == PROVEEDOR_ANTHROPIC and not key_val:
            return False, "", ""
        base = (
            self._base_url
            if (self._base_url is not None and proveedor == self.proveedor)
            else os.environ.get("LLM_BASE_URL", "").strip()
            if proveedor == self.proveedor
            else ""
        ) or str(cfg.get("base_url") or "")
        if proveedor == PROVEEDOR_ANTHROPIC:
            if not key_val or _sdk() is None:
                return False, "", base
            return True, key_val, base
        if cfg.get("requiere_api_key", True) and not key_val:
            return False, "", base
        if not base:
            return False, "", ""
        return True, key_val, base

    def disponible(self, *, empresa: Any = None, uso: str = USO_AGENTE) -> bool:
        """True si el gateway puede intentar llamadas LLM (BYO-Key del tenant o pool global)."""
        if self._client is not None:
            return True

        emp = empresa if empresa is not None else self._default_empresa
        if self._allow_tenant_resolution and self._proveedor_explicito is None and emp is not None:
            for cfg_emp in _cargar_proveedores_empresa(emp):
                usos = cfg_emp.usos_permitidos or []
                if usos and uso not in usos:
                    continue
                creds = cfg_emp.credenciales if isinstance(cfg_emp.credenciales, dict) else {}
                api_k = str(creds.get("api_key") or "").strip()
                prov_cfg = PROVEEDORES_CONFIG.get(cfg_emp.proveedor)
                if prov_cfg is None:
                    continue
                if prov_cfg.get("requiere_api_key", True) and not api_k and cfg_emp.modo_facturacion == "BYO_KEY":
                    continue
                if cfg_emp.proveedor == PROVEEDOR_ANTHROPIC and _sdk() is None:
                    continue
                return True

        if self.proveedor not in PROVEEDORES_CONFIG:
            return False
        ok, _, _ = self._credenciales_env_para(self.proveedor)
        if not ok and self.proveedor == PROVEEDOR_ANTHROPIC and _sdk() is None:
            logger.warning("anthropic SDK no instalado; usando fallback determinista")
        return ok

    def _crear_cliente_para(
        self,
        proveedor: str,
        *,
        api_key: str = "",
        base_url: str = "",
        extra_headers: dict[str, str] | None = None,
    ) -> Any:
        if self._client is not None:
            return self._client
        if proveedor not in PROVEEDORES_CONFIG:
            raise LLMUnavailable(f"Proveedor LLM no soportado: {proveedor}", proveedor=proveedor)

        if proveedor == PROVEEDOR_ANTHROPIC:
            sdk = _sdk()
            if sdk is None:
                raise LLMUnavailable("SDK de anthropic no instalado", proveedor=proveedor)
            env_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
            key_eff = (api_key or "").strip() or env_key
            if not key_eff:
                raise LLMUnavailable("ANTHROPIC_API_KEY no configurada", proveedor=proveedor)
            kwargs_sdk: dict[str, Any] = {"timeout": self.timeout, "max_retries": self.max_retries}
            if api_key and api_key != env_key:
                kwargs_sdk["api_key"] = api_key
            return sdk.Anthropic(**kwargs_sdk)

        cfg = PROVEEDORES_CONFIG[proveedor]
        base_eff = (base_url or cfg.get("base_url") or "").strip()
        if cfg.get("requiere_api_key", True) and not api_key:
            env_name = cfg.get("env_key", "API_KEY")
            raise LLMUnavailable(f"{env_name} no configurada", proveedor=proveedor)
        if not base_eff:
            raise LLMUnavailable(f"Falta base_url para proveedor {proveedor}", proveedor=proveedor)

        return _OpenAICompatAdapter(
            proveedor=proveedor,
            api_key=api_key,
            base_url=base_eff,
            timeout=self.timeout,
            max_retries=self.max_retries,
            extra_headers=extra_headers,
        )

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        _, key_val, base_val = self._credenciales_env_para(self.proveedor)
        return self._crear_cliente_para(self.proveedor, api_key=key_val, base_url=base_val)

    # ── Cascada y resolución multi-proveedor ──────────────────────────────────

    def _cascada(
        self,
        model: str | None,
        uso: str,
        *,
        proveedor: str | None = None,
        modelo_cfg: str | None = None,
        modelo_fb: str | None = None,
    ) -> list[str]:
        prov = proveedor or self.proveedor
        principal = model or modelo_cfg or modelo_configurado(uso, proveedor=prov)
        alterno = modelo_fb or modelo_fallback(proveedor=prov)
        candidatos = [principal, alterno]
        vistos: set[str] = set()
        orden: list[str] = []
        for candidato in candidatos:
            if candidato and candidato not in vistos:
                vistos.add(candidato)
                orden.append(candidato)
        return orden

    def _resolver_rutas(self, model: str | None, uso: str, empresa: Any) -> list[_RutaProveedor]:
        emp = empresa if empresa is not None else self._default_empresa
        if self._client is not None:
            clave = _clave_circuito(self.proveedor, emp)
            if not self._breaker.permite(clave):
                raise LLMUnavailable(
                    f"Circuito abierto para el proveedor {self.proveedor}; llamada LLM omitida",
                    proveedor=self.proveedor,
                )
            return [
                _RutaProveedor(
                    proveedor=self.proveedor,
                    modelos=self._cascada(model, uso, proveedor=self.proveedor),
                    client_inyectado=self._client,
                )
            ]

        rutas: list[_RutaProveedor] = []
        presupuesto_bloqueado = False
        ultimo_prov_presupuesto: str | None = None
        ultimo_motivo_no_disp: str = ""

        # 1) Proveedores configurados por la empresa (BYO-Key / prioridad)
        if self._allow_tenant_resolution and self._proveedor_explicito is None and emp is not None:
            emp_pk = _empresa_pk(emp)
            for cfg_emp in _cargar_proveedores_empresa(emp):
                prov = (cfg_emp.proveedor or "").lower().strip()
                if prov not in PROVEEDORES_CONFIG:
                    continue
                usos = cfg_emp.usos_permitidos or []
                if usos and uso not in usos:
                    continue
                clave_cb = _clave_circuito(prov, emp_pk)
                if not self._breaker.permite(clave_cb):
                    continue

                prov_meta = PROVEEDORES_CONFIG[prov]
                if prov_meta.get("pago", True) and cfg_emp.presupuesto_mensual_usd is not None:
                    gasto_mes = _gasto_mensual_empresa_usd(emp_pk, prov, fail_closed=True)
                    if gasto_mes >= cfg_emp.presupuesto_mensual_usd:
                        presupuesto_bloqueado = True
                        ultimo_prov_presupuesto = prov
                        logger.warning(
                            "llm_presupuesto_agotado | empresa=%s | proveedor=%s | gasto=%s | limite=%s",
                            emp_pk,
                            prov,
                            gasto_mes,
                            cfg_emp.presupuesto_mensual_usd,
                        )
                        continue

                creds = cfg_emp.credenciales if isinstance(cfg_emp.credenciales, dict) else {}
                api_k = str(creds.get("api_key") or "").strip()
                extra_headers = creds.get("headers") if isinstance(creds.get("headers"), dict) else {}
                if cfg_emp.modo_facturacion == "OMNI_METERED":
                    # Seguridad: nunca mezclar API key global de Omni con base_url definida por el tenant.
                    if prov in (PROVEEDOR_OPENAI_COMPATIBLE, PROVEEDOR_OLLAMA):
                        continue
                    if not api_k:
                        _, api_k, _ = self._credenciales_env_para(prov)
                    base = str(prov_meta.get("base_url") or "")
                else:
                    base = (cfg_emp.base_url or "").strip() or str(prov_meta.get("base_url") or "")
                if prov_meta.get("requiere_api_key", True) and not api_k:
                    continue
                modelos = self._cascada(
                    model,
                    uso,
                    proveedor=prov,
                    modelo_cfg=(cfg_emp.modelo_defecto or "").strip() or None,
                    modelo_fb=(cfg_emp.modelo_fallback or "").strip() or None,
                )
                rutas.append(
                    _RutaProveedor(
                        proveedor=prov,
                        modelos=modelos,
                        api_key=api_k,
                        base_url=base,
                        extra_headers={str(k): str(v) for k, v in (extra_headers or {}).items()},
                        es_byo_key=(cfg_emp.modo_facturacion == "BYO_KEY"),
                    )
                )

        # A2-P0-4: Si la empresa configuró presupuesto mensual y lo agotó, JAMÁS caer al pool global de Omni.
        if presupuesto_bloqueado:
            if not rutas:
                raise LLMBudgetExceeded(
                    "Presupuesto mensual LLM agotado para la empresa.",
                    proveedor=ultimo_prov_presupuesto or self.proveedor,
                )
            return rutas

        # 2) Fallback al pool global de Omni (OMNI_METERED)
        if self.proveedor not in PROVEEDORES_CONFIG:
            if not rutas:
                raise LLMUnavailable(f"Proveedor LLM no soportado: {self.proveedor}", proveedor=self.proveedor)
            return rutas

        candidatos_global = [self.proveedor]
        if self._proveedor_explicito is None and not os.environ.get("LLM_PROVIDER"):
            for p_global in _ORDEN_POOL_GLOBAL:
                if p_global not in candidatos_global:
                    candidatos_global.append(p_global)

        for prov_g in candidatos_global:
            ok_g, key_g, base_g = self._credenciales_env_para(prov_g)
            if not ok_g:
                if prov_g == self.proveedor:
                    if prov_g == PROVEEDOR_ANTHROPIC and _sdk() is None:
                        ultimo_motivo_no_disp = "SDK de anthropic no instalado"
                    else:
                        env_name = PROVEEDORES_CONFIG[prov_g].get("env_key", "API_KEY")
                        ultimo_motivo_no_disp = f"{env_name} no configurada"
                continue
            clave_cb = _clave_circuito(prov_g, emp)
            if not self._breaker.permite(clave_cb):
                if prov_g == self.proveedor and not rutas:
                    ultimo_motivo_no_disp = f"Circuito abierto para el proveedor {prov_g}; llamada LLM omitida"
                continue
            rutas.append(
                _RutaProveedor(
                    proveedor=prov_g,
                    modelos=self._cascada(model, uso, proveedor=prov_g),
                    api_key=key_g,
                    base_url=base_g,
                )
            )

        if not rutas:
            if presupuesto_bloqueado:
                raise LLMBudgetExceeded(
                    "Presupuesto mensual LLM agotado para la empresa.",
                    proveedor=self.proveedor,
                )
            raise LLMUnavailable(
                ultimo_motivo_no_disp or f"Proveedor LLM no disponible ({self.proveedor})",
                proveedor=self.proveedor,
            )
        return rutas

    def _modelos_o_abierto(self, model: str | None, uso: str, empresa: Any = None) -> list[str]:
        clave = _clave_circuito(self.proveedor, empresa)
        if not self._breaker.permite(clave):
            raise LLMUnavailable(
                f"Circuito abierto para el proveedor {self.proveedor}; llamada LLM omitida",
                proveedor=self.proveedor,
            )
        return self._cascada(model, uso)

    def _es_error_disponibilidad(self, exc: Exception) -> bool:
        """Errores que cuentan para el circuito: conexión/timeout/429/5xx."""
        if isinstance(exc, httpx.HTTPStatusError):
            code = exc.response.status_code
            return code == 429 or code >= 500
        if isinstance(exc, httpx.RequestError):
            return True
        if isinstance(exc, ValueError) and type(exc).__name__ == "SSRFValidationError":
            return False

        sdk = _sdk()
        try:
            if sdk is not None and isinstance(exc, sdk.APIStatusError):
                return exc.status_code == 429 or exc.status_code >= 500
            if sdk is not None and isinstance(exc, sdk.APIConnectionError):
                return True
            if sdk is not None and isinstance(exc, sdk.APIError):
                return False
        except TypeError:
            pass
        return True

    def _anotar_fallo(self, proveedor: str, modelo: str, exc: Exception, *, empresa: Any = None) -> None:
        if self._es_error_disponibilidad(exc):
            self._breaker.registrar_fallo(_clave_circuito(proveedor, empresa))
        logger.warning(
            "llm_fallo | proveedor=%s | modelo=%s | error=%s",
            proveedor,
            modelo,
            type(exc).__name__,
        )

    @staticmethod
    def _preparar_system(proveedor: str, system: str | None, *, cache_system: bool) -> Any:
        if system is None:
            return None
        if proveedor == PROVEEDOR_ANTHROPIC and (cache_system or len(system) >= 2048):
            return [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
        return system

    # ── API pública ───────────────────────────────────────────────────────────

    def generate(
        self,
        prompt: str | None = None,
        *,
        messages: list | None = None,
        system: str | None = None,
        max_tokens: int = 1024,
        tools: list | None = None,
        model: str | None = None,
        uso: str = USO_AGENTE,
        empresa: Any = None,
        cache_system: bool = False,
    ) -> LLMResult:
        """Llamada no-streaming. Exactamente uno de ``prompt`` o ``messages``."""
        if (prompt is None) == (messages is None):
            raise ValueError("generate() requiere exactamente uno de `prompt` o `messages`.")
        if messages is None:
            messages = [{"role": "user", "content": prompt}]

        emp = empresa if empresa is not None else self._default_empresa
        rutas = self._resolver_rutas(model, uso, emp)
        modelos_intentados: list[str] = []
        ultima_exc: Exception | None = None
        ultimo_prov = self.proveedor

        for ruta in rutas:
            ultimo_prov = ruta.proveedor
            try:
                client = (
                    ruta.client_inyectado
                    if ruta.client_inyectado is not None
                    else self._crear_cliente_para(
                        ruta.proveedor,
                        api_key=ruta.api_key,
                        base_url=ruta.base_url,
                        extra_headers=ruta.extra_headers,
                    )
                )
            except Exception as exc:  # noqa: BLE001
                ultima_exc = exc
                continue

            kwargs_base: dict[str, Any] = {"max_tokens": max_tokens, "messages": messages}
            sys_val = self._preparar_system(ruta.proveedor, system, cache_system=cache_system)
            if sys_val is not None:
                kwargs_base["system"] = sys_val
            if tools:
                kwargs_base["tools"] = tools

            for indice, modelo in enumerate(ruta.modelos):
                modelos_intentados.append(modelo)
                t0 = time.perf_counter()
                try:
                    respuesta = client.messages.create(model=modelo, **kwargs_base)
                except Exception as exc:  # noqa: BLE001
                    ultima_exc = exc
                    self._anotar_fallo(ruta.proveedor, modelo, exc, empresa=emp)
                    continue

                self._breaker.registrar_exito(_clave_circuito(ruta.proveedor, emp))
                usage = getattr(respuesta, "usage", None)
                resultado = LLMResult(
                    text=_texto_de(getattr(respuesta, "content", None)),
                    model=modelo,
                    provider=ruta.proveedor,
                    input_tokens=_entero(getattr(usage, "input_tokens", 0)),
                    output_tokens=_entero(getattr(usage, "output_tokens", 0)),
                    stop_reason=_stop_reason_de(respuesta),
                    latencia_ms=int((time.perf_counter() - t0) * 1000),
                    content=_contenido_de(respuesta),
                )
                if indice > 0:
                    logger.warning("llm_fallback_ok | proveedor=%s | modelo_alterno=%s", ruta.proveedor, modelo)
                self._registrar_consumo(resultado, empresa=emp, uso=uso)
                return resultado

        raise LLMUnavailable(
            f"Proveedor LLM no disponible ({ultimo_prov}); modelos intentados: {', '.join(modelos_intentados)}",
            proveedor=ultimo_prov,
            modelos=modelos_intentados,
            causa=ultima_exc,
        ) from ultima_exc

    def generate_structured(
        self,
        prompt: str | None = None,
        *,
        messages: list | None = None,
        system: str | None = None,
        schema: dict[str, Any] | type | None = None,
        pydantic_model: Any = None,
        max_tokens: int = 1024,
        model: str | None = None,
        uso: str = USO_AGENTE,
        empresa: Any = None,
        max_validation_retries: int = 2,
    ) -> LLMResult:
        """Genera JSON validado contra Pydantic o JSON Schema con reintento guiado por error."""
        if (prompt is None) == (messages is None):
            raise ValueError("generate_structured() requiere exactamente uno de `prompt` o `messages`.")

        modelo_pyd = pydantic_model
        schema_dict = schema if isinstance(schema, dict) else None
        if modelo_pyd is None and _es_modelo_pydantic(schema):
            modelo_pyd = schema
        if schema_dict is None and modelo_pyd is not None and _es_modelo_pydantic(modelo_pyd):
            schema_dict = modelo_pyd.model_json_schema()

        esquema_txt = json.dumps(schema_dict, ensure_ascii=False) if schema_dict else "{}"
        instruccion_json = (
            "Responde ÚNICAMENTE con un JSON válido (sin texto adicional ni explicaciones) "
            f"que cumpla exactamente este JSON Schema:\n{esquema_txt}"
        )
        system_eff = f"{system}\n\n{instruccion_json}" if system else instruccion_json

        conversacion: list[dict[str, Any]] = (
            [{"role": "user", "content": prompt}] if messages is None else [dict(m) for m in messages]
        )

        total_in = 0
        total_out = 0
        total_ms = 0
        ultimo_error: Exception | None = None
        ultimo_res: LLMResult | None = None

        for intento in range(max(0, int(max_validation_retries)) + 1):
            res = self.generate(
                messages=conversacion,
                system=system_eff,
                max_tokens=max_tokens,
                model=model,
                uso=uso,
                empresa=empresa,
            )
            ultimo_res = res
            total_in += res.input_tokens
            total_out += res.output_tokens
            total_ms += res.latencia_ms

            try:
                parsed = _validar_estructurado(res.text, schema_dict, modelo_pyd)
                return LLMResult(
                    text=res.text,
                    model=res.model,
                    provider=res.provider,
                    input_tokens=total_in,
                    output_tokens=total_out,
                    stop_reason=res.stop_reason,
                    latencia_ms=total_ms,
                    content=res.content,
                    parsed=parsed,
                )
            except Exception as exc:  # noqa: BLE001 — captura JSONDecodeError / ValidationError / ValueError
                ultimo_error = exc
                if intento >= max(0, int(max_validation_retries)):
                    break
                conversacion.append({"role": "assistant", "content": res.text or "{}"})
                conversacion.append(
                    {
                        "role": "user",
                        "content": (
                            f"Tu respuesta anterior falló la validación ({type(exc).__name__}: {str(exc)[:300]}). "
                            "Corrige el JSON y responde SOLO con JSON válido."
                        ),
                    }
                )

        raise LLMStructuredValidationError(
            "La respuesta LLM no cumplió el esquema estructurado requerido.",
            proveedor=ultimo_res.provider if ultimo_res else self.proveedor,
            modelos=[ultimo_res.model] if ultimo_res else [],
            causa=ultimo_error,
        ) from ultimo_error

    @contextmanager
    def stream(
        self,
        *,
        messages: list,
        system: str | None = None,
        max_tokens: int = 1024,
        tools: list | None = None,
        model: str | None = None,
        uso: str = USO_CHAT,
        empresa: Any = None,
        cache_system: bool = False,
    ):
        """Llamada streaming (context manager). Preserva ``text_stream`` y ``get_final_message()``."""
        emp = empresa if empresa is not None else self._default_empresa
        rutas = self._resolver_rutas(model, uso, emp)
        modelos_intentados: list[str] = []
        ultima_exc: Exception | None = None
        ultimo_prov = self.proveedor

        for ruta in rutas:
            ultimo_prov = ruta.proveedor
            try:
                client = (
                    ruta.client_inyectado
                    if ruta.client_inyectado is not None
                    else self._crear_cliente_para(
                        ruta.proveedor,
                        api_key=ruta.api_key,
                        base_url=ruta.base_url,
                        extra_headers=ruta.extra_headers,
                    )
                )
            except Exception as exc:  # noqa: BLE001
                ultima_exc = exc
                continue

            kwargs_base: dict[str, Any] = {"max_tokens": max_tokens, "messages": messages}
            sys_val = self._preparar_system(ruta.proveedor, system, cache_system=cache_system)
            if sys_val is not None:
                kwargs_base["system"] = sys_val
            if tools:
                kwargs_base["tools"] = tools

            for indice, modelo in enumerate(ruta.modelos):
                modelos_intentados.append(modelo)
                t0 = time.perf_counter()
                manager = None
                try:
                    manager = client.messages.stream(model=modelo, **kwargs_base)
                    interno = manager.__enter__()
                except Exception as exc:  # noqa: BLE001
                    ultima_exc = exc
                    self._anotar_fallo(ruta.proveedor, modelo, exc, empresa=emp)
                    continue

                envuelto = _LLMStream(interno, model=modelo, provider=ruta.proveedor)
                if indice > 0:
                    logger.warning("llm_fallback_ok | proveedor=%s | modelo_alterno=%s", ruta.proveedor, modelo)
                try:
                    yield envuelto
                except BaseException:
                    manager.__exit__(*sys.exc_info())
                    raise

                resultado = self._resultado_de_stream(envuelto, modelo, ruta.proveedor, t0)
                manager.__exit__(None, None, None)
                self._breaker.registrar_exito(_clave_circuito(ruta.proveedor, emp))
                self._registrar_consumo(resultado, empresa=emp, uso=uso)
                return

        raise LLMUnavailable(
            f"Proveedor LLM no disponible ({ultimo_prov}); modelos intentados: {', '.join(modelos_intentados)}",
            proveedor=ultimo_prov,
            modelos=modelos_intentados,
            causa=ultima_exc,
        ) from ultima_exc

    # ── Consumo ───────────────────────────────────────────────────────────────

    def _resultado_de_stream(self, envuelto: _LLMStream, modelo: str, proveedor: str, t0: float) -> LLMResult:
        final = None
        try:
            final = envuelto.get_final_message()
        except Exception:  # noqa: BLE001
            logger.debug("Stream sin mensaje final accesible; consumo sin tokens")
        usage = getattr(final, "usage", None)
        return LLMResult(
            text="",
            model=modelo,
            provider=proveedor,
            input_tokens=_entero(getattr(usage, "input_tokens", 0)),
            output_tokens=_entero(getattr(usage, "output_tokens", 0)),
            stop_reason=_stop_reason_de(final),
            latencia_ms=int((time.perf_counter() - t0) * 1000),
        )

    def _registrar_consumo(self, resultado: LLMResult, *, empresa: Any, uso: str) -> None:
        empresa_pk = _empresa_pk(empresa)
        logger.info(
            "llm_consumo | proveedor=%s | uso=%s | modelo=%s | empresa=%s | tokens_in=%d | tokens_out=%d | ms=%d",
            resultado.provider,
            uso,
            resultado.model,
            empresa_pk if empresa_pk is not None else "-",
            resultado.input_tokens,
            resultado.output_tokens,
            resultado.latencia_ms,
        )
        hook = registrar_consumo_hook
        if hook is None:
            return
        try:
            hook(
                {
                    "proveedor": resultado.provider,
                    "uso": uso,
                    "modelo": resultado.model,
                    "empresa_id": str(empresa_pk) if empresa_pk is not None else None,
                    "tokens_entrada": resultado.input_tokens,
                    "tokens_salida": resultado.output_tokens,
                    "latencia_ms": resultado.latencia_ms,
                }
            )
        except Exception:  # noqa: BLE001
            logger.exception("registrar_consumo_hook falló; el consumo quedó solo en logs")


def test_conexion_proveedor(
    proveedor: str,
    *,
    api_key: str = "",
    base_url: str = "",
    model: str = "",
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Prueba controlada de conectividad contra un proveedor LLM (sin filtrar secretos ni trazas)."""
    prov = (proveedor or "").strip().lower()
    if prov not in PROVEEDORES_CONFIG:
        return {"ok": False, "mensaje": "Proveedor LLM no soportado."}

    cfg = PROVEEDORES_CONFIG[prov]
    base_eff = (base_url or "").strip() or str(cfg.get("base_url") or "")
    if prov != PROVEEDOR_ANTHROPIC:
        try:
            validar_base_url_proveedor(base_eff, proveedor=prov)
        except Exception:  # noqa: BLE001
            return {"ok": False, "mensaje": "URL base rechazada por política de seguridad."}

    if cfg.get("requiere_api_key", True) and not (api_key or "").strip():
        return {"ok": False, "mensaje": "Falta API key para probar la conexión."}

    modelo_eff = (model or "").strip() or modelo_configurado(USO_AGENTE, proveedor=prov)
    gw = LLMGateway(
        proveedor=prov,
        api_key=api_key,
        base_url=base_eff,
        timeout=min(float(timeout), 15.0),
        max_retries=0,
        breaker=_CircuitBreaker(),
        allow_tenant_resolution=False,
    )
    try:
        res = gw.generate(prompt="Responde únicamente: OK", max_tokens=16, model=modelo_eff, uso=USO_AGENTE)
        return {
            "ok": True,
            "mensaje": "Conexión verificada correctamente.",
            "modelo": res.model,
            "latencia_ms": res.latencia_ms,
        }
    except LLMUnavailable as exc:
        causa = exc.causa
        if isinstance(causa, httpx.HTTPStatusError):
            code = causa.response.status_code
            if code in (401, 403):
                return {"ok": False, "mensaje": "Credenciales rechazadas por el proveedor (401/403)."}
            return {"ok": False, "mensaje": f"El proveedor respondió con error HTTP {code}."}
        if isinstance(causa, httpx.TimeoutException):
            return {"ok": False, "mensaje": "Tiempo de espera agotado al contactar al proveedor."}
        if isinstance(causa, httpx.RequestError):
            return {"ok": False, "mensaje": "No se pudo conectar con el proveedor LLM."}
        sdk = _sdk()
        if sdk is not None and isinstance(causa, getattr(sdk, "APIStatusError", ())):
            code = getattr(causa, "status_code", 0)
            if code in (401, 403):
                return {"ok": False, "mensaje": "Credenciales rechazadas por el proveedor (401/403)."}
            return {"ok": False, "mensaje": f"El proveedor respondió con error HTTP {code}."}
        return {"ok": False, "mensaje": "No se pudo verificar la conexión con el proveedor."}
    except Exception:  # noqa: BLE001
        return {"ok": False, "mensaje": "Error controlado al probar la conexión."}


def get_gateway(client: Any = None, **kwargs: Any) -> LLMGateway:
    """Crea un gateway (instancia nueva: el estado compartido vive en el breaker)."""
    return LLMGateway(client=client, **kwargs)
