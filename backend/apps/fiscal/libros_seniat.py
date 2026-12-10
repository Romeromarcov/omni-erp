"""
Generación de libros fiscales en formato SENIAT.

TXT (pipe-delimited):
  RIF_EMISOR|RIF_RECEPTOR|FECHA|NRO_CTRL|NRO_FAC|BASE_IMPONIBLE|IVA|TOTAL

PDF: Tabla ReportLab con totales al pie.
"""

from __future__ import annotations

import calendar
import logging
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

logger = logging.getLogger(__name__)
_CENT = Decimal("0.01")


# ── helpers ────────────────────────────────────────────────────────────────────


def _q2_dec(valor) -> Decimal:
    return Decimal(str(valor or 0)).quantize(_CENT, rounding=ROUND_HALF_UP)


def _resolver_moneda_ves(empresa):
    from apps.finanzas.models import Moneda

    pais_mon = getattr(empresa, "id_moneda_pais", None)
    if pais_mon is not None and str(getattr(pais_mon, "codigo_iso", "") or "").upper() in {"VES", "BS", "VEF", "VEB"}:
        return pais_mon
    return Moneda.objects.filter(codigo_iso__in=["VES", "BS"]).first() or pais_mon


def _factor_conversion_ves(empresa, moneda_doc, tasa_doc, fecha_doc: date, cache: dict | None = None) -> Decimal:
    """Convierte montos de documentos fiscales en divisa extranjera a VES usando la tasa BCV histórica."""
    if moneda_doc is None:
        return Decimal("1")
    iso_doc = str(getattr(moneda_doc, "codigo_iso", "") or "").upper()
    if iso_doc in {"VES", "BS", "VEF", "VEB"}:
        return Decimal("1")

    tasa_val = Decimal(str(tasa_doc or 0))
    if tasa_val > Decimal("1"):
        return tasa_val

    moneda_ves = _resolver_moneda_ves(empresa)
    if moneda_ves is None or moneda_doc.pk == moneda_ves.pk:
        return Decimal("1")

    key = (str(moneda_doc.pk), str(moneda_ves.pk), fecha_doc)
    if cache is not None and key in cache:
        return cache[key]

    from django.db.models import Case, IntegerField, Q, Value, When

    from apps.finanzas.models import TasaCambio

    filtro_emp = Q(id_empresa=empresa) | Q(id_empresa__isnull=True)
    prio_emp = Case(
        When(id_empresa=empresa, then=Value(0)),
        default=Value(1),
        output_field=IntegerField(),
    )

    directa = (
        TasaCambio.objects.filter(
            filtro_emp,
            id_moneda_origen=moneda_doc,
            id_moneda_destino=moneda_ves,
            fecha_tasa__lte=fecha_doc,
        )
        .annotate(_emp_prio=prio_emp)
        .order_by("_emp_prio", "-fecha_tasa", "-hora_tasa")
        .first()
    )
    factor = Decimal("1")
    if directa and Decimal(str(directa.valor_tasa)) > Decimal("0"):
        factor = Decimal(str(directa.valor_tasa))
    else:
        inversa = (
            TasaCambio.objects.filter(
                filtro_emp,
                id_moneda_origen=moneda_ves,
                id_moneda_destino=moneda_doc,
                fecha_tasa__lte=fecha_doc,
            )
            .annotate(_emp_prio=prio_emp)
            .order_by("_emp_prio", "-fecha_tasa", "-hora_tasa")
            .first()
        )
        if inversa and Decimal(str(inversa.valor_tasa)) > Decimal("0"):
            factor = Decimal("1") / Decimal(str(inversa.valor_tasa))

    if cache is not None:
        cache[key] = factor
    return factor


def _periodo_a_rango(periodo: str) -> tuple[date, date]:
    """Convierte 'YYYY-MM' en (date_inicio, date_fin) del mes completo."""
    try:
        año_str, mes_str = periodo.split("-")
        año, mes = int(año_str), int(mes_str)
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"Formato de período inválido: '{periodo}'. Use YYYY-MM.") from exc
    ultimo_dia = calendar.monthrange(año, mes)[1]
    return date(año, mes, 1), date(año, mes, ultimo_dia)


def _rif(obj, *campos) -> str:
    """Extrae el RIF del objeto probando varios nombres de campo."""
    for campo in campos:
        val = getattr(obj, campo, None)
        if val:
            return str(val)
    return ""


# ── TXT ventas ─────────────────────────────────────────────────────────────────


def _filas_libro_ventas(empresa, fecha_inicio: date, fecha_fin: date) -> list[list[str]]:
    """Extrae filas SENIAT de Libro de Ventas (Facturas Fiscales + ANULADA en 0.00 + ND + NC)."""
    from apps.ventas.models import FacturaFiscal, NotaCreditoFiscal, NotaDebitoFiscal

    rif_emisor = _rif(empresa, "identificador_fiscal", "rif")
    cache_tasas: dict = {}

    facturas = (
        FacturaFiscal.objects.filter(
            id_empresa=empresa,
            fecha_emision__gte=fecha_inicio,
            fecha_emision__lte=fecha_fin,
            estado__in=["EMITIDA", "PAGADA", "VENCIDA", "ANULADA"],
        )
        .select_related("id_cliente", "id_moneda")
        .order_by("fecha_emision", "numero_control")
    )
    notas_debito = (
        NotaDebitoFiscal.objects.filter(
            id_empresa=empresa,
            fecha_emision__gte=fecha_inicio,
            fecha_emision__lte=fecha_fin,
            estado__in=["EMITIDA", "APLICADA"],
            ambito="FISCAL",
            activo=True,
        )
        .select_related("id_cliente", "id_moneda")
        .order_by("fecha_emision", "numero_control")
    )
    notas_credito = (
        NotaCreditoFiscal.objects.filter(
            id_empresa=empresa,
            fecha_emision__gte=fecha_inicio,
            fecha_emision__lte=fecha_fin,
            estado__in=["EMITIDA", "APLICADA"],
            activo=True,
        )
        .select_related("id_cliente", "id_moneda", "id_factura_origen")
        .order_by("fecha_emision", "numero_control")
    )

    documentos: list[tuple[date, str, str, list[str]]] = []
    for f in facturas:
        rif_receptor = _rif(f.id_cliente, "rif", "identificador_fiscal")
        if f.estado == "ANULADA":
            base_ves = Decimal("0.00")
            iva_ves = Decimal("0.00")
            total_ves = Decimal("0.00")
        else:
            factor = _factor_conversion_ves(
                empresa, getattr(f, "id_moneda", None), getattr(f, "tasa_cambio", None), f.fecha_emision, cache_tasas
            )
            base_ves = _q2_dec(Decimal(str(f.base_imponible)) * factor)
            iva_ves = _q2_dec(Decimal(str(f.monto_iva)) * factor)
            total_ves = _q2_dec(Decimal(str(f.monto_total)) * factor)
        documentos.append(
            (
                f.fecha_emision,
                f.numero_control or "",
                f.numero_factura or "",
                [
                    rif_emisor,
                    rif_receptor,
                    str(f.fecha_emision),
                    f.numero_control,
                    f.numero_factura,
                    f"{base_ves:.2f}",
                    f"{iva_ves:.2f}",
                    f"{total_ves:.2f}",
                ],
            )
        )
    for nd in notas_debito:
        rif_receptor = _rif(nd.id_cliente, "rif", "identificador_fiscal")
        factor = _factor_conversion_ves(
            empresa, getattr(nd, "id_moneda", None), getattr(nd, "tasa_cambio", None), nd.fecha_emision, cache_tasas
        )
        base_ves = _q2_dec(Decimal(str(nd.base_imponible)) * factor)
        iva_ves = _q2_dec(Decimal(str(nd.monto_iva)) * factor)
        total_ves = _q2_dec(Decimal(str(nd.monto_total)) * factor)
        documentos.append(
            (
                nd.fecha_emision,
                nd.numero_control or "",
                nd.numero_nota_debito or "",
                [
                    rif_emisor,
                    rif_receptor,
                    str(nd.fecha_emision),
                    nd.numero_control,
                    nd.numero_nota_debito,
                    f"{base_ves:.2f}",
                    f"{iva_ves:.2f}",
                    f"{total_ves:.2f}",
                ],
            )
        )
    for nc in notas_credito:
        rif_receptor = _rif(nc.id_cliente, "rif", "identificador_fiscal")
        factor = _factor_conversion_ves(
            empresa, getattr(nc, "id_moneda", None), getattr(nc, "tasa_cambio", None), nc.fecha_emision, cache_tasas
        )
        base_ves = -abs(_q2_dec(Decimal(str(nc.base_imponible)) * factor))
        iva_ves = -abs(_q2_dec(Decimal(str(nc.monto_iva)) * factor))
        total_ves = -abs(_q2_dec(Decimal(str(nc.monto_total)) * factor))
        documentos.append(
            (
                nc.fecha_emision,
                nc.numero_control or "",
                nc.numero_nota_credito or "",
                [
                    rif_emisor,
                    rif_receptor,
                    str(nc.fecha_emision),
                    nc.numero_control,
                    nc.numero_nota_credito,
                    f"{base_ves:.2f}",
                    f"{iva_ves:.2f}",
                    f"{total_ves:.2f}",
                ],
            )
        )
    documentos.sort(key=lambda item: (item[0], item[1], item[2]))
    return [fila for _, _, _, fila in documentos]


def generar_libro_ventas_txt(empresa, fecha_inicio: date, fecha_fin: date) -> str:
    """
    Genera el libro de ventas en formato SENIAT TXT (pipe-delimited).

    Primera línea: cabecera de columnas.
    Líneas siguientes: una por cada factura o nota de débito fiscal en el rango.

        RIF_EMISOR|RIF_RECEPTOR|FECHA|NRO_CTRL|NRO_FAC|BASE_IMPONIBLE|IVA|TOTAL

    Devuelve solo la cabecera si no hay documentos fiscales en el rango.
    """
    cabecera = "RIF_EMISOR|RIF_RECEPTOR|FECHA|NRO_CTRL|NRO_FAC|BASE_IMPONIBLE|IVA|TOTAL"
    lineas = [cabecera, *("|".join(fila) for fila in _filas_libro_ventas(empresa, fecha_inicio, fecha_fin))]
    return "\n".join(lineas)


# ── TXT compras ────────────────────────────────────────────────────────────────


def _filas_libro_compras(empresa, fecha_inicio: date, fecha_fin: date) -> list[list[str]]:
    """Extrae filas SENIAT de Libro de Compras (excluye documentos gerenciales)."""
    from apps.compras.models import FacturaCompra

    rif_receptor = _rif(empresa, "identificador_fiscal", "rif")
    filas: list[list[str]] = []

    cache_tasas_c: dict = {}
    facturas_compra = (
        FacturaCompra.objects.filter(
            id_empresa=empresa,
            fecha_emision__gte=fecha_inicio,
            fecha_emision__lte=fecha_fin,
            ambito="FISCAL",
            activo=True,
        )
        .select_related("id_proveedor")
        .order_by("fecha_emision", "numero_factura")
    )
    for fc in facturas_compra:
        proveedor = fc.id_proveedor
        rif_emisor = _rif(proveedor, "identificador_fiscal", "rif") if proveedor is not None else ""
        factor_c = _factor_conversion_ves(
            empresa,
            getattr(fc, "id_moneda", None),
            getattr(fc, "tasa_cambio", None),
            fc.fecha_emision,
            cache_tasas_c,
        )
        total = _q2_dec(Decimal(str(fc.monto_total)) * factor_c)
        base = _q2_dec(Decimal(str(getattr(fc, "base_imponible", fc.monto_total))) * factor_c)
        iva = _q2_dec(Decimal(str(getattr(fc, "monto_iva", Decimal("0.00")))) * factor_c)
        filas.append(
            [
                rif_emisor,
                rif_receptor,
                str(fc.fecha_emision),
                str(getattr(fc, "numero_control", "")),
                str(fc.numero_factura),
                f"{base:.2f}",
                f"{iva:.2f}",
                f"{total:.2f}",
            ]
        )

    try:
        from apps.compras.models import FacturaProveedor  # type: ignore

        facturas_legacy = (
            FacturaProveedor.objects.filter(
                id_empresa=empresa,
                fecha_emision__gte=fecha_inicio,
                fecha_emision__lte=fecha_fin,
            )
            .select_related("id_proveedor")
            .order_by("fecha_emision")
        )
        for f in facturas_legacy:
            proveedor = f.id_proveedor
            rif_emisor = _rif(proveedor, "identificador_fiscal", "rif")
            base = Decimal(str(getattr(f, "base_imponible", 0)))
            iva = Decimal(str(getattr(f, "monto_iva", 0)))
            total = Decimal(str(getattr(f, "monto_total", 0)))
            filas.append(
                [
                    rif_emisor,
                    rif_receptor,
                    str(getattr(f, "fecha_emision", "")),
                    str(getattr(f, "numero_control", "")),
                    str(getattr(f, "numero_factura", "")),
                    f"{base:.2f}",
                    f"{iva:.2f}",
                    f"{total:.2f}",
                ]
            )
    except ImportError:
        pass

    return filas


def generar_libro_compras_txt(empresa, fecha_inicio: date, fecha_fin: date) -> str:
    """
    Genera el libro de compras en formato SENIAT TXT (pipe-delimited).
    Incluye únicamente compras con ``ambito='FISCAL'``.
    """
    cabecera = "RIF_EMISOR|RIF_RECEPTOR|FECHA|NRO_CTRL|NRO_FAC|BASE_IMPONIBLE|IVA|TOTAL"
    lineas = [cabecera, *("|".join(fila) for fila in _filas_libro_compras(empresa, fecha_inicio, fecha_fin))]
    return "\n".join(lineas)


# ── PDF helpers ────────────────────────────────────────────────────────────────


def _build_libro_pdf(
    *,
    titulo: str,
    empresa,
    fecha_inicio: date,
    fecha_fin: date,
    filas: list[list[str]],
) -> bytes:
    """Genera el PDF del libro fiscal con ReportLab."""
    from io import BytesIO

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title=titulo,
    )

    styles = getSampleStyleSheet()
    AZUL = colors.HexColor("#1a3a5c")
    GRIS = colors.HexColor("#f5f5f5")

    titulo_style = ParagraphStyle(
        "Titulo",
        parent=styles["Heading1"],
        fontSize=14,
        textColor=AZUL,
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "Sub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#555555"),
        spaceAfter=8,
    )

    nombre_empresa = getattr(empresa, "nombre_legal", None) or getattr(empresa, "nombre", "") or ""
    rif_empresa = _rif(empresa, "identificador_fiscal", "rif")
    periodo_str = f"{fecha_inicio.strftime('%d/%m/%Y')} — {fecha_fin.strftime('%d/%m/%Y')}"

    elementos = [
        Paragraph(titulo, titulo_style),
        Paragraph(f"{nombre_empresa}  |  RIF: {rif_empresa}  |  Período: {periodo_str}", sub_style),
        Spacer(1, 0.3 * cm),
    ]

    # Tabla de datos
    encabezados = ["RIF Emisor", "RIF Receptor", "Fecha", "N° Control", "N° Factura", "Base Imp.", "IVA", "Total"]
    data = [encabezados] + (filas if filas else [["(sin registros)", "", "", "", "", "", "", ""]])

    col_widths = [3.5 * cm, 3.5 * cm, 2.3 * cm, 2.8 * cm, 2.8 * cm, 3.2 * cm, 2.8 * cm, 3.2 * cm]
    tabla = Table(data, colWidths=col_widths, repeatRows=1)
    tabla.setStyle(
        TableStyle(
            [
                # Encabezado
                ("BACKGROUND", (0, 0), (-1, 0), AZUL),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                ("TOPPADDING", (0, 0), (-1, 0), 6),
                # Datos
                ("FONTSIZE", (0, 1), (-1, -1), 7.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS]),
                ("ALIGN", (5, 1), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 1), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 3),
            ]
        )
    )
    elementos.append(tabla)

    # Totales
    if filas:
        total_base = Decimal("0")
        total_iva = Decimal("0")
        total_total = Decimal("0")
        for fila in filas:
            try:
                total_base += Decimal(fila[5].replace(",", "."))
                total_iva += Decimal(fila[6].replace(",", "."))
                total_total += Decimal(fila[7].replace(",", "."))
            except (InvalidOperation, IndexError, AttributeError) as exc:
                # M-BUG-14: no tragar errores de parseo en cifras fiscales; un
                # total mal sumado descuadra el libro SENIAT. Se registra para
                # que Sentry lo capture (event_level=ERROR en prod).
                logger.error(
                    "libro SENIAT: fila con cifras inválidas, excluida del total: %r (%s)",
                    fila,
                    exc,
                )

        elementos.append(Spacer(1, 0.4 * cm))
        resumen_data = [
            ["", "", "", "", "TOTALES:", f"{total_base:.2f}", f"{total_iva:.2f}", f"{total_total:.2f}"],
        ]
        resumen = Table(resumen_data, colWidths=col_widths)
        resumen.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ALIGN", (4, 0), (-1, 0), "RIGHT"),
                    ("TEXTCOLOR", (0, 0), (-1, 0), AZUL),
                ]
            )
        )
        elementos.append(resumen)

    # Pie SENIAT
    elementos.append(Spacer(1, 0.6 * cm))
    pie_style = ParagraphStyle("Pie", parent=styles["Normal"], fontSize=6.5, textColor=colors.HexColor("#888888"))
    elementos.append(
        Paragraph(
            "Libro generado de conformidad con el Artículo 76 de la Ley del IVA y "
            "la Providencia Administrativa SNAT/2011/0071. "
            "La adulteración de libros fiscales es sancionada por el Código Orgánico Tributario.",
            pie_style,
        )
    )

    doc.build(elementos)
    return buffer.getvalue()


# ── PDF ventas ─────────────────────────────────────────────────────────────────


def generar_libro_ventas_pdf(empresa, fecha_inicio: date, fecha_fin: date) -> bytes:
    """Genera el PDF del libro de ventas SENIAT (Facturas Fiscales + Notas de Débito Fiscales)."""
    filas = _filas_libro_ventas(empresa, fecha_inicio, fecha_fin)
    nombre_empresa = getattr(empresa, "nombre_legal", None) or getattr(empresa, "nombre", "")
    return _build_libro_pdf(
        titulo=f"Libro de Ventas — {nombre_empresa}",
        empresa=empresa,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        filas=filas,
    )


# ── PDF compras ────────────────────────────────────────────────────────────────


def generar_libro_compras_pdf(empresa, fecha_inicio: date, fecha_fin: date) -> bytes:
    """Genera el PDF del libro de compras SENIAT (excluye documentos gerenciales)."""
    filas = _filas_libro_compras(empresa, fecha_inicio, fecha_fin)
    nombre_empresa = getattr(empresa, "nombre_legal", None) or getattr(empresa, "nombre", "")
    return _build_libro_pdf(
        titulo=f"Libro de Compras — {nombre_empresa}",
        empresa=empresa,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        filas=filas,
    )
