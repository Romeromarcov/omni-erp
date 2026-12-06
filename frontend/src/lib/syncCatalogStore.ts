/**
 * Almacén local de réplica de catálogo sincronizada vía `pullAllDeltas` (Plan 11 — Ola 4).
 *
 * Guarda por `(empresaId, entity)` el último cursor `server_time` devuelto por
 * `/api/sync/pull/` y los registros proyectados (solo catálogo no sensible),
 * permitiendo búsquedas offline en POS y Escáner tras recargas `F5`.
 */

import type { SyncEntity, SyncRecord } from '../services/syncService';

const CATALOG_PREFIX = 'omni_sync_catalog_v1:';
const CURSOR_PREFIX = 'omni_sync_cursor_v1:';

const PK_BY_ENTITY = new Map<SyncEntity, string>([
  ['productos', 'id_producto'],
  ['categorias_producto', 'id_categoria_producto'],
  ['unidades_medida', 'id_unidad_medida'],
  ['clientes', 'id_cliente'],
  ['variantes_producto', 'id_variante'],
]);

const memoryCatalog = new Map<string, SyncRecord[]>();
const memoryCursors = new Map<string, string>();

function getSafeLS(): Storage | null {
  try {
    return typeof window !== 'undefined' && window.localStorage ? window.localStorage : null;
  } catch {
    return null;
  }
}

function catalogKey(empresaId: string, entity: SyncEntity): string {
  return `${CATALOG_PREFIX}${empresaId || 'default'}:${entity}`;
}

function cursorKey(empresaId: string, entity: SyncEntity): string {
  return `${CURSOR_PREFIX}${empresaId || 'default'}:${entity}`;
}

export function getSyncCursor(empresaId: string, entity: SyncEntity): string | undefined {
  const key = cursorKey(empresaId, entity);
  const ls = getSafeLS();
  if (ls) {
    try {
      const val = ls.getItem(key);
      if (val) return val;
    } catch {
      /* noop */
    }
  }
  return memoryCursors.get(key);
}

export function setSyncCursor(empresaId: string, entity: SyncEntity, serverTime: string): void {
  if (!serverTime) return;
  const key = cursorKey(empresaId, entity);
  memoryCursors.set(key, serverTime);
  const ls = getSafeLS();
  if (ls) {
    try {
      ls.setItem(key, serverTime);
    } catch {
      /* noop */
    }
  }
}

export function listSyncedCatalogRecords<T extends SyncRecord = SyncRecord>(
  empresaId: string,
  entity: SyncEntity,
): T[] {
  const key = catalogKey(empresaId, entity);
  const ls = getSafeLS();
  if (ls) {
    try {
      const raw = ls.getItem(key);
      if (raw) {
        const parsed: unknown = JSON.parse(raw);
        if (Array.isArray(parsed)) return parsed as T[];
      }
    } catch {
      /* noop */
    }
  }
  return (memoryCatalog.get(key) ?? []) as T[];
}

export function upsertSyncedCatalogRecords<T extends SyncRecord = SyncRecord>(
  empresaId: string,
  entity: SyncEntity,
  incoming: T[],
): T[] {
  const pk = PK_BY_ENTITY.get(entity);
  if (!pk) return incoming;

  const existing = listSyncedCatalogRecords<T>(empresaId, entity);
  const byPk = new Map<unknown, T>();
  for (const r of existing) {
    // eslint-disable-next-line security/detect-object-injection -- FP: pk es constante de PK_BY_ENTITY
    byPk.set(r[pk], r);
  }
  for (const r of incoming) {
    // eslint-disable-next-line security/detect-object-injection -- FP: pk es constante de PK_BY_ENTITY
    const id = r[pk];
    if (r.activo === false) {
      byPk.delete(id);
    } else {
      byPk.set(id, r);
    }
  }
  const merged = [...byPk.values()];
  const key = catalogKey(empresaId, entity);
  memoryCatalog.set(key, merged);

  const ls = getSafeLS();
  if (ls) {
    try {
      ls.setItem(key, JSON.stringify(merged));
    } catch {
      /* localStorage lleno: se mantiene copia en memoria */
    }
  }
  return merged;
}

export function clearSyncedCatalogStore(empresaId?: string): void {
  const ls = getSafeLS();
  if (!empresaId) {
    memoryCatalog.clear();
    memoryCursors.clear();
    if (ls) {
      try {
        Object.keys(ls)
          .filter((k) => k.startsWith(CATALOG_PREFIX) || k.startsWith(CURSOR_PREFIX))
          .forEach((k) => ls.removeItem(k));
      } catch {
        /* noop */
      }
    }
    return;
  }

  const catPrefix = `${CATALOG_PREFIX}${empresaId}:`;
  const curPrefix = `${CURSOR_PREFIX}${empresaId}:`;
  for (const k of [...memoryCatalog.keys()]) {
    if (k.startsWith(catPrefix)) memoryCatalog.delete(k);
  }
  for (const k of [...memoryCursors.keys()]) {
    if (k.startsWith(curPrefix)) memoryCursors.delete(k);
  }
  if (ls) {
    try {
      Object.keys(ls)
        .filter((k) => k.startsWith(catPrefix) || k.startsWith(curPrefix))
        .forEach((k) => ls.removeItem(k));
    } catch {
      /* noop */
    }
  }
}
