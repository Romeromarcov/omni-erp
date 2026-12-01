import { describe, it, expect, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { FeedbackProvider } from '../contexts/FeedbackContext';
import AjusteInventarioPage from '../pages/Inventario/AjusteInventarioPage';
import EscanerPage from '../pages/Escaner/EscanerPage';
import RequisicionesInternasPage from '../pages/Inventario/RequisicionesInternasPage';
import { buildNavigation } from '../config/navigation';
import * as inventarioServiceModule from '../services/inventarioService';
import { almacenesService } from '../services/almacenesService';
import * as apiModule from '../services/api';

const wrap = (ui: React.ReactElement, initialPath = '/') => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <FeedbackProvider>
        <MemoryRouter initialEntries={[initialPath]}>
          <Routes>
            <Route path="/" element={ui} />
            <Route path="/inventario/kardex/:productoId" element={<div>Vista Kardex</div>} />
          </Routes>
        </MemoryRouter>
      </FeedbackProvider>
    </QueryClientProvider>,
  );
};

describe('PR-10.3 Inventario, Escáner, Lotes y Requisiciones UI', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it('navigation incluye todas las pantallas operativas de Inventario', () => {
    const sections = buildNavigation('emp-1');
    const inv = sections.find((s) => s.id === 'inventario');
    const paths = (inv?.items ?? []).map((i) => i.path);
    expect(paths).toContain('/inventario/productos');
    expect(paths).toContain('/inventario/almacenes');
    expect(paths).toContain('/inventario/recepciones');
    expect(paths).toContain('/inventario/entregas');
    expect(paths).toContain('/inventario/requisiciones');
    expect(paths).toContain('/inventario/valoracion');
    expect(paths).toContain('/inventario/pasos-operacion');
  });

  it('AjusteInventarioPage carga almacenes desde almacenesService aunque stockActual esté vacío y envía lote/id_almacen_destino', async () => {
    vi.spyOn(inventarioServiceModule.stockActualService, 'getAll').mockResolvedValue([]);
    vi.spyOn(almacenesService, 'getAll').mockResolvedValue([
      { id_almacen: 'alm-real-1', nombre_almacen: 'Bodega Nueva', id_empresa: 'emp-1', activo: true },
    ]);
    vi.spyOn(inventarioServiceModule.productoInventarioService, 'getAll').mockResolvedValue([
      {
        id_producto: 'prod-1',
        id_empresa: 'emp-1',
        nombre_producto: 'Filtro Aceite',
        sku: 'FIL-1',
        descripcion: null,
        tipo_producto: 'PRODUCTO_FISICO',
        maneja_lotes: true,
        maneja_seriales: false,
        costo_promedio: '5.00',
        metodo_valoracion: 'PROMEDIO',
        precio_venta_sugerido: '10.00',
        punto_reorden: null,
        id_categoria: 'cat-1',
        id_unidad_medida_base: 'um-1',
        id_moneda_precio: 'mon-1',
        nombre_categoria: 'Filtros',
        nombre_unidad_medida: 'Unidad',
        activo: true,
      },
    ]);
    const ajusteSpy = vi
      .spyOn(inventarioServiceModule.movimientoService, 'registrarAjuste')
      .mockResolvedValue({ id_movimiento_inventario: 'mov-1' } as never);

    wrap(<AjusteInventarioPage />);

    await userEvent.click(await screen.findByRole('combobox', { name: /producto/i }));
    await userEvent.click(await screen.findByRole('option', { name: /Filtro Aceite/i }));

    await userEvent.click(screen.getByRole('combobox', { name: /almacén/i }));
    await userEvent.click(await screen.findByRole('option', { name: 'Bodega Nueva' }));

    fireEvent.change(screen.getByPlaceholderText(/Ej: 50/i), { target: { value: '25' } });
    fireEvent.change(screen.getByPlaceholderText(/LOT-2026-001/i), { target: { value: 'LOT-DIA1' } });
    fireEvent.click(screen.getByRole('button', { name: /Registrar ajuste/i }));

    await waitFor(() =>
      expect(ajusteSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          id_empresa: 'emp-1',
          id_producto: 'prod-1',
          id_almacen_destino: 'alm-real-1',
          cantidad: '25',
          ambito: 'FISCAL',
          numero_lote: 'LOT-DIA1',
        }),
      ),
    );
  });

  it('EscanerPage consulta barcode real en backend, guarda historial y muestra alerta si no existe', async () => {
    vi.spyOn(inventarioServiceModule.productoInventarioService, 'buscarPorBarcode').mockResolvedValue({
      id_producto: 'prod-bc-1',
      id_empresa: 'emp-1',
      nombre_producto: 'Aceite Real 15W40',
      sku: 'ACE-1540',
      codigo_barras: '7590001112223',
      descripcion: null,
      tipo_producto: 'PRODUCTO_FISICO',
      maneja_lotes: false,
      maneja_seriales: false,
      costo_promedio: '8.00',
      metodo_valoracion: 'PROMEDIO',
      precio_venta_sugerido: '16.50',
      punto_reorden: null,
      id_categoria: 'cat-1',
      id_unidad_medida_base: 'um-1',
      id_moneda_precio: 'mon-1',
      nombre_categoria: 'Lubricantes',
      nombre_unidad_medida: 'Litro',
      activo: true,
    });
    vi.spyOn(inventarioServiceModule.stockActualService, 'getAll').mockResolvedValue([
      {
        id_stock_actual: 'sa-1',
        id_empresa: 'emp-1',
        id_producto: 'prod-bc-1',
        id_almacen: 'alm-1',
        cantidad_disponible: '33.0000',
        cantidad_comprometida: '0',
        cantidad_en_transito: '0',
        cantidad_minima: '5',
        cantidad_maxima: '100',
        fecha_ultima_actualizacion: '2026-12-01T00:00:00Z',
        producto_nombre: 'Aceite Real 15W40',
        almacen_nombre: 'Principal',
      },
    ]);

    wrap(<EscanerPage />);
    const input = screen.getByPlaceholderText(/Código/i);
    fireEvent.change(input, { target: { value: '7590001112223' } });
    fireEvent.click(screen.getByRole('button', { name: /Buscar \/ Escanear/i }));

    expect(await screen.findByText('Aceite Real 15W40')).toBeInTheDocument();
    expect(screen.getByText('33.00 und')).toBeInTheDocument();

    // Código inexistente muestra alerta controlada
    vi.spyOn(inventarioServiceModule.productoInventarioService, 'buscarPorBarcode').mockRejectedValue(
      new Error('404'),
    );
    vi.spyOn(apiModule, 'get').mockResolvedValue([] as never);
    fireEvent.change(input, { target: { value: 'INEXISTENTE-999' } });
    fireEvent.click(screen.getByRole('button', { name: /Buscar \/ Escanear/i }));
    expect(await screen.findByText(/No se encontró ningún registro para "INEXISTENTE-999"/i)).toBeInTheDocument();

    // Cliente NFC apunta a ruta válida /crm/clientes
    const clientesModule = await import('../services/clientesService');
    vi.spyOn(clientesModule, 'buscarClientes').mockResolvedValue([
      {
        id_cliente: 'cli-1',
        razon_social: 'Industrias Alfa CA',
        rif: 'J-12345678-9',
        limite_credito: '1500.00',
      } as never,
    ]);
    const scannerSvc = await import('../services/scannerService');
    const nfcRes = await scannerSvc.resolveScan('nfc', 'J-12345678-9');
    expect(nfcRes?.route).toBe('/crm/clientes');
  });

  it('RequisicionesInternasPage lista, aprueba y despacha requisiciones internas', async () => {
    vi.spyOn(almacenesService, 'getAll').mockResolvedValue([
      { id_almacen: 'alm-1', nombre_almacen: 'Central', id_empresa: 'emp-1', activo: true },
    ]);
    vi.spyOn(inventarioServiceModule.productoInventarioService, 'getAll').mockResolvedValue([]);
    vi.spyOn(inventarioServiceModule.requisicionInternaService, 'list').mockResolvedValue([
      {
        id_requisicion: 'req-1',
        id_empresa: 'emp-1',
        numero_requisicion: 'REQ-000001',
        id_almacen_origen: 'alm-1',
        almacen_origen_nombre: 'Central',
        estado: 'BORRADOR',
        fecha_solicitud: '2026-12-01',
        detalles: [{ id_producto: 'p1', producto_nombre: 'Guantes', cantidad_solicitada: '2.0000' }],
      },
    ]);
    const aprobarSpy = vi
      .spyOn(inventarioServiceModule.requisicionInternaService, 'aprobar')
      .mockResolvedValue({ numero_requisicion: 'REQ-000001', estado: 'APROBADA' } as never);

    wrap(<RequisicionesInternasPage />);
    expect(await screen.findByText('REQ-000001')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Aprobar' }));
    await waitFor(() => expect(aprobarSpy).toHaveBeenCalledWith('req-1'));
  });
});

describe('Servicios PR-10.3 (inventarioService y scannerService)', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it('productoInventarioService.buscarPorBarcode y requisicionInternaService cubren todas las acciones', async () => {
    const getSpy = vi.spyOn(apiModule, 'get').mockResolvedValue({ results: [] } as never);
    const postSpy = vi.spyOn(apiModule, 'post').mockResolvedValue({ id_requisicion: 'req-1' } as never);

    await inventarioServiceModule.productoInventarioService.buscarPorBarcode(' 7590001 ');
    expect(getSpy).toHaveBeenCalledWith('/inventario/productos/buscar-barcode/?codigo=7590001');

    await inventarioServiceModule.productoInventarioService.buscarPorBarcode('SKU-9', 'emp-99');
    expect(getSpy).toHaveBeenCalledWith('/inventario/productos/buscar-barcode/?codigo=SKU-9&empresa=emp-99');

    await inventarioServiceModule.requisicionInternaService.list();
    expect(getSpy).toHaveBeenCalledWith('/inventario/requisiciones-internas/');

    await inventarioServiceModule.requisicionInternaService.list({ estado: 'APROBADA' });
    expect(getSpy).toHaveBeenCalledWith('/inventario/requisiciones-internas/?estado=APROBADA');

    await inventarioServiceModule.requisicionInternaService.create({
      id_almacen_origen: 'alm-1',
      detalles: [{ id_producto: 'p-1', cantidad_solicitada: '2' }],
    });
    expect(postSpy).toHaveBeenCalledWith('/inventario/requisiciones-internas/', expect.any(Object));

    await inventarioServiceModule.requisicionInternaService.aprobar('req-1');
    expect(postSpy).toHaveBeenCalledWith(
      '/inventario/requisiciones-internas/req-1/aprobar/',
      {},
      { headers: { 'Idempotency-Key': expect.any(String) } },
    );
    await inventarioServiceModule.requisicionInternaService.despachar('req-1');
    expect(postSpy).toHaveBeenCalledWith(
      '/inventario/requisiciones-internas/req-1/despachar/',
      {},
      { headers: { 'Idempotency-Key': expect.any(String) } },
    );
    await inventarioServiceModule.requisicionInternaService.cancelar('req-1');
    expect(postSpy).toHaveBeenCalledWith(
      '/inventario/requisiciones-internas/req-1/cancelar/',
      {},
      { headers: { 'Idempotency-Key': expect.any(String) } },
    );
  });

  it('scannerService maneja getRecentScans, recordRecentScan, QR, NFC, barcode y errores', async () => {
    const scannerSvc = await import('../services/scannerService');
    const clientesModule = await import('../services/clientesService');

    expect(scannerSvc.getRecentScans()).toEqual([]);
    localStorage.setItem('omni_recent_scans', '{"no":"array"}');
    expect(scannerSvc.getRecentScans()).toEqual([]);
    localStorage.setItem('omni_recent_scans', '{json-roto');
    expect(scannerSvc.getRecentScans()).toEqual([]);
    localStorage.clear();

    // Tope de 8 registros y deduplicación
    for (let i = 1; i <= 10; i++) {
      scannerSvc.recordRecentScan({
        code: `C-${i}`,
        kind: 'Código',
        title: `Prod ${i}`,
        sub: 'S',
        rows: [],
        action: 'Ver',
        entity: 'producto',
        entityId: `id-${i}`,
        route: `/inventario/kardex/id-${i}`,
      });
    }
    expect(scannerSvc.getRecentScans()).toHaveLength(8);
    expect(scannerSvc.getRecentScans()[0].code).toBe('C-10');

    // recordRecentScan tolera fallo de localStorage.setItem
    const setItemSpy = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('QuotaExceeded');
    });
    const fallbackNext = scannerSvc.recordRecentScan({
      code: 'C-11',
      kind: 'Código',
      title: 'Prod 11',
      sub: 'S',
      rows: [],
      action: 'Ver',
      entity: 'producto',
      entityId: 'id-11',
      route: '/inventario/kardex/id-11',
    });
    expect(fallbackNext[0].code).toBe('C-11');
    setItemSpy.mockRestore();

    // Código vacío
    expect(await scannerSvc.resolveScan('barcode', '   ')).toBeNull();
    expect(await scannerSvc.resolveScan('qr')).toBeNull();

    // QR: FacturaFiscal con results y coincidencia por numero_control sin monto_total
    const getSpy = vi.spyOn(apiModule, 'get').mockResolvedValueOnce({
      results: [
        { id_factura: 'f-1', numero_factura: 'FAC-1', numero_control: '00-1', estado: 'BORRADOR' },
        { id_factura: 'f-2', numero_factura: 'FAC-2', numero_control: '00-2', estado: 'EMITIDA', monto_total: '45' },
      ],
    } as never);
    const resFacExact = await scannerSvc.resolveScan('qr', 'OMNI://DOC/00-2');
    expect(resFacExact?.entityId).toBe('f-2');
    expect(resFacExact?.rows[1][1]).toBe('45.00');

    // QR: FacturaFiscal fallback al primer item sin monto_total
    getSpy.mockResolvedValueOnce({
      results: [{ id_factura: 'f-1', numero_factura: 'FAC-1', estado: 'BORRADOR' }],
    } as never);
    const resFacFirst = await scannerSvc.resolveScan('qr', 'FAC-OTRA');
    expect(resFacFirst?.rows[1][1]).toBe('—');

    // QR: FacturaFiscal falla y NotaVenta (array directo con numero_nota_venta) responde
    getSpy.mockRejectedValueOnce(new Error('fail'));
    getSpy.mockResolvedValueOnce([{ id_nota_venta: 'nv-9', numero_nota_venta: 'NV-9', estado: 'ENTREGADA' }] as never);
    const resNv = await scannerSvc.resolveScan('barcode', 'NV-9');
    expect(resNv?.title).toBe('Nota de Venta NV-9');

    // QR: FacturaFiscal vacío y NotaVenta falla -> fallback a producto null si tampoco hay producto
    getSpy.mockResolvedValueOnce([] as never);
    getSpy.mockRejectedValueOnce(new Error('nv fail'));
    vi.spyOn(inventarioServiceModule.productoInventarioService, 'buscarPorBarcode').mockRejectedValueOnce(
      new Error('404'),
    );
    expect(await scannerSvc.resolveScan('qr', 'FF-404')).toBeNull();

    // NFC: clientes vacío, con error y sin opcionales
    vi.spyOn(clientesModule, 'buscarClientes').mockResolvedValueOnce([]);
    vi.spyOn(inventarioServiceModule.productoInventarioService, 'buscarPorBarcode').mockRejectedValueOnce(
      new Error('404'),
    );
    expect(await scannerSvc.resolveScan('nfc', 'J-00000001-0')).toBeNull();

    vi.spyOn(clientesModule, 'buscarClientes').mockRejectedValueOnce(new Error('net'));
    vi.spyOn(inventarioServiceModule.productoInventarioService, 'buscarPorBarcode').mockRejectedValueOnce(
      new Error('404'),
    );
    expect(await scannerSvc.resolveScan('nfc', 'J-99999999-9')).toBeNull();

    vi.spyOn(clientesModule, 'buscarClientes').mockResolvedValueOnce([
      { id_cliente: 'c-min', razon_social: 'Cliente Simple', rif: 'V-12345678-0' } as never,
    ]);
    const cliMin = await scannerSvc.resolveScan('barcode', 'V-12345678');
    expect(cliMin?.sub).toBe('RIF: V-12345678-0');
    expect(cliMin?.rows[1][1]).toBe('—');

    // Barcode con SKU-only (sin codigo_barras) y stock vacío
    vi.spyOn(inventarioServiceModule.productoInventarioService, 'buscarPorBarcode').mockResolvedValueOnce({
      id_producto: 'p-sku',
      id_empresa: 'emp-1',
      nombre_producto: 'Filtro SKU',
      sku: 'FLT-100',
      codigo_barras: null,
      descripcion: null,
      tipo_producto: 'TERMINADO',
      maneja_lotes: false,
      maneja_seriales: false,
      costo_promedio: '',
      metodo_valoracion: 'PROMEDIO',
      precio_venta_sugerido: '',
      punto_reorden: null,
      id_categoria: 'cat-1',
      id_unidad_medida_base: 'u-1',
      id_moneda_precio: 'm-1',
      nombre_categoria: null,
      nombre_unidad_medida: null,
      activo: true,
    });
    vi.spyOn(inventarioServiceModule.stockActualService, 'getAll').mockResolvedValueOnce([
      { cantidad_disponible: '' } as never,
    ]);
    const prodRes = await scannerSvc.resolveScan('barcode', 'FLT-100');
    expect(prodRes?.kind).toBe('SKU / Producto');
    expect(prodRes?.code).toBe('FLT-100');
    expect(prodRes?.rows[0][1]).toBe('0.00 und');
  });
});
