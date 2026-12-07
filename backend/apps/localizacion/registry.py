"""
Registro de localizaciones (ADR-007).

Cada localización se registra por código ISO de país con las implementaciones
de los puertos que provee. El núcleo nunca importa las localizaciones
directamente; las descubre a través de este registro.
"""

from __future__ import annotations

from typing import Any

# Alias ISO-3166 alpha-3 -> alpha-2 canonicos soportados
_ALIAS_PAIS_ISO: dict[str, str] = {
    "VEN": "VE",
    "USA": "US",
    "COL": "CO",
    "MEX": "MX",
    "PAN": "PA",
    "ESP": "ES",
    "ARG": "AR",
    "CHL": "CL",
    "PER": "PE",
    "ECU": "EC",
    "BRA": "BR",
    "DOM": "DO",
    "PRI": "PR",
    "GENERIC": "GEN",
}

# pais_codigo_iso normalizado (mayúsculas, alpha-2) -> {nombre_puerto: instancia/clase}
_LOCALIZACIONES: dict[str, dict[str, Any]] = {}


def normalizar_codigo_pais(pais_codigo_iso: str | None) -> str | None:
    """Normaliza código ISO-3166 (p. ej. ``'VE'`` y ``'VEN'`` -> ``'VE'``)."""
    if not pais_codigo_iso:
        return None
    limpio = str(pais_codigo_iso).strip().upper()
    if not limpio:
        return None
    return _ALIAS_PAIS_ISO.get(limpio, limpio)


def register(pais_codigo_iso: str, puertos: dict[str, Any]) -> None:
    """Registra (o reemplaza) la localización de un país usando su código normalizado."""
    normalizado = normalizar_codigo_pais(pais_codigo_iso)
    if not normalizado:
        raise ValueError("El código ISO del país no puede estar vacío.")
    _LOCALIZACIONES[normalizado] = dict(puertos)


def get(pais_codigo_iso: str | None) -> dict[str, Any] | None:
    normalizado = normalizar_codigo_pais(pais_codigo_iso)
    if not normalizado:
        return None
    return _LOCALIZACIONES.get(normalizado)


def paises_registrados() -> list[str]:
    return sorted(_LOCALIZACIONES.keys())


def _registrar_localizaciones_bundled() -> None:
    """
    Registra las localizaciones incluidas con el producto (GAP-2 / PR-25 / Plan 11 Ola 5).

    - Venezuela (``VE``): registra los 6 puertos de ADR-007 + ``ValidadorFiscalVE``.
    - Multi-país (``CO``, ``MX``, ``ES``, ``US``, ``GEN``): registra su
      ``ValidadorFiscal`` específico; los 6 puertos legales/mercado quedan en ``NoOp``.
    """
    from apps.localizacion.validadores import (
        ValidadorFiscalCO,
        ValidadorFiscalES,
        ValidadorFiscalGeneric,
        ValidadorFiscalMX,
        ValidadorFiscalUS,
        ValidadorFiscalVE,
    )

    register("CO", {"ValidadorFiscal": ValidadorFiscalCO()})
    register("MX", {"ValidadorFiscal": ValidadorFiscalMX()})
    register("ES", {"ValidadorFiscal": ValidadorFiscalES()})
    register("US", {"ValidadorFiscal": ValidadorFiscalUS()})
    register("GEN", {"ValidadorFiscal": ValidadorFiscalGeneric()})

    try:
        from apps.localizacion_ve.adapters import (
            CalculadoraNominaVE,
            GeneradorDocumentoLegalVE,
            LibroLegalVE,
            MetodosPagoLocalesVE,
            MotorImpuestosVE,
            ProveedorTasasVE,
        )

        register(
            "VE",
            {
                "MotorImpuestos": MotorImpuestosVE(),
                "GeneradorDocumentoLegal": GeneradorDocumentoLegalVE(),
                "CalculadoraNomina": CalculadoraNominaVE(),
                "LibroLegal": LibroLegalVE(),
                "ProveedorTasas": ProveedorTasasVE(),
                "MetodosPagoLocales": MetodosPagoLocalesVE(),
                "ValidadorFiscal": ValidadorFiscalVE(),
            },
        )
    except Exception:  # noqa: BLE001 — no romper el arranque si VE no está disponible
        register("VE", {"ValidadorFiscal": ValidadorFiscalVE()})


_registrar_localizaciones_bundled()
