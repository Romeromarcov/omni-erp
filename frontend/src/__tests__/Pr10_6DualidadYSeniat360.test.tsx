import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, cleanup, within, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { FeedbackProvider } from '../contexts/FeedbackContext';

const mockTriggerBlobDownload = vi.fn();

vi.mock('../utils/empresa', () => ({
  getEmpresaId: () => 'emp-001',
}));

vi.mock('../contexts/AuthContext', () => ({
  useAuth: () => ({
    user: { empresas: [{ id_empresa: 'emp-001' }] },
    token: 'test-token',
  }),
}));

vi.mock('../utils/descarga', () => ({
  triggerBlobDownload: (...args: unknown[]) => mockTriggerBlobDownload(...args),
  descargarArchivoAutenticado: vi.fn(),
}));

vi.mock('../services/contabilidadService', () => ({
  contabilidadService: {
    getContactosSelector: vi.fn().mockResolvedValue([
      { id_contacto: 'con-1', nombre_completo: 'Proveedor Fiscal C.A.', rif: 'J-12345678-9' },
    ]),
  },
}));

vi.mock('../services/comprasService', () => ({
  comprasService: {
    getOrdenesPaginated: vi.fn(),
    getFacturasCompra: vi.fn().mockResolvedValue([]),
    getOrden: vi.fn(),
    getDetallesOrden: vi.fn().mockResolvedValue([]),
    getRecepcionesOrden: vi.fn().mockResolvedValue([]),
    aprobarOrden: vi.fn(),
    recepcionar: vi.fn(),
    facturar: vi.fn(),
  },
}));

vi.mock('../services/almacenesService', () => ({
  almacenesService: {
    getAll: vi.fn().mockResolvedValue([]),
  },
}));

vi.mock('../services/productosService', () => ({
  fetchProductos: vi.fn().mockResolvedValue([]),
}));

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    get: vi.fn().mockResolvedValue([{ id_moneda: 'mon-1', codigo_iso: 'USD', nombre: 'Dólar' }]),
  };
});

vi.mock('../services/ventas', () => ({
  notaVentaService: {
    getAllPaginated: vi.fn(),
    update: vi.fn(),
    create: vi.fn(),
  },
  facturaFiscalService: {
    getAllPaginated: vi.fn().mockResolvedValue({ count: 0, next: null, previous: null, results: [] }),
  },
  notaDebitoFiscalService: {
    getFilteredPaginated: vi.fn(),
    getById: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    delete: vi.fn(),
    emitir: vi.fn(),
    createDetalle: vi.fn(),
    deleteDetalle: vi.fn(),
  },
}));

vi.mock('../services/fiscalService', () => ({
  conceptoIslrService: {
    list: vi.fn().mockResolvedValue([
      {
        id: 'conc-1',
        codigo: '015',
        nombre: 'Servicios Profesionales',
        tipo_persona_fiscal: 'PJD',
        base_imponible_pct: '100.00',
        porcentaje_retencion: '5.00',
        aplica_sustraendo: false,
        factor_sustraendo_ut: '0.00',
        activo: true,
      },
    ]),
  },
  retencionIvaService: {
    list: vi.fn(),
    listPaginated: vi.fn(),
    emitir: vi.fn(),
    anular: vi.fn(),
    descargarPdf: vi.fn(),
    exportarTxt: vi.fn(),
  },
  retencionIslrService: {
    list: vi.fn(),
    listPaginated: vi.fn(),
    emitir: vi.fn(),
    anular: vi.fn(),
    descargarPdf: vi.fn(),
    exportarXml: vi.fn(),
    descargarArcAnualPdf: vi.fn(),
  },
  actividadMunicipalService: {
    list: vi.fn(async () => [
      {
        id_actividad: 'act-muni-1',
        id_empresa: 'emp-001',
        municipio: 'Chacao',
        codigo: '2.01',
        nombre: 'Comercio al Mayor',
        alicuota: '1.500',
        porcentaje_retencion: '100.00',
        minimo_tributable_ut: '0.00',
        activo: true,
      },
    ]),
    create: vi.fn(),
    cargarCatalogo: vi.fn(),
  },
  retencionMunicipalService: {
    list: vi.fn(),
    listPaginated: vi.fn(),
    registrar: vi.fn(),
    anular: vi.fn(),
    descargarPdf: vi.fn(),
    exportarTxt: vi.fn(),
  },
  libroInventarioArt177Service: {
    consultar: vi.fn(),
  },
  periodoFiscalService: {
    list: vi.fn(),
    cerrar: vi.fn(),
  },
  imprentaDigitalService: {
    list: vi.fn(),
    listPaginated: vi.fn(),
    emitir: vi.fn(),
    anular: vi.fn(),
  },
}));

import { comprasService } from '../services/comprasService';
import { facturaFiscalService, notaDebitoFiscalService, notaVentaService } from '../services/ventas';
import {
  actividadMunicipalService,
  imprentaDigitalService,
  libroInventarioArt177Service,
  periodoFiscalService,
  retencionIslrService,
  retencionIvaService,
  retencionMunicipalService,
} from '../services/fiscalService';
import { buildNavigation } from '../config/navigation';
import NotasVentaListPage from '../pages/Ventas/NotasVenta/NotasVentaListPage';
import OrdenesCompraListPage from '../pages/Compras/OrdenesCompraListPage';
import OrdenCompraDetailPage from '../pages/Compras/OrdenCompraDetailPage';
import NotasDebitoFiscalListPage from '../pages/Ventas/NotasDebitoFiscal/NotasDebitoFiscalListPage';
import NotaDebitoFiscalFormPage from '../pages/Ventas/NotasDebitoFiscal/NotaDebitoFiscalFormPage';
import NotaDebitoFiscalDetailPage from '../pages/Ventas/NotasDebitoFiscal/NotaDebitoFiscalDetailPage';
import RetencionesPage from '../pages/Fiscal/RetencionesPage';
import LibroInventarioArt177Page from '../pages/Fiscal/LibroInventarioArt177Page';
import PeriodosFiscalesPage from '../pages/Fiscal/PeriodosFiscalesPage';
import ImprentaDigitalPage from '../pages/Fiscal/ImprentaDigitalPage';

function renderWithQuery(ui: React.ReactElement, initialRoute = '/') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[initialRoute]}>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

afterEach(() => {
  cleanup();
});

describe('PR-10.6 — Dualidad FISCAL/GERENCIAL, NotaDebitoFiscal y SENIAT 360°', () => {
  it('NotasVentaListPage muestra chips Fiscal/Gerencial y filtra por ámbito', async () => {
    vi.mocked(notaVentaService.getAllPaginated).mockResolvedValue({
      count: 2,
      next: null,
      previous: null,
      results: [
        {
          id_nota_venta: 'nv-1',
          numero_nota_venta: 'NV-001',
          fecha_nota_venta: '2026-12-01',
          estado: 'BORRADOR',
          ambito: 'FISCAL',
          id_empresa: 'emp-001',
          id_sucursal: 'suc-1',
          id_moneda: 'mon-1',
          id_cliente: { id_cliente: 'c1', nombre: 'Cliente Uno', razon_social: 'Uno C.A.', rif: 'J-1' },
          detalles: [],
        },
        {
          id_nota_venta: 'nv-2',
          numero_nota_venta: 'NV-002',
          fecha_nota_venta: '2026-12-01',
          estado: 'ENTREGADA',
          ambito: 'GERENCIAL',
          id_empresa: 'emp-001',
          id_sucursal: 'suc-1',
          id_moneda: 'mon-1',
          id_cliente: { id_cliente: 'c2', nombre: 'Cliente Dos', razon_social: 'Dos C.A.', rif: 'J-2' },
          detalles: [],
        },
      ],
    });

    const user = userEvent.setup();
    renderWithQuery(<NotasVentaListPage />);
    expect(await screen.findByText('NV-001')).toBeInTheDocument();
    expect(screen.getByText('Fiscal')).toBeInTheDocument();
    expect(screen.getByText('Gerencial')).toBeInTheDocument();

    await user.click(screen.getByLabelText(/ámbito/i));
    await user.click(await screen.findByRole('option', { name: /gerencial/i }));
    await waitFor(() => {
      expect(notaVentaService.getAllPaginated).toHaveBeenCalledWith(1, 20, 'GERENCIAL');
    });
  });

  it('OrdenesCompraListPage muestra chips Fiscal/Gerencial y filtra por ámbito', async () => {
    vi.mocked(comprasService.getOrdenesPaginated).mockResolvedValue({
      count: 2,
      next: null,
      previous: null,
      results: [
        {
          id_orden_compra: 'oc-1',
          id_empresa: 'emp-001',
          id_proveedor: 'p1',
          tipo_operacion: null,
          fecha_cierre_estimada: null,
          numero_orden: 'OC-F1',
          fecha_orden: '2026-12-01',
          estado: 'BORRADOR',
          ambito: 'FISCAL',
          observaciones: null,
          activo: true,
          fecha_creacion: '2026-12-01T10:00:00Z',
        },
        {
          id_orden_compra: 'oc-2',
          id_empresa: 'emp-001',
          id_proveedor: 'p2',
          tipo_operacion: null,
          fecha_cierre_estimada: null,
          numero_orden: 'OC-G1',
          fecha_orden: '2026-12-01',
          estado: 'APROBADA',
          ambito: 'GERENCIAL',
          observaciones: null,
          activo: true,
          fecha_creacion: '2026-12-01T10:00:00Z',
        },
      ],
    });

    const user = userEvent.setup();
    renderWithQuery(<OrdenesCompraListPage />);
    expect(await screen.findByText('OC-F1')).toBeInTheDocument();
    expect(screen.getByText('Fiscal')).toBeInTheDocument();
    expect(screen.getByText('Gerencial')).toBeInTheDocument();

    await user.click(screen.getByLabelText(/ámbito/i));
    await user.click(await screen.findByRole('option', { name: /fiscal \(seniat\)/i }));
    await waitFor(() => {
      expect(comprasService.getOrdenesPaginated).toHaveBeenCalledWith(1, 20, 'FISCAL');
    });
  });

  it('NotasDebitoFiscalListPage y NotaDebitoFiscalDetailPage listan y emiten una ND Fiscal', async () => {
    const ndBorrador = {
      id_nota_debito_fiscal: 'nd-1',
      id_empresa: 'emp-001',
      id_cliente: 'cli-1',
      cliente_nombre: 'Cliente Fiscal S.A.',
      id_factura_origen: 'fac-1',
      factura_numero: 'FAC-0010',
      numero_control: '00-0010',
      numero_nota_debito: 'ND-0001',
      fecha_emision: '2026-12-01',
      base_imponible: '100.0000',
      monto_iva: '16.0000',
      monto_total: '116.0000',
      id_moneda: 'mon-1',
      tasa_cambio: '1.000000',
      motivo: 'INTERES_MORA' as const,
      motivo_display: 'Interés de Mora',
      estado: 'BORRADOR' as const,
      ambito: 'FISCAL' as const,
      activo: true,
      fecha_creacion: '2026-12-01T10:00:00Z',
    };

    vi.mocked(notaDebitoFiscalService.getFilteredPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [ndBorrador],
    });

    renderWithQuery(<NotasDebitoFiscalListPage />);
    expect(await screen.findByText('ND-0001')).toBeInTheDocument();
    expect(screen.getByText('Cliente Fiscal S.A.')).toBeInTheDocument();

    cleanup();

    vi.mocked(notaDebitoFiscalService.getById).mockResolvedValue(ndBorrador);
    vi.mocked(notaDebitoFiscalService.emitir).mockResolvedValue({
      nota_debito: { ...ndBorrador, estado: 'EMITIDA', numero_nota_debito: 'ND-SENIAT-001' },
      cxc_id: 'cxc-99',
      asiento_id: 'asi-88',
      asiento_iva_id: 'asi-89',
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const user = userEvent.setup();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={['/ventas/notas-debito-fiscal/nd-1']}>
          <Routes>
            <Route path="/ventas/notas-debito-fiscal/:id" element={<NotaDebitoFiscalDetailPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await screen.findByText(/Nota de Débito Fiscal ND-0001/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /emitir nota de débito fiscal/i }));
    await user.click(await screen.findByRole('button', { name: /confirmar emisión/i }));

    await waitFor(() => expect(notaDebitoFiscalService.emitir).toHaveBeenCalledWith('nd-1'));
    expect(await screen.findByText(/ND-SENIAT-001/)).toBeInTheDocument();
    expect(screen.getByText(/cxc-99/)).toBeInTheDocument();
  });

  it('RetencionesPage soporta tabs IVA y ISLR, descargas PDF/TXT/XML, emisión y anulación', async () => {
    vi.mocked(retencionIvaService.listPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id_comprobante: 'riva-1',
          id_empresa: 'emp-001',
          numero_comprobante: '2026120001',
          tipo_operacion: 'COMPRA',
          contacto: 'con-1',
          contacto_nombre: 'Proveedor Uno',
          contacto_rif: 'J-1',
          fecha_emision: '2026-12-01',
          periodo_impositivo: '202612',
          numero_documento: 'FC-10',
          numero_control: '00-10',
          numero_documento_afectado: '0',
          tipo_transaccion: '01',
          monto_total_documento: '116.0000',
          monto_exento: '0.0000',
          base_imponible: '100.0000',
          alicuota_iva: '16.00',
          monto_iva: '16.0000',
          porcentaje_retencion: '75.00',
          monto_retenido: '12.0000',
          estado: 'EMITIDO',
          fecha_creacion: '2026-12-01T10:00:00Z',
          fecha_actualizacion: '2026-12-01T10:00:00Z',
        },
      ],
    });
    vi.mocked(retencionIslrService.listPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id_comprobante: 'rislr-1',
          id_empresa: 'emp-001',
          numero_comprobante: 'ISLR-2026-01',
          contacto: 'con-1',
          contacto_nombre: 'Proveedor Uno',
          concepto: 'conc-1',
          concepto_codigo: '015',
          concepto_nombre: 'Servicios Profesionales',
          fecha_emision: '2026-12-01',
          periodo_impositivo: '202612',
          numero_factura: 'FC-10',
          numero_control: '00-10',
          monto_operacion: '100.0000',
          valor_ut_aplicado: '9.0000',
          sustraendo: '0.0000',
          porcentaje_retencion: '5.00',
          monto_retenido: '5.0000',
          estado: 'EMITIDO',
          fecha_creacion: '2026-12-01T10:00:00Z',
          fecha_actualizacion: '2026-12-01T10:00:00Z',
        },
      ],
    });
    vi.mocked(retencionIvaService.descargarPdf).mockResolvedValue();
    vi.mocked(retencionIvaService.exportarTxt).mockResolvedValue();
    vi.mocked(retencionIvaService.anular).mockResolvedValue({} as never);
    vi.mocked(retencionIslrService.descargarPdf).mockResolvedValue();
    vi.mocked(retencionIslrService.exportarXml).mockResolvedValue();

    const user = userEvent.setup();
    renderWithQuery(<RetencionesPage />);

    expect(await screen.findByText('2026120001')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /exportar txt seniat/i }));
    await waitFor(() => expect(retencionIvaService.exportarTxt).toHaveBeenCalled());

    await user.click(screen.getByRole('button', { name: /^pdf$/i }));
    await waitFor(() => expect(retencionIvaService.descargarPdf).toHaveBeenCalledWith('riva-1', '2026120001'));

    await user.click(screen.getByRole('button', { name: /^anular$/i }));
    await user.click(await screen.findByRole('button', { name: /confirmar anulación/i }));
    await waitFor(() => expect(retencionIvaService.anular).toHaveBeenCalledWith('riva-1'));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('tab', { name: /retenciones islr/i }));
    expect(await screen.findByText('ISLR-2026-01')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /exportar xml seniat/i }));
    await waitFor(() => expect(retencionIslrService.exportarXml).toHaveBeenCalled());
  }, 15000);

  it('RetencionesPage soporta tab MUNICIPAL (IAE): catálogo, descargas PDF/TXT/CSV, registro y anulación', async () => {
    vi.mocked(retencionIvaService.listPaginated).mockResolvedValue({
      count: 0,
      next: null,
      previous: null,
      results: [],
    });
    vi.mocked(retencionIslrService.listPaginated).mockResolvedValue({
      count: 0,
      next: null,
      previous: null,
      results: [],
    });
    vi.mocked(retencionMunicipalService.listPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id_comprobante: 'rmuni-1',
          id_empresa: 'emp-001',
          numero_comprobante: '20261200000001',
          tipo_operacion: 'COMPRA',
          fecha_emision: '2026-12-02',
          periodo_fiscal: '202612',
          municipio: 'Chacao',
          licencia_actividades_economicas: 'LAE-100',
          actividad_economica: 'act-muni-1',
          actividad_codigo: '2.01',
          actividad_nombre: 'Comercio al Mayor',
          tercero_nombre: 'Proveedor Uno',
          tercero_rif: 'J-1',
          numero_factura_origen: 'FC-10',
          numero_control_origen: '00-10',
          moneda_documento: 'VES',
          tasa_cambio: '50.000000',
          base_imponible_ves: '10000.00',
          alicuota_aplicada: '1.500',
          porcentaje_retencion_aplicado: '100.00',
          monto_retenido_ves: '150.00',
          monto_retenido_usd: '3.0000',
          estado: 'EMITIDO',
          activo: true,
          fecha_creacion: '2026-12-02T10:00:00Z',
          fecha_actualizacion: '2026-12-02T10:00:00Z',
        },
      ],
    });
    vi.mocked(actividadMunicipalService.cargarCatalogo).mockResolvedValue({
      municipio: 'General',
      creados: 10,
      actualizados: 0,
      existentes: 0,
      total_catalogo: 10,
    });
    vi.mocked(retencionMunicipalService.descargarPdf).mockResolvedValue();
    vi.mocked(retencionMunicipalService.exportarTxt).mockResolvedValue();
    vi.mocked(retencionMunicipalService.anular).mockResolvedValue({} as never);
    vi.mocked(retencionMunicipalService.registrar).mockResolvedValue({
      id_comprobante: 'rmuni-2',
      numero_comprobante: '20261200000002',
    } as never);

    const user = userEvent.setup();
    renderWithQuery(<RetencionesPage />);

    await user.click(screen.getByRole('tab', { name: /retenciones municipales/i }));
    expect(await screen.findByText('20261200000001')).toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText(/chacao/i), { target: { value: 'Chacao' } });
    fireEvent.change(screen.getByLabelText(/período impositivo/i), { target: { value: '2026-12' } });

    await user.click(screen.getByRole('button', { name: /cargar catálogo actividades/i }));
    await waitFor(() => expect(actividadMunicipalService.cargarCatalogo).toHaveBeenCalled());

    await user.click(screen.getByRole('button', { name: /exportar txt municipal/i }));
    await waitFor(() =>
      expect(retencionMunicipalService.exportarTxt).toHaveBeenCalledWith('emp-001', '202612', 'TXT', 'Chacao'),
    );
    await user.click(screen.getByRole('button', { name: /exportar csv municipal/i }));
    await waitFor(() =>
      expect(retencionMunicipalService.exportarTxt).toHaveBeenCalledWith('emp-001', '202612', 'CSV', 'Chacao'),
    );

    await user.click(screen.getByRole('button', { name: /^pdf$/i }));
    await waitFor(() =>
      expect(retencionMunicipalService.descargarPdf).toHaveBeenCalledWith('rmuni-1', '20261200000001'),
    );

    await user.click(screen.getByRole('button', { name: /^anular$/i }));
    const cancelAnular = await screen.findByRole('button', { name: /^cancelar$/i });
    await user.click(cancelAnular);
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /^anular$/i }));
    await user.click(await screen.findByRole('button', { name: /confirmar anulación/i }));
    await waitFor(() => expect(retencionMunicipalService.anular).toHaveBeenCalledWith('rmuni-1'));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /^registrar retención municipal$/i }));
    const dialogCancel = await screen.findByRole('dialog');
    await user.click(within(dialogCancel).getByRole('button', { name: /^cancelar$/i }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /^registrar retención municipal$/i }));
    const dialogMuni = await screen.findByRole('dialog');
    await user.click(within(dialogMuni).getByLabelText(/actividad económica municipal/i));
    await user.click(await screen.findByRole('option', { name: /2\.01/i }));
    await user.click(within(dialogMuni).getByLabelText(/contacto \(opcional\)/i));
    await user.click(await screen.findByRole('option', { name: /proveedor fiscal/i }));
    await user.click(within(dialogMuni).getByLabelText(/tipo operación/i));
    await user.click(await screen.findByRole('option', { name: /venta \(cliente nos retiene\)/i }));
    fireEvent.change(within(dialogMuni).getByLabelText(/municipio \/ alcaldía/i), { target: { value: 'Chacao' } });
    fireEvent.change(within(dialogMuni).getByLabelText(/licencia act\. económicas/i), { target: { value: 'LAE-99' } });
    fireEvent.change(within(dialogMuni).getByLabelText(/tercero nombre/i), { target: { value: 'Cliente Alcaldía' } });
    fireEvent.change(within(dialogMuni).getByLabelText(/tercero rif/i), { target: { value: 'J-99887766-5' } });
    fireEvent.change(within(dialogMuni).getByLabelText(/n° factura origen/i), { target: { value: 'FAC-100' } });
    fireEvent.change(within(dialogMuni).getByLabelText(/n° control origen/i), { target: { value: '00-100' } });
    fireEvent.change(within(dialogMuni).getByLabelText(/fecha emisión/i), { target: { value: '2026-12-05' } });
    fireEvent.change(within(dialogMuni).getByLabelText(/base imponible \(bs\.\)/i), { target: { value: '10000' } });
    fireEvent.change(within(dialogMuni).getByLabelText(/tasa cambio bcv/i), { target: { value: '50.25' } });
    fireEvent.change(within(dialogMuni).getByLabelText(/% retención/i), { target: { value: '80' } });
    await user.click(within(dialogMuni).getByRole('button', { name: /^registrar retención municipal$/i }));
    await waitFor(() =>
      expect(retencionMunicipalService.registrar).toHaveBeenCalledWith(
        expect.objectContaining({
          actividad_economica: 'act-muni-1',
          tipo_operacion: 'VENTA',
          municipio: 'Chacao',
          licencia_actividades_economicas: 'LAE-99',
          base_imponible_ves: '10000',
          porcentaje_retencion: '80',
        }),
      ),
    );
  }, 15000);

  it('LibroInventarioArt177Page renderiza ítems y exporta CSV seguro contra formula injection', async () => {
    vi.mocked(libroInventarioArt177Service.consultar).mockResolvedValue({
      empresa_id: 'emp-001',
      fecha_inicio: '2026-12-01',
      fecha_fin: '2026-12-31',
      ambito: 'FISCAL',
      moneda_pais: 'VES',
      tasa_fiscal_aplicada: '50.0000',
      valor_total_fiscal: '5000.0000',
      items: [
        {
          id_producto: 'prod-1',
          sku: '=SUM(A1)',
          nombre_producto: 'Aceite 20W50',
          existencia_inicial: '10.0000',
          entradas: '5.0000',
          salidas: '3.0000',
          retiros_autoconsumo: '2.0000',
          existencia_final: '10.0000',
          costo_unitario_fiscal: '500.0000',
          valor_final_fiscal: '5000.0000',
        },
      ],
    });

    const user = userEvent.setup();
    renderWithQuery(<LibroInventarioArt177Page />);

    expect(await screen.findByText('Aceite 20W50')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /exportar csv/i }));

    await waitFor(() => expect(mockTriggerBlobDownload).toHaveBeenCalledTimes(1));
    const [blob, filename] = mockTriggerBlobDownload.mock.calls[0] as [Blob, string];
    expect(filename).toBe('libro_inventario_art177_2026-12-01_2026-12-31.csv');
    const csvText = await blob.text();
    expect(csvText).toContain('"\'=SUM(A1)"');
  });

  it('PeriodosFiscalesPage lista períodos y permite cerrar uno tras confirmar', async () => {
    vi.mocked(periodoFiscalService.list).mockResolvedValue([
      { año: 2026, mes: 11, cerrado: false, fecha_cierre: null },
      { año: 2026, mes: 10, cerrado: true, fecha_cierre: '2026-11-01T12:00:00Z' },
    ]);
    vi.mocked(periodoFiscalService.cerrar).mockResolvedValue({
      detalle: 'Período 2026/11 cerrado exitosamente.',
      cerrado: true,
    });

    const user = userEvent.setup();
    renderWithQuery(<PeriodosFiscalesPage />);

    expect(await screen.findByText('11 — Noviembre')).toBeInTheDocument();
    expect(screen.getByText('CERRADO')).toBeInTheDocument();

    const rowCerrarBtns = screen.getAllByRole('button', { name: /^cerrar período$/i });
    await user.click(rowCerrarBtns[rowCerrarBtns.length - 1]);
    await user.click(await screen.findByRole('button', { name: /confirmar cierre/i }));

    await waitFor(() => expect(periodoFiscalService.cerrar).toHaveBeenCalledWith('emp-001', 2026, 11));
  });

  it('ImprentaDigitalPage emite, valida URL segura http/https (no XSS javascript:) y anula con motivo', async () => {
    vi.mocked(imprentaDigitalService.listPaginated).mockResolvedValue({
      count: 2,
      next: null,
      previous: null,
      results: [
        {
          id_emision: 'imp-safe',
          id_empresa: 'emp-001',
          proveedor: 'SIMULADO',
          tipo_documento: 'FACTURA',
          referencia_documento: 'FAC-100',
          numero_control_asignado: '00-000100',
          codigo_validacion: 'VAL-100',
          url_verificacion: 'https://seniat.example.com/verify/100',
          estado: 'EMITIDO',
          emitido_en: '2026-12-01T10:00:00Z',
          fecha_creacion: '2026-12-01T10:00:00Z',
          fecha_actualizacion: '2026-12-01T10:00:00Z',
        },
        {
          id_emision: 'imp-xss',
          id_empresa: 'emp-001',
          proveedor: 'UNIDIGITAL',
          tipo_documento: 'NOTA_DEBITO',
          referencia_documento: 'ND-200',
          numero_control_asignado: '00-000200',
          codigo_validacion: 'VAL-200',
          url_verificacion: 'javascript:alert(1)',
          estado: 'ANULADO',
          emitido_en: '2026-12-01T10:00:00Z',
          fecha_creacion: '2026-12-01T10:00:00Z',
          fecha_actualizacion: '2026-12-01T10:00:00Z',
        },
      ],
    });
    vi.mocked(imprentaDigitalService.emitir).mockResolvedValue({
      id_emision: 'imp-new',
      id_empresa: 'emp-001',
      proveedor: 'SIMULADO',
      tipo_documento: 'FACTURA',
      referencia_documento: 'FAC-101',
      numero_control_asignado: '00-000101',
      codigo_validacion: 'VAL-101',
      url_verificacion: 'https://seniat.example.com/verify/101',
      estado: 'EMITIDO',
      emitido_en: '2026-12-01T11:00:00Z',
      fecha_creacion: '2026-12-01T11:00:00Z',
      fecha_actualizacion: '2026-12-01T11:00:00Z',
    });
    vi.mocked(imprentaDigitalService.anular).mockResolvedValue({} as never);

    const user = userEvent.setup();
    renderWithQuery(<ImprentaDigitalPage />);

    const links = await screen.findAllByRole('link', { name: /verificar seniat/i });
    expect(links).toHaveLength(1);
    expect(links[0]).toHaveAttribute('href', 'https://seniat.example.com/verify/100');

    await user.click(screen.getByRole('button', { name: /emitir en imprenta digital/i }));
    await user.type(await screen.findByLabelText(/referencia documento/i), 'FAC-101');
    await user.click(screen.getByRole('button', { name: /emitir control digital/i }));
    await waitFor(() =>
      expect(imprentaDigitalService.emitir).toHaveBeenCalledWith(
        expect.objectContaining({ tipo_documento: 'FACTURA', referencia_documento: 'FAC-101' }),
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /^anular$/i }));
    await user.type(await screen.findByLabelText(/motivo de anulación/i), 'Documento reemplazado');
    await user.click(screen.getByRole('button', { name: /confirmar anulación/i }));
    await waitFor(() => expect(imprentaDigitalService.anular).toHaveBeenCalledWith('imp-safe', 'Documento reemplazado'));
  });

  it('buildNavigation expone Notas de Débito Fiscal y todas las rutas SENIAT 360°', () => {
    const sections = buildNavigation('emp-001');
    const ventasPaths = sections.find((s) => s.id === 'ventas')?.items?.map((i) => i.path) ?? [];
    const fiscalPaths = sections.find((s) => s.id === 'fiscal')?.items?.map((i) => i.path) ?? [];

    expect(ventasPaths).toContain('/ventas/notas-debito-fiscal');
    expect(fiscalPaths).toEqual(
      expect.arrayContaining([
        '/fiscal/retenciones',
        '/fiscal/libro-inventario-art177',
        '/fiscal/periodos',
        '/fiscal/imprenta-digital',
      ]),
    );
  });

  it('NotaDebitoFiscalFormPage mantiene exactitud de 4 decimales (base + iva === total) y crea borrador', async () => {
    vi.mocked(facturaFiscalService.getAllPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id_factura: 'fac-1',
          id_empresa: 'emp-001',
          id_cliente: { id_cliente: 'cli-1', nombre: 'Cli', razon_social: 'Cliente Uno', rif: 'J-1', telefono: '' },
          numero_factura: 'F-0001',
          numero_control: '00-0001',
          fecha_emision: '2026-12-01',
          id_moneda: 'mon-1',
          tasa_cambio: '1.000000',
          estado: 'EMITIDA',
          base_imponible: '100.00',
          monto_iva: '16.00',
          monto_total: '116.00',
          fecha_creacion: '2026-12-01T10:00:00Z',
          detalles: [],
        },
      ],
    });
    vi.mocked(notaDebitoFiscalService.create).mockResolvedValue({
      id_nota_debito_fiscal: 'nd-created',
      id_empresa: 'emp-001',
      id_cliente: 'cli-1',
      id_factura_origen: 'fac-1',
      numero_control: '',
      numero_nota_debito: '',
      fecha_emision: '2026-12-01',
      base_imponible: '10.0050',
      monto_iva: '1.6008',
      monto_total: '11.6058',
      id_moneda: 'mon-1',
      tasa_cambio: '1.000000',
      motivo: 'AJUSTE_PRECIO',
      estado: 'BORRADOR',
      ambito: 'FISCAL',
      activo: true,
      fecha_creacion: '2026-12-01T10:00:00Z',
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const user = userEvent.setup();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={['/ventas/notas-debito-fiscal/new']}>
          <Routes>
            <Route path="/ventas/notas-debito-fiscal/new" element={<NotaDebitoFiscalFormPage />} />
            <Route path="/ventas/notas-debito-fiscal/:id" element={<div>nd-detalle-ok</div>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await user.click(await screen.findByLabelText(/factura fiscal origen/i));
    await user.click(await screen.findByRole('option', { name: /F-0001/i }));

    const baseInput = screen.getByLabelText(/base imponible/i);
    await user.clear(baseInput);
    await user.type(baseInput, '10.005');
    await user.click(screen.getByRole('button', { name: /calcular iva 16%/i }));

    expect(screen.getByDisplayValue('1.6008')).toBeInTheDocument();
    expect(screen.getByDisplayValue('11.6058')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /guardar nota de débito/i }));
    await waitFor(() =>
      expect(notaDebitoFiscalService.create).toHaveBeenCalledWith(
        expect.objectContaining({
          base_imponible: '10.0050',
          monto_iva: '1.6008',
          monto_total: '11.6058',
        }),
      ),
    );
    expect(await screen.findByText('nd-detalle-ok')).toBeInTheDocument();
  });

  it('NotaDebitoFiscalDetailPage permite eliminar borrador tras confirmar y navega al listado', async () => {
    vi.mocked(notaDebitoFiscalService.getById).mockResolvedValue({
      id_nota_debito_fiscal: 'nd-del-1',
      id_empresa: 'emp-001',
      id_cliente: 'cli-1',
      id_factura_origen: 'fac-1',
      numero_control: '00-01',
      numero_nota_debito: 'ND-DEL',
      fecha_emision: '2026-12-01',
      base_imponible: '10.0000',
      monto_iva: '1.6000',
      monto_total: '11.6000',
      id_moneda: 'mon-1',
      tasa_cambio: '1.000000',
      motivo: 'OTRO',
      estado: 'BORRADOR',
      ambito: 'FISCAL',
      activo: true,
      fecha_creacion: '2026-12-01T10:00:00Z',
    });
    vi.mocked(notaDebitoFiscalService.delete).mockResolvedValue(undefined);

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const user = userEvent.setup();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={['/ventas/notas-debito-fiscal/nd-del-1']}>
          <Routes>
            <Route path="/ventas/notas-debito-fiscal/:id" element={<NotaDebitoFiscalDetailPage />} />
            <Route path="/ventas/notas-debito-fiscal" element={<div>nd-lista-ok</div>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await screen.findByText(/Nota de Débito Fiscal ND-DEL/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /^eliminar$/i }));
    await user.click(await screen.findByRole('button', { name: /confirmar eliminación/i }));
    await waitFor(() => expect(notaDebitoFiscalService.delete).toHaveBeenCalledWith('nd-del-1'));
    expect(await screen.findByText('nd-lista-ok')).toBeInTheDocument();
  });

  it('OrdenCompraDetailPage bloquea ámbito FISCAL cuando la OC es GERENCIAL y envía GERENCIAL al facturar', async () => {
    vi.mocked(comprasService.getOrden).mockResolvedValue({
      id_orden_compra: 'oc-g1',
      id_empresa: 'emp-001',
      id_proveedor: 'prov-1',
      tipo_operacion: null,
      fecha_cierre_estimada: null,
      numero_orden: 'OC-GER-1',
      fecha_orden: '2026-12-01',
      estado: 'APROBADA',
      ambito: 'GERENCIAL',
      observaciones: null,
      activo: true,
      fecha_creacion: '2026-12-01T10:00:00Z',
    });
    vi.mocked(comprasService.getRecepcionesOrden).mockResolvedValue([
      {
        id_recepcion: 'rec-g1',
        id_empresa: 'emp-001',
        id_orden_compra: 'oc-g1',
        fecha_recepcion: '2026-12-01',
        ambito: 'GERENCIAL',
        monto_total: '50.0000',
        observaciones: null,
        activo: true,
        fecha_creacion: '2026-12-01T10:00:00Z',
      },
    ]);
    vi.mocked(comprasService.facturar).mockResolvedValue({
      factura_id: 'fc-g1',
      numero_factura: 'INT-001',
      monto_total: '50.0000',
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const user = userEvent.setup();
    render(
      <QueryClientProvider client={qc}>
        <FeedbackProvider>
          <MemoryRouter initialEntries={['/compras/ordenes/oc-g1']}>
            <Routes>
              <Route path="/compras/ordenes/:id" element={<OrdenCompraDetailPage />} />
            </Routes>
          </MemoryRouter>
        </FeedbackProvider>
      </QueryClientProvider>,
    );

    expect(await screen.findByText(/OC-GER-1/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /^registrar factura$/i }));

    await user.click(await screen.findByLabelText(/ámbito/i));
    const fiscalOpt = await screen.findByRole('option', { name: /fiscal \(seniat\)/i });
    expect(fiscalOpt).toHaveAttribute('aria-disabled', 'true');
    await user.click(screen.getByRole('option', { name: /gerencial \(interno\)/i }));

    await user.type(screen.getByLabelText(/número de factura/i), 'INT-001');
    const submitBtn = screen
      .getAllByRole('button', { name: /registrar factura/i })
      .find((b) => b.getAttribute('type') === 'submit')!;
    await user.click(submitBtn);

    await waitFor(() =>
      expect(comprasService.facturar).toHaveBeenCalledWith({
        recepcion_id: 'rec-g1',
        numero_factura: 'INT-001',
        ambito: 'GERENCIAL',
      }),
    );
  });
});
