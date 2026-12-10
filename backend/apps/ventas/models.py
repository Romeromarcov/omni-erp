from decimal import Decimal
from typing import Any

from apps.core.base_models import AMBITO_CONTABLE_CHOICES
from apps.core.uuid import uuid7

from django.db import models


class Pedido(models.Model):
    id_pedido = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE)
    id_cliente = models.ForeignKey("crm.Cliente", on_delete=models.CASCADE)
    id_caja_fisica = models.ForeignKey(
        "finanzas.CajaFisica",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pedidos",
        help_text="Caja física donde se realizó el pedido.",
    )
    # Enlaces entre documentos
    id_cotizacion_origen = models.ForeignKey(
        "Cotizacion", on_delete=models.SET_NULL, null=True, blank=True, related_name="pedidos_derivados"
    )
    id_almacen_reserva = models.ForeignKey(
        "almacenes.Almacen",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pedidos_reservados",
        help_text="Almacén asignado para reserva de inventario al confirmar el pedido.",
    )
    convertido_a_nota_venta = models.BooleanField(default=False)
    id_nota_venta_resultante = models.ForeignKey(
        "NotaVenta", on_delete=models.SET_NULL, null=True, blank=True, related_name="pedido_origen"
    )

    # 1.G — Comisiones: vendedor que tomó el pedido. Opcional (mostrador sin
    # vendedor asignado); PROTECT para no perder trazabilidad de comisiones.
    id_vendedor = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="pedidos_como_vendedor",
        help_text="Vendedor que tomó el pedido (base del cálculo de comisiones).",
    )

    referencia_externa = models.CharField(max_length=100, null=True, blank=True)
    documento_json = models.JSONField(null=True, blank=True)
    tipo_operacion = models.CharField(max_length=50, null=True, blank=True)
    fecha_cierre_estimada = models.DateField(null=True, blank=True)
    numero_pedido = models.CharField(max_length=50)
    fecha_pedido = models.DateField()
    estado = models.CharField(
        max_length=30,
        choices=[
            ("PENDIENTE", "Pendiente"),
            ("ENVIADO", "Enviado"),
            ("APROBADO", "Aprobado"),
            ("PARCIALMENTE_ENTREGADO", "Parcialmente Entregado"),
            ("ENTREGADO", "Entregado"),
            ("RECHAZADO", "Rechazado"),
            ("ANULADO", "Anulado"),
        ],
        default="PENDIENTE",
    )
    descuento_global_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    descuento_global_monto = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    observaciones = models.TextField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.numero_pedido

    class Meta:
        db_table = "ventas_pedido"
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        ordering = ["-fecha_pedido"]
        unique_together = [["id_empresa", "numero_pedido"]]
        indexes = [
            models.Index(fields=["id_empresa", "estado"]),
            models.Index(fields=["fecha_pedido"]),
        ]


class DetallePedido(models.Model):
    id_detalle_pedido = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_pedido = models.ForeignKey(Pedido, related_name="detalles", on_delete=models.CASCADE)
    id_producto = models.ForeignKey("inventario.Producto", on_delete=models.CASCADE)
    id_unidad_medida = models.ForeignKey(
        "inventario.UnidadMedida",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="detalles_pedido",
    )
    cantidad = models.DecimalField(max_digits=18, decimal_places=4)
    cantidad_entregada = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    precio_unitario = models.DecimalField(max_digits=18, decimal_places=4)
    descuento_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    descuento_monto = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    subtotal = models.DecimalField(max_digits=18, decimal_places=4)
    observaciones = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "ventas_detalle_pedido"
        verbose_name = "Detalle de Pedido"
        verbose_name_plural = "Detalles de Pedido"

    def __str__(self):
        return f"{self.id_pedido.numero_pedido} - {self.id_producto.nombre_producto}"


class NotaVenta(models.Model):
    id_nota_venta = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE)
    id_cliente = models.ForeignKey("crm.Cliente", on_delete=models.CASCADE)
    # Enlaces entre documentos
    id_cotizacion_origen = models.ForeignKey(
        "Cotizacion", on_delete=models.SET_NULL, null=True, blank=True, related_name="notas_venta_derivadas"
    )
    id_pedido_origen = models.ForeignKey(
        "Pedido", on_delete=models.SET_NULL, null=True, blank=True, related_name="notas_venta_derivadas"
    )
    id_almacen_reserva = models.ForeignKey(
        "almacenes.Almacen",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notas_venta_reservadas",
    )
    convertido_a_factura = models.BooleanField(default=False)
    id_factura_resultante = models.ForeignKey(
        "FacturaFiscal", on_delete=models.SET_NULL, null=True, blank=True, related_name="nota_venta_origen"
    )

    # 1.G — Comisiones: vendedor de la venta. Se copia del pedido origen al
    # convertir, o se asigna directo en venta sin pedido. PROTECT: con comisión
    # devengada el vendedor no puede borrarse sin resolverla.
    id_vendedor = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="notas_venta_como_vendedor",
        help_text="Vendedor de la venta; al entregar se devenga su comisión.",
    )

    referencia_externa = models.CharField(max_length=100, null=True, blank=True)
    documento_json = models.JSONField(null=True, blank=True)
    numero_nota = models.CharField(max_length=50)
    fecha_nota = models.DateField()
    estado = models.CharField(
        max_length=30,
        choices=[
            ("BORRADOR", "Borrador"),
            ("PARCIALMENTE_ENTREGADA", "Parcialmente Entregada"),
            ("ENTREGADA", "Entregada"),
            ("FACTURADA", "Facturada"),
            ("ANULADA", "Anulada"),
        ],
        default="BORRADOR",
    )
    descuento_global_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    descuento_global_monto = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    observaciones = models.TextField(null=True, blank=True)
    ambito = models.CharField(
        max_length=12,
        choices=AMBITO_CONTABLE_CHOICES,
        default="GERENCIAL",
        db_index=True,
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.numero_nota

    class Meta:
        db_table = "ventas_nota_venta"
        verbose_name = "Nota de Venta"
        verbose_name_plural = "Notas de Venta"
        ordering = ["-fecha_nota"]
        unique_together = [["id_empresa", "numero_nota"]]
        indexes = [
            models.Index(fields=["id_empresa", "estado"]),
        ]


class DetalleNotaVenta(models.Model):
    id_detalle_nota_venta = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_nota_venta = models.ForeignKey(NotaVenta, related_name="detalles", on_delete=models.CASCADE)
    id_producto = models.ForeignKey("inventario.Producto", on_delete=models.CASCADE)
    id_unidad_medida = models.ForeignKey(
        "inventario.UnidadMedida",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="detalles_nota_venta",
    )
    cantidad = models.DecimalField(max_digits=18, decimal_places=4)
    cantidad_entregada = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    precio_unitario = models.DecimalField(max_digits=18, decimal_places=4)
    descuento_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    descuento_monto = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    subtotal = models.DecimalField(max_digits=18, decimal_places=4)
    observaciones = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "ventas_detalle_nota_venta"
        verbose_name = "Detalle de Nota de Venta"
        verbose_name_plural = "Detalles de Nota de Venta"

    def __str__(self):
        return f"{self.id_nota_venta.numero_nota} - {self.id_producto.nombre_producto}"


class FacturaFiscal(models.Model):
    id_factura = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE)
    id_cliente = models.ForeignKey("crm.Cliente", on_delete=models.CASCADE)
    # Enlaces entre documentos
    id_cotizacion_origen = models.ForeignKey(
        "Cotizacion", on_delete=models.SET_NULL, null=True, blank=True, related_name="facturas_derivadas"
    )
    id_pedido_origen = models.ForeignKey(
        "Pedido", on_delete=models.SET_NULL, null=True, blank=True, related_name="facturas_derivadas"
    )
    id_nota_venta_origen = models.ForeignKey(
        "NotaVenta", on_delete=models.SET_NULL, null=True, blank=True, related_name="facturas_derivadas"
    )
    notas_venta_consolidadas: Any = models.ManyToManyField(
        "NotaVenta", blank=True, related_name="facturas_consolidadas"
    )

    # Campos fiscales específicos
    numero_control = models.CharField(max_length=50, help_text="Número de control compartido con notas de crédito")
    numero_factura = models.CharField(max_length=50, help_text="Número individual de la factura")
    fecha_emision = models.DateField()
    fecha_vencimiento = models.DateField(null=True, blank=True)

    # Montos
    base_imponible = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    descuento_global_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    descuento_global_monto = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    monto_iva = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    monto_igtf = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    monto_total = models.DecimalField(max_digits=18, decimal_places=4)

    # Moneda e impuestos
    id_moneda = models.ForeignKey("finanzas.Moneda", on_delete=models.CASCADE, related_name="facturas_fiscales")
    tasa_cambio = models.DecimalField(max_digits=18, decimal_places=4, default=1.00)

    estado = models.CharField(
        max_length=20,
        choices=[
            ("BORRADOR", "Borrador"),
            ("EMITIDA", "Emitida"),
            ("VENCIDA", "Vencida"),
            ("PAGADA", "Pagada"),
            ("ANULADA", "Anulada"),
        ],
        default="BORRADOR",
    )

    # Control de inventario fiscal separado
    afecta_inventario_fiscal = models.BooleanField(default=True)

    referencia_externa = models.CharField(max_length=100, null=True, blank=True)
    documento_json = models.JSONField(null=True, blank=True)
    observaciones = models.TextField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ventas_factura_fiscal"
        verbose_name = "Factura Fiscal"
        verbose_name_plural = "Facturas Fiscales"
        unique_together = [["id_empresa", "numero_factura"], ["id_empresa", "numero_control"]]

    def __str__(self):
        return f"{self.numero_factura} (Control: {self.numero_control})"


class Cotizacion(models.Model):
    id_cotizacion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="cotizaciones")
    id_cliente = models.ForeignKey("crm.Cliente", on_delete=models.CASCADE, related_name="cotizaciones")
    # Enlaces entre documentos
    id_cotizacion_origen = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="cotizaciones_derivadas"
    )
    convertido_a_pedido = models.BooleanField(default=False)
    id_pedido_resultante = models.ForeignKey(
        "Pedido", on_delete=models.SET_NULL, null=True, blank=True, related_name="cotizacion_origen"
    )

    referencia_externa = models.CharField(max_length=100, null=True, blank=True)
    documento_json = models.JSONField(null=True, blank=True)
    numero_cotizacion = models.CharField(max_length=50)
    fecha_cotizacion = models.DateField()
    fecha_vencimiento = models.DateField()
    estado = models.CharField(
        max_length=30,
        choices=[
            ("BORRADOR", "Borrador"),
            ("ENVIADA", "Enviada"),
            ("ACEPTADA", "Aceptada"),
            ("RECHAZADA", "Rechazada"),
            ("VENCIDA", "Vencida"),
            ("ANULADA", "Anulada"),
        ],
        default="BORRADOR",
    )
    monto_total = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    descuento_global_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    descuento_global_monto = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    id_moneda = models.ForeignKey("finanzas.Moneda", on_delete=models.CASCADE, related_name="cotizaciones")
    observaciones = models.TextField(null=True, blank=True)
    condiciones_comerciales = models.TextField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ventas_cotizacion"
        verbose_name = "Cotización"
        verbose_name_plural = "Cotizaciones"
        unique_together = [["id_empresa", "numero_cotizacion"]]

    def __str__(self):
        return self.numero_cotizacion


class DetalleCotizacion(models.Model):
    id_detalle_cotizacion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_cotizacion = models.ForeignKey("Cotizacion", related_name="detalles", on_delete=models.CASCADE)
    id_producto = models.ForeignKey(
        "inventario.Producto", on_delete=models.CASCADE, related_name="detalles_cotizacion"
    )
    id_variante = models.ForeignKey(
        "inventario.VarianteProducto",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="detalles_cotizacion",
    )
    cantidad = models.DecimalField(max_digits=18, decimal_places=4)
    precio_unitario = models.DecimalField(max_digits=18, decimal_places=4)
    descuento_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    descuento_monto = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    subtotal = models.DecimalField(max_digits=18, decimal_places=4)
    observaciones = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "ventas_detalle_cotizacion"
        verbose_name = "Detalle de Cotización"
        verbose_name_plural = "Detalles de Cotización"

    def __str__(self):
        return f"{self.id_cotizacion.numero_cotizacion} - {self.id_producto.nombre_producto}"


class DetalleFacturaFiscal(models.Model):
    id_detalle_factura = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_factura = models.ForeignKey("FacturaFiscal", related_name="detalles", on_delete=models.CASCADE)
    id_producto = models.ForeignKey(
        "inventario.Producto", on_delete=models.CASCADE, related_name="detalles_factura_fiscal"
    )
    id_variante = models.ForeignKey(
        "inventario.VarianteProducto",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="detalles_factura_fiscal",
    )
    cantidad = models.DecimalField(max_digits=18, decimal_places=4)
    precio_unitario = models.DecimalField(max_digits=18, decimal_places=4)
    descuento_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    descuento_monto = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    subtotal = models.DecimalField(max_digits=18, decimal_places=4)
    monto_impuesto = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    total_linea = models.DecimalField(max_digits=18, decimal_places=4)
    observaciones = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "ventas_detalle_factura_fiscal"
        verbose_name = "Detalle de Factura Fiscal"
        verbose_name_plural = "Detalles de Factura Fiscal"

    def __str__(self):
        return f"{self.id_factura.numero_factura} - {self.id_producto.nombre_producto}"


class NotaCreditoVenta(models.Model):
    id_nota_credito = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="notas_credito_venta")
    id_cliente = models.ForeignKey("crm.Cliente", on_delete=models.CASCADE, related_name="notas_credito")
    id_factura_origen = models.ForeignKey(
        "FacturaFiscal", on_delete=models.CASCADE, null=True, blank=True, related_name="notas_credito_venta"
    )
    numero_nota_credito = models.CharField(max_length=50)
    fecha_emision = models.DateField()
    motivo = models.CharField(
        max_length=20,
        choices=[
            ("DEVOLUCION", "Devolución"),
            ("DESCUENTO", "Descuento"),
            ("ERROR_FACTURACION", "Error de Facturación"),
            ("ANULACION", "Anulación"),
            ("OTRO", "Otro"),
        ],
    )
    monto_total = models.DecimalField(max_digits=18, decimal_places=4)
    id_moneda = models.ForeignKey("finanzas.Moneda", on_delete=models.CASCADE, related_name="notas_credito_venta")
    estado = models.CharField(
        max_length=20,
        choices=[("BORRADOR", "Borrador"), ("EMITIDA", "Emitida"), ("APLICADA", "Aplicada"), ("ANULADA", "Anulada")],
        default="BORRADOR",
    )
    observaciones = models.TextField(null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ventas_nota_credito_venta"
        verbose_name = "Nota de Crédito de Venta"
        verbose_name_plural = "Notas de Crédito de Venta"
        unique_together = [["id_empresa", "numero_nota_credito"]]

    def __str__(self):
        return self.numero_nota_credito


class DetalleNotaCreditoVenta(models.Model):
    id_detalle_nota_credito = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_nota_credito = models.ForeignKey("NotaCreditoVenta", related_name="detalles", on_delete=models.CASCADE)
    id_producto = models.ForeignKey(
        "inventario.Producto", on_delete=models.CASCADE, related_name="detalles_nota_credito"
    )
    id_variante = models.ForeignKey(
        "inventario.VarianteProducto",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="detalles_nota_credito",
    )
    cantidad = models.DecimalField(max_digits=18, decimal_places=4)
    precio_unitario = models.DecimalField(max_digits=18, decimal_places=4)
    subtotal = models.DecimalField(max_digits=18, decimal_places=4)
    monto_impuesto = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    total_linea = models.DecimalField(max_digits=18, decimal_places=4)
    observaciones = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "ventas_detalle_nota_credito_venta"
        verbose_name = "Detalle de Nota de Crédito"
        verbose_name_plural = "Detalles de Nota de Crédito"

    def __str__(self):
        return f"{self.id_nota_credito.numero_nota_credito} - {self.id_producto.nombre_producto}"


class DevolucionVenta(models.Model):
    id_devolucion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="devoluciones_venta")
    id_cliente = models.ForeignKey("crm.Cliente", on_delete=models.CASCADE, related_name="devoluciones")
    id_factura_origen = models.ForeignKey(
        "FacturaFiscal", on_delete=models.CASCADE, null=True, blank=True, related_name="devoluciones"
    )
    # 1.G — devoluciones POS: la venta de mostrador es una NotaVenta (la factura
    # solo existe si la venta se fiscalizó). Este enlace permite acumular lo
    # devuelto por línea de la venta original ("no devolver más de lo vendido").
    id_nota_venta_origen = models.ForeignKey(
        "NotaVenta", on_delete=models.CASCADE, null=True, blank=True, related_name="devoluciones"
    )
    # Nota de crédito generada automáticamente por la devolución
    id_nota_credito_generada = models.OneToOneField(
        "NotaCreditoVenta", on_delete=models.SET_NULL, null=True, blank=True, related_name="devolucion_origen"
    )

    numero_devolucion = models.CharField(max_length=50)
    fecha_devolucion = models.DateField()
    motivo_devolucion = models.CharField(
        max_length=20,
        choices=[
            ("DEFECTO", "Defecto"),
            ("GARANTIA", "Garantía"),
            ("ERROR_ENTREGA", "Error de Entrega"),
            ("CAMBIO_CLIENTE", "Cambio de Cliente"),
            ("VENCIMIENTO", "Vencimiento"),
            ("OTRO", "Otro"),
        ],
    )
    estado = models.CharField(
        max_length=20,
        choices=[
            ("PENDIENTE", "Pendiente"),
            ("APROBADA", "Aprobada"),
            ("PROCESADA", "Procesada"),
            ("RECHAZADA", "Rechazada"),
            ("ANULADA", "Anulada"),
        ],
        default="PENDIENTE",
    )
    monto_total = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    id_moneda = models.ForeignKey("finanzas.Moneda", on_delete=models.CASCADE, related_name="devoluciones_venta")
    observaciones = models.TextField(null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ventas_devolucion_venta"
        verbose_name = "Devolución de Venta"
        verbose_name_plural = "Devoluciones de Venta"
        unique_together = [["id_empresa", "numero_devolucion"]]

    def __str__(self):
        return self.numero_devolucion


class DetalleDevolucionVenta(models.Model):
    id_detalle_devolucion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_devolucion = models.ForeignKey("DevolucionVenta", related_name="detalles", on_delete=models.CASCADE)
    id_producto = models.ForeignKey(
        "inventario.Producto", on_delete=models.CASCADE, related_name="detalles_devolucion"
    )
    id_variante = models.ForeignKey(
        "inventario.VarianteProducto",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="detalles_devolucion",
    )
    cantidad_devuelta = models.DecimalField(max_digits=18, decimal_places=4)
    precio_unitario = models.DecimalField(max_digits=18, decimal_places=4)
    subtotal = models.DecimalField(max_digits=18, decimal_places=4)
    estado_producto = models.CharField(
        max_length=20,
        choices=[("BUENO", "Bueno"), ("DEFECTUOSO", "Defectuoso"), ("VENCIDO", "Vencido"), ("DAÑADO", "Dañado")],
    )
    accion_inventario = models.CharField(
        max_length=20,
        choices=[
            ("REINTEGRAR", "Reintegrar a Stock"),
            ("CUARENTENA", "Enviar a Cuarentena"),
            ("DESCARTAR", "Descartar"),
            ("REPARAR", "Enviar a Reparación"),
        ],
    )
    observaciones = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "ventas_detalle_devolucion_venta"
        verbose_name = "Detalle de Devolución"
        verbose_name_plural = "Detalles de Devolución"

    def __str__(self):
        return f"{self.id_devolucion.numero_devolucion} - {self.id_producto.nombre_producto}"


class NotaCreditoFiscal(models.Model):
    id_nota_credito_fiscal = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE)
    id_cliente = models.ForeignKey("crm.Cliente", on_delete=models.CASCADE)

    # Enlaces fiscales - cada NC fiscal posee su propio número de control secuencial SENIAT
    id_factura_origen = models.ForeignKey(
        "FacturaFiscal", on_delete=models.CASCADE, related_name="notas_credito_fiscal"
    )
    numero_control = models.CharField(
        max_length=50, help_text="Número de control único secuencial de la nota de crédito fiscal"
    )
    numero_nota_credito = models.CharField(max_length=50, help_text="Número individual de la nota de crédito")

    fecha_emision = models.DateField()
    fecha_vencimiento = models.DateField(null=True, blank=True)

    # Montos
    base_imponible = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    monto_iva = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    monto_total = models.DecimalField(max_digits=18, decimal_places=4)

    # Moneda e impuestos
    id_moneda = models.ForeignKey("finanzas.Moneda", on_delete=models.CASCADE, related_name="notas_credito_fiscal")
    tasa_cambio = models.DecimalField(max_digits=18, decimal_places=4, default=1.00)

    # Motivo fiscal
    motivo = models.CharField(
        max_length=25,
        choices=[
            ("DEVOLUCION", "Devolución"),
            ("DESCUENTO", "Descuento"),
            ("DIFERENCIA_CAMBIARIA", "Diferencia Cambiaria"),
            ("ERROR_FACTURACION", "Error de Facturación"),
            ("ANULACION", "Anulación"),
            ("AJUSTE_PRECIO", "Ajuste de Precio"),
            ("OTRO", "Otro"),
        ],
    )

    # Estado fiscal
    estado = models.CharField(
        max_length=20,
        choices=[("BORRADOR", "Borrador"), ("EMITIDA", "Emitida"), ("APLICADA", "Aplicada"), ("ANULADA", "Anulada")],
        default="BORRADOR",
    )

    # Control de inventario fiscal separado
    afecta_inventario_fiscal = models.BooleanField(default=True)

    referencia_externa = models.CharField(max_length=100, null=True, blank=True)
    documento_json = models.JSONField(null=True, blank=True)
    observaciones = models.TextField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ventas_nota_credito_fiscal"
        verbose_name = "Nota de Crédito Fiscal"
        verbose_name_plural = "Notas de Crédito Fiscal"
        unique_together = [["id_empresa", "numero_nota_credito"]]

    def __str__(self):
        return f"{self.numero_nota_credito} (Control: {self.numero_control})"


class DetalleNotaCreditoFiscal(models.Model):
    id_detalle_nota_credito = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_nota_credito_fiscal = models.ForeignKey("NotaCreditoFiscal", related_name="detalles", on_delete=models.CASCADE)
    id_producto = models.ForeignKey(
        "inventario.Producto",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="detalles_nota_credito_fiscal",
    )
    id_variante = models.ForeignKey(
        "inventario.VarianteProducto",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="detalles_nota_credito_fiscal",
    )
    descripcion = models.CharField(max_length=255, blank=True, default="")
    alicuota_iva = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("16.00"))
    cantidad = models.DecimalField(max_digits=18, decimal_places=4)
    precio_unitario = models.DecimalField(max_digits=18, decimal_places=4)
    descuento_porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    descuento_monto = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    subtotal = models.DecimalField(max_digits=18, decimal_places=4)
    monto_impuesto = models.DecimalField(max_digits=18, decimal_places=4, default=0.00)
    total_linea = models.DecimalField(max_digits=18, decimal_places=4)
    observaciones = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "ventas_detalle_nota_credito_fiscal"
        verbose_name = "Detalle de Nota de Crédito Fiscal"
        verbose_name_plural = "Detalles de Nota de Crédito Fiscal"

    def __str__(self):
        desc = self.id_producto.nombre_producto if self.id_producto else (self.descripcion or "Concepto Fiscal")
        return f"{self.id_nota_credito_fiscal.numero_nota_credito} - {desc}"


class NotaDebitoFiscal(models.Model):
    """Nota de débito fiscal emitida sobre una FacturaFiscal (Plan 09 §2.2)."""

    MOTIVOS_CHOICES = [
        ("INTERES_MORA", "Interés de Mora"),
        ("DIFERENCIA_CAMBIARIA", "Diferencia Cambiaria"),
        ("AJUSTE_PRECIO", "Ajuste de Precio"),
        ("CARGO_ADICIONAL", "Cargo Adicional"),
        ("ERROR_FACTURACION", "Error de Facturación"),
        ("OTRO", "Otro"),
    ]
    ESTADOS_CHOICES = [
        ("BORRADOR", "Borrador"),
        ("EMITIDA", "Emitida"),
        ("APLICADA", "Aplicada"),
        ("ANULADA", "Anulada"),
    ]

    id_nota_debito_fiscal = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="notas_debito_fiscal")
    id_cliente = models.ForeignKey("crm.Cliente", on_delete=models.CASCADE, related_name="notas_debito_fiscal")
    id_factura_origen = models.ForeignKey(
        "FacturaFiscal", on_delete=models.CASCADE, related_name="notas_debito_fiscal"
    )
    numero_control = models.CharField(
        max_length=50,
        blank=True,
        default="",
        help_text="Número de control compartido o asignado",
    )
    numero_nota_debito = models.CharField(
        max_length=50,
        blank=True,
        default="",
        help_text="Número individual de la nota de débito",
    )
    fecha_emision = models.DateField()
    fecha_vencimiento = models.DateField(null=True, blank=True)

    base_imponible = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.00"))
    monto_iva = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.00"))
    monto_total = models.DecimalField(max_digits=18, decimal_places=4)

    id_moneda = models.ForeignKey("finanzas.Moneda", on_delete=models.CASCADE, related_name="notas_debito_fiscal")
    tasa_cambio = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal("1.000000"))
    motivo = models.CharField(max_length=25, choices=MOTIVOS_CHOICES, default="AJUSTE_PRECIO")
    estado = models.CharField(max_length=20, choices=ESTADOS_CHOICES, default="BORRADOR")
    ambito = models.CharField(
        max_length=12,
        choices=AMBITO_CONTABLE_CHOICES,
        default="FISCAL",
        db_index=True,
    )

    observaciones = models.TextField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ventas_nota_debito_fiscal"
        verbose_name = "Nota de Débito Fiscal"
        verbose_name_plural = "Notas de Débito Fiscal"
        constraints = [
            models.UniqueConstraint(
                fields=["id_empresa", "numero_nota_debito"],
                condition=~models.Q(numero_nota_debito=""),
                name="uniq_ventas_nd_fiscal_empresa_numero",
            ),
        ]
        indexes = [models.Index(fields=["id_empresa", "estado", "fecha_emision"])]

    def __str__(self):
        return f"{self.numero_nota_debito} (Control: {self.numero_control})"


class DetalleNotaDebitoFiscal(models.Model):
    """Línea de detalle de una NotaDebitoFiscal (con producto opcional)."""

    id_detalle_nota_debito = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_nota_debito_fiscal = models.ForeignKey("NotaDebitoFiscal", related_name="detalles", on_delete=models.CASCADE)
    id_producto = models.ForeignKey(
        "inventario.Producto",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="detalles_nota_debito_fiscal",
    )
    descripcion = models.CharField(max_length=255, blank=True, default="")
    cantidad = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("1.0000"))
    precio_unitario = models.DecimalField(max_digits=18, decimal_places=4)
    alicuota_iva = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("16.00"))
    subtotal = models.DecimalField(max_digits=18, decimal_places=4)
    monto_impuesto = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.00"))
    total_linea = models.DecimalField(max_digits=18, decimal_places=4)
    observaciones = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "ventas_detalle_nota_debito_fiscal"
        verbose_name = "Detalle de Nota de Débito Fiscal"
        verbose_name_plural = "Detalles de Nota de Débito Fiscal"

    def __str__(self):
        desc = self.id_producto.nombre_producto if self.id_producto else self.descripcion
        return f"{self.id_nota_debito_fiscal.numero_nota_debito} - {desc}"


# ── Listas de Precios (M4) ────────────────────────────────────────────────────


class ListaPrecio(models.Model):
    """
    Lista de precios por empresa. Lista con es_referencia=True es la Lista 1 —
    siempre visible en documentos CxC como precio de referencia.
    """

    id_lista = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="listas_precio")
    nombre = models.CharField(max_length=100)
    codigo = models.CharField(max_length=20, help_text="Código corto, ej: LISTA1, LISTA2, MAYOREO")
    es_referencia = models.BooleanField(
        default=False,
        help_text="Lista 1: precio base visible en todos los documentos CxC.",
    )
    id_moneda = models.ForeignKey("finanzas.Moneda", on_delete=models.CASCADE, related_name="listas_precio")
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ventas_lista_precio"
        unique_together = [["id_empresa", "codigo"]]
        verbose_name = "Lista de Precios"
        verbose_name_plural = "Listas de Precios"

    def __str__(self):
        return f"{self.nombre} ({self.codigo})"


class DetallePrecio(models.Model):
    """
    Precio de un producto en una lista. Soporta vigencia por fechas.
    """

    id_detalle = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_lista = models.ForeignKey(ListaPrecio, on_delete=models.CASCADE, related_name="detalles")
    id_producto = models.ForeignKey("inventario.Producto", on_delete=models.CASCADE, related_name="precios_lista")
    precio = models.DecimalField(max_digits=18, decimal_places=4)
    precio_minimo = models.DecimalField(max_digits=18, decimal_places=4, default=0)
    vigente_desde = models.DateField(null=True, blank=True)
    vigente_hasta = models.DateField(null=True, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "ventas_detalle_precio"
        unique_together = [["id_lista", "id_producto"]]
        verbose_name = "Detalle de Precio"
        verbose_name_plural = "Detalles de Precio"

    def __str__(self):
        return f"{self.id_producto.nombre_producto} @ {self.id_lista.codigo}: {self.precio}"


class ReglaPrecioDinamico(models.Model):
    """Regla componible de precios dinámicos VE por moneda de pago, brecha cambiaria, zona, segmento o volumen (Plan 09 §3.1)."""

    TIPO_FACTOR_CHOICES = [
        ("MONEDA_PAGO", "Moneda / Medio de Pago"),
        ("ZONA", "Zona / Ruta"),
        ("SEGMENTO", "Segmento / Canal"),
        ("VOLUMEN", "Volumen / Cantidad"),
        ("BRECHA_CAMBIARIA", "Brecha Cambiaria"),
    ]
    MODO_CALCULO_CHOICES = [
        ("MULTIPLICADOR", "Multiplicador directo"),
        ("PORCENTAJE", "Ajuste porcentual (+/- %)"),
        ("BRECHA_TASA", "Ajuste automático por brecha entre tasa referencia y BCV"),
    ]

    id_regla = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="reglas_precio_dinamico")
    nombre = models.CharField(max_length=120)
    codigo = models.CharField(max_length=40)
    tipo_factor = models.CharField(max_length=25, choices=TIPO_FACTOR_CHOICES)
    clave_condicion = models.CharField(
        max_length=60,
        blank=True,
        default="",
        help_text="Valor a emparejar según tipo_factor (ej: USD, VES, USDT, CARABOBO, MAYORISTA). Vacío = aplica a todos.",
    )
    categoria = models.ForeignKey(
        "inventario.CategoriaProducto",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reglas_precio_dinamico",
    )
    producto = models.ForeignKey(
        "inventario.Producto",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reglas_precio_dinamico",
    )
    cantidad_minima = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    modo_calculo = models.CharField(max_length=20, choices=MODO_CALCULO_CHOICES, default="PORCENTAJE")
    valor_factor = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        default=Decimal("0.000000"),
        help_text="Multiplicador (ej 0.90), % (ej -10 o +15), o % de traslado de la brecha en BRECHA_TASA (0..100).",
    )
    codigo_tipo_tasa_referencia = models.CharField(
        max_length=30,
        blank=True,
        default="",
        help_text="Código TipoTasaCambio de referencia para BRECHA_TASA (ej PARALELO, BINANCE_P2P).",
    )
    prioridad = models.PositiveSmallIntegerField(default=100)
    acumulable = models.BooleanField(default=True)
    vigente_desde = models.DateField(null=True, blank=True)
    vigente_hasta = models.DateField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ventas_regla_precio_dinamico"
        verbose_name = "Regla de Precio Dinámico"
        verbose_name_plural = "Reglas de Precio Dinámico"
        unique_together = [["id_empresa", "codigo"]]
        ordering = ["prioridad", "fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "activo", "prioridad"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad_minima__gte=0),
                name="regla_precio_cantidad_minima_gte_0",
            ),
        ]

    def __str__(self):
        return f"{self.codigo} ({self.tipo_factor}: {self.modo_calculo} {self.valor_factor})"


# ── Comisiones de vendedores (1.G + Plan 09 3.3) ──────────────────────────────


class EsquemaComision(models.Model):
    """
    Esquema de comisión de un vendedor en una empresa: % base sobre el subtotal
    de la venta (sin impuestos), con override opcional por categoría de producto
    (EsquemaComisionCategoria), vigencia por fechas y modalidad (ENTREGA o COBRO_EFECTIVO).

    Resolución al devengar: esquema activo del vendedor vigente a la fecha de la
    nota; si hay varios, gana el de ``vigente_desde`` más reciente.
    """

    MODALIDAD_DEVENGO_CHOICES = [
        ("ENTREGA", "Al entregar / facturar"),
        ("COBRO_EFECTIVO", "Al cobrar efectivamente"),
    ]

    id_esquema_comision = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="esquemas_comision")
    vendedor = models.ForeignKey("core.Usuarios", on_delete=models.PROTECT, related_name="esquemas_comision")
    # Porcentaje: convención Decimal(7,4) del proyecto (omni-decimal-money).
    porcentaje_base = models.DecimalField(
        max_digits=7,
        decimal_places=4,
        help_text="Porcentaje de comisión sobre el subtotal sin impuestos (0–100).",
    )
    modalidad_devengo = models.CharField(
        max_length=20,
        choices=MODALIDAD_DEVENGO_CHOICES,
        default="ENTREGA",
    )
    porcentaje_cobro_divisa = models.DecimalField(
        max_digits=7,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Porcentaje cuando el cobro efectivo ocurre en divisa (0–100).",
    )
    porcentaje_cobro_bs = models.DecimalField(
        max_digits=7,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Porcentaje cuando el cobro efectivo ocurre en moneda local VES/Bs (0–100).",
    )
    meta_mensual_monto = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Meta mensual acumulada de base comisionable para bono adicional.",
    )
    bono_meta_porcentaje = models.DecimalField(
        max_digits=7,
        decimal_places=4,
        default=Decimal("0.0000"),
        help_text="Porcentaje de bono adicional al alcanzar la meta mensual (0–100).",
    )
    vigente_desde = models.DateField(null=True, blank=True)
    vigente_hasta = models.DateField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ventas_esquema_comision"
        verbose_name = "Esquema de Comisión"
        verbose_name_plural = "Esquemas de Comisión"
        indexes = [
            models.Index(fields=["id_empresa", "vendedor", "activo"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(porcentaje_base__gte=0) & models.Q(porcentaje_base__lte=100),
                name="esquema_comision_porcentaje_0_100",
            ),
            models.CheckConstraint(
                condition=models.Q(porcentaje_cobro_divisa__isnull=True)
                | (models.Q(porcentaje_cobro_divisa__gte=0) & models.Q(porcentaje_cobro_divisa__lte=100)),
                name="esquema_comision_divisa_0_100",
            ),
            models.CheckConstraint(
                condition=models.Q(porcentaje_cobro_bs__isnull=True)
                | (models.Q(porcentaje_cobro_bs__gte=0) & models.Q(porcentaje_cobro_bs__lte=100)),
                name="esquema_comision_bs_0_100",
            ),
            models.CheckConstraint(
                condition=models.Q(bono_meta_porcentaje__gte=0) & models.Q(bono_meta_porcentaje__lte=100),
                name="esquema_comision_bono_meta_0_100",
            ),
            models.CheckConstraint(
                condition=models.Q(meta_mensual_monto__gte=0),
                name="esquema_comision_meta_gte_0",
            ),
        ]

    def __str__(self):
        return f"Comisión {self.porcentaje_base}% — {self.vendedor}"


class EsquemaComisionCategoria(models.Model):
    """Override del porcentaje de un esquema para una categoría de producto."""

    id_esquema_comision_categoria = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    esquema = models.ForeignKey(EsquemaComision, on_delete=models.CASCADE, related_name="overrides_categoria")
    categoria = models.ForeignKey(
        "inventario.CategoriaProducto",
        on_delete=models.CASCADE,
        related_name="overrides_comision",
    )
    porcentaje = models.DecimalField(
        max_digits=7,
        decimal_places=4,
        help_text="Porcentaje que reemplaza al base para productos de esta categoría (0–100).",
    )

    class Meta:
        db_table = "ventas_esquema_comision_categoria"
        verbose_name = "Override de Comisión por Categoría"
        verbose_name_plural = "Overrides de Comisión por Categoría"
        unique_together = [["esquema", "categoria"]]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(porcentaje__gte=0) & models.Q(porcentaje__lte=100),
                name="esquema_comision_categoria_porcentaje_0_100",
            ),
        ]

    def __str__(self):
        return f"{self.esquema_id} · {self.categoria}: {self.porcentaje}%"


class ComisionVenta(models.Model):
    """
    Comisión devengada de una venta (NotaVenta ENTREGADA o COBRO_EFECTIVO con vendedor asignado).

    Se crea en ``entregar_nota_venta`` o ``devengar_comision_por_cobro`` dentro de
    transacción atómica (R-CODE-11). OneToOne con la nota: la BD garantiza que
    una venta nunca devenga dos comisiones.

    Ciclo: DEVENGADA → LIQUIDADA (acción liquidar) | ANULADA (la nota se anula).
    Montos en la moneda base de la empresa, igual que los subtotales de la nota.
    """

    ESTADOS = [
        ("DEVENGADA", "Devengada"),
        ("LIQUIDADA", "Liquidada"),
        ("ANULADA", "Anulada"),
    ]
    ORIGEN_DEVENGO_CHOICES = [
        ("ENTREGA", "Entrega"),
        ("COBRO_EFECTIVO", "Cobro Efectivo"),
    ]
    MONEDA_COBRO_TIPO_CHOICES = [
        ("DIVISA", "Divisa"),
        ("MONEDA_LOCAL", "Moneda Local (Bs)"),
        ("MIXTO", "Mixto"),
        ("NA", "No aplica"),
    ]

    id_comision_venta = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="comisiones_venta")
    vendedor = models.ForeignKey("core.Usuarios", on_delete=models.PROTECT, related_name="comisiones_venta")
    nota_venta = models.OneToOneField(NotaVenta, on_delete=models.PROTECT, related_name="comision_venta")
    esquema = models.ForeignKey(EsquemaComision, on_delete=models.PROTECT, related_name="comisiones")
    base_comisionable = models.DecimalField(
        max_digits=18, decimal_places=4, help_text="Subtotal sin impuestos de la nota."
    )
    monto = models.DecimalField(max_digits=18, decimal_places=4)
    id_moneda = models.ForeignKey(
        "finanzas.Moneda",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="comisiones_venta",
        help_text="Moneda base de la empresa al momento del devengo.",
    )
    estado = models.CharField(max_length=20, choices=ESTADOS, default="DEVENGADA")
    origen_devengo = models.CharField(max_length=20, choices=ORIGEN_DEVENGO_CHOICES, default="ENTREGA")
    moneda_cobro_tipo = models.CharField(max_length=15, choices=MONEDA_COBRO_TIPO_CHOICES, default="NA")
    fecha_devengo = models.DateField()
    fecha_liquidacion = models.DateField(null=True, blank=True)
    liquidada_por = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="comisiones_liquidadas",
    )
    # Desglose por línea para auditoría: [{producto, subtotal, porcentaje, monto}]
    detalle_json = models.JSONField(null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ventas_comision_venta"
        verbose_name = "Comisión de Venta"
        verbose_name_plural = "Comisiones de Venta"
        ordering = ["-fecha_devengo", "-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "vendedor", "estado"]),
            models.Index(fields=["id_empresa", "fecha_devengo"]),
        ]

    def __str__(self):
        return f"Comisión {self.nota_venta_id} — {self.monto} ({self.estado})"


class TokenPortalCliente(models.Model):
    """Token OTP efímero (hashed) y token opaco de sesión del Portal de Clientes B2B/B2C (Plan 09 Fase 7.3)."""

    CANALES = [
        ("WHATSAPP", "WhatsApp"),
        ("EMAIL", "Correo Electrónico"),
    ]

    id_token = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="tokens_portal_cliente")
    id_cliente = models.ForeignKey("crm.Cliente", on_delete=models.CASCADE, related_name="tokens_portal")
    canal = models.CharField(max_length=15, choices=CANALES, default="WHATSAPP")
    destino = models.CharField(max_length=150, blank=True, default="")
    codigo_hash = models.CharField(max_length=128)
    sesion_token_hash = models.CharField(max_length=64, blank=True, default="", db_index=True)
    expira_en = models.DateTimeField()
    intentos = models.PositiveSmallIntegerField(default=0)
    usado = models.BooleanField(default=False)
    revocado = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "ventas_token_portal_cliente"
        verbose_name = "Token Portal Cliente"
        verbose_name_plural = "Tokens Portal Clientes"
        ordering = ["-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "id_cliente", "revocado"]),
            models.Index(fields=["sesion_token_hash"]),
        ]

    def __str__(self):
        return f"TokenPortal {self.id_cliente_id} ({self.canal})"


class PagoPortalCliente(models.Model):
    """Reporte de pago cargado por Cliente Self-Service o Vendedor SFA pendiente de validación (Fase 7.2/7.3)."""

    ESTADOS = [
        ("PENDIENTE_VALIDACION", "Pendiente de Validación"),
        ("APROBADO", "Aprobado"),
        ("RECHAZADO", "Rechazado"),
    ]

    id_pago_portal = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="pagos_portal_cliente")
    id_cliente = models.ForeignKey("crm.Cliente", on_delete=models.PROTECT, related_name="pagos_portal")
    id_vendedor_reporta = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pagos_portal_reportados",
    )
    monto = models.DecimalField(max_digits=18, decimal_places=4)
    id_moneda = models.ForeignKey("finanzas.Moneda", on_delete=models.PROTECT, related_name="pagos_portal")
    id_metodo_pago = models.ForeignKey("finanzas.MetodoPago", on_delete=models.PROTECT, related_name="pagos_portal")
    tasa = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("1.0000"))
    referencia = models.CharField(max_length=100, blank=True, default="")
    comprobante_url = models.CharField(max_length=500, blank=True, default="")
    ocr_extraido_json = models.JSONField(default=dict, blank=True)
    estado = models.CharField(max_length=25, choices=ESTADOS, default="PENDIENTE_VALIDACION")
    observaciones = models.TextField(blank=True, default="")
    id_pago_finanzas = models.ForeignKey(
        "finanzas.Pago",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pagos_portal_origen",
    )
    id_usuario_validacion = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pagos_portal_validados",
    )
    fecha_validacion = models.DateTimeField(null=True, blank=True)
    id_cuenta_bancaria = models.ForeignKey(
        "finanzas.CuentaBancariaEmpresa",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pagos_portal_destino",
    )
    id_caja_virtual = models.ForeignKey(
        "finanzas.Caja",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pagos_portal_destino",
    )
    id_caja_fisica = models.ForeignKey(
        "finanzas.CajaFisica",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pagos_portal_destino",
    )
    id_factura_destino = models.ForeignKey(
        "FacturaFiscal",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pagos_portal_destino",
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "ventas_pago_portal_cliente"
        verbose_name = "Pago Reportado Portal"
        verbose_name_plural = "Pagos Reportados Portal"
        ordering = ["-fecha_creacion"]
        constraints = [
            models.CheckConstraint(condition=models.Q(monto__gt=0), name="ventas_pago_portal_monto_gt_0"),
            models.CheckConstraint(condition=models.Q(tasa__gt=0), name="ventas_pago_portal_tasa_gt_0"),
        ]
        indexes = [
            models.Index(fields=["id_empresa", "id_cliente", "estado"]),
        ]

    def __str__(self):
        return f"PagoPortal {self.id_cliente_id} {self.monto} [{self.estado}]"
