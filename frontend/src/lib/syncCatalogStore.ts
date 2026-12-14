/**
 * Almacén local de réplica de catálogo sincronizada vía `pullAllDeltas` (Plan 11 — Ola 4 / Plan 12 Ola F2).
 *
 * Persiste en `IndexedDB` (vía `idb`, superando el techo de 5 MB de `localStorage`) con:
 *   - Caché síncrona en memoria para lecturas instantáneas en POS y Escáner.
 *   - Hidratación asíncrona desde `IndexedDB` (`hydrateSyncedCatalogStore`).
 *   - Fallback transparente a `localStorage` en entornos sin `IndexedDB` (jsdom / SSR).
 */

import type { IDBPDatabase } from 'idb';
import type { SyncEntity, SyncRecord } from '../services/syncService';

const CATALOG_PREFIX = 'omni_sync_catalog_v1:';
const CURSOR_PREFIX = 'omni_sync_cursor_v1:';

const IDB_NAME = 'omni-erp-sync-catalog';
const IDB_VERSION = 1;
const STORE_CATALOGS = 'catalogs';
const STORE_CURSORS = 'cursors';

const PK_BY_ENTITY = new Map<SyncEntity, string>([
  ['productos', 'id_producto'],
  ['categorias_producto', 'id_categoria_producto'],
  ['unidades_medida', 'id_unidad_medida'],
  ['clientes', 'id_cliente'],
  ['variantes_producto', 'id_variante'],
]);

const memoryCatalog = new Map<string, SyncRecord[]>();
const memoryCursors = new Map<string, string>();

let dbPromise: Promise<IDBPDatabase | null> | null = null;
let pendingPersistence: Promise<void> = Promise.resolve();

function hasIndexedDB(): boolean {
  try {
    return typeof indexedDB !== 'undefined' && indexedDB !== null;
  } catch {
    return false;
  }
}

function getSafeLS(): Storage | null {
  try {
    return typeof window !== 'undefined' && window.localStorage ? window.localStorage : null;
  } catch {
    return null;
  }
}

function getCatalogDB(): Promise<IDBPDatabase | null> {
  if (!hasIndexedDB()) {
    return Promise.resolve(null);
  }
  if (!dbPromise) {
    dbPromise = import('idb')
      .then(({ openDB }) =>
        openDB(IDB_NAME, IDB_VERSION, {
          upgrade(db) {
            if (!db.objectStoreNames.contains(STORE_CATALOGS)) {
              db.createObjectStore(STORE_CATALOGS);
            }
            if (!db.objectStoreNames.contains(STORE_CURSORS)) {
              db.createObjectStore(STORE_CURSORS);
            }
          },
        }),
      )
      .catch(() => null);
  }
  return dbPromise;
}

/** Reinicia la referencia interna de IndexedDB (útil en tests con fake IndexedDB). */
export function resetSyncedCatalogDBForTests(): void {
  dbPromise = null;
}

/** Espera a que terminen las escrituras asíncronas encoladas hacia IndexedDB. */
export function flushSyncedCatalogPersistence(): Promise<void> {
  return pendingPersistence;
}

function enqueuePersist(op: () => Promise<void>): void {
  pendingPersistence = pendingPersistence.then(op, op).catch(() => undefined);
}

function catalogKey(empresaId: string, entity: SyncEntity): string {
  return `${CATALOG_PREFIX}${empresaId || 'default'}:${entity}`;
}

function cursorKey(empresaId: string, entity: SyncEntity): string {
  return `${CURSOR_PREFIX}${empresaId || 'default'}:${entity}`;
}

/**
 * Hidrata la caché en memoria desde `IndexedDB` (y migra entradas legadas de `localStorage` si existen).
 */
export async function hydrateSyncedCatalogStore(empresaId?: string): Promise<void> {
  const db = await getCatalogDB();
  if (!db) return;

  const catFilter = empresaId ? `${CATALOG_PREFIX}${empresaId}:` : CATALOG_PREFIX;
  const curFilter = empresaId ? `${CURSOR_PREFIX}${empresaId}:` : CURSOR_PREFIX;

  try {
    const catKeys = await db.getAllKeys(STORE_CATALOGS);
    for (const rawKey of catKeys) {
      const k = String(rawKey);
      if (!k.startsWith(catFilter)) continue;
      if (!memoryCatalog.has(k)) {
        const rows = (await db.get(STORE_CATALOGS, k)) as unknown;
        if (Array.isArray(rows)) {
          memoryCatalog.set(k, rows as SyncRecord[]);
        }
      }
    }
    const curKeys = await db.getAllKeys(STORE_CURSORS);
    for (const rawKey of curKeys) {
      const k = String(rawKey);
      if (!k.startsWith(curFilter)) continue;
      if (!memoryCursors.has(k)) {
        const val = (await db.get(STORE_CURSORS, k)) as unknown;
        if (typeof val === 'string' && val) {
          memoryCursors.set(k, val);
        }
      }
    }
  } catch {
    /* noop */
  }
}

export function getSyncCursor(empresaId: string, entity: SyncEntity): string | undefined {
  const key = cursorKey(empresaId, entity);
  const mem = memoryCursors.get(key);
  if (mem) return mem;
  const ls = getSafeLS();
  if (ls) {
    try {
      const val = ls.getItem(key);
      if (val) {
        memoryCursors.set(key, val);
        return val;
      }
    } catch {
      /* noop */
    }
  }
  return undefined;
}

export function setSyncCursor(empresaId: string, entity: SyncEntity, serverTime: string): void {
  if (!serverTime) return;
  const key = cursorKey(empresaId, entity);
  memoryCursors.set(key, serverTime);

  if (hasIndexedDB()) {
    enqueuePersist(async () => {
      const db = await getCatalogDB();
      if (db) {
        await db.put(STORE_CURSORS, serverTime, key);
      }
    });
  }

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
  const mem = memoryCatalog.get(key);
  if (mem) return mem as T[];

  const ls = getSafeLS();
  if (ls) {
    try {
      const raw = ls.getItem(key);
      if (raw) {
        const parsed: unknown = JSON.parse(raw);
        if (Array.isArray(parsed)) {
          memoryCatalog.set(key, parsed as SyncRecord[]);
          return parsed as T[];
        }
      }
    } catch {
      /* noop */
    }
  }
  return [] as T[];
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

  if (hasIndexedDB()) {
    const snapshotToSave = merged.slice();
    enqueuePersist(async () => {
      const db = await getCatalogDB();
      if (db) {
        await db.put(STORE_CATALOGS, snapshotToSave, key);
        // Liberar copia legada de localStorage cuando IndexedDB persiste con éxito.
        const lsClean = getSafeLS();
        if (lsClean) {
          try {
            lsClean.removeItem(key);
          } catch {
            /* noop */
          }
        }
      }
    });
  } else {
    const ls = getSafeLS();
    if (ls) {
      try {
        ls.setItem(key, JSON.stringify(merged));
      } catch {
        /* localStorage lleno: se mantiene copia en memoria */
      }
    }
  }
  return merged;
}

export function clearSyncedCatalogStore(empresaId?: string): void {
  const ls = getSafeLS();
  if (!empresaId) {
    memoryCatalog.clear();
    memoryCursors.clear();
    if (hasIndexedDB()) {
      enqueuePersist(async () => {
        const db = await getCatalogDB();
        if (db) {
          await db.clear(STORE_CATALOGS);
          await db.clear(STORE_CURSORS);
        }
      });
    }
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
  if (hasIndexedDB()) {
    enqueuePersist(async () => {
      const db = await getCatalogDB();
      if (!db) return;
      const catKeys = await db.getAllKeys(STORE_CATALOGS);
      for (const rawKey of catKeys) {
        const k = String(rawKey);
        if (k.startsWith(catPrefix)) await db.delete(STORE_CATALOGS, k);
      }
      const curKeys = await db.getAllKeys(STORE_CURSORS);
      for (const rawKey of curKeys) {
        const k = String(rawKey);
        if (k.startsWith(curPrefix)) await db.delete(STORE_CURSORS, k);
      }
    });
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

if (hasIndexedDB()) {
  void hydrateSyncedCatalogStore();
}
