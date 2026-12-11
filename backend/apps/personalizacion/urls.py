from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    EntidadInstanciaViewSet,
    PersonalizacionConfigViewSet,
    PropuestaCambioERPViewSet,
    ReporteDinamicoViewSet,
    SuscripcionReporteViewSet,
)

router = DefaultRouter()
router.register(r"configuraciones", PersonalizacionConfigViewSet)
router.register(r"instancias", EntidadInstanciaViewSet, basename="entidad-instancia")
router.register(r"propuestas", PropuestaCambioERPViewSet, basename="propuesta-cambio-erp")
router.register(r"reportes-dinamicos", ReporteDinamicoViewSet, basename="reporte-dinamico")
router.register(r"suscripciones-reportes", SuscripcionReporteViewSet, basename="suscripcion-reporte")

urlpatterns = [
    path("", include(router.urls)),
]
