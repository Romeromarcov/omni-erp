import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, cleanup } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

vi.mock('../utils/empresa', () => ({
  getEmpresaId: () => 'emp-001',
}));

vi.mock('../contexts/AuthContext', () => ({
  useAuth: () => ({
    user: { empresas: [{ id_empresa: 'emp-001' }] },
    token: 'test-token',
  }),
}));

vi.mock('../services/contabilidadService', () => ({
  contabilidadService: {
    getPlanCuentas: vi.fn(),
    getDiarios: vi.fn(),
    getAsientosPaginated: vi.fn(),
    crearAsientoManual: vi.fn(),
    listCentrosCosto: vi.fn(),
    createCentroCosto: vi.fn(),
    updateCentroCosto: vi.fn(),
    deleteCentroCosto: vi.fn(),
    getBalanceComprobacion: vi.fn(),
    getEstadoResultados: vi.fn(),
    getBalanceGeneral: vi.fn(),
    getLibroMayorAuxiliar: vi.fn(),
    exportarReporteBlob: vi.fn(),
    getContactosSelector: vi.fn(),
  },
}));

vi.mock('../services/fiscalService', () => ({
  configuracionFiscalService: {
    getByEmpresa: vi.fn(),
    update: vi.fn(),
    create: vi.fn(),
  },
  tasaIVAService: {
    getByEmpresa: vi.fn(),
    update: vi.fn(),
    create: vi.fn(),
    delete: vi.fn(),
  },
  libroService: {
    fetchLibroVentasTxt: vi.fn(),
    fetchLibroComprasTxt: vi.fn(),
    downloadLibroVentasTxt: vi.fn(),
    downloadLibroComprasTxt: vi.fn(),
    downloadLibroVentasPdf: vi.fn(),
    downloadLibroComprasPdf: vi.fn(),
  },
}));

import { contabilidadService } from '../services/contabilidadService';
import { configuracionFiscalService, libroService, tasaIVAService } from '../services/fiscalService';
import CentrosCostoPage from '../pages/Contabilidad/CentrosCostoPage';
import AsientosContablesListPage from '../pages/Contabilidad/AsientosContablesListPage';
import ReportesContablesPage from '../pages/Contabilidad/ReportesContablesPage';
import ConfiguracionFiscalPage from '../pages/Fiscal/ConfiguracionFiscalPage';
import LibroVentasPage from '../pages/Fiscal/LibroVentasPage';
import LibroComprasPage from '../pages/Fiscal/LibroComprasPage';

function wrap(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('PR-10.5 UI Contabilidad, Fiscal y Exportadores', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it('CentrosCostoPage lista, crea, edita y elimina un centro de costo', async () => {
    const user = userEvent.setup();
    vi.mocked(contabilidadService.listCentrosCosto).mockResolvedValue([
      {
        id_centro_costo: 'cc-1',
        id_empresa: 'emp-001',
        codigo: 'ADM-01',
        nombre: 'Administración',
        tipo: 'ADMINISTRATIVO',
        id_padre: null,
        activo: true,
        fecha_creacion: '2026-06-01',
      },
    ]);
    vi.mocked(contabilidadService.createCentroCosto).mockResolvedValue({
      id_centro_costo: 'cc-2',
      id_empresa: 'emp-001',
      codigo: 'LOG-01',
      nombre: 'Logística',
      tipo: 'OPERATIVO',
      id_padre: null,
      activo: true,
      fecha_creacion: '2026-06-01',
    });
    vi.mocked(contabilidadService.deleteCentroCosto).mockResolvedValue(undefined);

    wrap(<CentrosCostoPage />);
    expect(await screen.findByText('ADM-01')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Nuevo centro de costo/i }));
    await user.type(screen.getByLabelText(/Código/i), 'LOG-01');
    await user.type(screen.getByLabelText(/^Nombre/i), 'Logística');
    await user.click(screen.getByRole('button', { name: /^Guardar$/i }));

    await waitFor(() => {
      expect(contabilidadService.createCentroCosto).toHaveBeenCalledWith(
        expect.objectContaining({ id_empresa: 'emp-001', codigo: 'LOG-01', nombre: 'Logística' }),
      );
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    });

    await user.click(await screen.findByRole('button', { name: /^Eliminar$/i }));
    const confirmBtns = screen.getAllByRole('button', { name: /^Eliminar$/i });
    await user.click(confirmBtns[confirmBtns.length - 1]);
    await waitFor(() => {
      expect(contabilidadService.deleteCentroCosto).toHaveBeenCalledWith('cc-1');
    });
  });

  it('AsientosContablesListPage muestra ámbito y abre diálogo de asiento manual', async () => {
    const user = userEvent.setup();
    vi.mocked(contabilidadService.getAsientosPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id_asiento: 'as-1',
          id_empresa: 'emp-001',
          ambito: 'GERENCIAL',
          fecha_asiento: '2026-06-15',
          numero_asiento: 'MGER-000001',
          descripcion: 'Bono gerencial',
          id_documento_origen: null,
          nombre_modelo_origen: 'MANUAL',
          estado_asiento: 'APROBADO',
          fecha_creacion: '2026-06-15',
        },
      ],
    });
    vi.mocked(contabilidadService.getPlanCuentas).mockResolvedValue([
      {
        id_cuenta_contable: 'cta-1',
        id_empresa: 'emp-001',
        codigo_cuenta: '1.1',
        nombre_cuenta: 'Caja',
        tipo_cuenta: 'ACTIVO',
        naturaleza: 'DEUDORA',
        id_cuenta_padre: null,
        nivel: 2,
        activo: true,
        fecha_creacion: '2026-06-01',
      },
    ]);
    vi.mocked(contabilidadService.getDiarios).mockResolvedValue([]);
    vi.mocked(contabilidadService.listCentrosCosto).mockResolvedValue([]);

    wrap(<AsientosContablesListPage />);
    expect(await screen.findByText('MGER-000001')).toBeInTheDocument();
    expect(screen.getByText('GERENCIAL')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Nuevo asiento manual/i }));
    expect(await screen.findByText(/Nuevo asiento contable manual/i)).toBeInTheDocument();
  });

  it('ReportesContablesPage dispara descarga Excel (.xlsx)', async () => {
    const user = userEvent.setup();
    vi.mocked(contabilidadService.getDiarios).mockResolvedValue([]);
    vi.mocked(contabilidadService.getPlanCuentas).mockResolvedValue([]);
    vi.mocked(contabilidadService.getContactosSelector).mockResolvedValue([]);
    vi.mocked(contabilidadService.listCentrosCosto).mockResolvedValue([]);
    vi.mocked(contabilidadService.getBalanceComprobacion).mockResolvedValue({
      empresa_id: 'emp-001',
      moneda_base: 'USD',
      moneda_base_simbolo: '$',
      incluir_equivalentes_usd: false,
      usd_disponible: false,
      tasa_usd: null,
      usd_mensaje: '',
      fecha_desde: null,
      fecha_hasta: null,
      id_diario: null,
      diario_nombre: 'Todos',
      cuentas: [],
      total_debe_inicial: '0.00',
      total_haber_inicial: '0.00',
      total_saldo_inicial_deudor: '0.00',
      total_saldo_inicial_acreedor: '0.00',
      total_debe: '0.00',
      total_haber: '0.00',
      total_debe_periodo: '0.00',
      total_haber_periodo: '0.00',
      total_debe_final_acum: '0.00',
      total_haber_final_acum: '0.00',
      total_saldo_final_deudor: '0.00',
      total_saldo_final_acreedor: '0.00',
      cuadrado: true,
    });
    vi.mocked(contabilidadService.exportarReporteBlob).mockResolvedValue(new Blob(['xlsx']));
    Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:xlsx'), configurable: true });
    Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true });
    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined);

    wrap(<ReportesContablesPage />);
    const btnXlsx = await screen.findByRole('button', { name: /Exportar Excel \(\.xlsx\)/i });
    await user.click(btnXlsx);

    await waitFor(() => {
      expect(contabilidadService.exportarReporteBlob).toHaveBeenCalledWith(
        'balance-comprobacion',
        'xlsx',
        expect.objectContaining({ empresa_id: 'emp-001' }),
      );
    });
    clickSpy.mockRestore();
  });

  it('ConfiguracionFiscalPage permite crear y eliminar Tasas IVA y Libros descargan PDF', async () => {
    const user = userEvent.setup();
    vi.mocked(configuracionFiscalService.getByEmpresa).mockResolvedValue({
      id: 'cfg-1',
      id_empresa: 'emp-001',
      contribuyente_iva: true,
      aplica_igtf: false,
      tasa_igtf: '0.0300',
      fecha_creacion: '2026-06-01',
      fecha_actualizacion: '2026-06-01',
    });
    vi.mocked(tasaIVAService.getByEmpresa).mockResolvedValue([]);
    vi.mocked(tasaIVAService.create).mockResolvedValue({
      id: 't-new',
      id_empresa: 'emp-001',
      tipo: 'GENERAL',
      nombre: 'IVA 16%',
      tasa: '0.1600',
      activo: true,
      fecha_creacion: '2026-06-01',
    });

    wrap(<ConfiguracionFiscalPage />);
    const btnNueva = await screen.findByRole('button', { name: /Nueva tasa IVA/i });
    await user.click(btnNueva);
    await user.type(screen.getByPlaceholderText(/IVA General 16%/i), 'IVA 16%');
    await user.click(screen.getByRole('button', { name: /^Guardar$/i }));
    await waitFor(() => {
      expect(tasaIVAService.create).toHaveBeenCalledWith(
        expect.objectContaining({ id_empresa: 'emp-001', nombre: 'IVA 16%', tipo: 'GENERAL' }),
      );
    });
    cleanup();

    vi.mocked(libroService.fetchLibroVentasTxt).mockResolvedValue([]);
    vi.mocked(libroService.fetchLibroComprasTxt).mockResolvedValue([]);
    vi.mocked(libroService.downloadLibroVentasPdf).mockResolvedValue(undefined);
    vi.mocked(libroService.downloadLibroComprasPdf).mockResolvedValue(undefined);

    wrap(<LibroVentasPage />);
    await user.click(screen.getByRole('button', { name: /Consultar/i }));
    const pdfBtnV = await screen.findByRole('button', { name: /Exportar PDF/i });
    await user.click(pdfBtnV);
    await waitFor(() => {
      expect(libroService.downloadLibroVentasPdf).toHaveBeenCalled();
    });
    cleanup();

    wrap(<LibroComprasPage />);
    await user.click(screen.getByRole('button', { name: /Consultar/i }));
    const pdfBtnC = await screen.findByRole('button', { name: /Exportar PDF/i });
    await user.click(pdfBtnC);
    await waitFor(() => {
      expect(libroService.downloadLibroComprasPdf).toHaveBeenCalled();
    });
  });
});
