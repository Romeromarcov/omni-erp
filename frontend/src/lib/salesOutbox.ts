/**
 * Outbox de ventas POS creadas sin red — adaptado sobre el outbox unificado
 * `domainOutbox.ts` (Plan 11 — Ola 4).
 *
 * Mantiene la API pública de `salesOutbox.ts` para `PosPage.tsx` y tests
 * existentes, almacenando y drenando las ventas dentro del store unificado
 * bajo `domain: 'pos'`.
 */

import {
  clearDomainOutbox,
  clearSyncedDomainOutboxItems,
  discardDomainOutboxItem,
  enqueueDomainOutbox,
  flushDomainOutbox,
  listDomainOutboxItems,
  retryDomainOutboxItem,
  type DomainOutboxItem,
  type DomainOutboxStatus,
} from './domainOutbox';

export type OutboxSaleEstado = 'PENDIENTE' | 'SINCRONIZADA' | 'REQUIERE_REVISION';

export interface OutboxSale {
  idempotencyKey: string;
  endpoint: string;
  payload: Record<string, unknown>;
  createdAt: number;
  estado?: OutboxSaleEstado;
  empresaId?: string;
  folioProvisional?: string;
  totalProvisional?: string;
  codigoIso?: string;
  idNotaVenta?: string;
  numeroNota?: string;
  syncedAt?: number;
  alertaStockNegativo?: boolean;
  errorMensaje?: string;
  errorCodigo?: string;
  errorStatus?: number;
}

export interface FlushSincronizada {
  idempotencyKey: string;
  idNotaVenta?: string;
  numeroNota?: string;
  alertaStockNegativo?: boolean;
}

export interface FlushError {
  idempotencyKey: string;
  status?: number;
  codigo?: string;
  mensaje: string;
}

export interface FlushResult {
  enviados: number;
  rechazados: number;
  pendientes: number;
  errores: FlushError[];
  sincronizadas?: FlushSincronizada[];
}

export type SalePoster = (
  endpoint: string,
  payload: Record<string, unknown>,
  idempotencyKey: string,
) => Promise<unknown>;

function mapEstado(estado: DomainOutboxStatus): OutboxSaleEstado {
  if (estado === 'SINCRONIZADA') return 'SINCRONIZADA';
  if (estado === 'CONFLICTO' || estado === 'REQUIERE_REVISION') return 'REQUIERE_REVISION';
  return 'PENDIENTE';
}

function toOutboxSale(item: DomainOutboxItem): OutboxSale {
  const meta = item.meta ?? {};
  return {
    idempotencyKey: item.idempotencyKey,
    endpoint: item.endpoint,
    payload: item.payload,
    createdAt: item.createdAt,
    estado: mapEstado(item.estado),
    ...(item.empresaId ? { empresaId: item.empresaId } : {}),
    ...(typeof meta.folioProvisional === 'string' ? { folioProvisional: meta.folioProvisional } : {}),
    ...(typeof meta.totalProvisional === 'string' ? { totalProvisional: meta.totalProvisional } : {}),
    ...(typeof meta.codigoIso === 'string' ? { codigoIso: meta.codigoIso } : {}),
    ...(typeof meta.idNotaVenta === 'string' ? { idNotaVenta: meta.idNotaVenta } : {}),
    ...(typeof meta.numeroNota === 'string' ? { numeroNota: meta.numeroNota } : {}),
    ...(typeof item.syncedAt === 'number' ? { syncedAt: item.syncedAt } : {}),
    ...(meta.alertaStockNegativo === true ? { alertaStockNegativo: true } : {}),
    ...(item.errorMensaje ? { errorMensaje: item.errorMensaje } : {}),
    ...(item.errorCodigo ? { errorCodigo: item.errorCodigo } : {}),
    ...(typeof item.errorStatus === 'number' ? { errorStatus: item.errorStatus } : {}),
  };
}

/** Encola una venta para reenvío diferido (idempotente por idempotencyKey). */
export async function enqueueSale(entry: OutboxSale): Promise<void> {
  const meta: Record<string, unknown> = {};
  if (entry.folioProvisional) meta.folioProvisional = entry.folioProvisional;
  if (entry.totalProvisional) meta.totalProvisional = entry.totalProvisional;
  if (entry.codigoIso) meta.codigoIso = entry.codigoIso;
  if (entry.idNotaVenta) meta.idNotaVenta = entry.idNotaVenta;
  if (entry.numeroNota) meta.numeroNota = entry.numeroNota;
  if (entry.alertaStockNegativo) meta.alertaStockNegativo = true;

  await enqueueDomainOutbox({
    idempotencyKey: entry.idempotencyKey,
    domain: 'pos',
    action: 'pos_venta',
    empresaId: entry.empresaId,
    endpoint: entry.endpoint,
    payload: entry.payload,
    createdAt: entry.createdAt,
    estado: entry.estado,
    label: entry.folioProvisional || `Venta POS (${entry.idempotencyKey.slice(0, 8)})`,
    ...(Object.keys(meta).length > 0 ? { meta } : {}),
  });
}

/** Lista las ventas pendientes de envío en orden FIFO. */
export async function listPending(): Promise<OutboxSale[]> {
  const items = await listDomainOutboxItems({ domain: 'pos' });
  return items.filter((v) => v.estado === 'PENDIENTE').map(toOutboxSale);
}

/** Lista todas las entradas del outbox POS (pendientes, sincronizadas y en revisión). */
export async function listOutboxItems(): Promise<OutboxSale[]> {
  const items = await listDomainOutboxItems({ domain: 'pos' });
  return items.map(toOutboxSale);
}

/** Descarta explícitamente una entrada del outbox por su idempotencyKey. */
export async function discardOutboxItem(idempotencyKey: string): Promise<void> {
  await discardDomainOutboxItem(idempotencyKey);
}

/** Reencola una entrada en 'REQUIERE_REVISION' para volver a intentar su envío. */
export async function retryOutboxItem(idempotencyKey: string): Promise<void> {
  await retryDomainOutboxItem(idempotencyKey);
}

/** Limpia solo las ventas ya sincronizadas preservando pendientes y en revisión. */
export async function clearSyncedOutboxItems(): Promise<void> {
  await clearSyncedDomainOutboxItems('pos');
}

/** Vacía la cola POS del outbox (uso en logout / reset). */
export async function clearOutbox(): Promise<void> {
  await clearDomainOutbox('pos');
}

/** Reenvía las ventas POS pendientes en orden FIFO usando `domainOutbox.ts`. */
export async function flushOutbox(poster: SalePoster): Promise<FlushResult> {
  const res = await flushDomainOutbox(poster, { domain: 'pos', forceRetryBackoff: true });
  const sincronizadas: FlushSincronizada[] = res.sincronizadas.map((s) => {
    const obj = s.response && typeof s.response === 'object' ? (s.response as Record<string, unknown>) : {};
    const idNotaVenta = typeof obj.id_nota_venta === 'string' ? obj.id_nota_venta : undefined;
    const numeroNota =
      typeof obj.numero_nota === 'string'
        ? obj.numero_nota
        : typeof obj.numero_nota_venta === 'string'
          ? obj.numero_nota_venta
          : undefined;
    const alertaStockNegativo = obj.alerta_stock_negativo === true;
    return {
      idempotencyKey: s.idempotencyKey,
      idNotaVenta,
      numeroNota,
      alertaStockNegativo,
    };
  });

  return {
    enviados: res.enviados,
    rechazados: res.rechazados + res.conflictos,
    pendientes: res.pendientes,
    errores: res.errores.map((e) => ({
      idempotencyKey: e.idempotencyKey,
      status: e.status,
      codigo: e.codigo,
      mensaje: e.mensaje,
    })),
    sincronizadas,
  };
}
