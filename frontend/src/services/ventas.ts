import { get, post, patch, fetcher } from './api';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';
import { toList } from '../utils/api';
import { descargarArchivoAutenticado } from '../utils/descarga';
import type {
  AmbitoDocumento,
  Cotizacion,
  Pedido,
  NotaVenta,
  FacturaFiscal,
  NotaCreditoVenta,
  NotaCreditoFiscal,
  NotaDebitoFiscal,
  DetalleNotaDebitoFiscal,
  DevolucionVenta
} from '../types/ventas';

// Función delete
async function delete_<T>(endpoint: string): Promise<void> {
  await fetcher<T>(endpoint, { method: 'DELETE' });
}

// Tipos para conversiones
interface ConversionData {
  [key: string]: unknown;
}

interface PagoData {
  metodo: string;
  moneda: string;
  monto: string | number;
  tasa: string | number;
  referencia?: string;
  observacion?: string;
}

// Tipos para respuestas paginadas
export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

// Servicio base para operaciones CRUD comunes
class BaseVentasService<T> {
  protected endpoint: string;

  constructor(endpoint: string) {
    this.endpoint = endpoint;
  }

  async getAll(): Promise<T[]> {
    const response = await get<PaginatedResponse<T> | T[]>(`/${this.endpoint}/`);
    return toList<T>(response);
  }

  async getAllPaginated(page = 1, pageSize = 20): Promise<PaginatedResponse<T>> {
    const response = await get<PaginatedResponse<T> | T[]>(
      `/${this.endpoint}/?page=${page}&page_size=${pageSize}`
    );
    if (response && typeof response === 'object' && 'results' in response) {
      return response as PaginatedResponse<T>;
    }
    const arr = Array.isArray(response) ? response : [];
    return { count: arr.length, next: null, previous: null, results: arr };
  }

  async getById(id: string): Promise<T> {
    return get<T>(`/${this.endpoint}/${id}/`);
  }

  async create(data: Partial<Omit<T, 'id' | 'fecha_creacion'>>): Promise<T> {
    return post<T>(`/${this.endpoint}/`, data as Record<string, unknown>);
  }

  async update(id: string, data: Partial<T>): Promise<T> {
    return patch<T>(`/${this.endpoint}/${id}/`, data as Record<string, unknown>);
  }

  async delete(id: string): Promise<void> {
    await delete_<void>(`/${this.endpoint}/${id}/`);
  }
}

export type EmpresaRef = string | { id_empresa?: string; nombre?: string } | null | undefined;

export function resolverEmpresaId(raw: EmpresaRef): string {
  return typeof raw === 'string' ? raw : (raw?.id_empresa ?? '');
}

export function resolverEmpresaNombre(raw: EmpresaRef): string {
  return typeof raw === 'object' && raw ? (raw.nombre || '-') : '-';
}

// Servicios específicos para cada tipo de documento
export class CotizacionService extends BaseVentasService<Cotizacion> {
  constructor() {
    super('ventas/cotizaciones');
  }

  async convertirAPedido(id: string, data: ConversionData): Promise<Pedido> {
    return post<Pedido>(`/ventas/cotizaciones/${id}/convertir-pedido/`, data, {
      headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() },
    });
  }

  async getByCliente(clienteId: string): Promise<Cotizacion[]> {
    return get<Cotizacion[]>(`/ventas/cotizaciones/?id_cliente=${clienteId}`);
  }

  async descargarPdf(id: string, numero?: string): Promise<void> {
    await descargarArchivoAutenticado(`/ventas/cotizaciones/${id}/pdf/`, `cotizacion_${numero || id}.pdf`);
  }
}

export interface ConfirmacionPedido {
  pedido_id: string;
  numero_pedido: string;
  estado: string;
  reservas_creadas: number;
  cxc_generada: boolean;
  cxc_id: string | null;
}

export interface ConfirmarPedidoOptions {
  validar_credito?: boolean;
  omitir_bloqueo_credito?: boolean;
}

export interface EvaluacionCreditoPedido {
  pedido_id: string;
  cliente_id: string;
  monto_pedido: string;
  saldo_pendiente: string;
  monto_vencido: string;
  cxc_vencidas: number;
  dias_mora_max: number;
  limite_credito: string;
  credito_disponible: string | null;
  bloqueado_por_mora: boolean;
  excede_limite: boolean;
  bloqueado: boolean;
  motivo_bloqueo: string;
}

export class PedidoService extends BaseVentasService<Pedido> {
  constructor() {
    super('ventas/pedidos');
  }

  async convertirANotaVenta(id: string, data: ConversionData): Promise<NotaVenta> {
    return post<NotaVenta>(`/ventas/pedidos/${id}/convertir-nota-venta/`, data, {
      headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() },
    });
  }

  /** Confirma el pedido (APROBADO): reserva stock en el almacén y genera CxC si aplica. */
  async confirmar(
    id: string,
    almacenId: string,
    options?: ConfirmarPedidoOptions,
  ): Promise<ConfirmacionPedido> {
    const body: Record<string, unknown> = { almacen_id: almacenId };
    if (options?.validar_credito !== undefined) {
      body.validar_credito = options.validar_credito;
    }
    if (options?.omitir_bloqueo_credito !== undefined) {
      body.omitir_bloqueo_credito = options.omitir_bloqueo_credito;
    }
    return post<ConfirmacionPedido>(`/ventas/pedidos/${id}/confirmar/`, body, {
      headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() },
    });
  }

  async evaluarCredito(id: string): Promise<EvaluacionCreditoPedido> {
    return get<EvaluacionCreditoPedido>(`/ventas/pedidos/${id}/evaluar-credito/`);
  }

  async getByCliente(clienteId: string): Promise<Pedido[]> {
    return get<Pedido[]>(`/ventas/pedidos/?id_cliente=${clienteId}`);
  }

  async agregarPago(id: string, pagoData: PagoData): Promise<Pedido> {
    return post<Pedido>(`/ventas/pedidos/${id}/agregar-pago/`, pagoData as unknown as Record<string, unknown>);
  }

  async descargarPdf(id: string, numero?: string): Promise<void> {
    await descargarArchivoAutenticado(`/ventas/pedidos/${id}/pdf/`, `pedido_${numero || id}.pdf`);
  }
}

export class NotaVentaService extends BaseVentasService<NotaVenta> {
  constructor() {
    super('ventas/notas-venta');
  }

  override async getAllPaginated(
    page = 1,
    pageSize = 20,
    ambito?: AmbitoDocumento,
  ): Promise<PaginatedResponse<NotaVenta>> {
    const ambitoParam = ambito ? `&ambito=${encodeURIComponent(ambito)}` : '';
    const response = await get<PaginatedResponse<NotaVenta> | NotaVenta[]>(
      `/${this.endpoint}/?page=${page}&page_size=${pageSize}${ambitoParam}`,
    );
    if (response && typeof response === 'object' && 'results' in response) {
      return response as PaginatedResponse<NotaVenta>;
    }
    const arr = Array.isArray(response) ? response : [];
    return { count: arr.length, next: null, previous: null, results: arr };
  }

  async entregar(
    id: string,
    almacenId: string,
  ): Promise<{ nota_venta_id: string; numero_nota: string; estado: string }> {
    return post<{ nota_venta_id: string; numero_nota: string; estado: string }>(
      `/ventas/notas-venta/${id}/entregar/`,
      { almacen_id: almacenId },
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  }

  async convertirAFactura(id: string, data: ConversionData): Promise<FacturaFiscal> {
    return post<FacturaFiscal>(`/ventas/notas-venta/${id}/convertir-factura/`, data, {
      headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() },
    });
  }

  async getByCliente(clienteId: string): Promise<NotaVenta[]> {
    return get<NotaVenta[]>(`/ventas/notas-venta/?id_cliente=${clienteId}`);
  }

  async descargarPdf(id: string, numero?: string): Promise<void> {
    await descargarArchivoAutenticado(`/ventas/notas-venta/${id}/pdf/`, `nota_venta_${numero || id}.pdf`);
  }
}

export class FacturaFiscalService extends BaseVentasService<FacturaFiscal> {
  constructor() {
    super('ventas/facturas-fiscales');
  }

  async getByCliente(clienteId: string): Promise<FacturaFiscal[]> {
    return get<FacturaFiscal[]>(`/ventas/facturas-fiscales/?id_cliente=${clienteId}`);
  }

  async generarNotaCredito(id: string, motivo: string, data: ConversionData): Promise<NotaCreditoFiscal> {
    return post<NotaCreditoFiscal>(`/ventas/facturas-fiscales/${id}/generar-nota-credito/`, {
      motivo,
      ...data
    });
  }
}

export class NotaCreditoVentaService extends BaseVentasService<NotaCreditoVenta> {
  constructor() {
    super('ventas/notas-credito-venta');
  }

  async aplicar(id: string): Promise<NotaCreditoVenta> {
    return post<NotaCreditoVenta>(
      `/ventas/notas-credito-venta/${id}/aplicar/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  }
}

export class NotaCreditoFiscalService extends BaseVentasService<NotaCreditoFiscal> {
  constructor() {
    super('ventas/notas-credito-fiscal');
  }

  async aplicar(id: string): Promise<NotaCreditoFiscal> {
    return post<NotaCreditoFiscal>(
      `/ventas/notas-credito-fiscal/${id}/aplicar/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  }
}

export class DevolucionVentaService extends BaseVentasService<DevolucionVenta> {
  constructor() {
    super('ventas/devoluciones-venta');
  }

  async procesar(id: string, almacenId?: string): Promise<DevolucionVenta> {
    return post<DevolucionVenta>(
      `/ventas/devoluciones-venta/${id}/procesar/`,
      almacenId ? { almacen_id: almacenId } : {},
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  }

  async generarNotaCredito(id: string): Promise<NotaCreditoVenta> {
    return post<NotaCreditoVenta>(
      `/ventas/devoluciones-venta/${id}/generar-nota-credito/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  }
}

export interface EmitirNotaDebitoResponse {
  nota_debito: NotaDebitoFiscal;
  cxc_id: string;
  asiento_id: string | null;
  asiento_iva_id: string | null;
}

export class NotaDebitoFiscalService extends BaseVentasService<NotaDebitoFiscal> {
  constructor() {
    super('ventas/notas-debito-fiscales');
  }

  async getFilteredPaginated(
    page = 1,
    pageSize = 20,
    filters?: { estado?: string; motivo?: string; search?: string },
  ): Promise<PaginatedResponse<NotaDebitoFiscal>> {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (filters?.estado) params.set('estado', filters.estado);
    if (filters?.motivo) params.set('motivo', filters.motivo);
    if (filters?.search) params.set('search', filters.search);
    const response = await get<PaginatedResponse<NotaDebitoFiscal> | NotaDebitoFiscal[]>(
      `/${this.endpoint}/?${params.toString()}`,
    );
    if (response && typeof response === 'object' && 'results' in response) {
      return response as PaginatedResponse<NotaDebitoFiscal>;
    }
    const arr = Array.isArray(response) ? response : [];
    return { count: arr.length, next: null, previous: null, results: arr };
  }

  async emitir(id: string): Promise<EmitirNotaDebitoResponse> {
    return post<EmitirNotaDebitoResponse>(
      `/ventas/notas-debito-fiscales/${id}/emitir/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  }

  async createDetalle(
    payload: Omit<DetalleNotaDebitoFiscal, 'id_detalle_nota_debito'>,
  ): Promise<DetalleNotaDebitoFiscal> {
    return post<DetalleNotaDebitoFiscal>(
      '/ventas/detalles-nota-debito-fiscal/',
      payload as unknown as Record<string, unknown>,
    );
  }

  async deleteDetalle(id: string): Promise<void> {
    await delete_<void>(`/ventas/detalles-nota-debito-fiscal/${id}/`);
  }
}

// Instancias de servicios
export const cotizacionService = new CotizacionService();
export const pedidoService = new PedidoService();
export const notaVentaService = new NotaVentaService();
export const facturaFiscalService = new FacturaFiscalService();
export const notaCreditoVentaService = new NotaCreditoVentaService();
export const notaCreditoFiscalService = new NotaCreditoFiscalService();
export const notaDebitoFiscalService = new NotaDebitoFiscalService();
export const devolucionVentaService = new DevolucionVentaService();