from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ConectorInstanciaViewSet,
    ConectorProveedorViewSet,
    CutoverAssistantView,
    EventoOutboxViewSet,
    IntegrationHubStatusView,
    JobSincronizacionViewSet,
    WebhookEntranteEventoViewSet,
    WebhookEntranteView,
)

router = DefaultRouter()
router.register(r"proveedores", ConectorProveedorViewSet, basename="conector-proveedor")
router.register(r"instancias", ConectorInstanciaViewSet, basename="conector-instancia")
router.register(r"jobs", JobSincronizacionViewSet, basename="job-sincronizacion")
router.register(r"outbox", EventoOutboxViewSet, basename="evento-outbox")
router.register(r"webhooks-entrantes", WebhookEntranteEventoViewSet, basename="webhook-entrante")

urlpatterns = [
    path("", include(router.urls)),
    path("status/", IntegrationHubStatusView.as_view(), name="integration-hub-status"),
    path("cutover/", CutoverAssistantView.as_view(), name="integration-hub-cutover"),
    path(
        "webhooks/<uuid:id_instancia>/entrante/",
        WebhookEntranteView.as_view(),
        name="integration-hub-webhook-entrante",
    ),
]
