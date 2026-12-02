import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  postForm: vi.fn(),
}));

import { get, post, postForm } from '../services/api';
import { bancosExtractosService } from '../services/bancosExtractosService';

describe('bancosExtractosService', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('lista extractos, importa archivo multipart y consulta saldos consolidados', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 1, next: null, previous: null, results: [{ id: 'ex-1' }] });
    const list = await bancosExtractosService.listarExtractos({
      empresa: 'emp-1',
      cuenta: 'cta-1',
      formato_banco: 'BANESCO',
      page: 2,
    });
    expect(get).toHaveBeenCalledWith(
      '/tesoreria/extractos-bancarios/?empresa=emp-1&cuenta=cta-1&formato_banco=BANESCO&page=2',
    );
    expect(list.results).toHaveLength(1);

    vi.mocked(get).mockResolvedValueOnce([{ id: 'ex-2' }]);
    const flat = await bancosExtractosService.listarExtractos();
    expect(flat.count).toBe(1);

    const file = new File(['fecha,monto\n2026-12-01,100'], 'banesco.xlsx');
    vi.mocked(postForm).mockResolvedValueOnce({ lineas_nuevas: 5, cuadra: true });
    const imp = await bancosExtractosService.importarExtracto({
      empresa: 'emp-1',
      cuenta_bancaria: 'cta-1',
      formato_banco: 'BANESCO',
      archivo: file,
    });
    expect(postForm).toHaveBeenCalledWith('/tesoreria/extractos-bancarios/importar/', expect.any(FormData));
    expect(imp.lineas_nuevas).toBe(5);

    vi.mocked(postForm).mockResolvedValueOnce({ lineas_nuevas: 2, cuadra: false });
    await bancosExtractosService.importarExtracto({ cuenta_bancaria: 'cta-1', archivo: file });

    vi.mocked(get).mockResolvedValueOnce({ total_usd: '100.00', total_ves: '5200.00', cuentas: [] });
    await bancosExtractosService.saldosConsolidados({ empresa: 'emp-1', cuenta: 'cta-1' });
    expect(get).toHaveBeenCalledWith('/tesoreria/extractos-bancarios/saldos-consolidados/?empresa=emp-1&cuenta=cta-1');

    await bancosExtractosService.saldosConsolidados();
    expect(get).toHaveBeenCalledWith('/tesoreria/extractos-bancarios/saldos-consolidados/');
  });

  it('lista/genera/decide propuestas de conciliación y consulta bitácora', async () => {
    vi.mocked(get).mockResolvedValueOnce({ results: null });
    const props = await bancosExtractosService.listarPropuestas({
      empresa: 'emp-1',
      cuenta: 'cta-1',
      estado: 'PENDIENTE',
      page: 3,
    });
    expect(get).toHaveBeenCalledWith(
      '/tesoreria/propuestas-conciliacion/?empresa=emp-1&cuenta=cta-1&estado=PENDIENTE&page=3',
    );
    expect(props).toEqual({ count: 0, next: null, previous: null, results: [] });

    vi.mocked(get).mockResolvedValueOnce([{ id: 'pr-1' }]);
    expect((await bancosExtractosService.listarPropuestas()).count).toBe(1);

    vi.mocked(post).mockResolvedValueOnce({ nuevas: 4, actualizadas: 1 });
    await bancosExtractosService.generarPropuestas({ cuenta_bancaria: 'cta-1', desde: '2026-12-01' });
    expect(post).toHaveBeenCalledWith(
      '/tesoreria/propuestas-conciliacion/generar/',
      expect.objectContaining({ cuenta_bancaria: 'cta-1', desde: '2026-12-01' }),
    );

    vi.mocked(post).mockResolvedValueOnce({ id: 'pr-1', estado: 'APROBADA' });
    await bancosExtractosService.decidirPropuesta('pr-1', { accion: 'APROBAR', comentario: 'OK' });
    expect(post).toHaveBeenCalledWith(
      '/tesoreria/propuestas-conciliacion/pr-1/decidir/',
      { accion: 'APROBAR', comentario: 'OK' },
    );

    vi.mocked(get).mockResolvedValueOnce({ count: 1, results: [{ id: 'dec-1' }] });
    const bit = await bancosExtractosService.listarBitacora({
      empresa: 'emp-1',
      propuesta: 'pr-1',
      accion: 'APROBAR',
    });
    expect(get).toHaveBeenCalledWith(
      '/tesoreria/propuestas-conciliacion/bitacora/?empresa=emp-1&propuesta=pr-1&accion=APROBAR',
    );
    expect(bit).toHaveLength(1);

    vi.mocked(get).mockResolvedValueOnce([]);
    await bancosExtractosService.listarBitacora();
    expect(get).toHaveBeenCalledWith('/tesoreria/propuestas-conciliacion/bitacora/');
  });
});
