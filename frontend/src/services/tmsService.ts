/**
 * Servicio TMS Logístico, VRP, Guía SENIAT, Delivery Externo y Tracking Público (PR-10.10).
 *
 * Contratos 1:1 con `backend/apps/despacho/views_tms.py` y `serializers_tms.py`.
 * Decimales/coordenadas/montos viajan como STRING decimal (R-CODE-4).
 */
import { API_URL, get, post, patch, del } from './api';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';
import { toList, type PaginatedResponse } from '../utils/api';

export type TipoCalculoFlete = 'FIJA' | 'POR_KG' | 'POR_KM' | 'POR_M3' | 'POR_PALETA';
export type TipoVehiculoTms = 'MOTO' | 'PANEL' | 'CAMION_350' | 'CAMION_750' | 'GANDOLA' | 'EXTERNO';
export type EstadoVehiculoTms = 'DISPONIBLE' | 'EN_RUTA' | 'MANTENIMIENTO' | 'INACTIVO';
export type EstadoRutaTms = 'PLANIFICADA' | 'EN_CURSO' | 'COMPLETADA' | 'CANCELADA';
export type ProveedorDelivery = 'PROPIO' | 'SIMULADO' | 'UBER_DIRECT' | 'RIDERY' | 'YUMMY';
export type ProveedorDeliveryExterno = 'SIMULADO' | 'UBER_DIRECT' | 'RIDERY' | 'YUMMY';
export type ProveedorGuiaSeniat = 'SIMULADO' | 'UNIDIGITAL';

export interface ZonaLogistica {
  id_zona: string;
  id_empresa: string;
  codigo: string;
  nombre: string;
  ciudad: string;
  estado_provincia: string;
  centro_lat: string | null;
  centro_lng: string | null;
  radio_km: string;
  tarifa_base_usd: string;
  tiempo_servicio_min: number;
  observaciones: string;
  activo: boolean;
}

export interface ZonaLogisticaPayload {
  codigo: string;
  nombre: string;
  ciudad?: string;
  estado_provincia?: string;
  centro_lat?: string | null;
  centro_lng?: string | null;
  radio_km?: string;
  tarifa_base_usd?: string;
  tiempo_servicio_min?: number;
  observaciones?: string;
  activo?: boolean;
}

export interface TarifaFlete {
  id_tarifa: string;
  id_empresa: string;
  id_zona: string;
  zona_nombre?: string;
  tipo_calculo: TipoCalculoFlete | string;
  monto_base_usd: string;
  tarifa_unidad_usd: string;
  minimo_usd: string;
  moneda_referencia: string;
  activo: boolean;
}

export interface TarifaFletePayload {
  id_zona: string;
  tipo_calculo: TipoCalculoFlete;
  monto_base_usd: string;
  tarifa_unidad_usd: string;
  minimo_usd: string;
  moneda_referencia?: string;
  activo?: boolean;
}

export interface VehiculoTms {
  id_vehiculo: string;
  id_empresa: string;
  placa: string;
  marca_modelo: string;
  tipo_vehiculo: TipoVehiculoTms | string;
  capacidad_kg: string;
  capacidad_m3: string;
  capacidad_paletas: string;
  capacidad_litros: string;
  velocidad_promedio_kmh: string;
  estado: EstadoVehiculoTms | string;
  kilometraje_actual?: string;
  latitud_actual: string | null;
  longitud_actual: string | null;
  gps_actualizado_en: string | null;
  activo: boolean;
}

export interface VehiculoTmsPayload {
  placa: string;
  marca_modelo: string;
  tipo_vehiculo: TipoVehiculoTms;
  capacidad_kg: string;
  capacidad_m3?: string;
  capacidad_paletas?: string;
  capacidad_litros?: string;
  velocidad_promedio_kmh?: string;
  estado?: EstadoVehiculoTms;
  latitud_actual?: string | null;
  longitud_actual?: string | null;
  activo?: boolean;
}

export interface ConductorTms {
  id_conductor: string;
  id_empresa: string;
  id_empleado: number | null;
  id_usuario: string | null;
  nombre_completo: string;
  cedula: string;
  telefono: string;
  licencia_grado: string;
  licencia_vence: string | null;
  id_vehiculo_asignado: string | null;
  vehiculo_placa?: string | null;
  disponible: boolean;
  activo: boolean;
}

export interface ConductorTmsPayload {
  nombre_completo: string;
  cedula: string;
  telefono?: string;
  licencia_grado?: string;
  licencia_vence?: string | null;
  id_vehiculo_asignado?: string | null;
  disponible?: boolean;
  activo?: boolean;
}

export interface ParadaEntregaTms {
  id_parada: string;
  id_empresa: string;
  id_ruta: string;
  id_despacho: string;
  despacho_numero: string;
  secuencia: number;
  estado: string;
  estado_display?: string;
  latitud: string | null;
  longitud: string | null;
  direccion_texto: string;
  distancia_tramo_km: string;
  eta_estimada: string | null;
  fecha_llegada_real: string | null;
  token_tracking: string;
  epod_receptor_nombre?: string;
  monto_cobrado_en_sitio?: string;
}

export interface RutaDespachoTms {
  id_ruta: string;
  id_empresa: string;
  codigo: string;
  fecha_ruta: string;
  id_almacen_origen: string;
  origen_lat: string | null;
  origen_lng: string | null;
  id_vehiculo: string | null;
  vehiculo_placa?: string | null;
  id_conductor: string | null;
  conductor_nombre?: string | null;
  id_zona: string | null;
  estado: EstadoRutaTms | string;
  estado_display?: string;
  distancia_estimada_km: string;
  duracion_estimada_min: number;
  peso_total_kg: string;
  volumen_total_m3: string;
  costo_flete_estimado_usd: string;
  proveedor_delivery_externo: ProveedorDelivery | string;
  referencia_delivery_externo: string;
  tracking_url_externo: string;
  id_guia_imprenta_digital: string | null;
  guia_numero_control: string;
  paradas?: ParadaEntregaTms[];
  observaciones?: string;
  activo: boolean;
}

export interface OptimizarVrpPayload {
  id_almacen_origen: string;
  despachos: string[];
  vehiculos: string[];
  origen_lat: string;
  origen_lng: string;
  fecha_ruta?: string;
  factor_trafico?: string;
  id_zona?: string | null;
}

export interface OptimizarVrpResponse {
  rutas_creadas: number;
  despachos_asignados: number;
  despachos_no_asignados: string[];
  rutas: RutaDespachoTms[];
}

export interface CotizarDeliveryPayload {
  proveedor: ProveedorDeliveryExterno;
  origen_lat: string;
  origen_lng: string;
  destino_lat: string;
  destino_lng: string;
  peso_kg?: string;
}

export interface SolicitarDeliveryPayload {
  proveedor: ProveedorDeliveryExterno;
  destino_lat: string;
  destino_lng: string;
  direccion_destino: string;
}

export interface TorreControlResponse {
  kpis: {
    rutas_planificadas: number;
    rutas_en_curso: number;
    vehiculos_disponibles: number;
    vehiculos_en_ruta: number;
    paradas_pendientes: number;
  };
  vehiculos: Array<{
    id_vehiculo: string;
    placa: string;
    marca_modelo: string;
    estado: string;
    latitud_actual: string | null;
    longitud_actual: string | null;
    gps_actualizado_en: string | null;
  }>;
  rutas: Array<{
    id_ruta: string;
    codigo: string;
    estado: string;
    vehiculo: string | null;
    conductor: string | null;
    distancia_estimada_km: string;
    duracion_estimada_min: number;
    proveedor_delivery_externo: string;
    guia_numero_control: string;
    paradas: Array<{
      id_parada: string;
      secuencia: number;
      estado: string;
      despacho: string;
      latitud: string | null;
      longitud: string | null;
      eta_estimada: string | null;
    }>;
  }>;
}

export interface TrackingPublicoResponse {
  numero_despacho: string;
  ruta_codigo: string;
  secuencia: number;
  estado: string;
  estado_display: string;
  eta_estimada: string | null;
  fecha_llegada_real: string | null;
  vehiculo_lat: string | null;
  vehiculo_lng: string | null;
  proveedor_delivery_externo: string;
  tracking_url_externo: string;
}

const BASE = '/despacho';

function buildQuery(params?: Record<string, string | undefined>): string {
  if (!params) return '';
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v) sp.set(k, v);
  }
  const q = sp.toString();
  return q ? `?${q}` : '';
}

export const tmsService = {
  zonas: {
    list: async (search?: string): Promise<ZonaLogistica[]> => {
      const r = await get<PaginatedResponse<ZonaLogistica> | ZonaLogistica[]>(
        `${BASE}/zonas-logisticas/${buildQuery({ search })}`,
      );
      return toList(r);
    },
    create: (payload: ZonaLogisticaPayload) =>
      post<ZonaLogistica>(`${BASE}/zonas-logisticas/`, payload as unknown as Record<string, unknown>),
    update: (id: string, payload: Partial<ZonaLogisticaPayload>) =>
      patch<ZonaLogistica>(
        `${BASE}/zonas-logisticas/${id}/`,
        payload as unknown as Record<string, unknown>,
      ),
    remove: (id: string) => del<void>(`${BASE}/zonas-logisticas/${id}/`),
  },

  tarifas: {
    list: async (zonaId?: string): Promise<TarifaFlete[]> => {
      const r = await get<PaginatedResponse<TarifaFlete> | TarifaFlete[]>(
        `${BASE}/tarifas-flete/${buildQuery({ zona: zonaId })}`,
      );
      return toList(r);
    },
    create: (payload: TarifaFletePayload) =>
      post<TarifaFlete>(`${BASE}/tarifas-flete/`, payload as unknown as Record<string, unknown>),
    update: (id: string, payload: Partial<TarifaFletePayload>) =>
      patch<TarifaFlete>(
        `${BASE}/tarifas-flete/${id}/`,
        payload as unknown as Record<string, unknown>,
      ),
    remove: (id: string) => del<void>(`${BASE}/tarifas-flete/${id}/`),
  },

  vehiculos: {
    list: async (params?: { estado?: string; search?: string }): Promise<VehiculoTms[]> => {
      const r = await get<PaginatedResponse<VehiculoTms> | VehiculoTms[]>(
        `${BASE}/vehiculos/${buildQuery({ estado: params?.estado, search: params?.search })}`,
      );
      return toList(r);
    },
    create: (payload: VehiculoTmsPayload) =>
      post<VehiculoTms>(`${BASE}/vehiculos/`, payload as unknown as Record<string, unknown>),
    update: (id: string, payload: Partial<VehiculoTmsPayload>) =>
      patch<VehiculoTms>(`${BASE}/vehiculos/${id}/`, payload as unknown as Record<string, unknown>),
    remove: (id: string) => del<void>(`${BASE}/vehiculos/${id}/`),
    actualizarGps: (
      id: string,
      coords: { latitud: string; longitud: string },
      idempotencyKey?: string,
    ) =>
      post<VehiculoTms>(`${BASE}/vehiculos/${id}/actualizar-gps/`, coords, {
        headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() },
      }),
  },

  conductores: {
    list: async (search?: string): Promise<ConductorTms[]> => {
      const r = await get<PaginatedResponse<ConductorTms> | ConductorTms[]>(
        `${BASE}/conductores/${buildQuery({ search })}`,
      );
      return toList(r);
    },
    create: (payload: ConductorTmsPayload) =>
      post<ConductorTms>(`${BASE}/conductores/`, payload as unknown as Record<string, unknown>),
    update: (id: string, payload: Partial<ConductorTmsPayload>) =>
      patch<ConductorTms>(
        `${BASE}/conductores/${id}/`,
        payload as unknown as Record<string, unknown>,
      ),
    remove: (id: string) => del<void>(`${BASE}/conductores/${id}/`),
  },

  rutas: {
    list: async (params?: { estado?: string; search?: string }): Promise<RutaDespachoTms[]> => {
      const r = await get<PaginatedResponse<RutaDespachoTms> | RutaDespachoTms[]>(
        `${BASE}/rutas/${buildQuery({ estado: params?.estado, search: params?.search })}`,
      );
      return toList(r);
    },
    optimizarVrp: (payload: OptimizarVrpPayload, idempotencyKey?: string) =>
      post<OptimizarVrpResponse>(
        `${BASE}/rutas/optimizar-vrp/`,
        payload as unknown as Record<string, unknown>,
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
    iniciar: (id: string, idempotencyKey?: string) =>
      post<RutaDespachoTms>(
        `${BASE}/rutas/${id}/iniciar/`,
        {},
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
    cancelar: (id: string, idempotencyKey?: string) =>
      post<RutaDespachoTms>(
        `${BASE}/rutas/${id}/cancelar/`,
        {},
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
    cerrar: (
      id: string,
      payload?: { kilometraje_final?: string | null; observaciones?: string },
      idempotencyKey?: string,
    ) =>
      post<RutaDespachoTms>(
        `${BASE}/rutas/${id}/cerrar/`,
        (payload ?? {}) as unknown as Record<string, unknown>,
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
    cotizarDelivery: (payload: CotizarDeliveryPayload) =>
      post<Record<string, unknown>>(
        `${BASE}/rutas/cotizar-delivery/`,
        payload as unknown as Record<string, unknown>,
      ),
    solicitarDelivery: (id: string, payload: SolicitarDeliveryPayload, idempotencyKey?: string) =>
      post<Record<string, unknown>>(
        `${BASE}/rutas/${id}/solicitar-delivery/`,
        payload as unknown as Record<string, unknown>,
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
    trackingDelivery: (id: string) =>
      get<Record<string, unknown>>(`${BASE}/rutas/${id}/tracking-delivery/`),
    emitirGuiaSeniat: (
      id: string,
      proveedor: ProveedorGuiaSeniat = 'SIMULADO',
      idempotencyKey?: string,
    ) =>
      post<{
        id_emision: string;
        numero_control: string;
        codigo_validacion: string;
        url_verificacion: string;
        proveedor: string;
      }>(
        `${BASE}/rutas/${id}/emitir-guia-seniat/`,
        { proveedor },
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
    torreControl: (empresaId?: string) =>
      get<TorreControlResponse>(`${BASE}/rutas/torre-control/${buildQuery({ empresa: empresaId })}`),
  },

  paradas: {
    list: async (rutaId?: string): Promise<ParadaEntregaTms[]> => {
      const r = await get<PaginatedResponse<ParadaEntregaTms> | ParadaEntregaTms[]>(
        `${BASE}/paradas/${buildQuery({ ruta: rutaId })}`,
      );
      return toList(r);
    },
    whatsappTracking: (paradaId: string, baseUrl?: string) =>
      get<{
        parada_id: string;
        token_tracking: string;
        tracking_url: string;
        whatsapp_deeplink: string;
        mensaje: string;
      }>(`${BASE}/paradas/${paradaId}/whatsapp-tracking/${buildQuery({ base_url: baseUrl })}`),
  },

  getTrackingPublico: async (token: string): Promise<TrackingPublicoResponse> => {
    const res = await fetch(`${API_URL}${BASE}/tracking/${encodeURIComponent(token)}/`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
    });
    const data = (await res.json().catch(() => ({}))) as Record<string, unknown>;
    if (!res.ok) {
      const msg =
        (typeof data.detail === 'string' && data.detail) || `Tracking no encontrado (${res.status})`;
      throw new Error(msg);
    }
    return data as unknown as TrackingPublicoResponse;
  },
};
