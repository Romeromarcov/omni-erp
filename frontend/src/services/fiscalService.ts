import { del, fetchText, get, post, put } from './api';
import { descargarArchivoAutenticado } from '../utils/descarga';

// ── Types ────────────────────────────────────────────────────────────────────

export interface ConfiguracionFiscalEmpresa {
  id: string;
  id_empresa: string;
  contribuyente_iva: boolean;
  aplica_igtf: boolean;
  tasa_igtf: string;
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
