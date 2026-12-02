import { useContext, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import { notaDebitoFiscalService, type EmitirNotaDebitoResponse } from '../../../services/ventas';
import type { NotaDebitoFiscal } from '../../../types/ventas';
import { ventasKeys } from '../../../lib/queryKeys';
import { FeedbackContext } from '../../../contexts/feedbackTypes';
import { formatoDecimal } from '../../../lib/decimal';
import { mensajeDeError } from '../../../utils/api';
import { AmbitoChip, PageContainer, PageHeader, SectionTitle, StatusChip } from '../../../components/ui';

export default function NotaDebitoFiscalDetailPage() {
  const { id = '' } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const feedback = useContext(FeedbackContext);

  const [confirmEmitir, setConfirmEmitir] = useState(false);
  const [confirmEliminar, setConfirmEliminar] = useState(false);
  const [emisionResultado, setEmisionResultado] = useState<EmitirNotaDebitoResponse | null>(null);
  const [actionError, setActionError] = useState('');

  const { data: nota = null, isLoading, isError } = useQuery<NotaDebitoFiscal | null>({
    queryKey: ventasKeys.notasDebitoFiscal.detail(id),
    queryFn: () => notaDebitoFiscalService.getById(id),
    enabled: Boolean(id),
  });

  const emitirMutation = useMutation({
    mutationFn: () => notaDebitoFiscalService.emitir(id),
    onSuccess: (res) => {
      setConfirmEmitir(false);
      setActionError('');
      setEmisionResultado(res);
      void queryClient.invalidateQueries({ queryKey: ventasKeys.notasDebitoFiscal.all() });
      feedback?.snackbar.success(`Nota de Débito ${res.nota_debito.numero_nota_debito} emitida exitosamente.`);
    },
    onError: (err: unknown) => {
      setConfirmEmitir(false);
      setActionError(mensajeDeError(err, 'Error al emitir la nota de débito fiscal.'));
    },
  });

  const eliminarMutation = useMutation({
    mutationFn: () => notaDebitoFiscalService.delete(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ventasKeys.notasDebitoFiscal.all() });
      feedback?.snackbar.success('Borrador eliminado.');
      navigate('/ventas/notas-debito-fiscal');
    },
    onError: (err: unknown) => {
      setConfirmEliminar(false);
      setActionError(mensajeDeError(err, 'No se pudo eliminar el borrador.'));
    },
  });

  if (isLoading) {
    return (
      <PageContainer>
        <Typography>Cargando nota de débito fiscal...</Typography>
      </PageContainer>
    );
  }
  if (isError || !nota) {
    return (
      <PageContainer>
        <Alert severity="error">No se encontró la nota de débito fiscal solicitada.</Alert>
      </PageContainer>
    );
  }

  const esBorrador = nota.estado === 'BORRADOR';

  return (
    <PageContainer>
      <PageHeader
        title={`Nota de Débito Fiscal ${nota.numero_nota_debito || '(Borrador)'}`}
        subtitle={`Emisión: ${nota.fecha_emision}${nota.numero_control ? ` · Control: ${nota.numero_control}` : ''}`}
        actions={
          <Stack direction="row" spacing={1}>
            <Button variant="outlined" onClick={() => navigate('/ventas/notas-debito-fiscal')}>
              Volver
            </Button>
            {esBorrador && (
              <>
                <Button
                  variant="outlined"
                  onClick={() => navigate(`/ventas/notas-debito-fiscal/${nota.id_nota_debito_fiscal}/edit`)}
                >
                  Editar
                </Button>
                <Button variant="outlined" color="error" onClick={() => setConfirmEliminar(true)}>
                  Eliminar
                </Button>
                <Button variant="contained" color="success" onClick={() => setConfirmEmitir(true)}>
                  Emitir Nota de Débito Fiscal
                </Button>
              </>
            )}
          </Stack>
        }
      />

      {actionError && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {actionError}
        </Alert>
      )}

      {emisionResultado && (
        <Alert severity="success" sx={{ mb: 2 }}>
          Emitida con N° <strong>{emisionResultado.nota_debito.numero_nota_debito}</strong> · CxC generada:{' '}
          {emisionResultado.cxc_id}
          {emisionResultado.asiento_id ? ` · Asiento: ${emisionResultado.asiento_id}` : ''}
        </Alert>
      )}

      <Card sx={{ p: 3, mb: 2 }}>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 2.5 }}>
          <Box>
            <Typography variant="body2" color="text.secondary">
              Estado
            </Typography>
            <StatusChip value={nota.estado} />
          </Box>
          <Box>
            <Typography variant="body2" color="text.secondary">
              Ámbito
            </Typography>
            <AmbitoChip value={nota.ambito} />
          </Box>
          <Box>
            <Typography variant="body2" color="text.secondary">
              Cliente
            </Typography>
            <Typography variant="body1" fontWeight={600}>
              {nota.cliente_nombre || nota.id_cliente}
            </Typography>
          </Box>
          <Box>
            <Typography variant="body2" color="text.secondary">
              Factura de Origen
            </Typography>
            <Typography variant="body1">{nota.factura_numero || nota.id_factura_origen}</Typography>
          </Box>
          <Box>
            <Typography variant="body2" color="text.secondary">
              Motivo
            </Typography>
            <Typography variant="body1">{nota.motivo_display || nota.motivo}</Typography>
          </Box>
          <Box>
            <Typography variant="body2" color="text.secondary">
              Tasa de Cambio
            </Typography>
            <Typography variant="body1">{nota.tasa_cambio}</Typography>
          </Box>
          <Box>
            <Typography variant="body2" color="text.secondary">
              Base Imponible
            </Typography>
            <Typography variant="body1">{formatoDecimal(nota.base_imponible)}</Typography>
          </Box>
          <Box>
            <Typography variant="body2" color="text.secondary">
              IVA
            </Typography>
            <Typography variant="body1">{formatoDecimal(nota.monto_iva)}</Typography>
          </Box>
          <Box>
            <Typography variant="body2" color="text.secondary">
              Monto Total
            </Typography>
            <Typography variant="h6" fontWeight={700}>
              {formatoDecimal(nota.monto_total)}
            </Typography>
          </Box>
        </Box>
        {nota.observaciones && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="body2" color="text.secondary">
              Observaciones
            </Typography>
            <Typography variant="body1">{nota.observaciones}</Typography>
          </Box>
        )}
      </Card>

      {nota.detalles && nota.detalles.length > 0 && (
        <Card sx={{ p: 3 }}>
          <SectionTitle>Detalles</SectionTitle>
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Descripción</TableCell>
                  <TableCell align="right">Cantidad</TableCell>
                  <TableCell align="right">Precio Unit.</TableCell>
                  <TableCell align="right">Alícuota %</TableCell>
                  <TableCell align="right">Subtotal</TableCell>
                  <TableCell align="right">IVA</TableCell>
                  <TableCell align="right">Total</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {nota.detalles.map((d, idx) => (
                  <TableRow key={d.id_detalle_nota_debito ?? idx}>
                    <TableCell>{d.descripcion}</TableCell>
                    <TableCell align="right">{formatoDecimal(d.cantidad)}</TableCell>
                    <TableCell align="right">{formatoDecimal(d.precio_unitario)}</TableCell>
                    <TableCell align="right">{formatoDecimal(d.alicuota_iva)}</TableCell>
                    <TableCell align="right">{formatoDecimal(d.subtotal)}</TableCell>
                    <TableCell align="right">{formatoDecimal(d.monto_impuesto)}</TableCell>
                    <TableCell align="right">{formatoDecimal(d.total_linea)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Card>
      )}

      <Dialog open={confirmEmitir} onClose={() => setConfirmEmitir(false)}>
        <DialogTitle>Emitir Nota de Débito Fiscal</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Esta acción asignará el correlativo SENIAT, generará la Cuenta por Cobrar adicional y contabilizará los
            asientos fiscales correspondientes. Luego no podrá editarse.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmEmitir(false)} disabled={emitirMutation.isPending}>
            Cancelar
          </Button>
          <Button
            variant="contained"
            color="success"
            onClick={() => emitirMutation.mutate()}
            disabled={emitirMutation.isPending}
          >
            Confirmar Emisión
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={confirmEliminar} onClose={() => setConfirmEliminar(false)}>
        <DialogTitle>Eliminar Borrador</DialogTitle>
        <DialogContent>
          <DialogContentText>¿Seguro que deseas eliminar este borrador de Nota de Débito Fiscal?</DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmEliminar(false)} disabled={eliminarMutation.isPending}>
            Cancelar
          </Button>
          <Button
            variant="contained"
            color="error"
            onClick={() => eliminarMutation.mutate()}
            disabled={eliminarMutation.isPending}
          >
            Confirmar Eliminación
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
