"""Validadores fiscales multi-país para el puerto ``ValidadorFiscal`` (Plan 11 Ola 5)."""

from __future__ import annotations

import calendar
import re

from django.utils.translation import get_language

from .ports import ValidadorFiscal, ValidadorFiscalNoOp

# ── Reglas por país ──────────────────────────────────────────────────────────

_RE_RIF = re.compile(r"^(?:([VEJPGC])-?(\d{8})-?(\d)|([VEJPGC])-?(\d{7})-(\d))$", re.IGNORECASE)
_VE_STRICT_RE = _RE_RIF
_VE_BASE_8_RE = re.compile(r"^([VEJPGC])-?(\d{8})$", re.IGNORECASE)
_VE_FLEX_RE = re.compile(
    r"^(?:([VEJPGCB])-?(\d{8})(?:-?(\d))?|([VEJPGCB])-?(\d{7})-(\d))$",
    re.IGNORECASE,
)

_CO_PESOS_MOD11: tuple[int, ...] = (3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71)
_CO_NIT_RE = re.compile(r"^(\d{6,14})-?(\d)$")

_MX_RFC_RE = re.compile(r"^([A-ZÑ&]{3,4})(\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])([A-Z0-9]{3})$")

_ES_DNI_LETRAS = "TRWAGMYFPDXBNJZSQVHLCKE"
_ES_DNI_RE = re.compile(r"^(\d{8})([A-Z])$")
_ES_NIE_RE = re.compile(r"^([XYZ])(\d{7})([A-Z])$")
_ES_CIF_RE = re.compile(r"^([ABCDEFGHJNPQRSUVW])(\d{7})([0-9A-J])$")
_ES_CIF_LETRAS_CTRL = "JABCDEFGHI"

_US_EIN_RE = re.compile(r"^(\d{2})-?(\d{7})$")
_US_TIN_RE = re.compile(r"^(\d{3})-?(\d{2})-?(\d{4})$")


def _es_en(idioma: str | None = None) -> bool:
    lang = (idioma or get_language() or "es").lower()
    return lang.startswith("en")


def _limpio_basico(valor: str) -> str | None:
    if not isinstance(valor, str) or "\x00" in valor:
        return None
    limpio = valor.strip().upper()
    return limpio or None


class ValidadorFiscalVE(ValidadorFiscal):
    """Validador fiscal para Venezuela (RIF)."""

    pais_codigo: str = "VE"

    def etiqueta(self) -> str:
        return "RIF"

    def validar(
        self,
        valor: str,
        *,
        estricto: bool = True,
        verificar_modulo11: bool = False,
    ) -> bool:
        limpio = _limpio_basico(valor)
        if not limpio:
            return False
        limpio_sin_espacios = limpio.replace(" ", "")
        if verificar_modulo11:
            from apps.localizacion_ve.validators import verificar_digito_rif

            return verificar_digito_rif(limpio_sin_espacios)
        patron = _VE_STRICT_RE if estricto else _VE_FLEX_RE
        return bool(patron.fullmatch(limpio_sin_espacios))

    def validar_estricto(self, valor: str) -> bool:
        """Valida formato y dígito verificador oficial SENIAT Módulo 11."""
        return self.validar(valor, estricto=True, verificar_modulo11=True)

    def normalizar(
        self,
        valor: str,
        *,
        estricto: bool = True,
        autocompletar: bool | None = None,
        verificar_modulo11: bool = False,
    ) -> str:
        limpio = _limpio_basico(valor)
        if not limpio:
            raise ValueError(self.mensaje_error())
        limpio_sin_espacios = limpio.replace(" ", "")

        debe_autocompletar = estricto if autocompletar is None else autocompletar
        if debe_autocompletar:
            m_base = _VE_BASE_8_RE.fullmatch(limpio_sin_espacios)
            if m_base:
                from apps.localizacion_ve.validators import calcular_digito_rif

                tipo_b, cuerpo_b = m_base.group(1).upper(), m_base.group(2)
                dv_calc = calcular_digito_rif(f"{tipo_b}{cuerpo_b}")
                return f"{tipo_b}-{cuerpo_b}-{dv_calc}"

        patron = _VE_STRICT_RE if estricto else _VE_FLEX_RE
        match = patron.fullmatch(limpio_sin_espacios)
        if not match:
            raise ValueError(self.mensaje_error())

        if match.group(1) is not None:
            tipo, cuerpo, dv = match.group(1), match.group(2).zfill(8), match.group(3)
        else:
            tipo, cuerpo, dv = match.group(4), match.group(5).zfill(8), match.group(6)

        if dv is not None:
            normalizado = f"{tipo.upper()}-{cuerpo}-{dv}"
            if verificar_modulo11 and not self.validar_estricto(normalizado):
                raise ValueError(self.mensaje_error())
            return normalizado
        return f"{tipo.upper()}-{cuerpo}"

    def mensaje_error(self, idioma: str | None = None) -> str:
        if _es_en(idioma):
            return "Invalid RIF: use V/J/E/G/P/C + 8 digits + check digit (e.g. J-00002967-9)."
        return "RIF inválido: use V/J/E/G/P/C seguido de 8 dígitos y dígito verificador (ej. J-00002967-9)."


class ValidadorFiscalCO(ValidadorFiscal):
    """Validador fiscal para Colombia (NIT con dígito verificador módulo 11 DIAN)."""

    pais_codigo: str = "CO"

    def etiqueta(self) -> str:
        return "NIT"

    @staticmethod
    def _calcular_dv(base: str) -> int:
        suma = sum(int(ch) * _CO_PESOS_MOD11[idx] for idx, ch in enumerate(reversed(base)))
        residuo = suma % 11
        return residuo if residuo in (0, 1) else 11 - residuo

    def _parsear(self, valor: str) -> tuple[str, str] | None:
        limpio = _limpio_basico(valor)
        if not limpio:
            return None
        compacto = limpio.replace(".", "").replace(" ", "")
        match = _CO_NIT_RE.fullmatch(compacto)
        if not match:
            return None
        base, dv = match.groups()
        if set(base) == {"0"} or int(dv) != self._calcular_dv(base):
            return None
        return base, dv

    def validar(self, valor: str, *, estricto: bool = True) -> bool:
        return self._parsear(valor) is not None

    def normalizar(self, valor: str, *, estricto: bool = True) -> str:
        parsed = self._parsear(valor)
        if not parsed:
            raise ValueError(self.mensaje_error())
        base, dv = parsed
        return f"{base}-{dv}"

    def mensaje_error(self, idioma: str | None = None) -> str:
        if _es_en(idioma):
            return "Invalid NIT: enter valid digits and modulo-11 check digit (e.g. 899999068-1)."
        return "NIT inválido: ingrese dígitos válidos y dígito verificador módulo 11 (ej. 899999068-1)."


class ValidadorFiscalMX(ValidadorFiscal):
    """Validador fiscal para México (RFC Persona Moral 12 chars / Física 13 chars)."""

    pais_codigo: str = "MX"

    def etiqueta(self) -> str:
        return "RFC"

    def _parsear(self, valor: str) -> str | None:
        limpio = _limpio_basico(valor)
        if not limpio:
            return None
        compacto = limpio.replace("-", "").replace(" ", "")
        match = _MX_RFC_RE.fullmatch(compacto)
        if not match:
            return None
        _pref, yy, mm, dd, _homoclave = match.groups()
        anio = 2000 + int(yy)
        max_dia = calendar.monthrange(anio if int(mm) != 2 else 2024, int(mm))[1]
        if int(dd) > max_dia:
            return None
        return compacto

    def validar(self, valor: str, *, estricto: bool = True) -> bool:
        return self._parsear(valor) is not None

    def normalizar(self, valor: str, *, estricto: bool = True) -> str:
        compacto = self._parsear(valor)
        if not compacto:
            raise ValueError(self.mensaje_error())
        return compacto

    def mensaje_error(self, idioma: str | None = None) -> str:
        if _es_en(idioma):
            return "Invalid RFC: must be 12 (legal entity) or 13 (individual) characters (e.g. XAXX010101000)."
        return "RFC inválido: debe tener 12 (persona moral) o 13 (persona física) caracteres (ej. XAXX010101000)."


class ValidadorFiscalES(ValidadorFiscal):
    """Validador fiscal para España (NIF / NIE / CIF)."""

    pais_codigo: str = "ES"

    def etiqueta(self) -> str:
        return "NIF/CIF"

    @staticmethod
    def _validar_cif(letra: str, digitos: str, ctrl: str) -> bool:
        pares = sum(int(digitos[i]) for i in (1, 3, 5))
        impares = 0
        for i in (0, 2, 4, 6):
            doble = int(digitos[i]) * 2
            impares += (doble // 10) + (doble % 10)
        unidad = (pares + impares) % 10
        dig_ctrl = (10 - unidad) % 10
        letra_ctrl = _ES_CIF_LETRAS_CTRL[dig_ctrl]
        if letra in "ABEH":
            return ctrl == str(dig_ctrl)
        if letra in "NPQRSW":
            return ctrl == letra_ctrl
        return ctrl in (str(dig_ctrl), letra_ctrl)

    def _parsear(self, valor: str) -> str | None:
        limpio = _limpio_basico(valor)
        if not limpio:
            return None
        compacto = limpio.replace("-", "").replace(" ", "")
        m_dni = _ES_DNI_RE.fullmatch(compacto)
        if m_dni:
            num, letra = m_dni.groups()
            return compacto if _ES_DNI_LETRAS[int(num) % 23] == letra else None
        m_nie = _ES_NIE_RE.fullmatch(compacto)
        if m_nie:
            pref, num, letra = m_nie.groups()
            mapa = {"X": "0", "Y": "1", "Z": "2"}[pref]
            return compacto if _ES_DNI_LETRAS[int(mapa + num) % 23] == letra else None
        m_cif = _ES_CIF_RE.fullmatch(compacto)
        if m_cif:
            letra, digitos, ctrl = m_cif.groups()
            return compacto if self._validar_cif(letra, digitos, ctrl) else None
        return None

    def validar(self, valor: str, *, estricto: bool = True) -> bool:
        return self._parsear(valor) is not None

    def normalizar(self, valor: str, *, estricto: bool = True) -> str:
        compacto = self._parsear(valor)
        if not compacto:
            raise ValueError(self.mensaje_error())
        return compacto

    def mensaje_error(self, idioma: str | None = None) -> str:
        if _es_en(idioma):
            return "Invalid NIF/NIE/CIF: check the format and control digit (e.g. A58818501)."
        return "NIF/NIE/CIF inválido: verifique el formato y el dígito de control (ej. A58818501)."


class ValidadorFiscalUS(ValidadorFiscal):
    """Validador fiscal para Estados Unidos (EIN / TIN)."""

    pais_codigo: str = "US"

    def etiqueta(self) -> str:
        return "EIN/Tax ID"

    def _parsear(self, valor: str) -> str | None:
        limpio = _limpio_basico(valor)
        if not limpio:
            return None
        m_ein = _US_EIN_RE.fullmatch(limpio)
        if m_ein:
            pref, resto = m_ein.groups()
            if pref == "00" or resto == "0000000":
                return None
            return f"{pref}-{resto}"
        m_tin = _US_TIN_RE.fullmatch(limpio)
        if m_tin:
            g1, g2, g3 = m_tin.groups()
            if g1 in ("000", "666") or g1.startswith("9") or g2 == "00" or g3 == "0000":
                return None
            return f"{g1}-{g2}-{g3}"
        return None

    def validar(self, valor: str, *, estricto: bool = True) -> bool:
        return self._parsear(valor) is not None

    def normalizar(self, valor: str, *, estricto: bool = True) -> str:
        normalizado = self._parsear(valor)
        if not normalizado:
            raise ValueError(self.mensaje_error())
        return normalizado

    def mensaje_error(self, idioma: str | None = None) -> str:
        if _es_en(idioma):
            return "Invalid EIN/Tax ID: use XX-XXXXXXX or XXX-XX-XXXX format (e.g. 12-3456789)."
        return "EIN/Tax ID inválido: use formato XX-XXXXXXX o XXX-XX-XXXX (ej. 12-3456789)."


ValidadorFiscalGeneric = ValidadorFiscalNoOp

VALIDADORES_FISCALES: dict[str, ValidadorFiscal] = {
    "VE": ValidadorFiscalVE(),
    "CO": ValidadorFiscalCO(),
    "MX": ValidadorFiscalMX(),
    "ES": ValidadorFiscalES(),
    "US": ValidadorFiscalUS(),
    "GEN": ValidadorFiscalGeneric(),
    "GENERIC": ValidadorFiscalGeneric(),
}
