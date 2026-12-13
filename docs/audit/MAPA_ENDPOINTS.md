# Mapa de endpoints (A1 — generado por `manage.py mapa_superficie`)

| Ruta | ViewSet | Modelo | Tenant | Override get_queryset | Permiso |
|---|---|---|---|---|---|
| `` | APIRootView | — | — | — | IsAuthenticated |
| `<drf_format_suffix:format>` | APIRootView | — | — | — | IsAuthenticated |
| `<str:slug>/` | PublicPerfilDetailView | — | — | — | AllowAny |
| `<str:slug>/leads/` | PublicLeadCreateView | — | — | — | AllowAny |
| `<str:slug>/vcard/` | PublicPerfilVCardView | — | — | — | AllowAny |
| `^abonos-cxc/$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxc/(?P<pk>[^/.]+)/$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxc/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxc\.(?P<format>[a-z0-9]+)/?$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxp/$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxp/(?P<pk>[^/.]+)/$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxp/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxp\.(?P<format>[a-z0-9]+)/?$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)/$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)/activar/$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)/desactivar/$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/cargar-catalogo/$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/cargar-catalogo\.(?P<format>[a-z0-9]+)/?$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales\.(?P<format>[a-z0-9]+)/?$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/activar/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/completar/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/desactivar/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^actividades\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/activar/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/dar-de-baja/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/dar-de-baja\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/desactivar/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/depreciar-mensual/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/depreciar-mensual\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/(?P<pk>[^/.]+)/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/(?P<pk>[^/.]+)/registrar-pago/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/(?P<pk>[^/.]+)/registrar-pago\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/vencimientos-proximos/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/vencimientos-proximos\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ajustes-caja-banco/crear_ajuste/$` | AjusteCajaBancoViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^ajustes-caja-banco/crear_ajuste\.(?P<format>[a-z0-9]+)/?$` | AjusteCajaBancoViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^alertas/$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^alertas/(?P<pk>[0-9a-fA-F-]{36})/$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^alertas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^alertas\.(?P<format>[a-z0-9]+)/?$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^almacenes/$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^almacenes/(?P<pk>[^/.]+)/$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^almacenes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^almacenes\.(?P<format>[a-z0-9]+)/?$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^analisis-variacion-costo/$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^analisis-variacion-costo/(?P<pk>[^/.]+)/$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^analisis-variacion-costo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^analisis-variacion-costo\.(?P<format>[a-z0-9]+)/?$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^areas/$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})/$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})/miembros/$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})/miembros\.(?P<format>[a-z0-9]+)/?$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^areas\.(?P<format>[a-z0-9]+)/?$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^articulos-conocimiento/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/(?P<pk>[^/.]+)/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/(?P<pk>[^/.]+)/actualizar_revision/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/(?P<pk>[^/.]+)/actualizar_revision\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/buscar/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/buscar\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/publicos/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/publicos\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/anular/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/aprobar/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/revertir/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/revertir\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/balance_comprobacion/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/balance_comprobacion\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/manual/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/manual\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/(?P<pk>[^/.]+)/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/(?P<pk>[^/.]+)/finalizar/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/(?P<pk>[^/.]+)/finalizar\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/activas/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/activas\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/por_empleado/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/por_empleado\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago/$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago/(?P<pk>[^/.]+)/$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago/(?P<pk>[^/.]+)/revertir/$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago/(?P<pk>[^/.]+)/revertir\.(?P<format>[a-z0-9]+)/?$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago\.(?P<format>[a-z0-9]+)/?$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)/activar/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)/desactivar/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^auto-mejora/aplicar-autonomia/$` | AutoMejoraViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^auto-mejora/aplicar-autonomia\.(?P<format>[a-z0-9]+)/?$` | AutoMejoraViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^auto-mejora/diagnostico/$` | AutoMejoraViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^auto-mejora/diagnostico\.(?P<format>[a-z0-9]+)/?$` | AutoMejoraViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^bandeja/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)/confirmar/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)/confirmar\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)/proponer/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)/proponer\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^bandeja\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^beneficios-empleado/$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^beneficios-empleado/(?P<pk>[^/.]+)/$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^beneficios-empleado/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^beneficios-empleado\.(?P<format>[a-z0-9]+)/?$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^beneficios/$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^beneficios/(?P<pk>[^/.]+)/$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^beneficios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^beneficios\.(?P<format>[a-z0-9]+)/?$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas-usuario/$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas-usuario/(?P<pk>[^/.]+)/$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas-usuario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas-usuario\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/abrir-sesion/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/abrir-sesion\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cerrar-sesion/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cerrar-sesion\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cierre/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cierre\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/movimiento-efectivo/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/movimiento-efectivo\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipo-caja-choices/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipo-caja-choices\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipos_documento/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipos_documento\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipos_operacion/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipos_operacion\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-usuario/$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-usuario/(?P<pk>[^/.]+)/$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-usuario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-usuario\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-virtuales-auto/$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-virtuales-auto/(?P<pk>[^/.]+)/$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-virtuales-auto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas-virtuales-auto\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)/cierre/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)/cierre\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)/movimientos-caja-banco/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)/movimientos-caja-banco\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas/tipo-caja-choices/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas/tipo-caja-choices\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cajas\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^calendarios/$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^calendarios/(?P<pk>[^/.]+)/$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^calendarios/(?P<pk>[^/.]+)/disponibilidad/$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^calendarios/(?P<pk>[^/.]+)/disponibilidad\.(?P<format>[a-z0-9]+)/?$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^calendarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^calendarios\.(?P<format>[a-z0-9]+)/?$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^cargas-combustible/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)/activar/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)/desactivar/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargos/$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargos/(?P<pk>[^/.]+)/$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cargos\.(?P<format>[a-z0-9]+)/?$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^carpetas/$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^carpetas/(?P<pk>[^/.]+)/$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^carpetas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^carpetas\.(?P<format>[a-z0-9]+)/?$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^catalogos-valor/$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^catalogos-valor/(?P<pk>[^/.]+)/$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^catalogos-valor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^catalogos-valor\.(?P<format>[a-z0-9]+)/?$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto/$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto/(?P<pk>[^/.]+)/$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto/activas/$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto/activas\.(?P<format>[a-z0-9]+)/?$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto\.(?P<format>[a-z0-9]+)/?$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-producto/$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-producto/(?P<pk>[^/.]+)/$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-producto\.(?P<format>[a-z0-9]+)/?$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/(?P<pk>[^/.]+)/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/(?P<pk>[^/.]+)/estadisticas/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/(?P<pk>[^/.]+)/estadisticas\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/activas/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/activas\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad/$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad/(?P<pk>[^/.]+)/$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad/cargar-catalogo/$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad/cargar-catalogo\.(?P<format>[a-z0-9]+)/?$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad\.(?P<format>[a-z0-9]+)/?$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)/activar/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)/desactivar/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-trabajo/$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-trabajo/(?P<pk>[^/.]+)/$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-trabajo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^centros-trabajo\.(?P<format>[a-z0-9]+)/?$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^chatter/$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^chatter/enviar-whatsapp/$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^chatter/enviar-whatsapp\.(?P<format>[a-z0-9]+)/?$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^chatter\.(?P<format>[a-z0-9]+)/?$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^clientes/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)/credito-disponible/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)/credito-disponible\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)/historial-ventas/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)/historial-ventas\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^clientes/buscar-por-rif/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^clientes/buscar-por-rif\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^clientes\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones/(?P<pk>[^/.]+)/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones/avance-meta/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones/avance-meta\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones/devengar-cobro/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones/devengar-cobro\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones/liquidar/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones/liquidar\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones/resumen/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones/resumen\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^comisiones\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^conceptos-islr/$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^conceptos-islr/(?P<pk>[^/.]+)/$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^conceptos-islr/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^conceptos-islr/cargar-catalogo-seniat/$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^conceptos-islr/cargar-catalogo-seniat\.(?P<format>[a-z0-9]+)/?$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^conceptos-islr\.(?P<format>[a-z0-9]+)/?$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^conceptos-nomina/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/(?P<pk>[^/.]+)/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/deducciones/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/deducciones\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/devengados/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/devengados\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/por_tipo/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/por_tipo\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/cerrar/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/conciliar/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/conciliar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/(?P<pk>[^/.]+)/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/(?P<pk>[^/.]+)/revisar/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/(?P<pk>[^/.]+)/revisar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/conciliar/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/conciliar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/resumen/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/resumen\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conductores/$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conductores/(?P<pk>[^/.]+)/$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conductores/(?P<pk>[^/.]+)/configurar-pin/$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conductores/(?P<pk>[^/.]+)/configurar-pin\.(?P<format>[a-z0-9]+)/?$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conductores/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conductores\.(?P<format>[a-z0-9]+)/?$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)/activar/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)/desactivar/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion-fiscal/$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion-fiscal/(?P<pk>[^/.]+)/$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion-fiscal\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})/$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})/activar/$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})/activar\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})/desactivar/$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})/desactivar\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[^/.]+)/$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuracion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones-conciliacion/$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones-conciliacion/(?P<pk>[^/.]+)/$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones-conciliacion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/(?P<pk>[0-9a-fA-F-]{36})/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/(?P<pk>[0-9a-fA-F-]{36})/activar/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/(?P<pk>[0-9a-fA-F-]{36})/activar\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/activa/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/activa\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/historial/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/historial\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^consumo-llm/$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^consumo-llm/(?P<pk>[0-9a-fA-F-]{36})/$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^consumo-llm/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^consumo-llm/resumen/$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^consumo-llm/resumen\.(?P<format>[a-z0-9]+)/?$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^consumo-llm\.(?P<format>[a-z0-9]+)/?$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^consumos-material/$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^consumos-material/(?P<pk>[^/.]+)/$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^consumos-material/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^consumos-material\.(?P<format>[a-z0-9]+)/?$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos-cliente/$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos-cliente/(?P<pk>[^/.]+)/$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos-cliente\.(?P<format>[a-z0-9]+)/?$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos-proveedor/$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos-proveedor/(?P<pk>[^/.]+)/$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos-proveedor\.(?P<format>[a-z0-9]+)/?$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos/$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos/(?P<pk>[^/.]+)/$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^contactos\.(?P<format>[a-z0-9]+)/?$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/anular/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/aprobar-aplicar/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/aprobar-aplicar\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/enviar-aprobacion/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/enviar-aprobacion\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/escanear/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/escanear\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^control/$` | BotControlViewSet | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `^control/(?P<codigo>[^/.]+)/$` | BotControlViewSet | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `^control/(?P<codigo>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BotControlViewSet | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `^control\.(?P<format>[a-z0-9]+)/?$` | BotControlViewSet | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `^conversiones-unidad-medida/$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conversiones-unidad-medida/(?P<pk>[^/.]+)/$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conversiones-unidad-medida/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^conversiones-unidad-medida\.(?P<format>[a-z0-9]+)/?$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)/anular/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)/aplicar/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)/aplicar\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-estandar-producto/$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-estandar-producto/(?P<pk>[^/.]+)/$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-estandar-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-estandar-producto\.(?P<format>[a-z0-9]+)/?$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-produccion/$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-produccion/(?P<pk>[^/.]+)/$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^costos-produccion\.(?P<format>[a-z0-9]+)/?$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)/convertir-pedido/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)/convertir-pedido\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)/pdf/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-proveedor/$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-proveedor/(?P<pk>[^/.]+)/$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-proveedor\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias/(?P<pk>[^/.]+)/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)/abonar/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)/abonar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/aging/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/aging\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/estado-cuenta/(?P<cliente_id>[^/.]+)/pdf/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/estado-cuenta/(?P<cliente_id>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)/abonar/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)/abonar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/aging/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/aging\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuotas-prestamos-nomina/$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuotas-prestamos-nomina/(?P<pk>[^/.]+)/$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuotas-prestamos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^cuotas-prestamos-nomina\.(?P<format>[a-z0-9]+)/?$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafono/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)/cerrar-sesion/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)/cerrar-sesion\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)/registrar-pago/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)/registrar-pago\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafono\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)/cerrar-sesion/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)/cerrar-sesion\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)/registrar-pago/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)/registrar-pago\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^datafonos\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/(?P<pk>[^/.]+)/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/(?P<pk>[^/.]+)/contabilizar/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/(?P<pk>[^/.]+)/contabilizar\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/calcular/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/calcular\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/(?P<pk>[0-9a-fA-F-]{36})/$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/(?P<pk>[0-9a-fA-F-]{36})/ejecutar/$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/(?P<pk>[0-9a-fA-F-]{36})/ejecutar\.(?P<format>[a-z0-9]+)/?$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/tools-disponibles/$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/tools-disponibles\.(?P<format>[a-z0-9]+)/?$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^definiciones\.(?P<format>[a-z0-9]+)/?$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^departamentos/$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^departamentos/(?P<pk>[^/.]+)/$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^departamentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^departamentos\.(?P<format>[a-z0-9]+)/?$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/(?P<pk>[^/.]+)/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/(?P<pk>[^/.]+)/conciliar/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/(?P<pk>[^/.]+)/conciliar\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/pendientes/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/pendientes\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depreciaciones-activos/$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depreciaciones-activos/(?P<pk>[^/.]+)/$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depreciaciones-activos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^depreciaciones-activos\.(?P<format>[a-z0-9]+)/?$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/activar/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/desactivar/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/activar/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/desactivar/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/cancelar/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/devolver/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/devolver\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/entregar/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/entregar\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/iniciar-ruta/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/iniciar-ruta\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/pdf/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/desde-nota-venta/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/desde-nota-venta\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/standalone/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos/standalone\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^despachos\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-asiento/$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-asiento/(?P<pk>[^/.]+)/$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-asiento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-asiento\.(?P<format>[a-z0-9]+)/?$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-conciliacion/$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-conciliacion/(?P<pk>[^/.]+)/$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-conciliacion\.(?P<format>[a-z0-9]+)/?$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-cotizacion/$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-cotizacion/(?P<pk>[^/.]+)/$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-cotizacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-cotizacion\.(?P<format>[a-z0-9]+)/?$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-despacho/$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^detalles-despacho/(?P<pk>[^/.]+)/$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^detalles-despacho/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^detalles-despacho\.(?P<format>[a-z0-9]+)/?$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^detalles-devolucion-venta/$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-devolucion-venta/(?P<pk>[^/.]+)/$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-devolucion-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-devolucion-venta\.(?P<format>[a-z0-9]+)/?$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-error-migracion/$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-error-migracion/(?P<pk>[^/.]+)/$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-error-migracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-error-migracion\.(?P<format>[a-z0-9]+)/?$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-compra/$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-compra/(?P<pk>[^/.]+)/$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-compra\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-fiscal/$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-fiscal/(?P<pk>[^/.]+)/$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-fiscal\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-gasto/$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-gasto/(?P<pk>[^/.]+)/$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-gasto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-gasto\.(?P<format>[a-z0-9]+)/?$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nomina/$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nomina/(?P<pk>[^/.]+)/$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nomina\.(?P<format>[a-z0-9]+)/?$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-fiscal/$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-fiscal/(?P<pk>[^/.]+)/$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-fiscal\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-venta/$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-venta/(?P<pk>[^/.]+)/$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-venta\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-debito-fiscal/$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-debito-fiscal/(?P<pk>[^/.]+)/$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-debito-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-debito-fiscal\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-venta/$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-venta/(?P<pk>[^/.]+)/$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-venta\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-oferta-proveedor/$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-oferta-proveedor/(?P<pk>[^/.]+)/$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-oferta-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-oferta-proveedor\.(?P<format>[a-z0-9]+)/?$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-orden-compra/$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-orden-compra/(?P<pk>[^/.]+)/$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-orden-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-orden-compra\.(?P<format>[a-z0-9]+)/?$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-pedido/$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-pedido/(?P<pk>[^/.]+)/$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-pedido/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-pedido\.(?P<format>[a-z0-9]+)/?$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-precio/$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-precio/(?P<pk>[^/.]+)/$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-precio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-precio\.(?P<format>[a-z0-9]+)/?$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-recepcion-mercancia/$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-recepcion-mercancia/(?P<pk>[^/.]+)/$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-recepcion-mercancia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-recepcion-mercancia\.(?P<format>[a-z0-9]+)/?$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-requisicion-compra/$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-requisicion-compra/(?P<pk>[^/.]+)/$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-requisicion-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-requisicion-compra\.(?P<format>[a-z0-9]+)/?$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-solicitud-cotizacion/$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-solicitud-cotizacion/(?P<pk>[^/.]+)/$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-solicitud-cotizacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^detalles-solicitud-cotizacion\.(?P<format>[a-z0-9]+)/?$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra/$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra/(?P<pk>[^/.]+)/$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra/registrar/$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra/registrar\.(?P<format>[a-z0-9]+)/?$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra\.(?P<format>[a-z0-9]+)/?$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/(?P<pk>[^/.]+)/$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/(?P<pk>[^/.]+)/confirmar-recepcion/$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/(?P<pk>[^/.]+)/confirmar-recepcion\.(?P<format>[a-z0-9]+)/?$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/facturas-retornables/$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/facturas-retornables\.(?P<format>[a-z0-9]+)/?$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta\.(?P<format>[a-z0-9]+)/?$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)/generar-nota-credito/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)/generar-nota-credito\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)/procesar/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)/procesar\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^diarios/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)/activar/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)/desactivar/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^diarios\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^direcciones-cliente/$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^direcciones-cliente/(?P<pk>[^/.]+)/$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^direcciones-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^direcciones-cliente\.(?P<format>[a-z0-9]+)/?$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/(?P<pk>[^/.]+)/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/(?P<pk>[^/.]+)/marcar-pagado/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/(?P<pk>[^/.]+)/marcar-pagado\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/arqueo-efectivo/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/arqueo-efectivo\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispositivos/$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispositivos/(?P<pk>[^/.]+)/$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispositivos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^dispositivos\.(?P<format>[a-z0-9]+)/?$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/activar/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/desactivar/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/descargar/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/descargar\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/eliminar-archivo/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/eliminar-archivo\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/evaluar-vencimientos/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/evaluar-vencimientos\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/subir/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos/subir\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^documentos\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ejecuciones/$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^ejecuciones/(?P<pk>[0-9a-fA-F-]{36})/$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^ejecuciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^ejecuciones\.(?P<format>[a-z0-9]+)/?$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^empleados/$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empleados/(?P<pk>[^/.]+)/$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empleados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empleados\.(?P<format>[a-z0-9]+)/?$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/estado-onboarding/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/estado-onboarding\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/inicializar-operacion/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/inicializar-operacion\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/onboarding-chat/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/onboarding-chat\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/preview-membrete-pdf/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/preview-membrete-pdf\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empresas\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^entregas/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)/escanear/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)/escanear\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^entregas\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision-categorias/$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision-categorias/(?P<pk>[^/.]+)/$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision-categorias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision-categorias\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision/$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision/(?P<pk>[^/.]+)/$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)/activar/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)/desactivar/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/crear-estandar/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/crear-estandar\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)/activar/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)/desactivar/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^etapas\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^eventos/$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^eventos/(?P<pk>[^/.]+)/$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^eventos/(?P<pk>[^/.]+)/cancelar/$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^eventos/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^eventos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^eventos\.(?P<format>[a-z0-9]+)/?$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^examenes/$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})/$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})/finalizar/$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})/finalizar\.(?P<format>[a-z0-9]+)/?$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})/responder/$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})/responder\.(?P<format>[a-z0-9]+)/?$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^examenes/iniciar/$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^examenes/iniciar\.(?P<format>[a-z0-9]+)/?$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^examenes\.(?P<format>[a-z0-9]+)/?$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^extractos-bancarios/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^extractos-bancarios/(?P<pk>[^/.]+)/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^extractos-bancarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^extractos-bancarios/importar/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^extractos-bancarios/importar\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^extractos-bancarios/saldos-consolidados/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^extractos-bancarios/saldos-consolidados\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^extractos-bancarios\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^facturas-compra/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)/aprobar/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)/validar-three-way-matching/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)/validar-three-way-matching\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/facturar/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/facturar\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)/anular/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)/pdf/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/consolidar-notas-venta/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/consolidar-notas-venta\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/(?P<pk>[^/.]+)/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/estadisticas_satisfaccion/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/estadisticas_satisfaccion\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/por_tipo/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/por_tipo\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/quejas_sugerencias/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/quejas_sugerencias\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados/$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/activar/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/desactivar/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados\.(?P<format>[a-z0-9]+)/?$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^feriados\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^fichas-salariales-dual/$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^fichas-salariales-dual/(?P<pk>[^/.]+)/$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^fichas-salariales-dual/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^fichas-salariales-dual\.(?P<format>[a-z0-9]+)/?$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^flujo-documentos/$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^flujo-documentos/(?P<pk>[^/.]+)/$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^flujo-documentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^flujo-documentos\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^flujos-aprobacion/$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^flujos-aprobacion/(?P<pk>[^/.]+)/$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^flujos-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^flujos-aprobacion\.(?P<format>[a-z0-9]+)/?$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/adjunto/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/adjunto\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/aprobar/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/pagar/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/rechazar/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/rechazar\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/pendientes_aprobacion/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/pendientes_aprobacion\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/resumen_por_categoria/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos/resumen_por_categoria\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gastos\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/(?P<pk>[^/.]+)/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/(?P<pk>[^/.]+)/preview-plantilla/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/(?P<pk>[^/.]+)/preview-plantilla\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/agenda/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/agenda\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/prioridades/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/prioridades\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^gestiones\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/(?P<pk>[^/.]+)/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/(?P<pk>[^/.]+)/desactivar/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/activos/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/activos\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^imprenta-digital/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^imprenta-digital/(?P<pk>[^/.]+)/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^imprenta-digital/(?P<pk>[^/.]+)/anular/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^imprenta-digital/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^imprenta-digital/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^imprenta-digital/emitir/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^imprenta-digital/emitir\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^imprenta-digital\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^ingest/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)/completar/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)/sincronizar/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)/sincronizar\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^instancias/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/activar/$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/activar\.(?P<format>[a-z0-9]+)/?$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/desactivar/$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/desactivar\.(?P<format>[a-z0-9]+)/?$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/entidades/(?P<tipo_entidad>[^/.]+)/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/entidades/(?P<tipo_entidad>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/exportar/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/exportar\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/jobs/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/jobs\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/preview/(?P<tipo_entidad>[^/.]+)/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/preview/(?P<tipo_entidad>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/push-cobranza/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/push-cobranza\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/sync/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/sync\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/test/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/test\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^instancias\.(?P<format>[a-z0-9]+)/?$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket/$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket/(?P<pk>[^/.]+)/$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket/agregar_comentario/$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket/agregar_comentario\.(?P<format>[a-z0-9]+)/?$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket\.(?P<format>[a-z0-9]+)/?$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^items/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/cambiar-estado/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/cambiar-estado\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/comentarios/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/comentarios\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/dependencias/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/dependencias\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/mover/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/mover\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^items\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^jobs/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/cancelar/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/cancelar\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/logs/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/logs\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^leads/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/activar/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/anonimizar/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/anonimizar\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/convertir-cliente/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/convertir-cliente\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/desactivar/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/mover-etapa/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/mover-etapa\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^leads\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecciones/$` | LeccionAgenteEmpresaViewSet | LeccionAgenteEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecciones/(?P<pk>[0-9a-fA-F-]{36})/$` | LeccionAgenteEmpresaViewSet | LeccionAgenteEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | LeccionAgenteEmpresaViewSet | LeccionAgenteEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecciones\.(?P<format>[a-z0-9]+)/?$` | LeccionAgenteEmpresaViewSet | LeccionAgenteEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)/activar/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)/desactivar/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^licencias-empleado/$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^licencias-empleado/(?P<pk>[^/.]+)/$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^licencias-empleado/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^licencias-empleado\.(?P<format>[a-z0-9]+)/?$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-costo-destino/$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-costo-destino/(?P<pk>[^/.]+)/$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-costo-destino/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-costo-destino\.(?P<format>[a-z0-9]+)/?$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)/activar/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)/desactivar/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/anular/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/aprobar/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/pagar/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales-detalle/$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales-detalle/(?P<pk>[^/.]+)/$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales-detalle/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales-detalle\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales/$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales/(?P<pk>[^/.]+)/$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio/$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio/(?P<pk>[^/.]+)/$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio/(?P<pk>[^/.]+)/importar-masivo/$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio/(?P<pk>[^/.]+)/importar-masivo\.(?P<format>[a-z0-9]+)/?$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio\.(?P<format>[a-z0-9]+)/?$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^logs-auditoria/$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated |
| `^logs-auditoria/(?P<pk>[^/.]+)/$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated |
| `^logs-auditoria/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated |
| `^logs-auditoria\.(?P<format>[a-z0-9]+)/?$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated |
| `^lotes-pago/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/anular/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/descargar/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/descargar\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-enviado/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-enviado\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-procesado/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-procesado\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/generar-nomina/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/generar-nomina\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/generar-proveedores/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/generar-proveedores\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-producto/$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-producto/(?P<pk>[^/.]+)/$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes-producto\.(?P<format>[a-z0-9]+)/?$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes/$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes/(?P<pk>[^/.]+)/$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^lotes\.(?P<format>[a-z0-9]+)/?$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/activar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/cancelar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/completar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/consumir-repuestos/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/consumir-repuestos\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/desactivar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/iniciar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/iniciar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables/$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables/(?P<pk>[^/.]+)/$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables/tipos-asiento/$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables/tipos-asiento\.(?P<format>[a-z0-9]+)/?$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables\.(?P<format>[a-z0-9]+)/?$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago-empresa-activas/$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago-empresa-activas/(?P<pk>[^/.]+)/$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago-empresa-activas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago-empresa-activas\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/monedas_info/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/monedas_info\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/reutilizar/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/reutilizar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)/activar/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)/desactivar/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/buscar_reutilizar/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/buscar_reutilizar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^migrador-1click/ejecutar/$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^migrador-1click/ejecutar\.(?P<format>[a-z0-9]+)/?$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^migrador-1click/formatos/$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^migrador-1click/formatos\.(?P<format>[a-z0-9]+)/?$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^migrador-1click/preview/$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^migrador-1click/preview\.(?P<format>[a-z0-9]+)/?$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^minutas/$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})/$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})/confirmar/$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})/confirmar\.(?P<format>[a-z0-9]+)/?$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^minutas\.(?P<format>[a-z0-9]+)/?$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^misiones/$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^misiones/(?P<pk>[0-9a-fA-F-]{36})/$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^misiones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^misiones/iniciar/$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^misiones/iniciar\.(?P<format>[a-z0-9]+)/?$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^misiones/verificar/$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^misiones/verificar\.(?P<format>[a-z0-9]+)/?$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^misiones\.(?P<format>[a-z0-9]+)/?$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^monedas-empresa-activas/$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^monedas-empresa-activas/(?P<pk>[^/.]+)/$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^monedas-empresa-activas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^monedas-empresa-activas\.(?P<format>[a-z0-9]+)/?$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^monedas/$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^monedas/(?P<pk>[^/.]+)/$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^monedas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^monedas/activas/$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^monedas/activas\.(?P<format>[a-z0-9]+)/?$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^monedas\.(?P<format>[a-z0-9]+)/?$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/(?P<pk>[^/.]+)/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/conciliar-auto/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/conciliar-auto\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/importar-csv/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/importar-csv\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-caja-banco/$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-caja-banco/(?P<pk>[^/.]+)/$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-caja-banco/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-caja-banco\.(?P<format>[a-z0-9]+)/?$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-internos-fondo/$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-internos-fondo/(?P<pk>[^/.]+)/$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-internos-fondo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-internos-fondo\.(?P<format>[a-z0-9]+)/?$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-inventario/$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-inventario/(?P<pk>[^/.]+)/$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-inventario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-inventario\.(?P<format>[a-z0-9]+)/?$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/aprobar/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/marcar_pagada/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/marcar_pagada\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/aprobar/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/marcar_pagada/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/marcar_pagada\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/recibo-pdf/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/recibo-pdf\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^nominas\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/aplicar/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/aplicar\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/pdf/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-proveedor/$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-proveedor/(?P<pk>[^/.]+)/$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-proveedor\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta/$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta/(?P<pk>[^/.]+)/$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta/(?P<pk>[^/.]+)/aplicar/$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta/(?P<pk>[^/.]+)/aplicar\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales/$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)/$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)/emitir/$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)/emitir\.(?P<format>[a-z0-9]+)/?$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales\.(?P<format>[a-z0-9]+)/?$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/convertir-factura/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/convertir-factura\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/devoluciones/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/devoluciones\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/devolver/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/devolver\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/entregar/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/entregar\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/pdf/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/(?P<pk>[^/.]+)/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/(?P<pk>[^/.]+)/marcar-leida/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/(?P<pk>[^/.]+)/marcar-leida\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/(?P<pk>[^/.]+)/marcar_leida/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/(?P<pk>[^/.]+)/marcar_leida\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/marcar_todas_leidas/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/marcar_todas_leidas\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/mis-notificaciones/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/mis-notificaciones\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/no_leidas/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/no_leidas\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor/$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor/(?P<pk>[^/.]+)/$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor/(?P<pk>[^/.]+)/adjudicar/$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor/(?P<pk>[^/.]+)/adjudicar\.(?P<format>[a-z0-9]+)/?$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor\.(?P<format>[a-z0-9]+)/?$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-cambio-divisa/$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-cambio-divisa/(?P<pk>[^/.]+)/$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-cambio-divisa/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-cambio-divisa\.(?P<format>[a-z0-9]+)/?$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-produccion/$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-produccion/(?P<pk>[^/.]+)/$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-produccion\.(?P<format>[a-z0-9]+)/?$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operativos/catalogo/$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^operativos/catalogo\.(?P<format>[a-z0-9]+)/?$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^operativos/ejecutar/$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^operativos/ejecutar\.(?P<format>[a-z0-9]+)/?$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^ordenes-compra/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)/aprobar/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)/pdf/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/avanzar-etapa/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/avanzar-etapa\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/completar/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/consumir-materiales/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/consumir-materiales\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/costeo/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/costeo\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/etapas/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/etapas\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/mrp/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/mrp\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^outbox/$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})/$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})/reintentar/$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})/reintentar\.(?P<format>[a-z0-9]+)/?$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^outbox\.(?P<format>[a-z0-9]+)/?$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^overrides-metodos-pago/$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^overrides-metodos-pago/(?P<pk>[^/.]+)/$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^overrides-metodos-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^overrides-metodos-pago\.(?P<format>[a-z0-9]+)/?$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/anular/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/pagar/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)/aprobar/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)/rechazar/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)/rechazar\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/abonar/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/abonar\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/anular/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/asociar-proveedor/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/asociar-proveedor\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/marcar-reintegrado/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/marcar-reintegrado\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/solicitar-reintegro/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/solicitar-reintegro\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/activar/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/conciliar-documentos/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/conciliar-documentos\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/desactivar/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/liquidar-diferencial-fiscal/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/liquidar-diferencial-fiscal\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/pdf/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/sugerir-distribucion/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/sugerir-distribucion\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/procesar-vueltos/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/procesar-vueltos\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/registrar-con-igtf/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/registrar-con-igtf\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/tipos_documento/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/tipos_documento\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/tipos_operacion/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos/tipos_operacion\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pagos\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)/registrar-epod/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)/registrar-epod\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)/whatsapp-tracking/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)/whatsapp-tracking\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^parametros-sistema/$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^parametros-sistema/(?P<pk>[^/.]+)/$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^parametros-sistema/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^parametros-sistema\.(?P<format>[a-z0-9]+)/?$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pasos-operacion/$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pasos-operacion/(?P<pk>[^/.]+)/$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pasos-operacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pasos-operacion\.(?P<format>[a-z0-9]+)/?$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/activar/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/confirmar/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/confirmar\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/convertir-nota-venta/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/convertir-nota-venta\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/desactivar/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/evaluar-credito/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/evaluar-credito\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/facturar-con-split/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/facturar-con-split\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/pdf/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/recalcular/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/recalcular\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/sincronizar/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/sincronizar\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pedidos\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/(?P<pk>[^/.]+)/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/(?P<pk>[^/.]+)/qr/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/(?P<pk>[^/.]+)/qr\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/mi-perfil/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/mi-perfil/qr/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/mi-perfil/qr\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/mi-perfil\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^perfiles\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)/cerrar/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)/reabrir/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)/reabrir\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/cerrar-ejercicio/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/cerrar-ejercicio\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/cerrar/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/cerrar\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/(?P<pk>[^/.]+)/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/(?P<pk>[^/.]+)/cerrar/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/abiertos/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/abiertos\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/activos/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/activos\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos-documento/$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos-documento/(?P<pk>[^/.]+)/$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos-documento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos-documento\.(?P<format>[a-z0-9]+)/?$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)/activar/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)/desactivar/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^permisos\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/activar/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/desactivar/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/reordenar-etapas/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/reordenar-etapas\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/asegurar-predeterminado/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/asegurar-predeterminado\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^pipelines\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/(?P<pk>[^/.]+)/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/activos/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/activos\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/por_tipo/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/por_tipo\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^planes/$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^planes/(?P<pk>[^/.]+)/$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^planes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^planes\.(?P<format>[a-z0-9]+)/?$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas/$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)/$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)/sincronizar/$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)/sincronizar\.(?P<format>[a-z0-9]+)/?$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas\.(?P<format>[a-z0-9]+)/?$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-migracion/$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-migracion/(?P<pk>[^/.]+)/$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-migracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-migracion\.(?P<format>[a-z0-9]+)/?$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas/$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas/(?P<pk>[^/.]+)/$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^plantillas\.(?P<format>[a-z0-9]+)/?$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)/activar/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)/desactivar/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/catalogo/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/catalogo\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/evaluar/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/evaluar\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/mi-matriz/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/mi-matriz\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^portal-conductor/autenticar-pin/$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/autenticar-pin\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/facturas-retornables/$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/facturas-retornables\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/mapa-ruta/$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/mapa-ruta\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/mis-rutas/$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/mis-rutas\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/paradas/(?P<parada_id>[^/.]+)/epod/$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/paradas/(?P<parada_id>[^/.]+)/epod\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/paradas/(?P<parada_id>[^/.]+)/escanear-bulto/$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/paradas/(?P<parada_id>[^/.]+)/escanear-bulto\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/registrar-devolucion-puerta/$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/registrar-devolucion-puerta\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/registrar-epod/$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/registrar-epod\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/registrar-ubicacion/$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-conductor/registrar-ubicacion\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsConductorOrDriverPortalAuthenticated |
| `^portal-vendedor/cartera/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/cartera\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/catalogo/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/catalogo\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/checkin/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/checkin\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/cobros/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/cobros\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/metas-comisiones/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/metas-comisiones\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/pedidos/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^portal-vendedor/pedidos\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^precios-lista/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)/activar/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)/desactivar/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/evaluar/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/evaluar\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/responder/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/responder\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-cobranza/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-cobranza\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-personalizacion/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-personalizacion\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-reorden/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-reorden\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/calificar-lead-connect/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/calificar-lead-connect\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/clasificar-gasto/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/clasificar-gasto\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/metricas-clasificador/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/metricas-clasificador\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/proponer-seguimiento-connect/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/proponer-seguimiento-connect\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/sugerencias-activas/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/sugerencias-activas\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^predicciones\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados/$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados/(?P<pk>[^/.]+)/$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados/(?P<pk>[^/.]+)/anular/$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados\.(?P<format>[a-z0-9]+)/?$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-migracion/$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-migracion/(?P<pk>[^/.]+)/$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-migracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-migracion\.(?P<format>[a-z0-9]+)/?$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/aprobar/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/procesar/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/procesar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/anular/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/aprobar/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/ejecutar-pago/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/ejecutar-pago\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-banco/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-banco\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-parafiscal/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-parafiscal\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/pagar/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/procesar/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/procesar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/resumen/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/resumen\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/procesar-dual/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/procesar-dual\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^produccion-terminada/$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^produccion-terminada/(?P<pk>[^/.]+)/$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^produccion-terminada/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^produccion-terminada\.(?P<format>[a-z0-9]+)/?$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^productos/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)/kardex/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)/kardex\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)/semaforo-margen/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)/semaforo-margen\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^productos/buscar-barcode/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^productos/buscar-barcode\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^productos\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^progreso/$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^progreso/(?P<pk>[0-9a-fA-F-]{36})/$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^progreso/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^progreso/completar-leccion/$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^progreso/completar-leccion\.(?P<format>[a-z0-9]+)/?$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^progreso/completar-simulador/$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^progreso/completar-simulador\.(?P<format>[a-z0-9]+)/?$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^progreso\.(?P<format>[a-z0-9]+)/?$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/activar/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/desactivar/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)/decidir/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)/decidir\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion/aprobadas/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion/aprobadas\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion/bitacora/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion/bitacora\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion/generar/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion/generar\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas-conciliacion\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^propuestas/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/aplicar/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/aplicar\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/aprobar/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/aprobar\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/rechazar/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/rechazar\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/revertir/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/revertir\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/generar/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/generar\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^propuestas\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/(?P<pk>[0-9a-fA-F-]{36})/$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/(?P<pk>[0-9a-fA-F-]{36})/test-conexion/$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/(?P<pk>[0-9a-fA-F-]{36})/test-conexion\.(?P<format>[a-z0-9]+)/?$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/catalogo/$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/catalogo\.(?P<format>[a-z0-9]+)/?$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm\.(?P<format>[a-z0-9]+)/?$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/(?P<pk>[0-9a-fA-F-]{36})/$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/(?P<pk>[^/.]+)/$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/buscar-por-rif/$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/buscar-por-rif\.(?P<format>[a-z0-9]+)/?$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores\.(?P<format>[a-z0-9]+)/?$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proveedores\.(?P<format>[a-z0-9]+)/?$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^proyectos/$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^proyectos/(?P<pk>[0-9a-fA-F-]{36})/$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^proyectos/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^proyectos/mi-tablero/$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^proyectos/mi-tablero\.(?P<format>[a-z0-9]+)/?$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^proyectos\.(?P<format>[a-z0-9]+)/?$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^recepciones-mercancia/$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones-mercancia/(?P<pk>[^/.]+)/$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones-mercancia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones-mercancia/recepcionar/$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones-mercancia/recepcionar\.(?P<format>[a-z0-9]+)/?$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones-mercancia\.(?P<format>[a-z0-9]+)/?$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)/escanear/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)/escanear\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recepciones\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^recurrentes/$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^recurrentes/(?P<pk>[0-9a-fA-F-]{36})/$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^recurrentes/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^recurrentes/materializar/$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^recurrentes/materializar\.(?P<format>[a-z0-9]+)/?$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^recurrentes\.(?P<format>[a-z0-9]+)/?$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^recursos/$` | RecursoActivacionViewSet | RecursoActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^recursos/(?P<pk>[^/.]+)/$` | RecursoActivacionViewSet | RecursoActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^recursos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RecursoActivacionViewSet | RecursoActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^recursos\.(?P<format>[a-z0-9]+)/?$` | RecursoActivacionViewSet | RecursoActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^reembolsos-gasto/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/anular/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/procesar_pago/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/procesar_pago\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/pendientes_pago/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/pendientes_pago\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-aprobacion/$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-aprobacion/(?P<pk>[^/.]+)/$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-aprobacion\.(?P<format>[a-z0-9]+)/?$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/(?P<pk>[^/.]+)/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/hoy/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/hoy\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/marcar_asistencia/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/marcar_asistencia\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/por_empleado_fecha/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/por_empleado_fecha\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-operacion/$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-operacion/(?P<pk>[^/.]+)/$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-operacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^registros-operacion\.(?P<format>[a-z0-9]+)/?$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico/$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico/(?P<pk>[^/.]+)/$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico/cotizar/$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico/cotizar\.(?P<format>[a-z0-9]+)/?$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico\.(?P<format>[a-z0-9]+)/?$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)/generar-borrador/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)/generar-borrador\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/evaluar/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/evaluar\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/activar/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/desactivar/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/activar/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/activar\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/desactivar/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/desactivar\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/ejecutar/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/ejecutar\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/exportar-definicion/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/exportar-definicion\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/exportar/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/exportar\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/cargar-plantillas/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/cargar-plantillas\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/catalogo-modelos/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/catalogo-modelos\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/importar-definicion/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/importar-definicion\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/previsualizar-definicion/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/previsualizar-definicion\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^reportes/existencias/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^reportes/existencias\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^reportes/movimientos/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^reportes/movimientos\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^reportes/resumen-dual/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^reportes/resumen-dual\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^reportes/valoracion/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^reportes/valoracion\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `^requisiciones-compra/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)/confirmar-aprobacion/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)/confirmar-aprobacion\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)/enviar-aprobacion/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)/enviar-aprobacion\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/aprobar/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/cancelar/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/despachar/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/despachar\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)/aprobar/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/generar_resumen_diario/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/generar_resumen_diario\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/pendientes_revision/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/pendientes_revision\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/reporte_mensual/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/reporte_mensual\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/(?P<pk>[^/.]+)/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/(?P<pk>[^/.]+)/anular/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/(?P<pk>[^/.]+)/pdf/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/arc-anual-pdf/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/arc-anual-pdf\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/emitir/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/emitir\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/exportar-xml/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr/exportar-xml\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-islr\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/(?P<pk>[^/.]+)/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/(?P<pk>[^/.]+)/anular/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/(?P<pk>[^/.]+)/pdf/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/emitir-agrupado/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/emitir-agrupado\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/emitir/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/emitir\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/exportar-txt/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva/exportar-txt\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-iva\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)/anular/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)/pdf/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/exportar-txt/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/exportar-txt\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/registrar/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/registrar\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/activar/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/aplicar-plantilla/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/aplicar-plantilla\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/asignar-permisos/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/asignar-permisos\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/desactivar/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/matriz-acceso/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/matriz-acceso\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^roles\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/cancelar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/cerrar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/consolidado-carga-pdf/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/consolidado-carga-pdf\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/consolidar-paradas-cliente/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/consolidar-paradas-cliente\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/emitir-guia-seniat/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/emitir-guia-seniat\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/generar-acceso-qr/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/generar-acceso-qr\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/iniciar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/iniciar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/manifiesto-pdf/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/manifiesto-pdf\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/mapa-ruta/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/mapa-ruta\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/solicitar-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/solicitar-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/tracking-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/tracking-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/verificar-cumplimiento/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/verificar-cumplimiento\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/cotizar-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/cotizar-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/optimizar-vrp/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/optimizar-vrp\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/torre-control/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/torre-control\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion-detalle/$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion-detalle/(?P<pk>[^/.]+)/$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion-detalle/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion-detalle\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion/$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion/(?P<pk>[^/.]+)/$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/cancelar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/cerrar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/consolidado-carga-pdf/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/consolidado-carga-pdf\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/consolidar-paradas-cliente/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/consolidar-paradas-cliente\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/emitir-guia-seniat/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/emitir-guia-seniat\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/generar-acceso-qr/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/generar-acceso-qr\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/iniciar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/iniciar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/manifiesto-pdf/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/manifiesto-pdf\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/mapa-ruta/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/mapa-ruta\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/solicitar-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/solicitar-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/tracking-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/tracking-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/verificar-cumplimiento/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/verificar-cumplimiento\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/cotizar-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/cotizar-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/optimizar-vrp/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/optimizar-vrp\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/torre-control/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas/torre-control\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^rutas\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^secciones/$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^secciones/(?P<pk>[0-9a-fA-F-]{36})/$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^secciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^secciones\.(?P<format>[a-z0-9]+)/?$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^seriales-producto/$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^seriales-producto/(?P<pk>[^/.]+)/$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^seriales-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^seriales-producto\.(?P<format>[a-z0-9]+)/?$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/cerrar/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/movimiento/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/movimiento\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/transferir-entre-cajas/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/transferir-entre-cajas\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-datafono/$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-datafono/(?P<pk>[^/.]+)/$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-datafono\.(?P<format>[a-z0-9]+)/?$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion/$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)/$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)/decidir/$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)/decidir\.(?P<format>[a-z0-9]+)/?$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion\.(?P<format>[a-z0-9]+)/?$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)/comparar-ofertas/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)/comparar-ofertas\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/desde-requisiciones/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/desde-requisiciones\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-actual/$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-actual/(?P<pk>[^/.]+)/$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-actual/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-actual\.(?P<format>[a-z0-9]+)/?$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-cliente/$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-cliente/(?P<pk>[^/.]+)/$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-cliente\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-proveedor/$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-proveedor/(?P<pk>[^/.]+)/$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-proveedor\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/(?P<pk>[^/.]+)/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/reservar/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/reservar\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/transferir/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/transferir\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sucursales/$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sucursales/(?P<pk>[^/.]+)/$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sucursales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^sucursales\.(?P<format>[a-z0-9]+)/?$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/activar/$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/activar\.(?P<format>[a-z0-9]+)/?$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/desactivar/$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/desactivar\.(?P<format>[a-z0-9]+)/?$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/enviar-ahora/$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/enviar-ahora\.(?P<format>[a-z0-9]+)/?$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes\.(?P<format>[a-z0-9]+)/?$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)/cancelar/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)/suspender/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)/suspender\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/activa/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/activa\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarifas-flete/$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarifas-flete/(?P<pk>[^/.]+)/$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarifas-flete/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarifas-flete\.(?P<format>[a-z0-9]+)/?$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/activar/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/asignar/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/asignar\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/desactivar/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/marcar-perdida/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/marcar-perdida\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/qr/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/qr\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio/$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio/(?P<pk>[^/.]+)/$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio/sincronizar-bcv/$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio/sincronizar-bcv\.(?P<format>[a-z0-9]+)/?$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio\.(?P<format>[a-z0-9]+)/?$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva/$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva/(?P<pk>[^/.]+)/$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva/calcular/$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva/calcular\.(?P<format>[a-z0-9]+)/?$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva\.(?P<format>[a-z0-9]+)/?$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/asignar_agente/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/asignar_agente\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/cambiar_estado/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/cambiar_estado\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/escalar/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/escalar\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/vincular-rma/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/vincular-rma\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/abiertos/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/abiertos\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/dashboard/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/dashboard\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/evaluar-sla/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/evaluar-sla\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/por_prioridad/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/por_prioridad\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-aprobacion/$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-aprobacion/(?P<pk>[^/.]+)/$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-aprobacion\.(?P<format>[a-z0-9]+)/?$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-documento/$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-documento/(?P<pk>[^/.]+)/$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-documento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-documento\.(?P<format>[a-z0-9]+)/?$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-licencia/$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-licencia/(?P<pk>[^/.]+)/$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-licencia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-licencia\.(?P<format>[a-z0-9]+)/?$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-tasa-cambio/$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-tasa-cambio/(?P<pk>[^/.]+)/$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-tasa-cambio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^tipos-tasa-cambio\.(?P<format>[a-z0-9]+)/?$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-datafono/$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-datafono/(?P<pk>[^/.]+)/$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-datafono\.(?P<format>[a-z0-9]+)/?$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-financieras/$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-financieras/(?P<pk>[^/.]+)/$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-financieras/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-financieras\.(?P<format>[a-z0-9]+)/?$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^transferencias-transito/$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^transferencias-transito/(?P<pk>[^/.]+)/$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^transferencias-transito/(?P<pk>[^/.]+)/cancelar/$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^transferencias-transito/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^transferencias-transito/(?P<pk>[^/.]+)/recibir/$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^transferencias-transito/(?P<pk>[^/.]+)/recibir\.(?P<format>[a-z0-9]+)/?$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^transferencias-transito/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^transferencias-transito/despachar/$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^transferencias-transito/despachar\.(?P<format>[a-z0-9]+)/?$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^transferencias-transito\.(?P<format>[a-z0-9]+)/?$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^ubicaciones-almacen/$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ubicaciones-almacen/(?P<pk>[^/.]+)/$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ubicaciones-almacen/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ubicaciones-almacen\.(?P<format>[a-z0-9]+)/?$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-medida/$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-medida/(?P<pk>[^/.]+)/$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-medida/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-medida\.(?P<format>[a-z0-9]+)/?$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)/$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)/activar/$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)/desactivar/$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias\.(?P<format>[a-z0-9]+)/?$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/activar/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/asignar-conductor/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/asignar-conductor\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/desactivar/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/registrar-odometro/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/registrar-odometro\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/tco/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/tco\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/tco-resumen/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades/tco-resumen\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^unidades\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuario-roles/$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuario-roles/(?P<pk>[^/.]+)/$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuario-roles/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuario-roles\.(?P<format>[a-z0-9]+)/?$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots, HasActiveModulePermission |
| `^usuarios/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/activar/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/desactivar/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^usuarios\.(?P<format>[a-z0-9]+)/?$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots, HasActiveModulePermission |
| `^usuarios\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/anular/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/aprobar/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/pagar/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^variantes-producto/$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^variantes-producto/(?P<pk>[^/.]+)/$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^variantes-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^variantes-producto\.(?P<format>[a-z0-9]+)/?$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos/$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos/(?P<pk>[^/.]+)/$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos/(?P<pk>[^/.]+)/actualizar-gps/$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos/(?P<pk>[^/.]+)/actualizar-gps\.(?P<format>[a-z0-9]+)/?$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos\.(?P<format>[a-z0-9]+)/?$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)/confirmar/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)/confirmar\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/resumen/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/resumen\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)/activar/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)/desactivar/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^vinculaciones/registrar/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^vinculaciones/registrar\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^vinculaciones\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^vinculos-documento/$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vinculos-documento/(?P<pk>[^/.]+)/$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vinculos-documento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^vinculos-documento\.(?P<format>[a-z0-9]+)/?$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^webhooks-entrantes/$` | WebhookEntranteEventoViewSet | WebhookEntranteEvento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^webhooks-entrantes/(?P<pk>[0-9a-fA-F-]{36})/$` | WebhookEntranteEventoViewSet | WebhookEntranteEvento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^webhooks-entrantes/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | WebhookEntranteEventoViewSet | WebhookEntranteEvento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^webhooks-entrantes\.(?P<format>[a-z0-9]+)/?$` | WebhookEntranteEventoViewSet | WebhookEntranteEvento | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^zonas-logisticas/$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^zonas-logisticas/(?P<pk>[^/.]+)/$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^zonas-logisticas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^zonas-logisticas\.(?P<format>[a-z0-9]+)/?$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `agente/` | CobranzaAgenteView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `analiticas/` | ConnectAnaliticasView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `api/auth/change-password/` | change_password_view | — | — | — | IsAuthenticated |
| `api/auth/login/` | login_view | — | — | — | AllowAny |
| `api/auth/logout/` | logout_view | — | — | — | IsAuthenticated |
| `api/auth/mfa/confirmar/` | mfa_confirmar_view | — | — | — | IsAuthenticated |
| `api/auth/mfa/desactivar/` | mfa_desactivar_view | — | — | — | IsAuthenticated |
| `api/auth/mfa/estado/` | mfa_estado_view | — | — | — | IsAuthenticated |
| `api/auth/mfa/iniciar/` | mfa_iniciar_view | — | — | — | IsAuthenticated |
| `api/auth/mfa/regenerar-codigos/` | mfa_regenerar_codigos_view | — | — | — | IsAuthenticated |
| `api/auth/mfa/verificar/` | mfa_verificar_view | — | — | — | AllowAny |
| `api/auth/profile/` | user_profile_view | — | — | — | IsAuthenticated |
| `api/auth/profile/update/` | update_profile_view | — | — | — | IsAuthenticated |
| `api/auth/token/` | CustomTokenObtainPairView | — | — | — | — |
| `api/auth/token/refresh/` | refresh_token_view | — | — | — | AllowAny |
| `api/auth/token/verify/` | verify_token_view | — | — | — | IsAuthenticated |
| `api/docs/` | SchemaView | — | — | — | IsAuthenticated |
| `api/health/` | health_view | — | — | — | AllowAny |
| `api/redoc/` | SchemaView | — | — | — | IsAuthenticated |
| `bitacora/` | BotBitacoraView | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `calcular-igtf-itf/` | CalcularIGTFITFView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `cartera/dashboard/` | CarteraDashboardView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `catalogo/` | AcademiaCatalogoView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `certificados/<str:codigo_ruta>/pdf/` | AcademiaCertificadoPdfView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `chat/` | AsistenteChatView | — | — | — | IsAuthenticated |
| `configuracion/` | ConfiguracionSeguimientoView | — | — | — | PermisoTareas, HasActiveModulePermission |
| `contactos/<uuid:id_contacto>/estado-conciliacion/` | EstadoConciliacionContactoView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `cutover/` | CutoverAssistantView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `dashboard/kpis/` | dashboard_kpis_view | — | — | — | IsAuthenticated |
| `dashboard/stats/` | dashboard_stats_view | — | — | — | IsAuthenticated |
| `destinos/` | BotDestinosView | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `dispositivos/accion/` | dispositivo_accion_view | — | — | — | IsAuthenticated |
| `equipo/tablero/` | AcademiaTableroEquipoView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `equivalencias-trimonetarias/` | EquivalenciasTrimonetariasView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `estado/` | EstadoLocalizacionView | — | — | — | IsAuthenticated |
| `heartbeat/` | BotHeartbeatView | — | — | — | PuedeEnviarLatido, HasActiveModulePermission |
| `i18n/estado/` | i18n_estado_view | — | — | — | IsAuthenticated |
| `libro-compras-pdf/` | LibroComprasPDFView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `libro-compras/` | LibroComprasView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `libro-inventario-art177/` | LibroInventarioArt177View | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `libro-maestro-caja/` | LibroMaestroCajaView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `libro-ventas-pdf/` | LibroVentasPDFView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `libro-ventas/` | LibroVentasView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `periodos-fiscales/` | PeriodoFiscalView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `periodos-fiscales/<int:año>/<int:mes>/cerrar/` | CerrarPeriodoFiscalView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `portal-cliente/auth/solicitar-otp/` | SolicitarOTPPortalView | — | — | — | AllowAny |
| `portal-cliente/auth/verificar-otp/` | VerificarOTPPortalView | — | — | — | AllowAny |
| `portal-cliente/pagos/` | PortalClientePagosView | — | — | — | IsPortalClienteAuthenticated |
| `portal-cliente/pedidos/` | PortalClientePedidosView | — | — | — | IsPortalClienteAuthenticated |
| `portal-cliente/resumen/` | PortalClienteResumenView | — | — | — | IsPortalClienteAuthenticated |
| `portal-cliente/tracking/` | PortalClienteTrackingView | — | — | — | IsPortalClienteAuthenticated |
| `pos/cobrar/` | PosCobrarView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `pull/` | SyncPullView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `push/` | SyncPushView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `push/ventas/` | SyncPushVentasView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `reportes/balance-comprobacion/` | ReporteBalanceComprobacionView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `reportes/balance-general/` | ReporteBalanceGeneralView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `reportes/estado-resultados/` | ReporteEstadoResultadosView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `reportes/flujo-efectivo/` | ReporteFlujoEfectivoView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `reportes/libro-diario/` | ReporteLibroDiarioView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `reportes/libro-mayor-auxiliar/` | ReporteLibroMayorAuxiliarView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `resumen/` | ResumenEjecutivoTareasView | — | — | — | PermisoTareas, HasActiveModulePermission |
| `revaluacion-nic21/` | RevaluacionNIC21View | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `seguimiento/ejecutar/` | EjecutarSeguimientoView | — | — | — | PermisoTareas, HasActiveModulePermission |
| `signup/` | SignupView | — | — | — | AllowAny |
| `simulador-liquidacion/` | SimuladorLiquidacionLOTTTView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `status/` | IntegrationHubStatusView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `tasa-oficial-bcv/` | TasaCambioOficialBCVView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `tracking/<uuid:token>/` | TrackingPublicoParadaView | — | — | — | AllowAny |
| `usuario_roles/` | usuario_roles_view | — | — | — | IsAuthenticated |
| `usuarios/change_password/` | change_password_view | — | — | — | IsAuthenticated |
| `usuarios/me/` | me_view | — | — | — | IsAuthenticated |
| `validar-cuenta-ve/` | ValidarCuentaVeView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `validar-referencia/` | ValidarReferenciaView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `webhooks/<uuid:id_instancia>/entrante/` | WebhookEntranteView | — | — | — | AllowAny |

_Total ViewSets: 358_
