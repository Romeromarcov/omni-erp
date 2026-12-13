"""Generador de Certificado Oficial PDF ReportLab de Academia Omni 360 (Plan 12 · Ola E)."""

from __future__ import annotations

import html
import io
import re
from typing import Any

from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.core.pdf_membrete import construir_membrete_pdf, resolver_color_empresa

from .catalogo_rutas import obtener_ruta_catalogo
from .models import ProgresoRutaAcademia

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_MESES_ES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def _safe_filename(nombre: str, default: str = "certificado_academia_omni_360.pdf") -> str:
    """Sanitiza el nombre del archivo para Content-Disposition previniendo header injection."""
    limpio = _SAFE_FILENAME_RE.sub("_", str(nombre or "").strip())
    limpio = re.sub(r"\.{2,}", "_", limpio)
    limpio = re.sub(r"_+", "_", limpio).strip("._")
    if not limpio:
        return default
    if not limpio.lower().endswith(".pdf"):
        limpio = f"{limpio}.pdf"
    return limpio[:120]


def _construir_qr_verificacion(contenido: str, size: float = 68.0) -> Drawing:
    qr_widget = QrCodeWidget(contenido or "ACAD-OMNI-360")
    bounds = qr_widget.getBounds()
    width = max(1.0, bounds[2] - bounds[0])
    height = max(1.0, bounds[3] - bounds[1])
    drawing = Drawing(size, size, transform=[size / width, 0, 0, size / height, 0, 0])
    drawing.add(qr_widget)
    return drawing


def _formatear_fecha_es(dt: Any) -> str:
    if dt is None:
        return "Fecha verificada en sistema"
    mes = _MESES_ES[max(0, min(11, int(dt.month) - 1))]
    return f"{dt.day} de {mes} de {dt.year}"


def generar_pdf_certificado_academia(progreso: ProgresoRutaAcademia) -> bytes:
    """Renderiza el diploma oficial en formato A4 horizontal con membrete corporativo y código verificable."""
    empresa = progreso.id_empresa
    usuario = progreso.usuario
    ruta_def = obtener_ruta_catalogo(progreso.codigo_ruta) or {
        "codigo": progreso.codigo_ruta,
        "titulo": progreso.codigo_ruta,
        "subtitulo": "Ruta Oficial de Certificación Operativa",
    }

    color_primario = resolver_color_empresa(empresa)
    nombre_usuario = (f"{usuario.first_name or ''} {usuario.last_name or ''}".strip()) or usuario.username
    nombre_empresa = empresa.nombre_comercial or empresa.nombre_legal or "Omni ERP"
    codigo_verificacion = progreso.codigo_certificado or "ACAD-VERIFICADO"
    fecha_texto = _formatear_fecha_es(progreso.fecha_certificacion or progreso.fecha_actualizacion)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
        title="CERTIFICADO DE COMPETENCIA OPERATIVA — ACADEMIA OMNI 360",
    )

    styles = getSampleStyleSheet()
    story: list[Any] = []
    story.extend(
        construir_membrete_pdf(
            empresa,
            styles,
            titulo_documento="CERTIFICADO DE COMPETENCIA OPERATIVA — ACADEMIA OMNI 360",
            subtitulo_documento=f"Código Único de Verificación: {codigo_verificacion}",
        )
    )
    story.append(Spacer(1, 0.35 * cm))

    estilo_intro = ParagraphStyle(
        "CertIntro",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#374151"),
    )
    estilo_nombre = ParagraphStyle(
        "CertNombre",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=28,
        textColor=color_primario,
    )
    estilo_ruta = ParagraphStyle(
        "CertRuta",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=20,
        textColor=colors.HexColor("#111827"),
    )
    estilo_meta = ParagraphStyle(
        "CertMeta",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#4B5563"),
    )

    story.append(
        Paragraph(
            f"La dirección operativa de <b>{html.escape(nombre_empresa)}</b> certifica que:",
            estilo_intro,
        )
    )
    story.append(Spacer(1, 0.35 * cm))
    story.append(Paragraph(html.escape(nombre_usuario), estilo_nombre))
    story.append(Spacer(1, 0.25 * cm))
    story.append(
        HRFlowable(
            width="58%",
            thickness=1.2,
            color=color_primario,
            spaceBefore=2,
            spaceAfter=10,
        )
    )
    story.append(
        Paragraph(
            "Ha completado satisfactoriamente el programa práctico, simuladores sandbox y evaluación final anti-trampa de la ruta:",
            estilo_intro,
        )
    )
    story.append(Spacer(1, 0.25 * cm))
    story.append(Paragraph(html.escape(str(ruta_def["titulo"])), estilo_ruta))
    story.append(Spacer(1, 0.12 * cm))
    story.append(Paragraph(html.escape(str(ruta_def.get("subtitulo", ""))), estilo_meta))
    story.append(Spacer(1, 0.55 * cm))

    qr_draw = _construir_qr_verificacion(
        f"OMNI360|{codigo_verificacion}|{progreso.codigo_ruta}|{progreso.puntaje_mejor_examen}%"
    )
    resumen_tabla = Table(
        [
            [
                Paragraph(
                    f"<b>Puntaje Oficial Obtenido</b><br/>{int(progreso.puntaje_mejor_examen)} %",
                    estilo_meta,
                ),
                Paragraph(
                    f"<b>Experiencia Acumulada</b><br/>{int(progreso.puntos_xp)} XP",
                    estilo_meta,
                ),
                Paragraph(
                    f"<b>Código de Verificación</b><br/>{html.escape(codigo_verificacion)}",
                    estilo_meta,
                ),
                Paragraph(
                    f"<b>Fecha de Emisión</b><br/>{html.escape(fecha_texto)}",
                    estilo_meta,
                ),
                qr_draw,
            ]
        ],
        colWidths=[4.8 * cm, 4.4 * cm, 6.4 * cm, 5.4 * cm, 2.8 * cm],
    )
    resumen_tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#CBD5E1")),
                ("INNERGRID", (0, 0), (-2, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(resumen_tabla)
    story.append(Spacer(1, 0.7 * cm))

    firmas = Table(
        [
            [
                Paragraph(
                    "_______________________________<br/><b>Dirección / Administración Empresa</b>", estilo_meta
                ),
                Paragraph(
                    "_______________________________<br/><b>Academia Omni 360 · Verificación Servidor</b>", estilo_meta
                ),
            ]
        ],
        colWidths=[12.0 * cm, 12.0 * cm],
    )
    firmas.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(firmas)

    doc.build(story)
    return buffer.getvalue()
