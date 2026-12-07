import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, renderHook, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { FeedbackProvider } from '../contexts/FeedbackContext';
import NotaVentaDetailPage from '../pages/Ventas/NotasVenta/NotaVentaDetailPage';
import CotizacionDetailPage from '../pages/Ventas/Cotizaciones/CotizacionDetailPage';
import FacturaFiscalDetailPage from '../pages/Ventas/FacturasFiscales/FacturaFiscalDetailPage';
import { buildNavigation } from '../config/navigation';
import { cotizacionService, notaVentaService } from '../services/ventas';
import { useCotizacionForm } from '../hooks/useCotizacionForm';
import { almacenesService } from '../services/almacenesService';
import * as apiModule from '../services/api';
import { pagosService } from '../services/pagosService';
import * as productosService from '../services/productosService';

const renderWithRouter = (initialEntry: string, element: React.ReactElement, routePath: string) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <FeedbackProvider>
        <MemoryRouter initialEntries={[initialEntry]}>
          <Routes>
            <Route path={routePath} element={element} />
            <Route path="/ventas/pedidos/:id_pedido" element={<div>Pedido Destino</div>} />
          </Routes>
        </MemoryRouter>
      </FeedbackProvider>
    </QueryClientProvider>,
  );
};

describe('PR-10.2 Ventas UI y navegación', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(productosService, 'fetchProductos').mockResolvedValue([]);
    vi.spyOn(pagosService, 'getPagosNotaVenta').mockResolvedValue([]);
    vi.spyOn(pagosService, 'getPagos').mockResolvedValue([]);
    vi.spyOn(pagosService, 'getPagosByTipoDocumento').mockResolvedValue([]);
  });

  it('incluye /pos en la sección Ventas del menú', () => {
    const sections = buildNavigation('emp-1');
    const ventas = sections.find((s) => s.id === 'ventas');
    expect(ventas?.items?.some((i) => i.path === '/pos')).toBe(true);
  });

  it('NotaVentaDetailPage resuelve :id_nota_venta y ejecuta Entregar Nota de Venta con almacén', async () => {
    vi.spyOn(notaVentaService, 'getById').mockResolvedValue({
      id_nota_venta: 'nv-100',
      numero_nota: 'NV-000100',
      numero_nota_venta: 'NV-000100',
      fecha_nota: '2026-12-01',
      fecha_nota_venta: '2026-12-01',
      estado: 'BORRADOR',
      id_empresa: 'emp-1',
      id_sucursal: { id_sucursal: 'suc-1', nombre: 'Principal' } as never,
      id_caja: { id_caja: 'caj-1', nombre: 'Caja 1' } as never,
      id_cliente: { id_cliente: 'cli-1', nombre: 'Cliente Uno', razon_social: 'Cliente Uno' },
      id_moneda: 'mon-usd',
      detalles: [],
    });
    vi.spyOn(almacenesService, 'getAll').mockResolvedValue([
      { id_almacen: 'alm-1', nombre_almacen: 'Almacén Central', id_empresa: 'emp-1', activo: true },
    ]);
    const entregarSpy = vi.spyOn(notaVentaService, 'entregar').mockResolvedValue({
      nota_venta_id: 'nv-100',
      numero_nota: 'NV-000100',
      estado: 'ENTREGADA',
    });

    renderWithRouter('/ventas/notas-venta/nv-100', <NotaVentaDetailPage />, '/ventas/notas-venta/:id_nota_venta');

    expect(await screen.findByText(/Nota de Venta NV-000100/i)).toBeInTheDocument();
    const btnEntregar = await screen.findByRole('button', { name: /Entregar Nota de Venta/i });
    fireEvent.click(btnEntregar);

    const btnConfirmar = await screen.findByRole('button', { name: /Confirmar Entrega/i });
    await waitFor(() => expect(btnConfirmar).toBeEnabled());
    fireEvent.click(btnConfirmar);

    await waitFor(() => expect(entregarSpy).toHaveBeenCalledWith('nv-100', 'alm-1'));
  });

  it('CotizacionDetailPage permite Convertir a Pedido y navega al pedido creado', async () => {
    vi.spyOn(apiModule, 'get').mockResolvedValue({
      id_cotizacion: 'cot-1',
      numero_cotizacion: 'COT-0001',
      fecha_cotizacion: '2026-12-01',
      estado: 'BORRADOR',
      convertido_a_pedido: false,
      id_empresa: 'emp-1',
      detalles: [],
    });
    const convSpy = vi.spyOn(cotizacionService, 'convertirAPedido').mockResolvedValue({
      id_pedido: 'ped-99',
      numero_pedido: 'PED-0099',
    } as never);

    renderWithRouter('/ventas/cotizaciones/cot-1', <CotizacionDetailPage />, '/ventas/cotizaciones/:id_cotizacion');

    const btnConv = await screen.findByRole('button', { name: /Convertir a Pedido/i });
    fireEvent.click(btnConv);

    await waitFor(() => expect(convSpy).toHaveBeenCalledWith('cot-1', {}));
    expect(await screen.findByText('Pedido Destino')).toBeInTheDocument();
  });

  it('FacturaFiscalDetailPage muestra N° de Control, Base Imponible, IVA, IGTF, Total y Tasa', async () => {
    vi.spyOn(apiModule, 'get').mockResolvedValue({
      id_factura: 'fac-1',
      numero_factura: 'FF-0001',
      numero_control: '00-00001234',
      fecha_emision: '2026-12-01',
      estado: 'EMITIDA',
      base_imponible: '100.00',
      monto_iva: '16.00',
      monto_igtf: '3.48',
      monto_total: '119.48',
      tasa_cambio: '45.50',
      id_empresa: 'emp-1',
      id_cliente: { id_cliente: 'cli-1', razon_social: 'Cliente Uno' },
      detalles: [],
    });

    renderWithRouter('/ventas/facturas-fiscales/fac-1', <FacturaFiscalDetailPage />, '/ventas/facturas-fiscales/:id_factura');

    expect(await screen.findByText('00-00001234')).toBeInTheDocument();
    expect(screen.getByText('16.00')).toBeInTheDocument();
    expect(screen.getByText('3.48')).toBeInTheDocument();
    expect(screen.getByText('119.48')).toBeInTheDocument();
    expect(screen.getByText('45.50')).toBeInTheDocument();
  });

  it('useCotizacionForm normaliza id_producto anidado a UUID plano al editar', async () => {
    vi.spyOn(apiModule, 'get').mockResolvedValue({
      id_cotizacion: 'cot-edit-1',
      numero_cotizacion: 'COT-E1',
      fecha_cotizacion: '2026-12-01',
      fecha_vencimiento: '2026-12-15',
      estado: 'BORRADOR',
      id_empresa: 'emp-1',
      id_cliente: { id_cliente: 'cli-1', nombre: 'Cli Uno' },
      id_moneda: 'mon-1',
      detalles: [
        {
          id_producto: { id_producto: 'prod-uuid-99', sku: 'SKU-99', nombre_producto: 'Producto 99' },
          cantidad: '2',
          precio_unitario: '15.00',
          descuento_porcentaje: '0',
          subtotal: '30.00',
        },
      ],
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const wrapper = ({ children }: { children: React.ReactNode }) => (
      <QueryClientProvider client={qc}>
        <MemoryRouter>{children}</MemoryRouter>
      </QueryClientProvider>
    );

    const { result } = renderHook(() => useCotizacionForm('cot-edit-1'), { wrapper });
    await waitFor(() => expect(result.current.getValues('detalles')?.[0]?.id_producto).toBe('prod-uuid-99'));
    expect(result.current.getValues('detalles')?.[0]?.sku).toBe('SKU-99');
  });
});
