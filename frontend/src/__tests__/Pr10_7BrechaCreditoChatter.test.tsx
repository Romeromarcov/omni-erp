import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, cleanup, within, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { FeedbackProvider } from '../contexts/FeedbackContext';

vi.mock('../utils/empresa', () => ({
  getEmpresaId: () => 'emp-001',
}));

vi.mock('../contexts/AuthContext', () => ({
  useAuth: () => ({
    user: { empresas: [{ id_empresa: 'emp-001' }] },
    token: 'test-token',
  }),
}));

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    del: vi.fn(),
  };
});

vi.mock('../services/productosService', () => ({
  fetchProductos: vi.fn().mockResolvedValue([
    { id_producto: 'prod-1', sku: 'SKU-1', nombre_producto: 'Lubricante 20W50' },
  ]),
}));

vi.mock('../services/reglasPrecioService', () => ({
  reglasPrecioService: {
    listPaginated: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    delete: vi.fn(),
    cotizar: vi.fn(),
  },
}));

vi.mock('../services/chatterService', () => ({
  chatterService: {
    list: vi.fn(),
    crearMensaje: vi.fn(),
    enviarWhatsApp: vi.fn(),
  },
}));

vi.mock('../services/clientesService', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/clientesService')>();
  return {
    ...actual,
    clientesService: {
      getAll: vi.fn(),
      create: vi.fn(),
      update: vi.fn(),
      remove: vi.fn(),
      creditoDisponible: vi.fn(),
      historialVentas: vi.fn().mockResolvedValue({ pedidos: [] }),
    },
    contactosClienteService: {
      getByCliente: vi.fn().mockResolvedValue([]),
      create: vi.fn(),
      update: vi.fn(),
      remove: vi.fn(),
    },
    direccionesClienteService: {
      getByCliente: vi.fn().mockResolvedValue([]),
      create: vi.fn(),
      update: vi.fn(),
      remove: vi.fn(),
    },
  };
});

vi.mock('../services/almacenesService', () => ({
  almacenesService: {
    getAll: vi.fn().mockResolvedValue([
      { id_almacen: 'alm-1', nombre_almacen: 'Almacén Principal', id_empresa: 'emp-001' },
    ]),
  },
}));

vi.mock('../services/pagosService', () => ({
  pagosService: {
    getPagosPedido: vi.fn().mockResolvedValue([]),
  },
}));

vi.mock('../services/monedas', () => ({
  fetchMonedas: vi.fn().mockResolvedValue([
    { id_moneda: 'mon-usd', codigo_iso: 'USD', nombre: 'Dólar' },
    { id_moneda: 'mon-ves', codigo_iso: 'VES', nombre: 'Bolívar' },
  ]),
}));

vi.mock('../services/ventas', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/ventas')>();
  return {
    ...actual,
    pedidoService: {
      confirmar: vi.fn(),
      evaluarCredito: vi.fn(),
    },
  };
});

import { get } from '../services/api';
import { reglasPrecioService } from '../services/reglasPrecioService';
import { chatterService } from '../services/chatterService';
import { clientesService } from '../services/clientesService';
import { pedidoService } from '../services/ventas';
import { buildNavigation } from '../config/navigation';
import { resolverMetaTasaVE } from '../utils/tasasVE';
import ReglasPrecioDinamicoPage from '../pages/Ventas/ReglasPrecioDinamicoPage';
import ClientesPage from '../pages/CRM/ClientesPage';
import PedidoDetailPage from '../pages/Ventas/Pedidos/PedidoDetailPage';
import ChatterDocumentoPanel from '../components/ui/ChatterDocumentoPanel';
import TasaCambioListPage from '../pages/Finanzas/TasasCambio/TasaCambioListPage';

function wrapQuery(ui: React.ReactElement, route = '/') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <FeedbackProvider>
        <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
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

describe('PR-10.7 — Brecha cambiaria, Mora en Crédito, Chatter y Etiquetas Tasas VE', () => {
  it('ReglasPrecioDinamicoPage lista reglas, crea regla brecha y simula cotización trimonetaria', async () => {
    vi.mocked(reglasPrecioService.listPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id_regla: 'r-1',
          id_empresa: 'emp-001',
          nombre: 'Brecha Paralela VES',
          codigo: 'BRECHA-VES',
          tipo_factor: 'BRECHA_CAMBIARIA',
          tipo_factor_display: 'Brecha Cambiaria',
          clave_condicion: 'VES',
          cantidad_minima: '0.0000',
          modo_calculo: 'BRECHA_TASA',
          modo_calculo_display: 'Brecha Automática',
          valor_factor: '1.000000',
          codigo_tipo_tasa_referencia: 'PARALELA',
          prioridad: 10,
          acumulable: true,
          activo: true,
          fecha_creacion: '2026-12-01T10:00:00Z',
        },
      ],
    });
    vi.mocked(reglasPrecioService.create).mockResolvedValue({
      id_regla: 'r-2',
      id_empresa: 'emp-001',
      nombre: 'Descuento Divisa',
      codigo: 'DESC-USD',
      tipo_factor: 'MONEDA_PAGO',
      clave_condicion: 'USD',
      cantidad_minima: '0.0000',
      modo_calculo: 'PORCENTAJE',
      valor_factor: '-5.000000',
      codigo_tipo_tasa_referencia: '',
      prioridad: 5,
      acumulable: true,
      activo: true,
      fecha_creacion: '2026-12-01T10:00:00Z',
    });
    vi.mocked(reglasPrecioService.cotizar).mockResolvedValue({
      producto_id: 'prod-1',
      cantidad: '2.0000',
      moneda_pago: 'VES',
      zona: 'CARABOBO',
      segmento: '',
      precio_base: '10.0000',
      precio_final: '12.5000',
      total_linea: '25.0000',
      precio_minimo_aplicado: false,
      descuento_recargo_pct: '25.00',
      brecha_cambiaria_pct: '25.00',
      reglas_aplicadas: [{ codigo: 'BRECHA-VES', nombre: 'Brecha Paralela VES' }],
      equivalencias: {
        moneda_base_iso: 'USD',
        monto_base: '25.00',
        moneda_pais_iso: 'VES',
        monto_pais_fiscal: '1250.00',
        moneda_referencia_iso: 'USDT',
        monto_referencia: '26.00',
      },
    });

    const user = userEvent.setup();
    wrapQuery(<ReglasPrecioDinamicoPage />);

    expect(await screen.findByText('BRECHA-VES')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/buscar código, nombre o condición/i), {
      target: { value: 'BRECHA' },
    });
    fireEvent.change(screen.getByLabelText(/buscar código, nombre o condición/i), {
      target: { value: '' },
    });

    await user.click(screen.getByRole('button', { name: /nueva regla de precio/i }));
    let dialog = await screen.findByRole('dialog');
    await user.click(within(dialog).getByRole('button', { name: /^cancelar$/i }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /nueva regla de precio/i }));
    dialog = await screen.findByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText(/^código\s*\*?$/i), { target: { value: 'DESC-USD' } });
    fireEvent.change(within(dialog).getByLabelText(/^nombre/i), { target: { value: 'Descuento Divisa' } });
    fireEvent.change(within(dialog).getByLabelText(/clave condición/i), { target: { value: 'USD' } });
    fireEvent.change(within(dialog).getByLabelText(/valor factor/i), { target: { value: '-5.00' } });
    fireEvent.change(within(dialog).getByLabelText(/código tasa referencia/i), { target: { value: 'PARALELA' } });
    fireEvent.change(within(dialog).getByLabelText(/cantidad mínima/i), { target: { value: '2' } });
    fireEvent.change(within(dialog).getByLabelText(/^prioridad$/i), { target: { value: '5' } });
    fireEvent.change(within(dialog).getByLabelText(/vigente desde/i), { target: { value: '2026-12-01' } });
    fireEvent.change(within(dialog).getByLabelText(/vigente hasta/i), { target: { value: '2026-12-31' } });
    await user.click(within(dialog).getByLabelText(/acumulable/i));
    await user.click(within(dialog).getByLabelText(/regla activa/i));
    await user.click(within(dialog).getByLabelText(/regla activa/i));
    await user.click(within(dialog).getByRole('button', { name: /guardar regla/i }));

    await waitFor(() =>
      expect(reglasPrecioService.create).toHaveBeenCalledWith(
        expect.objectContaining({ codigo: 'DESC-USD', nombre: 'Descuento Divisa' }),
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('tab', { name: /simulador brecha cambiaria/i }));
    await user.click(await screen.findByLabelText(/producto/i));
    await user.click(await screen.findByRole('option', { name: /lubricante 20w50/i }));
    fireEvent.change(screen.getByLabelText(/^cantidad$/i), { target: { value: '2' } });
    fireEvent.change(screen.getByLabelText(/tasa referencia/i), { target: { value: 'PARALELA' } });
    fireEvent.change(screen.getByLabelText(/zona \/ ruta/i), { target: { value: 'CARABOBO' } });
    fireEvent.change(screen.getByLabelText(/segmento \/ canal/i), { target: { value: 'MAYOR' } });
    fireEvent.change(screen.getByLabelText(/fecha de vigencia/i), { target: { value: '2026-12-01' } });

    vi.mocked(reglasPrecioService.cotizar).mockRejectedValueOnce(new Error('Sin tasa vigente'));
    await user.click(screen.getByRole('button', { name: /simular cotización/i }));
    expect(await screen.findByText(/Sin tasa vigente/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /simular cotización/i }));

    expect((await screen.findAllByText(/25[.,]00%/)).length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText(/1\.250,00|1,250\.00/)).toBeInTheDocument();
    expect(screen.getByText(/BRECHA-VES · Brecha Paralela VES/)).toBeInTheDocument();
  }, 20000);

  it('ClientesPage configura bloquear_por_mora y dias_gracia_mora y muestra bloqueo en drawer', async () => {
    const clienteMora = {
      id_cliente: 'cli-m1',
      razon_social: 'Distribuidora Morosa C.A.',
      rif: 'J-30111222-0',
      tipo_cliente: 'CREDITO' as const,
      limite_credito: '1000.00',
      dias_credito: 30,
      bloquear_por_mora: true,
      dias_gracia_mora: 5,
      id_empresa: 'emp-001',
      activo: true,
    };
    vi.mocked(clientesService.getAll).mockResolvedValue([clienteMora]);
    vi.mocked(clientesService.create).mockResolvedValue(clienteMora);
    vi.mocked(clientesService.creditoDisponible).mockResolvedValue({
      cliente_id: 'cli-m1',
      limite_credito: '1000.00',
      saldo_pendiente: '600.00',
      credito_disponible: '400.00',
      monto_vencido: '350.00',
      cxc_vencidas: 1,
      dias_mora_max: 18,
      dias_gracia_mora: 5,
      bloqueado: true,
      bloqueado_por_mora: true,
      motivo_bloqueo: 'Cliente con 1 factura(s) vencida(s) por 18 días.',
    });

    const user = userEvent.setup();
    wrapQuery(<ClientesPage />);

    expect(await screen.findByText('Distribuidora Morosa C.A.')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /detalle/i }));
    expect(await screen.findByText(/Cliente con 1 factura\(s\) vencida\(s\) por 18 días\./)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /cerrar detalle/i }));

    await user.click(screen.getByRole('button', { name: /nuevo cliente/i }));
    const dialog = await screen.findByRole('dialog');
    await user.type(within(dialog).getByLabelText(/razón social/i), 'Cliente Crédito Nuevo');
    await user.type(within(dialog).getByLabelText(/rif/i), 'J-40999888-1');
    await user.click(within(dialog).getByLabelText(/tipo de cliente/i));
    await user.click(await screen.findByRole('option', { name: 'Crédito' }));

    const graciaInput = await within(dialog).findByLabelText(/días de gracia mora/i);
    await user.clear(graciaInput);
    await user.type(graciaInput, '5');
    await user.click(within(dialog).getByLabelText(/bloquear por mora/i));
    await user.click(within(dialog).getByRole('button', { name: /^guardar$/i }));

    await waitFor(() =>
      expect(clientesService.create).toHaveBeenCalledWith(
        expect.objectContaining({
          tipo_cliente: 'CREDITO',
          bloquear_por_mora: true,
          dias_gracia_mora: 5,
        }),
      ),
    );
  }, 20000);

  it('PedidoDetailPage evalúa crédito/mora en diálogo confirmar y envía validar_credito', async () => {
    vi.mocked(get).mockResolvedValue({
      id_pedido: 'ped-c1',
      numero_pedido: 'P-900',
      fecha_pedido: '2026-12-01',
      estado: 'PENDIENTE',
      id_empresa: { id_empresa: 'emp-001', nombre: 'Empresa A' },
      id_cliente: { nombre: 'Cliente Crédito' },
      detalles: [],
    });
    vi.mocked(chatterService.list).mockResolvedValue([]);
    vi.mocked(pedidoService.evaluarCredito).mockResolvedValue({
      pedido_id: 'ped-c1',
      cliente_id: 'cli-1',
      monto_pedido: '500.00',
      saldo_pendiente: '200.00',
      monto_vencido: '100.00',
      cxc_vencidas: 1,
      dias_mora_max: 12,
      limite_credito: '1000.00',
      credito_disponible: '800.00',
      bloqueado_por_mora: true,
      excede_limite: false,
      bloqueado: true,
      motivo_bloqueo: 'Cliente en mora: 12 días vencidos.',
    });
    vi.mocked(pedidoService.confirmar).mockResolvedValue({
      pedido_id: 'ped-c1',
      numero_pedido: 'P-900',
      estado: 'APROBADO',
      reservas_creadas: 1,
      cxc_generada: true,
      cxc_id: 'cxc-1',
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const user = userEvent.setup();
    render(
      <QueryClientProvider client={qc}>
        <FeedbackProvider>
          <MemoryRouter initialEntries={['/ventas/pedidos/ped-c1']}>
            <Routes>
              <Route path="/ventas/pedidos/:id_pedido" element={<PedidoDetailPage />} />
            </Routes>
          </MemoryRouter>
        </FeedbackProvider>
      </QueryClientProvider>,
    );

    await user.click(await screen.findByRole('button', { name: /confirmar pedido/i }));
    const dialog = await screen.findByRole('dialog');
    expect(await within(dialog).findByText(/Cliente en mora: 12 días vencidos\./)).toBeInTheDocument();

    await user.click(within(dialog).getByLabelText(/almacén de despacho/i));
    await user.click(await screen.findByRole('option', { name: 'Almacén Principal' }));
    await user.click(within(dialog).getByLabelText(/validar crédito y mora/i));
    await user.click(within(dialog).getByRole('button', { name: /^confirmar$/i }));

    await waitFor(() =>
      expect(pedidoService.confirmar).toHaveBeenCalledWith('ped-c1', 'alm-1', { validar_credito: true }),
    );
  }, 20000);

  it('ChatterDocumentoPanel publica nota interna, envía WhatsApp y registra Email con mailto seguro', async () => {
    vi.mocked(chatterService.list).mockResolvedValue([
      {
        id_mensaje: 'msg-0',
        id_empresa: 'emp-001',
        tipo_documento: 'COTIZACION',
        documento_id: 'cot-1',
        autor_username: 'vendedor1',
        canal: 'IN_APP',
        es_nota_interna: true,
        destinatario_telefono: '',
        cuerpo: 'Cliente solicitó descuento por volumen',
        estado_envio: 'REGISTRADO',
        fecha_creacion: '2026-12-01T10:00:00Z',
      },
    ]);
    vi.mocked(chatterService.crearMensaje).mockResolvedValue({
      id_mensaje: 'msg-new',
      id_empresa: 'emp-001',
      tipo_documento: 'COTIZACION',
      documento_id: 'cot-1',
      canal: 'IN_APP',
      es_nota_interna: true,
      destinatario_telefono: '',
      cuerpo: 'Seguimiento OK',
      estado_envio: 'REGISTRADO',
      fecha_creacion: '2026-12-01T11:00:00Z',
    });
    vi.mocked(chatterService.enviarWhatsApp).mockResolvedValue({
      id_mensaje: 'msg-wa',
      id_empresa: 'emp-001',
      tipo_documento: 'COTIZACION',
      documento_id: 'cot-1',
      canal: 'WHATSAPP',
      es_nota_interna: false,
      destinatario_telefono: '+584141234567',
      cuerpo: 'Hola desde ERP',
      estado_envio: 'SIMULADO',
      fecha_creacion: '2026-12-01T11:05:00Z',
    });

    const user = userEvent.setup();
    wrapQuery(
      <ChatterDocumentoPanel
        tipoDocumento="COTIZACION"
        documentoId="cot-1"
        empresaId="emp-001"
        telefonoDefault="+584141234567"
        emailDefault="compras@cliente.com"
        referenciaDocumento="COT-001"
      />,
    );

    expect(await screen.findByText('Cliente solicitó descuento por volumen')).toBeInTheDocument();

    await user.type(screen.getByLabelText(/escribe una nota interna/i), 'Seguimiento OK');
    await user.click(screen.getByRole('button', { name: /publicar nota/i }));
    await waitFor(() =>
      expect(chatterService.crearMensaje).toHaveBeenCalledWith(
        expect.objectContaining({ canal: 'IN_APP', es_nota_interna: true, cuerpo: 'Seguimiento OK' }),
      ),
    );

    await user.click(screen.getByRole('tab', { name: /^whatsapp$/i }));
    fireEvent.change(screen.getByLabelText(/teléfono whatsapp/i), { target: { value: '+584141234567' } });
    await user.click(screen.getByLabelText(/plantilla whatsapp/i));
    await user.click(await screen.findByRole('option', { name: /seguimiento de cotización/i }));
    fireEvent.change(screen.getByLabelText(/mensaje whatsapp/i), { target: { value: 'Hola desde ERP' } });

    vi.mocked(chatterService.enviarWhatsApp).mockRejectedValueOnce(new Error('Fallo temporal WA'));
    await user.click(screen.getByRole('button', { name: /enviar whatsapp/i }));
    const errMsg = await screen.findByText(/Fallo temporal WA/i);
    const errAlert = errMsg.closest('[role="alert"]') as HTMLElement;
    await user.click(within(errAlert).getByRole('button'));

    await user.click(screen.getByRole('button', { name: /enviar whatsapp/i }));
    await waitFor(() =>
      expect(chatterService.enviarWhatsApp).toHaveBeenCalledWith(
        expect.objectContaining({ telefono: '+584141234567', plantilla: 'cotizacion', cuerpo: 'Hola desde ERP' }),
      ),
    );

    await user.click(screen.getByRole('tab', { name: /^email$/i }));
    fireEvent.change(screen.getByLabelText(/correo destinatario/i), { target: { value: 'ventas@cliente.com' } });
    fireEvent.change(screen.getByLabelText(/^asunto$/i), { target: { value: 'Seguimiento COT-001' } });
    fireEvent.change(screen.getByLabelText(/cuerpo del correo/i), { target: { value: 'Adjunto detalle.' } });
    const mailtoBtn = screen.getByRole('link', { name: /abrir cliente email/i });
    expect(mailtoBtn).toHaveAttribute('href', expect.stringContaining('mailto:ventas%40cliente.com'));
    await user.click(screen.getByRole('button', { name: /registrar email/i }));
    await waitFor(() =>
      expect(chatterService.crearMensaje).toHaveBeenCalledWith(
        expect.objectContaining({
          canal: 'EMAIL',
          es_nota_interna: false,
          cuerpo: expect.stringContaining('Asunto: Seguimiento COT-001'),
        }),
      ),
    );
  }, 20000);

  it('ReglasPrecioDinamicoPage permite editar y eliminar reglas existentes', async () => {
    const reglaBase = {
      id_regla: 'reg-1',
      id_empresa: 'emp-001',
      codigo: 'BRECHA-VES',
      nombre: 'Brecha Paralela VES',
      tipo_factor: 'BRECHA_CAMBIARIA' as const,
      clave_condicion: 'VES',
      cantidad_minima: '1.0000',
      modo_calculo: 'MULTIPLICADOR' as const,
      valor_factor: '1.250000',
      codigo_tipo_tasa_referencia: 'PARALELA',
      prioridad: 10,
      acumulable: true,
      activo: true,
      fecha_creacion: '2026-12-01T00:00:00Z',
    };
    vi.mocked(reglasPrecioService.listPaginated).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [reglaBase],
    });
    vi.mocked(reglasPrecioService.update).mockResolvedValue({
      ...reglaBase,
      nombre: 'Brecha Actualizada',
    });
    vi.mocked(reglasPrecioService.delete).mockResolvedValue(undefined);

    const user = userEvent.setup();
    wrapQuery(<ReglasPrecioDinamicoPage />);

    expect(await screen.findByText('BRECHA-VES')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^editar$/i }));
    const editDialog = await screen.findByRole('dialog');
    const nombreInput = within(editDialog).getByLabelText(/^nombre/i);
    fireEvent.change(nombreInput, { target: { value: 'Brecha Actualizada' } });
    await user.click(within(editDialog).getByRole('button', { name: /guardar regla/i }));
    await waitFor(() =>
      expect(reglasPrecioService.update).toHaveBeenCalledWith(
        'reg-1',
        expect.objectContaining({ nombre: 'Brecha Actualizada' }),
      ),
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /^eliminar$/i }));
    let delDialog = await screen.findByRole('dialog');
    await user.click(within(delDialog).getByRole('button', { name: /^cancelar$/i }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    vi.mocked(reglasPrecioService.delete).mockRejectedValueOnce(new Error('Error borrando regla'));
    await user.click(screen.getByRole('button', { name: /^eliminar$/i }));
    delDialog = await screen.findByRole('dialog');
    await user.click(within(delDialog).getByRole('button', { name: /confirmar eliminación/i }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    const bannerMsg = await screen.findByText(/Error borrando regla/i);
    const bannerAlert = bannerMsg.closest('[role="alert"]') as HTMLElement;
    await user.click(within(bannerAlert).getByRole('button'));

    await user.click(screen.getByRole('button', { name: /^eliminar$/i }));
    delDialog = await screen.findByRole('dialog');
    await user.click(within(delDialog).getByRole('button', { name: /confirmar eliminación/i }));
    await waitFor(() => expect(reglasPrecioService.delete).toHaveBeenCalledWith('reg-1'));
  }, 20000);

  it('resolverMetaTasaVE cubre tasas conocidas, personalizadas y sin clasificar', () => {
    expect(resolverMetaTasaVE('OFICIAL_BCV', 'BCV Alt')).toEqual({
      label: 'Tasa Oficial BCV (Fiscal)',
      color: 'success',
      esFiscal: true,
    });
    expect(resolverMetaTasaVE('PROMEDIO_MERCADO', 'Monitor')).toEqual({
      label: 'Monitor (PROMEDIO_MERCADO)',
      color: 'warning',
      esFiscal: false,
    });
    expect(resolverMetaTasaVE('CUSTOM', 'Acuerdo')).toEqual({
      label: 'Acuerdo (CUSTOM)',
      color: 'secondary',
      esFiscal: false,
    });
    expect(resolverMetaTasaVE(null, null)).toEqual({
      label: 'Tasa sin clasificar',
      color: 'default',
      esFiscal: false,
    });
  });

  it('TasaCambioListPage renderiza etiquetas explícitas VE y navegación expone Precios Dinámicos', async () => {
    vi.mocked(get).mockImplementation((url: string) => {
      if (url.includes('tasa-oficial-bcv')) {
        return Promise.resolve({ fecha_tasa: '2026-12-01', valor_tasa: '52.1000' });
      }
      if (url.includes('monedas')) {
        return Promise.resolve({
          count: 2,
          results: [
            { id_moneda: 'mon-usd', nombre: 'Dólar', codigo_iso: 'USD' },
            { id_moneda: 'mon-ves', nombre: 'Bolívar', codigo_iso: 'VES' },
          ],
        });
      }
      return Promise.resolve({
        count: 25,
        results: [
          {
            id_tasa_cambio: 'tc-1',
            fecha_tasa: '2026-12-01',
            id_moneda_origen: 'mon-usd',
            id_moneda_destino: 'mon-ves',
            tipo_tasa: 'OFICIAL_BCV',
            tipo_tasa_codigo: 'OFICIAL_BCV',
            valor_tasa: '52.1000',
          },
          {
            id_tasa_cambio: 'tc-2',
            fecha_tasa: '2026-12-01',
            id_moneda_origen: 'mon-usd',
            id_moneda_destino: 'mon-ves',
            tipo_tasa: 'PROMEDIO_MERCADO',
            tipo_tasa_codigo: 'PROMEDIO_MERCADO',
            valor_tasa: '64.0000',
          },
          {
            id_tasa_cambio: 'tc-3',
            fecha_tasa: '2026-12-01',
            id_moneda_origen: 'mon-usd',
            id_moneda_destino: 'mon-ves',
            tipo_tasa: 'PERSONALIZADA',
            tipo_tasa_codigo: 'USDT',
            tipo_tasa_nombre: 'Tasa USDT',
            valor_tasa: '65.5000',
          },
        ],
      });
    });

    const user = userEvent.setup();
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const { container } = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={['/empresas/emp-001/tasas-cambio']}>
          <Routes>
            <Route path="/empresas/:id_empresa/tasas-cambio" element={<TasaCambioListPage />} />
            <Route path="/empresas/:id_empresa/tasas-cambio/new" element={<div>Nueva Tasa</div>} />
            <Route path="/tasas-cambio/:id" element={<div>Detalle Tasa</div>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect((await screen.findAllByText('Tasa Oficial BCV (Fiscal)')).length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText('Tasa Mercado / Paralela (Ref.)')).toBeInTheDocument();
    expect(screen.getByText('Tasa USDT (USDT)')).toBeInTheDocument();

    const selects = container.querySelectorAll('select');
    if (selects[0]) fireEvent.change(selects[0], { target: { value: 'mon-usd' } });
    if (selects[1]) fireEvent.change(selects[1], { target: { value: 'mon-ves' } });
    const dateInput = container.querySelector('input[type="date"]');
    if (dateInput) fireEvent.change(dateInput, { target: { value: '2026-12-01' } });
    await user.click(screen.getByRole('button', { name: /^limpiar$/i }));
    await user.click(screen.getByRole('button', { name: /^siguiente$/i }));
    await user.click(screen.getByRole('button', { name: /^anterior$/i }));
    if (selects[2]) fireEvent.change(selects[2], { target: { value: '20' } });

    const verBtns = await screen.findAllByRole('button', { name: /ver \/ editar/i });
    await user.click(verBtns[0]);
    expect(await screen.findByText('Detalle Tasa')).toBeInTheDocument();

    const ventasPaths = buildNavigation('emp-001').find((s) => s.id === 'ventas')?.items?.map((i) => i.path) ?? [];
    expect(ventasPaths).toContain('/ventas/reglas-precio-dinamico');
  }, 20000);

  it('TasaCambioListPage navega a nueva tasa de cambio', async () => {
    vi.mocked(get).mockResolvedValue({ count: 0, results: [] });
    const user = userEvent.setup();
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={['/empresas/emp-001/tasas-cambio']}>
          <Routes>
            <Route path="/empresas/:id_empresa/tasas-cambio" element={<TasaCambioListPage />} />
            <Route path="/empresas/:id_empresa/tasas-cambio/new" element={<div>Nueva Tasa</div>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );
    await user.click(await screen.findByRole('button', { name: /nueva tasa de cambio/i }));
    expect(await screen.findByText('Nueva Tasa')).toBeInTheDocument();
  });
});
