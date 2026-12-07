# App `activaciones`

Administración de eventos de activación en puntos de venta: calendarios, recursos con capacidad simultánea limitada (promotoras, igloos, etc.) y sincronización opcional con Google Calendar.

**Prefijo API:** `/api/activaciones/`

## Modelos

| Modelo | Descripción |
|---|---|
| `CalendarioActivacion` | Calendario por empresa con zona horaria y `google_calendar_id` opcional. |
| `RecursoActivacion` | Recurso limitado de un calendario (`codigo`, `nombre`, `capacidad`). |
| `EventoActivacion` | Evento en punto de venta (`PROGRAMADO` / `REALIZADO` / `CANCELADO`), origen (`WEB` / `BOT`), horario y `google_event_id`. |
| `UsoRecursoEvento` | Cantidad de cada `RecursoActivacion` consumida por un evento. |

## Servicios, tareas y dependencias

- **Servicios (`services.py`):** `disponibilidad()` calcula el pico de uso simultáneo en eventos solapados; `verificar_capacidad()` valida cupo antes de confirmar un evento y lanza `CapacidadExcedida`.
- **Google Calendar (`google_calendar.py` + `tasks.py`):** tarea Celery `activaciones.sincronizar_google` para alta/actualización/cancelación de eventos.
- **Dependencias:** `core` (`Empresa`, `Usuarios`), `crm` (`Cliente`), `bots_ingest` (ingesta de eventos desde bots).

## Endpoints

Recursos REST (vía router): `calendarios/`, `recursos/`, `eventos/`.

| Ruta | Descripción |
|---|---|
| `GET calendarios/{id}/disponibilidad/` | Consulta disponibilidad de recursos en un rango horario. |
| `POST eventos/` | Crea evento validando capacidad concurrente. |
| `POST eventos/{id}/cancelar/` | Cancela evento y encola sincronización en Google Calendar. |
