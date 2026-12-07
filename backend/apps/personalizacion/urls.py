from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import EntidadInstanciaViewSet, PersonalizacionConfigViewSet, PropuestaCambioERPViewSet

router = DefaultRouter()
router.register(r"configuraciones", PersonalizacionConfigViewSet)
router.register(r"instancias", EntidadInstanciaViewSet, basename="entidad-instancia")
router.register(r"propuestas", PropuestaCambioERPViewSet, basename="propuesta-cambio-erp")

urlpatterns = [
    path("", include(router.urls)),
]
