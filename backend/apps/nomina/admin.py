from django.contrib import admin

from .models import (
    ConceptoNomina,
    CuotaPrestamoNomina,
    DetalleNomina,
    LiquidacionEmpleado,
    Nomina,
    NominaExtrasalarial,
    PeriodoNomina,
    ProcesoNomina,
    ProcesoNominaExtrasalarial,
    VacacionIndividual,
)

# Register your models here.

# Registraciones agregadas automáticamente


@admin.register(PeriodoNomina)
class PeriodoNominaAdmin(admin.ModelAdmin):
    list_display = ["__str__"]
    search_fields = ["__str__"]


@admin.register(ConceptoNomina)
class ConceptoNominaAdmin(admin.ModelAdmin):
    list_display = ["__str__"]
    search_fields = ["__str__"]


@admin.register(ProcesoNomina)
class ProcesoNominaAdmin(admin.ModelAdmin):
    list_display = ["__str__"]
    search_fields = ["__str__"]


@admin.register(Nomina)
class NominaAdmin(admin.ModelAdmin):
    list_display = ["__str__"]
    search_fields = ["__str__"]


@admin.register(DetalleNomina)
class DetalleNominaAdmin(admin.ModelAdmin):
    list_display = ["__str__"]
    search_fields = ["__str__"]


@admin.register(ProcesoNominaExtrasalarial)
class ProcesoNominaExtrasalarialAdmin(admin.ModelAdmin):
    list_display = ["__str__"]
    search_fields = ["__str__"]


@admin.register(NominaExtrasalarial)
class NominaExtrasalarialAdmin(admin.ModelAdmin):
    list_display = ["__str__"]
    search_fields = ["__str__"]


@admin.register(CuotaPrestamoNomina)
class CuotaPrestamoNominaAdmin(admin.ModelAdmin):
    list_display = ["id_prestamo", "numero_cuota", "monto_cuota", "estado", "fecha_descuento"]
    list_filter = ["estado", "ambito"]


@admin.register(VacacionIndividual)
class VacacionIndividualAdmin(admin.ModelAdmin):
    list_display = ["id_empleado", "fecha_inicio", "fecha_fin", "monto_total", "estado"]
    list_filter = ["estado"]


@admin.register(LiquidacionEmpleado)
class LiquidacionEmpleadoAdmin(admin.ModelAdmin):
    list_display = ["id_empleado", "fecha_egreso", "motivo_egreso", "neto_pagar", "estado"]
    list_filter = ["estado", "motivo_egreso"]
