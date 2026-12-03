# ADR-016: Contabilidad Opcional en Micro-Apps Standalone (Enmienda a R-CODE-11 / ADR-006)

**Estado:** Aceptado (enmienda `ADR-006`)
**Fecha:** 2026-12-02
**Autor(es):** Marco Romero + Agentes de IA co-desarrolladores
**Categoría:** Contabilidad / Arquitectura Modular
**Relacionado con:** `ADR-002`, `ADR-006` (`R-CODE-11`), `ADR-010`, Plan 11 (Ola 3)

---

## Contexto

`ADR-006` (`R-CODE-11`) estableció que toda operación con impacto financiero debe generar su `AsientoContable` dentro de la misma `@transaction.atomic`. Esa regla es indispensable cuando el cliente usa **Contabilidad de Omni**, pero generó un bloqueo operativo al usar Omni como **micro-app standalone integrada a un ERP externo** (Odoo, SAP, Profit Plus, Saint):

1. En `apps/contabilidad/services.py`, `generar_asiento_o_fallar()` ejecutaba primero `generar_asiento()` y solo miraba `empresa.contabilidad_activa` dentro del `except MapeoContableNoEncontrado`.
2. Como el onboarding sembraba por defecto 29 mapeos contables y períodos abiertos, cualquier empresa que eligiera `SOLO_COBRANZA`, `SOLO_FLOTA` o `SOLO_NOMINA` (`contabilidad_activa=False`) acumulaba asientos contables ocultos en Omni y, al cambiar de mes, quedaba bloqueada con `PeriodoContableCerradoError`.
3. Adicionalmente, algunos flujos (como `emitir_factura_fiscal`) llamaban a `generar_asiento()` directo o exigían `PeriodoFiscal` abierto sin verificar el modo operativo de la empresa.

---

## Decisión

Se enmienda `R-CODE-11` (`ADR-006`) con el siguiente contrato explícito y único en `apps/contabilidad/services.py`:

```python
def contabilidad_habilitada(empresa) -> bool:
    if not getattr(empresa, "contabilidad_activa", False):
        return False
    activos = getattr(empresa, "modulos_activos", None) or []
    return not activos or "contabilidad" in activos
```

1. **Si `contabilidad_habilitada(empresa)` es `True`:** `R-CODE-11` aplica **sin excepciones**: todo movimiento con impacto contable genera su `AsientoContable` cuadrado dentro de la misma `@transaction.atomic` y valida período abierto (`PeriodoContable` + `PeriodoFiscal`). Si falla el asiento, toda la transacción se revierte.
2. **Si `contabilidad_habilitada(empresa)` es `False` (Micro-App Standalone o empresa informal sin módulo contable):**
   - `generar_asiento_o_fallar()` retorna `None` **antes** de consultar mapeos o validar períodos contables.
   - No se siembra `PlanCuentas` ni `MapeoContable` por defecto en perfiles standalone (`SOLO_COBRANZA`, `SOLO_FLOTA`, `SOLO_NOMINA`, `SOLO_CRM`).
   - Los eventos de dominio se siguen registrando en `integration_hub.EventoOutbox` (tras `transaction.on_commit`) para que un conector ERP externo pueda consumirlos o contabilizarlos fuera de Omni.
3. **Prohibido invocar `generar_asiento()` directo** desde módulos operativos sin pasar por `generar_asiento_o_fallar()` (o `crear_asiento_compuesto()` respetando `contabilidad_habilitada(empresa)`).

---

## Consecuencias

- Una empresa que inicia con una sola micro-app (ej. Flota, Cobranza, Nómina o TMS) conectada a su ERP actual **no sufre bloqueos contables ni asientos fantasma**.
- Cuando la empresa decida migrar su contabilidad a Omni, activa `"contabilidad"` en `modulos_activos`, carga su Plan de Cuentas / saldos iniciales y enciende `contabilidad_activa=True`, activando inmediatamente `R-CODE-11` completo.
