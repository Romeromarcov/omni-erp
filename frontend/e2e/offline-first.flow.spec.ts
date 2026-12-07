import fs from 'node:fs';
import { test, expect } from '@playwright/test';
import { iniciarSesion } from './helpers/sesion';
import { crearCliente, crearCuentaPorCobrar } from './helpers/datos';

/**
 * Flujo crítico Offline-First Real (Plan 11 — Ola 4):
 *   1. Arranca online y espera a que el Service Worker (VitePWA) controle la app
 *      y `offlineSessionMeta` quede persistido (sin tokens/secretos).
 *   2. Simula caída de red (`context.setOffline(true)`) y recarga completa `F5`:
 *      la sesión se hidrata desde `offlineSessionMeta` (<24h) sin expulsar a `/login`
 *      y la pantalla cacheada sigue operativa.
 *   3. Registra un abono CxC estando offline → se encola en `domainOutbox` (IndexedDB).
 *   4. Recupera la red (`context.setOffline(false)`) → `AuthContext` revalida JWT,
 *      `useGlobalSync` vacía `domainOutbox` contra el backend y actualiza el saldo real.
 */
test.use({ serviceWorkers: 'allow' });

test.describe('Offline-First Real (F5 sin red + outbox + reconexión)', () => {
  test('soporta recarga F5 sin red, encola abono offline y sincroniza al reconectar', async ({
    page,
    context,
  }) => {
    try {
      const sesion = await iniciarSesion(page);
      const cliente = await crearCliente(sesion.api, sesion.empresaId);
      const cxc = await crearCuentaPorCobrar(sesion.api, {
        empresaId: sesion.empresaId,
        clienteId: cliente.clienteId,
        monto: '200.00',
        descripcion: 'CxC Offline E2E Ola4',
      });

      await page.goto('/cobranza/cuentas');
      await expect(page.getByText(cliente.razonSocial)).toBeVisible();
      await expect(page.getByTestId('global-sync-indicator')).toBeVisible();

      // Verificar offlineSessionMeta persistido sin secretos
      const rawMeta = await page.evaluate(() => localStorage.getItem('offlineSessionMeta'));
      expect(rawMeta).toBeTruthy();
      expect(rawMeta).not.toContain('refresh');
      expect(rawMeta).not.toContain('password');

      // Asegurar que el Service Worker Workbox está activo y controlando la pestaña (en build/preview)
      const hasController = await page.evaluate(async () => {
        if (!('serviceWorker' in navigator)) return false;
        const reg = await navigator.serviceWorker.getRegistration();
        if (!reg) return false;
        await navigator.serviceWorker.ready;
        return Boolean(navigator.serviceWorker.controller);
      });
      if (!hasController) {
        const regExists = await page.evaluate(
          async () => Boolean('serviceWorker' in navigator && (await navigator.serviceWorker.getRegistration())),
        );
        if (regExists) {
          await page.reload({ waitUntil: 'networkidle' });
          await expect(page.getByText(cliente.razonSocial)).toBeVisible();
        }
      }

      // 1) Desconexión en vivo SIN page.reload(): `useMutation` (networkMode: 'always') debe encolar sin congelarse
      await context.setOffline(true);
      await expect(page.getByTestId('global-sync-indicator')).toContainText('Offline');

      const filaLive = page.locator('tr', { hasText: cliente.razonSocial });
      await filaLive.getByRole('button', { name: 'Abonar' }).click();
      const dialogLive = page.getByRole('dialog');
      await dialogLive.getByLabel(/Monto/i).fill('25.00');
      await dialogLive.getByRole('button', { name: /Registrar abono/i }).click();
      await expect(page.getByTestId('global-sync-indicator')).toContainText('Offline (1)');

      // 2) Recarga completa F5 estando offline (arranque en frío offline): conserva sesión, datos y cola (1),
      //    y permite encolar un segundo abono tras F5 sin red
      await page.reload({ waitUntil: 'domcontentloaded' });

      await expect(page).not.toHaveURL(/\/login/);
      await expect(page.getByTestId('global-sync-indicator')).toContainText('Offline (1)');
      await expect(page.getByText('Sin conexión — mostrando datos guardados')).toBeVisible();
      await expect(page.getByText(cliente.razonSocial)).toBeVisible();

      const fila = page.locator('tr', { hasText: cliente.razonSocial });
      await fila.getByRole('button', { name: 'Abonar' }).click();
      const dialog = page.getByRole('dialog');
      await dialog.getByLabel(/Monto/i).fill('15.00');
      await dialog.getByRole('button', { name: /Registrar abono/i }).click();

      await expect(page.getByTestId('global-sync-indicator')).toContainText('Offline (2)');

      // 3) Volver online: revalida sesión y sincroniza ambos abonos (25 + 15 = 40) contra el backend real
      await context.setOffline(false);
      await expect(page.getByTestId('global-sync-indicator')).not.toContainText('Offline', {
        timeout: 20_000,
      });
      await expect(page.getByTestId('global-sync-indicator')).not.toContainText('Pendiente', {
        timeout: 20_000,
      });

      await expect
        .poll(
          async () => {
            const actualizada = await sesion.api.get<{ saldo_pendiente: string; estado: string }>(
              `/cxc/cuentas-por-cobrar/${cxc.id}/`,
            );
            return `${actualizada.estado}:${actualizada.saldo_pendiente}`;
          },
          { timeout: 20_000 },
        )
        .toBe('parcial:160.00');
    } finally {
      await context.setOffline(false).catch(() => undefined);
      const cookies = await context.cookies().catch(() => []);
      if (cookies.some((c) => c.name === 'refresh_token' && c.value)) {
        await fs.promises
          .writeFile('e2e/.auth/admin.json', JSON.stringify({ cookies, origins: [] }, null, 2))
          .catch(() => undefined);
      }
    }
  });
});
