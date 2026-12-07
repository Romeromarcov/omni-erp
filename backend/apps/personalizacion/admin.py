from django.contrib import admin

from .models import EntidadInstancia, PersonalizacionConfig, PropuestaCambioERP


@admin.register(PersonalizacionConfig)
class PersonalizacionConfigAdmin(admin.ModelAdmin):
    list_display = ["id_empresa", "version", "activo", "fecha_creacion", "fecha_aplicacion"]
    list_filter = ["activo"]
    search_fields = ["descripcion"]


@admin.register(EntidadInstancia)
class EntidadInstanciaAdmin(admin.ModelAdmin):
    list_display = ["nombre_entidad", "id_empresa", "activo", "fecha_creacion"]
    list_filter = ["nombre_entidad", "activo"]
    search_fields = ["nombre_entidad"]


@admin.register(PropuestaCambioERP)
class PropuestaCambioERPAdmin(admin.ModelAdmin):
    list_display = ["titulo", "nivel", "riesgo", "estado", "id_empresa", "fecha_creacion"]
    list_filter = ["nivel", "riesgo", "estado"]
    search_fields = ["titulo", "prompt_usuario"]
    readonly_fields = [
        "id_propuesta",
        "snapshot_previo",
        "l4_spec",
        "l4_dispatch_info",
        "fecha_creacion",
        "fecha_aprobacion",
        "fecha_aplicacion",
        "fecha_reversion",
    ]
