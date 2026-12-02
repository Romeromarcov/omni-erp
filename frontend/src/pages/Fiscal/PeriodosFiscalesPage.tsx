import { useContext, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  MenuItem,
  Stack,
  TextField,
} from '@mui/material';
import LockOutlined from '@mui/icons-material/LockOutlined';
import { useAuth } from '../../contexts/AuthContext';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';
import { fiscalKeys } from '../../lib/queryKeys';
import { periodoFiscalService, type PeriodoFiscalItem } from '../../services/fiscalService';
import { DataTable, PageContainer, PageHeader, StatusChip, type Column } from '../../components/ui';

const MESES = [
  'Enero',
  'Febrero',
  'Marzo',
  'Abril',
  'Mayo',
  'Junio',
  'Julio',
  'Agosto',
  'Septiembre',
  'Octubre',
  'Noviembre',
  'Diciembre',
];

export default function PeriodosFiscalesPage() {
  const { user } = useAuth();
  const feedback = useContext(FeedbackContext);
  const queryClient = useQueryClient();
  const empresaId = getEmpresaId() || user?.empresas?.[0]?.id_empresa || '';

  const hoy = new Date();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [anioCerrar, setAnioCerrar] = useState(hoy.getFullYear());
  const [mesCerrar, setMesCerrar] = useState(hoy.getMonth() + 1);
  const [errorMsg, setErrorMsg] = useState('');

  const { data: periodos = [], isLoading } = useQuery<PeriodoFiscalItem[]>({
    queryKey: fiscalKeys.periodos(empresaId),
    queryFn: () => periodoFiscalService.list(empresaId),
    enabled: Boolean(empresaId),
  });

  const cerrarMutation = useMutation({
    mutationFn: ({ anio, mes }: { anio: number; mes: number }) =>
      periodoFiscalService.cerrar(empresaId, anio, mes),
    onSuccess: (res) => {
      setDialogOpen(false);
      setErrorMsg('');
      void queryClient.invalidateQueries({ queryKey: fiscalKeys.periodos(empresaId) });
      feedback?.snackbar.success(res.detalle || 'Período fiscal cerrado.');
    },
    onError: (err: unknown) => {
      setDialogOpen(false);
      setErrorMsg(mensajeDeError(err, 'No se pudo cerrar el período fiscal.'));
    },
  });

  function abrirConfirmacion(anio: number, mes: number) {
    setAnioCerrar(anio);
    setMesCerrar(mes);
    setDialogOpen(true);
  }

  const columns: Column<PeriodoFiscalItem>[] = [
    { key: 'anio', header: 'Año', render: (p) => String(p.año) },
    { key: 'mes', header: 'Mes', render: (p) => `${String(p.mes).padStart(2, '0')} — ${MESES.at(p.mes - 1) ?? ''}` },
    {
      key: 'estado',
      header: 'Estado',
      render: (p) => <StatusChip value={p.cerrado ? 'CERRADO' : 'ABIERTO'} />,
    },
    {
      key: 'fecha',
      header: 'Fecha de Cierre',
      render: (p) => (p.fecha_cierre ? new Date(p.fecha_cierre).toLocaleString() : '—'),
    },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (p) =>
        !p.cerrado ? (
          <Button
            size="small"
            variant="outlined"
            color="warning"
            startIcon={<LockOutlined />}
            onClick={() => abrirConfirmacion(p.año, p.mes)}
          >
            Cerrar Período
          </Button>
        ) : (
          'Cerrado'
        ),
    },
  ];

  return (
    <PageContainer>
      <PageHeader
        title="Períodos Fiscales SENIAT"
        subtitle="Control mensual de cierre fiscal para resguardo de libros e impuestos."
        actions={
          <Button
            variant="contained"
            color="warning"
            startIcon={<LockOutlined />}
            disabled={!empresaId}
            onClick={() => abrirConfirmacion(anioCerrar, mesCerrar)}
          >
            Cerrar Período Fiscal
          </Button>
        }
      />

      {errorMsg && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErrorMsg('')}>
          {errorMsg}
        </Alert>
      )}

      <DataTable
        columns={columns}
        rows={periodos}
        getRowKey={(p) => `${p.año}-${p.mes}`}
        loading={isLoading}
        emptyMessage="No hay períodos fiscales registrados aún. Utiliza 'Cerrar Período Fiscal' para registrar y bloquear un mes."
      />

      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>Confirmar Cierre de Período Fiscal</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <DialogContentText>
              Cerrar el período fiscal impedirá emitir, anular o modificar documentos fiscales retroactivos en ese mes.
            </DialogContentText>
            <TextField
              type="number"
              label="Año"
              value={anioCerrar}
              onChange={(e) => setAnioCerrar(Number(e.target.value) || hoy.getFullYear())}
            />
            <TextField
              select
              label="Mes"
              value={mesCerrar}
              onChange={(e) => setMesCerrar(Number(e.target.value))}
            >
              {MESES.map((nombre, idx) => (
                <MenuItem key={idx + 1} value={idx + 1}>
                  {String(idx + 1).padStart(2, '0')} — {nombre}
                </MenuItem>
              ))}
            </TextField>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)} disabled={cerrarMutation.isPending}>
            Cancelar
          </Button>
          <Button
            variant="contained"
            color="warning"
            onClick={() => cerrarMutation.mutate({ anio: anioCerrar, mes: mesCerrar })}
            disabled={cerrarMutation.isPending}
          >
            Confirmar Cierre
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
