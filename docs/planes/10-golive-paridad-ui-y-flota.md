# Plan 10 — Go-Live Día 1, Paridad Total UI/Backend, Onboarding IA Modular y Flota Patrimonial

> **Estado:** ✅ **COMPLETADO (100 % en `develop`, 2026-12-02)** — 12/12 PRs (`PR-10.1` `#353` – `PR-10.11` `#363` + `PR-10.12`) ejecutados, auditados (`VEREDICTO: APROBADO`) y verificados con CI + Railway 100 % verde.  
> **Principios arquitectónicos aprobados por el owner:**
> 1. **Muchas micro-apps, un solo sistema (`modulos_activos`):** cualquier empresa puede operar desde una sola micro-app integrada a un ERP externo (ej. solo Cobranza, solo Flota y Gastos, solo POS) e ir activando módulos de Omni ERP gradualmente.
> 2. **Flota Patrimonial como micro-app independiente (`apps/flota`):** módulo desacoplado enlazable a `despacho` o usable de forma autónoma con ERP externo (combustible, odómetro, mantenimiento preventivo/correctivo, pólizas/permisos, historial de choferes, TCO).
> 3. **Onboarding Día 1 asistido por IA:** inicialización operativa idempotente (`Plan de Cuentas VEN-NIF`, diarios `FISCAL`/`GERENCIAL`, ~27 mapeos contables, monedas `USD`/`VES`/`USDT`, tasas IVA, sucursal, almacén, caja y períodos) guiada mediante chat conversacional con IA (`llm_gateway` + fallback determinístico).
> 4. **Secuencia de entrega:** ejecutar y parametrizar el Plan 10 completo en `develop` (PRs `10.1`–`10.12` con DoD completo, revisor independiente `APROBADO` y CI 100 % verde) antes de promover a `main`.

---

## Fase 1 — Bloqueadores de Go-Live Día 1 (PR-10.1 a PR-10.5)

| PR | Rama | Objetivo principal | Criterio de cierre |
|---|---|---|---|
| **PR-10.1** | `feat/plan10-onboarding-ia-y-modulos-dia1` | Onboarding Automático Día 1 + Chat IA (`llm_gateway` + fallback determinístico) + activación granular `Empresa.modulos_activos` y filtrado modular de sidebar (`Sidebar.tsx` / `navigation.tsx`). | Empresa nueva queda operativa en 1 clic/chat sin bloqueos `R-CODE-11`; UI `/onboarding` + tests BE/FE + `diff-cover ≥ 95 %`. |
| **PR-10.2** | `fix/plan10-ventas-ui-y-pos-online` | Reparar flujo web Ventas y POS online: acciones `convertir-pedido`, `devoluciones-venta/procesar`, `NC/aplicar`, detalles writable en NV/Factura, fix `:id_nota_venta`/`:id_cotizacion`, botón **Entregar NV**, payloads `id_cliente` UUID, IVA/IGTF/Control en UI, `/pos` en menú y búsqueda por `codigo_barras`. | Ciclo completo Cotización → Pedido → NV → Entregar → Factura Fiscal → Devolución/NC + POS online/offline verde en Playwright E2E. |
| **PR-10.3** | `fix/plan10-inventario-escaner-y-lotes` | Fix `AjusteInventarioPage` (almacenes desde `/almacenes/`), reemplazo real de mock en `/escaner`, ViewSet/UI de `RequisicionInterna`, captura de lotes/vencimientos/seriales en recepciones y ajustes, cierre automático de OC recibida completa, completar campos en `ProductosPage` y menú completo de Inventario. | Empresa sin stock previo carga stock inicial con lotes y opera escáner real en pruebas E2E. |
| **PR-10.4** | `fix/plan10-gastos-reembolsos-y-despacho-pdf` | Adjunto/archivo y `id_centro_costo` en `Gasto`, pago real de gastos/reembolsos desde caja/banco con asiento atómico, fix `ReembolsosPage` (`APROBADO`+`CONTABILIZADO`) + proveedor + `ambito` en UI, y fix PDF 401 en `DespachosPage` usando `descargarPdf`. | Gasto aprobado/reembolsado descuenta caja/banco y genera asiento; PDF de Despacho descarga 200 con Bearer. |
| **PR-10.5** | `feat/plan10-asientos-manuales-y-pdfs` | Asientos manuales + columna/filtro `FISCAL`/`GERENCIAL` en UI, CRUD `CentroCosto`, CRUD `TasaIVAEmpresa`, ReportLab PDF de OC/Pedido/Nota de Venta/Recibo de Pago, exportación `.xlsx` en reportes contables y botones PDF autenticados en toda la UI (Cotización, CxC, Nómina, Retenciones, Libros). | 100 % de documentos descargables en PDF autenticado desde UI y contabilidad manual operativa. |

## Fase 2 — Paridad UI del Motor Plan 09 VE (PR-10.6 a PR-10.10)

| PR | Rama | Objetivo principal | Criterio de cierre |
|---|---|---|---|
| **PR-10.6** | `feat/plan10-ui-dualidad-y-seniat360` | Selectores/badges `FISCAL`/`GERENCIAL` en Ventas/Compras, y UI completa de Nota de Débito Fiscal, Retenciones IVA/ISLR (emisión+PDF+TXT/XML), Libro Art. 177 LISLR, Cierre de `PeriodoFiscal` e Imprenta Digital SENIAT. | Ciclo dual y SENIAT 360° 100 % operable en navegador sin tocar admin/API. |
| **PR-10.7** | `feat/plan10-ui-brecha-credito-chatter` | UI de Reglas de Precio Dinámico/Brecha Cambiaria, campos `bloquear_por_mora`/`dias_gracia_mora` en Clientes y `validar_credito` en Pedidos, componente transversal `ChatterDocumentoPanel` con envío WhatsApp/Email y etiquetas explícitas de tasas VE. | Vendedor cotiza por brecha, valida mora y envía documentos desde Chatter. |
| **PR-10.8** | `feat/plan10-ui-supply-chain-y-migrador` | UI de 3-Way Matching, Costos en Destino (Landed Costs), Transferencias en Tránsito, Conteo Cíclico Dual, Importador Excel Bancos VE + Pre-conciliación y Wizard Migrador 1-Click (Odoo solo lectura / CSV Saint/Profit/Galac). | Supply Chain, conciliación avanzada y migración 1-Click operables end-to-end por UI. |
| **PR-10.9** | `feat/plan10-nomina-dual-ui-y-extrasalarial` | Motor real de cálculo extrasalarial (`vacaciones`, `utilidades`, `prestaciones Art. 142 LOTTT`, `liquidacion`) sustituyendo stub, datos bancarios de empleado y UI completa de Nómina Dual VE (Fichas Duales, Préstamos, Corrida Dual, Arqueo USD, Simulador Art. 142, TXT Bancos/Parafiscales y Recibo PDF). | Nómina mixta formal LOTTT + gerencial USD y prestaciones Art. 142 verificadas por API y UI. |
| **PR-10.10** | `feat/plan10-ui-tms-y-portal-conductor` | Backoffice TMS (Vehículos, Conductores, Zonas/Tarifas, Rutas VRP IA, Guía SENIAT, Delivery Externo, Torre Control GPS), ruta pública `/tracking/:token` y mejoras móviles en `PortalConductorPage` (firma táctil, foto/cámara, GPS auto, selectores reales sin UUIDs manuales). | Despacho completo end-to-end hasta ePOD móvil y tracking público verificado en Playwright. |

## Fase 3 — Micro-App Flota Patrimonial + Identidad PDF + Cierre Go-Live (PR-10.11 a PR-10.12)

| PR | Rama | Objetivo principal | Criterio de cierre |
|---|---|---|---|
| **PR-10.11** | `feat/plan10-microapp-flota-patrimonial` | Micro-app desacoplada `backend/apps/flota/` (modelos con RLS multi-tenant, `Decimal`, `R-CODE-11`, vínculo opcional con `despacho.Vehiculo` para operar standalone o integrada): `UnidadFlota`, `LecturaOdometro`, `CargaCombustible` (km/L + alertas), `MantenimientoVehiculo` (preventivo/correctivo ligado a Gastos/CxP), `DocumentoVehiculo` (RCV/seguro/SADA/RACDA + cron alertas vencimiento), `HistorialAsignacionConductor`, TCO por unidad, paridad MCP y UI `/flota` en menú modular. | Suite completa `flota` (`diff-cover ≥ 95 %`), aislamiento multi-tenant, enlace opcional TMS/Gastos y UI E2E verde. |
| **PR-10.12** | `feat/plan10-membrete-pdf-y-cierre-golive` | Configurador de Membrete e Identidad PDF por empresa inyectado en ReportLab (`apps/core/pdf_membrete.py`), vista previa en `CompanyDetailPage`, suite Playwright E2E Día 1 integral y actualización documental final (`PLAN_MAESTRO_UNICO.md`, `docs/planes/README.md`). | ✅ **Cerrado**: 100 % gates backend, frontend, E2E, auditoría independiente y docs al día para promoción final a `main`. |
