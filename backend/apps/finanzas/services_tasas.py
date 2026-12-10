"""Sincronizador de tasas oficiales BCV (USD y EUR), contingencia Art. 9 y Fecha Valor bancaria.

Implementa:
1. Extracción de ``USD`` (``#dolar``), ``EUR`` (``#euro``) y ``Fecha Valor`` desde el portal BCV.
2. Contingencia cruzada de ``EUR`` (Art. 9 Convenio Cambiario N° 1) vía paridad internacional
   ``EUR/USD * USD_BCV`` validando toda URL saliente con ``apps.core.net_security`` (anti-SSRF).
3. Regla oficial de ``Fecha Valor`` bancaria venezolana (``apps.localizacion_ve.calendario``):
   - Cuando el BCV publica el viernes en la tarde (o víspera de feriado) la tasa con Fecha Valor
     del siguiente día hábil bancario (p. ej. lunes), o cuando se sincroniza en fin de semana /
     feriado, registra la tasa en ``fecha_tasa = fecha_valor_bcv`` **sin sobrescribir** la tasa
     vigente del viernes (``hoy``).
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from html.parser import HTMLParser
from typing import Any
from urllib.request import Request

from django.db import transaction
from django.utils import timezone

from apps.core.net_security import abrir_url_sin_redirects, validar_url_externa_segura
from apps.localizacion_ve.calendario import es_dia_habil, siguiente_dia_habil

from .cache import invalidar_cache_moneda, invalidar_cache_tasa_cambio
from .models import Moneda, TasaCambio

logger = logging.getLogger(__name__)

BCV_URL = "https://www.bcv.org.ve/"
DOLARAPI_OFICIAL_URL = "https://ve.dolarapi.com/v1/dolares/oficial"
OPEN_ER_API_USD_URL = "https://open.er-api.com/v6/latest/USD"

_Q8 = Decimal("0.00000001")

_BCV_HTML_CURRENCY_IDS: dict[str, str] = {
    "dolar": "USD",
    "euro": "EUR",
    "yuan": "CNY",
    "lira": "TRY",
    "rublo": "RUB",
}

_MESES_ES: dict[str, int] = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}

_FECHA_VALOR_TEXT_RE = re.compile(
    r"Fecha\s+Valor\s*:?\s*(?:[A-Za-záéíóúÁÉÍÓÚñÑ]+,?\s+)?"
    r"(\d{1,2})\s+(?:de\s+)?([A-Za-záéíóúÁÉÍÓÚ]+)\s+(?:de\s+)?(\d{4})",
    re.IGNORECASE,
)
_FECHA_VALOR_SLASH_RE = re.compile(
    r"Fecha\s+Valor\s*:?\s*(\d{1,2})[/-](\d{1,2})[/-](\d{4})",
    re.IGNORECASE,
)


class SincronizacionBCVError(ValueError):
    """Error controlado al sincronizar tasas oficiales del BCV."""


def _parsear_decimal_bcv(texto: str) -> Decimal | None:
    """Convierte formato numérico BCV (``48,52340000`` o ``1.234,56``) a ``Decimal``."""
    raw = str(texto or "").strip()
    if not raw:
        return None
    limpio = re.sub(r"[^\d.,]", "", raw)
    if not limpio:
        return None
    if "," in limpio and "." in limpio:
        if limpio.rfind(",") > limpio.rfind("."):
            limpio = limpio.replace(".", "").replace(",", ".")
        else:
            limpio = limpio.replace(",", "")
    elif "," in limpio:
        limpio = limpio.replace(",", ".")
    try:
        val = Decimal(limpio)
    except (InvalidOperation, ValueError):
        return None
    if val <= Decimal("0"):
        return None
    return val.quantize(_Q8, rounding=ROUND_HALF_UP)


class _BCVHTMLParser(HTMLParser):
    """Parser HTML seguro (stdlib) para bloques de divisas y Fecha Valor del BCV."""

    def __init__(self) -> None:
        super().__init__()
        self.tasas_raw: dict[str, str] = {}
        self.fecha_valor_iso: str | None = None
        self._stack: list[tuple[str, str | None]] = []
        self._active_currency: str | None = None
        self._in_strong: bool = False
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        elem_id = attr_map.get("id", "").strip().lower()
        curr_here = _BCV_HTML_CURRENCY_IDS.get(elem_id)
        if curr_here is not None:
            self._active_currency = curr_here
        self._stack.append((tag.lower(), curr_here))

        if tag.lower() == "strong" and self._active_currency is not None:
            self._in_strong = True
            self._buffer = []

        clases = attr_map.get("class", "")
        content_val = attr_map.get("content", "").strip()
        if "date-display-single" in clases and len(content_val) >= 10 and self.fecha_valor_iso is None:
            self.fecha_valor_iso = content_val[:10]

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l == "strong" and self._in_strong:
            self._in_strong = False
            if self._active_currency and self._active_currency not in self.tasas_raw:
                texto = "".join(self._buffer).strip()
                if texto:
                    self.tasas_raw[self._active_currency] = texto
            self._buffer = []

        while self._stack:
            popped_tag, popped_curr = self._stack.pop()
            if popped_curr is not None and popped_curr == self._active_currency:
                # Restaurar si había otro contenedor activo externo (raro, pero seguro)
                self._active_currency = next(
                    (c for _, c in reversed(self._stack) if c is not None),
                    None,
                )
            if popped_tag == tag_l:
                break

    def handle_data(self, data: str) -> None:
        if self._in_strong and self._active_currency is not None:
            self._buffer.append(data)


def _extraer_fecha_valor_texto(html_text: str) -> date | None:
    plano = re.sub(r"<[^>]+>", " ", html_text)
    plano = re.sub(r"\s+", " ", plano)
    m_txt = _FECHA_VALOR_TEXT_RE.search(plano)
    if m_txt:
        dia_s, mes_s, anio_s = m_txt.group(1), m_txt.group(2).lower(), m_txt.group(3)
        mes_num = _MESES_ES.get(mes_s)
        if mes_num is not None:
            try:
                return date(int(anio_s), mes_num, int(dia_s))
            except ValueError:
                pass
    m_slash = _FECHA_VALOR_SLASH_RE.search(plano)
    if m_slash:
        try:
            return date(int(m_slash.group(3)), int(m_slash.group(2)), int(m_slash.group(1)))
        except ValueError:
            pass
    return None


def extraer_tasas_y_fecha_valor_html_bcv(html_text: str) -> dict[str, Any]:
    """Extrae ``tasas`` (``USD``, ``EUR``, etc.) y ``fecha_valor`` del HTML oficial del BCV."""
    if not isinstance(html_text, str) or not html_text.strip():
        return {"tasas": {}, "fecha_valor": None}

    parser = _BCVHTMLParser()
    parser.feed(html_text)

    tasas: dict[str, Decimal] = {}
    for codigo, raw_val in parser.tasas_raw.items():
        dec = _parsear_decimal_bcv(raw_val)
        if dec is not None:
            tasas[codigo] = dec

    fecha_valor: date | None = None
    if parser.fecha_valor_iso:
        try:
            fecha_valor = date.fromisoformat(parser.fecha_valor_iso)
        except ValueError:
            fecha_valor = None

    if fecha_valor is None:
        fecha_valor = _extraer_fecha_valor_texto(html_text)

    return {
        "tasas": tasas,
        "fecha_valor": fecha_valor,
    }


def resolver_fecha_valor_bcv(
    fecha_sync: date,
    fecha_valor_publicada: date | None = None,
) -> date:
    """Calcula la fecha valor efectiva de la tasa BCV según calendario bancario VE.

    - Si el BCV informa explícitamente ``fecha_valor_publicada``:
      usa esa fecha (o el siguiente día hábil si cae en fin de semana/feriado).
    - Si no se informa ``fecha_valor_publicada`` y ``fecha_sync`` cae en sábado,
      domingo o feriado nacional venezolano, proyecta al siguiente día hábil.
    """
    if fecha_valor_publicada is not None:
        if not es_dia_habil(fecha_valor_publicada):
            return siguiente_dia_habil(fecha_valor_publicada)
        return fecha_valor_publicada

    if not es_dia_habil(fecha_sync):
        return siguiente_dia_habil(fecha_sync)
    return fecha_sync


def _http_get_text(url: str, *, timeout: int = 12) -> str:
    """Realiza GET HTTPS validado contra SSRF y sin redirecciones automáticas."""
    url_segura = validar_url_externa_segura(url, require_https=True)
    req = Request(
        url_segura,
        headers={
            "User-Agent": "OmniERP-BCVSync/1.0",
            "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
        },
    )
    with abrir_url_sin_redirects(req, timeout=timeout) as resp:
        raw_bytes: bytes = resp.read(2 * 1024 * 1024)
    return raw_bytes.decode("utf-8", errors="replace")


def _http_get_json(url: str, *, timeout: int = 10) -> dict[str, Any]:
    raw_text = _http_get_text(url, timeout=timeout)
    parsed = json.loads(raw_text)
    if not isinstance(parsed, dict):
        raise SincronizacionBCVError("Respuesta JSON externa inválida.")
    return parsed


def calcular_eur_contingencia_art9(
    tasa_usd_ves: Decimal,
    *,
    par_eur_usd: Decimal | None = None,
    fetcher_json: Callable[[str], dict[str, Any]] | None = None,
) -> Decimal:
    """Calcula ``EUR/VES`` por paridad cruzada Art. 9 Convenio Cambiario N° 1.

    Si se provee ``par_eur_usd`` (cuántos USD vale 1 EUR, ej. ``1.0850``),
    calcula ``EUR_VES = tasa_usd_ves * par_eur_usd``.
    En caso contrario, consulta ``https://open.er-api.com/v6/latest/USD``
    (donde ``rates["EUR"]`` expresa cuántos EUR equivalen a 1 USD, por lo que
    ``EUR_VES = tasa_usd_ves / rates["EUR"]``).
    """
    usd_dec = Decimal(str(tasa_usd_ves))
    if usd_dec <= Decimal("0"):
        raise SincronizacionBCVError("La tasa USD BCV debe ser mayor a cero para calcular paridad EUR.")

    if par_eur_usd is not None:
        factor = Decimal(str(par_eur_usd))
        if factor <= Decimal("0"):
            raise SincronizacionBCVError("El par EUR/USD debe ser mayor a cero.")
        return (usd_dec * factor).quantize(_Q8, rounding=ROUND_HALF_UP)

    getter = fetcher_json or (lambda u: _http_get_json(u, timeout=10))
    validar_url_externa_segura(OPEN_ER_API_USD_URL, require_https=True)
    data = getter(OPEN_ER_API_USD_URL)
    rates = data.get("rates") if isinstance(data, dict) else None
    if not isinstance(rates, dict) or rates.get("EUR") is None:
        raise SincronizacionBCVError("No se obtuvo la relación EUR desde el proveedor de paridad internacional.")

    try:
        eur_por_usd = Decimal(str(rates["EUR"]))
    except (InvalidOperation, ValueError) as exc:
        raise SincronizacionBCVError("Relación EUR/USD inválida en respuesta externa.") from exc

    if eur_por_usd <= Decimal("0"):
        raise SincronizacionBCVError("Relación EUR/USD debe ser mayor a cero.")

    return (usd_dec / eur_por_usd).quantize(_Q8, rounding=ROUND_HALF_UP)


def _asegurar_moneda_global(codigo_iso: str, nombre: str, simbolo: str) -> Moneda:
    moneda = (
        Moneda.objects.filter(codigo_iso=codigo_iso, empresa__isnull=True).first()
        or Moneda.objects.filter(codigo_iso=codigo_iso, es_generica=True).first()
        or Moneda.objects.filter(codigo_iso=codigo_iso, es_publica=True).first()
    )
    if moneda is not None:
        return moneda
    moneda = Moneda.objects.create(
        empresa=None,
        codigo_iso=codigo_iso,
        nombre=nombre,
        simbolo=simbolo,
        decimales=2,
        tipo_moneda="fiat",
        activo=True,
        es_generica=True,
        es_publica=True,
    )
    invalidar_cache_moneda(es_global=True)
    return moneda


def _upsert_tasa_global_bcv(
    *,
    moneda_origen: Moneda,
    moneda_destino: Moneda,
    valor_tasa: Decimal,
    fecha_valor: date,
    fuente: str,
    fecha_sync: date,
    usuario: Any = None,
) -> TasaCambio:
    valor_q = Decimal(str(valor_tasa)).quantize(_Q8, rounding=ROUND_HALF_UP)
    existente = (
        TasaCambio.objects.select_for_update()
        .filter(
            id_empresa__isnull=True,
            id_moneda_origen=moneda_origen,
            id_moneda_destino=moneda_destino,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=fecha_valor,
        )
        .order_by("-fecha_creacion")
        .first()
    )
    meta_json = {
        "fuente": fuente,
        "fecha_sincronizacion": fecha_sync.isoformat(),
        "fecha_valor_bcv": fecha_valor.isoformat(),
        "es_fecha_valor_futura": fecha_valor > fecha_sync,
    }
    user_obj = usuario if getattr(usuario, "is_authenticated", False) else None

    if existente is not None:
        existente.valor_tasa = valor_q
        existente.referencia_externa = f"BCV-{moneda_origen.codigo_iso}-{fecha_valor.isoformat()}"
        existente.documento_json = {**(existente.documento_json or {}), **meta_json}
        if user_obj is not None:
            existente.id_usuario_registro = user_obj
        existente.save(
            update_fields=[
                "valor_tasa",
                "referencia_externa",
                "documento_json",
                "id_usuario_registro",
            ]
        )
        return existente

    return TasaCambio.objects.create(
        id_empresa=None,
        id_moneda_origen=moneda_origen,
        id_moneda_destino=moneda_destino,
        tipo_tasa="OFICIAL_BCV",
        valor_tasa=valor_q,
        fecha_tasa=fecha_valor,
        id_usuario_registro=user_obj,
        referencia_externa=f"BCV-{moneda_origen.codigo_iso}-{fecha_valor.isoformat()}",
        documento_json=meta_json,
    )


@transaction.atomic
def sincronizar_tasas_bcv(
    *,
    fecha_sync: date | None = None,
    html_bcv_override: str | None = None,
    tasa_usd_override: Decimal | None = None,
    tasa_eur_override: Decimal | None = None,
    fecha_valor_override: date | None = None,
    par_eur_usd_override: Decimal | None = None,
    usuario: Any = None,
    fetcher_html: Callable[[str], str] | None = None,
    fetcher_json: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Sincroniza ``USD`` y ``EUR`` oficiales BCV respetando ``Fecha Valor`` y fallback Art. 9.

    Nunca sobrescribe la tasa vigente de ``fecha_sync`` cuando la ``Fecha Valor`` publicada
    o calculada corresponde a un día hábil posterior (ej. viernes tarde -> lunes).
    """
    fecha_operacion = fecha_sync or timezone.localdate()

    html_rates: dict[str, Decimal] = {}
    fecha_valor_html: date | None = None

    if html_bcv_override is not None:
        parsed_html = extraer_tasas_y_fecha_valor_html_bcv(html_bcv_override)
        html_rates = parsed_html["tasas"]
        fecha_valor_html = parsed_html["fecha_valor"]
    elif tasa_usd_override is None or tasa_eur_override is None:
        html_getter = fetcher_html or (lambda u: _http_get_text(u, timeout=12))
        try:
            validar_url_externa_segura(BCV_URL, require_https=True)
            raw_html = html_getter(BCV_URL)
            parsed_html = extraer_tasas_y_fecha_valor_html_bcv(raw_html)
            html_rates = parsed_html["tasas"]
            fecha_valor_html = parsed_html["fecha_valor"]
        except Exception as exc:
            logger.warning("Portal BCV no accesible directamente; activando contingencia: %s", exc)

    tasa_usd: Decimal | None = None
    fuente_usd = "BCV_HTML"
    if tasa_usd_override is not None:
        tasa_usd = Decimal(str(tasa_usd_override)).quantize(_Q8, rounding=ROUND_HALF_UP)
        fuente_usd = "MANUAL_OVERRIDE"
    elif "USD" in html_rates:
        tasa_usd = html_rates["USD"]
        fuente_usd = "BCV_HTML"
    else:
        json_getter = fetcher_json or (lambda u: _http_get_json(u, timeout=10))
        try:
            validar_url_externa_segura(DOLARAPI_OFICIAL_URL, require_https=True)
            data_usd = json_getter(DOLARAPI_OFICIAL_URL)
            prom = data_usd.get("promedio") if isinstance(data_usd, dict) else None
            if prom is not None:
                cand = Decimal(str(prom)).quantize(_Q8, rounding=ROUND_HALF_UP)
                if cand > Decimal("0"):
                    tasa_usd = cand
                    fuente_usd = "DOLARAPI_OFICIAL"
        except Exception as exc:
            logger.warning("Respaldo DolarAPI para USD no disponible: %s", exc)

    if tasa_usd is None or tasa_usd <= Decimal("0"):
        raise SincronizacionBCVError(
            "No fue posible obtener la tasa oficial USD del BCV ni de la fuente de contingencia."
        )

    tasa_eur: Decimal | None = None
    fuente_eur = "BCV_HTML"
    if tasa_eur_override is not None:
        tasa_eur = Decimal(str(tasa_eur_override)).quantize(_Q8, rounding=ROUND_HALF_UP)
        fuente_eur = "MANUAL_OVERRIDE"
    elif "EUR" in html_rates:
        tasa_eur = html_rates["EUR"]
        fuente_eur = "BCV_HTML"
    else:
        tasa_eur = calcular_eur_contingencia_art9(
            tasa_usd,
            par_eur_usd=par_eur_usd_override,
            fetcher_json=fetcher_json,
        )
        fuente_eur = "CONTINGENCIA_ART9_CRUZADA"

    if tasa_eur <= Decimal("0"):
        raise SincronizacionBCVError("La tasa oficial EUR calculada debe ser mayor a cero.")

    fecha_valor_efectiva = resolver_fecha_valor_bcv(
        fecha_operacion,
        fecha_valor_override if fecha_valor_override is not None else fecha_valor_html,
    )

    moneda_ves = _asegurar_moneda_global("VES", "Bolívar Soberano", "Bs.")
    moneda_usd = _asegurar_moneda_global("USD", "Dólar Estadounidense", "$")
    moneda_eur = _asegurar_moneda_global("EUR", "Euro", "€")

    tasa_usd_existente_hoy = False
    if fecha_valor_efectiva > fecha_operacion:
        tasa_usd_existente_hoy = TasaCambio.objects.filter(
            id_empresa__isnull=True,
            id_moneda_origen=moneda_usd,
            id_moneda_destino=moneda_ves,
            tipo_tasa="OFICIAL_BCV",
            fecha_tasa=fecha_operacion,
        ).exists()

    reg_usd = _upsert_tasa_global_bcv(
        moneda_origen=moneda_usd,
        moneda_destino=moneda_ves,
        valor_tasa=tasa_usd,
        fecha_valor=fecha_valor_efectiva,
        fuente=fuente_usd,
        fecha_sync=fecha_operacion,
        usuario=usuario,
    )
    reg_eur = _upsert_tasa_global_bcv(
        moneda_origen=moneda_eur,
        moneda_destino=moneda_ves,
        valor_tasa=tasa_eur,
        fecha_valor=fecha_valor_efectiva,
        fuente=fuente_eur,
        fecha_sync=fecha_operacion,
        usuario=usuario,
    )

    invalidar_cache_tasa_cambio(empresa_id=None)

    return {
        "fecha_sincronizacion": fecha_operacion,
        "fecha_valor_efectiva": fecha_valor_efectiva,
        "es_fecha_valor_futura": fecha_valor_efectiva > fecha_operacion,
        "preservo_tasa_vigente_hoy": tasa_usd_existente_hoy,
        "usd": reg_usd.valor_tasa,
        "eur": reg_eur.valor_tasa,
        "fuente_usd": fuente_usd,
        "fuente_eur": fuente_eur,
        "tasa_usd_id": reg_usd.id_tasa_cambio,
        "tasa_eur_id": reg_eur.id_tasa_cambio,
    }
