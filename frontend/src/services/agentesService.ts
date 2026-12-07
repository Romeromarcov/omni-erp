/**
 * Servicio del módulo de Agentes IA (M9 / Plan 05 P2-2).
 *
 * Cablea:
 *   - CRUD de predicciones (`/api/agentes/predicciones/`) y sus acciones custom
 *     (sugerencias activas, responder/evaluar, métricas del clasificador y disparo
 *     asíncrono vía Celery con HTTP 202 Accepted).
 *   - Consulta de ejecuciones (`/api/agentes/ejecuciones/`) y helper de polling
 *     cancelable con `AbortSignal`.
 *
 * El aislamiento multi-tenant lo aplica el backend; el front no envía `id_empresa`.
 * Cada payload se construye con whitelist explícita de campos (CTF-005 / CWE-915).
 */
import { get, post, patch, del } from './api';
import { toList, type PaginatedResponse } from '../utils/api';

// ── Choices (espejo de AGENTE_CHOICES / RESULTADO_CHOICES / ESTADO_CHOICES) ────

/** Identificadores de agente (espejo de PrediccionAgente.AGENTE_CHOICES). */
export type Agente =
  | 'clasificador_gastos'
  | 'cobranza_estratega'
  | 'reorden_sugeridor'
  | 'personalizacion_capa2'
  | 'connect_calificador'
  | 'connect_seguimiento';

/** Resultado de la revisión humana (espejo de PrediccionAgente.RESULTADO_CHOICES). */
export type ResultadoHumano = 'pendiente' | 'aceptada' | 'rechazada';

/** Estado de una ejecución asíncrona (espejo de EjecucionAgente.ESTADO_CHOICES). */
export type EstadoEjecucion = 'pendiente' | 'ejecutando' | 'completado' | 'fallido';

export const AGENTES: readonly Agente[] = [
  'clasificador_gastos',
  'cobranza_estratega',
  'reorden_sugeridor',
  'personalizacion_capa2',
  'connect_calificador',
  'connect_seguimiento',
] as const;

export const RESULTADOS_HUMANOS: readonly ResultadoHumano[] = [
  'pendiente',
  'aceptada',
  'rechazada',
] as const;

export const ESTADOS_EJECUCION: readonly EstadoEjecucion[] = [
  'pendiente',
  'ejecutando',
  'completado',
  'fallido',
] as const;

// ── Tipos ──────────────────────────────────────────────────────────────────────

/** Predicción emitida por un agente (espejo del PrediccionAgenteSerializer). */
export interface PrediccionAgente {
  id_prediccion: string;
  esta_vigente: boolean;
  agente: Agente | string;
  input_texto: string;
  input_monto: string | null;
  input_metadata: Record<string, unknown>;
  categoria_predicha: string;
  confianza: number;
  razonamiento: string;
  alternativas: unknown[];
  resultado_humano: ResultadoHumano | string;
  categoria_correcta: string;
  modelo_llm: string;
  latencia_ms: number;
  fecha_prediccion: string;
  id_empresa: string;
}

/** Ejecución asíncrona de un agente en Celery (espejo de EjecucionAgenteSerializer). */
export interface EjecucionAgente<TResultado = Record<string, unknown>> {
  id_ejecucion: string;
  agente: Agente | string;
  estado: EstadoEjecucion;
  celery_task_id: string;
  parametros: Record<string, unknown>;
  resultado: TResultado;
  mensaje_error: string;
  iniciado_por: string | null;
  fecha_creacion: string;
  fecha_inicio: string | null;
  fecha_fin: string | null;
  id_empresa: string;
}

/** Tarjeta de sugerencia activa (forma plana de sugerencias-activas). */
export interface SugerenciaActiva {
  id: string;
  agente: Agente | string;
  titulo: string;
  descripcion: string;
  categoria: string;
  confianza: number;
  monto: string | null;
  metadata: Record<string, unknown>;
  url_accion: string;
  fecha: string;
}

export interface SugerenciasActivasResponse {
  sugerencias: SugerenciaActiva[];
  total: number;
}

/** Payload de POST predicciones/{id}/responder/. */
export interface ResponderPayload {
  accion: 'aceptar' | 'rechazar';
  comentario?: string;
}

export interface RespuestaPrediccion {
  id: string;
  resultado_humano: ResultadoHumano | string;
  agente: Agente | string;
  categoria: string;
}

/** Payload de PATCH predicciones/{id}/evaluar/. */
export interface EvaluarPayload {
  resultado_humano: 'aceptada' | 'rechazada';
  categoria_correcta?: string;
}

/** Sugerencia de cobranza (resultado de ejecución cobranza_estratega). */
export interface SugerenciaCobranza {
  cxc_id: string;
  cliente_nombre: string;
  monto: string;
  dias_vencida: number;
  prioridad: string;
  canal_sugerido: string;
  mensaje: string;
  motivo: string;
}

/** Sugerencia de reorden (resultado de ejecución reorden_sugeridor). */
export interface SugerenciaReorden {
  producto_id: string;
  nombre_producto: string;
  stock_disponible: string | number;
  cantidad_minima: string | number;
  estado: string;
  cantidad_sugerida: string | number;
  motivo: string;
  prioridad: string;
}

export interface AnalisisSugerenciasResponse<T> {
  sugerencias: T[];
  total: number;
}

/** Recomendaciones del PersonalizacionCapa2Agent (resultado de ejecución). */
export interface AnalisisPersonalizacion {
  flujo_documentos: unknown;
  listas_precios: unknown;
  credito_clientes: unknown;
}

/** Payload de POST predicciones/clasificar-gasto/. */
export interface ClasificarGastoPayload {
  gasto_id: string;
  aplicar?: boolean;
}

export interface ResultadoClasificacionGasto {
  prediccion_id: string | null;
  categoria: string;
  confianza: number;
  razonamiento: string;
  alternativas: unknown[];
  modelo_llm: string;
  aplicado: boolean;
  categoria_id: string | null;
}

/** Métricas del clasificador de gastos (action metricas-clasificador). */
export interface MetricasClasificador {
  total: number;
  evaluadas?: number;
  precision: number | null;
  confianza_promedio: number | null;
  latencia_promedio_ms?: number;
}

/** Evento persistido de consumo y costo LLM por tenant (Plan 05 P2-3). */
export interface ConsumoLLM {
  id_consumo: string;
  id_empresa: string | null;
  proveedor: string;
  uso: string;
  modelo: string;
  tokens_entrada: number;
  tokens_salida: number;
  costo_estimado_usd: string;
  latencia_ms: number;
  creado_en: string;
}

export interface ConsumoLLMPorModelo {
  modelo: string;
  llamadas: number;
  tokens_entrada_total: number;
  tokens_salida_total: number;
  costo_total_usd: string;
}

export interface ConsumoLLMPorUso {
  uso: string;
  llamadas: number;
  tokens_entrada_total: number;
  tokens_salida_total: number;
  costo_total_usd: string;
}

/** Resumen agregado de consumo LLM (`/api/agentes/consumo-llm/resumen/`). */
export interface ConsumoLLMResumen {
  llamadas: number;
  tokens_entrada_total: number;
  tokens_salida_total: number;
  costo_total_usd: string;
  latencia_promedio_ms: number;
  por_modelo: ConsumoLLMPorModelo[];
  por_uso: ConsumoLLMPorUso[];
}

export interface ConsumoLLMFiltros {
  modelo?: string;
  uso?: string;
  fecha_desde?: string;
  fecha_hasta?: string;
}

export interface EsperarEjecucionOptions<T = Record<string, unknown>> {
  intervalMs?: number;
  maxIntentos?: number;
  signal?: AbortSignal;
  onEstado?: (ejecucion: EjecucionAgente<T>) => void;
}

const BASE = '/agentes/predicciones';
const EJECUCIONES_BASE = '/agentes/ejecuciones';
const CONSUMO_LLM_BASE = '/agentes/consumo-llm';

function buildConsumoQuery(filtros?: ConsumoLLMFiltros): string {
  const qs = new URLSearchParams();
  if (filtros?.modelo) qs.set('modelo', filtros.modelo);
  if (filtros?.uso) qs.set('uso', filtros.uso);
  if (filtros?.fecha_desde) qs.set('fecha_desde', filtros.fecha_desde);
  if (filtros?.fecha_hasta) qs.set('fecha_hasta', filtros.fecha_hasta);
  return qs.toString();
}

function abortError(): DOMException {
  return new DOMException('Operación cancelada.', 'AbortError');
}

function sleepCancelable(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(abortError());
      return;
    }
    const onAbort = () => {
      clearTimeout(timer);
      reject(abortError());
    };
    const timer = setTimeout(() => {
      signal?.removeEventListener('abort', onAbort);
      resolve();
    }, ms);
    signal?.addEventListener('abort', onAbort, { once: true });
  });
}

// ── Servicio de predicciones y ejecuciones ────────────────────────────────────

export const prediccionesService = {
  /** Lista predicciones; filtrable por agente y/o resultado_humano. Normaliza a array. */
  getAll: async (params?: {
    agente?: Agente | string;
    resultado_humano?: ResultadoHumano | string;
  }): Promise<PrediccionAgente[]> => {
    const qs = new URLSearchParams();
    if (params?.agente) qs.set('agente', params.agente);
    if (params?.resultado_humano) qs.set('resultado_humano', params.resultado_humano);
    const query = qs.toString();
    const response = await get<PaginatedResponse<PrediccionAgente> | PrediccionAgente[]>(
      `${BASE}/${query ? '?' + query : ''}`,
    );
    return toList<PrediccionAgente>(response);
  },

  getById: async (id: string): Promise<PrediccionAgente> =>
    get<PrediccionAgente>(`${BASE}/${id}/`),

  /** Sugerencias activas (pendientes de revisión). `limite` opcional (default backend). */
  sugerenciasActivas: async (limite?: number): Promise<SugerenciaActiva[]> => {
    const qs = typeof limite === 'number' ? `?limite=${limite}` : '';
    const response = await get<SugerenciasActivasResponse>(`${BASE}/sugerencias-activas/${qs}`);
    return response.sugerencias ?? [];
  },

  /** Acepta o rechaza una sugerencia. */
  responder: async (id: string, payload: ResponderPayload): Promise<RespuestaPrediccion> => {
    const body: Record<string, unknown> = { accion: payload.accion };
    if (payload.comentario) body.comentario = payload.comentario;
    return post<RespuestaPrediccion>(`${BASE}/${id}/responder/`, body);
  },

  /** Evalúa una predicción (resultado humano + categoría correcta opcional). */
  evaluar: async (id: string, payload: EvaluarPayload): Promise<PrediccionAgente> => {
    const body: Record<string, unknown> = { resultado_humano: payload.resultado_humano };
    if (payload.categoria_correcta) body.categoria_correcta = payload.categoria_correcta;
    return patch<PrediccionAgente>(`${BASE}/${id}/evaluar/`, body);
  },

  /** Encola el análisis de cobranza en Celery (HTTP 202 Accepted). */
  analizarCobranza: async (payload?: {
    persistir?: boolean;
  }): Promise<EjecucionAgente<AnalisisSugerenciasResponse<SugerenciaCobranza>>> => {
    const body: Record<string, unknown> = {};
    if (typeof payload?.persistir === 'boolean') body.persistir = payload.persistir;
    return post<EjecucionAgente<AnalisisSugerenciasResponse<SugerenciaCobranza>>>(
      `${BASE}/analizar-cobranza/`,
      body,
    );
  },

  /** Encola el análisis de reorden de inventario en Celery (HTTP 202 Accepted). */
  analizarReorden: async (payload?: {
    solo_alertas?: boolean;
    persistir?: boolean;
  }): Promise<EjecucionAgente<AnalisisSugerenciasResponse<SugerenciaReorden>>> => {
    const body: Record<string, unknown> = {};
    if (typeof payload?.solo_alertas === 'boolean') body.solo_alertas = payload.solo_alertas;
    if (typeof payload?.persistir === 'boolean') body.persistir = payload.persistir;
    return post<EjecucionAgente<AnalisisSugerenciasResponse<SugerenciaReorden>>>(
      `${BASE}/analizar-reorden/`,
      body,
    );
  },

  /** Encola el análisis de personalización Capa 2 en Celery (HTTP 202 Accepted). */
  analizarPersonalizacion: async (): Promise<EjecucionAgente<AnalisisPersonalizacion>> =>
    post<EjecucionAgente<AnalisisPersonalizacion>>(`${BASE}/analizar-personalizacion/`, {}),

  /** Encola la clasificación de un gasto en Celery (HTTP 202 Accepted). */
  clasificarGasto: async (
    payload: ClasificarGastoPayload,
  ): Promise<EjecucionAgente<ResultadoClasificacionGasto>> => {
    const body: Record<string, unknown> = { gasto_id: payload.gasto_id };
    if (typeof payload.aplicar === 'boolean') body.aplicar = payload.aplicar;
    return post<EjecucionAgente<ResultadoClasificacionGasto>>(`${BASE}/clasificar-gasto/`, body);
  },

  /** Lista ejecuciones asíncronas de agentes para el tenant actual. */
  listarEjecuciones: async (params?: {
    agente?: Agente | string;
    estado?: EstadoEjecucion | string;
  }): Promise<EjecucionAgente[]> => {
    const qs = new URLSearchParams();
    if (params?.agente) qs.set('agente', params.agente);
    if (params?.estado) qs.set('estado', params.estado);
    const query = qs.toString();
    const response = await get<PaginatedResponse<EjecucionAgente> | EjecucionAgente[]>(
      `${EJECUCIONES_BASE}/${query ? '?' + query : ''}`,
    );
    return toList<EjecucionAgente>(response);
  },

  /** Consulta el estado y resultado de una ejecución específica. */
  obtenerEjecucion: async <T = Record<string, unknown>>(
    id: string,
    signal?: AbortSignal,
  ): Promise<EjecucionAgente<T>> =>
    signal
      ? get<EjecucionAgente<T>>(`${EJECUCIONES_BASE}/${id}/`, { signal })
      : get<EjecucionAgente<T>>(`${EJECUCIONES_BASE}/${id}/`),

  /**
   * Realiza polling acotado y cancelable (`AbortSignal`) sobre una ejecución
   * hasta alcanzar un estado terminal (`completado` o `fallido`).
   */
  esperarEjecucion: async <T = Record<string, unknown>>(
    ejecucionInicialOrId: EjecucionAgente<T> | string,
    options?: EsperarEjecucionOptions<T>,
  ): Promise<EjecucionAgente<T>> => {
    const intervalMs = options?.intervalMs ?? 1000;
    const maxIntentos = options?.maxIntentos ?? 60;
    const signal = options?.signal;

    let actual: EjecucionAgente<T>;
    if (typeof ejecucionInicialOrId === 'string') {
      if (signal?.aborted) throw abortError();
      actual = await prediccionesService.obtenerEjecucion<T>(ejecucionInicialOrId, signal);
    } else {
      actual = ejecucionInicialOrId;
    }
    options?.onEstado?.(actual);

    for (let intento = 0; intento < maxIntentos; intento += 1) {
      if (actual.estado === 'completado' || actual.estado === 'fallido') {
        return actual;
      }
      await sleepCancelable(intervalMs, signal);
      if (signal?.aborted) throw abortError();
      actual = await prediccionesService.obtenerEjecucion<T>(actual.id_ejecucion, signal);
      options?.onEstado?.(actual);
    }

    if (actual.estado === 'completado' || actual.estado === 'fallido') {
      return actual;
    }
    throw new Error('Tiempo de espera agotado consultando la ejecución del agente.');
  },

  /** Métricas de calidad del clasificador de gastos para la empresa. */
  metricasClasificador: async (): Promise<MetricasClasificador> =>
    get<MetricasClasificador>(`${BASE}/metricas-clasificador/`),

  /** Lista registros históricos de consumo LLM del tenant. */
  listarConsumoLLM: async (filtros?: ConsumoLLMFiltros): Promise<ConsumoLLM[]> => {
    const query = buildConsumoQuery(filtros);
    const response = await get<PaginatedResponse<ConsumoLLM> | ConsumoLLM[]>(
      `${CONSUMO_LLM_BASE}/${query ? '?' + query : ''}`,
    );
    return toList<ConsumoLLM>(response);
  },

  /** Obtiene el resumen agregado de tokens y costo estimado USD del tenant. */
  obtenerResumenConsumoLLM: async (filtros?: ConsumoLLMFiltros): Promise<ConsumoLLMResumen> => {
    const query = buildConsumoQuery(filtros);
    return get<ConsumoLLMResumen>(`${CONSUMO_LLM_BASE}/resumen/${query ? '?' + query : ''}`);
  },
};

export const listarConsumoLLM = prediccionesService.listarConsumoLLM;
export const obtenerResumenConsumoLLM = prediccionesService.obtenerResumenConsumoLLM;

// ── ProveedorLLMEmpresa (BYO-Key, Presupuesto y Test de Conexión) ─────────────

export interface ProveedorLLMEmpresa {
  id_proveedor: string;
  id_empresa: string;
  nombre: string;
  proveedor: string;
  modelo_defecto: string;
  modelo_fallback: string;
  base_url: string;
  tiene_api_key: boolean;
  api_key_enmascarada: string;
  modo_facturacion: 'OMNI_METERED' | 'BYO_KEY';
  usos_permitidos: string[];
  prioridad: number;
  presupuesto_mensual_usd: string | null;
  consumo_mes_usd: string;
  activo: boolean;
  ultimo_test_ok: boolean | null;
  ultimo_test_fecha: string | null;
  ultimo_test_mensaje: string;
  fecha_creacion?: string;
  fecha_actualizacion?: string;
}

export interface ProveedorLLMPayload {
  nombre: string;
  proveedor: string;
  modelo_defecto?: string;
  modelo_fallback?: string;
  base_url?: string;
  api_key?: string;
  modo_facturacion?: 'OMNI_METERED' | 'BYO_KEY';
  usos_permitidos?: string[];
  prioridad?: number;
  presupuesto_mensual_usd?: string | null;
  activo?: boolean;
}

export interface CatalogoProveedorLLM {
  proveedor: string;
  nombre: string;
  requiere_api_key: boolean;
  pago: boolean;
  base_url_default: string;
  modelos_default: Record<string, string>;
  modelo_fallback_default: string;
}

export interface ResultadoTestConexionLLM {
  ok: boolean;
  proveedor: string;
  modelo: string;
  latencia_ms: number;
  mensaje: string;
}

export const proveedoresLlmService = {
  getAll: async (): Promise<ProveedorLLMEmpresa[]> => {
    const resp = await get<
      PaginatedResponse<ProveedorLLMEmpresa> | ProveedorLLMEmpresa[]
    >('/agentes/proveedores-llm/');
    return toList<ProveedorLLMEmpresa>(resp);
  },

  catalogo: async (): Promise<CatalogoProveedorLLM[]> => {
    const resp = await get<{ proveedores?: CatalogoProveedorLLM[] }>(
      '/agentes/proveedores-llm/catalogo/',
    );
    return Array.isArray(resp?.proveedores) ? resp.proveedores : [];
  },

  create: async (payload: ProveedorLLMPayload): Promise<ProveedorLLMEmpresa> =>
    post<ProveedorLLMEmpresa>(
      '/agentes/proveedores-llm/',
      payload as unknown as Record<string, unknown>,
    ),

  update: async (
    id: string,
    payload: Partial<ProveedorLLMPayload>,
  ): Promise<ProveedorLLMEmpresa> =>
    patch<ProveedorLLMEmpresa>(
      `/agentes/proveedores-llm/${id}/`,
      payload as unknown as Record<string, unknown>,
    ),

  remove: async (id: string): Promise<void> => {
    await del<void>(`/agentes/proveedores-llm/${id}/`);
  },

  testConexion: async (id: string): Promise<ResultadoTestConexionLLM> =>
    post<ResultadoTestConexionLLM>(`/agentes/proveedores-llm/${id}/test-conexion/`, {}),
};

// ── LeccionAgenteEmpresa (Bucle Cerrado de Auto-Mejora) ───────────────────────

export interface LeccionAgenteEmpresa {
  id_leccion: string;
  id_empresa: string;
  agente: string;
  prediccion: string | null;
  contexto_clave: string;
  categoria_predicha: string;
  categoria_correcta: string;
  tipo_feedback: 'aceptada' | 'corregida' | 'rechazada';
  regla_aprendida: string;
  es_obligatoria: boolean;
  veces_aplicada: number;
  activo: boolean;
  fecha_creacion?: string;
  fecha_actualizacion?: string;
}

export interface LeccionAgentePayload {
  agente: string;
  contexto_clave: string;
  categoria_predicha?: string;
  categoria_correcta?: string;
  tipo_feedback?: 'aceptada' | 'corregida' | 'rechazada';
  regla_aprendida: string;
  es_obligatoria?: boolean;
  activo?: boolean;
}

export const leccionesAgenteService = {
  getAll: async (params?: { agente?: string }): Promise<LeccionAgenteEmpresa[]> => {
    const qs = new URLSearchParams();
    if (params?.agente) qs.set('agente', params.agente);
    const query = qs.toString();
    const resp = await get<
      PaginatedResponse<LeccionAgenteEmpresa> | LeccionAgenteEmpresa[]
    >(`/agentes/lecciones/${query ? '?' + query : ''}`);
    return toList<LeccionAgenteEmpresa>(resp);
  },

  create: async (payload: LeccionAgentePayload): Promise<LeccionAgenteEmpresa> =>
    post<LeccionAgenteEmpresa>(
      '/agentes/lecciones/',
      payload as unknown as Record<string, unknown>,
    ),

  remove: async (id: string): Promise<void> => {
    await del<void>(`/agentes/lecciones/${id}/`);
  },
};

// ── AgenteDefinicion (L2 Declarativo sobre Tools MCP) ─────────────────────────

export interface ToolMCPDisponible {
  name: string;
  modulo: string;
  scope: string;
  description: string;
}

export interface AgenteDefinicion {
  id_agente: string;
  id_empresa: string;
  codigo: string;
  nombre: string;
  descripcion: string;
  instrucciones: string;
  tools_mcp_permitidas: string[];
  modelo_preferido: string;
  nivel_autonomia: 'SOMBRA' | 'SUGERENCIA' | 'AUTONOMO';
  trigger_tipo: 'CONVERSACIONAL' | 'PROGRAMADO' | 'EVENTO';
  presupuesto_tokens_max: number;
  rate_limit_por_hora: number;
  activo: boolean;
  creado_por?: string | null;
  fecha_creacion?: string;
  fecha_actualizacion?: string;
}

export interface AgenteDefinicionPayload {
  codigo: string;
  nombre: string;
  descripcion?: string;
  instrucciones: string;
  tools_mcp_permitidas?: string[];
  modelo_preferido?: string;
  nivel_autonomia?: 'SOMBRA' | 'SUGERENCIA' | 'AUTONOMO';
  trigger_tipo?: 'CONVERSACIONAL' | 'PROGRAMADO' | 'EVENTO';
  presupuesto_tokens_max?: number;
  rate_limit_por_hora?: number;
  activo?: boolean;
}

export interface ResultadoEjecucionAgenteL2 {
  agente_codigo: string;
  modo?: string;
  empresa_id?: string;
  modelo?: string;
  proveedor?: string;
  respuesta: string;
  tools_permitidas?: string[];
  tools_usadas?: Array<{ name: string; resultado_ok: boolean }>;
  lecciones_aplicadas?: number;
}

export const agentesDefinicionService = {
  getAll: async (): Promise<AgenteDefinicion[]> => {
    const resp = await get<
      PaginatedResponse<AgenteDefinicion> | AgenteDefinicion[]
    >('/agentes/definiciones/');
    return toList<AgenteDefinicion>(resp);
  },

  toolsDisponibles: async (empresaId?: string): Promise<ToolMCPDisponible[]> => {
    const qs = new URLSearchParams();
    if (empresaId) qs.set('empresa_id', empresaId);
    const query = qs.toString();
    const resp = await get<{ tools?: ToolMCPDisponible[] }>(
      `/agentes/definiciones/tools-disponibles/${query ? '?' + query : ''}`,
    );
    return Array.isArray(resp?.tools) ? resp.tools : [];
  },

  create: async (payload: AgenteDefinicionPayload): Promise<AgenteDefinicion> =>
    post<AgenteDefinicion>(
      '/agentes/definiciones/',
      payload as unknown as Record<string, unknown>,
    ),

  remove: async (id: string): Promise<void> => {
    await del<void>(`/agentes/definiciones/${id}/`);
  },

  ejecutar: async (
    id: string,
    prompt: string,
  ): Promise<ResultadoEjecucionAgenteL2> =>
    post<ResultadoEjecucionAgenteL2>(`/agentes/definiciones/${id}/ejecutar/`, {
      prompt,
    }),
};

// ── DiagnosticadorAutoMejora ──────────────────────────────────────────────────

export interface ReporteAgenteAutoMejora {
  agente: string;
  nivel_autonomia: 'SOMBRA' | 'SUGERENCIA' | 'AUTONOMO';
  total_predicciones: number;
  evaluadas: number;
  aceptadas: number;
  precision: number | null;
  lecciones_activas: number;
  modelos_evaluados: Array<{
    modelo: string;
    evaluadas: number;
    confianza_promedio: number;
  }>;
}

export interface RecomendacionAutoMejora {
  tipo: string;
  agente: string;
  nivel_actual?: string;
  nivel_sugerido?: string;
  modelo_actual?: string;
  proveedor?: string;
  precision?: number;
  evaluadas?: number;
  motivo: string;
}

export interface DiagnosticoAutoMejora {
  empresa_id: string;
  umbral_degradacion: number;
  min_muestras: number;
  agentes: ReporteAgenteAutoMejora[];
  modelos_consumo: Array<{
    proveedor: string;
    modelo: string;
    uso: string;
    llamadas: number;
    costo_total_usd: string;
    costo_promedio_llamada_usd: string;
    latencia_promedio_ms: number;
  }>;
  recomendaciones: RecomendacionAutoMejora[];
  acciones_automaticas: Array<{
    tipo: string;
    agente: string;
    nivel_anterior: string;
    nivel_nuevo: string;
    precision: number;
    evaluadas: number;
    motivo: string;
  }>;
}

export const autoMejoraService = {
  diagnosticar: async (params?: {
    empresa_id?: string;
    min_muestras?: number;
    degradar_automatico?: boolean;
  }): Promise<DiagnosticoAutoMejora> =>
    post<DiagnosticoAutoMejora>('/agentes/auto-mejora/diagnostico/', {
      ...(params ?? {}),
    }),

  obtenerDiagnostico: async (empresaId?: string): Promise<DiagnosticoAutoMejora> => {
    const qs = new URLSearchParams();
    if (empresaId) qs.set('empresa_id', empresaId);
    const query = qs.toString();
    return get<DiagnosticoAutoMejora>(
      `/agentes/auto-mejora/diagnostico/${query ? '?' + query : ''}`,
    );
  },

  aplicarAutonomia: async (payload: {
    agente: string;
    nivel_autonomia: 'SOMBRA' | 'SUGERENCIA' | 'AUTONOMO';
    empresa_id?: string;
  }): Promise<{
    agente: string;
    nivel_autonomia: string;
    activo: boolean;
    empresa_id: string;
  }> =>
    post('/agentes/auto-mejora/aplicar-autonomia/', payload),
};
