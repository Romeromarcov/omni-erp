"""Generadores ReportLab de PDF para Pedidos y Notas de Venta (PR-10.5)."""

from __future__ import annotations

import html
import io
from decimal import Decimal


def _build_documento_venta_pdf(
    *,
    titulo: str,
    numero_label: str,
    numero_valor: str,
    fecha_valor: str,
    estado_valor: str,
    empresa,
    cliente,
    detalles,
    ambito: str | None = None,
    observaciones: str | None = None,
    nota_pie: str | None = None,
) -> bytes:
    """Constructor parametrizado compartido de PDF para Pedido y NotaVenta."""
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

    nombre_empresa = html.escape(str(getattr(empresa, "nombre_legal", None) or empresa))
    rif_empresa = html.escape(str(getattr(empresa, "identificador_fiscal", None) or "N/A"))

    story.append(Paragraph(f"<b>{nombre_empresa}</b>", styles["Title"]))
    story.append(Paragraph(f"RIF: {rif_empresa}", styles["Normal"]))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(f"<b>{html.escape(titulo)}</b>", styles["Heading1"]))
    story.append(Spacer(1, 0.3 * cm))

    datos_doc = [
        [numero_label, str(numero_valor)],
        ["Fecha:", str(fecha_valor)],
        ["Estado:", str(estado_valor)],
    ]
    if ambito:
        datos_doc.append(["Ámbito:", str(ambito)])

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

    story.append(Paragraph("<b>Cliente</b>", styles["Heading2"]))
    nombre_cli = html.escape(
        str(getattr(cliente, "razon_social", None) or getattr(cliente, "nombre", None) or cliente or "N/A")
    )
    rif_cli = html.escape(str(getattr(cliente, "rif", None) or "N/A"))
    t_cli = Table(
        [
            ["Razón Social / Nombre:", Paragraph(nombre_cli, styles["Normal"])],
            ["RIF / Doc.:", Paragraph(rif_cli, styles["Normal"])],
        ],
        colWidths=[4.5 * cm, 12 * cm],
    )
    t_cli.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(t_cli)
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph("<b>Detalle</b>", styles["Heading2"]))
    filas: list[list[object]] = [["#", "Producto", "Cant.", "P. Unit.", "Subtotal"]]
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
    if len(filas) == 1:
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

    t_tot = Table([["TOTAL:", f"{total:,.2f}"]], colWidths=[14 * cm, 4 * cm])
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

    if observaciones:
        story.append(Spacer(1, 0.4 * cm))
        story.append(Paragraph(f"<i>Observaciones: {html.escape(str(observaciones))}</i>", styles["Normal"]))
    if nota_pie:
        story.append(Spacer(1, 0.4 * cm))
        story.append(Paragraph(f"<font size='8' color='#555555'>{html.escape(nota_pie)}</font>", styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()


def generar_pdf_pedido(pedido) -> bytes:
    """Genera PDF de un Pedido de Venta."""
    detalles = list(pedido.detalles.select_related("id_producto").all())
    return _build_documento_venta_pdf(
        titulo="PEDIDO DE VENTA",
        numero_label="N° Pedido:",
        numero_valor=str(pedido.numero_pedido),
        fecha_valor=str(pedido.fecha_pedido),
        estado_valor=str(pedido.estado),
        empresa=pedido.id_empresa,
        cliente=pedido.id_cliente,
        detalles=detalles,
        observaciones=getattr(pedido, "observaciones", None),
    )


def generar_pdf_nota_venta(nota) -> bytes:
    """Genera PDF de una Nota de Venta / Nota de Entrega."""
    detalles = list(nota.detalles.select_related("id_producto").all())
    return _build_documento_venta_pdf(
        titulo="NOTA DE VENTA / ENTREGA",
        numero_label="N° Nota de Venta:",
        numero_valor=str(nota.numero_nota),
        fecha_valor=str(nota.fecha_nota),
        estado_valor=str(nota.estado),
        empresa=nota.id_empresa,
        cliente=nota.id_cliente,
        detalles=detalles,
        ambito=str(getattr(nota, "ambito", "GERENCIAL") or "GERENCIAL"),
        observaciones=getattr(nota, "observaciones", None),
        nota_pie="Documento operativo no fiscal — control interno de entrega / gerencia.",
    )
