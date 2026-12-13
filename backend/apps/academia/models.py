"""Modelos multi-tenant de Academia Omni 360 (Plan 12 · Ola E)."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.core.base_models import TenantModel
from apps.core.uuid import uuid7

CODIGOS_RUTAS_OFICIALES: tuple[str, ...] = (
    "ESENCIAL_OMNI",
    "CAJERO_POS",
    "VENDEDOR_CRM",
    "ALMACEN_DESPACHO",
    "COBRANZA_TESORERIA",
    "CONTADOR_FISCAL_VE",
)

RUTA_CHOICES = [
    ("ESENCIAL_OMNI", "Dominio Esencial de Omni ERP"),
    ("CAJERO_POS", "Cajero POS Trimonetario, Pagos Mixtos e IGTF"),
    ("VENDEDOR_CRM", "Ejecutivo Comercial, Preventa & Omni Connect"),
    ("ALMACEN_DESPACHO", "Galpón, Picking Cajas + Unidades y Despacho TMS"),
    ("COBRANZA_TESORERIA", "Analista de CxC, Retenciones Cliente y Conciliación"),
    ("CONTADOR_FISCAL_VE", "Contabilidad Dual VEN-NIF, SENIAT 360° y Reportes Dinámicos IA"),
]


class ConfiguracionAcademiaEmpresa(TenantModel):
    """Política corporativa de capacitación y certificación operativa por empresa."""

    id_configuracion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="configuraciones_academia",
    )
    umbral_aprobacion_examen = models.PositiveSmallIntegerField(
        default=85,
        help_text="Porcentaje mínimo (70..100) requerido para aprobar el examen final y emitir certificado.",
    )
    exigir_certificacion_pos = models.BooleanField(
        default=False,
        help_text="Cuando es True, bloquea la apertura de sesión de caja POS a usuarios sin certificado CAJERO_POS.",
    )
    habilitar_misiones_reales = models.BooleanField(
        default=True,
        help_text="Habilita las misiones prácticas Día 1 verificadas en servidor contra el ORM.",
    )

    class Meta:
        db_table = "academia_configuracion_empresa"
        verbose_name = "Configuración de Academia por Empresa"
        verbose_name_plural = "Configuraciones de Academia por Empresa"
        unique_together = (("id_empresa",),)
        ordering = ["-fecha_creacion"]
        constraints = [
            models.CheckConstraint(
                condition=Q(umbral_aprobacion_examen__gte=70) & Q(umbral_aprobacion_examen__lte=100),
                name="academia_cfg_umbral_70_100",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.umbral_aprobacion_examen is None or not (70 <= int(self.umbral_aprobacion_examen) <= 100):
            raise ValidationError(
                {"umbral_aprobacion_examen": "El umbral de aprobación debe estar entre 70 y 100 puntos."}
            )

    def __str__(self) -> str:
        return f"AcademiaConfig({self.id_empresa_id}, umbral={self.umbral_aprobacion_examen}%, pos={self.exigir_certificacion_pos})"


class ProgresoRutaAcademia(TenantModel):
    """Avance gamificado, XP y certificación oficial de un usuario en una ruta de aprendizaje."""

    id_progreso = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="progresos_academia",
    )
    usuario = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.CASCADE,
        related_name="progresos_academia",
    )
    codigo_ruta = models.CharField(max_length=50, choices=RUTA_CHOICES, db_index=True)
    lecciones_completadas = models.JSONField(default=list, blank=True)
    simuladores_completados = models.JSONField(default=list, blank=True)
    misiones_completadas = models.JSONField(default=list, blank=True)
    porcentaje_avance = models.PositiveSmallIntegerField(default=0)
    puntos_xp = models.PositiveIntegerField(default=0)
    certificado_emitido = models.BooleanField(default=False, db_index=True)
    codigo_certificado = models.CharField(max_length=60, blank=True, default="")
    fecha_certificacion = models.DateTimeField(null=True, blank=True)
    puntaje_mejor_examen = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "academia_progreso_ruta"
        verbose_name = "Progreso de Ruta Academia"
        verbose_name_plural = "Progresos de Rutas Academia"
        unique_together = (("id_empresa", "usuario", "codigo_ruta"),)
        ordering = ["-puntos_xp", "codigo_ruta"]
        indexes = [
            models.Index(fields=["id_empresa", "usuario"]),
            models.Index(fields=["id_empresa", "codigo_ruta", "certificado_emitido"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(porcentaje_avance__gte=0) & Q(porcentaje_avance__lte=100),
                name="academia_prog_avance_0_100",
            ),
            models.CheckConstraint(
                condition=Q(puntaje_mejor_examen__gte=0) & Q(puntaje_mejor_examen__lte=100),
                name="academia_prog_mejor_examen_0_100",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.codigo_ruta not in CODIGOS_RUTAS_OFICIALES:
            raise ValidationError({"codigo_ruta": f"Ruta '{self.codigo_ruta}' no reconocida en Academia Omni 360."})
        if not (0 <= int(self.porcentaje_avance or 0) <= 100):
            raise ValidationError({"porcentaje_avance": "El porcentaje de avance debe estar entre 0 y 100."})
        if not (0 <= int(self.puntaje_mejor_examen or 0) <= 100):
            raise ValidationError({"puntaje_mejor_examen": "El puntaje del examen debe estar entre 0 y 100."})

    def __str__(self) -> str:
        return f"Progreso({self.usuario_id}, {self.codigo_ruta}, {self.porcentaje_avance}%)"


class MisionPracticaUsuario(TenantModel):
    """Misión real Día 1 verificada exclusivamente en servidor sobre registros creados tras ``iniciada_en``."""

    ESTADOS = [
        ("EN_PROGRESO", "En progreso"),
        ("COMPLETADA", "Completada"),
    ]

    id_mision_usuario = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="misiones_academia",
    )
    usuario = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.CASCADE,
        related_name="misiones_academia",
    )
    codigo_ruta = models.CharField(max_length=50, choices=RUTA_CHOICES)
    codigo_mision = models.CharField(max_length=60, db_index=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default="EN_PROGRESO", db_index=True)
    iniciada_en = models.DateTimeField()
    completada_en = models.DateTimeField(null=True, blank=True)
    evidencia_json = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "academia_mision_usuario"
        verbose_name = "Misión Práctica de Usuario"
        verbose_name_plural = "Misiones Prácticas de Usuarios"
        unique_together = (("id_empresa", "usuario", "codigo_mision"),)
        ordering = ["-iniciada_en"]
        indexes = [
            models.Index(fields=["id_empresa", "usuario", "estado"]),
        ]

    def clean(self) -> None:
        super().clean()
        if self.codigo_ruta not in CODIGOS_RUTAS_OFICIALES:
            raise ValidationError({"codigo_ruta": f"Ruta '{self.codigo_ruta}' no reconocida."})

    def __str__(self) -> str:
        return f"Mision({self.usuario_id}, {self.codigo_mision}, {self.estado})"


class SesionExamenAcademia(TenantModel):
    """Sesión de examen final anti-trampa calificada 100 % en servidor.

    ``preguntas_presentadas_json`` guarda únicamente el enunciado y las opciones barajadas sin clave.
    ``clave_respuestas_servidor_json`` permanece exclusivamente en base de datos y JAMÁS se serializa.
    """

    ESTADOS = [
        ("EN_CURSO", "En curso"),
        ("APROBADO", "Aprobado"),
        ("REPROBADO", "Reprobado"),
        ("EXPIRADO", "Expirado"),
    ]

    id_sesion_examen = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="sesiones_examen_academia",
    )
    usuario = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.CASCADE,
        related_name="sesiones_examen_academia",
    )
    codigo_ruta = models.CharField(max_length=50, choices=RUTA_CHOICES, db_index=True)
    preguntas_presentadas_json = models.JSONField(default=list, blank=True)
    clave_respuestas_servidor_json = models.JSONField(default=dict, blank=True)
    respuestas_usuario_json = models.JSONField(default=dict, blank=True)
    indice_actual = models.PositiveSmallIntegerField(default=0)
    total_preguntas = models.PositiveSmallIntegerField(default=8)
    puntaje_porcentaje = models.PositiveSmallIntegerField(default=0)
    umbral_requerido = models.PositiveSmallIntegerField(default=85)
    estado = models.CharField(max_length=15, choices=ESTADOS, default="EN_CURSO", db_index=True)
    iniciada_en = models.DateTimeField()
    finalizada_en = models.DateTimeField(null=True, blank=True)
    expira_en = models.DateTimeField()

    class Meta:
        db_table = "academia_sesion_examen"
        verbose_name = "Sesión de Examen Academia"
        verbose_name_plural = "Sesiones de Examen Academia"
        ordering = ["-iniciada_en"]
        indexes = [
            models.Index(fields=["id_empresa", "usuario", "codigo_ruta", "estado"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(puntaje_porcentaje__gte=0) & Q(puntaje_porcentaje__lte=100),
                name="academia_exam_puntaje_0_100",
            ),
            models.CheckConstraint(
                condition=Q(umbral_requerido__gte=70) & Q(umbral_requerido__lte=100),
                name="academia_exam_umbral_70_100",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.codigo_ruta not in CODIGOS_RUTAS_OFICIALES:
            raise ValidationError({"codigo_ruta": f"Ruta '{self.codigo_ruta}' no reconocida."})

    def __str__(self) -> str:
        return f"SesionExamen({self.usuario_id}, {self.codigo_ruta}, {self.estado}, {self.puntaje_porcentaje}%)"
