from django.contrib import admin

from .models import AsignacionHorario, FeriadoLaboral, HorarioTrabajo, RegistroAsistencia, ResumenAsistenciaDiario


@admin.register(HorarioTrabajo)
class HorarioTrabajoAdmin(admin.ModelAdmin):
    list_display = ["nombre_horario"]
    list_filter = ["activo"]
    search_fields = ["nombre_horario", "descripcion"]


@admin.register(FeriadoLaboral)
class FeriadoLaboralAdmin(admin.ModelAdmin):
    list_display = ["fecha", "nombre", "id_empresa", "es_recurrente_anual", "activo"]
    list_filter = ["activo", "es_recurrente_anual"]
    search_fields = ["nombre"]


@admin.register(AsignacionHorario)
class AsignacionHorarioAdmin(admin.ModelAdmin):
    list_display = ["fecha_inicio", "fecha_fin"]
    list_filter = ["activo"]


@admin.register(RegistroAsistencia)
class RegistroAsistenciaAdmin(admin.ModelAdmin):
    list_display = ["fecha_hora_marcado", "fecha_creacion"]


@admin.register(ResumenAsistenciaDiario)
class ResumenAsistenciaDiarioAdmin(admin.ModelAdmin):
    list_display = ["estado_revision", "fecha_creacion"]
