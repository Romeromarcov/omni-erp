import { useContext, useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Stack,
  Tab,
  Tabs,
  TextField,
} from '@mui/material';
import AccountBalanceWalletOutlined from '@mui/icons-material/AccountBalanceWalletOutlined';
import AddOutlined from '@mui/icons-material/AddOutlined';
import CalculateOutlined from '@mui/icons-material/CalculateOutlined';
import Inventory2Outlined from '@mui/icons-material/Inventory2Outlined';
import TrendingDownOutlined from '@mui/icons-material/TrendingDownOutlined';
import {
  DataTable,
  KpiCard,
  PageContainer,
  PageHeader,
  StatusChip,
  type Column,
} from '../../components/ui';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { D, formatoDecimal, toFixedStr } from '../../lib/decimal';
import { contabilidadKeys } from '../../lib/queryKeys';
import {
  contabilidadService,
  type ActivoFijo,
  type DepreciacionActivo,
} from '../../services/contabilidadService';
import { mensajeDeError } from '../../utils/api';
import { getEmpresaId } from '../../utils/empresa';

function hoyIso(): string {
  return new Date().toISOString().slice(0, 10);
}

export default function ActivosFijosPage() {
  const feedback = useContext(FeedbackContext);
  const queryClient = useQueryClient();
  const empresaId = getEmpresaId() || '';

  const hoy = new Date();
  const [tab, setTab] = useState<'ACTIVOS' | 'HISTORIAL'>('ACTIVOS');
  const [estadoFiltro, setEstadoFiltro] = useState('');
  const [bannerErr, setBannerErr] = useState('');

  // Modal nuevo activo fijo
  const [crearOpen, setCrearOpen] = useState(false);
  const [codigo, setCodigo] = useState('');
  const [nombre, setNombre] = useState('');
  const [descripcion, setDescripcion] = useState('');
  const [fechaAdq, setFechaAdq] = useState(hoyIso());
  const [fechaInicioDep, setFechaInicioDep] = useState(hoyIso());
  const [costoAdq, setCostoAdq] = useState('');
  const [valorResidual, setValorResidual] = useState('0.00');
  const [vidaUtilMeses, setVidaUtilMeses] = useState('36');
  const [ctaActivoId, setCtaActivoId] = useState('');
  const [ctaDepAcumId, setCtaDepAcumId] = useState('');
  const [ctaGastoDepId, setCtaGastoDepId] = useState('');

  // Modal ejecutar depreciación mensual
  const [depOpen, setDepOpen] = useState(false);
  const [depAnio, setDepAnio] = useState(String(hoy.getFullYear()));
  const [depMes, setDepMes] = useState(String(hoy.getMonth() + 1));

  // Modal dar de baja
  const [bajaTarget, setBajaTarget] = useState<ActivoFijo | null>(null);
  const [motivoBaja, setMotivoBaja] = useState('');

  const { data: activos = [], isLoading: cargandoActivos } = useQuery({
    queryKey: contabilidadKeys.activosFijos(empresaId, estadoFiltro),
    queryFn: () => contabilidadService.listActivosFijos(estadoFiltro || undefined),
    enabled: Boolean(empresaId),
  });

  const { data: depreciaciones = [], isLoading: cargandoDepreciaciones } = useQuery({
    queryKey: contabilidadKeys.depreciacionesAll(),
    queryFn: () => contabilidadService.listDepreciacionesActivo(),
    enabled: Boolean(empresaId),
  });

  const { data: planCuentas = [] } = useQuery({
    queryKey: contabilidadKeys.planCuentas(),
    queryFn: () => contabilidadService.getPlanCuentas(),
    enabled: Boolean(empresaId),
  });

  const cuentasImputables = useMemo(
    () => planCuentas.filter((c) => c.activo && c.es_imputable !== false),
    [planCuentas],
  );

  const resumen = useMemo(() => {
    let bruto = D('0');
    let acum = D('0');
    let neto = D('0');
    for (const a of activos) {
      bruto = bruto.plus(D(a.costo_adquisicion));
      acum = acum.plus(D(a.depreciacion_acumulada));
      neto = neto.plus(D(a.valor_en_libros));
    }
    return {
      cantidad: activos.length,
      bruto: toFixedStr(bruto, 2),
      acum: toFixedStr(acum, 2),
      neto: toFixedStr(neto, 2),
    };
  }, [activos]);

  const crearMutation = useMutation({
    mutationFn: () =>
      contabilidadService.createActivoFijo({
        id_empresa: empresaId,
        codigo: codigo.trim(),
        nombre: nombre.trim(),
        descripcion: descripcion.trim(),
        fecha_adquisicion: fechaAdq,
        fecha_inicio_depreciacion: fechaInicioDep,
        costo_adquisicion: costoAdq,
        valor_residual: valorResidual || '0.00',
        vida_util_meses: Number(vidaUtilMeses),
        metodo_depreciacion: 'LINEAL',
        cuenta_activo: ctaActivoId,
        cuenta_depreciacion_acumulada: ctaDepAcumId,
        cuenta_gasto_depreciacion: ctaGastoDepId,
        ambito: 'FISCAL',
      }),
    onSuccess: (creado) => {
      setCrearOpen(false);
      setBannerErr('');
      setCodigo('');
      setNombre('');
      setDescripcion('');
      setCostoAdq('');
      void queryClient.invalidateQueries({ queryKey: contabilidadKeys.activosFijosAll() });
      feedback?.snackbar.success(`Activo fijo ${creado.codigo} registrado.`);
    },
    onError: (err: unknown) => {
      setBannerErr(mensajeDeError(err, 'No se pudo registrar el activo fijo.'));
    },
  });

  const depreciarMutation = useMutation({
    mutationFn: () =>
      contabilidadService.ejecutarDepreciacionMensual({
        id_empresa: empresaId,
        anio: Number(depAnio),
        mes: Number(depMes),
      }),
    onSuccess: (res) => {
      setDepOpen(false);
      setBannerErr('');
      void queryClient.invalidateQueries({ queryKey: contabilidadKeys.activosFijosAll() });
      void queryClient.invalidateQueries({ queryKey: contabilidadKeys.depreciacionesAll() });
      void queryClient.invalidateQueries({ queryKey: contabilidadKeys.asientosAll() });
      feedback?.snackbar.success(
        `Depreciación ${res.anio}-${String(res.mes).padStart(2, '0')}: ${res.activos_depreciados} activos (${formatoDecimal(res.monto_total)}).`,
      );
    },
    onError: (err: unknown) => {
      setBannerErr(mensajeDeError(err, 'No se pudo ejecutar la depreciación mensual.'));
    },
  });

  const bajaMutation = useMutation({
    mutationFn: (vars: { id: string; motivo: string }) =>
      contabilidadService.darDeBajaActivoFijo(vars.id, vars.motivo),
    onSuccess: (upd) => {
      setBajaTarget(null);
      setMotivoBaja('');
      setBannerErr('');
      void queryClient.invalidateQueries({ queryKey: contabilidadKeys.activosFijosAll() });
      feedback?.snackbar.success(`Activo ${upd.codigo} dado de baja.`);
    },
    onError: (err: unknown) => {
      setBannerErr(mensajeDeError(err, 'No se pudo dar de baja el activo fijo.'));
    },
  });

  const activoColumns: Column<ActivoFijo>[] = [
    { key: 'codigo', header: 'Código', render: (a) => a.codigo },
    { key: 'nombre', header: 'Nombre', render: (a) => a.nombre },
    { key: 'fecha', header: 'Inicio Dep.', render: (a) => a.fecha_inicio_depreciacion },
    { key: 'vida', header: 'Vida (m)', align: 'right', render: (a) => String(a.vida_util_meses) },
    { key: 'costo', header: 'Costo Adq.', align: 'right', render: (a) => formatoDecimal(a.costo_adquisicion) },
    { key: 'dep', header: 'Dep. Acum.', align: 'right', render: (a) => formatoDecimal(a.depreciacion_acumulada) },
    { key: 'neto', header: 'Valor Neto', align: 'right', render: (a) => formatoDecimal(a.valor_en_libros) },
    { key: 'estado', header: 'Estado', render: (a) => <StatusChip value={a.estado} /> },
    {
      key: 'acciones',
      header: 'Acciones',
      align: 'right',
      render: (a) =>
        a.estado !== 'BAJA' ? (
          <Button
            size="small"
            color="warning"
            variant="outlined"
            onClick={() => {
              setMotivoBaja('');
              setBajaTarget(a);
            }}
          >
            Dar de Baja
          </Button>
        ) : null,
    },
  ];

  const depColumns: Column<DepreciacionActivo>[] = [
    {
      key: 'periodo',
      header: 'Período',
      render: (d) => `${d.anio}-${String(d.mes).padStart(2, '0')}`,
    },
    { key: 'activo', header: 'Activo', render: (d) => `${d.activo_codigo ?? ''} ${d.activo_nombre ?? ''}`.trim() },
    { key: 'monto', header: 'Monto Depreciado', align: 'right', render: (d) => formatoDecimal(d.monto_depreciado) },
    {
      key: 'acum',
      header: 'Acumulado Tras Cierre',
      align: 'right',
      render: (d) => formatoDecimal(d.depreciacion_acumulada_posterior),
    },
    { key: 'asiento', header: 'Asiento', render: (d) => d.asiento_numero || '—' },
  ];

  return (
    <PageContainer>
      <PageHeader
        title="Activos Fijos y Depreciación"
        subtitle="Control de activos fijos, método lineal, depreciación mensual automática e historial contable."
        actions={
          <Stack direction="row" spacing={1}>
            <Button
              variant="outlined"
              startIcon={<CalculateOutlined />}
              onClick={() => setDepOpen(true)}
            >
              Ejecutar Depreciación Mensual
            </Button>
            <Button
              variant="contained"
              startIcon={<AddOutlined />}
              onClick={() => setCrearOpen(true)}
            >
              Nuevo Activo Fijo
            </Button>
          </Stack>
        }
      />

      {bannerErr && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setBannerErr('')}>
          {bannerErr}
        </Alert>
      )}

      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))',
          gap: 2,
          mb: 3,
        }}
      >
        <KpiCard
          label="Activos Registrados"
          value={String(resumen.cantidad)}
          icon={<Inventory2Outlined />}
          tone="brand"
        />
        <KpiCard
          label="Costo Bruto"
          value={formatoDecimal(resumen.bruto)}
          icon={<AccountBalanceWalletOutlined />}
          tone="tint"
        />
        <KpiCard
          label="Depreciación Acumulada"
          value={formatoDecimal(resumen.acum)}
          icon={<TrendingDownOutlined />}
          tone="warning"
        />
        <KpiCard
          label="Valor en Libros"
          value={formatoDecimal(resumen.neto)}
          icon={<AccountBalanceWalletOutlined />}
          tone="success"
        />
      </Box>

      <Tabs value={tab} onChange={(_, v: 'ACTIVOS' | 'HISTORIAL') => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="Maestro de Activos Fijos" value="ACTIVOS" />
        <Tab label="Historial de Depreciaciones" value="HISTORIAL" />
      </Tabs>

      {tab === 'ACTIVOS' ? (
        <Stack spacing={2}>
          <Card sx={{ p: 2 }}>
            <TextField
              select
              size="small"
              label="Filtrar por estado"
              value={estadoFiltro}
              onChange={(e) => setEstadoFiltro(e.target.value)}
              sx={{ minWidth: 200 }}
            >
              <MenuItem value="">Todos</MenuItem>
              <MenuItem value="ACTIVO">Activo</MenuItem>
              <MenuItem value="DEPRECIADO">Depreciado</MenuItem>
              <MenuItem value="BAJA">Baja</MenuItem>
            </TextField>
          </Card>

          <DataTable
            columns={activoColumns}
            rows={activos}
            getRowKey={(a) => a.id_activo}
            loading={cargandoActivos}
            emptyMessage="No hay activos fijos registrados."
          />
        </Stack>
      ) : (
        <DataTable
          columns={depColumns}
          rows={depreciaciones}
          getRowKey={(d) => d.id_depreciacion}
          loading={cargandoDepreciaciones}
          emptyMessage="No hay corridas de depreciación registradas."
        />
      )}

      {/* Dialog Nuevo Activo Fijo */}
      <Dialog open={crearOpen} onClose={() => setCrearOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Nuevo Activo Fijo</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField required label="Código" value={codigo} onChange={(e) => setCodigo(e.target.value)} />
            <TextField required label="Nombre" value={nombre} onChange={(e) => setNombre(e.target.value)} />
            <TextField
              label="Descripción"
              value={descripcion}
              onChange={(e) => setDescripcion(e.target.value)}
            />
            <Stack direction="row" spacing={1.5}>
              <TextField
                fullWidth
                type="date"
                label="Fecha Adquisición"
                InputLabelProps={{ shrink: true }}
                value={fechaAdq}
                onChange={(e) => setFechaAdq(e.target.value)}
              />
              <TextField
                fullWidth
                type="date"
                label="Inicio Depreciación"
                InputLabelProps={{ shrink: true }}
                value={fechaInicioDep}
                onChange={(e) => setFechaInicioDep(e.target.value)}
              />
            </Stack>
            <Stack direction="row" spacing={1.5}>
              <TextField
                fullWidth
                required
                label="Costo Adquisición"
                value={costoAdq}
                onChange={(e) => setCostoAdq(e.target.value)}
              />
              <TextField
                fullWidth
                label="Valor Residual"
                value={valorResidual}
                onChange={(e) => setValorResidual(e.target.value)}
              />
              <TextField
                fullWidth
                required
                type="number"
                label="Vida Útil (meses)"
                value={vidaUtilMeses}
                onChange={(e) => setVidaUtilMeses(e.target.value)}
              />
            </Stack>
            <TextField
              select
              required
              label="Cuenta Contable Activo"
              value={ctaActivoId}
              onChange={(e) => setCtaActivoId(e.target.value)}
            >
              {cuentasImputables.map((c) => (
                <MenuItem key={c.id_cuenta_contable} value={c.id_cuenta_contable}>
                  {c.codigo_cuenta} — {c.nombre_cuenta}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              required
              label="Cuenta Depreciación Acumulada"
              value={ctaDepAcumId}
              onChange={(e) => setCtaDepAcumId(e.target.value)}
            >
              {cuentasImputables.map((c) => (
                <MenuItem key={c.id_cuenta_contable} value={c.id_cuenta_contable}>
                  {c.codigo_cuenta} — {c.nombre_cuenta}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              required
              label="Cuenta Gasto Depreciación"
              value={ctaGastoDepId}
              onChange={(e) => setCtaGastoDepId(e.target.value)}
            >
              {cuentasImputables.map((c) => (
                <MenuItem key={c.id_cuenta_contable} value={c.id_cuenta_contable}>
                  {c.codigo_cuenta} — {c.nombre_cuenta}
                </MenuItem>
              ))}
            </TextField>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCrearOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={
              !codigo.trim() ||
              !nombre.trim() ||
              !costoAdq ||
              !ctaActivoId ||
              !ctaDepAcumId ||
              !ctaGastoDepId ||
              crearMutation.isPending
            }
            onClick={() => crearMutation.mutate()}
          >
            Guardar Activo
          </Button>
        </DialogActions>
      </Dialog>

      {/* Dialog Depreciación Mensual */}
      <Dialog open={depOpen} onClose={() => setDepOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>Ejecutar Depreciación Mensual</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              type="number"
              label="Año"
              value={depAnio}
              onChange={(e) => setDepAnio(e.target.value)}
            />
            <TextField
              type="number"
              label="Mes (1-12)"
              value={depMes}
              onChange={(e) => setDepMes(e.target.value)}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDepOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={depreciarMutation.isPending}
            onClick={() => depreciarMutation.mutate()}
          >
            Ejecutar Depreciación
          </Button>
        </DialogActions>
      </Dialog>

      {/* Dialog Baja */}
      <Dialog open={Boolean(bajaTarget)} onClose={() => setBajaTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>Dar de Baja Activo Fijo</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              required
              autoFocus
              label="Motivo de Baja"
              value={motivoBaja}
              onChange={(e) => setMotivoBaja(e.target.value)}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setBajaTarget(null)}>Cancelar</Button>
          <Button
            variant="contained"
            color="warning"
            disabled={!motivoBaja.trim() || bajaMutation.isPending}
            onClick={() =>
              bajaTarget &&
              bajaMutation.mutate({
                id: bajaTarget.id_activo,
                motivo: motivoBaja.trim(),
              })
            }
          >
            Confirmar Baja
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
