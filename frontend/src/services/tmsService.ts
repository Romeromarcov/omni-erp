/**
 * Servicio TMS Logístico, VRP, Guía SENIAT, PDFs de Galpón, Cumplimiento Vial, QR/PIN, Devoluciones en Puerta y Mapa (PR-10.10 + Plan 12 Ola C).
 *
 * Contratos 1:1 con `backend/apps/despacho/views_tms.py` y `serializers_tms.py`.
 * Decimales/coordenadas/montos viajan como STRING decimal (R-CODE-4).
 */
import { API_URL, get, post, patch, del, fetchBlob } from './api';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';
import { toList, type PaginatedResponse } from '../utils/api';

export type TipoCalculoFlete = 'FIJA' | 'POR_KG' | 'POR_KM' | 'POR_M3' | 'POR_PALETA';
export type TipoVehiculoTms = 'MOTO' | 'PANEL' | 'CAMION_350' | 'CAMION_750' | 'GANDOLA' | 'EXTERNO';
export type EstadoVehiculoTms = 'DISPONIBLE' | 'EN_RUTA' | 'MANTENIMIENTO' | 'INACTIVO';
export type EstadoRutaTms = 'PLANIFICADA' | 'EN_CURSO' | 'COMPLETADA' | 'CANCELADA';
export type ProveedorDelivery = 'PROPIO' | 'SIMULADO' | 'UBER_DIRECT' | 'RIDERY' | 'YUMMY';
export type ProveedorDeliveryExterno = 'SIMULADO' | 'UBER_DIRECT' | 'RIDERY' | 'YUMMY';
export type ProveedorGuiaSeniat = 'SIMULADO' | 'UNIDIGITAL';
export type TipoCausalNovedad = 'ENTREGA_FALLIDA' | 'ENTREGA_PARCIAL' | 'DEVOLUCION_PUERTA';
export type EstadoDevolucionPuerta = 'REGISTRADA_CHOFER' | 'RECIBIDA_GALPON' | 'RECHAZADA';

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
  grado_licencia?: string;
  licencia_vence: string | null;
  fecha_vencimiento_licencia?: string | null;
  fecha_vencimiento_certificado_medico?: string | null;
  pin_configurado?: boolean;
  intentos_fallidos_pin?: number;
  bloqueado_pin_hasta?: string | null;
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
  grado_licencia?: string;
  licencia_vence?: string | null;
  fecha_vencimiento_licencia?: string | null;
  fecha_vencimiento_certificado_medico?: string | null;
  id_vehiculo_asignado?: string | null;
  disponible?: boolean;
  activo?: boolean;
}

export interface ItemParadaTms {
  id_detalle_despacho: string;
  id_producto: string;
  sku: string;
  nombre_producto: string;
  cantidad_despachada: string;
  unidades_por_caja?: number;
  cajas?: number;
  unidades_sueltas?: number;
  etiqueta_empaque?: string;
}

export interface ParadaEntregaTms {
  id_parada: string;
  id_empresa: string;
  id_ruta: string;
  id_despacho: string;
  despacho_numero: string;
  cliente_id?: string | null;
  cliente_nombre?: string;
  cliente_rif?: string;
  documentos_fiscales?: string[];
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
  alerta_desviacion_gps_metros?: string | null;
  total_cajas?: number;
  total_unidades_sueltas?: number;
  etiqueta_empaque?: string;
  items_parada?: ItemParadaTms[];
}

export interface GrupoParadaClienteTms {
  clave_grupo: string;
  id_cliente: string | null;
  cliente_nombre: string;
  cliente_rif: string;
  direccion_texto: string;
  latitud: string | null;
  longitud: string | null;
  secuencia_inicial: number;
  estado_grupo: string;
  cantidad_paradas: number;
  parada_ids: string[];
  despachos: string[];
  facturas: string[];
  total_cajas: number;
  total_unidades_sueltas: number;
  etiqueta_empaque: string;
  peso_total_kg: string;
}

export interface AlertaCumplimientoVial {
  codigo: string;
  entidad: 'CONDUCTOR' | 'VEHICULO' | string;
  tipo_documento: string;
  titular?: string;
  fecha_vencimiento?: string | null;
  dias_restantes?: number | null;
  vencido: boolean;
  critico: boolean;
  severidad: string;
  mensaje: string;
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
  ayudante_nombre?: string;
  ayudante_cedula?: string;
  numeros_precinto?: string;
  alertas_cumplimiento?: AlertaCumplimientoVial[];
  tiene_acceso_qr?: boolean;
  token_acceso_expira_en?: string | null;
  total_cajas?: number;
  total_unidades_sueltas?: number;
  etiqueta_empaque?: string;
  paradas?: ParadaEntregaTms[];
  paradas_agrupadas_por_cliente?: GrupoParadaClienteTms[];
  observaciones?: string;
  activo: boolean;
}

export interface VerificarCumplimientoResponse {
  id_ruta: string;
  codigo: string;
  fecha_referencia: string;
  cumple: boolean;
  tiene_vencidos_criticos: boolean;
  tiene_advertencias: boolean;
  documentos_criticos_vencidos: AlertaCumplimientoVial[];
  alertas: AlertaCumplimientoVial[];
}

export interface AccesoQrRutaResponse {
  id_ruta: string;
  codigo: string;
  token_qr: string;
  token_acceso_qr: string;
  expira_en: string;
  portal_url: string;
}

export interface MapaRutaTmsResponse {
  id_ruta: string;
  codigo: string;
  estado: string;
  origen: { latitud: number; longitud: number; nombre: string } | null;
  vehiculo: {
    id_vehiculo: string;
    placa: string;
    estado: string;
    latitud: number;
    longitud: number;
    gps_actualizado_en: string | null;
  } | null;
  paradas: Array<{
    id_parada: string;
    secuencia: number;
    estado: string;
    despacho_numero: string;
    cliente_nombre: string;
    cliente_rif: string;
    documentos: string[];
    direccion_texto: string;
    latitud: number | null;
    longitud: number | null;
    etiqueta_empaque: string;
  }>;
  paradas_agrupadas_por_cliente: GrupoParadaClienteTms[];
  polilinea: {
    fuente: string;
    coordenadas: Array<[number, number]>;
    distancia_km: number;
    duracion_min: number;
  };
}

export interface CausalNovedadTms {
  id_causal: string;
  id_empresa: string;
  codigo: string;
  nombre: string;
  tipo: TipoCausalNovedad | string;
  tipo_display?: string;
  requiere_foto: boolean;
  activo: boolean;
}

export interface DevolucionPuertaTms {
  id_devolucion_puerta: string;
  id_empresa: string;
  id_ruta: string;
  ruta_codigo?: string;
  id_parada: string | null;
  id_cliente: string;
  cliente_nombre?: string;
  cliente_rif?: string;
  id_factura_historica: string | null;
  factura_numero?: string | null;
  causal: string | null;
  causal_nombre?: string | null;
  items_json: Array<{
    id_producto?: string | null;
    sku: string;
    nombre_producto: string;
    cantidad: string;
    unidades_por_caja?: number;
    cajas?: number;
    unidades_sueltas?: number;
    etiqueta_empaque?: string;
    lote?: string;
    estado?: string;
  }>;
  foto_evidencia: string;
  estado: EstadoDevolucionPuerta | string;
  estado_display?: string;
  observaciones: string;
  fecha_confirmacion: string | null;
  fecha_creacion: string;
  movimientos_inventario?: string[];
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
    origen_lat?: string | null;
    origen_lng?: string | null;
    vehiculo: string | null;
    conductor: string | null;
    distancia_estimada_km: string;
    duracion_estimada_min: number;
    proveedor_delivery_externo: string;
    guia_numero_control: string;
    alertas_cumplimiento?: AlertaCumplimientoVial[];
    paradas: Array<{
      id_parada: string;
      secuencia: number;
      estado: string;
      despacho: string;
      direccion_texto?: string;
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
    configurarPin: (id: string, pin: string, idempotencyKey?: string) =>
      post<{ id_conductor: string; pin_configurado: boolean }>(
        `${BASE}/conductores/${id}/configurar-pin/`,
        { pin },
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
  },

  rutas: {
    list: async (params?: { estado?: string; search?: string }): Promise<RutaDespachoTms[]> => {
      const r = await get<PaginatedResponse<RutaDespachoTms> | RutaDespachoTms[]>(
        `${BASE}/rutas/${buildQuery({ estado: params?.estado, search: params?.search })}`,
      );
      return toList(r);
    },
    update: (
      id: string,
      payload: Partial<
        Pick<RutaDespachoTms, 'id_conductor' | 'id_vehiculo' | 'ayudante_nombre' | 'ayudante_cedula' | 'numeros_precinto' | 'observaciones'>
      >,
    ) => patch<RutaDespachoTms>(`${BASE}/rutas/${id}/`, payload as unknown as Record<string, unknown>),
    optimizarVrp: (payload: OptimizarVrpPayload, idempotencyKey?: string) =>
      post<OptimizarVrpResponse>(
        `${BASE}/rutas/optimizar-vrp/`,
        payload as unknown as Record<string, unknown>,
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
    iniciar: (id: string, idempotencyKey?: string, bloquearSiVencido?: boolean) =>
      post<RutaDespachoTms>(
        `${BASE}/rutas/${id}/iniciar/`,
        bloquearSiVencido ? { bloquear_si_vencido: true } : {},
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
    verificarCumplimiento: (id: string) =>
      get<VerificarCumplimientoResponse>(`${BASE}/rutas/${id}/verificar-cumplimiento/`),
    consolidarParadasCliente: (id: string, idempotencyKey?: string) =>
      post<RutaDespachoTms>(
        `${BASE}/rutas/${id}/consolidar-paradas-cliente/`,
        {},
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
    generarAccesoQr: (
      id: string,
      payload?: { ttl_horas?: number; base_url?: string },
      idempotencyKey?: string,
    ) =>
      post<AccesoQrRutaResponse>(
        `${BASE}/rutas/${id}/generar-acceso-qr/`,
        (payload ?? {}) as unknown as Record<string, unknown>,
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
    descargarManifiestoPdf: (id: string, baseUrl?: string) =>
      fetchBlob(`${BASE}/rutas/${id}/manifiesto-pdf/${buildQuery({ base_url: baseUrl })}`),
    descargarConsolidadoCargaPdf: (id: string) =>
      fetchBlob(`${BASE}/rutas/${id}/consolidado-carga-pdf/`),
    mapaRuta: (id: string, usarOsrm = false) =>
      get<MapaRutaTmsResponse>(
        `${BASE}/rutas/${id}/mapa-ruta/${buildQuery({ usar_osrm: usarOsrm ? '1' : undefined })}`,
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

  causales: {
    list: async (tipo?: string): Promise<CausalNovedadTms[]> => {
      const r = await get<PaginatedResponse<CausalNovedadTms> | CausalNovedadTms[]>(
        `${BASE}/causales-novedad/${buildQuery({ tipo })}`,
      );
      return toList(r);
    },
    cargarCatalogo: (idempotencyKey?: string) =>
      post<{ creadas: number; actualizadas: number; total: number; causales: CausalNovedadTms[] }>(
        `${BASE}/causales-novedad/cargar-catalogo/`,
        {},
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
  },

  devolucionesPuerta: {
    list: async (params?: { ruta?: string; estado?: string }): Promise<DevolucionPuertaTms[]> => {
      const r = await get<PaginatedResponse<DevolucionPuertaTms> | DevolucionPuertaTms[]>(
        `${BASE}/devoluciones-puerta/${buildQuery({ ruta: params?.ruta, estado: params?.estado })}`,
      );
      return toList(r);
    },
    confirmarRecepcion: (
      id: string,
      payload?: {
        decision?: 'RECIBIDA_GALPON' | 'RECHAZADA';
        ingresar_inventario?: boolean;
        observaciones?: string;
      },
      idempotencyKey?: string,
    ) =>
      post<DevolucionPuertaTms>(
        `${BASE}/devoluciones-puerta/${id}/confirmar-recepcion/`,
        (payload ?? {}) as unknown as Record<string, unknown>,
        { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
      ),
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
