/**
 * Outbox unificado offline-first para flujos críticos de campo (Plan 11 — Ola 4).
 *
 * Unifica en IndexedDB (con fallback seguro a memoria en jsdom/SSR) las mutaciones
 * diferidas de:
 *   - POS (`pos`)
 *   - CxC / Cobranza (`cxc`)
 *   - Portal del Conductor (`conductor`)
 *   - Inventario / Escáner / Conteos (`inventario`)
 *
 * Garantías:
 *   - Clave de idempotencia UUIDv7 estable generada al encolar.
 *   - Aislamiento estricto por tenant (`empresaId`): nunca reenvía operaciones de
 *     Empresa A cuando la sesión activa cambió a Empresa B.
 *   - Backoff exponencial ante errores transitorios (red / 5xx).
 *   - Clasificación explícita de conflictos (`409` -> `CONFLICTO`) y rechazos
 *     de validación/negocio (`422` / `4xx` -> `REQUIERE_REVISION`) sin bucle infinito.
 *   - Suscripción reactiva (`subscribeDomainOutbox` / `useDomainOutbox`) para UI.
 */

import { useEffect, useMemo, useSyncExternalStore } from 'react';
import { newIdempotencyKey } from './idempotency';
import { getEmpresaId } from '../utils/empresa';

const scopedIdempotencyKeys = new Map<string, string>();

/** Ejecuta `fn` asociando una clave de idempotencia estable en un scope síncrono. */
export function runWithIdempotencyKey<T>(scope: string, key: string, fn: () => T): T {
  scopedIdempotencyKeys.set(scope, key);
  try {
    return fn();
  } finally {
    scopedIdempotencyKeys.delete(scope);
  }
}

/** Retorna la clave activa en scope síncrono si existe (sin generar una nueva). */
export function getScopedIdempotencyKey(scope: string): string | undefined {
  return scopedIdempotencyKeys.get(scope);
}

/** Resuelve la clave explícita, la activa en scope o genera una nueva UUIDv7. */
export function resolveIdempotencyKey(scope: string, explicitKey?: string): string {
  return explicitKey || scopedIdempotencyKeys.get(scope) || newIdempotencyKey();
}

const DB_NAME = 'omni-erp-domain-outbox';
const STORE_NAME = 'entries';
const STORAGE_KEY = 'cola_v1';

export type OutboxDomain = 'pos' | 'cxc' | 'conductor' | 'inventario';

export type DomainOutboxStatus =
  | 'PENDIENTE'
  | 'SINCRONIZADA'
  | 'CONFLICTO'
  | 'REQUIERE_REVISION';

export interface DomainOutboxItem {
  idempotencyKey: string;
  domain: OutboxDomain;
  action: string;
  empresaId: string;
  endpoint: string;
  method: 'POST';
  payload: Record<string, unknown>;
  createdAt: number;
  estado: DomainOutboxStatus;
  attempts: number;
  nextRetryAt?: number;
  lastAttemptAt?: number;
  syncedAt?: number;
  label?: string;
  meta?: Record<string, unknown>;
  errorMensaje?: string;
  errorCodigo?: string;
  errorStatus?: number;
  serverRecord?: Record<string, unknown>;
}

export interface EnqueueDomainOutboxInput {
  idempotencyKey?: string;
  domain: OutboxDomain;
  action: string;
  empresaId?: string;
  endpoint: string;
  method?: 'POST';
  payload: Record<string, unknown>;
  createdAt?: number;
  estado?: DomainOutboxStatus;
  label?: string;
  meta?: Record<string, unknown>;
}

export type DomainOutboxPoster = (
  endpoint: string,
  payload: Record<string, unknown>,
  idempotencyKey: string,
) => Promise<unknown>;

export interface DomainFlushSyncedItem {
  idempotencyKey: string;
  domain: OutboxDomain;
  action: string;
  response: unknown;
}

export interface DomainFlushErrorItem {
  idempotencyKey: string;
  domain: OutboxDomain;
  status?: number;
  codigo?: string;
  mensaje: string;
  esConflicto: boolean;
}

export interface DomainFlushResult {
  enviados: number;
  conflictos: number;
  rechazados: number;
  pendientes: number;
  errores: DomainFlushErrorItem[];
  sincronizadas: DomainFlushSyncedItem[];
}

export interface FlushDomainOptions {
  empresaId?: string;
  domain?: OutboxDomain;
  forceRetryBackoff?: boolean;
  nowMs?: number;
}

interface KVStorage {
  read: () => Promise<DomainOutboxItem[]>;
  get: (key: string) => Promise<DomainOutboxItem | undefined>;
  put: (item: DomainOutboxItem) => Promise<void>;
  remove: (key: string) => Promise<void>;
  write: (cola: DomainOutboxItem[]) => Promise<void>;
}

function sortOutboxOrder(items: DomainOutboxItem[]): DomainOutboxItem[] {
  return items
    .slice()
    .sort((a, b) => a.createdAt - b.createdAt || a.idempotencyKey.localeCompare(b.idempotencyKey));
}

function memoryStorage(): KVStorage {
  const map = new Map<string, DomainOutboxItem>();
  return {
    read: async () => sortOutboxOrder([...map.values()]),
    get: async (key) => {
      const found = map.get(key);
      return found ? { ...found } : undefined;
    },
    put: async (item) => {
      map.set(item.idempotencyKey, { ...item });
    },
    remove: async (key) => {
      map.delete(key);
    },
    write: async (next) => {
      map.clear();
      for (const it of next) {
        map.set(it.idempotencyKey, { ...it });
      }
    },
  };
}

export function createIdbOutboxStorage(): KVStorage {
  const dbPromise = import('idb').then(({ openDB }) =>
    openDB(DB_NAME, 2, {
      upgrade(db) {
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          db.createObjectStore(STORE_NAME);
        }
      },
    }),
  );

  async function migrateLegacyBlobIfPresent() {
    const db = await dbPromise;
    const legacy = (await db.get(STORE_NAME, STORAGE_KEY)) as unknown;
    if (Array.isArray(legacy)) {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      await tx.store.delete(STORAGE_KEY);
      for (const raw of legacy) {
        if (raw && typeof raw === 'object' && 'idempotencyKey' in raw) {
          const item = raw as DomainOutboxItem;
          if (item.idempotencyKey) {
            await tx.store.put(item, item.idempotencyKey);
          }
        }
      }
      await tx.done;
    }
    return db;
  }

  return {
    read: async () => {
      const db = await migrateLegacyBlobIfPresent();
      const allVals = (await db.getAll(STORE_NAME)) as unknown[];
      const valid = allVals.filter(
        (v): v is DomainOutboxItem =>
          Boolean(v && typeof v === 'object' && !Array.isArray(v) && 'idempotencyKey' in v),
      );
      return sortOutboxOrder(valid);
    },
    get: async (key) => {
      const db = await migrateLegacyBlobIfPresent();
      const val = (await db.get(STORE_NAME, key)) as unknown;
      if (val && typeof val === 'object' && !Array.isArray(val) && 'idempotencyKey' in val) {
        return val as DomainOutboxItem;
      }
      return undefined;
    },
    put: async (item) => {
      const db = await migrateLegacyBlobIfPresent();
      await db.put(STORE_NAME, item, item.idempotencyKey);
    },
    remove: async (key) => {
      const db = await migrateLegacyBlobIfPresent();
      await db.delete(STORE_NAME, key);
    },
    write: async (cola) => {
      const db = await dbPromise;
      const tx = db.transaction(STORE_NAME, 'readwrite');
      await tx.store.clear();
      for (const item of cola) {
        await tx.store.put(item, item.idempotencyKey);
      }
      await tx.done;
    },
  };
}

function hasIndexedDB(): boolean {
  try {
    return typeof indexedDB !== 'undefined' && indexedDB !== null;
  } catch {
    return false;
  }
}

let storage: KVStorage = hasIndexedDB() ? createIdbOutboxStorage() : memoryStorage();

/** Permite reinicializar el backend de storage en tests al inyectar fake IndexedDB. */
export function resetDomainOutboxStorageForTests(custom?: KVStorage): void {
  storage = custom ?? (hasIndexedDB() ? createIdbOutboxStorage() : memoryStorage());
  snapshotLoaded = false;
  cachedSnapshot = EMPTY_SNAPSHOT;
}

let clearEpoch = 0;
let storageQueue: Promise<void> = Promise.resolve();
let flushQueue: Promise<void> = Promise.resolve();

// Snapshot reactivo en memoria para useSyncExternalStore.
const EMPTY_SNAPSHOT: DomainOutboxItem[] = [];
let cachedSnapshot: DomainOutboxItem[] = EMPTY_SNAPSHOT;
let snapshotLoaded = false;
const listeners = new Set<() => void>();

function notifyListeners(next: DomainOutboxItem[]): void {
  cachedSnapshot = next.map((item) => ({ ...item }));
  snapshotLoaded = true;
  listeners.forEach((listener) => {
    try {
      listener();
    } catch {
      /* noop */
    }
  });
}

async function writeAndNotify(next: DomainOutboxItem[]): Promise<void> {
  await storage.write(next);
  notifyListeners(next);
}

export function subscribeDomainOutbox(listener: () => void): () => void {
  listeners.add(listener);
  if (!snapshotLoaded) {
    void refreshDomainOutboxSnapshot();
  }
  return () => {
    listeners.delete(listener);
  };
}

export function getDomainOutboxSnapshot(): DomainOutboxItem[] {
  return cachedSnapshot;
}

export async function refreshDomainOutboxSnapshot(): Promise<DomainOutboxItem[]> {
  return withStorageLock(async () => {
    if (snapshotLoaded) return cachedSnapshot;
    const cola = await storage.read();
    const normalized = cola.map(normalizeItem);
    notifyListeners(normalized);
    return cachedSnapshot;
  });
}

function enqueueOn<T>(
  getTail: () => Promise<void>,
  setTail: (next: Promise<void>) => void,
  fn: () => Promise<T>,
): Promise<T> {
  const run = getTail().then(fn, fn);
  setTail(
    run.then(
      () => undefined,
      () => undefined,
    ),
  );
  return run;
}

const WEB_LOCK_STORAGE = 'omni-domain-outbox';
const WEB_LOCK_FLUSH = 'omni-domain-outbox-flush';

function withCrossTabLock<T>(lockName: string, fn: () => Promise<T>): Promise<T> {
  try {
    const navLocks = typeof navigator !== 'undefined' ? navigator.locks : undefined;
    if (navLocks && typeof navLocks.request === 'function') {
      return navLocks.request(lockName, () => fn());
    }
  } catch {
    /* Entorno sin Web Locks API */
  }
  return fn();
}

function withStorageLock<T>(fn: () => Promise<T>): Promise<T> {
  return enqueueOn(
    () => storageQueue,
    (next) => {
      storageQueue = next;
    },
    () => withCrossTabLock(WEB_LOCK_STORAGE, fn),
  );
}

function withFlushLock<T>(fn: () => Promise<T>): Promise<T> {
  return enqueueOn(
    () => flushQueue,
    (next) => {
      flushQueue = next;
    },
    () => withCrossTabLock(WEB_LOCK_FLUSH, fn),
  );
}

function normalizeItem(item: DomainOutboxItem): DomainOutboxItem {
  return {
    ...item,
    method: item.method ?? 'POST',
    empresaId: item.empresaId ?? '',
    estado: item.estado ?? 'PENDIENTE',
    attempts: typeof item.attempts === 'number' ? item.attempts : 0,
  };
}

export function computeOutboxBackoffMs(attempts: number): number {
  const exp = Math.max(0, attempts - 1);
  return Math.min(1000 * 2 ** exp, 60_000);
}

export async function enqueueDomainOutbox(
  input: EnqueueDomainOutboxInput,
): Promise<DomainOutboxItem> {
  return withStorageLock(async () => {
    const key = input.idempotencyKey || newIdempotencyKey();
    const existente = await storage.get(key);
    if (existente) {
      return normalizeItem(existente);
    }
    const entry: DomainOutboxItem = {
      idempotencyKey: key,
      domain: input.domain,
      action: input.action,
      empresaId: input.empresaId ?? getEmpresaId() ?? '',
      endpoint: input.endpoint,
      method: input.method ?? 'POST',
      payload: input.payload,
      createdAt: input.createdAt ?? Date.now(),
      estado: input.estado ?? 'PENDIENTE',
      attempts: 0,
      ...(input.label ? { label: input.label } : {}),
      ...(input.meta ? { meta: input.meta } : {}),
    };
    await storage.put(entry);
    const cola = (await storage.read()).map(normalizeItem);
    notifyListeners(cola);
    return entry;
  });
}

export async function listDomainOutboxItems(filter?: {
  domain?: OutboxDomain;
  empresaId?: string;
}): Promise<DomainOutboxItem[]> {
  return withStorageLock(async () => {
    const cola = (await storage.read()).map(normalizeItem);
    cachedSnapshot = cola.map((item) => ({ ...item }));
    snapshotLoaded = true;
    return cola.filter((item) => {
      if (filter?.domain && item.domain !== filter.domain) return false;
      if (filter?.empresaId !== undefined && !matchesTenant(item, filter.empresaId)) return false;
      return true;
    });
  });
}

export async function listPendingDomainOutbox(filter?: {
  domain?: OutboxDomain;
  empresaId?: string;
}): Promise<DomainOutboxItem[]> {
  const items = await listDomainOutboxItems(filter);
  return items.filter((item) => item.estado === 'PENDIENTE');
}

export async function listOutboxConflicts(empresaId?: string): Promise<DomainOutboxItem[]> {
  const items = await listDomainOutboxItems(empresaId !== undefined ? { empresaId } : undefined);
  return items.filter((item) => item.estado === 'CONFLICTO' || item.estado === 'REQUIERE_REVISION');
}

export async function discardDomainOutboxItem(idempotencyKey: string): Promise<void> {
  return withStorageLock(async () => {
    await storage.remove(idempotencyKey);
    const cola = (await storage.read()).map(normalizeItem);
    notifyListeners(cola);
  });
}

export async function retryDomainOutboxItem(idempotencyKey: string): Promise<void> {
  return withStorageLock(async () => {
    const found = await storage.get(idempotencyKey);
    if (found) {
      const updated: DomainOutboxItem = {
        ...normalizeItem(found),
        estado: 'PENDIENTE',
        nextRetryAt: undefined,
        errorMensaje: undefined,
        errorCodigo: undefined,
        errorStatus: undefined,
        serverRecord: undefined,
      };
      await storage.put(updated);
    }
    const cola = (await storage.read()).map(normalizeItem);
    notifyListeners(cola);
  });
}

export async function clearSyncedDomainOutboxItems(domain?: OutboxDomain): Promise<void> {
  return withStorageLock(async () => {
    const cola = (await storage.read()).map(normalizeItem);
    const next = cola.filter((item) => {
      if (item.estado !== 'SINCRONIZADA') return true;
      if (domain && item.domain !== domain) return true;
      return false;
    });
    await writeAndNotify(next);
  });
}

export async function clearDomainOutbox(domain?: OutboxDomain): Promise<void> {
  clearEpoch += 1;
  return withStorageLock(async () => {
    clearEpoch += 1;
    if (!domain) {
      await writeAndNotify([]);
      return;
    }
    const cola = (await storage.read()).map(normalizeItem);
    await writeAndNotify(cola.filter((item) => item.domain !== domain));
  });
}

function statusDe(err: unknown): number | undefined {
  if (err && typeof err === 'object' && 'status' in err) {
    const s = (err as { status?: unknown }).status;
    if (typeof s === 'number') return s;
  }
  return undefined;
}

/**
 * Determina si un fallo corresponde a falta de red / timeout / error transitorio 5xx
 * (candidato a encolarse en outbox) en lugar de un rechazo 4xx o error de validación local.
 */
export function isTransientOfflineError(err: unknown): boolean {
  const status = statusDe(err);
  if (status !== undefined) {
    return status >= 500;
  }
  if (err instanceof TypeError) return true;
  if (typeof DOMException !== 'undefined' && err instanceof DOMException && err.name === 'AbortError') {
    return true;
  }
  if (typeof navigator !== 'undefined' && navigator.onLine === false) {
    return true;
  }
  if (err instanceof Error) {
    return /failed to fetch|network\s?error|err_network|load failed|fetch failed|econnrefused|offline/i.test(
      err.message,
    );
  }
  return false;
}

function detalleError(err: unknown): {
  mensaje: string;
  codigo?: string;
  serverRecord?: Record<string, unknown>;
} {
  if (!(err instanceof Error)) return { mensaje: String(err) };
  try {
    const parsed: unknown = JSON.parse(err.message);
    if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
      const obj = parsed as Record<string, unknown>;
      const codigo = typeof obj.codigo === 'string' ? obj.codigo : undefined;
      const serverRecord =
        obj.registro_servidor && typeof obj.registro_servidor === 'object' && !Array.isArray(obj.registro_servidor)
          ? (obj.registro_servidor as Record<string, unknown>)
          : undefined;
      const msg =
        (typeof obj.error === 'string' && obj.error) ||
        (typeof obj.detail === 'string' && obj.detail) ||
        Object.values(obj)
          .flat()
          .find((v) => typeof v === 'string') ||
        err.message;
      return { mensaje: String(msg), codigo, serverRecord };
    }
  } catch {
    /* Error no-JSON */
  }
  return { mensaje: err.message };
}

function extraerSyncMeta(
  actualMeta: Record<string, unknown> | undefined,
  resp: unknown,
): Record<string, unknown> | undefined {
  if (!resp || typeof resp !== 'object') return actualMeta;
  const obj = resp as Record<string, unknown>;
  const idNotaVenta = typeof obj.id_nota_venta === 'string' ? obj.id_nota_venta : undefined;
  const numeroNota =
    typeof obj.numero_nota === 'string'
      ? obj.numero_nota
      : typeof obj.numero_nota_venta === 'string'
        ? obj.numero_nota_venta
        : undefined;
  const alertaStockNegativo = obj.alerta_stock_negativo === true;
  const next: Record<string, unknown> = { ...(actualMeta ?? {}) };
  if (idNotaVenta) next.idNotaVenta = idNotaVenta;
  if (numeroNota) next.numeroNota = numeroNota;
  if (alertaStockNegativo) next.alertaStockNegativo = true;
  if (typeof obj.abono_id === 'string' || typeof obj.id === 'number') {
    next.abonoId = obj.abono_id ?? obj.id;
  }
  if (typeof obj.despacho_estado === 'string') next.despachoEstado = obj.despacho_estado;
  return Object.keys(next).length > 0 ? next : actualMeta;
}

async function aplicarTransicionItem(
  idempotencyKey: string,
  epochInicial: number,
  transform: (item: DomainOutboxItem) => DomainOutboxItem,
): Promise<{ abortado: boolean; aplicado: boolean }> {
  return withStorageLock(async () => {
    if (clearEpoch !== epochInicial) {
      return { abortado: true, aplicado: false };
    }
    const found = await storage.get(idempotencyKey);
    if (!found) {
      return { abortado: false, aplicado: false };
    }
    await storage.put(transform(normalizeItem(found)));
    const siguienteCola = (await storage.read()).map(normalizeItem);
    notifyListeners(siguienteCola);
    return { abortado: false, aplicado: true };
  });
}

function matchesTenant(item: DomainOutboxItem, activeEmpresaId: string): boolean {
  if (!item.empresaId) return !activeEmpresaId;
  return Boolean(activeEmpresaId) && item.empresaId === activeEmpresaId;
}

/**
 * Reenvía las mutaciones pendientes del tenant activo en orden FIFO.
 * - Aislamiento estricto por `empresaId`: nunca envía operaciones de otra empresa.
 * - Errores `409` pasan a `CONFLICTO` (sin reintentar en bucle).
 * - Errores `422` / otros `4xx` pasan a `REQUIERE_REVISION` (sin reintentar en bucle).
 * - Errores de red / `5xx` incrementan `attempts`, fijan `nextRetryAt` con backoff
 *   exponencial y detienen la corrida actual preservando el orden FIFO.
 */
export async function flushDomainOutbox(
  poster: DomainOutboxPoster,
  options: FlushDomainOptions = {},
): Promise<DomainFlushResult> {
  const epochInicial = clearEpoch;
  const activeEmpresaId = options.empresaId ?? getEmpresaId() ?? '';

  return withFlushLock(async () => {
    const sincronizadas: DomainFlushSyncedItem[] = [];
    const resultado: DomainFlushResult = {
      enviados: 0,
      conflictos: 0,
      rechazados: 0,
      pendientes: 0,
      errores: [],
      sincronizadas,
    };
    const intentadas = new Set<string>();

    while (true) {
      const nowMs = options.nowMs ?? Date.now();
      const paso = await withStorageLock(async () => {
        if (clearEpoch !== epochInicial) {
          return { abortado: true as const, item: null };
        }
        const cola = (await storage.read()).map(normalizeItem);
        const item =
          cola.find((entry) => {
            if (entry.estado !== 'PENDIENTE') return false;
            if (intentadas.has(entry.idempotencyKey)) return false;
            if (options.domain && entry.domain !== options.domain) return false;
            if (!matchesTenant(entry, activeEmpresaId)) return false;
            if (!options.forceRetryBackoff && entry.nextRetryAt && nowMs < entry.nextRetryAt) {
              return false;
            }
            return true;
          }) ?? null;
        return { abortado: false as const, item };
      });

      if (paso.abortado) {
        resultado.pendientes = 0;
        return resultado;
      }
      if (!paso.item) {
        break;
      }

      const item = paso.item;
      intentadas.add(item.idempotencyKey);

      try {
        const resp = await poster(item.endpoint, item.payload, item.idempotencyKey);
        const syncedAt = options.nowMs ?? Date.now();
        const tx = await aplicarTransicionItem(item.idempotencyKey, epochInicial, (actual) => ({
          ...actual,
          estado: 'SINCRONIZADA',
          syncedAt,
          lastAttemptAt: syncedAt,
          nextRetryAt: undefined,
          meta: extraerSyncMeta(actual.meta, resp),
          errorMensaje: undefined,
          errorCodigo: undefined,
          errorStatus: undefined,
          serverRecord: undefined,
        }));
        if (tx.abortado) {
          resultado.pendientes = 0;
          return resultado;
        }
        if (tx.aplicado) {
          resultado.enviados += 1;
          sincronizadas.push({
            idempotencyKey: item.idempotencyKey,
            domain: item.domain,
            action: item.action,
            response: resp,
          });
        }
      } catch (err) {
        const status = statusDe(err);
        const { mensaje, codigo, serverRecord } = detalleError(err);

        if (status === 409) {
          const tx = await aplicarTransicionItem(item.idempotencyKey, epochInicial, (actual) => ({
            ...actual,
            estado: 'CONFLICTO',
            attempts: actual.attempts + 1,
            lastAttemptAt: options.nowMs ?? Date.now(),
            nextRetryAt: undefined,
            errorMensaje: mensaje,
            errorCodigo: codigo ?? 'CONFLICTO',
            errorStatus: status,
            ...(serverRecord ? { serverRecord } : {}),
          }));
          if (tx.abortado) {
            resultado.pendientes = 0;
            return resultado;
          }
          if (tx.aplicado) {
            resultado.conflictos += 1;
            resultado.errores.push({
              idempotencyKey: item.idempotencyKey,
              domain: item.domain,
              status,
              codigo: codigo ?? 'CONFLICTO',
              mensaje,
              esConflicto: true,
            });
          }
          continue;
        }

        if (status !== undefined && status >= 400 && status < 500) {
          const tx = await aplicarTransicionItem(item.idempotencyKey, epochInicial, (actual) => ({
            ...actual,
            estado: 'REQUIERE_REVISION',
            attempts: actual.attempts + 1,
            lastAttemptAt: options.nowMs ?? Date.now(),
            nextRetryAt: undefined,
            errorMensaje: mensaje,
            errorCodigo: codigo,
            errorStatus: status,
            ...(serverRecord ? { serverRecord } : {}),
          }));
          if (tx.abortado) {
            resultado.pendientes = 0;
            return resultado;
          }
          if (tx.aplicado) {
            resultado.rechazados += 1;
            resultado.errores.push({
              idempotencyKey: item.idempotencyKey,
              domain: item.domain,
              status,
              codigo,
              mensaje,
              esConflicto: false,
            });
          }
          continue;
        }

        // Error transitorio (red o 5xx): registrar intento + backoff exponencial y detener FIFO.
        const attemptTs = options.nowMs ?? Date.now();
        const tx = await aplicarTransicionItem(item.idempotencyKey, epochInicial, (actual) => {
          const attempts = actual.attempts + 1;
          return {
            ...actual,
            attempts,
            lastAttemptAt: attemptTs,
            nextRetryAt: attemptTs + computeOutboxBackoffMs(attempts),
            errorMensaje: mensaje,
            errorCodigo: codigo,
            errorStatus: status,
          };
        });
        if (tx.abortado) {
          resultado.pendientes = 0;
          return resultado;
        }
        resultado.errores.push({
          idempotencyKey: item.idempotencyKey,
          domain: item.domain,
          status,
          codigo,
          mensaje,
          esConflicto: false,
        });
        break;
      }
    }

    resultado.pendientes = await withStorageLock(async () => {
      if (clearEpoch !== epochInicial) return 0;
      const colaFinal = (await storage.read()).map(normalizeItem);
      return colaFinal.filter(
        (entry) =>
          entry.estado === 'PENDIENTE' &&
          (!options.domain || entry.domain === options.domain) &&
          matchesTenant(entry, activeEmpresaId),
      ).length;
    });
    return resultado;
  });
}

/**
 * Hook reactivo para observar el outbox unificado (opcionalmente filtrado por dominio y empresa).
 */
export function useDomainOutbox(filter?: { domain?: OutboxDomain; empresaId?: string }) {
  const allItems = useSyncExternalStore(
    subscribeDomainOutbox,
    getDomainOutboxSnapshot,
    () => EMPTY_SNAPSHOT,
  );

  useEffect(() => {
    void refreshDomainOutboxSnapshot();
  }, []);

  const items = useMemo(() => {
    return allItems.filter((item) => {
      if (filter?.domain && item.domain !== filter.domain) return false;
      if (filter?.empresaId !== undefined && !matchesTenant(item, filter.empresaId)) return false;
      return true;
    });
  }, [allItems, filter?.domain, filter?.empresaId]);

  const pending = useMemo(() => items.filter((i) => i.estado === 'PENDIENTE'), [items]);
  const conflicts = useMemo(
    () => items.filter((i) => i.estado === 'CONFLICTO' || i.estado === 'REQUIERE_REVISION'),
    [items],
  );
  const synced = useMemo(() => items.filter((i) => i.estado === 'SINCRONIZADA'), [items]);

  return {
    items,
    pending,
    conflicts,
    synced,
    pendingCount: pending.length,
    conflictCount: conflicts.length,
    syncedCount: synced.length,
  };
}
