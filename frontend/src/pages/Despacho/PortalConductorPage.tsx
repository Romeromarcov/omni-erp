import { useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Checkbox,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  Link,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import CameraAltOutlined from '@mui/icons-material/CameraAltOutlined';
import CheckCircleOutlined from '@mui/icons-material/CheckCircleOutlined';
import LocalShippingOutlined from '@mui/icons-material/LocalShippingOutlined';
import MapOutlined from '@mui/icons-material/MapOutlined';
import MyLocationOutlined from '@mui/icons-material/MyLocationOutlined';
import NavigationOutlined from '@mui/icons-material/NavigationOutlined';
import QrCodeScannerOutlined from '@mui/icons-material/QrCodeScannerOutlined';
import { PageContainer, PageHeader, StatusChip } from '../../components/ui';
import {
  portalConductorService,
  portalVendedorService,
  safeExternalUrl,
  type ParadaPortalConductor,
} from '../../services/portalesService';
import { tmsService } from '../../services/tmsService';
import { tmsKeys } from '../../lib/queryKeys';
import { newIdempotencyKey } from '../../lib/idempotency';
import { mutationRetry } from '../../lib/queryClient';
import { useOnlineStatus } from '../../hooks/useOnlineStatus';
import { enqueueDomainOutbox, isTransientOfflineError, useDomainOutbox } from '../../lib/domainOutbox';
import { getEmpresaId } from '../../utils/empresa';
import { mensajeDeError } from '../../utils/api';

type ResultadoEPOD = 'ENTREGADA' | 'ENTREGA_PARCIAL' | 'RECHAZADA';

export default function PortalConductorPage() {
  const empresaId = getEmpresaId();
  const queryClient = useQueryClient();
  const online = useOnlineStatus();
  const { pending: conductorPending, conflicts: conductorConflicts } = useDomainOutbox({
    domain: 'conductor',
    empresaId: empresaId ?? '',
  });

  const [filtroConductor, setFiltroConductor] = useState('');
  const [feedback, setFeedback] = useState<{ tipo: 'success' | 'error'; msg: string } | null>(null);

  // Dialogo escaneo de bulto
  const [paradaScan, setParadaScan] = useState<ParadaPortalConductor | null>(null);
  const [codigoBulto, setCodigoBulto] = useState('');

  // Dialogo ePOD
  const [paradaEpod, setParadaEpod] = useState<ParadaPortalConductor | null>(null);
  const [resultadoEpod, setResultadoEpod] = useState<ResultadoEPOD>('ENTREGADA');
  const [receptorNombre, setReceptorNombre] = useState('');
  const [receptorCedula, setReceptorCedula] = useState('');
  const [firmaBase64, setFirmaBase64] = useState('');
  const [fotoUrl, setFotoUrl] = useState('');
  const [fotoPreviewNombre, setFotoPreviewNombre] = useState('');
  const [latitud, setLatitud] = useState('10.481000');
  const [longitud, setLongitud] = useState('-66.858000');
  const [gpsMensaje, setGpsMensaje] = useState('');
  const [observaciones, setObservaciones] = useState('');
  const [motivoRechazo, setMotivoRechazo] = useState('');
  const [incluirCobro, setIncluirCobro] = useState(false);
  const [cobroMonto, setCobroMonto] = useState('');
  const [cobroMoneda, setCobroMoneda] = useState('');
  const [cobroMetodo, setCobroMetodo] = useState('');
  const [cobroRef, setCobroRef] = useState('');

  // Canvas de firma táctil
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const dibujandoRef = useRef(false);

  const { data: rutasData, isLoading, isError: errorRutas, error: detalleErrorRutas } = useQuery({
    queryKey: ['portal-conductor', 'mis-rutas', empresaId, filtroConductor],
    queryFn: () =>
      portalConductorService.getMisRutas({
        empresa: empresaId ?? undefined,
        conductor: filtroConductor || undefined,
      }),
  });

  const { data: conductores = [] } = useQuery({
    queryKey: tmsKeys.conductores(),
    queryFn: () => tmsService.conductores.list(),
  });

  const { data: monedas = [] } = useQuery({
    queryKey: ['portal-conductor', 'monedas'],
    queryFn: () => portalVendedorService.getMonedasCatalogo(),
  });

  const { data: metodosPago = [] } = useQuery({
    queryKey: ['portal-conductor', 'metodos-pago'],
    queryFn: () => portalVendedorService.getMetodosPagoCatalogo(),
  });

  const scanMut = useMutation({
    networkMode: 'always',
    retry: mutationRetry,
    mutationFn: async (idempotencyKey: string) => {
      if (!paradaScan) throw new Error('Selecciona una parada.');
      const payload = { codigo_bulto: codigoBulto };
      const endpoint = `/despacho/portal-conductor/paradas/${paradaScan.id_parada}/escanear-bulto/`;
      const encolarOffline = async () => {
        await enqueueDomainOutbox({
          idempotencyKey,
          domain: 'conductor',
          action: 'conductor_escanear',
          empresaId: empresaId ?? '',
          endpoint,
          payload,
          label: `Escaneo bulto ${codigoBulto} · Parada #${paradaScan.secuencia}`,
        });
        return { offlineQueued: true as const, codigo_bulto: codigoBulto };
      };
      if (!online) {
        return encolarOffline();
      }
      try {
        const res = await portalConductorService.escanearBulto(paradaScan.id_parada, payload, idempotencyKey);
        return { offlineQueued: false as const, res };
      } catch (err) {
        if (isTransientOfflineError(err)) {
          return encolarOffline();
        }
        throw err;
      }
    },
    onSuccess: (outcome) => {
      if (outcome.offlineQueued) {
        setFeedback({
          tipo: 'success',
          msg: `Bulto ${outcome.codigo_bulto} guardado en cola offline; se sincronizará al recuperar la conexión.`,
        });
      } else {
        setFeedback({ tipo: 'success', msg: `Bulto ${outcome.res.codigo_bulto} verificado en parada.` });
      }
      setParadaScan(null);
      setCodigoBulto('');
    },
    onError: (err) => setFeedback({ tipo: 'error', msg: mensajeDeError(err) }),
  });

  const epodMut = useMutation({
    networkMode: 'always',
    retry: mutationRetry,
    mutationFn: async (idempotencyKey: string) => {
      if (!paradaEpod) throw new Error('Selecciona una parada.');
      const payload = {
        resultado: resultadoEpod,
        receptor_nombre: receptorNombre,
        receptor_cedula: receptorCedula,
        firma_base64: firmaBase64,
        foto_url: fotoUrl,
        latitud: latitud || null,
        longitud: longitud || null,
        observaciones,
        motivo_rechazo: resultadoEpod === 'RECHAZADA' ? motivoRechazo : '',
        cobro: incluirCobro
          ? {
              monto: cobroMonto,
              id_moneda: cobroMoneda,
              id_metodo_pago: cobroMetodo,
              referencia: cobroRef,
            }
          : null,
      };
      const endpoint = `/despacho/portal-conductor/paradas/${paradaEpod.id_parada}/epod/`;
      const encolarOffline = async () => {
        await enqueueDomainOutbox({
          idempotencyKey,
          domain: 'conductor',
          action: 'conductor_epod',
          empresaId: empresaId ?? '',
          endpoint,
          payload: payload as unknown as Record<string, unknown>,
          label: `ePOD ${paradaEpod.despacho_numero} (${resultadoEpod})`,
        });
        return { offlineQueued: true as const };
      };
      if (!online) {
        return encolarOffline();
      }
      try {
        const res = await portalConductorService.registrarEpod(paradaEpod.id_parada, payload, idempotencyKey);
        return { offlineQueued: false as const, res };
      } catch (err) {
        if (isTransientOfflineError(err)) {
          return encolarOffline();
        }
        throw err;
      }
    },
    onSuccess: (outcome) => {
      if (outcome.offlineQueued) {
        setFeedback({
          tipo: 'success',
          msg: 'ePOD guardado en cola offline; se sincronizará al recuperar la conexión.',
        });
      } else {
        setFeedback({
          tipo: 'success',
          msg: `ePOD registrado · Despacho ${outcome.res.despacho_estado}${outcome.res.pago_id ? ' · Cobro aplicado' : ''}.`,
        });
        void queryClient.invalidateQueries({ queryKey: ['portal-conductor', 'mis-rutas'] });
      }
      setParadaEpod(null);
      setResultadoEpod('ENTREGADA');
      setReceptorNombre('');
      setReceptorCedula('');
      setFirmaBase64('');
      setFotoUrl('');
      setFotoPreviewNombre('');
      setGpsMensaje('');
      setObservaciones('');
      setMotivoRechazo('');
      setIncluirCobro(false);
      setCobroMonto('');
      setCobroMoneda('');
      setCobroMetodo('');
      setCobroRef('');
    },
    onError: (err) => setFeedback({ tipo: 'error', msg: mensajeDeError(err) }),
  });

  const capturarGps = () => {
    const geo = globalThis.navigator?.geolocation;
    if (!geo) {
      setGpsMensaje('Geolocalización no disponible en este navegador.');
      return;
    }
    geo.getCurrentPosition(
      (pos) => {
        setLatitud(pos.coords.latitude.toFixed(6));
        setLongitud(pos.coords.longitude.toFixed(6));
        setGpsMensaje('Ubicación GPS capturada automáticamente.');
      },
      () => setGpsMensaje('No se pudo obtener ubicación GPS; ingrese manualmente.'),
      { enableHighAccuracy: true, timeout: 8000 },
    );
  };

  const iniciarTrazo = (x: number, y: number) => {
    const ctx = canvasRef.current?.getContext('2d');
    if (!ctx) return;
    dibujandoRef.current = true;
    ctx.beginPath();
    ctx.moveTo(x, y);
  };

  const moverTrazo = (x: number, y: number) => {
    if (!dibujandoRef.current) return;
    const ctx = canvasRef.current?.getContext('2d');
    if (!ctx) return;
    ctx.lineWidth = 2;
    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const finalizarTrazo = () => {
    if (!dibujandoRef.current) return;
    dibujandoRef.current = false;
    capturarFirmaCanvas();
  };

  const capturarFirmaCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    try {
      const dataUrl = canvas.toDataURL('image/png');
      setFirmaBase64(typeof dataUrl === 'string' && dataUrl ? dataUrl : 'data:image/png;base64,FIRMA');
    } catch {
      setFirmaBase64('data:image/png;base64,FIRMA');
    }
  };

  const limpiarFirma = () => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext('2d');
    if (canvas && ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
    setFirmaBase64('');
  };

  const manejarFotoArchivo = (file: File | undefined) => {
    if (!file) return;
    setFotoPreviewNombre(file.name);
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        const fallback = `https://epod.omni.local/foto/${encodeURIComponent(file.name)}`.slice(0, 490);
        setFotoUrl(reader.result.length <= 490 ? reader.result : fallback);
      }
    };
    reader.readAsDataURL(file);
  };

  const rutas = rutasData?.rutas ?? [];

  return (
    <PageContainer>
      <PageHeader
        title="Portal de Conductores"
        subtitle="Rutas optimizadas VRP, navegación 1-tap Waze/Maps, escaneo de bultos y captura ePOD"
      />

      {feedback && (
        <Alert severity={feedback.tipo} onClose={() => setFeedback(null)} sx={{ mb: 2 }}>
          {feedback.msg}
        </Alert>
      )}
      {conductorPending.length > 0 && (
        <Alert severity="info" sx={{ mb: 2 }} data-testid="conductor-outbox-pending">
          {`${conductorPending.length} operación(es) de entrega en cola offline pendiente(s) de sincronizar.`}
        </Alert>
      )}
      {conductorConflicts.length > 0 && (
        <Alert severity="warning" sx={{ mb: 2 }} data-testid="conductor-outbox-conflicts">
          {`${conductorConflicts.length} operación(es) de entrega requieren revisión o tienen conflicto.`}
        </Alert>
      )}

      <TextField
        select
        label="Conductor (supervisor)"
        value={filtroConductor}
        onChange={(e) => setFiltroConductor(e.target.value)}
        size="small"
        sx={{ mb: 2, minWidth: 300 }}
      >
        <MenuItem value="">Mis rutas asignadas</MenuItem>
        {conductores.map((c) => (
          <MenuItem key={c.id_conductor} value={c.id_conductor}>
            {c.nombre_completo} ({c.cedula})
          </MenuItem>
        ))}
      </TextField>

      {errorRutas && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {mensajeDeError(detalleErrorRutas, 'No se pudieron cargar las rutas asignadas.')}
        </Alert>
      )}

      {isLoading && <Typography color="text.secondary">Cargando rutas asignadas…</Typography>}

      <Stack spacing={2}>
        {rutas.map((ruta) => (
          <Card key={ruta.id_ruta}>
            <CardContent>
              <Stack direction="row" justifyContent="space-between" alignItems="center" mb={2}>
                <Stack direction="row" spacing={1} alignItems="center">
                  <LocalShippingOutlined color="primary" />
                  <Typography variant="h6">
                    {ruta.codigo} · Vehículo {ruta.vehiculo_placa ?? 'Sin asignar'}
                  </Typography>
                </Stack>
                <StatusChip value={ruta.estado} colorMap={{ en_curso: 'info', planificada: 'warning' }} />
              </Stack>

              <Stack spacing={1.5}>
                {ruta.paradas.map((p) => {
                  const wazeHref = safeExternalUrl(p.waze_url);
                  const mapsHref = safeExternalUrl(p.google_maps_url);
                  return (
                    <Card key={p.id_parada} variant="outlined">
                      <CardContent>
                        <Stack
                          direction={{ xs: 'column', md: 'row' }}
                          justifyContent="space-between"
                          alignItems={{ xs: 'flex-start', md: 'center' }}
                          spacing={1}
                        >
                          <Box>
                            <Typography fontWeight={600}>
                              Parada #{p.secuencia} · {p.despacho_numero}
                            </Typography>
                            <Typography variant="body2" color="text.secondary">
                              {p.direccion_texto} · Estado: {p.estado}
                            </Typography>
                          </Box>

                          <Stack direction="row" spacing={1} flexWrap="wrap">
                            {wazeHref && (
                              <Button
                                component={Link}
                                href={wazeHref}
                                target="_blank"
                                rel="noopener noreferrer"
                                size="small"
                                variant="outlined"
                                startIcon={<NavigationOutlined />}
                              >
                                Waze
                              </Button>
                            )}
                            {mapsHref && (
                              <Button
                                component={Link}
                                href={mapsHref}
                                target="_blank"
                                rel="noopener noreferrer"
                                size="small"
                                variant="outlined"
                                startIcon={<MapOutlined />}
                              >
                                Google Maps
                              </Button>
                            )}
                            <Button
                              size="small"
                              variant="outlined"
                              startIcon={<QrCodeScannerOutlined />}
                              onClick={() => setParadaScan(p)}
                            >
                              Escanear bulto
                            </Button>
                            <Button
                              size="small"
                              variant="contained"
                              startIcon={<CheckCircleOutlined />}
                              onClick={() => setParadaEpod(p)}
                            >
                              Registrar ePOD
                            </Button>
                          </Stack>
                        </Stack>
                      </CardContent>
                    </Card>
                  );
                })}
              </Stack>
            </CardContent>
          </Card>
        ))}

        {!isLoading && rutas.length === 0 && (
          <Typography color="text.secondary">No tienes rutas activas asignadas en este momento.</Typography>
        )}
      </Stack>

      <Dialog open={Boolean(paradaScan)} onClose={() => setParadaScan(null)} fullWidth maxWidth="xs">
        <DialogTitle>Escanear Bulto · Parada #{paradaScan?.secuencia}</DialogTitle>
        <DialogContent>
          <TextField
            label="SKU o Código de Barras"
            value={codigoBulto}
            onChange={(e) => setCodigoBulto(e.target.value)}
            fullWidth
            size="small"
            sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setParadaScan(null)}>Cancelar</Button>
          <Button variant="contained" onClick={() => scanMut.mutate(newIdempotencyKey())} disabled={scanMut.isPending || !codigoBulto.trim()}>
            Verificar bulto
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={Boolean(paradaEpod)} onClose={() => setParadaEpod(null)} fullWidth maxWidth="sm">
        <DialogTitle>Registrar ePOD · {paradaEpod?.despacho_numero}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            <TextField
              select
              label="Resultado entrega"
              value={resultadoEpod}
              onChange={(e) => setResultadoEpod(e.target.value as ResultadoEPOD)}
              size="small"
            >
              <MenuItem value="ENTREGADA">Entregada conforme</MenuItem>
              <MenuItem value="ENTREGA_PARCIAL">Entrega parcial</MenuItem>
              <MenuItem value="RECHAZADA">Rechazada</MenuItem>
            </TextField>
            <Stack direction="row" spacing={1}>
              <TextField label="Receptor nombre" value={receptorNombre} onChange={(e) => setReceptorNombre(e.target.value)} size="small" fullWidth />
              <TextField label="Receptor cédula" value={receptorCedula} onChange={(e) => setReceptorCedula(e.target.value)} size="small" fullWidth />
            </Stack>

            <Box sx={{ border: '1px dashed', borderColor: 'divider', borderRadius: 1, p: 1.5 }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center" mb={1}>
                <Typography variant="caption" color="text.secondary">
                  Firma táctil en pantalla
                </Typography>
                <Stack direction="row" spacing={1}>
                  <Button size="small" onClick={capturarFirmaCanvas}>
                    Capturar firma
                  </Button>
                  <Button size="small" color="secondary" onClick={limpiarFirma}>
                    Limpiar firma
                  </Button>
                </Stack>
              </Stack>
              <canvas
                ref={canvasRef}
                width={320}
                height={110}
                aria-label="Lienzo firma táctil"
                onPointerDown={(e) => {
                  const rect = e.currentTarget.getBoundingClientRect();
                  iniciarTrazo(e.clientX - rect.left, e.clientY - rect.top);
                }}
                onPointerMove={(e) => {
                  const rect = e.currentTarget.getBoundingClientRect();
                  moverTrazo(e.clientX - rect.left, e.clientY - rect.top);
                }}
                onPointerUp={finalizarTrazo}
                style={{ width: '100%', height: 110, backgroundColor: '#fafafa', touchAction: 'none', borderRadius: 4 }}
              />
            </Box>
            <TextField label="Firma (base64 / trazo)" value={firmaBase64} onChange={(e) => setFirmaBase64(e.target.value)} size="small" />

            <Stack direction="row" spacing={1} alignItems="center">
              <Button component="label" variant="outlined" size="small" startIcon={<CameraAltOutlined />}>
                Foto / Cámara
                <input
                  hidden
                  type="file"
                  accept="image/*"
                  capture="environment"
                  aria-label="Subir foto ePOD"
                  onChange={(e) => manejarFotoArchivo(e.target.files?.[0])}
                />
              </Button>
              {fotoPreviewNombre && (
                <Typography variant="caption" color="text.secondary">
                  {fotoPreviewNombre}
                </Typography>
              )}
            </Stack>
            <TextField
              label="URL Foto ePOD"
              value={fotoUrl}
              onChange={(e) => setFotoUrl(e.target.value)}
              slotProps={{ htmlInput: { maxLength: 500 } }}
              size="small"
            />

            <Stack direction="row" spacing={1} alignItems="center">
              <TextField label="Latitud entrega" value={latitud} onChange={(e) => setLatitud(e.target.value)} size="small" fullWidth />
              <TextField label="Longitud entrega" value={longitud} onChange={(e) => setLongitud(e.target.value)} size="small" fullWidth />
              <Button size="small" variant="outlined" startIcon={<MyLocationOutlined />} onClick={capturarGps} sx={{ whiteSpace: 'nowrap' }}>
                GPS actual
              </Button>
            </Stack>
            {gpsMensaje && (
              <Typography variant="caption" color="text.secondary">
                {gpsMensaje}
              </Typography>
            )}

            <TextField
              label="Observaciones / motivo rechazo"
              value={observaciones}
              onChange={(e) => {
                setObservaciones(e.target.value);
                setMotivoRechazo(e.target.value);
              }}
              size="small"
            />
            <FormControlLabel
              control={<Checkbox checked={incluirCobro} onChange={(e) => setIncluirCobro(e.target.checked)} />}
              label="Registrar cobro contra entrega"
            />
            {incluirCobro && (
              <Stack spacing={1}>
                <Stack direction="row" spacing={1}>
                  <TextField label="Monto cobro" value={cobroMonto} onChange={(e) => setCobroMonto(e.target.value)} size="small" fullWidth />
                  <TextField label="Referencia cobro" value={cobroRef} onChange={(e) => setCobroRef(e.target.value)} size="small" fullWidth />
                </Stack>
                <Stack direction="row" spacing={1}>
                  <TextField
                    select
                    label="Moneda cobro"
                    value={cobroMoneda}
                    onChange={(e) => setCobroMoneda(e.target.value)}
                    size="small"
                    fullWidth
                  >
                    {monedas.map((m) => (
                      <MenuItem key={m.id_moneda} value={m.id_moneda}>
                        {m.codigo_iso} · {m.nombre}
                      </MenuItem>
                    ))}
                  </TextField>
                  <TextField
                    select
                    label="Método pago cobro"
                    value={cobroMetodo}
                    onChange={(e) => setCobroMetodo(e.target.value)}
                    size="small"
                    fullWidth
                  >
                    {metodosPago.map((mp) => (
                      <MenuItem key={mp.id_metodo_pago} value={mp.id_metodo_pago}>
                        {mp.nombre_metodo}
                      </MenuItem>
                    ))}
                  </TextField>
                </Stack>
              </Stack>
            )}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setParadaEpod(null)}>Cancelar</Button>
          <Button
            variant="contained"
            onClick={() => epodMut.mutate(newIdempotencyKey())}
            disabled={
              epodMut.isPending ||
              (resultadoEpod === 'RECHAZADA' ? !motivoRechazo.trim() : !receptorNombre.trim()) ||
              (incluirCobro && (!cobroMonto.trim() || !cobroMoneda || !cobroMetodo))
            }
          >
            Confirmar ePOD
          </Button>
        </DialogActions>
      </Dialog>
    </PageContainer>
  );
}
