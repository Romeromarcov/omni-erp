import { get, post } from './api';

export interface MicroAppCatalogo {
  id: string;
  nombre: string;
  categoria: string;
}

export interface EstadoOnboarding {
  empresa_id: string;
  nombre_empresa: string;
  pais_codigo_iso: string;
  contabilidad_activa: boolean;
  localizacion_legal_activa: boolean;
  localizacion_mercado_activa: boolean;
  onboarding_completado: boolean;
  modulos_activos: string[];
  checklist: Record<string, boolean>;
  porcentaje_completado: number;
  conteos: Record<string, number>;
  catalogo_micro_apps: MicroAppCatalogo[];
  catalogo_micro_apps_publicas?: MicroAppCatalogo[];
}

export interface InicializarOperacionPayload {
  pais_codigo_iso?: string;
  moneda_base_iso?: string;
  moneda_pais_iso?: string;
  moneda_referencia_iso?: string | null;
  nombre_sucursal?: string;
  nombre_almacen?: string;
  nombre_caja?: string;
  activar_contabilidad?: boolean;
  crear_plan_cuentas?: boolean;
  contribuyente_iva?: boolean;
  aplica_igtf?: boolean;
  modulos_activos?: string[];
}

export interface OnboardingMensaje {
  role: 'user' | 'assistant';
  content: string;
}

export interface OnboardingChatPayload {
  mensajes: OnboardingMensaje[];
  borrador_actual?: Record<string, unknown>;
}

export interface OnboardingChatRespuesta {
  respuesta: string;
  configuracion_propuesta: InicializarOperacionPayload;
  preguntas_pendientes: string[];
  listo_para_aplicar: boolean;
  modo_ia: 'LLM' | 'DETERMINISTICO';
}

export function getEstadoOnboarding(empresaId: string): Promise<EstadoOnboarding> {
  return get<EstadoOnboarding>(`/core/empresas/${empresaId}/estado-onboarding/`);
}

export function inicializarOperacion(
  empresaId: string,
  payload: InicializarOperacionPayload,
): Promise<EstadoOnboarding> {
  return post<EstadoOnboarding>(
    `/core/empresas/${empresaId}/inicializar-operacion/`,
    { ...payload } as Record<string, unknown>,
  );
}

export function enviarOnboardingChat(
  empresaId: string,
  payload: OnboardingChatPayload,
): Promise<OnboardingChatRespuesta> {
  return post<OnboardingChatRespuesta>(
    `/core/empresas/${empresaId}/onboarding-chat/`,
    { ...payload } as Record<string, unknown>,
  );
}
