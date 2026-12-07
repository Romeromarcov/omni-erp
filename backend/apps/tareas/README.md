# App `tareas`

Gestión operativa, proyectos tipo tablero Kanban, plantillas recurrentes, minutas de reunión asistidas por IA, dependencias, comentarios y motor de seguimiento/alertas escaladas (ADR-015).

**Prefijo API:** `/api/tareas/`

## Modelos

| Modelo | Descripción |
|---|---|
| `AreaOperativa` / `MiembroAreaOperativa` | Equipos operativos por empresa (enlazables a `core.Departamento`) y membresías. |
| `Proyecto` / `SeccionProyecto` | Tableros y columnas/secciones Kanban con vista predeterminada. |
| `Tarea` / `DependenciaTarea` / `ComentarioTarea` | Ítems operativos (`EstadoTarea`, `PrioridadTarea`), bloqueos entre tareas y comentarios. |
| `PlantillaTareaRecurrente` | Definición periódica (`Frecuencia`) para generación automática de tareas. |
| `MinutaReunion` | Minutas con extracción de acciones vía IA y confirmación atómica a tareas. |
| `ConfiguracionSeguimientoTareas` / `RegistroAlertaTarea` | Reglas de recordatorios/escalación y log de alertas enviadas. |

## Servicios, Celery, MCP y dependencias

- **Servicios (`services/`):** máquina de estados de tareas, materialización de recurrencias, generación y confirmación de minutas IA, cálculo de resumen ejecutivo y ciclo de escalación.
- **Celery (`tasks.py`):** `tareas.ejecutar_ciclo_empresa`, `tareas.ejecutar_ciclo_todos`.
- **MCP (`mcp.py`):** `tareas_listar`, `tareas_resumen_equipo` (`tareas:read`); `tareas_crear`, `tareas_cambiar_estado`, `tareas_crear_minuta_borrador`, `tareas_confirmar_minuta` (`tareas:write`).
- **Dependencias:** `core` (`Empresa`, `Departamento`, `Usuarios`, `llm_gateway`), `notificaciones`.

## Endpoints

Recursos REST (vía router): `areas/`, `proyectos/`, `secciones/`, `items/`, `recurrentes/`, `minutas/`, `alertas/`.

| Ruta | Descripción |
|---|---|
| `GET/PATCH configuracion/` | Configuración de seguimiento y escalación por empresa. |
| `GET resumen/` | Resumen ejecutivo de tareas del equipo. |
| `POST seguimiento/ejecutar/` | Ejecuta manualmente el ciclo de alertas/recurrencias. |
| `POST items/{id}/cambiar-estado/` · `mover/` · `comentarios/` · `dependencias/` | Flujo Kanban y colaboración. |
| `POST minutas/{id}/confirmar/` · `POST recurrentes/materializar/` | Conversión de minutas a tareas y materialización manual de recurrentes pendientes. |
