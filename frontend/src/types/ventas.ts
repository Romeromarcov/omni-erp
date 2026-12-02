export type AmbitoDocumento = 'FISCAL' | 'GERENCIAL';

// --- AGREGADO PARA TIPOS DE PEDIDO Y NOTA DE VENTA ---
export interface DetallePedido {
  id_detalle_pedido?: string;
  id_pedido?: string;
  id_producto: string;
  id_variante?: string;
  cantidad: string;
  precio_unitario: string;
  descuento_porcentaje: string;
  descuento_monto?: string;
  subtotal: string;
  monto_impuesto?: string;
  total_linea?: string;
  observaciones?: string;
  sku?: string;
  producto?: string;
}

export interface Pedido {
  id_pedido: string;
  numero_pedido: string;
  fecha_pedido: string;
  estado: string;
  id_empresa: string;
  id_sucursal: string;
  id_cliente: {
    id_cliente: string;
    nombre: string;
    razon_social?: string;
    rif?: string;
    telefono?: string;
    email?: string;
    direccion?: string;
    direccion_fiscal?: string;
  };
  id_moneda: string;
  id_caja?: string;
  id_vendedor?: string;
  observaciones?: string;
  condiciones_comerciales?: string;
  detalles: DetallePedido[];
  monto_total?: string;
  monto_impuesto?: string;
  monto_descuento?: string;
  subtotal?: string;
  // Props para integración
  convertido_a_nota_venta?: boolean;
  id_cotizacion_origen?: string;
}

export interface DetalleNotaVenta {
  id_detalle_nota_venta?: string;
  id_nota_venta?: string;
  id_producto: string;
  id_variante?: string;
  cantidad: string;
  precio_unitario: string;
  descuento_porcentaje: string;
  descuento_monto?: string;
  subtotal: string;
  monto_impuesto?: string;
  total_linea?: string;
  observaciones?: string;
  sku?: string;
  producto?: string;
}

export interface NotaVenta {
  id_nota_venta: string;
  numero_nota_venta: string;
  fecha_nota_venta: string;
  estado: string;
  ambito?: AmbitoDocumento;
  ambito_display?: string;
  id_empresa: string;
  id_sucursal: string;
  id_cliente: {
    id_cliente: string;
    nombre: string;
    razon_social?: string;
    rif?: string;
    telefono?: string;
    email?: string;
    direccion?: string;
    direccion_fiscal?: string;
  };
  id_moneda: string;
  id_caja?: string;
  id_vendedor?: string;
  observaciones?: string;
  condiciones_comerciales?: string;
  detalles: DetalleNotaVenta[];
  monto_total?: string;
  monto_impuesto?: string;
  monto_descuento?: string;
  subtotal?: string;
  // Props para integración
  convertido_a_factura?: boolean;
  id_pedido_origen?: string;
  numero_nota?: string;
  fecha_nota?: string;
  // Algunos endpoints devuelven la fecha como fecha_emision.
  fecha_emision?: string;
}
export interface DetalleCotizacion {
  id_detalle_cotizacion?: string;
  id_cotizacion?: string;
  id_producto: string;
  id_variante?: string;
  cantidad: string;
  precio_unitario: string;
  descuento_porcentaje: string;
  descuento_monto?: string;
  subtotal: string;
  monto_impuesto?: string;
  total_linea?: string;
  observaciones?: string;
  sku?: string;
  producto?: string;
}

export interface Cotizacion {
  id_cotizacion: string;
  numero_cotizacion: string;
  fecha_cotizacion: string;
  fecha_vencimiento: string;
  estado: string;
  id_empresa: string;
  id_sucursal: string;
  id_cliente: {
    id_cliente: string;
    nombre: string;
    razon_social?: string;
    rif?: string;
    telefono?: string;
    email?: string;
    direccion?: string;
    direccion_fiscal?: string;
  };
  id_moneda: string;
  id_caja?: string;
  id_vendedor?: string;
  observaciones?: string;
  condiciones_comerciales?: string;
  detalles: DetalleCotizacion[];
  monto_total?: string;
  monto_impuesto?: string;
  monto_descuento?: string;
  subtotal?: string;
  // Props para integración
  convertido_a_pedido?: boolean;
}

export interface DetalleFacturaFiscal {
  id_detalle_factura: string;
  id_factura: string;
  id_producto: string;
  id_variante?: string;
  cantidad: string;
  precio_unitario: string;
  descuento_porcentaje: string;
  descuento_monto: string;
  subtotal: string;
  monto_impuesto: string;
  total_linea: string;
  observaciones?: string;
  sku?: string;
  producto?: string;
}

export interface FacturaFiscal {
  id_factura: string;
  id_empresa: string;
  id_cliente: {
    id_cliente: string;
    nombre: string;
    razon_social: string;
    rif: string;
    telefono: string;
  } | null;
  numero_factura: string;
  numero_control: string;
  fecha_emision: string;
  fecha_vencimiento?: string;
  id_moneda: string;
  tasa_cambio: string;
  estado: 'BORRADOR' | 'EMITIDA' | 'ANULADA' | 'PAGADA';
  base_imponible: string;
  monto_iva: string;
  monto_total: string;
  observaciones?: string;
  fecha_creacion: string;
  detalles: DetalleFacturaFiscal[];
  // Props para integración
  id_nota_venta_origen?: string;
  id_caja?: string;
  id_vendedor?: string;
}

export interface NotaCreditoVenta {
  id_nota_credito: string;
  id_empresa: string;
  id_cliente: {
    id_cliente: string;
    nombre: string;
    razon_social: string;
    rif: string;
    telefono: string;
  } | null;
  id_factura_origen?: string;
  numero_nota_credito: string;
  fecha_emision: string;
  motivo: 'DEVOLUCION' | 'DESCUENTO' | 'ERROR_FACTURACION' | 'ANULACION' | 'OTRO';
  monto_total: string;
  id_moneda: string;
  estado: 'BORRADOR' | 'EMITIDA' | 'APLICADA' | 'ANULADA';
  observaciones?: string;
  fecha_creacion: string;
  detalles?: DetalleNotaCreditoVenta[];
}

export interface DetalleNotaCreditoVenta {
  id_detalle_nota_credito: string;
  id_nota_credito: string;
  id_producto: string;
  id_variante?: string;
  cantidad: string;
  precio_unitario: string;
  subtotal: string;
  monto_impuesto: string;
  total_linea: string;
  observaciones?: string;
  sku?: string;
  producto?: string;
}

export interface NotaCreditoFiscal {
  id_nota_credito_fiscal: string;
  id_empresa: string;
  id_cliente: {
    id_cliente: string;
    nombre: string;
    razon_social: string;
    rif: string;
    telefono: string;
  } | null;

  // Enlaces fiscales
  id_factura_origen: string;
  numero_control: string;
  numero_nota_credito: string;

  fecha_emision: string;
  fecha_vencimiento?: string;

  // Montos
  base_imponible: string;
  monto_iva: string;
  monto_total: string;

  // Moneda e impuestos
  id_moneda: string;
  tasa_cambio: string;

  // Motivo fiscal
  motivo: 'DEVOLUCION' | 'DESCUENTO' | 'ERROR_FACTURACION' | 'ANULACION' | 'AJUSTE_PRECIO' | 'OTRO';

  // Estado fiscal
  estado: 'BORRADOR' | 'EMITIDA' | 'APLICADA' | 'ANULADA';

  // Control de inventario fiscal separado
  afecta_inventario_fiscal: boolean;

  referencia_externa?: string;
  documento_json?: Record<string, unknown>;
  observaciones?: string;
  activo: boolean;
  fecha_creacion: string;
  detalles?: DetalleNotaCreditoFiscal[];
}

export interface DetalleNotaCreditoFiscal {
  id_detalle_nota_credito: string;
  id_nota_credito_fiscal: string;
  id_producto: string;
  id_variante?: string;
  cantidad: string;
  precio_unitario: string;
  descuento_porcentaje: string;
  descuento_monto: string;
  subtotal: string;
  monto_impuesto: string;
  total_linea: string;
  observaciones?: string;
  sku?: string;
  producto?: string;
}

export interface DevolucionVenta {
  id_devolucion: string;
  id_empresa: string;
  id_cliente: {
    id_cliente: string;
    nombre: string;
    razon_social: string;
    rif: string;
    telefono: string;
  } | null;
  id_factura_origen?: string;
  // Nota de crédito generada automáticamente
  id_nota_credito_generada?: string;

  numero_devolucion: string;
  fecha_devolucion: string;
  motivo_devolucion: 'DEFECTO' | 'GARANTIA' | 'ERROR_ENTREGA' | 'CAMBIO_CLIENTE' | 'VENCIMIENTO' | 'OTRO';
  estado: 'PENDIENTE' | 'APROBADA' | 'PROCESADA' | 'RECHAZADA' | 'ANULADA';
  monto_total: string;
  id_moneda: string;
  observaciones?: string;
  fecha_creacion: string;
  detalles?: DetalleDevolucionVenta[];
}

export interface DetalleDevolucionVenta {
  id_detalle_devolucion: string;
  id_devolucion: string;
  id_producto: string;
  id_variante?: string;
  cantidad_devuelta: string;
  precio_unitario: string;
  subtotal: string;
  estado_producto: 'BUENO' | 'DEFECTUOSO' | 'VENCIDO' | 'DAÑADO';
  accion_inventario: 'REINTEGRAR' | 'CUARENTENA' | 'DESCARTAR' | 'REPARAR';
  observaciones?: string;
}

export type MotivoNotaDebitoFiscal =
  | 'INTERES_MORA'
  | 'DIFERENCIA_CAMBIARIA'
  | 'AJUSTE_PRECIO'
  | 'CARGO_ADICIONAL'
  | 'ERROR_FACTURACION'
  | 'OTRO';

export type EstadoNotaDebitoFiscal = 'BORRADOR' | 'EMITIDA' | 'APLICADA' | 'ANULADA';

export interface DetalleNotaDebitoFiscal {
  id_detalle_nota_debito?: string;
  id_nota_debito_fiscal: string;
  id_producto?: string | null;
  descripcion: string;
  cantidad: string;
  precio_unitario: string;
  alicuota_iva: string;
  subtotal: string;
  monto_impuesto: string;
  total_linea: string;
  observaciones?: string;
}

export interface NotaDebitoFiscal {
  id_nota_debito_fiscal: string;
  id_empresa: string;
  id_cliente: string;
  cliente_nombre?: string;
  id_factura_origen: string;
  factura_numero?: string;
  numero_control: string;
  numero_nota_debito: string;
  fecha_emision: string;
  fecha_vencimiento?: string | null;
  base_imponible: string;
  monto_iva: string;
  monto_total: string;
  id_moneda: string;
  tasa_cambio: string;
  motivo: MotivoNotaDebitoFiscal;
  motivo_display?: string;
  estado: EstadoNotaDebitoFiscal;
  estado_display?: string;
  ambito: 'FISCAL' | 'GERENCIAL';
  ambito_display?: string;
  observaciones?: string;
  activo: boolean;
  fecha_creacion: string;
  detalles?: DetalleNotaDebitoFiscal[];
}
