import { test, expect } from './helpers/test';
import { iniciarSesion } from './helpers/sesion';

/**
 * Auditoría E2E integral del navegador — Recorrido multi-módulo Empresa VE.
 *
 * Verifica sobre el bundle compilado (`vite preview`) y backend real que todas
 * las vistas operativas críticas y portales independientes renderizan sin
 * errores JavaScript no capturados (`pageerror`), sin respuestas HTTP >= 500
 * ni pantallas en blanco.
 */
test.describe('Auditoría E2E Navegador: Cobertura Integral Multi-Módulo VE', () => {
  test('recorre módulos operativos y portales sin pageerror ni errores 5xx', async ({ page }) => {
    const erroresJs: string[] = [];
    const erroresApi5xx: string[] = [];

    page.on('pageerror', (err) => {
      erroresJs.push(`${page.url()} -> ${err.message}`);
    });
    page.on('response', (resp) => {
      if (resp.url().includes('/api/') && resp.status() >= 500) {
        erroresApi5xx.push(`${resp.status()} ${resp.url()}`);
      }
    });

    const sesion = await iniciarSesion(page);

    const rutasAutenticadas: string[] = [
      '/inicio',
      '/onboarding',
      '/pos',
      '/ventas/pedidos',
      '/ventas/notas-venta',
      '/ventas/notas-debito-fiscal',
      '/ventas/facturas-fiscales',
      '/ventas/listas-precio',
      '/ventas/reglas-precio-dinamico',
      '/ventas/portal-vendedor',
      '/compras/ordenes',
      '/compras/costos-destino',
      '/compras/cuentas-por-pagar',
      '/inventario/productos',
      '/inventario/stock',
      '/inventario/requisiciones',
      '/inventario/transferencias-transito',
      '/inventario/conteos',
      '/escaner',
      '/contabilidad/centros-costo',
      '/contabilidad/periodos',
      '/contabilidad/asientos',
      '/contabilidad/reportes',
      '/fiscal/libro-ventas',
      '/fiscal/libro-compras',
      '/fiscal/libro-inventario-art177',
      '/fiscal/retenciones',
      '/fiscal/periodos',
      '/fiscal/imprenta-digital',
      '/nomina/procesos',
      '/nomina/dual',
      '/tesoreria/cambio-divisa',
      '/tesoreria/conciliaciones',
      '/tesoreria/extractos-preconciliacion',
      '/gastos',
      '/crm/pipeline',
      '/despacho',
      '/despacho/tms',
      '/despacho/portal-conductor',
      '/flota',
      '/migracion-datos',
      '/agentes',
      '/empresas',
      `/empresas/${sesion.empresaId}`,
    ];

    // Iniciar dentro del origin SPA con page.goto('/inicio') y recorrer el resto
    // con history.pushState + popstate para conservar el access token sin recargar 21 veces.
    for (const [idx, ruta] of rutasAutenticadas.entries()) {
      await test.step(`navegar a ${ruta}`, async () => {
        if (idx === 0) {
          await page.goto(ruta, { waitUntil: 'domcontentloaded' });
        } else {
          await page.evaluate((path) => {
            window.history.pushState({}, '', path);
            window.dispatchEvent(new PopStateEvent('popstate'));
          }, ruta);
        }
        await expect.poll(() => new URL(page.url()).pathname, { timeout: 10_000 }).toBe(ruta);
        await page.waitForLoadState('networkidle', { timeout: 10_000 }).catch(() => {});
        await expect
          .poll(async () => (await page.locator('body').innerText()).trim().length, {
            timeout: 15_000,
            message: `Pantalla vacía en ${ruta}`,
          })
          .toBeGreaterThan(20);
        expect(page.url()).not.toContain('/login');
      });
    }

    await test.step('verificar endpoints Plan 10 (onboarding, flota TCO, preview membrete PDF)', async () => {
      const estadoOnboarding = await sesion.api.get<{
        checklist: Record<string, boolean>;
        porcentaje_completado: number;
      }>(`/core/empresas/${sesion.empresaId}/estado-onboarding/`);
      expect(estadoOnboarding.checklist && typeof estadoOnboarding.checklist === 'object').toBeTruthy();
      expect(typeof estadoOnboarding.porcentaje_completado).toBe('number');

      const flotaTco = await sesion.api.get<{ total_unidades: number }>(
        '/flota/unidades/tco-resumen/',
      );
      expect(typeof flotaTco.total_unidades).toBe('number');

      const pdfResp = await page.request.get(
        `/api/core/empresas/${sesion.empresaId}/preview-membrete-pdf/`,
        { headers: { Authorization: `Bearer ${sesion.api.access}` } },
      );
      expect(pdfResp.status()).toBe(200);
      expect(pdfResp.headers()['content-type'] ?? '').toContain('application/pdf');
      const pdfBytes = await pdfResp.body();
      expect(pdfBytes.subarray(0, 4).toString('ascii')).toBe('%PDF');
    });

    await test.step('verificar ruta pública /portal/cliente sin errores 5xx o pageerror', async () => {
      await page.goto('/portal/cliente', { waitUntil: 'domcontentloaded' });
      await page.waitForLoadState('networkidle', { timeout: 10_000 }).catch(() => {});
      const texto = await page.locator('body').innerText();
      expect(texto.trim().length, 'Pantalla vacía en /portal/cliente').toBeGreaterThan(15);
    });

    expect(erroresJs, `Errores JS detectados:\n${erroresJs.join('\n')}`).toEqual([]);
    expect(erroresApi5xx, `Respuestas API >= 500:\n${erroresApi5xx.join('\n')}`).toEqual([]);
  });
});
