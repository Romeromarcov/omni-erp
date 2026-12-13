# App `academia`

Micro-app desacoplada de capacitación interactiva y certificación operativa por rol in-app (**Academia Omni 360**, Plan 12 · Ola E): rutas conscientes de `Empresa.modulos_activos` y del rol del usuario (*Esencial Omni*, *Cajero POS*, *Vendedor CRM*, *Almacén y Despacho TMS*, *Cobranza y Tesorería*, *Contador Fiscal VE*), simuladores sandbox 100 % en memoria sin ensuciar la base de datos real, misiones prácticas reales Día 1 verificadas por ORM bajo RLS, examen final anti-trampa calificado exclusivamente en servidor, emisión de certificado oficial en PDF ReportLab, política opcional `exigir_certificacion_pos` antes de abrir sesión de caja POS y tablero gerencial de progreso del equipo.

**Prefijo API:** `/api/academia/`

## Modelos (`TenantModel` + PostgreSQL RLS `FORCE ROW LEVEL SECURITY`)

| Modelo | Descripción |
|---|---|
| `ConfiguracionAcademiaEmpresa` | Política por empresa (`umbral_aprobacion_examen` `70..100`, `exigir_certificacion_pos`, `habilitar_misiones_reales`, `activo`). |
| `ProgresoRutaAcademia` | Progreso consolidado por `(id_empresa, usuario, codigo_ruta)`: lecciones, simuladores, misiones, `porcentaje_avance`, `puntos_xp`, `puntaje_mejor_examen` y certificado emitido (`ACAD-...`). |
| `MisionPracticaUsuario` | Misiones prácticas reales por `(id_empresa, usuario, codigo_mision)` con ventana `iniciada_en` → verificación ORM en servidor y `evidencia_json` sin datos sensibles. |
| `SesionExamenAcademia` | Sesión de examen final anti-trampa con preguntas barajadas enviadas al cliente sin respuestas y `clave_respuestas_servidor_json` resguardada exclusivamente en servidor. |

## Catálogo, Servicios, PDF, MCP y dependencias

- **Catálogo (`catalogo_rutas.py`):** 6 rutas oficiales (`ESENCIAL_OMNI`, `CAJERO_POS`, `VENDEDOR_CRM`, `ALMACEN_DESPACHO`, `COBRANZA_TESORERIA`, `CONTADOR_FISCAL_VE`), cada una con `modulo_asociado`, lecciones paso a paso, ejercicios de simulador sandbox, misiones reales verificables y banco de `>= 8` preguntas de evaluación final.
- **Servicios (`services.py`):** cálculo de progreso/XP, validación de ejercicios sandbox, verificación ORM de misiones bajo `rls_tenant_context`, motor anti-trampa de examen final, tablero gerencial y `verificar_certificacion_pos_requerida` integrado en `SesionCajaFisica.abrir_sesion`.
- **PDF (`pdf_certificado.py`):** diploma oficial ReportLab con membrete corporativo (`construir_membrete_pdf`), QR/código verificable `ACAD-...` y `_safe_filename` en `Content-Disposition`.
- **MCP (`mcp.py`):** `academia_mi_progreso` y `academia_resumen_equipo` (`academia:read`) bajo `_ctx` (`mcp_tenant_context`).
- **Dependencias:** `core`, `finanzas` (hook opcional en apertura de sesión de caja POS), consultas ORM de lectura para verificación de misiones (`core`, `crm`, `ventas`, `inventario`, `tareas`, `personalizacion`, `fiscal`, `despacho`).

## Endpoints

- `GET /api/academia/catalogo/` — Rutas disponibles/recomendadas según `modulos_activos` y rol + progreso del usuario.
- `POST /api/academia/progreso/completar-leccion/` — Registra lección completada y recalcula avance/XP.
- `POST /api/academia/progreso/completar-simulador/` — Valida ejercicio sandbox en servidor y registra avance/XP.
- `POST /api/academia/misiones/iniciar/` y `POST /api/academia/misiones/verificar/` — Inicia y verifica misiones reales en ORM desde `iniciada_en`.
- `POST /api/academia/examenes/iniciar/` y `POST /api/academia/examenes/{id}/responder/` — Examen final anti-trampa calificado en servidor y emisión automática de certificado al alcanzar el umbral.
- `GET /api/academia/certificados/{codigo_ruta}/pdf/` — Descarga del Certificado Oficial PDF ReportLab del usuario autenticado.
- `GET /api/academia/equipo/tablero/` — KPIs de adopción, leaderboard XP y matriz usuario × ruta (restringido por RBAC gerencial/admin).
- `GET|POST|PATCH /api/academia/configuracion/` — Gestión de `ConfiguracionAcademiaEmpresa` (lectura para miembros de la empresa; escritura restringida a administradores/supervisores de Academia).
