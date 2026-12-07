"""
Puertos de localización (ADR-007).

El núcleo es agnóstico de país y solo conoce estas interfaces abstractas. Cada
localización (ej. ``localizacion_ve``) implementa los puertos que provee y los
registra vía ``registry.register``. El núcleo obtiene la implementación con
``services.get_localizacion(empresa)``.

Seis puertos: cuatro de la capa legal (impuestos, documento legal, nómina, libro
legal) y dos de la capa de mercado (tasas, métodos de pago). Implementaciones
"no-op" sirven cuando una capa está desactivada para la empresa.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any


@dataclass(frozen=True)
class PerfilReglasNomina:
    """Parámetros legales/parafiscales de nómina por país (cero defaults VE en el núcleo)."""

    pais: str = "GEN"
    sso_empleado: Decimal = Decimal("0")
    faov_empleado: Decimal = Decimal("0")
    rpe_empleado: Decimal = Decimal("0")
    sso_patronal: Decimal = Decimal("0")
    faov_patronal: Decimal = Decimal("0")
    inces_patronal: Decimal = Decimal("0")
    rpe_patronal: Decimal = Decimal("0")
    alicuota_riesgo_laboral: Decimal = Decimal("0")
    recargo_hora_extra_diurna: Decimal = Decimal("0.50")
    recargo_hora_extra_nocturna: Decimal = Decimal("1.00")
    recargo_bono_nocturno: Decimal = Decimal("0")
    recargo_feriado: Decimal = Decimal("1.00")
    dias_utilidades_anuales: int = 0
    dias_vacaciones_base: int = 15
    dias_bono_vacacional_base: int = 0
    tasa_interes_prestaciones: Decimal = Decimal("0")
    incluir_alicuotas_salario_integral: bool = False
    es_lottt: bool = False


# ── Capa legal ─────────────────────────────────────────────────────────────


class MotorImpuestos(ABC):
    """Calcula los impuestos de una operación (IVA, IGTF, retenciones)."""

    @abstractmethod
    def calcular(self, *, subtotal: Decimal, empresa, contexto: dict | None = None) -> dict: ...


class GeneradorDocumentoLegal(ABC):
    """Emite el documento fiscal legal del país (factura, nota de crédito)."""

    @abstractmethod
    def emitir(self, *, documento, empresa) -> dict: ...


class CalculadoraNomina(ABC):
    """Conceptos y deducciones obligatorias de nómina del país."""

    def perfil_reglas(self) -> PerfilReglasNomina:
        """Devuelve el perfil de tasas/reglas laborales aplicables para el país."""
        return PerfilReglasNomina()

    @abstractmethod
    def calcular(self, *, empleado, periodo, empresa, contexto: dict | None = None) -> dict: ...


class ValidadorFiscal(ABC):
    """Valida, normaliza y etiqueta identificadores fiscales por país (Plan 11 Ola 5)."""

    pais_codigo: str = "GEN"

    @abstractmethod
    def etiqueta(self) -> str: ...

    @abstractmethod
    def validar(self, valor: str, *, estricto: bool = True) -> bool: ...

    @abstractmethod
    def normalizar(self, valor: str, *, estricto: bool = True) -> str: ...

    def mensaje_error(self, idioma: str | None = None) -> str:
        from django.utils.translation import get_language

        lang = (idioma or get_language() or "es").lower()
        if lang.startswith("en"):
            return f"Invalid {self.etiqueta()} format."
        return f"Formato de {self.etiqueta()} inválido."


class LibroLegal(ABC):
    """Libros/declaraciones para el fisco (p. ej. libros SENIAT)."""

    @abstractmethod
    def generar(self, *, empresa, periodo, tipo: str, formato: str = "txt"): ...


# ── Capa de mercado ──────────────────────────────────────────────────────────


class ProveedorTasas(ABC):
    """Obtiene tasas de cambio del mercado."""

    @abstractmethod
    def obtener_tasa(self, *, origen: str, destino: str, empresa: Any = None) -> Decimal | None: ...


class MetodosPagoLocales(ABC):
    """Métodos de pago propios del país/mercado."""

    @abstractmethod
    def listar(self, *, empresa) -> list[dict]: ...


# ── No-ops (capa desactivada) ────────────────────────────────────────────────


class MotorImpuestosNoOp(MotorImpuestos):
    """Sin impuestos: empresa sin localización legal activa."""

    def calcular(self, *, subtotal: Decimal, empresa, contexto: dict | None = None) -> dict:
        cero = Decimal("0")
        return {"iva": cero, "igtf": cero, "total_impuestos": cero}


class GeneradorDocumentoLegalNoOp(GeneradorDocumentoLegal):
    """Sin documento fiscal país-específico: respuesta neutra sin pie legal."""

    def emitir(self, *, documento, empresa) -> dict:
        cero = Decimal("0")
        if isinstance(documento, dict):
            tipo = str(documento.get("tipo_documento") or "GENERICO")
        else:
            tipo = str(getattr(documento, "tipo_documento", None) or "GENERICO")
        pais = str(getattr(empresa, "pais_codigo_iso", None) or "").strip().upper()
        return {
            "tipo_documento": tipo,
            "numero_documento": "",
            "numero_control": "",
            "fecha_emision": "",
            "moneda": "",
            "subtotal": cero,
            "iva": cero,
            "igtf": cero,
            "exento": cero,
            "total": cero,
            "requiere_pie_legal_seniat": False,
            "pais": pais,
            "noop": True,
        }


class CalculadoraNominaNoOp(CalculadoraNomina):
    """Sin reglas legales de nómina de país: cálculo salarial básico sin reglas LOTTT."""

    def calcular(self, *, empleado, periodo, empresa, contexto: dict | None = None) -> dict:
        cero = Decimal("0")
        salario_periodo = cero
        otras_asig = cero
        otras_ded = cero
        if contexto and contexto.get("salario_mensual") is not None:
            datos = dict(contexto.get("datos") or {})
            dias = int(datos.get("dias_trabajados", 30))
            salario_mensual = Decimal(str(contexto["salario_mensual"]))
            salario_periodo = (salario_mensual * Decimal(dias) / Decimal("30")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            otras_asig = Decimal(str(datos.get("otras_asignaciones", cero))).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            otras_ded = Decimal(str(datos.get("otras_deducciones", cero))).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )

        total_asignaciones = salario_periodo + otras_asig
        total_deducciones = otras_ded
        neto_pagar = max(total_asignaciones - total_deducciones, cero)
        return {
            "salario_periodo": salario_periodo,
            "monto_horas_extra_diurnas": cero,
            "monto_horas_extra_nocturnas": cero,
            "monto_bono_nocturno": cero,
            "monto_horas_feriado": cero,
            "otras_asignaciones": otras_asig,
            "total_devengado_salarial": total_asignaciones,
            "cestaticket": cero,
            "sso": cero,
            "faov": cero,
            "rpe": cero,
            "islr": cero,
            "descuento_tardanzas": cero,
            "otras_deducciones": otras_ded,
            "total_deducciones": total_deducciones,
            "total_asignaciones": total_asignaciones,
            "neto_pagar": neto_pagar,
            "provision_utilidades": cero,
            "provision_vacaciones": cero,
            "provision_bono_vacacional": cero,
            "provision_prestaciones": cero,
            "salario_integral_mensual": cero,
            "aporte_patronal_sso": cero,
            "aporte_patronal_faov": cero,
            "aporte_patronal_inces": cero,
            "aporte_patronal_rpe": cero,
            "total_aportes_patronales": cero,
            "noop": True,
        }


class LibroLegalNoOp(LibroLegal):
    """Sin libros fiscales de país: devuelve contenido vacío."""

    def generar(self, *, empresa, periodo, tipo: str, formato: str = "txt") -> str | bytes:
        if str(formato or "txt").strip().lower() == "pdf":
            return b""
        return ""


class ProveedorTasasNoOp(ProveedorTasas):
    """Sin proveedor de tasas de mercado: devuelve None."""

    def obtener_tasa(self, *, origen: str, destino: str, empresa: Any = None) -> Decimal | None:
        return None


class MetodosPagoLocalesNoOp(MetodosPagoLocales):
    """Sin métodos de pago específicos del mercado local."""

    def listar(self, *, empresa) -> list[dict]:
        return []


class ValidadorFiscalNoOp(ValidadorFiscal):
    """Validador fiscal genérico internacional cuando no hay perfil de país específico."""

    pais_codigo: str = "GEN"

    def etiqueta(self) -> str:
        return "ID Fiscal"

    def validar(self, valor: str, *, estricto: bool = True) -> bool:
        import re

        if not isinstance(valor, str) or "\x00" in valor:
            return False
        limpio = valor.strip().upper()
        if not re.fullmatch(r"[A-Z0-9-]{4,32}", limpio):
            return False
        return any(ch.isalnum() for ch in limpio)

    def normalizar(self, valor: str, *, estricto: bool = True) -> str:
        if not self.validar(valor, estricto=estricto):
            raise ValueError(self.mensaje_error())
        return valor.strip().upper()

    def mensaje_error(self, idioma: str | None = None) -> str:
        from django.utils.translation import get_language

        lang = (idioma or get_language() or "es").lower()
        if lang.startswith("en"):
            return "Invalid Tax ID: use 4 to 32 alphanumeric characters or hyphens."
        return "ID Fiscal inválido: use entre 4 y 32 caracteres alfanuméricos o guiones."
