/**
 * Servicio Frontend para la Micro-App Academia Omni 360 In-App (Plan 12 · Ola E).
 */
import { fetchBlob, get, patch, post } from './api';

export type CodigoRutaAcademia =
  | 'ESENCIAL_OMNI'
  | 'CAJERO_POS'
  | 'VENDEDOR_CRM'
  | 'ALMACEN_DESPACHO'
  | 'COBRANZA_TESORERIA'
  | 'CONTADOR_FISCAL_VE';

export type TipoSimuladorAcademia =
  | 'SIM_BUSQUEDA_ATAJOS'
  | 'SIM_POS_IGTF_MIXTO'
  | 'SIM_FISCAL_SENIAT'
  | 'SIM_GALPON_FLUJO';

export interface ConfiguracionAcademia {
  id_configuracion: string | null;
  id_empresa: string;
  umbral_aprobacion_examen: number;
  exigir_certificacion_pos: boolean;
  habilitar_misiones_reales: boolean;
  activo: boolean;
}

export interface LeccionAcademia {
  codigo: string;
  titulo: string;
  resumen: string;
  pasos: string[];
}

export interface SimuladorAcademia {
  codigo: string;
  tipo_simulador: TipoSimuladorAcademia;
  titulo: string;
  descripcion: string;
  puntaje_minimo: number;
}

export interface EstadoMisionUsuario {
  codigo_mision: string;
  codigo_ruta: CodigoRutaAcademia;
  estado: 'EN_PROGRESO' | 'COMPLETADA';
  iniciada_en: string;
  completada_en: string | null;
  evidencia: Record<string, unknown>;
}

export interface MisionAcademia {
  codigo: string;
  titulo: string;
  instrucciones: string;
  ruta_frontend: string;
  estado_usuario?: EstadoMisionUsuario | null;
}

export interface ProgresoRutaAcademia {
  id_progreso?: string;
  codigo_ruta: CodigoRutaAcademia;
  lecciones_completadas: string[];
  simuladores_completados: string[];
  misiones_completadas: string[];
  porcentaje_avance: number;
  puntos_xp: number;
  certificado_emitido: boolean;
  codigo_certificado: string;
  fecha_certificacion: string | null;
  puntaje_mejor_examen: number;
}

export interface RutaAcademia {
  codigo: CodigoRutaAcademia;
  titulo: string;
  subtitulo: string;
  modulo_asociado: string | null;
  icono: string;
  color_hex: string;
  duracion_estimada_min: number;
  roles_sugeridos: string[];
  lecciones: LeccionAcademia[];
  simuladores: SimuladorAcademia[];
  misiones: MisionAcademia[];
  total_preguntas_banco: number;
  disponible_empresa: boolean;
  recomendada: boolean;
  progreso: ProgresoRutaAcademia;
}

export interface ResumenUsuarioAcademia {
  puntos_xp_totales: number;
  certificados_emitidos: number;
  rutas_disponibles: number;
  porcentaje_avance_global: number;
}

export interface CatalogoAcademiaResponse {
  empresa_id: string;
  nombre_empresa: string;
  modulos_activos: string[];
  roles_usuario: string[];
  puede_gestionar_academia: boolean;
  configuracion: ConfiguracionAcademia;
  resumen_usuario: ResumenUsuarioAcademia;
  rutas: RutaAcademia[];
}

export interface PreguntaExamenPresentada {
  indice: number;
  tema: string;
  pregunta: string;
  opciones: string[];
}

export interface SesionExamenIniciada {
  id_sesion_examen: string;
  codigo_ruta: CodigoRutaAcademia;
  titulo_ruta: string;
  estado: 'EN_CURSO' | 'APROBADO' | 'REPROBADO' | 'EXPIRADO';
  indice_actual: number;
  total_preguntas: number;
  umbral_requerido: number;
  iniciada_en: string;
  expira_en: string;
  preguntas: PreguntaExamenPresentada[];
}

export interface RetroalimentacionExamenItem {
  indice: number;
  opcion_elegida: number;
  es_correcta: boolean;
  explicacion: string;
}

export interface ResultadoRespuestaExamen {
  id_sesion_examen: string;
  codigo_ruta: CodigoRutaAcademia;
  estado: 'EN_CURSO' | 'APROBADO' | 'REPROBADO' | 'EXPIRADO';
  finalizado: boolean;
  aprobado?: boolean;
  aciertos?: number;
  respondidas?: number;
  indice_actual?: number;
  total_preguntas: number;
  puntaje_porcentaje?: number;
  umbral_requerido: number;
  certificado_emitido?: boolean;
  codigo_certificado?: string;
  retroalimentacion?: RetroalimentacionExamenItem[];
  progreso?: ProgresoRutaAcademia;
}

export interface ResultadoVerificacionMision {
  cumplida: boolean;
  estado: 'EN_PROGRESO' | 'COMPLETADA';
  mensaje: string;
  evidencia: Record<string, unknown>;
  progreso: ProgresoRutaAcademia;
}

export interface LeaderboardItemAcademia {
  posicion: number;
  usuario_id: string;
  username: string;
  nombre_completo: string;
  puntos_xp_totales: number;
  certificados_emitidos: number;
  porcentaje_avance_promedio: number;
}

export interface CeldaMatrizCertificacion {
  porcentaje_avance: number;
  puntos_xp: number;
  certificado_emitido: boolean;
  codigo_certificado: string;
  puntaje_mejor_examen: number;
}

export interface FilaMatrizCertificacion {
  usuario_id: string;
  username: string;
  nombre_completo: string;
  puntos_xp_totales: number;
  certificados_emitidos: number;
  porcentaje_avance_promedio: number;
  rutas: Record<string, CeldaMatrizCertificacion>;
}

export interface TableroEquipoAcademia {
  empresa_id: string;
  nombre_empresa: string;
  configuracion: ConfiguracionAcademia;
  kpis: {
    usuarios_empresa: number;
    usuarios_activos_academia: number;
    porcentaje_avance_promedio: number;
    total_certificados_emitidos: number;
    rutas_habilitadas: number;
  };
  rutas_columnas: Array<{
    codigo: CodigoRutaAcademia;
    titulo: string;
    modulo_asociado: string | null;
  }>;
  leaderboard: LeaderboardItemAcademia[];
  matriz_certificacion: FilaMatrizCertificacion[];
}

const BASE = '/academia';

const FACTORES_LETRA_RIF = new Map<string, number>([
  ['V', 1],
  ['E', 2],
  ['J', 3],
  ['P', 4],
  ['G', 5],
  ['C', 6],
]);

const PESOS_MODULO_11: readonly number[] = [4, 3, 2, 7, 6, 5, 4, 3, 2];

export function calcularDigitoRifModulo11(letraRaw: string, ochoDigitosRaw: string): number | null {
  const letra = letraRaw.trim().toUpperCase();
  const digitos = ochoDigitosRaw.replace(/\D/g, '');
  const factor = FACTORES_LETRA_RIF.get(letra);
  if (factor === undefined || digitos.length !== 8) {
    return null;
  }
  const valores = [factor, ...Array.from(digitos).map((d) => Number.parseInt(d, 10))];
  const suma = valores.reduce((acc, val, idx) => {
    const peso = PESOS_MODULO_11.at(idx) ?? 0;
    return acc + val * peso;
  }, 0);
  const resto = 11 - (suma % 11);
  return resto >= 10 ? 0 : resto;
}

export const academiaService = {
  getCatalogo: async (incluirInactivas = false): Promise<CatalogoAcademiaResponse> => {
    const qs = incluirInactivas ? '?incluir_inactivas=true' : '';
    return get<CatalogoAcademiaResponse>(`${BASE}/catalogo/${qs}`);
  },

  completarLeccion: async (payload: {
    codigo_ruta: CodigoRutaAcademia;
    codigo_leccion: string;
  }): Promise<ProgresoRutaAcademia> =>
    post<ProgresoRutaAcademia>(`${BASE}/progreso/completar-leccion/`, payload),

  completarSimulador: async (payload: {
    codigo_ruta: CodigoRutaAcademia;
    codigo_simulador: string;
    puntaje_obtenido: number;
    datos_ejercicio?: Record<string, unknown>;
  }): Promise<{
    aprobado: boolean;
    validacion: Record<string, unknown>;
    progreso: ProgresoRutaAcademia;
  }> => post(`${BASE}/progreso/completar-simulador/`, payload),

  iniciarMision: async (
    codigoMision: string,
  ): Promise<{
    id_mision_usuario: string;
    codigo_ruta: CodigoRutaAcademia;
    codigo_mision: string;
    estado: 'EN_PROGRESO' | 'COMPLETADA';
    iniciada_en: string;
    instrucciones: string;
    ruta_frontend: string;
  }> => post(`${BASE}/misiones/iniciar/`, { codigo_mision: codigoMision }),

  verificarMision: async (codigoMision: string): Promise<ResultadoVerificacionMision> =>
    post<ResultadoVerificacionMision>(`${BASE}/misiones/verificar/`, {
      codigo_mision: codigoMision,
    }),

  iniciarExamen: async (codigoRuta: CodigoRutaAcademia): Promise<SesionExamenIniciada> =>
    post<SesionExamenIniciada>(`${BASE}/examenes/iniciar/`, { codigo_ruta: codigoRuta }),

  responderExamen: async (
    idSesionExamen: string,
    payload: {
      respuestas?: Record<string, number>;
      indice_pregunta?: number;
      opcion_elegida?: number;
      finalizar?: boolean;
    },
  ): Promise<ResultadoRespuestaExamen> =>
    post<ResultadoRespuestaExamen>(
      `${BASE}/examenes/${encodeURIComponent(idSesionExamen)}/responder/`,
      payload,
    ),

  descargarCertificadoPdf: async (codigoRuta: CodigoRutaAcademia): Promise<Blob> =>
    fetchBlob(`${BASE}/certificados/${encodeURIComponent(codigoRuta)}/pdf/`),

  getTableroEquipo: async (): Promise<TableroEquipoAcademia> =>
    get<TableroEquipoAcademia>(`${BASE}/equipo/tablero/`),

  guardarConfiguracion: async (
    payload: {
      umbral_aprobacion_examen: number;
      exigir_certificacion_pos: boolean;
      habilitar_misiones_reales: boolean;
      activo?: boolean;
    },
    idConfiguracion?: string | null,
  ): Promise<ConfiguracionAcademia> => {
    if (idConfiguracion) {
      return patch<ConfiguracionAcademia>(
        `${BASE}/configuracion/${encodeURIComponent(idConfiguracion)}/`,
        payload,
      );
    }
    return post<ConfiguracionAcademia>(`${BASE}/configuracion/`, payload);
  },
};
