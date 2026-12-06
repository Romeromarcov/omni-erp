/**
 * Servicio del módulo de Escáner (código de barras · QR · NFC).
 * Resuelve códigos reales contra inventario, documentos de ventas y CRM.
 */
import { D, sumDecimals, toFixedStr } from '../lib/decimal';
import { listSyncedCatalogRecords } from '../lib/syncCatalogStore';
import { getEmpresaId } from '../utils/empresa';
import { get } from './api';
import { buscarClientes } from './clientesService';
import { productoInventarioService, stockActualService } from './inventarioService';

export type ScanMode = 'barcode' | 'qr' | 'nfc';

export interface ScanResult {
  code: string;
  kind: string;
  title: string;
  sub: string;
  rows: Array<[string, string]>;
  action: string;
  entity: 'producto' | 'documento' | 'cliente';
  entityId: string;
  route: string;
}

export interface ScanModeMeta {
  id: ScanMode;
  label: string;
}

export const SCAN_MODES: ScanModeMeta[] = [
  { id: 'barcode', label: 'Código' },
  { id: 'qr', label: 'QR' },
  { id: 'nfc', label: 'NFC' },
];

export interface RecentScan {
  entity: ScanResult['entity'];
  title: string;
  code: string;
  route: string;
}

const RECENT_SCANS_KEY = 'omni_recent_scans';
const MAX_RECENT_SCANS = 8;

export function getRecentScans(): RecentScan[] {
  try {
    const raw = localStorage.getItem(RECENT_SCANS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as RecentScan[]) : [];
  } catch {
    return [];
  }
}

export function recordRecentScan(result: ScanResult): RecentScan[] {
  const actual = getRecentScans().filter((r) => r.code !== result.code);
  const next: RecentScan[] = [
    { entity: result.entity, title: result.title, code: result.code, route: result.route },
    ...actual,
  ].slice(0, MAX_RECENT_SCANS);
  try {
    localStorage.setItem(RECENT_SCANS_KEY, JSON.stringify(next));
  } catch {
    // Storage lleno o no disponible: continuar en memoria sin fallar.
  }
  return next;
}

async function buscarProductoScan(codigo: string): Promise<ScanResult | null> {
  try {
    const empresaId = getEmpresaId() || undefined;
    const prod = await productoInventarioService.buscarPorBarcode(codigo, empresaId);
    const stockList = await stockActualService.getAll({ producto: prod.id_producto });
    const existencia = toFixedStr(sumDecimals(stockList.map((s) => D(s.cantidad_disponible || 0))));
    return {
      code: prod.codigo_barras || prod.sku || codigo,
      kind: prod.codigo_barras ? 'Código de barras / Producto' : 'SKU / Producto',
      title: prod.nombre_producto,
      sub: `${prod.sku || 'Sin SKU'} · ${prod.nombre_categoria || prod.tipo_producto}`,
      rows: [
        ['Existencia total', `${existencia} und`],
        ['Precio sugerido', toFixedStr(prod.precio_venta_sugerido || '0')],
        ['Costo promedio', toFixedStr(prod.costo_promedio || '0')],
      ],
      action: 'Ver Kardex del Producto',
      entity: 'producto',
      entityId: prod.id_producto,
      route: `/inventario/kardex/${prod.id_producto}`,
    };
  } catch {
    const empresaId = getEmpresaId() || '';
    const offlineProds = listSyncedCatalogRecords(empresaId, 'productos');
    const q = codigo.trim().toLowerCase();
    const match = offlineProds.find(
      (p) =>
        String(p.sku ?? '').toLowerCase() === q ||
        String(p.id_producto ?? '').toLowerCase() === q ||
        String(p.nombre_producto ?? '').toLowerCase() === q,
    );
    if (!match) return null;
    return {
      code: String(match.sku || codigo),
      kind: 'Catálogo offline · Producto',
      title: String(match.nombre_producto ?? codigo),
      sub: `${String(match.sku || 'Sin SKU')} · Caché local`,
      rows: [
        ['Precio sugerido', toFixedStr(String(match.precio_venta_sugerido ?? '0'))],
        ['Costo promedio', toFixedStr(String(match.costo_promedio ?? '0'))],
      ],
      action: 'Ver Kardex del Producto',
      entity: 'producto',
      entityId: String(match.id_producto),
      route: `/inventario/kardex/${String(match.id_producto)}`,
    };
  }
}

interface DocListResponse<T> {
  results?: T[];
}

async function buscarDocumentoScan(codigo: string): Promise<ScanResult | null> {
  const limpio = codigo.replace(/^OMNI:\/\/DOC\//i, '').trim();
  if (!limpio) return null;
  const qs = encodeURIComponent(limpio);

  try {
    const facRes = await get<
      | DocListResponse<{
          id_factura: string;
          numero_factura: string;
          numero_control?: string;
          estado: string;
          monto_total?: string;
        }>
      | Array<{
          id_factura: string;
          numero_factura: string;
          numero_control?: string;
          estado: string;
          monto_total?: string;
        }>
    >(`/ventas/facturas-fiscales/?search=${qs}`);
    const facturas = Array.isArray(facRes) ? facRes : (facRes.results ?? []);
    if (facturas.length > 0) {
      const f =
        facturas.find(
          (item) =>
            item.numero_factura?.toUpperCase() === limpio.toUpperCase() ||
            item.numero_control?.toUpperCase() === limpio.toUpperCase(),
        ) ?? facturas[0];
      return {
        code: limpio,
        kind: 'Código QR · Factura Fiscal',
        title: `Factura Fiscal ${f.numero_factura}`,
        sub: `Estado: ${f.estado}`,
        rows: [
          ['Estado', f.estado],
          ['Total', f.monto_total ? toFixedStr(f.monto_total) : '—'],
        ],
        action: 'Abrir Factura Fiscal',
        entity: 'documento',
        entityId: f.id_factura,
        route: `/ventas/facturas-fiscales/${f.id_factura}`,
      };
    }
  } catch {
    // Continuar con Notas de Venta si FacturaFiscal no devuelve coincidencia.
  }

  try {
    const nvRes = await get<
      | DocListResponse<{ id_nota_venta: string; numero_nota?: string; numero_nota_venta?: string; estado: string }>
      | Array<{ id_nota_venta: string; numero_nota?: string; numero_nota_venta?: string; estado: string }>
    >(`/ventas/notas-venta/?search=${qs}`);
    const notas = Array.isArray(nvRes) ? nvRes : (nvRes.results ?? []);
    if (notas.length > 0) {
      const nv =
        notas.find(
          (item) => (item.numero_nota || item.numero_nota_venta || '').toUpperCase() === limpio.toUpperCase(),
        ) ?? notas[0];
      const num = nv.numero_nota || nv.numero_nota_venta || limpio;
      return {
        code: limpio,
        kind: 'Código QR · Nota de Venta',
        title: `Nota de Venta ${num}`,
        sub: `Estado: ${nv.estado}`,
        rows: [['Estado', nv.estado]],
        action: 'Abrir Nota de Venta',
        entity: 'documento',
        entityId: nv.id_nota_venta,
        route: `/ventas/notas-venta/${nv.id_nota_venta}`,
      };
    }
  } catch {
    return null;
  }
  return null;
}

async function buscarClienteScan(codigo: string): Promise<ScanResult | null> {
  try {
    const empresaId = getEmpresaId() || undefined;
    const clientes = await buscarClientes(codigo, empresaId);
    if (clientes.length === 0) return null;
    const c = clientes[0];
    return {
      code: codigo,
      kind: 'Etiqueta NFC · Cliente',
      title: c.razon_social,
      sub: `RIF: ${c.rif}${c.tipo_cliente ? ` · ${c.tipo_cliente}` : ''}`,
      rows: [
        ['RIF', c.rif],
        ['Límite de crédito', c.limite_credito ? toFixedStr(c.limite_credito) : '—'],
      ],
      action: 'Ir a Clientes / Cartera',
      entity: 'cliente',
      entityId: c.id_cliente,
      route: '/crm/clientes',
    };
  } catch {
    const empresaId = getEmpresaId() || '';
    const offlineClientes = listSyncedCatalogRecords(empresaId, 'clientes');
    const q = codigo.trim().toLowerCase();
    const match = offlineClientes.find(
      (c) =>
        String(c.rif ?? '').toLowerCase() === q ||
        String(c.razon_social ?? '').toLowerCase().includes(q),
    );
    if (!match) return null;
    return {
      code: codigo,
      kind: 'Catálogo offline · Cliente',
      title: String(match.razon_social ?? codigo),
      sub: `RIF: ${String(match.rif ?? '—')} · Caché local`,
      rows: [['RIF', String(match.rif ?? '—')]],
      action: 'Ir a Clientes / Cartera',
      entity: 'cliente',
      entityId: String(match.id_cliente),
      route: '/crm/clientes',
    };
  }
}

/**
 * Resuelve un código escaneado contra los endpoints reales de Omni ERP.
 * Devuelve `null` si no existe coincidencia.
 */
export async function resolveScan(mode: ScanMode, rawCode?: string): Promise<ScanResult | null> {
  const code = (rawCode ?? '').trim();
  if (!code) return null;

  if (mode === 'qr' || /^(OMNI:\/\/DOC\/|FF-|FAC-|NV-)/i.test(code)) {
    const doc = await buscarDocumentoScan(code);
    if (doc) return doc;
  }

  if (mode === 'nfc' || /^[JVEGP]-?\d{4,}/i.test(code)) {
    const cli = await buscarClienteScan(code);
    if (cli) return cli;
  }

  return buscarProductoScan(code);
}
