import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../contexts/AuthContext';
import { FeedbackProvider } from '../contexts/FeedbackContext';
import { clearDomainOutbox } from '../lib/domainOutbox';
import PortalConductorPage from '../pages/Despacho/PortalConductorPage';
import AppRouter from '../router';
import {
  clearDriverPortalSession,
  comprimirImagenEpod,
  getDriverPortalSession,
  setDriverPortalSession,
} from '../services/portalesService';
import * as apiModule from '../services/api';
import * as empresaUtil from '../utils/empresa';

function makeQC() {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
}

describe('Plan 12 Ola A — PortalConductorPage (ENTREGA_PARCIAL + compresión real ePOD)', () => {
  beforeEach(async () => {
    clearDriverPortalSession();
    await clearDomainOutbox();
    window.history.replaceState({}, '', '/portales/conductor');
    vi.spyOn(empresaUtil, 'getEmpresaId').mockReturnValue('emp-ola-a');
    Object.defineProperty(window.navigator, 'onLine', { value: true, configurable: true });
  });

  afterEach(async () => {
    cleanup();
    clearDriverPortalSession();
    await clearDomainOutbox();
    window.history.replaceState({}, '', '/');
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('comprimirImagenEpod hace fallback limpio al DataURL completo cuando canvas 2d no existe (jsdom)', async () => {
    const longDataUrl = `data:image/png;base64,${'A'.repeat(2400)}`;
    const result = await comprimirImagenEpod(longDataUrl);
    expect(result).toBe(longDataUrl);
    expect(result.length).toBeGreaterThan(2400);
  });

  it('comprimirImagenEpod redimensiona a <=1024px y exporta image/jpeg calidad 0.72 cuando canvas 2d está disponible', async () => {
    const drawImage = vi.fn();
    const compressedJpeg = `data:image/jpeg;base64,${'J'.repeat(1800)}`;
    let createdCanvas: HTMLCanvasElement | null = null;

    const origCreateElement = document.createElement.bind(document);
    vi.spyOn(document, 'createElement').mockImplementation(((tagName: string) => {
      const el = origCreateElement(tagName);
      if (tagName.toLowerCase() === 'canvas') {
        createdCanvas = el as HTMLCanvasElement;
        vi.spyOn(el as HTMLCanvasElement, 'getContext').mockReturnValue({
          drawImage,
        } as unknown as CanvasRenderingContext2D);
        vi.spyOn(el as HTMLCanvasElement, 'toDataURL').mockImplementation((type?: string, quality?: unknown) => {
          expect(type).toBe('image/jpeg');
          expect(quality).toBe(0.72);
          return compressedJpeg;
        });
      }
      return el;
    }) as typeof document.createElement);

    const OrigImage = globalThis.Image;
    class FakeImage {
      naturalWidth = 2048;
      naturalHeight = 1536;
      width = 2048;
      height = 1536;
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;
      set src(_val: string) {
        queueMicrotask(() => this.onload?.());
      }
    }
    globalThis.Image = FakeImage as unknown as typeof Image;

    try {
      const out = await comprimirImagenEpod(`data:image/png;base64,${'P'.repeat(5000)}`);
      expect(out).toBe(compressedJpeg);
      expect(createdCanvas).not.toBeNull();
      expect((createdCanvas as unknown as HTMLCanvasElement).width).toBe(1024);
      expect((createdCanvas as unknown as HTMLCanvasElement).height).toBe(768);
      expect(drawImage).toHaveBeenCalledTimes(1);
    } finally {
      globalThis.Image = OrigImage;
    }
  });

  it('renderiza lista interactiva de ítems en ENTREGA_PARCIAL, valida ajuste parcial y envía detalles_entrega + foto base64 real (>500 chars)', async () => {
    vi.spyOn(apiModule, 'get').mockImplementation(async (url: string) => {
      if (url.startsWith('/despacho/portal-conductor/mis-rutas/')) {
        return {
          empresa_id: 'emp-ola-a',
          rutas: [
            {
              id_ruta: 'ruta-parcial-1',
              codigo: 'RUTA-PARCIAL-01',
              estado: 'EN_CURSO',
              fecha_ruta: '2026-12-10',
              vehiculo_placa: 'A12BC3D',
              paradas: [
                {
                  id_parada: 'par-parcial-1',
                  secuencia: 1,
                  estado: 'EN_CAMINO',
                  despacho_numero: 'DESP-9001',
                  direccion_texto: 'Zona Industrial Valencia',
                  latitud: '10.162000',
                  longitud: '-68.007000',
                  eta_estimada: null,
                  waze_url: 'https://waze.com/ul?ll=10.162,-68.007&navigate=yes',
                  google_maps_url: 'https://www.google.com/maps/dir/?api=1&destination=10.162,-68.007',
                  items_parada: [
                    {
                      id_detalle_despacho: 'det-1',
                      id_producto: 'prod-1',
                      sku: 'LUB-20W50',
                      nombre_producto: 'Aceite Mineral 20W50',
                      cantidad_despachada: '10.0000',
                    },
                    {
                      id_detalle_despacho: 'det-2',
                      id_producto: 'prod-2',
                      sku: 'LUB-15W40',
                      nombre_producto: 'Aceite Diesel 15W40',
                      cantidad_despachada: '5.0000',
                    },
                  ],
                },
              ],
            },
          ],
        };
      }
      return [];
    });

    const postSpy = vi.spyOn(apiModule, 'post').mockResolvedValue({
      parada: { id_parada: 'par-parcial-1', estado: 'ENTREGA_PARCIAL' },
      despacho_estado: 'ENTREGA_PARCIAL',
      pago_id: null,
      ruta_completada: false,
    });

    render(
      <QueryClientProvider client={makeQC()}>
        <PortalConductorPage />
      </QueryClientProvider>,
    );

    expect(await screen.findByText(/RUTA-PARCIAL-01/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Registrar ePOD' }));

    fireEvent.change(screen.getByLabelText('Receptor nombre'), { target: { value: 'Carlos Pérez' } });
    fireEvent.mouseDown(screen.getByLabelText('Resultado entrega'));
    fireEvent.click(await screen.findByRole('option', { name: 'Entrega parcial' }));

    expect(await screen.findByTestId('epod-entrega-parcial-panel')).toBeInTheDocument();
    expect(screen.getByText('Aceite Mineral 20W50')).toBeInTheDocument();
    expect(screen.getByText('Aceite Diesel 15W40')).toBeInTheDocument();

    // Mientras todos los ítems estén al 100% despachado, el botón Confirmar ePOD permanece deshabilitado
    const confirmBtn = screen.getByRole('button', { name: 'Confirmar ePOD' });
    expect(confirmBtn).toBeDisabled();

    // Reducimos Aceite Mineral 20W50 de 10 -> 8 con el botón '-' dos veces y luego +1/-1 para cubrir ambos controles
    const btnMinus1 = screen.getByRole('button', { name: 'Disminuir Aceite Mineral 20W50' });
    const btnPlus1 = screen.getByRole('button', { name: 'Aumentar Aceite Mineral 20W50' });
    fireEvent.click(btnMinus1);
    fireEvent.click(btnMinus1);
    fireEvent.click(btnMinus1);
    fireEvent.click(btnPlus1); // queda en 8

    // Editamos numéricamente el segundo ítem de 5 -> 4
    fireEvent.change(screen.getByLabelText('Entregado Aceite Diesel 15W40'), {
      target: { value: '4' },
    });
    fireEvent.change(screen.getByLabelText('Motivo / observación de faltante'), {
      target: { value: 'Envases abollados en tránsito' },
    });

    // Subimos un archivo de imagen real grande (>900 bytes -> DataURL >1200 chars) y verificamos que NO se trunca a placeholder
    const bigBytes = new Uint8Array(900).fill(65);
    const fakePhoto = new File([bigBytes], 'evidencia_entrega.jpg', { type: 'image/jpeg' });
    const fileInput = screen.getByLabelText('Subir foto ePOD');
    fireEvent.change(fileInput, { target: { files: [fakePhoto] } });

    await waitFor(() => {
      const val = (screen.getByLabelText('URL Foto ePOD') as HTMLInputElement).value;
      expect(val.startsWith('data:image/jpeg;base64,')).toBe(true);
      expect(val.length).toBeGreaterThan(1000);
      expect(val).not.toContain('epod.omni.local');
    });

    expect(confirmBtn).not.toBeDisabled();
    fireEvent.click(confirmBtn);

    await waitFor(() => expect(postSpy).toHaveBeenCalledTimes(1));
    const [calledUrl, calledBody] = postSpy.mock.calls[0];
    expect(calledUrl).toBe('/despacho/portal-conductor/paradas/par-parcial-1/epod/');
    const body = calledBody as Record<string, unknown>;
    expect(body.resultado).toBe('ENTREGA_PARCIAL');
    expect(String(body.foto_url).startsWith('data:image/jpeg;base64,')).toBe(true);
    expect(String(body.foto_url).length).toBeGreaterThan(1000);
    expect(String(body.observaciones)).toContain('Faltante: Envases abollados en tránsito');
    expect(body.detalles_entrega).toEqual([
      { id_detalle_despacho: 'det-1', id_producto: 'prod-1', cantidad_entregada: '8.0000' },
      { id_detalle_despacho: 'det-2', id_producto: 'prod-2', cantidad_entregada: '4.0000' },
    ]);
  }, 20000);

  it('Plan 12 Ola C: autentica chofer externo por ?qr=... + Cédula + PIN de 6 dígitos, muestra mapa/cajas/facturas agrupadas y registra devolución en puerta (180d)', async () => {
    window.history.replaceState({}, '', '/portales/conductor?qr=token-qr-manifiesto-1234567890');

    const fetchMock = vi.fn().mockImplementation(async (input: string) => {
      if (input.includes('/portal-conductor/autenticar-pin/')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            driver_token: 'ci-only-dummy-key-drv-1',
            expira_en: '2026-12-12T18:00:00Z',
            ruta_id: 'ruta-qr-1',
            ruta_codigo: 'RUTA-QR-001',
            conductor_nombre: 'José Gregorio Hernández',
            empresa_id: 'emp-ola-c',
          }),
        };
      }
      if (input.includes('/portal-conductor/mis-rutas/')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            empresa_id: 'emp-ola-c',
            causales: [
              {
                id_causal: 'cau-averia',
                codigo: 'AVERIA_ENVASE',
                nombre: 'Rechazo por avería',
                tipo: 'DEVOLUCION_PUERTA',
                requiere_foto: false,
              },
            ],
            rutas: [
              {
                id_ruta: 'ruta-qr-1',
                codigo: 'RUTA-QR-001',
                estado: 'EN_CURSO',
                fecha_ruta: '2026-12-10',
                origen_lat: '10.4806',
                origen_lng: '-66.9036',
                vehiculo_placa: 'A88BC9K',
                vehiculo_lat: '10.4850',
                vehiculo_lng: '-66.8900',
                total_cajas: 3,
                total_unidades_sueltas: 4,
                etiqueta_empaque: '3 cj + 4 und',
                paradas_agrupadas_por_cliente: [
                  {
                    clave_grupo: 'cli-lub-1',
                    id_cliente: 'cli-lub-1',
                    cliente_nombre: 'Autorepuestos El Llano CA',
                    cliente_rif: 'J-31234567-8',
                    direccion_texto: 'Av. Bolívar Maracay',
                    estado_grupo: 'EN_CAMINO',
                    cantidad_paradas: 2,
                    parada_ids: ['par-qr-1'],
                    despachos: ['DESP-101', 'DESP-102'],
                    facturas: ['FAC-000881', 'FAC-000882'],
                    total_cajas: 3,
                    total_unidades_sueltas: 4,
                    etiqueta_empaque: '3 cj + 4 und',
                  },
                ],
                paradas: [
                  {
                    id_parada: 'par-qr-1',
                    secuencia: 1,
                    estado: 'EN_CAMINO',
                    despacho_numero: 'DESP-101',
                    cliente_id: 'cli-lub-1',
                    cliente_nombre: 'Autorepuestos El Llano CA',
                    cliente_rif: 'J-31234567-8',
                    documentos_fiscales: ['FAC-000881', 'FAC-000882'],
                    direccion_texto: 'Av. Bolívar Maracay',
                    latitud: '10.2469',
                    longitud: '-67.5958',
                    eta_estimada: null,
                    waze_url: null,
                    google_maps_url: null,
                    total_cajas: 3,
                    total_unidades_sueltas: 4,
                    etiqueta_empaque: '3 cj + 4 und',
                    items_parada: [],
                  },
                ],
              },
            ],
          }),
        };
      }
      if (input.includes('/portal-conductor/facturas-retornables/')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            id_cliente: 'cli-lub-1',
            facturas: [
              {
                id_factura: 'fac-hist-30d',
                numero_factura: 'FAC-000750',
                numero_control: '00-000750',
                fecha_emision: '2026-11-10',
                dias_antiguedad: 30,
                monto_total: '240.00',
                lineas: [],
              },
            ],
          }),
        };
      }
      if (input.includes('/portal-conductor/registrar-ubicacion/')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            id_vehiculo: 'veh-qr-1',
            placa: 'A88BC9K',
            latitud_actual: '10.481000',
            longitud_actual: '-66.858000',
          }),
        };
      }
      if (input.includes('/portal-conductor/registrar-devolucion-puerta/')) {
        return {
          ok: true,
          status: 201,
          json: async () => ({
            id_devolucion_puerta: 'dev-puerta-1',
            estado: 'REGISTRADA_CHOFER',
          }),
        };
      }
      return { ok: true, status: 200, json: async () => ({}) };
    });
    vi.stubGlobal('fetch', fetchMock);

    render(
      <QueryClientProvider client={makeQC()}>
        <PortalConductorPage />
      </QueryClientProvider>,
    );

    // 1. Pantalla ligera de ingreso por QR + Cédula + PIN de 6 dígitos
    expect(screen.getByTestId('driver-qr-pin-login')).toBeInTheDocument();
    expect((screen.getByLabelText('Código / Token QR de Ruta') as HTMLInputElement).value).toBe(
      'token-qr-manifiesto-1234567890',
    );
    const btnIngresar = screen.getByRole('button', { name: 'Ingresar a mi Ruta' });
    expect(btnIngresar).toBeDisabled();

    fireEvent.change(screen.getByLabelText('Cédula del Chofer'), { target: { value: 'V-15925879' } });
    fireEvent.change(screen.getByLabelText('PIN de 6 dígitos'), { target: { value: '482910' } });
    expect(btnIngresar).not.toBeDisabled();
    fireEvent.click(btnIngresar);

    // 2. Sesión efímera guardada en sessionStorage, mapa interactivo y bultos Cajas+Unidades visibles
    expect(await screen.findByTestId('driver-qr-active-banner')).toHaveTextContent('José Gregorio Hernández');
    expect(getDriverPortalSession()?.driver_token).toBe('ci-only-dummy-key-drv-1');
    expect(await screen.findByTestId('mapa-ruta-tms')).toBeInTheDocument();
    expect(screen.getByTestId('conductor-clientes-agrupados')).toHaveTextContent('FAC-000881, FAC-000882');
    expect(screen.getByText('Carga: 3 cj + 4 und')).toBeInTheDocument();

    // 3. Reportar GPS del chofer
    fireEvent.click(screen.getByRole('button', { name: 'Reportar mi GPS' }));
    expect(await screen.findByText(/Ubicación GPS reportada/)).toBeInTheDocument();

    // 4. Registrar devolución en puerta de factura histórica <= 180 días
    fireEvent.click(screen.getByRole('button', { name: 'Devolución en puerta' }));
    expect(await screen.findByText(/Devolución en Puerta \(180 días\)/)).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('SKU devuelto'), { target: { value: 'LUB-20W50' } });
    fireEvent.change(screen.getByLabelText('Cantidad devuelta'), { target: { value: '3' } });
    fireEvent.change(screen.getByLabelText('Descripción producto devuelto'), {
      target: { value: 'Paila 20W50 devuelta' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Registrar devolución' }));
    expect(await screen.findByText(/Devolución en puerta registrada/)).toBeInTheDocument();

    // 5. Salir de la sesión QR limpia sessionStorage
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    fireEvent.click(await screen.findByRole('button', { name: 'Salir sesión QR' }));
    expect(getDriverPortalSession()).toBeNull();
    expect(await screen.findByTestId('driver-qr-pin-login')).toBeInTheDocument();
  }, 20000);

  it('P0-1: AppRouter + AuthenticatedApp renderizan /despacho/portal-conductor?qr=... y /portal/conductor?qr=... sin JWT y sin redirigir a /login', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        json: async () => ({ detail: 'No refresh cookie' }),
      }),
    );

    // 1) Enlace del QR del Manifiesto PDF: /despacho/portal-conductor?qr=...
    window.history.pushState({}, '', '/despacho/portal-conductor?qr=tok-qr-router-real-1234567890');
    render(
      <QueryClientProvider client={makeQC()}>
        <FeedbackProvider>
          <AuthProvider>
            <AppRouter />
          </AuthProvider>
        </FeedbackProvider>
      </QueryClientProvider>,
    );

    expect(await screen.findByTestId('driver-qr-pin-login', {}, { timeout: 10000 })).toBeInTheDocument();
    expect((screen.getByLabelText('Código / Token QR de Ruta') as HTMLInputElement).value).toBe(
      'tok-qr-router-real-1234567890',
    );
    expect(window.location.pathname).toBe('/despacho/portal-conductor');

    cleanup();

    // 2) Ruta pública dedicada: /portal/conductor?qr=...
    window.history.pushState({}, '', '/portal/conductor?qr=tok-qr-public-route-9876543210');
    render(
      <QueryClientProvider client={makeQC()}>
        <FeedbackProvider>
          <AuthProvider>
            <AppRouter />
          </AuthProvider>
        </FeedbackProvider>
      </QueryClientProvider>,
    );

    expect(await screen.findByTestId('driver-qr-pin-login', {}, { timeout: 10000 })).toBeInTheDocument();
    expect((screen.getByLabelText('Código / Token QR de Ruta') as HTMLInputElement).value).toBe(
      'tok-qr-public-route-9876543210',
    );
    expect(window.location.pathname).toBe('/portal/conductor');

    cleanup();

    // 3) Sin ?qr= y sin sesión QR ni JWT, /despacho/portal-conductor redirige normalmente a /login
    window.history.pushState({}, '', '/despacho/portal-conductor');
    render(
      <QueryClientProvider client={makeQC()}>
        <FeedbackProvider>
          <AuthProvider>
            <AppRouter />
          </AuthProvider>
        </FeedbackProvider>
      </QueryClientProvider>,
    );

    await waitFor(() => expect(window.location.pathname).toBe('/login'), { timeout: 10000 });
  }, 20000);

  it('P1-2: sincroniza automáticamente la cola offline domainOutbox con X-Driver-Portal-Token al volver online en sesión QR ligera', async () => {
    setDriverPortalSession({
      driver_token: 'ci-only-dummy-key-drv-off',
      expira_en: '2026-12-15T18:00:00Z',
      ruta_id: 'ruta-off-1',
      ruta_codigo: 'RUTA-OFF-001',
      conductor_nombre: 'Chofer Offline QR',
      empresa_id: 'emp-qr-offline',
    });

    const fetchMock = vi.fn().mockImplementation(async (input: string) => {
      if (input.includes('/portal-conductor/mis-rutas/')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            empresa_id: 'emp-qr-offline',
            causales: [],
            rutas: [
              {
                id_ruta: 'ruta-off-1',
                codigo: 'RUTA-OFF-001',
                estado: 'EN_CURSO',
                fecha_ruta: '2026-12-10',
                vehiculo_placa: 'OFF-123',
                paradas: [
                  {
                    id_parada: 'par-off-1',
                    secuencia: 1,
                    estado: 'EN_CAMINO',
                    despacho_numero: 'DESP-OFF-1',
                    direccion_texto: 'Zona Industrial',
                    latitud: '10.2100',
                    longitud: '-68.0050',
                    eta_estimada: null,
                    waze_url: null,
                    google_maps_url: null,
                    items_parada: [],
                  },
                ],
              },
            ],
          }),
        };
      }
      if (input.includes('/paradas/par-off-1/escanear-bulto/')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            id_parada: 'par-off-1',
            codigo_bulto: 'LUB-OFFLINE-12',
            verificado: true,
          }),
        };
      }
      return { ok: true, status: 200, json: async () => ({}) };
    });
    vi.stubGlobal('fetch', fetchMock);

    render(
      <QueryClientProvider client={makeQC()}>
        <PortalConductorPage />
      </QueryClientProvider>,
    );

    expect(await screen.findByText(/RUTA-OFF-001/)).toBeInTheDocument();

    // Pasamos el navegador a modo sin red antes de escanear el bulto
    act(() => {
      Object.defineProperty(window.navigator, 'onLine', { value: false, configurable: true });
      window.dispatchEvent(new Event('offline'));
    });

    fireEvent.click(screen.getByRole('button', { name: 'Escanear bulto' }));
    fireEvent.change(await screen.findByLabelText('SKU o Código de Barras'), {
      target: { value: 'LUB-OFFLINE-12' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Verificar bulto' }));

    // Queda encolado en domainOutbox (1 operación pendiente)
    expect(await screen.findByTestId('conductor-outbox-pending')).toHaveTextContent('1 operación(es)');

    // Al recuperar conexión, el efecto de sesión QR ligera vacía el outbox con X-Driver-Portal-Token
    act(() => {
      Object.defineProperty(window.navigator, 'onLine', { value: true, configurable: true });
      window.dispatchEvent(new Event('online'));
    });

    await waitFor(() => {
      const scanCall = fetchMock.mock.calls.find(([u]) =>
        String(u).includes('/paradas/par-off-1/escanear-bulto/'),
      );
      expect(scanCall).toBeDefined();
      expect(scanCall![1].headers['X-Driver-Portal-Token']).toBe('ci-only-dummy-key-drv-off');
      expect(scanCall![1].headers['Idempotency-Key']).toBeTruthy();
    });

    await waitFor(() => expect(screen.queryByTestId('conductor-outbox-pending')).not.toBeInTheDocument());
    expect(await screen.findByText(/operación\(es\) offline sincronizada\(s\) automáticamente/)).toBeInTheDocument();
  }, 20000);
});
