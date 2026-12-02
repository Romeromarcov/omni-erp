import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, fireEvent, within, cleanup } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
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
  newIdempotencyKey: vi.fn(() => 'idem-pr10-11'),
}));

vi.mock('../utils/empresa', () => ({ getEmpresaId: () => 'emp-1' }));

import { get, post, patch, del } from '../services/api';
import { buildNavigation } from '../config/navigation';
import FlotaPage from '../pages/Flota/FlotaPage';

const tcoMock = {
  empresa_id: 'emp-1',
  total_unidades: 1,
  unidades_activas: 1,
  unidades_en_mantenimiento: 0,
  costo_combustible_usd: '120.00',
  costo_mantenimiento_usd: '80.00',
  costo_documentos_usd: '50.00',
  costo_total_operativo_usd: '250.00',
  total_km_recorridos: '1000.00',
  total_litros: '125.00',
  alertas_totales: {
    combustible: 0,
    documentos_vencidos: 1,
    documentos_por_vencer: 0,
    mantenimiento_vencido_km: 0,
  },
  unidades: [
    {
      id_unidad: 'u1',
      codigo: 'FL-001',
      placa: 'AA123BB',
      marca_modelo: 'Toyota Hilux',
      estado: 'ACTIVA',
      odometro_actual_km: '15000.00',
      costo_adquisicion_usd: '30000.00',
      costo_combustible_usd: '120.00',
      costo_mantenimiento_usd: '80.00',
      costo_documentos_usd: '50.00',
      costo_total_operativo_usd: '250.00',
      total_litros: '125.00',
      km_recorridos: '1000.00',
      costo_por_km_usd: '0.2500',
      rendimiento_promedio_kml: '8.0000',
      cantidad_mantenimientos: 1,
      alertas: {
        combustible: 0,
        documentos_vencidos: 1,
        documentos_por_vencer: 0,
        mantenimiento_vencido_km: false,
      },
    },
  ],
};

const unidadesMock = [
  {
    id_unidad: 'u1',
    id_empresa: 'emp-1',
    codigo: 'FL-001',
    placa: 'AA123BB',
    marca: 'Toyota',
    modelo: 'Hilux',
    anio: 2024,
    vin_serial_carroceria: '',
    serial_motor: '',
    color: 'Blanco',
    tipo_unidad: 'PICKUP',
    tipo_combustible: 'GASOLINA',
    estado: 'ACTIVA',
    odometro_actual_km: '15000.00',
    capacidad_tanque_litros: '80.00',
    rendimiento_esperado_kml: '8.00',
    tolerancia_rendimiento_pct: '20.00',
    fecha_adquisicion: null,
    costo_adquisicion_usd: '30000.00',
    intervalo_mantenimiento_km: 5000,
    proximo_mantenimiento_km: null,
    id_vehiculo_tms: null,
    vehiculo_tms_placa: null,
    id_centro_costo: null,
    centro_costo_nombre: null,
    id_empleado_asignado: null,
    conductor_asignado_nombre: 'Juan Gómez',
    observaciones: '',
    activo: true,
  },
];

function setupGetMocks() {
  vi.mocked(get).mockImplementation((url: string) => {
    if (url.includes('/flota/unidades/tco-resumen/')) return Promise.resolve(tcoMock);
    if (url.includes('/flota/unidades/')) return Promise.resolve({ results: unidadesMock });
    if (url.includes('/flota/cargas-combustible/')) {
      return Promise.resolve({
        results: [
          {
            id_carga: 'c1',
            id_unidad: 'u1',
            unidad_codigo: 'FL-001',
            unidad_placa: 'AA123BB',
            fecha_carga: '2026-12-01',
            tipo_combustible: 'GASOLINA',
            litros: '45.00',
            precio_unitario_usd: '0.5000',
            monto_total_usd: '22.50',
            id_moneda: null,
            monto_moneda_original: null,
            tasa_cambio: '1.000000',
            odometro_km: '15000.00',
            odometro_anterior_km: '14640.00',
            km_recorridos: '360.00',
            rendimiento_kml: '8.0000',
            tanque_lleno: true,
            alerta_consumo: true,
            motivo_alerta: 'Consumo elevado',
            estacion_servicio: 'E/S Centro',
            numero_comprobante: 'C-01',
            ambito: 'FISCAL',
            id_gasto: 'g-1',
            observaciones: '',
          },
        ],
      });
    }
    if (url.includes('/flota/documentos/')) {
      return Promise.resolve({
        results: [
          {
            id_documento: 'd1',
            id_unidad: 'u1',
            unidad_codigo: 'FL-001',
            unidad_placa: 'AA123BB',
            tipo_documento: 'RCV',
            numero_documento: 'RCV-01',
            entidad_emisora: 'Seguros Caracas',
            fecha_emision: '2026-01-01',
            fecha_vencimiento: '2026-12-31',
            dias_alerta_previa: 30,
            costo_prima_usd: '50.00',
            estado: 'POR_VENCER',
            ultima_alerta_en: null,
            archivo_url: '',
            observaciones: '',
          },
        ],
      });
    }
    if (url.includes('/flota/asignaciones/')) {
      return Promise.resolve({
        results: [
          {
            id_asignacion: 'asg-0',
            id_unidad: 'u1',
            unidad_codigo: 'FL-001',
            unidad_placa: 'AA123BB',
            id_empleado: null,
            id_conductor_tms: null,
            conductor_nombre: 'Juan Gómez',
            conductor_cedula: 'V-11222333',
            fecha_inicio: '2026-11-01T08:00:00Z',
            fecha_fin: null,
            odometro_inicio_km: '14000.00',
            odometro_fin_km: null,
            vigente: true,
            observaciones: '',
          },
        ],
      });
    }
    if (url.includes('/flota/lecturas-odometro/')) {
      return Promise.resolve({
        results: [
          {
            id_lectura: 'lec-0',
            id_unidad: 'u1',
            unidad_codigo: 'FL-001',
            unidad_placa: 'AA123BB',
            fecha_lectura: '2026-12-01T10:00:00Z',
            odometro_km: '15000.00',
            origen: 'MANUAL',
            observaciones: '',
          },
        ],
      });
    }
    if (url.includes('/flota/mantenimientos/')) {
      return Promise.resolve({
        results: [
          {
            id_mantenimiento: 'm1',
            id_unidad: 'u1',
            unidad_codigo: 'FL-001',
            unidad_placa: 'AA123BB',
            tipo: 'PREVENTIVO',
            estado: 'PROGRAMADO',
            titulo: 'Cambio de aceite',
            descripcion: '',
            fecha_programada: '2026-12-01',
            fecha_inicio: null,
            fecha_completado: null,
            odometro_km: null,
            proximo_servicio_km: null,
            costo_mano_obra_usd: '30.00',
            costo_repuestos_usd: '50.00',
            costo_total_usd: '80.00',
            ambito: 'FISCAL',
            taller_externo: 'Taller Norte',
            numero_factura: '',
            id_proveedor: null,
            id_gasto: null,
          },
        ],
      });
    }
    return Promise.resolve({ results: [] });
  });
}

function renderFlota() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <FeedbackProvider>
        <MemoryRouter>
          <FlotaPage />
        </MemoryRouter>
      </FeedbackProvider>
    </QueryClientProvider>,
  );
}

describe('FlotaPage y menú modular (PR-10.11)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setupGetMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it('expone Flota Patrimonial cuando modulosActivos incluye flota', () => {
    const soloFlota = buildNavigation('emp-1', { modulosActivos: ['flota'] });
    expect(soloFlota.some((s) => s.id === 'flota' && s.path === '/flota')).toBe(true);
    expect(soloFlota.some((s) => s.id === 'ventas')).toBe(false);
  });

  it('renderiza TCO, evalúa vencimientos y opera Unidades / Combustible / Mantenimiento / Documentos VE', async () => {
    vi.mocked(post).mockResolvedValue({
      evaluados: 1,
      vencidos: 1,
      por_vencer: 0,
      alertas: 1,
      id_unidad: 'u2',
      id_lectura: 'lec-1',
      id_carga: 'c1',
      alerta_consumo: false,
      estado: 'EN_TALLER',
      id_documento: 'doc-1',
    });

    renderFlota();

    expect(await screen.findByText(/FL-001 \(AA123BB\)/)).toBeInTheDocument();
    expect(screen.getByText(/\$ 250\.00/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Evaluar vencimientos VE/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/flota/documentos/evaluar-vencimientos/',
        {},
        { headers: { 'Idempotency-Key': 'idem-pr10-11' } },
      ),
    );

    // Tab Unidades -> Registrar odómetro
    fireEvent.click(screen.getByRole('tab', { name: /Unidades/i }));
    expect(await screen.findByText('Juan Gómez')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Odómetro/i }));
    const odoDlg = await screen.findByRole('dialog');
    fireEvent.change(within(odoDlg).getByLabelText(/Nuevo odómetro/i), { target: { value: '15200.00' } });
    fireEvent.click(within(odoDlg).getByRole('button', { name: /Confirmar lectura/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/flota/unidades/u1/registrar-odometro/',
        expect.objectContaining({ odometro_km: '15200.00' }),
        { headers: { 'Idempotency-Key': 'idem-pr10-11' } },
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Tab Combustible -> Registrar carga
    fireEvent.click(screen.getByRole('tab', { name: /Combustible/i }));
    fireEvent.click(screen.getByRole('button', { name: /Registrar carga combustible/i }));
    const combDlg = await screen.findByRole('dialog');
    fireEvent.click(within(combDlg).getByRole('button', { name: /Guardar carga/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/flota/cargas-combustible/',
        expect.objectContaining({ id_unidad: 'u1', generar_gasto: true }),
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Tab Mantenimiento -> Iniciar mantenimiento
    fireEvent.click(screen.getByRole('tab', { name: /Mantenimiento/i }));
    expect(await screen.findByText('Cambio de aceite')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Iniciar/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/flota/mantenimientos/m1/iniciar/',
        {},
        { headers: { 'Idempotency-Key': 'idem-pr10-11' } },
      ),
    );

    // Tab Documentos VE -> Crear RCV y verificar historial asignaciones/lecturas
    fireEvent.click(screen.getByRole('tab', { name: /Documentos VE e Historial/i }));
    fireEvent.click(screen.getByRole('button', { name: /Nuevo documento VE/i }));
    const docDlg = await screen.findByRole('dialog');
    fireEvent.change(within(docDlg).getByLabelText(/Número/i), { target: { value: 'RCV-889' } });
    fireEvent.click(within(docDlg).getByRole('button', { name: /Guardar documento/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/flota/documentos/',
        expect.objectContaining({ id_unidad: 'u1', numero_documento: 'RCV-889' }),
      ),
    );
  }, 20000);

  it('crea/edita/desactiva unidad, asigna conductor y programa/completa/cancela mantenimiento', async () => {
    vi.mocked(post).mockResolvedValue({
      id_unidad: 'u-new',
      id_asignacion: 'asg-1',
      id_mantenimiento: 'm2',
      estado: 'COMPLETADO',
    });
    vi.mocked(patch).mockResolvedValue({ ...unidadesMock[0], marca: 'Ford' });
    vi.mocked(del).mockResolvedValue(undefined);

    renderFlota();
    await screen.findByText(/FL-001 \(AA123BB\)/);

    // Tab Unidades: Nueva unidad
    fireEvent.click(screen.getByRole('tab', { name: /Unidades/i }));
    fireEvent.click(await screen.findByRole('button', { name: /Nueva unidad/i }));
    const uDlg = await screen.findByRole('dialog');
    fireEvent.change(within(uDlg).getByLabelText(/Código/i), { target: { value: 'FL-002' } });
    fireEvent.change(within(uDlg).getByLabelText(/Placa/i), { target: { value: 'BB222CC' } });
    fireEvent.change(within(uDlg).getByLabelText(/^Marca$/i), { target: { value: 'Ford' } });
    fireEvent.change(within(uDlg).getByLabelText(/Modelo/i), { target: { value: 'Ranger' } });
    fireEvent.click(within(uDlg).getByRole('button', { name: /^Guardar$/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/flota/unidades/', expect.objectContaining({ codigo: 'FL-002', placa: 'BB222CC' })),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Editar unidad
    fireEvent.click(screen.getByRole('button', { name: /^Editar$/i }));
    const eDlg = await screen.findByRole('dialog');
    fireEvent.change(within(eDlg).getByLabelText(/^Marca$/i), { target: { value: 'Ford Edit' } });
    fireEvent.click(within(eDlg).getByRole('button', { name: /^Guardar$/i }));
    await waitFor(() => expect(patch).toHaveBeenCalledWith('/flota/unidades/u1/', expect.objectContaining({ marca: 'Ford Edit' })));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Asignar conductor
    fireEvent.click(screen.getByRole('button', { name: /Conductor/i }));
    const aDlg = await screen.findByRole('dialog');
    fireEvent.change(within(aDlg).getByLabelText(/Nombre conductor/i), { target: { value: 'Carlos Ruiz' } });
    fireEvent.click(within(aDlg).getByRole('button', { name: /Confirmar asignación/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/flota/unidades/u1/asignar-conductor/',
        expect.objectContaining({ conductor_nombre: 'Carlos Ruiz' }),
        { headers: { 'Idempotency-Key': 'idem-pr10-11' } },
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Desactivar unidad
    fireEvent.click(screen.getByRole('button', { name: /Desactivar/i }));
    await waitFor(() => expect(del).toHaveBeenCalledWith('/flota/unidades/u1/'));

    // Tab Mantenimiento: Programar, Completar y Cancelar
    fireEvent.click(screen.getByRole('tab', { name: /Mantenimiento/i }));
    fireEvent.click(await screen.findByRole('button', { name: /Programar mantenimiento/i }));
    const mDlg = await screen.findByRole('dialog');
    fireEvent.change(within(mDlg).getByLabelText(/Título del servicio/i), { target: { value: 'Frenos delanteros' } });
    fireEvent.click(within(mDlg).getByRole('button', { name: /^Programar$/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith('/flota/mantenimientos/', expect.objectContaining({ titulo: 'Frenos delanteros' })),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Completar mantenimiento
    fireEvent.click(screen.getByRole('button', { name: /^Completar$/i }));
    const compDlg = await screen.findByRole('dialog');
    fireEvent.change(within(compDlg).getByLabelText(/Mano de obra USD/i), { target: { value: '45.00' } });
    fireEvent.click(within(compDlg).getByRole('button', { name: /Completar servicio/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/flota/mantenimientos/m1/completar/',
        expect.objectContaining({ costo_mano_obra_usd: '45.00' }),
        { headers: { 'Idempotency-Key': 'idem-pr10-11' } },
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Cancelar mantenimiento
    fireEvent.click(screen.getByRole('button', { name: /^Cancelar$/i }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/flota/mantenimientos/m1/cancelar/',
        {},
        { headers: { 'Idempotency-Key': 'idem-pr10-11' } },
      ),
    );
  }, 20000);

  it('muestra alertas de error ante fallos de API y maneja filtros', async () => {
    vi.mocked(post).mockRejectedValue(new Error('Fallo backend flota'));
    vi.mocked(del).mockRejectedValue(new Error('No autorizado'));

    renderFlota();
    await screen.findByText(/FL-001 \(AA123BB\)/);

    fireEvent.change(screen.getByLabelText(/Desde/i), { target: { value: '2026-01-01' } });
    fireEvent.change(screen.getByLabelText(/Hasta/i), { target: { value: '2026-12-31' } });
    fireEvent.click(screen.getByRole('button', { name: /Refrescar/i }));

    fireEvent.click(screen.getByRole('button', { name: /Evaluar vencimientos VE/i }));
    expect(await screen.findByText(/Fallo backend flota/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('tab', { name: /Unidades/i }));
    fireEvent.change(await screen.findByLabelText(/Buscar unidad/i), { target: { value: 'FL-001' } });
    fireEvent.click(await screen.findByRole('button', { name: /Desactivar/i }));
    expect((await screen.findAllByText(/No autorizado/i)).length).toBeGreaterThanOrEqual(1);

    fireEvent.click(screen.getByRole('tab', { name: /Combustible/i }));
    fireEvent.click(screen.getByLabelText(/Solo alertas de consumo anómalo/i));
    fireEvent.click(screen.getByRole('button', { name: /Registrar carga combustible/i }));
    const combDlg = await screen.findByRole('dialog');
    fireEvent.click(within(combDlg).getByRole('button', { name: /Guardar carga/i }));
    expect(await within(combDlg).findByText(/Fallo backend flota/i)).toBeInTheDocument();
    fireEvent.click(within(combDlg).getByRole('button', { name: /^Cancelar$/i }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  }, 20000);
});
