from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.base_models import TenantModel
from apps.core.uuid import uuid7


class PersonalizacionConfig(models.Model):
    """
    Almacena una versión del DSL de personalización para una empresa.

    Cada empresa tiene un historial de configuraciones. Solo una puede estar
    activa (activo=True) a la vez. Las anteriores se conservan para rollback.
    """

    id_config = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, db_index=True)
    version = models.PositiveIntegerField(default=1)
    descripcion = models.CharField(max_length=200, blank=True)
    config_yaml = models.TextField()
    config_dict = models.JSONField()
    activo = models.BooleanField(default=True, db_index=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_aplicacion = models.DateTimeField(null=True, blank=True)
    resultado_aplicacion = models.JSONField(null=True, blank=True)

    class Meta:
        unique_together = [["id_empresa", "version"]]
        ordering = ["-version"]

    def __str__(self):
        return f"Config v{self.version} ({self.id_empresa})"


class EntidadInstancia(models.Model):
    """
    Instancia de una entidad personalizada (EAV genérico) — CTF-002.

    Almacena registros para entidades definidas en el DSL de personalización.
    Los campos se guardan en 'datos' como JSON libre.

    Ejemplo:
        EntidadInstancia.objects.create(
            id_empresa=empresa,
            nombre_entidad="Equipo",
            datos={"nombre": "Laptop Pro", "numero_serie": "SN-123"},
        )
    """

    id_instancia = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="entidades_instancias",
    )
    nombre_entidad = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Nombre de la entidad DSL (ej: 'Equipo', 'Contrato')",
    )
    datos = models.JSONField(
        default=dict,
        help_text="Campos de la instancia según la definición DSL de la entidad",
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "personalizacion_entidad_instancia"
        verbose_name = "Instancia de Entidad"
        verbose_name_plural = "Instancias de Entidades"
        indexes = [
            models.Index(fields=["id_empresa", "nombre_entidad"]),
        ]

    def __str__(self):
        return f"{self.nombre_entidad} #{self.id_instancia.hex[:8]} ({self.id_empresa})"


class EstadoPersonalizado(models.Model):
    """
    Estado personalizado de workflow definido via DSL — CTF-002.

    Permite agregar estados adicionales a modelos existentes sin modificar
    el choices del modelo. Los viewsets pueden consultarlo para validar
    transiciones de estado.
    """

    id_estado = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="estados_personalizados",
    )
    modelo = models.CharField(
        max_length=100,
        help_text="Nombre del modelo Django al que aplica (ej: 'Pedido', 'Gasto')",
    )
    nombre = models.CharField(
        max_length=50,
        help_text="Clave del estado (ej: 'EN_REVISION')",
    )
    etiqueta = models.CharField(
        max_length=100,
        help_text="Texto para mostrar al usuario (ej: 'En Revisión')",
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "personalizacion_estado_personalizado"
        verbose_name = "Estado Personalizado"
        verbose_name_plural = "Estados Personalizados"
        unique_together = [["id_empresa", "modelo", "nombre"]]
        indexes = [
            models.Index(fields=["id_empresa", "modelo"]),
        ]

    def __str__(self):
        return f"{self.modelo}.{self.nombre} ({self.id_empresa})"


class VistaPersonalizada(models.Model):
    """
    Preferencias de columnas y filtros para un listado — CTF-002.

    Almacena qué columnas son visibles, en qué orden y con qué filtros
    para un usuario/empresa en un listado determinado.
    """

    id_vista = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="vistas_personalizadas",
    )
    entidad = models.CharField(
        max_length=100,
        help_text="Nombre del listado/entidad (ej: 'Cliente', 'Pedido')",
    )
    columnas = models.JSONField(
        default=list,
        help_text="Lista de nombres de columna a mostrar, en orden",
    )
    filtros = models.JSONField(
        default=dict,
        help_text="Filtros por defecto para esta vista",
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "personalizacion_vista_personalizada"
        verbose_name = "Vista Personalizada"
        verbose_name_plural = "Vistas Personalizadas"
        unique_together = [["id_empresa", "entidad"]]
        indexes = [
            models.Index(fields=["id_empresa", "entidad"]),
        ]

    def __str__(self):
        return f"Vista:{self.entidad} ({self.id_empresa})"


class PropuestaCambioERP(models.Model):
    """
    Propuesta generada por Omni Studio IA en niveles L0–L4 (ADR-017 / ADR-019).

    Ciclo gobernado:
      BORRADOR -> APROBADA -> APLICADA -> REVERTIDA (rollback en 1 clic)
                           -> DESPACHADA_L4 (puente firmado a fabrica-software)
               -> RECHAZADA
    """

    NIVEL_CHOICES = [
        ("L0", "L0 — Configuración"),
        ("L1", "L1 — Declarativo (campos, reglas, entidades, vistas)"),
        ("L2", "L2 — Automatización / Agente MCP"),
        ("L3", "L3 — Conectores / Manifiesto declarativo"),
        ("L4", "L4 — Extensión vertical en fábrica externa"),
    ]
    RIESGO_CHOICES = [
        ("LOW", "Bajo"),
        ("MEDIUM", "Medio"),
        ("HIGH", "Alto"),
    ]
    ESTADO_CHOICES = [
        ("BORRADOR", "Borrador"),
        ("APROBADA", "Aprobada"),
        ("APLICADA", "Aplicada"),
        ("RECHAZADA", "Rechazada"),
        ("REVERTIDA", "Revertida"),
        ("DESPACHADA_L4", "Despachada a Fábrica L4"),
    ]

    id_propuesta = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="propuestas_cambio_erp",
        db_index=True,
    )
    nivel = models.CharField(max_length=10, choices=NIVEL_CHOICES, default="L1", db_index=True)
    riesgo = models.CharField(max_length=10, choices=RIESGO_CHOICES, default="MEDIUM", db_index=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="BORRADOR", db_index=True)
    prompt_usuario = models.TextField()
    titulo = models.CharField(max_length=200)
    resumen_preview = models.TextField(blank=True, default="")
    propuesta_json = models.JSONField(default=dict)
    diff_estructurado = models.JSONField(default=list, blank=True)
    snapshot_previo = models.JSONField(default=dict, blank=True)
    l4_spec = models.JSONField(default=dict, blank=True)
    l4_dispatch_info = models.JSONField(default=dict, blank=True)
    solicitado_por = models.ForeignKey(
        "core.Usuarios",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="propuestas_studio_solicitadas",
    )
    aprobado_por = models.ForeignKey(
        "core.Usuarios",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="propuestas_studio_aprobadas",
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True, db_index=True)
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)
    fecha_aplicacion = models.DateTimeField(null=True, blank=True)
    fecha_reversion = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "personalizacion_propuesta_cambio_erp"
        verbose_name = "Propuesta de Cambio ERP (Studio IA)"
        verbose_name_plural = "Propuestas de Cambio ERP (Studio IA)"
        ordering = ["-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "estado", "-fecha_creacion"]),
            models.Index(fields=["id_empresa", "nivel"]),
        ]

    def __str__(self):
        return f"[{self.nivel}/{self.estado}] {self.titulo} ({self.id_empresa_id})"


class ReporteDinamico(TenantModel):
    """
    7.ª primitiva declarativa de Omni Studio IA (Plan 12 Ola D):
    Reporte dinámico 100 % declarativo (sin eval/exec) sobre Safe ORM Query Builder.
    """

    CATEGORIA_CHOICES = [
        ("VENTAS", "Ventas"),
        ("FINANZAS", "Finanzas"),
        ("CXC", "Cuentas por Cobrar"),
        ("INVENTARIO", "Inventario"),
        ("COMPRAS", "Compras"),
        ("FISCAL", "Fiscal"),
        ("DESPACHO", "Despacho y TMS"),
        ("NOMINA", "Nómina y RRHH"),
        ("GENERAL", "General"),
    ]
    FORMATO_CHOICES = [
        ("XLSX", "Excel (.xlsx)"),
        ("PDF", "Documento PDF (.pdf)"),
        ("CSV", "CSV UTF-8 BOM (.csv)"),
        ("XML", "XML (.xml)"),
    ]
    ORIENTACION_PDF_CHOICES = [
        ("AUTO", "Automática (Horizontal si > 7 columnas)"),
        ("PORTRAIT", "Vertical (Portrait)"),
        ("LANDSCAPE", "Horizontal (Landscape)"),
    ]

    id_reporte = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="reportes_dinamicos",
        db_index=True,
    )
    codigo = models.SlugField(max_length=80)
    nombre = models.CharField(max_length=160)
    descripcion = models.TextField(blank=True, default="")
    categoria = models.CharField(
        max_length=30,
        choices=CATEGORIA_CHOICES,
        default="GENERAL",
        db_index=True,
    )
    modelo_base = models.CharField(max_length=80, db_index=True)
    definicion_json = models.JSONField(default=dict, blank=True)
    formato_defecto = models.CharField(
        max_length=10,
        choices=FORMATO_CHOICES,
        default="XLSX",
    )
    orientacion_pdf = models.CharField(
        max_length=15,
        choices=ORIENTACION_PDF_CHOICES,
        default="AUTO",
    )
    es_plantilla_sistema = models.BooleanField(default=False)
    creado_por = models.ForeignKey(
        "core.Usuarios",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reportes_dinamicos_creados",
    )

    class Meta:
        db_table = "personalizacion_reporte_dinamico"
        verbose_name = "Reporte Dinámico"
        verbose_name_plural = "Reportes Dinámicos"
        unique_together = [["id_empresa", "codigo"]]
        ordering = ["nombre"]
        indexes = [
            models.Index(fields=["id_empresa", "categoria"]),
            models.Index(fields=["id_empresa", "activo"]),
        ]

    def __str__(self):
        return f"{self.nombre} [{self.codigo}] ({self.id_empresa_id})"


class SuscripcionReporte(TenantModel):
    """
    Programación automática de envío por correo con adjunto binario (Plan 12 Ola D).
    Ejecutada por Celery Beat cada 15 min bajo aislamiento estricto RLS por tenant.
    """

    FRECUENCIA_CHOICES = [
        ("DIARIA", "Diaria"),
        ("SEMANAL", "Semanal"),
        ("QUINCENAL", "Quincenal"),
        ("MENSUAL", "Mensual"),
    ]
    FORMATO_CHOICES = ReporteDinamico.FORMATO_CHOICES

    id_suscripcion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="suscripciones_reportes",
        db_index=True,
    )
    reporte = models.ForeignKey(
        "personalizacion.ReporteDinamico",
        on_delete=models.CASCADE,
        related_name="suscripciones",
    )
    nombre = models.CharField(max_length=150)
    frecuencia = models.CharField(
        max_length=20,
        choices=FRECUENCIA_CHOICES,
        default="SEMANAL",
    )
    hora_envio = models.PositiveSmallIntegerField(
        default=8,
        validators=[MinValueValidator(0), MaxValueValidator(23)],
    )
    minuto_envio = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(59)],
    )
    dia_semana = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(6)],
    )
    dia_mes = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(28)],
    )
    formato = models.CharField(
        max_length=10,
        choices=FORMATO_CHOICES,
        default="XLSX",
    )
    parametros_valores = models.JSONField(default=dict, blank=True)
    destinatarios_emails = models.JSONField(default=list)
    enviar_si_vacio = models.BooleanField(default=False)
    ultima_ejecucion_en = models.DateTimeField(null=True, blank=True)
    proxima_ejecucion_en = models.DateTimeField(null=True, blank=True, db_index=True)
    ultimo_estado = models.CharField(max_length=40, blank=True, default="")
    ultimo_error = models.TextField(blank=True, default="")
    creado_por = models.ForeignKey(
        "core.Usuarios",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="suscripciones_reportes_creadas",
    )

    class Meta:
        db_table = "personalizacion_suscripcion_reporte"
        verbose_name = "Suscripción de Reporte Dinámico"
        verbose_name_plural = "Suscripciones de Reportes Dinámicos"
        ordering = ["proxima_ejecucion_en", "-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "activo", "proxima_ejecucion_en"]),
        ]

    def __str__(self):
        return f"{self.nombre} -> {self.formato} ({self.frecuencia})"
