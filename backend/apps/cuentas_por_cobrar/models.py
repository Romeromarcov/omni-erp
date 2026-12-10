from decimal import Decimal

from django.db import models
from django.db.models import Q

from apps.crm.models import Cliente


class CuentaPorCobrar(models.Model):
    # ADR-009 / Plan D-D1: la FK a crm.Cliente es OPCIONAL. Una cuenta por cobrar
    # puede nacer de una fuente externa (p. ej. Odoo vía Integration Hub) sin que
    # exista un crm.Cliente en Omni. En ese caso se identifica al deudor con
    # `cliente_externo_id` (mismo patrón string-flexible que GestionCobranza) y
    # se denormaliza el nombre en `cliente_nombre`. Una de las dos formas de
    # identificación es obligatoria (ver CheckConstraint).
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.CASCADE,
        related_name="cuentas_por_cobrar",
        null=True,
        blank=True,
    )
    cliente_externo_id = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text="ID del deudor en la fuente externa (p. ej. partner_id de Odoo). "
        "Se usa cuando no hay FK a crm.Cliente.",
    )
    cliente_externo_nombre = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Nombre del deudor denormalizado (fuente externa sin crm.Cliente).",
    )
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    fecha_emision = models.DateField()
    fecha_vencimiento = models.DateField()
    empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, null=True, blank=True)
    referencia_externa = models.CharField(max_length=100, null=True, blank=True)
    documento_json = models.JSONField(null=True, blank=True)
    tipo_operacion = models.CharField(max_length=50, null=True, blank=True)
    fecha_cierre_estimada = models.DateField(null=True, blank=True)
    estado = models.CharField(
        max_length=20,
        choices=[("pendiente", "Pendiente"), ("pagada", "Pagada"), ("vencida", "Vencida"), ("parcial", "Parcial")],
        default="pendiente",
    )
    descripcion = models.TextField(blank=True, null=True)
    id_moneda = models.ForeignKey(
        "finanzas.Moneda",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cuentas_por_cobrar",
    )
    tasa_cambio = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        default=Decimal("1.000000"),
        null=True,
        blank=True,
    )
    id_factura_fiscal = models.ForeignKey(
        "ventas.FacturaFiscal",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cuentas_por_cobrar",
    )
    es_cargo_igtf = models.BooleanField(
        default=False,
        help_text="Cargo diferido fijo en VES por IGTF 3% (no re-indexable a USD aunque varíe la tasa).",
    )

    class Meta:
        constraints = [
            # Integridad: toda CxC identifica a su deudor por FK o por id externo.
            models.CheckConstraint(
                condition=Q(cliente__isnull=False) | ~Q(cliente_externo_id=""),
                name="cxc_cliente_o_externo_requerido",
            ),
        ]

    @property
    def saldo_pendiente_actual(self) -> Decimal:
        """Saldo pendiente actual en la moneda de la CuentaPorCobrar (>= 0.00)."""
        from decimal import ROUND_HALF_UP

        from django.db.models import Sum

        if self.estado == "pagada":
            return Decimal("0.00")
        total_abonado = getattr(self, "total_abonado_agg", None)
        if total_abonado is None:
            total_abonado = self.abonos.aggregate(t=Sum("monto"))["t"] or Decimal("0.00")
        restante = (Decimal(str(self.monto)) - Decimal(str(total_abonado))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return max(Decimal("0.00"), restante)

    @property
    def retencion_iva_esperada(self) -> Decimal:
        """Retención de IVA esperada aún no aplicada para clientes Contribuyentes Especiales."""
        from decimal import ROUND_HALF_UP

        from apps.fiscal.models import ComprobanteRetencionIVA, LineaComprobanteRetencionIVA
        from apps.ventas.models import FacturaFiscal

        if self.estado == "pagada" or self.es_cargo_igtf:
            return Decimal("0.00")
        saldo = self.saldo_pendiente_actual
        if saldo <= Decimal("0.00"):
            return Decimal("0.00")

        pct_ret = Decimal("0.00")
        if self.cliente_id and self.cliente and getattr(self.cliente, "contacto_id", None):
            cto = self.cliente.contacto
            if cto is not None:
                pct_cfg = Decimal(str(getattr(cto, "porcentaje_retencion_iva", None) or "0"))
                if pct_cfg > Decimal("0"):
                    pct_ret = pct_cfg
                elif getattr(cto, "tipo_contribuyente", "") == "ESPECIAL" or getattr(
                    cto, "es_agente_retencion_iva", False
                ):
                    pct_ret = Decimal("75.00")

        doc_json = self.documento_json if isinstance(self.documento_json, dict) else {}
        if pct_ret <= Decimal("0") and doc_json.get("porcentaje_retencion_iva"):
            try:
                pct_ret = Decimal(str(doc_json["porcentaje_retencion_iva"]))
            except Exception:
                pct_ret = Decimal("0.00")

        if pct_ret <= Decimal("0"):
            return Decimal("0.00")

        factura = self.id_factura_fiscal
        if factura is None and doc_json.get("id_factura") and self.empresa_id:
            factura = FacturaFiscal.objects.filter(
                pk=doc_json["id_factura"],
                id_empresa_id=self.empresa_id,
            ).first()

        if factura is not None:
            ya_aplicada = (
                ComprobanteRetencionIVA.objects.filter(
                    id_empresa_id=self.empresa_id,
                    factura_venta=factura,
                    tipo_operacion="VENTA",
                    estado="EMITIDO",
                    activo=True,
                ).exists()
                or LineaComprobanteRetencionIVA.objects.filter(
                    id_empresa_id=self.empresa_id,
                    factura_venta=factura,
                    activo=True,
                    comprobante__tipo_operacion="VENTA",
                    comprobante__estado="EMITIDO",
                    comprobante__activo=True,
                ).exists()
            )
            if ya_aplicada:
                return Decimal("0.00")

            iva_doc = Decimal(str(factura.monto_iva or "0"))
            if self.id_moneda_id and factura.id_moneda_id and self.id_moneda_id != factura.id_moneda_id:
                tasa_f = Decimal(str(factura.tasa_cambio or "1"))
                cxc_iso = (getattr(self.id_moneda, "codigo_iso", "") or "").upper()
                fac_iso = (getattr(factura.id_moneda, "codigo_iso", "") or "").upper()
                if tasa_f > Decimal("0"):
                    if cxc_iso == "VES" and fac_iso != "VES":
                        iva_doc = iva_doc * tasa_f
                    elif cxc_iso != "VES" and fac_iso == "VES":
                        iva_doc = iva_doc / tasa_f
        elif doc_json.get("monto_iva"):
            try:
                iva_doc = Decimal(str(doc_json["monto_iva"]))
            except Exception:
                iva_doc = Decimal("0")
        else:
            iva_doc = Decimal("0")

        if iva_doc <= Decimal("0"):
            return Decimal("0.00")
        return (iva_doc * pct_ret / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @property
    def saldo_neto_cobrar_sin_retencion(self) -> Decimal:
        """Saldo líquido a cobrar en calle descontando la retención de IVA esperada pendiente."""
        from decimal import ROUND_HALF_UP

        saldo = self.saldo_pendiente_actual
        esperada = self.retencion_iva_esperada
        return max(Decimal("0.00"), (saldo - esperada).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    @property
    def cliente_ref(self) -> str:
        """
        Identificador agnóstico del deudor: el id de la FK crm.Cliente si existe,
        o el id externo (Odoo) en su defecto. Es el valor que usan los providers
        de cartera y los eventos, sin importar el origen.
        """
        if self.cliente_id:
            return str(self.cliente_id)
        return self.cliente_externo_id or ""

    @property
    def cliente_display(self) -> str:
        """Nombre legible del deudor (razón social del FK o nombre externo)."""
        if self.cliente_id and self.cliente:
            return getattr(self.cliente, "razon_social", "") or str(self.cliente)
        return self.cliente_externo_nombre or self.cliente_externo_id or "—"

    def __str__(self):
        return f"{self.cliente_display} - {self.monto} ({self.estado})"


# Modelo AbonoCxC movido aquí para evitar import circular
from apps.core.models import Usuarios


class AbonoCxC(models.Model):
    referencia_externa = models.CharField(max_length=100, null=True, blank=True)
    documento_json = models.JSONField(null=True, blank=True)
    cuenta_por_cobrar = models.ForeignKey(CuentaPorCobrar, on_delete=models.CASCADE, related_name="abonos")
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    fecha_abono = models.DateField(auto_now_add=True)
    usuario = models.ForeignKey(Usuarios, on_delete=models.SET_NULL, null=True, blank=True)
    descripcion = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Abono de {self.monto} a {self.cuenta_por_cobrar}"
