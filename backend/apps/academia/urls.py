"""URLs de la micro-app Academia Omni 360 (Plan 12 · Ola E)."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AcademiaCatalogoView,
    AcademiaCertificadoPdfView,
    AcademiaTableroEquipoView,
    ConfiguracionAcademiaEmpresaViewSet,
    MisionAcademiaViewSet,
    ProgresoAcademiaViewSet,
    SesionExamenAcademiaViewSet,
)

router = DefaultRouter()
router.register(r"configuracion", ConfiguracionAcademiaEmpresaViewSet, basename="academia-configuracion")
router.register(r"progreso", ProgresoAcademiaViewSet, basename="academia-progreso")
router.register(r"misiones", MisionAcademiaViewSet, basename="academia-misiones")
router.register(r"examenes", SesionExamenAcademiaViewSet, basename="academia-examenes")

urlpatterns = [
    path("catalogo/", AcademiaCatalogoView.as_view(), name="academia-catalogo"),
    path("equipo/tablero/", AcademiaTableroEquipoView.as_view(), name="academia-equipo-tablero"),
    path(
        "certificados/<str:codigo_ruta>/pdf/",
        AcademiaCertificadoPdfView.as_view(),
        name="academia-certificado-pdf",
    ),
    path("", include(router.urls)),
]
