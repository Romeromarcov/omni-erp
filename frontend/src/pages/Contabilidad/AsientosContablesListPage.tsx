/**
 * Libro de asientos contables (workstream F + PR-10.5) — lista paginada con
 * filtros por estado, ámbito (FISCAL/GERENCIAL) y rango de fechas, más alta
 * interactiva de asientos contables manuales multi-línea.
 */
import { useContext, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import {
  Alert,
  Box,
  Button,
  Checkbox,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  IconButton,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import AddOutlined from '@mui/icons-material/AddOutlined';
import DeleteOutline from '@mui/icons-material/DeleteOutline';
import {
  contabilidadService,
  type AmbitoContable,
  type AsientoContable,
} from '../../services/contabilidadService';
import { contabilidadKeys } from '../../lib/queryKeys';
import { D, sumDecimals, toFixedStr } from '../../lib/decimal';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import Pagination from '../../components/Pagination';
import { PageContainer, PageHeader, DataTable, StatusChip } from '../../components/ui';
import type { Column } from '../../components/ui';

const PAGE_SIZE = 20;
const ESTADOS = ['BORRADOR', 'APROBADO', 'ANULADO'] as const;
const AMBITOS: AmbitoContable[] = ['FISCAL', 'GERENCIAL'];

interface LineaForm {
  key: number;
  id_cuenta_contable: string;
  id_centro_costo: string;
  descripcion_detalle: string;
  debe: string;
  haber: string;
}

const nuevaLineaVacia = (key: number): LineaForm => ({
  key,
  id_cuenta_contable: '',
  id_centro_costo: '',
  descripcion_detalle: '',
  debe: '0.00',
  haber: '0.00',
});

export default function AsientosContablesListPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const feedback = useContext(FeedbackContext);
  const empresaId = getEmpresaId() || '';

  const [page, setPage] = useState(1);
  const [estado, setEstado] = useState('');
  const [ambitoFiltro, setAmbitoFiltro] = useState<'' | AmbitoContable>('');
  const [fechaDesde, setFechaDesde] = useState('');
  const [fechaHasta, setFechaHasta] = useState('');

  // Modal de nuevo asiento manual
  const [modalOpen, setModalOpen] = useState(false);
  const [fechaManual, setFechaManual] = useState(() => new Date().toISOString().slice(0, 10));
  const [ambitoManual, setAmbitoManual] = useState<AmbitoContable>('FISCAL');
  const [diarioManual, setDiarioManual] = useState('');
  const [descripcionManual, setDescripcionManual] = useState('');
  const [aprobarManual, setAprobarManual] = useState(true);
  const [lineasManual, setLineasManual] = useState<LineaForm[]>([
    nuevaLineaVacia(1),
    nuevaLineaVacia(2),
  ]);
  const [nextLineaKey, setNextLineaKey] = useState(3);
  const [errorManual, setErrorManual] = useState('');

  const filtros = {
    estado,
    ...(ambitoFiltro ? { ambito: ambitoFiltro } : {}),
    fechaDesde,
    fechaHasta,
  };
  const { data, isLoading } = useQuery({
    queryKey: contabilidadKeys.asientos(page, filtros),
    queryFn: () => contabilidadService.getAsientosPaginated(page, PAGE_SIZE, filtros),
  });

  const { data: cuentas = [] } = useQuery({
    queryKey: contabilidadKeys.planCuentas(),
    queryFn: () => contabilidadService.getPlanCuentas(),
    enabled: modalOpen,
  });

  const { data: diarios = [] } = useQuery({
    queryKey: contabilidadKeys.diarios(),
    queryFn: () => contabilidadService.getDiarios(),
    enabled: modalOpen,
  });

  const { data: centrosCosto = [] } = useQuery({
    queryKey: contabilidadKeys.centrosCosto(),
    queryFn: () => contabilidadService.listCentrosCosto(),
    enabled: modalOpen,
  });

  const totalesManual = useMemo(() => {
    const totalDebe = sumDecimals(lineasManual.map((l) => l.debe || '0'));
    const totalHaber = sumDecimals(lineasManual.map((l) => l.haber || '0'));
    const diff = totalDebe.minus(totalHaber).abs();
    return {
      totalDebe,
      totalHaber,
      diff,
      cuadrado: totalDebe.gt(0) && diff.eq(0),
    };
  }, [lineasManual]);

  const crearManualMutation = useMutation({
    mutationFn: () =>
      contabilidadService.crearAsientoManual({
        ...(empresaId ? { id_empresa: empresaId } : {}),
        fecha_asiento: fechaManual,
        descripcion: descripcionManual.trim(),
        ambito: ambitoManual,
        id_diario: diarioManual || null,
        aprobar: aprobarManual,
        lineas: lineasManual.map((l) => ({
          id_cuenta_contable: l.id_cuenta_contable,
          debe: toFixedStr(D(l.debe || '0'), 2),
          haber: toFixedStr(D(l.haber || '0'), 2),
          descripcion_detalle: l.descripcion_detalle.trim(),
          id_centro_costo: l.id_centro_costo || null,
        })),
      }),
    onSuccess: (asiento) => {
      feedback?.snackbar.success(`Asiento manual ${asiento.numero_asiento} registrado.`);
      queryClient.invalidateQueries({ queryKey: contabilidadKeys.asientosAll() });
      setModalOpen(false);
    },
    onError: (err) => setErrorManual(mensajeDeError(err, 'No se pudo registrar el asiento manual.')),
  });

  const abrirNuevoManual = () => {
    setFechaManual(new Date().toISOString().slice(0, 10));
    setAmbitoManual('FISCAL');
    setDiarioManual('');
    setDescripcionManual('');
    setAprobarManual(true);
    setLineasManual([nuevaLineaVacia(1), nuevaLineaVacia(2)]);
    setNextLineaKey(3);
    setErrorManual('');
    setModalOpen(true);
  };

  const handleSubmitManual = (e: React.FormEvent) => {
    e.preventDefault();
    if (!descripcionManual.trim()) {
      setErrorManual('Ingrese una descripción para el asiento.');
      return;
    }
    if (lineasManual.length < 2) {
      setErrorManual('El asiento requiere al menos dos líneas.');
      return;
    }
    if (lineasManual.some((l) => !l.id_cuenta_contable)) {
      setErrorManual('Seleccione una cuenta contable en cada línea.');
      return;
    }
    if (!totalesManual.cuadrado) {
      setErrorManual('El total Debe debe coincidir con el total Haber y ser mayor a 0.');
      return;
    }
    setErrorManual('');
    crearManualMutation.mutate();
  };

  const asientos = data?.results ?? [];
  const count = data?.count ?? 0;

  const columns: Column<AsientoContable>[] = [
    {
      key: 'numero',
      header: t('contabilidad.asientos.numero'),
      render: (a) => (
        <Typography variant="body2" fontWeight={600}>
          {a.numero_asiento}
        </Typography>
      ),
    },
    { key: 'fecha', header: t('contabilidad.asientos.fecha'), render: (a) => a.fecha_asiento },
    {
      key: 'ambito',
      header: 'Ámbito',
      render: (a) => (
        <Chip
          size="small"
          label={a.ambito || 'FISCAL'}
          color={a.ambito === 'GERENCIAL' ? 'secondary' : 'primary'}
          variant="outlined"
        />
      ),
    },
    { key: 'descripcion', header: t('contabilidad.asientos.descripcion'), render: (a) => a.descripcion },
    {
      key: 'origen',
      header: t('contabilidad.asientos.origen'),
      render: (a) => a.nombre_modelo_origen || t('contabilidad.asientos.manual'),
    },
    {
      key: 'estado',
      header: t('contabilidad.asientos.estado'),
      render: (a) => <StatusChip value={a.estado_asiento} />,
    },
    {
      key: 'acciones',
      header: t('common.actions'),
      render: (a) => (
        <Button size="small" onClick={() => navigate(`/contabilidad/asientos/${a.id_asiento}`)}>
          {t('contabilidad.asientos.ver')}
        </Button>
      ),
    },
  ];

  return (
    <PageContainer>
      <PageHeader
        title={t('contabilidad.asientos.title')}
        subtitle={t('contabilidad.asientos.subtitle')}
        actions={
          <Button variant="contained" startIcon={<AddOutlined />} onClick={abrirNuevoManual}>
            Nuevo asiento manual
          </Button>
        }
      />
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mb: 2 }} flexWrap="wrap" useFlexGap>
        <TextField
          select
          size="small"
          label={t('contabilidad.asientos.estado')}
          value={estado}
          onChange={(e) => {
            setEstado(e.target.value);
            setPage(1);
          }}
          sx={{ minWidth: 160 }}
        >
          <MenuItem value="">{t('contabilidad.asientos.todos')}</MenuItem>
          {ESTADOS.map((e) => (
            <MenuItem key={e} value={e}>
              {e}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          size="small"
          label="Ámbito"
          value={ambitoFiltro}
          onChange={(e) => {
            setAmbitoFiltro(e.target.value as '' | AmbitoContable);
            setPage(1);
          }}
          sx={{ minWidth: 160 }}
        >
          <MenuItem value="">Todos</MenuItem>
          {AMBITOS.map((a) => (
            <MenuItem key={a} value={a}>
              {a}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          size="small"
          type="date"
          label={t('contabilidad.asientos.desde')}
          value={fechaDesde}
          InputLabelProps={{ shrink: true }}
          onChange={(e) => {
            setFechaDesde(e.target.value);
            setPage(1);
          }}
        />
        <TextField
          size="small"
          type="date"
          label={t('contabilidad.asientos.hasta')}
          value={fechaHasta}
          InputLabelProps={{ shrink: true }}
          onChange={(e) => {
            setFechaHasta(e.target.value);
            setPage(1);
          }}
        />
      </Stack>
      <DataTable
        columns={columns}
        rows={asientos}
        getRowKey={(a) => a.id_asiento}
        loading={isLoading}
        emptyMessage={t('contabilidad.asientos.empty')}
        onRowClick={(a) => navigate(`/contabilidad/asientos/${a.id_asiento}`)}
      />
      <Pagination page={page} count={count} pageSize={PAGE_SIZE} onChange={setPage} />

      <Dialog open={modalOpen} onClose={() => !crearManualMutation.isPending && setModalOpen(false)} fullWidth maxWidth="md">
        <DialogTitle>Nuevo asiento contable manual</DialogTitle>
        <form onSubmit={handleSubmitManual} noValidate>
          <DialogContent>
            {errorManual && (
              <Alert severity="error" sx={{ mb: 2 }}>
                {errorManual}
              </Alert>
            )}
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mb: 2, mt: 0.5 }}>
              <TextField
                type="date"
                size="small"
                label="Fecha"
                required
                value={fechaManual}
                onChange={(e) => setFechaManual(e.target.value)}
                InputLabelProps={{ shrink: true }}
              />
              <TextField
                select
                size="small"
                label="Ámbito"
                value={ambitoManual}
                onChange={(e) => setAmbitoManual(e.target.value as AmbitoContable)}
                sx={{ minWidth: 150 }}
              >
                {AMBITOS.map((a) => (
                  <MenuItem key={a} value={a}>
                    {a}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                select
                size="small"
                label="Diario (opcional)"
                value={diarioManual}
                onChange={(e) => setDiarioManual(e.target.value)}
                sx={{ minWidth: 200 }}
              >
                <MenuItem value="">Automático (Varios)</MenuItem>
                {diarios.map((d) => (
                  <MenuItem key={d.id_diario} value={d.id_diario}>
                    {d.codigo} — {d.nombre} ({d.ambito || 'FISCAL'})
                  </MenuItem>
                ))}
              </TextField>
            </Stack>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} alignItems="center" sx={{ mb: 2 }}>
              <TextField
                size="small"
                label="Descripción / glosa"
                required
                fullWidth
                value={descripcionManual}
                onChange={(e) => setDescripcionManual(e.target.value)}
              />
              <FormControlLabel
                control={<Checkbox checked={aprobarManual} onChange={(e) => setAprobarManual(e.target.checked)} />}
                label="Aprobar inmediatamente"
                sx={{ whiteSpace: 'nowrap' }}
              />
            </Stack>

            <Box sx={{ overflowX: 'auto' }}>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Cuenta contable</TableCell>
                    <TableCell>Centro de costo</TableCell>
                    <TableCell>Detalle</TableCell>
                    <TableCell align="right">Debe</TableCell>
                    <TableCell align="right">Haber</TableCell>
                    <TableCell />
                  </TableRow>
                </TableHead>
                <TableBody>
                  {lineasManual.map((linea, idx) => (
                    <TableRow key={linea.key}>
                      <TableCell sx={{ minWidth: 210 }}>
                        <TextField
                          select
                          size="small"
                          fullWidth
                          value={linea.id_cuenta_contable}
                          onChange={(e) =>
                            setLineasManual((prev) =>
                              prev.map((l, i) => (i === idx ? { ...l, id_cuenta_contable: e.target.value } : l)),
                            )
                          }
                        >
                          <MenuItem value="">Seleccione cuenta…</MenuItem>
                          {cuentas.filter((c) => c.activo).map((c) => (
                            <MenuItem key={c.id_cuenta_contable} value={c.id_cuenta_contable}>
                              {c.codigo_cuenta} — {c.nombre_cuenta}
                            </MenuItem>
                          ))}
                        </TextField>
                      </TableCell>
                      <TableCell sx={{ minWidth: 150 }}>
                        <TextField
                          select
                          size="small"
                          fullWidth
                          value={linea.id_centro_costo}
                          onChange={(e) =>
                            setLineasManual((prev) =>
                              prev.map((l, i) => (i === idx ? { ...l, id_centro_costo: e.target.value } : l)),
                            )
                          }
                        >
                          <MenuItem value="">—</MenuItem>
                          {centrosCosto.filter((c) => c.activo).map((c) => (
                            <MenuItem key={c.id_centro_costo} value={c.id_centro_costo}>
                              {c.codigo} — {c.nombre}
                            </MenuItem>
                          ))}
                        </TextField>
                      </TableCell>
                      <TableCell sx={{ minWidth: 150 }}>
                        <TextField
                          size="small"
                          fullWidth
                          value={linea.descripcion_detalle}
                          onChange={(e) =>
                            setLineasManual((prev) =>
                              prev.map((l, i) => (i === idx ? { ...l, descripcion_detalle: e.target.value } : l)),
                            )
                          }
                        />
                      </TableCell>
                      <TableCell sx={{ width: 115 }}>
                        <TextField
                          size="small"
                          type="number"
                          inputProps={{ min: 0, step: 0.01 }}
                          value={linea.debe}
                          onChange={(e) =>
                            setLineasManual((prev) =>
                              prev.map((l, i) => (i === idx ? { ...l, debe: e.target.value } : l)),
                            )
                          }
                        />
                      </TableCell>
                      <TableCell sx={{ width: 115 }}>
                        <TextField
                          size="small"
                          type="number"
                          inputProps={{ min: 0, step: 0.01 }}
                          value={linea.haber}
                          onChange={(e) =>
                            setLineasManual((prev) =>
                              prev.map((l, i) => (i === idx ? { ...l, haber: e.target.value } : l)),
                            )
                          }
                        />
                      </TableCell>
                      <TableCell>
                        <IconButton
                          size="small"
                          disabled={lineasManual.length <= 2}
                          onClick={() =>
                            setLineasManual((prev) => prev.filter((l) => l.key !== linea.key))
                          }
                        >
                          <DeleteOutline fontSize="small" />
                        </IconButton>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Box>

            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mt: 2 }}>
              <Button
                size="small"
                startIcon={<AddOutlined />}
                onClick={() => {
                  setLineasManual((prev) => [...prev, nuevaLineaVacia(nextLineaKey)]);
                  setNextLineaKey((k) => k + 1);
                }}
              >
                Agregar línea
              </Button>
              <Stack direction="row" spacing={2} alignItems="center">
                <Typography variant="body2">
                  Debe: <strong>{toFixedStr(totalesManual.totalDebe, 2)}</strong>
                </Typography>
                <Typography variant="body2">
                  Haber: <strong>{toFixedStr(totalesManual.totalHaber, 2)}</strong>
                </Typography>
                <Chip
                  size="small"
                  label={
                    totalesManual.cuadrado
                      ? 'Cuadrado'
                      : `Diferencia: ${toFixedStr(totalesManual.diff, 2)}`
                  }
                  color={totalesManual.cuadrado ? 'success' : 'warning'}
                />
              </Stack>
            </Stack>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setModalOpen(false)} disabled={crearManualMutation.isPending}>
              Cancelar
            </Button>
            <Button type="submit" variant="contained" disabled={crearManualMutation.isPending || !totalesManual.cuadrado}>
              {crearManualMutation.isPending ? 'Registrando…' : 'Registrar asiento'}
            </Button>
          </DialogActions>
        </form>
      </Dialog>
    </PageContainer>
  );
}
