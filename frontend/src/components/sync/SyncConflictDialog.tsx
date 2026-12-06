/**
 * Diálogo global de resolución de conflictos offline (CTF-008 Nivel 2 + Plan 11 Ola 4).
 *
 * Muestra:
 *   1. Conflictos de concurrencia optimista (`409 CONFLICTO_VERSION`) con comparación
 *      campo por campo entre local y servidor.
 *   2. Operaciones del outbox unificado (`domainOutbox`) con conflicto (`409`) o rechazo
 *      de negocio (`422` / `4xx`), permitiendo Reintentar o Descartar.
 */
import {
  Alert,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import ReplayIcon from '@mui/icons-material/Replay';
import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutline';
import DeleteOutlineIcon from '@mui/icons-material/DeleteOutline';
import type { SyncConflictItem } from '../../lib/syncConflictQueue';
import type { DomainOutboxItem, OutboxDomain } from '../../lib/domainOutbox';

interface Props {
  open: boolean;
  conflicts: SyncConflictItem[];
  outboxConflicts?: DomainOutboxItem[];
  retryingKey?: string | null;
  errorMessage?: string | null;
  onClose: () => void;
  onRetryWithServerCursor: (item: SyncConflictItem) => void;
  onAcceptServerVersion: (conflictKey: string) => void;
  onRetryOutboxItem?: (idempotencyKey: string) => void;
  onDiscardOutboxItem?: (idempotencyKey: string) => void;
}

const DOMAIN_LABELS = new Map<OutboxDomain, string>([
  ['pos', 'POS'],
  ['cxc', 'CxC / Cobranza'],
  ['conductor', 'Portal Conductor'],
  ['inventario', 'Inventario'],
]);

function formatValue(val: unknown): string {
  if (val === null || val === undefined || val === '') return '—';
  if (typeof val === 'boolean') return val ? 'Sí' : 'No';
  return String(val);
}

export default function SyncConflictDialog({
  open,
  conflicts,
  outboxConflicts = [],
  retryingKey = null,
  errorMessage = null,
  onClose,
  onRetryWithServerCursor,
  onAcceptServerVersion,
  onRetryOutboxItem,
  onDiscardOutboxItem,
}: Props) {
  const totalConflicts = conflicts.length + outboxConflicts.length;

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>Conflictos de sincronización offline</DialogTitle>
      <DialogContent data-testid="sync-conflict-dialog">
        <Stack spacing={2} sx={{ mt: 0.5 }}>
          {errorMessage && (
            <Alert severity="error" data-testid="sync-conflict-error">
              {errorMessage}
            </Alert>
          )}

          {totalConflicts === 0 ? (
            <Typography color="text.secondary" data-testid="sync-conflict-empty">
              No hay conflictos pendientes por resolver.
            </Typography>
          ) : (
            <>
              {conflicts.map((item, idx) => {
                const serverEntries = new Map<string, unknown>(Object.entries(item.serverRecord));
                const localChanges = Object.entries(item.mutation.cambios);
                const isRetrying = retryingKey === item.conflictKey;

                return (
                  <Box key={item.conflictKey} data-testid={`sync-conflict-item-${item.conflictKey}`}>
                    {idx > 0 && <Divider sx={{ mb: 2 }} />}
                    <Alert severity="warning" sx={{ mb: 1.5 }}>
                      <Stack
                        direction={{ xs: 'column', sm: 'row' }}
                        justifyContent="space-between"
                        alignItems={{ sm: 'center' }}
                        spacing={1}
                      >
                        <Box>
                          <Typography variant="subtitle2">
                            {item.mutation.entity} · {item.mutation.id}
                          </Typography>
                          <Typography variant="body2">{item.message}</Typography>
                        </Box>
                        <Chip size="small" color="warning" label="CONFLICTO_VERSION (409)" />
                      </Stack>
                    </Alert>

                    <Table size="small" aria-label={`Comparación conflicto ${item.conflictKey}`}>
                      <TableHead>
                        <TableRow>
                          <TableCell>Campo</TableCell>
                          <TableCell>Tu versión local</TableCell>
                          <TableCell>Versión del servidor</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {localChanges.map(([campo, valorLocal]) => (
                          <TableRow key={campo}>
                            <TableCell sx={{ fontWeight: 'bold' }}>{campo}</TableCell>
                            <TableCell data-testid={`conflict-local-${campo}`}>
                              {formatValue(valorLocal)}
                            </TableCell>
                            <TableCell data-testid={`conflict-server-${campo}`}>
                              {formatValue(serverEntries.get(campo))}
                            </TableCell>
                          </TableRow>
                        ))}
                        <TableRow>
                          <TableCell sx={{ fontWeight: 'bold' }}>fecha_actualizacion</TableCell>
                          <TableCell>{item.mutation.expected_fecha_actualizacion}</TableCell>
                          <TableCell>{item.serverRecord.fecha_actualizacion}</TableCell>
                        </TableRow>
                      </TableBody>
                    </Table>

                    <Stack direction="row" spacing={1} justifyContent="flex-end" sx={{ mt: 1.5 }}>
                      <Button
                        size="small"
                        variant="outlined"
                        startIcon={<CheckCircleOutlineIcon />}
                        disabled={isRetrying}
                        onClick={() => onAcceptServerVersion(item.conflictKey)}
                        data-testid={`sync-conflict-discard-${item.conflictKey}`}
                      >
                        Aceptar servidor / Descartar
                      </Button>
                      <Button
                        size="small"
                        variant="contained"
                        startIcon={<ReplayIcon />}
                        disabled={isRetrying}
                        onClick={() => onRetryWithServerCursor(item)}
                        data-testid={`sync-conflict-retry-${item.conflictKey}`}
                      >
                        {isRetrying ? 'Reintentando…' : 'Reintentar con versión actual'}
                      </Button>
                    </Stack>
                  </Box>
                );
              })}

              {outboxConflicts.map((item, idx) => {
                const isRetrying = retryingKey === item.idempotencyKey;
                const domainLabel = DOMAIN_LABELS.get(item.domain) ?? item.domain;
                const statusChip =
                  item.estado === 'CONFLICTO'
                    ? `CONFLICTO (${item.errorStatus ?? 409})`
                    : `REQUIERE_REVISION (${item.errorStatus ?? 422})`;

                return (
                  <Box key={item.idempotencyKey} data-testid={`outbox-conflict-item-${item.idempotencyKey}`}>
                    {(conflicts.length > 0 || idx > 0) && <Divider sx={{ mb: 2 }} />}
                    <Alert severity={item.estado === 'CONFLICTO' ? 'warning' : 'error'}>
                      <Stack
                        direction={{ xs: 'column', sm: 'row' }}
                        justifyContent="space-between"
                        alignItems={{ sm: 'center' }}
                        spacing={1}
                      >
                        <Box>
                          <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.5 }}>
                            <Chip size="small" label={domainLabel} variant="outlined" />
                            <Typography variant="subtitle2">
                              {item.label || `${item.action} · ${item.endpoint}`}
                            </Typography>
                          </Stack>
                          <Typography variant="body2">
                            {item.errorMensaje || 'La operación fue rechazada al sincronizar.'}
                          </Typography>
                        </Box>
                        <Chip
                          size="small"
                          color={item.estado === 'CONFLICTO' ? 'warning' : 'error'}
                          label={statusChip}
                        />
                      </Stack>
                    </Alert>

                    <Stack direction="row" spacing={1} justifyContent="flex-end" sx={{ mt: 1.5 }}>
                      {onDiscardOutboxItem && (
                        <Button
                          size="small"
                          variant="outlined"
                          color="error"
                          startIcon={<DeleteOutlineIcon />}
                          disabled={isRetrying}
                          onClick={() => onDiscardOutboxItem(item.idempotencyKey)}
                          data-testid={`outbox-conflict-discard-${item.idempotencyKey}`}
                        >
                          Descartar
                        </Button>
                      )}
                      {onRetryOutboxItem && (
                        <Button
                          size="small"
                          variant="contained"
                          startIcon={<ReplayIcon />}
                          disabled={isRetrying}
                          onClick={() => onRetryOutboxItem(item.idempotencyKey)}
                          data-testid={`outbox-conflict-retry-${item.idempotencyKey}`}
                        >
                          {isRetrying ? 'Reintentando…' : 'Reintentar'}
                        </Button>
                      )}
                    </Stack>
                  </Box>
                );
              })}
            </>
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} data-testid="sync-conflict-close">
          Cerrar
        </Button>
      </DialogActions>
    </Dialog>
  );
}
