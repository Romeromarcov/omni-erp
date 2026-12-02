import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
}));

import { del, get, patch, post } from '../services/api';
import { reglasPrecioService } from '../services/reglasPrecioService';

beforeEach(() => {
  vi.clearAllMocks();
});

describe('reglasPrecioService', () => {
  it('listPaginated soporta filtros opcionales y respuestas DRF o array plano', async () => {
    vi.mocked(get)
      .mockResolvedValueOnce({ count: 1, next: null, previous: null, results: [{ id_regla: 'r1' }] })
      .mockResolvedValueOnce([{ id_regla: 'r2' }]);

    const p1 = await reglasPrecioService.listPaginated({
      tipo_factor: 'BRECHA_CAMBIARIA',
      modo_calculo: 'BRECHA_TASA',
      activo: 'true',
      search: 'VES',
      page: 2,
      page_size: 25,
    });
    expect(get).toHaveBeenNthCalledWith(
      1,
      '/ventas/reglas-precio-dinamico/?tipo_factor=BRECHA_CAMBIARIA&modo_calculo=BRECHA_TASA&activo=true&search=VES&page=2&page_size=25',
    );
    expect(p1.count).toBe(1);

    const p2 = await reglasPrecioService.listPaginated();
    expect(get).toHaveBeenNthCalledWith(2, '/ventas/reglas-precio-dinamico/?page_size=20');
    expect(p2.results).toEqual([{ id_regla: 'r2' }]);
  });

  it('create, update, delete y cotizar invocan las rutas REST exactas', async () => {
    vi.mocked(post)
      .mockResolvedValueOnce({ id_regla: 'r1', codigo: 'R-01' })
      .mockResolvedValueOnce({ precio_base: '10.00', precio_final: '11.50', brecha_cambiaria_pct: '15.00' });
    vi.mocked(patch).mockResolvedValueOnce({ id_regla: 'r1', activo: false });
    vi.mocked(del).mockResolvedValueOnce(undefined);

    await reglasPrecioService.create({
      nombre: 'Brecha VES',
      codigo: 'R-01',
      tipo_factor: 'BRECHA_CAMBIARIA',
      modo_calculo: 'BRECHA_TASA',
      valor_factor: '1.000000',
    });
    expect(post).toHaveBeenNthCalledWith(1, '/ventas/reglas-precio-dinamico/', {
      nombre: 'Brecha VES',
      codigo: 'R-01',
      tipo_factor: 'BRECHA_CAMBIARIA',
      modo_calculo: 'BRECHA_TASA',
      valor_factor: '1.000000',
    });

    await reglasPrecioService.update('r1', { activo: false });
    expect(patch).toHaveBeenCalledWith('/ventas/reglas-precio-dinamico/r1/', { activo: false });

    await reglasPrecioService.delete('r1');
    expect(del).toHaveBeenCalledWith('/ventas/reglas-precio-dinamico/r1/');

    const sim = await reglasPrecioService.cotizar({
      id_producto: 'prod-1',
      cantidad: '2.0000',
      moneda_pago: 'VES',
      tipo_tasa_referencia: 'PARALELA',
    });
    expect(post).toHaveBeenNthCalledWith(2, '/ventas/reglas-precio-dinamico/cotizar/', {
      id_producto: 'prod-1',
      cantidad: '2.0000',
      moneda_pago: 'VES',
      tipo_tasa_referencia: 'PARALELA',
    });
    expect(sim.brecha_cambiaria_pct).toBe('15.00');
  });
});
