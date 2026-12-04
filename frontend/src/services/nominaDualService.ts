/**
 * Servicio de Nómina Dual VE (Plan 10 — PR-10.9).
 *
 * Conecta los endpoints de Plan 09 Ola 3B (`apps/nomina/views_dual.py` y `views.py`):
 *   - CRUD `/nomina/fichas-salariales-dual/`
 *   - CRUD + `/anular/` `/nomina/prestamos-empleados/`
 *   - POST `/nomina/procesos-nomina/procesar-dual/` (@idempotent -> Idempotency-Key)
 *   - GET `/nomina/dispersiones-nomina/` + POST `/{id}/marcar-pagado/` + GET `/arqueo-efectivo/`
 *   - POST `/nomina/simulador-liquidacion/`
 *   - GET `/nomina/procesos-nomina/{id}/exportar-banco/?banco=...`
 *   - GET `/nomina/procesos-nomina/{id}/exportar-parafiscal/?ente=...`
 *   - GET `/nomina/nominas/{id}/recibo-pdf/?modo=SEPARADO|CONSOLIDADO`
 *
 * Todos los montos y tasas viajan como STRING decimal (R-CODE-4).
 */
import { get, post, patch, del } from './api';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';
import { toList, type PaginatedResponse } from '../utils/api';
import { descargarArchivoAutenticado } from '../utils/descarga';
import type { ProcesoNomina } from './nominaService';

export type CanalPagoNomina =
  | 'TRANSFERENCIA_BS'
  | 'EFECTIVO_USD'
  | 'ZELLE'
  | 'USDT_BINANCE'
  | 'PAGO_MOVIL'
  | 'OTRO';

export type TipoCuentaFormal = 'CORRIENTE' | 'AHORRO';
export type AmbitoNomina = 'FISCAL' | 'GERENCIAL';
export type TipoCreditoPrestamo = 'PRESTAMO' | 'ANTICIPO_PRESTACIONES';
export type EstadoPrestamo = 'ACTIVO' | 'PAGADO' | 'ANULADO';
export type EstadoDispersion = 'PENDIENTE' | 'PAGADO' | 'ANULADO';
export type EstadoDocumentoLaboral = 'BORRADOR' | 'APROBADA' | 'PAGADA' | 'ANULADA';
export type FormatoBancoNomina = 'BANESCO_TXT' | 'MERCANTIL_TXT' | 'BDV_TXT';
export type EnteParafiscal = 'FAOV' | 'IVSS_TIUNA' | 'INCES' | 'ISLR_ARC';
export type ModoReciboPdf = 'SEPARADO' | 'CONSOLIDADO';

export interface FichaSalarialDual {
  id_ficha: string;
  id_empresa: string;
  id_empleado: number;
  empleado_nombre: string;
  empleado_cedula: string;
  salario_base_formal_ves: string;
  cestaticket_mensual_ves: string;
  porcentaje_ari: string;
  cargas_familiares: number;
  banco_formal: string;
  cuenta_bancaria_formal: string;
  tipo_cuenta_formal: TipoCuentaFormal | string;
  paquete_objetivo_mensual: string;
  moneda_paquete: string | null;
  bono_fijo_gerencial: string;
  canal_pago_gerencial: CanalPagoNomina | string;
  referencia_pago_gerencial: string;
  activo: boolean;
  fecha_creacion?: string;
  fecha_actualizacion?: string;
}

export interface FichaSalarialDualPayload {
  id_empresa: string;
  id_empleado: number;
  salario_base_formal_ves: string;
  cestaticket_mensual_ves: string;
  porcentaje_ari: string;
  cargas_familiares: number;
  banco_formal: string;
  cuenta_bancaria_formal: string;
  tipo_cuenta_formal: TipoCuentaFormal;
  paquete_objetivo_mensual: string;
  moneda_paquete?: string | null;
  bono_fijo_gerencial: string;
  canal_pago_gerencial: CanalPagoNomina;
  referencia_pago_gerencial: string;
  activo: boolean;
}

export interface PrestamoEmpleado {
  id_prestamo: string;
  id_empresa: string;
  id_empleado: number;
  empleado_nombre: string;
  tipo_credito?: TipoCreditoPrestamo | string;
  ambito_descuento: AmbitoNomina | string;
  moneda: string | null;
  monto_principal: string;
  cuotas_totales: number;
  cuotas_pagadas: number;
  monto_cuota: string;
  saldo_pendiente: string;
  fecha_otorgamiento: string;
  estado: EstadoPrestamo | string;
  observaciones: string;
  activo: boolean;
  fecha_creacion?: string;
  fecha_actualizacion?: string;
}

export interface PrestamoEmpleadoPayload {
  id_empresa: string;
  id_empleado: number;
  tipo_credito?: TipoCreditoPrestamo;
  ambito_descuento: AmbitoNomina;
  moneda?: string | null;
  monto_principal: string;
  cuotas_totales: number;
  monto_cuota: string;
  saldo_pendiente: string;
  fecha_otorgamiento: string;
  observaciones?: string;
  activo?: boolean;
}

export interface VacacionIndividual {
  id_vacacion: string;
  id_empresa: string;
  id_empleado: number;
  empleado_nombre: string;
  empleado_cedula: string;
  periodo_correspondiente_anio: number;
  fecha_inicio: string;
  fecha_fin: string;
  dias_base: number;
  dias_adicionales: number;
  dias_disfrute: string;
  dias_bono_vacacional: string;
  salario_normal_mensual: string;
  salario_normal_diario: string;
  monto_vacaciones: string;
  monto_bono_vacacional: string;
  deducciones: string;
  monto_total: string;
  estado: EstadoDocumentoLaboral | string;
  id_asiento_contable: string | null;
  id_cuenta_bancaria: string | null;
  fecha_pago: string | null;
  observaciones: string;
}

export interface VacacionIndividualPayload {
  id_empresa?: string;
  id_empleado: number;
  fecha_inicio: string;
  fecha_fin: string;
  dias_disfrute?: string | null;
  dias_bono_vacacional?: string | null;
  salario_normal_mensual?: string | null;
  deducciones?: string;
  observaciones?: string;
}

export interface LiquidacionEmpleado {
  id_liquidacion: string;
  id_empresa: string;
  id_empleado: number;
  empleado_nombre: string;
  empleado_cedula: string;
  fecha_ingreso: string;
  fecha_egreso: string;
  motivo_egreso: string;
  despido_injustificado: boolean;
  salario_normal_mensual: string;
  salario_integral_mensual: string;
  regimen_aplicado: string;
  prestaciones_aplicadas: string;
  vacaciones_fraccionadas: string;
  bono_vacacional_fraccionado: string;
  utilidades_fraccionadas: string;
  indemnizacion_art92: string;
  deduccion_anticipos_art144: string;
  deduccion_prestamos: string;
  total_bruto: string;
  total_deducciones: string;
  neto_pagar: string;
  estado: EstadoDocumentoLaboral | string;
  id_asiento_contable: string | null;
  fecha_pago: string | null;
}

export interface LiquidacionEmpleadoPayload {
  id_empresa?: string;
  id_empleado: number;
  fecha_egreso: string;
  motivo_egreso?: string;
  salario_normal_mensual?: string | null;
  salario_integral_mensual?: string | null;
  dias_vacaciones_pendientes?: string | null;
  despido_injustificado?: boolean | null;
  observaciones?: string;
}

export interface DispersionPagoNomina {
  id_dispersion: string;
  id_empresa: string;
  id_proceso_nomina: string;
  id_nomina: string;
  id_empleado: number;
  empleado_nombre: string;
  empleado_cedula: string;
  ambito: AmbitoNomina | string;
  canal_pago: CanalPagoNomina | string;
  moneda: string | null;
  monto: string;
  desglose_denominaciones: Record<string, unknown>;
  referencia_destino: string;
  estado: EstadoDispersion | string;
  activo: boolean;
  fecha_creacion?: string;
}

export interface ArqueoEmpleadoDetalle {
  empleado_id: string;
  empleado_nombre: string;
  monto: string;
  billetes: Record<string, number>;
  centavos_residuales: string;
}

export interface ArqueoEfectivoResponse {
  total_efectivo_usd: string;
  total_centavos_residuales_usd: string;
  boveda_billetes: Record<string, number>;
  empleados: ArqueoEmpleadoDetalle[];
}

export interface ProcesarNominaDualPayload {
  id_empresa?: string;
  id_periodo_nomina: string;
  tasa_bcv?: string | null;
  incluir_asistencia?: boolean;
  amortizar_prestamos?: boolean;
  generar_dispersion?: boolean;
  empleados?: Record<string, Record<string, unknown>>;
}

export interface ProcesarNominaDualResponse {
  tasa_bcv_aplicada: string;
  proceso_fiscal: ProcesoNomina;
  proceso_gerencial: ProcesoNomina;
  asiento_fiscal_id: string | null;
  asiento_gerencial_id: string | null;
  total_dispersiones: number;
}

export interface SimuladorLiquidacionPayload {
  id_empresa?: string;
  id_empleado: number;
  salario_mensual_integral: string;
  fecha_egreso: string;
  dias_vacaciones_pendientes?: number;
  despido_injustificado?: boolean;
  tasa_interes_prestaciones?: string;
}

export interface SimuladorLiquidacionResponse {
  empleado_id: string;
  fecha_ingreso: string;
  fecha_egreso: string;
  dias_servicio: number;
  anios_antiguedad_completos: number;
  salario_diario_integral: string;
  garantia_art142_capital: string;
  intereses_prestaciones: string;
  retroactividad_art142_c: string;
  regimen_aplicado: string;
  prestaciones_aplicadas: string;
  vacaciones_fraccionadas: string;
  bono_vacacional_fraccionado: string;
  vacaciones_pendientes: string;
  utilidades_fraccionadas: string;
  indemnizacion_art92: string;
  deduccion_prestamos_pendientes: string;
  total_bruto: string;
  neto_liquidacion: string;
}

const BASE = '/nomina';
const FICHAS = `${BASE}/fichas-salariales-dual`;
const PRESTAMOS = `${BASE}/prestamos-empleados`;
const DISPERSIONES = `${BASE}/dispersiones-nomina`;

function buildQuery(params?: Record<string, string | undefined>): string {
  if (!params) return '';
  const searchParams = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v) searchParams.set(k, v);
  }
  const qs = searchParams.toString();
  return qs ? `?${qs}` : '';
}

export const fichasSalarialesDualService = {
  list: async (params?: { canal_pago_gerencial?: string; search?: string }): Promise<FichaSalarialDual[]> => {
    const qs = buildQuery({
      canal_pago_gerencial: params?.canal_pago_gerencial,
      search: params?.search,
    });
    const r = await get<PaginatedResponse<FichaSalarialDual> | FichaSalarialDual[]>(`${FICHAS}/${qs}`);
    return toList<FichaSalarialDual>(r);
  },

  create: async (payload: FichaSalarialDualPayload): Promise<FichaSalarialDual> =>
    post<FichaSalarialDual>(`${FICHAS}/`, payload as unknown as Record<string, unknown>),

  update: async (id: string, payload: Partial<FichaSalarialDualPayload>): Promise<FichaSalarialDual> =>
    patch<FichaSalarialDual>(`${FICHAS}/${id}/`, payload as unknown as Record<string, unknown>),

  remove: async (id: string): Promise<void> => {
    await del<void>(`${FICHAS}/${id}/`);
  },
};

export const prestamosEmpleadosService = {
  list: async (params?: { estado?: string; ambito_descuento?: string; search?: string }): Promise<PrestamoEmpleado[]> => {
    const qs = buildQuery({
      estado: params?.estado,
      ambito_descuento: params?.ambito_descuento,
      search: params?.search,
    });
    const r = await get<PaginatedResponse<PrestamoEmpleado> | PrestamoEmpleado[]>(`${PRESTAMOS}/${qs}`);
    return toList<PrestamoEmpleado>(r);
  },

  create: async (payload: PrestamoEmpleadoPayload): Promise<PrestamoEmpleado> =>
    post<PrestamoEmpleado>(`${PRESTAMOS}/`, payload as unknown as Record<string, unknown>),

  update: async (id: string, payload: Partial<PrestamoEmpleadoPayload>): Promise<PrestamoEmpleado> =>
    patch<PrestamoEmpleado>(`${PRESTAMOS}/${id}/`, payload as unknown as Record<string, unknown>),

  anular: async (id: string): Promise<PrestamoEmpleado> =>
    post<PrestamoEmpleado>(`${PRESTAMOS}/${id}/anular/`, {}),
};

export const nominaDualService = {
  procesarDual: async (
    payload: ProcesarNominaDualPayload,
    idempotencyKey?: string,
  ): Promise<ProcesarNominaDualResponse> =>
    post<ProcesarNominaDualResponse>(
      `${BASE}/procesos-nomina/procesar-dual/`,
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: idempotencyKey ?? newIdempotencyKey() } },
    ),

  listarDispersiones: async (params?: {
    id_proceso_nomina?: string;
    canal_pago?: string;
    estado?: string;
  }): Promise<DispersionPagoNomina[]> => {
    const qs = buildQuery({
      id_proceso_nomina: params?.id_proceso_nomina,
      canal_pago: params?.canal_pago,
      estado: params?.estado,
    });
    const r = await get<PaginatedResponse<DispersionPagoNomina> | DispersionPagoNomina[]>(
      `${DISPERSIONES}/${qs}`,
    );
    return toList<DispersionPagoNomina>(r);
  },

  marcarDispersionPagada: async (id: string): Promise<DispersionPagoNomina> =>
    post<DispersionPagoNomina>(`${DISPERSIONES}/${id}/marcar-pagado/`, {}),

  obtenerArqueoEfectivo: async (procesoId?: string): Promise<ArqueoEfectivoResponse> => {
    const qs = buildQuery({ id_proceso_nomina: procesoId });
    return get<ArqueoEfectivoResponse>(`${DISPERSIONES}/arqueo-efectivo/${qs}`);
  },

  simularLiquidacion: async (
    payload: SimuladorLiquidacionPayload,
  ): Promise<SimuladorLiquidacionResponse> =>
    post<SimuladorLiquidacionResponse>(
      `${BASE}/simulador-liquidacion/`,
      payload as unknown as Record<string, unknown>,
    ),

  exportarTxtBanco: async (procesoId: string, banco: FormatoBancoNomina): Promise<void> =>
    descargarArchivoAutenticado(
      `${BASE}/procesos-nomina/${procesoId}/exportar-banco/?banco=${encodeURIComponent(banco)}`,
      `nomina_${banco.toLowerCase()}_${procesoId.slice(0, 8)}.txt`,
    ),

  exportarTxtParafiscal: async (procesoId: string, ente: EnteParafiscal): Promise<void> =>
    descargarArchivoAutenticado(
      `${BASE}/procesos-nomina/${procesoId}/exportar-parafiscal/?ente=${encodeURIComponent(ente)}`,
      `parafiscal_${ente.toLowerCase()}_${procesoId.slice(0, 8)}.txt`,
    ),

  descargarReciboPdf: async (nominaId: string, modo: ModoReciboPdf = 'SEPARADO'): Promise<void> =>
    descargarArchivoAutenticado(
      `${BASE}/nominas/${nominaId}/recibo-pdf/?modo=${encodeURIComponent(modo)}`,
      `recibo_nomina_${modo.toLowerCase()}_${nominaId.slice(0, 8)}.pdf`,
    ),
};

export const vacacionesIndividualesService = {
  list: async (params?: { estado?: string }): Promise<VacacionIndividual[]> => {
    const qs = buildQuery({ estado: params?.estado });
    const r = await get<PaginatedResponse<VacacionIndividual> | VacacionIndividual[]>(
      `${BASE}/vacaciones-individuales/${qs}`,
    );
    return toList<VacacionIndividual>(r);
  },
  create: async (payload: VacacionIndividualPayload): Promise<VacacionIndividual> =>
    post<VacacionIndividual>(
      `${BASE}/vacaciones-individuales/`,
      payload as unknown as Record<string, unknown>,
    ),
  aprobar: async (id: string): Promise<VacacionIndividual> =>
    post<VacacionIndividual>(`${BASE}/vacaciones-individuales/${id}/aprobar/`, {}),
  pagar: async (
    id: string,
    payload: { id_cuenta_bancaria?: string; fecha_pago?: string; referencia?: string },
  ): Promise<VacacionIndividual> =>
    post<VacacionIndividual>(
      `${BASE}/vacaciones-individuales/${id}/pagar/`,
      payload as unknown as Record<string, unknown>,
    ),
  anular: async (id: string): Promise<VacacionIndividual> =>
    post<VacacionIndividual>(`${BASE}/vacaciones-individuales/${id}/anular/`, {}),
};

export const liquidacionesEmpleadosService = {
  list: async (params?: { estado?: string }): Promise<LiquidacionEmpleado[]> => {
    const qs = buildQuery({ estado: params?.estado });
    const r = await get<PaginatedResponse<LiquidacionEmpleado> | LiquidacionEmpleado[]>(
      `${BASE}/liquidaciones-empleados/${qs}`,
    );
    return toList<LiquidacionEmpleado>(r);
  },
  create: async (payload: LiquidacionEmpleadoPayload): Promise<LiquidacionEmpleado> =>
    post<LiquidacionEmpleado>(
      `${BASE}/liquidaciones-empleados/`,
      payload as unknown as Record<string, unknown>,
    ),
  aprobar: async (id: string): Promise<LiquidacionEmpleado> =>
    post<LiquidacionEmpleado>(`${BASE}/liquidaciones-empleados/${id}/aprobar/`, {}),
  pagar: async (
    id: string,
    payload: { id_cuenta_bancaria?: string; fecha_pago?: string; referencia?: string },
  ): Promise<LiquidacionEmpleado> =>
    post<LiquidacionEmpleado>(
      `${BASE}/liquidaciones-empleados/${id}/pagar/`,
      payload as unknown as Record<string, unknown>,
    ),
  anular: async (id: string): Promise<LiquidacionEmpleado> =>
    post<LiquidacionEmpleado>(`${BASE}/liquidaciones-empleados/${id}/anular/`, {}),
};
