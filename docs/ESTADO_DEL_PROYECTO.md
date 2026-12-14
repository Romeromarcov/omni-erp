# Estado del Proyecto — Omni ERP

> Corte verificado: **2026-12-14** (`Planes 06–12` y `Plan 12 Ola F` completados).
> Documento de situación operativa sincronizado con el código y los entornos vivos en Railway (`staging` y `production`). La planificación histórica canónica vive en [`PLAN_MAESTRO_UNICO.md`](PLAN_MAESTRO_UNICO.md) y [`planes/12-cierre-brechas-erp-mundial-y-auditoria-final.md`](planes/12-cierre-brechas-erp-mundial-y-auditoria-final.md).

## 1. Resumen ejecutivo

Omni ERP opera como una plataforma ERP empresarial multi-empresa, bimonetaria/trimonetaria (`VES`/`USD`/`USDT`), localizada para Venezuela (SENIAT, LOTTT, IGTF, retenciones IVA/ISLR/municipales, libros legales, doble contabilidad `FISCAL`/`GERENCIAL`), IA-nativa y offline-first:

- **Cobertura funcional completa (`Planes 06–12` cerrados):** O2C/POS/Portal Cliente B2B, P2P/Compras/Costos en Destino, Inventario/Almacenes/Seriales/Consignación, Manufactura/BOM/MRP/Costeo Real, Flota Patrimonial VE + Despacho, Finanzas/Tesorería/Conciliación Bancaria + Banca Electrónica VE, Contabilidad Dual + Activos Fijos + Cierre Fiscal/Contable, Nómina LOTTT Dual + Vacaciones + Liquidación, CRM + Omni Connect NFC/QR, Tareas/Proyectos Kanban + Minutas IA, Gobernanza RBAC/ABAC (`Access Studio`), Omni Studio IA declarativo L0–L4 + Reportes Dinámicos IA, y Academia Omni 360 In-App.
- **Seguridad y aislamiento multi-tenant en producción (`CTF-012` + `Ola F`):** PostgreSQL Row Level Security (`FORCE ROW LEVEL SECURITY`) activo en vivo en Railway `staging` y `production` sobre las **`248` tablas** multi-tenant con rol dedicado `omni_app` (`NOSUPERUSER NOBYPASSRLS`), guard fail-closed de rol en producción (`omni.E001` + `/api/health/?db=1`), RBAC granular fail-closed con enmascaramiento REST de `campos_ocultos` y filtrado automático de `ambito`/`alcance`, aislamiento S3 por prefijo de empresa, rotación/revocación JWT con cookie `Partitioned` + MFA obligatorio para administradores cuando la empresa lo exige, DNS pinning anti-rebinding y cabeceras HTTP estrictas sin `'unsafe-inline'` en `script-src`.
- **Motor Offline-First resiliente (PWA / Desktop / Móvil):** catálogo offline persistido en `IndexedDB` (`syncCatalogStore`), cola transaccional multi-pestaña libre de carreras (`domainOutbox` con registros por `idempotencyKey` + Web Locks), endpoint atómico `POST /api/sync/push/ventas/` y selección explícita multi-empresa vía `X-Empresa-ID`.
- **Calidad verificada en CI/CD:** más de 8,500 tests automatizados en backend + Vitest + Playwright E2E, `mypy` estricto en 14 módulos financieros/operativos (`0` errores), `bandit` (`0` issues medium+), `pip-audit` (`0` CVEs), `diff-cover >= 96 %` y `Functions >= 77.7 %` en frontend.

## 2. Olas completadas del Plan 12 (Cierre ERP Mundial y Remediación de Auditoría Ciega)

| Ola | Alcance principal | Estado |
| --- | --- | --- |
| **Ola A–C** | Cierre de brechas funcionales core, localización VE, contabilidad dual, tesorería y manufactura/flota | ✅ Completada |
| **Ola D** | Motor de Reportes Dinámicos IA (XLSX/PDF/CSV/XML), suscripciones programadas Celery y aislamiento tenant | ✅ Completada |
| **Ola E** | Academia Omni 360 In-App (rutas por rol, misiones reales en el ERP, certificación y tablero gerencial) | ✅ Completada |
| **Ola F1** | Integridad contable/fiscal (partida doble estricta, bloqueos de períodos cerrados, precisión `Decimal`, libros SENIAT, retenciones e IGTF) | ✅ Completada (`2756d8a2`) |
| **Ola F2** | Remediación AppSec, S3/Usuarios multi-empresa, RBAC fail-closed + `campos_ocultos`/`ambito`/`alcance` en REST, presupuesto LLM, runtime Studio IA L1–L3 anti-ReDoS, Offline `IndexedDB`, Nginx CSP/headers y backups CI fail-closed | ✅ Completada |

## 3. Únicos ítems externos pendientes de Owner (Operación Día 2)

No quedan bloqueadores de código ni de arquitectura dentro del repositorio. Los únicos puntos pendientes dependen exclusivamente de credenciales o activos externos del Owner para operación comercial Día 2:

1. **Dominio corporativo propio y DNS TLS:** apuntar el dominio definitivo del producto a los servicios de Railway (`omni-erp-frontend`, `omni-erp-backend`, `omni-erp-cobranza`) y actualizar `DJANGO_ALLOWED_HOSTS` / `CORS_ALLOWED_ORIGINS` / `RAILWAY_FRONTEND_DOMAIN`.
2. **Credenciales SMTP transaccionales de producción:** configurar `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` y `DEFAULT_FROM_EMAIL` (SendGrid/SES/Resend/Postmark). Mientras no se definan, `settings_prod.py` emite un `WARNING` explícito y usa `dummy.EmailBackend` para no exponer cuerpos ni OTPs en `stdout`.
3. **Bucket S3/R2 externo offsite para secretos `BACKUP_*` en GitHub Actions:** Railway ya ejecuta snapshots diarios nativos del volumen PostgreSQL, pero para activar el respaldo cruzado offsite (`backup.yml` diario + `restore-test.yml` semanal, que ahora fallan cerrado si faltan secretos) el Owner debe cargar `BACKUP_DB_HOST`, `BACKUP_S3_BUCKET` y credenciales S3/R2 dedicadas en GitHub Secrets.
4. **DSN de observabilidad de errores (`SENTRY_DSN`):** la integración `sentry-sdk` (`DjangoIntegration` + `CeleryIntegration` + `LoggingIntegration`, `send_default_pii=False`) ya está cableada en `settings_prod.py` y se activa apenas se inyecte `SENTRY_DSN` en Railway.

## 4. Gobernanza continua y referencias

- **Gate obligatorio de calidad:** [`DEFINITION_OF_DONE.md`](DEFINITION_OF_DONE.md).
- **Compromisos Técnicos Fechados:** [`ctf/`](ctf/) (incluyendo [`ctf/CTF-012.md`](ctf/CTF-012.md)).
- **Inventario vivo de deuda técnica menor:** [`tech-debt/INVENTORY.md`](tech-debt/INVENTORY.md).
- **Mapa autogenerado de superficie (modelos, endpoints, permisos):** `python manage.py mapa_superficie --check` → [`audit/`](audit/).
