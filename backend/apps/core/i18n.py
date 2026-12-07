"""Utilidades de internacionalización (ES / EN) para respuestas y mensajes de backend (Plan 11 Ola 5)."""

from __future__ import annotations

import math

from django.utils import translation

SUPPORTED_LANGUAGES: tuple[str, ...] = ("es", "en")
DEFAULT_LANGUAGE: str = "es"


def normalizar_idioma(raw: str | None) -> str | None:
    """Normaliza una etiqueta BCP-47/HTTP (p. ej. ``'en-US'`` -> ``'en'``, ``'es-VE'`` -> ``'es'``)."""
    if not raw or not isinstance(raw, str) or "\x00" in raw:
        return None
    base = raw.strip().lower().replace("_", "-").split("-", 1)[0]
    if base in SUPPORTED_LANGUAGES:
        return base
    return None


def parse_accept_language(header: str | None) -> str | None:
    """Extrae el idioma soportado de mayor prioridad según pesos ``q=...`` de ``Accept-Language``."""
    if not header or not isinstance(header, str) or "\x00" in header:
        return None
    header = header[:512]
    candidatos: list[tuple[float, int, str]] = []
    for idx, parte in enumerate(header.split(",")[:16]):
        trozo = parte.strip()
        if not trozo:
            continue
        segmentos = [s.strip() for s in trozo.split(";")]
        lang = normalizar_idioma(segmentos[0])
        if not lang:
            continue
        peso = 1.0
        for param in segmentos[1:]:
            if param.lower().startswith("q="):
                try:
                    parsed = float(param[2:])
                except ValueError:
                    peso = 0.0
                else:
                    peso = max(0.0, min(1.0, parsed)) if math.isfinite(parsed) else 0.0
        if peso > 0.0:
            candidatos.append((peso, -idx, lang))
    if not candidatos:
        return None
    candidatos.sort(reverse=True)
    return candidatos[0][2]


def idioma_activo() -> str:
    """Devuelve ``'es'`` o ``'en'`` según el idioma activo de Django."""
    return normalizar_idioma(translation.get_language()) or DEFAULT_LANGUAGE


def msg_i18n(es: str, en: str, *, idioma: str | None = None) -> str:
    """Selecciona el texto localizado en español o inglés según el idioma activo."""
    lang = normalizar_idioma(idioma) or idioma_activo()
    return en if lang == "en" else es
