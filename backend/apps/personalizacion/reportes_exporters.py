"""
Cuatro Exportadores Binarios Universales + Portabilidad JSON (Plan 12 Ola D).

Formatos soportados desde el resultado declarativo de ``ejecutar_reporte_declarativo``:
  1. ``XLSX`` — Excel OOXML nativo (stdlib ``zipfile``, 0 dependencias externas / 0 CVEs) con
     encabezado corporativo, ``freeze_panes``, celdas numéricas tipadas ``#,##0.00``, fechas
     ``YYYY-MM-DD``, grupos, subtotales en negrita, total general destacado, auto-ancho de
     columnas y sanitización **CWE-1236** contra Formula Injection.
  2. ``PDF``  — ReportLab con orientación automática (``PORTRAIT`` <= 7 columnas, ``LANDSCAPE`` > 7
     columnas o según ``orientacion_pdf``), membrete corporativo, ``repeatRows=1``, filas de
     grupo, subtotales, total general, numeración de páginas y escape ``xml.sax.saxutils.escape``.
  3. ``CSV``  — ``UTF-8 con BOM`` (``\\ufeff``) + sanitización **CWE-1236** + fila de totales.
  4. ``XML``  — ``UTF-8`` vía ``xml.etree.ElementTree`` con etiquetas ASCII ``[a-z0-9_]+`` en
     estructura ``<Reporte><Parametros/><Filas/><Totales/></Reporte>``.
"""

from __future__ import annotations

import csv
from decimal import Decimal, InvalidOperation
import io
import re
import unicodedata
from typing import Any
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_escape
import zipfile

from django.utils.text import slugify

from .reportes_engine import (
    ReporteDefinicionInvalidaError,
    validar_definicion_reporte,
    verificar_permisos_ejecucion_reporte,
)

MIMETYPES_REPORTE: dict[str, str] = {
    "XLSX": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "PDF": "application/pdf",
    "CSV": "text/csv; charset=utf-8",
    "XML": "application/xml; charset=utf-8",
}

EXTENSIONES_REPORTE: dict[str, str] = {
    "XLSX": "xlsx",
    "PDF": "pdf",
    "CSV": "csv",
    "XML": "xml",
}

_FORMULA_DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")
_PURE_SIGNED_DECIMAL_RE = re.compile(r"^-?\d+(?:\.\d+)?$")
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_XML_ILLEGAL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_ASCII_TAG_RE = re.compile(r"[^a-z0-9_]+")


def _safe_filename(nombre_base: str, extension: str = "xlsx") -> str:
    """Sanitiza nombres de archivo para ``Content-Disposition`` previniendo CRLF/header injection."""
    ext_limpia = re.sub(r"[^a-z0-9]+", "", (extension or "bin").lower()) or "bin"
    limpio = _SAFE_FILENAME_RE.sub("_", (nombre_base or "").strip()).strip("._-")
    if not limpio:
        limpio = "reporte_dinamico"
    limpio = limpio[:80]
    if limpio.lower().endswith(f".{ext_limpia}"):
        return limpio
    return f"{limpio}.{ext_limpia}"


def sanitizar_celda_formula_injection(valor: str, *, permitir_negativo_numerico: bool = False) -> str:
    """
    Mitigación **CWE-1236** (CSV / Excel Formula Injection):
    Cualquier string que comience con ``=``, ``+``, ``-``, ``@``, ``\\t``, ``\\r`` o ``\\n`` (o espacios
    seguidos de ``=``, ``+``, ``-``, ``@``) se prefija con comilla simple ``'`` para forzar modo texto.
    """
    if not valor:
        return ""
    if permitir_negativo_numerico and _PURE_SIGNED_DECIMAL_RE.fullmatch(valor):
        return valor
    if valor[0] in _FORMULA_DANGEROUS_PREFIXES:
        return f"'{valor}"
    stripped = valor.lstrip()
    if stripped and stripped[0] in ("=", "+", "-", "@"):
        return f"'{valor}"
    return valor


def _limpiar_xml_texto(valor: Any) -> str:
    if valor is None:
        return ""
    return _XML_ILLEGAL_CHARS_RE.sub("", str(valor))


def _xml_escape_ooxml(texto: Any) -> str:
    """Escapa ``&``, ``<``, ``>``, ``"`` y ``'`` tras remover caracteres de control XML ilegales."""
    return xml_escape(_limpiar_xml_texto(texto), {'"': "&quot;", "'": "&apos;"})


def _sanitizar_tag_xml_ascii(etiqueta: str, fallback: str) -> str:
    norm = unicodedata.normalize("NFKD", str(etiqueta or "")).encode("ascii", "ignore").decode("ascii").lower()
    tag = _ASCII_TAG_RE.sub("_", norm).strip("_")
    if not tag:
        tag = fallback
    if tag[0].isdigit():
        tag = f"c_{tag}"
    return tag[:64]


def _formatear_valor_humano(val: Any, tipo_formato: str) -> str:
    if val is None or val == "":
        return ""
    if isinstance(val, bool) or tipo_formato == "booleano":
        if isinstance(val, bool):
            return "Sí" if val else "No"
        low = str(val).strip().lower()
        if low in ("true", "1", "sí", "si"):
            return "Sí"
        if low in ("false", "0", "no"):
            return "No"
        return str(val)
    if tipo_formato in ("moneda", "porcentaje", "numero"):
        try:
            d = Decimal(str(val))
            if d.is_finite():
                if tipo_formato == "numero" and d == d.to_integral_value() and "." not in str(val):
                    return f"{int(d):,}"
                txt = f"{d:,.2f}"
                return f"{txt}%" if tipo_formato == "porcentaje" else txt
        except (InvalidOperation, ValueError):
            pass
    return str(val)


def _resumen_parametros_texto(resultado: dict[str, Any]) -> str:
    meta = resultado.get("metadatos") or {}
    params = meta.get("parametros_aplicados") or []
    if not params:
        return "Sin filtros dinámicos adicionales"
    return " | ".join(f"{p.get('etiqueta') or p.get('nombre')}: {p.get('valor')}" for p in params)


# ── 1. Exportador XLSX (OOXML ECMA-376 puro, tipado, estilos + CWE-1236) ─────


def _col_letter_ooxml(col_idx_base1: int) -> str:
    chars: list[str] = []
    n = col_idx_base1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        chars.append(chr(65 + rem))
    return "".join(reversed(chars))


# Mapa de índices cellXfs (s="...") en xl/styles.xml:
#   0: normal texto
#   1: normal moneda/decimal (#,##0.00)
#   2: normal entero (#,##0)
#   3: normal fecha centrada
#   4: corporativo empresa (bold 11)
#   5: título reporte (bold 14 #1B365D)
#   6: metadatos/filtros (italic 9 #555555)
#   7: cabecera tabla (bold blanco sobre #1B365D)
#   8: fila encabezado de grupo (bold #0E435B sobre #D9EDF7)
#   9: subtotal texto (bold sobre #E2EEF8)
#  10: subtotal numérico #,##0.00 (bold sobre #E2EEF8)
#  11: total general texto (bold blanco sobre #0E435B)
#  12: total general numérico #,##0.00 (bold blanco sobre #0E435B)


def _celda_ooxml(
    ref: str,
    val: Any,
    *,
    tipo_formato: str,
    estilo_fila: str,
    sanitizar_formula: bool = True,
    style_override: int | None = None,
) -> tuple[str, int]:
    """Construye el nodo ``<c ...>`` OOXML tipado y retorna ``(xml_str, ancho_estimado)``."""
    if style_override is not None:
        txt_raw = _limpiar_xml_texto(val)
        txt = sanitizar_celda_formula_injection(txt_raw) if sanitizar_formula else txt_raw
        return (
            f'<c r="{ref}" s="{style_override}" t="inlineStr"><is><t xml:space="preserve">{_xml_escape_ooxml(txt)}</t></is></c>',
            len(txt),
        )

    es_sub = estilo_fila == "subtotal"
    es_tot = estilo_fila == "total"
    es_grp = estilo_fila == "grupo"

    if es_grp:
        txt_g = sanitizar_celda_formula_injection(_limpiar_xml_texto(val))
        return (
            f'<c r="{ref}" s="8" t="inlineStr"><is><t xml:space="preserve">{_xml_escape_ooxml(txt_g)}</t></is></c>',
            len(txt_g),
        )

    if (
        val is not None
        and val != ""
        and not isinstance(val, bool)
        and tipo_formato in ("moneda", "numero", "porcentaje")
    ):
        s_val = str(val).strip()
        if _PURE_SIGNED_DECIMAL_RE.fullmatch(s_val):
            es_entero = tipo_formato == "numero" and "." not in s_val
            if es_tot:
                s_idx = 12
            elif es_sub:
                s_idx = 10
            else:
                s_idx = 2 if es_entero else 1
            return f'<c r="{ref}" s="{s_idx}" t="n"><v>{s_val}</v></c>', len(s_val) + 3

    if isinstance(val, bool) or (tipo_formato == "booleano" and val not in (None, "")):
        txt_b = _formatear_valor_humano(val, "booleano")
        s_idx = 11 if es_tot else (9 if es_sub else 3)
        return f'<c r="{ref}" s="{s_idx}" t="inlineStr"><is><t>{_xml_escape_ooxml(txt_b)}</t></is></c>', len(txt_b)

    txt_str = _limpiar_xml_texto(val)
    if sanitizar_formula:
        txt_str = sanitizar_celda_formula_injection(txt_str)

    if es_tot:
        s_idx = 11
    elif es_sub:
        s_idx = 9
    elif tipo_formato == "fecha":
        s_idx = 3
    else:
        s_idx = 0

    return (
        f'<c r="{ref}" s="{s_idx}" t="inlineStr"><is><t xml:space="preserve">{_xml_escape_ooxml(txt_str)}</t></is></c>',
        len(txt_str),
    )


def exportar_reporte_dinamico_xlsx(
    resultado: dict[str, Any],
    *,
    empresa: Any = None,
    titulo: str | None = None,
) -> bytes:
    """Genera un archivo ``.xlsx`` corporativo estilizado con subtotales, freeze_panes y CWE-1236."""
    columnas = list(resultado.get("columnas") or [])
    filas_est = list(resultado.get("filas_estructuradas") or [])
    meta = resultado.get("metadatos") or {}

    emp_nombre = (
        getattr(empresa, "nombre_comercial", None)
        or getattr(empresa, "nombre_legal", None)
        or meta.get("empresa_nombre")
        or "Omni ERP"
    )
    rep_titulo = titulo or meta.get("reporte_nombre") or "Reporte Dinámico"
    generado_en = meta.get("generado_en") or ""
    modelo_base = meta.get("modelo_base") or ""
    filtros_txt = _resumen_parametros_texto(resultado)

    num_cols = max(1, len(columnas))
    anchos_col: dict[int, int] = {ci: 14 for ci in range(1, num_cols + 1)}
    xml_rows: list[str] = []

    # Filas 1..4: Encabezado corporativo
    c1, _ = _celda_ooxml("A1", str(emp_nombre), tipo_formato="texto", estilo_fila="normal", style_override=4)
    xml_rows.append(f'<row r="1" ht="18" customHeight="1">{c1}</row>')

    c2, _ = _celda_ooxml("A2", str(rep_titulo), tipo_formato="texto", estilo_fila="normal", style_override=5)
    xml_rows.append(f'<row r="2" ht="22" customHeight="1">{c2}</row>')

    c3, _ = _celda_ooxml(
        "A3",
        f"Generado: {generado_en}  |  Fuente: {modelo_base}  |  Filas: {resultado.get('total_filas', 0)}",
        tipo_formato="texto",
        estilo_fila="normal",
        style_override=6,
    )
    xml_rows.append(f'<row r="3">{c3}</row>')

    c4, _ = _celda_ooxml(
        "A4",
        f"Parámetros: {filtros_txt}",
        tipo_formato="texto",
        estilo_fila="normal",
        style_override=6,
    )
    xml_rows.append(f'<row r="4">{c4}</row>')
    xml_rows.append('<row r="5"/>')

    # Fila 6: Cabeceras con freeze_panes
    header_row_idx = 6
    celdas_hdr: list[str] = []
    for ci, col in enumerate(columnas, start=1):
        etiqueta = str(col.get("etiqueta") or col.get("campo") or f"Col {ci}")
        c_xml, w = _celda_ooxml(
            f"{_col_letter_ooxml(ci)}{header_row_idx}",
            etiqueta,
            tipo_formato="texto",
            estilo_fila="normal",
            style_override=7,
        )
        celdas_hdr.append(c_xml)
        anchos_col[ci] = max(anchos_col.get(ci, 12), min(55, w + 5))
    xml_rows.append(f'<row r="{header_row_idx}" ht="20" customHeight="1">{"".join(celdas_hdr)}</row>')

    # Filas 7..N: Datos, grupos, subtotales y total general
    cur_row = header_row_idx + 1
    for item in filas_est:
        estilo = str(item.get("estilo") or "normal")
        valores = list(item.get("valores") or [])
        celdas_fila: list[str] = []
        for ci in range(1, num_cols + 1):
            col_def = columnas[ci - 1] if ci - 1 < len(columnas) else {"tipo_formato": "texto"}
            val = valores[ci - 1] if ci - 1 < len(valores) else ""
            t_fmt = (
                "texto"
                if (ci == 1 and estilo in ("grupo", "subtotal", "total"))
                else str(col_def.get("tipo_formato") or "texto")
            )
            c_xml, w = _celda_ooxml(
                f"{_col_letter_ooxml(ci)}{cur_row}",
                val,
                tipo_formato=t_fmt,
                estilo_fila=estilo,
            )
            celdas_fila.append(c_xml)
            if estilo != "grupo":
                anchos_col[ci] = max(anchos_col.get(ci, 12), min(55, w + 3))
        xml_rows.append(f'<row r="{cur_row}">{"".join(celdas_fila)}</row>')
        cur_row += 1

    last_col = _col_letter_ooxml(num_cols)
    last_row = max(header_row_idx, cur_row - 1)
    cols_xml = "".join(
        f'<col min="{ci}" max="{ci}" width="{anchos_col.get(ci, 16)}" customWidth="1"/>'
        for ci in range(1, num_cols + 1)
    )
    raw_sheet_title = re.sub(r"[\x00-\x1f\[\]:*?/\\]+", " ", str(rep_titulo)).strip(" '")[:31] or "Reporte"
    sheet_title = _xml_escape_ooxml(raw_sheet_title)

    worksheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<dimension ref="A1:{last_col}{last_row}"/>'
        "<sheetViews>"
        '<sheetView workbookViewId="0">'
        f'<pane ySplit="{header_row_idx}" topLeftCell="A{header_row_idx + 1}" activePane="bottomLeft" state="frozen"/>'
        "</sheetView>"
        "</sheetViews>"
        '<sheetFormatPr defaultRowHeight="16"/>'
        f"<cols>{cols_xml}</cols>"
        f"<sheetData>{''.join(xml_rows)}</sheetData>"
        "</worksheet>"
    )

    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<numFmts count="2">'
        '<numFmt numFmtId="164" formatCode="#,##0.00"/>'
        '<numFmt numFmtId="165" formatCode="#,##0"/>'
        "</numFmts>"
        '<fonts count="7">'
        '<font><sz val="10"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><color rgb="FF1F2937"/><name val="Calibri"/></font>'
        '<font><b/><sz val="14"/><color rgb="FF1B365D"/><name val="Calibri"/></font>'
        '<font><i/><sz val="9"/><color rgb="FF4B5563"/><name val="Calibri"/></font>'
        '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
        '<font><b/><sz val="10"/><color rgb="FF0E435B"/><name val="Calibri"/></font>'
        '<font><b/><sz val="10"/><color rgb="FF1B365D"/><name val="Calibri"/></font>'
        "</fonts>"
        '<fills count="6">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF1B365D"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFD9EDF7"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFE2EEF8"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF0E435B"/></patternFill></fill>'
        "</fills>"
        '<borders count="2">'
        "<border><left/><right/><top/><bottom/><diagonal/></border>"
        "<border>"
        '<left style="thin"><color rgb="FFD1D5DB"/></left>'
        '<right style="thin"><color rgb="FFD1D5DB"/></right>'
        '<top style="thin"><color rgb="FFD1D5DB"/></top>'
        '<bottom style="thin"><color rgb="FFD1D5DB"/></bottom>'
        "<diagonal/>"
        "</border>"
        "</borders>"
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="13">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/>'
        '<xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"><alignment horizontal="right"/></xf>'
        '<xf numFmtId="165" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"><alignment horizontal="right"/></xf>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"><alignment horizontal="center"/></xf>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        '<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        '<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        '<xf numFmtId="0" fontId="4" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="center" vertical="center"/></xf>'
        '<xf numFmtId="0" fontId="5" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>'
        '<xf numFmtId="0" fontId="6" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>'
        '<xf numFmtId="164" fontId="6" fillId="4" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right"/></xf>'
        '<xf numFmtId="0" fontId="4" fillId="5" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>'
        '<xf numFmtId="164" fontId="4" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1"><alignment horizontal="right"/></xf>'
        "</cellXfs>"
        "</styleSheet>"
    )

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        "</Types>"
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<sheets>"
        f'<sheet name="{sheet_title}" sheetId="1" r:id="rId1"/>'
        "</sheets>"
        "</workbook>"
    )
    workbook_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>'
        "</Relationships>"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels_xml)
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/worksheets/sheet1.xml", worksheet_xml)
    return buf.getvalue()


# ── 2. Exportador PDF (ReportLab auto-horizontal, membrete, repeatRows=1) ────


def resolver_orientacion_efectiva_pdf(num_columnas: int, orientacion_pdf: str = "AUTO") -> str:
    modo = str(orientacion_pdf or "AUTO").strip().upper()
    if modo in ("PORTRAIT", "LANDSCAPE"):
        return modo
    return "LANDSCAPE" if num_columnas > 7 else "PORTRAIT"


def exportar_reporte_dinamico_pdf(
    resultado: dict[str, Any],
    *,
    empresa: Any = None,
    titulo: str | None = None,
    orientacion_pdf: str = "AUTO",
) -> bytes:
    """Genera PDF ReportLab con orientación automática (<=7 Portrait, >7 Landscape), membrete y numeración."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    from apps.core.pdf_membrete import construir_membrete_pdf, construir_pie_pdf, resolver_color_empresa

    columnas = list(resultado.get("columnas") or [])
    filas_est = list(resultado.get("filas_estructuradas") or [])
    meta = resultado.get("metadatos") or {}
    num_cols = max(1, len(columnas))

    orientacion_efectiva = resolver_orientacion_efectiva_pdf(num_cols, orientacion_pdf)
    pagesize = landscape(A4) if orientacion_efectiva == "LANDSCAPE" else A4
    margin = 1.2 * cm

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=pagesize,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=1.4 * cm,
        bottomMargin=1.6 * cm,
        title=str(titulo or meta.get("reporte_nombre") or "Reporte Dinámico"),
    )

    styles = getSampleStyleSheet()
    color_primario = resolver_color_empresa(empresa) if empresa is not None else colors.HexColor("#1B365D")
    rep_titulo = str(titulo or meta.get("reporte_nombre") or "Reporte Dinámico")
    subtitulo = f"Generado: {meta.get('generado_en', '')}  |  {_resumen_parametros_texto(resultado)}"

    story: list[Any] = []
    if empresa is not None:
        story.extend(
            construir_membrete_pdf(
                empresa,
                styles,
                titulo_documento=rep_titulo,
                subtitulo_documento=subtitulo,
            )
        )
    else:
        t_style = ParagraphStyle("RepTitleFallback", parent=styles["Heading2"], textColor=color_primario)
        story.append(Paragraph(xml_escape(rep_titulo), t_style))
        story.append(Paragraph(xml_escape(subtitulo), styles["Normal"]))
        story.append(Spacer(1, 0.3 * cm))

    font_size = 7.5 if num_cols > 8 else 8.5
    hdr_style = ParagraphStyle(
        "OmniRepHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=font_size,
        leading=font_size + 2,
        textColor=colors.white,
        alignment=TA_CENTER,
    )
    cell_left = ParagraphStyle(
        "OmniRepLeft",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=font_size,
        leading=font_size + 2,
        alignment=TA_LEFT,
    )
    cell_right = ParagraphStyle(
        "OmniRepRight",
        parent=cell_left,
        alignment=TA_RIGHT,
    )
    cell_center = ParagraphStyle(
        "OmniRepCenter",
        parent=cell_left,
        alignment=TA_CENTER,
    )
    bold_left = ParagraphStyle("OmniRepBoldL", parent=cell_left, fontName="Helvetica-Bold")
    bold_right = ParagraphStyle("OmniRepBoldR", parent=cell_right, fontName="Helvetica-Bold")
    white_bold_left = ParagraphStyle("OmniRepWhiteL", parent=bold_left, textColor=colors.white)
    white_bold_right = ParagraphStyle("OmniRepWhiteR", parent=bold_right, textColor=colors.white)

    tabla_filas: list[list[Any]] = [
        [Paragraph(xml_escape(str(c.get("etiqueta") or c.get("campo") or "")), hdr_style) for c in columnas]
    ]
    comandos_estilo: list[tuple[Any, ...]] = [
        ("BACKGROUND", (0, 0), (-1, 0), color_primario),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]

    if not filas_est:
        tabla_filas.append(
            [Paragraph(xml_escape("Sin registros para los criterios seleccionados."), cell_center)]
            + [Paragraph("", cell_left) for _ in range(num_cols - 1)]
        )
        if num_cols > 1:
            comandos_estilo.append(("SPAN", (0, 1), (-1, 1)))
    else:
        for r_idx, item in enumerate(filas_est, start=1):
            estilo = str(item.get("estilo") or "normal")
            valores = list(item.get("valores") or [])
            if estilo == "grupo":
                texto_g = xml_escape(_limpiar_xml_texto(valores[0] if valores else ""))
                fila_p = [Paragraph(texto_g, bold_left)] + [Paragraph("", cell_left) for _ in range(num_cols - 1)]
                tabla_filas.append(fila_p)
                comandos_estilo.append(("BACKGROUND", (0, r_idx), (-1, r_idx), colors.HexColor("#D9EDF7")))
                if num_cols > 1:
                    comandos_estilo.append(("SPAN", (0, r_idx), (-1, r_idx)))
                continue

            fila_celdas: list[Any] = []
            for ci in range(num_cols):
                c_def = columnas[ci]
                t_fmt = str(c_def.get("tipo_formato") or "texto")
                raw_v = valores[ci] if ci < len(valores) else ""
                es_primera_resumen = ci == 0 and estilo in ("subtotal", "total")
                texto_celda = str(raw_v or "") if es_primera_resumen else _formatear_valor_humano(raw_v, t_fmt)
                es_num = (not es_primera_resumen) and t_fmt in ("moneda", "numero", "porcentaje")

                if estilo == "total":
                    p_st = white_bold_right if es_num else white_bold_left
                elif estilo == "subtotal":
                    p_st = bold_right if es_num else bold_left
                elif es_num:
                    p_st = cell_right
                elif t_fmt in ("fecha", "booleano"):
                    p_st = cell_center
                else:
                    p_st = cell_left

                fila_celdas.append(Paragraph(xml_escape(_limpiar_xml_texto(texto_celda)), p_st))

            tabla_filas.append(fila_celdas)
            if estilo == "subtotal":
                comandos_estilo.append(("BACKGROUND", (0, r_idx), (-1, r_idx), colors.HexColor("#E2EEF8")))
            elif estilo == "total":
                comandos_estilo.append(("BACKGROUND", (0, r_idx), (-1, r_idx), colors.HexColor("#0E435B")))

    ancho_util = pagesize[0] - 2 * margin
    pesos = [
        1.1
        if str(c.get("tipo_formato")) in ("fecha", "booleano", "numero")
        else (1.25 if c.get("tipo_formato") == "moneda" else 1.6)
        for c in columnas
    ] or [1.0]
    suma_pesos = sum(pesos) or 1.0
    col_widths = [(w / suma_pesos) * ancho_util for w in pesos]

    tabla = Table(tabla_filas, colWidths=col_widths, repeatRows=1)
    tabla.setStyle(TableStyle(comandos_estilo))
    story.append(tabla)

    if empresa is not None:
        story.extend(
            construir_pie_pdf(empresa, styles, nota_extra="Motor Declarativo de Reportes Dinámicos · Omni ERP")
        )

    def _dibujar_numero_pagina(canvas_obj, doc_obj):
        canvas_obj.saveState()
        canvas_obj.setFont("Helvetica", 8)
        canvas_obj.setFillColor(colors.HexColor("#6B7280"))
        canvas_obj.drawRightString(
            pagesize[0] - margin,
            0.8 * cm,
            f"Página {canvas_obj.getPageNumber()}",
        )
        canvas_obj.restoreState()

    doc.build(story, onFirstPage=_dibujar_numero_pagina, onLaterPages=_dibujar_numero_pagina)
    return buf.getvalue()


# ── 3. Exportador CSV (UTF-8 con BOM + Sanitización CWE-1236) ────────────────


def exportar_reporte_dinamico_csv(
    resultado: dict[str, Any],
    *,
    incluir_totales: bool = True,
) -> bytes:
    """Genera CSV en ``UTF-8 con BOM`` (``\\ufeff``) con sanitización CWE-1236 contra Formula Injection."""
    columnas = list(resultado.get("columnas") or [])
    filas_est = list(resultado.get("filas_estructuradas") or [])

    buf = io.StringIO(newline="")
    writer = csv.writer(buf, delimiter=",", quotechar='"', quoting=csv.QUOTE_MINIMAL, lineterminator="\n")

    if columnas:
        writer.writerow(
            [
                sanitizar_celda_formula_injection(_limpiar_xml_texto(c.get("etiqueta") or c.get("campo") or ""))
                for c in columnas
            ]
        )

    for item in filas_est:
        estilo = str(item.get("estilo") or "normal")
        if not incluir_totales and estilo in ("subtotal", "total"):
            continue
        valores = list(item.get("valores") or [])
        fila_csv: list[str] = []
        for ci, col in enumerate(columnas):
            val = valores[ci] if ci < len(valores) else ""
            if val is None:
                fila_csv.append("")
                continue
            if isinstance(val, bool):
                fila_csv.append("Sí" if val else "No")
                continue
            t_fmt = str(col.get("tipo_formato") or "texto")
            permitir_num = t_fmt in ("numero", "moneda", "porcentaje") and not (
                ci == 0 and estilo in ("grupo", "subtotal", "total")
            )
            fila_csv.append(
                sanitizar_celda_formula_injection(_limpiar_xml_texto(val), permitir_negativo_numerico=permitir_num)
            )
        writer.writerow(fila_csv)

    return ("\ufeff" + buf.getvalue()).encode("utf-8")


# ── 4. Exportador XML (UTF-8 con ElementTree inmune a inyección XML) ─────────


def exportar_reporte_dinamico_xml(
    resultado: dict[str, Any],
    *,
    empresa: Any = None,
) -> bytes:
    """
    Genera XML limpio en ``UTF-8`` usando ``xml.etree.ElementTree`` con etiquetas ASCII ``[a-z0-9_]+``:
    ``<Reporte ...><Parametros>...</Parametros><Filas><Fila>...</Fila></Filas><Totales>...</Totales></Reporte>``.
    """
    columnas = list(resultado.get("columnas") or [])
    filas = list(resultado.get("filas") or [])
    subtotales = list(resultado.get("subtotales") or [])
    totales = dict(resultado.get("totales_generales") or {})
    meta = resultado.get("metadatos") or {}

    emp_nombre = (
        getattr(empresa, "nombre_comercial", None)
        or getattr(empresa, "nombre_legal", None)
        or meta.get("empresa_nombre")
        or ""
    )

    root = ET.Element(
        "Reporte",
        {
            "codigo": _limpiar_xml_texto(meta.get("reporte_codigo") or "reporte"),
            "nombre": _limpiar_xml_texto(meta.get("reporte_nombre") or "Reporte Dinámico"),
            "empresa": _limpiar_xml_texto(emp_nombre),
            "generado_en": _limpiar_xml_texto(meta.get("generado_en") or ""),
            "total_filas": str(resultado.get("total_filas", len(filas))),
        },
    )

    nodo_params = ET.SubElement(root, "Parametros")
    for p in meta.get("parametros_aplicados") or []:
        p_el = ET.SubElement(
            nodo_params,
            "Parametro",
            {
                "nombre": _limpiar_xml_texto(p.get("nombre") or ""),
                "etiqueta": _limpiar_xml_texto(p.get("etiqueta") or ""),
            },
        )
        p_el.text = _limpiar_xml_texto(p.get("valor") or "")

    tags_col: list[tuple[str, str]] = []
    vistos: set[str] = set()
    for idx, col in enumerate(columnas):
        campo = str(col.get("campo") or f"campo_{idx}")
        candidato = _sanitizar_tag_xml_ascii(col.get("campo") or col.get("etiqueta") or f"campo_{idx}", f"campo_{idx}")
        while candidato in vistos:
            candidato = f"{candidato}_{idx}"
        vistos.add(candidato)
        tags_col.append((campo, candidato))

    nodo_filas = ET.SubElement(root, "Filas")
    for fila in filas:
        f_el = ET.SubElement(nodo_filas, "Fila")
        for campo, tag in tags_col:
            c_el = ET.SubElement(f_el, tag)
            val = fila.get(campo)
            if isinstance(val, bool):
                c_el.text = "true" if val else "false"
            else:
                c_el.text = _limpiar_xml_texto(val)

    if subtotales:
        nodo_subs = ET.SubElement(root, "Subtotales")
        for sub in subtotales:
            s_el = ET.SubElement(
                nodo_subs,
                "Subtotal",
                {
                    "grupo": _limpiar_xml_texto(sub.get("grupo") or ""),
                    "nivel": str(sub.get("nivel") or 1),
                },
            )
            sub_tots = sub.get("totales") or {}
            for campo, tag in tags_col:
                if campo in sub_tots:
                    t_el = ET.SubElement(s_el, tag)
                    t_el.text = _limpiar_xml_texto(sub_tots[campo])

    nodo_totales = ET.SubElement(root, "Totales")
    for campo, tag in tags_col:
        if campo in totales:
            t_el = ET.SubElement(nodo_totales, tag)
            t_el.text = _limpiar_xml_texto(totales[campo])

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def renderizar_reporte_binario(
    formato: str,
    resultado: dict[str, Any],
    *,
    empresa: Any = None,
    reporte_obj: Any = None,
) -> tuple[bytes, str, str]:
    """
    Despachador universal hacia ``XLSX``, ``PDF``, ``CSV`` o ``XML``.
    Retorna ``(contenido_bytes, mimetype, filename_seguro)``.
    """
    fmt = str(formato or "XLSX").strip().upper()
    if fmt not in MIMETYPES_REPORTE:
        raise ReporteDefinicionInvalidaError(
            f"Formato '{formato}' inválido. Formatos soportados: {sorted(MIMETYPES_REPORTE.keys())}"
        )

    meta = resultado.get("metadatos") or {}
    codigo_base = (
        getattr(reporte_obj, "codigo", None)
        or meta.get("reporte_codigo")
        or slugify(str(meta.get("reporte_nombre") or "reporte"))
        or "reporte"
    )
    orientacion = getattr(reporte_obj, "orientacion_pdf", "AUTO") if reporte_obj is not None else "AUTO"
    titulo = getattr(reporte_obj, "nombre", None) or meta.get("reporte_nombre") or "Reporte Dinámico"

    if fmt == "XLSX":
        contenido = exportar_reporte_dinamico_xlsx(resultado, empresa=empresa, titulo=titulo)
    elif fmt == "PDF":
        contenido = exportar_reporte_dinamico_pdf(
            resultado,
            empresa=empresa,
            titulo=titulo,
            orientacion_pdf=orientacion,
        )
    elif fmt == "CSV":
        contenido = exportar_reporte_dinamico_csv(resultado)
    else:
        contenido = exportar_reporte_dinamico_xml(resultado, empresa=empresa)

    fecha_corta = str(meta.get("generado_en") or "")[:10].replace("-", "") or "hoy"
    filename = _safe_filename(f"{codigo_base}_{fecha_corta}", EXTENSIONES_REPORTE[fmt])
    return contenido, MIMETYPES_REPORTE[fmt], filename


# ── 5. Portabilidad JSON (Exportar / Importar Definición sin UUIDs de Tenant) ─


def exportar_definicion_portable(reporte: Any) -> dict[str, Any]:
    """Serializa un ``ReporteDinamico`` como documento JSON portable sin UUIDs internos de otro tenant."""
    return {
        "schema_version": "1.0",
        "tipo": "omni_erp_reporte_dinamico",
        "codigo": reporte.codigo,
        "nombre": reporte.nombre,
        "descripcion": reporte.descripcion or "",
        "categoria": reporte.categoria,
        "modelo_base": reporte.modelo_base,
        "formato_defecto": reporte.formato_defecto,
        "orientacion_pdf": reporte.orientacion_pdf,
        "definicion_json": validar_definicion_reporte(reporte.modelo_base, reporte.definicion_json or {}),
    }


def importar_definicion_portable(
    empresa: Any,
    payload: dict[str, Any],
    *,
    usuario: Any = None,
    sobrescribir: bool = False,
):
    """
    Valida contra la whitelist del motor e importa una definición JSON portable en ``empresa``
    ignorando cualquier UUID externo (``id_reporte``, ``id_empresa``, ``creado_por``).
    """
    from apps.core import rls  # noqa: PLC0415

    from .models import ReporteDinamico  # noqa: PLC0415

    if not isinstance(payload, dict):
        raise ReporteDefinicionInvalidaError("El documento de importación debe ser un objeto JSON.")

    raw_definicion = payload.get("definicion")
    definicion_doc: dict[str, Any] = raw_definicion if isinstance(raw_definicion, dict) else payload
    modelo_base = str(definicion_doc.get("modelo_base") or "").strip()
    verificar_permisos_ejecucion_reporte(empresa, modelo_base, usuario=usuario)

    raw_def_json = definicion_doc.get("definicion_json")
    if not isinstance(raw_def_json, dict):
        raise ReporteDefinicionInvalidaError("El JSON importado debe incluir un objeto 'definicion_json'.")
    definicion_validada = validar_definicion_reporte(modelo_base, raw_def_json)

    nombre = str(definicion_doc.get("nombre") or "").strip()[:160]
    if not nombre or "\x00" in nombre:
        raise ReporteDefinicionInvalidaError("El JSON importado debe incluir un 'nombre' válido.")

    raw_codigo = str(definicion_doc.get("codigo") or slugify(nombre) or "reporte_importado").strip().lower()
    codigo = re.sub(r"[^a-z0-9_-]+", "_", raw_codigo).strip("_-")[:80] or "reporte_importado"

    categorias_validas = {c for c, _ in ReporteDinamico.CATEGORIA_CHOICES}
    categoria = str(definicion_doc.get("categoria") or "GENERAL").strip().upper()
    if categoria not in categorias_validas:
        categoria = "GENERAL"

    formatos_validos = {c for c, _ in ReporteDinamico.FORMATO_CHOICES}
    formato_defecto = str(definicion_doc.get("formato_defecto") or "XLSX").strip().upper()
    if formato_defecto not in formatos_validos:
        formato_defecto = "XLSX"

    orientaciones_validas = {c for c, _ in ReporteDinamico.ORIENTACION_PDF_CHOICES}
    orientacion_pdf = str(definicion_doc.get("orientacion_pdf") or "AUTO").strip().upper()
    if orientacion_pdf not in orientaciones_validas:
        orientacion_pdf = "AUTO"

    descripcion = str(definicion_doc.get("descripcion") or "")
    if "\x00" in descripcion:
        raise ReporteDefinicionInvalidaError("La descripción contiene caracteres inválidos.")

    creador = usuario if getattr(usuario, "is_authenticated", False) else None

    with rls.rls_tenant_context([empresa.pk]):
        existente = ReporteDinamico.objects.filter(id_empresa=empresa, codigo=codigo).first()
        if existente is not None and not sobrescribir:
            sufijo = 2
            while ReporteDinamico.objects.filter(id_empresa=empresa, codigo=f"{codigo[:74]}_{sufijo}").exists():
                sufijo += 1
            codigo = f"{codigo[:74]}_{sufijo}"

        reporte, _created = ReporteDinamico.objects.update_or_create(
            id_empresa=empresa,
            codigo=codigo,
            defaults={
                "nombre": nombre,
                "descripcion": descripcion,
                "categoria": categoria,
                "modelo_base": modelo_base,
                "definicion_json": definicion_validada,
                "formato_defecto": formato_defecto,
                "orientacion_pdf": orientacion_pdf,
                "es_plantilla_sistema": False,
                "activo": True,
                **({"creado_por": creador} if creador is not None else {}),
            },
        )
    return reporte
