from apps.core.uuid import uuid7

from django.db import models
from django.utils import timezone

from apps.core.models import Empresa, Roles, Usuarios


class TipoAprobacion(models.Model):
    id_tipo_aprobacion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE)
    codigo_tipo = models.CharField(max_length=50)
    nombre_tipo = models.CharField(max_length=100)
    descripcion = models.TextField(null=True, blank=True)
    modulo_origen = models.CharField(max_length=50)
    permitir_autoaprobacion = models.BooleanField(
        default=False,
        help_text="Si es True, permite al solicitante aprobar su propia solicitud (desactivado por defecto por SoD).",
    )
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "gestion_aprobaciones_tipo_aprobacion"
        verbose_name = "Tipo de Aprobación"
        verbose_name_plural = "Tipos de Aprobación"
        unique_together = [["id_empresa", "codigo_tipo"]]


class FlujoAprobacion(models.Model):
    id_flujo_aprobacion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_tipo_aprobacion = models.ForeignKey(TipoAprobacion, on_delete=models.CASCADE)
    id_departamento = models.ForeignKey(
        "core.Departamento",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="flujos_aprobacion",
    )
    orden_etapa = models.IntegerField()
    nombre_etapa = models.CharField(max_length=100)
    rol_aprobador = models.ForeignKey(Roles, null=True, blank=True, on_delete=models.SET_NULL)
    id_usuario_aprobador = models.ForeignKey(Usuarios, null=True, blank=True, on_delete=models.SET_NULL)
    monto_minimo = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    monto_maximo = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    sla_horas = models.PositiveIntegerField(null=True, blank=True)
    escalar_a_rol = models.ForeignKey(
        Roles,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="etapas_escalacion",
    )
    escalar_a_usuario = models.ForeignKey(
        Usuarios,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="etapas_escalacion",
    )
    activo = models.BooleanField(default=True)


class SolicitudAprobacion(models.Model):
    id_solicitud_aprobacion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_tipo_aprobacion = models.ForeignKey(TipoAprobacion, on_delete=models.CASCADE)
    id_departamento = models.ForeignKey(
        "core.Departamento",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="solicitudes_aprobacion",
    )
    id_entidad_origen = models.UUIDField()
    nombre_modelo_origen = models.CharField(max_length=100)
    id_usuario_solicitante = models.ForeignKey(Usuarios, on_delete=models.CASCADE)
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    estado_solicitud = models.CharField(max_length=50)
    comentarios_solicitante = models.TextField(null=True, blank=True)
    fecha_ultima_actualizacion = models.DateTimeField(auto_now=True)
    etapa_actual_flujo = models.ForeignKey(FlujoAprobacion, null=True, blank=True, on_delete=models.SET_NULL)
    # Monto del documento que originó la solicitud; permite re-evaluar qué etapas
    # aplican al avanzar entre etapas multi-nivel sin recargar el documento.
    monto = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    fecha_inicio_etapa = models.DateTimeField(default=timezone.now)
    escalada = models.BooleanField(default=False)
    fecha_escalacion = models.DateTimeField(null=True, blank=True)


class RegistroAprobacion(models.Model):
    id_registro_aprobacion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_solicitud_aprobacion = models.ForeignKey(SolicitudAprobacion, on_delete=models.CASCADE)
    id_flujo_aprobacion_etapa = models.ForeignKey(FlujoAprobacion, on_delete=models.CASCADE)
    id_usuario_aprobador = models.ForeignKey(Usuarios, on_delete=models.CASCADE)
    fecha_decision = models.DateTimeField(auto_now_add=True)
    tipo_decision = models.CharField(max_length=20)
    comentarios = models.TextField(null=True, blank=True)
