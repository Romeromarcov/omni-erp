import { del, fetchText, get, post, put } from './api';
import { descargarArchivoAutenticado } from '../utils/descarga';
import { toList, type PaginatedResponse } from '../utils/api';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';

// ── Types ────────────────────────────────────────────────────────────────────

export interface ConfiguracionFiscalEmpresa {
  id: string;
  id_empresa: string;
  contribuyente_iva: boolean;
  aplica_igtf: boolean;
  tasa_igtf: string;
  max_lineas_factura?: number;
  modo_limite_lineas?: 'SIN_LIMITE' | 'BLOQUEAR' | 'AUTO_SPLIT';
  fecha_creacion: string;
  fecha_actualizacion: string;
}

export interface TasaIVAEmpresa {
  id: string;
  id_empresa: string;
  tipo: 'GENERAL' | 'REDUCIDO' | 'EXENTO' | 'ADICIONAL';
  nombre: string;
  tasa: string;
  activo: boolean;
  fecha_creacion: string;
}

export interface LibroEntry {
  rif_emisor: string;
  rif_receptor: string;
  fecha: string;
  nro_ctrl: string;
  nro_fac: string;
  base_imponible: string;
  iva: string;
  total: string;
}

// ── Configuración Fiscal ─────────────────────────────────────────────────────

export const configuracionFiscalService = {
  async getByEmpresa(empresaId: string): Promise<ConfiguracionFiscalEmpresa | null> {
    const resp = await get<{ count: number; results: ConfiguracionFiscalEmpresa[] }>(
      `/fiscal/configuracion-fiscal/?id_empresa=${empresaId}`
    );
    if (resp && 'results' in resp) return resp.results[0] ?? null;
    return null;
  },

  async update(id: string, data: Partial<ConfiguracionFiscalEmpresa>): Promise<ConfiguracionFiscalEmpresa> {
    return put<ConfiguracionFiscalEmpresa>(`/fiscal/configuracion-fiscal/${id}/`, data as Record<string, unknown>);
  },

  async create(data: Partial<ConfiguracionFiscalEmpresa>): Promise<ConfiguracionFiscalEmpresa> {
    return post<ConfiguracionFiscalEmpresa>('/fiscal/configuracion-fiscal/', data as Record<string, unknown>);
  },
};

// ── Tasas IVA ────────────────────────────────────────────────────────────────

export const tasaIVAService = {
  async getByEmpresa(empresaId: string): Promise<TasaIVAEmpresa[]> {
    const resp = await get<{ count: number; results: TasaIVAEmpresa[] }>(
      `/fiscal/tasas-iva/?id_empresa=${empresaId}`
    );
    if (resp && 'results' in resp) return resp.results;
    return [];
  },

  async update(id: string, data: Partial<TasaIVAEmpresa>): Promise<TasaIVAEmpresa> {
    return put<TasaIVAEmpresa>(`/fiscal/tasas-iva/${id}/`, data as Record<string, unknown>);
  },

  async create(data: Partial<TasaIVAEmpresa>): Promise<TasaIVAEmpresa> {
    return post<TasaIVAEmpresa>('/fiscal/tasas-iva/', data as Record<string, unknown>);
  },

  async delete(id: string): Promise<void> {
    await del<void>(`/fiscal/tasas-iva/${id}/`);
  },
};

// ── Libros SENIAT ────────────────────────────────────────────────────────────

function parseTxt(txt: string): LibroEntry[] {
  const lines = txt.trim().split('\n');
  if (lines.length < 2) return [];
  return lines.slice(1).map((line) => {
    const [rif_emisor = '', rif_receptor = '', fecha = '', nro_ctrl = '', nro_fac = '',
           base_imponible = '', iva = '', total = ''] = line.split('|');
    return { rif_emisor, rif_receptor, fecha, nro_ctrl, nro_fac, base_imponible, iva, total };
  });
}

// El backend (LibroVentasView/LibroComprasView, APIView de DRF) solo registra el
// JSONRenderer, por lo que un `Accept: text/plain` dispara una negociación de
// contenido fallida → 406 Not Acceptable, aunque la respuesta real sea un
// HttpResponse de texto plano. Usamos `Accept: '*/*'` para que DRF acepte la
// negociación y ejecute get() (devuelve 200 con el TXT). Ver fiscalService.test.ts.
const TXT_ACCEPT_HEADER = { Accept: '*/*' } as const;

async function fetchLibroTxt(tipo: 'ventas' | 'compras', empresaId: string, periodo: string): Promise<LibroEntry[]> {
  const endpoint = `/fiscal/libro-${tipo}/?empresa=${empresaId}&periodo=${periodo}`;
  const txt = await fetchText(endpoint, { headers: { ...TXT_ACCEPT_HEADER } });
  return parseTxt(txt);
}

async function downloadLibroArchivo(
  tipo: 'ventas' | 'compras',
  formato: 'txt' | 'pdf',
  empresaId: string,
  periodo: string,
): Promise<void> {
  const path = formato === 'pdf' ? `/fiscal/libro-${tipo}-pdf/` : `/fiscal/libro-${tipo}/`;
  const endpoint = `${path}?empresa=${empresaId}&periodo=${periodo}`;
  await descargarArchivoAutenticado(endpoint, `libro_${tipo}_${periodo}.${formato}`);
}

export const libroService = {
  fetchLibroVentasTxt: (empresaId: string, periodo: string) =>
    fetchLibroTxt('ventas', empresaId, periodo),
  fetchLibroComprasTxt: (empresaId: string, periodo: string) =>
    fetchLibroTxt('compras', empresaId, periodo),
  downloadLibroVentasTxt: (empresaId: string, periodo: string) =>
    downloadLibroArchivo('ventas', 'txt', empresaId, periodo),
  downloadLibroComprasTxt: (empresaId: string, periodo: string) =>
    downloadLibroArchivo('compras', 'txt', empresaId, periodo),
  downloadLibroVentasPdf: (empresaId: string, periodo: string) =>
    downloadLibroArchivo('ventas', 'pdf', empresaId, periodo),
  downloadLibroComprasPdf: (empresaId: string, periodo: string) =>
    downloadLibroArchivo('compras', 'pdf', empresaId, periodo),
};

// ── SENIAT 360°: Retenciones IVA / ISLR, Art. 177, Períodos e Imprenta ───────

export interface ConceptoRetencionISLR {
  id: string;
  codigo: string;
  nombre: string;
  tipo_persona_fiscal: string;
  base_imponible_pct: string;
  porcentaje_retencion: string;
  aplica_sustraendo: boolean;
  factor_sustraendo_ut: string;
  activo: boolean;
}

export interface ComprobanteRetencionIVA {
  id_comprobante: string;
  id_empresa: string;
  numero_comprobante: string;
  tipo_operacion: 'COMPRA' | 'VENTA';
  contacto: string;
  contacto_nombre?: string;
  contacto_rif?: string;
  factura_compra?: string | null;
  factura_venta?: string | null;
  fecha_emision: string;
  periodo_impositivo: string;
  numero_documento: string;
  numero_control: string;
  numero_documento_afectado: string;
  tipo_transaccion: '01' | '02' | '03';
  monto_total_documento: string;
  monto_exento: string;
  base_imponible: string;
  alicuota_iva: string;
  monto_iva: string;
  porcentaje_retencion: string;
  monto_retenido: string;
  estado: 'EMITIDO' | 'ANULADO';
  asiento_contable?: string | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

export interface EmitirRetencionIVAPayload {
  id_empresa?: string;
  contacto: string;
  fecha_emision?: string;
  numero_documento: string;
  numero_control?: string;
  numero_documento_afectado?: string;
  tipo_operacion?: 'COMPRA' | 'VENTA';
  tipo_transaccion?: '01' | '02' | '03';
  base_imponible: string;
  monto_exento?: string;
  alicuota_iva?: string;
  monto_iva?: string;
  monto_total_documento?: string;
  porcentaje_retencion?: string;
  factura_compra?: string | null;
  factura_venta?: string | null;
}

export interface ComprobanteRetencionISLR {
  id_comprobante: string;
  id_empresa: string;
  numero_comprobante: string;
  contacto: string;
  contacto_nombre?: string;
  contacto_rif?: string;
  concepto: string;
  concepto_codigo?: string;
  concepto_nombre?: string;
  factura_compra?: string | null;
  fecha_emision: string;
  periodo_impositivo: string;
  numero_factura: string;
  numero_control: string;
  monto_operacion: string;
  valor_ut_aplicado: string;
  sustraendo: string;
  porcentaje_retencion: string;
  monto_retenido: string;
  estado: 'EMITIDO' | 'ANULADO';
  asiento_contable?: string | null;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

export interface EmitirRetencionISLRPayload {
  id_empresa?: string;
  contacto: string;
  concepto: string;
  fecha_emision?: string;
  numero_factura: string;
  numero_control?: string;
  monto_operacion: string;
  valor_ut?: string;
  factura_compra?: string | null;
  omitir_exencion?: boolean;
}

export interface LibroInventarioArt177Item {
  id_producto: string;
  sku: string;
  nombre_producto: string;
  existencia_inicial: string;
  entradas: string;
  salidas: string;
  retiros_autoconsumo: string;
  existencia_final: string;
  costo_unitario_fiscal: string;
  valor_final_fiscal: string;
}

export interface LibroInventarioArt177Response {
  empresa_id: string;
  fecha_inicio: string;
  fecha_fin: string;
  ambito: 'FISCAL';
  moneda_pais: string;
  tasa_fiscal_aplicada: string;
  valor_total_fiscal: string;
  items: LibroInventarioArt177Item[];
}

export interface PeriodoFiscalItem {
  año: number;
  mes: number;
  cerrado: boolean;
  fecha_cierre: string | null;
}

export interface CerrarPeriodoFiscalResponse {
  detalle: string;
  cerrado: boolean;
  fecha_cierre?: string | null;
}

export type TipoDocImprentaDigital = 'FACTURA' | 'NOTA_CREDITO' | 'NOTA_DEBITO' | 'GUIA_DESPACHO';
export type ProveedorImprentaDigital = 'SIMULADO' | 'UNIDIGITAL';

export interface DocumentoImprentaDigital {
  id_emision: string;
  id_empresa: string;
  proveedor: ProveedorImprentaDigital;
  tipo_documento: TipoDocImprentaDigital;
  referencia_documento: string;
  numero_control_asignado: string;
  codigo_validacion: string;
  url_verificacion: string;
  estado: 'EMITIDO' | 'ANULADO';
  emitido_en: string;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

export interface EmitirImprentaDigitalPayload {
  id_empresa?: string;
  tipo_documento: TipoDocImprentaDigital;
  referencia_documento: string;
  proveedor?: ProveedorImprentaDigital;
  payload?: Record<string, unknown>;
}

export const conceptoIslrService = {
  async list(tipoPersona?: string): Promise<ConceptoRetencionISLR[]> {
    const qs = new URLSearchParams({ page_size: '200' });
    if (tipoPersona) qs.set('tipo_persona_fiscal', tipoPersona);
    const resp = await get<PaginatedResponse<ConceptoRetencionISLR> | ConceptoRetencionISLR[]>(
      `/fiscal/conceptos-islr/?${qs.toString()}`,
    );
    return toList<ConceptoRetencionISLR>(resp);
  },
};

function normalizePaginated<T>(resp: PaginatedResponse<T> | T[]): PaginatedResponse<T> {
  if (resp && typeof resp === 'object' && 'results' in resp) {
    return resp;
  }
  const arr = toList<T>(resp);
  return { count: arr.length, next: null, previous: null, results: arr };
}

export const retencionIvaService = {
  async listPaginated(params?: {
    periodo?: string;
    estado?: string;
    tipo_operacion?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<ComprobanteRetencionIVA>> {
    const qs = new URLSearchParams();
    if (params?.periodo) qs.set('periodo', params.periodo);
    if (params?.estado) qs.set('estado', params.estado);
    if (params?.tipo_operacion) qs.set('tipo_operacion', params.tipo_operacion);
    if (params?.search) qs.set('search', params.search);
    if (params?.page) qs.set('page', String(params.page));
    qs.set('page_size', String(params?.page_size ?? 20));
    const resp = await get<PaginatedResponse<ComprobanteRetencionIVA> | ComprobanteRetencionIVA[]>(
      `/fiscal/retenciones-iva/?${qs.toString()}`,
    );
    return normalizePaginated(resp);
  },

  async list(params?: {
    periodo?: string;
    estado?: string;
    tipo_operacion?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<ComprobanteRetencionIVA[]> {
    const page = await this.listPaginated({ ...params, page_size: params?.page_size ?? 100 });
    return page.results;
  },

  async emitir(payload: EmitirRetencionIVAPayload): Promise<ComprobanteRetencionIVA> {
    return post<ComprobanteRetencionIVA>(
      '/fiscal/retenciones-iva/emitir/',
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },

  async anular(idComprobante: string): Promise<ComprobanteRetencionIVA> {
    return post<ComprobanteRetencionIVA>(`/fiscal/retenciones-iva/${idComprobante}/anular/`, {});
  },

  async descargarPdf(idComprobante: string, numeroComprobante?: string): Promise<void> {
    await descargarArchivoAutenticado(
      `/fiscal/retenciones-iva/${idComprobante}/pdf/`,
      `retencion_iva_${numeroComprobante || idComprobante}.pdf`,
    );
  },

  async exportarTxt(empresaId: string, periodoAAAAMM: string): Promise<void> {
    const qs = new URLSearchParams({ id_empresa: empresaId, periodo: periodoAAAAMM });
    await descargarArchivoAutenticado(
      `/fiscal/retenciones-iva/exportar-txt/?${qs.toString()}`,
      `retenciones_iva_${periodoAAAAMM}.txt`,
    );
  },
};

export const retencionIslrService = {
  async listPaginated(params?: {
    periodo?: string;
    estado?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<ComprobanteRetencionISLR>> {
    const qs = new URLSearchParams();
    if (params?.periodo) qs.set('periodo', params.periodo);
    if (params?.estado) qs.set('estado', params.estado);
    if (params?.search) qs.set('search', params.search);
    if (params?.page) qs.set('page', String(params.page));
    qs.set('page_size', String(params?.page_size ?? 20));
    const resp = await get<PaginatedResponse<ComprobanteRetencionISLR> | ComprobanteRetencionISLR[]>(
      `/fiscal/retenciones-islr/?${qs.toString()}`,
    );
    return normalizePaginated(resp);
  },

  async list(params?: {
    periodo?: string;
    estado?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<ComprobanteRetencionISLR[]> {
    const page = await this.listPaginated({ ...params, page_size: params?.page_size ?? 100 });
    return page.results;
  },

  async emitir(payload: EmitirRetencionISLRPayload): Promise<ComprobanteRetencionISLR> {
    return post<ComprobanteRetencionISLR>(
      '/fiscal/retenciones-islr/emitir/',
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },

  async anular(idComprobante: string): Promise<ComprobanteRetencionISLR> {
    return post<ComprobanteRetencionISLR>(`/fiscal/retenciones-islr/${idComprobante}/anular/`, {});
  },

  async descargarPdf(idComprobante: string, numeroComprobante?: string): Promise<void> {
    await descargarArchivoAutenticado(
      `/fiscal/retenciones-islr/${idComprobante}/pdf/`,
      `retencion_islr_${numeroComprobante || idComprobante}.pdf`,
    );
  },

  async exportarXml(empresaId: string, periodoAAAAMM: string): Promise<void> {
    const qs = new URLSearchParams({ id_empresa: empresaId, periodo: periodoAAAAMM });
    await descargarArchivoAutenticado(
      `/fiscal/retenciones-islr/exportar-xml/?${qs.toString()}`,
      `retenciones_islr_${periodoAAAAMM}.xml`,
    );
  },

  async descargarArcAnualPdf(params: {
    empresaId?: string;
    anio: number;
    rifSujeto?: string;
    contactoId?: string;
  }): Promise<void> {
    const qs = new URLSearchParams({ anio: String(params.anio) });
    if (params.empresaId) qs.set('id_empresa', params.empresaId);
    if (params.rifSujeto) qs.set('rif_sujeto', params.rifSujeto);
    if (params.contactoId) qs.set('contacto', params.contactoId);
    const etiqueta = params.rifSujeto || params.contactoId || 'sujeto';
    await descargarArchivoAutenticado(
      `/fiscal/retenciones-islr/arc-anual-pdf/?${qs.toString()}`,
      `ARC_${params.anio}_${etiqueta}.pdf`,
    );
  },
};

export interface ActividadEconomicaMunicipal {
  id_actividad: string;
  id_empresa: string;
  id_sucursal?: string | null;
  municipio: string;
  codigo: string;
  nombre: string;
  alicuota: string;
  porcentaje_retencion: string;
  minimo_tributable_ut: string;
  activo: boolean;
  fecha_creacion?: string;
  fecha_actualizacion?: string;
}

export interface CargarCatalogoMunicipalResponse {
  municipio: string;
  creados: number;
  actualizados: number;
  existentes: number;
  total_catalogo: number;
}

export interface ComprobanteRetencionMunicipal {
  id_comprobante: string;
  id_empresa: string;
  id_sucursal?: string | null;
  contacto?: string | null;
  numero_comprobante: string;
  tipo_operacion: 'COMPRA' | 'VENTA';
  fecha_emision: string;
  periodo_fiscal: string;
  municipio: string;
  licencia_actividades_economicas: string;
  actividad_economica: string;
  actividad_codigo?: string;
  actividad_nombre?: string;
  id_factura_venta?: string | null;
  id_factura_compra?: string | null;
  tercero_nombre: string;
  tercero_rif: string;
  numero_factura_origen: string;
  numero_control_origen: string;
  moneda_documento: string;
  tasa_cambio: string;
  base_imponible_ves: string;
  alicuota_aplicada: string;
  porcentaje_retencion_aplicado: string;
  monto_retenido_ves: string;
  monto_retenido_usd: string;
  id_asiento_contable?: string | null;
  estado: 'EMITIDO' | 'ANULADO';
  activo: boolean;
  fecha_creacion: string;
  fecha_actualizacion: string;
}

export interface RegistrarRetencionMunicipalPayload {
  id_empresa?: string;
  id_sucursal?: string | null;
  contacto?: string | null;
  actividad_economica: string;
  tipo_operacion?: 'COMPRA' | 'VENTA';
  fecha_emision?: string;
  municipio?: string;
  licencia_actividades_economicas?: string;
  id_factura_compra?: string | null;
  id_factura_venta?: string | null;
  tercero_nombre?: string;
  tercero_rif?: string;
  numero_factura_origen?: string;
  numero_control_origen?: string;
  moneda_documento?: string;
  tasa_cambio?: string;
  base_imponible_ves?: string;
  base_imponible_documento?: string;
  alicuota?: string;
  porcentaje_retencion?: string;
  numero_comprobante?: string;
}

export const actividadMunicipalService = {
  async list(params?: { municipio?: string; search?: string }): Promise<ActividadEconomicaMunicipal[]> {
    const qs = new URLSearchParams({ page_size: '200' });
    if (params?.municipio) qs.set('municipio', params.municipio);
    if (params?.search) qs.set('search', params.search);
    const resp = await get<
      PaginatedResponse<ActividadEconomicaMunicipal> | ActividadEconomicaMunicipal[]
    >(`/fiscal/actividades-municipales/?${qs.toString()}`);
    return toList<ActividadEconomicaMunicipal>(resp);
  },

  async create(
    payload: Partial<ActividadEconomicaMunicipal>,
  ): Promise<ActividadEconomicaMunicipal> {
    return post<ActividadEconomicaMunicipal>(
      '/fiscal/actividades-municipales/',
      payload as Record<string, unknown>,
    );
  },

  async cargarCatalogo(params?: {
    id_empresa?: string;
    municipio?: string;
    sobrescribir?: boolean;
  }): Promise<CargarCatalogoMunicipalResponse> {
    return post<CargarCatalogoMunicipalResponse>(
      '/fiscal/actividades-municipales/cargar-catalogo/',
      (params ?? {}) as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },
};

export const retencionMunicipalService = {
  async listPaginated(params?: {
    periodo?: string;
    estado?: string;
    tipo_operacion?: string;
    municipio?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<ComprobanteRetencionMunicipal>> {
    const qs = new URLSearchParams();
    if (params?.periodo) qs.set('periodo', params.periodo);
    if (params?.estado) qs.set('estado', params.estado);
    if (params?.tipo_operacion) qs.set('tipo_operacion', params.tipo_operacion);
    if (params?.municipio) qs.set('municipio', params.municipio);
    if (params?.search) qs.set('search', params.search);
    if (params?.page) qs.set('page', String(params.page));
    qs.set('page_size', String(params?.page_size ?? 20));
    const resp = await get<
      PaginatedResponse<ComprobanteRetencionMunicipal> | ComprobanteRetencionMunicipal[]
    >(`/fiscal/retenciones-municipales/?${qs.toString()}`);
    return normalizePaginated(resp);
  },

  async list(params?: {
    periodo?: string;
    estado?: string;
    tipo_operacion?: string;
    municipio?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<ComprobanteRetencionMunicipal[]> {
    const page = await this.listPaginated({ ...params, page_size: params?.page_size ?? 100 });
    return page.results;
  },

  async registrar(
    payload: RegistrarRetencionMunicipalPayload,
  ): Promise<ComprobanteRetencionMunicipal> {
    return post<ComprobanteRetencionMunicipal>(
      '/fiscal/retenciones-municipales/registrar/',
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },

  async anular(idComprobante: string): Promise<ComprobanteRetencionMunicipal> {
    return post<ComprobanteRetencionMunicipal>(
      `/fiscal/retenciones-municipales/${idComprobante}/anular/`,
      {},
    );
  },

  async descargarPdf(idComprobante: string, numeroComprobante?: string): Promise<void> {
    await descargarArchivoAutenticado(
      `/fiscal/retenciones-municipales/${idComprobante}/pdf/`,
      `retencion_municipal_${numeroComprobante || idComprobante}.pdf`,
    );
  },

  async exportarTxt(
    empresaId: string,
    periodoAAAAMM: string,
    formato: 'TXT' | 'CSV' = 'TXT',
    municipio?: string,
  ): Promise<void> {
    const qs = new URLSearchParams({
      id_empresa: empresaId,
      periodo: periodoAAAAMM,
      formato,
    });
    if (municipio) qs.set('municipio', municipio);
    const ext = formato === 'CSV' ? 'csv' : 'txt';
    await descargarArchivoAutenticado(
      `/fiscal/retenciones-municipales/exportar-txt/?${qs.toString()}`,
      `retenciones_municipales_${periodoAAAAMM}.${ext}`,
    );
  },
};

export const libroInventarioArt177Service = {
  async consultar(
    empresaId: string,
    params: { periodo?: string; desde?: string; hasta?: string },
  ): Promise<LibroInventarioArt177Response> {
    const qs = new URLSearchParams({ empresa: empresaId });
    if (params.periodo) {
      qs.set('periodo', params.periodo);
    } else {
      if (params.desde) qs.set('desde', params.desde);
      if (params.hasta) qs.set('hasta', params.hasta);
    }
    return get<LibroInventarioArt177Response>(`/fiscal/libro-inventario-art177/?${qs.toString()}`);
  },
};

export const periodoFiscalService = {
  async list(empresaId: string): Promise<PeriodoFiscalItem[]> {
    return get<PeriodoFiscalItem[]>(`/fiscal/periodos-fiscales/?empresa=${encodeURIComponent(empresaId)}`);
  },

  async cerrar(empresaId: string, anio: number, mes: number): Promise<CerrarPeriodoFiscalResponse> {
    return post<CerrarPeriodoFiscalResponse>(
      `/fiscal/periodos-fiscales/${anio}/${mes}/cerrar/?empresa=${encodeURIComponent(empresaId)}`,
      {},
    );
  },
};

export const imprentaDigitalService = {
  async listPaginated(params?: {
    tipo_documento?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<DocumentoImprentaDigital>> {
    const qs = new URLSearchParams();
    if (params?.tipo_documento) qs.set('tipo_documento', params.tipo_documento);
    if (params?.search) qs.set('search', params.search);
    if (params?.page) qs.set('page', String(params.page));
    qs.set('page_size', String(params?.page_size ?? 20));
    const resp = await get<PaginatedResponse<DocumentoImprentaDigital> | DocumentoImprentaDigital[]>(
      `/fiscal/imprenta-digital/?${qs.toString()}`,
    );
    return normalizePaginated(resp);
  },

  async list(params?: {
    tipo_documento?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<DocumentoImprentaDigital[]> {
    const page = await this.listPaginated({ ...params, page_size: params?.page_size ?? 100 });
    return page.results;
  },

  async emitir(payload: EmitirImprentaDigitalPayload): Promise<DocumentoImprentaDigital> {
    return post<DocumentoImprentaDigital>(
      '/fiscal/imprenta-digital/emitir/',
      payload as unknown as Record<string, unknown>,
      { headers: { [IDEMPOTENCY_HEADER]: newIdempotencyKey() } },
    );
  },

  async anular(idEmision: string, motivo: string): Promise<DocumentoImprentaDigital> {
    return post<DocumentoImprentaDigital>(`/fiscal/imprenta-digital/${idEmision}/anular/`, { motivo });
  },
};
