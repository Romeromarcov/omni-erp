"""Reportes PDF Operativos de Galpón y Ruta TMS (Plan 12 · Ola C).

Incluye:
1. ``generar_pdf_manifiesto_ruta``: Guía / Manifiesto Consolidado de Ruta con QR, vehículo, chofer,
   ayudante, precintos, alertas SADA/RCV/Licencia, paradas con documentos fiscales y Cajas+Unidades,
   y 3 recuadros de firma (*Despachador / Jefe de Almacén*, *Conductor Responsable*,
   *Auditoría / Vigilancia de Salida*).
2. ``generar_pdf_consolidado_carga``: Resumen Consolidado de Carga del Camión (Picking por SKU)
   ordenado por ubicación/categoría/SKU, con código de barras ``Code128``, ``unidades_por_caja``,
   Total Cajas + Unidades Sueltas y casilla ``[ ] Verificado``.
"""

from __future__ import annotations

import html
import io
import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Any
from urllib.parse import quote

from apps.inventario.empaque import etiqueta_resumen_totales, formatear_cajas_y_unidades

from .models import RutaDespacho
from .services_tms import (
    resolver_cliente_y_documentos_parada,
    resumen_empaque_parada,
    validar_cumplimiento_vial_ruta,
)

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_ASCII_CODE128_RE = re.compile(r"[^\x20-\x7e]+")


def _safe_filename(nombre: str, default: str = "reporte_ruta.pdf") -> str:
    """Sanitiza un nombre de archivo para Content-Disposition previniendo header injection."""
    limpio = _SAFE_FILENAME_RE.sub("_", str(nombre or "").strip())
    limpio = re.sub(r"\.{2,}", "_", limpio)
    limpio = re.sub(r"_+", "_", limpio).strip("._")
    if not limpio:
        return default
    if not limpio.lower().endswith(".pdf"):
        limpio = f"{limpio}.pdf"
    return limpio[:120]


def _ascii_code128(valor: str, fallback: str = "SIN-SKU") -> str:
    limpio = _ASCII_CODE128_RE.sub("", str(valor or "").strip())
    return (limpio or fallback)[:48]


def _formatear_dec(valor: Any, decimales: str = "0.01") -> str:
    try:
        dec = Decimal(str(valor or 0)).quantize(Decimal(decimales), rounding=ROUND_HALF_UP)
        return str(dec)
    except Exception:
        return "0.00"


def _construir_qr_drawing(contenido: str, size: float = 72.0):
    from reportlab.graphics.barcode.qr import QrCodeWidget
    from reportlab.graphics.shapes import Drawing

    qr_widget = QrCodeWidget(contenido or "OMNI-RUTA")
    bounds = qr_widget.getBounds()
    width = max(1.0, bounds[2] - bounds[0])
    height = max(1.0, bounds[3] - bounds[1])
    drawing = Drawing(size, size, transform=[size / width, 0, 0, size / height, 0, 0])
    drawing.add(qr_widget)
    return drawing


def _tabla_triple_firma(titulos: tuple[str, str, str], styles, colors, cm):
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, Table, TableStyle

    est_hdr = ParagraphStyle(
        "firma_hdr",
        parent=styles["Normal"],
        fontSize=7.5,
        leading=9,
        alignment=TA_CENTER,
        fontName="Helvetica-Bold",
    )
    est_pie = ParagraphStyle(
        "firma_pie",
        parent=styles["Normal"],
        fontSize=7.5,
        leading=9,
        alignment=TA_CENTER,
    )

    filas = [
        [Paragraph(html.escape(t), est_hdr) for t in titulos],
        ["\n\n\n", "\n\n\n", "\n\n\n"],
        [
            Paragraph("_______________________________<br/>Nombre, Cédula y Firma", est_pie),
            Paragraph("_______________________________<br/>Nombre, Cédula y Firma", est_pie),
            Paragraph("_______________________________<br/>Nombre, Cédula, Sello y Hora", est_pie),
        ],
    ]
    tabla = Table(filas, colWidths=[5.8 * cm, 5.8 * cm, 5.8 * cm])
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EFEFEF")),
                ("BOX", (0, 0), (0, -1), 0.75, colors.HexColor("#888888")),
                ("BOX", (1, 0), (1, -1), 0.75, colors.HexColor("#888888")),
                ("BOX", (2, 0), (2, -1), 0.75, colors.HexColor("#888888")),
                ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.HexColor("#BBBBBB")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tabla


def generar_pdf_manifiesto_ruta(ruta: RutaDespacho, *, base_url: str = "") -> bytes:
    """Genera el PDF de Guía / Manifiesto Consolidado de Ruta con QR, precintos, alertas y triple firma."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    from apps.core.pdf_membrete import construir_membrete_pdf, construir_pie_pdf, resolver_color_empresa

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=1.5 * cm,
        bottomMargin=1.8 * cm,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    est_celda = ParagraphStyle("celda_manif", parent=styles["Normal"], fontSize=8, leading=10)
    est_small = ParagraphStyle("small_manif", parent=styles["Normal"], fontSize=7.5, leading=9.5)

    empresa = ruta.id_empresa
    color_primario = resolver_color_empresa(empresa, default="#1B365D")
    story = construir_membrete_pdf(
        empresa,
        styles,
        titulo_documento="GUÍA / MANIFIESTO CONSOLIDADO DE RUTA",
    )

    limpio_base = (base_url or "").strip().rstrip("/")
    if ruta.token_acceso_qr:
        qr_rel = f"/despacho/portal-conductor?qr={quote(ruta.token_acceso_qr)}"
    else:
        qr_rel = f"/despacho/portal-conductor?ruta={quote(ruta.codigo)}"
    qr_target = f"{limpio_base}{qr_rel}" if limpio_base else qr_rel
    qr_draw = _construir_qr_drawing(qr_target, size=68.0)

    veh = ruta.id_vehiculo
    cond = ruta.id_conductor
    zona_txt = f"{ruta.id_zona.codigo} - {ruta.id_zona.nombre}" if ruta.id_zona else "General"
    almacen_txt = ruta.id_almacen_origen.nombre_almacen if ruta.id_almacen_origen_id else "Principal"
    veh_txt = f"{veh.placa} ({veh.marca_modelo} · {veh.tipo_vehiculo})" if veh else "Sin vehículo asignado"
    cond_txt = (
        f"{cond.nombre_completo} · C.I.: {cond.cedula} · Lic.: {cond.licencia_grado or 'N/A'}"
        if cond
        else "Sin conductor asignado"
    )
    ayudante_txt = (
        f"{ruta.ayudante_nombre} ({ruta.ayudante_cedula})".strip()
        if (ruta.ayudante_nombre or ruta.ayudante_cedula)
        else "No asignado"
    )
    precintos_txt = ruta.numeros_precinto.strip() if ruta.numeros_precinto else "Sin precintos registrados"
    guia_txt = ruta.guia_numero_control or "Pendiente / Interna"

    info_izq = [
        Paragraph(
            f"<b>Código de Ruta:</b> {html.escape(ruta.codigo)} &nbsp;&nbsp; "
            f"<b>Fecha:</b> {html.escape(str(ruta.fecha_ruta))} &nbsp;&nbsp; "
            f"<b>Estado:</b> {html.escape(ruta.get_estado_display())}",
            est_celda,
        ),
        Paragraph(
            f"<b>Almacén Origen:</b> {html.escape(almacen_txt)} &nbsp;&nbsp; "
            f"<b>Zona Logística:</b> {html.escape(zona_txt)} &nbsp;&nbsp; "
            f"<b>Control SENIAT:</b> {html.escape(guia_txt)}",
            est_celda,
        ),
        Paragraph(f"<b>Vehículo / Placa:</b> {html.escape(veh_txt)}", est_celda),
        Paragraph(f"<b>Conductor:</b> {html.escape(cond_txt)}", est_celda),
        Paragraph(
            f"<b>Ayudante:</b> {html.escape(ayudante_txt)} &nbsp;&nbsp; "
            f"<b>Precintos de Seguridad:</b> {html.escape(precintos_txt)}",
            est_celda,
        ),
    ]
    bloque_cab = Table(
        [[info_izq, [qr_draw, Paragraph("Acceso Portal Chofer (QR)", est_small)]]],
        colWidths=[14.2 * cm, 3.6 * cm],
    )
    bloque_cab.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#CCCCCC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "CENTER"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(bloque_cab)
    story.append(Spacer(1, 0.3 * cm))

    alertas = list(ruta.alertas_cumplimiento or [])
    if not alertas:
        alertas = validar_cumplimiento_vial_ruta(ruta, persistir=False)["alertas"]
    if alertas:
        lineas_alerta = "<br/>".join(f"• {html.escape(str(a.get('mensaje') or ''))}" for a in alertas[:8])
        t_alertas = Table(
            [
                [
                    Paragraph(
                        f"<b>CONTROL VIAL PREVENTIVO (RCV / SADA / INTT / LICENCIA):</b><br/>{lineas_alerta}",
                        est_small,
                    )
                ]
            ],
            colWidths=[17.8 * cm],
        )
        t_alertas.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF8E1")),
                    ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#F59E0B")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(t_alertas)
        story.append(Spacer(1, 0.3 * cm))

    paradas = list(
        ruta.paradas.filter(activo=True)
        .select_related(
            "id_despacho",
            "id_despacho__id_nota_venta",
            "id_despacho__id_nota_venta__id_cliente",
            "id_despacho__id_pedido",
            "id_despacho__id_pedido__id_cliente",
            "id_direccion_cliente",
            "id_direccion_cliente__id_cliente",
        )
        .prefetch_related("id_despacho__detalles__id_producto", "id_despacho__detalles__id_unidad_medida")
        .order_by("secuencia")
    )

    filas_paradas: list[list[Any]] = [
        ["#", "Cliente / RIF", "Dirección de Entrega", "Documentos Fiscales", "Bultos (Cj + Und)", "Peso Kg"]
    ]
    total_cajas = 0
    total_sueltas = Decimal("0")
    total_peso = Decimal("0")
    clientes_unicos: set[str] = set()

    for par in paradas:
        info_cli = resolver_cliente_y_documentos_parada(par)
        emp_par = resumen_empaque_parada(par)
        total_cajas += int(emp_par["total_cajas"])
        total_sueltas += Decimal(str(emp_par["total_unidades_sueltas"]))
        peso_par = Decimal(str(emp_par["peso_total_kg"]))
        total_peso += peso_par
        clientes_unicos.add(info_cli["id_cliente"] or par.direccion_texto or str(par.pk))

        rif_str = (
            f"<br/><font size='7'>RIF: {html.escape(info_cli['cliente_rif'])}</font>"
            if info_cli["cliente_rif"]
            else ""
        )
        docs_str = ", ".join(info_cli["documentos"]) or par.id_despacho.numero_despacho
        filas_paradas.append(
            [
                str(par.secuencia),
                Paragraph(f"<b>{html.escape(info_cli['cliente_nombre'])}</b>{rif_str}", est_celda),
                Paragraph(html.escape((par.direccion_texto or "")[:140]), est_small),
                Paragraph(html.escape(docs_str), est_small),
                Paragraph(f"<b>{html.escape(emp_par['etiqueta_empaque'])}</b>", est_celda),
                _formatear_dec(peso_par),
            ]
        )

    if not paradas:
        filas_paradas.append(["-", "Sin paradas registradas en la ruta", "-", "-", "0 und", "0.00"])

    etiqueta_total = etiqueta_resumen_totales(total_cajas, total_sueltas)
    filas_paradas.append(
        [
            "",
            Paragraph(f"<b>TOTALES ({len(clientes_unicos)} cliente(s) / {len(paradas)} parada(s))</b>", est_celda),
            "",
            "",
            Paragraph(f"<b>{html.escape(etiqueta_total)}</b>", est_celda),
            f"{_formatear_dec(total_peso)}",
        ]
    )

    t_paradas = Table(
        filas_paradas,
        colWidths=[0.9 * cm, 4.4 * cm, 5.1 * cm, 3.2 * cm, 2.5 * cm, 1.7 * cm],
        repeatRows=1,
    )
    t_paradas.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), color_primario),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#F4F6F8")),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (-1, 1), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(t_paradas)
    story.append(Spacer(1, 0.35 * cm))

    if ruta.observaciones:
        story.append(Paragraph(f"<b>Observaciones de Ruta:</b> {html.escape(ruta.observaciones)}", est_small))
        story.append(Spacer(1, 0.25 * cm))

    story.append(
        _tabla_triple_firma(
            (
                "Despachador / Jefe de Almacén",
                "Conductor Responsable",
                "Auditoría / Vigilancia de Salida",
            ),
            styles,
            colors,
            cm,
        )
    )
    story.extend(
        construir_pie_pdf(
            empresa,
            styles,
            nota_extra=f"Manifiesto Consolidado {ruta.codigo} — Generado por Omni ERP.",
        )
    )

    doc.build(story)
    return buffer.getvalue()


def _obtener_mapa_ubicaciones_productos(ruta: RutaDespacho, producto_ids: list[Any]) -> dict[str, str]:
    """Obtiene el primer código de ubicación física en el almacén de origen para ordenar el picking."""
    if not producto_ids or not ruta.id_almacen_origen_id:
        return {}
    try:
        from apps.almacenes.models import StockUbicacion

        ubicaciones: dict[str, str] = {}
        qs = (
            StockUbicacion.objects.filter(
                id_empresa_id=ruta.id_empresa_id,
                id_almacen_id=ruta.id_almacen_origen_id,
                id_producto_id__in=producto_ids,
                cantidad_disponible__gt=Decimal("0"),
            )
            .select_related("id_ubicacion")
            .order_by("id_ubicacion__codigo_ubicacion")
        )
        for su in qs:
            pid = str(su.id_producto_id)
            if pid not in ubicaciones:
                ubicaciones[pid] = str(su.id_ubicacion.codigo_ubicacion or "")
        return ubicaciones
    except Exception:
        return {}


def generar_pdf_consolidado_carga(ruta: RutaDespacho) -> bytes:
    """Genera el PDF de Resumen Consolidado de Carga del Camión (Picking por SKU + Code128)."""
    from reportlab.graphics.barcode.code128 import Code128
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    from apps.core.pdf_membrete import construir_membrete_pdf, construir_pie_pdf, resolver_color_empresa

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=1.5 * cm,
        bottomMargin=1.8 * cm,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    est_celda = ParagraphStyle("celda_carga", parent=styles["Normal"], fontSize=8, leading=10)
    est_small = ParagraphStyle("small_carga", parent=styles["Normal"], fontSize=7.5, leading=9.5)

    empresa = ruta.id_empresa
    color_primario = resolver_color_empresa(empresa, default="#1B365D")
    story = construir_membrete_pdf(
        empresa,
        styles,
        titulo_documento="RESUMEN CONSOLIDADO DE CARGA DEL CAMIÓN (PICKING POR SKU)",
    )

    veh = ruta.id_vehiculo
    cond = ruta.id_conductor
    barcode_ruta = Code128(_ascii_code128(ruta.codigo, "RUTA"), barHeight=0.65 * cm, barWidth=0.9)

    cab_tabla = Table(
        [
            [
                [
                    Paragraph(
                        f"<b>Ruta:</b> {html.escape(ruta.codigo)} &nbsp;&nbsp; "
                        f"<b>Fecha:</b> {html.escape(str(ruta.fecha_ruta))} &nbsp;&nbsp; "
                        f"<b>Almacén:</b> {html.escape(ruta.id_almacen_origen.nombre_almacen if ruta.id_almacen_origen_id else '')}",
                        est_celda,
                    ),
                    Paragraph(
                        f"<b>Vehículo:</b> {html.escape(veh.placa if veh else 'Sin asignar')} &nbsp;&nbsp; "
                        f"<b>Chofer:</b> {html.escape(cond.nombre_completo if cond else 'Sin asignar')} &nbsp;&nbsp; "
                        f"<b>Precintos:</b> {html.escape(ruta.numeros_precinto or 'N/A')}",
                        est_celda,
                    ),
                ],
                barcode_ruta,
            ]
        ],
        colWidths=[12.3 * cm, 5.5 * cm],
    )
    cab_tabla.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#CCCCCC")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (1, 0), (1, 0), "CENTER"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(cab_tabla)
    story.append(Spacer(1, 0.35 * cm))

    paradas = list(
        ruta.paradas.filter(activo=True)
        .select_related("id_despacho")
        .prefetch_related(
            "id_despacho__detalles__id_producto__id_categoria",
            "id_despacho__detalles__id_unidad_medida",
        )
        .order_by("secuencia")
    )

    acumulado_sku: dict[str, dict[str, Any]] = {}
    prod_ids: list[Any] = []
    for par in paradas:
        for det in par.id_despacho.detalles.all():
            prod = det.id_producto
            pid = str(det.id_producto_id)
            if pid not in acumulado_sku:
                prod_ids.append(det.id_producto_id)
                cat = getattr(prod, "id_categoria", None)
                um = getattr(det, "id_unidad_medida", None) or getattr(prod, "id_unidad_medida_base", None)
                acumulado_sku[pid] = {
                    "id_producto": pid,
                    "sku": str(getattr(prod, "sku", "") or f"PROD-{pid[:6]}"),
                    "codigo_barras": str(getattr(prod, "codigo_barras", "") or getattr(prod, "sku", "") or "SKU"),
                    "nombre": str(getattr(prod, "nombre_producto", "") or ""),
                    "categoria": str(getattr(cat, "nombre_categoria", "") or "General"),
                    "unidad_medida": str(getattr(um, "abreviatura", "") or "UND"),
                    "unidades_por_caja": max(1, int(getattr(prod, "unidades_por_caja", 1) or 1)),
                    "peso_unitario_kg": Decimal(str(getattr(prod, "peso_unitario_kg", None) or 0)),
                    "cantidad_total": Decimal("0"),
                }
            acumulado_sku[pid]["cantidad_total"] += Decimal(str(det.cantidad_despachada or 0))

    ubicaciones_map = _obtener_mapa_ubicaciones_productos(ruta, prod_ids)
    items_ordenados = sorted(
        acumulado_sku.values(),
        key=lambda it: (
            ubicaciones_map.get(it["id_producto"], "ZZZ"),
            it["categoria"].lower(),
            it["sku"].lower(),
        ),
    )

    filas_sku: list[list[Any]] = [
        [
            "Ubic. / Cat.",
            "SKU / Código de Barras (Code128)",
            "Descripción del Producto",
            "Und/Cj",
            "Cajas + Sueltas",
            "Total Und",
            "Verificado",
        ]
    ]

    gran_total_cajas = 0
    gran_total_sueltas = Decimal("0")
    gran_total_unidades = Decimal("0")
    gran_total_peso = Decimal("0")

    for it in items_ordenados:
        emp = formatear_cajas_y_unidades(it["cantidad_total"], it["unidades_por_caja"])
        gran_total_cajas += int(emp["cajas"])
        gran_total_sueltas += Decimal(str(emp["unidades_sueltas"]))
        gran_total_unidades += it["cantidad_total"]
        gran_total_peso += it["cantidad_total"] * it["peso_unitario_kg"]

        ubic = ubicaciones_map.get(it["id_producto"]) or "GALPÓN"
        codigo_barra_val = _ascii_code128(it["codigo_barras"] or it["sku"], "SKU")
        bc_flow = Code128(codigo_barra_val, barHeight=0.45 * cm, barWidth=0.72)

        filas_sku.append(
            [
                Paragraph(f"<b>{html.escape(ubic)}</b><br/>{html.escape(it['categoria'][:22])}", est_small),
                [Paragraph(f"<b>{html.escape(it['sku'])}</b>", est_small), bc_flow],
                Paragraph(html.escape(it["nombre"]), est_celda),
                str(it["unidades_por_caja"]),
                Paragraph(f"<b>{html.escape(emp['etiqueta'])}</b>", est_celda),
                f"{_formatear_dec(it['cantidad_total'])} {it['unidad_medida']}",
                "[   ] Verificado",
            ]
        )

    if not items_ordenados:
        filas_sku.append(["-", "Sin productos en la ruta", "-", "1", "0 und", "0.00", "[   ] Verificado"])

    filas_sku.append(
        [
            "",
            Paragraph(f"<b>TOTAL CONSOLIDADO ({len(items_ordenados)} SKU)</b>", est_celda),
            Paragraph(f"Peso Total: <b>{_formatear_dec(gran_total_peso)} Kg</b>", est_small),
            "",
            Paragraph(
                f"<b>{html.escape(etiqueta_resumen_totales(gran_total_cajas, gran_total_sueltas))}</b>",
                est_celda,
            ),
            f"{_formatear_dec(gran_total_unidades)}",
            "",
        ]
    )

    t_carga = Table(
        filas_sku,
        colWidths=[2.1 * cm, 4.2 * cm, 4.4 * cm, 1.2 * cm, 2.3 * cm, 1.8 * cm, 1.8 * cm],
        repeatRows=1,
    )
    t_carga.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), color_primario),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 7.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#F4F6F8")),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("ALIGN", (3, 1), (3, -1), "CENTER"),
                ("ALIGN", (5, 1), (6, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(t_carga)
    story.append(Spacer(1, 0.4 * cm))

    story.append(
        _tabla_triple_firma(
            (
                "Despachador / Jefe de Almacén",
                "Montacarguista / Chequeador",
                "Conductor Responsable",
            ),
            styles,
            colors,
            cm,
        )
    )
    story.extend(
        construir_pie_pdf(
            empresa,
            styles,
            nota_extra=f"Consolidado de Carga {ruta.codigo} — Generado por Omni ERP.",
        )
    )

    doc.build(story)
    return buffer.getvalue()
