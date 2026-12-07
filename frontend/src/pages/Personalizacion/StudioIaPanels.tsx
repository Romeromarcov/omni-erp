import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { DataTable, StatusChip } from '../../components/ui';
import type { Column } from '../../components/ui';
import {
  ACTIVO_COLOR,
  ESTADO_PROPUESTA_COLOR,
  RIESGO_COLOR,
  entidadesInstanciaService,
  propuestasStudioService,
  type EntidadInstancia,
  type PropuestaCambioERP,
} from '../../services/personalizacionService';
import { personalizacionKeys } from '../../lib/queryKeys';
import { mensajeDeError } from '../../utils/api';

// ── Panel 1: Omni Studio IA (Propuestas L0–L4 + Puente L4 + Rollback 1-clic) ─

export const StudioIaPanel: React.FC<{
  empresaId: string;
  onError: (msg: string) => void;
}> = ({ empresaId, onError }) => {
  const queryClient = useQueryClient();
  const [prompt, setPrompt] = useState('');
  const [propDetalle, setPropDetalle] = useState<PropuestaCambioERP | null>(null);

  const { data: propuestas = [], isLoading } = useQuery({
    queryKey: personalizacionKeys.propuestas(empresaId),
    queryFn: () => propuestasStudioService.getAll(),
  });

  const invalidarTodo = () =>
    queryClient.invalidateQueries({ queryKey: personalizacionKeys.all() });

  const generar = useMutation({
    mutationFn: (texto: string) => propuestasStudioService.generar(texto),
    onSuccess: (creada) => {
      setPrompt('');
      setPropDetalle(creada);
      invalidarTodo();
    },
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo generar la propuesta.')),
  });

  const aprobar = useMutation({
    mutationFn: (id: string) => propuestasStudioService.aprobar(id),
    onSuccess: invalidarTodo,
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo aprobar la propuesta.')),
  });

  const rechazar = useMutation({
    mutationFn: (id: string) => propuestasStudioService.rechazar(id),
    onSuccess: invalidarTodo,
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo rechazar la propuesta.')),
  });

  const aplicar = useMutation({
    mutationFn: (id: string) => propuestasStudioService.aplicar(id),
    onSuccess: invalidarTodo,
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo aplicar la propuesta.')),
  });

  const revertir = useMutation({
    mutationFn: (id: string) => propuestasStudioService.revertir(id),
    onSuccess: invalidarTodo,
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo revertir la propuesta.')),
  });

  const columns: Column<PropuestaCambioERP>[] = [
    { key: 'titulo', header: 'Propuesta', render: (p) => p.titulo },
    {
      key: 'nivel',
      header: 'Nivel',
      render: (p) => <Chip size="small" label={p.nivel} />,
    },
    {
      key: 'riesgo',
      header: 'Riesgo',
      render: (p) => (
        <Chip size="small" color={RIESGO_COLOR[p.riesgo]} label={p.riesgo} />
      ),
    },
    {
      key: 'estado',
      header: 'Estado',
      render: (p) => (
        <Chip size="small" color={ESTADO_PROPUESTA_COLOR[p.estado]} label={p.estado} />
      ),
    },
    {
      key: 'acciones',
      header: 'Acciones',
      render: (p) => (
        <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
          <Button size="small" onClick={() => setPropDetalle(p)}>
            Ver diff / L4
          </Button>
          {p.estado === 'BORRADOR' && (
            <>
              <Button
                size="small"
                color="primary"
                disabled={aprobar.isPending}
                onClick={() => aprobar.mutate(p.id_propuesta)}
              >
                Aprobar
              </Button>
              <Button
                size="small"
                color="error"
                disabled={rechazar.isPending}
                onClick={() => rechazar.mutate(p.id_propuesta)}
              >
                Rechazar
              </Button>
            </>
          )}
          {p.estado === 'APROBADA' && (
            <Button
              size="small"
              variant="contained"
              disabled={aplicar.isPending}
              onClick={() => aplicar.mutate(p.id_propuesta)}
            >
              Aplicar
            </Button>
          )}
          {p.estado === 'APLICADA' && (
            <Button
              size="small"
              color="warning"
              variant="outlined"
              disabled={revertir.isPending}
              onClick={() => revertir.mutate(p.id_propuesta)}
            >
              Revertir (1 clic)
            </Button>
          )}
        </Stack>
      ),
    },
  ];

  return (
    <Card variant="outlined" sx={{ mb: 3 }} data-testid="omni-studio-ia-panel">
      <CardContent>
        <Typography variant="h6" gutterBottom>
          Omni Studio IA (L0–L4)
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          Genera propuestas estructuradas L0–L3 o specs firmadas L4 para fábrica-software, con
          preview, aprobación y rollback en 1 clic.
        </Typography>

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 2 }}>
          <TextField
            label="Describe el cambio que necesitas en el ERP"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            fullWidth
            size="small"
          />
          <Button
            variant="contained"
            disabled={generar.isPending || prompt.trim().length < 3}
            onClick={() => {
              onError('');
              generar.mutate(prompt.trim());
            }}
            sx={{ whiteSpace: 'nowrap' }}
          >
            Generar propuesta
          </Button>
        </Stack>

        <DataTable
          columns={columns}
          rows={propuestas}
          getRowKey={(p) => p.id_propuesta}
          loading={isLoading}
          emptyMessage="No hay propuestas de cambio generadas aún."
        />
      </CardContent>

      <Dialog open={!!propDetalle} onClose={() => setPropDetalle(null)} fullWidth maxWidth="md">
        <DialogTitle>
          {propDetalle ? `${propDetalle.titulo} (${propDetalle.nivel})` : 'Propuesta'}
        </DialogTitle>
        <DialogContent>
          {propDetalle && (
            <Stack spacing={2} sx={{ mt: 1 }}>
              <Typography variant="body2">{propDetalle.resumen_preview}</Typography>
              <Box>
                <Typography variant="subtitle2" gutterBottom>
                  Diff estructurado
                </Typography>
                <Box
                  component="pre"
                  sx={{
                    m: 0,
                    p: 1.5,
                    bgcolor: 'action.hover',
                    borderRadius: 1,
                    fontSize: 12,
                    whiteSpace: 'pre-wrap',
                  }}
                >
                  {JSON.stringify(propDetalle.diff_estructurado ?? {}, null, 2)}
                </Box>
              </Box>
              {propDetalle.nivel === 'L4' && (
                <Box>
                  <Typography variant="subtitle2" gutterBottom>
                    L4_SPEC & Puente fábrica-software
                  </Typography>
                  <Box
                    component="pre"
                    sx={{
                      m: 0,
                      p: 1.5,
                      bgcolor: 'action.hover',
                      borderRadius: 1,
                      fontSize: 12,
                      whiteSpace: 'pre-wrap',
                    }}
                  >
                    {JSON.stringify(
                      {
                        l4_spec: propDetalle.l4_spec,
                        l4_dispatch_info: propDetalle.l4_dispatch_info,
                      },
                      null,
                      2,
                    )}
                  </Box>
                </Box>
              )}
            </Stack>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPropDetalle(null)}>Cerrar</Button>
        </DialogActions>
      </Dialog>
    </Card>
  );
};

// ── Panel 2: Entidades Custom en Runtime (L1–L3) ──────────────────────────────

export const EntidadesCustomPanel: React.FC<{
  empresaId: string;
  onError: (msg: string) => void;
}> = ({ empresaId, onError }) => {
  const queryClient = useQueryClient();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [nombreEntidad, setNombreEntidad] = useState('');
  const [datosJson, setDatosJson] = useState('{}');

  const { data: instancias = [], isLoading } = useQuery({
    queryKey: personalizacionKeys.instancias(empresaId),
    queryFn: () => entidadesInstanciaService.getAll(),
  });

  const invalidar = () =>
    queryClient.invalidateQueries({ queryKey: personalizacionKeys.instanciasAll() });

  const crear = useMutation({
    mutationFn: () => {
      const datos = JSON.parse(datosJson || '{}') as Record<string, unknown>;
      return entidadesInstanciaService.create({ nombre_entidad: nombreEntidad.trim(), datos });
    },
    onSuccess: () => {
      setDialogOpen(false);
      setNombreEntidad('');
      setDatosJson('{}');
      invalidar();
    },
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo crear el registro custom.')),
  });

  const toggleActivo = useMutation({
    mutationFn: (inst: EntidadInstancia) =>
      inst.activo
        ? entidadesInstanciaService.desactivar(inst.id_instancia)
        : entidadesInstanciaService.activar(inst.id_instancia),
    onSuccess: invalidar,
    onError: (e: unknown) => onError(mensajeDeError(e, 'No se pudo cambiar el estado.')),
  });

  const handleCrear = () => {
    try {
      JSON.parse(datosJson || '{}');
    } catch {
      onError('El JSON de datos no es válido.');
      return;
    }
    onError('');
    crear.mutate();
  };

  const columns: Column<EntidadInstancia>[] = [
    { key: 'entidad', header: 'Entidad', render: (i) => i.nombre_entidad },
    {
      key: 'datos',
      header: 'Datos',
      render: (i) => JSON.stringify(i.datos),
    },
    {
      key: 'activo',
      header: 'Activo',
      render: (i) => <StatusChip value={i.activo} colorMap={ACTIVO_COLOR} />,
    },
    {
      key: 'acciones',
      header: 'Acciones',
      render: (i) => (
        <Button size="small" onClick={() => toggleActivo.mutate(i)}>
          {i.activo ? 'Desactivar' : 'Activar registro'}
        </Button>
      ),
    },
  ];

  return (
    <Box data-testid="entidades-custom-panel">
      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
        <Typography variant="h6">Entidades Custom (Runtime L1–L3)</Typography>
        <Button variant="contained" onClick={() => setDialogOpen(true)}>
          Nuevo registro custom
        </Button>
      </Stack>

      <DataTable
        columns={columns}
        rows={instancias}
        getRowKey={(i) => i.id_instancia}
        loading={isLoading}
        emptyMessage="No hay registros de entidades custom."
      />

      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Nuevo registro custom</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              label="Nombre de entidad"
              value={nombreEntidad}
              onChange={(e) => setNombreEntidad(e.target.value)}
              fullWidth
            />
            <TextField
              label="Datos (JSON)"
              multiline
              minRows={4}
              value={datosJson}
              onChange={(e) => setDatosJson(e.target.value)}
              fullWidth
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={crear.isPending || !nombreEntidad.trim()}
            onClick={handleCrear}
          >
            Guardar registro
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
