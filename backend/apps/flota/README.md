# App `flota`

Micro-app desacoplada de Flota Patrimonial (Plan 10 · PR-10.11): administración de vehículos y maquinaria, odómetro, combustible, mantenimientos preventivos/correctivos, repuestos, vencimientos documentales, asignación de conductores y cálculo de TCO (Costo Total de Propiedad). Opera en modo standalone o integrada con `despacho`, `gastos`, `inventario` y `rrhh`.

**Prefijo API:** `/api/flota/`

## Modelos

| Modelo | Descripción |
|---|---|
| `UnidadFlota` | Activo patrimonial (placa, código, tipo, combustible, rendimiento esperado, vínculos opcionales a `despacho.Vehiculo`, `contabilidad.CentroCosto` y `rrhh.Empleado`). |
| `LecturaOdometro` | Lecturas cronológicas de kilometraje por unidad. |
| `CargaCombustible` | Cargas de combustible con cálculo de rendimiento km/L y alertas de desviación. |
| `MantenimientoVehiculo` | Órdenes de mantenimiento y `DetalleRepuestoMantenimiento` (consumo de repuestos). |
| `DocumentoVehiculo` | Pólizas, permisos, revisiones con fecha de vencimiento y alertas. |
| `HistorialAsignacionConductor` | Bitácora de asignación de conductores por unidad. |

## Servicios, Celery, MCP y dependencias

- **Servicios (`services.py`):** cálculo de TCO por unidad/resumen, registro de odómetro/cargas, ciclo de mantenimiento (`iniciar`, `completar`, `consumir_repuestos`, `cancelar`) con integración opcional a `gastos` e `inventario`.
- **Celery (`tasks.py`):** `flota.verificar_vencimientos_documentos_todos`.
- **MCP (`mcp.py`):** `flota_get_unidades`, `flota_get_tco_resumen`, `flota_get_alertas` (`flota:read`); `flota_registrar_odometro` (`flota:write`).
- **Dependencias:** `core`, `finanzas` (`Moneda`), `gastos`, `inventario`, `despacho`, `contabilidad`, `rrhh`.

## Endpoints

Recursos REST (vía router): `unidades/`, `lecturas-odometro/`, `cargas-combustible/`, `mantenimientos/`, `documentos/`, `asignaciones/`.

Acciones destacadas: `GET unidades/{id}/tco/`, `GET unidades/tco-resumen/`, `POST unidades/{id}/registrar-odometro/`, `POST unidades/{id}/asignar-conductor/`, `POST mantenimientos/{id}/{iniciar,completar,consumir-repuestos,cancelar}/`, `POST documentos/evaluar-vencimientos/`.
