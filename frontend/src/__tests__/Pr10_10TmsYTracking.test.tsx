import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, fireEvent, within, cleanup } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { FeedbackProvider } from '../contexts/FeedbackContext';

vi.mock('../services/api', () => ({
  API_URL: 'http://localhost:8000/api',
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  del: vi.fn(),
  fetchBlob: vi.fn(),
}));

vi.mock('../lib/idempotency', () => ({
  IDEMPOTENCY_HEADER: 'Idempotency-Key',
  newIdempotencyKey: vi.fn(() => 'idem-pr10-10'),
}));

vi.mock('../utils/empresa', () => ({ getEmpresaId: () => 'emp-1' }));

import { get, post, patch, del } from '../services/api';
import TmsBackofficePage from '../pages/Despacho/TmsBackofficePage';
import TrackingPublicoPage from '../pages/Despacho/TrackingPublicoPage';

const torreMock = {
  kpis: {
    rutas_planificadas: 1,
    rutas_en_curso: 1,
    vehiculos_disponibles: 1,
    vehiculos_en_ruta: 0,
    paradas_pendientes: 2,
  },
  vehiculos: [
    {
      id_vehiculo: 'veh-1',
      placa: 'ABC-123',
      marca_modelo: 'Chevrolet NHR',
      estado: 'DISPONIBLE',
      latitud_actual: '10.480594',
      longitud_actual: '-66.903606',
      gps_actualizado_en: '2026-06-30T10:00:00Z',
    },
  ],
  rutas: [],
};

const rutasMock = [
  {
    id_ruta: 'rut-1',
    id_empresa: 'emp-1',
    codigo: 'RUTA-001',
    fecha_ruta: '2026-06-30',
    id_almacen_origen: 'alm-1',
    origen_lat: '10.480594',
    origen_lng: '-66.903606',
    id_vehiculo: 'veh-1',
    vehiculo_placa: 'ABC-123',
    id_conductor: 'cond-1',
    conductor_nombre: 'Pedro Pérez',
    id_zona: 'zon-1',
    estado: 'PLANIFICADA',
    estado_display: 'Planificada',
    distancia_estimada_km: '12.50',
    duracion_estimada_min: 25,
    peso_total_kg: '200.00',
    volumen_total_m3: '2.00',
    costo_flete_estimado_usd: '15.00',
    proveedor_delivery_externo: 'PROPIO',
    referencia_delivery_externo: '',
    tracking_url_externo: '',
    id_guia_imprenta_digital: null,
    guia_numero_control: '',
    activo: true,
  },
];

const vehiculosMock = [
  {
    id_vehiculo: 'veh-1',
    id_empresa: 'emp-1',
    placa: 'ABC-123',
    marca_modelo: 'Chevrolet NHR',
    tipo_vehiculo: 'PANEL',
    capacidad_kg: '1500.0000',
    capacidad_m3: '10.0000',
    capacidad_paletas: '4.00',
    capacidad_litros: '0.00',
    velocidad_promedio_kmh: '40.00',
    estado: 'DISPONIBLE',
    latitud_actual: '10.480594',
    longitud_actual: '-66.903606',
    gps_actualizado_en: null,
    activo: true,
  },
];

const conductoresMock = [
  {
    id_conductor: 'cond-1',
    id_empresa: 'emp-1',
    id_empleado: null,
    id_usuario: null,
    nombre_completo: 'Pedro Pérez',
    cedula: 'V-11122333',
    telefono: '04141234567',
    licencia_grado: '5TA',
    licencia_vence: null,
    id_vehiculo_asignado: 'veh-1',
    vehiculo_placa: 'ABC-123',
    disponible: true,
    activo: true,
  },
];

const zonasMock = [
  {
    id_zona: 'zon-1',
    id_empresa: 'emp-1',
    codigo: 'CCS-ESTE',
    nombre: 'Caracas Este',
    ciudad: 'Caracas',
    estado_provincia: 'Miranda',
    centro_lat: null,
    centro_lng: null,
    radio_km: '15.00',
    tarifa_base_usd: '10.0000',
    tiempo_servicio_min: 15,
    observaciones: '',
    activo: true,
  },
];

const tarifasMock = [
  {
    id_tarifa: 'tar-1',
    id_empresa: 'emp-1',
    id_zona: 'zon-1',
    zona_nombre: 'Caracas Este',
    tipo_calculo: 'FIJA',
    monto_base_usd: '15.0000',
    tarifa_unidad_usd: '0.5000',
    minimo_usd: '10.0000',
    moneda_referencia: 'USD',
    activo: true,
  },
];

const paradasMock = [
  {
    id_parada: 'par-1',
    id_empresa: 'emp-1',
    id_ruta: 'rut-1',
    id_despacho: 'dsp-1',
    despacho_numero: 'DSP-100',
    secuencia: 1,
    estado: 'PENDIENTE',
    estado_display: 'Pendiente',
    latitud: '10.491000',
    longitud: '-66.851000',
    direccion_texto: 'Altamira',
    distancia_tramo_km: '4.20',
    eta_estimada: null,
    fecha_llegada_real: null,
    token_tracking: '11111111-1111-1111-1111-111111111111',
  },
];

function wrap(ui: React.ReactElement, route = '/') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <FeedbackProvider>
        <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
      </FeedbackProvider>
    </QueryClientProvider>,
  );
}

describe('PR-10.10 Backoffice TMS y Tracking Público', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.startsWith('/despacho/rutas/torre-control')) return Promise.resolve(torreMock);
      if (url.startsWith('/despacho/rutas/rut-1/tracking-delivery')) {
        return Promise.resolve({ estado: 'EN_RUTA' });
      }
      if (url.startsWith('/despacho/rutas')) return Promise.resolve(rutasMock);
      if (url.startsWith('/despacho/vehiculos')) return Promise.resolve(vehiculosMock);
      if (url.startsWith('/despacho/conductores')) return Promise.resolve(conductoresMock);
      if (url.startsWith('/despacho/zonas-logisticas')) return Promise.resolve(zonasMock);
      if (url.startsWith('/despacho/tarifas-flete')) return Promise.resolve(tarifasMock);
      if (url.includes('/whatsapp-tracking')) {
        return Promise.resolve({
          tracking_url: 'http://localhost:3000/tracking/tok-1',
          whatsapp_deeplink: 'https://wa.me/?text=hola',
        });
      }
      if (url.startsWith('/despacho/paradas')) return Promise.resolve(paradasMock);
      if (url.startsWith('/almacenes/almacenes')) {
        return Promise.resolve([{ id_almacen: 'alm-1', nombre_almacen: 'Almacén Central', id_empresa: 'emp-1' }]);
      }
      if (url.startsWith('/despacho/despachos')) {
        return Promise.resolve([
          {
            id_despacho: 'dsp-1',
            numero_despacho: 'DSP-100',
            direccion_destino: 'Altamira',
            estado_despacho: 'PENDIENTE',
          },
        ]);
      }
      return Promise.resolve([]);
    });
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it('opera las 5 pestañas de TmsBackofficePage (Torre GPS, Rutas VRP/SENIAT/Delivery, Vehículos, Conductores, Zonas/Tarifas)', async () => {
    vi.mocked(post).mockImplementation((url: string) => {
      if (url.includes('/actualizar-gps/')) return Promise.resolve(vehiculosMock[0]);
      if (url.includes('/optimizar-vrp/')) {
        return Promise.resolve({ rutas_creadas: 1, despachos_asignados: ['dsp-1'], despachos_no_asignados: [], rutas: rutasMock });
      }
      if (url.includes('/cotizar-delivery/')) return Promise.resolve({ tarifa_usd: '4.50' });
      if (url.includes('/emitir-guia-seniat/')) return Promise.resolve({ numero_control: 'GUIA-001' });
      return Promise.resolve({});
    });
    vi.mocked(patch).mockResolvedValue({});
    vi.mocked(del).mockResolvedValue(undefined);
    const openSpy = vi.spyOn(window, 'open').mockImplementation(() => null);

    wrap(<TmsBackofficePage />);

    // Tab 0: Torre de Control GPS + Refrescar
    expect(await screen.findByText(/ABC-123 · Chevrolet NHR/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Refrescar TMS' }));
    fireEvent.click(screen.getByRole('button', { name: 'Actualizar GPS' }));
    const dlgGps = await screen.findByRole('dialog');
    fireEvent.change(within(dlgGps).getByLabelText('Latitud GPS'), { target: { value: '10.49' } });
    fireEvent.change(within(dlgGps).getByLabelText('Longitud GPS'), { target: { value: '-66.85' } });
    fireEvent.click(within(dlgGps).getByRole('button', { name: 'Guardar GPS' }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/despacho/vehiculos/veh-1/actualizar-gps/',
        { latitud: '10.49', longitud: '-66.85' },
        { headers: { 'Idempotency-Key': 'idem-pr10-10' } },
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Tab 1: Rutas VRP, Iniciar/Cancelar, Guía SENIAT, Delivery Ext & Paradas
    fireEvent.click(screen.getByRole('tab', { name: /Rutas VRP/ }));
    expect(await screen.findByText('RUTA-001')).toBeInTheDocument();
    fireEvent.mouseDown(screen.getByLabelText('Filtrar estado ruta'));
    fireEvent.click(await screen.findByRole('option', { name: 'Planificada' }));
    expect(await screen.findByText('RUTA-001')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Iniciar' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/despacho/rutas/rut-1/iniciar/', {}, expect.any(Object)));
    fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/despacho/rutas/rut-1/cancelar/', {}, expect.any(Object)));

    // Cotizar Delivery Externo
    fireEvent.click(screen.getByRole('button', { name: 'Cotizar Delivery Ext.' }));
    const dlgCot = await screen.findByRole('dialog');
    fireEvent.click(within(dlgCot).getByRole('button', { name: 'Cotizar envío' }));
    expect(await within(dlgCot).findByText(/4\.50/)).toBeInTheDocument();
    fireEvent.click(within(dlgCot).getByRole('button', { name: 'Cerrar' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Optimizar VRP IA
    fireEvent.click(screen.getByRole('button', { name: 'Optimizar VRP IA' }));
    const dlgVrp = await screen.findByRole('dialog');
    fireEvent.mouseDown(within(dlgVrp).getByLabelText('Almacén origen VRP'));
    fireEvent.click(await screen.findByRole('option', { name: 'Almacén Central' }));
    fireEvent.mouseDown(within(dlgVrp).getByLabelText('Despachos pendientes VRP'));
    fireEvent.click(await screen.findByRole('option', { name: /DSP-100/ }));
    fireEvent.keyDown(document.activeElement || document.body, { key: 'Escape' });
    fireEvent.mouseDown(within(dlgVrp).getByLabelText('Vehículos VRP'));
    fireEvent.click(await screen.findByRole('option', { name: /ABC-123/ }));
    fireEvent.keyDown(document.activeElement || document.body, { key: 'Escape' });
    fireEvent.click(within(dlgVrp).getByRole('button', { name: 'Ejecutar VRP' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/despacho/rutas/optimizar-vrp/', expect.any(Object), expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Guía SENIAT
    fireEvent.click(screen.getByRole('button', { name: 'Guía SENIAT' }));
    const dlgGuia = await screen.findByRole('dialog');
    fireEvent.click(within(dlgGuia).getByRole('button', { name: 'Confirmar Guía SENIAT' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/despacho/rutas/rut-1/emitir-guia-seniat/', expect.any(Object), expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Delivery Ext.
    fireEvent.click(screen.getByRole('button', { name: 'Delivery Ext.' }));
    const dlgDeliv = await screen.findByRole('dialog');
    fireEvent.change(within(dlgDeliv).getByLabelText('Dirección destino'), { target: { value: 'Chacao Av. Fco Miranda' } });
    fireEvent.click(within(dlgDeliv).getByRole('button', { name: 'Solicitar unidad' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/despacho/rutas/rut-1/solicitar-delivery/', expect.any(Object), expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Paradas + WhatsApp tracking
    fireEvent.click(screen.getByRole('button', { name: 'Paradas' }));
    expect(await screen.findByText(/#1 · DSP-100/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'WhatsApp tracking' }));
    await waitFor(() => expect(openSpy).toHaveBeenCalledWith('https://wa.me/?text=hola', '_blank', 'noopener,noreferrer'));
    fireEvent.click(screen.getByRole('button', { name: 'Cerrar' }));
    await waitFor(() => expect(screen.queryByText(/Paradas de RUTA-001/)).not.toBeInTheDocument());

    // Tab 2: Vehículos (filtros + Crear + Editar + Eliminar + GPS)
    fireEvent.click(screen.getByRole('tab', { name: 'Vehículos' }));
    expect(await screen.findByText('ABC-123')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Buscar vehículo'), { target: { value: 'ABC' } });
    fireEvent.mouseDown(screen.getByLabelText('Estado vehículo'));
    fireEvent.click(await screen.findByRole('option', { name: 'DISPONIBLE' }));
    expect(await screen.findByText('ABC-123')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Editar' }));
    const dlgVehEdit = await screen.findByRole('dialog');
    fireEvent.click(within(dlgVehEdit).getByRole('button', { name: 'Guardar vehículo' }));
    await waitFor(() => expect(patch).toHaveBeenCalledWith('/despacho/vehiculos/veh-1/', expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Eliminar' }));
    await waitFor(() => expect(del).toHaveBeenCalledWith('/despacho/vehiculos/veh-1/'));

    fireEvent.click(screen.getByRole('button', { name: 'Nuevo vehículo' }));
    const dlgVeh = await screen.findByRole('dialog');
    fireEvent.change(within(dlgVeh).getByLabelText('Placa'), { target: { value: 'XYZ-789' } });
    fireEvent.change(within(dlgVeh).getByLabelText('Marca y modelo'), { target: { value: 'Isuzu' } });
    fireEvent.click(within(dlgVeh).getByRole('button', { name: 'Guardar vehículo' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/despacho/vehiculos/', expect.objectContaining({ placa: 'XYZ-789' })));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Tab 3: Conductores (Crear + Editar + Eliminar)
    fireEvent.click(screen.getByRole('tab', { name: 'Conductores' }));
    expect(await screen.findByText('V-11122333')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Editar' }));
    const dlgCondEdit = await screen.findByRole('dialog');
    fireEvent.click(within(dlgCondEdit).getByRole('button', { name: 'Guardar conductor' }));
    await waitFor(() => expect(patch).toHaveBeenCalledWith('/despacho/conductores/cond-1/', expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Eliminar' }));
    await waitFor(() => expect(del).toHaveBeenCalledWith('/despacho/conductores/cond-1/'));

    fireEvent.click(screen.getByRole('button', { name: 'Nuevo conductor' }));
    const dlgCond = await screen.findByRole('dialog');
    fireEvent.change(within(dlgCond).getByLabelText('Nombre completo'), { target: { value: 'Luis Rojas' } });
    fireEvent.change(within(dlgCond).getByLabelText('Cédula conductor'), { target: { value: 'V-888' } });
    fireEvent.click(within(dlgCond).getByRole('button', { name: 'Guardar conductor' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/despacho/conductores/', expect.objectContaining({ cedula: 'V-888' })));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Tab 4: Zonas y Tarifas (Crear + Editar + Eliminar + filtro)
    fireEvent.click(screen.getByRole('tab', { name: 'Zonas y Tarifas Flete' }));
    expect(await screen.findByText('CCS-ESTE')).toBeInTheDocument();
    fireEvent.mouseDown(screen.getByLabelText('Filtrar zona tarifa'));
    fireEvent.click(await screen.findByRole('option', { name: 'Caracas Este' }));
    expect(await screen.findByText('CCS-ESTE')).toBeInTheDocument();

    const editBtns = screen.getAllByRole('button', { name: 'Editar' });
    fireEvent.click(editBtns[0]);
    const dlgZonaEdit = await screen.findByRole('dialog');
    fireEvent.click(within(dlgZonaEdit).getByRole('button', { name: 'Guardar zona' }));
    await waitFor(() => expect(patch).toHaveBeenCalledWith('/despacho/zonas-logisticas/zon-1/', expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getAllByRole('button', { name: 'Editar' })[1]);
    const dlgTarEdit = await screen.findByRole('dialog');
    fireEvent.click(within(dlgTarEdit).getByRole('button', { name: 'Guardar tarifa' }));
    await waitFor(() => expect(patch).toHaveBeenCalledWith('/despacho/tarifas-flete/tar-1/', expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    const delBtns = screen.getAllByRole('button', { name: 'Eliminar' });
    fireEvent.click(delBtns[0]);
    await waitFor(() => expect(del).toHaveBeenCalledWith('/despacho/zonas-logisticas/zon-1/'));
    fireEvent.click(delBtns[1]);
    await waitFor(() => expect(del).toHaveBeenCalledWith('/despacho/tarifas-flete/tar-1/'));

    fireEvent.click(screen.getByRole('button', { name: 'Nueva zona' }));
    const dlgZon = await screen.findByRole('dialog');
    fireEvent.change(within(dlgZon).getByLabelText('Código zona'), { target: { value: 'Z2' } });
    fireEvent.change(within(dlgZon).getByLabelText('Nombre zona'), { target: { value: 'Valencia' } });
    fireEvent.click(within(dlgZon).getByRole('button', { name: 'Guardar zona' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/despacho/zonas-logisticas/', expect.objectContaining({ codigo: 'Z2' })));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Nueva tarifa' }));
    const dlgTar = await screen.findByRole('dialog');
    fireEvent.click(within(dlgTar).getByRole('button', { name: 'Guardar tarifa' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/despacho/tarifas-flete/', expect.any(Object)));
    openSpy.mockRestore();
  }, 25000);

  it('TrackingPublicoPage muestra tracking en vivo sin login y maneja 404', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({
      ok: true,
      json: () =>
        Promise.resolve({
          numero_despacho: 'DSP-900',
          ruta_codigo: 'RUTA-009',
          secuencia: 2,
          estado: 'EN_CAMINO',
          estado_display: 'En Camino',
          eta_estimada: '2026-06-30T14:00:00Z',
          fecha_llegada_real: null,
          vehiculo_lat: '10.48',
          vehiculo_lng: '-66.90',
          proveedor_delivery_externo: 'PROPIO',
          tracking_url_externo: 'https://tracking.example.com/123',
        }),
    });
    vi.stubGlobal('fetch', fetchMock);

    wrap(
      <Routes>
        <Route path="/tracking/:token" element={<TrackingPublicoPage />} />
      </Routes>,
      '/tracking/11111111-1111-1111-1111-111111111111',
    );
    expect(await screen.findByText('DSP-900')).toBeInTheDocument();
    expect(screen.getByText(/RUTA-009 \(Parada #2\)/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Ver ubicación GPS en mapa/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Tracking proveedor externo/ })).toBeInTheDocument();

    cleanup();
    fetchMock.mockResolvedValueOnce({
      ok: false,
      status: 404,
      json: () => Promise.resolve({ detail: 'Tracking no encontrado.' }),
    });
    wrap(
      <Routes>
        <Route path="/tracking/:token" element={<TrackingPublicoPage />} />
      </Routes>,
      '/tracking/00000000-0000-0000-0000-000000000000',
    );
    expect(await screen.findByText(/Tracking no encontrado/)).toBeInTheDocument();
  });
});
