from django.contrib import admin

from .models import (
    AgenteDefinicion,
    ConsumoLLM,
    EjecucionAgente,
    LeccionAgenteEmpresa,
    PrediccionAgente,
    ProveedorLLMEmpresa,
)


@admin.register(PrediccionAgente)
class PrediccionAgenteAdmin(admin.ModelAdmin):
    list_display = ["agente", "categoria_predicha", "confianza", "resultado_humano", "fecha_prediccion", "id_empresa"]
    list_filter = ["agente", "resultado_humano", "fecha_prediccion"]
    search_fields = ["input_texto", "categoria_predicha"]
    readonly_fields = ["id_prediccion", "fecha_prediccion", "modelo_llm", "latencia_ms", "alternativas"]
    ordering = ["-fecha_prediccion"]


@admin.register(EjecucionAgente)
class EjecucionAgenteAdmin(admin.ModelAdmin):
    list_display = [
        "id_ejecucion",
        "agente",
        "estado",
        "id_empresa",
        "iniciado_por",
        "fecha_creacion",
        "fecha_inicio",
        "fecha_fin",
    ]
    list_filter = ["agente", "estado", "fecha_creacion"]
    search_fields = ["id_ejecucion", "agente", "estado", "celery_task_id"]
    readonly_fields = [
        "id_ejecucion",
        "id_empresa",
        "agente",
        "estado",
        "celery_task_id",
        "parametros",
        "resultado",
        "mensaje_error",
        "iniciado_por",
        "fecha_creacion",
        "fecha_inicio",
        "fecha_fin",
    ]
    ordering = ["-fecha_creacion"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ConsumoLLM)
class ConsumoLLMAdmin(admin.ModelAdmin):
    list_display = [
        "creado_en",
        "id_empresa",
        "proveedor",
        "uso",
        "modelo",
        "tokens_entrada",
        "tokens_salida",
        "costo_estimado_usd",
        "latencia_ms",
    ]
    list_filter = ["proveedor", "uso", "modelo", "creado_en"]
    search_fields = ["id_consumo", "proveedor", "uso", "modelo"]
    readonly_fields = [
        "id_consumo",
        "id_empresa",
        "proveedor",
        "uso",
        "modelo",
        "tokens_entrada",
        "tokens_salida",
        "costo_estimado_usd",
        "latencia_ms",
        "creado_en",
    ]
    ordering = ["-creado_en"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ProveedorLLMEmpresa)
class ProveedorLLMEmpresaAdmin(admin.ModelAdmin):
    list_display = [
        "nombre",
        "proveedor",
        "modo_facturacion",
        "prioridad",
        "presupuesto_mensual_usd",
        "activo",
        "id_empresa",
    ]
    list_filter = ["proveedor", "modo_facturacion", "activo"]
    search_fields = ["nombre", "proveedor", "modelo_defecto"]
    exclude = ["credenciales"]
    readonly_fields = [
        "id_proveedor",
        "ultimo_test_ok",
        "ultimo_test_fecha",
        "ultimo_test_mensaje",
        "fecha_creacion",
        "fecha_actualizacion",
    ]


@admin.register(LeccionAgenteEmpresa)
class LeccionAgenteEmpresaAdmin(admin.ModelAdmin):
    list_display = [
        "agente",
        "tipo_feedback",
        "es_obligatoria",
        "contexto_clave",
        "activo",
        "id_empresa",
        "fecha_creacion",
    ]
    list_filter = ["agente", "tipo_feedback", "es_obligatoria", "activo"]
    search_fields = ["agente", "contexto_clave", "regla_aprendida"]
    readonly_fields = ["id_leccion", "fecha_creacion", "fecha_actualizacion"]


@admin.register(AgenteDefinicion)
class AgenteDefinicionAdmin(admin.ModelAdmin):
    list_display = ["codigo", "nombre", "nivel_autonomia", "trigger_tipo", "activo", "id_empresa"]
    list_filter = ["nivel_autonomia", "trigger_tipo", "activo"]
    search_fields = ["codigo", "nombre", "descripcion"]
    readonly_fields = ["id_agente", "fecha_creacion", "fecha_actualizacion"]
