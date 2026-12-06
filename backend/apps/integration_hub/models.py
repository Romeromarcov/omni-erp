"""
Integration Hub — Modelos
=========================
Permite a cada empresa (tenant) conectar Omni ERP con cualquier ERP o plataforma
externa. El primer conector funcional es Odoo (todas las versiones vía XML-RPC).

Arquitectura multi-tenant:
  - ConectorProveedor:  catálogo global (seed data) — no tiene id_empresa
  - ConectorInstancia:  una conexión configurada por empresa
  - EntidadSincronizada: mapa externo_id ↔ omni_id por empresa
  - JobSincronizacion:  ejecución de sincronización
  - LogDetalleSincronizacion: log por registro dentro de un job

Eventos emitidos:
  - integration_hub.conector_instancia.creada
  - integration_hub.conector_instancia.activada
  - integration_hub.job_sincronizacion.completado
  - integration_hub.job_sincronizacion.fallido
"""

import logging
import re
from collections.abc import Mapping
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.base_models import OmniBaseModel
from apps.core.fields import EncryptedJSONField
from apps.core.uuid import uuid7

logger = logging.getLogger(__name__)

_TIPO_EVENTO_OUTBOX_RE = re.compile(r"^[a-z][a-z0-9_.-]{1,79}$")


def _validar_sin_nul_recursivo(valor: Any, campo: str) -> None:
    """Rechaza bytes NUL (``\\x00``) en cadenas o estructuras JSON anidadas."""
    if isinstance(valor, Mapping):
        for clave, item in valor.items():
            if "\x00" in str(clave):
                raise ValidationError({campo: "El valor contiene caracteres inválidos."})
            _validar_sin_nul_recursivo(item, campo)
    elif isinstance(valor, (list, tuple)):
        for item in valor:
            _validar_sin_nul_recursivo(item, campo)
    elif isinstance(valor, str) and "\x00" in valor:
        raise ValidationError({campo: "El valor contiene caracteres inválidos."})


# ── Catálogo de proveedores (seed, sin id_empresa) ───────────────────────────


class ConectorProveedor(models.Model):
    """
    Tipo de integración soportada por el sistema (Odoo, SAP, etc.).
    Se puebla con fixtures; no es editable por los tenants.
    """

    ESTADO_CHOICES = [
        ("activo", "Activo"),
        ("beta", "Beta"),
        ("proximamente", "Próximamente"),
    ]

    id_proveedor = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    codigo = models.CharField(
        max_length=50,
        unique=True,
        help_text="Identificador slug del proveedor: odoo, sap_b1, shopify, etc.",
    )
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    icono_url = models.CharField(max_length=500, blank=True)
    versiones_soportadas = models.JSONField(
        default=list,
        help_text="['8', '9', '10', '11', '12', '13', '14', '15', '16', '17', '18']",
    )
    capacidades = models.JSONField(
        default=list,
        help_text=(
            "Lista de entidades soportadas: "
            "['contactos', 'productos', 'pedidos_venta', 'pedidos_compra', "
            "'facturas', 'pagos', 'inventario']"
        ),
    )
    requiere_url = models.BooleanField(default=True)
    requiere_db = models.BooleanField(default=False)
    clase_conector = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text=(
            "Ruta dotted a la clase BaseConnector que implementa este proveedor "
            "(p. ej. 'apps.integration_hub.connectors.odoo.connector.OdooConnector'). "
            "Si se define, el registry la carga dinámicamente sin re-desplegar "
            "(Fase 3); permite reutilizar un conector genérico para varios "
            "proveedores. Si está vacío, se usa el registro estático de apps.py."
        ),
    )
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="activo")
    activo = models.BooleanField(default=True)
    orden = models.PositiveSmallIntegerField(default=100)

    class Meta:
        ordering = ["orden", "nombre"]
        verbose_name = "Conector Proveedor"
        verbose_name_plural = "Conectores Proveedores"

    def __str__(self):
        return self.nombre


# ── Instancia de conector por empresa ────────────────────────────────────────


class ConectorInstancia(models.Model):
    """
    Conexión configurada entre una empresa y un sistema externo.

    Las credenciales se almacenan encriptadas en `configuracion`.
    El campo `configuracion` usa Django's encrypted fields si está disponible,
    de lo contrario se almacena como JSON (debe asegurarse TLS en BD).
    """

    ESTADO_CHOICES = [
        ("configurando", "Configurando"),
        ("activo", "Activo"),
        ("error", "Error de conexión"),
        ("inactivo", "Inactivo"),
    ]
    INTERVALO_CHOICES = [
        (0, "Solo manual"),
        (15, "Cada 15 minutos"),
        (30, "Cada 30 minutos"),
        (60, "Cada hora"),
        (360, "Cada 6 horas"),
        (720, "Cada 12 horas"),
        (1440, "Cada 24 horas"),
    ]

    id_conector = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="conectores",
        db_column="id_empresa",
    )
    id_proveedor = models.ForeignKey(
        ConectorProveedor,
        on_delete=models.PROTECT,
        related_name="instancias",
    )
    nombre = models.CharField(
        max_length=150,
        help_text='Nombre amigable, ej: "Odoo Producción"',
    )
    # Credenciales/config: {host, db, user, api_key, ...}
    # Nunca loguear este campo (R-CODE-8). H-SEC-4: cifrado en reposo (Fernet).
    configuracion = EncryptedJSONField(
        default=dict,
        help_text="Credenciales y configuración de conexión (cifradas en reposo, H-SEC-4).",
    )
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="configurando")
    mensaje_estado = models.TextField(
        blank=True,
        help_text="Detalle del último error o resultado de test de conexión.",
    )
    ultimo_test_conexion = models.DateTimeField(null=True, blank=True)
    ultimo_sync = models.DateTimeField(null=True, blank=True)
    intervalo_sync_minutos = models.PositiveIntegerField(
        choices=INTERVALO_CHOICES,
        default=0,
        help_text="0 = solo sincronización manual.",
    )
    entidades_activas = models.JSONField(
        default=list,
        help_text="Entidades habilitadas para sync: ['contactos', 'productos', ...]",
    )
    version_detectada = models.CharField(
        max_length=50,
        blank=True,
        help_text="Versión del sistema externo detectada al hacer test de conexión.",
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [["id_empresa", "nombre"]]
        indexes = [
            models.Index(fields=["id_empresa", "estado"]),
            models.Index(fields=["id_empresa", "activo"]),
        ]
        verbose_name = "Conector Instancia"
        verbose_name_plural = "Conectores Instancias"

    def __str__(self):
        return f"{self.nombre} ({self.id_empresa})"

    def get_config(self) -> dict:
        """Retorna la configuración. Nunca loguear el resultado (R-CODE-8)."""
        return self.configuracion or {}


# ── Mapa de entidades sincronizadas ──────────────────────────────────────────


class EntidadSincronizada(models.Model):
    """
    Registro del mapeo entre un ID externo y un ID en Omni ERP.
    Permite sincronización incremental y detección de conflictos.
    """

    TIPO_CHOICES = [
        ("contactos", "Contactos / Socios"),
        ("productos", "Productos"),
        ("pedidos_venta", "Pedidos de Venta"),
        ("pedidos_compra", "Pedidos de Compra"),
        ("facturas_venta", "Facturas de Venta"),
        ("facturas_compra", "Facturas de Compra"),
        ("pagos", "Pagos"),
        ("gestiones_cobranza", "Gestiones de Cobranza"),
        ("crm_lead", "Leads CRM"),
        ("inventario", "Movimientos de Inventario"),
        ("empleados", "Empleados"),
    ]

    id_entidad_sync = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_instancia = models.ForeignKey(
        ConectorInstancia,
        on_delete=models.CASCADE,
        related_name="entidades_sincronizadas",
    )
    tipo_entidad = models.CharField(max_length=50, choices=TIPO_CHOICES)
    # ID tal como viene del sistema externo (puede ser int o str)
    id_externo = models.CharField(max_length=255)
    # UUID del registro en Omni (puede ser None si no se pudo crear)
    id_omni = models.CharField(max_length=255, null=True, blank=True)
    # nombre del modelo Django para facilitar lookup
    modelo_omni = models.CharField(
        max_length=150,
        blank=True,
        help_text="Ej: apps.ventas.models.Cliente",
    )
    ultimo_sync = models.DateTimeField(auto_now=True)
    # checksum del payload externo para detectar cambios sin re-comparar campo a campo
    checksum = models.CharField(max_length=64, blank=True)
    # Metadatos por dirección (p. ej. hash_datos_push) para evitar ping-pong en sync bidireccional
    metadatos = models.JSONField(default=dict, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        unique_together = [["id_instancia", "tipo_entidad", "id_externo"]]
        indexes = [
            models.Index(fields=["id_instancia", "tipo_entidad"]),
            models.Index(fields=["id_instancia", "id_omni"]),
        ]
        verbose_name = "Entidad Sincronizada"
        verbose_name_plural = "Entidades Sincronizadas"

    def __str__(self):
        return f"{self.tipo_entidad}:{self.id_externo} → {self.id_omni}"


# ── Job de sincronización ────────────────────────────────────────────────────


class JobSincronizacion(models.Model):
    """Representa una ejecución de sincronización (manual o automática)."""

    ESTADO_CHOICES = [
        ("pendiente", "Pendiente"),
        ("en_progreso", "En progreso"),
        ("completado", "Completado"),
        ("completado_con_errores", "Completado con errores"),
        ("fallido", "Fallido"),
        ("cancelado", "Cancelado"),
    ]
    DIRECCION_CHOICES = [
        ("inbound", "Externo → Omni"),
        ("outbound", "Omni → Externo"),
        ("bidireccional", "Bidireccional"),
    ]

    id_job = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_instancia = models.ForeignKey(
        ConectorInstancia,
        on_delete=models.CASCADE,
        related_name="jobs",
    )
    tipo_entidad = models.CharField(max_length=50)
    direccion = models.CharField(max_length=20, choices=DIRECCION_CHOICES, default="inbound")
    estado = models.CharField(max_length=30, choices=ESTADO_CHOICES, default="pendiente")
    # Contadores
    total_registros = models.PositiveIntegerField(default=0)
    procesados = models.PositiveIntegerField(default=0)
    creados = models.PositiveIntegerField(default=0)
    actualizados = models.PositiveIntegerField(default=0)
    omitidos = models.PositiveIntegerField(default=0)
    fallidos = models.PositiveIntegerField(default=0)
    # Resumen de errores (máx 50 para no inflar la BD)
    resumen_errores = models.JSONField(default=list)
    iniciado_en = models.DateTimeField(null=True, blank=True)
    completado_en = models.DateTimeField(null=True, blank=True)
    iniciado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs_sincronizacion",
        help_text="Null = iniciado por tarea automática (Celery)",
    )
    celery_task_id = models.CharField(max_length=255, blank=True)
    # Parámetros del job (ej: {"desde": "2024-01-01", "limite": 100})
    parametros = models.JSONField(default=dict)

    class Meta:
        ordering = ["-iniciado_en"]
        indexes = [
            models.Index(fields=["id_instancia", "estado"]),
            models.Index(fields=["id_instancia", "tipo_entidad"]),
        ]
        verbose_name = "Job Sincronización"
        verbose_name_plural = "Jobs Sincronización"

    def __str__(self):
        return f"Job {self.tipo_entidad} [{self.estado}] — {self.id_instancia.nombre}"

    @property
    def duracion_segundos(self):
        if self.iniciado_en and self.completado_en:
            return (self.completado_en - self.iniciado_en).total_seconds()
        return None


# ── Log detallado por registro ───────────────────────────────────────────────


class LogDetalleSincronizacion(models.Model):
    """Log por registro individual dentro de un job de sincronización."""

    OPERACION_CHOICES = [
        ("crear", "Creado"),
        ("actualizar", "Actualizado"),
        ("omitir", "Omitido (sin cambios)"),
        ("error", "Error"),
        ("conflicto", "Conflicto"),
    ]

    id_log = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_job = models.ForeignKey(
        JobSincronizacion,
        on_delete=models.CASCADE,
        related_name="logs_detalle",
    )
    id_externo = models.CharField(max_length=255, blank=True)
    id_omni = models.CharField(max_length=255, blank=True)
    operacion = models.CharField(max_length=20, choices=OPERACION_CHOICES)
    # No almacenar datos completos de clientes/proveedores (R-CODE-8: sin datos sensibles)
    resumen_externo = models.JSONField(
        default=dict,
        help_text="Campos no sensibles del payload externo para debug.",
    )
    mensaje_error = models.TextField(blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado_en"]
        indexes = [
            models.Index(fields=["id_job", "operacion"]),
        ]
        verbose_name = "Log Detalle Sincronización"
        verbose_name_plural = "Logs Detalle Sincronización"

    def __str__(self):
        return f"{self.operacion}: {self.id_externo} → {self.id_omni}"


# ── Cola transaccional Outbox multi-tenant (Omni Connect S7–S9) ──────────────


class EventoOutbox(OmniBaseModel):
    """Cola transaccional Outbox multi-tenant para despacho idempotente hacia conectores externos."""

    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        PROCESANDO = "PROCESANDO", "Procesando"
        ENVIADO = "ENVIADO", "Enviado"
        FALLIDO = "FALLIDO", "Fallido"
        DLQ = "DLQ", "Dead Letter Queue"

    id_evento = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="eventos_outbox",
    )
    tipo_evento = models.CharField(max_length=80)
    entidad_tipo = models.CharField(max_length=60)
    entidad_id = models.UUIDField()
    clave_idempotencia = models.CharField(max_length=120)
    payload = models.JSONField(default=dict, blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    intentos = models.PositiveSmallIntegerField(default=0)
    max_intentos = models.PositiveSmallIntegerField(default=5)
    proximo_intento_en = models.DateTimeField(default=timezone.now)
    procesado_en = models.DateTimeField(null=True, blank=True)
    ultimo_error = models.TextField(blank=True, default="")

    class Meta:
        db_table = "integration_hub_evento_outbox"
        ordering = ["-fecha_creacion"]
        verbose_name = "Evento Outbox"
        verbose_name_plural = "Eventos Outbox"
        constraints = [
            models.UniqueConstraint(
                fields=["id_empresa", "clave_idempotencia"],
                name="uq_integration_hub_outbox_empresa_clave",
            ),
        ]
        indexes = [
            models.Index(
                fields=["id_empresa", "estado", "proximo_intento_en"],
                name="idx_outbox_emp_est_prox",
            ),
            models.Index(
                fields=["estado", "proximo_intento_en"],
                name="idx_outbox_est_prox",
            ),
            models.Index(
                fields=["id_empresa", "entidad_tipo", "entidad_id"],
                name="idx_outbox_emp_entidad",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.tipo_evento} [{self.estado}] ({self.entidad_tipo}:{self.entidad_id})"

    def clean(self) -> None:
        super().clean()
        errores: dict[str, str] = {}

        tipo_raw = "" if self.tipo_evento is None else str(self.tipo_evento)
        if "\x00" in tipo_raw:
            errores["tipo_evento"] = "tipo_evento contiene caracteres inválidos."
        else:
            tipo_limpio = tipo_raw.strip()
            if not tipo_limpio or not _TIPO_EVENTO_OUTBOX_RE.fullmatch(tipo_limpio):
                errores["tipo_evento"] = (
                    "tipo_evento debe tener entre 2 y 80 caracteres (minúsculas, números, '.', '_' o '-')."
                )
            else:
                self.tipo_evento = tipo_limpio

        entidad_raw = "" if self.entidad_tipo is None else str(self.entidad_tipo)
        if "\x00" in entidad_raw:
            errores["entidad_tipo"] = "entidad_tipo contiene caracteres inválidos."
        else:
            entidad_limpia = entidad_raw.strip()
            if not entidad_limpia:
                errores["entidad_tipo"] = "entidad_tipo es obligatorio."
            else:
                self.entidad_tipo = entidad_limpia

        clave_raw = "" if self.clave_idempotencia is None else str(self.clave_idempotencia)
        if "\x00" in clave_raw:
            errores["clave_idempotencia"] = "clave_idempotencia contiene caracteres inválidos."
        else:
            clave_limpia = clave_raw.strip()
            if not clave_limpia:
                errores["clave_idempotencia"] = "clave_idempotencia es obligatoria."
            elif len(clave_limpia) > 120:
                errores["clave_idempotencia"] = "clave_idempotencia no puede exceder 120 caracteres."
            else:
                self.clave_idempotencia = clave_limpia

        error_raw = "" if self.ultimo_error is None else str(self.ultimo_error)
        if "\x00" in error_raw:
            errores["ultimo_error"] = "ultimo_error contiene caracteres inválidos."

        if not isinstance(self.payload, dict):
            errores["payload"] = "payload debe ser un objeto JSON."
        else:
            try:
                _validar_sin_nul_recursivo(self.payload, "payload")
            except ValidationError:
                errores["payload"] = "payload contiene caracteres inválidos."

        if self.max_intentos is None or int(self.max_intentos) < 1:
            errores["max_intentos"] = "max_intentos debe ser mayor o igual a 1."

        if errores:
            raise ValidationError(errores)


class WebhookEntranteEvento(OmniBaseModel):
    """Registro idempotente y auditado de webhooks entrantes firmados (HMAC-SHA256)."""

    class Estado(models.TextChoices):
        RECIBIDO = "RECIBIDO", "Recibido"
        PROCESADO = "PROCESADO", "Procesado"
        ERROR = "ERROR", "Error"
        DUPLICADO = "DUPLICADO", "Duplicado"

    id_webhook = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="webhooks_entrantes",
    )
    id_instancia = models.ForeignKey(
        ConectorInstancia,
        on_delete=models.CASCADE,
        related_name="webhooks_entrantes",
    )
    delivery_id = models.CharField(max_length=120)
    tipo_evento = models.CharField(max_length=80)
    entidad_tipo = models.CharField(max_length=60, blank=True, default="")
    entidad_externa_id = models.CharField(max_length=120, blank=True, default="")
    payload = models.JSONField(default=dict, blank=True)
    firma_valida = models.BooleanField(default=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.RECIBIDO)
    ip_origen = models.CharField(max_length=64, blank=True, default="")
    procesado_en = models.DateTimeField(null=True, blank=True)
    id_evento_outbox = models.ForeignKey(
        EventoOutbox,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="webhooks_origen",
    )
    error_detalle = models.TextField(blank=True, default="")

    class Meta:
        db_table = "integration_hub_webhook_entrante"
        ordering = ["-fecha_creacion"]
        verbose_name = "Webhook Entrante"
        verbose_name_plural = "Webhooks Entrantes"
        constraints = [
            models.UniqueConstraint(
                fields=["id_instancia", "delivery_id"],
                name="uq_ih_webhook_instancia_delivery",
            ),
        ]
        indexes = [
            models.Index(
                fields=["id_empresa", "estado", "fecha_creacion"],
                name="idx_ih_webhook_emp_est",
            ),
        ]

    def __str__(self) -> str:
        return f"Webhook {self.tipo_evento} [{self.estado}] ({self.delivery_id})"

    def clean(self) -> None:
        super().clean()
        errores: dict[str, str] = {}
        delivery_raw = "" if self.delivery_id is None else str(self.delivery_id)
        if "\x00" in delivery_raw or not delivery_raw.strip():
            errores["delivery_id"] = "delivery_id es obligatorio y no puede contener NUL."
        else:
            self.delivery_id = delivery_raw.strip()

        tipo_raw = "" if self.tipo_evento is None else str(self.tipo_evento)
        if "\x00" in tipo_raw or not tipo_raw.strip():
            errores["tipo_evento"] = "tipo_evento es obligatorio y no puede contener NUL."
        else:
            self.tipo_evento = tipo_raw.strip()

        for campo in ("entidad_tipo", "entidad_externa_id", "ip_origen"):
            val_campo = "" if getattr(self, campo, None) is None else str(getattr(self, campo))
            if "\x00" in val_campo:
                errores[campo] = f"{campo} no puede contener NUL."

        if not isinstance(self.payload, dict):
            errores["payload"] = "payload debe ser un objeto JSON."
        else:
            try:
                _validar_sin_nul_recursivo(self.payload, "payload")
            except ValidationError:
                errores["payload"] = "payload contiene caracteres inválidos."

        if errores:
            raise ValidationError(errores)
