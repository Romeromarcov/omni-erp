# App `localizacion`

Framework base de localización de dos capas (ADR-007 + Plan 11 Ola 5): mantiene el núcleo del ERP agnóstico de país mediante puertos abstractos (`ports.py`), un registro por código ISO (`registry.py`) y resolutores `NoOp` cuando un país o capa está desactivada.

**Prefijo API:** `/api/localizacion/`

## Arquitectura de puertos (`ports.py`)

- **Capa regulatoria / legal (`localizacion_legal_activa`):** `MotorImpuestos`, `GeneradorDocumentoLegal`, `CalculadoraNomina` (con `PerfilReglasNomina`), `LibroLegal` y `ValidadorFiscal`.
- **Capa dinámica de mercado (`localizacion_mercado_activa`):** `ProveedorTasas` y `MetodosPagoLocales`.
- **Plan de cuentas genérico (`planes_cuentas.py`):** `PLAN_CUENTAS_IFRS_GENERICO` y `DIARIOS_IFRS_GENERICO` para empresas internacionales (`GEN`/`CO`/`MX`/`ES`/`US`).
- **Validadores fiscales (`validadores.py`):** `ValidadorFiscalVE`, `ValidadorFiscalCO`, `ValidadorFiscalMX`, `ValidadorFiscalES`, `ValidadorFiscalUS` y `ValidadorFiscalNoOp` (`GEN`).

## Servicios, MCP y dependencias

- **Servicios (`services.py`, `registry.py`):** `get_localizacion(empresa)` resuelve los 7 puertos según `Empresa.pais_codigo_iso` (normalizando aliases alpha-3 como `VEN`→`VE`, `COL`→`CO`, `GENERIC`→`GEN`); `resumen_localizacion(empresa)` expone el estado consolidado.
- **MCP (`mcp.py`):** `localizacion_estado_empresa` (`localizacion:read`).
- **Dependencias:** `core` (`Empresa`), adaptadores enchufables como `apps.localizacion_ve`.

## Endpoints

| Ruta | Descripción |
|---|---|
| `GET /api/localizacion/estado/` | Estado activo de localización, país normalizado, capas y adaptadores resueltos por empresa (`?empresa_id=`). |
