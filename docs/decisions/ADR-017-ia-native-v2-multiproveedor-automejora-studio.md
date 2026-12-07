# ADR-017: Stack IA-Native v2 — Multiproveedor, Auto-Mejora y Omni Studio IA L0–L4 (Reemplaza ADR-004)

**Estado:** Aceptado (reemplaza `ADR-004`)
**Fecha:** 2026-12-02
**Autor(es):** Marco Romero + Agentes de IA co-desarrolladores
**Categoría:** Arquitectura IA-Native / Extensibilidad
**Relacionado con:** `ADR-004` (histórico), `ADR-005`, `ADR-010`, `ADR-011`, `R-PROD-1..5`, Plan 11 (Ola 6)

---

## Contexto

`ADR-004` eligió el SDK directo de Anthropic como único proveedor en Fase 0. En la evolución real del sistema surgieron cuatro limitaciones:
1. Dependencia exclusiva de una sola API key global (`ANTHROPIC_API_KEY`): si un cliente quiere usar **Google Gemini, OpenAI, OpenRouter, Groq, DeepSeek, Z.ai/GLM, Kimi, NVIDIA o Ollama local**, el sistema queda bloqueado.
2. El copiloto web (`apps/agentes/api/chat.py`) solo exponía 6 tools de lectura en lugar de reutilizar las ~110 tools MCP ya existentes, y acoplaba su prompt exclusivamente a Venezuela.
3. Los agentes operativos y `PersonalizacionCapa2Agent` carecían de un bucle real de auto-mejora: el feedback humano en `PrediccionAgente` (`aceptada`/`rechazada`) solo servía para estadísticas, sin modificar prompts ni recalibrar modelos/umbrales.
4. `apps/personalizacion/` guardaba versiones YAML/JSON sin conexión al runtime del ERP ni asistente conversacional seguro, mientras el repositorio hermano `fabrica-software` ya probó patrones de enrutamiento multiproveedor, validación estructurada con reintentos, memoria de lecciones, auto-mejora y constructor conversacional con doble gate.

---

## Decisión

1. **Reemplazar el proveedor único por `LLMGateway v2` multiproveedor en `backend/apps/core/llm_gateway.py`:**
   - Mantiene el SDK `anthropic` para Claude (con prompt caching) e incorpora un adaptador unificado **`_OpenAICompatAdapter` sobre `httpx`** (cero dependencias pesadas nuevas) que soporta **Gemini (`/v1beta/openai/`), OpenAI, OpenRouter, Groq, DeepSeek, Z.ai, Kimi, NVIDIA, Ollama y endpoints OpenAI-compatibles**.
   - Preserva al 100 % las firmas `generate()`, `stream()` y añade `generate_structured()` con reintento guiado por errores de validación, normalizando `tools` y streaming SSE.
   - Se mantiene la guardia de superficie en `TestSuperficie`: **ningún SDK ni literal de modelo vive fuera de `llm_gateway.py`**.

2. **Credenciales y Presupuesto por Empresa (`ProveedorLLMEmpresa`, ADR-010 §5):**
   - Cada empresa puede registrar sus propias API keys cifradas con `EncryptedJSONField` (`BYO-Key`), con validación anti-SSRF sobre `base_url` en SaaS multi-tenant, presupuesto mensual en `Decimal` y circuit breaker aislado por `(proveedor, empresa_id)`. Si el tenant no define proveedor propio, cae al pool global de Omni (`OMNI_METERED`) o al fallback determinista.

3. **Bucle Cerrado de Auto-Mejora por Tenant (`LeccionAgenteEmpresa` + `DiagnosticadorAutoMejora`):**
   - Cada corrección humana en `PrediccionAgente` persiste una lección aislada por `id_empresa` (con RLS); futuras inferencias recuperan las top-5 correcciones relevantes de esa empresa e inyectan reglas obligatorias ante errores recurrentes.
   - El diagnosticador compara precisión vs costo (`ConsumoLLM`) por modelo, recomienda modelos más eficientes, propone promoción (`SOMBRA → SUGERENCIA → AUTONOMO`) tras evidencia suficiente y ejecuta **degradación preventiva automática** (`AUTONOMO → SUGERENCIA`) si la precisión cae bajo 75 %.

4. **"Omni Studio IA" (Niveles L0–L3 en runtime + Puente L4 a `fabrica-software`):**
   - El DSL declarativo (`apps/personalizacion/`) y `AgenteDefinicion` (agentes L2 sobre MCP con scopes acotados) se ejecutan nativamente en runtime de forma segura, declarativa y sin `exec()`.
   - Todo cambio propuesto por conversación pasa primero por `PropuestaCambioERP` (preview, diff, riesgo `LOW/MEDIUM/HIGH`, aprobación explícita y `snapshot_previo` para **rollback en 1 clic**, `R-PROD-4`).
   - Requerimientos **L4** (código nuevo o apps satélite) generan una especificación `L4_SPEC` aprobada y se despachan al servicio hermano `fabrica-software` (`ADR-011`) en sandbox aislado; jamás ejecutan código arbitrario en el proceso multi-tenant.

---

## Consecuencias

- Cero lock-in de proveedor IA y menor costo operativo por tarea (`USO_AGENTE`, `USO_CHAT`, `USO_ANALISIS`, `USO_CONSTRUCTOR`).
- Cualquier empresa puede configurar, adaptar, automatizar e incluso extender Omni conversacionalmente con seguridad multi-tenant, auditoría y reversibilidad total.
