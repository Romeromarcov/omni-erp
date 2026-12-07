import { useCallback, useEffect, useRef, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { useAuth } from '../contexts/AuthContext';
import { useEmpresaActiva } from './useEmpresaActiva';
import { useOnlineStatus } from './useOnlineStatus';
import { post } from '../services/api';
import { pullAllDeltas, type SyncEntity } from '../services/syncService';
import {
  discardDomainOutboxItem,
  flushDomainOutbox,
  retryDomainOutboxItem,
  useDomainOutbox,
  type DomainFlushResult,
  type DomainOutboxItem,
} from '../lib/domainOutbox';
import {
  removeSyncConflict,
  retrySyncConflictWithServerCursor,
  useSyncConflicts,
  type SyncConflictItem,
} from '../lib/syncConflictQueue';
import {
  getSyncCursor,
  setSyncCursor,
  upsertSyncedCatalogRecords,
} from '../lib/syncCatalogStore';
import { IDEMPOTENCY_HEADER, newIdempotencyKey } from '../lib/idempotency';
import { mensajeDeError } from '../utils/api';

export const CATALOG_SYNC_ENTITIES: SyncEntity[] = [
  'productos',
  'categorias_producto',
  'unidades_medida',
  'clientes',
  'variantes_producto',
];

export interface GlobalSyncState {
  online: boolean;
  isOfflineSession: boolean;
  syncing: boolean;
  pendingCount: number;
  conflictCount: number;
  optimisticConflicts: SyncConflictItem[];
  outboxConflicts: DomainOutboxItem[];
  lastFlushResult: DomainFlushResult | null;
  lastSyncedAt: number | null;
  dialogOpen: boolean;
  retryingKey: string | null;
  dialogError: string | null;
  openDialog: () => void;
  closeDialog: () => void;
  syncNow: () => Promise<DomainFlushResult | null>;
  handleRetryOptimistic: (item: SyncConflictItem) => Promise<void>;
  handleAcceptServer: (conflictKey: string) => void;
  handleRetryOutbox: (idempotencyKey: string) => Promise<void>;
  handleDiscardOutbox: (idempotencyKey: string) => Promise<void>;
}

/**
 * Orquestador global de sincronización offline-first para `AppLayout` (Plan 11 — Ola 4).
 *
 * Responsabilidades:
 *  - Vaciar automáticamente `domainOutbox` (POS, CxC, Conductor, Inventario) al arrancar
 *    autenticado online y al recuperarse la red (`window` `online`).
 *  - Ejecutar `pullAllDeltas` incremental sobre `syncCatalogStore` por empresa activa.
 *  - Exponer conflictos persistentes (`409` / `422`) para `SyncConflictDialog` y control manual.
 */
export function useGlobalSync(): GlobalSyncState {
  const { user, token, isOfflineSession } = useAuth();
  const online = useOnlineStatus();
  const { empresaId, isModuloActivo } = useEmpresaActiva();
  const queryClient = useQueryClient();

  const optimisticConflicts = useSyncConflicts(empresaId);
  const { pendingCount, conflicts: outboxConflicts, conflictCount: outboxConflictCount } =
    useDomainOutbox({ empresaId });

  const [syncing, setSyncing] = useState(false);
  const [lastFlushResult, setLastFlushResult] = useState<DomainFlushResult | null>(null);
  const [lastSyncedAt, setLastSyncedAt] = useState<number | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [retryingKey, setRetryingKey] = useState<string | null>(null);
  const [dialogError, setDialogError] = useState<string | null>(null);

  const inFlightRef = useRef(false);
  const prevReadyKeyRef = useRef<string>('');

  const conflictCount = optimisticConflicts.length + outboxConflictCount;
  const canSyncOnline = Boolean(online && token && user && empresaId);
  const ventasActivo = isModuloActivo('ventas');

  const syncNow = useCallback(async (): Promise<DomainFlushResult | null> => {
    if (!online || !token || !user || !empresaId || inFlightRef.current) {
      return null;
    }
    inFlightRef.current = true;
    setSyncing(true);
    try {
      const flushRes = await flushDomainOutbox(
        (endpoint, payload, idempotencyKey) =>
          post(endpoint, payload, {
            headers: { [IDEMPOTENCY_HEADER]: idempotencyKey },
          }),
        { empresaId },
      );
      setLastFlushResult(flushRes);

      if (flushRes.enviados > 0) {
        void queryClient.invalidateQueries();
      }

      if (ventasActivo) {
        await Promise.allSettled(
          CATALOG_SYNC_ENTITIES.map(async (entity) => {
            const desde = getSyncCursor(empresaId, entity);
            const pulled = await pullAllDeltas(entity, { desde });
            if (pulled.records.length > 0) {
              upsertSyncedCatalogRecords(empresaId, entity, pulled.records);
            }
            if (pulled.serverTime) {
              setSyncCursor(empresaId, entity, pulled.serverTime);
            }
          }),
        );
      }

      setLastSyncedAt(Date.now());
      return flushRes;
    } finally {
      inFlightRef.current = false;
      setSyncing(false);
    }
  }, [empresaId, online, queryClient, token, user, ventasActivo]);

  useEffect(() => {
    const readyKey = canSyncOnline ? `${String(user?.id)}:${empresaId}:${ventasActivo ? '1' : '0'}` : '';
    if (!readyKey) {
      prevReadyKeyRef.current = '';
      return;
    }
    if (prevReadyKeyRef.current !== readyKey) {
      prevReadyKeyRef.current = readyKey;
      void syncNow();
    }
  }, [canSyncOnline, empresaId, syncNow, user?.id, ventasActivo]);

  useEffect(() => {
    if (typeof window === 'undefined') return;
    const onOnline = () => {
      void syncNow();
    };
    window.addEventListener('online', onOnline);
    return () => window.removeEventListener('online', onOnline);
  }, [syncNow]);

  const handleRetryOptimistic = useCallback(async (item: SyncConflictItem) => {
    setRetryingKey(item.conflictKey);
    setDialogError(null);
    try {
      await retrySyncConflictWithServerCursor(item, newIdempotencyKey());
    } catch (err) {
      setDialogError(mensajeDeError(err, 'No se pudo reintentar la sincronización.'));
    } finally {
      setRetryingKey(null);
    }
  }, []);

  const handleAcceptServer = useCallback((conflictKey: string) => {
    setDialogError(null);
    removeSyncConflict(conflictKey);
  }, []);

  const handleRetryOutbox = useCallback(
    async (idempotencyKey: string) => {
      setRetryingKey(idempotencyKey);
      setDialogError(null);
      try {
        await retryDomainOutboxItem(idempotencyKey);
        await syncNow();
      } catch (err) {
        setDialogError(mensajeDeError(err, 'No se pudo reintentar la operación en cola.'));
      } finally {
        setRetryingKey(null);
      }
    },
    [syncNow],
  );

  const handleDiscardOutbox = useCallback(async (idempotencyKey: string) => {
    setDialogError(null);
    await discardDomainOutboxItem(idempotencyKey);
  }, []);

  return {
    online,
    isOfflineSession: Boolean(isOfflineSession),
    syncing,
    pendingCount,
    conflictCount,
    optimisticConflicts,
    outboxConflicts,
    lastFlushResult,
    lastSyncedAt,
    dialogOpen,
    retryingKey,
    dialogError,
    openDialog: () => {
      setDialogError(null);
      setDialogOpen(true);
    },
    closeDialog: () => setDialogOpen(false),
    syncNow,
    handleRetryOptimistic,
    handleAcceptServer,
    handleRetryOutbox,
    handleDiscardOutbox,
  };
}
