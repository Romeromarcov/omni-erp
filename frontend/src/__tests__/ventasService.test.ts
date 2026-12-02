import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  fetcher: vi.fn(),
  fetchBlob: vi.fn(),
}));

import { get, post, patch, fetcher, fetchBlob } from '../services/api';
import { IDEMPOTENCY_HEADER } from '../lib/idempotency';
import {
  cotizacionService,
  pedidoService,
  notaVentaService,
  facturaFiscalService,
  notaCreditoVentaService,
  notaCreditoFiscalService,
  notaDebitoFiscalService,
  devolucionVentaService,
} from '../services/ventas';

const mockGet = get as unknown as ReturnType<typeof vi.fn>;
const mockPost = post as unknown as ReturnType<typeof vi.fn>;
const mockPatch = patch as unknown as ReturnType<typeof vi.fn>;
const mockFetcher = fetcher as unknown as ReturnType<typeof vi.fn>;

beforeEach(() => {
  mockGet.mockReset();
  mockPost.mockReset();
  mockPatch.mockReset();
  mockFetcher.mockReset();
});

describe('BaseVentasService (vía cotizacionService)', () => {
  it('getAll desempaqueta respuesta paginada a lista', async () => {
    mockGet.mockResolvedValueOnce({ count: 1, next: null, previous: null, results: [{ id: 'c1' }] });
    const res = await cotizacionService.getAll();

    expect(mockGet).toHaveBeenCalledWith('/ventas/cotizaciones/');
    expect(res).toEqual([{ id: 'c1' }]);
  });

  it('getAll acepta respuesta como array plano', async () => {
    mockGet.mockResolvedValueOnce([{ id: 'c1' }, { id: 'c2' }]);
    const res = await cotizacionService.getAll();
    expect(res).toHaveLength(2);
  });

  it('getAllPaginated pasa page y page_size y devuelve la página tal cual', async () => {
    const page = { count: 40, next: 'x', previous: null, results: [{ id: 'c1' }] };
    mockGet.mockResolvedValueOnce(page);
    const res = await cotizacionService.getAllPaginated(2, 10);

    expect(mockGet).toHaveBeenCalledWith('/ventas/cotizaciones/?page=2&page_size=10');
    expect(res).toEqual(page);
  });

  it('getAllPaginated normaliza una respuesta no paginada (array) a página sintética', async () => {
    mockGet.mockResolvedValueOnce([{ id: 'c1' }]);
    const res = await cotizacionService.getAllPaginated();

    expect(mockGet).toHaveBeenCalledWith('/ventas/cotizaciones/?page=1&page_size=20');
    expect(res).toEqual({ count: 1, next: null, previous: null, results: [{ id: 'c1' }] });
  });

  it('getAllPaginated normaliza una respuesta inválida a página vacía', async () => {
    mockGet.mockResolvedValueOnce(null);
    const res = await cotizacionService.getAllPaginated();
    expect(res).toEqual({ count: 0, next: null, previous: null, results: [] });
  });

  it('getById, create, update y delete usan los verbos y URLs correctos', async () => {
    mockGet.mockResolvedValueOnce({ id: 'c1' });
    await cotizacionService.getById('c1');
    expect(mockGet).toHaveBeenCalledWith('/ventas/cotizaciones/c1/');

    mockPost.mockResolvedValueOnce({ id: 'c2' });
    await cotizacionService.create({ observaciones: 'x' });
    expect(mockPost).toHaveBeenCalledWith('/ventas/cotizaciones/', { observaciones: 'x' });

    mockPatch.mockResolvedValueOnce({ id: 'c1' });
    await cotizacionService.update('c1', { observaciones: 'y' });
    expect(mockPatch).toHaveBeenCalledWith('/ventas/cotizaciones/c1/', { observaciones: 'y' });

    mockFetcher.mockResolvedValueOnce(undefined);
    await cotizacionService.delete('c1');
    expect(mockFetcher).toHaveBeenCalledWith('/ventas/cotizaciones/c1/', { method: 'DELETE' });
  });
});

const idempotencyHeaders = {
  headers: { [IDEMPOTENCY_HEADER]: expect.any(String) },
};

describe('acciones específicas de cada documento de venta', () => {
  it('cotización: convertirAPedido y getByCliente', async () => {
    mockPost.mockResolvedValueOnce({ id: 'p1' });
    await cotizacionService.convertirAPedido('c1', { id_sucursal: 's1' });
    expect(mockPost).toHaveBeenCalledWith(
      '/ventas/cotizaciones/c1/convertir-pedido/',
      { id_sucursal: 's1' },
      idempotencyHeaders,
    );

    mockGet.mockResolvedValueOnce([]);
    await cotizacionService.getByCliente('cli-1');
    expect(mockGet).toHaveBeenCalledWith('/ventas/cotizaciones/?id_cliente=cli-1');
  });

  it('pedido: convertirANotaVenta, getByCliente y agregarPago con el payload de dinero intacto', async () => {
    mockPost.mockResolvedValueOnce({ id: 'nv1' });
    await pedidoService.convertirANotaVenta('p1', {});
    expect(mockPost).toHaveBeenCalledWith('/ventas/pedidos/p1/convertir-nota-venta/', {}, idempotencyHeaders);

    mockGet.mockResolvedValueOnce([]);
    await pedidoService.getByCliente('cli-1');
    expect(mockGet).toHaveBeenCalledWith('/ventas/pedidos/?id_cliente=cli-1');

    const pago = { metodo: 'efectivo', moneda: 'USD', monto: 12.5, tasa: 36.5, referencia: 'r-1' };
    mockPost.mockResolvedValueOnce({ id: 'p1' });
    await pedidoService.agregarPago('p1', pago);
    expect(mockPost).toHaveBeenCalledWith('/ventas/pedidos/p1/agregar-pago/', pago);
  });

  it('pedido: confirmar envia almacen_id al endpoint confirmar', async () => {
    mockPost.mockResolvedValueOnce({ estado: 'APROBADO', reservas_creadas: 1, cxc_generada: true });
    const res = await pedidoService.confirmar('p1', 'alm-1');
    expect(mockPost).toHaveBeenCalledWith(
      '/ventas/pedidos/p1/confirmar/',
      { almacen_id: 'alm-1' },
      idempotencyHeaders,
    );
    expect(res.estado).toBe('APROBADO');
  });

  it('nota de venta: convertirAFactura y getByCliente', async () => {
    mockPost.mockResolvedValueOnce({ id: 'f1' });
    await notaVentaService.convertirAFactura('nv1', { serie: 'A' });
    expect(mockPost).toHaveBeenCalledWith(
      '/ventas/notas-venta/nv1/convertir-factura/',
      { serie: 'A' },
      idempotencyHeaders,
    );

    mockGet.mockResolvedValueOnce([]);
    await notaVentaService.getByCliente('cli-1');
    expect(mockGet).toHaveBeenCalledWith('/ventas/notas-venta/?id_cliente=cli-1');
  });

  it('factura fiscal: generarNotaCredito fusiona motivo con data extra', async () => {
    mockPost.mockResolvedValueOnce({ id: 'nc1' });
    await facturaFiscalService.generarNotaCredito('f1', 'devolución parcial', { monto: '10.00' });
    expect(mockPost).toHaveBeenCalledWith('/ventas/facturas-fiscales/f1/generar-nota-credito/', {
      motivo: 'devolución parcial',
      monto: '10.00',
    });

    mockGet.mockResolvedValueOnce([]);
    await facturaFiscalService.getByCliente('cli-1');
    expect(mockGet).toHaveBeenCalledWith('/ventas/facturas-fiscales/?id_cliente=cli-1');
  });

  it('notas de crédito (venta y fiscal): aplicar', async () => {
    mockPost.mockResolvedValue({ id: 'nc' });
    await notaCreditoVentaService.aplicar('ncv1');
    expect(mockPost).toHaveBeenCalledWith('/ventas/notas-credito-venta/ncv1/aplicar/', {}, idempotencyHeaders);

    await notaCreditoFiscalService.aplicar('ncf1');
    expect(mockPost).toHaveBeenCalledWith('/ventas/notas-credito-fiscal/ncf1/aplicar/', {}, idempotencyHeaders);
  });

  it('devolución de venta: procesar y generarNotaCredito', async () => {
    mockPost.mockResolvedValue({ id: 'dv1' });
    await devolucionVentaService.procesar('dv1');
    expect(mockPost).toHaveBeenCalledWith('/ventas/devoluciones-venta/dv1/procesar/', {}, idempotencyHeaders);

    await devolucionVentaService.generarNotaCredito('dv1');
    expect(mockPost).toHaveBeenCalledWith(
      '/ventas/devoluciones-venta/dv1/generar-nota-credito/',
      {},
      idempotencyHeaders,
    );
  });

  it('propaga errores HTTP sin transformarlos', async () => {
    mockPost.mockRejectedValueOnce(new Error('HTTP 400'));
    await expect(pedidoService.agregarPago('p1', { metodo: 'x', moneda: 'USD', monto: 1, tasa: 1 }))
      .rejects.toThrow('HTTP 400');
  });

  it('cotización, pedido y nota de venta descargan PDF autenticado', async () => {
    vi.mocked(fetchBlob).mockResolvedValue(new Blob(['%PDF-']));
    Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:vta'), configurable: true });
    Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true });
    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined);

    await cotizacionService.descargarPdf('c1', 'COT-01');
    await pedidoService.descargarPdf('p1', 'PED-01');
    await notaVentaService.descargarPdf('nv1', 'NV-01');

    expect(fetchBlob).toHaveBeenNthCalledWith(1, '/ventas/cotizaciones/c1/pdf/', { headers: { Accept: '*/*' } });
    expect(fetchBlob).toHaveBeenNthCalledWith(2, '/ventas/pedidos/p1/pdf/', { headers: { Accept: '*/*' } });
    expect(fetchBlob).toHaveBeenNthCalledWith(3, '/ventas/notas-venta/nv1/pdf/', { headers: { Accept: '*/*' } });
    clickSpy.mockRestore();
  });

  it('notaVentaService.getAllPaginated soporta filtro ambito y normaliza respuestas', async () => {
    mockGet
      .mockResolvedValueOnce({ count: 1, next: null, previous: null, results: [{ id_nota_venta: 'nv1' }] })
      .mockResolvedValueOnce([{ id_nota_venta: 'nv2' }])
      .mockResolvedValueOnce(null);

    const p1 = await notaVentaService.getAllPaginated(2, 15, 'GERENCIAL');
    expect(mockGet).toHaveBeenNthCalledWith(1, '/ventas/notas-venta/?page=2&page_size=15&ambito=GERENCIAL');
    expect(p1.count).toBe(1);

    const p2 = await notaVentaService.getAllPaginated();
    expect(mockGet).toHaveBeenNthCalledWith(2, '/ventas/notas-venta/?page=1&page_size=20');
    expect(p2.results).toEqual([{ id_nota_venta: 'nv2' }]);

    const p3 = await notaVentaService.getAllPaginated(1, 20, 'FISCAL');
    expect(p3.results).toEqual([]);
  });

  it('notaDebitoFiscalService cubre getFilteredPaginated, emitir, createDetalle y deleteDetalle', async () => {
    mockGet
      .mockResolvedValueOnce({ count: 1, next: null, previous: null, results: [{ id_nota_debito_fiscal: 'nd1' }] })
      .mockResolvedValueOnce([{ id_nota_debito_fiscal: 'nd2' }]);
    mockPost
      .mockResolvedValueOnce({ nota_debito: { id_nota_debito_fiscal: 'nd1' }, cxc_id: 'cxc1' })
      .mockResolvedValueOnce({ id_detalle_nota_debito: 'det1' });
    mockFetcher.mockResolvedValueOnce(undefined);

    const r1 = await notaDebitoFiscalService.getFilteredPaginated(1, 20, {
      estado: 'BORRADOR',
      motivo: 'AJUSTE_PRECIO',
      search: 'ND',
    });
    expect(mockGet).toHaveBeenNthCalledWith(
      1,
      '/ventas/notas-debito-fiscales/?page=1&page_size=20&estado=BORRADOR&motivo=AJUSTE_PRECIO&search=ND',
    );
    expect(r1.count).toBe(1);

    const r2 = await notaDebitoFiscalService.getFilteredPaginated();
    expect(mockGet).toHaveBeenNthCalledWith(2, '/ventas/notas-debito-fiscales/?page=1&page_size=20');
    expect(r2.results).toEqual([{ id_nota_debito_fiscal: 'nd2' }]);

    await notaDebitoFiscalService.emitir('nd1');
    expect(mockPost).toHaveBeenNthCalledWith(1, '/ventas/notas-debito-fiscales/nd1/emitir/', {}, idempotencyHeaders);

    await notaDebitoFiscalService.createDetalle({
      id_nota_debito_fiscal: 'nd1',
      descripcion: 'Cargo mora',
      cantidad: '1.0000',
      precio_unitario: '10.0000',
      alicuota_iva: '16.00',
      subtotal: '10.0000',
      monto_impuesto: '1.6000',
      total_linea: '11.6000',
    });
    expect(mockPost).toHaveBeenNthCalledWith(
      2,
      '/ventas/detalles-nota-debito-fiscal/',
      expect.objectContaining({ id_nota_debito_fiscal: 'nd1', descripcion: 'Cargo mora' }),
    );

    await notaDebitoFiscalService.deleteDetalle('det1');
    expect(mockFetcher).toHaveBeenCalledWith('/ventas/detalles-nota-debito-fiscal/det1/', { method: 'DELETE' });
  });

  it('pedidoService.confirmar soporta validar_credito/omitir_bloqueo_credito y evaluarCredito', async () => {
    mockPost.mockResolvedValueOnce({ estado: 'APROBADO', reservas_creadas: 1, cxc_generada: true });
    mockGet.mockResolvedValueOnce({ pedido_id: 'p1', bloqueado: false, saldo_pendiente: '0.00' });

    await pedidoService.confirmar('p1', 'alm-1', {
      validar_credito: true,
      omitir_bloqueo_credito: false,
    });
    expect(mockPost).toHaveBeenCalledWith(
      '/ventas/pedidos/p1/confirmar/',
      { almacen_id: 'alm-1', validar_credito: true, omitir_bloqueo_credito: false },
      idempotencyHeaders,
    );

    const ev = await pedidoService.evaluarCredito('p1');
    expect(mockGet).toHaveBeenCalledWith('/ventas/pedidos/p1/evaluar-credito/');
    expect(ev.bloqueado).toBe(false);
  });
});
