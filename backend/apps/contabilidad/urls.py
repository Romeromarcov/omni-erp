from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ActivoFijoViewSet,
    AsientoContableViewSet,
    CentroCostoViewSet,
    DepreciacionActivoViewSet,
    DetalleAsientoViewSet,
    DiarioContableViewSet,
    MapeoContableViewSet,
    PeriodoContableViewSet,
    PlanCuentasViewSet,
    RevaluacionNIC21View,
)
from .views_reportes import (
    ReporteBalanceComprobacionView,
    ReporteBalanceGeneralView,
    ReporteEstadoResultadosView,
    ReporteFlujoEfectivoView,
    ReporteLibroDiarioView,
    ReporteLibroMayorAuxiliarView,
)

router = DefaultRouter()
router.register(r"plan-cuentas", PlanCuentasViewSet)
router.register(r"diarios", DiarioContableViewSet)
router.register(r"centros-costo", CentroCostoViewSet)
router.register(r"periodos-contables", PeriodoContableViewSet)
router.register(r"asientos-contables", AsientoContableViewSet)
router.register(r"detalles-asiento", DetalleAsientoViewSet)
router.register(r"mapeos-contables", MapeoContableViewSet)
router.register(r"activos-fijos", ActivoFijoViewSet)
router.register(r"depreciaciones-activos", DepreciacionActivoViewSet)

urlpatterns = [
    path(
        "reportes/balance-comprobacion/",
        ReporteBalanceComprobacionView.as_view(),
        name="reporte-balance-comprobacion",
    ),
    path(
        "reportes/estado-resultados/",
        ReporteEstadoResultadosView.as_view(),
        name="reporte-estado-resultados",
    ),
    path(
        "reportes/balance-general/",
        ReporteBalanceGeneralView.as_view(),
        name="reporte-balance-general",
    ),
    path(
        "reportes/libro-mayor-auxiliar/",
        ReporteLibroMayorAuxiliarView.as_view(),
        name="reporte-libro-mayor-auxiliar",
    ),
    path(
        "reportes/libro-diario/",
        ReporteLibroDiarioView.as_view(),
        name="reporte-libro-diario",
    ),
    path(
        "reportes/flujo-efectivo/",
        ReporteFlujoEfectivoView.as_view(),
        name="reporte-flujo-efectivo",
    ),
    path(
        "revaluacion-nic21/",
        RevaluacionNIC21View.as_view(),
        name="revaluacion-nic21",
    ),
    path("", include(router.urls)),
]
