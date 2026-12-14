# Inventario de deuda técnica

> Registro de deuda técnica **conocida** de baja/media prioridad, sin fecha de vencimiento
> formal. La deuda **crítica/alta con fecha y dueño** se rastrea como Compromiso Técnico
> Fechado en [`docs/ctf/`](../ctf/) (R-PROC-6). Este inventario es la referencia operativa
> de deuda estática y de baja prioridad; al promover un ítem a crítico, se le crea su CTF.
>
> Última actualización verificada: **2026-12-14** (`Planes 06–12` + `Plan 12 Ola F` completados).

## 1. Invariantes estáticos y de seguridad bloqueantes en CI

| Indicador | Alcance | Estado actual | Gate / Verificación |
|---|---|---:|---|
| `ruff F401` (imports sin usar) y errores fatales (`E9,F63,F7,F82,F823,F811`) | `backend/apps/` + `backend/config/` | **0 (bloqueante en CI)** | `ruff check apps/ config/ --select E9,F63,F7,F82,F823,F811,F401` |
| `mypy` tipado estático financiero/operativo | 14 apps core (`contabilidad`, `finanzas`, `nomina`, `manufactura`, `compras`, `ventas`, `inventario`, `almacenes`, `cuentas_por_cobrar`, `cuentas_por_pagar`, `tesoreria`, `fiscal`, `localizacion`, `costos`) | **0 errores (bloqueante)** | `mypy --no-incremental apps/...` |
| `bandit` SAST Python | `backend/apps/` + `backend/config/` | **0 issues medium/high** | `bandit -r apps/ config/ -c .bandit.yaml -x "*/migrations/*" --severity-level medium` |
| `pip-audit` dependencias Python | `backend/requirements.txt` | **0 CVEs** | `pip-audit -r requirements.txt` |
| Sanitización de errores HTTP (`str(exc)` prohibido en `Response`) | `backend/apps/` + `backend/config/` | **0 fugas (guardia AST)** | `pytest tests/unit/test_http_error_sanitization.py` |
| `TODO` / `FIXME` / `HACK` / `XXX` ejecutables | `backend/apps/`, `backend/config/`, `frontend/src/`, `infra/` | **0 reales** | `git grep -I -n -E '\b(TODO|FIXME|HACK|XXX)\b'` |
| `print(` ejecutables / `console.log` / `: any` explícitos | Backend `.py` y Frontend `.ts`/`.tsx` | **0 en código de producción** | R-CODE-3 + `npm run lint` (`0` issues) + `npx tsc -b` |
| Aislamiento RLS PostgreSQL (`CTF-012`) | `248` tablas multi-tenant + rol `omni_app` (`NOSUPERUSER NOBYPASSRLS`) | **100 % activo en staging y prod** | `test_rls_rollout.py` + check `omni.E001` + `/api/health/?db=1` |

### Comandos reproducibles

```bash
cd backend && ruff check apps/ config/ --select E9,F63,F7,F82,F823,F811,F401
cd backend && bandit -r apps/ config/ -c .bandit.yaml -x "*/migrations/*" --severity-level medium
cd backend && pytest tests/unit/test_http_error_sanitization.py tests/tenant/test_rls_rollout.py
git grep -I -n -E '\b(TODO|FIXME|HACK|XXX)\b' -- backend/apps backend/config frontend/src infra
git grep -I -n -E 'console\.log|:\s*any\b|as\s+any\b' -- frontend/src
```

## 2. Deuda histórica cerrada en `Planes 06–12` y `Ola F`

- ✅ **RLS real en entornos (`CTF-012`):** `omni_app` (`NOSUPERUSER NOBYPASSRLS`) + `RLS_ENABLED=True` activos y verificados en Railway `staging` y `production` sobre las `248` tablas tenant, con guard fail-closed de rol en `prod` (`[A3-P0-05]`).
- ✅ **Auditoría inmutable, revocación JWT y MFA empresarial (`Plan 05 P1-5` + `Ola F2`):** triggers/privilegios inmutables en tablas de auditoría, blacklist + revocación inmediata de `refresh_token` al desactivar usuario o rotar contraseña, tope absoluto de sesión de 14 días, cookie `Partitioned` y enforcement `MFA_ENROLLMENT_REQUIRED` cuando `requerir_mfa_admins=True`.
- ✅ **Gobernanza RBAC/ABAC fail-closed + REST (`Ola F2`):** denegación cerrada para usuarios sin rol o sin política en empresas con RBAC configurado, enmascaramiento recursivo real de `campos_ocultos` en respuestas REST, filtrado automático de `ambito_efectivo` (`FISCAL`/`GERENCIAL`) y `alcance_efectivo` (`PROPIO`/`SUCURSAL`), y cobertura integral de `HasGranularAccess`.
- ✅ **Runtime declarativo Omni Studio IA L1–L3 y presupuesto LLM (`Ola F2`):** evaluación real de reglas/campos/conectores sobre ViewSets REST sin hilos `daemon` (vía `EventoOutbox` + Celery), validador AST anti-ReDoS en expresiones regulares y corte estricto `LLMBudgetExceeded` sin fuga al pool global.
- ✅ **Offline-First en `IndexedDB` y Multi-Empresa `X-Empresa-ID` (`CTF-008` + `Ola F2`):** `idb` declarado explícitamente, `syncCatalogStore` migrado a `IndexedDB`, `domainOutbox` con registros por `idempotencyKey` + `navigator.locks`, e inyección automática de `X-Empresa-ID` alineada entre cliente, CORS, permisos y endpoints `sync`/`cxc`.
- ✅ **Cabeceras Nginx, pooling/timeouts y workflows de backup (`Ola F2`):** CSP sin `'unsafe-inline'` en `script-src`, cabeceras de seguridad repetidas en todas las `location` con `add_header` (`frontend/nginx.conf` e `infra/nginx/nginx.prod.conf`), `RotatingFileHandler` / stdout-only en contenedores prod, `statement_timeout`, `--workers 2 --timeout-keep-alive 30`, `health_view?db=1&redis=1` y workflows `backup.yml` / `restore-test.yml` fail-closed (`exit 1` si faltan secrets).

## 3. Deuda menor no bloqueante y configuración externa Owner Día 2

### 3.1 Mejoras técnicas internas de baja prioridad
1. **Conexión PostgreSQL no-superusuario por defecto en GitHub Actions CI (`CTF-012` follow-up):** migrar el contenedor `postgres` de `.github/workflows/ci.yml` para ejecutar toda la suite directamente como `omni_app` sin requerir `SET ROLE rls_test_role` en las pruebas RLS.
2. **Extracción gradual de adaptadores adicionales en `apps/localizacion_ve`:** continuar encapsulando reglas fiscales venezolanas remanentes detrás de puertos de `apps/localizacion` cuando se incorpore una segunda jurisdicción fiscal latinoamericana.
3. **Unificación futura de catálogo bancario legado en `banca_electronica`:** converger el modelo auxiliar de `banca_electronica` sobre `finanzas.CuentaBancariaEmpresa` en una migración de limpieza sin impacto funcional.

### 3.2 Activos externos exclusivos del Owner (Operación Día 2)
1. **Dominio corporativo propio** configurado en Railway y variables `DJANGO_ALLOWED_HOSTS` / `CORS_ALLOWED_ORIGINS`.
2. **Proveedor SMTP transaccional** (`EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`).
3. **Bucket S3/R2 externo offsite** y secrets `BACKUP_*` en GitHub Actions para complementar los snapshots diarios automáticos de Railway con respaldo cruzado y `restore-test` semanal.
4. **`SENTRY_DSN`** productivo en variables de entorno de Railway para telemetría de excepciones en tiempo real.
