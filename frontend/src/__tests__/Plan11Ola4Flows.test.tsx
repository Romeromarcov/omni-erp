/**
 * Plan 11 — Ola 4: Pruebas de integración offline de los 4 flujos de campo:
 *  1. POS (delegación de `salesOutbox` hacia `domainOutbox` con `domain: 'pos'` y tenant).
 *  2. CxC / Cobranza (`CuentasPorCobrarPage` encolando abono offline).
 *  3. Portal Conductor (`PortalConductorPage` encolando escaneo de bulto y ePOD parcial/cobro offline).
 *  4. Inventario (`AjusteInventarioPage` offline + `ConteosInventarioPage` + `scannerService` réplica local).
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, fireEvent, act, within } from '@testing-library/react';
import { QueryClient, QueryClientProvider, onlineManager } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';

import {
  clearDomainOutbox,
  flushDomainOutbox,
  listDomainOutboxItems,
} from '../lib/domainOutbox';
import { enqueueSale, listOutboxItems, clearOutbox } from '../lib/salesOutbox';
import { clearSyncedCatalogStore, upsertSyncedCatalogRecords } from '../lib/syncCatalogStore';
import { resolveScan } from '../services/scannerService';
import * as apiModule from '../services/api';
import { AuthProvider } from '../contexts/AuthContext';
import { saveOfflineSessionMeta } from '../lib/offlineSessionMeta';
import { FeedbackProvider } from '../contexts/FeedbackContext';
import CuentasPorCobrarPage from '../pages/CxC/CuentasPorCobrarPage';
import PortalConductorPage from '../pages/Despacho/PortalConductorPage';
import AjusteInventarioPage from '../pages/Inventario/AjusteInventarioPage';
import ConteosInventarioPage from '../pages/Inventario/ConteosInventarioPage';
import EscanerPage from '../pages/Escaner/EscanerPage';

function setOnline(value: boolean): void {
  vi.spyOn(window.navigator, 'onLine', 'get').mockReturnValue(value);
}

function makeQC() {
  return new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
}

describe('Plan 11 Ola 4 — Los 4 flujos críticos offline', () => {
  beforeEach(async () => {
    localStorage.clear();
    localStorage.setItem('id_empresa', 'emp-field');
    await clearDomainOutbox();
    await clearOutbox();
    clearSyncedCatalogStore();
    setOnline(true);
    onlineManager.setOnline(true);
    vi.restoreAllMocks();
  });

  afterEach(() => {
    onlineManager.setOnline(true);
    vi.restoreAllMocks();
  });

  it('1. POS: salesOutbox delega a domainOutbox (domain pos + tenant emp-field) y sincroniza al reconectar', async () => {
    const clientUuid = '01950000-0000-7000-8000-000000000001';
    const ventaPayload = {
      client_uuid: clientUuid,
      id_empresa: 'emp-field',
      id_almacen: 'alm-1',
      id_moneda: 'mon-usd',
      id_caja_fisica: 'caja-1',
      lineas: [{ id_producto: 'p-1', cantidad: '2.0000', precio_unitario: '10.00' }],
      pagos: [{ id_metodo_pago: 'mp-1', monto: '20.00' }],
    };

    await enqueueSale({
      idempotencyKey: clientUuid,
      endpoint: '/sync/push/ventas/',
      payload: ventaPayload,
      createdAt: Date.now(),
      empresaId: 'emp-field',
      folioProvisional: 'OFF-001',
    });
    const items = await listDomainOutboxItems({ domain: 'pos', empresaId: 'emp-field' });
    expect(items).toHaveLength(1);
    expect(items[0].endpoint).toBe('/sync/push/ventas/');
    expect((await listOutboxItems())[0].idempotencyKey).toBe(clientUuid);

    const postSpy = vi.fn().mockResolvedValue({ ok: true, id_venta: 'v-99' });
    const res = await flushDomainOutbox(postSpy, { empresaId: 'emp-field' });
    expect(res.enviados).toBe(1);
    expect(postSpy).toHaveBeenCalledWith('/sync/push/ventas/', ventaPayload, clientUuid);
  });

  it('2. CxC: CuentasPorCobrarPage encola abono en domainOutbox cuando está offline', async () => {
    setOnline(false);
    vi.spyOn(apiModule, 'get').mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 42,
          empresa: 'emp-field',
          cliente: 'cli-1',
          cliente_nombre: 'Taller Central',
          cliente_ref: null,
          monto: '120.00',
          saldo_pendiente: '80.00',
          fecha_emision: '2026-06-01',
          fecha_vencimiento: '2026-07-01',
          estado: 'pendiente',
        },
      ],
    });
    const postSpy = vi.spyOn(apiModule, 'post');

    const qc = makeQC();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <FeedbackProvider>
            <CuentasPorCobrarPage />
          </FeedbackProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await screen.findByText('Taller Central')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Abonar' }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText(/monto/i), { target: { value: '35.00' } });
    fireEvent.click(within(dialog).getByRole('button', { name: /registrar abono/i }));

    await waitFor(async () => {
      const queued = await listDomainOutboxItems({ domain: 'cxc', empresaId: 'emp-field' });
      expect(queued).toHaveLength(1);
      expect(queued[0].endpoint).toBe('/cxc/abonos-cxc/');
      expect(queued[0].payload).toMatchObject({ cuenta_por_cobrar: 42, monto: '35.00' });
    });
    expect(postSpy).not.toHaveBeenCalled();
  });

  it('3. PortalConductorPage: escaneo de bulto y ePOD offline se encolan en domainOutbox (domain conductor)', async () => {
    setOnline(false);
    Object.defineProperty(globalThis.navigator, 'geolocation', {
      configurable: true,
      value: {
        getCurrentPosition: (ok: (pos: { coords: { latitude: number; longitude: number } }) => void) =>
          ok({ coords: { latitude: 10.491, longitude: -66.879 } }),
      },
    });

    vi.spyOn(apiModule, 'get').mockImplementation((url: string) => {
      if (url.startsWith('/despacho/conductores')) {
        return Promise.resolve([{ id_conductor: 'cond-1', nombre_completo: 'Luis Mora', cedula: 'V-999' }]);
      }
      if (url.startsWith('/finanzas/monedas')) {
        return Promise.resolve([{ id_moneda: 'm-usd', codigo_iso: 'USD', nombre: 'Dólar', simbolo: '$' }]);
      }
      if (url.startsWith('/finanzas/metodos-pago')) {
        return Promise.resolve([{ id_metodo_pago: 'mp-1', nombre_metodo: 'Efectivo', tipo_metodo: 'EFECTIVO' }]);
      }
      return Promise.resolve({
        empresa_id: 'emp-field',
        rutas: [
          {
            id_ruta: 'r-off',
            codigo: 'RUTA-OFF',
            estado: 'EN_CURSO',
            fecha_ruta: '2026-06-15',
            vehiculo_placa: 'XYZ-789',
            paradas: [
              {
                id_parada: 'par-off-1',
                secuencia: 1,
                estado: 'PENDIENTE',
                despacho_numero: 'DSP-900',
                direccion_texto: 'Av. Principal',
              },
            ],
          },
        ],
      });
    });
    const postSpy = vi.spyOn(apiModule, 'post');

    const qc = makeQC();
    render(
      <QueryClientProvider client={qc}>
        <PortalConductorPage />
      </QueryClientProvider>,
    );

    expect(await screen.findByText(/RUTA-OFF/)).toBeInTheDocument();

    // Escanear bulto offline
    fireEvent.click(screen.getByRole('button', { name: 'Escanear bulto' }));
    fireEvent.change(screen.getByLabelText('SKU o Código de Barras'), { target: { value: 'SKU-BULTO-1' } });
    fireEvent.click(screen.getByRole('button', { name: 'Verificar bulto' }));

    await waitFor(async () => {
      const queued = await listDomainOutboxItems({ domain: 'conductor', empresaId: 'emp-field' });
      expect(queued).toHaveLength(1);
      expect(queued[0].action).toBe('conductor_escanear');
    });
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Registrar ePOD offline cubriendo firma manual, coordenadas, observaciones y cobro
    fireEvent.click(screen.getByRole('button', { name: 'Registrar ePOD' }));
    fireEvent.change(screen.getByLabelText('Receptor nombre'), { target: { value: 'María Gil' } });
    fireEvent.click(screen.getByRole('button', { name: 'GPS actual' }));
    expect(await screen.findByText(/Ubicación GPS capturada/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Capturar firma' }));
    fireEvent.click(screen.getByRole('button', { name: 'Limpiar firma' }));
    fireEvent.change(screen.getByLabelText('Firma (base64 / trazo)'), { target: { value: 'data:image/png;base64,ABC' } });
    fireEvent.change(screen.getByLabelText('URL Foto ePOD'), { target: { value: 'https://epod.local/foto.jpg' } });
    fireEvent.change(screen.getByLabelText('Latitud entrega'), { target: { value: '10.491000' } });
    fireEvent.change(screen.getByLabelText('Longitud entrega'), { target: { value: '-66.879000' } });
    fireEvent.change(screen.getByLabelText('Observaciones / motivo rechazo'), { target: { value: 'Entrega offline' } });
    fireEvent.click(screen.getByLabelText('Registrar cobro contra entrega'));
    fireEvent.change(screen.getByLabelText('Monto cobro'), { target: { value: '25.00' } });
    fireEvent.change(screen.getByLabelText('Referencia cobro'), { target: { value: 'REF-OFF-1' } });
    fireEvent.mouseDown(screen.getByLabelText('Moneda cobro'));
    fireEvent.click(await screen.findByRole('option', { name: /USD/ }));
    fireEvent.mouseDown(screen.getByLabelText('Método pago cobro'));
    fireEvent.click(await screen.findByRole('option', { name: /Efectivo/ }));
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar ePOD' }));

    await waitFor(async () => {
      const queued = await listDomainOutboxItems({ domain: 'conductor', empresaId: 'emp-field' });
      expect(queued).toHaveLength(2);
      expect(queued[1].action).toBe('conductor_epod');
      expect(queued[1].endpoint).toBe('/despacho/portal-conductor/paradas/par-off-1/epod/');
    });
    expect(postSpy).not.toHaveBeenCalled();
  }, 20000);

  it('4. Inventario: AjusteInventarioPage + ConteosInventarioPage + scannerService offline usan domainOutbox y réplica local', async () => {
    setOnline(false);

    // 4a. scannerService offline desde syncCatalogStore (productos)
    upsertSyncedCatalogRecords('emp-field', 'productos', [
      {
        id_producto: 'prod-off-1',
        nombre_producto: 'Filtro Hidráulico Sync',
        sku: 'FH-900',
        precio_venta_sugerido: '24.00',
        costo_promedio: '14.00',
        fecha_actualizacion: '2026-06-15T10:00:00Z',
        activo: true,
      },
    ]);
    vi.spyOn(apiModule, 'get').mockRejectedValue(new TypeError('Failed to fetch'));
    const scanRes = await resolveScan('barcode', 'FH-900');
    expect(scanRes?.title).toBe('Filtro Hidráulico Sync');
    expect(scanRes?.kind).toBe('Catálogo offline · Producto');
    expect(scanRes?.sub).toContain('Caché local');

    // 4b. AjusteInventarioPage offline encola en domainOutbox
    vi.restoreAllMocks();
    setOnline(false);
    vi.spyOn(apiModule, 'get').mockImplementation((url: string) => {
      if (url.includes('/inventario/productos')) {
        return Promise.resolve({
          count: 1,
          next: null,
          previous: null,
          results: [{ id_producto: 'prod-off-1', nombre_producto: 'Filtro Hidráulico Sync', sku: 'FH-900' }],
        });
      }
      if (url.includes('/almacenes/almacenes')) {
        return Promise.resolve({
          count: 1,
          next: null,
          previous: null,
          results: [{ id_almacen: 'alm-off-1', nombre_almacen: 'Almacén Norte' }],
        });
      }
      if (url.includes('/inventario/stock-actual')) return Promise.resolve([]);
      return Promise.resolve([]);
    });

    saveOfflineSessionMeta({
      id: 'u1',
      username: 'inv',
      email: '',
      first_name: 'Ana',
      last_name: '',
      is_active: true,
      es_superusuario_omni: false,
      empresas: [{ id_empresa: 'emp-field', nombre: 'Campo', modulos_activos: ['inventario'] }],
      sucursales: [],
    });
    const qc = makeQC();
    const { unmount } = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AuthProvider>
            <AjusteInventarioPage />
          </AuthProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    const productoSelect = await screen.findByLabelText(/Producto/i);
    fireEvent.mouseDown(productoSelect);
    fireEvent.click(await screen.findByRole('option', { name: /Filtro Hidráulico Sync/i }));
    fireEvent.mouseDown(screen.getByLabelText(/Almacén/i));
    fireEvent.click(await screen.findByRole('option', { name: /Almacén Norte/i }));
    fireEvent.change(screen.getByLabelText(/Cantidad/i), { target: { value: '5' } });
    fireEvent.click(screen.getByRole('button', { name: /Registrar ajuste/i }));

    await waitFor(async () => {
      const queued = await listDomainOutboxItems({ domain: 'inventario', empresaId: 'emp-field' });
      expect(queued).toHaveLength(1);
      expect(queued[0].action).toBe('inventario_ajuste');
      expect(queued[0].endpoint).toBe('/inventario/movimientos-inventario/');
    });
    unmount();

    // 4c. ConteosInventarioPage escaneo offline se encola en domainOutbox
    vi.spyOn(apiModule, 'get').mockImplementation((url: string) => {
      if (url.includes('/inventario/conteos-inventario')) {
        return Promise.resolve({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id_conteo: 'ct-off-1',
              numero: 'CNT-001',
              estado: 'EN_PROGRESO',
              tipo_conteo: 'CICLICO',
              ambito: 'GERENCIAL',
              id_almacen: 'alm-off-1',
              nombre_almacen: 'Almacén Norte',
              lineas: [],
            },
          ],
        });
      }
      if (url.includes('/almacenes/almacenes')) {
        return Promise.resolve({
          count: 1,
          next: null,
          previous: null,
          results: [{ id_almacen: 'alm-off-1', nombre_almacen: 'Almacén Norte' }],
        });
      }
      return Promise.resolve([]);
    });

    const qc2 = makeQC();
    await act(async () => {
      render(
        <QueryClientProvider client={qc2}>
          <MemoryRouter>
            <ConteosInventarioPage />
          </MemoryRouter>
        </QueryClientProvider>,
      );
    });

    expect(await screen.findByText('CNT-001')).toBeInTheDocument();
    // Filtrar estado y ámbito + abrir/cerrar diálogo de nuevo conteo
    fireEvent.mouseDown(screen.getByLabelText('Estado'));
    fireEvent.click(await screen.findByRole('option', { name: 'En Progreso' }));
    fireEvent.mouseDown(screen.getByLabelText('Ámbito'));
    fireEvent.click(await screen.findByRole('option', { name: 'Gerencial' }));
    fireEvent.click(screen.getByRole('button', { name: /Nuevo Conteo Físico/i }));
    const createDlg = await screen.findByRole('dialog');
    fireEvent.click(within(createDlg).getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: /Capturar \/ Ver/i }));
    const codigoInput = await screen.findByLabelText(/Código de barras \/ SKU/i);
    fireEvent.change(codigoInput, { target: { value: 'FH-900' } });
    fireEvent.click(screen.getByRole('button', { name: /Registrar Escaneo/i }));

    await waitFor(async () => {
      const queued = await listDomainOutboxItems({ domain: 'inventario', empresaId: 'emp-field' });
      expect(queued.some((i) => i.action === 'inventario_conteo_escanear')).toBe(true);
    });
  }, 20000);

  it('5. Escáner: EscanerPage busca en réplica offline y registra movimiento rápido en domainOutbox', async () => {
    setOnline(false);
    upsertSyncedCatalogRecords('emp-field', 'productos', [
      {
        id_producto: 'prod-esc-1',
        nombre_producto: 'Bujía Iridium Offline',
        sku: 'BUJ-100',
        precio_venta_sugerido: '9.50',
        costo_promedio: '5.00',
        fecha_actualizacion: '2026-06-15T10:00:00Z',
        activo: true,
      },
    ]);
    vi.spyOn(apiModule, 'get').mockImplementation((url: string) => {
      if (url.includes('/almacenes/almacenes')) {
        return Promise.resolve({
          count: 1,
          next: null,
          previous: null,
          results: [{ id_almacen: 'alm-esc-1', nombre_almacen: 'Bodega Escáner' }],
        });
      }
      return Promise.reject(new TypeError('Failed to fetch'));
    });

    const qc = makeQC();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <FeedbackProvider>
            <EscanerPage />
          </FeedbackProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    const input = screen.getByPlaceholderText('Código…');
    fireEvent.change(input, { target: { value: 'BUJ-100' } });
    fireEvent.keyDown(input, { key: 'Enter', code: 'Enter' });

    expect(await screen.findByText('Bujía Iridium Offline')).toBeInTheDocument();
    fireEvent.click(screen.getByTestId('escaner-movimiento-rapido-btn'));
    expect(await screen.findByTestId('escaner-movimiento-rapido-form')).toBeInTheDocument();

    fireEvent.mouseDown(screen.getByLabelText('Tipo'));
    fireEvent.click(await screen.findByRole('option', { name: 'Salida' }));
    fireEvent.mouseDown(screen.getByLabelText('Almacén'));
    fireEvent.click(await screen.findByRole('option', { name: 'Bodega Escáner' }));
    fireEvent.change(screen.getByLabelText('Cantidad'), { target: { value: '3' } });
    fireEvent.change(screen.getByLabelText('Motivo / Observación'), { target: { value: 'Conteo móvil' } });
    fireEvent.click(screen.getByTestId('escaner-movimiento-rapido-submit'));

    await waitFor(async () => {
      const queued = await listDomainOutboxItems({ domain: 'inventario', empresaId: 'emp-field' });
      expect(queued.some((i) => i.action === 'inventario_movimiento_rapido')).toBe(true);
    });

    // Navegación desde acciones rápidas y clic en escaneo reciente
    fireEvent.click(screen.getByRole('button', { name: 'Ajustar Stock' }));
    fireEvent.click(screen.getByRole('button', { name: 'Ir al POS' }));
    const recentItem = screen.getAllByText('Bujía Iridium Offline').at(-1);
    if (recentItem) fireEvent.click(recentItem);
  });

  it('6. Desconexión en vivo (window offline + onlineManager=false sin recargar) ejecuta las 5 mutaciones con networkMode always', async () => {
    // Arranca 100% online con onlineManager activo
    setOnline(true);
    onlineManager.setOnline(true);

    vi.spyOn(apiModule, 'get').mockImplementation((url: string) => {
      if (url.includes('/cxc/cuentas-por-cobrar')) {
        return Promise.resolve({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: 88,
              empresa: 'emp-field',
              cliente: 'cli-live',
              cliente_nombre: 'Cliente Vivo',
              cliente_ref: null,
              monto: '100.00',
              saldo_pendiente: '100.00',
              fecha_emision: '2026-06-01',
              fecha_vencimiento: '2026-07-01',
              estado: 'pendiente',
            },
          ],
        });
      }
      if (url.startsWith('/despacho/conductores')) {
        return Promise.resolve([{ id_conductor: 'cond-1', nombre_completo: 'Luis Mora', cedula: 'V-999' }]);
      }
      if (url.startsWith('/finanzas/monedas')) {
        return Promise.resolve([{ id_moneda: 'm-usd', codigo_iso: 'USD', nombre: 'Dólar', simbolo: '$' }]);
      }
      if (url.startsWith('/finanzas/metodos-pago')) {
        return Promise.resolve([{ id_metodo_pago: 'mp-1', nombre_metodo: 'Efectivo', tipo_metodo: 'EFECTIVO' }]);
      }
      if (url.includes('/despacho/portal-conductor/mis-rutas')) {
        return Promise.resolve({
          empresa_id: 'emp-field',
          rutas: [
            {
              id_ruta: 'r-live',
              codigo: 'RUTA-LIVE',
              estado: 'EN_CURSO',
              fecha_ruta: '2026-06-15',
              vehiculo_placa: 'ABC-123',
              paradas: [
                {
                  id_parada: 'par-live-1',
                  secuencia: 1,
                  estado: 'PENDIENTE',
                  despacho_numero: 'DSP-LIVE',
                  direccion_texto: 'Calle 1',
                },
              ],
            },
          ],
        });
      }
      if (url.includes('/inventario/productos')) {
        return Promise.resolve({
          count: 1,
          next: null,
          previous: null,
          results: [{ id_producto: 'prod-live-1', nombre_producto: 'Aceite Live', sku: 'OIL-1' }],
        });
      }
      if (url.includes('/almacenes/almacenes')) {
        return Promise.resolve({
          count: 1,
          next: null,
          previous: null,
          results: [{ id_almacen: 'alm-live-1', nombre_almacen: 'Almacén Vivo' }],
        });
      }
      if (url.includes('/inventario/conteos-inventario')) {
        return Promise.resolve({
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id_conteo: 'ct-live-1',
              numero: 'CNT-LIVE',
              estado: 'EN_PROGRESO',
              tipo_conteo: 'CICLICO',
              ambito: 'GERENCIAL',
              id_almacen: 'alm-live-1',
              nombre_almacen: 'Almacén Vivo',
              lineas: [],
            },
          ],
        });
      }
      return Promise.resolve([]);
    });
    const postSpy = vi.spyOn(apiModule, 'post');

    // 6a. Monta CxC online y luego cae red en vivo (sin recargar)
    const qcCxc = makeQC();
    const { unmount: unmountCxc } = render(
      <QueryClientProvider client={qcCxc}>
        <MemoryRouter>
          <FeedbackProvider>
            <CuentasPorCobrarPage />
          </FeedbackProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    );
    expect(await screen.findByText('Cliente Vivo')).toBeInTheDocument();

    act(() => {
      setOnline(false);
      window.dispatchEvent(new Event('offline'));
    });
    expect(onlineManager.isOnline()).toBe(false);

    fireEvent.click(screen.getByRole('button', { name: 'Abonar' }));
    const cxcDlg = await screen.findByRole('dialog');
    fireEvent.change(within(cxcDlg).getByLabelText(/monto/i), { target: { value: '20.00' } });
    fireEvent.click(within(cxcDlg).getByRole('button', { name: /registrar abono/i }));

    await waitFor(async () => {
      const cxcItems = await listDomainOutboxItems({ domain: 'cxc', empresaId: 'emp-field' });
      expect(cxcItems).toHaveLength(1);
    });
    unmountCxc();

    // 6b. PortalConductorPage monta online, cae red en vivo y ejecuta scanMut y epodMut
    act(() => {
      setOnline(true);
      onlineManager.setOnline(true);
      window.dispatchEvent(new Event('online'));
    });
    const qcCond = makeQC();
    const { unmount: unmountCond } = render(
      <QueryClientProvider client={qcCond}>
        <PortalConductorPage />
      </QueryClientProvider>,
    );
    expect(await screen.findByText(/RUTA-LIVE/)).toBeInTheDocument();
    act(() => {
      setOnline(false);
      window.dispatchEvent(new Event('offline'));
    });
    expect(onlineManager.isOnline()).toBe(false);

    fireEvent.click(screen.getByRole('button', { name: 'Escanear bulto' }));
    fireEvent.change(screen.getByLabelText('SKU o Código de Barras'), { target: { value: 'LIVE-BULTO' } });
    fireEvent.click(screen.getByRole('button', { name: 'Verificar bulto' }));
    await waitFor(async () => {
      const items = await listDomainOutboxItems({ domain: 'conductor', empresaId: 'emp-field' });
      expect(items.some((i) => i.action === 'conductor_escanear')).toBe(true);
    });
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    fireEvent.click(screen.getByRole('button', { name: 'Registrar ePOD' }));
    fireEvent.change(screen.getByLabelText('Receptor nombre'), { target: { value: 'Carlos Vivo' } });
    fireEvent.click(screen.getByRole('button', { name: 'Confirmar ePOD' }));
    await waitFor(async () => {
      const items = await listDomainOutboxItems({ domain: 'conductor', empresaId: 'emp-field' });
      expect(items.some((i) => i.action === 'conductor_epod')).toBe(true);
    });
    unmountCond();

    // 6c. AjusteInventarioPage y ConteosInventarioPage montan online, cae red en vivo y ejecutan ajusteMutation y escanearMutation
    act(() => {
      setOnline(true);
      onlineManager.setOnline(true);
      window.dispatchEvent(new Event('online'));
    });
    saveOfflineSessionMeta({
      id: 'u1',
      username: 'inv',
      email: '',
      first_name: 'Ana',
      last_name: '',
      is_active: true,
      es_superusuario_omni: false,
      empresas: [{ id_empresa: 'emp-field', nombre: 'Campo', modulos_activos: ['inventario'] }],
      sucursales: [],
    });
    const qcAj = makeQC();
    const { unmount: unmountAj } = render(
      <QueryClientProvider client={qcAj}>
        <MemoryRouter>
          <AuthProvider>
            <AjusteInventarioPage />
          </AuthProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    );
    fireEvent.mouseDown(await screen.findByLabelText(/Producto/i));
    fireEvent.click(await screen.findByRole('option', { name: /Aceite Live/i }));
    fireEvent.mouseDown(screen.getByLabelText(/Almacén/i));
    fireEvent.click(await screen.findByRole('option', { name: /Almacén Vivo/i }));
    act(() => {
      setOnline(false);
      window.dispatchEvent(new Event('offline'));
    });
    expect(onlineManager.isOnline()).toBe(false);
    fireEvent.change(screen.getByLabelText(/Cantidad/i), { target: { value: '2' } });
    fireEvent.click(screen.getByRole('button', { name: /Registrar ajuste/i }));
    await waitFor(async () => {
      const items = await listDomainOutboxItems({ domain: 'inventario', empresaId: 'emp-field' });
      expect(items.some((i) => i.action === 'inventario_ajuste')).toBe(true);
    });
    unmountAj();

    act(() => {
      setOnline(true);
      onlineManager.setOnline(true);
      window.dispatchEvent(new Event('online'));
    });
    const qcCnt = makeQC();
    render(
      <QueryClientProvider client={qcCnt}>
        <MemoryRouter>
          <ConteosInventarioPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );
    expect(await screen.findByText('CNT-LIVE')).toBeInTheDocument();
    act(() => {
      setOnline(false);
      window.dispatchEvent(new Event('offline'));
    });
    expect(onlineManager.isOnline()).toBe(false);
    fireEvent.click(screen.getByRole('button', { name: /Capturar \/ Ver/i }));
    fireEvent.change(await screen.findByLabelText(/Código de barras \/ SKU/i), { target: { value: 'OIL-1' } });
    fireEvent.click(screen.getByRole('button', { name: /Registrar Escaneo/i }));
    await waitFor(async () => {
      const items = await listDomainOutboxItems({ domain: 'inventario', empresaId: 'emp-field' });
      expect(items.some((i) => i.action === 'inventario_conteo_escanear')).toBe(true);
    });

    expect(postSpy).not.toHaveBeenCalled();
  }, 25000);
});
