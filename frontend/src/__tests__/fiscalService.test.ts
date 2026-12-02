import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../services/api', () => ({
  get: vi.fn(),
  put: vi.fn(),
  post: vi.fn(),
  del: vi.fn(),
  fetchText: vi.fn(),
  fetchBlob: vi.fn(),
}));

import { del, get, post, fetchText, fetchBlob } from '../services/api';
import {
  conceptoIslrService,
  imprentaDigitalService,
  libroInventarioArt177Service,
  libroService,
  periodoFiscalService,
  retencionIslrService,
  retencionIvaService,
  tasaIVAService,
} from '../services/fiscalService';

const TXT_VENTAS = [
  'rif_emisor|rif_receptor|fecha|nro_ctrl|nro_fac|base_imponible|iva|total',
  'J123|V456|2026-06-01|0001|F001|100.00|16.00|116.00',
].join('\n');

beforeEach(() => {
  vi.clearAllMocks();
});

describe('libroService — descarga TXT con Accept compatible (no 406)', () => {
  // Regresión: el backend (APIView DRF con solo JSONRenderer) responde 406 si el
  // Accept es 'text/plain'. El frontend debe pedir '*/*' para que DRF acepte.
  it('fetchLibroVentasTxt usa Accept: */* (no text/plain)', async () => {
    vi.mocked(fetchText).mockResolvedValue(TXT_VENTAS);

    const entries = await libroService.fetchLibroVentasTxt('emp1', '2026-06');

    expect(fetchText).toHaveBeenCalledTimes(1);
    const [endpoint, options] = vi.mocked(fetchText).mock.calls[0];
    expect(endpoint).toBe('/fiscal/libro-ventas/?empresa=emp1&periodo=2026-06');
    expect(options?.headers).toEqual({ Accept: '*/*' });
    expect((options?.headers as Record<string, string>).Accept).not.toBe('text/plain');

    expect(entries).toHaveLength(1);
    expect(entries[0]).toMatchObject({ rif_emisor: 'J123', total: '116.00' });
  });

  it('fetchLibroComprasTxt usa Accept: */* (no text/plain)', async () => {
    vi.mocked(fetchText).mockResolvedValue(TXT_VENTAS);

    await libroService.fetchLibroComprasTxt('emp1', '2026-06');

    const [endpoint, options] = vi.mocked(fetchText).mock.calls[0];
    expect(endpoint).toBe('/fiscal/libro-compras/?empresa=emp1&periodo=2026-06');
    expect(options?.headers).toEqual({ Accept: '*/*' });
  });

  it('downloadLibroVentasTxt pide el blob con Accept: */*', async () => {
    const blob = new Blob([TXT_VENTAS], { type: 'text/plain' });
    vi.mocked(fetchBlob).mockResolvedValue(blob);

    // jsdom: stub de las APIs de descarga.
    const createObjectURL = vi.fn(() => 'blob:mock');
    const revokeObjectURL = vi.fn();
    Object.defineProperty(URL, 'createObjectURL', { value: createObjectURL, configurable: true });
    Object.defineProperty(URL, 'revokeObjectURL', { value: revokeObjectURL, configurable: true });
    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, 'click')
      .mockImplementation(() => undefined);

    await libroService.downloadLibroVentasTxt('emp1', '2026-06');

    const [endpoint, options] = vi.mocked(fetchBlob).mock.calls[0];
    expect(endpoint).toBe('/fiscal/libro-ventas/?empresa=emp1&periodo=2026-06');
    expect(options?.headers).toEqual({ Accept: '*/*' });
    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:mock');

    clickSpy.mockRestore();
  });

  it('downloadLibroComprasTxt pide el blob con Accept: */*', async () => {
    const blob = new Blob([TXT_VENTAS], { type: 'text/plain' });
    vi.mocked(fetchBlob).mockResolvedValue(blob);

    Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:mock'), configurable: true });
    Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true });
    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, 'click')
      .mockImplementation(() => undefined);

    await libroService.downloadLibroComprasTxt('emp1', '2026-06');

    const [endpoint, options] = vi.mocked(fetchBlob).mock.calls[0];
    expect(endpoint).toBe('/fiscal/libro-compras/?empresa=emp1&periodo=2026-06');
    expect(options?.headers).toEqual({ Accept: '*/*' });

    clickSpy.mockRestore();
  });

  it('downloadLibroVentasPdf y downloadLibroComprasPdf descargan PDFs autenticados', async () => {
    const blob = new Blob(['%PDF-'], { type: 'application/pdf' });
    vi.mocked(fetchBlob).mockResolvedValue(blob);
    Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:pdf'), configurable: true });
    Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true });
    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined);

    await libroService.downloadLibroVentasPdf('emp1', '2026-06');
    await libroService.downloadLibroComprasPdf('emp1', '2026-06');

    expect(fetchBlob).toHaveBeenNthCalledWith(1, '/fiscal/libro-ventas-pdf/?empresa=emp1&periodo=2026-06', {
      headers: { Accept: '*/*' },
    });
    expect(fetchBlob).toHaveBeenNthCalledWith(2, '/fiscal/libro-compras-pdf/?empresa=emp1&periodo=2026-06', {
      headers: { Accept: '*/*' },
    });
    clickSpy.mockRestore();
  });

  it('tasaIVAService.delete llama DELETE en /fiscal/tasas-iva/{id}/', async () => {
    vi.mocked(del).mockResolvedValueOnce(undefined);
    await tasaIVAService.delete('tasa-1');
    expect(del).toHaveBeenCalledWith('/fiscal/tasas-iva/tasa-1/');
  });
});

describe('SENIAT 360° services (PR-10.6)', () => {
  it('conceptoIslrService.list soporta filtro opcional tipoPersona', async () => {
    vi.mocked(get)
      .mockResolvedValueOnce({ results: [{ id: 'c1', codigo: '001' }] })
      .mockResolvedValueOnce([{ id: 'c2', codigo: '002' }]);

    const all = await conceptoIslrService.list();
    expect(get).toHaveBeenNthCalledWith(1, '/fiscal/conceptos-islr/?page_size=200');
    expect(all).toHaveLength(1);

    const pnj = await conceptoIslrService.list('PNR');
    expect(get).toHaveBeenNthCalledWith(
      2,
      '/fiscal/conceptos-islr/?page_size=200&tipo_persona_fiscal=PNR',
    );
    expect(pnj).toHaveLength(1);
  });

  it('retencionIvaService cubre list, emitir, anular, descargarPdf y exportarTxt', async () => {
    vi.mocked(get)
      .mockResolvedValueOnce({ results: [{ id_comprobante: 'iva-1' }] })
      .mockResolvedValueOnce([{ id_comprobante: 'iva-2' }]);
    vi.mocked(post)
      .mockResolvedValueOnce({ id_comprobante: 'iva-1', numero_comprobante: '2026120001' })
      .mockResolvedValueOnce({ id_comprobante: 'iva-1', estado: 'ANULADO' });
    vi.mocked(fetchBlob).mockResolvedValue(new Blob(['ok']));
    Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:ret'), configurable: true });
    Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true });
    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined);

    const defList = await retencionIvaService.list();
    expect(defList).toHaveLength(1);
    expect(get).toHaveBeenNthCalledWith(1, '/fiscal/retenciones-iva/?page_size=100');

    const pagedIva = await retencionIvaService.listPaginated({
      periodo: '202612',
      estado: 'EMITIDO',
      tipo_operacion: 'COMPRA',
      search: 'J123',
      page: 2,
      page_size: 25,
    });
    expect(pagedIva.count).toBe(1);
    expect(get).toHaveBeenNthCalledWith(
      2,
      '/fiscal/retenciones-iva/?periodo=202612&estado=EMITIDO&tipo_operacion=COMPRA&search=J123&page=2&page_size=25',
    );

    await retencionIvaService.emitir({
      contacto: 'con-1',
      numero_documento: 'FAC-1',
      base_imponible: '100.00',
    });
    expect(post).toHaveBeenNthCalledWith(
      1,
      '/fiscal/retenciones-iva/emitir/',
      { contacto: 'con-1', numero_documento: 'FAC-1', base_imponible: '100.00' },
      expect.objectContaining({ headers: expect.any(Object) }),
    );

    await retencionIvaService.anular('iva-1');
    expect(post).toHaveBeenNthCalledWith(2, '/fiscal/retenciones-iva/iva-1/anular/', {});

    await retencionIvaService.descargarPdf('iva-1', '2026120001');
    await retencionIvaService.descargarPdf('iva-1');
    await retencionIvaService.exportarTxt('emp-1', '202612');
    expect(fetchBlob).toHaveBeenNthCalledWith(1, '/fiscal/retenciones-iva/iva-1/pdf/', { headers: { Accept: '*/*' } });
    expect(fetchBlob).toHaveBeenNthCalledWith(2, '/fiscal/retenciones-iva/iva-1/pdf/', { headers: { Accept: '*/*' } });
    expect(fetchBlob).toHaveBeenNthCalledWith(
      3,
      '/fiscal/retenciones-iva/exportar-txt/?id_empresa=emp-1&periodo=202612',
      { headers: { Accept: '*/*' } },
    );
    clickSpy.mockRestore();
  });

  it('retencionIslrService cubre list, emitir, anular, descargarPdf y exportarXml', async () => {
    vi.mocked(get)
      .mockResolvedValueOnce({ results: [] })
      .mockResolvedValueOnce([{ id_comprobante: 'islr-1' }]);
    vi.mocked(post)
      .mockResolvedValueOnce({ id_comprobante: 'islr-1' })
      .mockResolvedValueOnce({ id_comprobante: 'islr-1', estado: 'ANULADO' });
    vi.mocked(fetchBlob).mockResolvedValue(new Blob(['ok']));
    Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:islr'), configurable: true });
    Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true });
    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined);

    await retencionIslrService.list();
    const pagedIslr = await retencionIslrService.listPaginated({
      periodo: '202612',
      estado: 'EMITIDO',
      search: 'F1',
      page: 3,
      page_size: 50,
    });
    expect(pagedIslr.results).toHaveLength(1);
    expect(get).toHaveBeenNthCalledWith(1, '/fiscal/retenciones-islr/?page_size=100');
    expect(get).toHaveBeenNthCalledWith(
      2,
      '/fiscal/retenciones-islr/?periodo=202612&estado=EMITIDO&search=F1&page=3&page_size=50',
    );

    await retencionIslrService.emitir({
      contacto: 'con-1',
      concepto: 'conc-1',
      numero_factura: 'F-9',
      monto_operacion: '500.00',
    });
    expect(post).toHaveBeenNthCalledWith(
      1,
      '/fiscal/retenciones-islr/emitir/',
      { contacto: 'con-1', concepto: 'conc-1', numero_factura: 'F-9', monto_operacion: '500.00' },
      expect.objectContaining({ headers: expect.any(Object) }),
    );

    await retencionIslrService.anular('islr-1');
    expect(post).toHaveBeenNthCalledWith(2, '/fiscal/retenciones-islr/islr-1/anular/', {});

    await retencionIslrService.descargarPdf('islr-1', 'ISLR-01');
    await retencionIslrService.descargarPdf('islr-1');
    await retencionIslrService.exportarXml('emp-1', '202612');
    expect(fetchBlob).toHaveBeenNthCalledWith(1, '/fiscal/retenciones-islr/islr-1/pdf/', { headers: { Accept: '*/*' } });
    expect(fetchBlob).toHaveBeenNthCalledWith(2, '/fiscal/retenciones-islr/islr-1/pdf/', { headers: { Accept: '*/*' } });
    expect(fetchBlob).toHaveBeenNthCalledWith(
      3,
      '/fiscal/retenciones-islr/exportar-xml/?id_empresa=emp-1&periodo=202612',
      { headers: { Accept: '*/*' } },
    );
    clickSpy.mockRestore();
  });

  it('libroInventarioArt177Service, periodoFiscalService e imprentaDigitalService cubren todas sus ramas', async () => {
    vi.mocked(get)
      .mockResolvedValueOnce({ items: [], valor_total_fiscal: '0.0000' })
      .mockResolvedValueOnce({ items: [], valor_total_fiscal: '10.0000' })
      .mockResolvedValueOnce([{ año: 2026, mes: 12, cerrado: false, fecha_cierre: null }])
      .mockResolvedValueOnce({ results: [] })
      .mockResolvedValueOnce([{ id_emision: 'imp-1' }]);
    vi.mocked(post)
      .mockResolvedValueOnce({ detalle: 'Cerrado', cerrado: true })
      .mockResolvedValueOnce({ id_emision: 'imp-1', numero_control_asignado: '00-001' })
      .mockResolvedValueOnce({ id_emision: 'imp-1', estado: 'ANULADO' });

    await libroInventarioArt177Service.consultar('emp-1', { periodo: '2026-12' });
    await libroInventarioArt177Service.consultar('emp-1', { desde: '2026-12-01', hasta: '2026-12-31' });
    expect(get).toHaveBeenNthCalledWith(1, '/fiscal/libro-inventario-art177/?empresa=emp-1&periodo=2026-12');
    expect(get).toHaveBeenNthCalledWith(
      2,
      '/fiscal/libro-inventario-art177/?empresa=emp-1&desde=2026-12-01&hasta=2026-12-31',
    );

    await periodoFiscalService.list('emp-1');
    await periodoFiscalService.cerrar('emp-1', 2026, 12);
    expect(get).toHaveBeenNthCalledWith(3, '/fiscal/periodos-fiscales/?empresa=emp-1');
    expect(post).toHaveBeenNthCalledWith(1, '/fiscal/periodos-fiscales/2026/12/cerrar/?empresa=emp-1', {});

    await imprentaDigitalService.list();
    const pagedImp = await imprentaDigitalService.listPaginated({
      tipo_documento: 'FACTURA',
      search: 'F-1',
      page: 2,
      page_size: 20,
    });
    expect(pagedImp.results).toHaveLength(1);
    expect(get).toHaveBeenNthCalledWith(4, '/fiscal/imprenta-digital/?page_size=100');
    expect(get).toHaveBeenNthCalledWith(
      5,
      '/fiscal/imprenta-digital/?tipo_documento=FACTURA&search=F-1&page=2&page_size=20',
    );

    await imprentaDigitalService.emitir({
      tipo_documento: 'FACTURA',
      referencia_documento: 'FAC-001',
      proveedor: 'SIMULADO',
    });
    expect(post).toHaveBeenNthCalledWith(
      2,
      '/fiscal/imprenta-digital/emitir/',
      { tipo_documento: 'FACTURA', referencia_documento: 'FAC-001', proveedor: 'SIMULADO' },
      expect.objectContaining({ headers: expect.any(Object) }),
    );

    await imprentaDigitalService.anular('imp-1', 'Error');
    expect(post).toHaveBeenNthCalledWith(3, '/fiscal/imprenta-digital/imp-1/anular/', { motivo: 'Error' });
  });
});
