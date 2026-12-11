/**
 * Servicio Frontend para el Motor Universal Declarativo de Reportes Dinámicos IA
 * y Suscripciones Programadas por Correo (Plan 12 Ola D).
 */
import { del, fetchBlob, get, patch, post } from './api';
import { toList, type PaginatedResponse } from '../utils/api';

export type FormatoReporte = 'XLSX' | 'PDF' | 'CSV' | 'XML';
export type OrientacionPdfReporte = 'AUTO' | 'PORTRAIT' | 'LANDSCAPE';
export type CategoriaReporte =
  | 'VENTAS'
  | 'FINANZAS'
  | 'CXC'
  | 'INVENTARIO'
  | 'COMPRAS'
  | 'FISCAL'
  | 'DESPACHO'
  | 'NOMINA'
  | 'GENERAL';
export type FrecuenciaSuscripcion = 'DIARIA' | 'SEMANAL' | 'QUINCENAL' | 'MENSUAL';

export interface ColumnaReporteDef {
  id?: string;
  campo: string;
  etiqueta: string;
  tipo_formato: 'texto' | 'numero' | 'moneda' | 'porcentaje' | 'fecha' | 'booleano';
  agregacion: 'ninguna' | 'suma' | 'promedio' | 'conteo' | 'min' | 'max';
  formula_ast?: string;
}

export interface ParametroReporteDef {
  nombre: string;
  etiqueta: string;
  tipo:
    | 'fecha'
    | 'rango_fechas'
    | 'preset_fecha'
    | 'texto'
    | 'numero'
    | 'booleano'
    | 'seleccion'
    | 'uuid';
  campo_destino: string;
  operador:
    | 'eq'
    | 'neq'
    | 'gt'
    | 'gte'
    | 'lt'
    | 'lte'
    | 'icontains'
    | 'in'
    | 'between'
    | 'isnull';
  obligatorio?: boolean;
  valor_defecto?: unknown;
  opciones?: string[];
}

export interface FiltroFijoReporteDef {
  campo: string;
  operador: string;
  valor: unknown;
}

export interface DefinicionReporteJson {
  columnas: ColumnaReporteDef[];
  parametros?: ParametroReporteDef[];
  filtros_fijos?: FiltroFijoReporteDef[];
  agrupaciones?: string[];
  ordenamiento?: Array<{ campo: string; direccion: 'asc' | 'desc' }>;
  limite_filas?: number;
}

export interface ReporteDinamico {
  id_reporte: string;
  id_empresa: string;
  codigo: string;
  nombre: string;
  descripcion: string;
  categoria: CategoriaReporte;
  modelo_base: string;
  definicion_json: DefinicionReporteJson;
  formato_defecto: FormatoReporte;
  orientacion_pdf: OrientacionPdfReporte;
  es_plantilla_sistema: boolean;
  creado_por?: string | null;
  activo: boolean;
  fecha_creacion?: string;
  fecha_actualizacion?: string;
}

export interface ReporteDinamicoPayload {
  codigo: string;
  nombre: string;
  descripcion?: string;
  categoria?: CategoriaReporte;
  modelo_base: string;
  definicion_json: DefinicionReporteJson;
  formato_defecto?: FormatoReporte;
  orientacion_pdf?: OrientacionPdfReporte;
  activo?: boolean;
}

export interface CampoCatalogoModelo {
  campo: string;
  etiqueta: string;
  tipo_formato: ColumnaReporteDef['tipo_formato'];
}

export interface ModeloCatalogoReporte {
  modelo_base: string;
  etiqueta: string;
  categoria: CategoriaReporte;
  modulo_requerido: string;
  campo_fecha_defecto: string;
  campos: CampoCatalogoModelo[];
}

export interface PresetFechaItem {
  codigo: string;
  etiqueta: string;
}

export interface CatalogoModelosReporteResponse {
  modelos: ModeloCatalogoReporte[];
  presets_fecha: PresetFechaItem[];
  formatos: FormatoReporte[];
}

export interface FilaEstructuradaReporte {
  estilo: 'grupo' | 'normal' | 'subtotal' | 'total';
  nivel?: number;
  etiqueta?: string;
  valores: Array<string | number | boolean | null>;
}

export interface ResultadoEjecucionReporte {
  columnas: ColumnaReporteDef[];
  filas: Array<Record<string, unknown>>;
  filas_estructuradas: FilaEstructuradaReporte[];
  grupos: Array<Record<string, unknown>>;
  subtotales: Array<{ grupo: string; nivel: number; totales: Record<string, unknown> }>;
  totales_generales: Record<string, unknown>;
  total_filas: number;
  truncado: boolean;
  metadatos: {
    empresa_id: string;
    empresa_nombre: string;
    reporte_id: string;
    reporte_codigo: string;
    reporte_nombre: string;
    modelo_base: string;
    modulo_requerido: string;
    generado_en: string;
    zona_horaria: string;
    parametros_aplicados: Array<{ nombre: string; etiqueta: string; valor: string }>;
    agrupaciones: string[];
  };
}

export interface SuscripcionReporte {
  id_suscripcion: string;
  id_empresa: string;
  reporte: string;
  reporte_nombre?: string;
  nombre: string;
  frecuencia: FrecuenciaSuscripcion;
  hora_envio: number;
  minuto_envio: number;
  dia_semana?: number | null;
  dia_mes?: number | null;
  formato: FormatoReporte;
  parametros_valores: Record<string, unknown>;
  destinatarios_emails: string[];
  enviar_si_vacio: boolean;
  ultima_ejecucion_en?: string | null;
  proxima_ejecucion_en?: string | null;
  ultimo_estado?: string;
  ultimo_error?: string;
  activo: boolean;
}

export interface SuscripcionReportePayload {
  reporte: string;
  nombre: string;
  frecuencia: FrecuenciaSuscripcion;
  hora_envio?: number;
  minuto_envio?: number;
  dia_semana?: number | null;
  dia_mes?: number | null;
  formato: FormatoReporte;
  parametros_valores?: Record<string, unknown>;
  destinatarios_emails: string[];
  enviar_si_vacio?: boolean;
  activo?: boolean;
}

const BASE_REP = '/personalizacion/reportes-dinamicos';
const BASE_SUSC = '/personalizacion/suscripciones-reportes';

export const reportesDinamicosService = {
  getAll: async (): Promise<ReporteDinamico[]> => {
    const res = await get<PaginatedResponse<ReporteDinamico> | ReporteDinamico[]>(`${BASE_REP}/`);
    return toList<ReporteDinamico>(res);
  },

  getById: async (id: string): Promise<ReporteDinamico> =>
    get<ReporteDinamico>(`${BASE_REP}/${id}/`),

  create: async (payload: ReporteDinamicoPayload): Promise<ReporteDinamico> =>
    post<ReporteDinamico>(`${BASE_REP}/`, payload),

  update: async (
    id: string,
    payload: Partial<ReporteDinamicoPayload>,
  ): Promise<ReporteDinamico> => patch<ReporteDinamico>(`${BASE_REP}/${id}/`, payload),

  remove: async (id: string): Promise<void> => {
    await del<void>(`${BASE_REP}/${id}/`);
  },

  catalogoModelos: async (): Promise<CatalogoModelosReporteResponse> =>
    get<CatalogoModelosReporteResponse>(`${BASE_REP}/catalogo-modelos/`),

  cargarPlantillas: async (): Promise<{
    creados: string[];
    actualizados: string[];
    total_disponibles: number;
  }> => post(`${BASE_REP}/cargar-plantillas/`, {}),

  ejecutar: async (
    id: string,
    parametrosValores?: Record<string, unknown>,
    usarCache = true,
  ): Promise<ResultadoEjecucionReporte> =>
    post<ResultadoEjecucionReporte>(`${BASE_REP}/${id}/ejecutar/`, {
      parametros_valores: parametrosValores ?? {},
      usar_cache: usarCache,
    }),

  previsualizarDefinicion: async (payload: {
    modelo_base: string;
    definicion_json: DefinicionReporteJson;
    parametros_valores?: Record<string, unknown>;
  }): Promise<ResultadoEjecucionReporte> =>
    post<ResultadoEjecucionReporte>(`${BASE_REP}/previsualizar-definicion/`, payload),

  exportarBinario: async (
    id: string,
    formato: FormatoReporte,
    parametrosValores?: Record<string, unknown>,
  ): Promise<Blob> =>
    fetchBlob(`${BASE_REP}/${id}/exportar/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        formato,
        parametros_valores: parametrosValores ?? {},
      }),
    }),

  exportarDefinicionJson: async (id: string): Promise<Blob> =>
    fetchBlob(`${BASE_REP}/${id}/exportar-definicion/`),

  importarDefinicionJson: async (
    definicion: Record<string, unknown>,
    sobrescribir = false,
  ): Promise<ReporteDinamico> =>
    post<ReporteDinamico>(`${BASE_REP}/importar-definicion/`, {
      definicion,
      sobrescribir,
    }),
};

export const suscripcionesReportesService = {
  getAll: async (reporteId?: string): Promise<SuscripcionReporte[]> => {
    const qs = new URLSearchParams();
    if (reporteId) qs.set('reporte', reporteId);
    const query = qs.toString();
    const res = await get<PaginatedResponse<SuscripcionReporte> | SuscripcionReporte[]>(
      `${BASE_SUSC}/${query ? '?' + query : ''}`,
    );
    return toList<SuscripcionReporte>(res);
  },

  create: async (payload: SuscripcionReportePayload): Promise<SuscripcionReporte> =>
    post<SuscripcionReporte>(`${BASE_SUSC}/`, payload),

  update: async (
    id: string,
    payload: Partial<SuscripcionReportePayload>,
  ): Promise<SuscripcionReporte> => patch<SuscripcionReporte>(`${BASE_SUSC}/${id}/`, payload),

  remove: async (id: string): Promise<void> => {
    await del<void>(`${BASE_SUSC}/${id}/`);
  },

  enviarAhora: async (
    id: string,
  ): Promise<{
    estado: string;
    enviado: boolean;
    total_filas: number;
    filename?: string;
  }> => post(`${BASE_SUSC}/${id}/enviar-ahora/`, {}),
};
