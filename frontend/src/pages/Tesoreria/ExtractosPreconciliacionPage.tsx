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
  Tabs,
  TextField,
} from '@mui/material';
import AccountBalanceOutlined from '@mui/icons-material/AccountBalanceOutlined';
import AutoFixHighOutlined from '@mui/icons-material/AutoFixHighOutlined';
import CloudUploadOutlined from '@mui/icons-material/CloudUploadOutlined';
import Pagination from '../../components/Pagination';
import {
  DataTable,
  KpiCard,
  PageContainer,
  PageHeader,
  SectionTitle,
  StatusChip,
  type Column,
} from '../../components/ui';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { formatoDecimal } from '../../lib/decimal';
import { tesoreriaKeys } from '../../lib/queryKeys';
import {
  bancosExtractosService,
  type AccionDecisionPropuesta,
  type ExtractoBancarioArchivo,
  type ImportarExtractoResponse,
  type PropuestaConciliacionBancaria,
} from '../../services/bancosExtractosService';
import { tesoreriaService } from '../../services/tesoreriaService';
import { mensajeDeError } from '../../utils/api';
import { getEmpresaId } from '../../utils/empresa';
import { useEmpresaActiva } from '../../hooks/useEmpresaActiva';
import VeOnlyGuard from '../../components/VeOnlyGuard';

export default function ExtractosPreconciliacionPage() {
  const feedback = useContext(FeedbackContext);
  const queryClient = useQueryClient();
  const { empresaId: activeEmpresaId, esVenezuela } = useEmpresaActiva();
  const empresaId = activeEmpresaId || getEmpresaId() || '';

  const [tab, setTab] = useState<'EXTRACTOS' | 'PRECONCILIACION'>('EXTRACTOS');
  const [bannerErr, setBannerErr] = useState('');

  // Extractos state
  const [cuentaExtractoId, setCuentaExtractoId] = useState('');
  const [formatoBanco, setFormatoBanco] = useState('');
  const [archivoFile, setArchivoFile] = useState<File | null>(null);
  const [importRes, setImportRes] = useState<ImportarExtractoResponse | null>(null);
  const [extractosPage, setExtractosPage] = useState(1);

  // Preconciliación state
  const [cuentaPrepId, setCuentaPrepId] = useState('');
  const [estadoPrepFiltro, setEstadoPrepFiltro] = useState('');
  const [desdePrep, setDesdePrep] = useState('');
  const [hastaPrep, setHastaPrep] = useState('');
  const [propPage, setPropPage] = useState(1);

  // Diálogo Corregir
  const [corregirTarget, setCorregirTarget] = useState<PropuestaConciliacionBancaria | null>(null);
  const [cuentaContableCod, setCuentaContableCod] = useState('');
  const [pagoNombre, setPagoNombre] = useState('');
  const [comentarioDecision, setComentarioDecision] = useState('');

  // Diálogo Motivo para Rechazar / Reabrir
  const [motivoTarget, setMotivoTarget] = useState<{
    propuesta: PropuestaConciliacionBancaria;
    accion: 'RECHAZAR' | 'REABRIR';
  } | null>(null);
  const [motivoTexto, setMotivoTexto] = useState('');

  const { data: cuentas = [] } = useQuery({
    queryKey: tesoreriaKeys.cuentasBancarias(empresaId),
    queryFn: () => tesoreriaService.getCuentasBancarias(empresaId),
    enabled: esVenezuela && Boolean(empresaId),
  });

  const { data: saldos } = useQuery({
    queryKey: tesoreriaKeys.saldosConsolidados(empresaId, cuentaExtractoId || null),
    queryFn: () =>
      bancosExtractosService.saldosConsolidados({
        empresa: empresaId || undefined,
        cuenta: cuentaExtractoId || undefined,
      }),
    enabled: esVenezuela,
  });

  const { data: extractosResp, isLoading: cargandoExtractos } = useQuery({
    queryKey: tesoreriaKeys.extractos({
      empresa: empresaId || null,
      cuenta: cuentaExtractoId || undefined,
      page: extractosPage,
    }),
    queryFn: () =>
      bancosExtractosService.listarExtractos({
        empresa: empresaId || undefined,
        cuenta: cuentaExtractoId || undefined,
        page: extractosPage,
      }),
    enabled: esVenezuela,
  });

  const { data: propuestasResp, isLoading: cargandoPropuestas } = useQuery({
    queryKey: tesoreriaKeys.propuestas({
      empresa: empresaId || null,
      cuenta: cuentaPrepId || undefined,
      estado: estadoPrepFiltro || undefined,
      page: propPage,
    }),
    queryFn: () =>
      bancosExtractosService.listarPropuestas({
        empresa: empresaId || undefined,
        cuenta: cuentaPrepId || undefined,
        estado: estadoPrepFiltro || undefined,
        page: propPage,
      }),
    enabled: esVenezuela,
  });

  const extractos = extractosResp?.results ?? [];
  const extractosCount = extractosResp?.count ?? 0;
  const propuestas = propuestasResp?.results ?? [];
  const propuestasCount = propuestasResp?.count ?? 0;
  const formatosDisponibles = saldos?.formatos_soportados ?? [
    'BANESCO',
    'MERCANTIL',
    'PROVINCIAL',
    'BANCARIBE',
    'BOD',
    'BNC',
    'VENEZUELA',
  ];

  const importarMutation = useMutation({
    mutationFn: () => {
      if (!cuentaExtractoId) throw new Error('Seleccione la cuenta bancaria destino del extracto.');
      if (!archivoFile) throw new Error('Seleccione un archivo .xlsx, .xls o .csv.');
      return bancosExtractosService.importarExtracto({
        empresa: empresaId || undefined,
        cuenta_bancaria: cuentaExtractoId,
        formato_banco: formatoBanco || undefined,
        archivo: archivoFile,
      });
    },
    onSuccess: (res) => {
      setImportRes(res);
      setBannerErr('');
      void queryClient.invalidateQueries({ queryKey: tesoreriaKeys.extractosAll() });
      void queryClient.invalidateQueries({ queryKey: ['tesoreria', 'saldos-consolidados'] });
      feedback?.snackbar.success(
        `Extracto importado: ${res.lineas_nuevas} nuevas, ${res.lineas_duplicadas} duplicadas.`,
      );
    },
    onError: (err: unknown) => {
      setBannerErr(mensajeDeError(err, 'No se pudo importar el extracto bancario.'));
    },
  });

  const generarPropMutation = useMutation({
    mutationFn: () => {
      if (!cuentaPrepId) throw new Error('Seleccione una cuenta bancaria para generar propuestas.');
      return bancosExtractosService.generarPropuestas({
        empresa: empresaId || undefined,
        cuenta_bancaria: cuentaPrepId,
        desde: desdePrep || undefined,
        hasta: hastaPrep || undefined,
      });
    },
    onSuccess: (res) => {
      setBannerErr('');
      void queryClient.invalidateQueries({ queryKey: tesoreriaKeys.propuestasAll() });
      feedback?.snackbar.success(
        `Pre-conciliación ejecutada: ${res.nuevas} nuevas, ${res.actualizadas} actualizadas.`,
      );
    },
    onError: (err: unknown) => {
      setBannerErr(mensajeDeError(err, 'No se pudieron generar las propuestas de conciliación.'));
    },
  });

  const decidirMutation = useMutation({
    mutationFn: (vars: {
      id: string;
      accion: AccionDecisionPropuesta;
      cuenta_contable_codigo?: string;
      pago_nombre?: string;
      comentario?: string;
    }) =>
      bancosExtractosService.decidirPropuesta(vars.id, {
        accion: vars.accion,
        cuenta_contable_codigo: vars.cuenta_contable_codigo || undefined,
        pago_nombre: vars.pago_nombre || undefined,
        comentario: vars.comentario || undefined,
      }),
    onSuccess: (upd) => {
      setCorregirTarget(null);
      setMotivoTarget(null);
      setMotivoTexto('');
      setBannerErr('');
      void queryClient.invalidateQueries({ queryKey: tesoreriaKeys.propuestasAll() });
      feedback?.snackbar.success(`Propuesta marcada como ${upd.estado}.`);
    },
    onError: (err: unknown) => {
      setBannerErr(mensajeDeError(err, 'No se pudo registrar la decisión.'));
    },
  });

  const extractoColumns: Column<ExtractoBancarioArchivo>[] = [
    { key: 'nombre', header: 'Archivo', render: (e) => e.nombre_archivo },
    { key: 'formato', header: 'Banco', render: (e) => e.formato_banco || 'AUTO' },
    { key: 'moneda', header: 'Moneda', render: (e) => e.moneda },
    { key: 'nuevas', header: 'Nuevas / Dup.', render: (e) => `${e.lineas_nuevas} / ${e.lineas_duplicadas}` },
    {
      key: 'saldo',
      header: 'Saldo Final',
      align: 'right',
      render: (e) => (e.saldo_final !== null ? formatoDecimal(e.saldo_final) : '—'),
    },
    {
      key: 'cuadra',
      header: 'Cuadra',
      render: (e) => <StatusChip value={e.cuadra ? 'CUADRA' : 'DESCUADRE'} />,
    },
  ];

  const propColumns: Column<PropuestaConciliacionBancaria>[] = [
    { key: 'fecha', header: 'Fecha', render: (p) => p.movimiento_fecha },
    { key: 'ref', header: 'Ref. / Desc.', render: (p) => p.movimiento_referencia || p.movimiento_descripcion },
    {
      key: 'monto',
      header: 'Monto',
      align: 'right',
      render: (p) => `${p.moneda} ${formatoDecimal(p.movimiento_monto)}`,
    },
    { key: 'regla', header: 'Regla / Motivo', render: (p) => `${p.regla || p.tipo} — ${p.motivo}` },
    { key: 'estado', header: 'Estado', render: (p) => <StatusChip value={p.estado} /> },
    {
      key: 'acciones',
      header: 'Decisión',
      align: 'right',
      render: (p) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          {p.estado === 'PENDIENTE' || p.estado === 'SIN_COINCIDENCIA' ? (
            <>
              <Button
                size="small"
                variant="contained"
                color="success"
                onClick={() => decidirMutation.mutate({ id: p.id, accion: 'APROBAR' })}
              >
                Aprobar
              </Button>
              <Button
                size="small"
                variant="outlined"
                onClick={() => {
                  setCuentaContableCod(p.cuenta_contable_codigo || '');
                  setPagoNombre(p.pago_nombre || '');
                  setComentarioDecision('');
                  setCorregirTarget(p);
                }}
              >
                Corregir
              </Button>
              <Button
                size="small"
                variant="outlined"
                color="error"
                onClick={() => {
                  setMotivoTexto('');
                  setMotivoTarget({ propuesta: p, accion: 'RECHAZAR' });
                }}
              >
                Rechazar
              </Button>
            </>
          ) : (
            <Button
              size="small"
              variant="outlined"
              onClick={() => {
                setMotivoTexto('');
                setMotivoTarget({ propuesta: p, accion: 'REABRIR' });
              }}
            >
              Reabrir
            </Button>
          )}
        </Stack>
      ),
    },
  ];

  if (!esVenezuela) {
    return <VeOnlyGuard />;
  }

  return (
    <PageContainer>
      <PageHeader
        title="Extractos Bancos VE y Pre-conciliación"
        subtitle="Importador Excel/CSV multipaquete VE (Banesco, Mercantil, Provincial, etc.) y bandeja de pre-conciliación."
      />

      {bannerErr && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setBannerErr('')}>
          {bannerErr}
        </Alert>
      )}

      {saldos && (
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
            gap: 2,
            mb: 3,
          }}
        >
          <KpiCard
            label="Consolidado Bancos USD"
            value={formatoDecimal(saldos.total_usd)}
            icon={<AccountBalanceOutlined />}
            tone="brand"
          />
          <KpiCard
            label="Consolidado Bancos VES"
            value={formatoDecimal(saldos.total_ves)}
            icon={<AccountBalanceOutlined />}
            tone="tint"
          />
          <KpiCard
            label="Cuentas Reportadas"
            value={String(saldos.cuentas.length)}
            icon={<AutoFixHighOutlined />}
            tone="success"
          />
        </Box>
      )}

      <Tabs value={tab} onChange={(_, v: 'EXTRACTOS' | 'PRECONCILIACION') => setTab(v)} sx={{ mb: 3 }}>
        <Tab label="Importar Extractos Excel VE" value="EXTRACTOS" />
        <Tab label="Pre-conciliación Bancaria" value="PRECONCILIACION" />
      </Tabs>

      {tab === 'EXTRACTOS' ? (
        <Stack spacing={3}>
          <Card sx={{ p: 3 }}>
            <SectionTitle>Subir Extracto Bancario (Excel / CSV VE)</SectionTitle>
            <Box
              sx={{
                display: 'grid',
                gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr 1fr' },
                gap: 2,
                mb: 2,
              }}
            >
              <TextField
                select
                required
                label="Cuenta Bancaria"
                value={cuentaExtractoId}
                onChange={(e) => {
                  setCuentaExtractoId(e.target.value);
                  setExtractosPage(1);
                }}
              >
                {cuentas.map((c) => (
                  <MenuItem key={c.id_cuenta_bancaria} value={c.id_cuenta_bancaria}>
                    {c.nombre_banco} — {c.numero_cuenta}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                select
                label="Formato Banco VE"
                value={formatoBanco}
                onChange={(e) => setFormatoBanco(e.target.value)}
              >
                <MenuItem value="">Detección automática</MenuItem>
                {formatosDisponibles.map((f) => (
                  <MenuItem key={f} value={f}>
                    {f}
                  </MenuItem>
                ))}
              </TextField>
              <Stack justifyContent="center">
                <Button component="label" variant="outlined" startIcon={<CloudUploadOutlined />}>
                  {archivoFile ? archivoFile.name : 'Seleccionar .xlsx / .csv'}
                  <input
                    hidden
                    type="file"
                    accept=".xlsx,.xls,.csv"
                    onChange={(e) => setArchivoFile(e.target.files?.[0] ?? null)}
                  />
                </Button>
              </Stack>
            </Box>
            <Button
              variant="contained"
              onClick={() => importarMutation.mutate()}
              disabled={importarMutation.isPending}
            >
              Importar Extracto
            </Button>

            {importRes && (
              <Alert severity={importRes.cuadra ? 'success' : 'warning'} sx={{ mt: 2 }}>
                Archivo procesado ({importRes.archivo.formato_banco}): {importRes.lineas_nuevas} líneas nuevas,{' '}
                {importRes.lineas_duplicadas} duplicadas.{' '}
                {importRes.avisos.length > 0 ? importRes.avisos.join(' · ') : ''}
              </Alert>
            )}
          </Card>

          <DataTable
            columns={extractoColumns}
            rows={extractos}
            getRowKey={(e) => e.id}
            loading={cargandoExtractos}
            emptyMessage="No hay extractos bancarios importados."
          />
          <Pagination page={extractosPage} count={extractosCount} pageSize={20} onChange={setExtractosPage} />
        </Stack>
      ) : (
        <Stack spacing={3}>
          <Card sx={{ p: 3 }}>
            <SectionTitle>Generar Propuestas de Pre-conciliación</SectionTitle>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} alignItems="center">
              <TextField
                select
                size="small"
                label="Cuenta Bancaria"
                value={cuentaPrepId}
                onChange={(e) => {
                  setCuentaPrepId(e.target.value);
                  setPropPage(1);
                }}
                sx={{ minWidth: 240 }}
              >
                {cuentas.map((c) => (
                  <MenuItem key={c.id_cuenta_bancaria} value={c.id_cuenta_bancaria}>
                    {c.nombre_banco} — {c.numero_cuenta}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                size="small"
                type="date"
                label="Desde"
                InputLabelProps={{ shrink: true }}
                value={desdePrep}
                onChange={(e) => setDesdePrep(e.target.value)}
              />
              <TextField
                size="small"
                type="date"
                label="Hasta"
                InputLabelProps={{ shrink: true }}
                value={hastaPrep}
                onChange={(e) => setHastaPrep(e.target.value)}
              />
              <TextField
                select
                size="small"
                label="Estado"
                value={estadoPrepFiltro}
                onChange={(e) => {
                  setEstadoPrepFiltro(e.target.value);
                  setPropPage(1);
                }}
                sx={{ minWidth: 160 }}
              >
                <MenuItem value="">Todos</MenuItem>
                <MenuItem value="PENDIENTE">Pendiente</MenuItem>
                <MenuItem value="APROBADA">Aprobada</MenuItem>
                <MenuItem value="CORREGIDA">Corregida</MenuItem>
                <MenuItem value="RECHAZADA">Rechazada</MenuItem>
              </TextField>
              <Button
                variant="contained"
                startIcon={<AutoFixHighOutlined />}
                onClick={() => generarPropMutation.mutate()}
                disabled={generarPropMutation.isPending}
              >
                Generar Propuestas
              </Button>
            </Stack>
          </Card>

          <DataTable
            columns={propColumns}
            rows={propuestas}
            getRowKey={(p) => p.id}
            loading={cargandoPropuestas}
            emptyMessage="No hay propuestas de pre-conciliación."
          />
          <Pagination page={propPage} count={propuestasCount} pageSize={20} onChange={setPropPage} />
        </Stack>
      )}

      {/* Diálogo Corregir Propuesta */}
      <Dialog open={Boolean(corregirTarget)} onClose={() => setCorregirTarget(null)} fullWidth maxWidth="sm">
        <DialogTitle>Corregir Propuesta de Conciliación</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <Chip
              label={`${corregirTarget?.movimiento_referencia ?? ''} · ${formatoDecimal(corregirTarget?.movimiento_monto ?? '0')}`}
              variant="outlined"
            />
            <TextField
              label="Código Cuenta Contable (opcional)"
              value={cuentaContableCod}
              onChange={(e) => setCuentaContableCod(e.target.value)}
            />
            <TextField
              label="Nombre / Referencia de Pago"
              value={pagoNombre}
              onChange={(e) => setPagoNombre(e.target.value)}
            />
            <TextField
              label="Comentario"
              value={comentarioDecision}
              onChange={(e) => setComentarioDecision(e.target.value)}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCorregirTarget(null)}>Cancelar</Button>
          <Button
            variant="contained"
            onClick={() =>
              corregirTarget &&
              decidirMutation.mutate({
                id: corregirTarget.id,
                accion: 'CORREGIR',
                cuenta_contable_codigo: cuentaContableCod,
                pago_nombre: pagoNombre,
                comentario: comentarioDecision,
              })
            }
          >
            Guardar Corrección
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo Motivo Rechazar / Reabrir Propuesta */}
      <Dialog open={Boolean(motivoTarget)} onClose={() => setMotivoTarget(null)} fullWidth maxWidth="sm">
        <DialogTitle>
          {motivoTarget?.accion === 'RECHAZAR' ? 'Rechazar Propuesta de Conciliación' : 'Reabrir Propuesta de Conciliación'}
        </DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <Chip
              label={`${motivoTarget?.propuesta.movimiento_referencia ?? ''} · ${formatoDecimal(motivoTarget?.propuesta.movimiento_monto ?? '0')}`}
              variant="outlined"
            />
            <TextField
              required
              autoFocus
              multiline
              minRows={2}
              label="Motivo / Comentario"
              placeholder={
                motivoTarget?.accion === 'RECHAZAR'
                  ? 'Indique el motivo del rechazo (obligatorio)'
                  : 'Indique el motivo para reabrir la partida (obligatorio)'
              }
              value={motivoTexto}
              onChange={(e) => setMotivoTexto(e.target.value)}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setMotivoTarget(null)}>Cancelar</Button>
          <Button
            variant="contained"
            color={motivoTarget?.accion === 'RECHAZAR' ? 'error' : 'primary'}
            disabled={!motivoTexto.trim() || decidirMutation.isPending}
            onClick={() =>
              motivoTarget &&
              motivoTexto.trim() &&
              decidirMutation.mutate({
                id: motivoTarget.propuesta.id,
                accion: motivoTarget.accion,
                comentario: motivoTexto.trim(),
              })
            }
          >
            Confirmar {motivoTarget?.accion === 'RECHAZAR' ? 'Rechazo' : 'Reapertura'}
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
