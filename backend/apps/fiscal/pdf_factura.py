"""
Generación de PDF para facturas fiscales venezolanas.

Cumple los requisitos legales del SENIAT:
  - Número de control
  - Número de factura
  - RIF emisor y receptor
  - Base imponible, alícuota IVA, monto IVA, total
  - Detalle de líneas
  - Pie legal venezolano

Requiere reportlab (ya en requirements.txt).
"""


def generar_pdf_factura(factura) -> bytes:
    """
    Genera un PDF completo para una FacturaFiscal venezolana.

    Args:
        factura: instancia de FacturaFiscal

    Returns:
        bytes del PDF generado

    Raises:
        ImportError: si reportlab no está instalado
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            HRFlowable,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ImportError as exc:
        raise ImportError("reportlab no está instalado. Instálelo con: pip install reportlab") from exc

    import io
    from decimal import Decimal

    from django.core.exceptions import ValidationError as DjangoValidationError

    from apps.localizacion.ports import GeneradorDocumentoLegalNoOp
    from apps.localizacion.services import get_localizacion

    # ── Datos de la empresa y resolución de localización (ADR-007) ───────────
    empresa = factura.id_empresa
    generador = get_localizacion(empresa, default_pais="VE")["GeneradorDocumentoLegal"]
    try:
        doc_legal = generador.emitir(documento=factura, empresa=empresa)
        requiere_pie_seniat = bool(doc_legal.get("requiere_pie_legal_seniat", False))
    except (ValueError, DjangoValidationError):
        requiere_pie_seniat = not isinstance(generador, GeneradorDocumentoLegalNoOp)

    # ── Configuración del documento ───────────────────────────────────────────
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=1.5 * cm,
        bottomMargin=2.5 * cm,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    import html

    from apps.core.pdf_membrete import construir_pie_pdf, etiqueta_fiscal_empresa, resolver_color_empresa

    AZUL_OSCURO = resolver_color_empresa(empresa, default="#003366")
    GRIS_CLARO = colors.HexColor("#f5f5f5")

    estilo_centro = ParagraphStyle("centro", parent=styles["Normal"], alignment=TA_CENTER)
    estilo_titulo = ParagraphStyle(
        "titulo",
        parent=styles["Title"],
        fontSize=14,
        textColor=AZUL_OSCURO,
        spaceAfter=2,
    )
    estilo_pie = ParagraphStyle("pie", parent=styles["Normal"], fontSize=7, textColor=colors.grey, alignment=TA_CENTER)

    elements = []

    nombre_empresa = html.escape(str(getattr(empresa, "nombre_legal", str(empresa)) or ""))
    rif_empresa = html.escape(str(getattr(empresa, "identificador_fiscal", "") or ""))
    direccion_empresa = html.escape(
        str(getattr(empresa, "direccion_fiscal", "") or getattr(empresa, "direccion", "") or "")
    )
    slogan_empresa = html.escape(str(getattr(empresa, "slogan_pdf", "") or "").strip())
    contacto_empresa = " | ".join(
        html.escape(str(v).strip())
        for v in (
            getattr(empresa, "telefono", ""),
            getattr(empresa, "email_contacto", ""),
            getattr(empresa, "web_url", ""),
        )
        if v and str(v).strip()
    )
    etiqueta_fiscal = html.escape(etiqueta_fiscal_empresa(empresa))
    etiqueta_fiscal_emisor = etiqueta_fiscal
    etiqueta_fiscal_receptor = f"{etiqueta_fiscal} Receptor:"

    # ── Datos del cliente ─────────────────────────────────────────────────────
    cliente = factura.id_cliente
    nombre_cliente = html.escape(str(getattr(cliente, "razon_social", str(cliente)) or ""))
    rif_cliente = html.escape(str(getattr(cliente, "rif", "") or ""))
    direccion_cliente = ""
    try:
        direccion_obj = cliente.direcciones.filter(activo=True).first()
        if direccion_obj:
            direccion_cliente = html.escape(str(getattr(direccion_obj, "direccion", "") or ""))
    except Exception:
        pass

    # ══════════════════════════════════════════════════════════════════════════
    # BLOQUE 1: Encabezado empresa + número de factura (layout 2 columnas)
    # ══════════════════════════════════════════════════════════════════════════
    dir_y_contacto = "<br/>".join(parte for parte in (slogan_empresa, direccion_empresa, contacto_empresa) if parte)
    encabezado_empresa = [
        [
            Paragraph(f"<b>{nombre_empresa}</b>", estilo_titulo),
            Paragraph(
                "<b>FACTURA</b>",
                ParagraphStyle("fac", parent=styles["Title"], fontSize=16, alignment=TA_CENTER, textColor=AZUL_OSCURO),
            ),
        ],
        [
            Paragraph(f"{etiqueta_fiscal_emisor}: <b>{rif_empresa}</b>", styles["Normal"]),
            Paragraph(f"N° Control: <b>{html.escape(str(factura.numero_control or ''))}</b>", estilo_centro),
        ],
        [
            Paragraph(
                dir_y_contacto, ParagraphStyle("dir", parent=styles["Normal"], fontSize=8, textColor=colors.grey)
            ),
            Paragraph(f"N° Factura: <b>{html.escape(str(factura.numero_factura or ''))}</b>", estilo_centro),
        ],
        ["", Paragraph(f"Fecha: <b>{html.escape(str(factura.fecha_emision))}</b>", estilo_centro)],
    ]

    t_enc = Table(encabezado_empresa, colWidths=[10 * cm, 7 * cm])
    t_enc.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LINEBELOW", (1, 0), (1, 0), 2, AZUL_OSCURO),
            ]
        )
    )
    elements.append(t_enc)
    elements.append(Spacer(1, 0.3 * cm))
    elements.append(HRFlowable(width="100%", thickness=2, color=AZUL_OSCURO))
    elements.append(Spacer(1, 0.3 * cm))

    # ══════════════════════════════════════════════════════════════════════════
    # BLOQUE 2: Datos del receptor (cliente)
    # ══════════════════════════════════════════════════════════════════════════
    receptor_data = [
        ["Cliente:", nombre_cliente],
        [etiqueta_fiscal_receptor, rif_cliente],
        ["Dirección:", direccion_cliente or "—"],
    ]
    t_receptor = Table(receptor_data, colWidths=[3.5 * cm, 13.5 * cm])
    t_receptor.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("BACKGROUND", (0, 0), (-1, -1), GRIS_CLARO),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ]
        )
    )
    elements.append(t_receptor)
    elements.append(Spacer(1, 0.4 * cm))

    # ══════════════════════════════════════════════════════════════════════════
    # BLOQUE 3: Detalle de líneas
    # ══════════════════════════════════════════════════════════════════════════
    detalles = []
    try:
        detalles = list(factura.detalles.select_related("id_producto").all())
    except Exception:
        pass

    encab_det = [["#", "Producto / Descripción", "Cant.", "P. Unitario", "Subtotal"]]
    filas_det = list(encab_det)

    for i, det in enumerate(detalles, 1):
        producto = getattr(det, "id_producto", None)
        nombre_prod = (
            getattr(producto, "nombre_producto", "—") if producto else (getattr(det, "descripcion", "") or "—")
        )
        filas_det.append(
            [
                str(i),
                nombre_prod,
                f"{getattr(det, 'cantidad', 0):,.2f}",
                f"{getattr(det, 'precio_unitario', 0):,.4f}",
                f"{getattr(det, 'subtotal', 0):,.2f}",
            ]
        )

    if not detalles:
        filas_det.append(["—", "Sin líneas de detalle registradas", "—", "—", "—"])

    t_det = Table(filas_det, colWidths=[0.8 * cm, 9.7 * cm, 2 * cm, 2.5 * cm, 2 * cm])
    t_det.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), AZUL_OSCURO),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS_CLARO]),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(t_det)
    elements.append(Spacer(1, 0.4 * cm))

    # ══════════════════════════════════════════════════════════════════════════
    # BLOQUE 4: Totales (base imponible, IVA, total)
    # ══════════════════════════════════════════════════════════════════════════
    base_imponible = getattr(factura, "base_imponible", Decimal("0"))
    monto_iva = getattr(factura, "monto_iva", Decimal("0"))
    monto_total = getattr(factura, "monto_total", Decimal("0"))
    moneda = str(getattr(factura, "id_moneda", ""))

    # Calcular alícuota IVA
    try:
        alicuota = (monto_iva / base_imponible * 100).quantize(Decimal("0.00")) if base_imponible else Decimal("16.00")
    except Exception:
        alicuota = Decimal("16.00")

    totales_data = [
        ["Base Imponible:", f"{base_imponible:,.2f} {moneda}"],
    ]
    if requiere_pie_seniat or monto_iva > Decimal("0"):
        totales_data.append([f"IVA ({alicuota}%):", f"{monto_iva:,.2f} {moneda}"])
    totales_data.append(["TOTAL:", f"{monto_total:,.2f} {moneda}"])
    t_totales = Table(totales_data, colWidths=[13 * cm, 4 * cm])
    t_totales.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -2), 9),
                ("FONTSIZE", (0, -1), (-1, -1), 11),
                ("ALIGN", (0, 0), (0, -1), "RIGHT"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("LINEABOVE", (0, -1), (-1, -1), 1.5, AZUL_OSCURO),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, -1), (-1, -1), 6),
                ("BACKGROUND", (0, -1), (-1, -1), GRIS_CLARO),
            ]
        )
    )
    elements.append(t_totales)
    elements.append(Spacer(1, 0.5 * cm))

    # ══════════════════════════════════════════════════════════════════════════
    # BLOQUE 5: Observaciones
    # ══════════════════════════════════════════════════════════════════════════
    observaciones = getattr(factura, "observaciones", "")
    if observaciones:
        elements.append(Paragraph(f"<b>Observaciones:</b> {html.escape(str(observaciones))}", styles["Normal"]))
        elements.append(Spacer(1, 0.3 * cm))

    # ══════════════════════════════════════════════════════════════════════════
    # BLOQUE 6: Pie legal venezolano (solo si la localización legal lo exige)
    # ══════════════════════════════════════════════════════════════════════════
    if requiere_pie_seniat:
        elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
        elements.append(Spacer(1, 0.2 * cm))

        pie_texto = (
            "Documento fiscal emitido de conformidad con la Ley del IVA y su Reglamento. "
            f"Emisor: {nombre_empresa} — RIF: {rif_empresa}. "
            "La falsificación de facturas es penada por la ley (Art. 12 Ley del SENIAT). "
            "Conserve este documento como comprobante de la operación realizada."
        )
        elements.append(Paragraph(pie_texto, estilo_pie))

    elements.extend(construir_pie_pdf(empresa, styles))
    doc.build(elements)
    return buffer.getvalue()


def generar_pdf_nota_credito_fiscal(nota_credito) -> bytes:
    """
    Genera un PDF SENIAT para una ``NotaCreditoFiscal`` venezolana.

    Muestra el ``numero_control`` propio de la Nota de Crédito como control del documento
    y referencia explícitamente la **Factura Afectada** (``numero_factura``, ``numero_control``
    y ``fecha_emision`` de la factura origen) conforme a Providencia SENIAT SNAT/2011/0071.
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            HRFlowable,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ImportError as exc:
        raise ImportError("reportlab no está instalado. Instálelo con: pip install reportlab") from exc

    import html
    import io
    from decimal import Decimal

    from django.core.exceptions import ValidationError as DjangoValidationError

    from apps.core.pdf_membrete import construir_pie_pdf, etiqueta_fiscal_empresa, resolver_color_empresa
    from apps.localizacion.ports import GeneradorDocumentoLegalNoOp
    from apps.localizacion.services import get_localizacion

    empresa = nota_credito.id_empresa
    generador = get_localizacion(empresa, default_pais="VE")["GeneradorDocumentoLegal"]
    try:
        doc_legal = generador.emitir(documento=nota_credito, empresa=empresa)
        requiere_pie_seniat = bool(doc_legal.get("requiere_pie_legal_seniat", False))
    except (ValueError, DjangoValidationError):
        requiere_pie_seniat = not isinstance(generador, GeneradorDocumentoLegalNoOp)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=1.5 * cm,
        bottomMargin=2.5 * cm,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    AZUL_OSCURO = resolver_color_empresa(empresa, default="#003366")
    GRIS_CLARO = colors.HexColor("#f5f5f5")

    estilo_centro = ParagraphStyle("centro_nc", parent=styles["Normal"], alignment=TA_CENTER)
    estilo_titulo = ParagraphStyle(
        "titulo_nc",
        parent=styles["Title"],
        fontSize=14,
        textColor=AZUL_OSCURO,
        spaceAfter=2,
    )
    estilo_pie = ParagraphStyle(
        "pie_nc",
        parent=styles["Normal"],
        fontSize=7,
        textColor=colors.grey,
        alignment=TA_CENTER,
    )

    elements = []

    nombre_empresa = html.escape(str(getattr(empresa, "nombre_legal", str(empresa)) or ""))
    rif_empresa = html.escape(str(getattr(empresa, "identificador_fiscal", "") or ""))
    direccion_empresa = html.escape(
        str(getattr(empresa, "direccion_fiscal", "") or getattr(empresa, "direccion", "") or "")
    )
    etiqueta_fiscal = html.escape(etiqueta_fiscal_empresa(empresa))

    cliente = nota_credito.id_cliente
    nombre_cliente = html.escape(str(getattr(cliente, "razon_social", str(cliente)) or ""))
    rif_cliente = html.escape(str(getattr(cliente, "rif", "") or ""))

    factura_origen = getattr(nota_credito, "id_factura_origen", None)
    nro_fac_afectada = html.escape(str(getattr(factura_origen, "numero_factura", "") or "—"))
    ctrl_fac_afectada = html.escape(str(getattr(factura_origen, "numero_control", "") or "—"))
    fecha_fac_afectada = html.escape(str(getattr(factura_origen, "fecha_emision", "") or "—"))

    encabezado_empresa = [
        [
            Paragraph(f"<b>{nombre_empresa}</b>", estilo_titulo),
            Paragraph(
                "<b>NOTA DE CRÉDITO</b>",
                ParagraphStyle(
                    "nc_hdr", parent=styles["Title"], fontSize=14, alignment=TA_CENTER, textColor=AZUL_OSCURO
                ),
            ),
        ],
        [
            Paragraph(f"{etiqueta_fiscal}: <b>{rif_empresa}</b>", styles["Normal"]),
            Paragraph(f"N° Control: <b>{html.escape(str(nota_credito.numero_control or ''))}</b>", estilo_centro),
        ],
        [
            Paragraph(
                direccion_empresa,
                ParagraphStyle("dir_nc", parent=styles["Normal"], fontSize=8, textColor=colors.grey),
            ),
            Paragraph(
                f"N° Nota de Crédito: <b>{html.escape(str(nota_credito.numero_nota_credito or ''))}</b>",
                estilo_centro,
            ),
        ],
        ["", Paragraph(f"Fecha: <b>{html.escape(str(nota_credito.fecha_emision))}</b>", estilo_centro)],
    ]
    t_enc = Table(encabezado_empresa, colWidths=[10 * cm, 7 * cm])
    t_enc.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LINEBELOW", (1, 0), (1, 0), 2, AZUL_OSCURO),
            ]
        )
    )
    elements.append(t_enc)
    elements.append(Spacer(1, 0.3 * cm))
    elements.append(HRFlowable(width="100%", thickness=2, color=AZUL_OSCURO))
    elements.append(Spacer(1, 0.3 * cm))

    receptor_data = [
        ["Cliente:", nombre_cliente],
        [f"{etiqueta_fiscal} Receptor:", rif_cliente],
        [
            "Factura Afectada:",
            f"{nro_fac_afectada} (Control Factura: {ctrl_fac_afectada} | Fecha: {fecha_fac_afectada})",
        ],
    ]
    t_receptor = Table(receptor_data, colWidths=[3.5 * cm, 13.5 * cm])
    t_receptor.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("BACKGROUND", (0, 0), (-1, -1), GRIS_CLARO),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ]
        )
    )
    elements.append(t_receptor)
    elements.append(Spacer(1, 0.4 * cm))

    detalles = []
    try:
        detalles = list(nota_credito.detalles.select_related("id_producto").all())
    except Exception:
        pass

    filas_det = [["#", "Producto / Descripción", "Cant.", "P. Unitario", "Subtotal"]]
    for idx, det in enumerate(detalles, 1):
        producto = getattr(det, "id_producto", None)
        nombre_prod = (
            getattr(producto, "nombre_producto", "—") if producto else (getattr(det, "descripcion", "") or "—")
        )
        filas_det.append(
            [
                str(idx),
                nombre_prod,
                f"{getattr(det, 'cantidad', 0):,.2f}",
                f"{getattr(det, 'precio_unitario', 0):,.4f}",
                f"{getattr(det, 'subtotal', 0):,.2f}",
            ]
        )
    if not detalles:
        filas_det.append(["—", "Sin líneas de detalle registradas", "—", "—", "—"])

    t_det = Table(filas_det, colWidths=[0.8 * cm, 9.7 * cm, 2 * cm, 2.5 * cm, 2 * cm])
    t_det.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), AZUL_OSCURO),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS_CLARO]),
            ]
        )
    )
    elements.append(t_det)
    elements.append(Spacer(1, 0.4 * cm))

    base_imponible = getattr(nota_credito, "base_imponible", Decimal("0"))
    monto_iva = getattr(nota_credito, "monto_iva", Decimal("0"))
    monto_total = getattr(nota_credito, "monto_total", Decimal("0"))
    moneda = str(getattr(nota_credito, "id_moneda", ""))

    totales_data = [
        ["Base Imponible:", f"{base_imponible:,.2f} {moneda}"],
        ["IVA:", f"{monto_iva:,.2f} {moneda}"],
        ["TOTAL NOTA DE CRÉDITO:", f"{monto_total:,.2f} {moneda}"],
    ]
    t_totales = Table(totales_data, colWidths=[13 * cm, 4 * cm])
    t_totales.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("LINEABOVE", (0, -1), (-1, -1), 1.5, AZUL_OSCURO),
                ("BACKGROUND", (0, -1), (-1, -1), GRIS_CLARO),
            ]
        )
    )
    elements.append(t_totales)
    elements.append(Spacer(1, 0.4 * cm))

    if requiere_pie_seniat:
        elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
        elements.append(Spacer(1, 0.2 * cm))
        elements.append(
            Paragraph(
                f"Nota de Crédito Fiscal emitida conforme a Providencia SENIAT SNAT/2011/0071. "
                f"Control NC: {html.escape(str(nota_credito.numero_control or ''))} | "
                f"Factura Afectada: {nro_fac_afectada} (Control: {ctrl_fac_afectada}).",
                estilo_pie,
            )
        )

    elements.extend(construir_pie_pdf(empresa, styles))
    doc.build(elements)
    return buffer.getvalue()
