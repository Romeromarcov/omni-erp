import { get, post, postForm } from './api';
import { toList, type PaginatedResponse } from '../utils/api';

export interface ExtractoBancarioArchivo {
  id: string;
  id_empresa: string;
  id_cuenta_bancaria: string;
  formato_banco: string;
  nombre_archivo: string;
  sha256: string;
  tamano_bytes: number;
  moneda: string;
  fecha_desde: string | null;
  fecha_hasta: string | null;
  saldo_inicial: string | null;
  saldo_final: string | null;
  total_debitos: string;
  total_creditos: string;
  total_lineas: number;
  lineas_nuevas: number;
  lineas_duplicadas: number;
  cuadra: boolean;
  observaciones?: string;
  fecha_creacion: string;
}

export interface ImportarExtractoResponse {
  archivo: ExtractoBancarioArchivo;
  ya_existia_archivo: boolean;
  lineas_nuevas: number;
  lineas_duplicadas: number;
  cuadra: boolean;
  saltos: string[];
  avisos: string[];
}

export interface SaldoCuentaExtracto {
  cuenta_id: string;
  nombre_banco: string;
  numero_cuenta: string;
  moneda: string;
  fecha_corte: string | null;
  saldo: string | null;
  tasa_usd_ves: string | null;
  saldo_usd: string | null;
  saldo_ves: string | null;
  n_cortes: number;
  cortes_sin_cuadrar: number;
  alertas: string[];
}

export interface SaldosConsolidadosResponse {
  total_usd: string;
  total_ves: string;
  fechas_de_corte: string[];
  cuentas_sin_tasa: string[];
  cuentas: SaldoCuentaExtracto[];
  formatos_soportados: string[];
}

export type EstadoPropuestaConciliacion =
  | 'PENDIENTE'
  | 'APROBADA'
  | 'RECHAZADA'
  | 'CORREGIDA'
  | 'SIN_COINCIDENCIA';

export interface PropuestaConciliacionBancaria {
  id: string;
  id_empresa: string;
  id_movimiento_bancario: string;
  cuenta_bancaria_id: string;
  cuenta_nombre_banco: string;
  cuenta_numero: string;
  moneda: string;
  movimiento_fecha: string;
  movimiento_tipo: string;
  movimiento_monto: string;
  movimiento_referencia: string;
  movimiento_descripcion: string;
  movimiento_categoria?: string;
  tipo: string;
  regla: string;
  motivo: string;
  fuente_pago?: string;
  pago_nombre?: string;
  pago_socio?: string;
  cuenta_contable_codigo?: string;
  puntaje: string | number;
  estado: EstadoPropuestaConciliacion | string;
  ultimo_comentario?: string;
  decidida_por_username?: string;
  decidida_en?: string | null;
}

export interface GenerarPropuestasResponse {
  nuevas: number;
  actualizadas: number;
  ya_decididas: number;
  total_evaluados: number;
}

export type AccionDecisionPropuesta = 'APROBAR' | 'RECHAZAR' | 'CORREGIR' | 'REABRIR';

export interface DecisionPreconciliacionItem {
  id: string;
  id_propuesta: string;
  id_movimiento_bancario: string;
  movimiento_referencia: string;
  movimiento_descripcion: string;
  accion: string;
  comentario: string;
  usuario_nombre: string;
  fecha_decision: string;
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

const BASE = '/tesoreria';

export const bancosExtractosService = {
  async listarExtractos(filtros?: {
    empresa?: string;
    cuenta?: string;
    formato_banco?: string;
    page?: number;
  }): Promise<PaginatedResponse<ExtractoBancarioArchivo>> {
    const qs = new URLSearchParams();
    if (filtros?.empresa) qs.set('empresa', filtros.empresa);
    if (filtros?.cuenta) qs.set('cuenta', filtros.cuenta);
    if (filtros?.formato_banco) qs.set('formato_banco', filtros.formato_banco);
    if (filtros?.page && filtros.page > 1) qs.set('page', String(filtros.page));
    const query = qs.toString();
    const raw = await get<PaginatedResponse<ExtractoBancarioArchivo> | ExtractoBancarioArchivo[]>(
      `${BASE}/extractos-bancarios/${query ? '?' + query : ''}`,
    );
    return normalizePaginated(raw);
  },

  async importarExtracto(payload: {
    cuenta_bancaria: string;
    archivo: File;
    empresa?: string;
    formato_banco?: string;
  }): Promise<ImportarExtractoResponse> {
    const form = new FormData();
    form.append('cuenta_bancaria', payload.cuenta_bancaria);
    form.append('archivo', payload.archivo);
    if (payload.empresa) form.append('empresa', payload.empresa);
    if (payload.formato_banco) form.append('formato_banco', payload.formato_banco);
    return postForm<ImportarExtractoResponse>(`${BASE}/extractos-bancarios/importar/`, form);
  },

  async saldosConsolidados(filtros?: {
    empresa?: string;
    cuenta?: string;
  }): Promise<SaldosConsolidadosResponse> {
    const qs = new URLSearchParams();
    if (filtros?.empresa) qs.set('empresa', filtros.empresa);
    if (filtros?.cuenta) qs.set('cuenta', filtros.cuenta);
    const query = qs.toString();
    return get<SaldosConsolidadosResponse>(
      `${BASE}/extractos-bancarios/saldos-consolidados/${query ? '?' + query : ''}`,
    );
  },

  async listarPropuestas(filtros?: {
    empresa?: string;
    cuenta?: string;
    estado?: string;
    page?: number;
  }): Promise<PaginatedResponse<PropuestaConciliacionBancaria>> {
    const qs = new URLSearchParams();
    if (filtros?.empresa) qs.set('empresa', filtros.empresa);
    if (filtros?.cuenta) qs.set('cuenta', filtros.cuenta);
    if (filtros?.estado) qs.set('estado', filtros.estado);
    if (filtros?.page && filtros.page > 1) qs.set('page', String(filtros.page));
    const query = qs.toString();
    const raw = await get<PaginatedResponse<PropuestaConciliacionBancaria> | PropuestaConciliacionBancaria[]>(
      `${BASE}/propuestas-conciliacion/${query ? '?' + query : ''}`,
    );
    return normalizePaginated(raw);
  },

  async generarPropuestas(payload: {
    cuenta_bancaria: string;
    empresa?: string;
    desde?: string;
    hasta?: string;
    incluir_odoo?: boolean;
  }): Promise<GenerarPropuestasResponse> {
    return post<GenerarPropuestasResponse>(
      `${BASE}/propuestas-conciliacion/generar/`,
      payload as unknown as Record<string, unknown>,
    );
  },

  async decidirPropuesta(
    id: string,
    payload: {
      accion: AccionDecisionPropuesta;
      pago_nativo_id?: string | null;
      pago_externo_id?: string;
      pago_nombre?: string;
      cuenta_contable_id?: string | null;
      cuenta_contable_codigo?: string;
      comentario?: string;
    },
  ): Promise<PropuestaConciliacionBancaria> {
    return post<PropuestaConciliacionBancaria>(
      `${BASE}/propuestas-conciliacion/${id}/decidir/`,
      payload as unknown as Record<string, unknown>,
    );
  },

  async listarBitacora(filtros?: {
    empresa?: string;
    propuesta?: string;
    accion?: string;
  }): Promise<DecisionPreconciliacionItem[]> {
    const qs = new URLSearchParams();
    if (filtros?.empresa) qs.set('empresa', filtros.empresa);
    if (filtros?.propuesta) qs.set('propuesta', filtros.propuesta);
    if (filtros?.accion) qs.set('accion', filtros.accion);
    const query = qs.toString();
    const raw = await get<PaginatedResponse<DecisionPreconciliacionItem> | DecisionPreconciliacionItem[]>(
      `${BASE}/propuestas-conciliacion/bitacora/${query ? '?' + query : ''}`,
    );
    return toList<DecisionPreconciliacionItem>(raw);
  },
};
