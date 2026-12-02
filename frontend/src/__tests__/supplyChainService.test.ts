import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
}));

import { del, get, patch, post } from '../services/api';
import {
  conteosInventarioService,
  costosDestinoService,
  threeWayMatchingService,
  transferenciasTransitoService,
} from '../services/supplyChainService';

describe('supplyChainService', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('costosDestinoService cubre CRUD, filtros, líneas, aplicar (idempotent) y anular', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 1, next: null, previous: null, results: [{ id_costo_destino: 'cd-1' }] });
    const resList = await costosDestinoService.listPaginated({
      estado: 'BORRADOR',
      ambito: 'FISCAL',
      search: 'IMP-1',
      page: 2,
    });
    expect(get).toHaveBeenCalledWith(
      '/compras/costos-destino/?estado=BORRADOR&ambito=FISCAL&search=IMP-1&page=2',
    );
    expect(resList.results).toHaveLength(1);

    vi.mocked(get).mockResolvedValueOnce([{ id_costo_destino: 'cd-2' }]);
    const resArr = await costosDestinoService.listPaginated();
    expect(resArr.count).toBe(1);

    vi.mocked(post).mockResolvedValue({ id_costo_destino: 'cd-1' });
    await costosDestinoService.create({
      id_recepcion: 'rec-1',
      numero_documento: 'CD-001',
      fecha: '2026-12-01',
      metodo_prorrateo: 'VALOR',
      ambito: 'FISCAL',
    });
    expect(post).toHaveBeenCalledWith('/compras/costos-destino/', expect.objectContaining({ numero_documento: 'CD-001' }));

    vi.mocked(patch).mockResolvedValue({ id_costo_destino: 'cd-1' });
    await costosDestinoService.update('cd-1', { observaciones: 'Editado' });
    expect(patch).toHaveBeenCalledWith('/compras/costos-destino/cd-1/', { observaciones: 'Editado' });

    await costosDestinoService.remove('cd-1');
    expect(del).toHaveBeenCalledWith('/compras/costos-destino/cd-1/');

    await costosDestinoService.agregarLinea({
      id_costo_destino: 'cd-1',
      concepto: 'FLETE',
      descripcion: 'Flete marítimo',
      monto: '250.0000',
    });
    expect(post).toHaveBeenCalledWith(
      '/compras/lineas-costo-destino/',
      expect.objectContaining({ concepto: 'FLETE' }),
    );

    await costosDestinoService.eliminarLinea('lin-1');
    expect(del).toHaveBeenCalledWith('/compras/lineas-costo-destino/lin-1/');

    await costosDestinoService.aplicar('cd-1');
    expect(post).toHaveBeenCalledWith(
      '/compras/costos-destino/cd-1/aplicar/',
      {},
      expect.objectContaining({ headers: expect.objectContaining({ 'Idempotency-Key': expect.any(String) }) }),
    );

    await costosDestinoService.anular('cd-1');
    expect(post).toHaveBeenCalledWith('/compras/costos-destino/cd-1/anular/', {});
  });

  it('threeWayMatchingService lista facturas/recepciones y valida matching', async () => {
    vi.mocked(get).mockResolvedValueOnce({ count: 1, results: [{ id_factura_compra: 'fc-1' }] });
    expect(await threeWayMatchingService.listarFacturasCompra()).toHaveLength(1);

    vi.mocked(get).mockResolvedValueOnce([{ id_recepcion: 'rec-1' }]);
    expect(await threeWayMatchingService.listarRecepcionesMercancia()).toHaveLength(1);

    vi.mocked(post).mockResolvedValueOnce({ estado: 'CONFORME', aprobable_automaticamente: true });
    const match = await threeWayMatchingService.validar('fc-1', { tolerancia_precio_pct: '2.00' });
    expect(post).toHaveBeenCalledWith('/compras/facturas-compra/fc-1/validar-three-way-matching/', {
      tolerancia_precio_pct: '2.00',
    });
    expect(match.estado).toBe('CONFORME');

    await threeWayMatchingService.validar('fc-1');
    expect(post).toHaveBeenCalledWith('/compras/facturas-compra/fc-1/validar-three-way-matching/', {});
  });

  it('transferenciasTransitoService y conteosInventarioService cubren flujos completos e idempotencia', async () => {
    vi.mocked(get).mockResolvedValue({ results: null });
    const empty = await transferenciasTransitoService.listPaginated();
    expect(empty).toEqual({ count: 0, next: null, previous: null, results: [] });

    vi.mocked(post).mockResolvedValue({ id_transferencia_transito: 'tr-1' });
    await transferenciasTransitoService.despachar({
      id_almacen_origen: 'a1',
      id_almacen_destino: 'a2',
      items: [{ producto: 'p1', cantidad: '5.0000' }],
    });
    expect(post).toHaveBeenCalledWith(
      '/almacenes/transferencias-transito/despachar/',
      expect.any(Object),
      expect.objectContaining({ headers: expect.objectContaining({ 'Idempotency-Key': expect.any(String) }) }),
    );

    await transferenciasTransitoService.recibir('tr-1');
    expect(post).toHaveBeenCalledWith(
      '/almacenes/transferencias-transito/tr-1/recibir/',
      {},
      expect.objectContaining({ headers: expect.objectContaining({ 'Idempotency-Key': expect.any(String) }) }),
    );

    await transferenciasTransitoService.cancelar('tr-1');
    expect(post).toHaveBeenCalledWith('/almacenes/transferencias-transito/tr-1/cancelar/', {});

    vi.mocked(get).mockResolvedValueOnce([{ id_conteo: 'ct-1' }]);
    expect((await conteosInventarioService.listPaginated({ estado: 'EN_PROGRESO' })).results).toHaveLength(1);

    await conteosInventarioService.create({ id_almacen: 'a1', tipo_conteo: 'CICLICO', ambito: 'GERENCIAL' });
    await conteosInventarioService.escanear('ct-1', { codigo: 'SKU-1', cantidad: '3.0000', modo: 'INCREMENTAL' });
    await conteosInventarioService.enviarAprobacion('ct-1');
    await conteosInventarioService.aprobarAplicar('ct-1');
    expect(post).toHaveBeenCalledWith(
      '/inventario/conteos-inventario/ct-1/aprobar-aplicar/',
      {},
      expect.objectContaining({ headers: expect.objectContaining({ 'Idempotency-Key': expect.any(String) }) }),
    );
    await conteosInventarioService.anular('ct-1');
    expect(post).toHaveBeenCalledWith('/inventario/conteos-inventario/ct-1/anular/', {});
  });
});
