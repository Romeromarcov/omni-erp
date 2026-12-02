import { useContext, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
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
import PlayArrowOutlined from '@mui/icons-material/PlayArrowOutlined';
import PreviewOutlined from '@mui/icons-material/PreviewOutlined';
import { SectionTitle } from '../../components/ui';
import { FeedbackContext } from '../../contexts/feedbackTypes';
import { migracionDatosKeys } from '../../lib/queryKeys';
import { getConectores } from '../../services/integrationHubService';
import {
  migrador1ClickService,
  type EntidadMigracion1Click,
  type FuenteMigracion1Click,
  type Migrador1ClickEjecutarResponse,
  type Migrador1ClickPreviewResponse,
} from '../../services/migracionDatosService';
import { mensajeDeError } from '../../utils/api';
import { getEmpresaId } from '../../utils/empresa';

const FUENTES_FALLBACK: Array<{ value: FuenteMigracion1Click; label: string }> = [
  { value: 'ODOO', label: 'Odoo (Solo Lectura vía Conector)' },
  { value: 'SAINT', label: 'Saint (CSV)' },
  { value: 'PROFIT', label: 'Profit Plus (CSV)' },
  { value: 'GALAC', label: 'Galac (CSV)' },
  { value: 'OMNI_CSV', label: 'Omni CSV Estándar' },
];

const ENTIDADES_LABELS = new Map<string, string>([
  ['plan_cuentas', 'Plan de Cuentas Contable'],
  ['contactos', 'Clientes / Proveedores (Contactos)'],
  ['productos', 'Catálogo de Productos'],
  ['stock', 'Saldos Iniciales de Stock'],
  ['cxc_cxp', 'Saldos CxC / CxP'],
]);

export default function WizardMigrador1ClickPanel() {
  const feedback = useContext(FeedbackContext);
  const queryClient = useQueryClient();
  const empresaId = getEmpresaId() || '';

  const [fuente, setFuente] = useState<FuenteMigracion1Click>('SAINT');
  const [entidad, setEntidad] = useState<EntidadMigracion1Click>('contactos');
  const [idConector, setIdConector] = useState('');
  const [contenidoCsv, setContenidoCsv] = useState('');
  const [limite, setLimite] = useState('500');
  const [errorMsg, setErrorMsg] = useState('');
  const [previewRes, setPreviewRes] = useState<Migrador1ClickPreviewResponse | null>(null);
  const [ejecutarRes, setEjecutarRes] = useState<Migrador1ClickEjecutarResponse | null>(null);

  const { data: formatos } = useQuery({
    queryKey: migracionDatosKeys.migrador1ClickFormatos(),
    queryFn: () => migrador1ClickService.getFormatos(),
  });

  const { data: conectoresResp } = useQuery({
    queryKey: ['integration-hub', 'conectores', 'migrador'],
    queryFn: () => getConectores(),
    enabled: fuente === 'ODOO',
  });

  const conectores = (Array.isArray(conectoresResp) ? conectoresResp : (conectoresResp?.results ?? [])).filter(
    (c) => c.proveedor_codigo === 'odoo' || !c.proveedor_codigo,
  );
  const metodosOdoo = formatos?.odoo_metodos_permitidos ?? [
    'search_read',
    'read',
    'search_count',
    'read_group',
    'fields_get',
  ];
  const entidades = formatos?.entidades ?? ['plan_cuentas', 'contactos', 'productos', 'stock', 'cxc_cxp'];
  const aliasesEntidad =
    Object.entries(formatos?.columnas_canonicas ?? {}).find(([k]) => k === entidad)?.[1] ?? {};

  const buildPayload = () => {
    const parsedLimit = Number.parseInt(limite, 10);
    const lim = Number.isNaN(parsedLimit) ? 500 : Math.min(2000, Math.max(1, parsedLimit));
    if (fuente === 'ODOO' && !idConector.trim()) {
      throw new Error('Seleccione o ingrese el Conector Odoo (solo lectura).');
    }
    if (fuente !== 'ODOO' && !contenidoCsv.trim()) {
      throw new Error('Cargue un archivo CSV o pegue su contenido antes de continuar.');
    }
    return {
      id_empresa: empresaId || undefined,
      fuente,
      entidad,
      id_conector: fuente === 'ODOO' ? idConector.trim() : undefined,
      contenido_csv: fuente !== 'ODOO' ? contenidoCsv : undefined,
      limite: lim,
    };
  };

  const previewMutation = useMutation({
    mutationFn: () => migrador1ClickService.preview({ ...buildPayload(), muestra: 10 }),
    onSuccess: (res) => {
      setErrorMsg('');
      setPreviewRes(res);
    },
    onError: (err: unknown) => setErrorMsg(mensajeDeError(err, 'No se pudo previsualizar la migración.')),
  });

  const ejecutarMutation = useMutation({
    mutationFn: () => migrador1ClickService.ejecutar(buildPayload()),
    onSuccess: (res) => {
      setErrorMsg('');
      setEjecutarRes(res);
      void queryClient.invalidateQueries({ queryKey: migracionDatosKeys.procesosAll() });
      feedback?.snackbar.success(
        `Migración 1-Click ${res.estado_proceso}: ${res.creados} creados, ${res.actualizados} actualizados.`,
      );
    },
    onError: (err: unknown) => setErrorMsg(mensajeDeError(err, 'No se pudo ejecutar la migración 1-Click.')),
  });

  const onFileSelected = async (file?: File | null) => {
    if (!file) return;
    const text = await file.text();
    setContenidoCsv(text);
  };

  return (
    <Stack spacing={3}>
      <Alert severity="info">
        <strong>Odoo SOLO LECTURA:</strong> las migraciones desde Odoo usan exclusivamente métodos de lectura permitidos (
        {metodosOdoo.join(', ')}) y jamás modifican la instancia externa.
      </Alert>

      {errorMsg && (
        <Alert severity="error" onClose={() => setErrorMsg('')}>
          {errorMsg}
        </Alert>
      )}

      <Card sx={{ p: 3 }}>
        <SectionTitle>Asistente Migrador 1-Click (Odoo / Saint / Profit / Galac)</SectionTitle>
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', sm: 'repeat(3, 1fr)' },
            gap: 2,
            mb: 2,
          }}
        >
          <TextField
            select
            label="Fuente de Origen"
            value={fuente}
            onChange={(e) => {
              setFuente(e.target.value as FuenteMigracion1Click);
              setPreviewRes(null);
            }}
          >
            {FUENTES_FALLBACK.map((f) => (
              <MenuItem key={f.value} value={f.value}>
                {f.label}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            select
            label="Entidad Destino"
            value={entidad}
            onChange={(e) => {
              setEntidad(e.target.value as EntidadMigracion1Click);
              setPreviewRes(null);
            }}
          >
            {entidades.map((ent) => (
              <MenuItem key={ent} value={ent}>
                {ENTIDADES_LABELS.get(ent) ?? ent}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            type="number"
            label="Límite registros"
            value={limite}
            onChange={(e) => setLimite(e.target.value)}
          />
        </Box>

        {fuente === 'ODOO' ? (
          <TextField
            select={conectores.length > 0}
            fullWidth
            label="Conector Odoo (Solo Lectura)"
            value={idConector}
            onChange={(e) => setIdConector(e.target.value)}
            sx={{ mb: 2 }}
          >
            {conectores.map((c) => (
              <MenuItem key={c.id_conector} value={c.id_conector}>
                {c.nombre} ({c.configuracion_publica?.host || c.id_conector})
              </MenuItem>
            ))}
          </TextField>
        ) : (
          <Stack spacing={1.5} sx={{ mb: 2 }}>
            {Object.keys(aliasesEntidad).length > 0 && (
              <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap alignItems="center">
                <Typography variant="caption" color="text.secondary">
                  Columnas soportadas:
                </Typography>
                {Object.keys(aliasesEntidad).map((col) => (
                  <Chip key={col} size="small" label={col} variant="outlined" />
                ))}
              </Stack>
            )}
            <Stack direction="row" spacing={1.5}>
              <Button component="label" variant="outlined" size="small">
                Cargar archivo CSV
                <input hidden type="file" accept=".csv,.txt" onChange={(e) => void onFileSelected(e.target.files?.[0])} />
              </Button>
            </Stack>
            <TextField
              multiline
              minRows={4}
              label="Contenido CSV (Saint / Profit / Galac)"
              value={contenidoCsv}
              onChange={(e) => setContenidoCsv(e.target.value)}
              fullWidth
            />
          </Stack>
        )}

        <Stack direction="row" spacing={1.5}>
          <Button
            variant="outlined"
            startIcon={<PreviewOutlined />}
            onClick={() => previewMutation.mutate()}
            disabled={previewMutation.isPending}
          >
            Previsualizar (Dry-Run)
          </Button>
          <Button
            variant="contained"
            startIcon={<PlayArrowOutlined />}
            onClick={() => ejecutarMutation.mutate()}
            disabled={ejecutarMutation.isPending}
          >
            Ejecutar Migración 1-Click
          </Button>
        </Stack>
      </Card>

      {previewRes && (
        <Card sx={{ p: 3 }}>
          <SectionTitle>Previsualización Dry-Run ({previewRes.fuente} → {previewRes.entidad})</SectionTitle>
          <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
            <Chip label={`Detectados: ${previewRes.total_detectados}`} />
            <Chip label={`Válidos: ${previewRes.validos}`} color="success" />
            <Chip label={`Inválidos: ${previewRes.invalidos}`} color={previewRes.invalidos > 0 ? 'warning' : 'default'} />
          </Stack>
          {previewRes.errores.length > 0 && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              {previewRes.errores.slice(0, 5).map((e, i) => (
                <div key={i}>{String(e.error ?? e.mensaje ?? JSON.stringify(e))}</div>
              ))}
            </Alert>
          )}
          {previewRes.muestra_normalizada.length > 0 && (
            <Table size="small">
              <TableHead>
                <TableRow>
                  {Object.keys(previewRes.muestra_normalizada[0]).map((col) => (
                    <TableCell key={col}>{col}</TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {previewRes.muestra_normalizada.map((row, idx) => (
                  <TableRow key={idx}>
                    {Object.values(row).map((val, cIdx) => (
                      <TableCell key={cIdx}>{String(val ?? '')}</TableCell>
                    ))}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </Card>
      )}

      {ejecutarRes && (
        <Alert severity={ejecutarRes.total_fallidos > 0 ? 'warning' : 'success'}>
          Proceso {ejecutarRes.id_proceso_migracion}: {ejecutarRes.estado_proceso} — Creados: {ejecutarRes.creados},
          Actualizados: {ejecutarRes.actualizados}, Fallidos: {ejecutarRes.total_fallidos}.
        </Alert>
      )}
    </Stack>
  );
}
