# Architectural Decision Records (ADRs)

Esta carpeta contiene las decisiones arquitectónicas mayores del proyecto Omni AI-Native, documentadas según el patrón ADR.

## Cuándo se crea un ADR

Se crea un ADR cuando se toma una decisión que:
- Afecta el comportamiento futuro del sistema en formas difíciles de revertir.
- Establece un patrón que se va a aplicar en muchos lugares.
- Resuelve una tensión o duda significativa que apareció en el proyecto.
- Es Nivel 3 del árbol de decisiones del plan operativo.

## Índice

| # | Título | Fecha | Estado |
|---|--------|-------|--------|
| 001 | PostgreSQL en Servidor + Offline-First en Clientes | 2026-05-10 | Aceptado |
| 002 | Arquitectura Modular y Estrategia Wedge | 2026-05-14 | Aceptado |
| 003 | Integration Hub Centralizado con MCP Bidireccional | 2026-05-14 | Aceptado |
| 004 | Stack Agéntico — Anthropic SDK + Orquestación Propia + Shadow Mode | 2026-05-16 | Reemplazado por ADR-017 |
| 005 | DSL de Personalización Declarativo — 6 Primitivas YAML/JSON | 2026-05-16 | Aceptado |
| 006 | Asientos Contables Automáticos Obligatorios (R-CODE-11) | 2026-05-16 | Enmendado por ADR-016 |
| 007 | Arquitectura de Localización en Dos Capas | 2026-06-01 | Aceptado |
| 008 | Monorepo de Clientes + Shells Mobile y Desktop sobre la Capa 1 | 2026-06-01 | Reemplazado por ADR-018 |
| 009 | Separación entre cuentas_por_cobrar (ledger) y cxc (cobranza IA) | 2026-06-01 | Aceptado |
| 010 | Extensibilidad: escalera de customización L0–L4 y marketplace de plugins | 2026-06-12 | Aceptado |
| 011 | Servicios hermanos: fábrica de software y fábrica de marketing/contenido | 2026-06-12 | Aceptado |
| 012 | Modelo transaccional de venta POS offline (unidad atómica idempotente) | 2026-06-19 | Aceptado / Implementado |
| 013 | Subproyecto CxC Lubrikca como app dedicada y aislada dentro de Omni | 2026-06-27 | Aceptado (acotado por ADR-019) |
| 014 | Omni Connect (tarjetas NFC + CRM ligero) como módulo dentro de Omni | 2026-11-13 | Aceptado |
| 015 | Omni Tareas — Ejecución operativa y proyectos nativos (reemplazo de Asana) | 2026-11-16 | Aceptado |
| 016 | Contabilidad opcional en Micro-Apps Standalone (enmienda R-CODE-11 / ADR-006) | 2026-12-02 | Aceptado |
| 017 | Stack IA-Native v2 — Multiproveedor, Auto-Mejora y Omni Studio IA (reemplaza ADR-004) | 2026-12-02 | Aceptado |
| 018 | Shells unificados PWA/Electron/Capacitor y Shell único dinámico (reemplaza ADR-008) | 2026-12-02 | Aceptado |
| 019 | Aislamiento y gobierno de extensiones verticales L4 (acota ADR-013) | 2026-12-02 | Aceptado |

## Cómo se escriben

Ver plantilla en el plan operativo del proyecto, Apéndice B.2.

## Cómo se revisitan

Los ADRs se revisan en cada checkpoint trimestral. Si una decisión necesita cambiar, se crea un ADR nuevo que la reemplaza explícitamente; no se modifica el ADR original (es histórico).
