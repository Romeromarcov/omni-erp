"""Modelos de la micro-app desacoplada Flota Patrimonial (Plan 10 · PR-10.11)."""

from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.core.base_models import AMBITO_CONTABLE_CHOICES, IntegrationFieldsMixin, TenantModel
from apps.core.uuid import uuid7


class UnidadFlota(TenantModel, IntegrationFieldsMixin):
    """Unidad patrimonial de flota (vehículo/maquinaria), standalone o ligada a TMS."""

    TIPOS_UNIDAD = [
        ("SEDAN", "Sedán"),
        ("PICKUP", "Pick-Up"),
        ("PANEL", "Panel / Van"),
        ("CAMION_350", "Camión 350"),
        ("CAMION_750", "Camión 750"),
        ("GANDOLA", "Gandola / Tráiler"),
        ("MOTO", "Moto / Mensajería"),
        ("MAQUINARIA", "Maquinaria / Montacargas"),
        ("OTRO", "Otro"),
    ]
    TIPOS_COMBUSTIBLE = [
        ("GASOLINA", "Gasolina"),
        ("DIESEL", "Diésel / Gasoil"),
        ("GAS_GNV", "Gas GNV"),
        ("ELECTRICO", "Eléctrico"),
        ("HIBRIDO", "Híbrido"),
    ]
    ESTADOS = [
        ("ACTIVA", "Activa"),
        ("EN_MANTENIMIENTO", "En Mantenimiento"),
        ("INACTIVA", "Inactiva"),
        ("DESINCORPORADA", "Desincorporada"),
    ]

    id_unidad = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="unidades_flota")
    codigo = models.CharField(max_length=30)
    placa = models.CharField(max_length=25)
    marca = models.CharField(max_length=80)
    modelo = models.CharField(max_length=80)
    anio = models.PositiveSmallIntegerField(default=2024)
    vin_serial_carroceria = models.CharField(max_length=60, blank=True, default="")
    serial_motor = models.CharField(max_length=60, blank=True, default="")
    color = models.CharField(max_length=40, blank=True, default="")
    tipo_unidad = models.CharField(max_length=20, choices=TIPOS_UNIDAD, default="PANEL")
    tipo_combustible = models.CharField(max_length=15, choices=TIPOS_COMBUSTIBLE, default="GASOLINA")
    estado = models.CharField(max_length=20, choices=ESTADOS, default="ACTIVA", db_index=True)

    odometro_actual_km = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    capacidad_tanque_litros = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("60.00"))
    rendimiento_esperado_kml = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("8.00"))
    tolerancia_rendimiento_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("20.00"))

    fecha_adquisicion = models.DateField(null=True, blank=True)
    costo_adquisicion_usd = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal("0.00"))
    intervalo_mantenimiento_km = models.PositiveIntegerField(default=5000)
    proximo_mantenimiento_km = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    # Vínculos opcionales desacoplados con otros módulos del sistema
    id_vehiculo_tms = models.ForeignKey(
        "despacho.Vehiculo",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="unidades_flota",
    )
    id_centro_costo = models.ForeignKey(
        "contabilidad.CentroCosto",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="unidades_flota",
    )
    id_empleado_asignado = models.ForeignKey(
        "rrhh.Empleado",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="unidades_flota_asignadas",
    )
    conductor_asignado_nombre = models.CharField(max_length=150, blank=True, default="")
    observaciones = models.TextField(blank=True, default="")

    class Meta:
        db_table = "flota_unidad"
        verbose_name = "Unidad de Flota"
        verbose_name_plural = "Unidades de Flota"
        unique_together = [["id_empresa", "placa"], ["id_empresa", "codigo"]]
        ordering = ["codigo", "placa"]
        indexes = [
            models.Index(fields=["id_empresa", "estado"]),
            models.Index(fields=["id_empresa", "tipo_unidad"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(odometro_actual_km__gte=0), name="flota_unidad_odo_gte_0"),
            models.CheckConstraint(condition=Q(capacidad_tanque_litros__gte=0), name="flota_unidad_tanque_gte_0"),
            models.CheckConstraint(condition=Q(rendimiento_esperado_kml__gte=0), name="flota_unidad_rend_gte_0"),
            models.CheckConstraint(condition=Q(tolerancia_rendimiento_pct__gte=0), name="flota_unidad_tol_gte_0"),
            models.CheckConstraint(condition=Q(costo_adquisicion_usd__gte=0), name="flota_unidad_costo_gte_0"),
        ]

    def clean(self):
        super().clean()
        if self.id_vehiculo_tms_id and self.id_empresa_id:
            if self.id_vehiculo_tms.id_empresa_id != self.id_empresa_id:
                raise ValidationError({"id_vehiculo_tms": "El vehículo TMS no pertenece a la empresa indicada."})
        if self.id_centro_costo_id and self.id_empresa_id:
            if self.id_centro_costo.id_empresa_id != self.id_empresa_id:
                raise ValidationError({"id_centro_costo": "El centro de costo no pertenece a la empresa indicada."})
        if self.id_empleado_asignado_id and self.id_empresa_id:
            if self.id_empleado_asignado.empresa_id != self.id_empresa_id:
                raise ValidationError({"id_empleado_asignado": "El empleado no pertenece a la empresa indicada."})

    def __str__(self):
        return f"{self.codigo} ({self.placa}) - {self.marca} {self.modelo}"


class LecturaOdometro(TenantModel, IntegrationFieldsMixin):
    """Registro histórico cronológico de lecturas de odómetro por unidad."""

    ORIGENES = [
        ("MANUAL", "Registro Manual"),
        ("COMBUSTIBLE", "Carga de Combustible"),
        ("MANTENIMIENTO", "Mantenimiento"),
        ("GPS", "Telemetría GPS"),
        ("RUTA_TMS", "Ruta TMS"),
    ]

    id_lectura = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="lecturas_odometro_flota")
    id_unidad = models.ForeignKey(UnidadFlota, on_delete=models.CASCADE, related_name="lecturas_odometro")
    fecha_lectura = models.DateTimeField()
    odometro_km = models.DecimalField(max_digits=12, decimal_places=2)
    origen = models.CharField(max_length=20, choices=ORIGENES, default="MANUAL")
    observaciones = models.TextField(blank=True, default="")
    registrado_por = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lecturas_odometro_registradas",
    )

    class Meta:
        db_table = "flota_lectura_odometro"
        verbose_name = "Lectura de Odómetro"
        verbose_name_plural = "Lecturas de Odómetro"
        ordering = ["-fecha_lectura", "-fecha_creacion"]
        indexes = [models.Index(fields=["id_empresa", "id_unidad", "-fecha_lectura"])]
        constraints = [
            models.CheckConstraint(condition=Q(odometro_km__gte=0), name="flota_lectura_odo_gte_0"),
        ]

    def clean(self):
        super().clean()
        if self.id_unidad_id and self.id_empresa_id and self.id_unidad.id_empresa_id != self.id_empresa_id:
            raise ValidationError({"id_unidad": "La unidad de flota no pertenece a la empresa indicada."})

    def __str__(self):
        return f"{self.id_unidad.placa} @ {self.odometro_km} km [{self.origen}]"


class CargaCombustible(TenantModel, IntegrationFieldsMixin):
    """Carga de combustible con cálculo automático km/L, detección de anomalías y vínculo a Gasto."""

    id_carga = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="cargas_combustible_flota")
    id_unidad = models.ForeignKey(UnidadFlota, on_delete=models.CASCADE, related_name="cargas_combustible")
    fecha_carga = models.DateField(db_index=True)
    tipo_combustible = models.CharField(
        max_length=15,
        choices=UnidadFlota.TIPOS_COMBUSTIBLE,
        default="GASOLINA",
    )
    litros = models.DecimalField(max_digits=10, decimal_places=2)
    precio_unitario_usd = models.DecimalField(max_digits=12, decimal_places=4, default=Decimal("0.0000"))
    monto_total_usd = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    id_moneda = models.ForeignKey(
        "finanzas.Moneda",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cargas_combustible_flota",
    )
    monto_moneda_original = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    tasa_cambio = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal("1.000000"))

    odometro_km = models.DecimalField(max_digits=12, decimal_places=2)
    odometro_anterior_km = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    km_recorridos = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    rendimiento_kml = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    tanque_lleno = models.BooleanField(default=True)
    alerta_consumo = models.BooleanField(default=False, db_index=True)
    motivo_alerta = models.CharField(max_length=255, blank=True, default="")

    estacion_servicio = models.CharField(max_length=150, blank=True, default="")
    numero_comprobante = models.CharField(max_length=80, blank=True, default="")
    ambito = models.CharField(max_length=12, choices=AMBITO_CONTABLE_CHOICES, default="FISCAL")
    id_gasto = models.ForeignKey(
        "gastos.Gasto",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cargas_combustible_flota",
    )
    observaciones = models.TextField(blank=True, default="")

    class Meta:
        db_table = "flota_carga_combustible"
        verbose_name = "Carga de Combustible"
        verbose_name_plural = "Cargas de Combustible"
        ordering = ["-fecha_carga", "-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "id_unidad", "-fecha_carga"]),
            models.Index(fields=["id_empresa", "alerta_consumo"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(litros__gt=0), name="flota_comb_litros_gt_0"),
            models.CheckConstraint(condition=Q(precio_unitario_usd__gte=0), name="flota_comb_pu_gte_0"),
            models.CheckConstraint(condition=Q(monto_total_usd__gte=0), name="flota_comb_monto_gte_0"),
            models.CheckConstraint(condition=Q(odometro_km__gte=0), name="flota_comb_odo_gte_0"),
            models.CheckConstraint(condition=Q(tasa_cambio__gt=0), name="flota_comb_tasa_gt_0"),
        ]

    def clean(self):
        super().clean()
        if self.id_unidad_id and self.id_empresa_id and self.id_unidad.id_empresa_id != self.id_empresa_id:
            raise ValidationError({"id_unidad": "La unidad de flota no pertenece a la empresa indicada."})
        if self.id_gasto_id and self.id_empresa_id and self.id_gasto.id_empresa_id != self.id_empresa_id:
            raise ValidationError({"id_gasto": "El gasto vinculado no pertenece a la empresa indicada."})

    def __str__(self):
        return f"{self.id_unidad.placa} - {self.litros}L ({self.fecha_carga})"


class MantenimientoVehiculo(TenantModel, IntegrationFieldsMixin):
    """Mantenimiento preventivo/correctivo de flota con ciclo de vida y vínculo a Gastos/CxP."""

    TIPOS = [
        ("PREVENTIVO", "Preventivo"),
        ("CORRECTIVO", "Correctivo"),
        ("INSPECCION", "Inspección / Diagnóstico"),
        ("CAUCHO_BATERIA", "Cauchos / Batería"),
    ]
    ESTADOS = [
        ("PROGRAMADO", "Programado"),
        ("EN_TALLER", "En Taller"),
        ("COMPLETADO", "Completado"),
        ("CANCELADO", "Cancelado"),
    ]

    id_mantenimiento = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="mantenimientos_flota")
    id_unidad = models.ForeignKey(UnidadFlota, on_delete=models.CASCADE, related_name="mantenimientos")
    tipo = models.CharField(max_length=20, choices=TIPOS, default="PREVENTIVO")
    estado = models.CharField(max_length=20, choices=ESTADOS, default="PROGRAMADO", db_index=True)
    titulo = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True, default="")
    fecha_programada = models.DateField(db_index=True)
    fecha_inicio = models.DateField(null=True, blank=True)
    fecha_completado = models.DateField(null=True, blank=True)
    odometro_km = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    proximo_servicio_km = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    costo_mano_obra_usd = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    costo_repuestos_usd = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    costo_total_usd = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    ambito = models.CharField(max_length=12, choices=AMBITO_CONTABLE_CHOICES, default="FISCAL")
    taller_externo = models.CharField(max_length=150, blank=True, default="")
    numero_factura = models.CharField(max_length=80, blank=True, default="")

    id_proveedor = models.ForeignKey(
        "proveedores.Proveedor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mantenimientos_flota",
    )
    id_gasto = models.ForeignKey(
        "gastos.Gasto",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mantenimientos_flota",
    )
    id_factura_compra = models.ForeignKey(
        "compras.FacturaCompra",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mantenimientos_flota",
    )
    id_cuenta_por_pagar = models.ForeignKey(
        "cuentas_por_pagar.CuentaPorPagar",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mantenimientos_flota",
    )

    class Meta:
        db_table = "flota_mantenimiento"
        verbose_name = "Mantenimiento de Vehículo"
        verbose_name_plural = "Mantenimientos de Vehículos"
        ordering = ["-fecha_programada", "-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "estado"]),
            models.Index(fields=["id_empresa", "id_unidad"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(costo_mano_obra_usd__gte=0), name="flota_mant_mo_gte_0"),
            models.CheckConstraint(condition=Q(costo_repuestos_usd__gte=0), name="flota_mant_rep_gte_0"),
            models.CheckConstraint(condition=Q(costo_total_usd__gte=0), name="flota_mant_total_gte_0"),
        ]

    def clean(self):
        super().clean()
        if self.id_unidad_id and self.id_empresa_id and self.id_unidad.id_empresa_id != self.id_empresa_id:
            raise ValidationError({"id_unidad": "La unidad de flota no pertenece a la empresa indicada."})
        if self.id_proveedor_id and self.id_empresa_id and self.id_proveedor.id_empresa_id != self.id_empresa_id:
            raise ValidationError({"id_proveedor": "El proveedor no pertenece a la empresa indicada."})
        if self.id_gasto_id and self.id_empresa_id and self.id_gasto.id_empresa_id != self.id_empresa_id:
            raise ValidationError({"id_gasto": "El gasto no pertenece a la empresa indicada."})
        if (
            self.id_factura_compra_id
            and self.id_empresa_id
            and self.id_factura_compra.id_empresa_id != self.id_empresa_id
        ):
            raise ValidationError({"id_factura_compra": "La factura de compra no pertenece a la empresa indicada."})
        if (
            self.id_cuenta_por_pagar_id
            and self.id_empresa_id
            and self.id_cuenta_por_pagar.id_empresa_id != self.id_empresa_id
        ):
            raise ValidationError({"id_cuenta_por_pagar": "La cuenta por pagar no pertenece a la empresa indicada."})

    def __str__(self):
        return f"{self.id_unidad.placa} - {self.titulo} [{self.estado}]"


class DocumentoVehiculo(TenantModel, IntegrationFieldsMixin):
    """Pólizas, seguros y permisos regulatorios VE (RCV, SADA, RACDA, INTT, Trimestres)."""

    TIPOS_DOCUMENTO = [
        ("RCV", "Responsabilidad Civil Vehicular (RCV)"),
        ("SEGURO_CASCO", "Póliza de Seguro / Casco"),
        ("TRIMESTRE_MUNICIPAL", "Trimestre / Impuesto Municipal"),
        ("CERTIFICADO_CIRCULACION", "Certificado de Circulación"),
        ("PERMISO_SADA", "Permiso / Guía SADA (SUNAGRO)"),
        ("PERMISO_RACDA", "Permiso RACDA (MINEC)"),
        ("INSPECCION_INTT", "Revisión / Permiso INTT"),
        ("OTRO", "Otro Documento"),
    ]
    ESTADOS = [
        ("VIGENTE", "Vigente"),
        ("POR_VENCER", "Por Vencer"),
        ("VENCIDO", "Vencido"),
        ("RENOVADO", "Renovado"),
    ]

    id_documento = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="documentos_flota")
    id_unidad = models.ForeignKey(UnidadFlota, on_delete=models.CASCADE, related_name="documentos")
    tipo_documento = models.CharField(max_length=30, choices=TIPOS_DOCUMENTO)
    numero_documento = models.CharField(max_length=80)
    entidad_emisora = models.CharField(max_length=150, blank=True, default="")
    fecha_emision = models.DateField(null=True, blank=True)
    fecha_vencimiento = models.DateField(db_index=True)
    dias_alerta_previa = models.PositiveSmallIntegerField(default=30)
    costo_prima_usd = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    estado = models.CharField(max_length=15, choices=ESTADOS, default="VIGENTE", db_index=True)
    ultima_alerta_en = models.DateTimeField(null=True, blank=True)
    archivo_url = models.CharField(max_length=500, blank=True, default="")
    observaciones = models.TextField(blank=True, default="")

    class Meta:
        db_table = "flota_documento_vehiculo"
        verbose_name = "Documento de Vehículo"
        verbose_name_plural = "Documentos de Vehículos"
        ordering = ["fecha_vencimiento", "-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "estado", "fecha_vencimiento"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(costo_prima_usd__gte=0), name="flota_doc_prima_gte_0"),
        ]

    def clean(self):
        super().clean()
        if self.id_unidad_id and self.id_empresa_id and self.id_unidad.id_empresa_id != self.id_empresa_id:
            raise ValidationError({"id_unidad": "La unidad de flota no pertenece a la empresa indicada."})

    def __str__(self):
        return f"{self.id_unidad.placa} - {self.tipo_documento} ({self.fecha_vencimiento})"


class HistorialAsignacionConductor(TenantModel, IntegrationFieldsMixin):
    """Trazabilidad histórica de conductores asignados a cada unidad patrimonial."""

    id_asignacion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="asignaciones_flota")
    id_unidad = models.ForeignKey(UnidadFlota, on_delete=models.CASCADE, related_name="historial_asignaciones")
    id_empleado = models.ForeignKey(
        "rrhh.Empleado",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="asignaciones_flota",
    )
    id_conductor_tms = models.ForeignKey(
        "despacho.Conductor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="asignaciones_flota",
    )
    conductor_nombre = models.CharField(max_length=150)
    conductor_cedula = models.CharField(max_length=30, blank=True, default="")
    fecha_inicio = models.DateTimeField()
    fecha_fin = models.DateTimeField(null=True, blank=True)
    odometro_inicio_km = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    odometro_fin_km = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    vigente = models.BooleanField(default=True, db_index=True)
    observaciones = models.TextField(blank=True, default="")

    class Meta:
        db_table = "flota_historial_asignacion"
        verbose_name = "Historial de Asignación de Conductor"
        verbose_name_plural = "Historial de Asignaciones de Conductores"
        ordering = ["-fecha_inicio", "-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "id_unidad", "vigente"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(odometro_inicio_km__gte=0), name="flota_asig_odo_ini_gte_0"),
        ]

    def clean(self):
        super().clean()
        if self.id_unidad_id and self.id_empresa_id and self.id_unidad.id_empresa_id != self.id_empresa_id:
            raise ValidationError({"id_unidad": "La unidad de flota no pertenece a la empresa indicada."})
        if self.id_empleado_id and self.id_empresa_id and self.id_empleado.empresa_id != self.id_empresa_id:
            raise ValidationError({"id_empleado": "El empleado no pertenece a la empresa indicada."})
        if (
            self.id_conductor_tms_id
            and self.id_empresa_id
            and self.id_conductor_tms.id_empresa_id != self.id_empresa_id
        ):
            raise ValidationError({"id_conductor_tms": "El conductor TMS no pertenece a la empresa indicada."})

    def __str__(self):
        estado = "Vigente" if self.vigente else "Cerrada"
        return f"{self.id_unidad.placa} -> {self.conductor_nombre} [{estado}]"


class DetalleRepuestoMantenimiento(TenantModel):
    """Consumo real de repuesto de inventario en un mantenimiento vehicular (Ola 2D)."""

    id_detalle_repuesto = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa", on_delete=models.CASCADE, related_name="repuestos_mantenimiento_flota"
    )
    id_mantenimiento = models.ForeignKey(MantenimientoVehiculo, on_delete=models.CASCADE, related_name="repuestos")
    id_producto = models.ForeignKey(
        "inventario.Producto", on_delete=models.PROTECT, related_name="usos_mantenimiento_flota"
    )
    id_almacen = models.ForeignKey(
        "almacenes.Almacen", on_delete=models.PROTECT, related_name="repuestos_mantenimiento_flota"
    )
    cantidad = models.DecimalField(max_digits=18, decimal_places=4)
    costo_unitario_usd = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    costo_total_usd = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0.0000"))
    id_movimiento_inventario = models.ForeignKey(
        "inventario.MovimientoInventario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="repuestos_mantenimiento_flota",
    )
    observaciones = models.TextField(blank=True, default="")

    class Meta:
        db_table = "flota_detalle_repuesto_mantenimiento"
        verbose_name = "Repuesto Consumido en Mantenimiento"
        verbose_name_plural = "Repuestos Consumidos en Mantenimiento"
        ordering = ["fecha_creacion"]
        indexes = [models.Index(fields=["id_empresa", "id_mantenimiento"])]
        constraints = [
            models.CheckConstraint(condition=Q(cantidad__gt=0), name="flota_rep_cant_gt_0"),
            models.CheckConstraint(condition=Q(costo_unitario_usd__gte=0), name="flota_rep_cu_gte_0"),
            models.CheckConstraint(condition=Q(costo_total_usd__gte=0), name="flota_rep_tot_gte_0"),
        ]

    def clean(self):
        super().clean()
        if (
            self.id_mantenimiento_id
            and self.id_empresa_id
            and self.id_mantenimiento.id_empresa_id != self.id_empresa_id
        ):
            raise ValidationError({"id_mantenimiento": "El mantenimiento no pertenece a la empresa indicada."})
        if self.id_almacen_id and self.id_empresa_id and self.id_almacen.id_empresa_id != self.id_empresa_id:
            raise ValidationError({"id_almacen": "El almacén no pertenece a la empresa indicada."})
        if self.id_producto_id and self.id_empresa_id and self.id_producto.id_empresa_id != self.id_empresa_id:
            raise ValidationError({"id_producto": "El producto no pertenece a la empresa indicada."})

    def __str__(self):
        return f"{self.id_mantenimiento.titulo} - {self.id_producto.nombre_producto} x {self.cantidad}"
