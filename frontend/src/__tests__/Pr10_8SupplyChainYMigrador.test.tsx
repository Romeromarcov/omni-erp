import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { FeedbackProvider } from '../contexts/FeedbackContext';

vi.mock('../utils/empresa', () => ({
  getEmpresaId: () => 'emp-001',
}));

vi.mock('../services/almacenesService', () => ({
  almacenesService: {
    getAll: vi.fn().mockResolvedValue([
      { id_almacen: 'alm-1', nombre_almacen: 'Almacén Central' },
      { id_almacen: 'alm-2', nombre_almacen: 'Almacén Valencia' },
    ]),
  },
}));

vi.mock('../services/productosService', () => ({
  fetchProductos: vi.fn().mockResolvedValue([
    { id_producto: 'prod-1', sku: 'SKU-1', nombre_producto: 'Aceite 20W50' },
  ]),
}));

vi.mock('../services/tesoreriaService', () => ({
  tesoreriaService: {
    getCuentasBancarias: vi.fn().mockResolvedValue([
      { id_cuenta_bancaria: 'cta-1', nombre_banco: 'Banesco', numero_cuenta: '0134-0001' },
    ]),
  },
}));

vi.mock('../services/integrationHubService', () => ({
  getConectores: vi.fn().mockResolvedValue({
    count: 1,
    next: null,
    previous: null,
    results: [
      {
        id_conector: 'con-odoo-1',
        nombre: 'Odoo Lubrikca ReadOnly',
        proveedor_codigo: 'odoo',
        configuracion_publica: { host: 'https://odoo.ejemplo.com' },
      },
    ],
  }),
}));

vi.mock('../services/supplyChainService', () => ({
  costosDestinoService: {
    listPaginated: vi.fn(),
    create: vi.fn(),
    agregarLinea: vi.fn(),
    aplicar: vi.fn(),
    anular: vi.fn(),
  },
  threeWayMatchingService: {
    listarFacturasCompra: vi.fn(),
    listarRecepcionesMercancia: vi.fn(),
    validar: vi.fn(),
  },
  transferenciasTransitoService: {
    listPaginated: vi.fn(),
    despachar: vi.fn(),
    recibir: vi.fn(),
    cancelar: vi.fn(),
  },
  conteosInventarioService: {
    listPaginated: vi.fn(),
    create: vi.fn(),
    escanear: vi.fn(),
    enviarAprobacion: vi.fn(),
    aprobarAplicar: vi.fn(),
    anular: vi.fn(),
  },
}));

vi.mock('../services/bancosExtractosService', () => ({
  bancosExtractosService: {
    listarExtractos: vi.fn(),
    importarExtracto: vi.fn(),
    saldosConsolidados: vi.fn(),
    listarPropuestas: vi.fn(),
    generarPropuestas: vi.fn(),
    decidirPropuesta: vi.fn(),
  },
}));

vi.mock('../services/migracionDatosService', () => ({
  plantillasMigracionService: { getAll: vi.fn().mockResolvedValue([]) },
  procesosMigracionService: { getAll: vi.fn().mockResolvedValue([]) },
  detallesErrorMigracionService: { getAll: vi.fn().mockResolvedValue([]) },
  ESTADO_PROCESO_OPCIONES: [],
  ESTADO_PROCESO_COLOR: {},
  migrador1ClickService: {
    getFormatos: vi.fn(),
    preview: vi.fn(),
    ejecutar: vi.fn(),
  },
}));

import { buildNavigation } from '../config/navigation';
import CostosDestinoPage from '../pages/Compras/CostosDestinoPage';
import TransferenciasTransitoPage from '../pages/Inventario/TransferenciasTransitoPage';
import ConteosInventarioPage from '../pages/Inventario/ConteosInventarioPage';
import ExtractosPreconciliacionPage from '../pages/Tesoreria/ExtractosPreconciliacionPage';
import MigracionDatosPage from '../pages/MigracionDatos/MigracionDatosPage';
import {
  conteosInventarioService,
  costosDestinoService,
  threeWayMatchingService,
  transferenciasTransitoService,
} from '../services/supplyChainService';
import { bancosExtractosService } from '../services/bancosExtractosService';
import { migrador1ClickService } from '../services/migracionDatosService';

function wrapQuery(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <FeedbackProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </FeedbackProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

afterEach(() => {
  cleanup();
});

describe('PR-10.8 — Supply Chain VE, Extractos Bancos VE + Pre-conciliación y Migrador 1-Click', () => {
  it('CostosDestinoPage gestiona Landed Costs (crear, líneas, aplicar) y ejecuta 3-Way Matching', async () => {
    const borrador = {
      id_costo_destino: 'cd-1',
      id_empresa: 'emp-001',
      id_recepcion: 'rec-1',
      numero_documento: 'CD-001',
      fecha: '2026-12-01',
      metodo_prorrateo: 'VALOR' as const,
      ambito: 'FISCAL' as const,
      monto_total: '0.0000',
      estado: 'BORRADOR' as const,
      activo: true,
      lineas: [],
      asignaciones: [],
    };
    vi.mocked(costosDestinoService.listPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [borrador],
    });
    vi.mocked(threeWayMatchingService.listarRecepcionesMercancia).mockResolvedValue([
      {
        id_recepcion: 'rec-1',
        id_empresa: 'emp-001',
        id_orden_compra: 'oc-1',
        fecha_recepcion: '2026-12-01',
        monto_total: '1000.00',
        observaciones: null,
        activo: true,
        fecha_creacion: '2026-12-01T00:00:00Z',
      },
    ]);
    vi.mocked(threeWayMatchingService.listarFacturasCompra).mockResolvedValue([
      {
        id_factura_compra: 'fc-1',
        id_empresa: 'emp-001',
        id_proveedor: 'prov-1',
        numero_factura: 'FC-099',
        fecha_emision: '2026-12-01',
        monto_total: '1000.00',
      },
    ]);
    vi.mocked(costosDestinoService.create).mockResolvedValue({ ...borrador, id_costo_destino: 'cd-2', numero_documento: 'CD-002' });
    vi.mocked(costosDestinoService.agregarLinea).mockResolvedValue({
      id_linea_costo_destino: 'lin-1',
      id_empresa: 'emp-001',
      id_costo_destino: 'cd-2',
      concepto: 'FLETE',
      descripcion: 'Flete puerto',
      monto: '200.0000',
      activo: true,
    });
    vi.mocked(costosDestinoService.aplicar).mockResolvedValue({
      costo_destino: {
        ...borrador,
        id_costo_destino: 'cd-2',
        numero_documento: 'CD-002',
        estado: 'APLICADO',
        monto_total: '200.0000',
        lineas: [],
        asignaciones: [
          {
            id_asignacion: 'asg-1',
            id_empresa: 'emp-001',
            id_costo_destino: 'cd-2',
            id_detalle_recepcion: 'dr-1',
            id_producto: 'prod-1',
            producto_nombre: 'Aceite 20W50',
            base_prorrateo: '1000.00',
            porcentaje_prorrateo: '100.00',
            costo_adicional_total: '200.00',
            costo_adicional_unitario: '2.00',
            costo_unitario_anterior: '10.00',
            costo_unitario_nuevo: '12.00',
          },
        ],
      },
      monto_total: '200.0000',
      productos_revaluados: [{ producto: 'prod-1', costo_unitario_nuevo: '12.00' }],
      asiento_id: 'as-1',
    });
    vi.mocked(threeWayMatchingService.validar).mockResolvedValue({
      factura_id: 'fc-1',
      numero_factura: 'FC-099',
      orden_compra_id: 'oc-1',
      recepcion_id: 'rec-1',
      estado: 'CONFORME',
      aprobable_automaticamente: true,
      discrepancias: [],
      comparativo_productos: [
        {
          id_producto: 'prod-1',
          producto: 'Aceite 20W50',
          cantidad_oc: '10.0000',
          cantidad_recibida: '10.0000',
          cantidad_facturada: '10.0000',
          precio_unitario_oc: '100.0000',
          precio_unitario_factura: '100.0000',
          conforme_cantidad: true,
          conforme_precio: true,
        },
      ],
    });

    vi.mocked(costosDestinoService.anular).mockResolvedValue({ ...borrador, estado: 'ANULADO' });
    const user = userEvent.setup();
    wrapQuery(<CostosDestinoPage />);

    expect(await screen.findByText('CD-001')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/buscar documento/i), { target: { value: 'CD' } });
    fireEvent.change(screen.getByLabelText(/buscar documento/i), { target: { value: '' } });

    await user.click(screen.getByRole('button', { name: /ver \/ gestionar/i }));
    const manageDialog = await screen.findByRole('dialog');
    await user.click(within(manageDialog).getByRole('button', { name: /^anular$/i }));
    await waitFor(() => expect(costosDestinoService.anular).toHaveBeenCalledWith('cd-1'));
    await user.click(within(manageDialog).getByRole('button', { name: /cerrar/i }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /nuevo costo en destino/i }));
    const createDialog = await screen.findByRole('dialog');
    await user.click(within(createDialog).getByLabelText(/recepción de mercancía/i));
    await user.click(await screen.findByRole('option', { name: /2026-12-01/i }));
    fireEvent.change(within(createDialog).getByLabelText(/número documento/i), { target: { value: 'CD-002' } });
    fireEvent.change(within(createDialog).getByLabelText(/^fecha$/i), { target: { value: '2026-12-02' } });
    fireEvent.change(within(createDialog).getByLabelText(/nro\. expediente/i), { target: { value: 'EXP-1' } });
    fireEvent.change(within(createDialog).getByLabelText(/observaciones/i), { target: { value: 'Importación lote 1' } });
    await user.click(within(createDialog).getByRole('button', { name: /crear costo/i }));

    const detailDialog = await screen.findByRole('dialog');
    fireEvent.change(within(detailDialog).getByLabelText(/descripción línea/i), { target: { value: 'Flete puerto' } });
    fireEvent.change(within(detailDialog).getByLabelText(/^monto$/i), { target: { value: '200.00' } });
    await user.click(within(detailDialog).getByRole('button', { name: /agregar línea/i }));
    await waitFor(() => expect(costosDestinoService.agregarLinea).toHaveBeenCalled());

    await user.click(within(detailDialog).getByRole('button', { name: /aplicar prorrateo/i }));
    expect(await within(detailDialog).findByText('Aceite 20W50')).toBeInTheDocument();
    await user.click(within(detailDialog).getByRole('button', { name: /cerrar/i }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('tab', { name: /3-way matching/i }));
    await user.click(await screen.findByLabelText(/factura de compra/i));
    await user.click(await screen.findByRole('option', { name: /fc-099/i }));
    fireEvent.change(screen.getByLabelText(/tolerancia cantidad/i), { target: { value: '0.50' } });
    fireEvent.change(screen.getByLabelText(/tolerancia precio/i), { target: { value: '2.00' } });
    await user.click(screen.getByRole('button', { name: /validar 3-way matching/i }));

    expect(await screen.findByText('CONFORME')).toBeInTheDocument();
    expect(screen.getByText('Aceite 20W50')).toBeInTheDocument();
  }, 20000);

  it('TransferenciasTransitoPage despacha en tránsito y recibe en almacén destino', async () => {
    const transEnTransito = {
      id_transferencia_transito: 'tr-1',
      id_empresa: 'emp-001',
      numero: 'TT-001',
      id_almacen_origen: 'alm-1',
      almacen_origen_nombre: 'Almacén Central',
      id_almacen_destino: 'alm-2',
      almacen_destino_nombre: 'Almacén Valencia',
      ambito: 'GERENCIAL' as const,
      estado: 'EN_TRANSITO' as const,
      fecha_despacho: '2026-12-01T08:00:00Z',
      detalles: [
        {
          id_detalle: 'det-1',
          id_empresa: 'emp-001',
          id_transferencia: 'tr-1',
          id_producto: 'prod-1',
          producto_nombre: 'Aceite 20W50',
          cantidad_despachada: '5.0000',
          cantidad_recibida: '0.0000',
          costo_unitario: '10.0000',
        },
      ],
    };
    vi.mocked(transferenciasTransitoService.listPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [transEnTransito],
    });
    vi.mocked(transferenciasTransitoService.despachar).mockResolvedValue({ ...transEnTransito, numero: 'TT-002' });
    vi.mocked(transferenciasTransitoService.recibir).mockResolvedValue({
      transferencia: { ...transEnTransito, estado: 'RECIBIDA' },
      movimientos_entrada: ['mov-1'],
      mermas: [],
    });
    vi.mocked(transferenciasTransitoService.cancelar).mockResolvedValue({ ...transEnTransito, estado: 'CANCELADA' });

    const user = userEvent.setup();
    wrapQuery(<TransferenciasTransitoPage />);

    expect(await screen.findByText('TT-001')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /despachar transferencia/i }));
    const despDialog = await screen.findByRole('dialog');
    await user.click(within(despDialog).getByLabelText(/almacén origen/i));
    await user.click(await screen.findByRole('option', { name: 'Almacén Central' }));
    await user.click(within(despDialog).getByLabelText(/almacén destino/i));
    await user.click(await screen.findByRole('option', { name: 'Almacén Valencia' }));
    await user.click(within(despDialog).getByLabelText(/^producto/i));
    await user.click(await screen.findByRole('option', { name: /aceite 20w50/i }));
    fireEvent.change(within(despDialog).getByLabelText(/cantidad/i), { target: { value: '5' } });
    fireEvent.change(within(despDialog).getByLabelText(/observaciones/i), { target: { value: 'Envío Valencia' } });
    await user.click(within(despDialog).getByRole('button', { name: /confirmar despacho/i }));

    await waitFor(() =>
      expect(transferenciasTransitoService.despachar).toHaveBeenCalledWith(
        expect.objectContaining({ id_almacen_origen: 'alm-1', id_almacen_destino: 'alm-2' }),
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /^recibir$/i }));
    const recDialog = await screen.findByRole('dialog');
    const recQtyInput = within(recDialog).getByDisplayValue('5.0000');
    fireEvent.change(recQtyInput, { target: { value: '4.0000' } });
    fireEvent.change(within(recDialog).getByLabelText(/observaciones recepción/i), {
      target: { value: '1 unidad dañada' },
    });
    await user.click(within(recDialog).getByRole('button', { name: /confirmar recepción/i }));
    await waitFor(() => expect(transferenciasTransitoService.recibir).toHaveBeenCalledWith('tr-1', expect.any(Object)));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /^cancelar$/i }));
    await waitFor(() => expect(transferenciasTransitoService.cancelar).toHaveBeenCalledWith('tr-1'));
  }, 20000);

  it('ConteosInventarioPage crea conteo dual, escanea barcode, envía a aprobación y aplica ajustes', async () => {
    const conteoInit = {
      id_conteo: 'ct-1',
      id_empresa: 'emp-001',
      numero: 'CNT-001',
      id_almacen: 'alm-1',
      almacen_nombre: 'Almacén Central',
      ambito: 'FISCAL' as const,
      tipo_conteo: 'CICLICO' as const,
      estado: 'BORRADOR' as const,
      fecha_conteo: '2026-12-01',
      lineas: [],
    };
    const lineaScan = {
      id_linea_conteo: 'lc-1',
      id_empresa: 'emp-001',
      id_conteo: 'ct-1',
      id_producto: 'prod-1',
      producto_nombre: 'Aceite 20W50',
      cantidad_sistema: '10.0000',
      cantidad_contada: '9.0000',
      diferencia: '-1.0000',
      costo_unitario_referencia: '12.0000',
      valor_diferencia: '-12.0000',
      conteos_escaneados: 1,
    };
    vi.mocked(conteosInventarioService.listPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [conteoInit],
    });
    vi.mocked(conteosInventarioService.create).mockResolvedValue(conteoInit);
    vi.mocked(conteosInventarioService.escanear).mockResolvedValue(lineaScan);
    vi.mocked(conteosInventarioService.enviarAprobacion).mockResolvedValue({
      ...conteoInit,
      estado: 'PENDIENTE_APROBACION',
      lineas: [lineaScan],
    });
    vi.mocked(conteosInventarioService.aprobarAplicar).mockResolvedValue({
      conteo: { ...conteoInit, estado: 'APLICADO', lineas: [lineaScan] },
      ajustes_generados: 1,
      movimientos_ids: ['mov-1'],
    });

    vi.mocked(conteosInventarioService.anular).mockResolvedValue({ ...conteoInit, estado: 'ANULADO' });
    const user = userEvent.setup();
    wrapQuery(<ConteosInventarioPage />);

    expect(await screen.findByText('CNT-001')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /capturar \/ ver/i }));
    const anularDialog = await screen.findByRole('dialog');
    await user.click(within(anularDialog).getByRole('button', { name: /^anular$/i }));
    await waitFor(() => expect(conteosInventarioService.anular).toHaveBeenCalledWith('ct-1'));
    await user.click(within(anularDialog).getByRole('button', { name: /cerrar/i }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /nuevo conteo físico/i }));
    const createDialog = await screen.findByRole('dialog');
    await user.click(within(createDialog).getByLabelText(/almacén/i));
    await user.click(await screen.findByRole('option', { name: 'Almacén Central' }));
    fireEvent.change(within(createDialog).getByLabelText(/observaciones/i), {
      target: { value: 'Conteo diciembre' },
    });
    await user.click(within(createDialog).getByRole('button', { name: /crear conteo/i }));

    const captureDialog = await screen.findByRole('dialog');
    fireEvent.change(within(captureDialog).getByLabelText(/código de barras/i), { target: { value: 'SKU-1' } });
    fireEvent.change(within(captureDialog).getByLabelText(/cantidad/i), { target: { value: '9' } });
    await user.click(within(captureDialog).getByRole('button', { name: /registrar escaneo/i }));
    expect(await within(captureDialog).findByText('Aceite 20W50')).toBeInTheDocument();

    await user.click(within(captureDialog).getByRole('button', { name: /enviar a aprobación/i }));
    const applyBtn = await within(captureDialog).findByRole('button', { name: /aprobar y aplicar ajustes/i });
    await user.click(applyBtn);
    await waitFor(() => expect(conteosInventarioService.aprobarAplicar).toHaveBeenCalledWith('ct-1'));
  }, 20000);

  it('ExtractosPreconciliacionPage importa Excel VE y decide propuestas de conciliación', async () => {
    vi.mocked(bancosExtractosService.saldosConsolidados).mockResolvedValue({
      total_usd: '12500.00',
      total_ves: '650000.00',
      fechas_de_corte: ['2026-12-01'],
      cuentas_sin_tasa: [],
      cuentas: [
        {
          cuenta_id: 'cta-1',
          nombre_banco: 'Banesco',
          numero_cuenta: '0134-0001',
          moneda: 'VES',
          fecha_corte: '2026-12-01',
          saldo: '650000.00',
          tasa_usd_ves: '52.00',
          saldo_usd: '12500.00',
          saldo_ves: '650000.00',
          n_cortes: 1,
          cortes_sin_cuadrar: 0,
          alertas: [],
        },
      ],
      formatos_soportados: ['BANESCO', 'MERCANTIL'],
    });
    vi.mocked(bancosExtractosService.listarExtractos).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 'ex-1',
          id_empresa: 'emp-001',
          id_cuenta_bancaria: 'cta-1',
          formato_banco: 'BANESCO',
          nombre_archivo: 'banesco_dic.xlsx',
          sha256: 'abc',
          tamano_bytes: 2048,
          moneda: 'VES',
          fecha_desde: '2026-12-01',
          fecha_hasta: '2026-12-01',
          saldo_inicial: '1000.00',
          saldo_final: '2500.00',
          total_debitos: '0.00',
          total_creditos: '1500.00',
          total_lineas: 5,
          lineas_nuevas: 5,
          lineas_duplicadas: 0,
          cuadra: true,
          fecha_creacion: '2026-12-01T10:00:00Z',
        },
      ],
    });
    vi.mocked(bancosExtractosService.importarExtracto).mockResolvedValue({
      archivo: {
        id: 'ex-2',
        id_empresa: 'emp-001',
        id_cuenta_bancaria: 'cta-1',
        formato_banco: 'BANESCO',
        nombre_archivo: 'banesco.xlsx',
        sha256: 'def',
        tamano_bytes: 1024,
        moneda: 'VES',
        fecha_desde: null,
        fecha_hasta: null,
        saldo_inicial: null,
        saldo_final: '2500.00',
        total_debitos: '0.00',
        total_creditos: '500.00',
        total_lineas: 2,
        lineas_nuevas: 2,
        lineas_duplicadas: 0,
        cuadra: true,
        fecha_creacion: '2026-12-01T10:00:00Z',
      },
      ya_existia_archivo: false,
      lineas_nuevas: 2,
      lineas_duplicadas: 0,
      cuadra: true,
      saltos: [],
      avisos: [],
    });
    vi.mocked(bancosExtractosService.listarPropuestas).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 'prop-1',
          id_empresa: 'emp-001',
          id_movimiento_bancario: 'mov-1',
          cuenta_bancaria_id: 'cta-1',
          cuenta_nombre_banco: 'Banesco',
          cuenta_numero: '0134-0001',
          moneda: 'VES',
          movimiento_fecha: '2026-12-01',
          movimiento_tipo: 'CREDITO',
          movimiento_monto: '500.00',
          movimiento_referencia: 'REF-900',
          movimiento_descripcion: 'Pago cliente',
          tipo: 'PAGO_CLIENTE',
          regla: 'REFERENCIA_EXACTA',
          motivo: 'Coincidencia exacta',
          puntaje: '98.00',
          estado: 'PENDIENTE',
        },
      ],
    });
    vi.mocked(bancosExtractosService.generarPropuestas).mockResolvedValue({
      nuevas: 1,
      actualizadas: 0,
      ya_decididas: 0,
      total_evaluados: 1,
    });
    vi.mocked(bancosExtractosService.decidirPropuesta).mockResolvedValue({
      id: 'prop-1',
      id_empresa: 'emp-001',
      id_movimiento_bancario: 'mov-1',
      cuenta_bancaria_id: 'cta-1',
      cuenta_nombre_banco: 'Banesco',
      cuenta_numero: '0134-0001',
      moneda: 'VES',
      movimiento_fecha: '2026-12-01',
      movimiento_tipo: 'CREDITO',
      movimiento_monto: '500.00',
      movimiento_referencia: 'REF-900',
      movimiento_descripcion: 'Pago cliente',
      tipo: 'PAGO_CLIENTE',
      regla: 'REFERENCIA_EXACTA',
      motivo: 'Coincidencia exacta',
      puntaje: '98.00',
      estado: 'APROBADA',
    });

    const user = userEvent.setup();
    const { container } = wrapQuery(<ExtractosPreconciliacionPage />);

    expect(await screen.findByText('banesco_dic.xlsx')).toBeInTheDocument();
    await user.click(screen.getByLabelText(/cuenta bancaria/i));
    await user.click(await screen.findByRole('option', { name: /banesco — 0134-0001/i }));
    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;
    const f = new File(['abc'], 'banesco.xlsx');
    fireEvent.change(fileInput, { target: { files: [f] } });
    await user.click(screen.getByRole('button', { name: /importar extracto/i }));
    expect(await screen.findByText(/Archivo procesado \(BANESCO\): 2 líneas nuevas/i)).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: /pre-conciliación bancaria/i }));
    expect(await screen.findByText('REF-900')).toBeInTheDocument();
    await user.click(screen.getByLabelText(/cuenta bancaria/i));
    await user.click(await screen.findByRole('option', { name: /banesco — 0134-0001/i }));
    fireEvent.change(screen.getByLabelText(/^desde$/i), { target: { value: '2026-12-01' } });
    fireEvent.change(screen.getByLabelText(/^hasta$/i), { target: { value: '2026-12-31' } });
    await user.click(screen.getByRole('button', { name: /generar propuestas/i }));
    await waitFor(() => expect(bancosExtractosService.generarPropuestas).toHaveBeenCalled());

    await user.click(screen.getByRole('button', { name: /^aprobar$/i }));
    await user.click(screen.getByRole('button', { name: /^rechazar$/i }));
    const rechDialog = await screen.findByRole('dialog');
    fireEvent.change(within(rechDialog).getByLabelText(/motivo \/ comentario/i), {
      target: { value: 'Movimiento en revisión' },
    });
    await user.click(within(rechDialog).getByRole('button', { name: /confirmar rechazo/i }));
    await waitFor(() =>
      expect(bancosExtractosService.decidirPropuesta).toHaveBeenCalledWith(
        'prop-1',
        expect.objectContaining({ accion: 'RECHAZAR', comentario: 'Movimiento en revisión' }),
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /^corregir$/i }));
    const corrDialog = await screen.findByRole('dialog');
    fireEvent.change(within(corrDialog).getByLabelText(/código cuenta contable/i), { target: { value: '1.1.01' } });
    fireEvent.change(within(corrDialog).getByLabelText(/nombre \/ referencia de pago/i), {
      target: { value: 'PAG-100' },
    });
    fireEvent.change(within(corrDialog).getByLabelText(/comentario/i), { target: { value: 'Ajustado' } });
    await user.click(within(corrDialog).getByRole('button', { name: /guardar corrección/i }));
    await waitFor(() =>
      expect(bancosExtractosService.decidirPropuesta).toHaveBeenCalledWith(
        'prop-1',
        expect.objectContaining({ accion: 'CORREGIR', cuenta_contable_codigo: '1.1.01' }),
      ),
    );
  }, 20000);

  it('MigracionDatosPage pestaña Migrador 1-Click ejecuta dry-run CSV Saint, Odoo solo lectura y expone rutas/nav', async () => {
    vi.mocked(migrador1ClickService.getFormatos).mockResolvedValue({
      odoo_solo_lectura: true,
      odoo_metodos_permitidos: ['search_read', 'read', 'search_count', 'read_group', 'fields_get'],
      fuentes: [{ codigo: 'ODOO' }, { codigo: 'SAINT' }],
      entidades: ['plan_cuentas', 'contactos', 'productos', 'stock', 'cxc_cxp'],
      columnas_canonicas: { contactos: { nombre: ['nombre', 'descrip'], rif: ['rif', 'vat'] } },
    });
    vi.mocked(migrador1ClickService.preview).mockResolvedValue({
      empresa_id: 'emp-001',
      fuente: 'SAINT',
      entidad: 'contactos',
      dry_run: true,
      total_detectados: 1,
      validos: 1,
      invalidos: 1,
      muestra_normalizada: [{ nombre: 'Cliente Saint CA', rif: 'J-30111222-3' }],
      errores: [{ mensaje: 'Fila 2 sin RIF' }],
    });
    vi.mocked(migrador1ClickService.ejecutar).mockResolvedValue({
      id_proceso_migracion: 'proc-99',
      empresa_id: 'emp-001',
      fuente: 'ODOO',
      entidad: 'contactos',
      estado_proceso: 'COMPLETADO',
      total_detectados: 1,
      total_exitosos: 1,
      creados: 1,
      actualizados: 0,
      total_fallidos: 0,
      errores: [],
    });

    const user = userEvent.setup();
    wrapQuery(<MigracionDatosPage />);

    await user.click(await screen.findByRole('tab', { name: /migrador 1-click/i }));
    expect(await screen.findByText(/Odoo SOLO LECTURA/i)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/límite registros/i), { target: { value: '200' } });
    fireEvent.change(screen.getByLabelText(/contenido csv/i), {
      target: { value: 'nombre,rif\nCliente Saint CA,J-30111222-3' },
    });
    vi.mocked(migrador1ClickService.preview).mockRejectedValueOnce(new Error('CSV inválido'));
    await user.click(screen.getByRole('button', { name: /previsualizar \(dry-run\)/i }));
    const errMsg = await screen.findByText(/CSV inválido/i);
    await user.click(within(errMsg.closest('[role="alert"]') as HTMLElement).getByRole('button'));

    await user.click(screen.getByRole('button', { name: /previsualizar \(dry-run\)/i }));
    expect(await screen.findByText('Cliente Saint CA')).toBeInTheDocument();
    expect(screen.getByText('Fila 2 sin RIF')).toBeInTheDocument();

    await user.click(screen.getByLabelText(/fuente de origen/i));
    await user.click(await screen.findByRole('option', { name: /odoo \(solo lectura/i }));
    await user.click(await screen.findByLabelText(/conector odoo/i));
    await user.click(await screen.findByRole('option', { name: /odoo lubrikca readonly/i }));
    await user.click(screen.getByRole('button', { name: /ejecutar migración 1-click/i }));

    expect(await screen.findByText(/Proceso proc-99: COMPLETADO — Creados: 1/i)).toBeInTheDocument();

    const nav = buildNavigation('emp-001');
    const comprasPaths = nav.find((s) => s.id === 'compras')?.items?.map((i) => i.path) ?? [];
    const invPaths = nav.find((s) => s.id === 'inventario')?.items?.map((i) => i.path) ?? [];
    const tesPaths = nav.find((s) => s.id === 'tesoreria')?.items?.map((i) => i.path) ?? [];
    expect(comprasPaths).toContain('/compras/costos-destino');
    expect(invPaths).toContain('/inventario/transferencias-transito');
    expect(invPaths).toContain('/inventario/conteos');
    expect(tesPaths).toContain('/tesoreria/extractos-preconciliacion');
  }, 20000);
});
