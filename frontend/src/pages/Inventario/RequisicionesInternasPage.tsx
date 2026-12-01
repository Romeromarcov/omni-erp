import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  IconButton,
  MenuItem,
  Stack,
  TextField,
} from '@mui/material';
import AddOutlined from '@mui/icons-material/AddOutlined';
import DeleteOutlineIcon from '@mui/icons-material/DeleteOutline';
import { DataTable, PageContainer, PageHeader, StatusChip, type Column } from '../../components/ui';
import { almacenesService } from '../../services/almacenesService';
import {
  productoInventarioService,
  requisicionInternaService,
  type RequisicionInterna,
} from '../../services/inventarioService';
import { almacenesKeys, inventarioKeys } from '../../lib/queryKeys';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';
import { useSnackbar } from '../../contexts/feedbackTypes';

interface LineaReqForm {
  id_producto: string;
  cantidad_solicitada: string;
}

const RequisicionesInternasPage: React.FC = () => {
  const queryClient = useQueryClient();
  const snackbar = useSnackbar();
  const empresaActiva = getEmpresaId() || '';

  const [dialogOpen, setDialogOpen] = useState(false);
  const [almacenOrigen, setAlmacenOrigen] = useState('');
  const [observaciones, setObservaciones] = useState('');
  const [lineas, setLineas] = useState<LineaReqForm[]>([{ id_producto: '', cantidad_solicitada: '1' }]);
  const [errorMsg, setErrorMsg] = useState('');

  const { data: requisiciones = [], isLoading } = useQuery({
    queryKey: inventarioKeys.requisicionesInternas(),
    queryFn: () => requisicionInternaService.list(),
  });

  const { data: almacenes = [] } = useQuery({
    queryKey: almacenesKeys.all(),
    queryFn: async () => {
      const lista = await almacenesService.getAll();
      return empresaActiva ? lista.filter((a) => a.id_empresa === empresaActiva && a.activo !== false) : lista;
    },
  });

  const { data: productos = [] } = useQuery({
    queryKey: inventarioKeys.productosInventario(),
    queryFn: () => productoInventarioService.getAll(),
  });

  const invalidar = () => {
    queryClient.invalidateQueries({ queryKey: inventarioKeys.requisicionesInternas() });
    queryClient.invalidateQueries({ queryKey: inventarioKeys.stockActualAll() });
    queryClient.invalidateQueries({ queryKey: inventarioKeys.kardexAll() });
  };

  const crearMutation = useMutation({
    mutationFn: () => {
      const detallesValidos = lineas
        .filter((l) => l.id_producto && Number(l.cantidad_solicitada) > 0)
        .map((l) => ({ id_producto: l.id_producto, cantidad_solicitada: l.cantidad_solicitada }));
      if (!almacenOrigen || detallesValidos.length === 0) {
        throw new Error('Seleccione almacén de origen y al menos una línea con producto y cantidad > 0.');
      }
      return requisicionInternaService.create({
        id_almacen_origen: almacenOrigen,
        observaciones: observaciones.trim() || undefined,
        detalles: detallesValidos,
      });
    },
    onSuccess: (req) => {
      setDialogOpen(false);
      setAlmacenOrigen('');
      setObservaciones('');
      setLineas([{ id_producto: '', cantidad_solicitada: '1' }]);
      setErrorMsg('');
      invalidar();
      snackbar.success(`Requisición ${req.numero_requisicion} creada en BORRADOR.`);
    },
    onError: (e) => setErrorMsg(mensajeDeError(e, 'No se pudo crear la requisición interna.')),
  });

  const accionMutation = useMutation({
    mutationFn: ({ id, accion }: { id: string; accion: 'aprobar' | 'despachar' | 'cancelar' }) => {
      if (accion === 'aprobar') return requisicionInternaService.aprobar(id);
      if (accion === 'despachar') return requisicionInternaService.despachar(id);
      return requisicionInternaService.cancelar(id);
    },
    onSuccess: (req) => {
      invalidar();
      snackbar.success(`Requisición ${req.numero_requisicion} actualizada (${req.estado}).`);
    },
    onError: (e) => snackbar.error(mensajeDeError(e, 'No se pudo procesar la requisición.')),
  });

  const columns: Column<RequisicionInterna>[] = [
    { key: 'numero', header: 'Número', render: (r) => r.numero_requisicion },
    { key: 'fecha', header: 'Fecha', render: (r) => r.fecha_solicitud },
    { key: 'almacen', header: 'Almacén Origen', render: (r) => r.almacen_origen_nombre || r.id_almacen_origen },
    {
      key: 'items',
      header: 'Ítems',
      render: (r) => r.detalles?.map((d) => `${d.producto_nombre || d.id_producto} x${d.cantidad_solicitada}`).join(', ') || '—',
    },
    { key: 'estado', header: 'Estado', render: (r) => <StatusChip value={r.estado} /> },
    {
      key: 'acciones',
      header: 'Acciones',
      render: (r) => (
        <Stack direction="row" spacing={1}>
          {r.estado === 'BORRADOR' && (
            <Button
              size="small"
              variant="outlined"
              disabled={accionMutation.isPending}
              onClick={() => accionMutation.mutate({ id: r.id_requisicion, accion: 'aprobar' })}
            >
              Aprobar
            </Button>
          )}
          {r.estado === 'APROBADA' && (
            <Button
              size="small"
              variant="contained"
              color="success"
              disabled={accionMutation.isPending}
              onClick={() => accionMutation.mutate({ id: r.id_requisicion, accion: 'despachar' })}
            >
              Despachar
            </Button>
          )}
          {(r.estado === 'BORRADOR' || r.estado === 'APROBADA') && (
            <Button
              size="small"
              color="error"
              disabled={accionMutation.isPending}
              onClick={() => accionMutation.mutate({ id: r.id_requisicion, accion: 'cancelar' })}
            >
              Cancelar
            </Button>
          )}
        </Stack>
      ),
    },
  ];

  return (
    <PageContainer>
      <PageHeader
        title="Requisiciones Internas"
        subtitle="Solicita, aprueba y despacha insumos de almacén para consumo interno (SALIDA_INTERNA)."
        actions={
          <Button variant="contained" startIcon={<AddOutlined />} onClick={() => setDialogOpen(true)}>
            Nueva Requisición
          </Button>
        }
      />

      <DataTable
        columns={columns}
        rows={requisiciones}
        getRowKey={(r) => r.id_requisicion}
        loading={isLoading}
        emptyMessage="No hay requisiciones internas registradas."
      />

      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Nueva Requisición Interna</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {errorMsg && <Alert severity="error">{errorMsg}</Alert>}
            <TextField
              select
              label="Almacén de origen"
              value={almacenOrigen}
              onChange={(e) => setAlmacenOrigen(e.target.value)}
              required
              fullWidth
            >
              {almacenes.map((a) => (
                <MenuItem key={a.id_almacen} value={a.id_almacen}>
                  {a.nombre_almacen}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              label="Observaciones"
              value={observaciones}
              onChange={(e) => setObservaciones(e.target.value)}
              placeholder="Uso interno / taller / oficina"
              fullWidth
            />
            {lineas.map((ln, idx) => (
              <Stack key={idx} direction="row" spacing={1} alignItems="center">
                <TextField
                  select
                  label="Producto"
                  value={ln.id_producto}
                  onChange={(e) =>
                    setLineas((prev) =>
                      prev.map((x, i) => (i === idx ? { ...x, id_producto: e.target.value } : x)),
                    )
                  }
                  sx={{ flex: 2 }}
                  size="small"
                >
                  {productos.map((p) => (
                    <MenuItem key={p.id_producto} value={p.id_producto}>
                      {p.nombre_producto} {p.sku ? `(${p.sku})` : ''}
                    </MenuItem>
                  ))}
                </TextField>
                <TextField
                  type="number"
                  label="Cantidad"
                  value={ln.cantidad_solicitada}
                  onChange={(e) =>
                    setLineas((prev) =>
                      prev.map((x, i) => (i === idx ? { ...x, cantidad_solicitada: e.target.value } : x)),
                    )
                  }
                  sx={{ flex: 1 }}
                  size="small"
                  inputProps={{ min: '0.0001', step: 'any' }}
                />
                <IconButton
                  aria-label="eliminar línea"
                  size="small"
                  disabled={lineas.length === 1}
                  onClick={() => setLineas((prev) => prev.filter((_, i) => i !== idx))}
                >
                  <DeleteOutlineIcon fontSize="small" />
                </IconButton>
              </Stack>
            ))}
            <Button
              size="small"
              startIcon={<AddOutlined />}
              onClick={() => setLineas((prev) => [...prev, { id_producto: '', cantidad_solicitada: '1' }])}
            >
              Agregar producto
            </Button>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Cancelar</Button>
          <Button variant="contained" disabled={crearMutation.isPending} onClick={() => crearMutation.mutate()}>
            Crear Requisición
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
};

export default RequisicionesInternasPage;
