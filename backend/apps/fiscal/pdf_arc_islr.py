"""Generador del Certificado Anual ARC de ISLR (Art. 24 Decreto 1.808 Venezuela)."""

from __future__ import annotations

import html
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO
from typing import Any

from .services_retenciones import RetencionFiscalError, _normalizar_rif, _q2

_DOS_DEC = Decimal("0.01")

MESES_ES: tuple[tuple[int, str], ...] = (
    (1, "Enero"),
    (2, "Febrero"),
    (3, "Marzo"),
    (4, "Abril"),
    (5, "Mayo"),
    (6, "Junio"),
    (7, "Julio"),
    (8, "Agosto"),
    (9, "Septiembre"),
    (10, "Octubre"),
    (11, "Noviembre"),
    (12, "Diciembre"),
)


def resolver_sujeto_arc(
    empresa: Any,
    *,
    rif_sujeto: str | None = None,
    contacto_id: Any = None,
    proveedor_id: Any = None,
) -> Any:
    """Resuelve el ``core.Contacto`` del sujeto retenido dentro de ``empresa``."""
    from apps.core.models import Contacto
    from apps.proveedores.models import Proveedor

    if contacto_id:
        cto = Contacto.objects.filter(pk=contacto_id, id_empresa=empresa).first()
        if cto is None:
            raise RetencionFiscalError("El contacto indicado para el ARC no existe en la empresa activa.")
        return cto

    if proveedor_id:
        prov = Proveedor.objects.select_related("contacto").filter(pk=proveedor_id, id_empresa=empresa).first()
        if prov is None or prov.contacto is None:
            raise RetencionFiscalError("El proveedor indicado para el ARC no existe o no tiene contacto asociado.")
        return prov.contacto

    rif_raw = str(rif_sujeto or "").replace("\x00", "").strip()
    if not rif_raw:
        raise RetencionFiscalError("Debe indicar rif_sujeto, contacto o proveedor_id para generar el ARC anual.")

    rif_norm = _normalizar_rif(rif_raw)
    candidatos = Contacto.objects.filter(id_empresa=empresa)
    exacto = candidatos.filter(rif__iexact=rif_raw).first()
    if exacto is not None:
        return exacto
    for c in candidatos.exclude(rif=""):
        if _normalizar_rif(c.rif) == rif_norm:
            return c
    raise RetencionFiscalError(f"No se encontró sujeto retenido con RIF '{rif_raw}' en la empresa activa.")


def construir_resumen_arc_anual(
    empresa: Any,
    anio: int,
    *,
    contacto: Any,
    tipo_operacion: str = "COMPRA",
) -> dict[str, Any]:
    """Agrupa mes a mes (Enero..Diciembre) todas las retenciones ISLR activas del ejercicio fiscal ``anio``."""
    from .models import ComprobanteRetencionISLR

    if anio < 2000 or anio > 2100:
        raise RetencionFiscalError("El año fiscal del ARC debe estar entre 2000 y 2100.")
    if getattr(contacto, "id_empresa_id", None) != empresa.pk:
        raise RetencionFiscalError("El contacto no pertenece a la empresa activa.")

    tipo_op = str(tipo_operacion or "COMPRA").strip().upper()
    comprobantes = list(
        ComprobanteRetencionISLR.objects.filter(
            id_empresa=empresa,
            contacto=contacto,
            tipo_operacion=tipo_op,
            estado="EMITIDO",
            activo=True,
            fecha_emision__year=anio,
        )
        .select_related("concepto")
        .order_by("fecha_emision", "numero_comprobante")
    )

    por_mes: dict[int, dict[str, Any]] = {
        num: {
            "mes": num,
            "nombre_mes": nombre,
            "cantidad_comprobantes": 0,
            "base_pagada": Decimal("0.00"),
            "impuesto_retenido": Decimal("0.00"),
        }
        for num, nombre in MESES_ES
    }

    for comp in comprobantes:
        m = comp.fecha_emision.month
        bucket = por_mes[m]
        bucket["cantidad_comprobantes"] += 1
        bucket["base_pagada"] = (bucket["base_pagada"] + Decimal(str(comp.monto_operacion))).quantize(
            _DOS_DEC, rounding=ROUND_HALF_UP
        )
        bucket["impuesto_retenido"] = (bucket["impuesto_retenido"] + Decimal(str(comp.monto_retenido))).quantize(
            _DOS_DEC, rounding=ROUND_HALF_UP
        )

    acum_base = Decimal("0.00")
    acum_ret = Decimal("0.00")
    meses_detalle: list[dict[str, Any]] = []
    for num, _nombre in MESES_ES:
        b = por_mes[num]
        acum_base = (acum_base + b["base_pagada"]).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
        acum_ret = (acum_ret + b["impuesto_retenido"]).quantize(_DOS_DEC, rounding=ROUND_HALF_UP)
        meses_detalle.append(
            {
                **b,
                "acumulado_base": acum_base,
                "acumulado_retenido": acum_ret,
            }
        )

    return {
        "anio": anio,
        "empresa": empresa,
        "contacto": contacto,
        "tipo_operacion": tipo_op,
        "meses": meses_detalle,
        "total_comprobantes": len(comprobantes),
        "total_base_anual": acum_base,
        "total_retenido_anual": acum_ret,
    }


def generar_pdf_arc_anual(
    empresa: Any,
    anio: int,
    *,
    contacto: Any = None,
    rif_sujeto: str | None = None,
    contacto_id: Any = None,
    proveedor_id: Any = None,
    tipo_operacion: str = "COMPRA",
) -> bytes:
    """Genera PDF ReportLab del Comprobante Anual de Retención ISLR (ARC — Art. 24 Decreto 1.808)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    cto = contacto or resolver_sujeto_arc(
        empresa,
        rif_sujeto=rif_sujeto,
        contacto_id=contacto_id,
        proveedor_id=proveedor_id,
    )
    resumen = construir_resumen_arc_anual(empresa, anio, contacto=cto, tipo_operacion=tipo_operacion)

    emp_nombre = html.escape(str(getattr(empresa, "nombre_legal", "") or getattr(empresa, "nombre_comercial", "")))
    emp_rif = html.escape(_normalizar_rif(getattr(empresa, "identificador_fiscal", "")))
    emp_dir = html.escape(str(getattr(empresa, "direccion_fiscal", "") or getattr(empresa, "direccion", "") or "—"))

    cto_nombre = html.escape(str(getattr(cto, "nombre_completo", None) or getattr(cto, "nombre", "")))
    cto_rif = html.escape(_normalizar_rif(getattr(cto, "rif", "")))
    cto_dir = html.escape(str(getattr(cto, "direccion", "") or "—"))

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
    )
    styles = getSampleStyleSheet()
    azul = colors.HexColor("#003366")
    gris = colors.HexColor("#f4f6f8")

    tit_style = ParagraphStyle("arc_tit", parent=styles["Title"], fontSize=12.5, textColor=azul, spaceAfter=2)
    sub_style = ParagraphStyle("arc_sub", parent=styles["Normal"], fontSize=9, alignment=1, spaceAfter=8)
    cell_style = ParagraphStyle("arc_cell", parent=styles["Normal"], fontSize=8.5, leading=11)

    elems: list[Any] = [
        Paragraph("<b>COMPROBANTE DE RETENCIÓN ANUAL DE IMPUESTO SOBRE LA RENTA (ARC)</b>", tit_style),
        Paragraph(
            f"Art. 24 Decreto N° 1.808 · Período Fiscal: <b>01/01/{anio} al 31/12/{anio}</b>",
            sub_style,
        ),
    ]

    partes = Table(
        [
            [
                Paragraph(
                    f"<b>DATOS DEL AGENTE DE RETENCIÓN</b><br/>"
                    f"Razón Social: {emp_nombre}<br/>"
                    f"R.I.F.: {emp_rif}<br/>"
                    f"Dirección: {emp_dir}",
                    cell_style,
                ),
                Paragraph(
                    f"<b>DATOS DEL SUJETO RETENIDO (BENEFICIARIO)</b><br/>"
                    f"Nombre / Razón Social: {cto_nombre}<br/>"
                    f"R.I.F. / Cédula: {cto_rif}<br/>"
                    f"Dirección: {cto_dir}",
                    cell_style,
                ),
            ]
        ],
        colWidths=[9 * cm, 9 * cm],
    )
    partes.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), gris),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elems.extend([partes, Spacer(1, 0.4 * cm)])

    rows: list[list[str]] = [
        [
            "Mes",
            "Comprobantes",
            "Base Pagada / Abonada (VES)",
            "ISLR Retenido Mes (VES)",
            "Base Acumulada (VES)",
            "ISLR Acumulado (VES)",
        ]
    ]
    for m in resumen["meses"]:
        rows.append(
            [
                f"{m['mes']:02d} - {m['nombre_mes']}",
                str(m["cantidad_comprobantes"]),
                _q2(m["base_pagada"]),
                _q2(m["impuesto_retenido"]),
                _q2(m["acumulado_base"]),
                _q2(m["acumulado_retenido"]),
            ]
        )
    rows.append(
        [
            "TOTAL ANUAL (VES)",
            str(resumen["total_comprobantes"]),
            _q2(resumen["total_base_anual"]),
            _q2(resumen["total_retenido_anual"]),
            _q2(resumen["total_base_anual"]),
            _q2(resumen["total_retenido_anual"]),
        ]
    )

    tabla_meses = Table(rows, colWidths=[3.3 * cm, 2.2 * cm, 3.3 * cm, 3.1 * cm, 3.1 * cm, 3.0 * cm])
    tabla_meses.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), azul),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), gris),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.lightgrey),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elems.extend([tabla_meses, Spacer(1, 1.2 * cm)])

    firmas = Table(
        [
            ["________________________________________", "________________________________________"],
            ["Firma y Sello del Agente de Retención", "Firma del Beneficiario / Sujeto Retenido"],
        ],
        colWidths=[9 * cm, 9 * cm],
    )
    firmas.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ]
        )
    )
    elems.append(firmas)

    doc.build(elems)
    return buf.getvalue()
