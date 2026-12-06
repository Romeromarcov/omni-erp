import { useEffect, useRef, useState } from 'react';
import { Alert, Button, Chip, Collapse } from '@mui/material';
import CloudOffIcon from '@mui/icons-material/CloudOff';
import CloudDoneIcon from '@mui/icons-material/CloudDone';
import { useMutationState } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { useOnlineStatus } from '../../hooks/useOnlineStatus';
import { useDomainOutbox } from '../../lib/domainOutbox';
import { useSyncConflicts } from '../../lib/syncConflictQueue';
import { getEmpresaId } from '../../utils/empresa';

/** Tiempo que el aviso "conexión restablecida" permanece visible (ms). */
export const RESTORED_BANNER_MS = 4000;

interface OfflineBannerProps {
  onOpenConflicts?: () => void;
}

/**
 * Banner global de estado de conexión (offline Nivel 1, ADR-001 + Plan 11 Ola 4):
 *  - Sin red: banner warning con badge "datos sin actualizar" y contador total de
 *    mutaciones pendientes (TanStack Query + outbox unificado en IndexedDB).
 *  - Al volver la red: aviso breve de sincronización y desaparece.
 *  - Con conflictos persistentes (`409`/`422`): alerta visible para abrir el diálogo global.
 */
export default function OfflineBanner({ onOpenConflicts }: OfflineBannerProps = {}) {
  const { t } = useTranslation();
  const isOnline = useOnlineStatus();
  const empresaId = getEmpresaId() || '';
  const { pendingCount: outboxPendingCount, conflictCount: outboxConflictCount } = useDomainOutbox({
    empresaId,
  });
  const optimisticConflicts = useSyncConflicts(empresaId);
  const totalConflicts = optimisticConflicts.length + outboxConflictCount;

  // Mutaciones pausadas por falta de red (networkMode 'online' → isPaused).
  const pausedCount = useMutationState({
    filters: { status: 'pending' },
    select: (mutation) => mutation.state.isPaused,
  }).filter(Boolean).length;
  const totalPending = pausedCount + outboxPendingCount;

  // Mostrar brevemente "conexión restablecida" tras una caída.
  const [showRestored, setShowRestored] = useState(false);
  const wasOffline = useRef(false);
  useEffect(() => {
    if (!isOnline) {
      wasOffline.current = true;
      setShowRestored(false);
      return;
    }
    if (wasOffline.current) {
      wasOffline.current = false;
      setShowRestored(true);
      const timer = setTimeout(() => setShowRestored(false), RESTORED_BANNER_MS);
      return () => clearTimeout(timer);
    }
  }, [isOnline]);

  return (
    <>
      <Collapse in={!isOnline} unmountOnExit>
        <Alert
          severity="warning"
          icon={<CloudOffIcon fontSize="inherit" />}
          sx={{ borderRadius: 0 }}
          action={<Chip size="small" color="warning" variant="outlined" label={t('offline.stale')} />}
        >
          {t('offline.banner')}
          {totalPending > 0 && ` — ${t('offline.pending', { count: totalPending })}`}
        </Alert>
      </Collapse>
      <Collapse in={isOnline && showRestored} unmountOnExit>
        <Alert severity="success" icon={<CloudDoneIcon fontSize="inherit" />} sx={{ borderRadius: 0 }}>
          {t('offline.restored')}
        </Alert>
      </Collapse>
      <Collapse in={totalConflicts > 0} unmountOnExit>
        <Alert
          severity="error"
          data-testid="offline-banner-conflicts"
          sx={{ borderRadius: 0 }}
          action={
            onOpenConflicts ? (
              <Button color="inherit" size="small" onClick={onOpenConflicts}>
                {t('offline.resolveConflicts', 'Resolver conflictos')}
              </Button>
            ) : undefined
          }
        >
          {t('offline.conflictsDetected', {
            count: totalConflicts,
            defaultValue:
              totalConflicts === 1
                ? '1 operación offline requiere revisión o resolución de conflicto.'
                : '{{count}} operaciones offline requieren revisión o resolución de conflictos.',
          })}
        </Alert>
      </Collapse>
    </>
  );
}
