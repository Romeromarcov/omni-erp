from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api.chat import AsistenteChatView
from .views import (
    AgenteDefinicionViewSet,
    AgentesOperativosViewSet,
    AutoMejoraViewSet,
    ConsumoLLMViewSet,
    EjecucionAgenteViewSet,
    LeccionAgenteEmpresaViewSet,
    PrediccionAgenteViewSet,
    ProveedorLLMEmpresaViewSet,
)

router = DefaultRouter()
router.register(r"predicciones", PrediccionAgenteViewSet)
router.register(r"ejecuciones", EjecucionAgenteViewSet, basename="ejecucion-agente")
router.register(r"consumo-llm", ConsumoLLMViewSet, basename="consumo-llm")
router.register(r"operativos", AgentesOperativosViewSet, basename="agentes-operativos")
router.register(r"proveedores-llm", ProveedorLLMEmpresaViewSet, basename="proveedor-llm-empresa")
router.register(r"lecciones", LeccionAgenteEmpresaViewSet, basename="leccion-agente-empresa")
router.register(r"definiciones", AgenteDefinicionViewSet, basename="agente-definicion")
router.register(r"auto-mejora", AutoMejoraViewSet, basename="auto-mejora-agentes")

urlpatterns = [
    path("chat/", AsistenteChatView.as_view(), name="asistente-chat"),
    path("", include(router.urls)),
]
