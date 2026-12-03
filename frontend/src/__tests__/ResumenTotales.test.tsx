import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import ResumenTotales from '../components/Pedidos/ResumenTotales';
import type { PedidoDetalleForm } from '../components/Pedidos/TablaProductos';

const DETALLES: PedidoDetalleForm[] = [
  {
    id_producto: 'p1',
    cantidad: '2',
    precio_unitario: '50.00',
    descuento_porcentaje: '10',
  },
  {
    id_producto: 'p2',
    cantidad: '1',
    precio_unitario: '10.00',
    descuento_porcentaje: '0',
  },
];

describe('ResumenTotales', () => {
  it('calcula subtotal con descuentos por línea, descuento general y evita totales negativos', () => {
    const setDesc = vi.fn();
    const { rerender } = render(
      <ResumenTotales detalles={DETALLES} descuentoGeneral="15.00" setDescuentoGeneral={setDesc} />,
    );

    // Linea 1: 2 * 50 * 0.90 = 90.00; Linea 2: 10.00 -> Subtotal = 100.00; Total = 85.00
    expect(screen.getByText('100.00')).toBeInTheDocument();
    expect(screen.getByText('85.00')).toBeInTheDocument();

    const input = screen.getByRole('spinbutton');
    fireEvent.change(input, { target: { value: '20.00' } });
    expect(setDesc).toHaveBeenCalledWith('20.00');

    // Descuento general mayor al subtotal -> clamp a 0.00 (nunca negativo)
    rerender(<ResumenTotales detalles={DETALLES} descuentoGeneral="500.00" setDescuentoGeneral={setDesc} />);
    expect(screen.getByText('0.00')).toBeInTheDocument();

    // Descuento general negativo -> tratado como 0.00
    rerender(<ResumenTotales detalles={DETALLES} descuentoGeneral="-10.00" setDescuentoGeneral={setDesc} />);
    expect(screen.getAllByText('100.00').length).toBeGreaterThanOrEqual(2);
  });
});
