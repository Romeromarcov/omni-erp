# ADR-019: Aislamiento y Gobierno de Extensiones Verticales L4 (Acota ADR-013 bajo ADR-010)

**Estado:** Aceptado (acota `ADR-013` y refuerza `ADR-010`)
**Fecha:** 2026-12-02
**Autor(es):** Marco Romero + Agentes de IA co-desarrolladores
**Categoría:** Multi-Tenancy / Extensibilidad
**Relacionado con:** `ADR-010`, `ADR-013`, `R-CODE-1`, `R-CODE-12`, Plan 11 (Ola 3)

---

## Contexto

`ADR-013` incorporó `apps/cxc_lubrikca` dentro de `INSTALLED_APPS` de Omni ERP como solución táctica aislada para un cliente piloto. Aunque sus 14 tablas tienen RLS multi-tenant, el análisis reveló dos desvíos respecto a `ADR-010`:
1. En backend (`/api/cxc-lubrikca/`), cualquier empresa autenticada en el SaaS podía acceder al endpoint si conocía la URL, pues la restricción `VITE_CXC_LUBRIKCA_EMPRESAS` existía solo en el frontend.
2. Mantener futuras apps L4 específicas por cliente dentro del monolito compartido aumenta el peso de migraciones, superficie de mantenimiento y acoplamiento.

---

## Decisión

1. **Gateo estricto en backend para `apps/cxc_lubrikca`:**
   - Todos los ViewSets de `cxc_lubrikca` exigen `HasActiveModulePermission` con módulo `"cxc-lubrikca"` registrado en `CATALOGO_MICRO_APPS` (activable únicamente para las empresas autorizadas en `Empresa.modulos_activos`). Ninguna otra empresa del SaaS puede invocar `/api/cxc-lubrikca/` (`HTTP 403 MODULO_NO_ACTIVO`).
2. **Congelamiento L4 en `INSTALLED_APPS`:**
   - **No se crearán nuevas apps Django cliente-específicas dentro del core compartido de `omni-erp`.**
   - Cualquier requerimiento vertical futuro se resuelve mediante:
     - **L0–L2 en Omni Studio IA** (módulos, parámetros, entidades EAV, reglas DSL, workflows, agentes L2 sobre MCP),
     - **L3 en manifiestos declarativos y conectores externos** desacoplados según `ADR-010 §4` (micro-servicios, webhooks e integración vía Integration Hub / Outbox), o
     - **L4 en módulos de código externos** generados por el servicio hermano `fabrica-software` (`ADR-011`) comunicándose con Omni vía API REST / MCP + OAuth / `CapabilityToken`, o empaquetados aparte sin tocar `INSTALLED_APPS` compartido.

---

## Consecuencias

- Se protege la integridad del SaaS multi-tenant (`ADR-010`) sin romper la operación ni el go-live en curso de `cxc_lubrikca`.
- El núcleo de Omni se mantiene limpio, genérico y escalable para cualquier empresa o industria.
