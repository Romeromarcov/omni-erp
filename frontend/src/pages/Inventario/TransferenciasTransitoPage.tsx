import { useContext, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
} from '@mui/material';
import LocalShippingOutlined from '@mui/icons-material/LocalShippingOutlined';
import Pagination from '../../components/Pagination';
import {
  AmbitoChip,
  DataTable,
  PageContainer,
  PageHeader,
  StatusChip,
  type Column,
} from '../../components/ui';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { D, formatoDecimal } from '../../lib/decimal';
import { almacenesKeys, productosKeys } from '../../lib/queryKeys';
import { almacenesService } from '../../services/almacenesService';
import type { AmbitoCompra } from '../../services/comprasService';
import { fetchProductos } from '../../services/productosService';
import {
  transferenciasTransitoService,
  type TransferenciaTransito,
} from '../../services/supplyChainService';
import { mensajeDeError } from '../../utils/api';
import { getEmpresaId } from '../../utils/empresa';

export default function TransferenciasTransitoPage() {
  const feedback = useContext(FeedbackContext);
  const queryClient = useQueryClient();
  const empresaId = getEmpresaId() || '';

  const [estadoFiltro, setEstadoFiltro] = useState('');
  const [ambitoFiltro, setAmbitoFiltro] = useState('');
  const [page, setPage] = useState(1);
  const [bannerErr, setBannerErr] = useState('');

  // Diálogo Despacho
  const [despachoOpen, setDespachoOpen] = useState(false);
  const [despachoErr, setDespachoErr] = useState('');
  const [almacenOrigenId, setAlmacenOrigenId] = useState('');
  const [almacenDestinoId, setAlmacenDestinoId] = useState('');
  const [ambito, setAmbito] = useState<AmbitoCompra>('FISCAL');
  const [productoId, setProductoId] = useState('');
  const [cantidadDespacho, setCantidadDespacho] = useState('1.0000');
  const [observaciones, setObservaciones] = useState('');

  // Diálogo Recepción
  const [recibirTarget, setRecibirTarget] = useState<TransferenciaTransito | null>(null);
  const [recibirErr, setRecibirErr] = useState('');
  const [cantidadesMap, setCantidadesMap] = useState<Record<string, string>>({});
  const [obsRecepcion, setObsRecepcion] = useState('');

  const { data: listResp, isLoading } = useQuery({
    queryKey: almacenesKeys.transferenciasTransito({
      estado: estadoFiltro || undefined,
      ambito: ambitoFiltro || undefined,
      page,
    }),
    queryFn: () =>
      transferenciasTransitoService.listPaginated({
        estado: estadoFiltro || undefined,
        ambito: ambitoFiltro || undefined,
        page,
      }),
  });

  const { data: almacenes = [] } = useQuery({
    queryKey: almacenesKeys.all(),
    queryFn: () => almacenesService.getAll(),
  });

  const { data: productos = [] } = useQuery({
    queryKey: productosKeys.porEmpresa(empresaId),
    queryFn: () => fetchProductos(empresaId),
  });

  const transferencias = listResp?.results ?? [];
  const count = listResp?.count ?? 0;

  const despacharMutation = useMutation({
    mutationFn: () => {
      if (!almacenOrigenId || !almacenDestinoId) throw new Error('Seleccione almacén origen y destino.');
      if (almacenOrigenId === almacenDestinoId) throw new Error('El almacén destino debe ser distinto al origen.');
      if (!productoId) throw new Error('Seleccione un producto.');
      if (D(cantidadDespacho).lte(D(0))) throw new Error('La cantidad debe ser mayor a cero.');
      return transferenciasTransitoService.despachar({
        id_empresa: empresaId || undefined,
        id_almacen_origen: almacenOrigenId,
        id_almacen_destino: almacenDestinoId,
        ambito,
        observaciones: observaciones.trim(),
        items: [{ producto: productoId, cantidad: D(cantidadDespacho).toFixed(4) }],
      });
    },
    onSuccess: (created) => {
      setDespachoOpen(false);
      setDespachoErr('');
      void queryClient.invalidateQueries({ queryKey: almacenesKeys.transferenciasTransitoAll() });
      feedback?.snackbar.success(`Transferencia ${created.numero} despachada en tránsito.`);
    },
    onError: (err: unknown) => {
      setDespachoErr(mensajeDeError(err, 'No se pudo despachar la transferencia.'));
    },
  });

  const recibirMutation = useMutation({
    mutationFn: () => {
      if (!recibirTarget) throw new Error('Sin transferencia seleccionada.');
      const normalized = Object.fromEntries(
        Object.entries(cantidadesMap).map(([detId, qty]) => [detId, D(qty || '0').toFixed(4)]),
      );
      return transferenciasTransitoService.recibir(recibirTarget.id_transferencia_transito, {
        cantidades_recibidas: normalized,
        observaciones: obsRecepcion.trim(),
      });
    },
    onSuccess: (res) => {
      setRecibirTarget(null);
      setRecibirErr('');
      setBannerErr('');
      void queryClient.invalidateQueries({ queryKey: almacenesKeys.transferenciasTransitoAll() });
      feedback?.snackbar.success(
        `Transferencia recibida (${res.movimientos_entrada?.length ?? 0} entradas, ${res.mermas?.length ?? 0} mermas).`,
      );
    },
    onError: (err: unknown) => {
      setRecibirErr(mensajeDeError(err, 'No se pudo recibir la transferencia.'));
    },
  });

  const cancelarMutation = useMutation({
    mutationFn: (id: string) => transferenciasTransitoService.cancelar(id),
    onSuccess: (upd) => {
      void queryClient.invalidateQueries({ queryKey: almacenesKeys.transferenciasTransitoAll() });
      feedback?.snackbar.success(`Transferencia ${upd.numero} cancelada.`);
    },
    onError: (err: unknown) => {
      setBannerErr(mensajeDeError(err, 'No se pudo cancelar la transferencia.'));
    },
  });

  const abrirRecibir = (t: TransferenciaTransito) => {
    const map: Record<string, string> = {};
    for (const d of t.detalles) {
      map[d.id_detalle] = d.cantidad_despachada;
    }
    setCantidadesMap(map);
    setObsRecepcion('');
    setRecibirErr('');
    setRecibirTarget(t);
  };

  const columns: Column<TransferenciaTransito>[] = [
    { key: 'numero', header: 'Número', render: (t) => t.numero },
    { key: 'origen', header: 'Almacén Origen', render: (t) => t.almacen_origen_nombre || t.id_almacen_origen },
    { key: 'destino', header: 'Almacén Destino', render: (t) => t.almacen_destino_nombre || t.id_almacen_destino },
    { key: 'ambito', header: 'Ámbito', render: (t) => <AmbitoChip value={t.ambito} /> },
    { key: 'fecha', header: 'Despacho', render: (t) => (t.fecha_despacho || '').slice(0, 10) },
    { key: 'estado', header: 'Estado', render: (t) => <StatusChip value={t.estado} /> },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (t) =>
        t.estado === 'EN_TRANSITO' ? (
          <Stack direction="row" spacing={1} justifyContent="flex-end">
            <Button size="small" variant="contained" onClick={() => abrirRecibir(t)}>
              Recibir
            </Button>
            <Button
              size="small"
              variant="outlined"
              color="error"
              onClick={() => cancelarMutation.mutate(t.id_transferencia_transito)}
            >
              Cancelar
            </Button>
          </Stack>
        ) : (
          '—'
        ),
    },
  ];

  return (
    <PageContainer>
      <PageHeader
        title="Transferencias Inter-Almacén en Tránsito"
        subtitle="Despacho y recepción en 2 pasos con control dual FISCAL / GERENCIAL y registro de mermas."
        actions={
          <Button
            variant="contained"
            startIcon={<LocalShippingOutlined />}
            onClick={() => {
              setDespachoErr('');
              setDespachoOpen(true);
            }}
          >
            Despachar Transferencia
          </Button>
        }
      />

      {bannerErr && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setBannerErr('')}>
          {bannerErr}
        </Alert>
      )}

      <Stack direction="row" spacing={1.5} sx={{ mb: 3 }}>
        <TextField
          select
          size="small"
          label="Estado"
          value={estadoFiltro}
          onChange={(e) => {
            setEstadoFiltro(e.target.value);
            setPage(1);
          }}
          sx={{ minWidth: 160 }}
        >
          <MenuItem value="">Todos</MenuItem>
          <MenuItem value="EN_TRANSITO">En Tránsito</MenuItem>
          <MenuItem value="RECIBIDA">Recibida</MenuItem>
          <MenuItem value="CANCELADA">Cancelada</MenuItem>
        </TextField>
        <TextField
          select
          size="small"
          label="Ámbito"
          value={ambitoFiltro}
          onChange={(e) => {
            setAmbitoFiltro(e.target.value);
            setPage(1);
          }}
          sx={{ minWidth: 160 }}
        >
          <MenuItem value="">Todos</MenuItem>
          <MenuItem value="FISCAL">Fiscal</MenuItem>
          <MenuItem value="GERENCIAL">Gerencial</MenuItem>
        </TextField>
      </Stack>

      <DataTable
        columns={columns}
        rows={transferencias}
        getRowKey={(t) => t.id_transferencia_transito}
        loading={isLoading}
        emptyMessage="No hay transferencias en tránsito registradas."
      />
      <Pagination page={page} count={count} pageSize={20} onChange={setPage} />

      {/* Diálogo Despachar */}
      <Dialog open={despachoOpen} onClose={() => setDespachoOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Despachar Transferencia en Tránsito</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {despachoErr && <Alert severity="error">{despachoErr}</Alert>}
            <Stack direction="row" spacing={2}>
              <TextField
                select
                fullWidth
                required
                label="Almacén Origen"
                value={almacenOrigenId}
                onChange={(e) => setAlmacenOrigenId(e.target.value)}
              >
                {almacenes.map((a) => (
                  <MenuItem key={a.id_almacen} value={a.id_almacen}>
                    {a.nombre_almacen}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                select
                fullWidth
                required
                label="Almacén Destino"
                value={almacenDestinoId}
                onChange={(e) => setAlmacenDestinoId(e.target.value)}
              >
                {almacenes.map((a) => (
                  <MenuItem key={a.id_almacen} value={a.id_almacen}>
                    {a.nombre_almacen}
                  </MenuItem>
                ))}
              </TextField>
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                select
                fullWidth
                required
                label="Producto"
                value={productoId}
                onChange={(e) => setProductoId(e.target.value)}
              >
                {productos.map((p) => (
                  <MenuItem key={p.id_producto} value={p.id_producto}>
                    {p.sku ? `${p.sku} — ` : ''}
                    {p.nombre_producto}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                fullWidth
                label="Cantidad"
                inputMode="decimal"
                value={cantidadDespacho}
                onChange={(e) => setCantidadDespacho(e.target.value)}
              />
            </Stack>
            <TextField
              select
              label="Ámbito"
              value={ambito}
              onChange={(e) => setAmbito(e.target.value as AmbitoCompra)}
            >
              <MenuItem value="FISCAL">Fiscal</MenuItem>
              <MenuItem value="GERENCIAL">Gerencial</MenuItem>
            </TextField>
            <TextField
              label="Observaciones"
              value={observaciones}
              onChange={(e) => setObservaciones(e.target.value)}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDespachoOpen(false)}>Cancelar</Button>
          <Button variant="contained" onClick={() => despacharMutation.mutate()} disabled={despacharMutation.isPending}>
            Confirmar Despacho
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Recibir */}
      <Dialog
        open={Boolean(recibirTarget)}
        onClose={() => {
          setRecibirTarget(null);
          setRecibirErr('');
        }}
        fullWidth
        maxWidth="md"
      >
        <DialogTitle>Recibir Transferencia {recibirTarget?.numero}</DialogTitle>
        <DialogContent>
          {recibirTarget && (
            <Stack spacing={2} sx={{ mt: 1 }}>
              {recibirErr && (
                <Alert severity="error" onClose={() => setRecibirErr('')}>
                  {recibirErr}
                </Alert>
              )}
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Producto</TableCell>
                    <TableCell align="right">Despachado</TableCell>
                    <TableCell align="right">Cantidad Recibida</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {recibirTarget.detalles.map((d) => (
                    <TableRow key={d.id_detalle}>
                      <TableCell>{d.producto_nombre || d.id_producto}</TableCell>
                      <TableCell align="right">{formatoDecimal(d.cantidad_despachada)}</TableCell>
                      <TableCell align="right">
                        <TextField
                          size="small"
                          inputMode="decimal"
                          value={cantidadesMap[d.id_detalle] ?? d.cantidad_despachada}
                          onChange={(e) =>
                            setCantidadesMap((prev) => ({ ...prev, [d.id_detalle]: e.target.value }))
                          }
                        />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              <TextField
                label="Observaciones recepción / mermas"
                value={obsRecepcion}
                onChange={(e) => setObsRecepcion(e.target.value)}
              />
            </Stack>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRecibirTarget(null)}>Cerrar</Button>
          <Button variant="contained" onClick={() => recibirMutation.mutate()} disabled={recibirMutation.isPending}>
            Confirmar Recepción
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
