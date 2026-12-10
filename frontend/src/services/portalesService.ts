import { API_URL, get, post } from './api';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';
import { toList, type PaginatedResponse } from '../utils/api';

// ── Tipos compartidos ────────────────────────────────────────────────────────

export interface EquivalenciasTrimonetarias {
  base?: string | null;
  base_iso?: string | null;
  pais_fiscal?: string | null;
  pais_fiscal_iso?: string | null;
  referencia?: string | null;
  referencia_iso?: string | null;
  monto_origen?: string | null;
}

export interface MonedaOpcion {
  id_moneda: string;
  codigo_iso: string;
  nombre: string;
  simbolo: string;
}

export interface MetodoPagoOpcion {
  id_metodo_pago: string;
  nombre_metodo: string;
  tipo_metodo: string;
}

// ── Portal Vendedores SFA ────────────────────────────────────────────────────

export interface CarteraClienteItem {
  id_cliente: string;
  razon_social: string;
  rif: string;
  tipo_cliente: string;
  limite_credito: string;
  saldo_pendiente: string;
  cuentas_vencidas: number;
  bloquear_por_mora: boolean;
}

export interface CatalogoProductoPortalItem {
  id_producto: string;
  sku: string;
  codigo_barras: string;
  nombre_producto: string;
  stock_disponible: string;
  precio: string;
  moneda_precio: string;
  equivalencias_trimonetarias: EquivalenciasTrimonetarias;
}

export type ResultadoVisitaGPS =
  | 'EFECTIVA'
  | 'COBRANZA'
  | 'SIN_STOCK'
  | 'CERRADO'
  | 'REPROGRAMADA';

export interface CheckinVendedorPayload {
  id_cliente: string;
  latitud: string;
  longitud: string;
  precision_m?: string | null;
  resultado?: ResultadoVisitaGPS;
  notas?: string;
}

export interface CheckinVendedorResponse {
  id_visita: string;
  fecha_visita: string;
  distancia_cliente_m: string | null;
  resultado: string;
}

export interface LineaPedidoPortalPayload {
  id_producto: string;
  cantidad: string;
}

export interface PedidoVendedorPayload {
  id_cliente: string;
  observaciones?: string;
  referencia_externa?: string;
  lineas: LineaPedidoPortalPayload[];
}

export interface PedidoPortalResponse {
  id_pedido: string;
  numero_pedido: string;
  estado: string;
  total_estimado: string;
}

export interface CobroVendedorPayload {
  id_cliente: string;
  monto: string;
  id_moneda: string;
  id_metodo_pago: string;
  tasa?: string;
  referencia?: string;
  comprobante_url?: string;
  observaciones?: string;
}

export interface CobroVendedorResponse {
  id_pago_portal: string;
  estado: string;
  monto: string;
  moneda: string;
}

export interface EsquemaComisionPortal {
  id_esquema_comision: string;
  porcentaje_base: string;
  meta_mensual_monto: string;
  bono_meta_porcentaje: string;
  modalidad_devengo: string;
}

export interface ComisionRecientePortal {
  id_comision_venta: string;
  nota_venta: string;
  monto: string;
  estado: string;
  origen_devengo: string;
  fecha_devengo: string;
}

export interface MetasComisionesResponse {
  empresa_id: string;
  total_devengado: string;
  total_liquidado: string;
  esquemas: EsquemaComisionPortal[];
  comisiones: ComisionRecientePortal[];
}

// ── Portal Clientes Self-Service (OTP) ───────────────────────────────────────

export type CanalOTPPortal = 'WHATSAPP' | 'EMAIL';

export interface SolicitarOTPPayload {
  rif: string;
  id_empresa?: string | null;
  canal?: CanalOTPPortal;
  destino?: string;
}

export interface SolicitarOTPResponse {
  id_token?: string;
  canal?: string;
  destino_enmascarado?: string;
  expira_en?: string;
  detail?: string;
}

export interface VerificarOTPPayload {
  id_token?: string | null;
  rif: string;
  codigo: string;
  id_empresa?: string | null;
}

export interface PortalClienteIdentidad {
  id_cliente: string;
  razon_social: string;
  rif: string;
  empresa_id: string;
  empresa_nombre: string;
}

export interface PortalClienteSession {
  session_token: string;
  expira_en: string;
  cliente: PortalClienteIdentidad;
}

export interface FacturaPortalResumen {
  id_factura: string;
  numero_factura: string;
  numero_control: string;
  fecha_emision: string;
  monto_total: string;
  moneda: string;
  estado: string;
  pdf_url: string;
}

export interface NotaVentaPortalResumen {
  id_nota_venta: string;
  numero_nota: string;
  fecha_nota: string;
  estado: string;
  ambito: string;
  pdf_url: string;
}

export interface PagoPortalResumen {
  id_pago_portal: string;
  monto: string;
  moneda: string;
  referencia: string;
  estado: string;
  fecha_creacion: string;
}

export interface PortalClienteResumenResponse {
  cliente: {
    id_cliente: string;
    razon_social: string;
    rif: string;
  };
  estado_cuenta_trimonetario: {
    saldo_pendiente: string;
    equivalencias: EquivalenciasTrimonetarias;
    documentos_pendientes: number;
    cuentas_vencidas: number;
  };
  facturas_fiscales: FacturaPortalResumen[];
  notas_venta: NotaVentaPortalResumen[];
  pagos_reportados: PagoPortalResumen[];
}

export interface PagoPortalClientePayload {
  monto: string;
  id_moneda: string;
  id_metodo_pago: string;
  tasa?: string;
  referencia?: string;
  comprobante_url?: string;
  texto_comprobante_ocr?: string;
  observaciones?: string;
}

export interface PagoPortalClienteResponse {
  id_pago_portal: string;
  estado: string;
  monto: string;
  referencia: string;
  ocr_extraido: Record<string, unknown>;
}

export interface PedidoPortalClientePayload {
  observaciones?: string;
  lineas: LineaPedidoPortalPayload[];
}

export interface TrackingDespachoClienteItem {
  id_despacho: string;
  numero_despacho: string;
  estado_despacho: string;
  fecha_despacho: string;
  token_tracking: string | null;
  parada_estado: string | null;
  eta_estimada: string | null;
  tracking_url_publico: string | null;
}

export interface PortalClienteTrackingResponse {
  despachos: TrackingDespachoClienteItem[];
}

// ── Portal Conductores TMS & Sesión Efímera QR + PIN (Plan 12 Ola C) ────────

export interface DriverPortalSession {
  driver_token: string;
  expira_en: string;
  ruta_id: string;
  ruta_codigo: string;
  conductor_id?: string;
  conductor_nombre: string;
  empresa_id: string;
}

export interface AutenticarPinConductorPayload {
  token_qr: string;
  cedula: string;
  pin: string;
}

export interface CausalPortalConductor {
  id_causal: string;
  codigo: string;
  nombre: string;
  tipo: string;
  requiere_foto: boolean;
}

export interface ItemParadaPortalConductor {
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

export interface ParadaPortalConductor {
  id_parada: string;
  secuencia: number;
  estado: string;
  despacho_numero: string;
  cliente_id?: string | null;
  cliente_nombre?: string;
  cliente_rif?: string;
  documentos_fiscales?: string[];
  direccion_texto: string;
  latitud: string | null;
  longitud: string | null;
  eta_estimada: string | null;
  waze_url: string | null;
  google_maps_url: string | null;
  total_cajas?: number;
  total_unidades_sueltas?: number;
  etiqueta_empaque?: string;
  items_parada?: ItemParadaPortalConductor[];
}

export interface GrupoClientePortalConductor {
  clave_grupo: string;
  id_cliente: string | null;
  cliente_nombre: string;
  cliente_rif: string;
  direccion_texto: string;
  estado_grupo: string;
  cantidad_paradas: number;
  parada_ids: string[];
  despachos: string[];
  facturas: string[];
  total_cajas: number;
  total_unidades_sueltas: number;
  etiqueta_empaque: string;
}

export interface RutaPortalConductor {
  id_ruta: string;
  codigo: string;
  estado: string;
  fecha_ruta: string;
  origen_lat?: string | null;
  origen_lng?: string | null;
  vehiculo_placa: string | null;
  vehiculo_lat?: string | null;
  vehiculo_lng?: string | null;
  total_cajas?: number;
  total_unidades_sueltas?: number;
  etiqueta_empaque?: string;
  paradas: ParadaPortalConductor[];
  paradas_agrupadas_por_cliente?: GrupoClientePortalConductor[];
}

export interface MisRutasPortalConductorResponse {
  empresa_id: string;
  causales?: CausalPortalConductor[];
  rutas: RutaPortalConductor[];
}

export interface EscanearBultoPayload {
  codigo_bulto: string;
  observacion?: string;
}

export interface EscanearBultoResponse {
  id_parada: string;
  codigo_bulto: string;
  verificado: boolean;
}

export interface CobroEnSitioPayload {
  monto: string;
  id_metodo_pago: string;
  id_moneda: string;
  tasa?: string;
  referencia?: string;
}

export interface DetalleEPODPayload {
  id_detalle_despacho?: string | null;
  id_producto?: string | null;
  cantidad_entregada: string;
}

export interface RegistrarEPODPayload {
  resultado: 'ENTREGADA' | 'ENTREGA_PARCIAL' | 'RECHAZADA';
  receptor_nombre?: string;
  receptor_cedula?: string;
  firma_base64?: string;
  foto_url?: string;
  latitud?: string | null;
  longitud?: string | null;
  observaciones?: string;
  motivo_rechazo?: string;
  cobro?: CobroEnSitioPayload | null;
  detalles_entrega?: DetalleEPODPayload[];
  actualizar_gps_cliente?: boolean;
  causal?: string | null;
}

export interface RegistrarEPODResponse {
  parada: Record<string, unknown>;
  despacho_estado: string;
  pago_id: string | null;
  ruta_completada: boolean;
  gps_cliente_aprendido?: boolean;
  alerta_desviacion_gps_metros?: string | null;
}

export interface FacturaRetornablePortalItem {
  id_factura: string;
  numero_factura: string;
  numero_control: string;
  fecha_emision: string;
  dias_antiguedad: number;
  monto_total: string;
  lineas: Array<{
    id_producto: string;
    sku: string;
    nombre_producto: string;
    cantidad_facturada: string;
    unidades_por_caja: number;
    etiqueta_empaque: string;
  }>;
}

export interface RegistrarDevolucionPuertaPayload {
  id_ruta?: string | null;
  id_parada?: string | null;
  id_cliente: string;
  id_factura_historica?: string | null;
  causal?: string | null;
  items: Array<{
    id_producto?: string | null;
    sku?: string;
    nombre_producto?: string;
    cantidad: string;
    unidades_por_caja?: number;
    lote?: string;
    estado?: string;
  }>;
  foto_evidencia?: string;
  latitud?: string | null;
  longitud?: string | null;
  observaciones?: string;
}

/**
 * Comprime una imagen DataURL en cliente mediante `<canvas>` a un lado máximo
 * (`maxSide = 1024px`) y formato `image/jpeg` (`quality = 0.72`).
 * En entornos de prueba sin contexto 2D (`jsdom`), retorna el DataURL original intacto.
 */
export function comprimirImagenEpod(
  dataUrl: string,
  maxSide = 1024,
  quality = 0.72,
): Promise<string> {
  if (!dataUrl || typeof document === 'undefined') {
    return Promise.resolve(dataUrl);
  }
  let probeCtx: CanvasRenderingContext2D | null = null;
  try {
    probeCtx = document.createElement('canvas').getContext('2d');
  } catch {
    probeCtx = null;
  }
  if (!probeCtx || typeof Image === 'undefined') {
    return Promise.resolve(dataUrl);
  }
  return new Promise<string>((resolve) => {
    const img = new Image();
    img.onload = () => {
      try {
        const w = img.naturalWidth || img.width || maxSide;
        const h = img.naturalHeight || img.height || maxSide;
        const mayor = Math.max(w, h);
        const factor = mayor > maxSide ? maxSide / mayor : 1;
        const targetW = Math.max(1, Math.round(w * factor));
        const targetH = Math.max(1, Math.round(h * factor));
        const canvas = document.createElement('canvas');
        canvas.width = targetW;
        canvas.height = targetH;
        const ctx = canvas.getContext('2d');
        if (!ctx) {
          resolve(dataUrl);
          return;
        }
        ctx.drawImage(img, 0, 0, targetW, targetH);
        const out = canvas.toDataURL('image/jpeg', quality);
        resolve(typeof out === 'string' && out.startsWith('data:image/') ? out : dataUrl);
      } catch {
        resolve(dataUrl);
      }
    };
    img.onerror = () => resolve(dataUrl);
    img.src = dataUrl;
  });
}

// ── Helpers URL y sesiones aisladas (Portal Clientes + Chofer QR) ────────────

const PORTAL_CLIENTE_SESSION_KEY = 'omni_portal_cliente_session_v1';
const DRIVER_PORTAL_SESSION_KEY = 'omni_driver_portal_session_v1';

/**
 * Valida esquemas seguros (`http:` / `https:`) antes de exponer enlaces externos
 * o de descarga desde respuestas del backend. Si la ruta inicia con `/api/`, la
 * resuelve contra el origen base configurado en `API_URL`.
 */
export function safeExternalUrl(rawUrl: string | null | undefined): string | undefined {
  const clean = (rawUrl ?? '').trim();
  if (!clean || /[\r\n\0]/.test(clean)) return undefined;
  try {
    if (clean.startsWith('/api/')) {
      const origin = API_URL.replace(/\/api\/?$/, '');
      const full = new URL(clean, origin.startsWith('http') ? origin : 'http://localhost:8000');
      return full.protocol === 'http:' || full.protocol === 'https:' ? full.toString() : undefined;
    }
    const parsed = new URL(clean);
    return parsed.protocol === 'http:' || parsed.protocol === 'https:' ? parsed.toString() : undefined;
  } catch {
    return undefined;
  }
}

export function getPortalClienteSession(): PortalClienteSession | null {
  try {
    const raw = window.sessionStorage.getItem(PORTAL_CLIENTE_SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as PortalClienteSession;
    return parsed?.session_token ? parsed : null;
  } catch {
    return null;
  }
}

export function setPortalClienteSession(session: PortalClienteSession): void {
  try {
    window.sessionStorage.setItem(PORTAL_CLIENTE_SESSION_KEY, JSON.stringify(session));
  } catch {
    /* sessionStorage puede estar restringido en modo privado */
  }
}

export function clearPortalClienteSession(): void {
  try {
    window.sessionStorage.removeItem(PORTAL_CLIENTE_SESSION_KEY);
  } catch {
    /* noop */
  }
}

export function getDriverPortalSession(): DriverPortalSession | null {
  try {
    const raw = window.sessionStorage.getItem(DRIVER_PORTAL_SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as DriverPortalSession;
    return parsed?.driver_token ? parsed : null;
  } catch {
    return null;
  }
}

export function setDriverPortalSession(session: DriverPortalSession): void {
  try {
    window.sessionStorage.setItem(DRIVER_PORTAL_SESSION_KEY, JSON.stringify(session));
  } catch {
    /* sessionStorage puede estar restringido en modo privado */
  }
}

export function clearDriverPortalSession(): void {
  try {
    window.sessionStorage.removeItem(DRIVER_PORTAL_SESSION_KEY);
  } catch {
    /* noop */
  }
}

function buildQuery(params: Record<string, string | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v && v.trim()) sp.set(k, v.trim());
  }
  const q = sp.toString();
  return q ? `?${q}` : '';
}

async function portalIsolatedRequest<T>(
  endpoint: string,
  options: {
    method?: 'GET' | 'POST';
    headerName?: 'X-Portal-Cliente-Token' | 'X-Driver-Portal-Token';
    token?: string;
    body?: Record<string, unknown>;
    idempotencyKey?: string;
  } = {},
): Promise<T> {
  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(options.idempotencyKey ? { [IDEMPOTENCY_HEADER]: options.idempotencyKey } : {}),
    ...(options.token && options.headerName === 'X-Portal-Cliente-Token'
      ? { 'X-Portal-Cliente-Token': options.token }
      : {}),
    ...(options.token && options.headerName === 'X-Driver-Portal-Token'
      ? { 'X-Driver-Portal-Token': options.token }
      : {}),
  };

  const res = await fetch(`${API_URL}${endpoint}`, {
    method: options.method ?? 'GET',
    headers,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });

  const data = (await res.json().catch(() => ({}))) as Record<string, unknown>;
  if (!res.ok) {
    const msg =
      (typeof data.detail === 'string' && data.detail) ||
      (typeof data.error === 'string' && data.error) ||
      Object.values(data)
        .flat()
        .find((v) => typeof v === 'string') ||
      `Error ${res.status}`;
    const err = new Error(String(msg)) as Error & { status?: number; data?: unknown };
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data as T;
}

// ── Servicios exportados ─────────────────────────────────────────────────────

export const portalVendedorService = {
  getCartera: (empresaId?: string, todos?: boolean) =>
    get<{ empresa_id: string; clientes: CarteraClienteItem[] }>(
      `/ventas/portal-vendedor/cartera/${buildQuery({
        empresa: empresaId,
        todos: todos ? '1' : undefined,
      })}`,
    ),

  getCatalogo: (q?: string, empresaId?: string) =>
    get<{ empresa_id: string; productos: CatalogoProductoPortalItem[] }>(
      `/ventas/portal-vendedor/catalogo/${buildQuery({ q, empresa: empresaId })}`,
    ),

  registrarCheckin: (payload: CheckinVendedorPayload) =>
    post<CheckinVendedorResponse>(
      '/ventas/portal-vendedor/checkin/',
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    ),

  crearPedido: (payload: PedidoVendedorPayload) =>
    post<PedidoPortalResponse>(
      '/ventas/portal-vendedor/pedidos/',
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    ),

  reportarCobro: (payload: CobroVendedorPayload) =>
    post<CobroVendedorResponse>(
      '/ventas/portal-vendedor/cobros/',
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    ),

  getMetasComisiones: (empresaId?: string) =>
    get<MetasComisionesResponse>(
      `/ventas/portal-vendedor/metas-comisiones/${buildQuery({ empresa: empresaId })}`,
    ),

  getMonedasCatalogo: async (): Promise<MonedaOpcion[]> => {
    const res = await get<MonedaOpcion[] | PaginatedResponse<MonedaOpcion>>('/finanzas/monedas/');
    return toList(res);
  },

  getMetodosPagoCatalogo: async (): Promise<MetodoPagoOpcion[]> => {
    const res = await get<MetodoPagoOpcion[] | PaginatedResponse<MetodoPagoOpcion>>(
      '/finanzas/metodos-pago/',
    );
    return toList(res);
  },
};

export const portalClienteService = {
  solicitarOtp: (payload: SolicitarOTPPayload) =>
    portalIsolatedRequest<SolicitarOTPResponse>('/ventas/portal-cliente/auth/solicitar-otp/', {
      method: 'POST',
      body: payload as unknown as Record<string, unknown>,
    }),

  verificarOtp: (payload: VerificarOTPPayload) =>
    portalIsolatedRequest<PortalClienteSession>('/ventas/portal-cliente/auth/verificar-otp/', {
      method: 'POST',
      body: payload as unknown as Record<string, unknown>,
    }),

  getResumen: (token: string) =>
    portalIsolatedRequest<PortalClienteResumenResponse>('/ventas/portal-cliente/resumen/', {
      method: 'GET',
      headerName: 'X-Portal-Cliente-Token',
      token,
    }),

  reportarPago: (token: string, payload: PagoPortalClientePayload) =>
    portalIsolatedRequest<PagoPortalClienteResponse>('/ventas/portal-cliente/pagos/', {
      method: 'POST',
      headerName: 'X-Portal-Cliente-Token',
      token,
      body: payload as unknown as Record<string, unknown>,
      idempotencyKey: newIdempotencyKey(),
    }),

  crearPedido: (token: string, payload: PedidoPortalClientePayload) =>
    portalIsolatedRequest<PedidoPortalResponse>('/ventas/portal-cliente/pedidos/', {
      method: 'POST',
      headerName: 'X-Portal-Cliente-Token',
      token,
      body: payload as unknown as Record<string, unknown>,
      idempotencyKey: newIdempotencyKey(),
    }),

  getTracking: (token: string) =>
    portalIsolatedRequest<PortalClienteTrackingResponse>('/ventas/portal-cliente/tracking/', {
      method: 'GET',
      headerName: 'X-Portal-Cliente-Token',
      token,
    }),
};

export const portalConductorService = {
  autenticarPin: (payload: AutenticarPinConductorPayload) =>
    portalIsolatedRequest<DriverPortalSession>('/despacho/portal-conductor/autenticar-pin/', {
      method: 'POST',
      body: payload as unknown as Record<string, unknown>,
    }),

  getMisRutas: (params?: { conductor?: string; empresa?: string; driverToken?: string }) => {
    const token = params?.driverToken ?? getDriverPortalSession()?.driver_token;
    const url = `/despacho/portal-conductor/mis-rutas/${buildQuery({
      conductor: params?.conductor,
      empresa: params?.empresa,
    })}`;
    if (token) {
      return portalIsolatedRequest<MisRutasPortalConductorResponse>(url, {
        method: 'GET',
        headerName: 'X-Driver-Portal-Token',
        token,
      });
    }
    return get<MisRutasPortalConductorResponse>(url);
  },

  escanearBulto: (
    paradaId: string,
    payload: EscanearBultoPayload,
    idempotencyKey?: string,
    driverToken?: string,
  ) => {
    const token = driverToken ?? getDriverPortalSession()?.driver_token;
    const url = `/despacho/portal-conductor/paradas/${paradaId}/escanear-bulto/`;
    const key = idempotencyKey ?? newIdempotencyKey();
    if (token) {
      return portalIsolatedRequest<EscanearBultoResponse>(url, {
        method: 'POST',
        headerName: 'X-Driver-Portal-Token',
        token,
        body: payload as unknown as Record<string, unknown>,
        idempotencyKey: key,
      });
    }
    return post<EscanearBultoResponse>(url, payload as unknown as Record<string, unknown>, {
      headers: { [IDEMPOTENCY_HEADER]: key },
    });
  },

  registrarEpod: (
    paradaId: string,
    payload: RegistrarEPODPayload,
    idempotencyKey?: string,
    driverToken?: string,
  ) => {
    const token = driverToken ?? getDriverPortalSession()?.driver_token;
    const url = `/despacho/portal-conductor/paradas/${paradaId}/epod/`;
    const key = idempotencyKey ?? newIdempotencyKey();
    if (token) {
      return portalIsolatedRequest<RegistrarEPODResponse>(url, {
        method: 'POST',
        headerName: 'X-Driver-Portal-Token',
        token,
        body: payload as unknown as Record<string, unknown>,
        idempotencyKey: key,
      });
    }
    return post<RegistrarEPODResponse>(url, payload as unknown as Record<string, unknown>, {
      headers: { [IDEMPOTENCY_HEADER]: key },
    });
  },

  registrarUbicacion: (
    payload: { id_ruta?: string | null; latitud: string; longitud: string },
    idempotencyKey?: string,
    driverToken?: string,
  ) => {
    const token = driverToken ?? getDriverPortalSession()?.driver_token;
    const url = '/despacho/portal-conductor/registrar-ubicacion/';
    const key = idempotencyKey ?? newIdempotencyKey();
    if (token) {
      return portalIsolatedRequest<{ id_vehiculo: string; placa: string; latitud_actual: string; longitud_actual: string }>(
        url,
        {
          method: 'POST',
          headerName: 'X-Driver-Portal-Token',
          token,
          body: payload as unknown as Record<string, unknown>,
          idempotencyKey: key,
        },
      );
    }
    return post<{ id_vehiculo: string; placa: string; latitud_actual: string; longitud_actual: string }>(
      url,
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: key } },
    );
  },

  getFacturasRetornables: (clienteId: string, rutaId?: string, driverToken?: string) => {
    const token = driverToken ?? getDriverPortalSession()?.driver_token;
    const url = `/despacho/portal-conductor/facturas-retornables/${buildQuery({
      cliente: clienteId,
      ruta: rutaId,
    })}`;
    if (token) {
      return portalIsolatedRequest<{ id_cliente: string; facturas: FacturaRetornablePortalItem[] }>(url, {
        method: 'GET',
        headerName: 'X-Driver-Portal-Token',
        token,
      });
    }
    return get<{ id_cliente: string; facturas: FacturaRetornablePortalItem[] }>(url);
  },

  registrarDevolucionPuerta: (
    payload: RegistrarDevolucionPuertaPayload,
    idempotencyKey?: string,
    driverToken?: string,
  ) => {
    const token = driverToken ?? getDriverPortalSession()?.driver_token;
    const url = '/despacho/portal-conductor/registrar-devolucion-puerta/';
    const key = idempotencyKey ?? newIdempotencyKey();
    if (token) {
      return portalIsolatedRequest<Record<string, unknown>>(url, {
        method: 'POST',
        headerName: 'X-Driver-Portal-Token',
        token,
        body: payload as unknown as Record<string, unknown>,
        idempotencyKey: key,
      });
    }
    return post<Record<string, unknown>>(url, payload as unknown as Record<string, unknown>, {
      headers: { [IDEMPOTENCY_HEADER]: key },
    });
  },

  postOfflineOutboxItem: (
    endpoint: string,
    payload: Record<string, unknown>,
    idempotencyKey: string,
    driverToken: string,
  ) =>
    portalIsolatedRequest<unknown>(endpoint, {
      method: 'POST',
      headerName: 'X-Driver-Portal-Token',
      token: driverToken,
      body: payload,
      idempotencyKey,
    }),
};
