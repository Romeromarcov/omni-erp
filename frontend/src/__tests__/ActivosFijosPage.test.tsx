import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { FeedbackProvider } from '../contexts/FeedbackContext';
import ActivosFijosPage from '../pages/Contabilidad/ActivosFijosPage';
import { contabilidadService } from '../services/contabilidadService';

vi.mock('../utils/empresa', () => ({
  getEmpresaId: () => 'emp-001',
}));

vi.mock('../services/contabilidadService', async () => {
  const actual = await vi.importActual<typeof import('../services/contabilidadService')>(
    '../services/contabilidadService',
  );
  return {
    ...actual,
    contabilidadService: {
      ...actual.contabilidadService,
      listActivosFijos: vi.fn(),
      createActivoFijo: vi.fn(),
      ejecutarDepreciacionMensual: vi.fn(),
      darDeBajaActivoFijo: vi.fn(),
      listDepreciacionesActivo: vi.fn(),
      getPlanCuentas: vi.fn(),
    },
  };
});

function wrap(ui: React.ReactElement) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <FeedbackProvider>{ui}</FeedbackProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('ActivosFijosPage (Ola 2B)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(contabilidadService.listActivosFijos).mockResolvedValue([
      {
        id_activo: 'af-1',
        id_empresa: 'emp-001',
        codigo: 'AF-001',
        nombre: 'Camión Reparto',
        descripcion: 'Vehículo distribución',
        fecha_adquisicion: '2026-01-01',
        fecha_inicio_depreciacion: '2026-01-01',
        costo_adquisicion: '12000.00',
        valor_residual: '0.00',
        vida_util_meses: 60,
        depreciacion_acumulada: '400.00',
        valor_en_libros: '11600.00',
        metodo_depreciacion: 'LINEAL',
        estado: 'ACTIVO',
        cuenta_activo: 'cta-1',
        cuenta_depreciacion_acumulada: 'cta-2',
        cuenta_gasto_depreciacion: 'cta-3',
        ambito: 'FISCAL',
        activo: true,
        fecha_creacion: '2026-01-01T00:00:00Z',
      },
    ]);
    vi.mocked(contabilidadService.listDepreciacionesActivo).mockResolvedValue([
      {
        id_depreciacion: 'dep-1',
        id_empresa: 'emp-001',
        id_activo: 'af-1',
        activo_codigo: 'AF-001',
        activo_nombre: 'Camión Reparto',
        anio: 2026,
        mes: 2,
        fecha_depreciacion: '2026-02-28',
        monto_depreciado: '200.00',
        depreciacion_acumulada_posterior: '400.00',
        valor_libros_posterior: '11600.00',
        asiento_contable: 'as-1',
        asiento_numero: 'ASI-001',
        fecha_creacion: '2026-02-28T00:00:00Z',
      },
    ]);
    vi.mocked(contabilidadService.getPlanCuentas).mockResolvedValue([
      {
        id_cuenta_contable: 'cta-1',
        id_empresa: 'emp-001',
        codigo_cuenta: '1.2.01',
        nombre_cuenta: 'Propiedad Planta y Equipo',
        tipo_cuenta: 'ACTIVO',
        naturaleza: 'DEUDORA',
        id_cuenta_padre: null,
        nivel: 3,
        es_imputable: true,
        activo: true,
        fecha_creacion: '2026-01-01',
      },
      {
        id_cuenta_contable: 'cta-2',
        id_empresa: 'emp-001',
        codigo_cuenta: '1.2.02',
        nombre_cuenta: 'Depreciación Acumulada',
        tipo_cuenta: 'ACTIVO',
        naturaleza: 'ACREEDORA',
        id_cuenta_padre: null,
        nivel: 3,
        es_imputable: true,
        activo: true,
        fecha_creacion: '2026-01-01',
      },
      {
        id_cuenta_contable: 'cta-3',
        id_empresa: 'emp-001',
        codigo_cuenta: '6.1.05',
        nombre_cuenta: 'Gasto Depreciación',
        tipo_cuenta: 'GASTO',
        naturaleza: 'DEUDORA',
        id_cuenta_padre: null,
        nivel: 3,
        es_imputable: true,
        activo: true,
        fecha_creacion: '2026-01-01',
      },
    ]);
    vi.mocked(contabilidadService.ejecutarDepreciacionMensual).mockResolvedValue({
      anio: 2026,
      mes: 3,
      fecha_depreciacion: '2026-03-31',
      activos_depreciados: 1,
      monto_total: '200.00',
      asientos: ['as-2'],
    });
    vi.mocked(contabilidadService.createActivoFijo).mockResolvedValue({
      id_activo: 'af-2',
      id_empresa: 'emp-001',
      codigo: 'AF-002',
      nombre: 'Montacargas',
      descripcion: 'Almacén',
      fecha_adquisicion: '2026-03-01',
      fecha_inicio_depreciacion: '2026-03-01',
      costo_adquisicion: '6000.00',
      valor_residual: '0.00',
      vida_util_meses: 60,
      depreciacion_acumulada: '0.00',
      valor_en_libros: '6000.00',
      metodo_depreciacion: 'LINEAL',
      estado: 'ACTIVO',
      cuenta_activo: 'cta-1',
      cuenta_depreciacion_acumulada: 'cta-2',
      cuenta_gasto_depreciacion: 'cta-3',
      ambito: 'FISCAL',
      activo: true,
      fecha_creacion: '2026-03-01T00:00:00Z',
    });
    vi.mocked(contabilidadService.darDeBajaActivoFijo).mockResolvedValue({
      id_activo: 'af-1',
      id_empresa: 'emp-001',
      codigo: 'AF-001',
      nombre: 'Camión Reparto',
      descripcion: 'Vehículo distribución',
      fecha_adquisicion: '2026-01-01',
      fecha_inicio_depreciacion: '2026-01-01',
      costo_adquisicion: '12000.00',
      valor_residual: '0.00',
      vida_util_meses: 60,
      depreciacion_acumulada: '400.00',
      valor_en_libros: '11600.00',
      metodo_depreciacion: 'LINEAL',
      estado: 'BAJA',
      cuenta_activo: 'cta-1',
      cuenta_depreciacion_acumulada: 'cta-2',
      cuenta_gasto_depreciacion: 'cta-3',
      ambito: 'FISCAL',
      activo: true,
      fecha_creacion: '2026-01-01T00:00:00Z',
    });
  });

  it('lista activos fijos, crea, da de baja, ejecuta depreciación mensual y muestra historial', async () => {
    const user = userEvent.setup();
    wrap(<ActivosFijosPage />);

    expect(await screen.findByText('Camión Reparto')).toBeInTheDocument();
    expect(screen.getByText('AF-001')).toBeInTheDocument();

    // Filtrar por estado
    await user.click(screen.getByLabelText(/filtrar por estado/i));
    await user.click(await screen.findByRole('option', { name: /^activo$/i }));
    await waitFor(() => expect(contabilidadService.listActivosFijos).toHaveBeenCalledWith('ACTIVO'));

    // Crear nuevo activo fijo
    await user.click(screen.getByRole('button', { name: /nuevo activo fijo/i }));
    const crearDialog = await screen.findByRole('dialog');
    fireEvent.change(within(crearDialog).getByLabelText(/^código/i), { target: { value: 'AF-002' } });
    fireEvent.change(within(crearDialog).getByLabelText(/^nombre/i), { target: { value: 'Montacargas' } });
    fireEvent.change(within(crearDialog).getByLabelText(/descripción/i), { target: { value: 'Almacén' } });
    fireEvent.change(within(crearDialog).getByLabelText(/costo adquisición/i), { target: { value: '6000.00' } });
    fireEvent.change(within(crearDialog).getByLabelText(/valor residual/i), { target: { value: '0.00' } });
    fireEvent.change(within(crearDialog).getByLabelText(/vida útil/i), { target: { value: '60' } });
    await user.click(within(crearDialog).getByLabelText(/cuenta contable activo/i));
    await user.click(await screen.findByRole('option', { name: /1\.2\.01/i }));
    await user.click(within(crearDialog).getByLabelText(/cuenta depreciación acumulada/i));
    await user.click(await screen.findByRole('option', { name: /1\.2\.02/i }));
    await user.click(within(crearDialog).getByLabelText(/cuenta gasto depreciación/i));
    await user.click(await screen.findByRole('option', { name: /6\.1\.05/i }));
    await user.click(within(crearDialog).getByRole('button', { name: /guardar activo/i }));
    await waitFor(() =>
      expect(contabilidadService.createActivoFijo).toHaveBeenCalledWith(
        expect.objectContaining({ codigo: 'AF-002', nombre: 'Montacargas' }),
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    // Dar de baja activo existente
    await user.click(screen.getByRole('button', { name: /dar de baja/i }));
    const bajaDialog = await screen.findByRole('dialog');
    fireEvent.change(within(bajaDialog).getByLabelText(/motivo de baja/i), { target: { value: 'Venta unidad' } });
    await user.click(within(bajaDialog).getByRole('button', { name: /confirmar baja/i }));
    await waitFor(() => expect(contabilidadService.darDeBajaActivoFijo).toHaveBeenCalledWith('af-1', 'Venta unidad'));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /ejecutar depreciación mensual/i }));
    const dialog = await screen.findByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText(/año/i), { target: { value: '2026' } });
    fireEvent.change(within(dialog).getByLabelText(/mes/i), { target: { value: '3' } });
    await user.click(within(dialog).getByRole('button', { name: /ejecutar depreciación/i }));

    await waitFor(() =>
      expect(contabilidadService.ejecutarDepreciacionMensual).toHaveBeenCalledWith({
        id_empresa: 'emp-001',
        anio: 2026,
        mes: 3,
      }),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('tab', { name: /historial de depreciaciones/i }));
    expect(await screen.findByText('ASI-001')).toBeInTheDocument();
  }, 20000);
});
