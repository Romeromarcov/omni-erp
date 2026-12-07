import { del, get, patch, post } from './api';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';
import { resolveIdempotencyKey } from '../lib/domainOutbox';
import { toList, type PaginatedResponse } from '../utils/api';
import type { AmbitoCompra, FacturaCompra, RecepcionMercancia } from './comprasService';

export type MetodoProrrateoCostoDestino = 'VALOR' | 'CANTIDAD' | 'PESO' | 'VOLUMEN';
export type EstadoCostoDestino = 'BORRADOR' | 'APLICADO' | 'ANULADO';
export type ConceptoCostoDestino =
  | 'FLETE'
  | 'SEGURO'
  | 'ARANCEL'
  | 'NACIONALIZACION'
  | 'ALMACENAJE_ADUANA'
  | 'OTRO';

export interface LineaCostoDestino {
  id_linea_costo_destino: string;
  id_empresa: string;
  id_costo_destino: string;
  concepto: ConceptoCostoDestino;
  concepto_display?: string;
  descripcion: string;
  monto: string;
  id_factura_compra?: string | null;
  observaciones?: string;
  activo: boolean;
  fecha_creacion?: string;
}

export interface AsignacionCostoDestino {
  id_asignacion: string;
  id_empresa: string;
  id_costo_destino: string;
  id_detalle_recepcion: string;
  id_producto: string;
  producto_nombre?: string;
  base_prorrateo: string;
  porcentaje_prorrateo: string;
  costo_adicional_total: string;
  costo_adicional_unitario: string;
  costo_unitario_anterior: string;
  costo_unitario_nuevo: string;
}

export interface CostoDestino {
  id_costo_destino: string;
  id_empresa: string;
  id_recepcion: string;
  numero_documento: string;
  fecha: string;
  metodo_prorrateo: MetodoProrrateoCostoDestino;
  ambito: AmbitoCompra;
  nro_expediente_impor?: string;
  nro_planilla_impor?: string;
  monto_total: string;
  estado: EstadoCostoDestino;
  estado_display?: string;
  id_asiento?: string | null;
  observaciones?: string;
  activo: boolean;
  lineas: LineaCostoDestino[];
  asignaciones: AsignacionCostoDestino[];
  fecha_creacion?: string;
}

export interface CrearCostoDestinoPayload {
  id_recepcion: string;
  numero_documento: string;
  fecha: string;
  metodo_prorrateo: MetodoProrrateoCostoDestino;
  ambito: AmbitoCompra;
  nro_expediente_impor?: string;
  nro_planilla_impor?: string;
  observaciones?: string;
}

export interface CrearLineaCostoDestinoPayload {
  id_costo_destino: string;
  concepto: ConceptoCostoDestino;
  descripcion: string;
  monto: string;
  id_factura_compra?: string | null;
  observaciones?: string;
}

export interface AplicarCostoDestinoResponse {
  costo_destino: CostoDestino;
  monto_total: string;
  monto_inventario?: string;
  monto_cogs?: string;
  productos_revaluados: Array<Record<string, unknown>>;
  asiento_id: string | null;
}

export interface ThreeWayComparativoItem {
  id_producto: string;
  producto: string;
  cantidad_oc: string;
  cantidad_recibida: string;
  cantidad_facturada: string;
  precio_unitario_oc: string;
  precio_unitario_factura: string;
  conforme_cantidad: boolean;
  conforme_precio: boolean;
}

export interface ThreeWayMatchingResponse {
  factura_id: string;
  numero_factura: string;
  orden_compra_id: string | null;
  recepcion_id: string | null;
  estado: 'CONFORME' | 'DISCREPANCIA_CANTIDAD' | 'DISCREPANCIA_PRECIO' | 'SIN_RECEPCION' | string;
  aprobable_automaticamente: boolean;
  tolerancia_cantidad_pct?: string;
  tolerancia_precio_pct?: string;
  discrepancias: string[];
  comparativo_productos: ThreeWayComparativoItem[];
}

export type EstadoTransferenciaTransito = 'EN_TRANSITO' | 'RECIBIDA' | 'CANCELADA';

export interface DetalleTransferenciaTransito {
  id_detalle: string;
  id_empresa: string;
  id_transferencia: string;
  id_producto: string;
  producto_nombre?: string;
  id_variante?: string | null;
  cantidad_despachada: string;
  cantidad_recibida: string;
  costo_unitario: string;
}

export interface TransferenciaTransito {
  id_transferencia_transito: string;
  id_empresa: string;
  numero: string;
  id_almacen_origen: string;
  almacen_origen_nombre?: string;
  id_almacen_destino: string;
  almacen_destino_nombre?: string;
  id_ubicacion_transito?: string | null;
  ambito: AmbitoCompra;
  estado: EstadoTransferenciaTransito;
  estado_display?: string;
  fecha_despacho: string;
  fecha_recepcion?: string | null;
  observaciones?: string;
  detalles: DetalleTransferenciaTransito[];
}

export interface DespacharTransferenciaTransitoPayload {
  id_empresa?: string;
  id_almacen_origen: string;
  id_almacen_destino: string;
  id_ubicacion_transito?: string | null;
  ambito?: AmbitoCompra;
  numero?: string;
  observaciones?: string;
  items: Array<{
    producto: string;
    variante?: string | null;
    cantidad: string;
  }>;
}

export interface RecibirTransferenciaTransitoResponse {
  transferencia: TransferenciaTransito;
  movimientos_entrada: string[];
  mermas: Array<Record<string, unknown>>;
}

export type TipoConteoInventario = 'CICLICO' | 'TOTAL' | 'ALEATORIO';
export type EstadoConteoInventario =
  | 'BORRADOR'
  | 'EN_PROGRESO'
  | 'PENDIENTE_APROBACION'
  | 'APLICADO'
  | 'ANULADO';

export interface LineaConteoInventario {
  id_linea_conteo: string;
  id_empresa: string;
  id_conteo: string;
  id_producto: string;
  producto_nombre?: string;
  producto_sku?: string;
  codigo_barras?: string | null;
  id_variante?: string | null;
  id_ubicacion?: string | null;
  cantidad_sistema: string;
  cantidad_contada: string;
  diferencia: string;
  costo_unitario_referencia: string;
  valor_diferencia: string;
  conteos_escaneados: number;
  observaciones?: string;
}

export interface ConteoInventario {
  id_conteo: string;
  id_empresa: string;
  numero: string;
  id_almacen: string;
  almacen_nombre?: string;
  ambito: AmbitoCompra;
  tipo_conteo: TipoConteoInventario;
  estado: EstadoConteoInventario;
  estado_display?: string;
  fecha_conteo: string;
  fecha_aprobacion?: string | null;
  observaciones?: string;
  lineas: LineaConteoInventario[];
}

export interface CrearConteoInventarioPayload {
  id_empresa?: string;
  id_almacen: string;
  tipo_conteo: TipoConteoInventario;
  ambito: AmbitoCompra;
  fecha_conteo?: string;
  numero?: string;
  observaciones?: string;
  items?: Array<{ producto: string; variante?: string | null; ubicacion?: string | null }>;
}

export interface AprobarAplicarConteoResponse {
  conteo: ConteoInventario;
  ajustes_generados: number;
  movimientos_ids: string[];
}

function normalizePaginated<T>(raw: PaginatedResponse<T> | T[]): PaginatedResponse<T> {
  if (Array.isArray(raw)) {
    return { count: raw.length, next: null, previous: null, results: raw };
  }
  const results = Array.isArray(raw?.results) ? raw.results : [];
  return {
    count: typeof raw?.count === 'number' ? raw.count : results.length,
    next: raw?.next ?? null,
    previous: raw?.previous ?? null,
    results,
  };
}

function buildFilterQs(filtros?: { estado?: string; ambito?: string; search?: string; page?: number }): string {
  const params = new URLSearchParams();
  if (filtros?.estado) params.set('estado', filtros.estado);
  if (filtros?.ambito) params.set('ambito', filtros.ambito);
  if (filtros?.search?.trim()) params.set('search', filtros.search.trim());
  if (filtros?.page && filtros.page > 1) params.set('page', String(filtros.page));
  const qs = params.toString();
  return qs ? `?${qs}` : '';
}

export const costosDestinoService = {
  async listPaginated(filtros?: {
    estado?: string;
    ambito?: string;
    search?: string;
    page?: number;
  }): Promise<PaginatedResponse<CostoDestino>> {
    const raw = await get<PaginatedResponse<CostoDestino> | CostoDestino[]>(
      `/compras/costos-destino/${buildFilterQs(filtros)}`,
    );
    return normalizePaginated(raw);
  },

  async create(payload: CrearCostoDestinoPayload): Promise<CostoDestino> {
    return post<CostoDestino>('/compras/costos-destino/', payload as unknown as Record<string, unknown>);
  },

  async update(id: string, payload: Partial<CrearCostoDestinoPayload>): Promise<CostoDestino> {
    return patch<CostoDestino>(`/compras/costos-destino/${id}/`, payload as unknown as Record<string, unknown>);
  },

  async remove(id: string): Promise<void> {
    await del<void>(`/compras/costos-destino/${id}/`);
  },

  async agregarLinea(payload: CrearLineaCostoDestinoPayload): Promise<LineaCostoDestino> {
    return post<LineaCostoDestino>(
      '/compras/lineas-costo-destino/',
      payload as unknown as Record<string, unknown>,
    );
  },

  async eliminarLinea(idLinea: string): Promise<void> {
    await del<void>(`/compras/lineas-costo-destino/${idLinea}/`);
  },

  async aplicar(id: string): Promise<AplicarCostoDestinoResponse> {
    return post<AplicarCostoDestinoResponse>(
      `/compras/costos-destino/${id}/aplicar/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },

  async anular(id: string): Promise<CostoDestino> {
    return post<CostoDestino>(`/compras/costos-destino/${id}/anular/`, {});
  },
};

export const threeWayMatchingService = {
  async listarFacturasCompra(): Promise<FacturaCompra[]> {
    const raw = await get<PaginatedResponse<FacturaCompra> | FacturaCompra[]>('/compras/facturas-compra/');
    return toList(raw);
  },

  async listarRecepcionesMercancia(): Promise<RecepcionMercancia[]> {
    const raw = await get<PaginatedResponse<RecepcionMercancia> | RecepcionMercancia[]>(
      '/compras/recepciones-mercancia/',
    );
    return toList(raw);
  },

  async validar(
    facturaId: string,
    payload?: { tolerancia_cantidad_pct?: string; tolerancia_precio_pct?: string },
  ): Promise<ThreeWayMatchingResponse> {
    return post<ThreeWayMatchingResponse>(
      `/compras/facturas-compra/${facturaId}/validar-three-way-matching/`,
      (payload ?? {}) as unknown as Record<string, unknown>,
    );
  },
};

export const transferenciasTransitoService = {
  async listPaginated(filtros?: {
    estado?: string;
    ambito?: string;
    search?: string;
    page?: number;
  }): Promise<PaginatedResponse<TransferenciaTransito>> {
    const raw = await get<PaginatedResponse<TransferenciaTransito> | TransferenciaTransito[]>(
      `/almacenes/transferencias-transito/${buildFilterQs(filtros)}`,
    );
    return normalizePaginated(raw);
  },

  async despachar(payload: DespacharTransferenciaTransitoPayload): Promise<TransferenciaTransito> {
    return post<TransferenciaTransito>(
      '/almacenes/transferencias-transito/despachar/',
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },

  async recibir(
    id: string,
    payload?: { cantidades_recibidas?: Record<string, string>; observaciones?: string },
  ): Promise<RecibirTransferenciaTransitoResponse> {
    return post<RecibirTransferenciaTransitoResponse>(
      `/almacenes/transferencias-transito/${id}/recibir/`,
      (payload ?? {}) as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },

  async cancelar(id: string): Promise<TransferenciaTransito> {
    return post<TransferenciaTransito>(`/almacenes/transferencias-transito/${id}/cancelar/`, {});
  },
};

export const conteosInventarioService = {
  async listPaginated(filtros?: {
    estado?: string;
    ambito?: string;
    search?: string;
    page?: number;
  }): Promise<PaginatedResponse<ConteoInventario>> {
    const raw = await get<PaginatedResponse<ConteoInventario> | ConteoInventario[]>(
      `/inventario/conteos-inventario/${buildFilterQs(filtros)}`,
    );
    return normalizePaginated(raw);
  },

  async create(payload: CrearConteoInventarioPayload): Promise<ConteoInventario> {
    return post<ConteoInventario>(
      '/inventario/conteos-inventario/',
      payload as unknown as Record<string, unknown>,
    );
  },

  async escanear(
    id: string,
    payload: {
      codigo: string;
      cantidad?: string;
      modo?: 'INCREMENTAL' | 'REEMPLAZAR';
      variante?: string | null;
      ubicacion?: string | null;
      observaciones?: string;
    },
  ): Promise<LineaConteoInventario> {
    return post<LineaConteoInventario>(
      `/inventario/conteos-inventario/${id}/escanear/`,
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: resolveIdempotencyKey('inventario:conteo-escanear') } },
    );
  },

  async enviarAprobacion(id: string): Promise<ConteoInventario> {
    return post<ConteoInventario>(`/inventario/conteos-inventario/${id}/enviar-aprobacion/`, {});
  },

  async aprobarAplicar(id: string): Promise<AprobarAplicarConteoResponse> {
    return post<AprobarAplicarConteoResponse>(
      `/inventario/conteos-inventario/${id}/aprobar-aplicar/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },

  async anular(id: string): Promise<ConteoInventario> {
    return post<ConteoInventario>(`/inventario/conteos-inventario/${id}/anular/`, {});
  },
};
