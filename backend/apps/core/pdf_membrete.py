"""Helper centralizado y seguro (sin SSRF) para membretes PDF corporativos."""

import html
import io
import re

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

DEFAULT_PDF_COLOR_HEX = "#1B365D"
_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def etiqueta_fiscal_empresa(empresa) -> str:
    """Devuelve la etiqueta fiscal localizada de la empresa (RIF, NIT, RFC, NIF/CIF, EIN/Tax ID, ID Fiscal)."""
    from apps.localizacion.services import get_localizacion  # noqa: PLC0415

    return get_localizacion(empresa, default_pais="VE")["ValidadorFiscal"].etiqueta()


def resolver_color_hex_empresa(empresa, default: str = DEFAULT_PDF_COLOR_HEX) -> str:
    """Devuelve el color hexadecimal válido (#RRGGBB) de la empresa o el respaldo."""
    raw = str(getattr(empresa, "color_primario_pdf", "") or "").strip()
    if _HEX_COLOR_RE.fullmatch(raw):
        return raw.upper()
    return default


def resolver_color_empresa(empresa, default: str = DEFAULT_PDF_COLOR_HEX) -> colors.Color:
    """Devuelve un objeto ``colors.Color`` de ReportLab para la identidad de la empresa."""
    return colors.HexColor(resolver_color_hex_empresa(empresa, default=default))


def _iniciales_empresa(nombre: str) -> str:
    partes = [p for p in re.split(r"\s+", nombre.strip()) if p]
    if not partes:
        return "OM"
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[1][0]).upper()


def construir_membrete_pdf(
    empresa,
    styles,
    titulo_documento: str = "",
    subtitulo_documento: str = "",
    color_fallback: str = DEFAULT_PDF_COLOR_HEX,
) -> list:
    """Construye los Flowables del membrete corporativo (SSRF-safe, HTML-escaped)."""
    color_primario = resolver_color_empresa(empresa, default=color_fallback)
    nombre_comercial = str(getattr(empresa, "nombre_comercial", "") or "").strip()
    nombre_legal = str(getattr(empresa, "nombre_legal", "") or "").strip()
    nombre_principal = nombre_comercial or nombre_legal or "Empresa"
    rif = str(getattr(empresa, "identificador_fiscal", "") or "").strip()
    slogan = str(getattr(empresa, "slogan_pdf", "") or "").strip()
    direccion = str(getattr(empresa, "direccion_fiscal", "") or "").strip()
    telefono = str(getattr(empresa, "telefono", "") or "").strip()
    email = str(getattr(empresa, "email_contacto", "") or "").strip()
    web = str(getattr(empresa, "web_url", "") or "").strip()

    nombre_esc = html.escape(nombre_principal)
    legal_esc = html.escape(nombre_legal) if nombre_legal and nombre_legal != nombre_principal else ""
    rif_esc = html.escape(rif)
    slogan_esc = html.escape(slogan)
    direccion_esc = html.escape(direccion)

    contacto_partes = [html.escape(p) for p in (telefono, email, web) if p]
    contacto_linea = "  |  ".join(contacto_partes)

    monograma_style = ParagraphStyle(
        "OmniMonograma",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        alignment=1,
        textColor=colors.white,
    )
    empresa_style = ParagraphStyle(
        "OmniEmpresaHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=color_primario,
    )
    meta_style = ParagraphStyle(
        "OmniEmpresaMeta",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#374151"),
    )

    lineas_info = [f"<b>{nombre_esc}</b>"]
    if legal_esc:
        lineas_info.append(f"<font size='8' color='#4B5563'>{legal_esc}</font>")
    if slogan_esc:
        lineas_info.append(f"<i><font size='8.5' color='#4B5563'>{slogan_esc}</font></i>")

    etiqueta_fiscal = html.escape(etiqueta_fiscal_empresa(empresa))
    linea_fiscal_dir = " — ".join(
        p for p in ([f"{etiqueta_fiscal}: {rif_esc}"] if rif_esc else []) + ([direccion_esc] if direccion_esc else [])
    )
    info_secundaria = []
    if linea_fiscal_dir:
        info_secundaria.append(linea_fiscal_dir)
    if contacto_linea:
        info_secundaria.append(contacto_linea)

    bloque_empresa = [Paragraph("<br/>".join(lineas_info), empresa_style)]
    if info_secundaria:
        bloque_empresa.append(Paragraph("<br/>".join(info_secundaria), meta_style))

    monograma = Paragraph(html.escape(_iniciales_empresa(nombre_principal)), monograma_style)
    header_table = Table(
        [[monograma, bloque_empresa]],
        colWidths=[1.6 * cm, 15.8 * cm],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), color_primario),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (0, 0), 4),
                ("RIGHTPADDING", (0, 0), (0, 0), 4),
                ("TOPPADDING", (0, 0), (0, 0), 8),
                ("BOTTOMPADDING", (0, 0), (0, 0), 8),
                ("LEFTPADDING", (1, 0), (1, 0), 10),
                ("TOPPADDING", (1, 0), (1, 0), 2),
                ("BOTTOMPADDING", (1, 0), (1, 0), 2),
            ]
        )
    )

    flowables = [
        header_table,
        Spacer(1, 0.2 * cm),
        HRFlowable(width="100%", thickness=1.5, color=color_primario, spaceAfter=6),
    ]

    if titulo_documento:
        doc_title_style = ParagraphStyle(
            "OmniDocTitle",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=16,
            textColor=color_primario,
            spaceBefore=2,
            spaceAfter=2,
        )
        flowables.append(Paragraph(html.escape(str(titulo_documento)), doc_title_style))

    if subtitulo_documento:
        sub_style = ParagraphStyle(
            "OmniDocSub",
            parent=styles["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#4B5563"),
            spaceAfter=4,
        )
        flowables.append(Paragraph(html.escape(str(subtitulo_documento)), sub_style))

    flowables.append(Spacer(1, 0.25 * cm))
    return flowables


def construir_pie_pdf(empresa, styles, nota_extra: str = "") -> list:
    """Construye los Flowables del pie institucional de los PDFs."""
    pie_empresa = str(getattr(empresa, "pie_pagina_pdf", "") or "").strip()
    extra = str(nota_extra or "").strip()
    partes = [html.escape(p) for p in (extra, pie_empresa) if p]
    if not partes:
        return []

    pie_style = ParagraphStyle(
        "OmniDocFooter",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        alignment=1,
        textColor=colors.HexColor("#6B7280"),
    )
    return [
        Spacer(1, 0.4 * cm),
        HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#D1D5DB"), spaceAfter=4),
        Paragraph("  —  ".join(partes), pie_style),
    ]


def generar_pdf_prueba_membrete(empresa) -> bytes:
    """Genera un PDF A4 de vista previa del membrete corporativo configurado."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )
    styles = getSampleStyleSheet()
    color_hex = resolver_color_hex_empresa(empresa)
    story = construir_membrete_pdf(
        empresa,
        styles,
        titulo_documento="VISTA PREVIA DE MEMBRETE CORPORATIVO",
        subtitulo_documento="Documento de muestra — Identidad visual aplicada a reportes PDF",
    )

    body_style = styles["Normal"]
    story.append(
        Paragraph(
            f"Este documento confirma cómo lucirá el encabezado institucional en facturas fiscales, "
            f"cotizaciones, notas de venta, órdenes de compra, recibos de pago, notas de entrega "
            f"y estados de cuenta. Color primario activo: <b>{html.escape(color_hex)}</b>.",
            body_style,
        )
    )
    story.append(Spacer(1, 0.5 * cm))
    from apps.localizacion.registry import normalizar_codigo_pais

    pais_norm = normalizar_codigo_pais(getattr(empresa, "pais_codigo_iso", None)) or "VE"
    desc_factura = "Operaciones comerciales y SENIAT" if pais_norm == "VE" else "Operaciones comerciales y fiscales"
    sample_table = Table(
        [
            ["Documento compatible", "Uso principal"],
            ["Factura Fiscal / Cotización / Pedido", desc_factura],
            ["Orden de Compra / Nota de Entrega", "Abastecimiento, inventario y despacho"],
            ["Recibo de Pago / Estado de Cuenta", "Tesorería y cuentas por cobrar"],
        ],
        colWidths=[8.5 * cm, 8.9 * cm],
    )
    color_primario = resolver_color_empresa(empresa)
    sample_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), color_primario),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D1D5DB")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(sample_table)
    story.extend(construir_pie_pdf(empresa, styles, nota_extra="Generado por Omni-ERP"))

    doc.build(story)
    return buffer.getvalue()
