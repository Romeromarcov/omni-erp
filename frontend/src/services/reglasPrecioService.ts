import { del, get, patch, post } from './api';
import { toList, type PaginatedResponse } from '../utils/api';

export type TipoFactorPrecio =
  | 'MONEDA_PAGO'
  | 'ZONA'
  | 'SEGMENTO'
  | 'VOLUMEN'
  | 'BRECHA_CAMBIARIA';

export type ModoCalculoPrecio = 'MULTIPLICADOR' | 'PORCENTAJE' | 'BRECHA_TASA';

export interface ReglaPrecioDinamico {
  id_regla: string;
  id_empresa: string;
  nombre: string;
  codigo: string;
  tipo_factor: TipoFactorPrecio;
  tipo_factor_display?: string;
  clave_condicion: string;
  categoria?: string | null;
  producto?: string | null;
  cantidad_minima: string;
  modo_calculo: ModoCalculoPrecio;
  modo_calculo_display?: string;
  valor_factor: string;
  codigo_tipo_tasa_referencia: string;
  prioridad: number;
  acumulable: boolean;
  vigente_desde?: string | null;
  vigente_hasta?: string | null;
  activo: boolean;
  fecha_creacion: string;
}

export interface ReglaPrecioDinamicoPayload {
  nombre: string;
  codigo: string;
  tipo_factor: TipoFactorPrecio;
  clave_condicion?: string;
  categoria?: string | null;
  producto?: string | null;
  cantidad_minima?: string;
  modo_calculo: ModoCalculoPrecio;
  valor_factor: string;
  codigo_tipo_tasa_referencia?: string;
  prioridad?: number;
  acumulable?: boolean;
  vigente_desde?: string | null;
  vigente_hasta?: string | null;
  activo?: boolean;
}

export interface CotizarPrecioDinamicoPayload {
  id_producto: string;
  cantidad?: string;
  moneda_pago?: string;
  id_contacto?: string | null;
  zona?: string;
  segmento?: string;
  fecha?: string | null;
  tipo_tasa_referencia?: string;
}

export interface EquivalenciasCotizacion {
  moneda_base_iso: string;
  monto_base: string | null;
  moneda_pais_iso: string;
  monto_pais_fiscal: string | null;
  moneda_referencia_iso: string;
  monto_referencia: string | null;
}

export interface ReglaAplicadaCotizacion {
  id_regla?: string;
  codigo: string;
  nombre: string;
  tipo_factor?: string;
  modo_calculo?: string;
  delta_pct?: string;
  [key: string]: unknown;
}

export interface CotizarPrecioDinamicoResponse {
  producto_id: string;
  cantidad: string;
  moneda_pago: string;
  zona: string;
  segmento: string;
  precio_base: string;
  precio_final: string;
  total_linea: string;
  precio_minimo_aplicado: boolean;
  descuento_recargo_pct: string;
  brecha_cambiaria_pct: string | null;
  reglas_aplicadas: ReglaAplicadaCotizacion[];
  equivalencias: EquivalenciasCotizacion | null;
}

function normalizePaginated<T>(resp: PaginatedResponse<T> | T[]): PaginatedResponse<T> {
  if (resp && typeof resp === 'object' && 'results' in resp) {
    return resp;
  }
  const arr = toList<T>(resp);
  return { count: arr.length, next: null, previous: null, results: arr };
}

const BASE = '/ventas/reglas-precio-dinamico';

export const reglasPrecioService = {
  async listPaginated(params?: {
    tipo_factor?: string;
    modo_calculo?: string;
    activo?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<ReglaPrecioDinamico>> {
    const qs = new URLSearchParams();
    if (params?.tipo_factor) qs.set('tipo_factor', params.tipo_factor);
    if (params?.modo_calculo) qs.set('modo_calculo', params.modo_calculo);
    if (params?.activo) qs.set('activo', params.activo);
    if (params?.search) qs.set('search', params.search);
    if (params?.page) qs.set('page', String(params.page));
    qs.set('page_size', String(params?.page_size ?? 20));
    const resp = await get<PaginatedResponse<ReglaPrecioDinamico> | ReglaPrecioDinamico[]>(
      `${BASE}/?${qs.toString()}`,
    );
    return normalizePaginated(resp);
  },

  async create(payload: ReglaPrecioDinamicoPayload): Promise<ReglaPrecioDinamico> {
    return post<ReglaPrecioDinamico>(`${BASE}/`, payload as unknown as Record<string, unknown>);
  },

  async update(
    id: string,
    payload: Partial<ReglaPrecioDinamicoPayload>,
  ): Promise<ReglaPrecioDinamico> {
    return patch<ReglaPrecioDinamico>(
      `${BASE}/${id}/`,
      payload as unknown as Record<string, unknown>,
    );
  },

  async delete(id: string): Promise<void> {
    await del<void>(`${BASE}/${id}/`);
  },

  async cotizar(payload: CotizarPrecioDinamicoPayload): Promise<CotizarPrecioDinamicoResponse> {
    return post<CotizarPrecioDinamicoResponse>(
      `${BASE}/cotizar/`,
      payload as unknown as Record<string, unknown>,
    );
  },
};
