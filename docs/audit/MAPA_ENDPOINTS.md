# Mapa de endpoints (A1 — generado por `manage.py mapa_superficie`)

| Ruta | ViewSet | Modelo | Tenant | Override get_queryset | Permiso |
|---|---|---|---|---|---|
| `` | APIRootView | — | — | — | IsAuthenticated |
| `<drf_format_suffix:format>` | APIRootView | — | — | — | IsAuthenticated |
| `<str:slug>/` | PublicPerfilDetailView | — | — | — | AllowAny |
| `<str:slug>/leads/` | PublicLeadCreateView | — | — | — | AllowAny |
| `<str:slug>/vcard/` | PublicPerfilVCardView | — | — | — | AllowAny |
| `^abonos-cxc/$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^abonos-cxc/(?P<pk>[^/.]+)/$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^abonos-cxc/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^abonos-cxc\.(?P<format>[a-z0-9]+)/?$` | AbonoCxCViewSet | AbonoCxC | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^abonos-cxp/$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^abonos-cxp/(?P<pk>[^/.]+)/$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^abonos-cxp/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^abonos-cxp\.(?P<format>[a-z0-9]+)/?$` | AbonoCxPViewSet | AbonoCxP | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^actividades/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^actividades/(?P<pk>[^/.]+)/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^actividades/(?P<pk>[^/.]+)/activar/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^actividades/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^actividades/(?P<pk>[^/.]+)/completar/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^actividades/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^actividades/(?P<pk>[^/.]+)/desactivar/$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^actividades/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^actividades/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^actividades\.(?P<format>[a-z0-9]+)/?$` | ActividadViewSet | Actividad | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/(?P<pk>[^/.]+)/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/(?P<pk>[^/.]+)/activar/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/(?P<pk>[^/.]+)/dar-de-baja/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/(?P<pk>[^/.]+)/dar-de-baja\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/(?P<pk>[^/.]+)/desactivar/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/depreciar-mensual/$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos/depreciar-mensual\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^activos-fijos\.(?P<format>[a-z0-9]+)/?$` | ActivoFijoViewSet | ActivoFijo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^acuerdos/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^acuerdos/(?P<pk>[^/.]+)/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^acuerdos/(?P<pk>[^/.]+)/registrar-pago/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^acuerdos/(?P<pk>[^/.]+)/registrar-pago\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^acuerdos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^acuerdos/vencimientos-proximos/$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^acuerdos/vencimientos-proximos\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^acuerdos\.(?P<format>[a-z0-9]+)/?$` | AcuerdoPagoViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^ajustes-caja-banco/crear_ajuste/$` | AjusteCajaBancoViewSet | — | — | — | IsAuthenticated |
| `^ajustes-caja-banco/crear_ajuste\.(?P<format>[a-z0-9]+)/?$` | AjusteCajaBancoViewSet | — | — | — | IsAuthenticated |
| `^alertas/$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas |
| `^alertas/(?P<pk>[0-9a-fA-F-]{36})/$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas |
| `^alertas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas |
| `^alertas\.(?P<format>[a-z0-9]+)/?$` | RegistroAlertaTareaViewSet | RegistroAlertaTarea | ✅ | ✅ | PermisoTareas |
| `^almacenes/$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^almacenes/(?P<pk>[^/.]+)/$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^almacenes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^almacenes\.(?P<format>[a-z0-9]+)/?$` | AlmacenViewSet | Almacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^analisis-variacion-costo/$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^analisis-variacion-costo/(?P<pk>[^/.]+)/$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^analisis-variacion-costo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^analisis-variacion-costo\.(?P<format>[a-z0-9]+)/?$` | AnalisisVariacionCostoViewSet | AnalisisVariacionCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^areas/$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})/$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})/miembros/$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})/miembros\.(?P<format>[a-z0-9]+)/?$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas |
| `^areas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas |
| `^areas\.(?P<format>[a-z0-9]+)/?$` | AreaOperativaViewSet | AreaOperativa | ✅ | ✅ | PermisoTareas |
| `^articulos-conocimiento/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^articulos-conocimiento/(?P<pk>[^/.]+)/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^articulos-conocimiento/(?P<pk>[^/.]+)/actualizar_revision/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^articulos-conocimiento/(?P<pk>[^/.]+)/actualizar_revision\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^articulos-conocimiento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^articulos-conocimiento/buscar/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^articulos-conocimiento/buscar\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^articulos-conocimiento/publicos/$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^articulos-conocimiento/publicos\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^articulos-conocimiento\.(?P<format>[a-z0-9]+)/?$` | BaseConocimientoArticuloViewSet | BaseConocimientoArticulo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/(?P<pk>[^/.]+)/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/(?P<pk>[^/.]+)/anular/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/(?P<pk>[^/.]+)/aprobar/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/(?P<pk>[^/.]+)/revertir/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/(?P<pk>[^/.]+)/revertir\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/balance_comprobacion/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/balance_comprobacion\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/manual/$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables/manual\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asientos-contables\.(?P<format>[a-z0-9]+)/?$` | AsientoContableViewSet | AsientoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-horario/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-horario/(?P<pk>[^/.]+)/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-horario/(?P<pk>[^/.]+)/finalizar/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-horario/(?P<pk>[^/.]+)/finalizar\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-horario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-horario/activas/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-horario/activas\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-horario/por_empleado/$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-horario/por_empleado\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-horario\.(?P<format>[a-z0-9]+)/?$` | AsignacionHorarioViewSet | AsignacionHorario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-pago/$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-pago/(?P<pk>[^/.]+)/$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-pago/(?P<pk>[^/.]+)/revertir/$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-pago/(?P<pk>[^/.]+)/revertir\.(?P<format>[a-z0-9]+)/?$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones-pago\.(?P<format>[a-z0-9]+)/?$` | AsignacionPagoViewSet | AsignacionPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones/(?P<pk>[^/.]+)/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones/(?P<pk>[^/.]+)/activar/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones/(?P<pk>[^/.]+)/desactivar/$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^asignaciones\.(?P<format>[a-z0-9]+)/?$` | HistorialAsignacionConductorViewSet | HistorialAsignacionConductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^bandeja/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated |
| `^bandeja/(?P<pk>[^/.]+)/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated |
| `^bandeja/(?P<pk>[^/.]+)/confirmar/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated |
| `^bandeja/(?P<pk>[^/.]+)/confirmar\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated |
| `^bandeja/(?P<pk>[^/.]+)/proponer/$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated |
| `^bandeja/(?P<pk>[^/.]+)/proponer\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated |
| `^bandeja/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated |
| `^bandeja\.(?P<format>[a-z0-9]+)/?$` | BandejaFacturacionViewSet | BandejaFacturacion | ✅ | ✅ | IsAuthenticated |
| `^beneficios-empleado/$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^beneficios-empleado/(?P<pk>[^/.]+)/$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^beneficios-empleado/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^beneficios-empleado\.(?P<format>[a-z0-9]+)/?$` | BeneficioEmpleadoViewSet | BeneficioEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^beneficios/$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^beneficios/(?P<pk>[^/.]+)/$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^beneficios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^beneficios\.(?P<format>[a-z0-9]+)/?$` | BeneficioViewSet | Beneficio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas-usuario/$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas-usuario/(?P<pk>[^/.]+)/$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas-usuario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas-usuario\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaUsuarioViewSet | CajaFisicaUsuario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/(?P<pk>[^/.]+)/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/(?P<pk>[^/.]+)/abrir-sesion/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/(?P<pk>[^/.]+)/abrir-sesion\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cerrar-sesion/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cerrar-sesion\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cierre/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/(?P<pk>[^/.]+)/cierre\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/(?P<pk>[^/.]+)/movimiento-efectivo/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/(?P<pk>[^/.]+)/movimiento-efectivo\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/tipo-caja-choices/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/tipo-caja-choices\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/tipos_documento/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/tipos_documento\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/tipos_operacion/$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas/tipos_operacion\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-fisicas\.(?P<format>[a-z0-9]+)/?$` | CajaFisicaViewSet | CajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-usuario/$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-usuario/(?P<pk>[^/.]+)/$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-usuario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-usuario\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualUsuarioViewSet | CajaVirtualUsuario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-virtuales-auto/$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-virtuales-auto/(?P<pk>[^/.]+)/$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-virtuales-auto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas-virtuales-auto\.(?P<format>[a-z0-9]+)/?$` | CajaVirtualAutoViewSet | CajaVirtualAuto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas/(?P<pk>[^/.]+)/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas/(?P<pk>[^/.]+)/cierre/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas/(?P<pk>[^/.]+)/cierre\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas/(?P<pk>[^/.]+)/movimientos-caja-banco/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas/(?P<pk>[^/.]+)/movimientos-caja-banco\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas/tipo-caja-choices/$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas/tipo-caja-choices\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cajas\.(?P<format>[a-z0-9]+)/?$` | CajaViewSet | Caja | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^calendarios/$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly |
| `^calendarios/(?P<pk>[^/.]+)/$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly |
| `^calendarios/(?P<pk>[^/.]+)/disponibilidad/$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly |
| `^calendarios/(?P<pk>[^/.]+)/disponibilidad\.(?P<format>[a-z0-9]+)/?$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly |
| `^calendarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly |
| `^calendarios\.(?P<format>[a-z0-9]+)/?$` | CalendarioActivacionViewSet | CalendarioActivacion | ✅ | — | IsAdminOrReadOnly |
| `^cargas-combustible/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargas-combustible/(?P<pk>[^/.]+)/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargas-combustible/(?P<pk>[^/.]+)/activar/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargas-combustible/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargas-combustible/(?P<pk>[^/.]+)/desactivar/$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargas-combustible/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargas-combustible/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargas-combustible\.(?P<format>[a-z0-9]+)/?$` | CargaCombustibleViewSet | CargaCombustible | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargos/$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargos/(?P<pk>[^/.]+)/$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cargos\.(?P<format>[a-z0-9]+)/?$` | CargoViewSet | Cargo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^carpetas/$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^carpetas/(?P<pk>[^/.]+)/$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^carpetas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^carpetas\.(?P<format>[a-z0-9]+)/?$` | CarpetaViewSet | Carpeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^catalogos-valor/$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^catalogos-valor/(?P<pk>[^/.]+)/$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^catalogos-valor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^catalogos-valor\.(?P<format>[a-z0-9]+)/?$` | CatalogoValorViewSet | CatalogoValor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-gasto/$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-gasto/(?P<pk>[^/.]+)/$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-gasto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-gasto/activas/$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-gasto/activas\.(?P<format>[a-z0-9]+)/?$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-gasto\.(?P<format>[a-z0-9]+)/?$` | CategoriaGastoViewSet | CategoriaGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-producto/$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-producto/(?P<pk>[^/.]+)/$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-producto\.(?P<format>[a-z0-9]+)/?$` | CategoriaProductoViewSet | CategoriaProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-ticket/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-ticket/(?P<pk>[^/.]+)/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-ticket/(?P<pk>[^/.]+)/estadisticas/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-ticket/(?P<pk>[^/.]+)/estadisticas\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-ticket/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-ticket/activas/$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-ticket/activas\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^categorias-ticket\.(?P<format>[a-z0-9]+)/?$` | CategoriaTicketViewSet | CategoriaTicket | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-costo/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-costo/(?P<pk>[^/.]+)/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-costo/(?P<pk>[^/.]+)/activar/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-costo/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-costo/(?P<pk>[^/.]+)/desactivar/$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-costo/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-costo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-costo\.(?P<format>[a-z0-9]+)/?$` | CentroCostoViewSet | CentroCosto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-trabajo/$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-trabajo/(?P<pk>[^/.]+)/$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-trabajo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^centros-trabajo\.(?P<format>[a-z0-9]+)/?$` | CentroTrabajoViewSet | CentroTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^chatter/$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^chatter/enviar-whatsapp/$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^chatter/enviar-whatsapp\.(?P<format>[a-z0-9]+)/?$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^chatter\.(?P<format>[a-z0-9]+)/?$` | ChatterDocumentoViewSet | — | — | — | IsAuthenticated |
| `^clientes/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^clientes/(?P<pk>[^/.]+)/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^clientes/(?P<pk>[^/.]+)/credito-disponible/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^clientes/(?P<pk>[^/.]+)/credito-disponible\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^clientes/(?P<pk>[^/.]+)/historial-ventas/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^clientes/(?P<pk>[^/.]+)/historial-ventas\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^clientes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^clientes/buscar-por-rif/$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^clientes/buscar-por-rif\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^clientes\.(?P<format>[a-z0-9]+)/?$` | ClienteViewSet | Cliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^comisiones/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones/(?P<pk>[^/.]+)/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones/avance-meta/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones/avance-meta\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones/devengar-cobro/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones/devengar-cobro\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones/liquidar/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones/liquidar\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones/resumen/$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones/resumen\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^comisiones\.(?P<format>[a-z0-9]+)/?$` | ComisionVentaViewSet | ComisionVenta | ✅ | ✅ | IsAuthenticated |
| `^conceptos-islr/$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated |
| `^conceptos-islr/(?P<pk>[^/.]+)/$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated |
| `^conceptos-islr/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated |
| `^conceptos-islr\.(?P<format>[a-z0-9]+)/?$` | ConceptoRetencionISLRViewSet | ConceptoRetencionISLR | — | ✅ | IsAuthenticated |
| `^conceptos-nomina/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conceptos-nomina/(?P<pk>[^/.]+)/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conceptos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conceptos-nomina/deducciones/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conceptos-nomina/deducciones\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conceptos-nomina/devengados/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conceptos-nomina/devengados\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conceptos-nomina/por_tipo/$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conceptos-nomina/por_tipo\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conceptos-nomina\.(?P<format>[a-z0-9]+)/?$` | ConceptoNominaViewSet | ConceptoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conciliaciones-bancarias/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/cerrar/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/conciliar/$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)/conciliar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conciliaciones-bancarias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conciliaciones-bancarias\.(?P<format>[a-z0-9]+)/?$` | ConciliacionBancariaViewSet | ConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conciliaciones/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated |
| `^conciliaciones/(?P<pk>[^/.]+)/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated |
| `^conciliaciones/(?P<pk>[^/.]+)/revisar/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated |
| `^conciliaciones/(?P<pk>[^/.]+)/revisar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated |
| `^conciliaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated |
| `^conciliaciones/conciliar/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated |
| `^conciliaciones/conciliar\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated |
| `^conciliaciones/resumen/$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated |
| `^conciliaciones/resumen\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated |
| `^conciliaciones\.(?P<format>[a-z0-9]+)/?$` | ConciliacionLubrikcaViewSet | ConciliacionLubrikca | ✅ | ✅ | IsAuthenticated |
| `^conductores/$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conductores/(?P<pk>[^/.]+)/$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conductores/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conductores\.(?P<format>[a-z0-9]+)/?$` | ConductorViewSet | Conductor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^config-conciliacion/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^config-conciliacion/(?P<pk>[^/.]+)/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^config-conciliacion/(?P<pk>[^/.]+)/activar/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^config-conciliacion/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^config-conciliacion/(?P<pk>[^/.]+)/desactivar/$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^config-conciliacion/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^config-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^config-conciliacion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionViewSet | ConfiguracionConciliacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion-fiscal/$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion-fiscal/(?P<pk>[^/.]+)/$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion-fiscal\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFiscalEmpresaViewSet | ConfiguracionFiscalEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion-integracion/$` | ConfiguracionIntegracionViewSet | ConfiguracionIntegracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion-integracion/(?P<pk>[^/.]+)/$` | ConfiguracionIntegracionViewSet | ConfiguracionIntegracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion-integracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionIntegracionViewSet | ConfiguracionIntegracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion-integracion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionIntegracionViewSet | ConfiguracionIntegracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion/$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion/(?P<pk>[^/.]+)/$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuracion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionManufacturaViewSet | ConfiguracionManufactura | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones-conciliacion/$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones-conciliacion/(?P<pk>[^/.]+)/$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones-conciliacion\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionConciliacionCuentaViewSet | ConfiguracionConciliacionCuenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones/(?P<pk>[^/.]+)/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones/(?P<pk>[^/.]+)/activar/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones/activa/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones/activa\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones/historial/$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones/historial\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^configuraciones\.(?P<format>[a-z0-9]+)/?$` | PersonalizacionConfigViewSet | PersonalizacionConfig | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^consumo-llm/$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated |
| `^consumo-llm/(?P<pk>[0-9a-fA-F-]{36})/$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated |
| `^consumo-llm/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated |
| `^consumo-llm/resumen/$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated |
| `^consumo-llm/resumen\.(?P<format>[a-z0-9]+)/?$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated |
| `^consumo-llm\.(?P<format>[a-z0-9]+)/?$` | ConsumoLLMViewSet | ConsumoLLM | ✅ | ✅ | IsAuthenticated |
| `^consumos-material/$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^consumos-material/(?P<pk>[^/.]+)/$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^consumos-material/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^consumos-material\.(?P<format>[a-z0-9]+)/?$` | ConsumoMaterialViewSet | ConsumoMaterial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos-cliente/$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos-cliente/(?P<pk>[^/.]+)/$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos-cliente\.(?P<format>[a-z0-9]+)/?$` | ContactoClienteViewSet | ContactoCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos-proveedor/$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos-proveedor/(?P<pk>[^/.]+)/$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos-proveedor\.(?P<format>[a-z0-9]+)/?$` | ContactoProveedorViewSet | ContactoProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos/$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos/(?P<pk>[^/.]+)/$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^contactos\.(?P<format>[a-z0-9]+)/?$` | ContactoViewSet | Contacto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/(?P<pk>[^/.]+)/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/(?P<pk>[^/.]+)/anular/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/(?P<pk>[^/.]+)/aprobar-aplicar/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/(?P<pk>[^/.]+)/aprobar-aplicar\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/(?P<pk>[^/.]+)/enviar-aprobacion/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/(?P<pk>[^/.]+)/enviar-aprobacion\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/(?P<pk>[^/.]+)/escanear/$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/(?P<pk>[^/.]+)/escanear\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conteos-inventario\.(?P<format>[a-z0-9]+)/?$` | ConteoInventarioViewSet | ConteoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^control/$` | BotControlViewSet | — | — | — | PuedePanelBots |
| `^control/(?P<codigo>[^/.]+)/$` | BotControlViewSet | — | — | — | PuedePanelBots |
| `^control/(?P<codigo>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BotControlViewSet | — | — | — | PuedePanelBots |
| `^control\.(?P<format>[a-z0-9]+)/?$` | BotControlViewSet | — | — | — | PuedePanelBots |
| `^conversiones-unidad-medida/$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conversiones-unidad-medida/(?P<pk>[^/.]+)/$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conversiones-unidad-medida/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^conversiones-unidad-medida\.(?P<format>[a-z0-9]+)/?$` | ConversionUnidadMedidaViewSet | ConversionUnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-destino/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-destino/(?P<pk>[^/.]+)/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-destino/(?P<pk>[^/.]+)/anular/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-destino/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-destino/(?P<pk>[^/.]+)/aplicar/$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-destino/(?P<pk>[^/.]+)/aplicar\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-destino/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-destino\.(?P<format>[a-z0-9]+)/?$` | CostoDestinoViewSet | CostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-estandar-producto/$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-estandar-producto/(?P<pk>[^/.]+)/$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-estandar-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-estandar-producto\.(?P<format>[a-z0-9]+)/?$` | CostoEstandarProductoViewSet | CostoEstandarProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-produccion/$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-produccion/(?P<pk>[^/.]+)/$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^costos-produccion\.(?P<format>[a-z0-9]+)/?$` | CostoProduccionViewSet | CostoProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cotizaciones/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cotizaciones/(?P<pk>[^/.]+)/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cotizaciones/(?P<pk>[^/.]+)/convertir-pedido/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cotizaciones/(?P<pk>[^/.]+)/convertir-pedido\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cotizaciones/(?P<pk>[^/.]+)/pdf/$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cotizaciones/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cotizaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cotizaciones\.(?P<format>[a-z0-9]+)/?$` | CotizacionViewSet | Cotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias-empresa/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias-empresa/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias-empresa\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias-proveedor/$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias-proveedor/(?P<pk>[^/.]+)/$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias-proveedor\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaProveedorViewSet | CuentaBancariaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias/(?P<pk>[^/.]+)/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria/$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias/(?P<pk>[^/.]+)/movimientos-cuenta-bancaria\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-bancarias\.(?P<format>[a-z0-9]+)/?$` | CuentaBancariaEmpresaViewSet | CuentaBancariaEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-cobrar/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)/abonar/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)/abonar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-cobrar/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-cobrar/aging/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-cobrar/aging\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-cobrar/estado-cuenta/(?P<cliente_id>[^/.]+)/pdf/$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-cobrar/estado-cuenta/(?P<cliente_id>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-cobrar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorCobrarViewSet | CuentaPorCobrar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-pagar/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)/abonar/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)/abonar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-pagar/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-pagar/aging/$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-pagar/aging\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuentas-por-pagar\.(?P<format>[a-z0-9]+)/?$` | CuentaPorPagarViewSet | CuentaPorPagar | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuotas-prestamos-nomina/$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuotas-prestamos-nomina/(?P<pk>[^/.]+)/$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuotas-prestamos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^cuotas-prestamos-nomina\.(?P<format>[a-z0-9]+)/?$` | CuotaPrestamoNominaViewSet | CuotaPrestamoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafono/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafono/(?P<pk>[^/.]+)/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafono/(?P<pk>[^/.]+)/cerrar-sesion/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafono/(?P<pk>[^/.]+)/cerrar-sesion\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafono/(?P<pk>[^/.]+)/registrar-pago/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafono/(?P<pk>[^/.]+)/registrar-pago\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafono\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafonos/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafonos/(?P<pk>[^/.]+)/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafonos/(?P<pk>[^/.]+)/cerrar-sesion/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafonos/(?P<pk>[^/.]+)/cerrar-sesion\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafonos/(?P<pk>[^/.]+)/registrar-pago/$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafonos/(?P<pk>[^/.]+)/registrar-pago\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafonos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^datafonos\.(?P<format>[a-z0-9]+)/?$` | DatafonoViewSet | Datafono | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^declaraciones-iva/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^declaraciones-iva/(?P<pk>[^/.]+)/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^declaraciones-iva/(?P<pk>[^/.]+)/contabilizar/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^declaraciones-iva/(?P<pk>[^/.]+)/contabilizar\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^declaraciones-iva/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^declaraciones-iva/calcular/$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^declaraciones-iva/calcular\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^declaraciones-iva\.(?P<format>[a-z0-9]+)/?$` | DeclaracionIVAViewSet | DeclaracionIVA | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^departamentos/$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^departamentos/(?P<pk>[^/.]+)/$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^departamentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^departamentos\.(?P<format>[a-z0-9]+)/?$` | DepartamentoViewSet | Departamento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^depositos-datafono/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^depositos-datafono/(?P<pk>[^/.]+)/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^depositos-datafono/(?P<pk>[^/.]+)/conciliar/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^depositos-datafono/(?P<pk>[^/.]+)/conciliar\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^depositos-datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^depositos-datafono/pendientes/$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^depositos-datafono/pendientes\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^depositos-datafono\.(?P<format>[a-z0-9]+)/?$` | DepositoDatafonoViewSet | DepositoDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^depreciaciones-activos/$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^depreciaciones-activos/(?P<pk>[^/.]+)/$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^depreciaciones-activos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^depreciaciones-activos\.(?P<format>[a-z0-9]+)/?$` | DepreciacionActivoViewSet | DepreciacionActivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^descuentos-bcv-completo/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/activar/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/desactivar/$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-bcv-completo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-bcv-completo\.(?P<format>[a-z0-9]+)/?$` | DescuentoBCVCompletoViewSet | DescuentoBCVCompleto | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-marca-categoria/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/activar/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/desactivar/$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-marca-categoria/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^descuentos-marca-categoria\.(?P<format>[a-z0-9]+)/?$` | DescuentoMarcaCategoriaViewSet | DescuentoMarcaCategoria | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^despachos/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/cancelar/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/devolver/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/devolver\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/entregar/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/entregar\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/iniciar-ruta/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/iniciar-ruta\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/pdf/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/desde-nota-venta/$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos/desde-nota-venta\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^despachos\.(?P<format>[a-z0-9]+)/?$` | DespachoViewSet | Despacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-asiento/$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-asiento/(?P<pk>[^/.]+)/$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-asiento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-asiento\.(?P<format>[a-z0-9]+)/?$` | DetalleAsientoViewSet | DetalleAsiento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-conciliacion/$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-conciliacion/(?P<pk>[^/.]+)/$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-conciliacion\.(?P<format>[a-z0-9]+)/?$` | DetalleConciliacionBancariaViewSet | DetalleConciliacionBancaria | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-cotizacion/$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-cotizacion/(?P<pk>[^/.]+)/$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-cotizacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-cotizacion\.(?P<format>[a-z0-9]+)/?$` | DetalleCotizacionViewSet | DetalleCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-despacho/$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated |
| `^detalles-despacho/(?P<pk>[^/.]+)/$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated |
| `^detalles-despacho/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated |
| `^detalles-despacho\.(?P<format>[a-z0-9]+)/?$` | DetalleDespachoViewSet | DetalleDespacho | — | ✅ | IsAuthenticated |
| `^detalles-devolucion-venta/$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-devolucion-venta/(?P<pk>[^/.]+)/$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-devolucion-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-devolucion-venta\.(?P<format>[a-z0-9]+)/?$` | DetalleDevolucionVentaViewSet | DetalleDevolucionVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-error-migracion/$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-error-migracion/(?P<pk>[^/.]+)/$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-error-migracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-error-migracion\.(?P<format>[a-z0-9]+)/?$` | DetalleErrorMigracionViewSet | DetalleErrorMigracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-factura-compra/$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-factura-compra/(?P<pk>[^/.]+)/$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-factura-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-factura-compra\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaCompraViewSet | DetalleFacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-factura-fiscal/$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-factura-fiscal/(?P<pk>[^/.]+)/$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-factura-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-factura-fiscal\.(?P<format>[a-z0-9]+)/?$` | DetalleFacturaFiscalViewSet | DetalleFacturaFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-gasto/$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-gasto/(?P<pk>[^/.]+)/$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-gasto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-gasto\.(?P<format>[a-z0-9]+)/?$` | DetalleGastoViewSet | DetalleGasto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nomina/$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nomina/(?P<pk>[^/.]+)/$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nomina\.(?P<format>[a-z0-9]+)/?$` | DetalleNominaViewSet | DetalleNomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-credito-fiscal/$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-credito-fiscal/(?P<pk>[^/.]+)/$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-credito-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-credito-fiscal\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoFiscalViewSet | DetalleNotaCreditoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-credito-venta/$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-credito-venta/(?P<pk>[^/.]+)/$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-credito-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-credito-venta\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaCreditoVentaViewSet | DetalleNotaCreditoVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-debito-fiscal/$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-debito-fiscal/(?P<pk>[^/.]+)/$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-debito-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-debito-fiscal\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaDebitoFiscalViewSet | DetalleNotaDebitoFiscal | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-venta/$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-venta/(?P<pk>[^/.]+)/$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-nota-venta\.(?P<format>[a-z0-9]+)/?$` | DetalleNotaVentaViewSet | DetalleNotaVenta | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-oferta-proveedor/$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-oferta-proveedor/(?P<pk>[^/.]+)/$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-oferta-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-oferta-proveedor\.(?P<format>[a-z0-9]+)/?$` | DetalleOfertaProveedorViewSet | DetalleOfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-orden-compra/$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-orden-compra/(?P<pk>[^/.]+)/$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-orden-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-orden-compra\.(?P<format>[a-z0-9]+)/?$` | DetalleOrdenCompraViewSet | DetalleOrdenCompra | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-pedido/$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-pedido/(?P<pk>[^/.]+)/$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-pedido/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-pedido\.(?P<format>[a-z0-9]+)/?$` | DetallePedidoViewSet | DetallePedido | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-precio/$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-precio/(?P<pk>[^/.]+)/$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-precio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-precio\.(?P<format>[a-z0-9]+)/?$` | DetallePrecioViewSet | DetallePrecio | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-recepcion-mercancia/$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-recepcion-mercancia/(?P<pk>[^/.]+)/$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-recepcion-mercancia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-recepcion-mercancia\.(?P<format>[a-z0-9]+)/?$` | DetalleRecepcionMercanciaViewSet | DetalleRecepcionMercancia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-requisicion-compra/$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-requisicion-compra/(?P<pk>[^/.]+)/$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-requisicion-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-requisicion-compra\.(?P<format>[a-z0-9]+)/?$` | DetalleRequisicionCompraViewSet | DetalleRequisicionCompra | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-solicitud-cotizacion/$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-solicitud-cotizacion/(?P<pk>[^/.]+)/$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-solicitud-cotizacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^detalles-solicitud-cotizacion\.(?P<format>[a-z0-9]+)/?$` | DetalleSolicitudCotizacionViewSet | DetalleSolicitudCotizacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-compra/$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-compra/(?P<pk>[^/.]+)/$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-compra/registrar/$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-compra/registrar\.(?P<format>[a-z0-9]+)/?$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-compra\.(?P<format>[a-z0-9]+)/?$` | DevolucionCompraViewSet | DevolucionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-venta/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-venta/(?P<pk>[^/.]+)/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-venta/(?P<pk>[^/.]+)/generar-nota-credito/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-venta/(?P<pk>[^/.]+)/generar-nota-credito\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-venta/(?P<pk>[^/.]+)/procesar/$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-venta/(?P<pk>[^/.]+)/procesar\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^devoluciones-venta\.(?P<format>[a-z0-9]+)/?$` | DevolucionVentaViewSet | DevolucionVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^diarios/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^diarios/(?P<pk>[^/.]+)/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^diarios/(?P<pk>[^/.]+)/activar/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^diarios/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^diarios/(?P<pk>[^/.]+)/desactivar/$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^diarios/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^diarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^diarios\.(?P<format>[a-z0-9]+)/?$` | DiarioContableViewSet | DiarioContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^direcciones-cliente/$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^direcciones-cliente/(?P<pk>[^/.]+)/$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^direcciones-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^direcciones-cliente\.(?P<format>[a-z0-9]+)/?$` | DireccionClienteViewSet | DireccionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispersiones-nomina/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispersiones-nomina/(?P<pk>[^/.]+)/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispersiones-nomina/(?P<pk>[^/.]+)/marcar-pagado/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispersiones-nomina/(?P<pk>[^/.]+)/marcar-pagado\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispersiones-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispersiones-nomina/arqueo-efectivo/$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispersiones-nomina/arqueo-efectivo\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispersiones-nomina\.(?P<format>[a-z0-9]+)/?$` | DispersionPagoNominaViewSet | DispersionPagoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispositivos/$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispositivos/(?P<pk>[^/.]+)/$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispositivos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^dispositivos\.(?P<format>[a-z0-9]+)/?$` | DispositivoViewSet | Dispositivo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)/activar/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)/desactivar/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)/descargar/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)/descargar\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)/eliminar-archivo/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)/eliminar-archivo\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/evaluar-vencimientos/$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/evaluar-vencimientos\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/subir/$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos/subir\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos\.(?P<format>[a-z0-9]+)/?$` | DocumentoVehiculoViewSet | DocumentoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^documentos\.(?P<format>[a-z0-9]+)/?$` | DocumentoViewSet | Documento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ejecuciones/$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated |
| `^ejecuciones/(?P<pk>[0-9a-fA-F-]{36})/$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated |
| `^ejecuciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated |
| `^ejecuciones\.(?P<format>[a-z0-9]+)/?$` | EjecucionAgenteViewSet | EjecucionAgente | ✅ | ✅ | IsAuthenticated |
| `^empleados/$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empleados/(?P<pk>[^/.]+)/$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empleados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empleados\.(?P<format>[a-z0-9]+)/?$` | EmpleadoViewSet | Empleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/(?P<pk>[^/.]+)/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/(?P<pk>[^/.]+)/estado-onboarding/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/(?P<pk>[^/.]+)/estado-onboarding\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/(?P<pk>[^/.]+)/inicializar-operacion/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/(?P<pk>[^/.]+)/inicializar-operacion\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/(?P<pk>[^/.]+)/onboarding-chat/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/(?P<pk>[^/.]+)/onboarding-chat\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/(?P<pk>[^/.]+)/preview-membrete-pdf/$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/(?P<pk>[^/.]+)/preview-membrete-pdf\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^empresas\.(?P<format>[a-z0-9]+)/?$` | EmpresaViewSet | Empresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^entregas/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^entregas/(?P<pk>[^/.]+)/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^entregas/(?P<pk>[^/.]+)/escanear/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^entregas/(?P<pk>[^/.]+)/escanear\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^entregas/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm/$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^entregas/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^entregas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^entregas\.(?P<format>[a-z0-9]+)/?$` | EntregaViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^esquemas-comision-categorias/$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^esquemas-comision-categorias/(?P<pk>[^/.]+)/$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^esquemas-comision-categorias/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^esquemas-comision-categorias\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionCategoriaViewSet | EsquemaComisionCategoria | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^esquemas-comision/$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^esquemas-comision/(?P<pk>[^/.]+)/$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^esquemas-comision/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^esquemas-comision\.(?P<format>[a-z0-9]+)/?$` | EsquemaComisionViewSet | EsquemaComision | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas-produccion/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas-produccion/(?P<pk>[^/.]+)/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas-produccion/(?P<pk>[^/.]+)/activar/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas-produccion/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas-produccion/(?P<pk>[^/.]+)/desactivar/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas-produccion/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas-produccion/crear-estandar/$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas-produccion/crear-estandar\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas-produccion\.(?P<format>[a-z0-9]+)/?$` | EtapaProduccionViewSet | EtapaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas/(?P<pk>[^/.]+)/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas/(?P<pk>[^/.]+)/activar/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas/(?P<pk>[^/.]+)/desactivar/$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^etapas\.(?P<format>[a-z0-9]+)/?$` | EtapaViewSet | Etapa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^eventos/$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^eventos/(?P<pk>[^/.]+)/$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^eventos/(?P<pk>[^/.]+)/cancelar/$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^eventos/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^eventos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^eventos\.(?P<format>[a-z0-9]+)/?$` | EventoActivacionViewSet | EventoActivacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^extractos-bancarios/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated |
| `^extractos-bancarios/(?P<pk>[^/.]+)/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated |
| `^extractos-bancarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated |
| `^extractos-bancarios/importar/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated |
| `^extractos-bancarios/importar\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated |
| `^extractos-bancarios/saldos-consolidados/$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated |
| `^extractos-bancarios/saldos-consolidados\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated |
| `^extractos-bancarios\.(?P<format>[a-z0-9]+)/?$` | ExtractoBancarioArchivoViewSet | ExtractoBancarioArchivo | ✅ | ✅ | IsAuthenticated |
| `^facturas-compra/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-compra/(?P<pk>[^/.]+)/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-compra/(?P<pk>[^/.]+)/aprobar/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-compra/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-compra/(?P<pk>[^/.]+)/validar-three-way-matching/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-compra/(?P<pk>[^/.]+)/validar-three-way-matching\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-compra/facturar/$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-compra/facturar\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-compra\.(?P<format>[a-z0-9]+)/?$` | FacturaCompraViewSet | FacturaCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-fiscales/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-fiscales/(?P<pk>[^/.]+)/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-fiscales/(?P<pk>[^/.]+)/anular/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-fiscales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-fiscales/(?P<pk>[^/.]+)/pdf/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-fiscales/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-fiscales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-fiscales/consolidar-notas-venta/$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-fiscales/consolidar-notas-venta\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^facturas-fiscales\.(?P<format>[a-z0-9]+)/?$` | FacturaFiscalViewSet | FacturaFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feedback-cliente/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feedback-cliente/(?P<pk>[^/.]+)/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feedback-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feedback-cliente/estadisticas_satisfaccion/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feedback-cliente/estadisticas_satisfaccion\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feedback-cliente/por_tipo/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feedback-cliente/por_tipo\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feedback-cliente/quejas_sugerencias/$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feedback-cliente/quejas_sugerencias\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feedback-cliente\.(?P<format>[a-z0-9]+)/?$` | FeedbackClienteViewSet | FeedbackCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feriados/$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feriados/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^feriados/(?P<pk>[^/.]+)/$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feriados/(?P<pk>[^/.]+)/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^feriados/(?P<pk>[^/.]+)/activar/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^feriados/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^feriados/(?P<pk>[^/.]+)/desactivar/$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^feriados/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^feriados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feriados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^feriados\.(?P<format>[a-z0-9]+)/?$` | FeriadoLaboralViewSet | FeriadoLaboral | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^feriados\.(?P<format>[a-z0-9]+)/?$` | FeriadoViewSet | Feriado | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^fichas-salariales-dual/$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^fichas-salariales-dual/(?P<pk>[^/.]+)/$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^fichas-salariales-dual/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^fichas-salariales-dual\.(?P<format>[a-z0-9]+)/?$` | FichaSalarialDualViewSet | FichaSalarialDual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^flujo-documentos/$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^flujo-documentos/(?P<pk>[^/.]+)/$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^flujo-documentos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^flujo-documentos\.(?P<format>[a-z0-9]+)/?$` | ConfiguracionFlujoDocumentosViewSet | ConfiguracionFlujoDocumentos | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^flujos-aprobacion/$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^flujos-aprobacion/(?P<pk>[^/.]+)/$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^flujos-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^flujos-aprobacion\.(?P<format>[a-z0-9]+)/?$` | FlujoAprobacionViewSet | FlujoAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/(?P<pk>[^/.]+)/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/(?P<pk>[^/.]+)/adjunto/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/(?P<pk>[^/.]+)/adjunto\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/(?P<pk>[^/.]+)/aprobar/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/(?P<pk>[^/.]+)/pagar/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/(?P<pk>[^/.]+)/rechazar/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/(?P<pk>[^/.]+)/rechazar\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/pendientes_aprobacion/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/pendientes_aprobacion\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/resumen_por_categoria/$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos/resumen_por_categoria\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gastos\.(?P<format>[a-z0-9]+)/?$` | GastoViewSet | Gasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gestiones/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gestiones/(?P<pk>[^/.]+)/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gestiones/(?P<pk>[^/.]+)/preview-plantilla/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gestiones/(?P<pk>[^/.]+)/preview-plantilla\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gestiones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gestiones/agenda/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gestiones/agenda\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gestiones/prioridades/$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gestiones/prioridades\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^gestiones\.(?P<format>[a-z0-9]+)/?$` | GestionCobranzaViewSet | GestionCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^horarios-trabajo/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^horarios-trabajo/(?P<pk>[^/.]+)/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^horarios-trabajo/(?P<pk>[^/.]+)/desactivar/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^horarios-trabajo/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^horarios-trabajo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^horarios-trabajo/activos/$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^horarios-trabajo/activos\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^horarios-trabajo\.(?P<format>[a-z0-9]+)/?$` | HorarioTrabajoViewSet | HorarioTrabajo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^imprenta-digital/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated |
| `^imprenta-digital/(?P<pk>[^/.]+)/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated |
| `^imprenta-digital/(?P<pk>[^/.]+)/anular/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated |
| `^imprenta-digital/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated |
| `^imprenta-digital/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated |
| `^imprenta-digital/emitir/$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated |
| `^imprenta-digital/emitir\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated |
| `^imprenta-digital\.(?P<format>[a-z0-9]+)/?$` | DocumentoImprentaDigitalViewSet | DocumentoImprentaDigital | ✅ | ✅ | IsAuthenticated |
| `^ingest/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar |
| `^ingest/(?P<pk>[^/.]+)/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar |
| `^ingest/(?P<pk>[^/.]+)/completar/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar |
| `^ingest/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar |
| `^ingest/(?P<pk>[^/.]+)/sincronizar/$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar |
| `^ingest/(?P<pk>[^/.]+)/sincronizar\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar |
| `^ingest/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar |
| `^ingest\.(?P<format>[a-z0-9]+)/?$` | IngestaBotViewSet | IngestaBot | ✅ | ✅ | PuedeIngestar |
| `^instancias/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/entidades/(?P<tipo_entidad>[^/.]+)/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/entidades/(?P<tipo_entidad>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/exportar/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/exportar\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/jobs/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/jobs\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/preview/(?P<tipo_entidad>[^/.]+)/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/preview/(?P<tipo_entidad>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/push-cobranza/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/push-cobranza\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/sync/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/sync\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/test/$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})/test\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^instancias\.(?P<format>[a-z0-9]+)/?$` | ConectorInstanciaViewSet | — | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^interacciones-ticket/$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^interacciones-ticket/(?P<pk>[^/.]+)/$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^interacciones-ticket/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^interacciones-ticket/agregar_comentario/$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^interacciones-ticket/agregar_comentario\.(?P<format>[a-z0-9]+)/?$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^interacciones-ticket\.(?P<format>[a-z0-9]+)/?$` | InteraccionTicketViewSet | InteraccionTicket | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^items/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/cambiar-estado/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/cambiar-estado\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/comentarios/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/comentarios\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/dependencias/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/dependencias\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/mover/$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items/(?P<pk>[0-9a-fA-F-]{36})/mover\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^items\.(?P<format>[a-z0-9]+)/?$` | TareaViewSet | Tarea | ✅ | ✅ | PermisoTareas |
| `^jobs/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/cancelar/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/cancelar\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/logs/$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})/logs\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^jobs\.(?P<format>[a-z0-9]+)/?$` | JobSincronizacionViewSet | JobSincronizacion | — | ✅ | IsAuthenticated |
| `^leads/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/activar/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/anonimizar/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/anonimizar\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/convertir-cliente/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/convertir-cliente\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/desactivar/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/mover-etapa/$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)/mover-etapa\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^leads\.(?P<format>[a-z0-9]+)/?$` | LeadViewSet | Lead | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lecturas-odometro/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lecturas-odometro/(?P<pk>[^/.]+)/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lecturas-odometro/(?P<pk>[^/.]+)/activar/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lecturas-odometro/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lecturas-odometro/(?P<pk>[^/.]+)/desactivar/$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lecturas-odometro/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lecturas-odometro/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lecturas-odometro\.(?P<format>[a-z0-9]+)/?$` | LecturaOdometroViewSet | LecturaOdometro | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^licencias-empleado/$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^licencias-empleado/(?P<pk>[^/.]+)/$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^licencias-empleado/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^licencias-empleado\.(?P<format>[a-z0-9]+)/?$` | LicenciaEmpleadoViewSet | LicenciaEmpleado | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^lineas-costo-destino/$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lineas-costo-destino/(?P<pk>[^/.]+)/$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lineas-costo-destino/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lineas-costo-destino\.(?P<format>[a-z0-9]+)/?$` | LineaCostoDestinoViewSet | LineaCostoDestino | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lineas-pedido/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^lineas-pedido/(?P<pk>[^/.]+)/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^lineas-pedido/(?P<pk>[^/.]+)/activar/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^lineas-pedido/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^lineas-pedido/(?P<pk>[^/.]+)/desactivar/$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^lineas-pedido/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^lineas-pedido/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^lineas-pedido\.(?P<format>[a-z0-9]+)/?$` | LineaPedidoLubrikcaViewSet | LineaPedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^liquidaciones-empleados/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/anular/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/aprobar/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/pagar/$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^liquidaciones-empleados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^liquidaciones-empleados\.(?P<format>[a-z0-9]+)/?$` | LiquidacionEmpleadoViewSet | LiquidacionEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-materiales-detalle/$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-materiales-detalle/(?P<pk>[^/.]+)/$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-materiales-detalle/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-materiales-detalle\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesDetalleViewSet | ListaMaterialesDetalle | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-materiales/$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-materiales/(?P<pk>[^/.]+)/$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-materiales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-materiales\.(?P<format>[a-z0-9]+)/?$` | ListaMaterialesViewSet | ListaMateriales | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-precio/$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-precio/(?P<pk>[^/.]+)/$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-precio/(?P<pk>[^/.]+)/importar-masivo/$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-precio/(?P<pk>[^/.]+)/importar-masivo\.(?P<format>[a-z0-9]+)/?$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-precio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^listas-precio\.(?P<format>[a-z0-9]+)/?$` | ListaPrecioViewSet | ListaPrecio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^logs-auditoria/$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated |
| `^logs-auditoria/(?P<pk>[^/.]+)/$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated |
| `^logs-auditoria/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated |
| `^logs-auditoria\.(?P<format>[a-z0-9]+)/?$` | LogAuditoriaViewSet | LogAuditoria | ✅ | ✅ | IsAuthenticated |
| `^logs-integracion/$` | LogIntegracionViewSet | LogIntegracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^logs-integracion/(?P<pk>[^/.]+)/$` | LogIntegracionViewSet | LogIntegracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^logs-integracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LogIntegracionViewSet | LogIntegracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^logs-integracion\.(?P<format>[a-z0-9]+)/?$` | LogIntegracionViewSet | LogIntegracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/(?P<pk>[^/.]+)/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/(?P<pk>[^/.]+)/anular/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/(?P<pk>[^/.]+)/descargar/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/(?P<pk>[^/.]+)/descargar\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-enviado/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-enviado\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-procesado/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/(?P<pk>[^/.]+)/marcar-procesado\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/generar-nomina/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/generar-nomina\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/generar-proveedores/$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago/generar-proveedores\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-pago\.(?P<format>[a-z0-9]+)/?$` | LotePagoBancarioViewSet | LotePagoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-producto/$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-producto/(?P<pk>[^/.]+)/$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes-producto\.(?P<format>[a-z0-9]+)/?$` | LoteProductoViewSet | LoteProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes/$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes/(?P<pk>[^/.]+)/$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^lotes\.(?P<format>[a-z0-9]+)/?$` | LoteFraccionadoViewSet | LoteFraccionado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/activar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/cancelar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/completar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/consumir-repuestos/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/consumir-repuestos\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/desactivar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/iniciar/$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)/iniciar\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mantenimientos\.(?P<format>[a-z0-9]+)/?$` | MantenimientoVehiculoViewSet | MantenimientoVehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mapeo-campos/$` | MapeoCampoViewSet | MapeoCampo | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^mapeo-campos/(?P<pk>[^/.]+)/$` | MapeoCampoViewSet | MapeoCampo | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^mapeo-campos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MapeoCampoViewSet | MapeoCampo | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^mapeo-campos\.(?P<format>[a-z0-9]+)/?$` | MapeoCampoViewSet | MapeoCampo | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^mapeos-contables/$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mapeos-contables/(?P<pk>[^/.]+)/$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mapeos-contables/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mapeos-contables/tipos-asiento/$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mapeos-contables/tipos-asiento\.(?P<format>[a-z0-9]+)/?$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^mapeos-contables\.(?P<format>[a-z0-9]+)/?$` | MapeoContableViewSet | MapeoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago-empresa-activas/$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago-empresa-activas/(?P<pk>[^/.]+)/$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago-empresa-activas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago-empresa-activas\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoEmpresaActivaViewSet | MetodoPagoEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/monedas_info/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/monedas_info\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/reutilizar/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})/reutilizar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<id_metodo_pago>[0-9a-f-]{36})\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<pk>[^/.]+)/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<pk>[^/.]+)/activar/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<pk>[^/.]+)/desactivar/$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/buscar_reutilizar/$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago/buscar_reutilizar\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^metodos-pago\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^metodos-pago\.(?P<format>[a-z0-9]+)/?$` | MetodoPagoViewSet | MetodoPago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^migrador-1click/ejecutar/$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated |
| `^migrador-1click/ejecutar\.(?P<format>[a-z0-9]+)/?$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated |
| `^migrador-1click/formatos/$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated |
| `^migrador-1click/formatos\.(?P<format>[a-z0-9]+)/?$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated |
| `^migrador-1click/preview/$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated |
| `^migrador-1click/preview\.(?P<format>[a-z0-9]+)/?$` | Migrador1ClickViewSet | — | — | — | IsAuthenticated |
| `^minutas/$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})/$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})/confirmar/$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})/confirmar\.(?P<format>[a-z0-9]+)/?$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas |
| `^minutas/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas |
| `^minutas\.(?P<format>[a-z0-9]+)/?$` | MinutaReunionViewSet | MinutaReunion | ✅ | — | PermisoTareas |
| `^monedas-empresa-activas/$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^monedas-empresa-activas/(?P<pk>[^/.]+)/$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^monedas-empresa-activas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^monedas-empresa-activas\.(?P<format>[a-z0-9]+)/?$` | MonedaEmpresaActivaViewSet | MonedaEmpresaActiva | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^monedas/$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^monedas/(?P<pk>[^/.]+)/$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^monedas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^monedas/activas/$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^monedas/activas\.(?P<format>[a-z0-9]+)/?$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^monedas\.(?P<format>[a-z0-9]+)/?$` | MonedaViewSet | Moneda | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-bancarios/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-bancarios/(?P<pk>[^/.]+)/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-bancarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-bancarios/conciliar-auto/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-bancarios/conciliar-auto\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-bancarios/importar-csv/$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-bancarios/importar-csv\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-bancarios\.(?P<format>[a-z0-9]+)/?$` | MovimientoBancarioViewSet | MovimientoBancario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-caja-banco/$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-caja-banco/(?P<pk>[^/.]+)/$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-caja-banco/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-caja-banco\.(?P<format>[a-z0-9]+)/?$` | MovimientoCajaBancoViewSet | MovimientoCajaBanco | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-internos-fondo/$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-internos-fondo/(?P<pk>[^/.]+)/$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-internos-fondo/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-internos-fondo\.(?P<format>[a-z0-9]+)/?$` | MovimientoInternoFondoViewSet | MovimientoInternoFondo | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-inventario/$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-inventario/(?P<pk>[^/.]+)/$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-inventario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^movimientos-inventario\.(?P<format>[a-z0-9]+)/?$` | MovimientoInventarioViewSet | MovimientoInventario | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas-extrasalarial/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/aprobar/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/marcar_pagada/$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)/marcar_pagada\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas-extrasalarial/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas-extrasalarial\.(?P<format>[a-z0-9]+)/?$` | NominaExtrasalarialViewSet | NominaExtrasalarial | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas/(?P<pk>[^/.]+)/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas/(?P<pk>[^/.]+)/aprobar/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas/(?P<pk>[^/.]+)/marcar_pagada/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas/(?P<pk>[^/.]+)/marcar_pagada\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas/(?P<pk>[^/.]+)/recibo-pdf/$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas/(?P<pk>[^/.]+)/recibo-pdf\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^nominas\.(?P<format>[a-z0-9]+)/?$` | NominaViewSet | Nomina | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-fiscal/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/aplicar/$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)/aplicar\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-fiscal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-fiscal\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoFiscalViewSet | NotaCreditoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-proveedor/$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-proveedor/(?P<pk>[^/.]+)/$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-proveedor\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoProveedorViewSet | NotaCreditoProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-venta/$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-venta/(?P<pk>[^/.]+)/$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-venta/(?P<pk>[^/.]+)/aplicar/$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-venta/(?P<pk>[^/.]+)/aplicar\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-credito-venta\.(?P<format>[a-z0-9]+)/?$` | NotaCreditoVentaViewSet | NotaCreditoVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-debito-fiscales/$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)/$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)/emitir/$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)/emitir\.(?P<format>[a-z0-9]+)/?$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-debito-fiscales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-debito-fiscales\.(?P<format>[a-z0-9]+)/?$` | NotaDebitoFiscalViewSet | NotaDebitoFiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/convertir-factura/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/convertir-factura\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/devoluciones/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/devoluciones\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/devolver/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/devolver\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/entregar/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/entregar\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/pdf/$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notas-venta\.(?P<format>[a-z0-9]+)/?$` | NotaVentaViewSet | NotaVenta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notificaciones/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notificaciones/(?P<pk>[^/.]+)/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notificaciones/(?P<pk>[^/.]+)/marcar-leida/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/(?P<pk>[^/.]+)/marcar-leida\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/(?P<pk>[^/.]+)/marcar_leida/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notificaciones/(?P<pk>[^/.]+)/marcar_leida\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notificaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notificaciones/marcar_todas_leidas/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notificaciones/marcar_todas_leidas\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notificaciones/mis-notificaciones/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/mis-notificaciones\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated |
| `^notificaciones/no_leidas/$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notificaciones/no_leidas\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^notificaciones\.(?P<format>[a-z0-9]+)/?$` | NotificacionViewSet | Notificacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ofertas-proveedor/$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^ofertas-proveedor/(?P<pk>[^/.]+)/$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^ofertas-proveedor/(?P<pk>[^/.]+)/adjudicar/$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^ofertas-proveedor/(?P<pk>[^/.]+)/adjudicar\.(?P<format>[a-z0-9]+)/?$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^ofertas-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^ofertas-proveedor\.(?P<format>[a-z0-9]+)/?$` | OfertaProveedorViewSet | OfertaProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^operaciones-cambio-divisa/$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^operaciones-cambio-divisa/(?P<pk>[^/.]+)/$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^operaciones-cambio-divisa/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^operaciones-cambio-divisa\.(?P<format>[a-z0-9]+)/?$` | OperacionCambioDivisaViewSet | OperacionCambioDivisa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^operaciones-produccion/$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^operaciones-produccion/(?P<pk>[^/.]+)/$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^operaciones-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^operaciones-produccion\.(?P<format>[a-z0-9]+)/?$` | OperacionProduccionViewSet | OperacionProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^operativos/catalogo/$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated |
| `^operativos/catalogo\.(?P<format>[a-z0-9]+)/?$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated |
| `^operativos/ejecutar/$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated |
| `^operativos/ejecutar\.(?P<format>[a-z0-9]+)/?$` | AgentesOperativosViewSet | — | — | — | IsAuthenticated |
| `^ordenes-compra/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-compra/(?P<pk>[^/.]+)/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-compra/(?P<pk>[^/.]+)/aprobar/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-compra/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-compra/(?P<pk>[^/.]+)/pdf/$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-compra/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-compra\.(?P<format>[a-z0-9]+)/?$` | OrdenCompraViewSet | OrdenCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/avanzar-etapa/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/avanzar-etapa\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/completar/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/completar\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/consumir-materiales/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/consumir-materiales\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/costeo/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/costeo\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/etapas/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/etapas\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/mrp/$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)/mrp\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ordenes-produccion\.(?P<format>[a-z0-9]+)/?$` | OrdenProduccionViewSet | OrdenProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^outbox/$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})/$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})/reintentar/$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})/reintentar\.(?P<format>[a-z0-9]+)/?$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^outbox/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^outbox\.(?P<format>[a-z0-9]+)/?$` | EventoOutboxViewSet | EventoOutbox | ✅ | ✅ | IsAuthenticated |
| `^overrides-metodos-pago/$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^overrides-metodos-pago/(?P<pk>[^/.]+)/$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^overrides-metodos-pago/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^overrides-metodos-pago\.(?P<format>[a-z0-9]+)/?$` | CajaMetodoPagoOverrideViewSet | CajaMetodoPagoOverride | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-parafiscales/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/anular/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/pagar/$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-parafiscales/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-parafiscales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-parafiscales\.(?P<format>[a-z0-9]+)/?$` | PagoContribucionParafiscalViewSet | PagoContribucionParafiscal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-portal/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-portal/(?P<pk>[^/.]+)/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-portal/(?P<pk>[^/.]+)/aprobar/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-portal/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-portal/(?P<pk>[^/.]+)/rechazar/$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-portal/(?P<pk>[^/.]+)/rechazar\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-portal/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-portal\.(?P<format>[a-z0-9]+)/?$` | PagoPortalClienteViewSet | PagoPortalCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/abonar/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/abonar\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/anular/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/asociar-proveedor/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/asociar-proveedor\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/marcar-reintegrado/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/marcar-reintegrado\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/solicitar-reintegro/$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)/solicitar-reintegro\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos-terceros\.(?P<format>[a-z0-9]+)/?$` | PagoTerceroViewSet | PagoTercero | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pagos/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/activar/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/conciliar-documentos/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/conciliar-documentos\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/desactivar/$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/pdf/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/sugerir-distribucion/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)/sugerir-distribucion\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pagos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/procesar-vueltos/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/procesar-vueltos\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/tipos_documento/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/tipos_documento\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/tipos_operacion/$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos/tipos_operacion\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pagos\.(?P<format>[a-z0-9]+)/?$` | PagoLubrikcaViewSet | PagoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pagos\.(?P<format>[a-z0-9]+)/?$` | PagoViewSet | Pago | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^paradas/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated |
| `^paradas/(?P<pk>[^/.]+)/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated |
| `^paradas/(?P<pk>[^/.]+)/registrar-epod/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated |
| `^paradas/(?P<pk>[^/.]+)/registrar-epod\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated |
| `^paradas/(?P<pk>[^/.]+)/whatsapp-tracking/$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated |
| `^paradas/(?P<pk>[^/.]+)/whatsapp-tracking\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated |
| `^paradas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated |
| `^paradas\.(?P<format>[a-z0-9]+)/?$` | ParadaEntregaViewSet | ParadaEntrega | ✅ | ✅ | IsAuthenticated |
| `^parametros-sistema/$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^parametros-sistema/(?P<pk>[^/.]+)/$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^parametros-sistema/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^parametros-sistema\.(?P<format>[a-z0-9]+)/?$` | ParametroSistemaViewSet | ParametroSistema | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pasos-operacion/$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pasos-operacion/(?P<pk>[^/.]+)/$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pasos-operacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pasos-operacion\.(?P<format>[a-z0-9]+)/?$` | PasoOperacionViewSet | PasoOperacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/activar/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/confirmar/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/confirmar\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/convertir-nota-venta/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/convertir-nota-venta\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/desactivar/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/evaluar-credito/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/evaluar-credito\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/pdf/$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/recalcular/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)/recalcular\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pedidos/sincronizar/$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos/sincronizar\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos\.(?P<format>[a-z0-9]+)/?$` | PedidoLubrikcaViewSet | PedidoLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^pedidos\.(?P<format>[a-z0-9]+)/?$` | PedidoViewSet | Pedido | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^perfiles/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^perfiles/(?P<pk>[^/.]+)/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^perfiles/(?P<pk>[^/.]+)/qr/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^perfiles/(?P<pk>[^/.]+)/qr\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^perfiles/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^perfiles/mi-perfil/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^perfiles/mi-perfil/qr/$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^perfiles/mi-perfil/qr\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^perfiles/mi-perfil\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^perfiles\.(?P<format>[a-z0-9]+)/?$` | PerfilViewSet | Perfil | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/(?P<pk>[^/.]+)/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/(?P<pk>[^/.]+)/cerrar/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/(?P<pk>[^/.]+)/reabrir/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/(?P<pk>[^/.]+)/reabrir\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/cerrar-ejercicio/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/cerrar-ejercicio\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/cerrar/$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables/cerrar\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-contables\.(?P<format>[a-z0-9]+)/?$` | PeriodoContableViewSet | PeriodoContable | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-nomina/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-nomina/(?P<pk>[^/.]+)/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-nomina/(?P<pk>[^/.]+)/cerrar/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-nomina/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-nomina/abiertos/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-nomina/abiertos\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-nomina/activos/$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-nomina/activos\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^periodos-nomina\.(?P<format>[a-z0-9]+)/?$` | PeriodoNominaViewSet | PeriodoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos-documento/$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos-documento/(?P<pk>[^/.]+)/$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos-documento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos-documento\.(?P<format>[a-z0-9]+)/?$` | PermisoDocumentoViewSet | PermisoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos/(?P<pk>[^/.]+)/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos/(?P<pk>[^/.]+)/activar/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos/(?P<pk>[^/.]+)/desactivar/$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^permisos\.(?P<format>[a-z0-9]+)/?$` | PermisosViewSet | Permisos | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/(?P<pk>[^/.]+)/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/(?P<pk>[^/.]+)/activar/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/(?P<pk>[^/.]+)/desactivar/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/(?P<pk>[^/.]+)/reordenar-etapas/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/(?P<pk>[^/.]+)/reordenar-etapas\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/asegurar-predeterminado/$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines/asegurar-predeterminado\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^pipelines\.(?P<format>[a-z0-9]+)/?$` | PipelineViewSet | Pipeline | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plan-cuentas/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plan-cuentas/(?P<pk>[^/.]+)/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plan-cuentas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plan-cuentas/activos/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plan-cuentas/activos\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plan-cuentas/por_tipo/$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plan-cuentas/por_tipo\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plan-cuentas\.(?P<format>[a-z0-9]+)/?$` | PlanCuentasViewSet | PlanCuentas | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^planes/$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^planes/(?P<pk>[^/.]+)/$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^planes/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^planes\.(?P<format>[a-z0-9]+)/?$` | PlanViewSet | Plan | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas-maestro-cajas/$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)/$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)/sincronizar/$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)/sincronizar\.(?P<format>[a-z0-9]+)/?$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas-maestro-cajas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas-maestro-cajas\.(?P<format>[a-z0-9]+)/?$` | PlantillaMaestroCajasVirtualesViewSet | PlantillaMaestroCajasVirtuales | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas-migracion/$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas-migracion/(?P<pk>[^/.]+)/$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas-migracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas-migracion\.(?P<format>[a-z0-9]+)/?$` | PlantillaMigracionViewSet | PlantillaMigracion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas/$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas/(?P<pk>[^/.]+)/$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^plantillas\.(?P<format>[a-z0-9]+)/?$` | PlantillaCobranzaViewSet | PlantillaCobranza | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/(?P<pk>[^/.]+)/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/(?P<pk>[^/.]+)/activar/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/(?P<pk>[^/.]+)/desactivar/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/catalogo/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/catalogo\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/evaluar/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/evaluar\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/mi-matriz/$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso/mi-matriz\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^politicas-acceso\.(?P<format>[a-z0-9]+)/?$` | PoliticaAccesoRolViewSet | PoliticaAccesoRol | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^portal-conductor/mis-rutas/$` | PortalConductorViewSet | — | — | — | IsAuthenticated |
| `^portal-conductor/mis-rutas\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsAuthenticated |
| `^portal-conductor/paradas/(?P<parada_id>[^/.]+)/epod/$` | PortalConductorViewSet | — | — | — | IsAuthenticated |
| `^portal-conductor/paradas/(?P<parada_id>[^/.]+)/epod\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsAuthenticated |
| `^portal-conductor/paradas/(?P<parada_id>[^/.]+)/escanear-bulto/$` | PortalConductorViewSet | — | — | — | IsAuthenticated |
| `^portal-conductor/paradas/(?P<parada_id>[^/.]+)/escanear-bulto\.(?P<format>[a-z0-9]+)/?$` | PortalConductorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/cartera/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/cartera\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/catalogo/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/catalogo\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/checkin/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/checkin\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/cobros/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/cobros\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/metas-comisiones/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/metas-comisiones\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/pedidos/$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^portal-vendedor/pedidos\.(?P<format>[a-z0-9]+)/?$` | PortalVendedorViewSet | — | — | — | IsAuthenticated |
| `^precios-lista/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^precios-lista/(?P<pk>[^/.]+)/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^precios-lista/(?P<pk>[^/.]+)/activar/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^precios-lista/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^precios-lista/(?P<pk>[^/.]+)/desactivar/$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^precios-lista/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^precios-lista/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^precios-lista\.(?P<format>[a-z0-9]+)/?$` | PrecioListaLubrikcaViewSet | PrecioListaLubrikca | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^predicciones/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/evaluar/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/evaluar\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/responder/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})/responder\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/analizar-cobranza/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/analizar-cobranza\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/analizar-personalizacion/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/analizar-personalizacion\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/analizar-reorden/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/analizar-reorden\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/calificar-lead-connect/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/calificar-lead-connect\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/clasificar-gasto/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/clasificar-gasto\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/metricas-clasificador/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/metricas-clasificador\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/proponer-seguimiento-connect/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/proponer-seguimiento-connect\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/sugerencias-activas/$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones/sugerencias-activas\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^predicciones\.(?P<format>[a-z0-9]+)/?$` | PrediccionAgenteViewSet | PrediccionAgente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^prestamos-empleados/$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^prestamos-empleados/(?P<pk>[^/.]+)/$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^prestamos-empleados/(?P<pk>[^/.]+)/anular/$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^prestamos-empleados/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^prestamos-empleados/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^prestamos-empleados\.(?P<format>[a-z0-9]+)/?$` | PrestamoEmpleadoViewSet | PrestamoEmpleado | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-migracion/$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-migracion/(?P<pk>[^/.]+)/$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-migracion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-migracion\.(?P<format>[a-z0-9]+)/?$` | ProcesoMigracionViewSet | ProcesoMigracion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina-extrasalarial/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/aprobar/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/procesar/$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)/procesar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina-extrasalarial/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina-extrasalarial\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaExtrasalarialViewSet | ProcesoNominaExtrasalarial | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/anular/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/aprobar/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/ejecutar-pago/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/ejecutar-pago\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-banco/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-banco\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-parafiscal/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/exportar-parafiscal\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/pagar/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/procesar/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/procesar\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/resumen/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)/resumen\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/procesar-dual/$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina/procesar-dual\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^procesos-nomina\.(?P<format>[a-z0-9]+)/?$` | ProcesoNominaViewSet | ProcesoNomina | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^produccion-terminada/$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^produccion-terminada/(?P<pk>[^/.]+)/$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^produccion-terminada/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^produccion-terminada\.(?P<format>[a-z0-9]+)/?$` | ProduccionTerminadaViewSet | ProduccionTerminada | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^productos/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^productos/(?P<pk>[^/.]+)/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^productos/(?P<pk>[^/.]+)/kardex/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^productos/(?P<pk>[^/.]+)/kardex\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^productos/(?P<pk>[^/.]+)/semaforo-margen/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^productos/(?P<pk>[^/.]+)/semaforo-margen\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^productos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^productos/buscar-barcode/$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^productos/buscar-barcode\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^productos\.(?P<format>[a-z0-9]+)/?$` | ProductoViewSet | Producto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^promociones-primera-compra/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/activar/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/desactivar/$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^promociones-primera-compra/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^promociones-primera-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^promociones-primera-compra\.(?P<format>[a-z0-9]+)/?$` | PromocionPrimeraCompraViewSet | PromocionPrimeraCompra | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^propuestas-conciliacion/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)/decidir/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)/decidir\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion/aprobadas/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion/aprobadas\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion/bitacora/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion/bitacora\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion/generar/$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion/generar\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^propuestas-conciliacion\.(?P<format>[a-z0-9]+)/?$` | PropuestaConciliacionBancariaViewSet | PropuestaConciliacionBancaria | ✅ | ✅ | IsAuthenticated |
| `^proveedores/$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^proveedores/$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^proveedores/(?P<pk>[0-9a-fA-F-]{36})/$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^proveedores/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^proveedores/(?P<pk>[^/.]+)/$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^proveedores/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^proveedores/buscar-por-rif/$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^proveedores/buscar-por-rif\.(?P<format>[a-z0-9]+)/?$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^proveedores\.(?P<format>[a-z0-9]+)/?$` | ConectorProveedorViewSet | ConectorProveedor | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^proveedores\.(?P<format>[a-z0-9]+)/?$` | ProveedorViewSet | Proveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^proyectos/$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas |
| `^proyectos/(?P<pk>[0-9a-fA-F-]{36})/$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas |
| `^proyectos/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas |
| `^proyectos/mi-tablero/$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas |
| `^proyectos/mi-tablero\.(?P<format>[a-z0-9]+)/?$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas |
| `^proyectos\.(?P<format>[a-z0-9]+)/?$` | ProyectoViewSet | Proyecto | ✅ | ✅ | PermisoTareas |
| `^recepciones-mercancia/$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^recepciones-mercancia/(?P<pk>[^/.]+)/$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^recepciones-mercancia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^recepciones-mercancia/recepcionar/$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^recepciones-mercancia/recepcionar\.(?P<format>[a-z0-9]+)/?$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^recepciones-mercancia\.(?P<format>[a-z0-9]+)/?$` | RecepcionMercanciaViewSet | RecepcionMercancia | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^recepciones/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^recepciones/(?P<pk>[^/.]+)/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^recepciones/(?P<pk>[^/.]+)/escanear/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^recepciones/(?P<pk>[^/.]+)/escanear\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^recepciones/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm/$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^recepciones/(?P<pk>[^/.]+)/step/(?P<step_id>[^/.]+)/confirm\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^recepciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^recepciones\.(?P<format>[a-z0-9]+)/?$` | RecepcionViewSet | OperacionInventario | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^recurrentes/$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas |
| `^recurrentes/(?P<pk>[0-9a-fA-F-]{36})/$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas |
| `^recurrentes/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas |
| `^recurrentes/materializar/$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas |
| `^recurrentes/materializar\.(?P<format>[a-z0-9]+)/?$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas |
| `^recurrentes\.(?P<format>[a-z0-9]+)/?$` | PlantillaTareaRecurrenteViewSet | PlantillaTareaRecurrente | ✅ | ✅ | PermisoTareas |
| `^recursos/$` | RecursoActivacionViewSet | RecursoActivacion | ✅ | — | IsAdminOrReadOnly |
| `^recursos/(?P<pk>[^/.]+)/$` | RecursoActivacionViewSet | RecursoActivacion | ✅ | — | IsAdminOrReadOnly |
| `^recursos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RecursoActivacionViewSet | RecursoActivacion | ✅ | — | IsAdminOrReadOnly |
| `^recursos\.(?P<format>[a-z0-9]+)/?$` | RecursoActivacionViewSet | RecursoActivacion | ✅ | — | IsAdminOrReadOnly |
| `^reembolsos-gasto/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/anular/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/procesar_pago/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reembolsos-gasto/(?P<pk>[^/.]+)/procesar_pago\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reembolsos-gasto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reembolsos-gasto/pendientes_pago/$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reembolsos-gasto/pendientes_pago\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reembolsos-gasto\.(?P<format>[a-z0-9]+)/?$` | ReembolsoGastoViewSet | ReembolsoGasto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-aprobacion/$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-aprobacion/(?P<pk>[^/.]+)/$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-aprobacion\.(?P<format>[a-z0-9]+)/?$` | RegistroAprobacionViewSet | RegistroAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-asistencia/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-asistencia/(?P<pk>[^/.]+)/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-asistencia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-asistencia/hoy/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-asistencia/hoy\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-asistencia/marcar_asistencia/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-asistencia/marcar_asistencia\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-asistencia/por_empleado_fecha/$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-asistencia/por_empleado_fecha\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-asistencia\.(?P<format>[a-z0-9]+)/?$` | RegistroAsistenciaViewSet | RegistroAsistencia | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-operacion/$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-operacion/(?P<pk>[^/.]+)/$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-operacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^registros-operacion\.(?P<format>[a-z0-9]+)/?$` | RegistroOperacionViewSet | RegistroOperacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-precio-dinamico/$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-precio-dinamico/(?P<pk>[^/.]+)/$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-precio-dinamico/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-precio-dinamico/cotizar/$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-precio-dinamico/cotizar\.(?P<format>[a-z0-9]+)/?$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-precio-dinamico\.(?P<format>[a-z0-9]+)/?$` | ReglaPrecioDinamicoViewSet | ReglaPrecioDinamico | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-reabastecimiento/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)/generar-borrador/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)/generar-borrador\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-reabastecimiento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-reabastecimiento/evaluar/$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-reabastecimiento/evaluar\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-reabastecimiento\.(?P<format>[a-z0-9]+)/?$` | ReglaReabastecimientoViewSet | ReglaReabastecimiento | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^reglas-recurrencia/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/activar/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/desactivar/$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^reglas-recurrencia/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^reglas-recurrencia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^reglas-recurrencia\.(?P<format>[a-z0-9]+)/?$` | ReglaRecurrenciaViewSet | ReglaRecurrencia | ✅ | — | IsAuthenticated, HasGranularAccess |
| `^reportes/existencias/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated |
| `^reportes/existencias\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated |
| `^reportes/movimientos/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated |
| `^reportes/movimientos\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated |
| `^reportes/resumen-dual/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated |
| `^reportes/resumen-dual\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated |
| `^reportes/valoracion/$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated |
| `^reportes/valoracion\.(?P<format>[a-z0-9]+)/?$` | ReportesInventarioViewSet | — | — | — | IsAuthenticated |
| `^requisiciones-compra/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-compra/(?P<pk>[^/.]+)/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-compra/(?P<pk>[^/.]+)/confirmar-aprobacion/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-compra/(?P<pk>[^/.]+)/confirmar-aprobacion\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-compra/(?P<pk>[^/.]+)/enviar-aprobacion/$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-compra/(?P<pk>[^/.]+)/enviar-aprobacion\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-compra/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-compra\.(?P<format>[a-z0-9]+)/?$` | RequisicionCompraViewSet | RequisicionCompra | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-internas/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-internas/(?P<pk>[^/.]+)/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-internas/(?P<pk>[^/.]+)/aprobar/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-internas/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-internas/(?P<pk>[^/.]+)/cancelar/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-internas/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-internas/(?P<pk>[^/.]+)/despachar/$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-internas/(?P<pk>[^/.]+)/despachar\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-internas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^requisiciones-internas\.(?P<format>[a-z0-9]+)/?$` | RequisicionInternaViewSet | RequisicionInterna | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)/aprobar/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/generar_resumen_diario/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/generar_resumen_diario\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/pendientes_revision/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/pendientes_revision\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/reporte_mensual/$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario/reporte_mensual\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^resumenes-asistencia-diario\.(?P<format>[a-z0-9]+)/?$` | ResumenAsistenciaDiarioViewSet | ResumenAsistenciaDiario | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^retenciones-islr/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr/(?P<pk>[^/.]+)/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr/(?P<pk>[^/.]+)/anular/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr/(?P<pk>[^/.]+)/pdf/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr/emitir/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr/emitir\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr/exportar-xml/$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr/exportar-xml\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-islr\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionISLRViewSet | ComprobanteRetencionISLR | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/(?P<pk>[^/.]+)/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/(?P<pk>[^/.]+)/anular/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/(?P<pk>[^/.]+)/pdf/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/(?P<pk>[^/.]+)/pdf\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/emitir/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/emitir\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/exportar-txt/$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva/exportar-txt\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^retenciones-iva\.(?P<format>[a-z0-9]+)/?$` | ComprobanteRetencionIVAViewSet | ComprobanteRetencionIVA | ✅ | ✅ | IsAuthenticated |
| `^roles/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/activar/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/aplicar-plantilla/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/aplicar-plantilla\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/asignar-permisos/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/asignar-permisos\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/desactivar/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/matriz-acceso/$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)/matriz-acceso\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^roles\.(?P<format>[a-z0-9]+)/?$` | RolesViewSet | Roles | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas-produccion-detalle/$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas-produccion-detalle/(?P<pk>[^/.]+)/$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas-produccion-detalle/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas-produccion-detalle\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionDetalleViewSet | RutaProduccionDetalle | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas-produccion/$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas-produccion/(?P<pk>[^/.]+)/$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas-produccion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas-produccion\.(?P<format>[a-z0-9]+)/?$` | RutaProduccionViewSet | RutaProduccion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/cancelar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/cerrar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/emitir-guia-seniat/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/emitir-guia-seniat\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/iniciar/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/iniciar\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/solicitar-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/solicitar-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/tracking-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)/tracking-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/cotizar-delivery/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/cotizar-delivery\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/optimizar-vrp/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/optimizar-vrp\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/torre-control/$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas/torre-control\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^rutas\.(?P<format>[a-z0-9]+)/?$` | RutaDespachoViewSet | RutaDespacho | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^secciones/$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas |
| `^secciones/(?P<pk>[0-9a-fA-F-]{36})/$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas |
| `^secciones/(?P<pk>[0-9a-fA-F-]{36})\.(?P<format>[a-z0-9]+)/?$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas |
| `^secciones\.(?P<format>[a-z0-9]+)/?$` | SeccionProyectoViewSet | SeccionProyecto | ✅ | ✅ | PermisoTareas |
| `^seriales-producto/$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^seriales-producto/(?P<pk>[^/.]+)/$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^seriales-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^seriales-producto\.(?P<format>[a-z0-9]+)/?$` | SerialProductoViewSet | SerialProducto | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-caja/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-caja/(?P<pk>[^/.]+)/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-caja/(?P<pk>[^/.]+)/cerrar/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-caja/(?P<pk>[^/.]+)/cerrar\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-caja/(?P<pk>[^/.]+)/movimiento/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-caja/(?P<pk>[^/.]+)/movimiento\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-caja/(?P<pk>[^/.]+)/transferir-entre-cajas/$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-caja/(?P<pk>[^/.]+)/transferir-entre-cajas\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-caja/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-caja\.(?P<format>[a-z0-9]+)/?$` | SesionCajaFisicaViewSet | SesionCajaFisica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-datafono/$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-datafono/(?P<pk>[^/.]+)/$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^sesiones-datafono\.(?P<format>[a-z0-9]+)/?$` | SesionDatafonoViewSet | SesionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-aprobacion/$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)/$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)/decidir/$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)/decidir\.(?P<format>[a-z0-9]+)/?$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-aprobacion\.(?P<format>[a-z0-9]+)/?$` | SolicitudAprobacionViewSet | SolicitudAprobacion | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-cotizacion/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)/comparar-ofertas/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)/comparar-ofertas\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-cotizacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-cotizacion/desde-requisiciones/$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-cotizacion/desde-requisiciones\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^solicitudes-cotizacion\.(?P<format>[a-z0-9]+)/?$` | SolicitudCotizacionViewSet | SolicitudCotizacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-actual/$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-actual/(?P<pk>[^/.]+)/$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-actual/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-actual\.(?P<format>[a-z0-9]+)/?$` | StockActualViewSet | StockActual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-consignacion-cliente/$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-consignacion-cliente/(?P<pk>[^/.]+)/$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-consignacion-cliente/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-consignacion-cliente\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionClienteViewSet | StockConsignacionCliente | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-consignacion-proveedor/$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-consignacion-proveedor/(?P<pk>[^/.]+)/$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-consignacion-proveedor/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-consignacion-proveedor\.(?P<format>[a-z0-9]+)/?$` | StockConsignacionProveedorViewSet | StockConsignacionProveedor | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-ubicaciones/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-ubicaciones/(?P<pk>[^/.]+)/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-ubicaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-ubicaciones/reservar/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-ubicaciones/reservar\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-ubicaciones/transferir/$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-ubicaciones/transferir\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^stock-ubicaciones\.(?P<format>[a-z0-9]+)/?$` | StockUbicacionViewSet | StockUbicacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sucursales/$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sucursales/(?P<pk>[^/.]+)/$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sucursales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^sucursales\.(?P<format>[a-z0-9]+)/?$` | SucursalViewSet | Sucursal | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^suscripciones/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^suscripciones/(?P<pk>[^/.]+)/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^suscripciones/(?P<pk>[^/.]+)/cancelar/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^suscripciones/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^suscripciones/(?P<pk>[^/.]+)/suspender/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^suscripciones/(?P<pk>[^/.]+)/suspender\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^suscripciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^suscripciones/activa/$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^suscripciones/activa\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^suscripciones\.(?P<format>[a-z0-9]+)/?$` | SuscripcionViewSet | Suscripcion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarifas-flete/$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarifas-flete/(?P<pk>[^/.]+)/$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarifas-flete/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarifas-flete\.(?P<format>[a-z0-9]+)/?$` | TarifaFleteViewSet | TarifaFlete | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/activar/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/asignar/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/asignar\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/desactivar/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/marcar-perdida/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/marcar-perdida\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/qr/$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)/qr\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tarjetas\.(?P<format>[a-z0-9]+)/?$` | TarjetaViewSet | Tarjeta | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tasas-cambio/$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tasas-cambio/(?P<pk>[^/.]+)/$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tasas-cambio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tasas-cambio\.(?P<format>[a-z0-9]+)/?$` | TasaCambioViewSet | TasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tasas-iva/$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tasas-iva/(?P<pk>[^/.]+)/$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tasas-iva/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tasas-iva/calcular/$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tasas-iva/calcular\.(?P<format>[a-z0-9]+)/?$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tasas-iva\.(?P<format>[a-z0-9]+)/?$` | TasaIVAEmpresaViewSet | TasaIVAEmpresa | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/(?P<pk>[^/.]+)/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/(?P<pk>[^/.]+)/asignar_agente/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/(?P<pk>[^/.]+)/asignar_agente\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/(?P<pk>[^/.]+)/cambiar_estado/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/(?P<pk>[^/.]+)/cambiar_estado\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/(?P<pk>[^/.]+)/escalar/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/(?P<pk>[^/.]+)/escalar\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/(?P<pk>[^/.]+)/vincular-rma/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/(?P<pk>[^/.]+)/vincular-rma\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/abiertos/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/abiertos\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/dashboard/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/dashboard\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/evaluar-sla/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/evaluar-sla\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/por_prioridad/$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte/por_prioridad\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tickets-soporte\.(?P<format>[a-z0-9]+)/?$` | TicketSoporteViewSet | TicketSoporte | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-aprobacion/$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-aprobacion/(?P<pk>[^/.]+)/$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-aprobacion/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-aprobacion\.(?P<format>[a-z0-9]+)/?$` | TipoAprobacionViewSet | TipoAprobacion | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-documento/$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-documento/(?P<pk>[^/.]+)/$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-documento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-documento\.(?P<format>[a-z0-9]+)/?$` | TipoDocumentoViewSet | TipoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-licencia/$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-licencia/(?P<pk>[^/.]+)/$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-licencia/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-licencia\.(?P<format>[a-z0-9]+)/?$` | TipoLicenciaViewSet | TipoLicencia | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-tasa-cambio/$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-tasa-cambio/(?P<pk>[^/.]+)/$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-tasa-cambio/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^tipos-tasa-cambio\.(?P<format>[a-z0-9]+)/?$` | TipoTasaCambioViewSet | TipoTasaCambio | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^transacciones-datafono/$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^transacciones-datafono/(?P<pk>[^/.]+)/$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^transacciones-datafono/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^transacciones-datafono\.(?P<format>[a-z0-9]+)/?$` | TransaccionDatafonoViewSet | TransaccionDatafono | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^transacciones-financieras/$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^transacciones-financieras/(?P<pk>[^/.]+)/$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^transacciones-financieras/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^transacciones-financieras\.(?P<format>[a-z0-9]+)/?$` | TransaccionFinancieraViewSet | TransaccionFinanciera | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^transferencias-transito/$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated |
| `^transferencias-transito/(?P<pk>[^/.]+)/$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated |
| `^transferencias-transito/(?P<pk>[^/.]+)/cancelar/$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated |
| `^transferencias-transito/(?P<pk>[^/.]+)/cancelar\.(?P<format>[a-z0-9]+)/?$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated |
| `^transferencias-transito/(?P<pk>[^/.]+)/recibir/$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated |
| `^transferencias-transito/(?P<pk>[^/.]+)/recibir\.(?P<format>[a-z0-9]+)/?$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated |
| `^transferencias-transito/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated |
| `^transferencias-transito/despachar/$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated |
| `^transferencias-transito/despachar\.(?P<format>[a-z0-9]+)/?$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated |
| `^transferencias-transito\.(?P<format>[a-z0-9]+)/?$` | TransferenciaTransitoViewSet | TransferenciaTransito | ✅ | ✅ | IsAuthenticated |
| `^ubicaciones-almacen/$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ubicaciones-almacen/(?P<pk>[^/.]+)/$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ubicaciones-almacen/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ubicaciones-almacen\.(?P<format>[a-z0-9]+)/?$` | UbicacionAlmacenViewSet | UbicacionAlmacen | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades-medida/$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades-medida/(?P<pk>[^/.]+)/$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades-medida/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades-medida\.(?P<format>[a-z0-9]+)/?$` | UnidadMedidaViewSet | UnidadMedida | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/activar/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/asignar-conductor/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/asignar-conductor\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/desactivar/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/registrar-odometro/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/registrar-odometro\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/tco/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)/tco\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/tco-resumen/$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades/tco-resumen\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^unidades\.(?P<format>[a-z0-9]+)/?$` | UnidadFlotaViewSet | UnidadFlota | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuario-roles/$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuario-roles/(?P<pk>[^/.]+)/$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuario-roles/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuario-roles\.(?P<format>[a-z0-9]+)/?$` | UsuarioRolesViewSet | UsuarioRoles | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuarios/$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots |
| `^usuarios/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuarios/(?P<pk>[^/.]+)/$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots |
| `^usuarios/(?P<pk>[^/.]+)/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuarios/(?P<pk>[^/.]+)/activar/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuarios/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuarios/(?P<pk>[^/.]+)/desactivar/$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuarios/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots |
| `^usuarios/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^usuarios\.(?P<format>[a-z0-9]+)/?$` | BotUsuarioViewSet | BotUsuario | ✅ | ✅ | PuedePanelBots |
| `^usuarios\.(?P<format>[a-z0-9]+)/?$` | UsuariosViewSet | Usuarios | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^vacaciones-individuales/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/anular/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/anular\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/aprobar/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/aprobar\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/pagar/$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vacaciones-individuales/(?P<pk>[^/.]+)/pagar\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vacaciones-individuales/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vacaciones-individuales\.(?P<format>[a-z0-9]+)/?$` | VacacionIndividualViewSet | VacacionIndividual | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^variantes-producto/$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^variantes-producto/(?P<pk>[^/.]+)/$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^variantes-producto/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^variantes-producto\.(?P<format>[a-z0-9]+)/?$` | VarianteProductoViewSet | VarianteProducto | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^vehiculos/$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vehiculos/(?P<pk>[^/.]+)/$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vehiculos/(?P<pk>[^/.]+)/actualizar-gps/$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vehiculos/(?P<pk>[^/.]+)/actualizar-gps\.(?P<format>[a-z0-9]+)/?$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vehiculos/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vehiculos\.(?P<format>[a-z0-9]+)/?$` | VehiculoViewSet | Vehiculo | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ventas-fraccionadas/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)/confirmar/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)/confirmar\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ventas-fraccionadas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ventas-fraccionadas/resumen/$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ventas-fraccionadas/resumen\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^ventas-fraccionadas\.(?P<format>[a-z0-9]+)/?$` | VentaFraccionadaViewSet | VentaFraccionada | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^vinculaciones/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated |
| `^vinculaciones/(?P<pk>[^/.]+)/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated |
| `^vinculaciones/(?P<pk>[^/.]+)/activar/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated |
| `^vinculaciones/(?P<pk>[^/.]+)/activar\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated |
| `^vinculaciones/(?P<pk>[^/.]+)/desactivar/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated |
| `^vinculaciones/(?P<pk>[^/.]+)/desactivar\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated |
| `^vinculaciones/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated |
| `^vinculaciones/registrar/$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated |
| `^vinculaciones/registrar\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated |
| `^vinculaciones\.(?P<format>[a-z0-9]+)/?$` | VinculacionViewSet | Vinculacion | ✅ | ✅ | IsAuthenticated |
| `^vinculos-documento/$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^vinculos-documento/(?P<pk>[^/.]+)/$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^vinculos-documento/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^vinculos-documento\.(?P<format>[a-z0-9]+)/?$` | VinculoDocumentoViewSet | VinculoDocumento | — | ✅ | IsAuthenticated, HasGranularAccess |
| `^zonas-logisticas/$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^zonas-logisticas/(?P<pk>[^/.]+)/$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^zonas-logisticas/(?P<pk>[^/.]+)\.(?P<format>[a-z0-9]+)/?$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `^zonas-logisticas\.(?P<format>[a-z0-9]+)/?$` | ZonaLogisticaViewSet | ZonaLogistica | ✅ | ✅ | IsAuthenticated, HasGranularAccess |
| `agente/` | CobranzaAgenteView | — | — | — | IsAuthenticated |
| `analiticas/` | ConnectAnaliticasView | — | — | — | IsAuthenticated |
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
| `bitacora/` | BotBitacoraView | — | — | — | PuedePanelBots |
| `calcular-igtf-itf/` | CalcularIGTFITFView | — | — | — | IsAuthenticated |
| `cartera/dashboard/` | CarteraDashboardView | — | — | — | IsAuthenticated |
| `chat/` | AsistenteChatView | — | — | — | IsAuthenticated |
| `configuracion/` | ConfiguracionSeguimientoView | — | — | — | PermisoTareas |
| `contactos/<uuid:id_contacto>/estado-conciliacion/` | EstadoConciliacionContactoView | — | — | — | IsAuthenticated |
| `dashboard/kpis/` | dashboard_kpis_view | — | — | — | IsAuthenticated |
| `dashboard/stats/` | dashboard_stats_view | — | — | — | IsAuthenticated |
| `destinos/` | BotDestinosView | — | — | — | PuedePanelBots |
| `dispositivos/accion/` | dispositivo_accion_view | — | — | — | IsAuthenticated |
| `equivalencias-trimonetarias/` | EquivalenciasTrimonetariasView | — | — | — | IsAuthenticated |
| `estado/` | EstadoLocalizacionView | — | — | — | IsAuthenticated |
| `heartbeat/` | BotHeartbeatView | — | — | — | PuedeEnviarLatido |
| `libro-compras-pdf/` | LibroComprasPDFView | — | — | — | IsAuthenticated |
| `libro-compras/` | LibroComprasView | — | — | — | IsAuthenticated |
| `libro-inventario-art177/` | LibroInventarioArt177View | — | — | — | IsAuthenticated |
| `libro-maestro-caja/` | LibroMaestroCajaView | — | — | — | IsAuthenticated |
| `libro-ventas-pdf/` | LibroVentasPDFView | — | — | — | IsAuthenticated |
| `libro-ventas/` | LibroVentasView | — | — | — | IsAuthenticated |
| `periodos-fiscales/` | PeriodoFiscalView | — | — | — | IsAuthenticated |
| `periodos-fiscales/<int:año>/<int:mes>/cerrar/` | CerrarPeriodoFiscalView | — | — | — | IsAuthenticated |
| `portal-cliente/auth/solicitar-otp/` | SolicitarOTPPortalView | — | — | — | AllowAny |
| `portal-cliente/auth/verificar-otp/` | VerificarOTPPortalView | — | — | — | AllowAny |
| `portal-cliente/pagos/` | PortalClientePagosView | — | — | — | IsPortalClienteAuthenticated |
| `portal-cliente/pedidos/` | PortalClientePedidosView | — | — | — | IsPortalClienteAuthenticated |
| `portal-cliente/resumen/` | PortalClienteResumenView | — | — | — | IsPortalClienteAuthenticated |
| `portal-cliente/tracking/` | PortalClienteTrackingView | — | — | — | IsPortalClienteAuthenticated |
| `pos/cobrar/` | PosCobrarView | — | — | — | IsAuthenticated, HasGranularAccess |
| `pull/` | SyncPullView | — | — | — | IsAuthenticated |
| `push/` | SyncPushView | — | — | — | IsAuthenticated |
| `push/ventas/` | SyncPushVentasView | — | — | — | IsAuthenticated |
| `reportes/balance-comprobacion/` | ReporteBalanceComprobacionView | — | — | — | IsAuthenticated |
| `reportes/balance-general/` | ReporteBalanceGeneralView | — | — | — | IsAuthenticated |
| `reportes/estado-resultados/` | ReporteEstadoResultadosView | — | — | — | IsAuthenticated |
| `reportes/flujo-efectivo/` | ReporteFlujoEfectivoView | — | — | — | IsAuthenticated |
| `reportes/libro-diario/` | ReporteLibroDiarioView | — | — | — | IsAuthenticated |
| `reportes/libro-mayor-auxiliar/` | ReporteLibroMayorAuxiliarView | — | — | — | IsAuthenticated |
| `resumen/` | ResumenEjecutivoTareasView | — | — | — | PermisoTareas |
| `revaluacion-nic21/` | RevaluacionNIC21View | — | — | — | IsAuthenticated, HasGranularAccess |
| `seguimiento/ejecutar/` | EjecutarSeguimientoView | — | — | — | PermisoTareas |
| `signup/` | SignupView | — | — | — | AllowAny |
| `simulador-liquidacion/` | SimuladorLiquidacionLOTTTView | — | — | — | IsAuthenticated |
| `status/` | IntegrationHubStatusView | — | — | — | IsAuthenticated |
| `tasa-oficial-bcv/` | TasaCambioOficialBCVView | — | — | — | IsAuthenticated |
| `tracking/<uuid:token>/` | TrackingPublicoParadaView | — | — | — | AllowAny |
| `usuario_roles/` | usuario_roles_view | — | — | — | IsAuthenticated |
| `usuarios/change_password/` | change_password_view | — | — | — | IsAuthenticated |
| `usuarios/me/` | me_view | — | — | — | IsAuthenticated |
| `validar-cuenta-ve/` | ValidarCuentaVeView | — | — | — | IsAuthenticated |
| `validar-referencia/` | ValidarReferenciaView | — | — | — | IsAuthenticated |

_Total ViewSets: 337_
