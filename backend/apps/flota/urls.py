from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    CargaCombustibleViewSet,
    DocumentoVehiculoViewSet,
    HistorialAsignacionConductorViewSet,
    LecturaOdometroViewSet,
    MantenimientoVehiculoViewSet,
    UnidadFlotaViewSet,
)

router = DefaultRouter()
router.register(r"unidades", UnidadFlotaViewSet, basename="flota-unidad")
router.register(r"lecturas-odometro", LecturaOdometroViewSet, basename="flota-lectura-odometro")
router.register(r"cargas-combustible", CargaCombustibleViewSet, basename="flota-carga-combustible")
router.register(r"mantenimientos", MantenimientoVehiculoViewSet, basename="flota-mantenimiento")
router.register(r"documentos", DocumentoVehiculoViewSet, basename="flota-documento")
router.register(r"asignaciones", HistorialAsignacionConductorViewSet, basename="flota-asignacion")

urlpatterns = [
    path("", include(router.urls)),
]
