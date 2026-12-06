/**
 * Cola persistente de conflictos de concurrencia optimista (`409 CONFLICTO_VERSION`) — CTF-008 Nivel 2.
 */
import { useMemo, useSyncExternalStore } from 'react';
import {
  pushOptimisticUpdate,
  type SyncConflictPayload,
  type SyncMutationPayload,
  type SyncPushResult,
} from '../services/syncService';
import { getEmpresaId } from '../utils/empresa';

export const SYNC_CONFLICTS_STORAGE_KEY = 'omni_sync_conflicts_v1';

export interface SyncConflictItem {
  conflictKey: string;
  empresaId?: string;
  mutation: SyncMutationPayload;
  serverRecord: SyncConflictPayload['registro_servidor'];
  message: string;
  detectedAt: string;
}

const EMPTY_CONFLICTS: SyncConflictItem[] = [];
let cachedConflicts: SyncConflictItem[] = EMPTY_CONFLICTS;
let conflictsInitialized = false;
const conflictListeners = new Set<() => void>();

function readConflictsFromStorage(): SyncConflictItem[] {
  if (typeof window === 'undefined' || !window.localStorage) return [];
  try {
    const raw = window.localStorage.getItem(SYNC_CONFLICTS_STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as SyncConflictItem[]) : [];
  } catch {
    return [];
  }
}

function notifyConflicts(items: SyncConflictItem[]): void {
  cachedConflicts = items.slice();
  conflictsInitialized = true;
  conflictListeners.forEach((listener) => {
    try {
      listener();
    } catch {
      /* noop */
    }
  });
}

export function subscribeSyncConflicts(listener: () => void): () => void {
  conflictListeners.add(listener);
  return () => {
    conflictListeners.delete(listener);
  };
}

export function getSyncConflictsSnapshot(): SyncConflictItem[] {
  if (!conflictsInitialized) {
    cachedConflicts = readConflictsFromStorage();
    conflictsInitialized = true;
  }
  return cachedConflicts;
}

function matchesConflictTenant(item: SyncConflictItem, empresaId?: string): boolean {
  if (empresaId === undefined) return true;
  if (!item.empresaId) return !empresaId;
  return Boolean(empresaId) && item.empresaId === empresaId;
}

export function useSyncConflicts(empresaId?: string): SyncConflictItem[] {
  const all = useSyncExternalStore(
    subscribeSyncConflicts,
    getSyncConflictsSnapshot,
    () => EMPTY_CONFLICTS,
  );
  return useMemo(() => {
    if (empresaId === undefined) return all;
    return all.filter((item) => matchesConflictTenant(item, empresaId));
  }, [all, empresaId]);
}

function buildKey(entity: string, id: string, empresaId?: string): string {
  return empresaId ? `${empresaId}:${entity}:${id}` : `${entity}:${id}`;
}

export function listSyncConflicts(empresaId?: string): SyncConflictItem[] {
  const items = readConflictsFromStorage();
  cachedConflicts = items;
  conflictsInitialized = true;
  if (empresaId === undefined) return items;
  return items.filter((item) => matchesConflictTenant(item, empresaId));
}

function saveConflicts(items: SyncConflictItem[]): void {
  if (typeof window !== 'undefined' && window.localStorage) {
    try {
      window.localStorage.setItem(SYNC_CONFLICTS_STORAGE_KEY, JSON.stringify(items));
    } catch {
      /* localStorage lleno o bloqueado */
    }
  }
  notifyConflicts(items);
}

export function enqueueSyncConflict(
  mutation: SyncMutationPayload,
  conflicto: SyncConflictPayload,
  empresaIdOverride?: string,
): SyncConflictItem {
  const empresaId = empresaIdOverride ?? getEmpresaId() ?? '';
  const conflictKey = buildKey(mutation.entity, mutation.id, empresaId);
  const item: SyncConflictItem = {
    conflictKey,
    empresaId,
    mutation,
    serverRecord: conflicto.registro_servidor,
    message: conflicto.error || 'El registro fue modificado en el servidor.',
    detectedAt: new Date().toISOString(),
  };
  const next = listSyncConflicts().filter((c) => c.conflictKey !== conflictKey);
  next.push(item);
  saveConflicts(next);
  return item;
}

export function removeSyncConflict(conflictKey: string): void {
  const next = listSyncConflicts().filter((c) => c.conflictKey !== conflictKey);
  saveConflicts(next);
}

export function clearSyncConflicts(): void {
  if (typeof window !== 'undefined' && window.localStorage) {
    try {
      window.localStorage.removeItem(SYNC_CONFLICTS_STORAGE_KEY);
    } catch {
      /* noop */
    }
  }
  notifyConflicts([]);
}

/**
 * Reintenta un conflicto enviando los mismos `cambios` locales con el nuevo
 * cursor `serverRecord.fecha_actualizacion`. Si tiene éxito lo retira de la cola;
 * si vuelve a responder 409 actualiza la copia `serverRecord` en cola.
 */
export async function retrySyncConflictWithServerCursor(
  item: SyncConflictItem,
  idempotencyKey?: string,
): Promise<SyncPushResult> {
  const updatedPayload: SyncMutationPayload = {
    ...item.mutation,
    expected_fecha_actualizacion: item.serverRecord.fecha_actualizacion,
  };
  const result = await pushOptimisticUpdate(updatedPayload, idempotencyKey);
  if (result.ok) {
    removeSyncConflict(item.conflictKey);
  } else {
    enqueueSyncConflict(updatedPayload, result.conflicto, item.empresaId ?? '');
  }
  return result;
}
