import { get, post, patch, del } from './api';
import { D } from '../lib/decimal';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';
import { getScopedIdempotencyKey } from '../lib/domainOutbox';
import { toList, type PaginatedResponse } from '../utils/api';

// ── Types ──────────────────────────────────────────────────────────────────

export type MetodoValoracion = 'PROMEDIO' | 'FIFO';
export type EstrategiaSalida = 'FIFO' | 'FEFO';

export interface Producto {
  id_producto: string;
  id_empresa: string;
  nombre_producto: string;
  sku: string | null;
  codigo_barras?: string | null;
  descripcion: string | null;
  tipo_producto: string;
  maneja_lotes: boolean;
  maneja_seriales: boolean;
  requiere_serial?: boolean;
  estrategia_salida?: EstrategiaSalida;
  es_vendible?: boolean;
  es_comprable?: boolean;
  costo_promedio: string;
  costo_reposicion_usd?: string | null;
  margen_minimo_pct?: string;
  margen_alerta_pct?: string;
  metodo_valoracion: MetodoValoracion;
  precio_venta_sugerido: string;
  punto_reorden: string | null;
  id_categoria: string;
  id_unidad_medida_base: string;
  id_moneda_precio: string;
  nombre_categoria: string | null;
  nombre_unidad_medida: string | null;
  activo: boolean;
}

/**
 * Payload de escritura de Producto: whitelist explícita de campos editables
 * (CTF-005, defensa en profundidad CWE-915). Los montos viajan como string para
 * no perder precisión del DecimalField del backend (R-CODE-4).
 */
export interface ProductoPayload {
  id_empresa: string;
  nombre_producto: string;
  sku: string | null;
  codigo_barras?: string | null;
  descripcion?: string | null;
  id_categoria: string;
  id_unidad_medida_base: string;
  tipo_producto: string;
  maneja_lotes: boolean;
  maneja_seriales: boolean;
  requiere_serial?: boolean;
  estrategia_salida?: EstrategiaSalida;
  es_vendible?: boolean;
  es_comprable?: boolean;
  costo_promedio: string;
  costo_reposicion_usd?: string | null;
  margen_minimo_pct?: string;
  margen_alerta_pct?: string;
  precio_venta_sugerido: string;
  punto_reorden: string | null;
  metodo_valoracion: MetodoValoracion;
  id_moneda_precio: string;
}

export interface CategoriaProducto {
  id_categoria_producto: string;
  nombre_categoria: string;
}

export interface UnidadMedida {
  id_unidad_medida: string;
  nombre: string;
  abreviatura: string;
}

export interface StockActual {
  id_stock_actual: string;
  id_empresa: string;
  id_producto: string;
  id_almacen: string;
  cantidad_disponible: string;
  cantidad_comprometida: string;
  cantidad_libre?: string;
  cantidad_en_transito: string;
  cantidad_minima: string;
  cantidad_maxima: string;
  fecha_ultima_actualizacion: string;
  producto_nombre: string | null;
  almacen_nombre: string | null;
}

export interface MovimientoInventario {
  id_movimiento_inventario: string;
  id_empresa: string;
  fecha_hora_movimiento: string;
  tipo_movimiento: string;
  id_producto: string;
  id_almacen_origen: string | null;
  id_almacen_destino: string | null;
  cantidad: string;
  costo_unitario_movimiento: string | null;
  observaciones: string | null;
  producto_nombre: string | null;
  almacen_origen_nombre: string | null;
  almacen_destino_nombre: string | null;
  fecha_creacion: string;
}

export interface KardexEntry {
  fecha_hora_movimiento: string;
  tipo_movimiento: string;
  cantidad: string;
  costo_unitario_movimiento: string | null;
  observaciones: string | null;
  almacen_origen_nombre: string | null;
  almacen_destino_nombre: string | null;
}

/** Forma cruda de cada ítem de `{kardex: [...]}` que devuelve el backend. */
interface KardexItemApi {
  id_movimiento: string;
  fecha_hora: string;
  tipo_movimiento: string;
  cantidad: string;
  delta: string;
  almacen_origen: string | null;
  almacen_destino: string | null;
  costo_unitario: string | null;
  saldo_anterior: string;
  saldo_posterior: string;
  observaciones: string | null;
}

interface KardexResponseApi {
  producto_id: string;
  producto_nombre: string;
  almacen_id: string | null;
  saldo_final: string;
  kardex: KardexItemApi[];
}

export interface AjusteInventarioPayload {
  id_empresa: string;
  id_producto: string;
  id_almacen_destino?: string;
  id_almacen_origen?: string;
  tipo_movimiento: 'AJUSTE';
  cantidad: string;
  fecha_hora_movimiento: string;
  observaciones?: string;
  costo_unitario_movimiento?: string;
  ambito?: 'FISCAL' | 'GERENCIAL';
  numero_lote?: string;
  fecha_fabricacion?: string | null;
  fecha_vencimiento?: string | null;
}

// Normalización de respuestas paginadas: ver `toList` en utils/api.

// ── Stock Actual ───────────────────────────────────────────────────────────

export const stockActualService = {
  getAll: async (params?: { empresa?: string; producto?: string; almacen?: string }): Promise<StockActual[]> => {
    const qs = new URLSearchParams();
    if (params?.empresa) qs.set('empresa', params.empresa);
    if (params?.producto) qs.set('producto', params.producto);
    if (params?.almacen) qs.set('almacen', params.almacen);
    // Recorre todas las páginas: el filtro "Buscar producto…" de Stock Actual es
    // client-side, así que necesita TODO el stock, no sólo los 20 primeros.
    const acumulado: StockActual[] = [];
    for (let page = 1; page <= 50; page++) {
      qs.set('page', String(page));
      qs.set('page_size', '500');
      const response = await get<PaginatedResponse<StockActual> | StockActual[]>(
        `/inventario/stock-actual/?${qs.toString()}`
      );
      acumulado.push(...toList<StockActual>(response));
      const next = Array.isArray(response) ? null : (response.next ?? null);
      if (!next) break;
    }
    return acumulado;
  },

  /** Stock por debajo de la cantidad mínima (alertas) */
  getBajoMinimo: async (empresaId?: string): Promise<StockActual[]> => {
    const all = await stockActualService.getAll(empresaId ? { empresa: empresaId } : undefined);
    return all.filter(
      (s) => D(s.cantidad_disponible).lessThan(D(s.cantidad_minima)) && D(s.cantidad_minima).greaterThan(0)
    );
  },
};

// ── Productos ──────────────────────────────────────────────────────────────

export const productoInventarioService = {
  getAll: async (params?: { empresa?: string }): Promise<Producto[]> => {
    // Recorre TODAS las páginas: los selectores (p. ej. "Producto a fabricar"
    // del BOM) necesitan el catálogo completo. Con sólo la página 1 (20 ítems),
    // una empresa con muchos productos no podría seleccionar los más recientes.
    const base = `/inventario/productos/${params?.empresa ? `?empresa=${params.empresa}&` : '?'}`;
    const acumulado: Producto[] = [];
    for (let page = 1; page <= 50; page++) {
      const response = await get<PaginatedResponse<Producto> | Producto[]>(`${base}page=${page}&page_size=500`);
      acumulado.push(...toList<Producto>(response));
      const next = Array.isArray(response) ? null : (response.next ?? null);
      if (!next) break;
    }
    return acumulado;
  },

  getById: async (id: string): Promise<Producto> => {
    return get<Producto>(`/inventario/productos/${id}/`);
  },

  buscarPorBarcode: async (codigo: string, empresaId?: string): Promise<Producto> => {
    const qs = new URLSearchParams({ codigo: codigo.trim() });
    if (empresaId) qs.set('empresa', empresaId);
    return get<Producto>(`/inventario/productos/buscar-barcode/?${qs.toString()}`);
  },

  create: async (payload: ProductoPayload): Promise<Producto> =>
    post<Producto>('/inventario/productos/', payload as unknown as Record<string, unknown>),

  update: async (id: string, payload: ProductoPayload): Promise<Producto> =>
    patch<Producto>(`/inventario/productos/${id}/`, payload as unknown as Record<string, unknown>),

  remove: async (id: string): Promise<void> => {
    await del<void>(`/inventario/productos/${id}/`);
  },

  getKardex: async (
    productoId: string,
    params?: { almacen?: string; fecha_desde?: string; fecha_hasta?: string }
  ): Promise<MovimientoInventario[]> => {
    const qs = new URLSearchParams();
    if (params?.almacen) qs.set('almacen', params.almacen);
    if (params?.fecha_desde) qs.set('fecha_desde', params.fecha_desde);
    if (params?.fecha_hasta) qs.set('fecha_hasta', params.fecha_hasta);
    const query = qs.toString();
    // Gap E2E (PR #76): el backend NO devuelve una lista paginada sino
    // `{kardex: [...]}` con nombres de campo propios; normalizamos aquí a la
    // forma MovimientoInventario que consume la UI (antes siempre quedaba []).
    const response = await get<
      KardexResponseApi | PaginatedResponse<MovimientoInventario> | MovimientoInventario[]
    >(`/inventario/productos/${productoId}/kardex/${query ? '?' + query : ''}`);
    if (response && typeof response === 'object' && 'kardex' in response) {
      return response.kardex.map((item) => ({
        id_movimiento_inventario: item.id_movimiento,
        id_empresa: '',
        fecha_hora_movimiento: item.fecha_hora,
        tipo_movimiento: item.tipo_movimiento,
        id_producto: response.producto_id,
        id_almacen_origen: null,
        id_almacen_destino: null,
        cantidad: item.cantidad,
        costo_unitario_movimiento: item.costo_unitario,
        observaciones: item.observaciones,
        producto_nombre: response.producto_nombre,
        almacen_origen_nombre: item.almacen_origen,
        almacen_destino_nombre: item.almacen_destino,
        fecha_creacion: item.fecha_hora,
      }));
    }
    return toList<MovimientoInventario>(response);
  },
};

// ── Catálogos (categorías / unidades) ────────────────────────────────────────

export const categoriasProductoService = {
  getAll: async (): Promise<CategoriaProducto[]> => {
    // Recorre todas las páginas para que el catálogo de categorías esté completo
    // en los selectores (no sólo los 20 primeros).
    const acumulado: CategoriaProducto[] = [];
    for (let page = 1; page <= 50; page++) {
      const r = await get<PaginatedResponse<CategoriaProducto> | CategoriaProducto[]>(
        `/inventario/categorias-producto/?page=${page}`,
      );
      acumulado.push(...toList<CategoriaProducto>(r));
      const next = Array.isArray(r) ? null : (r.next ?? null);
      if (!next) break;
    }
    return acumulado;
  },
};

export const unidadesMedidaService = {
  getAll: async (): Promise<UnidadMedida[]> => {
    // Recorre todas las páginas: los selectores de unidad (p. ej. el componente
    // del BOM) necesitan el catálogo completo, no sólo los 20 primeros.
    const acumulado: UnidadMedida[] = [];
    for (let page = 1; page <= 50; page++) {
      const r = await get<PaginatedResponse<UnidadMedida> | UnidadMedida[]>(
        `/inventario/unidades-medida/?page=${page}`,
      );
      acumulado.push(...toList<UnidadMedida>(r));
      const next = Array.isArray(r) ? null : (r.next ?? null);
      if (!next) break;
    }
    return acumulado;
  },
};

// ── Movimientos ────────────────────────────────────────────────────────────

export const movimientoService = {
  registrarAjuste: async (payload: AjusteInventarioPayload): Promise<MovimientoInventario> => {
    const idempotencyKey = getScopedIdempotencyKey('inventario:ajuste');
    if (idempotencyKey) {
      return post<MovimientoInventario>('/inventario/movimientos-inventario/', payload as unknown as Record<string, unknown>, {
        headers: { [IDEMPOTENCY_HEADER]: idempotencyKey },
      });
    }
    return post<MovimientoInventario>('/inventario/movimientos-inventario/', payload as unknown as Record<string, unknown>);
  },
};

// ── Operaciones con stepper (recepciones / entregas) ─────────────────────────

export interface OperacionPaso {
  id_operacion_paso: string;
  secuencia: number;
  nombre_paso: string;
  confirmado: boolean;
  fecha_confirmacion: string | null;
}

export interface OperacionLinea {
  id_linea: string;
  id_producto: string;
  producto_nombre?: string;
  cantidad: string;
  costo_unitario: string | null;
  numero_lote?: string | null;
  fecha_fabricacion?: string | null;
  fecha_vencimiento?: string | null;
  seriales_json?: string[];
}

export type TipoOperacion = 'RECEPCION' | 'ENTREGA';
export type EstadoOperacion = 'EN_PROCESO' | 'COMPLETADA' | 'CANCELADA';

export interface OperacionInventario {
  id_operacion: string;
  numero: string;
  tipo_operacion: TipoOperacion;
  origen_tipo: string;
  origen_id: string | null;
  id_almacen: string;
  id_almacen_contraparte: string | null;
  estado: EstadoOperacion;
  motivo: string;
  fecha: string;
  pasos: OperacionPaso[];
  lineas: OperacionLinea[];
}

export interface CrearOperacionLinea {
  producto: string;
  variante?: string | null;
  cantidad: string;
  costo_unitario?: string | null;
  numero_lote?: string | null;
  fecha_fabricacion?: string | null;
  fecha_vencimiento?: string | null;
  seriales_json?: string[];
}

export interface CrearOperacionPayload {
  almacen: string;
  origen_tipo: string;
  origen_id?: string | null;
  almacen_contraparte?: string | null;
  motivo?: string;
  lineas: CrearOperacionLinea[];
}

function operacionService(base: 'recepciones' | 'entregas') {
  return {
    list: async (): Promise<OperacionInventario[]> => {
      const r = await get<PaginatedResponse<OperacionInventario> | OperacionInventario[]>(
        `/inventario/${base}/`,
      );
      return toList(r);
    },
    create: async (payload: CrearOperacionPayload): Promise<OperacionInventario> =>
      post<OperacionInventario>(`/inventario/${base}/`, payload as unknown as Record<string, unknown>),
    confirmStep: async (opId: string, stepId: string): Promise<OperacionInventario> =>
      post<OperacionInventario>(`/inventario/${base}/${opId}/step/${stepId}/confirm/`, {}),
  };
}

export const recepcionesService = operacionService('recepciones');
export const entregasService = operacionService('entregas');

// ── Pasos de operación (configuración por almacén) ───────────────────────────

export interface PasoOperacion {
  id_paso_operacion: string;
  id_empresa: string;
  id_almacen: string;
  tipo_operacion: TipoOperacion;
  nombre_paso: string;
  secuencia: number;
  activo: boolean;
}

export interface CrearPasoPayload {
  id_empresa: string;
  id_almacen: string;
  tipo_operacion: TipoOperacion;
  nombre_paso: string;
  secuencia: number;
}

export const pasosOperacionService = {
  list: async (almacen: string, tipo: TipoOperacion): Promise<PasoOperacion[]> => {
    const r = await get<PaginatedResponse<PasoOperacion> | PasoOperacion[]>(
      `/inventario/pasos-operacion/?almacen=${almacen}&tipo_operacion=${tipo}`,
    );
    return toList(r);
  },
  create: async (payload: CrearPasoPayload): Promise<PasoOperacion> =>
    post<PasoOperacion>('/inventario/pasos-operacion/', payload as unknown as Record<string, unknown>),
  remove: async (id: string): Promise<void> => {
    await del<void>(`/inventario/pasos-operacion/${id}/`);
  },
};

// ── Reporte de valoración ────────────────────────────────────────────────────

export interface ValoracionFila {
  producto_id: string;
  producto: string;
  almacen_id: string;
  almacen: string;
  metodo: string;
  cantidad: string;
  valor_total: string;
  costo_promedio: string;
}

export const reportesInventarioService = {
  valoracion: async (params?: { producto?: string; almacen?: string }): Promise<ValoracionFila[]> => {
    const qs = new URLSearchParams();
    if (params?.producto) qs.set('producto', params.producto);
    if (params?.almacen) qs.set('almacen', params.almacen);
    const q = qs.toString();
    const r = await get<{ valoracion: ValoracionFila[] }>(
      `/inventario/reportes/valoracion/${q ? `?${q}` : ''}`,
    );
    return r.valoracion ?? [];
  },
};

// ── Requisiciones internas de consumo ────────────────────────────────────────

export interface DetalleRequisicionInterna {
  id_detalle?: string;
  id_producto: string;
  producto_nombre?: string;
  producto_sku?: string | null;
  id_variante?: string | null;
  cantidad_solicitada: string;
  cantidad_despachada?: string;
}

export type EstadoRequisicionInterna = 'BORRADOR' | 'APROBADA' | 'DESPACHADA' | 'CANCELADA';

export interface RequisicionInterna {
  id_requisicion: string;
  id_empresa: string;
  numero_requisicion: string;
  id_almacen_origen: string;
  almacen_origen_nombre?: string;
  id_departamento_destino?: string | null;
  departamento_nombre?: string | null;
  solicitado_por?: string;
  solicitado_por_nombre?: string;
  aprobado_por?: string | null;
  estado: EstadoRequisicionInterna;
  fecha_solicitud: string;
  fecha_aprobacion?: string | null;
  observaciones?: string;
  detalles: DetalleRequisicionInterna[];
}

export interface CrearRequisicionInternaPayload {
  id_almacen_origen: string;
  id_departamento_destino?: string | null;
  observaciones?: string;
  detalles: Array<{
    id_producto: string;
    id_variante?: string | null;
    cantidad_solicitada: string;
  }>;
}

export const requisicionInternaService = {
  list: async (params?: { estado?: string }): Promise<RequisicionInterna[]> => {
    const qs = params?.estado ? `?estado=${encodeURIComponent(params.estado)}` : '';
    const r = await get<PaginatedResponse<RequisicionInterna> | RequisicionInterna[]>(
      `/inventario/requisiciones-internas/${qs}`,
    );
    return toList(r);
  },
  create: async (payload: CrearRequisicionInternaPayload): Promise<RequisicionInterna> =>
    post<RequisicionInterna>(
      '/inventario/requisiciones-internas/',
      payload as unknown as Record<string, unknown>,
    ),
  aprobar: async (id: string): Promise<RequisicionInterna> =>
    post<RequisicionInterna>(
      `/inventario/requisiciones-internas/${id}/aprobar/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    ),
  despachar: async (id: string): Promise<RequisicionInterna> =>
    post<RequisicionInterna>(
      `/inventario/requisiciones-internas/${id}/despachar/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    ),
  cancelar: async (id: string): Promise<RequisicionInterna> =>
    post<RequisicionInterna>(
      `/inventario/requisiciones-internas/${id}/cancelar/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    ),
};
