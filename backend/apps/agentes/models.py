from decimal import Decimal

from apps.core import llm_gateway
from apps.core.fields import EncryptedJSONField
from apps.core.uuid import uuid7

from django.db import models


AGENTE_CHOICES = [
    ("clasificador_gastos", "Clasificador de Gastos"),
    ("cobranza_estratega", "Estratega de Cobranza"),
    ("reorden_sugeridor", "Sugeridor de Reorden"),
    ("personalizacion_capa2", "Personalización Capa 2"),
    ("connect_calificador", "Calificador de Leads Connect"),
    ("connect_seguimiento", "Seguimiento Comercial Connect"),
    ("tesorero_conciliador", "Tesorero Pre-Conciliación Bancaria"),
    ("logistico_ruteo", "Logístico Optimización y Re-Ruteo"),
    ("cfo_copilot_trimonetario", "CFO Copilot Trimonetario"),
]


class NivelAutonomia(models.TextChoices):
    """
    Niveles de autonomía de un agente (R-PROC-8).

    SOMBRA     — Solo observa y registra predicciones. No ejecuta ninguna acción.
    SUGERENCIA — Propone acciones al usuario; el humano aprueba antes de ejecutar.
    AUTONOMO   — Ejecuta acciones sin aprobación humana dentro de los límites configurados.
    """

    SOMBRA = "SOMBRA", "Sombra (solo observa)"
    SUGERENCIA = "SUGERENCIA", "Sugerencia (requiere aprobación humana)"
    AUTONOMO = "AUTONOMO", "Autónomo (ejecuta sin intervención)"


class ConfigAgente(models.Model):
    """
    Configuración por empresa de un agente específico.

    Permite al superadmin o al tenant controlar el nivel de autonomía,
    los umbrales de confianza y si el agente está activo para esa empresa.
    """

    id_config = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="configs_agentes",
        db_index=True,
    )
    agente = models.CharField(
        max_length=50,
        choices=AGENTE_CHOICES,
        db_index=True,
    )
    nivel_autonomia = models.CharField(
        max_length=20,
        choices=NivelAutonomia.choices,
        default=NivelAutonomia.SOMBRA,
    )
    umbral_confianza_minimo = models.FloatField(
        default=0.80,
        help_text="Confianza mínima (0.0–1.0) para que el agente actúe automáticamente.",
    )
    activo = models.BooleanField(default=True)
    max_acciones_por_dia = models.IntegerField(
        default=100,
        help_text="Límite de acciones autónomas por día (solo aplica si nivel=AUTONOMO).",
    )
    config_extra = models.JSONField(default=dict, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "agentes_config_agente"
        verbose_name = "Configuración de Agente"
        verbose_name_plural = "Configuraciones de Agentes"
        unique_together = [["id_empresa", "agente"]]

    def __str__(self) -> str:
        return f"{self.agente} @ {self.id_empresa_id} [{self.nivel_autonomia}]"


class PrediccionAgente(models.Model):
    """
    Registro inmutable de cada predicción emitida por un agente en shadow mode.
    Nunca modifica datos de negocio; solo observa y predice.
    """

    AGENTE_CHOICES = AGENTE_CHOICES
    RESULTADO_CHOICES = [
        ("aceptada", "Aceptada por humano"),
        ("rechazada", "Rechazada por humano"),
        ("pendiente", "Pendiente revisión"),
    ]

    id_prediccion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, db_index=True)
    agente = models.CharField(max_length=50, choices=AGENTE_CHOICES, db_index=True)

    # Entrada
    input_texto = models.TextField()
    input_monto = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    input_metadata = models.JSONField(default=dict, blank=True)

    # Salida
    categoria_predicha = models.CharField(max_length=100)
    confianza = models.FloatField()  # 0.0 – 1.0
    razonamiento = models.TextField(blank=True)
    alternativas = models.JSONField(default=list, blank=True)

    # Evaluación humana
    resultado_humano = models.CharField(max_length=20, choices=RESULTADO_CHOICES, default="pendiente")
    categoria_correcta = models.CharField(max_length=100, blank=True)

    # Metadatos
    modelo_llm = models.CharField(max_length=100, default="fallback")
    latencia_ms = models.IntegerField(default=0)
    fecha_prediccion = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=["id_empresa", "agente", "fecha_prediccion"]),
            models.Index(fields=["agente", "resultado_humano"]),
        ]
        ordering = ["-fecha_prediccion"]

    @property
    def nombre_modelo_aprobacion(self) -> str:
        return "agentes.PrediccionAgente"

    def __str__(self):
        return f"{self.agente}:{self.categoria_predicha}({self.confianza:.0%})"


class EjecucionAgente(models.Model):
    """
    Registro de una ejecución asíncrona de un agente IA vía Celery (Plan 05 P2-2).

    Permite encolar análisis fuera del request HTTP (`HTTP 202 Accepted`),
    consultar su progreso (`pendiente` → `ejecutando` → `completado` | `fallido`)
    y recuperar el resultado estructurado o un error saneado (R-CODE-8).
    """

    ESTADO_CHOICES = [
        ("pendiente", "Pendiente"),
        ("ejecutando", "Ejecutando"),
        ("completado", "Completado"),
        ("fallido", "Fallido"),
    ]

    id_ejecucion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="ejecuciones_agentes",
        db_index=True,
    )
    agente = models.CharField(
        max_length=50,
        choices=AGENTE_CHOICES,
        db_index=True,
    )
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default="pendiente",
        db_index=True,
    )
    celery_task_id = models.CharField(max_length=255, blank=True, db_index=True)
    parametros = models.JSONField(default=dict, blank=True)
    resultado = models.JSONField(default=dict, blank=True)
    mensaje_error = models.TextField(blank=True)
    iniciado_por = models.ForeignKey(
        "core.Usuarios",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="ejecuciones_agentes",
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True, db_index=True)
    fecha_inicio = models.DateTimeField(null=True, blank=True)
    fecha_fin = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "agentes_ejecucion_agente"
        verbose_name = "Ejecución de Agente"
        verbose_name_plural = "Ejecuciones de Agentes"
        ordering = ["-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "-fecha_creacion"]),
            models.Index(fields=["id_empresa", "agente", "estado"]),
        ]

    def __str__(self) -> str:
        return f"{self.agente} [{self.estado}] ({self.id_ejecucion})"


class ConsumoLLM(models.Model):
    """
    Registro persistente e inmutable del consumo de tokens y costo estimado USD
    por tenant en llamadas al gateway LLM (Plan 05 P2-3).
    """

    id_consumo = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="consumos_llm",
        db_index=True,
    )
    proveedor = models.CharField(max_length=50, db_index=True)
    uso = models.CharField(max_length=30, db_index=True)
    modelo = models.CharField(max_length=100, db_index=True)
    tokens_entrada = models.PositiveIntegerField(default=0)
    tokens_salida = models.PositiveIntegerField(default=0)
    costo_estimado_usd = models.DecimalField(
        max_digits=14,
        decimal_places=6,
        default=Decimal("0.000000"),
    )
    latencia_ms = models.PositiveIntegerField(default=0)
    creado_en = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "agentes_consumo_llm"
        verbose_name = "Consumo LLM"
        verbose_name_plural = "Consumos LLM"
        ordering = ["-creado_en"]
        indexes = [
            models.Index(fields=["id_empresa", "-creado_en"]),
            models.Index(fields=["id_empresa", "uso", "modelo"]),
        ]

    def __str__(self) -> str:
        emp = self.id_empresa_id or "global"
        return f"{self.proveedor}/{self.modelo} [{self.uso}] @ {emp} (${self.costo_estimado_usd})"


PROVEEDOR_LLM_CHOICES = [(prov, str(cfg.get("nombre", prov))) for prov, cfg in llm_gateway.PROVEEDORES_CONFIG.items()]

MODO_FACTURACION_CHOICES = [
    ("BYO_KEY", "BYO-Key (clave propia de la empresa)"),
    ("OMNI_METERED", "Omni Metered (pool global)"),
]

TIPO_FEEDBACK_LECCION_CHOICES = [
    ("aceptada", "Aceptada"),
    ("rechazada", "Rechazada"),
    ("corregida", "Corregida"),
]

TRIGGER_AGENTE_CHOICES = [
    ("CONVERSACIONAL", "Conversacional"),
    ("PROGRAMADO", "Programado"),
    ("EVENTO", "Evento"),
]


class ProveedorLLMEmpresa(models.Model):
    """
    Configuración de proveedor LLM por empresa (BYO-Key / presupuesto / prioridad).
    """

    id_proveedor = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="proveedores_llm",
        db_index=True,
    )
    nombre = models.CharField(max_length=100)
    proveedor = models.CharField(max_length=40, choices=PROVEEDOR_LLM_CHOICES, db_index=True)
    modelo_defecto = models.CharField(max_length=120, blank=True, default="")
    modelo_fallback = models.CharField(max_length=120, blank=True, default="")
    base_url = models.CharField(max_length=500, blank=True, default="")
    credenciales = EncryptedJSONField(default=dict, blank=True)
    modo_facturacion = models.CharField(
        max_length=20,
        choices=MODO_FACTURACION_CHOICES,
        default="BYO_KEY",
    )
    usos_permitidos = models.JSONField(default=list, blank=True)
    prioridad = models.PositiveSmallIntegerField(default=10)
    presupuesto_mensual_usd = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    activo = models.BooleanField(default=True, db_index=True)
    ultimo_test_ok = models.BooleanField(null=True, blank=True)
    ultimo_test_fecha = models.DateTimeField(null=True, blank=True)
    ultimo_test_mensaje = models.CharField(max_length=255, blank=True, default="")
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "agentes_proveedor_llm_empresa"
        verbose_name = "Proveedor LLM por Empresa"
        verbose_name_plural = "Proveedores LLM por Empresa"
        ordering = ["prioridad", "nombre"]
        indexes = [
            models.Index(fields=["id_empresa", "activo", "prioridad"]),
        ]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.proveedor}) @ {self.id_empresa_id}"


class LeccionAgenteEmpresa(models.Model):
    """
    Memoria de lecciones aprendidas por tenant a partir del feedback humano sobre
    predicciones de agentes (bucle cerrado de auto-mejora, ADR-017).
    """

    id_leccion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="lecciones_agentes",
        db_index=True,
    )
    agente = models.CharField(max_length=50, db_index=True)
    prediccion = models.ForeignKey(
        PrediccionAgente,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="lecciones",
    )
    contexto_clave = models.CharField(max_length=255, db_index=True)
    categoria_predicha = models.CharField(max_length=100, blank=True, default="")
    categoria_correcta = models.CharField(max_length=100, blank=True, default="")
    tipo_feedback = models.CharField(
        max_length=20,
        choices=TIPO_FEEDBACK_LECCION_CHOICES,
        default="rechazada",
    )
    regla_aprendida = models.TextField()
    es_obligatoria = models.BooleanField(default=False, db_index=True)
    veces_aplicada = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True, db_index=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True, db_index=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "agentes_leccion_agente_empresa"
        verbose_name = "Lección de Agente por Empresa"
        verbose_name_plural = "Lecciones de Agentes por Empresa"
        ordering = ["-es_obligatoria", "-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "agente", "activo"]),
            models.Index(fields=["id_empresa", "agente", "es_obligatoria"]),
        ]

    def __str__(self) -> str:
        return f"[{self.agente}] {self.tipo_feedback}: {self.contexto_clave[:40]}"


class AgenteDefinicion(models.Model):
    """
    Definición declarativa de agente L2 por empresa (ADR-010 §5 / ADR-017).

    Ejecuta herramientas MCP acotadas por allowlist intersectada con
    ``empresa.modulos_activos`` y permisos RBAC del usuario (cero ``eval``/``exec``).
    """

    id_agente = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="agentes_definiciones",
        db_index=True,
    )
    codigo = models.CharField(max_length=64, db_index=True)
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True, default="")
    instrucciones = models.TextField()
    tools_mcp_permitidas = models.JSONField(default=list, blank=True)
    modelo_preferido = models.CharField(max_length=120, blank=True, default="")
    nivel_autonomia = models.CharField(
        max_length=20,
        choices=NivelAutonomia.choices,
        default=NivelAutonomia.SUGERENCIA,
    )
    trigger_tipo = models.CharField(
        max_length=30,
        choices=TRIGGER_AGENTE_CHOICES,
        default="CONVERSACIONAL",
    )
    presupuesto_tokens_max = models.PositiveIntegerField(default=4096)
    rate_limit_por_hora = models.PositiveIntegerField(default=30)
    activo = models.BooleanField(default=True, db_index=True)
    creado_por = models.ForeignKey(
        "core.Usuarios",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="agentes_l2_creados",
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "agentes_agente_definicion"
        verbose_name = "Definición de Agente L2"
        verbose_name_plural = "Definiciones de Agentes L2"
        unique_together = [["id_empresa", "codigo"]]
        ordering = ["nombre"]
        indexes = [
            models.Index(fields=["id_empresa", "activo"]),
        ]

    def __str__(self) -> str:
        return f"{self.codigo} ({self.nombre}) @ {self.id_empresa_id}"
