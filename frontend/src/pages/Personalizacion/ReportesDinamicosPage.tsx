import React, { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  FormControl,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import AutoAwesomeOutlined from '@mui/icons-material/AutoAwesomeOutlined';
import DownloadOutlined from '@mui/icons-material/DownloadOutlined';
import PlayArrowOutlined from '@mui/icons-material/PlayArrowOutlined';
import ScheduleSendOutlined from '@mui/icons-material/ScheduleSendOutlined';
import UploadFileOutlined from '@mui/icons-material/UploadFileOutlined';
import { PageContainer, PageHeader } from '../../components/ui';
import { personalizacionKeys } from '../../lib/queryKeys';
import { propuestasStudioService } from '../../services/personalizacionService';
import {
  reportesDinamicosService,
  suscripcionesReportesService,
  type ColumnaReporteDef,
  type FormatoReporte,
  type FrecuenciaSuscripcion,
  type ReporteDinamico,
  type ResultadoEjecucionReporte,
} from '../../services/reportesDinamicosService';
import { mensajeDeError } from '../../utils/api';
import { getEmpresaId } from '../../utils/empresa';

const FORMATOS_EXPORT: FormatoReporte[] = ['XLSX', 'PDF', 'CSV', 'XML'];

function descargarBlobNavegador(blob: Blob, filename: string): void {
  if (typeof window === 'undefined' || typeof URL.createObjectURL !== 'function') return;
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function extensionDeFormato(fmt: FormatoReporte): string {
  switch (fmt) {
    case 'PDF':
      return 'pdf';
    case 'CSV':
      return 'csv';
    case 'XML':
      return 'xml';
    default:
      return 'xlsx';
  }
}

export interface ReportesDinamicosPanelProps {
  embedded?: boolean;
}

export const ReportesDinamicosPage: React.FC<ReportesDinamicosPanelProps> = ({
  embedded = false,
}) => {
  const empresaId = getEmpresaId() || '';
  const queryClient = useQueryClient();

  const [reporteSeleccionadoId, setReporteSeleccionadoId] = useState<string>('');
  const [presetPeriodo, setPresetPeriodo] = useState<string>('mes_a_la_fecha');
  const [resultadoPreview, setResultadoPreview] = useState<ResultadoEjecucionReporte | null>(null);
  const [errorMsg, setErrorMsg] = useState<string>('');
  const [successMsg, setSuccessMsg] = useState<string>('');

  // Asistente Omni Studio IA (lenguaje natural -> 7.ª primitiva reportes)
  const [promptIa, setPromptIa] = useState<string>('');

  // Constructor declarativo visual
  const [crearOpen, setCrearOpen] = useState<boolean>(false);
  const [nuevoCodigo, setNuevoCodigo] = useState<string>('');
  const [nuevoNombre, setNuevoNombre] = useState<string>('');
  const [nuevoModelo, setNuevoModelo] = useState<string>('ventas.FacturaFiscal');
  const [columnasSeleccionadas, setColumnasSeleccionadas] = useState<string[]>([]);
  const [campoSuma, setCampoSuma] = useState<string>('');
  const [agrupacionCampo, setAgrupacionCampo] = useState<string>('');
  const [formulaNombre, setFormulaNombre] = useState<string>('');
  const [formulaAst, setFormulaAst] = useState<string>('');

  // Importación JSON portable
  const [importOpen, setImportOpen] = useState<boolean>(false);
  const [jsonImportTexto, setJsonImportTexto] = useState<string>('');

  // Suscripción por correo
  const [suscNombre, setSuscNombre] = useState<string>('');
  const [suscFrecuencia, setSuscFrecuencia] = useState<FrecuenciaSuscripcion>('SEMANAL');
  const [suscFormato, setSuscFormato] = useState<FormatoReporte>('XLSX');
  const [suscEmailsTexto, setSuscEmailsTexto] = useState<string>('');
  const [suscHora, setSuscHora] = useState<number>(8);

  const { data: reportes = [], isLoading: cargandoReportes } = useQuery({
    queryKey: personalizacionKeys.reportes(empresaId),
    queryFn: () => reportesDinamicosService.getAll(),
  });

  const { data: catalogo } = useQuery({
    queryKey: personalizacionKeys.catalogoReportes(empresaId),
    queryFn: () => reportesDinamicosService.catalogoModelos(),
  });

  const reporteActivo: ReporteDinamico | null = useMemo(() => {
    if (!reportes.length) return null;
    if (reporteSeleccionadoId) {
      return reportes.find((r) => r.id_reporte === reporteSeleccionadoId) ?? reportes[0];
    }
    return reportes[0];
  }, [reportes, reporteSeleccionadoId]);

  const { data: suscripciones = [] } = useQuery({
    queryKey: personalizacionKeys.suscripcionesReportes(
      empresaId,
      reporteActivo?.id_reporte ?? null,
    ),
    queryFn: () => suscripcionesReportesService.getAll(reporteActivo?.id_reporte),
    enabled: Boolean(reporteActivo?.id_reporte),
  });

  const modeloActualInfo = useMemo(
    () => (catalogo?.modelos ?? []).find((m) => m.modelo_base === nuevoModelo) ?? null,
    [catalogo, nuevoModelo],
  );

  const invalidarReportes = () => {
    queryClient.invalidateQueries({ queryKey: personalizacionKeys.reportesAll() });
    queryClient.invalidateQueries({ queryKey: personalizacionKeys.suscripcionesReportesAll() });
  };

  const cargarPlantillasMut = useMutation({
    mutationFn: () => reportesDinamicosService.cargarPlantillas(),
    onSuccess: (res) => {
      setErrorMsg('');
      setSuccessMsg(
        `Plantillas ejecutivas listas (${res.total_disponibles} reportes disponibles).`,
      );
      invalidarReportes();
    },
    onError: (e: unknown) =>
      setErrorMsg(mensajeDeError(e, 'No se pudieron cargar las plantillas ejecutivas.')),
  });

  const ejecutarPreviewMut = useMutation({
    mutationFn: (rep: ReporteDinamico) => {
      const tienePeriodo = (rep.definicion_json?.parametros ?? []).some(
        (p) => p.nombre === 'periodo',
      );
      const params = tienePeriodo ? { periodo: presetPeriodo } : {};
      return reportesDinamicosService.ejecutar(rep.id_reporte, params);
    },
    onSuccess: (data) => {
      setErrorMsg('');
      setResultadoPreview(data);
    },
    onError: (e: unknown) =>
      setErrorMsg(mensajeDeError(e, 'No se pudo ejecutar la vista previa del reporte.')),
  });

  const exportarBinarioMut = useMutation({
    mutationFn: async ({ rep, formato }: { rep: ReporteDinamico; formato: FormatoReporte }) => {
      const tienePeriodo = (rep.definicion_json?.parametros ?? []).some(
        (p) => p.nombre === 'periodo',
      );
      const params = tienePeriodo ? { periodo: presetPeriodo } : {};
      const blob = await reportesDinamicosService.exportarBinario(rep.id_reporte, formato, params);
      return { blob, filename: `${rep.codigo}.${extensionDeFormato(formato)}`, formato };
    },
    onSuccess: ({ blob, filename, formato }) => {
      setErrorMsg('');
      descargarBlobNavegador(blob, filename);
      setSuccessMsg(`Archivo ${formato} generado: ${filename}`);
    },
    onError: (e: unknown) =>
      setErrorMsg(mensajeDeError(e, 'No se pudo exportar el archivo binario.')),
  });

  const exportarJsonMut = useMutation({
    mutationFn: async (rep: ReporteDinamico) => {
      const blob = await reportesDinamicosService.exportarDefinicionJson(rep.id_reporte);
      return { blob, filename: `reporte_${rep.codigo}_definicion.json` };
    },
    onSuccess: ({ blob, filename }) => {
      descargarBlobNavegador(blob, filename);
      setSuccessMsg(`Definición JSON exportada: ${filename}`);
    },
    onError: (e: unknown) =>
      setErrorMsg(mensajeDeError(e, 'No se pudo exportar la definición JSON.')),
  });

  const importarJsonMut = useMutation({
    mutationFn: (doc: Record<string, unknown>) =>
      reportesDinamicosService.importarDefinicionJson(doc, false),
    onSuccess: (creado) => {
      setImportOpen(false);
      setJsonImportTexto('');
      setReporteSeleccionadoId(creado.id_reporte);
      setSuccessMsg(`Reporte '${creado.nombre}' importado correctamente.`);
      invalidarReportes();
    },
    onError: (e: unknown) =>
      setErrorMsg(mensajeDeError(e, 'No se pudo importar la definición JSON.')),
  });

  const generarConStudioIaMut = useMutation({
    mutationFn: async (texto: string) => {
      const prop = await propuestasStudioService.generar(texto);
      const aprobada = await propuestasStudioService.aprobar(prop.id_propuesta);
      return propuestasStudioService.aplicar(aprobada.id_propuesta);
    },
    onSuccess: (aplicada) => {
      setPromptIa('');
      setErrorMsg('');
      setSuccessMsg(
        `Omni Studio IA creó y versionó '${aplicada.titulo}' (rollback 1-clic disponible en Studio IA).`,
      );
      invalidarReportes();
      queryClient.invalidateQueries({ queryKey: personalizacionKeys.all() });
    },
    onError: (e: unknown) =>
      setErrorMsg(mensajeDeError(e, 'Omni Studio IA no pudo generar el reporte solicitado.')),
  });

  const crearReporteVisualMut = useMutation({
    mutationFn: () => {
      const catalogoCampos = new Map(
        (modeloActualInfo?.campos ?? []).map((c) => [c.campo, c] as const),
      );
      const cols: ColumnaReporteDef[] = columnasSeleccionadas.map((campo) => {
        const meta = catalogoCampos.get(campo);
        const tipoFmt = meta?.tipo_formato ?? 'texto';
        const esSuma =
          campo === campoSuma && (tipoFmt === 'moneda' || tipoFmt === 'numero' || tipoFmt === 'porcentaje');
        return {
          id: campo.replace(/[^a-z0-9_]/gi, '_').toLowerCase(),
          campo,
          etiqueta: meta?.etiqueta ?? campo,
          tipo_formato: tipoFmt,
          agregacion: esSuma ? 'suma' : 'ninguna',
        };
      });

      if (formulaAst.trim() && formulaNombre.trim()) {
        const claveFormula = formulaNombre
          .trim()
          .toLowerCase()
          .replace(/[^a-z0-9_]+/g, '_');
        cols.push({
          id: claveFormula,
          campo: claveFormula,
          etiqueta: formulaNombre.trim(),
          tipo_formato: 'moneda',
          agregacion: 'suma',
          formula_ast: formulaAst.trim(),
        });
      }

      const campoFecha = modeloActualInfo?.campo_fecha_defecto || 'fecha_creacion';
      return reportesDinamicosService.create({
        codigo: nuevoCodigo.trim().toLowerCase(),
        nombre: nuevoNombre.trim(),
        categoria: modeloActualInfo?.categoria ?? 'GENERAL',
        modelo_base: nuevoModelo,
        formato_defecto: 'XLSX',
        orientacion_pdf: 'AUTO',
        definicion_json: {
          columnas: cols,
          parametros: [
            {
              nombre: 'periodo',
              etiqueta: 'Período',
              tipo: 'preset_fecha',
              campo_destino: campoFecha,
              operador: 'between',
              obligatorio: false,
              valor_defecto: presetPeriodo,
            },
          ],
          filtros_fijos: [],
          agrupaciones: agrupacionCampo ? [agrupacionCampo] : [],
          ordenamiento: [{ campo: campoFecha, direccion: 'desc' }],
          limite_filas: 1000,
        },
      });
    },
    onSuccess: (creado) => {
      setCrearOpen(false);
      setNuevoCodigo('');
      setNuevoNombre('');
      setFormulaNombre('');
      setFormulaAst('');
      setReporteSeleccionadoId(creado.id_reporte);
      setSuccessMsg(`Reporte '${creado.nombre}' guardado.`);
      invalidarReportes();
    },
    onError: (e: unknown) =>
      setErrorMsg(mensajeDeError(e, 'No se pudo guardar el reporte declarativo.')),
  });

  const crearSuscripcionMut = useMutation({
    mutationFn: () => {
      if (!reporteActivo) throw new Error('Seleccione un reporte primero.');
      const emails = suscEmailsTexto
        .split(',')
        .map((e) => e.trim())
        .filter(Boolean);
      return suscripcionesReportesService.create({
        reporte: reporteActivo.id_reporte,
        nombre: suscNombre.trim() || `Envío ${suscFrecuencia}: ${reporteActivo.nombre}`,
        frecuencia: suscFrecuencia,
        hora_envio: suscHora,
        minuto_envio: 0,
        dia_semana: suscFrecuencia === 'SEMANAL' ? 0 : null,
        dia_mes: suscFrecuencia === 'MENSUAL' ? 1 : null,
        formato: suscFormato,
        parametros_valores: { periodo: presetPeriodo },
        destinatarios_emails: emails,
        enviar_si_vacio: false,
      });
    },
    onSuccess: () => {
      setSuscNombre('');
      setSuscEmailsTexto('');
      setErrorMsg('');
      setSuccessMsg('Suscripción programada creada correctamente.');
      invalidarReportes();
    },
    onError: (e: unknown) =>
      setErrorMsg(mensajeDeError(e, 'No se pudo crear la suscripción por correo.')),
  });

  const enviarAhoraMut = useMutation({
    mutationFn: (idSuscripcion: string) => suscripcionesReportesService.enviarAhora(idSuscripcion),
    onSuccess: (res) => {
      setErrorMsg('');
      setSuccessMsg(
        res.enviado
          ? `Correo enviado exitosamente (${res.total_filas} filas · ${res.filename ?? ''}).`
          : `Ejecución completada sin envío (${res.estado}).`,
      );
      invalidarReportes();
    },
    onError: (e: unknown) =>
      setErrorMsg(mensajeDeError(e, 'No se pudo despachar el envío inmediato.')),
  });

  const handleImportarJson = () => {
    try {
      const parsed = JSON.parse(jsonImportTexto) as Record<string, unknown>;
      setErrorMsg('');
      importarJsonMut.mutate(parsed);
    } catch {
      setErrorMsg('El texto pegado no es un documento JSON válido.');
    }
  };

  const abrirConstructorVisual = () => {
    const primerModelo = catalogo?.modelos?.[0];
    if (primerModelo) {
      setNuevoModelo(primerModelo.modelo_base);
      setColumnasSeleccionadas(primerModelo.campos.slice(0, 4).map((c) => c.campo));
    }
    setCrearOpen(true);
  };

  const contenido = (
    <Box data-testid="reportes-dinamicos-centro">
      {errorMsg && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setErrorMsg('')}>
          {errorMsg}
        </Alert>
      )}
      {successMsg && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccessMsg('')}>
          {successMsg}
        </Alert>
      )}

      {/* Barra de generación asistida con Omni Studio IA */}
      <Card variant="outlined" sx={{ mb: 3 }}>
        <CardContent>
          <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1 }}>
            <AutoAwesomeOutlined color="primary" fontSize="small" />
            <Typography variant="subtitle1" fontWeight={700}>
              Generador Declarativo con Omni Studio IA (7.ª Primitiva · Cero eval)
            </Typography>
          </Stack>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5}>
            <TextField
              label="Pide un reporte dinámico y su programación en lenguaje natural"
              placeholder="Ej: Créame un reporte de facturas de venta del mes a la fecha agrupado por cliente y prográmalo todos los lunes a las 8am en Excel"
              value={promptIa}
              onChange={(e) => setPromptIa(e.target.value)}
              fullWidth
              size="small"
            />
            <Button
              variant="contained"
              disabled={generarConStudioIaMut.isPending || promptIa.trim().length < 5}
              onClick={() => generarConStudioIaMut.mutate(promptIa.trim())}
              sx={{ whiteSpace: 'nowrap' }}
            >
              Crear con Studio IA
            </Button>
          </Stack>
        </CardContent>
      </Card>

      {/* Selector de reportes + Plantillas 1-clic + Constructor + Portabilidad JSON */}
      <Card variant="outlined" sx={{ mb: 3 }}>
        <CardContent>
          <Stack
            direction={{ xs: 'column', md: 'row' }}
            spacing={2}
            justifyContent="space-between"
            alignItems={{ xs: 'stretch', md: 'center' }}
            sx={{ mb: 2 }}
          >
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ flex: 1 }}>
              <FormControl size="small" sx={{ minWidth: 280 }}>
                <InputLabel id="rep-dinamico-select-label">Reporte Dinámico</InputLabel>
                <Select
                  labelId="rep-dinamico-select-label"
                  label="Reporte Dinámico"
                  value={reporteActivo?.id_reporte ?? ''}
                  onChange={(e) => {
                    setReporteSeleccionadoId(e.target.value);
                    setResultadoPreview(null);
                  }}
                >
                  {reportes.map((r) => (
                    <MenuItem key={r.id_reporte} value={r.id_reporte}>
                      {r.nombre} ({r.categoria})
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>

              <FormControl size="small" sx={{ minWidth: 220 }}>
                <InputLabel id="preset-periodo-select-label">Preset Relativo de Fecha</InputLabel>
                <Select
                  labelId="preset-periodo-select-label"
                  label="Preset Relativo de Fecha"
                  value={presetPeriodo}
                  onChange={(e) => setPresetPeriodo(e.target.value)}
                >
                  {(catalogo?.presets_fecha ?? [
                    { codigo: 'mes_a_la_fecha', etiqueta: 'Mes a la fecha (MTD)' },
                    { codigo: 'semana_anterior', etiqueta: 'Semana anterior' },
                    { codigo: 'este_mes', etiqueta: 'Este mes completo' },
                    { codigo: 'mes_anterior', etiqueta: 'Mes anterior completo' },
                    { codigo: 'ultimos_30_dias', etiqueta: 'Últimos 30 días' },
                  ]).map((p) => (
                    <MenuItem key={p.codigo} value={p.codigo}>
                      {p.etiqueta}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Stack>

            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              <Button
                variant="outlined"
                onClick={() => cargarPlantillasMut.mutate()}
                disabled={cargarPlantillasMut.isPending}
              >
                Cargar Plantillas Ejecutivas
              </Button>
              <Button variant="outlined" onClick={abrirConstructorVisual}>
                Nuevo Reporte Visual
              </Button>
              <Button
                variant="outlined"
                startIcon={<UploadFileOutlined />}
                onClick={() => setImportOpen(true)}
              >
                Importar JSON
              </Button>
            </Stack>
          </Stack>

          {cargandoReportes ? (
            <Typography variant="body2" color="text.secondary">
              Cargando catálogo de reportes...
            </Typography>
          ) : reporteActivo ? (
            <>
              <Stack
                direction={{ xs: 'column', md: 'row' }}
                justifyContent="space-between"
                alignItems={{ xs: 'flex-start', md: 'center' }}
                spacing={1.5}
              >
                <Box>
                  <Stack direction="row" spacing={1} alignItems="center">
                    <Typography variant="h6">{reporteActivo.nombre}</Typography>
                    <Chip size="small" label={reporteActivo.modelo_base} variant="outlined" />
                    {reporteActivo.es_plantilla_sistema && (
                      <Chip size="small" color="info" label="Plantilla Ejecutiva" />
                    )}
                  </Stack>
                  <Typography variant="body2" color="text.secondary">
                    {reporteActivo.descripcion || 'Sin descripción adicional.'}
                  </Typography>
                </Box>

                <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                  <Button
                    variant="contained"
                    startIcon={<PlayArrowOutlined />}
                    disabled={ejecutarPreviewMut.isPending}
                    onClick={() => ejecutarPreviewMut.mutate(reporteActivo)}
                  >
                    Vista previa en vivo
                  </Button>
                  {FORMATOS_EXPORT.map((fmt) => (
                    <Button
                      key={fmt}
                      variant="outlined"
                      size="small"
                      startIcon={<DownloadOutlined />}
                      disabled={exportarBinarioMut.isPending}
                      onClick={() =>
                        exportarBinarioMut.mutate({ rep: reporteActivo, formato: fmt })
                      }
                    >
                      {fmt}
                    </Button>
                  ))}
                  <Button
                    variant="text"
                    size="small"
                    disabled={exportarJsonMut.isPending}
                    onClick={() => exportarJsonMut.mutate(reporteActivo)}
                  >
                    Exportar JSON
                  </Button>
                </Stack>
              </Stack>
            </>
          ) : (
            <Typography variant="body2" color="text.secondary">
              Aún no hay reportes dinámicos en esta empresa. Haz clic en &ldquo;Cargar Plantillas
              Ejecutivas&rdquo; o pide uno con Omni Studio IA.
            </Typography>
          )}
        </CardContent>
      </Card>

      {/* Tabla de Vista Previa Interactiva (con grupos, subtotales y total general) */}
      {resultadoPreview && (
        <Card variant="outlined" sx={{ mb: 3 }} data-testid="reporte-preview-card">
          <CardContent>
            <Stack
              direction="row"
              justifyContent="space-between"
              alignItems="center"
              sx={{ mb: 1.5 }}
            >
              <Typography variant="subtitle1" fontWeight={700}>
                Vista Previa: {resultadoPreview.metadatos.reporte_nombre}
              </Typography>
              <Chip
                size="small"
                color="primary"
                label={`${resultadoPreview.total_filas} fila(s)${resultadoPreview.truncado ? ' (truncado)' : ''}`}
              />
            </Stack>

            <TableContainer component={Paper} variant="outlined" sx={{ maxHeight: 440 }}>
              <Table size="small" stickyHeader>
                <TableHead>
                  <TableRow>
                    {resultadoPreview.columnas.map((col) => (
                      <TableCell key={col.campo} sx={{ fontWeight: 700 }}>
                        {col.etiqueta}
                      </TableCell>
                    ))}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {resultadoPreview.filas_estructuradas.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={Math.max(1, resultadoPreview.columnas.length)}>
                        Sin registros para los parámetros seleccionados.
                      </TableCell>
                    </TableRow>
                  ) : (
                    resultadoPreview.filas_estructuradas.map((fila, idx) => {
                      if (fila.estilo === 'grupo') {
                        return (
                          <TableRow key={`grp-${idx}`} sx={{ bgcolor: 'action.selected' }}>
                            <TableCell
                              colSpan={Math.max(1, resultadoPreview.columnas.length)}
                              sx={{ fontWeight: 700 }}
                            >
                              {String(fila.valores[0] ?? '')}
                            </TableCell>
                          </TableRow>
                        );
                      }
                      const esResumen = fila.estilo === 'subtotal' || fila.estilo === 'total';
                      return (
                        <TableRow
                          key={`row-${idx}`}
                          sx={
                            fila.estilo === 'total'
                              ? { bgcolor: 'primary.main' }
                              : fila.estilo === 'subtotal'
                                ? { bgcolor: 'action.hover' }
                                : undefined
                          }
                        >
                          {resultadoPreview.columnas.map((col, cIdx) => {
                            const val = cIdx < fila.valores.length ? fila.valores.at(cIdx) : '';
                            return (
                              <TableCell
                                key={`${idx}-${col.campo}`}
                                sx={{
                                  fontWeight: esResumen ? 700 : 400,
                                  color:
                                    fila.estilo === 'total'
                                      ? 'primary.contrastText'
                                      : 'text.primary',
                                }}
                              >
                                {val === null || val === undefined
                                  ? ''
                                  : typeof val === 'boolean'
                                    ? val
                                      ? 'Sí'
                                      : 'No'
                                    : String(val)}
                              </TableCell>
                            );
                          })}
                        </TableRow>
                      );
                    })
                  )}
                </TableBody>
              </Table>
            </TableContainer>
          </CardContent>
        </Card>
      )}

      {/* Panel de Suscripciones Programadas por Correo */}
      {reporteActivo && (
        <Card variant="outlined" data-testid="suscripciones-reportes-panel">
          <CardContent>
            <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5 }}>
              <ScheduleSendOutlined color="primary" fontSize="small" />
              <Typography variant="subtitle1" fontWeight={700}>
                Suscripciones Programadas por Correo ({reporteActivo.nombre})
              </Typography>
            </Stack>

            <Stack
              direction={{ xs: 'column', md: 'row' }}
              spacing={1.5}
              alignItems={{ xs: 'stretch', md: 'center' }}
              sx={{ mb: 2 }}
            >
              <TextField
                label="Nombre de suscripción"
                size="small"
                value={suscNombre}
                onChange={(e) => setSuscNombre(e.target.value)}
                sx={{ minWidth: 200 }}
              />
              <FormControl size="small" sx={{ minWidth: 140 }}>
                <InputLabel id="susc-frec-label">Frecuencia</InputLabel>
                <Select
                  labelId="susc-frec-label"
                  label="Frecuencia"
                  value={suscFrecuencia}
                  onChange={(e) => setSuscFrecuencia(e.target.value as FrecuenciaSuscripcion)}
                >
                  <MenuItem value="DIARIA">Diaria</MenuItem>
                  <MenuItem value="SEMANAL">Semanal</MenuItem>
                  <MenuItem value="QUINCENAL">Quincenal</MenuItem>
                  <MenuItem value="MENSUAL">Mensual</MenuItem>
                </Select>
              </FormControl>
              <FormControl size="small" sx={{ minWidth: 110 }}>
                <InputLabel id="susc-fmt-label">Formato</InputLabel>
                <Select
                  labelId="susc-fmt-label"
                  label="Formato"
                  value={suscFormato}
                  onChange={(e) => setSuscFormato(e.target.value as FormatoReporte)}
                >
                  {FORMATOS_EXPORT.map((f) => (
                    <MenuItem key={f} value={f}>
                      {f}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <TextField
                label="Hora (0-23)"
                type="number"
                size="small"
                value={suscHora}
                onChange={(e) =>
                  setSuscHora(Math.max(0, Math.min(23, Number(e.target.value) || 0)))
                }
                sx={{ width: 110 }}
              />
              <TextField
                label="Destinatarios (correos separados por coma)"
                size="small"
                value={suscEmailsTexto}
                onChange={(e) => setSuscEmailsTexto(e.target.value)}
                fullWidth
              />
              <Button
                variant="contained"
                disabled={crearSuscripcionMut.isPending || !suscEmailsTexto.trim()}
                onClick={() => crearSuscripcionMut.mutate()}
                sx={{ whiteSpace: 'nowrap' }}
              >
                Programar envío
              </Button>
            </Stack>

            <Divider sx={{ mb: 1.5 }} />

            {suscripciones.length === 0 ? (
              <Typography variant="body2" color="text.secondary">
                No hay suscripciones activas para este reporte.
              </Typography>
            ) : (
              <Stack spacing={1}>
                {suscripciones.map((s) => (
                  <Paper
                    key={s.id_suscripcion}
                    variant="outlined"
                    sx={{ p: 1.5 }}
                  >
                    <Stack
                      direction={{ xs: 'column', sm: 'row' }}
                      justifyContent="space-between"
                      alignItems={{ xs: 'flex-start', sm: 'center' }}
                      spacing={1}
                    >
                      <Box>
                        <Typography variant="subtitle2">
                          {s.nombre} · {s.frecuencia} ({String(s.hora_envio).padStart(2, '0')}:
                          {String(s.minuto_envio).padStart(2, '0')}) · {s.formato}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          Destinatarios: {(s.destinatarios_emails ?? []).join(', ')}
                          {s.ultimo_estado ? ` · Último estado: ${s.ultimo_estado}` : ''}
                        </Typography>
                      </Box>
                      <Button
                        size="small"
                        variant="outlined"
                        disabled={enviarAhoraMut.isPending}
                        onClick={() => enviarAhoraMut.mutate(s.id_suscripcion)}
                      >
                        Enviar ahora
                      </Button>
                    </Stack>
                  </Paper>
                ))}
              </Stack>
            )}
          </CardContent>
        </Card>
      )}

      {/* Diálogo: Constructor Visual Declarativo */}
      <Dialog open={crearOpen} onClose={() => setCrearOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Constructor Declarativo de Reporte Dinámico</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              label="Código único (slug)"
              value={nuevoCodigo}
              onChange={(e) => setNuevoCodigo(e.target.value)}
              placeholder="ej: ventas_mensuales_region"
              fullWidth
            />
            <TextField
              label="Nombre del reporte"
              value={nuevoNombre}
              onChange={(e) => setNuevoNombre(e.target.value)}
              fullWidth
            />
            <FormControl fullWidth>
              <InputLabel id="constructor-modelo-label">Modelo Base Permitido</InputLabel>
              <Select
                labelId="constructor-modelo-label"
                label="Modelo Base Permitido"
                value={nuevoModelo}
                onChange={(e) => {
                  const mod = e.target.value;
                  setNuevoModelo(mod);
                  const encontrado = (catalogo?.modelos ?? []).find((m) => m.modelo_base === mod);
                  setColumnasSeleccionadas(
                    encontrado ? encontrado.campos.slice(0, 4).map((c) => c.campo) : [],
                  );
                  setAgrupacionCampo('');
                  setCampoSuma('');
                }}
              >
                {(catalogo?.modelos ?? []).map((m) => (
                  <MenuItem key={m.modelo_base} value={m.modelo_base}>
                    {m.etiqueta} ({m.modelo_base})
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <FormControl fullWidth>
              <InputLabel id="constructor-cols-label">Columnas del Reporte</InputLabel>
              <Select
                labelId="constructor-cols-label"
                label="Columnas del Reporte"
                multiple
                value={columnasSeleccionadas}
                onChange={(e) => {
                  const val = e.target.value;
                  setColumnasSeleccionadas(typeof val === 'string' ? val.split(',') : val);
                }}
              >
                {(modeloActualInfo?.campos ?? []).map((c) => (
                  <MenuItem key={c.campo} value={c.campo}>
                    {c.etiqueta} ({c.campo})
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <FormControl fullWidth>
              <InputLabel id="constructor-group-label">Agrupar por (group_by)</InputLabel>
              <Select
                labelId="constructor-group-label"
                label="Agrupar por (group_by)"
                value={agrupacionCampo}
                onChange={(e) => setAgrupacionCampo(e.target.value)}
              >
                <MenuItem value="">Sin agrupación</MenuItem>
                {(modeloActualInfo?.campos ?? []).map((c) => (
                  <MenuItem key={c.campo} value={c.campo}>
                    {c.etiqueta}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <FormControl fullWidth>
              <InputLabel id="constructor-suma-label">Columna con Subtotal / Suma</InputLabel>
              <Select
                labelId="constructor-suma-label"
                label="Columna con Subtotal / Suma"
                value={campoSuma}
                onChange={(e) => setCampoSuma(e.target.value)}
              >
                <MenuItem value="">Ninguna</MenuItem>
                {(modeloActualInfo?.campos ?? [])
                  .filter(
                    (c) =>
                      c.tipo_formato === 'moneda' ||
                      c.tipo_formato === 'numero' ||
                      c.tipo_formato === 'porcentaje',
                  )
                  .map((c) => (
                    <MenuItem key={c.campo} value={c.campo}>
                      {c.etiqueta}
                    </MenuItem>
                  ))}
              </Select>
            </FormControl>

            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5}>
              <TextField
                label="Columna calculada (opcional)"
                value={formulaNombre}
                onChange={(e) => setFormulaNombre(e.target.value)}
                placeholder="ej: Neto sin IVA"
                fullWidth
              />
              <TextField
                label="Fórmula AST segura (opcional)"
                value={formulaAst}
                onChange={(e) => setFormulaAst(e.target.value)}
                placeholder="ej: monto_total - monto_iva"
                fullWidth
              />
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCrearOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={
              crearReporteVisualMut.isPending ||
              !nuevoCodigo.trim() ||
              !nuevoNombre.trim() ||
              columnasSeleccionadas.length === 0
            }
            onClick={() => crearReporteVisualMut.mutate()}
          >
            Guardar reporte
          </Button>
        </DialogActions>
      </Dialog>

      {/* Diálogo: Importar Definición JSON Portable */}
      <Dialog open={importOpen} onClose={() => setImportOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Importar Definición JSON Portable</DialogTitle>
        <DialogContent>
          <TextField
            label="Pega el JSON exportado de un Reporte Dinámico"
            multiline
            minRows={8}
            value={jsonImportTexto}
            onChange={(e) => setJsonImportTexto(e.target.value)}
            fullWidth
            sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setImportOpen(false)}>Cancelar</Button>
          <Button
            variant="contained"
            disabled={importarJsonMut.isPending || !jsonImportTexto.trim()}
            onClick={handleImportarJson}
          >
            Validar e importar
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );

  if (embedded) {
    return contenido;
  }

  return (
    <PageContainer>
      <PageHeader
        title="Centro de Reportes Dinámicos IA"
        subtitle="Consultas declarativas seguras (sin eval), agrupaciones con subtotales, exportación XLSX/PDF/CSV/XML y suscripciones por correo."
      />
      {contenido}
    </PageContainer>
  );
};

export default ReportesDinamicosPage;
