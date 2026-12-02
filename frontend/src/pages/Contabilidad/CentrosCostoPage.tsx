/**
 * CRUD de Centros de Costo analíticos por empresa (PR-10.5).
 */
import { useContext, useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  MenuItem,
  Stack,
  Switch,
  TextField,
  Typography,
} from '@mui/material';
import AddOutlined from '@mui/icons-material/AddOutlined';
import EditOutlined from '@mui/icons-material/EditOutlined';
import DeleteOutline from '@mui/icons-material/DeleteOutline';
import {
  contabilidadService,
  type CentroCosto,
  type CentroCostoPayload,
  type TipoCentroCosto,
} from '../../services/contabilidadService';
import { contabilidadKeys } from '../../lib/queryKeys';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { DataTable, PageContainer, PageHeader, type Column } from '../../components/ui';

const TIPOS_CENTRO: { value: TipoCentroCosto; label: string }[] = [
  { value: 'OPERATIVO', label: 'Operativo' },
  { value: 'ADMINISTRATIVO', label: 'Administrativo' },
  { value: 'COMERCIAL', label: 'Comercial' },
  { value: 'LOGISTICA', label: 'Logística' },
  { value: 'PRODUCCION', label: 'Producción' },
];

export default function CentrosCostoPage() {
  const queryClient = useQueryClient();
  const feedback = useContext(FeedbackContext);
  const empresaId = getEmpresaId() || '';

  const [dialogOpen, setDialogOpen] = useState(false);
  const [editando, setEditando] = useState<CentroCosto | null>(null);
  const [confirmarEliminar, setConfirmarEliminar] = useState<CentroCosto | null>(null);
  const [formError, setFormError] = useState('');

  const [codigo, setCodigo] = useState('');
  const [nombre, setNombre] = useState('');
  const [tipo, setTipo] = useState<TipoCentroCosto>('OPERATIVO');
  const [idPadre, setIdPadre] = useState('');
  const [activo, setActivo] = useState(true);

  const { data: centros = [], isLoading } = useQuery({
    queryKey: contabilidadKeys.centrosCosto(),
    queryFn: () => contabilidadService.listCentrosCosto(),
    enabled: Boolean(empresaId),
  });

  const posiblesPadres = useMemo(
    () => centros.filter((c) => !editando || c.id_centro_costo !== editando.id_centro_costo),
    [centros, editando],
  );

  const abrirNuevo = () => {
    setEditando(null);
    setCodigo('');
    setNombre('');
    setTipo('OPERATIVO');
    setIdPadre('');
    setActivo(true);
    setFormError('');
    setDialogOpen(true);
  };

  const abrirEditar = (centro: CentroCosto) => {
    setEditando(centro);
    setCodigo(centro.codigo);
    setNombre(centro.nombre);
    setTipo((centro.tipo as TipoCentroCosto) || 'OPERATIVO');
    setIdPadre(centro.id_padre || '');
    setActivo(centro.activo);
    setFormError('');
    setDialogOpen(true);
  };

  const guardarMutation = useMutation({
    mutationFn: async () => {
      const payload: CentroCostoPayload = {
        id_empresa: empresaId,
        codigo: codigo.trim(),
        nombre: nombre.trim(),
        tipo,
        id_padre: idPadre || null,
        activo,
      };
      if (editando) {
        return contabilidadService.updateCentroCosto(editando.id_centro_costo, payload);
      }
      return contabilidadService.createCentroCosto(payload);
    },
    onSuccess: () => {
      feedback?.snackbar.success(editando ? 'Centro de costo actualizado.' : 'Centro de costo creado.');
      queryClient.invalidateQueries({ queryKey: contabilidadKeys.centrosCosto() });
      setDialogOpen(false);
    },
    onError: (err) => setFormError(mensajeDeError(err, 'No se pudo guardar el centro de costo.')),
  });

  const eliminarMutation = useMutation({
    mutationFn: (id: string) => contabilidadService.deleteCentroCosto(id),
    onSuccess: () => {
      feedback?.snackbar.success('Centro de costo eliminado.');
      queryClient.invalidateQueries({ queryKey: contabilidadKeys.centrosCosto() });
      setConfirmarEliminar(null);
    },
    onError: (err) => feedback?.snackbar.error(mensajeDeError(err, 'No se pudo eliminar el centro de costo.')),
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!codigo.trim() || !nombre.trim()) {
      setFormError('Código y nombre son requeridos.');
      return;
    }
    setFormError('');
    guardarMutation.mutate();
  };

  const columns: Column<CentroCosto>[] = [
    {
      key: 'codigo',
      header: 'Código',
      render: (c) => (
        <Typography variant="body2" fontWeight={600}>
          {c.codigo}
        </Typography>
      ),
    },
    { key: 'nombre', header: 'Nombre', render: (c) => c.nombre },
    {
      key: 'tipo',
      header: 'Tipo',
      render: (c) => <Chip size="small" label={c.tipo_display || c.tipo} variant="outlined" />,
    },
    { key: 'padre', header: 'Centro padre', render: (c) => c.padre_nombre || '—' },
    {
      key: 'activo',
      header: 'Estado',
      render: (c) => (
        <Chip
          size="small"
          label={c.activo ? 'Activo' : 'Inactivo'}
          color={c.activo ? 'success' : 'default'}
          variant="outlined"
        />
      ),
    },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (c) => (
        <Stack direction="row" spacing={1} justifyContent="flex-end">
          <Button size="small" variant="outlined" startIcon={<EditOutlined />} onClick={() => abrirEditar(c)}>
            Editar
          </Button>
          <Button
            size="small"
            color="error"
            variant="outlined"
            startIcon={<DeleteOutline />}
            onClick={() => setConfirmarEliminar(c)}
          >
            Eliminar
          </Button>
        </Stack>
      ),
    },
  ];

  return (
    <PageContainer>
      <PageHeader
        title="Centros de Costo"
        subtitle="Estructura analítica para imputación en gastos, nómina, asientos y reportes."
        actions={
          <Button variant="contained" startIcon={<AddOutlined />} disabled={!empresaId} onClick={abrirNuevo}>
            Nuevo centro de costo
          </Button>
        }
      />

      {!empresaId && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          Seleccione una empresa activa para gestionar centros de costo.
        </Alert>
      )}

      <DataTable
        columns={columns}
        rows={centros}
        getRowKey={(c) => c.id_centro_costo}
        loading={isLoading}
        emptyMessage="No hay centros de costo configurados."
      />

      <Dialog open={dialogOpen} onClose={() => !guardarMutation.isPending && setDialogOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>{editando ? 'Editar centro de costo' : 'Nuevo centro de costo'}</DialogTitle>
        <form onSubmit={handleSubmit} noValidate>
          <DialogContent>
            {formError && (
              <Alert severity="error" sx={{ mb: 2 }}>
                {formError}
              </Alert>
            )}
            <Stack spacing={2} sx={{ mt: 0.5 }}>
              <TextField
                label="Código"
                size="small"
                required
                fullWidth
                value={codigo}
                onChange={(e) => setCodigo(e.target.value)}
              />
              <TextField
                label="Nombre"
                size="small"
                required
                fullWidth
                value={nombre}
                onChange={(e) => setNombre(e.target.value)}
              />
              <TextField
                select
                label="Tipo"
                size="small"
                fullWidth
                value={tipo}
                onChange={(e) => setTipo(e.target.value as TipoCentroCosto)}
              >
                {TIPOS_CENTRO.map((op) => (
                  <MenuItem key={op.value} value={op.value}>
                    {op.label}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                select
                label="Centro padre (opcional)"
                size="small"
                fullWidth
                value={idPadre}
                onChange={(e) => setIdPadre(e.target.value)}
              >
                <MenuItem value="">Ninguno</MenuItem>
                {posiblesPadres.map((p) => (
                  <MenuItem key={p.id_centro_costo} value={p.id_centro_costo}>
                    {p.codigo} — {p.nombre}
                  </MenuItem>
                ))}
              </TextField>
              <FormControlLabel
                control={<Switch checked={activo} onChange={(e) => setActivo(e.target.checked)} />}
                label="Activo"
              />
            </Stack>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setDialogOpen(false)} disabled={guardarMutation.isPending}>
              Cancelar
            </Button>
            <Button type="submit" variant="contained" disabled={guardarMutation.isPending}>
              {guardarMutation.isPending ? 'Guardando…' : 'Guardar'}
            </Button>
          </DialogActions>
        </form>
      </Dialog>

      <Dialog open={Boolean(confirmarEliminar)} onClose={() => setConfirmarEliminar(null)} maxWidth="xs" fullWidth>
        <DialogTitle>Eliminar centro de costo</DialogTitle>
        <DialogContent>
          <Typography variant="body2">
            ¿Confirma eliminar el centro de costo{' '}
            <strong>
              {confirmarEliminar?.codigo} — {confirmarEliminar?.nombre}
            </strong>
            ?
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmarEliminar(null)} disabled={eliminarMutation.isPending}>
            Cancelar
          </Button>
          <Button
            color="error"
            variant="contained"
            disabled={eliminarMutation.isPending}
            onClick={() => confirmarEliminar && eliminarMutation.mutate(confirmarEliminar.id_centro_costo)}
          >
            Eliminar
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
