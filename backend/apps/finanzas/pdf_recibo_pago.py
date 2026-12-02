"""Generador ReportLab de Recibo de Pago / Egreso (PR-10.5)."""

from __future__ import annotations

import html
import io
from decimal import Decimal


def generar_pdf_recibo_pago(pago) -> bytes:
    """Genera el comprobante/recibo PDF de un Pago de Tesorería/Finanzas."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as exc:
        raise ImportError("reportlab no está instalado en este entorno.") from exc

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.8 * cm, bottomMargin=1.8 * cm)
    styles = getSampleStyleSheet()
    story = []

    empresa = pago.id_empresa
    nombre_empresa = html.escape(str(getattr(empresa, "nombre_legal", None) or empresa))
    rif_empresa = html.escape(str(getattr(empresa, "identificador_fiscal", None) or "N/A"))
    tipo_op = "INGRESO (COBRO)" if pago.tipo_operacion == "INGRESO" else "EGRESO (PAGO)"

    story.append(Paragraph(f"<b>{nombre_empresa}</b>", styles["Title"]))
    story.append(Paragraph(f"RIF: {rif_empresa}", styles["Normal"]))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(f"<b>RECIBO DE {html.escape(tipo_op)}</b>", styles["Heading1"]))
    story.append(Spacer(1, 0.3 * cm))

    moneda = getattr(pago, "id_moneda", None)
    moneda_txt = str(getattr(moneda, "codigo_iso", None) or moneda or "")
    metodo = getattr(pago, "id_metodo_pago", None)
    metodo_txt = str(getattr(metodo, "nombre_metodo", None) or metodo or "")
    contacto = getattr(pago, "id_contacto", None)
    contacto_txt = (
        f"{getattr(contacto, 'nombre', None) or contacto}"
        + (f" (RIF: {contacto.rif})" if getattr(contacto, "rif", None) else "")
        if contacto is not None
        else "—"
    )

    origen_fondo = "—"
    if getattr(pago, "id_cuenta_bancaria", None):
        cb = pago.id_cuenta_bancaria
        origen_fondo = f"Cuenta Bancaria: {getattr(cb, 'nombre_banco', '')} {getattr(cb, 'numero_cuenta', '')}".strip()
    elif getattr(pago, "id_caja_virtual", None):
        origen_fondo = f"Caja Virtual: {pago.id_caja_virtual}"
    elif getattr(pago, "id_caja_fisica", None):
        origen_fondo = f"Caja Física: {pago.id_caja_fisica}"

    filas: list[list[object]] = [
        ["Comprobante ID:", str(pago.id_pago)],
        ["Fecha de Pago:", str(pago.fecha_pago)],
        ["Operación:", tipo_op],
        [
            "Tipo de Documento:",
            str(pago.get_tipo_documento_display())
            if hasattr(pago, "get_tipo_documento_display")
            else str(pago.tipo_documento),
        ],
        ["Documento Ref.:", str(pago.id_documento or "—")],
        ["Contacto:", Paragraph(html.escape(contacto_txt), styles["Normal"])],
        ["Método de Pago:", Paragraph(html.escape(metodo_txt), styles["Normal"])],
        ["Fondo / Cuenta:", Paragraph(html.escape(origen_fondo), styles["Normal"])],
        ["Referencia:", Paragraph(html.escape(str(pago.referencia or "—")), styles["Normal"])],
        ["Moneda / Tasa:", f"{html.escape(moneda_txt)} (Tasa: {Decimal(str(pago.tasa or '1')):,.4f})"],
        ["MONTO:", f"{Decimal(str(pago.monto)):,.2f} {html.escape(moneda_txt)}"],
    ]

    tabla = Table(filas, colWidths=[5 * cm, 12.5 * cm])
    tabla.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E8EFF7")),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, -1), (-1, -1), 11),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(tabla)

    if getattr(pago, "observaciones", None):
        story.append(Spacer(1, 0.4 * cm))
        story.append(Paragraph(f"<i>Observaciones: {html.escape(str(pago.observaciones))}</i>", styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()
