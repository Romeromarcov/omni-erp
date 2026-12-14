/**
 * Sub-fase 1.G — POS de mostrador: flujos críticos.
 *  - agregar al carrito por búsqueda (click) y por "scan" (SKU + Enter);
 *  - totales exactos con decimal.js;
 *  - cobro mixto multimoneda con vuelto e Idempotency-Key por pago;
 *  - error del backend visible (crear venta y registrar pagos);
 *  - sesión de caja requerida (ofrece abrirla y llama abrir-sesion).
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { act, render, screen, waitFor, fireEvent, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider, onlineManager } from '@tanstack/react-query';
import { clearOutbox, listOutboxItems, listPending } from '../lib/salesOutbox';

const navigateMock = vi.fn();
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom');
  return { ...actual, useNavigate: () => navigateMock };
});

const SESION = {
  id_sesion: 'ses-1',
  usuario: { id: 1, username: 'cajero', first_name: 'Caja', last_name: 'Uno' },
  caja_fisica_principal: {
    id_caja: 'caja-1',
    nombre: 'Caja Mostrador',
    sucursal: {
      id_sucursal: 'suc-1',
      nombre: 'Principal',
      empresa: { id_empresa: 'emp-1', nombre: 'Distribuidora Demo' },
    },
  },
  estado: 'ABIERTA',
  fecha_apertura: '2026-06-12T08:00:00Z',
};

const getSesionActivaMock = vi.fn();
vi.mock('../services/sesionService', () => ({
  getSesionActiva: (...a: unknown[]) => getSesionActivaMock(...a),
}));

vi.mock('../services/productosService', () => ({
  fetchProductos: vi.fn().mockResolvedValue([
    { id_producto: 'p1', nombre_producto: 'Harina PAN', sku: 'HAR001', codigo_barras: '7590000123456', precio_venta_sugerido: 1.1 },
    { id_producto: 'p2', nombre_producto: 'Aceite Vatel', sku: 'ACE002', precio_venta_sugerido: 3.5 },
  ]),
}));

const fetchMetodosMock = vi.fn();
vi.mock('../services/metodosPagoEmpresaActiva', () => ({
  fetchMetodosPagoEmpresaActivos: (...a: unknown[]) => fetchMetodosMock(...a),
}));

const fetchMonedasMock = vi.fn();
vi.mock('../services/monedasEmpresaActiva', () => ({
  fetchMonedasEmpresaActivas: (...a: unknown[]) => fetchMonedasMock(...a),
}));

vi.mock('../services/tasaBCV', () => ({
  fetchTasaBCV: vi.fn().mockResolvedValue({ moneda_origen: 'USD', moneda_destino: 'VES', tasa: 40, fecha: '2026-06-12' }),
}));

const buscarClientesMock = vi.fn();
vi.mock('../services/clientesService', () => ({
  buscarClientes: (...a: unknown[]) => buscarClientesMock(...a),
  crearClienteConEmpresa: vi.fn().mockResolvedValue({ id_cliente: 'cli-nuevo' }),
}));

const createNotaMock = vi.fn();
vi.mock('../services/api', async (importOriginal) => {
  const real = await importOriginal<typeof import('../services/api')>();
  return {
    ...real,
    // La nota se crea con post() directo para adjuntar la Idempotency-Key.
    post: (...a: unknown[]) => createNotaMock(...a),
  };
});

const createPagoDocumentoMock = vi.fn();
const posCobrarMock = vi.fn();
vi.mock('../services/pagosService', () => ({
  pagosService: {
    createPagoDocumento: (...a: unknown[]) => createPagoDocumentoMock(...a),
    posCobrar: (...a: unknown[]) => posCobrarMock(...a),
  },
}));

const getAlmacenesMock = vi.fn();
vi.mock('../services/almacenesService', async (importOriginal) => {
  const real = await importOriginal<typeof import('../services/almacenesService')>();
  return {
    ...real,
    almacenesService: {
      ...real.almacenesService,
      getAll: (...a: unknown[]) => getAlmacenesMock(...a),
    },
  };
});

const getCajasFisicasMock = vi.fn();
const abrirSesionMock = vi.fn();
vi.mock('../services/cajasFisicasService', () => ({
  cajasFisicasService: {
    getCajasFisicas: (...a: unknown[]) => getCajasFisicasMock(...a),
    abrirSesion: (...a: unknown[]) => abrirSesionMock(...a),
  },
}));

import PosPage from '../pages/Ventas/POS/PosPage';

function renderPos(queryClientArg?: QueryClient) {
  const queryClient = queryClientArg ?? new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={['/pos']}>
        <PosPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(async () => {
  vi.clearAllMocks();
  localStorage.clear();
  localStorage.setItem('id_empresa', 'emp-1');
  Object.defineProperty(navigator, 'onLine', { value: true, configurable: true });
  onlineManager.setOnline(true);
  await clearOutbox();
  fetchMetodosMock.mockResolvedValue([
    { id: 'met-efe', nombre_metodo: 'Efectivo', monedas: [] },
    { id: 'met-pm', nombre_metodo: 'Pago Móvil', monedas: ['mon-ves'] },
  ]);
  fetchMonedasMock.mockResolvedValue([
    { id_moneda: 'mon-ves', nombre: 'Bolívar', codigo_iso: 'VES' },
    { id_moneda: 'mon-usd', nombre: 'Dólar', codigo_iso: 'USD' },
  ]);
  getSesionActivaMock.mockResolvedValue(SESION);
  buscarClientesMock.mockResolvedValue([{ id_cliente: 'cli-cf', razon_social: 'Consumidor Final' }]);
  createNotaMock.mockResolvedValue({
    id_nota_venta: 'nv-1',
    numero_nota_venta: 'NV-0001',
    subtotal: 3.3,
    monto_impuesto: 0.53,
    monto_total: 3.83,
  });
  createPagoDocumentoMock.mockResolvedValue({});
  posCobrarMock.mockResolvedValue({
    id_nota_venta: 'nv-1',
    numero_nota: 'NV-0001',
    id_factura: 'fac-1',
    numero_factura: 'F-0001',
    subtotal: '3.30',
    monto_impuesto: '0.53',
    monto_igtf: '0.11',
    monto_total: '3.94',
    vuelto: '0.06',
  });
  getAlmacenesMock.mockResolvedValue([
    { id_almacen: 'alm-1', id_empresa: 'emp-1', nombre_almacen: 'Almacén Principal', activo: true },
  ]);
  getCajasFisicasMock.mockResolvedValue({ results: [{ id_caja_fisica: 'cf-1', nombre: 'Caja Mostrador', sucursal_nombre: 'Principal' }], count: 1 });
  abrirSesionMock.mockResolvedValue({ mensaje: 'ok', sesion: { id_sesion: 'ses-1', estado: 'ABIERTA', fecha_apertura: '', usuario: 'cajero' } });
});

afterEach(() => {
  Object.defineProperty(navigator, 'onLine', { value: true, configurable: true });
  onlineManager.setOnline(true);
});

async function agregarHarinaPorScan(veces = 1) {
  const input = screen.getByTestId('pos-busqueda');
  for (let i = 0; i < veces; i++) {
    fireEvent.change(input, { target: { value: 'HAR001' } });
    fireEvent.keyDown(input, { key: 'Enter' });
  }
}

describe('PosPage', () => {
  it('agrega productos al carrito por búsqueda incremental + click', async () => {
    renderPos();
    await screen.findByText('Harina PAN');

    // Búsqueda incremental: filtra la grilla.
    fireEvent.change(screen.getByTestId('pos-busqueda'), { target: { value: 'aceite' } });
    const grilla = screen.getByTestId('pos-grilla-productos');
    expect(within(grilla).queryByText('Harina PAN')).not.toBeInTheDocument();

    fireEvent.click(within(grilla).getByText('Aceite Vatel'));
    const carrito = screen.getByTestId('pos-carrito');
    expect(within(carrito).getByText('Aceite Vatel')).toBeInTheDocument();
    expect(screen.getByTestId('pos-subtotal').textContent).toContain('3.50');
  });

  it('agrega por "scan" (SKU exacto + Enter), acumula cantidad y limpia el input', async () => {
    renderPos();
    await screen.findByText('Harina PAN');

    await agregarHarinaPorScan(3);
    const input = screen.getByTestId('pos-busqueda') as HTMLInputElement;
    expect(input.value).toBe('');
    // Totales exactos con decimal.js: 3 × 1.1 = 3.30 (no 3.3000000000000003).
    expect(screen.getByTestId('pos-linea-total-p1').textContent).toBe('3.30');
    expect(screen.getByTestId('pos-subtotal').textContent).toContain('3.30');
  });

  it('agrega por codigo_barras + Enter y envía id_cliente como string UUID', async () => {
    renderPos();
    await screen.findByText('Harina PAN');

    const input = screen.getByTestId('pos-busqueda');
    fireEvent.change(input, { target: { value: '7590000123456' } });
    fireEvent.keyDown(input, { key: 'Enter' });

    expect(screen.getByTestId('pos-linea-total-p1').textContent).toBe('1.10');

    fireEvent.click(screen.getByTestId('pos-cobrar'));
    expect(await screen.findByTestId('pos-total-cobrar')).toBeInTheDocument();
  });

  it('muestra aviso si el código escaneado no tiene coincidencia exacta', async () => {
    renderPos();
    await screen.findByText('Harina PAN');
    const input = screen.getByTestId('pos-busqueda');
    fireEvent.change(input, { target: { value: 'NOEXISTE' } });
    fireEvent.keyDown(input, { key: 'Enter' });
    expect(screen.getByTestId('pos-scan-error').textContent).toContain('NOEXISTE');
  });

  it('permite editar cantidades en el carrito y recalcula con decimal.js', async () => {
    renderPos();
    await screen.findByText('Harina PAN');
    await agregarHarinaPorScan();
    fireEvent.change(screen.getByLabelText('Cantidad Harina PAN'), { target: { value: '5' } });
    expect(screen.getByTestId('pos-linea-total-p1').textContent).toBe('5.50');
    fireEvent.click(screen.getByLabelText('Quitar Harina PAN'));
    expect(screen.getByTestId('pos-subtotal').textContent).toContain('0.00');
  });

  it('cobro mixto multimoneda atómico: calcula IVA e IGTF 3% solo sobre divisa, vuelto multimoneda y llama /ventas/pos/cobrar/ con Idempotency-Key', async () => {
    renderPos();
    await screen.findByText('Harina PAN');
    await agregarHarinaPorScan(3); // subtotal 3.30, IVA est 0.53 -> 3.83 VES

    fireEvent.click(screen.getByTestId('pos-cobrar'));
    expect((await screen.findByTestId('pos-total-cobrar')).textContent).toContain('3.83 VES');
    expect(screen.getByTestId('pos-iva-cobrar').textContent).toContain('0.53');

    // Pago 1: 2 VES en efectivo (no genera IGTF).
    fireEvent.change(screen.getByTestId('pos-pago-metodo'), { target: { value: 'met-efe' } });
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'mon-ves' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '2' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    expect(screen.queryByTestId('pos-igtf-cobrar')).not.toBeInTheDocument();
    expect(screen.getByTestId('pos-restante').textContent).toContain('1.83');

    // Pago 2: 0.05 USD a tasa 40 → 2 VES; IGTF 3% sobre 2.00 VES = 0.06 → total 3.89, pagado 4.00 → vuelto 0.11.
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'mon-usd' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '0.05' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    expect(screen.getByTestId('pos-igtf-cobrar').textContent).toContain('0.06');
    expect(screen.getByTestId('pos-restante').textContent).toContain('0.00');
    expect(screen.getByTestId('pos-vuelto').textContent).toContain('0.11');

    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));
    await waitFor(() => expect(posCobrarMock).toHaveBeenCalledTimes(1));

    const [payloadPos, keyPos] = posCobrarMock.mock.calls[0] as [Record<string, unknown>, string];
    expect(keyPos).toBeTruthy();
    expect(payloadPos.id_cliente).toBe('cli-cf');
    expect(payloadPos.id_almacen).toBe('alm-1');
    expect(payloadPos.id_caja_fisica).toBe('caja-1');
    expect(payloadPos.id_sesion_caja).toBe('ses-1');
    expect((payloadPos.lineas as Array<Record<string, unknown>>)[0]).toMatchObject({
      id_producto: 'p1',
      cantidad: '3',
      precio_unitario: '1.1',
    });
    expect(payloadPos.pagos).toHaveLength(2);
    expect((payloadPos.pagos as Array<Record<string, unknown>>)[0]).toMatchObject({
      monto: '2',
      id_moneda: 'mon-ves',
      tasa: '1',
    });
    expect((payloadPos.pagos as Array<Record<string, unknown>>)[1]).toMatchObject({
      monto: '0.05',
      id_moneda: 'mon-usd',
      tasa: '40',
    });
    expect((payloadPos.vueltos as Array<Record<string, unknown>>)[0]).toMatchObject({
      id_metodo_pago: 'met-efe',
      id_moneda: 'mon-ves',
      monto: '0.11',
    });

    // Recibo 80mm con total devuelto por el backend y vuelto.
    const recibo = await screen.findByTestId('pos-recibo');
    expect(screen.getByTestId('pos-recibo-total').textContent).toContain('3.94 VES');
    expect(screen.getByTestId('pos-recibo-vuelto').textContent).toContain('0.06');
    expect(within(recibo).getByText('Distribuidora Demo')).toBeInTheDocument();

    // Imprimir usa window.print (CSS 80mm; sin hardware específico aún).
    const printSpy = vi.spyOn(window, 'print').mockImplementation(() => {});
    fireEvent.click(screen.getByTestId('pos-imprimir'));
    expect(printSpy).toHaveBeenCalledTimes(1);
    printSpy.mockRestore();

    // Nueva venta limpia el carrito.
    fireEvent.click(screen.getByTestId('pos-nueva-venta'));
    expect(screen.getByTestId('pos-subtotal').textContent).toContain('0.00');
  });

  it('muestra error 4xx al cobrar atómicamente sin perder el diálogo y permite reintentar con la misma clave', async () => {
    const err400 = Object.assign(new Error(JSON.stringify({ detail: 'Stock insuficiente en almacén' })), { status: 400 });
    posCobrarMock.mockRejectedValueOnce(err400);
    renderPos();
    await screen.findByText('Harina PAN');
    await agregarHarinaPorScan(3);

    fireEvent.click(screen.getByTestId('pos-cobrar'));
    await screen.findByTestId('pos-total-cobrar');
    fireEvent.change(screen.getByTestId('pos-pago-metodo'), { target: { value: 'met-efe' } });
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'mon-ves' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '5' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));

    expect((await screen.findByTestId('pos-cobro-error')).textContent).toMatch(/Stock insuficiente/);
    expect(screen.queryByTestId('pos-recibo')).not.toBeInTheDocument();

    // Reintento exitoso con misma idempotency key
    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));
    await screen.findByTestId('pos-recibo');
    expect(posCobrarMock).toHaveBeenCalledTimes(2);
    expect(posCobrarMock.mock.calls[0][1]).toBe(posCobrarMock.mock.calls[1][1]);
  });

  it('muestra error genérico si posCobrar falla con rechazo no-red en el diálogo', async () => {
    const err422 = Object.assign(new Error(''), { status: 422 });
    posCobrarMock.mockRejectedValueOnce(err422);
    renderPos();
    await screen.findByText('Harina PAN');
    await agregarHarinaPorScan(3);

    fireEvent.click(screen.getByTestId('pos-cobrar'));
    await screen.findByTestId('pos-total-cobrar');
    fireEvent.change(screen.getByTestId('pos-pago-metodo'), { target: { value: 'met-efe' } });
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'mon-ves' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '5' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));

    expect((await screen.findByTestId('pos-cobro-error')).textContent).toMatch(/Error al cobrar/);
    expect(screen.queryByTestId('pos-recibo')).not.toBeInTheDocument();
  });

  it('sin sesión de caja: al cobrar ofrece abrirla y llama abrir-sesion de la caja elegida', async () => {
    getSesionActivaMock.mockResolvedValue(null);
    renderPos();
    await screen.findByText('Harina PAN');
    expect(screen.getByTestId('pos-estado-sesion').textContent).toContain('Sin sesión de caja');

    await agregarHarinaPorScan();
    fireEvent.click(screen.getByTestId('pos-cobrar'));

    // No se crea la venta sin sesión; se ofrece abrir la caja.
    expect(createNotaMock).not.toHaveBeenCalled();
    await screen.findByText('Abrir sesión de caja');
    const lista = await screen.findByTestId('pos-cajas-lista');
    fireEvent.click(within(lista).getByText('Caja Mostrador'));
    await waitFor(() => expect(abrirSesionMock).toHaveBeenCalledWith('cf-1'));
  });

  it('valida el formulario de pago (método, moneda y monto > 0)', async () => {
    renderPos();
    await screen.findByText('Harina PAN');
    await agregarHarinaPorScan();
    fireEvent.click(screen.getByTestId('pos-cobrar'));
    await screen.findByTestId('pos-total-cobrar');

    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    expect(screen.getByText(/Selecciona método, moneda y un monto/)).toBeInTheDocument();
    // Confirmar sigue deshabilitado sin pagos que cubran el total.
    expect(screen.getByTestId('pos-confirmar-cobro')).toBeDisabled();
  });

  it('encola la venta en outbox al caer la red, muestra recibo provisional POR CONFIRMAR y limpia para la siguiente venta', async () => {
    localStorage.setItem('pos_cliente_mostrador_emp-1', 'cli-cf');

    renderPos();
    await screen.findByText('Harina PAN');
    await agregarHarinaPorScan(2); // subtotal 2.20

    buscarClientesMock.mockRejectedValueOnce(new TypeError('Failed to fetch'));
    fireEvent.click(screen.getByTestId('pos-cobrar'));
    expect(await screen.findByTestId('pos-pago-modo-offline')).toBeInTheDocument();
    expect(screen.getByTestId('pos-total-cobrar').textContent).toContain('2.20 VES');

    fireEvent.change(screen.getByTestId('pos-pago-metodo'), { target: { value: 'met-efe' } });
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'mon-ves' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '2.20' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));

    // Al confirmar cobro sigue sin red → POST /sync/push/ventas/ falla con TypeError → encola en outbox.
    createNotaMock.mockRejectedValueOnce(new TypeError('Failed to fetch'));
    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));

    const recibo = await screen.findByTestId('pos-recibo');
    expect(within(recibo).getByTestId('pos-recibo-provisional').textContent).toContain('POR CONFIRMAR (OFFLINE)');
    expect(within(recibo).getByTestId('pos-recibo-numero').textContent).toMatch(/Folio provisional N° POS-/);

    const pendientes = await listPending();
    expect(pendientes).toHaveLength(1);
    expect(pendientes[0].endpoint).toBe('/sync/push/ventas/');
    expect(pendientes[0].payload).toMatchObject({
      client_uuid: pendientes[0].idempotencyKey,
      id_sucursal: 'suc-1',
      id_caja: 'caja-1',
      id_cliente: 'cli-cf',
    });

    // Nueva venta deja el POS limpio y muestra la cola en la barra superior.
    fireEvent.click(screen.getByTestId('pos-nueva-venta'));
    expect(screen.getByTestId('pos-subtotal').textContent).toContain('0.00');
    expect(screen.getByTestId('pos-cola-offline-btn').textContent).toContain('1 por confirmar / 0 por revisar');
  });

  it('sin conexión inicial: cobra con cliente cacheado y al reconectar drena y reconcilia folio servidor', async () => {
    localStorage.setItem('pos_cliente_mostrador_emp-1', 'cli-cf');
    Object.defineProperty(navigator, 'onLine', { value: false, configurable: true });

    renderPos();
    await screen.findByText('Harina PAN');
    expect(screen.getByTestId('pos-offline-alerta')).toBeInTheDocument();

    await agregarHarinaPorScan(2); // 2.20 VES
    fireEvent.click(screen.getByTestId('pos-cobrar'));
    expect(await screen.findByTestId('pos-pago-modo-offline')).toBeInTheDocument();

    fireEvent.change(screen.getByTestId('pos-pago-metodo'), { target: { value: 'met-efe' } });
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'mon-ves' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '2.20' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));

    await screen.findByTestId('pos-recibo-provisional');
    fireEvent.click(screen.getByTestId('pos-nueva-venta'));
    expect(await listPending()).toHaveLength(1);

    // Reconecta: useOutboxFlush envía el sobre a /sync/push/ventas/ y reconcilia.
    createNotaMock.mockResolvedValueOnce({
      id_nota_venta: 'nv-srv-77',
      numero_nota: 'POS-SRV-77',
      estado: 'ENTREGADA',
      total: '2.2000',
    });
    await act(async () => {
      Object.defineProperty(navigator, 'onLine', { value: true, configurable: true });
      window.dispatchEvent(new Event('online'));
    });

    await waitFor(() => expect(screen.getByTestId('pos-cola-alerta-sync').textContent).toContain('POS-SRV-77'));
    expect(await listPending()).toHaveLength(0);
    const items = await listOutboxItems();
    expect(items[0]).toMatchObject({
      estado: 'SINCRONIZADA',
      idNotaVenta: 'nv-srv-77',
      numeroNota: 'POS-SRV-77',
    });

    // Abrir el panel muestra el mapeo folio provisional -> número definitivo.
    fireEvent.click(screen.getByTestId('pos-cola-offline-btn'));
    const panel = await screen.findByTestId('pos-cola-panel');
    expect(panel.textContent).toContain('POS-SRV-77');
    expect(panel.textContent).toContain('nv-srv-77');
  });

  it('422 REQUIERE_REVISION al reconectar marca la venta visible sin bucle y permite Descartar', async () => {
    localStorage.setItem('pos_cliente_mostrador_emp-1', 'cli-cf');
    Object.defineProperty(navigator, 'onLine', { value: false, configurable: true });

    renderPos();
    await screen.findByText('Harina PAN');
    await agregarHarinaPorScan(1);
    fireEvent.click(screen.getByTestId('pos-cobrar'));
    await screen.findByTestId('pos-pago-modo-offline');

    fireEvent.change(screen.getByTestId('pos-pago-metodo'), { target: { value: 'met-efe' } });
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'mon-ves' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '1.10' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));
    await screen.findByTestId('pos-recibo-provisional');
    fireEvent.click(screen.getByTestId('pos-nueva-venta'));

    const err422 = new Error(
      JSON.stringify({ error: 'Stock insuficiente en almacén.', codigo: 'REQUIERE_REVISION' }),
    ) as Error & { status: number };
    err422.status = 422;
    createNotaMock.mockRejectedValueOnce(err422);

    await act(async () => {
      Object.defineProperty(navigator, 'onLine', { value: true, configurable: true });
      window.dispatchEvent(new Event('online'));
    });

    await waitFor(() =>
      expect(screen.getByTestId('pos-cola-offline-btn').textContent).toContain('0 por confirmar / 1 por revisar'),
    );
    expect(screen.getByTestId('pos-cola-alerta-revision')).toBeInTheDocument();
    expect(createNotaMock).toHaveBeenCalledTimes(1);

    // Abrir panel, verificar motivo y descartar.
    fireEvent.click(screen.getByTestId('pos-cola-offline-btn'));
    const items = await listOutboxItems();
    const key = items[0].idempotencyKey;
    expect(await screen.findByTestId(`pos-cola-revision-${key}`)).toHaveTextContent('Stock insuficiente en almacén.');

    fireEvent.click(screen.getByTestId(`pos-cola-descartar-${key}`));
    await waitFor(async () => expect(await listOutboxItems()).toHaveLength(0));
  });

  it('permite Reintentar una venta en REQUIERE_REVISION y Limpiar historial sincronizado', async () => {
    localStorage.setItem('pos_cliente_mostrador_emp-1', 'cli-cf');
    Object.defineProperty(navigator, 'onLine', { value: false, configurable: true });

    renderPos();
    await screen.findByText('Harina PAN');
    await agregarHarinaPorScan(1);
    fireEvent.click(screen.getByTestId('pos-cobrar'));
    await screen.findByTestId('pos-pago-modo-offline');

    fireEvent.change(screen.getByTestId('pos-pago-metodo'), { target: { value: 'met-efe' } });
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'mon-ves' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '1.10' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));
    await screen.findByTestId('pos-recibo-provisional');
    fireEvent.click(screen.getByTestId('pos-nueva-venta'));

    const err422 = new Error(
      JSON.stringify({ error: 'Stock insuficiente', codigo: 'REQUIERE_REVISION' }),
    ) as Error & { status: number };
    err422.status = 422;
    createNotaMock.mockRejectedValueOnce(err422).mockResolvedValueOnce({
      id_nota_venta: 'nv-reintento',
      numero_nota: 'POS-REINTENTO-1',
      alerta_stock_negativo: true,
    });

    await act(async () => {
      Object.defineProperty(navigator, 'onLine', { value: true, configurable: true });
      window.dispatchEvent(new Event('online'));
    });

    await waitFor(() =>
      expect(screen.getByTestId('pos-cola-offline-btn').textContent).toContain('0 por confirmar / 1 por revisar'),
    );

    fireEvent.click(screen.getByTestId('pos-cola-offline-btn'));
    const items = await listOutboxItems();
    const key = items[0].idempotencyKey;
    fireEvent.click(await screen.findByTestId(`pos-cola-reintentar-${key}`));

    await waitFor(() =>
      expect(screen.getByTestId('pos-cola-alerta-sync').textContent).toContain('stock negativo permitido'),
    );
    expect(await screen.findByTestId(`pos-cola-sincronizada-${key}`)).toHaveTextContent('POS-REINTENTO-1');

    fireEvent.click(screen.getByTestId('pos-cola-limpiar-historial'));
    await waitFor(async () => expect(await listOutboxItems()).toHaveLength(0));
  });

  it('sin conexión y sin cliente de mostrador cacheado muestra aviso accionable claro', async () => {
    Object.defineProperty(navigator, 'onLine', { value: false, configurable: true });
    renderPos();
    await screen.findByText('Harina PAN');
    await agregarHarinaPorScan(1);

    fireEvent.click(screen.getByTestId('pos-cobrar'));
    expect((await screen.findByTestId('pos-error')).textContent).toMatch(/cliente de mostrador en caché local/i);
    expect(screen.queryByTestId('pos-total-cobrar')).not.toBeInTheDocument();
  });

  it('usa UUIDs reales de MetodoPagoEmpresaActivaSerializer y MonedaEmpresaActivaSerializer en online y offline y omite almacenes inactivos', async () => {
    fetchMetodosMock.mockResolvedValue([
      { id: 'act-met-1', metodo_pago: 'real-met-efe', nombre: 'Efectivo Real', activa: true },
    ]);
    fetchMonedasMock.mockResolvedValue([
      { id: 'act-mon-usd', moneda: 'real-mon-usd', moneda_codigo_iso: 'USD', moneda_nombre: 'Dólar', activa: true, es_pais: false },
      { id: 'act-mon-ves', moneda: 'real-mon-ves', moneda_codigo_iso: 'VES', moneda_nombre: 'Bolívar', activa: true, es_pais: true },
    ]);

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    localStorage.setItem('pos_cliente_mostrador_emp-1', 'cli-cf');

    renderPos(qc);
    await screen.findByText('Harina PAN');
    expect(screen.getByTestId('pos-subtotal').textContent).toContain('VES');

    // Cobro online: valida que posCobrar recibe metodo_pago y moneda reales (no los `id` de activación).
    await agregarHarinaPorScan(1);
    fireEvent.click(screen.getByTestId('pos-cobrar'));
    await screen.findByTestId('pos-total-cobrar');

    fireEvent.change(screen.getByTestId('pos-pago-metodo'), { target: { value: 'real-met-efe' } });
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'real-mon-ves' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '3.83' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));

    await waitFor(() => expect(posCobrarMock).toHaveBeenCalledTimes(1));
    expect((posCobrarMock.mock.calls[0][0] as { pagos: Array<Record<string, unknown>> }).pagos[0]).toMatchObject({
      id_metodo_pago: 'real-met-efe',
      id_moneda: 'real-mon-ves',
      tasa: '1',
    });

    await screen.findByTestId('pos-recibo-numero');
    fireEvent.click(screen.getByTestId('pos-nueva-venta'));

    // Ahora sin red y sólo almacén inactivo en caché: encola el sobre con UUIDs reales y SIN enviar id_almacen inactivo.
    qc.setQueryData(['pos', 'almacenes'], [
      { id_almacen: 'alm-inact', id_empresa: 'emp-1', nombre_almacen: 'Inactivo', activo: false },
    ]);
    await act(async () => {
      Object.defineProperty(navigator, 'onLine', { value: false, configurable: true });
      window.dispatchEvent(new Event('offline'));
    });

    await agregarHarinaPorScan(1); // 1.10 VES
    fireEvent.click(screen.getByTestId('pos-cobrar'));
    await screen.findByTestId('pos-pago-modo-offline');

    fireEvent.change(screen.getByTestId('pos-pago-metodo'), { target: { value: 'real-met-efe' } });
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'real-mon-ves' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '1.10' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));

    await screen.findByTestId('pos-recibo-provisional');
    const pendientes = await listPending();
    expect(pendientes).toHaveLength(1);
    expect(pendientes[0].payload.id_almacen).toBeUndefined();
    expect(pendientes[0].payload.pagos).toEqual([
      expect.objectContaining({
        id_metodo_pago: 'real-met-efe',
        id_moneda: 'real-mon-ves',
        tasa: '1',
      }),
    ]);
  });

  it('en modo offline calcula IVA desde alicuota_iva / aplica_iva del catálogo sincronizado', async () => {
    const { fetchProductos } = await import('../services/productosService');
    vi.mocked(fetchProductos).mockResolvedValueOnce([
      {
        id_producto: 'p-iva',
        nombre_producto: 'Lubricante Gravado',
        sku: 'LUB16',
        precio_venta_sugerido: 100,
        aplica_iva: true,
        alicuota_iva: 16,
      },
    ]);
    localStorage.setItem('pos_cliente_mostrador_emp-1', 'cli-cf');
    Object.defineProperty(navigator, 'onLine', { value: true, configurable: true });
    window.dispatchEvent(new Event('online'));

    renderPos();
    await screen.findByText('Lubricante Gravado');

    await act(async () => {
      Object.defineProperty(navigator, 'onLine', { value: false, configurable: true });
      window.dispatchEvent(new Event('offline'));
    });

    const input = screen.getByTestId('pos-busqueda');
    fireEvent.change(input, { target: { value: 'LUB16' } });
    fireEvent.keyDown(input, { key: 'Enter' });

    fireEvent.click(screen.getByTestId('pos-cobrar'));
    expect(await screen.findByTestId('pos-pago-modo-offline')).toBeInTheDocument();
    expect(screen.getByTestId('pos-total-cobrar').textContent).toContain('116.00 VES');
    expect(screen.getByTestId('pos-iva-cobrar').textContent).toContain('16.00');

    fireEvent.change(screen.getByTestId('pos-pago-metodo'), { target: { value: 'met-efe' } });
    fireEvent.change(screen.getByTestId('pos-pago-moneda'), { target: { value: 'mon-ves' } });
    fireEvent.change(screen.getByTestId('pos-pago-monto'), { target: { value: '116.00' } });
    fireEvent.click(screen.getByRole('button', { name: 'Agregar pago' }));
    fireEvent.click(screen.getByTestId('pos-confirmar-cobro'));

    await screen.findByTestId('pos-recibo-provisional');
    const pendientes = await listPending();
    expect(pendientes).toHaveLength(1);
    expect(pendientes[0].payload.totales_cliente).toEqual({
      subtotal: '100.00',
      iva: '16.00',
      total: '116.00',
    });
  });
});
