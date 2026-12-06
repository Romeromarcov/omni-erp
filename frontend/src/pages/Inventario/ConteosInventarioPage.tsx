import { useContext, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Button,
  Chip,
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
import FactCheckOutlined from '@mui/icons-material/FactCheckOutlined';
import QrCodeScannerOutlined from '@mui/icons-material/QrCodeScannerOutlined';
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
import { almacenesKeys, inventarioKeys } from '../../lib/queryKeys';
import { almacenesService } from '../../services/almacenesService';
import type { AmbitoCompra } from '../../services/comprasService';
import {
  conteosInventarioService,
  type ConteoInventario,
  type TipoConteoInventario,
} from '../../services/supplyChainService';
import { mensajeDeError } from '../../utils/api';
import { getEmpresaId } from '../../utils/empresa';
import { useOnlineStatus } from '../../hooks/useOnlineStatus';
import {
  enqueueDomainOutbox,
  isTransientOfflineError,
  runWithIdempotencyKey,
  useDomainOutbox,
} from '../../lib/domainOutbox';
import { newIdempotencyKey } from '../../lib/idempotency';

export default function ConteosInventarioPage() {
  const feedback = useContext(FeedbackContext);
  const queryClient = useQueryClient();
  const empresaId = getEmpresaId() || '';
  const online = useOnlineStatus();
  const { pending: conteoPending, conflicts: conteoConflicts } = useDomainOutbox({
    domain: 'inventario',
    empresaId,
  });

  const [estadoFiltro, setEstadoFiltro] = useState('');
  const [ambitoFiltro, setAmbitoFiltro] = useState('');
  const [page, setPage] = useState(1);
  const [bannerErr, setBannerErr] = useState('');

  // Nuevo conteo
  const [crearOpen, setCrearOpen] = useState(false);
  const [crearErr, setCrearErr] = useState('');
  const [idAlmacen, setIdAlmacen] = useState('');
  const [tipoConteo, setTipoConteo] = useState<TipoConteoInventario>('CICLICO');
  const [ambito, setAmbito] = useState<AmbitoCompra>('FISCAL');
  const [observaciones, setObservaciones] = useState('');

  // Detalle / Escaneo
  const [seleccionado, setSeleccionado] = useState<ConteoInventario | null>(null);
  const [detalleErr, setDetalleErr] = useState('');
  const [codigoScan, setCodigoScan] = useState('');
  const [cantidadScan, setCantidadScan] = useState('1.0000');
  const [modoScan, setModoScan] = useState<'INCREMENTAL' | 'REEMPLAZAR'>('INCREMENTAL');

  const { data: listResp, isLoading } = useQuery({
    queryKey: inventarioKeys.conteosInventario({
      estado: estadoFiltro || undefined,
      ambito: ambitoFiltro || undefined,
      page,
    }),
    queryFn: () =>
      conteosInventarioService.listPaginated({
        estado: estadoFiltro || undefined,
        ambito: ambitoFiltro || undefined,
        page,
      }),
  });

  const { data: almacenes = [] } = useQuery({
    queryKey: almacenesKeys.all(),
    queryFn: () => almacenesService.getAll(),
  });

  const conteos = listResp?.results ?? [];
  const count = listResp?.count ?? 0;

  const crearMutation = useMutation({
    mutationFn: () => {
      if (!idAlmacen) throw new Error('Seleccione un almacén.');
      return conteosInventarioService.create({
        id_empresa: empresaId || undefined,
        id_almacen: idAlmacen,
        tipo_conteo: tipoConteo,
        ambito,
        observaciones: observaciones.trim(),
      });
    },
    onSuccess: (created) => {
      setCrearOpen(false);
      setCrearErr('');
      setDetalleErr('');
      setSeleccionado(created);
      void queryClient.invalidateQueries({ queryKey: inventarioKeys.conteosInventarioAll() });
      feedback?.snackbar.success(`Conteo ${created.numero} creado.`);
    },
    onError: (err: unknown) => {
      setCrearErr(mensajeDeError(err, 'No se pudo crear la sesión de conteo.'));
    },
  });

  const escanearMutation = useMutation({
    networkMode: 'always',
    mutationFn: async () => {
      if (!seleccionado) throw new Error('Sin conteo activo.');
      if (!codigoScan.trim()) throw new Error('Ingrese código de barras, SKU o ID de producto.');
      if (D(cantidadScan).lt(D(0))) throw new Error('Cantidad inválida.');
      const payload = {
        codigo: codigoScan.trim(),
        cantidad: D(cantidadScan).toFixed(4),
        modo: modoScan,
      };
      const idempotencyKey = newIdempotencyKey();
      const endpoint = `/inventario/conteos-inventario/${seleccionado.id_conteo}/escanear/`;
      const encolarOffline = async () => {
        await enqueueDomainOutbox({
          idempotencyKey,
          domain: 'inventario',
          action: 'inventario_conteo_escanear',
          empresaId,
          endpoint,
          payload,
          label: `Conteo ${seleccionado.numero} · ${payload.codigo} (${payload.cantidad})`,
        });
        return { offlineQueued: true as const, codigo: payload.codigo };
      };
      if (!online) {
        return encolarOffline();
      }
      try {
        const linea = await runWithIdempotencyKey('inventario:conteo-escanear', idempotencyKey, () =>
          conteosInventarioService.escanear(seleccionado.id_conteo, payload),
        );
        return { offlineQueued: false as const, linea };
      } catch (err) {
        if (isTransientOfflineError(err)) {
          return encolarOffline();
        }
        throw err;
      }
    },
    onSuccess: (outcome) => {
      setCodigoScan('');
      setDetalleErr('');
      if (outcome.offlineQueued) {
        feedback?.snackbar.info(`Escaneo ${outcome.codigo} guardado en cola offline para sincronizar al reconectar.`);
        return;
      }
      const { linea } = outcome;
      if (seleccionado) {
        const idx = seleccionado.lineas.findIndex((l) => l.id_linea_conteo === linea.id_linea_conteo);
        const lineas =
          idx >= 0
            ? seleccionado.lineas.map((l) => (l.id_linea_conteo === linea.id_linea_conteo ? linea : l))
            : [...seleccionado.lineas, linea];
        setSeleccionado({ ...seleccionado, estado: 'EN_PROGRESO', lineas });
      }
      void queryClient.invalidateQueries({ queryKey: inventarioKeys.conteosInventarioAll() });
      feedback?.snackbar.success('Escaneo registrado.');
    },
    onError: (err: unknown) => {
      setDetalleErr(mensajeDeError(err, 'No se pudo registrar el escaneo.'));
    },
  });

  const enviarAprobMutation = useMutation({
    mutationFn: (id: string) => conteosInventarioService.enviarAprobacion(id),
    onSuccess: (upd) => {
      setDetalleErr('');
      setSeleccionado(upd);
      void queryClient.invalidateQueries({ queryKey: inventarioKeys.conteosInventarioAll() });
      feedback?.snackbar.success(`Conteo ${upd.numero} enviado a aprobación.`);
    },
    onError: (err: unknown) => setDetalleErr(mensajeDeError(err, 'Error enviando a aprobación.')),
  });

  const aprobarAplicarMutation = useMutation({
    mutationFn: (id: string) => conteosInventarioService.aprobarAplicar(id),
    onSuccess: (res) => {
      setDetalleErr('');
      setSeleccionado(res.conteo);
      void queryClient.invalidateQueries({ queryKey: inventarioKeys.conteosInventarioAll() });
      feedback?.snackbar.success(`Conteo aplicado (${res.ajustes_generados} ajustes generados).`);
    },
    onError: (err: unknown) => setDetalleErr(mensajeDeError(err, 'Error aplicando ajustes de conteo.')),
  });

  const anularMutation = useMutation({
    mutationFn: (id: string) => conteosInventarioService.anular(id),
    onSuccess: (upd) => {
      setDetalleErr('');
      setSeleccionado(upd);
      void queryClient.invalidateQueries({ queryKey: inventarioKeys.conteosInventarioAll() });
      feedback?.snackbar.success(`Conteo ${upd.numero} anulado.`);
    },
    onError: (err: unknown) => setDetalleErr(mensajeDeError(err, 'Error anulando conteo.')),
  });

  const columns: Column<ConteoInventario>[] = [
    { key: 'numero', header: 'Número', render: (c) => c.numero },
    { key: 'almacen', header: 'Almacén', render: (c) => c.almacen_nombre || c.id_almacen },
    { key: 'tipo', header: 'Tipo', render: (c) => c.tipo_conteo },
    { key: 'ambito', header: 'Ámbito', render: (c) => <AmbitoChip value={c.ambito} /> },
    { key: 'fecha', header: 'Fecha', render: (c) => c.fecha_conteo },
    { key: 'estado', header: 'Estado', render: (c) => <StatusChip value={c.estado} /> },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (c) => (
        <Button size="small" variant="outlined" onClick={() => setSeleccionado(c)}>
          Capturar / Ver
        </Button>
      ),
    },
  ];

  const editable = seleccionado?.estado === 'BORRADOR' || seleccionado?.estado === 'EN_PROGRESO';

  return (
    <PageContainer>
      <PageHeader
        title="Conteo Cíclico y Toma Física Dual"
        subtitle="Sesiones de conteo físico con captura por código de barras y ajuste dual FISCAL / GERENCIAL."
        actions={
          <Button
            variant="contained"
            startIcon={<FactCheckOutlined />}
            onClick={() => {
              setCrearErr('');
              setCrearOpen(true);
            }}
          >
            Nuevo Conteo Físico
          </Button>
        }
      />

      {bannerErr && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setBannerErr('')}>
          {bannerErr}
        </Alert>
      )}
      {conteoPending.length > 0 && (
        <Alert severity="info" sx={{ mb: 2 }} data-testid="conteo-outbox-pending">
          {`${conteoPending.length} escaneo(s) / movimiento(s) en cola offline pendiente(s) de sincronizar.`}
        </Alert>
      )}
      {conteoConflicts.length > 0 && (
        <Alert severity="warning" sx={{ mb: 2 }} data-testid="conteo-outbox-conflicts">
          {`${conteoConflicts.length} operación(es) offline requieren revisión o tienen conflicto.`}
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
          sx={{ minWidth: 190 }}
        >
          <MenuItem value="">Todos</MenuItem>
          <MenuItem value="BORRADOR">Borrador</MenuItem>
          <MenuItem value="EN_PROGRESO">En Progreso</MenuItem>
          <MenuItem value="PENDIENTE_APROBACION">Pendiente Aprobación</MenuItem>
          <MenuItem value="APLICADO">Aplicado</MenuItem>
          <MenuItem value="ANULADO">Anulado</MenuItem>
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
        rows={conteos}
        getRowKey={(c) => c.id_conteo}
        loading={isLoading}
        emptyMessage="No hay conteos de inventario registrados."
      />
      <Pagination page={page} count={count} pageSize={20} onChange={setPage} />

      {/* Diálogo Crear Conteo */}
      <Dialog open={crearOpen} onClose={() => setCrearOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Nuevo Conteo de Inventario</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {crearErr && <Alert severity="error">{crearErr}</Alert>}
            <TextField
              select
              required
              label="Almacén"
              value={idAlmacen}
              onChange={(e) => setIdAlmacen(e.target.value)}
            >
              {almacenes.map((a) => (
                <MenuItem key={a.id_almacen} value={a.id_almacen}>
                  {a.nombre_almacen}
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={2}>
              <TextField
                select
                fullWidth
                label="Tipo de Conteo"
                value={tipoConteo}
                onChange={(e) => setTipoConteo(e.target.value as TipoConteoInventario)}
              >
                <MenuItem value="CICLICO">Conteo Cíclico</MenuItem>
                <MenuItem value="TOTAL">Inventario General / Total</MenuItem>
                <MenuItem value="ALEATORIO">Muestreo Aleatorio</MenuItem>
              </TextField>
              <TextField
                select
                fullWidth
                label="Ámbito"
                value={ambito}
                onChange={(e) => setAmbito(e.target.value as AmbitoCompra)}
              >
                <MenuItem value="FISCAL">Fiscal</MenuItem>
                <MenuItem value="GERENCIAL">Gerencial</MenuItem>
              </TextField>
            </Stack>
            <TextField
              label="Observaciones"
              value={observaciones}
              onChange={(e) => setObservaciones(e.target.value)}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCrearOpen(false)}>Cancelar</Button>
          <Button variant="contained" onClick={() => crearMutation.mutate()} disabled={crearMutation.isPending}>
            Crear Conteo
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Captura / Aprobación */}
      <Dialog
        open={Boolean(seleccionado)}
        onClose={() => {
          setSeleccionado(null);
          setDetalleErr('');
        }}
        fullWidth
        maxWidth="md"
      >
        <DialogTitle>Conteo {seleccionado?.numero}</DialogTitle>
        <DialogContent>
          {seleccionado && (
            <Stack spacing={2} sx={{ mt: 1 }}>
              {detalleErr && (
                <Alert severity="error" onClose={() => setDetalleErr('')}>
                  {detalleErr}
                </Alert>
              )}
              <Stack direction="row" spacing={1} alignItems="center">
                <StatusChip value={seleccionado.estado} />
                <AmbitoChip value={seleccionado.ambito} />
                <Chip label={seleccionado.tipo_conteo} size="small" variant="outlined" />
              </Stack>

              {editable && (
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} alignItems="center">
                  <TextField
                    size="small"
                    label="Código de barras / SKU"
                    value={codigoScan}
                    onChange={(e) => setCodigoScan(e.target.value)}
                    fullWidth
                  />
                  <TextField
                    size="small"
                    label="Cantidad"
                    inputMode="decimal"
                    value={cantidadScan}
                    onChange={(e) => setCantidadScan(e.target.value)}
                    sx={{ minWidth: 120 }}
                  />
                  <TextField
                    select
                    size="small"
                    label="Modo"
                    value={modoScan}
                    onChange={(e) => setModoScan(e.target.value as 'INCREMENTAL' | 'REEMPLAZAR')}
                    sx={{ minWidth: 160 }}
                  >
                    <MenuItem value="INCREMENTAL">Sumar</MenuItem>
                    <MenuItem value="REEMPLAZAR">Reemplazar</MenuItem>
                  </TextField>
                  <Button
                    variant="contained"
                    startIcon={<QrCodeScannerOutlined />}
                    onClick={() => escanearMutation.mutate()}
                    disabled={escanearMutation.isPending}
                  >
                    Registrar Escaneo
                  </Button>
                </Stack>
              )}

              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Producto</TableCell>
                    <TableCell align="right">Sistema</TableCell>
                    <TableCell align="right">Contado</TableCell>
                    <TableCell align="right">Diferencia</TableCell>
                    <TableCell align="right">Valor Dif.</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {seleccionado.lineas.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={5} align="center">
                        Aún no hay productos capturados en este conteo.
                      </TableCell>
                    </TableRow>
                  ) : (
                    seleccionado.lineas.map((l) => (
                      <TableRow key={l.id_linea_conteo}>
                        <TableCell>{l.producto_nombre || l.producto_sku || l.id_producto}</TableCell>
                        <TableCell align="right">{formatoDecimal(l.cantidad_sistema)}</TableCell>
                        <TableCell align="right">{formatoDecimal(l.cantidad_contada)}</TableCell>
                        <TableCell align="right">{formatoDecimal(l.diferencia)}</TableCell>
                        <TableCell align="right">{formatoDecimal(l.valor_diferencia)}</TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </Stack>
          )}
        </DialogContent>
        <DialogActions>
          {editable && seleccionado && (
            <>
              <Button color="error" onClick={() => anularMutation.mutate(seleccionado.id_conteo)}>
                Anular
              </Button>
              <Button variant="outlined" onClick={() => enviarAprobMutation.mutate(seleccionado.id_conteo)}>
                Enviar a Aprobación
              </Button>
            </>
          )}
          {seleccionado?.estado === 'PENDIENTE_APROBACION' && (
            <>
              <Button color="error" onClick={() => anularMutation.mutate(seleccionado.id_conteo)}>
                Anular
              </Button>
              <Button
                variant="contained"
                color="success"
                onClick={() => aprobarAplicarMutation.mutate(seleccionado.id_conteo)}
                disabled={aprobarAplicarMutation.isPending}
              >
                Aprobar y Aplicar Ajustes
              </Button>
            </>
          )}
          <Button onClick={() => setSeleccionado(null)}>Cerrar</Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
