"""Generador ReportLab de PDF para Orden de Compra (PR-10.5)."""

from __future__ import annotations

import html
import io
from decimal import Decimal


def generar_pdf_orden_compra(orden) -> bytes:
    """Genera el PDF de una Orden de Compra con detalle de productos y totales."""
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

    empresa = orden.id_empresa
    proveedor = orden.id_proveedor
    nombre_empresa = html.escape(str(getattr(empresa, "nombre_legal", None) or empresa))
    rif_empresa = html.escape(str(getattr(empresa, "identificador_fiscal", None) or "N/A"))

    story.append(Paragraph(f"<b>{nombre_empresa}</b>", styles["Title"]))
    story.append(Paragraph(f"RIF: {rif_empresa}", styles["Normal"]))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("<b>ORDEN DE COMPRA</b>", styles["Heading1"]))
    story.append(Spacer(1, 0.3 * cm))

    datos_doc = [
        ["N° Orden:", str(orden.numero_orden)],
        ["Fecha:", str(orden.fecha_orden)],
        ["Estado:", str(orden.estado)],
        ["Ámbito:", str(getattr(orden, "ambito", "FISCAL") or "FISCAL")],
    ]
    if getattr(orden, "fecha_cierre_estimada", None):
        datos_doc.append(["Cierre estimado:", str(orden.fecha_cierre_estimada)])
    if getattr(orden, "id_almacen_destino", None):
        datos_doc.append(
            [
                "Almacén destino:",
                str(getattr(orden.id_almacen_destino, "nombre_almacen", None) or orden.id_almacen_destino),
            ]
        )

    t_doc = Table(datos_doc, colWidths=[4.5 * cm, 12 * cm])
    t_doc.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(t_doc)
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph("<b>Proveedor</b>", styles["Heading2"]))
    nombre_prov = html.escape(
        str(getattr(proveedor, "razon_social", None) or getattr(proveedor, "nombre", None) or proveedor)
    )
    rif_prov = html.escape(str(getattr(proveedor, "rif", None) or "N/A"))
    t_prov = Table(
        [
            ["Razón Social:", Paragraph(nombre_prov, styles["Normal"])],
            ["RIF:", Paragraph(rif_prov, styles["Normal"])],
        ],
        colWidths=[4.5 * cm, 12 * cm],
    )
    t_prov.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(t_prov)
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph("<b>Detalle de Productos</b>", styles["Heading2"]))
    filas: list[list[object]] = [["#", "Producto", "Cant.", "Costo Unit.", "Subtotal"]]
    detalles = list(orden.detalles.select_related("id_producto").all())
    total = Decimal("0.00")
    for idx, det in enumerate(detalles, start=1):
        prod = getattr(det, "id_producto", None)
        nombre_prod = html.escape(str(getattr(prod, "nombre_producto", None) or det))
        subtotal = Decimal(str(det.subtotal or "0"))
        total += subtotal
        filas.append(
            [
                str(idx),
                Paragraph(nombre_prod, styles["Normal"]),
                f"{Decimal(str(det.cantidad)):,.2f}",
                f"{Decimal(str(det.precio_unitario)):,.2f}",
                f"{subtotal:,.2f}",
            ]
        )
    if not detalles:
        filas.append(["-", "Sin líneas de detalle", "0.00", "0.00", "0.00"])

    t_det = Table(filas, colWidths=[1 * cm, 9 * cm, 2.2 * cm, 2.8 * cm, 3 * cm], repeatRows=1)
    t_det.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B365D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
            ]
        )
    )
    story.append(t_det)
    story.append(Spacer(1, 0.4 * cm))

    t_tot = Table([["TOTAL ORDEN:", f"{total:,.2f}"]], colWidths=[14 * cm, 4 * cm])
    t_tot.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 12),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ]
        )
    )
    story.append(t_tot)

    if getattr(orden, "observaciones", None):
        story.append(Spacer(1, 0.4 * cm))
        story.append(Paragraph(f"<i>Observaciones: {html.escape(str(orden.observaciones))}</i>", styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()
