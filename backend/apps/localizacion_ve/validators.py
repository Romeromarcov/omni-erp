"""
M10-T6: Validadores venezolanos.

RIF:  Registro de Información Fiscal
      Formato: J-XXXXXXXX-D  (J/V/E/G/P + 8 dígitos + dígito verificador)
CI:   Cédula de Identidad
      Formato: V-XXXXXXXX  (V/E + hasta 8 dígitos)
NroCtrl: Número de control SENIAT
      Formato: 00-XXXXXXXX  (2 dígitos + guion + hasta 8 dígitos)
"""

from __future__ import annotations

import re

from django.core.exceptions import ValidationError


# ── Constantes ────────────────────────────────────────────────────────────────

# Soporta V, E, J, P, G y C (Consejo Comunal), con 8 dígitos + DV (con o sin guiones)
# o 7 dígitos + guion + DV (se rellena a 8 dígitos con cero a la izquierda).
RIF_PATTERN = re.compile(r"^(?:([VEJPGC])-?(\d{8})-?(\d)|([VEJPGC])-?(\d{7})-(\d))$", re.IGNORECASE)
_RIF_BASE_8_PATTERN = re.compile(r"^([VEJPGC])-?(\d{8})$", re.IGNORECASE)
_RIF_BASE_FLEX_PATTERN = re.compile(r"^([VEJPGC])-(\d{1,7})$", re.IGNORECASE)
CI_PATTERN = re.compile(r"^([VE])-?(\d{1,8})$", re.IGNORECASE)
NRO_CTRL_PATTERN = re.compile(r"^(\d{2})-(\d{1,8})$")

# Factores y pesos oficiales SENIAT Módulo 11 para RIF venezolano
FACTORES_LETRA_RIF: dict[str, int] = {
    "V": 1,
    "E": 2,
    "J": 3,
    "P": 4,
    "G": 5,
    "C": 6,
}
_PESOS_RIF = [4, 3, 2, 7, 6, 5, 4, 3, 2]


def _extraer_partes_rif_completo(rif: str) -> tuple[str, str, str] | None:
    """Extrae (prefijo, cuerpo_8, dv) de un RIF completo válido o devuelve None."""
    if not isinstance(rif, str) or "\x00" in rif:
        return None
    limpio = rif.strip().upper().replace(" ", "")
    if not limpio:
        return None
    match = RIF_PATTERN.match(limpio)
    if not match:
        return None
    if match.group(1) is not None:
        return match.group(1).upper(), match.group(2).zfill(8), match.group(3)
    return match.group(4).upper(), match.group(5).zfill(8), match.group(6)


# ── Validador de RIF ──────────────────────────────────────────────────────────


def validar_rif(rif: str) -> bool:
    """
    Valida el FORMATO de un RIF venezolano.

    Verifica que tenga el patrón correcto: tipo (V/E/J/P/G/C) + 7 u 8 dígitos + dígito verificador.
    No valida el dígito de control matemáticamente (ver `verificar_digito_rif` para eso).

    Args:
        rif: RIF en formato J-12345678-9 o J123456789 (con o sin guiones).

    Returns:
        True si el formato es válido.
    """
    return _extraer_partes_rif_completo(rif) is not None


def calcular_digito_rif(base_rif: str) -> int:
    """
    Calcula el dígito verificador oficial SENIAT (Módulo 11) de un RIF venezolano.

    Acepta tanto la base sin verificador (ej. ``J31234567``, ``J-31234567``, ``V-1234567``)
    como un RIF completo de 9 dígitos numéricos (ignorando el último dígito verificador).

    Fórmula oficial SENIAT:
      - Factor letra: ``V=1, E=2, J=3, P=4, G=5, C=6``
      - Pesos: ``[4, 3, 2, 7, 6, 5, 4, 3, 2]`` aplicados a ``[letra, d1..d8]``
      - ``resto = suma % 11``; ``diferencia = 11 - resto``
      - ``digito = 0 if diferencia >= 10 else diferencia``
    """
    if not isinstance(base_rif, str) or "\x00" in base_rif:
        raise ValueError("Base de RIF inválida.")
    limpio = base_rif.strip().upper().replace(" ", "")
    if not limpio:
        raise ValueError("Base de RIF vacía.")

    partes_completas = _extraer_partes_rif_completo(limpio)
    if partes_completas is not None:
        prefijo, cuerpo_8, _dv = partes_completas
    else:
        m8 = _RIF_BASE_8_PATTERN.match(limpio)
        if m8:
            prefijo, cuerpo_8 = m8.group(1).upper(), m8.group(2)
        else:
            m_flex = _RIF_BASE_FLEX_PATTERN.match(limpio)
            if not m_flex:
                raise ValueError(f"Formato de base RIF inválido: {base_rif!r}")
            prefijo, cuerpo_8 = m_flex.group(1).upper(), m_flex.group(2).zfill(8)

    factor_letra = FACTORES_LETRA_RIF.get(prefijo)
    if factor_letra is None:
        raise ValueError(f"Letra de RIF inválida: {prefijo!r}")

    suma = factor_letra * _PESOS_RIF[0] + sum(
        int(digito) * peso for digito, peso in zip(cuerpo_8, _PESOS_RIF[1:], strict=True)
    )
    resto = suma % 11
    diferencia = 11 - resto
    return 0 if diferencia >= 10 else diferencia


def verificar_digito_rif(rif: str) -> bool:
    """
    Verifica el dígito de control matemático Módulo 11 SENIAT de un RIF venezolano.

    - Factor letra oficial SENIAT: ``V=1, E=2, J=3, P=4, G=5, C=6``
    - Pesos: ``[4, 3, 2, 7, 6, 5, 4, 3, 2]`` para ``[letra, d1..d8]``
    - ``DV = 0`` si ``resto in (0, 1)`` (``11 - resto >= 10``), de lo contrario ``11 - resto``.
    """
    partes = _extraer_partes_rif_completo(rif)
    if partes is None:
        return False
    prefijo, cuerpo_8, digito_verificador = partes
    esperado = calcular_digito_rif(f"{prefijo}{cuerpo_8}")
    return int(digito_verificador) == esperado


def normalizar_rif(rif: str) -> str:
    """
    Normaliza un RIF al formato estándar ``J-XXXXXXXX-D``.

    Raises:
        ValueError: Si el RIF tiene formato incorrecto.
    """
    if not rif:
        raise ValueError("RIF vacío")
    partes = _extraer_partes_rif_completo(rif)
    if partes is None:
        raise ValueError(f"Formato de RIF inválido: {rif!r}")
    tipo, numero, dv = partes
    return f"{tipo}-{numero}-{dv}"


def normalizar_o_autocompletar_rif(rif: str, verificar_modulo11: bool = False) -> str:
    """
    Limpia guiones/espacios, pasa a mayúsculas (``J-31234567-8`` -> ``J312345678``) y:
      - Si recibe letra + 8 dígitos sin verificador (ej. ``J31234567`` o ``J-31234567``),
        calcula y anexa automáticamente el 9.º dígito verificador Módulo 11.
      - Si ``verificar_modulo11=True`` y recibe 9 dígitos cuyo verificador no coincide
        con Módulo 11, lanza ``django.core.exceptions.ValidationError`` indicando el
        dígito esperado.
    """
    if not isinstance(rif, str) or "\x00" in rif:
        raise ValidationError("Formato de RIF inválido.")
    limpio = rif.strip().upper().replace(" ", "")
    if not limpio:
        raise ValidationError("El RIF no puede estar vacío.")

    m_base = _RIF_BASE_8_PATTERN.match(limpio)
    if m_base:
        prefijo, cuerpo = m_base.group(1).upper(), m_base.group(2)
        esperado = calcular_digito_rif(f"{prefijo}{cuerpo}")
        return f"{prefijo}{cuerpo}{esperado}"

    partes = _extraer_partes_rif_completo(limpio)
    if partes is None:
        raise ValidationError(f"Formato de RIF inválido: {rif!r}")

    prefijo, cuerpo, dv = partes
    rif_norm = f"{prefijo}{cuerpo}{dv}"
    if verificar_modulo11:
        esperado = calcular_digito_rif(f"{prefijo}{cuerpo}")
        if int(dv) != esperado:
            raise ValidationError(
                f"Dígito verificador RIF inválido para {rif_norm}; "
                f"dígito esperado: {esperado} ({prefijo}{cuerpo}{esperado})."
            )
    return rif_norm


# ── Validador de Cédula ───────────────────────────────────────────────────────


def validar_cedula(cedula: str) -> bool:
    """
    Valida el formato de una cédula de identidad venezolana.

    Formato esperado: V-12345678 o E-12345678 (con o sin guion).
    Nota: No valida existencia real en el CNE.

    Args:
        cedula: Cédula en formato V-XXXXXXXX o VXXXXXXXX.

    Returns:
        True si el formato es válido.
    """
    if not cedula:
        return False
    return bool(CI_PATTERN.match(cedula.strip().upper()))


def normalizar_cedula(cedula: str) -> str:
    """
    Normaliza una cédula al formato V-XXXXXXXX.

    Raises:
        ValueError: Si el formato es incorrecto.
    """
    if not cedula:
        raise ValueError("Cédula vacía")
    match = CI_PATTERN.match(cedula.strip().upper())
    if not match:
        raise ValueError(f"Formato de cédula inválido: {cedula!r}")
    tipo, numero = match.groups()
    return f"{tipo.upper()}-{numero.zfill(8)}"


# ── Validador de Número de Control SENIAT ────────────────────────────────────


def validar_numero_control(numero_ctrl: str) -> bool:
    """
    Valida el formato del número de control SENIAT.

    Formato: 00-XXXXXXXX (2 dígitos + guión + hasta 8 dígitos).

    Args:
        numero_ctrl: Número de control, ej. "00-00000123".

    Returns:
        True si el formato es válido.
    """
    if not numero_ctrl:
        return False
    return bool(NRO_CTRL_PATTERN.match(numero_ctrl.strip()))


def siguiente_numero_control(ultimo: str) -> str:
    """
    Calcula el siguiente número de control SENIAT en secuencia.

    Args:
        ultimo: Último número emitido, ej. "00-00000099".

    Returns:
        Siguiente número, ej. "00-00000100".

    Raises:
        ValueError: Si el formato es incorrecto.
    """
    match = NRO_CTRL_PATTERN.match(ultimo.strip())
    if not match:
        raise ValueError(f"Número de control inválido: {ultimo!r}")
    prefijo, secuencia = match.groups()
    siguiente = int(secuencia) + 1
    return f"{prefijo}-{str(siguiente).zfill(len(secuencia))}"


# ── Validador de email venezolano (básico) ────────────────────────────────────


def validar_email(email: str) -> bool:
    """Validación básica de formato de email."""
    patron = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
    return bool(patron.match((email or "").strip()))
