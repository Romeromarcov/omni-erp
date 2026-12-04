/**
 * Cliente REST para la micro-app desacoplada Flota Patrimonial (Plan 10 · PR-10.11).
 *
 * Contratos 1:1 con `backend/apps/flota/views.py` y `serializers.py`.
 * Decimales viajan como STRING decimal (R-CODE-4).
 */
import { get, post, patch, del } from './api';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';
import { toList, type PaginatedResponse } from '../utils/api';

export type TipoUnidadFlota =
  | 'SEDAN'
  | 'PICKUP'
  | 'PANEL'
  | 'CAMION_350'
  | 'CAMION_750'
  | 'GANDOLA'
  | 'MOTO'
  | 'MAQUINARIA'
  | 'OTRO';

export type TipoCombustibleFlota = 'GASOLINA' | 'DIESEL' | 'GAS_GNV' | 'ELECTRICO' | 'HIBRIDO';
export type EstadoUnidadFlota = 'ACTIVA' | 'EN_MANTENIMIENTO' | 'INACTIVA' | 'DESINCORPORADA';
export type TipoMantenimientoFlota = 'PREVENTIVO' | 'CORRECTIVO' | 'INSPECCION' | 'CAUCHO_BATERIA';
export type EstadoMantenimientoFlota = 'PROGRAMADO' | 'EN_TALLER' | 'COMPLETADO' | 'CANCELADO';
export type TipoDocumentoVehiculo =
  | 'RCV'
  | 'SEGURO_CASCO'
  | 'TRIMESTRE_MUNICIPAL'
  | 'CERTIFICADO_CIRCULACION'
  | 'PERMISO_SADA'
  | 'PERMISO_RACDA'
  | 'INSPECCION_INTT'
  | 'OTRO';
export type EstadoDocumentoVehiculo = 'VIGENTE' | 'POR_VENCER' | 'VENCIDO' | 'RENOVADO';
export type AmbitoFlota = 'FISCAL' | 'GERENCIAL';

export interface UnidadFlota {
  id_unidad: string;
  id_empresa: string;
  codigo: string;
  placa: string;
  marca: string;
  modelo: string;
  anio: number;
  vin_serial_carroceria: string;
  serial_motor: string;
  color: string;
  tipo_unidad: TipoUnidadFlota | string;
  tipo_combustible: TipoCombustibleFlota | string;
  estado: EstadoUnidadFlota | string;
  odometro_actual_km: string;
  capacidad_tanque_litros: string;
  rendimiento_esperado_kml: string;
  tolerancia_rendimiento_pct: string;
  fecha_adquisicion: string | null;
  costo_adquisicion_usd: string;
  intervalo_mantenimiento_km: number;
  proximo_mantenimiento_km: string | null;
  id_vehiculo_tms: string | null;
  vehiculo_tms_placa?: string | null;
  id_centro_costo: string | null;
  centro_costo_nombre?: string | null;
  id_empleado_asignado: number | null;
  conductor_asignado_nombre: string;
  observaciones: string;
  referencia_externa?: string | null;
  activo: boolean;
}

export interface UnidadFlotaPayload {
  codigo: string;
  placa: string;
  marca: string;
  modelo: string;
  anio?: number;
  vin_serial_carroceria?: string;
  serial_motor?: string;
  color?: string;
  tipo_unidad: TipoUnidadFlota;
  tipo_combustible: TipoCombustibleFlota;
  estado?: EstadoUnidadFlota;
  odometro_actual_km?: string;
  capacidad_tanque_litros?: string;
  rendimiento_esperado_kml?: string;
  tolerancia_rendimiento_pct?: string;
  fecha_adquisicion?: string | null;
  costo_adquisicion_usd?: string;
  intervalo_mantenimiento_km?: number;
  proximo_mantenimiento_km?: string | null;
  id_vehiculo_tms?: string | null;
  id_centro_costo?: string | null;
  id_empleado_asignado?: number | null;
  conductor_asignado_nombre?: string;
  observaciones?: string;
}

export interface LecturaOdometro {
  id_lectura: string;
  id_unidad: string;
  unidad_codigo?: string;
  unidad_placa?: string;
  fecha_lectura: string;
  odometro_km: string;
  origen: 'MANUAL' | 'COMBUSTIBLE' | 'MANTENIMIENTO' | 'GPS' | 'RUTA_TMS' | string;
  observaciones: string;
}

export interface CargaCombustible {
  id_carga: string;
  id_unidad: string;
  unidad_codigo?: string;
  unidad_placa?: string;
  fecha_carga: string;
  tipo_combustible: TipoCombustibleFlota | string;
  litros: string;
  precio_unitario_usd: string;
  monto_total_usd: string;
  id_moneda: string | null;
  moneda_codigo?: string | null;
  monto_moneda_original: string | null;
  tasa_cambio: string;
  odometro_km: string;
  odometro_anterior_km: string | null;
  km_recorridos: string | null;
  rendimiento_kml: string | null;
  tanque_lleno: boolean;
  alerta_consumo: boolean;
  motivo_alerta: string;
  estacion_servicio: string;
  numero_comprobante: string;
  ambito: AmbitoFlota | string;
  id_gasto: string | null;
  observaciones: string;
}

export interface CargaCombustiblePayload {
  id_unidad: string;
  fecha_carga: string;
  tipo_combustible?: TipoCombustibleFlota;
  litros: string;
  precio_unitario_usd?: string;
  monto_total_usd?: string;
  odometro_km: string;
  tanque_lleno?: boolean;
  estacion_servicio?: string;
  numero_comprobante?: string;
  ambito?: AmbitoFlota;
  observaciones?: string;
  generar_gasto?: boolean;
  aprobar_gasto_auto?: boolean;
  id_categoria_gasto?: string | null;
  id_proveedor?: string | null;
}

export interface MantenimientoVehiculo {
  id_mantenimiento: string;
  id_unidad: string;
  unidad_codigo?: string;
  unidad_placa?: string;
  tipo: TipoMantenimientoFlota | string;
  estado: EstadoMantenimientoFlota | string;
  titulo: string;
  descripcion: string;
  fecha_programada: string;
  fecha_inicio: string | null;
  fecha_completado: string | null;
  odometro_km: string | null;
  proximo_servicio_km: string | null;
  costo_mano_obra_usd: string;
  costo_repuestos_usd: string;
  costo_total_usd: string;
  ambito: AmbitoFlota | string;
  taller_externo: string;
  numero_comprobante?: string;
  numero_factura: string;
  id_proveedor: string | null;
  proveedor_nombre?: string | null;
  id_gasto: string | null;
}

export interface MantenimientoVehiculoPayload {
  id_unidad: string;
  tipo: TipoMantenimientoFlota;
  titulo: string;
  descripcion?: string;
  fecha_programada: string;
  costo_mano_obra_usd?: string;
  costo_repuestos_usd?: string;
  ambito?: AmbitoFlota;
  taller_externo?: string;
  numero_factura?: string;
  id_proveedor?: string | null;
}

export interface RepuestoMantenimientoItem {
  id_producto: string;
  id_almacen: string;
  cantidad: string;
  observaciones?: string;
}

export interface DetalleRepuestoMantenimiento {
  id_detalle_repuesto: string;
  id_mantenimiento: string;
  id_producto: string;
  producto_nombre?: string;
  id_almacen: string;
  almacen_nombre?: string;
  cantidad: string;
  costo_unitario_usd: string;
  costo_total_usd: string;
  id_movimiento_inventario: string | null;
  observaciones: string;
}

export interface CompletarMantenimientoPayload {
  fecha_completado?: string;
  odometro_km?: string | null;
  costo_mano_obra_usd?: string;
  costo_repuestos_usd?: string;
  proximo_servicio_km?: string | null;
  taller_externo?: string;
  numero_factura?: string;
  id_proveedor?: string | null;
  generar_gasto?: boolean;
  aprobar_gasto_auto?: boolean;
  repuestos?: RepuestoMantenimientoItem[];
  idempotencyKey?: string;
}

export interface DocumentoVehiculo {
  id_documento: string;
  id_unidad: string;
  unidad_codigo?: string;
  unidad_placa?: string;
  tipo_documento: TipoDocumentoVehiculo | string;
  numero_documento: string;
  entidad_emisora: string;
  fecha_emision: string | null;
  fecha_vencimiento: string;
  dias_alerta_previa: number;
  costo_prima_usd: string;
  estado: EstadoDocumentoVehiculo | string;
  ultima_alerta_en: string | null;
  archivo_url: string;
  observaciones: string;
}

export interface DocumentoVehiculoPayload {
  id_unidad: string;
  tipo_documento: TipoDocumentoVehiculo;
  numero_documento: string;
  entidad_emisora?: string;
  fecha_emision?: string | null;
  fecha_vencimiento: string;
  dias_alerta_previa?: number;
  costo_prima_usd?: string;
  estado?: EstadoDocumentoVehiculo;
  archivo_url?: string;
  observaciones?: string;
}

export interface HistorialAsignacionConductor {
  id_asignacion: string;
  id_unidad: string;
  unidad_codigo?: string;
  unidad_placa?: string;
  id_empleado: number | null;
  id_conductor_tms: string | null;
  conductor_nombre: string;
  conductor_cedula: string;
  fecha_inicio: string;
  fecha_fin: string | null;
  odometro_inicio_km: string;
  odometro_fin_km: string | null;
  vigente: boolean;
  observaciones: string;
}

export interface TcoUnidadItem {
  id_unidad: string;
  codigo: string;
  placa: string;
  marca_modelo: string;
  estado: string;
  odometro_actual_km: string;
  costo_adquisicion_usd: string;
  costo_combustible_usd: string;
  costo_mantenimiento_usd: string;
  costo_documentos_usd: string;
  costo_total_operativo_usd: string;
  total_litros: string;
  km_recorridos: string;
  costo_por_km_usd: string;
  rendimiento_promedio_kml: string;
  cantidad_mantenimientos: number;
  alertas: {
    combustible: number;
    documentos_vencidos: number;
    documentos_por_vencer: number;
    mantenimiento_vencido_km: boolean;
  };
}

export interface TcoFlotaResumen {
  empresa_id: string;
  total_unidades: number;
  unidades_activas: number;
  unidades_en_mantenimiento: number;
  costo_combustible_usd: string;
  costo_mantenimiento_usd: string;
  costo_documentos_usd: string;
  costo_total_operativo_usd: string;
  total_km_recorridos: string;
  total_litros: string;
  alertas_totales: {
    combustible: number;
    documentos_vencidos: number;
    documentos_por_vencer: number;
    mantenimiento_vencido_km: number;
  };
  unidades: TcoUnidadItem[];
}

export interface EvaluarVencimientosResponse {
  empresa_id: string;
  fecha_referencia: string;
  evaluados: number;
  vencidos: number;
  por_vencer: number;
  alertas: number;
}

function buildQuery(params?: Record<string, string | undefined>): string {
  if (!params) return '';
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== '') qs.set(k, v);
  });
  const s = qs.toString();
  return s ? `?${s}` : '';
}

const BASE = '/flota';

export const flotaService = {
  // Unidades
  listUnidades: async (params?: { estado?: string; search?: string }): Promise<UnidadFlota[]> => {
    const res = await get<PaginatedResponse<UnidadFlota> | UnidadFlota[]>(
      `${BASE}/unidades/${buildQuery(params)}`,
    );
    return toList<UnidadFlota>(res);
  },

  createUnidad: async (payload: UnidadFlotaPayload): Promise<UnidadFlota> =>
    post<UnidadFlota>(`${BASE}/unidades/`, payload as unknown as Record<string, unknown>),

  updateUnidad: async (id: string, payload: Partial<UnidadFlotaPayload>): Promise<UnidadFlota> =>
    patch<UnidadFlota>(`${BASE}/unidades/${id}/`, payload as unknown as Record<string, unknown>),

  deleteUnidad: async (id: string): Promise<void> => {
    await del<void>(`${BASE}/unidades/${id}/`);
  },

  getTcoResumen: async (params?: { fecha_desde?: string; fecha_hasta?: string }): Promise<TcoFlotaResumen> =>
    get<TcoFlotaResumen>(`${BASE}/unidades/tco-resumen/${buildQuery(params)}`),

  getTcoUnidad: async (id: string, params?: { fecha_desde?: string; fecha_hasta?: string }): Promise<TcoUnidadItem> =>
    get<TcoUnidadItem>(`${BASE}/unidades/${id}/tco/${buildQuery(params)}`),

  registrarOdometro: async (
    idUnidad: string,
    payload: { odometro_km: string; origen?: string; observaciones?: string },
    idempotencyKey?: string,
  ): Promise<LecturaOdometro> =>
    post<LecturaOdometro>(
      `${BASE}/unidades/${idUnidad}/registrar-odometro/`,
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
    ),

  asignarConductor: async (
    idUnidad: string,
    payload: {
      conductor_nombre?: string;
      conductor_cedula?: string;
      id_empleado?: number | null;
      id_conductor_tms?: string | null;
      observaciones?: string;
    },
    idempotencyKey?: string,
  ): Promise<HistorialAsignacionConductor> =>
    post<HistorialAsignacionConductor>(
      `${BASE}/unidades/${idUnidad}/asignar-conductor/`,
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
    ),

  // Lecturas odómetro
  listLecturasOdometro: async (params?: { id_unidad?: string }): Promise<LecturaOdometro[]> => {
    const res = await get<PaginatedResponse<LecturaOdometro> | LecturaOdometro[]>(
      `${BASE}/lecturas-odometro/${buildQuery(params)}`,
    );
    return toList<LecturaOdometro>(res);
  },

  // Combustible
  listCargasCombustible: async (params?: {
    id_unidad?: string;
    alerta_consumo?: string;
  }): Promise<CargaCombustible[]> => {
    const res = await get<PaginatedResponse<CargaCombustible> | CargaCombustible[]>(
      `${BASE}/cargas-combustible/${buildQuery(params)}`,
    );
    return toList<CargaCombustible>(res);
  },

  createCargaCombustible: async (payload: CargaCombustiblePayload): Promise<CargaCombustible> =>
    post<CargaCombustible>(`${BASE}/cargas-combustible/`, payload as unknown as Record<string, unknown>),

  // Mantenimientos
  listMantenimientos: async (params?: {
    id_unidad?: string;
    estado?: string;
  }): Promise<MantenimientoVehiculo[]> => {
    const res = await get<PaginatedResponse<MantenimientoVehiculo> | MantenimientoVehiculo[]>(
      `${BASE}/mantenimientos/${buildQuery(params)}`,
    );
    return toList<MantenimientoVehiculo>(res);
  },

  createMantenimiento: async (payload: MantenimientoVehiculoPayload): Promise<MantenimientoVehiculo> =>
    post<MantenimientoVehiculo>(`${BASE}/mantenimientos/`, payload as unknown as Record<string, unknown>),

  iniciarMantenimiento: async (id: string, idempotencyKey?: string): Promise<MantenimientoVehiculo> =>
    post<MantenimientoVehiculo>(
      `${BASE}/mantenimientos/${id}/iniciar/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
    ),

  completarMantenimiento: async (
    id: string,
    payload: CompletarMantenimientoPayload,
  ): Promise<MantenimientoVehiculo> => {
    const { idempotencyKey, ...body } = payload;
    return post<MantenimientoVehiculo>(
      `${BASE}/mantenimientos/${id}/completar/`,
      body as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
    );
  },

  consumirRepuestosMantenimiento: async (
    id: string,
    repuestos: RepuestoMantenimientoItem[],
    idempotencyKey?: string,
  ): Promise<MantenimientoVehiculo> =>
    post<MantenimientoVehiculo>(
      `${BASE}/mantenimientos/${id}/consumir-repuestos/`,
      { repuestos } as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
    ),

  cancelarMantenimiento: async (id: string, idempotencyKey?: string): Promise<MantenimientoVehiculo> =>
    post<MantenimientoVehiculo>(
      `${BASE}/mantenimientos/${id}/cancelar/`,
      {},
      { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
    ),

  // Documentos
  listDocumentos: async (params?: { id_unidad?: string; estado?: string }): Promise<DocumentoVehiculo[]> => {
    const res = await get<PaginatedResponse<DocumentoVehiculo> | DocumentoVehiculo[]>(
      `${BASE}/documentos/${buildQuery(params)}`,
    );
    return toList<DocumentoVehiculo>(res);
  },

  createDocumento: async (payload: DocumentoVehiculoPayload): Promise<DocumentoVehiculo> =>
    post<DocumentoVehiculo>(`${BASE}/documentos/`, payload as unknown as Record<string, unknown>),

  evaluarVencimientos: async (
    fechaReferencia?: string,
    idempotencyKey?: string,
  ): Promise<EvaluarVencimientosResponse> =>
    post<EvaluarVencimientosResponse>(
      `${BASE}/documentos/evaluar-vencimientos/`,
      fechaReferencia ? { fecha_referencia: fechaReferencia } : {},
      { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
    ),

  // Asignaciones
  listAsignaciones: async (params?: { id_unidad?: string; vigente?: string }): Promise<HistorialAsignacionConductor[]> => {
    const res = await get<PaginatedResponse<HistorialAsignacionConductor> | HistorialAsignacionConductor[]>(
      `${BASE}/asignaciones/${buildQuery(params)}`,
    );
    return toList<HistorialAsignacionConductor>(res);
  },
};
