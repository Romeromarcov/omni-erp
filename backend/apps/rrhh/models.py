from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models

from apps.core.uuid import uuid7


class Cargo(models.Model):
    empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, null=True, blank=True)
    referencia_externa = models.CharField(max_length=100, null=True, blank=True)
    documento_json = models.JSONField(null=True, blank=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Empleado(models.Model):
    empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="empleados")
    referencia_externa = models.CharField(max_length=100, null=True, blank=True)
    documento_json = models.JSONField(null=True, blank=True)
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    cedula = models.CharField(max_length=20)
    cargo = models.ForeignKey(Cargo, on_delete=models.SET_NULL, null=True, blank=True)
    fecha_ingreso = models.DateField()
    salario_mensual = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    fecha_egreso = models.DateField(null=True, blank=True)
    motivo_egreso = models.CharField(
        max_length=40,
        choices=[
            ("RENUNCIA", "Renuncia voluntaria"),
            ("DESPIDO_JUSTIFICADO", "Despido justificado"),
            ("DESPIDO_INJUSTIFICADO", "Despido injustificado"),
            ("MUTUO_ACUERDO", "Mutuo acuerdo"),
            ("JUBILACION", "Jubilación"),
            ("OTRO", "Otro"),
        ],
        blank=True,
        default="",
    )
    estado_laboral = models.CharField(
        max_length=20,
        choices=[
            ("ACTIVO", "Activo"),
            ("VACACIONES", "En vacaciones"),
            ("SUSPENDIDO", "Suspendido"),
            ("EGRESADO", "Egresado"),
        ],
        default="ACTIVO",
        db_index=True,
    )
    dias_vacaciones_acumulados = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("0.00"))
    dias_vacaciones_disfrutados = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("0.00"))
    banco = models.CharField(max_length=80, blank=True, default="")
    numero_cuenta = models.CharField(max_length=32, blank=True, default="")
    tipo_cuenta = models.CharField(
        max_length=16,
        choices=[("CORRIENTE", "Corriente"), ("AHORRO", "Ahorro")],
        blank=True,
        default="",
    )
    telefono_pago_movil = models.CharField(max_length=25, blank=True, default="")
    activo = models.BooleanField(default=True)
    # Enlace al Contacto unificado (strangler fig — nullable durante transición)
    contacto = models.OneToOneField(
        "core.Contacto",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="empleado",
    )

    class Meta:
        db_table = "rrhh_empleado"
        verbose_name = "Empleado"
        verbose_name_plural = "Empleados"
        unique_together = [["empresa", "cedula"]]

    @property
    def dias_vacaciones_disponibles(self) -> Decimal:
        acum = Decimal(str(self.dias_vacaciones_acumulados or 0))
        disf = Decimal(str(self.dias_vacaciones_disfrutados or 0))
        return max(Decimal("0.00"), acum - disf)

    def clean(self) -> None:
        super().clean()
        if self.fecha_egreso and self.fecha_ingreso and self.fecha_egreso < self.fecha_ingreso:
            raise ValidationError({"fecha_egreso": "La fecha de egreso no puede ser anterior a la fecha de ingreso."})
        if self.numero_cuenta:
            digitos = "".join(ch for ch in str(self.numero_cuenta) if ch.isdigit())
            if len(digitos) < 10 or len(digitos) > 32 or digitos == "0" * len(digitos):
                raise ValidationError(
                    {"numero_cuenta": "El número de cuenta bancaria debe contener entre 10 y 32 dígitos válidos."}
                )

    def __str__(self):
        return f"{self.nombre} {self.apellido} ({self.cedula})"


class Beneficio(models.Model):
    id_beneficio = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="beneficios")
    nombre_beneficio = models.CharField(max_length=100)
    descripcion = models.TextField(null=True, blank=True)
    tipo_beneficio = models.CharField(
        max_length=20,
        choices=[
            ("MONETARIO", "Monetario"),
            ("NO_MONETARIO", "No Monetario"),
            ("TIEMPO", "Tiempo"),
            ("SALUD", "Salud"),
            ("EDUCACION", "Educación"),
            ("TRANSPORTE", "Transporte"),
            ("ALIMENTACION", "Alimentación"),
            ("OTRO", "Otro"),
        ],
    )
    monto_fijo = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    porcentaje_salario = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    es_obligatorio = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "rrhh_beneficio"
        verbose_name = "Beneficio"
        verbose_name_plural = "Beneficios"

    def __str__(self):
        return self.nombre_beneficio


class BeneficioEmpleado(models.Model):
    id_beneficio_empleado = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empleado = models.ForeignKey("Empleado", on_delete=models.CASCADE, related_name="beneficios")
    id_beneficio = models.ForeignKey("Beneficio", on_delete=models.CASCADE, related_name="asignaciones")
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(null=True, blank=True)
    monto_personalizado = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    porcentaje_personalizado = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    estado = models.CharField(
        max_length=20,
        choices=[("ACTIVO", "Activo"), ("SUSPENDIDO", "Suspendido"), ("TERMINADO", "Terminado")],
        default="ACTIVO",
    )
    observaciones = models.TextField(null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "rrhh_beneficio_empleado"
        verbose_name = "Beneficio de Empleado"
        verbose_name_plural = "Beneficios de Empleados"

    def __str__(self):
        return f"{self.id_empleado.nombre} {self.id_empleado.apellido} - {self.id_beneficio.nombre_beneficio}"


class TipoLicencia(models.Model):
    id_tipo_licencia = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey("core.Empresa", on_delete=models.CASCADE, related_name="tipos_licencia")
    nombre_tipo = models.CharField(max_length=100)
    descripcion = models.TextField(null=True, blank=True)
    es_remunerada = models.BooleanField(default=True)
    dias_maximos_por_año = models.IntegerField(null=True, blank=True)
    requiere_aprobacion = models.BooleanField(default=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "rrhh_tipo_licencia"
        verbose_name = "Tipo de Licencia"
        verbose_name_plural = "Tipos de Licencia"

    def __str__(self):
        return self.nombre_tipo


class LicenciaEmpleado(models.Model):
    id_licencia = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empleado = models.ForeignKey("Empleado", on_delete=models.CASCADE, related_name="licencias")
    id_tipo_licencia = models.ForeignKey("TipoLicencia", on_delete=models.CASCADE, related_name="licencias")
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    dias_solicitados = models.IntegerField()
    motivo = models.TextField()
    estado = models.CharField(
        max_length=20,
        choices=[
            ("PENDIENTE", "Pendiente"),
            ("APROBADA", "Aprobada"),
            ("RECHAZADA", "Rechazada"),
            ("EN_CURSO", "En Curso"),
            ("FINALIZADA", "Finalizada"),
            ("CANCELADA", "Cancelada"),
        ],
        default="PENDIENTE",
    )
    id_aprobador = models.ForeignKey(
        "Empleado", on_delete=models.SET_NULL, null=True, blank=True, related_name="licencias_aprobadas"
    )
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)
    observaciones_aprobacion = models.TextField(null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "rrhh_licencia_empleado"
        verbose_name = "Licencia de Empleado"
        verbose_name_plural = "Licencias de Empleados"

    def __str__(self):
        return f"{self.id_empleado.nombre} {self.id_empleado.apellido} - {self.id_tipo_licencia.nombre_tipo}"
