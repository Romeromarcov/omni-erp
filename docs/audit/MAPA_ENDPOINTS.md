# Mapa de endpoints (A1 — generado por `manage.py mapa_superficie`)

| Ruta | ViewSet | Modelo | Tenant | Override get_queryset | Permiso |
|---|---|---|---|---|---|
| `` | APIRootView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired |
| `<drf_format_suffix:format>` | APIRootView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired |
| `<str:slug>/` | PublicPerfilDetailView | — | — | — | AllowAny |
| `<str:slug>/leads/` | PublicLeadCreateView | — | — | — | AllowAny |
| `<str:slug>/vcard/` | PublicPerfilVCardView | — | — | — | AllowAny |
| `^abonos-cxc/$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxc/(?P<pk>[^/.]+)/$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxc/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxc\.(?P<format>[a-z0-9]+)/?$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxp/$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxp/(?P<pk>[^/.]+)/$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxp/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^abonos-cxp\.(?P<format>[a-z0-9]+)/?$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)/$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)/activar/$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)/desactivar/$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/cargar-catalogo/$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales/cargar-catalogo\.(?P<format>[a-z0-9]+)/?$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades-municipales\.(?P<format>[a-z0-9]+)/?$` | ActividadEconomicaMunicipalViewSet | ActividadEconomicaMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/activar/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/completar/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/desactivar/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^actividades\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/activar/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/dar-de-baja/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/dar-de-baja\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/desactivar/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/depreciar-mensual/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos/depreciar-mensual\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^activos-fijos\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/(?P<pk>[^/.]+)/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/(?P<pk>[^/.]+)/registrar-pago/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/(?P<pk>[^/.]+)/registrar-pago\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/vencimientos-proximos/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos/vencimientos-proximos\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^acuerdos\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ajustes-caja-banco/crear_ajuste/$` | AjusteCajaBancoViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ajustes-caja-banco/crear_ajuste\.(?P<format>[a-z0-9]+)/?$` | AjusteCajaBancoViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^alertas/$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^alertas/(?P<pk>[0-9a-fA-F-]{36})/$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^alertas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^alertas\.(?P<format>[a-z0-9]+)/?$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^almacenes/$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^almacenes/(?P<pk>[^/.]+)/$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^almacenes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^almacenes\.(?P<format>[a-z0-9]+)/?$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^analisis-variacion-costo/$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^analisis-variacion-costo/(?P<pk>[^/.]+)/$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^analisis-variacion-costo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^analisis-variacion-costo\.(?P<format>[a-z0-9]+)/?$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^areas/$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})/$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})/miembros/$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})/miembros\.(?P<format>[a-z0-9]+)/?$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^areas\.(?P<format>[a-z0-9]+)/?$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^articulos-conocimiento/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/(?P<pk>[^/.]+)/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/(?P<pk>[^/.]+)/actualizar_revision/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/(?P<pk>[^/.]+)/actualizar_revision\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/buscar/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/buscar\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/publicos/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento/publicos\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^articulos-conocimiento\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/anular/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/aprobar/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/revertir/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)/revertir\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/balance_comprobacion/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/balance_comprobacion\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/manual/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables/manual\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asientos-contables\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/(?P<pk>[^/.]+)/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/(?P<pk>[^/.]+)/finalizar/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/(?P<pk>[^/.]+)/finalizar\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/activas/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/activas\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/por_empleado/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario/por_empleado\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-horario\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago/$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago/(?P<pk>[^/.]+)/$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago/(?P<pk>[^/.]+)/revertir/$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago/(?P<pk>[^/.]+)/revertir\.(?P<format>[a-z0-9]+)/?$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones-pago\.(?P<format>[a-z0-9]+)/?$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)/activar/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)/desactivar/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^asignaciones\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^auto-mejora/aplicar-autonomia/$` | AutoMejoraViewSet | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^auto-mejora/aplicar-autonomia\.(?P<format>[a-z0-9]+)/?$` | AutoMejoraViewSet | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^auto-mejora/diagnostico/$` | AutoMejoraViewSet | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^auto-mejora/diagnostico\.(?P<format>[a-z0-9]+)/?$` | AutoMejoraViewSet | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^bandeja/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)/confirmar/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)/confirmar\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)/proponer/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)/proponer\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^bandeja/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^bandeja\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^beneficios-empleado/$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^beneficios-empleado/(?P<pk>[^/.]+)/$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^beneficios-empleado/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^beneficios-empleado\.(?P<format>[a-z0-9]+)/?$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^beneficios/$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^beneficios/(?P<pk>[^/.]+)/$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^beneficios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^beneficios\.(?P<format>[a-z0-9]+)/?$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas-usuario/$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas-usuario/(?P<pk>[^/.]+)/$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas-usuario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas-usuario\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/abrir-sesion/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/abrir-sesion\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cerrar-sesion/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cerrar-sesion\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cierre/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cierre\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/movimiento-efectivo/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)/movimiento-efectivo\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipo-caja-choices/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipo-caja-choices\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipos_documento/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipos_documento\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipos_operacion/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas/tipos_operacion\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-fisicas\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-usuario/$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-usuario/(?P<pk>[^/.]+)/$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-usuario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-usuario\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-virtuales-auto/$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-virtuales-auto/(?P<pk>[^/.]+)/$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-virtuales-auto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas-virtuales-auto\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)/cierre/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)/cierre\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)/movimientos-caja-banco/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)/movimientos-caja-banco\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas/tipo-caja-choices/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas/tipo-caja-choices\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cajas\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^calendarios/$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^calendarios/(?P<pk>[^/.]+)/$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^calendarios/(?P<pk>[^/.]+)/disponibilidad/$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^calendarios/(?P<pk>[^/.]+)/disponibilidad\.(?P<format>[a-z0-9]+)/?$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^calendarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^calendarios\.(?P<format>[a-z0-9]+)/?$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly, HasActiveModulePermission |
| `^cargas-combustible/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)/activar/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)/desactivar/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargas-combustible\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargos/$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargos/(?P<pk>[^/.]+)/$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cargos\.(?P<format>[a-z0-9]+)/?$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^carpetas/$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^carpetas/(?P<pk>[^/.]+)/$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^carpetas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^carpetas\.(?P<format>[a-z0-9]+)/?$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^catalogos-valor/$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^catalogos-valor/(?P<pk>[^/.]+)/$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^catalogos-valor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^catalogos-valor\.(?P<format>[a-z0-9]+)/?$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto/$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto/(?P<pk>[^/.]+)/$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto/activas/$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto/activas\.(?P<format>[a-z0-9]+)/?$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-gasto\.(?P<format>[a-z0-9]+)/?$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-producto/$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-producto/(?P<pk>[^/.]+)/$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-producto\.(?P<format>[a-z0-9]+)/?$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/(?P<pk>[^/.]+)/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/(?P<pk>[^/.]+)/estadisticas/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/(?P<pk>[^/.]+)/estadisticas\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/activas/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket/activas\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^categorias-ticket\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad/$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad/(?P<pk>[^/.]+)/$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad/cargar-catalogo/$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad/cargar-catalogo\.(?P<format>[a-z0-9]+)/?$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^causales-novedad\.(?P<format>[a-z0-9]+)/?$` | CausalNovedadDespachoViewSet | CausalNovedadDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)/activar/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)/desactivar/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-costo\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-trabajo/$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-trabajo/(?P<pk>[^/.]+)/$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-trabajo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^centros-trabajo\.(?P<format>[a-z0-9]+)/?$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^chatter/$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^chatter/enviar-whatsapp/$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^chatter/enviar-whatsapp\.(?P<format>[a-z0-9]+)/?$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^chatter\.(?P<format>[a-z0-9]+)/?$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^clientes/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)/credito-disponible/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)/credito-disponible\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)/historial-ventas/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)/historial-ventas\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^clientes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^clientes/buscar-por-rif/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^clientes/buscar-por-rif\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^clientes\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/(?P<pk>[^/.]+)/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/avance-meta/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/avance-meta\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/devengar-cobro/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/devengar-cobro\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/liquidar/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/liquidar\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/resumen/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones/resumen\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^comisiones\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-islr/$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-islr/(?P<pk>[^/.]+)/$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-islr/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-islr/cargar-catalogo-seniat/$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-islr/cargar-catalogo-seniat\.(?P<format>[a-z0-9]+)/?$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-islr\.(?P<format>[a-z0-9]+)/?$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/(?P<pk>[^/.]+)/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/deducciones/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/deducciones\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/devengados/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/devengados\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/por_tipo/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina/por_tipo\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conceptos-nomina\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/cerrar/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/conciliar/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/conciliar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones-bancarias\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/(?P<pk>[^/.]+)/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/(?P<pk>[^/.]+)/revisar/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/(?P<pk>[^/.]+)/revisar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/conciliar/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/conciliar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/resumen/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones/resumen\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conciliaciones\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conductores/$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conductores/(?P<pk>[^/.]+)/$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conductores/(?P<pk>[^/.]+)/configurar-pin/$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conductores/(?P<pk>[^/.]+)/configurar-pin\.(?P<format>[a-z0-9]+)/?$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conductores/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conductores\.(?P<format>[a-z0-9]+)/?$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)/activar/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)/desactivar/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^config-conciliacion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion-fiscal/$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion-fiscal/(?P<pk>[^/.]+)/$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion-fiscal\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})/$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})/activar/$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})/activar\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})/desactivar/$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})/desactivar\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[^/.]+)/$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionAcademiaEmpresaViewSet | ConfiguracionAcademiaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuracion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones-conciliacion/$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones-conciliacion/(?P<pk>[^/.]+)/$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones-conciliacion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/(?P<pk>[0-9a-fA-F-]{36})/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/(?P<pk>[0-9a-fA-F-]{36})/activar/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/(?P<pk>[0-9a-fA-F-]{36})/activar\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/activa/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/activa\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/historial/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones/historial\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^configuraciones\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^consumo-llm/$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^consumo-llm/(?P<pk>[0-9a-fA-F-]{36})/$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^consumo-llm/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^consumo-llm/resumen/$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^consumo-llm/resumen\.(?P<format>[a-z0-9]+)/?$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^consumo-llm\.(?P<format>[a-z0-9]+)/?$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^consumos-material/$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^consumos-material/(?P<pk>[^/.]+)/$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^consumos-material/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^consumos-material\.(?P<format>[a-z0-9]+)/?$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos-cliente/$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos-cliente/(?P<pk>[^/.]+)/$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos-cliente\.(?P<format>[a-z0-9]+)/?$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos-proveedor/$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos-proveedor/(?P<pk>[^/.]+)/$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos-proveedor\.(?P<format>[a-z0-9]+)/?$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos/$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos/(?P<pk>[^/.]+)/$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^contactos\.(?P<format>[a-z0-9]+)/?$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/anular/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/aprobar-aplicar/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/aprobar-aplicar\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/enviar-aprobacion/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/enviar-aprobacion\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/escanear/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)/escanear\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conteos-inventario\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^control/$` | BotControlViewSet | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `^control/(?P<codigo>[^/.]+)/$` | BotControlViewSet | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `^control/(?P<codigo>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BotControlViewSet | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `^control\.(?P<format>[a-z0-9]+)/?$` | BotControlViewSet | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `^conversiones-unidad-medida/$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conversiones-unidad-medida/(?P<pk>[^/.]+)/$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conversiones-unidad-medida/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^conversiones-unidad-medida\.(?P<format>[a-z0-9]+)/?$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)/anular/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)/aplicar/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)/aplicar\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-destino\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-estandar-producto/$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-estandar-producto/(?P<pk>[^/.]+)/$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-estandar-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-estandar-producto\.(?P<format>[a-z0-9]+)/?$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-produccion/$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-produccion/(?P<pk>[^/.]+)/$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^costos-produccion\.(?P<format>[a-z0-9]+)/?$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)/convertir-pedido/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)/convertir-pedido\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)/pdf/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cotizaciones\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-empresa\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-proveedor/$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-proveedor/(?P<pk>[^/.]+)/$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias-proveedor\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias/(?P<pk>[^/.]+)/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-bancarias\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)/abonar/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)/abonar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/aging/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/aging\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/estado-cuenta/(?P<cliente_id>[^/.]+)/pdf/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar/estado-cuenta/(?P<cliente_id>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-cobrar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)/abonar/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)/abonar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/aging/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar/aging\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuentas-por-pagar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuotas-prestamos-nomina/$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuotas-prestamos-nomina/(?P<pk>[^/.]+)/$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuotas-prestamos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^cuotas-prestamos-nomina\.(?P<format>[a-z0-9]+)/?$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafono/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)/cerrar-sesion/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)/cerrar-sesion\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)/registrar-pago/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)/registrar-pago\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafono\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)/cerrar-sesion/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)/cerrar-sesion\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)/registrar-pago/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)/registrar-pago\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafonos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^datafonos\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/(?P<pk>[^/.]+)/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/(?P<pk>[^/.]+)/contabilizar/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/(?P<pk>[^/.]+)/contabilizar\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/calcular/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva/calcular\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^declaraciones-iva\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/(?P<pk>[0-9a-fA-F-]{36})/$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/(?P<pk>[0-9a-fA-F-]{36})/ejecutar/$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/(?P<pk>[0-9a-fA-F-]{36})/ejecutar\.(?P<format>[a-z0-9]+)/?$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/tools-disponibles/$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^definiciones/tools-disponibles\.(?P<format>[a-z0-9]+)/?$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^definiciones\.(?P<format>[a-z0-9]+)/?$` | AgenteDefinicionViewSet | AgenteDefinicion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^departamentos/$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^departamentos/(?P<pk>[^/.]+)/$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^departamentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^departamentos\.(?P<format>[a-z0-9]+)/?$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/(?P<pk>[^/.]+)/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/(?P<pk>[^/.]+)/conciliar/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/(?P<pk>[^/.]+)/conciliar\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/pendientes/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono/pendientes\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depositos-datafono\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depreciaciones-activos/$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depreciaciones-activos/(?P<pk>[^/.]+)/$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depreciaciones-activos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^depreciaciones-activos\.(?P<format>[a-z0-9]+)/?$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/activar/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/desactivar/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-bcv-completo\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/activar/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/desactivar/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^descuentos-marca-categoria\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/cancelar/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/devolver/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/devolver\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/entregar/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/entregar\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/iniciar-ruta/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/iniciar-ruta\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/pdf/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/desde-nota-venta/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/desde-nota-venta\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/standalone/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos/standalone\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^despachos\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-asiento/$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-asiento/(?P<pk>[^/.]+)/$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-asiento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-asiento\.(?P<format>[a-z0-9]+)/?$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-conciliacion/$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-conciliacion/(?P<pk>[^/.]+)/$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-conciliacion\.(?P<format>[a-z0-9]+)/?$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-cotizacion/$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-cotizacion/(?P<pk>[^/.]+)/$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-cotizacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-cotizacion\.(?P<format>[a-z0-9]+)/?$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-despacho/$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^detalles-despacho/(?P<pk>[^/.]+)/$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^detalles-despacho/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^detalles-despacho\.(?P<format>[a-z0-9]+)/?$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated, HasActiveModulePermission |
| `^detalles-devolucion-venta/$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-devolucion-venta/(?P<pk>[^/.]+)/$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-devolucion-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-devolucion-venta\.(?P<format>[a-z0-9]+)/?$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-error-migracion/$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-error-migracion/(?P<pk>[^/.]+)/$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-error-migracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-error-migracion\.(?P<format>[a-z0-9]+)/?$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-compra/$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-compra/(?P<pk>[^/.]+)/$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-compra\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-fiscal/$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-fiscal/(?P<pk>[^/.]+)/$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-factura-fiscal\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-gasto/$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-gasto/(?P<pk>[^/.]+)/$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-gasto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-gasto\.(?P<format>[a-z0-9]+)/?$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nomina/$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nomina/(?P<pk>[^/.]+)/$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nomina\.(?P<format>[a-z0-9]+)/?$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-fiscal/$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-fiscal/(?P<pk>[^/.]+)/$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-fiscal\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-venta/$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-venta/(?P<pk>[^/.]+)/$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-credito-venta\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-debito-fiscal/$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-debito-fiscal/(?P<pk>[^/.]+)/$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-debito-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-debito-fiscal\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-venta/$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-venta/(?P<pk>[^/.]+)/$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-nota-venta\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-oferta-proveedor/$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-oferta-proveedor/(?P<pk>[^/.]+)/$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-oferta-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-oferta-proveedor\.(?P<format>[a-z0-9]+)/?$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-orden-compra/$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-orden-compra/(?P<pk>[^/.]+)/$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-orden-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-orden-compra\.(?P<format>[a-z0-9]+)/?$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-pedido/$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-pedido/(?P<pk>[^/.]+)/$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-pedido/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-pedido\.(?P<format>[a-z0-9]+)/?$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-precio/$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-precio/(?P<pk>[^/.]+)/$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-precio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-precio\.(?P<format>[a-z0-9]+)/?$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-recepcion-mercancia/$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-recepcion-mercancia/(?P<pk>[^/.]+)/$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-recepcion-mercancia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-recepcion-mercancia\.(?P<format>[a-z0-9]+)/?$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-requisicion-compra/$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-requisicion-compra/(?P<pk>[^/.]+)/$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-requisicion-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-requisicion-compra\.(?P<format>[a-z0-9]+)/?$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-solicitud-cotizacion/$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-solicitud-cotizacion/(?P<pk>[^/.]+)/$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-solicitud-cotizacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^detalles-solicitud-cotizacion\.(?P<format>[a-z0-9]+)/?$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra/$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra/(?P<pk>[^/.]+)/$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra/registrar/$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra/registrar\.(?P<format>[a-z0-9]+)/?$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-compra\.(?P<format>[a-z0-9]+)/?$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/(?P<pk>[^/.]+)/$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/(?P<pk>[^/.]+)/confirmar-recepcion/$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/(?P<pk>[^/.]+)/confirmar-recepcion\.(?P<format>[a-z0-9]+)/?$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/facturas-retornables/$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta/facturas-retornables\.(?P<format>[a-z0-9]+)/?$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-puerta\.(?P<format>[a-z0-9]+)/?$` | DevolucionPuertaRutaViewSet | DevolucionPuertaRuta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)/generar-nota-credito/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)/generar-nota-credito\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)/procesar/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)/procesar\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^devoluciones-venta\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^diarios/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)/activar/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)/desactivar/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^diarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^diarios\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^direcciones-cliente/$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^direcciones-cliente/(?P<pk>[^/.]+)/$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^direcciones-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^direcciones-cliente\.(?P<format>[a-z0-9]+)/?$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/(?P<pk>[^/.]+)/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/(?P<pk>[^/.]+)/marcar-pagado/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/(?P<pk>[^/.]+)/marcar-pagado\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/arqueo-efectivo/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina/arqueo-efectivo\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispersiones-nomina\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispositivos/$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispositivos/(?P<pk>[^/.]+)/$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispositivos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^dispositivos\.(?P<format>[a-z0-9]+)/?$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/activar/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/desactivar/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/descargar/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/descargar\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/eliminar-archivo/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)/eliminar-archivo\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/evaluar-vencimientos/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/evaluar-vencimientos\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/subir/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos/subir\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^documentos\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ejecuciones/$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ejecuciones/(?P<pk>[0-9a-fA-F-]{36})/$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ejecuciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ejecuciones\.(?P<format>[a-z0-9]+)/?$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^empleados/$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empleados/(?P<pk>[^/.]+)/$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empleados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empleados\.(?P<format>[a-z0-9]+)/?$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/estado-onboarding/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/estado-onboarding\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/inicializar-operacion/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/inicializar-operacion\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/onboarding-chat/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/onboarding-chat\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/preview-membrete-pdf/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)/preview-membrete-pdf\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^empresas\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^entregas/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)/escanear/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)/escanear\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^entregas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^entregas\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision-categorias/$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision-categorias/(?P<pk>[^/.]+)/$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision-categorias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision-categorias\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision/$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision/(?P<pk>[^/.]+)/$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^esquemas-comision\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)/activar/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)/desactivar/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/crear-estandar/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion/crear-estandar\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas-produccion\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)/activar/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)/desactivar/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^etapas\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^eventos/$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^eventos/(?P<pk>[^/.]+)/$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^eventos/(?P<pk>[^/.]+)/cancelar/$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^eventos/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^eventos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^eventos\.(?P<format>[a-z0-9]+)/?$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^examenes/$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})/$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})/finalizar/$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})/finalizar\.(?P<format>[a-z0-9]+)/?$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})/responder/$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})/responder\.(?P<format>[a-z0-9]+)/?$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^examenes/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^examenes/iniciar/$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^examenes/iniciar\.(?P<format>[a-z0-9]+)/?$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^examenes\.(?P<format>[a-z0-9]+)/?$` | SesionExamenAcademiaViewSet | SesionExamenAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^extractos-bancarios/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^extractos-bancarios/(?P<pk>[^/.]+)/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^extractos-bancarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^extractos-bancarios/importar/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^extractos-bancarios/importar\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^extractos-bancarios/saldos-consolidados/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^extractos-bancarios/saldos-consolidados\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^extractos-bancarios\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)/aprobar/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)/validar-three-way-matching/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)/validar-three-way-matching\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/facturar/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra/facturar\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-compra\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)/anular/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)/pdf/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/consolidar-notas-venta/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales/consolidar-notas-venta\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^facturas-fiscales\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/(?P<pk>[^/.]+)/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/estadisticas_satisfaccion/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/estadisticas_satisfaccion\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/por_tipo/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/por_tipo\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/quejas_sugerencias/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente/quejas_sugerencias\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feedback-cliente\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados/$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/activar/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/desactivar/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados\.(?P<format>[a-z0-9]+)/?$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^feriados\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^fichas-salariales-dual/$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^fichas-salariales-dual/(?P<pk>[^/.]+)/$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^fichas-salariales-dual/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^fichas-salariales-dual\.(?P<format>[a-z0-9]+)/?$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^flujo-documentos/$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^flujo-documentos/(?P<pk>[^/.]+)/$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^flujo-documentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^flujo-documentos\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^flujos-aprobacion/$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^flujos-aprobacion/(?P<pk>[^/.]+)/$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^flujos-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^flujos-aprobacion\.(?P<format>[a-z0-9]+)/?$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/adjunto/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/adjunto\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/aprobar/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/pagar/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/rechazar/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)/rechazar\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/pendientes_aprobacion/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/pendientes_aprobacion\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/resumen_por_categoria/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos/resumen_por_categoria\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gastos\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/(?P<pk>[^/.]+)/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/(?P<pk>[^/.]+)/preview-plantilla/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/(?P<pk>[^/.]+)/preview-plantilla\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/agenda/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/agenda\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/prioridades/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gestiones/prioridades\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^gestiones\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/(?P<pk>[^/.]+)/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/(?P<pk>[^/.]+)/desactivar/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/activos/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo/activos\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^horarios-trabajo\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^imprenta-digital/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^imprenta-digital/(?P<pk>[^/.]+)/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^imprenta-digital/(?P<pk>[^/.]+)/anular/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^imprenta-digital/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^imprenta-digital/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^imprenta-digital/emitir/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^imprenta-digital/emitir\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^imprenta-digital\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ingest/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)/completar/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)/sincronizar/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)/sincronizar\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^ingest\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar, HasActiveModulePermission |
| `^instancias/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/activar/$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/activar\.(?P<format>[a-z0-9]+)/?$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/desactivar/$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/desactivar\.(?P<format>[a-z0-9]+)/?$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/entidades/(?P<tipo_entidad>[^/.]+)/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/entidades/(?P<tipo_entidad>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/exportar/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/exportar\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/jobs/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/jobs\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/preview/(?P<tipo_entidad>[^/.]+)/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/preview/(?P<tipo_entidad>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/push-cobranza/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/push-cobranza\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/sync/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/sync\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/test/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/test\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^instancias\.(?P<format>[a-z0-9]+)/?$` | EntidadInstanciaViewSet | EntidadInstancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket/$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket/(?P<pk>[^/.]+)/$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket/agregar_comentario/$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket/agregar_comentario\.(?P<format>[a-z0-9]+)/?$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^interacciones-ticket\.(?P<format>[a-z0-9]+)/?$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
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
| `^jobs/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/cancelar/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/cancelar\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/logs/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/logs\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^jobs\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/activar/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/anonimizar/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/anonimizar\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/convertir-cliente/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/convertir-cliente\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/desactivar/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/mover-etapa/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)/mover-etapa\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^leads\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecciones/$` | LeccionAgenteEmpresaViewSet | LeccionAgenteEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecciones/(?P<pk>[0-9a-fA-F-]{36})/$` | LeccionAgenteEmpresaViewSet | LeccionAgenteEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | LeccionAgenteEmpresaViewSet | LeccionAgenteEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecciones\.(?P<format>[a-z0-9]+)/?$` | LeccionAgenteEmpresaViewSet | LeccionAgenteEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)/activar/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)/desactivar/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lecturas-odometro\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^licencias-empleado/$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^licencias-empleado/(?P<pk>[^/.]+)/$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^licencias-empleado/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^licencias-empleado\.(?P<format>[a-z0-9]+)/?$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-costo-destino/$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-costo-destino/(?P<pk>[^/.]+)/$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-costo-destino/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-costo-destino\.(?P<format>[a-z0-9]+)/?$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)/activar/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)/desactivar/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lineas-pedido\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/anular/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/aprobar/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/pagar/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^liquidaciones-empleados\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales-detalle/$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales-detalle/(?P<pk>[^/.]+)/$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales-detalle/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales-detalle\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales/$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales/(?P<pk>[^/.]+)/$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-materiales\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio/$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio/(?P<pk>[^/.]+)/$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio/(?P<pk>[^/.]+)/importar-masivo/$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio/(?P<pk>[^/.]+)/importar-masivo\.(?P<format>[a-z0-9]+)/?$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^listas-precio\.(?P<format>[a-z0-9]+)/?$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^logs-auditoria/$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^logs-auditoria/(?P<pk>[^/.]+)/$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^logs-auditoria/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^logs-auditoria\.(?P<format>[a-z0-9]+)/?$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/anular/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/descargar/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/descargar\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-enviado/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-enviado\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-procesado/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-procesado\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/generar-nomina/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/generar-nomina\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/generar-proveedores/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago/generar-proveedores\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-pago\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-producto/$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-producto/(?P<pk>[^/.]+)/$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes-producto\.(?P<format>[a-z0-9]+)/?$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes/$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes/(?P<pk>[^/.]+)/$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^lotes\.(?P<format>[a-z0-9]+)/?$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/activar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/cancelar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/completar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/consumir-repuestos/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/consumir-repuestos\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/desactivar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/iniciar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)/iniciar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mantenimientos\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables/$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables/(?P<pk>[^/.]+)/$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables/tipos-asiento/$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables/tipos-asiento\.(?P<format>[a-z0-9]+)/?$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^mapeos-contables\.(?P<format>[a-z0-9]+)/?$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago-empresa-activas/$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago-empresa-activas/(?P<pk>[^/.]+)/$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago-empresa-activas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago-empresa-activas\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/monedas_info/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/monedas_info\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/reutilizar/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/reutilizar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)/activar/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)/desactivar/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/buscar_reutilizar/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago/buscar_reutilizar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^metodos-pago\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^migrador-1click/ejecutar/$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^migrador-1click/ejecutar\.(?P<format>[a-z0-9]+)/?$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^migrador-1click/formatos/$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^migrador-1click/formatos\.(?P<format>[a-z0-9]+)/?$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^migrador-1click/preview/$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^migrador-1click/preview\.(?P<format>[a-z0-9]+)/?$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^minutas/$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})/$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})/confirmar/$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})/confirmar\.(?P<format>[a-z0-9]+)/?$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^minutas\.(?P<format>[a-z0-9]+)/?$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas, HasActiveModulePermission |
| `^misiones/$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^misiones/(?P<pk>[0-9a-fA-F-]{36})/$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^misiones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^misiones/iniciar/$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^misiones/iniciar\.(?P<format>[a-z0-9]+)/?$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^misiones/verificar/$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^misiones/verificar\.(?P<format>[a-z0-9]+)/?$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^misiones\.(?P<format>[a-z0-9]+)/?$` | MisionAcademiaViewSet | MisionPracticaUsuario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^monedas-empresa-activas/$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^monedas-empresa-activas/(?P<pk>[^/.]+)/$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^monedas-empresa-activas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^monedas-empresa-activas\.(?P<format>[a-z0-9]+)/?$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^monedas/$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^monedas/(?P<pk>[^/.]+)/$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^monedas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^monedas/activas/$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^monedas/activas\.(?P<format>[a-z0-9]+)/?$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^monedas\.(?P<format>[a-z0-9]+)/?$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/(?P<pk>[^/.]+)/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/conciliar-auto/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/conciliar-auto\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/importar-csv/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios/importar-csv\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-bancarios\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-caja-banco/$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-caja-banco/(?P<pk>[^/.]+)/$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-caja-banco/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-caja-banco\.(?P<format>[a-z0-9]+)/?$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-internos-fondo/$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-internos-fondo/(?P<pk>[^/.]+)/$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-internos-fondo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-internos-fondo\.(?P<format>[a-z0-9]+)/?$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-inventario/$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-inventario/(?P<pk>[^/.]+)/$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-inventario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^movimientos-inventario\.(?P<format>[a-z0-9]+)/?$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/aprobar/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/marcar_pagada/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/marcar_pagada\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas-extrasalarial\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/aprobar/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/marcar_pagada/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/marcar_pagada\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/recibo-pdf/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)/recibo-pdf\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^nominas\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/aplicar/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/aplicar\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/pdf/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-fiscal\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-proveedor/$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-proveedor/(?P<pk>[^/.]+)/$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-proveedor\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta/$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta/(?P<pk>[^/.]+)/$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta/(?P<pk>[^/.]+)/aplicar/$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta/(?P<pk>[^/.]+)/aplicar\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-credito-venta\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales/$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)/$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)/emitir/$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)/emitir\.(?P<format>[a-z0-9]+)/?$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-debito-fiscales\.(?P<format>[a-z0-9]+)/?$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/convertir-factura/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/convertir-factura\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/devoluciones/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/devoluciones\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/devolver/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/devolver\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/entregar/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/entregar\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/pdf/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notas-venta\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/(?P<pk>[^/.]+)/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/(?P<pk>[^/.]+)/marcar-leida/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/(?P<pk>[^/.]+)/marcar-leida\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/(?P<pk>[^/.]+)/marcar_leida/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/(?P<pk>[^/.]+)/marcar_leida\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/marcar_todas_leidas/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/marcar_todas_leidas\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/mis-notificaciones/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/mis-notificaciones\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/no_leidas/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones/no_leidas\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^notificaciones\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor/$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor/(?P<pk>[^/.]+)/$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor/(?P<pk>[^/.]+)/adjudicar/$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor/(?P<pk>[^/.]+)/adjudicar\.(?P<format>[a-z0-9]+)/?$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ofertas-proveedor\.(?P<format>[a-z0-9]+)/?$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-cambio-divisa/$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-cambio-divisa/(?P<pk>[^/.]+)/$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-cambio-divisa/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-cambio-divisa\.(?P<format>[a-z0-9]+)/?$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-produccion/$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-produccion/(?P<pk>[^/.]+)/$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^operaciones-produccion\.(?P<format>[a-z0-9]+)/?$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^operativos/catalogo/$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operativos/catalogo\.(?P<format>[a-z0-9]+)/?$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operativos/ejecutar/$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^operativos/ejecutar\.(?P<format>[a-z0-9]+)/?$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)/aprobar/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)/pdf/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-compra\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/avanzar-etapa/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/avanzar-etapa\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/completar/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/consumir-materiales/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/consumir-materiales\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/costeo/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/costeo\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/etapas/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/etapas\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/mrp/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)/mrp\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ordenes-produccion\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^outbox/$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})/$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})/reintentar/$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})/reintentar\.(?P<format>[a-z0-9]+)/?$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^outbox\.(?P<format>[a-z0-9]+)/?$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^overrides-metodos-pago/$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^overrides-metodos-pago/(?P<pk>[^/.]+)/$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^overrides-metodos-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^overrides-metodos-pago\.(?P<format>[a-z0-9]+)/?$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/anular/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/pagar/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-parafiscales\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)/aprobar/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)/rechazar/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)/rechazar\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-portal\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/abonar/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/abonar\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/anular/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/asociar-proveedor/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/asociar-proveedor\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/marcar-reintegrado/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/marcar-reintegrado\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/solicitar-reintegro/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)/solicitar-reintegro\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos-terceros\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/activar/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/conciliar-documentos/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/conciliar-documentos\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/desactivar/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/liquidar-diferencial-fiscal/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/liquidar-diferencial-fiscal\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/pdf/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/sugerir-distribucion/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)/sugerir-distribucion\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/procesar-vueltos/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/procesar-vueltos\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/registrar-con-igtf/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/registrar-con-igtf\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/tipos_documento/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/tipos_documento\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/tipos_operacion/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos/tipos_operacion\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pagos\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^paradas/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)/registrar-epod/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)/registrar-epod\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)/whatsapp-tracking/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)/whatsapp-tracking\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^paradas\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `^parametros-sistema/$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^parametros-sistema/(?P<pk>[^/.]+)/$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^parametros-sistema/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^parametros-sistema\.(?P<format>[a-z0-9]+)/?$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pasos-operacion/$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pasos-operacion/(?P<pk>[^/.]+)/$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pasos-operacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pasos-operacion\.(?P<format>[a-z0-9]+)/?$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/activar/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/confirmar/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/confirmar\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/convertir-nota-venta/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/convertir-nota-venta\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/desactivar/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/evaluar-credito/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/evaluar-credito\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/facturar-con-split/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/facturar-con-split\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/pdf/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/recalcular/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)/recalcular\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/sincronizar/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos/sincronizar\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pedidos\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/(?P<pk>[^/.]+)/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/(?P<pk>[^/.]+)/qr/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/(?P<pk>[^/.]+)/qr\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/mi-perfil/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/mi-perfil/qr/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/mi-perfil/qr\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^perfiles/mi-perfil\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^perfiles\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)/cerrar/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)/reabrir/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)/reabrir\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/cerrar-ejercicio/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/cerrar-ejercicio\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/cerrar/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables/cerrar\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-contables\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/(?P<pk>[^/.]+)/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/(?P<pk>[^/.]+)/cerrar/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/abiertos/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/abiertos\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/activos/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina/activos\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^periodos-nomina\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos-documento/$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos-documento/(?P<pk>[^/.]+)/$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos-documento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos-documento\.(?P<format>[a-z0-9]+)/?$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)/activar/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)/desactivar/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^permisos\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/activar/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/desactivar/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/reordenar-etapas/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)/reordenar-etapas\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/asegurar-predeterminado/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines/asegurar-predeterminado\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^pipelines\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/(?P<pk>[^/.]+)/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/activos/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/activos\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/por_tipo/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas/por_tipo\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plan-cuentas\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^planes/$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^planes/(?P<pk>[^/.]+)/$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^planes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^planes\.(?P<format>[a-z0-9]+)/?$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas/$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)/$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)/sincronizar/$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)/sincronizar\.(?P<format>[a-z0-9]+)/?$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-maestro-cajas\.(?P<format>[a-z0-9]+)/?$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-migracion/$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-migracion/(?P<pk>[^/.]+)/$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-migracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas-migracion\.(?P<format>[a-z0-9]+)/?$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas/$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas/(?P<pk>[^/.]+)/$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^plantillas\.(?P<format>[a-z0-9]+)/?$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)/activar/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)/desactivar/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/catalogo/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/catalogo\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/evaluar/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/evaluar\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/mi-matriz/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso/mi-matriz\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^politicas-acceso\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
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
| `^precios-lista/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)/activar/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)/desactivar/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^precios-lista\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/evaluar/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/evaluar\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/responder/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/responder\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-cobranza/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-cobranza\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-personalizacion/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-personalizacion\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-reorden/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/analizar-reorden\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/calificar-lead-connect/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/calificar-lead-connect\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/clasificar-gasto/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/clasificar-gasto\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/metricas-clasificador/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/metricas-clasificador\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/proponer-seguimiento-connect/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/proponer-seguimiento-connect\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/sugerencias-activas/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones/sugerencias-activas\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^predicciones\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados/$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados/(?P<pk>[^/.]+)/$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados/(?P<pk>[^/.]+)/anular/$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^prestamos-empleados\.(?P<format>[a-z0-9]+)/?$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-migracion/$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-migracion/(?P<pk>[^/.]+)/$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-migracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-migracion\.(?P<format>[a-z0-9]+)/?$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/aprobar/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/procesar/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/procesar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina-extrasalarial\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/anular/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/aprobar/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/ejecutar-pago/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/ejecutar-pago\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-banco/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-banco\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-parafiscal/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-parafiscal\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/pagar/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/procesar/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/procesar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/resumen/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)/resumen\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/procesar-dual/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina/procesar-dual\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^procesos-nomina\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^produccion-terminada/$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^produccion-terminada/(?P<pk>[^/.]+)/$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^produccion-terminada/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^produccion-terminada\.(?P<format>[a-z0-9]+)/?$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^productos/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)/kardex/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)/kardex\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)/semaforo-margen/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)/semaforo-margen\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^productos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^productos/buscar-barcode/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^productos/buscar-barcode\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^productos\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^progreso/$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^progreso/(?P<pk>[0-9a-fA-F-]{36})/$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^progreso/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^progreso/completar-leccion/$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^progreso/completar-leccion\.(?P<format>[a-z0-9]+)/?$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^progreso/completar-simulador/$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^progreso/completar-simulador\.(?P<format>[a-z0-9]+)/?$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^progreso\.(?P<format>[a-z0-9]+)/?$` | ProgresoAcademiaViewSet | ProgresoRutaAcademia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/activar/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/desactivar/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^promociones-primera-compra\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)/decidir/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)/decidir\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/aprobadas/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/aprobadas\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/bitacora/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/bitacora\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/generar/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion/generar\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas-conciliacion\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/aplicar/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/aplicar\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/aprobar/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/aprobar\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/rechazar/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/rechazar\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/revertir/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})/revertir\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/generar/$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas/generar\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^propuestas\.(?P<format>[a-z0-9]+)/?$` | PropuestaCambioERPViewSet | PropuestaCambioERP | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/(?P<pk>[0-9a-fA-F-]{36})/$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/(?P<pk>[0-9a-fA-F-]{36})/test-conexion/$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/(?P<pk>[0-9a-fA-F-]{36})/test-conexion\.(?P<format>[a-z0-9]+)/?$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/catalogo/$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm/catalogo\.(?P<format>[a-z0-9]+)/?$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores-llm\.(?P<format>[a-z0-9]+)/?$` | ProveedorLLMEmpresaViewSet | ProveedorLLMEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/(?P<pk>[0-9a-fA-F-]{36})/$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/(?P<pk>[^/.]+)/$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/buscar-por-rif/$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores/buscar-por-rif\.(?P<format>[a-z0-9]+)/?$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores\.(?P<format>[a-z0-9]+)/?$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proveedores\.(?P<format>[a-z0-9]+)/?$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^proyectos/$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^proyectos/(?P<pk>[0-9a-fA-F-]{36})/$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^proyectos/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^proyectos/mi-tablero/$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^proyectos/mi-tablero\.(?P<format>[a-z0-9]+)/?$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^proyectos\.(?P<format>[a-z0-9]+)/?$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^recepciones-mercancia/$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones-mercancia/(?P<pk>[^/.]+)/$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones-mercancia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones-mercancia/recepcionar/$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones-mercancia/recepcionar\.(?P<format>[a-z0-9]+)/?$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones-mercancia\.(?P<format>[a-z0-9]+)/?$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)/escanear/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)/escanear\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^recepciones\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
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
| `^reembolsos-gasto/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/anular/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/procesar_pago/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/procesar_pago\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/pendientes_pago/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto/pendientes_pago\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reembolsos-gasto\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-aprobacion/$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-aprobacion/(?P<pk>[^/.]+)/$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-aprobacion\.(?P<format>[a-z0-9]+)/?$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/(?P<pk>[^/.]+)/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/hoy/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/hoy\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/marcar_asistencia/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/marcar_asistencia\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/por_empleado_fecha/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia/por_empleado_fecha\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-asistencia\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-operacion/$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-operacion/(?P<pk>[^/.]+)/$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-operacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^registros-operacion\.(?P<format>[a-z0-9]+)/?$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico/$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico/(?P<pk>[^/.]+)/$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico/cotizar/$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico/cotizar\.(?P<format>[a-z0-9]+)/?$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-precio-dinamico\.(?P<format>[a-z0-9]+)/?$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)/generar-borrador/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)/generar-borrador\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/evaluar/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento/evaluar\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-reabastecimiento\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/activar/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/desactivar/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reglas-recurrencia\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/activar/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/activar\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/desactivar/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/desactivar\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/ejecutar/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/ejecutar\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/exportar-definicion/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/exportar-definicion\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/exportar/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})/exportar\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/cargar-plantillas/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/cargar-plantillas\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/catalogo-modelos/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/catalogo-modelos\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/importar-definicion/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/importar-definicion\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/previsualizar-definicion/$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos/previsualizar-definicion\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes-dinamicos\.(?P<format>[a-z0-9]+)/?$` | ReporteDinamicoViewSet | ReporteDinamico | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes/existencias/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes/existencias\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes/movimientos/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes/movimientos\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes/resumen-dual/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes/resumen-dual\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes/valoracion/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^reportes/valoracion\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)/confirmar-aprobacion/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)/confirmar-aprobacion\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)/enviar-aprobacion/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)/enviar-aprobacion\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-compra\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/aprobar/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/cancelar/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/despachar/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)/despachar\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^requisiciones-internas\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)/aprobar/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/generar_resumen_diario/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/generar_resumen_diario\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/pendientes_revision/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/pendientes_revision\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/reporte_mensual/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario/reporte_mensual\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^resumenes-asistencia-diario\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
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
| `^retenciones-municipales/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)/anular/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)/pdf/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/exportar-txt/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/exportar-txt\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/registrar/$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales/registrar\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^retenciones-municipales\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionMunicipalViewSet | ComprobanteRetencionMunicipal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/activar/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/aplicar-plantilla/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/aplicar-plantilla\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/asignar-permisos/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/asignar-permisos\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/desactivar/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/matriz-acceso/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)/matriz-acceso\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^roles\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/cancelar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/cerrar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/consolidado-carga-pdf/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/consolidado-carga-pdf\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/consolidar-paradas-cliente/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/consolidar-paradas-cliente\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/emitir-guia-seniat/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/emitir-guia-seniat\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/generar-acceso-qr/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/generar-acceso-qr\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/iniciar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/iniciar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/manifiesto-pdf/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/manifiesto-pdf\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/mapa-ruta/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/mapa-ruta\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/solicitar-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/solicitar-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/tracking-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/tracking-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/verificar-cumplimiento/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)/verificar-cumplimiento\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/cotizar-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/cotizar-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/optimizar-vrp/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/optimizar-vrp\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/torre-control/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho/torre-control\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-despacho\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion-detalle/$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion-detalle/(?P<pk>[^/.]+)/$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion-detalle/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion-detalle\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion/$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion/(?P<pk>[^/.]+)/$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas-produccion\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/cancelar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/cerrar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/consolidado-carga-pdf/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/consolidado-carga-pdf\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/consolidar-paradas-cliente/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/consolidar-paradas-cliente\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/emitir-guia-seniat/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/emitir-guia-seniat\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/generar-acceso-qr/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/generar-acceso-qr\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/iniciar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/iniciar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/manifiesto-pdf/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/manifiesto-pdf\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/mapa-ruta/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/mapa-ruta\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/solicitar-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/solicitar-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/tracking-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/tracking-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/verificar-cumplimiento/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)/verificar-cumplimiento\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/cotizar-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/cotizar-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/optimizar-vrp/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/optimizar-vrp\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/torre-control/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas/torre-control\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^rutas\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^secciones/$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^secciones/(?P<pk>[0-9a-fA-F-]{36})/$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^secciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^secciones\.(?P<format>[a-z0-9]+)/?$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas, HasActiveModulePermission |
| `^seriales-producto/$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^seriales-producto/(?P<pk>[^/.]+)/$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^seriales-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^seriales-producto\.(?P<format>[a-z0-9]+)/?$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/cerrar/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/movimiento/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/movimiento\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/transferir-entre-cajas/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)/transferir-entre-cajas\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-caja\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-datafono/$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-datafono/(?P<pk>[^/.]+)/$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sesiones-datafono\.(?P<format>[a-z0-9]+)/?$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion/$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)/$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)/decidir/$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)/decidir\.(?P<format>[a-z0-9]+)/?$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-aprobacion\.(?P<format>[a-z0-9]+)/?$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)/comparar-ofertas/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)/comparar-ofertas\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/desde-requisiciones/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion/desde-requisiciones\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^solicitudes-cotizacion\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-actual/$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-actual/(?P<pk>[^/.]+)/$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-actual/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-actual\.(?P<format>[a-z0-9]+)/?$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-cliente/$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-cliente/(?P<pk>[^/.]+)/$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-cliente\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-proveedor/$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-proveedor/(?P<pk>[^/.]+)/$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-consignacion-proveedor\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/(?P<pk>[^/.]+)/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/reservar/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/reservar\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/transferir/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones/transferir\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^stock-ubicaciones\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sucursales/$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sucursales/(?P<pk>[^/.]+)/$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sucursales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^sucursales\.(?P<format>[a-z0-9]+)/?$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/activar/$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/activar\.(?P<format>[a-z0-9]+)/?$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/desactivar/$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/desactivar\.(?P<format>[a-z0-9]+)/?$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/enviar-ahora/$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})/enviar-ahora\.(?P<format>[a-z0-9]+)/?$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones-reportes\.(?P<format>[a-z0-9]+)/?$` | SuscripcionReporteViewSet | SuscripcionReporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)/cancelar/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)/suspender/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)/suspender\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/activa/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones/activa\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^suscripciones\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarifas-flete/$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarifas-flete/(?P<pk>[^/.]+)/$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarifas-flete/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarifas-flete\.(?P<format>[a-z0-9]+)/?$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/activar/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/asignar/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/asignar\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/desactivar/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/marcar-perdida/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/marcar-perdida\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/qr/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)/qr\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tarjetas\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio/$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio/(?P<pk>[^/.]+)/$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio/sincronizar-bcv/$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio/sincronizar-bcv\.(?P<format>[a-z0-9]+)/?$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-cambio\.(?P<format>[a-z0-9]+)/?$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva/$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva/(?P<pk>[^/.]+)/$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva/calcular/$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva/calcular\.(?P<format>[a-z0-9]+)/?$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tasas-iva\.(?P<format>[a-z0-9]+)/?$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/asignar_agente/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/asignar_agente\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/cambiar_estado/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/cambiar_estado\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/escalar/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/escalar\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/vincular-rma/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)/vincular-rma\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/abiertos/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/abiertos\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/dashboard/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/dashboard\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/evaluar-sla/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/evaluar-sla\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/por_prioridad/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte/por_prioridad\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tickets-soporte\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-aprobacion/$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-aprobacion/(?P<pk>[^/.]+)/$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-aprobacion\.(?P<format>[a-z0-9]+)/?$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-documento/$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-documento/(?P<pk>[^/.]+)/$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-documento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-documento\.(?P<format>[a-z0-9]+)/?$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-licencia/$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-licencia/(?P<pk>[^/.]+)/$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-licencia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-licencia\.(?P<format>[a-z0-9]+)/?$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-tasa-cambio/$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-tasa-cambio/(?P<pk>[^/.]+)/$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-tasa-cambio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^tipos-tasa-cambio\.(?P<format>[a-z0-9]+)/?$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-datafono/$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-datafono/(?P<pk>[^/.]+)/$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-datafono\.(?P<format>[a-z0-9]+)/?$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-financieras/$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-financieras/(?P<pk>[^/.]+)/$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-financieras/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^transacciones-financieras\.(?P<format>[a-z0-9]+)/?$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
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
| `^ubicaciones-almacen/$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ubicaciones-almacen/(?P<pk>[^/.]+)/$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ubicaciones-almacen/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ubicaciones-almacen\.(?P<format>[a-z0-9]+)/?$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-medida/$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-medida/(?P<pk>[^/.]+)/$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-medida/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-medida\.(?P<format>[a-z0-9]+)/?$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)/$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)/activar/$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)/desactivar/$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades-tributarias\.(?P<format>[a-z0-9]+)/?$` | UnidadTributariaViewSet | UnidadTributaria | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/activar/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/asignar-conductor/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/asignar-conductor\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/desactivar/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/registrar-odometro/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/registrar-odometro\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/tco/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)/tco\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/tco-resumen/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades/tco-resumen\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^unidades\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuario-roles/$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuario-roles/(?P<pk>[^/.]+)/$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuario-roles/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuario-roles\.(?P<format>[a-z0-9]+)/?$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots, HasActiveModulePermission |
| `^usuarios/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/activar/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/desactivar/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots, HasActiveModulePermission |
| `^usuarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^usuarios\.(?P<format>[a-z0-9]+)/?$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots, HasActiveModulePermission |
| `^usuarios\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/anular/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/aprobar/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/pagar/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vacaciones-individuales\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^variantes-producto/$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^variantes-producto/(?P<pk>[^/.]+)/$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^variantes-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^variantes-producto\.(?P<format>[a-z0-9]+)/?$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos/$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos/(?P<pk>[^/.]+)/$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos/(?P<pk>[^/.]+)/actualizar-gps/$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos/(?P<pk>[^/.]+)/actualizar-gps\.(?P<format>[a-z0-9]+)/?$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vehiculos\.(?P<format>[a-z0-9]+)/?$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)/confirmar/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)/confirmar\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/resumen/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas/resumen\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^ventas-fraccionadas\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)/activar/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)/desactivar/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones/registrar/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones/registrar\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculaciones\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculos-documento/$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculos-documento/(?P<pk>[^/.]+)/$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculos-documento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^vinculos-documento\.(?P<format>[a-z0-9]+)/?$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^webhooks-entrantes/$` | WebhookEntranteEventoViewSet | WebhookEntranteEvento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^webhooks-entrantes/(?P<pk>[0-9a-fA-F-]{36})/$` | WebhookEntranteEventoViewSet | WebhookEntranteEvento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^webhooks-entrantes/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | WebhookEntranteEventoViewSet | WebhookEntranteEvento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^webhooks-entrantes\.(?P<format>[a-z0-9]+)/?$` | WebhookEntranteEventoViewSet | WebhookEntranteEvento | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^zonas-logisticas/$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^zonas-logisticas/(?P<pk>[^/.]+)/$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^zonas-logisticas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `^zonas-logisticas\.(?P<format>[a-z0-9]+)/?$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `agente/` | CobranzaAgenteView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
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
| `calcular-igtf-itf/` | CalcularIGTFITFView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `cartera/dashboard/` | CarteraDashboardView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `catalogo/` | AcademiaCatalogoView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `certificados/<str:codigo_ruta>/pdf/` | AcademiaCertificadoPdfView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `chat/` | AsistenteChatView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `configuracion/` | ConfiguracionSeguimientoView | — | — | — | PermisoTareas, HasActiveModulePermission |
| `contactos/<uuid:id_contacto>/estado-conciliacion/` | EstadoConciliacionContactoView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `cutover/` | CutoverAssistantView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `dashboard/kpis/` | dashboard_kpis_view | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, _CoreDashboardGranularAccess |
| `dashboard/stats/` | dashboard_stats_view | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, _CoreDashboardGranularAccess |
| `destinos/` | BotDestinosView | — | — | — | PuedePanelBots, HasActiveModulePermission |
| `dispositivos/accion/` | dispositivo_accion_view | — | — | — | IsAuthenticated |
| `equipo/tablero/` | AcademiaTableroEquipoView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `equivalencias-trimonetarias/` | EquivalenciasTrimonetariasView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `estado/` | EstadoLocalizacionView | — | — | — | IsAuthenticated |
| `heartbeat/` | BotHeartbeatView | — | — | — | PuedeEnviarLatido, HasActiveModulePermission |
| `i18n/estado/` | i18n_estado_view | — | — | — | IsAuthenticated |
| `libro-compras-pdf/` | LibroComprasPDFView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `libro-compras/` | LibroComprasView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `libro-inventario-art177/` | LibroInventarioArt177View | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `libro-maestro-caja/` | LibroMaestroCajaView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `libro-ventas-pdf/` | LibroVentasPDFView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `libro-ventas/` | LibroVentasView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `periodos-fiscales/` | PeriodoFiscalView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `periodos-fiscales/<int:año>/<int:mes>/cerrar/` | CerrarPeriodoFiscalView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `portal-cliente/auth/solicitar-otp/` | SolicitarOTPPortalView | — | — | — | AllowAny |
| `portal-cliente/auth/verificar-otp/` | VerificarOTPPortalView | — | — | — | AllowAny |
| `portal-cliente/pagos/` | PortalClientePagosView | — | — | — | IsPortalClienteAuthenticated |
| `portal-cliente/pedidos/` | PortalClientePedidosView | — | — | — | IsPortalClienteAuthenticated |
| `portal-cliente/resumen/` | PortalClienteResumenView | — | — | — | IsPortalClienteAuthenticated |
| `portal-cliente/tracking/` | PortalClienteTrackingView | — | — | — | IsPortalClienteAuthenticated |
| `pos/cobrar/` | PosCobrarView | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `pull/` | SyncPullView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `push/` | SyncPushView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `push/ventas/` | SyncPushVentasView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `reportes/balance-comprobacion/` | ReporteBalanceComprobacionView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `reportes/balance-general/` | ReporteBalanceGeneralView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `reportes/estado-resultados/` | ReporteEstadoResultadosView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `reportes/flujo-efectivo/` | ReporteFlujoEfectivoView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `reportes/libro-diario/` | ReporteLibroDiarioView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `reportes/libro-mayor-auxiliar/` | ReporteLibroMayorAuxiliarView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `resumen/` | ResumenEjecutivoTareasView | — | — | — | PermisoTareas, HasActiveModulePermission |
| `revaluacion-nic21/` | RevaluacionNIC21View | — | — | — | IsAuthenticated, HasGranularAccess, HasActiveModulePermission |
| `seguimiento/ejecutar/` | EjecutarSeguimientoView | — | — | — | PermisoTareas, HasActiveModulePermission |
| `signup/` | SignupView | — | — | — | AllowAny |
| `simulador-liquidacion/` | SimuladorLiquidacionLOTTTView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `status/` | IntegrationHubStatusView | — | — | — | IsAuthenticated, HasActiveModulePermission |
| `tasa-oficial-bcv/` | TasaCambioOficialBCVView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `tracking/<uuid:token>/` | TrackingPublicoParadaView | — | — | — | AllowAny |
| `usuario_roles/` | usuario_roles_view | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired |
| `usuarios/change_password/` | change_password_view | — | — | — | IsAuthenticated |
| `usuarios/me/` | me_view | — | — | — | IsAuthenticated |
| `validar-cuenta-ve/` | ValidarCuentaVeView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `validar-referencia/` | ValidarReferenciaView | — | — | — | IsAuthenticated, IsMfaEnrolledIfRequired, HasGranularAccess, HasActiveModulePermission |
| `webhooks/<uuid:id_instancia>/entrante/` | WebhookEntranteView | — | — | — | AllowAny |

_Total ViewSets: 358_
