"""Admin para modelos de Flota Patrimonial (Plan 10 · PR-10.11)."""

from django.contrib import admin

from .models import (
    CargaCombustible,
    DetalleRepuestoMantenimiento,
    DocumentoVehiculo,
    HistorialAsignacionConductor,
    LecturaOdometro,
    MantenimientoVehiculo,
    UnidadFlota,
)

admin.site.register(UnidadFlota)
admin.site.register(LecturaOdometro)
admin.site.register(CargaCombustible)
admin.site.register(MantenimientoVehiculo)
admin.site.register(DetalleRepuestoMantenimiento)
admin.site.register(DocumentoVehiculo)
admin.site.register(HistorialAsignacionConductor)
