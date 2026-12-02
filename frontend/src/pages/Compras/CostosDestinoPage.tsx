import { useContext, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Stack,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Tabs,
  TextField,
  Typography,
} from '@mui/material';
import AddOutlined from '@mui/icons-material/AddOutlined';
import CheckCircleOutlined from '@mui/icons-material/CheckCircleOutlined';
import Pagination from '../../components/Pagination';
import {
  AmbitoChip,
  DataTable,
  PageContainer,
  PageHeader,
  SectionTitle,
  StatusChip,
  type Column,
} from '../../components/ui';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { D, formatoDecimal } from '../../lib/decimal';
import { comprasKeys } from '../../lib/queryKeys';
import {
  costosDestinoService,
  threeWayMatchingService,
  type ConceptoCostoDestino,
  type CostoDestino,
  type MetodoProrrateoCostoDestino,
  type ThreeWayMatchingResponse,
} from '../../services/supplyChainService';
import type { AmbitoCompra } from '../../services/comprasService';
import { mensajeDeError } from '../../utils/api';

const METODOS_PRORRATEO: Array<{ value: MetodoProrrateoCostoDestino; label: string }> = [
  { value: 'VALOR', label: 'Por Valor (FOB / Compra)' },
  { value: 'CANTIDAD', label: 'Por Cantidad de Unidades' },
  { value: 'PESO', label: 'Por Peso (kg)' },
  { value: 'VOLUMEN', label: 'Por Volumen (m³)' },
];

const CONCEPTOS_COSTO: Array<{ value: ConceptoCostoDestino; label: string }> = [
  { value: 'FLETE', label: 'Flete Internacional / Nacional' },
  { value: 'SEGURO', label: 'Seguro de Carga' },
  { value: 'ARANCEL', label: 'Arancel / Derechos Aduanales' },
  { value: 'NACIONALIZACION', label: 'Gastos de Nacionalización / Aduana' },
  { value: 'ALMACENAJE_ADUANA', label: 'Almacenaje / Manejo Portuario' },
  { value: 'OTRO', label: 'Otro Costo en Destino' },
];

export default function CostosDestinoPage() {
  const feedback = useContext(FeedbackContext);
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<'LANDED' | 'THREE_WAY'>('LANDED');

  // Filtros Costos en Destino
  const [estadoFiltro, setEstadoFiltro] = useState('');
  const [ambitoFiltro, setAmbitoFiltro] = useState('');
  const [searchFiltro, setSearchFiltro] = useState('');
  const [page, setPage] = useState(1);
  const [bannerErr, setBannerErr] = useState('');

  // Crear Costo en Destino
  const [crearOpen, setCrearOpen] = useState(false);
  const [crearErr, setCrearErr] = useState('');
  const [idRecepcion, setIdRecepcion] = useState('');
  const [numeroDoc, setNumeroDoc] = useState('');
  const [fechaDoc, setFechaDoc] = useState('2026-12-01');
  const [metodoProrrateo, setMetodoProrrateo] = useState<MetodoProrrateoCostoDestino>('VALOR');
  const [ambito, setAmbito] = useState<AmbitoCompra>('FISCAL');
  const [nroExpediente, setNroExpediente] = useState('');
  const [observaciones, setObservaciones] = useState('');

  // Detalle / Líneas / Asignaciones
  const [seleccionado, setSeleccionado] = useState<CostoDestino | null>(null);
  const [detalleErr, setDetalleErr] = useState('');
  const [lineaConcepto, setLineaConcepto] = useState<ConceptoCostoDestino>('FLETE');
  const [lineaDesc, setLineaDesc] = useState('');
  const [lineaMonto, setLineaMonto] = useState('0.00');

  // 3-Way Matching
  const [facturaId, setFacturaId] = useState('');
  const [tolCant, setTolCant] = useState('0.00');
  const [tolPrec, setTolPrec] = useState('1.00');
  const [matchingRes, setMatchingRes] = useState<ThreeWayMatchingResponse | null>(null);
  const [matchingErr, setMatchingErr] = useState('');

  const { data: listResp, isLoading } = useQuery({
    queryKey: comprasKeys.costosDestino({
      estado: estadoFiltro || undefined,
      ambito: ambitoFiltro || undefined,
      search: searchFiltro || undefined,
      page,
    }),
    queryFn: () =>
      costosDestinoService.listPaginated({
        estado: estadoFiltro || undefined,
        ambito: ambitoFiltro || undefined,
        search: searchFiltro || undefined,
        page,
      }),
  });

  const { data: recepciones = [] } = useQuery({
    queryKey: comprasKeys.recepcionesMercanciaAll(),
    queryFn: () => threeWayMatchingService.listarRecepcionesMercancia(),
  });

  const { data: facturasCompra = [] } = useQuery({
    queryKey: comprasKeys.facturasCompraAll(),
    queryFn: () => threeWayMatchingService.listarFacturasCompra(),
  });

  const costos = listResp?.results ?? [];
  const count = listResp?.count ?? 0;

  const refreshSelectedFromCache = (updated?: CostoDestino) => {
    void queryClient.invalidateQueries({ queryKey: comprasKeys.costosDestinoAll() });
    if (updated) setSeleccionado(updated);
  };

  const crearMutation = useMutation({
    mutationFn: () => {
      if (!idRecepcion) throw new Error('Seleccione una recepción de mercancía.');
      if (!numeroDoc.trim()) throw new Error('El número de documento es requerido.');
      return costosDestinoService.create({
        id_recepcion: idRecepcion,
        numero_documento: numeroDoc.trim(),
        fecha: fechaDoc,
        metodo_prorrateo: metodoProrrateo,
        ambito,
        nro_expediente_impor: nroExpediente.trim(),
        observaciones: observaciones.trim(),
      });
    },
    onSuccess: (created) => {
      setCrearOpen(false);
      setCrearErr('');
      refreshSelectedFromCache(created);
      feedback?.snackbar.success(`Costo en destino ${created.numero_documento} creado.`);
    },
    onError: (err: unknown) => {
      setCrearErr(mensajeDeError(err, 'No se pudo crear el costo en destino.'));
    },
  });

  const agregarLineaMutation = useMutation({
    mutationFn: () => {
      if (!seleccionado) throw new Error('Sin costo seleccionado.');
      if (!lineaDesc.trim()) throw new Error('La descripción es requerida.');
      if (D(lineaMonto).lte(D(0))) throw new Error('El monto debe ser mayor a cero.');
      return costosDestinoService.agregarLinea({
        id_costo_destino: seleccionado.id_costo_destino,
        concepto: lineaConcepto,
        descripcion: lineaDesc.trim(),
        monto: D(lineaMonto).toFixed(4),
      });
    },
    onSuccess: (nuevaLinea) => {
      setLineaDesc('');
      setLineaMonto('0.00');
      setDetalleErr('');
      if (seleccionado) {
        const lineas = [...seleccionado.lineas, nuevaLinea];
        const total = lineas.reduce((acc, l) => acc.plus(D(l.monto)), D(0)).toFixed(4);
        setSeleccionado({ ...seleccionado, lineas, monto_total: total });
      }
      void queryClient.invalidateQueries({ queryKey: comprasKeys.costosDestinoAll() });
      feedback?.snackbar.success('Línea agregada.');
    },
    onError: (err: unknown) => {
      setDetalleErr(mensajeDeError(err, 'No se pudo agregar la línea de costo.'));
    },
  });

  const aplicarMutation = useMutation({
    mutationFn: (id: string) => costosDestinoService.aplicar(id),
    onSuccess: (res) => {
      setDetalleErr('');
      refreshSelectedFromCache(res.costo_destino);
      feedback?.snackbar.success(`Prorrateo aplicado (${res.productos_revaluados?.length ?? 0} productos revaluados).`);
    },
    onError: (err: unknown) => {
      setDetalleErr(mensajeDeError(err, 'No se pudo aplicar el prorrateo.'));
    },
  });

  const anularMutation = useMutation({
    mutationFn: (id: string) => costosDestinoService.anular(id),
    onSuccess: (res) => {
      setDetalleErr('');
      refreshSelectedFromCache(res);
      feedback?.snackbar.success(`Costo en destino ${res.numero_documento} anulado.`);
    },
    onError: (err: unknown) => {
      setDetalleErr(mensajeDeError(err, 'No se pudo anular el costo en destino.'));
    },
  });

  const validar3WayMutation = useMutation({
    mutationFn: () => {
      if (!facturaId) throw new Error('Seleccione una factura de compra.');
      return threeWayMatchingService.validar(facturaId, {
        tolerancia_cantidad_pct: D(tolCant).toFixed(2),
        tolerancia_precio_pct: D(tolPrec).toFixed(2),
      });
    },
    onSuccess: (res) => {
      setMatchingErr('');
      setMatchingRes(res);
    },
    onError: (err: unknown) => {
      setMatchingErr(mensajeDeError(err, 'No se pudo ejecutar la validación 3-Way Matching.'));
    },
  });

  const columns: Column<CostoDestino>[] = [
    { key: 'numero', header: 'Documento', render: (c) => c.numero_documento },
    { key: 'fecha', header: 'Fecha', render: (c) => c.fecha },
    { key: 'metodo', header: 'Prorrateo', render: (c) => c.metodo_prorrateo },
    { key: 'ambito', header: 'Ámbito', render: (c) => <AmbitoChip value={c.ambito} /> },
    { key: 'total', header: 'Monto Total', align: 'right', render: (c) => formatoDecimal(c.monto_total) },
    { key: 'estado', header: 'Estado', render: (c) => <StatusChip value={c.estado} /> },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (c) => (
        <Button size="small" variant="outlined" onClick={() => setSeleccionado(c)}>
          Ver / Gestionar
        </Button>
      ),
    },
  ];

  return (
    <PageContainer>
      <PageHeader
        title="Costos en Destino y 3-Way Matching"
        subtitle="Prorrateo de fletes/aduanas (Landed Costs) y validación cruzada OC ↔ Recepción ↔ Factura."
        actions={
          tab === 'LANDED' && (
            <Button
              variant="contained"
              startIcon={<AddOutlined />}
              onClick={() => {
                setCrearErr('');
                setCrearOpen(true);
              }}
            >
              Nuevo Costo en Destino
            </Button>
          )
        }
      />

      {bannerErr && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setBannerErr('')}>
          {bannerErr}
        </Alert>
      )}

      <Tabs value={tab} onChange={(_, v: 'LANDED' | 'THREE_WAY') => setTab(v)} sx={{ mb: 3 }}>
        <Tab label="Costos en Destino (Landed Costs)" value="LANDED" />
        <Tab label="3-Way Matching" value="THREE_WAY" />
      </Tabs>

      {tab === 'LANDED' ? (
        <>
          <Stack direction="row" spacing={1.5} flexWrap="wrap" useFlexGap sx={{ mb: 3 }}>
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
              <MenuItem value="BORRADOR">Borrador</MenuItem>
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
            <TextField
              size="small"
              label="Buscar documento o expediente"
              value={searchFiltro}
              onChange={(e) => {
                setSearchFiltro(e.target.value);
                setPage(1);
              }}
            />
          </Stack>

          <DataTable
            columns={columns}
            rows={costos}
            getRowKey={(c) => c.id_costo_destino}
            loading={isLoading}
            emptyMessage="No hay costos en destino registrados."
          />
          <Pagination page={page} count={count} pageSize={20} onChange={setPage} />
        </>
      ) : (
        <Stack spacing={3}>
          <Card sx={{ p: 3 }}>
            <SectionTitle>Validación Cruzada 3-Way Matching (OC ↔ Recepción ↔ Factura)</SectionTitle>
            {matchingErr && (
              <Alert severity="error" sx={{ mb: 2 }} onClose={() => setMatchingErr('')}>
                {matchingErr}
              </Alert>
            )}
            <Box
              sx={{
                display: 'grid',
                gridTemplateColumns: { xs: '1fr', sm: '2fr 1fr 1fr' },
                gap: 2,
                mb: 2,
              }}
            >
              <TextField
                select
                required
                label="Factura de Compra"
                value={facturaId}
                onChange={(e) => setFacturaId(e.target.value)}
              >
                {facturasCompra.map((f) => (
                  <MenuItem key={f.id_factura_compra} value={f.id_factura_compra}>
                    {f.numero_factura} — {formatoDecimal(f.monto_total)}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label="Tolerancia Cantidad (%)"
                inputMode="decimal"
                value={tolCant}
                onChange={(e) => setTolCant(e.target.value)}
              />
              <TextField
                label="Tolerancia Precio (%)"
                inputMode="decimal"
                value={tolPrec}
                onChange={(e) => setTolPrec(e.target.value)}
              />
            </Box>
            <Button
              variant="contained"
              startIcon={<CheckCircleOutlined />}
              onClick={() => validar3WayMutation.mutate()}
              disabled={validar3WayMutation.isPending}
            >
              Validar 3-Way Matching
            </Button>
          </Card>

          {matchingRes && (
            <Card sx={{ p: 3 }}>
              <Stack direction="row" spacing={1.5} alignItems="center" sx={{ mb: 2 }}>
                <Typography variant="h6">Factura {matchingRes.numero_factura}</Typography>
                <Chip
                  label={matchingRes.estado}
                  color={matchingRes.aprobable_automaticamente ? 'success' : 'warning'}
                />
              </Stack>
              {matchingRes.discrepancias.length > 0 ? (
                <Alert severity="warning" sx={{ mb: 2 }}>
                  {matchingRes.discrepancias.join(' · ')}
                </Alert>
              ) : (
                <Alert severity="success" sx={{ mb: 2 }}>
                  Aprobable automáticamente: cantidades y precios conformes dentro de tolerancia.
                </Alert>
              )}
              {matchingRes.comparativo_productos.length > 0 && (
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Producto</TableCell>
                      <TableCell align="right">Cant. OC</TableCell>
                      <TableCell align="right">Cant. Recibida</TableCell>
                      <TableCell align="right">Cant. Facturada</TableCell>
                      <TableCell align="right">PU OC</TableCell>
                      <TableCell align="right">PU Factura</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {matchingRes.comparativo_productos.map((it) => (
                      <TableRow key={it.id_producto}>
                        <TableCell>{it.producto}</TableCell>
                        <TableCell align="right">{formatoDecimal(it.cantidad_oc)}</TableCell>
                        <TableCell align="right">{formatoDecimal(it.cantidad_recibida)}</TableCell>
                        <TableCell align="right">{formatoDecimal(it.cantidad_facturada)}</TableCell>
                        <TableCell align="right">{formatoDecimal(it.precio_unitario_oc)}</TableCell>
                        <TableCell align="right">{formatoDecimal(it.precio_unitario_factura)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </Card>
          )}
        </Stack>
      )}

      {/* Diálogo Crear Costo en Destino */}
      <Dialog open={crearOpen} onClose={() => setCrearOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Nuevo Costo en Destino</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {crearErr && <Alert severity="error">{crearErr}</Alert>}
            <TextField
              select
              required
              label="Recepción de Mercancía"
              value={idRecepcion}
              onChange={(e) => setIdRecepcion(e.target.value)}
            >
              {recepciones.map((r) => (
                <MenuItem key={r.id_recepcion} value={r.id_recepcion}>
                  {r.fecha_recepcion} — {formatoDecimal(r.monto_total)}
                </MenuItem>
              ))}
            </TextField>
            <Stack direction="row" spacing={2}>
              <TextField
                fullWidth
                required
                label="Número Documento"
                value={numeroDoc}
                onChange={(e) => setNumeroDoc(e.target.value)}
              />
              <TextField
                fullWidth
                type="date"
                label="Fecha"
                InputLabelProps={{ shrink: true }}
                value={fechaDoc}
                onChange={(e) => setFechaDoc(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={2}>
              <TextField
                select
                fullWidth
                label="Método Prorrateo"
                value={metodoProrrateo}
                onChange={(e) => setMetodoProrrateo(e.target.value as MetodoProrrateoCostoDestino)}
              >
                {METODOS_PRORRATEO.map((m) => (
                  <MenuItem key={m.value} value={m.value}>
                    {m.label}
                  </MenuItem>
                ))}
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
              label="Nro. Expediente Importación"
              value={nroExpediente}
              onChange={(e) => setNroExpediente(e.target.value)}
            />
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
            Crear Costo
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Detalle / Líneas / Prorrateo */}
      <Dialog
        open={Boolean(seleccionado)}
        onClose={() => {
          setSeleccionado(null);
          setDetalleErr('');
        }}
        fullWidth
        maxWidth="md"
      >
        <DialogTitle>
          Costo en Destino {seleccionado?.numero_documento} — Total: {formatoDecimal(seleccionado?.monto_total ?? '0')}
        </DialogTitle>
        <DialogContent>
          {seleccionado && (
            <Stack spacing={2.5} sx={{ mt: 1 }}>
              {detalleErr && (
                <Alert severity="error" onClose={() => setDetalleErr('')}>
                  {detalleErr}
                </Alert>
              )}
              <Stack direction="row" spacing={1} alignItems="center">
                <StatusChip value={seleccionado.estado} />
                <AmbitoChip value={seleccionado.ambito} />
                <Chip label={`Método: ${seleccionado.metodo_prorrateo}`} size="small" variant="outlined" />
              </Stack>

              {seleccionado.estado === 'BORRADOR' && (
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} alignItems="center">
                  <TextField
                    select
                    size="small"
                    label="Concepto"
                    value={lineaConcepto}
                    onChange={(e) => setLineaConcepto(e.target.value as ConceptoCostoDestino)}
                    sx={{ minWidth: 200 }}
                  >
                    {CONCEPTOS_COSTO.map((c) => (
                      <MenuItem key={c.value} value={c.value}>
                        {c.label}
                      </MenuItem>
                    ))}
                  </TextField>
                  <TextField
                    size="small"
                    label="Descripción línea"
                    value={lineaDesc}
                    onChange={(e) => setLineaDesc(e.target.value)}
                    fullWidth
                  />
                  <TextField
                    size="small"
                    label="Monto"
                    inputMode="decimal"
                    value={lineaMonto}
                    onChange={(e) => setLineaMonto(e.target.value)}
                    sx={{ minWidth: 130 }}
                  />
                  <Button
                    variant="outlined"
                    onClick={() => agregarLineaMutation.mutate()}
                    disabled={agregarLineaMutation.isPending}
                  >
                    Agregar Línea
                  </Button>
                </Stack>
              )}

              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Concepto</TableCell>
                    <TableCell>Descripción</TableCell>
                    <TableCell align="right">Monto</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {seleccionado.lineas.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={3} align="center">
                        Sin líneas registradas.
                      </TableCell>
                    </TableRow>
                  ) : (
                    seleccionado.lineas.map((l) => (
                      <TableRow key={l.id_linea_costo_destino}>
                        <TableCell>{l.concepto_display || l.concepto}</TableCell>
                        <TableCell>{l.descripcion}</TableCell>
                        <TableCell align="right">{formatoDecimal(l.monto)}</TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>

              {seleccionado.asignaciones.length > 0 && (
                <>
                  <SectionTitle>Asignación Prorrateada al Inventario</SectionTitle>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>Producto</TableCell>
                        <TableCell align="right">% Prorrateo</TableCell>
                        <TableCell align="right">Adicional Total</TableCell>
                        <TableCell align="right">Costo Nuevo</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {seleccionado.asignaciones.map((a) => (
                        <TableRow key={a.id_asignacion}>
                          <TableCell>{a.producto_nombre || a.id_producto}</TableCell>
                          <TableCell align="right">{formatoDecimal(a.porcentaje_prorrateo)}%</TableCell>
                          <TableCell align="right">{formatoDecimal(a.costo_adicional_total)}</TableCell>
                          <TableCell align="right">{formatoDecimal(a.costo_unitario_nuevo)}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </>
              )}
            </Stack>
          )}
        </DialogContent>
        <DialogActions>
          {seleccionado?.estado === 'BORRADOR' && (
            <>
              <Button
                color="error"
                onClick={() => anularMutation.mutate(seleccionado.id_costo_destino)}
                disabled={anularMutation.isPending}
              >
                Anular
              </Button>
              <Button
                variant="contained"
                color="success"
                onClick={() => aplicarMutation.mutate(seleccionado.id_costo_destino)}
                disabled={aplicarMutation.isPending}
              >
                Aplicar Prorrateo
              </Button>
            </>
          )}
          <Button onClick={() => setSeleccionado(null)}>Cerrar</Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
