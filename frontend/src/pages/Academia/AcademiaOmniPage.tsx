import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Divider,
  FormControlLabel,
  LinearProgress,
  Paper,
  Radio,
  RadioGroup,
  Stack,
  Switch,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tabs,
  TextField,
  Typography,
} from '@mui/material';
import CheckCircleOutline from '@mui/icons-material/CheckCircleOutline';
import DownloadOutlined from '@mui/icons-material/DownloadOutlined';
import EmojiEventsOutlined from '@mui/icons-material/EmojiEventsOutlined';
import FactCheckOutlined from '@mui/icons-material/FactCheckOutlined';
import LaunchOutlined from '@mui/icons-material/LaunchOutlined';
import PlayArrowOutlined from '@mui/icons-material/PlayArrowOutlined';
import QuizOutlined from '@mui/icons-material/QuizOutlined';
import SchoolOutlined from '@mui/icons-material/SchoolOutlined';
import VerifiedOutlined from '@mui/icons-material/VerifiedOutlined';
import { PageContainer, PageHeader } from '../../components/ui';
import { academiaKeys } from '../../lib/queryKeys';
import {
  academiaService,
  type CeldaMatrizCertificacion,
  type CodigoRutaAcademia,
  type ResultadoRespuestaExamen,
  type RutaAcademia,
  type SesionExamenIniciada,
} from '../../services/academiaService';
import { mensajeDeError } from '../../utils/api';
import { getEmpresaId } from '../../utils/empresa';
import { SimuladorSandboxPanel } from './SimuladoresSandbox';

function descargarBlobPdf(blob: Blob, filename: string): void {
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

function obtenerCeldaRutaSegura(
  rutasRecord: Record<string, CeldaMatrizCertificacion>,
  codigoRuta: string,
): CeldaMatrizCertificacion | undefined {
  const entry = Object.entries(rutasRecord).find(([k]) => k === codigoRuta);
  return entry ? entry[1] : undefined;
}

export const AcademiaOmniPage: React.FC = () => {
  const empresaId = getEmpresaId() || '';
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [vistaPrincipal, setVistaPrincipal] = useState<'APRENDIZAJE' | 'EQUIPO'>('APRENDIZAJE');
  const [codigoRutaActiva, setCodigoRutaActiva] = useState<CodigoRutaAcademia>('ESENCIAL_OMNI');
  const [subTabRuta, setSubTabRuta] = useState<'LECCIONES' | 'SIMULADOR' | 'MISIONES' | 'EXAMEN'>(
    'LECCIONES',
  );

  const [errorMsg, setErrorMsg] = useState<string>('');
  const [successMsg, setSuccessMsg] = useState<string>('');

  // Estado del Examen Final Anti-Trampa (paso a paso)
  const [sesionExamen, setSesionExamen] = useState<SesionExamenIniciada | null>(null);
  const [indicePreguntaActual, setIndicePreguntaActual] = useState<number>(0);
  const [respuestasMapa, setRespuestasMapa] = useState<Map<number, number>>(() => new Map());
  const [resultadoExamen, setResultadoExamen] = useState<ResultadoRespuestaExamen | null>(null);

  // Estado local del formulario de políticas gerenciales
  const [umbralInput, setUmbralInput] = useState<number>(85);
  const [exigirPosInput, setExigirPosInput] = useState<boolean>(false);
  const [habilitarMisionesInput, setHabilitarMisionesInput] = useState<boolean>(true);

  const { data: catalogo, isLoading: cargandoCatalogo } = useQuery({
    queryKey: academiaKeys.catalogo(empresaId, false),
    queryFn: () => academiaService.getCatalogo(false),
  });

  const puedeGestionar = Boolean(catalogo?.puede_gestionar_academia);

  const { data: tableroEquipo, isLoading: cargandoTablero } = useQuery({
    queryKey: academiaKeys.tableroEquipo(empresaId),
    queryFn: () => academiaService.getTableroEquipo(),
    enabled: puedeGestionar && vistaPrincipal === 'EQUIPO',
  });

  useEffect(() => {
    if (catalogo?.configuracion) {
      setUmbralInput(catalogo.configuracion.umbral_aprobacion_examen);
      setExigirPosInput(catalogo.configuracion.exigir_certificacion_pos);
      setHabilitarMisionesInput(catalogo.configuracion.habilitar_misiones_reales);
    }
  }, [catalogo?.configuracion]);

  const rutas: RutaAcademia[] = useMemo(() => catalogo?.rutas ?? [], [catalogo?.rutas]);

  const rutaActiva: RutaAcademia | undefined = useMemo(
    () => rutas.find((r) => r.codigo === codigoRutaActiva) ?? rutas[0],
    [rutas, codigoRutaActiva],
  );

  const refrescarAcademia = () => {
    void queryClient.invalidateQueries({ queryKey: academiaKeys.all() });
  };

  const leccionMutation = useMutation({
    mutationFn: (payload: { codigo_ruta: CodigoRutaAcademia; codigo_leccion: string }) =>
      academiaService.completarLeccion(payload),
    onSuccess: (prog) => {
      setErrorMsg('');
      setSuccessMsg(`Lección completada (+25 XP · Avance ruta: ${prog.porcentaje_avance} %).`);
      refrescarAcademia();
    },
    onError: (err) => setErrorMsg(mensajeDeError(err)),
  });

  const simuladorMutation = useMutation({
    mutationFn: (payload: {
      codigo_ruta: CodigoRutaAcademia;
      codigo_simulador: string;
      puntaje_obtenido: number;
      datos_ejercicio: Record<string, unknown>;
    }) => academiaService.completarSimulador(payload),
    onSuccess: (res) => {
      setErrorMsg('');
      setSuccessMsg(
        `Simulador sandbox acreditado en servidor (+60 XP · Avance ruta: ${res.progreso.porcentaje_avance} %).`,
      );
      refrescarAcademia();
    },
    onError: (err) => setErrorMsg(mensajeDeError(err)),
  });

  const iniciarMisionMutation = useMutation({
    mutationFn: (codigoMision: string) => academiaService.iniciarMision(codigoMision),
    onSuccess: (res) => {
      setErrorMsg('');
      setSuccessMsg(
        `Misión iniciada. Realiza la acción en ${res.ruta_frontend} y vuelve para verificarla.`,
      );
      refrescarAcademia();
    },
    onError: (err) => setErrorMsg(mensajeDeError(err)),
  });

  const verificarMisionMutation = useMutation({
    mutationFn: (codigoMision: string) => academiaService.verificarMision(codigoMision),
    onSuccess: (res) => {
      if (res.cumplida) {
        setErrorMsg('');
        setSuccessMsg(res.mensaje);
      } else {
        setSuccessMsg('');
        setErrorMsg(res.mensaje);
      }
      refrescarAcademia();
    },
    onError: (err) => setErrorMsg(mensajeDeError(err)),
  });

  const iniciarExamenMutation = useMutation({
    mutationFn: (codigoRuta: CodigoRutaAcademia) => academiaService.iniciarExamen(codigoRuta),
    onSuccess: (sesion) => {
      setErrorMsg('');
      setSuccessMsg('');
      setSesionExamen(sesion);
      setIndicePreguntaActual(0);
      setRespuestasMapa(new Map());
      setResultadoExamen(null);
    },
    onError: (err) => setErrorMsg(mensajeDeError(err)),
  });

  const enviarExamenMutation = useMutation({
    mutationFn: (payload: { idSesion: string; respuestas: Record<string, number> }) =>
      academiaService.responderExamen(payload.idSesion, { respuestas: payload.respuestas }),
    onSuccess: (res) => {
      setResultadoExamen(res);
      setSesionExamen(null);
      if (res.aprobado) {
        setErrorMsg('');
        setSuccessMsg(
          `¡Felicitaciones! Aprobaste con ${res.puntaje_porcentaje ?? 0} %. Certificado emitido: ${res.codigo_certificado ?? ''}.`,
        );
      } else {
        setSuccessMsg('');
        setErrorMsg(
          `Obtuviste ${res.puntaje_porcentaje ?? 0} % (mínimo requerido: ${res.umbral_requerido} %). Revisa la retroalimentación y vuelve a intentarlo.`,
        );
      }
      refrescarAcademia();
    },
    onError: (err) => setErrorMsg(mensajeDeError(err)),
  });

  const guardarConfigMutation = useMutation({
    mutationFn: () =>
      academiaService.guardarConfiguracion(
        {
          umbral_aprobacion_examen: umbralInput,
          exigir_certificacion_pos: exigirPosInput,
          habilitar_misiones_reales: habilitarMisionesInput,
          activo: true,
        },
        catalogo?.configuracion?.id_configuracion,
      ),
    onSuccess: () => {
      setErrorMsg('');
      setSuccessMsg('Políticas corporativas de Academia Omni 360 actualizadas.');
      refrescarAcademia();
    },
    onError: (err) => setErrorMsg(mensajeDeError(err)),
  });

  const handleDescargarCertificado = async (codigoRuta: CodigoRutaAcademia) => {
    try {
      setErrorMsg('');
      const blob = await academiaService.descargarCertificadoPdf(codigoRuta);
      descargarBlobPdf(blob, `certificado_${codigoRuta.toLowerCase()}_omni360.pdf`);
      setSuccessMsg(`Certificado PDF de ${codigoRuta} descargado.`);
    } catch (err) {
      setErrorMsg(mensajeDeError(err));
    }
  };

  const preguntaActual = useMemo(() => {
    if (!sesionExamen) return undefined;
    return sesionExamen.preguntas.find((p) => p.indice === indicePreguntaActual);
  }, [sesionExamen, indicePreguntaActual]);

  const opcionActualSeleccionada = respuestasMapa.get(indicePreguntaActual);

  const handleSeleccionarOpcionExamen = (opcionIdx: number) => {
    setRespuestasMapa((prev) => {
      const next = new Map(prev);
      next.set(indicePreguntaActual, opcionIdx);
      return next;
    });
  };

  const handleCalificarExamen = () => {
    if (!sesionExamen) return;
    const objRespuestas: Record<string, number> = Object.fromEntries(
      Array.from(respuestasMapa.entries()).map(([idx, opt]) => [String(idx), opt]),
    );
    enviarExamenMutation.mutate({
      idSesion: sesionExamen.id_sesion_examen,
      respuestas: objRespuestas,
    });
  };

  if (cargandoCatalogo) {
    return (
      <PageContainer>
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
          <CircularProgress />
        </Box>
      </PageContainer>
    );
  }

  return (
    <PageContainer>
      <PageHeader
        title="Academia Omni 360"
        subtitle="Entrenamiento interactivo por rol con simuladores sandbox en memoria, misiones reales verificadas y certificación oficial"
      />

      {errorMsg && (
        <Alert severity="error" onClose={() => setErrorMsg('')} sx={{ mb: 2 }}>
          {errorMsg}
        </Alert>
      )}
      {successMsg && (
        <Alert severity="success" onClose={() => setSuccessMsg('')} sx={{ mb: 2 }}>
          {successMsg}
        </Alert>
      )}

      {/* Resumen gamificado del usuario */}
      <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ mb: 3 }}>
        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Stack direction="row" spacing={1.5} alignItems="center">
              <EmojiEventsOutlined color="warning" fontSize="large" />
              <Box>
                <Typography variant="caption" color="text.secondary">
                  Experiencia Total Acumulada
                </Typography>
                <Typography variant="h5" sx={{ fontWeight: 700 }}>
                  {catalogo?.resumen_usuario.puntos_xp_totales ?? 0} XP
                </Typography>
              </Box>
            </Stack>
          </CardContent>
        </Card>
        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Stack direction="row" spacing={1.5} alignItems="center">
              <VerifiedOutlined color="success" fontSize="large" />
              <Box>
                <Typography variant="caption" color="text.secondary">
                  Certificados Oficiales Emitidos
                </Typography>
                <Typography variant="h5" sx={{ fontWeight: 700 }}>
                  {catalogo?.resumen_usuario.certificados_emitidos ?? 0} /{' '}
                  {catalogo?.resumen_usuario.rutas_disponibles ?? 0}
                </Typography>
              </Box>
            </Stack>
          </CardContent>
        </Card>
        <Card sx={{ flex: 1 }}>
          <CardContent>
            <Stack direction="row" spacing={1.5} alignItems="center">
              <SchoolOutlined color="primary" fontSize="large" />
              <Box sx={{ flex: 1 }}>
                <Typography variant="caption" color="text.secondary">
                  Avance Global en Rutas Activas
                </Typography>
                <Typography variant="h5" sx={{ fontWeight: 700 }}>
                  {catalogo?.resumen_usuario.porcentaje_avance_global ?? 0} %
                </Typography>
                <LinearProgress
                  variant="determinate"
                  value={catalogo?.resumen_usuario.porcentaje_avance_global ?? 0}
                  sx={{ mt: 0.5, height: 6, borderRadius: 3 }}
                />
              </Box>
            </Stack>
          </CardContent>
        </Card>
      </Stack>

      {puedeGestionar && (
        <Tabs
          value={vistaPrincipal}
          onChange={(_e, val: 'APRENDIZAJE' | 'EQUIPO') => setVistaPrincipal(val)}
          sx={{ mb: 3, borderBottom: 1, borderColor: 'divider' }}
        >
          <Tab value="APRENDIZAJE" label="Mis Rutas, Simuladores & Certificación" />
          <Tab value="EQUIPO" label="Progreso del Equipo & Políticas" />
        </Tabs>
      )}

      {vistaPrincipal === 'APRENDIZAJE' && (
        <>
          {/* 1. Tarjetas de las Rutas por Rol */}
          <Typography variant="h6" sx={{ fontWeight: 700, mb: 1.5 }}>
            Rutas de Certificación Adaptadas a tu Empresa
          </Typography>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' },
              gap: 2,
              mb: 3,
            }}
          >
            {rutas.map((ruta) => {
              const seleccionada = rutaActiva?.codigo === ruta.codigo;
              return (
                <Card
                  key={ruta.codigo}
                  variant={seleccionada ? 'elevation' : 'outlined'}
                  onClick={() => {
                    setCodigoRutaActiva(ruta.codigo);
                    setSesionExamen(null);
                    setResultadoExamen(null);
                  }}
                  sx={{
                    cursor: 'pointer',
                    borderWidth: seleccionada ? 2 : 1,
                    borderStyle: 'solid',
                    borderColor: seleccionada ? 'primary.main' : 'divider',
                  }}
                >
                  <CardContent>
                    <Stack
                      direction="row"
                      justifyContent="space-between"
                      alignItems="flex-start"
                      spacing={1}
                      sx={{ mb: 1 }}
                    >
                      <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                        {ruta.titulo}
                      </Typography>
                      <Chip size="small" label={`${ruta.progreso.puntos_xp} XP`} color="primary" />
                    </Stack>
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
                      {ruta.subtitulo}
                    </Typography>

                    <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mb: 1.5 }}>
                      {ruta.recomendada && (
                        <Chip size="small" color="secondary" label="Recomendada para tu empresa" />
                      )}
                      <Chip
                        size="small"
                        variant="outlined"
                        label={
                          ruta.modulo_asociado
                            ? `Módulo: ${ruta.modulo_asociado}`
                            : 'Núcleo Omni ERP'
                        }
                      />
                      {ruta.progreso.certificado_emitido && (
                        <Chip
                          size="small"
                          color="success"
                          icon={<VerifiedOutlined />}
                          label="Certificada"
                        />
                      )}
                    </Stack>

                    <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.5 }}>
                      <Typography variant="caption" color="text.secondary">
                        Progreso de ruta
                      </Typography>
                      <Typography variant="caption" sx={{ fontWeight: 700 }}>
                        {ruta.progreso.porcentaje_avance} %
                      </Typography>
                    </Stack>
                    <LinearProgress
                      variant="determinate"
                      value={ruta.progreso.porcentaje_avance}
                      color={ruta.progreso.certificado_emitido ? 'success' : 'primary'}
                      sx={{ height: 7, borderRadius: 3, mb: 1.5 }}
                    />

                    {ruta.progreso.certificado_emitido && (
                      <Button
                        size="small"
                        variant="outlined"
                        color="success"
                        startIcon={<DownloadOutlined />}
                        onClick={(e) => {
                          e.stopPropagation();
                          void handleDescargarCertificado(ruta.codigo);
                        }}
                        fullWidth
                      >
                        Descargar Certificado PDF ({ruta.progreso.codigo_certificado})
                      </Button>
                    )}
                  </CardContent>
                </Card>
              );
            })}
          </Box>

          {/* 2. Detalle interactivo de la Ruta Seleccionada */}
          {rutaActiva && (
            <Paper variant="outlined" sx={{ p: { xs: 2, md: 3 } }}>
              <Stack
                direction={{ xs: 'column', sm: 'row' }}
                justifyContent="space-between"
                alignItems={{ xs: 'flex-start', sm: 'center' }}
                spacing={1}
                sx={{ mb: 2 }}
              >
                <Box>
                  <Typography variant="h6" sx={{ fontWeight: 700 }}>
                    {rutaActiva.titulo}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Duración estimada: {rutaActiva.duracion_estimada_min} min · Umbral examen
                    oficial: {catalogo?.configuracion.umbral_aprobacion_examen ?? 85} %
                  </Typography>
                </Box>
                {rutaActiva.progreso.certificado_emitido && (
                  <Button
                    variant="contained"
                    color="success"
                    startIcon={<DownloadOutlined />}
                    onClick={() => void handleDescargarCertificado(rutaActiva.codigo)}
                  >
                    Certificado PDF Oficial
                  </Button>
                )}
              </Stack>

              <Tabs
                value={subTabRuta}
                onChange={(
                  _e,
                  v: 'LECCIONES' | 'SIMULADOR' | 'MISIONES' | 'EXAMEN',
                ) => setSubTabRuta(v)}
                variant="scrollable"
                scrollButtons="auto"
                sx={{ mb: 2.5, borderBottom: 1, borderColor: 'divider' }}
              >
                <Tab
                  value="LECCIONES"
                  label={`1. Lecciones Guiadas (${rutaActiva.progreso.lecciones_completadas.length}/${rutaActiva.lecciones.length})`}
                />
                <Tab
                  value="SIMULADOR"
                  label={`2. Simulador Sandbox (${rutaActiva.progreso.simuladores_completados.length}/${rutaActiva.simuladores.length})`}
                />
                <Tab
                  value="MISIONES"
                  label={`3. Misiones Prácticas (${rutaActiva.progreso.misiones_completadas.length}/${rutaActiva.misiones.length})`}
                />
                <Tab value="EXAMEN" icon={<QuizOutlined />} iconPosition="start" label="4. Examen Final Anti-Trampa" />
              </Tabs>

              {/* Sub-pestaña 1: Lecciones */}
              {subTabRuta === 'LECCIONES' && (
                <Stack spacing={2}>
                  {rutaActiva.lecciones.map((lec, idx) => {
                    const completada = rutaActiva.progreso.lecciones_completadas.includes(
                      lec.codigo,
                    );
                    return (
                      <Card key={lec.codigo} variant="outlined">
                        <CardContent>
                          <Stack
                            direction={{ xs: 'column', sm: 'row' }}
                            justifyContent="space-between"
                            alignItems={{ xs: 'flex-start', sm: 'center' }}
                            spacing={1}
                            sx={{ mb: 1 }}
                          >
                            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                              Lección {idx + 1}: {lec.titulo}
                            </Typography>
                            {completada ? (
                              <Chip
                                size="small"
                                color="success"
                                icon={<CheckCircleOutline />}
                                label="Completada (+25 XP)"
                              />
                            ) : (
                              <Button
                                size="small"
                                variant="contained"
                                disabled={leccionMutation.isPending}
                                onClick={() =>
                                  leccionMutation.mutate({
                                    codigo_ruta: rutaActiva.codigo,
                                    codigo_leccion: lec.codigo,
                                  })
                                }
                              >
                                Marcar lección completada
                              </Button>
                            )}
                          </Stack>
                          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                            {lec.resumen}
                          </Typography>
                          <Box component="ol" sx={{ pl: 2.5, my: 0 }}>
                            {lec.pasos.map((paso) => (
                              <Typography
                                component="li"
                                variant="body2"
                                key={paso}
                                sx={{ mb: 0.5 }}
                              >
                                {paso}
                              </Typography>
                            ))}
                          </Box>
                        </CardContent>
                      </Card>
                    );
                  })}
                </Stack>
              )}

              {/* Sub-pestaña 2: Simuladores Sandbox en Memoria */}
              {subTabRuta === 'SIMULADOR' && (
                <Box>
                  <Alert severity="info" sx={{ mb: 2 }}>
                    <strong>Modo Sandbox 100 % en Memoria:</strong> practica cálculos reales de
                    Omni ERP sin crear facturas, pagos ni movimientos en la base de datos productiva.
                  </Alert>
                  {rutaActiva.simuladores.map((sim) => (
                    <SimuladorSandboxPanel
                      key={sim.codigo}
                      simulador={sim}
                      completado={rutaActiva.progreso.simuladores_completados.includes(sim.codigo)}
                      guardando={simuladorMutation.isPending}
                      onCompletar={(puntaje, datosEjercicio) =>
                        simuladorMutation.mutate({
                          codigo_ruta: rutaActiva.codigo,
                          codigo_simulador: sim.codigo,
                          puntaje_obtenido: puntaje,
                          datos_ejercicio: datosEjercicio,
                        })
                      }
                    />
                  ))}
                </Box>
              )}

              {/* Sub-pestaña 3: Misiones Prácticas Reales Verificadas por Servidor */}
              {subTabRuta === 'MISIONES' && (
                <Stack spacing={2}>
                  {rutaActiva.misiones.map((mis) => {
                    const cumplida =
                      rutaActiva.progreso.misiones_completadas.includes(mis.codigo) ||
                      mis.estado_usuario?.estado === 'COMPLETADA';
                    const iniciada = Boolean(mis.estado_usuario?.iniciada_en);
                    return (
                      <Card key={mis.codigo} variant="outlined">
                        <CardContent>
                          <Stack
                            direction={{ xs: 'column', sm: 'row' }}
                            justifyContent="space-between"
                            alignItems={{ xs: 'flex-start', sm: 'center' }}
                            spacing={1}
                            sx={{ mb: 1 }}
                          >
                            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                              {mis.titulo}
                            </Typography>
                            <Chip
                              size="small"
                              color={cumplida ? 'success' : iniciada ? 'warning' : 'default'}
                              label={
                                cumplida
                                  ? 'Verificada en servidor (+80 XP)'
                                  : iniciada
                                    ? 'En progreso'
                                    : 'Pendiente de iniciar'
                              }
                            />
                          </Stack>
                          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                            {mis.instrucciones}
                          </Typography>

                          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5}>
                            <Button
                              variant={iniciada ? 'outlined' : 'contained'}
                              startIcon={<PlayArrowOutlined />}
                              disabled={cumplida || iniciarMisionMutation.isPending}
                              onClick={() => iniciarMisionMutation.mutate(mis.codigo)}
                            >
                              {iniciada ? 'Reiniciar marca de tiempo' : '1. Iniciar misión'}
                            </Button>
                            <Button
                              variant="outlined"
                              startIcon={<LaunchOutlined />}
                              onClick={() => navigate(mis.ruta_frontend)}
                            >
                              2. Ir al módulo ({mis.ruta_frontend})
                            </Button>
                            <Button
                              variant="contained"
                              color="success"
                              startIcon={<FactCheckOutlined />}
                              disabled={!iniciada || cumplida || verificarMisionMutation.isPending}
                              onClick={() => verificarMisionMutation.mutate(mis.codigo)}
                            >
                              3. Verificar cumplimiento en servidor
                            </Button>
                          </Stack>
                        </CardContent>
                      </Card>
                    );
                  })}
                </Stack>
              )}

              {/* Sub-pestaña 4: Examen Final Anti-Trampa */}
              {subTabRuta === 'EXAMEN' && (
                <Box>
                  {!sesionExamen && (
                    <Card variant="outlined" sx={{ mb: 2 }}>
                      <CardContent>
                        <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 1 }}>
                          Evaluación Oficial de Competencia Operativa — {rutaActiva.titulo}
                        </Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                          El servidor seleccionará y barajará preguntas prácticas de un banco de{' '}
                          {rutaActiva.total_preguntas_banco} reactivos sin exponer las respuestas
                          correctas en el navegador. Necesitas al menos{' '}
                          <strong>
                            {catalogo?.configuracion.umbral_aprobacion_examen ?? 85} %
                          </strong>{' '}
                          para obtener tu Certificado PDF oficial. Mejor puntaje registrado:{' '}
                          <strong>{rutaActiva.progreso.puntaje_mejor_examen} %</strong>.
                        </Typography>
                        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5}>
                          <Button
                            variant="contained"
                            startIcon={<QuizOutlined />}
                            disabled={iniciarExamenMutation.isPending}
                            onClick={() => iniciarExamenMutation.mutate(rutaActiva.codigo)}
                          >
                            Iniciar examen oficial anti-trampa
                          </Button>
                          {rutaActiva.progreso.certificado_emitido && (
                            <Button
                              variant="outlined"
                              color="success"
                              startIcon={<DownloadOutlined />}
                              onClick={() => void handleDescargarCertificado(rutaActiva.codigo)}
                            >
                              Descargar Certificado PDF ({rutaActiva.progreso.codigo_certificado})
                            </Button>
                          )}
                        </Stack>
                      </CardContent>
                    </Card>
                  )}

                  {sesionExamen && preguntaActual && (
                    <Card variant="outlined">
                      <CardContent>
                        <Stack
                          direction="row"
                          justifyContent="space-between"
                          alignItems="center"
                          sx={{ mb: 1 }}
                        >
                          <Typography variant="subtitle2" color="primary">
                            Pregunta {indicePreguntaActual + 1} de {sesionExamen.total_preguntas} ·
                            Tema: {preguntaActual.tema.toUpperCase()}
                          </Typography>
                          <Chip
                            size="small"
                            label={`Umbral: ${sesionExamen.umbral_requerido} %`}
                          />
                        </Stack>
                        <LinearProgress
                          variant="determinate"
                          value={
                            ((indicePreguntaActual + 1) / Math.max(1, sesionExamen.total_preguntas)) *
                            100
                          }
                          sx={{ mb: 2, height: 8, borderRadius: 4 }}
                        />

                        <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 2 }}>
                          {preguntaActual.pregunta}
                        </Typography>

                        <RadioGroup
                          value={
                            opcionActualSeleccionada !== undefined
                              ? String(opcionActualSeleccionada)
                              : ''
                          }
                          onChange={(e) =>
                            handleSeleccionarOpcionExamen(Number.parseInt(e.target.value, 10))
                          }
                        >
                          {preguntaActual.opciones.map((textoOpcion, optIdx) => (
                            <Paper
                              key={textoOpcion}
                              variant="outlined"
                              sx={{ px: 1.5, py: 0.5, mb: 1 }}
                            >
                              <FormControlLabel
                                value={String(optIdx)}
                                control={<Radio />}
                                label={textoOpcion}
                                sx={{ width: '100%', m: 0 }}
                              />
                            </Paper>
                          ))}
                        </RadioGroup>

                        <Divider sx={{ my: 2 }} />
                        <Stack direction="row" justifyContent="space-between">
                          <Button
                            variant="outlined"
                            disabled={indicePreguntaActual === 0}
                            onClick={() =>
                              setIndicePreguntaActual((prev) => Math.max(0, prev - 1))
                            }
                          >
                            Anterior
                          </Button>
                          {indicePreguntaActual + 1 < sesionExamen.total_preguntas ? (
                            <Button
                              variant="contained"
                              disabled={opcionActualSeleccionada === undefined}
                              onClick={() => setIndicePreguntaActual((prev) => prev + 1)}
                            >
                              Siguiente pregunta
                            </Button>
                          ) : (
                            <Button
                              variant="contained"
                              color="success"
                              disabled={
                                respuestasMapa.size < sesionExamen.total_preguntas ||
                                enviarExamenMutation.isPending
                              }
                              onClick={handleCalificarExamen}
                            >
                              Enviar y calificar en servidor
                            </Button>
                          )}
                        </Stack>
                      </CardContent>
                    </Card>
                  )}

                  {resultadoExamen && (
                    <Card variant="outlined" sx={{ mt: 2 }}>
                      <CardContent>
                        <Stack
                          direction={{ xs: 'column', sm: 'row' }}
                          justifyContent="space-between"
                          alignItems={{ xs: 'flex-start', sm: 'center' }}
                          spacing={1}
                          sx={{ mb: 1.5 }}
                        >
                          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                            Resultado Oficial: {resultadoExamen.puntaje_porcentaje ?? 0} % (
                            {resultadoExamen.aciertos ?? 0}/{resultadoExamen.total_preguntas}{' '}
                            aciertos)
                          </Typography>
                          {resultadoExamen.certificado_emitido && (
                            <Button
                              variant="contained"
                              color="success"
                              startIcon={<DownloadOutlined />}
                              onClick={() =>
                                void handleDescargarCertificado(resultadoExamen.codigo_ruta)
                              }
                            >
                              Descargar Certificado PDF ({resultadoExamen.codigo_certificado})
                            </Button>
                          )}
                        </Stack>
                        <Stack spacing={1}>
                          {(resultadoExamen.retroalimentacion ?? []).map((item) => (
                            <Alert
                              key={item.indice}
                              severity={item.es_correcta ? 'success' : 'warning'}
                            >
                              <strong>Pregunta {item.indice + 1}:</strong> {item.explicacion}
                            </Alert>
                          ))}
                        </Stack>
                      </CardContent>
                    </Card>
                  )}
                </Box>
              )}
            </Paper>
          )}
        </>
      )}

      {/* 5. Pestaña Gerencial: Progreso del Equipo & Políticas */}
      {vistaPrincipal === 'EQUIPO' && puedeGestionar && (
        <Stack spacing={3}>
          {/* Políticas Corporativas */}
          <Card variant="outlined">
            <CardContent>
              <Typography variant="h6" sx={{ fontWeight: 700, mb: 1.5 }}>
                Políticas Corporativas de Certificación
              </Typography>
              <Stack
                direction={{ xs: 'column', md: 'row' }}
                spacing={2.5}
                alignItems={{ xs: 'stretch', md: 'center' }}
              >
                <TextField
                  size="small"
                  type="number"
                  label="Umbral aprobación examen (%)"
                  value={umbralInput}
                  onChange={(e) => {
                    const v = Number.parseInt(e.target.value, 10);
                    if (!Number.isNaN(v)) setUmbralInput(Math.max(70, Math.min(100, v)));
                  }}
                  inputProps={{ min: 70, max: 100 }}
                  sx={{ maxWidth: 240 }}
                />
                <FormControlLabel
                  control={
                    <Switch
                      checked={exigirPosInput}
                      onChange={(e) => setExigirPosInput(e.target.checked)}
                    />
                  }
                  label="Exigir certificación CAJERO_POS antes de abrir sesión de caja POS"
                />
                <FormControlLabel
                  control={
                    <Switch
                      checked={habilitarMisionesInput}
                      onChange={(e) => setHabilitarMisionesInput(e.target.checked)}
                    />
                  }
                  label="Habilitar misiones prácticas reales"
                />
                <Button
                  variant="contained"
                  disabled={guardarConfigMutation.isPending}
                  onClick={() => guardarConfigMutation.mutate()}
                >
                  Guardar políticas
                </Button>
              </Stack>
            </CardContent>
          </Card>

          {cargandoTablero ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
              <CircularProgress />
            </Box>
          ) : (
            tableroEquipo && (
              <>
                {/* KPIs del Equipo */}
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                  <Card variant="outlined" sx={{ flex: 1 }}>
                    <CardContent>
                      <Typography variant="caption" color="text.secondary">
                        Usuarios Activos en Academia
                      </Typography>
                      <Typography variant="h5" sx={{ fontWeight: 700 }}>
                        {tableroEquipo.kpis.usuarios_activos_academia} /{' '}
                        {tableroEquipo.kpis.usuarios_empresa}
                      </Typography>
                    </CardContent>
                  </Card>
                  <Card variant="outlined" sx={{ flex: 1 }}>
                    <CardContent>
                      <Typography variant="caption" color="text.secondary">
                        Avance Promedio del Equipo
                      </Typography>
                      <Typography variant="h5" sx={{ fontWeight: 700 }}>
                        {tableroEquipo.kpis.porcentaje_avance_promedio} %
                      </Typography>
                    </CardContent>
                  </Card>
                  <Card variant="outlined" sx={{ flex: 1 }}>
                    <CardContent>
                      <Typography variant="caption" color="text.secondary">
                        Total Certificados Emitidos
                      </Typography>
                      <Typography variant="h5" sx={{ fontWeight: 700 }}>
                        {tableroEquipo.kpis.total_certificados_emitidos}
                      </Typography>
                    </CardContent>
                  </Card>
                </Stack>

                {/* Leaderboard XP */}
                <Card variant="outlined">
                  <CardContent>
                    <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 1.5 }}>
                      Leaderboard del Equipo por XP
                    </Typography>
                    <TableContainer>
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell>#</TableCell>
                            <TableCell>Colaborador</TableCell>
                            <TableCell align="right">XP Total</TableCell>
                            <TableCell align="right">Certificados</TableCell>
                            <TableCell align="right">Avance Promedio</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {tableroEquipo.leaderboard.map((item) => (
                            <TableRow key={item.usuario_id}>
                              <TableCell>{item.posicion}</TableCell>
                              <TableCell>
                                {item.nombre_completo} ({item.username})
                              </TableCell>
                              <TableCell align="right">{item.puntos_xp_totales} XP</TableCell>
                              <TableCell align="right">{item.certificados_emitidos}</TableCell>
                              <TableCell align="right">
                                {item.porcentaje_avance_promedio} %
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  </CardContent>
                </Card>

                {/* Matriz Usuario x Ruta */}
                <Card variant="outlined">
                  <CardContent>
                    <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 1.5 }}>
                      Matriz de Certificación por Colaborador × Ruta
                    </Typography>
                    <TableContainer>
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell>Colaborador</TableCell>
                            {tableroEquipo.rutas_columnas.map((col) => (
                              <TableCell key={col.codigo} align="center">
                                {col.codigo}
                              </TableCell>
                            ))}
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {tableroEquipo.matriz_certificacion.map((fila) => (
                            <TableRow key={fila.usuario_id}>
                              <TableCell>{fila.nombre_completo}</TableCell>
                              {tableroEquipo.rutas_columnas.map((col) => {
                                const celda = obtenerCeldaRutaSegura(fila.rutas, col.codigo);
                                return (
                                  <TableCell key={col.codigo} align="center">
                                    {celda?.certificado_emitido ? (
                                      <Chip
                                        size="small"
                                        color="success"
                                        label={`Cert. (${celda.puntaje_mejor_examen}%)`}
                                      />
                                    ) : (
                                      <Typography variant="caption" color="text.secondary">
                                        {celda?.porcentaje_avance ?? 0} %
                                      </Typography>
                                    )}
                                  </TableCell>
                                );
                              })}
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  </CardContent>
                </Card>
              </>
            )
          )}
        </Stack>
      )}
    </PageContainer>
  );
};

export default AcademiaOmniPage;
